"""Additive operational schema shared by both databases and offline tools."""
import base64
import hmac
import json
import secrets

try:
    from . import commerce, identity
except ImportError:
    import commerce, identity

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS erasure_jobs (
        shop TEXT PRIMARY KEY, subscription TEXT NOT NULL, created BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS tm_version (
        component TEXT PRIMARY KEY, version INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS recovery_keys (
        shop TEXT PRIMARY KEY REFERENCES shops("user") ON DELETE CASCADE,
        access_hash TEXT NOT NULL, envelope TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS recovery_tickets (
        ticket_hash TEXT PRIMARY KEY, shop TEXT NOT NULL REFERENCES shops("user") ON DELETE CASCADE,
        revision BIGINT NOT NULL, expires BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS image_index (
        shop TEXT NOT NULL REFERENCES shops("user") ON DELETE CASCADE,
        object_hash TEXT NOT NULL, PRIMARY KEY(shop,object_hash))""",
    """CREATE TABLE IF NOT EXISTS share_blocks (
        shop TEXT PRIMARY KEY REFERENCES shops("user") ON DELETE CASCADE, until BIGINT NOT NULL)""",
) + commerce.SCHEMA + identity.SCHEMA
SHARE_BLOCK_SCHEMA = next(s for s in SCHEMA if "CREATE TABLE IF NOT EXISTS share_blocks " in s)
TABLES = (
    ("erasure_jobs", ("shop","subscription","created"), ("shop",)),
    ("tm_version", ("component","version"), ("component",)),
    ("recovery_keys", ("shop","access_hash","envelope"), ("shop",)),
    ("image_index", ("shop","object_hash"), ("shop","object_hash")),
    ("share_blocks", ("shop","until"), ("shop",)),
) + commerce.TABLES + identity.TABLES
EPHEMERAL = ("recovery_tickets",) + identity.EPHEMERAL


def initialize(c):
    for statement in SCHEMA:
        c.execute(statement)
    c.execute("INSERT INTO tm_version VALUES ('operations',1) ON CONFLICT(component) DO NOTHING")
    if c.execute("SELECT version FROM tm_version WHERE component='operations'").fetchone()[0] != 1:
        raise RuntimeError("Unsupported operational schema")


def sanitize_snapshot(c, tables):
    statements = {
        "sessions":"DELETE FROM sessions",
        "email_tokens":"DELETE FROM email_tokens",
        "public_orders":"DELETE FROM public_orders",
        "invites":"DELETE FROM invites",
        "license_codes":"DELETE FROM license_codes WHERE redeemed IS NULL",
        "recovery_tickets":"DELETE FROM recovery_tickets",
        "staff_sessions_v1":"DELETE FROM staff_sessions_v1",
        "staff_invites_v1":"DELETE FROM staff_invites_v1",
        "pending_mfa_v1":"DELETE FROM pending_mfa_v1",
        "backup_codes_v1":"DELETE FROM backup_codes_v1",
    }
    if not set(EPHEMERAL).issubset(statements):
        raise RuntimeError("Missing snapshot credential policy")
    for table,statement in statements.items():
        if table in tables:
            c.execute(statement)


def invalidate(c, user):
    c.execute("DELETE FROM recovery_keys WHERE shop=?", (user,))
    c.execute("DELETE FROM recovery_tickets WHERE shop=?", (user,))


def encoded(value, size):
    return isinstance(value, str) and len(value) <= 128 and len(base64.b64decode(value, validate=True)) == size


def recovery(api, c, e, action, p, send):
    def reject():
        c.rollback()
        return send("403 Forbidden", {"error":"復原資料、密碼或雙重驗證碼無效，請重新核對"})
    if not api.rate(c, "recovery:"+api.client_ip(e), 10):
        return send("429 Too Many Requests", {"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    if action == "setup":
        r, _ = api.auth(c, e)
    else:
        user = p.get("user")
        if not isinstance(user,str) or not api.USER.fullmatch(user):
            return reject()
        r = c.execute("SELECT * FROM shops WHERE user=?", (user,)).fetchone()
    if not r or not r["email_verified"]:
        return reject()
    user = r["user"]
    password = p.get("password")
    if action in ("setup","reset") and (not isinstance(password,str) or not 10 <= len(password) <= 200):
        return reject()
    if action in ("setup","open") and not encoded(p.get("access"),32):
        return reject()
    if action == "setup":
        if p.get("expected_shop") != user:
            return reject()
        envelope = p.get("envelope")
        if (not isinstance(envelope,dict) or set(envelope) != {"iv","wrapped"} or
                not encoded(envelope["iv"],12) or not encoded(envelope["wrapped"],48) or
                r["revision"] != p.get("revision") or
                not hmac.compare_digest(api.derive(password,bytes.fromhex(r["salt"])),r["pw"]) or
                not identity.verify(c,user,p.get("factor"))):
            return reject()
        invalidate(c,user)
        c.execute("INSERT INTO recovery_keys VALUES(?,?,?)",
                  (user,api.digest(p["access"]),json.dumps(envelope)))
        result = {"ok": True}
    elif action == "open":
        key = c.execute("SELECT * FROM recovery_keys WHERE shop=?", (user,)).fetchone()
        if not key or not hmac.compare_digest(key["access_hash"],api.digest(p["access"])) or not identity.verify(c,user,p.get("factor")):
            return reject()
        ticket = secrets.token_urlsafe(32)
        c.execute("DELETE FROM recovery_tickets WHERE shop=? OR expires<=?", (user,api.now()))
        c.execute("INSERT INTO recovery_tickets VALUES(?,?,?,?)",
                  (api.digest(ticket),user,r["revision"],api.now()+300))
        result = {"ticket":ticket,"file":json.loads(r["document"]),"envelope":json.loads(key["envelope"])}
    elif action == "reset":
        ticket = p.get("ticket")
        f = p.get("file")
        if (not isinstance(ticket,str) or len(ticket)!=43 or not api.valid_file(f,user)
                or not api.document_allowed(r,f) or not c.execute(
                    "SELECT 1 FROM recovery_tickets WHERE ticket_hash=? AND shop=? AND revision=? AND expires>?",
                    (api.digest(ticket),user,r["revision"],api.now())).fetchone()):
            return reject()
        salt = secrets.token_bytes(16)
        c.execute("UPDATE shops SET salt=?,pw=?,document=?,iv=?,revision=revision+1 WHERE user=?",
                  (salt.hex(),api.derive(password,salt),json.dumps(f,separators=(",",":")),f["iv"],user))
        invalidate(c,user)
        # A recovery code may have been consumed during the challenge.
        # Keep the owner's other second-factor codes valid.
        c.execute("DELETE FROM staff_sessions_v1 WHERE shop=?", (user,))
        c.execute("DELETE FROM staff_invites_v1 WHERE shop=?", (user,))
        c.execute("DELETE FROM pending_mfa_v1 WHERE shop=?", (user,))
        c.execute("DELETE FROM sessions WHERE user=?", (user,))
        c.execute("DELETE FROM email_tokens WHERE user=?", (user,))
        result = {"ok": True}
    else:
        return reject()
    api.audit(c,"recovery."+action,user)
    c.commit()
    return send("200 OK",result)


def desk(api,c,e,path,method,p,send):
    if method not in ("GET","POST"):
        return send("405 Method Not Allowed",{"error":"method"})
    if not api.rate(c,"commerce:"+api.client_ip(e),600):
        return send("429 Too Many Requests",{"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    if path == "/api/staff/commerce":
        member = identity.staff(c,e)
        if not member:
            c.rollback()
            return send("401 Unauthorized",{"error":"員工登入已失效"})
        user,actor,role = member
        r = c.execute("SELECT * FROM shops WHERE user=?", (user,)).fetchone()
    else:
        r,_ = api.auth(c,e)
        if r:
            user = actor = r["user"]
            role = "owner"
    if not r or not r["email_verified"]:
        c.rollback()
        return send("403 Forbidden",{"error":"請先登入及驗證電郵"})
    if method == "POST" and p.get("expected_shop") != user:
        c.rollback()
        return send("409 Conflict",{"error":"登入店舖已變更，請重新登入"})
    ent = api.entitlement(r)
    if method == "POST" and not ent["active"]:
        c.rollback()
        return send("402 Payment Required",{"error":"方案已到期，仍可查閱及匯出資料"})
    try:
        if method == "POST" and p.get("action") == "import" and not c.execute(
                "SELECT 1 FROM cm_receipts WHERE tenant=? AND id=?", (user,str(p.get("op")))).fetchone():
            if c.execute("SELECT 1 FROM cm_items WHERE tenant=? LIMIT 1",(user,)).fetchone():
                raise ValueError("只有空白交易帳簿可以匯入")
        result = commerce.handle(c,user,actor,role,ent["plan"],method,p)
        if method == "GET":
            result["shop"] = user
    except ValueError as exc:
        c.rollback()
        return send("400 Bad Request",{"error":str(exc)})
    c.commit()
    return send("200 OK",result)
