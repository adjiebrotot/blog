// Draws the social preview cards (1200x630 JPEG) in assets/img/og/: one per post, and blog.jpg, the card for the
// home and category pages (site.default_image).
//   node _build/og.mjs            # every card, from the repository root
//   node _build/og.mjs <slug>     # the cards whose slug starts with that
// Then point the post at its card in the front matter:
//   image: /assets/img/og/<slug>.jpg
//   image_alt: "..."
//
// A card is read at about 400 px wide in a chat app, so it follows the rules the three sites share:
// one subject, at most two or three elements, 2 to 4 bold words, strong contrast, the subject on a third and
// nothing that matters in the bottom-left corner (X lays the domain over it).
//   - The picture (share_image:, else the post's first *-ill-* illustration, else thumbnail:) fills the card's
//     full height on the side its focus box (_data/focus.yml) leans to, cropped to keep the box whole.
//   - The other side is the colour of the picture's edge there, which the picture fades into, so the card reads
//     as one picture. Light or dark text follows that colour.
//   - The words are the post's hook, `og_hook: ["Line one", "line two"]` in its front matter: 2 to 4 punchy
//     words that spark curiosity without giving the answer away (the first line in the accent colour). Without
//     one, the card falls back to the title in smaller type: every new post gets a hook.
//   - og_position: "<x> <y>" (CSS object-position) still forces the crop.
// blog.js draws the Instagram Story and Post posters from the same hook (data-hook in _includes/share.html).
// This folder starts with _, so Jekyll does not publish it.
import { createRequire } from 'module';
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = createRequire('/opt/node22/lib/node_modules/')('playwright'); }

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'assets/img/og');
const url = f => pathToFileURL(path.join(ROOT, f)).href;

// The focus boxes, one line per picture: `<file>: { box: [x0, y0, x1, y1], size: [w, h] }`.
const focus = {};
for (const m of fs.readFileSync(path.join(ROOT, '_data/focus.yml'), 'utf8').matchAll(/^([\w.-]+):\s*\{\s*box:\s*\[([^\]]+)\],\s*size:\s*\[([^\]]+)\]/gm)) {
  focus[m[1]] = { box: m[2].split(',').map(Number), size: m[3].split(',').map(Number) };
}

// a hyphenated word (pas-pasan) never breaks at its hyphen
const esc = s => String(s).replace(/-/g, '\u2011').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const unq = s => s.trim().replace(/^"(.*)"$/, '$1').replace(/^'(.*)'$/, '$1').replace(/\\"/g, '"');

// `og_hook: ["Meroket?", "Cek dulu datanya."]` (a YAML flow list of one or two strings).
function hookOf(v) {
  if (!v.trim()) return null;
  const parts = [...v.matchAll(/"((?:[^"\\]|\\.)*)"|'([^']*)'/g)].map(m => (m[1] ?? m[2]).replace(/\\"/g, '"'));
  return parts.length ? parts.slice(0, 2) : null;
}

function posts() {
  const list = [];
  for (const lang of ['en', 'id']) {
    const dir = path.join(ROOT, lang, '_posts');
    for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.md'))) {
      const src = fs.readFileSync(path.join(dir, f), 'utf8');
      const fm = src.split(/^---$/m)[1];
      const get = k => (fm.match(new RegExp(`^${k}:(.*)$`, 'm')) || [, ''])[1];
      const pic = (unq(get('share_image')) || (src.match(/\/assets\/img\/[\w-]+-ill-[\w-]+\.webp/) || [])[0] || unq(get('thumbnail')) || '').replace(/^\//, '');
      list.push({ slug: f.replace(/^\d{4}-\d{2}-\d{2}-/, '').replace(/\.md$/, ''), lang, title: unq(get('title')), hook: hookOf(get('og_hook')), pic, pos: unq(get('og_position')) || null });
    }
  }
  return list;
}

function card({ title, hook, pic, lang, pos }) {
  const name = pic.split('/').pop();
  const f = focus[name] || null;
  const words = hook || [title];
  return `<!DOCTYPE html><html lang="${lang}"><head><meta charset="utf-8">
<link rel="stylesheet" href="${url('assets/css/fonts.css')}">
<style>
  html, body { margin: 0; width: 1200px; height: 630px; overflow: hidden; }
  body { font-family: 'DM Sans', system-ui, sans-serif; position: relative; background: #14203A; }
  canvas { position: absolute; top: 0; }
  .txt { position: absolute; top: 48px; bottom: 48px; width: 410px; display: flex; flex-direction: column; }
  .lab { display: flex; align-items: center; gap: 12px; font-size: 25px; font-weight: 700; }
  .lab img { width: 38px; height: 38px; background: #fff; border-radius: 50%; padding: 3px; }
  h1 { margin: auto 0; padding-bottom: 30px; font-weight: 800; letter-spacing: -.035em; line-height: .96; }
  h1 span { display: block; }
  .h1 { font-size: 112px; white-space: nowrap; }
  .h2 { font-size: 80px; margin-top: 12px; }
  h1.title .h1 { white-space: normal; font-size: 60px; line-height: 1.04; }
</style></head><body>
  <canvas id="c" width="1200" height="630"></canvas>
  <div class="txt"><div class="lab"><img src="${url('assets/img/logo.svg')}" alt="">Adjie Brotot Blog</div>
  <h1${hook ? '' : ' class="title"'}><span class="h1">${esc(words[0])}</span>${words[1] ? `<span class="h2">${esc(words[1])}</span>` : ''}</h1></div>
<script>
  const box = ${JSON.stringify(f && f.box)}, force = ${JSON.stringify(pos)};
  const img = new Image();
  img.onload = () => document.fonts.ready.then(() => {
    const W = 1200, H = 630, TW = 470, FW = W - TW, FADE = 110, CW = 410;
    // the side with more room beside the focus box takes the words
    const textLeft = !box || box[0] >= 100 - box[2];
    const s = Math.max(FW / img.naturalWidth, H / img.naturalHeight), iw = img.naturalWidth * s, ih = img.naturalHeight * s;
    // where the cover crop starts (0..1 of the overflow): the focus box whole and centred, as blog.css does
    let ax = .5, ay = .5;
    if (force) { const p = force.split(/\\s+/).map(v => parseFloat(v) / 100); ax = p[0]; ay = p[1]; }
    else if (box) {
      const vx = Math.min(1, FW / iw), vy = Math.min(1, H / ih);
      const at = (a, b, v, top) => { let q = (a + b) / 200 - v / 2; if (top) q = Math.min(q, a / 100); return v >= 1 ? .5 : Math.max(0, Math.min(1, q / (1 - v))); };
      ax = at(box[0], box[2], vx); ay = at(box[1], box[3], vy, true);
    }
    const c = document.getElementById('c'), x = c.getContext('2d');
    const fx = textLeft ? TW : 0;
    // the picture's edge colour on the words' side: the card's ground
    const t = document.createElement('canvas'); t.width = FW; t.height = H;
    const tx = t.getContext('2d');
    tx.drawImage(img, (FW - iw) * ax, (H - ih) * ay, iw, ih);
    const strip = tx.getImageData(textLeft ? 0 : FW - 12, 0, 12, H).data;
    let r = 0, g = 0, b = 0, n = 0, v = 0;
    for (let i = 0; i < strip.length; i += 4) { r += strip[i]; g += strip[i + 1]; b += strip[i + 2]; n++; }
    r /= n; g /= n; b /= n;
    for (let i = 0; i < strip.length; i += 4) v += (strip[i] - r) ** 2 + (strip[i + 1] - g) ** 2 + (strip[i + 2] - b) ** 2;
    // a flat, saturated painted ground (red, teal) is kept; a photo gives way to the blog's ink, for contrast
    // (the same rule as groundOf() in blog.js)
    if (Math.sqrt(v / n / 3) < 30 && Math.max(r, g, b) - Math.min(r, g, b) >= 60) { r = Math.round(r); g = Math.round(g); b = Math.round(b); }
    else { r = 20; g = 32; b = 58; }
    x.fillStyle = 'rgb(' + r + ',' + g + ',' + b + ')'; x.fillRect(0, 0, W, H);
    // the picture, fading into the ground on the words' side
    const fade = tx.createLinearGradient(textLeft ? 0 : FW, 0, textLeft ? FADE : FW - FADE, 0);
    fade.addColorStop(0, 'rgba(0,0,0,0)'); fade.addColorStop(1, 'rgba(0,0,0,1)');
    tx.globalCompositeOperation = 'destination-in'; tx.fillStyle = fade; tx.fillRect(0, 0, FW, H);
    x.drawImage(t, fx, 0);
    // light words on a dark ground, ink on a light one
    const dark = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 < 0.6;
    const tb = document.querySelector('.txt');
    tb.style.left = textLeft ? '56px' : (W - 52 - CW) + 'px';
    tb.style.color = dark ? '#fff' : '#14203A';
    tb.style.textShadow = dark ? '0 3px 18px rgba(0,0,0,.3)' : 'none';
    const h1 = document.querySelector('.h1');
    if (!h1.closest('.title')) h1.style.color = dark ? '#FFD28C' : '#0052CC';
    // each line as big as fits the column: the first on one line, the second on two at most
    const fit = (el, max, min, lines) => {
      let sz = max; el.style.fontSize = sz + 'px';
      const lh = () => parseFloat(getComputedStyle(el).lineHeight);
      while (sz > min && (el.scrollWidth > CW || el.offsetHeight > lh() * lines + 2)) el.style.fontSize = (sz -= 2) + 'px';
      return el.scrollWidth <= CW && el.offsetHeight <= lh() * lines + 2;
    };
    if (h1.closest('.title')) fit(h1, 60, 40, 6);
    else {
      // the first line on one line if it stays big, else on two
      if (!fit(h1, 112, 76, 1)) { h1.style.whiteSpace = 'normal'; fit(h1, 100, 56, 2); }
      const h2 = document.querySelector('.h2'); if (h2) fit(h2, 80, 44, 2);
    }
    document.body.dataset.ready = '1';
  });
  img.src = ${JSON.stringify(url(pic))};
</script>
</body></html>`;
}

const only = process.argv[2];
// file pages may read their own pictures' pixels (the edge colour)
const browser = await pw.chromium.launch({ args: ['--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
fs.mkdirSync(OUT, { recursive: true });
const jobs = posts().map(p => [p.slug, p]);
jobs.push(['blog', { title: 'Money, power systems and life between Perth and Jakarta', hook: ['Money and life,', 'Perth to Jakarta.'], pic: 'assets/img/rvo-ill-count-wealth.webp', lang: 'en' }]);
for (const [name, p] of jobs) {
  if (only && !name.startsWith(only)) continue;
  if (!p.pic) { console.log(`skipped ${name}: no picture`); continue; }
  if (!p.hook) console.log(`  ${name} has no og_hook: its card shows the title instead`);
  // Written next to the page as a file, so the fonts and images load from the repository.
  const tmp = path.join(ROOT, '_build', '.card.html');
  fs.writeFileSync(tmp, card(p));
  await page.goto(url('_build/.card.html'), { waitUntil: 'load' });
  await page.waitForSelector('body[data-ready]', { state: 'attached' });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(OUT, name + '.jpg'), type: 'jpeg', quality: 86 });
  fs.unlinkSync(tmp);
  console.log(`assets/img/og/${name}.jpg · ${(p.hook || [p.title]).join(' ')}`);
}
await browser.close();
