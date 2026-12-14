"""Order correction guards: no historical financial or stock mutation."""
import unittest
from copy import deepcopy
from managed_validation import _order_change, valid_address_changes

NOW=2000000


def fixture():
    return dict(id="O",number="TM-1",state="paid",kind="direct",at=1000,until=0,
                customer="Guest",ship="順豐送貨",address=dict(name="Guest",tel="91234567",where="Old"),
                fee=0,total=1000,lines=[],tracking="",method="現金")


def changed(old):
    row=deepcopy(old)
    row["address"]["where"]="New"
    row["addressChanges"]=[dict(at=NOW,reason="客人要求更改",fields=["where"])]
    return row


class AddressCorrectionTests(unittest.TestCase):
    def allowed(self,old,new):
        return _order_change(old,new,{}, {},NOW)

    def test_correct_pending_address_only(self):
        old=fixture()
        self.assertTrue(self.allowed(old,changed(old)))
        no_log=changed(old)
        del no_log["addressChanges"]
        self.assertFalse(self.allowed(old,no_log))
        for key,value in (("total",1001),("customer","Other"),("state","sent"),("ship","自取")):
            row=changed(old)
            row[key]=value
            self.assertFalse(self.allowed(old,row))

    def test_terminal_and_expired_orders(self):
        for state in ("sent","refunded","cancelled","expired","hold"):
            old=fixture()
            old["state"]=state
            self.assertFalse(self.allowed(old,changed(old)))
        old=fixture()
        old["ship"]="自取"
        self.assertFalse(self.allowed(old,changed(old)))

    def test_append_only_and_no_private_audit_values(self):
        old=changed(fixture())
        row=deepcopy(old)
        row["address"]["tel"]="92345678"
        row["addressChanges"].append(dict(at=NOW,reason="修正輸入錯誤",fields=["tel"]))
        self.assertTrue(self.allowed(old,row))
        forged=deepcopy(row)
        forged["addressChanges"][0]["reason"]="修正輸入錯誤"
        self.assertFalse(self.allowed(old,forged))
        forged=deepcopy(row)
        forged["addressChanges"][1]["old"]="private"
        self.assertFalse(valid_address_changes(forged["addressChanges"]))
        forged=deepcopy(row)
        forged["addressChanges"][1]["fields"]=["where"]
        self.assertFalse(self.allowed(old,forged))
        self.assertFalse(self.allowed(old,fixture()))

    def test_erase_still_works_and_preserves_nonprivate_log(self):
        old=changed(fixture())
        old["state"]="sent"
        row=deepcopy(old)
        row.update(customer="已刪除",address=None,tracking="")
        self.assertTrue(self.allowed(old,row))
