"""Full-database, privacy-minimised merchant directory for platform admins.

Only explicit allowlisted projections leave this module. Source documents are
read for bounded safe metadata and usage counters; customer records, order
contents, password hashes, MFA material, tokens and session hashes never do.
"""
import json

try:
    from . import commercial_policy
except ImportError:
    import commercial_policy


PLAN_LABELS = {
    "trial": "Trial", "free": "Free", "starter": "Pro（舊）", "pro": "Pro",
    "max": "Max", "business": "Max（舊）", "ultra": "Ultra",
}
STATUS_LABELS = {
    "active": "有效", "trialing": "有效試用", "expired": "已到期",
    "past_due": "逾期", "deletion_scheduled": "已排程刪除",
}
PAID_PLANS = ("starter", "pro", "max", "business", "ultra")
FILTERS = ("all", "trial", "subscription", "soon", "expired", "unverified")
USAGE_FILTERS = ("all", "within", "near", "over", "unknown")
SORTS = {
    "account": "b.user ASC",
    "expiry": "b.until ASC, b.user ASC",
    "latest": "b.until DESC, b.user ASC",
    "created": "b.created_at DESC, b.user ASC",
    "activity": "b.last_login_at DESC, b.user ASC",
}
PLAN_ORDER = ("trial", "starter", "pro", "max", "business", "ultra", "free")
LIMIT_PLANS = PLAN_ORDER
MAX_QUERY_LENGTH = 160
MAX_QUERY_TERMS = 8


class DirectoryError(Exception):
    def __init__(self, status, message, field=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.field = field


def migrate(c):
    # The account primary key already serves account-prefix lookups.
    for statement in (
        "CREATE INDEX IF NOT EXISTS shops_plan_status_until_user ON shops(plan,status,until,user)",
        "CREATE INDEX IF NOT EXISTS shops_status_until_user ON shops(status,until,user)",
        "CREATE INDEX IF NOT EXISTS shops_email_verified_user ON shops(email_verified,user)",
        "CREATE INDEX IF NOT EXISTS sessions_user_created ON sessions(user,created)",
    ):
        c.execute(statement)


def mask_email(value):
    if not isinstance(value, str) or not value.strip():
        return ""
    local, sep, domain = value.strip().partition("@")
    if not sep:
        return "***"
    domain_head, dot, suffix = domain.rpartition(".")
    if dot and domain_head:
        masked_domain = (domain_head[:1] or "") + "***." + suffix
    else:
        masked_domain = (domain[:1] or "") + "***"
    return (local[:1] or "") + "***@" + masked_domain


def _text(value, limit):
    if not isinstance(value, str):
        return None
    cleaned = "".join(" " if ord(ch) < 32 else ch for ch in value).strip()
    return cleaned[:limit] if cleaned else None


def _limit_case(policy, column, modern, prefix, params):
    parts = ["CASE b.plan"]
    for plan in LIMIT_PLANS:
        key = prefix + "_" + column + "_" + plan
        params[key] = commercial_policy.plan_limits(policy, plan, modern)[column]
        parts.append("WHEN '%s' THEN :%s" % (plan, key))
    key = prefix + "_" + column + "_other"
    params[key] = commercial_policy.plan_limits(policy, "__unknown__", modern)[column]
    parts.append("ELSE :%s END" % key)
    return " ".join(parts)

def _search_blob():
    plan_search = ("CASE b.plan WHEN 'trial' THEN '試用 trial' WHEN 'starter' THEN '舊 Pro starter' "
                   "WHEN 'pro' THEN '專業 Pro pro' WHEN 'max' THEN 'Max max' WHEN 'business' THEN '舊 Max business' "
                   "WHEN 'ultra' THEN 'Ultra ultra' WHEN 'free' THEN '免費 Free free' ELSE '' END")
    status_search = ("CASE b.status WHEN 'active' THEN '有效 active' WHEN 'trialing' THEN '有效試用 trialing' "
                     "WHEN 'expired' THEN '已到期 expired' WHEN 'past_due' THEN '逾期 past_due' "
                     "WHEN 'deletion_scheduled' THEN '已排程刪除 deletion_scheduled' ELSE '' END")
    verification = ("CASE b.email_verified WHEN 1 THEN '已驗證 verified' "
                    "ELSE '未驗證 unverified' END")
    usage_search = ("CASE b.usage_level WHEN 'over' THEN '超額 exceeded' WHEN 'near' THEN '接近上限 near' "
                    "WHEN 'within' THEN '正常 within' ELSE '未知 unknown' END")
    parts = [
        "COALESCE(b.user,'')", "COALESCE(b.shop_name,'')", "COALESCE(b.owner_name,'')",
        "COALESCE(b.plan,'')", "COALESCE(b.effective_plan,'')", plan_search,
        "COALESCE(b.status,'')", status_search, verification,
        usage_search, "COALESCE(b.usage_status,'')",
        "COALESCE(CAST(b.items_used AS TEXT),'')", "COALESCE(CAST(b.orders_used AS TEXT),'')",
        "COALESCE(CAST(b.items_limit AS TEXT),'')", "COALESCE(CAST(b.orders_limit AS TEXT),'')",
        "COALESCE(b.grants_search,'')",
        "COALESCE(strftime('%Y-%m-%d %H:%M', b.created_at, 'unixepoch', '+8 hours'),'')",
        "COALESCE(strftime('%Y-%m-%d %H:%M', b.until, 'unixepoch', '+8 hours'),'')",
        "COALESCE(strftime('%Y-%m-%d %H:%M', b.last_login_at, 'unixepoch', '+8 hours'),'')",
    ]
    return "lower(" + " || ' ' || ".join("(" + part + ")" for part in parts) + ")"


def _cte(policy, params):
    items_case = _limit_case(policy, "items", True, "lim", params)
    modern_orders = _limit_case(policy, "orders", True, "lim_m", params)
    legacy_orders = _limit_case(policy, "orders", False, "lim_l", params)
    params["free_items"] = commercial_policy.plan_limits(policy, "free", True)["items"]
    params["free_orders"] = commercial_policy.plan_limits(policy, "free", False)["orders"]
    active = "b.until > :now AND b.status IN ('active','trialing')"
    return """WITH base AS (
      SELECT s.user,s.email,s.email_verified,s.plan,s.status,s.until,s.revision,
        (SELECT t.started FROM trial_records t WHERE t.user=s.user) AS created_at,
        (SELECT MAX(se.created) FROM sessions se WHERE se.user=s.user AND se.created>0) AS last_login_at,
        (SELECT COUNT(*) FROM entitlement_grants g WHERE g.shop_id=s.user) AS grants_count,
        COALESCE((SELECT group_concat(COALESCE(g.plan,'') || ' ' || COALESCE(g.source_type,'')
                  || ' ' || COALESCE(g.benefit,'') || ' ' || COALESCE(g.state,''), ' ')
                  FROM entitlement_grants g WHERE g.shop_id=s.user),'') AS grants_search,
        CASE WHEN json_valid(s.document) THEN
          CASE WHEN json_extract(s.document,'$.format')='Tallymint-2' THEN 'managed'
               WHEN json_extract(s.document,'$.format')='Tallymint-1' THEN 'legacy_encrypted'
               ELSE 'invalid_document' END
        ELSE 'invalid_document' END AS doc_state,
        CASE WHEN json_valid(s.document) THEN
          CASE WHEN json_extract(s.document,'$.format')='Tallymint-2' THEN
            CASE WHEN json_type(s.document,'$.data.name')='text' THEN json_extract(s.document,'$.data.name') END
          END END AS shop_name,
        CASE WHEN json_valid(s.document) THEN
          CASE WHEN json_extract(s.document,'$.format')='Tallymint-2' THEN
            CASE WHEN json_type(s.document,'$.data.ownerName')='text' THEN json_extract(s.document,'$.data.ownerName') END
          END END AS owner_name,
        CASE WHEN json_valid(s.document) THEN
          CASE WHEN json_extract(s.document,'$.format')='Tallymint-2' THEN
            CASE WHEN json_type(s.document,'$.data.items')='array'
              THEN json_array_length(s.document,'$.data.items') END
          END END AS items_used,
        CASE WHEN json_valid(s.document) THEN
          CASE WHEN json_extract(s.document,'$.format')='Tallymint-2' THEN
            CASE WHEN json_type(s.document,'$.data.serial') IN ('integer','real')
              THEN CAST(json_extract(s.document,'$.data.serial') AS INTEGER) END
          END END AS orders_used
      FROM shops s
    ), limits AS (
      SELECT b.*,
        CASE WHEN {active} THEN 1 ELSE 0 END AS active,
        CASE WHEN {active} THEN b.plan ELSE 'free' END AS effective_plan,
        CASE WHEN {active} THEN COALESCE((SELECT sn.items_limit FROM shop_entitlement_snapshots sn
             WHERE sn.user=b.user AND sn.plan=b.plan), {items_case}) ELSE :free_items END AS items_limit,
        CASE WHEN {active} THEN COALESCE((SELECT sn.orders_limit FROM shop_entitlement_snapshots sn
             WHERE sn.user=b.user AND sn.plan=b.plan),
             CASE WHEN b.doc_state='managed' THEN {modern_orders} ELSE {legacy_orders} END)
             ELSE :free_orders END AS orders_limit
      FROM base b
    ), enriched AS (
      SELECT l.*,
        CASE WHEN l.items_used IS NOT NULL AND l.orders_used IS NOT NULL THEN 'available'
             WHEN l.doc_state='legacy_encrypted' THEN 'legacy_encrypted'
             WHEN l.doc_state='managed' THEN 'unavailable' ELSE 'invalid_document' END AS usage_status,
        CASE WHEN l.items_used IS NULL OR l.orders_used IS NULL THEN 'unknown'
             WHEN (l.items_limit >= 0 AND l.items_used > l.items_limit)
               OR (l.orders_limit >= 0 AND l.orders_used > l.orders_limit) THEN 'over'
             WHEN (l.items_limit > 0 AND l.items_used * 1.0 / l.items_limit >= 0.8)
               OR (l.orders_limit > 0 AND l.orders_used * 1.0 / l.orders_limit >= 0.8) THEN 'near'
             ELSE 'within' END AS usage_level
      FROM limits l
    )""".format(active=active, items_case=items_case, modern_orders=modern_orders,
                legacy_orders=legacy_orders)


def _where(terms, filter_name, usage_name, params):
    clauses = ["1=1"]
    if filter_name == "trial":
        clauses.append("b.active=1 AND b.plan='trial'")
    elif filter_name == "subscription":
        clauses.append("b.active=1 AND b.plan IN ('starter','pro','max','ultra','business')")
    elif filter_name == "soon":
        clauses.append("b.active=1 AND b.until <= :soon")
    elif filter_name == "expired":
        clauses.append("b.active=0")
    elif filter_name == "unverified":
        clauses.append("b.email_verified=0")
    if usage_name != "all":
        clauses.append("b.usage_level = :usage_level")
        params["usage_level"] = usage_name
    if terms:
        blob = _search_blob()
        for index, term in enumerate(terms):
            key = "term%d" % index
            params[key] = term
            clause = "instr(%s, :%s) > 0" % (blob, key)
            if "@" in term:
                clause = "(%s OR lower(b.email) = :%s)" % (clause, key)
            clauses.append(clause)
    return " AND ".join(clauses)


def _validate(body):
    if not isinstance(body, dict):
        raise DirectoryError("400 Bad Request", "查詢格式不正確")
    unknown = set(body) - {"q", "filter", "sort", "page", "page_size", "usage"}
    if unknown:
        raise DirectoryError("400 Bad Request", "查詢包含不支援的欄位", "query")
    q = body.get("q", "")
    if not isinstance(q, str) or len(q) > MAX_QUERY_LENGTH or any(ord(ch) < 32 for ch in q):
        raise DirectoryError("400 Bad Request", "搜尋文字不正確（最多 160 個字元，不可包含控制字元）", "q")
    terms = q.strip().lower().split()
    if len(terms) > MAX_QUERY_TERMS:
        raise DirectoryError("400 Bad Request", "搜尋詞請分為 8 組或以下", "q")
    filter_name = body.get("filter", "all")
    if filter_name not in FILTERS:
        raise DirectoryError("400 Bad Request", "篩選條件不正確", "filter")
    usage = body.get("usage", "all")
    if usage not in USAGE_FILTERS:
        raise DirectoryError("400 Bad Request", "用量篩選不正確", "usage")
    sort = body.get("sort", "account")
    if sort not in SORTS:
        raise DirectoryError("400 Bad Request", "排序方式不正確", "sort")
    page = body.get("page", 1)
    page_size = body.get("page_size", 20)
    if type(page) is not int or page < 1:
        raise DirectoryError("400 Bad Request", "頁碼須為正整數", "page")
    if type(page_size) is not int or not 1 <= page_size <= 100:
        raise DirectoryError("400 Bad Request", "每頁數量須為 1 至 100", "page_size")
    return terms, filter_name, usage, sort, page, page_size


def _usage_level(items_used, orders_used, items_limit, orders_limit):
    if items_used is None or orders_used is None:
        return "unknown"
    if ((items_limit >= 0 and items_used > items_limit)
            or (orders_limit >= 0 and orders_used > orders_limit)):
        return "over"
    if ((items_limit > 0 and items_used * 1.0 / items_limit >= 0.8)
            or (orders_limit > 0 and orders_used * 1.0 / orders_limit >= 0.8)):
        return "near"
    return "within"


def _list_dto(row):
    plan, status = row["plan"], row["status"]
    return {
        "user": row["user"],
        "shop_name": _text(row["shop_name"], 120),
        "owner_name": _text(row["owner_name"], 120),
        "email_mask": mask_email(row["email"]),
        "email_present": bool(row["email"]),
        "email_verified": bool(row["email_verified"]),
        "plan": plan, "plan_label": PLAN_LABELS.get(plan, plan or "未知"),
        "status": status, "status_label": STATUS_LABELS.get(status, status or "未知"),
        "until": row["until"],
        "revision": row["revision"],
        "active": bool(row["active"]),
        "effective_plan": row["effective_plan"],
        "created_at": row["created_at"],
        "last_login_at": row["last_login_at"],
        "grants_count": row["grants_count"],
        "usage": {
            "status": row["usage_status"], "level": row["usage_level"],
            "items": {"used": row["items_used"], "limit": row["items_limit"]},
            "orders": {"used": row["orders_used"], "limit": row["orders_limit"]},
        },
    }


def _stats(c, now):
    soon, d14, d30 = now + 7 * 86400, now + 14 * 86400, now + 30 * 86400
    active = "s.until > :now AND s.status IN ('active','trialing')"
    row = c.execute("""SELECT COUNT(*) AS total,
        COALESCE(SUM(CASE WHEN {active} THEN 1 ELSE 0 END),0) AS active,
        COALESCE(SUM(CASE WHEN {active} AND s.plan='trial' THEN 1 ELSE 0 END),0) AS trial,
        COALESCE(SUM(CASE WHEN {active} AND s.plan IN ('starter','pro','max','ultra','business') THEN 1 ELSE 0 END),0) AS subscription,
        COALESCE(SUM(CASE WHEN {active} AND s.until <= :soon THEN 1 ELSE 0 END),0) AS soon,
        COALESCE(SUM(CASE WHEN NOT ({active}) THEN 1 ELSE 0 END),0) AS expired,
        COALESCE(SUM(CASE WHEN s.email_verified=0 THEN 1 ELSE 0 END),0) AS unverified,
        COALESCE(SUM(CASE WHEN s.email_verified=1 THEN 1 ELSE 0 END),0) AS verified,
        COALESCE(SUM(CASE WHEN s.status='deletion_scheduled' THEN 1 ELSE 0 END),0) AS deletion_scheduled,
        COALESCE(SUM(CASE WHEN {active} AND s.until <= :soon THEN 1 ELSE 0 END),0) AS bin_0_7,
        COALESCE(SUM(CASE WHEN {active} AND s.until > :soon AND s.until <= :d14 THEN 1 ELSE 0 END),0) AS bin_8_14,
        COALESCE(SUM(CASE WHEN {active} AND s.until > :d14 AND s.until <= :d30 THEN 1 ELSE 0 END),0) AS bin_15_30,
        COALESCE(SUM(CASE WHEN {active} AND s.until > :d30 THEN 1 ELSE 0 END),0) AS bin_31_plus
        FROM shops s""".format(active=active), {"now": now, "soon": soon, "d14": d14, "d30": d30}).fetchone()
    plans = {plan: 0 for plan in (*PLAN_ORDER, "other")}
    for item in c.execute("SELECT s.plan,COUNT(*) AS n FROM shops s WHERE " + active + " GROUP BY s.plan", {"now": now}):
        key = item["plan"] if item["plan"] in PLAN_ORDER else "other"
        plans[key] += int(item["n"])
    return {
        "scope": "global_all_registered_shops",
        "total": int(row["total"]), "active": int(row["active"]),
        "trial": int(row["trial"]), "subscription": int(row["subscription"]),
        "soon": int(row["soon"]), "expired": int(row["expired"]),
        "unverified": int(row["unverified"]), "verified": int(row["verified"]),
        "deletion_scheduled": int(row["deletion_scheduled"]),
        "active_by_plan": plans,
        "expiry_bins": {"0_7": int(row["bin_0_7"]), "8_14": int(row["bin_8_14"]),
                        "15_30": int(row["bin_15_30"]), "31_plus": int(row["bin_31_plus"])},
    }


def query(app, c, body, role=None):
    terms, filter_name, usage, sort, page, page_size = _validate(body)
    now = app.now()
    soon = now + 7 * 86400
    params = {"now": now, "soon": soon}
    cte = _cte(commercial_policy.active(c), params)
    where = _where(terms, filter_name, usage, params)
    filtered = int(c.execute(cte + " SELECT COUNT(*) FROM enriched b WHERE " + where, params).fetchone()[0])
    pages = max(1, (filtered + page_size - 1) // page_size)
    page = min(page, pages)
    params.update({"limit": page_size, "offset": (page - 1) * page_size})
    rows = c.execute(cte + """ SELECT b.user,b.shop_name,b.owner_name,b.email,b.email_verified,b.plan,b.status,
        b.until,b.revision,b.active,b.effective_plan,b.created_at,b.last_login_at,b.grants_count,
        b.usage_status,b.usage_level,b.items_used,b.items_limit,b.orders_used,b.orders_limit
        FROM enriched b WHERE """ + where + " ORDER BY " + SORTS[sort] +
        " LIMIT :limit OFFSET :offset", params).fetchall()
    return {
        "shops": [_list_dto(row) for row in rows],
        "pagination": {"page": page, "page_size": page_size, "total": filtered, "pages": pages},
        "stats": _stats(c, now),
        "server_time": now,
        "capabilities": {"manage": role != "auditor"},
        "role": role,
    }


def detail(app, c, user, role=None):
    row = c.execute("""SELECT s.user,s.email,s.email_verified,s.plan,s.status,s.until,s.revision,s.document
                       FROM shops s WHERE s.user=?""", (user,)).fetchone()
    if not row:
        raise DirectoryError("404 Not Found", "找不到商戶", "user")
    now = app.now()
    active = row["until"] > now and row["status"] in ("active", "trialing")
    effective_plan = row["plan"] if active else "free"
    policy = commercial_policy.active(c)
    doc = None
    doc_state = "invalid_document"
    try:
        doc = json.loads(row["document"])
        if isinstance(doc, dict) and doc.get("format") == "Tallymint-2":
            doc_state = "managed"
        elif isinstance(doc, dict) and doc.get("format") == "Tallymint-1":
            doc_state = "legacy_encrypted"
    except (TypeError, ValueError, RecursionError):
        doc = None
    modern = doc_state == "managed"
    snapshot = commercial_policy.shop_limits(c, user, row["plan"]) if active else None
    limits = snapshot or commercial_policy.plan_limits(policy, effective_plan, modern)
    items_used = orders_used = shop_name = owner_name = None
    if modern:
        data = doc.get("data") if isinstance(doc, dict) else None
        if isinstance(data, dict):
            shop_name = _text(data.get("name"), 120)
            owner_name = _text(data.get("ownerName"), 120)
            if isinstance(data.get("items"), list):
                items_used = len(data["items"])
            if type(data.get("serial")) is int and data["serial"] >= 0:
                orders_used = data["serial"]
    usage_status = ("available" if modern and items_used is not None and orders_used is not None
                    else "legacy_encrypted" if doc_state == "legacy_encrypted"
                    else "unavailable" if modern else "invalid_document")
    usage_level = _usage_level(items_used, orders_used, limits["items"], limits["orders"])
    trial = c.execute("""SELECT started,until,policy_version,source FROM trial_records WHERE user=?""",
                      (user,)).fetchone()
    last_login = c.execute("SELECT MAX(created) FROM sessions WHERE user=? AND created>0", (user,)).fetchone()[0]
    active_sessions = c.execute("SELECT COUNT(*) FROM sessions WHERE user=? AND expires>?", (user, now)).fetchone()[0]
    grants = c.execute("""SELECT g.id,g.source_type,g.plan,g.benefit,g.effective_start,g.effective_end,
        g.units,g.state,g.created,g.created_by,g.revoked_at,
        COALESCE((SELECT SUM(u.consumed_units) FROM service_usage u WHERE u.grant_id=g.id),0) AS used_units
        FROM entitlement_grants g WHERE g.shop_id=? ORDER BY g.created DESC,g.id DESC LIMIT 51""", (user,)).fetchall()
    payments = c.execute("""SELECT request_id,plan,period_days,payable_minor,currency,status,created,
        submitted_at,reviewed_at,receipt_no FROM billing_requests WHERE shop_id=?
        ORDER BY created DESC,id DESC LIMIT 21""", (user,)).fetchall()
    document_bytes = None
    if modern:
        try:
            document_bytes = len(json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
        except (TypeError, ValueError, UnicodeError, RecursionError):
            document_bytes = None
    return {
        "user": row["user"], "shop_name": shop_name, "owner_name": owner_name,
        "email_mask": mask_email(row["email"]), "email_present": bool(row["email"]),
        "email_verified": bool(row["email_verified"]),
        "plan": row["plan"], "plan_label": PLAN_LABELS.get(row["plan"], row["plan"] or "未知"),
        "status": row["status"], "status_label": STATUS_LABELS.get(row["status"], row["status"] or "未知"),
        "until": row["until"], "revision": row["revision"], "active": active,
        "effective_plan": effective_plan, "document_state": doc_state,
        "created_at": trial["started"] if trial else None, "last_login_at": last_login,
        "trial": dict(trial) if trial else None,
        "entitlement": {"active": active, "effective_plan": effective_plan, "plan": row["plan"],
                        "status": row["status"], "until": row["until"], "limits": limits},
        "usage": {
            "status": usage_status, "level": usage_level,
            "items": {"used": items_used, "limit": limits["items"]},
            "orders": {"used": orders_used, "limit": limits["orders"]},
            "document_bytes": {"used": document_bytes, "limit": app.document_limit(row)},
        },
        "security": {
            "mfa_enabled": bool(c.execute("SELECT 1 FROM factors WHERE login=?", (user,)).fetchone()),
            "active_sessions": int(active_sessions), "last_login_at": last_login,
        },
        "grants": [dict(item) for item in grants[:50]],
        "grants_truncated": len(grants) > 50,
        "recent_payments": [dict(item) for item in payments[:20]],
        "payments_truncated": len(payments) > 20,
        "server_time": now,
        "capabilities": {"manage": role != "auditor"},
        "role": role,
    }
