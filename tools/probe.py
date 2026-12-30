"""One-off check: find the guide's parts in the sitemaps that PLE and Mwave publish for automated readers."""
import re, time, gzip, urllib.request, urllib.error, urllib.robotparser as rp
from concurrent.futures import ThreadPoolExecutor
UA = 'price-check-bot/1.0'
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=30) as r:
            b = r.read(40_000_000); return r.status, (gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, ''
    except Exception as e: return 0, repr(e)
P='https://www.ple.com.au/products/'; M='https://www.mwave.com.au/products/'
def body(b): return re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style|svg)\b.*?</\1>',' ',b,flags=re.S)))
def show(u, pats, n=5, w=130):
    s,b=get(u); print('\n##',u[-90:],s,len(b))
    for p in pats:
        ms=list(re.finditer(p,b)); print(f'-- {p} x{len(ms)}')
        for m in ms[:n]: print('   ',re.sub(r'\s+',' ',b[max(0,m.start()-w):m.end()+w]))
    t=body(b)
    for m in list(re.finditer(r'(?i)in stock|out of stock|available at supplier|add to cart|notify me|sold out|pre-?order|backorder|length|dimensions',t))[:14]: print('  T',t[max(0,m.start()-70):m.end()+90])
show(P+'651834/amd-ryzen-5-5600-6-core-12-thread-up-to-44ghz-am4-with-wraith-stealth-cooler',[r'application/ld\+json',r'(?i)itemprop="?(price|availability)',r'(?i)product:price',r'(?i)stock[a-z]*"?\s*[:=]',r'\$\s?\d{3}'])
time.sleep(3)
show(P+'683131/asus-radeon-rx-9060-xt-dual-16gb-gddr6',[r'(?i)"availability"',r'\$\s?\d{3}'],3)
time.sleep(3)
show(M+'amd-ryzen-5-7500x3d-6-core-12-threads-up-to-45ghz-am5-cpu-desktop-processor-ac92757',[r'"availability"',r'(?i)available at supplier',r'(?i)inventory|stock[-_]status'],4)
time.sleep(3)
show(M+'xfx-amd-radeon-rx-7600-speedster-swft210-core-edition-8gb-gddr6-video-card-ac87636',[r'"availability"',r'(?i)stock[-_]status'],4)
