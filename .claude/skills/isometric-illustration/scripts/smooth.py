"""
smooth.py - curved surfaces and clean curves for iso.py.

Three things make the drawings smooth, and all three keep the file light:

  * CURVES. curve() turns a dense polyline into a few cubic Bezier segments
    (real corners stay corners), so an outline is smooth at any zoom and
    shorter in bytes than the points it replaces.
  * LOFTS. A Solid is a fine mesh through a few rings: corners are true arcs
    and the profile between rings is a spline. It is *sorted* as a handful of
    coarse patches (cheap, exact enough) but *drawn* as one path per colour,
    because the shared edges of neighbouring quads cancel (loops()).
  * LIGHT. Shade comes from the surface normal through an ambient cube (one
    value per axis direction), so a box face, a limb and a cheek agree. A
    curved solid is filled with one linear gradient fitted to its own normals.

Nothing here knows about themes: a shade is six weights (how much the surface
looks towards +x, +y, +z, -x, -y, -z) that iso.py resolves per theme.
"""
import math
from contextlib import contextmanager

C30 = math.cos(math.radians(30))
W_R, W_L, W_T = (1.0, 0, 0, 0, 0, 0), (0, 1.0, 0, 0, 0, 0), (0, 0, 1.0, 0, 0, 0)


def scr(p):
    """World point -> screen point at unit 1 (y grows downwards)."""
    return ((p[0] - p[1]) * C30, (p[0] + p[1]) * 0.5 - p[2])


def cube(n):
    """Ambient-cube weights of a normal: they sum to 1."""
    x, y, z = n
    a, b, c = x * x, y * y, z * z
    t = a + b + c or 1.0
    a /= t; b /= t; c /= t
    return (a if x > 0 else 0.0, b if y > 0 else 0.0, c if z > 0 else 0.0,
            a if x <= 0 else 0.0, b if y <= 0 else 0.0, c if z <= 0 else 0.0)


def mixw(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# ── curves ───────────────────────────────────────────────────────────────
PLACES = 1               # tenths of a pixel keep the published SVG compact
TIGHT = 0.6


@contextmanager
def motion_precision():
    """Keep small movements subpixel, even in a single-process render."""
    global PLACES, TIGHT
    old = PLACES, TIGHT
    PLACES, TIGHT = 2, 0.25
    try:
        yield
    finally:
        PLACES, TIGHT = old


def _n(v, places=None):
    """A coordinate as short as SVG allows."""
    s = "%.*f" % (places or PLACES, v)
    s = s.rstrip("0").rstrip(".")
    if s in ("-0", ""):
        return "0"
    return s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) else s


def _join(vals):
    out, prev = "", ""
    for s in vals:
        out += s if not prev or s[0] == "-" or (s[0] == "." and "." in prev) else " " + s
        prev = s
    return out


def _along(t, d):
    return t[0] * d[0] + t[1] * d[1] > 0.99995


def _fit(q, i, j, ta, tb, tol):
    """The cubic from q[i] to q[j] with end tangents ta, tb that best follows
    the points between, or None when it strays more than tol from them."""
    ax, ay = q[i]; bx, by = q[j]
    chord = math.hypot(bx - ax, by - ay)
    if chord < 1e-6:
        return None
    u = [0.0]
    for k in range(i + 1, j + 1):
        u.append(u[-1] + math.hypot(q[k][0] - q[k - 1][0], q[k][1] - q[k - 1][1]))
    L = u[-1]
    c00 = c01 = c11 = x0 = x1 = 0.0
    for k in range(i + 1, j):
        t = u[k - i] / L
        b0 = (1 - t) ** 3; b1 = 3 * t * (1 - t) ** 2; b2 = 3 * t * t * (1 - t); b3 = t ** 3
        rx = q[k][0] - (b0 + b1) * ax - (b2 + b3) * bx; ry = q[k][1] - (b0 + b1) * ay - (b2 + b3) * by
        c00 += b1 * b1; c11 += b2 * b2; c01 -= b1 * b2 * (ta[0] * tb[0] + ta[1] * tb[1])
        x0 += b1 * (rx * ta[0] + ry * ta[1]); x1 -= b2 * (rx * tb[0] + ry * tb[1])
    det = c00 * c11 - c01 * c01
    if abs(det) < 1e-12:
        return None
    h0 = (x0 * c11 - x1 * c01) / det; h1 = (c00 * x1 - c01 * x0) / det
    if not (0.05 * L < h0 < 0.9 * L and 0.05 * L < h1 < 0.9 * L):
        return None
    p1 = (ax + ta[0] * h0, ay + ta[1] * h0); p2 = (bx - tb[0] * h1, by - tb[1] * h1)
    t2 = tol * tol
    for k in range(i + 1, j):
        t = u[k - i] / L
        b0 = (1 - t) ** 3; b1 = 3 * t * (1 - t) ** 2; b2 = 3 * t * t * (1 - t); b3 = t ** 3
        ex = b0 * ax + b1 * p1[0] + b2 * p2[0] + b3 * bx - q[k][0]; ey = b0 * ay + b1 * p1[1] + b2 * p2[1] + b3 * by - q[k][1]
        if ex * ex + ey * ey > t2:
            return None
    for k in range(i, j):                               # and between the points, where a long edge must stay straight
        t = (u[k - i] + u[k + 1 - i]) / (2 * L)
        b0 = (1 - t) ** 3; b1 = 3 * t * (1 - t) ** 2; b2 = 3 * t * t * (1 - t); b3 = t ** 3
        ex = b0 * ax + b1 * p1[0] + b2 * p2[0] + b3 * bx - q[k][0]; ey = b0 * ay + b1 * p1[1] + b2 * p2[1] + b3 * by - q[k][1]
        dx = q[k + 1][0] - q[k][0]; dy = q[k + 1][1] - q[k][1]
        if (ex * dy - ey * dx) ** 2 > 3 * t2 * (dx * dx + dy * dy):
            return None
    return p1, p2


def _rdp(pts, tol):
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    t2 = tol * tol
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        ax, ay = pts[i]; dx, dy = pts[j][0] - ax, pts[j][1] - ay
        l2 = dx * dx + dy * dy
        best, k = t2, -1
        for m in range(i + 1, j):
            px, py = pts[m][0] - ax, pts[m][1] - ay
            if l2 > 1e-12:
                t = (px * dx + py * dy) / l2
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                px -= t * dx; py -= t * dy
            d = px * px + py * py
            if d > best:
                best, k = d, m
        if k >= 0:
            keep[k] = True
            stack.append((i, k)); stack.append((k, j))
    return [p for p, f in zip(pts, keep) if f]


def curve(pts, closed=False, tol=0.09, corner=48.0):
    """An SVG path through pts (pixels): straight edges and real corners stay,
    the rest becomes cubic Beziers. Relative commands."""
    q = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - q[-1][0]) + abs(p[1] - q[-1][1]) > 0.02:
            q.append(p)
    if closed and len(q) > 1 and abs(q[0][0] - q[-1][0]) + abs(q[0][1] - q[-1][1]) <= 0.02:
        q.pop()
    if len(q) < 2:
        return ""
    tol *= TIGHT
    if closed and len(q) > 3:
        # start at the point furthest from the first one, so both halves simplify evenly
        ax, ay = q[0]
        k = max(range(len(q)), key=lambda i: (q[i][0] - ax) ** 2 + (q[i][1] - ay) ** 2)
        size = math.hypot(q[k][0] - ax, q[k][1] - ay)
        tol = min(tol, 0.03 * size + 0.01); tl = tol * 0.6
        a = _rdp(q[:k + 1], tl); b = _rdp(q[k:] + q[:1], tl)
        q = a[:-1] + b[:-1]
    elif len(q) > 2:
        xs = [p[0] for p in q]; ys = [p[1] for p in q]
        tol = min(tol, 0.03 * (max(xs) - min(xs) + max(ys) - min(ys)) + 0.01)
        q = _rdp(q, tol * 0.6)
    n, sag = len(q), tol * 0.6                      # sag: how far the points can lie off an edge
    cc = math.cos(math.radians(corner))
    seg = n if closed else n - 1
    D, L = [], []
    for i in range(seg):
        a, b = q[i], q[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1e-9
        D.append((dx / l, dy / l)); L.append(l)
    T = [None] * n                                  # the tangent at each smooth point, None at a corner
    for i in range(n):
        if not closed and i in (0, n - 1):
            continue
        u, v = D[i - 1], D[i % seg]
        if u[0] * v[0] + u[1] * v[1] < cc:
            continue
        lu, lv = L[i - 1], L[i % seg]
        # the turn is shared as on the circle through the three points, but no edge may bulge more
        # than the points allow: a long one is straight, so the short one next to it takes the turn.
        # (no thresholds here: in an animation a rule that flips would make the line twitch)
        turn = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        size, su = abs(turn), lu / (lu + lv)
        if lu > lv:
            a = min(size * su, max(4 * sag / lu, size * (1 - su)))
        else:
            a = size - min(size * (1 - su), max(4 * sag / lv, size * su))
        a = math.copysign(a, turn)
        c, s = math.cos(a), math.sin(a)
        T[i] = (u[0] * c - u[1] * s, u[0] * s + u[1] * c)
    start = [_n(v) for v in q[0][:2]]
    out = ["M" + _join(start)]
    x, y = map(float, start)     # shared edges must land on the same printed point from either side
    last = ""
    if closed:
        q, T = q + q[:1], T + T[:1]
    i = 0
    while i < seg:
        ta, j, ctl = T[i], i + 1, None
        if ta is not None:                          # one cubic over as many points as it can follow
            reach = i + 1
            while reach < seg and T[reach] is not None and reach - i < 24:
                reach += 1
            k = i + 2
            while k <= reach and T[k] is not None:
                f = _fit(q, i, k, ta, T[k], tol)
                if f is None:
                    if k > i + 3:
                        break
                else:
                    j, ctl = k, f
                k += 1
        b = q[j]
        if ctl is None:
            a, tb = q[i], T[j]
            if (ta is None or _along(ta, D[i])) and (tb is None or _along(tb, D[i])):
                if closed and j == seg:
                    break
                cmd, vals = "l", [_n(b[0] - x), _n(b[1] - y)]
            else:
                d = D[i]
                # a free end leaves the way a circular arc would: mirror the other tangent about the chord
                if ta is None:
                    c_ = 2 * (tb[0] * d[0] + tb[1] * d[1]); ta = (c_ * d[0] - tb[0], c_ * d[1] - tb[1])
                if tb is None:
                    c_ = 2 * (ta[0] * d[0] + ta[1] * d[1]); tb = (c_ * d[0] - ta[0], c_ * d[1] - ta[1])
                cs = max(-0.9, min(1.0, ta[0] * tb[0] + ta[1] * tb[1]))
                half = math.acos(cs) / 2
                h = L[i] / 3 if half < 0.02 else L[i] * (2 / 3) * math.tan(half / 2) / math.sin(half)
                ctl = ((a[0] + ta[0] * h, a[1] + ta[1] * h), (b[0] - tb[0] * h, b[1] - tb[1] * h))
        if ctl is not None:
            (px, py), (rx, ry) = ctl
            cmd, vals = "c", [_n(px - x), _n(py - y), _n(rx - x), _n(ry - y), _n(b[0] - x), _n(b[1] - y)]
        s = _join(vals)
        out.append((cmd if cmd != last else ("" if s[0] == "-" else " ")) + s)
        last = cmd
        x += float(vals[-2]); y += float(vals[-1])      # follow the rounded pen, so errors never add up
        i = j
    return "".join(out) + ("Z" if closed else "")


def straight(pts, closed=True):
    """A path of straight edges (box faces, tiles, lines)."""
    start = [_n(v) for v in pts[0][:2]]
    out = ["M" + _join(start)]
    x, y = map(float, start)
    last = ""
    for p in pts[1:]:
        a, b = _n(p[0] - x), _n(p[1] - y)
        cmd, s = ("v", b) if a == "0" else ("h", a) if b == "0" else ("l", _join([a, b]))
        out.append((cmd if cmd != last else ("" if s[0] == "-" else " ")) + s)
        last = cmd
        x += float(a); y += float(b)
    return "".join(out) + ("Z" if closed else "")


def hull(pts):
    pts = sorted(set((round(x, 7), round(y, 7)) for x, y in pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(reversed(pts))


def loops(polys):
    """The outline of a set of polygons given as lists of hashable vertex keys,
    all wound the same way: edges shared by two polygons cancel, the rest
    chain up into closed loops."""
    edges = {}
    for poly in polys:
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            if a == b:
                continue
            back = edges.get(b)
            if back and a in back:
                back.remove(a)
                if not back:
                    del edges[b]
            else:
                edges.setdefault(a, []).append(b)
    out = []
    while edges:
        s = next(iter(edges))
        loop, cur = [], s
        while cur in edges:
            loop.append(cur)
            nx = edges[cur]
            b = nx.pop()
            if not nx:
                del edges[cur]
            cur = b
            if cur == s:
                break
        if len(loop) > 2:
            out.append(loop)
    return out


def disc(x, y, z, r, n=24):
    """A horizontal round ring for Scene.solid()."""
    return [(x + r * math.cos(2 * math.pi * (i + 0.5) / n), y + r * math.sin(2 * math.pi * (i + 0.5) / n), z) for i in range(n)]


# ── polygons in a chart ──────────────────────────────────────────────────
def area2(p):
    s = 0.0
    for i in range(len(p)):
        x0, y0 = p[i - 1]; x1, y1 = p[i]
        s += x0 * y1 - x1 * y0
    return s


def _ccw(p):
    return p if area2(p) > 0 else p[::-1]


def _convex(p):
    n = len(p)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = p[i - 2], p[i - 1], p[i]
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) < -1e-9:
            return False
    return True


def _triangles(p):
    """Ear clipping of a simple counter-clockwise polygon."""
    p = list(p)
    out = []
    guard = 0
    while len(p) > 3 and guard < 400:
        guard += 1
        n = len(p)
        for i in range(n):
            a, b, c = p[i - 1], p[i], p[(i + 1) % n]
            if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) <= 1e-12:
                continue
            if any(q not in (a, b, c) and inside((a, b, c), q[0], q[1]) for q in p):
                continue
            out.append([a, b, c]); p.pop(i)
            break
        else:
            break
    if len(p) >= 3:
        out.append(p)
    return out


def inside(poly, x, y, e=1e-9):
    """Point in a convex counter-clockwise polygon (edges count as inside)."""
    ax, ay = poly[-1]
    for bx, by in poly:
        if (bx - ax) * (y - ay) - (by - ay) * (x - ax) < -e:
            return False
        ax, ay = bx, by
    return True


def within(poly, x, y):
    """How deep a point lies inside a convex counter-clockwise polygon
    (its distance to the nearest edge; negative outside)."""
    best = 1e9
    ax, ay = poly[-1]
    for bx, by in poly:
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy)
        if l > 1e-12:
            d = (dx * (y - ay) - dy * (x - ax)) / l
            if d < best:
                best = d
                if best < -1e-2:
                    return best
        ax, ay = bx, by
    return best


def clip(subject, clipper):
    """Sutherland-Hodgman: a polygon clipped by a convex counter-clockwise one."""
    out = subject
    px, py = clipper[-1]
    for qx, qy in clipper:
        if not out:
            break
        ex, ey = qx - px, qy - py
        inp, out = out, []
        sx, sy = inp[-1]
        si = ex * (sy - py) - ey * (sx - px)
        for cx, cy in inp:
            ci = ex * (cy - py) - ey * (cx - px)
            if (ci >= 0) != (si >= 0):
                t = si / (si - ci)
                out.append((sx + (cx - sx) * t, sy + (cy - sy) * t))
            if ci >= 0:
                out.append((cx, cy))
            sx, sy, si = cx, cy, ci
        px, py = qx, qy
    return out


def dense(pts, step, closed):
    """pts with extra points so no gap is longer than step."""
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        k = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        out += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    if not closed:
        out.append(pts[-1])
    return out


# ── lofts ────────────────────────────────────────────────────────────────
def refine(rings, sub):
    """Spline the profile: sub fine rings per interval, through every ring."""
    n = len(rings)
    if n < 3 or sub < 2:
        return rings, 1
    t = [0.0]
    for a, b in zip(rings, rings[1:]):
        t.append(t[-1] + max(1e-6, sum(math.dist(p, q) for p, q in zip(a, b)) / len(a)))
    out = []
    for i in range(n - 1):
        h = t[i + 1] - t[i]
        for s in range(sub):
            u = s / sub
            if s == 0:
                out.append(rings[i]); continue
            h00 = (1 + 2 * u) * (1 - u) ** 2; h10 = u * (1 - u) ** 2; h01 = u * u * (3 - 2 * u); h11 = u * u * (u - 1)
            ring = []
            for j in range(len(rings[i])):
                p, q = rings[i][j], rings[i + 1][j]
                o = rings[i - 1][j] if i else None
                r = rings[i + 2][j] if i + 2 < n else None
                pt = []
                for c in range(3):
                    d = (q[c] - p[c]) / h
                    # tangents limited so the spline never bulges past its rings
                    m0 = _slope((p[c] - o[c]) / (t[i] - t[i - 1]), d) if o else d
                    m1 = _slope(d, (r[c] - q[c]) / (t[i + 2] - t[i + 1])) if r else d
                    pt.append(h00 * p[c] + h10 * h * m0 + h01 * q[c] + h11 * h * m1)
                ring.append(tuple(pt))
            out.append(ring)
    out.append(rings[-1])
    return out, sub


def widen(pts, e):
    """A closed outline (counter-clockwise; holes clockwise) moved out, each
    point by its own distance in e."""
    n, out = len(pts), []
    for i in range(n):
        (ax, ay), (x, y), (bx, by) = pts[i - 1], pts[i], pts[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1.0
        out.append((x + dy / l * e[i], y - dx / l * e[i]))
    return out


def _slope(a, b):
    if a * b <= 0:
        return 0.0
    return 2 * a * b / (a + b)


class Solid:
    """A loft through rings of points, ready to sort, fill and paint.

    rings   lists of body-space points, all the same length; a ring of
            4(M+1) points (rring with M arc steps) has 4 rounded corners
    to_w    body point -> world point
    mats    one material per interval between rings
    top, bottom   cap materials or None (open)
    soft    True: a curved surface, one gradient per colour, splined profile;
            False: flat faces, each with its own tone (boxes)
    """
    __slots__ = ("B", "W", "S", "D", "n", "polys", "patches", "marks", "soft", "to_w", "_grad", "_charts", "uid", "ol", "drawn", "edges")

    def __init__(self, rings, to_w, mats, top=None, bottom=None, soft=True, sub=3, small=False):
        self.to_w = to_w
        self.soft, self.marks, self._grad, self._charts, self.uid, self.ol, self.drawn, self.edges = soft, [], None, {}, 0, None, False, None
        bands = len(rings) - 1
        fine, sub = refine(rings, sub) if soft else (rings, 1)
        n = self.n = len(rings[0])
        M = n // 4 - 1 if n % 4 == 0 and n >= 16 else 0       # arc steps per corner
        self.B = [p for r in fine for p in r]
        self.W = [to_w(p) for p in self.B]
        self.S = [scr(p) for p in self.W]
        self.D = [p[0] + p[1] + p[2] for p in self.W]
        W, S = self.W, self.S
        cen = [sum(p[k] for p in W) / len(W) for k in range(3)]
        cand, vol = [], 0.0
        for r in range(len(fine) - 1):
            i = r // sub
            for j in range(n):
                k = (j + 1) % n
                v = (r * n + j, r * n + k, r * n + n + k, r * n + n + j)
                N = _nrm(W[v[0]], W[v[1]], W[v[2]], W[v[3]])
                a = W[v[0]]
                vol += N[0] * (a[0] - cen[0]) + N[1] * (a[1] - cen[1]) + N[2] * (a[2] - cen[2])
                col = (j // (M + 1), j % (M + 1) == M) if M else j
                cand.append((v, N, mats[i], (i, col), True))
        for mat, base, rev in ((top, (len(fine) - 1) * n, False), (bottom, 0, True)):
            if mat is not None:
                v = tuple(range(base, base + n))
                v = v[::-1] if rev else v
                N = _nrm(W[v[0]], W[v[n // 4]], W[v[n // 2]], W[v[3 * n // 4]])
                cand.append((v, N, mat, ("bottom" if rev else "top", 0), False))
        s = 1.0 if vol >= 0 else -1.0
        # the visible faces: (vertex ids wound counter-clockwise on screen, world normal, material, patch, is side)
        self.polys = []
        for v, N, mat, pid, side in cand:
            if (N[0] + N[1] + N[2]) * s <= 1e-12:
                continue
            q = [S[i] for i in v]
            pid = (0, 0) if small else pid
            a = area2(q)
            if abs(a) < 1e-9:
                continue
            self.polys.append((v if a > 0 else v[::-1], (N[0] * s, N[1] * s, N[2] * s), mat, pid, side, abs(a) / 2, a > 0))
        self.patches = {}
        for f in self.polys:
            self.patches.setdefault(f[3], []).append(f)

    # painting ────────────────────────────────────────────────────────────
    def _chart(self, ax, sg):
        """The visible faces that look along +-axis ax (body space), as
        counter-clockwise polygons in the chart's two coordinates."""
        got = self._charts.get((ax, sg))
        if got is not None:
            return got
        i1, i2 = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]
        B = self.B
        cen = [sum(p[k] for p in B) / len(B) for k in range(3)]
        raw, vol = [], 0.0
        for f in self.polys:
            v = f[0]
            m = len(v)
            N = _nrm(B[v[0]], B[v[m // 4]], B[v[m // 2]], B[v[3 * m // 4]])
            c = [sum(B[i][k] for i in v) / m for k in range(3)]
            vol += sum(N[k] * (c[k] - cen[k]) for k in range(3))
            raw.append((f, N, c))
        s = 1.0 if vol >= 0 else -1.0
        got = []
        for f, N, c in raw:
            N = (N[0] * s, N[1] * s, N[2] * s)
            a = max(abs(N[0]), abs(N[1]), abs(N[2])) or 1.0
            if N[ax] * sg < 0.6 * a:
                continue
            q = _ccw([(B[i][i1], B[i][i2]) for i in f[0]])
            xs = [p[0] for p in q]; ys = [p[1] for p in q]
            got.append((q, (min(xs) - 1e-6, min(ys) - 1e-6, max(xs) + 1e-6, max(ys) + 1e-6), N, sum(N[k] * c[k] for k in range(3)), f))
        self._charts[(ax, sg)] = got
        return got

    def paint(self, ax, sg, prims):
        """Paint chart shapes ('poly', pts, mat[, opacity]) and ('line', pts,
        mat, width) on the surface. Shapes run on round the curve and end
        where the surface turns away."""
        ch = self._chart(ax, sg)
        if not ch:
            return
        i1, i2 = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]

        def lift(f, c1, c2):
            N, d = f[2], f[3]
            p = [0.0, 0.0, 0.0]
            p[i1], p[i2] = c1, c2
            p[ax] = (d - N[i1] * c1 - N[i2] * c2) / N[ax]
            return tuple(p)

        last = ch[0]

        def find(c1, c2):
            nonlocal last
            b = last[1]
            if b[0] <= c1 <= b[2] and b[1] <= c2 <= b[3] and inside(last[0], c1, c2, 1e-7):
                return last
            for f in ch:
                b = f[1]
                if b[0] <= c1 <= b[2] and b[1] <= c2 <= b[3] and inside(f[0], c1, c2, 1e-7):
                    last = f
                    return f
            return None

        R = (min(f[1][0] for f in ch), min(f[1][1] for f in ch), max(f[1][2] for f in ch), max(f[1][3] for f in ch))
        for s in prims:
            pts = s[1]
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            if max(xs) < R[0] or min(xs) > R[2] or max(ys) < R[1] or min(ys) > R[3]:
                continue
            if s[0] == "line":
                run, hit = [], []
                for c in dense(pts, 0.03, False) if max(xs) - min(xs) + max(ys) - min(ys) < 8 else []:
                    f = find(*c)
                    if f:
                        run.append(lift(f, *c)); hit.append(f[4])
                    else:
                        self._line(run, hit, s); run, hit = [], []
                self._line(run, hit, s)
                continue
            op = s[3] if len(s) > 3 else 1
            if min(xs) >= R[0] and max(xs) <= R[2] and min(ys) >= R[1] and max(ys) <= R[3]:
                dn = dense(pts, 0.05, True)
                fs = [find(*c) for c in dn]
                if all(fs):                              # all of it lies on the surface
                    self._poly([[lift(f, *c) for f, c in zip(fs, dn)]], [f[4] for f in fs], s[2], op)
                    continue
            # it runs over the edge: clip it face by face and join the pieces
            q = _ccw(pts)
            parts = [q] if _convex(q) else _triangles(q)
            pieces, at, hit = [], {}, []
            for f in ch:
                b = f[1]
                if max(xs) < b[0] or min(xs) > b[2] or max(ys) < b[1] or min(ys) > b[3]:
                    continue
                for t in parts:
                    c = clip(f[0], t)
                    if len(c) < 3:
                        continue
                    ks = []
                    for p in c:
                        k = (round(p[0], 6), round(p[1], 6))
                        if k not in at:
                            at[k] = lift(f, *p)
                        ks.append(k)
                    pieces.append(ks); hit.append(f[4])
            if pieces:
                self._poly([[at[k] for k in lp] for lp in loops(pieces)], hit, s[2], op)

    def cover(self, zlo, zhi, mat, center=(0.0, 0.0), opacity=None):
        """Paint the band zlo(angle) < z < zhi(angle) round the sides."""
        B = self.B
        pieces, at, hit = [], {}, []
        nsub = {}
        for f in self.polys:
            if not f[4]:
                continue
            v = f[0] if f[6] else f[0][::-1]             # as built: bottom edge, then top edge back
            a0, a1, b1, b0 = (B[i] for i in v)
            j = v[0] % self.n
            if j not in nsub:                             # samples per column: one every 3 degrees or so
                t0 = math.atan2(a0[1] - center[1], a0[0] - center[0]); t1 = math.atan2(a1[1] - center[1], a1[0] - center[0])
                nsub[j] = max(1, min(24, math.ceil(abs(math.degrees((t1 - t0 + math.pi) % (2 * math.pi) - math.pi)) / 3)))
            m = nsub[j]
            lo, hi, some = [], [], False
            ts = [i / m for i in range(m + 1)]
            for P, Q in ((a0, a1), (b0, b1)):            # and where a border crosses into the next row
                for fn in (zlo, zhi):
                    ts += _cuts(P, Q, fn, center, m)
            for t in sorted(set(ts)):
                P0, P1 = _lerp(a0, a1, t), _lerp(b0, b1, t)
                if abs(P1[2] - P0[2]) < 1e-9:
                    lo.append(P0); hi.append(P0); continue
                vl, vh = (0.0 if v < 2e-3 else 1.0 if v > 0.998 else v for v in (_cross(P0, P1, zlo, center), _cross(P0, P1, zhi, center)))
                vh = max(vl, vh)
                some = some or vh - vl > 1e-4
                lo.append(_lerp(P0, P1, vl)); hi.append(_lerp(P0, P1, vh))
            if some:
                ks = []
                for p in lo + hi[::-1]:
                    k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
                    at[k] = p
                    if not ks or ks[-1] != k:
                        ks.append(k)
                pieces.append(ks); hit.append(f)
        if pieces:
            self._poly([[at[k] for k in lp] for lp in loops(pieces)], hit, mat, opacity or 1, "cover")

    def band(self, z0, z1, mat, opacity=None):
        """Paint what lies between two heights, on a body built in any direction."""
        pieces, at, hit = [], {}, []
        for f in self.polys:
            ps = [self.B[i] for i in f[0]]
            for z, up in ((z0, 1), (z1, -1)):
                out = []
                for a, b in zip(ps, ps[1:] + ps[:1]):
                    u, v = (a[2] - z) * up, (b[2] - z) * up
                    if u >= 0:
                        out.append(a)
                    if (u < 0) != (v < 0):
                        out.append(_lerp(a, b, u / (u - v)) if a < b else _lerp(b, a, v / (v - u)))
                ps = out
            ks = []
            for p in ps:
                k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
                at[k] = p
                if not ks or ks[-1] != k:
                    ks.append(k)
            if len(set(ks)) > 2:
                pieces.append(ks); hit.append(f)
        if pieces:
            self._poly([[at[k] for k in lp] for lp in loops(pieces)], hit, mat, opacity or 1)

    def _poly(self, lps, hit, mat, op, kind="poly"):
        if lps:
            self.marks.append((kind, [[self.to_w(p) for p in lp] for lp in lps], mat, op, hit[len(hit) // 2][1]))

    def _line(self, run, hit, s):
        if len(run) > 1:
            self.marks.append(("line", [[self.to_w(p) for p in run]], s[2], s[3], hit[len(hit) // 2][1]))

    # light ───────────────────────────────────────────────────────────────
    def gradient(self, light):
        """((x0, y0), (x1, y1), [weights at 0..1]) at unit 1: the linear
        gradient that best follows the surface's shade, or one flat weight."""
        if self._grad is not None:
            return self._grad
        rows, sw = [], 0.0
        for v, N, mat, pid, side, ar, _ in self.polys:
            w = cube(N)
            x = sum(self.S[i][0] for i in v) / len(v); y = sum(self.S[i][1] for i in v) / len(v)
            rows.append((x, y, sum(a * b for a, b in zip(w, light)), ar, w)); sw += ar
        sw = sw or 1.0
        mx = sum(r[0] * r[3] for r in rows) / sw; my = sum(r[1] * r[3] for r in rows) / sw; mk = sum(r[2] * r[3] for r in rows) / sw
        sxx = sum((r[0] - mx) ** 2 * r[3] for r in rows) + 1e-9; syy = sum((r[1] - my) ** 2 * r[3] for r in rows) + 1e-9
        sxy = sum((r[0] - mx) * (r[1] - my) * r[3] for r in rows)
        sxk = sum((r[0] - mx) * (r[2] - mk) * r[3] for r in rows); syk = sum((r[1] - my) * (r[2] - mk) * r[3] for r in rows)
        det = sxx * syy - sxy * sxy
        gx, gy = ((sxk * syy - syk * sxy) / det, (syk * sxx - sxk * sxy) / det) if det > 1e-12 else (0.0, 0.0)
        g = math.hypot(gx, gy)
        flat = tuple(sum(r[4][k] * r[3] for r in rows) / sw for k in range(6))
        if g < 1e-6 or not rows:
            self._grad = (None, None, [flat]); return self._grad
        gx, gy = gx / g, gy / g
        t = [(r[0] - mx) * gx + (r[1] - my) * gy for r in rows]
        lo, hi = min(t), max(t)
        if hi - lo < 1e-6:
            self._grad = (None, None, [flat]); return self._grad
        m = 5
        acc = [[0.0] * 7 for _ in range(m)]
        for r, u in zip(rows, t):                        # soft bins: each face counts towards its two nearest stops
            p = (u - lo) / (hi - lo) * (m - 1)
            i = min(m - 2, int(p)); fr = p - i
            for q, c in ((i, 1 - fr), (i + 1, fr)):
                c *= r[3]
                acc[q][6] += c
                for k in range(6):
                    acc[q][k] += r[4][k] * c
        stops = [tuple(a[k] / a[6] for k in range(6)) if a[6] > 1e-9 * sw else None for a in acc]
        for i in range(m):
            if stops[i] is None:
                stops[i] = next((stops[j] for j in list(range(i - 1, -1, -1)) + list(range(i + 1, m)) if stops[j]), flat)
        self._grad = ((mx + gx * lo, my + gy * lo), (mx + gx * hi, my + gy * hi), stops)
        return self._grad


def _cuts(P, Q, fn, center, m):
    """Where the height fn(angle) passes through the edge P-Q, as 0..1."""
    def g(t):
        f, s, z = _lerp(P, Q, t)
        return z - fn(math.degrees(math.atan2(s - center[1], f - center[0])))
    out = []
    v = [g(i / m) for i in range(m + 1)]
    for i in range(m):
        if v[i] * v[i + 1] < 0:
            a, b = i / m, (i + 1) / m
            for _ in range(14):
                c = (a + b) / 2
                if g(c) * v[i] > 0:
                    a = c
                else:
                    b = c
            out.append((a + b) / 2)
    return out


def _cross(P0, P1, fn, center):
    """Where the edge P0-P1 rises through the height fn(angle), as 0..1."""
    if P1[2] < P0[2]:
        return 1 - _cross(P1, P0, fn, center)

    def above(v):
        f, s, z = _lerp(P0, P1, v)
        return z - fn(math.degrees(math.atan2(s - center[1], f - center[0])))
    if above(0.0) >= 0:
        return 0.0
    if above(1.0) <= 0:
        return 1.0
    a, b = 0.0, 1.0
    for _ in range(12):
        m = (a + b) / 2
        if above(m) < 0:
            a = m
        else:
            b = m
    return (a + b) / 2


def _nrm(a, b, c, d):
    """Normal of a quad from its diagonals (twice its area long)."""
    ux, uy, uz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    vx, vy, vz = d[0] - b[0], d[1] - b[1], d[2] - b[2]
    return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
