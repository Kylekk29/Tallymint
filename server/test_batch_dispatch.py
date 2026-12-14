"""Validate atomic batch delivery with repeated SKUs and immutable cash."""
import unittest
from copy import deepcopy
from managed_validation import _stock_changes


def fixture():
    item=dict(id="I",sku="SKU",name="Bag",stock=5)
    orders=[dict(id=k,number="TM-"+k,state="paid",tracking="",lines=[dict(id="I",sku="SKU",qty=q)]) for k,q in (("A",2),("B",1))]
    before=dict(items=[item],orders=orders,moves=[],money=[dict(id="M")],serial=2)
    after=deepcopy(before)
    after["orders"][0].update(state="sent",tracking="TRACK")
    after["orders"][1].update(state="sent")
    after["items"][0]["stock"]=2
    after["moves"]=[dict(itemId="I",sku="SKU",delta=-1,reason="交付 TM-B",after=2),dict(itemId="I",sku="SKU",delta=-2,reason="交付 TM-A",after=3)]
    return before,after


class BatchDispatchTests(unittest.TestCase):
    def allowed(self,before,after):
        return _stock_changes(before,after,{o["id"]:o for o in before["orders"]},
                              {o["id"]:o for o in after["orders"]},{i["id"]:i for i in after["items"]})

    def test_shared_sku_stock_chain(self):
        before,after=fixture()
        self.assertTrue(self.allowed(before,after))
        for index,key,value in ((0,"after",3),(1,"delta",-1),(1,"reason","交付 TM-B"),(0,"sku","OTHER")):
            row=deepcopy(after);row["moves"][index][key]=value
            self.assertFalse(self.allowed(before,row))
        row=deepcopy(after);row["moves"].reverse()
        self.assertFalse(self.allowed(before,row))

    def test_reject_mixed_mutations(self):
        before,after=fixture()
        for key,value in (("money",[]),("serial",3)):
            row=deepcopy(after);row[key]=value
            self.assertFalse(self.allowed(before,row))
        row=deepcopy(after);row["items"][0]["name"]="Changed"
        self.assertFalse(self.allowed(before,row))
        row=deepcopy(after);row["orders"][0]["lines"][0]["qty"]=1
        self.assertFalse(self.allowed(before,row))
