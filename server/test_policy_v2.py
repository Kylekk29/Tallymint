"""Commercial policy v2: plans, 31-day month, payment methods, snapshots, retention and coupon limits."""

import base64
import os
import re
import secrets
import unittest
import uuid
from unittest.mock import patch

import test_app
import commercial_policy
import commercial_codes

app = test_app.app
QR = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Zl1sAAAAASUVORK5CYII="
PNG = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nproof-data").decode()
METHODS = {
    "FPS": {"enabled": True, "label": "FPS", "ref": "TEST-FPS", "qr": ""},
    "ALIPAYHK": {"enabled": True, "label": "AlipayHK", "ref": "TEST-ALIPAY", "qr": ""},
    "BANK": {"enabled": True, "label": "Bank", "ref": "TEST-BANK", "qr": ""},
}


class PolicyV2Tests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ,
            TALLY_ACCOUNT_V2="1",
            TALLY_OPEN_SIGNUP="1",
            TALLY_MFA_KEY=base64.b64encode(secrets.token_bytes(32)).decode(),
            TALLY_ADMIN_TOKEN="admin-secret-test-0123456789abcdef",
        )
        env.start()
        self.addCleanup(env.stop)
        for key in ("TALLY_POSTGRES_DSN", "TALLY_POSTGRES_EXPERIMENTAL", "TALLY_S3_BUCKET"):
            os.environ.pop(key, None)
        api = test_app.ApiTests()
        api.setUp()
        self.addCleanup(api.tearDown)
        self.call = api.call
        self.password = secrets.token_hex(16)
        login = self.call("/api/admin/login", "POST", {"password": "admin-secret-test-0123456789abcdef"})
        self.assertEqual(login["status"].split()[0], "200")
        self.admin = login["headers"]["Set-Cookie"].split(";", 1)[0]

    def register(self, user):
        doc = {
            "format": "Tallymint-2",
            "user": user,
            "data": {"v": 1, "id": secrets.token_hex(8).upper(), "name": "Shop " + user, "serial": 0,
                     "items": [], "orders": [], "money": [], "methods": [], "pre": [], "moves": []},
        }
        with patch.object(app, "mail_ready", return_value=True), patch.object(app, "send_email") as mail:
            result = self.call("/api/register", "POST", {
                "user": user, "password": self.password, "email": user + "@example.test", "file": doc})
        self.assertEqual(result["status"], "201 Created", result)
        token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
        cookie = result["headers"]["Set-Cookie"].split(";", 1)[0]
        self.assertEqual(self.call("/api/auth/verify/confirm", "POST", {"token": token})["status"], "200 OK")
        return cookie

    def grant(self, user, plan, days=10):
        result = self.call("/api/admin/shops/" + user + "/grant", "POST", {"plan": plan, "days": days}, self.admin)
        self.assertEqual(result["status"], "200 OK", result)

    def configure_methods(self, methods=None, version="test-methods-1", extra=None):
        policy = self.call("/api/admin/policy", cookie=self.admin)["json"]["policy"]
        candidate = {**policy, "pricing_approved": True, "payment_methods": methods if methods is not None else METHODS}
        if extra:
            candidate.update(extra)
        result = self.call("/api/admin/policy", "POST", {"version": version, "policy": candidate}, self.admin)
        self.assertEqual(result["status"], "200 OK", result)
        return result["json"]["policy"]

    def test_default_policy_plans_prices_period_and_limits(self):
        with app.db() as c:
            policy = commercial_policy.active(c)
        self.assertEqual(policy["trial_days"], 14)
        self.assertEqual(policy["billing_period_days"], 31)
        self.assertEqual(policy["month_definition"], "31_days")
        self.assertEqual(policy["retention_days"], 90)
        self.assertEqual(policy["backup_retention_days"], 30)
        self.assertFalse(policy["pricing_approved"])
        self.assertEqual(policy["plan_prices"], {"pro": 2900, "max": 5900})
        self.assertEqual(policy["plans"]["trial"]["products"], 30)
        self.assertEqual(policy["plans"]["pro"]["products"], 300)
        self.assertEqual(policy["plans"]["max"]["products"], 500)
        self.assertTrue(policy["plans"]["ultra"]["contact_sales"])
        self.assertIsNone(policy["plans"]["ultra"]["products"])
        self.assertIsNone(policy["plans"]["ultra"]["price_minor"])
        self.assertEqual(set(policy["payment_methods"]), {"FPS", "ALIPAYHK"})
        self.assertNotIn("starter", policy["plan_prices"])
        options = self.call("/api/signup/options")["json"]
        self.assertEqual(options["policy"]["billing_period_days"], 31)
        self.assertEqual(options["policy"]["plans"]["pro"]["products"], 300)
        cookie = self.register("limitshop")
        ent = self.call("/api/entitlement", cookie=cookie)["json"]
        self.assertEqual(ent["limits"], {"items": 30, "orders": -1})
        for plan, items in (("pro", 300), ("max", 500), ("ultra", -1)):
            self.grant("limitshop", plan)
            ent = self.call("/api/entitlement", cookie=cookie)["json"]
            self.assertEqual(ent["plan"], plan)
            self.assertEqual(ent["limits"]["items"], items)

    def test_ultra_sentinel_is_unlimited_but_pro_is_capped(self):
        def items(count):
            return [{"id": "I%03d" % i, "sku": "SKU%03d" % i, "name": "Item %d" % i,
                     "color": "c%d" % i, "size": "s", "price": 100, "cost": 0, "stock": 0, "low": 0}
                    for i in range(count)]
        customer = self.register("caps")
        doc = self.call("/api/shop", cookie=customer)["json"]
        self.grant("caps", "pro")
        doc["file"]["data"]["items"] = items(301)
        capped = self.call("/api/shop", "PUT", {"file": doc["file"], "revision": doc["revision"],
                                               "operation_id": str(uuid.uuid4())}, customer)
        self.assertEqual(capped["status"].split()[0], "413")
        self.grant("caps", "ultra")
        doc = self.call("/api/shop", cookie=customer)["json"]
        doc["file"]["data"]["items"] = items(301)
        allowed = self.call("/api/shop", "PUT", {"file": doc["file"], "revision": doc["revision"],
                                                "operation_id": str(uuid.uuid4())}, customer)
        self.assertEqual(allowed["status"].split()[0], "200", allowed)

    def test_legacy_plan_limits_are_preserved_across_policy_changes(self):
        legacy = self.register("legacypro")
        self.grant("legacypro", "pro")
        with app.db() as c:
            c.execute("DELETE FROM shop_entitlement_snapshots WHERE user='legacypro'")
            c.execute("UPDATE shops SET plan='pro',status='active',until=? WHERE user='legacypro'", (app.now() + 100 * 86400,))
        app.init()
        ent = self.call("/api/entitlement", cookie=legacy)["json"]
        self.assertEqual(ent["limits"]["items"], 2000)
        self.configure_methods(METHODS, version="lower-pro", extra={"plans": {**commercial_policy.DEFAULT_POLICY["plans"], "pro": {"name": "Pro", "products": 100, "price_minor": 2900, "contact_sales": False}}})
        ent = self.call("/api/entitlement", cookie=legacy)["json"]
        self.assertEqual(ent["limits"]["items"], 2000)
        self.register("newpro")
        self.grant("newpro", "pro")
        with app.db() as c:
            row = c.execute("SELECT * FROM shops WHERE user='newpro'").fetchone()
        ent = self.call("/api/entitlement", cookie=self.call("/api/login", "POST", {"user": "newpro", "password": self.password})["headers"]["Set-Cookie"].split(";", 1)[0])["json"]
        self.assertEqual(ent["limits"]["items"], 100)

    def test_unconfigured_payment_method_is_rejected(self):
        self.configure_methods(commercial_policy.DEFAULT_POLICY["payment_methods"], version="approved-no-method")
        customer = self.register("unconfigured")
        before = self.call("/api/billing/requests", cookie=customer)["json"]["requests"]
        rejected = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": "FPS"}, customer)
        self.assertEqual(rejected["status"].split()[0], "409")
        self.assertIn("收款", rejected["json"]["error"])
        after = self.call("/api/billing/requests", cookie=customer)["json"]["requests"]
        self.assertEqual(len(before), len(after))
        self.configure_methods(METHODS, version="configured-methods")
        created = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": "FPS"}, customer)
        self.assertEqual(created["status"], "201 Created", created)
        quoted = self.call("/api/billing/requests", "POST", {"plan": "pro", "code": ""}, customer)["json"]["request"]
        self.configure_methods({"FPS": {"enabled": True, "label": "FPS", "ref": "", "qr": ""}}, version="empty-fps")
        confirmed = self.call("/api/billing/requests/confirm", "POST", {"request_id": quoted["request_id"], "method": "FPS"}, customer)
        self.assertEqual(confirmed["status"].split()[0], "409")

    def test_admin_policy_preserves_old_quotes_receipts_and_grants(self):
        self.configure_methods(METHODS, version="before-price-change")
        customer = self.register("historicshop")
        created = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": "FPS"}, customer)["json"]["request"]
        uploaded = self.call("/api/billing/requests/proof", "POST", {
            "request_id": created["request_id"], "data": PNG, "filename": "receipt.png",
            "declared_reference": "FPS-REF-1", "declared_amount_minor": 2900}, customer)
        self.assertEqual(uploaded["status"].split()[0], "200", uploaded)
        approved = self.call("/api/admin/billing/requests/approve", "POST", {
            "request_id": created["request_id"], "verified_reference": "BANK-REF-1",
            "verified_amount_minor": 2900}, self.admin)
        self.assertEqual(approved["status"].split()[0], "200", approved)
        old_receipt = approved["json"]["result"]["receipt"]
        self.assertEqual(old_receipt["amount_minor"], 2900)
        self.assertEqual(old_receipt["period_days"], 31)
        new_methods = {**METHODS, "FPS": {"enabled": True, "label": "FPS", "ref": "NEW-FPS", "qr": ""}}
        self.configure_methods(new_methods, version="after-method-change")
        old_request = self.call("/api/billing/requests/" + created["request_id"], cookie=customer)["json"]["request"]
        self.assertEqual(old_request["payment_snapshot"]["config"]["ref"], "TEST-FPS")
        self.configure_methods(new_methods, version="after-price-change", extra={
            "standard_price_minor": 9900,
            "plans": {**commercial_policy.DEFAULT_POLICY["plans"], "pro": {"name": "Pro", "products": 300, "price_minor": 9900, "contact_sales": False}},
            "plan_prices": {"pro": 9900, "max": 5900},
        })
        old_request = self.call("/api/billing/requests/" + created["request_id"], cookie=customer)["json"]["request"]
        self.assertEqual(old_request["base_minor"], 2900)
        self.assertEqual(old_request["receipt"]["amount_minor"], 2900)
        self.assertEqual(old_request["payment_snapshot"]["config"]["ref"], "TEST-FPS")
        new_request = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": "FPS"}, customer)["json"]["request"]
        self.assertEqual(new_request["base_minor"], 9900)
        self.assertEqual(new_request["payment_snapshot"]["config"]["ref"], "NEW-FPS")
        grants = self.call("/api/commercial/account", cookie=customer)["json"]["grants"]
        self.assertEqual(grants[0]["snapshot"]["amount_minor"], 2900)

    def test_coupon_separates_shop_usage_shop_limit_and_cycles(self):
        now = app.now()
        body = {"name": "Shop cap", "code": "SHOPCAP", "kind": "percent", "bps": 1000,
                "valid_from": now - 10, "valid_to": now + 3600, "max_uses": 10, "max_shops": 1,
                "per_shop_limit": 5, "eligible_plan": "pro", "eligible_first_payment": False,
                "cycle_limit": 3}
        created = self.call("/api/admin/coupons", "POST", body, self.admin)
        self.assertEqual(created["status"], "201 Created", created)
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            policy = commercial_policy.active(c)
            quote = commercial_codes.quote_coupon(c, "SHOPCAP", "pro", 2900, "shopA", now, policy)
            self.assertEqual(quote["cycle_limit"], 3)
            self.assertEqual(quote["max_shops"], 1)
            self.assertEqual(quote["remaining_shops"], 1)
            op = str(uuid.uuid4())
            commercial_codes.reserve_coupon(c, "SHOPCAP", "pro", 2900, "shopA", op, now + 600, now, policy)
            commercial_codes.consume_coupon(c, op, now + 1)
            again = commercial_codes.quote_coupon(c, "SHOPCAP", "pro", 2900, "shopA", now + 2, policy)
            self.assertEqual(again["remaining_shop"], 4)
            policy = {**policy, "coupon_cycles_approved": True}
            approved_cycles = commercial_codes.quote_coupon(c, "SHOPCAP", "pro", 2900, "shopA", now + 2, policy)
            self.assertEqual(approved_cycles["remaining_shop"], 2)
            for cycle in range(2):
                operation = str(uuid.uuid4())
                commercial_codes.reserve_coupon(c, "SHOPCAP", "pro", 2900, "shopA", operation, now + 600, now + 2, policy)
                commercial_codes.consume_coupon(c, operation, now + 3)
            with self.assertRaises(ValueError):
                commercial_codes.quote_coupon(c, "SHOPCAP", "pro", 2900, "shopA", now + 4, policy)
            with self.assertRaises(ValueError):
                commercial_codes.quote_coupon(c, "SHOPCAP", "pro", 2900, "shopB", now + 2, policy)
            c.commit()
        listing = self.call("/api/admin/coupons", cookie=self.admin)["json"]["coupons"]
        row = next(x for x in listing if x["code"] == "SHOPCAP")
        self.assertEqual(row["max_shops"], 1)
        self.assertEqual(row["shops_used"], 1)
        self.assertEqual(row["cycle_limit"], 3)

    def test_igshop50_launch_coupon_seeds_50_shops_and_50_uses(self):
        self.configure_methods()
        cookie = self.register("igshopbuyer")
        quote = self.call("/api/commercial/coupon/quote", "POST", {"code": "IGSHOP50", "plan": "pro"}, cookie)
        self.assertEqual(quote["status"], "200 OK", quote)
        q = quote["json"]["quote"]
        self.assertEqual(q["discount_minor"], 1450)
        self.assertEqual(q["payable_minor"], 1450)
        self.assertEqual(q["max_shops"], 50)
        self.assertEqual(q["remaining_shops"], 50)
        self.assertEqual(q["cycle_limit"], 3)
        listing = self.call("/api/admin/coupons", cookie=self.admin)["json"]["coupons"]
        row = next(x for x in listing if x["code"] == "IGSHOP50")
        self.assertEqual(row["max_uses"], 50)
        self.assertEqual(row["max_shops"], 50)
        self.assertEqual(row["per_shop_limit"], 3)
        self.assertEqual(row["cycle_limit"], 3)
        self.assertEqual(row["bps"], 5000)

    def test_admin_policy_version_and_payment_methods_validation(self):
        with app.db() as c:
            before = commercial_policy.active(c)
            versions_before = c.execute("SELECT COUNT(*) FROM commercial_policy_versions").fetchone()[0]
        candidate = {**before, "payment_instructions": "請於 24 小時內付款並上載證明。",
                     "payment_methods": {"FPS": {"enabled": True, "label": "轉數快 FPS", "ref": "FPS-1234567", "qr": QR},
                                         "ALIPAYHK": {"enabled": True, "label": "AlipayHK", "ref": "85290000000", "qr": ""}}}
        saved = self.call("/api/admin/policy", "POST", {"version": "2026-12-16.1", "policy": candidate}, self.admin)
        self.assertEqual(saved["status"], "200 OK", saved)
        with app.db() as c:
            old = c.execute("SELECT policy FROM commercial_policy_versions WHERE version=?", (before["version"],)).fetchone()[0]
            self.assertNotIn("FPS-1234567", old)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM commercial_policy_versions").fetchone()[0], versions_before + 1)
        self.call("/api/admin/policy", "POST", {"version": "bad-ultra", "policy": {**candidate, "plans": {**candidate["plans"], "ultra": {"name": "Ultra", "products": 1, "price_minor": 9900, "contact_sales": False}}, "plan_prices": {"pro": 2900, "max": 5900, "ultra": 9900}}}, self.admin)
        bad_qr = self.call("/api/admin/policy", "POST", {"version": "bad-qr", "policy": {**candidate, "payment_methods": {"FPS": {"enabled": True, "label": "FPS", "ref": "", "qr": "javascript:alert(1)"}}}}, self.admin)
        self.assertEqual(bad_qr["status"], "400 Bad Request")

    def test_registration_records_versioned_terms_and_privacy_consent(self):
        self.register("consentshop")
        with app.db() as c:
            rows = c.execute("SELECT document,version,accepted FROM legal_consents WHERE user='consentshop' ORDER BY document").fetchall()
        self.assertEqual({row["document"]: row["version"] for row in rows}, app.LEGAL_VERSIONS)
        self.assertTrue(all(row["accepted"] > 0 for row in rows))

    def test_adjustments_are_append_only_and_preserve_receipts(self):
        self.configure_methods(METHODS, version="adj-methods")
        customer = self.register("adjshop")
        created = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": "FPS"}, customer)["json"]["request"]
        self.call("/api/billing/requests/proof", "POST", {
            "request_id": created["request_id"], "data": PNG, "filename": "receipt.png",
            "declared_reference": "FPS-REF-ADJ", "declared_amount_minor": 2900}, customer)
        approved = self.call("/api/admin/billing/requests/approve", "POST", {
            "request_id": created["request_id"], "verified_reference": "BANK-REF-ADJ",
            "verified_amount_minor": 2900}, self.admin)["json"]["result"]
        receipt = approved["receipt"]
        added = self.call("/api/admin/billing/requests/adjust", "POST", {
            "request_id": created["request_id"], "kind": "refund", "amount_minor": 500,
            "reason": "部分退款測試"}, self.admin)
        self.assertEqual(added["status"], "201 Created", added)
        second = self.call("/api/admin/billing/requests/adjust", "POST", {
            "request_id": created["request_id"], "kind": "adjustment", "amount_minor": -100,
            "reason": "手續費調整"}, self.admin)
        self.assertEqual(second["status"], "201 Created", second)
        bad = self.call("/api/admin/billing/requests/adjust", "POST", {
            "request_id": created["request_id"], "kind": "refund", "amount_minor": -1,
            "reason": "錯誤"}, self.admin)
        self.assertEqual(bad["status"].split()[0], "409")
        listed = self.call("/api/billing/requests", cookie=customer)["json"]
        item = next(x for x in listed["requests"] if x["request_id"] == created["request_id"])
        self.assertEqual([a["amount_minor"] for a in item["adjustments"]], [500, -100])
        self.assertEqual(len(listed["adjustments"]), 2)
        self.assertEqual(item["receipt"]["receipt_no"], receipt["receipt_no"])
        self.assertEqual(item["receipt"]["amount_minor"], 2900)
        self.assertEqual(item["status"], "approved")
        grants = self.call("/api/commercial/account", cookie=customer)["json"]["grants"]
        self.assertEqual(len(grants), 1)
        self.assertEqual(grants[0]["snapshot"]["amount_minor"], 2900)

    def test_billing_alipayhk_fps_and_ultra_contact_sales(self):
        cookie = self.register("paymethods")
        self.configure_methods(METHODS, version="paymethods")
        for method in ("FPS", "ALIPAYHK", "BANK"):
            created = self.call("/api/billing/requests", "POST", {"plan": "pro", "method": method}, cookie)
            self.assertEqual(created["status"], "201 Created", (method, created))
            self.assertEqual(created["json"]["request"]["method"], method)
            self.assertEqual(created["json"]["request"]["period_days"], 31)
            self.assertEqual(created["json"]["request"]["base_minor"], 2900)
        ultra = self.call("/api/billing/requests", "POST", {"plan": "ultra", "method": "FPS"}, cookie)
        self.assertEqual(ultra["status"].split()[0], "409")
        self.assertIn("聯絡銷售", ultra["json"]["error"])
        max_req = self.call("/api/billing/requests", "POST", {"plan": "max", "method": "ALIPAYHK"}, cookie)
        self.assertEqual(max_req["status"], "201 Created", max_req)
        self.assertEqual(max_req["json"]["request"]["base_minor"], 5900)
        self.assertEqual(max_req["json"]["request"]["period_days"], 31)


if __name__ == "__main__":
    unittest.main()
