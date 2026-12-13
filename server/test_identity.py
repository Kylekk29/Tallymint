import base64
import os
import unittest
from unittest.mock import patch

import identity
import test_app


class IdentityTests(unittest.TestCase):
    call = test_app.ApiTests.call
    register = test_app.ApiTests.register
    makefile = test_app.ApiTests.makefile
    tearDown = test_app.ApiTests.tearDown

    def setUp(self):
        test_app.ApiTests.setUp(self)
        env = patch.dict(os.environ, {"TALLY_MFA_KEY": base64.b64encode(os.urandom(32)).decode()})
        env.start()
        self.addCleanup(env.stop)
        self.register()
        self.pw = "CorrectHorseBattery1!"

    def post(self, action, cookie=None, **fields):
        return self.call("/api/identity", "POST", dict(action=action, expected_shop="merchant", **fields),
                         self.cookie if cookie is None else cookie)

    def test_owner_enrollment_session_rotation_replay_and_backup_codes(self):
        self.assertEqual(identity.totp(b"12345678901234567890", 1), "287082")
        first = self.post("begin", password=self.pw)
        seed = base64.b32decode(first["json"]["seed"])
        step = int(identity.time.time()) // 30
        code = identity.totp(seed, step)
        self.assertEqual(self.post("confirm", password=self.pw, code="bad")["status"][:3], "403")
        result = self.post("confirm", password=self.pw, code=code)
        self.assertEqual(result["status"][:3], "200")
        self.assertEqual(self.call("/api/shop", cookie=self.cookie)["status"][:3], "401")
        self.cookie = result["headers"]["Set-Cookie"].split(";")[0]

        def login(value):
            return self.call("/api/login", "POST", {"user": "merchant", "password": self.pw, "mfa": value})
        self.assertTrue(login(code)["json"]["mfa_required"])
        self.assertNotIn("Set-Cookie", login(None)["headers"])
        with patch.object(identity.time, "time", return_value=(step+1)*30):
            fresh = identity.totp(seed, step+1)
            self.assertEqual(login(fresh)["status"][:3], "200")
            self.assertEqual(login(fresh)["status"][:3], "403")
        backup = result["json"]["codes"][0]
        self.assertEqual(login(backup)["status"][:3], "200")
        self.assertEqual(login(backup)["status"][:3], "403")
        self.assertEqual(self.post("disable", password=self.pw)["status"][:3], "403")
        self.assertEqual(self.post("disable", password=self.pw, mfa=result["json"]["codes"][1])["status"][:3], "200")

    def test_staff_tenant_isolation_invite_consumption_seats_and_revocation(self):
        self.assertEqual(self.post("invite", login="alice", role="owner", password=self.pw)["status"][:3], "403")
        invite = self.post("invite", login="alice", role="stock", password=self.pw)["json"]["invite"]
        credentials = dict(login="alice", password="synthetic-employee")
        self.assertEqual(self.post("accept", "", shop="other", invite=invite, **credentials)["status"][:3], "403")
        self.assertEqual(self.post("accept", shop="merchant", invite=invite, **credentials)["status"][:3], "403")
        accepted = self.post("accept", "", shop="merchant", invite=invite, **credentials)
        self.assertEqual(accepted["json"]["role"], "stock")
        cookie = accepted["headers"]["Set-Cookie"].split(";")[0]
        self.assertEqual(self.post("accept", "", shop="merchant", invite=invite, **credentials)["status"][:3], "403")
        self.assertEqual(self.post("invite", login="bob", role="sales", password=self.pw)["status"][:3], "403")
        self.assertEqual(self.call("/api/shop", cookie=cookie)["status"][:3], "401")
        self.assertEqual(self.post("status", cookie)["status"][:3], "403")
        self.assertEqual(self.call("/api/staff/commerce", cookie=cookie)["status"][:3], "200")
        self.assertEqual(self.post("revoke", login="alice", password=self.pw)["status"][:3], "200")
        self.assertEqual(self.call("/api/staff/commerce", cookie=cookie)["status"][:3], "401")
        self.assertEqual(self.post("staff_login", "", shop="merchant", **credentials)["status"][:3], "403")


@unittest.skipUnless(os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL required")
class PostgresIdentityTests(IdentityTests):
    def setUp(self):
        import psycopg
        dsn = os.environ["TALLY_TEST_POSTGRES_DSN"]
        with psycopg.connect(dsn) as c:
            self.assertEqual(c.info.dbname, "tally_ci")
            c.execute("DROP SCHEMA IF EXISTS tallymint_runtime CASCADE")
        env = patch.dict(os.environ, {"TALLY_POSTGRES_DSN": dsn, "TALLY_POSTGRES_EXPERIMENTAL": "1",
                                      "TALLY_POSTGRES_SCHEMA": "tallymint_runtime"})
        env.start()
        self.addCleanup(env.stop)
        super().setUp()
