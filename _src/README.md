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
| `article.html`, `blog.html` | article / service page and blog index templates |
| `404.html` | 404 template (dark style, UA with RU/EN lines) |
| `parts/head.html` | `<head>`: title, description, canonical, hreflang, OG, JSON-LD, CSS/JS links, gtag + `lead()`, Clarity |
| `parts/header.html`, `parts/footer.html`, `parts/sticky.html`, `parts/sprite.html` | shared parts, also for blog pages |
| `i18n/uk.json`, `ru.json`, `en.json` | all page text per language |
| `lastmod.json` | sitemap dates; a page's date moves only when its content changes |
| `/assets/site.css`, `/assets/site.js` | shared CSS and JS, edited in place; the build adds `?v=<hash>` |
| `reviews-fresh.json` | reviews of the current Freelancehunt profile, verbatim; totals on the page are counted from it |
| `/img/cases/` | case screenshots (WebP, 150 KB at most) |
| `/reviews.js` | review data of the previous account; the first 10 reviews are written into the HTML, the rest load with "show more" |

Template syntax: `{{key}}` text (escaped), `{{!key}}` raw HTML built by `build.py`, `{{> part}}` include,
`{{#key}}…{{/key}}` shown only if the value is set, `<!--- … --->` source-only comment. A missing key stops the build.

**Blog and service pages** come from Markdown in `content/<slug>.<uk|ru>.md` (front block: title, description,
slug, h1, lang, date, telegram). Articles go to `/blog/<slug>/` and `/ru/blog/<slug>/`; slugs in `SERVICE_SLUGS`
(`remont-saytu`, `remont-sayta`) go to `/<slug>/` and `/ru/<slug>/`. UA↔RU pairs for hreflang are listed in
`PAIRS` in `build.py`; a text without a pair gets its own language + x-default. `content/blog-index.md` holds the
intros of `/blog/` and `/ru/blog/`. Templates: `article.html`, `blog.html`. The Telegram/phone links on these
pages call `lead()` with the front block's `telegram` label (phone: `phone/<same suffix>`).
The Markdown converter in `build.py` handles headings, paragraphs, lists, bold/italic, links, inline code,
code blocks, and FAQ blocks (a line that is all `**bold**` followed by the answer). Add a new text = add a file and rebuild.
Note: the copies in `content/` say «зазвичай/обычно за 30 хвилин/минут» (owner, 2026-12-03); the originals in the job folder do not.

**`?g=repair|speed|crm|seo`** (ads) changes the first screen in `site.js` on every language page; the texts
are the `g.*` keys of the dictionaries. Canonical always points to the clean address.

Jekyll on GitHub Pages ignores folders that start with `_`, so `_src/` is never published.
