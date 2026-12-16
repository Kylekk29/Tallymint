"""New orders must respect the locked catalogue, even without pricing v1."""
import unittest
from copy import deepcopy
try:
    from .managed_validation import _order_change
except ImportError:
    from managed_validation import _order_change

NOW = 1800000000000


class LockedCatalogueTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(id="A", sku="SKU-A", name="Bag", color="White", size="M",
                         price=12000, cost=4000, stock=5)
        self.prior = {"A": deepcopy(self.item)}

    def allowed(self, kind="direct", **changes):
        item = dict(self.item, **changes)
        order = dict(kind=kind, state="unpaid" if kind == "direct" else "hold",
                     at=NOW, until=0 if kind == "direct" else NOW+3600000,
                     ship="自取", tracking="", lines=[dict(item, qty=1)])
        return _order_change(None, order, {"A": item}, {}, NOW, prior_items=self.prior)

    def test_unchanged_direct(self):
        self.assertTrue(self.allowed())

    def test_unchanged_hold(self):
        self.assertTrue(self.allowed("reservation"))

    def test_reprice_and_direct_order_same_revision(self):
        self.assertFalse(self.allowed(price=1))

    def test_reprice_and_hold_same_revision(self):
        self.assertFalse(self.allowed("reservation", price=1))

    def test_cost_rewrite(self):
        self.assertFalse(self.allowed(cost=0))

    def test_sku_rewrite(self):
        self.assertFalse(self.allowed(sku="NEW"))

    def test_variant_rewrite(self):
        self.assertFalse(self.allowed(color="Black"))

    def test_restore_and_order_same_revision(self):
        self.prior["A"]["archived"] = True
        self.assertFalse(self.allowed(archived=False))

    def test_restore_and_hold_same_revision(self):
        self.prior["A"]["archived"] = True
        self.assertFalse(self.allowed("reservation", archived=False))

    def test_current_archived_still_rejected(self):
        self.assertFalse(self.allowed(archived=True))

    def test_separately_committed_price(self):
        self.prior["A"]["price"] = 13000
        self.assertTrue(self.allowed(price=13000))

    def test_stock_change_does_not_change_catalogue_snapshot(self):
        self.assertTrue(self.allowed(stock=4))

    def test_opening_import_compatibility(self):
        self.prior = {}
        self.assertTrue(self.allowed())


if __name__ == "__main__":
    unittest.main()
