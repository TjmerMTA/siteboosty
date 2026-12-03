#!/usr/bin/env python3
"""Build the static pages of siteboosty.com from one template and the i18n dictionaries.

    python3 _src/build.py          # writes index.html, ru/index.html, en/index.html, 404.html, sitemap.xml

No dependencies. Sources live in _src/ (Jekyll on GitHub Pages ignores folders that start with "_",
so they are never served). Shared CSS/JS are edited directly in /assets/ and get a ?v=<hash> on every build.

Template syntax (kept tiny on purpose):
  {{key}}            dictionary or page value, HTML-escaped
  {{!key}}           page value inserted as raw HTML (only values built here)
  {{> name}}         include _src/parts/name.html
  {{#key}}...{{/key}} block shown only when the value is truthy
A missing key stops the build, so a typo never reaches the live site.
"""
import hashlib, html, json, os, re, sys
from datetime import date

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
SITE = 'https://siteboosty.com'
LANGS = ['uk', 'ru', 'en']
HOME = {'uk': '/', 'ru': '/ru/', 'en': '/en/'}
LABEL = {'uk': ('UA', 'Українська'), 'ru': ('RU', 'Русский'), 'en': ('EN', 'English')}
OG_LOCALE = {'uk': 'uk_UA', 'ru': 'ru_RU', 'en': 'en_US'}
# Blog link slot: the link appears in header and footer as soon as the blog page exists in the repo.
BLOG = {'uk': '/blog/', 'ru': '/ru/blog/', 'en': None}
REVIEWS_FIRST = 10  # reviews written into the HTML; the rest come with "show more"
JS_KEYS = re.compile(r'^(p\.|pm\.visit$|rv\.(safe|pers|count)$|cur$|pl\.|g\.)')


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote', rel)


def vhash(rel):
    return hashlib.sha1(open(os.path.join(ROOT, rel), 'rb').read()).hexdigest()[:10]


def render(tpl, ctx, depth=0):
    if depth > 5:
        raise RuntimeError('include loop')
    tpl = re.sub(r'\{\{>\s*([\w-]+)\s*\}\}', lambda m: render(read(SRC, 'parts', m.group(1) + '.html'), ctx, depth + 1), tpl)

    def need(k):
        if k not in ctx:
            raise KeyError('template key missing: ' + k)
        return ctx[k]
    tpl = re.sub(r'\{\{#([\w.]+)\}\}(.*?)\{\{/\1\}\}', lambda m: m.group(2) if need(m.group(1)) else '', tpl, flags=re.S)
    tpl = re.sub(r'\{\{!([\w.]+)\}\}', lambda m: str(need(m.group(1))), tpl)
    return re.sub(r'\{\{([\w.-]+)\}\}', lambda m: html.escape(str(need(m.group(1))), quote=True), tpl)


# ---------- reviews (data from /reviews.js, also used by the page script) ----------
def load_reviews():
    js = read(ROOT, 'reviews.js')
    rv = json.loads(re.search(r'var RV=(\[.*?\]);\s*\n', js, re.S).group(1))
    avg = float(re.search(r'var RV_AVG=([\d.]+)', js).group(1))
    crit = json.loads(re.search(r'var RV_CRIT=(\[[^\]]*\])', js).group(1))
    return rv, avg, crit


def num(v, lang):  # same output as toLocaleString(loc,{minimumFractionDigits:1,maximumFractionDigits:2})
    s = ('%.2f' % v).rstrip('0')
    s = s + '0' if s.endswith('.') else s
    return s if lang == 'en' else s.replace('.', ',')


def initials(name):
    return ''.join(w[0] for w in name.split()[:2] if w).upper()


def review_card(o, d, lang):  # keep in step with card() in assets/site.js
    e = html.escape
    sc = sum(o['r']) / len(o['r']) / 2
    if o['av']:
        av = '<img class="av" src="/img/reviews/av/%s.webp" alt="" loading="lazy" width="30" height="30">' % e(o['av'])
    else:
        av = '<span class="av">%s</span>' % e(initials(o['nm']))
    amount = '{:,}'.format(o['a']).replace(',', ' ')
    score = ('%.1f' % sc) if lang == 'en' else ('%.1f' % sc).replace('.', ',')
    kind = d['rv.safe'] if o['s'] else d['rv.pers']
    return ('<article class="rc%s"><div class="rc-task"><span>%s</span><b>%s %s</b></div><blockquote>%s</blockquote>'
            '<div class="rc-by">%s<b>%s</b><small>%s · %s/5</small></div></article>') % (
        ' big' if len(o['x']) > 150 else '', e(o['t']), amount, e(d['cur']), e(o['x']), av, e(o['nm']), e(kind), score)


# ---------- head pieces ----------
def alternates():
    out = ['<link rel="alternate" hreflang="%s" href="%s%s">' % (l, SITE, HOME[l]) for l in LANGS]
    out.append('<link rel="alternate" hreflang="x-default" href="%s/">' % SITE)
    return '\n'.join(out)


def lang_links(cur):
    out = []
    for l in LANGS:
        short, full = LABEL[l]
        attr = ' aria-current="page"' if l == cur else ''
        out.append('<a href="%s" hreflang="%s" lang="%s" title="%s"%s>%s</a>' % (HOME[l], l, l, full, attr, short))
    return ''.join(out)


def preload(lang):
    files = ['onest-latin.woff2'] if lang == 'en' else ['onest-cyrillic.woff2', 'onest-latin.woff2', 'plexmono-cyrillic.woff2']
    return '\n'.join('<link rel="preload" href="/fonts/%s" as="font" type="font/woff2" crossorigin>' % f for f in files)


def ld_json(d, lang):
    data = {
        '@context': 'https://schema.org', '@type': 'ProfessionalService', '@id': SITE + '/#business',
        'name': 'SiteBoosty', 'url': SITE + HOME[lang], 'image': SITE + '/og.png', 'description': d['ld.desc'],
        'telephone': '+380686573262', 'areaServed': 'UA', 'priceRange': d['ld.price'],
        'sameAs': ['https://t.me/webdev342'],
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer support', 'telephone': '+380686573262',
                         'url': 'https://t.me/webdev342', 'areaServed': 'UA', 'availableLanguage': ['uk', 'ru', 'en']},
    }
    # No address and no rating on purpose: no public address; self-served review markup is not eligible.
    return '<script type="application/ld+json">\n%s\n</script>' % json.dumps(data, ensure_ascii=False, indent=1).replace('</', '<\\/')


def blog_url(lang):
    u = BLOG.get(lang)
    return u if u and os.path.exists(os.path.join(ROOT, u.strip('/'), 'index.html')) else ''


def base_ctx(d, lang, home_page):
    return dict(d, _lang=lang, _logo='#top' if home_page else HOME[lang], _base='' if home_page else HOME[lang],
                _blog=blog_url(lang), _langs=lang_links(lang if home_page else None), _preload=preload(lang),
                _vcss=vhash('assets/site.css'), _vjs=vhash('assets/site.js'))


def main():
    dicts = {l: json.loads(read(SRC, 'i18n', l + '.json')) for l in LANGS}
    rv, avg, crit = load_reviews()
    page_tpl = read(SRC, 'page.html')
    pages = {}
    for lang in LANGS:
        d = dicts[lang]
        a = num(avg, lang)
        js_dict = {k: v for k, v in d.items() if JS_KEYS.match(k)}
        js_dict['_lang'] = lang
        extra = '<script>window.L=%s;</script>\n<script src="/reviews.js?v=%s" defer></script>' % (
            json.dumps(js_dict, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'), vhash('reviews.js'))
        ck = ['rv.c1', 'rv.c2', 'rv.c3', 'rv.c4', 'rv.c5']
        ctx = base_ctx(d, lang, True)
        ctx.update(
            _title=d['title'], _desc=d['desc'], _ogtitle=d['og.title'], _canon=SITE + HOME[lang],
            _robots='index,follow,max-image-preview:large', _alts=alternates(),
            _oglocale='\n'.join(['<meta property="og:locale" content="%s">' % OG_LOCALE[lang]] +
                                ['<meta property="og:locale:alternate" content="%s">' % OG_LOCALE[l] for l in LANGS if l != lang]),
            _ld=ld_json(d, lang), _extrahead=extra, _avg=a,
            _proof_b=d['proof.b'].replace('{avg}', a).replace('{n}', str(len(rv))),
            _rv_line=d['rv.line'].replace('{t}', '206').replace('{avg}', a).replace('{n}', str(len(rv))),
            _crit=''.join('<li>%s <b>%s</b></li>' % (html.escape(d[k]), num(v, lang)) for k, v in zip(ck, crit)),
            _reviews='\n'.join(review_card(o, d, lang) for o in rv[:REVIEWS_FIRST]),
            _rv_count=d['rv.count'].replace('{n}', str(min(REVIEWS_FIRST, len(rv)))).replace('{t}', str(len(rv))),
            _rv_total='%d %s.' % (len(rv), d['rv.k2b']),
        )
        out = re.sub(r'\s*<!---.*?--->', '', render(page_tpl, ctx), flags=re.S)
        rel = HOME[lang].strip('/') + '/index.html' if lang != 'uk' else 'index.html'
        write(rel, out)
        pages[lang] = out

    # 404: one page for every missing address (GitHub Pages serves it at any depth, so all paths are absolute)
    d = dicts['uk']
    ctx = base_ctx(d, 'uk', False)
    ctx.update(_title=d['e404.title'], _desc=d['desc'], _ogtitle=d['og.title'], _canon=SITE + '/',
               _robots='noindex', _alts='', _oglocale='<meta property="og:locale" content="uk_UA">', _ld='', _extrahead='')
    out = render(read(SRC, '404.html'), ctx)
    out = out.replace('<link rel="canonical" href="%s/">\n' % SITE, '')  # a 404 has no canonical
    write('404.html', out)

    # sitemap: lastmod moves only when a page's content changes (dates kept in _src/lastmod.json)
    lm_path = os.path.join(SRC, 'lastmod.json')
    lm = json.loads(read(lm_path)) if os.path.exists(lm_path) else {}
    today = date.today().isoformat()
    for lang, out in pages.items():
        h = hashlib.sha1(re.sub(r'\?v=\w+', '', out).encode()).hexdigest()
        if lm.get(lang, {}).get('hash') != h:
            lm[lang] = {'hash': h, 'date': today}
    with open(lm_path, 'w', encoding='utf-8') as f:
        json.dump(lm, f, indent=1, sort_keys=True)
    alts = ''.join('\n    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (l, SITE, HOME[l]) for l in LANGS)
    alts += '\n    <xhtml:link rel="alternate" hreflang="x-default" href="%s/"/>' % SITE
    urls = ''.join('\n  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>%s\n  </url>' % (SITE, HOME[l], lm[l]['date'], alts) for l in LANGS)
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
          '        xmlns:xhtml="http://www.w3.org/1999/xhtml">%s\n</urlset>\n' % urls)


if __name__ == '__main__':
    try:
        main()
    except KeyError as e:
        sys.exit('build failed: %s' % e)
