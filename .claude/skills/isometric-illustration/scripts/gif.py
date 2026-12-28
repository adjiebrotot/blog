"""Render a looping scene as a GIF or an H.264 MP4 per theme.

All samples share a fixed view. Each frame integrates a short exposure of
real scene poses, including across the loop seam. Only the final RGB film
is kept in shared memory, one theme at a time. GIF uses one palette for the
loop, screen-locked dithering and transparent delta rectangles. MP4 uses
FFmpeg's inter-frame compression and keeps the full range of shades.

Run python3 gif.py <file.gif> to check a loop again.
"""
import io, mmap, multiprocessing, os, shutil, struct, subprocess, zlib

import numpy as np
from PIL import Image

TOL = 5                 # a change of colour smaller than this (of 255) is not worth a new pixel
NEAR = 9                # only palette entries this close are mixed: further apart the dots would show
_JOB = {}               # what the worker processes share


def _phases(i, frames, samples):
    """Midpoints across a half-frame shutter, centred on the requested instant."""
    return [((i + 0.5 * ((k + 0.5) / samples - 0.5)) / frames) % 1 for k in range(samples)]


def _geometry(t):
    import iso, smooth
    j = _JOB
    sc = iso.Scene(**j["kw"])
    with smooth.motion_precision():
        j["build"](sc, t)
        out = {}
        for th in j["themes"]:
            body, view = sc._render(th)
            # The camera bounds are unknown until all poses have been built.
            # Keep their paths compressed between the geometry and raster passes.
            out[th] = (zlib.compress(body.encode(), 1), sc._style(th))
    return out, view


def _raster(i):
    import iso
    j = _JOB
    th, n = j["theme"], j["samples"]
    total = np.zeros_like(j["film"][i], dtype=np.uint16)
    for k in range(i * n, (i + 1) * n):
        body, style = j["bodies"][k][th]
        svg = iso._wrap(zlib.decompress(body).decode(), j["view"], th, j["title"], "", False, style)
        total += np.asarray(iso.rasterize(svg, iso.PALETTES[th]["_bg"], j["size"]))
    j["film"][i] = (total + n // 2) // n


def _map(fn, items):
    """Limit simultaneous supersampled canvases on many-core machines."""
    n = min(len(items), os.cpu_count() or 1, 8)
    if n < 2 or "fork" not in multiprocessing.get_all_start_methods():
        return [fn(i) for i in items]
    with multiprocessing.get_context("fork").Pool(n) as pool:
        return pool.map(fn, items, chunksize=max(1, len(items) // (n * 8)))


def read(path, out=None):
    """Decode the frames readers actually see, optionally reusing the film buffer."""
    with Image.open(path) as im:
        if out is None:
            out = np.empty((im.n_frames, im.height, im.width, 3), dtype=np.uint8)
        for i in range(im.n_frames):
            im.seek(i)
            out[i] = np.asarray(im.convert("RGB"))
    return out


def has_mp4_encoder():
    """Check before spending time building the scenes."""
    if not shutil.which("ffmpeg"):
        return False
    encoders = subprocess.run(["ffmpeg", "-v", "error", "-encoders"], stdout=subprocess.PIPE)
    return encoders.returncode == 0 and b"libx264" in encoders.stdout.split()


def _mp4(film, path, fps):
    """Feed RGB directly to FFmpeg without intermediate files or a second film."""
    _, h, w, _ = film.shape
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (w, h), "-framerate", str(fps), "-i", "-", "-an",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "slow", "-crf", "15",
           "-movflags", "+faststart", path]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in film:
            proc.stdin.write(frame)
        proc.stdin.close()
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, cmd)


def _read_mp4(path, film):
    """Check the decoded output at its original cadence, reusing the RGB buffer."""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for frame in film:
            if proc.stdout.readinto(frame) != frame.nbytes:
                raise ValueError("Incomplete video frame in %s" % path)
        if proc.stdout.read(1):
            raise ValueError("Extra video frames in %s" % path)
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode, cmd)


def write_gif(build_t, name, outdir, frames=200, fps=50, title="", scale=2.0, width=1000, colors=255, themes=("dark", "light"),
              report=True, **scene_kw):
    """Compatibility entry point for a GIF pair."""
    paths, _ = write_animation(build_t, name, outdir, frames=frames, fps=fps, title=title, scale=scale, width=width,
                               colors=colors, themes=themes, report=report, formats=("gif",), **scene_kw)
    return paths


def write_animation(build_t, name, outdir, frames=200, fps=50, title="", scale=2.0, width=1000, colors=255,
                    themes=("dark", "light"), report=True, samples=2, formats=("gif",), **scene_kw):
    """Return (paths, view) for the requested formats, sharing geometry and samples.
    A GIF clock ticks in centiseconds. Resample the phase count when necessary
    to keep the intended duration instead of playing the scene faster or slower.
    """
    if frames < 1 or fps <= 0 or width < 2 or scale <= 0 or not 1 <= samples <= 16:
        raise ValueError("Need positive frames, fps and scale, width >= 2 and 1..16 samples")
    if not themes:
        raise ValueError("Choose at least one theme")
    if not formats or set(formats) - {"mp4", "gif"}:
        raise ValueError("Choose gif, mp4 or both")
    if "mp4" in formats and not has_mp4_encoder():
        raise RuntimeError("MP4 needs ffmpeg with libx264 on PATH")
    if "gif" in formats:
        if not 2 <= colors <= 255:
            raise ValueError("GIF needs 2..255 colours plus transparency")
        delay = max(2, round(100 / fps))
        if abs(delay - 100 / fps) > 0.01:
            frames = max(1, round(frames * 100 / (delay * fps)))
            print("  %g fps cannot play evenly in GIF. Sampling the loop at %.3g fps." % (fps, 100 / delay))
            fps = 100 / delay
    os.makedirs(outdir, exist_ok=True)
    scene_kw.setdefault("snap", None)     # a moving model or box must never stick to the placement grid
    _JOB.update(build=build_t, kw=scene_kw, themes=themes, title=title or name, samples=samples)
    try:
        phases = [t for i in range(frames) for t in _phases(i, frames, samples)]
        print("  Building %d frames with %d samples per frame" % (frames, samples), flush=True)
        bodies, views = zip(*_map(_geometry, phases))
        x, y = min(v[0] for v in views), min(v[1] for v in views)
        view = (x, y, max(v[0] + v[2] for v in views) - x, max(v[1] + v[3] for v in views) - y)
        scale = min(scale, width / view[2])
        w, h = (max(1, round(d * scale)) for d in view[2:])
        if "mp4" in formats:              # H.264 4:2:0 needs even dimensions
            w, h = max(2, w - w % 2), max(2, h + h % 2)
        room = mmap.mmap(-1, frames * h * w * 3)
        film = np.frombuffer(room, np.uint8).reshape(frames, h, w, 3)
        _JOB.update(bodies=bodies, view=view, size=(w, h), film=film)
        paths = []
        for th in themes:
            print("  Rendering %s animation" % th, flush=True)
            _JOB["theme"] = th
            _map(_raster, range(frames))
            # Finish both encodes before the decoders overwrite the shared buffer.
            files = {fmt: os.path.join(outdir, "%s-%s.%s" % (name, th, fmt)) for fmt in formats}
            if "mp4" in files:
                _mp4(film, files["mp4"], fps)
            if "gif" in files:
                _encode(film, files["gif"], delay, colors)
            for fmt, fp in files.items():
                print("%s: %d x %d, %d frames, %.3g fps, %.2f s, %d KB" %
                      (fp, w, h, frames, fps, frames / fps, os.path.getsize(fp) // 1024))
                if report:
                    if fmt == "gif":
                        read(fp, film)
                    else:
                        _read_mp4(fp, film)
                    smoothness(film)
                paths.append(fp)
        return paths, view
    finally:
        _JOB.clear()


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
    # Count only colours in the film, avoiding a 128 MiB histogram per sample.
    ks = np.flatnonzero(seen)
    del seen
    n = np.zeros(len(ks), np.float64)
    for f in film[::max(1, len(film) // 12)]:
        v = f.astype(np.int16)
        d = np.zeros(v.shape[:2], np.int16)              # the largest step to a pixel next to it
        for ax in (0, 1):
            e = np.abs(np.diff(v, axis=ax)).max(2)
            lo, hi = (np.s_[:-1], np.s_[1:]) if ax == 0 else (np.s_[:, :-1], np.s_[:, 1:])
            d[lo] = np.maximum(d[lo], e)
            d[hi] = np.maximum(d[hi], e)
        idx = np.searchsorted(ks, _key(f).ravel())
        n += np.bincount(idx, np.where(d < 10, 1.0, 0.08).ravel(), minlength=len(ks))
    return ks, n + 0.01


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
    fix = fk[np.argsort(-fn)[:min(colors, 8)]]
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
    cell = min(cell, h, w)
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
