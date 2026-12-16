"""WSGI regressions for unpaid / hold partial cancellation through locked shop PUT."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import os
from threading import Barrier
import unittest
import uuid
from unittest.mock import patch

import managed_validation
import test_staff

app = test_staff.app


class PartialCancelApiTests(unittest.TestCase):
    setUp = test_staff.StaffTests.setUp
    call = test_staff.StaffTests.call
    success = test_staff.StaffTests.success
    register = test_staff.StaffTests.register
    owner_password = test_staff.StaffTests.owner_password

    def test_hold_partial_cancel_persists_history_and_is_replay_safe(self):
        cur = self.success(self.call("/api/shop", cookie=self.owner))
        f = cur["file"]
        d = cur["file"]["data"]
        rev = cur["revision"]
        at = app.now() * 1000

        def put(data, revision=None, op=None, expected="200"):
            body = dict(file=dict(f, data=data), revision=rev if revision is None else revision,
                        operation_id=op or str(uuid.uuid4()))
            r = self.call("/api/shop", "PUT", body, self.owner)
            self.assertEqual(r["status"].split()[0], expected, r["json"])
            return r

        item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                    stock=5, low=0, img="")
        d["items"] = [item]
        rev = put(d)["json"]["revision"]
        line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 2}
        order = dict(id="hold1", number="TM-00001", state="hold", at=at, until=at + 36000000,
                     customer="@abc", ship="自取", address=None, fee=0, total=2000, tracking="",
                     method="現金", lines=[line])
        d["orders"] = [order]
        d["serial"] = 1
        rev = put(d)["json"]["revision"]
        before = deepcopy(d)

        after = deepcopy(d)
        after["orders"][0]["lines"] = [dict(line, qty=1)]
        after["orders"][0]["total"] = 1000
        after["orders"][0]["itemChanges"] = [dict(
            at=app.now() * 1000, reason="部分取消",
            lines=[managed_validation.line_snapshot(dict(line))], fee=0, total=2000)]
        op = str(uuid.uuid4())
        body = dict(file=dict(f, data=after), revision=rev, operation_id=op)
        ok = self.call("/api/shop", "PUT", body, self.owner)
        self.assertEqual(ok["status"].split()[0], "200", ok["json"])
        new_rev = ok["json"]["revision"]
        self.assertEqual(new_rev, rev + 1)
        saved = self.success(self.call("/api/shop", cookie=self.owner))
        data = saved["file"]["data"]
        self.assertEqual(data["orders"][0]["lines"][0]["qty"], 1)
        self.assertEqual(data["orders"][0]["total"], 1000)
        self.assertEqual(data["orders"][0]["state"], "hold")
        self.assertEqual(len(data["orders"][0]["itemChanges"]), 1)
        self.assertEqual(data["orders"][0]["itemChanges"][0]["reason"], "部分取消")
        self.assertEqual(data["items"][0]["stock"], 5)  # on-hand only falls on delivery, not hold or its reduction
        self.assertEqual(saved["revision"], new_rev)

        # The original snapshot is retained in itemChanges; the old request cannot overwrite the new revision.
        replay = self.call("/api/shop", "PUT", body, self.owner)
        self.assertEqual(replay["status"].split()[0], "200", replay["json"])
        self.assertTrue(replay["json"].get("duplicate"), replay["json"])
        stale = self.call("/api/shop", "PUT", dict(body, operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(stale["status"].split()[0], "409", stale["json"])
        self.assertEqual(self.success(self.call("/api/shop", cookie=self.owner))["revision"], new_rev)

        # Partial cancellation cannot increase a quantity or add a line.
        grow = deepcopy(data)
        grow["orders"][0]["lines"][0]["qty"] = 2
        grow["orders"][0]["total"] = 2000
        grow["orders"][0]["itemChanges"][-1]["at"] = app.now() * 1000
        r = self.call("/api/shop", "PUT", dict(file=dict(f, data=grow), revision=new_rev,
                                               operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(r["status"].split()[0], "400", r["json"])

        # Paid receipts are outside this unpaid/hold amendment path; they must use correction/refund flows.
        paid = deepcopy(before)
        paid["orders"][0]["paymentVersion"] = 1
        paid["orders"][0]["state"] = "paid"
        paid["orders"][0]["itemChanges"] = [dict(
            at=app.now() * 1000, reason="部分取消",
            lines=[managed_validation.line_snapshot(dict(line))], fee=0, total=2000)]
        r = self.call("/api/shop", "PUT", dict(file=dict(f, data=paid), revision=new_rev,
                                               operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(r["status"].split()[0], "400", r["json"])

    def test_parallel_partial_cancellations_only_one_revision_commits(self):
        cur = self.success(self.call("/api/shop", cookie=self.owner))
        f = cur["file"]
        d = cur["file"]["data"]
        rev = cur["revision"]
        at = app.now() * 1000

        def put(data):
            nonlocal rev
            r = self.call("/api/shop", "PUT", dict(
                file=dict(f, data=data), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
            self.assertEqual(r["status"].split()[0], "200", r["json"])
            rev = r["json"]["revision"]

        item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                    stock=5, low=0, img="")
        d["items"] = [item]
        put(d)
        line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 3}
        d["orders"] = [dict(id="hold1", number="TM-00001", state="hold", at=at, until=at + 36000000,
                            customer="@abc", ship="自取", address=None, fee=0, total=3000, tracking="",
                            method="現金", lines=[line])]
        d["serial"] = 1
        put(d)

        def candidate(qty):
            row = deepcopy(d)
            row["orders"][0]["lines"] = [dict(line, qty=qty)]
            row["orders"][0]["total"] = 1000 * qty
            row["orders"][0]["itemChanges"] = [dict(
                at=app.now() * 1000, reason="部分取消",
                lines=[managed_validation.line_snapshot(dict(line))], fee=0, total=3000)]
            return row

        gate = Barrier(2)

        def submit(qty):
            body = dict(file=dict(f, data=candidate(qty)), revision=rev, operation_id=str(uuid.uuid4()))
            gate.wait(timeout=10)
            return self.call("/api/shop", "PUT", body, self.owner)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(submit, (2, 1)))
        self.assertEqual(sorted(r["status"].split()[0] for r in results), ["200", "409"], results)
        saved = self.success(self.call("/api/shop", cookie=self.owner))
        order = saved["file"]["data"]["orders"][0]
        self.assertEqual(saved["revision"], rev + 1)
        self.assertEqual(order["state"], "hold")
        self.assertEqual(len(order["itemChanges"]), 1)
        self.assertIn(order["lines"][0]["qty"], (1, 2))
        self.assertEqual(order["total"], order["lines"][0]["qty"] * 1000)
        self.assertEqual(saved["file"]["data"]["items"][0]["stock"], 5)

    def test_expired_hold_cannot_be_partially_cancelled(self):
        cur = self.success(self.call("/api/shop", cookie=self.owner))
        f = cur["file"]
        d = cur["file"]["data"]
        rev = cur["revision"]
        at = app.now() * 1000

        def put(data):
            nonlocal rev
            r = self.call("/api/shop", "PUT", dict(
                file=dict(f, data=data), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
            self.assertEqual(r["status"].split()[0], "200", r["json"])
            rev = r["json"]["revision"]

        item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                    stock=5, low=0, img="")
        d["items"] = [item]
        put(d)
        line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 2}
        d["orders"] = [dict(id="hold1", number="TM-00001", state="hold", at=at, until=at + 3600000,
                            customer="@abc", ship="自取", address=None, fee=0, total=2000, tracking="",
                            method="現金", lines=[line])]
        d["serial"] = 1
        put(d)
        candidate = deepcopy(d)
        candidate["orders"][0]["lines"] = [dict(line, qty=1)]
        candidate["orders"][0]["total"] = 1000
        candidate["orders"][0]["itemChanges"] = [dict(
            at=app.now() * 1000, reason="部分取消",
            lines=[managed_validation.line_snapshot(dict(line))], fee=0, total=2000)]
        future = app.now() + 3700
        with patch.object(app, "now", return_value=future):
            expired = self.call("/api/shop", "PUT", dict(
                file=dict(f, data=candidate), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(expired["status"].split()[0], "409", expired["json"])
        self.assertEqual(expired["json"]["revision"], rev + 1)
        self.assertEqual(expired["json"]["file"]["data"]["orders"][0]["state"], "expired")
        saved = self.success(self.call("/api/shop", cookie=self.owner))
        order = saved["file"]["data"]["orders"][0]
        self.assertEqual(order["state"], "expired")
        self.assertEqual(order["lines"][0]["qty"], 2)
        self.assertNotIn("itemChanges", order)
        self.assertEqual(saved["file"]["data"]["items"][0]["stock"], 5)

        retry = self.call("/api/shop", "PUT", dict(
            file=dict(f, data=candidate), revision=saved["revision"],
            operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(retry["status"].split()[0], "400", retry["json"])


if __name__ == "__main__":
    unittest.main()
