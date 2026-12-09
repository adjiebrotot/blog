# Adjie Brotot Blog

The bilingual (English / Bahasa Indonesia) blog at **https://blog.adjiebrotots.com**, built by
GitHub Pages' own Jekyll. There is no build step: add a Markdown file, push, and Pages
publishes it. The look comes from the design system of
[Adjie Brotools](https://tool.adjiebrotots.com/).

## Write a post

1. Put the file in the folder for its language, named `YYYY-MM-DD-slug.md`:
   - English: `en/_posts/2026-10-17-rent-vs-buy-calculator-explained.md` →
     `https://blog.adjiebrotots.com/en/rent-vs-buy-calculator-explained/`
   - Indonesian: `id/_posts/2026-10-17-sewa-atau-beli-rumah.md` →
     `https://blog.adjiebrotots.com/id/sewa-atau-beli-rumah/`

   The slug is the URL. Write it in the post's own language, short and with the words
   people search for. Leave the date out of it, because the URL never shows the date.
2. Start the file with front matter:

   ```yaml
   ---
   title: "Rent or buy a house? How to read the Rent vs Own calculator"
   description: "One or two plain sentences that set up the post's question and make the reader curious, without giving the answer away. Shown under the title, in search results and to AI answer engines."
   date: 2026-10-17 09:00:00 +0800
   tags: [finance]                 # finance | engineering | personal | politics | others (one or more)
   # Optional:
   last_modified_at: 2026-11-02    # shown as "Updated", tells search engines it changed
   og_hook: ["Rent or buy?", "Depends where."]  # 2 to 4 punchy words (+ a short second line) on the social card (the Instagram posters show the title)
   image: /assets/img/og/<slug>.jpg  # social preview card, drawn by `node _build/og.mjs`; else the blog card
   image_alt: "What the image shows"
   share_image: /assets/img/<file>.webp  # picture on the Instagram Story/Post poster; else the first *-ill-* illustration
   translation: rent-vs-buy        # only when the same topic exists in the other language
   keywords: [rent vs buy, KPR]    # extra keywords for structured data
   bmc_message: "Paid off the KPR? Toast it with a coffee for me!"  # the note beside the support button (Buy Me a Coffee, or Trakteer for a reader in Indonesia); else bmc_message in _data/i18n.yml
   ---
   ```

   Language, layout and URL come from the folder, so you never set them.
3. Write the body in Markdown (GitHub-flavoured). Raw HTML works anywhere.
4. Give it a social card and a Markdown copy: `node _build/og.mjs <slug>` draws
   `assets/img/og/<slug>.jpg` (set it as `image:`), and a stub in `md/` (copy one, see
   `md/README.txt`) publishes the post as Markdown at `<post URL>index.md` for AI readers.
   Every illustration needs a focus box in `_data/focus.yml` first, because the cards, the
   social card and the share poster crop it around that box (rule:
   `.claude/skills/editorial-illustration/references/focus-box.md`). `python3 _build/focus.py`
   must say OK.

   **The card is read at about 400 px wide** (a chat app's link preview), so it is made to be
   seen, not read: the picture fills the card's height on the side its focus box leans to and
   fades into the colour of its own edge (the blog's ink when that edge is a photo), and the
   other side carries the `og_hook` in big bold type. The hook is 2 to 4 punchy words plus a
   short second line that spark curiosity without giving the answer away ("Booming? / Check
   the data.", "Meroket? / Cek dulu datanya."); write it in the post's language, never as a
   translation of the other one. Without a hook the card falls back to the title in smaller
   type, so every post gets one. The Instagram Story and Post posters (blog.js) have the same
   look but carry the title word for word, because Instagram shows no link title under a
   picture; the Story keeps a wide blank middle for the reader's own words and the link
   sticker.
5. Check it for search and answer engines:
   `python3 .claude/skills/ai-assisted-blog-post/scripts/check-seo.py <post>.md` (title,
   description, slug, keywords, the In short block, headings, sources, links, images, the
   Markdown copy). Fix every ERROR, and every WARN you can.
6. After it is live, ask the search engines to crawl it now. Google: in
   [Search Console](https://search.google.com/search-console), URL Inspection → paste the
   post URL → **Request indexing** (Google does not take IndexNow). Bing and others:
   `node ../tool/_ref/indexnow.mjs <post URL>`.

A category with no posts in a language is marked `noindex` and left out of the sitemap and
of `hreflang` until its first post lands, so search engines never see an empty page.

### Categories

`tags:` takes the keys `finance`, `engineering`, `personal`, `politics` and `others`, and a post can
carry several: `tags: [finance, engineering]` shows both pills, lists the post on both category
pages, and the first one is the breadcrumb. A label works too, in either language and any case
(`Finance`, `Keuangan`). Each key shows as
Finance / Keuangan, Engineering / Teknik, Personal / Pribadi, Politics / Politik or Others / Lainnya, and has a
page per language (`/en/category/finance/`, `/id/kategori/keuangan/`). A misspelt or unknown
tag shows as Others, so it never breaks the site. Labels and descriptions live in
`_data/categories.yml`.

### Two languages

English and Indonesian posts are separate writing. They don't need matching slugs or
matching posts. Use `translation:` only when two posts really cover the same topic. Give
both the same value, and the site then:

- tells Google they are language versions of each other (`hreflang`), so each reader is shown
  the right one
- links each post to the other one ("Baca dalam Bahasa Indonesia →") and shows the EN/ID
  button in the top bar, pointing at it

Without `translation:`, the post has no EN/ID button, because there is nothing to switch to.

### Embedding a tool

**One chart:** on any chart in Adjie Brotools, open **Share → Embed as HTML**, copy the code
(an `<iframe>`, a credit line and a short `<script>`), and paste all of it into the post on its
own lines, with a blank line before and after. The chart stays interactive, sizes itself and
follows the blog's light or dark theme.

An agent makes the same code without the tool repo with the `brotools-embed` skill
(`.claude/skills/brotools-embed/`): it opens the tool on the live site on the post's
scenario, writes the embed code, the figures the chart draws and screenshots of it, into
`_build/brotools/` (not committed).

**A whole tool page:**

```liquid
{% include tool-embed.html src="https://tool.adjiebrotots.com/rentvsownhouse/" title="Rent vs Own calculator" height="760" caption="Try your own numbers." %}
```

If pasted code ever contains `{{` or `{%`, wrap it in `{% raw %}` … `{% endraw %}`.

### Code, maths, diagrams and charts

The same Markdown the tool's [Markdown Reader](https://tool.adjiebrotots.com/mdtopdf/) reads.
KaTeX and Mermaid load only on a post that uses them.

- **Code:** a fenced block with its language (` ```python `, ` ```js `, ` ```yaml `…) is
  highlighted when the site builds, in both themes, with a Copy button.
- **Maths (LaTeX):** `$$E = mc^2$$` inside a sentence is inline. A `$$` block on its own lines
  is a centred equation:

  ```
  $$
  \int_0^\infty e^{-x^2}\,dx = \frac{\sqrt{\pi}}{2}
  $$
  ```

  A single `$` stays a dollar sign, so prices like $500 are safe.
- **Charts, maps, flowcharts and infographics:** drawn in code by the
  `procedural-illustration` skill (`.claude/skills/procedural-illustration/`), in the blog's
  design system: one spec in `_illustrations/<prefix>-pi-<subject>.py` makes the figure in both
  languages, for desktop and phone, in both themes, with flags, a source line and a data table.
  Publish it with `render.py --publish` and include it on its own line:

  ```liquid
  {% include pi/gsl-pi-real-wages-en.html %}
  ```

  A long ranking of countries uses the HTML bar chart, with flags:
  `{% include hbar.html id="gsl-unemployment" %}` (data in `_data/charts.json`).
- **Other diagrams:** a ` ```mermaid ` block still draws a sequence diagram or a Gantt chart
  ([Mermaid](https://mermaid.js.org/intro/)), in the blog's colours. Charts and flowcharts use
  the procedural figures above.
- **Footnotes:** `text[^1]`, then `[^1]: The note.` anywhere below.
- **Task lists:** `- [ ] to do` and `- [x] done`.
- **Alerts:** GitHub's `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]` and
  `> [!CAUTION]` on the first line of a quote.

### Handy extras

- **Table of contents:** put `* TOC` on one line and `{:toc}` on the next.
- **Order of a post:** front matter, then the **In short** box (`{: .tldr}`), then
  `* TOC` / `{:toc}`, then the first `##` section. The introduction (the hook, the opening
  numbers) and the cover image live inside that first section, never above the In short
  box. `check-seo.py` reports an ERROR otherwise.
- **Summary box:** add `{: .tldr}` on the line after a paragraph. `{: .note}` and
  `{: .warning}` work the same way.
- **Abbreviations (required):** every abbreviation, acronym, code or short form in a post
  (PTKP, LGFV, OECD, TK/0, Q2...) gets a definition line, anywhere in the post, as
  `*[PTKP]: Penghasilan Tidak Kena Pajak`. Every PTKP in the post then shows its meaning on
  hover, focus, click or tap. Kramdown matches the exact term as a whole word, so `SOEs`
  needs its own line next to `SOE`. Skip the very obvious (vs, US, TV, PDF), physical and
  currency units (km, MW, RMB, NOK), everyday terms the readers already know (HP, UU, PNS,
  DPR, S2 in Indonesian; PM, GDP, EU in English), codes that abbreviate nothing (golongan
  IV/e), currency symbols, number suffixes and brand names (`CLAUDE.md`, "Abbreviations"). Where the text already spells the term out next to it
  ("Produk domestik bruto (PDB)"), write the abbreviation as
  `<span markdown="0">PDB</span>` so that one occurrence gets no tooltip. Check with
  `python3 .claude/skills/adjie-writing-style/scripts/check-abbr.py <post>.md` (no ERROR).
- **Images:** keep them in `assets/img/`, and always write alt text:
  `![Net equity chart](/assets/img/net-equity.png)`.

### Writing for search and AI answers

- Make the `description` a hook: state the question or the surprise and leave the answer for
  the post ("..., bahkan bisa lebih banyak. Gimana hitungannya?"). Use the **In short** box for an accurate summary of the approved primary intention,
  targeting 40 to 90 words while preserving material conditions. Metadata targets never
  justify a misleading summary; narrow the claim or document a justified exception.
- Use clear `##` headings: questions, statements and short labels are all acceptable.
  Keep paragraphs readable; no question-heading or answer-first quota.
- Make every section stand on its own, because search snippets and AI answers quote one
  section at a time. Point only at a figure, table or chart in the same section ("the
  table below" when the table is right there); never "see the screenshot below" for one
  three sections down, or "as I showed" for something in another section. State the fact
  instead. `.claude/skills/adjie-writing-style/scripts/check-references.py <file>` checks it.
- Give evidence and provenance, distinguishing sourced facts, model outputs, assumptions,
  personal observations and interpretations. Preserve decision-changing conditions.
  Personal claims must be supplied or confirmed by Adjie. Set `last_modified_at` when you update a post.
- Link to the relevant tool. Link another post only where the story needs it at that point, never because the topic is similar.

## What the site gives every page

- canonical URL, `hreflang` (en / id / x-default), Open Graph and Twitter cards
- JSON-LD: `BlogPosting`, `BreadcrumbList`, `Blog`, `CollectionPage`, `WebSite`, and one
  `Person` (`https://www.adjiebrotots.com/#person`) shared with the main site and the tools
- `sitemap.xml` with language alternates, Atom feeds at `/en/feed.xml` and `/id/feed.xml`,
  `llms.txt` (index for AI crawlers), `llms-full.txt` (every post as plain text) and a
  `robots.txt` that admits search and AI crawlers
- light and dark themes (follows the reader's system until they pick one), no framework,
  one CSS file and one small script

## Preview locally

```sh
bundle install
bundle exec jekyll serve      # http://localhost:4000/en/
```

`Gemfile` pins the `github-pages` gem, so the preview matches what GitHub builds. If Sass
complains about US-ASCII, run with `LANG=C.UTF-8`.

## Publish (one-time setup)

1. Merge into `main`.
2. In GitHub, go to **Settings → Pages**. Set Source to **Deploy from a branch**, with branch
   `main` and folder `/ (root)`.
3. Set Custom domain to `blog.adjiebrotots.com` (the `CNAME` file already says so), then turn
   on **Enforce HTTPS** once the certificate is issued.
4. At your DNS provider, add `CNAME  blog  →  adjiebrotot.github.io`.
5. In Google Search Console (a Domain property for `adjiebrotots.com` covers www, tool and
   blog) and Bing Webmaster Tools, submit `https://blog.adjiebrotots.com/sitemap.xml`.

## Comments (one-time setup, then moderation)

Comments run on [giscus](https://giscus.app): each post's thread is a GitHub Discussion.
They stay off until `comments:` in `_config.yml` is filled in.

1. Create a **public** repo for them, e.g. `adjiebrotot/blog-comments`, and turn on
   **Settings → Features → Discussions**.
2. Install the [giscus app](https://github.com/apps/giscus) on that repo only.
3. On [giscus.app](https://giscus.app), enter the repo and pick the **Announcements**
   category (only you and giscus can open threads there). Copy `data-repo-id` and
   `data-category-id` into `comments:` in `_config.yml`.
4. Watch the repo with **Watch → Custom → Discussions** to get an email for every comment.

Moderating, all on GitHub:

- **Remove a comment:** its `…` menu → **Delete**, or **Hide** with a reason (spam, abuse,
  off-topic) to collapse it.
- **Stop a person:** **Settings → Blocked users** on your account. They can no longer
  comment on any of your repos.
- **Close one thread:** **Lock conversation** on that Discussion.
- **A spam wave:** the repo's **Settings → Moderation options → Interaction limits** pauses
  comments from new accounts for 24 hours up to 6 months.

Comments go live as they are written; you remove bad ones afterwards. Commenters need a
GitHub account. A thread belongs to a language and the post's `translation:` key (or its
slug when it has none), so English and Indonesian comments stay apart. Set
`comments: false` in a post's front matter to leave the section off that post. The page
doesn't contact giscus.app until the reader scrolls near the comments, so a post loads as
fast as without them.

## Files

| Path | What it is |
| --- | --- |
| `en/_posts/`, `id/_posts/` | The posts |
| `_data/categories.yml` | Category keys, labels, descriptions and URLs |
| `_data/i18n.yml` | Every word the layout shows, per language |
| `_config.yml` | Site name, author, links, URL rules |
| `_layouts/`, `_includes/` | Page templates, SEO and structured data |
| `assets/css/blog.css` | Design tokens (copied from the tool's `dark.css` / `light.css`) and styles |
| `assets/js/blog.js` | Theme button, embed theme sync, maths, diagrams, code copy, alerts, comments |
| `en/category/`, `id/kategori/` | One small file per category page |

## Editorial workflow authority

For a new post, use `ai-assisted-blog-post/SKILL.md`: ask the primary reader intention and
scope during planning; offer targeted doubtful tone/word choices; save explicit selections.
The shared editorial safeguards and approved-voice protocol live in
`.claude/skills/adjie-writing-style/references/`. Indonesian contextual word choices live in
`.claude/skills/bahasa-indonesia/references/word-preferences.md` alongside the corrections.
Use rhetorical devices selectively, not as mandatory features. Every new post or rewrite
gets a fresh substantive-editor review of the full argument and evidence ledger. Mechanical
passes alone do not establish factual validity, authenticity or editorial quality.
