import copy
import unittest
from order_pricing import pricing_snapshot, valid_pricing_snapshot


class PricingSnapshotTests(unittest.TestCase):
    def test_valid_and_tampered_snapshots(self):
        lines = [dict(id="A", price=1000, qty=2), dict(id="B", price=500, qty=1)]
        snapshot = pricing_snapshot(lines, 200, "fixed", 101, {"A": 800}, "熟客折扣")
        order = dict(lines=lines, fee=200, total=2199, pricing=snapshot)
        self.assertTrue(valid_pricing_snapshot(order))
        for path, value in (("total", 1), ("fee", 201)):
            self.assertFalse(valid_pricing_snapshot(dict(order, **{path: value})))
        for key, value in (("version", True), ("discount", 0), ("reason", "\n"), ("subtotal", 1)):
            bad = copy.deepcopy(order)
            bad["pricing"][key] = value
            self.assertFalse(valid_pricing_snapshot(bad))
        bad = copy.deepcopy(order)
        bad["pricing"]["lines"][0]["net"] += 1
        self.assertFalse(valid_pricing_snapshot(bad))
        bad = copy.deepcopy(order)
        bad["lines"][0]["price"] += 1
        self.assertFalse(valid_pricing_snapshot(bad))

    def test_reason_and_noop_rejected(self):
        lines = [dict(id="A", price=100, qty=1)]
        for reason in ("", " x ", "x\n", "x" * 161):
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                pricing_snapshot(lines, 0, "fixed", 1, {}, reason)
        with self.assertRaises(ValueError):
            pricing_snapshot(lines, 0, "none", 0, {}, "no adjustment")
