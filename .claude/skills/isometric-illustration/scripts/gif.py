"""
gif.py - the animated version of a scene: a looping GIF per theme.

  write_gif(build, name, outdir, frames=100, fps=25, unit=...)

build(s, t) draws the scene at the phase t in [0, 1). What keeps it smooth:
  * 25 frames a second. A GIF counts time in 1/100 s, so only 20, 25, 33.3 and
    50 fps play evenly; anything else is moved to the nearest of those.
  * every frame is the same drawing with things moved: no random wobble, and
    positions keep their fractions of a pixel, so slow things glide;
  * one palette for the whole film, fitted to frames from all through it, and
    no dithering, so colours never flicker.
What keeps it light: a pixel is stored only when its colour really changes
(the rest of the frame is transparent and cropped away).

After writing, smoothness() looks at the frames themselves and prints the
sudden changes: a part that jumps in front of another, someone who appears out
of nowhere, a loop that does not close. Look at each one listed (it names the
frame and the pixel) and fix it in the scene, unless it is something that
really passes that fast. python3 gif.py <file.gif> prints the report again.
"""
import io, multiprocessing, os, struct

from PIL import Image, ImageChops, ImageFilter

TOL = 5                 # a change of colour smaller than this (of 255) is not worth a new pixel
_JOB = {}               # what the worker processes share


def _geometry(i):
    import smooth
    smooth.PLACES = 2                                    # slow things must glide, and the size does not matter here
    j = _JOB
    sc = j["Scene"](**j["kw"])
    j["build"](sc, i / j["frames"])
    out = {}
    for th in j["themes"]:
        body, view = sc._render(th)
        out[th] = (body, sc._style(th))
    return out, view


def _raster(a):
    import cairosvg
    th, i = a
    j = _JOB
    body, style = j["bodies"][i][th]
    svg = j["wrap"](body, j["view"], th, j["title"], "", False, style)
    png = cairosvg.svg2png(bytestring=svg.encode(), background_color=j["bg"][th], scale=j["scale"])
    return Image.open(io.BytesIO(png)).convert("RGB")


def _map(fn, items):
    """fn over items on every core (one after another where processes can't fork)."""
    n = min(len(items), os.cpu_count() or 1)
    if n < 2 or "fork" not in multiprocessing.get_all_start_methods():
        return [fn(i) for i in items]
    with multiprocessing.get_context("fork").Pool(n) as pool:
        return pool.map(fn, items, chunksize=max(1, len(items) // (n * 8)))


def read(path):
    """The frames of a GIF as pictures (to run smoothness() on a finished file)."""
    im = Image.open(path)
    out = []
    for i in range(im.n_frames):
        im.seek(i)
        out.append(im.convert("RGB"))
    return out


def write_gif(build_t, name, outdir, frames=100, fps=25, title="", scale=2.0, width=800, colors=255, themes=("dark", "light"),
              report=True, **scene_kw):
    """Writes <name>-dark.gif and <name>-light.gif on one fixed canvas (big
    enough for every frame), at most `width` pixels wide, on the theme's page
    background. Returns their paths."""
    import iso
    os.makedirs(outdir, exist_ok=True)
    delay = min((2, 3, 4, 5, 10), key=lambda d: abs(d - 100 / fps))
    if abs(delay - 100 / fps) > 0.01:
        print("  %g fps cannot be played evenly in a GIF: using %.3g" % (fps, 100 / delay))
    _JOB.clear()
    _JOB.update(Scene=iso.Scene, wrap=iso._wrap, build=build_t, frames=frames, kw=scene_kw, themes=themes, title=title or name,
                bg={t: iso.PALETTES[t]["_bg"] for t in themes})
    got = _map(_geometry, range(frames))
    V = [v for _, v in got]
    x0, y0 = min(v[0] for v in V), min(v[1] for v in V)
    view = (x0, y0, max(v[0] + v[2] for v in V) - x0, max(v[1] + v[3] for v in V) - y0)
    _JOB.update(bodies=[b for b, _ in got], view=view, scale=min(scale, width / view[2]))
    paths = []
    for th in themes:
        ims = _map(_raster, [(th, i) for i in range(frames)])
        fp = os.path.join(outdir, "%s-%s.gif" % (name, th))
        size = _encode(ims, fp, delay, colors)
        print("%s: %d x %d, %d frames, %.3g fps, %.1f s, %d KB" % (fp, *ims[0].size, frames, 100 / delay, frames * delay / 100, size // 1024))
        if report:                                       # both themes: a flaw may hide in one of them
            smoothness(ims)
        paths.append(fp)
    _JOB.clear()
    return paths


# ── the file ────────────────────────────────────────────────────────────────
def _palette(ims, colors):
    """One palette for the film, fitted to the colours of a dozen frames: all
    of the first, and of the others only what moved. Big areas count for less
    than their size, so small shaded things keep their steps."""
    pick = [ims[round(i * len(ims) / 12) % len(ims)] for i in range(12)]
    bins = {}
    for i, im in enumerate(pick):
        if i:
            bb = ImageChops.difference(pick[i - 1], im).getbbox()
            if not bb:
                continue
            im = im.crop(bb)
        for n, c in im.getcolors(1 << 24):
            q = bins.setdefault((c[0] >> 2, c[1] >> 2, c[2] >> 2), [0, 0, 0, 0])
            q[0] += n; q[1] += c[0] * n; q[2] += c[1] * n; q[3] += c[2] * n
    pts = [(r / n, g / n, b / n, n ** 0.5) for n, r, g, b in bins.values()]
    k = max(p[3] for p in pts) / 2000 or 1.0             # a first guess by Pillow ...
    px = [(round(r), round(g), round(b)) for r, g, b, w in pts for _ in range(max(1, round(w / k)))]
    first = Image.new("RGB", (len(px), 1))
    first.putdata(px)
    first = first.quantize(colors=colors, method=Image.Quantize.MAXCOVERAGE).getpalette()
    pal = sorted({tuple(first[i:i + 3]) for i in range(0, min(len(first), colors * 3), 3)})
    for _ in range(12):                                  # ... then each colour moves to the middle of what it stands for
        acc = [[0.0, 0.0, 0.0, 0.0] for _ in pal]
        for r, g, b, w in pts:
            best, at = 1e9, 0
            for i, (x, y, z) in enumerate(pal):
                e = (r - x) * (r - x)
                if e < best:
                    e += (g - y) * (g - y)
                    if e < best:
                        e += (b - z) * (b - z)
                        if e < best:
                            best, at = e, i
            q = acc[at]
            q[0] += r * w; q[1] += g * w; q[2] += b * w; q[3] += w
        pal = [(q[0] / q[3], q[1] / q[3], q[2] / q[3]) if q[3] else p for q, p in zip(acc, pal)]
    pal = [tuple(round(v) for v in c) for c in pal]
    for n, c in sorted(ims[0].getcolors(1 << 24), reverse=True)[:6]:                 # the page and the floor: exact
        i = min(range(len(pal)), key=lambda i: sum((u - v) ** 2 for u, v in zip(pal[i], c)))
        pal[i] = c
    flat = [v for c in pal for v in c]
    img = Image.new("P", (1, 1))
    img.putpalette(flat + flat[-3:] * (256 - len(pal)))
    return img


def _far(a, b, tol):
    """Mask (255) of the pixels where a and b differ by more than tol in any channel."""
    r, g, bl = ImageChops.difference(a, b).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), bl).point([0] * (tol + 1) + [255] * (255 - tol))


def _encode(ims, fp, delay, colors):
    pal = _palette(ims, colors)
    table = bytearray((pal.getpalette() or [])[:768])
    table += bytes(768 - len(table))
    clear = 255                                          # the see-through colour
    w, h = ims[0].size
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", w, h, 0xF7, 0, 0) + bytes(table)
                    + b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")
    shown = None
    for im in ims:
        q = im.quantize(palette=pal, dither=Image.Dither.NONE)
        qc = q.convert("RGB")
        if shown is None:
            box, part, shown = (0, 0, w, h), q, qc
        else:
            new = ImageChops.darker(_far(im, shown, TOL), _far(qc, shown, 0))       # changed, and to another colour
            box = new.getbbox() or (0, 0, 1, 1)
            q.paste(clear, mask=ImageChops.invert(new))
            shown.paste(qc, mask=new)
            part = q.crop(box)
        out += b"\x21\xF9\x04" + struct.pack("<BHBB", 0x05, delay, clear, 0)        # leave the last frame in place
        out += b"\x2C" + struct.pack("<HHHHB", box[0], box[1], part.width, part.height, 0) + _lzw(part, table)
    out += b"\x3B"
    with open(fp, "wb") as f:
        f.write(out)
    return len(out)


def _lzw(part, table):
    """The compressed pixels of one frame, by Pillow's own encoder."""
    im = Image.frombytes("P", part.size, part.tobytes())
    im.putpalette(bytes(table))
    buf = io.BytesIO()
    im.save(buf, "GIF", interlace=0, optimize=False)
    b = buf.getvalue()
    i = 13 + (3 << ((b[10] & 7) + 1) if b[10] & 0x80 else 0)
    while b[i] != 0x2C:                                  # skip the extension blocks
        i += 2
        while b[i]:
            i += b[i] + 1
        i += 1
    flags = b[i + 9]
    i += 10
    if flags & 0x80:
        table2 = 3 << ((flags & 7) + 1)
        i += table2
    return b[i:-1]


# ── is it smooth? ───────────────────────────────────────────────────────────
def smoothness(ims, cell=12, limit=26, show=8):
    """Looks for jumps, cell by cell: a patch of the picture that changes much
    more from one frame to the next than it and its neighbours do just before
    and just after (something that moves changes the patch next door then), or
    that flashes for one frame and goes back. The last frame is compared
    with the first (the loop's seam). Returns [(strength, frame, x, y, kind)],
    strongest first, and prints a line."""
    n = len(ims)
    g = [im.convert("L").reduce(2) for im in ims]
    c = cell // 2
    D = [ImageChops.difference(g[i], g[(i + 1) % n]).reduce(c) for i in range(n)]
    W = D[0].width
    px = [d.tobytes() for d in D]
    near = [d.filter(ImageFilter.MaxFilter(3)).tobytes() for d in D]
    out = []
    for i in range(n):
        d = px[i]
        if max(d) < limit:
            continue
        a, b, b1, b2 = near[i - 1], near[(i + 1) % n], px[(i + 1) % n], near[(i + 2) % n]
        back = None
        for k, v in enumerate(d):
            if v < limit:
                continue
            at = (i, (k % W) * cell + c, (k // W) * cell + c)
            if v > 2.2 * max(a[k], b[k]) + 6:
                out.append((v,) + at + ("jump",))
            elif min(v, b1[k]) > 2.2 * max(a[k], b2[k]) + 6:
                if back is None:
                    back = ImageChops.difference(g[i], g[(i + 2) % n]).reduce(c).tobytes()
                if back[k] < 0.4 * v:
                    out.append((v,) + at + ("flash",))
    out.sort(reverse=True)
    tot = [sum(p) / len(p) for p in px]
    mid = sorted(tot)[n // 2] or 1e-9
    print("  smoothness: biggest step between frames %.2f x the usual one, loop seam %.2f x, %d sudden change%s"
          % (max(tot) / mid, tot[-1] / mid, len(out), "" if len(out) == 1 else "s"))
    for v, i, x, y, kind in out[:show]:
        print("    %s, frame %d -> %d at pixel (%d, %d), strength %d" % (kind, i, (i + 1) % n, x, y, v))
    return out


if __name__ == "__main__":                               # python3 gif.py <file.gif> ...: only the report
    import sys
    for f in sys.argv[1:]:
        print(f)
        smoothness(read(f))
