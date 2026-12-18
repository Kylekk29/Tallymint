"""Real socket-level SMTP failure/retry tests (no mocked send_email)."""
import base64
import email
import os
import re
import secrets
import socket
import socketserver
import threading
import unittest
from unittest.mock import patch

import test_app

app = test_app.app


class _SMTPHandler(socketserver.StreamRequestHandler):
    def reply(self, line):
        self.wfile.write((line + "\r\n").encode("ascii"))
        self.wfile.flush()

    def handle(self):
        sink = self.server.sink
        self.reply("220 localhost Tallymint SMTP test")
        sender, recipients = "", []
        while True:
            raw = self.rfile.readline(65536)
            if not raw:
                return
            command = raw.decode("utf-8", "replace").rstrip("\r\n")
            upper = command.upper()
            if upper.startswith(("EHLO ", "HELO ")):
                if upper.startswith("EHLO "):
                    self.reply("250-localhost")
                    self.reply("250 SIZE 1048576")
                else:
                    self.reply("250 localhost")
            elif upper.startswith("MAIL FROM:"):
                sender, recipients = command[10:].strip(), []
                with sink.lock:
                    fail = sink.fail_next > 0
                    if fail:
                        sink.fail_next -= 1
                        sink.failed_attempts += 1
                if fail:
                    self.reply("451 4.3.0 temporary SMTP failure")
                else:
                    self.reply("250 2.1.0 OK")
            elif upper.startswith("RCPT TO:"):
                recipients.append(command[8:].strip())
                self.reply("250 2.1.5 OK")
            elif upper == "DATA":
                self.reply("354 End data with <CR><LF>.<CR><LF>")
                lines = []
                while True:
                    line = self.rfile.readline(65536)
                    if not line:
                        return
                    if line in (b".\r\n", b".\n"):
                        break
                    if line.startswith(b".."):
                        line = line[1:]
                    lines.append(line)
                with sink.lock:
                    sink.messages.append({"from": sender, "to": list(recipients),
                                          "data": b"".join(lines)})
                self.reply("250 2.0.0 queued")
            elif upper == "RSET":
                sender, recipients = "", []
                self.reply("250 2.0.0 reset")
            elif upper == "NOOP":
                self.reply("250 2.0.0 ok")
            elif upper == "QUIT":
                self.reply("221 2.0.0 bye")
                return
            else:
                self.reply("502 5.5.1 unsupported command")


class LocalSMTPServer:
    def __init__(self):
        self.lock = threading.Lock()
        self.fail_next = 0
        self.failed_attempts = 0
        self.messages = []
        self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _SMTPHandler)
        self.server.daemon_threads = True
        self.server.allow_reuse_address = True
        self.server.sink = self
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={"poll_interval": 0.02}, daemon=True)

    @property
    def port(self):
        return self.server.server_address[1]

    def start(self):
        self.thread.start()
        return self

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


class RealSMTPDeliveryTests(unittest.TestCase):
    call = test_app.ApiTests.call
    email = "merchant@example.test"
    password = "SmtpRealPassword123!"

    def setUp(self):
        self.smtp = LocalSMTPServer().start()
        self.addCleanup(self.smtp.close)
        env = {
            "TALLY_ACCOUNT_V2": "1", "TALLY_OPEN_SIGNUP": "1",
            "TALLY_REQUIRE_EMAIL_VERIFICATION": "1",
            "TALLY_MFA_KEY": base64.b64encode(secrets.token_bytes(32)).decode(),
            "TALLY_SMTP_HOST": "127.0.0.1", "TALLY_SMTP_PORT": str(self.smtp.port),
            "TALLY_SMTP_FROM": "shop@example.test", "TALLY_SMTP_REPLY_TO": "",
            "TALLY_SMTP_STARTTLS": "0", "TALLY_SMTP_USER": "", "TALLY_SMTP_PASSWORD": "",
            "TALLY_SUPPORT_EMAIL": "",
        }
        for key in ("TALLY_POSTGRES_DSN", "TALLY_POSTGRES_EXPERIMENTAL"):
            os.environ.pop(key, None)
        env_patch = patch.dict(os.environ, env)
        env_patch.start()
        self.addCleanup(env_patch.stop)
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)

    def register(self, user="shop"):
        data = {"v": 1, "id": "A" * 16, "name": "SMTP Shop", "ownerName": "店主",
                "serial": 0, "items": [], "orders": [], "money": [], "methods": [],
                "pre": [], "moves": []}
        document = {"format": "Tallymint-2", "user": user, "data": data}
        result = self.call("/api/register", "POST", {
            "user": user, "email": self.email, "password": self.password, "file": document})
        self.assertEqual(result["status"], "201 Created", result)
        self.cookie = result["headers"]["Set-Cookie"].split(";", 1)[0]
        return result["json"]

    def text(self, message):
        parsed = email.message_from_bytes(message["data"])
        chunks = []
        for part in parsed.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True) or b""
                chunks.append(payload.decode(part.get_content_charset() or "utf-8", "replace"))
        return "\n".join(chunks)

    def token(self, index=-1, kind="verify"):
        return re.search("#" + kind + r"=([A-Za-z0-9_-]+)", self.text(self.smtp.messages[index])).group(1)

    def verify(self, token):
        return self.call("/api/auth/verify/confirm", "POST", {"token": token})

    def resend(self):
        return self.call("/api/auth/verify/request", "POST", {}, self.cookie)

    def test_registration_failure_then_retry_delivers_real_message(self):
        self.smtp.fail_next = 1
        with self.assertLogs(app.__name__, level="WARNING") as logs:
            registered = self.register()
        self.assertIs(registered["verification_mail_sent"], False)
        self.assertFalse(registered["entitlement"]["email_verified"])
        self.assertEqual(self.smtp.messages, [])
        self.assertEqual(self.smtp.failed_attempts, 1)
        self.assertNotIn(self.email, "\n".join(logs.output))
        with app.db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM email_tokens WHERE kind='verify'").fetchone())

        retry = self.resend()
        self.assertEqual(retry["status"], "200 OK", retry["json"])
        self.assertEqual(len(self.smtp.messages), 1)
        self.assertTrue(any(self.email in address for address in self.smtp.messages[0]["to"]))
        token = self.token()
        self.assertEqual(self.verify(token)["status"], "200 OK")
        with app.db() as c:
            self.assertEqual(c.execute("SELECT email_verified FROM shops WHERE user='shop'").fetchone()[0], 1)

    def test_failed_resend_keeps_existing_link_until_successful_replacement(self):
        self.register()
        self.assertEqual(len(self.smtp.messages), 1)
        first = self.token()
        self.assertTrue(self.verify(first)["status"].startswith("200"))
        # Use a fresh unverified account so the original link is still pending.
        self.email = "resend@example.test"
        registered = self.register("resend-shop")
        self.assertIs(registered["verification_mail_sent"], True)
        first = self.token()
        self.smtp.fail_next = 1
        with self.assertLogs(app.__name__, level="WARNING"):
            failed = self.resend()
        self.assertEqual(failed["status"], "503 Service Unavailable")
        self.assertEqual(self.smtp.failed_attempts, 1)
        self.assertEqual(len(self.smtp.messages), 2)
        with app.db() as c:
            self.assertIsNotNone(c.execute("SELECT 1 FROM email_tokens WHERE hash=? AND kind='verify'",
                                           (app.digest(first),)).fetchone())
        retried = self.resend()
        self.assertEqual(retried["status"], "200 OK", retried["json"])
        self.assertEqual(len(self.smtp.messages), 3)
        second = self.token()
        self.assertEqual(self.verify(first)["status"], "400 Bad Request")
        self.assertEqual(self.verify(second)["status"], "200 OK")

    def test_password_reset_failure_is_generic_and_retry_code_works(self):
        self.register()
        self.assertEqual(self.verify(self.token())["status"], "200 OK")
        self.smtp.fail_next = 1
        with self.assertLogs(app.__name__, level="WARNING"):
            failed = self.call("/api/auth/password/reset/request", "POST", {"email": self.email})
        self.assertEqual(failed["status"], "200 OK")
        self.assertEqual(set(failed["json"]), {"ok", "challenge", "expires_in"})
        self.assertEqual(len(self.smtp.messages), 1)
        self.assertEqual(self.smtp.failed_attempts, 1)
        with app.db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM email_tokens WHERE kind='reset:email'").fetchone())
        retry = self.call("/api/auth/password/reset/request", "POST", {"email": self.email})
        self.assertEqual(retry["status"], "200 OK")
        self.assertEqual(len(self.smtp.messages), 2)
        code = re.search(r"驗證碼：([0-9]{8})", self.text(self.smtp.messages[-1])).group(1)
        verified = self.call("/api/auth/password/reset/verify", "POST", {
            "challenge": retry["json"]["challenge"], "code": code})
        self.assertEqual(verified["status"], "200 OK", verified["json"])
        new_password = "ChangedSmtpPassword456!"
        self.assertEqual(self.call("/api/auth/password/reset/confirm", "POST", {
            "token": verified["json"]["token"], "new_password": new_password})["status"], "200 OK")
        self.assertEqual(self.call("/api/login", "POST", {
            "user": self.email, "password": self.password})["status"], "401 Unauthorized")
        self.assertEqual(self.call("/api/login", "POST", {
            "user": self.email, "password": new_password})["status"], "200 OK")

    def test_email_change_failure_keeps_old_email_and_retry_confirms_new(self):
        self.register()
        self.assertEqual(self.verify(self.token())["status"], "200 OK")
        new_email = "new-owner@example.test"
        body = {"email": new_email, "password": self.password}
        self.smtp.fail_next = 1
        with self.assertLogs(app.__name__, level="WARNING"):
            failed = self.call("/api/auth/email/change/request", "POST", body, self.cookie)
        self.assertEqual(failed["status"], "503 Service Unavailable")
        self.assertEqual(len(self.smtp.messages), 1)
        self.assertEqual(self.smtp.failed_attempts, 1)
        with app.db() as c:
            row = c.execute("SELECT email,email_verified FROM shops WHERE user='shop'").fetchone()
            self.assertEqual((row["email"], row["email_verified"]), (self.email, 1))
            self.assertFalse(c.execute("SELECT 1 FROM email_tokens WHERE kind LIKE 'email_change:%'").fetchone())
        retried = self.call("/api/auth/email/change/request", "POST", body, self.cookie)
        self.assertEqual(retried["status"], "200 OK", retried["json"])
        self.assertEqual(len(self.smtp.messages), 2)
        token = self.token()
        confirmed = self.verify(token)
        self.assertEqual(confirmed["status"], "200 OK", confirmed["json"])
        self.assertGreaterEqual(len(self.smtp.messages), 3)
        self.assertTrue(any(self.email in address for address in self.smtp.messages[-1]["to"]))
        with app.db() as c:
            row = c.execute("SELECT email,email_verified FROM shops WHERE user='shop'").fetchone()
            self.assertEqual((row["email"], row["email_verified"]), (new_email, 1))
        self.assertEqual(self.call("/api/login", "POST", {
            "user": self.email, "password": self.password})["status"], "401 Unauthorized")
        self.assertEqual(self.call("/api/login", "POST", {
            "user": new_email, "password": self.password})["status"], "200 OK")


if __name__ == "__main__":
    unittest.main()
