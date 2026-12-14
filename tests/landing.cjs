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
  for(const href of ['/demo','/app#register','/app#login']){
   const link=page.locator(`a[href="${href}"]:visible`).first()
   await link.click({trial:true})
   assert.ok((await link.innerText()).trim(),`${width}px missing link text for ${href}`)
  }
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

async function main(){
 const browser=await chromium.launch()
 try{
  for(const width of [320,390,768,1024,1440])await verify(browser,width)
 }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1})
