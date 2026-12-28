#!/usr/bin/env python3
"""Render an isometric scene file for the blog, check it, and publish it.

  python3 .claude/skills/isometric-illustration/scripts/render.py _illustrations/<name>.py \\
      --out <scratch dir> [--publish] [--card] [--mp4] [--gif] [--force]

The scene file lives in _illustrations/ (Jekyll does not publish folders that start with _)
and is named <post prefix>-iso-<subject>.py. It defines:
  build(s)  or  build(s, t)   the drawing; t runs over [0, 1) when the scene is animated
  TITLE, DESC                 the SVG's <title> and <desc> (the post's alt text is separate)
  UNIT = 26                   pixels per grid unit (optional, default 26)
  FRAMES, FPS = 200, 50       frames in the loop and frames a second for animation (optional; only for build(s, t))
  STILL_T = 0.0               the moment the still picture shows (optional)

Always writes to --out: <name>-dark.svg and <name>-light.svg, a preview PNG of each on its
page background, <name>-pair.png (both themes side by side), <name>-plan.png (a top-down map
of every placed object, person and anchor on the grid, for arranging) and
<name>-gridcheck.png (the lattice over the art), and prints the layering report. Then:
  --publish  copies the two SVGs to assets/img/ and prints the <figure> to paste in the post.
             Refused while parts pass through each other (fix them, or --force).
  --card     writes assets/img/<name with -iso- as -ill->.webp: the light drawing on the page
             background at 1456x1092, for `thumbnail:`, `share_image:` and the OG card.
  --gif      also writes <name>-dark.gif and <name>-light.gif (published with --publish).
  --mp4      also writes a compact silent H.264 loop for each theme (requires ffmpeg).
  --samples  poses per frame, 1 for drafts, default 2 or the scene's SAMPLES.
  --width    maximum animation width in pixels (default 1000).
Needs cairosvg and Pillow, and numpy for animation (pip install cairosvg pillow numpy).
"""
import argparse, importlib.util, inspect, re, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True             # no __pycache__ in the skill or _illustrations/

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                     # scripts -> skill -> skills -> .claude -> repo
sys.path.insert(0, str(HERE))
import iso  # noqa: E402


def load(path):
    spec = importlib.util.spec_from_file_location("scene_" + re.sub(r"\W", "_", path.stem), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build"):
        sys.exit("%s defines no build(s)" % path)
    return mod


def size_of(svg_path):
    head = svg_path.read_text()[:400]
    m = re.search(r'width="(\d+)" height="(\d+)"', head)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def figure(name, w, h, fmt=None):
    """Markup for both themes, with the still pair for reduced motion."""
    lines = ['<figure class="iso-art">']
    size = f'width="{w}" height="{h}"'
    for theme in ("dark", "light"):
        base = f"/assets/img/{name}-{theme}"
        if fmt == "mp4":
            lines.append(f'<video class="iso-{theme} iso-anim" autoplay muted loop playsinline loading="lazy" preload="none" '
                         f'poster="{base}.svg" aria-label="WHAT THE SCENE SHOWS" {size}>'
                         f'<source src="{base}.mp4" type="video/mp4" media="(prefers-reduced-motion: no-preference)"></video>')
        elif fmt == "gif":
            lines.append(f'<img class="iso-{theme} iso-anim" src="{base}.gif" alt="WHAT THE SCENE SHOWS" {size} loading="lazy">')
        still = " iso-still" if fmt else ""
        lines.append(f'<img class="iso-{theme}{still}" src="{base}.svg" alt="WHAT THE SCENE SHOWS" {size} loading="lazy">')
    return "\n".join(lines + ["<figcaption>Optional caption</figcaption>", "</figure>"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene")
    ap.add_argument("--out", required=True)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--card", action="store_true")
    ap.add_argument("--gif", action="store_true")
    ap.add_argument("--mp4", action="store_true")
    ap.add_argument("--samples", type=int)
    ap.add_argument("--width", type=int, default=1000)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    scene = Path(a.scene).resolve()
    name = scene.stem
    if "-iso-" not in name:
        print("note: name it <post prefix>-iso-<subject>.py, like the other pictures (fx-iso-market.py)")
    mod = load(scene)
    unit = getattr(mod, "UNIT", 26)
    animated = len(inspect.signature(mod.build).parameters) > 1
    still = (lambda s: mod.build(s, getattr(mod, "STILL_T", 0.0))) if animated else mod.build
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    title = getattr(mod, "TITLE", name)
    formats = [fmt for fmt in ("mp4", "gif") if getattr(a, fmt)]
    if formats and not animated:
        ap.error("animation needs build(s, t)")
    paths, view = [], None
    # Use the same unsnapped geometry and framing for animation, poster and fallback.
    scene_kw = {"unit": unit}
    if animated:
        scene_kw["snap"] = None
    if formats:
        from gif import write_animation
        samples = a.samples if a.samples is not None else getattr(mod, "SAMPLES", 2)
        try:
            paths, view = write_animation(mod.build, name, out, frames=getattr(mod, "FRAMES", 200),
                                          fps=getattr(mod, "FPS", 50), title=title, formats=formats,
                                          samples=samples, width=a.width, **scene_kw)
        except (ValueError, RuntimeError) as e:
            ap.error(str(e))
    iso.write_pair(still, name, str(out), title=title, desc=getattr(mod, "DESC", ""), view=view, **scene_kw)
    rep = dict(iso.LAST_REPORT)
    from PIL import Image
    ims = [Image.open(out / ("%s-%s-preview.png" % (name, t))).convert("RGB") for t in ("dark", "light")]
    pair = Image.new("RGB", (ims[0].width * 2, ims[0].height))
    pair.paste(ims[0], (0, 0)); pair.paste(ims[1], (ims[0].width, 0))
    pair.save(out / ("%s-pair.png" % name))
    print("look at:", out / ("%s-pair.png" % name), "| plan:", out / ("%s-plan.png" % name),
          "| grid:", out / ("%s-gridcheck.png" % name))

    img = ROOT / "assets" / "img"
    if a.publish:
        if rep.get("interpenetrating") and not a.force:
            sys.exit("not published: %d pairs of parts pass through each other (listed above). Fix them, or --force."
                     % len(rep["interpenetrating"]))
        for t in ("dark", "light"):
            shutil.copy(out / ("%s-%s.svg" % (name, t)), img / ("%s-%s.svg" % (name, t)))
        for g in paths:
            shutil.copy(g, img / Path(g).name)
        w, h = size_of(img / ("%s-dark.svg" % name))
        print("\npublished assets/img/%s-dark.svg and -light.svg (%d x %d). Paste in the post, alt text in the post's language:\n" % (name, w, h))
        print(figure(name, w, h, formats[0] if formats else None))

    if a.card:
        bg = iso.PALETTES["light"]["_bg"]
        path = out / ("%s-light.svg" % name)
        w, h = size_of(path)
        W, H = 1456, 1092
        k = min(W * 0.92 / w, H * 0.92 / h)
        art = iso.rasterize(path.read_text(), bg, (max(1, round(w * k)), max(1, round(h * k))))
        card = Image.new("RGB", (W, H), bg)
        card.paste(art, ((W - art.width) // 2, (H - art.height) // 2))
        cname = name.replace("-iso-", "-ill-") if "-iso-" in name else name + "-ill"
        card.save(img / (cname + ".webp"), "WEBP", quality=88, method=6)
        kb = (img / (cname + ".webp")).stat().st_size // 1024
        print("\ncard: assets/img/%s.webp (%d KB). For the post card, share poster and OG card, add to the front matter:\n"
              "  thumbnail: /assets/img/%s.webp\n  share_image: /assets/img/%s.webp" % (cname, kb, cname, cname))
        print("\nMandatory next: the card's focus box in _data/focus.yml, the subject every crop keeps whole\n"
              "(.claude/skills/editorial-illustration/references/focus-box.md):\n"
              "  %-34s{ box: [x0, y0, x1, y1], size: [%d, %d] }   # the subject\n"
              "then: python3 _build/focus.py --preview <scratchpad>/focus, python3 _build/focus.py (OK),\n"
              "and node _build/og.mjs" % (cname + ".webp:", W, H))


if __name__ == "__main__":
    main()
