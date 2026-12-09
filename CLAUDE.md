# Adjie Brotot Blog

Bilingual Jekyll blog at blog.adjiebrotots.com, built by GitHub Pages itself ("Deploy from
branch", `github-pages` gem). Use only plugins that GitHub Pages whitelists, and don't add
GitHub Actions. How to write a post: `README.md`. How to write it in Adjie's voice: the
`adjie-writing-style` skill (`.claude/skills/adjie-writing-style/`). To turn a concept or rough points into a
post, plan first and write after approval: the `ai-assisted-blog-post` skill
(`.claude/skills/ai-assisted-blog-post/`). For an illustration made with an image model, in
one of five styles (a wikiHow step picture of a person doing the step, a *Tempo*-cover
painting, a summer-novel flat cover, a Renaissance collage of modern things, or a live-action
hybrid of a photo with hand-drawn people; politics posts use Tempo, finance posts the hybrid): the
`editorial-illustration` skill (`.claude/skills/editorial-illustration/`), Nano Banana on the
Gemini API or OpenRouter, prompts kept in `_illustrations/`. For an isometric
scene (a place or system with several people, buildings or machines, drawn in code as a dark
and a light SVG): the `isometric-illustration` skill (`.claude/skills/isometric-illustration/`),
scene files kept in `_illustrations/` too. For a chart, graph, map, flowchart, infographic,
3D graph or engineering diagram of data (not a tool embed): the `procedural-illustration` skill
(`.claude/skills/procedural-illustration/`, a router to six subskills), drawn in code as inline
SVG in the blog's tokens for both themes and both phone and desktop, with flags, a source line
and a 21-point presentation checklist; specs in `_illustrations/<prefix>-pi-<subject>.py`,
output in `_includes/pi/`. Mermaid is no longer used for charts or flowcharts. For a chart or tool from
Adjie Brotools in a post, with its figures and a preview before writing: the `brotools-embed`
skill (`.claude/skills/brotools-embed/`), which works from the live tool site. The design tokens come from
`../tool/dark.css` and `light.css` (tool repo, `_ref/design-reference.md`).

## Published URLs are permanent

Search engines, feeds, other sites and AI answers keep the old address, so a change must
never break a URL that is already live.

- **A post's slug never changes** once it is published. Fix a title in `title:`, not in the
  filename. If a slug has to change, add a `redirect_from:` list (the `jekyll-redirect-from`
  plugin, which GitHub Pages ships) with the old path.
- **Category keys** (`finance`, `engineering`, `personal`, `others`) and the category page
  URLs in `_data/categories.yml` are frozen. Reword labels and descriptions freely. A new
  category is a new key, plus one page per language.
- **Language folders** `/en/` and `/id/` are fixed. A third language gets its own folder, a
  block in `_data/i18n.yml`, a `defaults` entry in `_config.yml` and an entry in `languages`.
- **The `translation:` key** pairs posts across languages. Change it on both posts at once,
  or not at all.
- **`site.author.id`** (`https://www.adjiebrotots.com/#person`) is the entity id shared with
  www and tool. Keep it.

## Checks before pushing

```sh
LANG=C.UTF-8 bundle exec jekyll build
```

Every post you touched, in any language, passes
`python3 .claude/skills/adjie-writing-style/scripts/check-abbr.py <file>` (no ERROR: every
abbreviation has its `*[TERM]: meaning` line, see "Abbreviations" below) and
`python3 .claude/skills/adjie-writing-style/scripts/check-references.py <file>` (no ERROR):
a sentence points only at a figure, table, chart or example in its own section, never at
one in another section ("the screenshot below" three sections up is wrong). A new or
rewritten post also passes the reference-checker agent (`.claude/agents/reference-checker.md`)
and `python3 .claude/skills/ai-assisted-blog-post/scripts/check-seo.py <file>` (no ERROR),
and has its `md/<lang>-<slug>.txt` stub. It also has a substantive-editor PASS under
`.claude/skills/adjie-writing-style/references/editorial-safeguards.md`, with evidence and
personal provenance settled. A clean checker run is not an editorial-quality verdict.

Every procedural figure the change touched renders with no ERROR:
`python3 .claude/skills/procedural-illustration/scripts/render.py _illustrations/<name>.py --out <scratchpad>`,
and its sheet was looked at. Never edit `_includes/pi/` by hand; publish from the spec.

Every post has an `og_hook:` (2 to 4 punchy words and a short second line, in its own language) and its
social card redrawn with `node _build/og.mjs <slug>` and looked at (`README.md`, step 4).

Every illustration (`*-ill-*.webp`) and every `thumbnail:` or `share_image:` picture has a
focus box in `_data/focus.yml`: `python3 _build/focus.py` says OK (no MISSING or ERROR, and
each REVIEW looked at). The box marks the subject every crop keeps whole; the rule is
`.claude/skills/editorial-illustration/references/focus-box.md`, and both illustration
skills mark it when they save a picture.

The illustration styles are walled off from each other ("The great wall" in
`editorial-illustration/SKILL.md`): each is its own unique theme, made from its own folder in
its own words, and nothing of one may leak into another. Every image-model picture is made
with its `generate.sh`, whose prompt check and style check both pass; after changing or
adding any style, `node .claude/skills/editorial-illustration/scripts/walls.mjs` ends with
"the great wall holds".

Then, in `_site/`: each page has exactly one `<h1>` and valid JSON-LD; `sitemap.xml` and
`*/feed.xml` parse as XML; paired posts list each other in `hreflang`; and at 390px no page
scrolls sideways.

## Writing in Indonesian

**Mandatory:** load the `bahasa-indonesia` skill (`.claude/skills/bahasa-indonesia/`) before
writing, translating or editing any Indonesian text (posts, front matter, captions, alt text,
`_data/` strings), even a one-word fix. One voice: written Jakarta Indonesian with the flow of
an opinion column, saya-kamu (never *Anda*), no regional languages, foreign terms in italics.
Write it natively from the case, never by translating the English post sentence by sentence.

- **Before pushing,** Indonesian passes `python3 .claude/skills/bahasa-indonesia/scripts/cek.py
  <file>` (no ERROR) and the evaluator in `references/evaluator.md`, run by an agent that has
  not read the English.
- **A post in both languages** is written by two writer agents from one shared skeleton of
  sections, IDs, numbers and sources, in parallel, never by one context writing both
  (`ai-assisted-blog-post`, Step 3). The Indonesian writer's brief and prompt are written in
  Indonesian, never translated from English notes, and `scripts/check-brief.py` checks that
  both briefs carry the same skeleton. The two may use different examples as long as the
  message and the verified numbers match.

## Abbreviations

**Every abbreviation in a post is wrapped in `<abbr>`.** Define each one once, anywhere in the
post (the end is tidy), as a kramdown line `*[TERM]: meaning`, and the site renders every
use as `<abbr title="meaning">` with a hover, focus and tap bubble. This covers acronyms and
initialisms (ATO, LGFV, PTKP, OECD), codes and labels (TK/0, Q2, YA2026), and short
forms (dkk, Kemenkeu), in prose, headings, tables, link text, captions and the
source list alike, even when the post already spells the term out once in the sentence.

- Kramdown matches the exact term, as a whole word, case-sensitive. `SOEs` needs its own line
  next to `SOE`, and `PTKP-nya` is covered by `PTKP`.
- The meaning is the full name plus, when a reader may not know it, a few words on what it is
  ("Badan Pusat Statistik, Statistics Indonesia"). In Indonesian, write it per the
  `bahasa-indonesia` skill.
- **No tooltip where the text already explains the term.** When the full name or a gloss sits
  right next to the abbreviation ("Produk domestik bruto (PDB)", "Employment Pass (EP)",
  "REIWA (Real Estate Institute of Western Australia, ...)", "**PH** (pisah harta)",
  "FIRE adalah singkatan dari *Financial Independence, Retire Early*"), the bubble repeats
  what the reader just read. Wrap that one occurrence in `<span markdown="0">PDB</span>` so
  kramdown leaves it alone. Every other use keeps its tooltip, and the definition line stays.
  A UI label that merely contains the abbreviation ("Nominal annual (APR)") is not an
  explanation, so it keeps the tooltip.
- **Only the abbreviations a reader needs.** A tooltip is for a technical or
  domain-specific term. Three kinds get no definition line, and the checker reports an
  ERROR if one has it:
  1. **Physical and currency units:** m, cm, km, kg, MW, kWh, GB, and currency codes or
     prefixes such as CNY, RMB, NOK, VND, CN (in CN¥).
  2. **Everyday terms** that have become ordinary words for the post's readers: in
     Indonesian HP, UU, PNS, DPR, S2, BUMN, KPR, BPS, PDB, BPJS, MRT, IKN; in English PM,
     MP, GDP, EU, UN, NGO; in both ASEAN, COVID, CNN, CNBC, FAQ, and the Fed in finance posts. The readers decide, so
     the same term can be everyday in one language and not in the other (DPR is everyday
     in an Indonesian post, foreign in an English one). The rule of thumb: (1) count how
     often the term appears in the post (the checker flags more than 3 as REVIEW);
     (2) if it is frequent, ask whether it is a generic term that even the least
     specialised reader of that language knows; (3) if it is, delete the definition
     instead of keeping the tooltip on every use. Add such a term to `EVERYDAY` in
     `check-abbr.py` so the next post doesn't define it.
  3. **Codes that abbreviate nothing:** a grade or level such as golongan IV/e or III/a.
     A code whose letters do stand for words (TK/0, Tidak Kawin) is an abbreviation and
     keeps its line.
- Not defined either: very obvious ones that every reader knows (vs, US, UK, TV, PDF,
  a.k.a, dll; the checker skips them), currency symbols and number suffixes (Rp, A$, 850k, 1.27bn),
  roman numerals, hashtags, and brand or site names that stand for nothing (LinkedIn,
  DDTCNews). A capitalised brand the checker flags goes in
  `<!-- abbr-ok: TERM -->`.
- Define a term in the post that uses it. Two posts never share definitions, and a pair in
  two languages each carries its own (the meaning in that language).

## Page text

No em-dashes in UI text (same rule as the tool site). Every UI string lives in
`_data/i18n.yml` in both languages, never hard-coded in a layout.

## Planning, approval and editorial authority

Use `ai-assisted-blog-post/SKILL.md` for the workflow. Primary intention requires an explicit
answer during planning, not a silent default. Offer short tone/word alternatives only for
genuinely doubtful passages. Save explicit selections and context in the shared voice and
Indonesian word preference references. Silence and evaluator rewrites are not author approval.
Native-language evaluation remains required; contextual author choices resolve style doubts.
Evidence classes, minimum sufficient proof, material qualifications and purposeful repetition
are authoritative in `adjie-writing-style/references/editorial-safeguards.md`. A preference
must not turn an assumption/model output into a fact or fabricate autobiographical material.
The flow of the story comes first: one topic per paragraph, cases told in prose rather than
tabulated, no caption under a self-explanatory picture, and a link to another post only where
the story needs it, never because the topic is similar (`adjie-writing-style`, "Rhythm").
Headings may be questions, statements or short labels. Do not impose rhetorical-device,
question-heading or section-count quotas; retain publication and same-section pointer checks.

## Model tiers

Sub-agents (writers, evaluators, checkers, substantive editor, research) run on the
mid-level model (Sonnet, or the equivalent at another provider). The top-level model only
orchestrates, talks to Adjie and makes final calls; it is escalated to for a sub-agent only
to settle a disputed substantive claim (`ai-assisted-blog-post`, "Mid-tier does the work").
