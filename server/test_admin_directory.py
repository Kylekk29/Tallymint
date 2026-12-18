"""Whole-database admin directory: pagination, search, privacy and access tests."""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import test_app
from test_app import app
import admin_directory


BASE = 1800000000
ADMIN_PASSWORD = "directory-test-admin"
HKT = timezone(timedelta(hours=8))


def hkt_date(timestamp, pattern="%Y-%m-%d"):
    return datetime.fromtimestamp(timestamp, HKT).strftime(pattern)


def all_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from all_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from all_keys(child)


class AdminDirectoryTests(unittest.TestCase):
    call = test_app.ApiTests.call
    makefile = test_app.ApiTests.makefile

    def setUp(self):
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, TALLY_ADMIN_TOKEN=ADMIN_PASSWORD)
        env.start()
        self.addCleanup(env.stop)
        self.records = []

    def login_admin(self):
        result = self.call("/api/admin/login", "POST", {"password": ADMIN_PASSWORD})
        self.assertEqual(result["status"], "200 OK", result["json"])
        return result["headers"]["Set-Cookie"].split(";", 1)[0]

    def query(self, body, cookie="", headers=None):
        return self.call("/api/admin/shops/query", "POST", body, cookie, headers)

    def add_shop(self, user, *, plan="trial", status="trialing", until, verified=1, email="",
                 items=None, serial=0, shop_name=None, owner_name=None, doc_format="Tallymint-2",
                 started=None, extra_customer=False):
        items = [] if items is None else items
        if doc_format == "Tallymint-2":
            data = {
                "v": 1, "id": "A" * 16, "name": shop_name or user, "ownerName": owner_name or "店主",
                "items": [{"id": "ITEM-%04d" % i, "name": "貨品 %d" % i} for i in range(items)],
                "orders": [], "money": [], "methods": [], "pre": [], "moves": [], "serial": serial,
            }
            if extra_customer:
                data["customers"] = [{"name": "PRIVATE_CUSTOMER_SENTINEL", "phone": "+852 9000 0000",
                                      "shippingAddress": "PRIVATE_ADDRESS_SENTINEL"}]
                data["orders"] = [{"customer": "PRIVATE_CUSTOMER_SENTINEL", "memo": "PRIVATE_ORDER_SENTINEL"}]
            document = json.dumps({"format": "Tallymint-2", "user": user, "data": data}, ensure_ascii=False, separators=(",", ":"))
        elif doc_format == "Tallymint-1":
            document = json.dumps({"format": "Tallymint-1", "user": user, "salt": "A" * 24,
                                   "iv": "B" * 16, "blob": "C" * 128})
        else:
            document = "{invalid-json"
        def write(c):
            c.execute("""INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,email_verified,plan,status)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                      (user, "SENSITIVE_SALT_SENTINEL", "SENSITIVE_PW_SENTINEL", document, "", until, 7,
                       email, verified, plan, status))
            if started is not None:
                c.execute("""INSERT INTO trial_records(user,started,until,policy_version,source,created)
                             VALUES(?,?,?,?,?,?)""", (user, started, until, "test-policy", "public_signup", started))
        seed = getattr(self, "_seed_connection", None)
        if seed is None:
            with app.db() as c:
                write(c)
                c.commit()
        else:
            write(seed)
        self.records.append({"user": user, "plan": plan, "status": status, "until": until,
                             "email": email, "email_verified": verified})

    def seed_directory(self):
        with app.db() as c:
            self._seed_connection = c
            try:
                for index in range(1096):
                    self.add_shop("bulk-%04d" % index, plan="trial", status="trialing", until=BASE + 60 * 86400,
                                  email="bulk%04d@example.test" % index, items=1, serial=0,
                                  shop_name="Bulk Shop %04d" % index, owner_name="Bulk Owner %04d" % index,
                                  started=BASE - 100000 - index * 600)
                self.add_shop("alpha-pro", plan="pro", status="active", until=BASE + 20 * 86400,
                              email="alice@example.test", items=5, serial=2, shop_name="Alpha 小店",
                              owner_name="店主阿明", started=BASE - 30 * 86400, extra_customer=True)
                self.add_shop("beta-trial", plan="trial", status="trialing", until=BASE + 3 * 86400,
                              verified=0, email="bob@example.test", items=31, serial=1,
                              shop_name="Beta 小店", owner_name="店主小美", started=BASE - 2 * 86400)
                self.add_shop("gamma-lapsed", plan="max", status="expired", until=BASE + 10 * 86400,
                              email="gamma@example.test", items=100, serial=50, shop_name="Gamma 店",
                              owner_name="店主志強", started=BASE - 6 * 86400)
                self.add_shop("delta-soon", plan="starter", status="active", until=BASE + 7 * 86400,
                              email="delta@example.test", items=10, serial=20, shop_name="Delta 店",
                              owner_name="店主大文", started=BASE - 3 * 86400)
                self.add_shop("epsilon-pastdue", plan="max", status="past_due", until=BASE + 20 * 86400,
                              email="", items=0, serial=0, shop_name="沒有電郵店", owner_name="店主未知",
                              started=BASE - 4 * 86400)
                self.add_shop("zeta-legacy", plan="business", status="active", until=BASE + 5 * 86400,
                              verified=0, email="legacy-owner@example.test", doc_format="Tallymint-1",
                              started=BASE - 7 * 86400)
                self.add_shop("eta-invalid", plan="mystery", status="active", until=BASE + 40 * 86400,
                              email="mystery@example.test", doc_format="invalid", started=BASE - 8 * 86400)
                self.add_shop("theta-percent", plan="trial", status="trialing", until=BASE + 50 * 86400,
                              email="theta@example.test", items=0, serial=0, shop_name="100% 折扣店",
                              owner_name="店主_測試", started=BASE - 5 * 86400)
                self.add_shop("zz-late-shop", plan="trial", status="trialing", until=BASE + 9 * 86400,
                              email="late-owner@example.test", items=3, serial=4, shop_name="遠端店舖",
                              owner_name="遠端店主", started=BASE - 10 * 86400)
            finally:
                del self._seed_connection
            c.execute("""INSERT INTO entitlement_grants(shop_id,source_type,source_id,plan,benefit,
                         effective_start,effective_end,units,state,snapshot,created_by,created)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                      ("alpha-pro", "admin", "directory-test-grant", "pro", "setup-import",
                       BASE - 200, BASE + 20 * 86400, 3, "active", "{}", "director", BASE - 100))
            c.execute("""INSERT INTO sessions(hash,user,expires,session_id,created,device)
                         VALUES(?,?,?,?,?,?)""",
                      ("1" * 64, "alpha-pro", BASE + 3600, "a" * 32, BASE - 100, "test browser"))
            c.execute("""INSERT INTO billing_requests(request_id,shop_id,plan,period_days,base_minor,
                         discount_minor,payable_minor,currency,policy_version,method,status,quoted_until,
                         verified_reference,coupon_code,payment_snapshot,created,updated,submitted_at,receipt_no)
                         VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      ("11111111-1111-1111-1111-111111111111", "alpha-pro", "pro", 31, 6800, 0, 6800,
                       "HKD", "test-policy", "FPS", "approved", BASE + 3600, "SENSITIVE-BANK-REF",
                       "SENSITIVE-COUPON", "SENSITIVE-PAYMENT-SNAPSHOT", BASE - 500, BASE - 200, BASE - 300,
                       "TM-RCPT-TEST-1"))
            c.commit()

    def expected_stats(self):
        records = self.records
        active = [r for r in records if r["until"] > BASE and r["status"] in ("active", "trialing")]
        def count(predicate):
            return sum(1 for r in records if predicate(r))
        soon = BASE + 7 * 86400
        plans = {plan: 0 for plan in (*admin_directory.PLAN_ORDER, "other")}
        for record in active:
            plans[record["plan"] if record["plan"] in admin_directory.PLAN_ORDER else "other"] += 1
        return {
            "scope": "global_all_registered_shops", "total": len(records), "active": len(active),
            "trial": sum(1 for r in active if r["plan"] == "trial"),
            "subscription": sum(1 for r in active if r["plan"] in admin_directory.PAID_PLANS),
            "soon": sum(1 for r in active if r["until"] <= soon),
            "expired": len(records) - len(active),
            "unverified": count(lambda r: not r["email_verified"]),
            "verified": count(lambda r: bool(r["email_verified"])),
            "deletion_scheduled": count(lambda r: r["status"] == "deletion_scheduled"),
            "active_by_plan": plans,
            "expiry_bins": {
                "0_7": sum(1 for r in active if r["until"] <= soon),
                "8_14": sum(1 for r in active if soon < r["until"] <= BASE + 14 * 86400),
                "15_30": sum(1 for r in active if BASE + 14 * 86400 < r["until"] <= BASE + 30 * 86400),
                "31_plus": sum(1 for r in active if r["until"] > BASE + 30 * 86400),
            },
        }

    def collect(self, cookie, **body):
        users, page = [], 1
        while True:
            result = self.query(dict(body, page=page, page_size=100), cookie)
            self.assertEqual(result["status"], "200 OK", result["json"])
            payload = result["json"]
            users.extend(item["user"] for item in payload["shops"])
            if page >= payload["pagination"]["pages"]:
                return users, payload
            page += 1

    def test_full_database_search_filters_sort_and_global_stats(self):
        self.seed_directory()
        with patch.object(app, "now", return_value=BASE):
            admin = self.login_admin()
            second = self.query({"page": 2, "page_size": 20, "sort": "account"}, admin)
            self.assertEqual(second["status"], "200 OK", second["json"])
            self.assertEqual(second["json"]["pagination"]["total"], 1105)
            self.assertEqual(second["json"]["pagination"]["pages"], 56)
            self.assertEqual(second["json"]["pagination"]["page"], 2)
            self.assertEqual(second["json"]["shops"][0]["user"], "bulk-0018")
            self.assertIn("operations", second["json"])
            self.assertNotIn("truncated", second["json"])

            for query, expected in (
                ("zz-late", {"zz-late-shop"}),
                ("遠端店舖", {"zz-late-shop"}),
                ("遠端店主", {"zz-late-shop"}),
                ("alice@example.test", {"alpha-pro"}),
                ("ALICE@EXAMPLE.TEST", {"alpha-pro"}),
                ("setup-import", {"alpha-pro"}),
                # An expired shop is on the free plan, so its old usage can exceed that quota too.
                ("超額", {"beta-trial", "gamma-lapsed"}),
                ("100%", {"theta-percent"}),
                ("%", {"theta-percent"}),
            ):
                result = self.query({"q": query, "page_size": 100}, admin)
                self.assertEqual(result["status"], "200 OK", (query, result["json"]))
                users = {item["user"] for item in result["json"]["shops"]}
                self.assertEqual(users, expected, query)
                self.assertNotIn("alice@example.test", result["body"].decode())
                self.assertNotIn("late-owner@example.test", result["body"].decode())

            # Complete email is searchable, but partial email is not a search oracle.
            for partial in ("alice@", "late-owner", "example.test"):
                result = self.query({"q": partial}, admin)
                self.assertEqual(result["status"], "200 OK")
                self.assertNotIn(partial, {item["user"] for item in result["json"]["shops"]})
            email_search = self.query({"q": "alice@example.test"}, admin)
            self.assertNotIn(b"PRIVATE_CUSTOMER_SENTINEL", email_search["body"])
            self.assertNotIn(b"SENSITIVE_PW_SENTINEL", email_search["body"])
            with app.db() as c:
                audit_text = " ".join(" ".join(str(x) for x in row) for row in
                                      c.execute("SELECT action,target,detail FROM admin_audit"))
                self.assertNotIn("alice@example.test", audit_text)
            injection = self.query({"q": "' OR 1=1 --"}, admin)
            self.assertEqual(injection["status"], "200 OK")
            self.assertEqual(injection["json"]["shops"], [])

            date_search = self.query({"q": hkt_date(BASE - 10 * 86400)}, admin)
            self.assertIn("zz-late-shop", {item["user"] for item in date_search["json"]["shops"]})

            expected_stats = self.expected_stats()
            unfiltered = self.collect(admin)
            self.assertEqual(len(unfiltered[0]), 1105)
            self.assertEqual(len(set(unfiltered[0])), 1105)
            self.assertEqual(unfiltered[1]["stats"], expected_stats)
            filtered = self.query({"q": "zz-late", "page_size": 100}, admin)
            self.assertEqual(filtered["json"]["pagination"]["total"], 1)
            self.assertEqual(filtered["json"]["stats"], expected_stats)

            for filter_name, predicate in (
                ("trial", lambda r: r["until"] > BASE and r["status"] in ("active", "trialing") and r["plan"] == "trial"),
                ("subscription", lambda r: r["until"] > BASE and r["status"] in ("active", "trialing") and r["plan"] in admin_directory.PAID_PLANS),
                ("soon", lambda r: r["until"] > BASE and r["status"] in ("active", "trialing") and r["until"] <= BASE + 7 * 86400),
                ("expired", lambda r: not (r["until"] > BASE and r["status"] in ("active", "trialing"))),
                ("unverified", lambda r: not r["email_verified"]),
            ):
                users, payload = self.collect(admin, filter=filter_name)
                expected_users = [r["user"] for r in self.records if predicate(r)]
                self.assertEqual(set(users), set(expected_users), filter_name)
                self.assertEqual(len(users), len(expected_users), filter_name)
                self.assertEqual(payload["pagination"]["total"], len(expected_users))
                self.assertEqual(payload["stats"], expected_stats)

            sorted_expiry, payload = self.collect(admin, sort="expiry")
            expected_order = [r["user"] for r in sorted(self.records, key=lambda r: (r["until"], r["user"]))]
            self.assertEqual(sorted_expiry, expected_order)
            self.assertEqual(payload["stats"], expected_stats)

            over = self.query({"usage": "over", "page_size": 100}, admin)
            self.assertEqual({item["user"] for item in over["json"]["shops"]}, {"beta-trial", "gamma-lapsed"})
            unknown = self.query({"usage": "unknown", "page_size": 100}, admin)
            self.assertEqual({item["user"] for item in unknown["json"]["shops"]}, {"zeta-legacy", "eta-invalid"})
            self.assertEqual(unknown["json"]["stats"], expected_stats)

            # Query validation is bounded and never echoes raw input.
            for invalid in (
                {"page": 0}, {"page_size": 0}, {"page_size": 101}, {"filter": "bogus"},
                {"sort": "bogus"}, {"usage": "bogus"}, {"q": 5}, {"q": "a\nb"},
                {"q": "x" * 161}, {"q": "1 2 3 4 5 6 7 8 9"}, {"unknown": True},
            ):
                bad = self.query(invalid, admin)
                self.assertEqual(bad["status"], "400 Bad Request", invalid)
                self.assertNotIn(b"alice@example.test", bad["body"])

            compat = self.call("/api/admin/shops", cookie=admin)
            self.assertEqual(compat["status"], "200 OK")
            self.assertEqual(compat["json"]["pagination"]["total"], 1105)
            self.assertEqual(len(compat["json"]["shops"]), 20)
            with app.db() as c:
                indexes = {row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='index'")}
                self.assertTrue({"shops_plan_status_until_user", "shops_status_until_user",
                                 "shops_email_verified_user", "sessions_user_created"} <= indexes)

    def test_detail_is_minimised_explicit_and_marks_unknowns(self):
        self.seed_directory()
        with patch.object(app, "now", return_value=BASE):
            admin = self.login_admin()
            detail = self.call("/api/admin/shops/alpha-pro", cookie=admin)
            self.assertEqual(detail["status"], "200 OK", detail["json"])
            payload = detail["json"]
            self.assertEqual(payload["shop_name"], "Alpha 小店")
            self.assertEqual(payload["owner_name"], "店主阿明")
            self.assertNotIn("email", payload)
            self.assertEqual(payload["email_mask"], "a***@e***.test")
            self.assertEqual(payload["usage"]["status"], "available")
            self.assertEqual(payload["usage"]["items"]["used"], 5)
            self.assertEqual(payload["usage"]["orders"]["used"], 2)
            self.assertGreater(payload["usage"]["document_bytes"]["used"], 0)
            self.assertEqual(payload["trial"]["source"], "public_signup")
            self.assertEqual(payload["grants"][0]["benefit"], "setup-import")
            self.assertEqual(payload["grants"][0]["used_units"], 0)
            self.assertEqual(payload["recent_payments"][0]["receipt_no"], "TM-RCPT-TEST-1")
            self.assertEqual(payload["security"]["last_login_at"], BASE - 100)
            self.assertEqual(payload["security"]["active_sessions"], 1)
            self.assertTrue(payload["capabilities"]["manage"])
            body = detail["body"].decode()
            for forbidden in ("alice@example.test", "PRIVATE_CUSTOMER_SENTINEL", "PRIVATE_ADDRESS_SENTINEL",
                              "PRIVATE_ORDER_SENTINEL", "SENSITIVE_PW_SENTINEL", "SENSITIVE_SALT_SENTINEL",
                              "SENSITIVE-BANK-REF", "SENSITIVE-COUPON", "SENSITIVE-PAYMENT-SNAPSHOT"):
                self.assertNotIn(forbidden, body)
            forbidden_keys = {"pw", "salt", "document", "iv", "secret", "hash", "seed", "invite",
                              "verified_reference", "declared_reference", "payment_snapshot", "proof",
                              "filename", "stripe_customer", "stripe_subscription"}
            self.assertFalse(forbidden_keys & set(all_keys(payload)))

            legacy = self.call("/api/admin/shops/zeta-legacy", cookie=admin)
            self.assertEqual(legacy["status"], "200 OK", legacy["json"])
            self.assertEqual(legacy["json"]["document_state"], "legacy_encrypted")
            self.assertEqual(legacy["json"]["usage"]["status"], "legacy_encrypted")
            self.assertIsNone(legacy["json"]["usage"]["items"]["used"])
            self.assertIsNone(legacy["json"]["usage"]["orders"]["used"])
            self.assertIsNone(legacy["json"]["shop_name"])
            self.assertEqual(legacy["json"]["usage"]["level"], "unknown")

            invalid = self.call("/api/admin/shops/eta-invalid", cookie=admin)
            self.assertEqual(invalid["status"], "200 OK", invalid["json"])
            self.assertEqual(invalid["json"]["document_state"], "invalid_document")
            self.assertEqual(invalid["json"]["usage"]["status"], "invalid_document")
            self.assertIsNone(invalid["json"]["usage"]["items"]["used"])
            self.assertEqual(invalid["json"]["effective_plan"], "mystery")
            self.assertNotIn("error", invalid["json"])

            self.assertEqual(self.call("/api/admin/shops/no-such-shop", cookie=admin)["status"], "404 Not Found")
            self.assertEqual(self.call("/api/admin/shops/bad%20name", cookie=admin)["status"], "404 Not Found")
            without = self.query({"q": "alpha"})
            self.assertEqual(without["status"], "403 Forbidden")
            self.assertEqual(self.call("/api/admin/shops/alpha-pro")["status"], "403 Forbidden")
            csrf = self.query({"q": "alpha"}, admin, {"HTTP_ORIGIN": "https://evil.example"})
            self.assertEqual(csrf["status"], "403 Forbidden")
            self.assertNotIn("shops", csrf["json"])

            with app.db() as c:
                auditor = admin_directory.query(app, c, {"q": "alpha"}, role="auditor")
            self.assertFalse(auditor["capabilities"]["manage"])
            self.assertEqual(auditor["shops"][0]["user"], "alpha-pro")

            test_app.ApiTests.register(self, "merchant")
            self.assertEqual(self.query({"q": "alpha"}, self.cookie)["status"], "403 Forbidden")
            self.assertEqual(self.call("/api/admin/shops/alpha-pro", cookie=self.cookie)["status"], "403 Forbidden")


if __name__ == "__main__":
    unittest.main()
