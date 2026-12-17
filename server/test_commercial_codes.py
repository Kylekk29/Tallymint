"""Commercial policy, universal coupon and service redemption regression tests."""

import base64
import os
import re
import secrets
import sqlite3
import threading
import unittest
import uuid
from unittest.mock import patch

import test_app
import commercial_codes
import commercial_policy

app = test_app.app


class CommercialCodeTests(unittest.TestCase):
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

    def approve_test_pricing(self):
        response = self.call("/api/admin/policy", "POST", {
            "version": "approved-fixture", "policy": {"pricing_approved": True},
        }, self.admin)
        self.assertEqual(response["status"], "200 OK", response)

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
        self.assertEqual(result["status"], "201 Created", result)
        token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
        cookie = result["headers"]["Set-Cookie"].split(";", 1)[0]
        confirmed = self.call("/api/auth/verify/confirm", "POST", {"token": token})
        self.assertEqual(confirmed["status"], "200 OK")
        return cookie

    def grant_plan(self, user, plan="pro", days=10):
        result = self.call(
            "/api/admin/shops/" + user + "/grant",
            "POST",
            {"plan": plan, "days": days},
            self.admin,
        )
        self.assertEqual(result["status"], "200 OK", result)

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
        return self.call("/api/admin/coupons", "POST", body, self.admin)

    def create_redemption(self, **overrides):
        now = app.now()
        body = {
            "benefit_type": "plan_days",
            "plan": "pro",
            "duration_days": 30,
            "max_uses": 1,
            "per_shop_limit": 1,
            "redeem_from": now - 10,
            "redeem_to": now + 3600,
            **overrides,
        }
        return self.call("/api/admin/redemptions", "POST", body, self.admin)

    def test_new_public_trial_policy_is_14_days_and_legacy_until_is_preserved(self):
        with app.db() as c:
            legacy_until = app.now() + 60 * 86400
            c.execute(
                """INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,email_verified,plan,status)
                VALUES('legacy','00','00','{}','',?,1,'','1','trial','trialing')""",
                (legacy_until,),
            )
        app.init()
        app.init()
        with app.db() as c:
            self.assertEqual(
                c.execute("SELECT until FROM shops WHERE user='legacy'").fetchone()[0],
                legacy_until,
            )
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM commercial_policy_versions").fetchone()[
                    0
                ],
                1,
            )
            self.assertEqual(commercial_policy.active(c)["trial_days"], 14)
        options = self.call("/api/signup/options")["json"]
        self.assertEqual(options["pilot_days"], 14)
        self.assertEqual(options["policy"]["trial_days"], 14)
        self.assertFalse(options["policy"]["pricing_approved"])
        cookie = self.register("newshop")
        entitlement = self.call("/api/entitlement", cookie=cookie)["json"]
        self.assertAlmostEqual(
            entitlement["until"] / 1000, app.now() + 14 * 86400, delta=10
        )
        self.assertTrue(entitlement["active"])
        with app.db() as c:
            record = commercial_policy.trial_record(c, "newshop")
        self.assertEqual(record["policy_version"], commercial_policy.DEFAULT_VERSION)
        self.assertEqual(record["until"], int(entitlement["until"] / 1000))
        self.assertEqual(record["source"], "public_signup")

    def test_admin_policy_activation_creates_new_version_and_audit(self):
        now = app.now()
        policy = {
            **commercial_policy.DEFAULT_POLICY,
            "trial_days": 21,
            "version": "ignored",
        }
        result = self.call(
            "/api/admin/policy",
            "POST",
            {"version": "2027-01-01.1", "policy": policy},
            self.admin,
        )
        self.assertEqual(result["status"], "200 OK", result)
        self.assertEqual(result["json"]["policy"]["trial_days"], 21)
        self.assertEqual(result["json"]["policy"]["version"], "2027-01-01.1")
        duplicate = self.call(
            "/api/admin/policy",
            "POST",
            {"version": "2027-01-01.1", "policy": policy},
            self.admin,
        )
        self.assertEqual(duplicate["status"], "400 Bad Request")
        invalid = self.call(
            "/api/admin/policy",
            "POST",
            {"version": "bad", "policy": {**policy, "trial_days": 0}},
            self.admin,
        )
        self.assertEqual(invalid["status"], "400 Bad Request")
        events = self.call(
            "/api/admin/audit",
            headers={"HTTP_AUTHORIZATION": "Bearer " + os.environ["TALLY_ADMIN_TOKEN"]},
        )["json"]["events"]
        self.assertTrue(
            any(
                e["action"] == "policy.activate" and e["target"] == "2027-01-01.1"
                for e in events
            )
        )

    def test_coupon_preview_is_read_only_and_matches_quote_arithmetic(self):
        self.approve_test_pricing()
        now = app.now()
        body = {
            "name": "Preview 15", "code": "PREVIEW15", "kind": "percent", "bps": 1500,
            "valid_from": now - 10, "valid_to": now + 3600, "max_uses": 5,
            "per_shop_limit": 2, "max_shops": 5, "eligible_plan": "", "cycle_limit": 1,
        }
        before = self.call("/api/admin/coupons", cookie=self.admin)
        preview = self.call("/api/admin/coupons/preview", "POST", body, self.admin)
        self.assertEqual(preview["status"], "200 OK", preview)
        pv = preview["json"]["preview"]
        self.assertEqual(pv["code"], "PREVIEW15")
        quotes = {q["plan"]: q for q in pv["plan_quotes"]}
        for plan, base in (("pro", 2900), ("max", 5900)):
            discount = (base * 1500 + 5000) // 10000
            self.assertEqual(quotes[plan]["original_minor"], base)
            self.assertEqual(quotes[plan]["discount_minor"], discount)
            self.assertEqual(quotes[plan]["payable_minor"], base - discount)
            self.assertTrue(quotes[plan]["available"])
        after = self.call("/api/admin/coupons", cookie=self.admin)
        self.assertEqual(len(after["json"]["coupons"]), len(before["json"]["coupons"]))
        self.assertEqual(self.create_coupon(**body)["status"], "201 Created")
        duplicate = self.call("/api/admin/coupons/preview", "POST", body, self.admin)
        self.assertEqual(duplicate["status"], "400 Bad Request")
        zero = self.call("/api/admin/coupons/preview", "POST", {**body, "code": "ZERO99", "bps": 9999}, self.admin)
        self.assertEqual(zero["status"], "200 OK", zero)
        zero_quotes = {q["plan"]: q for q in zero["json"]["preview"]["plan_quotes"]}
        self.assertFalse(zero_quotes["pro"]["available"])
        self.assertEqual(zero_quotes["pro"]["payable_minor"], 0)
        self.assertIn("零元", zero_quotes["pro"]["reason"])
        self.assertTrue(zero_quotes["max"]["available"])
        self.assertEqual(zero_quotes["max"]["payable_minor"], 1)
        self.assertEqual(self.call("/api/admin/coupons/preview", "POST", body)["status"].split()[0] in ("401", "403"), True)
        cookie = self.register("previewbuyer")
        quote = self.call("/api/commercial/coupon/quote", "POST", {"code": "PREVIEW15", "plan": "pro"}, cookie)
        self.assertEqual(quote["status"], "200 OK", quote)
        self.assertEqual(quote["json"]["quote"]["discount_minor"], quotes["pro"]["discount_minor"])
        self.assertEqual(quote["json"]["quote"]["payable_minor"], quotes["pro"]["payable_minor"])

    def test_coupon_creation_quote_roles_limits_and_no_side_effects(self):
        self.approve_test_pricing()
        for invalid in (
            {"kind": "percent", "bps": 10000},
            {"kind": "amount", "amount_minor": 6800},
            {"kind": "fixed_price", "fixed_price_minor": 0},
            {"kind": "percent", "bps": 2000, "valid_to": app.now() - 1},
            {"kind": "percent", "bps": 2000, "max_uses": 0},
            {"kind": "percent", "bps": 2000, "max_uses": 2, "per_shop_limit": 3},
            {"kind": "percent", "bps": 2000, "eligible_plan": "enterprise"},
        ):
            result = self.create_coupon(**invalid)
            self.assertEqual(result["status"], "400 Bad Request", (invalid, result))
        self.assertEqual(self.create_coupon()["status"], "201 Created")
        self.assertEqual(self.create_coupon()["status"], "400 Bad Request")
        cookie = self.register("buyer")
        quote = self.call(
            "/api/commercial/coupon/quote",
            "POST",
            {"code": "  launch20 ", "plan": "pro"},
            cookie,
        )
        self.assertEqual(quote["status"], "200 OK", quote)
        self.assertEqual(quote["json"]["quote"]["original_minor"], 2900)
        self.assertEqual(quote["json"]["quote"]["discount_minor"], 580)
        self.assertEqual(quote["json"]["quote"]["payable_minor"], 2320)
        self.assertTrue(quote["json"]["pricing_approved"])
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "LAUNCH20", "plan": "pro"},
            )["status"].split()[0],
            "401",
        )
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "NOPE", "plan": "pro"},
                cookie,
            )["status"].split()[0],
            "409",
        )
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "LAUNCH20", "plan": "ultra"},
                cookie,
            )["status"].split()[0],
            "409",
        )
        with app.db() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM coupon_claims").fetchone()[0], 0
            )
        paused = self.call(
            "/api/admin/coupons/status",
            "POST",
            {"code": "LAUNCH20", "status": "paused"},
            self.admin,
        )
        self.assertEqual(paused["status"], "200 OK")
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "LAUNCH20", "plan": "pro"},
                cookie,
            )["status"].split()[0],
            "409",
        )
        self.call(
            "/api/admin/coupons/status",
            "POST",
            {"code": "LAUNCH20", "status": "active"},
            self.admin,
        )
        archived = self.call(
            "/api/admin/coupons/status",
            "POST",
            {"code": "LAUNCH20", "status": "archived"},
            self.admin,
        )
        self.assertEqual(archived["status"], "200 OK")
        self.assertEqual(
            self.call(
                "/api/admin/coupons/status",
                "POST",
                {"code": "LAUNCH20", "status": "active"},
                self.admin,
            )["status"].split()[0],
            "400",
        )
        listing = self.call("/api/admin/coupons", cookie=self.admin)
        self.assertEqual(listing["status"], "200 OK")
        self.assertEqual(listing["json"]["coupons"][0]["code"], "LAUNCH20")
        self.assertNotIn("password", str(listing["json"]))
        # Old partner attribution codes never become monetary coupons.
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            from partner_promos import create as create_partner

            create_partner(
                c,
                {
                    "code": "PARTNER",
                    "campaign": "Old",
                    "source": "IG",
                    "starts": app.now() - 10,
                    "expires": app.now() + 3600,
                    "quota": 5,
                },
            )
            c.commit()
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "PARTNER", "plan": "pro"},
                cookie,
            )["status"].split()[0],
            "409",
        )

    def test_coupon_reservation_quota_release_and_idempotency(self):
        self.approve_test_pricing()
        self.create_coupon(
            code="ONCE10",
            kind="fixed_price",
            fixed_price_minor=1500,
            max_uses=1,
            per_shop_limit=1,
        )
        now = app.now()
        op1, op2 = str(uuid.uuid4()), str(uuid.uuid4())
        policy = commercial_policy.DEFAULT_POLICY
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            reserved = commercial_codes.reserve_coupon(
                c, "ONCE10", "pro", 2900, "one", op1, now + 600, now, policy
            )
            self.assertEqual(reserved["payable_minor"], 1500)
            again = commercial_codes.reserve_coupon(
                c, "ONCE10", "pro", 2900, "one", op1, now + 600, now, policy
            )
            self.assertTrue(again["duplicate"])
            with self.assertRaises(ValueError):
                commercial_codes.reserve_coupon(
                    c, "ONCE10", "pro", 2900, "two", op2, now + 600, now, policy
                )
            commercial_codes.release_coupon(c, op1, now + 1, "rejected")
            second = commercial_codes.reserve_coupon(
                c, "ONCE10", "pro", 2900, "two", op2, now + 600, now, policy
            )
            self.assertFalse(second["duplicate"])
            consumed = commercial_codes.consume_coupon(c, op2, now + 2)
            self.assertFalse(consumed["duplicate"])
            replay = commercial_codes.consume_coupon(c, op2, now + 3)
            self.assertTrue(replay["duplicate"])
            with self.assertRaises(ValueError):
                commercial_codes.release_coupon(c, op2, now + 4)
            c.commit()
        with app.db() as c:
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?", (op1,)
                ).fetchone()[0],
                "released",
            )
            self.assertEqual(
                c.execute(
                    "SELECT state FROM coupon_claims WHERE operation_id=?", (op2,)
                ).fetchone()[0],
                "consumed",
            )
        cookie = self.register("late")
        self.assertEqual(
            self.call(
                "/api/commercial/coupon/quote",
                "POST",
                {"code": "ONCE10", "plan": "pro"},
                cookie,
            )["status"].split()[0],
            "409",
        )

    def test_redemption_plan_days_atomic_replay_quota_and_restart(self):
        created = self.create_redemption()
        self.assertEqual(created["status"], "201 Created", created)
        code = created["json"]["code"]
        self.assertTrue(code.startswith("TMRD-"))
        self.assertNotIn(
            code,
            self.call("/api/admin/redemptions", cookie=self.admin)["json"]["codes"][0]
            .values()
            .__str__(),
        )
        cookie = self.register("starshop")
        self.grant_plan("starshop", "pro", 10)
        before = self.call("/api/entitlement", cookie=cookie)["json"]["until"]
        preview = self.call(
            "/api/commercial/redemption/preview", "POST", {"code": code}, cookie
        )
        self.assertEqual(preview["status"], "200 OK", preview)
        self.assertEqual(
            preview["json"]["preview"]["new_until"], before // 1000 + 30 * 86400
        )
        self.assertNotIn(code, str(preview["json"]))
        op = str(uuid.uuid4())
        redeemed = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": code, "operation_id": op},
            cookie,
        )
        self.assertEqual(redeemed["status"], "200 OK", redeemed)
        self.assertFalse(redeemed["json"]["result"]["duplicate"])
        self.assertEqual(
            redeemed["json"]["entitlement"]["until"], before + 30 * 86400 * 1000
        )
        replay = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": code, "operation_id": op},
            cookie,
        )
        self.assertEqual(replay["status"], "200 OK")
        self.assertTrue(replay["json"]["result"]["duplicate"])
        for key in ("grant_id", "event_id", "new_until", "new_plan", "redeemed_at"):
            self.assertEqual(replay["json"]["result"][key], redeemed["json"]["result"][key])
        self.assertEqual(
            replay["json"]["entitlement"]["until"], before + 30 * 86400 * 1000
        )
        other = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": code, "operation_id": str(uuid.uuid4())},
            cookie,
        )
        self.assertEqual(other["status"], "409 Conflict")
        with app.db() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM redemption_events").fetchone()[0], 1
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE source_type='redemption'"
                ).fetchone()[0],
                1,
            )
        # Restart/reinitialise database: redeemed entitlement and idempotency persist.
        app.init()
        with app.db() as c:
            self.assertEqual(
                c.execute("SELECT until FROM shops WHERE user='starshop'").fetchone()[
                    0
                ],
                before // 1000 + 30 * 86400,
            )
        replay_after_restart = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": code, "operation_id": op},
            cookie,
        )
        self.assertEqual(replay_after_restart["status"], "200 OK")
        self.assertTrue(replay_after_restart["json"]["result"]["duplicate"])
        for key in ("grant_id", "event_id", "new_until", "new_plan", "redeemed_at"):
            self.assertEqual(replay_after_restart["json"]["result"][key], redeemed["json"]["result"][key])
        account = self.call("/api/commercial/account", cookie=cookie)["json"]
        self.assertEqual([grant["source_type"] for grant in account["grants"]], ["redemption", "admin"])
        self.assertEqual(account["grants"][0]["effective_start"], before // 1000)
        self.assertEqual(account["grants"][1]["effective_end"], before // 1000)
        self.assertEqual(len(account["events"]), 1)
        # Another shop cannot reuse the exhausted code and gains no access to this shop's grants.
        other_cookie = self.register("othershop")
        self.grant_plan("othershop", "pro", 10)
        blocked = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": code, "operation_id": str(uuid.uuid4())},
            other_cookie,
        )
        self.assertEqual(blocked["status"], "409 Conflict")
        other_account = self.call("/api/commercial/account", cookie=other_cookie)[
            "json"
        ]
        self.assertEqual([grant["source_type"] for grant in other_account["grants"]], ["admin"])
        self.assertEqual(other_account["events"], [])
        # Reusing an operation ID for a different code/shop is rejected.
        second_code = self.create_redemption()["json"]["code"]
        with self.assertRaises(ValueError):
            with app.db() as c:
                c.execute("BEGIN IMMEDIATE")
                shop = c.execute("SELECT * FROM shops WHERE user='starshop'").fetchone()
                commercial_codes.redeem_redemption(
                    c,
                    shop,
                    second_code,
                    op,
                    "starshop",
                    app.now(),
                    {**commercial_policy.DEFAULT_POLICY},
                )

    def test_cross_plan_conflict_paused_revoked_and_service_usage(self):
        created = self.create_redemption()
        code = created["json"]["code"]
        trial_cookie = self.register("trialonly")
        conflict = self.call(
            "/api/commercial/redemption/preview", "POST", {"code": code}, trial_cookie
        )
        self.assertEqual(conflict["status"], "409 Conflict")
        self.assertIn("衝突", conflict["json"]["error"])
        with self.assertRaises(ValueError):
            with app.db() as c:
                c.execute("BEGIN IMMEDIATE")
                shop = c.execute(
                    "SELECT * FROM shops WHERE user='trialonly'"
                ).fetchone()
                commercial_codes.preview_redemption(
                    c, shop, code, app.now(), {**commercial_policy.DEFAULT_POLICY}
                )
        self.call(
            "/api/admin/redemptions/status",
            "POST",
            {"id": created["json"]["id"], "status": "revoked"},
            self.admin,
        )
        starter = self.register("starter2")
        self.grant_plan("starter2", "pro", 10)
        self.assertEqual(
            self.call(
                "/api/commercial/redemption/preview", "POST", {"code": code}, starter
            )["status"].split()[0],
            "409",
        )
        self.assertEqual(
            self.call(
                "/api/admin/redemptions/status",
                "POST",
                {"id": created["json"]["id"], "status": "active"},
                self.admin,
            )["status"].split()[0],
            "400",
        )
        service = self.create_redemption(
            benefit_type="service",
            plan="",
            service_key="setup-import",
            units=2,
            duration_days=0,
            max_uses=2,
            per_shop_limit=1,
        )
        self.assertEqual(service["status"], "201 Created", service)
        scode = service["json"]["code"]
        preview = self.call(
            "/api/commercial/redemption/preview", "POST", {"code": scode}, starter
        )
        self.assertEqual(preview["status"], "200 OK", preview)
        self.assertEqual(preview["json"]["preview"]["units"], 2)
        redeemed = self.call(
            "/api/commercial/redemption/redeem",
            "POST",
            {"code": scode, "operation_id": str(uuid.uuid4())},
            starter,
        )
        self.assertEqual(redeemed["status"], "200 OK", redeemed)
        grant_id = redeemed["json"]["result"]["grant_id"]
        first = self.call(
            "/api/admin/service-usage",
            "POST",
            {"grant_id": grant_id, "units": 1, "action": "import", "case_id": "CASE-1"},
            self.admin,
        )
        self.assertEqual(first["status"], "200 OK", first)
        self.assertEqual(first["json"]["remaining"], 1)
        too_many = self.call(
            "/api/admin/service-usage",
            "POST",
            {"grant_id": grant_id, "units": 2, "action": "import"},
            self.admin,
        )
        self.assertEqual(too_many["status"], "400 Bad Request")
        second = self.call(
            "/api/admin/service-usage",
            "POST",
            {"grant_id": grant_id, "units": 1, "action": "import"},
            self.admin,
        )
        self.assertEqual(second["json"]["remaining"], 0)

    def test_two_shops_race_for_last_redemption_slot_only_one_wins(self):
        created = self.create_redemption(max_uses=1, per_shop_limit=1)
        code = created["json"]["code"]
        first = self.register("racerone")
        second = self.register("racertwo")
        self.grant_plan("racerone", "pro", 10)
        self.grant_plan("racertwo", "pro", 10)
        barrier = threading.Barrier(2)
        results = {}
        errors = []

        def redeem(user, cookie):
            try:
                barrier.wait(timeout=5)
                results[user] = self.call(
                    "/api/commercial/redemption/redeem",
                    "POST",
                    {"code": code, "operation_id": str(uuid.uuid4())},
                    cookie,
                )
            except Exception as exc:
                errors.append(exc)

        threads = [
            threading.Thread(target=redeem, args=("racerone", first)),
            threading.Thread(target=redeem, args=("racertwo", second)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertEqual(errors, [])
        statuses = sorted(result["status"].split()[0] for result in results.values())
        self.assertEqual(statuses, ["200", "409"], results)
        with app.db() as c:
            self.assertEqual(
                c.execute("SELECT COUNT(*) FROM redemption_events").fetchone()[0], 1
            )
            self.assertEqual(
                c.execute(
                    "SELECT COUNT(*) FROM entitlement_grants WHERE source_type='redemption'"
                ).fetchone()[0],
                1,
            )

    def test_coupon_revision_creates_new_version_and_preserves_history(self):
        self.approve_test_pricing()
        self.assertEqual(self.create_coupon(cycle_limit=2)["status"], "201 Created")
        cookie = self.register("revbuyer")
        before = self.call("/api/commercial/coupon/quote", "POST", {"code": "LAUNCH20", "plan": "pro"}, cookie)
        self.assertEqual(before["status"], "200 OK")
        self.assertEqual(before["json"]["quote"]["coupon_version"], 1)
        now = app.now()
        old_op = str(uuid.uuid4())
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            reserved = commercial_codes.reserve_coupon(
                c, "LAUNCH20", "pro", 2900, "revbuyer", old_op, now + 600, now,
                commercial_policy.DEFAULT_POLICY,
            )
            self.assertEqual(reserved["coupon_version"], 1)
            self.assertEqual(reserved["discount_minor"], 580)
            commercial_codes.reserve_coupon(
                c, "LAUNCH20", "pro", 2900, "otherbuyer", str(uuid.uuid4()), now + 600, now,
                commercial_policy.DEFAULT_POLICY,
            )
            c.commit()
        revised = self.call(
            "/api/admin/coupons/revise", "POST",
            {"code": "LAUNCH20", "reason": "提高折扣", "name": "Launch 25", "bps": 2500}, self.admin,
        )
        self.assertEqual(revised["status"], "200 OK", revised)
        after = self.call("/api/commercial/coupon/quote", "POST", {"code": "LAUNCH20", "plan": "pro"}, cookie)
        self.assertEqual(after["status"], "200 OK")
        self.assertEqual(before["json"]["quote"]["discount_minor"], 580)
        self.assertEqual(after["json"]["quote"]["discount_minor"], 725)
        self.assertEqual(after["json"]["quote"]["coupon_version"], 2)
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            consumed = commercial_codes.consume_coupon(c, old_op, now + 2)
            self.assertEqual(consumed["coupon_version"], 1)
            self.assertEqual(consumed["discount_minor"], 580)
            self.assertEqual(consumed["payable_minor"], 2320)
            c.commit()
        versions = self.call("/api/admin/coupons/versions", "POST", {"code": "LAUNCH20"}, self.admin)
        self.assertEqual(versions["status"], "200 OK")
        rows = versions["json"]["versions"]
        self.assertEqual([(x["version"], x["bps"], x["name"]) for x in rows],
                         [(1, 2000, "Launch"), (2, 2500, "Launch 25")])
        self.assertEqual(rows[1]["reason"], "提高折扣")
        self.assertEqual(rows[0]["reason"], "create")
        denied = self.call("/api/admin/coupons/revise", "POST", {"code": "LAUNCH20", "bps": 2500}, self.admin)
        self.assertEqual(denied["status"], "400 Bad Request")
        below_usage = self.call(
            "/api/admin/coupons/revise", "POST",
            {"code": "LAUNCH20", "max_uses": 1, "reason": "名額不可低於已使用及預留"},
            self.admin,
        )
        self.assertEqual(below_usage["status"], "400 Bad Request")
        self.call("/api/admin/coupons/status", "POST", {"code": "LAUNCH20", "status": "archived"}, self.admin)
        archived = self.call("/api/admin/coupons/revise", "POST", {"code": "LAUNCH20", "bps": 2500, "reason": "x"}, self.admin)
        self.assertEqual(archived["status"], "400 Bad Request")
        with app.db() as c:
            audit = c.execute(
                "SELECT detail FROM admin_audit WHERE action='coupon.revise' ORDER BY id DESC LIMIT 1"
            ).fetchone()
            self.assertIn("reason=提高折扣", audit["detail"])

    def test_legacy_coupon_migration_backfills_version_once(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.execute(
            """CREATE TABLE coupon_campaigns(
            id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,code TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'active',kind TEXT NOT NULL,amount_minor INTEGER NOT NULL DEFAULT 0,
            bps INTEGER NOT NULL DEFAULT 0,fixed_price_minor INTEGER NOT NULL DEFAULT 0,
            currency TEXT NOT NULL DEFAULT 'HKD',valid_from INTEGER NOT NULL,valid_to INTEGER NOT NULL,
            max_uses INTEGER NOT NULL,per_shop_limit INTEGER NOT NULL,eligible_plan TEXT NOT NULL DEFAULT '',
            eligible_first_payment INTEGER NOT NULL DEFAULT 0,cycle_limit INTEGER NOT NULL DEFAULT 1,
            created_by TEXT NOT NULL,policy_version TEXT NOT NULL,created INTEGER NOT NULL,updated INTEGER NOT NULL)"""
        )
        c.execute(
            """INSERT INTO coupon_campaigns(name,code,status,kind,bps,valid_from,valid_to,max_uses,
            per_shop_limit,created_by,policy_version,created,updated)
            VALUES('Legacy','OLD20','active','percent',2000,1,4102444800,5,2,'legacy-admin','v1',10,10)"""
        )
        commercial_codes.migrate(c)
        legacy = c.execute("SELECT id,version,max_shops FROM coupon_campaigns WHERE code='OLD20'").fetchone()
        self.assertEqual((legacy["version"], legacy["max_shops"]), (1, 5))
        self.assertEqual(
            c.execute(
                "SELECT version,name,bps,reason FROM coupon_versions WHERE coupon_id=?", (legacy["id"],)
            ).fetchone()[:],
            (1, "Legacy", 2000, "backfill"),
        )
        commercial_codes.migrate(c)
        self.assertEqual(
            c.execute("SELECT COUNT(*) FROM coupon_versions WHERE coupon_id=?", (legacy["id"],)).fetchone()[0],
            1,
        )
        c.close()

    def test_validation_and_alert_on_bad_inputs(self):
        for bad in (
            {"benefit_type": "plan_days", "plan": "free", "duration_days": 30},
            {"benefit_type": "plan_days", "plan": "pro", "duration_days": 0},
            {"benefit_type": "service", "service_key": "Bad Key!", "units": 1},
            {"benefit_type": "service", "service_key": "import", "units": 0},
            {
                "benefit_type": "plan_days",
                "plan": "pro",
                "duration_days": 30,
                "max_uses": 2,
                "per_shop_limit": 3,
            },
            {
                "benefit_type": "plan_days",
                "plan": "pro",
                "duration_days": 30,
                "redeem_to": app.now() - 1,
            },
        ):
            result = self.create_redemption(**bad)
            self.assertEqual(result["status"], "400 Bad Request", (bad, result))
        cookie = self.register("validator")
        self.assertEqual(
            self.call(
                "/api/commercial/redemption/redeem",
                "POST",
                {"code": "bad", "operation_id": "not-a-uuid"},
                cookie,
            )["status"].split()[0],
            "400",
        )
        self.assertEqual(
            self.call(
                "/api/commercial/redemption/preview",
                "POST",
                {"code": "TMRD-NOTREAL"},
                cookie,
            )["status"].split()[0],
            "409",
        )
        self.assertEqual(
            self.call("/api/commercial/account", "GET", None, cookie)["status"],
            "200 OK",
        )


if __name__ == "__main__":
    unittest.main()
