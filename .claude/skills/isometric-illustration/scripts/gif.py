"""
gif.py - the animated version of a scene: a looping GIF per theme.

  write_gif(build, name, outdir, frames=200, fps=50, unit=...)

build(s, t) draws the scene at the phase t in [0, 1). What keeps it smooth:
  * 50 frames a second. A GIF counts time in 1/100 s, so only 20, 25, 33.3 and
    50 fps play evenly; anything else is moved to the nearest of those.
  * every frame is the same drawing with things moved: no random wobble, and
    positions keep their fractions of a pixel, so slow things glide;
  * frames are drawn twice as large and reduced, so edges are soft and creep
    along instead of crawling in steps;
  * one palette for the whole film, chosen for its large soft surfaces. Shades
    in between are mixed from two entries, only from two that look nearly the
    same and in a pattern that is fixed to the canvas: no bands, no sparkle.
What keeps it light: a pixel is stored only when its true colour has moved
away from the one stored last (the rest of the frame is transparent and
cropped away), so nothing toggles between two entries either.

After writing, smoothness() looks at the frames themselves and prints the
sudden changes: a part that jumps in front of another, someone who appears out
of nowhere, a loop that does not close. Look at each one listed (it names the
frame and the pixel) and fix it in the scene, unless it is something that
really passes that fast. python3 gif.py <file.gif> prints the report again.
"""
import io, mmap, multiprocessing, os, struct

import numpy as np
from PIL import Image

TOL = 5                 # a change of colour smaller than this (of 255) is not worth a new pixel
NEAR = 9                # only palette entries this close are mixed: further apart the dots would show
FINER = 2               # frames are drawn this many times larger and then reduced, for soft, steady edges
_JOB = {}               # what the worker processes share


def _geometry(i):
    import smooth
    smooth.PLACES, smooth.TIGHT = 2, 0.25                # slow things must glide, and the size does not matter here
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
    png = cairosvg.svg2png(bytestring=svg.encode(), background_color=j["bg"][th], scale=j["scale"] * FINER)
    im = Image.open(io.BytesIO(png)).convert("RGB").reduce(FINER)
    if i is None or "film" not in j:
        return im.size
    j["film"][i] = np.asarray(im)


def _map(fn, items):
    """fn over items on every core (one after another where processes can't fork)."""
    n = min(len(items), os.cpu_count() or 1)
    if n < 2 or "fork" not in multiprocessing.get_all_start_methods():
        return [fn(i) for i in items]
    with multiprocessing.get_context("fork").Pool(n) as pool:
        return pool.map(fn, items, chunksize=max(1, len(items) // (n * 8)))


def read(path):
    """The frames of a GIF as one array (to run smoothness() on a finished file)."""
    im = Image.open(path)
    out = []
    for i in range(im.n_frames):
        im.seek(i)
        out.append(np.asarray(im.convert("RGB")))
    return np.stack(out)


def write_gif(build_t, name, outdir, frames=200, fps=50, title="", scale=2.0, width=1000, colors=255, themes=("dark", "light"),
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
    w, h = _raster((themes[0], 0))
    room = mmap.mmap(-1, frames * h * w * 3)             # every process draws its frames into the same memory
    film = _JOB["film"] = np.frombuffer(room, np.uint8).reshape(frames, h, w, 3)
    paths = []
    for th in themes:
        _map(_raster, [(th, i) for i in range(frames)])
        fp = os.path.join(outdir, "%s-%s.gif" % (name, th))
        size = _encode(film, fp, delay, colors)
        print("%s: %d x %d, %d frames, %.3g fps, %.1f s, %d KB" % (fp, w, h, frames, 100 / delay, frames * delay / 100, size // 1024))
        if report:                                       # both themes: a flaw may hide in one of them
            smoothness(film)
        paths.append(fp)
    _JOB.clear()
    return paths


# ── the file ────────────────────────────────────────────────────────────────
def _key(a):
    """Colours as single numbers."""
    a = a.astype(np.int32)
    return a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]


def _colours(film):
    """Every colour of the film with its weight: how much of the picture it
    fills in a few frames taken from all over the loop. Soft shading counts
    in full, there a wrong step is seen as a band. Along edges, and for what
    only flies past, the eye is not so strict."""
    seen = np.zeros(1 << 24, bool)
    for f in film:
        seen[_key(f)] = True
    n = np.zeros(1 << 24, np.float64)
    for f in film[::max(1, len(film) // 12)]:
        v = f.astype(np.int16)
        d = np.zeros(v.shape[:2], np.int16)              # the largest step to a pixel next to it
        for ax in (0, 1):
            e = np.abs(np.diff(v, axis=ax)).max(2)
            lo, hi = (np.s_[:-1], np.s_[1:]) if ax == 0 else (np.s_[:, :-1], np.s_[:, 1:])
            d[lo] = np.maximum(d[lo], e)
            d[hi] = np.maximum(d[hi], e)
        n += np.bincount(_key(f).ravel(), np.where(d < 10, 1.0, 0.08).ravel(), minlength=1 << 24)
    ks = np.flatnonzero(seen)
    return ks, n[ks] + 0.01


def _nearest(c, pal):
    """The palette's nearest entry for each colour."""
    out = np.empty(len(c), np.int32)
    p2 = (pal ** 2).sum(1)
    for i in range(0, len(c), 40000):
        q = c[i:i + 40000]
        out[i:i + 40000] = np.argmin(p2 - 2 * q @ pal.T, 1)
    return out


def _palette(ks, n, first, colors):
    """One palette for the film: clusters of its colours. Big areas count for
    less than their size, so small shaded things keep their steps. The
    commonest colours of the first frame (the page, the floor) are exact."""
    rgb = np.stack([ks >> 16, ks >> 8 & 255, ks & 255], 1)
    box = (rgb[:, 0] >> 2) << 12 | (rgb[:, 1] >> 2) << 6 | rgb[:, 2] >> 2
    _, at = np.unique(box, return_inverse=True)
    m = np.bincount(at, n)
    pts = np.stack([np.bincount(at, n * rgb[:, c]) / m for c in range(3)], 1).astype(np.float32)
    w = np.sqrt(m).astype(np.float32)
    fk, fn = np.unique(_key(first), return_counts=True)
    fix = fk[np.argsort(-fn)[:8]]
    fix = np.stack([fix >> 16, fix >> 8 & 255, fix & 255], 1).astype(np.float32)
    pal, d = list(fix), np.min(((pts[:, None] - fix[None]) ** 2).sum(2), 1)
    while len(pal) < min(colors, len(pts)):              # a first guess: always the colour that is served worst so far
        i = int(np.argmax(d * w))
        if d[i] == 0:
            break
        pal.append(pts[i])
        d = np.minimum(d, ((pts - pts[i]) ** 2).sum(1))
    pal = np.array(pal, np.float32)
    for _ in range(30):                                  # then each moves to the middle of what it stands for
        at = _nearest(pts, pal)
        s = np.bincount(at, w, len(pal))
        for c in range(3):
            v = np.bincount(at, w * pts[:, c], len(pal))
            pal[:, c] = np.where(s > 0, v / np.maximum(s, 1e-9), pal[:, c])
        pal[:len(fix)] = fix
    return np.round(pal)


def _mix(ks, pal):
    """For every colour the two palette entries that surround it best and how
    much of the second it takes (0..16), to be mixed in a fine fixed pattern."""
    c = np.stack([ks >> 16, ks >> 8 & 255, ks & 255], 1).astype(np.float32)
    a = _nearest(c, pal)
    b, part = a.copy(), np.zeros(len(c), np.float32)
    gap = ((pal[:, None] - pal[None]) ** 2).sum(2)
    for i in range(len(pal)):
        q = np.flatnonzero(a == i)
        js = np.flatnonzero((gap[i] > 0) & (gap[i] < NEAR ** 2))
        if not len(q) or not len(js):
            continue
        d = c[q] - pal[i]
        v = pal[js] - pal[i]
        f = np.clip(d @ v.T / gap[i][js], 0, 0.5)        # how far along the way to the other entry
        e = (d ** 2).sum(1)[:, None] - 2 * f * (d @ v.T) + f * f * gap[i][js] + 0.012 * gap[i][js]
        k = np.argmin(e, 1)
        r = np.arange(len(q))
        good = e[r, k] < (d ** 2).sum(1)
        b[q] = np.where(good, js[k], i)
        part[q] = np.where(good, f[r, k], 0)
    return a.astype(np.uint8), b.astype(np.uint8), np.round(part * 16).astype(np.uint8)


_DOTS = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.uint8)


def _encode(film, fp, delay, colors):
    ks, n = _colours(film)
    pal = _palette(ks, n, film[0], colors)
    table = bytes(np.pad(pal.astype(np.uint8), ((0, 256 - len(pal)), (0, 0))).tobytes())
    A, B, F = (np.zeros(1 << 24, np.uint8) for _ in range(3))
    A[ks], B[ks], F[ks] = _mix(ks, pal)
    clear = 255                                          # the see-through colour
    _, h, w, _ = film.shape
    dots = np.tile(_DOTS, (h // 4 + 1, w // 4 + 1))[:h, :w]      # fixed to the canvas, so what stands still never shimmers
    out = bytearray(b"GIF89a" + struct.pack("<HHBBB", w, h, 0xF7, 0, 0) + table + b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")
    shown = ref = None
    for f in film:
        k = _key(f)
        q = np.where(F[k] > dots, B[k], A[k])
        if shown is None:
            shown, ref, was = q.copy(), f.copy(), k
            box, part = (0, 0), q
        else:
            new = np.abs(f.astype(np.int16) - ref).max(2) > TOL            # its colour has really changed since it was last set,
            new |= (k == was) & (k != _key(ref))                           # or it has come to rest: leave no trace of what passed
            was = k
            ref[new] = f[new]
            new &= q != shown
            shown[new] = q[new]
            ys, xs = np.flatnonzero(new.any(1)), np.flatnonzero(new.any(0))
            if not len(ys):
                ys = xs = np.array([0])
            box = (int(xs[0]), int(ys[0]))
            cut = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
            part = np.where(new[cut], q[cut], clear).astype(np.uint8)
        out += b"\x21\xF9\x04" + struct.pack("<BHBB", 0x05, delay, clear, 0)        # leave the last frame in place
        out += b"\x2C" + struct.pack("<HHHHB", box[0], box[1], part.shape[1], part.shape[0], 0) + _lzw(Image.fromarray(part), table)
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
def smoothness(film, cell=12, limit=26, show=8):
    """Looks for jumps, cell by cell: a patch of the picture that changes much
    more from one frame to the next than it and its neighbours do just before
    and just after (something that moves changes the patch next door then), or
    that flashes for one frame and goes back. The last frame is compared
    with the first (the loop's seam). Also measures glitter: the share of all
    change that is undone in the very next frame. Returns [(strength, frame,
    x, y, kind)], strongest first, and prints a line."""
    n, h, w, _ = film.shape
    H, W = h // cell, w // cell

    def grey(i):
        v = film[i % n].astype(np.int16)
        return (v[..., 0] * 5 + v[..., 1] * 9 + v[..., 2] * 2) >> 4

    def cells(a):
        return a[:H * cell, :W * cell].reshape(H, cell, W, cell).mean((1, 3))

    def around(a):
        q = np.pad(a, 1)
        return np.max([q[y:y + H, x:x + W] for y in range(3) for x in range(3)], 0)

    D, back, there, undone = [], [], 0, 0
    a, b = grey(0), grey(1)
    d1 = b - a
    for i in range(n):                                   # d1: from frame i to the next, d2: the step after
        c = grey(i + 2)
        d2 = c - b
        D.append(cells(np.abs(d1)))
        back.append(cells(np.abs(c - a)))
        there += int(np.abs(d1).sum())
        undone += int(np.where((d1 > 0) != (d2 > 0), np.minimum(np.abs(d1), np.abs(d2)), 0).sum())
        a, b, d1 = b, c, d2
    near = [around(d) for d in D]
    out = []
    for i in range(n):
        d, j, k = D[i], (i + 1) % n, (i + 2) % n
        jump = d > 2.2 * np.maximum(near[i - 1], near[j]) + 6
        flash = (np.minimum(d, D[j]) > 2.2 * np.maximum(near[i - 1], near[k]) + 6) & (back[i] < 0.4 * d) & ~jump
        for kind, hit in (("jump", jump), ("flash", flash)):
            out += [(int(d[y, x]), i, int(x) * cell + cell // 2, int(y) * cell + cell // 2, kind) for y, x in np.argwhere(hit & (d >= limit))]
    out.sort(reverse=True)
    tot = [float(d.mean()) for d in D]
    mid = sorted(tot)[n // 2] or 1e-9
    print("  smoothness: biggest step between frames %.2f x the usual one, loop seam %.2f x, glitter %.1f%%, %d sudden change%s"
          % (max(tot) / mid, tot[-1] / mid, 100 * undone / max(1, there), len(out), "" if len(out) == 1 else "s"))
    for v, i, x, y, kind in out[:show]:
        print("    %s, frame %d -> %d at pixel (%d, %d), strength %d" % (kind, i, (i + 1) % n, x, y, v))
    return out


if __name__ == "__main__":                               # python3 gif.py <file.gif> ...: only the report
    import sys
    for f in sys.argv[1:]:
        print(f)
        smoothness(read(f))
