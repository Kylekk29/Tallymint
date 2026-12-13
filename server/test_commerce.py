"""Shared SQLite and isolated PostgreSQL ledger contract."""
from concurrent.futures import ThreadPoolExecutor
import os
import tempfile
import unittest
from unittest.mock import patch
import uuid
import psycopg

import test_app
import app
import settings
import commerce


class LedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(settings, "DB", os.path.join(tmp.name, "test.db"))
        db.start()
        self.addCleanup(db.stop)
        self.prepare()

    def prepare(self):
        app.init()
        with app.db() as c:
            for shop in ("alice", "bob"):
                c.execute("""INSERT INTO shops(user,salt,pw,document,iv,until)
                             VALUES(?,?,?,?,?,?)""", (shop, "salt", "pw", "legacy", "iv", 999))
        self.item = self.act("item", sku="a", name="茶", qty=2, cost=500, price=900)

    def act(self, action=None, tenant="alice", role="owner", **kw):
        with app.db() as c:
            c.execute("BEGIN IMMEDIATE")
            p = dict(action=action, op=str(uuid.uuid4()))
            p.update(kw)
            result = commerce.handle(c, tenant, role, role, "trial", "POST" if action else "GET", p)
            c.commit()
            return result["id"] if action else result

    def test_api_oversell_and_expired_plan(self):
        with app.db() as c:
            c.execute("UPDATE shops SET document=?,until=? WHERE user=?", ('{"blob":"opaque"}', app.now()+3600, "alice"))
            cookie = app.issue(c, "alice", {})[1].split(";")[0]
        def buy(_):
            p = dict(expected_shop="alice", action="order", op=str(uuid.uuid4()), item_id=self.item, qty=2)
            return test_app.ApiTests.call(self, "/api/commerce", "POST", p, cookie)["status"][:3]
        with patch.object(settings, "ORIGIN", "https://test.example"):
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(sorted(pool.map(buy, range(4))), ["200","400","400","400"])
            with app.db() as c:
                c.execute("UPDATE shops SET until=0 WHERE user=?", ("alice",))
            self.assertEqual(buy(0), "402")
            self.assertEqual(len(test_app.ApiTests.call(self, "/api/commerce", cookie=cookie)["json"]["orders"]), 1)

    def test_sale_race_and_replay(self):
        def buy(_):
            try:
                return self.act("order", item_id=self.item, qty=2)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=4) as pool:
            orders = list(filter(None, pool.map(buy, range(4))))
        self.assertEqual(len(orders), 1)
        p = dict(id=orders[0], amount=100, method="FPS", reference="ref")
        op = str(uuid.uuid4())
        for _ in range(2):
            self.act("payment", op=op, **p)
        with self.assertRaises(ValueError):
            self.act("payment", **p)
        with self.assertRaises(ValueError):
            self.act("payment", op=op, **dict(p, reference="new"))
        self.assertEqual(self.act()["report"]["cash"], 100)

    def test_exchange_rolls_back_if_replacement_unavailable(self):
        sale = self.act("order", item_id=self.item, qty=2)
        replacement = self.act("item", sku="other", name="Other", qty=1, price=200, cost=100)
        args = dict(id=sale, item_id=replacement, restock=True)
        with self.assertRaises(ValueError):
            self.act("exchange", qty=2, **args)
        self.assertEqual(self.act()["orders"][0]["returned"], 0)
        new = self.act("exchange", qty=1, **args)
        state = self.act()
        self.assertEqual({i["id"]:i["qty"] for i in state["items"]}, {self.item:1,replacement:0})
        self.assertEqual({o["id"]:o["total"] for o in state["orders"]}, {sale:1800,new:200})

    def test_expiry_and_refund(self):
        with patch("commerce.time.time", return_value=12345):
            order = self.act("order", item_id=self.item, qty=2, hold_minutes=1)
            self.act("payment", id=order, amount=100, method="FPS", reference="A")
            with self.assertRaises(ValueError):
                self.act("order", item_id=self.item, qty=1)
        self.assertEqual(self.act()["orders"][0]["status"], "expired")
        with self.assertRaises(ValueError):
            self.act("confirm", id=order)
        self.act("refund", id=order, amount=100, method="FPS", reference="B")
        self.assertEqual(self.act()["items"][0]["reserved"], 0)
        self.assertEqual(self.act()["report"]["cash"], 0)

    def test_receiving_cost_and_returns(self):
        order = self.act("order", item_id=self.item, qty=2, hold_minutes=5)
        self.act("confirm", id=order)
        supplier = self.act("supplier", name="批發")
        po = self.act("purchase", supplier_id=supplier, item_id=self.item, qty=3, cost=600, eta="2020-01-02")
        self.act("issue", id=po)
        self.act("receive", id=po, qty=1)
        self.assertEqual(self.act()["report"]["late"], 1)
        with self.assertRaises(ValueError):
            self.act("receive", id=po, qty=3)
        self.act("receive", id=po, qty=2)
        self.act("payment", id=order, amount=1800, method="cash", reference="A")
        self.act("refund", id=order, amount=900, method="cash", reference="B")
        self.act("return", id=order, qty=1, restock=True)
        result = self.act()
        self.assertEqual(result["items"][0]["qty"], 4)
        self.assertEqual(result["report"], dict(margin=400, cost=500, sales=900,
                                              cash=900, procurement=1800, low_stock=0, late=0))

    def test_customers_exchange_and_roles(self):
        with self.assertRaises(ValueError):
            self.act("customer", name="甲", consent=1)
        customer = self.act("customer", name="甲", consent=True)
        order = self.act("order", item_id=self.item, qty=1, customer_id=customer)
        with self.assertRaises(ValueError):
            self.act("exchange", id=order, qty=1, restock=True, item_id=str(uuid.uuid4()))
        self.assertEqual(self.act()["orders"][0]["returned"], 0)
        other = self.act("item", sku="b", name="杯", qty=1, price=500, cost=200)
        self.act("exchange", id=order, qty=1, restock=True, item_id=other)
        self.assertEqual(len(self.act()["orders"]), 2)
        with self.assertRaises(ValueError):
            self.act("delete_customer", role="sales", id=customer)
        self.assertNotIn("cost", self.act(role="sales")["items"][0])
        self.assertFalse(self.act(role="stock")["orders"])
        self.assertFalse(self.act(tenant="bob")["items"])
        with self.assertRaises(ValueError):
            self.act("order", tenant="bob", item_id=self.item, qty=1)
        self.act("delete_customer", id=customer)
        self.assertTrue(all(o["customer_id"] is None for o in self.act()["orders"]))
        with app.db() as c:
            c.execute("DELETE FROM shops WHERE user=?", ("alice",))
            self.assertEqual(c.execute("SELECT count(*) FROM cm_orders").fetchone()[0], 0)

    def test_atomic_import_and_quota(self):
        row = dict(sku="b", name="杯", qty=1, price=500, cost=200)
        with self.assertRaises(ValueError):
            self.act("import", revision=1, items=[row, row])
        with patch.dict(commerce.LIMITS, trial=(1, 0)):
            with self.assertRaises(ValueError):
                self.act("import", revision=1, items=[row])
            with self.assertRaises(ValueError):
                self.act("order", item_id=self.item, qty=1)
            self.assertEqual(len(self.act()["items"]), 1)
        with self.assertRaises(ValueError):
            self.act("import", revision=2, items=[row])
        self.act("import", revision=1, items=[row])
        with app.db() as c:
            self.assertEqual(c.execute("SELECT document FROM shops WHERE user='alice'").fetchone()[0], "legacy")


@unittest.skipUnless(os.environ.get("TALLY_TEST_POSTGRES_DSN"), "Disposable PostgreSQL required")
class PostgresLedgerTests(LedgerTests):
    def setUp(self):
        dsn = os.environ["TALLY_TEST_POSTGRES_DSN"]
        with psycopg.connect(dsn) as c:
            self.assertEqual(c.info.dbname, "tally_ci")
            c.execute("DROP SCHEMA IF EXISTS tallymint_runtime CASCADE")
        env = patch.dict(os.environ, TALLY_POSTGRES_DSN=dsn, TALLY_POSTGRES_EXPERIMENTAL="1",
                         TALLY_POSTGRES_SCHEMA="tallymint_runtime")
        env.start()
        self.addCleanup(env.stop)
        self.prepare()
