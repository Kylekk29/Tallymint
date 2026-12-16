"""Regression cases for the managed ledger, using disposable shop data."""
import os
import re
import unittest
import uuid
from copy import deepcopy
from unittest.mock import patch

import managed_validation as ledger
import test_app


def shop(state="hold"):
    item=dict(id="A",sku="A-1",name="Bag",color="White",size="M",price=12000,cost=4000)
    order=dict(id="O",number="TM-00001",at=1000,until=2000000000000,customer="@abc",ship="自取",
               method="現金",tracking="",address=None,fee=200,total=24200,
               state=state,lines=[dict(item,qty=2)])
    income=dict(id="M",order="O",date="2026-01-01",amount=24200,note="訂單收款",method="現金")
    data=dict(v=1,id="C"*16,name="Studio",serial=1,items=[dict(item,low=1,stock=3)],
              orders=[order],money=[],moves=[],methods=[],pre=[])
    if state in ("paid","sent","refunded"):data["money"].append(income)
    if state in ("sent","refunded"):
        data["items"][0]["stock"]=1
        data["moves"].append(dict(itemId="A",at=1500,sku="A-1",delta=-2,after=1,reason="交付 TM-00001"))
    if state=="refunded":
        data["money"].insert(0,dict(income,id="R",amount=-24200,note="全額退款"))
    return data


class LedgerTests(unittest.TestCase):
    def check(self,old,new,ok=False,now=1800000000000):
        self.assertTrue(ledger.validate(new,"test-shop"))
        self.assertEqual(ledger.valid_transition(old,new,now),ok)

    def test_history_and_corrections(self):
        paid=shop("paid")
        for field,value in (("number","NEW"),("fee",500),("at",20),("customer","another")):
            changed=deepcopy(paid)
            changed["orders"][0][field]=value
            if field=="fee":changed["orders"][0]["total"]+=300
            self.check(paid,changed)
        self.check(paid,dict(paid,orders=[],money=[]))
        self.check(paid,dict(paid,money=[]))
        legacy=shop("paid")
        legacy["money"][0]["amount"]=100
        self.check(legacy,paid)
        correction=dict(id="C",amount=24100,method="現金",date="2026-01-02",note="更正差額")
        self.check(legacy,dict(legacy,money=[correction,*legacy["money"]]),True)

    def test_payment_refund_and_state_transitions(self):
        hold,paid,sent,refund=map(shop,("hold","paid","sent","refunded"))
        self.check(hold,paid,True)
        self.check(hold,paid,now=2000000000000)
        self.check(hold,shop("expired"))
        self.check(hold,shop("expired"),True,2000000000000)
        self.check(hold,dict(paid,money=[]))
        self.check(hold,sent)
        self.check(paid,hold)
        self.check(paid,dict(paid,money=[*paid["money"],dict(paid["money"][0],id="duplicate")]))
        self.check(sent,refund,True)
        self.check(sent,dict(refund,money=sent["money"]))
        self.check(refund,sent)
        refund["money"][0]["amount"]=-100
        self.check(sent,refund)

    def test_full_refund_requires_reconciled_linked_cash(self):
        for received in (0,100,24400):
            with self.subTest(received=received):
                paid=shop("paid")
                income=paid["money"][0]
                paid["money"]=[dict(income,id="manual",order=None)]
                if received:
                    paid["money"].append(dict(income,amount=received))
                self.check(paid,paid,True)
                refund=deepcopy(paid)
                refund["orders"][0]["state"]="refunded"
                refund["money"].insert(0,dict(income,id="refund",amount=-24200))
                self.check(paid,refund)

        paid=shop("paid")
        income=paid["money"][0]
        paid["money"].append(dict(income,id="earlier-refund",amount=-100))
        refund=deepcopy(paid)
        refund["orders"][0]["state"]="refunded"
        refund["money"].insert(0,dict(income,id="refund",amount=-24200))
        self.check(paid,refund)

    def test_full_payment_rejects_ambiguous_legacy_cash_history(self):
        for state in ("hold","unpaid"):
            for amounts in ((100,), (24200,), (100,-100)):
                with self.subTest(state=state,amounts=amounts):
                    old=shop(state)
                    receipt=shop("paid")["money"][0]
                    old["money"]=[dict(receipt,id="old-"+str(i),amount=amount)
                                  for i,amount in enumerate(amounts)]
                    # Existing discrepancies must not block unrelated edits.
                    self.check(old,old,True)
                    unrelated=deepcopy(old)
                    unrelated["name"]="Renamed Studio"
                    self.check(old,unrelated,True)
                    paid=deepcopy(old)
                    paid["orders"][0]["state"]="paid"
                    paid["money"].append(receipt)
                    self.check(old,paid)
        # An independent cashbook entry must not prevent normal payment.
        old=shop("unpaid")
        receipt=shop("paid")["money"][0]
        old["money"]=[dict(receipt,id="manual",order=None,amount=100)]
        paid=deepcopy(old)
        paid["orders"][0]["state"]="paid"
        paid["money"].append(receipt)
        self.check(old,paid,True)

    def test_full_refund_rejects_prior_refund_even_when_net_matches(self):
        old=shop("paid")
        receipt=old["money"][0]
        receipt["amount"]=24400
        old["money"].append(dict(receipt,id="earlier-refund",amount=-200))
        self.check(old,old,True)
        refund=deepcopy(old)
        refund["orders"][0]["state"]="refunded"
        refund["money"].append(dict(receipt,id="new-refund",amount=-24200))
        self.check(old,refund)

    def test_dispatch_requires_reconciled_linked_cash(self):
        for received in (0,100,24400):
            with self.subTest(received=received):
                paid=shop("paid")
                income=paid["money"][0]
                paid["money"]=[dict(income,id="manual",order=None)]
                if received:
                    paid["money"].append(dict(income,amount=received))
                self.check(paid,paid,True)
                sent=shop("sent")
                sent["money"]=deepcopy(paid["money"])
                self.check(paid,sent)
        paid=shop("paid")
        sent=shop("sent")
        self.check(paid,sent,True)
        paid["money"][0]["amount"]=24400
        paid["money"].append(dict(paid["money"][0],id="prior-refund",amount=-200))
        sent["money"]=deepcopy(paid["money"])
        self.check(paid,sent)

    def test_legacy_refund_can_record_cash_without_unverified_restock(self):
        sent=shop("sent")
        sent["moves"]=[]
        refund=deepcopy(sent)
        refund["orders"][0]["state"]="refunded"
        refund["money"].insert(0,dict(refund["money"][0],id="refund",amount=-24200))
        self.check(sent,refund,True)
        refund["items"][0]["stock"]=3
        refund["moves"].insert(0,dict(itemId="A",at=1800,sku="A-1",delta=2,after=3,reason="退貨 O"))
        self.check(sent,refund)

    def test_direct_sale_and_reservation_conversion(self):
        hold=shop()
        base=deepcopy(hold);base["orders"]=[];base["serial"]=0
        unpaid=deepcopy(hold)
        unpaid["orders"][0].update(kind="direct",state="unpaid",until=0)
        self.check(base,unpaid,True)
        paid=deepcopy(shop("paid"));paid["orders"][0].update(kind="direct",until=0)
        self.check(base,paid,True);self.check(unpaid,paid,True)
        self.check(base,dict(paid,money=[]))
        sent=deepcopy(shop("sent"));sent["orders"][0].update(kind="direct",until=0)
        self.check(base,sent,True);self.check(base,dict(sent,moves=[]))
        self.check(base,dict(sent,money=[]))
        self.check(base,dict(sent,items=base["items"]))
        self.check(paid,sent,True)
        converted=deepcopy(hold);converted["orders"][0]["state"]="unpaid"
        self.check(hold,converted,True)
        self.check(hold,converted,now=2100000000000)
        cancelled=deepcopy(unpaid);cancelled["orders"][0]["state"]="cancelled"
        self.check(unpaid,cancelled,True);self.check(cancelled,unpaid)
        self.check(base,converted)
        refund=deepcopy(shop("refunded"));refund["orders"][0].update(kind="direct",until=0)
        self.check(sent,refund,True)

    def test_delisted_stock_blocks_new_orders_but_preserves_existing(self):
        old = shop("hold")
        archived = deepcopy(old)
        archived["items"][0]["archived"] = True
        self.check(old, archived, True)
        paid = deepcopy(archived)
        paid["orders"][0]["state"] = "paid"
        paid["money"] = shop("paid")["money"]
        self.check(archived, paid, True)
        empty = deepcopy(archived)
        empty["orders"] = []
        empty["serial"] = 0
        self.check(empty, archived)
        malformed = deepcopy(archived)
        malformed["items"][0]["archived"] = "yes"
        self.assertFalse(ledger.validate(malformed, "test-shop"))

    def test_stock_balances_and_optional_return(self):
        paid,sent,refund=map(shop,("paid","sent","refunded"))
        self.check(paid,sent,True)
        self.check(paid,dict(sent,moves=[]))
        self.check(sent,dict(sent,moves=[]))
        self.check(sent,dict(sent,items=paid["items"]))
        self.check(paid,dict(sent,items=paid["items"]))
        self.check(paid,dict(sent,moves=[dict(sent["moves"][0],reason="盤點調整")]))
        self.check(paid,dict(sent,moves=[dict(sent["moves"][0],reason="盤點調整：盤點發現少兩件")]))
        self.assertFalse(ledger.valid_transition(paid,dict(sent,moves=[dict(sent["moves"][0],reason="盤點調整：")]),1800000000000))
        self.assertFalse(ledger.valid_transition(paid,dict(sent,moves=[dict(sent["moves"][0],reason="擅自改庫存")]),1800000000000))
        self.assertFalse(ledger.valid_transition(paid,dict(sent,moves=[dict(sent["moves"][0],reason="盤點調整："+"長"*81)]),1800000000000))
        refund["moves"].insert(0,dict(itemId="A",at=1800,sku="A-1",delta=2,after=3,reason="退貨 O"))
        refund["items"][0]["stock"]=3
        self.check(sent,refund,True)
        refund["moves"][0].update(delta=1,after=2)
        refund["items"][0]["stock"]=2
        self.check(sent,refund)
        refund["moves"][0]["itemId"]=[]
        self.check(sent,refund)

    def test_independent_partial_return_and_history_cap(self):
        refunded=shop("refunded")
        one=deepcopy(refunded)
        one["items"][0]["stock"]=2
        one["moves"].insert(0,dict(itemId="A",at=1800,sku="A-1",delta=1,after=2,reason="退貨 O"))
        self.check(refunded,one,True)
        two=deepcopy(one)
        two["items"][0]["stock"]=3
        two["moves"].insert(0,dict(itemId="A",at=1900,sku="A-1",delta=1,after=3,reason="退貨 O"))
        self.check(one,two,True)
        duplicate=deepcopy(two)
        duplicate["items"][0]["stock"]=4
        duplicate["moves"].insert(0,dict(itemId="A",at=2000,sku="A-1",delta=1,after=4,reason="退貨 O"))
        self.check(two,duplicate)
        self.check(refunded,dict(one,money=[dict(one["money"][0],id="duplicate"),*one["money"]]))
        wrong=deepcopy(one);wrong["moves"][0]["reason"]="退貨 OTHER"
        self.check(refunded,wrong)
        unshipped=deepcopy(refunded);unshipped["moves"]=[];unshipped["items"][0]["stock"]=3
        bad=deepcopy(unshipped);bad["items"][0]["stock"]=4
        bad["moves"].insert(0,dict(itemId="A",at=1800,sku="A-1",delta=1,after=4,reason="退貨 O"))
        self.check(unshipped,bad)
        # Existing full refund-and-return history cannot be restocked again.
        self.check(two,duplicate)

    def test_privacy_erasure_and_revocation(self):
        sent=shop("sent")
        sent["orders"][0]["portal"]=dict(token="a"*64,expires=1800000001000)
        row,=ledger.public_orders(sent,1800000000000)
        self.assertNotIn("customer",row)
        self.assertNotIn("cost",row["lines"][0])
        erased=deepcopy(sent)
        erased["orders"][0]["customer"]="已刪除"
        self.check(sent,erased)
        del erased["orders"][0]["portal"]
        self.check(sent,erased,True)
        self.check(erased,sent)
        self.assertEqual(ledger.public_orders(erased,1800000000000),[])


class LedgerApiTests(unittest.TestCase):
    setUp=test_app.ApiTests.setUp
    tearDown=test_app.ApiTests.tearDown
    call=test_app.ApiTests.call

    def test_rejected_changes_leave_revision_and_receipt_untouched(self):
        app=test_app.app
        doc=dict(format="Tallymint-2",user="test-shop",data=dict(shop(),orders=[],items=[],serial=0))
        with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
            result=self.call("/api/register","POST",dict(user=doc["user"],password="TestingExample1!",email="test@example.com",file=doc))
            self.assertTrue(result["status"].startswith("201"),result["status"])
            cookie=result["headers"]["Set-Cookie"].split(";",1)[0]
            token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
            self.call("/api/auth/verify/confirm","POST",dict(token=token))
            opened=shop()
            at=app.now()*1000
            opened["orders"][0].update(at=at,until=at+3600000)
            opened["orders"][0]["portal"]=dict(token="e"*64,expires=(app.now()+3600)*1000)
            opening=dict(file=dict(doc,data=opened),revision=1,operation_id=str(uuid.uuid4()),public_orders=[])
            self.assertEqual(self.call("/api/shop","PUT",opening,cookie)["json"]["revision"],2)
            def track():
                return self.call("/api/public/order","POST",dict(token="e"*64))
            self.assertEqual(track()["json"]["total"],24200)
            op=str(uuid.uuid4())
            def put(data):
                return self.call("/api/shop","PUT",dict(file=dict(doc,data=data),revision=2,operation_id=op),cookie)
            paid=shop("paid")
            paid["orders"][0].update(at=at,until=at+3600000)
            self.assertTrue(put(dict(paid,money=[]))["status"].startswith("400"))
            self.assertEqual(self.call("/api/shop",cookie=cookie)["json"]["revision"],2)
            self.assertEqual(track()["json"]["state"],"hold")
            self.assertEqual(put(paid)["json"]["revision"],3)
            self.assertTrue(put(paid)["json"]["duplicate"])
            self.assertTrue(track()["status"].startswith("404"))
