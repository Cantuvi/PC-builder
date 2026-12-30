"""One-off check: which stores answer an openly identified job from GitHub. Reads robots.txt first and obeys it."""
import re, time, json, urllib.request, urllib.error, urllib.robotparser as rp
UA = 'price-check-bot/1.0'
PAGES = {
 'https://www.centrecom.com.au': ['/amd-ryzen-7-7800x3d-am5-5ghz-8c-16t-processor-without-cooler'],
 'https://www.ple.com.au': ['/'],
 'https://www.bpctech.com.au': ['/product/ld5u08g60c380v-rgd-lexar-ld5u08g60c380v-rgd-ddr5-udimm-16gb-kit-2-x-8gb-6000-mt-s-1-35v-cl38-thor-g2-oc-heatsink-black-intel-xmp-3-0-amd-expo.html'],
 'https://www.mwave.com.au': ['/products/id-cooling-frozn-a620-pro-se-cpu-air-cooler-ac89464'],
}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=30) as r:
            return r.status, r.read(3_000_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, e.read(20000).decode('utf-8', 'replace')
    except Exception as e: return 0, repr(e)
for h, paths in PAGES.items():
    s, t = get(h + '/robots.txt'); print('\n==', h, 'robots', s); print('\n'.join(t.splitlines()[:60])[:2500])
    if s != 200: print('robots.txt not readable: stop here'); continue
    p = rp.RobotFileParser(); p.parse(t.splitlines()); print('crawl-delay', p.crawl_delay(UA))
    for x in paths:
        if not p.can_fetch(UA, h + x): print('DISALLOWED', x); continue
        time.sleep(5); s, b = get(h + x)
        title = re.search(r'<title[^>]*>(.*?)</title>', b, re.S)
        print('page', s, len(b), title and title[1].strip()[:120])
        print('human check?', bool(re.search(r'cf-chl|challenge-platform|captcha-delivery|Just a moment', b)))
        print('prices', re.findall(r'"price"\s*:\s*"?([\d.]+)', b)[:6], re.findall(r'"availability"\s*:\s*"([^"]+)', b)[:4])
