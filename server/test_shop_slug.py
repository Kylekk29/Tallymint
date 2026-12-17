"""Registration requires an explicit unique login name, separate from the public shop name."""

import json
import os
import re
import secrets
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_app
import test_postgres_runtime

app = test_app.app


class SlugFixture:
    api_class = test_app.ApiTests

    def setUp(self):
        self.enterContext(
            patch.dict(os.environ, TALLY_ACCOUNT_V2="1", TALLY_OPEN_SIGNUP="1")
        )
        for key in ("TALLY_POSTGRES_DSN", "TALLY_POSTGRES_EXPERIMENTAL"):
            os.environ.pop(key, None)
        api = self.api_class()
        self.addCleanup(api.doCleanups)
        api.setUp()
        self.addCleanup(api.tearDown)
        self.call = api.call
        self.enterContext(patch.object(app, "mail_ready", return_value=True))
        self.enterContext(patch.object(app, "send_email"))

    def payload(self, name, user=None, email=None):
        user = user or "login-" + secrets.token_hex(5)
        data = dict(
            v=1,
            id=secrets.token_hex(8).upper(),
            name=name,
            serial=0,
            items=[],
            orders=[],
            moves=[],
            money=[],
            methods=[],
            pre=[],
        )
        return dict(
            user=user,
            password=secrets.token_hex(16),
            email=email or secrets.token_hex(8) + "@example.com",
            file=dict(format="Tallymint-2", user=user, data=data),
        )

    def create(self, body):
        result = self.call("/api/register", "POST", body)
        self.assertEqual(result["status"], "201 Created", result["json"])
        return result

    def verified(self, name, user=None, email=None):
        body = self.payload(name, user=user, email=email)
        with patch.object(app, "send_email") as mail:
            result = self.create(body)
        token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
        confirmed = self.call("/api/auth/verify/confirm", "POST", {"token": token})
        self.assertEqual(confirmed["status"], "200 OK", confirmed["json"])
        return (
            result["json"]["file"],
            result["headers"]["Set-Cookie"].split(";", 1)[0],
        )


class ShopSlugTests(SlugFixture, unittest.TestCase):
    def test_concurrent_same_public_name_gets_distinct_explicit_login_names(self):
        barrier = threading.Barrier(3, timeout=10)

        def register(index):
            body = self.payload("KyleStore", user="same-name-login-" + str(index))
            barrier.wait()
            return self.call("/api/register", "POST", body)

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(register, range(3)))
        self.assertEqual([r["status"] for r in results], ["201 Created"] * 3, results)
        self.assertEqual(
            {r["json"]["file"]["user"] for r in results},
            {"same-name-login-0", "same-name-login-1", "same-name-login-2"},
        )
        with app.db() as c:
            rows = c.execute("SELECT user, document FROM shops").fetchall()
        self.assertEqual(len(rows), 3)
        self.assertEqual(len({row["user"] for row in rows}), 3)

    def test_duplicate_public_names_and_rename_are_allowed(self):
        first, _ = self.verified("KyleStore", user="kyle-one")
        other, cookie = self.verified("Other Store", user="kyle-two")
        read = self.call("/api/shop", cookie=cookie)["json"]
        doc = read["file"]
        doc["data"]["name"] = "ＫｙｌｅＳｔｏｒｅ"
        result = self.call(
            "/api/shop",
            "PUT",
            dict(file=doc, revision=read["revision"], operation_id=str(uuid.uuid4())),
            cookie,
        )
        self.assertEqual(result["status"], "200 OK", result["json"])
        self.assertEqual(
            self.call("/api/shop", cookie=cookie)["json"]["file"]["data"]["name"],
            "ＫｙｌｅＳｔｏｒｅ",
        )
        # Existing duplicate display names remain writable; identity stays the login name.
        read = self.call("/api/shop", cookie=cookie)["json"]
        doc = read["file"]
        doc["data"]["ownerName"] = "Updated owner"
        self.assertEqual(
            self.call(
                "/api/shop",
                "PUT",
                dict(file=doc, revision=read["revision"], operation_id=str(uuid.uuid4())),
                cookie,
            )["status"],
            "200 OK",
        )
        self.assertEqual(doc["user"], other["user"])
        self.assertNotEqual(first["user"], other["user"])
        self.assertEqual((first["user"], other["user"]), ("kyle-one", "kyle-two"))

    def test_login_name_is_explicit_and_unique_while_public_name_can_repeat(self):
        for top, nested in ((None, None), (None, "store"), ("store", None), ("", ""), ("abc", "store")):
            body = self.payload("Shared public name")
            if top is not None:
                body["user"] = top
            else:
                body.pop("user")
            if nested is not None:
                body["file"]["user"] = nested
            else:
                body["file"].pop("user")
            self.assertEqual(
                self.call("/api/register", "POST", body)["status"], "400 Bad Request"
            )
        first = self.payload("Repeated Shop", user="unique-login")
        created = self.create(first)
        self.assertEqual(created["json"]["file"]["user"], "unique-login")
        duplicate_login = self.payload("Different Shop", user="unique-login")
        conflict = self.call("/api/register", "POST", duplicate_login)
        self.assertEqual(conflict["status"], "409 Conflict")
        self.assertEqual((conflict["json"]["code"], conflict["json"]["field"]), ("login_name_taken", "user"))
        self.assertEqual(self.call("/api/register", "POST", duplicate_login)["status"], "409 Conflict")
        duplicate_email = self.payload("Different Shop", user="email-conflict-login", email=first["email"])
        email_conflict = self.call("/api/register", "POST", duplicate_email)
        self.assertEqual(email_conflict["status"], "409 Conflict")
        self.assertEqual((email_conflict["json"]["code"], email_conflict["json"]["field"]), ("email_taken", "email"))
        same_name = self.payload("Repeated Shop", user="another-login")
        self.assertEqual(self.call("/api/register", "POST", same_name)["status"], "201 Created")

    def test_database_identity_uses_login_name_not_public_name(self):
        if self.api_class is not test_app.ApiTests:
            self.skipTest("SQLite schema assertion")
        self.verified("同一公開店名", user="db-login-one")
        self.verified("同一公開店名", user="db-login-two")
        with app.db() as c:
            columns = {row["name"]: row for row in c.execute("PRAGMA table_info(shops)")}
            rows = c.execute("SELECT user, document FROM shops ORDER BY user").fetchall()
        self.assertEqual(columns["user"]["pk"], 1)
        self.assertTrue({"user", "email", "document"}.issubset(columns))
        self.assertEqual([row["user"] for row in rows], ["db-login-one", "db-login-two"])
        self.assertTrue(all(json.loads(row["document"])["data"]["name"] == "同一公開店名" for row in rows))

    def test_invalid_or_reserved_explicit_login_names_are_rejected(self):
        for invalid in ("a", "CON", "lPt1", "name.", "bad name", "香港小店", "x" * 41):
            body = self.payload("Shop", user=invalid)
            self.assertEqual(
                self.call("/api/register", "POST", body)["status"],
                "400 Bad Request",
                invalid,
            )

    def test_ip_and_explicit_login_rate_limits(self):
        body = self.payload("Shop", user="limited-login")
        with app.db() as c:
            for _ in range(app.account_action_limit()):
                self.assertTrue(app.account_action_allowed(c, "limited-login", "register"))
        self.assertEqual(
            self.call("/api/register", "POST", body)["status"], "429 Too Many Requests"
        )
        self.assertEqual(
            self.create(self.payload("Shop", user="fresh-login"))["status"], "201 Created"
        )
        with app.db() as c:
            for _ in range(12):
                app.rate(c, "ip:127.0.0.1")
        self.assertEqual(
            self.call(
                "/api/register", "POST", self.payload("Shop", user="another-fresh-login")
            )["status"],
            "429 Too Many Requests",
        )


@unittest.skipUnless(
    os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL service required"
)
class PostgresShopSlugTests(SlugFixture, unittest.TestCase):
    api_class = test_postgres_runtime.PostgresApiTests
