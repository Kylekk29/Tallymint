"""WSGI receipt fencing across two authenticated sessions of the same owner."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier
import unittest
import uuid

import test_staff

app = test_staff.app


class ReceiptFencingApiTests(unittest.TestCase):
    setUp = test_staff.StaffTests.setUp
    call = test_staff.StaffTests.call
    success = test_staff.StaffTests.success
    register = test_staff.StaffTests.register
    owner_password = test_staff.StaffTests.owner_password

    def test_two_sessions_share_operation_receipt_and_fence_duplicates(self):
        cur = self.success(self.call("/api/shop", cookie=self.owner))
        f = cur["file"]
        rev = cur["revision"]
        login = self.call("/api/login", "POST", {"user": "kylestore", "password": self.owner_password})
        self.assertEqual(login["status"].split()[0], "200", login)
        second = login["headers"]["Set-Cookie"].split(";")[0]
        self.assertNotEqual(second, self.owner)

        op = str(uuid.uuid4())
        body = dict(file=f, revision=rev, operation_id=op)
        gate = Barrier(2)

        def submit(cookie):
            gate.wait(timeout=10)
            return self.call("/api/shop", "PUT", body, cookie)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(submit, (self.owner, second)))
        self.assertEqual([r["status"].split()[0] for r in results], ["200", "200"], results)
        self.assertEqual([r["json"].get("revision") for r in results], [rev + 1, rev + 1])
        self.assertEqual(sum(bool(r["json"].get("duplicate")) for r in results), 1, results)

        saved = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(saved["revision"], rev + 1)
        self.assertEqual(saved["file"], f)

        # Both sessions see the committed receipt, and neither can reuse the same operation for different content.
        for cookie in (self.owner, second):
            rec = self.call("/api/shop/reconcile", "POST", {"operation_id": op, "abandon": False}, cookie)
            self.assertEqual(rec["status"].split()[0], "200", rec)
            self.assertEqual(rec["json"], {"state": "committed", "revision": rev + 1})
        changed = deepcopy(f)
        changed["data"]["name"] = "Changed Name"
        conflict = self.call("/api/shop", "PUT", dict(
            file=changed, revision=rev + 1, operation_id=op), second)
        self.assertEqual(conflict["status"].split()[0], "409", conflict["json"])
        after_conflict = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(after_conflict["revision"], rev + 1)
        self.assertEqual(after_conflict["file"], f)

        # A second device at the old revision with a fresh operation is fenced by CAS and receives latest revision.
        stale_op = str(uuid.uuid4())
        stale = self.call("/api/shop", "PUT", dict(
            file=changed, revision=rev, operation_id=stale_op), second)
        self.assertEqual(stale["status"].split()[0], "409", stale["json"])
        self.assertEqual(stale["json"].get("revision"), rev + 1)

        # The second session can continue with a fresh operation at the latest revision; the first sees it.
        fresh = dict(file=changed, revision=rev + 1, operation_id=str(uuid.uuid4()))
        ok = self.call("/api/shop", "PUT", fresh, second)
        self.assertEqual(ok["status"].split()[0], "200", ok["json"])
        self.assertEqual(ok["json"].get("revision"), rev + 2)
        seen = self.success(self.call("/api/shop", cookie=self.owner))
        self.assertEqual(seen["revision"], rev + 2)
        self.assertEqual(seen["file"]["data"]["name"], "Changed Name")


if __name__ == "__main__":
    unittest.main()
