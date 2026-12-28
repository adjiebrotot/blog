"""Animated: a train passes through a station while people walk and wait.
Grid: x -3..19 (track direction), y -4..5. Track at y -3..-0.6, platform
y 0..4.4 (top z 0.6), a walking lane at y 1.95, three information panels at
y 2.7 and benches from y 3.3. The loop closes unseen: at t = 0 the train is
in the tunnel, each walker starts over behind a panel, and what they walk
in between is measured in their own strides, so no foot slides."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from math import cos, pi, sin
from models import bench, bin as litter_bin, atm, tree
from motion import stride

TITLE = "Train passing a station"
DESC = ("Isometric station: a train at the platform, people walking both ways, a woman reading on a bench, "
        "a canopy and a departure board.")
UNIT = 24
FRAMES, FPS = 200, 50           # a 4 second loop
SAMPLES = 3                    # integrate the fast window and door edges
STILL_T = 0.45

L = 16
X0, X1 = -1.0, L + 1.0          # the visible track window between the portals
PZ = 0.6                        # platform top
CAR_H = 3.0                     # train body height (a person is about 2.5)


def track(s):
    s.tile(-3, -4.2, 0, L + 6, 9.4, "ground", stroke=False)
    s.tile(X0, -3.2, 0, X1 - X0, 2.8, "gravel")
    for i in range(int(X0), int(X1)):
        s.tile(i + 0.3, -2.9, 0.02, 0.3, 2.2, "wood", stroke=False)
    for r in (-2.5, -1.1):
        s.box(X0, r, 0.0, X1 - X0, 0.1, 0.1, "steel", top="metal")
    for mx in (1.5, 8.5, 15.5):                       # overhead line masts on the far side
        s.box(mx, -4.0, 0, 0.2, 0.2, 4.9, "steel")
        s.box(mx, -3.8, 4.6, 0.2, 2.4, 0.12, "steel")
    # contact wire: s.wire splits it so it layers piece by piece
    s.wire((X0, -1.8, 4.45), (8.6, -1.8, 4.45), sag=0.08, mat="wire", width=1.0)
    s.wire((8.6, -1.8, 4.45), (X1, -1.8, 4.45), sag=0.08, mat="wire", width=1.0)


def portals(s):
    s.box(X0 - 1.4, -4.0, 0, 1.4, 3.8, 4.6, "concrete", top="leaf")
    s.face_mark(X0, -4.0, 0, "r", [("poly", [(0.6, 0), (3.4, 0), (3.4, 3.4), (2.9, 3.9), (1.1, 3.9), (0.6, 3.4)], "navy")])
    s.box(X1, -4.0, 0, 1.4, 3.8, 4.6, "concrete", top="leaf")
    s.face_mark(X1, -0.2, 0, "l", [("rect", 0, 4.2, 1.4, 0.4, ("~", "concrete", 0.85))])


def train(s, t):
    """2 cars travelling +x; every piece is clipped to [X0, X1] so the train
    slides out of one portal and into the other."""
    def cbox(x, y, z, w, d, h, mat, **kw):
        a, b = max(x, X0), min(x + w, X1)
        if b - a > 0.01:
            return s.box(a, y, z, b - a, d, h, mat, snap=False, **kw)
        return None

    def cmarks(on, x0, shapes, y, z):
        out = []
        for sh in shapes:
            a0, a1 = max(x0 + sh[1], X0), min(x0 + sh[1] + sh[3], X1)
            if a1 - a0 > 0.01:
                out.append((sh[0], a0 - X0, sh[2], a1 - a0, sh[4], sh[5]))
        if out:
            s.face_mark(X0, y, z, "l", out, on=on)

    tx = -16.3 + t * 33.4
    for c in range(2):
        x0 = tx + c * 6.5
        y0, d = -2.75, 1.9
        for bx in (0.6, 4.4):                                        # bogies
            b = cbox(x0 + bx, y0 + 0.2, 0.1, 1.0, d - 0.4, 0.3, "navy")  # sits on the rails (top 0.1)
            if b:
                cmarks(b, x0, [("rect", bx + 0.1, 0.03, 0.25, 0.24, "steel"), ("rect", bx + 0.65, 0.03, 0.25, 0.24, "steel")], y0 + d - 0.2, 0.1)
        body = cbox(x0, y0, 0.4, 6.2, d, CAR_H, "white", top="metal")
        if body:
            sh = [("rect", 0, 0, 6.2, 0.25, "steel"), ("rect", 0, 1.05, 6.2, 0.18, "brand"), ("rect", 0, CAR_H - 0.3, 6.2, 0.07, "gold")]
            for dx in (0.6, 4.6):                                    # doors
                sh += [("rect", dx, 0.05, 1.0, 2.5, "panel"), ("rect", dx + 0.1, 1.45, 0.32, 0.8, "glass"),
                       ("rect", dx + 0.58, 1.45, 0.32, 0.8, "glass"), ("rect", dx + 0.49, 0.05, 0.02, 2.5, "steel")]
            for wx in (1.9, 2.85, 3.6):
                sh += [("rect", wx, 1.45, 0.65, 0.8, "glass")]
            cmarks(body, x0, sh, y0 + d, 0.4)
            for rx in (1.6, 3.8):                                    # roof units
                cbox(x0 + rx, y0 + 0.5, 0.4 + CAR_H, 0.9, 0.9, 0.22, "steel", top="metal")
        if c == 1:                                                   # lead car nose, sliding out and in as well
            n = cbox(x0 + 6.2, y0 + 0.1, 0.4, 0.5, d - 0.2, CAR_H - 0.1, "brand")
            if n and x0 + 6.7 < X1:
                s.face_mark(x0 + 6.7, y0 + 0.1, 0.4, "r", [("rect", 0.2, 1.6, d - 0.6, 0.9, "glass"),
                            ("ell", 0.3, 0.6, 0.12, 0.12, "!light_on"), ("ell", d - 0.5, 0.6, 0.12, 0.12, "!light_on"),
                            ("rect", 0, 1.05, d - 0.2, 0.12, "gold")], on=n)
            deep = X0 - x0 - 6.7                                     # still in the tunnel: the front comes out of the dark
            if 0 <= deep < 2:
                k = (1 - deep / 2) ** 2                              # a point that far in is seen through the portal this much higher and further along
                cut = lambda ps: [(min(a + 1.35 + deep, 3.4), min(b + 0.4 + deep, 3.4)) for a, b in ps]
                rect = lambda a, b, w, h: cut([(a, b), (a + w, b), (a + w, b + h), (a, b + h)])
                lamp = lambda a, b: cut([(a + 0.12 * cos(i * pi / 10), b + 0.12 * sin(i * pi / 10)) for i in range(20)])
                sh = [(rect(0, 0, d - 0.2, CAR_H - 0.1), "brand"), (rect(0.2, 1.6, d - 0.6, 0.9), "glass"), (rect(0, 1.05, d - 0.2, 0.12), "gold"),
                      (lamp(0.3, 0.6), "!light_on"), (lamp(d - 0.5, 0.6), "!light_on")]
                s.face_mark(X0, -4.0, 0, "r", [("poly", ps, m, k) for ps, m in sh if min(ps)[0] < 3.39 and min(b for _, b in ps) < 3.39])
            arm = lambda x: (x, y0 + 0.95, 4.45 - 0.83 * abs(x - x0 - 4.6) / 0.6)      # the pantograph, cut off at the portals too
            xs = sorted(min(max(x, X0), X1) for x in (x0 + 4.0, x0 + 4.6, x0 + 5.2))
            if xs[2] - xs[0] > 0.02:
                s.line([arm(x) for i, x in enumerate(xs) if not i or x > xs[i - 1]], "steel", 1.6)


def platform(s):
    p = s.box(X0, 0, 0, X1 - X0, 4.4, PZ, "concrete", top="floor")
    s.face_mark(X0, 0, PZ, "t", [("rect", 0, 0.05, X1 - X0, 0.12, "paper"), ("rect", 0, 0.3, X1 - X0, 0.3, "gold")]
                + [("ell", 0.25 + i * 0.5, 0.45, 0.05, 0.05, ("~", "gold", 0.8)) for i in range(int((X1 - X0) * 2))], on=p)
    s.face_mark(X1, 0, 0, "r", [("rect", 0, 0.1, 4.4, 0.08, ("~", "concrete", 0.8))], on=p)
    s.face_mark(X0, 4.4, 0, "l", [("rect", 0, 0.45, X1 - X0, 0.08, "brand")], on=p)


def canopy(s):
    top = 4.9
    for px in (-0.1, 5.4, 11.4):
        s.box(px, 2.85, PZ + 0.1, 0.24, 0.24, top - PZ - 0.3, "steel")
        s.box(px - 0.1, 2.75, PZ, 0.44, 0.44, 0.1, "metal")
        s.box(px - 0.03, -0.4, top - 0.2, 0.3, 3.55, 0.2, "steel")   # cantilever beam
    # glass roof: translucent so the train behind it stays readable
    s.box(-0.5, -0.6, top, 13.5, 4.2, 0.12, "sky", top="glass", opacity=0.35)
    s.face_mark(-0.5, -0.6, top + 0.12, "t", [("line", [(i * 1.5, 0), (i * 1.5, 4.2)], "steel", 1.2) for i in range(10)]
                + [("line", [(0, 2.1), (13.5, 2.1)], "steel", 1.2)])
    # departure board + clock hanging from the beams, above head height
    s.line([(5.7, 1.0, top), (5.7, 1.0, 4.15)], "steel", 1.4)
    s.line([(7.3, 1.0, top), (7.3, 1.0, 4.15)], "steel", 1.4)
    b = s.box(5.4, 0.9, 3.6, 2.2, 0.2, 0.55, "navy")
    s.face_mark(5.4, 1.1, 3.6, "l", [("rect", 0.12, 0.33, 0.25, 0.12, "!light_on"), ("rect", 0.45, 0.33, 1.5, 0.12, "!pale"),
                                     ("rect", 0.12, 0.12, 0.25, 0.12, "!light_on"), ("rect", 0.45, 0.12, 1.2, 0.12, "!pale")], on=b)
    s.line([(3.2, 1.0, top), (3.2, 1.0, 4.15)], "steel", 1.4)
    s.cylinder(3.2, 1.0, 3.65, 0.3, 0.5, "paper", n=20)


def props(s):
    """Library objects on the platform; returns the benches for seating people."""
    benches = [s.place(bench, 3.8, 3.3, PZ, rot=90, length=1.8),   # rot=90: seats face +y
               s.place(bench, 13.8, 3.3, PZ, rot=90, length=1.8)]
    s.place(litter_bin, 9.0, 3.5, PZ)
    s.place(atm, 14.8, 3.4, PZ, color="brand")                     # ticket machine, screen to +x
    s.place(tree, 15.95, 2.95, PZ, size=0.8)
    return benches


def panel(m, color="brand"):
    """An information panel, its face to +x: 0.3 x 2.2 x 3.5, tall enough to hide someone walking behind it."""
    b = m.box(0, 0, 0, 0.3, 2.2, 3.5, "steel", top="metal")
    m.mark(b, "front", [("rect", 0.12, 0.45, 1.96, 2.35, "paper"), ("rect", 0.12, 2.92, 1.96, 0.42, color),
                        ("rect", 0.3, 3.05, 0.9, 0.16, "!paper"), ("ell", 1.8, 3.13, 0.11, 0.11, "gold"),
                        ("line", [(0.4, 0.8), (0.9, 1.3), (0.9, 2.0), (1.5, 2.45)], "coral", 2.2),
                        ("line", [(0.35, 2.2), (1.2, 1.55), (1.85, 1.55)], "teal", 2.2),
                        ("line", [(0.55, 1.75), (1.35, 0.9), (1.85, 0.9)], "gold", 2.2)]
           + [("ell", x, y, 0.07, 0.07, "navy") for x, y in ((0.4, 0.8), (0.9, 1.78), (1.5, 2.45), (1.85, 1.55), (1.35, 0.9))])


PANELS = (1.7, 8.4, 15.1)       # the middle of each panel (x)


def people(s, t, benches):
    # a woman reading on a bench, a man waiting by the ticket machine
    s.person_at(benches[0].anchor("seat", 1), hair_style="bun", hair="hair2", top="teal", outfit="cardigan",
                inner="paper", skin="skin2", eyes="happy", blush=True, holding="book", idle=t)
    s.person(13.95, 3.5, PZ, facing="r", hair_style="sidepart", hair="hair1", top="navy", outfit="suit", inner="shirt",
             tie="gold", skin="skin3", pose="phone", idle=t + 0.4, beat=2 * t)
    behind = [x - 0.75 for x in PANELS]                             # seen from here, this is the lane right behind each panel
    way = behind[1] - behind[0]
    s.person_center(behind[0] + way * t, 1.95, PZ, facing="r", gait=way * t / stride(), hair_style="spiky", hair="hair4",
                    top="coral", outfit="shirt", skin="skin1", carry="suitcase", carry_color="sky")
    u = (t + 0.5) % 1                                               # half a loop later, so the two never share a panel
    s.person_center(behind[2] - way * u, 1.95, PZ, facing="ul", gait=way * u / stride(), hair_style="long", hair="hair3",
                    top="pale", outfit="suit", inner="shirt", skin="skin3", carry="briefcase", carry_color="navy")


def build(s, t=0.45):
    track(s); portals(s); train(s, t); platform(s); canopy(s)
    benches = props(s)
    for i, x in enumerate(PANELS):
        s.place(panel, x + 1.1, 2.7, PZ, rot=90, color=("brand", "teal", "brand")[i])
    people(s, t, benches)


if __name__ == "__main__":
    from iso import write_gif, write_pair
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    print(write_pair(lambda s: build(s, STILL_T), "train-station-still", out, unit=UNIT, snap=None, title=TITLE, desc=DESC))
    if "--gif" in sys.argv:
        print(write_gif(build, "train-station", out, frames=FRAMES, fps=FPS, samples=SAMPLES, unit=UNIT, title=TITLE))
