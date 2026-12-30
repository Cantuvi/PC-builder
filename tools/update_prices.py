"""Daily price check for the PC guide.

Opens the product pages listed in parts.json at PLE and Mwave, and writes ../prices.json,
which the guide loads when someone opens it. For each part it keeps the cheapest page that
says the part can be sent now. If a page can't be read, is out of stock, or shows something
that doesn't look right, nothing is guessed: the part keeps its last price and date.
Uses no keys or accounts. Follows each store's robots.txt and waits between pages.
"""
import datetime, html, json, pathlib, re, sys, time, urllib.error, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / 'prices.json'
UA, WAIT = 'price-check-bot/1.0', 2.5
STORES = {'p': ('PLE', 'https://www.ple.com.au', '/products/'), 'm': ('Mwave', 'https://www.mwave.com.au', '/products/')}

def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=30) as r:
            return r.status, r.read(5_000_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, ''
    except Exception as e:
        return 0, type(e).__name__

def visible(page):
    page = re.sub(r'<(script|style|svg|noscript|template)\b.*?</\1>', ' ', page, flags=re.S | re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', page)))

def product(page):
    """name and price from the page's own product description"""
    def walk(d):
        if isinstance(d, list):
            for x in d: yield from walk(x)
        elif isinstance(d, dict):
            yield d
            for x in d.values(): yield from walk(x)
    for raw in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page, re.S):
        try: data = json.loads(raw)
        except ValueError: continue
        for d in walk(data):
            if d.get('@type') not in ('Product', 'ProductGroup'): continue
            offers = [o for o in walk([d.get('offers'), d.get('hasVariant')]) if 'price' in o]
            if d.get('name') and offers and {o.get('priceCurrency', 'AUD') for o in offers} == {'AUD'} and len({float(o['price']) for o in offers}) == 1:
                return html.unescape(d['name']), float(offers[0]['price'])
    return None

def in_stock(store, text):
    if store == 'p': return bool(re.search(r'Delivery In stock', text))
    return bool(re.search(r'In stock at Mwave', text)) and not re.search(r'Awaiting stock', text)

def read(store, page, part):
    """(price, length) or a reason why this page can't be used"""
    got = product(page)
    if not got: return 'no price found'
    name, price = got
    if not re.search(part['must'], name + ' ', re.I) or part.get('not') and re.search(part['not'], name, re.I): return f'different product: {name[:80]}'
    if not part['ref'] * .4 <= price <= part['ref'] * 2.5: return f'unlikely price {price}'
    text = visible(page)
    if not in_stock(store, text): return f'not ready to send ({price:g})'
    n = re.search(r'\bLength (\d{3})(?:\.\d)? ?mm', text)
    return price, int(n[1]) if n else None

def run(key, parts):
    label, host, base = STORES[key]; found, log, read_ok = {}, [], 0
    status, robots = get(host + '/robots.txt')
    if status not in (200, 404): return {}, [f'{label}: robots.txt gave {status}, so nothing was read'], 0
    rules = urllib.robotparser.RobotFileParser(); rules.parse(robots.splitlines())
    for pid, part in parts.items():
        for entry in part.get(key, []):
            slug, name = entry if isinstance(entry, list) else (entry, None)
            url = host + base + slug
            if not rules.can_fetch(UA, url): log.append(f'{label} {pid}: not allowed by robots.txt'); continue
            time.sleep(WAIT); status, page = get(url)
            res = read(key, page, part) if status == 200 else f'page gave {status}'
            if isinstance(res, tuple) or res.startswith('not ready'): read_ok += 1
            if isinstance(res, tuple) and name and not res[1]: res = 'no length given, so it might not fit a case'
            if isinstance(res, str): log.append(f'{label} {pid}: {res}'); continue
            offer = {'p': res[0], 'st': label, 'u': url}
            if name: offer.update(n=name, len=res[1])
            log.append(f"{label} {pid}: ${res[0]:g}" + (f' {name}, {res[1]}mm' if name else ''))
            if pid not in found or offer['p'] < found[pid]['p']: found[pid] = offer
    return found, log, read_ok

def merge(old, finds, today):
    """newest offers win; parts with none keep what they had"""
    out = dict(old)
    for pid in {k for f in finds for k in f}:
        offers = sorted((f[pid] for f in finds if pid in f), key=lambda o: o['p'])
        out[pid] = {**offers[0], 'd': today}
        if len(offers) > 1: out[pid]['alt'] = offers[1]
    return dict(sorted(out.items()))

def main():
    parts = json.loads((HERE / 'parts.json').read_text())['parts']
    old = json.loads(OUT.read_text())['parts'] if OUT.exists() else {}
    today = datetime.datetime.now(ZoneInfo('Australia/Sydney')).date().isoformat()
    with ThreadPoolExecutor(2) as ex: res = list(ex.map(lambda k: run(k, parts), STORES))
    for _, log, _ in res: print('\n'.join(log), '\n')
    new = merge(old, [r[0] for r in res], today)
    OUT.write_text(json.dumps({'checked': today, 'parts': new}, indent=1, ensure_ascii=False) + '\n')
    fresh = sum(x['d'] == today for x in new.values()); print(f'{fresh} of {len(parts)} parts have a price from today')
    bad = [STORES[k][0] for k, r in zip(STORES, res) if not r[2]]
    if bad: print('Nothing could be read at', ', '.join(bad)); sys.exit(1)

if __name__ == '__main__': main()
