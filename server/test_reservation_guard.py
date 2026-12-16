"""P0 regression checks for newly submitted reservation deadlines."""
import copy
import unittest
try:
    from . import managed_validation as mv
except ImportError:
    import managed_validation as mv

NOW = 1_800_000_000_000
HOUR = 3_600_000
ITEM = dict(id="A", sku="A-1", name="Bag", color="Black", size="M", price=100, cost=0, stock=2)


def hold(at=NOW, until=NOW+HOUR):
    line = {k: v for k, v in ITEM.items() if k != "stock"}
    line["qty"] = 1
    return dict(id="O", number="TM-00001", kind="reservation", state="hold", at=at, until=until,
                customer="Test", ship="自取", address=None, fee=0, total=100, tracking="", method="現金", lines=[line])


class ReservationGuardTest(unittest.TestCase):
    def test_internal_history_requires_actor_and_preserves_order(self):
        old = hold()
        event = dict(at=NOW,actor="owner",note="Private",tags=["Follow up"])
        new = dict(old,internalHistory=[event])
        def allowed(o, before=old):
            return mv._order_change(before,o,{"A":ITEM},{},NOW,actor="owner")
        self.assertTrue(allowed(new))
        self.assertFalse(allowed(dict(new,total=101)))
        self.assertFalse(allowed(old,new))
        for bad in [dict(actor="staff"),dict(note="a"*301),dict(tags=["A","a"]),dict(at=NOW+300001)]:
            self.assertFalse(allowed(dict(old,internalHistory=[dict(event,**bad)])))

    def test_extension_is_append_only_and_cannot_revive_a_hold(self):
        old = hold()
        event = dict(at=NOW, before=old["until"], until=NOW+720*HOUR, reason="客人要求")
        new = dict(old, until=event["until"], holdExtensions=[event])
        self.assertTrue(self.accept(new, old))
        self.assertFalse(self.accept(new))
        self.assertFalse(self.accept(new, old, old["until"]))
        self.assertFalse(self.accept(new, dict(old, state="cancelled")))
        self.assertFalse(self.accept(dict(new, total=200), old))
        self.assertFalse(self.accept(dict(new, state="paid"), old))
        self.assertFalse(self.accept(old, new))
        for change in [dict(at=NOW-300001),dict(reason=""),dict(before=NOW),
                       dict(until=old["until"]),dict(until=new["until"]+1)]:
            modified = dict(event, **change)
            self.assertFalse(self.accept(dict(new, until=modified["until"], holdExtensions=[modified]), old))

    def accept(self, order, previous=None, now=NOW):
        return mv._order_change(previous, order, {"A": ITEM}, {}, now)

    def test_normal_unpaid_hold(self):
        self.assertTrue(self.accept(hold()))

    def test_maximum_duration(self):
        self.assertTrue(self.accept(hold(until=NOW+720*HOUR)))

    def test_over_maximum_by_one_ms(self):
        self.assertFalse(self.accept(hold(until=NOW+720*HOUR+1)))

    def test_future_dated_hold_rejected(self):
        self.assertFalse(self.accept(hold(at=NOW+HOUR, until=NOW+2*HOUR)))

    def test_clock_skew_boundary(self):
        self.assertTrue(self.accept(hold(at=NOW+300000, until=NOW+300000+HOUR)))
        self.assertFalse(self.accept(hold(at=NOW+300001, until=NOW+300001+HOUR)))

    def test_offline_short_hold_and_expired_submission(self):
        self.assertTrue(self.accept(hold(at=NOW-2*HOUR, until=NOW+HOUR)))
        self.assertTrue(self.accept(hold(until=NOW+60000)))
        self.assertFalse(self.accept(hold(at=NOW-HOUR, until=NOW)))

    def test_conversion_at_expiry_boundary(self):
        old = hold()
        converted = dict(old, state="unpaid")
        self.assertTrue(self.accept(converted, old, NOW+HOUR-1))
        self.assertFalse(self.accept(converted, old, NOW+HOUR))
        self.assertFalse(self.accept(dict(old, state="paid"), old, NOW+HOUR))

    def test_expiry_cannot_resurrect(self):
        old = hold()
        expired = dict(old, state="expired")
        self.assertFalse(self.accept(expired, old, NOW+HOUR-1))
        self.assertTrue(self.accept(expired, old, NOW+HOUR))
        self.assertFalse(self.accept(dict(old, state="hold"), expired, NOW+HOUR))

    def test_existing_long_hold_can_still_convert(self):
        old = hold(until=NOW+721*HOUR)
        self.assertTrue(self.accept(dict(old, state="unpaid"), old))
        self.assertTrue(self.accept(dict(old, state="cancelled"), old))

    def test_direct_order_unchanged(self):
        direct = dict(hold(), kind="direct", state="unpaid", until=0)
        self.assertTrue(self.accept(direct))
        self.assertTrue(self.accept(dict(direct, state="paid")))

    def test_new_hold_no_mutation(self):
        order = hold(until=NOW+721*HOUR)
        before = copy.deepcopy(order)
        self.accept(order)
        self.assertEqual(order, before)


if __name__ == "__main__":
    unittest.main()
