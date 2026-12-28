"""Animated: a food stall on a rainy night. Nobody walks; everything lives:
steam rises from the pot, rain falls behind and in front of things and opens
rings on the pavement, people breathe, shift their weight and blink, and a
girl waves. Every motion is a phase that goes up by a whole number over the
loop, so the last frame runs into the first (see motion.py).
Grid: pavement x 0..9, y 0..6; the cart runs along x at y 1.2..2.4."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from models import food_cart, street_lamp
from motion import rain
from smooth import clip, disc

TITLE = "A food stall in the rain"
DESC = "Isometric food stall on a rainy night: steam rises from the pot, a seller holds a plate, customers wait and a girl waves."
UNIT = 30
FRAMES, FPS = 150, 50                    # a 3 second loop


def ground(s):
    pave = s.box(0, 0, -0.12, 9, 6, 0.12, "concrete")
    s.mark(pave, "top", [("line", [(i, 0), (i, 6)], ("~", "concrete", 0.93), 0.7) for i in range(1, 9)]
           + [("line", [(0, j), (9, j)], ("~", "concrete", 0.93), 0.7) for j in range(1, 6)])
    for r in (1.5, 1.05, 0.6):           # the lamp's light on the wet stones
        pool = clip([p[:2] for p in disc(1.72, 0.95, 0, r, 32)], [(0, 0), (9, 0), (9, 6), (0, 6)])
        s.poly([(x, y, 0) for x, y in pool], "!light_on", stroke=False, opacity=0.13, snap=False)


def build(s, t=0.1):
    ground(s)
    s.place(street_lamp, 1.0, 0.7, height=4.2)
    cart = s.place(food_cart, 3.2, 1.2, rot=90, mirror=True, steam=t)
    s.person_at(cart.anchor("seller"), hair_style="hijab", hair="teal", top="paper", outfit="apron", inner="coral",
                skin="skin2", pose="hold", holding="plate", mouth="grin", idle=t, beat=2 * t)
    s.person(5.0, 3.6, facing="ur", hair_style="cap", hat="red", hair="hair1", top="purple", outfit="tee", skin="skin4", idle=t + 0.3)
    s.person(1.9, 2.9, facing="r", hair_style="curly", hair="hair1", top="gold", outfit="hoodie", skin="skin3", idle=t + 0.55)
    s.person(0.6, 2.9, facing="r", hair_style="bob", hair="hair2", top="sky", outfit="tee", skin="skin1", idle=t + 0.8)
    s.person(7.9, 3.3, facing="l", h=0.72, hair_style="bun", hair="hair1", top="coral", outfit="dress", skin="skin2",
             pose="wave", mouth="grin", blush=True, idle=t + 0.15, beat=4 * t)
    under_roof = lambda x, y: 3.55 if 3.0 < x < 6.0 and 0.98 < y < 2.62 else 0.0
    rain(s, (0.1, 0.1, 8.9, 5.9), t, drops=44, top=6.2, falls=2, floor=under_roof)


if __name__ == "__main__":
    from iso import write_gif, write_pair
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    print(write_pair(build, "rainy-stall", out, unit=UNIT, snap=None, title=TITLE, desc=DESC))
    if "--gif" in sys.argv:
        print(write_gif(build, "rainy-stall", out, frames=FRAMES, fps=FPS, unit=UNIT, title=TITLE))
