import io,os,sys,tempfile,secrets,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path.cwd()/"server"))
for key in list(os.environ):
 if key.startswith(("TALLY_","STRIPE_")): del os.environ[key]
import test_app,app,settings
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
 settings.DATA=Path(tmp)
 settings.DB=str(settings.DATA/"db.sqlite3")
 os.environ["TALLY_MFA_KEY"]=base64.b64encode(secrets.token_bytes(32)).decode()
 app.init()
 browser=pw.chromium.launch(channel="chrome",headless=True)
 ctx=browser.new_context(service_workers="block",viewport={"width":390,"height":844})
 page=ctx.new_page()
 page.set_default_timeout(4500)
 errors=[]
 page.on("pageerror",lambda e:errors.append(type(e).__name__))
 def route(r):
  from urllib.parse import urlsplit
  request=r.request
  url=urlsplit(request.url)
  if url.hostname!="test.example":return r.abort()
  headers=request.all_headers()
  res=test_app.ApiTests.call(None,url.path,request.method,cookie=headers.get("cookie",""),headers={"HTTP_ORIGIN":headers.get("origin","")},raw=request.post_data_buffer or b"")
  r.fulfill(status=int(res['status'][:3]),body=res["body"],headers=res["headers"])
 ctx.route("**/*",route)
 page.goto("https://test.example/app#register")
 def fill(name,value):page.locator('dialog[open] [name="'+name+'"]').fill(value)
 def submit():page.locator('dialog[open] button[type=submit]').click()
 def action(name):page.locator('[data-do="'+name+'"]:visible').first.click()
 def button(name):page.locator("#merchantDesk").get_by_role("button",name=name,exact=True).click()
 password=secrets.token_urlsafe(18)
 try:
  for k,v in dict(name="Demo",email="demo@example.com",invite="test",user="shop001",pw=password,again=password).items():fill(k,v)
  submit()
  action("tab:4")
  action("kit")
  fill("pw",password)
  with page.expect_download() as download:submit()
  kit=Path(tmp)/"kit.json"
  download.value.save_as(kit)
  print("PASS registration and kit download")
  action("merchant")
  button("新增貨品")
  inputs=page.locator("#merchantDesk form input")
  for i,x in enumerate(["T1","茶","5","10","20"]):inputs.nth(i).fill(x)
  button("確認新增貨品")
  page.locator("#merchantDesk article").first.wait_for()
  button("訂單")
  button("建立訂單")
  page.locator("#merchantDesk form button[type=submit]").click()
  page.locator("#merchantDesk article").first.wait_for()
  page.locator("#merchantDesk article button").filter(has_text="或部分款項").first.click()
  page.locator("#merchantDesk form input").first.fill("5.00")
  page.locator("#merchantDesk form input").last.fill("sample-payment")
  button("確認記錄收款")
  button("單據")
  assert "尚欠 HK$15" in page.locator("#merchantDesk pre").inner_text()
  print("PASS mobile create stock, order, deposit and receipt")
  button("關閉")
  action("out")
  action("recover")
  page.locator('[name=kit]').set_input_files(kit)
  password=secrets.token_urlsafe(18)
  fill("pw",password);fill("again",password);submit()
  fill("user","shop001");fill("pw",password);submit()
  page.set_viewport_size({"width":1280,"height":900})
  action("tab:4");action("merchant");button("訂單")
  page.locator("#merchantDesk article").first.wait_for()
  assert not errors,errors
  print("PASS reset, sign in and desktop order readback")
 except Exception:
  print("dialog",page.locator("dialog[open] h2").all_text_contents(),"alerts",page.locator("dialog[open] [role=alert],#merchantDesk [role=status]").all_text_contents(),"errors",errors)
  raise
 finally:browser.close()
