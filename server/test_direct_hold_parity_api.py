"""WSGI parity: a hold and a direct unpaid order share the same last-unit allocation."""
from copy import deepcopy
import unittest
import uuid

import test_staff

app = test_staff.app


class DirectHoldParityApiTests(unittest.TestCase):
    setUp = test_staff.StaffTests.setUp
    call = test_staff.StaffTests.call
    success = test_staff.StaffTests.success
    register = test_staff.StaffTests.register
    owner_password = test_staff.StaffTests.owner_password

    def test_last_unit_hold_blocks_rebased_direct_order_and_release_restores_it(self):
        cur = self.success(self.call("/api/shop", cookie=self.owner))
        f = cur["file"]
        d = cur["file"]["data"]
        rev = cur["revision"]
        at = app.now() * 1000

        def put(data, expected="200"):
            nonlocal rev
            r = self.call("/api/shop", "PUT", dict(
                file=dict(f, data=data), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
            self.assertEqual(r["status"].split()[0], expected, r["json"])
            if expected == "200":
                rev = r["json"]["revision"]
            return r

        item = dict(id="sku", sku="BAG", name="Bag", color="Black", size="M", price=1000, cost=400,
                    stock=1, low=0, img="")
        d["items"] = [item]
        put(d)
        line = {k: v for k, v in item.items() if k in ("id", "sku", "name", "color", "size", "price", "cost")} | {"qty": 1}
        d["orders"] = [dict(id="H", number="TM-00001", state="hold", at=at, until=at + 3600000,
                            customer="@holder", ship="自取", address=None, fee=0, total=1000,
                            tracking="", method="現金", lines=[line])]
        d["serial"] = 1
        put(d)
        saved = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(saved["revision"], rev)
        self.assertEqual(saved["file"]["data"]["orders"][0]["state"], "hold")

        direct = deepcopy(saved["file"]["data"])
        direct["orders"].append(dict(
            id="D", number="TM-00002", kind="direct", state="unpaid", at=at, until=0,
            customer="walk-in", ship="自取", address=None, fee=0, total=1000, tracking="",
            method="現金", lines=[line]))
        direct["serial"] = 2
        r = self.call("/api/shop", "PUT", dict(
            file=dict(f, data=direct), revision=rev, operation_id=str(uuid.uuid4())), self.owner)
        self.assertEqual(r["status"].split()[0], "400", r["json"])
        unchanged = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(unchanged["revision"], rev)
        self.assertEqual(len(unchanged["file"]["data"]["orders"]), 1)

        cancelled = deepcopy(saved["file"]["data"])
        cancelled["orders"][0]["state"] = "cancelled"
        put(cancelled)
        reopened = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(reopened["revision"], rev)
        retry = deepcopy(reopened["file"]["data"])
        retry["orders"].append(dict(
            id="D", number="TM-00002", kind="direct", state="unpaid", at=at, until=0,
            customer="walk-in", ship="自取", address=None, fee=0, total=1000, tracking="",
            method="現金", lines=[line]))
        retry["serial"] = 2
        put(retry)
        final = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(len(final["file"]["data"]["orders"]), 2)
        self.assertEqual(final["file"]["data"]["orders"][1]["state"], "unpaid")
        self.assertEqual(final["file"]["data"]["items"][0]["stock"], 1)


if __name__ == "__main__":
    unittest.main()
