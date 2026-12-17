"""Manual SaaS billing requests, payment proofs and atomic entitlement grants.

Merchant-to-buyer order money is a separate system. This module only handles
Tallymint subscription billing (manual FPS/bank transfer review). Approved
requests create one immutable receipt and one entitlement grant in the same
writer transaction as the coupon consumption and shop deadline update.
"""

import hashlib
import json
import re
import secrets
import time
import uuid

try:
    from . import access_guards, commercial_codes, commercial_policy
except ImportError:
    import access_guards
    import commercial_codes
    import commercial_policy

ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
METHODS = ("FPS", "ALIPAYHK", "BANK")
STATUSES = (
    "quoted",
    "awaiting_payment",
    "submitted",
    "reviewing",
    "approved",
    "rejected",
    "expired",
    "manual_exception",
    "cancelled",
)
DDL = """
CREATE TABLE IF NOT EXISTS billing_requests(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 request_id TEXT NOT NULL UNIQUE,
 shop_id TEXT NOT NULL,
 plan TEXT NOT NULL,
 period_days INTEGER NOT NULL CHECK(period_days >= 1 AND period_days <= 3660),
 base_minor INTEGER NOT NULL CHECK(base_minor > 0),
 discount_minor INTEGER NOT NULL DEFAULT 0 CHECK(discount_minor >= 0 AND discount_minor <= base_minor),
 payable_minor INTEGER NOT NULL CHECK(payable_minor > 0),
 currency TEXT NOT NULL DEFAULT 'HKD',
 policy_version TEXT NOT NULL,
 coupon_id INTEGER,
 coupon_code TEXT NOT NULL DEFAULT '',
 coupon_operation_id TEXT NOT NULL DEFAULT '',
 method TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'quoted' CHECK(status IN ('quoted','awaiting_payment','submitted','reviewing','approved','rejected','expired','manual_exception','cancelled')),
 quoted_until INTEGER NOT NULL,
 declared_reference TEXT NOT NULL DEFAULT '',
 declared_amount_minor INTEGER,
 verified_reference TEXT NOT NULL DEFAULT '',
 verified_amount_minor INTEGER,
 receipt_no TEXT NOT NULL DEFAULT '',
 grant_id INTEGER,
 reject_reason TEXT NOT NULL DEFAULT '',
 payment_snapshot TEXT NOT NULL DEFAULT '',
 reviewed_by TEXT NOT NULL DEFAULT '',
 reviewed_at INTEGER,
 created INTEGER NOT NULL,
 updated INTEGER NOT NULL,
 submitted_at INTEGER
);
CREATE INDEX IF NOT EXISTS billing_requests_shop ON billing_requests(shop_id,created);
CREATE INDEX IF NOT EXISTS billing_requests_status ON billing_requests(status,submitted_at);
CREATE UNIQUE INDEX IF NOT EXISTS billing_requests_verified_reference ON billing_requests(method,verified_reference) WHERE status='approved' AND verified_reference<>'';
CREATE TABLE IF NOT EXISTS billing_proofs(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 request_id TEXT NOT NULL UNIQUE,
 shop_id TEXT NOT NULL,
 mime TEXT NOT NULL,
 size INTEGER NOT NULL,
 sha256 TEXT NOT NULL,
 filename TEXT NOT NULL DEFAULT '',
 created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS billing_receipts(
 receipt_no TEXT PRIMARY KEY,
 request_id TEXT NOT NULL UNIQUE,
 shop_id TEXT NOT NULL,
 plan TEXT NOT NULL,
 original_minor INTEGER NOT NULL,
 discount_minor INTEGER NOT NULL,
 amount_minor INTEGER NOT NULL,
 currency TEXT NOT NULL,
 method TEXT NOT NULL,
 verified_reference TEXT NOT NULL,
 period_days INTEGER NOT NULL,
 grant_started INTEGER NOT NULL,
 grant_until INTEGER NOT NULL,
 coupon_code TEXT NOT NULL DEFAULT '',
 policy_version TEXT NOT NULL,
 created INTEGER NOT NULL,
 created_by TEXT NOT NULL,
 UNIQUE(method,verified_reference)
);
CREATE TABLE IF NOT EXISTS billing_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 request_id TEXT NOT NULL,
 shop_id TEXT NOT NULL,
 actor TEXT NOT NULL,
 action TEXT NOT NULL,
 detail TEXT NOT NULL DEFAULT '',
 created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_events_request ON billing_events(request_id,id);
CREATE TABLE IF NOT EXISTS billing_adjustments(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 request_id TEXT NOT NULL,
 shop_id TEXT NOT NULL,
 receipt_no TEXT NOT NULL DEFAULT '',
 kind TEXT NOT NULL CHECK(kind IN ('refund','adjustment')),
 amount_minor INTEGER NOT NULL CHECK(amount_minor <> 0),
 reason TEXT NOT NULL,
 actor TEXT NOT NULL,
 created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS billing_adjustments_shop ON billing_adjustments(shop_id,created);
CREATE INDEX IF NOT EXISTS billing_adjustments_request ON billing_adjustments(request_id,id);
"""
PREPARED_COLUMNS = (
    "plan",
    "period_days",
    "base_minor",
    "discount_minor",
    "payable_minor",
    "currency",
    "policy_version",
    "coupon_id",
    "coupon_code",
    "coupon_operation_id",
    "quoted_until",
)


class BillingError(ValueError):
    def __init__(self, message, persist=False):
        super().__init__(message)
        self.persist = persist


def migrate(c):
    for statement in DDL.split(";"):
        if statement.strip():
            c.execute(statement)
    cols = {x["name"] for x in c.execute("PRAGMA table_info(billing_requests)")}
    if "payment_snapshot" not in cols:
        c.execute("ALTER TABLE billing_requests ADD COLUMN payment_snapshot TEXT NOT NULL DEFAULT ''")
    # Existing receipts qualify only when their recorded refunds exactly match payment.
    c.execute("""INSERT INTO coupon_cycle_credits(claim_id, request_id, credited)
        SELECT claim.id, request.request_id, MAX(adjustment.created)
        FROM billing_requests request
        JOIN coupon_claims claim ON claim.operation_id=request.coupon_operation_id AND claim.shop_id=request.shop_id
        JOIN billing_receipts receipt ON receipt.request_id=request.request_id
        JOIN billing_adjustments adjustment ON adjustment.request_id=request.request_id AND adjustment.kind='refund'
        WHERE request.status='approved' AND claim.state='consumed'
        GROUP BY claim.id, request.request_id, receipt.amount_minor
        HAVING SUM(adjustment.amount_minor)=receipt.amount_minor
        ON CONFLICT DO NOTHING""")



def _event(c, request_id, shop_id, actor, action, detail, now):
    c.execute(
        "INSERT INTO billing_events(request_id,shop_id,actor,action,detail,created) VALUES(?,?,?,?,?,?)",
        (request_id, shop_id, str(actor)[:80], action, str(detail)[:240], now),
    )


def _row(c, request_id):
    if not isinstance(request_id, str) or not ID.fullmatch(request_id):
        return None
    return c.execute(
        "SELECT * FROM billing_requests WHERE request_id=?", (request_id,)
    ).fetchone()


def _request_dict(row):
    if not row:
        return None
    out = dict(row)
    raw_snapshot = out.get("payment_snapshot") or ""
    try:
        out["payment_snapshot"] = json.loads(raw_snapshot) if raw_snapshot else None
    except (TypeError, ValueError):
        out["payment_snapshot"] = None
    for key in (
        "coupon_id",
        "grant_id",
        "declared_amount_minor",
        "verified_amount_minor",
        "reviewed_at",
        "submitted_at",
    ):
        if key in out:
            out[key] = out[key]
    return out


def method_configured(policy, method):
    methods = (policy or {}).get("payment_methods", {})
    cfg = methods.get(method) if isinstance(methods, dict) else None
    if not isinstance(cfg, dict) or cfg.get("enabled") is not True:
        return False
    return bool(str(cfg.get("ref") or "").strip() or str(cfg.get("qr") or "").strip())


def validate_method(method, policy=None):
    if method not in METHODS:
        raise BillingError("invalid method")
    if policy is not None and not method_configured(policy, method):
        raise BillingError("method unavailable")
    return method


def _release_coupon(c, row, now, reason):
    if row["coupon_operation_id"]:
        try:
            commercial_codes.release_coupon(c, row["coupon_operation_id"], now, reason)
        except ValueError:
            pass


def close_deleted_shop_requests(c, shop_id, now):
    """Prevent entitlement issuance while preserving evidence for manual settlement."""
    rows = c.execute(
        """SELECT * FROM billing_requests WHERE shop_id=?
        AND status IN ('quoted','awaiting_payment','submitted','reviewing','manual_exception')""",
        (shop_id,),
    ).fetchall()
    for row in rows:
        status = "cancelled" if row["status"] in ("quoted", "awaiting_payment") else "manual_exception"
        _release_coupon(c, row, now, "account_deleted")
        c.execute(
            "UPDATE billing_requests SET status=?,updated=? WHERE request_id=?",
            (status, now, row["request_id"]),
        )
        _event(c, row["request_id"], shop_id, "system", status, "account deletion", now)


def detach_deleted_shop_history(c, shop_id, now):
    """Retain administrative accounting under an ID that a new shop cannot use."""
    close_deleted_shop_requests(c, shop_id, now)
    historical_id = "deleted:" + str(uuid.uuid4())
    for table in (
        "billing_requests", "billing_receipts", "billing_events", "billing_adjustments",
        "entitlement_grants", "redemption_events", "coupon_claims",
    ):
        c.execute(f"UPDATE {table} SET shop_id=? WHERE shop_id=?", (historical_id, shop_id))


def expire_due(c, now, shop_id=None, request_id=None):
    """Expire overdue unpaid requests and release their coupon reservations.

    Caller holds the writer transaction. Returns the number of expired requests.
    """
    query = "SELECT * FROM billing_requests WHERE status IN ('quoted','awaiting_payment') AND quoted_until<?"
    params = [now]
    if shop_id is not None:
        query += " AND shop_id=?"
        params.append(shop_id)
    if request_id is not None:
        query += " AND request_id=?"
        params.append(request_id)
    rows = c.execute(query, params).fetchall()
    changed = 0
    for row in rows:
        _release_coupon(c, row, now, "expired")
        c.execute(
            "UPDATE billing_requests SET status='expired',updated=? WHERE request_id=? AND status IN ('quoted','awaiting_payment')",
            (now, row["request_id"]),
        )
        _event(
            c,
            row["request_id"],
            row["shop_id"],
            "system",
            "expired",
            "quote expired",
            now,
        )
        changed += 1
    return changed


def has_other_active_paid_plan(shop, plan, now):
    return (shop["status"] in ("active", "trialing") and shop["until"] > now
            and shop["plan"] in ("pro", "max", "ultra") and shop["plan"] != plan)


def create_request(c, shop_row, plan, code, method, policy, now):
    """Create a server-priced billing request and optionally reserve a coupon."""
    if not access_guards.shop_accessible(shop_row):
        raise BillingError("shop not found")
    raw = {**commercial_policy.DEFAULT_POLICY, **(policy or {})}
    plans = raw.get("plans", {})
    if plan in plans and plans[plan].get("contact_sales"):
        raise BillingError("contact sales")
    try:
        base = commercial_policy.price_for(raw, plan)
    except ValueError:
        raise BillingError("plan unavailable")
    if type(base) is not int or base <= 0:
        raise BillingError("plan unavailable")
    if has_other_active_paid_plan(shop_row, plan, now):
        raise BillingError("cross-plan conflict")
    period_days = raw.get("billing_period_days", 31)
    if type(period_days) is not int or not 1 <= period_days <= 3660:
        raise BillingError("invalid billing period")
    ttl = raw.get("billing_quote_ttl_seconds", 900)
    if type(ttl) is not int or not 60 <= ttl <= 86400:
        ttl = 900
    method = method or ""
    if method:
        validate_method(method, raw)
    request_id = str(uuid.uuid4())
    quoted_until = now + ttl
    coupon_id = None
    coupon_code = ""
    discount = 0
    if code is not None and code != "":
        if not isinstance(code, str):
            raise BillingError("invalid coupon")
        try:
            reserved = commercial_codes.reserve_coupon(
                c,
                code,
                plan,
                base,
                shop_row["user"],
                request_id,
                quoted_until,
                now,
                raw,
            )
        except ValueError as exc:
            raise BillingError("coupon unavailable") from exc
        if reserved.get("state") not in ("reserved",):
            raise BillingError("coupon unavailable")
        coupon_id = reserved["coupon_id"]
        coupon_code = reserved["code"]
        discount = reserved["discount_minor"]
        payable = reserved["payable_minor"]
        if payable <= 0 or discount < 0 or discount > base:
            raise BillingError("coupon unavailable")
    else:
        payable = base
    if payable <= 0:
        raise BillingError("zero due policy pending")
    status = "awaiting_payment" if method else "quoted"
    snapshot = ""
    if method:
        cfg = (raw.get("payment_methods") or {}).get(method) or {}
        snapshot = json.dumps(
            {"method": method, "config": cfg, "instructions": raw.get("payment_instructions", "")},
            ensure_ascii=False,
            sort_keys=True,
        )
    c.execute(
        """INSERT INTO billing_requests(request_id,shop_id,plan,period_days,base_minor,discount_minor,payable_minor,
        currency,policy_version,coupon_id,coupon_code,coupon_operation_id,method,status,quoted_until,created,updated,payment_snapshot)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            request_id,
            shop_row["user"],
            plan,
            period_days,
            base,
            discount,
            payable,
            "HKD",
            raw.get("version", commercial_policy.DEFAULT_VERSION),
            coupon_id,
            coupon_code,
            request_id if coupon_id else "",
            method,
            status,
            quoted_until,
            now,
            now,
            snapshot,
        ),
    )
    _event(
        c,
        request_id,
        shop_row["user"],
        shop_row["user"],
        "created",
        f"plan={plan}; payable={payable}",
        now,
    )
    return _request_dict(_row(c, request_id))


def confirm_request(c, request_id, shop_id, method, now, policy=None):
    if not policy or not policy.get("policy_available") or not policy.get("pricing_approved"):
        raise BillingError("pricing unavailable")
    validate_method(method, policy)
    row = _row(c, request_id)
    if not row or row["shop_id"] != shop_id:
        raise BillingError("not found")
    if row["status"] == "expired" or now > row["quoted_until"]:
        raise BillingError("quote expired", persist=False)
    if row["status"] != "quoted":
        raise BillingError("invalid state")
    if not commercial_policy.pricing_version_approved(c, row["policy_version"]):
        raise BillingError("pricing unavailable")
    raw = {**commercial_policy.DEFAULT_POLICY, **(policy or {})}
    cfg = (raw.get("payment_methods") or {}).get(method) or {}
    snapshot = json.dumps(
        {"method": method, "config": cfg, "instructions": raw.get("payment_instructions", "")},
        ensure_ascii=False,
        sort_keys=True,
    )
    c.execute(
        "UPDATE billing_requests SET method=?,status='awaiting_payment',payment_snapshot=?,updated=? WHERE request_id=?",
        (method, snapshot, now, request_id),
    )
    _event(c, request_id, shop_id, shop_id, "confirmed", f"method={method}", now)
    return _request_dict(_row(c, request_id))


def proof_status_allowed(row, now):
    if row["status"] not in ("awaiting_payment", "submitted"):
        raise BillingError("proof not accepted in current state")
    if now > row["quoted_until"]:
        raise BillingError("quote expired")


def record_proof(
    c,
    row,
    mime,
    size,
    digest_value,
    filename,
    declared_reference,
    declared_amount_minor,
    now,
):
    """Record proof metadata and move the request to submitted. Caller locks."""
    request_id = row["request_id"]
    c.execute("DELETE FROM billing_proofs WHERE request_id=?", (request_id,))
    c.execute(
        "INSERT INTO billing_proofs(request_id,shop_id,mime,size,sha256,filename,created) VALUES(?,?,?,?,?,?,?)",
        (
            request_id,
            row["shop_id"],
            mime,
            size,
            digest_value,
            str(filename)[:120],
            now,
        ),
    )
    c.execute(
        "UPDATE billing_requests SET status='submitted',submitted_at=?,declared_reference=?,declared_amount_minor=?,updated=? WHERE request_id=?",
        (now, str(declared_reference)[:120], declared_amount_minor, now, request_id),
    )
    _event(
        c,
        request_id,
        row["shop_id"],
        row["shop_id"],
        "submitted",
        f"proof={digest_value[:16]}; size={size}",
        now,
    )
    return _request_dict(_row(c, request_id))


def start_review(c, request_id, admin, now):
    row = _row(c, request_id)
    if not row:
        raise BillingError("not found")
    if row["status"] != "submitted":
        raise BillingError("invalid state")
    c.execute(
        "UPDATE billing_requests SET status='reviewing',updated=? WHERE request_id=?",
        (now, request_id),
    )
    _event(c, request_id, row["shop_id"], admin, "review_started", "", now)
    return _request_dict(_row(c, request_id))


def _receipt_no(c, now):
    for _ in range(20):
        candidate = (
            "TMR"
            + time.strftime("%Y%m%d", time.gmtime(now))
            + "-"
            + secrets.token_hex(4).upper()
        )
        if not c.execute(
            "SELECT 1 FROM billing_receipts WHERE receipt_no=?", (candidate,)
        ).fetchone():
            return candidate
    raise BillingError("receipt number unavailable")


def approve_request(
    c, request_id, admin, verified_reference, verified_amount_minor, now, policy=None
):
    """Atomically issue receipt, consume coupon and extend entitlement once."""
    if (
        not isinstance(verified_reference, str)
        or not 1 <= len(verified_reference.strip()) <= 120
        or any(ord(ch) < 32 for ch in verified_reference)
    ):
        raise BillingError("invalid reference")
    verified_reference = verified_reference.strip()
    if (
        type(verified_amount_minor) is not int
        or not 0 <= verified_amount_minor <= 100_000_000
    ):
        raise BillingError("invalid amount")
    row = _row(c, request_id)
    if not row:
        raise BillingError("not found")
    if row["status"] == "approved":
        raise BillingError("already approved")
    if row["status"] not in ("submitted", "reviewing"):
        raise BillingError("invalid state")
    shop = c.execute("SELECT * FROM shops WHERE user=?", (row["shop_id"],)).fetchone()
    if not access_guards.shop_accessible(shop):
        raise BillingError("shop not found")
    expired = now > row["quoted_until"]
    if expired or has_other_active_paid_plan(shop, row["plan"], now):
        reason = "quote expired" if expired else "cross-plan conflict"
        _release_coupon(c, row, now, reason)
        c.execute(
            "UPDATE billing_requests SET status='manual_exception',updated=? WHERE request_id=?",
            (now, request_id),
        )
        _event(c, request_id, row["shop_id"], admin, "manual_exception", reason, now)
        raise BillingError(reason, persist=True)
    duplicate = c.execute(
        "SELECT 1 FROM billing_requests WHERE request_id<>? AND method=? AND verified_reference=? AND status='approved'",
        (request_id, row["method"], verified_reference),
    ).fetchone()
    if (
        duplicate
        or c.execute(
            "SELECT 1 FROM billing_receipts WHERE method=? AND verified_reference=?",
            (row["method"], verified_reference),
        ).fetchone()
    ):
        raise BillingError("duplicate reference")
    if verified_amount_minor != row["payable_minor"]:
        c.execute(
            "UPDATE billing_requests SET status='manual_exception',updated=? WHERE request_id=?",
            (now, request_id),
        )
        _event(
            c,
            request_id,
            row["shop_id"],
            admin,
            "manual_exception",
            f"amount mismatch: expected={row['payable_minor']} got={verified_amount_minor}",
            now,
        )
        raise BillingError("amount mismatch", persist=True)
    if row["coupon_operation_id"]:
        operation = row["coupon_operation_id"]
        claim = c.execute(
            "SELECT shop_id,price_snapshot FROM coupon_claims WHERE operation_id=?",
            (operation,),
        ).fetchone()
        reason = "coupon unavailable"
        try:
            snapshot = json.loads(claim["price_snapshot"]) if claim else None
            keys = ("coupon_id", "payable_minor", "discount_minor")
            if (not claim or claim["shop_id"] != row["shop_id"]
                    or not isinstance(snapshot, dict)
                    or any(snapshot.get(key) != row[key] for key in keys)):
                reason = "coupon snapshot mismatch"
                raise ValueError(reason)
            commercial_codes.consume_coupon(c, operation, now)
        except ValueError as exc:
            _release_coupon(c, row, now, "approval_failed")
            c.execute(
                "UPDATE billing_requests SET status='manual_exception',updated=? WHERE request_id=?",
                (now, request_id),
            )
            _event(c, request_id, row["shop_id"], admin, "manual_exception", reason, now)
            raise BillingError(reason, persist=True) from exc
    grant_started, new_until = commercial_policy.grant_period(now, row["period_days"], shop["until"])
    c.execute(
        "UPDATE shops SET until=?,plan=?,status='active' WHERE user=?",
        (new_until, row["plan"], row["shop_id"]),
    )
    pol = {**commercial_policy.DEFAULT_POLICY, **(policy or {})}
    commercial_policy.record_shop_limits(
        c, row["shop_id"], row["plan"], commercial_policy.plan_limits(pol, row["plan"], True), now
    )
    receipt_no = _receipt_no(c, now)
    c.execute(
        """INSERT INTO billing_receipts(receipt_no,request_id,shop_id,plan,original_minor,discount_minor,amount_minor,
        currency,method,verified_reference,period_days,grant_started,grant_until,coupon_code,policy_version,created,created_by)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            receipt_no,
            request_id,
            row["shop_id"],
            row["plan"],
            row["base_minor"],
            row["discount_minor"],
            row["payable_minor"],
            row["currency"],
            row["method"],
            verified_reference,
            row["period_days"],
            grant_started,
            new_until,
            row["coupon_code"],
            row["policy_version"],
            now,
            str(admin)[:80],
        ),
    )
    snapshot = json.dumps(
        {
            "request_id": request_id,
            "receipt_no": receipt_no,
            "plan": row["plan"],
            "original_minor": row["base_minor"],
            "discount_minor": row["discount_minor"],
            "amount_minor": row["payable_minor"],
            "period_days": row["period_days"],
            "grant_started": grant_started,
            "grant_until": new_until,
            "method": row["method"],
            "reference": verified_reference,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    c.execute(
        """INSERT INTO entitlement_grants(shop_id,source_type,source_id,plan,benefit,effective_start,
        effective_end,units,state,snapshot,created_by,created) VALUES(?,?,?,?,?,?,?,?,'active',?,?,?)""",
        (
            row["shop_id"],
            "payment",
            receipt_no,
            row["plan"],
            "subscription",
            grant_started,
            new_until,
            row["period_days"],
            snapshot,
            str(admin)[:80],
            now,
        ),
    )
    grant_id = c.execute(
        "SELECT id FROM entitlement_grants WHERE source_type='payment' AND source_id=?",
        (receipt_no,),
    ).fetchone()["id"]
    c.execute(
        """UPDATE billing_requests SET status='approved',verified_reference=?,verified_amount_minor=?,receipt_no=?,
        grant_id=?,reviewed_by=?,reviewed_at=?,updated=? WHERE request_id=?""",
        (
            verified_reference,
            verified_amount_minor,
            receipt_no,
            grant_id,
            str(admin)[:80],
            now,
            now,
            request_id,
        ),
    )
    _event(
        c,
        request_id,
        row["shop_id"],
        admin,
        "approved",
        f"receipt={receipt_no}; amount={row['payable_minor']}; until={new_until}",
        now,
    )
    return {
        "request": _request_dict(_row(c, request_id)),
        "receipt": dict(
            c.execute(
                "SELECT * FROM billing_receipts WHERE receipt_no=?", (receipt_no,)
            ).fetchone()
        ),
        "grant_id": grant_id,
        "new_until": new_until,
    }


def reject_request(c, request_id, admin, reason, now):
    if (
        not isinstance(reason, str)
        or not 1 <= len(reason.strip()) <= 240
        or any(ord(ch) < 32 for ch in reason)
    ):
        raise BillingError("invalid reason")
    row = _row(c, request_id)
    if not row:
        raise BillingError("not found")
    if row["status"] not in ("submitted", "reviewing"):
        raise BillingError("invalid state")
    _release_coupon(c, row, now, "rejected")
    c.execute(
        "UPDATE billing_requests SET status='rejected',reject_reason=?,reviewed_by=?,reviewed_at=?,updated=? WHERE request_id=?",
        (reason.strip(), str(admin)[:80], now, now, request_id),
    )
    _event(c, request_id, row["shop_id"], admin, "rejected", reason.strip(), now)
    return _request_dict(_row(c, request_id))


def cancel_request(c, request_id, shop_id, now):
    row = _row(c, request_id)
    if not row or row["shop_id"] != shop_id:
        raise BillingError("not found")
    if row["status"] not in ("quoted", "awaiting_payment"):
        raise BillingError("invalid state")
    _release_coupon(c, row, now, "cancelled")
    c.execute(
        "UPDATE billing_requests SET status='cancelled',updated=? WHERE request_id=?",
        (now, request_id),
    )
    _event(c, request_id, shop_id, shop_id, "cancelled", "", now)
    return _request_dict(_row(c, request_id))


def proof_meta(c, request_id):
    return c.execute(
        "SELECT request_id,shop_id,mime,size,sha256,filename,created FROM billing_proofs WHERE request_id=?",
        (request_id,),
    ).fetchone()


def receipts_for_shop(c, shop_id):
    rows = c.execute(
        "SELECT * FROM billing_receipts WHERE shop_id=? ORDER BY created DESC,receipt_no LIMIT 101",
        (shop_id,),
    ).fetchall()
    return [dict(x) for x in rows[:100]]


def events_for_request(c, request_id):
    rows = c.execute(
        "SELECT id,actor,action,detail,created FROM billing_events WHERE request_id=? ORDER BY id LIMIT 201",
        (request_id,),
    ).fetchall()
    return [dict(x) for x in rows[:200]]


def request_for_shop(c, request_id, shop_id):
    row = _row(c, request_id)
    if not row or row["shop_id"] != shop_id:
        return None
    out = _request_dict(row)
    proof = proof_meta(c, request_id)
    out["proof"] = dict(proof) if proof else None
    out["events"] = events_for_request(c, request_id)
    receipt = c.execute(
        "SELECT * FROM billing_receipts WHERE request_id=?", (request_id,)
    ).fetchone()
    out["receipt"] = dict(receipt) if receipt else None
    out["adjustments"] = adjustments_for_request(c, request_id)
    return out


def adjustments_for_request(c, request_id):
    rows = c.execute(
        "SELECT id,request_id,shop_id,receipt_no,kind,amount_minor,reason,actor,created FROM billing_adjustments WHERE request_id=? ORDER BY id",
        (request_id,),
    ).fetchall()
    return [dict(x) for x in rows]


def adjustments_for_shop(c, shop_id):
    rows = c.execute(
        "SELECT id,request_id,shop_id,receipt_no,kind,amount_minor,reason,actor,created FROM billing_adjustments WHERE shop_id=? ORDER BY created DESC,id DESC LIMIT 201",
        (shop_id,),
    ).fetchall()
    return [dict(x) for x in rows]


def record_adjustment(c, request_id, kind, amount_minor, reason, admin, now):
    """Append-only refund/adjustment history. Never rewrites receipts or grants."""
    row = _row(c, request_id)
    if not row:
        raise BillingError("not found")
    if row["status"] != "approved":
        raise BillingError("invalid state")
    if kind not in ("refund", "adjustment"):
        raise BillingError("invalid kind")
    if type(amount_minor) is not int or amount_minor == 0 or abs(amount_minor) > 100_000_000:
        raise BillingError("invalid amount")
    if kind == "refund" and amount_minor <= 0:
        raise BillingError("invalid amount")
    if not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 240 or any(ord(ch) < 32 for ch in reason):
        raise BillingError("invalid reason")
    receipt = c.execute(
        "SELECT receipt_no,amount_minor FROM billing_receipts WHERE request_id=?", (request_id,)
    ).fetchone()
    if not receipt:
        raise BillingError("receipt not found")
    refunded_total = 0
    if kind == "refund":
        refunded_total = c.execute(
            "SELECT COALESCE(SUM(amount_minor),0) FROM billing_adjustments WHERE request_id=? AND kind='refund'",
            (request_id,),
        ).fetchone()[0] + amount_minor
        if refunded_total > receipt["amount_minor"]:
            raise BillingError("refund exceeds payment")
    receipt_no = receipt["receipt_no"]
    cur = c.execute(
        """INSERT INTO billing_adjustments(request_id,shop_id,receipt_no,kind,amount_minor,reason,actor,created)
        VALUES(?,?,?,?,?,?,?,?)""",
        (request_id, row["shop_id"], receipt_no, kind, amount_minor, reason.strip(), str(admin)[:80], now),
    )
    _event(c, request_id, row["shop_id"], admin, "adjustment." + kind, f"amount={amount_minor}", now)
    if kind == "refund" and refunded_total == receipt["amount_minor"] and row["coupon_operation_id"]:
        c.execute("""INSERT INTO coupon_cycle_credits(claim_id,request_id,credited)
            SELECT id,?,? FROM coupon_claims WHERE operation_id=? AND shop_id=? AND state='consumed'
            ON CONFLICT DO NOTHING""",
            (request_id, now, row["coupon_operation_id"], row["shop_id"]),
        )

    return dict(
        c.execute(
            "SELECT id,request_id,shop_id,receipt_no,kind,amount_minor,reason,actor,created FROM billing_adjustments WHERE id=?",
            (cur.lastrowid,),
        ).fetchone()
    )


def list_for_shop(c, shop_id):
    rows = c.execute(
        "SELECT request_id FROM billing_requests WHERE shop_id=? ORDER BY created DESC,id DESC LIMIT 101",
        (shop_id,),
    ).fetchall()
    out = []
    for row in rows[:100]:
        item = request_for_shop(c, row["request_id"], shop_id)
        if item:
            out.append(item)
    return out


def list_for_admin(c, status=""):
    if status and status not in STATUSES:
        raise BillingError("invalid status")
    if status:
        rows = c.execute(
            "SELECT request_id FROM billing_requests WHERE status=? ORDER BY COALESCE(submitted_at,created) DESC,id DESC LIMIT 501",
            (status,),
        ).fetchall()
    else:
        rows = c.execute(
            "SELECT request_id FROM billing_requests ORDER BY CASE status WHEN 'submitted' THEN 0 WHEN 'reviewing' THEN 1 ELSE 2 END, COALESCE(submitted_at,created) DESC, id DESC LIMIT 501"
        ).fetchall()
    out = []
    for row in rows[:500]:
        req = _row(c, row["request_id"])
        item = _request_dict(req)
        proof = proof_meta(c, row["request_id"])
        item["proof"] = dict(proof) if proof else None
        receipt = c.execute(
            "SELECT * FROM billing_receipts WHERE request_id=?", (row["request_id"],)
        ).fetchone()
        item["receipt"] = dict(receipt) if receipt else None
        item["events"] = events_for_request(c, row["request_id"])
        item["adjustments"] = adjustments_for_request(c, row["request_id"])
        out.append(item)
    counts = {
        row["status"]: row["n"]
        for row in c.execute(
            "SELECT status,COUNT(*) AS n FROM billing_requests GROUP BY status"
        ).fetchall()
    }
    return {"requests": out, "truncated": len(rows) > 500, "counts": counts}
