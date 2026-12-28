"""
motion.py - how things move in an animated scene (see SKILL.md, "Animation").

Everything here is a function of a PHASE: a number whose whole part does not
matter (0.25, 1.25 and -0.75 are the same moment), so a loop closes by itself
when each phase goes up by a whole number over the loop.

  person(gait=c)   a walk cycle: c = cycles walked so far (one cycle is two
                   steps). The planted foot stays put on the floor only if the
                   person also travels stride(h) units per cycle:
                       d = 1.4 * seconds * t                  # units walked
                       s.person(x0 + d, y, gait=d / stride(), ...)
  person(idle=c)   standing or sitting: breathing, a slow shift of weight and
                   one blink per cycle (a cycle lasts about 3 to 4 seconds)
  person(beat=c)   the arms of a pose at work: a waving hand (one swing per
                   cycle, about 0.75 s), a cheer, a nod to the phone
  ease, pulse, steam, rain   building blocks for props and weather
"""
import math

TAU = 2 * math.pi

# ── the walk cycle, for one leg (h = 1) ─────────────────────────────────────
# Phase 0: the heel lands in front. 0..STANCE the foot is on the floor and the
# body passes over it: landing on the heel, flat, rolling off over the ball.
# STANCE..1 it swings forward. The other leg runs half a cycle later.
STANCE = 0.60
REACH = 0.31                                     # the foot lands this far in front of the hip
STRIDE = 1.30                                    # units travelled in one cycle
_HEEL, _BALL = (-0.10, -0.10), (0.19, -0.10)     # from the ankle to where the shoe touches the floor
_LAND, _PUSH = 0.30, 0.75                        # toe up on landing, heel up on leaving (radians)


def stride(h=1.0):
    """How far a person of height h travels in one gait cycle, in units."""
    return STRIDE * h


def _planted(p):
    """The ankle (forward of the hip, above the floor) and the shoe's pitch
    (toe down is positive) while the foot is on the floor. The point that
    touches the floor moves back at exactly the walking speed."""
    s, x = p / STANCE, REACH - STRIDE * p
    if s < 0.18:
        th, (px, pz) = -_LAND * (1 - s / 0.18) ** 2, _HEEL
    elif s > 0.55:
        th, (px, pz) = _PUSH * ((s - 0.55) / 0.45) ** 2, _BALL
    else:
        return x, 0.10, 0.0
    c, n = math.cos(th), math.sin(th)
    return x + px - (px * c + pz * n), -(-px * n + pz * c), th


def foot(p):
    """(ankle forward of the hip, ankle height, shoe pitch) at any phase."""
    p %= 1.0
    if p < STANCE:
        return _planted(p)
    e, w = 1e-4, 1 - STANCE
    s = (p - STANCE) / w
    a, a_ = _planted(STANCE), _planted(STANCE - e)
    b, b_ = _planted(0.0), _planted(e)
    h00, h10 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s        # one smooth curve that leaves and lands
    h01, h11 = 3 * s ** 2 - 2 * s ** 3, s ** 3 - s ** 2                    # at the speed the floor has
    x, z, th = (h00 * a[i] + h10 * w * (a[i] - a_[i]) / e + h01 * b[i] + h11 * w * (b_[i] - b[i]) / e for i in range(3))
    return x, z - 0.03 * math.sin(math.pi * s) ** 2, th


# the hips: lowest while both feet are on the floor, highest over the standing leg
_DROP, _BOB, _BOB0 = 0.036, 0.022, 0.04


def hips(p):
    """(sideways shift towards the near side, drop) of the pelvis; p is the near leg's phase."""
    return 0.014 * math.sin(TAU * (p - 0.05)), _DROP + _BOB * math.cos(2 * TAU * (p - _BOB0))


# ── small helpers for scenes ────────────────────────────────────────────────
def ease(t):
    """0..1 -> 0..1, starting and stopping gently."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def pulse(p, start, end, soft=0.1):
    """1 between two phases of a cycle, 0 outside, with soft edges."""
    p = (p - start) % 1.0
    n = (end - start) % 1.0
    return ease(p / soft) if p < soft else 1.0 if p < n - soft else ease((n - p) / soft) if p < n else 0.0


def steam(m, x, y, z, t, r=0.28, rise=0.9, puffs=3, drift=0.12, mat="white", opacity=0.75):
    """Steam rising from (x, y, z): puffs that swell, drift and fade. t: phase;
    one puff's whole life is one cycle, the others follow evenly behind it."""
    for i in range(puffs):
        p = (t + i / puffs) % 1.0
        o = opacity * ease(p / 0.25) * ease((1 - p) / 0.55)
        if o > 0.02:
            m.cloud(x + drift * math.sin(TAU * (p * 0.7 + i / puffs)), y, z + rise * p, r * (0.45 + 0.65 * p ** 0.7), mat=mat, opacity=o)


def rain(s, area, t, drops=60, top=6.0, falls=3, length=1.1, slant=0.16, floor=None, mat="sky", width=1.3, opacity=0.6, splash=True, seed=5):
    """Falling rain over area (x0, y0, x1, y1), from height top to floor(x, y)
    (default 0; give the roof's height under a roof). t: the loop's phase, in
    which each drop falls a whole number of times, about `falls`. Every drop is
    a line in the scene, so it passes behind and in front of things; where it
    lands a small ring opens and fades.
    A drop is a long streak with soft ends. It must be several times longer
    than the way it falls in one frame: short sharp ones look like glitter."""
    x0, y0, x1, y1 = area
    q = lambda i, k: ((i + 1) * k + seed * 0.3819) % 1.0                        # evenly scattered, the same in every frame
    soft = 1 - (1 - opacity) ** (1 / 4)
    for i in range(drops):
        x, y = x0 + (x1 - x0) * q(i, 0.7548776662), y0 + (y1 - y0) * q(i, 0.5698402910)
        z0 = floor(x, y) if floor else 0.0
        n = falls + (i % 3 == 0) - (i % 5 == 0)
        run = (top + length + 1.2 - z0)                                         # a little extra: the ring's time
        d = ((t * n + q(i, 0.3247179572)) % 1.0) * run
        hi, lo = top - max(0.0, d - length), max(z0, top - d)
        if hi > z0 + 0.02 and top - lo > 0.02:
            at = lambda z: (x + slant * (z - z0), y - slant * (z - z0), z)      # leaning across the screen
            s.line([at(hi), at(lo)], mat, width, opacity=[(soft, k) for k in (1.0, 0.76, 0.52, 0.28)], loose=True)
        fade = (d - (top - z0)) / 1.2
        if splash and 0 < fade < 1:
            r = 0.04 + 0.15 * (1 - (1 - fade) ** 2)
            s.line([(x + r * math.cos(a), y + r * math.sin(a), z0 + 0.015) for a in (k * TAU / 14 for k in range(15))], mat, width * 0.7,
                   opacity=opacity * ease(fade / 0.2) * (1 - fade), loose=True)
