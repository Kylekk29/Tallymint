import unittest
from copy import deepcopy
from customer_records import records, valid_change


def customer(key, shop="SHOP"):
    return dict(id=key, shopId=shop, name="Same", instagram="same", phone="", email="", note="",
                createdAt=1000, updatedAt=1000, archived=False)


class CustomerRecordTests(unittest.TestCase):
    def test_distinct_and_tenant_bound(self):
        data = dict(id="SHOP", customers=[customer("A"), customer("B")], orders=[])
        self.assertEqual(len(records(data)), 2)
        data["customers"][1]["shopId"] = "OTHER"
        self.assertIsNone(records(data))

    def test_new_link_and_history(self):
        previous = dict(id="SHOP", customers=[customer("A"), customer("B")], orders=[])
        data = deepcopy(previous)
        data["orders"] = [dict(id="O", customer="Same", customerId="A", state="unpaid")]
        self.assertTrue(valid_change(previous, data, 2000, True))
        self.assertFalse(valid_change(previous, data, 2000, False))
        next_data = deepcopy(data)
        next_data["customers"][0]["name"] = "New"
        self.assertTrue(valid_change(data, next_data, 2000, True))
        next_data["orders"][0]["customerId"] = "B"
        self.assertFalse(valid_change(data, next_data, 2000, True))
        next_data = deepcopy(data)
        next_data["customers"].pop()
        self.assertFalse(valid_change(data, next_data, 2000, True))

    def test_archive_and_unconfirmed_history(self):
        previous = dict(id="SHOP", customers=[dict(customer("A"), archived=True)], orders=[])
        data = deepcopy(previous)
        data["orders"] = [dict(id="O", customer="Same", customerId="A", state="unpaid")]
        self.assertFalse(valid_change(previous, data, 2000, True))
        del data["orders"][0]["customerId"]
        self.assertTrue(valid_change(previous, data, 2000, True))

    def test_archive_restore_and_pending_orders(self):
        previous = dict(id="SHOP", customers=[customer("A")], orders=[dict(id="O", customer="Same", customerId="A", state="unpaid")])
        data = deepcopy(previous)
        data["customers"][0].update(archived=True, updatedAt=1500)
        self.assertFalse(valid_change(previous, data, 2000, True))
        previous["orders"][0]["state"] = "sent"
        data["orders"][0]["state"] = "sent"
        self.assertTrue(valid_change(previous, data, 2000, True))
        restored = deepcopy(data)
        restored["customers"][0].update(archived=False, updatedAt=2000)
        self.assertTrue(valid_change(data, restored, 3000, True))

    def test_shipping_profile_legacy_and_history(self):
        previous = dict(id="SHOP", customers=[customer("A")], orders=[])
        data = deepcopy(previous)
        data["customers"][0].update(shippingName="Recipient", shippingAddress="SF locker A", phone="91234567")
        self.assertTrue(valid_change(previous, data, 2000, True))
        self.assertFalse(valid_change(previous, data, 2000, False))
        next_data = deepcopy(data)
        next_data["customers"][0]["shippingAddress"] = "x" * 241
        self.assertIsNone(records(next_data))
        next_data = deepcopy(data)
        del next_data["customers"][0]["shippingAddress"]
        self.assertFalse(valid_change(data, next_data, 2000, True))
        next_data = deepcopy(data)
        next_data["customers"][0]["shippingAddress"] = ""
        self.assertTrue(valid_change(data, next_data, 2000, True))

    def test_explicit_historical_profile_creation(self):
        before = dict(id="SHOP", orders=[
            dict(id="O", customer="Old", state="sent"),
            dict(id="P", customer="Old", state="sent")])
        after = deepcopy(before)
        after["customers"] = [dict(customer("A"), name="New")]
        after["orders"][0]["customerId"] = "A"
        self.assertTrue(valid_change(before, after, 2000, True))
        self.assertFalse(valid_change(before, after, 2000, False))
        two = deepcopy(after)
        two["orders"][1]["customerId"] = "A"
        self.assertFalse(valid_change(before, two, 2000, True))
        self.assertFalse(valid_change(after, two, 2000, True))
        erased = deepcopy(before)
        erased["orders"][0]["customer"] = "已刪除"
        self.assertFalse(valid_change(erased, after, 2000, True))
