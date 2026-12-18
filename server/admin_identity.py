"""Named platform administrators. The first enrolment retires shared access."""
import base64
import hmac
import os
import re
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


DDL = """
CREATE TABLE IF NOT EXISTS admin_accounts(
 name TEXT PRIMARY KEY, role TEXT NOT NULL CHECK(role IN ('owner','operator','auditor')),
 salt TEXT, seed TEXT, step BIGINT, changed BIGINT, invite TEXT, expires BIGINT
);
CREATE TABLE IF NOT EXISTS admin_links(
 hash TEXT PRIMARY KEY REFERENCES admin_sessions(hash) ON DELETE CASCADE,
 name TEXT NOT NULL REFERENCES admin_accounts(name)
);
"""


def enabled(c):
    return bool(c.execute("SELECT 1 FROM admin_accounts LIMIT 1").fetchone())


def actor(c, digest):
    return c.execute("SELECT a.* FROM admin_accounts a JOIN admin_links l ON a.name=l.name WHERE l.hash=?", (digest,)).fetchone()


def clear(c):
    # Only for offline recovery. Revoke outstanding invites and sessions as well.
    c.execute("DELETE FROM admin_sessions")
    c.execute("DELETE FROM admin_links")
    c.execute("DELETE FROM admin_accounts")


def totp(seed, step):
    mac = hmac.digest(seed, step.to_bytes(8, "big"), "sha1")
    offset = mac[-1] & 15
    number = int.from_bytes(mac[offset:offset+4], "big") & 0x7fffffff
    return f"{number % 1000000:06}"


def verify(seed, code, now, last=-1):
    if isinstance(code, str) and re.fullmatch("[0-9]{6}", code):
        for step in (now // 30, now // 30 - 1, now // 30 + 1):
            if step > last and hmac.compare_digest(code, totp(seed, step)):
                return step
    return None


def seal(app, name, password, seed):
    # The password-derived key authenticates the encrypted seed. Never store
    # this key or a plaintext seed. Preview's session signing key rotates.
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    key = bytes.fromhex(app.derive(password, salt))[:32]
    box = AESGCM(key).encrypt(nonce, seed, name.encode())
    return salt.hex(), (nonce + box).hex()


def unlock(app, account, password):
    if not account or not account["seed"] or not app.admin_password_valid(password):
        return None
    key = bytes.fromhex(app.derive(password, bytes.fromhex(account["salt"])))[:32]
    blob = bytes.fromhex(account["seed"])
    try:
        return AESGCM(key).decrypt(blob[:12], blob[12:], account["name"].encode())
    except InvalidTag:
        return None


def revoke(c, name):
    c.execute("DELETE FROM admin_sessions WHERE hash IN (SELECT hash FROM admin_links WHERE name=?)", (name,))


def route(app, c, e, path, method, p, send):
    """Return None to continue through existing shared or merchant-admin routes."""
    action = path.removeprefix("/api/admin/")
    active = enabled(c)
    if action == "logout" or (not active and action not in ("enrol", "join", "team", "invite-admin", "remove-admin")):
        return None
    token = app.admin_session_token(e)
    digest = app.admin_digest(token) if 20 <= len(token) <= 200 else ""

    def reject(status="403 Forbidden", message="管理員驗證失敗"):
        c.rollback()
        body = {"error":message}
        if action in ("shops", "security") and method == "GET" and active:
            body["named_login"] = True
        return send(status, body)

    def done(body, logout=False):
        c.commit()
        return send("200 OK", body, [app.admin_cookie()] if logout else [])

    if not os.environ.get("TALLY_ADMIN_TOKEN"):
        return reject()
    if method == "POST" and action in ("login", "enrol", "join", "invite-admin", "remove-admin", "password"):
        if not app.rate(c, "admin-named:" + action + ":" + app.client_ip(e), 5):
            return reject("429 Too Many Requests", "操作太頻繁，請稍後再試")
        c.execute("BEGIN IMMEDIATE")
        name = p.get("name", "")
        if not isinstance(name, str) or (action != "password" and not re.fullmatch("[a-z0-9_.-]{3,40}", name)):
            return reject("400 Bad Request", "請輸入管理員帳號（3 至 40 個小寫英文字母、數字、點、底線或短橫）")
        target = c.execute("SELECT * FROM admin_accounts WHERE name=?", (name,)).fetchone()
        now = app.now()
        password = p.get("password")
        if action == "login":
            seed = unlock(app, target, password)
            step = verify(seed, p.get("code"), now, target["step"]) if seed else None
            if step is None:
                return reject(message="帳號、密碼或驗證碼不正確，請使用未用過的驗證碼")
            c.execute("UPDATE admin_accounts SET step=? WHERE name=?", (step, name))
            c.execute("DELETE FROM admin_sessions WHERE hash=? OR expires<=?", (digest, now))
            new_token = secrets.token_urlsafe(32)
            hashed = app.admin_digest(new_token)
            c.execute("INSERT INTO admin_sessions VALUES(?,?)", (hashed, now+3600))
            c.execute("INSERT INTO admin_links VALUES(?,?)", (hashed, name))
            app.audit(c, "admin.login", name)
            c.commit()
            return send("200 OK", {"ok": True}, [app.admin_cookie(new_token, 3600)])
        if action in ("enrol", "join"):
            if action == "enrol":
                if enabled(c) or not app.admin_cookie_ok(e, c) or not app.admin_credential(c) or not app.admin_password_ok(c, p.get("current_password")):
                    return reject()
                if password == p.get("current_password"):
                    return reject("400 Bad Request", "請設定與共用密碼不同的個人密碼")
            else:
                invite = p.get("invite")
                if not target or not target["invite"] or target["expires"] <= now or not isinstance(invite, str) or not hmac.compare_digest(target["invite"], app.digest(invite)):
                    return reject(message="邀請無效或已過期")
            raw = p.get("seed")
            if not app.admin_password_valid(password) or password == os.environ["TALLY_ADMIN_TOKEN"] or not isinstance(raw, str) or not re.fullmatch("[A-Z2-7]{32}", raw):
                return reject("400 Bad Request", "請設定獨立密碼及產生驗證器密鑰")
            seed = base64.b32decode(raw)
            step = verify(seed, p.get("code"), now)
            if step is None:
                return reject("400 Bad Request", "請檢查驗證碼及裝置時間")
            salt, box = seal(app, name, password, seed)
            if action == "enrol":
                c.execute("DELETE FROM admin_sessions")
                c.execute("INSERT INTO admin_accounts(name,role) VALUES(?,'owner')", (name,))
            c.execute("UPDATE admin_accounts SET salt=?,seed=?,step=?,changed=?,invite=NULL,expires=NULL WHERE name=?", (salt, box, step, now, name))
            app.audit(c, "admin." + action, name)
            return done({"ok": True}, True)
        user = actor(c, digest)
        if not user or not app.admin_cookie_ok(e, c):
            return reject()
        seed = unlock(app, user, p.get("current_password"))
        if not seed:
            return reject("400 Bad Request", "目前密碼不正確")
        if action == "password":
            new = p.get("new_password")
            if not app.admin_password_valid(new) or new in (p.get("current_password"), os.environ["TALLY_ADMIN_TOKEN"]):
                return reject("400 Bad Request", "請設定新的獨立密碼（12–200 字元）")
            name = user["name"]
            salt, box = seal(app, name, new, seed)
            c.execute("UPDATE admin_accounts SET salt=?,seed=?,changed=? WHERE name=?", (salt, box, now, name))
            revoke(c, name)
            app.audit(c, "admin.password.change", name)
            return done({"ok": True}, True)
        if user["role"] != "owner" or name == user["name"]:
            return reject()
        if action == "remove-admin":
            revoke(c, name)
            c.execute("DELETE FROM admin_accounts WHERE name=?", (name,))
            app.audit(c, "admin.remove", name, user["name"])
            return done({"ok": True})
        role = p.get("role")
        if role not in ("operator", "auditor") or target:
            return reject("400 Bad Request", "帳號已使用或權限不正確")
        invite = secrets.token_urlsafe(32)
        c.execute("INSERT INTO admin_accounts(name,role,invite,expires) VALUES(?,?,?,?)", (name, role, app.digest(invite), now+3600))
        app.audit(c, "admin.invite", name, user["name"] + " / " + role)
        return done({"invite": invite})

    user = actor(c, digest)
    if not user or not app.admin_cookie_ok(e, c):
        return reject()
    e["tally.admin"] = user["name"]
    e["tally.admin_role"] = user["role"]
    if method == "GET" and action in ("security", "team"):
        if not app.rate(c, "admin:" + app.client_ip(e), 120):
            return reject("429 Too Many Requests", "操作太頻繁，請稍後再試")
        if action == "security":
            return done(dict(password_configured=True, changed=user["changed"], session_minutes=60, name=user["name"], role=user["role"]))
        if user["role"] != "owner":
            return reject()
        rows = c.execute("SELECT name,role,changed,expires FROM admin_accounts ORDER BY name").fetchall()
        return done({"admins": [dict(r) for r in rows]})
    # A full-database search is a read-only POST so email terms never enter URLs
    # or access logs. Auditors may use that one idempotent read, never a mutation.
    if method != "GET" and user["role"] == "auditor" and not (method == "POST" and action == "shops/query"):
        return reject()
    return None
