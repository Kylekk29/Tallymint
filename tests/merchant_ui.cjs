// Run with node tests/merchant_ui.cjs. Network responses are fixtures, not a live API.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const nodes=new Map(),calls=[],storage=new Map();let poll
const document={
 querySelector(selector){
  if(!nodes.has(selector))nodes.set(selector,{querySelector:this.querySelector.bind(this),value:'',focus(){},showModal(){this.open=true},close(){this.open=false}})
  return nodes.get(selector)
 },
 querySelectorAll(){return []},addEventListener(){}
}
const context=vm.createContext({
 document,calls,assert,crypto,sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},TextEncoder,TextDecoder,structuredClone,btoa,atob,URL,URLSearchParams,location:{protocol:'file:'},
 navigator:{},window:{scrollTo(){}},scrollY:0,scrollTo(){},setTimeout(){},clearTimeout(){},setInterval(fn){poll=fn},
 async fetch(path,opts){
  calls.push({path,...opts})
  return {ok:true,json:async()=>context.response}
 }
})
const read=file=>fs.readFileSync(file,'utf8')
vm.runInContext((read('core.js')+'\n'+read('ui.js')).replace('__PUBLIC__',read('public.json')),context)
const run=code=>vm.runInContext(code,context)
async function test(){
 const crm=await run(`(async()=>{
  const saved={d,session,signupOptions,modal,copy};
  try{
   session={managed:true,role:'owner'};signupOptions={customers:true,sales_channels:true};
   d=blank('CRM');let body,confirm,clipboard=[];
   modal=(_,html,fn)=>{body=html;confirm=fn};
   copy=async text=>clipboard.push(text);
   d.customers=['a','b'].map(id=>({id,name:'同名',phone:'12345678',shippingAddress:'<門市>',updatedAt:1}));
   d.orders=Array.from({length:27},(_,i)=>({id:'order'+i,number:'TM-'+i,customerId:i===26?'b':'a',
    customer:'同名',at:1000+i,state:'unpaid',total:100,lines:[]}));
   crmDetail('a');const first=body;crmDetail('a',2);const second=body;
   crmShippingCopy('a');const preview=body;
   await confirm();
   const denied=[];
   for(const change of [()=>session.role='viewer',()=>d.customers[0].archived=true,()=>d.customers[0].phone='99999999',()=>d.id='other']){
    session.role='owner';d.customers[0].archived=false;crmShippingCopy('a');change();
    try{await confirm();denied.push(false)}catch(e){denied.push(e.message.includes('重新核對'))}
   }
   session.role='viewer';
   for(const action of [()=>crmDetail('a'),()=>crmShippingCopy('a')]){
    try{action();denied.push(false)}catch{denied.push(true)}
   }
   return {first,second,preview,clipboard,denied};
  }finally{({d,session,signupOptions,modal,copy}=saved)}
 })()`)
 assert.match(crm.first,/歷史訂單（26 張）/)
 assert.equal(crm.first.match(/crmOrder:/g).length,25)
 assert.doesNotMatch(crm.first+crm.second,/crmOrder:order26/)
 assert.match(crm.second,/crmOrder:order0"/)
 assert.match(crm.preview,/&lt;門市&gt;/)
 assert.deepEqual([...crm.clipboard],['收件人：同名\n電話：12345678\n地址／取件點：<門市>'])
 assert.deepEqual([...crm.denied],Array(6).fill(true))
 console.log('PASS same-name history pagination and shipping copy role, archive, edit and shop checks')
 const lastPurchaseUi=run(`(()=>{const saved={d,session,signupOptions,modal};try{
  session={managed:true,role:'owner'};signupOptions={customers:true};d=blank('LastPurchase');const c=saveCustomer(d,null,{name:'No purchase'});let body='';modal=(_,html)=>{body=html};crmDetail(c.id);return body;
 }finally{({d,session,signupOptions,modal}=saved)}})()`);
 assert.match(lastPurchaseUi,/最後收齊款項日（香港）<b>未有購買<\/b>/);
 console.log('PASS CRM shows 未有購買 when a legacy paid order has no recognized payment date');
 const g02=await run(`(async()=>{const saved={d,session,signupOptions,modal};try{
  session={managed:true,role:'owner',user:'g02-owner'};signupOptions={customers:true};d=blank('G02');let body='';const c=saveCustomer(d,null,{name:'G02 Customer'});d.orders=Array.from({length:27},(_,i)=>({id:'g02-'+i,number:'G02-'+i,customer:'G02 Customer',customerId:c.id,at:1000+i,state:'unpaid',total:100,fee:0,lines:[]}));
  let title='';modal=(t,html)=>{body=html;title=t};crmDetail(c.id,2);const page2=body,target=d.orders.find(o=>page2.includes('crmOrder:'+o.id));
  let out={};if(target){await dispatch('crmOrder:'+target.id,{dataset:{customer:c.id,page:'2'}});out.returnButton=body.includes('crmHistory:'+c.id)&&body.includes('data-page=\"2\"')&&title.includes('G02-'+target.id.split('-')[1]);
   orderView(d.orders.find(o=>o.id===target.id));out.afterModify=body.includes('crmHistory:'+c.id)&&body.includes('data-page=\"2\"');await dispatch('order:'+target.id);out.directCleared=!body.includes('crmHistory:'+c.id);
   target.customerId='other-customer';try{await dispatch('crmOrder:'+target.id,{dataset:{customer:c.id,page:'2'}});out.stale=false}catch(e){out.stale=/找不到相關訂單/.test(e.message)}
   target.customerId=c.id;target.customer='已刪除';try{await dispatch('crmOrder:'+target.id,{dataset:{customer:c.id,page:'2'}});out.deleted=false}catch(e){out.deleted=/找不到相關訂單/.test(e.message)}
   target.customer='G02 Customer';session.role='viewer';try{await dispatch('crmOrder:'+target.id,{dataset:{customer:c.id,page:'2'}});out.viewer=false}catch(e){out.viewer=/目前權限無法/.test(e.message)}}
  return JSON.stringify({hasTarget:!!target,page2Has:page2.includes('data-page=\"2\"'),...out});
 }finally{({d,session,signupOptions,modal}=saved)}})()`);assert.deepEqual(JSON.parse(g02),{hasTarget:true,page2Has:true,returnButton:true,afterModify:true,directCleared:true,stale:true,deleted:true,viewer:true});console.log('PASS CRM order links keep page origin, reject stale/deidentified groups and block viewer');
 const fallback=await run(`(async()=>{
  const nav=navigator.clipboard,query=document.querySelector,oldModal=modal;let body='';
  try{
   navigator.clipboard={writeText:async()=>{throw Error('denied')}};
   document.querySelector=()=>({focus(){},select(){}});
   modal=(title,html)=>{body=html};
   const ok=await copy('收件人：同名\\n電話：12345678');
   return JSON.stringify({ok,manual:body.includes('未能自動複製'),text:body.includes('收件人：同名'),phone:body.includes('12345678')});
  }finally{navigator.clipboard=nav;document.querySelector=query;modal=oldModal}
 })()`);
 assert.deepEqual(JSON.parse(fallback),{ok:false,manual:true,text:true,phone:true});
 console.log('PASS clipboard denial fallback shows manual copy text instead of false success');
 const start=performance.now()
 const matches=run(`(()=>{
  const saved={d,q,filter,tab};
  try{
   tab=8;filter='all';d=blank('Search');
   d.items=Array.from({length:5000},(_,i)=>({id:String(i),name:'帆布袋',sku:'BAG-'+i,stock:1,color:'藍色',size:'M'}));
   d.items[4999].skuHistory=['OLD-999'];d.items[4999].supplier='HK';
   d.items.reverse();
   q='ＢＡＧ-１';const first=stockRows()[0].i.sku;
   q='藍色  hk 帆布';const multi=stockRows().length;
   q='old-999';const previous=stockRows()[0].i.sku;
   q='missing';const empty=stockRows().length;
   q='';return [first,multi,previous,empty,stockRows().length];
  }finally{({d,q,filter,tab}=saved)}
 })()`)
 assert.deepEqual([...matches],['BAG-1',1,'BAG-4999',0,5000])
 console.log('PASS 5000 SKU search, history, multiple terms, reset in',Math.round(performance.now()-start),'ms')
 const sorted=run(`(()=>{
  const saved={d,q,filter,tab,catalogSort};
  try{
   tab=8;filter='all';q='';d=blank('Sort');
   d.items=[
    {id:'a',name:'Brown',sku:'A',stock:2,price:300,low:1,color:'',size:'',createdAt:100,updatedAt:400},
    {id:'b',name:'Alpha',sku:'B',stock:5,price:100,low:1,color:'',size:'',createdAt:300,updatedAt:200},
    {id:'c',name:'Coral',sku:'C',stock:1,price:200,low:1,color:'',size:'',createdAt:200,updatedAt:300}
   ];
   const out={};for(const mode of ['recent','name','stock','price','created']){catalogSort=mode;out[mode]=Array.from(stockRows(),r=>r.i.id)}
   return JSON.stringify(out)
  }finally{({d,q,filter,tab,catalogSort}=saved)}
 })()`);
 assert.deepEqual(JSON.parse(sorted),{recent:['a','c','b'],name:['b','a','c'],stock:['b','a','c'],price:['a','c','b'],created:['b','c','a']});
 console.log('PASS catalog sort modes with recent-updated default');
 const stamps=run(`(()=>{const s=blank('Stamp');const row={id:'x',name:'Stamped',sku:'ST-1',stock:1,price:100,cost:0,low:0,color:'黑',size:'M'};upsert(s,row,null);const created=s.items[0].createdAt;const original=s.items[0].updatedAt;const savedNow=Date.now;Date.now=()=>created+1000;try{upsert(s,{...s.items[0],name:'Stamped 2'},null)}finally{Date.now=savedNow}const updated=s.items[0];return JSON.stringify({created:created>0,originalCreated:updated.createdAt===created,stamp:original===created,after:updated.updatedAt===created+1000})})()`);
 assert.deepEqual(JSON.parse(stamps),{created:true,originalCreated:true,stamp:true,after:true});
 console.log('PASS item updatedAt stamp on edit while createdAt stays stable');
 const dv=JSON.parse(run(`(()=>{
  const saved={d,session,modal};let body='';
  try{
   d=blank('Detail');upsert(d,{id:'X',sku:'SKU-X',name:'Bag',specs:[],price:1200,cost:500,stock:3,low:2,color:'黑',size:'M',barcode:'471000999',archived:false},null);
   modal=(_,html)=>{body=html};session={role:'owner',managed:true};detail(d.items[0]);const owner=body;
   session={role:'viewer',managed:true};detail(d.items[0]);const viewer=body;
   return JSON.stringify({sku:owner.includes('SKU-X'),barcode:owner.includes('471000999'),status:owner.includes('上架中'),low:owner.includes('低庫存提示線：2'),cost:owner.includes('成本：HK$5'),viewerCost:viewer.includes('成本：HK$5'),viewerBarcode:viewer.includes('471000999'),history:owner.includes('庫存移動歷史')});
  }finally{({d,session,modal}=saved)}
 })()`));
 assert.deepEqual(dv,{sku:true,barcode:true,status:true,low:true,cost:true,viewerCost:false,viewerBarcode:true,history:true});
 console.log('PASS product detail fields, barcode/search data and viewer cost redaction');
 const bc=JSON.parse(run(`(()=>{
  const saved={d,q,filter,tab,catalogSort};
  try{
   tab=8;filter='all';q='';catalogSort='recent';d=blank('Barcode');
   const base={price:100,cost:0,low:0,stock:1,color:'黑',size:'M'};
   upsert(d,{...base,id:'a',sku:'SKU-A',name:'Bag A',barcode:'471000111'},null);
   upsert(d,{...base,id:'b',sku:'SKU-B',name:'Bag B',barcode:'471000222'},null);
   q='471000222';const byBarcode=stockRows().map(r=>r.i.id);
   q='sku-a';const bySku=stockRows().map(r=>r.i.id);
   let dupBarcode=false,skuUsedAsBarcode=false,barcodeUsedAsSku=false;
   try{upsert(d,{...base,id:'c',sku:'SKU-C',name:'Bag C',barcode:'471000222'},null)}catch(e){dupBarcode=/重複/.test(e.message)}
   try{upsert(d,{...base,id:'e',sku:'SKU-E',name:'Bag E',barcode:'SKU-A'},null)}catch(e){skuUsedAsBarcode=/重複/.test(e.message)}
   try{upsert(d,{...base,id:'d',sku:'471000222',name:'Bag D',barcode:''},null)}catch(e){barcodeUsedAsSku=/已使用|重複/.test(e.message)}
   return JSON.stringify({byBarcode,bySku,dupBarcode,skuUsedAsBarcode,barcodeUsedAsSku,barcode:d.items[0].barcode})
  }finally{({d,q,filter,tab,catalogSort}=saved)}
 })()`));
 assert.deepEqual(bc,{byBarcode:['b'],bySku:['a'],dupBarcode:true,skuUsedAsBarcode:true,barcodeUsedAsSku:true,barcode:'471000111'});
 console.log('PASS optional independent barcode, unique against SKU/barcode, exact-search priority');
 const series=run(`cashSeries({money:[
  {date:'2026-12-13',amount:1200},{date:'2026-12-13',amount:-350},
  {date:'2026-12-12',amount:800},{date:'2026-12-11',amount:200}
 ]},2,Date.parse('2026-12-12T16:00:00Z'))`)
 assert.deepEqual(JSON.parse(JSON.stringify(series)),[
  {date:'2026-12-12',income:800,expense:0},
  {date:'2026-12-13',income:1200,expense:350}
 ])
 run("session={user:'owner',managed:true,role:'owner',entitlement:{active:true}}")
 context.response={user:'owner',workspaces:[{user:'owner',role:'owner'},{user:'away',role:'editor'}],members:[{user:'reader',role:'viewer'}]}
 await run("dispatch('workspaces')")
 assert.doesNotMatch(run("$('dialog').innerHTML"),/teamMember|其他店舖帳號|授權其他店主/)
 assert.match(run("$('dialog').innerHTML"),/switch:away/)
 assert.equal(calls[0].headers['X-Tally-Workspace'],undefined)
 run("clearImageCache=async()=>{};const awayData=blank('Away')")
 context.response={role:'viewer',file:{user:'away',format:'Tallymint-2',data:run('awayData')},revision:4,entitlement:{active:true,plan:'trial'}}
 await run("dispatch('switch:away')")
 assert.equal(calls.at(-1).headers['X-Tally-Workspace'],'away')
 assert.equal(run('session.role'),'viewer')
 assert.equal(run('session.revision'),4)
 assert.equal(run('d.name'),'Away')
 assert.equal(run('tab'),0)
 assert.equal(run("allowed('stockcsv')||allowed('tab:3')||allowed('pending')"),false)
 assert.equal(run("allowed('detail:sku')&&allowed('tab:4')"),true)
 assert.equal(run("held({viewerInventory:true,items:[{id:'sku',reserved:2}]},'sku')"),2)
 await run("cloud('/api/entitlement')")
 assert.equal(calls.at(-1).headers['X-Tally-Workspace'],'away')
 await run("cloud('/api/auth/session')")
 assert.equal(calls.at(-1).headers['X-Tally-Workspace'],'away')
 assert.doesNotMatch(run('settings()'),/deleteAccount|billing|data-do="mfa"/)
 assert.doesNotMatch(run('catalog()'),/data-do="new"/)
 assert.equal(run("allowed('more')"),false)
 assert.match(run("staffRoles()"),/唯讀只可查貨品/)
 assert.doesNotMatch(run("staffRoles()"),/兩種權限均可查看/)
 assert.equal(run("orderTone({state:'unpaid'})"),'amber')
 assert.equal(run("orderTone({state:'cancelled'})"),'quiet')
 assert.equal(run("orderTone({state:'sent'})"),'green')
 await assert.rejects(run('update(()=>{})'),/唯讀/)
 run("session.role='editor';tab=8")
 assert.match(run('catalog()'),/data-do="new"/)
 run("tab=0")
 assert.doesNotMatch(run('catalog()'),/data-do="new"/)
 await assert.rejects(run("dispatch('deleteAccount')"),/權限/)
 run("cart={one:1}")
 await assert.rejects(run("dispatch('switch:owner')"),/清空/)
 run("cart={};session.role='owner';session.user='owner'")
 context.response={enabled:false}
 await run("dispatch('mfa')")
 assert.match(run("$('dialog').innerHTML"),/啟用雙重認證/)
 context.response={enabled:true}
 await run("dispatch('mfa')")
 assert.match(run("$('dialog').innerHTML"),/停用雙重認證/)
 run("session=null;d=demoShop();tab=5;render()")
 assert.ok(run("overview().indexOf('今日工作台')<overview().indexOf('收支走勢')"))
 assert.match(run("dailyDesk()"),/aria-label="今日新單，/)
 assert.match(run("dailyDesk()"),/class="work-item" data-do="order:/)
 const follow=run(`(()=>{const a={id:'a'},b={id:'b'},c={id:'c'};return followUpOrders({expired:[],urgent:[a],due:[a,b],unpaid:[],shipping:[c],pickup:[]}).map(r=>({id:r.order.id,reasons:r.reasons,next:r.next}))})()`);
 assert.deepEqual(JSON.parse(JSON.stringify(follow)),[{id:'a',reasons:['留貨快到期','留貨待付款'],next:'核對留貨'},{id:'b',reasons:['留貨待付款'],next:'核對收款'},{id:'c',reasons:['已付款待寄件'],next:'安排寄件'}]);
 assert.ok(run("overview().indexOf('今日工作台')<overview().indexOf('收支概況')"))
 run("tab=1;orderQuery='@sample';stage='all';render()")
 assert.match(run("orders()"),/value="@sample"/)
 assert.match(run("$('#orderCount').textContent"),/2 張訂單/)
 run("session=null;d=demoShop();tab=6;render()")
 assert.match(run('customers()'),/並非已核實的客戶身分/)
 assert.match(run("$('#customerCount').textContent"),/組相符稱呼或帳號/)
 run("location.pathname='/demo';d=demoShop()")
 assert.equal(run("free(d,d.items.find(i=>i.sku==='DEMO-LAST-1'))"),1)
 assert.equal(run("d.orders.find(o=>o.customer==='@demo.shipping').state"),'paid')
 assert.equal(run("d.orders.find(o=>o.customer==='@demo.shipping').kind"),'direct')
 run("stage='all';showOrders('00000000')")
 assert.match(run("$('#orderCount').textContent"),/^1 張訂單/)
 assert.match(run("$('#orders').innerHTML"),/@demo.shipping/)
 run("location.pathname='';session=null;d=demoShop();filter='noImage';d.items[0].img='';delete d.items[0].art")
 assert.equal(run('stockRows().length'),1)
 // Selected sixth variant stays visible; list shows price/photo and viewer cannot edit.
 run("d=blank('Stock UX');session=null;q='';filter='all';cart={};stockView='grid';for(let j=0;j<6;j++)upsert(d,{id:'v'+j,sku:'VAR-'+j,name:'Test bag',specs:[{label:'物料',value:'布 '+j}],price:12800,cost:0,stock:5,low:1,img:'',art:['bag','#d1a26e','#f9efdc']},true);selected={'Test bag':'v5'};showTiles()")
 assert.match(run("$('#tiles').innerHTML"),/data-do="choose:v5"[^>]*aria-pressed="true"/)
 assert.match(run("$('#tiles').innerHTML"),/全部 6 款/)
 run("q='物料 布 5';stockView='list';showTiles()")
 assert.equal(run('stockRows().length'),1)
 assert.match(run("$('#tiles').innerHTML"),/class="thumb"/)
 assert.match(run("$('#tiles').innerHTML"),/HK\$128\b/)
 run("session={user:'reader',role:'viewer',managed:true};showTiles()")
 assert.doesNotMatch(run("$('#tiles').innerHTML"),/data-do="(?:edit|plus):/)
 assert.equal(run("allowed('stockReset')"),true)
 run("session=null;tab=8;q='';filter='all';d.items[0].archived=true")
 assert.equal(run('stockRows().length'),6)
 run("filter='active'");assert.equal(run('stockRows().length'),5)
 run("filter='archived'");assert.equal(run('stockRows().length'),1)
 run("filter='low'");assert.equal(run('stockRows().length'),0)
 run("tab=0;filter='all'");assert.equal(run('stockRows().length'),5)
 run("tab=8;filter='all';q='VAR-0'");assert.equal(run('stockRows().length'),1)
 run("session=null;cart={v5:5};d.items.find(i=>i.id==='v5').stock=1;tab=0")
 await run("dispatch('minus:v5')")
 assert.equal(run('cart.v5'),4)
 run("cart={};q='';filter='all';stockView='grid';d=demoShop()")
 run("shippingFilter='pickup';showShipping(d.orders.find(o=>o.state==='paid').lines[0].sku)")
 assert.match(run("$('#shippingCount').textContent"),/^1 張/)
 run("showShipping('missing tracking code')")
 assert.match(run("$('#shippingCount').textContent"),/^0 張/)
 // A successful 409 rebase renumbers the new order. The caller must receive
 // the committed record, or the confirmation and customer DM show another order's number.
 await run(`(async()=>{
  d=blank('Concurrency');const item={id:'last',sku:'LAST',name:'Bag',color:'Black',size:'M',stock:2,cost:100,price:500,low:0};upsert(d,item,true);
  session={user:'owner',managed:true,role:'owner',revision:1,entitlement:{active:true}};pro=true;
  const remote=structuredClone(d),f={customer:'Remote',ship:'自取',method:'現金',hours:24};const other=place(remote,{last:1},f,true);
  let calls=0;cloud=async(path,method,p)=>{if(++calls===1){const e=Error('conflict');e.status=409;e.data={file:{format:'Tallymint-2',user:'owner',data:remote},revision:2};throw e}assert.equal(p.revision,2);assert.equal(p.file.data.orders.length,2);return {ok:true,revision:3}};
  uploadImages=async()=>{};cacheUser=async()=>{};render=()=>{};closeBox=()=>{};toast=()=>{};
  const result=await createOrder(n=>place(n,{last:1},{...f,customer:'Local'},true));
  assert.equal(result.number,'TM-00002');assert.equal(other.number,'TM-00001');assert.equal(result,d.orders.find(o=>o.id===result.id));assert.equal(free(d,d.items[0]),0);
  orderView(result);assert.match($('dialog').innerHTML,/TM-00002/);
 })()`)
 await run(`(async()=>{
  d=blank('Retry');upsert(d,{id:'last',sku:'LAST',name:'Bag',color:'Black',size:'M',stock:3,cost:0,price:100,low:0},true);
  session={user:'owner',managed:true,role:'owner',revision:1,entitlement:{active:true}};pro=true;
  const form={};submittingForm=form;let saved,puts=0,fnCalls=0;
  cloud=async(path,method='GET',p)=>{
   if(path==='/api/shop/reconcile'){assert.equal(p.operation_id,saved.operation_id);return {state:'committed',revision:2}}
   if(method==='GET'){const latest=structuredClone(saved.file);latest.data.name='Updated elsewhere';return {file:latest,revision:3,role:'owner'}};
   puts++;saved=structuredClone(p);throw Error('response lost after commit')
  };
  const fn=n=>{fnCalls++;return place(n,{last:1},{mode:'direct',directState:'paid',customer:'Synthetic',ship:'自取',method:'現金'},true)};
  await assert.rejects(createOrder(fn),/上次提交結果未確認/);
  const marker=pendingMarker();assert.equal(marker.op,saved.operation_id);
  await assert.rejects(dispatch('plus:last'),/上次提交結果未確認/);
  assert.equal(JSON.stringify(marker).includes('Synthetic'),false);
  submittingForm={};await assert.rejects(createOrder(fn),/上次提交結果未確認/);
  submittingForm=form;const order=await createOrder(fn);
  assert.equal(puts,1);assert.equal(fnCalls,1);assert.equal(d.orders.length,1);assert.equal(d.money.length,1);assert.equal(order.id,saved.file.data.orders[0].id);assert.equal(pendingMarker(),null);assert.equal(session.revision,3);assert.equal(d.name,'Updated elsewhere');
  submittingForm=null;
 })()`)
 await run(`(async()=>{
  d=demoShop();session={user:'owner',managed:true,role:'editor',staff:true,actor:'worker',revision:1,entitlement:{active:true}};
  rememberIntent({user:'owner',marker:{op:crypto.randomUUID(),at:Date.now(),order:null}});
  const remote=blank('Viewer');remote.viewerInventory=true;
  cloud=async(path)=>path==='/api/entitlement'?{active:true}:{role:'viewer',file:{user:'owner',format:'Tallymint-2',data:remote},revision:2};
 })()`)
 await poll();
 assert.equal(run('session.role'),'viewer');
 assert.equal(run('writeIntent'),null);
 assert.equal(run('d.orders.length'),0);
 assert.equal(run('pendingMarker()'),null);
 run(`d=blank('測試店舖');d.methods=[{type:'FPS',label:'測試',holder:'TEST HOLDER',ref:'TEST REF'}];
 const messageOrder={state:'hold',no:'TM-MSG',lines:[{name:'帆布袋',qty:2}],fee:0,total:400,method:'FPS · 測試',
  customer:'PRIVATE CUSTOMER',address:{tel:'PRIVATE PHONE'},until:Date.now()+86400000};`)
 assert.ok(run("orderMessage(messageOrder,'留貨確認')").includes(run("dt(messageOrder.until)")))
 assert.equal(run("orderMessageOptions({...messageOrder,until:Date.now()-1000}).length"),0)
 assert.doesNotMatch(run("orderMessage(messageOrder,'留貨確認')"),/付款|TEST REF|PRIVATE/)
 run("messageOrder.state='unpaid'")
 assert.doesNotMatch(run("orderMessage(messageOrder,'訂單確認')"),/TEST REF|PRIVATE/)
 assert.match(run("orderMessage(messageOrder,'付款通知')"),/FPS · TEST HOLDER · TEST REF/)
 assert.doesNotMatch(run("orderMessage(messageOrder,'付款通知')"),/PRIVATE/)
 assert.equal(run("orderMessageOptions({...messageOrder,state:'sent',ship:'順豐送貨',tracking:''}).includes('運單號碼通知')"),false)
 assert.throws(()=>run("checkOrderTemplate('{{address}}')"),/不支援/)
 run("recordMemo(messageOrder,'<b>memo</b>','VIP,內部','owner')");assert.doesNotMatch(run("orderMessage(messageOrder,'訂單確認')"),/memo|VIP|內部/)
 const backupAccess=JSON.parse(run(`(()=>{const s=session;try{const out={};for(const role of ['owner','editor','viewer']){session={role};out[role]=allowed('backup')}return JSON.stringify(out)}finally{session=s}})()`));assert.deepEqual(backupAccess,{owner:true,editor:false,viewer:false});
 console.log('PASS memo stays out of replies and backup action is owner-only');
 const i11=run(`(()=>{const saved={d};try{
  d=blank('I11 message privacy');d.methods=[{type:'FPS',label:'測試'}];d.preorderBatches=[{id:'b1',name:'Batch One',expectedAt:Date.now()+86400000}];d.money=[];
  const today=day(),line=(id,qty=1)=>({id:'l'+id,sku:'S'+id,name:'Item '+id,qty,price:1000,cost:998877,costKnown:true});
  const base=(id,state,extra={})=>({id,number:'I-'+id,state,total:1000,fee:0,method:'FPS · 測試',customer:'PUBLIC CUSTOMER',lines:[line(id)],address:{name:'RECIPIENT_SECRET',tel:'PHONE_SECRET',where:'ADDRESS_SECRET'},internalHistory:[{note:'NOTE_SECRET',tags:['TAG_SECRET'],at:1,actor:'owner'}],proof:'PROOF_SECRET',...extra});
  const cases=[base('hold','hold',{until:Date.now()+86400000}),base('unpaid','unpaid'),base('unpaidDeposit','unpaid',{paymentVersion:1}),base('paidSelf','paid',{ship:'自取'}),base('sentPickup','sent',{ship:'自取'}),base('sentShip','sent',{ship:'順豐送貨',tracking:'TRACK-OK'}),base('sentPartial','sent',{ship:'自取',paymentVersion:1}),base('expired','expired'),base('cancelled','cancelled'),base('refunded','refunded'),base('preUnpaid','unpaid',{kind:'preorder',preorderBatchId:'b1',preorderAllocated:0,lines:[line('preUnpaid',2)]}),base('preArrived','unpaid',{kind:'preorder',preorderBatchId:'b1',preorderAllocated:2,lines:[line('preArrived',2)]})];
  d.money.push({order:'paidSelf',amount:1000,date:today},{order:'sentPartial',amount:1000,date:today},{order:'sentPartial',amount:-100,date:today},{order:'preArrived',amount:300,date:today});
  const seen=new Set(),secrets=['RECIPIENT_SECRET','PHONE_SECRET','ADDRESS_SECRET','NOTE_SECRET','TAG_SECRET','PROOF_SECRET','998877','TAG_SECRET'];
  for(const o of cases)for(const type of orderMessageOptions(o)){const msg=orderMessage(o,type);seen.add(type);for(const secret of secrets)assert.ok(!msg.includes(secret),type+' leaked '+secret)}
  for(const k of Object.keys(orderTemplateIds))assert.ok(seen.has(k),'missing template '+k);
  for(const key of ['address','phone','note','cost','proof'])assert.throws(()=>checkOrderTemplate('{{'+key+'}}'),/不支援/);
  assert.equal(orderTemplateFields.some(k=>['address','phone','note','cost','proof'].includes(k)),false);
  return JSON.stringify({count:seen.size,types:[...seen].sort()});
 }finally{d=saved.d}})()`);
 const i11Result=JSON.parse(i11);assert.equal(i11Result.count,18);assert.ok(i11Result.types.includes('部分退款通知')&&i11Result.types.includes('運單號碼通知')&&i11Result.types.includes('等待到貨通知'));console.log('PASS all 18 order reply templates exclude address phone note proof and cost, reject custom variables');
 const i12=await run(`(async()=>{const saved={d,modal,copy};let body='',confirm,copied=[];try{
  d=blank('I12 message guard');d.methods=[{type:'FPS',label:'測試'}];const o={id:'i12o',number:'I12-1',state:'unpaid',paymentVersion:1,total:1000,fee:0,customer:'Guest',ship:'自取',method:'FPS · 測試',at:Date.now(),lines:[{id:'x',sku:'X',name:'X',qty:1,price:1000,cost:100,costKnown:true}]};d.orders=[o];d.money=[];
  const before=orderMessageOptions(o);assert.ok(!before.includes('收款確認')&&!before.includes('自取通知'));assert.throws(()=>orderMessage(o,'收款確認'),/不適用/);
  recordOrderPayment(d,o.id,'payment',300,'FPS · 測試',day());const partial=orderMessageOptions(o);assert.ok(partial.includes('訂金通知')&&partial.includes('尾數提醒'));assert.ok(!partial.includes('收款確認'));assert.equal(o.state,'unpaid');
  const cancelled=structuredClone(o);cancelled.state='cancelled';assert.deepEqual(orderMessageOptions(cancelled),['取消訂單通知']);assert.throws(()=>orderMessage(cancelled,'收款確認'),/不適用/);
  recordOrderPayment(d,o.id,'payment',700,'FPS · 測試',day());assert.equal(o.state,'paid');assert.ok(orderMessageOptions(o).includes('收款確認'));
  modal=(_,html,fn)=>{body=html;confirm=fn};copy=async(s)=>{copied.push(s)};dm(o);assert.ok(body.includes('收款確認'));
  d.orders[0]=structuredClone(o);d.orders[0].state='unpaid';let stale=false;try{await confirm({messageType:'收款確認',msg:'stale'})}catch(e){stale=/已更新/.test(e.message)}assert.equal(stale,true);assert.equal(copied.length,0);
  return JSON.stringify({beforeNoReceipt:!before.includes('收款確認'),partialNoReceipt:!partial.includes('收款確認'),cancelledOnly:true,stale,noCopy:copied.length===0});
 }finally{({d,modal,copy}=saved)}})()`);assert.deepEqual(JSON.parse(i12),{beforeNoReceipt:true,partialNoReceipt:true,cancelledOnly:true,stale:true,noCopy:true});console.log('PASS unpaid/partial/cancelled states never offer paid notification and stale message submit is rejected');

 run("session=null; d=blank('Report'); period='2026-12'; d.items=[{id:'s',name:'商品',sku:'S',stock:3,cost:0}]; d.orders=[{id:'o',state:'paid',total:600,fee:0,lines:[{...d.items[0],qty:2}]}]; d.money=[{date:'2026-12-14',order:'o',amount:600,method:'FPS'}]")
 assert.match(run("report()"),/貨品毛利<b>未能計算<\/b>.*2 件已售貨品.*3 件現貨/)
 run("d.items[0].cost=75; d.orders[0].lines[0].cost=50")
 assert.match(run("report()"),/貨品毛利<b class="amount">HK\$5<\/b>/)
 assert.match(run("report()"),/目前現貨成本<b>HK\$2.25<\/b>/)
 const skuh=JSON.parse(run(`(()=>{
  const saved={d,q,filter,tab,catalogSort};
  try{
   tab=8;filter='all';q='';catalogSort='recent';d=blank('SKU History');
   const base={price:100,cost:0,low:0,stock:1,color:'黑',size:'M'};
   upsert(d,{...base,id:'a',sku:'NEW-A',name:'Bag A',skuHistory:['OLD-A']},null);
   const hist=d.items[0].skuHistory;
   let renameRejected=false,dupSku=false,dupBarcode=false,historyUsesOther=false,malformed=false,dupHistory=false,mergeReject=false;
   try{upsert(d,{...base,id:'a',sku:'RENAMED-A',name:'Bag A'},null)}catch(e){renameRejected=/不可修改/.test(e.message)}
   try{upsert(d,{...base,id:'b',sku:'OLD-A',name:'Bag B'},null)}catch(e){dupSku=/重複/.test(e.message)}
   try{upsert(d,{...base,id:'b',sku:'OLD-B',name:'Bag B',barcode:'OLD-A'},null)}catch(e){dupBarcode=/重複/.test(e.message)}
   try{upsert(d,{...base,id:'b',sku:'OLD-B',name:'Bag B',skuHistory:['NEW-A']},null)}catch(e){historyUsesOther=/重複/.test(e.message)}
   try{upsert(d,{...base,id:'b',sku:'OLD-B',name:'Bag B',skuHistory:'OLD-A'},null)}catch(e){malformed=/格式/.test(e.message)}
   try{upsert(d,{...base,id:'b',sku:'OLD-B',name:'Bag B',skuHistory:['OLD-X','old-x']},null)}catch(e){dupHistory=/重複/.test(e.message)}
   upsert(d,{...base,id:'a',sku:'NEW-A',name:'Bag A',skuHistory:['OLD-A'],customCode:'自家-A1'},null);
   const merged=structuredClone(d);merged.items.push({...merged.items[0],id:'b',sku:'OLD-A',name:'Bag B'});
   try{validateMergedShop(merged)}catch(e){mergeReject=/重複/.test(e.message)}
   q='OLD-A';const found=stockRows().map(r=>r.i.id);
   q='自家-A1';const foundCustom=stockRows().map(r=>r.i.id);
   return JSON.stringify({hist,renameRejected,dupSku,dupBarcode,historyUsesOther,malformed,dupHistory,mergeReject,found,foundCustom,count:d.items.length,sku:d.items[0].sku,customCode:d.items[0].customCode});
  }finally{({d,q,filter,tab,catalogSort}=saved)}
 })()`));
 assert.deepEqual(skuh,{hist:['OLD-A'],renameRejected:true,dupSku:true,dupBarcode:true,historyUsesOther:true,malformed:true,dupHistory:true,mergeReject:true,found:['a'],foundCustom:['a'],count:1,sku:'NEW-A',customCode:'自家-A1'});
 console.log('PASS SKU is immutable, legacy history remains unique/searchable and custom code is editable/searchable');
 const redeemUi=JSON.parse(await run(`(async()=>{
   const prev={d,session,modal,cloud};let m={},billingHas=false,redeemCopy=false,confirmTitle='',confirmHtml='',afterTitle='',afterHtml='';
  try{
   d=blank('RedeemUI');session={managed:true,role:'owner',user:'owner'};
   modal=(title,html,fn)=>{m={title,html,fn}};
   cloud=async path=> path==='/api/entitlement'
    ? {active:true,plan:'pro',until:1900000000,limits:{items:300,orders:1000}}
    : path==='/api/commercial/account'
    ? {grants:[{source_type:'redemption',plan:'pro',created:1700000000,effective_end:1900000000,state:'active'}],entitlement:{plan:'pro',until:1900000000}}
    : path==='/api/commercial/redemption/preview'
    ? {preview:{benefit_type:'plan_days',plan:'pro',duration_days:30,hint:'AB12',current_plan:'pro',current_until:1700000000,new_until:1702592000}}
    : path==='/api/commercial/redemption/redeem'
    ? {entitlement:{active:true,plan:'pro',until:1702592000,limits:{items:300,orders:1000}},result:{benefit_type:'plan_days'}}
    : (()=>{throw Error('unexpected '+path)})();
   await dispatch('billing');billingHas=m.html.includes('commercialAccount');
   await dispatch('redeemCode');redeemCopy=m.html.includes('兌換碼不是折扣碼');
    await m.fn({code:'TMRD-TEST'});confirmTitle=m.title;confirmHtml=m.html||'';
   await m.fn({});afterTitle=m.title;afterHtml=m.html||'';
    return JSON.stringify({billingHas,redeemCopy,confirmTitle,confirmCopy:confirmHtml.includes('目前 pro 至')&&confirmHtml.includes('兌換後至')&&!confirmHtml.includes('HK$'),afterTitle,grant:afterHtml.includes('服務兌換'),effective:afterHtml.includes('至 ')});
  }finally{({d,session,modal,cloud}=prev)}
 })()`));
  assert.deepEqual(redeemUi,{billingHas:true,redeemCopy:true,confirmTitle:'確認兌換',confirmCopy:true,afterTitle:'我的兌換及權益',grant:true,effective:true});
 console.log('PASS redemption records reachable, not-a-discount copy, post-redeem account view');
 const cq=JSON.parse(await run(`(async()=>{
  const prev={d,session,modal,cloud,query:document.querySelector,get:document.getElementById};
  const oldTimer=setTimeout,oldClear=clearTimeout;const nodes=new Map();let timer=null,m={};
  const mk=()=>({value:'',hidden:false,textContent:'',disabled:false,isConnected:true,listeners:{},addEventListener(n,f){this.listeners[n]=f},focus(){}});
  try{
   d=blank('CouponUI');session={managed:true,role:'owner',user:'owner'};
   modal=(title,html,fn)=>{m={title,html,fn}};
   document.querySelector=s=>nodes.get(s)||nodes.set(s,mk()).get(s);
   document.getElementById=id=>nodes.get('#'+id)||nodes.set('#'+id,mk()).get('#'+id);
   setTimeout=(fn,ms)=>{timer=fn;return 1};clearTimeout=()=>{};
   cloud=async(path,method,body)=>{
    if(path==='/api/commercial/account')return {policy:{plans:{pro:{name:'Pro',price_minor:2900,products:300},max:{name:'Max',price_minor:5900,products:500}},payment_methods:{FPS:{enabled:true,label:'FPS',ref:'TEST'}},billing_period_days:31,pricing_approved:true}};
    if(path==='/api/commercial/coupon/quote'){
     if(body.code==='BAD'){const e=Error('code unavailable');e.status=400;throw e}
     return {quote:{discount_minor:1450,payable_minor:1450,valid_until:1900000000,normal_price_minor:2900,remaining_total:49,remaining_shop:2,cycle_limit:3}};
    }
    throw Error('unexpected '+path);
   };
   await dispatch('newBilling');
   const title=m.title,hasClear=m.html.includes('id="couponClear"');
   const codeInput=nodes.get('dialog [name=code]'),msg=nodes.get('#couponQuote');
   codeInput.value='IGSHOP50';codeInput.listeners.input();await timer();
   const quoteText=msg.textContent;
   nodes.get('#couponClear').onclick();
   const cleared=codeInput.value===''&&msg.textContent.indexOf('目前：')===0;
   codeInput.value='BAD';codeInput.listeners.input();await timer();
   const badText=msg.textContent;
   return JSON.stringify({title,hasClear,quoteText,cleared,badText});
  }finally{({d,session,modal,cloud}=prev);document.querySelector=prev.query;document.getElementById=prev.get;setTimeout=oldTimer;clearTimeout=oldClear}
 })()`));
 assert.equal(cq.title,'付款／續期');assert.equal(cq.hasClear,true);
 assert.match(cq.quoteText,/減免 HK\$14\.50/);assert.match(cq.quoteText,/可用次數 49（本店剩 2）/);
 assert.equal(cq.cleared,true);assert.match(cq.badText,/優惠碼未能套用/);assert.match(cq.badText,/應付 HK\$29/);
 console.log('PASS coupon quote closure, remaining count, explicit remove, invalid code keeps quote');
 const avail=JSON.parse(run(`(()=>{
  const saved=d;
  try{
   d=blank('Available');upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:5,low:1,img:''},true);
   const o=place(d,{a:2},{ship:'自取',customer:'Guest',mode:'hold',hours:24,method:'待付款'},true);
   const on=orderQuickActions(o,true),off=orderQuickActions(o,false);
   return JSON.stringify({on:on.includes('可售更新'),after:on.includes('可售 3'),off:off.includes('可售更新')});
  }finally{d=saved}
 })()`));
 assert.deepEqual(avail,{on:true,after:true,off:false});
 console.log('PASS order success page shows updated available stock');
 const searchUi=JSON.parse(run(`(()=>{
  const saved={d,tab,customerQuery,shippingQuery,session,signupOptions,shippingFilter,summary:customerSummary};
  try{
   d=blank('SearchUI');session=null;signupOptions={};tab=6;shippingFilter='pending';customerQuery='';shippingQuery='';
   customerSummary=()=>[];showCustomers('');const customerEmpty=document.querySelector('#customerRows').innerHTML;
   customerSummary=()=>[{key:'a',name:'A',orders:[{id:'1',at:1}],latest:1,received:0}];showCustomers('zzz');const customerNoMatch=document.querySelector('#customerRows').innerHTML;
   showShipping('');const shippingEmpty=document.querySelector('#shippingRows').innerHTML;
   showShipping('zzz');const shippingNoMatch=document.querySelector('#shippingRows').innerHTML;
   customerSummary=saved.summary;
   const customersHtml=customers(),shippingHtml=shipping();
   return JSON.stringify({hasCustomerReset:customersHtml.includes('customerReset'),hasShippingReset:shippingHtml.includes('shippingReset'),
    customerEmpty:customerEmpty.includes('未有客戶紀錄'),customerNoMatch:customerNoMatch.includes('未有符合搜尋的客戶'),
    shippingEmpty:shippingEmpty.includes('目前沒有待處理訂單'),shippingNoMatch:shippingNoMatch.includes('未有符合搜尋的訂單')});
  }finally{({d,tab,customerQuery,shippingQuery,session,signupOptions,shippingFilter}=saved);customerSummary=saved.summary}
 })()`));
 assert.deepEqual(searchUi,{hasCustomerReset:true,hasShippingReset:true,customerEmpty:true,customerNoMatch:true,shippingEmpty:true,shippingNoMatch:true});
 console.log('PASS customer/shipping search clear buttons and distinct empty states');
 const quick=JSON.parse(run(`(()=>{
  const saved={d,session};try{
   d=blank('Shortcuts');session=null;
   for(const id of ['a','b','c'])upsert(d,{id,sku:id.toUpperCase(),name:'Item '+id,specs:[],price:100,cost:0,stock:5,low:1,img:''},true);
   place(d,{a:2,b:1},{ship:'自取',customer:'Guest',mode:'hold',hours:24,method:'待付款'},true);
   const html=shortcutItems(),cat=catalog();
   return JSON.stringify({common:html.includes('常用'),recent:html.includes('最近'),chip:html.includes('data-do="detail:a"'),scan:cat.includes('data-do="scan"'),label:cat.includes('常用及最近貨品')});
  }finally{({d,session}=saved)}
 })()`));
 assert.deepEqual(quick,{common:true,recent:true,chip:true,scan:true,label:true});
 console.log('PASS quick Sale scan entry and frequent/recent product shortcuts');
 const ordSort=JSON.parse(run(`(()=>{
  const saved={d,orderSort,orderPage,orderQuery,stage,ordersFrom,ordersUntil};
  try{
   d=blank('OrderSort');upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:10,low:1,img:''},true);
   const oa=place(d,{a:1},{ship:'自取',customer:'SortA',mode:'hold',hours:24,method:'待付款'},true);
   const ob=place(d,{a:1},{ship:'自取',customer:'SortB',mode:'hold',hours:24,method:'待付款'},true);
   const oc=place(d,{a:1},{ship:'自取',customer:'SortC',mode:'hold',hours:24,method:'待付款'},true);
   oa.at=100;ob.at=200;oc.at=300;oa.total=100;ob.total=300;oc.total=200;
   stage='all';ordersFrom='';ordersUntil='';orderPage=1;orderQuery='';
   const html=()=>document.querySelector('#orders').innerHTML;
   const before=(x,y)=>html().indexOf(x)<html().indexOf(y);
   orderSort='recent';showOrders('');const recent=before('SortC','SortB')&&before('SortB','SortA');
   orderSort='oldest';showOrders('');const oldest=before('SortA','SortB')&&before('SortB','SortC');
   orderSort='amount';showOrders('');const amount=before('SortB','SortC')&&before('SortC','SortA');
   orderSort='amountAsc';showOrders('');const amountAsc=before('SortA','SortC')&&before('SortC','SortB');
   const sortControl=orders().includes('id="orderSort"');
   const whole=html().includes('data-order-open="'+oa.id+'"')&&html().includes('role="link"');
   return JSON.stringify({recent,oldest,amount,amountAsc,sortControl,whole,handler:typeof document.querySelector('#orders').onclick});
  }finally{({d,orderSort,orderPage,orderQuery,stage,ordersFrom,ordersUntil}=saved)}
 })()`));
 assert.deepEqual(ordSort,{recent:true,oldest:true,amount:true,amountAsc:true,sortControl:true,whole:true,handler:'function'});
 console.log('PASS order list sort modes, whole-row link semantics and click handler');
 const monthUi=JSON.parse(run(`JSON.stringify({jan:shiftMonth('2026-01',-1),dec:shiftMonth('2025-12',1),mar:shiftMonth('2024-03',-1),buttons:month().includes('monthNow')&&month().includes('monthPrev')})`));
 assert.deepEqual(monthUi,{jan:'2025-12',dec:'2026-01',mar:'2024-02',buttons:true});
 console.log('PASS report quick current/previous month buttons and shiftMonth boundaries');
 const danger=JSON.parse(run(`(()=>{
  const saved={d,session,modal};let body='';
  try{
   d=blank('Danger');session={managed:true,role:'owner',user:'owner'};modal=(_,html)=>{body=html};
   upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:20,low:1,img:''},true);
   const hold=place(d,{a:1},{ship:'自取',customer:'H',mode:'hold',hours:24,method:'待付款'},true);
   orderView(hold);const hh=body,hi=hh.indexOf('更多操作及歷史紀錄'),hm=hi>=0?hh.slice(0,hi):'',hd=hh.slice(hi);
   const holdCancelMain=hm.includes('data-do="cancel:'+hold.id+'"'),holdCancelDetail=hd.includes('data-do="cancel:'+hold.id+'"');
   const paid=place(d,{a:1},{ship:'自取',customer:'P',mode:'direct',directState:'paid',method:'現金'},true);
   orderView(paid);const ph=body,pi=ph.indexOf('更多操作及歷史紀錄'),pm=pi>=0?ph.slice(0,pi):'',pd=ph.slice(pi);
   const refundMain=pm.includes('data-do="refund:'+paid.id+'"'),refundDetail=pd.includes('data-do="refund:'+paid.id+'"');
   return JSON.stringify({holdCancelMain,holdCancelDetail,refundMain,refundDetail,timeline:hh.includes('訂單時間線')});
  }finally{({d,session,modal}=saved)}
 })()`));
 assert.deepEqual(danger,{holdCancelMain:false,holdCancelDetail:true,refundMain:false,refundDetail:true,timeline:true});
 console.log('PASS dangerous cancel/refund actions live in order secondary details');
 const scrollMem=JSON.parse(await run(`(async()=>{
  const saved={tab,pageScroll,session,oldY:window.scrollY,oldTo:window.scrollTo};const calls=[];
  try{
   session=null;tab=5;pageScroll={};window.scrollTo=(x,y)=>{window.scrollY=y;calls.push(y)};
   window.scrollY=111;await dispatch('tab:8');window.scrollY=222;await dispatch('tab:5');
   return JSON.stringify({calls,restored:window.scrollY===111,mem:pageScroll});
  }finally{({tab,pageScroll,session}=saved);window.scrollY=saved.oldY;window.scrollTo=saved.oldTo}
 })()`));
 assert.deepEqual(scrollMem,{calls:[0,111],restored:true,mem:{5:111,8:222}});
 console.log('PASS per-tab scroll memory restores previous position');
 const pages=JSON.parse(run(`(()=>{const saved={d,orderPage,orderQuery,stage,orderSort};try{
  d=blank('Paging');upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:30,low:1,img:''},true);
  for(let i=0;i<26;i++)place(d,{a:1},{ship:'自取',customer:'P'+i,mode:'hold',hours:24,method:'待付款'},true);
  orderPage=1;orderQuery='';stage='all';orderSort='recent';showOrders('');
  const first=(document.querySelector('#orders').innerHTML.match(/<article class="order-list-row"/g)||[]).length;
  const pager=document.querySelector('#orderPages').innerHTML;
  orderPage=2;showOrders('');const second=(document.querySelector('#orders').innerHTML.match(/<article class="order-list-row"/g)||[]).length;
  return JSON.stringify({first,second,paged:pager.includes('第 1 / 2 頁')});
 }finally{({d,orderPage,orderQuery,stage,orderSort}=saved)}})()`));
 assert.deepEqual(pages,{first:25,second:1,paged:true});
 console.log('PASS order list 25-row pagination page counts');
 const verifyUi=JSON.parse(run(`(()=>{
  const saved={d,session,pro};try{
   d=blank('Verify UI');
   session={user:'v',role:'owner',staff:false,managed:true,actor:'v',displayName:'V',entitlement:{active:true,plan:'trial',until:Date.now()+86400000,email_verified:false,limits:{}}};
   const h=settings();
   const r={section:h.includes('帳戶電郵'),unverified:h.includes('未驗證'),guide:h.includes('重新寄出驗證電郵'),paste:h.includes('data-do="verifyPaste"'),onboardingHidden:!h.includes('data-do="onboarding"'),emailChange:!!h.includes('data-do="emailChange"')};
   showEmailVerification();r.popupPaste=document.querySelector('dialog').innerHTML.includes('data-do="verifyPaste"');closeBox();
   verifyTokenDialog();r.tokenInput=document.querySelector('dialog').innerHTML.includes('name="verifyToken"');closeBox();
   r.handler=typeof verifyTokenDialog==='function';
   return JSON.stringify(r);
  }finally{({d,session,pro}=saved)}
 })()`));
  assert.deepEqual(verifyUi,{section:true,unverified:true,guide:true,paste:true,onboardingHidden:false,emailChange:true,popupPaste:true,tokenInput:true,handler:true});
 const vt=JSON.parse(run(`JSON.stringify({raw:verificationToken('Abc_123-x'),hash:verificationToken('https://x.test/app#verify=abc_123-X'),query:verificationToken('https://x.test/app?verify=querytok'),bad:verificationToken('https://x.test/app#other=1')})`));
 assert.deepEqual(vt,{raw:'Abc_123-x',hash:'abc_123-X',query:'querytok',bad:''});
 assert.ok(!fs.readFileSync('ui.js','utf8').includes('Stripe 訂閱'));
 console.log('PASS email verification settings entry, token dialog and Stripe wording');
 const emailChangeUi=JSON.parse(await run(`(async()=>{const saved={d,session,pro,cloud};try{
  d=blank('Email Change UI');session={user:'v',role:'owner',staff:false,managed:true,actor:'v',displayName:'V',entitlement:{active:true,plan:'trial',until:Date.now()+86400000,email_verified:true,limits:{}}};
  cloud=async path=>path==='/api/auth/session'?{user:'v',account_email:'old@example.com'}:(()=>{throw Error('unexpected '+path)})();
  const h=settings();await emailChangeDialog();const dlg=document.querySelector('dialog').innerHTML;
  return JSON.stringify({button:h.includes('data-do="emailChange"'),dialog:dlg.includes('name="email"')&&dlg.includes('name="password"'),old:dlg.includes('old@example.com'),handler:typeof emailChangeDialog==='function'});
 }finally{({d,session,pro,cloud}=saved)}})()`));
 assert.deepEqual(emailChangeUi,{button:true,dialog:true,old:true,handler:true});
 console.log('PASS settings email-change entry and new-address confirmation dialog');
 const actorTimeline=JSON.parse(run(`(()=>{const saved={d,session};try{
  d=blank('Actor Timeline');upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:8,low:1,img:''},true);session={managed:true,role:'owner',user:'actor-owner',actor:'Owner A'};
  const o=place(d,{a:1},{ship:'順豐送貨',customer:'Actor Guest',receiver:'Guest',tel:'91234567',where:'Old',mode:'hold',hours:24,method:'待付款'},true);
  correctOrderAddress(d,o.id,{receiver:'Guest',tel:'91234567',where:'New',reason:'客人要求更改'},'Owner A');
  extendHold(o,1,'客人要求','Owner A');
  amendOrder(d,o.id,{a:2},'0','客人要求更改','Owner A');
  d.money.unshift({id:'timeline-pay',order:o.id,amount:5000,at:1700000000100,paymentEvent:'payment',method:'現金',actor:'Owner A'});
  d.moves.unshift({id:'timeline-move',itemId:'a',sku:'A',delta:-1,at:1700000000200,reason:'交付 '+orderNo(o),actor:'Owner A'});
  const ev=orderEvents(o),stamp=dt(1700000000100),legacy=orderEvents({id:'legacy',number:'TM-OLD',at:1700000000000,state:'sent',customer:'Old',lines:[],total:0,ship:'自取'});
  return JSON.stringify({addr:o.addressChanges[0].actor,hold:o.holdExtensions[0].actor,items:o.itemChanges[0].actor,text:['更改交收資料 · 客人要求更改 · Owner A','延長留貨 · 客人要求 · Owner A','修改貨品及運費 · 客人要求更改 · Owner A'].every(x=>ev.includes(x)),money:ev.includes('收款 HK$50 · Owner A'),move:ev.includes('交付 · A · -1 · Owner A'),hkt:ev.includes('訂單時間線（香港時間）')&&ev.includes(stamp),legacy:legacy.includes('開單 · 未記錄')&&!legacy.includes('undefined')&&!legacy.includes('更改交收資料')});
 }finally{({d,session}=saved)}})()`));
 assert.deepEqual(actorTimeline,{addr:'Owner A',hold:'Owner A',items:'Owner A',text:true,money:true,move:true,hkt:true,legacy:true});
 console.log('PASS order change actors are stored and shown in timeline');
 const syncUi=JSON.parse(run(`(()=>{const oldOnline=navigator.onLine,saved=session;try{
  session={syncAt:Date.UTC(2026,11,16,12,34),syncRevision:4,offline:false};navigator.onLine=true;const online=syncStatusText();
  navigator.onLine=false;const offline=syncStatusText();session.offline=true;const flagged=syncStatusText();
  session={syncAt:0,syncRevision:0,offline:false};noteSynced(1765880000000,9);
  return JSON.stringify({online,offline,flagged,syncAt:session.syncAt,syncRevision:session.syncRevision});
 }finally{navigator.onLine=oldOnline;session=saved}})()`));
 assert.ok(syncUi.online.startsWith('最後同步 ')&&syncUi.online.includes('HKT'));
 assert.equal(syncUi.offline,'離線 · 未同步');assert.equal(syncUi.flagged,'離線 · 未同步');
 assert.equal(syncUi.syncAt,1765880000000);assert.equal(syncUi.syncRevision,9);
 console.log('PASS sync status shows confirmed time and refuses to claim sync while offline');
 const emptyCtas=JSON.parse(run(`(()=>{const saved={d,session,signupOptions,tab,q,filter,stockView,groupFilters,shippingQuery,shippingFilter,customerQuery};try{
  d=blank('Empty CTAs');session={managed:true,role:'owner',user:'owner',entitlement:{active:true,email_verified:true}};signupOptions={customers:true};q='';filter='all';groupFilters=[];shippingQuery='';shippingFilter='pending';customerQuery='';tab=8;
  stockView='list';showTiles();const stockOwner=document.querySelector('#tiles').innerHTML;
  showShipping('');const shipEmpty=document.querySelector('#shippingRows').innerHTML;
  upsert(d,{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:2,low:1,img:''},true);place(d,{a:1},{ship:'自取',customer:'Guest',mode:'direct',directState:'paid',method:'現金'},true);
  shippingFilter='pending';showShipping('zzz');const shipReset=document.querySelector('#shippingRows').innerHTML;
  q='zzz';stockView='list';showTiles();const stockFilter=document.querySelector('#tiles').innerHTML;
  d=blank('Empty CRM');showCrm('');const crmOwner=document.querySelector('#customerRows').innerHTML;
  d=blank('Viewer empty');session={managed:true,role:'viewer',user:'owner',entitlement:{active:true,email_verified:true}};q='';filter='all';stockView='list';showTiles();const stockViewer=document.querySelector('#tiles').innerHTML;
  return JSON.stringify({stockOwner:stockOwner.includes('data-do=\"new\"')&&stockOwner.includes('data-do=\"import\"'),stockFilter:stockFilter.includes('data-do=\"stockReset\"'),shipEmpty:shipEmpty.includes('data-do=\"tab:0\"'),shipReset:shipReset.includes('data-do=\"shippingReset\"'),crmOwner:crmOwner.includes('data-do=\"crmEdit\"')&&crmOwner.includes('data-do=\"customerImport\"'),viewerNoWrite:!stockViewer.includes('data-do=\"new\"')&&!stockViewer.includes('data-do=\"import\"')&&stockViewer.includes('data-do=\"tab:0\"')});
 }finally{({d,session,signupOptions,tab,q,filter,stockView,groupFilters,shippingQuery,shippingFilter,customerQuery}=saved)}})()`));
 assert.deepEqual(emptyCtas,{stockOwner:true,stockFilter:true,shipEmpty:true,shipReset:true,crmOwner:true,viewerNoWrite:true});
 console.log('PASS empty states offer role-aware add/import/clear-search CTAs');
 const imageZoom=JSON.parse(run(`(()=>{const s=session;try{session={role:'viewer'};const viewer=allowed('photo:x');session={role:'owner'};return JSON.stringify({viewer,owner:allowed('photo:x')})}finally{session=s}})()`));
 assert.deepEqual(imageZoom,{viewer:true,owner:true});
 console.log('PASS product large image is available to viewer and owner');
 const wording=JSON.parse(run(`JSON.stringify({pickup:orderStatus({state:'paid',ship:'自取'}),ship:orderStatus({state:'paid',ship:'順豐送貨'}),state:states.paid})`));
 assert.deepEqual(wording,{pickup:'已付款待交收',ship:'已付款待交收',state:'已付款待交收'});
 const statusSource=fs.readFileSync('ui.js','utf8'),landingSource=fs.readFileSync('web/landing.html','utf8');
 const statesSource=(statusSource.match(/states=\{[^}]*\}/)||[''])[0],statusFn=statusSource.slice(statusSource.indexOf('function orderStatus('),statusSource.indexOf('function preorderEnabled('));
 for(const [file,src] of [['ui.js states',statesSource],['ui.js orderStatus',statusFn],['web/landing.html',landingSource]])for(const term of ['待寄件','待交付','待自取'])assert.ok(!src.includes(term),file+' still has '+term);
 assert.ok(statusSource.includes("summary('待寄件',w.shipping.length,'shipfilter:shipping')")&&statusSource.includes("summary('待交收',w.pickup.length,'shipfilter:pickup')"),'V2 Today task categories must stay explicit');
 console.log('PASS paid-awaiting-delivery status terminology is unified; V2 Today categories distinguish shipping and pickup');
 const uiSrc=fs.readFileSync('ui.js','utf8'),adminSrc=fs.readFileSync('web/admin.html','utf8'),landingSrc=fs.readFileSync('web/landing.html','utf8');
 assert.ok(uiSrc.includes('stroke-width="1.8"')&&uiSrc.includes('aria-hidden="true"'));
 assert.ok(adminSrc.includes('stroke-width:1.8;stroke-linecap:round')&&!adminSrc.includes('stroke-width:1.7;'));
 assert.ok(landingSrc.includes('stroke-width="1.8"')&&!landingSrc.includes('stroke-width="1.9"')&&landingSrc.includes('aria-hidden="true"'));
 console.log('PASS outline icon strokes are unified at 1.8 with aria-hidden decoration');
 const supplierAccess=JSON.parse(run(`(()=>{const s=session;try{const out={};for(const role of ['owner','editor','viewer']){session={role};out[role]=allowed('suppliersCsv')}return JSON.stringify(out)}finally{session=s}})()`));
 assert.deepEqual(supplierAccess,{owner:true,editor:false,viewer:false});
 console.log('PASS supplier CSV action is owner-only and hidden from staff/viewer');
 const draftUi=JSON.parse(run(`(()=>{const saved={d,session,cart,checkoutDraft,tab},key='tallymint:checkout:draft-owner',old=sessionStorage.getItem(key);try{
  d=blank('Draft');d.items=[{id:'a',sku:'A',name:'Bag',specs:[],price:100,cost:0,stock:3,low:1,img:''}];
  session={managed:true,role:'owner',user:'draft-owner',entitlement:{active:true,email_verified:true}};
  cart={a:2};checkoutDraft={draftId:'draft-1',customerPick:'c1',customer:'Private',receiver:'Secret'};stashCheckoutDraft();const raw=sessionStorage.getItem(key)||'';
  cart={};checkoutDraft={};tab=5;sessionStorage.removeItem('tallymint:write:draft-owner');restoreCheckoutDraft();const valid={qty:cart.a,draft:checkoutDraft.draftId,tab,clean:!raw.includes('Private')&&!raw.includes('Secret')&&!raw.includes('customerPick')};
  cart={a:2};checkoutDraft={draftId:'draft-2'};stashCheckoutDraft();cart={};checkoutDraft={};d.items[0].stock=1;restoreCheckoutDraft();return JSON.stringify({valid,dropped:Object.keys(cart).length,key:sessionStorage.getItem(key)??null});
 }finally{({d,session,cart,checkoutDraft,tab}=saved);if(old===null)sessionStorage.removeItem(key);else sessionStorage.setItem(key,old)}})()`));
 assert.deepEqual(draftUi,{valid:{qty:2,draft:'draft-1',tab:0,clean:true},dropped:0,key:null});
 console.log('PASS reload checkout draft persists only cart/draftId and drops unavailable stock');
 await run("(async()=>{const saved={session,signupOptions,modal,cloud,reset,d},pending=new Map(memoryPending);\ntry{\n session=null;signupOptions={};let title='',body='',submitFn,requiresMfa=false,wrong=false,calls=[];\n modal=(t,b,f)=>{title=t;body=b;submitFn=f};reset=()=>{};\n const proof='x'.repeat(43);\n cloud=async(path,method,data)=>{calls.push({path,data});if(path.endsWith('/request'))return {ok:true,challenge:proof};if(path.endsWith('/verify')){if(wrong)throw Error('wrong code');return {ok:true,token:proof,mfa_required:requiresMfa}}return {ok:true,token:proof}};\n for(const enabled of [false,true]){\n  requiresMfa=enabled;forgot();assert.equal(title,'忘記密碼？');await submitFn({email:'fixture@example.test'});assert.equal(title,'驗證電郵');\n  wrong=true;await assert.rejects(()=>submitFn({email_code:'00000000'}),/wrong code/);assert.equal(title,'驗證電郵');assert.doesNotMatch(body,/電郵驗證成功/);\n  wrong=false;await submitFn({email_code:'00000042'});\n  if(enabled){assert.equal(title,'雙重身分驗證');assert.match(body,/電郵驗證成功/);assert.doesNotMatch(body,/雙重認證成功/);await submitFn({mfa_code:'123456'})}\n  assert.equal(title,'設定新密碼');assert.match(body,/電郵驗證成功/);assert.equal(body.includes('雙重認證成功'),enabled);assert.equal(body.includes('雙重認證'),enabled);\n  await submitFn({pw:'example-password',again:'example-password'});assert.equal(title,'密碼已成功重設');assert.match(body,/新密碼設定成功/);assert.equal(body.includes('雙重認證'),enabled);\n }\n recoveryHelp();assert.doesNotMatch(body,/mailto:/);signupOptions.support_email='help@example.test';recoveryHelp();assert.match(body,/mailto:help%40example.test/);\n assert.equal(calls.filter(x=>x.path.endsWith('/mfa')).length,1);\n}finally{({session,signupOptions,modal,cloud,reset,d}=saved);memoryPending.clear();for(const [k,v] of pending)memoryPending.set(k,v)}\n})()")
 console.log('PASS password recovery conditional MFA, staged confirmations, error and support UI')
 console.log('PASS reports use historical cost and withhold gross profit when sold cost is unknown')
 console.log('PASS order message previews keep customer contact private and only include payment details on request')
 console.log('PASS pending recovery cannot suppress staff downgrade or mutate the basket')
 console.log('PASS lost response checks original receipt without recreating an order')
 console.log('PASS committed order number after concurrent rebase')
 console.log('PASS workspace selection, role controls, MFA settings, missing image filter and fulfilment search')
}
test().catch(e=>{console.error(e);process.exitCode=1})
