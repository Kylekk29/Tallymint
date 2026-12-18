"""SQLite identity bridge. Slugs locate accounts but never confer access."""
import base64
import hmac
import json
import os
import secrets
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

try:
    from .admin_identity import verify
except ImportError:
    from admin_identity import verify

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS identities(
       id TEXT PRIMARY KEY, login TEXT UNIQUE NOT NULL REFERENCES shops(user) ON DELETE CASCADE)""",
    """CREATE TABLE IF NOT EXISTS workspaces(
       id TEXT PRIMARY KEY, shop TEXT UNIQUE NOT NULL REFERENCES shops(user) ON DELETE CASCADE)""",
    """CREATE TABLE IF NOT EXISTS memberships(
       identity_id TEXT NOT NULL REFERENCES identities(id) ON DELETE CASCADE,
       workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
       role TEXT NOT NULL CHECK(role IN ('owner','editor','viewer')),
       PRIMARY KEY(identity_id,workspace_id))""",
    "CREATE UNIQUE INDEX IF NOT EXISTS sole_owner ON memberships(workspace_id) WHERE role='owner'",
    """CREATE TABLE IF NOT EXISTS factors(
       login TEXT PRIMARY KEY REFERENCES identities(login) ON DELETE CASCADE,
       secret BLOB NOT NULL, step INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS pending_factors(
       login TEXT PRIMARY KEY REFERENCES identities(login) ON DELETE CASCADE,
       secret BLOB NOT NULL, session TEXT NOT NULL, expires INTEGER NOT NULL,
       purpose TEXT NOT NULL DEFAULT 'enrol' CHECK(purpose IN ('enrol','rotate')))""",
    """CREATE TABLE IF NOT EXISTS recovery_codes(
       login TEXT NOT NULL REFERENCES factors(login) ON DELETE CASCADE,
       hash TEXT NOT NULL, PRIMARY KEY(login,hash))""",
)

def provision(c, user):
    c.execute("INSERT INTO identities VALUES(?,?)", (secrets.token_hex(16), user))
    c.execute("INSERT INTO workspaces VALUES(?,?)", (secrets.token_hex(16), user))
    c.execute("""INSERT INTO memberships SELECT i.id,w.id,'owner' FROM identities i
                 JOIN workspaces w ON w.shop=i.login WHERE i.login=?""", (user,))

def migrate(c):
    for statement in SCHEMA:
        c.execute(statement)
    # Existing pending enrolments predate staged authenticator rotation.
    columns = {row[1] for row in c.execute("PRAGMA table_info(pending_factors)")}
    if "purpose" not in columns:
        c.execute("""ALTER TABLE pending_factors ADD COLUMN purpose TEXT NOT NULL
                     DEFAULT 'enrol' CHECK(purpose IN ('enrol','rotate'))""")
    for row in c.execute("SELECT user FROM shops WHERE user NOT IN (SELECT login FROM identities)").fetchall():
        provision(c, row[0])
    if c.execute("""SELECT 1 FROM shops s WHERE NOT EXISTS (
        SELECT 1 FROM identities i JOIN memberships m ON m.identity_id=i.id
        JOIN workspaces w ON w.id=m.workspace_id WHERE i.login=s.user
        AND w.shop=s.user AND m.role='owner') LIMIT 1""").fetchone():
        raise ValueError("Shop missing its original owner")

ACCESS = """ FROM memberships m JOIN identities i ON i.id=m.identity_id
             JOIN workspaces w ON w.id=m.workspace_id """

def select(c, e, account):
    path = e["PATH_INFO"]
    target = e.get("HTTP_X_TALLY_WORKSPACE")
    if path.startswith("/api/images/") and path.count("/") == 4:
        target = path.split("/")[3]
    e["tally.actor"] = account["user"]
    e["tally.role"] = "owner"
    if not target or target == account["user"]:
        return account
    if not account["email_verified"] or json.loads(account["document"]).get("format") != "Tallymint-2":
        return None
    if path not in ("/api/shop","/api/shop/reconcile","/api/images","/api/images/usage","/api/auth/session","/api/entitlement") and not path.startswith("/api/images/"):
        return None
    row = c.execute("SELECT s.*,m.role AS access_role" + ACCESS +
                    "JOIN shops s ON s.user=w.shop WHERE i.login=? AND w.shop=? AND s.email_verified=1",
                    (account["user"],target)).fetchone()
    if not row or json.loads(row["document"])["format"] != "Tallymint-2":
        return None
    e["tally.role"] = row["access_role"]
    if e["REQUEST_METHOD"] != "GET" and row["access_role"] != "editor":
        return None
    return row

def open_seed(user, sealed, seed=None):
    try:
        key = base64.b64decode(os.environ.get("TALLY_MFA_KEY",""),validate=True)
        if len(key) == 32:
            cipher = AESGCM(key)
            if seed is not None:
                nonce = secrets.token_bytes(12)
                return nonce + cipher.encrypt(nonce,seed,user.encode())
            return cipher.decrypt(sealed[:12],sealed[12:],user.encode())
    except (InvalidTag,ValueError):
        pass
    return None

def second_factor(app,c,user,code):
    factor = c.execute("SELECT * FROM factors WHERE login=?", (user,)).fetchone()
    if not factor:
        return True
    if not isinstance(code,str) or len(code)>64:
        return False
    if len(code)==24 and c.execute("DELETE FROM recovery_codes WHERE login=? AND hash=?", (user,app.digest(code))).rowcount:
        app.audit(c,"mfa.recovery",user)
        return True
    seed = open_seed(user,factor["secret"])
    step = verify(seed,code,app.now(),factor["step"]) if seed else None
    if step is None:
        return False
    return c.execute("UPDATE factors SET step=? WHERE login=? AND step<?",(step,user,step)).rowcount == 1

def recent_session(app,c,user,token):
    """Sensitive MFA changes need a sign-in, not an old browser session."""
    row = c.execute("SELECT created FROM sessions WHERE hash=? AND user=?",
                    (app.digest(token),user)).fetchone()
    if not row or not row[0]:
        return False
    return app.now()-600 <= row[0] <= app.now()+60

def route(app,c,e,p,r,send):
    user = r["user"]
    mfa = e["PATH_INFO"] == "/api/auth/mfa"
    def reject(message="未能確認身份或權限"):
        c.rollback()
        return send("403 Forbidden",{"error":message})
    if not r["email_verified"] or not app.managed(json.loads(r["document"])):
        return reject()
    if mfa and (e.get("tally.staff") or e.get("tally.role") != "owner"):
        return reject("只有店主可管理雙重認證")
    if e["REQUEST_METHOD"]=="GET":
        if mfa:
            return send("200 OK",{"enabled":bool(c.execute("SELECT 1 FROM factors WHERE login=?",(user,)).fetchone())})
        shops = c.execute("SELECT w.shop AS user,m.role"+ACCESS+"WHERE i.login=? ORDER BY w.shop",(user,))
        members = c.execute("SELECT i.login AS user,m.role"+ACCESS+"WHERE w.shop=? AND m.role!='owner' ORDER BY i.login",(user,))
        return send("200 OK",{"user":user,"workspaces":list(map(dict,shops)),"members":list(map(dict,members)),"staff":app.staff.list_staff(c,user)})
    if e["REQUEST_METHOD"]!="POST" or e.get("HTTP_X_TALLY_WORKSPACE",user)!=user:
        return reject()
    if not app.rate(c,"security:"+user,10):
        return send("429 Too Many Requests",{"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    current,token = app.auth(c,e)
    pw = p.get("password")
    if not current or current["user"]!=user or not current["email_verified"] or not isinstance(pw,str) or not 10<=len(pw)<=200 or not hmac.compare_digest(app.derive(pw,bytes.fromhex(current["salt"])),current["pw"]):
        return reject()
    result = {"ok":True}
    if mfa:
        action,code = p.get("action"),p.get("code")
        active = c.execute("SELECT 1 FROM factors WHERE login=?",(user,)).fetchone()
        revoke_after_change = False
        if action=="start" and not active:
            seed = secrets.token_bytes(20)
            sealed = open_seed(user,None,seed)
            if not sealed:
                return reject("服務尚未設定 MFA 金鑰")
            c.execute("""INSERT INTO pending_factors(login,secret,session,expires,purpose)
                         VALUES(?,?,?,?,'enrol') ON CONFLICT(login) DO UPDATE SET
                         secret=excluded.secret,session=excluded.session,expires=excluded.expires,
                         purpose='enrol'""",(user,sealed,app.digest(token),app.now()+300))
            result = {"secret":base64.b32encode(seed).decode()}
        elif action=="confirm" and not active:
            pending = c.execute("""SELECT secret FROM pending_factors WHERE login=? AND session=?
                                   AND expires>? AND purpose='enrol'""",(user,app.digest(token),app.now())).fetchone()
            seed = open_seed(user,pending[0]) if pending else None
            step = verify(seed,code,app.now()) if seed else None
            if step is None:
                return reject("驗證碼無效或設定已過期")
            c.execute("INSERT INTO factors VALUES(?,?,?)",(user,pending[0],step))
            codes = [secrets.token_hex(12) for _ in range(8)]
            c.executemany("INSERT INTO recovery_codes VALUES(?,?)",[(user,app.digest(x)) for x in codes])
            result = {"codes":codes}
            revoke_after_change = True
        elif action=="rotate_start" and active:
            if not recent_session(app,c,user,token):
                return reject("請重新登入後再更新認證器")
            if not second_factor(app,c,user,code):
                return reject("雙重認證碼或復原碼不正確")
            seed = secrets.token_bytes(20)
            sealed = open_seed(user,None,seed)
            if not sealed:
                return reject("服務尚未設定 MFA 金鑰")
            c.execute("""INSERT INTO pending_factors(login,secret,session,expires,purpose)
                         VALUES(?,?,?,?,'rotate') ON CONFLICT(login) DO UPDATE SET
                         secret=excluded.secret,session=excluded.session,expires=excluded.expires,
                         purpose='rotate'""",(user,sealed,app.digest(token),app.now()+300))
            result = {"secret":base64.b32encode(seed).decode(),"expires_in":300}
        elif action=="rotate_confirm" and active:
            factor = c.execute("SELECT secret FROM factors WHERE login=?",(user,)).fetchone()
            pending = c.execute("""SELECT secret FROM pending_factors WHERE login=? AND session=?
                                   AND expires>? AND purpose='rotate'""",(user,app.digest(token),app.now())).fetchone()
            seed = open_seed(user,pending[0]) if pending else None
            step = verify(seed,code,app.now()) if seed else None
            if step is None:
                return reject("新認證器驗證碼無效或設定已過期")
            switched = c.execute("UPDATE factors SET secret=?,step=? WHERE login=? AND secret=?",
                                 (pending[0],step,user,factor[0]))
            if switched.rowcount != 1:
                return reject("認證器設定已變更，請重新開始")
            c.execute("DELETE FROM recovery_codes WHERE login=?",(user,))
            codes = [secrets.token_hex(12) for _ in range(8)]
            c.executemany("INSERT INTO recovery_codes VALUES(?,?)",[(user,app.digest(x)) for x in codes])
            result = {"codes":codes}
            revoke_after_change = True
        elif action=="rotate_cancel" and active:
            c.execute("DELETE FROM pending_factors WHERE login=? AND purpose='rotate'",(user,))
            result = {"ok":True}
        elif action=="rotate_recovery" and active and second_factor(app,c,user,code):
            c.execute("DELETE FROM recovery_codes WHERE login=?", (user,))
            codes = [secrets.token_hex(12) for _ in range(8)]
            c.executemany("INSERT INTO recovery_codes VALUES(?,?)",[(user,app.digest(x)) for x in codes])
            result = {"codes":codes}
            revoke_after_change = True
        elif action=="disable" and active and second_factor(app,c,user,code):
            c.execute("DELETE FROM factors WHERE login=?",(user,))
            revoke_after_change = True
        else:
            return reject()
        if revoke_after_change:
            c.execute("DELETE FROM email_tokens WHERE user=? AND (kind LIKE 'email_change:%' OR kind='reset' OR kind LIKE 'reset:%')",(user,))
            c.execute("DELETE FROM pending_factors WHERE login=?",(user,))
            c.execute("DELETE FROM sessions WHERE user=? AND hash<>?",(user,app.digest(token)))
        app.audit(c,"mfa."+action,user)
    else:
        target,role = p.get("user"),p.get("role")
        if role not in ("viewer","editor","remove") or not isinstance(target,str) or not app.USER.fullmatch(target) or target==user:
            return reject()
        pair = c.execute("""SELECT i.id,w.id,s.document,s.email_verified FROM identities i
                            JOIN shops s ON s.user=i.login JOIN workspaces w ON w.shop=? WHERE i.login=?""",(user,target)).fetchone()
        if not pair:
            return reject()
        if role=="remove":
            c.execute("DELETE FROM memberships WHERE identity_id=? AND workspace_id=? AND role!='owner'",pair[:2])
        elif pair[3] and app.managed(json.loads(pair[2])):
            c.execute("""INSERT INTO memberships VALUES(?,?,?) ON CONFLICT(identity_id,workspace_id)
                         DO UPDATE SET role=excluded.role WHERE memberships.role!='owner'""",(pair[0],pair[1],role))
        else:
            return reject()
        app.audit(c,"member."+role,user,pair[0])
    c.commit()
    return send("200 OK",result)
