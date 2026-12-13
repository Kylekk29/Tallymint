"""Authentication, sessions, rate limiting and document quota helpers."""

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets

try:
    from . import database, settings
except ImportError:
    import database, settings


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def derive(p, s):
    return hashlib.scrypt(
        p.encode(), salt=s, n=32768, r=8, p=1, maxmem=64 * 1024 * 1024
    ).hex()


def client_ip(e):
    raw = e.get("HTTP_X_REAL_IP", "").strip()
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return str(e.get("REMOTE_ADDR", "unknown"))[:80]


def rate(c, key, limit=12):
    t = database.now()
    if t % 3600 == 0:
        c.execute("DELETE FROM attempts WHERE window<?", (t - 86400,))
    return (
        c.execute(
            "INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN attempts.window<=? THEN 1 ELSE attempts.count+1 END,window=CASE WHEN attempts.window<=? THEN ? ELSE attempts.window END RETURNING count",
            (key, t, t - 900, t - 900, t),
        ).fetchone()[0]
        <= limit
    )


def cookie(token="", age=0):
    return (
        "Set-Cookie",
        f"{settings.COOKIE}={token}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age={age}",
    )


def auth(c, e):
    token = next(
        (
            v.strip().split("=", 1)[1]
            for v in e.get("HTTP_COOKIE", "").split(";")
            if v.strip().startswith(settings.COOKIE + "=")
        ),
        "",
    )
    if not token or len(token) > 200:
        return None, None
    r = c.execute(
        "SELECT s.* FROM shops s JOIN sessions t ON t.user=s.user WHERE t.hash=? AND t.expires>?",
        (digest(token), database.now()),
    ).fetchone()
    return r, token


def device_label(e):
    ua = e.get("HTTP_USER_AGENT", "")[:512].lower()
    os_name = (
        "iPhone"
        if "iphone" in ua
        else "iPad"
        if "ipad" in ua
        else "Android"
        if "android" in ua
        else "Windows"
        if "windows" in ua
        else "macOS"
        if "macintosh" in ua
        else "Linux"
        if "linux" in ua
        else "未知裝置"
    )
    browser = (
        "Edge"
        if "edg/" in ua or "edgios/" in ua
        else "Firefox"
        if "firefox/" in ua or "fxios/" in ua
        else "Chrome"
        if "chrome/" in ua or "crios/" in ua
        else "Safari"
        if "safari/" in ua
        else "瀏覽器"
    )
    return os_name + " · " + browser


def issue(c, user, e):
    token = secrets.token_urlsafe(32)
    created = database.now()
    c.execute("DELETE FROM sessions WHERE expires<=?", (created,))
    c.execute(
        "INSERT INTO sessions(hash,user,expires,session_id,created,device) VALUES(?,?,?,?,?,?)",
        (
            digest(token),
            user,
            created + 43200,
            secrets.token_hex(16),
            created,
            device_label(e),
        ),
    )
    return cookie(token, 43200)


def valid_file(f, user):
    if (
        not isinstance(f, dict)
        or set(f) != {"format", "user", "salt", "iv", "blob"}
        or f.get("format") != "Tallymint-1"
        or f.get("user") != user
    ):
        return False
    try:
        if (
            not all(isinstance(f[k], str) for k in ("salt", "iv", "blob"))
            or len(f["salt"]) != 24
            or len(f["iv"]) != 16
            or not 24 <= len(f["blob"]) <= 95_000_000
        ):
            return False
        return (
            len(base64.b64decode(f["salt"], validate=True)) == 16
            and len(base64.b64decode(f["iv"], validate=True)) == 12
            and len(base64.b64decode(f["blob"], validate=True)) >= 16
        )
    except (ValueError, TypeError):
        return False


def admin_ok(e):
    token = os.environ.get("TALLY_ADMIN_TOKEN", "")
    return bool(token) and hmac.compare_digest(
        e.get("HTTP_AUTHORIZATION", ""), "Bearer " + token
    )


def document_limit(r):
    plan = (
        r["plan"]
        if r["until"] > database.now() and r["status"] in ("active", "trialing")
        else "free"
    )
    return settings.DOCUMENT_LIMITS.get(plan, settings.DOCUMENT_LIMITS["free"])


def document_usage(r):
    return len(json.loads(r["document"])["blob"])


def document_allowed(r, f):
    # Existing oversized documents can be preserved or reduced following a downgrade.
    return len(f["blob"]) <= max(document_limit(r), document_usage(r))
