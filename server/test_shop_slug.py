"""Registration allocates shop identifiers under the database writer lock."""

import json
import os
import secrets
import threading
import unittest
import re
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

    def payload(self, name):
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
            password=secrets.token_hex(16),
            email=secrets.token_hex(8) + "@example.com",
            file=dict(format="Tallymint-2", data=data),
        )

    def create(self, body):
        result = self.call("/api/register", "POST", body)
        self.assertEqual(result["status"], "201 Created")
        return result["json"]["file"]["user"]

    def test_concurrent_same_name_only_one_succeeds(self):
        barrier = threading.Barrier(3, timeout=10)

        def register(name):
            body = self.payload(name)
            barrier.wait()
            return self.call("/api/register", "POST", body)

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(
                pool.map(register, ("KyleStore", "  kylestore  ", "ＫＹＬＥＳＴＯＲＥ"))
            )
        self.assertCountEqual(
            [r["status"] for r in results],
            ["201 Created", "409 Conflict", "409 Conflict"],
        )
        with app.db() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM shops").fetchone()[0], 1)

    def test_rename_conflict_and_existing_duplicate_compatibility(self):
        def verified(name):
            with patch.object(app, "send_email") as mail:
                result = self.call("/api/register", "POST", self.payload(name))
            self.assertEqual(result["status"], "201 Created")
            token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(
                1
            )
            self.assertEqual(
                self.call("/api/auth/verify/confirm", "POST", {"token": token})[
                    "status"
                ],
                "200 OK",
            )
            return result["json"]["file"], result["headers"]["Set-Cookie"].split(
                ";", 1
            )[0]

        first, _ = verified("KyleStore")
        other, cookie = verified("Other Store")
        read = self.call("/api/shop", cookie=cookie)["json"]
        doc = read["file"]
        doc["data"]["name"] = "ＫｙｌｅＳｔｏｒｅ"
        result = self.call(
            "/api/shop",
            "PUT",
            dict(file=doc, revision=read["revision"], operation_id=str(uuid.uuid4())),
            cookie,
        )
        self.assertEqual(result["status"], "400 Bad Request")
        self.assertEqual(
            self.call("/api/shop", cookie=cookie)["json"]["file"]["data"]["name"],
            "Other Store",
        )
        # Simulate a historical duplicate created before uniqueness was enforced.
        with app.db() as c:
            c.execute(
                "UPDATE shops SET document=? WHERE user=?",
                (json.dumps(doc), other["user"]),
            )
        read = self.call("/api/shop", cookie=cookie)["json"]
        doc = read["file"]
        doc["data"]["ownerName"] = "Updated owner"
        self.assertEqual(
            self.call(
                "/api/shop",
                "PUT",
                dict(
                    file=doc, revision=read["revision"], operation_id=str(uuid.uuid4())
                ),
                cookie,
            )["status"],
            "200 OK",
        )
        doc["data"]["name"] = "New unique name"
        self.assertEqual(
            self.call(
                "/api/shop",
                "PUT",
                dict(
                    file=doc,
                    revision=read["revision"] + 1,
                    operation_id=str(uuid.uuid4()),
                ),
                cookie,
            )["status"],
            "200 OK",
        )
        self.assertEqual(doc["user"], other["user"])
        self.assertNotEqual(first["user"], other["user"])


class ShopSlugTests(SlugFixture, unittest.TestCase):
    def test_safe_fallback_and_bounded_suffix(self):
        for name in ("香港小店", "CON", "lPt1", "Admin", "A"):
            self.assertRegex(self.create(self.payload(name)), r"^shop-[0-9a-f]{12}$")
        self.assertEqual(self.create(self.payload("Z" * 80)), "z" * 40)
        self.assertEqual(
            self.call("/api/register", "POST", self.payload("z" * 80))["status"],
            "409 Conflict",
        )
        self.assertEqual(self.create(self.payload("Z" * 79 + "X")), "z" * 38 + "-2")

    def test_distinct_names_may_have_same_slug_base(self):
        self.assertEqual(self.create(self.payload("Café Co")), "cafe-co")
        self.assertEqual(self.create(self.payload("cafe--co")), "cafe-co-2")
        self.assertEqual(
            self.call("/api/register", "POST", self.payload("Cafe\u0301  Co"))[
                "status"
            ],
            "409 Conflict",
        )
        self.assertRegex(self.create(self.payload("香港小店")), r"^shop-[0-9a-f]{12}$")
        self.assertEqual(
            self.call("/api/register", "POST", self.payload("香港小店"))["status"],
            "409 Conflict",
        )

    def test_bounded_number_search_uses_random_fallback(self):
        with app.db() as c:
            taken = ["shop"] + ["shop-" + str(i) for i in range(2, 21)]
            c.executemany(
                "INSERT INTO shops(user,salt,pw,document,iv,until) VALUES(?,'','','{}','',0)",
                [(user,) for user in taken],
            )
        self.assertRegex(self.create(self.payload("Shop")), r"^shop-[0-9a-f]{12}$")
        self.assertEqual(self.create(self.payload("kk")), "kk")
        self.assertEqual(self.create(self.payload("kk!")), "kk-2")

    def test_both_user_keys_must_be_omitted_or_match(self):
        for top, nested in (
            (None, "store"),
            ("store", None),
            ("abc", "store"),
            ("", ""),
        ):
            body = self.payload("Store")
            if top is not None:
                body["user"] = top
            if nested is not None:
                body["file"]["user"] = nested
            self.assertEqual(
                self.call("/api/register", "POST", body)["status"], "400 Bad Request"
            )
        explicit = self.payload("Store")
        explicit["user"] = explicit["file"]["user"] = "chosen"
        self.assertEqual(self.create(explicit), "chosen")
        self.assertEqual(self.create(self.payload("Chosen")), "chosen-2")

    def test_ip_and_mailbox_limits_without_shared_blank_user(self):
        body = self.payload("Shop")
        with app.db() as c:
            for _ in range(12):
                app.rate(c, "user:")
                app.rate(c, "signup-email:" + app.digest(body["email"]))
        self.assertEqual(
            self.call("/api/register", "POST", body)["status"], "429 Too Many Requests"
        )
        self.assertEqual(self.create(self.payload("Shop")), "shop")
        with app.db() as c:
            for _ in range(12):
                app.rate(c, "ip:127.0.0.1")
        self.assertEqual(
            self.call("/api/register", "POST", self.payload("Shop"))["status"],
            "429 Too Many Requests",
        )


@unittest.skipUnless(
    os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL service required"
)
class PostgresShopSlugTests(SlugFixture, unittest.TestCase):
    api_class = test_postgres_runtime.PostgresApiTests
