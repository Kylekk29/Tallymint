// Offline browser fixtures for the public order page. No merchant data or server needed.
const assert=require('node:assert/strict')
const path=require('node:path'),fs=require('node:fs')
const {chromium}=require('playwright')
const artifacts=path.resolve(__dirname,'../browser-artifacts')
const base='https://fixture.invalid/track',token='a'.repeat(64)
const sample={
 shop:'晴日選物',order:'TM-00023',until:1893456000,total:32800,ship:'順豐送貨',tracking:'DEMO-123456',
 lines:[{name:'帆布托特袋',color:'奶白',size:'大碼',price:22800,qty:1},{name:'手織杯墊',color:'霧綠',size:'圓形',price:5000,qty:2}]
}
const labels={unpaid:'等待付款',hold:'等待付款',paid:'商戶已確認收款',sent:'商戶已登記交付／寄件',expired:'留貨已過期',cancelled:'訂單已取消',refunded:'商戶已記錄退款'}
async function verify(browser,width){
 const page=await browser.newPage({viewport:{width,height:950},serviceWorkers:'block',timezoneId:'UTC'})
 page.setDefaultTimeout(4000)
 const errors=[],requests=[]
 page.on('pageerror',e=>errors.push(e.message))
 let response={json:{...sample,state:'hold'}}
 await page.route('**/*',route=>{
  const req=route.request()
  if(req.url()===base)return route.fulfill({path:path.resolve(__dirname,'../web/track.html'),contentType:'text/html; charset=utf-8'})
  if(req.url()!=='https://fixture.invalid/api/public/order'){
   errors.push('Unexpected request');return route.abort()
  }
  requests.push(req)
  return response?route.fulfill(response):route.abort()
 })
 async function expectStatus(expected){
  await page.waitForFunction(s=>!document.querySelector('#refresh').disabled&&document.querySelector('#status').textContent===s,expected)
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),width+'px overflow on '+expected)
 }
 const capture=name=>page.screenshot({path:path.join(artifacts,'track-'+name+'.png'),fullPage:true})
 try{
  await page.context().addCookies([{name:'fake',value:'blocked',url:base}])
  await page.goto(base+'#bad')
  await expectStatus('連結無效或已過期')
  assert.equal(requests.length,0)
  assert.match(await page.locator('meta[name=robots]').getAttribute('content'),/noindex/)
  assert.equal(await page.locator('meta[name=referrer]').getAttribute('content'),'no-referrer')
  await page.goto(base+'#'+token)
  await expectStatus(labels.hold)
  for(const [state,label] of Object.entries(labels)){
   response={json:{...sample,state}}
   await page.click('#refresh')
   await expectStatus(label)
   assert.equal(await page.locator('#lines li').count(),2)
   assert.match(await page.locator('#total').innerText(),/328\.00/)
   assert.match(await page.locator('#lines li').last().innerText(),/100\.00/)
   assert.equal(await page.isVisible('#expiry'),state==='hold')
   if(state==='hold')assert.match(await page.locator('#expiry').innerText(),/8:00:00.*HKT/)
   assert.equal(await page.isVisible('#tracking'),state==='sent')
   if(state==='sent')assert.equal(await page.locator('#tracking').innerText(),sample.tracking)
   if((width===1440&&state==='sent')||(width===390&&state==='hold'))await capture(state+'-'+width)
  }
  response={json:{...sample,state:'unpaid',lines:[sample.lines[0]],total:22800,payment:{received:5000,refunded:0,net:5000,due:17800},preorder:{allocated:0,expected:1893456000}}};
  await page.click('#refresh');await expectStatus('預訂 · 等待到貨');assert.match(await page.locator('#paymentSummary').innerText(),/178\.00/);assert.match(await page.locator('#paymentSummary').innerText(),/0 \/ 1/);
  response={json:{...sample,state:'paid',lines:[sample.lines[0]],total:22800,payment:{received:22800,refunded:0,net:22800,due:0},preorder:{allocated:0,expected:1893456000}}};
  await page.click('#refresh');await expectStatus('已收清 · 等待到貨');
  const color='A'.repeat(180),size='B'.repeat(180)
  response={json:{...sample,state:'sent',tracking:'X'.repeat(80),shop:'shop'.repeat(20),lines:[
   {...sample.lines[0],name:'<img src=x>'+'a'.repeat(48),color,size},
   {...sample.lines[1],color:'',size:''}
  ]}}
  await page.click('#refresh')
  await expectStatus(labels.sent)
  assert.equal(await page.locator('#lines img').count(),0)
  assert.match(await page.locator('#lines').innerText(),/<img src=x>/)
  assert.deepEqual(await page.locator('.variant').allTextContents(),[color+' · '+size+' · 數量 1','數量 2'])
  assert.ok(await page.locator('main,li,.variant').evaluateAll(nodes=>nodes.every(el=>el.scrollWidth<=el.clientWidth)))
  for(const [status,label] of [[404,'連結無效或已過期'],[429,'查詢太頻繁'],[503,'暫時無法查詢'],[0,'暫時無法查詢']]){
   response=status?{status,json:{error:'hidden'}}:null
   await page.click('#refresh')
   await expectStatus(label)
   assert.equal(await page.isVisible('#detail'),false)
   assert.equal(await page.locator('#lines li').count(),0)
   assert.equal(await page.locator('#tracking').textContent(),'')
   if(width===390&&status===404)await capture('invalid-390')
  }
  assert.equal(requests.length,15)
  for(const req of requests){
   assert.equal(req.method(),'POST')
   assert.deepEqual(req.postDataJSON(),{token})
   assert.equal(await req.headerValue('cookie'),null)
   assert.equal(await req.headerValue('referer'),null)
  }
  assert.deepEqual(errors,[])
  console.log('PASS '+width+'px public tracking states, refresh, privacy, escaping and horizontal fit')
 }finally{await page.close()}
}
async function main(){
 fs.mkdirSync(artifacts,{recursive:true})
 const browser=await chromium.launch()
 try{for(const width of [320,390,768,1024,1440])await verify(browser,width)}
 finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
