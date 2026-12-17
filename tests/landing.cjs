// Browser regression for the public homepage. Every request is intercepted locally.
const assert=require('node:assert/strict')
const path=require('node:path')
const {chromium}=require('playwright')

async function verify(browser,width){
 const page=await browser.newPage({viewport:{width,height:900},hasTouch:width<=1024,serviceWorkers:'block',reducedMotion:'reduce'})
 const errors=[]
 page.setDefaultTimeout(4000)
 page.on('pageerror',error=>errors.push(error.message))
 await page.route('**/*',route=>route.request().url()==='https://fixture.invalid/'
  ?route.fulfill({path:path.join(__dirname,'../web/landing.html'),contentType:'text/html; charset=utf-8'})
  :route.abort())
 try{
  await page.goto('https://fixture.invalid/')
  const checkWidth=async state=>{
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth)
   assert.ok(overflow<=0,`${width}px ${state} overflows by ${overflow}px`)
  }
  await checkWidth('homepage')
  assert.equal(await page.locator('html').evaluate(el=>getComputedStyle(el).touchAction),'manipulation');
  assert.equal(await page.locator('#features button').first().evaluate(el=>getComputedStyle(el).touchAction),'manipulation');
  assert.doesNotMatch(await page.locator('meta[name=viewport]').getAttribute('content'),/user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?:\D|$)/i);
  for(const href of ['/demo#reserve','/app#login']){
   const link=page.locator(`a[href="${href}"]:visible`).first()
   await link.click({trial:true})
   assert.ok((await link.innerText()).trim(),`${width}px missing link text for ${href}`)
  }
  await page.getByText('暫未能確認登記安排，仍可免費試玩。',{exact:true}).waitFor()
  assert.equal(await page.locator('a.signup:visible').count(),0,'unavailable signup must not be offered')
  const step=page.locator('#features button[data-step="1"]')
  await step.click()
  assert.equal(await step.getAttribute('aria-pressed'),'true',`${width}px step selection`)
  assert.equal(await page.locator('#features button[data-step][aria-pressed="true"]').count(),1)
  await checkWidth('feature preview')
  const faq=page.locator('#faq details').first()
  const summary=faq.locator('summary')
  if(await faq.evaluate(el=>el.open))await summary.click()
  await summary.click()
  assert.ok(await faq.evaluate(el=>el.open),`${width}px FAQ did not expand`)
  await checkWidth('expanded FAQ')
  await summary.click()
  assert.ok(!await faq.evaluate(el=>el.open),`${width}px FAQ did not close`)
  assert.deepEqual(errors,[])
  console.log(`PASS ${width}px landing links, feature selection, FAQ and horizontal fit`)
 }finally{await page.close()}
}


async function verifyPolicy(browser,options,expected){
 const page=await browser.newPage({viewport:{width:390,height:844},serviceWorkers:'block'})
 page.setDefaultTimeout(4000)
 const errors=[]
 page.on('pageerror',error=>errors.push(error.message))
 await page.route('**/*',route=>{
  const url=route.request().url()
  if(url==='https://fixture.invalid/')return route.fulfill({path:path.join(__dirname,'../web/landing.html'),contentType:'text/html; charset=utf-8'})
  if(url==='https://fixture.invalid/api/signup/options')return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(options)})
  return route.abort()
 })
 try{
  await page.goto('https://fixture.invalid/')
  await page.getByText(expected.note,{exact:true}).waitFor()
  assert.equal(await page.locator('a.signup:visible').count(),expected.signup?2:0)
  if(expected.signup)assert.equal((await page.locator('a.signup:visible').first().innerText()).trim(),expected.label)
  assert.equal(await page.locator('#plan-pro').innerText(),expected.price||'待公布')
  assert.ok(await page.locator('a[href="/demo#reserve"]').first().isVisible())
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  assert.deepEqual(errors,[])
  console.log('PASS landing policy: '+expected.note)
 }finally{await page.close()}
}

async function main(){
 const browser=await chromium.launch()
 try{
  for(const width of [320,390,768,1024,1440])await verify(browser,width)
  const policy={version:'fixture-policy',trial_days:14,pricing_approved:false,currency:'HKD',plans:{pro:{price_minor:2900,products:300}}}
  const options={managed_accounts:true,open_signup:true,email_ready:true,pilot_days:14,policy}
  await verifyPolicy(browser,options,{note:'14 日免費試用 · 毋須信用卡或邀請碼',signup:true,label:'申請試用'})
  await verifyPolicy(browser,{...options,open_signup:false},{note:'建立店舖需要邀請碼，示範店免登入。',signup:true,label:'持邀請碼登記'})
  await verifyPolicy(browser,{...options,email_ready:false},{note:'新店註冊暫停，仍可免費試玩。',signup:false})
  await verifyPolicy(browser,{...options,policy:{...policy,version:'',pricing_approved:true}},{note:'暫未能確認登記安排，仍可免費試玩。',signup:false})
  await verifyPolicy(browser,{...options,policy:{...policy,pricing_approved:true,billing_period_days:31}},{note:'14 日免費試用 · 毋須信用卡或邀請碼',signup:true,label:'申請試用',price:'HK$29 / 31 日 · 300 貨品'})
  await verifyPolicy(browser,{...options,email_ready:null},{note:'暫未能確認登記安排，仍可免費試玩。',signup:false})
 }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1})
