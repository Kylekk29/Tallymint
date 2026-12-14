import unittest
from payment_ledger import valid_change, valid_history, summary


def order(state, version=True):
    return dict(id="O", total=1000, state=state, **({"paymentVersion": 1} if version else {}))


def event(amount, ref="A", method="FPS"):
    return dict(order="O", amount=amount, paymentEvent="payment" if amount > 0 else "refund",
                reference=ref, method=method, at=1000)


class PaymentLedgerTests(unittest.TestCase):
    def test_deposit_balance_and_dispatch(self):
        first, second = event(400), event(600, "B", "現金")
        self.assertTrue(valid_change(order("unpaid", False), order("unpaid"), [], [first], True))
        self.assertEqual(summary(order("unpaid"), [first]), dict(received=400, refunded=0, net=400, due=600))
        self.assertTrue(valid_change(order("unpaid"), order("paid"), [first], [second], False))
        self.assertTrue(valid_change(order("paid"), order("sent"), [first, second], [], False))

    def test_refunds_and_cancellation(self):
        a, b, c = event(400), event(600, "B"), event(-100, "C")
        self.assertTrue(valid_change(order("sent"), order("sent"), [a, b], [c], False))
        self.assertTrue(valid_change(order("sent"), order("refunded"), [a, b, c], [event(-900, "D")], False))
        self.assertTrue(valid_change(order("unpaid"), order("cancelled"), [a], [event(-400)], False))
        self.assertFalse(valid_change(order("paid"), order("paid"), [a, b], [c], False))
        self.assertFalse(valid_change(order("sent"), order("refunded"), [a, b, c], [event(-901)], False))

    def test_gate_legacy_and_duplicate(self):
        a = event(400)
        self.assertFalse(valid_change(order("unpaid", False), order("unpaid"), [], [a], False))
        self.assertFalse(valid_change(order("unpaid", False), order("unpaid"), [a], [event(200)], True))
        self.assertFalse(valid_change(order("unpaid"), order("paid"), [a], [event(600)], True))
        self.assertFalse(valid_change(order("unpaid"), order("paid"), [a], [event(601, "B")], True))
        self.assertFalse(valid_history(order("unpaid"), [dict(a, amount=True)]))
        self.assertFalse(valid_change(order("unpaid"), order("cancelled"), [a], [], True))
        self.assertFalse(valid_change(order("unpaid"), order("paid"), [a], [event(200, "B"), event(400, "C")], True))
