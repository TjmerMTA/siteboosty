/* SiteBoosty — shared page script (home in 3 languages, 404, blog). No dependencies.
   All page text is in the HTML. This file only adds behaviour; the strings it needs on the home
   pages come from window.L (written per language by _src/build.py). */
(function(){
  var L = window.L || {}, lang = document.documentElement.lang || 'uk';
  var $ = function(id){ return document.getElementById(id); };
  var params = new URLSearchParams(location.search);

  // Old /?lang=ru|en links are redirected by an inline script at the top of <head> on / (see _src/build.py).

  // Language links are plain links; an ad visitor keeps the ?g= variant when switching language.
  var g = params.get('g');
  if (g) document.querySelectorAll('#lang a').forEach(function(a){ a.href = a.getAttribute('href') + '?g=' + encodeURIComponent(g); });

  // Telegram and phone links are real in the markup; rebuild them from SB so the config stays the single source.
  function fmt(p){ var m = p.match(/^\+380(\d{2})(\d{3})(\d{2})(\d{2})$/); return m ? '+380 '+m[1]+' '+m[2]+' '+m[3]+' '+m[4] : p; }
  if (window.SB) {
    document.querySelectorAll('.js-tg').forEach(function(a){ a.href = 'https://t.me/' + SB.TG; });
    document.querySelectorAll('.js-phone').forEach(function(a){ a.href = 'tel:' + SB.PHONE; });
    document.querySelectorAll('.js-phone-num').forEach(function(a){ a.textContent = fmt(SB.PHONE); });
  }

  // Burger menu (phones and tablets).
  var hdr = $('hdr'), bg = $('burger');
  if (hdr && bg) {
    var menu = function(open){ hdr.classList.toggle('open', open); bg.setAttribute('aria-expanded', open); document.documentElement.style.overflow = open ? 'hidden' : ''; };
    bg.onclick = function(){ menu(!hdr.classList.contains('open')); };
    document.querySelectorAll('#mnav a').forEach(function(a){ a.addEventListener('click', function(e){
      var h = a.getAttribute('href'), t = h && h.charAt(0) === '#' && document.querySelector(h);
      menu(false);
      if (t) { e.preventDefault(); requestAnimationFrame(function(){ t.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth'}); history.replaceState(null, '', location.pathname + location.search + h); }); }
    }); });
    document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && hdr.classList.contains('open')) { menu(false); bg.focus(); } });
    matchMedia('(min-width:1021px)').addEventListener('change', function(e){ if (e.matches) menu(false); });
  }

  // The sticky mobile bar appears once the hero buttons are off screen (on pages without a hero: always).
  var st = $('sticky'), hc = $('hero-ctas');
  if (st) {
    if (hc && 'IntersectionObserver' in window) new IntersectionObserver(function(e){ st.classList.toggle('on', !e[0].isIntersecting); }).observe(hc);
    else st.classList.add('on');
  }

  // ---------- home page only below ----------
  var hero = $('hero');
  if (!hero) return;

  // ?g=repair|speed|crm|seo: the ad variant of the first screen.
  var G = L['g.' + g];
  $('pline').textContent = L['pl.' + (G && g !== 'repair' ? g : 'direct')];
  document.querySelectorAll('.ticket .row[data-g]').forEach(function(r){ r.classList.toggle('hit', r.dataset.g === (G ? g : 'direct')); });
  if (G) {
    $('h-main').textContent = G[0]; $('h-tail').textContent = G[1]; $('g-sub').textContent = G[2];
    hero.classList.add('is-g');
  }

  // Scale the fixed-size glass composition to its box.
  var stg = $('stage'), comp = $('comp');
  if (stg && comp) {
    var fit = function(){ comp.style.setProperty('--s', stg.clientWidth / comp.offsetWidth); };
    fit();
    if (window.ResizeObserver) new ResizeObserver(fit).observe(stg); else addEventListener('resize', fit);
  }

  // Photo slot: if #me ever becomes an <img>, every initials square (.me-mini) shows the same photo.
  var me = $('me');
  if (me && me.tagName === 'IMG') document.querySelectorAll('.me-mini').forEach(function(m){ var i = document.createElement('img'); i.src = me.getAttribute('src'); i.alt = ''; i.className = 'me-mini'; i.width = 40; i.height = 40; m.replaceWith(i); });

  // Case dialog.
  var PROJ = {
    shifton: {name: 'Shifton', url: 'https://shifton.com', stack: ['Cloudflare Workers', 'D1', 'Queues', 'Bitrix24 REST', 'Webhooks', 'TypeScript']},
    odin: {name: 'Odin Originals', url: 'https://www.odin-originals.com.ua', stack: ['WordPress', 'WooCommerce', 'SEO', 'Google Search Console', 'PageSpeed']},
    janafit: {name: 'JanaFit', stack: ['Telegram Bot API', 'Python', 'Cron', 'Google Sheets']},
    freelancehunt: {name: 'Freelancehunt', stack: ['Telegram Bot API', 'Freelancehunt API v2', 'Python']},
    appsscript: {name: 'Apps Script', stack: ['Google Apps Script', 'Google Forms', 'Google Docs', 'Drive']},
    // 2026 cases: name comes from L['p.<key>.name'], stack chips from the card itself.
    wc: {url: 'https://www.whitecorner.com.ua'},
    mebli: {},
    decor: {},
    ion: {url: 'https://energosberezhenie.com'},
    mp: {url: 'https://mp-service.od.ua'},
    lands: {}
  };
  function esc(t){ return String(t).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  var pm = $('pm');
  function openProj(k){
    var P = PROJ[k]; if (!P || !pm.showModal) return;
    var card = document.querySelector('.work[data-proj="' + k + '"]'), src = card.querySelector('.shot img');
    $('pm-shot').innerHTML = src ? '<img src="' + esc(src.getAttribute('src')) + '" width="' + esc(src.getAttribute('width')) + '" height="' + esc(src.getAttribute('height')) + '" alt="' + esc(src.alt) + '">' : '';
    $('pm-tag').textContent = L['p.' + k + '.tag'] || '';
    $('pm-h').textContent = L['p.' + k + '.name'] || P.name;
    var res = L['p.' + k + '.res'] || '';
    $('pm-res').textContent = res;
    $('pm-prob-h').hidden = $('pm-res-h').hidden = $('pm-res').hidden = !res;
    $('pm-lead').textContent = L['p.' + k + '.lead'] || '';
    $('pm-list').innerHTML = (L['p.' + k + '.l'] || []).map(function(t){ return '<li>' + esc(t) + '</li>'; }).join('');
    $('pm-tags').innerHTML = P.stack ? P.stack.map(function(t){ return '<span>' + esc(t) + '</span>'; }).join('') : card.querySelector('.tags').innerHTML;
    var site = $('pm-site');
    if (P.url) { site.href = P.url; site.textContent = L['pm.visit']; site.style.display = ''; } else { site.removeAttribute('href'); site.style.display = 'none'; }
    pm.showModal();
    pm.scrollTop = 0;
  }
  if (pm) {
    document.querySelectorAll('.work[data-proj]').forEach(function(w){
      w.addEventListener('click', function(){ openProj(w.dataset.proj); });
      w.addEventListener('keydown', function(e){ if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openProj(w.dataset.proj); } });
    });
    $('pm-x').onclick = function(){ pm.close(); };
    pm.addEventListener('click', function(e){ if (e.target === pm) pm.close(); });
  }

  // Reviews: the first ones are already in the HTML; "show more" adds the next ones from /reviews.js.
  var list = $('rv-list'), more = $('rv-more'), cnt = $('rv-count');
  if (list && more) {
    var STEP = 10, shown = list.children.length, en = lang === 'en';
    var ini = function(nm){ return nm.split(/\s+/).slice(0, 2).map(function(w){ return w[0] || ''; }).join('').toUpperCase(); };
    // keep in step with text_lang()/review_card() in _src/build.py
    var tlang = function(t){ return /[іїєґІЇЄҐ]/.test(t) ? 'uk' : /[а-яА-ЯёЁ]/.test(t) ? 'ru' : ''; };
    var la = function(t){ var l = tlang(t); return l && l !== lang ? ' lang="' + l + '"' : ''; };
    var card = function(o){
      var s = 0; o.r.forEach(function(v){ s += v; }); s = (s / o.r.length / 2).toFixed(1);
      var av = o.av ? '<img class="av" src="/img/reviews/av/' + esc(o.av) + '.webp" alt="" loading="lazy" width="30" height="30">' : '<span class="av">' + esc(ini(o.nm)) + '</span>';
      return '<article class="rc' + (o.x.length > 150 ? ' big' : '') + '"><div class="rc-task"><span' + la(o.t) + '>' + esc(o.t) + '</span><b>' + o.a.toLocaleString(en ? 'en-US' : 'uk-UA') + ' ' + esc(L.cur) + '</b></div>' +
        '<blockquote' + la(o.x) + '>' + esc(o.x) + '</blockquote><div class="rc-by">' + av + '<b>' + esc(o.nm) + '</b><small>' + esc(o.s ? L['rv.safe'] : L['rv.pers']) + ' · ' + (en ? s : s.replace('.', ',')) + '/5</small></div></article>';
    };
    var sync = function(){
      var total = window.RV ? RV.length : shown;
      cnt.textContent = (L['rv.count'] || '').replace('{n}', shown).replace('{t}', total);
      more.style.display = shown >= total ? 'none' : '';
    };
    more.onclick = function(){
      if (!window.RV) return;
      var next = Math.min(shown + STEP, RV.length), h = '';
      for (var i = shown; i < next; i++) h += card(RV[i]);
      list.insertAdjacentHTML('beforeend', h); shown = next; sync();
    };
    if (window.RV) sync(); else addEventListener('load', sync);
  }
})();
