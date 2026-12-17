"""Managed product variant, order snapshot and tracking compatibility."""
import unittest
from copy import deepcopy

import managed_validation as ledger


def product(**fields):
    return dict(dict(id="A",sku="A-1",name="Tea",color="Green",size="M",
                     price=4500,cost=1200,stock=10,low=1),**fields)


def shop(*items):
    return dict(v=1,id="C"*16,name="Demo",serial=0,items=list(items),
                orders=[],money=[],moves=[],methods=[],pre=[])


def reserve(data):
    result=deepcopy(data)
    line={k:v for k,v in result["items"][0].items() if k not in ("stock","low")}
    result.update(serial=1,orders=[dict(id="O",at=1000,until=100000,customer="@guest",
        ship="自取",method="現金",tracking="",fee=0,total=4500,state="hold",
        lines=[dict(line,qty=1)],portal=dict(token="a"*64,expires=50000))])
    return result


class SpecificationTests(unittest.TestCase):
    def test_optional_and_legacy_forms(self):
        for item in (product(),product(color="",size="",specs=[]),
                     product(color="容量：100g",size="",specs=[dict(label="容量",value="100g")])):
            data=shop(item)
            held=reserve(data)
            self.assertTrue(ledger.validate(held,"demo"))
            self.assertTrue(ledger.valid_transition(data,held,2000))
        for item in (product(color=""),product(size=""),product(size="M"*31),
                     product(color="G"*41),product(specs=[]),product(specs=None)):
            self.assertFalse(ledger.validate(shop(item),"demo"))

    def test_full_length_projection_and_public_allowlist(self):
        specs=[dict(label=str(n)*16,value="茶"*40) for n in range(6)]
        color=" · ".join(str(n)*16+"："+"茶"*40 for n in range(3))
        size=" · ".join(str(n)*16+"："+"茶"*40 for n in range(3,6))
        data=reserve(shop(product(specs=specs,color=color,size=size)))
        self.assertTrue(ledger.validate(data,"demo"))
        public,=ledger.public_orders(data,2000)
        self.assertEqual(public["lines"],[dict(name="Tea",color=color,size=size,qty=1,price=4500)])
        data["orders"][0]["lines"][0]["size"]=""
        self.assertFalse(ledger.validate(data,"demo"))

    def test_malformed_specs_rejected_on_item_and_line(self):
        invalid=[None,{},[None],[dict(label="x")],[dict(label="x",value="a",price=10)],
                 [dict(label="A",value="1"),dict(label="a",value="2")],
                 [dict(label=str(n),value="x") for n in range(7)]]
        for key,limit in (("label",16),("value",40)):
            for value in ([],3,""," x","x ","x\ny","x\x7fy","x\x80y","m"*(limit+1)):
                invalid.append([{**dict(label="x",value="1"),key:value}])
        for specs in invalid:
            with self.subTest(specs=specs):
                display=[str(p.get("label"))+"："+str(p.get("value"))
                         for p in (specs or []) if isinstance(p,dict)]
                fields=dict(specs=specs,color=" · ".join(display[:3]),size=" · ".join(display[3:]))
                self.assertFalse(ledger.validate(shop(product(**fields)),"demo"))
                held=reserve(shop(product()))
                held["orders"][0]["lines"][0].update(fields)
                self.assertFalse(ledger.validate(held,"demo"))

    def test_variant_identity_ignores_label_case_and_order(self):
        first=product(color="Type：Black · Pack：20",size="",
                      specs=[dict(label="Type",value="Black"),dict(label="Pack",value="20")])
        second=product(id="B",sku="B",color="PACK：20 · type：Black",size="",
                       specs=[dict(label="PACK",value="20"),dict(label="type",value="Black")])
        self.assertFalse(ledger.validate(shop(first,second),"demo"))
        self.assertTrue(ledger.validate(shop(first,dict(second,name="Other")),"demo"))
        modern=product(id="B",sku="B",color="尺碼：M · 顏色：Green",size="",
                       specs=[dict(label="尺碼",value="M"),dict(label="顏色",value="Green")])
        self.assertFalse(ledger.validate(shop(product(),modern),"demo"))
        self.assertTrue(ledger.validate(shop(product(size="L"),modern),"demo"))

    def test_exact_snapshot_even_when_display_is_ambiguous(self):
        first=product(color="A：1 · B：2",size="",specs=[dict(label="A",value="1 · B：2")])
        other=dict(first,specs=[dict(label="A",value="1"),dict(label="B",value="2")])
        held=reserve(shop(first))
        changed=dict(held,items=[other])
        self.assertTrue(ledger.validate(changed,"demo"))
        self.assertFalse(ledger.valid_transition(shop(other),changed,2000))
        self.assertFalse(ledger.valid_transition(held,changed,2000))
        held["orders"][0]["state"]="paid"
        self.assertFalse(ledger.valid_transition(held,changed,2000))
        held["orders"][0]["state"]="sent"
        self.assertTrue(ledger.valid_transition(held,changed,2000))
        rewritten=deepcopy(changed)
        rewritten["orders"][0]["lines"][0]["specs"]=other["specs"]
        self.assertFalse(ledger.valid_transition(held,rewritten,2000))


class StockBatchTests(unittest.TestCase):
    def test_count_draft_zero_and_delivery_identity(self):
        old=shop(product())
        batch="A"*16
        draft=dict(old,stockCount=dict(id=batch,reason="count",rows=[dict(id="A",sku="A-1",before=10,after=0)]))
        self.assertTrue(ledger.valid_transition(old,draft,1000))
        stale=deepcopy(draft)
        stale["stockCount"]["rows"][0]["before"]=9
        self.assertFalse(ledger.valid_transition(old,stale,1000))
        event=dict(itemId="A",sku="A-1",batch=batch,at=1000,actor="owner",before=10,
                   delta=-10,after=0,reason="盤點調整：盤點 "+batch+" count")
        done=dict(shop(product(stock=0)),moves=[event])
        self.assertTrue(ledger.valid_transition(draft,done,1000,actor="owner"))
        self.assertFalse(ledger.valid_transition(draft,done,1000,actor="editor"))
        event["reason"]="盤點調整：到貨 "+batch+" receipt"
        self.assertFalse(ledger.valid_transition(draft,done,1000,actor="owner"))
        second=dict(shop(product(stock=10)),moves=[dict(event,before=0,after=10,delta=10),event])
        self.assertFalse(ledger.valid_transition(done,second,1000,actor="owner"))

    def test_count_cannot_remove_the_last_unit_after_reservation(self):
        before = shop(product(stock=1))
        batch = "B" * 16
        count = dict(id=batch, reason="count", rows=[dict(id="A", sku="A-1", before=1, after=0)])
        draft = dict(before, stockCount=count)
        self.assertTrue(ledger.valid_transition(before, draft, 1000))
        held = reserve(draft)
        self.assertTrue(ledger.valid_transition(draft, held, 2000))
        event = dict(itemId="A", sku="A-1", batch=batch, at=3000, actor="owner", before=1,
                     delta=-1, after=0, reason="盤點調整：盤點 " + batch + " count")
        counted = dict(shop(product(stock=0)), moves=[event])
        self.assertTrue(ledger.valid_transition(draft, counted, 3000, actor="owner"))
        failed_count = dict(counted, serial=held["serial"], orders=held["orders"])
        self.assertFalse(ledger.validate(failed_count, "merchant"))
        self.assertFalse(ledger.validate(reserve(counted), "merchant"))


class CatalogGroupTests(unittest.TestCase):
    def test_scoped_associations_and_retirement(self):
        category=dict(id="bags",type="category",name="Bags",contact="",archived=False)
        tag=dict(id="blue",type="tag",name="Blue",contact="",archived=False)
        data=dict(shop(product(groupIds=["bags","blue"])),catalogGroups=[category,tag])
        self.assertTrue(ledger.validate(data,"merchant"))
        self.assertFalse(ledger.validate(shop(product(groupIds=["bags"])),"another"))
        retired=deepcopy(data)
        retired["catalogGroups"][0]["archived"]=True
        self.assertTrue(ledger.valid_catalog_groups(retired,data))
        self.assertFalse(ledger.valid_catalog_groups(retired,shop(product())))
        self.assertFalse(ledger.valid_catalog_groups(data,retired))
        self.assertFalse(ledger.valid_catalog_groups(dict(data,catalogGroups=[tag]),data))


class ImportReceiptTests(unittest.TestCase):
    def test_duplicate_requires_confirmation_and_preserves_history(self):
        prior=shop(product())
        receipt=dict(id="first",digest="a"*64,at=1000,actor="editor",confirmed=False)
        first=dict(prior,importReceipts=[receipt])
        self.assertTrue(ledger.validate(first,"merchant"))
        self.assertTrue(ledger.valid_transition(prior,first,1000,actor="editor"))
        second=dict(first,importReceipts=[receipt,dict(receipt,id="second")])
        self.assertFalse(ledger.valid_transition(first,second,1000,actor="editor"))
        second["importReceipts"][-1]["confirmed"]=True
        self.assertTrue(ledger.valid_transition(first,second,1000,actor="editor"))
        self.assertFalse(ledger.valid_transition(second,prior,1000,actor="editor"))


class GalleryTests(unittest.TestCase):
    def test_secondary_images_are_unique_shop_scoped_and_backed_up(self):
        import backup,json,sqlite3
        from contextlib import closing
        paths=["/api/images/shop/"+x*64 for x in "abcdef"]
        data=shop(product(img=paths[0],extraImages=paths[1:]))
        self.assertTrue(ledger.validate(data,"shop"))
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE shops(user TEXT,document TEXT)")
            db.execute("INSERT INTO shops VALUES (?,?)",("shop",json.dumps(dict(format="Tallymint-2",data=data))))
            self.assertEqual(backup.image_references(db,False),{"images/shop/"+x*64 for x in "abcdef"})
            self.assertEqual(len(backup.image_references(db,True)),6)
        for invalid in [paths,[paths[0]],[paths[1].replace("/shop/","/other/")],[paths[1]]*2]:
            data["items"][0]["extraImages"]=invalid
            self.assertFalse(ledger.validate(data,"shop"))


class SkuHistoryTests(unittest.TestCase):
    def test_history_shape_global_uniqueness_and_transition(self):
        old=shop(product(sku="OLD-A"))
        renamed=shop(product(sku="NEW-A",skuHistory=["OLD-A"]))
        self.assertTrue(ledger.validate(renamed,"demo"))
        # Existing legacy documents remain readable, but SKU is immutable now.
        self.assertFalse(ledger.valid_transition(old,renamed,1000,actor="owner"))
        coded=shop(product(sku="OLD-A",customCode="門市-A1"))
        self.assertTrue(ledger.validate(coded,"demo"))
        self.assertTrue(ledger.valid_transition(old,coded,1000,actor="owner"))
        for code in ("x"*41,"bad\ncode"," leading"):
            with self.subTest(customCode=code):
                self.assertFalse(ledger.validate(shop(product(sku="OLD-A",customCode=code)),"demo"))
        for history in ("OLD-A",{"OLD-A":1},[1],[""],["x"*41],["NEW-A"],["old-a","OLD-A"]):
            with self.subTest(history=history):
                self.assertFalse(ledger.validate(shop(product(sku="NEW-A",skuHistory=history)),"demo"))
        for extra in [
            product(id="B",sku="OLD-A",name="Other",color="Blue",size="L"),
            product(id="B",sku="B-1",name="Other",color="Blue",size="L",barcode="OLD-A"),
            product(id="B",sku="B-1",name="Other",color="Blue",size="L",skuHistory=["NEW-A"]),
            product(id="B",sku="B-1",name="Other",color="Blue",size="L",barcode="NEW-A"),
        ]:
            with self.subTest(extra=extra):
                self.assertFalse(ledger.validate(shop(product(sku="NEW-A",skuHistory=["OLD-A"]),extra),"demo"))
        reuse=shop(product(sku="NEW-A",skuHistory=["OLD-A"]),
                   product(id="B",sku="OLD-A",name="Other",color="Blue",size="L"))
        self.assertFalse(ledger.valid_transition(old,reuse,1000,actor="owner"))


class StockReasonTests(unittest.TestCase):
    def test_category_labels_are_validated_without_losing_legacy_reason(self):
        for reason in ("補貨：收貨", "盤點：少了", "損壞：破損", "遺失：不見",
                       "退貨：客人退回", "其他：更正", "盤點調整", "盤點調整：盤點發現少兩件"):
            with self.subTest(reason=reason):
                self.assertTrue(ledger.valid_stock_adjustment_reason(reason))
        for reason in ("", "補貨：", "損壞： ", "盤點：" + "x" * 81, "未知：x", None, 3):
            with self.subTest(reason=reason):
                self.assertFalse(ledger.valid_stock_adjustment_reason(reason))


class OrderChangeActorValidationTests(unittest.TestCase):
    def test_optional_actor_is_validated_without_accepting_other_fields(self):
        address = dict(at=1, reason="客人要求更改", fields=["where"])
        self.assertTrue(ledger.valid_address_changes([address]))
        self.assertTrue(ledger.valid_address_changes([dict(address, actor="Owner A")]))
        self.assertFalse(ledger.valid_address_changes([dict(address, actor="")]))
        self.assertFalse(ledger.valid_address_changes([dict(address, extra="x")]))
        from managed_validation import line_snapshot
        lines = [line_snapshot(dict(id="A", sku="A", name="Bag", color="", size="",
                                    specs=[], price=1000, cost=200, qty=1))]
        change = dict(at=1, reason="客人要求更改", lines=lines, fee=0, total=1000)
        self.assertTrue(ledger.valid_item_changes([change]))
        self.assertTrue(ledger.valid_item_changes([dict(change, actor="Owner A")]))
        self.assertFalse(ledger.valid_item_changes([dict(change, actor="")]))
        extension = dict(at=2500000, before=3000000, until=4000000, reason="客人要求")
        order = dict(at=1000, until=4000000, holdExtensions=[extension])
        self.assertTrue(ledger.valid_extensions(order))
        self.assertTrue(ledger.valid_extensions(dict(order, holdExtensions=[dict(extension, actor="Owner A")])))
        self.assertFalse(ledger.valid_extensions(dict(order, holdExtensions=[dict(extension, actor="")])))
        self.assertFalse(ledger.valid_extensions(dict(order, holdExtensions=[dict(extension, extra="x")])))
