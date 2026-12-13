"""Owner second factor and tenant-scoped, commerce-only staff credentials."""

import base64
import hashlib
import hmac
import os
import re
import secrets
import struct
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

TABLES = (
    ("owner_mfa_v1", ("shop", "secret", "last_step"), ("shop",)),
    (
        "staff_v1",
        ("shop", "actor", "login", "role", "salt", "verifier"),
        ("shop", "actor"),
    ),
)
EPHEMERAL = (
    "pending_mfa_v1",
    "backup_codes_v1",
    "staff_invites_v1",
    "staff_sessions_v1",
)
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS owner_mfa_v1 (
       shop TEXT PRIMARY KEY REFERENCES shops("user") ON DELETE CASCADE,
       secret TEXT NOT NULL, last_step BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS staff_v1 (
       shop TEXT NOT NULL REFERENCES shops("user") ON DELETE CASCADE,
       actor TEXT NOT NULL, login TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('stock','sales')),
       salt TEXT NOT NULL, verifier TEXT NOT NULL, PRIMARY KEY(shop,actor), UNIQUE(shop,login))""",
    """CREATE TABLE IF NOT EXISTS pending_mfa_v1 (
       shop TEXT PRIMARY KEY REFERENCES shops("user") ON DELETE CASCADE,
       secret TEXT NOT NULL, session_hash TEXT NOT NULL, expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS backup_codes_v1 (
       shop TEXT NOT NULL REFERENCES owner_mfa_v1(shop) ON DELETE CASCADE,
       hash TEXT NOT NULL, PRIMARY KEY(shop,hash))""",
    """CREATE TABLE IF NOT EXISTS staff_invites_v1 (
       shop TEXT NOT NULL REFERENCES shops("user") ON DELETE CASCADE,
       login TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('stock','sales')),
       hash TEXT NOT NULL UNIQUE, expires BIGINT NOT NULL, PRIMARY KEY(shop,login))""",
    """CREATE TABLE IF NOT EXISTS staff_sessions_v1 (
       hash TEXT PRIMARY KEY, shop TEXT NOT NULL, actor TEXT NOT NULL, expires BIGINT NOT NULL,
       FOREIGN KEY(shop,actor) REFERENCES staff_v1(shop,actor) ON DELETE CASCADE)""",
)
COOKIE = "__Host-tallymint-staff"
SEATS = {"trial": 1, "starter": 2, "pro": 5, "business": 20}


def init(c):
    for statement in SCHEMA:
        c.execute(statement)


def revoke_all(c, u):
    c.execute("DELETE FROM staff_sessions_v1 WHERE shop=?", (u,))
    c.execute("DELETE FROM staff_invites_v1 WHERE shop=?", (u,))
    c.execute("DELETE FROM pending_mfa_v1 WHERE shop=?", (u,))
    c.execute("DELETE FROM backup_codes_v1 WHERE shop=?", (u,))


def _digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _cipher():
    try:
        key = base64.b64decode(os.getenv("TALLY_MFA_KEY", ""), validate=True)
        if len(key) == 32:
            return AESGCM(key)
    except ValueError:
        pass
    raise RuntimeError("MFA key unavailable")


def _open(shop, secret):
    raw = base64.b64decode(secret, validate=True)
    try:
        return _cipher().decrypt(raw[:12], raw[12:], ("mfa-v1:" + shop).encode())
    except InvalidTag as exc:
        raise RuntimeError("MFA authentication failed") from exc


def totp(seed, step):
    # RFC 6238 authenticator compatibility, six digits and 30-second period.
    d = hmac.digest(seed, struct.pack(">Q", step), "sha1")
    i = d[-1] & 15
    return f"{(int.from_bytes(d[i : i + 4], 'big') & 0x7FFFFFFF) % 1000000:06d}"


def _step(seed, code):
    if not isinstance(code, str) or not re.fullmatch("[0-9]{6}", code):
        return None
    current = int(time.time()) // 30
    return next(
        (
            t
            for t in (current + 1, current, current - 1)
            if hmac.compare_digest(totp(seed, t), code)
        ),
        None,
    )


def verify(c, u, code):
    """Call after throttling inside the same transaction as the protected action."""
    row = c.execute("SELECT secret FROM owner_mfa_v1 WHERE shop=?", (u,)).fetchone()
    if not row:
        return True
    if isinstance(code, str) and re.fullmatch("[a-f0-9]{24}", code):
        ok = c.execute(
            "DELETE FROM backup_codes_v1 WHERE shop=? AND hash=?", (u, _digest(code))
        ).rowcount
        if ok:
            c.execute(
                "INSERT INTO admin_audit(created,action,target,detail) VALUES(?,?,?,?)",
                (int(time.time()), "mfa.backup_used", u, ""),
            )
        return bool(ok)
    step = _step(_open(u, row[0]), code)
    return (
        step is not None
        and c.execute(
            "UPDATE owner_mfa_v1 SET last_step=? WHERE shop=? AND last_step<?",
            (step, u, step),
        ).rowcount
        == 1
    )


def _token(e):
    value = next(
        (
            x.strip().split("=", 1)[1]
            for x in e.get("HTTP_COOKIE", "").split(";")
            if x.strip().startswith(COOKIE + "=")
        ),
        "",
    )
    return _digest(value[:200])


def staff(c, e):
    row = c.execute(
        """SELECT s.shop,s.actor,s.role FROM staff_v1 s JOIN staff_sessions_v1 t
                       ON s.shop=t.shop AND s.actor=t.actor
                       WHERE t.hash=? AND t.expires>?""",
        (_token(e), int(time.time())),
    ).fetchone()
    return (row[0], row[1], row[2]) if row else None


def _cookie(token=""):
    return (
        "Set-Cookie",
        f"{COOKIE}={token}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age={28800 if token else 0}",
    )


def _available(c, shop):
    seats = (
        SEATS.get(shop["plan"], 0)
        if shop["status"] in ("trialing", "active") and shop["until"] > time.time()
        else 0
    )
    return (
        c.execute(
            "SELECT count(*) FROM staff_v1 WHERE shop=?", (shop["user"],)
        ).fetchone()[0]
        < seats
    )


def handle(c, e, p, send):
    # Imported lazily: database imports extensions, which reads identity.SCHEMA at import time.
    try:
        from . import database, security, settings
    except ImportError:
        import database, security, settings
    action = p.get("action")
    login = p.get("login", "")
    pw = p.get("password", "")
    if not isinstance(login, str) or (
        login and not re.fullmatch("[a-z0-9_.-]{3,40}", login)
    ):
        return send(
            "400 Bad Request",
            {"error": "員工帳號須為 3 至 40 個小寫英文字母、數字或 ._-"},
        )

    def reject(message="身份驗證失敗", mfa=False):
        c.rollback()
        return send("403 Forbidden", {"error": message, "mfa_required": mfa})

    def success(data, headers=()):
        c.commit()
        return send("200 OK", data, headers)

    if not security.rate(c, "identity-ip:" + security.client_ip(e), 60):
        return send("429 Too Many Requests", {"error": "請稍後再試"})
    if action == "staff_logout":
        c.execute("DELETE FROM staff_sessions_v1 WHERE hash=?", (_token(e),))
        return send("200 OK", {"ok": True}, [_cookie()])
    if action in ("staff_login", "accept"):
        u = p.get("shop")
        if (
            not isinstance(u, str)
            or not settings.USER.fullmatch(u)
            or not login
            or not isinstance(pw, str)
            or not 10 <= len(pw) <= 200
        ):
            return send("400 Bad Request", {"error": "請核對店舖、員工帳號及密碼長度"})
        if not security.rate(c, "staff:" + u + ":" + login, 8):
            return send("429 Too Many Requests", {"error": "請稍後再試"})
        c.execute("BEGIN IMMEDIATE")
        if security.auth(c, e)[0]:
            return reject("請先登出店主帳戶，再使用員工登入")
        if action == "accept":
            token = p.get("invite")
            if not isinstance(token, str) or len(token) > 100:
                return reject()
            invite = c.execute(
                """SELECT role FROM staff_invites_v1 WHERE shop=? AND login=?
                                AND hash=? AND expires>?""",
                (u, login, _digest(token), database.now()),
            ).fetchone()
            if not invite:
                return reject()
            shop = c.execute("SELECT * FROM shops WHERE user=?", (u,)).fetchone()
            if not _available(c, shop):
                return reject("員工名額已滿或方案已到期")
            actor, salt, role = (
                secrets.token_hex(16),
                secrets.token_bytes(16),
                invite[0],
            )
            c.execute(
                "INSERT INTO staff_v1 VALUES(?,?,?,?,?,?)",
                (u, actor, login, role, salt.hex(), security.derive(pw, salt)),
            )
            c.execute(
                "DELETE FROM staff_invites_v1 WHERE shop=? AND login=?", (u, login)
            )
        else:
            row = c.execute(
                "SELECT * FROM staff_v1 WHERE shop=? AND login=?", (u, login)
            ).fetchone()
            candidate = security.derive(
                pw, bytes.fromhex(row["salt"]) if row else bytes(16)
            )
            if not row or not hmac.compare_digest(candidate, row["verifier"]):
                return reject()
            actor, role = row["actor"], row["role"]
        token = secrets.token_urlsafe(32)
        c.execute(
            "DELETE FROM staff_sessions_v1 WHERE expires<=? OR hash=?",
            (database.now(), _token(e)),
        )
        c.execute(
            "INSERT INTO staff_sessions_v1 VALUES(?,?,?,?)",
            (_digest(token), u, actor, database.now() + 28800),
        )
        database.audit(c, "staff." + action, u, actor)
        return success({"role": role}, [_cookie(token)])

    owner, token = security.auth(c, e)
    if not owner or not owner["email_verified"]:
        return send("403 Forbidden", {"error": "請以已驗證的店主帳戶登入"})
    u = owner["user"]
    if action != "status" and not security.rate(c, "owner-security:" + u, 12):
        return send("429 Too Many Requests", {"error": "請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    current, _ = security.auth(c, e)
    if not current or current["user"] != u or p.get("expected_shop") != u:
        return reject()
    enabled = bool(
        c.execute("SELECT 1 FROM owner_mfa_v1 WHERE shop=?", (u,)).fetchone()
    )
    if action == "status":
        users = c.execute(
            "SELECT login,role FROM staff_v1 WHERE shop=? ORDER BY login", (u,)
        ).fetchall()
        pending = c.execute(
            "SELECT login,role FROM staff_invites_v1 WHERE shop=? AND expires>?",
            (u, database.now()),
        ).fetchall()
        return success(
            {
                "enabled": enabled,
                "users": [dict(row) for row in users],
                "pending": [dict(row) for row in pending],
            }
        )
    if (
        not isinstance(pw, str)
        or not 10 <= len(pw) <= 200
        or not hmac.compare_digest(
            security.derive(pw, bytes.fromhex(current["salt"])), current["pw"]
        )
    ):
        return reject("店主密碼不正確")
    if enabled and not verify(c, u, p.get("mfa")):
        return reject("請輸入新一期雙重驗證碼或備用碼", True)
    result = {"ok": True}
    if action == "begin" and not enabled:
        seed, nonce = secrets.token_bytes(20), secrets.token_bytes(12)
        secret = nonce + _cipher().encrypt(nonce, seed, ("mfa-v1:" + u).encode())
        c.execute("DELETE FROM pending_mfa_v1 WHERE shop=?", (u,))
        c.execute(
            "INSERT INTO pending_mfa_v1 VALUES(?,?,?,?)",
            (
                u,
                base64.b64encode(secret).decode(),
                _digest(token),
                database.now() + 300,
            ),
        )
        result["seed"] = base64.b32encode(seed).decode()
    elif action == "confirm" and not enabled:
        row = c.execute(
            "SELECT secret FROM pending_mfa_v1 WHERE shop=? AND session_hash=? AND expires>?",
            (u, _digest(token), database.now()),
        ).fetchone()
        step = _step(_open(u, row[0]), p.get("code")) if row else None
        if step is None:
            return reject("驗證碼不正確或設定已逾時")
        c.execute("INSERT INTO owner_mfa_v1 VALUES(?,?,?)", (u, row[0], step))
        c.execute("DELETE FROM pending_mfa_v1 WHERE shop=?", (u,))
        result["codes"] = [secrets.token_hex(12) for _ in range(8)]
        c.executemany(
            "INSERT INTO backup_codes_v1 VALUES(?,?)",
            [(u, _digest(x)) for x in result["codes"]],
        )
    elif action == "disable" and enabled:
        c.execute("DELETE FROM owner_mfa_v1 WHERE shop=?", (u,))
    elif action == "invite" and login and p.get("role") in ("sales", "stock"):
        if (
            not _available(c, current)
            or c.execute(
                "SELECT 1 FROM staff_v1 WHERE shop=? AND login=?", (u, login)
            ).fetchone()
        ):
            return reject("員工名額已滿、方案已到期或帳號已存在")
        invite = secrets.token_urlsafe(32)
        c.execute(
            "DELETE FROM staff_invites_v1 WHERE expires<=? OR (shop=? AND login=?)",
            (database.now(), u, login),
        )
        if (
            c.execute(
                "SELECT count(*) FROM staff_invites_v1 WHERE shop=?", (u,)
            ).fetchone()[0]
            >= 20
        ):
            return reject("待處理邀請過多")
        c.execute(
            "INSERT INTO staff_invites_v1 VALUES(?,?,?,?,?)",
            (u, login, p["role"], _digest(invite), database.now() + 86400),
        )
        result["invite"] = invite
    elif action == "revoke" and login:
        c.execute("DELETE FROM staff_invites_v1 WHERE shop=? AND login=?", (u, login))
        c.execute("DELETE FROM staff_v1 WHERE shop=? AND login=?", (u, login))
    else:
        return reject("操作不適用")
    database.audit(
        c, "identity." + action, u, login if action in ("invite", "revoke") else ""
    )
    if action in ("confirm", "disable"):
        c.execute("DELETE FROM recovery_tickets WHERE shop=?", (u,))
        c.execute("DELETE FROM sessions WHERE user=?", (u,))
        return success(result, [security.issue(c, u, e)])
    return success(result)
