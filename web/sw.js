const name='tmshop-61c0fb92c8aae8';
const imageCache='tm-images-v1';
self.addEventListener('install',event=>event.waitUntil(caches.open(name).then(c=>c.addAll(['./','./index.html','./app.webmanifest','./icon-192.png','./icon-512.png']))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tmshop-')&&k!==name).map(k=>caches.delete(k))))))
self.addEventListener('message',event=>{if(event.data?.type==='CLEAR_IMAGES'&&/^[a-z0-9_.-]{3,40}$/.test(event.data.user||''))event.waitUntil(caches.open(imageCache).then(async c=>{for(const req of await c.keys())if(new URL(req.url).pathname.startsWith('/api/images/'+event.data.user+'/'))await c.delete(req)}))})
self.addEventListener('fetch',event=>{const u=new URL(event.request.url);if(event.request.method!=='GET'||u.origin!==location.origin)return;
if(u.pathname.startsWith('/api/images/')){event.respondWith((async()=>{const c=await caches.open(imageCache),hit=await c.match(event.request);if(hit)return hit;const res=await fetch(event.request);if(res.ok&&res.type!=='opaque')await c.put(event.request,res.clone());return res})());return}
event.respondWith(fetch(event.request).catch(()=>caches.match(event.request,{ignoreSearch:true})))})
