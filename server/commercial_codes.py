"""Universal SaaS coupon codes and independent service redemption codes.

Coupons change the SaaS subscription amount only. Redemption codes grant a
service or plan entitlement directly. Neither system changes merchant-to-buyer
order prices, and neither auto-converts legacy partner attribution codes.
All quota-changing operations run under the caller's writer transaction.
"""

import hashlib
import json
import re
import secrets

try:
    from . import access_guards, commercial_policy
except ImportError:
    import access_guards
    import commercial_policy

COUPON = re.compile(r"^[A-Z0-9][A-Z0-9_-]{2,39}$")
SHOP_ID = re.compile(r"^[a-z0-9_.-]{2,40}$")
SERVICE_KEY = re.compile(r"^[a-z0-9_.-]{2,60}$")
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PLAN_NAMES = ("pro", "max", "ultra")
PRICED_PLANS = ("pro", "max")
IDEMPOTENCY = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
DDL = """
CREATE TABLE IF NOT EXISTS coupon_campaigns(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL,
 code TEXT NOT NULL UNIQUE,
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','archived')),
 kind TEXT NOT NULL CHECK(kind IN ('amount','percent','fixed_price')),
 amount_minor INTEGER NOT NULL DEFAULT 0 CHECK(amount_minor >= 0),
 bps INTEGER NOT NULL DEFAULT 0 CHECK(bps >= 0 AND bps <= 10000),
 fixed_price_minor INTEGER NOT NULL DEFAULT 0 CHECK(fixed_price_minor >= 0),
 currency TEXT NOT NULL DEFAULT 'HKD',
 valid_from INTEGER NOT NULL,
 valid_to INTEGER NOT NULL CHECK(valid_to > valid_from),
 max_uses INTEGER NOT NULL CHECK(max_uses >= 1),
 max_shops INTEGER NOT NULL DEFAULT 0 CHECK(max_shops >= 0),
 per_shop_limit INTEGER NOT NULL CHECK(per_shop_limit >= 1),
 eligible_plan TEXT NOT NULL DEFAULT '',
 eligible_first_payment INTEGER NOT NULL DEFAULT 0 CHECK(eligible_first_payment IN (0,1)),
 cycle_limit INTEGER NOT NULL DEFAULT 1 CHECK(cycle_limit >= 1),
 version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1),
 created_by TEXT NOT NULL,
 policy_version TEXT NOT NULL,
 created INTEGER NOT NULL,
 updated INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS coupon_versions(
 coupon_id INTEGER NOT NULL REFERENCES coupon_campaigns(id),
 version INTEGER NOT NULL CHECK(version >= 1),
 name TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('amount','percent','fixed_price')),
 amount_minor INTEGER NOT NULL DEFAULT 0 CHECK(amount_minor >= 0),
 bps INTEGER NOT NULL DEFAULT 0 CHECK(bps >= 0 AND bps <= 10000),
 fixed_price_minor INTEGER NOT NULL DEFAULT 0 CHECK(fixed_price_minor >= 0),
 currency TEXT NOT NULL DEFAULT 'HKD',
 valid_from INTEGER NOT NULL,
 valid_to INTEGER NOT NULL CHECK(valid_to > valid_from),
 max_uses INTEGER NOT NULL CHECK(max_uses >= 1),
 max_shops INTEGER NOT NULL DEFAULT 0 CHECK(max_shops >= 0),
 per_shop_limit INTEGER NOT NULL CHECK(per_shop_limit >= 1),
 eligible_plan TEXT NOT NULL DEFAULT '',
 eligible_first_payment INTEGER NOT NULL DEFAULT 0 CHECK(eligible_first_payment IN (0,1)),
 cycle_limit INTEGER NOT NULL DEFAULT 1 CHECK(cycle_limit >= 1),
 created_by TEXT NOT NULL,
 policy_version TEXT NOT NULL,
 created INTEGER NOT NULL,
 reason TEXT NOT NULL DEFAULT '',
 PRIMARY KEY(coupon_id,version)
);
CREATE TABLE IF NOT EXISTS coupon_claims(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 coupon_id INTEGER NOT NULL REFERENCES coupon_campaigns(id),
 shop_id TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('reserved','consumed','released')),
 reserved_until INTEGER NOT NULL DEFAULT 0,
 price_snapshot TEXT NOT NULL,
 operation_id TEXT NOT NULL UNIQUE,
 created INTEGER NOT NULL,
 resolved INTEGER,
 release_reason TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS coupon_cycle_credits(
 claim_id INTEGER PRIMARY KEY REFERENCES coupon_claims(id),
 request_id TEXT NOT NULL UNIQUE,
 credited INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS coupon_claims_coupon ON coupon_claims(coupon_id,state);
CREATE INDEX IF NOT EXISTS coupon_claims_shop ON coupon_claims(shop_id,coupon_id,state);
CREATE TABLE IF NOT EXISTS redemption_codes(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 code_digest TEXT NOT NULL UNIQUE,
 hint TEXT NOT NULL,
 benefit_type TEXT NOT NULL CHECK(benefit_type IN ('plan_days','service')),
 plan TEXT NOT NULL DEFAULT '',
 service_key TEXT NOT NULL DEFAULT '',
 duration_days INTEGER NOT NULL DEFAULT 0 CHECK(duration_days >= 0),
 units INTEGER NOT NULL DEFAULT 0 CHECK(units >= 0),
 max_uses INTEGER NOT NULL CHECK(max_uses >= 1),
 per_shop_limit INTEGER NOT NULL CHECK(per_shop_limit >= 1),
 redeem_from INTEGER NOT NULL,
 redeem_to INTEGER NOT NULL CHECK(redeem_to > redeem_from),
 allowed_shop_id TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','revoked','archived')),
 created_by TEXT NOT NULL,
 created INTEGER NOT NULL,
 revoked_at INTEGER
);
CREATE TABLE IF NOT EXISTS redemption_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 code_id INTEGER NOT NULL REFERENCES redemption_codes(id),
 shop_id TEXT NOT NULL,
 actor_id TEXT NOT NULL,
 grant_id INTEGER,
 operation_id TEXT NOT NULL UNIQUE,
 redeemed_at INTEGER NOT NULL,
 result TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS redemption_events_code ON redemption_events(code_id,shop_id);
CREATE INDEX IF NOT EXISTS redemption_events_shop ON redemption_events(shop_id,redeemed_at);
CREATE TABLE IF NOT EXISTS entitlement_grants(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 shop_id TEXT NOT NULL,
 source_type TEXT NOT NULL,
 source_id TEXT NOT NULL,
 plan TEXT NOT NULL DEFAULT '',
 benefit TEXT NOT NULL DEFAULT '',
 effective_start INTEGER NOT NULL,
 effective_end INTEGER NOT NULL DEFAULT 0,
 units INTEGER NOT NULL DEFAULT 0,
 state TEXT NOT NULL DEFAULT 'active',
 snapshot TEXT NOT NULL,
 created_by TEXT NOT NULL,
 created INTEGER NOT NULL,
 revoked_at INTEGER,
 UNIQUE(source_type,source_id)
);
CREATE INDEX IF NOT EXISTS entitlement_grants_shop ON entitlement_grants(shop_id,created);
CREATE TABLE IF NOT EXISTS service_usage(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 grant_id INTEGER NOT NULL REFERENCES entitlement_grants(id),
 consumed_units INTEGER NOT NULL CHECK(consumed_units > 0),
 action TEXT NOT NULL,
 case_id TEXT NOT NULL DEFAULT '',
 actor TEXT NOT NULL,
 created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS service_usage_grant ON service_usage(grant_id);
"""


def migrate(c):
    for statement in DDL.split(";"):
        if statement.strip():
            c.execute(statement)
    cols = {x["name"] for x in c.execute("PRAGMA table_info(coupon_campaigns)")}
    if "max_shops" not in cols:
        c.execute(
            "ALTER TABLE coupon_campaigns ADD COLUMN max_shops INTEGER NOT NULL DEFAULT 0 CHECK(max_shops >= 0)"
        )
    if "version" not in cols:
        c.execute("ALTER TABLE coupon_campaigns ADD COLUMN version INTEGER NOT NULL DEFAULT 1 CHECK(version >= 1)")
    c.execute("UPDATE coupon_campaigns SET max_shops=max_uses WHERE max_shops=0")
    if not c.execute("SELECT 1 FROM coupon_campaigns WHERE code='IGSHOP50'").fetchone():
        c.execute(
            """INSERT INTO coupon_campaigns(name,code,status,kind,amount_minor,bps,fixed_price_minor,
            currency,valid_from,valid_to,max_uses,max_shops,per_shop_limit,eligible_plan,eligible_first_payment,
            cycle_limit,created_by,policy_version,created,updated)
            VALUES('IG 小店開業 50% 優惠','IGSHOP50','active','percent',0,5000,0,'HKD',0,4102444800,50,50,3,'',0,3,'system-seed',?,0,0)""",
            (commercial_policy.DEFAULT_VERSION,),
        )
    for row in c.execute("SELECT * FROM coupon_campaigns").fetchall():
        version = int(row["version"] or 1)
        if not c.execute("SELECT 1 FROM coupon_versions WHERE coupon_id=? AND version=?", (row["id"], version)).fetchone():
            c.execute(
                """INSERT INTO coupon_versions(coupon_id,version,name,kind,amount_minor,bps,fixed_price_minor,currency,
                valid_from,valid_to,max_uses,max_shops,per_shop_limit,eligible_plan,eligible_first_payment,cycle_limit,
                created_by,policy_version,created,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (row["id"], version, row["name"], row["kind"], row["amount_minor"], row["bps"], row["fixed_price_minor"],
                 row["currency"], row["valid_from"], row["valid_to"], row["max_uses"], row["max_shops"], row["per_shop_limit"],
                 row["eligible_plan"], row["eligible_first_payment"], row["cycle_limit"], row["created_by"], row["policy_version"], row["created"], "backfill"),
            )


def now_or(value, fallback):
    return value if type(value) is int else fallback


def normalize_coupon(code):
    if not isinstance(code, str) or len(code) > 80:
        raise ValueError("invalid coupon code")
    code = code.strip().upper()
    if not COUPON.fullmatch(code) or code.startswith("TM-"):
        raise ValueError("invalid coupon code")
    return code


def code_digest(code):
    if not isinstance(code, str) or len(code) > 100:
        raise ValueError("invalid code")
    value = code.strip().upper()
    if len(value) < 8:
        raise ValueError("invalid code")
    return hashlib.sha256(("tallymint-redemption-v1:" + value).encode()).hexdigest()


def _raw_policy(policy):
    policy = policy or {}
    return {
        "version": str(policy.get("version", "unknown"))[:40],
        "standard_price_minor": policy.get("standard_price_minor", 2900),
        "plan_prices": policy.get("plan_prices", {"pro": 2900, "max": 5900}),
        "allow_cross_plan_redeem": bool(policy.get("allow_cross_plan_redeem", False)),
    }


def _usage(c, coupon_id, shop_id, now):
    consumed_total = c.execute(
        "SELECT COUNT(*) FROM coupon_claims WHERE coupon_id=? AND state='consumed'",
        (coupon_id,),
    ).fetchone()[0]
    consumed_shop = c.execute(
        "SELECT COUNT(*) FROM coupon_claims WHERE coupon_id=? AND shop_id=? AND state='consumed'",
        (coupon_id, shop_id),
    ).fetchone()[0]
    reserved_total = c.execute(
        "SELECT COUNT(*) FROM coupon_claims WHERE coupon_id=? AND state='reserved' AND reserved_until>?",
        (coupon_id, now),
    ).fetchone()[0]
    reserved_shop = c.execute(
        "SELECT COUNT(*) FROM coupon_claims WHERE coupon_id=? AND shop_id=? AND state='reserved' AND reserved_until>?",
        (coupon_id, shop_id, now),
    ).fetchone()[0]
    consumed_shops = c.execute(
        "SELECT COUNT(DISTINCT shop_id) FROM coupon_claims WHERE coupon_id=? AND state='consumed'",
        (coupon_id,),
    ).fetchone()[0]
    reserved_shops = c.execute(
        """SELECT COUNT(DISTINCT shop_id) FROM coupon_claims
        WHERE coupon_id=? AND state='reserved' AND reserved_until>?
        AND shop_id NOT IN (SELECT shop_id FROM coupon_claims WHERE coupon_id=? AND state='consumed')""",
        (coupon_id, now, coupon_id),
    ).fetchone()[0]
    return consumed_total, consumed_shop, reserved_total, reserved_shop, consumed_shops, reserved_shops


def quote_coupon(c, code, plan, base_minor, shop_id, now, policy=None):
    """Validate a coupon against the server price. Preview only; no writes."""
    code = normalize_coupon(code)
    if plan not in PRICED_PLANS or type(base_minor) is not int or base_minor <= 0:
        raise ValueError("invalid plan price")
    raw = _raw_policy(policy)
    if plan not in raw["plan_prices"] or raw["plan_prices"][plan] != base_minor:
        raise ValueError("invalid plan price")
    row = c.execute("SELECT * FROM coupon_campaigns WHERE code=?", (code,)).fetchone()
    if not row or row["status"] != "active":
        raise ValueError("code unavailable")
    if not row["valid_from"] <= now < row["valid_to"]:
        raise ValueError("code unavailable")
    if row["eligible_plan"] not in ("", "any", plan):
        raise ValueError("code unavailable")
    if row["eligible_first_payment"]:
        prior_claims = c.execute(
            "SELECT 1 FROM coupon_claims WHERE shop_id=? AND state='consumed' LIMIT 1",
            (shop_id,),
        ).fetchone()
        prior_grants = c.execute(
            "SELECT 1 FROM entitlement_grants WHERE shop_id=? AND source_type='payment' LIMIT 1",
            (shop_id,),
        ).fetchone()
        if prior_claims or prior_grants:
            raise ValueError("code unavailable")
    consumed_total, consumed_shop, reserved_total, reserved_shop, consumed_shops, reserved_shops = _usage(
        c, row["id"], shop_id, now
    )
    if consumed_total + reserved_total >= row["max_uses"]:
        raise ValueError("code unavailable")
    restored_cycles = c.execute(
        """SELECT COUNT(*) FROM coupon_cycle_credits credit
        JOIN coupon_claims claim ON claim.id=credit.claim_id
        WHERE claim.coupon_id=? AND claim.shop_id=?""", (row["id"], shop_id),
    ).fetchone()[0]
    available_cycles = row["cycle_limit"] - consumed_shop + restored_cycles - reserved_shop
    available_shop_uses = row["per_shop_limit"] - consumed_shop - reserved_shop
    if min(available_cycles, available_shop_uses) <= 0:
        raise ValueError("code unavailable")
    shop_has_claim = (consumed_shop + reserved_shop) > 0
    if row["max_shops"] and not shop_has_claim and consumed_shops + reserved_shops >= row["max_shops"]:
        raise ValueError("code unavailable")
    if row["kind"] == "amount":
        discount = min(row["amount_minor"], base_minor)
    elif row["kind"] == "percent":
        discount = (base_minor * row["bps"] + 5000) // 10000
    elif row["kind"] == "fixed_price":
        if row["fixed_price_minor"] > base_minor:
            raise ValueError("code unavailable")
        discount = base_minor - row["fixed_price_minor"]
    else:
        raise ValueError("code unavailable")
    payable = base_minor - discount
    if payable <= 0:
        raise ValueError("zero due policy pending")
    return {
        "coupon_id": row["id"],
        "coupon_version": int(row["version"] or 1),
        "code": code,
        "name": row["name"],
        "kind": row["kind"],
        "currency": row["currency"],
        "original_minor": base_minor,
        "discount_minor": discount,
        "payable_minor": payable,
        "normal_price_minor": base_minor,
        "valid_until": row["valid_to"],
        "eligible_plan": row["eligible_plan"],
        "cycle_limit": row["cycle_limit"],
        "policy_version": raw["version"],
        "remaining_total": row["max_uses"] - consumed_total - reserved_total,
        "max_shops": row["max_shops"],
        "remaining_shops": max(0, (row["max_shops"] or row["max_uses"]) - consumed_shops - reserved_shops) if not shop_has_claim else max(0, (row["max_shops"] or row["max_uses"]) - consumed_shops - reserved_shops),
        "remaining_shop": min(available_cycles, available_shop_uses),
        "remaining_cycles": available_cycles,
    }


def reserve_coupon(
    c, code, plan, base_minor, shop_id, operation_id, reserved_until, now, policy=None
):
    """Bind a coupon to a billing request under the caller's writer lock."""
    if not isinstance(operation_id, str) or not IDEMPOTENCY.fullmatch(operation_id):
        raise ValueError("invalid operation")
    existing = c.execute(
        "SELECT * FROM coupon_claims WHERE operation_id=?", (operation_id,)
    ).fetchone()
    normalized = normalize_coupon(code)
    if existing:
        snapshot = json.loads(existing["price_snapshot"])
        if existing["shop_id"] != shop_id or snapshot.get("code") != normalized:
            raise ValueError("operation conflict")
        return {
            **snapshot,
            "claim_id": existing["id"],
            "state": existing["state"],
            "duplicate": True,
        }
    quote = quote_coupon(c, normalized, plan, base_minor, shop_id, now, policy)
    if type(reserved_until) is not int or reserved_until <= now:
        raise ValueError("invalid reservation")
    cur = c.execute(
        """INSERT INTO coupon_claims(coupon_id,shop_id,state,reserved_until,price_snapshot,operation_id,created)
        VALUES(?,?,?,?,?,?,?)""",
        (
            quote["coupon_id"],
            shop_id,
            "reserved",
            reserved_until,
            json.dumps(quote, sort_keys=True),
            operation_id,
            now,
        ),
    )
    return {**quote, "claim_id": cur.lastrowid, "state": "reserved", "duplicate": False}


def release_coupon(c, operation_id, now, reason="expired"):
    if not isinstance(operation_id, str) or not IDEMPOTENCY.fullmatch(operation_id):
        raise ValueError("invalid operation")
    row = c.execute(
        "SELECT * FROM coupon_claims WHERE operation_id=?", (operation_id,)
    ).fetchone()
    if not row:
        raise ValueError("claim not found")
    if row["state"] == "consumed":
        raise ValueError("already consumed")
    if row["state"] == "released":
        return {"ok": True, "duplicate": True, "state": "released"}
    c.execute(
        "UPDATE coupon_claims SET state='released',resolved=?,release_reason=? WHERE id=?",
        (now, str(reason)[:60], row["id"]),
    )
    return {"ok": True, "duplicate": False, "state": "released"}


def consume_coupon(c, operation_id, now):
    if not isinstance(operation_id, str) or not IDEMPOTENCY.fullmatch(operation_id):
        raise ValueError("invalid operation")
    row = c.execute(
        "SELECT * FROM coupon_claims WHERE operation_id=?", (operation_id,)
    ).fetchone()
    if not row:
        raise ValueError("claim not found")
    if row["state"] == "consumed":
        return {
            **json.loads(row["price_snapshot"]),
            "state": "consumed",
            "duplicate": True,
            "claim_id": row["id"],
        }
    if row["state"] != "reserved" or row["reserved_until"] <= now:
        raise ValueError("claim expired")
    c.execute(
        "UPDATE coupon_claims SET state='consumed',resolved=? WHERE id=?",
        (now, row["id"]),
    )
    return {
        **json.loads(row["price_snapshot"]),
        "state": "consumed",
        "duplicate": False,
        "claim_id": row["id"],
    }


def _coupon_values(p, policy, now):
    if not isinstance(p, dict):
        raise ValueError("invalid coupon")
    raw = _raw_policy(policy)
    max_price = (
        max(raw["plan_prices"].values())
        if raw["plan_prices"]
        else raw["standard_price_minor"]
    )
    name = p.get("name")
    if (
        not isinstance(name, str)
        or not 1 <= len(name.strip()) <= 120
        or any(ord(ch) < 32 for ch in name)
    ):
        raise ValueError("invalid coupon")
    kind = p.get("kind")
    if kind not in ("amount", "percent", "fixed_price"):
        raise ValueError("invalid coupon")
    amount = p.get("amount_minor", 0)
    bps = p.get("bps", 0)
    fixed = p.get("fixed_price_minor", 0)
    for value in (amount, bps, fixed):
        if type(value) is not int or value < 0:
            raise ValueError("invalid coupon value")
    if kind == "amount":
        if not 1 <= amount < max_price:
            raise ValueError("invalid coupon value")
        bps = fixed = 0
    elif kind == "percent":
        if not 1 <= bps <= 9999:
            raise ValueError("invalid coupon value")
        amount = fixed = 0
    else:
        if not 1 <= fixed < max_price:
            raise ValueError("invalid coupon value")
        amount = bps = 0
    valid_from, valid_to = p.get("valid_from"), p.get("valid_to")
    if (
        type(valid_from) is not int
        or type(valid_to) is not int
        or not 0 <= valid_from < valid_to <= 4102444800
        or valid_to <= now
    ):
        raise ValueError("invalid coupon validity")
    max_uses, per_shop = p.get("max_uses"), p.get("per_shop_limit")
    if (
        type(max_uses) is not int
        or not 1 <= max_uses <= 1_000_000
        or type(per_shop) is not int
        or not 1 <= per_shop <= max_uses
    ):
        raise ValueError("invalid coupon limits")
    eligible_plan = p.get("eligible_plan", "") or ""
    if not isinstance(eligible_plan, str) or eligible_plan not in ("", "any", *PLAN_NAMES):
        raise ValueError("invalid coupon plan")
    first = p.get("eligible_first_payment", False)
    if type(first) is not bool:
        raise ValueError("invalid coupon")
    cycle = p.get("cycle_limit", 1)
    if type(cycle) is not int or not 1 <= cycle <= 12:
        raise ValueError("invalid coupon")
    max_shops = p.get("max_shops", max_uses)
    if type(max_shops) is not int or not 1 <= max_shops <= 1_000_000:
        raise ValueError("invalid coupon shops")
    return {
        "name": name.strip(), "kind": kind, "amount_minor": amount, "bps": bps,
        "fixed_price_minor": fixed, "currency": "HKD", "valid_from": valid_from, "valid_to": valid_to,
        "max_uses": max_uses, "max_shops": max_shops, "per_shop_limit": per_shop,
        "eligible_plan": eligible_plan, "eligible_first_payment": int(first), "cycle_limit": cycle,
        "policy_version": raw["version"],
    }


def preview_coupon(c, p, policy, now):
    """Validate and calculate a new coupon without writing anything."""
    values = _coupon_values(p, policy, now)
    code = normalize_coupon(p.get("code"))
    if c.execute("SELECT 1 FROM coupon_campaigns WHERE code=?", (code,)).fetchone():
        raise ValueError("duplicate coupon code")
    raw = _raw_policy(policy)
    quotes = []
    for plan in PRICED_PLANS:
        if values["eligible_plan"] not in ("", "any", plan):
            continue
        base = raw["plan_prices"].get(plan)
        if type(base) is not int or base <= 0:
            continue
        if values["kind"] == "amount":
            discount = min(values["amount_minor"], base)
        elif values["kind"] == "percent":
            discount = (base * values["bps"] + 5000) // 10000
        else:
            if values["fixed_price_minor"] > base:
                quotes.append({"plan": plan, "original_minor": base, "discount_minor": 0,
                               "payable_minor": base, "available": False,
                               "reason": "固定優惠價高於此方案標準價，無法使用"})
                continue
            discount = base - values["fixed_price_minor"]
        payable = base - discount
        quotes.append({"plan": plan, "original_minor": base, "discount_minor": discount,
                       "payable_minor": payable, "available": payable > 0,
                       "reason": "" if payable > 0 else "折後應付為 HK$0；零元政策未批准，兌換時會被拒"})
    return {
        "code": code, "name": values["name"], "kind": values["kind"],
        "amount_minor": values["amount_minor"], "bps": values["bps"],
        "fixed_price_minor": values["fixed_price_minor"],
        "eligible_plan": values["eligible_plan"] or "any",
        "eligible_first_payment": bool(values["eligible_first_payment"]),
        "valid_from": values["valid_from"], "valid_to": values["valid_to"],
        "max_uses": values["max_uses"], "max_shops": values["max_shops"],
        "per_shop_limit": values["per_shop_limit"], "cycle_limit": values["cycle_limit"],
        "policy_version": values["policy_version"], "plan_quotes": quotes,
    }


def _insert_coupon_version(c, coupon_id, version, values, actor, now, reason):
    c.execute(
        """INSERT INTO coupon_versions(coupon_id,version,name,kind,amount_minor,bps,fixed_price_minor,currency,
        valid_from,valid_to,max_uses,max_shops,per_shop_limit,eligible_plan,eligible_first_payment,cycle_limit,
        created_by,policy_version,created,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            coupon_id, version, values["name"], values["kind"], values["amount_minor"], values["bps"],
            values["fixed_price_minor"], values["currency"], values["valid_from"], values["valid_to"],
            values["max_uses"], values["max_shops"], values["per_shop_limit"], values["eligible_plan"],
            values["eligible_first_payment"], values["cycle_limit"], str(actor)[:80],
            values["policy_version"], now, reason,
        ),
    )


def create_coupon(c, p, actor, policy, now):
    if not isinstance(p, dict):
        raise ValueError("invalid coupon")
    values = _coupon_values(p, policy, now)
    code = normalize_coupon(p.get("code"))
    if c.execute("SELECT 1 FROM coupon_campaigns WHERE code=?", (code,)).fetchone():
        raise ValueError("duplicate coupon code")
    c.execute(
        """INSERT INTO coupon_campaigns(name,code,status,kind,amount_minor,bps,fixed_price_minor,
        currency,valid_from,valid_to,max_uses,max_shops,per_shop_limit,eligible_plan,eligible_first_payment,
        cycle_limit,created_by,policy_version,created,updated,version)
        VALUES(?,?,'active',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
        (
            values["name"], code, values["kind"], values["amount_minor"], values["bps"],
            values["fixed_price_minor"], values["currency"], values["valid_from"], values["valid_to"],
            values["max_uses"], values["max_shops"], values["per_shop_limit"], values["eligible_plan"],
            values["eligible_first_payment"], values["cycle_limit"], str(actor)[:80],
            values["policy_version"], now, now,
        ),
    )
    coupon_id = c.execute("SELECT id FROM coupon_campaigns WHERE code=?", (code,)).fetchone()["id"]
    _insert_coupon_version(c, coupon_id, 1, values, actor, now, "create")
    return code


def revise_coupon(c, code, p, actor, policy, now):
    if not isinstance(p, dict):
        raise ValueError("invalid coupon revision")
    code = normalize_coupon(code)
    row = c.execute("SELECT * FROM coupon_campaigns WHERE code=?", (code,)).fetchone()
    if not row:
        raise ValueError("coupon not found")
    if row["status"] == "archived":
        raise ValueError("archived coupon is final")
    reason = p.get("reason")
    if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 160 or any(ord(ch) < 32 for ch in reason):
        raise ValueError("invalid revision reason")
    allowed = ("name", "kind", "amount_minor", "bps", "fixed_price_minor", "valid_from", "valid_to",
               "max_uses", "max_shops", "per_shop_limit", "eligible_plan", "eligible_first_payment", "cycle_limit")
    merged = {key: row[key] for key in allowed}
    merged["eligible_first_payment"] = bool(merged["eligible_first_payment"])
    for key in allowed:
        if key in p:
            merged[key] = p[key]
    values = _coupon_values(merged, policy, now)
    consumed_total, _, reserved_total, _, consumed_shops, reserved_shops = _usage(c, row["id"], "", now)
    if values["max_uses"] < consumed_total + reserved_total or values["max_shops"] < consumed_shops + reserved_shops:
        raise ValueError("coupon limits below usage")
    version = int(row["version"] or 1) + 1
    c.execute(
        """UPDATE coupon_campaigns SET name=?,kind=?,amount_minor=?,bps=?,fixed_price_minor=?,valid_from=?,valid_to=?,
        max_uses=?,max_shops=?,per_shop_limit=?,eligible_plan=?,eligible_first_payment=?,cycle_limit=?,policy_version=?,
        version=?,updated=? WHERE id=?""",
        (
            values["name"], values["kind"], values["amount_minor"], values["bps"], values["fixed_price_minor"],
            values["valid_from"], values["valid_to"], values["max_uses"], values["max_shops"], values["per_shop_limit"],
            values["eligible_plan"], values["eligible_first_payment"], values["cycle_limit"], values["policy_version"],
            version, now, row["id"],
        ),
    )
    _insert_coupon_version(c, row["id"], version, values, actor, now, reason.strip())
    return code


def list_coupon_versions(c, code):
    code = normalize_coupon(code)
    row = c.execute("SELECT id FROM coupon_campaigns WHERE code=?", (code,)).fetchone()
    if not row:
        raise ValueError("coupon not found")
    rows = c.execute(
        """SELECT version,name,kind,amount_minor,bps,fixed_price_minor,valid_from,valid_to,max_uses,max_shops,
        per_shop_limit,eligible_plan,eligible_first_payment,cycle_limit,created_by,policy_version,created,reason
        FROM coupon_versions WHERE coupon_id=? ORDER BY version""", (row["id"],),
    ).fetchall()
    return [dict(item) for item in rows]


def set_coupon_status(c, code, status, now):
    code = normalize_coupon(code)
    if status not in ("active", "paused", "archived"):
        raise ValueError("invalid status")
    row = c.execute("SELECT * FROM coupon_campaigns WHERE code=?", (code,)).fetchone()
    if not row:
        raise ValueError("coupon not found")
    if row["status"] == "archived" and status != "archived":
        raise ValueError("archived coupon is final")
    c.execute(
        "UPDATE coupon_campaigns SET status=?,updated=? WHERE code=?",
        (status, now, code),
    )
    return code


def list_coupons(c, now):
    rows = c.execute(
        "SELECT * FROM coupon_campaigns ORDER BY created DESC,id DESC LIMIT 501"
    ).fetchall()
    out = []
    for row in rows[:500]:
        consumed_total, consumed_shop_unused, reserved_total, _, consumed_shops, reserved_shops = _usage(
            c, row["id"], "", now
        )
        item = dict(row)
        item["consumed"] = consumed_total
        item["reserved"] = reserved_total
        item["shops_used"] = consumed_shops + reserved_shops
        out.append(item)
    return {"coupons": out, "truncated": len(rows) > 500}


def list_claims(c):
    rows = c.execute("""SELECT cl.id,cl.coupon_id,cl.shop_id,cl.state,cl.reserved_until,cl.price_snapshot,
        cl.operation_id,cl.created,cl.resolved,cl.release_reason,c.code
        FROM coupon_claims cl JOIN coupon_campaigns c ON c.id=cl.coupon_id
        ORDER BY cl.id DESC LIMIT 501""").fetchall()
    return [dict(x) for x in rows[:500]]


def _new_code():
    return "TMRD-" + "".join(secrets.choice(ALPHABET) for _ in range(20))


def create_redemption(c, p, actor, now):
    if not isinstance(p, dict):
        raise ValueError("invalid redemption")
    benefit_type = p.get("benefit_type")
    plan = p.get("plan", "") or ""
    service_key = p.get("service_key", "") or ""
    duration_days = p.get("duration_days", 0)
    units = p.get("units", 0)
    if benefit_type not in ("plan_days", "service"):
        raise ValueError("invalid benefit")
    for value in (duration_days, units):
        if type(value) is not int or value < 0:
            raise ValueError("invalid benefit")
    if benefit_type == "plan_days":
        if plan not in PLAN_NAMES or not 1 <= duration_days <= 3660 or units != 0:
            raise ValueError("invalid benefit")
        service_key = ""
    else:
        if (
            not isinstance(service_key, str)
            or not SERVICE_KEY.fullmatch(service_key)
            or not 1 <= units <= 1000
            or duration_days != 0
        ):
            raise ValueError("invalid benefit")
        plan = ""
    max_uses, per_shop = p.get("max_uses", 1), p.get("per_shop_limit", 1)
    if (
        type(max_uses) is not int
        or not 1 <= max_uses <= 100_000
        or type(per_shop) is not int
        or not 1 <= per_shop <= max_uses
    ):
        raise ValueError("invalid redemption limits")
    redeem_from, redeem_to = p.get("redeem_from"), p.get("redeem_to")
    if (
        type(redeem_from) is not int
        or type(redeem_to) is not int
        or not 0 <= redeem_from < redeem_to <= 4102444800
        or redeem_to <= now
    ):
        raise ValueError("invalid redemption validity")
    allowed = p.get("allowed_shop_id", "") or ""
    if not isinstance(allowed, str) or (allowed and not SHOP_ID.fullmatch(allowed)):
        raise ValueError("invalid redemption shop")
    plaintext = _new_code()
    digest_value = code_digest(plaintext)
    c.execute(
        """INSERT INTO redemption_codes(code_digest,hint,benefit_type,plan,service_key,duration_days,units,
        max_uses,per_shop_limit,redeem_from,redeem_to,allowed_shop_id,status,created_by,created)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'active',?,?)""",
        (
            digest_value,
            plaintext[-4:],
            benefit_type,
            plan,
            service_key,
            duration_days,
            units,
            max_uses,
            per_shop,
            redeem_from,
            redeem_to,
            allowed,
            str(actor)[:80],
            now,
        ),
    )
    row = c.execute(
        "SELECT id FROM redemption_codes WHERE code_digest=?", (digest_value,)
    ).fetchone()
    return {"id": row["id"], "code": plaintext, "hint": plaintext[-4:]}


def _redemption_row(c, code):
    digest_value = code_digest(code)
    row = c.execute(
        "SELECT * FROM redemption_codes WHERE code_digest=?", (digest_value,)
    ).fetchone()
    if not row:
        raise ValueError("code unavailable")
    return digest_value, row


def _redemption_usage(c, code_id, shop_id, now):
    events = c.execute(
        "SELECT COUNT(*) FROM redemption_events WHERE code_id=?", (code_id,)
    ).fetchone()[0]
    shop_events = c.execute(
        "SELECT COUNT(*) FROM redemption_events WHERE code_id=? AND shop_id=?",
        (code_id, shop_id),
    ).fetchone()[0]
    return events, shop_events


def _validate_redemption(c, shop_row, code, now):
    if not access_guards.shop_accessible(shop_row):
        raise ValueError("shop unavailable")
    digest_value, row = _redemption_row(c, code)
    if row["status"] != "active":
        raise ValueError("code unavailable")
    if not row["redeem_from"] <= now < row["redeem_to"]:
        raise ValueError("code unavailable")
    if row["allowed_shop_id"] and row["allowed_shop_id"] != shop_row["user"]:
        raise ValueError("code unavailable")
    events, shop_events = _redemption_usage(c, row["id"], shop_row["user"], now)
    if events >= row["max_uses"] or shop_events >= row["per_shop_limit"]:
        raise ValueError("code unavailable")
    return digest_value, row, events


def preview_redemption(c, shop_row, code, now, policy=None):
    _, row, events = _validate_redemption(c, shop_row, code, now)
    raw = _raw_policy(policy)
    active = shop_row["until"] > now and shop_row["status"] in ("active", "trialing")
    result = {
        "hint": row["hint"],
        "benefit_type": row["benefit_type"],
        "plan": row["plan"],
        "service_key": row["service_key"],
        "duration_days": row["duration_days"],
        "units": row["units"],
        "current_plan": shop_row["plan"],
        "current_until": shop_row["until"],
        "current_active": bool(active),
        "effective_start": now,
        "effective_end": 0,
        "new_plan": shop_row["plan"],
        "new_until": shop_row["until"],
        "remaining_uses": row["max_uses"] - events,
        "redeem_to": row["redeem_to"],
        "cross_plan_allowed": raw["allow_cross_plan_redeem"],
    }
    if row["benefit_type"] == "plan_days":
        if (
            active
            and shop_row["plan"] != row["plan"]
            and not raw["allow_cross_plan_redeem"]
        ):
            raise ValueError("cross-plan conflict")
        base_until = (
            shop_row["until"] if active and shop_row["plan"] == row["plan"] else now
        )
        start, end = commercial_policy.grant_period(now, row["duration_days"], base_until)
        result.update(new_plan=row["plan"], new_until=end, effective_start=start, effective_end=end)
    return result


def redeem_redemption(c, shop_row, code, operation_id, actor, now, policy=None):
    """Redeem atomically. Caller must hold the writer transaction."""
    if not isinstance(operation_id, str) or not IDEMPOTENCY.fullmatch(operation_id):
        raise ValueError("invalid operation")
    digest_value = code_digest(code)
    existing = c.execute(
        "SELECT * FROM redemption_events WHERE operation_id=?", (operation_id,)
    ).fetchone()
    if existing:
        code_row = c.execute(
            "SELECT id FROM redemption_codes WHERE code_digest=?", (digest_value,)
        ).fetchone()
        if (
            existing["shop_id"] != shop_row["user"]
            or not code_row
            or existing["code_id"] != code_row["id"]
        ):
            raise ValueError("operation conflict")
        return {**json.loads(existing["result"]), "grant_id": existing["grant_id"],
                "event_id": existing["id"], "duplicate": True}
    _, row, events = _validate_redemption(c, shop_row, code, now)
    preview = preview_redemption(c, shop_row, code, now, policy)
    raw = _raw_policy(policy)
    result = {
        "hint": row["hint"],
        "benefit_type": row["benefit_type"],
        "plan": row["plan"],
        "service_key": row["service_key"],
        "duration_days": row["duration_days"],
        "units": row["units"],
        "effective_start": preview["effective_start"],
        "effective_end": preview["effective_end"],
        "new_plan": preview["new_plan"],
        "new_until": preview["new_until"],
        "redeemed_at": now,
        "policy_version": raw["version"],
    }
    safe_result = json.dumps(result, ensure_ascii=False, sort_keys=True)
    c.execute(
        """INSERT INTO redemption_events(code_id,shop_id,actor_id,operation_id,redeemed_at,result)
        VALUES(?,?,?,?,?,?)""",
        (row["id"], shop_row["user"], str(actor)[:80], operation_id, now, safe_result),
    )
    event_id = c.execute(
        "SELECT id FROM redemption_events WHERE operation_id=?", (operation_id,)
    ).fetchone()["id"]
    snapshot = json.dumps(
        {"code_hint": row["hint"], "benefit": result, "operation_id": operation_id},
        ensure_ascii=False,
        sort_keys=True,
    )
    c.execute(
        """INSERT INTO entitlement_grants(shop_id,source_type,source_id,plan,benefit,effective_start,
        effective_end,units,state,snapshot,created_by,created) VALUES(?,?,?,?,?,?,?,?,'active',?,?,?)""",
        (
            shop_row["user"],
            "redemption",
            str(event_id),
            row["plan"],
            row["service_key"] or "plan_days",
            result["effective_start"],
            result["effective_end"],
            row["units"],
            snapshot,
            str(actor)[:80],
            now,
        ),
    )
    grant_id = c.execute(
        "SELECT id FROM entitlement_grants WHERE source_type='redemption' AND source_id=?",
        (str(event_id),),
    ).fetchone()["id"]
    if row["benefit_type"] == "plan_days":
        c.execute(
            "UPDATE shops SET until=?,plan=?,status='active' WHERE user=?",
            (preview["new_until"], row["plan"], shop_row["user"]),
        )
        pol = {**commercial_policy.DEFAULT_POLICY, **(policy or {})}
        commercial_policy.record_shop_limits(
            c, shop_row["user"], row["plan"], commercial_policy.plan_limits(pol, row["plan"], True), now
        )
    c.execute(
        "UPDATE redemption_events SET grant_id=?,result=? WHERE id=?",
        (grant_id, json.dumps(result, ensure_ascii=False, sort_keys=True), event_id),
    )
    result.update(grant_id=grant_id, event_id=event_id, duplicate=False)
    return result


def set_redemption_status(c, code_id, status, now):
    if (
        type(code_id) is not int
        or code_id < 1
        or status not in ("active", "paused", "revoked", "archived")
    ):
        raise ValueError("invalid status")
    row = c.execute("SELECT * FROM redemption_codes WHERE id=?", (code_id,)).fetchone()
    if not row:
        raise ValueError("redemption not found")
    if row["status"] in ("revoked", "archived") and status != row["status"]:
        raise ValueError("final status")
    revoked = now if status == "revoked" else row["revoked_at"]
    c.execute(
        "UPDATE redemption_codes SET status=?,revoked_at=? WHERE id=?",
        (status, revoked, code_id),
    )
    return code_id


def list_redemptions(c):
    codes = c.execute("""SELECT r.id,r.hint,r.benefit_type,r.plan,r.service_key,r.duration_days,r.units,
        r.max_uses,r.per_shop_limit,r.redeem_from,r.redeem_to,r.allowed_shop_id,r.status,r.created_by,
        r.created,r.revoked_at,
        (SELECT COUNT(*) FROM redemption_events e WHERE e.code_id=r.id) AS used
        FROM redemption_codes r ORDER BY r.id DESC LIMIT 501""").fetchall()
    events = c.execute("""SELECT e.id,e.code_id,e.shop_id,e.actor_id,e.grant_id,e.operation_id,
        e.redeemed_at,e.result,r.hint FROM redemption_events e JOIN redemption_codes r ON r.id=e.code_id
        ORDER BY e.id DESC LIMIT 501""").fetchall()
    return {
        "codes": [dict(x) for x in codes[:500]],
        "events": [dict(x) for x in events[:500]],
        "truncated": len(codes) > 500 or len(events) > 500,
    }


def list_grants(c, shop_id=None):
    if shop_id is None:
        rows = c.execute("""SELECT g.*,(SELECT COALESCE(SUM(u.consumed_units),0) FROM service_usage u WHERE u.grant_id=g.id) AS used_units
            FROM entitlement_grants g ORDER BY g.id DESC LIMIT 501""").fetchall()
    else:
        rows = c.execute(
            """SELECT g.*,(SELECT COALESCE(SUM(u.consumed_units),0) FROM service_usage u WHERE u.grant_id=g.id) AS used_units
            FROM entitlement_grants g WHERE g.shop_id=? ORDER BY g.id DESC LIMIT 101""",
            (shop_id,),
        ).fetchall()
    out = []
    for row in rows[:500]:
        item = dict(row)
        if "snapshot" in item:
            try:
                item["snapshot"] = json.loads(item["snapshot"])
            except Exception:
                item["snapshot"] = {}
        out.append(item)
    return out


def record_service_usage(c, grant_id, units, action, case_id, actor, now):
    if type(grant_id) is not int or type(units) is not int or not 1 <= units <= 1000:
        raise ValueError("invalid usage")
    if (
        not isinstance(action, str)
        or not 1 <= len(action.strip()) <= 80
        or not isinstance(case_id, str)
        or len(case_id) > 80
    ):
        raise ValueError("invalid usage")
    grant = c.execute(
        "SELECT * FROM entitlement_grants WHERE id=?", (grant_id,)
    ).fetchone()
    if not grant or grant["state"] != "active":
        raise ValueError("grant unavailable")
    if grant["units"] <= 0:
        raise ValueError("not a unit service grant")
    used = c.execute(
        "SELECT COALESCE(SUM(consumed_units),0) FROM service_usage WHERE grant_id=?",
        (grant_id,),
    ).fetchone()[0]
    if used + units > grant["units"]:
        raise ValueError("usage exceeds grant")
    c.execute(
        "INSERT INTO service_usage(grant_id,consumed_units,action,case_id,actor,created) VALUES(?,?,?,?,?,?)",
        (grant_id, units, action.strip(), case_id.strip(), str(actor)[:80], now),
    )
    return {
        "grant_id": grant_id,
        "consumed": used + units,
        "remaining": grant["units"] - used - units,
    }
