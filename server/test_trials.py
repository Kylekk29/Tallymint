"""Public managed trials are claimed by mailbox verification on SQLite."""
import base64
import os
import re
import secrets
import unittest
import uuid
from unittest.mock import patch

import test_app

app = test_app.app


class PublicTrialTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, TALLY_ACCOUNT_V2="1", TALLY_OPEN_SIGNUP="1",
                         TALLY_MFA_KEY=base64.b64encode(secrets.token_bytes(32)).decode())
        env.start()
        self.addCleanup(env.stop)
        for key in ("TALLY_POSTGRES_DSN", "TALLY_POSTGRES_EXPERIMENTAL", "TALLY_S3_BUCKET"):
            os.environ.pop(key, None)
        api = test_app.ApiTests()
        api.setUp()
        self.addCleanup(api.tearDown)
        self.call = api.call
        self.password = secrets.token_hex(16)

    def signup(self, user, email, **choices):
        doc = {"format": "Tallymint-2", "user": user, "data": {
            "v": 1, "id": secrets.token_hex(8).upper(), "name": "Test Shop "+user, "serial": 0,
            "items": [], "orders": [], "money": [], "methods": [], "pre": [], "moves": [],
        }}
        with patch.object(app, "mail_ready", return_value=True), patch.object(app, "send_email") as mail:
            result = self.call("/api/register", "POST", {
                "user": user, "password": self.password, "email": email, "file": doc, **choices,
            })
        return result, mail

    def register(self, user, email, **choices):
        result, mail = self.signup(user, email, **choices)
        self.assertEqual(result["status"], "201 Created")
        token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
        return result["headers"]["Set-Cookie"].split(";", 1)[0], token

    def verify(self, registration):
        cookie, token = registration
        result = self.call("/api/auth/verify/confirm", "POST", {"token": token})
        self.assertEqual(result["status"], "200 OK")
        access = self.call("/api/entitlement", cookie=cookie)
        self.assertEqual(access["status"], "200 OK")
        self.assertTrue(access["json"]["email_verified"])
        return access["json"]["active"]

    def delete(self, registration):
        result = self.call("/api/account/delete", "POST", {"password": self.password}, registration[0])
        self.assertEqual(result["status"], "200 OK")

    def test_deleted_shop_cannot_restart_trial_via_gmail_alias(self):
        original = self.register("first", "merchant@gmail.com")
        self.assertTrue(self.verify(original))
        self.delete(original)
        returning = self.register("second", "Mer.chant+shop@googlemail.com")
        self.assertFalse(self.verify(returning))
        read = self.call("/api/shop", cookie=returning[0])
        self.assertEqual(read["status"], "200 OK")
        doc = read["json"]["file"]
        self.assertEqual(doc["user"], "second")
        doc["data"]["name"] = "New name"
        write = self.call("/api/shop", "PUT", {
            "file": doc, "revision": read["json"]["revision"], "operation_id": str(uuid.uuid4()),
        }, returning[0])
        self.assertEqual(write["status"], "402 Payment Required")
        self.assertTrue(self.verify(self.register("independent", "another@gmail.com")))

    def test_unverified_alias_cannot_claim_trial_before_owner(self):
        pending = self.register("pending", "merchant+pending@gmail.com")
        self.assertTrue(self.verify(self.register("owner", "merchant@gmail.com")))
        self.assertFalse(self.verify(pending))

    def test_unverified_deletion_does_not_consume_trial(self):
        self.delete(self.register("abandoned", "merchant@example.com"))
        self.assertTrue(self.verify(self.register("owner", "merchant@example.com")))

    def test_opt_in_and_withdrawal_persist_independently_of_shop_document(self):
        path = "/api/email/preferences"
        owner = self.register("owner", "merchant@example.com", marketing_email=True)
        cookie = owner[0]
        unverified = self.call(path, cookie=cookie)
        self.assertEqual(unverified["status"], "200 OK")
        self.assertEqual(unverified["json"], {"marketing_email": True, "update_email": False})
        self.verify(owner)
        self.assertEqual(self.call(path, cookie=cookie)["json"],
                         {"marketing_email": True, "update_email": False})
        for updates in (True, False):
            choices = {"marketing_email": False, "update_email": updates}
            result = self.call(path, "PUT", choices, cookie)
            self.assertEqual(result["status"], "200 OK")
            self.assertEqual(result["json"], choices)
            self.assertEqual(self.call(path, cookie=cookie)["json"], choices)
        self.assertEqual(self.call("/api/shop", cookie=cookie)["json"]["revision"], 1)
        self.delete(owner)
        with app.db() as c:
            self.assertIsNotNone(c.execute("SELECT 1 FROM email_preferences WHERE user='owner'").fetchone())
        self.assertEqual(app.purge_due_accounts(app.now() + 91 * 86400), 1)
        with app.db() as c:
            self.assertIsNone(c.execute("SELECT 1 FROM email_preferences WHERE user='owner'").fetchone())

    def test_consent_requires_boolean_values_and_complete_updates(self):
        path = "/api/email/preferences"
        for invalid in ({"marketing_email": 1}, {"update_email": "false"}, {"update_email": None}):
            result, mail = self.signup("owner", "merchant@example.com", **invalid)
            self.assertEqual(result["status"], "400 Bad Request")
            mail.assert_not_called()
        owner = self.register("owner", "merchant@example.com")
        self.verify(owner)
        for invalid in ({"marketing_email": True}, {"marketing_email": 1, "update_email": True},
                        {"marketing_email": True, "update_email": False, "user": "other"}):
            self.assertEqual(self.call(path, "PUT", invalid, owner[0])["status"], "400 Bad Request")
        self.assertEqual(self.call(path, cookie=owner[0])["json"],
                         {"marketing_email": False, "update_email": False})

    def test_email_preferences_block_unauthenticated_staff_and_workspace_editors(self):
        path = "/api/email/preferences"
        owner = self.register("owner", "merchant@example.com")
        worker = self.register("worker", "worker@example.com")
        self.verify(owner)
        self.verify(worker)
        added = self.call("/api/workspaces", "POST", dict(
            user="worker", role="editor", password=self.password), owner[0])
        self.assertEqual(added["status"], "200 OK")
        created = self.call("/api/staff", "POST", dict(
            action="create", username="alex", role="editor", new_password=self.password), owner[0])
        self.assertTrue(created["status"].startswith("2"))
        login = self.call("/api/login", "POST", dict(user="owner_alex", password=self.password))
        self.assertEqual(login["status"], "200 OK")
        staff = login["headers"]["Set-Cookie"].split(";", 1)[0]
        scope = {"HTTP_X_TALLY_WORKSPACE": "owner"}
        for cookie, headers in (("", {}), (staff, {}), (worker[0], scope)):
            for method in ("GET", "PUT"):
                data = {"marketing_email": True, "update_email": True} if method == "PUT" else None
                result = self.call(path, method, data, cookie, headers)
                self.assertIn(result["status"], ("401 Unauthorized", "403 Forbidden"))
        self.assertEqual(self.call(path, cookie=owner[0])["json"],
                         {"marketing_email": False, "update_email": False})
