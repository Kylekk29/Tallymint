import copy
import unittest
from order_pricing import quote_cart


class CartQuoteTests(unittest.TestCase):
    def setUp(self):
        self.data = {"items": [{"id": "A", "price": 1000}, {"id": "B", "price": 500}]}
        self.request = dict(lines=[dict(id="A", qty=2), dict(id="B", qty=1)],
                            fee=200, mode="fixed", value=101, overrides={"A": 800})

    def test_catalogue_quote_is_read_only(self):
        original = copy.deepcopy((self.data, self.request))
        result = quote_cart(self.data, self.request)
        self.assertEqual(result["total"], 2199)
        self.assertEqual(result["originalSubtotal"], 2500)
        self.assertEqual([row["discount"] for row in result["lines"]], [77, 24])
        self.assertEqual((self.data, self.request), original)

    def test_uses_current_catalogue_price(self):
        self.data["items"][0]["price"] = 1500
        result = quote_cart(self.data, dict(self.request, overrides={}))
        self.assertEqual(result["originalSubtotal"], 3500)
        self.assertEqual(result["total"], 3599)

    def test_rejects_forged_or_foreign_lines(self):
        for rows in ([dict(id="A", qty=1, price=1)], [dict(id="foreign", qty=1)],
                     [dict(id=[], qty=1)], [dict(id="A", qty=True)],
                     [dict(id="A", qty=1)] * 2, [], [dict(id="A", qty=1)] * 501):
            with self.subTest(rows=rows[:2]), self.assertRaises(ValueError):
                quote_cart(self.data, dict(self.request, lines=rows))

    def test_rejects_extra_fields_and_invalid_overrides(self):
        for request in (dict(self.request, total=1), dict(self.request, overrides=None),
                        dict(self.request, overrides={"foreign": 0}), dict(self.request, value=99999)):
            with self.subTest(request=request), self.assertRaises(ValueError):
                quote_cart(self.data, request)

    def test_archived_cart_item_rejected_without_mutation(self):
        self.data["items"][1]["archived"] = True
        original = copy.deepcopy((self.data, self.request))
        with self.assertRaisesRegex(ValueError, "archived cart item"):
            quote_cart(self.data, self.request)
        self.assertEqual((self.data, self.request), original)

    def test_relisted_cart_item_can_be_quoted_again(self):
        self.data["items"][1]["archived"] = True
        with self.assertRaises(ValueError):
            quote_cart(self.data, self.request)
        self.data["items"][1]["archived"] = False
        self.assertEqual(quote_cart(self.data, self.request)["total"], 2199)
