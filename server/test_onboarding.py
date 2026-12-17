import os
import re
import unittest
import uuid
from unittest.mock import patch

import test_app


app = test_app.app
PATH = "/api/onboarding"
PASSWORD = "synthetic-onboarding-password"


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        options = patch.dict(os.environ, TALLY_ACCOUNT_V2="1", TALLY_OPEN_SIGNUP="1")
        options.start()
        self.addCleanup(options.stop)
        api = test_app.ApiTests()
        api.setUp()
        self.addCleanup(api.tearDown)
        self.call = api.call

    def register(self, name, verify=True):
        data = dict(v=1, id=uuid.uuid4().hex[:16].upper(), name=name, serial=0,
                    items=[], orders=[], money=[], methods=[], pre=[], moves=[])
        file = dict(format="Tallymint-2", user=name, data=data)
        with (patch.object(app, "mail_ready", return_value=True), patch.object(app, "send_email") as mail):
            result = self.call("/api/register", "POST", dict(
                user=name, email=name + "@example.test", password=PASSWORD, file=file,
            ))
        self.assertTrue(result["status"].startswith("201"), result["json"])
        if verify:
            token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
            confirmed = self.call("/api/auth/verify/confirm", "POST", {"token": token})
            self.assertTrue(confirmed["status"].startswith("200"), confirmed["json"])
        return result["headers"]["Set-Cookie"].split(";", 1)[0], file

    def assert_success(self, response):
        self.assertTrue(response["status"].startswith("200"), response["json"])
        return response["json"]

    def action(self, cookie, action, revision):
        return self.call(PATH, "PUT", {"action": action, "version": 1, "revision": revision}, cookie)

    def test_tutorial_resume_restart_and_stale_retries_do_not_touch_trade_data(self):
        owner, _ = self.register("onboard-shop")
        before = self.assert_success(self.call("/api/shop", cookie=owner))
        first = self.assert_success(self.call(PATH, cookie=owner))
        self.assertEqual(first["tutorial"], {"step": "profile", "state": "active"})
        advanced = self.assert_success(self.action(owner, "advance", 0))
        self.assertEqual(advanced["tutorial"], {"step": "products", "state": "active"})
        replay = self.action(owner, "advance", 0)
        self.assertTrue(replay["status"].startswith("409"))
        self.assertEqual(replay["json"]["tutorial"], advanced["tutorial"])
        skipped = self.assert_success(self.action(owner, "skip", advanced["revision"]))
        self.assertEqual(skipped["tutorial"], {"step": "products", "state": "skipped"})

        app.init()
        login = self.call("/api/login", "POST", {"user": "onboard-shop", "password": PASSWORD})
        second_device = login["headers"]["Set-Cookie"].split(";", 1)[0]
        self.assertEqual(self.assert_success(self.call(PATH, cookie=second_device)), skipped)
        for action in ("resume", "advance", "advance"):
            skipped = self.assert_success(self.action(second_device, action, skipped["revision"]))
        self.assertEqual(skipped["tutorial"], {"step": None, "state": "completed"})
        restarted = self.assert_success(self.action(second_device, "restart", skipped["revision"]))
        self.assertEqual(restarted["tutorial"], first["tutorial"])
        after = self.assert_success(self.call("/api/shop", cookie=owner))
        self.assertEqual({k: v for k, v in after.items() if k != "server_time"},
                         {k: v for k, v in before.items() if k != "server_time"})

    def test_checklist_reflects_only_committed_owner_data_and_is_tenant_scoped(self):
        owner, file = self.register("onboard-owner")
        other, _ = self.register("onboard-other", verify=False)
        initial = self.assert_success(self.call(PATH, cookie=owner))
        self.assertEqual(initial["next_step"], "profile_complete")
        other_view = self.assert_success(self.call(PATH, cookie=other))
        self.assertFalse(other_view["checklist"]["email_verified"])
        self.assertTrue(self.call(PATH, cookie=owner, headers={
            "HTTP_X_TALLY_WORKSPACE": "onboard-other",
        })["status"].startswith("401"))
        self.assertTrue(self.call(PATH, "PUT", {"version": 1, "revision": 0, "action": "skip"},
                                  owner, headers={"HTTP_ORIGIN": "https://other.example"})["status"].startswith("403"))

        file["data"]["ownerName"] = "Fixture Owner"
        file["data"]["items"] = [dict(id="Item", sku="SHOP-1", name="Bag", color="Blue", size="M",
                                      price=1234, cost=450, stock=2, low=1, img="")]

        def save(revision):
            self.assert_success(self.call("/api/shop", "PUT", {"file": file, "revision": revision,
                                                                "operation_id": str(uuid.uuid4())}, owner))

        save(1)
        updated = self.assert_success(self.call(PATH, cookie=owner))
        self.assertEqual(updated["checklist"], {"email_verified": True, "profile_complete": True,
                                                "has_products": True, "first_order": False})
        self.assertEqual(updated["next_step"], "first_order")
        self.assertEqual(updated["tutorial"], initial["tutorial"])

        at = app.now() * 1000
        line = dict(id="Item", sku="SHOP-1", name="Bag", color="Blue", size="M",
                    price=1234, cost=450, qty=1)
        order = dict(id="order", number="TM-00001", at=at, until=at + 3600000,
                     kind="reservation", state="hold", customer="Fixture Customer", ship="自取",
                     fee=0, total=1234, lines=[line], method="現金", tracking="")
        file["data"].update(orders=[order], serial=1)
        save(2)
        self.assertFalse(self.assert_success(self.call(PATH, cookie=owner))["checklist"]["first_order"])
        order["state"] = "unpaid"
        save(3)
        confirmed = self.assert_success(self.call(PATH, cookie=owner))
        self.assertTrue(confirmed["checklist"]["first_order"])
        self.assertIsNone(confirmed["next_step"])

        created = self.call("/api/staff", "POST", {"action": "create", "username": "helper",
                            "role": "editor", "new_password": PASSWORD}, owner)
        self.assertTrue(created["status"].startswith("2"), created["json"])
        employee = self.call("/api/login", "POST", {"user": "onboard-owner_helper", "password": PASSWORD})
        staff = employee["headers"]["Set-Cookie"].split(";", 1)[0]
        self.assertTrue(self.call(PATH, cookie=staff, headers={
            "HTTP_X_TALLY_WORKSPACE": "onboard-owner",
        })["status"].startswith("401"))

    def test_v2_practice_requires_product_and_is_idempotent(self):
        owner, file = self.register("practice-owner")
        self.assertTrue(self.action(owner, "practice", 0)["status"].startswith("409"))
        file["data"]["items"] = [dict(id="Item", sku="PRACTICE-1", name="Bag", color="Standard", size="One",
                                      price=12800, cost=0, stock=1, low=0, img="")]
        self.assert_success(self.call("/api/shop", "PUT", {"file": file, "revision": 1,
                                                          "operation_id": str(uuid.uuid4())}, owner))
        before = self.assert_success(self.call("/api/shop", cookie=owner))
        done = self.assert_success(self.action(owner, "practice", 0))
        self.assertEqual(done["v2_checklist"], {"shop_name": True, "has_products": True, "practice": True})
        self.assertFalse(done["checklist"]["first_order"])
        self.assertTrue(self.action(owner, "practice", 0)["status"].startswith("409"))
        self.assertEqual(self.assert_success(self.action(owner, "practice", done["revision"])), done)
        after = self.assert_success(self.call("/api/shop", cookie=owner))
        self.assertEqual(before["file"], after["file"])
