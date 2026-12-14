"""Deterministic synthetic tests; no accounts, database or real payments."""
import itertools
import unittest

from order_pricing import MAX_MONEY, quote, returned_value


def line(key, price, qty=1):
    return dict(id=key, price=price, qty=qty)


class OrderPricingTests(unittest.TestCase):
    def test_legacy_price_without_discount(self):
        result = quote([line("A", 12000, 2)], 200)
        self.assertEqual(result["total"], 24200)
        self.assertEqual(result["originalSubtotal"], 24000)
        self.assertEqual(result["lines"][0]["net"], 24000)

    def test_overrides_and_fixed_discount(self):
        result = quote([line("A", 1000, 2), line("B", 500)], 200, "fixed", 101, {"A": 800})
        self.assertEqual((result["originalSubtotal"], result["subtotal"], result["total"]), (2500, 2100, 2199))
        self.assertEqual([row["discount"] for row in result["lines"]], [77, 24])
        self.assertEqual([row["net"] for row in result["lines"]], [1523, 476])
        self.assertEqual(result["lines"][0]["originalPrice"], 1000)
        self.assertEqual(result["lines"][0]["unitPrice"], 800)

    def test_percentage_rounds_half_up_and_shipping_is_excluded(self):
        result = quote([line("A", 101)], 50, "percent", 5000)
        self.assertEqual((result["discount"], result["total"]), (51, 100))
        self.assertEqual(quote([line("A", 100)], 20, "percent", 10000)["total"], 20)

    def test_ties_are_stable_across_input_order(self):
        lines = [line("C", 1), line("B", 1), line("A", 1)]
        for perm in itertools.permutations(lines):
            result = quote(list(perm), 0, "fixed", 2)
            self.assertEqual({row["id"]: row["discount"] for row in result["lines"]}, {"A": 1, "B": 1, "C": 0})

    def test_allocations_are_bounded_and_reconcile(self):
        for prices in itertools.product(range(1, 6), repeat=3):
            lines = [line(str(i), price) for i, price in enumerate(prices)]
            for discount in range(sum(prices)):
                result = quote(lines, 10, "fixed", discount)
                self.assertEqual(sum(row["discount"] for row in result["lines"]), discount)
                self.assertEqual(sum(row["net"] for row in result["lines"]) + 10, result["total"])
                self.assertTrue(all(0 <= row["discount"] <= row["gross"] for row in result["lines"]))

    def test_zero_override_and_high_amount_precision(self):
        result = quote([line("A", 100), line("B", 99999999899)], 0, "percent", 3333, {"A": 0})
        self.assertEqual(result["lines"][0]["net"], 0)
        self.assertEqual(result["discount"], (99999999899 * 3333 + 5000) // 10000)
        self.assertEqual(sum(row["net"] for row in result["lines"]), result["total"])

    def test_invalid_values_fail_without_mutating_lines(self):
        lines = [line("A", 100)]
        for args in [dict(mode="fixed", value=101), dict(mode="percent", value=10001),
                     dict(mode="fixed", value=True), dict(mode="fixed", value=1.5),
                     dict(mode="fixed", value=100), dict(mode="none", value=1),
                     dict(mode="invalid"), dict(overrides={"B": 1}),
                     dict(overrides={"A": -1}), dict(fee=MAX_MONEY)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                quote(lines, **args)
        self.assertEqual(lines, [line("A", 100)])
        for bad in [[], [line("A", 1), line("A", 2)], [line("A", True)], [line("A", 1, 10000)],
                    [line("", 1)], [line("A", MAX_MONEY, 2)]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                quote(bad)

    def test_partial_returns_sum_to_net_exactly(self):
        for net in range(0, 30):
            for qty in range(1, 10):
                values = [returned_value(net, qty, count, 1) for count in range(qty)]
                self.assertEqual(sum(values), net)
                self.assertTrue(all(value >= 0 for value in values))
                self.assertEqual(returned_value(net, qty, 0, qty), net)
                self.assertEqual(returned_value(net, qty, 0, 1), values[0])
        with self.assertRaises(ValueError):
            returned_value(100, 2, 1, 2)


if __name__ == "__main__":
    unittest.main()
