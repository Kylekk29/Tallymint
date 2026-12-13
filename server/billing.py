"""Stripe checkout, subscription mapping and webhook processing."""

import hashlib
import hmac
import json
import os
import re
import urllib.parse
import urllib.request

try:
    from . import database, settings
except ImportError:
    import database, settings


def stripe_enabled():
    return os.environ.get("TALLY_ENABLE_STRIPE", "0") == "1"


def stripe_request(path, params):
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise RuntimeError("Stripe 尚未設定")
    if not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9_/-]+", path):
        raise ValueError("Invalid Stripe API path")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/" + path,
        data=urllib.parse.urlencode(params).encode(),
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())  # nosec B310 - fixed HTTPS Stripe host and allowlisted relative API path


def plan_for_price(price):
    return next(
        (
            p
            for p in settings.PLANS
            if os.environ.get("STRIPE_PRICE_" + p.upper()) == price
        ),
        "free",
    )


def stripe_delete(path):
    key = os.environ.get("STRIPE_SECRET_KEY", "")
    if not key:
        raise RuntimeError("Stripe 尚未設定，請先取消訂閱")
    if not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9_/-]+", path):
        raise ValueError("Invalid Stripe API path")
    req = urllib.request.Request(
        "https://api.stripe.com/v1/" + path,
        headers={"Authorization": "Bearer " + key},
        method="DELETE",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())  # nosec B310 - fixed HTTPS Stripe host and allowlisted relative API path


def stripe_webhook(e, start, send):
    raw = e["wsgi.input"].read(10_000_001)
    secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
    if len(raw) > 10_000_000 or not secret:
        return send("503 Service Unavailable", {"error": "webhook not configured"})
    parts = {}
    for x in e.get("HTTP_STRIPE_SIGNATURE", "").split(","):
        if "=" in x:
            k, v = x.split("=", 1)
            parts.setdefault(k, []).append(v)
    ts = (parts.get("t") or [""])[0]
    if not ts.isdigit() or abs(database.now() - int(ts)) > 300:
        return send("400 Bad Request", {"error": "invalid webhook timestamp"})
    expected = hmac.new(
        secret.encode(), ts.encode() + b"." + raw, hashlib.sha256
    ).hexdigest()
    if not any(hmac.compare_digest(expected, x) for x in parts.get("v1", [])):
        return send("400 Bad Request", {"error": "invalid webhook signature"})
    event = json.loads(raw)
    eid = event.get("id")
    if not eid:
        return send("400 Bad Request", {"error": "invalid event"})
    obj = event.get("data", {}).get("object", {})
    typ = event.get("type", "")
    with database.db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM webhook_events WHERE id=?", (eid,)).fetchone():
            c.commit()
            return send("200 OK", {"received": True})
        if typ == "checkout.session.completed":
            u = obj.get("client_reference_id") or obj.get("metadata", {}).get(
                "shop_user"
            )
            plan = obj.get("metadata", {}).get("plan", "starter")
            if u and plan in settings.PLANS:
                c.execute(
                    "UPDATE shops SET stripe_customer=?,stripe_subscription=?,plan=?,status='active' WHERE user=?",
                    (obj.get("customer") or "", obj.get("subscription") or "", plan, u),
                )
                database.audit(c, "stripe.checkout.completed", u, f"plan={plan}")
        elif typ in (
            "customer.subscription.created",
            "customer.subscription.updated",
            "customer.subscription.deleted",
        ):
            u = obj.get("metadata", {}).get("shop_user")
            sub = obj.get("id", "")
            status = obj.get("status", "canceled")
            price = (
                ((obj.get("items") or {}).get("data") or [{}])[0].get("price") or {}
            ).get("id", "")
            plan = plan_for_price(price)
            until = int(obj.get("current_period_end") or database.now())
            if plan == "free":
                status = "past_due"
            if u:
                c.execute(
                    "UPDATE shops SET stripe_customer=?,stripe_subscription=?,plan=?,status=?,until=? WHERE user=?",
                    (obj.get("customer") or "", sub, plan, status, until, u),
                )
                database.audit(
                    c, "stripe.subscription.updated", u, f"plan={plan}; status={status}"
                )
            elif sub:
                c.execute(
                    "UPDATE shops SET plan=?,status=?,until=? WHERE stripe_subscription=?",
                    (plan, status, until, sub),
                )
                owner = c.execute(
                    "SELECT user FROM shops WHERE stripe_subscription=?", (sub,)
                ).fetchone()
                if owner:
                    database.audit(
                        c,
                        "stripe.subscription.updated",
                        owner["user"],
                        f"plan={plan}; status={status}",
                    )
        elif typ == "invoice.payment_failed":
            sub = obj.get("subscription") or (
                (obj.get("parent") or {}).get("subscription_details") or {}
            ).get("subscription")
            if sub:
                c.execute(
                    "UPDATE shops SET status='past_due' WHERE stripe_subscription=?",
                    (sub,),
                )
                owner = c.execute(
                    "SELECT user FROM shops WHERE stripe_subscription=?", (sub,)
                ).fetchone()
                if owner:
                    database.audit(
                        c,
                        "stripe.invoice.payment_failed",
                        owner["user"],
                        "status=past_due",
                    )
        elif typ == "invoice.paid":
            sub = obj.get("subscription") or (
                (obj.get("parent") or {}).get("subscription_details") or {}
            ).get("subscription")
            if sub:
                c.execute(
                    "UPDATE shops SET status='active' WHERE stripe_subscription=?",
                    (sub,),
                )
                owner = c.execute(
                    "SELECT user FROM shops WHERE stripe_subscription=?", (sub,)
                ).fetchone()
                if owner:
                    database.audit(
                        c, "stripe.invoice.paid", owner["user"], "status=active"
                    )
        c.execute("INSERT INTO webhook_events VALUES(?,?)", (eid, database.now()))
        c.execute(
            "DELETE FROM webhook_events WHERE created<?",
            (database.now() - 180 * 86400,),
        )
        c.commit()
    return send("200 OK", {"received": True})
