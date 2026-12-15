"""Persistent isolated public demo sessions."""

import base64
import copy
import json
import os
import secrets
import threading
import unittest
import uuid
from unittest.mock import patch

import test_app
import demo

app = test_app.app
HEADER = "Set-Cookie"


class DemoTests(unittest.TestCase):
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
        self.sent = 0

    def start(self):
        result = self.call("/api/demo/session")
        self.assertEqual(result["status"].split()[0], "200", result)
        header = result["headers"][HEADER]
        self.assertIn(demo.COOKIE + "=", header)
        self.assertIn("HttpOnly", header)
        self.assertIn("Secure", header)
        self.assertIn("SameSite=Strict", header)
        return header.split(";", 1)[0], result["json"]

    def put(self, cookie, data, revision, operation_id=None):
        return self.call(
            "/api/demo/session",
            "PUT",
            {
                "data": data,
                "revision": revision,
                "operation_id": operation_id or str(uuid.uuid4()),
            },
            cookie,
        )

    def test_session_persists_across_reload_restart_and_is_isolated(self):
        cookie_a, first = self.start()
        self.assertEqual(first["revision"], 1)
        self.assertEqual(first["seed_version"], demo.SEED_VERSION)
        data = first["data"]
        self.assertGreaterEqual(len(data["items"]), 40)
        last = next(i for i in data["items"] if i["sku"] == "DEMO-LAST-1")
        self.assertEqual(last["stock"], 1)
        self.assertTrue(
            any(
                o["customer"] == "@demo.shipping" and o["state"] == "paid"
                for o in data["orders"]
            )
        )
        with app.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM shops").fetchone()[0], 0)
            self.assertIsNone(
                c.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='demo_sessions'"
                ).fetchone()
            )
        self.assertTrue((app.DATA / "demo" / "demo.sqlite3").is_file())
        # Demo cookie never authenticates merchant or admin APIs.
        for path, method in (
            ("/api/shop", "GET"),
            ("/api/entitlement", "GET"),
            ("/api/billing/requests", "GET"),
        ):
            self.assertEqual(
                self.call(path, method, None, cookie_a)["status"].split()[0], "401"
            )
        self.assertEqual(
            self.call("/api/admin/shops", cookie=cookie_a)["status"].split()[0], "403"
        )
        # Reload with the same cookie returns persisted state; a new visitor gets a separate session.
        again = self.call("/api/demo/session", cookie=cookie_a)
        self.assertEqual(again["status"].split()[0], "200")
        self.assertEqual(again["json"]["revision"], 1)
        cookie_b, second = self.start()
        self.assertNotEqual(cookie_a, cookie_b)
        changed = copy.deepcopy(first["data"])
        changed["name"] = "晴日選物（示範店 A）"
        updated = self.put(cookie_a, changed, 1)
        self.assertEqual(updated["status"].split()[0], "200", updated)
        self.assertEqual(updated["json"]["revision"], 2)
        self.assertFalse(updated["json"]["duplicate"])
        reloaded = self.call("/api/demo/session", cookie=cookie_a)
        self.assertEqual(reloaded["json"]["data"]["name"], "晴日選物（示範店 A）")
        self.assertEqual(reloaded["json"]["revision"], 2)
        other = self.call("/api/demo/session", cookie=cookie_b)
        self.assertEqual(other["json"]["data"]["name"], second["data"]["name"])
        # Stale revision returns conflict with latest data; invalid/missing sessions are rejected.
        stale = self.put(cookie_a, first["data"], 1)
        self.assertEqual(stale["status"].split()[0], "409")
        self.assertEqual(stale["json"]["data"]["name"], "晴日選物（示範店 A）")
        self.assertEqual(stale["json"]["revision"], 2)
        self.assertEqual(self.put("", changed, 2)["status"].split()[0], "404")
        bad = copy.deepcopy(changed)
        bad["items"][0]["img"] = "/api/images/merchant/" + "a" * 64
        self.assertEqual(self.put(cookie_a, bad, 2)["status"].split()[0], "400")
        # Same operation + body is idempotent; same operation + different body conflicts.
        op = str(uuid.uuid4())
        once = self.put(cookie_a, changed, 2, op)
        self.assertEqual(once["status"].split()[0], "200")
        replay = self.put(cookie_a, changed, 2, op)
        self.assertEqual(replay["status"].split()[0], "200")
        self.assertTrue(replay["json"]["duplicate"])
        self.assertEqual(replay["json"]["revision"], once["json"]["revision"])
        conflicting = copy.deepcopy(changed)
        conflicting["name"] = "Other"
        self.assertEqual(
            self.put(cookie_a, conflicting, 2, op)["status"].split()[0], "409"
        )
        # Restart/reinitialise preserves demo database state.
        app.init()
        after_restart = self.call("/api/demo/session", cookie=cookie_a)
        self.assertEqual(after_restart["json"]["data"]["name"], "晴日選物（示範店 A）")
        self.assertEqual(after_restart["json"]["revision"], 3)

    def test_reset_only_current_session_events_and_expiry_cleanup(self):
        cookie_a, first = self.start()
        cookie_b, second = self.start()
        changed_a = copy.deepcopy(first["data"])
        changed_a["name"] = "A modified"
        changed_b = copy.deepcopy(second["data"])
        changed_b["name"] = "B modified"
        self.assertEqual(self.put(cookie_a, changed_a, 1)["status"].split()[0], "200")
        self.assertEqual(self.put(cookie_b, changed_b, 1)["status"].split()[0], "200")
        with app.demo.connect(app.DATA) as dc:
            self.assertEqual(
                dc.execute("SELECT COUNT(*) FROM demo_operations").fetchone()[0], 2
            )
        reset = self.call("/api/demo/session/reset", "POST", {}, cookie_a)
        self.assertEqual(reset["status"].split()[0], "200", reset)
        self.assertEqual(reset["json"]["data"]["name"], "晴日選物（示範店）")
        self.assertEqual(reset["json"]["revision"], 3)
        self.assertEqual(
            self.call("/api/demo/session", cookie=cookie_a)["json"]["data"]["name"],
            "晴日選物（示範店）",
        )
        self.assertEqual(
            self.call("/api/demo/session", cookie=cookie_b)["json"]["data"]["name"],
            "B modified",
        )
        with app.demo.connect(app.DATA) as dc:
            self.assertEqual(
                dc.execute("SELECT COUNT(*) FROM demo_operations").fetchone()[0], 1
            )
            self.assertEqual(
                dc.execute(
                    "SELECT reset_count FROM demo_sessions WHERE session_hash=?",
                    (demo.token_hash(cookie_a.split("=", 1)[1]),),
                ).fetchone()[0],
                1,
            )
        # Anonymous demo events are persisted once per session/step.
        e1 = self.call("/api/demo/events", "POST", {"step": "start"}, cookie_a)
        self.assertEqual(e1["status"].split()[0], "200")
        self.assertTrue(e1["json"]["recorded"])
        e2 = self.call("/api/demo/events", "POST", {"step": "start"}, cookie_a)
        self.assertFalse(e2["json"]["recorded"])
        self.assertEqual(
            self.call("/api/demo/events", "POST", {"step": "bad"}, cookie_a)[
                "status"
            ].split()[0],
            "400",
        )
        self.assertEqual(
            self.call("/api/demo/events", "POST", {"step": "start"})["status"].split()[
                0
            ],
            "404",
        )
        with app.demo.connect(app.DATA) as dc:
            self.assertEqual(
                dc.execute("SELECT COUNT(*) FROM demo_events").fetchone()[0], 1
            )
        # Expired session is replaced and cleaned; expiry cleanup removes old sessions.
        old_token = cookie_a.split("=", 1)[1]
        with app.demo.connect(app.DATA) as dc:
            dc.execute(
                "UPDATE demo_sessions SET expires=? WHERE session_hash=?",
                (app.now() - 1, demo.token_hash(old_token)),
            )
        renewed_header, renewed = self.start()
        self.assertEqual(renewed["revision"], 1)
        self.assertNotEqual(renewed_header.split("=", 1)[1], old_token)
        with app.demo.connect(app.DATA) as dc:
            self.assertIsNone(demo.get_session(dc, old_token, app.now()))
            dc.execute(
                "UPDATE demo_sessions SET expires=? WHERE session_hash=?",
                (app.now() - 1, demo.token_hash(cookie_b.split("=", 1)[1])),
            )
            dc.execute("BEGIN IMMEDIATE")
            removed = demo.cleanup(dc, app.now())
            dc.commit()
            self.assertGreaterEqual(removed, 1)
            self.assertEqual(
                dc.execute(
                    "SELECT COUNT(*) FROM demo_operations WHERE session_hash=?",
                    (demo.token_hash(cookie_b.split("=", 1)[1]),),
                ).fetchone()[0],
                0,
            )

    def test_quota_limits_and_no_external_side_effects(self):
        cookie, first = self.start()
        data = first["data"]
        oversized = copy.deepcopy(data)
        oversized["items"] = oversized["items"] * 3
        result = self.put(cookie, oversized, 1)
        self.assertEqual(result["status"].split()[0], "413", result)
        with app.demo.connect(app.DATA) as dc:
            h = demo.token_hash(cookie.split("=", 1)[1])
            dc.execute(
                "UPDATE demo_sessions SET request_count=? WHERE session_hash=?",
                (demo.MAX_OPERATIONS, h),
            )
        too_many = self.put(cookie, data, 1)
        self.assertEqual(too_many["status"].split()[0], "429")
        with app.demo.connect(app.DATA) as dc:
            dc.execute("DELETE FROM demo_sessions")
            for n in range(demo.MAX_SESSIONS):
                dc.execute(
                    "INSERT INTO demo_sessions(session_hash,created,last_activity,expires,seed_version,revision,shop_data) VALUES(?,?,?,?,?,1,?)",
                    (
                        f"hash{n}",
                        app.now(),
                        app.now(),
                        app.now() + 1000,
                        demo.SEED_VERSION,
                        "{}",
                    ),
                )
        full = self.call("/api/demo/session")
        self.assertEqual(full["status"].split()[0], "503")
        # Demo operations never write merchant records or call mail/billing interfaces.
        with app.demo.connect(app.DATA) as dc:
            dc.execute("DELETE FROM demo_sessions")
        cookie, first = self.start()
        with (
            patch.object(app, "send_email") as mail,
            patch.object(app, "mail_ready", return_value=True),
        ):
            changed = copy.deepcopy(first["data"])
            changed["name"] = "No side effects"
            self.assertEqual(self.put(cookie, changed, 1)["status"].split()[0], "200")
            self.assertEqual(
                self.call("/api/demo/session/reset", "POST", {}, cookie)[
                    "status"
                ].split()[0],
                "200",
            )
            self.assertEqual(
                self.call("/api/demo/events", "POST", {"step": "completed"}, cookie)[
                    "status"
                ].split()[0],
                "200",
            )
        mail.assert_not_called()
        with app.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM shops").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM operations").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM billing_requests").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM billing_receipts").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM public_orders").fetchone()[0], 0)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM entitlement_grants").fetchone()[0], 0)

    def test_concurrent_updates_and_last_unit_hold_stays_consistent(self):
        cookie, first = self.start()
        seed_data = first["data"]
        hour = 3600 * 1000
        now_ms = app.now() * 1000
        last = next(i for i in seed_data["items"] if i["sku"] == "DEMO-LAST-1")
        held_seed = seed_data
        order = {
            "id": "ORD999",
            "number": "TM-99999",
            "kind": "reservation",
            "state": "hold",
            "at": now_ms,
            "until": now_ms + 6 * hour,
            "customer": "@demo.last",
            "ship": "自取",
            "method": "待確認",
            "tracking": "",
            "fee": 0,
            "total": last["price"],
            "lines": [
                {
                    k: last[k]
                    for k in ("id", "sku", "name", "color", "size", "price", "cost")
                }
                | {"qty": 1}
            ],
            "address": None,
        }
        held_seed["orders"].append(order)
        held_seed["serial"] = len(held_seed["orders"])
        ok = self.put(cookie, held_seed, 1)
        self.assertEqual(ok["status"].split()[0], "200", ok)
        current = self.call("/api/demo/session", cookie=cookie)["json"]
        stocked = next(i for i in current["data"]["items"] if i["sku"] == "DEMO-LAST-1")
        reserved = sum(
            line["qty"]
            for o in current["data"]["orders"]
            if o["state"] in ("hold", "unpaid", "paid")
            for line in o["lines"]
            if line["id"] == stocked["id"]
        )
        self.assertEqual(stocked["stock"] - reserved, 0)
        # Two simultaneous edits based on the same revision: exactly one commits.
        cookie2, second = self.start()
        barrier = threading.Barrier(2)
        results = []

        def send(name):
            payload = copy.deepcopy(second["data"])
            payload["name"] = name
            barrier.wait(timeout=5)
            results.append(self.put(cookie2, payload, 1))

        threads = [
            threading.Thread(target=send, args=("Window A",)),
            threading.Thread(target=send, args=("Window B",)),
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=20)
        self.assertEqual(
            sorted(r["status"].split()[0] for r in results), ["200", "409"], results
        )
        latest = self.call("/api/demo/session", cookie=cookie2)["json"]
        self.assertEqual(latest["revision"], 2)
        with app.demo.connect(app.DATA) as dc:
            self.assertEqual(
                dc.execute(
                    "SELECT COUNT(*) FROM demo_operations WHERE session_hash=?",
                    (demo.token_hash(cookie2.split("=", 1)[1]),),
                ).fetchone()[0],
                1,
            )


if __name__ == "__main__":
    unittest.main()
