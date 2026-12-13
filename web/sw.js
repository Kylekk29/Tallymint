const name='tmshop-61c0fb92c8aae8';
self.addEventListener('install',event=>event.waitUntil(caches.open(name).then(c=>c.addAll(['./','./index.html','./app.webmanifest','./icon-192.png','./icon-512.png']))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tmshop-')&&k!==name).map(k=>caches.delete(k))))))
self.addEventListener('fetch',event=>{if(event.request.method==='GET')event.respondWith(fetch(event.request).catch(()=>caches.match(event.request,{ignoreSearch:true})))})
