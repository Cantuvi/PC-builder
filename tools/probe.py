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
W = {
 '5500f':'5500f','5600':r'ryzen-5-5600(?!g|x|t)','5700x':r'5700x(?!3d)','5800x3d':'5800x3d','7500f':'7500f','7500x3d':'7500x3d','7700x3d':'7700x3d','7800x3d':'7800x3d','9800x3d':'9800x3d',
 'b570':'b570','7600':r'rx-?7600(?!-?xt)','b580':'b580','5060':r'rtx-?5060(?!-?ti)','9060xt8':r'9060-?xt.*8gb?','5060ti':r'5060-?ti.*8gb?','9060xt16':r'9060-?xt.*16gb?','gre':r'9070-?gre','9070':r'rx-?9070(?!-?xt|-?gre)','9070xt':r'9070-?xt',
 'b550a':'b550m-a-pro','b550w':'b550m-ds3h-ac','b550e':'b550m-p-wi','a620':'a620am-b','b650':'b650m-pg-lightning','b850':'b850m-e-wi','b850p':'b850m-p-wi',
 'd4-16':r'3200c16d-16gvkb|ripjaws-v.*16gb.*3200','d4-32':r'3200c16d-32gis|aegis.*32gb.*3200','d5-16':r'ld5u08g60c380v|thor.*16gb','d5-32':r'ld5u16g60c380v|thor.*32gb',
 'nq1':r'nq780.*1tb|lnq780x001t','nv1':r'nv3.*1tb|1tb.*nv3|snv3s-1000','nv2':r'nv3.*2tb|2tb.*nv3|snv3s-2000',
 'cx550':'cx550','rm650':'rm650e','rm750':'rm750e','rm850':'rm850e','cc310':'cc310','air':r'air-100','xr':r'montech-xr','king':r'king-45','ax':r'assassin-x-?120','arctic':r'freezer-36','frozn':r'frozn-a620-pro',
 'win':r'windows-11-home','fhd':'gs24f14a','qhd':'q27g40e','qhdf':'27m2n3500pf','kb':'mk120'}
def store(h):
    out = [f'\n== {h}']; s, t = get(h + '/robots.txt'); p = rp.RobotFileParser(); p.parse(t.splitlines())
    todo, seen, urls = (p.site_maps() or [h + '/sitemap.xml'])[:], set(), []
    while todo and len(seen) < 40:
        m = todo.pop(0)
        if m in seen or not p.can_fetch(UA, m): continue
        seen.add(m); s, x = get(m); time.sleep(1); locs = [l.replace('&amp;', '&') for l in re.findall(r'<loc>\s*(.*?)\s*</loc>', x)]
        if '<sitemapindex' in x: todo += [l for l in locs if not re.search('blog|page|collection|metaobject', l.split('?')[0].rsplit('/', 1)[-1])]
        else: urls += locs
        out.append(f'{m[:110]} {s} {len(locs)}')
    urls = sorted(set(urls)); out.append(f'urls {len(urls)}')
    for k, r in W.items():
        c = [u for u in urls if re.search(r, u.lower()) and not re.search(r'laptop|notebook|gaming-pc|bundle|refurb', u.lower())]
        out.append(f'{k} ({len(c)}): ' + ' | '.join(u.replace(h, '') for u in c[:9]))
    return '\n'.join(out)
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(store, ['https://www.ple.com.au', 'https://www.mwave.com.au']): print(r)
