# Site sources

The home page exists in three languages, each at its own address with all of its text in the HTML:
`/` (UA), `/ru/`, `/en/`. They are **generated**: do not edit `index.html`, `ru/index.html`,
`en/index.html`, `404.html` or `sitemap.xml` by hand.

```
python3 _src/build.py
```

No dependencies. Commit the generated files together with the sources (GitHub Pages serves the repo as is).

| File | What it is |
|---|---|
| `page.html` | home page template (one for all languages) |
| `404.html` | 404 template (dark style, UA with RU/EN lines) |
| `parts/head.html` | `<head>`: title, description, canonical, hreflang, OG, JSON-LD, CSS/JS links, gtag + `lead()`, Clarity |
| `parts/header.html`, `parts/footer.html`, `parts/sticky.html`, `parts/sprite.html` | shared parts, also for blog pages |
| `i18n/uk.json`, `ru.json`, `en.json` | all page text per language |
| `lastmod.json` | sitemap dates; a page's date moves only when its content changes |
| `/assets/site.css`, `/assets/site.js` | shared CSS and JS, edited in place; the build adds `?v=<hash>` |
| `/reviews.js` | review data; the first 10 reviews are written into the HTML, the rest load with "show more" |

Template syntax: `{{key}}` text (escaped), `{{!key}}` raw HTML built by `build.py`, `{{> part}}` include,
`{{#key}}…{{/key}}` shown only if the value is set, `<!--- … --->` source-only comment. A missing key stops the build.

**Blog slot.** Header and footer show a "Блог" link to `/blog/` (UA) and `/ru/blog/` (RU) as soon as
`blog/index.html` / `ru/blog/index.html` exist in the repo; EN has no blog link. A blog page can use
the same parts: render it with `base_ctx(dict, lang, False)`, which makes the menu links point to `/#services` etc.

**`?g=repair|speed|crm|seo`** (ads) changes the first screen in `site.js` on every language page; the texts
are the `g.*` keys of the dictionaries. Canonical always points to the clean address.

Jekyll on GitHub Pages ignores folders that start with `_`, so `_src/` is never published.
