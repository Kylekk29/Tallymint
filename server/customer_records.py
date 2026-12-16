"""Shop-local CRM records; never infer identity from order contact snapshots."""
import re

IDENT = re.compile(r"[A-Za-z0-9_-]{1,80}")
FIELDS = {"id", "shopId", "name", "instagram", "phone", "email", "note", "createdAt", "updatedAt", "archived"}
OPTIONAL_FIELDS = {"shippingName", "shippingAddress", "tags"}
MAX_TIME = 253402300799999


def _text(value, maximum, required=False):
    return (isinstance(value, str) and len(value) <= maximum
            and value == value.strip() and (not required or bool(value))
            and not re.search(r"[\x00-\x1f\x7f-\x9f]", value))


def records(data):
    rows = data.get("customers", [])
    if not isinstance(rows, list) or len(rows) > 10000:
        return None
    out = {}
    for row in rows:
        if not isinstance(row, dict) or not FIELDS <= set(row) <= FIELDS | OPTIONAL_FIELDS:
            return None
        tags = row.get("tags", [])
        if (not isinstance(tags, list) or len(tags)>10
                or any(not _text(t,24,True) or "," in t or "，" in t for t in tags)
                or len({t.casefold() for t in tags})!=len(tags)):
            return None
        key = row["id"]
        if not isinstance(key, str) or not IDENT.fullmatch(key) or key in out or row["shopId"] != data.get("id"):
            return None
        if not all(_text(row[k], n, k == "name") for k, n in
                   (("name", 80), ("instagram", 80), ("phone", 24), ("email", 254), ("note", 500))):
            return None
        if not all(_text(row.get(k, ""), n) for k, n in (("shippingName", 80), ("shippingAddress", 240))):
            return None
        if row["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", row["email"]):
            return None
        if row["phone"] and not re.fullmatch(r"\+?[\d() -]{8,24}", row["phone"]):
            return None
        if type(row["archived"]) is not bool:
            return None
        if not all(type(row[k]) is int and 0 <= row[k] <= MAX_TIME for k in ("createdAt", "updatedAt")):
            return None
        if row["createdAt"] > row["updatedAt"]:
            return None
        out[key] = row
    return out


def valid_change(previous, data, now_ms, enabled):
    old, current = records(previous), records(data)
    if old is None or current is None or not old.keys() <= current.keys():
        return False
    if not enabled and old != current:
        return False
    pending_customers = {o.get("customerId") for o in data["orders"]
                         if o.get("customerId") is not None and o.get("state") in ("hold", "unpaid", "paid")}
    for key, row in current.items():
        before = old.get(key)
        if before and not before["archived"] and row["archived"] and key in pending_customers:
            return False
    for key, row in current.items():
        before = old.get(key)
        if before == row:
            continue
        if row["updatedAt"] > now_ms + 300000:
            return False
        if before and not (OPTIONAL_FIELDS & before.keys()) <= row.keys():
            return False
        if before and (row["createdAt"] != before["createdAt"] or row["updatedAt"] < before["updatedAt"]):
            return False
    old_orders = {o["id"]: o for o in previous["orders"]}
    promoted = set()
    for order in data["orders"]:
        prior = old_orders.get(order["id"])
        customer = order.get("customerId")
        if prior:
            if customer != prior.get("customerId"):
                if customer is None and order["customer"] == "已刪除" and order["state"] not in ("hold", "unpaid", "paid"):
                    continue
                # Explicitly promote a single historical order to a new shop-local
                # profile. Never reassign an existing link or infer same-name matches.
                row = current.get(customer)
                if (not enabled or prior.get("customerId") is not None
                        or prior["customer"] == "已刪除" or order["customer"] != prior["customer"]
                        or not row or row["archived"] or customer in old or customer in promoted):
                    return False
                promoted.add(customer)
        elif customer is not None:
            row = current.get(customer)
            if not enabled or not row or row["archived"] or row["name"] != order["customer"]:
                return False
    return True
