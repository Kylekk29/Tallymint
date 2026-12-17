const {chromium,request}=require('playwright'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{spawn,execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const port=process.env.TALLY_TEST_PORT||'8765',root=fs.mkdtempSync(path.join(os.tmpdir(),'tally-browser-')),readyFile=path.join(root,'ready.json'),base='https://localhost:'+port,artifacts=path.resolve('browser-artifacts');
fs.mkdirSync(artifacts,{recursive:true});
execFileSync('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-keyout',path.join(root,'key.pem'),'-out',path.join(root,'cert.pem'),'-days','1','-subj','/CN=localhost'],{stdio:'ignore'});
const server=spawn('python',['tests/browser_server.py',root],{stdio:['ignore','ignore','pipe'],env:{...process.env,TALLY_TEST_READY:readyFile,TALLY_TEST_CUSTOMERS:"1"}});
let output='',serverExit=null;server.stderr.on('data',b=>{output+=b.toString()});server.on('exit',(code,signal)=>{serverExit={code,signal}});
let browser,api;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const heading=(p,s)=>p.getByRole('heading',{name:s,exact:true}).waitFor();
const fill=(p,name,value)=>p.locator('dialog [name="'+name+'"]').fill(value);
async function auditPages(page,width){
 const pages=[[5,'營運總覽'],[0,'快速開單'],[8,'庫存管理'],[1,'訂單管理'],[4,'店舖設定'],[6,'客戶管理'],[7,'寄件及交收'],[2,'收支帳簿'],[3,'營運報表']];
 await page.setViewportSize({width,height:width<=760?844:900});
 if(width<=760){
  assert.equal(await page.locator('aside nav button:visible').count(),4);
  assert.deepEqual((await page.locator('aside nav button:visible .nav-label').allInnerTexts()).sort(),['今日','更多','庫存','開單'].sort());
  await page.locator('nav [data-do=more]').click();
  await page.getByRole('dialog',{name:'更多店務功能'}).waitFor();
  const openY=await page.evaluate(()=>scrollY);
  await page.mouse.move(5,5);await page.mouse.wheel(0,500);await page.waitForTimeout(40);
  assert.equal(await page.evaluate(()=>scrollY),openY,'More dialog must lock background scrolling');
  await page.keyboard.press('Escape');
  await page.getByRole('dialog',{name:'更多店務功能'}).waitFor({state:'hidden'});
  assert.equal(await page.locator('nav [data-do=more]').evaluate(el=>el===document.activeElement),true,'closing More returns focus to its trigger');
 }
 for(const [tab,title] of pages){
  const secondary=[1,4,6,7,2,3].includes(tab),nav=page.locator('nav [data-do="tab:'+tab+'"]');
  if(width<=760&&secondary){await page.locator('nav [data-do=more]').click();await page.locator('dialog [data-do="tab:'+tab+'"]').click()}
  else await nav.click();
  await heading(page,title);
  if(tab===8){assert.equal(await page.locator('.basket [data-do="checkout:direct"]').count(),0);assert.equal(await page.locator('#tiles [data-do^="plus:"]').count(),0)}
  if(tab===0)assert.equal(await page.locator('#tiles [data-do^="edit:"]').count(),0);
  assert.equal(await nav.getAttribute('aria-current'),'page');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),width+'px '+title+' horizontal overflow');
  if(tab===5&&width===390){
   const chart=await page.evaluate(()=>{
    const els=[...document.querySelectorAll('.analytics .ticks span,.analytics .dates span')].filter(el=>el.getClientRects().length);
    return {count:els.length,min:Math.min(...els.map(el=>parseFloat(getComputedStyle(el).fontSize))),overflow:els.filter(el=>{const r=el.getBoundingClientRect();return r.left<-1||r.right>innerWidth+1}).length};
   });
   assert.ok(chart.count>=3,'chart labels must be visible');
   assert.ok(chart.min>=12,'mobile chart labels must be at least 12px');
   assert.equal(chart.overflow,0,'mobile chart labels must fit viewport');
  }
  if(width<=760&&secondary)assert.equal(await page.locator('nav [data-do=more]').getAttribute('aria-current'),'true');
  if(width===390||width===1366)await page.screenshot({path:path.join(artifacts,'audit-'+width+'-tab-'+tab+'.png')});
 }
 if(width>760){
  const toggle=page.locator('[data-do="sidebarToggle"]');
  if(width===1440){
   await page.locator('nav [data-do="tab:5"]').click();await heading(page,'營運總覽');
   await page.evaluate(()=>window.scrollTo(0,Math.min(480,document.documentElement.scrollHeight-innerHeight-20)));
   await page.waitForTimeout(40);
   assert.ok(await page.evaluate(()=>scrollY)>0,'long main list should scroll');
  }
  const scrollCheck=await page.evaluate(()=>{
   const nav=document.querySelector('aside nav'),before=window.scrollY;
   nav.scrollTop=nav.scrollHeight;
   const result={unchanged:window.scrollY===before,independent:getComputedStyle(nav).overflowY==='auto',overflow:nav.scrollHeight-nav.clientHeight,navTop:nav.scrollTop};
   nav.scrollTop=0;return result;
  });
  assert.equal(scrollCheck.unchanged,true);
  assert.equal(scrollCheck.independent,true);
  if(width===1440){
   assert.equal(scrollCheck.navTop>0,scrollCheck.overflow>0,'sidebar scroll position should match its overflow');
   await page.setViewportSize({width,height:600});await page.waitForTimeout(40);
   assert.ok(await page.evaluate(()=>{const nav=document.querySelector('aside nav');return nav.scrollHeight>nav.clientHeight}),'constrained desktop should make the sidebar scroll');
   const shortBefore=await page.evaluate(()=>scrollY);
   await page.locator('aside nav').evaluate(el=>{el.scrollTop=el.scrollHeight});
   const shortAfter=await page.evaluate(()=>({y:scrollY,navTop:document.querySelector('aside nav').scrollTop}));
   assert.ok(shortAfter.navTop>0,'sidebar scrolled to its last items');
   assert.equal(shortAfter.y,shortBefore,'scrolling the sidebar must not move the main page');
   await page.setViewportSize({width,height:900});await page.waitForTimeout(40);
   await page.evaluate(()=>window.scrollTo(0,480));await page.waitForTimeout(40);
  }
  await toggle.focus();await page.keyboard.press('Enter');
  assert.equal(await toggle.getAttribute('aria-expanded'),'false');
  assert.equal(await page.evaluate(()=>document.body.classList.contains('sidebar-collapsed')),true);
  assert.equal(await page.locator('nav [data-do="tab:0"]').getAttribute('aria-label'),'開單');
  assert.equal(await page.locator('nav [data-do="tab:0"] .nav-label').evaluate(el=>getComputedStyle(el).display),'none');
  await page.locator('nav [data-do="tab:4"]').focus();await page.keyboard.press('Enter');
  await heading(page,'店舖設定');
  assert.equal(await toggle.getAttribute('aria-expanded'),'false');
  if(width===1440){
   await page.locator('nav [data-do="tab:5"]').focus();await page.keyboard.press('Enter');
   await heading(page,'營運總覽');await page.waitForTimeout(60);
   assert.ok(Math.abs((await page.evaluate(()=>scrollY))-480)<=2,'returning restores the list scroll position');
  }
  await toggle.focus();await page.keyboard.press('Enter');
  assert.equal(await toggle.getAttribute('aria-expanded'),'true');
  assert.equal(await page.evaluate(()=>document.body.classList.contains('sidebar-collapsed')),false);
  if(width===1440)await page.evaluate(()=>{window.scrollTo(0,0);pageScroll[5]=0});
 }
 await page.locator('nav [data-do="tab:0"]').click();
 const focusedNav=page.locator('nav [data-do="tab:0"]');
 // Use actual keyboard navigation to establish :focus-visible modality.
 await page.keyboard.press('Tab');
 await focusedNav.focus();
 const focus=await focusedNav.evaluate(el=>{const c=getComputedStyle(el);return {visible:el.matches(':focus-visible'),color:c.outlineColor,style:c.outlineStyle,width:c.outlineWidth}});
 assert.equal(focus.visible,true);
 assert.equal(focus.color,width>760?'rgb(175, 244, 206)':'rgb(8, 120, 93)');
 assert.equal(focus.style,'solid');
 assert.equal(focus.width,'3px');
 await page.locator('nav [data-do="tab:5"]').click();
 assert.ok(await page.locator('.daily-workbench').evaluate(el=>el.getBoundingClientRect().top<document.querySelector('.analytics').getBoundingClientRect().top),'workbench must precede charts');
 console.log('PASS full merchant page navigation and overflow at '+width+'px');
}
async function checkQr(page,selector,secret,issuer,user){
 const canvas=page.locator(selector+' canvas')
 await canvas.waitFor({state:'visible'})
 const pixels=await canvas.evaluate(c=>{
  const ctx=c.getContext('2d')
  return {width:c.width,rgba:Array.from(ctx.getImageData(0,0,c.width,c.height).data)}
 })
 assert.ok(pixels.rgba.includes(16)&&pixels.rgba.includes(255))
 if(process.env.TALLY_TEST_QR_DECODER){
  const decoded=require(path.resolve(process.env.TALLY_TEST_QR_DECODER))(new Uint8ClampedArray(pixels.rgba),pixels.width,pixels.width)
  assert.ok(decoded,'Scan TOTP QR')
  const url=new URL(decoded.data)
  assert.equal(url.protocol,'otpauth:')
  assert.equal(url.host,'totp')
  assert.equal(decodeURIComponent(url.pathname),'/'+issuer+':'+user)
  assert.equal(url.searchParams.get('issuer'),issuer)
  assert.ok(url.searchParams.get('secret')===secret,'QR secret should match manual entry')
  console.log('PASS decoded '+issuer+' QR')
 }
}
async function mailLink(kind){for(let i=0;i<50;i++){let p=path.join(root,'mail.jsonl');if(fs.existsSync(p)){let mails=fs.readFileSync(p,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse);for(let m of mails.reverse()){let link=m.body.match(new RegExp('https://localhost:'+port+'/app[?#][A-Za-z0-9_=&%-]+'));if(link&&link[0].includes(kind+'='))return link[0]}}await wait(100)}throw Error('Test email not captured: '+kind)}
async function mailCode(to){for(let i=0;i<50;i++){const p=path.join(root,'mail.jsonl');if(fs.existsSync(p)){const mails=fs.readFileSync(p,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse);for(const m of mails.reverse()){const code=m.body.match(/驗證碼：([0-9]{8})/);if(m.to===to&&code)return code[1]}}await wait(100)}throw Error('Test reset code not captured')}
(async()=>{try{
 for(let i=0;i<100&&!serverExit&&!fs.existsSync(readyFile);i++)await wait(100);
 assert.ok(!serverExit,'Test server exited before ready: '+JSON.stringify(serverExit)+' '+output.slice(-500));
 let readyInfo=null;try{readyInfo=JSON.parse(fs.readFileSync(readyFile,'utf8'))}catch{}
 assert.ok(readyInfo,'Test server did not verify readiness on port '+port+'; another process may occupy the port');
 assert.equal(String(readyInfo.port),String(port));
 api=await request.newContext({ignoreHTTPSErrors:true});let ready=false;for(let i=0;i<50;i++){try{ready=(await api.get(base+'/api/health',{timeout:1000})).ok()}catch{}if(ready)break;await wait(150)}assert.ok(ready,'HTTPS test server not ready');
 browser=await chromium.launch({headless:true});
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1366,height:900}}),p=await context.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.goto(base);await p.getByText('14 日免費試用 · 毋須信用卡或邀請碼').waitFor();await p.screenshot({path:path.join(artifacts,'landing-desktop.png'),fullPage:true});
 await p.goto(base+'/demo');await heading(p,'營運總覽');await heading(p,'今日工作台');
 await p.getByRole('button',{name:'練習指引'}).click();
 const demoGuide=p.getByRole('dialog',{name:'示範店練習指引'});
 assert.equal(await demoGuide.getByText('待練習',{exact:true}).count(),4);
 for(const width of [320,390,768,1024]){
  await p.setViewportSize({width,height:844});
  assert.ok(await demoGuide.evaluate(el=>el.scrollWidth<=el.clientWidth+2),'demo guide overflow at '+width);
 }
 await demoGuide.getByRole('button',{name:'稍後再練習'}).click();
 await p.setViewportSize({width:1366,height:900});
 await p.screenshot({path:path.join(artifacts,'overview.png')});
 await auditPages(p,1366);
 await auditPages(p,820);
 await auditPages(p,768);
 await auditPages(p,1024);
 await auditPages(p,1440);
 await p.setViewportSize({width:1366,height:900});
 await p.locator('[data-do="range:30"]').click();
 assert.equal(await p.locator('.probes button').count(),30);
 await p.locator('.probes button').last().focus();
 await p.locator('.probes button span').last().waitFor();
 await p.locator('[data-do="range:7"]').click();
 await p.getByRole('button',{name:'查看備貨清單'}).click();await p.getByRole('dialog',{name:'備貨清單'}).waitFor();await p.getByRole('button',{name:'下載備貨清單 CSV'}).waitFor();await p.getByRole('button',{name:'關閉',exact:true}).click();await p.locator('[data-do="reconcileDesk"]').click();await p.getByRole('dialog',{name:'訂單收支核對'}).waitFor();await p.getByRole('button',{name:'查看收支帳簿'}).click();await heading(p,'收支帳簿');await p.locator('nav [data-do="tab:5"]').click();console.log('PASS daily desk, picking and reconciliation navigation');console.log('PASS live HTTPS demo loaded');await p.getByRole('button',{name:'開始開單',exact:true}).click();assert.ok(await p.locator('#tiles article').count()>=40);await p.locator('#tiles article').first().getByRole('button',{name:'加入訂單'}).click();await p.locator('.basket').getByRole('button',{name:'建立留貨單'}).click();await fill(p,'customer','@browser.demo');await p.getByRole('button',{name:'返回本張訂單'}).click();await p.locator('dialog').getByRole('button',{name:'建立留貨單'}).click();assert.equal(await p.locator('dialog [name=customer]').inputValue(),'@browser.demo');await p.getByRole('button',{name:'確認留貨'}).click();await p.getByRole('heading',{name:'訂單管理',exact:true}).waitFor();await p.getByText('@browser.demo',{exact:true}).first().waitFor();await p.screenshot({path:path.join(artifacts,'demo-order.png')});
 await p.getByRole('button',{name:'預覽給客人的訊息'}).click();
 const message=p.getByRole('textbox',{name:'待複製訊息'});
 assert.match(await message.inputValue(),/已為你留貨至/);
 assert.doesNotMatch(await message.inputValue(),/付款|DEMO-FPS/);
 await p.getByLabel('訊息範本').selectOption('留貨到期提醒');
 assert.match(await message.inputValue(),/留貨將於/);
 await p.locator('dialog [data-do=close]').click();
 await p.locator('#orderFind').fill('@browser.demo');
 assert.match(await p.locator('#orderCount').innerText(),/^1 張/);
 await p.locator('[data-do="stage:hold"]').click();
 assert.equal(await p.locator('#orderFind').inputValue(),'@browser.demo');
 assert.match(await p.locator('#orderCount').innerText(),/^1 張/);
 await p.locator('#orderFind').fill('no-such-order');
 await p.getByRole('button',{name:'清除搜尋及篩選'}).click();
 assert.equal(await p.locator('#orderFind').inputValue(),'');
 console.log('PASS checkout back preserves customer and order filtering retains query');
 await p.goto(base+'/register');await p.locator('#register-form').waitFor({state:'visible'});await heading(p,'建立店舖帳戶');
 assert.equal(await p.locator('#invite-field').isVisible(),false);
 for(const [id,v] of Object.entries({'#owner-name':'測試店主','#account-email':'browser@example.com','#store-name':'Browser Shop','#login-name':'browser-shop','#password':'BrowserTestPass123!','#password-again':'BrowserTestPass123!'}))await p.locator(id).fill(v);
 const regPromo=p.locator('#marketing-email'),regUpdates=p.locator('#update-email');
 assert.equal(await regPromo.isChecked(),false);assert.equal(await regUpdates.isChecked(),false)
 await regUpdates.check()
 assert.match(await p.locator('.agreement').innerText(),/我已閱讀並同意/);
 for(const route of ['/terms','/privacy']){
  const [legal]=await Promise.all([context.waitForEvent('page'),p.locator('.agreement a[href="'+route+'"]').click()]);
  await legal.locator('a[href="mailto:info@tallymint.store"]').first().waitFor();
  assert.match(await legal.locator('main').innerText(),/Kyle Huang/);
  await legal.close();
 }
 assert.equal(await p.locator('dialog').count(),0);
 assert.equal(await p.locator('#agree-terms').isChecked(),false);await p.locator('#agree-terms').check();
 await p.locator('#register-submit').click();await heading(p,'帳戶已建立');console.log('PASS live registration');
 const verifyResponse=p.waitForResponse(r=>r.url().endsWith('/api/auth/verify/confirm')&&r.request().method()==='POST');await p.goto(await mailLink('verify'));assert.equal((await verifyResponse).status(),200);await p.waitForURL(/\/login\?verified=1$/);await heading(p,'登入帳戶');console.log('PASS live email verification');
 await context.clearCookies();await p.goto(base+'/login');await p.reload();await heading(p,'登入帳戶');
 assert.equal(await p.locator('#mfa-field').isVisible(),false)
 await p.locator('.toast').waitFor({state:'hidden'})
 await p.screenshot({path:path.join(artifacts,'login.png')});
 await p.locator('[data-toggle-password="login-password"]').click();
 assert.equal(await p.locator('#login-password').getAttribute('type'),'text');
 await p.locator('[data-toggle-password="login-password"]').click();
 assert.equal(await p.locator('#login-password').getAttribute('type'),'password');
 await p.locator('#login-user').fill('browser@example.com');await p.locator('#login-password').fill('BrowserTestPass123!');await p.locator('#login-submit').click();await heading(p,'營運總覽');await p.locator('.top .who').getByText('Browser Shop',{exact:true}).waitFor();
 await heading(p,'開始營運');
 assert.match(await p.locator('#syncState').innerText(),/最後同步 .* HKT/);
 await p.context().setOffline(true);
 await p.locator('#offlineBanner').waitFor();
 assert.match(await p.locator('#offlineBanner').innerText(),/離線/);
 assert.match(await p.locator('#syncState').innerText(),/離線 · 未同步/);
 await p.context().setOffline(false);
 await p.locator('#offlineBanner').waitFor({state:'detached'});
 assert.match(await p.locator('#syncState').innerText(),/最後同步 .* HKT/);
 console.log('PASS offline banner and confirmed last-sync timestamp');
 await p.screenshot({path:path.join(artifacts,'first-product.png')});
 await p.getByRole('button',{name:'已有 Excel？匯入貨品 CSV'}).waitFor();
 await p.locator('nav [data-do="tab:4"]').click();await p.getByRole('button',{name:'電郵通知設定'}).click()
 const promo=p.locator('dialog [name=marketing_email]'),updates=p.locator('dialog [name=update_email]')
 assert.equal(await promo.isChecked(),false);assert.equal(await updates.isChecked(),true)
 await updates.uncheck();await p.getByRole('button',{name:'儲存通知設定'}).click()
 await p.locator('dialog').waitFor({state:'hidden'})
 await p.getByRole('button',{name:'電郵通知設定'}).click()
 assert.equal(await updates.isChecked(),false);assert.equal(await promo.isChecked(),false)
 await p.getByRole('button',{name:'關閉',exact:true}).click()
 console.log('PASS separate optional email choices and withdrawal')
 await p.getByRole('button',{name:'查看開店指引'}).click();
 const guide=p.getByRole('dialog',{name:'開店指引'});
 assert.equal(await guide.locator('progress').getAttribute('max'),'3');
 assert.equal(await guide.locator('.onboard-task').count(),3);
 await guide.getByRole('button',{name:'稍後再看'}).click();
 await p.getByRole('button',{name:'繼續指引'}).waitFor();
 await p.reload();await heading(p,'營運總覽');
 await p.getByRole('button',{name:'查看開店指引'}).click();
 await p.getByRole('button',{name:'繼續指引'}).click();
 await p.getByRole('button',{name:'下一步指引'}).waitFor();
 await p.getByRole('button',{name:'關閉',exact:true}).click();
 await p.locator('nav [data-do="tab:4"]').click();
 console.log('PASS owner guide skip, reload and resume');
 await p.getByRole('button',{name:'查看雲端圖片用量'}).click();await p.getByRole('dialog',{name:'雲端圖片用量'}).waitFor();await p.getByText('0.00 / 128.00 MiB',{exact:true}).waitFor();await p.getByRole('button',{name:'關閉',exact:true}).click();await p.locator('nav [data-do="tab:5"]').click();console.log('PASS image quota visibility and named dialog');
 await p.getByRole('button',{name:'新增貨品',exact:true}).click();
 await p.locator('#addSpec').click();await p.locator('.spec-label').fill('物料');await p.locator('.spec-value').fill('帆布');
 await p.locator('.product-details summary').click();
 for(let [k,v] of Object.entries({name:'測試帆布袋',sku:'BAG-001',price:'120',cost:'40',stock:'12'}))await fill(p,k,v);await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();await p.getByRole('heading',{name:'測試帆布袋',exact:true}).waitFor();console.log('PASS live product saved');await p.reload();await heading(p,'營運總覽');await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();await p.getByRole('heading',{name:'測試帆布袋',exact:true}).waitFor();await p.locator('#tiles').getByText(/物料.*帆布/).first().waitFor();
 await p.evaluate(()=>{const item=d.items.find(i=>i.name==='測試帆布袋');item.extraImages=['data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=']});
 await p.getByRole('button',{name:'查看 測試帆布袋',exact:true}).click();
 await p.locator('dialog [data-do^="photo:"]').first().click();
 await p.getByRole('heading',{name:'商品大圖'}).waitFor();
 await p.getByRole('button',{name:'返回商品詳情'}).click();
 await p.getByRole('button',{name:'新增同款規格'}).waitFor();
 await p.evaluate(()=>{const box=document.createElement('div');box.className='hero';box.id='imgFallbackProbe';const im=document.createElement('img');im.dataset.fallback='1';im.src='/api/images/does-not-exist';box.append(im);document.body.append(box)});
 await p.locator('#imgFallbackProbe.img-broken').waitFor({state:'attached'});
 assert.equal(await p.locator('#imgFallbackProbe img').isHidden(),true);
 await p.evaluate(()=>document.getElementById('imgFallbackProbe')?.remove());
 console.log('PASS product image zooms and broken images show fallback');
 await p.evaluate(()=>{const item=d.items.find(i=>i.name==='測試帆布袋');delete item.extraImages});
 await p.getByRole('button',{name:'新增同款規格'}).click();
 assert.equal(await p.locator('.spec-label').inputValue(),'物料');
 await p.locator('.spec-value').fill('棉');await fill(p,'stock','5');
 await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 await p.locator('button.spec-choice').filter({hasText:'帆布'}).click();
 await p.setViewportSize({width:360,height:800});
 await p.locator('nav [data-do="tab:5"]').click();await p.getByRole('button',{name:'新增貨品',exact:true}).click();
 await fill(p,'name','試用單品');await fill(p,'price','25');await fill(p,'stock','1');
 await p.screenshot({path:path.join(artifacts,'simple-product.png')});
 await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 await p.setViewportSize({width:1360,height:900});await p.reload();await heading(p,'營運總覽');
 await p.locator('nav [data-do="tab:0"]').click();
 await p.getByRole('heading',{name:'試用單品',exact:true}).waitFor();
 assert.equal(await p.locator('.spec-choice').filter({hasText:/^(帆布|棉)$/}).count(),2);
 console.log('PASS custom variants and mobile single product with automatic SKU');
 const customChannel='測試市集';
 await p.locator('nav [data-do="tab:1"]').click();
 await p.getByRole('button',{name:'渠道管理',exact:true}).click();
 await p.getByRole('button',{name:'新增自訂渠道',exact:true}).click();
 await p.getByLabel('渠道名稱',{exact:true}).fill(customChannel);
 await p.getByRole('button',{name:'儲存渠道',exact:true}).click();
 const channels=p.getByRole('dialog',{name:'管理銷售渠道'});
 await channels.getByText(customChannel,{exact:true}).waitFor();
 await channels.locator('[data-do=close]').click();
 // Prepare both carts before either write: the second tab must rebase against
 // the first committed revision, and show the final serial instead of its draft.
 const otherDevice=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:390,height:844},isMobile:true,hasTouch:true});
 const otherPage=await otherDevice.newPage();otherPage.on('pageerror',e=>errors.push(e.message));
 await otherPage.goto(base+'/login');await heading(otherPage,'登入帳戶');
 await otherPage.locator('#login-user').fill('browser@example.com');await otherPage.locator('#login-password').fill('BrowserTestPass123!');await otherPage.locator('#login-submit').click();await heading(otherPage,'營運總覽');
 async function prepareHold(page,name,customer,mobile,direct=false){
  await page.locator('nav [data-do="tab:0"]').click();await page.locator('#find').fill(name);
  await page.locator('#tiles').getByRole('button',{name:'加入訂單'}).first().click();
  if(mobile)await page.locator('.cart-strip [data-do="basket"]').click();
  await page.getByRole('button',{name:direct?'直接開單':'建立留貨單',exact:true}).filter({visible:true}).click();await fill(page,'customer',customer);
 }
 await prepareHold(p,'測試帆布袋','@desktop-concurrent',false);
 await prepareHold(otherPage,'測試帆布袋','@mobile-concurrent',true);
 await otherPage.getByRole('combobox',{name:/^銷售渠道/}).selectOption({label:customChannel});
 await p.getByRole('button',{name:'確認留貨'}).click();await p.getByRole('heading',{name:/TM-00001/}).waitFor();
 await otherPage.getByRole('button',{name:'確認留貨'}).click();await otherPage.getByRole('heading',{name:/TM-00002/}).waitFor();
 const snapshot=async page=>(await (await page.request.get(base+'/api/shop')).json()).file.data;
 let saved=await snapshot(otherPage);
 const mobileHold=saved.orders.find(o=>o.customer==='@mobile-concurrent');
 assert.equal(mobileHold.number,'TM-00002');
 assert.equal(mobileHold.salesChannel.name,customChannel);
 assert.ok(mobileHold.salesChannel.id);
 assert.equal(saved.orders.find(o=>o.customer==='@desktop-concurrent').salesChannel,undefined);
 await otherPage.getByRole('button',{name:'延長留貨',exact:true}).click();
 await fill(otherPage,'hours','2');
 await otherPage.getByRole('button',{name:'確認延長'}).click();
 await otherPage.locator('dialog').waitFor({state:'hidden'});
 const extended=await snapshot(otherPage),afterHold=extended.orders.find(o=>o.id===mobileHold.id);
 assert.equal(afterHold.until,mobileHold.until+7200000);
 assert.equal(afterHold.holdExtensions[0].before,mobileHold.until);assert.ok(afterHold.holdExtensions[0].actor);
 assert.deepEqual(extended.money,saved.money);assert.deepEqual(extended.items,saved.items);
 console.log('PASS mobile hold extension records original deadline without changing cash or inventory');
 await p.reload();await heading(p,'營運總覽');await otherPage.reload();await heading(otherPage,'營運總覽');
 await prepareHold(p,'試用單品','@desktop-last',false,true);await prepareHold(otherPage,'試用單品','@mobile-last',true);
 for(const page of [p,otherPage]){
  const picker=page.locator('dialog select[name=salesChannel]');
  assert.equal(await picker.inputValue(),'');
  assert.deepEqual(await picker.locator('optgroup[label="最近使用"] option').allTextContents(),[customChannel]);
 }
 await p.getByRole('combobox',{name:/^銷售渠道/}).selectOption({label:'Instagram'});
 await p.getByRole('button',{name:'確認開單'}).click();await p.getByRole('heading',{name:/TM-00003/}).waitFor();
 assert.match(await p.getByRole('dialog').innerText(),/銷售渠道[：:·\s]*Instagram/);
 await otherPage.evaluate(()=>{session.sharedPending={op:'00000000-0000-0000-0000-000000000000',at:Date.now(),order:null,shared:true}});
 const concurrentTraffic=[];
 const onConcurrentRequest=request=>{if(request.url().includes('/api/shop'))concurrentTraffic.push(request.method()+' '+new URL(request.url()).pathname)};
 const onConcurrentResponse=response=>{if(response.url().includes('/api/shop'))concurrentTraffic.push(response.status()+' '+new URL(response.url()).pathname)};
 otherPage.on('request',onConcurrentRequest);otherPage.on('response',onConcurrentResponse);
 try{
  await otherPage.getByRole('button',{name:'確認留貨'}).click();await otherPage.locator('#error').filter({hasText:/庫存不足/}).waitFor();
 }catch(error){
  console.log('CONCURRENT-DIAGNOSTIC',JSON.stringify({traffic:concurrentTraffic,state:await otherPage.evaluate(()=>({error:document.querySelector('#error')?.textContent||'',dialogOpen:!!document.querySelector('dialog')?.open,formBusy:document.querySelector('dialog form')?.getAttribute('aria-busy')||'',invalid:[...document.querySelectorAll('dialog :invalid')].map(el=>el.name),pending:typeof pendingMarker==='function'?pendingMarker():null,busy:typeof busy==='undefined'?null:busy}))}));
  throw error;
 }finally{otherPage.off('request',onConcurrentRequest);otherPage.off('response',onConcurrentResponse)}
 saved=await snapshot(p);const one=saved.items.find(i=>i.name==='試用單品');assert.equal(one.stock,1);assert.equal(saved.orders.filter(o=>o.lines.some(l=>l.id===one.id)).length,1);assert.equal(saved.orders.find(o=>o.customer==='@desktop-last').state,'unpaid');
 assert.deepEqual(saved.orders.find(o=>o.customer==='@desktop-last').salesChannel,{id:'instagram',name:'Instagram'});
 await otherDevice.close();await p.locator('dialog [data-do=close]').click();
 await p.getByRole('button',{name:'批量加標籤',exact:true}).click();
 assert.match(await p.locator('#tagSelected').innerText(),/^已選 0 \/ \d+ 張$/);
 await fill(p,'tag','需跟進');
 await p.locator('dialog input[name^=pick]').first().check();
 assert.match(await p.locator('#tagSelected').innerText(),/^已選 1 \/ \d+ 張$/);
 await p.getByRole('button',{name:'加入所選訂單'}).click();
 await p.locator('dialog').waitFor({state:'hidden'});
 await p.locator('#orderFind').fill('需跟進');
 assert.equal(await p.locator('#orders .order-number').count(),1);
 await p.locator('#orders .order-number').click();
 await p.locator('dialog .shop-details summary').filter({hasText:'更多操作及歷史紀錄'}).click();await p.getByRole('button',{name:'內部備註及標籤'}).click();
 await fill(p,'note','<b>內部備註</b>');
 await p.getByRole('button',{name:'儲存備註及標籤'}).click();
 await p.locator('dialog').waitFor({state:'hidden'});
 assert.equal((await snapshot(p)).orders.find(o=>o.internalHistory).internalHistory.at(-1).note,'<b>內部備註</b>');
 const memoPrivacy=await p.evaluate(async()=>{
  const o=d.orders.find(x=>x.internalHistory?.some(e=>e.note==='<b>內部備註</b>'));if(!o)throw Error('memo order missing');
  const replies=orderMessageOptions(o).map(t=>orderMessage(o,t)).join('\n');
  const pub=JSON.stringify(publicOrders(d));
  const basic=JSON.stringify(await cloud('/api/customers/export','POST',{contact:false}));
  const contact=JSON.stringify(await cloud('/api/customers/export','POST',{contact:true}));
  return {pub:!pub.includes('內部備註'),replies:!replies.includes('內部備註'),basic:!basic.includes('內部備註'),contact:!contact.includes('內部備註')};
 });
 assert.deepEqual(memoPrivacy,{pub:true,replies:true,basic:true,contact:true});
 console.log('PASS private order memo does not leak to public query, default replies, or customer exports');
 console.log('PASS batch tag filter and private order note persistence');
 await p.locator('#orderFind').fill('Instagram');
 assert.match(await p.locator('#orderCount').innerText(),/^1 張訂單/);
 assert.match(await p.locator('#orders').innerText(),/@desktop-last/);
 await p.locator('#orderFind').fill('');
 console.log('PASS concurrent serial and direct order vs hold for final unit');
 // Workbench -> payment -> pickup -> stock and report, all in the existing shop.
 await p.locator('nav [data-do="tab:5"]').click();await p.locator('[data-do=dueDesk]').click();
 const last=p.locator('dialog .line').filter({hasText:'@desktop-last'});
 await last.getByRole('button',{name:'確認付款'}).click();await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 await p.locator('nav [data-do="tab:7"]').click();await p.locator('[data-do="shipfilter:pickup"]').first().click();
 const row=p.locator('#shippingRows .line').filter({hasText:'@desktop-last'});await row.getByRole('button',{name:'確認交收'}).click();await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 saved=await snapshot(p);const completed=saved.orders.find(o=>o.customer==='@desktop-last');assert.equal(completed.state,'sent');assert.equal(saved.items.find(i=>i.id===one.id).stock,0);assert.equal(saved.money.filter(m=>m.order===completed.id).length,1);
 await p.locator('nav [data-do="tab:3"]').click();await heading(p,'營運報表');
 await p.getByText('未能計算',{exact:true}).waitFor();
 await p.getByText(/有 1 件已售貨品的成交成本未確認/).waitFor();
 await p.getByRole('button',{name:'渠道分析',exact:true}).click();
 const channelReport=p.getByRole('dialog',{name:'按銷售渠道'});
 await channelReport.getByRole('heading',{name:'Instagram',exact:true}).waitFor();
 const [channelCsv]=await Promise.all([p.waitForEvent('download'),channelReport.getByRole('button',{name:'匯出渠道 CSV',exact:true}).click()]);
 assert.match(channelCsv.suggestedFilename(),/^sales-channels-\d{4}-\d{2}\.csv$/);
 assert.match(fs.readFileSync(await channelCsv.path(),'utf8'),/"instagram","Instagram","1","2500","2500","0","","1"/);
 await channelReport.locator('[data-do=close]').click();
 console.log('PASS custom channel on mobile hold, Instagram snapshot, channel search, report and CSV');
 console.log('PASS workbench payment, pickup, inventory and report');
 // Actual network response loss: forward the PUT to the HTTPS API, wait
 // for its successful commit, then abort the response to the browser.
 await p.locator('nav [data-do="tab:5"]').click();await p.getByRole('button',{name:'新增貨品',exact:true}).click();
 await fill(p,'name','斷線測試商品');await fill(p,'price','1');await fill(p,'stock','3');
 await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 await prepareHold(p,'斷線測試商品','@response-lost',false,true);await p.locator('dialog [name=payment]').selectOption('已付款');
 const beforeLost=await snapshot(p);let lostOp,putCount=0;
 const loseResponse=async route=>{
  if(route.request().method()!=='PUT')return route.continue();
  putCount++;lostOp=route.request().postDataJSON().operation_id;
  const response=await route.fetch();assert.equal(response.status(),200);await route.abort('failed');
 };
 await p.route('**/api/shop',loseResponse);await p.getByRole('button',{name:'確認開單'}).click();
 await p.locator('#error').filter({hasText:'上次提交結果未確認'}).waitFor();
 assert.ok(lostOp);let afterLost=await snapshot(p);assert.equal(afterLost.orders.length,beforeLost.orders.length+1);
 assert.equal(afterLost.money.length,beforeLost.money.length+1);assert.equal(afterLost.money.find(m=>m.order===afterLost.orders.find(o=>o.customer==='@response-lost').id).amount,100);
 await p.unroute('**/api/shop',loseResponse);
 const countRetry=async route=>{if(route.request().method()==='PUT')putCount++;await route.continue()};
 await p.route('**/api/shop',countRetry);
 await p.getByRole('button',{name:'確認開單'}).click();await p.getByRole('heading',{name:/TM-00004/}).waitFor();
 assert.equal(putCount,1);assert.deepEqual(await snapshot(p),afterLost);await p.unroute('**/api/shop',countRetry);
 await p.locator('dialog [data-do=close]').click();
 console.log('PASS committed HK$1 sale with lost response: retry checks receipt, one order and one income');
 // Repeat with response loss followed by reload. Only the opaque marker survives.
 await prepareHold(p,'斷線測試商品','@reload-lost',false,true);await p.locator('dialog [name=payment]').selectOption('已付款');
 await p.route('**/api/shop',loseResponse);await p.getByRole('button',{name:'確認開單'}).click();
 await p.locator('#error').filter({hasText:'上次提交結果未確認'}).waitFor();await p.unroute('**/api/shop',loseResponse);
 afterLost=await snapshot(p);
 const recoveryContext=await browser.newContext({ignoreHTTPSErrors:true,storageState:await context.storageState(),viewport:{width:390,height:844}});
 try{
  const recovery=await recoveryContext.newPage();
  await recovery.goto(base+'/app');
  await recovery.getByText('有一筆提交需要核對',{exact:true}).waitFor();
  await recovery.getByRole('button',{name:'核對原結果（未儲存則取消）'}).click();
  await recovery.getByRole('heading',{name:/TM-00005/}).waitFor();
  assert.deepEqual(await snapshot(recovery),afterLost);
  console.log('PASS separate browser context discovers and resolves the committed order without a local marker');
 }finally{await recoveryContext.close()}
 await p.reload();await heading(p,'營運總覽');await p.getByRole('button',{name:'核對原結果（未儲存則取消）'}).click();
 await p.getByRole('heading',{name:/TM-00005/}).waitFor();assert.deepEqual(await snapshot(p),afterLost);
 assert.equal(afterLost.orders.filter(o=>o.customer==='@reload-lost').length,1);
 assert.equal(afterLost.money.filter(m=>m.order===afterLost.orders.find(o=>o.customer==='@reload-lost').id).length,1);
 await p.locator('dialog [data-do=close]').click();
 console.log('PASS reload reconciles committed order without retaining customer payload');
 // Refund the delivered last unit without restock. Later, receive it separately.
 await p.locator('#orderFind').fill('@desktop-last');await p.getByRole('button',{name:'查看訂單'}).click();
 await p.locator('dialog .shop-details summary').filter({hasText:'更多操作及歷史紀錄'}).click();
 await p.getByRole('button',{name:'記錄全額退款'}).click();await p.locator('dialog [name=value]').selectOption('不回補');
 await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 let refunded=await snapshot(p);assert.equal(refunded.items.find(i=>i.id===one.id).stock,0);
 assert.equal(refunded.orders.find(o=>o.id===completed.id).state,'refunded');
 await p.locator('#orderFind').fill('@desktop-last');await p.getByRole('button',{name:'查看訂單'}).click();
 await p.getByRole('button',{name:'確認收到退貨'}).click();
 await p.locator('dialog input[name^="return_"]').fill('1');await p.getByRole('button',{name:'確認退貨入庫'}).click();
 await p.getByText('已全數回補',{exact:true}).waitFor();
 const returned=await snapshot(p);assert.equal(returned.items.find(i=>i.id===one.id).stock,1);
 assert.deepEqual(returned.money,refunded.money);
 assert.equal(returned.moves[0].reason,'退貨 '+completed.id);
 assert.equal(await p.getByRole('button',{name:'確認收到退貨'}).count(),0);
 await p.getByRole('button',{name:'預覽給客人的訊息'}).click();
 await p.getByRole('button',{name:'自訂店舖範本'}).click();
 await p.getByLabel('範本內容').fill('退款 {{order}}\n{{items}}');
 await p.getByRole('button',{name:'儲存店舖範本'}).click();
 await heading(p,'覆核後複製');
 assert.match(await p.getByRole('textbox',{name:'待複製訊息'}).inputValue(),/^退款 TM-00003\n試用單品/);
 assert.equal((await snapshot(p)).orderMessageTemplates.refunded,'退款 {{order}}\n{{items}}');
 console.log('PASS gated owner template saves plain text and renders supported order variables');
 await p.locator('dialog [data-do=close]').click();
 console.log('PASS refund and independent received-return: stock restored once and cash unchanged');
 await p.locator('nav [data-do="tab:5"]').click();
 await p.locator('[data-do="cashToday:in"]').click();await heading(p,'今日入帳');await p.locator('dialog [data-do=close]').click();
 await p.locator('[data-do=todayOrders]').click();await heading(p,'今日新單');await p.locator('dialog [data-do=close]').click();
 await p.locator('[data-do="dueDesk:urgent"]').click();await p.getByRole('dialog',{name:'快到期留貨'}).waitFor();await p.locator('dialog [data-do=close]').click();
 console.log('PASS workbench cash, new orders and urgent hold drill-down');
 const beforeImport=await snapshot(p);
 const importRows=Array.from({length:20},(_,i)=>[i===0?'BAG-001':'IMPORT-'+i,i===0?'測試帆布袋':'匯入測試商品 '+i,'35',i===4?'wrong':'20']);
 importRows[6][0]=importRows[5][0];
 await p.locator('nav [data-do="tab:4"]').click();
 await p.locator('details.shop-details').filter({hasText:'匯入、匯出及備份'}).locator('summary').click();
 await p.locator('[data-do=import]').click();
 async function uploadImport(rows,stockMode='replace'){
  const text=['SKU,Product,Price,Stock',...rows.map(row=>row.join(','))].join('\n');
  await p.locator('dialog input[name=file]').setInputFiles({name:'merchant.csv',mimeType:'text/csv',buffer:Buffer.from(text)});
  await p.getByRole('button',{name:'下一步：對應欄位'}).click();await heading(p,'對應 CSV 欄位');
  await p.getByLabel('現有貨號的庫存更新方式').selectOption(stockMode);
  await p.getByRole('button',{name:'預覽匯入'}).click();await heading(p,'預覽匯入');
 }
 importRows[4][1]='=1+2';
 await uploadImport(importRows);
 const [errorFile]=await Promise.all([p.waitForEvent('download'),p.locator('#downloadImportErrors').click()]);
 const importErrors=fs.readFileSync(await errorFile.path(),'utf8');
 assert.match(importErrors,/"6","5","現貨（第 4 欄）/);
 assert.ok(importErrors.includes(`"'=1+2"`));
 assert.equal(importErrors.split('重複貨號').length,3);
 assert.ok(!importErrors.includes('BAG-001'));
 importRows[4][1]='匯入測試商品 4';
 assert.match(await p.locator('dialog').innerText(),/新增 16 · 更新 1 · 重複 2 · 錯誤 1/);
 assert.ok(await p.getByRole('button',{name:'確認套用'}).isDisabled());assert.deepEqual(await snapshot(p),beforeImport);
 await p.getByRole('button',{name:'重新選擇 CSV'}).click();importRows[4][3]='20';importRows[6][0]='IMPORT-6';
 await uploadImport(importRows);assert.match(await p.locator('dialog').innerText(),/新增 19 · 更新 1 · 重複 0 · 錯誤 0/);
 await p.getByRole('button',{name:'確認套用'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 const afterImport=await snapshot(p);assert.equal(afterImport.items.length,beforeImport.items.length+19);assert.equal(afterImport.items.find(i=>i.sku==='BAG-001').stock,20);assert.equal(afterImport.items.find(i=>i.sku==='BAG-001').cost,beforeImport.items.find(i=>i.sku==='BAG-001').cost);
 const importSection=p.locator('details.shop-details').filter({hasText:'匯入、匯出及備份'});
 if(!await importSection.evaluate(el=>el.open))await importSection.locator('summary').click();
 await p.locator('[data-do=import]').click();
 await uploadImport([[ 'BAG-001','測試帆布袋','35','2' ]],'add');
 assert.match(await p.locator('dialog').innerText(),/現貨（增加 2 件）/);
 assert.deepEqual(await snapshot(p),afterImport);
 await p.getByRole('button',{name:'確認套用'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 assert.equal((await snapshot(p)).items.find(i=>i.sku==='BAG-001').stock,22);
 console.log('PASS CSV preview and confirmation can increase existing physical stock');
 const zeroSection=p.locator('details.shop-details').filter({hasText:'匯入、匯出及備份'});
 if(!await zeroSection.evaluate(el=>el.open))await zeroSection.locator('summary').click();
 await p.locator('[data-do=import]').click();
 await uploadImport([['ZERO-1','零庫存商品','10','0']]);
 await p.getByRole('button',{name:'確認套用'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 const zeroItem=(await snapshot(p)).items.find(i=>i.sku==='ZERO-1');assert.ok(zeroItem);assert.equal(zeroItem.stock,0);
 await p.locator('nav [data-do="tab:0"]').click();
 console.log('PASS 20-row CSV mapping, duplicate/error preview and confirmed import');
 await p.getByRole('button',{name:'登出',exact:true}).click();await p.waitForURL(/\/login$/);await heading(p,'登入帳戶');
 await p.locator('#forgot-link').click();await heading(p,'重設密碼');await p.locator('#reset-email').fill('browser@example.com');await p.locator('#reset-email-submit').click();await heading(p,'檢查電郵');
 const resetCode=await mailCode('browser@example.com');
 await p.locator('#reset-code').fill(resetCode==='00000000'?'00000001':'00000000');await p.locator('#reset-code-form button[type=submit]').click();await p.locator('#reset-code-message').filter({hasText:'無效'}).waitFor();await heading(p,'檢查電郵');
 await p.locator('#reset-code').fill(resetCode);await p.locator('#reset-code-form button[type=submit]').click();await heading(p,'設定新密碼');
 assert.equal(await p.locator('#reset-mfa-step').isVisible(),false);
 await p.locator('#new-password').fill('BrowserNewPass456!');await p.locator('#new-password-again').fill('BrowserNewPass456!');await p.locator('#reset-password-form button[type=submit]').click();await heading(p,'密碼已成功更新');
 await p.locator('#back-after-reset').click();await heading(p,'登入帳戶');await p.locator('#login-user').fill('browser@example.com');await p.locator('#login-password').fill('BrowserNewPass456!');await p.locator('#login-submit').click();await heading(p,'營運總覽');await p.locator('nav [data-do="tab:0"]').click();await p.getByRole('heading',{name:'測試帆布袋',exact:true}).waitFor();
 // Use an independent account and browser session for delegated workspace access.
 const staff=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:820,height:1050}})
 const worker=await staff.newPage()
 worker.on('pageerror',e=>errors.push(e.message))
 const headers={Origin:base},user='browser-worker'
 const data={v:1,id:'DEADBEEFDEADBEEF',name:'職員測試店',serial:0,items:[],orders:[],money:[],methods:[],moves:[],pre:[]}
 const created=await staff.request.post(base+'/api/register',{headers,data:{user,email:'employee@example.com',password:require('node:crypto').randomBytes(18).toString('hex'),file:{format:'Tallymint-2',user,data}}})
 assert.equal(created.status(),201)
 const token=new URLSearchParams(new URL(await mailLink('verify')).hash.slice(1)).get('verify')
 assert.equal((await staff.request.post(base+'/api/auth/verify/confirm',{headers,data:{token}})).status(),200)
 await p.locator('nav [data-do="tab:4"]').click()
 await p.locator('[data-do=workspaces]').click()
 assert.equal(await p.locator('[data-do=teamMember]').count(),0)
 assert.equal(await p.getByText('其他店舖帳號').count(),0)
 const granted=await p.evaluate(async(user)=>{const r=await fetch('/api/workspaces',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user,role:'viewer',password:'BrowserNewPass456!'})});return {status:r.status,body:await r.text()}},user)
 assert.equal(granted.status,200,granted.body)
 await p.locator('dialog [data-do=close]').click()
 await worker.goto(base+'/app')
 await heading(worker,'營運總覽')
 await worker.locator('nav [data-do="tab:4"]').click()
 await worker.locator('[data-do=workspaces]').click()
 await worker.locator('[data-do="switch:browser-shop"]').click()
 await worker.locator('.workspace').getByText(/唯讀/).waitFor()
 await heading(worker,'庫存管理')
 assert.equal(await worker.locator('nav [data-do="tab:1"],nav [data-do="tab:3"]').count(),0)
 assert.equal(await worker.locator('[data-do=new]').count(),0)
 assert.ok(await worker.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'tablet overflow')
 await staff.close()
 console.log('PASS tablet workspace membership and read-only switch')
 await p.locator('[data-do=staffNew]').click()
 await fill(p,'display_name','阿明')
 await fill(p,'username','Alex')
 assert.equal(await p.locator('#staffPreview').innerText(),'browser-shop_alex')
 const firstPassword=require('node:crypto').randomBytes(16).toString('hex')
 await fill(p,'new_password',firstPassword)
 assert.ok(await p.locator('dialog [name=role][value=viewer]').isChecked())
 await p.locator('dialog button[type=submit]').click()
 const manage=p.locator('[data-do="staffManage:browser-shop_alex"]')
 await manage.waitFor()
 assert.equal(await manage.getAttribute('data-name'),'阿明')
 const employee=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:360,height:800}})
 const handset=await employee.newPage()
 handset.on('pageerror',e=>errors.push(e.message))
 await handset.goto(base+'/login')
 await handset.locator('#login-user').fill('Browser-Shop_Alex')
 await handset.locator('#login-password').fill(firstPassword)
 await handset.locator('#login-submit').click()
 await heading(handset,'庫存管理')
 await handset.reload()
 await heading(handset,'庫存管理')
 assert.deepEqual((await handset.locator('aside nav button:visible .nav-label').allInnerTexts()).sort(),['庫存','我的帳號'].sort())
 assert.equal(await handset.locator('nav [data-do="tab:1"],nav [data-do="tab:3"]').count(),0)
 assert.equal(await handset.evaluate(()=>allowed('tab:1')),false)
 await handset.evaluate(()=>history.replaceState(null,'','/app#tab=1'))
 await handset.reload()
 await heading(handset,'庫存管理')
 assert.equal(await handset.locator('nav [data-do="tab:1"],nav [data-do="tab:3"]').count(),0)
 const viewer=(await (await handset.request.get(base+'/api/shop')).json()).file.data
 assert.equal(viewer.viewerInventory,true);assert.equal(viewer.orders.length,0);assert.equal(viewer.money.length,0);assert.ok(viewer.items.every(i=>!Object.hasOwn(i,'cost')))
 await handset.locator('nav [data-do="tab:4"]').click()
 assert.equal(await handset.locator('[data-do=staffNew],[data-do=workspaces]').count(),0)
 await handset.locator('[data-do=staffPassword]').click()
 await fill(handset,'password',firstPassword)
 const changed=require('node:crypto').randomBytes(16).toString('hex')
 await fill(handset,'new_password',changed)
 await fill(handset,'again',changed)
 await handset.locator('dialog button[type=submit]').click()
 await handset.locator('dialog').waitFor({state:'hidden'})
 await manage.click()
 await p.locator('[data-do="staffPause:browser-shop_alex"]').click()
 await p.locator('dialog button[type=submit]').click()
 await manage.waitFor()
 assert.equal((await employee.request.get(base+'/api/shop')).status(),401)
 await employee.close()
 await p.locator('dialog [data-do=close]').click()
 console.log('PASS employee creation, direct mobile login, reload, password change and pause')
 await p.locator('[data-do=mfa]').click()
 await fill(p,'password','BrowserNewPass456!')
 await p.locator('dialog button[type=submit]').click()
 const merchantSeed=await p.locator('dialog code').textContent()
 await checkQr(p,'#merchantQr',merchantSeed,'Tallymint','browser-shop')
 const merchantBits=[...merchantSeed].map(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5,'0')).join('')
 const merchantKey=Buffer.from(merchantBits.match(/.{8}/g).map(b=>parseInt(b,2)))
 await fill(p,'code',otp(Math.floor(Date.now()/30000),merchantKey))
 await p.locator('dialog button[type=submit]').click()
 const recovery=(await p.locator('dialog pre').textContent()).split('\n')[0]
 await p.getByRole('button',{name:'已安全保存'}).click()
 await p.locator('header [data-do=out]').click()
 await p.waitForURL(/\/login$/);await heading(p,'登入帳戶')
 await p.locator('#login-user').fill('browser-shop')
 await p.locator('#login-password').fill('BrowserNewPass456!')
 await p.locator('#login-submit').click()
 await p.locator('#mfa-field').waitFor({state:'visible'})
 await p.locator('#login-code').fill(recovery)
 await p.locator('#login-submit').click()
 await heading(p,'營運總覽')
 console.log('PASS merchant MFA enrolment, challenge and recovery login')
 // Only this loopback fixture enables the discount feature.
 await p.locator('nav [data-do="tab:5"]').click();await p.getByRole('button',{name:'新增貨品',exact:true}).click();
 await fill(p,'name','折扣驗收貨品');await fill(p,'price','120');await fill(p,'stock','3');
 await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 await prepareHold(p,'折扣驗收貨品','@discount-browser',false,true);
 await p.getByText('折扣及指定成交價（選填）',{exact:true}).click();
 await p.locator('dialog [name=pricingMode]').selectOption('百分比 %');
 await fill(p,'pricingValue','10');await p.locator('dialog [name^="unit_"]').fill('100');await fill(p,'fee','5');
 assert.match(await p.locator('#due').textContent(),/HK\$95\b/);
 await p.locator('dialog [name=payment]').selectOption('已付款');
 await p.getByRole('button',{name:'確認開單'}).click();
 await p.locator('#error').filter({hasText:'請填寫折扣或指定成交價原因'}).waitFor();
 await fill(p,'pricingReason','合成熟客優惠');
 for(const width of [320,360,390,430,768,1024,1366]){
  await p.setViewportSize({width,height:844});
  assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),width+'px discount checkout overflows');
 }
 await p.setViewportSize({width:1366,height:900});
 await p.getByRole('button',{name:'確認開單'}).click();
 await p.getByText('成交價及折扣',{exact:true}).waitFor();
 await p.getByText('成交價及折扣',{exact:true}).click();
 assert.match(await p.locator('dialog').innerText(),/合成熟客優惠/);
 const discountDoc=await snapshot(p),discountOrder=discountDoc.orders.find(o=>o.customer==='@discount-browser');
 assert.equal(discountOrder.total,9500);assert.equal(discountOrder.lines[0].price,12000);
 assert.equal(discountOrder.pricing.lines[0].net,9000);assert.equal(discountOrder.pricing.discount,1000);
 assert.equal(discountDoc.money.filter(m=>m.order===discountOrder.id).length,1);
 assert.equal(discountDoc.money.find(m=>m.order===discountOrder.id).amount,9500);
 await p.locator('dialog .shop-details summary').filter({hasText:'更多操作及歷史紀錄'}).click();
 await p.getByRole('button',{name:'記錄全額退款'}).click();await p.locator('dialog button[type=submit]').click();
 await p.locator('dialog').waitFor({state:'hidden'});
 const discountRefund=await snapshot(p);
 assert.equal(discountRefund.orders.find(o=>o.id===discountOrder.id).state,'refunded');
 assert.equal(discountRefund.money.filter(m=>m.order===discountOrder.id).reduce((sum,m)=>sum+m.amount,0),0);
 assert.equal(discountRefund.items.find(i=>i.id===discountOrder.lines[0].id).stock,3);
 console.log('PASS gated discount checkout, reason, seven viewport widths and refund reconciliation');
 const e04Before=await snapshot(p),e04Source=e04Before.items.find(i=>i.name==='折扣驗收貨品');assert.ok(e04Source);
 await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();
 await p.locator('#find').fill('折扣驗收貨品');await p.getByRole('button',{name:'查看 折扣驗收貨品',exact:true}).click();
 await p.getByRole('button',{name:'複製貨品',exact:true}).click();await heading(p,'複製貨品');await p.locator('dialog .spec-label').fill('版本');await p.locator('dialog .spec-value').fill('複本');await p.locator('dialog .product-details summary').filter({hasText:'貨號、成本及補貨設定'}).click();
 assert.equal(await p.locator('dialog [name=sku]').inputValue(),'');assert.equal(await p.locator('dialog [name=stock]').inputValue(),'');assert.equal(await p.locator('dialog [name=barcode]').inputValue(),'');
 assert.equal(await p.locator('dialog [name=name]').inputValue(),e04Source.name);assert.equal(await p.locator('dialog [name=price]').inputValue(),'120');
 await fill(p,'sku',e04Source.sku);await fill(p,'stock','2');await p.locator('dialog button[type=submit]').click();
 await p.locator('dialog #error').filter({hasText:'重複'}).waitFor();
 await p.setViewportSize({width:390,height:844});assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),'copy dialog mobile overflow');await p.setViewportSize({width:1366,height:900});
 await fill(p,'name','折扣驗收貨品複本');await fill(p,'sku','COPY-DISC-1');await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e04After=await snapshot(p),e04Copy=e04After.items.find(i=>i.name==='折扣驗收貨品複本');assert.ok(e04Copy);assert.notEqual(e04Copy.id,e04Source.id);assert.equal(e04Copy.sku,'COPY-DISC-1');assert.equal(e04Copy.stock,2);assert.equal(e04Copy.barcode||'','');assert.equal(e04After.orders.some(o=>o.lines.some(l=>l.id===e04Copy.id)),false);
 console.log('PASS duplicated product starts without SKU/stock/barcode, rejects duplicate SKU and works on mobile');
 const e05Base=await snapshot(p),e05Source=e05Base.items.find(i=>i.name==='折扣驗收貨品');assert.ok(e05Source);
 await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();await p.locator('#find').fill('折扣驗收貨品');await p.getByRole('button',{name:'查看 折扣驗收貨品',exact:true}).click();
 await p.getByRole('button',{name:'批量建立規格',exact:true}).click();await heading(p,'批量建立規格');await fill(p,'prefix','E05');await fill(p,'values0','黑，白');await fill(p,'values1','S，M');await p.locator('dialog button[type=submit]').click();await heading(p,'確認新增 4 款');
 await fill(p,'price0','180');await fill(p,'cost0','50');
 await p.setViewportSize({width:390,height:844});assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),'variant preview mobile overflow');await p.setViewportSize({width:1366,height:900});
 await p.locator('dialog [data-do=close]').click();await p.locator('dialog').waitFor({state:'hidden'});assert.equal((await snapshot(p)).items.length,e05Base.items.length);
 console.log('PASS variant batch preview price/cost edit, mobile layout and cancel without writes');
 await p.getByRole('button',{name:'查看 折扣驗收貨品',exact:true}).click();await p.getByRole('button',{name:'批量建立規格',exact:true}).click();await heading(p,'批量建立規格');await fill(p,'prefix','E05S');await fill(p,'values0','灰，藍');await fill(p,'values1','L，XL');await p.locator('dialog button[type=submit]').click();await heading(p,'確認新增 4 款');
 await p.evaluate(async sourceId=>{const latest=await cloud('/api/shop');const file=structuredClone(latest.file);const src=file.data.items.find(i=>i.id===sourceId);if(!src)throw Error('source missing');src.name='折扣驗收貨品 · 其他裝置更新';await cloud('/api/shop','PUT',{file,revision:latest.revision,operation_id:newOpId(),public_orders:publicOrders(file.data)})},e05Source.id);
 await p.locator('dialog button[type=submit]').click();await p.locator('dialog #error').filter({hasText:'其他裝置更新'}).waitFor();assert.equal((await snapshot(p)).items.length,e05Base.items.length);
 console.log('PASS variant batch is atomic against a stale concurrent preview');
 await p.reload();await p.locator('nav [data-do="tab:8"]').waitFor();await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();
 const e05Reloaded=await snapshot(p),e05Source2=e05Reloaded.items.find(i=>i.id===e05Source.id);assert.ok(e05Source2);assert.match(e05Source2.name,/其他裝置更新/);assert.equal(e05Reloaded.items.length,e05Base.items.length);
 await p.locator('#find').fill('折扣驗收貨品');await p.getByRole('button',{name:'查看 '+e05Source2.name,exact:true}).click();await p.getByRole('button',{name:'批量建立規格',exact:true}).click();await heading(p,'批量建立規格');
 await fill(p,'prefix','E05');await fill(p,'values0','黑，白');await fill(p,'values1','S，M');await p.locator('dialog button[type=submit]').click();await heading(p,'確認新增 4 款');await fill(p,'price0','180');await fill(p,'cost0','50');await fill(p,'sku1',e05Source2.sku);
 await p.locator('dialog button[type=submit]').click();await p.locator('dialog #error').filter({hasText:'重複'}).waitFor();assert.equal((await snapshot(p)).items.length,e05Reloaded.items.length);
 await fill(p,'sku1','E05-02');await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e05After=await snapshot(p),e05Made=e05After.items.filter(i=>String(i.sku).startsWith('E05-'));assert.equal(e05Made.length,4);assert.equal(e05After.items.length,e05Reloaded.items.length+4);const e05First=e05Made.find(i=>i.sku==='E05-01');assert.equal(e05First.price,18000);assert.equal(e05First.cost,5000);
 console.log('PASS variant batch atomic duplicate rejection, price/cost editing and success');
 const e06Before=await snapshot(p),e06Source=e06Before.items.find(i=>i.id===e05Source.id);assert.ok(e06Source);
 const e06Order=e06Before.orders.find(o=>o.customer==='@discount-browser');assert.ok(e06Order);assert.equal(e06Order.lines.find(l=>l.id===e06Source.id).price,12000);
 await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockView:grid"]').click();await p.locator('#find').fill(e06Source.sku);await p.locator('[data-do="bulkPrices"]').click();await heading(p,'批量修改售價及成本');
 await p.locator('dialog [name=adjustMode]').selectOption('固定差額');await fill(p,'adjustValue','-10');await fill(p,'c0','45');await p.locator('dialog button[type=submit]').click();await heading(p,'確認批量改價');
 const e06Preview=await p.locator('dialog').innerText();assert.match(e06Preview,/售價 HK\$120 → HK\$110/);assert.match(e06Preview,/成本 未確認 → HK\$45/);
 await p.setViewportSize({width:390,height:844});assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),'bulk price confirm mobile overflow');await p.setViewportSize({width:1366,height:900});
 await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e06After=await snapshot(p),e06Changed=e06After.items.find(i=>i.id===e06Source.id);assert.equal(e06Changed.price,11000);assert.equal(e06Changed.cost,4500);const e06OrderAfter=e06After.orders.find(o=>o.id===e06Order.id);assert.deepEqual(e06OrderAfter.lines,e06Order.lines);assert.equal(e06OrderAfter.total,e06Order.total);
 console.log('PASS bulk price/cost preview and mobile update keep historical order snapshots');
 await p.locator('[data-do="bulkPrices"]').click();await heading(p,'批量修改售價及成本');await p.locator('dialog [name=adjustMode]').selectOption('固定差額');await fill(p,'adjustValue','-5');await p.locator('dialog button[type=submit]').click();await heading(p,'確認批量改價');
 await p.evaluate(async sourceId=>{const latest=await cloud('/api/shop');const file=structuredClone(latest.file);const src=file.data.items.find(i=>i.id===sourceId);if(!src)throw Error('source missing');src.price=12500;await cloud('/api/shop','PUT',{file,revision:latest.revision,operation_id:newOpId(),public_orders:publicOrders(file.data)})},e06Source.id);
 await p.locator('dialog button[type=submit]').click();await p.locator('dialog #error').filter({hasText:/其他裝置更新|貨品已更新，請重新預覽/}).waitFor();
 const e06Stale=await snapshot(p),e06StaleItem=e06Stale.items.find(i=>i.id===e06Source.id);assert.equal(e06StaleItem.price,12500);assert.equal(e06StaleItem.cost,4500);
 console.log('PASS bulk price preview blocks stale overwrite after concurrent update');
 await p.reload();await p.locator('nav [data-do="tab:8"]').waitFor();await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.locator('[data-do="stockReset"]').click();
 await p.locator('[data-do="groupManager"]').click();await heading(p,'分類、標籤及供應商');await p.locator('dialog [data-do="newGroup:category"]').click();await heading(p,'新增分類');await fill(p,'name','E01 分類');await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 await p.locator('[data-do="groupManager"]').click();await heading(p,'分類、標籤及供應商');await p.locator('dialog [data-do="newGroup:tag"]').click();await heading(p,'新增標籤');await fill(p,'name','E01 標籤');await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e01Seed=await snapshot(p),e01Cat=e01Seed.catalogGroups.find(g=>g.name==='E01 分類'),e01Tag=e01Seed.catalogGroups.find(g=>g.name==='E01 標籤');assert.ok(e01Cat&&e01Tag);assert.equal(e01Cat.type,'category');assert.equal(e01Tag.type,'tag');
 const e01A=e01Seed.items.find(i=>i.sku==='E05-01'),e01B=e01Seed.items.find(i=>i.sku==='E05-02');assert.ok(e01A&&e01B);
 async function e01set(item,withTag){await p.locator('#find').fill(item.sku);await p.locator('[data-do="detail:'+item.id+'"]').first().click();await p.locator('dialog [data-do="edit:'+item.id+'"]').click();await heading(p,'修改貨品及補貨');await p.locator('dialog .product-details summary').filter({hasText:'分類、標籤及供應商'}).click();await p.locator('dialog [name=group_category]').selectOption(e01Cat.id);if(withTag)await p.locator('dialog [name="tag_'+e01Tag.id+'"]').check();await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});}
 await e01set(e01A,true);await e01set(e01B,false);
 const e01After=await snapshot(p),e01A2=e01After.items.find(i=>i.id===e01A.id),e01B2=e01After.items.find(i=>i.id===e01B.id);assert.ok(e01A2.groupIds.includes(e01Cat.id)&&e01A2.groupIds.includes(e01Tag.id));assert.ok(e01B2.groupIds.includes(e01Cat.id)&&!e01B2.groupIds.includes(e01Tag.id));
 await p.locator('[data-do="stockReset"]').click();await p.locator('summary').filter({hasText:'分類、標籤及供應商篩選'}).click();await p.locator('[data-do="groupFilter:'+e01Cat.id+'"]').click();await p.waitForFunction(()=>document.querySelector('#stockCount').textContent.startsWith('2 款'));await p.locator('[data-do="groupFilter:'+e01Tag.id+'"]').click();await p.waitForFunction(()=>document.querySelector('#stockCount').textContent.startsWith('1 款'));
 await p.setViewportSize({width:390,height:844});assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'group filters mobile overflow');assert.equal(await p.locator('[data-do="groupFilter:'+e01Cat.id+'"]').getAttribute('aria-pressed'),'true');assert.equal(await p.locator('[data-do="groupFilter:'+e01Tag.id+'"]').getAttribute('aria-pressed'),'true');await p.setViewportSize({width:1366,height:900});
 console.log('PASS category/tag multi-select filter narrows to the intersection and works on mobile');
 await p.locator('[data-do="stockReset"]').click();await p.locator('[data-do="groupManager"]').click();await heading(p,'分類、標籤及供應商');await p.locator('dialog [data-do="newGroup:supplier"]').click();await heading(p,'新增供應商');await fill(p,'name','E19 供應商');await fill(p,'contact','e19@example.test');await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e19Seed=await snapshot(p),e19Sup=e19Seed.catalogGroups.find(g=>g.name==='E19 供應商');assert.ok(e19Sup);assert.equal(e19Sup.contact,'e19@example.test');
 await p.locator('#find').fill(e01A.sku);await p.locator('[data-do="detail:'+e01A.id+'"]').first().click();await p.locator('dialog [data-do="edit:'+e01A.id+'"]').click();await heading(p,'修改貨品及補貨');await p.locator('dialog .product-details summary').filter({hasText:'分類、標籤及供應商'}).click();await p.locator('dialog [name=group_supplier]').selectOption(e19Sup.id);await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'});
 const e19After=await snapshot(p),e19Item=e19After.items.find(i=>i.id===e01A.id);assert.ok(e19Item.groupIds.includes(e19Sup.id));assert.equal(e19Item.sku,e01A.sku);
 await p.locator('[data-do="groupManager"]').click();await heading(p,'分類、標籤及供應商');assert.ok((await p.locator('dialog').innerText()).includes('e19@example.test'));
 const [supCsv]=await Promise.all([p.waitForEvent('download'),p.locator('[data-do="suppliersCsv"]').click()]);assert.match(supCsv.suggestedFilename(),/^suppliers-\d{4}-\d{2}-\d{2}\.csv$/);const supCsvText=fs.readFileSync(await supCsv.path(),'utf8');assert.match(supCsvText,/E19 供應商/);assert.match(supCsvText,/e19@example\.test/);assert.match(supCsvText,/E05-01/);
 await p.locator('dialog [data-do=close]').click();console.log('PASS owner supplier contact visibility and scoped supplier CSV export');
 await p.locator('nav [data-do="tab:3"]').click();await heading(p,'營運報表');await p.locator('[data-do=intelligence]').click();await heading(p,'智能補貨與銷售預測');assert.match(await p.locator('dialog').innerText(),/少於 14 日或 3 個有銷售的日子時/);
 const e20Card=p.locator('dialog .panel').filter({hasText:'E05-02'});await e20Card.waitFor();const e20Text=await e20Card.innerText();assert.match(e20Text,/預測樣本不足/);assert.match(e20Text,/建議補貨/);assert.match(e20Text,/成本未確認/);
 const [forecastCsv]=await Promise.all([p.waitForEvent('download'),p.locator('dialog [data-do=forecastCsv]').click()]);assert.match(forecastCsv.suggestedFilename(),/^Tallymint-reorder-\d{4}-\d{2}-\d{2}\.csv$/);const forecastCsvText=fs.readFileSync(await forecastCsv.path(),'utf8');assert.match(forecastCsvText,/E05-02/);assert.match(forecastCsvText,/樣本不足/);
 await p.locator('dialog [data-do=close]').click();console.log('PASS restock intelligence surfaces insufficient-history and unknown-cost states with CSV');
 await p.locator('nav [data-do="tab:1"]').click();await heading(p,'訂單管理');await p.locator('#orderFind').fill('');await p.locator('[data-do="order:'+e06Order.id+'"]').first().click();await p.locator('dialog .shop-details summary').filter({hasText:'更多操作及歷史紀錄'}).click();await p.locator('dialog [data-do="repeatBasket:'+e06Order.id+'"]').click();await heading(p,'複製為新草稿');
 assert.match(await p.locator('dialog').innerText(),/現價小計 HK\$125/);await p.locator('dialog button[type=submit]').click();await p.getByRole('dialog',{name:'本張訂單'}).waitFor();
 await p.setViewportSize({width:390,height:844});await p.reload();await heading(p,'快速開單');
 const restoredStrip=p.locator('.cart-strip [data-do=basket]');await restoredStrip.waitFor();assert.match(await restoredStrip.innerText(),/購物籃/);await restoredStrip.click();await p.getByRole('dialog',{name:'本張訂單'}).waitFor();assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),'reloaded basket mobile overflow');assert.match(await p.locator('dialog').innerText(),/HK\$125/);
 await p.locator('dialog [data-do=close]').click();await p.setViewportSize({width:1366,height:900});console.log('PASS reload restores copied checkout draft and mobile basket review');
 const f24Picks=await p.evaluate(()=>{const full=o=>['paid','sent'].includes(o.state)&&paymentSummary(d,o).received===o.total&&paymentSummary(d,o).refunded===0;const paid=d.orders.filter(full).sort((a,b)=>b.lines.length-a.lines.length)[0],nonReceipt=d.orders.find(o=>o.state==='hold'&&o.until>Date.now())||d.orders.find(o=>o.state==='unpaid')||d.orders.find(o=>!['paid','sent'].includes(o.state));return {paid:paid?.id,nonReceipt:nonReceipt?.id,nonReceiptState:nonReceipt?.state}});
 assert.ok(f24Picks.paid,'need paid receipt');assert.ok(f24Picks.nonReceipt,'need non-receipt document');
 await p.evaluate(()=>{window.__f24Print=window.print;window.__f24Remove=Element.prototype.remove;window.print=()=>{}});
 async function f24print(id,withMobile){await p.evaluate(async orderId=>{await dispatch('orderDocument:'+orderId)},id);await p.evaluate(()=>{Element.prototype.remove=function(){if(this.classList?.contains('print-report'))return;return window.__f24Remove.call(this)}});await p.locator('dialog [data-do=printReport]').click();const report=p.locator('.print-report').last(),printed=await report.innerText();assert.match(printed,/HKD/);assert.match(printed,/HK\$/);assert.ok(!printed.includes('內部備註'));assert.ok(!printed.includes('客戶自助查單'));assert.ok(!printed.includes('收件人'));assert.ok(!printed.includes('訂單時間線'));assert.ok(!printed.includes('更多操作及歷史紀錄'));assert.equal(await p.locator('.print-report button,.print-report input,.print-report select,.print-report textarea').count(),0);await p.evaluate(()=>document.body.classList.add('printing'));await p.emulateMedia({media:'print'});assert.equal(await report.evaluate(el=>getComputedStyle(el).display),'block');assert.ok(await report.locator('.line').count()>0);assert.equal(await report.locator('.line').first().evaluate(el=>getComputedStyle(el).breakInside),'avoid');if(withMobile){await p.setViewportSize({width:390,height:844});assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile print overflow')}const pdf=await p.pdf({format:'A4',printBackground:true});assert.equal(pdf.subarray(0,5).toString(),'%PDF-');assert.ok(pdf.length>3000);await p.emulateMedia({media:'screen'});await p.evaluate(()=>{Element.prototype.remove=window.__f24Remove;document.querySelector('.print-report')?.remove();document.body.classList.remove('printing')});if(withMobile)await p.setViewportSize({width:1366,height:900});await p.locator('dialog [data-do=close]').click();return printed}
 await p.evaluate(async id=>{await dispatch('orderDocument:'+id)},f24Picks.paid);assert.equal(await p.locator('#modal-title').innerText(),'收款收據');const paidDoc=await p.locator('dialog').innerText();assert.match(paidDoc,/已收 HK\$/);assert.match(paidDoc,/按店舖已登記的收款紀錄發出/);const printedPaid=await f24print(f24Picks.paid,false);assert.match(printedPaid,/收款收據/);assert.match(printedPaid,/已收 HK\$/);
 await p.evaluate(async id=>{await dispatch('orderDocument:'+id)},f24Picks.nonReceipt);assert.notEqual(await p.locator('#modal-title').innerText(),'收款收據');const nonReceiptDoc=await p.locator('dialog').innerText();assert.match(nonReceiptDoc,/此文件不代表已收齊款項/);const printedNon=await f24print(f24Picks.nonReceipt,true);assert.match(printedNon,/此文件不代表已收齊款項/);
 await p.evaluate(()=>{window.print=window.__f24Print});console.log('PASS receipt/unpaid print document, privacy-minimal A4 PDF and mobile print layout');
 await p.locator('nav [data-do="tab:3"]').click();await heading(p,'營運報表');
 async function l09range(from,to){await p.locator('[data-do="dateRange"]').click();await fill(p,'from',from);await fill(p,'to',to);await p.locator('dialog button[type=submit]').click();await p.locator('dialog').waitFor({state:'hidden'})}
 await l09range('2020-12-31','2021-01-01');assert.ok((await p.locator('main').innerText()).includes('2020-12-31 至 2021-01-01'));assert.match(await p.locator('main').innerText(),/未有已付款訂單/);assert.match(await p.locator('main').innerText(),/未有收支/);
 await p.getByRole('button',{name:'渠道分析',exact:true}).click();const l09EmptyChannel=p.getByRole('dialog',{name:'按銷售渠道'});await l09EmptyChannel.waitFor();assert.ok((await l09EmptyChannel.innerText()).includes('2020-12-31 至 2021-01-01'));assert.match(await l09EmptyChannel.innerText(),/期間未有正式訂單或收支/);assert.equal(await l09EmptyChannel.getByRole('button',{name:'匯出渠道 CSV',exact:true}).count(),0);await l09EmptyChannel.locator('[data-do=close]').click();
 await p.getByRole('button',{name:'進階分析',exact:true}).click();const l09EmptyAna=p.getByRole('dialog',{name:'進階營運分析'});await l09EmptyAna.waitFor();assert.ok((await l09EmptyAna.innerText()).includes('2020-12-31 至 2021-01-01'));const [l09EmptyCsv]=await Promise.all([p.waitForEvent('download'),l09EmptyAna.getByRole('button',{name:'匯出分析 CSV',exact:true}).click()]);assert.equal(l09EmptyCsv.suggestedFilename(),'analytics-2020-12-31_2021-01-01.csv');const l09EmptyText=fs.readFileSync(await l09EmptyCsv.path(),'utf8');assert.ok(l09EmptyText.includes('"2020-12-31 至 2021-01-01","實收（訂單）","0"'));await l09EmptyAna.locator('[data-do=close]').click();
 const l09Today=await p.evaluate(()=>day()),l09From='2020-01-01',l09Label=l09From+' 至 '+l09Today;await l09range(l09From,l09Today);assert.ok((await p.locator('main').innerText()).includes(l09Label));assert.doesNotMatch(await p.locator('main').innerText(),/未有已付款訂單/);await p.getByRole('button',{name:'渠道分析',exact:true}).click();const l09BroadChannel=p.getByRole('dialog',{name:'按銷售渠道'});await l09BroadChannel.waitFor();assert.ok((await l09BroadChannel.innerText()).includes(l09Label));const [l09BroadCsv]=await Promise.all([p.waitForEvent('download'),l09BroadChannel.getByRole('button',{name:'匯出渠道 CSV',exact:true}).click()]);assert.equal(l09BroadCsv.suggestedFilename(),'sales-channels-'+l09From+'_'+l09Today+'.csv');const l09BroadText=fs.readFileSync(await l09BroadCsv.path(),'utf8');assert.ok(l09BroadText.includes(l09Label));await l09BroadChannel.locator('[data-do=close]').click();
 console.log('PASS cross-year date range empty state and analytics/channel exports use the same range');
 await p.getByRole('button',{name:'進階分析',exact:true}).click();await p.getByRole('button',{name:'本月與上月',exact:true}).click();const l10Compare=p.getByRole('dialog',{name:'本月與上月比較'});await l10Compare.waitFor();const l10Text=await l10Compare.innerText();assert.match(l10Text,/香港時間 · 本月至今天對比上月全月/);assert.match(l10Text,/未有可比較基數/);assert.doesNotMatch(l10Text,/NaN|Infinity/);await l10Compare.locator('[data-do=close]').click();
 await p.evaluate(()=>{window.__l10Now=Date.now;Date.now=()=>Date.UTC(2026,11,31,16,30)});await p.getByRole('button',{name:'進階分析',exact:true}).click();await p.getByRole('button',{name:'本月與上月',exact:true}).click();const l10Year=p.getByRole('dialog',{name:'本月與上月比較'});await l10Year.waitFor();const l10YearText=await l10Year.innerText();assert.ok(l10YearText.includes('2027-01 HK$0'));assert.ok(l10YearText.includes('2026-12 HK$'));assert.doesNotMatch(l10YearText,/NaN|Infinity/);await p.evaluate(()=>{Date.now=window.__l10Now});await l10Year.locator('[data-do=close]').click();console.log('PASS month comparison zero-denominator and HKT New Year boundary');
 const l11Year=await p.evaluate(()=>String(reportRange?.to||period).slice(0,4));await p.getByRole('button',{name:'進階分析',exact:true}).click();await p.getByRole('button',{name:'年度總結',exact:true}).click();const l11Dialog=p.getByRole('dialog',{name:l11Year+' 年營運總結'});await l11Dialog.waitFor();const l11Text=await l11Dialog.innerText();assert.ok(l11Text.includes(l11Year+'-01'));assert.ok(l11Text.includes(l11Year+'-12'));
 const l11Expected=await p.evaluate(y=>{const rows=annualSummary(d,y),s=advancedStats(d,y),sums={received:0n,refunds:0n,revenue:0n,manualIn:0n,expenses:0n};for(const r of rows)for(const k in sums)sums[k]+=r[k];return {sums:Object.fromEntries(Object.entries(sums).map(([k,v])=>[k,v.toString()])),summary:{received:s.received.toString(),refunds:s.refunds.toString(),revenue:s.revenue.toString(),manualIn:s.manualIn.toString(),expenses:[...s.expenses.values()].reduce((a,v)=>a+v,0n).toString()}}},l11Year);assert.deepEqual(l11Expected.sums,l11Expected.summary);
 const [l11Csv]=await Promise.all([p.waitForEvent('download'),l11Dialog.getByRole('button',{name:'匯出全年 CSV',exact:true}).click()]);assert.equal(l11Csv.suggestedFilename(),'annual-'+l11Year+'.csv');const l11CsvText=fs.readFileSync(await l11Csv.path(),'utf8').replace(/^\ufeff/,'').trimEnd();const l11Lines=l11CsvText.split(/\r?\n/);assert.equal(l11Lines.length,13);const l11Cells=line=>line.slice(1,-1).split('","');const l11Rows=l11Lines.slice(1).map(l11Cells);assert.deepEqual(l11Rows.map(r=>r[0]),Array.from({length:12},(_,i)=>l11Year+'-'+String(i+1).padStart(2,'0')));const l11Sum=i=>String(l11Rows.reduce((a,r)=>a+Number(r[i]),0));assert.equal(l11Sum(1),l11Expected.sums.revenue);assert.equal(l11Sum(2),l11Expected.sums.received);assert.equal(l11Sum(3),l11Expected.sums.refunds);assert.equal(l11Sum(4),l11Expected.sums.manualIn);assert.equal(l11Sum(5),l11Expected.sums.expenses);await l11Dialog.locator('[data-do=close]').click();console.log('PASS annual summary 12 months and CSV reconcile with full-year advancedStats');
 const l12Label=await p.evaluate(()=>periodLabel());await p.getByRole('button',{name:'進階分析',exact:true}).click();const l12Dialog=p.getByRole('dialog',{name:'進階營運分析'});await l12Dialog.waitFor();const l12Screen=await l12Dialog.innerText();assert.ok(l12Screen.includes(l12Label));await p.evaluate(()=>{window.__l12Print=window.print;window.print=()=>{};window.__l12Remove=Element.prototype.remove;Element.prototype.remove=function(){if(this.classList?.contains('print-report'))return;return window.__l12Remove.call(this)}});await p.locator('dialog [data-do=printReport]').click();const l12Report=p.locator('.print-report').last(),l12Text=await l12Report.innerText();assert.ok(l12Text.includes(l12Label));assert.match(l12Text,/HKD/);assert.match(l12Text,/香港時間/);assert.match(l12Text,/實收（訂單）/);assert.doesNotMatch(l12Text,/收件人|電話|電郵|地址／取件點/);assert.equal(await p.locator('.print-report button,.print-report input,.print-report select,.print-report textarea').count(),0);await p.evaluate(()=>document.body.classList.add('printing'));await p.emulateMedia({media:'print'});const l12Pdf=await p.pdf({format:'A4',printBackground:true});const l12Pages=(l12Pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)||[]).length;assert.ok(l12Pages>1,'expected multi-page A4 report PDF, got '+l12Pages);assert.equal(await p.locator('.print-report .line').first().evaluate(el=>getComputedStyle(el).breakInside),'avoid');await p.emulateMedia({media:'screen'});await p.evaluate(()=>{Element.prototype.remove=window.__l12Remove;document.querySelector('.print-report')?.remove();document.body.classList.remove('printing');window.print=window.__l12Print});await p.locator('dialog [data-do=close]').click();console.log('PASS filtered operating report A4 PDF multi-page without sensitive fields');
 await p.getByRole('button',{name:'進階分析',exact:true}).click();await p.getByRole('button',{name:'目前庫存價值',exact:true}).click();const l16Dialog=p.getByRole('dialog',{name:'目前庫存價值'});await l16Dialog.waitFor();const l16Expected=await p.evaluate(()=>{const v=currentValuation(d);return {rows:v.rows.map(r=>[r.sku,r.name,String(r.stock),String(r.hold),String(r.sellable),r.amount===null?'':r.amount.toString()])}});const l16Day=await p.evaluate(()=>day());const [l16Csv]=await Promise.all([p.waitForEvent('download'),l16Dialog.getByRole('button',{name:'匯出庫存估值 CSV',exact:true}).click()]);assert.equal(l16Csv.suggestedFilename(),'valuation-'+l16Day+'.csv');const l16Text=fs.readFileSync(await l16Csv.path(),'utf8');const l16Parsed=await p.evaluate(text=>readCSV(text),l16Text);assert.deepEqual(l16Parsed[0],['SKU','貨品','實物','已預留','可售','現貨成本（港仙）']);assert.deepEqual(l16Parsed.slice(1),l16Expected.rows);assert.ok(l16Expected.rows.some(r=>r[5]===''));assert.ok(l16Expected.rows.some(r=>Number(r[3])>0));await l16Dialog.locator('[data-do=close]').click();console.log('PASS inventory valuation CSV matches every row including preorder reservations and unknown cost gaps');
 const l08Expected=await p.evaluate(()=>{const s=advancedStats(d,activePeriod());return {known:String(s.knownCustomers),repeat:String(s.repeatCustomers),unknown:String(s.unknownCustomerOrders)}});await p.getByRole('button',{name:'進階分析',exact:true}).click();const l08Dialog=p.getByRole('dialog',{name:'進階營運分析'});await l08Dialog.waitFor();const l08Text=await l08Dialog.innerText();assert.match(l08Text,new RegExp('已識別買家\\s*'+l08Expected.known));assert.match(l08Text,new RegExp('期間買家中購買多於一次\\s*'+l08Expected.repeat));assert.match(l08Text,new RegExp('未識別訂單\\s*'+l08Expected.unknown));const [l08Csv]=await Promise.all([p.waitForEvent('download'),l08Dialog.getByRole('button',{name:'匯出分析 CSV',exact:true}).click()]);const l08Parsed=await p.evaluate(text=>readCSV(text),fs.readFileSync(await l08Csv.path(),'utf8'));const l08Value=label=>{const row=l08Parsed.find(r=>r[0]===label);assert.ok(row,'missing export label '+label);return row[1]};assert.equal(l08Value('已識別買家'),l08Expected.known);assert.equal(l08Value('重複購買買家'),l08Expected.repeat);assert.equal(l08Value('未識別訂單'),l08Expected.unknown);await l08Dialog.locator('[data-do=close]').click();console.log('PASS repeat-customer metrics and analytics CSV agree with stable-ID period stats');
 const l13Zero=await p.evaluate(()=>{let i=d.items.find(x=>x.costKnown===true&&x.cost===0);if(!i){i=d.items.find(x=>!x.archived&&x.stock>0);if(!i)throw Error('need item for L13');i.cost=0;i.costKnown=true}return i.sku});const [l13Csv]=await Promise.all([p.waitForEvent('download'),p.evaluate(()=>csvOut('stockcsv'))]);assert.match(l13Csv.suggestedFilename(),/^stockcsv-\d{4}-\d{2}-\d{2}\.csv$/);const l13Text=fs.readFileSync(await l13Csv.path(),'utf8');const l13Parsed=await p.evaluate(text=>readCSV(text),l13Text);const l13Head=l13Parsed[0],l13Flag=l13Head.indexOf('成本已核實');assert.equal(l13Head.at(-1),'成本已核實');assert.ok(l13Flag>=0);const l13Row=l13Parsed.find(r=>r[0]===l13Zero);assert.ok(l13Row);assert.equal(l13Row[l13Flag],'是');const l13Round=await p.evaluate(({text,sku})=>{const source=parseImportCSV(text),mapping=guessImportMapping(source.columns),preview=previewImport(d,source,mapping,true),zi=preview.data?.items.find(i=>i.sku===sku);return {map:mapping[21],col:source.columns.indexOf('成本已核實'),ok:!!preview.data,known:zi?.costKnown===true}}, {text:l13Text,sku:l13Zero});assert.equal(l13Round.col,l13Round.map);assert.equal(l13Round.ok,true);assert.equal(l13Round.known,true);console.log('PASS stock CSV exports cost-known flag and import mapping round-trips confirmed zero cost');
 const g10Hint=await p.evaluate(()=>{const originalOptions=signupOptions,backup=structuredClone(d);signupOptions={...signupOptions,customers:true};const host=document.createElement('div');host.id='g10Host';try{let target=(d.customers||[]).find(c=>c.phone&&c.name!=='已清除客戶');if(!target)target=saveCustomer(d,null,{name:'G10 Similar',phone:'90001234'});host.innerHTML='<form>'+customerPicker(true)+'<select name="ship"><option>自取</option><option>順豐送貨</option></select></form>';document.body.append(host);const form=host.querySelector('form');bindCustomerPicker(form,'');const picker=form.querySelector('[name=customerPick]');picker.value='__new__';picker.dispatchEvent(new Event('change',{bubbles:true}));const nm=form.querySelector('[name=customer]');nm.value=target.name;nm.dispatchEvent(new Event('input',{bubbles:true}));const w=form.querySelector('#customerMatchWarning'),text=w.innerText,box=w.querySelector('[name=keepDistinct]'),leak=!!target.phone&&text.includes(target.phone);nm.value='G10 無相似 '+Date.now();nm.dispatchEvent(new Event('input',{bubbles:true}));const cleared=w.innerText.trim()==='';return {text,box:!!box,required:!!box?.required,leak,cleared}}finally{host.remove();signupOptions=originalOptions;d=backup}});
 assert.match(g10Hint.text,/相似檔案/);assert.equal(g10Hint.box,true);assert.equal(g10Hint.required,true);assert.equal(g10Hint.leak,false);assert.equal(g10Hint.cleared,true);console.log('PASS new-order customer entry shows similar names, requires confirmation, and hides contact details');
 const l03Info=await p.evaluate(()=>{window.__l03Saved={d,reportRange,signupOptions};signupOptions={...signupOptions,sales_channels:true};d=blank('L03 temp');d.salesChannels=[{id:'l03c',name:'改名後',archived:true}];d.orders=[{id:'l03o',number:'L03-1',at:Date.UTC(2027,0,2),state:'sent',paymentVersion:1,total:1000,fee:100,lines:[{id:'l03i',sku:'L03',name:'L03',qty:1,cost:100,costKnown:true}],salesChannel:{id:'l03c',name:'原名'}}];d.money=[{order:'l03o',date:'2027-01-02',amount:1000,method:'現金',note:'L03'}];reportRange={from:'2027-01-01',to:'2027-01-31'};const stats=salesChannelStats(d,activePeriod()).find(r=>r.id==='l03c');if(!stats)return null;return {id:'l03c',oldName:'原名',newName:'改名後',expected:{orders:stats.orders,revenue:stats.revenue.toString(),received:stats.received.toString(),refunds:stats.refunds.toString(),margin:(stats.unknownCostUnits||stats.unallocatedRefund)?'':stats.margin.toString(),unknown:stats.unknownCostUnits,net:(stats.received-stats.refunds).toString(),discount:stats.discount.toString(),due:stats.due.toString(),preorders:stats.preorders}}});
 try{assert.ok(l03Info&&!l03Info.missing,'custom channel with snapshot order required');const [l03Csv]=await Promise.all([p.waitForEvent('download'),p.evaluate(()=>exportSalesChannels())]);assert.equal(l03Csv.suggestedFilename(),'sales-channels-2027-01-01_2027-01-31.csv');const l03Parsed=await p.evaluate(text=>readCSV(text),fs.readFileSync(await l03Csv.path(),'utf8'));const l03Row=l03Parsed.find(r=>r[1]===l03Info.id&&r[2]===l03Info.oldName);assert.ok(l03Row,'CSV must keep checkout snapshot name '+l03Info.oldName);assert.ok(!l03Parsed.some(r=>r[1]===l03Info.id&&r[2]===l03Info.newName));assert.equal(l03Row[2],l03Info.oldName);assert.equal(l03Row[3],String(l03Info.expected.orders));assert.equal(l03Row[4],l03Info.expected.revenue);assert.equal(l03Row[5],l03Info.expected.received);assert.equal(l03Row[6],l03Info.expected.refunds);assert.equal(l03Row[7],l03Info.expected.margin);assert.equal(l03Row[8],String(l03Info.expected.unknown));assert.equal(l03Row[9],l03Info.expected.net);assert.equal(l03Row[10],l03Info.expected.discount);assert.equal(l03Row[11],l03Info.expected.due);assert.equal(l03Row[12],String(l03Info.expected.preorders));console.log('PASS channel CSV keeps checkout snapshot label and reconciles after catalog rename')}finally{await p.evaluate(()=>{const s=window.__l03Saved;d=s.d;reportRange=s.reportRange;signupOptions=s.signupOptions;delete window.__l03Saved})}
 await p.evaluate(()=>dispatch('customerExport'));const g13Dialog=p.getByRole('dialog',{name:'匯出客戶資料'});await g13Dialog.waitFor();assert.match(await g13Dialog.innerText(),/預設只匯出客戶編號、名稱及狀態/);assert.equal(await g13Dialog.locator('input[name=contact]').isChecked(),false);const [g13Basic]=await Promise.all([p.waitForEvent('download'),g13Dialog.getByRole('button',{name:'確認下載',exact:true}).click()]);assert.equal(g13Basic.suggestedFilename(),'customers-'+await p.evaluate(()=>day())+'.csv');const g13BasicRows=await p.evaluate(text=>readCSV(text),fs.readFileSync(await g13Basic.path(),'utf8'));assert.deepEqual(g13BasicRows[0],['客戶編號','名稱','狀態']);assert.ok(g13BasicRows.every(r=>r.length===3));await p.evaluate(()=>dispatch('customerExport'));await g13Dialog.waitFor();await g13Dialog.locator('input[name=contact]').check();const [g13Contact]=await Promise.all([p.waitForEvent('download'),g13Dialog.getByRole('button',{name:'確認下載',exact:true}).click()]);const g13ContactRows=await p.evaluate(text=>readCSV(text),fs.readFileSync(await g13Contact.path(),'utf8'));assert.deepEqual(g13ContactRows[0],['客戶編號','名稱','狀態','Instagram','電話','電郵']);assert.ok(g13ContactRows.every(r=>r.length===6));console.log('PASS customer export UI download minimizes columns and offers contact opt-in');
 await p.evaluate(()=>{window.__g12Signup=signupOptions;signupOptions={...signupOptions,customers:true}});const g12Csv='名稱,電話,標籤\nG12 Alpha,90001111,vip\nG12 Beta,90002222,vip\n';const g12Before=await p.evaluate(()=>d.customers?.length||0);await p.evaluate(()=>dispatch('customerImport'));let g12Dialog=p.getByRole('dialog',{name:'匯入客戶 CSV'});await g12Dialog.waitFor();await g12Dialog.locator('input[type=file]').setInputFiles({name:'g12-customers.csv',mimeType:'text/csv',buffer:Buffer.from(g12Csv,'utf8')});await g12Dialog.getByRole('button',{name:'下一步：對應客戶欄位'}).click();g12Dialog=p.getByRole('dialog',{name:'對應客戶欄位'});await g12Dialog.waitFor();assert.equal(await g12Dialog.locator('select[name=name]').inputValue(),'0');assert.equal(await g12Dialog.locator('select[name=phone]').inputValue(),'1');assert.equal(await g12Dialog.locator('select[name=tags]').inputValue(),'2');await g12Dialog.getByRole('button',{name:'預覽客戶',exact:true}).click();g12Dialog=p.getByRole('dialog',{name:'確認匯入客戶'});await g12Dialog.waitFor();assert.match(await g12Dialog.innerText(),/新增 2 位/);assert.match(await g12Dialog.innerText(),/錯誤 0 筆/);const g12Consent=g12Dialog.locator('input[name=consent]');assert.equal(await g12Consent.isChecked(),false);assert.equal(await g12Consent.getAttribute('required'),'');await g12Consent.check();await g12Dialog.getByRole('button',{name:'確認新增客戶',exact:true}).click();await g12Dialog.waitFor({state:'hidden'});const g12Saved=await snapshot(p);assert.equal(g12Saved.customers.length,g12Before+2);const g12New=g12Saved.customers.slice(g12Before);assert.equal(new Set(g12New.map(c=>c.id)).size,2);assert.ok(g12New.some(c=>c.name==='G12 Alpha'&&c.phone==='90001111'&&c.tags?.includes('vip')));await p.evaluate(()=>dispatch('customerImport'));g12Dialog=p.getByRole('dialog',{name:'匯入客戶 CSV'});await g12Dialog.waitFor();await g12Dialog.locator('input[type=file]').setInputFiles({name:'g12-customers.csv',mimeType:'text/csv',buffer:Buffer.from(g12Csv,'utf8')});await g12Dialog.getByRole('button',{name:'下一步：對應客戶欄位'}).click();g12Dialog=p.getByRole('dialog',{name:'對應客戶欄位'});await g12Dialog.waitFor();await g12Dialog.getByRole('button',{name:'預覽客戶',exact:true}).click();g12Dialog=p.getByRole('dialog',{name:'確認匯入客戶'});await g12Dialog.waitFor();assert.match(await g12Dialog.innerText(),/疑似重複 2 位/);assert.equal(await g12Dialog.locator('input[name=consent]').isChecked(),false);await g12Dialog.locator('[data-do=close]').click();const g12Roles=await p.evaluate(async()=>{const old=session.role;try{session.role='viewer';let v=false;try{await dispatch('customerImport')}catch(e){v=/權限/.test(e.message)}session.role='editor';let ed=false;try{await dispatch('customerImport')}catch(e){ed=/只有店主/.test(e.message)}return {viewer:v,editor:ed}}finally{session.role=old}});assert.deepEqual(g12Roles,{viewer:true,editor:true});await p.evaluate(()=>{signupOptions=window.__g12Signup;delete window.__g12Signup});console.log('PASS customer CSV import UI requires consent, dedup hints on reimport and stays owner-only');
 const g06=await p.evaluate(()=>{const saved=signupOptions,backup=structuredClone(d);let host=null;try{signupOptions={...signupOptions,customers:true};const a=saveCustomer(d,null,{name:'G06 Alice',phone:'91110000',shippingName:'Alice Receiver',shippingAddress:'Locker A'}),b=saveCustomer(d,null,{name:'G06 Bob',phone:'92220000',shippingName:'Bob Receiver',shippingAddress:'Locker B'});host=document.createElement('div');host.innerHTML='<form>'+customerPicker(true)+'<select name="ship"><option>自取</option><option>順豐送貨</option></select><input name="receiver"><input name="tel"><input name="where"></form>';document.body.append(host);const form=host.querySelector('form'),picker=form.querySelector('[name=customerPick]'),read=()=>['receiver','tel','where'].map(n=>form.querySelector('[name='+n+']').value);form.querySelector('[name=ship]').value='順豐送貨';bindCustomerPicker(form,'');picker.value=a.id;picker.dispatchEvent(new Event('change',{bubbles:true}));const av=read();picker.value=b.id;picker.dispatchEvent(new Event('change',{bubbles:true}));const bv=read();picker.value='';picker.dispatchEvent(new Event('change',{bubbles:true}));return {av,bv,cleared:read(),hasA:form.querySelector('[name=customer]').value===''}}finally{host?.remove();signupOptions=saved;d=backup}});assert.deepEqual(g06,{av:['Alice Receiver','91110000','Locker A'],bv:['Bob Receiver','92220000','Locker B'],cleared:['','',''],hasA:true});console.log('PASS customer shipping defaults follow explicit picker selection and clear on switching customers');
 await p.goto(base+'/admin');await p.locator('#token').fill('browser-test-admin');await p.getByRole('button',{name:'登入管理後台'}).click();await p.locator('#shops').getByText('browser-shop',{exact:false}).waitFor();await p.screenshot({path:path.join(artifacts,'admin.png')});await p.locator('#search').fill('nonexistent-shop');await p.getByRole('cell',{name:'沒有符合條件的商戶',exact:true}).waitFor();await p.locator('#search').fill('browser-shop');await p.locator('#shops').getByText('browser-shop',{exact:false}).waitFor();await p.getByRole('button',{name:'管理授權'}).click();assert.equal(await p.locator('#grantUser').inputValue(),'browser-shop');await p.getByRole('button',{name:'覆核授權設定'}).click();await p.getByRole('dialog',{name:'確認開通／續期'}).waitFor();await p.getByRole('button',{name:'取消',exact:true}).click();await p.locator('nav [data-view="security"]').click();await p.locator('#current-password').fill('browser-test-admin');await p.locator('#new-password').fill('BrowserAdminNewPass123!');await p.locator('#confirm-password').fill('BrowserAdminNewPass123!');await p.getByRole('button',{name:'儲存新密碼'}).click();await p.locator('#workspace').waitFor({state:'hidden'});await p.locator('#token').fill('BrowserAdminNewPass123!');await p.getByRole('button',{name:'登入管理後台'}).click();await p.locator('#shops').getByText('browser-shop',{exact:false}).waitFor();await p.getByRole('button',{name:'登出',exact:true}).click();await p.locator('#workspace').waitFor({state:'hidden'});
 const mobile=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1}),m=await mobile.newPage();m.on('pageerror',e=>errors.push(e.message));await m.goto(base);await m.getByText('14 日免費試用 · 毋須信用卡或邀請碼').waitFor();assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile landing overflows');await m.screenshot({path:path.join(artifacts,'landing-mobile.png'),fullPage:true});await m.goto(base+'/login');
 await heading(m,'登入帳戶');
 assert.equal(await m.locator('html').evaluate(el=>getComputedStyle(el).touchAction),'manipulation');
 assert.equal(await m.locator('#login-submit').evaluate(el=>getComputedStyle(el).touchAction),'manipulation');
 assert.doesNotMatch(await m.locator('meta[name=viewport]').getAttribute('content'),/user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\D|$)/i);
 await m.locator('.toast').waitFor({state:'hidden'})
 await m.screenshot({path:path.join(artifacts,'login-mobile.png')});
 assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile login overflows');
 await m.goto(base+'/demo');await heading(m,'營運總覽');await heading(m,'今日工作台');assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile daily desk overflows');await m.screenshot({path:path.join(artifacts,'demo-mobile.png'),fullPage:true});
 for(const width of [360,390,430,320])await auditPages(m,width);
 await m.locator('nav [data-do="tab:0"]').click();
 await m.locator('[data-do="stockView:list"]').click();
 await m.locator('#find').fill('DEMO-LAST-1');
 await m.locator('.stock-row').waitFor();
 assert.equal(await m.locator('.stock-row').count(),1);
 await m.locator('.stock-name .thumb').waitFor();
 assert.match(await m.locator('.stock-name .amount').textContent(),/HK\$128\b/);
 assert.match(await m.locator('.stock-available dd').textContent(),/^1$/);
 assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile stock list overflows');
 await m.screenshot({path:path.join(artifacts,'stock-list-320.png'),fullPage:true});
 await m.locator('.stock-row').getByRole('button',{name:'加入訂單'}).click();
 const strip=m.locator('.cart-strip [data-do="basket"]');
 await strip.waitFor();
 assert.match(await strip.innerText(),/購物籃 · 1 件/);
 assert.match(await strip.innerText(),/合計 HK\$128\b/);
 assert.match(await strip.getAttribute('aria-label'),/查看購物籃，1 件，合計 HK\$128/);
 await strip.click();
 await m.getByRole('button',{name:/輸入 .*數量，目前 1 件/}).click();
 const quantity=m.getByRole('spinbutton',{name:'數量'});
 await quantity.fill('-1');assert.equal(await quantity.evaluate(el=>el.validity.rangeUnderflow),true);
 await quantity.fill('1.5');assert.equal(await quantity.evaluate(el=>el.validity.stepMismatch),true);
 await quantity.fill('2');
 await m.getByRole('button',{name:'確認數量'}).click();
 assert.equal(await quantity.evaluate(el=>el.validity.rangeOverflow),true);
 await quantity.fill('0');
 await m.getByRole('button',{name:'確認數量'}).click();
 await m.getByRole('dialog',{name:'本張訂單'}).waitFor();
 assert.equal(await m.getByRole('dialog').getByRole('button',{name:'直接開單'}).isDisabled(),true);
 await m.getByRole('button',{name:'關閉',exact:true}).click();
 console.log('PASS 320px manual quantity rejects overstock and zero removes item');
 await m.locator('[data-do="stockReset"]').click();
 assert.equal(await m.locator('#find').inputValue(),'');
 assert.ok(await m.locator('.stock-row').count()>1);
 await m.locator('[data-do="stockView:grid"]').click();
 console.log('PASS 320px stock list thumbnail, price, availability and reset');
 await m.setViewportSize({width:390,height:844});await m.goto(base+'/admin');await m.locator('#token').fill('BrowserAdminNewPass123!');await m.getByRole('button',{name:'登入管理後台'}).click();await m.locator('#shops').getByText('browser-shop',{exact:false}).waitFor();assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile admin overflows');await m.screenshot({path:path.join(artifacts,'admin-mobile.png'),fullPage:true});await m.getByRole('button',{name:'登出',exact:true}).click();await m.locator('#workspace').waitFor({state:'hidden'});assert.deepEqual(errors,[]);console.log('PASS browser landing, demo order, signup, email verification, data persistence, password reset, admin login/logout, mobile');
 await m.locator('#token').fill('BrowserAdminNewPass123!');
 await m.locator('#load').click();
 await m.locator('nav [data-view="security"]').click();
 assert.equal(await m.locator('nav [data-view="security"]').getAttribute('aria-current'),'page');
 await m.locator('#enrol-admin').click();
 await m.locator('#identity-name').fill('platform-owner');
 await m.locator('#identity-proof').fill('BrowserAdminNewPass123!');
 const crypto=require('node:crypto'), personalPassword=crypto.randomBytes(24).toString('hex');
 await m.locator('#identity-password').fill(personalPassword);
 const secret=await m.locator('#identity-seed').textContent();
 await checkQr(m,'#adminQr',secret,'Tallymint Admin','platform-owner');
 assert.ok(/^[A-Z2-7]{32}$/.test(secret),'invalid authenticator seed format');
 const bits=[...secret].map(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5,'0')).join('');
 const seed=Buffer.from(bits.match(/.{8}/g).map(b=>parseInt(b,2)));
 function otp(step,key=seed){
  const counter=Buffer.alloc(8);counter.writeBigUInt64BE(BigInt(step));
  const mac=require('node:crypto').createHmac('sha1',key).update(counter).digest();
  return String((mac.readUInt32BE(mac[19]&15)&0x7fffffff)%1000000).padStart(6,'0');
 }
 const step=Math.floor(Date.now()/30000);
 await m.locator('#identity-code').fill(otp(step));
 await m.locator('#identity-form button').first().click();
 await m.locator('#workspace').waitFor({state:'hidden'});
 assert.equal(await m.locator('#admin-name').inputValue(),'platform-owner');
 await m.reload();
 await m.locator('#admin-name').fill('platform-owner');
 await m.locator('#token').fill(personalPassword);
 // Simulate an authenticator one step ahead to avoid reusing the enrolment code.
 await m.locator('#admin-code').fill(otp(step+1));
 await m.locator('#load').click();
 await m.locator('nav [data-view="security"]').click();
 await m.locator('#team-list').getByText('platform-owner',{exact:false}).waitFor();
 assert.ok(await m.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),'mobile admin team overflows');
 await m.locator('#logout').click();
 await m.locator('#workspace').waitFor({state:'hidden'});
 assert.deepEqual(errors,[]);
 console.log('PASS mobile named administrator enrolment, TOTP login and logout');
 }catch(e){console.error(e);console.error(output.slice(-2500).replace(/(verify|reset)=[^ &]+/g,'$1=[redacted]'));process.exitCode=1}finally{await browser?.close();await api?.dispose();server.kill();fs.rmSync(root,{recursive:true,force:true})}})();
