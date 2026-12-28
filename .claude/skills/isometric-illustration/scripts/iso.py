"""
iso.py - the engine of the blog's isometric illustrations (v5).
Used through render.py; see ../SKILL.md.

A scene is plain Python calling primitives on a Scene; Scene.svg(theme)
renders it once per theme from the same geometry, so the dark and light
files are always the same drawing.

GRID FIRST. Every scene lives on one isometric lattice:
  +x runs to the lower-right on screen, +y to the lower-left, +z up.
  1 unit = one grid cell (about knee height of a character).
  still box / tile / poly coordinates snap to the sub-grid (default 1/20 unit,
  so decimal measures like 0.6 or 1.35 stay exact),
  animations keep fractional coordinates. Scene.svg(..., grid_overlay=True)
  draws the lattice over the art (write_pair saves <name>-gridcheck.png).

LAYERING. Every primitive is its own sortable unit, so a person's arm,
a bench leg and a pylon member each find their own place. For every pair of
units whose drawings overlap on screen the renderer decides who is in front:
  1. if their 3D bounding boxes are separated on x, y or z, the one that ends
     first is behind (exact for any shapes, not only boxes);
  2. otherwise it compares the real geometry: it intersects their projected
     faces and, at the middle of each overlap, compares the depth (x+y+z) of
     the two surfaces. The larger depth is nearer to the viewer.
The pairs become a graph that is topologically sorted. This is exact for
any units that do not interpenetrate, including diagonal lines, wires,
roofs, cylinders and people standing next to each other. Rules for authors:
  * Parts that touch are fine. Parts that pass through each other are a
    modelling error: Scene.check() (run by write_pair) lists them.
  * s.group() still bundles parts into ONE unit painted in written order.
    Use it only for small props whose parts really interpenetrate.
  * Details stick to the face they are drawn on, so they layer with it.

SMOOTH SHAPES (smooth.py). Curved outlines are fitted Bezier curves, so they
stay smooth at any zoom. Scene.solid() lofts a curved body through a few
rings: it is sorted patch by patch but drawn as ONE shape with one gradient
fitted to its surface, which is also what keeps the files small. A solid that
something passes through the middle of is drawn whole first and then shown
again, clipped, for the patches in front. Scene.layer() settles thin shells
the depth test cannot tell apart. Scene.tube() draws rounded, tapered
segments (limbs, hoses), Scene.drum() round bodies on an axis (wheels, pots).

PEOPLE (people.py) are tubes, solids and paint in one soft outline group: ink
on the outer silhouette, a thin shade line where a part passes in front of
another, nothing where parts meet at the same depth. The sorter keeps a figure
together, so its ink is one wide stroke painted first, behind all its parts:
it cannot break up or flicker when they move. The thin lines grow with the
depth between two parts instead of switching on and off.

TWO PASSES. The scene is sorted and its paths are built once; each theme only
fills in the colours. gif.py uses the same two passes for every frame, and
motion.py holds what moves (a walk whose feet stay put, breathing, rain).

OBJECTS. Build each thing once in its own space (a function model(m, ...),
front facing +x, details on every side, anchors for people and cables) and
place it: s.place(model, x, y, z, rot=0|90|180|270, mirror, scale). The
object is a group for building and arranging only; its parts still sort one
by one. models.py holds the library; sheet.py draws objects alone.
"""
import math, heapq, os, sys
from contextlib import contextmanager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smooth  # noqa: E402
from smooth import W_R, W_L, W_T  # noqa: E402

C30 = math.cos(math.radians(30))
EPS = 1e-6
AREA_EPS = 2e-4      # unit^2: overlaps smaller than this are touching, not covering
DTOL = 1e-4          # depth tolerance: closer than this is coplanar (author order wins)
_SIDE_W = {"r": W_R, "l": W_L, "t": W_T}
_FIT_LIGHT = (0.80, 0.97, 1.10, 0.94, 0.75, 0.69)     # the light a solid's gradient is fitted to (either theme's is close)
_PARTIAL = 60                                         # how long (in units drawn) a solid waits until it can be painted whole
_FRONT = {(0, False), (3, False), (3, True)}          # the patches of a horizontal rounded ring that face forward
_RIM = 1.7                                            # a figure's ink is drawn this many strokes wide; its parts cover the inner half
_SOFT = 0.8                                           # people are shaded a little more softly than objects

# ── Palettes (roles from light.css / dark.css) ───────────────────────────
PALETTES = {
    "light": {
        "_bg": "#F0F4FF", "_ink": "#14203A", "_ink_op": 0.9, "_face": "#14203A",
        "_shadow": "#14203A", "_shadow_op": 0.10, "_grid": "#C8D4E8",
        "_shade": (1.10, 0.97, 0.80),          # top, left, right
        "ground": "#E3EAF7", "floor": "#FFFFFF", "wall": "#FFFFFF", "panel": "#DCE3F0",
        "paper": "#FFFFFF", "concrete": "#D3DBE8", "gravel": "#C9D2E1", "road": "#9AA6BA",
        "brand": "#0052CC", "blue": "#3A71C8", "sky": "#5A91E8", "pale": "#BFD5F7",
        "gold": "#F2B24C", "amber": "#B45309", "teal": "#4A9E87", "green": "#8CC9A4",
        "leaf": "#4F9E6E", "coral": "#E66A6A", "red": "#E63939", "rose": "#C46A7E",
        "purple": "#9B59B6", "metal": "#AEB9CC", "steel": "#6E7C8E", "glass": "#CFE0FA",
        "navy": "#14203A", "white": "#FFFFFF", "wood": "#C98A4B", "shirt": "#F4F7FD",
        "denim": "#4A6FA5", "khaki": "#C9B48A", "maroon": "#8E3B46", "olive": "#7D8B4E",
        "skin1": "#F6C9A0", "skin2": "#D9A274", "skin3": "#A8714A", "skin4": "#7A4E33",
        "hair1": "#3A2A22", "hair2": "#7A4A2A", "hair3": "#2B3550", "hair4": "#E39B4A",
        "hair5": "#B9B9C4", "shoe": "#3C4A63", "pants": "#2E3D5C",
        "light_on": "#FFD28C", "wire": "#14203A", "blush": "#F29C9C", "screen": "#9CC2F5",
        "eyewhite": "#FFFFFF", "iris": "#5B3A24", "lip": "#C9776C", "mouth": "#6B2A2E",
    },
    "dark": {
        "_bg": "#0F1728", "_ink": "#060A14", "_ink_op": 0.9, "_face": "#0B1220",
        "_shadow": "#000000", "_shadow_op": 0.35, "_grid": "#2C3A52",
        "_shade": (1.18, 1.0, 0.78),
        "ground": "#162033", "floor": "#1C2942", "wall": "#2A3A5A", "panel": "#2C3A52",
        "paper": "#B8C6DE", "concrete": "#2A3954", "gravel": "#24314A", "road": "#111A2C",
        "brand": "#2D67C7", "blue": "#2F5FA8", "sky": "#4A7BC8", "pale": "#36507E",
        "gold": "#E0A94F", "amber": "#B7712A", "teal": "#3E8A76", "green": "#3F7A5F",
        "leaf": "#2F6B4C", "coral": "#C85F5F", "red": "#C6382F", "rose": "#A85F72",
        "purple": "#7E4C99", "metal": "#4F5F7A", "steel": "#3A4760", "glass": "#4A6A9E",
        "navy": "#2B3A5C", "white": "#3A4B6B", "wood": "#8A5A30", "shirt": "#9FB0CC",
        "denim": "#36507E", "khaki": "#8F7F5E", "maroon": "#6E2E38", "olive": "#5A6638",
        "skin1": "#E8B98F", "skin2": "#C48E62", "skin3": "#93613E", "skin4": "#6B4430",
        "hair1": "#2A1E18", "hair2": "#6A3F24", "hair3": "#1E2740", "hair4": "#C9843C",
        "hair5": "#8E93A3", "shoe": "#0B1220", "pants": "#22304D",
        "light_on": "#FFD28C", "wire": "#8DA2C4", "blush": "#C46A6A", "screen": "#7FA6E0",
        "eyewhite": "#DCE3EE", "iris": "#4A2E1C", "lip": "#A65E56", "mouth": "#4A1C20",
    },
}


def _hex(c):
    c = c.lstrip("#"); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, k):
    r, g, b = _hex(c)
    if k >= 1:
        t = k - 1; r, g, b = (v + (255 - v) * t for v in (r, g, b))
    else:
        r, g, b = (v * k for v in (r, g, b))
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in (r, g, b))


# ── projection and depth geometry (unit-free screen coordinates) ─────────
def _S(x, y, z):
    """World point -> screen point at unit 1 (y grows downwards)."""
    return ((x - y) * C30, (x + y) * 0.5 - z)


def _area2(poly):
    s = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return s


def _hull(pts):
    pts = sorted(set((round(x, 9), round(y, 9)) for x, y in pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _bbox2(poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


class _Facet:
    """A convex screen polygon with a depth function. kind 'p': planar (depth
    is affine in screen x, y); kind 's': a line segment of some half width."""
    __slots__ = ("kind", "poly", "bb", "k")

    def depth(self, x, y):
        if self.kind == "p":
            a, b, c = self.k
            return a * x + b * y + c
        ax, ay, dx, dy, l2, d0, d1 = self.k
        t = ((x - ax) * dx + (y - ay) * dy) / l2 if l2 > 0 else 0.0
        t = 0.0 if t < 0 else 1.0 if t > 1 else t
        return d0 + t * (d1 - d0)


def _plane_facet(pts3):
    proj = [_S(*p) for p in pts3]
    dep = [p[0] + p[1] + p[2] for p in pts3]
    if abs(_area2(proj)) < 1e-7:
        return None                                  # edge-on: covers nothing
    best, tri = 0.0, None
    n = len(proj)
    for i in range(1, n - 1):                        # best-conditioned triangle
        (x0, y0), (x1, y1), (x2, y2) = proj[0], proj[i], proj[i + 1]
        a = abs((x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0))
        if a > best:
            best, tri = a, (0, i, i + 1)
    i, j, k = tri
    (x0, y0), (x1, y1), (x2, y2) = proj[i], proj[j], proj[k]
    d0, d1, d2 = dep[i], dep[j], dep[k]
    e1 = (x1 - x0, y1 - y0, d1 - d0); e2 = (x2 - x0, y2 - y0, d2 - d0)
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    a, b = -nx / nz, -ny / nz
    f = _Facet(); f.kind = "p"; f.k = (a, b, d0 - a * x0 - b * y0)
    f.poly = _hull(proj); f.bb = _bbox2(f.poly)
    if len(f.poly) < 3:
        return None
    return f


def _seg_facet(p, q, hw):
    (ax, ay), (bx, by) = _S(*p), _S(*q)
    d0, d1 = sum(p), sum(q)
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    f = _Facet(); f.kind = "s"
    if L < 1e-9:
        f.k = (ax, ay, 0.0, 0.0, 0.0, d0, d0)
        f.poly = [(ax - hw, ay - hw), (ax + hw, ay - hw), (ax + hw, ay + hw), (ax - hw, ay + hw)]
    else:
        nx, ny = -dy / L * hw, dx / L * hw
        tx, ty = dx / L * hw * 0.5, dy / L * hw * 0.5
        f.k = (ax, ay, dx, dy, L * L, d0, d1)
        f.poly = _hull([(ax + nx - tx, ay + ny - ty), (bx + nx + tx, by + ny + ty),
                        (bx - nx + tx, by - ny + ty), (ax - nx - tx, ay - ny - ty)])
    f.bb = _bbox2(f.poly)
    return f


def _unit3(v):
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / n, v[1] / n, v[2] / n) if n > 1e-12 else (0.0, 0.0, 1.0)


def _perp_basis(d):
    a = (1.0, 0.0, 0.0) if abs(d[0]) < 0.9 else (0.0, 1.0, 0.0)
    e1 = _unit3((d[1] * a[2] - d[2] * a[1], d[2] * a[0] - d[0] * a[2], d[0] * a[1] - d[1] * a[0]))
    e2 = (d[1] * e1[2] - d[2] * e1[1], d[2] * e1[0] - d[0] * e1[2], d[0] * e1[1] - d[1] * e1[0])
    return e1, e2


def _tube_end(P, r, Q, e, n=16):
    """Screen points (unit 1) of one end of a tube segment: the sphere's
    outline, or the rim of a flat end facing away from Q."""
    if e == "r" or (abs(P[0] - Q[0]) + abs(P[1] - Q[1]) + abs(P[2] - Q[2])) < 1e-9:
        cx, cy = _S(*P)
        R = r * 1.2247449
        return [(cx + R * math.cos(2 * math.pi * i / n), cy + R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    d = _unit3((P[0] - Q[0], P[1] - Q[1], P[2] - Q[2]))
    e1, e2 = _perp_basis(d)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t) * r, math.sin(t) * r
        out.append(_S(P[0] + c * e1[0] + s * e2[0], P[1] + c * e1[1] + s * e2[1], P[2] + c * e1[2] + s * e2[2]))
    return out


def _tube_facet(sg):
    A, ra, B, rb, mat, ea, eb = sg[:7]
    f = _Facet(); f.kind = "t"
    f.poly = _hull(_tube_end(A, ra, B, ea) + _tube_end(B, rb, A, eb))
    f.bb = _bbox2(f.poly)
    (ax, ay), (bx, by) = _S(*A), _S(*B)
    dx, dy = bx - ax, by - ay
    bias = 0.8 * max(ra, rb)
    f.k = (ax, ay, dx, dy, dx * dx + dy * dy, sum(A) + bias, sum(B) + bias)
    return f


def _circle(x, y, r):
    n = smooth._n
    r = max(round(r, smooth.PLACES), 10.0 ** -smooth.PLACES)     # a rounded radius, so the two halves span exactly 2 r
    return "M%sa%s %s 0 1 0 %s 0 %s %s 0 1 0 %s 0Z" % (smooth._join([n(x - r), n(y)]), n(r), n(r), n(2 * r), n(r), n(r), n(-2 * r))


def _capsule(ax, ay, ra, bx, by, rb):
    """The path round two circles: a rounded, tapered limb segment."""
    d = math.hypot(bx - ax, by - ay)
    if d <= abs(ra - rb) + 0.02:
        return _circle(ax, ay, ra) if ra >= rb else _circle(bx, by, rb)
    n = smooth._n
    t = math.atan2(by - ay, bx - ax); g = math.acos((ra - rb) / d)
    P = lambda x, y, r, a: (x + r * math.cos(a), y + r * math.sin(a))
    a0, a1 = P(ax, ay, ra, t + g), P(ax, ay, ra, t - g)
    b0, b1 = P(bx, by, rb, t + g), P(bx, by, rb, t - g)
    start = [n(v) for v in a0]
    out = "M" + smooth._join(start)
    x, y = map(float, start)
    # each end in two arcs: one arc of about half a circle would lean on the last decimal of its radius
    for r, p in ((ra, P(ax, ay, ra, t + math.pi)), (ra, a1), (None, b1), (rb, P(bx, by, rb, t)), (rb, b0)):
        dx, dy = n(p[0] - x), n(p[1] - y)
        out += "l" + smooth._join([dx, dy]) if r is None else "a%s %s 0 0 1 %s" % (n(r), n(r), smooth._join([dx, dy]))
        x += float(dx); y += float(dy)
    return out + "Z"


def _dashes(q, pat):
    """A polyline cut into dashes of the given lengths (on, off, on, ...)."""
    pat = pat * 2 if len(pat) % 2 else pat
    out, k, left, cur = [], 0, pat[0], [q[0]]
    for a, b in zip(q, q[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        at = 0.0
        while L - at > left:
            at += left
            p = (a[0] + (b[0] - a[0]) * at / L, a[1] + (b[1] - a[1]) * at / L)
            if k % 2 == 0:
                out.append(smooth.straight(cur + [p], False))
            cur = [p]
            k += 1; left = pat[k % len(pat)]
        left -= L - at
        cur.append(b)
    if k % 2 == 0 and len(cur) > 1:
        out.append(smooth.straight(cur, False))
    return "".join(out)


def _stitch(runs, gap=3.2):
    """Joins line pieces (strength, material, points, closed) that end where
    another of the same colour begins, so a limb has one unbroken line."""
    out = [r for r in runs if r[3]]
    runs = [r for r in runs if not r[3]]
    while runs:
        c, m, pts, _ = runs.pop(0)
        pts = list(pts)
        while True:
            e = pts[-1]
            best = min(((math.dist(e, r[2][0]), i) for i, r in enumerate(runs) if r[1] == m), default=(gap, -1))
            home = math.dist(e, pts[0])
            if len(pts) > 3 and home <= best[0] and home < gap:
                out.append((c, m, pts, True)); break
            if best[0] >= gap:
                s = pts[0]
                back = min(((math.dist(s, r[2][-1]), i) for i, r in enumerate(runs) if r[1] == m), default=(gap, -1))
                if back[0] < gap:
                    q = runs.pop(back[1]); pts = _meet(list(q[2]), pts); c = max(c, q[0]); continue
                out.append((c, m, pts, False)); break
            q = runs.pop(best[1]); pts = _meet(pts, list(q[2])); c = max(c, q[0])
    return out


def _meet(a, b):
    """Two polylines joined where they come closest near their ends."""
    k = min(4, len(a)); l = min(4, len(b))
    d, i, j = min((math.dist(a[-1 - i], b[j]), i, j) for i in range(k) for j in range(l))
    return a[:len(a) - i] + (b[j + 1:] if d < 1.0 else b[j:])


def _loop_spline(q, sub=6):
    """A closed curve through the points, as a dense polyline."""
    n, out = len(q), []
    for i in range(n):
        o, p, r, s = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
        for j in range(sub):
            t = j / sub
            out.append(tuple(0.5 * (2 * p[c] + (r[c] - o[c]) * t + (2 * o[c] - 5 * p[c] + 4 * r[c] - s[c]) * t * t
                                    + (3 * p[c] - o[c] - 3 * r[c] + s[c]) * t ** 3) for c in (0, 1)))
    return out


def _patch_facet(sd, ids):
    """What a patch of a curved solid counts as when sorting: the hull of its
    drawing with the plane that best fits its depth."""
    pts = [sd.S[i] for i in ids]
    h = smooth.hull(pts)
    if len(h) < 3 or smooth.area2(h) < 1e-7:
        return None
    n = len(pts)
    ds = [sd.D[i] for i in ids]
    mx = sum(p[0] for p in pts) / n; my = sum(p[1] for p in pts) / n; md = sum(ds) / n
    xx = yy = xy = xd = yd = 0.0
    for (x, y), d in zip(pts, ds):
        x -= mx; y -= my; d -= md
        xx += x * x; yy += y * y; xy += x * y; xd += x * d; yd += y * d
    det = xx * yy - xy * xy
    a, b = ((xd * yy - yd * xy) / det, (yd * xx - xd * xy) / det) if det > 1e-9 * (xx + yy) ** 2 + 1e-16 else (0.0, 0.0)
    f = _Facet(); f.kind = "p"; f.k = (a, b, md - a * mx - b * my)
    f.poly = h; f.bb = _bbox2(h)
    return f


def _clip(subject, clipper):
    """Sutherland-Hodgman: subject polygon clipped by a convex CCW clipper."""
    out = subject
    n = len(clipper)
    for i in range(n):
        if not out:
            break
        px, py = clipper[i]; qx, qy = clipper[(i + 1) % n]
        ex, ey = qx - px, qy - py
        inp, out = out, []
        m = len(inp)
        sx, sy = inp[-1]
        s_in = ex * (sy - py) - ey * (sx - px) >= 0
        for j in range(m):
            cx, cy = inp[j]
            c_in = ex * (cy - py) - ey * (cx - px) >= 0
            if c_in != s_in:
                dx, dy = cx - sx, cy - sy
                den = ex * dy - ey * dx
                if den != 0:
                    t = (ey * (sx - px) - ex * (sy - py)) / den
                    out.append((sx + t * dx, sy + t * dy))
            if c_in:
                out.append((cx, cy))
            sx, sy, s_in = cx, cy, c_in
    return out


def _centroid(poly):
    a = cx = cy = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % n]
        c = x0 * y1 - x1 * y0
        a += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
    if abs(a) < 1e-12:
        return 0.0, 0.0, 0.0
    return cx / (3 * a), cy / (3 * a), abs(a) / 2


def _compare(A, B, early=False):
    """Area-weighted vote over every pair of overlapping facets.
    Returns None if the two never cover each other, else a number:
    > 0 when A is in front of B, < 0 when behind, 0 when coplanar.
    early=True returns 0 at the first real overlap (overlap test only)."""
    vote, seen = 0.0, False
    for fa in A.facets:
        ab = fa.bb
        for fb in B.facets:
            bb = fb.bb
            if ab[2] <= bb[0] or bb[2] <= ab[0] or ab[3] <= bb[1] or bb[3] <= ab[1]:
                continue
            if fa.kind == "s" and fb.kind == "s":
                # two lines cover each other only where they cross; lines that
                # merely meet at a joint (a lattice node, a wire on a peg) don't
                ax, ay, dx, dy, _, _, _ = fa.k
                bx, by, ex, ey, _, _, _ = fb.k
                den = dx * ey - dy * ex
                if abs(den) > 1e-12:
                    t = ((bx - ax) * ey - (by - ay) * ex) / den
                    u = ((bx - ax) * dy - (by - ay) * dx) / den
                    if not (0.03 < t < 0.97 and 0.03 < u < 0.97):
                        continue
                    cx, cy = ax + t * dx, ay + t * dy
                    if early:
                        return 0.0
                    seen = True
                    d = fa.depth(cx, cy) - fb.depth(cx, cy)
                    w = 1e-3
                    vote += w if d > DTOL else -w if d < -DTOL else 0.0
                    continue
            inter = _clip(fa.poly, fb.poly)
            if len(inter) < 3:
                continue
            cx, cy, ar = _centroid(inter)
            if ar < AREA_EPS:
                continue
            if early:
                return 0.0
            seen = True
            d = fa.depth(cx, cy) - fb.depth(cx, cy)
            if d > DTOL:
                vote += ar
            elif d < -DTOL:
                vote -= ar
    return vote if seen else None


def _behind(a, b):
    """-1 if box a is behind b, 1 if in front, 0 if not separable."""
    for k in (0, 2, 4):
        ab = a[k + 1] <= b[k] + EPS
        ba = b[k + 1] <= a[k] + EPS
        if ab and not ba:
            return -1
        if ba and not ab:
            return 1
    return 0


def _components(nx):
    """Strongly connected components of a graph given as successor sets (what
    can't be told apart as a whole): the component number of each node."""
    n = len(nx)
    num, low, comp, stack, on = [0] * n, [0] * n, [-1] * n, [], [False] * n
    k = c = 0
    for s in range(n):
        if num[s]:
            continue
        k += 1
        num[s] = low[s] = k; stack.append(s); on[s] = True
        work = [(s, iter(sorted(nx[s])))]
        while work:
            v, it = work[-1]
            w = next(it, None)
            if w is None:
                work.pop()
                if work:
                    p = work[-1][0]
                    low[p] = min(low[p], low[v])
                if low[v] == num[v]:
                    while True:
                        w = stack.pop(); on[w] = False; comp[w] = c
                        if w == v:
                            break
                    c += 1
            elif not num[w]:
                k += 1
                num[w] = low[w] = k; stack.append(w); on[w] = True
                work.append((w, iter(sorted(nx[w]))))
            elif on[w]:
                low[v] = min(low[v], num[w])
    return comp


def _hex_overlap(a, b):
    """Do the screen hexagons of two 3D boxes overlap (Lebron's test)?"""
    for (i0, i1, j0, j1) in ((0, 1, 2, 3), (0, 1, 4, 5), (2, 3, 4, 5)):
        lo_a, hi_a = a[i0] - a[j1], a[i1] - a[j0]
        lo_b, hi_b = b[i0] - b[j1], b[i1] - b[j0]
        if hi_a <= lo_b + EPS or hi_b <= lo_a + EPS:
            return False
    return True


class _Item:
    __slots__ = ("kind", "data", "marks", "atom", "tag", "box", "bb", "local", "T", "ol", "tf", "rid")

    def __init__(self, kind, data, tag):
        self.kind, self.data, self.marks, self.atom, self.tag, self.box = kind, data, [], None, tag, None
        self.bb, self.local, self.T, self.ol, self.tf, self.rid = None, None, None, None, None, 0


class _Atom:
    __slots__ = ("items", "bb", "facets", "seq", "boxlike", "sbb", "loose")

    def __init__(self, seq, boxlike):
        self.items, self.facets, self.seq, self.boxlike = [], [], seq, boxlike
        self.bb = [1e18, -1e18, 1e18, -1e18, 1e18, -1e18]
        self.sbb, self.loose = None, False


# ── objects: transforms, the drawing view a model gets, instances ────────
_LEGACY_AXES = {"r": ((0, 1, 0), (0, 0, 1)), "l": ((1, 0, 0), (0, 0, 1)), "t": ((1, 0, 0), (0, 1, 0))}
FACE_NORMALS = {"front": (1, 0, 0), "back": (-1, 0, 0), "left": (0, 1, 0), "right": (0, -1, 0), "top": (0, 0, 1),
                "+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1)}
_VISIBLE = {(1, 0, 0): "r", (0, 1, 0): "l", (0, 0, 1): "t"}
_DIR_FACING = {(1, 0): "r", (0, 1): "l", (-1, 0): "ul", (0, -1): "ur"}
_ROT = {0: ((1, 0), (0, 1)), 90: ((0, -1), (1, 0)), 180: ((-1, 0), (0, -1)), 270: ((0, 1), (-1, 0))}


def _face_frame(box, n):
    """Lower-left corner and (a, b) axes of a box face, as you look at it:
    a runs left to right (the +x face runs along -y, +y along +x, -x along
    +y, -y along -x), b runs up. The top runs a along +x, b along +y."""
    x, y, z, w, d, h = box
    if n == (1, 0, 0):
        return (x + w, y + d, z), (0, -1, 0), (0, 0, 1)
    if n == (0, 1, 0):
        return (x, y + d, z), (1, 0, 0), (0, 0, 1)
    if n == (-1, 0, 0):
        return (x, y, z), (0, 1, 0), (0, 0, 1)
    if n == (0, -1, 0):
        return (x + w, y, z), (-1, 0, 0), (0, 0, 1)
    return (x, y, z + h), (1, 0, 0), (0, 1, 0)


class _T:
    """Placement transform: mirror across x, turn by 90-degree steps, scale,
    then move. Boxes stay axis-aligned, so the sorter stays exact."""
    __slots__ = ("m", "k", "t")

    def __init__(self, m=((1, 0), (0, 1)), k=1.0, t=(0.0, 0.0, 0.0)):
        self.m, self.k, self.t = m, k, t

    @staticmethod
    def make(x, y, z, rot=0, mirror=False, k=1.0):
        if rot % 90:
            raise ValueError("rot must be a multiple of 90 (got %r)" % (rot,))
        (a, b), (c, d) = _ROT[rot % 360]
        if mirror:
            b, d = -b, -d
        return _T(((a, b), (c, d)), k, (x, y, z))

    def pt(self, x, y, z):
        (a, b), (c, d) = self.m
        tx, ty, tz = self.t
        k = self.k
        return (tx + k * (a * x + b * y), ty + k * (c * x + d * y), tz + k * z)

    def vec(self, x, y, z):
        (a, b), (c, d) = self.m
        k = self.k
        return (k * (a * x + b * y), k * (c * x + d * y), k * z)

    def dir(self, n):
        (a, b), (c, d) = self.m
        return (a * n[0] + b * n[1], c * n[0] + d * n[1], n[2])

    def then(self, child):
        (a, b), (c, d) = self.m
        (e, f), (g, h) = child.m
        return _T(((a * e + b * g, a * f + b * h), (c * e + d * g, c * f + d * h)), self.k * child.k, self.pt(*child.t))

    def box(self, x, y, z, w, d, h):
        p, q = self.pt(x, y, z), self.pt(x + w, y + d, z + h)
        return (min(p[0], q[0]), min(p[1], q[1]), p[2], abs(q[0] - p[0]), abs(q[1] - p[1]), q[2] - p[2])


class Anchor:
    """A spot a placed object offers: a seat, a place to stand, a cable peg.
    (x, y, z) in the scene, facing 'r', 'l', 'ul' or 'ur', meta from the model
    (seat=<seat height> for seats)."""
    __slots__ = ("x", "y", "z", "facing", "meta", "name")

    def __init__(self, x, y, z, facing, meta, name):
        self.x, self.y, self.z, self.facing, self.meta, self.name = x, y, z, facing, meta, name

    @property
    def p(self):
        return (self.x, self.y, self.z)

    def __repr__(self):
        return "Anchor(%s %.2f,%.2f,%.2f %s)" % (self.name, self.x, self.y, self.z, self.facing)


class Instance:
    """One placed object (or person): its name in the report and the plan,
    its anchors by name, and its bounding box in the scene."""
    def __init__(self, name, parent):
        self.name, self.parent, self.anchors, self.kind, self.facing = name, parent, {}, "object", None
        self.start, self.bb = 0, None

    def anchor(self, name, i=0):
        return self.anchors[name][i]

    def __repr__(self):
        return "Instance(%s)" % self.name


def _open(sc, base, parent):
    n = sc._names.get(base, 0) + 1
    sc._names[base] = n
    inst = Instance("%s#%d" % (base, n), parent)
    inst.start = len(sc._items)
    return inst


def _close(sc, inst):
    bbs = [it.bb for it in sc._items[inst.start:] if it.bb is not None and it.kind not in ("shadow", "shadowp")]
    if bbs:
        inst.bb = [min(b[0] for b in bbs), max(b[1] for b in bbs), min(b[2] for b in bbs),
                   max(b[3] for b in bbs), min(b[4] for b in bbs), max(b[5] for b in bbs)]
    sc.instances.append(inst)


def _build(sc, model, T, parent, name, kw):
    inst = _open(sc, name or getattr(model, "__name__", "object"), parent)
    with sc.tag(inst.name):
        model(View(sc, T, inst), **kw)
    _close(sc, inst)
    if parent is not None:                           # a part's anchors belong to the whole too
        for k, v in inst.anchors.items():
            parent.anchors.setdefault(k, []).extend(v)
    return inst


def _library():
    import importlib, os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    return importlib.import_module("models")


class View:
    """What a model draws on: the same drawing calls as a Scene, in the
    model's own coordinates. Created by Scene.place(); never made by hand."""

    def __init__(self, sc, T, inst):
        self.sc, self.T, self.inst = sc, T, inst
        self.u, self.snap = sc.u, None             # fine detail: models keep exact measures

    def sn(self, v):
        return self.sc.sn(v)

    @property
    def k(self):
        return self.T.k

    def _faces(self, faces):
        if faces is None or faces == "tlr":
            return "tlr"
        if isinstance(faces, str) and "," not in faces and set(faces) <= set("tlr"):
            toks = [{"t": "+z", "l": "+y", "r": "+x"}[c] for c in faces]
        else:
            toks = [t.strip() for t in (faces.split(",") if isinstance(faces, str) else faces)]
        out = ""
        for t in toks:
            side = _VISIBLE.get(self.T.dir(FACE_NORMALS[t]))
            if side and side not in out:
                out += side
        return out

    def box(self, x, y, z, w, d, h, mat, top=None, faces=None, opacity=1, snap=True):
        """faces: None for all, or names ('front,top', '+x,-y', ...)."""
        if snap and self.snap:
            x1, y1, z1 = self.sn(x + w), self.sn(y + d), self.sn(z + h)
            x, y, z = self.sn(x), self.sn(y), self.sn(z)
            w, d, h = max(x1 - x, self.snap), max(y1 - y, self.snap), max(z1 - z, 0)
        it = self.sc.box(*self.T.box(x, y, z, w, d, h), mat, top=top, faces=self._faces(faces), opacity=opacity, snap=False)
        it.local, it.T = (x, y, z, w, d, h), self.T
        return it

    def tile(self, x, y, z, w, d, mat, stroke=True, opacity=1, snap=True):
        if snap and self.snap:
            x1, y1 = self.sn(x + w), self.sn(y + d)
            x, y, z = self.sn(x), self.sn(y), self.sn(z)
            w, d = x1 - x, y1 - y
        X, Y, Z, W, D, _ = self.T.box(x, y, z, w, d, 0)
        it = self.sc.tile(X, Y, Z, W, D, mat, stroke=stroke, opacity=opacity, snap=False)
        it.local, it.T = (x, y, z, w, d, 0), self.T
        return it

    def shadow(self, x, y, w, d, z=0):
        X, Y, Z, W, D, _ = self.T.box(x, y, z, w, d, 0)
        return self.sc.shadow(X, Y, W, D, Z)

    def poly(self, pts, mat, stroke=True, opacity=1, snap=True, inside=None):
        if snap and self.snap:
            pts = [tuple(self.sn(c) for c in q) for q in pts]
        return self.sc.poly([self.T.pt(*q) for q in pts], mat, stroke=stroke, opacity=opacity, snap=False,
                            inside=self.T.pt(*inside) if inside is not None else None)

    def line(self, pts, mat="_ink", width=None, dash=None, opacity=1):
        return self.sc.line([self.T.pt(*q) for q in pts], mat, width, dash, opacity)

    def wire(self, a, b, sag=0.6, mat="wire", width=1.2, n=20):
        return self.sc.wire(self.T.pt(*a), self.T.pt(*b), sag * self.T.k, mat, width, n)

    def cylinder(self, x, y, z, r, h, mat, bands=(), n=None, cap=True):
        k = self.T.k
        X, Y, Z = self.T.pt(x, y, z)
        bands = tuple((self.T.pt(0, 0, b0)[2], self.T.pt(0, 0, b1)[2], m) for b0, b1, m in bands)
        return self.sc.cylinder(X, Y, Z, r * k, h * k, mat, bands=bands, cap=cap)

    def tower(self, x, y, z, r0, r1, h, mat, bands=(), n=None):
        k = self.T.k
        X, Y, Z = self.T.pt(x, y, z)
        bands = tuple((self.T.pt(0, 0, b0)[2], self.T.pt(0, 0, b1)[2], m) for b0, b1, m in bands)
        return self.sc.tower(X, Y, Z, r0 * k, r1 * k, h * k, mat, bands=bands)

    def drum(self, x, y, z, axis, prof, mat, top=None, bands=(), rings=(), spokes=None):
        """Scene.drum in the model's coordinates. Whichever end faces the
        viewer after the object is turned gets top, rings and spokes."""
        k = self.T.k
        v = self.T.dir({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis])
        i = next(j for j in range(3) if v[j])
        prof = [(s * k, r * k) for s, r in prof]
        bands = [(b0 * k, b1 * k, m) for b0, b1, m in bands]
        P = list(self.T.pt(x, y, z))
        if v[i] < 0:                                 # it now runs away from the viewer: build it from the other end
            L = prof[-1][0]
            P[i] -= L
            prof = [(L - s, r) for s, r in reversed(prof)]
            bands = [(L - b1, L - b0, m) for b0, b1, m in bands]
        return self.sc.drum(*P, "xyz"[i], prof, mat, top=top, bands=bands, rings=rings, spokes=spokes)

    def tube(self, segs):
        """Scene.tube in the model's coordinates: hoses, handles, balls, a
        crown of leaves (several balls in one call are one shape)."""
        k = self.T.k
        return self.sc.tube([(self.T.pt(*a), ra * k, self.T.pt(*b), rb * k) + tuple(rest) for a, ra, b, rb, *rest in segs])

    def solid(self, rings, mat, top=None, bottom=None, soft=True, sub=3, small=False):
        """Scene.solid in the model's coordinates."""
        return self.sc.solid(rings, mat, top=top, bottom=bottom, soft=soft, to_w=lambda p: self.T.pt(*p), sub=sub, small=small)

    def cloud(self, x, y, z, r, mat="white", opacity=0.95):
        return self.sc.cloud(*self.T.pt(x, y, z), r * self.T.k, mat, opacity)

    def mark(self, on, face, shapes):
        return self.sc.mark(on, face, shapes)

    def mark_disc(self, on, shapes):
        return self.sc.mark_disc(on, shapes)

    def paint(self, sd, face, shapes):
        return self.sc.paint(sd, face, shapes)

    def layer(self, sd, **kw):
        return self.sc.layer(sd, **kw)

    def shadow_poly(self, pts):
        return self.sc.shadow_poly([self.T.pt(*p) for p in pts])

    def face_mark(self, x, y, z, side, shapes, on=None):
        U, V = _LEGACY_AXES[side]
        n = {"r": (1, 0, 0), "l": (0, 1, 0), "t": (0, 0, 1)}[side]
        sw = _VISIBLE.get(self.T.dir(n))
        if sw is None:
            return
        self.sc._put_mark(self.T.pt(x, y, z), self.T.vec(*U), self.T.vec(*V), sw, shapes, on)

    def anchor(self, name, x, y, z=0, facing="+x", **meta):
        """Offer a spot: name, its point, which way someone there faces
        ('+x' front, '-x', '+y', '-y'), and meta (seat=<seat height>)."""
        X, Y, Z = self.T.pt(x, y, z)
        f = self.T.dir(FACE_NORMALS[facing])
        if "seat" in meta:
            meta["seat"] *= self.T.k
        a = Anchor(X, Y, Z, _DIR_FACING[(f[0], f[1])], meta, name)
        self.inst.anchors.setdefault(name, []).append(a)
        return a

    def place(self, model, x=0, y=0, z=0, rot=0, mirror=False, scale=1.0, name=None, **kw):
        return _build(self.sc, model, self.T.then(_T.make(x, y, z, rot, mirror, scale)), self.inst, name, kw)

    def person(self, x, y, z=0, facing="r", h=1.0, **kw):
        (fx, fy), (sx, sy) = FACINGS[facing]
        cx, cy = x + (fx * TW / 2 + sx * TD / 2) * h, y + (fy * TW / 2 + sy * TD / 2) * h
        X, Y, Z = self.T.pt(cx, cy, z)
        f = self.T.dir((fx, fy, 0))
        if kw.get("sit"):
            kw["sit"] *= self.T.k
        return self.sc.person_center(X, Y, Z, facing=_DIR_FACING[(f[0], f[1])], h=h * self.T.k, **kw)

    def group(self):
        return self.sc.group()

    def outline(self, key=None):
        return self.sc.outline(key)

    def new_outline(self, name="part"):
        return self.sc.new_outline(name)

    def tag(self, name):
        return self.sc.tag(self.inst.name + " " + name)


class Scene:
    def __init__(self, unit=28, stroke=None, snap=1 / 20, pad=16, background=False):
        self.u = unit
        self.stroke = stroke or max(0.9, min(1.8, 0.65 + unit / 60))
        self.snap, self.pad, self.background = snap, pad, background
        self.atoms, self._items, self._stack, self._seq, self._last = [], [], [], 0, None
        self._bb = None
        self._tag = None
        self._ol, self._olseq = None, 0                  # current outline group (see outline())
        self._softol = set()                             # outline groups with soft inner lines
        self._olw = {}                                   # outline group -> ink width factor
        self.stats = {}
        self._ops, self._uid, self._nclip = None, 0, 0
        self._rules = {}
        self.instances, self._names = [], {}

    def sn(self, v):
        return round(v / self.snap) * self.snap if self.snap else v

    def p(self, x, y, z=0):
        u = self.u
        q = ((x - y) * C30 * u, (x + y) * 0.5 * u - z * u)
        bb = self._bb
        if bb is not None:
            if q[0] < bb[0]: bb[0] = q[0]
            if q[1] < bb[1]: bb[1] = q[1]
            if q[0] > bb[2]: bb[2] = q[0]
            if q[1] > bb[3]: bb[3] = q[1]
        return q

    # ── sortable units ───────────────────────────────────────────────────
    def _emit(self, kind, data, bb, facets, boxlike=False):
        it = _Item(kind, data, self._tag)
        it.ol = self._ol
        if self._stack:
            atom = self._stack[-1]; atom.boxlike = False
        else:
            atom = _Atom(self._seq, boxlike); self._seq += 1
            self.atoms.append(atom)
        atom.items.append(it)
        atom.facets.extend(f for f in facets if f is not None)
        G = atom.bb
        G[0] = min(G[0], bb[0]); G[1] = max(G[1], bb[1]); G[2] = min(G[2], bb[2])
        G[3] = max(G[3], bb[3]); G[4] = min(G[4], bb[4]); G[5] = max(G[5], bb[5])
        it.atom = atom
        it.bb = bb
        self._items.append(it)
        self._last = it
        return it

    @contextmanager
    def group(self):
        """Bundle primitives into ONE sortable unit, painted in the order
        written. Only for small props whose parts interpenetrate; separate
        primitives layer better. Nested groups flatten into the outer one."""
        if self._stack:
            yield self._stack[-1]; return
        g = _Atom(self._seq, False); self._seq += 1
        self.atoms.append(g); self._stack.append(g)
        try:
            yield g
        finally:
            self._stack.pop()

    def new_outline(self, name="part"):
        """A key for an outline group, to reuse across several outline() blocks."""
        self._olseq += 1
        return "%s#%d" % (name, self._olseq)

    @contextmanager
    def outline(self, key=None, soft=False, width=None):
        """Parts made inside share ONE border: the ink line runs only round
        the outside of the whole (its silhouette, and where it meets other
        things), not along the seams where its own boxes meet. Use it for
        anything soft or continuous that is modelled from several boxes: a
        hijab, a head of hair, an arm, a tree's crown, a cushion. Pass the
        same key (new_outline()) to join parts made in different places."""
        key = key or self.new_outline()
        if soft:
            self._softol.add(key)
        if width is not None:
            self._olw[key] = width
        old, self._ol = self._ol, key
        try:
            yield key
        finally:
            self._ol = old

    @contextmanager
    def tag(self, name):
        """Label the primitives made inside, for Scene.check() messages."""
        old, self._tag = self._tag, name
        try:
            yield
        finally:
            self._tag = old

    # ── primitives ───────────────────────────────────────────────────────
    def box(self, x, y, z, w, d, h, mat, top=None, faces="tlr", opacity=1, snap=True):
        """Axis-aligned box. mat/top: palette name or '#hex'. Returns a handle
        that mark() and face_mark(on=...) accept."""
        faces = "tlr" if faces is None else faces
        if snap and self.snap:
            x1, y1, z1 = self.sn(x + w), self.sn(y + d), self.sn(z + h)
            x, y, z = self.sn(x), self.sn(y), self.sn(z)
            w, d, h = max(x1 - x, self.snap), max(y1 - y, self.snap), max(z1 - z, 0)
        fs = []
        if h > 0 and "l" in faces:
            fs.append(_plane_facet([(x, y + d, z), (x + w, y + d, z), (x + w, y + d, z + h), (x, y + d, z + h)]))
        if h > 0 and "r" in faces:
            fs.append(_plane_facet([(x + w, y, z), (x + w, y + d, z), (x + w, y + d, z + h), (x + w, y, z + h)]))
        if "t" in faces:
            fs.append(_plane_facet([(x, y, z + h), (x + w, y, z + h), (x + w, y + d, z + h), (x, y + d, z + h)]))
        it = self._emit("box", (x, y, z, w, d, h, mat, top, faces, opacity),
                        (x, x + w, y, y + d, z, z + h), fs, boxlike=True)
        it.box = (x, y, z, w, d, h, faces)
        it.local, it.T = (x, y, z, w, d, h), _T()
        return it

    def tile(self, x, y, z, w, d, mat, stroke=True, opacity=1, snap=True):
        """Flat horizontal quad (floors, rugs, road paint)."""
        if snap and self.snap:
            x1, y1 = self.sn(x + w), self.sn(y + d)
            x, y, z = self.sn(x), self.sn(y), self.sn(z)
            w, d = x1 - x, y1 - y
        f = _plane_facet([(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)])
        it = self._emit("tile", (x, y, z, w, d, mat, stroke, opacity), (x, x + w, y, y + d, z, z), [f], boxlike=True)
        it.box = (x, y, z, w, d, 0, "t")
        it.local, it.T = (x, y, z, w, d, 0), _T()
        return it

    def shadow(self, x, y, w, d, z=0):
        f = _plane_facet([(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)])
        return self._emit("shadow", (x, y, z, w, d), (x, x + w, y, y + d, z, z), [f], boxlike=True)

    def poly(self, pts, mat, stroke=True, opacity=1, snap=True, inside=None):
        """Any planar 3D polygon (roof slopes, gables, signs). Shaded
        automatically from its normal. With inside=<a point inside the solid
        it bounds>, it is drawn only while it faces the viewer (for prisms
        such as wheels, which turn with their object)."""
        if snap and self.snap:
            pts = [tuple(self.sn(c) for c in q) for q in pts]
        if inside is not None and not _faces_viewer(pts, inside):
            return None
        xs, ys, zs = zip(*pts)
        return self._emit("poly", (pts, mat, stroke, opacity), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)),
                          [_plane_facet(pts)])

    def line(self, pts, mat="_ink", width=None, dash=None, opacity=1, loose=False):
        """3D polyline (rails, masts, handles, lattice members). Long lines
        that weave between objects should be split: see wire(). loose=True (a
        drop of rain): it passes each person wholly in front or behind.
        A list of (opacity, share of the length) describes a two-point
        streak fading from the middle out to both tips."""
        xs, ys, zs = zip(*pts)
        hw = (width or self.stroke) / 2 / self.u
        fs = [_seg_facet(pts[i], pts[i + 1], hw) for i in range(len(pts) - 1)]
        it = self._emit("line", (pts, mat, width, dash, opacity), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), fs)
        it.atom.loose = loose
        return it

    def wire(self, a, b, sag=0.6, mat="wire", width=1.2, n=20):
        """Sagging cable from a to b, split into n units so each piece layers
        on its own (in front of one pylon leg, behind the next)."""
        pts = []
        for i in range(n + 1):
            f = i / n
            q = [a[j] + (b[j] - a[j]) * f for j in range(3)]
            q[2] -= sag * 4 * f * (1 - f)
            pts.append(tuple(q))
        for i in range(n):
            self.line([pts[i], pts[i + 1]], mat, width)

    def tube(self, segs, mat=None):
        """A rounded limb: a chain of tapered segments, each one the hull of two
        spheres (or a sphere and a flat disc). segs: [(A, ra, B, rb, mat, endA,
        endB), ...] with A, B world points and ra, rb radii in units. Ends:
        'r' round, 'f' flat (a seam inside a limb, no line), 'h' flat with a
        hem line, 'o' an opening (a sleeve or trouser end: hem line, and the
        dark inside when it faces the viewer). A zero-length segment is a
        sphere. The chain is ONE sortable unit, filled with a gradient across its width
        and inked only round its outer silhouette (softly where it passes in
        front of another part of the same outline group)."""
        fs, tf = [], []
        xs, ys, zs = [], [], []
        for sg in segs:
            A, ra, B, rb = sg[0], sg[1], sg[2], sg[3]
            for P, r in ((A, ra), (B, rb)):
                xs += [P[0] - r, P[0] + r]; ys += [P[1] - r, P[1] + r]; zs += [P[2] - r, P[2] + r]
            f = _tube_facet(sg)
            fs.append(f); tf.append(f)
        it = self._emit("tube", [tuple(s) for s in segs], (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), fs)
        it.tf = tf
        return it

    def shadow_poly(self, pts):
        """A soft floor shadow of any outline (world points on one plane)."""
        xs, ys, zs = zip(*pts)
        return self._emit("shadowp", tuple(pts), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)),
                          [_plane_facet(pts)], boxlike=True)

    def solid(self, rings, mat, top=None, bottom=None, soft=True, to_w=None, sub=3, small=False):
        """A smooth body lofted through rings of points (lists of the same
        length, bottom to top or along any line): a head, a cushion, a pine's
        skirt. mat: one material, or a list with one per interval; top/bottom:
        cap materials (None: open). soft=False keeps the faces flat. Rings:
        smooth.disc() for round ones, people.rring() for rounded rectangles.
        It sorts patch by patch and draws as one shape; small=True sorts it
        as a single unit (a shoe, an ear: nothing passes between its parts)."""
        mats = mat if isinstance(mat, list) else [mat] * (len(rings) - 1)
        sd = smooth.Solid(rings, to_w or (lambda p: p), mats, top, bottom, soft, sub, small)
        self._uid += 1
        own = None if self._ol else self.new_outline("solid")    # on its own, it is its own figure
        if own:
            self._ol = own
        sd.uid, sd.ol = self._uid, self._ol
        for pid, fs in list(sd.patches.items()):
            ids = list({i for f in fs for i in f[0]})
            facet = _patch_facet(sd, ids)
            if facet is None:                            # seen edge-on: nothing to draw
                del sd.patches[pid]
                continue
            xs, ys, zs = zip(*(sd.W[i] for i in ids))
            self._emit("patch", (sd, pid), (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)), [facet]).tf = [facet]
        if own:
            self._ol = None
        return sd

    def layer(self, part, over=(), under=(), front_under=()):
        """Say how a solid or a tube layers with others it wraps or touches,
        where a thin shell is too close for the depth test to be sure: a shirt
        over the hips, a cap over the head. front_under: solids that come out
        through its front (a face through a hijab) but lie under the rest."""
        me = self._rid(part)
        for o in over:
            self._rules[(me, None, self._rid(o))] = 1
        for o in under:
            self._rules[(me, None, self._rid(o))] = -1
        for o in front_under:
            for pid in part.patches:
                self._rules[(me, pid, self._rid(o))] = -1 if pid[1] in _FRONT and pid[0] in (0, 1, 2) else 1

    def _rid(self, part):
        """A part's key in the layering rules (0: it has none)."""
        if isinstance(part, smooth.Solid):
            return part.uid
        if part.rid == 0:
            self._uid += 1
            part.rid = self._uid
        return part.rid

    def _rule(self, a, b):
        """+1 / -1 when a layering rule says unit a is in front of / behind b."""
        a, b = a.items[0], b.items[0]
        ra, pa = (a.data[0].uid, a.data[1]) if a.kind == "patch" else (a.rid, None)
        rb, pb = (b.data[0].uid, b.data[1]) if b.kind == "patch" else (b.rid, None)
        if not ra or not rb:
            return 0
        g = self._rules.get
        r = g((ra, None, rb)) or g((ra, pa, rb))
        if r:
            return r
        r = g((rb, None, ra)) or g((rb, pb, ra))
        return -r if r else 0

    def drum(self, x, y, z, axis, prof, mat, top=None, bands=(), rings=(), spokes=None):
        """A round body on an axis ('x', 'y' or 'z') from the centre of its
        near end (x, y, z): a wheel, a pot, a pipe, a tank. prof: a list of
        (distance along the axis, radius). top: the far end's colour (None:
        open). bands: (from, to, mat) along the axis; rings: (fraction of the
        radius, mat) discs on the end; spokes: (count, fraction, mat, width)."""
        k = "xyz".index(axis)
        a, b = [i for i in range(3) if i != k]
        c = (x, y, z)

        def at(s, r, t):
            q = [0.0, 0.0, 0.0]
            q[k] = c[k] + s; q[a] = c[a] + r * math.cos(t); q[b] = c[b] + r * math.sin(t)
            return tuple(q)
        fs = []
        angs = [-math.pi / 4 + math.pi * i / 8 for i in range(9)]
        for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
            for t0, t1 in zip(angs, angs[1:]):
                fs.append(_plane_facet([at(s0, r0, t0), at(s0, r0, t1), at(s1, r1, t1), at(s1, r1, t0)]))
        s1, r1 = prof[-1]
        fs.append(_plane_facet([at(s1, r1, i * math.pi / 8) for i in range(16)]))
        R = max(r for s, r in prof)
        lo = [c[i] - R for i in range(3)]; hi = [c[i] + R for i in range(3)]
        lo[k], hi[k] = c[k] + prof[0][0], c[k] + s1
        return self._emit("drum", (c, k, tuple(prof), tuple(bands), (mat, top), tuple(rings), spokes),
                          (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]), fs)

    def cylinder(self, x, y, z, r, h, mat, bands=(), n=None, cap=True):
        """Vertical cylinder centred at (x,y). bands=[(z0, z1, mat), ...] paints
        stripes (chimney bands, pipe rings) in world z."""
        top = next((m for b0, b1, m in bands if b0 < z + h - 1e-6 <= b1 + 1e-9), mat)
        return self.drum(x, y, z, "z", [(0.0, r), (h, r)], mat, top if cap else None, [(b0 - z, b1 - z, m) for b0, b1, m in bands])

    def tower(self, x, y, z, r0, r1, h, mat, bands=(), n=None):
        """Cooling tower: r0 at the base, waist 0.86*r1 at 2/3 h, lip r1, hollow top."""
        w, m = r1 * 0.86, 0.66
        rad = lambda t: math.sqrt(w * w + (r0 * r0 - w * w) * ((m - t) / m) ** 2) if t < m else math.sqrt(w * w + (r1 * r1 - w * w) * ((t - m) / (1 - m)) ** 2)
        return self.drum(x, y, z, "z", [(h * i / 9, rad(i / 9)) for i in range(10)], mat, mat, [(b0 - z, b1 - z, bm) for b0, b1, bm in bands])

    def cloud(self, x, y, z, r, mat="white", opacity=0.95):
        """Steam/smoke puff of overlapping circles, outlined as one shape."""
        e1 = (1 / math.sqrt(2), -1 / math.sqrt(2), 0.0)
        e2 = (1 / math.sqrt(6), 1 / math.sqrt(6), -2 / math.sqrt(6))
        R = r * 1.25 / 1.2247
        disk = [(x + R * (math.cos(t) * e1[0] + math.sin(t) * e2[0]), y + R * (math.cos(t) * e1[1] + math.sin(t) * e2[1]),
                 z + R * (math.cos(t) * e1[2] + math.sin(t) * e2[2])) for t in (i * math.pi / 6 for i in range(12))]
        return self._emit("cloud", (x, y, z, r, mat, opacity), (x - r, x + r, y - r, y + r, z - r * 0.5, z + r),
                          [_plane_facet(disk)])

    def _find_face(self, A, side, U, V):
        """The latest box (or tile) whose drawn `side` face holds the anchor A,
        nudged a little into the face along U and V."""
        t = 1e-4
        nu = [(1 if c > 0 else -1 if c < 0 else 0) * 2e-3 for c in U]
        nv = [(1 if c > 0 else -1 if c < 0 else 0) * 2e-3 for c in V]
        x, y, z = (A[i] + nu[i] + nv[i] for i in range(3))
        for it in reversed(self._items):
            b = it.box
            if b is None:
                continue
            bx, by, bz, w, d, h, faces = b
            if side not in faces:
                continue
            if side == "r":
                if abs(A[0] - (bx + w)) < t and by - t <= y <= by + d + t and bz - t <= z <= bz + h + t:
                    return it
            elif side == "l":
                if abs(A[1] - (by + d)) < t and bx - t <= x <= bx + w + t and bz - t <= z <= bz + h + t:
                    return it
            elif abs(A[2] - (bz + h)) < t and bx - t <= x <= bx + w + t and by - t <= y <= by + d + t:
                return it
        return None

    def face_mark(self, x, y, z, side, shapes, on=None):
        """2D detail painted on a box face, by world coordinates (the older
        form; inside objects prefer mark()). It layers with the face it sits
        on: `on` (a handle from box()/tile()), else the box whose `side` face
        contains (x, y, z), else the latest primitive.
        side 'r' = plane x=const (a runs +y), 'l' = plane y=const (a runs +x),
        't' = plane z=const (a runs +x, b runs +y). b runs up for r/l.
        shapes (a,b in world units on the face):
          ('rect', a, b, w, h, mat[, opacity])
          ('poly', [(a,b),...], mat[, opacity])
          ('line', [(a,b),...], mat, width)
          ('ell',  a, b, ra, rb, mat[, opacity])        filled ellipse
          ('ring', a, b, ra, rb, mat, width)
          ('arc',  a, b, w, depth, mat, width)          smile/curve
        mat: palette name, '#hex', '_ink', '_face', or '!name' (emissive:
        not darkened by the face shading, e.g. '!light_on' lit windows)."""
        U, V = _LEGACY_AXES[side]
        self._put_mark((x, y, z), U, V, side, shapes, on)

    def _put_mark(self, A, U, V, side, shapes, on):
        """side: 'r', 'l', 't', or the face's world normal (shaded like the face)."""
        it = on or self._find_face(A, side, U, V) or self._last
        if it is None:
            it = self._emit("none", None, (A[0], A[0], A[1], A[1], A[2], A[2]), [])
        it.marks.append((tuple(A), tuple(U), tuple(V), side, shapes))

    def mark(self, on, face, shapes):
        """Details on one face of a box (or the top of a tile), in the face's
        own frame: `a` runs left to right and `b` up, both from the face's
        lower-left corner as you look at that face. face: 'front' (+x),
        'back' (-x), 'left' (+y), 'right' (-y), 'top' (+z), or '+x'... '+z'.
        On 'top', a runs along +x and b along +y. The marks turn with a placed
        object and are drawn only while their face looks at the viewer.
        Shapes as in face_mark()."""
        n = FACE_NORMALS[face]
        A, U, V = _face_frame(on.local, n)
        T = on.T
        nw = T.dir(n)
        side = _VISIBLE.get(nw)
        if side is None:
            return                                  # that face is turned away
        self._put_mark(T.pt(*A), T.vec(*U), T.vec(*V), side, shapes, on)

    def mark_disc(self, on, shapes):
        """Details on the end of a drum that faces the viewer: a runs left to
        right and b up from its centre."""
        c, k, prof = on.data[:3]
        A = list(c); A[k] += prof[-1][0]
        U, V, side = {0: ((0, -1, 0), (0, 0, 1), "r"), 1: ((1, 0, 0), (0, 0, 1), "l"), 2: ((1, 0, 0), (0, 1, 0), "t")}[k]
        self._put_mark(A, U, V, side, shapes, on)

    def paint(self, sd, face, shapes):
        """Details on a curved solid, in the coordinates it was built in:
        'front'/'back' take (y, z), 'left'/'right' (x, z), 'top' (x, y).
        Shapes follow the surface and stop where it turns away."""
        n = FACE_NORMALS[face]
        ax = next(i for i in range(3) if n[i])
        sd.paint(ax, n[ax], _prims(shapes, 1.0))

    # ── objects: build once in their own space, then place ───────────────
    def place(self, model, x=0, y=0, z=0, rot=0, mirror=False, scale=1.0, name=None, **kw):
        """Build `model(m, **kw)` in its own coordinates and put it here.
        The model draws on `m` exactly as on a scene (box, mark, cylinder,
        anchor, place, ...) with its origin at its footprint's back corner
        and its front facing +x. rot turns it about z in 90-degree steps
        (90: front faces +y, 180: -x, 270: -y); mirror flips it across its
        own x axis first; scale grows it. Every part still sorts on its own,
        so the object sits in the scene (a person on its seat, an arm in
        front of its counter). Returns an Instance with .anchors and .bb."""
        T = _T.make(self.sn(x), self.sn(y), self.sn(z), rot, mirror, scale)    # the spot snaps to the grid
        return _build(self, model, T, None, name, kw)

    def person_at(self, anchor, **kw):
        """Put a person on an anchor from a placed object: centred on the
        spot, facing the anchor's way, sitting if the anchor has a `seat`
        height. Any person() option can follow."""
        if anchor.meta.get("seat") and "sit" not in kw:
            kw["sit"] = anchor.meta["seat"]
        kw.setdefault("facing", anchor.facing)
        return self.person_center(anchor.x, anchor.y, anchor.z, **kw)

    def person_center(self, cx, cy, z=0, facing="r", h=1.0, **kw):
        """person() by the centre of the torso instead of its corner."""
        (fx, fy), (sx, sy) = FACINGS[facing]
        X = cx - (fx * TW / 2 + sx * TD / 2) * h
        Y = cy - (fy * TW / 2 + sy * TD / 2) * h
        return self.person(X, Y, z, facing=facing, h=h, **kw)

    # ── reusable props ───────────────────────────────────────────────────
    def tree(self, x, y, z=0, kind="round", s=1.0, leaf="leaf"):
        """A voxel tree centred on (x, y): models.tree placed for you."""
        m = _library()
        return self.place(m.tree, x - 0.55 * s, y - 0.55 * s, z, kind=kind, size=s, leaf=leaf)

    def bench(self, x, y, z=0, length=1.8, facing="l", seat=0.6, mat="wood", leg="steel"):
        """models.bench placed with its seats facing `facing` ('r' or 'l'),
        backrest on the far side, from the corner (x, y). Seat people with
        s.person_at(bench.anchors["seat"][i])."""
        m = _library()
        if facing == "r":
            return self.place(m.bench, x, y, z, rot=0, length=length, seat=seat, mat=mat, leg=leg)
        return self.place(m.bench, x + length, y, z, rot=90, length=length, seat=seat, mat=mat, leg=leg)

    # ── character ────────────────────────────────────────────────────────
    def person(self, x, y, z=0, *, facing="r", h=1.0, skin="skin1", hair="hair1",
               hair_style="short", top="blue", outfit="tee", inner="shirt", sleeve=None,
               tie=None, bottom="pants", skirt=None, shorts=False, shoe="shoe", eyes="dot", mouth="smile",
               brows=True, blush=False, glasses=None, beard=None, eye_color="iris", carry=None,
               carry_color="gold", hat=None, walk=0.0, sit=None, pose="down", arms=None, lean=None,
               nod=None, air=None, holding=None, hold_color=None, gait=None, idle=None, beat=None):
        """A person. See references/characters.md for every option.
        (x, y, z) is the back corner of the standing footprint; z is the floor,
        or the seat top when sit=<seat height>. About 0.85 x 0.7 units on the
        floor and 2.5 units tall at h=1. pose: an arm pose (down, hold, phone,
        point, wave, cheer, hips, think) or a whole-body pose (run, jump,
        squat, kneel, floor, lie, sleep); arms= overrides the arms of any pose.
        gait, idle and beat are phases for animation: see motion.py."""
        inst = _open(self, "person", None)
        inst.kind, inst.facing = "person", facing
        _draw_person(self, x, y, z, dict(facing=facing, h=h, skin=skin, hair=hair, hair_style=hair_style, top=top,
                                         outfit=outfit, inner=inner, sleeve=sleeve, tie=tie, bottom=bottom, skirt=skirt,
                                         shorts=shorts, shoe=shoe, eyes=eyes, mouth=mouth, brows=brows, blush=blush,
                                         glasses=glasses, beard=beard, eye_color=eye_color, carry=carry,
                                         carry_color=carry_color, hat=hat, walk=walk, sit=sit, pose=pose, arms=arms,
                                         lean=lean, nod=nod, air=air, holding=holding, hold_color=hold_color,
                                         gait=gait, idle=idle, beat=beat))
        _close(self, inst)
        return inst

    # ── ordering ─────────────────────────────────────────────────────────
    def _loose(self, a, b):
        """A drop of rain passes a figure as a whole: in front of it, or behind."""
        if a.loose == b.loose:
            return 0
        if b.loose:
            return -self._loose(b, a)
        ol = b.items[0].ol
        if ol is None:
            return 0
        at = self._figat.get(ol)
        if at is None:
            bbs = [it.bb for it in self._items if it.ol == ol]
            at = self._figat[ol] = (min(q[0] for q in bbs) + max(q[1] for q in bbs) + min(q[2] for q in bbs) + max(q[3] for q in bbs)) / 2
        return 1 if (a.bb[0] + a.bb[1] + a.bb[2] + a.bb[3]) / 2 > at else -1

    def _order(self):
        A = [a for a in self.atoms if a.items]
        self._figat = {}
        n = len(A)
        for a in A:
            if a.facets:
                xs0, ys0, xs1, ys1 = zip(*(f.bb for f in a.facets))
                a.sbb = (min(xs0), min(ys0), max(xs1), max(ys1))
            else:
                a.sbb = None
        succ = [[] for _ in range(n)]
        uid = [a.items[0].data[0].uid if a.items[0].kind == "patch" and len(a.items) == 1 else 0 for a in A]
        idx = sorted((i for i in range(n) if A[i].sbb), key=lambda i: A[i].sbb[0])
        pairs = exact = 0
        for p in range(len(idx)):
            i = idx[p]; ai = A[i]; si = ai.sbb
            for q in range(p + 1, len(idx)):
                j = idx[q]; aj = A[j]; sj = aj.sbb
                if sj[0] >= si[2]:
                    break
                if sj[1] >= si[3] or si[1] >= sj[3] or (uid[i] and uid[i] == uid[j]):
                    continue                             # (patches of one solid never cover each other)
                r = self._rule(ai, aj) or self._loose(ai, aj)
                if r:
                    if _compare(ai, aj, early=True) is None:
                        continue
                    pairs += 1
                    if r < 0:
                        succ[i].append(j)
                    else:
                        succ[j].append(i)
                    continue
                r = _behind(ai.bb, aj.bb)
                if ai.boxlike and aj.boxlike:
                    if not _hex_overlap(ai.bb, aj.bb):
                        continue
                    if r == 0:
                        exact += 1; v = _compare(ai, aj)
                        if v is None:
                            continue
                        r = 1 if v > 0 else -1 if v < 0 else 0
                elif r != 0:
                    if _compare(ai, aj, early=True) is None:
                        continue
                else:
                    exact += 1; v = _compare(ai, aj)
                    if v is None:
                        continue
                    r = 1 if v > 0 else -1 if v < 0 else 0
                if r == 0:                              # coplanar: author order wins
                    r = -1 if ai.seq < aj.seq else 1
                pairs += 1
                if r < 0:
                    succ[i].append(j)
                else:
                    succ[j].append(i)
        self.cycle_units, self._cycles = [], 0
        fig = [(1, a.items[0].ol) if a.items[0].ol is not None else (0, i) for i, a in enumerate(A)]
        solid = [(1, u) if u else (0, i) for i, u in enumerate(uid)]
        out = []
        self._arrange(A, succ, list(range(n)), (fig, solid), fig, uid, out)
        self.stats = {"units": n, "pairs": pairs, "exact_tests": exact, "cycles": self._cycles}
        return [A[i] for i in out]

    def _arrange(self, A, succ, ids, levels, fig, uid, out):
        """Units ids from back to front, appended to out. A figure (everything
        that shares an outline: a person with what they hold) is placed as a
        whole, and only where something really passes between two of its parts
        are those sorted one by one, first by solid, then by patch. So what is
        painted together does not depend on small movements."""
        if len(ids) < 2:
            out += ids; return
        if not levels:
            self._sort_units(A, succ, ids, uid, out); return
        key = levels[0]
        nodes, where = [], {}
        num = {}
        for i in ids:
            k = num.get(key[i])
            if k is None:
                k = num[key[i]] = len(nodes); nodes.append([])
            nodes[k].append(i); where[i] = k
        if len(nodes) == 1:
            self._arrange(A, succ, ids, levels[1:], fig, uid, out); return
        nx = [set() for _ in nodes]
        for i in ids:
            a = where[i]
            for j in succ[i]:
                b = where.get(j)
                if b is not None and b != a:
                    nx[a].add(b)
        comp = _components(nx)
        m = max(comp) + 1
        parts = [[] for _ in range(m)]
        for k, c in enumerate(comp):
            parts[c].append(k)
        deg, to = [0] * m, [set() for _ in range(m)]
        for a, bs in enumerate(nx):
            for b in bs:
                if comp[a] != comp[b] and comp[b] not in to[comp[a]]:
                    to[comp[a]].add(comp[b]); deg[comp[b]] += 1
        seq = [min(A[i].seq for k in ks for i in nodes[k]) for ks in parts]
        who = [fig[nodes[ks[0]][0]] for ks in parts]
        ready = {c for c in range(m) if deg[c] == 0}
        while ready:
            last = fig[out[-1]] if out else None         # go on with the same figure while that is possible
            c = min(ready, key=lambda c: (who[c] != last, seq[c]))
            ready.discard(c)
            self._arrange(A, succ, [i for k in parts[c] for i in nodes[k]], levels[1:], fig, uid, out)
            for d in to[c]:
                deg[d] -= 1
                if deg[d] == 0:
                    ready.add(d)

    def _sort_units(self, A, succ, ids, uid, out):
        """Unit by unit, keeping each solid in one piece where the order allows:
        finish the solid at hand, else take what can be finished at once, else
        start a partial one."""
        inside, done = set(ids), set()
        indeg = dict.fromkeys(ids, 0)
        for i in ids:
            for j in succ[i]:
                if j in inside:
                    indeg[j] += 1
        singles, ready, left = [], {}, {}
        for i in ids:
            if uid[i]:
                left[uid[i]] = left.get(uid[i], 0) + 1

        def free(i):
            if uid[i]:
                heapq.heappush(ready.setdefault(uid[i], []), (A[i].seq, i))
            else:
                heapq.heappush(singles, (A[i].seq, i))
        for i in ids:
            if indeg[i] == 0:
                free(i)
        cur = 0
        while len(done) < len(ids):
            if not singles and not any(ready.values()):  # cyclic overlap: release the furthest-back unit
                self._cycles += 1
                k = min((i for i in ids if i not in done),
                        key=lambda i: (indeg[i], A[i].bb[1] + A[i].bb[3] + A[i].bb[5], A[i].seq))
                indeg[k] = 0
                free(k)
                self.cycle_units.append(A[k])
            if cur and ready.get(cur):
                h = ready[cur]
            else:
                pick = [(q[0][0] + (0 if len(q) == left[v] else _PARTIAL), q[0][1], q) for v, q in ready.items() if q]
                if singles:
                    pick.append((singles[0][0], singles[0][1], singles))
                h = min(pick)[2]
            _, i = heapq.heappop(h)
            if i in done:
                continue
            done.add(i); out.append(i); cur = uid[i]
            if cur:
                left[cur] -= 1
            for j in succ[i]:
                if j in inside:
                    indeg[j] -= 1
                    if indeg[j] == 0 and j not in done:
                        free(j)

    def check(self, tol=0.01):
        """Pairs of boxes that pass through each other by more than tol on
        every axis (outside groups). Each one is a layering risk: move or
        trim a part until the list is empty."""
        boxes = [a for a in self.atoms if a.boxlike and a.items and a.items[0].kind == "box"
                 and a.items[0].box[5] > tol]
        boxes.sort(key=lambda a: a.bb[0])
        bad = []
        for p in range(len(boxes)):
            a = boxes[p]
            for q in range(p + 1, len(boxes)):
                b = boxes[q]
                if b.bb[0] >= a.bb[1] - tol:
                    break
                if all(min(a.bb[k + 1], b.bb[k + 1]) - max(a.bb[k], b.bb[k]) > tol for k in (0, 2, 4)):
                    bad.append((_desc(a.items[0]), _desc(b.items[0])))
        return bad

    # ── rendering ────────────────────────────────────────────────────────
    # Two passes. _compile() turns the sorted units into paths once, with
    # colours still named (a material plus the way its surface looks);
    # _render(theme) only fills the colours in, so both themes, and both GIFs,
    # come from one layout.
    #
    # An op is (path, fill, fill opacity, stroke, stroke width, stroke opacity)
    #   fill    None, ("c", material, weights, softness) or ("g", gradient id)
    #   stroke  None, "k" / "i" (outer / inner ink), "=" (the fill's own colour,
    #           closing hairline gaps), or a colour like a fill's, with an
    #           optional last factor that darkens it
    def _c(self, m):
        pal = self._pal
        if m is None:
            return None
        if isinstance(m, tuple):
            base = self._c(m[1]); return shade(base, m[2])
        if m.startswith("#"):
            return m
        if m.startswith("!"):
            return pal[m[1:]]
        return pal[m]

    def _paint(self, f):
        """A fill or stroke description -> an SVG colour, for this theme."""
        got = self._paints.get(f)
        if got is None:
            if f[0] in ("g", "r", "f"):
                got = "url(#%s%d)" % f
            else:
                m, w, soft = f[1], f[2], f[3]
                got = self._c(m)
                if w is not None and not (isinstance(m, str) and m[0] in "!#_"):
                    k = sum(a * b for a, b in zip(w, self._light))
                    got = shade(got, 1 + (k - 1) * soft)
                if len(f) > 4:
                    got = shade(got, f[4])
            self._paints[f] = got
        return got

    def _px(self, wpts):
        """World points -> pixels, growing the drawing's bounds."""
        return [self.p(*q) for q in wpts]

    def _grow(self, pts):
        bb = self._bb
        for x, y in pts:
            if x < bb[0]: bb[0] = x
            if y < bb[1]: bb[1] = y
            if x > bb[2]: bb[2] = x
            if y > bb[3]: bb[3] = y
        return pts

    def _op(self, d, fill=None, op=1, stroke=None, width=None, sop=1):
        if d:
            self._ops.append((d, fill, op, stroke, width, sop))

    def _compile(self):
        if self._ops is not None:
            return
        self._ops, self._grads, self._gid, self._radials = [], [], {}, {}
        self._fades = {}
        self._bb = [1e9, 1e9, -1e9, -1e9]
        self._olfaces = None
        runs, parts = [], {}                             # a run of patches of one curved solid is one drawing
        for it in (it for g in self._order() for it in g.items):
            if it.kind != "patch":
                runs.append((it, None)); continue
            if not (runs and runs[-1][1] and runs[-1][0].data[0] is it.data[0]):
                runs.append((it, []))
                parts[it.data[0].uid] = parts.get(it.data[0].uid, 0) + 1
            runs[-1][1].append(it.data[1])
        i = 0
        while i < len(runs):                             # what shares an outline and follows on is painted as one figure:
            ol, j = runs[i][0].ol, i + 1                 # its ink first, all round, then the parts over the inner half of it
            while ol is not None and j < len(runs) and runs[j][0].ol == ol:
                j += 1
            at, self._rim = len(self._ops), []
            self._ops.append(None)
            self._run = (ol, i)
            for it, pids in runs[i:j]:
                if pids:
                    self._draw_solid(it.data[0], pids, it, parts[it.data[0].uid] > 1)
                else:
                    getattr(self, "_draw_" + it.kind)(it, it.data)
            if self._rim:
                self._ops[at] = ("".join(self._rim), None, 1, "k", self.stroke * _RIM * self._olw.get(ol, 1.0) + 0.5, 1)
            else:
                del self._ops[at]
            i = j

    def _render(self, theme, grid_overlay=False):
        self._compile()
        pal = PALETTES[theme]
        self._pal = pal
        st, sl, sr = pal["_shade"]
        self._light = (sr, sl, st, sl * 0.97, sr * 0.94, sr * 0.86)
        self._paints = {}
        o = []
        if self._grads or self._radials or self._fades:
            o.append("<defs>")
            for (mat, vertical, layers), k in self._fades.items():
                # Interpolate the accumulated opacity of the shorter strokes.
                alpha, stops = 0, [(0, 0)]
                for opacity, share in sorted(layers, key=lambda layer: -layer[1]):
                    alpha += (1 - alpha) * opacity
                    stops.append((0.5 - 0.45 * share, alpha))
                stops += [(1 - t, a) for t, a in reversed(stops)]
                o.append('<linearGradient id="f%d" x2="%d" y2="%d">' % (k, not vertical, vertical)
                         + "".join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>'
                                   % (smooth._n(t, 3), self._c(mat), smooth._n(a, 3)) for t, a in stops)
                         + "</linearGradient>")
            for (mat, soft), (_, k) in self._radials.items():
                if mat == "_shadow":
                    # A feathered contact shadow, shared by all footprints in the scene.
                    o.append('<radialGradient id="r%d"><stop offset=".32" stop-color="%s"/>'
                             '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
                             % (k, pal[mat], pal[mat]))
                else:
                    cols = [self._paint(("c", mat, w, soft)) for w in (W_T, W_L, W_R)]
                    o.append('<radialGradient id="r%d" cx=".42" cy=".42" fx=".24" fy=".22" r=".65">'
                             '<stop offset="0" stop-color="%s"/><stop offset=".52" stop-color="%s"/>'
                             '<stop offset="1" stop-color="%s"/></radialGradient>' % (k, *cols))
            for k, (p0, p1, stops, mat, soft) in enumerate(self._grads):
                cols = [self._paint(("c", mat, w, soft)) for w in stops]
                if len(set(cols)) == 1:
                    self._paints[("g", k)] = cols[0]
                    continue
                o.append('<linearGradient id="g%d" gradientUnits="userSpaceOnUse" x1="%s" y1="%s" x2="%s" y2="%s">' % (k, *(smooth._n(v) for v in (*p0, *p1)))
                         + "".join('<stop offset="%s" stop-color="%s"/>' % (smooth._n(i / (len(cols) - 1), 3), c) for i, c in enumerate(cols))
                         + "</linearGradient>")
            o.append("</defs>")
        ink = 0
        for d, fill, op, stroke, width, sop in self._ops:
            if stroke in ("k", "i") and fill is None and sop == 1:      # ink lines that follow each other share one path
                key = (stroke, width)
                if ink == key:
                    o[-1] = o[-1][:-3] + d + '"/>'
                    continue
                o.append('<path class="%s"%s d="%s"/>' % (stroke, "" if width is None else ' style="stroke-width:%s"' % smooth._n(width, 2), d))
                ink = key
                continue
            ink = 0
            if fill == "raw":
                o.append(d); continue
            a = ' fill="%s"' % (self._paint(fill) if fill else "none")
            if op == "shadow":
                op = pal["_shadow_op"]
            if op != 1:
                a += ' fill-opacity="%s"' % smooth._n(op, 3)
            if stroke == "=":
                a += ' stroke="%s"' % self._paint(fill)
                if width is not None:
                    a += ' stroke-width="%s"' % smooth._n(width, 2)
            elif stroke is not None:
                a += ' stroke="%s" stroke-width="%s"' % (self._paint(stroke), smooth._n(width, 2))
                if sop != 1:
                    a += ' stroke-opacity="%s"' % smooth._n(sop, 3)
            o.append("<path%s d=\"%s\"/>" % (a, d))
        if grid_overlay:
            o.append(self._grid_svg())
        bb, pd = self._bb, self.pad + self.stroke
        view = (math.floor(bb[0] - pd), math.floor(bb[1] - pd), math.ceil(bb[2] - bb[0] + 2 * pd), math.ceil(bb[3] - bb[1] + 2 * pd))
        return "".join(o), view

    def svg(self, theme="light", title="Illustration", desc="", view=None, grid_overlay=False):
        body, v = self._render(theme, grid_overlay)
        return _wrap(body, view or v, theme, title, desc, self.background, self._style(theme))

    def _style(self, theme):
        pal = PALETTES[theme]
        return (".k,.i{fill:none;stroke:%s;stroke-opacity:%.2f;stroke-width:%.2f}.i{stroke-opacity:%.2f;stroke-width:%.2f}"
                % (pal["_ink"], pal["_ink_op"], self.stroke, pal["_ink_op"] * 0.6, self.stroke * 0.6))

    # flat things ─────────────────────────────────────────────────────────
    def _draw_none(self, it, d):
        self._item_marks(it)

    def _draw_box(self, it, d):
        x, y, z, w, dd, h, mat, top, faces, op = d
        fs = _box_faces(d)
        for side, wp in fs:
            f = ("c", (top or mat) if side == "t" else mat, _SIDE_W[side], 1.0)
            self._op(smooth.straight(self._px(wp)), f, op, "=" if op == 1 else None)
        self._item_marks(it)
        if it.ol is not None:
            self._silhouette_ops(it, [wp for _, wp in fs])
            return
        at, rings = {}, []
        for _, wp in fs:
            ks = []
            for q in self._px(wp):
                k = (round(q[0], 3), round(q[1], 3)); at[k] = q; ks.append(k)
            rings.append(ks if smooth.area2(ks) > 0 else ks[::-1])
        seen, inner = set(), []
        for r in rings:
            for a, b in zip(r, r[1:] + r[:1]):
                if (b, a) in seen:
                    inner.append((a, b))
                seen.add((a, b))
        # the box's own corners get a lighter line than its outline
        self._op("".join(smooth.straight(e, False) for e in inner), stroke="i")
        self._op("".join(smooth.straight(lp) for lp in smooth.loops(rings)), stroke="k")

    def _draw_tile(self, it, d):
        x, y, z, w, dd, mat, strk, op = d
        wp = [(x, y, z), (x + w, y, z), (x + w, y + dd, z), (x, y + dd, z)]
        path = smooth.straight(self._px(wp))
        self._op(path, ("c", mat, None, 1.0), op)
        self._item_marks(it)
        if strk:
            if it.ol is not None:
                self._silhouette_ops(it, [wp])
            else:
                self._op(path, stroke="k")

    def _draw_poly(self, it, d):
        pts, mat, strk, op = d
        path = smooth.straight(self._px(pts))
        self._op(path, ("c", mat, smooth.cube(_normal(pts)), 1.0), op, "=" if op == 1 else None)
        self._item_marks(it)
        if strk:
            if it.ol is not None:
                self._silhouette_ops(it, [pts])
            else:
                self._op(path, stroke="k")

    def _draw_line(self, it, d):
        pts, mat, width, dash, op = d
        q = self._px(pts)
        if isinstance(op, list):
            (ax, ay), (bx, by) = q[0], q[-1]
            dx, dy = abs(ax - bx), abs(ay - by)
            # One shared gradient per profile. A line on a single axis has
            # an empty SVG bounding box, so keep its individual strokes.
            if min(dx, dy) > 0.1:
                key = (mat, dy > dx, tuple((o, k) for o, k in op))
                k = self._fades.setdefault(key, len(self._fades))
                self._op(smooth.straight([q[0], q[-1]], False), stroke=("f", k), width=width or self.stroke)
                return
            for o, k in op:
                k = (1 - k) / 2
                self._op(smooth.straight([(ax + (bx - ax) * k, ay + (by - ay) * k), (bx + (ax - bx) * k, by + (ay - by) * k)], False),
                         stroke=("c", mat, None, 1.0), width=width or self.stroke, sop=o)
            return
        path = smooth.straight(q, False)
        if dash:                                         # dashes as real pieces: every renderer agrees on them
            path = _dashes(q, [float(v) for v in str(dash).replace(",", " ").split()])
        if mat == "_ink" and op == 1:
            self._op(path, stroke="k", width=width)
        else:
            self._op(path, stroke=("c", mat, None, 1.0), width=width or self.stroke, sop=op)
        self._item_marks(it)

    def _draw_shadow(self, it, d):
        x, y, z, w, dd = d
        self._shadow_op(smooth.straight(self._px([(x, y, z), (x + w, y, z), (x + w, y + dd, z), (x, y + dd, z)])))

    def _draw_shadowp(self, it, d):
        self._op(smooth.curve(self._px(d), True), self._radial("_shadow"), "shadow")

    def _shadow_op(self, path):
        self._op(path, ("c", "_shadow", None, 1.0), "shadow")

    def _draw_cloud(self, it, d):
        x, y, z, r, mat, op = d
        cx, cy = self.p(x, y, z)
        R = r * self.u
        circ = [(cx - R * 0.75, cy + R * 0.15, R * 0.62), (cx + R * 0.7, cy + R * 0.2, R * 0.66),
                (cx - R * 0.1, cy - R * 0.3, R * 0.85), (cx + R * 0.15, cy + R * 0.3, R * 0.6)]
        for a, b, rr in circ:
            self._grow([(a - rr, b - rr), (a + rr, b + rr)])
        f = lambda k, dx=0.0, dy=0.0: "".join(_circle(a + dx * rr, b + dy * rr, rr * k) for a, b, rr in circ)
        self._op(f(1.0), ("c", mat, (0, 0.55, 0.45, 0, 0, 0), 1.0), op)
        self._op(f(0.72, -0.14, -0.2), ("c", mat, W_T, 1.0), op * 0.8)
        run = []
        for a, b, rr in circ:                            # one soft line round the union of the puffs
            pts = [(a + rr * math.cos(t * math.pi / 24), b + rr * math.sin(t * math.pi / 24)) for t in range(49)]
            cur = []
            for q in pts:
                if any((q[0] - a2) ** 2 + (q[1] - b2) ** 2 < (r2 - 0.2) ** 2 for a2, b2, r2 in circ if (a2, b2) != (a, b)):
                    if len(cur) > 1:
                        run.append(cur)
                    cur = []
                else:
                    cur.append(q)
            if len(cur) > 1:
                run.append(cur)
        self._op("".join(smooth.curve(q) for q in run), stroke=("c", mat, W_L, 1.0, 0.72), width=self.stroke * 0.6, sop=op)

    def _item_marks(self, it):
        for A, U, V, side, shapes in it.marks:
            self._marks(A, U, V, _SIDE_W[side] if isinstance(side, str) else smooth.cube(side), shapes)

    def _marks(self, A, U, V, w, shapes):
        ax, ay, az = A
        ux, uy, uz = U
        vx, vy, vz = V

        def P(a, b):
            return self.p(ax + a * ux + b * vx, ay + a * uy + b * vy, az + a * uz + b * vz)

        def oval(a, b, ra, rb):
            return smooth.curve([P(a + ra * math.cos(t * math.pi / 14), b + rb * math.sin(t * math.pi / 14)) for t in range(28)], True)

        for s in shapes:
            k = s[0]
            if k == "rect":
                _, a, b, wd, h, m, *op = s
                self._op(smooth.straight([P(a, b), P(a + wd, b), P(a + wd, b + h), P(a, b + h)]), ("c", m, w, 1.0), op[0] if op else 1)
            elif k == "poly":
                _, pts, m, *op = s
                self._op(smooth.straight([P(a, b) for a, b in pts]), ("c", m, w, 1.0), op[0] if op else 1)
            elif k == "blob":                            # a closed curve through its points
                _, pts, m, *op = s
                q = [P(a, b) for a, b in pts]
                self._op(smooth.curve(_loop_spline(q), True), ("c", m, w, 1.0), op[0] if op else 1)
            elif k == "line":
                _, pts, m, wd = s
                self._op(smooth.straight([P(a, b) for a, b in pts], False), stroke=("c", m, w, 1.0), width=wd)
            elif k == "ell":
                _, a, b, ra, rb, m, *op = s
                self._op(oval(a, b, ra, rb), ("c", m, w, 1.0), op[0] if op else 1)
            elif k == "ring":
                _, a, b, ra, rb, m, wd = s
                self._op(oval(a, b, ra, rb), stroke=("c", m, w, 1.0), width=wd)
            elif k == "arc":
                _, a, b, wd, dep, m, lw = s
                q = [P(a - wd / 2 + wd * i / 10, b - 4 * dep * (i / 10) * (1 - i / 10)) for i in range(11)]
                self._op(smooth.curve(q), stroke=("c", m, w, 1.0), width=lw)

    # curved things ───────────────────────────────────────────────────────
    def _grad_fill(self, sd, mat):
        """The fill that shades a curved solid in one of its colours."""
        if isinstance(mat, str) and mat[0] in "!#_":
            return ("c", mat, None, 1.0)
        key = (sd.uid, mat)
        got = self._gid.get(key)
        if got is None:
            p0, p1, stops = sd.gradient(_FIT_LIGHT)
            u, soft = self.u, _SOFT if sd.ol in self._softol else 1.0
            if p0 is None:
                got = ("c", mat, stops[0], soft)
            else:
                got = ("g", len(self._grads))
                self._grads.append(((p0[0] * u, p0[1] * u), (p1[0] * u, p1[1] * u), stops, mat, soft))
            self._gid[key] = got
        return got

    def _draw_solid(self, sd, pids, it, split):
        """One uninterrupted stretch of a solid's patches. Most solids come out
        in one piece. When something else sorts in between (split), the first
        piece draws the whole solid, ink included, under an id, and the later
        ones show that same drawing again through a clip a little wider than
        their patches: the joint between two pieces can never show, and no
        piece paints over another one's ink."""
        u, S = self.u, sd.S
        soft = _SOFT if it.ol in self._softol else 1.0
        px = lambda lp: [(S[i][0] * u, S[i][1] * u) for i in lp]
        if sd.edges is None:                             # every edge of every visible face: one that runs both ways is a seam
            sd.edges = {e for fs in sd.patches.values() for f in fs for e in zip(f[0], f[0][1:] + f[0][:1])}
        seams = lambda lp: [(b, a) in sd.edges for a, b in zip(lp, lp[1:] + lp[:1])]
        if sd.drawn:
            self._nclip += 1
            lps = smooth.loops([f[0] for p in pids for f in sd.patches[p]])
            d = "".join(smooth.curve(smooth.widen(px(lp), [0.5] * len(lp)), True) for lp in lps)
            if sd.drawn != self._run:                    # something stands between: the part in front has ink of its own
                for lp in lps:
                    sm = seams(lp)
                    if any(sm) and not all(sm):
                        k = next(i for i in range(len(lp)) if sm[i - 1] and not sm[i])
                        q, sm = px(lp[k:] + lp[:k + 1]), sm[k:] + sm[:k] + [True]
                        i = 0
                        while i < len(lp):
                            j = i
                            while not sm[j]:
                                j += 1
                            if j > i:
                                self._rim.append(smooth.curve(q[i:j + 1]))
                            i = j + 1
                    elif not any(sm):
                        self._rim.append(smooth.curve(px(lp), True))
            self._op('<clipPath id="c%d"><path d="%s"/></clipPath><use href="#s%d" clip-path="url(#c%d)"/>' % (self._nclip, d, sd.uid, self._nclip), "raw")
            return
        sd.drawn = self._run
        if split:
            self._op('<g id="s%d">' % sd.uid, "raw")
        mats = {}
        for f in sd.polys:
            mats.setdefault(f[2], []).append(f)
        outline = {mat: smooth.loops([f[0] for f in fs]) for mat, fs in mats.items()}
        for mat, fs in mats.items():
            if sd.soft:
                d = "".join(smooth.curve(self._grow(px(lp)), True) for lp in outline[mat])
                self._op(d, self._grad_fill(sd, mat), 1, "=")
                self._rim.append(d)
            else:
                for f in fs:
                    d = smooth.straight(self._grow(px(f[0])))
                    self._op(d, ("c", mat, smooth.cube(f[1]), soft), 1, "=")
                    self._rim.append(d)
        for m in sd.marks:
            q = [[(a * u, b * u) for a, b in map(smooth.scr, lp)] for lp in m[1]]
            if m[0] == "line":
                self._op("".join(smooth.curve(r) for r in q), stroke=("c", m[2], smooth.cube(m[4]), soft), width=m[3])
            else:
                xs = [a for r in q for a, b in r]
                big = sd.soft and max(xs) - min(xs) > 5
                over = m[0] == "cover" and m[3] == 1      # hair on a head reaches right to its edge
                self._op("".join(smooth.curve(r, True, tol=0.05) for r in q),
                         self._grad_fill(sd, m[2]) if big else ("c", m[2], smooth.cube(m[4]), soft), m[3], "=" if over else None, 0.8 if over else None)
        # a thin shade line where it passes in front of another part of the figure
        group = self._group_faces(it.ol)
        for mat, lps in outline.items():
            mine = {(sd.uid, f[3]) for f in mats[mat]}
            others = [f for key, f in group if key not in mine]
            for lp in lps:
                seam = seams(lp)
                if not all(seam):
                    self._thin([(g, mat, pts, closed) for g, pts, closed in
                                self._contours([(S[i][0], S[i][1], sd.D[i]) for i in lp], others, seam=seam)], _SOFT, it.ol)
        if split:
            self._op("</g>", "raw")

    def _thin(self, runs, soft, ol):
        """The lines inside a figure: (strength, material, points, closed)."""
        w = self.stroke * 0.6 * self._olw.get(ol, 1.0)
        for g, mat, pts, closed in runs:
            if g > 0.1:
                self._op(smooth.curve(pts, closed, tol=0.12), stroke=("c", mat, W_L, soft, 0.64), width=w * g)

    def _contours(self, loop, others, own=(), mine=0, seam=None):
        """Where a part's closed outline passes in front of another part of the
        same figure. loop: (x, y, depth) wound counter-clockwise at unit 1. Just
        outside each stretch lies nothing of the figure (the ink's place), a
        part at the same depth or nearer (no line), or one further back (a
        line). own: (index, polygon) of the same shape's other pieces; mine:
        this one's index. seam: which edges run inside one surface.
        Returns [(strength, pixel points, closed)]. The strength grows with the
        step in depth and with the length, and the ends are found exactly, so
        in an animation a line fades in and out and never pops."""
        u = self.u
        eps, step = 1.3 / u, 2.0 / u
        xs = [p[0] for p in loop]; ys = [p[1] for p in loop]
        x0, y0, x1, y1 = min(xs) - eps, min(ys) - eps, max(xs) + eps, max(ys) + eps
        near = [f for f in others if f.bb[0] <= x1 and f.bb[2] >= x0 and f.bb[1] <= y1 and f.bb[3] >= y0]
        if not near:
            return []
        P, sm, nrm = [], [], []
        n = len(loop)
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dy)
            if l * u < 0.25:                             # too short to have a direction of its own
                c, d = loop[i - 1], loop[(i + 2) % n]
                dx, dy = d[0] - c[0], d[1] - c[1]
                l2 = math.hypot(dx, dy) or 1e-9
            else:
                l2 = l
            k = max(1, math.ceil(l / step))
            sm += [seam is not None and seam[i]] * k
            nrm += [(dy / l2, -dx / l2)] * k
            P += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k, a[2] + (b[2] - a[2]) * j / k) for j in range(k)]
        n = len(P)

        def at(s):
            i = int(s) % n
            f, a, b = s - int(s), P[i], P[(i + 1) % n]
            return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f

        def strength(s):
            i = int(s) % n
            if sm[i]:
                return 0.0
            mx, my, d0 = at(s)
            for j, p in own:
                if smooth.within(p, mx, my) > (1e-3 if j < mine else -1e-3) / u:
                    return 0.0
            qx, qy = mx + nrm[i][0] * eps, my + nrm[i][1] * eps
            top = None
            for f in near:
                bb = f.bb
                if bb[0] <= qx <= bb[2] and bb[1] <= qy <= bb[3]:
                    d = f.depth(mx, my)
                    if (top is None or d > top) and smooth.inside(f.poly, qx, qy):
                        top = d
                        if top >= d0 - 0.05:
                            return 0.0
            return 0.0 if top is None else min(1.0, (d0 - top - 0.05) / 0.15)

        g = [strength(i + 0.5) for i in range(n)]
        if not any(g):
            return []
        ln = [math.hypot(P[i][0] - P[(i + 1) % n][0], P[i][1] - P[(i + 1) % n][1]) * u for i in range(n)]
        if all(g):
            return [(sum(a * b for a, b in zip(g, ln)) / (sum(ln) or 1), [(a * u, b * u) for a, b, _ in P], True)]

        def end(a, b):
            """Between a (a line) and b (none), both along the outline."""
            for _ in range(5):
                m = (a + b) / 2
                if strength(m % n) > 0:
                    a = m
                else:
                    b = m
            return a

        out = []
        s = next(i for i in range(n) if g[i] and not g[i - 1])
        i = 0
        while i < n:
            if not g[(s + i) % n]:
                i += 1; continue
            j = i
            while g[(s + j) % n]:
                j += 1
            a, b = end(s + i + 0.5, s + i - 0.5), end(s + j - 0.5, s + j + 0.5)
            ks = range(math.floor(a) + 1, math.ceil(b))
            pts = [at(a % n)] + [P[k % n] for k in ks] + [at(b % n)]
            pts = [(x * u, y * u) for x, y, _ in pts]
            w = [ln[(s + k) % n] for k in range(i, j)]
            mean = sum(g[(s + k) % n] * q for k, q in zip(range(i, j), w)) / (sum(w) or 1)
            size = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
            out.append((mean * min(1.0, size / 7), pts, False))
            i = j
        return out

    def _group_faces(self, ol):
        if self._olfaces is None:
            self._olfaces = {}
            for it2 in self._items:
                if it2.ol is None:
                    continue
                lst = self._olfaces.setdefault(it2.ol, [])
                if it2.kind == "patch":
                    lst.append(((it2.data[0].uid, it2.data[1]), it2.tf[0]))
                    continue
                if it2.kind == "tube":
                    lst += [((id(it2), 1000 + k2), f) for k2, f in enumerate(it2.tf)]
                    continue
                if it2.kind == "box":
                    wfs = [wp[1] for wp in _box_faces(it2.data)]
                elif it2.kind == "tile":
                    x, y, z, w, dd = it2.data[:5]
                    wfs = [[(x, y, z), (x + w, y, z), (x + w, y + dd, z), (x, y + dd, z)]]
                elif it2.kind == "poly":
                    wfs = [it2.data[0]]
                else:
                    continue
                lst += [((id(it2), k2), f) for k2, f in enumerate(map(_plane_facet, wfs)) if f is not None]
        return self._olfaces.get(ol, [])

    def _silhouette_ops(self, it, faces):
        """A flat part of a figure only adds to the ink round the whole."""
        self._rim += [smooth.straight(self._px(wp)) for wp in faces]

    def _radial(self, mat, soft=1.0):
        """An object-relative gradient, reused across sizes and positions."""
        if isinstance(mat, str) and mat.startswith(("!", "#")):
            return ("c", mat, None, 1.0)
        return self._radials.setdefault((mat, soft), ("r", len(self._radials)))

    def _draw_tube(self, it, segs):
        """One continuous wash of light per piece, including across joints.
        The bounding box stretches the gradient along a limb or around a ball."""
        u = self.u
        n = len(segs)
        soft = _SOFT if it.ol in self._softol else 1.0
        joined = [i > 0 and math.dist(segs[i - 1][2], segs[i][0]) < 1e-6 for i in range(n)] + [False]
        pieces, paths = [], []
        for i, sg in enumerate(segs):
            A, ra, B, rb, mat, ea, eb = sg[:7]
            if joined[i] and segs[i - 1][4] == mat and segs[i - 1][6] in "rf":
                pieces[-1].append(i)
            else:
                pieces.append([i])
            if ea == "f" and joined[i] and segs[i - 1][4] == mat and abs(segs[i - 1][3] - ra) < 1e-6:
                ea = "r"
            if eb == "f" and joined[i + 1] and segs[i + 1][4] == mat and abs(segs[i + 1][1] - rb) < 1e-6:
                eb = "r"
            if ea == eb == "r":
                ax, ay = self.p(*A)
                bx, by = self.p(*B)
                ra, rb = ra * math.sqrt(1.5) * u, rb * math.sqrt(1.5) * u
                self._grow([(ax - ra, ay - ra), (ax + ra, ay + ra), (bx - rb, by - rb), (bx + rb, by + rb)])
                paths.append(_capsule(ax, ay, ra, bx, by, rb))
            else:
                hull = smooth.hull(_tube_end(A, ra, B, ea, 32) + _tube_end(B, rb, A, eb, 32))
                paths.append(smooth.curve(self._grow([(x * u, y * u) for x, y in hull]), True))
        pieces.sort(key=lambda p: sum(sum(segs[i][0]) + sum(segs[i][2]) for i in p) / len(p))
        for idx in pieces:
            mat = segs[idx[0]][4]
            d = "".join(paths[i] for i in idx)
            self._op(d, self._radial(mat, soft), 1, "=")
            self._rim.append(d)
            for i in idx:
                A, ra, B, rb, _, ea, eb = segs[i][:7]
                for P, Q, r, e in ((B, A, rb, eb), (A, B, ra, ea)):
                    if e in ("h", "o") and r > 0:
                        self._hem(P, Q, r, e, mat, soft, it.ol)
        if it.ol is None:
            return
        # a thin line where it passes in front of another part of the figure
        others = [f for key, f in self._group_faces(it.ol) if key[0] != id(it)]
        runs = []
        for i, sg in enumerate(segs):
            own = [(j, it.tf[j].poly) for j in range(n) if j != i]
            runs += [(g, sg[4], pts, closed) for g, pts, closed in
                     self._contours([(x, y, it.tf[i].depth(x, y)) for x, y in it.tf[i].poly], others, own, i)]
        self._thin(_stitch(runs), soft, it.ol)

    def _hem(self, P, Q, r, e, mat, soft, ol):
        """The end of a sleeve or trouser leg: its rim, dark inside when open."""
        d = _unit3((P[0] - Q[0], P[1] - Q[1], P[2] - Q[2]))
        e1, e2 = _perp_basis(d)
        ring = []
        for i in range(33):
            t = math.pi * i / 16
            v = tuple(math.cos(t) * e1[k] + math.sin(t) * e2[k] for k in range(3))
            ring.append((self.p(P[0] + r * v[0], P[1] + r * v[1], P[2] + r * v[2]), v[0] + v[1] + v[2] > 0))
        line, width = ("c", mat, W_L, soft, 0.68), self.stroke * 0.55 * self._olw.get(ol, 1.0)
        if d[0] + d[1] + d[2] > 0:
            if e == "o":
                path = smooth.curve([q for q, _ in ring[:-1]], True)
                self._op(path, ("c", mat, W_R, soft, 0.6), 1)
                self._op(path, stroke=line, width=width)
            return
        s = next((i for i in range(32) if ring[i][1] and not ring[i - 1 if i else 31][1]), 0)
        run = []
        for i in range(33):
            q, vis = ring[(s + i) % 32]
            if not vis:
                break
            run.append(q)
        if len(run) > 1:
            self._op(smooth.curve(run), stroke=line, width=width)

    def _draw_drum(self, it, d):
        """Any round body on a straight axis: cylinders, towers, wheels, pots."""
        c, axis, prof, bands, caps, rings, spokes = d
        u, k = self.u, axis
        a, b = [i for i in range(3) if i != k]

        def at(s, r, t):
            q = [0.0, 0.0, 0.0]
            q[k] = c[k] + s; q[a] = c[a] + r * math.cos(t); q[b] = c[b] + r * math.sin(t)
            return q

        N = 40
        ring = lambda s, r: [self.p(*at(s, r, 2 * math.pi * i / N)) for i in range(N)]
        R = max(r for s, r in prof)
        # the light round the side, sampled across the drawn width
        mid = self.p(*at(prof[0][0], 0, 0))
        ax2 = [0.0, 0.0, 0.0]; ax2[k] = 1.0
        ex, ey = _S(*ax2); l = math.hypot(ex, ey); nx, ny = -ey / l, ex / l
        rows = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            v = [0.0, 0.0, 0.0]; v[a], v[b] = math.cos(t), math.sin(t)
            if v[0] + v[1] + v[2] > 0:
                sx, sy = _S(*v)
                rows.append((sx * nx + sy * ny, smooth.cube(v)))
        rows.sort()
        half = max(abs(rows[0][0]), abs(rows[-1][0]))
        stops = [min(rows, key=lambda q: abs(q[0] - half * (2 * i / 6 - 1)))[1] for i in range(7)]
        p0 = (mid[0] - nx * half * R * u, mid[1] - ny * half * R * u); p1 = (mid[0] + nx * half * R * u, mid[1] + ny * half * R * u)

        def fill(mat):
            key = (id(it), mat)
            if key not in self._gid:
                self._gid[key] = ("g", len(self._grads))
                self._grads.append((p0, p1, stops, mat, 1.0))
            return self._gid[key]

        cuts = sorted(set([s for s, r in prof] + [s for b0, b1, _ in bands for s in (b0, b1) if prof[0][0] < s < prof[-1][0]]))

        def rad(s):
            for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
                if s0 - 1e-9 <= s <= s1 + 1e-9:
                    return r0 + (r1 - r0) * (s - s0) / ((s1 - s0) or 1)
            return prof[-1][1]

        base = caps[0]
        body = []
        for s0, s1 in zip(cuts, cuts[1:]):               # bottom to top: each band covers the back rim of the one before
            m = next((bm for b0, b1, bm in bands if b0 - 1e-9 <= (s0 + s1) / 2 < b1), base)
            h = smooth.hull(ring(s0, rad(s0)) + ring(s1, rad(s1)))
            body += h
            self._op(smooth.curve(h, True), fill(m), 1, "=")
        edges = []
        for b0, b1, _ in bands:
            for s in (b0, b1):
                if prof[0][0] + 1e-6 < s < prof[-1][0] - 1e-6:
                    r = rad(s)
                    q = [self.p(*at(s, r, 2 * math.pi * i / N)) for i in range(N)]
                    vis = [math.cos(2 * math.pi * i / N) + math.sin(2 * math.pi * i / N) >= -1e-9 for i in range(N)]
                    st = next(i for i in range(N) if vis[i] and not vis[i - 1])
                    run = [q[(st + i) % N] for i in range(N) if vis[(st + i) % N]]
                    edges.append(smooth.curve(run))
        self._op("".join(edges), stroke="i")
        s1, r1 = prof[-1]
        w = [0.0] * 6; w[k] = 1.0; w = tuple(w)
        if len(prof) > 2:                                # a waisted tower: its outline is not one convex curve
            sides = [[], []]
            for s in (prof[0][0] + (prof[-1][0] - prof[0][0]) * i / 14 for i in range(15)):
                m_ = self.p(*at(s, 0, 0)); r = rad(s) * half * u
                for z, sg in ((0, -1), (1, 1)):
                    sides[z].append((m_[0] + sg * nx * r, m_[1] + sg * ny * r))
            rim = ring(prof[0][0], prof[0][1])
            low = sorted((q for i, q in enumerate(rim) if math.cos(2 * math.pi * i / N) + math.sin(2 * math.pi * i / N) >= -1e-9), key=lambda q: q[0])
            self._op(smooth.curve(sides[0]) + smooth.curve(sides[1]) + smooth.curve(low), stroke="k")
            if caps[1] is not None:
                self._op(smooth.curve(ring(s1, r1), True), ("c", caps[1], w, 1.0), 1)
                self._op(smooth.curve(ring(s1, r1 * 0.84), True), ("c", base, W_R, 1.0, 0.7), 1)
                self._op(smooth.curve(ring(s1, r1), True), stroke="k")
            return
        if caps[1] is not None:
            top = smooth.curve(ring(s1, r1), True)
            self._op(top, ("c", caps[1], w, 1.0), 1)
            for fr, m in rings:                          # a tyre's hub, a pot's rim: discs on the end
                self._op(smooth.curve(ring(s1, r1 * fr), True), ("c", m, w, 1.0), 1)
            if spokes:
                n, fr, m, wd = spokes
                for i in range(n):
                    t = math.pi * i / n + math.pi / 8
                    self._op(smooth.straight([self.p(*at(s1, r1 * fr, t)), self.p(*at(s1, r1 * fr, t + math.pi))], False),
                             stroke=("c", m, w, 1.0), width=wd)
            self._item_marks(it)
            self._op(top, stroke="i")
        self._op(smooth.curve(smooth.hull(ring(prof[0][0], prof[0][1]) + ring(s1, r1)), True), stroke="k")

    def plan_svg(self, u=30):
        """A top-down plan for arranging the scene: every placed object's
        footprint with its name, people with an arrow for where they face,
        anchors as dots, the 1-unit grid with coordinates. Turned like the
        drawing (x to the lower right, y to the lower left), not squashed."""
        k = 0.7071 * u
        P = lambda x, y: ((x - y) * k, (x + y) * k)
        xs, ys = [], []
        for it in self._items:
            if it.bb is not None and it.kind != "none":
                xs += [it.bb[0], it.bb[1]]; ys += [it.bb[2], it.bb[3]]
        if not xs:
            return '<svg xmlns="http://www.w3.org/2000/svg"/>'
        x0, x1, y0, y1 = math.floor(min(xs)), math.ceil(max(xs)), math.floor(min(ys)), math.ceil(max(ys))
        o = []
        for it in self._items:                          # the ground, faintly
            if it.kind == "tile" and it.bb[4] <= 0.05:
                bx0, bx1, by0, by1 = it.bb[:4]
                o.append('<polygon points="%s" fill="#E3EAF7" stroke="none"/>' % _pl([P(bx0, by0), P(bx1, by0), P(bx1, by1), P(bx0, by1)]))
        g = []
        for x in range(x0, x1 + 1):
            g.append("M%.1f %.1fL%.1f %.1f" % (*P(x, y0), *P(x, y1)))
        for y in range(y0, y1 + 1):
            g.append("M%.1f %.1fL%.1f %.1f" % (*P(x0, y), *P(x1, y)))
        o.append('<path d="%s" stroke="#C8D4E8" stroke-width="0.8" fill="none"/>' % "".join(g))
        lab = 'font-family="DejaVu Sans, Arial, sans-serif" font-size="%d" fill="%s" text-anchor="middle"'
        for x in range(x0, x1 + 1, 2 if x1 - x0 > 16 else 1):
            q = P(x, y0 - 0.6)
            o.append('<text x="%.1f" y="%.1f" %s>x%d</text>' % (q[0], q[1], lab % (10, "#4C5B76"), x))
        for y in range(y0, y1 + 1, 2 if y1 - y0 > 16 else 1):
            q = P(x0 - 0.6, y)
            o.append('<text x="%.1f" y="%.1f" %s>y%d</text>' % (q[0], q[1], lab % (10, "#4C5B76"), y))
        dirs = {"r": (1, 0), "l": (0, 1), "ul": (-1, 0), "ur": (0, -1)}
        tops = [i for i in self.instances if i.parent is None and i.bb]
        for inst in sorted(tops, key=lambda i: i.kind == "person"):
            bx0, bx1, by0, by1, bz0, bz1 = inst.bb
            poly = _pl([P(bx0, by0), P(bx1, by0), P(bx1, by1), P(bx0, by1)])
            c = P((bx0 + bx1) / 2, (by0 + by1) / 2)
            if inst.kind == "person":
                o.append('<polygon points="%s" fill="#F29C9C" fill-opacity="0.7" stroke="#C6382F" stroke-width="1"/>' % poly)
                dx, dy = dirs[inst.facing]
                cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
                a, b = P(cx, cy), P(cx + dx * 0.6, cy + dy * 0.6)
                o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#C6382F" stroke-width="2"/>' % (*a, *b))
                o.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="#C6382F"/>' % b)
                o.append('<text x="%.1f" y="%.1f" %s>%s</text>' % (c[0], c[1] - 8, lab % (9, "#7A1F1F"), inst.name))
            else:
                o.append('<polygon points="%s" fill="#BFD5F7" fill-opacity="0.55" stroke="#14203A" stroke-width="1.2"/>' % poly)
                o.append('<text x="%.1f" y="%.1f" %s>%s</text>' % (c[0], c[1], lab % (11, "#14203A"), inst.name))
                o.append('<text x="%.1f" y="%.1f" %s>h %.1f</text>' % (c[0], c[1] + 12, lab % (9, "#4C5B76"), bz1))
                for name, lst in inst.anchors.items():
                    for an in lst:
                        q = P(an.x, an.y)
                        dx, dy = dirs[an.facing]
                        r = P(an.x + dx * 0.35, an.y + dy * 0.35)
                        o.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#B45309"/>' % q)
                        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#B45309" stroke-width="1.5"/>' % (*q, *r))
                        o.append('<text x="%.1f" y="%.1f" %s>%s</text>' % (q[0], q[1] - 5, lab % (8, "#B45309"), name))
        pts = [P(x0 - 1.2, y0 - 1.2), P(x1 + 1, y0), P(x1 + 1, y1 + 1), P(x0, y1 + 1)]
        vx0, vx1 = min(p[0] for p in pts), max(p[0] for p in pts)
        vy0, vy1 = min(p[1] for p in pts), max(p[1] for p in pts)
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%d %d %d %d" width="%d" height="%d">'
                '<rect x="%d" y="%d" width="%d" height="%d" fill="#FFFFFF"/>%s</svg>'
                % (vx0, vy0, vx1 - vx0, vy1 - vy0, vx1 - vx0, vy1 - vy0, vx0, vy0, vx1 - vx0, vy1 - vy0, "".join(o)))

    def _grid_svg(self):
        """The baseline lattice: x-lines, y-lines and verticals through every
        unit point of the z=0 plane. Over the art, so misplaced edges show."""
        bb = list(self._bb)
        keep, self._bb = self._bb, None
        u = self.u
        out = []
        lo, hi = -80, 80
        for i in range(lo, hi):
            a, b = self.p(i, lo), self.p(i, hi); out.append("M%.1f %.1fL%.1f %.1f" % (*a, *b))
            a, b = self.p(lo, i), self.p(hi, i); out.append("M%.1f %.1fL%.1f %.1f" % (*a, *b))
        for k in range(-160, 160):
            sx = k * C30 * u
            out.append("M%.1f %.1fL%.1f %.1f" % (sx, bb[1] - 50, sx, bb[3] + 50))
        self._bb = keep
        return '<path d="%s" stroke="#E63939" stroke-opacity="0.35" stroke-width="0.6" fill="none"/>' % "".join(out)


def _box_faces(d):
    """The drawn faces of a box item as (side, world points)."""
    x, y, z, w, dd, h, mat, top, faces, op = d
    out = []
    if h > 0 and "l" in faces:
        out.append(("l", [(x, y + dd, z), (x + w, y + dd, z), (x + w, y + dd, z + h), (x, y + dd, z + h)]))
    if h > 0 and "r" in faces:
        out.append(("r", [(x + w, y, z), (x + w, y + dd, z), (x + w, y + dd, z + h), (x + w, y, z + h)]))
    if "t" in faces:
        out.append(("t", [(x, y, z + h), (x + w, y, z + h), (x + w, y + dd, z + h), (x, y + dd, z + h)]))
    return out


def _faces_viewer(pts, inside):
    """Does the planar polygon's outward side (away from `inside`) look at the
    viewer, who looks along -(1, 1, 1)?"""
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts[0], pts[1], pts[2]
    ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
    vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    c = [sum(p[i] for p in pts) / len(pts) for i in range(3)]
    out = sum(n[i] * (c[i] - inside[i]) for i in range(3))
    if out < 0:
        n = (-n[0], -n[1], -n[2])
    return n[0] + n[1] + n[2] > 1e-9


def _desc(it):
    x, y, z, w, d, h = it.box[:6]
    return "%s box x%.2f..%.2f y%.2f..%.2f z%.2f..%.2f" % (it.tag or "", x, x + w, y, y + d, z, z + h)


def _pl(q):
    return " ".join("%.1f,%.1f" % t for t in q)


def _normal(pts):
    """A planar polygon's normal, on the side that looks at the viewer."""
    m = len(pts)
    n = smooth._nrm(pts[0], pts[m // 4 or 1], pts[m // 2], pts[3 * m // 4]) if m > 3 else smooth._nrm(pts[0], pts[1], pts[2], pts[0])
    return n if n[0] + n[1] + n[2] > 0 else (-n[0], -n[1], -n[2])


def _wrap(body, view, theme, title, desc, background, style=""):
    vx, vy, vw, vh = view
    bg = ('<rect x="%d" y="%d" width="%d" height="%d" fill="%s"/>' % (vx, vy, vw, vh, PALETTES[theme]["_bg"])) if background else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%d %d %d %d" width="%d" height="%d" role="img" '
            'aria-labelledby="t d" data-theme="%s"><title id="t">%s</title><desc id="d">%s</desc><style>%s</style>'
            '<g stroke-linejoin="round" stroke-linecap="round" stroke-width=".5">%s%s</g></svg>'
            % (vx, vy, vw, vh, vw, vh, theme, _esc(title), _esc(desc or title), style, bg, body))


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ══ the character rig: people.py ════════════════════════════════════════
from people import FACINGS, TW, TD, _prims, draw as _draw_person  # noqa: E402


# ── output helpers ───────────────────────────────────────────────────────
LAST_REPORT = {}      # filled by write_pair: layering stats and interpenetrating parts


def write_pair(build, name, outdir, title="", desc="", preview=True, check=True, view=None, **scene_kw):
    """build(scene). Writes <name>-dark.svg and <name>-light.svg (transparent),
    plus <name>-<theme>-preview.png on each theme's --bg and
    <name>-gridcheck.png (light art with the lattice over it). Prints the
    layering stats and any interpenetrating parts (fix those)."""
    os.makedirs(outdir, exist_ok=True)
    paths = []
    sc = Scene(**scene_kw); build(sc)
    for theme in ("dark", "light"):
        svg = sc.svg(theme, title=title or name, desc=desc, view=view)
        fp = os.path.join(outdir, "%s-%s.svg" % (name, theme))
        with open(fp, "w", encoding="utf-8") as f:
            f.write(svg)
        paths.append(fp)
        if preview:
            _png(svg, fp[:-4] + "-preview.png", PALETTES[theme]["_bg"], 2)
    if check:
        bad = sc.check()
        LAST_REPORT.clear()
        LAST_REPORT.update(sc.stats, interpenetrating=bad)
        print("%s: %d units, %d overlapping pairs (%d by geometry), %d cycles broken, %d interpenetrating"
              % (name, sc.stats["units"], sc.stats["pairs"], sc.stats["exact_tests"], sc.stats["cycles"], len(bad)))
        for a, b in bad[:20]:
            print("  passes through:", a, "|", b)
        for a in sc.cycle_units[:10]:
            print("  in a cycle:", a.items[0].tag or a.items[0].kind, [round(v, 2) for v in a.bb])
    if preview:
        _png(sc.svg("light", grid_overlay=True, view=view), os.path.join(outdir, "%s-gridcheck.png" % name), PALETTES["light"]["_bg"], 2)
        _png(sc.plan_svg(), os.path.join(outdir, "%s-plan.png" % name), "#FFFFFF", 1.5)
    return paths


def rasterize(svg, bg, size=None, *, scale=1.0, supersample=2):
    """Draw the vector art on an opaque ground, then filter once at the final size.
    Read Cairo's native ARGB32 buffer directly to avoid a PNG round trip per frame.
    """
    from cairosvg.parser import Tree
    from cairosvg.surface import PNGSurface
    from PIL import Image

    tree = Tree(bytestring=svg.encode())
    if size is None:
        size = tuple(max(1, round(float(tree[attr]) * scale)) for attr in ("width", "height"))
    w, h = size
    surface = PNGSurface(tree, None, 96, background_color=bg,
                         output_width=w * supersample, output_height=h * supersample)
    try:
        buf = surface.cairo
        buf.flush()
        order = "BGRX" if sys.byteorder == "little" else "XRGB"
        im = Image.frombytes("RGB", (buf.get_width(), buf.get_height()), buf.get_data(),
                             "raw", order, buf.get_stride())
    finally:
        surface.finish()
    return im.resize(size, Image.Resampling.BICUBIC) if supersample > 1 else im


def _png(svg, path, bg, scale):
    rasterize(svg, bg, scale=scale).save(path)


def write_gif(build_t, name, outdir, **kw):
    """build_t(scene, t), t in [0, 1). A looping GIF per theme: see gif.py."""
    import gif
    return gif.write_gif(build_t, name, outdir, **kw)
