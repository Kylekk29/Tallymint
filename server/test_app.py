import base64,io,json,os,tempfile,unittest,uuid
from pathlib import Path
os.environ["TALLY_ORIGIN"]="https://test.example";os.environ["TALLY_OPEN_SIGNUP"]="1";os.environ["TALLY_REQUIRE_EMAIL_VERIFICATION"]="0";os.environ["TALLY_DATA"]=tempfile.mkdtemp()
import app,settings
class ApiTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();settings.DB=str(Path(self.tmp.name)/"db.sqlite3");settings.DATA=Path(self.tmp.name);app.init();self.cookie=""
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
 def test_recovery_rejects_stale_ticket_and_revokes_on_reset(self):
  self.register()
  access=base64.b64encode(os.urandom(32)).decode()
  envelope={"iv":base64.b64encode(os.urandom(12)).decode(),"wrapped":base64.b64encode(os.urandom(48)).decode()}
  setup={"expected_shop":"merchant","password":"CorrectHorseBattery1!","access":access,"envelope":envelope,"revision":1}
  self.assertEqual(self.call("/api/recovery/setup","POST",setup,self.cookie)["status"][:3],"200")
  def unlock(token):
   return self.call("/api/recovery/open","POST",{"user":"merchant","access":token})
  self.assertEqual(unlock(base64.b64encode(os.urandom(32)).decode())["status"][:3],"403")
  result=unlock(access)["json"]
  self.assertEqual(result["envelope"],envelope)
  reset={"ticket":result["ticket"],"user":"merchant","password":"new-test-passphrase","file":self.makefile("merchant")}
  with app.db() as c:c.execute("UPDATE shops SET revision=2")
  self.assertEqual(self.call("/api/recovery/reset","POST",reset)["status"][:3],"403")
  reset["ticket"]=unlock(access)["json"]["ticket"]
  self.assertEqual(self.call("/api/recovery/reset","POST",reset)["status"][:3],"200")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"][:3],"401")
  self.assertEqual(self.call("/api/recovery/reset","POST",reset)["status"][:3],"403")
  self.assertEqual(unlock(access)["status"][:3],"403")
  self.assertEqual(self.call("/api/login","POST",{"user":"merchant","password":reset["password"]})["json"]["revision"],3)
 def test_cutover_blocks_stale_checkouts(self):
  self.register()
  data={"expected_shop":"merchant","action":"import","revision":1,"op":str(uuid.uuid4()),"items":[{"sku":"ABC","name":"Cup","qty":1,"cost":1,"price":10}]}
  original=self.cookie
  self.register("another")
  stale={"expected_shop":"merchant","password":"CorrectHorseBattery1!"}
  for endpoint in ("/api/images","/api/account/delete"):
   self.assertEqual(self.call(endpoint,"POST",stale,self.cookie)["status"][:3],"409")
  self.assertEqual(self.call("/api/identity","POST",dict(stale,action="status"),self.cookie)["status"][:3],"403")
  self.assertEqual(self.call("/api/commerce","POST",data,self.cookie)["status"][:3],"409")
  self.assertFalse(self.call("/api/commerce",cookie=self.cookie)["json"]["items"])
  self.cookie=original
  self.assertEqual(self.call("/api/commerce","POST",data,self.cookie)["status"][:3],"200")
  self.assertEqual(self.call("/api/commerce","POST",data,self.cookie)["status"][:3],"200")
  self.assertTrue(self.call("/api/entitlement",cookie=self.cookie)["json"]["legacy_readonly"])
  sync={"file":self.makefile("merchant"),"revision":1,"operation_id":str(uuid.uuid4())}
  self.assertEqual(self.call("/api/shop","PUT",sync,self.cookie)["status"][:3],"409")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
 def test_image_quota_counts_distinct_objects(self):
  self.register()
  raw=b"\xff\xd8\xffsample"
  def upload(data):
   return self.call("/api/images","POST",{"expected_shop":"merchant","data":"data:image/jpeg;base64,"+base64.b64encode(data).decode()},self.cookie)["status"][:3]
  self.assertEqual(upload(raw),"201")
  with app.db() as c:
   c.executemany("INSERT INTO image_index VALUES(?,?)",[("merchant",str(i)) for i in range(59)])
  self.assertEqual(upload(raw),"201")
  self.assertEqual(upload(raw+b"second"),"413")
 def test_landing_and_app_routes(self):
  landing=self.call("/");self.assertEqual(landing["status"].split()[0],"200");self.assertIn(b'/app#login',landing["body"])
  client=self.call("/app");self.assertEqual(client["status"].split()[0],"200");self.assertIn(b'<dialog>',client["body"])
  track=self.call("/track");self.assertEqual(track["status"].split()[0],"200");self.assertIn(b'noindex,nofollow',track["body"]);self.assertIn(b'no-referrer',track["body"])
 def test_public_order_projection_atomic_and_revocable(self):
  self.register();token="a"*64
  row={"token":token,"expires":app.now()+86400,"order":"TM-00001","shop":"Demo","state":"hold","until":app.now()+3600,"ship":"自取","total":100,"tracking":"","lines":[{"name":"Mug","color":"red","size":"M","qty":1,"price":100}]}
  def save(rev,rows):return self.call("/api/shop","PUT",{"file":self.makefile("merchant"),"revision":rev,"operation_id":str(uuid.uuid4()),"public_orders":rows},self.cookie)
  self.assertEqual(save(1,[row])["status"].split()[0],"200")
  public=self.call("/api/public/order","POST",{"token":token});self.assertEqual(public["status"].split()[0],"200");self.assertNotIn("token",public["json"]);self.assertEqual(public["headers"]["Cache-Control"],"no-store")
  self.assertEqual(save(1,[])["status"].split()[0],"409")
  bad=dict(row,customer="private");self.assertEqual(save(2,[bad])["status"].split()[0],"400")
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
  self.assertEqual(self.call("/api/shop","PUT",original,self.cookie)["json"],{"ok":True,"revision":2,"duplicate":True})
  self.assertEqual(self.call("/api/shop","PUT",dict(original,file=second),self.cookie)["status"].split()[0],"409")
  self.assertEqual(self.call("/api/shop","PUT",dict(original,public_orders=[{}]),self.cookie)["status"].split()[0],"409")
  stale=self.call("/api/shop","PUT",{"file":first,"revision":2,"operation_id":str(uuid.uuid4())},self.cookie)
  self.assertEqual(stale["status"].split()[0],"409")
  latest=self.call("/api/shop",cookie=self.cookie)["json"]
  self.assertEqual(latest["revision"],3);self.assertEqual(latest["file"],second)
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
  with patch("security.auth",side_effect=revoke_after_auth):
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
  with patch.dict(app.DOCUMENT_LIMITS,{"trial":100,"free":100,"starter":200,"pro":400}):
   self.assertEqual(self.call("/api/entitlement",cookie=self.cookie)["json"]["document_storage"],{"encoded_bytes":88,"limit_bytes":100})
   self.assertEqual(write(100,1)["status"].split()[0],"413")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["json"]["revision"],1)
   with app.db() as c:c.execute("UPDATE shops SET plan='pro' WHERE user='merchant'")
   self.assertEqual(write(200,1)["status"].split()[0],"200")
   with app.db() as c:c.execute("UPDATE shops SET plan='starter' WHERE user='merchant'")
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
 def test_failed_image_cleanup_blocks_name_reuse_until_retry(self):
  from unittest.mock import patch
  self.register()
  with patch("storage.delete_images",side_effect=OSError):
   result=self.call("/api/account/delete","POST",{"expected_shop":"merchant","password":"CorrectHorseBattery1!"},self.cookie)
  self.assertEqual(result["status"][:3],"202")
  self.assertTrue(result["json"]["cleanup_pending"])
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"][:3],"401")
  data={"user":"merchant","password":"CorrectHorseBattery1!","file":self.makefile("merchant")}
  self.assertEqual(self.call("/api/register","POST",data)["status"][:3],"409")
  self.assertTrue(app.finish_erasure("merchant"))
  self.register()
 def test_account_deletion_removes_sessions_and_local_images(self):
  self.register();raw=bytes([255,216,255])+b"sample";data="data:image/jpeg;base64,"+base64.b64encode(raw).decode()
  uploaded=self.call("/api/images","POST",{"expected_shop":"merchant","data":data},self.cookie);self.assertEqual(uploaded["status"].split()[0],"201",uploaded["json"])
  image_path=settings.DATA/"images"/"merchant"/uploaded["json"]["hash"];self.assertTrue(image_path.is_file())
  deleted=self.call("/api/account/delete","POST",{"expected_shop":"merchant","password":"CorrectHorseBattery1!"},self.cookie);self.assertEqual(deleted["status"].split()[0],"200")
  self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"401")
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
 def test_private_image_upload_and_fetch(self):
  self.register();raw=b"\xff\xd8\xffsample";data="data:image/jpeg;base64,"+base64.b64encode(raw).decode()
  u=self.call("/api/images","POST",{"expected_shop":"merchant","data":data},self.cookie);self.assertEqual(u["status"].split()[0],"201")
  image=self.call(u["json"]["url"],cookie=self.cookie);self.assertEqual(image["body"],raw);self.assertEqual(image["headers"]["Cache-Control"],"private, no-store")
  denied=self.call(u["json"]["url"]);self.assertEqual(denied["status"].split()[0],"401")
 def test_proxy_client_ip_for_rate_limiting(self):
  self.assertEqual(app.client_ip({"HTTP_X_REAL_IP":"203.0.113.7","REMOTE_ADDR":"172.20.0.2"}),"203.0.113.7")
  self.assertEqual(app.client_ip({"HTTP_X_REAL_IP":"not-an-ip","REMOTE_ADDR":"172.20.0.2"}),"172.20.0.2")

 def test_email_verification_blocks_shop_until_confirmed(self):
  from unittest.mock import patch
  import re
  sent=[]
  class FakeSMTP:
   def __init__(self,*a,**kw):pass
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def starttls(self):pass
   def login(self,*a):pass
   def send_message(self,msg):sent.append(msg)
  os.environ.update({"TALLY_REQUIRE_EMAIL_VERIFICATION":"1","TALLY_SMTP_HOST":"smtp.test","TALLY_SMTP_PORT":"587","TALLY_SMTP_FROM":"Tallymint <noreply@test.example>","TALLY_SMTP_STARTTLS":"1"})
  try:
   f=self.makefile("verifyshop")
   with patch("mail.smtplib.SMTP",FakeSMTP):
    reg=self.call("/api/register","POST",{"user":"verifyshop","password":"CorrectHorseBattery1!","email":"merchant@example.com","file":f})
   self.assertEqual(reg["status"].split()[0],"201");self.cookie=reg["headers"]["Set-Cookie"].split(";",1)[0]
   self.assertFalse(reg["json"]["entitlement"]["email_verified"])
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"403")
   token=re.search(r"verify=([A-Za-z0-9_-]+)",sent[0].get_content()).group(1)
   confirmed=self.call("/api/auth/verify/confirm","POST",{"token":token})
   self.assertEqual(confirmed["status"].split()[0],"200")
   self.assertEqual(self.call("/api/shop",cookie=self.cookie)["status"].split()[0],"200")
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
 def test_admin_auth(self):
  os.environ["TALLY_ADMIN_TOKEN"]="secret"
  self.assertEqual(self.call("/api/admin/shops")["status"].split()[0],"403")
  self.assertEqual(self.call("/api/admin/shops",headers={"HTTP_AUTHORIZATION":"Bearer secret"})["status"].split()[0],"200")
  del os.environ["TALLY_ADMIN_TOKEN"]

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
   grant=self.call("/api/admin/shops/merchant/grant","POST",{"plan":"business","days":30},headers=headers)
   self.assertEqual(grant["status"].split()[0],"200")
   self.assertEqual(self.call("/api/entitlement",cookie=merchant)["json"]["plan"],"business")
   expired=self.call("/api/admin/licenses","POST",{"user":"merchant","plan":"pro","days":1,"valid":1},headers=headers)["json"]["code"]
   with app.db() as c:c.execute("UPDATE license_codes SET expires=? WHERE hash=?",(app.now()-1,app.digest(expired)))
   self.assertEqual(self.call("/api/licenses/redeem","POST",{"code":expired},merchant)["status"].split()[0],"409")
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
