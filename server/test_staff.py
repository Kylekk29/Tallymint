"""Exercise shop-scoped employees through the public SQLite WSGI routes."""
import os
import re
import unittest
import uuid
from unittest.mock import patch

import test_app
import app


class StaffTests(unittest.TestCase):
    call = test_app.ApiTests.call
    owner_password = "OwnerFixture123!"
    password = "EmployeeFixture123!"
    other_password = "NewEmployeeFixture123!"

    def setUp(self):
        test_app.ApiTests.setUp(self)
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, TALLY_ACCOUNT_V2="1")
        env.start()
        self.addCleanup(env.stop)
        self.owner = self.register("kylestore")

    def success(self, response):
        self.assertTrue(response["status"].startswith("2"), response["status"])
        return response["json"]

    def denied(self, response):
        self.assertTrue(response["status"].startswith("4"), response["status"])
        self.assertNotIn("file", response["json"])
        self.assertNotIn("Set-Cookie", response["headers"])

    def register(self, user, verify=True, conflict=False):
        data = dict(v=1, id="A"*16, name=user, items=[], orders=[], moves=[],
                    money=[], methods=[], pre=[], serial=0)
        doc = dict(format="Tallymint-2", user=user, data=data)
        with patch.object(app, "mail_ready", return_value=True), patch.object(app, "send_email") as mail:
            result = self.call("/api/register", "POST", dict(
                user=user, email=user+"@example.org", password=self.owner_password, file=doc))
        if conflict:
            self.denied(result)
            mail.assert_not_called()
            return
        self.success(result)
        if verify:
            token = re.search(r"verify=([A-Za-z0-9_-]+)", mail.call_args.args[2]).group(1)
            self.success(self.call("/api/auth/verify/confirm", "POST", dict(token=token)))
        return result["headers"]["Set-Cookie"].split(";")[0]

    def create(self, username="alex", role="viewer", owner=None, password=None):
        return self.call("/api/staff", "POST", dict(action="create", username=username,
                         role=role, new_password=password or self.password), owner or self.owner)

    def manage(self, action, owner=None, **fields):
        return self.call("/api/staff", "POST", dict(action=action, user="kylestore_alex",
                         **fields), owner or self.owner)

    def login(self, password=None, user="KyleStore_Alex"):
        return self.call("/api/login", "POST", dict(user=user, password=password or self.password))

    def employee(self, password=None, role="viewer"):
        result = self.login(password)
        cookie = result["headers"].get("Set-Cookie", "").split(";")[0]
        for response in (result, self.call("/api/auth/session", cookie=cookie),
                         self.call("/api/shop", cookie=cookie)):
            body = self.success(response)
            self.assertIs(body["staff"], True)
            self.assertEqual((body["actor"], body["user"], body["role"]),
                             ("kylestore_alex", "kylestore", role))
        return cookie

    def test_owner_only_creation_and_login_namespace(self):
        unverified = self.register("unverified", verify=False)
        self.denied(self.create(owner=unverified))
        self.register("kylestore_taken")
        self.denied(self.create("taken"))
        self.denied(self.create("alex", role="owner"))
        self.denied(self.create("alex", password="short"))
        for suffix in ("_alex", "alex@example.org", "a"*25):
            self.denied(self.create(suffix))
        self.success(self.create("Alex"))
        self.denied(self.create("aLeX"))
        self.register("kylestore_alex", conflict=True)
        self.employee()
        team = self.success(self.call("/api/workspaces", cookie=self.owner))
        self.assertEqual(team["members"], [])
        self.assertEqual(len(team["staff"]), 1)
        entry = team["staff"][0]
        self.assertEqual((entry["user"], entry["role"]), ("kylestore_alex", "viewer"))
        self.assertFalse(entry["paused"])
        self.assertGreater(entry["last_login"], 0)
        self.assertFalse({"pw", "salt", "password"} & entry.keys())
        with app.db() as db:
            self.assertFalse(db.execute("SELECT 1 FROM shops WHERE user='kylestore_alex'").fetchone())

    def test_long_login_and_shared_suffix_across_shops(self):
        shop, suffix = "x"*40, "a"*24
        other = self.register(shop)
        self.success(self.create(suffix, owner=other))
        self.success(self.create(suffix))
        self.assertEqual(self.success(self.login(user=shop+"_"+suffix))["user"], shop)
        self.assertEqual(self.success(self.login(user="kylestore_"+suffix))["user"], "kylestore")

    def test_role_boundaries_and_shop_isolation(self):
        other = self.register("other")
        self.success(self.create())
        staff = self.employee()
        doc = self.success(self.call("/api/shop", cookie=self.owner))["file"]
        doc["data"]["items"].append(dict(id="sku", sku="A", name="Bag", size="M",
                                         color="Black", cost=10, price=20, stock=1, low=0))

        def write():
            return self.call("/api/shop", "PUT", dict(
                file=doc, revision=1, operation_id=str(uuid.uuid4())), staff)

        self.denied(write())
        self.denied(self.manage("role", owner=other, role="editor"))
        self.denied(self.manage("pause", owner=other))
        self.denied(self.manage("role", owner=staff, role="editor"))
        self.success(self.manage("role", role="editor"))
        staff = self.employee(role="editor")
        self.denied(self.create("new", owner=staff))
        self.denied(self.call("/api/workspaces", cookie=staff))
        self.denied(self.call("/api/auth/sessions", cookie=staff))
        self.denied(self.call("/api/shop", cookie=staff, headers={"HTTP_X_TALLY_WORKSPACE": "other"}))
        self.denied(self.call("/api/account/delete", "POST", dict(password=self.owner_password), staff))
        doc["data"]["name"] = "Renamed"
        self.denied(write())
        doc["data"]["name"] = "kylestore"
        self.success(write())
        self.success(self.manage("role", role="viewer"))
        self.denied(self.call("/api/shop", "PUT", dict(
            file=doc, revision=2, operation_id=str(uuid.uuid4())), staff))
        self.assertEqual(self.success(self.call("/api/shop", cookie=self.owner))["revision"], 2)
        self.assertEqual(self.success(self.call("/api/shop", cookie=other))["revision"], 1)

    def test_viewer_inventory_projection_never_discloses_private_data(self):
        doc = self.success(self.call("/api/shop", cookie=self.owner))["file"]
        data = doc["data"]
        data["items"].append(dict(id="sku", sku="A", name="Bag", size="M", color="Black",
                                  cost=100, price=500, stock=3, low=0, supplier="PRIVATE_SUPPLIER"))
        data["methods"].append(dict(id="fps", label="Bank", type="FPS", holder="PRIVATE_HOLDER", ref="PRIVATE_REFERENCE"))
        data["ownerName"]="PRIVATE_OWNER"
        self.success(self.call("/api/shop", "PUT", dict(file=doc, revision=1,
                          operation_id=str(uuid.uuid4())), self.owner))
        data["orders"].append(dict(id="order", number="TM-00001", state="hold", customer="PRIVATE_CUSTOMER",
                                   ship="自取", method="FPS · Bank", tracking="", at=app.now()*1000,
                                   until=app.now()*1000+3600000, fee=0, total=500,
                                   lines=[dict(id="sku", sku="A", name="Bag", color="Black", size="M", qty=1, price=500, cost=100)]))
        data["serial"]=1
        self.success(self.call("/api/shop", "PUT", dict(file=doc, revision=2,
                          operation_id=str(uuid.uuid4())), self.owner))
        self.success(self.create())
        logged=self.login()
        cookie=logged["headers"]["Set-Cookie"].split(";")[0]
        for result in (logged,self.call("/api/shop", cookie=cookie)):
            projection=self.success(result)["file"]["data"]
            self.assertTrue(projection["viewerInventory"])
            self.assertEqual(projection["items"][0]["stock"],3)
            self.assertEqual(projection["items"][0]["reserved"],1)
            self.assertNotIn("cost",projection["items"][0])
            self.assertNotIn("supplier",projection["items"][0])
            self.assertNotIn("ownerName",projection)
            for key in ("orders","money","methods","pre","moves"):
                self.assertEqual(projection[key],[])
            self.assertNotIn("PRIVATE_",str(projection))
        self.denied(self.call("/api/images/usage", cookie=cookie))
        self.assertEqual(self.success(self.call("/api/shop", cookie=self.owner))["file"]["data"],data)

    def test_pause_resume_reset_and_removal_never_restore_old_sessions(self):
        self.success(self.create())
        first = self.employee()
        self.success(self.manage("pause"))
        self.denied(self.call("/api/shop", cookie=first))
        self.denied(self.login())
        self.success(self.manage("resume"))
        self.denied(self.call("/api/shop", cookie=first))
        second = self.employee()
        self.success(self.manage("reset", new_password=self.other_password))
        self.denied(self.call("/api/shop", cookie=second))
        self.denied(self.login())
        third = self.employee(self.other_password)
        self.success(self.manage("remove"))
        self.denied(self.call("/api/shop", cookie=third))
        self.denied(self.login(self.other_password))
        self.assertEqual(self.success(self.call("/api/workspaces", cookie=self.owner))["staff"], [])
        self.success(self.create())
        self.denied(self.call("/api/shop", cookie=third))

    def test_self_password_change_and_logout(self):
        self.success(self.create())
        other_device = self.employee()
        staff = self.employee()
        change = dict(password=self.owner_password, new_password=self.other_password)
        self.denied(self.call("/api/staff/password", "POST", change, staff))
        change["password"] = self.password
        self.success(self.call("/api/staff/password", "POST", change, staff))
        self.denied(self.call("/api/shop", cookie=other_device))
        self.denied(self.login())
        new = self.employee(self.other_password)
        self.success(self.call("/api/logout", "POST", {}, new))
        self.denied(self.call("/api/shop", cookie=new))
        self.success(self.call("/api/workspaces", cookie=self.owner))
