"""Version 1 payment ledger using the existing immutable cashbook rows.

No synthetic history. An existing unpaid order may opt in on its first
receipt, only if it has no linked cash history. Each locked write appends
at most one event per order. All amounts are integer HKD cents.
"""
import re

MAX_MONEY = 99_999_999_999


def valid_event(row):
    kind = row.get("paymentEvent")
    amount = row.get("amount")
    ref = row.get("reference")
    if kind == "reversal":
        return (type(amount) is int and -MAX_MONEY <= amount < 0 and ref == ""
                and type(row.get("at")) is int and bool(row.get("order"))
                and all(isinstance(row.get(k),str) and row[k].strip()==row[k] and 0<len(row[k])<=size
                        and not re.search(r"[\x00-\x1f\x7f-\x9f]",row[k])
                        for k,size in (("reverses",80),("actor",128),("reason",120))))
    if "reverses" in row:return False
    return (kind in ("payment", "refund") and type(amount) is int
            and 0 < abs(amount) <= MAX_MONEY and (amount > 0) == (kind == "payment")
            and isinstance(ref, str) and len(ref) <= 120 and ref == ref.strip()
            and not re.search(r"[\x00-\x1f\x7f-\x9f]", ref)
            and bool(row.get("order")) and type(row.get("at")) is int)


def summary(order, rows):
    reversed_ids={r["reverses"] for r in rows if r.get("paymentEvent")=="reversal"}
    rows=[r for r in rows if r.get("id") not in reversed_ids and r.get("paymentEvent")!="reversal"]
    received = sum(row["amount"] for row in rows if row["amount"] > 0)
    refunded = -sum(row["amount"] for row in rows if row["amount"] < 0)
    net = received - refunded
    return dict(received=received, refunded=refunded, net=net,
                due=order["total"] - received if order["state"] == "unpaid" else 0)


def valid_history(order, rows):
    if not rows or not all(valid_event(row) for row in rows):
        return False
    originals={r.get("id"):r for r in rows if r["paymentEvent"]=="payment"}
    seen=set()
    for entry in rows:
        if entry["paymentEvent"]!="reversal":continue
        key=entry["reverses"]
        target=originals.get(key)
        if (not target or key in seen or target["amount"]!=-entry["amount"]
                or entry["at"]<target["at"] or any(entry.get(k)!=target.get(k) for k in ("method","methodId","order"))):
            return False
        seen.add(key)
    refs = [(row["method"], row["paymentEvent"], row["reference"]) for row in rows if row["reference"]]
    if len(refs) != len(set(refs)):
        return False
    s = summary(order, rows)
    got, returned, total = s["received"], s["refunded"], order["total"]
    if not 0 <= got <= total or not 0 <= returned <= got:
        return False
    state = order["state"]
    if state == "unpaid":
        return got < total and not returned
    if state == "paid":
        return got == total and not returned
    if state == "sent":
        return got == total and returned < got
    if state == "refunded":
        return got == total and returned == got
    if state == "cancelled":
        return got < total and returned == got
    return False


def valid_change(old, order, previous, added, enabled):
    """Enforce payment order independently of inventory transitions."""
    if old is None:
        return False
    if old.get("paymentVersion") != 1:
        if not enabled or old["state"] != "unpaid" or previous or len(added) != 1:
            return False
    if len(added) > 1:
        return False
    if not valid_history(order, previous + added):
        return False
    before, after = old["state"], order["state"]
    if not added:
        return (before == after or (before, after) == ("paid", "sent")
                or ((before,after)==("unpaid","cancelled") and summary(order,previous)["received"]==0))
    row = added[0]
    if row["paymentEvent"] == "reversal":
        return (old.get("paymentVersion")==1 and before in ("paid","unpaid") and after=="unpaid"
                and not old.get("preorderBatchId") and order==dict(old,state="unpaid"))
    if row["paymentEvent"] == "payment":
        return before == "unpaid" and after in ("unpaid", "paid")
    # Refunds before delivery must cancel the entire outstanding transaction;
    # after delivery a partial refund does not alter fulfillment or stock.
    return ((before == "unpaid" and after == "cancelled")
            or (before == "paid" and after == "refunded")
            or (before == "sent" and after in ("sent", "refunded")))
