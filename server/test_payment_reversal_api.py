"""WSGI regression for owner-only receipt reversal, replay and cross-period evidence."""
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from threading import Barrier
import unittest
import uuid
from unittest.mock import patch

import test_staff

app = test_staff.app


class PaymentReversalApiTests(unittest.TestCase):
    setUp = test_staff.StaffTests.setUp
    call = test_staff.StaffTests.call
    success = test_staff.StaffTests.success
    register = test_staff.StaffTests.register
    create = test_staff.StaffTests.create
    login = test_staff.StaffTests.login
    owner_password = test_staff.StaffTests.owner_password
    password = test_staff.StaffTests.password

    def test_owner_reversal_api_role_duplicate_replay_and_cross_month(self):
        with patch.dict(os.environ, TALLY_ORDER_PAYMENTS="1"):
            cur = self.success(self.call("/api/shop", cookie=self.owner))
            f = cur["file"]
            d = cur["file"]["data"]
            rev = cur["revision"]
            now_s = app.now()
            today = (datetime.fromtimestamp(now_s, timezone.utc) + timedelta(hours=8)).date()
            earlier = (today.replace(day=1) - timedelta(days=1)).isoformat()
            at = now_s * 1000

            def put(data, revision=None, cookie=None, op=None, expected="200"):
                body = dict(file=dict(f, data=data), revision=rev if revision is None else revision,
                            operation_id=op or str(uuid.uuid4()))
                response = self.call("/api/shop", "PUT", body, cookie or self.owner)
                self.assertEqual(response["status"].split()[0], expected, response["json"])
                return response

            item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                        stock=3, low=0, img="")
            d["items"] = [item]
            rev = put(d)["json"]["revision"]

            line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 1}
            order = dict(id="order", number="TM-00001", state="unpaid", at=at, until=0, customer="Walk-in",
                         kind="direct", ship="自取", address=None, fee=0, total=1000, tracking="", method="現金",
                         lines=[line])
            payment = dict(id="pay1", order="order", amount=1000, note="訂單收款", method="現金",
                           date=earlier, at=at, paymentEvent="payment", reference="A")
            d["orders"] = [order]
            d["serial"] = 1
            rev = put(d)["json"]["revision"]
            order["paymentVersion"] = 1
            order["state"] = "paid"
            d["money"] = [payment]
            rev = put(d)["json"]["revision"]
            saved = self.success(self.call("/api/shop", cookie=self.owner))
            saved_money = saved["file"]["data"]["money"]
            self.assertTrue(saved_money[0].get("merchantActorV1", {}).get("id"))

            reversal = dict(id="rev1", order="order", amount=-1000, note="沖銷收款 TM-00001", method="現金",
                            date=today.isoformat(), at=at + 1000, paymentEvent="reversal", reverses="pay1",
                            actor="kylestore", reason="誤記收款", reference="")
            after_doc = deepcopy(d)
            after_doc["money"].insert(0, reversal)
            after_doc["orders"][0]["state"] = "unpaid"

            # A writer staff member cannot attribute a reversal to the owner or perform one.
            self.success(self.create("alex", role="editor"))
            editor = self.login()["headers"]["Set-Cookie"].split(";")[0]
            put(after_doc, cookie=editor, expected="400")
            wrong = deepcopy(after_doc)
            wrong["money"][0]["actor"] = "intruder"
            put(wrong, expected="400")
            still = self.success(self.call("/api/shop", cookie=self.owner))
            self.assertEqual(still["revision"], rev)
            self.assertEqual(still["file"]["data"]["money"], saved_money)

            op = str(uuid.uuid4())
            body = dict(file=dict(f, data=after_doc), revision=rev, operation_id=op)
            ok = self.call("/api/shop", "PUT", body, self.owner)
            self.assertEqual(ok["status"].split()[0], "200", ok["json"])
            new_rev = ok["json"]["revision"]
            self.assertTrue(ok["json"].get("actor_stamp"), ok["json"])
            after = self.success(self.call("/api/shop", cookie=self.owner))
            self.assertEqual(after["file"]["data"]["orders"][0]["state"], "unpaid")
            money = after["file"]["data"]["money"]
            self.assertEqual(next(m for m in money if m["id"] == "pay1"), saved_money[0])
            row = next(m for m in money if m["paymentEvent"] == "reversal")
            self.assertEqual((row["amount"], row["reverses"], row["actor"], row["reason"], row["date"]),
                             (-1000, "pay1", "kylestore", "誤記收款", today.isoformat()))
            self.assertTrue(row.get("merchantActorV1", {}).get("id"))

            # Same operation payload replays the original receipt and does not add a second event.
            replay = self.call("/api/shop", "PUT", body, self.owner)
            self.assertEqual(replay["status"].split()[0], "200", replay["json"])
            self.assertTrue(replay["json"].get("duplicate"), replay["json"])
            self.assertEqual(self.success(self.call("/api/shop", cookie=self.owner))["revision"], new_rev)

            # A new operation cannot reverse the same original receipt again.
            duplicate = deepcopy(after["file"]["data"])
            duplicate["money"].insert(0, dict(row, id="rev2"))
            put(duplicate, revision=new_rev, expected="400")
            after_dup = self.success(self.call("/api/shop", cookie=self.owner))
            self.assertEqual(after_dup["revision"], new_rev)
            self.assertEqual(len([m for m in after_dup["file"]["data"]["money"] if m.get("paymentEvent") == "reversal"]), 1)

            # Original amount cannot be overwritten in the same write as an attempted correction.
            tampered = deepcopy(after["file"]["data"])
            tampered["money"][0]["amount"] = 900
            put(tampered, revision=new_rev, expected="400")

    def test_parallel_distinct_reversals_only_one_commits(self):
        with patch.dict(os.environ, TALLY_ORDER_PAYMENTS="1"):
            cur = self.success(self.call("/api/shop", cookie=self.owner))
            f = cur["file"]
            d = cur["file"]["data"]
            rev = cur["revision"]
            now_s = app.now()
            today = (datetime.fromtimestamp(now_s, timezone.utc) + timedelta(hours=8)).date().isoformat()
            at = now_s * 1000

            def put(data, expected="200"):
                nonlocal rev
                response = self.call("/api/shop", "PUT", dict(
                    file=dict(f, data=data), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
                self.assertEqual(response["status"].split()[0], expected, response["json"])
                rev = response["json"].get("revision", rev)
                return response

            item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                        stock=2, low=0, img="")
            d["items"] = [item]
            put(d)
            line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 1}
            order = dict(id="order", number="TM-00001", state="unpaid", at=at, until=0, customer="Walk-in",
                         kind="direct", ship="自取", address=None, fee=0, total=1000, tracking="",
                         method="現金", lines=[line])
            d["orders"] = [order]
            d["serial"] = 1
            put(d)
            order["paymentVersion"] = 1
            order["state"] = "paid"
            d["money"] = [dict(id="pay1", order="order", amount=1000, note="訂單收款", method="現金",
                               date=today, at=at, paymentEvent="payment", reference="A")]
            put(d)
            candidate = deepcopy(d)
            candidate["orders"][0]["state"] = "unpaid"
            candidate["money"].insert(0, dict(id="rev1", order="order", amount=-1000, note="沖銷收款 TM-00001",
                                               method="現金", date=today, at=at + 1000, paymentEvent="reversal",
                                               reverses="pay1", actor="kylestore", reason="重複誤記", reference=""))
            gate = Barrier(2)

            def submit(_):
                body = dict(file=dict(f, data=deepcopy(candidate)), revision=rev, operation_id=str(uuid.uuid4()))
                gate.wait(timeout=10)
                return self.call("/api/shop", "PUT", body, self.owner)

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(submit, range(2)))
            self.assertEqual(sorted(r["status"].split()[0] for r in results), ["200", "409"], results)
            saved = self.success(self.call("/api/shop", cookie=self.owner))
            reversals = [m for m in saved["file"]["data"]["money"] if m.get("paymentEvent") == "reversal"]
            self.assertEqual(len(reversals), 1)
            self.assertEqual(saved["file"]["data"]["orders"][0]["state"], "unpaid")
            self.assertEqual(saved["revision"], rev + 1)


if __name__ == "__main__":
    unittest.main()
