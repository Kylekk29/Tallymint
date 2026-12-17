"""Tallymint single-node cloud API. Keep behind HTTPS; SQLite is the initial single-node database."""
import sys,os,json,math,tempfile,sqlite3,hashlib,hmac,secrets,time,re,base64,mimetypes,ipaddress,smtplib,urllib.parse,urllib.request,urllib.error
import logging
import ssl
import unicodedata
from email.message import EmailMessage
from pathlib import Path
from contextlib import contextmanager
import psycopg
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
try:
 from . import postgres_runtime, managed_validation, admin_identity, workspaces, staff, trials, order_pricing, partner_promos, commercial_policy, commercial_codes, billing, demo, onboarding, access_guards, shop_commit, operations, merchant_actors, deletion_journal, email_lifecycle
except ImportError:
 import postgres_runtime, managed_validation, admin_identity, workspaces, staff, trials, order_pricing, partner_promos, commercial_policy, commercial_codes, billing, demo, onboarding, access_guards, shop_commit, operations, merchant_actors, deletion_journal, email_lifecycle
DB=os.environ.get("TALLY_DB","data/tallymint.sqlite3");DATA=Path(os.environ.get("TALLY_DATA","data"));WEB=Path(__file__).resolve().parent.parent/"web";ORIGIN=os.environ.get("TALLY_ORIGIN","").rstrip("/")
def _allowed_origin_set():
 values={ORIGIN}
 if os.environ.get("TALLY_PRODUCTION","0")=="0":
  values.update({"https://tallymint.shop","http://localhost:5555","http://127.0.0.1:5555","http://localhost:8000","http://127.0.0.1:8000"})
 values.update(x.strip() for x in os.environ.get("TALLY_ALLOWED_ORIGINS","").split(",") if x.strip())
 values.discard("")
 return frozenset(values)
ALLOWED_ORIGINS=_allowed_origin_set()
def _valid_extra_origin(value):
 if not isinstance(value,str):return False
 label=r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
 origin=re.fullmatch(rf"https://(?:{label}\.)+{label}(?::([1-9][0-9]{{0,4}}))?",value)
 if not origin:return False
 host=urllib.parse.urlsplit(value).hostname
 return not (host.endswith(".localhost") or all(part.isdecimal() for part in host.split("."))
             or (origin[1] and (int(origin[1])>65535 or origin[1]=="443")))
USER=re.compile(r"^[a-z0-9_.-]{2,40}$");EMAIL=re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[^@\s]{2,}$");HASH=re.compile(r"^[a-f0-9]{64}$");INSECURE_HTTP=os.environ.get("TALLY_DEV_INSECURE_HTTP")=="1";COOKIE="tallymint-dev" if INSECURE_HTTP else "__Host-tallymint";PLANS=("pro","max","ultra")
# Versions displayed on the currently published legal pages.
LEGAL_VERSIONS={"terms":"2026-12-15","privacy":"2026-12-14"}
def validate_production_config():
 # Only the web service receives production credentials. Offline workers and
 # local development also import this module, without TALLY_PRODUCTION.
 if os.environ.get("TALLY_PRODUCTION","0")=="0":return
 if os.environ.get("TALLY_DEV_INSECURE_HTTP")=="1":raise ValueError("Development HTTP mode cannot be used in production")
 if os.environ["TALLY_PRODUCTION"]!="1":raise ValueError("TALLY_PRODUCTION must be 0 or 1")
 if not _valid_extra_origin(ORIGIN):
  raise ValueError("TALLY_ORIGIN must be a lowercase HTTPS origin without a path or default port")
 for allowed in ALLOWED_ORIGINS:
  if allowed==ORIGIN:continue
  if not _valid_extra_origin(allowed):raise ValueError("TALLY_ALLOWED_ORIGINS must contain exact lowercase origins without paths or wildcards")
 token=os.environ.get("TALLY_ADMIN_TOKEN","")
 if not re.fullmatch(r"[!-~]{32,200}",token) or token.startswith("replace-with-") or len(set(token))<8:
  raise ValueError("Generate a random TALLY_ADMIN_TOKEN with openssl rand -hex 32")
 encoded=os.environ.get("TALLY_MFA_KEY","")
 try:key=base64.b64decode(encoded,validate=True)
 except ValueError:key=b""
 if len(key)!=32 or len(set(key))<8 or token in (encoded,key.hex()):
  raise ValueError("Generate a separate TALLY_MFA_KEY with openssl rand -base64 32")
 if os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION")!="1":
  raise ValueError("Production requires TALLY_REQUIRE_EMAIL_VERIFICATION=1")
 if not all(os.environ.get(name,"").strip() for name in ("TALLY_SMTP_HOST","TALLY_SMTP_FROM")):
  raise ValueError("Set TALLY_SMTP_HOST and TALLY_SMTP_FROM")
 reply_to=os.environ.get("TALLY_SMTP_REPLY_TO","").strip()
 if reply_to and not EMAIL.fullmatch(reply_to):
  raise ValueError("TALLY_SMTP_REPLY_TO must be a single email address")
 port=os.environ.get("TALLY_SMTP_PORT","587")
 if not re.fullmatch(r"[0-9]{1,5}",port) or not 1<=int(port)<=65535:
  raise ValueError("Invalid TALLY_SMTP_PORT")
 if int(port)!=465 and os.environ.get("TALLY_SMTP_STARTTLS","1")!="1":
  raise ValueError("Production SMTP requires STARTTLS or implicit TLS on port 465")
 if bool(os.environ.get("TALLY_SMTP_USER"))!=bool(os.environ.get("TALLY_SMTP_PASSWORD")):
  raise ValueError("Set both TALLY_SMTP_USER and TALLY_SMTP_PASSWORD or neither")

validate_production_config()
def now():return int(time.time())
def custom_order_messages_enabled():return os.environ.get("TALLY_CUSTOM_ORDER_MESSAGES")=="1"
def sales_channels_enabled():return os.environ.get("TALLY_SALES_CHANNELS")=="1"
def order_pricing_preview_enabled():return os.environ.get("TALLY_ORDER_PRICING_PREVIEW")=="1"
def order_discounts_enabled():return os.environ.get("TALLY_ORDER_DISCOUNTS")=="1"
def order_payments_enabled():return os.environ.get("TALLY_ORDER_PAYMENTS")=="1"
def customers_enabled():return os.environ.get("TALLY_CUSTOMERS")=="1"
def partner_promos_enabled():return os.environ.get("TALLY_PARTNER_PROMOS")=="1" and not postgres_runtime.configured()
def preorders_enabled():return os.environ.get("TALLY_PREORDERS")=="1"
def client_ip(e):
 raw=e.get('HTTP_X_REAL_IP','').strip()
 try:return str(ipaddress.ip_address(raw))
 except ValueError:return str(e.get('REMOTE_ADDR','unknown'))[:80]
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def derive(p,s):return hashlib.scrypt(p.encode(),salt=s,n=32768,r=8,p=1,maxmem=64*1024*1024).hex()
@contextmanager
def db():
 if postgres_runtime.configured():
  with postgres_runtime.connect() as c:yield c
  return
 Path(DB).parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(DB,timeout=20,isolation_level=None);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA busy_timeout=20000")
 try:yield c
 finally:c.close()
def init():
 if (DATA/".restore-local"/"rollback.json").is_file():
  raise RuntimeError("Complete or roll back the interrupted local restore before starting Tallymint")
 if postgres_runtime.configured():
  postgres_runtime.initialize();return
 with db() as c:
  c.execute("PRAGMA journal_mode=WAL")
  c.executescript("""CREATE TABLE IF NOT EXISTS shops(user TEXT PRIMARY KEY,salt TEXT NOT NULL,pw TEXT NOT NULL,document TEXT NOT NULL,iv TEXT NOT NULL,until INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS invites(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL,until INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user),expires INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS admin_sessions(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS account_deletions(user TEXT PRIMARY KEY,requested INTEGER NOT NULL,purge_after INTEGER NOT NULL,backup_until INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS legal_consents(user TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,document TEXT NOT NULL CHECK(document IN ('terms','privacy')),version TEXT NOT NULL,accepted INTEGER NOT NULL,PRIMARY KEY(user,document));
  CREATE TABLE IF NOT EXISTS admin_credentials(id INTEGER PRIMARY KEY CHECK(id=1),salt TEXT NOT NULL,pw TEXT NOT NULL,changed BIGINT NOT NULL);
  CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY,window INTEGER NOT NULL,count INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS operations(user TEXT NOT NULL,op_id TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user,op_id));
  CREATE TABLE IF NOT EXISTS webhook_events(id TEXT PRIMARY KEY,created INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS admin_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,created INTEGER NOT NULL,action TEXT NOT NULL,target TEXT NOT NULL,detail TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS email_tokens(hash TEXT PRIMARY KEY,user TEXT NOT NULL,kind TEXT NOT NULL,expires INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS email_preferences(
   user TEXT PRIMARY KEY REFERENCES shops(user) ON DELETE CASCADE,
   marketing_email INTEGER NOT NULL DEFAULT 0 CHECK(marketing_email IN (0,1)),
   update_email INTEGER NOT NULL DEFAULT 0 CHECK(update_email IN (0,1)),
   updated INTEGER NOT NULL);
  CREATE TABLE IF NOT EXISTS license_codes(hash TEXT PRIMARY KEY,user TEXT NOT NULL,plan TEXT NOT NULL,days INTEGER NOT NULL,expires INTEGER NOT NULL,created INTEGER NOT NULL,redeemed INTEGER);
  CREATE TABLE IF NOT EXISTS public_orders(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user) ON DELETE CASCADE,expires INTEGER NOT NULL,body TEXT NOT NULL);CREATE INDEX IF NOT EXISTS public_orders_user ON public_orders(user);""")
  cols={x["name"] for x in c.execute("PRAGMA table_info(shops)")}
  for name,decl in (("revision","INTEGER NOT NULL DEFAULT 1"),("email","TEXT NOT NULL DEFAULT ''"),("plan","TEXT NOT NULL DEFAULT 'trial'"),("status","TEXT NOT NULL DEFAULT 'active'"),("stripe_customer","TEXT NOT NULL DEFAULT ''"),("stripe_subscription","TEXT NOT NULL DEFAULT ''"),("email_verified","INTEGER NOT NULL DEFAULT 1")):
   if name not in cols:c.execute(f"ALTER TABLE shops ADD COLUMN {name} {decl}")
  c.executescript(admin_identity.DDL)
  # Existing receipts lack a reliable committed revision; leave them unverifiable.
  c.execute("BEGIN IMMEDIATE")
  cols={x["name"] for x in c.execute("PRAGMA table_info(operations)")}
  if "committed_revision" not in cols:c.execute("ALTER TABLE operations ADD COLUMN committed_revision INTEGER")
  if "request_hash" not in cols:c.execute("ALTER TABLE operations ADD COLUMN request_hash TEXT")
  cols={x["name"] for x in c.execute("PRAGMA table_info(sessions)")}
  for name,decl in (("session_id","TEXT"),("created","INTEGER NOT NULL DEFAULT 0"),("device","TEXT NOT NULL DEFAULT ''")):
   if name not in cols:c.execute(f"ALTER TABLE sessions ADD COLUMN {name} {decl}")
  c.execute("UPDATE sessions SET session_id=lower(hex(randomblob(16))) WHERE session_id IS NULL")
  c.execute("CREATE UNIQUE INDEX IF NOT EXISTS session_public_id ON sessions(session_id)")
  c.execute("CREATE INDEX IF NOT EXISTS session_user_expiry ON sessions(user,expires)")
  workspaces.migrate(c)
  staff.migrate(c)
  trials.migrate(c)
  partner_promos.migrate(c)
  commercial_policy.migrate(c)
  commercial_codes.migrate(c)
  billing.migrate(c)
  onboarding.migrate(c)
  shop_commit.migrate_intents(c)
  # A retained deletion request remains authoritative after upgrading old code.
  inconsistent=c.execute(f"""SELECT s.user,d.requested FROM shops s JOIN account_deletions d ON d.user=s.user
    WHERE s.{access_guards.SHOP_NOT_DELETING}""").fetchall()
  for deletion in inconsistent:
   user=deletion["user"]
   deletion_journal.record(DATA,user,deletion["requested"])
   c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user=?",(user,))
   billing.close_deleted_shop_requests(c,user,now())
   access_guards.revoke_deleted_shop_access(c,user,staff_enabled=True)
  backfill_entitlement_snapshots(c)
  demo.migrate(DATA)
  c.commit()
def issue_invite(c,days,valid):
 if type(days) is not int or type(valid) is not int or not 1<=days<=3660 or not 1<=valid<=30:raise ValueError("invalid duration")
 token=secrets.token_urlsafe(32);created=now()
 c.execute("INSERT INTO invites VALUES(?,?,?)",(digest(token),created+valid*86400,created+days*86400))
 return token
def invite(days=90,valid=7):
 with db() as c:return issue_invite(c,days,valid)
def rate(c,key,limit=12):
 t=now()
 if t%3600==0:c.execute("DELETE FROM attempts WHERE window<?",(t-86400,))
 return c.execute("INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN attempts.window<=? THEN 1 ELSE attempts.count+1 END,window=CASE WHEN attempts.window<=? THEN ? ELSE attempts.window END RETURNING count",(key,t,t-900,t-900,t)).fetchone()[0]<=limit
def cookie(token="",age=0):return ("Set-Cookie",f"{COOKIE}={token}; Path=/; HttpOnly{'' if INSECURE_HTTP else '; Secure'}; SameSite=Strict; Max-Age={age}")
def demo_token(e):
 return next((v.strip().split("=",1)[1] for v in e.get("HTTP_COOKIE","").split(";") if v.strip().startswith(demo.cookie_name()+"=")),"")
def auth(c,e):
 token=next((v.strip().split("=",1)[1] for v in e.get("HTTP_COOKIE","").split(";") if v.strip().startswith(COOKIE+"=")),"")
 if not token or len(token)>200:return None,None
 r=c.execute("SELECT s.* FROM shops s JOIN sessions t ON t.user=s.user WHERE t.hash=? AND t.expires>?",(digest(token),now())).fetchone()
 if r is not None and not access_guards.shop_accessible(r):return None,token
 if not postgres_runtime.configured():
  r=workspaces.select(c,e,r) if r else staff.select(sys.modules[__name__],c,e,token)
 return (r if access_guards.shop_accessible(r) else None),token
def staff_info(e,r):
 if not e.get("tally.staff"):return {}
 return {"staff":True,"actor":e["tally.actor"],"display_name":e.get("tally.display_name",e["tally.actor"]),"role":e["tally.role"],"user":r["user"]}
def shop_document(r, role="owner"):
 """Viewer responses are an inventory projection, not an editable snapshot."""
 f=json.loads(r["document"])
 if role!="viewer":return f
 data=f["data"]
 reserved={}
 for order in data["orders"]:
  if order["state"] in ("hold","unpaid","paid"):
   for line in order["lines"]:reserved[line["id"]]=reserved.get(line["id"],0)+(order["preorderAllocated"] if order.get("kind")=="preorder" else line["qty"])
 if data.get("preorderBatches"):
  batches=managed_validation.preorder_batches.records(data,{i["id"]:i for i in data["items"]})
  quantities=managed_validation.preorder_batches.quantities(data,batches)
  for item,qty in quantities[2].items():reserved[item]=reserved.get(item,0)+qty
 fields=("id","sku","name","color","size","specs","price","stock","low","img","art","archived")
 items=[dict({k:item[k] for k in fields if k in item},reserved=reserved.get(item["id"],0)) for item in data["items"]]
 return {"format":"Tallymint-2","user":r["user"],"data":{"v":1,"name":data["name"],"viewerInventory":True,
         "items":items,"orders":[],"money":[],"methods":[],"pre":[],"moves":[],"serial":0}}

def due_document(row,at_ms):
 """Compute deadline transitions using server time; encrypted legacy shops are opaque."""
 f=json.loads(row["document"])
 if not managed(f):return None,()
 due=[o for o in f["data"]["orders"] if o["state"]=="hold" and o["until"]<=at_ms]
 if not due:return None,()
 for order in due:order["state"]="expired"
 return f,due

def expire_locked(c,row,at_ms):
 """Caller holds the shared writer transaction. Never touch cash or physical stock."""
 f,due=due_document(row,at_ms)
 if not due:return row,0
 c.execute("UPDATE shops SET document=?,revision=revision+1 WHERE user=? AND revision=?",(json.dumps(f,separators=(",",":")),row["user"],row["revision"]))
 for order in due:
  portal=order.get("portal")
  if not portal:continue
  # Update an existing projection only; never recreate a revoked link.
  key=digest(portal["token"])
  projection=c.execute("SELECT body FROM public_orders WHERE hash=? AND user=? AND expires>?",(key,row["user"],at_ms//1000)).fetchone()
  if projection:
   body=json.loads(projection["body"]);body["state"]="expired";body["tracking"]=""
   c.execute("UPDATE public_orders SET body=? WHERE hash=? AND user=?",(json.dumps(body,ensure_ascii=False,separators=(",",":")),key,row["user"]))
 return c.execute("SELECT * FROM shops WHERE user=?",(row["user"],)).fetchone(),len(due)

def expire_due_shops():
 """Bounded per-shop reads and transactions; safe to run from a separate worker."""
 count=0;after=""
 while True:
  with db() as c:users=[r["user"] for r in c.execute("SELECT user FROM shops WHERE user>? ORDER BY user LIMIT 100",(after,)).fetchall()]
  if not users:return count
  for user in users:
   with db() as c:
    row=c.execute("SELECT * FROM shops WHERE user=?",(user,)).fetchone()
    if not row or not due_document(row,now()*1000)[1]:continue
    c.execute("BEGIN IMMEDIATE")
    row=c.execute("SELECT * FROM shops WHERE user=?",(user,)).fetchone()
    if row:
     _,changed=expire_locked(c,row,now()*1000);count+=changed
    c.commit()
  after=users[-1]

def revoke_token(c,token):
 if token:
  c.execute("DELETE FROM sessions WHERE hash=?",(digest(token),))
  if not postgres_runtime.configured():c.execute("DELETE FROM staff_sessions WHERE hash=?",(digest(token),))
def device_label(e):
 ua=e.get("HTTP_USER_AGENT","")[:512].lower()
 os_name="iPhone" if "iphone" in ua else "iPad" if "ipad" in ua else "Android" if "android" in ua else "Windows" if "windows" in ua else "macOS" if "macintosh" in ua else "Linux" if "linux" in ua else "未知裝置"
 browser="Edge" if "edg/" in ua or "edgios/" in ua else "Firefox" if "firefox/" in ua or "fxios/" in ua else "Chrome" if "chrome/" in ua or "crios/" in ua else "Safari" if "safari/" in ua else "瀏覽器"
 return os_name+" · "+browser
def issue(c,user,e):
 token=secrets.token_urlsafe(32);created=now()
 c.execute("DELETE FROM sessions WHERE expires<=?",(created,))
 c.execute("INSERT INTO sessions(hash,user,expires,session_id,created,device) VALUES(?,?,?,?,?,?)",(digest(token),user,created+43200,secrets.token_hex(16),created,device_label(e)))
 return cookie(token,43200)
def account_v2_enabled():return os.environ.get("TALLY_ACCOUNT_V2","0")=="1"
def managed(f):return isinstance(f,dict) and f.get("format")=="Tallymint-2"
def reserved_shop_user(user):
 return user.endswith(".") or bool(re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]",user.split(".")[0]))

def shop_slug_base(name):
 letters="".join(ch for ch in unicodedata.normalize("NFKD",name.lower()) if not unicodedata.combining(ch))
 base=re.sub(r"[^a-z0-9]+","-",letters).strip("-")[:40].rstrip("-")
 if len(base)<2 or reserved_shop_user(base) or base=="admin":return "shop-"+secrets.token_hex(6)
 return base

def shop_name_key(name):
 # Normalize case, full-width characters, combining forms and whitespace.
 return " ".join(unicodedata.normalize("NFKC",name).casefold().split())


def shop_name_taken(c,name,exclude_user=""):
 # Called only under the registration/PUT writer lock. Legacy encrypted
 # documents have no visible name. Project only the name, not merchant data.
 key=shop_name_key(name)
 if postgres_runtime.configured():
  rows=c.execute("SELECT document::jsonb->'data'->>'name' AS name FROM shops WHERE user<>? AND document::jsonb->>'format'='Tallymint-2'",(exclude_user,))
 else:
  rows=c.execute("SELECT json_extract(document,'$.data.name') AS name FROM shops WHERE user<>? AND json_extract(document,'$.format')='Tallymint-2'",(exclude_user,))
 return any(isinstance(row["name"],str) and shop_name_key(row["name"])==key for row in rows)


def grant_manual_access(c,shop,plan,days,source,source_id,actor):
 ts=now();start,end=commercial_policy.grant_period(ts,days,shop["until"])
 updated=c.execute(f"UPDATE shops SET until=?,plan=?,status='active' WHERE user=? AND {access_guards.SHOP_NOT_DELETING}",(end,plan,shop["user"]))
 if not updated.rowcount:raise ValueError("shop unavailable")
 if not postgres_runtime.configured():
  c.execute("""INSERT INTO entitlement_grants
    (shop_id,source_type,source_id,plan,benefit,effective_start,effective_end,units,snapshot,created_by,created)
    VALUES (?,?,?,?,'subscription',?,?,?,'{}',?,?)""",
    (shop["user"],source,source_id,plan,start,end,days,actor,ts))
 return end

def shop_user_taken(c,user):
 if c.execute("SELECT 1 FROM shops WHERE user=?",(user,)).fetchone():return True
 return not postgres_runtime.configured() and bool(c.execute("SELECT 1 FROM staff_accounts WHERE login=?",(user,)).fetchone())

def available_shop_slug(c,base):
 # The caller holds the same writer lock through the shop insert.
 for number in range(1,21):
  suffix="" if number==1 else "-"+str(number)
  candidate=base[:40-len(suffix)].rstrip("-")+suffix
  if not shop_user_taken(c,candidate):return candidate
 for _ in range(3):
  candidate="shop-"+secrets.token_hex(6)
  if not shop_user_taken(c,candidate):return candidate
 raise RuntimeError("暫時未能分配店舖網址，請稍後再試")

def valid_managed(f,user):
 if not isinstance(f,dict) or set(f)!={"format","user","data"} or not managed(f) or f["user"]!=user:return False
 d=f["data"]
 if not isinstance(d,dict) or d.get("v")!=1 or not isinstance(d.get("id"),str) or not re.fullmatch(r"[0-9A-F]{16}",d["id"]):return False
 if not isinstance(d.get("name"),str) or not 1<=len(d["name"].strip())<=80 or type(d.get("serial")) is not int or d["serial"]<0:return False
 if any(not isinstance(d.get(k),list) or any(not isinstance(x,dict) for x in d[k]) for k in ("items","orders","money","methods","pre","moves")):return False
 try:return managed_validation.validate(d,user) and len(json.dumps(f,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode())<=95_000_000
 except (TypeError,ValueError,UnicodeError,RecursionError,KeyError):return False
def file_iv(f):return "" if managed(f) else f["iv"]
def file_size(f):return len(json.dumps(f,separators=(",",":"),ensure_ascii=False).encode()) if managed(f) else len(f["blob"])
def legacy_to_managed(f,pw,user):
 key=hashlib.pbkdf2_hmac("sha256",pw.encode(),base64.b64decode(f["salt"]),600000,dklen=32)
 raw=AESGCM(key).decrypt(base64.b64decode(f["iv"]),base64.b64decode(f["blob"]),user.encode())
 result={"format":"Tallymint-2","user":user,"data":json.loads(raw)}
 if not valid_managed(result,user):raise ValueError("Invalid legacy data")
 merchant_actors.strip_untrusted(result["data"])
 return result
def email_accounts(c,email):
 return c.execute("SELECT * FROM shops WHERE lower(email)=? AND status<>'deletion_scheduled' ORDER BY user LIMIT 2",(email.lower(),)).fetchall()
def valid_file(f,user):
 if managed(f):return valid_managed(f,user)
 if not isinstance(f,dict) or set(f)!={"format","user","salt","iv","blob"} or f.get("format")!="Tallymint-1" or f.get("user")!=user:return False
 try:
  if not all(isinstance(f[k],str) for k in ("salt","iv","blob")) or len(f["salt"])!=24 or len(f["iv"])!=16 or not 24<=len(f["blob"])<=95_000_000:return False
  return len(base64.b64decode(f["salt"],validate=True))==16 and len(base64.b64decode(f["iv"],validate=True))==12 and len(base64.b64decode(f["blob"],validate=True))>=16
 except (ValueError,TypeError):return False
def stripe_enabled():return os.environ.get("TALLY_ENABLE_STRIPE","0")=="1"
# Limit the encoded encrypted document, not merchant contents or image objects.
DOCUMENT_LIMITS={"free":4*1024*1024,"trial":4*1024*1024,"starter":16*1024*1024,"pro":32*1024*1024,"max":64*1024*1024,"business":90*1024*1024,"ultra":90*1024*1024}
def document_limit(r):
 plan=r["plan"] if r["until"]>now() and r["status"] in ("active","trialing") else "free"
 return DOCUMENT_LIMITS.get(plan,DOCUMENT_LIMITS["free"])
def document_usage(r):return file_size(json.loads(r["document"]))
def document_allowed(r,f,c=None):
 # Existing oversized documents can be preserved or reduced following a downgrade.
 if file_size(f)>max(document_limit(r),document_usage(r)):return False
 if managed(f) and managed(json.loads(r["document"])):
  prior=json.loads(r["document"])["data"];limits=entitlement(r,c)["limits"]
  if f["data"]["id"]!=prior["id"] or f["data"]["serial"]<prior["serial"]:return False
  if limits["items"]!=-1 and len(f["data"]["items"])>max(limits["items"],len(prior["items"])):return False
  if limits["orders"]!=-1 and f["data"]["serial"]>max(limits["orders"],prior["serial"]):return False
 return True
def backfill_entitlement_snapshots(c):
 for row in c.execute("SELECT user,plan,document FROM shops").fetchall():
  if c.execute("SELECT 1 FROM shop_entitlement_snapshots WHERE user=?",(row["user"],)).fetchone():continue
  try:modern=managed(json.loads(row["document"]))
  except Exception:modern=False
  plan=row["plan"]
  items={"trial":500 if modern else 30,"starter":500,"pro":2000,"business":10000,"free":30}.get(plan,300)
  orders=-1 if (plan=="trial" and modern) or plan in ("starter","pro","business") else 30
  commercial_policy.record_shop_limits(c,row["user"],plan,{"items":items,"orders":orders},now())

def entitlement(r,c=None,policy=None):
 active=r["until"]>now() and r["status"] in ("active","trialing")
 plan=r["plan"] if active else "free"
 modern=managed(json.loads(r["document"]))
 if policy is None and c is not None and not postgres_runtime.configured():
  try:policy=commercial_policy.active(c)
  except Exception:policy=commercial_policy.DEFAULT_POLICY
 if policy is None:policy=commercial_policy.DEFAULT_POLICY
 snap=commercial_policy.shop_limits(c,r["user"],plan) if (c is not None and active) else None
 limits=snap if snap else commercial_policy.plan_limits(policy,plan,modern)
 return {"active":active,"plan":plan,"status":r["status"],"until":r["until"]*1000,"revision":r["revision"],"limits":limits,"document_storage":{"encoded_bytes":document_usage(r),"limit_bytes":document_limit(r)},"email_verified":bool(r["email_verified"]),"stripe_enabled":stripe_enabled(),"policy_version":policy.get("version",commercial_policy.DEFAULT_VERSION)}
PREVIEW_MAIL=False
EMAIL_PREFERENCES=("marketing_email","update_email")
def save_email_preferences(c,user,choices):
 c.execute("""INSERT INTO email_preferences(user,marketing_email,update_email,updated)
              VALUES(?,?,?,?) ON CONFLICT(user) DO UPDATE SET
              marketing_email=excluded.marketing_email,update_email=excluded.update_email,
              updated=excluded.updated""",(user,choices["marketing_email"],choices["update_email"],now()))

def mail_ready():return bool(os.environ.get("TALLY_SMTP_HOST") and os.environ.get("TALLY_SMTP_FROM"))
def send_email(to,subject,body):
 host=os.environ.get("TALLY_SMTP_HOST","");sender=os.environ.get("TALLY_SMTP_FROM","")
 if not host or not sender:raise RuntimeError("電郵服務尚未設定")
 port=int(os.environ.get("TALLY_SMTP_PORT","587"))
 msg=EmailMessage()
 msg["From"]=sender
 msg["To"]=to
 msg["Subject"]=subject
 reply_to=os.environ.get("TALLY_SMTP_REPLY_TO","").strip()
 if reply_to:msg["Reply-To"]=reply_to
 msg.set_content(body)
 if port==465:connection=smtplib.SMTP_SSL(host,port,timeout=20,context=ssl.create_default_context())
 else:connection=smtplib.SMTP(host,port,timeout=20)
 with connection as smtp:
  if port!=465 and os.environ.get("TALLY_SMTP_STARTTLS","1")=="1":smtp.starttls(context=ssl.create_default_context())
  user=os.environ.get("TALLY_SMTP_USER","")
  if user:smtp.login(user,os.environ.get("TALLY_SMTP_PASSWORD",""))
  smtp.send_message(msg)
def verify_url(token):return ORIGIN+"/app#"+urllib.parse.urlencode({"verify":token})
def prepare_email_link(c,user,kind):
 # Hold the writer lock only for issuance. Older links remain usable during SMTP.
 created=now()
 c.execute("DELETE FROM email_tokens WHERE expires<=?",(created,))
 previous=[row["hash"] for row in c.execute("SELECT hash FROM email_tokens WHERE user=? AND kind=?",(user,kind))]
 token=secrets.token_urlsafe(32)
 c.execute("INSERT INTO email_tokens VALUES(?,?,?,?)",(digest(token),user,kind,created+(1800 if kind=="reset" else 86400)))
 return token,previous

def deliver_email_link(c,kind,token,previous,to,subject,body):
 # The issuing transaction is committed. Only retire known hashes, never
 # reinsert a link consumed or revoked by a concurrent request.
 try:send_email(to,subject,body)
 except Exception:
  logging.getLogger(__name__).warning("Email delivery failed (%s)",kind)
  c.execute("DELETE FROM email_tokens WHERE hash=?",(digest(token),))
  return False
 if previous:
  c.execute("BEGIN IMMEDIATE")
  for old in previous:c.execute("DELETE FROM email_tokens WHERE hash=?",(old,))
  c.commit()
 return True

def claim_verified_trial(c,user):
 repeated=False
 if not postgres_runtime.configured():
  repeated=trials.confirm(c,user,now(),os.environ.get("TALLY_MFA_KEY","").encode())
  trial=c.execute("SELECT 1 FROM shops WHERE user=? AND plan='trial' AND status='trialing' AND until>?",(user,now())).fetchone()
  partner_promos.verify(c,user,now(),not repeated and bool(trial))
 return repeated

def support_email():
 value=os.environ.get("TALLY_SUPPORT_EMAIL","").strip()
 return value if len(value)<=254 and EMAIL.fullmatch(value) and not any(x in value for x in ("?","#","%","<",">",'"')) else ""

def audit(c,action,target,detail=""):
 c.execute("INSERT INTO admin_audit(created,action,target,detail) VALUES(?,?,?,?)",(now(),action,str(target)[:80],str(detail)[:240]))
 c.execute("DELETE FROM admin_audit WHERE created<?",(now()-180*86400,))
def response(start,status,data,headers=()):
 b=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode();start(status,[("Content-Type","application/json; charset=utf-8"),("Content-Length",str(len(b))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),*headers]);return [b]
def send_file(start,status,b,mime,headers=()):
 start(status,[("Content-Type",mime),("Content-Length",str(len(b))),("X-Content-Type-Options","nosniff"),("X-Frame-Options","DENY"),("Permissions-Policy","camera=(self), microphone=(), geolocation=()"),("Referrer-Policy","no-referrer"),*headers]);return [b]
def json_pairs(pairs):
 out={}
 for key,value in pairs:
  if key in out:raise ValueError("duplicate JSON key")
  out[key]=value
 return out

def json_float(value):
 number=float(value)
 if not math.isfinite(number):raise ValueError("non-finite JSON number")
 return number

def json_constant(value):raise ValueError("invalid JSON constant")

def json_depth(value,depth=0):
 if depth>64:raise ValueError("JSON nesting too deep")
 if isinstance(value,dict):
  for child in value.values():json_depth(child,depth+1)
 elif isinstance(value,list):
  for child in value:json_depth(child,depth+1)

# Bound reads before JSON decoding. Only document and image writes need large bodies.
BODY_LIMITS={
 ("PUT","/api/shop"):100_000_000,
 ("POST","/api/auth/migrate"):100_000_000,
 ("POST","/api/auth/password/change"):100_000_000,
 ("POST","/api/register"):5_000_000,
 ("POST","/api/images"):17_001_024,
 ("POST","/api/billing/requests/proof"):12_000_000,
 ("PUT","/api/demo/session"):700_000,
}
def payload(e):
 if e.get("CONTENT_TYPE","").split(";")[0]!="application/json":raise ValueError("JSON required")
 n=int(e.get("CONTENT_LENGTH") or 0)
 if n<=0 or n>BODY_LIMITS.get((e.get("REQUEST_METHOD"),e.get("PATH_INFO")),65536):raise ValueError("invalid body size")
 raw=e["wsgi.input"].read(n)
 if len(raw)!=n:raise ValueError("incomplete JSON body")
 try:p=json.loads(raw,object_pairs_hook=json_pairs,parse_float=json_float,parse_constant=json_constant)
 except RecursionError as ex:raise ValueError("JSON nesting too deep") from ex
 if not isinstance(p,dict):raise ValueError("invalid JSON")
 json_depth(p)
 return p
ADMIN_COOKIE="tallymint-admin-dev" if INSECURE_HTTP else "__Host-tallymint-admin"
def admin_cookie(token="",age=0):return ("Set-Cookie",f"{ADMIN_COOKIE}={token}; Path=/; HttpOnly{'' if INSECURE_HTTP else '; Secure'}; SameSite=Strict; Max-Age={age}")
def admin_session_token(e):
 return next((v.strip().split("=",1)[1] for v in e.get("HTTP_COOKIE","").split(";") if v.strip().startswith(ADMIN_COOKIE+"=")),"")
def admin_digest(token):
 return hmac.new(os.environ.get("TALLY_ADMIN_TOKEN","").encode(),token.encode(),hashlib.sha256).hexdigest()
def admin_credential(c):
 return c.execute("SELECT salt,pw,changed FROM admin_credentials WHERE id=1").fetchone()
def admin_password_ok(c,provided):
 secret=os.environ.get("TALLY_ADMIN_TOKEN","")
 if not secret or not isinstance(provided,str) or not 1<=len(provided)<=1024:return False
 row=admin_credential(c)
 if row:return hmac.compare_digest(derive(provided,bytes.fromhex(row["salt"])),row["pw"])
 return hmac.compare_digest(provided.encode(),secret.encode())
def admin_password_valid(password):
 return isinstance(password,str) and 12<=len(password)<=200 and bool(password.strip()) and not any(ord(c)<32 for c in password)
def write_admin_password(c,password):
 # Caller holds the database writer lock; credentials and all session revocations
 # commit together. Never store or audit the plaintext.
 salt=secrets.token_bytes(16)
 c.execute("INSERT INTO admin_credentials(id,salt,pw,changed) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET salt=excluded.salt,pw=excluded.pw,changed=excluded.changed",(salt.hex(),derive(password,salt),now()))
 c.execute("DELETE FROM admin_sessions")
 audit(c,"admin.password.change","platform","all admin sessions revoked")
def reset_admin_password(password):
 if not admin_password_valid(password):raise ValueError("Admin password must be 12–200 characters without control characters")
 with db() as c:
  c.execute("BEGIN IMMEDIATE")
  if not postgres_runtime.configured():admin_identity.clear(c)
  write_admin_password(c,password);c.commit()
def admin_cookie_ok(e,c):
 token=admin_session_token(e)
 return bool(os.environ.get("TALLY_ADMIN_TOKEN") and 20<=len(token)<=200 and c.execute("SELECT 1 FROM admin_sessions WHERE hash=? AND expires>?",(admin_digest(token),now())).fetchone())
def admin_mfa_required():return os.environ.get("TALLY_PRODUCTION")=="1"
def admin_ok(e,c=None):
 secret=os.environ.get("TALLY_ADMIN_TOKEN","")
 if not secret or c is None:return False
 if not postgres_runtime.configured() and admin_identity.enabled(c):return admin_cookie_ok(e,c) and bool(admin_identity.actor(c,admin_digest(admin_session_token(e))))
 if admin_mfa_required():return False
 # Legacy bearer access is available only before the first password is set.
 if not admin_credential(c) and hmac.compare_digest(e.get("HTTP_AUTHORIZATION","").encode(),("Bearer "+secret).encode()):return True
 return admin_cookie_ok(e,c)
def stripe_request(path,params):
 key=os.environ.get("STRIPE_SECRET_KEY","")
 if not key:raise RuntimeError("Stripe 尚未設定")
 if not isinstance(path,str) or not re.fullmatch(r"[A-Za-z0-9_/-]+",path):raise ValueError("Invalid Stripe API path")
 req=urllib.request.Request("https://api.stripe.com/v1/"+path,data=urllib.parse.urlencode(params).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/x-www-form-urlencoded"})
 with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read()) # nosec B310 - fixed HTTPS Stripe host and allowlisted relative API path
def plan_for_price(price):return next((p for p in PLANS if os.environ.get("STRIPE_PRICE_"+p.upper())==price),"free")
def stripe_delete(path):
 key=os.environ.get("STRIPE_SECRET_KEY","")
 if not key:raise RuntimeError("Stripe 尚未設定，請先取消訂閱")
 if not isinstance(path,str) or not re.fullmatch(r"[A-Za-z0-9_/-]+",path):raise ValueError("Invalid Stripe API path")
 req=urllib.request.Request("https://api.stripe.com/v1/"+path,headers={"Authorization":"Bearer "+key},method="DELETE")
 with urllib.request.urlopen(req,timeout=20) as r:return json.loads(r.read()) # nosec B310 - fixed HTTPS Stripe host and allowlisted relative API path
# Provisional technical limits, not public pricing commitments.
IMAGE_LIMITS={"free":(128*1024**2,1000),"trial":(128*1024**2,1000),"starter":(512*1024**2,3000),"pro":(2*1024**3,10000),"max":(3*1024**3,20000),"business":(5*1024**3,30000),"ultra":(5*1024**3,30000)}
def image_limits(r):
 plan=r["plan"] if r["until"]>now() and r["status"] in ("active","trialing") else "free"
 return IMAGE_LIMITS.get(plan,IMAGE_LIMITS["free"])

def image_usage(user,target=None):
 # Read actual storage, including pre-existing images; no schema migration or
 # accounting drift after failed uploads. Prefix listing is an interim approach.
 bucket=os.environ.get("TALLY_S3_BUCKET","");used=count=0;existing=None
 if bucket:
  prefix=f"shops/{user}/images/"
  for page in s3().get_paginator("list_objects_v2").paginate(Bucket=bucket,Prefix=prefix):
   for obj in page.get("Contents",[]):
    key,size=obj["Key"],obj["Size"];used+=size;count+=1
    if target is not None and key==prefix+target:existing=size
 else:
  folder=DATA/"images"/user
  if folder.is_dir():
   for p in folder.iterdir():
    if not p.is_file():continue
    try:size=p.stat().st_size
    except FileNotFoundError:continue
    used+=size;count+=1
    if target is not None and p.name==target:existing=size
 return used,count,existing

def delete_images(user):
 bucket=os.environ.get("TALLY_S3_BUCKET","")
 if bucket:
  client=s3();prefix=f"shops/{user}/images/";token=None
  while True:
   args={"Bucket":bucket,"Prefix":prefix}
   if token:args["ContinuationToken"]=token
   page=client.list_objects_v2(**args)
   keys=[{"Key":x["Key"]} for x in page.get("Contents",[])]
   if keys:
    result=client.delete_objects(Bucket=bucket,Delete={"Objects":keys,"Quiet":True})
    if result.get("Errors"):raise RuntimeError("Image deletion incomplete")
   if not page.get("IsTruncated"):break
   token=page.get("NextContinuationToken")
   if not token:raise RuntimeError("Image listing incomplete")
  if client.list_objects_v2(Bucket=bucket,Prefix=prefix,MaxKeys=1).get("Contents"):raise RuntimeError("Image deletion incomplete")
 else:
  import shutil
  folder=DATA/"images"/user
  if folder.exists():shutil.rmtree(folder)

def s3():
 import boto3
 return boto3.client("s3",endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,region_name=os.environ.get("TALLY_S3_REGION","auto"),aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"))
def store_image(user,h,b,mime):
 bucket=os.environ.get("TALLY_S3_BUCKET","")
 if bucket:s3().put_object(Bucket=bucket,Key=f"shops/{user}/images/{h}",Body=b,ContentType=mime,CacheControl="private, max-age=86400, immutable",Metadata={"sha256":h})
 else:
  p=DATA/"images"/user/h;p.parent.mkdir(parents=True,exist_ok=True)
  if p.is_file() and p.stat().st_size==len(b) and p.read_bytes()==b:return
  temporary=None
  try:
   with tempfile.NamedTemporaryFile(dir=p.parent,prefix=".upload-",delete=False) as stream:
    temporary=Path(stream.name);stream.write(b);stream.flush();os.fsync(stream.fileno())
   os.replace(temporary,p)
  finally:
   if temporary is not None:temporary.unlink(missing_ok=True)
def load_image(user,h):
 bucket=os.environ.get("TALLY_S3_BUCKET","")
 if bucket:
  o=s3().get_object(Bucket=bucket,Key=f"shops/{user}/images/{h}");return o["Body"].read(),o.get("ContentType","image/jpeg")
 p=DATA/"images"/user/h
 if not p.is_file():return None,None
 b=p.read_bytes();m="image/jpeg" if b.startswith(b"\xff\xd8") else "image/png" if b.startswith(b"\x89PNG\r\n\x1a\n") else "image/webp";return b,m
def billing_proof_path(user,request_id):
 if not USER.fullmatch(user) or not billing.ID.fullmatch(request_id):raise ValueError("invalid proof path")
 return DATA/"billing_proofs"/user/(request_id+".bin")
def store_billing_proof(user,request_id,b):
 p=billing_proof_path(user,request_id);p.parent.mkdir(parents=True,exist_ok=True)
 temporary=None
 try:
  with tempfile.NamedTemporaryFile(dir=p.parent,prefix=".proof-",delete=False) as stream:
   temporary=Path(stream.name);stream.write(b);stream.flush();os.fsync(stream.fileno())
  os.replace(temporary,p)
 finally:
  if temporary is not None:temporary.unlink(missing_ok=True)
def load_billing_proof(user,request_id):
 p=billing_proof_path(user,request_id)
 return p.read_bytes() if p.is_file() else None
def delete_billing_proofs(user):
 import shutil
 folder=DATA/"billing_proofs"/user
 if folder.exists():shutil.rmtree(folder)
def purge_due_accounts(at=None):
 at=now() if at is None else at;purged=0
 with db() as c:
  rows=c.execute("SELECT user FROM account_deletions WHERE purge_after<=? ORDER BY purge_after LIMIT 100",(at,)).fetchall()
  for row in rows:
   user=row["user"]
   c.execute("BEGIN IMMEDIATE")
   try:
    due=c.execute("SELECT s.status,d.requested FROM account_deletions d JOIN shops s ON s.user=d.user WHERE d.user=? AND d.purge_after<=?",(user,at)).fetchone()
    if not due or access_guards.shop_accessible(due):
     c.rollback();continue
    deletion_journal.record(DATA,user,due["requested"])
    delete_images(user);delete_billing_proofs(user)
    if not postgres_runtime.configured():
     c.execute("DELETE FROM billing_proofs WHERE shop_id=?",(user,))
     billing.detach_deleted_shop_history(c,user,at)
    c.execute("DELETE FROM sessions WHERE user=?",(user,));c.execute("DELETE FROM operations WHERE user=?",(user,));c.execute("DELETE FROM email_tokens WHERE user=?",(user,));c.execute("DELETE FROM license_codes WHERE user=?",(user,));c.execute("DELETE FROM public_orders WHERE user=?",(user,));c.execute("DELETE FROM trial_records WHERE user=?",(user,));c.execute("DELETE FROM shop_entitlement_snapshots WHERE user=?",(user,));c.execute("DELETE FROM account_deletions WHERE user=?",(user,));c.execute("DELETE FROM shops WHERE user=?",(user,))
    c.commit();purged+=1
   except Exception:
    c.rollback();logging.getLogger(__name__).warning("Scheduled account purge transaction failed")
 return purged
def stripe_shop_matches(c,user,subscription):
 if not deletion_journal.contains(DATA,user):return True
 shop=c.execute("SELECT stripe_subscription FROM shops WHERE user=?",(user,)).fetchone()
 return bool(shop and subscription and shop["stripe_subscription"]==subscription)

def stripe_webhook(e,start,send):
 raw=e["wsgi.input"].read(10_000_001);secret=os.environ.get("STRIPE_WEBHOOK_SECRET","")
 if len(raw)>10_000_000 or not secret:return send("503 Service Unavailable",{"error":"webhook not configured"})
 parts={}
 for x in e.get("HTTP_STRIPE_SIGNATURE","").split(","):
  if "=" in x:k,v=x.split("=",1);parts.setdefault(k,[]).append(v)
 ts=(parts.get("t") or [""])[0]
 if not ts.isdigit() or abs(now()-int(ts))>300:return send("400 Bad Request",{"error":"invalid webhook timestamp"})
 expected=hmac.new(secret.encode(),ts.encode()+b"."+raw,hashlib.sha256).hexdigest()
 if not any(hmac.compare_digest(expected,x) for x in parts.get("v1",[])):return send("400 Bad Request",{"error":"invalid webhook signature"})
 event=json.loads(raw);eid=event.get("id")
 if not eid:return send("400 Bad Request",{"error":"invalid event"})
 obj=event.get("data",{}).get("object",{});typ=event.get("type","")
 with db() as c:
  c.execute("BEGIN IMMEDIATE")
  if c.execute("SELECT 1 FROM webhook_events WHERE id=?",(eid,)).fetchone():c.commit();return send("200 OK",{"received":True})
  if typ=="checkout.session.completed":
   u=obj.get("client_reference_id") or obj.get("metadata",{}).get("shop_user");plan=obj.get("metadata",{}).get("plan","starter")
   if u and plan in PLANS and stripe_shop_matches(c,u,obj.get("subscription")):
    c.execute(f"UPDATE shops SET stripe_customer=?,stripe_subscription=?,plan=?,status='active' WHERE user=? AND {access_guards.SHOP_NOT_DELETING}",(obj.get("customer") or "",obj.get("subscription") or "",plan,u))
    audit(c,"stripe.checkout.completed",u,f"plan={plan}")
  elif typ in ("customer.subscription.created","customer.subscription.updated","customer.subscription.deleted"):
   u=obj.get("metadata",{}).get("shop_user");sub=obj.get("id","");status=obj.get("status","canceled");price=(((obj.get("items") or {}).get("data") or [{}])[0].get("price") or {}).get("id","")
   plan=plan_for_price(price);until=int(obj.get("current_period_end") or now())
   if plan=="free":status="past_due"
   if u and stripe_shop_matches(c,u,sub):
    c.execute(f"UPDATE shops SET stripe_customer=?,stripe_subscription=?,plan=?,status=?,until=? WHERE user=? AND {access_guards.SHOP_NOT_DELETING}",(obj.get("customer") or "",sub,plan,status,until,u))
    audit(c,"stripe.subscription.updated",u,f"plan={plan}; status={status}")
   elif not u and sub:
    c.execute(f"UPDATE shops SET plan=?,status=?,until=? WHERE stripe_subscription=? AND {access_guards.SHOP_NOT_DELETING}",(plan,status,until,sub))
    owner=c.execute("SELECT user FROM shops WHERE stripe_subscription=?",(sub,)).fetchone()
    if owner:audit(c,"stripe.subscription.updated",owner["user"],f"plan={plan}; status={status}")
  elif typ=="invoice.payment_failed":
   sub=obj.get("subscription") or ((obj.get("parent") or {}).get("subscription_details") or {}).get("subscription")
   if sub:
    c.execute(f"UPDATE shops SET status='past_due' WHERE stripe_subscription=? AND {access_guards.SHOP_NOT_DELETING}",(sub,))
    owner=c.execute("SELECT user FROM shops WHERE stripe_subscription=?",(sub,)).fetchone()
    if owner:audit(c,"stripe.invoice.payment_failed",owner["user"],"status=past_due")
  elif typ=="invoice.paid":
   sub=obj.get("subscription") or ((obj.get("parent") or {}).get("subscription_details") or {}).get("subscription")
   if sub:
    c.execute(f"UPDATE shops SET status='active' WHERE stripe_subscription=? AND {access_guards.SHOP_NOT_DELETING}",(sub,))
    owner=c.execute("SELECT user FROM shops WHERE stripe_subscription=?",(sub,)).fetchone()
    if owner:audit(c,"stripe.invoice.paid",owner["user"],"status=active")
  c.execute("INSERT INTO webhook_events VALUES(?,?)",(eid,now()))
  c.execute("DELETE FROM webhook_events WHERE created<?",(now()-180*86400,));c.commit()
 return send("200 OK",{"received":True})

def public_link_conflict(existing,user,expiry,body):
 """An active bearer link must never be reassigned to a different order."""
 if existing is None:return False
 if existing["user"]!=user or expiry>existing["expires"]:return True
 try:
  previous=json.loads(existing["body"]);current=json.loads(body)
  return not isinstance(previous,dict) or not isinstance(current,dict) or previous.get("order")!=current.get("order") or not isinstance(previous.get("order"),str)
 except (ValueError,TypeError,KeyError):return True

def public_projection(rows):
 if not isinstance(rows,list) or len(rows)>2000:raise ValueError("invalid shared orders")
 out={}
 def string(v,n):
  if not isinstance(v,str) or len(v)>n or any(ord(ch)<32 for ch in v):raise ValueError("invalid shared field")
  return v
 def number(v,maximum):
  if type(v) is not int or not 0<=v<=maximum:raise ValueError("invalid shared number")
  return v
 for row in rows:
  base_fields={"token","expires","order","shop","state","until","ship","total","tracking","lines"}
  if not isinstance(row,dict) or not base_fields<=set(row) or not set(row)<=base_fields|{"fee","payment","preorder"}:raise ValueError("invalid shared order")
  priced="fee" in row
  token=row["token"]
  if not isinstance(token,str) or not HASH.fullmatch(token):raise ValueError("invalid shared token")
  expiry=number(row["expires"],now()+31*86400)
  if expiry<=now():continue
  if row["state"] not in ("hold","unpaid","paid","sent","expired","cancelled","refunded"):raise ValueError("invalid shared state")
  lines=row["lines"]
  if not isinstance(lines,list) or not 1<=len(lines)<=500:raise ValueError("invalid shared lines")
  safe=[]
  for l in lines:
   fields={"name","color","size","qty","price"}
   if priced:fields|={"originalPrice","discount","net"}
   if not isinstance(l,dict) or set(l)!=fields:raise ValueError("invalid shared line")
   qty=number(l["qty"],9999)
   if not qty:raise ValueError("invalid shared quantity")
   line={"name":string(l["name"],60),"color":string(l["color"],180),"size":string(l["size"],180),"qty":qty,"price":number(l["price"],99999999999 if priced else 99999999)}
   if priced:
    line.update(originalPrice=number(l["originalPrice"],99999999999),discount=number(l["discount"],99999999999),net=number(l["net"],99999999999))
    if not line["originalPrice"] or qty*line["price"]-line["discount"]!=line["net"]:raise ValueError("invalid shared price")
   safe.append(line)
  h=digest(token)
  if h in out:raise ValueError("duplicate shared token")
  body={"order":string(row["order"],80),"shop":string(row["shop"],80),"state":row["state"],"until":number(row["until"],4102444800),"ship":string(row["ship"],40),"total":number(row["total"],99999999999),"tracking":string(row["tracking"],80) if row["state"]=="sent" else "","lines":safe}
  if priced:
   body["fee"]=number(row["fee"],99999999999)
   if sum(line["net"] for line in safe)+body["fee"]!=body["total"]:raise ValueError("invalid shared total")
  if "payment" in row:
   p=row["payment"]
   if not isinstance(p,dict) or set(p)!={"received","refunded","net","due"}:raise ValueError("invalid payment summary")
   p={k:number(v,99999999999) for k,v in p.items()}
   if p["received"]>body["total"] or p["received"]-p["refunded"]!=p["net"] or p["due"]!=(body["total"]-p["received"] if body["state"]=="unpaid" else 0):raise ValueError("invalid payment summary")
   body["payment"]=p
  if "preorder" in row:
   p=row["preorder"]
   if not isinstance(p,dict) or set(p)!={"allocated","expected"} or len(safe)!=1:raise ValueError("invalid preorder summary")
   body["preorder"]={"allocated":number(p["allocated"],safe[0]["qty"]),"expected":number(p["expected"],253402300799)}
  out[h]=(expiry,json.dumps(body,ensure_ascii=False,separators=(",",":")))
 return out

def application(e,start):
 path=e.get("PATH_INFO","");method=e.get("REQUEST_METHOD","GET")
 def send(code,data,headers=()):return response(start,code,data,headers)
 if not path.startswith("/api/"):
  if method!="GET":return send("405 Method Not Allowed",{"error":"method"})
  name="index.html" if path in ("/app","/demo") or re.fullmatch(r"/shop/[a-z0-9_.-]{2,40}",path) or (path in ("","/") and "verify" in urllib.parse.parse_qs(e.get("QUERY_STRING",""))) else "landing.html" if path in ("","/") else "admin.html" if path=="/admin" else "track.html" if path=="/track" else path.lstrip("/")
  if path in ("/privacy","/terms"):name=path[1:]+".html"
  if name not in {"qrcode.js","totp.js","privacy.html","terms.html","landing.html","index.html","admin.html","track.html","app.webmanifest","sw.js","icon-192.png","icon-512.png"}:return send("404 Not Found",{"error":"not found"})
  try:b=(WEB/name).read_bytes()
  except FileNotFoundError:return send("404 Not Found",{"error":"not found"})
  return send_file(start,"200 OK",b,mimetypes.guess_type(name)[0] or "application/octet-stream",[("Cache-Control","no-store" if name in ("track.html","admin.html") or (INSECURE_HTTP and name.endswith(".html")) else "no-cache"),("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'")])
 if path=="/api/signup/options" and method=="GET":
  try:
   with db() as c:pol=commercial_policy.public(c)
  except Exception:pol={**commercial_policy.DEFAULT_POLICY,"version":""}
  return send("200 OK",{"managed_accounts":account_v2_enabled(),"shared_write_intents":not postgres_runtime.configured(),"open_signup":os.environ.get("TALLY_OPEN_SIGNUP","0")=="1","pilot_months":None,"pilot_days":pol["trial_days"] if account_v2_enabled() else 14,"email_ready":mail_ready(),"support_email":support_email(),"preview_mail":PREVIEW_MAIL,"custom_order_messages":custom_order_messages_enabled(),"sales_channels":sales_channels_enabled(),"order_discounts":order_discounts_enabled(),"order_payments":order_payments_enabled(),"customers":customers_enabled(),"preorders":preorders_enabled(),"partner_promos":partner_promos_enabled(),"policy":{k:pol[k] for k in ("trial_days","standard_price_minor","currency","pricing_approved","trial_activation","read_only_after_expiry","retention_days","backup_retention_days","month_definition","plans","plan_prices","billing_period_days","version")}})
 if path=="/api/health" and method=="GET":
  try:
   with db() as c:c.execute("SELECT 1 FROM shops LIMIT 1").fetchone()
  except (sqlite3.Error,psycopg.Error,RuntimeError):return send("503 Service Unavailable",{"status":"unavailable"})
  return send("200 OK",{"status":"ok","database":"postgresql" if postgres_runtime.configured() else "sqlite","image_storage":"s3" if os.environ.get("TALLY_S3_BUCKET") else "persistent-volume"})
 if path=="/api/webhooks/stripe" and method=="POST":
  if not stripe_enabled():return send("404 Not Found",{"error":"not found"})
  try:return stripe_webhook(e,start,send)
  except (sqlite3.Error,psycopg.Error,RuntimeError):return send("503 Service Unavailable",{"error":"資料庫暫時未能處理，請重試"})
  except (ValueError,TypeError):return send("400 Bad Request",{"error":"請求格式不符"})
 if method not in ("GET","POST","PUT"):return send("405 Method Not Allowed",{"error":"method"})
 # Plain-HTTP mode is explicit dev-only (production rejects TALLY_DEV_INSECURE_HTTP=1),
 # and may be reached through localhost, 127.0.0.1 or the configured LAN IP. Do not
 # let that local alias mismatch block dev writes; production keeps its exact allowlist.
 if method!="GET" and not INSECURE_HTTP and (not ORIGIN or e.get("HTTP_ORIGIN") not in ALLOWED_ORIGINS):return send("403 Forbidden",{"error":"來源驗證失敗"})
 try:
  p=payload(e) if method!="GET" else {}
  with db() as c:
   if path.startswith("/api/demo/"):
    if path=="/api/demo/session" and method=="GET":
     token=demo_token(e);now_s=now()
     try:
      with demo.connect(DATA) as dc:
       row=demo.get_session(dc,token,now_s)
       if row and row["expires"]>now_s:
        dc.execute("BEGIN IMMEDIATE");demo.touch(dc,row["session_hash"],now_s);dc.commit()
        session_data=demo.session_payload(dc,demo.get_session(dc,token,now_s),now_s)
        return send("200 OK",session_data,[demo.cookie(token,max(1,row["expires"]-now_s))])
       if not rate(c,"demo-new:"+client_ip(e),20):return send("429 Too Many Requests",{"error":"示範店開啟太頻繁，請稍後再試"})
       token=demo.new_token()
       session_data=demo.create_session(dc,token,now_s)
       return send("200 OK",session_data,[demo.cookie(token,demo.TTL_SECONDS)])
     except demo.DemoError as ex:return send(ex.status,{"error":"示範店暫時未能開啟，請稍後再試","code":ex.code})
    if path=="/api/demo/session" and method=="PUT":
     token=demo_token(e)
     if not token:return send("404 Not Found",{"error":"示範工作階段已過期，請重新載入","expired":True})
     if not rate(c,"demo-write:"+client_ip(e),240):return send("429 Too Many Requests",{"error":"示範操作太頻繁，請稍後再試"})
     try:
      with demo.connect(DATA) as dc:
       result=demo.update_session(dc,token,p.get("data"),p.get("revision"),p.get("operation_id"),now())
      return send("200 OK",{"ok":True,**result})
     except demo.DemoError as ex:
      if ex.status=="409 Conflict" and ex.code=="demo revision conflict":message="示範資料已由其他視窗更新，已載入最新版本"
      elif ex.code=="operation conflict":message="示範操作識別碼已用於其他修改"
      elif ex.status in ("400 Bad Request","413 Content Too Large"):message="示範資料格式不正確或超出限額"
      elif ex.status.startswith("429"):message="示範操作太頻繁，請稍後再試"
      else:message="示範工作階段已過期，請重新載入"
      return send(ex.status,{"error":message,"code":ex.code,"expired":ex.status=="404 Not Found",**ex.data})
    if path=="/api/demo/session/reset" and method=="POST":
     token=demo_token(e)
     if not token:return send("404 Not Found",{"error":"示範工作階段已過期，請重新載入","expired":True})
     if not rate(c,"demo-reset:"+client_ip(e),30):return send("429 Too Many Requests",{"error":"重設太頻繁，請稍後再試"})
     try:
      with demo.connect(DATA) as dc:
       result=demo.reset_session(dc,token,now())
      return send("200 OK",{"ok":True,**result})
     except demo.DemoError as ex:return send(ex.status,{"error":"示範工作階段已過期，請重新載入","expired":ex.status=="404 Not Found"})
    if path=="/api/demo/events" and method=="POST":
     token=demo_token(e)
     if not token:return send("404 Not Found",{"error":"示範工作階段已過期，請重新載入","expired":True})
     if not rate(c,"demo-event:"+client_ip(e),120):return send("429 Too Many Requests",{"error":"請稍後再試"})
     try:
      with demo.connect(DATA) as dc:
       result=demo.record_event(dc,token,p.get("step"),now())
      return send("200 OK",{"ok":True,**result})
     except demo.DemoError as ex:return send(ex.status,{"error":"示範事件不正確或工作階段已過期","expired":ex.status=="404 Not Found"})
    return send("404 Not Found",{"error":"not found"})
   if path=="/api/public/order" and method=="POST":
    token=p.get("token")
    if not rate(c,"public:"+client_ip(e),90):return send("429 Too Many Requests",{"error":"請稍後再試"})
    if not isinstance(token,str) or not HASH.fullmatch(token):return send("404 Not Found",{"error":"連結無效或已過期"})
    row=access_guards.active_public_order(c,digest(token),now())
    if not row:return send("404 Not Found",{"error":"連結無效或已過期"})
    body=json.loads(row["body"])
    if body["state"]=="hold" and body["until"]<=now():
     c.execute("BEGIN IMMEDIATE")
     row=access_guards.active_public_order(c,digest(token),now())
     if not row:c.rollback();return send("404 Not Found",{"error":"連結無效或已過期"})
     shop=c.execute("SELECT * FROM shops WHERE user=?",(row["user"],)).fetchone()
     if shop:expire_locked(c,shop,now()*1000)
     row=access_guards.active_public_order(c,digest(token),now())
     if not row:c.commit();return send("404 Not Found",{"error":"連結無效或已過期"})
     body=json.loads(row["body"]);c.commit()
     if body["state"]=="hold" and body["until"]<=now():body["state"]="expired"
    return send("200 OK",body)
   if path=="/api/auth/verify/confirm" and method=="POST":
    token=p.get("token")
    if not isinstance(token,str) or not 20<=len(token)<=200:return send("400 Bad Request",{"error":"驗證連結無效或已過期"})
    c.execute("BEGIN IMMEDIATE");row=c.execute("SELECT user,kind FROM email_tokens WHERE hash=? AND (kind='verify' OR kind LIKE 'email_change:%') AND expires>?",(digest(token),now())).fetchone()
    if not row:c.rollback();return send("400 Bad Request",{"error":"驗證連結無效或已過期"})
    current=c.execute("SELECT * FROM shops WHERE user=?",(row["user"],)).fetchone()
    if not access_guards.shop_accessible(current):c.rollback();return send("400 Bad Request",{"error":"驗證連結無效或已過期"})
    if row["kind"].startswith("email_change:"):
     new_email=row["kind"][len("email_change:"):]
     if not managed(json.loads(current["document"])) or not EMAIL.fullmatch(new_email) or any(x["user"]!=row["user"] for x in email_accounts(c,new_email)):
      c.rollback();return send("409 Conflict",{"error":"此電郵已被使用或資料已變更，請重新申請"})
     old_email=current["email"] if current["email_verified"] else ""
     repeated=email_lifecycle.complete_email_change(c,current,new_email,claim_verified_trial)
     audit(c,"email.changed",row["user"],"login email changed");c.commit()
     if old_email and old_email.lower()!=new_email.lower():
      try:send_email(old_email,"Tallymint 登入電郵已更改","你的 Tallymint 登入電郵已經更改。如非本人操作，請立即聯絡 Tallymint 支援，並檢查帳戶安全。")
      except Exception:logging.getLogger(__name__).warning("Previous email change notification failed")
     return send("200 OK",{"ok":True,"email_changed":True,"trial_used":repeated})
    repeated=claim_verified_trial(c,row["user"])
    c.execute("UPDATE shops SET email_verified=1 WHERE user=?",(row["user"],));email_lifecycle.revoke_verification_links(c,row["user"]);audit(c,"email.verified",row["user"],"email address verified");c.commit()
    return send("200 OK",{"ok":True,"trial_used":repeated})
   if path=="/api/auth/password/reset/request" and method=="POST":
    email=p.get("email")
    if not isinstance(email,str) or len(email)>254 or not EMAIL.fullmatch(email):return send("400 Bad Request",{"error":"請輸入有效電郵"})
    email=email.strip().lower()
    if not rate(c,"reset-ip:"+client_ip(e),10) or not rate(c,"reset-email:"+digest(email),3):return send("429 Too Many Requests",{"error":"請稍後再試"})
    if not mail_ready():return send("503 Service Unavailable",{"error":"電郵服務暫時未能使用"})
    c.execute("BEGIN IMMEDIATE")
    rows=email_accounts(c,email);r=rows[0] if len(rows)==1 else None;reset_token=None
    if r and r["email_verified"] and managed(json.loads(r["document"])):
     reset_token,previous=prepare_email_link(c,r["user"],"reset")
    c.commit()
    if reset_token:
     deliver_email_link(c,"reset",reset_token,previous,r["email"],"重設你的 Tallymint 密碼",ORIGIN+"/app#"+urllib.parse.urlencode({"reset":reset_token})+"\n連結 30 分鐘內有效，只可使用一次。如果不是你提出要求，請忽略。")
    return send("200 OK",{"ok":True})
   if path=="/api/auth/password/reset/confirm" and method=="POST":
    raw,new=p.get("token"),p.get("new_password")
    if not isinstance(raw,str) or not 20<=len(raw)<=200 or not isinstance(new,str) or not 10<=len(new)<=200:return send("400 Bad Request",{"error":"連結或密碼格式不符"})
    if not rate(c,"reset-confirm:"+client_ip(e),10):return send("429 Too Many Requests",{"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    t=c.execute("SELECT user FROM email_tokens WHERE hash=? AND kind='reset' AND expires>?",(digest(raw),now())).fetchone()
    r=c.execute("SELECT * FROM shops WHERE user=?",(t["user"],)).fetchone() if t else None
    if not access_guards.shop_accessible(r) or not r["email_verified"] or not managed(json.loads(r["document"])):c.rollback();return send("400 Bad Request",{"error":"重設連結無效或已過期"})
    salt=secrets.token_bytes(16)
    c.execute("UPDATE shops SET salt=?,pw=? WHERE user=?",(salt.hex(),derive(new,salt),r["user"]))
    email_lifecycle.revoke_password_links(c,r["user"])
    c.execute("DELETE FROM sessions WHERE user=?",(r["user"],));audit(c,"password.reset",r["user"]);c.commit()
    return send("200 OK",{"ok":True},[cookie()])
   if path in ("/api/register","/api/login") and method=="POST":
    u,pw=p.get("user"),p.get("password")
    auto_slug=path=="/api/register" and "user" not in p and managed(p.get("file")) and "user" not in p["file"]
    if auto_slug:
     data=p["file"].get("data")
     if not isinstance(data,dict) or not isinstance(data.get("name"),str) or not 1<=len(data["name"])<=80:return send("400 Bad Request",{"error":"店舖名稱格式不符"})
     u=shop_slug_base(data["name"])
    if not isinstance(u,str) or len(u)>254 or not isinstance(pw,str) or not 10<=len(pw)<=200:return send("400 Bad Request",{"error":"帳號或密碼格式不符"})
    u=u.strip().lower()
    if path.endswith("login") and EMAIL.fullmatch(u):
     if not rate(c,"email-login:"+digest(u)) or not rate(c,"ip-email-login:"+client_ip(e)):return send("429 Too Many Requests",{"error":"請稍後再試"})
     rows=email_accounts(c,u);u=rows[0]["user"] if len(rows)==1 and managed(json.loads(rows[0]["document"])) else ""
     if not u:derive(pw,bytes(16));return send("401 Unauthorized",{"error":"帳號或密碼錯誤"})
    staff_login=path.endswith("login") and not postgres_runtime.configured() and "_" in u and re.fullmatch(r"[a-z0-9_.-]{5,65}",u)
    if not USER.fullmatch(u) and not staff_login:return send("400 Bad Request",{"error":"帳號或密碼格式不符"})
    if (not auto_slug and not rate(c,"user:"+u)) or not rate(c,"ip:"+client_ip(e)):return send("429 Too Many Requests",{"error":"請稍後再試"})
    if path.endswith("register"):
     f,token,email=p.get("file"),p.get("invite",""),p.get("email","")
     if auto_slug:f=dict(f,user=u)
     modern=managed(f)
     choices={key:p.get(key,False) for key in EMAIL_PREFERENCES}
     if any(type(value) is not bool for value in choices.values()):return send("400 Bad Request",{"error":"電郵偏好格式不符"})
     if any(choices.values()) and (not modern or postgres_runtime.configured()):return send("409 Conflict",{"error":"此帳戶模式暫不支援選收電郵"})
     if reserved_shop_user(u):return send("400 Bad Request",{"error":"請選擇其他店舖帳號"})
     if not modern and account_v2_enabled():return send("409 Conflict",{"error":"請使用新版註冊頁面"})
     if modern and not account_v2_enabled():return send("409 Conflict",{"error":"新帳戶模式尚未啟用"})
     require_verify=modern or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1"
     if not isinstance(token,str) or len(token)>200:return send("400 Bad Request",{"error":"邀請碼格式不符"})
     if not valid_file(f,u) or not isinstance(email,str) or len(email)>254 or (email and not EMAIL.fullmatch(email)) or (require_verify and not EMAIL.fullmatch(email)):return send("400 Bad Request",{"error":"店舖資料或電郵格式不符"})
     if auto_slug and not rate(c,"signup-email:"+digest(email.lower())):return send("429 Too Many Requests",{"error":"請稍後再試"})
     if modern and (len(f["data"]["items"])>500 or f["data"]["serial"]<len(f["data"]["orders"])):return send("400 Bad Request",{"error":"試用資料超出上限或訂單資料不符"})
     if file_size(f)>DOCUMENT_LIMITS["trial"]:return send("413 Content Too Large",{"error":"試用店舖加密資料容量超出上限"})
     if modern and (f["data"]["items"] or f["data"]["orders"] or f["data"]["money"] or f["data"]["methods"] or f["data"]["pre"] or f["data"]["moves"] or f["data"]["serial"] or f["data"].get("salesChannels") or f["data"].get("customers") or f["data"].get("preorderBatches")):return send("400 Bad Request",{"error":"請先建立新帳戶，再匯入商品或設定銷售渠道"})
     if require_verify and not mail_ready():return send("503 Service Unavailable",{"error":"電郵驗證已啟用，但 SMTP 郵件服務尚未設定"})
     c.execute("BEGIN IMMEDIATE");open_signup=os.environ.get("TALLY_OPEN_SIGNUP","0")=="1";inv=c.execute("SELECT * FROM invites WHERE hash=? AND expires>? AND until>?",(digest(token),now(),now())).fetchone() if token and not (modern and open_signup) else None
     if (not open_signup and not inv) or (not auto_slug and shop_user_taken(c,u)) or (email and any(modern or managed(json.loads(x["document"])) for x in email_accounts(c,email))):c.rollback();return send("409 Conflict",{"error":"邀請碼無效或帳號已存在"})
     if modern and shop_name_taken(c,f["data"]["name"]):
      c.rollback();return send("409 Conflict",{"error":"此店舖名稱已被使用，請選擇其他名稱","code":"shop_name_taken"})
     promo=p.get("partner_code","")
     if not isinstance(promo,str) or (promo.strip() and not (partner_promos_enabled() and modern and open_signup)):
      c.rollback();return send("400 Bad Request",{"error":"合作碼不適用"})
     if auto_slug:
      u=available_shop_slug(c,u);f["user"]=u
      if file_size(f)>DOCUMENT_LIMITS["trial"]:c.rollback();return send("413 Content Too Large",{"error":"試用店舖資料容量超出上限"})
     salt=secrets.token_bytes(16);pw_hash=derive(pw,salt)
     policy=commercial_policy.active(c) if not postgres_runtime.configured() else {**commercial_policy.DEFAULT_POLICY,"version":commercial_policy.DEFAULT_VERSION}
     started=now();until=inv["until"] if inv else trials.deadline(started,policy["trial_days"]) if modern else started+14*86400
     verified=0 if require_verify else 1
     if not postgres_runtime.configured() and c.execute("""SELECT 1 FROM billing_requests WHERE shop_id=?
         UNION ALL SELECT 1 FROM entitlement_grants WHERE shop_id=?
         UNION ALL SELECT 1 FROM redemption_events WHERE shop_id=?
         UNION ALL SELECT 1 FROM coupon_claims WHERE shop_id=? LIMIT 1""",(u,u,u,u)).fetchone():
      billing.detach_deleted_shop_history(c,u,started)
     c.execute("INSERT INTO shops(user,salt,pw,document,iv,until,revision,email,email_verified,plan,status) VALUES(?,?,?,?,?,?,1,?,?,'trial','trialing')",(u,salt.hex(),pw_hash,json.dumps(f,separators=(",",":")),file_iv(f),until,email.lower() if modern else email,verified))
     if not postgres_runtime.configured():
      commercial_policy.record_trial(c,u,started,until,policy["version"],"invite" if inv else "public_signup" if modern else "legacy_signup")
      if promo.strip():
       try:partner_promos.claim(c,u,promo,now())
       except ValueError:c.rollback();return send("400 Bad Request",{"error":"合作碼無效、已過期或名額已滿"})
      workspaces.provision(c,u)
      if modern:save_email_preferences(c,u,choices)
      if modern and open_signup:c.execute("INSERT INTO pending_trials VALUES(?)",(u,))
      commercial_policy.record_shop_limits(c,u,"trial",commercial_policy.plan_limits(policy,"trial",True),started)
     for document,version in LEGAL_VERSIONS.items():
      c.execute("INSERT INTO legal_consents(user,document,version,accepted) VALUES(?,?,?,?) ON CONFLICT(user,document) DO UPDATE SET version=excluded.version,accepted=excluded.accepted",(u,document,version,started))
     if require_verify:verify_token,previous=prepare_email_link(c,u,"verify")
     if inv:c.execute("DELETE FROM invites WHERE hash=?",(digest(token),))
     h=issue(c,u,e);c.commit();r=c.execute("SELECT * FROM shops WHERE user=?",(u,)).fetchone()
     result={"file":f,"revision":1,"entitlement":entitlement(r,c),"server_time":now()*1000}
     if require_verify:
      result["verification_mail_sent"]=deliver_email_link(c,"verify",verify_token,previous,email,"驗證你的 Tallymint 店舖電郵",f"你好！請開啟以下連結完成電郵驗證（24 小時內有效）：\n\n{verify_url(verify_token)}\n\n如果你沒有建立 Tallymint 帳戶，請忽略此郵件。")
     return send("201 Created",result,[h])
    r=c.execute("SELECT * FROM shops WHERE user=?",(u,)).fetchone()
    if not r and staff_login:return staff.login(sys.modules[__name__],c,e,u,pw,send)
    candidate=derive(pw,bytes.fromhex(r["salt"]) if r else bytes(16))
    if not r or r["status"]=="deletion_scheduled" or not hmac.compare_digest(candidate,r["pw"]):return send("401 Unauthorized",{"error":"帳號或密碼錯誤"})
    # Recheck the verifier before issuing a session; password rotation may have raced.
    c.execute("BEGIN IMMEDIATE")
    current=c.execute("SELECT * FROM shops WHERE user=?",(u,)).fetchone()
    if not current or current["pw"]!=r["pw"] or current["salt"]!=r["salt"]:c.rollback();return send("401 Unauthorized",{"error":"帳號或密碼錯誤"})
    if not postgres_runtime.configured() and not workspaces.second_factor(sys.modules[__name__],c,u,p.get("code")):
     c.rollback();return send("401 Unauthorized",{"error":"請輸入有效的驗證碼或備用碼","mfa_required":True})
    prior,prior_token=auth(c,e)
    revoke_token(c,prior_token)
    current,_=expire_locked(c,current,now()*1000)
    h=issue(c,u,e);c.commit()
    return send("200 OK",{"file":json.loads(current["document"]),"revision":current["revision"],"entitlement":entitlement(current,c),"server_time":now()*1000},[h])
   if path=="/api/logout" and method=="POST":
    _,token=auth(c,e)
    revoke_token(c,token)
    return send("200 OK",{"ok":True},[cookie()])
   if path.startswith("/api/admin/") and not postgres_runtime.configured():
    result=admin_identity.route(sys.modules[__name__],c,e,path,method,p,send)
    if result is not None:return result
   if path=="/api/admin/login" and method=="POST":
    if not rate(c,"admin-login:"+client_ip(e),5):return send("429 Too Many Requests",{"error":"登入太頻繁，請稍後再試"})
    provided=p.get("password")
    c.execute("BEGIN IMMEDIATE")
    if (not postgres_runtime.configured() and admin_identity.enabled(c)) or not admin_password_ok(c,provided):c.rollback();return send("403 Forbidden",{"error":"管理員密碼不正確"})
    old=admin_session_token(e)
    if old and len(old)<=200:c.execute("DELETE FROM admin_sessions WHERE hash=?",(admin_digest(old),))
    token=secrets.token_urlsafe(32);c.execute("DELETE FROM admin_sessions WHERE expires<=?",(now(),));c.execute("INSERT INTO admin_sessions VALUES(?,?)",(admin_digest(token),now()+3600));audit(c,"admin.login","platform");c.commit()
    return send("200 OK",{"ok":True},[admin_cookie(token,3600)])
   if path=="/api/admin/logout" and method=="POST":
    token=admin_session_token(e)
    if token and len(token)<=200:c.execute("DELETE FROM admin_sessions WHERE hash=?",(admin_digest(token),))
    return send("200 OK",{"ok":True},[admin_cookie()])
   if path.startswith("/api/admin/"):
    setup_access=admin_mfa_required() and (method,path) in (("GET","/api/admin/security"),("POST","/api/admin/password")) and admin_cookie_ok(e,c)
    if not setup_access and not admin_ok(e,c):return send("403 Forbidden",{"error":"管理員驗證失敗"})
    if not rate(c,"admin:"+client_ip(e),120):return send("429 Too Many Requests",{"error":"管理操作太頻繁，請稍後再試"})
    if path=="/api/admin/security" and method=="GET":
     row=admin_credential(c)
     return send("200 OK",{"named_supported":not postgres_runtime.configured(),"password_configured":bool(row),"changed":row["changed"] if row else None,"session_minutes":60,"setup_required":admin_mfa_required()})
    if path=="/api/admin/password" and method=="POST":
     if not rate(c,"admin-password:"+client_ip(e),5):return send("429 Too Many Requests",{"error":"更改密碼太頻繁，請稍後再試"})
     old,new=p.get("current_password"),p.get("new_password")
     if not admin_password_valid(new) or new==old or hmac.compare_digest(new.encode(),os.environ.get("TALLY_ADMIN_TOKEN","").encode()):return send("400 Bad Request",{"error":"請設定不同於目前及初始密碼的新密碼（12–200 字元，不含控制字元）"})
     c.execute("BEGIN IMMEDIATE")
     if (not postgres_runtime.configured() and admin_identity.enabled(c)) or not admin_cookie_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"請重新登入管理後台"})
     if not admin_password_ok(c,old):c.rollback();return send("400 Bad Request",{"error":"目前密碼不正確"})
     write_admin_password(c,new);c.commit()
     return send("200 OK",{"ok":True},[admin_cookie()])
    if path in ("/api/admin/partners","/api/admin/partners/status","/api/admin/partners/paid"):
     if not partner_promos_enabled():return send("404 Not Found",{"error":"not found"})
     if path=="/api/admin/partners" and method=="GET":
      rows=c.execute("SELECT * FROM partner_campaigns ORDER BY starts DESC,code LIMIT 501").fetchall()
      uses=c.execute("SELECT user,code,created,verified,trial,paid FROM partner_attribution ORDER BY created DESC,user LIMIT 501").fetchall()
      return send("200 OK",{"campaigns":[dict(x) for x in rows[:500]],"uses":[dict(x) for x in uses[:500]],"truncated":len(rows)>500 or len(uses)>500})
     if method=="POST":
      c.execute("BEGIN IMMEDIATE")
      if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
      try:
       if path=="/api/admin/partners":target=partner_promos.create(c,p);action="partner.create"
       elif path.endswith("/status"):target=partner_promos.set_enabled(c,p.get("code"),p.get("enabled"));action="partner.status"
       else:
        target=p.get("user")
        if not isinstance(target,str) or not USER.fullmatch(target):raise ValueError("invalid user")
        partner_promos.confirm_paid(c,target,now());action="partner.paid"
      except ValueError:c.rollback();return send("400 Bad Request",{"error":"合作碼設定無效、已存在或轉化不符合條件"})
      audit(c,action,target,"by "+e.get("tally.admin","admin"));c.commit()
      return send("200 OK",{"ok":True})
    if path=="/api/admin/policy" and method=="GET":
     return send("200 OK",{"policy":commercial_policy.public(c)})
    if path=="/api/admin/policy" and method=="POST":
     policy=p.get("policy") if isinstance(p,dict) else None
     version=p.get("version") if isinstance(p,dict) else None
     if not isinstance(policy,dict) or not isinstance(version,str):return send("400 Bad Request",{"error":"政策設定不正確"})
     candidate={**commercial_policy.DEFAULT_POLICY,**policy}
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:commercial_policy.activate(c,version,candidate,e.get("tally.admin","admin"),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"政策設定或版本不正確"})
     audit(c,"policy.activate",version,"trial_days="+str(candidate.get("trial_days")));c.commit()
     return send("200 OK",{"ok":True,"policy":commercial_policy.public(c)})
    if path=="/api/admin/coupons" and method=="GET":
     return send("200 OK",{**commercial_codes.list_coupons(c,now()),"claims":commercial_codes.list_claims(c)})
    if path=="/api/admin/coupons/preview" and method=="POST":
     try:preview=commercial_codes.preview_coupon(c,p,commercial_policy.active(c),now())
     except ValueError:return send("400 Bad Request",{"error":"優惠碼設定不正確、重複或超出限制"})
     return send("200 OK",{"ok":True,"preview":preview})
    if path=="/api/admin/coupons" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:code=commercial_codes.create_coupon(c,p,e.get("tally.admin","admin"),commercial_policy.active(c),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"優惠碼設定不正確、重複或超出限制"})
     audit(c,"coupon.create",code,"kind="+str(p.get("kind")));c.commit()
     return send("201 Created",{"ok":True,"code":code})
    if path=="/api/admin/coupons/versions" and method=="POST":
     try:versions=commercial_codes.list_coupon_versions(c,p.get("code") if isinstance(p,dict) else None)
     except ValueError:return send("400 Bad Request",{"error":"找不到優惠碼"})
     return send("200 OK",{"versions":versions})
    if path=="/api/admin/coupons/revise" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:code=commercial_codes.revise_coupon(c,p.get("code"),p,e.get("tally.admin","admin"),commercial_policy.active(c),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"優惠碼修訂不正確、已封存或低於現有使用量"})
     audit(c,"coupon.revise",code,"reason="+str(p.get("reason"))[:160]);c.commit()
     return send("200 OK",{"ok":True,"code":code})
    if path=="/api/admin/coupons/status" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:code=commercial_codes.set_coupon_status(c,p.get("code"),p.get("status"),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"優惠碼狀態不正確"})
     audit(c,"coupon.status",code,str(p.get("status")));c.commit()
     return send("200 OK",{"ok":True})
    if path=="/api/admin/redemptions" and method=="GET":
     return send("200 OK",{**commercial_codes.list_redemptions(c),"grants":commercial_codes.list_grants(c)})
    if path=="/api/admin/redemptions" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:created=commercial_codes.create_redemption(c,p,e.get("tally.admin","admin"),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"服務兌換碼設定不正確"})
     audit(c,"redemption.create",str(created["id"]),"hint="+created["hint"]);c.commit()
     return send("201 Created",{"ok":True,**created})
    if path=="/api/admin/redemptions/status" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:code_id=commercial_codes.set_redemption_status(c,p.get("id"),p.get("status"),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"兌換碼狀態不正確"})
     audit(c,"redemption.status",str(code_id),str(p.get("status")));c.commit()
     return send("200 OK",{"ok":True})
    if path=="/api/admin/service-usage" and method=="POST":
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:usage=commercial_codes.record_service_usage(c,p.get("grant_id"),p.get("units"),p.get("action"),p.get("case_id",""),e.get("tally.admin","admin"),now())
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"服務使用紀錄不正確或超出額度"})
     audit(c,"service.usage",str(p.get("grant_id")),str(p.get("units")));c.commit()
     return send("200 OK",usage)
    if path.startswith("/api/admin/billing/") and postgres_runtime.configured():return send("409 Conflict",{"error":"此功能暫不支援目前的資料庫模式"})
    if path=="/api/admin/billing/requests" and method=="GET":
     return send("200 OK",billing.list_for_admin(c))
    if path=="/api/admin/billing/requests/review" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:req=billing.start_review(c,rid,e.get("tally.admin","admin"),now())
     except billing.BillingError:c.rollback();return send("409 Conflict",{"error":"付款要求狀態不正確"})
     audit(c,"billing.review",str(rid),e.get("tally.admin","admin"));c.commit()
     return send("200 OK",{"ok":True,"request":billing.request_for_shop(c,rid,req["shop_id"])})
    if path=="/api/admin/billing/requests/approve" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:result=billing.approve_request(c,rid,e.get("tally.admin","admin"),p.get("verified_reference"),p.get("verified_amount_minor"),now(),commercial_policy.active(c))
     except billing.BillingError as ex:
      if ex.persist:c.commit()
      else:c.rollback()
      message={"quote expired":"付款要求已過期，已轉人工處理","cross-plan conflict":"店舖已有另一付費方案，已轉人工處理","amount mismatch":"實收金額與應付不符，已轉人工處理","duplicate reference":"參考編號已用於其他付款，未有延長授權"}.get(str(ex),"付款要求已處理或狀態不正確")
      return send("409 Conflict",{"error":message,"code":str(ex)})
     audit(c,"billing.approve",str(rid),"receipt="+result["receipt"]["receipt_no"]+"; amount="+str(result["receipt"]["amount_minor"])+" by "+e.get("tally.admin","admin"));c.commit()
     updated=c.execute("SELECT * FROM shops WHERE user=?",(result["request"]["shop_id"],)).fetchone()
     return send("200 OK",{"ok":True,"result":result,"entitlement":entitlement(updated,c)})
    if path=="/api/admin/billing/requests/adjust" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:item=billing.record_adjustment(c,rid,p.get("kind"),p.get("amount_minor"),p.get("reason"),e.get("tally.admin","admin"),now())
     except billing.BillingError:c.rollback();return send("409 Conflict",{"error":"付款要求狀態、金額或原因不正確"})
     audit(c,"billing."+str(p.get("kind")),str(rid),"amount="+str(p.get("amount_minor"))+" by "+e.get("tally.admin","admin"));c.commit()
     return send("201 Created",{"ok":True,"adjustment":item})
    if path=="/api/admin/billing/requests/reject" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     try:req=billing.reject_request(c,rid,e.get("tally.admin","admin"),p.get("reason"),now())
     except billing.BillingError:c.rollback();return send("409 Conflict",{"error":"拒絕原因或付款要求狀態不正確"})
     audit(c,"billing.reject",str(rid),str(p.get("reason"))[:120]);c.commit()
     return send("200 OK",{"ok":True,"request":billing.request_for_shop(c,rid,req["shop_id"])})
    if re.fullmatch(r"/api/admin/billing/proofs/[0-9a-f-]{36}",path) and method=="GET":
     rid=path.rsplit("/",1)[-1]
     meta=billing.proof_meta(c,rid)
     if not meta:return send("404 Not Found",{"error":"找不到付款證明"})
     try:b=load_billing_proof(meta["shop_id"],rid)
     except ValueError:return send("404 Not Found",{"error":"找不到付款證明"})
     if b is None or hashlib.sha256(b).hexdigest()!=meta["sha256"]:return send("404 Not Found",{"error":"付款證明缺失或損壞"})
     return send_file(start,"200 OK",b,meta["mime"],[("Cache-Control","private, no-store"),("Content-Disposition","inline")])
    if path=="/api/admin/shops" and method=="GET":
     started=time.monotonic()
     rows=c.execute("SELECT user,email,email_verified,plan,status,until,revision FROM shops ORDER BY user LIMIT 1001").fetchall()
     status={"query_ms":round((time.monotonic()-started)*1000,1),"database":"postgresql" if postgres_runtime.configured() else "sqlite",
             "disk":operations.disk_status(DATA),"backup":{"state":"unknown"} if postgres_runtime.configured() else operations.backup_status(DATA)}
     return send("200 OK",{"shops":[dict(x) for x in rows[:1000]],"truncated":len(rows)>1000,"operations":status})
    if path=="/api/admin/audit" and method=="GET":
     rows=c.execute("SELECT id,created,action,target,detail FROM admin_audit ORDER BY id DESC LIMIT 200").fetchall()
     return send("200 OK",{"events":[dict(x) for x in rows]})
    if path=="/api/admin/invites" and method=="POST":
     days=p.get("days",90);valid=p.get("valid",7)
     if type(days) is not int or type(valid) is not int or not 1<=days<=3660 or not 1<=valid<=30:return send("400 Bad Request",{"error":"邀請期限不正確"})
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     code=issue_invite(c,days,valid);audit(c,"invite.create","-",f"trial_days={days}; valid_days={valid}"+(" by "+e["tally.admin"] if "tally.admin" in e else ""));c.commit()
     return send("201 Created",{"invite":code,"valid_days":valid,"trial_days":days})
    if path=="/api/admin/licenses" and method=="GET":
     rows=c.execute("SELECT hash,user,plan,days,expires,created,redeemed FROM license_codes ORDER BY created DESC,hash LIMIT 201").fetchall()
     items=[{"id":x["hash"][:12],"bound_user":x["user"],"plan":x["plan"],"days":x["days"],"expires":x["expires"],"created":x["created"],"redeemed":x["redeemed"],"status":"已兌換" if x["redeemed"] else "有效" if x["expires"]>now() else "已過期"} for x in rows[:200]]
     return send("200 OK",{"licenses":items,"truncated":len(rows)>200})
    if path=="/api/admin/licenses" and method=="POST":
     u,plan,days,valid=p.get("user",""),p.get("plan"),p.get("days"),p.get("valid",7)
     if u is None:u=""
     if not isinstance(u,str) or len(u)>40 or (u and not USER.fullmatch(u)) or plan not in PLANS or type(days) is not int or not 1<=days<=3660 or type(valid) is not int or not 1<=valid<=30:return send("400 Bad Request",{"error":"授權設定不正確"})
     code="TM-"+secrets.token_urlsafe(24);created=now()
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     if u and not c.execute("SELECT 1 FROM shops WHERE user=?",(u,)).fetchone():c.rollback();return send("404 Not Found",{"error":"找不到店舖"})
     c.execute("INSERT INTO license_codes VALUES(?,?,?,?,?,?,NULL)",(digest(code),u,plan,days,created+valid*86400,created))
     audit(c,"license.create",u or "通用",f"plan={plan}; days={days}; valid_days={valid}; scope={'shop:'+u if u else 'any-shop'}"+(" by "+e["tally.admin"] if "tally.admin" in e else ""));c.commit()
     return send("201 Created",{"code":code,"user":u,"plan":plan,"days":days,"expires":created+valid*86400})
    if re.fullmatch(r"/api/admin/shops/[a-z0-9_.-]{2,40}/grant",path) and method=="POST":
     u=path.split("/")[4];days=p.get("days",30);plan=p.get("plan","pro");op=p.get("operation_id")
     if not USER.fullmatch(u) or type(days) is not int or not 1<=days<=3660 or plan not in (*PLANS,"trial"):return send("400 Bad Request",{"error":"設定不正確"})
     if op is not None and (not isinstance(op,str) or not billing.ID.fullmatch(op)):
      return send("400 Bad Request",{"error":"操作識別碼不正確"})
     c.execute("BEGIN IMMEDIATE")
     if not admin_ok(e,c):c.rollback();return send("403 Forbidden",{"error":"管理員驗證失敗"})
     granted=c.execute("SELECT * FROM shops WHERE user=?",(u,)).fetchone()
     if not access_guards.shop_accessible(granted):c.rollback();return send("404 Not Found",{"error":"找不到店舖"})
     if op and not postgres_runtime.configured():
      existing=c.execute("SELECT shop_id,plan,units FROM entitlement_grants WHERE source_type='admin' AND source_id=?",(op,)).fetchone()
      if existing:
       c.rollback()
       if (existing["shop_id"],existing["plan"],existing["units"])!=(u,plan,days):return send("409 Conflict",{"error":"此授權識別碼已用於其他設定"})
       return send("200 OK",{"ok":True,"duplicate":True})
     grant_manual_access(c,granted,plan,days,"admin",op or secrets.token_hex(16),e.get("tally.admin","admin"))
     try:modern=managed(json.loads(granted["document"]))
     except Exception:modern=True
     commercial_policy.record_shop_limits(c,u,plan,commercial_policy.plan_limits(commercial_policy.DEFAULT_POLICY if postgres_runtime.configured() else commercial_policy.active(c),plan,modern),now())
     audit(c,"shop.grant",u,f"plan={plan}; days={days}"+(" by "+e["tally.admin"] if "tally.admin" in e else ""));c.commit()
     return send("200 OK",{"ok":True})
    return send("404 Not Found",{"error":"not found"})
   if path.startswith("/api/images/") and method=="GET":
    r,_=auth(c,e)
    if not r and "tally.actor" in e:return send("404 Not Found",{"error":"not found"})
    if not r:return send("401 Unauthorized",{"error":"請先登入"})
    if (managed(json.loads(r["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1") and not r["email_verified"]:return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    if e.get("tally.role")=="viewer":
     if path=="/api/images/usage" or not any(item.get("img")==path for item in shop_document(r,"viewer")["data"]["items"]):return send("404 Not Found",{"error":"not found"})
    if path=="/api/images/usage":
     if not rate(c,"image-usage:"+r["user"],30):return send("429 Too Many Requests",{"error":"請稍後再試"})
     try:used,count,_=image_usage(r["user"])
     except Exception:return send("503 Service Unavailable",{"error":"暫時未能讀取圖片用量"})
     limit,maximum=image_limits(r)
     return send("200 OK",{"used_bytes":used,"limit_bytes":limit,"objects":count,"limit_objects":maximum})
    parts=path.split("/")
    if len(parts)!=5 or parts[3]!=r["user"] or not re.fullmatch(r"[a-f0-9]{64}",parts[4]):return send("404 Not Found",{"error":"not found"})
    try:b,m=load_image(r["user"],parts[4])
    except Exception:return send("503 Service Unavailable",{"error":"圖片儲存服務暫時不可用"})
    if b is None:return send("404 Not Found",{"error":"找不到圖片"})
    return send_file(start,"200 OK",b,m,[("Cache-Control","private, no-store"),("ETag",'"'+parts[4]+'"')])
   r,token=auth(c,e)
   if not r:return send("401 Unauthorized",{"error":"請重新登入"})
   require_verify=managed(json.loads(r["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1"
   allowed_unverified={"/api/auth/session","/api/auth/verify/request","/api/auth/email/change/request","/api/entitlement","/api/logout","/api/account/delete","/api/auth/password/change","/api/auth/sessions","/api/auth/sessions/revoke"}
   if require_verify and not r["email_verified"] and path not in allowed_unverified:return send("403 Forbidden",{"error":"請先驗證帳戶電郵，完成後才可使用店舖功能"})
   if path=="/api/shop/order-quote":
    # Preview only: never changes shop documents, stock, orders or cash.
    if not order_pricing_preview_enabled():return send("404 Not Found",{"error":"not found"})
    if method!="POST":return send("405 Method Not Allowed",{"error":"method"})
    if e.get("tally.role","owner") not in ("owner","editor"):return send("403 Forbidden",{"error":"此帳戶沒有開單權限"})
    document=json.loads(r["document"])
    if not managed(document):return send("409 Conflict",{"error":"此店舖資料格式未支援折扣預覽"})
    if not entitlement(r,c)["active"]:return send("402 Payment Required",{"error":"試用或訂閱已到期，請更新方案"})
    if not rate(c,"order-quote:"+r["user"],60):return send("429 Too Many Requests",{"error":"請稍後再試"})
    if type(p.get("revision")) is not int or p["revision"]<1:return send("400 Bad Request",{"error":"資料版本不正確"})
    if p["revision"]!=r["revision"]:return send("409 Conflict",{"error":"貨品資料已更新，請重新載入核對"})
    try:result=order_pricing.quote_cart(document["data"],{k:v for k,v in p.items() if k!="revision"})
    except ValueError:return send("400 Bad Request",{"error":"請核對貨品、數量及折扣金額"})
    return send("200 OK",{"revision":r["revision"],"quote":result})
   if path=="/api/onboarding":
    return onboarding.route(sys.modules[__name__],c,e,p,r,send)
   if path=="/api/email/preferences":
    if postgres_runtime.configured() or not managed(json.loads(r["document"])):return send("409 Conflict",{"error":"此帳戶模式暫不支援選收電郵"})
    if e.get("tally.role")!="owner":return send("403 Forbidden",{"error":"只有店主可管理電郵偏好"})
    if method=="GET":
     row=c.execute("SELECT marketing_email,update_email FROM email_preferences WHERE user=?",(r["user"],)).fetchone()
     return send("200 OK",{key:bool(row and row[key]) for key in EMAIL_PREFERENCES})
    if method!="PUT":return send("405 Method Not Allowed",{"error":"method"})
    if set(p)!=set(EMAIL_PREFERENCES) or any(type(value) is not bool for value in p.values()):return send("400 Bad Request",{"error":"電郵偏好格式不符"})
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["user"]!=r["user"] or e.get("tally.role")!="owner" or not current["email_verified"]:
     c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    save_email_preferences(c,r["user"],p);c.commit()
    return send("200 OK",p)
   if path in ("/api/staff","/api/staff/password") and not postgres_runtime.configured():
    return staff.route(sys.modules[__name__],c,e,p,r,send)
   if path in ("/api/workspaces","/api/auth/mfa") and not postgres_runtime.configured():
    return workspaces.route(sys.modules[__name__],c,e,p,r,send)
   if path=="/api/auth/session" and method=="GET":
    f=json.loads(r["document"])
    owner_email={"account_email":r["email"]} if e.get("tally.role","owner")=="owner" and not e.get("tally.staff") else {}
    return send("200 OK",{**staff_info(e,r),**owner_email,"user":r["user"],"managed":managed(f),"email_verified":bool(r["email_verified"]),"entitlement":entitlement(r,c),"revision":r["revision"]})
   if path=="/api/auth/sessions" and method=="GET":
    rows=c.execute("SELECT session_id,created,expires,device,hash FROM sessions WHERE user=? AND expires>? ORDER BY (hash=?) DESC,created DESC,session_id LIMIT 51",(r["user"],now(),digest(token))).fetchall()
    return send("200 OK",{"sessions":[{"id":x["session_id"],"created":x["created"],"expires":x["expires"],"device":x["device"] or "舊版登入","current":hmac.compare_digest(x["hash"],digest(token))} for x in rows[:50]],"truncated":len(rows)>50})
   if path=="/api/auth/sessions/revoke" and method=="POST":
    target=p.get("id");all_others=p.get("all_others") is True
    if (all_others and set(p)!={"all_others"}) or (not all_others and (set(p)!={"id"} or not isinstance(target,str) or not re.fullmatch(r"[0-9a-f]{32}",target))):return send("400 Bad Request",{"error":"裝置識別碼不正確"})
    if not rate(c,"sessions:"+r["user"],30):return send("429 Too Many Requests",{"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    own=digest(token)
    if all_others:
     removed=c.execute("DELETE FROM sessions WHERE user=? AND hash<>?",(r["user"],own)).rowcount
    else:
     removed=c.execute("DELETE FROM sessions WHERE user=? AND session_id=? AND hash<>? AND expires>?",(r["user"],target,own,now())).rowcount
     if not removed:c.rollback();return send("404 Not Found",{"error":"找不到其他有效登入"})
    c.commit()
    return send("200 OK",{"ok":True,"revoked":removed})
   if path=="/api/auth/verify/request" and method=="POST":
    force=p.get("force") is True and account_v2_enabled() and not managed(json.loads(r["document"]))
    if r["email_verified"] and not force:return send("200 OK",{"ok":True,"verified":True})
    if not r["email"] or not mail_ready():return send("503 Service Unavailable",{"error":"未設定有效聯絡電郵或郵件服務"})
    if not rate(c,"verify:"+r["user"],3):
     attempt=c.execute("SELECT window FROM attempts WHERE key=?",("verify:"+r["user"],)).fetchone()
     wait=max(1,min(900,attempt[0]+900-now())) if attempt else 900
     return send("429 Too Many Requests",{"error":"驗證郵件發送太頻繁，請稍後再試","retry_after":wait},[("Retry-After",str(wait))])
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    force=p.get("force") is True and account_v2_enabled() and not managed(json.loads(current["document"]))
    if current["email_verified"] and not force:c.rollback();return send("200 OK",{"ok":True,"verified":True})
    if not current["email"] or not mail_ready():c.rollback();return send("503 Service Unavailable",{"error":"未設定有效聯絡電郵或郵件服務"})
    verify_token,previous=prepare_email_link(c,current["user"],"verify");c.commit()
    if not deliver_email_link(c,"verify",verify_token,previous,current["email"],"驗證你的 Tallymint 店舖電郵",f"請開啟以下連結完成電郵驗證（24 小時內有效）：\n\n{verify_url(verify_token)}"):
     return send("503 Service Unavailable",{"error":"驗證郵件未能寄出，請稍後重試"})
    return send("200 OK",{"ok":True})
   if path=="/api/auth/email/change/request" and method=="POST":
    if e.get("tally.role","owner")!="owner" or e.get("tally.staff"):return send("403 Forbidden",{"error":"只有店主可更改登入電郵"})
    new_email=p.get("email");pw=p.get("password")
    if not isinstance(new_email,str) or len(new_email)>254:return send("400 Bad Request",{"error":"請輸入新登入電郵"})
    new_email=new_email.strip().lower()
    if not EMAIL.fullmatch(new_email):return send("400 Bad Request",{"error":"請輸入有效電郵"})
    if not isinstance(pw,str) or not 10<=len(pw)<=200:return send("400 Bad Request",{"error":"請輸入目前密碼"})
    if not managed(json.loads(r["document"])):return send("409 Conflict",{"error":"請先升級帳戶資料"})
    if new_email==r["email"].strip().lower():return send("400 Bad Request",{"error":"新電郵與目前登入電郵相同"})
    if not rate(c,"email-change:"+r["user"],3):return send("429 Too Many Requests",{"error":"更改電郵要求太頻繁，請稍後再試"})
    if not mail_ready():return send("503 Service Unavailable",{"error":"電郵服務暫時未能使用"})
    if not hmac.compare_digest(derive(pw,bytes.fromhex(r["salt"])),r["pw"]):return send("403 Forbidden",{"error":"目前密碼不正確"})
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["user"]!=r["user"] or current["pw"]!=r["pw"] or e.get("tally.role","owner")!="owner" or e.get("tally.staff") or not managed(json.loads(current["document"])):c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if new_email==current["email"].strip().lower():c.rollback();return send("400 Bad Request",{"error":"新電郵與目前登入電郵相同"})
    if any(x["user"]!=r["user"] for x in email_accounts(c,new_email)):c.rollback();return send("409 Conflict",{"error":"此電郵已被其他帳戶使用"})
    if not postgres_runtime.configured() and not workspaces.second_factor(sys.modules[__name__],c,r["user"],p.get("code","")):
     c.rollback();return send("403 Forbidden",{"error":"請輸入有效的雙重認證碼或復原碼"})
    email_lifecycle.revoke_verification_links(c,r["user"])
    change_token,previous=prepare_email_link(c,r["user"],"email_change:"+new_email);c.commit()
    if not deliver_email_link(c,"email_change",change_token,previous,new_email,"確認你的 Tallymint 新登入電郵",f"請開啟以下連結確認更改 Tallymint 登入電郵（24 小時內有效）：\n\n{verify_url(change_token)}\n\n確認前舊登入電郵仍然有效。如非本人操作，請忽略此郵件。"):
     return send("503 Service Unavailable",{"error":"確認電郵未能寄出，請稍後重試"})
    return send("200 OK",{"ok":True,"pending_email":new_email})
   if path=="/api/auth/migrate" and method=="POST":
    if not account_v2_enabled():return send("409 Conflict",{"error":"資料升級尚未啟用"})
    pw,rev=p.get("password"),p.get("revision")
    if not isinstance(pw,str) or not 10<=len(pw)<=200 or type(rev) is not int:return send("400 Bad Request",{"error":"請核對密碼及資料版本"})
    if not rate(c,"migrate:"+r["user"],3):return send("429 Too Many Requests",{"error":"請稍後再試"})
    if not hmac.compare_digest(derive(pw,bytes.fromhex(r["salt"])),r["pw"]):return send("403 Forbidden",{"error":"目前密碼不正確"})
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["pw"]!=r["pw"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if current["revision"]!=rev or not current["email_verified"] or not EMAIL.fullmatch(current["email"]) or len(email_accounts(c,current["email"]))!=1 or not c.execute("SELECT 1 FROM admin_audit WHERE action='email.verified' AND target=? AND created>?",(r["user"],now()-86400)).fetchone():c.rollback();return send("409 Conflict",{"error":"請先同步資料並確認唯一的已驗證電郵"})
    old=json.loads(current["document"])
    if managed(old):c.rollback();return send("409 Conflict",{"error":"店舖已升級"})
    try:f=legacy_to_managed(old,pw,r["user"])
    except (InvalidTag,ValueError,TypeError,KeyError):c.rollback();return send("409 Conflict",{"error":"舊版資料未能解密，原有資料未有改動"})
    if f["data"].get("preorderBatches") or f["data"].get("customers") or any("pricing" in order or "paymentVersion" in order or "customerId" in order for order in f["data"]["orders"]):
     c.rollback();return send("409 Conflict",{"error":"舊版資料含未驗證新版交易或客戶資料，原有資料未有改動"})
    if not sales_channels_enabled() and (f["data"].get("salesChannels") or any("salesChannel" in order for order in f["data"]["orders"])):
     c.rollback();return send("409 Conflict",{"error":"銷售渠道尚未開放，原有資料未有改動"})
    if not document_allowed(current,f,c):c.rollback();return send("413 Content Too Large",{"error":"資料超出方案上限，未有改動"})
    c.execute("UPDATE shops SET document=?,iv='',revision=revision+1 WHERE user=? AND revision=?",(json.dumps(f,separators=(",",":")),r["user"],rev))
    c.execute("DELETE FROM sessions WHERE user=? AND hash<>?",(r["user"],digest(token)));audit(c,"shop.migrate",r["user"]);c.commit()
    return send("200 OK",{"file":f,"revision":rev+1})
   if path=="/api/auth/password/change" and method=="POST":
    if managed(json.loads(r["document"])):
     old,new=p.get("current_password"),p.get("new_password")
     if not isinstance(old,str) or not 10<=len(old)<=200 or not isinstance(new,str) or not 10<=len(new)<=200:return send("400 Bad Request",{"error":"密碼格式不符"})
     if not rate(c,"password:"+r["user"],5):return send("429 Too Many Requests",{"error":"請稍後再試"})
     if not hmac.compare_digest(derive(old,bytes.fromhex(r["salt"])),r["pw"]):return send("403 Forbidden",{"error":"目前密碼不正確"})
     c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
     if not current or current["pw"]!=r["pw"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     salt=secrets.token_bytes(16);c.execute("UPDATE shops SET salt=?,pw=? WHERE user=?",(salt.hex(),derive(new,salt),r["user"]))
     c.execute("DELETE FROM sessions WHERE user=? AND hash<>?",(r["user"],digest(token)));email_lifecycle.revoke_password_links(c,r["user"]);c.commit()
     return send("200 OK",{"ok":True,"revision":current["revision"]})
    old,new=p.get("current_password"),p.get("new_password");f,rev=p.get("file"),p.get("revision")
    if not isinstance(old,str) or not 10<=len(old)<=200 or not isinstance(new,str) or not 10<=len(new)<=200 or not valid_file(f,r["user"]) or managed(f) or type(rev) is not int or rev<1:return send("400 Bad Request",{"error":"密碼或加密資料格式不符"})
    if not rate(c,"password:"+r["user"],5):return send("429 Too Many Requests",{"error":"更改密碼太頻繁，請稍後再試"})
    candidate=derive(old,bytes.fromhex(r["salt"]))
    if not hmac.compare_digest(candidate,r["pw"]):return send("403 Forbidden",{"error":"目前密碼不正確"})
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["pw"]!=r["pw"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if managed(json.loads(current["document"])):c.rollback();return send("409 Conflict",{"error":"請使用新版應用程式更改密碼"})
    if current["revision"]!=rev:c.rollback();return send("409 Conflict",{"error":"店舖資料已在其他裝置更新，請先同步後再更改密碼"})
    if not document_allowed(current,f,c):c.rollback();return send("413 Content Too Large",{"error":"加密資料容量超出方案上限；請保留原資料大小後再更改密碼"})
    salt=secrets.token_bytes(16);pw_hash=derive(new,salt)
    c.execute("UPDATE shops SET salt=?,pw=?,document=?,iv=?,revision=revision+1 WHERE user=? AND revision=?",(salt.hex(),pw_hash,json.dumps(f,separators=(",",":")),file_iv(f),r["user"],rev))
    c.execute("DELETE FROM sessions WHERE user=? AND hash<>?",(r["user"],digest(token)));c.commit()
    return send("200 OK",{"ok":True,"revision":rev+1})
   if path=="/api/account/delete" and method=="POST":
    pw=p.get("password")
    if not isinstance(pw,str) or not 10<=len(pw)<=200 or not rate(c,"delete:"+r["user"],3):return send("400 Bad Request",{"error":"請核對密碼或稍後再試"})
    if not hmac.compare_digest(derive(pw,bytes.fromhex(r["salt"])),r["pw"]):return send("403 Forbidden",{"error":"目前密碼不正確"})
    # Schedule deletion: access ends immediately, data is retained for the
    # policy retention period, then purge_due_accounts removes it.
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not current or current["user"]!=r["user"] or current["pw"]!=r["pw"] or current["salt"]!=r["salt"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if current["stripe_subscription"] and current["status"] in ("active","trialing","past_due","unpaid"):
     stripe_delete("subscriptions/"+urllib.parse.quote(current["stripe_subscription"],safe=""))
    policy=commercial_policy.DEFAULT_POLICY if postgres_runtime.configured() else commercial_policy.active(c);retention_days=policy.get("retention_days",90);backup_days=policy.get("backup_retention_days",30);requested=now()
    deletion_journal.record(DATA,current["user"],requested)
    c.execute("UPDATE shops SET status='deletion_scheduled' WHERE user=?",(current["user"],))
    c.execute("INSERT INTO account_deletions(user,requested,purge_after,backup_until) VALUES(?,?,?,?) ON CONFLICT(user) DO UPDATE SET requested=excluded.requested,purge_after=excluded.purge_after,backup_until=excluded.backup_until",(current["user"],requested,requested+retention_days*86400,requested+backup_days*86400))
    if not postgres_runtime.configured():billing.close_deleted_shop_requests(c,current["user"],requested)
    access_guards.revoke_deleted_shop_access(c,current["user"],staff_enabled=not postgres_runtime.configured())
    audit(c,"shop.delete",digest(r["user"])[:16],f"merchant-requested account deletion scheduled; data retention {retention_days} days; backups expire within {backup_days} days")
    c.commit()
    return send("200 OK",{"ok":True,"backup_retention_days":backup_days,"data_retention_days":retention_days,"purge_after":requested+retention_days*86400},[cookie()])
   if path=="/api/shop" and method=="GET":
    if due_document(r,now()*1000)[1]:
     c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
     if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     if require_verify and not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
     r,_=expire_locked(c,current,now()*1000);c.commit()
    return send("200 OK",{"file":shop_document(r,e.get("tally.role","owner")),"revision":r["revision"],"entitlement":entitlement(r,c),"role":e.get("tally.role","owner"),**staff_info(e,r),"server_time":now()*1000})
   if path=="/api/customers/export" and method=="POST":
    if set(p)!={"contact"} or type(p["contact"]) is not bool:return send("400 Bad Request",{"error":"請核對欄位"})
    c.execute("BEGIN IMMEDIATE")
    current,_=auth(c,e)
    if not current or current["user"]!=r["user"] or e.get("tally.role","owner")!="owner" or e.get("HTTP_X_TALLY_WORKSPACE",current["user"])!=current["user"] or e.get("tally.staff") or not current["email_verified"]:
     c.rollback();return send("403 Forbidden",{"error":"只有已驗證店主可匯出客戶資料"})
    doc=json.loads(current["document"])
    if not managed(doc):
     c.rollback();return send("403 Forbidden",{"error":"未開放客戶匯出"})
    extra=["Instagram","電話","電郵"] if p["contact"] else []
    rows=[["客戶編號","名稱","狀態",*extra]]
    for customer in doc["data"].get("customers",[]):
     fields=[customer["instagram"],customer["phone"],customer["email"]] if extra else []
     rows.append([customer["id"],customer["name"],"已封存" if customer["archived"] else "使用中",*fields])
    audit(c,"customers.export",current["user"],"contacts" if extra else "basic")
    c.commit()
    return send("200 OK",{"rows":rows})
   if path=="/api/shop/intents" and method in ("GET","POST"):
    if postgres_runtime.configured():return send("200 OK",{"enabled":False,"pending":None})
    if not access_guards.same_shop_writer(r,r,e.get("tally.role","owner")) or not r["email_verified"]:
     return send("403 Forbidden",{"error":"請先驗證帳戶及店舖操作權限"})
    if method=="GET":
     pending=shop_commit.pending_intent(c,r["user"])
     return send("200 OK",{"enabled":True,"pending":dict(pending) if pending else None})
    if not rate(c,"write-intent:"+r["user"],240):return send("429 Too Many Requests",{"error":"操作太頻繁，請稍後再試"})
    op=p.get("operation_id");action=p.get("action")
    if set(p)!={"operation_id","action"} or action not in ("begin","acknowledge") or not isinstance(op,str) or not billing.ID.fullmatch(op):
     return send("400 Bad Request",{"error":"操作識別碼不正確"})
    c.execute("BEGIN IMMEDIATE")
    current,_=auth(c,e)
    if not access_guards.same_shop_writer(current,r,e.get("tally.role","owner")) or not current["email_verified"]:
     c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶及店舖操作權限"})
    pending=shop_commit.pending_intent(c,current["user"])
    if action=="begin":
     if pending and pending["operation_id"]!=op:
      c.rollback();return send("409 Conflict",{"error":"店舖已有一筆提交需要核對","pending":dict(pending)})
     prior=c.execute("SELECT 1 FROM operations WHERE user=? AND op_id=?",(current["user"],op)).fetchone()
     if prior:
      c.rollback();return send("409 Conflict",{"error":"此提交識別碼已使用"})
     if not pending:c.execute("INSERT INTO shop_write_intents (user,operation_id,started) VALUES(?,?,?)",(current["user"],op,now()))
    elif pending and pending["operation_id"]==op:
     fenced=c.execute("SELECT 1 FROM operations WHERE user=? AND op_id=? AND request_hash='abandoned'",(current["user"],op)).fetchone()
     if pending["committed_revision"] is None and not fenced:
      c.rollback();return send("409 Conflict",{"error":"請先核對原提交"})
     c.execute("DELETE FROM shop_write_intents WHERE user=?",(current["user"],))
    c.commit();return send("200 OK",{"enabled":True})
   if path=="/api/shop/reconcile" and method=="POST":
    op=p.get("operation_id");abandon=p.get("abandon")
    if set(p)!={"operation_id","abandon"} or type(abandon) is not bool or not isinstance(op,str) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",op):return send("400 Bad Request",{"error":"操作識別碼不正確"})
    if not rate(c,"reconcile:"+r["user"],120):return send("429 Too Many Requests",{"error":"核對太頻繁，請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    current,_=auth(c,e)
    if not access_guards.same_shop_writer(current,r,e.get("tally.role","owner")):c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if (managed(json.loads(current["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1") and not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    receipt=c.execute("SELECT committed_revision,request_hash FROM operations WHERE user=? AND op_id=?",(r["user"],op)).fetchone()
    if receipt:
     state="committed" if receipt["committed_revision"] is not None else "abandoned" if receipt["request_hash"]=="abandoned" else "unverifiable"
     c.commit();return send("200 OK",{"state":state,"revision":receipt["committed_revision"]})
    pending=shop_commit.pending_intent(c,current["user"]) if not postgres_runtime.configured() else None
    if pending and pending["operation_id"]==op and pending["committed_revision"] is not None:
     c.commit();return send("200 OK",{"state":"committed","revision":pending["committed_revision"]})
    if abandon:
     # A tombstone takes the same writer lock as PUT. A delayed PUT with
     # this operation ID cannot commit after abandonment.
     c.execute("INSERT INTO operations(user,op_id,created,committed_revision,request_hash) VALUES(?,?,?,?,?)",(r["user"],op,now(),None,"abandoned"))
    c.commit();return send("200 OK",{"state":"abandoned" if abandon else "unknown","revision":None})
   if path=="/api/shop" and method=="PUT":
    f,rev,op=p.get("file"),p.get("revision"),p.get("operation_id")
    if not rate(c,"write:"+r["user"],120):return send("429 Too Many Requests",{"error":"同步操作太頻繁，請稍後再試"})
    if not valid_file(f,r["user"]) or type(rev) is not int or rev<1 or not isinstance(op,str) or not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",op):return send("400 Bad Request",{"error":"同步資料格式不符"})
    fingerprint=digest(json.dumps(p,sort_keys=True,separators=(",",":")))
    c.execute("BEGIN IMMEDIATE")
    current,_=auth(c,e)
    if not access_guards.same_shop_writer(current,r,e.get("tally.role","owner")):c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if (managed(json.loads(current["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1") and not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    receipt=c.execute("SELECT committed_revision,request_hash FROM operations WHERE user=? AND op_id=?",(r["user"],op)).fetchone()
    if receipt:
     if receipt["committed_revision"] is None or receipt["request_hash"]!=fingerprint:c.rollback();return send("409 Conflict",{"error":"同步操作識別碼已使用，請重新載入並核對資料"})
     c.commit();return send("200 OK",{"ok":True,"revision":receipt["committed_revision"],"duplicate":True,"server_time":now()*1000})
    pending=shop_commit.pending_intent(c,current["user"]) if not postgres_runtime.configured() else None
    if pending and (pending["operation_id"]!=op or pending["committed_revision"] is not None):
     c.rollback();return send("409 Conflict",{"error":"店舖已有一筆提交需要核對","pending":dict(pending)})
    if managed(f)!=managed(json.loads(current["document"])):c.rollback();return send("409 Conflict",{"error":"資料格式已變更，請重新登入及更新應用程式"})
    current,expired=expire_locked(c,current,now()*1000)
    if current["revision"]!=rev or expired:
     if expired:c.commit()
     else:c.rollback()
     return send("409 Conflict",{"error":"另一部裝置或留貨到期已更新資料","file":json.loads(current["document"]),"revision":current["revision"]})
    if current["until"]<=now() or current["status"] not in ("active","trialing"):c.rollback();return send("402 Payment Required",{"error":"試用或訂閱已到期，請更新方案"})
    if not document_allowed(current,f,c):c.rollback();return send("413 Content Too Large",{"error":"資料不符合用量、店舖識別碼或訂單流水號限制"})
    actor_stamp=None
    committed_order_id=None
    if managed(f):
     previous=json.loads(current["document"])["data"]
     data=f["data"]
     if pending:
      previous_order_ids={order["id"] for order in previous["orders"]}
      new_order_ids=[order["id"] for order in data["orders"] if order["id"] not in previous_order_ids]
      if len(new_order_ids)==1:committed_order_id=new_order_ids[0]
     # Existing duplicate names remain readable and writable; only a new name
     # claim is checked. Never rename or merge historical shops automatically.
     if shop_name_key(data["name"])!=shop_name_key(previous["name"]) and shop_name_taken(c,data["name"],r["user"]):
      c.rollback();return send("400 Bad Request",{"error":"此店舖名稱已被使用，請選擇其他名稱"})
     templates_changed=data.get("orderMessageTemplates",{})!=previous.get("orderMessageTemplates",{})
     if templates_changed and not custom_order_messages_enabled():
      c.rollback();return send("403 Forbidden",{"error":"目前未開放自訂訂單訊息範本"})
     if not sales_channels_enabled() and managed_validation.sales_channels_changed(previous,data):
      c.rollback();return send("403 Forbidden",{"error":"目前未開放銷售渠道"})
     existing_images={url for i in previous["items"] for url in [i.get("img",""),*i.get("extraImages",[])]}
     new_images={url for i in data["items"] for url in [i.get("img",""),*i.get("extraImages",[])]}-existing_images
     for url in new_images:
      if url.startswith("/api/images/"):
       h=url.rsplit("/",1)[1]
       try:
        raw,_=load_image(r["user"],h)
       except Exception:
        c.rollback();return send("503 Service Unavailable",{"error":"未能確認商品圖片"})
       if not raw or hashlib.sha256(raw).hexdigest()!=h:
        c.rollback();return send("400 Bad Request",{"error":"商品圖片缺失或損壞，請重新上載"})
     if e.get("tally.role")=="editor":
      editable={"items","orders","money","pre","moves","serial","customers","preorderBatches","stockCount","importReceipts"}
      if any(data.get(k)!=previous.get(k) for k in data.keys()|previous.keys() if k not in editable):
       c.rollback();return send("403 Forbidden",{"error":"只有店主可修改店舖設定"})
      audit(c,"member.write",r["user"],e["tally.actor"])
     try:actor_rows=merchant_actors.prepare(previous,data)
     except ValueError:c.rollback();return send("400 Bad Request",{"error":"經手人紀錄不可自行修改"})
     if not managed_validation.valid_transition(previous,data,now()*1000,owner=e.get("tally.role","owner")=="owner" and not e.get("tally.staff"),actor=e.get("tally.actor") or r["user"],pricing_enabled=order_discounts_enabled(),payments_enabled=order_payments_enabled(),customers_enabled=customers_enabled(),preorders_enabled=preorders_enabled()):
      c.rollback();return send("400 Bad Request",{"error":"訂單、收支或庫存紀錄不一致，請重新載入核對"})
     if any(actor_rows.values()):
      try:actor_stamp=merchant_actors.stamp(actor_rows,merchant_actors.snapshot(c,e,r["user"],previous,postgres_runtime.configured()))
      except ValueError:c.rollback();return send("409 Conflict",{"error":"未能確認經手人身份，請重新登入"})
      if not document_allowed(current,f,c):c.rollback();return send("413 Content Too Large",{"error":"經手人紀錄超出店舖資料容量"})
     if data.get("customers",[])!=previous.get("customers",[]):audit(c,"customers.update",r["user"])
     if data.get("preorderBatches",[])!=previous.get("preorderBatches",[]):audit(c,"preorder_batches.update",r["user"])
     if templates_changed:audit(c,"order_templates.update",r["user"])
     if data.get("salesChannels",[])!=previous.get("salesChannels",[]):audit(c,"sales_channels.update",r["user"])
     p["public_orders"]=managed_validation.public_orders(data,now()*1000)
    if "public_orders" not in p and c.execute("SELECT 1 FROM public_orders WHERE user=? AND expires>?",(r["user"],now())).fetchone():c.rollback();return send("409 Conflict",{"error":"請更新客戶端以同步查單連結"})
    if "public_orders" in p:
     shared=public_projection(p["public_orders"])
     c.execute("DELETE FROM public_orders WHERE expires<=?",(now(),))
     for h,(expiry,body) in shared.items():
      existing=c.execute("SELECT user,expires,body FROM public_orders WHERE hash=?",(h,)).fetchone()
      if public_link_conflict(existing,r["user"],expiry,body):c.rollback();return send("409 Conflict",{"error":"查單連結衝突，請重新產生"})
     c.execute("DELETE FROM public_orders WHERE user=?",(r["user"],))
     c.executemany("INSERT INTO public_orders VALUES(?,?,?,?)",[(h,r["user"],expiry,body) for h,(expiry,body) in shared.items()])
    if not shop_commit.write_revision(c,r["user"],rev,json.dumps(f,separators=(",",":")),file_iv(f),op,fingerprint,now()):
     c.rollback();return send("409 Conflict",{"error":"資料版本已變更，請重新載入並核對原提交"})
    if pending:
     c.execute("UPDATE shop_write_intents SET committed_revision=?,order_id=? WHERE user=? AND operation_id=?",(rev+1,committed_order_id,current["user"],op))
    c.commit()
    return send("200 OK",{"ok":True,"revision":rev+1,**({"actor_stamp":actor_stamp} if actor_stamp else {}),"server_time":now()*1000})
   if path=="/api/images" and method=="POST":
    if not entitlement(r,c)["active"]:return send("402 Payment Required",{"error":"授權已到期，請聯絡管理員"})
    if not rate(c,"images:"+r["user"],120):return send("429 Too Many Requests",{"error":"圖片上傳太頻繁，請稍後再試"})
    data=p.get("data")
    if not isinstance(data,str) or len(data)>17_000_000:return send("400 Bad Request",{"error":"圖片太大"})
    m=re.fullmatch(r"data:(image/jpeg|image/png|image/webp);base64,([A-Za-z0-9+/=]+)",data)
    if not m:return send("400 Bad Request",{"error":"圖片格式不支援"})
    b=base64.b64decode(m.group(2),validate=True);mime=m.group(1)
    valid=(mime=="image/jpeg" and b.startswith(b"\xff\xd8\xff")) or (mime=="image/png" and b.startswith(b"\x89PNG\r\n\x1a\n")) or (mime=="image/webp" and b.startswith(b"RIFF") and b[8:12]==b"WEBP")
    if not valid or len(b)>12_000_000:return send("400 Bad Request",{"error":"圖片內容不正確"})
    h=hashlib.sha256(b).hexdigest()
    c.execute("BEGIN IMMEDIATE");current,_=auth(c,e)
    if not access_guards.same_shop_writer(current,r,e.get("tally.role","owner")):c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if (managed(json.loads(current["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1") and not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    if current["until"]<=now() or current["status"] not in ("active","trialing"):c.rollback();return send("402 Payment Required",{"error":"授權已到期，請聯絡管理員"})
    try:
     used,count,existing=image_usage(current["user"],h)
     limit,maximum=image_limits(current)
     # Permit a duplicate/repaired image without increasing existing usage,
     # even after downgrade. Reject before writing to object storage.
     if used-(existing or 0)+len(b)>max(limit,used) or count+(existing is None)>max(maximum,count):
      c.rollback();return send("413 Content Too Large",{"error":"店舖圖片容量或數量已達上限，請聯絡 Tallymint 管理員"})
     store_image(current["user"],h,b,mime)
    except Exception:c.rollback();return send("503 Service Unavailable",{"error":"圖片儲存服務暫時不可用"})
    c.commit()
    return send("201 Created",{"url":f"/api/images/{r['user']}/{h}","hash":h})
   if path=="/api/licenses/redeem" and method=="POST":
    code=p.get("code")
    if not isinstance(code,str) or not 20<=len(code)<=100:return send("400 Bad Request",{"error":"授權碼無效"})
    if not rate(c,"redeem:"+r["user"],10):return send("429 Too Many Requests",{"error":"請稍後再試"})
    c.execute("BEGIN IMMEDIATE")
    current,_=auth(c,e)
    if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
    if (managed(json.loads(current["document"])) or os.environ.get("TALLY_REQUIRE_EMAIL_VERIFICATION","0")=="1") and not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    row=c.execute("SELECT * FROM license_codes WHERE hash=? AND expires>? AND redeemed IS NULL AND (user='' OR user=?)",(digest(code.strip()),now(),r["user"])).fetchone()
    if not row:c.rollback();return send("409 Conflict",{"error":"授權碼無效、過期、已使用或不適用於此店舖"})
    if not c.execute("UPDATE license_codes SET redeemed=? WHERE hash=? AND redeemed IS NULL",(now(),row["hash"])).rowcount:c.rollback();return send("409 Conflict",{"error":"授權碼無效、過期、已使用或不適用於此店舖"})
    grant_manual_access(c,current,row["plan"],row["days"],"legacy_license",row["hash"],r["user"])
    try:modern=managed(json.loads(current["document"]))
    except Exception:modern=True
    commercial_policy.record_shop_limits(c,r["user"],row["plan"],commercial_policy.plan_limits(commercial_policy.DEFAULT_POLICY if postgres_runtime.configured() else commercial_policy.active(c),row["plan"],modern),now())
    audit(c,"license.redeem",r["user"],f"plan={row['plan']}; days={row['days']}")
    updated=c.execute("SELECT * FROM shops WHERE user=?",(r["user"],)).fetchone();c.commit()
    return send("200 OK",{"entitlement":entitlement(updated,c)})
   if path.startswith("/api/commercial/"):
    if postgres_runtime.configured():return send("409 Conflict",{"error":"此功能暫不支援目前的資料庫模式"})
    if e.get("tally.role","owner")!="owner":return send("403 Forbidden",{"error":"只有店主可管理訂閱、優惠碼及服務兌換"})
    if not r["email_verified"]:return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    if path in ("/api/commercial/coupon/quote","/api/commercial/redemption/preview","/api/commercial/redemption/redeem"):
     if method!="POST":return send("405 Method Not Allowed",{"error":"method"})
     if not rate(c,"commercial:"+r["user"]+":"+path.rsplit("/",1)[-1],20):return send("429 Too Many Requests",{"error":"操作太頻繁，請稍後再試"})
    if path=="/api/commercial/coupon/quote":
     if method!="POST":return send("405 Method Not Allowed",{"error":"method"})
     plan=p.get("plan","pro")
     policy=commercial_policy.active(c)
     if not policy["policy_available"] or not policy["pricing_approved"]:return send("503 Service Unavailable",{"error":"暫停提供新報價，請稍後再試"})
     try:base=commercial_policy.price_for(policy,plan);quote=commercial_codes.quote_coupon(c,p.get("code"),plan,base,r["user"],now(),policy)
     except ValueError:return send("409 Conflict",{"error":"優惠碼無效、不適用、已額滿或已過期"})
     return send("200 OK",{"quote":quote,"policy_version":policy["version"],"pricing_approved":policy["pricing_approved"]})
    if path=="/api/commercial/redemption/preview":
     if method!="POST":return send("405 Method Not Allowed",{"error":"method"})
     policy=commercial_policy.active(c)
     try:preview=commercial_codes.preview_redemption(c,r,p.get("code"),now(),policy)
     except ValueError as ex:return send("409 Conflict",{"error":"此方案與目前權益衝突，請聯絡支援" if str(ex)=="cross-plan conflict" else "兌換碼無效、不適用、已額滿或已過期"})
     return send("200 OK",{"preview":preview})
    if path=="/api/commercial/redemption/redeem":
     if method!="POST":return send("405 Method Not Allowed",{"error":"method"})
     op=p.get("operation_id")
     if not isinstance(op,str) or not commercial_codes.IDEMPOTENCY.fullmatch(op):return send("400 Bad Request",{"error":"操作識別碼不正確"})
     c.execute("BEGIN IMMEDIATE")
     current,_=auth(c,e)
     if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     if not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
     try:result=commercial_codes.redeem_redemption(c,current,p.get("code"),op,e.get("tally.actor",r["user"]),now(),commercial_policy.active(c))
     except ValueError as ex:
      c.rollback();return send("409 Conflict",{"error":"此方案與目前權益衝突，請聯絡支援" if str(ex)=="cross-plan conflict" else "操作識別碼已用於其他兌換" if str(ex)=="operation conflict" else "兌換碼無效、不適用、已額滿或已過期"})
     updated=c.execute("SELECT * FROM shops WHERE user=?",(r["user"],)).fetchone()
     c.commit()
     return send("200 OK",{"ok":True,"result":result,"entitlement":entitlement(updated,c)})
    if path=="/api/commercial/account" and method=="GET":
     events=commercial_codes.list_redemptions(c)["events"]
     return send("200 OK",{"policy":commercial_policy.public(c),"entitlement":entitlement(r,c),"grants":commercial_codes.list_grants(c,r["user"]),"events":[x for x in events if x["shop_id"]==r["user"]]})
    return send("404 Not Found",{"error":"not found"})
   if path.startswith("/api/billing/") and path not in ("/api/billing/checkout","/api/billing/portal"):
    if postgres_runtime.configured():return send("409 Conflict",{"error":"此功能暫不支援目前的資料庫模式"})
    if e.get("tally.role","owner")!="owner" or e.get("tally.staff"):return send("403 Forbidden",{"error":"只有店主可管理訂閱付款"})
    if not r["email_verified"]:return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
    if path=="/api/billing/requests" and method=="GET":
     due=c.execute("SELECT 1 FROM billing_requests WHERE shop_id=? AND status IN ('quoted','awaiting_payment') AND quoted_until<? LIMIT 1",(r["user"],now())).fetchone()
     if due:
      c.execute("BEGIN IMMEDIATE")
      if billing.expire_due(c,now(),shop_id=r["user"]):c.commit()
      else:c.rollback()
     policy=commercial_policy.public(c)
     return send("200 OK",{"requests":billing.list_for_shop(c,r["user"]),"receipts":billing.receipts_for_shop(c,r["user"]),"adjustments":billing.adjustments_for_shop(c,r["user"]),"policy":{k:policy[k] for k in ("version","trial_days","standard_price_minor","currency","pricing_approved","billing_period_days","billing_quote_ttl_seconds","payment_instructions","payment_methods","plans","plan_prices","month_definition","backup_retention_days")}})
    if path=="/api/billing/requests" and method=="POST":
     if not rate(c,"billing-create:"+r["user"],12):return send("429 Too Many Requests",{"error":"操作太頻繁，請稍後再試"})
     code=p.get("code","")
     if code is not None and not isinstance(code,str):return send("400 Bad Request",{"error":"優惠碼格式不符"})
     method=p.get("method","")
     if method and not isinstance(method,str):return send("400 Bad Request",{"error":"付款方式不正確"})
     c.execute("BEGIN IMMEDIATE")
     current,_=auth(c,e)
     if not current or current["user"]!=r["user"] or e.get("tally.role","owner")!="owner" or e.get("tally.staff"):c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     if not current["email_verified"]:c.rollback();return send("403 Forbidden",{"error":"請先驗證帳戶電郵"})
     policy=commercial_policy.active(c)
     if not policy["policy_available"] or not policy["pricing_approved"]:c.rollback();return send("503 Service Unavailable",{"error":"暫停接受新付款要求，請稍後再試"})
     try:req=billing.create_request(c,current,p.get("plan","pro"),code,method,policy,now())
     except billing.BillingError as ex:
      c.rollback();message={"invalid method":"付款方式不正確","cross-plan conflict":"店舖已有另一付費方案，請聯絡支援","method unavailable":"收款方式尚未設定，請先確認收款資料","contact sales":"Ultra 方案請聯絡銷售人員開通"}.get(str(ex),"方案、優惠碼或有效期不正確，請重新核對")
      return send("400 Bad Request" if str(ex)=="invalid method" else "409 Conflict",{"error":message})
     audit(c,"billing.request.create",req["request_id"],"plan="+req["plan"]+"; payable="+str(req["payable_minor"]));c.commit()
     return send("201 Created",{"request":billing.request_for_shop(c,req["request_id"],r["user"])})
    if path=="/api/billing/requests/confirm" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     current,_=auth(c,e)
     if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     try:req=billing.confirm_request(c,rid,r["user"],p.get("method"),now(),commercial_policy.active(c))
     except billing.BillingError:
      billing.expire_due(c,now(),shop_id=r["user"]);c.commit();return send("409 Conflict",{"error":"付款要求已過期或狀態不正確"})
     c.commit()
     return send("200 OK",{"request":billing.request_for_shop(c,rid,r["user"])})
    if path=="/api/billing/requests/cancel" and method=="POST":
     rid=p.get("request_id")
     c.execute("BEGIN IMMEDIATE")
     current,_=auth(c,e)
     if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     try:req=billing.cancel_request(c,rid,r["user"],now())
     except billing.BillingError:c.rollback();return send("409 Conflict",{"error":"付款要求狀態不正確"})
     audit(c,"billing.request.cancel",str(rid));c.commit()
     return send("200 OK",{"request":billing.request_for_shop(c,rid,r["user"])})
    if path=="/api/billing/requests/proof" and method=="POST":
     rid=p.get("request_id")
     if not isinstance(rid,str) or not billing.ID.fullmatch(rid):return send("400 Bad Request",{"error":"付款要求識別碼不正確"})
     if not isinstance(p.get("data"),str):return send("400 Bad Request",{"error":"請選擇付款證明圖片"})
     data=p["data"]
     if len(data)>12_000_000:return send("400 Bad Request",{"error":"付款證明圖片太大"})
     m=re.fullmatch(r"data:(image/jpeg|image/png|image/webp);base64,([A-Za-z0-9+/=]+)",data)
     if not m:return send("400 Bad Request",{"error":"只支援 JPG、PNG 或 WebP 付款證明"})
     try:b=base64.b64decode(m.group(2),validate=True)
     except Exception:return send("400 Bad Request",{"error":"付款證明格式不正確"})
     mime=m.group(1)
     valid=(mime=="image/jpeg" and b.startswith(b"\xff\xd8\xff")) or (mime=="image/png" and b.startswith(b"\x89PNG\r\n\x1a\n")) or (mime=="image/webp" and b.startswith(b"RIFF") and b[8:12]==b"WEBP")
     if not valid or not 1<=len(b)<=8_000_000:return send("400 Bad Request",{"error":"付款證明內容不正確"})
     filename=p.get("filename","")
     if not isinstance(filename,str) or len(filename)>120 or any(ord(ch)<32 for ch in filename):filename=""
     declared_ref=p.get("declared_reference","")
     if declared_ref is None:declared_ref=""
     if not isinstance(declared_ref,str) or len(declared_ref)>120 or any(ord(ch)<32 for ch in declared_ref):return send("400 Bad Request",{"error":"付款參考格式不符"})
     declared_amount=p.get("declared_amount_minor")
     if declared_amount is not None and (type(declared_amount) is not int or not 0<=declared_amount<=100_000_000):return send("400 Bad Request",{"error":"付款金額格式不符"})
     if not rate(c,"billing-proof:"+r["user"],12):return send("429 Too Many Requests",{"error":"操作太頻繁，請稍後再試"})
     h=hashlib.sha256(b).hexdigest()
     c.execute("BEGIN IMMEDIATE")
     current,_=auth(c,e)
     if not current or current["user"]!=r["user"]:c.rollback();return send("401 Unauthorized",{"error":"請重新登入"})
     row=c.execute("SELECT * FROM billing_requests WHERE request_id=? AND shop_id=?",(rid,r["user"])).fetchone()
     if not row:c.rollback();return send("404 Not Found",{"error":"找不到付款要求"})
     try:billing.proof_status_allowed(row,now())
     except billing.BillingError:
      billing.expire_due(c,now(),shop_id=r["user"]);c.commit();return send("409 Conflict",{"error":"付款要求已過期或目前狀態不可上載付款證明"})
     try:
      billing.record_proof(c,row,mime,len(b),h,filename,declared_ref.strip(),declared_amount,now())
      store_billing_proof(r["user"],rid,b)
     except Exception:c.rollback();return send("503 Service Unavailable",{"error":"付款證明暫未能儲存，請稍後重試"})
     audit(c,"billing.proof.upload",str(rid),"size="+str(len(b))+"; sha256="+h[:16]);c.commit()
     return send("200 OK",{"ok":True,"request":billing.request_for_shop(c,rid,r["user"])})
    if path=="/api/billing/receipts" and method=="GET":
     return send("200 OK",{"receipts":billing.receipts_for_shop(c,r["user"])})
    if re.fullmatch(r"/api/billing/requests/[0-9a-f-]{36}",path) and method=="GET":
     rid=path.rsplit("/",1)[-1]
     due=c.execute("SELECT 1 FROM billing_requests WHERE request_id=? AND shop_id=? AND status IN ('quoted','awaiting_payment') AND quoted_until<?",(rid,r["user"],now())).fetchone()
     if due:
      c.execute("BEGIN IMMEDIATE")
      if billing.expire_due(c,now(),shop_id=r["user"],request_id=rid):c.commit()
      else:c.rollback()
     item=billing.request_for_shop(c,rid,r["user"])
     if not item:return send("404 Not Found",{"error":"找不到付款要求"})
     return send("200 OK",{"request":item})
    return send("404 Not Found",{"error":"not found"})
   if path=="/api/entitlement" and method=="GET":return send("200 OK",entitlement(r,c))
   if path.startswith("/api/billing/") and not stripe_enabled():return send("404 Not Found",{"error":"自動付款未啟用，請聯絡 Tallymint 管理員"})
   if path=="/api/billing/checkout" and method=="POST":
    if r["stripe_subscription"] and r["status"] in ("active","trialing","past_due","unpaid"):return send("409 Conflict",{"error":"已有有效或待處理訂閱，請使用訂閱管理頁更改方案，避免重複收費"})
    plan=p.get("plan")
    if plan not in ("pro","max"):return send("400 Bad Request",{"error":"方案不正確"})
    price=os.environ.get("STRIPE_PRICE_"+plan.upper(),"")
    if not price:return send("503 Service Unavailable",{"error":"此訂閱方案尚未設定"})
    params={"mode":"subscription","success_url":ORIGIN+"/?billing=success","cancel_url":ORIGIN+"/?billing=cancel","client_reference_id":r["user"],"metadata[shop_user]":r["user"],"metadata[plan]":plan,"line_items[0][price]":price,"line_items[0][quantity]":"1","subscription_data[metadata][shop_user]":r["user"]}
    if r["stripe_customer"]:params["customer"]=r["stripe_customer"]
    elif r["email"]:params["customer_email"]=r["email"]
    return send("200 OK",{"url":stripe_request("checkout/sessions",params)["url"]})
   if path=="/api/billing/portal" and method=="POST":
    if not r["stripe_customer"]:return send("400 Bad Request",{"error":"尚未建立付款紀錄"})
    url=stripe_request("billing_portal/sessions",{"customer":r["stripe_customer"],"return_url":ORIGIN+"/"})["url"];return send("200 OK",{"url":url})
   return send("404 Not Found",{"error":"not found"})
 except (ValueError,TypeError,UnicodeError,json.JSONDecodeError):return send("400 Bad Request",{"error":"請求格式不符"})
 except RuntimeError:
  logging.getLogger(__name__).error("Internal API operation unavailable")
  return send("503 Service Unavailable",{"error":"服務暫時未能處理，請稍後再試"})
 except urllib.error.HTTPError:
  logging.getLogger(__name__).warning("Upstream API request failed")
  return send("502 Bad Gateway",{"error":"外部服務暫時未能處理，請稍後再試"})
 except (urllib.error.URLError,TimeoutError):return send("503 Service Unavailable",{"error":"外部服務暫時不可用"})
 except (sqlite3.Error,psycopg.Error) as ex:
  code=getattr(ex,"sqlite_errorcode",0)&255
  event={sqlite3.SQLITE_BUSY:"sqlite_busy",sqlite3.SQLITE_LOCKED:"sqlite_locked"}.get(code,"database_unavailable")
  logging.getLogger(__name__).warning("%s",event)
  return send("503 Service Unavailable",{"error":"資料庫暫時未能處理，請重試"})
if __name__=="__main__":
 import argparse
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest="command",required=True);sub.add_parser("init")
 a=sub.add_parser("invite");a.add_argument("--days",type=int,default=14);a.add_argument("--valid",type=int,default=7)
 a=sub.add_parser("renew");a.add_argument("user");a.add_argument("--days",type=int,required=True)
 args=p.parse_args();init()
 if args.command=="invite":print(invite(args.days,args.valid))
 elif args.command=="renew":
  if not 1<=args.days<=3660:raise SystemExit("invalid days")
  with db() as c:
   if not c.execute(f"UPDATE shops SET until=max(until,?)+?,status='active' WHERE user=? AND {access_guards.SHOP_NOT_DELETING}",(now(),args.days*86400,args.user)).rowcount:raise SystemExit("unknown shop")
