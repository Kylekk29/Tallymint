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
