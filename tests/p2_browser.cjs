// All P2 flags enabled in an independent loopback-only HTTPS fixture.
const {chromium,request}=require('playwright'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{spawn,execFileSync}=require('node:child_process'),assert=require('node:assert/strict');
const port=process.env.TALLY_TEST_PORT||'8765',root=fs.mkdtempSync(path.join(os.tmpdir(),'tally-p2-')),readyFile=path.join(root,'ready.json'),base='https://localhost:'+port,artifacts=path.resolve('browser-artifacts');
fs.mkdirSync(artifacts,{recursive:true});
execFileSync('openssl',['req','-x509','-newkey','rsa:2048','-nodes','-keyout',path.join(root,'key.pem'),'-out',path.join(root,'cert.pem'),'-days','1','-subj','/CN=localhost'],{stdio:'ignore'});
const server=spawn('python',['tests/browser_server.py',root,'--all-p2'],{stdio:['ignore','ignore','pipe'],env:{...process.env,TALLY_TEST_READY:readyFile}});
let output='',browser,api,serverExit=null;server.stderr.on('data',b=>output+=b.toString());server.on('exit',(code,signal)=>{serverExit={code,signal}});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const heading=(p,s)=>p.getByRole('heading',{name:s,exact:true}).waitFor();
const field=(p,n)=>p.locator('dialog [name="'+n+'"]');
const fill=(p,n,v)=>field(p,n).fill(v);
const action=(p,a)=>p.locator('dialog [data-do="'+a+'"]').click();
const submit=p=>p.locator('dialog button[type=submit]').click();
const close=p=>action(p,'close');
const data=async p=>{const res=await p.request.get(base+'/api/shop');assert.equal(res.status(),200);return (await res.json()).file.data};
async function mailLink(){for(let i=0;i<50;i++){const file=path.join(root,'mail.jsonl');if(fs.existsSync(file)){const lines=fs.readFileSync(file,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse);const m=lines.at(-1)?.body.match(new RegExp('https://localhost:'+port+'/app[?#][A-Za-z0-9_=&%-]+'));if(m)return m[0]}await wait(100)}throw Error('verification mail missing')}
async function fit(p,label){
 for(const width of [320,360,390,430,768,1024,1366]){
  await p.setViewportSize({width,height:844});
  assert.ok(await p.locator('dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+2),label+' '+width+'px overflow');
 }
 await p.setViewportSize({width:1366,height:900});
}
(async()=>{try{
 for(let i=0;i<100&&!serverExit&&!fs.existsSync(readyFile);i++)await wait(100);
 assert.ok(!serverExit,'Test server exited before ready: '+JSON.stringify(serverExit)+' '+output.slice(-500));
 let readyInfo=null;try{readyInfo=JSON.parse(fs.readFileSync(readyFile,'utf8'))}catch{}
 assert.ok(readyInfo,'Test server did not verify readiness on port '+port+'; another process may occupy the port');
 assert.equal(String(readyInfo.port),String(port));
 api=await request.newContext({ignoreHTTPSErrors:true});let ready=false;
 for(let i=0;i<60;i++){try{ready=(await api.get(base+'/api/health',{timeout:1000})).ok()}catch{}if(ready)break;await wait(150)}
 assert.ok(ready);browser=await chromium.launch();
 const adminContext=await browser.newContext({ignoreHTTPSErrors:true}),admin=await adminContext.newPage();
 await admin.goto(base+'/admin');await admin.locator('#token').fill('browser-test-admin');await admin.getByRole('button',{name:'登入管理後台'}).click();await admin.locator('#workspace').waitFor({state:'visible'});
 await admin.locator('nav [data-view="invite"]').click();await admin.locator('#partner-panel').waitFor({state:'visible'});
 for(const [k,v] of Object.entries({code:'P2-TEST',campaign:'Fixture campaign',source:'Instagram',days:'30',quota:'2'}))await admin.locator('#partner-form [name="'+k+'"]').fill(v);
 await admin.locator('#partner-form button').click();await admin.locator('#partner-campaigns').getByText(/P2-TEST/).waitFor();
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1366,height:900}}),p=await context.newPage(),errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.goto(base+'/app#register');await heading(p,'建立免費帳戶');
 for(const [k,v] of Object.entries({owner:'Fixture Owner',email:'p2@example.test',name:'P2 Shop',pw:'SyntheticP2Pass123!',again:'SyntheticP2Pass123!',partner_code:'P2-TEST'}))await fill(p,k,v);
 await submit(p);await heading(p,'請先驗證店舖電郵');
 const verified=p.waitForResponse(r=>r.url().endsWith('/api/auth/verify/confirm')&&r.request().method()==='POST');
 await p.goto(await mailLink());assert.equal((await verified).status(),200);await p.waitForFunction(()=>!location.href.includes('verify='));
 await context.clearCookies();await p.goto(base+'/app#login');await heading(p,'登入 Tallymint');
 await fill(p,'user','p2@example.test');await fill(p,'pw','SyntheticP2Pass123!');await submit(p);await heading(p,'營運總覽');await p.locator('dialog').waitFor({state:'hidden'});
 await admin.locator('#partner-reload').click();await admin.locator('#partner-campaigns').getByText(/1\/2 註冊，1 已驗證，1 試用，0 人工確認付費/).waitFor();
 console.log('PASS P2 partner campaign registration and verified trial');
 await p.getByRole('button',{name:'新增貨品',exact:true}).click();await fill(p,'name','P2 預訂貨品');await fill(p,'price','100');await fill(p,'stock','0');await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 const item=(await data(p)).items[0];
 await p.locator('nav [data-do="tab:6"]').click();await heading(p,'客戶管理');await p.locator('[data-do=crmEdit]').click();
 await fill(p,'name','P2 Guest');await fill(p,'instagram','fixture_guest');await fill(p,'phone','91234567');await fill(p,'shippingName','Fixture Recipient');await fill(p,'shippingAddress','Fixture Locker');await fill(p,'note','Fixture note');await fit(p,'CRM');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});
 let customer=(await data(p)).customers[0];
 await p.locator('#customerFind').fill('fixture_guest');await p.locator('#customerRows').getByText('P2 Guest',{exact:true}).waitFor();await p.locator('#customerRows [data-do="crmEdit:'+customer.id+'"]').click();await fill(p,'shippingAddress','Updated Locker');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});customer=(await data(p)).customers[0];assert.equal(customer.shippingAddress,'Updated Locker');assert.equal(customer.phone,'91234567');
 await p.locator('nav [data-do="tab:1"]').click();await p.locator('[data-do=batchDesk]').click();await action(p,'batchNew');
 await fill(p,'name','P2 Batch');await field(p,'itemId').selectOption(item.id);await fill(p,'capacity','5');await fit(p,'batch creation');await submit(p);
 await heading(p,'預訂及代購批次');const batch=(await data(p)).preorderBatches[0];
 await action(p,'batchView:'+batch.id);await action(p,'batchOrder:'+batch.id);
 await fill(p,'qty','2');await fill(p,'customerSearch','91234567');await field(p,'customerPick').selectOption(customer.id);
 await field(p,'ship').selectOption('順豐送貨');assert.equal(await field(p,'receiver').inputValue(),'Fixture Recipient');assert.equal(await field(p,'tel').inputValue(),'91234567');assert.equal(await field(p,'where').inputValue(),'Updated Locker');await field(p,'ship').selectOption('自取');await field(p,'salesChannel').selectOption('instagram');
 await p.getByText('折扣及指定成交價',{exact:true}).click();await field(p,'pricingMode').selectOption('固定金額 HK$');await fill(p,'pricingValue','20');await fill(p,'pricingReason','Fixture discount');
 assert.match(await p.locator('#preorderDue').textContent(),/HK\$180\b/);await fit(p,'preorder checkout');await submit(p);
 await p.getByText('付款：',{exact:false}).first().waitFor();let d=await data(p);const o=d.orders[0];assert.equal(o.total,18000);assert.equal(o.customerId,customer.id);assert.equal(o.salesChannel.id,'instagram');assert.equal(d.items[0].stock,0);
 async function pay(amount,ref,refund=false){await action(p,(refund?'refund:':'pay:')+o.id);await fill(p,'amount',amount);await fill(p,'reference',ref);await fit(p,refund?'refund':'payment');await submit(p);await p.getByRole('heading',{name:'付款紀錄',exact:true}).waitFor()}
 await pay('60','DEP');d=await data(p);assert.equal(d.money[0].amount,6000);assert.equal(d.orders[0].state,'unpaid');
 await action(p,'dm:'+o.id);await field(p,'messageType').selectOption('尾數提醒');assert.match(await field(p,'msg').inputValue(),/120/);
 await action(p,'editOrderTemplate:'+o.id);await fill(p,'template','尚欠 {{due}} · {{batch}}');await submit(p);await p.getByRole('dialog',{name:'覆核後複製'}).waitFor();assert.match(await field(p,'msg').inputValue(),/120.*P2 Batch/);
 await close(p);await p.locator('nav [data-do="tab:1"]').click();await p.locator('[data-do="order:'+o.id+'"]').first().click();
 await pay('120','BAL');d=await data(p);assert.equal(d.orders[0].state,'paid');assert.equal(await p.locator('dialog [data-do="send:'+o.id+'"]').count(),0);
 await action(p,'batchView:'+batch.id);await action(p,'batchReceive:'+batch.id);await fill(p,'qty','1');await submit(p);await heading(p,'P2 Batch');
 await action(p,'batchAllocate:'+o.id);await fill(p,'qty','1');await submit(p);await heading(p,'P2 Batch');
 d=await data(p);assert.equal(d.items[0].stock,1);assert.equal(d.orders[0].preorderAllocated,1);
 await action(p,'batchReceive:'+batch.id);await fill(p,'qty','1');await submit(p);await heading(p,'P2 Batch');
 await action(p,'batchAllocate:'+o.id);await fill(p,'qty','1');await submit(p);await heading(p,'P2 Batch');
 await action(p,'order:'+o.id);await action(p,'send:'+o.id);await submit(p);await p.locator('dialog').waitFor({state:'hidden'});
 d=await data(p);assert.equal(d.orders[0].state,'sent');assert.equal(d.items[0].stock,0);
 await p.locator('[data-do="order:'+o.id+'"]').first().click();await pay('20','REF',true);
 d=await data(p);assert.equal(d.orders[0].state,'sent');assert.equal(d.money.reduce((n,m)=>n+m.amount,0),16000);
 await close(p);await p.locator('nav [data-do="tab:3"]').click();await p.locator('[data-do=dateRange]').click();await fill(p,'from','2020-01-01');await fill(p,'to','2099-12-31');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});await p.locator('[data-do=analyticsReport]').click();await heading(p,'進階營運分析');assert.match(await p.locator('dialog').innerText(),/未能計算/);await fit(p,'analytics');
 const download=p.waitForEvent('download');await action(p,'analyticsExport');assert.match((await download).suggestedFilename(),/^analytics-2020-01-01_2099-12-31/);
 await p.screenshot({path:path.join(artifacts,'p2-analytics.png')});await close(p);await p.locator('[data-do=monthOnly]').click();await p.locator('[data-do=channelReport]').click();await heading(p,'按銷售渠道');assert.match(await p.locator('dialog').innerText(),/Instagram/);await fit(p,'channel report');
 await close(p);await p.locator('nav [data-do="tab:8"]').click();await heading(p,'庫存管理');await p.getByRole('button',{name:'新增貨品',exact:true}).click();await fill(p,'name','CRM Checkout Fixture');await fill(p,'price','10');await fill(p,'stock','2');await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});await p.locator('nav [data-do="tab:0"]').click();await heading(p,'快速開單');await p.locator('#find').fill('CRM Checkout Fixture');await p.locator('#tiles [data-do^="plus:"]').click();await p.locator('.basket [data-do="checkout:direct"]').click();await field(p,'ship').selectOption('順豐送貨');await field(p,'customerPick').selectOption(customer.id);assert.equal(await field(p,'where').inputValue(),'Updated Locker');await field(p,'customerPick').selectOption('__new__');assert.equal(await field(p,'where').inputValue(),'');await fill(p,'customer','Abandoned Customer');await fill(p,'newShippingAddress','Abandoned Locker');assert.equal(await field(p,'where').inputValue(),'Abandoned Locker');await field(p,'customerPick').selectOption('');assert.equal(await field(p,'where').inputValue(),'');assert.equal(await field(p,'customer').inputValue(),'');await field(p,'customerPick').selectOption('__new__');assert.equal(await field(p,'newShippingAddress').inputValue(),'');await fill(p,'customer','New Checkout Customer');await fill(p,'newInstagram','new_fixture');await fill(p,'newPhone','92345678');await fill(p,'newShippingAddress','Temporary Locker');assert.equal(await field(p,'where').inputValue(),'Temporary Locker');await fill(p,'newShippingAddress','New Locker');assert.equal(await field(p,'where').inputValue(),'New Locker');await fill(p,'newNote','New note');await field(p,'ship').selectOption('順豐送貨');assert.equal(await field(p,'where').inputValue(),'New Locker');await submit(p);await p.getByRole('heading',{name:/TM-/}).waitFor();d=await data(p);assert.equal(d.customers.length,2);const fresh=d.customers.find(c=>c.name==='New Checkout Customer');assert.equal(fresh.shippingAddress,'New Locker');assert.equal(d.orders[0].customerId,fresh.id);assert.equal(d.orders[0].address.where,'New Locker');const itemId=d.orders[0].lines[0].id,orderId=d.orders[0].id;await action(p,'correctAddress:'+orderId);await fill(p,'where','Corrected Locker');await submit(p);await p.getByRole('heading',{name:/TM-/}).waitFor();d=await data(p);assert.equal(d.orders[0].address.where,'Corrected Locker');assert.equal(d.orders[0].addressChanges.length,1);assert.equal(d.customers.find(c=>c.id===fresh.id).shippingAddress,'New Locker');await close(p);await p.locator('nav [data-do="tab:8"]').click();await p.locator('#find').fill('CRM Checkout Fixture');await p.locator('#tiles [data-do="edit:'+itemId+'"]').click();await field(p,'listingStatus').selectOption('已下架');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});d=await data(p);assert.equal(d.items.find(i=>i.id===itemId).archived,true);assert.equal(d.items.find(i=>i.id===itemId).stock,2);assert.equal(d.orders.find(o=>o.id===orderId).state,'unpaid');await p.locator('nav [data-do="tab:0"]').click();await p.locator('#find').fill('CRM Checkout Fixture');assert.equal(await p.locator('#tiles [data-do="plus:'+itemId+'"]').count(),0);await p.locator('nav [data-do="tab:8"]').click();await p.locator('.filters [data-do="filter:all"]').click();await p.locator('#tiles [data-do="edit:'+itemId+'"]').waitFor();assert.match(await p.locator('#stockCount').textContent(),/已下架 1 款/);await p.locator('[data-do="filter:active"]').click();assert.equal(await p.locator('#tiles [data-do="edit:'+itemId+'"]').count(),0);await p.locator('[data-do="filter:archived"]').click();await p.locator('#tiles [data-do="edit:'+itemId+'"]').click();await field(p,'listingStatus').selectOption('上架中');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});assert.equal((await data(p)).items.find(i=>i.id===itemId).archived,false);await p.locator('#find').fill('CRM Checkout Fixture');await p.locator('[data-do=bulkListing]').click();await p.locator('#listingAll').check();await submit(p);await p.locator('dialog').waitFor({state:'hidden'});assert.equal((await data(p)).items.find(i=>i.id===itemId).archived,true);await p.locator('#find').fill('CRM Checkout Fixture');await p.locator('[data-do=bulkListing]').click();await p.locator('#listingAll').check();await field(p,'listingStatus').selectOption('上架中');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});assert.equal((await data(p)).items.find(i=>i.id===itemId).archived,false);
 // A historical unlinked order may explicitly become a customer without rewriting its snapshot.
 await p.locator('nav [data-do="tab:0"]').click();await p.locator('#find').fill('CRM Checkout Fixture');await p.locator('#tiles [data-do^="plus:"]').click();await p.locator('.basket [data-do="checkout:direct"]').click();await fill(p,'customer','Legacy Walk-in');await submit(p);await p.getByRole('heading',{name:/TM-/}).waitFor();const legacy=(await data(p)).orders[0];assert.equal(legacy.customerId,undefined);await action(p,'amendOrder:'+legacy.id);await fill(p,'fee','5');await submit(p);await p.getByRole('heading',{name:/TM-/}).waitFor();d=await data(p);assert.equal(d.orders.find(o=>o.id===legacy.id).total,1500);assert.equal(d.orders.find(o=>o.id===legacy.id).itemChanges.length,1);await close(p);
 await p.locator('nav [data-do="tab:6"]').click();await p.locator('#customerFind').fill('Legacy Walk-in');await p.locator('#customerRows [data-do="crmFromOrder:'+legacy.id+'"]').click();await fill(p,'name','Verified Customer');await fill(p,'phone','91234567');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});d=await data(p);const promoted=d.orders.find(o=>o.id===legacy.id);assert.equal(promoted.customer,'Legacy Walk-in');assert.equal(d.customers.find(c=>c.id===promoted.customerId).name,'Verified Customer');await p.locator('[data-do=customerExport]').click();const customerDownload=p.waitForEvent('download');await submit(p);assert.match((await customerDownload).suggestedFilename(),/^customers-/);await p.locator('dialog').waitFor({state:'hidden'});
 // Repeated SKU: two paid orders delivered in one revision.
 await p.locator('nav [data-do="tab:8"]').click();await p.getByRole('button',{name:'新增貨品',exact:true}).click();await fill(p,'name','Batch Dispatch Fixture');await fill(p,'price','10');await fill(p,'stock','3');await p.getByRole('button',{name:'儲存款式'}).click();await p.locator('dialog').waitFor({state:'hidden'});
 const dispatchIds=[];
 for(let j=0;j<2;j++){await p.locator('nav [data-do="tab:0"]').click();await p.locator('#find').fill('Batch Dispatch Fixture');await p.locator('#tiles [data-do^="plus:"]').click();await p.locator('.basket [data-do="checkout:direct"]').click();await fill(p,'customer','Batch Dispatch '+j);await field(p,'payment').selectOption('已付款');await submit(p);await p.getByRole('heading',{name:/TM-/}).waitFor();dispatchIds.push((await data(p)).orders[0].id);await close(p);}
 await p.locator('nav [data-do="tab:7"]').click();await p.locator('#shippingFind').fill('Batch Dispatch');await p.locator('[data-do=bulkDispatch]').click();await p.locator('#dispatchAll').check();await submit(p);await heading(p,'確認批量交收');await submit(p);await p.locator('dialog').waitFor({state:'hidden'});d=await data(p);assert.ok(dispatchIds.every(id=>d.orders.find(o=>o.id===id).state==='sent'));assert.equal(d.items.find(i=>i.name==='Batch Dispatch Fixture').stock,1);
 assert.deepEqual(errors,[]);console.log('PASS P2 CRM, discount, deposit, balance, preorder partial arrivals, refund, templates, channel and analytics browser flow');
 }catch(e){console.error(e);console.error(output.slice(-2500).replace(/(verify|reset)=[^ &]+/g,'$1=[redacted]'));process.exitCode=1}
 finally{await browser?.close();await api?.dispose();server.kill();fs.rmSync(root,{recursive:true,force:true})}})();
