"""Tallymint single-server cloud pilot. Run behind HTTPS reverse proxy."""
import os, json, sqlite3, hashlib, hmac, secrets, time, re, base64, mimetypes
from pathlib import Path
from contextlib import contextmanager
DB=os.environ.get("TALLY_DB","data/tallymint.sqlite3")
ORIGIN=os.environ.get("TALLY_ORIGIN","").rstrip("/")
WEB=Path(__file__).resolve().parent.parent/"web"
MAX=95_100_000
USER=re.compile(r"^[a-z0-9_.-]{3,40}$")
COOKIE="__Host-tallymint"
def now(): return int(time.time())
def digest(v): return hashlib.sha256(v.encode()).hexdigest()
def derive(p,s): return hashlib.scrypt(p.encode(),salt=s,n=32768,r=8,p=1,maxmem=64*1024*1024).hex()
@contextmanager
def db():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=15,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=15000")
    try: yield c
    finally: c.close()
def init():
    with db() as c:
        c.executescript("""PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS shops(user TEXT PRIMARY KEY,salt TEXT NOT NULL,pw TEXT NOT NULL,document TEXT NOT NULL,iv TEXT NOT NULL,until INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS invites(hash TEXT PRIMARY KEY,expires INTEGER NOT NULL,until INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user),expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(key TEXT PRIMARY KEY,window INTEGER NOT NULL,count INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires);""")
def invite(days=90,valid=7):
    if not 1<=days<=3660 or not 1<=valid<=30: raise ValueError("invalid duration")
    token=secrets.token_urlsafe(32)
    with db() as c: c.execute("INSERT INTO invites VALUES(?,?,?)",(digest(token),now()+valid*86400,now()+days*86400))
    return token
def rate(c,key):
    t=now()
    c.execute("INSERT INTO attempts VALUES(?,?,1) ON CONFLICT(key) DO UPDATE SET count=CASE WHEN window<=?-900 THEN 1 ELSE count+1 END,window=CASE WHEN window<=?-900 THEN ? ELSE window END",(key,t,t,t,t))
    return c.execute("SELECT count FROM attempts WHERE key=?",(key,)).fetchone()[0]<=12
def cookie(token="",age=0):
    return ("Set-Cookie",f"{COOKIE}={token}; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age={age}")
def auth(c,e):
    token=next((v.strip().split("=",1)[1] for v in e.get("HTTP_COOKIE","").split(";") if v.strip().startswith(COOKIE+"=")),"")
    if not token or len(token)>200: return None,None
    r=c.execute("SELECT s.* FROM shops s JOIN sessions t ON t.user=s.user WHERE t.hash=? AND t.expires>?",(digest(token),now())).fetchone()
    return r,token
def issue(c,user):
    t=secrets.token_urlsafe(32)
    c.execute("DELETE FROM sessions WHERE expires<=?",(now(),))
    c.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(t),user,now()+43200))
    return cookie(t,43200)
def valid_file(f,user):
    if not isinstance(f,dict) or set(f)!={"format","user","salt","iv","blob"} or f.get("format")!="Tallymint-1" or f.get("user")!=user: return False
    try:
        if not all(isinstance(f[k],str) for k in ("salt","iv","blob")) or len(f["salt"])!=24 or len(f["iv"])!=16 or not 24<=len(f["blob"])<=95_000_000: return False
        return len(base64.b64decode(f["salt"],validate=True))==16 and len(base64.b64decode(f["iv"],validate=True))==12 and len(base64.b64decode(f["blob"],validate=True))>=16
    except (ValueError,TypeError): return False
def response(start,status,data,headers=()):
    body=json.dumps(data,ensure_ascii=False,separators=(",",":")).encode()
    start(status,[("Content-Type","application/json; charset=utf-8"),("Content-Length",str(len(body))),("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),*headers])
    return [body]
def payload(e):
    if e.get("CONTENT_TYPE","").split(";")[0]!="application/json": raise ValueError("JSON required")
    n=int(e.get("CONTENT_LENGTH") or 0)
    if n<=0 or n>MAX: raise ValueError("invalid body size")
    v=json.loads(e["wsgi.input"].read(n))
    if not isinstance(v,dict): raise ValueError("invalid JSON")
    return v
def shop_response(r):
    return {"file":json.loads(r["document"]),"until":r["until"]*1000}
def application(e,start):
    path=e.get("PATH_INFO",""); method=e.get("REQUEST_METHOD","GET")
    def send(code,msg,headers=()): return response(start,code,msg,headers)
    if not path.startswith("/api/"):
        if method!="GET": return send("405 Method Not Allowed",{"error":"method"})
        name={"": "index.html","/":"index.html"}.get(path,path.lstrip("/"))
        if name not in {"index.html","app.webmanifest","sw.js","icon-192.png","icon-512.png"}: return send("404 Not Found",{"error":"not found"})
        b=(WEB/name).read_bytes()
        start("200 OK",[("Content-Type",mimetypes.guess_type(name)[0] or "application/octet-stream"),("Content-Length",str(len(b))),("Cache-Control","no-cache"),("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer"),("X-Frame-Options","DENY")])
        return [b]
    if path=="/api/health" and method=="GET":
        with db() as c: c.execute("SELECT 1").fetchone()
        return send("200 OK",{"status":"ok"})
    if method not in ("GET","POST","PUT"): return send("405 Method Not Allowed",{"error":"method"})
    if method!="GET" and (not ORIGIN or e.get("HTTP_ORIGIN")!=ORIGIN):
        return send("403 Forbidden",{"error":"來源驗證失敗"})
    try:
        p=payload(e) if method!="GET" else {}
        with db() as c:
            if path in ("/api/register","/api/login") and method=="POST":
                u,pw=p.get("user"),p.get("password")
                if not isinstance(u,str) or not USER.fullmatch(u) or not isinstance(pw,str) or not 10<=len(pw)<=200: return send("400 Bad Request",{"error":"帳號或密碼格式不符"})
                ip=e.get("REMOTE_ADDR","unknown")
                if not rate(c,"user:"+u) or not rate(c,"ip:"+ip): return send("429 Too Many Requests",{"error":"請稍後再試"})
                if path.endswith("register"):
                    token=p.get("invite"); f=p.get("file")
                    if not isinstance(token,str) or len(token)>200 or not valid_file(f,u): return send("400 Bad Request",{"error":"邀請碼或資料不符"})
                    salt=secrets.token_bytes(16); hashed=derive(pw,salt)
                    c.execute("BEGIN IMMEDIATE")
                    inv=c.execute("SELECT * FROM invites WHERE hash=? AND expires>? AND until>?",(digest(token),now(),now())).fetchone()
                    if not inv or c.execute("SELECT 1 FROM shops WHERE user=?",(u,)).fetchone():
                        c.rollback(); return send("409 Conflict",{"error":"邀請碼無效或帳號已存在"})
                    c.execute("INSERT INTO shops VALUES(?,?,?,?,?,?)",(u,salt.hex(),hashed,json.dumps(f,separators=(",",":")),f["iv"],inv["until"]))
                    c.execute("DELETE FROM invites WHERE hash=?",(digest(token),))
                    h=issue(c,u); c.commit()
                    return send("201 Created",{"file":f,"until":inv["until"]*1000},[h])
                r=c.execute("SELECT * FROM shops WHERE user=?",(u,)).fetchone()
                calculated=derive(pw,bytes.fromhex(r["salt"]) if r else bytes(16))
                if not r or not hmac.compare_digest(calculated,r["pw"]): return send("401 Unauthorized",{"error":"帳號或密碼錯誤"})
                return send("200 OK",shop_response(r),[issue(c,u)])
            if path=="/api/logout" and method=="POST":
                _,token=auth(c,e)
                if token: c.execute("DELETE FROM sessions WHERE hash=?",(digest(token),))
                return send("200 OK",{"ok":True},[cookie()])
            r,token=auth(c,e)
            if not r: return send("401 Unauthorized",{"error":"請重新登入"})
            if path=="/api/shop" and method=="GET": return send("200 OK",shop_response(r))
            if path=="/api/shop" and method=="PUT":
                f,prev=p.get("file"),p.get("prev")
                if not valid_file(f,r["user"]) or not isinstance(prev,str) or len(prev)!=16 or prev==f["iv"]: return send("400 Bad Request",{"error":"資料格式錯誤"})
                changed=c.execute("UPDATE shops SET document=?,iv=? WHERE user=? AND iv=? AND until>?",(json.dumps(f,separators=(",",":")),f["iv"],r["user"],prev,now())).rowcount
                if not changed: return send("409 Conflict",{"error":"其他裝置已更新或授權已到期，請重新登入。未儲存操作需要重新輸入。"})
                return send("200 OK",{"ok":True,"until":r["until"]*1000})
            return send("404 Not Found",{"error":"not found"})
    except (ValueError,TypeError,UnicodeError): return send("400 Bad Request",{"error":"請求格式不符"})
    except sqlite3.Error: return send("503 Service Unavailable",{"error":"資料庫暫時未能處理，請重試"})
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    inv=sub.add_parser("invite"); inv.add_argument("--days",type=int,default=90); inv.add_argument("--valid",type=int,default=7)
    renew=sub.add_parser("renew"); renew.add_argument("user"); renew.add_argument("--days",type=int,required=True)
    args=p.parse_args(); init()
    if args.command=="invite": print(invite(args.days,args.valid))
    elif args.command=="renew":
        if not 1<=args.days<=3660: raise SystemExit("invalid days")
        with db() as c:
            if not c.execute("UPDATE shops SET until=max(until,?)+? WHERE user=?",(now(),args.days*86400,args.user)).rowcount: raise SystemExit("unknown shop")
