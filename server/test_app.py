import base64,io,json,os,tempfile,unittest,uuid
from pathlib import Path
os.environ["TALLY_ORIGIN"]="https://test.example";os.environ["TALLY_OPEN_SIGNUP"]="1";os.environ["TALLY_REQUIRE_EMAIL_VERIFICATION"]="0";os.environ["TALLY_DATA"]=tempfile.mkdtemp();os.environ["TALLY_ACCOUNT_ACTION_LIMIT"]="10000"
import app
class ApiTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();app.DB=str(Path(self.tmp.name)/"db.sqlite3");app.DATA=Path(self.tmp.name);app.init();self.cookie=""
 def tearDown(self):self.tmp.cleanup()
 def call(self,path,method="GET",data=None,cookie="",headers=None,raw=None):
  body=raw if raw is not None else (json.dumps(data).encode() if data is not None else b"")
  env={"PATH_INFO":path,"REQUEST_METHOD":method,"CONTENT_TYPE":"application/json","CONTENT_LENGTH":str(len(body)),"wsgi.input":io.BytesIO(body),"HTTP_ORIGIN":"https://test.example","REMOTE_ADDR":"127.0.0.1","HTTP_COOKIE":cookie}
  env.update(headers or {});out={}
  def start(status,hs):out.update(status=status,headers=dict(hs))
  out["body"]=b"".join(app.application(env,start))
  try:out["json"]=json.loads(out["body"])
  except Exception:out["json"]={}
  return out
 def makefile(self,user):
  return {"format":"Tallymint-1","user":user,"salt":base64.b64encode(b"a"*16).decode(),"iv":base64.b64encode(b"b"*12).decode(),"blob":base64.b64encode(b"c"*64).decode()}
 def register(self,user="merchant"):
  r=self.call("/api/register","POST",{"user":user,"password":"CorrectHorseBattery1!","file":self.makefile(user)})
  self.assertEqual(r["status"].split()[0],"201");self.cookie=r["headers"]["Set-Cookie"].split(";",1)[0];return r
 def test_gated_order_quote_uses_catalogue_without_mutating_shop(self):
  from unittest.mock import patch
  import re
  route="/api/shop/order-quote"
  data={"v":1,"id":"A"*16,"name":"Quote Shop","serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[]}
  f={"format":"Tallymint-2","user":"quote-shop","data":data}
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"1","TALLY_ORDER_PRICING_PREVIEW":"0"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   signup=self.call("/api/register","POST",dict(user="quote-shop",password="CorrectHorseBattery1!",email="quote@example.test",file=f))
   self.assertEqual(signup["status"].split()[0],"201")
   ck=signup["headers"]["Set-Cookie"].split(";",1)[0]
   request=dict(revision=2,lines=[dict(id="SKU1",qty=2)],fee=50,mode="percent",value=5000,overrides={})
   with patch.dict(os.environ,{"TALLY_ORDER_PRICING_PREVIEW":"1"}):
    self.assertEqual(self.call(route,"POST",request)["status"].split()[0],"401")
    # Verification is deferred: this request reaches normal revision checks.
    self.assertEqual(self.call(route,"POST",request,ck)["status"].split()[0],"409")
   token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
   self.assertEqual(self.call("/api/auth/verify/confirm","POST",{"token":token})["status"].split()[0],"200")
   data["items"]=[dict(id="SKU1",sku="BAG-1",name="Bag",color="White",size="M",price=101,cost=20,stock=2,low=1,img="")]
   saved=self.call("/api/shop","PUT",dict(file=f,revision=1,operation_id=str(uuid.uuid4())),ck)
   self.assertEqual(saved["status"].split()[0],"200")
   before=self.call("/api/shop",cookie=ck)["json"]
   self.assertEqual(self.call(route,"POST",request,ck)["status"].split()[0],"404")
   with patch.dict(os.environ,{"TALLY_ORDER_PRICING_PREVIEW":"1"}):
    self.assertEqual(self.call(route,"POST",request,ck,headers={"HTTP_ORIGIN":"https://other.example"})["status"].split()[0],"403")
    self.assertEqual(self.call(route,"POST",dict(request,revision=1),ck)["status"].split()[0],"409")
    for bad in (dict(request,lines=[dict(id="foreign",qty=1)]),dict(request,total=1),dict(request,lines=[dict(id="SKU1",qty=2,price=1)])):
     self.assertEqual(self.call(route,"POST",bad,ck)["status"].split()[0],"400")
    result=self.call(route,"POST",request,ck)
    self.assertEqual(result["status"].split()[0],"200")
    self.assertEqual(result["json"]["quote"]["total"],151)
    self.assertEqual(result["json"]["quote"]["originalSubtotal"],202)
    self.assertEqual(result["json"]["revision"],2)
    now=self.call("/api/shop",cookie=ck)["json"];now.pop("server_time",None);before.pop("server_time",None);self.assertEqual(now,before)
 def test_discounted_order_snapshot_gate_and_locked_history(self):
  from unittest.mock import patch
  from copy import deepcopy
  from datetime import datetime, timezone, timedelta
  import re
  user="discount-shop";data=dict(v=1,id="A"*16,name="Discount Shop",serial=0,items=[],orders=[],money=[],methods=[],pre=[],moves=[])
  f=dict(format="Tallymint-2",user=user,data=data)
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"1","TALLY_ORDER_DISCOUNTS":"0"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   reg=self.call("/api/register","POST",dict(user=user,password="CorrectHorseBattery1!",email="discount@example.test",file=f))
   self.assertEqual(reg["status"].split()[0],"201")
   ck=reg["headers"]["Set-Cookie"].split(";",1)[0]
   token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
   self.assertEqual(self.call("/api/auth/verify/confirm","POST",{"token":token})["status"].split()[0],"200")
   item=dict(id="A",sku="A-1",name="Bag",color="White",size="M",price=101,cost=20,stock=2,low=1,img="")
   data["items"]=[item]
   def put(doc,rev):return self.call("/api/shop","PUT",dict(file=dict(f,data=doc),revision=rev,operation_id=str(uuid.uuid4())),ck)
   self.assertEqual(put(data,1)["status"].split()[0],"200")
   t=app.now()*1000;today=(datetime.fromtimestamp(app.now(),timezone.utc)+timedelta(hours=8)).date().isoformat()
   draft=deepcopy(data);draft["serial"]=1
   lines=[dict(id="A",sku="A-1",name="Bag",color="White",size="M",price=101,cost=20,qty=2)]
   order=dict(id="O",number="TM-00001",kind="direct",state="paid",at=t,until=0,customer="synthetic",ship="自取",address=None,fee=50,total=151,tracking="",method="現金",lines=lines,
    pricing=app.order_pricing.pricing_snapshot(lines,50,"percent",5000,{},"熟客折扣"),
    portal=dict(token="a"*64,expires=t+86400000))
   draft["orders"]=[order]
   draft["money"]=[dict(id="M",order="O",amount=151,note="訂單收款 TM-00001",method="現金",date=today)]
   self.assertEqual(put(draft,2)["status"].split()[0],"400")
   with patch.dict(os.environ,{"TALLY_ORDER_DISCOUNTS":"1"}):
    bad=deepcopy(draft);bad["orders"][0]["pricing"]["discount"]=1
    self.assertEqual(put(bad,2)["status"].split()[0],"400")
    bad=deepcopy(draft);bad["items"][0]["price"]=201;bad["orders"][0]["lines"][0]["price"]=201
    bad["orders"][0]["pricing"]=app.order_pricing.pricing_snapshot(bad["orders"][0]["lines"],50,"percent",5000,{},"熟客折扣")
    bad["orders"][0]["total"]=251;bad["money"][0]["amount"]=251
    self.assertEqual(put(bad,2)["status"].split()[0],"400")
    self.assertEqual(put(draft,2)["status"].split()[0],"200")
   shared=self.call("/api/public/order","POST",{"token":"a"*64})["json"]
   self.assertEqual(shared["fee"],50);self.assertEqual(shared["lines"][0]["net"],101)
   self.assertNotIn("reason",shared);self.assertNotIn("cost",shared["lines"][0])
   # Existing orders remain serviceable when the new-order flag is disabled.
   changed=deepcopy(draft);changed["orders"][0]["pricing"]["reason"]="改寫歷史"
   self.assertEqual(put(changed,3)["status"].split()[0],"400")
   changed=deepcopy(draft);changed["items"][0]["price"]=500
   self.assertEqual(put(changed,3)["status"].split()[0],"200")
   changed["orders"][0]["state"]="refunded"
   changed["money"].insert(0,dict(id="R",order="O",amount=-151,note="全額退款 TM-00001",method="現金",date=today))
   self.assertEqual(put(changed,4)["status"].split()[0],"200")
   final=self.call("/api/shop",cookie=ck)["json"]["file"]["data"]
   self.assertEqual(final["orders"][0]["pricing"],order["pricing"])
   self.assertEqual(sum(row["amount"] for row in final["money"]),0)
   self.assertEqual(final["items"][0]["stock"],2)
 def test_oversize_login_rejected_before_read(self):
  from unittest.mock import Mock
  stream=Mock()
  result=self.call("/api/login","POST",headers={"CONTENT_LENGTH":"65537","wsgi.input":stream})
  self.assertTrue(result["status"].startswith("400"))
  stream.read.assert_not_called()
 def test_internal_failures_do_not_expose_exception_details(self):
  from unittest.mock import patch
  from urllib.error import HTTPError
  private="synthetic upstream diagnostic"
  upstream=HTTPError("https://example.test",502,private,{},io.BytesIO(json.dumps({"error":{"message":private}}).encode()))
  for error,status in ((RuntimeError(private),"503"),(upstream,"502")):
   with self.subTest(status=status),patch.object(app,"auth",side_effect=error),self.assertLogs(app.__name__,level="WARNING") as logs:
    result=self.call("/api/auth/session")
   self.assertEqual(result["status"].split()[0],status)
   self.assertNotIn(private,result["json"]["error"])
   self.assertNotIn(private,str(logs.output))
 def test_database_failures_log_only_fixed_event_category(self):
  from unittest.mock import patch
  import sqlite3
  for code,event in ((sqlite3.SQLITE_BUSY_RECOVERY,"sqlite_busy"),(sqlite3.SQLITE_LOCKED,"sqlite_locked"),(sqlite3.SQLITE_ERROR,"database_unavailable")):
   failure=sqlite3.OperationalError("synthetic private diagnostic")
   failure.sqlite_errorcode=code
   with self.subTest(event=event),patch.object(app,"auth",side_effect=failure),self.assertLogs(app.__name__,level="WARNING") as logs:
    result=self.call("/api/auth/session")
   self.assertEqual(result["status"],"503 Service Unavailable")
   self.assertNotIn(str(failure),result["json"]["error"])
   self.assertEqual([record.getMessage() for record in logs.records],[event])
 def test_public_managed_trial_does_not_consume_invites(self):
  from unittest.mock import patch
  with patch.dict(os.environ,TALLY_ACCOUNT_V2="1",TALLY_OPEN_SIGNUP="1"),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email"):
   self.assertTrue(self.call("/api/signup/options")["json"]["open_signup"])
   self.assertEqual(self.call("/api/signup/options")["json"]["pilot_days"],14)
   code=app.invite(365)
   doc={"format":"Tallymint-2","user":"store","data":{"v":1,"id":"A"*16,"name":"Shop","serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[]}}
   result=self.call("/api/register","POST",dict(user="store",password="CorrectHorseBattery1!",email="shop@example.com",file=doc,invite=code))
   self.assertTrue(result["status"].startswith("201"))
   self.assertAlmostEqual(result["json"]["entitlement"]["until"]/1000,app.now()+14*86400,delta=5)
   with app.db() as c:self.assertIsNotNone(c.execute("SELECT 1 FROM invites WHERE hash=?",(app.digest(code),)).fetchone())
 def test_managed_account_password_reset_and_isolation(self):
  from unittest.mock import patch
  user="studio";email="owner@example.com";pw="CorrectHorseBattery1!"
  doc={"format":"Tallymint-2","user":user,"data":{"v":1,"id":"A"*16,"name":"123 Studio","serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[],"lic":""}}
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1","TALLY_OPEN_SIGNUP":"0"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   self.assertFalse(self.call("/api/signup/options")["json"]["open_signup"])
   signup={"user":user,"password":pw,"email":email,"file":doc}
   self.assertTrue(self.call("/api/register","POST",signup)["status"].startswith("409"))
   code=app.invite(7)
   result=self.call("/api/register","POST",dict(signup,invite=code))
   self.assertEqual(result["status"].split()[0],"201");ck=result["headers"]["Set-Cookie"].split(";",1)[0]
   self.assertAlmostEqual(result["json"]["entitlement"]["until"]/1000,app.now()+7*86400,delta=5)
   replay=dict(signup,user="other-shop",email="other@example.com",file=dict(doc,user="other-shop"),invite=code)
   self.assertTrue(self.call("/api/register","POST",replay)["status"].startswith("409"))
   self.assertIn("/app#verify=",mail.call_args.args[2])
   self.assertEqual(result["json"]["entitlement"]["limits"],{"items":30,"orders":-1})
   self.assertEqual(self.call("/api/shop",cookie=ck)["status"].split()[0],"200")
   import re
   verify=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
   self.assertEqual(self.call("/api/auth/verify/confirm","POST",{"token":verify})["status"].split()[0],"200")
   self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["file"],doc)
   self.assertEqual(self.call("/api/login","POST",{"user":email,"password":pw})["status"].split()[0],"200")
   self.assertEqual(self.call("/api/shop","PUT",{"file":self.makefile(user),"revision":1,"operation_id":str(uuid.uuid4())},ck)["status"].split()[0],"409")
   requested=self.call("/api/auth/password/reset/request","POST",{"email":email})
   self.assertEqual(requested["status"].split()[0],"200")
   code=re.search(r"驗證碼：([0-9]{8})",mail.call_args.args[2]).group(1)
   verified=self.call("/api/auth/password/reset/verify","POST",dict(challenge=requested["json"]["challenge"],code=code))
   self.assertEqual(verified["status"].split()[0],"200")
   self.assertFalse(verified["json"]["mfa_required"])
   token=verified["json"]["token"]
   new="NewPassword12345!"
   self.assertEqual(self.call("/api/auth/password/reset/confirm","POST",{"token":token,"new_password":new})["status"].split()[0],"200")
   self.assertEqual(self.call("/api/auth/password/reset/confirm","POST",{"token":token,"new_password":new})["status"].split()[0],"400")
   self.assertEqual(self.call("/api/shop",cookie=ck)["status"].split()[0],"401")
   login=self.call("/api/login","POST",{"user":email,"password":new})
   self.assertEqual(login["status"].split()[0],"200");self.assertEqual(login["json"]["file"],doc);self.assertEqual(login["json"]["revision"],1)
 def test_managed_rejects_corrupt_inventory_and_order_totals(self):
  from unittest.mock import patch
  import copy
  d={"v":1,"id":"C"*16,"name":"Test Shop","serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[]}
  f={"format":"Tallymint-2","user":"audit-shop","data":d}
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   r=self.call("/api/register","POST",{"user":"audit-shop","password":"CorrectHorseBattery1!","email":"audit@example.com","file":f})
   self.assertEqual(r["status"].split()[0],"201");ck=r["headers"]["Set-Cookie"].split(";",1)[0]
   import re
   self.call("/api/auth/verify/confirm","POST",{"token":re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)})
   def put(data,rev):return self.call("/api/shop","PUT",{"file":dict(f,data=data),"revision":rev,"operation_id":str(uuid.uuid4())},ck)
   item={"id":"SKU1","sku":"BAG-1","name":"Bag","color":"White","size":"M","price":12000,"cost":4000,"stock":2,"low":1,"img":""}
   good=copy.deepcopy(d);good["items"]=[item];self.assertEqual(put(good,1)["status"].split()[0],"200")
   bad=copy.deepcopy(good);bad["items"][0]["stock"]=-1;self.assertEqual(put(bad,2)["status"].split()[0],"400")
   bad=copy.deepcopy(good);bad["items"][0]["img"]="/api/images/other/"+"a"*64;self.assertEqual(put(bad,2)["status"].split()[0],"400")
   bad=copy.deepcopy(good);bad["items"][0]["__proto__"]={};self.assertEqual(put(bad,2)["status"].split()[0],"400")
   line={"id":"SKU1","sku":"BAG-1","name":"Bag","color":"White","size":"M","price":12000,"cost":4000,"qty":3}
   bad=copy.deepcopy(good);bad["serial"]=1;bad["orders"]=[{"id":"ORDER1","number":"TM-00001","at":app.now()*1000,"until":(app.now()+3600)*1000,"customer":"test","ship":"自取","method":"現金","tracking":"","address":None,"fee":0,"total":36000,"state":"hold","lines":[line]}]
   self.assertEqual(put(bad,2)["status"].split()[0],"400")
   bad["orders"][0]["lines"][0]["qty"]=1;self.assertEqual(put(bad,2)["status"].split()[0],"400")
   bad["orders"][0]["total"]=12000;self.assertEqual(put(bad,2)["status"].split()[0],"200")
   stale=copy.deepcopy(good);self.assertEqual(put(stale,3)["status"].split()[0],"413")
   self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["revision"],3)
 def test_managed_migration_preserves_legacy_data(self):
  from unittest.mock import patch
  from cryptography.hazmat.primitives.ciphers.aead import AESGCM
  import hashlib
  user="legacy";pw="CorrectHorseBattery1!";salt=b"a"*16;iv=b"b"*12
  d={"v":1,"id":"B"*16,"name":"Old Shop","serial":0,"items":[],"orders":[],"money":[],"methods":[],"pre":[],"moves":[]}
  blob=AESGCM(hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,600000,dklen=32)).encrypt(iv,json.dumps(d).encode(),user.encode())
  f={"format":"Tallymint-1","user":user,"salt":base64.b64encode(salt).decode(),"iv":base64.b64encode(iv).decode(),"blob":base64.b64encode(blob).decode()}
  r=self.call("/api/register","POST",{"user":user,"password":pw,"email":"legacy@example.com","file":f})
  self.assertEqual(r["status"].split()[0],"201");ck=r["headers"]["Set-Cookie"].split(";",1)[0]
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   import re
   self.assertEqual(self.call("/api/auth/verify/request","POST",{"force":True},ck)["status"].split()[0],"200")
   token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)
   self.assertEqual(self.call("/api/auth/verify/confirm","POST",{"token":token})["status"].split()[0],"200")
   bad=self.call("/api/auth/migrate","POST",{"password":pw,"revision":2},ck);self.assertEqual(bad["status"].split()[0],"409")
   self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["file"],f)
   ok=self.call("/api/auth/migrate","POST",{"password":pw,"revision":1},ck);self.assertEqual(ok["status"].split()[0],"200");self.assertEqual(ok["json"]["file"]["data"],d)
   self.assertEqual(self.call("/api/shop",cookie=ck)["json"]["revision"],2)
 def test_admin_cookie_login_logout_and_rotation(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"admin-secret-test"}):
   self.assertEqual(self.call("/api/admin/login","POST",{"password":"wrong"})["status"].split()[0],"403")
   self.assertEqual(self.call("/api/admin/shops")["status"].split()[0],"403")
   r=self.call("/api/admin/login","POST",{"password":"admin-secret-test"});self.assertEqual(r["status"].split()[0],"200")
   h=r["headers"]["Set-Cookie"];self.assertIn("HttpOnly",h);self.assertIn("Secure",h);self.assertIn("SameSite=Strict",h);ck=h.split(";",1)[0]
   self.assertEqual(self.call("/api/admin/shops",cookie=ck)["status"].split()[0],"200")
   with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"rotated"}):
    self.assertEqual(self.call("/api/admin/shops",cookie=ck)["status"].split()[0],"403")
   self.assertEqual(self.call("/api/admin/logout","POST",{},ck)["status"].split()[0],"200")
   self.assertEqual(self.call("/api/admin/shops",cookie=ck)["status"].split()[0],"403")
 def test_admin_password_persists_and_disables_bootstrap(self):
  from unittest.mock import patch
  self.register();merchant=self.cookie
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"bootstrap-test"}):
   def login(pw,ip="127.0.0.1"):return self.call("/api/admin/login","POST",{"password":pw},headers={"REMOTE_ADDR":ip})
   a=login("bootstrap-test")["headers"]["Set-Cookie"].split(";",1)[0]
   b=login("bootstrap-test")["headers"]["Set-Cookie"].split(";",1)[0]
   route="/api/admin/password";body={"current_password":"bootstrap-test","new_password":"NewAdminLongPass!123"}
   self.assertEqual(self.call(route,"POST",body,headers={"HTTP_AUTHORIZATION":"Bearer bootstrap-test"})["status"].split()[0],"403")
   self.assertEqual(self.call(route,"POST",dict(body,new_password="short"),a)["status"].split()[0],"400")
   self.assertEqual(self.call(route,"POST",dict(body,current_password="wrong"),a)["status"].split()[0],"400")
   self.assertEqual(self.call(route,"POST",body,a,headers={"HTTP_ORIGIN":"https://evil.example"})["status"].split()[0],"403")
   self.assertEqual(self.call(route,"POST",body,a)["status"].split()[0],"200")
   for ck in (a,b):self.assertEqual(self.call("/api/admin/shops",cookie=ck)["status"].split()[0],"403")
   self.assertEqual(login("bootstrap-test")["status"].split()[0],"403")
   self.assertEqual(self.call("/api/admin/shops",headers={"HTTP_AUTHORIZATION":"Bearer bootstrap-test"})["status"].split()[0],"403")
   self.assertEqual(self.call("/api/shop",cookie=merchant)["status"].split()[0],"200")
   app.init()
   with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"new-process-bootstrap"}):
    self.assertEqual(login("new-process-bootstrap","127.0.0.2")["status"].split()[0],"403")
    new=login(body["new_password"],"127.0.0.2");self.assertEqual(new["status"].split()[0],"200")
    ck=new["headers"]["Set-Cookie"].split(";",1)[0]
    self.assertTrue(self.call("/api/admin/security",cookie=ck)["json"]["password_configured"])
    with app.db() as c:
     row=app.admin_credential(c);self.assertNotEqual(row["pw"],body["new_password"]);self.assertEqual(len(row["salt"]),32)
     self.assertIsNotNone(c.execute("SELECT 1 FROM admin_audit WHERE action='admin.password.change'").fetchone())
    app.reset_admin_password("OfflineRecoveryPass!456")
    self.assertEqual(self.call("/api/admin/shops",cookie=ck)["status"].split()[0],"403")
    self.assertEqual(login("OfflineRecoveryPass!456","127.0.0.3")["status"].split()[0],"200")
 def test_session_metadata_and_no_cross_tenant_read(self):
  self.assertEqual(self.call("/api/auth/session")["status"].split()[0],"401")
  self.register("first");first=self.cookie
  self.register("second");second=self.cookie
  info=self.call("/api/auth/session",cookie=first)
  self.assertEqual(info["json"]["user"],"first")
  self.assertNotIn("file",info["json"]);self.assertNotIn("pw",info["json"])
  self.assertEqual(self.call("/api/shop",cookie=second)["json"]["file"]["user"],"second")
  self.assertEqual(self.call("/api/shop","PUT",{"file":self.makefile("first"),"revision":1,"operation_id":str(uuid.uuid4())},second)["status"].split()[0],"400")
  self.assertEqual(self.call("/api/shop",cookie=first)["json"]["revision"],1)
 def test_origin_guard_rejects_missing_and_cross_site_origin(self):
  for origin in ("","https://other.example","http://test.example","https://test.example:8000"):
   r=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"},headers={"HTTP_ORIGIN":origin})
   self.assertEqual(r["status"].split()[0],"403")
   self.assertEqual(r["json"]["error"],"來源驗證失敗")
  self.register()
 def test_plain_http_dev_allows_lan_alias_only_when_enabled(self):
  from unittest.mock import patch
  body={"user":"merchant","password":"CorrectHorseBattery1!"}
  with patch.object(app,"INSECURE_HTTP",True):
   for origin in ("http://127.0.0.1:8000","http://localhost:8000"):
    r=self.call("/api/login","POST",body,headers={"HTTP_ORIGIN":origin})
    self.assertNotEqual(r["status"].split()[0],"403")
   r=self.call("/api/login","POST",body,headers={"HTTP_ORIGIN":"http://192.168.1.30:8000"})
   self.assertEqual(r["status"].split()[0],"403")
   with patch.object(app,"ALLOWED_ORIGINS",frozenset({*app.ALLOWED_ORIGINS,"http://192.168.1.30:8000"})):
    r=self.call("/api/login","POST",body,headers={"HTTP_ORIGIN":"http://192.168.1.30:8000"})
    self.assertNotEqual(r["status"].split()[0],"403")
 def test_exact_origin_allowlist_accepts_public_and_loopback_defaults(self):
  body={"user":"merchant","password":"CorrectHorseBattery1!"}
  for origin in ("https://tallymint.shop","http://tallymint.shop","https://tallymint.shop:8443",
                 "https://localhost","http://localhost:5555","https://localhost:5556",
                 "http://127.0.0.1:80","https://127.0.0.1:4443"):
   r=self.call("/api/login","POST",body,headers={"HTTP_ORIGIN":origin})
   self.assertNotEqual(r["status"].split()[0],"403",origin)
  for origin in ("https://tallymint.shop.evil.example","http://localhost.evil.example:5555",
                 "http://127.0.0.1.evil.example:5555","http://localhost:65536",
                 "http://localhost:0","https://127.0.0.2","http://tallymint.shop/path",
                 "http://user@localhost:5555"):
   r=self.call("/api/login","POST",body,headers={"HTTP_ORIGIN":origin})
   self.assertEqual(r["status"].split()[0],"403",origin)
 def test_account_action_rate_limit_defaults_to_ten_per_account_and_action(self):
  from unittest.mock import patch
  self.register()
  with patch.dict(os.environ,{"TALLY_ACCOUNT_ACTION_LIMIT":"10"}):
   for _ in range(10):
    r=self.call("/api/auth/sessions/revoke","POST",{},self.cookie)
    self.assertEqual(r["status"].split()[0],"400")
   limited=self.call("/api/auth/sessions/revoke","POST",{},self.cookie)
   self.assertEqual(limited["status"].split()[0],"429")
   other=self.call("/api/auth/password/change","POST",{},self.cookie)
   self.assertNotEqual(other["status"].split()[0],"429")
 def test_login_action_rate_limit_is_ten_for_the_account(self):
  from unittest.mock import patch
  self.register()
  with patch.dict(os.environ,{"TALLY_ACCOUNT_ACTION_LIMIT":"10"}):
   for _ in range(10):
    r=self.call("/api/login","POST",{"user":"merchant","password":"WrongPassword123!"})
    self.assertEqual(r["status"].split()[0],"401")
   limited=self.call("/api/login","POST",{"user":"merchant","password":"WrongPassword123!"})
   self.assertEqual(limited["status"].split()[0],"429")
 def test_landing_and_app_routes(self):
  landing=self.call("/");self.assertEqual(landing["status"].split()[0],"200");self.assertIn(b'/login',landing["body"])
  login=self.call("/login");self.assertEqual(login["status"].split()[0],"200");self.assertIn(b'id="login-form"',login["body"]);self.assertNotIn(b'legacy-panel',login["body"]);self.assertNotIn(b'/app#login',login["body"])
  register=self.call("/register");self.assertEqual(register["status"].split()[0],"200");self.assertIn(b'id="register-form"',register["body"])
  client=self.call("/app");self.assertEqual(client["status"].split()[0],"200");self.assertIn(b'<dialog>',client["body"])
  workspace=self.call("/shop/123studio");self.assertEqual(workspace["status"].split()[0],"200")
  demo=self.call("/demo");self.assertEqual(demo["status"].split()[0],"200");self.assertIn(b"<dialog>",demo["body"])
  track=self.call("/track");self.assertEqual(track["status"].split()[0],"200");self.assertIn(b'noindex,nofollow',track["body"]);self.assertIn(b'no-referrer',track["body"])
 def test_public_order_projection_atomic_and_revocable(self):
  self.register();token="a"*64
  row={"token":token,"expires":app.now()+86400,"order":"TM-00001","shop":"Demo","state":"hold","until":app.now()+3600,"ship":"自取","total":100,"tracking":"","lines":[{"name":"Mug","color":"red","size":"M","qty":1,"price":100}]}
  def save(rev,rows):return self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":rev,"operation_id":str(uuid.uuid4()),"public_orders":rows},self.cookie)
  self.assertEqual(save(1,[row])["status"].split()[0],"200")
  public=self.call("/api/public/order","POST",{"token":token});self.assertEqual(public["status"].split()[0],"200");self.assertNotIn("token",public["json"]);self.assertEqual(public["headers"]["Cache-Control"],"no-store")
  self.assertEqual(save(1,[])["status"].split()[0],"409")
  bad=dict(row,customer="private");self.assertEqual(save(2,[bad])["status"].split()[0],"400")
  self.assertEqual(save(2,[dict(row,order="TM-00002")])["status"].split()[0],"409")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],2)
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["json"]["order"],"TM-00001")
  row["state"]="sent";row["tracking"]="SF123";self.assertEqual(save(2,[row])["status"].split()[0],"200")
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["json"]["tracking"],"SF123")
  self.assertEqual(save(3,[])["status"].split()[0],"200")
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["status"].split()[0],"404")
 def test_register_login_and_shared_shop(self):
  self.register();r=self.call("/api/shop",cookie=self.cookie);self.assertEqual(r["json"]["revision"],1)
  login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"});self.assertEqual(login["status"].split()[0],"200")
  cookie2=login["headers"]["Set-Cookie"].split(";",1)[0];other_device=self.call("/api/shop",cookie=cookie2);self.assertEqual(other_device["json"]["file"],r["json"]["file"])
 def test_compare_and_swap_and_idempotency(self):
  self.register();f=self.makefile("merchant");f["iv"]=base64.b64encode(b"d"*12).decode();op=str(uuid.uuid4())
  a=self.call("/api/shop","PUT",{"file":f,"revision":1,"operation_id":op},self.cookie);self.assertEqual(a["status"].split()[0],"200")
  dup=self.call("/api/shop","PUT",{"file":f,"revision":1,"operation_id":op},self.cookie);self.assertTrue(dup["json"]["duplicate"])
  login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"});cookie2=login["headers"]["Set-Cookie"].split(";",1)[0]
  stale=self.call("/api/shop","PUT",{"file":f,"revision":1,"operation_id":str(uuid.uuid4())},cookie2);self.assertEqual(stale["status"].split()[0],"409")
 def test_idempotency_receipt_never_advances_stale_client(self):
  self.register()
  first=self.makefile("merchant");first["iv"]=base64.b64encode(b"d"*12).decode()
  second=self.makefile("merchant");second["iv"]=base64.b64encode(b"e"*12).decode()
  original={"file":first,"revision":1,"operation_id":str(uuid.uuid4()),"public_orders":[]}
  self.assertEqual(self.call("/api/shop","PUT",original,self.cookie)["json"]["revision"],2)
  self.assertEqual(self.call("/api/shop","PUT",{"file":second,"revision":2,"operation_id":str(uuid.uuid4())},self.cookie)["json"]["revision"],3)
  duplicate=self.call("/api/shop","PUT",original,self.cookie)["json"];self.assertEqual((duplicate["ok"],duplicate["revision"],duplicate["duplicate"]),(True,2,True));self.assertIsInstance(duplicate["server_time"],int)
  self.assertEqual(self.call("/api/shop","PUT",dict(original,file=second),self.cookie)["status"].split()[0],"409")
  self.assertEqual(self.call("/api/shop","PUT",dict(original,public_orders=[{}]),self.cookie)["status"].split()[0],"409")
  stale=self.call("/api/shop","PUT",{"file":first,"revision":2,"operation_id":str(uuid.uuid4())},self.cookie)
  self.assertEqual(stale["status"].split()[0],"409")
  latest=self.call("/api/shop",cookie=self.cookie)["json"]
  self.assertEqual(latest["revision"],3);self.assertEqual(latest["file"],second)
 def test_independent_return_api_receipt_and_quantity_cap(self):
  from unittest.mock import patch
  from copy import deepcopy
  from concurrent.futures import ThreadPoolExecutor
  from threading import Barrier
  import re
  user="return-shop";pw="CorrectHorseBattery1!"
  data=dict(v=1,id="A"*16,name="Returns",serial=0,items=[],orders=[],money=[],methods=[],pre=[],moves=[])
  doc=dict(format="Tallymint-2",user=user,data=data)
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   reg=self.call("/api/register","POST",dict(user=user,password=pw,email="return@example.com",file=doc))
   cookie=reg["headers"]["Set-Cookie"].split(";",1)[0]
   self.call("/api/auth/verify/confirm","POST",dict(token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)))
   second=self.call("/api/login","POST",dict(user=user,password=pw))["headers"]["Set-Cookie"].split(";",1)[0]
   item=dict(id="A",sku="A-1",name="Bag",color="Black",size="M",price=100,cost=0)
   data["items"]=[dict(item,stock=3,low=0)]
   def body(d,rev):return dict(file=dict(doc,data=d),revision=rev,operation_id=str(uuid.uuid4()))
   def put(d,rev):return self.call("/api/shop","PUT",body(d,rev),cookie)
   self.assertEqual(put(data,1)["json"]["revision"],2)
   t=app.now()*1000
   data["serial"]=1;data["orders"]=[dict(id="O",number="TM-00001",kind="direct",state="sent",at=t,until=0,customer="synthetic",ship="自取",address=None,fee=0,total=300,tracking="",method="現金",lines=[dict(item,qty=3)])]
   data["money"]=[dict(id="M",order="O",amount=300,note="訂單收款 TM-00001",method="現金",date="2026-12-14")]
   data["items"][0]["stock"]=0
   data["moves"]=[dict(itemId="A",sku="A-1",at=t,delta=-3,after=0,reason="交付 TM-00001")]
   self.assertEqual(put(data,2)["json"]["revision"],3)
   data["orders"][0]["state"]="refunded";data["money"].insert(0,dict(data["money"][0],id="R",amount=-300,note="全額退款 TM-00001"))
   self.assertEqual(put(data,3)["json"]["revision"],4)
   def returned(d,qty):
    x=deepcopy(d);x["items"][0]["stock"]+=qty;x["moves"].insert(0,dict(itemId="A",sku="A-1",at=t,delta=qty,after=x["items"][0]["stock"],reason="退貨 O"));return x
   one=returned(data,1);first=body(one,4)
   self.assertEqual(self.call("/api/shop","PUT",first,cookie)["json"]["revision"],5)
   self.assertTrue(self.call("/api/shop","PUT",first,cookie)["json"]["duplicate"])
   self.assertEqual(put(returned(one,3),5)["status"].split()[0],"400")
   # Two devices attempt to return the remaining two units from the same revision.
   both=returned(one,2);bodies=[body(both,5),body(both,5)];barrier=Barrier(2)
   def submit(i):
    barrier.wait(timeout=10);return self.call("/api/shop","PUT",bodies[i],[cookie,second][i])
   with ThreadPoolExecutor(max_workers=2) as executor:results=list(executor.map(submit,range(2)))
   self.assertEqual(sorted(x["status"].split()[0] for x in results),["200","409"])
   latest=self.call("/api/shop",cookie=cookie)["json"];self.assertEqual(latest["revision"],6)
   # The server adds immutable attribution; all original business fields must match.
   stored=latest["file"]["data"]
   actor=stored["orders"][0]["merchantActorV1"]
   self.assertEqual(actor["name"],user)
   expected=deepcopy(both)
   for key in ("orders","money","moves"):
    for row in expected[key]:row["merchantActorV1"]=actor
   self.assertEqual(stored,expected)
   self.assertEqual(put(returned(both,1),6)["status"].split()[0],"400")
   self.assertEqual(self.call("/api/shop",cookie=cookie)["json"]["file"]["data"],expected)

 def test_reservation_expiry_read_write_and_idle_sweep(self):
  from unittest.mock import patch
  from copy import deepcopy
  import re
  user="expiry-shop";pw="CorrectHorseBattery1!"
  data=dict(v=1,id="A"*16,name="Expiry",serial=0,items=[],orders=[],money=[],methods=[],pre=[],moves=[])
  doc=dict(format="Tallymint-2",user=user,data=data)
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   reg=self.call("/api/register","POST",dict(user=user,password=pw,email="expiry@example.com",file=doc))
   cookie=reg["headers"]["Set-Cookie"].split(";",1)[0]
   self.call("/api/auth/verify/confirm","POST",dict(token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)))
   item=dict(id="A",sku="A-1",name="Bag",color="Black",size="M",price=100,cost=0)
   data["items"]=[dict(item,stock=3,low=0)]
   def put(d,rev):
    return self.call("/api/shop","PUT",dict(file=dict(doc,data=d),revision=rev,operation_id=str(uuid.uuid4())),cookie)
   self.assertEqual(put(data,1)["json"]["revision"],2)
   base=app.now()
   def hold(key,number,deadline,token):
    return dict(id=key,number=number,kind="reservation",state="hold",at=base*1000,until=deadline*1000,customer="synthetic",ship="自取",address=None,fee=0,total=100,tracking="",method="現金",lines=[dict(item,qty=1)],portal=dict(token=token,expires=(base+3600)*1000))
   # Invalid new holds must not consume a revision, reserve stock or add cash.
   for invalid in (hold("BAD","TM-00001",base+720*3600+1,"c"*64),
                   dict(hold("BAD","TM-00001",base+7200,"c"*64),at=(base+3600)*1000)):
    rejected=deepcopy(data);rejected["serial"]=1;rejected["orders"]=[invalid]
    self.assertEqual(put(rejected,2)["status"].split()[0],"400")
    unchanged=self.call("/api/shop",cookie=cookie)["json"]
    self.assertEqual(unchanged["revision"],2)
    self.assertEqual(unchanged["file"]["data"],data)
   data["serial"]=1;data["orders"]=[hold("ONE","TM-00001",base+60,"a"*64)]
   self.assertEqual(put(data,2)["json"]["revision"],3)
   before=self.call("/api/shop",cookie=cookie)["json"]
   self.assertEqual(before["file"]["data"]["orders"][0]["state"],"hold")
   self.assertEqual(before["file"]["data"]["items"][0]["stock"],3)
   self.assertEqual(before["file"]["data"]["money"],[])
   reassigned=deepcopy(data);reassigned["serial"]=2
   reassigned["orders"][0].pop("portal")
   reassigned["orders"].insert(0,hold("TWO","TM-00002",base+120,"a"*64))
   self.assertEqual(put(reassigned,3)["status"].split()[0],"400")
   self.assertEqual(self.call("/api/shop",cookie=cookie)["json"]["revision"],3)
   self.assertEqual(self.call("/api/public/order","POST",{"token":"a"*64})["json"]["order"],"TM-00001")
   with patch.object(app,"now",return_value=base+60):
    # Public tracking alone materializes the expiry; no merchant session needed.
    self.assertEqual(self.call("/api/public/order","POST",dict(token="a"*64))["json"]["state"],"expired")
    expired=self.call("/api/shop",cookie=cookie)["json"]
    self.assertEqual(expired["revision"],4);self.assertEqual(expired["file"]["data"]["orders"][0]["state"],"expired")
    self.assertEqual(expired["file"]["data"]["items"][0]["stock"],3)
    self.assertEqual(expired["file"]["data"]["money"],[])
    self.assertEqual(put(before["file"]["data"],3)["status"].split()[0],"409")
    next_data=deepcopy(expired["file"]["data"]);next_data["serial"]=2;next_data["orders"].insert(0,hold("TWO","TM-00002",base+120,"b"*64))
    self.assertEqual(put(next_data,4)["json"]["revision"],5)
   with patch.object(app,"now",return_value=base+120):
    # Separate worker expires even without a customer or employee read.
    self.assertEqual(app.expire_due_shops(),1)
    self.assertEqual(app.expire_due_shops(),0)
    with app.db() as c:
     row=c.execute("SELECT document,revision FROM shops WHERE user=?",(user,)).fetchone()
     persisted=json.loads(row["document"])["data"]
    self.assertEqual(row["revision"],6);self.assertTrue(all(o["state"]=="expired" for o in persisted["orders"]))
    self.assertEqual(persisted["items"][0]["stock"],3);self.assertEqual(persisted["money"],[])
    self.assertEqual(self.call("/api/public/order","POST",dict(token="b"*64))["json"]["state"],"expired")
   # A deadline crossed immediately before PUT cannot be converted or paid.
   with patch.object(app,"now",return_value=base+121):
    next_data=deepcopy(persisted);next_data["serial"]=3;next_data["orders"].insert(0,hold("THREE","TM-00003",base+180,"c"*64))
    self.assertEqual(put(next_data,6)["json"]["revision"],7)
   with patch.object(app,"now",return_value=base+180):
    converted=deepcopy(next_data);converted["orders"][0]["state"]="unpaid"
    conflict=put(converted,7)
    self.assertEqual(conflict["status"].split()[0],"409");self.assertEqual(conflict["json"]["file"]["data"]["orders"][0]["state"],"expired")
    self.assertEqual(self.call("/api/shop",cookie=cookie)["json"]["revision"],8)

 def test_managed_simultaneous_direct_paid_and_hold_last_unit(self):
  from concurrent.futures import ThreadPoolExecutor
  from threading import Barrier
  from unittest.mock import patch
  from copy import deepcopy
  import re
  user="race-shop";pw="CorrectHorseBattery1!"
  data=dict(v=1,id="A"*16,name="Race",serial=0,items=[],orders=[],money=[],methods=[],pre=[],moves=[])
  doc=dict(format="Tallymint-2",user=user,data=data)
  with patch.dict(os.environ,{"TALLY_ACCOUNT_V2":"1"}),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   reg=self.call("/api/register","POST",dict(user=user,password=pw,email="race@example.com",file=doc))
   self.assertEqual(reg["status"].split()[0],"201")
   cookie=reg["headers"]["Set-Cookie"].split(";",1)[0]
   self.call("/api/auth/verify/confirm","POST",dict(token=re.search(r"verify=([A-Za-z0-9_-]+)",mail.call_args.args[2]).group(1)))
   second=self.call("/api/login","POST",dict(user=user,password=pw))["headers"]["Set-Cookie"].split(";",1)[0]
   item=dict(id="A",sku="A-1",name="Bag",color="Black",size="M",price=100,cost=0)
   data["items"]=[dict(item,stock=1,low=0)]
   self.assertEqual(self.call("/api/shop","PUT",dict(file=doc,revision=1,operation_id=str(uuid.uuid4())),cookie)["json"]["revision"],2)
   t=app.now()*1000
   def body(direct):
    d=deepcopy(data);d["serial"]=1
    d["orders"]=[dict(id="DIRECT" if direct else "HOLD",number="TM-00001",kind="direct" if direct else "reservation",state="paid" if direct else "hold",at=t,until=0 if direct else t+3600000,customer="synthetic",ship="自取",address=None,fee=0,total=100,tracking="",method="現金",lines=[dict(item,qty=1)])]
    if direct:d["money"]=[dict(id="M",order="DIRECT",amount=100,note="訂單收款 TM-00001",method="現金",date="2026-12-14")]
    return dict(file=dict(doc,data=d),revision=2,operation_id=str(uuid.uuid4()))
   bodies=[body(True),body(False)];barrier=Barrier(2)
   def submit(i):
    barrier.wait(timeout=10)
    return self.call("/api/shop","PUT",bodies[i],[cookie,second][i])
   with ThreadPoolExecutor(max_workers=2) as executor:results=list(executor.map(submit,range(2)))
   self.assertEqual(sorted(x["status"].split()[0] for x in results),["200","409"])
   winner=next(i for i,x in enumerate(results) if x["status"].startswith("200"))
   committed=self.call("/api/shop",cookie=cookie)["json"]
   self.assertEqual(committed["revision"],3)
   self.assertEqual(len(committed["file"]["data"]["orders"]),1)
   self.assertEqual(len(committed["file"]["data"]["money"]),int(winner==0))
   self.assertTrue(self.call("/api/shop","PUT",bodies[winner],cookie)["json"]["duplicate"])
   loser=1-winner
   def receipt(index,abandon=False):
    return self.call("/api/shop/reconcile","POST",dict(operation_id=bodies[index]["operation_id"],abandon=abandon),second)["json"]
   self.assertEqual(receipt(winner),{"state":"committed","revision":3})
   self.assertEqual(receipt(loser),{"state":"unknown","revision":None})
   # Rebasing the losing order onto the fresh revision must not permit overselling.
   rebased=deepcopy(committed["file"]);next_data=rebased["data"]
   losing_data=bodies[loser]["file"]["data"];new_order=deepcopy(losing_data["orders"][0])
   new_order["number"]="TM-00002"
   next_data["serial"]=2;next_data["orders"].insert(0,new_order)
   next_data["money"]+=deepcopy(losing_data["money"])
   retry=dict(file=rebased,revision=3,operation_id=bodies[loser]["operation_id"])
   self.assertEqual(self.call("/api/shop","PUT",retry,second)["status"].split()[0],"400")
   self.assertEqual(receipt(loser,True),{"state":"abandoned","revision":None})
   self.assertEqual(self.call("/api/shop","PUT",bodies[loser],cookie)["status"].split()[0],"409")
   now=self.call("/api/shop",cookie=cookie)["json"];now.pop("server_time",None);committed.pop("server_time",None);self.assertEqual(now,committed)

 def test_other_device_can_discover_and_resolve_original_write(self):
  if app.postgres_runtime.configured():self.skipTest("Shared write intent registry is SQLite-only")
  self.register()
  first_cookie=self.cookie
  second=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})
  second_cookie=second["headers"]["Set-Cookie"].split(";",1)[0]
  self.register("another")
  other_cookie=self.cookie
  op=str(uuid.uuid4())
  route="/api/shop/intents"
  def action(action,operation,cookie):
   return self.call(route,"POST",dict(operation_id=operation,action=action),cookie)
  self.assertEqual(action("begin",op,first_cookie)["status"],"200 OK")
  self.assertIsNone(self.call(route,cookie=other_cookie)["json"]["pending"])
  self.assertEqual(self.call(route,cookie=second_cookie)["json"]["pending"]["operation_id"],op)
  self.assertEqual(action("acknowledge",op,second_cookie)["status"],"409 Conflict")
  payload=dict(file=self.makefile("merchant"),revision=1,operation_id=op)
  competing=dict(payload,operation_id=str(uuid.uuid4()))
  self.assertEqual(self.call("/api/shop","PUT",competing,second_cookie)["status"],"409 Conflict")
  self.assertEqual(self.call("/api/shop","PUT",payload,first_cookie)["json"]["revision"],2)
  app.init()
  with app.db() as c:c.execute("DELETE FROM operations WHERE user='merchant'")
  recovered=self.call("/api/shop/reconcile","POST",dict(operation_id=op,abandon=True),second_cookie)
  self.assertEqual(recovered["json"],dict(state="committed",revision=2))
  self.assertEqual(action("acknowledge",op,second_cookie)["status"],"200 OK")
  delayed=str(uuid.uuid4())
  self.assertEqual(action("begin",delayed,first_cookie)["status"],"200 OK")
  stopped=self.call("/api/shop/reconcile","POST",dict(operation_id=delayed,abandon=True),second_cookie)
  self.assertEqual(stopped["json"]["state"],"abandoned")
  self.assertEqual(action("acknowledge",delayed,second_cookie)["status"],"200 OK")
  self.assertEqual(self.call("/api/shop","PUT",dict(payload,revision=2,operation_id=delayed),first_cookie)["status"],"409 Conflict")
  self.assertIsNone(self.call(route,cookie=second_cookie)["json"]["pending"])

 def test_reconcile_receipt_and_abandon_fences_delayed_write(self):
  self.register()
  first={"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())}
  def reconcile(op,abandon=False):
   return self.call("/api/shop/reconcile","POST",{"operation_id":op,"abandon":abandon},self.cookie)
  self.assertEqual(reconcile(first["operation_id"])["json"]["state"],"unknown")
  self.assertEqual(self.call("/api/shop","PUT",first,self.cookie)["json"]["revision"],2)
  self.assertEqual(reconcile(first["operation_id"],True)["json"],{"state":"committed","revision":2})
  delayed=dict(first,revision=2,operation_id=str(uuid.uuid4()))
  self.assertEqual(reconcile(delayed["operation_id"],True)["json"]["state"],"abandoned")
  self.assertEqual(self.call("/api/shop","PUT",delayed,self.cookie)["status"].split()[0],"409")
  self.assertEqual(reconcile(delayed["operation_id"])["json"]["state"],"abandoned")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],2)
  self.assertEqual(self.call("/api/shop/reconcile","POST",{"operation_id":first["operation_id"],"abandon":False})["status"].split()[0],"401")

 def test_legacy_operation_migration_fails_closed(self):
  self.register();op=str(uuid.uuid4())
  with app.db() as c:
   c.execute("DROP TABLE operations")
   c.execute("CREATE TABLE operations(user TEXT NOT NULL,op_id TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user,op_id))")
   c.execute("INSERT INTO operations VALUES(?,?,?)",("merchant",op,app.now()))
  app.init();app.init()
  result=self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":1,"operation_id":op},self.cookie)
  self.assertEqual(result["status"].split()[0],"409")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
 def test_json_boundary_rejects_ambiguous_or_excessive_payloads(self):
  self.register()
  # Keep all required sync fields valid so an unrelated validation failure
  # cannot hide an unsafe JSON parser.
  normal=json.dumps({"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())}).encode()
  extras=(b'"x":1,"x":2',b'"nested":{"x":1,"x":2}',b'"x":NaN',b'"x":Infinity',b'"x":-Infinity',b'"x":1e999',b'"x":'+b'['*65+b'0'+b']'*65,b'"x":'+b'['*2000+b'0'+b']'*2000)
  invalid=[normal[:-1]+b','+extra+b'}' for extra in extras]+[b'[]']
  for raw in invalid:
   with self.subTest(raw=raw[-80:]):
    self.assertEqual(self.call("/api/shop","PUT",cookie=self.cookie,raw=raw)["status"].split()[0],"400")
    self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
  self.assertEqual(self.call("/api/shop","PUT",cookie=self.cookie,raw=normal,headers={"CONTENT_LENGTH":str(len(normal)+1)})["status"].split()[0],"400")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
  ok=self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())},self.cookie)
  self.assertEqual(ok["status"].split()[0],"200")
 def test_invalid_sync_revision_and_operation_id(self):
  self.register()
  for rev,op in ((True,str(uuid.uuid4())),(0,str(uuid.uuid4())),(1,"-"*36)):
   self.assertEqual(self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":rev,"operation_id":op},self.cookie)["status"].split()[0],"400")
 def test_revoked_session_cannot_commit_after_initial_auth(self):
  from unittest.mock import patch
  self.register();original=app.auth;calls=[]
  def revoke_after_auth(c,e):
   row,token=original(c,e);calls.append(1)
   if len(calls)==1:c.execute("DELETE FROM sessions WHERE hash=?",(app.digest(token),))
   return row,token
  with patch("app.auth",side_effect=revoke_after_auth):
   result=self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())},self.cookie)
  self.assertEqual(result["status"].split()[0],"401")
  with app.db() as c:self.assertEqual(c.execute("SELECT revision FROM shops WHERE user='merchant'").fetchone()[0],1)
 def test_session_management_is_tenant_scoped_and_revokes(self):
  self.register();current=self.cookie
  login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"},headers={"HTTP_USER_AGENT":"Mozilla/5.0 (iPhone) Safari/605.1"})
  other=login["headers"]["Set-Cookie"].split(";",1)[0]
  self.register("different");foreign=self.cookie
  mine=self.call("/api/auth/sessions",cookie=current)["json"]["sessions"]
  self.assertEqual(len(mine),2);self.assertEqual(sum(x["current"] for x in mine),1)
  target=next(x for x in mine if not x["current"]);self.assertEqual(target["device"],"iPhone · Safari")
  self.assertEqual(set(target),{"id","created","expires","device","current"})
  foreign_id=self.call("/api/auth/sessions",cookie=foreign)["json"]["sessions"][0]["id"]
  self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"id":foreign_id},current)["status"].split()[0],"404")
  own=next(x for x in mine if x["current"])
  self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"id":own["id"]},current)["status"].split()[0],"404")
  self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"id":target["id"]},current)["json"]["revoked"],1)
  self.assertEqual(self.call("/api/shop",cookie=other)["status"].split()[0],"401")
  self.assertEqual(self.call("/api/shop",cookie=foreign)["status"].split()[0],"200")
  self.assertEqual(self.call("/api/shop",cookie=current)["status"].split()[0],"200")
 def test_session_revoke_all_and_legacy_migration(self):
  self.register();current=self.cookie
  with app.db() as c:
   c.execute("DROP TABLE sessions")
   c.execute("CREATE TABLE sessions(hash TEXT PRIMARY KEY,user TEXT NOT NULL REFERENCES shops(user),expires INTEGER NOT NULL)")
   token=current.split("=",1)[1]
   c.execute("INSERT INTO sessions VALUES(?,?,?)",(app.digest(token),"merchant",app.now()+1000))
  app.init();app.init()
  self.assertEqual(self.call("/api/auth/sessions",cookie=current)["json"]["sessions"][0]["device"],"舊版登入")
  login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})
  other=login["headers"]["Set-Cookie"].split(";",1)[0]
  self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"all_others":True},current,{"HTTP_ORIGIN":"https://evil.example"})["status"].split()[0],"403")
  self.assertEqual(self.call("/api/auth/sessions/revoke","POST",{"all_others":True},current)["json"]["revoked"],1)
  self.assertEqual(self.call("/api/shop",cookie=other)["status"].split()[0],"401")
  self.assertEqual(self.call("/api/shop",cookie=current)["status"].split()[0],"200")
 def test_server_document_quota_and_non_destructive_downgrade(self):
  from unittest.mock import patch
  self.register()
  def write(size,rev):
   f=self.makefile("merchant");f["blob"]=base64.b64encode(b"x"*size).decode()
   return self.call("/api/shop","PUT",{"file":f,"revision":rev,"operation_id":str(uuid.uuid4())},self.cookie)
  with patch.dict(app.DOCUMENT_LIMITS,{"trial":100,"free":100,"pro":400,"max":200}):
   self.assertEqual(self.call("/api/entitlement",cookie=self.cookie)["json"]["document_storage"],{"encoded_bytes":88,"limit_bytes":100})
   self.assertEqual(write(100,1)["status"].split()[0],"413")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
   with app.db() as c:c.execute("UPDATE shops SET plan='pro' WHERE user='merchant'")
   self.assertEqual(write(200,1)["status"].split()[0],"200")
   with app.db() as c:c.execute("UPDATE shops SET plan='max' WHERE user='merchant'")
   self.assertEqual(write(201,2)["status"].split()[0],"200") # same encoded size
   self.assertEqual(write(204,3)["status"].split()[0],"413")
   self.assertEqual(write(150,3)["status"].split()[0],"200") # shrink to limit
   self.assertEqual(write(151,4)["status"].split()[0],"413")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],4)
 def test_document_quota_applies_to_registration_and_password_rotation(self):
  from unittest.mock import patch
  with patch.dict(app.DOCUMENT_LIMITS,{"trial":100,"free":100}):
   file=self.makefile("oversize");file["blob"]=base64.b64encode(b"x"*100).decode()
   self.assertEqual(self.call("/api/register","POST",{"user":"oversize","password":"CorrectHorseBattery1!","file":file})["status"].split()[0],"413")
   self.register()
   f=self.makefile("merchant");f["blob"]=file["blob"]
   result=self.call("/api/auth/password/change","POST",{"current_password":"CorrectHorseBattery1!","new_password":"NewCorrectHorseBattery2!","file":f,"revision":1},self.cookie)
   self.assertEqual(result["status"].split()[0],"413")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
 def test_revoked_session_cannot_upload_or_delete_after_initial_auth(self):
  from unittest.mock import patch
  self.register()
  data="data:image/jpeg;base64,"+base64.b64encode(b"\xff\xd8\xffsample").decode()
  original=app.auth
  for path,body in (("/api/images",{"data":data}),("/api/account/delete",{"password":"CorrectHorseBattery1!"})):
   login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})
   self.assertEqual(login["status"].split()[0],"200");ck=login["headers"]["Set-Cookie"].split(";",1)[0];calls=[]
   def revoke(c,e):
    row,token=original(c,e);calls.append(1)
    if len(calls)==1:c.execute("DELETE FROM sessions WHERE hash=?",(app.digest(token),))
    return row,token
   with patch.object(app,"auth",side_effect=revoke),patch.object(app,"store_image") as store,patch.object(app,"delete_images") as delete:
    self.assertEqual(self.call(path,"POST",body,ck)["status"].split()[0],"401")
    store.assert_not_called();delete.assert_not_called()
   with app.db() as c:self.assertEqual(c.execute("SELECT count(*) FROM shops WHERE user='merchant'").fetchone()[0],1)
 def test_revoked_session_cannot_rotate_verification_token(self):
  from unittest.mock import patch
  self.register()
  with app.db() as c:
   c.execute("UPDATE shops SET email='owner@example.com',email_verified=0 WHERE user='merchant'")
   c.execute("INSERT INTO email_tokens VALUES(?,?,?,?)",("original","merchant","verify",app.now()+3600))
  original=app.auth;calls=[]
  def revoke(c,e):
   row,token=original(c,e);calls.append(1)
   if len(calls)==1:c.execute("DELETE FROM sessions WHERE hash=?",(app.digest(token),))
   return row,token
  with patch.object(app,"auth",side_effect=revoke),patch.object(app,"mail_ready",return_value=True),patch.object(app,"send_email") as mail:
   self.assertEqual(self.call("/api/auth/verify/request","POST",{},self.cookie)["status"].split()[0],"401")
   mail.assert_not_called()
  with app.db() as c:self.assertEqual(c.execute("SELECT hash FROM email_tokens WHERE user='merchant'").fetchone()[0],"original")
 def test_account_deletion_removes_sessions_and_local_images(self):
  self.register();raw=bytes([255,216,255])+b"sample";data="data:image/jpeg;base64,"+base64.b64encode(raw).decode()
  uploaded=self.call("/api/images","POST",{"data":data},self.cookie);self.assertEqual(uploaded["status"].split()[0],"201",uploaded["json"])
  image_path=app.DATA/"images"/"merchant"/uploaded["json"]["hash"];self.assertTrue(image_path.is_file())
  token="a"*64;body=json.dumps(dict(state="hold",until=app.now()+3600,order="TM-00001"))
  with app.db() as c:
   c.execute("INSERT INTO public_orders VALUES(?,?,?,?)",(app.digest(token),"merchant",app.now()+3600,body))
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["status"].split()[0],"200")
  deleted=self.call("/api/account/delete","POST",{"password":"CorrectHorseBattery1!"},self.cookie);self.assertEqual(deleted["status"].split()[0],"200")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"401")
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["status"].split()[0],"404")
  with app.db() as c:
   self.assertFalse(c.execute("SELECT 1 FROM public_orders WHERE user='merchant'").fetchone())
   # A pre-upgrade retained projection must remain inaccessible too.
   c.execute("INSERT INTO public_orders VALUES(?,?,?,?)",(app.digest(token),"merchant",app.now()+3600,body))
  self.assertEqual(self.call("/api/public/order","POST",{"token":token})["status"].split()[0],"404")
  self.assertEqual(deleted["json"]["data_retention_days"],90)
  self.assertEqual(deleted["json"]["backup_retention_days"],30)
  self.assertTrue(image_path.exists())
  self.assertEqual(app.purge_due_accounts(app.now()+89*86400),0)
  self.assertTrue(image_path.exists())
  self.assertEqual(app.purge_due_accounts(app.now()+91*86400),1)
  self.assertFalse(image_path.exists())
 def test_password_change_reencrypts_and_revokes_other_sessions(self):
  self.register()
  login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})
  other=login["headers"]["Set-Cookie"].split(";",1)[0]
  f=self.makefile("merchant");f["salt"]=base64.b64encode(b"z"*16).decode();f["iv"]=base64.b64encode(b"y"*12).decode()
  changed=self.call("/api/auth/password/change","POST",{"current_password":"CorrectHorseBattery1!","new_password":"NewCorrectHorseBattery2!","file":f,"revision":1},self.cookie)
  self.assertEqual(changed["status"].split()[0],"200")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"200")
  self.assertEqual(self.call("/api/shop",cookie=other)["status"].split()[0],"401")
  self.assertEqual(self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})["status"].split()[0],"401")
  self.assertEqual(self.call("/api/login","POST",{"user":"merchant","password":"NewCorrectHorseBattery2!"})["status"].split()[0],"200")
 def test_image_quota_deduplication_and_isolation(self):
  from unittest.mock import patch
  self.register();merchant=self.cookie
  def upload(raw,ck=merchant):
   return self.call("/api/images","POST",{"data":"data:image/jpeg;base64,"+base64.b64encode(raw).decode()},ck)
  first=b"\xff\xd8\xfffirst";second=b"\xff\xd8\xffsecond"
  # Include an existing image written before quotas were introduced.
  h=app.hashlib.sha256(first).hexdigest();app.store_image("merchant",h,first,"image/jpeg")
  with patch.dict(app.IMAGE_LIMITS,{"trial":(len(first)+1,1)}):
   usage=self.call("/api/images/usage",cookie=merchant)["json"]
   self.assertEqual(usage,{"used_bytes":len(first),"limit_bytes":len(first)+1,"objects":1,"limit_objects":1})
   self.assertEqual(upload(first)["status"].split()[0],"201")
   self.assertEqual(upload(second)["status"].split()[0],"413")
   self.assertFalse((app.DATA/"images"/"merchant"/app.hashlib.sha256(second).hexdigest()).exists())
   self.register("other-shop");other=self.cookie
   self.assertEqual(self.call("/api/images/usage",cookie=other)["json"]["objects"],0)
   self.assertEqual(upload(first,other)["status"].split()[0],"201")
   self.assertEqual(self.call("/api/images/merchant/"+h,cookie=other)["status"].split()[0],"404")
  with patch.dict(app.IMAGE_LIMITS,{"trial":(1,0)}):
   self.assertEqual(upload(first)["status"].split()[0],"201")
   self.assertEqual(upload(second)["status"].split()[0],"413")
  self.assertEqual(self.call("/api/images/usage")["status"].split()[0],"401")
 def test_image_quota_storage_errors_fail_closed(self):
  from unittest.mock import patch
  self.register();data="data:image/jpeg;base64,"+base64.b64encode(b"\xff\xd8\xfftest").decode()
  with patch.object(app,"image_usage",side_effect=OSError("storage unavailable")),patch.object(app,"store_image") as store:
   self.assertEqual(self.call("/api/images","POST",{"data":data},self.cookie)["status"].split()[0],"503")
   store.assert_not_called()
 def test_local_image_replace_failure_preserves_existing_file(self):
  from unittest.mock import patch
  self.register();h="a"*64;p=app.DATA/"images"/"merchant"/h
  app.store_image("merchant",h,b"original","image/jpeg")
  with patch.object(app.os,"replace",side_effect=OSError("test failure")):
   with self.assertRaises(OSError):app.store_image("merchant",h,b"replacement","image/jpeg")
  self.assertEqual(p.read_bytes(),b"original")
  self.assertEqual(list(p.parent.iterdir()),[p])
 def test_s3_image_usage_pages_and_delete_error(self):
  from unittest.mock import Mock,patch
  client=Mock();prefix="shops/merchant/images/";h="a"*64
  client.get_paginator.return_value.paginate.return_value=[{"Contents":[{"Key":prefix+h,"Size":8}]},{"Contents":[{"Key":prefix+"b"*64,"Size":9}]}]
  with patch.dict(os.environ,{"TALLY_S3_BUCKET":"test-bucket"}),patch.object(app,"s3",return_value=client):
   self.assertEqual(app.image_usage("merchant",h),(17,2,8))
   client.get_paginator.return_value.paginate.assert_called_once_with(Bucket="test-bucket",Prefix=prefix)
   client.list_objects_v2.return_value={"Contents":[{"Key":prefix+h}]}
   client.delete_objects.return_value={"Errors":[{"Key":prefix+h,"Code":"AccessDenied"}]}
   with self.assertRaises(RuntimeError):app.delete_images("merchant")
 def test_private_image_upload_and_fetch(self):
  self.register();raw=b"\xff\xd8\xffsample";data="data:image/jpeg;base64,"+base64.b64encode(raw).decode()
  u=self.call("/api/images","POST",{"data":data},self.cookie);self.assertEqual(u["status"].split()[0],"201")
  image=self.call(u["json"]["url"],cookie=self.cookie);self.assertEqual(image["body"],raw);self.assertEqual(image["headers"]["Cache-Control"],"private, no-store")
  denied=self.call(u["json"]["url"]);self.assertEqual(denied["status"].split()[0],"401")
 def test_proxy_client_ip_for_rate_limiting(self):
  self.assertEqual(app.client_ip({"HTTP_X_REAL_IP":"203.0.113.7","REMOTE_ADDR":"172.20.0.2"}),"203.0.113.7")
  self.assertEqual(app.client_ip({"HTTP_X_REAL_IP":"not-an-ip","REMOTE_ADDR":"172.20.0.2"}),"172.20.0.2")

 def test_email_verification_is_deferred_and_shop_stays_usable_until_confirmed(self):
  from unittest.mock import patch
  import re
  sent=[]
  class FakeSMTP:
   def __init__(self,*a,**kw):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def starttls(self, **kwargs):pass
   def login(self,*a):pass
   def send_message(self,msg):sent.append(msg)
  os.environ.update({"TALLY_REQUIRE_EMAIL_VERIFICATION":"1","TALLY_SMTP_HOST":"smtp.test","TALLY_SMTP_PORT":"587","TALLY_SMTP_FROM":"Tallymint <noreply@test.example>","TALLY_SMTP_STARTTLS":"1"})
  try:
   f=self.makefile("verifyshop")
   with patch("app.smtplib.SMTP",FakeSMTP):
    reg=self.call("/api/register","POST",{"user":"verifyshop","password":"CorrectHorseBattery1!","email":"merchant@example.com","file":f})
   self.assertEqual(reg["status"].split()[0],"201");self.cookie=reg["headers"]["Set-Cookie"].split(";",1)[0]
   self.assertFalse(reg["json"]["entitlement"]["email_verified"])
   # Owner-directed deferred verification: the merchant can use the shop,
   # while the email remains unverified and reminders remain.
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"200")
   self.assertFalse(self.call("/api/auth/session",cookie=self.cookie)["json"]["email_verified"])
   self.assertTrue(sent[0].is_multipart())
   self.assertIsNotNone(sent[0].get_body(preferencelist=("plain",)))
   token=re.search(r"verify=([A-Za-z0-9_-]+)",sent[0].get_body(preferencelist=("plain",)).get_content()).group(1)
   self.assertIn('text/html', [part.get_content_type() for part in sent[0].walk()])
   self.assertNotIn('設計測試', sent[0].get_body(preferencelist=("html",)).get_content())
   confirmed=self.call("/api/auth/verify/confirm","POST",{"token":token})
   self.assertEqual(confirmed["status"].split()[0],"200")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"200")
   self.assertTrue(self.call("/api/auth/session",cookie=self.cookie)["json"]["email_verified"])
  finally:
   os.environ["TALLY_REQUIRE_EMAIL_VERIFICATION"]="0"
   for k in ("TALLY_SMTP_HOST","TALLY_SMTP_PORT","TALLY_SMTP_FROM","TALLY_SMTP_STARTTLS","TALLY_SMTP_USER","TALLY_SMTP_PASSWORD"):os.environ.pop(k,None)
 def test_wrong_origin_rejected(self):
  self.register();r=self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())},self.cookie,{"HTTP_ORIGIN":"https://evil.example"});self.assertEqual(r["status"].split()[0],"403")
 def test_admin_actions_are_audited(self):
  os.environ["TALLY_ADMIN_TOKEN"]="secret";self.register()
  headers={"HTTP_AUTHORIZATION":"Bearer secret"}
  invite=self.call("/api/admin/invites","POST",{"days":14,"valid":7},headers=headers);self.assertEqual(invite["status"].split()[0],"201")
  grant=self.call("/api/admin/shops/merchant/grant","POST",{"plan":"pro","days":30},headers=headers);self.assertEqual(grant["status"].split()[0],"200")
  audit=self.call("/api/admin/audit",headers=headers);self.assertEqual(audit["status"].split()[0],"200")
  actions=[x["action"] for x in audit["json"]["events"]];self.assertIn("invite.create",actions);self.assertIn("shop.grant",actions)
  del os.environ["TALLY_ADMIN_TOKEN"]
 def test_admin_mutations_recheck_revocation_and_preserve_state(self):
  from unittest.mock import patch
  self.register()
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"admin-race-secret"}):
   routes=(("/api/admin/invites",{"days":14,"valid":7}),("/api/admin/licenses",{"user":"merchant","plan":"pro","days":30}),("/api/admin/shops/merchant/grant",{"plan":"pro","days":30}))
   original=app.admin_ok
   with app.db() as c:before=tuple(c.execute("SELECT until,plan FROM shops WHERE user='merchant'").fetchone())
   for path,data in routes:
    login=self.call("/api/admin/login","POST",{"password":"admin-race-secret"})
    self.assertEqual(login["status"].split()[0],"200");ck=login["headers"]["Set-Cookie"].split(";",1)[0];calls=[]
    def revoke(c_env,c=None):
     allowed=original(c_env,c);calls.append(1)
     if len(calls)==1:c.execute("DELETE FROM admin_sessions WHERE hash=?",(app.admin_digest(app.admin_session_token(c_env)),))
     return allowed
    with patch.object(app,"admin_ok",side_effect=revoke):
     self.assertEqual(self.call(path,"POST",data,ck)["status"].split()[0],"403")
   with app.db() as c:
    self.assertEqual(c.execute("SELECT count(*) FROM invites").fetchone()[0],0)
    self.assertEqual(c.execute("SELECT count(*) FROM license_codes").fetchone()[0],0)
    self.assertEqual(tuple(c.execute("SELECT until,plan FROM shops WHERE user='merchant'").fetchone()),before)
 def test_admin_invite_and_audit_are_atomic(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"admin-race-secret"}):
   headers={"HTTP_AUTHORIZATION":"Bearer admin-race-secret"}
   for invalid in (True,1.5,"30"):
    self.assertEqual(self.call("/api/admin/invites","POST",{"days":invalid},headers=headers)["status"].split()[0],"400")
   with patch.object(app,"audit",side_effect=app.sqlite3.OperationalError("test audit failure")):
    self.assertEqual(self.call("/api/admin/invites","POST",{"days":14},headers=headers)["status"].split()[0],"503")
   with app.db() as c:self.assertEqual(c.execute("SELECT count(*) FROM invites").fetchone()[0],0)
   self.assertEqual(self.call("/api/admin/invites","POST",{"days":14},headers=headers)["status"].split()[0],"201")
 def test_admin_auth(self):
  os.environ["TALLY_ADMIN_TOKEN"]="secret"
  self.assertEqual(self.call("/api/admin/shops")["status"].split()[0],"403")
  self.assertEqual(self.call("/api/admin/shops",headers={"HTTP_AUTHORIZATION":"Bearer secret"})["status"].split()[0],"200")
  del os.environ["TALLY_ADMIN_TOKEN"]

 def test_revoked_session_cannot_redeem_license_after_initial_auth(self):
  from unittest.mock import patch
  self.register();merchant=self.cookie
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"secret","TALLY_ENABLE_STRIPE":"0"}):
   issued=self.call("/api/admin/licenses","POST",{"user":"merchant","plan":"pro","days":30,"valid":7},headers={"HTTP_AUTHORIZATION":"Bearer secret"})
   self.assertEqual(issued["status"].split()[0],"201");code=issued["json"]["code"]
   initial=self.call("/api/entitlement",cookie=merchant)["json"]
   original=app.auth;calls=[]
   def revoke_after_auth(c,e):
    row,token=original(c,e);calls.append(1)
    if len(calls)==1:c.execute("DELETE FROM sessions WHERE hash=?",(app.digest(token),))
    return row,token
   with patch("app.auth",side_effect=revoke_after_auth):
    result=self.call("/api/licenses/redeem","POST",{"code":code},merchant)
   self.assertEqual(result["status"].split()[0],"401")
   with app.db() as c:
    self.assertIsNone(c.execute("SELECT redeemed FROM license_codes WHERE hash=?",(app.digest(code),)).fetchone()[0])
   login=self.call("/api/login","POST",{"user":"merchant","password":"CorrectHorseBattery1!"})
   self.assertEqual(login["status"].split()[0],"200");new_cookie=login["headers"]["Set-Cookie"].split(";",1)[0]
   self.assertEqual(self.call("/api/entitlement",cookie=new_cookie)["json"]["until"],initial["until"])
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":code},new_cookie)["status"].split()[0],"200")
 def test_manual_license_bound_to_shop_and_single_use(self):
  from unittest.mock import patch
  self.register();merchant=self.cookie
  self.register("other");other=self.cookie
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"secret","TALLY_ENABLE_STRIPE":"0"}):
   headers={"HTTP_AUTHORIZATION":"Bearer secret"}
   initial=self.call("/api/entitlement",cookie=merchant)["json"]
   issued=self.call("/api/admin/licenses","POST",{"user":"merchant","plan":"pro","days":30,"valid":7},headers=headers)
   self.assertEqual(issued["status"].split()[0],"201");code=issued["json"]["code"]
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":code},other)["status"].split()[0],"409")
   result=self.call("/api/licenses/redeem","POST",{"code":code},merchant)
   self.assertEqual(result["status"].split()[0],"200")
   self.assertEqual(result["json"]["entitlement"]["plan"],"pro")
   self.assertEqual(result["json"]["entitlement"]["until"],initial["until"]+30*86400*1000)
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":code},merchant)["status"].split()[0],"409")
   self.assertEqual(self.call("/api/billing/checkout","POST",{"plan":"pro"},merchant)["status"].split()[0],"404")
   self.assertEqual(self.call("/api/webhooks/stripe","POST",raw=b"{}")["status"].split()[0],"404")
   self.assertFalse(self.call("/api/entitlement",cookie=merchant)["json"]["stripe_enabled"])
   with app.db() as c:c.execute("UPDATE shops SET stripe_subscription='sub_existing',status='active' WHERE user='merchant'")
   os.environ["TALLY_ENABLE_STRIPE"]="1"
   self.assertEqual(self.call("/api/billing/checkout","POST",{"plan":"pro"},merchant)["status"].split()[0],"409")
   del os.environ["TALLY_ENABLE_STRIPE"]
   grant=self.call("/api/admin/shops/merchant/grant","POST",{"plan":"max","days":30},headers=headers)
   self.assertEqual(grant["status"].split()[0],"200")
   self.assertEqual(self.call("/api/entitlement",cookie=merchant)["json"]["plan"],"max")
   expired=self.call("/api/admin/licenses","POST",{"user":"merchant","plan":"pro","days":1,"valid":1},headers=headers)["json"]["code"]
   with app.db() as c:c.execute("UPDATE license_codes SET expires=? WHERE hash=?",(app.now()-1,app.digest(expired)))
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":expired},merchant)["status"].split()[0],"409")
 def test_generic_single_use_license_any_verified_shop(self):
  from unittest.mock import patch
  self.register();merchant=self.cookie
  self.register("other");other=self.cookie
  with patch.dict(os.environ,{"TALLY_ADMIN_TOKEN":"secret","TALLY_ENABLE_STRIPE":"0"}):
   headers={"HTTP_AUTHORIZATION":"Bearer secret"}
   initial=self.call("/api/entitlement",cookie=other)["json"]
   issued=self.call("/api/admin/licenses","POST",{"plan":"pro","days":30,"valid":7},headers=headers)
   self.assertEqual(issued["status"].split()[0],"201",issued)
   self.assertEqual(issued["json"]["user"],"");code=issued["json"]["code"]
   listing=self.call("/api/admin/licenses",headers=headers)
   self.assertEqual(listing["status"].split()[0],"200")
   self.assertEqual(listing["json"]["licenses"][0]["bound_user"],"")
   self.assertEqual(listing["json"]["licenses"][0]["status"],"有效")
   result=self.call("/api/licenses/redeem","POST",{"code":code},other)
   self.assertEqual(result["status"].split()[0],"200",result)
   self.assertEqual(result["json"]["entitlement"]["plan"],"pro")
   self.assertEqual(result["json"]["entitlement"]["until"],initial["until"]+30*86400*1000)
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":code},merchant)["status"].split()[0],"409")
   listing=self.call("/api/admin/licenses",headers=headers)
   self.assertEqual(listing["json"]["licenses"][0]["status"],"已兌換")
  self.assertNotIn(code.upper(),str(listing["json"]).upper())
 def test_stripe_webhook_entitlement_and_idempotency(self):
  self.register();os.environ["TALLY_ENABLE_STRIPE"]="1";os.environ["STRIPE_WEBHOOK_SECRET"]="whsec_test";os.environ["STRIPE_PRICE_PRO"]="price_pro"
  event={"id":"evt_test_001","type":"customer.subscription.updated","data":{"object":{"id":"sub_test","customer":"cus_test","metadata":{"shop_user":"merchant"},"status":"active","current_period_end":app.now()+86400*30,"items":{"data":[{"price":{"id":"price_pro"}}]}}}}
  raw=json.dumps(event,separators=(",",":")).encode();stamp=str(app.now())
  import hashlib,hmac
  sig=hmac.new(b"whsec_test",stamp.encode()+b"."+raw,hashlib.sha256).hexdigest()
  headers={"HTTP_STRIPE_SIGNATURE":"t="+stamp+",v1="+sig}
  first=self.call("/api/webhooks/stripe","POST",headers=headers,raw=raw);self.assertEqual(first["status"].split()[0],"200")
  second=self.call("/api/webhooks/stripe","POST",headers=headers,raw=raw);self.assertEqual(second["json"]["received"],True)
  ent=self.call("/api/entitlement",cookie=self.cookie);self.assertEqual(ent["json"]["plan"],"pro")
  os.environ["TALLY_ADMIN_TOKEN"]="secret"
  events=self.call("/api/admin/audit",headers={"HTTP_AUTHORIZATION":"Bearer secret"})["json"]["events"]
  self.assertTrue(any(x["action"]=="stripe.subscription.updated" for x in events))
  del os.environ["TALLY_ADMIN_TOKEN"];del os.environ["STRIPE_WEBHOOK_SECRET"];del os.environ["STRIPE_PRICE_PRO"];del os.environ["TALLY_ENABLE_STRIPE"]

if __name__=="__main__":unittest.main()
