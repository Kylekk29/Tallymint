"""Committed signup and single-use link behavior when SMTP delivery fails."""
import base64
import os
import re
import secrets
import unittest
from unittest.mock import patch

import test_app

app = test_app.app


class EmailDeliveryTests(unittest.TestCase):
    call = test_app.ApiTests.call
    email = "merchant@example.com"

    def setUp(self):
        env = patch.dict(os.environ, TALLY_ACCOUNT_V2="1", TALLY_OPEN_SIGNUP="1",
                         TALLY_MFA_KEY=base64.b64encode(secrets.token_bytes(32)).decode())
        env.start()
        self.addCleanup(env.stop)
        for key in ("TALLY_POSTGRES_DSN", "TALLY_POSTGRES_EXPERIMENTAL"):
            os.environ.pop(key, None)
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)
        self.enterContext(patch.object(app, "mail_ready", return_value=True))
        self.mail = self.enterContext(patch.object(app, "send_email"))
        self.password = secrets.token_hex(16)

    def register(self):
        data = dict(v=1, id="A"*16, name="Shop", serial=0, items=[], orders=[], money=[],
                    methods=[], pre=[], moves=[])
        doc = dict(format="Tallymint-2", user="shop", data=data)
        result = self.call("/api/register", "POST", dict(
            user="shop", email=self.email, password=self.password, file=doc))
        self.assertEqual(result["status"], "201 Created")
        self.cookie = result["headers"]["Set-Cookie"].split(";", 1)[0]
        return result["json"]

    def token(self, kind="verify"):
        return re.search("#" + kind + r"=([A-Za-z0-9_-]+)", self.mail.call_args.args[2]).group(1)

    def verify(self, token):
        return self.call("/api/auth/verify/confirm", "POST", {"token": token})["status"]

    def resend(self):
        return self.call("/api/auth/verify/request", "POST", {}, self.cookie)["status"]

    def reset(self, token):
        return self.call("/api/auth/password/reset/confirm", "POST", {
            "token": token, "new_password": secrets.token_hex(16)})["status"]

    def test_committed_signup_reports_delivery_error_and_allows_retry(self):
        self.mail.side_effect = OSError(self.email)
        with self.assertLogs(app.__name__, level="WARNING") as logs:
            registration = self.register()
        self.assertNotIn(self.email, str(logs.output))
        self.assertIs(registration["verification_mail_sent"], False)
        self.assertFalse(registration["entitlement"]["email_verified"])
        self.assertEqual(self.verify(self.token()), "400 Bad Request")
        self.mail.side_effect = None
        self.assertEqual(self.resend(), "200 OK")
        self.assertEqual(self.verify(self.token()), "200 OK")

    def test_failed_resend_preserves_original_until_successful_replacement(self):
        self.assertIs(self.register()["verification_mail_sent"], True)
        first = self.token()
        self.mail.side_effect = TimeoutError()
        with self.assertLogs(app.__name__, level="WARNING"):
            self.assertEqual(self.resend(), "503 Service Unavailable")
        self.assertEqual(self.verify(self.token()), "400 Bad Request")
        with app.db() as c:
            self.assertEqual(c.execute("SELECT hash FROM email_tokens").fetchone()["hash"], app.digest(first))
        self.mail.side_effect = None
        self.assertEqual(self.resend(), "200 OK")
        self.assertEqual(self.verify(first), "400 Bad Request")
        self.assertEqual(self.verify(self.token()), "200 OK")

    def test_confirmation_during_failed_delivery_cannot_be_replayed(self):
        self.register()
        first = self.token()
        outcomes = []

        def confirm_while_sending(*args):
            outcomes.append(self.verify(first))
            raise TimeoutError()

        self.mail.side_effect = confirm_while_sending
        with self.assertLogs(app.__name__, level="WARNING"):
            self.assertEqual(self.resend(), "503 Service Unavailable")
        self.assertEqual(outcomes, ["200 OK"])
        self.assertEqual(self.verify(first), "400 Bad Request")
        self.assertEqual(self.verify(self.token()), "400 Bad Request")

    def test_failed_password_reset_keeps_original_and_generic_response(self):
        self.register()
        self.assertEqual(self.verify(self.token()), "200 OK")

        def request(email):
            result = self.call("/api/auth/password/reset/request", "POST", {"email": email})
            return result["status"], result["json"]

        success = request(self.email)
        first = self.token("reset")
        self.mail.side_effect = TimeoutError()
        with self.assertLogs(app.__name__, level="WARNING"):
            failed = request(self.email)
        self.assertEqual(failed, ("200 OK", {"ok": True}))
        self.assertEqual(failed, success)
        self.assertEqual(failed, request("unknown@example.com"))
        self.assertEqual(self.reset(self.token("reset")), "400 Bad Request")
        self.assertEqual(self.reset(first), "200 OK")
        self.assertEqual(self.reset(first), "400 Bad Request")

    def test_email_change_requires_current_password_and_confirms_via_new_address(self):
        self.register()
        self.assertEqual(self.verify(self.token()), "200 OK")
        new_email = "new-owner@example.com"
        before = self.mail.call_count
        bad = self.call("/api/auth/email/change/request", "POST", {
            "email": new_email, "password": "wrong-password-123"}, self.cookie)
        self.assertEqual(bad["status"].split()[0], "403")
        malformed = self.call("/api/auth/email/change/request", "POST", {
            "email": "not-an-email", "password": self.password}, self.cookie)
        self.assertEqual(malformed["status"].split()[0], "400")
        self.assertEqual(self.mail.call_count, before)
        result = self.call("/api/auth/email/change/request", "POST", {
            "email": new_email, "password": self.password}, self.cookie)
        self.assertEqual(result["status"], "200 OK")
        self.assertEqual(result["json"]["pending_email"], new_email)
        self.assertGreater(self.mail.call_count, before)
        self.assertIn("舊登入電郵仍然有效", self.mail.call_args.args[2])
        with app.db() as c:
            row = c.execute("SELECT email,email_verified FROM shops WHERE user='shop'").fetchone()
            self.assertEqual(row["email"], self.email)
            self.assertEqual(row["email_verified"], 1)
        self.assertEqual(self.call("/api/login", "POST", {
            "user": self.email, "password": self.password})["status"], "200 OK")
        token = self.token()
        self.assertEqual(self.verify(token), "200 OK")
        with app.db() as c:
            row = c.execute("SELECT email,email_verified FROM shops WHERE user='shop'").fetchone()
            self.assertEqual(row["email"], new_email)
            self.assertEqual(row["email_verified"], 1)
        self.assertEqual(self.verify(token), "400 Bad Request")
        self.assertEqual(self.call("/api/login", "POST", {
            "user": self.email, "password": self.password})["status"].split()[0], "401")
        self.assertEqual(self.call("/api/login", "POST", {
            "user": new_email, "password": self.password})["status"], "200 OK")

    def test_shop_response_includes_confirmed_server_time(self):
        self.register()
        self.assertEqual(self.verify(self.token()), "200 OK")
        result = self.call("/api/shop", cookie=self.cookie)
        self.assertEqual(result["status"], "200 OK")
        self.assertIsInstance(result["json"]["server_time"], int)
        self.assertEqual(result["json"]["revision"], 1)
