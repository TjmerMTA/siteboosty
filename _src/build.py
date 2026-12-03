#!/usr/bin/env python3
"""Build the static pages of siteboosty.com from templates, i18n dictionaries and Markdown texts.

    python3 _src/build.py

Writes: index.html, ru/index.html, en/index.html (home), blog/ and ru/blog/ (index + articles),
remont-saytu/ and ru/remont-sayta/ (service pages), 404.html, sitemap.xml.
No dependencies. Sources live in _src/ (Jekyll on GitHub Pages ignores folders that start with "_").
Shared CSS/JS are edited directly in /assets/ and get a ?v=<hash> on every build.

Template syntax (kept tiny on purpose):
  {{key}}             dictionary or page value, HTML-escaped
  {{!key}}            page value inserted as raw HTML (only values built here)
  {{> name}}          include _src/parts/name.html
  {{#key}}...{{/key}} block shown only when the value is truthy
  <!--- ... --->      source-only comment, dropped from the output
A missing key stops the build, so a typo never reaches the live site.
"""
import hashlib, html, json, math, os, re, sys
from datetime import date

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
SITE = 'https://siteboosty.com'
LANGS = ['uk', 'ru', 'en']
HOME = {'uk': '/', 'ru': '/ru/', 'en': '/en/'}
LABEL = {'uk': ('UA', 'Українська'), 'ru': ('RU', 'Русский'), 'en': ('EN', 'English')}
OG_LOCALE = {'uk': 'uk_UA', 'ru': 'ru_RU', 'en': 'en_US'}
FH_PROFILE = 'https://freelancehunt.com/freelancer/nazarii323.html'  # current Freelancehunt profile
# Blog link slot: shown in header and footer as soon as the blog index exists in the repo (it is built below).
BLOG = {'uk': '/blog/', 'ru': '/ru/blog/', 'en': None}
BLOG_LANGS = ['uk', 'ru']
# Markdown texts in _src/content/<slug>.<lang>.md. Service pages live outside /blog/.
SERVICE_SLUGS = {'remont-saytu', 'remont-sayta'}
# UA <-> RU versions of the same text (hreflang pairs). A text without a pair gets its own language + x-default.
PAIRS = [('remont-saytu', 'remont-sayta'), ('vpaly-pozytsii-pislia-redyzainu', 'upali-pozitsii-posle-redizayna')]
MONTHS = {'uk': 'січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня'.split(),
          'ru': 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()}
MONTHS_NOM = {'uk': 'січень лютий березень квітень травень червень липень серпень вересень жовтень листопад грудень'.split(),
              'ru': 'январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь'.split(),
              'en': 'January February March April May June July August September October November December'.split()}
REVIEWS_FIRST = 10  # reviews written into the HTML; the rest come with "show more"
JS_KEYS = re.compile(r'^(p\.|pm\.visit$|rv\.(safe|pers|count)$|cur$|pl\.|g\.)')
e = html.escape


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote', rel)


def rel_path(url):  # "/ru/blog/x/" -> "ru/blog/x/index.html"
    return url.strip('/') + '/index.html' if url != '/' else 'index.html'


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
    tpl = re.sub(r'\{\{([\w.-]+)\}\}', lambda m: e(str(need(m.group(1))), quote=True), tpl)
    return re.sub(r'\s*<!---.*?--->', '', tpl, flags=re.S) if depth == 0 else tpl


def ld_script(data):
    return '<script type="application/ld+json">\n%s\n</script>' % json.dumps(data, ensure_ascii=False, indent=1).replace('</', '<\\/')


# ---------- Markdown (the small subset the texts use) ----------
def md_inline(t, tg, ph):
    out = []
    for part in re.split(r'(`[^`]+`)', t):
        if part.startswith('`') and part.endswith('`') and len(part) > 1:
            out.append('<code>%s</code>' % e(part[1:-1], quote=False))
            continue
        s = e(part, quote=False)

        def link(m):
            text, url = m.group(1), m.group(2)
            attr = ''
            if url.startswith('https://t.me/'):
                attr = ' class="js-tg" target="_blank" rel="noopener" onclick="lead(\'%s\')"' % tg
            elif url.startswith('tel:'):
                attr = ' class="js-phone" onclick="lead(\'%s\')"' % ph
            elif re.match(r'https?://', url):
                attr = ' target="_blank" rel="noopener"'
            return '<a href="%s"%s>%s</a>' % (e(html.unescape(url), quote=True), attr, text)
        s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<![*\w])\*(?![\s*])(.+?)(?<![\s*])\*(?![*\w])', r'<em>\1</em>', s)
        out.append(s)
    return ''.join(out)


def slugify(t):
    t = re.sub(r'[^\w\s-]', '', t.lower()).strip()
    return re.sub(r'[\s_]+', '-', t)[:60].strip('-')


LIST_RE = re.compile(r'^\s*([-*]|\d+\.)\s+(.*)$')


def md_to_html(text, tg, ph):
    """Returns (html, h1). Blocks: #-headings, paragraphs, -/1. lists, ``` code, and FAQ paragraphs
    (a line that is all **bold** followed by the answer lines) which become an H3 + answer."""
    lines = text.split('\n')
    out, h1, i, ids = [], None, 0, set()

    def starts_block(l):
        return l.startswith('#') or l.startswith('```') or LIST_RE.match(l)
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1
            continue
        if l.startswith('```'):
            lang = l[3:].strip()
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            code = '\n'.join(lines[i + 1:j])
            out.append('<pre><code%s>%s</code></pre>' % (' class="language-%s"' % e(lang) if lang else '', e(code, quote=False)))
            i = j + 1
            continue
        m = re.match(r'^(#{1,6})\s+(.*)$', l)
        if m:
            level, title = len(m.group(1)), m.group(2).strip()
            if level == 1:
                h1 = title
            else:
                hid = slugify(title) or 's'
                while hid in ids:
                    hid += '-2'
                ids.add(hid)
                out.append('<h%d id="%s">%s</h%d>' % (level, hid, md_inline(title, tg, ph), level))
            i += 1
            continue
        if LIST_RE.match(l):
            ordered = LIST_RE.match(l).group(1)[0].isdigit()
            items = []
            while i < len(lines) and lines[i].strip():
                lm = LIST_RE.match(lines[i])
                if lm and lm.group(1)[0].isdigit() == ordered:
                    items.append(lm.group(2))
                elif lm or lines[i].startswith('#') or lines[i].startswith('```'):
                    break
                else:
                    items[-1] += ' ' + lines[i].strip()  # lazy continuation line
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append('<%s>\n%s\n</%s>' % (tag, '\n'.join('<li>%s</li>' % md_inline(t, tg, ph) for t in items), tag))
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not (para and starts_block(lines[i])):
            para.append(lines[i].strip())
            i += 1
        q = re.match(r'^\*\*(.+)\*\*$', para[0])
        if q and len(para) > 1 and '**' not in q.group(1):
            out.append('<div class="faq"><h3>%s</h3><p>%s</p></div>' % (md_inline(q.group(1), tg, ph), md_inline(' '.join(para[1:]), tg, ph)))
        else:
            out.append('<p>%s</p>' % md_inline(' '.join(para), tg, ph))
    return '\n'.join(out), h1


def front_matter(src):
    m = re.match(r'^---\n(.*?)\n---\n', src, re.S)
    meta = {}
    for line in m.group(1).split('\n'):
        k, v = line.split(':', 1)
        meta[k.strip()] = json.loads(v.strip()) if v.strip().startswith('"') else v.strip()
    return meta, src[m.end():]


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


def text_lang(t):  # keep in step with tlang() in assets/site.js
    return 'uk' if re.search(r"[іїєґІЇЄҐ]", t) else 'ru' if re.search(r'[а-яА-ЯёЁ]', t) else ''


def lang_attr(t, page_lang):
    tl = text_lang(t)
    return ' lang="%s"' % tl if tl and tl != page_lang else ''


def review_card(o, d, lang):  # keep in step with card() in assets/site.js
    sc = sum(o['r']) / len(o['r']) / 2
    if o['av']:
        av = '<img class="av" src="/img/reviews/av/%s.webp" alt="" loading="lazy" width="30" height="30">' % e(o['av'])
    else:
        av = '<span class="av">%s</span>' % e(initials(o['nm']))
    amount = '{:,}'.format(o['a']) if lang == 'en' else '{:,}'.format(o['a']).replace(',', '\u00a0')
    score = ('%.1f' % sc) if lang == 'en' else ('%.1f' % sc).replace('.', ',')
    kind = d['rv.safe'] if o['s'] else d['rv.pers']
    return ('<article class="rc%s"><div class="rc-task"><span%s>%s</span><b>%s %s</b></div><blockquote%s>%s</blockquote>'
            '<div class="rc-by">%s<b>%s</b><small>%s · %s/5</small></div></article>') % (
        ' big' if len(o['x']) > 150 else '', lang_attr(o['t'], lang), e(o['t']), amount, e(d['cur']),
        lang_attr(o['x'], lang), e(o['x']), av, e(o['nm']), e(kind), score)


# ---------- fresh reviews (current profile, _src/reviews-fresh.json) ----------
def fresh_card(o, d, lang):
    amount = '{:,}'.format(o['amount']) if lang == 'en' else '{:,}'.format(o['amount']).replace(',', '\u00a0')
    size = ' big' if len(o['text']) > 400 else ' mid' if len(o['text']) > 150 else ''
    la = ' lang="%s"' % o['lang'] if o['lang'] != lang else ''
    when = '~%s %s' % (MONTHS_NOM[lang][int(o['month'][5:]) - 1], o['month'][:4])
    if o.get('personal'):
        when = '%s · %s' % (d['rv.pers'], when)
    return ('<article class="rc%s"><div class="rc-task"><span%s>%s</span><b>%s %s</b></div><blockquote%s>%s</blockquote>'
            '<div class="rc-by"><span class="av" aria-hidden="true">%s</span><span class="rc-who"><b>%s</b><small>%s</small></span>'
            '<small>%s/5</small></div></article>') % (
        size, la, e(o['title']), amount, e(d['cur'] if o['cur'] == 'UAH' else o['cur']), la, e(o['text']),
        e(initials(o['name'])), e(o['name']), e(when), num(o['score'], lang))


def fresh_ctx(fresh, d, lang):
    items = fresh['reviews']
    score = sum(o['score'] for o in items) / len(items)
    avg = '%.1f' % score if lang == 'en' else ('%.1f' % score).replace('.', ',')
    fill = lambda t: t.replace('{n}', str(len(items))).replace('{avg}', avg).replace('{s}', str(fresh['success']))
    return {'_fr_tot': fill(d['fr.tot']), '_fr_hero': fill(d['fr.hero']),
            '_fr_reviews': '\n'.join(fresh_card(o, d, lang) for o in items)}


# ---------- head pieces ----------
def alternates(alts, xdefault):
    out = ['<link rel="alternate" hreflang="%s" href="%s%s">' % (l, SITE, u) for l, u in alts.items()]
    out.append('<link rel="alternate" hreflang="x-default" href="%s%s">' % (SITE, xdefault))
    return '\n'.join(out)


def lang_links(targets, cur):
    out = []
    for l in LANGS:
        short, full = LABEL[l]
        attr = ' aria-current="page"' if l == cur else ''
        out.append('<a href="%s" hreflang="%s" lang="%s" title="%s"%s>%s</a>' % (targets[l], l, l, full, attr, short))
    return ''.join(out)


def preload(lang):
    files = ['onest-latin.woff2'] if lang == 'en' else ['onest-cyrillic.woff2', 'onest-latin.woff2', 'plexmono-cyrillic.woff2']
    return '\n'.join('<link rel="preload" href="/fonts/%s" as="font" type="font/woff2" crossorigin>' % f for f in files)


def oglocale(lang, alts):
    return '\n'.join(['<meta property="og:locale" content="%s">' % OG_LOCALE[lang]] +
                     ['<meta property="og:locale:alternate" content="%s">' % OG_LOCALE[l] for l in alts if l != lang])


def business(d, lang):
    # No address and no rating on purpose: no public address; self-served review markup is not eligible.
    return {
        '@context': 'https://schema.org', '@type': 'ProfessionalService', '@id': SITE + '/#business',
        'name': 'SiteBoosty', 'url': SITE + HOME[lang], 'image': SITE + '/og.png', 'description': d['ld.desc'],
        'telephone': '+380686573262', 'areaServed': 'UA', 'priceRange': d['ld.price'],
        'sameAs': ['https://t.me/webdev342', FH_PROFILE],
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer support', 'telephone': '+380686573262',
                         'url': 'https://t.me/webdev342', 'areaServed': 'UA', 'availableLanguage': ['uk', 'ru', 'en']},
    }


def blog_url(lang):
    u = BLOG.get(lang)
    return u if u and (lang in BLOG_LANGS or os.path.exists(os.path.join(ROOT, rel_path(u)))) else ''


def base_ctx(d, lang, home_page, lang_targets=None, cur=None):
    return dict(d, _lang=lang, _logo='#top' if home_page else HOME[lang], _base='' if home_page else HOME[lang],
                _blog=blog_url(lang), _langs=lang_links(lang_targets or HOME, cur), _preload=preload(lang),
                _vcss=vhash('assets/site.css'), _vjs=vhash('assets/site.js'), _tg='telegram', _ph='phone',
                _ogtype='website', _extrahead='', _earlyhead='')


def crumbs(items):
    """items: [(name, url)]; the last one is the current page. Returns (visible html, BreadcrumbList)."""
    vis = []
    for n, (name, url) in enumerate(items):
        if n == len(items) - 1:
            vis.append('<li><span aria-current="page">%s</span></li>' % e(name))
        else:
            vis.append('<li><a href="%s">%s</a></li>' % (url, e(name)))
    ld = {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n + 1, 'name': name, 'item': SITE + url} for n, (name, url) in enumerate(items)]}
    return ''.join(vis), ld


def human_date(iso, lang):
    y, m, d = iso.split('-')
    return '%d %s %s' % (int(d), MONTHS[lang][int(m) - 1], y)


def post_card(t, d, tag='h2'):
    kind = d['svc.tag'] if t['service'] else d['art.tag']
    return ('<li><a class="post-card" href="%s"><span class="pc-tag">%s</span><%s>%s</%s><p>%s</p>'
            '<span class="pc-meta"><time datetime="%s">%s</time> · %d %s</span><span class="pc-go">%s</span></a></li>') % (
        t['url'], e(kind), tag, e(t['h1']), tag, e(t['description']), t['date'], human_date(t['date'], t['lang']),
        t['min'], e(d['art.min']), e(d['art.read']))


# ---------- pages ----------
def load_texts():
    texts = {}
    for fn in sorted(os.listdir(os.path.join(SRC, 'content'))):
        m = re.match(r'^(.+)\.(uk|ru)\.md$', fn)
        if not m:
            continue
        meta, body = front_matter(read(SRC, 'content', fn))
        assert meta['slug'] == m.group(1) and meta['lang'] == m.group(2), fn
        lang, slug = meta['lang'], meta['slug']
        service = slug in SERVICE_SLUGS
        url = ('/' if lang == 'uk' else '/ru/') + ('' if service else 'blog/') + slug + '/'
        words = len(re.findall(r'\w+', body))
        texts[slug] = dict(meta, body=body, service=service, url=url, min=max(1, math.ceil(words / 180)))
    for a, b in PAIRS:
        texts[a]['pair'], texts[b]['pair'] = b, a
    return texts


def build_home(dicts, pages):
    rv, avg, crit = load_reviews()
    page_tpl = read(SRC, 'page.html')
    fresh = json.loads(read(SRC, 'reviews-fresh.json'))
    for lang in LANGS:
        d = dicts[lang]
        a = num(avg, lang)
        js_dict = {k: v for k, v in d.items() if JS_KEYS.match(k)}
        js_dict['_lang'] = lang
        ck = ['rv.c1', 'rv.c2', 'rv.c3', 'rv.c4', 'rv.c5']
        alts = {l: HOME[l] for l in LANGS}
        ctx = base_ctx(d, lang, True, cur=lang)
        if lang == 'uk':  # old one-address links like /?lang=ru: go to the language's own address before anything paints
            ctx['_earlyhead'] = ('<script>(function(){var p=new URLSearchParams(location.search),l=p.get("lang");'
                                 'if(l==="ru"||l==="en"){p.delete("lang");var q=p.toString();'
                                 'location.replace("/"+l+"/"+(q?"?"+q:"")+location.hash);}})();</script>\n')
        ctx.update(
            _title=d['title'], _desc=d['desc'], _ogtitle=d['og.title'], _canon=SITE + HOME[lang],
            _robots='index,follow,max-image-preview:large', _alts=alternates(alts, '/'),
            _oglocale=oglocale(lang, LANGS), _ld=ld_script(business(d, lang)), _avg=a,
            _extrahead='<script>window.L=%s;</script>\n<script src="/reviews.js?v=%s" defer></script>' % (
                json.dumps(js_dict, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'), vhash('reviews.js')),
            _proof_b=d['proof.b'].replace('{avg}', a).replace('{n}', str(len(rv))),
            _rv_line=d['rv.line'].replace('{t}', '206').replace('{avg}', a).replace('{n}', str(len(rv))),
            _crit=''.join('<li>%s <b>%s</b></li>' % (e(d[k]), num(v, lang)) for k, v in zip(ck, crit)),
            _reviews='\n'.join(review_card(o, d, lang) for o in rv[:REVIEWS_FIRST]),
            _rv_count=d['rv.count'].replace('{n}', str(min(REVIEWS_FIRST, len(rv)))).replace('{t}', str(len(rv))),
            _rv_total='%d %s.' % (len(rv), d['rv.k2b']),
        )
        ctx.update(fresh_ctx(fresh, d, lang))
        out = render(page_tpl, ctx)
        write(rel_path(HOME[lang]), out)
        pages.append(dict(url=HOME[lang], alts=alts, xdefault='/', html=out))


def text_alts(t, texts):
    alts = {t['lang']: t['url']}
    if t.get('pair'):
        p = texts[t['pair']]
        alts[p['lang']] = p['url']
    alts = {l: alts[l] for l in LANGS if l in alts}
    return alts, alts.get('uk', t['url'])


def build_texts(dicts, texts, pages):
    tpl = read(SRC, 'article.html')
    for slug, t in texts.items():
        lang, d = t['lang'], dicts[t['lang']]
        label = t['telegram']
        ph = 'phone/' + label.split('/', 1)[-1]
        body, h1 = md_to_html(t['body'], label, ph)
        assert h1 == t['h1'], (slug, h1)
        alts, xdef = text_alts(t, texts)
        # language switch: same text in the other language if it exists, else that language's blog or home
        targets = {l: alts.get(l) or BLOG.get(l) or HOME[l] for l in LANGS}
        if t['service']:
            trail = [(d['crumb.home'], HOME[lang]), (t['h1'], t['url'])]
        else:
            trail = [(d['crumb.home'], HOME[lang]), (d['nav.blog'], BLOG[lang]), (t['h1'], t['url'])]
        vis, bc = crumbs(trail)
        author = {'@type': 'Person', 'name': d['me.name'], 'url': SITE + HOME[lang]}
        if t['service']:
            main = {'@type': 'Service', '@id': SITE + t['url'] + '#service', 'name': t['h1'], 'serviceType': t['h1'],
                    'description': t['description'], 'url': SITE + t['url'], 'inLanguage': lang, 'areaServed': 'UA',
                    'provider': {'@type': 'ProfessionalService', '@id': SITE + '/#business', 'name': 'SiteBoosty',
                                 'url': SITE + '/', 'telephone': '+380686573262', 'sameAs': ['https://t.me/webdev342', FH_PROFILE]},
                    'offers': {'@type': 'Offer', 'priceCurrency': 'UAH', 'url': SITE + t['url'],
                               'priceSpecification': {'@type': 'PriceSpecification', 'minPrice': 1500, 'priceCurrency': 'UAH'}}}
        else:
            main = {'@type': 'Article', '@id': SITE + t['url'] + '#article', 'headline': t['h1'][:110],
                    'description': t['description'], 'inLanguage': lang, 'datePublished': t['date'], 'dateModified': t['date'],
                    'author': author, 'image': SITE + '/og.png', 'mainEntityOfPage': SITE + t['url'],
                    'publisher': {'@type': 'Organization', 'name': 'SiteBoosty', 'url': SITE + '/',
                                  'logo': {'@type': 'ImageObject', 'url': SITE + '/apple-touch-icon.png'}}}
        related = [o for o in texts.values() if o['lang'] == lang and o is not t]
        ctx = base_ctx(d, lang, False, targets, lang)
        ctx.update(
            _title=t['title'], _desc=t['description'], _ogtitle=t['h1'], _canon=SITE + t['url'],
            _robots='index,follow,max-image-preview:large', _alts=alternates(alts, xdef), _oglocale=oglocale(lang, alts),
            _ogtype='website' if t['service'] else 'article',
            _ld=ld_script({'@context': 'https://schema.org', '@graph': [main, bc]}),
            _tg=label, _ph=ph, _crumbs=vis, _kind=d['svc.tag'] if t['service'] else d['art.tag'], _h1=t['h1'],
            _date=t['date'], _date_h=human_date(t['date'], lang), _min=t['min'], _body=body,
            _related=''.join(post_card(o, d, 'h3') for o in related),
        )
        out = render(tpl, ctx)
        write(rel_path(t['url']), out)
        pages.append(dict(url=t['url'], alts=alts, xdefault=xdef, html=out))


def build_blog_index(dicts, texts, pages):
    tpl = read(SRC, 'blog.html')
    intro_src = read(SRC, 'content', 'blog-index.md')
    intro = {k.lower(): v.strip() for k, v in re.findall(r'^## (UA|RU)\n(.*?)(?=^## |\Z)', intro_src, re.S | re.M)}
    alts = {l: BLOG[l] for l in BLOG_LANGS}
    for lang in BLOG_LANGS:
        d = dicts[lang]
        key = 'ua' if lang == 'uk' else lang
        mine = [t for t in texts.values() if t['lang'] == lang]
        mine.sort(key=lambda t: (t['service'], t['date']))  # articles first, then service pages
        vis, bc = crumbs([(d['crumb.home'], HOME[lang]), (d['nav.blog'], BLOG[lang])])
        blog_ld = {'@type': 'Blog', '@id': SITE + BLOG[lang] + '#blog', 'name': d['blog.h1'], 'url': SITE + BLOG[lang],
                   'inLanguage': lang, 'description': d['blog.desc'],
                   'blogPost': [{'@type': 'BlogPosting', 'headline': t['h1'], 'url': SITE + t['url'], 'datePublished': t['date']}
                                for t in mine if not t['service']]}
        targets = dict(HOME, **alts)
        ctx = base_ctx(d, lang, False, targets, lang)
        ctx.update(
            _title=d['blog.title'], _desc=d['blog.desc'], _ogtitle=d['blog.h1'], _canon=SITE + BLOG[lang],
            _robots='index,follow,max-image-preview:large', _alts=alternates(alts, BLOG['uk']), _oglocale=oglocale(lang, alts),
            _ld=ld_script({'@context': 'https://schema.org', '@graph': [blog_ld, bc]}),
            _tg='telegram/blog', _ph='phone/blog', _crumbs=vis,
            _intro='<p class="lead">%s</p>' % md_inline(' '.join(intro[key].split()), 'telegram/blog', 'phone/blog'),
            _cards=''.join(post_card(t, d) for t in mine),
        )
        out = render(tpl, ctx)
        write(rel_path(BLOG[lang]), out)
        pages.append(dict(url=BLOG[lang], alts=alts, xdefault=BLOG['uk'], html=out))


def build_404(dicts):
    # one page for every missing address (GitHub Pages serves it at any depth, so all paths are absolute)
    d = dicts['uk']
    ctx = base_ctx(d, 'uk', False)
    ctx.update(_title=d['e404.title'], _desc=d['desc'], _ogtitle=d['og.title'], _canon=SITE + '/',
               _robots='noindex', _alts='', _oglocale='<meta property="og:locale" content="uk_UA">', _ld='')
    out = render(read(SRC, '404.html'), ctx)
    write('404.html', out.replace('<link rel="canonical" href="%s/">\n' % SITE, ''))  # a 404 has no canonical


def build_sitemap(pages):
    # lastmod moves only when a page's content changes (dates kept in _src/lastmod.json, keyed by address)
    lm_path = os.path.join(SRC, 'lastmod.json')
    lm = json.loads(read(lm_path)) if os.path.exists(lm_path) else {}
    lm = {k: v for k, v in lm.items() if k.startswith('/')}
    today = date.today().isoformat()
    urls = ''
    for p in pages:
        h = hashlib.sha1(re.sub(r'\?v=\w+', '', p['html']).encode()).hexdigest()
        if lm.get(p['url'], {}).get('hash') != h:
            lm[p['url']] = {'hash': h, 'date': today}
        alts = ''.join('\n    <xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (l, SITE, u) for l, u in p['alts'].items())
        alts += '\n    <xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>' % (SITE, p['xdefault'])
        urls += '\n  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>%s\n  </url>' % (SITE, p['url'], lm[p['url']]['date'], alts)
    with open(lm_path, 'w', encoding='utf-8') as f:
        json.dump(lm, f, indent=1, sort_keys=True)
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
          '        xmlns:xhtml="http://www.w3.org/1999/xhtml">%s\n</urlset>\n' % urls)


def check_css():
    """The site header is styled as .site-header. A rule on the bare <header> element would also hit the
    page-title <header> of articles and blog pages (it once made them sticky over the text), so stop the build."""
    css = re.sub(r'/\*.*?\*/', '', read(ROOT, 'assets', 'site.css'), flags=re.S)
    for sel in re.findall(r'([^{}]+)\{', css):
        for part in sel.split(','):
            if re.search(r'(?<![\w.#-])header(?![\w-])', part):
                raise SystemExit('build failed: assets/site.css styles the bare <header> element (%r); use .site-header' % part.strip())


def main():
    check_css()
    dicts = {l: json.loads(read(SRC, 'i18n', l + '.json')) for l in LANGS}
    texts = load_texts()
    pages = []
    build_home(dicts, pages)
    build_blog_index(dicts, texts, pages)
    build_texts(dicts, texts, pages)
    build_404(dicts)
    build_sitemap(pages)


if __name__ == '__main__':
    try:
        main()
    except KeyError as err:
        sys.exit('build failed: %s' % err)
