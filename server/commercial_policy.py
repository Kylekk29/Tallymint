"""Versioned commercial policy (trial, plans, prices, payment methods) stored in the database.

Existing shops keep their stored `until`. Only new public signups use the
active policy's trial_days. Approved commercial terms live in a versioned row
so admin changes never rewrite history or alter older saved deadlines.
"""

import hashlib
import json

PLAN_NAMES = ("trial", "pro", "max", "ultra")
PAID_PLANS = ("pro", "max")
PAYMENT_METHODS = ("FPS", "ALIPAYHK", "BANK")
DEFAULT_POLICY = {
    "trial_days": 14,
    "legacy_trial_days": 60,
    "standard_price_minor": 2900,
    "currency": "HKD",
    "pricing_approved": False,
    "coupon_cycles_approved": False,
    "trial_activation": "registration",
    "activation_deadline_days": None,
    "read_only_after_expiry": True,
    "retention_days": 90,
    "backup_retention_days": 30,
    "read_only_grace_days": 0,
    "month_definition": "31_days",
    "allow_cross_plan_redeem": False,
    "plans": {
        "trial": {
            "name": "Trial",
            "products": 30,
            "price_minor": 0,
            "contact_sales": False,
        },
        "pro": {
            "name": "Pro",
            "products": 300,
            "price_minor": 2900,
            "contact_sales": False,
        },
        "max": {
            "name": "Max",
            "products": 500,
            "price_minor": 5900,
            "contact_sales": False,
        },
        "ultra": {
            "name": "Ultra",
            "products": None,
            "price_minor": None,
            "contact_sales": True,
        },
    },
    "plan_prices": {"pro": 2900, "max": 5900},
    "billing_period_days": 31,
    "billing_quote_ttl_seconds": 900,
    "payment_instructions": "",
    "payment_methods": {
        "FPS": {"enabled": True, "label": "轉數快 FPS", "ref": "", "qr": ""},
        "ALIPAYHK": {"enabled": True, "label": "AlipayHK", "ref": "", "qr": ""},
    },
}
DEFAULT_VERSION = "2026-12-15.2"
DDL = """
CREATE TABLE IF NOT EXISTS commercial_policy_versions(
 version TEXT PRIMARY KEY,
 created INTEGER NOT NULL,
 activated_by TEXT NOT NULL,
 policy TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS commercial_policy_state(
 id INTEGER PRIMARY KEY CHECK(id=1),
 version TEXT NOT NULL REFERENCES commercial_policy_versions(version),
 updated INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS trial_records(
 user TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE,
 started INTEGER NOT NULL,
 until INTEGER NOT NULL,
 policy_version TEXT NOT NULL,
 source TEXT NOT NULL,
 created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS shop_entitlement_snapshots(
 user TEXT PRIMARY KEY,
 plan TEXT NOT NULL,
 items_limit INTEGER NOT NULL,
 orders_limit INTEGER NOT NULL,
 updated INTEGER NOT NULL
);
"""


def _clean_text(value, limit, allow_newline=False):
    if not isinstance(value, str) or len(value) > limit:
        return False
    return not any(ord(ch) < 32 and not (allow_newline and ch == "\n") for ch in value)


def _validate_payment_methods(methods):
    if not isinstance(methods, dict):
        raise ValueError("invalid payment methods")
    if any(key not in PAYMENT_METHODS for key in methods):
        raise ValueError("invalid payment method")
    cleaned = {}
    for key, value in methods.items():
        if not isinstance(value, dict):
            raise ValueError("invalid payment method")
        enabled = value.get("enabled", False)
        if type(enabled) is not bool:
            raise ValueError("invalid payment method flag")
        label = value.get("label", "")
        ref = value.get("ref", "")
        qr = value.get("qr", "")
        if (
            not _clean_text(label, 60)
            or not _clean_text(ref, 200)
            or not isinstance(qr, str)
        ):
            raise ValueError("invalid payment method text")
        if qr and (
            len(qr) > 400_000
            or not qr.startswith(
                (
                    "data:image/png;base64,",
                    "data:image/jpeg;base64,",
                    "data:image/webp;base64,",
                )
            )
        ):
            raise ValueError("invalid payment QR")
        cleaned[key] = {
            "enabled": enabled,
            "label": label.strip(),
            "ref": ref.strip(),
            "qr": qr,
        }
    return cleaned


def _validate(policy):
    if not isinstance(policy, dict):
        raise ValueError("invalid policy")
    trial = policy.get("trial_days")
    if type(trial) is not int or not 1 <= trial <= 365:
        raise ValueError("invalid trial days")
    price = policy.get("standard_price_minor")
    if type(price) is not int or not 0 <= price <= 10_000_000:
        raise ValueError("invalid price")
    if policy.get("currency") != "HKD":
        raise ValueError("invalid currency")
    for key in (
        "pricing_approved",
        "read_only_after_expiry",
        "allow_cross_plan_redeem",
    ):
        if type(policy.get(key)) is not bool:
            raise ValueError("invalid flag")
    for key, low, high in (
        ("retention_days", 0, 3650),
        ("backup_retention_days", 0, 3650),
        ("read_only_grace_days", 0, 3650),
    ):
        value = policy.get(key)
        if type(value) is not int or not low <= value <= high:
            raise ValueError("invalid retention")
    if policy.get("trial_activation") != "registration":
        raise ValueError("invalid trial activation")
    deadline = policy.get("activation_deadline_days")
    if deadline is not None and (
        type(deadline) is not int or not 0 <= deadline <= 3650
    ):
        raise ValueError("invalid activation deadline")
    month = policy.get("month_definition")
    if not _clean_text(month, 40) or not month:
        raise ValueError("invalid month definition")
    plans = policy.get("plans")
    if not isinstance(plans, dict) or set(plans) != set(PLAN_NAMES):
        raise ValueError("invalid plans")
    prices = {}
    for key in PLAN_NAMES:
        row = plans[key]
        if not isinstance(row, dict):
            raise ValueError("invalid plan")
        name = row.get("name")
        if not isinstance(name, str) or not _clean_text(name, 40) or not name.strip():
            raise ValueError("invalid plan name")
        products = row.get("products")
        contact = row.get("contact_sales")
        plan_price = row.get("price_minor")
        if type(contact) is not bool:
            raise ValueError("invalid contact sales flag")
        if key == "ultra":
            if not contact or products is not None or plan_price is not None:
                raise ValueError("ultra must be unlimited contact sales")
        else:
            if contact or type(products) is not int or not 1 <= products <= 1_000_000:
                raise ValueError("invalid plan products")
            if type(plan_price) is not int or not 0 <= plan_price <= 10_000_000:
                raise ValueError("invalid plan price")
            if key == "trial" and plan_price != 0:
                raise ValueError("trial must be free")
            if key in PAID_PLANS and plan_price <= 0:
                raise ValueError("paid plan needs price")
            if plan_price > 0:
                prices[key] = plan_price
    plan_prices = policy.get("plan_prices")
    if not isinstance(plan_prices, dict) or any(
        k not in PAID_PLANS or type(v) is not int or not 0 <= v <= 10_000_000
        for k, v in plan_prices.items()
    ):
        raise ValueError("invalid plan prices")
    if (
        plans["ultra"].get("contact_sales") is not True
        or plans["ultra"].get("price_minor") is not None
    ):
        raise ValueError("ultra must be contact sales")
    if plan_prices != prices:
        raise ValueError("plan prices must match plans")
    period = policy.get("billing_period_days", 31)
    if type(period) is not int or not 1 <= period <= 3660:
        raise ValueError("invalid billing period")
    ttl = policy.get("billing_quote_ttl_seconds", 900)
    if type(ttl) is not int or not 60 <= ttl <= 86400:
        raise ValueError("invalid quote ttl")
    instructions = policy.get("payment_instructions", "")
    if not _clean_text(instructions, 500, True):
        raise ValueError("invalid payment instructions")
    if type(policy.get("coupon_cycles_approved", False)) is not bool:
        raise ValueError("invalid coupon cycle approval")
    _validate_payment_methods(policy.get("payment_methods", {}))
    return policy


def migrate(c):
    for statement in DDL.split(";"):
        if statement.strip():
            c.execute(statement)
    existing = c.execute(
        "SELECT version FROM commercial_policy_versions WHERE version=?",
        (DEFAULT_VERSION,),
    ).fetchone()
    if not existing:
        c.execute(
            "INSERT INTO commercial_policy_versions(version,created,activated_by,policy) VALUES(?,?,?,?)",
            (
                DEFAULT_VERSION,
                0,
                "system-seed",
                json.dumps(DEFAULT_POLICY, sort_keys=True),
            ),
        )
    state = c.execute(
        "SELECT version FROM commercial_policy_state WHERE id=1"
    ).fetchone()
    if not state:
        c.execute(
            "INSERT INTO commercial_policy_state(id,version,updated) VALUES(1,?,?)",
            (DEFAULT_VERSION, 0),
        )
    elif state["version"] != DEFAULT_VERSION:
        current = c.execute(
            "SELECT activated_by FROM commercial_policy_versions WHERE version=?",
            (state["version"],),
        ).fetchone()
        if current and current["activated_by"] == "system-seed":
            c.execute(
                "UPDATE commercial_policy_state SET version=?,updated=? WHERE id=1",
                (DEFAULT_VERSION, 0),
            )


def record_trial(c, user, started, until, version, source):
    c.execute(
        """INSERT INTO trial_records(user,started,until,policy_version,source,created)
        VALUES(?,?,?,?,?,?) ON CONFLICT(user) DO UPDATE SET until=excluded.until,
        policy_version=excluded.policy_version,source=excluded.source""",
        (user, started, until, version, source, started),
    )


def trial_record(c, user):
    row = c.execute(
        "SELECT user,started,until,policy_version,source FROM trial_records WHERE user=?",
        (user,),
    ).fetchone()
    return dict(row) if row else None


def active(c):
    try:
        row = c.execute("""SELECT v.version,v.policy,v.activated_by FROM commercial_policy_state s
            JOIN commercial_policy_versions v ON v.version=s.version WHERE s.id=1""").fetchone()
        if row:
            policy = _validate(json.loads(row["policy"]))
            if row["activated_by"] == "system-seed":
                policy["pricing_approved"] = False
            return {**policy, "version": row["version"], "policy_available": True}
    except Exception:
        pass
    return {
        **DEFAULT_POLICY, "version": DEFAULT_VERSION, "policy_available": False,
        "plan_prices": {}, "standard_price_minor": 0, "payment_methods": {},
        "plans": {
            name: {**plan, "price_minor": None}
            for name, plan in DEFAULT_POLICY["plans"].items()
        },
    }


def pricing_version_approved(c, version):
    row = c.execute(
        "SELECT policy,activated_by FROM commercial_policy_versions WHERE version=?", (version,)
    ).fetchone()
    if not row or row["activated_by"] == "system-seed":
        return False
    try:
        return _validate(json.loads(row["policy"]))["pricing_approved"]
    except ValueError:
        return False


def activate(c, version, policy, actor, now):
    version = str(version or "").strip()
    if not version or len(version) > 40 or any(ord(ch) < 32 for ch in version):
        raise ValueError("invalid policy version")
    policy = _validate(policy)
    if c.execute(
        "SELECT 1 FROM commercial_policy_versions WHERE version=?", (version,)
    ).fetchone():
        raise ValueError("duplicate policy version")
    c.execute(
        "INSERT INTO commercial_policy_versions(version,created,activated_by,policy) VALUES(?,?,?,?)",
        (version, now, str(actor)[:80], json.dumps(policy, sort_keys=True)),
    )
    c.execute(
        "INSERT INTO commercial_policy_state(id,version,updated) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET version=excluded.version,updated=excluded.updated",
        (version, now),
    )
    return version


def public(c):
    policy = active(c)
    return {
        "trial_days": policy["trial_days"],
        "legacy_trial_days": policy["legacy_trial_days"],
        "standard_price_minor": policy["standard_price_minor"],
        "currency": policy["currency"],
        "pricing_approved": policy["pricing_approved"],
        "coupon_cycles_approved": policy.get("coupon_cycles_approved", False),
        "trial_activation": policy["trial_activation"],
        "activation_deadline_days": policy["activation_deadline_days"],
        "read_only_after_expiry": policy["read_only_after_expiry"],
        "retention_days": policy["retention_days"],
        "backup_retention_days": policy["backup_retention_days"],
        "month_definition": policy["month_definition"],
        "plans": policy["plans"],
        "plan_prices": policy["plan_prices"],
        "billing_period_days": policy.get("billing_period_days", 31),
        "billing_quote_ttl_seconds": policy.get("billing_quote_ttl_seconds", 900),
        "payment_instructions": policy.get("payment_instructions", ""),
        "payment_methods": policy.get("payment_methods", {}),
        "version": policy["version"],
    }


def price_for(policy, plan):
    if policy.get("policy_available") is not True or policy.get("pricing_approved") is not True:
        raise ValueError("pricing unavailable")
    if plan not in PAID_PLANS:
        raise ValueError("plan unavailable")
    plans = policy.get("plans", {})
    row = plans.get(plan)
    if (
        not row
        or row.get("contact_sales")
        or type(row.get("price_minor")) is not int
        or row["price_minor"] <= 0
    ):
        raise ValueError("plan unavailable")
    return row["price_minor"]


def grant_period(now, days, previous_end=0):
    effective_start = max(now, previous_end)
    return effective_start, effective_start + days * 86400


def plan_products(policy, plan):
    row = policy.get("plans", {}).get(plan)
    if not row:
        return None
    return row.get("products")


def plan_limits(policy, plan, modern=True):
    """Return product/order limits for a plan. -1 means unlimited."""
    if plan == "free":
        return {"items": 30, "orders": 30}
    products = plan_products(policy, plan)
    if products is None:
        items = {"trial": 30, "starter": 500, "pro": 2000, "business": 10000, "ultra": -1}.get(plan, 30)
    else:
        items = products
    modern_trial = plan == "trial" and modern
    orders = -1 if modern_trial else 30 if plan in ("trial", "free") else -1
    return {"items": items, "orders": orders}


def record_shop_limits(c, user, plan, limits, now):
    c.execute(
        """INSERT INTO shop_entitlement_snapshots(user,plan,items_limit,orders_limit,updated)
        VALUES(?,?,?,?,?) ON CONFLICT(user) DO UPDATE SET plan=excluded.plan,
        items_limit=excluded.items_limit,orders_limit=excluded.orders_limit,updated=excluded.updated""",
        (user, plan, limits["items"], limits["orders"], now),
    )


def shop_limits(c, user, plan):
    row = c.execute(
        "SELECT plan,items_limit,orders_limit FROM shop_entitlement_snapshots WHERE user=? AND plan=?",
        (user, plan),
    ).fetchone()
    if not row:
        return None
    return {"items": row["items_limit"], "orders": row["orders_limit"]}


def fingerprint(policy):
    return hashlib.sha256(json.dumps(policy, sort_keys=True).encode()).hexdigest()
