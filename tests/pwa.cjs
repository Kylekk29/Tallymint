const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm')
const origin='https://shop.example',handlers={},matched=[],installed=[]
let offline=false
const context={URL,location:{origin},self:{addEventListener:(type,fn)=>handlers[type]=fn},
 caches:{open:async()=>({addAll:async urls=>installed.push(...urls),match:async req=>{matched.push(req.url);return 'shell'}}),keys:async()=>[],delete:async()=>true},
 fetch:async()=>{if(offline)throw Error('offline');return 'network'},Response:{error:()=> 'error'}}
vm.runInNewContext(fs.readFileSync('web/sw.js','utf8'),context)
async function run(){
 let install;handlers.install({waitUntil:p=>install=p});await install
 assert.deepEqual(installed,['/app','/index.html','/app.webmanifest','/icon-192.png','/icon-512.png'])
 function request(path,method='GET'){let result;handlers.fetch({request:{url:new URL(path,origin).href,method},respondWith:p=>result=p});return result}
 for(const path of ['/api/shop','/api/auth/session','/api/images/demo/a','/shop/demo','/admin','/admin.html','/track','/track.html','/?verify=secret','/app?reset=secret','/app?anything=1','https://other.example/app'])assert.equal(request(path),undefined,path)
 assert.equal(request('/app','POST'),undefined);assert.equal(await request('/app'),'network')
 offline=true;assert.equal(await request('/app'),'shell');assert.deepEqual(matched,[origin+'/app'])
 console.log('PASS exact public shell fallback; private routes and query URLs bypass')
}
run().catch(e=>{console.error(e);process.exitCode=1})
