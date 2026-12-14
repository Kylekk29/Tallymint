// Service-worker policy regression: public shell only, exact URL matching.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm')
const origin='https://shop.example',handlers={},matched=[],installed=[]
let networkFails=false
const context={
 URL,location:{origin},
 self:{addEventListener:(type,fn)=>handlers[type]=fn},
 caches:{
  open:async name=>({addAll:async urls=>installed.push(...urls),match:async req=>{matched.push(req.url);return 'cached-shell'}}),
  keys:async()=>[],delete:async()=>true
 },
 fetch:async()=>{if(networkFails)throw Error('offline');return 'network'}
}
vm.runInNewContext(fs.readFileSync('web/sw.js','utf8'),context)
async function run(){
 let install;handlers.install({waitUntil:p=>install=p});await install;
 assert.deepEqual(installed,['/app','/index.html','/app.webmanifest','/icon-192.png','/icon-512.png'])
 const manifest=JSON.parse(fs.readFileSync('web/app.webmanifest','utf8'))
 assert.equal(manifest.start_url,'./app');assert.equal(manifest.scope,'./');assert.equal(manifest.display,'standalone')
 function request(path,method='GET'){
  let response;handlers.fetch({request:{url:new URL(path,origin).href,method},respondWith:p=>response=p})
  return response
 }
 for(const path of ['/api/shop','/api/auth/session','/api/images/shop/a','/api/public/order','/shop/demo','/admin','/admin.html','/track','/track.html','/?verify=secret','/app?reset=secret','/app?anything=1','/privacy','https://other.example/app']){
  assert.equal(request(path),undefined,path+' must bypass offline cache')
 }
 assert.equal(request('/app','POST'),undefined)
 assert.equal(await request('/app'),'network');assert.equal(matched.length,0)
 networkFails=true
 assert.equal(await request('/app'),'cached-shell')
 assert.deepEqual(matched,[origin+'/app'])
 assert.equal(request('/api/shop'),undefined)
 console.log('PASS PWA exact public-shell cache only; private routes and queries bypass')
}
run().catch(e=>{console.error(e);process.exitCode=1})
