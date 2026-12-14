"""Attribution only; no billing or entitlement changes."""
import re

CODE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{2,39}$")

def normalize(code):
    if not isinstance(code,str) or len(code)>80:
        raise ValueError("invalid partner code")
    code=code.strip().upper()
    if not CODE.fullmatch(code) or code.startswith("TM-"):
        raise ValueError("invalid partner code")
    return code

def migrate(c):
    c.execute("""CREATE TABLE IF NOT EXISTS partner_campaigns(
        code TEXT PRIMARY KEY, campaign TEXT NOT NULL, source TEXT NOT NULL,
        starts INTEGER NOT NULL, expires INTEGER NOT NULL, quota INTEGER NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1, used INTEGER NOT NULL DEFAULT 0,
        verified INTEGER NOT NULL DEFAULT 0, trials INTEGER NOT NULL DEFAULT 0,
        paid INTEGER NOT NULL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS partner_attribution(
        user TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE,
        code TEXT NOT NULL REFERENCES partner_campaigns(code),
        created INTEGER NOT NULL, verified INTEGER, trial INTEGER, paid INTEGER)""")
    c.execute("CREATE INDEX IF NOT EXISTS partner_attribution_code ON partner_attribution(code)")

def create(c,p):
    code=normalize(p.get("code"))
    campaign,source=p.get("campaign"),p.get("source")
    if any(not isinstance(x,str) or not x.strip() or len(x)>120 or any(ord(y)<32 for y in x) for x in (campaign,source)):
        raise ValueError("invalid campaign")
    starts,expires,quota=(p.get(k) for k in ("starts","expires","quota"))
    if any(type(x) is not int for x in (starts,expires,quota)) or not 0<=starts<expires<=4102444800 or not 1<=quota<=1000000:
        raise ValueError("invalid limits")
    if c.execute("SELECT 1 FROM partner_campaigns WHERE code=?",(code,)).fetchone():
        raise ValueError("duplicate code")
    c.execute("INSERT INTO partner_campaigns(code,campaign,source,starts,expires,quota) VALUES(?,?,?,?,?,?)",(code,campaign.strip(),source.strip(),starts,expires,quota))
    return code

def claim(c,user,code,now):
    code=normalize(code)
    if not c.execute("UPDATE partner_campaigns SET used=used+1 WHERE code=? AND enabled=1 AND starts<=? AND expires>? AND used<quota",(code,now,now)).rowcount:
        raise ValueError("code unavailable")
    c.execute("INSERT INTO partner_attribution(user,code,created) VALUES(?,?,?)",(user,code,now))

def verify(c,user,now,trial):
    row=c.execute("SELECT code FROM partner_attribution WHERE user=? AND verified IS NULL",(user,)).fetchone()
    if row:
        c.execute("UPDATE partner_attribution SET verified=?,trial=? WHERE user=?",(now,now if trial else None,user))
        c.execute("UPDATE partner_campaigns SET verified=verified+1,trials=trials+? WHERE code=?",(int(trial),row[0]))

def confirm_paid(c,user,now):
    row=c.execute("""SELECT a.code FROM partner_attribution a JOIN shops s ON s.user=a.user
      WHERE a.user=? AND a.verified IS NOT NULL AND a.paid IS NULL
      AND s.email_verified=1 AND s.plan IN ('starter','pro','business') AND s.status='active' AND s.until>?""",(user,now)).fetchone()
    if not row:raise ValueError("not eligible or already confirmed")
    c.execute("UPDATE partner_attribution SET paid=? WHERE user=?",(now,user))
    c.execute("UPDATE partner_campaigns SET paid=paid+1 WHERE code=?",(row[0],))

def set_enabled(c,code,enabled):
    code=normalize(code)
    if type(enabled) is not bool or not c.execute("UPDATE partner_campaigns SET enabled=? WHERE code=?",(int(enabled),code)).rowcount:
        raise ValueError("invalid status")
    return code
