"""Server ledger v1. Caller owns the serialized SQL transaction and authorization."""
from datetime import date, datetime, timezone, timedelta
import hashlib
import json
import re
import time
import uuid

# One source for columns, relational DDL and logical backup metadata.
_DEFINITIONS = {
    "items": ("sku name qty reserved price cost", "UNIQUE(tenant,sku), CHECK(qty>=reserved AND reserved>=0)"),
    "suppliers": ("name", ""),
    "customers": ("name consent", ""),
    "purchases": ("supplier_id item_id qty cost eta received status",
                  "FOREIGN KEY(tenant,supplier_id) REFERENCES cm_suppliers(tenant,id), "
                  "FOREIGN KEY(tenant,item_id) REFERENCES cm_items(tenant,id), CHECK(received BETWEEN 0 AND qty)"),
    "orders": ("item_id customer_id qty cost price total paid refunded returned status expires",
               "FOREIGN KEY(tenant,item_id) REFERENCES cm_items(tenant,id), "
               "FOREIGN KEY(tenant,customer_id) REFERENCES cm_customers(tenant,id), "
               "CHECK(paid BETWEEN 0 AND total AND refunded BETWEEN 0 AND paid AND returned BETWEEN 0 AND qty)"),
    "payments": ("order_id kind amount method reference fingerprint",
                 "FOREIGN KEY(tenant,order_id) REFERENCES cm_orders(tenant,id), UNIQUE(tenant,fingerprint)"),
    "movements": ("item_id qty held cost kind source_id",
                  "FOREIGN KEY(tenant,item_id) REFERENCES cm_items(tenant,id)"),
    "receipts": ("actor action fingerprint result", ""),
}
_NUMERIC = set("qty reserved price cost consent received total paid refunded returned expires amount held".split())
TABLES = tuple(("cm_" + name, ("tenant", "id", "created", *fields.split()), ("tenant", "id"))
               for name, (fields, _) in _DEFINITIONS.items())


def _ddl(name, fields, constraints):
    parts = ['tenant TEXT NOT NULL REFERENCES shops("user") ON DELETE CASCADE',
             'id TEXT NOT NULL', 'created BIGINT NOT NULL']
    for field in fields.split():
        kind = " BIGINT" if field in _NUMERIC else " TEXT"
        parts.append(field + kind + ("" if field == "customer_id" else " NOT NULL"))
    parts.append("PRIMARY KEY(tenant,id)")
    if constraints:
        parts.append(constraints)
    return "CREATE TABLE IF NOT EXISTS cm_" + name + " (" + ",".join(parts) + ")"


SCHEMA = tuple(_ddl(name, *spec) for name, spec in _DEFINITIONS.items()) + (
    "CREATE INDEX IF NOT EXISTS cm_expiry ON cm_orders(tenant,status,expires)",
    "CREATE INDEX IF NOT EXISTS cm_customer_orders ON cm_orders(tenant,customer_id)",
)

# Provisional cumulative limits, no pruning or loss of read access on downgrade.
LIMITS = {"trial": (30, 30), "starter": (500, 2500), "pro": (2000, 10000), "business": (10000, 25000)}
STOCK = {"item", "supplier", "purchase", "issue", "receive", "cancel_purchase"}
SALES = {"customer", "order", "confirm", "cancel", "payment"}
ROLES = {"owner": STOCK | SALES | {"delete_customer", "refund", "return", "exchange", "import"},
         "stock": STOCK, "sales": SALES}


def init(c):
    for statement in SCHEMA:
        c.execute(statement)


def require(ok, message="資料格式不符"):
    if not ok:
        raise ValueError(message)


def text(value, size=100):
    require(isinstance(value, str) and 0 < len(value.strip()) <= size
            and not re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", value))
    return value.strip()


def number(value, minimum=1, maximum=9999):
    require(type(value) is int and minimum <= value <= maximum, "數量或金額超出範圍")
    return value


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", value))
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def today(now):
    return datetime.fromtimestamp(now, timezone(timedelta(hours=8))).date().isoformat()


class Ledger:
    def __init__(self, c, tenant, plan):
        self.c, self.tenant, self.now = c, tenant, int(time.time())
        self.items, self.orders = LIMITS.get(plan, (0, 0))

    def sql(self, query, *args):
        return self.c.execute(query, (self.tenant, *args))

    def one(self, query, key):
        row = self.sql(query, identifier(key)).fetchone()
        require(row is not None, "找不到紀錄")
        return row

    def move(self, item_id, qty, held, cost, kind, source_id):
        updated = self.c.execute("""UPDATE cm_items SET qty=qty+?, reserved=reserved+?
            WHERE tenant=? AND id=? AND qty+? BETWEEN reserved+? AND 999999 AND reserved+?>=0""",
            (qty, held, self.tenant, item_id, qty, held, held))
        require(updated.rowcount == 1, "庫存不足或超出上限")
        self.sql("INSERT INTO cm_movements VALUES(?,?,?,?,?,?,?,?,?)",
                 str(uuid.uuid4()), self.now, item_id, qty, held, cost, kind, source_id)

    def expire(self):
        rows = self.sql("SELECT * FROM cm_orders WHERE tenant=? AND status='reserved' AND expires<=?",
                        self.now).fetchall()
        for row in rows:
            self.move(row["item_id"], 0, -row["qty"], row["cost"], "expired", row["id"])
            self.sql("UPDATE cm_orders SET status='expired' WHERE tenant=? AND id=?", row["id"])

    def add_items(self, items):
        require(isinstance(items, list) and 1 <= len(items) <= 500, "每次可匯入 1 至 500 件貨品")
        require(self.sql("SELECT count(*) FROM cm_items WHERE tenant=?").fetchone()[0] + len(items)
                <= self.items, "貨品數量已達計劃上限")
        for item in items:
            require(isinstance(item, dict))
            sku = text(item.get("sku"), 60).upper()
            require(not self.sql("SELECT 1 FROM cm_items WHERE tenant=? AND sku=?", sku).fetchone(),
                    "貨號重複，請重新核對")
            key = str(uuid.uuid4())
            cost = number(item.get("cost"), 0, 999999999)
            self.sql("INSERT INTO cm_items VALUES(?,?,?,?,?,0,0,?,?)", key, self.now, sku,
                     text(item.get("name")), number(item.get("price"), 1, 999999999), cost)
            self.move(key, number(item.get("qty"), 0, 999999), 0, cost, "opening", key)
        return key

    def purchase(self, p, action):
        if action == "purchase":
            key = str(uuid.uuid4())
            self.one("SELECT id FROM cm_suppliers WHERE tenant=? AND id=?", p.get("supplier_id"))
            self.one("SELECT id FROM cm_items WHERE tenant=? AND id=?", p.get("item_id"))
            eta = text(p.get("eta"), 10)
            try:
                require(date.fromisoformat(eta).isoformat() == eta)
            except ValueError:
                raise ValueError("預計到貨日期不符") from None
            self.sql("INSERT INTO cm_purchases VALUES(?,?,?,?,?,?,?,?,0,'draft')", key, self.now,
                     p["supplier_id"], p["item_id"], number(p.get("qty")), number(p.get("cost"), 0, 999999999), eta)
            return key
        row = self.one("SELECT * FROM cm_purchases WHERE tenant=? AND id=?", p.get("id"))
        key, received, status = row["id"], row["received"], row["status"]
        if action == "issue":
            require(status == "draft", "只可發出草稿")
            status = "issued"
        elif action == "cancel_purchase":
            require(status in ("draft", "issued", "partial"), "採購單已結束")
            status = "cancelled"
        else:
            qty = number(p.get("qty"))
            received += qty
            require(status in ("issued", "partial") and received <= row["qty"], "請核對採購單狀態及收貨數量")
            status = "received" if received == row["qty"] else "partial"
            self.move(row["item_id"], qty, 0, row["cost"], "receive", key)
            self.c.execute("UPDATE cm_items SET cost=? WHERE tenant=? AND id=?",
                           (row["cost"], self.tenant, row["item_id"]))
        self.c.execute("UPDATE cm_purchases SET received=?,status=? WHERE tenant=? AND id=?",
                       (received, status, self.tenant, key))
        return key

    def order(self, p):
        require(self.sql("SELECT count(*) FROM cm_orders WHERE tenant=?").fetchone()[0] < self.orders,
                "訂單數量已達計劃上限")
        item = self.one("SELECT * FROM cm_items WHERE tenant=? AND id=?", p.get("item_id"))
        customer = p.get("customer_id")
        if customer == "":
            customer = None
        if customer is not None:
            self.one("SELECT id FROM cm_customers WHERE tenant=? AND id=?", customer)
        hold = number(p.get("hold_minutes", 0), 0, 10080)
        qty = number(p.get("qty"))
        key = str(uuid.uuid4())
        status = "reserved" if hold else "sold"
        self.move(item["id"], 0 if hold else -qty, qty if hold else 0, item["cost"], status, key)
        self.sql("INSERT INTO cm_orders VALUES(?,?,?,?,?,?,?,?,?,0,0,0,?,?)",
                 key, self.now, item["id"], customer, qty, item["cost"], item["price"], item["price"] * qty,
                 status, self.now + hold * 60 if hold else 0)
        return key

    def settle(self, p, row, action):
        amount = number(p.get("amount"), 1, row["total"])
        method, reference = text(p.get("method"), 80), text(p.get("reference"), 80)
        fingerprint = digest([method.casefold(), reference.casefold()])
        require(not self.sql("SELECT 1 FROM cm_payments WHERE tenant=? AND fingerprint=?", fingerprint).fetchone(),
                "此付款方式及交易編號已記錄")
        if action == "payment":
            require(row["status"] in ("reserved", "sold") and row["paid"] + amount <= row["total"],
                    "請核對訂單狀態及未付金額")
            self.c.execute("UPDATE cm_orders SET paid=paid+? WHERE tenant=? AND id=?",
                           (amount, self.tenant, row["id"]))
        else:
            require(amount <= row["paid"] - row["refunded"], "退款超出已收款項")
            self.c.execute("UPDATE cm_orders SET refunded=refunded+? WHERE tenant=? AND id=?",
                           (amount, self.tenant, row["id"]))
        self.sql("INSERT INTO cm_payments VALUES(?,?,?,?,?,?,?,?,?)", str(uuid.uuid4()), self.now,
                 row["id"], action, amount, method, reference, fingerprint)

    def apply(self, p, action):
        if action in ("item", "import"):
            if action == "import":
                revision = p.get("revision")
                require(type(revision) is int and self.sql(
                    'SELECT revision FROM shops WHERE "user"=?').fetchone()[0] == revision,
                    "舊清單已更新，請重新載入再匯入")
                self.sql("DELETE FROM public_orders WHERE user=?")
            return self.add_items([p] if action == "item" else p.get("items"))
        if action == "supplier":
            key = str(uuid.uuid4())
            self.sql("INSERT INTO cm_suppliers VALUES(?,?,?,?)", key, self.now, text(p.get("name")))
            return key
        if action == "customer":
            require(p.get("consent") is True, "請先取得客戶同意")
            key = str(uuid.uuid4())
            self.sql("INSERT INTO cm_customers VALUES(?,?,?,?,1)", key, self.now, text(p.get("name")))
            return key
        if action == "delete_customer":
            key = self.one("SELECT id FROM cm_customers WHERE tenant=? AND id=?", p.get("id"))["id"]
            self.sql("UPDATE cm_orders SET customer_id=NULL WHERE tenant=? AND customer_id=?", key)
            self.sql("DELETE FROM cm_customers WHERE tenant=? AND id=?", key)
            return key
        if action in ("purchase", "cancel_purchase", "issue", "receive"):
            return self.purchase(p, action)
        if action == "order":
            return self.order(p)
        row = self.one("SELECT * FROM cm_orders WHERE tenant=? AND id=?", p.get("id"))
        key = row["id"]
        if action in ("confirm", "cancel"):
            require(row["status"] == "reserved", "訂單已結束或預留已逾時")
            status = "sold" if action == "confirm" else "cancelled"
            self.move(row["item_id"], -row["qty"] if status == "sold" else 0,
                      -row["qty"], row["cost"], status, key)
            self.c.execute("UPDATE cm_orders SET status=? WHERE tenant=? AND id=?", (status, self.tenant, key))
        elif action in ("payment", "refund"):
            self.settle(p, row, action)
        elif action in ("return", "exchange"):
            qty = number(p.get("qty"))
            require(row["status"] == "sold" and row["returned"] + qty <= row["qty"], "退貨數量超出可退範圍")
            require(type(p.get("restock")) is bool)
            self.move(row["item_id"], qty if p["restock"] else 0, 0, row["cost"], action, key)
            self.c.execute("UPDATE cm_orders SET returned=returned+? WHERE tenant=? AND id=?",
                           (qty, self.tenant, key))
            if action == "exchange":
                require(p.get("item_id") != row["item_id"], "請選擇其他貨品")
                return self.order({"item_id": p.get("item_id"), "qty": qty, "customer_id": row["customer_id"]})
        else:
            raise ValueError("不支援此操作")
        return key

    def state(self, role):
        def rows(query):
            return [dict(row) for row in self.sql(query)]
        result = dict(role=role, items=rows("SELECT * FROM cm_items WHERE tenant=? ORDER BY sku"),
                      suppliers=[], purchases=[], movements=[], customers=[], orders=[], payments=[], report={})
        if role != "sales":
            result.update(suppliers=rows("SELECT * FROM cm_suppliers WHERE tenant=? ORDER BY name"),
                          purchases=rows("SELECT * FROM cm_purchases WHERE tenant=? ORDER BY created DESC,id"),
                          movements=rows("SELECT * FROM cm_movements WHERE tenant=? ORDER BY created DESC,id"))
        if role != "stock":
            result.update(customers=rows("SELECT * FROM cm_customers WHERE tenant=? ORDER BY name"),
                          orders=rows("SELECT * FROM cm_orders WHERE tenant=? ORDER BY created DESC,id"),
                          payments=rows("""SELECT id,created,order_id,kind,amount,method,reference
                                           FROM cm_payments WHERE tenant=? ORDER BY created DESC,id"""))
        for records in result.values():
            if isinstance(records, list):
                for record in records:
                    record.pop("tenant", None)
                    if role == "sales":
                        record.pop("cost", None)
        if role == "owner":
            sold = [o for o in result["orders"] if o["status"] == "sold"]
            sales = sum(o["total"] - o["refunded"] for o in sold)
            cost = sum(o["cost"] * o["qty"] for o in sold) - sum(
                m["qty"] * m["cost"] for m in result["movements"] if m["kind"] in ("return", "exchange"))
            result["report"] = dict(
                sales=sales, cost=cost, margin=sales - cost,
                cash=sum(o["paid"] - o["refunded"] for o in result["orders"]),
                procurement=sum(po["received"] * po["cost"] for po in result["purchases"]),
                low_stock=sum(i["qty"] - i["reserved"] <= 3 for i in result["items"]),
                late=sum(po["status"] in ("issued", "partial") and po["eta"] < today(self.now)
                         for po in result["purchases"]))
        return result


def handle(c, user, actor, role, plan, method, p):
    require(role in ROLES, "權限不足")
    ledger = Ledger(c, user, plan)
    if method == "GET":
        ledger.expire()
        return ledger.state(role)
    require(method == "POST" and isinstance(p, dict))
    action = text(p.get("action"), 30)
    require(action in ROLES[role], "權限不足")
    op = identifier(p.get("op"))
    fingerprint = digest([actor, p])
    prior = ledger.sql("SELECT fingerprint,result FROM cm_receipts WHERE tenant=? AND id=?", op).fetchone()
    if prior:
        require(prior["fingerprint"] == fingerprint, "操作編號已用於其他請求")
        return {"ok": True, "id": prior["result"]}
    ledger.expire()
    key = ledger.apply(p, action)
    ledger.sql("INSERT INTO cm_receipts VALUES(?,?,?,?,?,?,?)", op, ledger.now, actor, action, fingerprint, key)
    return {"ok": True, "id": key}
