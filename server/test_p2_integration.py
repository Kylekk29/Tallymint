"""Disposable SQLite WSGI: cross-feature order lifecycle and isolation."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import os, uuid, unittest
from unittest.mock import patch
import test_staff
app=test_staff.app

class P2IntegrationTests(unittest.TestCase):
    call=test_staff.StaffTests.call
    register=test_staff.StaffTests.register
    success=test_staff.StaffTests.success
    create=test_staff.StaffTests.create
    login=test_staff.StaffTests.login
    owner_password=test_staff.StaffTests.owner_password
    password=test_staff.StaffTests.password

    def setUp(self):
        test_staff.StaffTests.setUp(self)
        self.enterContext(patch.dict(os.environ,TALLY_CUSTOMERS="1",TALLY_PREORDERS="1",TALLY_ORDER_DISCOUNTS="1",TALLY_ORDER_PAYMENTS="1",TALLY_SALES_CHANNELS="1",TALLY_CUSTOM_ORDER_MESSAGES="1"))

    def test_preorder_crm_discount_deposit_arrival_dispatch_refund(self):
        cur=self.success(self.call("/api/shop",cookie=self.owner))
        f=cur["file"];d=f["data"];rev=cur["revision"];t=app.now()*1000
        today=(datetime.fromtimestamp(app.now(),timezone.utc)+timedelta(hours=8)).date().isoformat()
        def put(data,status="200",op=None):
            nonlocal rev
            result=self.call("/api/shop","PUT",dict(file=dict(f,data=data),revision=rev,operation_id=op or str(uuid.uuid4())),self.owner)
            self.assertEqual(result["status"].split()[0],status,result["json"])
            if status=="200":rev=result["json"]["revision"]
            return result
        item=dict(id="sku",sku="BAG",name="Bag",color="Black",size="M",price=1000,cost=400,stock=0,low=0,img="")
        d["items"]=[item];put(d)
        d["customers"]=[dict(id="customer",shopId=d["id"],name="Guest",instagram="",phone="",email="",note="",createdAt=t,updatedAt=t,archived=False)]
        d["preorderBatches"]=[dict(id="batch",name="Batch",itemId="sku",opensAt=t-1000,closesAt=t+3600000,expectedAt=t+86400000,capacity=5,received=0,completed=False)]
        put(d)
        lines=[{k:v for k,v in item.items() if k in ("id","sku","name","color","size","price","cost")} | {"qty":2}]
        pricing=app.order_pricing.pricing_snapshot(lines,0,"fixed",200,{},"Synthetic")
        o=dict(id="order",number="TM-00001",kind="preorder",preorderBatchId="batch",preorderAllocated=0,state="unpaid",at=t,until=0,customer="Guest",customerId="customer",ship="自取",address=None,fee=0,total=1800,tracking="",method="現金",lines=lines,pricing=pricing,portal=dict(token="a"*64,expires=t+86400000))
        d["orders"]=[o];d["serial"]=1;put(d)
        self.assertEqual(self.call("/api/public/order","POST",{"token":"a"*64})["json"]["preorder"]["allocated"],0)
        def cash(id,amount,kind,reference):
            return dict(id=id,order="order",amount=amount,note="Synthetic",method="現金",date=today,at=t,paymentEvent=kind,reference=reference)
        o["paymentVersion"]=1;d["money"]=[cash("deposit",600,"payment","A")];put(d)
        shared=self.call("/api/public/order","POST",{"token":"a"*64})["json"]
        self.assertEqual(shared["payment"]["due"],1200)
        self.assertNotIn("customerId",shared)
        bad=deepcopy(d);bad["money"].insert(0,cash("bad",600,"payment","A"));put(bad,"400")
        o["state"]="paid";d["money"].insert(0,cash("balance",1200,"payment","B"));put(d)
        bad=deepcopy(d);bad["orders"][0]["state"]="sent";put(bad,"400")
        d["preorderBatches"][0]["received"]=2;item["stock"]=2
        d["moves"].insert(0,dict(itemId="sku",sku="BAG",at=t,delta=2,after=2,reason="預訂到貨 batch"));put(d)
        o["preorderAllocated"]=2;put(d)
        self.success(self.create())
        staff=self.login()["headers"]["Set-Cookie"].split(";")[0]
        view=self.success(self.call("/api/shop",cookie=staff))["file"]["data"]
        self.assertEqual(view["items"][0]["reserved"],2)
        self.assertNotIn("customers",view)
        self.assertNotIn("preorderBatches",view)
        o["state"]="sent";item["stock"]=0
        d["moves"].insert(0,dict(itemId="sku",sku="BAG",at=t,delta=-2,after=0,reason="交付 TM-00001"));put(d)
        d["money"].insert(0,cash("partial", -200,"refund","C"));put(d)
        self.assertEqual(item["stock"],0)
        o["state"]="refunded";d["money"].insert(0,cash("refund",-1600,"refund","D"));put(d)
        item["stock"]=1;d["moves"].insert(0,dict(itemId="sku",sku="BAG",at=t,delta=1,after=1,reason="退貨 order"));put(d)
        final=self.success(self.call("/api/shop",cookie=self.owner))["file"]["data"]
        self.assertEqual(sum(m["amount"] for m in final["money"]),0)
        self.assertEqual(final["items"][0]["stock"],1)
        self.assertEqual(final["orders"][0]["pricing"],pricing)

        # Real encrypted archive and restore to a different disposable directory.
        import base64, sqlite3, sys, json
        from pathlib import Path
        from contextlib import closing
        import backup, restore
        source=Path(app.DB)
        dest=source.parent/"p2-restored"
        dest.mkdir()
        target=dest/"restored.sqlite3"
        with patch.object(backup,"DB",source),patch.object(backup,"DATA",source.parent),patch.dict(os.environ,{"TALLY_BACKUP_KEY":base64.b64encode(os.urandom(32)).decode(),"TALLY_BACKUP_S3_BUCKET":"","TALLY_S3_BUCKET":""}):
            backup.main()
            archive=next((source.parent/"backups").glob("*.enc"))
            with patch.dict(os.environ,{"TALLY_DB":str(target),"TALLY_DATA":str(dest)}),patch.object(sys,"argv",["restore.py",str(archive)]):
                restore.main()
        with closing(sqlite3.connect(target)) as restored,closing(sqlite3.connect(source)) as original:
            self.assertEqual(restored.execute("PRAGMA integrity_check").fetchone(),("ok",))
            for query in ("SELECT * FROM shops ORDER BY 1", "SELECT * FROM public_orders ORDER BY 1",
                          "SELECT * FROM operations ORDER BY 1", "SELECT * FROM partner_campaigns ORDER BY 1",
                          "SELECT * FROM partner_attribution ORDER BY 1"):
                self.assertEqual(restored.execute(query).fetchall(), original.execute(query).fetchall(), query)
            restored_doc=json.loads(restored.execute("SELECT document FROM shops WHERE user='kylestore'").fetchone()[0])
            self.assertEqual(restored_doc["data"],final)
