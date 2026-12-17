"""Manual billing centre: requests, private proofs, review and atomic grants."""

import base64
import os
import re
import secrets
import threading
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import test_app

app = test_app.app
PNG = (
    "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\nproof-data").decode()
)
PNG_BYTES = b"\x89PNG\r\n\x1a\nproof-data"


class BillingTests(unittest.TestCase):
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
        for key in (
            "TALLY_POSTGRES_DSN",
            "TALLY_POSTGRES_EXPERIMENTAL",
            "TALLY_S3_BUCKET",
        ):
            os.environ.pop(key, None)
        api = test_app.ApiTests()
        api.setUp()
        self.addCleanup(api.tearDown)
        self.call = api.call
        self.password = secrets.token_hex(16)
        login = self.call(
            "/api/admin/login",
            "POST",
            {"password": "admin-secret-test-0123456789abcdef"},
        )
        self.assertEqual(login["status"].split()[0], "200")
        self.admin = login["headers"]["Set-Cookie"].split(";", 1)[0]
        policy = self.call("/api/admin/policy", cookie=self.admin)["json"]["policy"]
        methods = {
            "FPS": {"enabled": True, "label": "FPS", "ref": "TEST-FPS", "qr": ""},
            "ALIPAYHK": {"enabled": True, "label": "AlipayHK", "ref": "TEST-ALIPAY", "qr": ""},
            "BANK": {"enabled": True, "label": "Bank", "ref": "TEST-BANK", "qr": ""},
        }
        configured = self.call(
            "/api/admin/policy",
            "POST",
            {"version": "test-billing-methods", "policy": {**policy, "pricing_approved": True, "payment_methods": methods}},
            self.admin,
        )
        self.assertEqual(configured["status"].split()[0], "200", configured)

    def register(self, user, email=None):
        email = email or (user + "@example.test")
        doc = {
            "format": "Tallymint-2",
            "user": user,
            "data": {
                "v": 1,
                "id": secrets.token_hex(8).upper(),
                "name": "Shop " + user,
                "serial": 0,
                "items": [],
                "orders": [],
                "money": [],
                "methods": [],
                "pre": [],
                "moves": [],
            },
        }
        with (
            patch.object(app, "mail_ready", return_value=True),
            patch.object(app, "send_email") as mail,
        ):
            result = self.call(
                "/api/register",
                "POST",
                {
                    "user": user,
                    "password": self.password,
                    "email": email,
                    "file": doc,
                },
            )
        self.assertEqual(result["status"].split()[0], "201", result)
        token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
        cookie = result["headers"]["Set-Cookie"].split(";", 1)[0]
        self.assertEqual(
            self.call("/api/auth/verify/confirm", "POST", {"token": token})[
                "status"
            ].split()[0],
            "200",
        )
        return cookie

    def create_coupon(self, **overrides):
        now = app.now()
        body = {
            "name": "Launch",
            "code": "LAUNCH20",
            "kind": "percent",
            "bps": 2000,
            "valid_from": now - 10,
            "valid_to": now + 3600,
            "max_uses": 5,
            "per_shop_limit": 2,
            "eligible_plan": "",
            "eligible_first_payment": False,
            "cycle_limit": 1,
            **overrides,
        }
        result = self.call("/api/admin/coupons", "POST", body, self.admin)
        self.assertEqual(result["status"].split()[0], "201", result)
        return result

    def create_request(self, cookie, **body):
        payload = {"plan": "pro", "method": "FPS", **body}
        return self.call("/api/billing/requests", "POST", payload, cookie)

    def upload(self, cookie, request_id, **extra):
        payload = {
            "request_id": request_id,
            "data": PNG,
            "filename": "receipt.png",
            "declared_reference": "FPS-REF-1",
            "declared_amount_minor": 2320,
            **extra,
        }
        return self.call("/api/billing/requests/proof", "POST", payload, cookie)

    def approve(self, request_id, **body):
        payload = {
            "request_id": request_id,
            "verified_reference": "BANK-REF-1",
            "verified_amount_minor": 2900,
            **body,
        }
        return self.call(
            "/api/admin/billing/requests/approve", "POST", payload, self.admin
        )

    def reject(self, request_id, reason="未能核對到帳"):
        return self.call(
            "/api/admin/billing/requests/reject",
            "POST",
            {"request_id": request_id, "reason": reason},
            self.admin,
        )

    def test_server_priced_request_coupon_reserve_and_expiry(self):
        merchant = self.register("buyer")
        other = self.register("other")
        self.create_coupon(max_uses=1, per_shop_limit=1)
        created = self.create_request(merchant, code="launch20")
        self.assertEqual(created["status"].split()[0], "201", created)
        req = created["json"]["request"]
        self.assertEqual(req["status"], "awaiting_payment")
        self.assertEqual(req["plan"], "pro")
        self.assertEqual(req["base_minor"], 2900)
        self.assertEqual(req["discount_minor"], 580)
        self.assertEqual(req["payable_minor"], 2320)
        self.assertEqual(req["period_days"], 31)
        self.assertEqual(req["coupon_code"], "LAUNCH20")
        self.assertEqual(req["coupon_operation_id"], req["request_id"])
        self.assertTrue(req["quoted_until"] > app.now())
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?",
                    (req["request_id"],),
                ).fetchone()[0],
                "reserved",
            )
        blocked = self.create_request(other, code="LAUNCH20")
        self.assertEqual(blocked["status"].split()[0], "409")
        # Expire the reservation by moving its deadline into the past.
        with app.db() as c:
            c.execute(
                "UPDATE billing_requests SET quoted_until=? WHERE request_id=?",
                (app.now() - 1, req["request_id"]),
            )
        listed = self.call("/api/billing/requests", cookie=merchant)
        self.assertEqual(listed["status"].split()[0], "200")
        self.assertEqual(listed["json"]["requests"][0]["status"], "expired")
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?",
                    (req["request_id"],),
                ).fetchone()[0],
                "released",
            )
        retry = self.create_request(other, code="LAUNCH20")
        self.assertEqual(retry["status"].split()[0], "201", retry)
        # No coupon, confirm/cancel state machine, invalid plan and method.
        plain = self.create_request(merchant, method="")
        self.assertEqual(plain["status"].split()[0], "201")
        self.assertEqual(plain["json"]["request"]["status"], "quoted")
        self.assertEqual(plain["json"]["request"]["payable_minor"], 2900)
        rid = plain["json"]["request"]["request_id"]
        self.assertEqual(
            self.call(
                "/api/billing/requests/confirm",
                "POST",
                {"request_id": rid, "method": "PAYPAL"},
                merchant,
            )["status"].split()[0],
            "409",
        )
        confirmed = self.call(
            "/api/billing/requests/confirm",
            "POST",
            {"request_id": rid, "method": "BANK"},
            merchant,
        )
        self.assertEqual(confirmed["status"].split()[0], "200")
        self.assertEqual(confirmed["json"]["request"]["method"], "BANK")
        cancelled = self.call(
            "/api/billing/requests/cancel", "POST", {"request_id": rid}, merchant
        )
        self.assertEqual(cancelled["status"].split()[0], "200")
        self.assertEqual(cancelled["json"]["request"]["status"], "cancelled")
        self.assertEqual(
            self.create_request(merchant, plan="enterprise")["status"].split()[0], "409"
        )
        self.assertEqual(
            self.create_request(merchant, method="PAYPAL")["status"].split()[0], "400"
        )
        self.assertEqual(
            self.create_request(merchant, code="NOPE")["status"].split()[0], "409"
        )

    def test_alipayhk_manual_method_uses_same_state_machine(self):
        merchant = self.register("alipaypayer")
        created = self.create_request(merchant, method="ALIPAYHK")
        self.assertEqual(created["status"].split()[0], "201", created)
        self.assertEqual(created["json"]["request"]["method"], "ALIPAYHK")
        self.assertEqual(created["json"]["request"]["status"], "awaiting_payment")

    def test_proof_rejects_invalid_request_ids_without_mutation(self):
        merchant = self.register("proofpayer")
        other = self.register("proofother")
        created = self.create_request(merchant)
        self.assertEqual(created["status"].split()[0], "201", created)
        rid = created["json"]["request"]["request_id"]
        path = "/api/billing/requests/" + rid
        before = self.call(path, cookie=merchant)["json"]["request"]

        for value in ([], {}, None, True, 1, "", "bad", "A" * 36):
            with self.subTest(request_id=value):
                result = self.upload(merchant, value)
                self.assertEqual(result["status"].split()[0], "400", result)

        for cookie, value in ((merchant, str(uuid.uuid4())), (other, rid)):
            result = self.upload(cookie, value)
            self.assertEqual(result["status"].split()[0], "404", result)

        after = self.call(path, cookie=merchant)["json"]["request"]
        self.assertEqual(after, before)
        self.assertIsNone(after["proof"])
        self.assertFalse(
            (app.DATA / "billing_proofs" / "proofpayer" / (rid + ".bin")).exists()
        )
        result = self.upload(merchant, rid)
        self.assertEqual(result["status"].split()[0], "200", result)

    def test_private_proof_review_atomic_approve_and_duplicate_rules(self):
        merchant = self.register("payer")
        other = self.register("payer2")
        self.create_coupon(max_uses=5, per_shop_limit=2, cycle_limit=2)
        before = self.call("/api/entitlement", cookie=merchant)["json"]
        other_before = self.call("/api/entitlement", cookie=other)["json"]["until"]
        created = self.create_request(merchant, code="LAUNCH20")["json"]["request"]
        rid = created["request_id"]
        self.assertEqual(
            self.upload(merchant, rid, data="data:text/plain;base64,AAAA")[
                "status"
            ].split()[0],
            "400",
        )
        self.assertEqual(
            self.upload(merchant, rid, data="data:image/png;base64,AAAA")[
                "status"
            ].split()[0],
            "400",
        )
        self.assertEqual(
            self.upload(merchant, rid, declared_amount_minor="bad")["status"].split()[
                0
            ],
            "400",
        )
        uploaded = self.upload(merchant, rid)
        self.assertEqual(uploaded["status"].split()[0], "200", uploaded)
        self.assertEqual(uploaded["json"]["request"]["status"], "submitted")
        proof_file = app.DATA / "billing_proofs" / "payer" / (rid + ".bin")
        self.assertEqual(proof_file.read_bytes(), PNG_BYTES)
        # Proof has no public URL; only authenticated admin can read it.
        self.assertIn(
            self.call("/api/billing/proofs/" + rid)["status"].split()[0],
            ("401", "403", "404"),
        )
        self.assertEqual(
            self.call("/api/admin/billing/proofs/" + rid)["status"].split()[0], "403"
        )
        admin_proof = self.call("/api/admin/billing/proofs/" + rid, cookie=self.admin)
        self.assertEqual(admin_proof["status"].split()[0], "200")
        self.assertEqual(admin_proof["body"], PNG_BYTES)
        self.assertEqual(admin_proof["headers"]["Cache-Control"], "private, no-store")
        # Tenant isolation for merchant detail and events.
        self.assertEqual(
            self.call("/api/billing/requests/" + rid, cookie=other)["status"].split()[
                0
            ],
            "404",
        )
        self.assertEqual(
            self.call("/api/billing/requests", cookie=other)["json"]["requests"], []
        )
        # Review queue sees metadata but not raw bytes.
        queue = self.call("/api/admin/billing/requests", cookie=self.admin)
        self.assertEqual(queue["status"].split()[0], "200")
        item = next(x for x in queue["json"]["requests"] if x["request_id"] == rid)
        self.assertEqual(
            item["proof"]["sha256"], __import__("hashlib").sha256(PNG_BYTES).hexdigest()
        )
        self.assertEqual(
            self.call(
                "/api/admin/billing/requests/review",
                "POST",
                {"request_id": rid},
                self.admin,
            )["status"].split()[0],
            "200",
        )
        wrong = self.approve(rid, verified_amount_minor=5000)
        self.assertEqual(wrong["status"].split()[0], "409")
        self.assertEqual(wrong["json"]["code"], "amount mismatch")
        detail = self.call("/api/billing/requests/" + rid, cookie=merchant)["json"][
            "request"
        ]
        self.assertEqual(detail["status"], "manual_exception")
        self.assertEqual(detail["receipt"], None)
        # New request and payment with a corrected amount; wrong coupon code check is server-side.
        second = self.create_request(merchant, code="LAUNCH20")["json"]["request"]
        self.assertEqual(
            self.approve(second["request_id"], verified_amount_minor=2320)[
                "status"
            ].split()[0],
            "409",
        )  # no proof/submitted yet
        self.upload(merchant, second["request_id"], declared_amount_minor=2320)
        self.assertEqual(
            self.approve(
                second["request_id"], verified_reference="", verified_amount_minor=2320
            )["status"].split()[0],
            "409",
        )
        approved = self.approve(
            second["request_id"],
            verified_reference="FPS-REF-OK",
            verified_amount_minor=2320,
        )
        self.assertEqual(approved["status"].split()[0], "200", approved)
        result = approved["json"]["result"]
        receipt = result["receipt"]
        self.assertTrue(receipt["receipt_no"].startswith("TMR"))
        self.assertEqual(receipt["amount_minor"], 2320)
        self.assertEqual(receipt["discount_minor"], 580)
        self.assertEqual(receipt["coupon_code"], "LAUNCH20")
        self.assertAlmostEqual(
            result["new_until"], before["until"] // 1000 + 31 * 86400, delta=3
        )
        ent = approved["json"]["entitlement"]
        self.assertEqual(ent["plan"], "pro")
        self.assertTrue(ent["active"])
        self.assertEqual(ent["until"], result["new_until"] * 1000)
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?",
                    (second["request_id"],),
                ).fetchone()[0],
                "consumed",
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM billing_receipts WHERE shop_id='payer'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE shop_id='payer' AND source_type='payment'"
                ).fetchone()[0],
                1,
            )
        # Re-approval and duplicate verified references never extend twice.
        self.assertEqual(
            self.approve(
                second["request_id"],
                verified_reference="FPS-REF-OK",
                verified_amount_minor=2320,
            )["status"].split()[0],
            "409",
        )
        self.assertEqual(
            self.call("/api/entitlement", cookie=merchant)["json"]["until"],
            ent["until"],
        )
        third = self.create_request(other, code="LAUNCH20")["json"]["request"]
        self.upload(other, third["request_id"], declared_amount_minor=2320)
        dup = self.approve(
            third["request_id"],
            verified_reference="FPS-REF-OK",
            verified_amount_minor=2320,
        )
        self.assertEqual(dup["status"].split()[0], "409")
        self.assertEqual(dup["json"]["code"], "duplicate reference")
        self.assertEqual(
            self.call("/api/entitlement", cookie=other)["json"]["until"],
            other_before,
        )
        receipts = self.call("/api/billing/receipts", cookie=merchant)
        self.assertEqual(receipts["status"].split()[0], "200")
        self.assertEqual(len(receipts["json"]["receipts"]), 1)

    def test_rejection_releases_coupon_and_blocks_reuse_of_request(self):
        merchant = self.register("rejected")
        other = self.register("reuse")
        self.create_coupon(code="ONCE", max_uses=1, per_shop_limit=1)
        created = self.create_request(merchant, code="ONCE")["json"]["request"]
        rid = created["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2320)
        self.assertEqual(self.reject(rid, reason="")["status"].split()[0], "409")
        rejected = self.reject(rid, reason="轉帳參考未能核對")
        self.assertEqual(rejected["status"].split()[0], "200", rejected)
        self.assertEqual(rejected["json"]["request"]["status"], "rejected")
        self.assertEqual(
            rejected["json"]["request"]["reject_reason"], "轉帳參考未能核對"
        )
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?", (rid,)
                ).fetchone()[0],
                "released",
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM billing_receipts WHERE shop_id='rejected'"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE shop_id='rejected' AND source_type='payment'"
                ).fetchone()[0],
                0,
            )
        # Coupon quota is available again for another shop; rejected request cannot be reuploaded/approved.
        new = self.create_request(other, code="ONCE")
        self.assertEqual(new["status"].split()[0], "201", new)
        self.assertEqual(self.upload(merchant, rid)["status"].split()[0], "409")
        self.assertEqual(
            self.approve(rid, verified_amount_minor=2320)["status"].split()[0], "409"
        )
        audit = self.call(
            "/api/admin/audit",
            headers={"HTTP_AUTHORIZATION": "Bearer " + os.environ["TALLY_ADMIN_TOKEN"]},
        )["json"]["events"]
        self.assertTrue(
            any(e["action"] == "billing.reject" and e["target"] == rid for e in audit)
        )

    def test_concurrent_admin_approval_extends_only_once(self):
        merchant = self.register("racer")
        before = self.call("/api/entitlement", cookie=merchant)["json"]["until"] // 1000
        req = self.create_request(merchant)["json"]["request"]
        self.upload(merchant, req["request_id"], declared_amount_minor=2900)
        barrier = threading.Barrier(2)
        results = []
        errors = []

        def run(ref):
            try:
                barrier.wait(timeout=5)
                results.append(
                    self.approve(
                        req["request_id"],
                        verified_reference=ref,
                        verified_amount_minor=2900,
                    )
                )
            except Exception as exc:
                errors.append(exc)

        threads = [
            threading.Thread(target=run, args=("RACE-REF-A",)),
            threading.Thread(target=run, args=("RACE-REF-B",)),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=20)
        self.assertEqual(errors, [])
        statuses = sorted(r["status"].split()[0] for r in results)
        self.assertEqual(statuses, ["200", "409"], results)
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM billing_receipts WHERE shop_id='racer'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE shop_id='racer' AND source_type='payment'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                c.execute("SELECT until FROM shops WHERE user='racer'").fetchone()[0],
                before + 31 * 86400,
            )

    def test_expired_shop_can_pay_restore_access_and_state_survives_restart(self):
        merchant = self.register("expiredshop")
        read = self.call("/api/shop", cookie=merchant)
        doc = read["json"]["file"]
        doc["data"]["name"] = "Renewed Shop"
        with app.db() as c:
            c.execute(
                "UPDATE shops SET until=? WHERE user='expiredshop'", (app.now() - 100,)
            )
        before = self.call("/api/shop", cookie=merchant)
        doc = before["json"]["file"]
        doc["data"]["name"] = "Renewed Shop"
        blocked = self.call(
            "/api/shop",
            "PUT",
            {
                "file": doc,
                "revision": before["json"]["revision"],
                "operation_id": str(uuid.uuid4()),
            },
            merchant,
        )
        self.assertEqual(blocked["status"].split()[0], "402")
        req = self.create_request(merchant)
        self.assertEqual(req["status"].split()[0], "201", req)
        rid = req["json"]["request"]["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2900)
        approved = self.approve(
            rid, verified_reference="EXPIRED-REF-1", verified_amount_minor=2900
        )
        self.assertEqual(approved["status"].split()[0], "200", approved)
        after = self.call("/api/shop", cookie=merchant)
        ent = self.call("/api/entitlement", cookie=merchant)["json"]
        self.assertTrue(ent["active"])
        self.assertEqual(
            ent["until"],
            (app.now() - 100) + 0 + 31 * 86400
            if False
            else approved["json"]["result"]["new_until"] * 1000,
        )
        self.assertEqual(ent["until"], approved["json"]["result"]["new_until"] * 1000)
        doc2 = after["json"]["file"]
        doc2["data"]["name"] = "Renewed Shop 2"
        saved = self.call(
            "/api/shop",
            "PUT",
            {
                "file": doc2,
                "revision": after["json"]["revision"],
                "operation_id": str(uuid.uuid4()),
            },
            merchant,
        )
        self.assertEqual(saved["status"].split()[0], "200", saved)
        # Restart: receipt, grant, proof and approved status persist; replay is still rejected.
        app.init()
        detail = self.call("/api/billing/requests/" + rid, cookie=merchant)["json"][
            "request"
        ]
        self.assertEqual(detail["status"], "approved")
        self.assertEqual(
            detail["receipt"]["receipt_no"],
            approved["json"]["result"]["receipt"]["receipt_no"],
        )
        self.assertIsNotNone(detail["proof"])
        self.assertTrue(
            (app.DATA / "billing_proofs" / "expiredshop" / (rid + ".bin")).is_file()
        )
        self.assertEqual(
            self.approve(
                rid, verified_reference="EXPIRED-REF-1", verified_amount_minor=2900
            )["status"].split()[0],
            "409",
        )
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM billing_receipts WHERE shop_id='expiredshop'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE shop_id='expiredshop' AND source_type='payment'"
                ).fetchone()[0],
                1,
            )

    def test_quote_expired_before_approval_goes_to_manual_exception(self):
        merchant = self.register("latepay")
        self.create_coupon(code="LATE", max_uses=1, per_shop_limit=1)
        req = self.create_request(merchant, code="LATE")["json"]["request"]
        rid = req["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2320)
        with app.db() as c:
            c.execute(
                "UPDATE billing_requests SET quoted_until=? WHERE request_id=?",
                (app.now() - 1, rid),
            )
        late = self.approve(
            rid, verified_reference="LATE-REF", verified_amount_minor=2320
        )
        self.assertEqual(late["status"].split()[0], "409")
        self.assertEqual(late["json"]["code"], "quote expired")
        detail = self.call("/api/billing/requests/" + rid, cookie=merchant)["json"][
            "request"
        ]
        self.assertEqual(detail["status"], "manual_exception")
        self.assertIsNone(detail["receipt"])
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?", (rid,)
                ).fetchone()[0],
                "released",
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE shop_id='latepay' AND source_type='payment'"
                ).fetchone()[0],
                0,
            )

    def test_roles_tenant_and_bad_inputs(self):
        owner = self.register("owner")
        other = self.register("other2")
        self.assertEqual(
            self.call("/api/billing/requests", "POST", {"plan": "pro"})[
                "status"
            ].split()[0],
            "401",
        )
        self.assertEqual(
            self.call("/api/billing/requests", "GET")["status"].split()[0], "401"
        )
        self.assertEqual(
            self.call("/api/admin/billing/requests")["status"].split()[0], "403"
        )
        req = self.create_request(owner)["json"]["request"]
        rid = req["request_id"]
        self.assertEqual(
            self.call("/api/billing/requests/" + rid, cookie=other)["status"].split()[
                0
            ],
            "404",
        )
        self.assertEqual(self.upload(other, rid)["status"].split()[0], "404")
        self.assertEqual(
            self.call("/api/billing/requests/" + "0" * 36, cookie=owner)[
                "status"
            ].split()[0],
            "404",
        )
        self.assertEqual(
            self.call(
                "/api/billing/requests/proof", "POST", {"request_id": rid}, owner
            )["status"].split()[0],
            "400",
        )
        self.assertEqual(
            self.call(
                "/api/billing/requests/cancel", "POST", {"request_id": rid}, other
            )["status"].split()[0],
            "409",
        )
        # Editor workspace member/owner-only check via staff account.
        created_staff = self.call(
            "/api/staff",
            "POST",
            dict(
                action="create",
                username="alex",
                role="editor",
                new_password=self.password,
            ),
            owner,
        )
        self.assertTrue(created_staff["status"].startswith("2"), created_staff)
        login = self.call(
            "/api/login", "POST", dict(user="owner_alex", password=self.password)
        )
        self.assertEqual(login["status"].split()[0], "200")
        staff = login["headers"]["Set-Cookie"].split(";", 1)[0]
        self.assertIn(
            self.call("/api/billing/requests", "POST", {"plan": "pro"}, staff)[
                "status"
            ].split()[0],
            ("401", "403"),
        )
        self.assertIn(
            self.call("/api/billing/requests", "GET", None, staff)["status"].split()[0],
            ("401", "403"),
        )
        # Invalid admin actions.
        self.assertEqual(
            self.call(
                "/api/admin/billing/requests/approve",
                "POST",
                {"request_id": rid},
                self.admin,
            )["status"].split()[0],
            "409",
        )
        self.assertEqual(
            self.call(
                "/api/admin/billing/requests/review",
                "POST",
                {"request_id": rid},
                self.admin,
            )["status"].split()[0],
            "409",
        )

    def test_backup_archive_includes_private_payment_proofs(self):
        import io
        import tarfile
        import backup
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        merchant = self.register("backuppayer")
        req = self.create_request(merchant)["json"]["request"]
        rid = req["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2900)
        key = os.urandom(32)
        env = {"TALLY_BACKUP_KEY": base64.b64encode(key).decode()}
        with (
            patch.dict(os.environ, env),
            patch.object(backup, "DB", Path(app.DB)),
            patch.object(backup, "DATA", app.DATA),
        ):
            os.environ.pop("TALLY_S3_BUCKET", None)
            os.environ.pop("TALLY_BACKUP_S3_BUCKET", None)
            backup.main()
        raw = next((app.DATA / "backups").glob("*.enc")).read_bytes()
        archive = AESGCM(key).decrypt(raw[8:20], raw[20:], b"TallymintBackupV1")
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
            names = tar.getnames()
            member_name = "billing-proofs/backuppayer/" + rid + ".bin"
            self.assertIn(member_name, names)
            self.assertEqual(tar.extractfile(member_name).read(), PNG_BYTES)
            backup.verify_archive(tar)

        (app.DATA / "billing_proofs" / "backuppayer" / (rid + ".bin")).write_bytes(PNG_BYTES + b"changed")
        with (
            patch.dict(os.environ, env),
            patch.object(backup, "DB", Path(app.DB)),
            patch.object(backup, "DATA", app.DATA),
            self.assertRaisesRegex(ValueError, "differ from database snapshot"),
        ):
            backup.main()
        self.assertEqual(len(list((app.DATA / "backups").glob("*.enc"))), 1)

    def test_full_refund_restores_one_coupon_cycle_without_rewriting_history(self):
        merchant = self.register("refund-cycles")
        self.create_coupon()
        rid = self.create_request(merchant, code="LAUNCH20")["json"]["request"]["request_id"]
        self.assertEqual(self.upload(merchant, rid)["status"], "200 OK")
        receipt = self.approve(rid, verified_amount_minor=2320)["json"]["result"]["receipt"]

        def refund(amount):
            return self.call("/api/admin/billing/requests/adjust", "POST", {
                "request_id": rid, "kind": "refund", "amount_minor": amount,
                "reason": "Synthetic refund",
            }, self.admin)["status"]

        self.assertEqual(self.create_request(merchant, code="LAUNCH20")["status"], "409 Conflict")
        self.assertEqual(refund(1000), "201 Created")
        self.assertEqual(self.create_request(merchant, code="LAUNCH20")["status"], "409 Conflict")
        self.assertEqual(refund(1320), "201 Created")
        self.assertEqual(refund(1), "409 Conflict")
        app.init()
        with app.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM coupon_cycle_credits").fetchone()[0], 1)
            self.assertEqual(c.execute("SELECT state FROM coupon_claims WHERE operation_id=?", (rid,)).fetchone()[0], "consumed")
        self.assertEqual(self.call("/api/billing/requests/" + rid, cookie=merchant)["json"]["request"]["receipt"], receipt)
        self.assertEqual(self.create_request(merchant, code="LAUNCH20")["status"], "201 Created")
        self.assertEqual(self.create_request(merchant, code="LAUNCH20")["status"], "409 Conflict")

    def test_isolated_backup_round_trip_reconciles_coupon_receipt_grant_and_proof(self):
        import backup
        import restore
        import sqlite3
        import sys
        from contextlib import closing

        merchant = self.register("recovery-payer")
        self.create_coupon()
        request = self.create_request(merchant, code="LAUNCH20")["json"]["request"]
        rid = request["request_id"]
        self.assertEqual(self.upload(merchant, rid, declared_amount_minor=2320)["status"], "200 OK")
        approved = self.approve(rid, verified_amount_minor=2320)["json"]["result"]

        recovery = app.DATA / "recovery-fixture"
        recovery.mkdir()
        target = recovery / "recovered.sqlite3"
        key = base64.b64encode(os.urandom(32)).decode()
        with (
            patch.dict(os.environ, {"TALLY_BACKUP_KEY": key, "TALLY_S3_BUCKET": "", "TALLY_BACKUP_S3_BUCKET": ""}),
            patch.object(backup, "DB", Path(app.DB)),
            patch.object(backup, "DATA", app.DATA),
        ):
            backup.main()
            archive = next((app.DATA / "backups").glob("*.enc"))
            with patch.dict(os.environ, {"TALLY_DATA": str(recovery), "TALLY_DB": str(target)}):
                with patch.object(sys, "argv", ["restore.py", str(archive)]):
                    restore.main()

        with closing(sqlite3.connect(target)) as db:
            restored = db.execute("""SELECT r.status,b.amount_minor,g.effective_end,q.state,s.until
              FROM billing_requests r
              JOIN billing_receipts b ON b.request_id=r.request_id
              JOIN entitlement_grants g ON g.id=r.grant_id
              JOIN coupon_claims q ON q.operation_id=r.coupon_operation_id
              JOIN shops s ON s.user=r.shop_id WHERE r.request_id=?""", (rid,)).fetchone()
        self.assertEqual(restored, ("approved", 2320, approved["new_until"], "consumed", approved["new_until"]))
        proof = recovery / "billing_proofs" / "recovery-payer" / (rid + ".bin")
        self.assertEqual(proof.read_bytes(), PNG_BYTES)
        self.assertEqual(self.call("/api/shop", cookie=merchant)["status"], "200 OK")

    def test_account_deletion_retains_then_purges_private_billing_proof(self):
        merchant = self.register("deleteme")
        req = self.create_request(merchant)["json"]["request"]
        rid = req["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2900)
        proof = app.DATA / "billing_proofs" / "deleteme" / (rid + ".bin")
        self.assertTrue(proof.is_file())
        deleted = self.call(
            "/api/account/delete", "POST", {"password": self.password}, merchant
        )
        self.assertEqual(deleted["status"].split()[0], "200", deleted)
        self.assertEqual(deleted["json"]["data_retention_days"], 90)
        self.assertEqual(deleted["json"]["backup_retention_days"], 30)
        self.assertTrue(proof.exists())
        self.assertEqual(self.approve(rid)["status"].split()[0], "409")
        self.assertEqual(self.call("/api/shop", cookie=merchant)["status"].split()[0], "401")
        with app.db() as c:
            old = c.execute("SELECT status FROM billing_requests WHERE request_id=?", (rid,)).fetchone()
            self.assertEqual(old["status"], "manual_exception")
        self.assertEqual(app.purge_due_accounts(app.now() + 89 * 86400), 0)
        self.assertTrue(proof.exists())
        self.assertEqual(app.purge_due_accounts(app.now() + 91 * 86400), 1)
        self.assertFalse(proof.exists())
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM billing_proofs WHERE shop_id='deleteme'"
                ).fetchone()[0],
                0,
            )
            self.assertIsNone(c.execute("SELECT 1 FROM shops WHERE user='deleteme'").fetchone())
            self.assertIsNone(c.execute("SELECT 1 FROM account_deletions WHERE user='deleteme'").fetchone())

        replacement = self.register("deleteme")
        requests = self.call("/api/billing/requests", cookie=replacement)
        self.assertEqual(requests["json"]["requests"], [])
        self.assertEqual(self.approve(rid)["status"].split()[0], "409")

    def test_reinitialization_repairs_preupgrade_reactivation(self):
        merchant = self.register("oldreactivated")
        self.assertEqual(self.call("/api/account/delete", "POST", {"password": self.password}, merchant)["status"], "200 OK")
        with app.db() as c:
            c.execute("UPDATE shops SET status='active' WHERE user='oldreactivated'")
        app.init()
        with app.db() as c:
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='oldreactivated'").fetchone()[0], "deletion_scheduled")

    def test_delete_and_approval_race_never_reactivates_account(self):
        merchant = self.register("deletion-race")
        rid = self.create_request(merchant)["json"]["request"]["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2900)
        barrier = threading.Barrier(2)
        results = {}

        def run(action, request):
            barrier.wait(timeout=5)
            results[action] = request()

        approval = threading.Thread(target=run, args=("approve", lambda: self.approve(rid)))
        deletion = threading.Thread(target=run, args=("delete", lambda: self.call(
            "/api/account/delete", "POST", {"password": self.password}, merchant,
        )))
        for thread in (approval, deletion):
            thread.start()
        for thread in (approval, deletion):
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive())
        self.assertEqual(results["delete"]["status"].split()[0], "200")
        self.assertIn(results["approve"]["status"].split()[0], ("200", "409"))
        with app.db() as c:
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='deletion-race'").fetchone()[0], "deletion_scheduled")
        login = self.call("/api/login", "POST", {"user": "deletion-race", "password": self.password})
        self.assertEqual(login["status"].split()[0], "401")
        self.assertEqual(app.purge_due_accounts(app.now() + 91 * 86400), 1)

    def test_independent_same_plan_renewals_append_both_periods(self):
        merchant = self.register("renewals")
        with app.db() as c:
            before = app.now() + 86400
            c.execute("UPDATE shops SET until=?,plan='pro',status='active' WHERE user='renewals'", (before,))
        requests = [self.create_request(merchant)["json"]["request"]["request_id"] for _ in range(2)]
        for request in requests:
            self.upload(merchant, request, declared_amount_minor=2900)
        barrier = threading.Barrier(2)
        results = []

        def approve(index):
            barrier.wait(timeout=5)
            results.append(self.approve(requests[index], verified_reference=f"RENEW-{index}"))

        threads = [threading.Thread(target=approve, args=(index,)) for index in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
            self.assertFalse(thread.is_alive())
        self.assertEqual([response["status"] for response in results], ["200 OK", "200 OK"])
        duration = 31 * 86400
        with app.db() as c:
            periods = c.execute("""SELECT effective_start,effective_end FROM entitlement_grants
                                   WHERE shop_id='renewals' ORDER BY effective_start""").fetchall()
        self.assertEqual([tuple(row) for row in periods], [
            (before, before + duration), (before + duration, before + 2 * duration),
        ])

    def test_admin_grant_opaque_id_allows_safe_retry(self):
        merchant = self.register("grant-retry")
        op = str(uuid.uuid4())
        path = "/api/admin/shops/grant-retry/grant"
        grant = dict(plan="pro", days=5, operation_id=op)
        self.assertEqual(self.call(path, "POST", grant, self.admin)["status"], "200 OK")
        until = self.call("/api/entitlement", cookie=merchant)["json"]["until"]
        self.assertTrue(self.call(path, "POST", grant, self.admin)["json"]["duplicate"])
        self.assertEqual(self.call(path, "POST", dict(grant, days=6), self.admin)["status"], "409 Conflict")
        self.assertEqual(self.call("/api/entitlement", cookie=merchant)["json"]["until"], until)

    def test_conflicting_paid_plan_at_review_requires_manual_settlement(self):
        merchant = self.register("plan-conflict")
        rid = self.create_request(merchant)["json"]["request"]["request_id"]
        self.upload(merchant, rid, declared_amount_minor=2900)
        with app.db() as c:
            c.execute("UPDATE shops SET status='active',plan='max' WHERE user='plan-conflict'")
        self.assertEqual(self.approve(rid)["json"]["code"], "cross-plan conflict")
        self.assertEqual(self.call("/api/entitlement", cookie=merchant)["json"]["plan"], "max")
        self.assertEqual(self.create_request(merchant)["status"].split()[0], "409")

    def test_corrupt_active_policy_blocks_new_requests_without_locking_shop(self):
        merchant = self.register("policystore")
        with app.db() as c:
            c.execute("UPDATE commercial_policy_versions SET policy='bad json' WHERE version='test-billing-methods'")
        self.assertEqual(self.create_request(merchant)["status"].split()[0], "503")
        response = self.call("/api/shop", cookie=merchant)
        self.assertEqual(response["status"].split()[0], "200")
        self.assertTrue(response["json"]["entitlement"]["active"])
        self.assertFalse(self.call("/api/signup/options")["json"]["policy"]["pricing_approved"])


if __name__ == "__main__":
    unittest.main()
