"""One SKU per preorder batch; physical stock changes only on recorded arrival."""
from collections import defaultdict
import re

ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
FIELDS = {"id", "name", "itemId", "opensAt", "closesAt", "expectedAt", "capacity", "received", "completed"}
MAX_TIME = 253402300799999
PENDING = {"unpaid", "paid"}


def records(data, items):
    rows = data.get("preorderBatches", [])
    if not isinstance(rows, list) or len(rows) > 5000:
        return None
    out = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            return None
        key, item = row["id"], row["itemId"]
        if not isinstance(key, str) or not ID.fullmatch(key) or key in out or not isinstance(item, str) or item not in items:
            return None
        name = row["name"]
        if not isinstance(name, str) or not 1 <= len(name) <= 80 or name != name.strip() or re.search(r"[\x00-\x1f\x7f-\x9f]", name):
            return None
        if not all(type(row[k]) is int and 0 <= row[k] <= MAX_TIME for k in ("opensAt", "closesAt", "expectedAt")):
            return None
        if not row["opensAt"] < row["closesAt"] <= row["expectedAt"]:
            return None
        if type(row["capacity"]) is not int or not 1 <= row["capacity"] <= 999999:
            return None
        if type(row["received"]) is not int or not 0 <= row["received"] <= row["capacity"] or type(row["completed"]) is not bool:
            return None
        out[key] = row
    return out


def quantities(data, batches):
    """Return allocated, booked and remaining arrived reserve by batch; or None."""
    allocated, booked, pending = defaultdict(int), defaultdict(int), defaultdict(int)
    for order in data["orders"]:
        if order.get("kind") != "preorder":
            if "preorderBatchId" in order or "preorderAllocated" in order:
                return None
            continue
        key = order.get("preorderBatchId")
        if not isinstance(key, str) or key not in batches or len(order["lines"]) != 1:
            return None
        batch, line = batches[key], order["lines"][0]
        qty, allocation = line["qty"], order.get("preorderAllocated")
        if line["id"] != batch["itemId"] or type(allocation) is not int or not 0 <= allocation <= qty:
            return None
        if order["state"] == "sent" and allocation != qty:
            return None
        if order["state"] in PENDING:
            pending[key] += 1
        if order["state"] != "cancelled":
            booked[key] += qty
        allocated[key] += allocation  # historical allocation is never silently reused
    reserves = defaultdict(int)
    for key, batch in batches.items():
        if allocated[key] > batch["received"] or booked[key] > batch["capacity"] or (batch["completed"] and pending[key]):
            return None
        if not batch["completed"]:
            reserves[batch["itemId"]] += batch["received"] - allocated[key]
    return allocated, booked, reserves


def valid_change(previous, data, now_ms, enabled):
    old_items = {i["id"]: i for i in previous["items"]}
    items = {i["id"]: i for i in data["items"]}
    old, current = records(previous, old_items), records(data, items)
    if old is None or current is None or not old.keys() <= current.keys():
        return False
    if not enabled and old != current:
        return False
    for key, row in current.items():
        prior = old.get(key)
        if prior is None:
            if row["itemId"] not in old_items or items[row["itemId"]].get("archived", False) or row["received"] or row["completed"] or row["closesAt"] <= now_ms:
                return False
        elif row != prior:
            if prior["completed"] or any(row[k] != prior[k] for k in ("itemId", "opensAt", "closesAt", "capacity")) or row["received"] < prior["received"]:
                return False
            if row["completed"] and (row["received"] != prior["received"] or now_ms < row["closesAt"]):
                return False
    old_orders = {o["id"]: o for o in previous["orders"]}
    for order in data["orders"]:
        prior = old_orders.get(order["id"])
        if order.get("kind") != "preorder":
            continue
        key = order["preorderBatchId"]
        batch = current[key]
        allocation = order["preorderAllocated"]
        if prior is None:
            if not enabled or key not in old or batch["completed"] or not batch["opensAt"] <= now_ms < batch["closesAt"]:
                return False
            if order["state"] != "unpaid" or allocation:
                return False
            if any(order["lines"][0].get(k) != old_items[batch["itemId"]].get(k) for k in ("sku","name","color","size","specs","price","cost")):
                return False
        else:
            if prior.get("preorderBatchId") != key or allocation < prior.get("preorderAllocated", 0):
                return False
            if allocation != prior["preorderAllocated"] and (not enabled or prior["state"] not in PENDING or order["state"] != prior["state"]):
                return False
            if order["state"] == "sent" and prior["preorderAllocated"] != order["lines"][0]["qty"]:
                return False
    return True


def arrivals(previous, data):
    """Stock delta requirements; a single write cannot receive two batches of one SKU."""
    old = {row["id"]: row for row in previous.get("preorderBatches", [])}
    required = {}
    for row in data.get("preorderBatches", []):
        prior = old.get(row["id"])
        delta = row["received"] - (prior["received"] if prior else 0)
        if delta:
            if delta < 0 or row["itemId"] in required:
                return None
            required[row["itemId"]] = (delta, "預訂到貨 " + row["id"])
    return required
