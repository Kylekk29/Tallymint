"""Unpaid amendments preserve the original commercial snapshots."""
import unittest
from copy import deepcopy
from managed_validation import _order_change, valid_item_changes, line_snapshot

NOW=2000000
ITEMS={key:dict(id=key,sku=key,name="Bag "+key,color="",size="",specs=[],price=1000,cost=200,stock=3) for key in ("A","B")}


def fixture():
    return dict(id="O",number="TM-1",state="unpaid",kind="direct",at=1000,until=0,
                customer="Guest",ship="自取",address=None,fee=0,total=2000,
                lines=[line_snapshot(dict(ITEMS["A"],qty=2))],tracking="",method="現金")


def changed(old):
    row=deepcopy(old)
    row["lines"]=[dict(old["lines"][0],qty=1),line_snapshot(dict(ITEMS["B"],qty=2))]
    row.update(fee=500,total=3500,itemChanges=[dict(at=NOW,reason="客人要求更改",
               lines=[line_snapshot(l) for l in old["lines"]],fee=old["fee"],total=old["total"])])
    return row


class OrderAmendmentTests(unittest.TestCase):
    def test_partial_cancel_only_reduces_quantities(self):
        old=fixture()
        new=changed(old)
        new["itemChanges"][0]["reason"]="部分取消"
        self.assertFalse(self.allowed(old,new))
        new.update(lines=new["lines"][:1],fee=0,total=1000)
        self.assertTrue(self.allowed(old,new))
        self.assertFalse(self.allowed(old,new,has_cash=True))
        self.assertFalse(self.allowed(old,dict(new,fee=100,total=1100)))

    def allowed(self,old,new,items=None,has_cash=False):
        return _order_change(old,new,items if items is not None else ITEMS,{},NOW,
                             prior_items=ITEMS,has_cash=has_cash)

    def test_valid_changes_preserve_original_price(self):
        old=fixture()
        current=deepcopy(ITEMS)
        current["A"]["price"]=2000
        self.assertTrue(self.allowed(old,changed(old),current))
        for key,value in (("total",3501),("customer","Other"),("state","paid"),("fee",501)):
            row=changed(old);row[key]=value
            self.assertFalse(self.allowed(old,row))
        forged=changed(old);forged["lines"][0]["price"]=500;forged["total"]=3000
        self.assertFalse(self.allowed(old,forged))
        forged=changed(old);forged["lines"][1]["price"]=500;forged["total"]=2500
        self.assertFalse(self.allowed(old,forged))

    def test_disallow_payment_preorder_discount_and_expired(self):
        old=fixture()
        self.assertFalse(self.allowed(old,changed(old),has_cash=True))
        for key,value in (("state","paid"),("state","sent"),("kind","preorder"),("pricing",{}),("paymentVersion",1),("state","hold")):
            old=fixture();old[key]=value
            self.assertFalse(self.allowed(old,changed(old)))

    def test_history_and_archived_items(self):
        old=fixture();row=changed(old)
        self.assertTrue(valid_item_changes(row["itemChanges"]))
        row["itemChanges"][0]["lines"][0]["qty"]=1
        self.assertFalse(self.allowed(old,row))
        row=changed(old);del row["itemChanges"]
        self.assertFalse(self.allowed(old,row))
        current=deepcopy(ITEMS);current["B"]["archived"]=True
        self.assertFalse(self.allowed(old,changed(old),current))
        current=deepcopy(ITEMS);current["A"]["archived"]=True
        self.assertTrue(self.allowed(old,changed(old),current))
