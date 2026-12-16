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

    def test_owner_reversal_restores_due_and_never_counts_as_refund(self):
        paid=dict(event(1000),id="M")
        reversal=dict(event(-1000,""),id="R",paymentEvent="reversal",reverses="M",actor="owner",reason="Duplicate")
        self.assertTrue(valid_change(order("paid"),order("unpaid"),[paid],[reversal],True))
        self.assertEqual(summary(order("unpaid"),[paid,reversal]),dict(received=0,refunded=0,net=0,due=1000))
        self.assertFalse(valid_change(order("sent"),order("unpaid"),[paid],[reversal],True))
        for bad in [dict(reverses="missing"),dict(amount=-900),dict(reason=""),dict(method="Cash")]:
            self.assertFalse(valid_history(order("unpaid"),[paid,dict(reversal,**bad)]))
        self.assertFalse(valid_history(order("unpaid"),[paid,reversal,dict(reversal,id="other")]))

    def test_locked_owner_reversal_requires_authenticated_actor(self):
        import managed_validation as ledger
        from test_ledger import shop
        from copy import deepcopy
        prior=shop("paid")
        prior["orders"][0].update(paymentVersion=1,kind="direct",until=0)
        prior["money"][0].update(paymentEvent="payment",at=1000,reference="A")
        data=deepcopy(prior)
        data["orders"][0]["state"]="unpaid"
        data["money"].append(dict(data["money"][0],id="R",paymentEvent="reversal",amount=-24200,
            reverses="M",actor="owner",reason="wrong amount",at=2000,reference="",date="1970-01-01"))
        self.assertTrue(ledger.validate(data,"user"))
        for actor,owner,allowed in [("owner",True,True),("editor",False,False),("different",True,False)]:
            self.assertEqual(ledger.valid_transition(prior,data,2000,actor=actor,owner=owner),allowed)
