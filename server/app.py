"""Tallymint single-node cloud API. Keep behind HTTPS; SQLite is the initial single-node database."""

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import sqlite3
import sys
import urllib.error
import urllib.parse

import psycopg

try:
    from . import (
        billing,
        database,
        erasure,
        extensions,
        identity,
        mail,
        objects,
        postgres_runtime,
        security,
        settings,
        storage,
    )
except ImportError:
    import billing, database, erasure, extensions, identity, mail, objects, postgres_runtime, security, settings, storage

init = database.init
db = database.db
now = database.now
audit = database.audit
digest = security.digest
derive = security.derive
client_ip = security.client_ip
rate = security.rate
cookie = security.cookie
auth = security.auth
issue = security.issue
valid_file = security.valid_file
document_allowed = security.document_allowed
USER = settings.USER
EMAIL = settings.EMAIL
HASH = settings.HASH
DOCUMENT_LIMITS = settings.DOCUMENT_LIMITS
finish_erasure = erasure.finish_erasure
delete_images = storage.delete_images


def response(start, status, data, headers=()):
    b = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    start(
        status,
        [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(b))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("Referrer-Policy", "no-referrer"),
            *headers,
        ],
    )
    return [b]


def send_file(start, status, b, mime, headers=()):
    start(
        status,
        [
            ("Content-Type", mime),
            ("Content-Length", str(len(b))),
            ("X-Content-Type-Options", "nosniff"),
            ("X-Frame-Options", "DENY"),
            ("Referrer-Policy", "no-referrer"),
            *headers,
        ],
    )
    return [b]


def payload(e):
    if e.get("CONTENT_TYPE", "").split(";")[0] != "application/json":
        raise ValueError("JSON required")
    n = int(e.get("CONTENT_LENGTH") or 0)
    if n <= 0 or n > 100_000_000:
        raise ValueError("invalid body size")
    p = json.loads(e["wsgi.input"].read(n))
    if not isinstance(p, dict):
        raise ValueError("invalid JSON")
    return p


def public_projection(rows):
    if not isinstance(rows, list) or len(rows) > 2000:
        raise ValueError("invalid shared orders")
    out = {}

    def string(v, n):
        if not isinstance(v, str) or len(v) > n or any(ord(ch) < 32 for ch in v):
            raise ValueError("invalid shared field")
        return v

    def number(v, maximum):
        if type(v) is not int or not 0 <= v <= maximum:
            raise ValueError("invalid shared number")
        return v

    for row in rows:
        if not isinstance(row, dict) or set(row) != {
            "token",
            "expires",
            "order",
            "shop",
            "state",
            "until",
            "ship",
            "total",
            "tracking",
            "lines",
        }:
            raise ValueError("invalid shared order")
        token = row["token"]
        if not isinstance(token, str) or not settings.HASH.fullmatch(token):
            raise ValueError("invalid shared token")
        expiry = number(row["expires"], database.now() + 31 * 86400)
        if expiry <= database.now():
            continue
        if row["state"] not in (
            "hold",
            "paid",
            "sent",
            "expired",
            "cancelled",
            "refunded",
        ):
            raise ValueError("invalid shared state")
        lines = row["lines"]
        if not isinstance(lines, list) or not 1 <= len(lines) <= 500:
            raise ValueError("invalid shared lines")
        safe = []
        for l in lines:
            if not isinstance(l, dict) or set(l) != {
                "name",
                "color",
                "size",
                "qty",
                "price",
            }:
                raise ValueError("invalid shared line")
            qty = number(l["qty"], 9999)
            if not qty:
                raise ValueError("invalid shared quantity")
            safe.append(
                {
                    "name": string(l["name"], 60),
                    "color": string(l["color"], 40),
                    "size": string(l["size"], 30),
                    "qty": qty,
                    "price": number(l["price"], 99999999),
                }
            )
        h = security.digest(token)
        if h in out:
            raise ValueError("duplicate shared token")
        body = {
            "order": string(row["order"], 80),
            "shop": string(row["shop"], 80),
            "state": row["state"],
            "until": number(row["until"], 4102444800),
            "ship": string(row["ship"], 40),
            "total": number(row["total"], 99999999999),
            "tracking": string(row["tracking"], 80) if row["state"] == "sent" else "",
            "lines": safe,
        }
        out[h] = (expiry, json.dumps(body, ensure_ascii=False, separators=(",", ":")))
    return out


def entitlement(r, c=None):
    active = r["until"] > database.now() and r["status"] in ("active", "trialing")
    plan = r["plan"] if active else "free"
    limits = {
        "items": 30
        if plan in ("trial", "free")
        else 500
        if plan == "starter"
        else 2000
        if plan == "pro"
        else 10000,
        "orders": 30 if plan in ("trial", "free") else -1,
    }
    items, orders = extensions.commerce.LIMITS.get(plan, (0, 0))
    frozen = bool(
        c
        and c.execute(
            "SELECT 1 FROM cm_receipts WHERE tenant=? AND action='import' LIMIT 1",
            (r["user"],),
        ).fetchone()
    )
    return {
        "legacy_readonly": frozen,
        "commerce": {
            "items": items,
            "orders": orders,
            "seats": identity.SEATS.get(plan, 0),
        },
        "active": active,
        "plan": plan,
        "status": r["status"],
        "until": r["until"] * 1000,
        "revision": r["revision"],
        "limits": limits,
        "document_storage": {
            "encoded_bytes": security.document_usage(r),
            "limit_bytes": security.document_limit(r),
        },
        "email_verified": bool(r["email_verified"]),
        "stripe_enabled": billing.stripe_enabled(),
    }


def invite(days=90, valid=7):
    if not 1 <= days <= 3660 or not 1 <= valid <= 30:
        raise ValueError("invalid duration")
    token = secrets.token_urlsafe(32)
    with database.db() as c:
        c.execute(
            "INSERT INTO invites VALUES(?,?,?)",
            (
                security.digest(token),
                database.now() + valid * 86400,
                database.now() + days * 86400,
            ),
        )
    return token


def application(e, start):
    path = e.get("PATH_INFO", "")
    method = e.get("REQUEST_METHOD", "GET")

    def send(code, data, headers=()):
        return response(start, code, data, headers)

    if not path.startswith("/api/"):
        if method != "GET":
            return send("405 Method Not Allowed", {"error": "method"})
        name = (
            "index.html"
            if path == "/app"
            or (
                path in ("", "/")
                and "verify" in urllib.parse.parse_qs(e.get("QUERY_STRING", ""))
            )
            else "landing.html"
            if path in ("", "/")
            else "admin.html"
            if path == "/admin"
            else "track.html"
            if path == "/track"
            else path.lstrip("/")
        )
        if name not in {
            "landing.html",
            "index.html",
            "admin.html",
            "track.html",
            "app.webmanifest",
            "sw.js",
            "icon-192.png",
            "icon-512.png",
        }:
            return send("404 Not Found", {"error": "not found"})
        try:
            b = (settings.WEB / name).read_bytes()
        except FileNotFoundError:
            return send("404 Not Found", {"error": "not found"})
        return send_file(
            start,
            "200 OK",
            b,
            mimetypes.guess_type(name)[0] or "application/octet-stream",
            [
                ("Cache-Control", "no-store" if name == "track.html" else "no-cache"),
                (
                    "Content-Security-Policy",
                    "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
                ),
            ],
        )
    if path == "/api/health" and method == "GET":
        try:
            with database.db() as c:
                c.execute("SELECT 1 FROM shops LIMIT 1").fetchone()
        except (sqlite3.Error, psycopg.Error, RuntimeError):
            return send("503 Service Unavailable", {"status": "unavailable"})
        return send(
            "200 OK",
            {
                "status": "ok",
                "database": "postgresql" if postgres_runtime.configured() else "sqlite",
                "image_storage": "s3"
                if os.environ.get("TALLY_S3_BUCKET")
                else "persistent-volume",
            },
        )
    if path == "/api/webhooks/stripe" and method == "POST":
        if not billing.stripe_enabled():
            return send("404 Not Found", {"error": "not found"})
        try:
            return billing.stripe_webhook(e, start, send)
        except (sqlite3.Error, psycopg.Error, RuntimeError):
            return send(
                "503 Service Unavailable", {"error": "資料庫暫時未能處理，請重試"}
            )
        except (ValueError, TypeError):
            return send("400 Bad Request", {"error": "請求格式不符"})
    if method not in ("GET", "POST", "PUT"):
        return send("405 Method Not Allowed", {"error": "method"})
    if method != "GET" and (
        not settings.ORIGIN or e.get("HTTP_ORIGIN") != settings.ORIGIN
    ):
        return send("403 Forbidden", {"error": "來源驗證失敗"})
    try:
        p = payload(e) if method != "GET" else {}
        with database.db() as c:
            if path == "/api/identity" and method == "POST":
                return identity.handle(c, e, p, send)
            if path.startswith("/api/recovery/") and method == "POST":
                return extensions.recovery(
                    sys.modules[__name__], c, e, path.split("/")[-1], p, send
                )
            if path in ("/api/commerce", "/api/staff/commerce"):
                return extensions.desk(
                    sys.modules[__name__], c, e, path, method, p, send
                )
            if path == "/api/public/order" and method == "POST":
                token = p.get("token")
                if not security.rate(c, "public:" + security.client_ip(e), 90):
                    return send("429 Too Many Requests", {"error": "請稍後再試"})
                if not isinstance(token, str) or not settings.HASH.fullmatch(token):
                    return send("404 Not Found", {"error": "連結無效或已過期"})
                row = c.execute(
                    "SELECT body FROM public_orders WHERE hash=? AND expires>?",
                    (security.digest(token), database.now()),
                ).fetchone()
                if not row:
                    return send("404 Not Found", {"error": "連結無效或已過期"})
                body = json.loads(row["body"])
                if body["state"] == "hold" and body["until"] <= database.now():
                    body["state"] = "expired"
                return send("200 OK", body)
            if path == "/api/auth/verify/confirm" and method == "POST":
                token = p.get("token")
                if not isinstance(token, str) or not 20 <= len(token) <= 200:
                    return send("400 Bad Request", {"error": "驗證連結無效或已過期"})
                c.execute("BEGIN IMMEDIATE")
                row = c.execute(
                    "SELECT user FROM email_tokens WHERE hash=? AND kind='verify' AND expires>?",
                    (security.digest(token), database.now()),
                ).fetchone()
                if not row:
                    c.rollback()
                    return send("400 Bad Request", {"error": "驗證連結無效或已過期"})
                c.execute(
                    "UPDATE shops SET email_verified=1 WHERE user=?", (row["user"],)
                )
                c.execute(
                    "DELETE FROM email_tokens WHERE hash=?", (security.digest(token),)
                )
                database.audit(
                    c, "email.verified", row["user"], "email address verified"
                )
                c.commit()
                return send("200 OK", {"ok": True})
            if path in ("/api/register", "/api/login") and method == "POST":
                u, pw = p.get("user"), p.get("password")
                if (
                    not isinstance(u, str)
                    or not settings.USER.fullmatch(u)
                    or not isinstance(pw, str)
                    or not 10 <= len(pw) <= 200
                ):
                    return send("400 Bad Request", {"error": "帳號或密碼格式不符"})
                if not security.rate(c, "user:" + u) or not security.rate(
                    c, "ip:" + security.client_ip(e)
                ):
                    return send("429 Too Many Requests", {"error": "請稍後再試"})
                if path.endswith("register"):
                    f, token, email = (
                        p.get("file"),
                        p.get("invite", ""),
                        p.get("email", ""),
                    )
                    require_verify = (
                        os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION", "0") == "1"
                    )
                    if not isinstance(token, str) or len(token) > 200:
                        return send("400 Bad Request", {"error": "邀請碼格式不符"})
                    if (
                        not security.valid_file(f, u)
                        or not isinstance(email, str)
                        or len(email) > 254
                        or (email and not settings.EMAIL.fullmatch(email))
                        or (require_verify and not settings.EMAIL.fullmatch(email))
                    ):
                        return send(
                            "400 Bad Request", {"error": "店舖資料或電郵格式不符"}
                        )
                    if len(f["blob"]) > settings.DOCUMENT_LIMITS["trial"]:
                        return send(
                            "413 Content Too Large",
                            {"error": "試用店舖加密資料容量超出上限"},
                        )
                    if require_verify and not mail.mail_ready():
                        return send(
                            "503 Service Unavailable",
                            {"error": "電郵驗證已啟用，但 SMTP 郵件服務尚未設定"},
                        )
                    c.execute("BEGIN IMMEDIATE")
                    open_signup = os.environ.get("TALLY_OPEN_SIGNUP", "0") == "1"
                    inv = (
                        c.execute(
                            "SELECT * FROM invites WHERE hash=? AND expires>? AND until>?",
                            (security.digest(token), database.now(), database.now()),
                        ).fetchone()
                        if token
                        else None
                    )
                    if (
                        (not open_signup and not inv)
                        or c.execute(
                            "SELECT 1 FROM erasure_jobs WHERE shop=?", (u,)
                        ).fetchone()
                        or c.execute(
                            "SELECT 1 FROM shops WHERE user=?", (u,)
                        ).fetchone()
                    ):
                        c.rollback()
                        return send("409 Conflict", {"error": "邀請碼無效或帳號已存在"})
                    salt = secrets.token_bytes(16)
                    pw_hash = security.derive(pw, salt)
                    until = inv["until"] if inv else database.now() + 14 * 86400
                    verified = 0 if require_verify else 1
                    c.execute(
                        "INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,email_verified,plan,status) VALUES(?,?,?,?,?,?,1,?,?,'trial','trialing')",
                        (
                            u,
                            salt.hex(),
                            pw_hash,
                            json.dumps(f, separators=(",", ":")),
                            f["iv"],
                            until,
                            email,
                            verified,
                        ),
                    )
                    verify_token = ""
                    if require_verify:
                        verify_token = secrets.token_urlsafe(32)
                        c.execute(
                            "INSERT INTO email_tokens VALUES(?,?,?,?)",
                            (
                                security.digest(verify_token),
                                u,
                                "verify",
                                database.now() + 86400,
                            ),
                        )
                    if inv:
                        c.execute(
                            "DELETE FROM invites WHERE hash=?",
                            (security.digest(token),),
                        )
                    h = security.issue(c, u, e)
                    c.commit()
                    r = c.execute("SELECT * FROM shops WHERE user=?", (u,)).fetchone()
                    if require_verify:
                        try:
                            mail.send_email(
                                email,
                                "驗證你的 Tallymint 店舖電郵",
                                f"你好！請開啟以下連結完成電郵驗證（24 小時內有效）：\n\n{mail.verify_url(verify_token)}\n\n如果你沒有建立 Tallymint 帳戶，請忽略此郵件。",
                            )
                        except Exception:
                            return send(
                                "503 Service Unavailable",
                                {
                                    "error": "帳戶已建立，但驗證郵件未能寄出；請登入後重新發送驗證郵件"
                                },
                                [h],
                            )
                    return send(
                        "201 Created",
                        {"file": f, "revision": 1, "entitlement": entitlement(r)},
                        [h],
                    )
                r = c.execute("SELECT * FROM shops WHERE user=?", (u,)).fetchone()
                candidate = security.derive(
                    pw, bytes.fromhex(r["salt"]) if r else bytes(16)
                )
                if not r or not hmac.compare_digest(candidate, r["pw"]):
                    return send("401 Unauthorized", {"error": "帳號或密碼錯誤"})
                # Recheck the verifier before issuing a session; password rotation may have raced.
                c.execute("BEGIN IMMEDIATE")
                current = c.execute("SELECT * FROM shops WHERE user=?", (u,)).fetchone()
                if (
                    not current
                    or current["pw"] != r["pw"]
                    or current["salt"] != r["salt"]
                ):
                    c.rollback()
                    return send("401 Unauthorized", {"error": "帳號或密碼錯誤"})
                if not identity.verify(c, u, p.get("mfa")):
                    c.rollback()
                    return send(
                        "403 Forbidden",
                        {"error": "請輸入有效雙重驗證碼或備用碼", "mfa_required": True},
                    )
                h = security.issue(c, u, e)
                c.commit()
                return send(
                    "200 OK",
                    {
                        "file": json.loads(current["document"]),
                        "revision": current["revision"],
                        "entitlement": entitlement(current, c),
                    },
                    [h],
                )
            if path == "/api/logout" and method == "POST":
                _, token = security.auth(c, e)
                if token:
                    c.execute(
                        "DELETE FROM sessions WHERE hash=?", (security.digest(token),)
                    )
                return send("200 OK", {"ok": True}, [security.cookie()])
            if path.startswith("/api/admin/"):
                if not security.admin_ok(e):
                    return send("403 Forbidden", {"error": "管理員驗證失敗"})
                if not security.rate(c, "admin:" + security.client_ip(e), 120):
                    return send(
                        "429 Too Many Requests", {"error": "管理操作太頻繁，請稍後再試"}
                    )
                if path == "/api/admin/shops" and method == "GET":
                    rows = c.execute(
                        "SELECT user,email,email_verified,plan,status,until,revision,stripe_customer,stripe_subscription FROM shops ORDER BY user LIMIT 1000"
                    ).fetchall()
                    return send("200 OK", {"shops": [dict(x) for x in rows]})
                if path == "/api/admin/audit" and method == "GET":
                    rows = c.execute(
                        "SELECT id,created,action,target,detail FROM admin_audit ORDER BY id DESC LIMIT 200"
                    ).fetchall()
                    return send("200 OK", {"events": [dict(x) for x in rows]})
                if path == "/api/admin/invites" and method == "POST":
                    days = int(p.get("days", 90))
                    valid = int(p.get("valid", 7))
                    if not 1 <= days <= 3660 or not 1 <= valid <= 30:
                        return send("400 Bad Request", {"error": "邀請期限不正確"})
                    code = invite(days, valid)
                    database.audit(
                        c,
                        "invite.create",
                        "-",
                        f"trial_days={days}; valid_days={valid}",
                    )
                    return send(
                        "201 Created",
                        {"invite": code, "valid_days": valid, "trial_days": days},
                    )
                if path == "/api/admin/licenses" and method == "POST":
                    u, plan, days, valid = (
                        p.get("user"),
                        p.get("plan"),
                        p.get("days"),
                        p.get("valid", 7),
                    )
                    if (
                        not isinstance(u, str)
                        or not settings.USER.fullmatch(u)
                        or plan not in settings.PLANS
                        or type(days) is not int
                        or not 1 <= days <= 3660
                        or type(valid) is not int
                        or not 1 <= valid <= 30
                    ):
                        return send("400 Bad Request", {"error": "授權設定不正確"})
                    code = "TM-" + secrets.token_urlsafe(24)
                    created = database.now()
                    c.execute("BEGIN IMMEDIATE")
                    if not c.execute(
                        "SELECT 1 FROM shops WHERE user=?", (u,)
                    ).fetchone():
                        c.rollback()
                        return send("404 Not Found", {"error": "找不到店舖"})
                    c.execute(
                        "INSERT INTO license_codes VALUES(?,?,?,?,?,?,NULL)",
                        (
                            security.digest(code),
                            u,
                            plan,
                            days,
                            created + valid * 86400,
                            created,
                        ),
                    )
                    database.audit(
                        c,
                        "license.create",
                        u,
                        f"plan={plan}; days={days}; valid_days={valid}",
                    )
                    c.commit()
                    return send(
                        "201 Created",
                        {
                            "code": code,
                            "user": u,
                            "plan": plan,
                            "days": days,
                            "expires": created + valid * 86400,
                        },
                    )
                if (
                    path.startswith("/api/admin/shops/")
                    and path.endswith("/grant")
                    and method == "POST"
                ):
                    u = path.split("/")[4]
                    days = int(p.get("days", 30))
                    plan = p.get("plan", "pro")
                    if (
                        not settings.USER.fullmatch(u)
                        or not 1 <= days <= 3660
                        or plan not in (*settings.PLANS, "trial")
                    ):
                        return send("400 Bad Request", {"error": "設定不正確"})
                    c.execute("BEGIN IMMEDIATE")
                    if not c.execute(
                        "UPDATE shops SET until=max(until,?)+?,plan=?,status='active' WHERE user=?",
                        (database.now(), days * 86400, plan, u),
                    ).rowcount:
                        c.rollback()
                        return send("404 Not Found", {"error": "找不到店舖"})
                    database.audit(c, "shop.grant", u, f"plan={plan}; days={days}")
                    c.commit()
                    return send("200 OK", {"ok": True})
                return send("404 Not Found", {"error": "not found"})
            if path.startswith("/api/images/") and method == "GET":
                r, _ = security.auth(c, e)
                if not r:
                    return send("401 Unauthorized", {"error": "請先登入"})
                if (
                    os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION", "0") == "1"
                    and not r["email_verified"]
                ):
                    return send("403 Forbidden", {"error": "請先驗證帳戶電郵"})
                parts = path.split("/")
                if (
                    len(parts) != 5
                    or parts[3] != r["user"]
                    or not re.fullmatch(r"[a-f0-9]{64}", parts[4])
                ):
                    return send("404 Not Found", {"error": "not found"})
                try:
                    b, m = storage.load_image(r["user"], parts[4])
                except Exception:
                    return send(
                        "503 Service Unavailable", {"error": "圖片儲存服務暫時不可用"}
                    )
                if b is None:
                    return send("404 Not Found", {"error": "找不到圖片"})
                return send_file(
                    start,
                    "200 OK",
                    b,
                    m,
                    [
                        ("Cache-Control", "private, no-store"),
                        ("ETag", '"' + parts[4] + '"'),
                    ],
                )
            r, token = security.auth(c, e)
            if not r:
                return send("401 Unauthorized", {"error": "請重新登入"})
            require_verify = (
                os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION", "0") == "1"
            )
            allowed_unverified = {
                "/api/auth/verify/request",
                "/api/entitlement",
                "/api/logout",
                "/api/account/delete",
                "/api/auth/password/change",
                "/api/auth/sessions",
                "/api/auth/sessions/revoke",
            }
            if (
                require_verify
                and not r["email_verified"]
                and path not in allowed_unverified
            ):
                return send(
                    "403 Forbidden",
                    {"error": "請先驗證帳戶電郵，完成後才可使用店舖功能"},
                )
            if path == "/api/auth/sessions" and method == "GET":
                rows = c.execute(
                    "SELECT session_id,created,expires,device,hash FROM sessions WHERE user=? AND expires>? ORDER BY (hash=?) DESC,created DESC,session_id LIMIT 51",
                    (r["user"], database.now(), security.digest(token)),
                ).fetchall()
                return send(
                    "200 OK",
                    {
                        "sessions": [
                            {
                                "id": x["session_id"],
                                "created": x["created"],
                                "expires": x["expires"],
                                "device": x["device"] or "舊版登入",
                                "current": hmac.compare_digest(
                                    x["hash"], security.digest(token)
                                ),
                            }
                            for x in rows[:50]
                        ],
                        "truncated": len(rows) > 50,
                    },
                )
            if path == "/api/auth/sessions/revoke" and method == "POST":
                target = p.get("id")
                all_others = p.get("all_others") is True
                if (all_others and set(p) != {"all_others"}) or (
                    not all_others
                    and (
                        set(p) != {"id"}
                        or not isinstance(target, str)
                        or not re.fullmatch(r"[0-9a-f]{32}", target)
                    )
                ):
                    return send("400 Bad Request", {"error": "裝置識別碼不正確"})
                if not security.rate(c, "sessions:" + r["user"], 30):
                    return send("429 Too Many Requests", {"error": "請稍後再試"})
                c.execute("BEGIN IMMEDIATE")
                current, _ = security.auth(c, e)
                if not current:
                    c.rollback()
                    return send("401 Unauthorized", {"error": "請重新登入"})
                own = security.digest(token)
                if all_others:
                    removed = c.execute(
                        "DELETE FROM sessions WHERE user=? AND hash<>?",
                        (r["user"], own),
                    ).rowcount
                else:
                    removed = c.execute(
                        "DELETE FROM sessions WHERE user=? AND session_id=? AND hash<>? AND expires>?",
                        (r["user"], target, own, database.now()),
                    ).rowcount
                    if not removed:
                        c.rollback()
                        return send("404 Not Found", {"error": "找不到其他有效登入"})
                c.commit()
                return send("200 OK", {"ok": True, "revoked": removed})
            if path == "/api/auth/verify/request" and method == "POST":
                if r["email_verified"]:
                    return send("200 OK", {"ok": True, "verified": True})
                if not r["email"] or not mail.mail_ready():
                    return send(
                        "503 Service Unavailable",
                        {"error": "未設定有效聯絡電郵或郵件服務"},
                    )
                if not security.rate(c, "verify:" + r["user"], 3):
                    return send(
                        "429 Too Many Requests",
                        {"error": "驗證郵件發送太頻繁，請稍後再試"},
                    )
                verify_token = secrets.token_urlsafe(32)
                c.execute("DELETE FROM email_tokens WHERE expires<?", (database.now(),))
                c.execute(
                    "DELETE FROM email_tokens WHERE user=? AND kind='verify'",
                    (r["user"],),
                )
                c.execute(
                    "INSERT INTO email_tokens VALUES(?,?,?,?)",
                    (
                        security.digest(verify_token),
                        r["user"],
                        "verify",
                        database.now() + 86400,
                    ),
                )
                try:
                    mail.send_email(
                        r["email"],
                        "驗證你的 Tallymint 店舖電郵",
                        f"請開啟以下連結完成電郵驗證（24 小時內有效）：\n\n{mail.verify_url(verify_token)}",
                    )
                except Exception:
                    return send(
                        "503 Service Unavailable",
                        {"error": "驗證郵件未能寄出，請稍後重試"},
                    )
                return send("200 OK", {"ok": True})
            if path == "/api/auth/password/change" and method == "POST":
                old, new = p.get("current_password"), p.get("new_password")
                f, rev = p.get("file"), p.get("revision")
                if (
                    not isinstance(old, str)
                    or not 10 <= len(old) <= 200
                    or not isinstance(new, str)
                    or not 10 <= len(new) <= 200
                    or not security.valid_file(f, r["user"])
                    or type(rev) is not int
                    or rev < 1
                ):
                    return send("400 Bad Request", {"error": "密碼或加密資料格式不符"})
                if not security.rate(c, "password:" + r["user"], 5):
                    return send(
                        "429 Too Many Requests", {"error": "更改密碼太頻繁，請稍後再試"}
                    )
                candidate = security.derive(old, bytes.fromhex(r["salt"]))
                if not hmac.compare_digest(candidate, r["pw"]):
                    return send("403 Forbidden", {"error": "目前密碼不正確"})
                c.execute("BEGIN IMMEDIATE")
                current, _ = security.auth(c, e)
                if not current or current["pw"] != r["pw"]:
                    c.rollback()
                    return send("401 Unauthorized", {"error": "請重新登入"})
                if current["revision"] != rev:
                    c.rollback()
                    return send(
                        "409 Conflict",
                        {"error": "店舖資料已在其他裝置更新，請先同步後再更改密碼"},
                    )
                if not security.document_allowed(current, f):
                    c.rollback()
                    return send(
                        "413 Content Too Large",
                        {
                            "error": "加密資料容量超出方案上限；請保留原資料大小後再更改密碼"
                        },
                    )
                if not identity.verify(c, r["user"], p.get("mfa")):
                    c.rollback()
                    return send(
                        "403 Forbidden",
                        {"error": "請輸入有效雙重驗證碼或備用碼", "mfa_required": True},
                    )
                extensions.invalidate(c, r["user"])
                salt = secrets.token_bytes(16)
                pw_hash = security.derive(new, salt)
                c.execute(
                    "UPDATE shops SET salt=?,pw=?,document=?,iv=?,revision=revision+1 WHERE user=? AND revision=?",
                    (
                        salt.hex(),
                        pw_hash,
                        json.dumps(f, separators=(",", ":")),
                        f["iv"],
                        r["user"],
                        rev,
                    ),
                )
                c.execute(
                    "DELETE FROM sessions WHERE user=? AND hash<>?",
                    (r["user"], security.digest(token)),
                )
                c.commit()
                return send("200 OK", {"ok": True, "revision": rev + 1})
            if (
                method == "POST"
                and path in ("/api/images", "/api/account/delete")
                and p.get("expected_shop") != r["user"]
            ):
                return send(
                    "409 Conflict", {"error": "店舖已切換或版本過舊，請重新載入"}
                )
            if path == "/api/account/delete" and method == "POST":
                pw = p.get("password")
                if (
                    not isinstance(pw, str)
                    or not 10 <= len(pw) <= 200
                    or not security.rate(c, "delete:" + r["user"], 3)
                ):
                    return send("400 Bad Request", {"error": "請核對密碼或稍後再試"})
                if not hmac.compare_digest(
                    security.derive(pw, bytes.fromhex(r["salt"])), r["pw"]
                ):
                    return send("403 Forbidden", {"error": "目前密碼不正確"})
                c.execute("BEGIN IMMEDIATE")
                current, _ = security.auth(c, e)
                if not current or current["pw"] != r["pw"]:
                    c.rollback()
                    return send("401 Unauthorized", {"error": "請重新登入"})
                r = current
                if not identity.verify(c, r["user"], p.get("mfa")):
                    c.rollback()
                    return send(
                        "403 Forbidden",
                        {"error": "請輸入有效雙重驗證碼或備用碼", "mfa_required": True},
                    )
                subscription = (
                    r["stripe_subscription"]
                    if r["status"] in ("active", "trialing", "past_due", "unpaid")
                    else ""
                )
                if subscription and not billing.stripe_enabled():
                    c.rollback()
                    return send(
                        "409 Conflict", {"error": "請先聯絡管理員核對訂閱及取消安排"}
                    )
                c.execute(
                    "INSERT INTO erasure_jobs VALUES(?,?,?)",
                    (r["user"], subscription, database.now()),
                )
                database.audit(
                    c,
                    "shop.delete",
                    security.digest(r["user"])[:16],
                    "merchant-requested account deletion; encrypted backups expire within 14 days",
                )
                c.execute("DELETE FROM sessions WHERE user=?", (r["user"],))
                c.execute("DELETE FROM operations WHERE user=?", (r["user"],))
                c.execute("DELETE FROM email_tokens WHERE user=?", (r["user"],))
                c.execute("DELETE FROM license_codes WHERE user=?", (r["user"],))
                c.execute("DELETE FROM shops WHERE user=?", (r["user"],))
                c.commit()
                done = erasure.finish_erasure(r["user"])
                return send(
                    "200 OK" if done else "202 Accepted",
                    {
                        "ok": True,
                        "cleanup_pending": not done,
                        "backup_retention_days": 14,
                    },
                    [security.cookie()],
                )
            if path == "/api/shop" and method == "GET":
                return send(
                    "200 OK",
                    {"file": json.loads(r["document"]), "revision": r["revision"]},
                )
            if path == "/api/shop" and method == "PUT":
                f, rev, op = p.get("file"), p.get("revision"), p.get("operation_id")
                if not security.rate(c, "write:" + r["user"], 120):
                    return send(
                        "429 Too Many Requests", {"error": "同步操作太頻繁，請稍後再試"}
                    )
                if (
                    not security.valid_file(f, r["user"])
                    or type(rev) is not int
                    or rev < 1
                    or not isinstance(op, str)
                    or not re.fullmatch(
                        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                        op,
                    )
                ):
                    return send("400 Bad Request", {"error": "同步資料格式不符"})
                fingerprint = security.digest(
                    json.dumps(p, sort_keys=True, separators=(",", ":"))
                )
                c.execute("BEGIN IMMEDIATE")
                current, _ = security.auth(c, e)
                if not current:
                    c.rollback()
                    return send("401 Unauthorized", {"error": "請重新登入"})
                if require_verify and not current["email_verified"]:
                    c.rollback()
                    return send("403 Forbidden", {"error": "請先驗證帳戶電郵"})
                receipt = c.execute(
                    "SELECT committed_revision,request_hash FROM operations WHERE user=? AND op_id=?",
                    (r["user"], op),
                ).fetchone()
                if receipt:
                    if (
                        receipt["committed_revision"] is None
                        or receipt["request_hash"] != fingerprint
                    ):
                        c.rollback()
                        return send(
                            "409 Conflict",
                            {"error": "同步操作識別碼已使用，請重新載入並核對資料"},
                        )
                    c.commit()
                    return send(
                        "200 OK",
                        {
                            "ok": True,
                            "revision": receipt["committed_revision"],
                            "duplicate": True,
                        },
                    )
                if c.execute(
                    "SELECT 1 FROM cm_receipts WHERE tenant=? AND action='import' LIMIT 1",
                    (r["user"],),
                ).fetchone():
                    c.rollback()
                    return send(
                        "409 Conflict",
                        {"error": "已匯入營運中心，舊清單僅供查閱及匯出"},
                    )
                if current["revision"] != rev:
                    c.rollback()
                    return send(
                        "409 Conflict",
                        {
                            "error": "另一部裝置已更新資料",
                            "file": json.loads(current["document"]),
                            "revision": current["revision"],
                        },
                    )
                if current["until"] <= database.now() or current["status"] not in (
                    "active",
                    "trialing",
                ):
                    c.rollback()
                    return send(
                        "402 Payment Required",
                        {"error": "試用或訂閱已到期，請更新方案"},
                    )
                if not security.document_allowed(current, f):
                    c.rollback()
                    return send(
                        "413 Content Too Large",
                        {"error": "加密資料容量超出方案上限，請縮減資料或升級方案"},
                    )
                if (
                    "public_orders" not in p
                    and c.execute(
                        "SELECT 1 FROM public_orders WHERE user=? AND expires>?",
                        (r["user"], database.now()),
                    ).fetchone()
                ):
                    c.rollback()
                    return send("409 Conflict", {"error": "請更新客戶端以同步查單連結"})
                if "public_orders" in p:
                    shared = public_projection(p["public_orders"])
                    if (
                        shared
                        and c.execute(
                            "SELECT 1 FROM share_blocks WHERE shop=? AND until>?",
                            (r["user"], database.now()),
                        ).fetchone()
                    ):
                        c.rollback()
                        return send(
                            "409 Conflict",
                            {"error": "還原後暫停分享，請移除查單連結再同步"},
                        )
                    c.execute(
                        "DELETE FROM public_orders WHERE expires<=?", (database.now(),)
                    )
                    for h, (expiry, body) in shared.items():
                        existing = c.execute(
                            "SELECT user,expires FROM public_orders WHERE hash=?", (h,)
                        ).fetchone()
                        if existing and (
                            existing["user"] != r["user"]
                            or expiry > existing["expires"]
                        ):
                            c.rollback()
                            return send(
                                "409 Conflict", {"error": "查單連結衝突，請重新產生"}
                            )
                    c.execute("DELETE FROM public_orders WHERE user=?", (r["user"],))
                    c.executemany(
                        "INSERT INTO public_orders VALUES(?,?,?,?)",
                        [
                            (h, r["user"], expiry, body)
                            for h, (expiry, body) in shared.items()
                        ],
                    )
                c.execute(
                    "UPDATE shops SET document=?,iv=?,revision=revision+1 WHERE user=? AND revision=?",
                    (json.dumps(f, separators=(",", ":")), f["iv"], r["user"], rev),
                )
                c.execute(
                    "INSERT INTO operations(user,op_id,created,committed_revision,request_hash) VALUES(?,?,?,?,?)",
                    (r["user"], op, database.now(), rev + 1, fingerprint),
                )
                c.execute(
                    "DELETE FROM operations WHERE created<?",
                    (database.now() - 30 * 86400,),
                )
                c.commit()
                return send("200 OK", {"ok": True, "revision": rev + 1})
            if path == "/api/images" and method == "POST":
                if not entitlement(r)["active"]:
                    return send(
                        "402 Payment Required", {"error": "授權已到期，請聯絡管理員"}
                    )
                if not security.rate(c, "images:" + r["user"], 120):
                    return send(
                        "429 Too Many Requests", {"error": "圖片上傳太頻繁，請稍後再試"}
                    )
                data = p.get("data")
                if not isinstance(data, str) or len(data) > 17_000_000:
                    return send("400 Bad Request", {"error": "圖片太大"})
                m = re.fullmatch(
                    r"data:(image/jpeg|image/png|image/webp);base64,([A-Za-z0-9+/=]+)",
                    data,
                )
                if not m:
                    return send("400 Bad Request", {"error": "圖片格式不支援"})
                b = base64.b64decode(m.group(2), validate=True)
                mime = m.group(1)
                valid = (
                    (mime == "image/jpeg" and b.startswith(b"\xff\xd8\xff"))
                    or (mime == "image/png" and b.startswith(b"\x89PNG\r\n\x1a\n"))
                    or (
                        mime == "image/webp"
                        and b.startswith(b"RIFF")
                        and b[8:12] == b"WEBP"
                    )
                )
                if not valid or len(b) > 12_000_000:
                    return send("400 Bad Request", {"error": "圖片內容不正確"})
                h = hashlib.sha256(b).hexdigest()
                c.execute("BEGIN IMMEDIATE")
                current, _ = security.auth(c, e)
                if not current or not entitlement(current)["active"]:
                    c.rollback()
                    return send("403 Forbidden", {"error": "請重新登入並核對方案"})
                cap = {
                    "trial": 60,
                    "starter": 1000,
                    "pro": 4000,
                    "business": 20000,
                }.get(current["plan"], 60)
                if not c.execute(
                    "SELECT 1 FROM image_index WHERE shop=? LIMIT 1", (r["user"],)
                ).fetchone():
                    bucket = os.environ.get("TALLY_S3_BUCKET")
                    try:
                        existing = list(
                            objects.names(
                                r["user"],
                                settings.DATA,
                                bucket,
                                storage.s3() if bucket else None,
                            )
                        )
                    except Exception:
                        c.rollback()
                        return send(
                            "503 Service Unavailable", {"error": "無法核對圖片清單"}
                        )
                    if existing:
                        c.executemany(
                            "INSERT INTO image_index VALUES(?,?)",
                            [(r["user"], name) for name in existing],
                        )
                if not c.execute(
                    "SELECT 1 FROM image_index WHERE shop=? AND object_hash=?",
                    (r["user"], h),
                ).fetchone():
                    if (
                        c.execute(
                            "SELECT count(*) FROM image_index WHERE shop=?",
                            (r["user"],),
                        ).fetchone()[0]
                        >= cap
                    ):
                        c.rollback()
                        return send(
                            "413 Content Too Large", {"error": "商品圖片已達方案上限"}
                        )
                    c.execute("INSERT INTO image_index VALUES(?,?)", (r["user"], h))
                try:
                    storage.store_image(r["user"], h, b, mime)
                    c.commit()
                except Exception:
                    return send(
                        "503 Service Unavailable", {"error": "圖片儲存服務暫時不可用"}
                    )
                return send(
                    "201 Created", {"url": f"/api/images/{r['user']}/{h}", "hash": h}
                )
            if path == "/api/licenses/redeem" and method == "POST":
                code = p.get("code")
                if not isinstance(code, str) or not 20 <= len(code) <= 100:
                    return send("400 Bad Request", {"error": "授權碼無效"})
                if not security.rate(c, "redeem:" + r["user"], 10):
                    return send("429 Too Many Requests", {"error": "請稍後再試"})
                c.execute("BEGIN IMMEDIATE")
                if not security.auth(c, e)[0]:
                    c.rollback()
                    return send("401 Unauthorized", {"error": "請重新登入"})
                row = c.execute(
                    "SELECT * FROM license_codes WHERE hash=? AND user=? AND expires>? AND redeemed IS NULL",
                    (security.digest(code.strip()), r["user"], database.now()),
                ).fetchone()
                if not row:
                    c.rollback()
                    return send(
                        "409 Conflict",
                        {"error": "授權碼無效、過期、已使用或不屬於此店舖"},
                    )
                c.execute(
                    "UPDATE shops SET until=max(until,?)+?,plan=?,status='active' WHERE user=?",
                    (database.now(), row["days"] * 86400, row["plan"], r["user"]),
                )
                c.execute(
                    "UPDATE license_codes SET redeemed=? WHERE hash=?",
                    (database.now(), row["hash"]),
                )
                database.audit(
                    c,
                    "license.redeem",
                    r["user"],
                    f"plan={row['plan']}; days={row['days']}",
                )
                updated = c.execute(
                    "SELECT * FROM shops WHERE user=?", (r["user"],)
                ).fetchone()
                c.commit()
                return send("200 OK", {"entitlement": entitlement(updated, c)})
            if path == "/api/entitlement" and method == "GET":
                return send("200 OK", entitlement(r, c))
            if path.startswith("/api/billing/") and not billing.stripe_enabled():
                return send(
                    "404 Not Found",
                    {"error": "自動付款未啟用，請聯絡 Tallymint 管理員"},
                )
            if path == "/api/billing/checkout" and method == "POST":
                if r["stripe_subscription"] and r["status"] in (
                    "active",
                    "trialing",
                    "past_due",
                    "unpaid",
                ):
                    return send(
                        "409 Conflict",
                        {
                            "error": "已有有效或待處理訂閱，請使用訂閱管理頁更改方案，避免重複收費"
                        },
                    )
                plan = p.get("plan")
                if plan not in settings.PLANS:
                    return send("400 Bad Request", {"error": "方案不正確"})
                price = os.environ.get("STRIPE_PRICE_" + plan.upper(), "")
                if not price:
                    return send(
                        "503 Service Unavailable", {"error": "此訂閱方案尚未設定"}
                    )
                params = {
                    "mode": "subscription",
                    "success_url": settings.ORIGIN + "/?billing=success",
                    "cancel_url": settings.ORIGIN + "/?billing=cancel",
                    "client_reference_id": r["user"],
                    "metadata[shop_user]": r["user"],
                    "metadata[plan]": plan,
                    "line_items[0][price]": price,
                    "line_items[0][quantity]": "1",
                    "subscription_data[metadata][shop_user]": r["user"],
                }
                if r["stripe_customer"]:
                    params["customer"] = r["stripe_customer"]
                elif r["email"]:
                    params["customer_email"] = r["email"]
                return send(
                    "200 OK",
                    {"url": billing.stripe_request("checkout/sessions", params)["url"]},
                )
            if path == "/api/billing/portal" and method == "POST":
                if not r["stripe_customer"]:
                    return send("400 Bad Request", {"error": "尚未建立付款紀錄"})
                url = billing.stripe_request(
                    "billing_portal/sessions",
                    {
                        "customer": r["stripe_customer"],
                        "return_url": settings.ORIGIN + "/",
                    },
                )["url"]
                return send("200 OK", {"url": url})
            return send("404 Not Found", {"error": "not found"})
    except (ValueError, TypeError, UnicodeError, json.JSONDecodeError):
        return send("400 Bad Request", {"error": "請求格式不符"})
    except RuntimeError:
        return send("503 Service Unavailable", {"error": "服務暫時未能處理，請重試"})
    except urllib.error.HTTPError as ex:
        try:
            msg = json.loads(ex.read()).get("error", {}).get("message", "付款服務錯誤")
        except Exception:
            msg = "付款服務錯誤"
        return send("502 Bad Gateway", {"error": msg})
    except (urllib.error.URLError, TimeoutError):
        return send("503 Service Unavailable", {"error": "外部服務暫時不可用"})
    except (sqlite3.Error, psycopg.Error):
        return send("503 Service Unavailable", {"error": "資料庫暫時未能處理，請重試"})


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    a = sub.add_parser("invite")
    a.add_argument("--days", type=int, default=14)
    a.add_argument("--valid", type=int, default=7)
    a = sub.add_parser("renew")
    a.add_argument("user")
    a.add_argument("--days", type=int, required=True)
    a = sub.add_parser("retry-erasure")
    a.add_argument("user")
    a.add_argument("--offline", required=True, action="store_true")
    args = p.parse_args()
    init()
    if args.command == "retry-erasure":
        if not settings.USER.fullmatch(args.user) or not erasure.finish_erasure(
            args.user
        ):
            raise SystemExit("Pending cleanup needs operator reconciliation")

    if args.command == "invite":
        print(invite(args.days, args.valid))
    elif args.command == "renew":
        if not 1 <= args.days <= 3660:
            raise SystemExit("invalid days")
        with database.db() as c:
            if not c.execute(
                "UPDATE shops SET until=max(until,?)+?,status='active' WHERE user=?",
                (database.now(), args.days * 86400, args.user),
            ).rowcount:
                raise SystemExit("unknown shop")
