from pathlib import Path as P
import hashlib, json,struct,zlib
def rd(name):return P(name).read_text(encoding='utf8')
def write(name,s):P(name).write_text(s,encoding='utf8')
pub=rd('public.json')
code=(rd('core.js')+'\n'+rd('ui.js')).replace('__PUBLIC__',pub)
page=rd('page.html').replace('__CODE__',code)
P("web").mkdir(exist_ok=True)
write('Tallymint.html',page.replace('__META__',''))
write('web/index.html',page.replace('__META__','<link rel="manifest" href="./app.webmanifest"><link rel="apple-touch-icon" href="./icon-192.png">'))
write('License-Desk.html',rd('issuer.html').replace('__PUBLIC__',pub))
write('web/app.webmanifest',json.dumps(dict(name="Tallymint 小店管家",short_name="Tallymint",scope="./",start_url="./",display="standalone",theme_color="#5140bd",background_color="#f6f6fa",icons=[dict(src=f"icon-{n}.png",sizes=f"{n}x{n}",type="image/png") for n in (192,512)])))
for n in (192,512):
 def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
 def pixel(x,y):
  x/=n;y/=n
  if (.23<x<.77 and .28<y<.39) or (.44<x<.56 and .38<y<.75):return b'\xff\xff\xff'
  if (x-.72)**2+(y-.685)**2<.065**2:return b'\xcd\xf8\x85'
  return b'\x51\x40\xbd'
 raw=b''.join(b'\0'+b''.join(pixel(x,y) for x in range(n)) for y in range(n))
 P(f'web/icon-{n}.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
write('web/sw.js',"""const name='tmshop-61c0fb92c8aae8';
const imageCache='tm-images-v1';
self.addEventListener('install',event=>event.waitUntil(caches.open(name).then(c=>c.addAll(['./','./index.html','./app.webmanifest','./icon-192.png','./icon-512.png']))))
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('tmshop-')&&k!==name).map(k=>caches.delete(k))))))
self.addEventListener('message',event=>{if(event.data?.type==='CLEAR_IMAGES'&&/^[a-z0-9_.-]{3,40}$/.test(event.data.user||''))event.waitUntil(caches.open(imageCache).then(async c=>{for(const req of await c.keys())if(new URL(req.url).pathname.startsWith('/api/images/'+event.data.user+'/'))await c.delete(req)}))})
self.addEventListener('fetch',event=>{const u=new URL(event.request.url);if(event.request.method!=='GET'||u.origin!==location.origin)return;
if(u.pathname.startsWith('/api/images/')){event.respondWith((async()=>{const c=await caches.open(imageCache),hit=await c.match(event.request);if(hit)return hit;const res=await fetch(event.request);if(res.ok&&res.type!=='opaque')await c.put(event.request,res.clone());return res})());return}
event.respondWith(fetch(event.request).catch(()=>caches.match(event.request,{ignoreSearch:true})))})
""")
