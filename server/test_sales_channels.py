"""Regress the gated managed sales-channel workflow on a disposable SQLite shop."""
import os
import re
import unittest
import uuid
from copy import deepcopy
from unittest.mock import patch

import test_app
from test_ledger import shop as ledger_shop


def shop():
    """Use a live one-hour reservation within the managed 720-hour limit."""
    data = ledger_shop()
    now = test_app.app.now() * 1000
    data["orders"][0].update(at=now, until=now + 3600000)
    return data


class SalesChannelTests(unittest.TestCase):
    def test_customer_export_scopes_and_minimizes_contacts(self):
        with patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_CUSTOMERS="1"):
            owner = self.register()
            data = self.get(owner)["file"]["data"]
            at = test_app.app.now()*1000
            data["customers"]=[dict(id="C1",shopId=data["id"],name="Amy",instagram="@amy",email="",
                phone="12345678",note="private",tags=["回購"],createdAt=at,updatedAt=at,archived=False)]
            self.put(owner,data,1,200)
            url="/api/customers/export"
            basic=self.call(url,"POST",dict(contact=False),owner)
            self.assertEqual(basic["status"].split()[0],"200",basic["json"])
            self.assertEqual(basic["json"]["rows"][1],["C1","Amy","使用中"])
            contacts=self.call(url,"POST",dict(contact=True),owner)
            self.assertIn("12345678",contacts["json"]["rows"][1])
            self.assertEqual(contacts["json"]["rows"][1],["C1","Amy","使用中","@amy","12345678",""])
            self.assertNotIn("@amy",str(basic["json"]))
            self.assertNotIn("private",str(contacts["json"]))
            denied=self.call(url,"POST",dict(contact=True),owner,{"HTTP_X_TALLY_WORKSPACE":"another"})
            self.assertFalse(denied["status"].startswith("2"))
            import sqlite3
            con=sqlite3.connect(test_app.app.DB)
            try:
                audits=con.execute("SELECT target,detail FROM admin_audit WHERE action='customers.export' ORDER BY id").fetchall()
            finally:
                con.close()
            self.assertEqual(audits,[("channel-shop","basic"),("channel-shop","contacts")])

    def test_hold_extension_and_cancellation_share_one_revision(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        with patch.dict(os.environ,TALLY_ACCOUNT_V2="1"):
            cookie = self.register()
            data = shop()
            self.put(cookie,data,1,200)
            extend, cancel = deepcopy(data), deepcopy(data)
            order = extend["orders"][0]
            event = dict(at=order["at"], before=order["until"], until=order["until"]+3600000, reason="客人要求")
            order.update(until=event["until"],holdExtensions=[event])
            cancel["orders"][0]["state"] = "cancelled"
            gate = Barrier(2)
            def submit(snapshot):
                doc = dict(format="Tallymint-2",user="channel-shop",data=snapshot)
                body = dict(file=doc,revision=2,operation_id=str(uuid.uuid4()))
                gate.wait(timeout=10)
                return self.call("/api/shop","PUT",body,cookie)["status"].split()[0],body
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(submit,[extend,cancel]))
            self.assertEqual(sorted(code for code,_ in results),["200","409"])
            winner = next(body for code,body in results if code=="200")
            self.assertEqual(self.call("/api/shop","PUT",winner,cookie)["status"].split()[0],"200")
            saved = self.get(cookie)
            self.assertEqual(saved["revision"],3)
            saved_orders = deepcopy(saved["file"]["data"]["orders"])
            self.assertTrue(saved_orders[0].get("merchantActorV1",{}).get("id"))
            for row in saved_orders:row.pop("merchantActorV1",None)
            self.assertEqual(saved_orders,winner["file"]["data"]["orders"])

    setUp = test_app.ApiTests.setUp
    tearDown = test_app.ApiTests.tearDown
    call = test_app.ApiTests.call

    def register(self, user="channel-shop"):
        data = dict(shop(), name=user, items=[], orders=[], serial=0)
        file = dict(format="Tallymint-2", user=user, data=data)
        password = "SyntheticChannelOwner1!"
        with patch.object(test_app.app,"mail_ready",return_value=True), patch.object(test_app.app,"send_email") as mail:
            rsp = self.call("/api/register","POST",dict(user=user,password=password,email=user+"@example.org",file=file))
        self.assertEqual(rsp["status"].split()[0],"201",rsp["json"])
        token = re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
        self.assertEqual(self.call("/api/auth/verify/confirm","POST",dict(token=token))["status"].split()[0],"200")
        return rsp["headers"]["Set-Cookie"].split(";",1)[0]

    def put(self, cookie, data, revision, code, user="channel-shop", operation=None):
        file = dict(format="Tallymint-2",user=user,data=data)
        body = dict(file=file,revision=revision,operation_id=operation or str(uuid.uuid4()))
        rsp = self.call("/api/shop","PUT",body,cookie)
        self.assertEqual(rsp["status"].split()[0],str(code),rsp["json"])
        return rsp["json"]

    def get(self,cookie):
        return self.call("/api/shop",cookie=cookie)["json"]

    def test_gated_writes_preserve_history_on_disable(self):
        with patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_SALES_CHANNELS="0"):
            self.assertIs(self.call("/api/signup/options")["json"]["sales_channels"],False)
            cookie = self.register()
            order = shop()
            order["items"][0]["stock"] = 10
            order["orders"][0]["salesChannel"] = dict(id="instagram",name="Instagram")
            self.put(cookie,order,1,403)
            legacy = deepcopy(order)
            del legacy["orders"][0]["salesChannel"]
            self.assertEqual(self.put(cookie,legacy,1,200)["revision"],2)
            with patch.dict(os.environ,TALLY_SALES_CHANNELS="1"):
                self.assertIs(self.call("/api/signup/options")["json"]["sales_channels"],True)
                self.put(cookie,order,2,400)
                order = deepcopy(legacy)
                order["salesChannels"] = [dict(id="own-market",name="Weekend Event",archived=False)]
                new = dict(deepcopy(order["orders"][0]),id="NEW",number="TM-00002",
                           salesChannel=dict(id="own-market",name="Weekend Event"))
                order["orders"].append(new)
                order["serial"] = 2
                operation = str(uuid.uuid4())
                self.assertEqual(self.put(cookie,order,2,200,operation=operation)["revision"],3)
            self.assertTrue(self.put(cookie,order,2,200,operation=operation)["duplicate"])
            renamed = deepcopy(order)
            renamed["salesChannels"][0]["name"] = "Local Event"
            self.put(cookie,renamed,3,403)
            order["orders"][1]["state"] = "unpaid"
            self.assertEqual(self.put(cookie,order,3,200)["revision"],4)
            stored = self.get(cookie)["file"]["data"]
            self.assertNotIn("salesChannel",stored["orders"][0])
            self.assertEqual(stored["orders"][1]["salesChannel"],new["salesChannel"])

    def test_renamed_and_archived_channels_keep_snapshots(self):
        with patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_SALES_CHANNELS="1"):
            cookie = self.register()
            data = shop()
            data["items"][0]["stock"] = 10
            custom = dict(id="direct-market",name="Art Fair",archived=False)
            data["salesChannels"] = [custom]
            data["orders"][0]["salesChannel"] = dict(id=custom["id"],name=custom["name"])
            self.assertEqual(self.put(cookie,data,1,200)["revision"],2)
            invalid = deepcopy(data)
            invalid["salesChannels"].append(dict(id="dupe",name="ART FAIR",archived=False))
            self.put(cookie,invalid,2,400)
            invalid["salesChannels"][1]["name"] = "instagram"
            self.put(cookie,invalid,2,400)
            invalid["salesChannels"][1].update(id="instagram",name="Unused")
            self.put(cookie,invalid,2,400)
            custom["name"] = "New Name"
            self.assertEqual(self.put(cookie,data,2,200)["revision"],3)
            bad_history = deepcopy(data)
            bad_history["orders"][0]["salesChannel"]["name"] = "New Name"
            self.put(cookie,bad_history,3,400)
            self.put(cookie,dict(data,salesChannels=[]),3,400)
            stale = deepcopy(data)
            stale["orders"].append(dict(deepcopy(stale["orders"][0]),id="STALE",number="TM-00002"))
            stale["serial"] = 2
            self.put(cookie,stale,3,400)
            custom["archived"] = True
            self.assertEqual(self.put(cookie,data,3,200)["revision"],4)
            stale["salesChannels"] = deepcopy(data["salesChannels"])
            stale["orders"][1]["salesChannel"]["name"] = "New Name"
            self.put(cookie,stale,4,400)
            stored = self.get(cookie)
            self.assertEqual(stored["revision"],4)
            self.assertEqual(stored["file"]["data"]["orders"][0]["salesChannel"]["name"],"Art Fair")
            with test_app.app.db() as db:
                rows = db.execute("SELECT detail FROM admin_audit WHERE action='sales_channels.update' AND target=?",("channel-shop",)).fetchall()
            self.assertEqual([row["detail"] for row in rows],["","",""])

    def test_editor_can_select_but_cannot_manage_and_other_shops_cannot_reference(self):
        with patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_SALES_CHANNELS="1"):
            owner = self.register()
            other = self.register("other-shop")
            password = "SyntheticChannelEmployee1!"
            staff = self.call("/api/staff","POST",dict(action="create",username="worker",
                              role="editor",new_password=password),owner)
            self.assertTrue(staff["status"].startswith("2"),staff["json"])
            login = self.call("/api/login","POST",dict(user="channel-shop_worker",password=password))
            self.assertEqual(login["status"].split()[0],"200",login["json"])
            editor = login["headers"]["Set-Cookie"].split(";",1)[0]
            self.assertFalse(self.call("/api/customers/export","POST",dict(contact=True),editor)["status"].startswith("2"))
            config = self.get(owner)["file"]["data"]
            config["salesChannels"] = [dict(id="only-here",name="Pop-up",archived=False)]
            self.assertEqual(self.put(owner,config,1,200)["revision"],2)
            changed = deepcopy(config)
            changed["salesChannels"][0]["archived"] = True
            self.put(editor,changed,2,403)
            order = shop()
            order["orders"][0]["salesChannel"] = dict(id="only-here",name="Pop-up")
            self.put(other,order,1,400,user="other-shop")
            order["salesChannels"] = config["salesChannels"]
            order["name"] = config["name"]
            self.assertEqual(self.put(editor,order,2,200)["revision"],3)
            self.assertEqual(self.get(owner)["file"]["data"]["orders"][0]["salesChannel"]["name"],"Pop-up")
