import base64
import os
import secrets
import unittest
from unittest.mock import patch

import admin_identity
import test_app

app = test_app.app


class NamedAdminTests(unittest.TestCase):
    setUp = test_app.ApiTests.setUp
    tearDown = test_app.ApiTests.tearDown
    call = test_app.ApiTests.call

    def post(self, action, body, cookie="", status=200):
        result = self.call("/api/admin/" + action, "POST", body, cookie)
        self.assertEqual(result["status"].split()[0], str(status), result["json"].get("error"))
        return result

    def login(self, body):
        return self.post("login", body)["headers"]["Set-Cookie"].split(";", 1)[0]

    def test_vector_and_clock_skew(self):
        seed = b"12345678901234567890"
        self.assertEqual(admin_identity.verify(seed, "287082", 59), 1)
        self.assertEqual(admin_identity.verify(seed, "287082", 60), 1)
        self.assertIsNone(admin_identity.verify(seed, "287082", 90))
        self.assertIsNone(admin_identity.verify(seed, "287082", 59, 1))
        self.assertIsNone(admin_identity.verify(seed, "２８７０８２", 59))

    @patch.dict(os.environ, {"TALLY_ADMIN_TOKEN": "test-bootstrap"})
    @patch.object(app, "now", return_value=1800000000)
    def test_enrol_invite_replay_role_revocation_and_recovery(self, clock):
        shared = secrets.token_urlsafe(20)
        password = secrets.token_urlsafe(20)
        seed = secrets.token_bytes(20)
        old = self.login({"password": "test-bootstrap"})
        self.post("password", dict(current_password="test-bootstrap", new_password=shared), old)
        old = self.login({"password": shared})
        def credentials(name):
            return dict(name=name, password=password, code=admin_identity.totp(seed, app.now() // 30))
        raw = base64.b32encode(seed).decode()
        self.post("enrol", dict(credentials("director"), current_password=shared, seed=raw), old)
        self.assertTrue(self.call("/api/admin/shops", cookie=old)["status"].startswith("403"))
        self.post("login", dict(name="director", password=shared), status=403)
        self.post("login", credentials("director"), status=403)
        clock.return_value += 30
        owner = self.login(credentials("director"))
        self.post("login", credentials("director"), status=403)
        self.assertEqual(self.call("/api/admin/security", cookie=owner)["json"]["role"], "owner")
        invitation = self.post("invite-admin", dict(name="reader", role="auditor", current_password=password), owner)["json"]["invite"]
        with app.db() as c:
            self.assertNotIn(raw, c.execute("SELECT seed FROM admin_accounts WHERE name='director'").fetchone()[0])
            self.assertNotEqual(invitation, c.execute("SELECT invite FROM admin_accounts WHERE name='reader'").fetchone()[0])
        body = dict(credentials("reader"), seed=raw, invite=invitation)
        self.post("join", body)
        self.post("join", body, status=403)
        clock.return_value += 30
        reader = self.login(credentials("reader"))
        self.assertTrue(self.call("/api/admin/shops", cookie=reader)["status"].startswith("200"))
        self.post("invites", {}, reader, status=403)
        self.post("remove-admin", dict(name="director", current_password=password), reader, status=403)
        self.post("remove-admin", dict(name="reader", current_password=password), owner)
        self.assertTrue(self.call("/api/admin/shops", cookie=reader)["status"].startswith("403"))
        updated = secrets.token_urlsafe(20)
        self.post("password", dict(current_password=password, new_password=updated), owner)
        self.assertTrue(self.call("/api/admin/shops", cookie=owner)["status"].startswith("403"))
        clock.return_value += 901
        owner = self.login(dict(credentials("director"), password=updated))
        recovery = secrets.token_urlsafe(20)
        app.reset_admin_password(recovery)
        self.assertTrue(self.call("/api/admin/shops", cookie=owner)["status"].startswith("403"))
        self.login(dict(password=recovery))
        with app.db() as c:
            self.assertFalse(admin_identity.enabled(c))
