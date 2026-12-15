"""Pure pricing rules for the upcoming gated merchant discount workflow.

Amounts are integer HKD cents. Percentage discounts use basis points (100 =
1%). Order discounts apply to merchandise after unit-price overrides, not
shipping. This module deliberately does not mutate orders or cash records.
"""
import re

MAX_MONEY = 99_999_999_999
LINE_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")


def _amount(value, minimum=0, maximum=MAX_MONEY):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("invalid amount or quantity")
    return value


def quote(lines, fee=0, mode="none", value=0, overrides=None):
    """Return original/actual prices, allocated discounts and net line totals.

    Each line must contain a unique stable id, catalogue price and quantity.
    Allocate whole cents by largest remainder; ties use ascending line ID.
    The returned snapshot is independent of line input order for allocation.
    No fully zero-value order is allowed by the current order lifecycle.
    """
    fee = _amount(fee)
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict) or not isinstance(lines, list) or not lines:
        raise ValueError("invalid lines or overrides")
    result = []
    seen = set()
    for line in lines:
        if not isinstance(line, dict):
            raise ValueError("invalid line")
        key = line.get("id")
        if not isinstance(key, str) or not LINE_ID.fullmatch(key) or key in seen:
            raise ValueError("invalid or duplicate line id")
        seen.add(key)
        qty = _amount(line.get("qty"), 1, 9999)
        original = _amount(line.get("price"), 1)
        unit = _amount(overrides.get(key, original))
        result.append(dict(id=key, qty=qty, originalPrice=original, unitPrice=unit,
                           gross=qty * unit, discount=0, net=qty * unit))
    if not overrides.keys() <= seen:
        raise ValueError("unknown override line")
    subtotal = _amount(sum(row["gross"] for row in result))
    original_subtotal = _amount(sum(row["qty"] * row["originalPrice"] for row in result))
    if mode == "none":
        _amount(value, 0, 0)
        discount = 0
    elif mode == "fixed":
        discount = _amount(value, 0, subtotal)
    elif mode == "percent":
        _amount(value, 0, 10000)
        discount = (subtotal * value + 5000) // 10000
    else:
        raise ValueError("unknown discount mode")
    total = _amount(subtotal - discount + fee, 1)
    if discount:
        remainders = []
        for row in result:
            amount, remainder = divmod(row["gross"] * discount, subtotal)
            row["discount"] = amount
            remainders.append((remainder, row))
        remaining = discount - sum(row["discount"] for row in result)
        for _, row in sorted(remainders, key=lambda entry: (-entry[0], entry[1]["id"]))[:remaining]:
            row["discount"] += 1
        for row in result:
            row["net"] -= row["discount"]
    return dict(originalSubtotal=original_subtotal, subtotal=subtotal, fee=fee,
                mode=mode, value=value, discount=discount, total=total, lines=result)


def returned_value(net, qty, already_returned, additional):
    """Merchandise value for additional returned units, excluding shipping.

    The cumulative floor rule allocates exactly the original net line value
    over all units without rounding drift. A caller must independently verify
    actual delivery, refund eligibility, payments and stock history.
    """
    net = _amount(net)
    qty = _amount(qty, 1, 9999)
    already_returned = _amount(already_returned, 0, qty)
    additional = _amount(additional, 1, qty - already_returned)
    return net * (already_returned + additional) // qty - net * already_returned // qty


def quote_cart(data, request):
    """Price a bounded cart from the authenticated shop's catalogue, not client prices.

    This is a preview, not a stock reservation or permission to commit an order.
    The caller must separately check revision, authorization and stock on write.
    """
    if not isinstance(request, dict) or set(request) != {"lines", "fee", "mode", "value", "overrides"}:
        raise ValueError("invalid quote request")
    cart = request["lines"]
    if not isinstance(cart, list) or not 1 <= len(cart) <= 500:
        raise ValueError("invalid cart size")
    if not isinstance(request["overrides"], dict):
        raise ValueError("invalid overrides")
    catalogue = {item["id"]: item for item in data["items"]}
    lines = []
    for row in cart:
        if not isinstance(row, dict) or set(row) != {"id", "qty"}:
            raise ValueError("invalid cart line")
        key = row["id"]
        if not isinstance(key, str) or not LINE_ID.fullmatch(key) or key not in catalogue:
            raise ValueError("invalid cart item")
        if catalogue[key].get("archived", False):
            raise ValueError("archived cart item")
        lines.append(dict(id=key, qty=row["qty"], price=catalogue[key]["price"]))
    return quote(lines, request["fee"], request["mode"], request["value"], request["overrides"])


def pricing_snapshot(lines, fee, mode, value, overrides, reason):
    """Versioned, immutable calculation from catalogue line snapshots."""
    if (not isinstance(reason, str) or not 1 <= len(reason) <= 160 or reason != reason.strip()
            or re.search(r"[\x00-\x1f\x7f-\x9f]", reason)):
        raise ValueError("invalid pricing reason")
    if not isinstance(overrides, dict):
        raise ValueError("invalid overrides")
    result = quote(lines, fee, mode, value, overrides)
    if not result["discount"] and all(row["unitPrice"] == row["originalPrice"] for row in result["lines"]):
        raise ValueError("no price adjustment")
    return dict(result, version=1, reason=reason, overrides=dict(overrides))


def valid_pricing_snapshot(order):
    """Check all derived values and types; never trust the submitted total."""
    import json
    try:
        stored = order["pricing"]
        if not isinstance(stored, dict):
            return False
        expected = pricing_snapshot(order["lines"], order["fee"], stored["mode"], stored["value"],
                                    stored["overrides"], stored["reason"])
        # Python bool equals int; canonical JSON comparison also checks types.
        return (type(order["total"]) is int and order["total"] == expected["total"]
                and json.dumps(stored, sort_keys=True, allow_nan=False) == json.dumps(expected, sort_keys=True))
    except (KeyError, TypeError, ValueError):
        return False
