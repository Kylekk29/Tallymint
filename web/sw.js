// Only public, immutable-to-a-user app shell assets may be served offline.
// Never intercept API, workspace, admin, tracking or token-bearing requests.
const name='tmshop-cloud-v8';
const shell=['/app','/index.html','/app.webmanifest','/icon-192.png','/icon-512.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(name).then(c=>c.addAll(shell))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tmshop-')&&k!==name||k==='tm-images-v1').map(k=>caches.delete(k))))))
self.addEventListener('fetch',event=>{
 const u=new URL(event.request.url);
 if(event.request.method!=='GET'||u.origin!==location.origin||u.search||!shell.includes(u.pathname))return;
 event.respondWith(fetch(event.request).catch(async()=>{
  const cache=await caches.open(name);
  return cache.match(event.request)
 }))
})
