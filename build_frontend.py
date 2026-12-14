"""Generate the HTML clients, licence desk and PWA assets from source."""
from pathlib import Path
import json
import struct
import zlib

ROOT = Path(__file__).resolve().parent


def build_frontend():
    def rd(name):
        return (ROOT/name).read_text(encoding="utf8")

    def write(name, content):
        (ROOT/name).write_text(content, encoding="utf8")

    pub=rd('public.json')
    ui=rd('ui.js')
    marker='// __SHOP_SYNC__\n'
    if ui.count(marker)!=1:
        raise ValueError('Missing or duplicate shop sync source marker')
    code=(rd('core.js')+'\n'+ui.replace(marker,rd('frontend/shop_sync.js'))).replace('__PUBLIC__',pub)
    # Embed the storefront once so even the standalone client works without fetching artwork.
    landing=rd('web/landing.html')
    scene=landing.split('<svg class="scene"',1)[1].split('>',1)[1].split('</svg>',1)[0]
    page=rd('page.html').replace('__STOREFRONT__',scene).replace('__CODE__',code)
    (ROOT/"web").mkdir(exist_ok=True)
    write('Tallymint.html',page.replace('__META__',''))
    web_page=page.replace("script-src 'unsafe-inline'", "script-src 'self' 'unsafe-inline'")
    write('web/index.html',web_page.replace('__META__','<script defer src="/qrcode.js"></script><script defer src="/totp.js"></script><link rel="manifest" href="/app.webmanifest"><link rel="apple-touch-icon" href="/icon-192.png">'))
    write('License-Desk.html',rd('issuer.html').replace('__PUBLIC__',pub))
    write('web/app.webmanifest',json.dumps(dict(name="Tallymint 小店管家",short_name="Tallymint",scope="./",start_url="./app",display="standalone",theme_color="#5140bd",background_color="#f6f6fa",icons=[dict(src=f"icon-{n}.png",sizes=f"{n}x{n}",type="image/png") for n in (192,512)])))
    for n in (192,512):
     def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
     def pixel(x,y):
      x/=n;y/=n
      if (.23<x<.77 and .28<y<.39) or (.44<x<.56 and .38<y<.75):return b'\xff\xff\xff'
      if (x-.72)**2+(y-.685)**2<.065**2:return b'\xcd\xf8\x85'
      return b'\x51\x40\xbd'
     raw=b''.join(b'\0'+b''.join(pixel(x,y) for x in range(n)) for y in range(n))
     (ROOT/f'web/icon-{n}.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    # web/sw.js is maintained source; never regenerate an insecure older worker.


if __name__ == "__main__":
    build_frontend()
