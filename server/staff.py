"""Shop-scoped staff logins. Staff never acquire an owner identity or a shop."""
import hmac
import json
import re
import secrets
try:
    from . import merchant_actors
except ImportError:
    import merchant_actors


def migrate(c):
    c.execute("""CREATE TABLE IF NOT EXISTS staff_accounts(
        login TEXT PRIMARY KEY, shop TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,
        role TEXT NOT NULL CHECK(role IN ('viewer','editor')),
        salt TEXT NOT NULL, pw TEXT NOT NULL,
        paused INTEGER NOT NULL DEFAULT 0 CHECK(paused IN (0,1)),
        last_login INTEGER NOT NULL DEFAULT 0)""")
    c.execute("CREATE INDEX IF NOT EXISTS staff_by_shop ON staff_accounts(shop,login)")
    c.execute("""CREATE TABLE IF NOT EXISTS staff_sessions(
        hash TEXT PRIMARY KEY, login TEXT NOT NULL REFERENCES staff_accounts(login) ON DELETE CASCADE,
        expires INTEGER NOT NULL)""")
    c.execute("CREATE INDEX IF NOT EXISTS staff_by_login ON staff_sessions(login)")
    merchant_actors.migrate_profiles(c)


def list_staff(c, shop):
    rows = c.execute("""SELECT a.login AS user,a.role,a.paused,a.last_login,COALESCE(p.display_name,a.login) AS display_name FROM staff_accounts a LEFT JOIN staff_profiles p ON p.login=a.login
                        WHERE a.shop=? ORDER BY a.login""", (shop,))
    return [dict(row, paused=bool(row["paused"])) for row in rows]


def _matches(app, account, password):
    salt = bytes.fromhex(account["salt"]) if account else bytes(16)
    candidate = app.derive(password, salt)
    return account and hmac.compare_digest(candidate, account["pw"])


def _eligible(app, shop):
    return app.access_guards.shop_accessible(shop) and shop["email_verified"] and app.managed(json.loads(shop["document"]))


def login(app, c, e, u, pw, send):
    def reject():
        c.rollback()
        return send("401 Unauthorized", {"error": "帳號或密碼錯誤"})

    account = c.execute("SELECT * FROM staff_accounts WHERE login=?", (u,)).fetchone()
    if not _matches(app, account, pw) or account["paused"]:
        return reject()
    # Recheck under the write lock in case the owner revoked or reset the account.
    c.execute("BEGIN IMMEDIATE")
    current = c.execute("""SELECT * FROM staff_accounts WHERE login=? AND salt=?
                           AND pw=? AND paused=0""", (u, account["salt"], account["pw"])).fetchone()
    if not current:
        return reject()
    shop = c.execute("SELECT * FROM shops WHERE user=?", (current["shop"],)).fetchone()
    if not _eligible(app, shop):
        return reject()
    _, previous = app.auth(c, e)
    if previous:
        c.execute("DELETE FROM sessions WHERE hash=?", (app.digest(previous),))
        c.execute("DELETE FROM staff_sessions WHERE hash=?", (app.digest(previous),))
    token = secrets.token_urlsafe(32)
    now = app.now()
    c.execute("DELETE FROM staff_sessions WHERE expires<=?", (now,))
    c.execute("INSERT INTO staff_sessions VALUES(?,?,?)", (app.digest(token), u, now + 43200))
    c.execute("UPDATE staff_accounts SET last_login=? WHERE login=?", (now, u))
    shop,_=app.expire_locked(c,shop,app.now()*1000)
    app.audit(c, "staff.login", shop["user"], u)
    profile = c.execute("SELECT display_name FROM staff_profiles WHERE login=?", (u,)).fetchone()
    c.commit()
    return send("200 OK", {"staff": True, "actor": u, "display_name": profile[0] if profile else u, "role": current["role"], "user": shop["user"],
                           "file": app.shop_document(shop, current["role"]), "revision": shop["revision"],
                           "entitlement": app.entitlement(shop, c), "server_time": app.now()*1000,
                           "mfa_required": False}, [app.cookie(token, 43200)])


def select(app, c, e, token):
    account = c.execute("""SELECT a.login,a.shop,a.role,COALESCE(p.display_name,a.login) AS display_name FROM staff_sessions t
                           JOIN staff_accounts a ON a.login=t.login
                           LEFT JOIN staff_profiles p ON p.login=a.login
                           WHERE t.hash=? AND t.expires>? AND a.paused=0""",
                        (app.digest(token), app.now())).fetchone()
    if not account:
        return None
    shop = account["shop"]
    e["tally.actor"] = account["login"]
    e["tally.display_name"] = account["display_name"]
    e["tally.role"] = account["role"]
    e["tally.staff"] = True
    if e.get("HTTP_X_TALLY_WORKSPACE", shop) != shop:
        return None
    method, path = e["REQUEST_METHOD"], e["PATH_INFO"]
    read = method == "GET" and (
        path in ("/api/shop", "/api/auth/session", "/api/entitlement", "/api/images/usage")
        or (path == "/api/handoff" and account["role"] == "editor")
        or path.startswith("/api/images/" + shop + "/"))
    write = account["role"] == "editor" and (method, path) in (
        ("PUT", "/api/shop"), ("POST", "/api/shop/reconcile"), ("POST", "/api/images"), ("PUT", "/api/handoff"))
    if not (read or write or (method, path) == ("POST", "/api/staff/password")):
        return None
    row = c.execute("SELECT * FROM shops WHERE user=?", (shop,)).fetchone()
    return row if _eligible(app, row) else None


def route(app, c, e, p, r, send):
    def reject(message="未能確認身份或權限", status="403 Forbidden"):
        c.rollback()
        return send(status, {"error": message})

    shop = r["user"]
    personal = e["PATH_INFO"] == "/api/staff/password"
    actor = e.get("tally.actor")
    if e["REQUEST_METHOD"] != "POST" or not actor:
        return reject()
    if personal:
        if not e.get("tally.staff"):
            return reject()
    elif e.get("tally.role") != "owner" or actor != shop or e.get("tally.staff"):
        return reject()
    if not app.rate(c, "staff:" + actor, 10 if personal else 60):
        return reject("請稍後再試", "429 Too Many Requests")
    action = "password" if personal else p.get("action")
    if not personal and action not in ("create", "role", "pause", "resume", "remove", "reset"):
        return reject("請選擇有效操作", "400 Bad Request")
    if action == "create":
        name = p.get("username")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,23}", name.strip()):
            return reject("請以英文字母或數字開頭，最多 24 個字元，可使用 . _ -", "400 Bad Request")
        target = shop + "_" + name.strip().lower()
    else:
        target = actor if personal else p.get("user")
        if not isinstance(target, str) or len(target) > 65:
            return reject()
        target = target.strip().lower()
    name = None
    if action == "create" or action == "role" and "display_name" in p:
        try:name = merchant_actors.display_name(p.get("display_name", target))
        except ValueError:return reject("請填寫有效員工顯示名稱（最多80字）", "400 Bad Request")
    role = p.get("role", "viewer" if action == "create" else None)
    if action in ("create", "role") and role not in ("viewer", "editor"):
        return reject("請選擇有效權限", "400 Bad Request")
    if action in ("create", "reset", "password"):
        new = p.get("new_password")
        if not isinstance(new, str) or not 10 <= len(new) <= 200 or not new.strip() or not new.isprintable():
            return reject("密碼須為 10 至 200 個可見字元", "400 Bad Request")
        salt = secrets.token_bytes(16)
        verifier = app.derive(new, salt)

    c.execute("BEGIN IMMEDIATE")
    current, token = app.auth(c, e)
    if not _eligible(app, current) or current["user"] != shop or e.get("tally.actor") != actor:
        return reject()
    if action == "create":
        if c.execute("""SELECT 1 FROM shops WHERE user=? UNION ALL
                        SELECT 1 FROM staff_accounts WHERE login=?""", (target, target)).fetchone():
            return reject("此登入帳號已被使用，請改用其他名稱", "409 Conflict")
        c.execute("INSERT INTO staff_accounts(login,shop,role,salt,pw) VALUES(?,?,?,?,?)",
                  (target, shop, role, salt.hex(), verifier))
        merchant_actors.create_profile(c, target, name)
    else:
        account = c.execute("SELECT * FROM staff_accounts WHERE login=? AND shop=?", (target, shop)).fetchone()
        if not account:
            return reject()
        if personal:
            old = p.get("password", p.get("current_password"))
            if not isinstance(old, str) or not 10 <= len(old) <= 200 or not _matches(app, account, old):
                return reject("目前密碼不正確")
            if new == old:
                return reject("新密碼須與目前密碼不同", "400 Bad Request")
            c.execute("DELETE FROM staff_sessions WHERE login=? AND hash<>?", (target, app.digest(token)))
        if action in ("pause", "reset", "remove"):
            c.execute("DELETE FROM staff_sessions WHERE login=?", (target,))
        if action == "role":
            c.execute("UPDATE staff_accounts SET role=? WHERE login=?", (role, target))
            if name is not None:c.execute("UPDATE staff_profiles SET display_name=? WHERE login=?", (name, target))
        elif action in ("pause", "resume"):
            c.execute("UPDATE staff_accounts SET paused=? WHERE login=?", (action == "pause", target))
        elif action in ("reset", "password"):
            c.execute("UPDATE staff_accounts SET salt=?,pw=? WHERE login=?", (salt.hex(), verifier, target))
        elif action == "remove":
            c.execute("DELETE FROM staff_accounts WHERE login=?", (target,))
    detail = target + (" " + role if action in ("create", "role") else "")
    app.audit(c, "staff." + action, shop, detail)
    c.commit()
    return send("201 Created" if action == "create" else "200 OK", {"ok": True, "user": target})
