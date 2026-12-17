// Real Chromium document rendering; API replies are deliberately mocked.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{chromium}=require('playwright');
const HTML=fs.readFileSync(path.join(__dirname,'../web/catalogue.html'),'utf8'),token='a'.repeat(64);
const item={name:'<img src=x onerror=alert(1)>'+'貨品'.repeat(100),color:'白色',size:'M',price:12850};
async function prepare(page,t,responses){
 await page.goto('about:blank');
 await page.evaluate(t=>location.hash=t,t);
 await page.evaluate(responses=>{window.calls=[];window.fetch=async (url,opts)=>{calls.push({url,opts});const r=responses.shift();return {status:r.status,ok:r.status===200,json:async()=>r.data}}},responses);
 await page.setContent(HTML);
}
(async()=>{const browser=await chromium.launch();try{
 for(const width of [320,390,768,1440]){
  const page=await browser.newPage({viewport:{width,height:900}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await prepare(page,token,[{status:200,data:{title:'測試店',items:[item]}}]);await page.locator('#products li').waitFor();
  assert.equal(await page.locator('#products b').innerText(),item.name);assert.equal(await page.locator('#products img').count(),0);assert.equal(await page.locator('#products strong').innerText(),'HK$128.50');
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));const calls=await page.evaluate(()=>window.calls);
  assert.equal(calls.length,1);assert.deepEqual(JSON.parse(calls[0].opts.body),{token});assert.equal(calls[0].opts.credentials,'omit');assert.deepEqual(errors,[]);await page.close();console.log('PASS catalogue '+width);
 }
 const page=await browser.newPage();await prepare(page,token,[{status:503},{status:404}]);await page.locator('#retry').click();await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('已撤回'));assert.equal(await page.locator('#products li').count(),0);assert.equal(await page.evaluate(()=>calls.length),2);await page.close();console.log('PASS retry / revoked');
 const invalid=await browser.newPage();await prepare(invalid,'bad',[]);await invalid.waitForFunction(()=>document.querySelector('#status').textContent.includes('無效'));assert.equal(await invalid.evaluate(()=>calls.length),0);await invalid.close();console.log('PASS malformed token');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
