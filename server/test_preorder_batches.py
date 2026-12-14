import unittest
from copy import deepcopy
from preorder_batches import records, quantities, arrivals, valid_change


def batch(**fields):
    return dict(dict(id="B", name="Batch", itemId="I", opensAt=10, closesAt=100,
                     expectedAt=200, capacity=5, received=0, completed=False), **fields)


def order(**fields):
    return dict(dict(id="O", kind="preorder", state="unpaid", preorderBatchId="B",
                     preorderAllocated=0, lines=[dict(id="I", qty=2, price=100, cost=50)]), **fields)


class PreorderBatchTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(items=[dict(id="I", price=100, cost=50)], orders=[], preorderBatches=[batch()])

    def test_reservation_and_arrival(self):
        next_data = deepcopy(self.data)
        next_data["orders"] = [order()]
        self.assertTrue(valid_change(self.data, next_data, 50, True))
        self.assertFalse(valid_change(self.data, next_data, 100, True))
        self.assertFalse(valid_change(self.data, next_data, 50, False))
        arrived = deepcopy(next_data)
        arrived["preorderBatches"][0]["received"] = 1
        self.assertEqual(arrivals(next_data, arrived), {"I": (1, "預訂到貨 B")})
        batches = records(arrived, {"I": {}})
        self.assertEqual(quantities(arrived, batches)[2]["I"], 1)
        arrived["orders"][0]["preorderAllocated"] = 1
        self.assertEqual(quantities(arrived, batches)[2]["I"], 0)
        arrived["orders"][0]["preorderAllocated"] = 2
        self.assertIsNone(quantities(arrived, batches))

    def test_delivery_and_completion(self):
        data = deepcopy(self.data)
        data["orders"] = [order(state="paid", preorderAllocated=1)]
        data["preorderBatches"][0]["received"] = 1
        delivered = deepcopy(data)
        delivered["orders"][0]["state"] = "sent"
        self.assertFalse(valid_change(data, delivered, 150, True))
        self.assertIsNone(quantities(delivered, records(delivered, {"I": {}})))
        complete = deepcopy(data)
        complete["preorderBatches"][0]["completed"] = True
        self.assertIsNone(quantities(complete, records(complete, {"I": {}})))
