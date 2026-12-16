"""Exercise shop-scoped employees through the public SQLite WSGI routes."""
import base64
import os
import re
import secrets
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

import admin_identity
import backup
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

    def test_merchant_attribution_is_server_owned_and_survives_rename(self):
        from copy import deepcopy
        self.success(self.call("/api/staff","POST",dict(action="create",username="alex",
                     display_name="阿明",role="editor",new_password=self.password),self.owner))
        staff_cookie=self.employee(role="editor")
        doc=self.success(self.call("/api/shop",cookie=self.owner))["file"]
        data=doc["data"]
        item=dict(id="A",sku="A",name="Bag",color="Black",size="M",price=100,cost=0)
        data["items"]=[dict(item,stock=3,low=0)]
        def put(file,revision,cookie):
            return self.call("/api/shop","PUT",dict(file=file,revision=revision,operation_id=str(uuid.uuid4())),cookie)
        self.success(put(doc,1,self.owner))
        t=app.now()*1000
        order=dict(id="O",number="TM-00001",kind="direct",state="unpaid",at=t,until=0,
                   customer="散客",ship="自取",address=None,fee=0,total=100,tracking="",method="現金",lines=[dict(item,qty=1)])
        data["serial"]=1;data["orders"]=[order]
        forged=deepcopy(doc);forged["data"]["orders"][0]["merchantActorV1"]={"id":"fake","name":"假名"}
        self.assertEqual(put(forged,2,staff_cookie)["status"].split()[0],"400")
        saved=self.success(put(doc,2,staff_cookie))
        actor=saved["actor_stamp"]["actor"];self.assertEqual(actor["name"],"阿明")
        self.assertTrue(actor["id"].startswith("staff:"))
        self.success(self.manage("role",role="editor",display_name="阿琪"))
        latest=self.success(self.call("/api/shop",cookie=self.owner))["file"]
        self.assertEqual(latest["data"]["orders"][0]["merchantActorV1"],actor)
        latest["data"]["orders"][0]["merchantActorV1"]["name"]="假名"
        self.assertEqual(put(latest,3,staff_cookie)["status"].split()[0],"400")
        data["orders"][0]["state"]="paid"
        from datetime import datetime, timezone, timedelta
        today=datetime.fromtimestamp(app.now(),timezone(timedelta(hours=8))).date().isoformat()
        data["money"]=[dict(id="M",order="O",amount=100,note="收款",method="現金",date=today)]
        receipt=self.success(put(doc,3,staff_cookie))
        self.assertEqual(receipt["actor_stamp"]["actor"],dict(actor,name="阿琪"))
        stored=self.success(self.call("/api/shop",cookie=self.owner))["file"]["data"]
        self.assertEqual(stored["orders"][0]["merchantActorV1"],actor)
        self.assertEqual(stored["money"][0]["merchantActorV1"],dict(actor,name="阿琪"))

    def test_deleted_shop_rejects_staff_login_and_sessions(self):
        self.success(self.create(role="editor"))
        employee = self.employee(role="editor")
        self.success(self.call("/api/account/delete", "POST", {"password": self.owner_password}, self.owner))
        self.denied(self.call("/api/shop", cookie=employee))
        self.denied(self.login())
        self.denied(self.call("/api/shop/reconcile", "POST", dict(operation_id=str(uuid.uuid4()), abandon=True), employee))
        with app.db() as c:
            self.assertFalse(c.execute("SELECT 1 FROM staff_sessions WHERE login='kylestore_alex'").fetchone())
            self.assertEqual(c.execute("SELECT status FROM shops WHERE user='kylestore'").fetchone()[0], "deletion_scheduled")
            self.assertTrue(c.execute("SELECT 1 FROM staff_accounts WHERE login='kylestore_alex'").fetchone())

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
        saved=self.success(self.call("/api/shop", "PUT", dict(file=doc, revision=2,
                          operation_id=str(uuid.uuid4())), self.owner))
        self.assertEqual(saved["actor_stamp"]["actor"]["name"],"PRIVATE_OWNER")
        data["orders"][0]["merchantActorV1"]=saved["actor_stamp"]["actor"]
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

    def test_private_documents_images_and_backups_across_shop_and_admin_roles(self):
        # Only synthetic, disposable SQLite data and bundled product icons are used.
        other = self.register("other-shop")
        scope_other = {"HTTP_X_TALLY_WORKSPACE": "other-shop"}

        def upload(cookie, filename):
            raw = (app.WEB / filename).read_bytes()
            data = "data:image/png;base64," + base64.b64encode(raw).decode()
            return self.success(self.call("/api/images", "POST", {"data": data}, cookie))["url"], raw

        def populate(cookie, image_url, label):
            snapshot = self.success(self.call("/api/shop", cookie=cookie))
            doc = snapshot["file"]
            item = dict(id="sku", sku="BAG-1", name="Cloth Bag", size="M", color="Black",
                        price=500, cost=100, low=0, stock=2, img=image_url)
            order = dict(id="order", number="TM-00001", state="paid", kind="direct",
                         customer=f"{label}_CUSTOMER", at=app.now()*1000, until=0,
                         ship="自取", method="現金", tracking="", fee=0, total=500,
                         lines=[dict(id="sku", sku="BAG-1", name="Cloth Bag", size="M",
                                     color="Black", qty=1, price=500, cost=100)])
            income = dict(id="income", order="order", date="2026-12-14", amount=500,
                          note=f"{label}_PAYMENT", method="現金")
            doc["data"].update(items=[item], orders=[order], money=[income], serial=1)
            saved=self.success(self.call("/api/shop", "PUT", dict(file=doc, revision=snapshot["revision"],
                                  operation_id=str(uuid.uuid4())), cookie))
            actor=saved["actor_stamp"]["actor"]
            self.assertTrue(actor["id"].startswith("account:"))
            order["merchantActorV1"]=actor
            income["merchantActorV1"]=actor
            return doc

        owner_image, raw = upload(self.owner, "icon-192.png")
        unlisted_image, _ = upload(self.owner, "icon-512.png")
        other_image, same_bytes = upload(other, "icon-192.png")
        self.assertEqual(raw, same_bytes)
        self.assertNotEqual(owner_image, other_image)
        owner_doc = populate(self.owner, owner_image, "FIRST_PRIVATE")
        other_doc = populate(other, other_image, "SECOND_PRIVATE")

        def assert_tenant_snapshot(result, expected, excluded):
            self.assertEqual(self.success(result)["file"], expected)
            self.assertEqual(result["headers"]["Cache-Control"], "no-store")
            self.assertNotIn(excluded, result["body"].decode())

        self.success(self.create(role="editor"))
        editor = self.employee(role="editor")
        for cookie in (self.owner, editor):
            assert_tenant_snapshot(self.call("/api/shop", cookie=cookie), owner_doc, "SECOND_PRIVATE")
            self.denied(self.call("/api/shop", cookie=cookie, headers=scope_other))
            self.assertEqual(self.call(other_image, cookie=cookie)["status"], "404 Not Found")
        assert_tenant_snapshot(self.call("/api/shop", cookie=other), other_doc, "FIRST_PRIVATE")
        self.assertEqual(self.call(owner_image, cookie=other)["status"], "404 Not Found")

        self.success(self.manage("role", role="viewer"))
        viewer_result = self.call("/api/shop", cookie=editor)
        projection = self.success(viewer_result)["file"]["data"]
        self.assertEqual((projection["items"][0]["stock"], projection["items"][0]["reserved"]), (2, 1))
        self.assertNotIn("cost", projection["items"][0])
        self.assertEqual(projection["orders"], [])
        self.assertEqual(projection["money"], [])
        self.assertNotIn(b"_PRIVATE_", viewer_result["body"])
        image = self.call(owner_image, cookie=editor)
        self.assertEqual(image["body"], raw)
        self.assertEqual(image["headers"]["Cache-Control"], "private, no-store")
        for route in (unlisted_image, other_image):
            self.assertEqual(self.call(route, cookie=editor)["status"], "404 Not Found")
        self.success(self.manage("pause"))
        self.success(self.manage("resume"))
        self.denied(self.call("/api/shop", cookie=editor))
        self.denied(self.call(owner_image, cookie=editor))
        viewer = self.employee(role="viewer")

        bootstrap, shared, password = (secrets.token_urlsafe(32) for _ in range(3))
        seed = secrets.token_bytes(20)
        with patch.dict(os.environ, TALLY_PRODUCTION="1", TALLY_ADMIN_TOKEN=bootstrap), \
                patch.object(app, "now", return_value=app.now()) as clock:
            def admin_login(body):
                result = self.call("/api/admin/login", "POST", body)
                self.success(result)
                return result["headers"]["Set-Cookie"].split(";", 1)[0]

            admin = admin_login({"password": bootstrap})
            self.success(self.call("/api/admin/password", "POST", dict(current_password=bootstrap,
                                  new_password=shared), admin))
            admin = admin_login({"password": shared})
            data = dict(name="director", password=password, code=admin_identity.totp(seed, app.now()//30))
            self.success(self.call("/api/admin/enrol", "POST", dict(data, current_password=shared,
                                  seed=base64.b32encode(seed).decode()), admin))
            clock.return_value += 30
            admin = admin_login(dict(data, code=admin_identity.totp(seed, app.now()//30)))
            listing = self.call("/api/admin/shops", cookie=admin)
            self.assertEqual({shop["user"] for shop in self.success(listing)["shops"]}, {"kylestore", "other-shop"})
            for response in (listing, self.call("/api/admin/audit", cookie=admin)):
                self.success(response)
                self.assertNotIn(b"_PRIVATE_", response["body"])
            for route in ("/api/shop", owner_image, other_image):
                self.denied(self.call(route, cookie=admin))
            for cookie in (self.owner, other, viewer):
                self.denied(self.call("/api/admin/shops", cookie=cookie))

            key = base64.b64encode(secrets.token_bytes(32)).decode()
            with patch.dict(os.environ, TALLY_BACKUP_KEY=key, TALLY_BACKUP_S3_BUCKET="", TALLY_S3_BUCKET=""), \
                    patch.object(backup, "DB", Path(app.DB)), patch.object(backup, "DATA", app.DATA):
                backup.main()
                backup.check_health()
                archives = list((app.DATA / "backups").glob("*.enc"))
                self.assertEqual(len(archives), 1)
                for cookie in ("", self.owner, other, viewer, admin):
                    self.assertEqual(self.call("/backups/" + archives[0].name, cookie=cookie)["status"], "404 Not Found")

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
