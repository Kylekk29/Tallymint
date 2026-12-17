const name='tmshop-cloud-v79';
self.addEventListener('install',event=>event.waitUntil(caches.open(name).then(c=>c.addAll(['./app','./index.html','./app.webmanifest','./icon-192.png','./icon-512.png']))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tmshop-')&&k!==name||k==='tm-images-v1').map(k=>caches.delete(k))))))
self.addEventListener('fetch',event=>{const u=new URL(event.request.url);if(event.request.method!=='GET'||u.origin!==location.origin)return;if(u.pathname.startsWith('/api/')||u.pathname==='/login'||u.pathname==='/register'||u.pathname==='/admin'||u.pathname==='/admin.html'||u.pathname==='/track'||u.pathname==='/track.html'||u.pathname==='/catalogue'||u.pathname==='/catalogue.html'||u.pathname.startsWith('/shop/')||u.searchParams.has('verify')||u.searchParams.has('reset'))return;
event.respondWith(fetch(event.request).catch(()=>caches.match(event.request,{ignoreSearch:true})))})
