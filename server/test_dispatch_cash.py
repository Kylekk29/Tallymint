"""Legacy paid-order dispatch must agree with the linked cashbook."""
import unittest
from copy import deepcopy
try:
    from .managed_validation import _cash_changes
except ImportError:
    from managed_validation import _cash_changes

NOW = 1800000000000


def fixture(amounts, state="paid", order_id="O"):
    order = dict(id=order_id, state=state, total=100, method="現金")
    rows = [dict(id=f"{order_id}-{i}", order=order_id, amount=amount, method="現金", date="2026-01-01")
            for i, amount in enumerate(amounts)]
    return dict(orders=[order], money=rows, methods=[], moves=[])


class DispatchCashTests(unittest.TestCase):
    def allowed(self, before, after):
        return _cash_changes(before, after, {o['id']:o for o in before['orders']},
                             {o['id']:o for o in after['orders']}, NOW)

    def dispatch(self, before):
        after = deepcopy(before)
        for order in after['orders']:
            order['state'] = 'sent'
        return after

    def test_exact_receipt(self):
        before = fixture([100])
        self.assertTrue(self.allowed(before, self.dispatch(before)))

    def test_missing_receipt(self):
        before = fixture([])
        self.assertFalse(self.allowed(before, self.dispatch(before)))

    def test_underpayment(self):
        before = fixture([99])
        self.assertFalse(self.allowed(before, self.dispatch(before)))

    def test_overpayment(self):
        before = fixture([101])
        self.assertFalse(self.allowed(before, self.dispatch(before)))

    def test_prior_refund_even_if_net_matches(self):
        before = fixture([120,-20])
        self.assertFalse(self.allowed(before, self.dispatch(before)))

    def test_unlinked_cash_cannot_fund_delivery(self):
        before = fixture([100])
        before['money'][0]['order'] = None
        self.assertFalse(self.allowed(before, self.dispatch(before)))

    def test_historical_discrepancy_does_not_block_unrelated_edit(self):
        before = fixture([])
        after = deepcopy(before)
        after['name'] = 'Renamed'
        self.assertTrue(self.allowed(before, after))

    def test_multiple_existing_positive_receipts_reconcile(self):
        before = fixture([30,70])
        self.assertTrue(self.allowed(before, self.dispatch(before)))

    def test_batch_one_bad_order_blocks_all(self):
        before = fixture([100])
        other = fixture([50], order_id='P')
        before['orders'] += other['orders']
        before['money'] += other['money']
        self.assertFalse(self.allowed(before, self.dispatch(before)))
        before['money'][1]['amount'] = 100
        self.assertTrue(self.allowed(before, self.dispatch(before)))

    def test_new_collected_sale_uses_new_receipt(self):
        after = fixture([100], state='sent')
        before = dict(orders=[],money=[],methods=[],moves=[])
        self.assertTrue(self.allowed(before, after))
        self.assertFalse(self.allowed(before, dict(after, money=[])))

    def test_dispatch_cannot_add_new_receipt(self):
        before = fixture([])
        after = fixture([100], state='sent')
        self.assertFalse(self.allowed(before, after))
