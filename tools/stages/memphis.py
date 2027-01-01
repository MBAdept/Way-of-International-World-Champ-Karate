"""Stage "Memphis": own model of the Hernando de Soto Bridge over the
Mississippi, whose two steel arches look like a big M. One stands in the middle
of the closed bridge: by day and at night one looks across to Memphis, at sunset
the other way, west, where the sun goes down at the end of the road.

    /opt/bl/bin/python tools/stages/memphis.py day|evening|night [--scale 0.25] [--samples 48]

--from bank shows the whole bridge from the river bank instead (day, evening).
--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/memphis_<time>.png or memphis_ufer_<time>.png (transparent
sky); paint.py adds the sky and the brushwork. Also writes where the lamps on the
arches are in the picture (memphis_<time>_leds.json, for "leds" in
data/stages.json). Not to scale: moved together for the view of the game. Same
eye point as in sevilla.py.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dojo  # noqa: E402
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from dojo import big_tree, limb, put, ripples  # noqa: E402
from machu_picchu import fitted  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402

SPAN = 160.0                                            # one arch
PANELS = 16
HALF = 13.0                                             # from the axis to the steel on either side
RISE = 59.0
EDGE = 13.0                                             # end of the promenade
# the bridge in the world: right foot of the arches, height of the road, direction
FROM_BANK = ((93.0, 226.0), 20.0, 180 - 12.1)
ON_DECK = ((0.6, -7.0), 0.0, 90 + 7.0)                  # towards Memphis
WESTWARD = ((-0.6, -7.0), 0.0, 90 - 7.0)                # the same place, the other way: everything mirrored
BANK_WATER, DECK_WATER = -3.0, -11.0


# ---------------------------------------------------------------------------
# the bridge; local frame: u along the road, v across, z = 0 on the road
# ---------------------------------------------------------------------------
def chords(u):
    """Height of the upper and lower chord u metres from the first foot (0 .. 2 spans)."""
    k = 0 if u < SPAN else 1
    t = (u - k * SPAN) / SPAN
    low, high = 2.0, 13.0                               # lower at the ends than over the pier in the middle: the M
    foot = (low + (high - low) * t) if k == 0 else (high + (low - high) * t)
    q = 4 * t * (1 - t)
    return foot + (RISE - (low + high) / 2) * q, -9.0 + (RISE - 0.0) * q


def steel(b, close):
    """Both arches with their lattice, hangers and the bracing over the road."""
    n = 2 * PANELS
    w = 1.05 if close else 1.35
    U = [i * SPAN / PANELS for i in range(n + 1)]
    for side in (-1, 1):
        v = side * HALF
        for i in range(n):
            (t0, l0), (t1, l1) = chords(U[i]), chords(U[i + 1] - 1e-6)
            b.bar("steel", (U[i], v, t0), (U[i + 1], v, t1), w)
            b.bar("steel", (U[i], v, l0), (U[i + 1], v, l1), w)
            if (i % PANELS) < PANELS / 2:                                                      # diagonals fall towards the crown
                b.bar("steel", (U[i], v, t0), (U[i + 1], v, l1), w * 0.52)
            else:
                b.bar("steel", (U[i], v, l0), (U[i + 1], v, t1), w * 0.52)
        for i in range(n + 1):
            t, l = chords(min(U[i], 2 * SPAN - 1e-6))
            b.bar("steel", (U[i], v, l), (U[i], v, t), w * 0.60)
            if l > 1.5:
                for d in ((-0.25, 0.25) if close else (0,)):
                    b.bar("cable", (U[i] + d, v, 0.0), (U[i] + d, v, l), 0.10 if close else 0.42)
            if close:                                                                          # plates over the joints
                for z in (t, l):
                    b.extrude("steel2", [(-1.15, -0.62), (1.15, -0.62), (1.15, 0.30), (0.62, 0.85), (-0.62, 0.85), (-1.15, 0.30)], v - 0.60, v + 0.60, U[i], z)
    for i in range(n + 1):                                                                     # over the road from side to side
        t, l = chords(min(U[i], 2 * SPAN - 1e-6))
        if t > 7.5:
            b.bar("steel", (U[i], -HALF, t), (U[i], HALF, t), w * 0.62)
            if i < n and chords(U[i + 1] - 1e-6)[0] > 7.5:
                t1 = chords(U[i + 1] - 1e-6)[0]
                b.bar("steel", (U[i], -HALF, t), (U[i + 1], HALF, t1), w * 0.34)
                b.bar("steel", (U[i], HALF, t), (U[i + 1], -HALF, t1), w * 0.34)
        if l > 9.0:
            b.bar("steel", (U[i], -HALF, l), (U[i], HALF, l), w * 0.50)


def bridge(b, frame, water, close=False):
    """Everything between the banks. Returns the lamps on the upper chords as [world point, 0..1 along the bridge]."""
    (x, y), z, turn = frame
    lamps = []
    with b.push(x, -y, z, turn):
        steel(b, close)
        ends = (-420.0, 2 * SPAN + 420.0)
        b.box("deck", ends[0], ends[1], -HALF + 0.6, HALF - 0.6, -0.9, -0.02 if close else 0.0)
        for v in (-HALF + 0.9, -4.5, 4.5, HALF - 0.9):                                         # girders below
            b.box("steel2", ends[0], ends[1], v - 0.25, v + 0.25, -3.4, -0.9)
        for i in range(2 * PANELS + 1):
            b.box("steel2", i * 10 - 0.25, i * 10 + 0.25, -HALF, HALF, -2.6, -0.9)
        for s in (-1, 1):                                                                      # parapet with a rail on top
            v = s * (HALF - 1.0)
            b.box("rail", ends[0], ends[1], v - 0.06, v + 0.06, 1.12, 1.22)
            if close:                                                                          # open, so that the river can be seen
                b.box("concrete", ends[0], ends[1], v - 0.2, v + 0.2, 0, 0.20)
                for h in (0.42, 0.65, 0.88):
                    b.box("rail", ends[0], ends[1], v - 0.02, v + 0.02, h - 0.018, h + 0.018)
                for i in range(0, 130):
                    b.box("rail", i * 2.5 - 0.05, i * 2.5 + 0.05, v - 0.06, v + 0.06, 0.2, 1.14)
            else:
                b.box("concrete", ends[0], ends[1], v - 0.2, v + 0.2, 0, 0.80)
                for i in range(-42, 75):
                    b.box("rail", i * 10.0 - 0.05, i * 10.0 + 0.05, v - 0.05, v + 0.05, 0.8, 1.14)
        for i, u in enumerate((0.0, SPAN, 2 * SPAN)):                                          # piers of the arches: two shafts on one foot
            for s in (-1, 1):
                b.cyl("concrete", u, s * HALF * 0.92, water - z - 3, -9.0, 4.0, 3.2, 18)
                b.box("concrete", u - 3.6, u + 3.6, s * HALF * 0.92 - 3.2, s * HALF * 0.92 + 3.2, -10.2, -8.4)
            b.box("concrete", u - 2.2, u + 2.2, -HALF * 0.92, HALF * 0.92, water - z - 3, water - z + 5.5)
        for u in [-46.0 * k for k in range(1, 10)] + [2 * SPAN + 46.0 * k for k in range(1, 10)]:   # approach
            for s in (-1, 1):
                b.box("concrete", u - 1.3, u + 1.3, s * 7.5 - 1.5, s * 7.5 + 1.5, water - z - 3, -4.6)
            b.box("concrete", u - 1.5, u + 1.5, -HALF, HALF, -4.8, -3.3)
        for i in range(2 * PANELS + 1):
            t = chords(min(i * SPAN / PANELS, 2 * SPAN - 1e-6))[0]
            for s in (-1, 1):
                p = b.m @ Vector((i * SPAN / PANELS, -s * HALF, t + 0.9))
                lamps.append((p, i / (2.0 * PANELS), s))
                if close or s < 0:                                                         # from the bank only the near side
                    b.ball("led", i * SPAN / PANELS, s * HALF, t + 0.75, 0.30 if close else 0.55, 1, 8)
    return lamps


def canvas(p):
    return 960 + p.x * 1100 / p.y, 660 - (p.z - 1.2) * 1100 / p.y


# ---------------------------------------------------------------------------
# town and river
# ---------------------------------------------------------------------------
def tower(b, x, y, w, d, h, mat, r, night, base=-1.0, crown=0):
    """High-rise with rows of windows."""
    with b.push(x, -y, base, r.uniform(-9, 9)):
        b.box(mat, -w / 2, w / 2, -d / 2, d / 2, 0, h)
        if crown == 1:
            b.box(mat, -w * 0.36, w * 0.36, -d * 0.36, d * 0.36, h, h * 1.12)
            b.cyl("roof", 0, 0, h * 1.12, h * 1.27, w * 0.40, 0.2, 4, 45, 405, False)
        elif crown == 2:
            b.box(mat, -w * 0.30, w * 0.30, -d * 0.3, d * 0.3, h, h + 5)
            b.bar("steel2", (0, 0, h + 5), (0, 0, h + 19), 0.6)
        else:
            b.box("roof", -w * 0.28, w * 0.2, -d * 0.28, d * 0.28, h, h + 3.2)
        nu, nz = max(3, int(w / 3.4)), max(3, int(h / 4.0))
        for i in range(nu):
            for k in range(nz):
                u, z = -w / 2 + (i + 0.5) * w / nu, 2.2 + k * (h - 3) / nz
                on = r.random() < (0.46 if night else 0.0)
                m = r.choice(["lit", "lit", "lit2"]) if on else "glass"
                b.box(m, u - w / nu * 0.31, u + w / nu * 0.31, d / 2 - 0.1, d / 2 + 0.12, z, z + (h - 3) / nz * 0.56)
        for i in range(max(2, int(d / 4))):                                                    # the side that faces the river
            for k in range(nz):
                v, z = -d / 2 + (i + 0.5) * d / max(2, int(d / 4)), 2.2 + k * (h - 3) / nz
                m = "lit" if night and r.random() < 0.4 else "glass"
                b.box(m, -w / 2 - 0.12, -w / 2 + 0.1, v - 1.1, v + 1.1, z, z + (h - 3) / nz * 0.56)


def pyramid(b, x, y, half, h, night, base=-1.0):
    """The steel pyramid at the foot of the bridge."""
    with b.push(x, -y, base, 21):
        b.box("concrete", -half * 1.04, half * 1.04, -half * 1.04, half * 1.04, 0, 5)
        c = [(-half, half), (half, half), (half, -half), (-half, -half)]
        b._add("panel", [(u, v, 5) for u, v in c] + [(0, 0, h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
        for u, v in c:
            b.bar("led2" if night else "steel2", (u, v, 5), (0, 0, h), 0.9)
        for k in range(1, 9):                                                                  # seams of the panels
            q = 1 - k / 9
            z = 5 + (h - 5) * k / 9 + 0.1
            for (u0, v0), (u1, v1) in zip(c, c[1:] + c[:1]):
                b.bar("steel2", (u0 * q, v0 * q, z), (u1 * q, v1 * q, z), 0.28)
        b.box("concrete", -half * 0.32, half * 0.32, half * 0.9, half * 1.22, 0, 11)
        b.box("lit" if night else "glass", -half * 0.27, half * 0.27, half * 1.22, half * 1.23, 1, 9)


def bank(b, pts, z, mat="grass"):
    n = len(pts)
    b._add(mat, [(x, -y, z) for x, y in pts] + [(x, -y, z - 12) for x, y in pts], [tuple(range(n))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])


def woods(mats, spots, low, high, seed):
    """Rows of round trees; spots = [(x0, y0, x1, y1, number, spread)]."""
    r = random.Random(seed)
    lumps = [(0, 0, 0.5, 0.62)] + [(r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), r.uniform(0.25, 0.85), r.uniform(0.28, 0.42)) for _ in range(8)]

    def crown(q):
        lx, ly, lz, s = q.choice(lumps)
        p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized()
        return (lx + p.x * s, ly + p.y * s, max(0.02, lz + p.z * s)), tuple(p)

    kinds = [leaves("wood%d" % i, mats[m], 1500, 0.055, crown, 30 + i) for i, m in enumerate(("leaf", "leaf2", "leaf3"))]
    for x0, y0, x1, y1, n, wide in spots:
        for _ in range(n):
            t = r.random()
            s = r.uniform(low, high)
            put(r.choice(kinds), x0 + (x1 - x0) * t + r.uniform(-wide, wide), y0 + (y1 - y0) * t + r.uniform(0, wide) * 2, -2.0, s, r.uniform(0, 6), r.uniform(0.75, 1.1))


def steamer(b, x, y, z, turn, s, night):
    """River steamer: three decks, two chimneys, a red paddle wheel at the stern."""
    lit = "lit" if night else "glass"
    with b.push(x, -y, z, turn):
        def box(m, u0, u1, v0, v1, z0, z1):
            b.box(m, u0 * s, u1 * s, v0 * s, v1 * s, z0 * s, z1 * s)
        b.extrude("hull", [(-17 * s, 0.9 * s), (-15.5 * s, -0.8 * s), (15 * s, -0.8 * s), (19 * s, 1.1 * s)], -3.6 * s, 3.6 * s)
        for k, (u0, u1, z0) in enumerate(((-15, 15.5, 1.0), (-14, 13, 3.9), (-11, 8.5, 6.7))):
            v = 3.7 - 0.25 * k
            box("white", u0 - 0.8, u1 + 0.8, -v, v, z0, z0 + 0.22)
            box("white", u0 + 1.6, u1 - 2.2, -v + 1.3, v - 1.3, z0 + 0.2, z0 + 2.8)
            n = int((u1 - u0) / 1.9)
            for i in range(n + 1):
                u = u0 - 0.5 + i * (u1 - u0 + 1.0) / n
                box("white", u - 0.07, u + 0.07, v - 0.16, v, z0, z0 + 2.9)
                if 0 < i < n - 1:
                    box(lit, u + 0.55, u + 1.35, v - 1.31, v - 1.24, z0 + 0.85, z0 + 2.2)
            for h in (0.55, 1.0):
                box("white", u0 - 0.6, u1 + 0.6, v - 0.12, v - 0.04, z0 + h, z0 + h + 0.09)
            box("red", u0 - 0.7, u1 + 0.7, v - 0.05, v + 0.03, z0 + 2.62, z0 + 2.90)             # painted edge
            if night:
                for i in range(int((u1 - u0) / 0.8)):
                    b.ball("bulb", (u0 + i * 0.8) * s, (v + 0.06) * s, (z0 + 2.55) * s, 0.13 * s, 1, 6)
        box("white", -12, 9.3, -3.3, 3.3, 9.5, 9.72)
        box("white", 2.0, 6.0, -1.5, 1.5, 9.7, 12.0)                                             # wheelhouse
        box(lit, 2.3, 5.7, 1.5, 1.56, 10.4, 11.6)
        box("red", 1.6, 6.4, -1.9, 1.9, 12.0, 12.25)
        for v in (-1.9, 1.9):                                                                  # chimneys with crowns
            b.cyl("black", 8.0 * s, v * s, 9.5 * s, 17.0 * s, 0.52 * s, n=14)
            b.cyl("black", 8.0 * s, v * s, 17.0 * s, 17.9 * s, 0.52 * s, 0.95 * s, 10)
            b.cyl("red", 8.0 * s, v * s, 14.6 * s, 15.1 * s, 0.56 * s, n=14)
        b.bar("steel2", (8.0 * s, -1.9 * s, 15.6 * s), (8.0 * s, 1.9 * s, 15.6 * s), 0.2 * s)
        for v in (-2.6, 0.0, 2.6):                                                             # the wheel
            rim, inner = [(3.0 * s * math.cos(a), 3.0 * s * math.sin(a)) for a in (2 * math.pi * i / 24 for i in range(24))], [(2.6 * s * math.cos(a), 2.6 * s * math.sin(a)) for a in (2 * math.pi * i / 24 for i in range(24))]
            b.frame("red", rim, inner, (v - 0.12) * s, (v + 0.12) * s, -18.8 * s, 2.5 * s)
            for i in range(12):
                a = 2 * math.pi * i / 12
                b.bar("red", (-18.8 * s, v * s, 2.5 * s), ((-18.8 + 2.9 * math.cos(a)) * s, v * s, (2.5 + 2.9 * math.sin(a)) * s), 0.16 * s)
        for i in range(12):
            a = 2 * math.pi * i / 12
            b.bar("red", ((-18.8 + 2.7 * math.cos(a)) * s, -2.7 * s, (2.5 + 2.7 * math.sin(a)) * s), ((-18.8 + 2.7 * math.cos(a)) * s, 2.7 * s, (2.5 + 2.7 * math.sin(a)) * s), 0.42 * s)
        box("white", -19.2, -15, -3.3, -3.0, 2.2, 2.7)
        box("white", -19.2, -15, 3.0, 3.3, 2.2, 2.7)


def barges(b, x, y, z, turn, night):
    """Push boat with six lighters."""
    r = random.Random(3)
    with b.push(x, -y, z, turn):
        for i in range(3):
            for v in (-5.4, 5.4):
                b.box("rust" if (i + (v > 0)) % 2 else "hull2", i * 27 + 0.3, i * 27 + 26, v - 5, v + 5, -1, 1.9)
                b.roof("coal" if i != 1 else "sand", i * 27 + 2, i * 27 + 24.5, [(v - 4.3, 1.8), (v - 0.5, 3.6 + r.uniform(-0.3, 0.4)), (v + 4.3, 1.8)])
        b.box("hull2", -26, -1.5, -5, 5, -1, 2.4)
        for k, (u0, u1, w) in enumerate(((-23, -5, 4.2), (-21, -7, 3.6), (-17, -9, 3.0))):
            b.box("white", u0, u1, -w, w, 2.4 + 2.9 * k, 5.2 + 2.9 * k)
            for i in range(int((u1 - u0) / 2.4)):
                b.box("lit" if night else "glass", u0 + 0.7 + i * 2.4, u0 + 2.0 + i * 2.4, w, w + 0.06, 3.5 + 2.9 * k, 4.6 + 2.9 * k)
        b.cyl("black", -19, 0, 8.2, 13.5, 0.7, n=10)


# ---------------------------------------------------------------------------
# people; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
def person(b, x, y, turn, r, plays=None, child=False, z=0.0, sits=False):
    """Jeans, checked shirts, summer dresses, caps and hats with a wide brim."""
    tone = r.choice(["skin1", "skin2", "skin3", "skin4"])
    hair = r.choice(["hair1", "hair1", "hair2", "hair3"])
    h = r.uniform(0.95, 1.05) * (0.64 if child else 1.0)
    woman = r.random() < 0.5
    dress = woman and not plays and r.random() < 0.5
    shirt = r.choice(["plaid1", "plaid2", "plaid3", "shirt1", "shirt2", "shirt3"]) if not plays else r.choice(["plaid1", "plaid2", "plaid3", "shirt1"])
    pants = r.choice(["jeans", "jeans", "jeans2", "khaki"]) if not plays else r.choice(["jeans", "jeans2"])
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            for s in (-0.10, 0.10):
                tube(b, pants, (s, 0, 0.92 * h), (s * 1.5, 0.45 * h, 0.94 * h), 0.09 * h, 0.075 * h)
                tube(b, pants, (s * 1.5, 0.45 * h, 0.94 * h), (s * 1.5, 0.42 * h, 0.52 * h), 0.072 * h, 0.06 * h)
                b.box("boot", s * 1.5 - 0.05, s * 1.5 + 0.05, 0.36 * h, 0.64 * h, 0.44 * h, 0.54 * h)
        elif dress:
            b.cyl(shirt, 0, 0, 0.52 * h, 0.98 * h, 0.27 * h, 0.13 * h, 14)
            for s in (-0.08, 0.08):
                tube(b, tone, (s, 0, 0.06), (s, 0, 0.56 * h), 0.040 * h, 0.055 * h)
                b.box("boot", s - 0.045, s + 0.045, -0.07, 0.15 * h, 0, 0.12 if r.random() < 0.6 else 0.06)
        else:
            for s in (-0.10, 0.10):
                tube(b, pants, (s * 1.15, 0, 0.06), (s * 0.9, 0, 0.92 * h), 0.072 * h, 0.095 * h)
                b.box("boot", s * 1.15 - 0.05, s * 1.15 + 0.05, -0.08, 0.18 * h, 0, 0.09)
            b.cyl("belt", 0, 0, 0.90 * h, 0.945 * h, 0.158 * h, 0.158 * h, 12)
        b.cyl(shirt, 0, 0, 0.93 * h, 1.18 * h, 0.150 * h, 0.180 * h, 12)
        b.cyl(shirt, 0, 0, 1.18 * h, 1.41 * h, 0.180 * h, 0.10 * h, 12)
        b.cyl(tone, 0, 0, 1.38 * h, 1.50 * h, 0.055 * h, n=8)
        b.ball(tone, 0, 0.012, 1.58 * h, 0.100 * h, 1.22, 12)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if woman:
            b.ball(hair, 0, -0.07, 1.50 * h, 0.10 * h, 1.5, 10)
        elif r.random() < 0.35 and not child:
            b.ball(hair, 0, 0.055, 1.50 * h, 0.070 * h, 1.15, 10)                                # beard
        q = r.random()
        if q < (0.8 if plays else 0.38):                                                       # hat with turned-up sides
            hat = r.choice(["felt1", "felt2", "straw"])
            b.cyl(hat, 0, 0, 1.660 * h, 1.675 * h, 0.17 * h, 0.17 * h, 16)
            for s in (-1, 1):
                b.ball(hat, s * 0.165 * h, 0, 1.69 * h, 0.075 * h, 0.55, 8)
            b.cyl(hat, 0, 0, 1.67 * h, 1.80 * h, 0.112 * h, 0.088 * h, 14)
            b.cyl("belt", 0, 0, 1.675 * h, 1.70 * h, 0.115 * h, 0.113 * h, 14)
        elif q < 0.62 and not plays:                                                           # baseball cap
            cap = r.choice(["cap1", "cap2", "plaid1"])
            b.ball(cap, 0, 0, 1.64 * h, 0.113 * h, 0.95, 12, True)
            b.box(cap, -0.065 * h, 0.065 * h, 0.08 * h, 0.20 * h, 1.645 * h, 1.665 * h)
        hands = {"banjo": ((0.44, 0.20, 1.22), (-0.10, 0.28, 1.05)), "guitar": ((0.48, 0.20, 1.24), (-0.10, 0.28, 1.05)), "mandolin": ((0.34, 0.22, 1.24), (-0.06, 0.28, 1.10)),
                 "fiddle": ((0.40, 0.24, 1.36), (-0.24, 0.34, 1.28)), "bass": ((0.19, 0.34, 1.52), (0.08, 0.42, 0.98))}.get(plays)
        for i, s in enumerate((1, -1)):
            hand = hands[i] if hands else (s * 0.17, 0.36, 0.98) if sits else [(s * 0.25, 0.08, 0.84), (s * 0.05, 0.30, 1.18), (s * 0.25, 0.08, 0.84), (s * 0.30, 0.10, 1.78 if s > 0 else 0.84)][int(q * 3.99)]
            elbow = (s * (0.31 if hands else 0.27) * h, 0.04 * h, 1.12 * h)
            hand = tuple(c * h for c in hand)
            sleeve = r.random() < 0.6 or plays
            tube(b, shirt, (s * 0.155 * h, 0, 1.345 * h), elbow, 0.062 * h, 0.052 * h)
            tube(b, shirt if sleeve else tone, elbow, hand, 0.050 * h if sleeve else 0.042 * h, 0.036 * h)
            b.ball(tone, *hand, 0.045 * h, 1.0, 8)
        if plays == "banjo":
            b.extrude("hide", disc(0.165, 22), 0.24, 0.30, -0.10, 1.03 * h)
            b.frame("steel2", disc(0.185, 22), disc(0.160, 22), 0.22, 0.31, -0.10, 1.03 * h)
            b.bar("wood2", (0.04, 0.27, 1.07 * h), (0.60, 0.22, 1.27 * h), 0.042)
            b.box("wood2", 0.58, 0.70, 0.20, 0.24, 1.25 * h, 1.32 * h)
        elif plays in ("guitar", "mandolin"):
            k = 1.0 if plays == "guitar" else 0.62
            b.extrude("wood", disc(0.205 * k, 20), 0.20, 0.31, -0.17 * k, 1.00 * h)
            b.extrude("wood", disc(0.155 * k, 20), 0.205, 0.305, 0.06 * k, 1.05 * h)
            b.extrude("black", disc(0.050 * k, 12), 0.305, 0.315, 0.0, 1.04 * h)
            b.bar("wood2", (0.12 * k, 0.28, 1.07 * h), (0.68 * k, 0.24, 1.28 * h), 0.045)
        elif plays == "fiddle":
            for u, w in ((0.13, 0.075), (0.24, 0.062)):
                b.ball("wood", u, 0.20, 1.40 * h, w, 0.5, 10)
            b.bar("wood2", (0.26, 0.21, 1.41 * h), (0.46, 0.25, 1.38 * h), 0.03)
            b.bar("wood2", (-0.28, 0.35, 1.26 * h), (0.34, 0.24, 1.47 * h), 0.016)
        elif plays == "bass":
            for z0, w in ((0.48, 0.30), (0.98, 0.225)):
                b.extrude("wood", [(p * 1.0, q2 * 1.08) for p, q2 in disc(w, 24)], 0.26, 0.46, 0.08, z0)
            b.box("wood", -0.09, 0.25, 0.27, 0.45, 0.5, 1.0)
            b.bar("wood2", (0.08, 0.48, 0.75), (0.15, 0.40, 1.78), 0.055)
            b.box("wood2", 0.10, 0.20, 0.35, 0.43, 1.76, 1.94)
            b.bar("steel2", (0.08, 0.36, 0.2), (0.08, 0.36, 0.0), 0.03)


def group(b, r, spots, z=0.0):
    for px, y, n in spots:
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.62, 0.85), y + r.uniform(-0.35, 0.35)
            person(b, x, d, look_at_viewer(x, d) + r.uniform(-26, 26), r, child=r.random() < 0.22, z=z)


def bale(b, x, y, z, turn=0):
    with b.push(x, -y, z, turn):
        b.box("hay", -0.55, 0.55, -0.27, 0.27, 0, 0.46)
        for u in (-0.27, 0.27):
            b.box("rope", u - 0.012, u + 0.012, -0.28, 0.28, -0.0, 0.468)


BAND = ("fiddle", "banjo", "bass", "guitar", "mandolin")


def string_lights(b, points, night, step=0.42, sag=0.45):
    """Bulbs on a sagging wire between the points."""
    for p, q in zip(points, points[1:]):
        n = max(3, int((Vector(q) - Vector(p)).length / step))
        last = None
        for i in range(n + 1):
            t = i / n
            c = tuple(p[k] + (q[k] - p[k]) * t for k in range(2)) + (p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t),)
            if last:
                b.bar("black", last, c, 0.018)
            b.ball("bulb" if night else "white", c[0], c[1], c[2] - 0.05, 0.045 if step < 0.5 else 0.075, 1.2, 7)
            last = c


# ---------------------------------------------------------------------------
# level 13 and 14: the promenade on the bank
# ---------------------------------------------------------------------------
def lamp_post(b, x, y, night, h=3.3):
    with b.push(x, -y):
        b.cyl("iron", 0, 0, 0, 0.45, 0.16, 0.10, 10)
        b.cyl("iron", 0, 0, 0.45, h, 0.055, 0.045, 10)
        b.bar("iron", (-0.34, 0, h - 0.1), (0.34, 0, h - 0.1), 0.05)
        for u in (-0.34, 0.34):
            b.cyl("iron", u, 0, h - 0.14, h - 0.02, 0.03, 0.08, 8)
            b.ball("globe", u, 0, h + 0.12, 0.155, 1.05, 14)


def promenade(b, night):
    r = random.Random(21)
    b._add("cobble", [(-40, 8, 0), (40, 8, 0), (40, -EDGE + 0.35, 0), (-40, -EDGE + 0.35, 0)], [(0, 3, 2, 1)])
    b.box("concrete", -40, 40, -EDGE - 0.3, -EDGE + 0.36, -4.5, 0.13)                            # edge stones and river wall
    for x in range(-30, 31, 2):                                                                # railing
        b.box("iron", x - 0.035, x + 0.035, -EDGE - 0.02, -EDGE + 0.05, 0.13, 1.08)
        b.ball("iron", x, -EDGE + 0.015, 1.10, 0.055, 1, 8)
    for z in (0.38, 0.62, 0.86):
        b.box("iron", -30, 30, -EDGE, -EDGE + 0.03, z - 0.012, z + 0.012)
    b.box("iron", -30, 30, -EDGE - 0.02, -EDGE + 0.05, 1.03, 1.07)
    for px in (60, 640, 1250, 1905, 2420, -250):
        lamp_post(b, at(px, EDGE - 0.15), EDGE - 0.15, night)
    # the band on a wooden stage between posts with a string of lights
    x0, x1, y0, y1 = at(1385, 11.6), at(1815, 11.6), 10.6, 12.6
    b.box("plank", x0, x1, -y1, -y0, 0.0, 0.30)
    for i in range(int((x1 - x0) / 0.5) + 1):
        b.box("wood", x0 + i * 0.5, x0 + i * 0.5 + 0.012, -y0, -y0 + 0.012, 0.0, 0.30)
    posts = [(x0 + 0.08, -y0 - 0.1), (x0 + 0.08, -y1 + 0.1), (x1 - 0.08, -y1 + 0.1), (x1 - 0.08, -y0 - 0.1)]
    for u, v in posts:
        b.box("wood", u - 0.045, u + 0.045, v - 0.045, v + 0.045, 0.3, 2.95)
    string_lights(b, [(u, v, 2.92) for u, v in posts] + [(posts[0][0], posts[0][1], 2.92)], night)
    for k, what in enumerate(BAND):
        x, y = x0 + 0.62 + k * (x1 - x0 - 1.24) / 4, 11.7 + 0.28 * (k % 2)
        person(b, x, y, look_at_viewer(x, y) + (14, 6, 0, -8, -16)[k], r, what, z=0.30)
    bale(b, x0 - 0.75, 11.3, 0, 12)
    bale(b, x1 + 0.85, 11.4, 0, -20)
    person(b, x0 - 0.80, 11.25, 8, r, z=0.44, sits=True)
    # barbecue: a barrel smoker, a table, the cook
    x, y = at(430, 11.9), 11.9
    with b.push(x, -y, 0, 8):
        for u in (-0.55, 0.55):
            b.bar("iron", (u, -0.2, 0), (u, 0.0, 0.8), 0.05)
            b.bar("iron", (u, 0.25, 0), (u, 0.0, 0.8), 0.05)
        b.roof("black", -0.75, 0.75, [(0.36 * math.cos(a), 0.92 + 0.36 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))])
        b.box("rust", -0.70, 0.70, 0.30, 0.52, 0.86, 0.89)
        b.cyl("black", 0.55, -0.05, 1.2, 2.05, 0.075, n=10)
        b.bar("steel2", (-0.45, 0.37, 1.02), (0.45, 0.37, 1.02), 0.03)
        b.box("cloth", -2.45, -1.05, -0.35, 0.40, 0.72, 0.80)
        for u in (-2.35, -1.15):
            b.box("wood", u - 0.03, u + 0.03, 0.25, 0.31, 0, 0.72)
        for i in range(7):
            b.ball(("rust", "red", "sand")[i % 3], -2.25 + i * 0.17, 0.1 + 0.07 * (i % 2), 0.84, 0.065, 0.8, 8)
    person(b, at(505, 12.35), 12.35, 12, r)
    group(b, r, ((150, 11.8, 3), (300, 12.4, 1), (900, 12.45, 2), (1130, 12.4, 2), (-120, 11.4, 3), (1960, 11.7, 3), (2230, 11.6, 2)))


def river_bank(b, mats, night):
    water = BANK_WATER
    lamps = bridge(b, FROM_BANK, water)
    bank(b, [(84, 214), (900, 60), (1400, 900), (150, 900), (100, 300)], -0.8)
    bank(b, [(-900, 210), (-232, 292), (-196, 420), (-240, 900), (-1500, 900)], -1.2)
    bank(b, [(-1400, 980), (1500, 980), (1500, 1300), (-1400, 1300)], -1.0)
    pyramid(b, at(1585, 325), 325, 44, 82, night)
    r = random.Random(4)
    for px, y, w, d, h, m, c in ((1745, 430, 26, 22, 62, "stone1", 0), (1812, 390, 20, 20, 78, "stone2", 1), (1880, 450, 34, 24, 98, "stone3", 0), (1948, 385, 22, 20, 56, "brick", 0),
                                 (2010, 430, 26, 22, 112, "stone1", 2), (2085, 400, 30, 22, 70, "stone2", 0), (2160, 440, 28, 24, 90, "brick", 1), (2245, 400, 34, 22, 52, "stone3", 0),
                                 (2330, 420, 24, 20, 74, "stone1", 0), (2440, 400, 36, 22, 46, "brick", 0), (2540, 430, 28, 22, 66, "stone2", 0), (1700, 470, 24, 20, 44, "brick", 0)):
        tower(b, at(px, y), y, w, d, h, m, r, night, crown=c)
    steamer(b, at(130, 100), 100, water, 4, 1.05, night)
    barges(b, at(560, 215), 215, water, 6, night)
    promenade(b, night)
    b._add("water", [(-1500, -EDGE, water), (1600, -EDGE, water), (1600, -1500, water), (-1500, -1500, water)], [(0, 3, 2, 1)])
    b.finish(mats, "")
    woods(mats, [(-560, 262, -238, 303, 90, 9), (-240, 320, -215, 850, 60, 14), (108, 224, 470, 158, 70, 6), (125, 300, 180, 850, 50, 14), (170, 262, 520, 215, 60, 12)], 11, 19, 5)
    woods(mats, [(-1100, 1000, 1200, 1000, 330, 24)], 22, 36, 6)
    dojo.g = lambda x, y: 0.0
    big_tree("oak1", mats, ("leaf", "leaf2", "leaf3"), at(-420, 12.0), 12.0, (0.42, 0.0), 8.8, 5, 15000, 0.075)
    big_tree("oak2", mats, ("leaf", "leaf2", "leaf3"), at(2390, 12.2), 12.2, (-0.36, 0.0), 8.4, 9, 14000, 0.075)
    return lamps


# ---------------------------------------------------------------------------
# level 15: on the bridge
# ---------------------------------------------------------------------------
def truck(b, x, y, turn, paint, night):
    """Old pickup."""
    with b.push(x, -y, 0, turn):
        b.box(paint, -2.4, 2.35, -0.92, 0.92, 0.48, 0.98)
        b.extrude(paint, [(-0.45, 0.98), (1.15, 0.98), (0.72, 1.72), (-0.32, 1.72)], -0.84, 0.84)
        b.extrude("glass", [(-0.30, 1.05), (0.90, 1.05), (0.60, 1.62), (-0.20, 1.62)], -0.86, 0.86)
        b.box(paint, -2.4, -0.5, -0.92, -0.84, 0.98, 1.28)
        b.box(paint, -2.4, -0.5, 0.84, 0.92, 0.98, 1.28)
        b.box("steel2", 2.35, 2.45, -0.88, 0.88, 0.46, 0.66)
        for v in (-0.62, 0.62):
            b.ball("beam" if night else "white", 2.36, v, 0.80, 0.125, 1, 10)
        for u in (-1.55, 1.45):
            for v in (-0.90, 0.72):
                with b.push(u, v):
                    b.extrude("black", disc(0.40, 20), 0.0, 0.20, 0, 0.40)
                    b.extrude("steel2", disc(0.20, 14), 0.19, 0.215, 0, 0.40)


def barrel(b, x, y, night):
    with b.push(x, -y):
        b.cyl("black", 0, 0, 0, 0.09, 0.36, n=14)
        for k, m in enumerate(("orange", "stripe", "orange", "stripe", "orange")):
            b.cyl(m, 0, 0, 0.09 + 0.19 * k, 0.28 + 0.19 * k, 0.29 - 0.018 * k, 0.272 - 0.018 * k, 14)
        b.ball("amber" if night else "orange", 0, 0, 1.12, 0.085, 1, 10)


def sign(b, mats, x, y, z, turn, w, h, lines):
    """Green road sign with white letters."""
    with b.push(x, -y, z, turn):
        b.box("stripe", -w / 2 - 0.07, w / 2 + 0.07, -0.02, 0.04, -0.07, h + 0.07)
        b.box("sign", -w / 2, w / 2, 0.03, 0.06, 0, h)
        for i, (text, size) in enumerate(lines):
            cu = bpy.data.curves.new("text", "FONT")
            cu.body, cu.size, cu.align_x, cu.extrude = text, size, "CENTER", 0.004
            cu.materials.append(mats["letters"])
            o = bpy.data.objects.new("text", cu)
            o.matrix_world = b.m @ Matrix.Translation((0, -0.075, h - 0.24 - sum(s for _, s in lines[:i + 1]) * 0.92)) @ Matrix.Rotation(math.radians(90), 4, "X")
            bpy.context.scene.collection.objects.link(o)


def along(frame):
    """Point of the world for u metres along the road and v to its right."""
    (x, y), _, turn = frame
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return lambda u, v: (x + u * c + v * d, y + u * d - v * c)


def pennants(b, p, q, sag, step=0.62):
    """Coloured flags on a line from p to q (x, -y, z)."""
    n = int((Vector(q) - Vector(p)).length / step)
    point = lambda t: tuple(p[k] + (q[k] - p[k]) * t for k in range(2)) + (p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t),)
    for i in range(n):
        c, d = point(i / n), point((i + 1) / n)
        b.bar("rope", c, d, 0.02)
        m = tuple((c[k] + d[k]) / 2 for k in range(3))
        b._add(("red", "stripe", "blue")[i % 3], [tuple(c[k] + (d[k] - c[k]) * 0.12 for k in range(3)), tuple(c[k] + (d[k] - c[k]) * 0.88 for k in range(3)), (m[0], m[1] + 0.05, m[2] - 0.52)], [(0, 1, 2)])


def water_tower(b, x, y, z, h):
    with b.push(x, -y, z):
        for a in range(6):
            c, d = math.cos(a * math.pi / 3), math.sin(a * math.pi / 3)
            b.bar("steel2", (7 * c, 7 * d, 0), (5 * c, 5 * d, h), 0.9)
        b.cyl("steel2", 0, 0, 0, h, 1.0, n=10)
        b.ball("white", 0, 0, h + 5, 8.5, 0.82, 20)


SIGN = (58.0, 12.0, 6.6, 3.1)                                                                  # where on the road, width, height above it, height


def on_deck(b, mats, time):
    """Level 13 to 15. In the evening everything is mirrored and the town is behind the viewer."""
    night, west = time != "day", time == "evening"
    water, side, frame = DECK_WATER, -1 if west else 1, WESTWARD if west else ON_DECK
    px_ = lambda px: 1920 - px if west else px
    lamps = bridge(b, frame, water, True)
    (x, y), z, turn = frame
    go = along(frame)
    with b.push(x, -y, z, turn):                                                               # markings on the road
        b.box("asphalt", -60, 700, -HALF + 1.2, HALF - 1.2, -0.04, 0.0)
        for v in (-0.17, 0.17):
            b.box("yellow", -60, 700, v - 0.06, v + 0.06, 0.0, 0.004)
        for v in (-HALF + 2.0, HALF - 2.0):
            b.box("paint", -60, 700, v - 0.07, v + 0.07, 0.0, 0.004)
        for v in (-7.4, -3.8, 3.8, 7.4):
            for k in range(-6, 58):
                b.box("paint", k * 12.0, k * 12.0 + 3.4, v - 0.06, v + 0.06, 0.0, 0.004)
        for k in range(0, 33):                                                                 # joints of the slabs
            b.box("joint", k * 10.0 - 0.022, k * 10.0 + 0.022, -HALF + 1.2, HALF - 1.2, 0.001, 0.006)
        for u in range(30, 640, 40):                                                           # street lamps on the parapet
            for s in (-1, 1):
                v = s * (HALF - 1.0)
                b.cyl("steel2", u, v, 0.2, 9.2, 0.10, 0.07, 8)
                b.bar("steel2", (u, v, 9.1), (u, v - s * 2.4, 9.5), 0.10)
                b.box("bulb" if night else "white", u - 0.16, u + 0.16, v - s * 2.4 - 0.40, v - s * 2.4 + 0.40, 9.40, 9.47)
    r = random.Random({"day": 51, "evening": 72, "night": 33}[time])
    su, sw, sz, sh = SIGN
    sx, sy = go(su, 0.0)
    sign(b, mats, sx, sy, sz, turn - 90, sw, sh, (("WEST MEMPHIS", 1.15), ("ARKANSAS", 1.05)) if west else (("MEMPHIS", 1.45), ("TENNESSEE", 0.95)))
    for v in (-7.5, 7.5):
        px, py = go(su + 0.3, v)
        b.bar("steel2", (px, -py, 6.0), (px, -py, 10.2), 0.25)
    p, q = go(su + 0.4, -HALF), go(su + 0.4, HALF)
    for h in (7.4, 9.2):
        b.bar("steel2", (p[0], -p[1], h), (q[0], -q[1], h), 0.30)
    if time != "night":                                                                        # across the road: flags by day, lamps in the evening
        p, q = go(23.0, -HALF + 1), go(23.0, HALF - 1)
        p, q = (p[0], -p[1], 6.6), (q[0], -q[1], 6.6)
        if west:
            string_lights(b, [p, q], True, 0.9, 1.1)
        else:
            pennants(b, p, q, 1.1)
        for c in (p, q):
            b.bar("steel2", (c[0], c[1], 0.2), c, 0.09)
    # the band on a flat trailer
    x0, x1, y0 = (-10.6, -5.2, 16.2) if west else (5.2, 10.6, 16.2)
    inner = x1 if west else x0
    b.box("plank", x0, x1, -y0 - 2.3, -y0, 0.72, 0.86)
    b.box("rust", x0, x1, -y0, -y0 + 0.05, 0.60, 0.86)
    for u in (inner + side * 1.0, inner + side * 1.9, inner + side * 4.4):
        with b.push(u, -y0 - 0.1):
            b.extrude("black", disc(0.36, 18), 0.0, 0.22, 0, 0.36)
            b.extrude("steel2", disc(0.17, 12), 0.21, 0.235, 0, 0.36)
    posts = [(x0 + 0.08, -y0 - 0.1), (x0 + 0.08, -y0 - 2.2), (x1 - 0.08, -y0 - 2.2), (x1 - 0.08, -y0 - 0.1)]
    for u, v in posts:
        b.box("wood", u - 0.045, u + 0.045, v - 0.045, v + 0.045, 0.86, 3.5)
    string_lights(b, [(u, v, 3.46) for u, v in posts] + [(posts[0][0], posts[0][1], 3.46)], night)
    for k, what in enumerate(BAND):
        px, py = x0 + 0.65 + k * (x1 - x0 - 1.3) / 4, y0 + 1.0 + 0.3 * (k % 2)
        person(b, px, py, look_at_viewer(px, py) + (10, 5, 0, -5, -10)[k], r, what, z=0.86)
    for dx, dy, t in ((-0.75, 0.2, 14), (-0.9, 1.2, 0), (0.1, -0.9, 0)):
        bale(b, inner + side * dx, y0 + dy, 0, side * t)
    person(b, inner - side * 0.75, y0 + 0.12, 4 * side, r, z=0.44, sits=True)
    truck(b, at(px_(395), 21.0), 21.0, 180 + 52 if west else -52, {"day": "blue", "evening": "turquoise", "night": "red"}[time], night)
    for px, d in ((640, 31), (775, 33), (905, 34), (1030, 34), (1165, 33)):
        barrel(b, at(px_(px), d), d, night)
    x, y = at(px_(840), 32.5), 32.5                                                            # barrier with stripes
    for z in (0.62, 1.0):
        for k in range(8):
            b.box("orange" if k % 2 else "stripe", x - 2.0 + k * 0.5, x - 1.5 + k * 0.5, -y - 0.03, -y + 0.03, z, z + 0.24)
    for u in (-1.6, 1.6):
        b.bar("steel2", (x + u, -y - 0.35, 0), (x + u, -y, 1.3), 0.05)
        b.bar("steel2", (x + u, -y + 0.35, 0), (x + u, -y, 1.3), 0.05)
    group(b, r, [(px_(px), d, n) for px, d, n in ((110, 13.4, 3), (265, 15.0, 2), (520, 18.5, 3), (-60, 11.2, 2), (1300, 21.0, 3), (1880, 11.6, 2), (2060, 10.4, 2), (690, 27.0, 2), (1210, 28.0, 2))])
    # the other side of the river
    land = water + 2
    bank(b, [(-900, 370), (900, 370), (1500, 900), (-1500, 900)], land)
    bank(b, [(-1500, 960), (1500, 960), (1500, 1300), (-1500, 1300)], land)
    if west:
        water_tower(b, at(520, 560), 560, land, 46)
    else:
        pyramid(b, at(1400, 450), 450, 52, 108, night, land)
        t = random.Random(4)
        for px, y, w, d, h, m, c in ((1545, 520, 30, 24, 84, "stone1", 0), (1625, 470, 24, 22, 104, "stone2", 1), (1700, 540, 38, 26, 128, "stone3", 0), (1775, 470, 26, 22, 78, "brick", 0),
                                     (1850, 520, 30, 24, 146, "stone1", 2), (1935, 480, 34, 24, 92, "stone2", 0), (2020, 530, 30, 26, 118, "brick", 1), (2115, 480, 38, 24, 70, "stone3", 0),
                                     (2220, 510, 28, 22, 96, "stone1", 0), (2330, 480, 40, 24, 62, "brick", 0), (2450, 520, 32, 24, 88, "stone2", 0), (1130, 560, 26, 22, 60, "stone3", 0),
                                     (1230, 600, 30, 22, 72, "brick", 0), (300, 600, 34, 24, 48, "stone2", 0), (120, 560, 30, 22, 40, "brick", 0)):
            tower(b, at(px, y), y, w, d, h, m, t, night, land, c)
    steamer(b, at(px_(60), 180), 180, water, 176 if west else 4, 2.0, night)
    b._add("water", [(-2000, -5, water), (2000, -5, water), (2000, -1500, water), (-2000, -1500, water)], [(0, 3, 2, 1)])
    b.finish(mats, "")
    woods(mats, [(-800, 380, 800, 380, 330, 8), (-700, 460, 700 if west else 0, 460, 90, 20)], 13, 21, 5)
    for o in bpy.context.scene.collection.objects:
        if o.name.startswith("wood"):
            o.location.z += land + 1
    return lamps


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def materials(time, bank):
    night = time != "day"
    air = {"day": ((0.62, 0.74, 0.88), 3600), "evening": ((0.86, 0.42, 0.30), 2100), "night": ((0.050, 0.060, 0.150), 900)}[time]
    M = Materials(*air)
    M.make("steel", (0.40, 0.42, 0.44) if time != "night" else (0.50, 0.52, 0.53), rough=0.55, vary=0.10, scale=0.25, streaks=0.18)
    M.make("steel2", (0.36, 0.38, 0.40), rough=0.5, vary=0.12, scale=0.6)
    M.make("cable", (0.42, 0.44, 0.46), rough=0.5, vary=0.05)
    M.make("rail", (0.45, 0.46, 0.47), rough=0.45, vary=0.08)
    M.make("deck", (0.36, 0.35, 0.34), vary=0.12)
    M.make("concrete", (0.47, 0.45, 0.42), vary=0.16, scale=0.5, streaks=0.28)
    M.make("asphalt", (0.115, 0.115, 0.125) if night else (0.175, 0.172, 0.172), rough=0.34 if night else 0.62, vary=0.22, scale=1.6, bump=0.05, extra=both(patches(3.4, (0.70, 0.70, 0.74), (1.28, 1.26, 1.22), 6.0), patches(0.03, (0.74, 0.74, 0.74), (1.24, 1.24, 1.24), 2.0)))
    M.make("paint", (0.72, 0.72, 0.70), rough=0.6, vary=0.22, scale=3.0)
    M.make("yellow", (0.78, 0.50, 0.06), rough=0.6, vary=0.22, scale=3.0)
    M.make("joint", (0.04, 0.04, 0.045), rough=0.6)
    M.make("cobble", (0.40, 0.335, 0.27) if not night else (0.40, 0.33, 0.28), rough=0.72 if not night else 0.5, vary=0.24, scale=0.5, extra=fitted(6.2, 1.0, 0.075, (0.20, 0.17, 0.14), 0.45, 0.30, True))
    M.make("grass", (0.15, 0.23, 0.07), vary=0.3, scale=0.1)
    M.make("water", {"day": (0.105, 0.095, 0.070) if bank else (0.085, 0.120, 0.135), "evening": (0.070, 0.050, 0.060), "night": (0.010, 0.014, 0.030)}[time], rough=0.11, vary=0.15, scale=0.02)
    ripples(M["water"])
    M.make("panel", (0.40, 0.47, 0.54), rough=0.22, vary=0.12, scale=0.05)
    for n, c in (("stone1", (0.52, 0.47, 0.40)), ("stone2", (0.40, 0.40, 0.42)), ("stone3", (0.60, 0.56, 0.50)), ("brick", (0.34, 0.17, 0.115))):
        M.make(n, c, vary=0.10, scale=0.1, streaks=0.12)
    M.make("roof", (0.22, 0.25, 0.25), vary=0.15)
    M.make("glass", (0.07, 0.10, 0.14), rough=0.12, vary=0.2)
    M.make("lit", (0.9, 0.7, 0.4), emit=(1.0, 0.66, 0.32), power=2.6)
    M.make("lit2", (0.8, 0.85, 0.9), emit=(0.70, 0.84, 1.0), power=2.0)
    M.make("led", (0.85, 0.85, 0.9), emit=(0.62, 0.66, 1.0) if night else None, power=9.0)
    M.make("led2", (0.6, 0.7, 0.9), emit=(0.35, 0.55, 1.0), power=2.6)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.72, 0.36), power=9.0)
    M.make("beam", (0.95, 0.9, 0.8), emit=(1.0, 0.88, 0.66), power=14.0)
    M.make("amber", (0.9, 0.5, 0.1), emit=(1.0, 0.48, 0.07), power=8.0)
    M.make("globe", (0.88, 0.86, 0.80), rough=0.3, emit=(1.0, 0.74, 0.42) if night else None, power=7.0)
    M.make("hull", (0.10, 0.12, 0.16), vary=0.1)
    M.make("hull2", (0.12, 0.17, 0.24), vary=0.25, scale=0.3)
    M.make("rust", (0.30, 0.125, 0.065), vary=0.35, scale=1.2)
    M.make("coal", (0.035, 0.035, 0.04), vary=0.3, scale=0.8, bump=0.4)
    M.make("sand", (0.62, 0.48, 0.30), vary=0.2, scale=0.8)
    M.make("white", (0.80, 0.78, 0.73), rough=0.6, vary=0.06)
    M.make("red", (0.52, 0.045, 0.040), rough=0.45, vary=0.12, scale=1.5)
    M.make("blue", (0.045, 0.13, 0.42), rough=0.45, vary=0.12, scale=1.5)
    M.make("turquoise", (0.10, 0.40, 0.40), rough=0.45, vary=0.12, scale=1.5)
    M.make("black", (0.028, 0.028, 0.032), rough=0.5, vary=0.1)
    M.make("iron", (0.045, 0.055, 0.055), rough=0.45, vary=0.1)
    M.make("orange", (0.88, 0.23, 0.030), rough=0.5, vary=0.06)
    M.make("stripe", (0.84, 0.83, 0.80), rough=0.4, vary=0.04)
    M.make("sign", (0.010, 0.20, 0.10), rough=0.4, vary=0.04, emit=(0.010, 0.20, 0.10), power=0.9)
    M.make("letters", (0.92, 0.92, 0.90), rough=0.4, emit=(0.92, 0.94, 0.90), power=0.8)
    M.make("plank", (0.40, 0.27, 0.16), vary=0.25, scale=2.5, extra=patches(0.22, (0.74, 0.72, 0.70), (1.12, 1.10, 1.08), 2.0, (5.0, 0.3, 1.0)))
    M.make("wood", (0.33, 0.165, 0.070), rough=0.4, vary=0.22, scale=4.0)
    M.make("wood2", (0.13, 0.075, 0.045), rough=0.45, vary=0.2, scale=5.0)
    M.make("hay", (0.68, 0.50, 0.20), vary=0.35, scale=14.0, bump=0.8)
    M.make("rope", (0.35, 0.22, 0.10))
    M.make("bark", (0.17, 0.13, 0.10), vary=0.35, scale=4.0)
    M.make("leaf", (0.085, 0.19, 0.040), rough=0.6, vary=0.5, scale=0.7)
    M.make("leaf2", (0.150, 0.26, 0.050), rough=0.6, vary=0.5, scale=0.7)
    M.make("leaf3", (0.050, 0.125, 0.030), rough=0.6, vary=0.4, scale=0.7)
    for n, c in (("skin1", (0.62, 0.40, 0.29)), ("skin2", (0.25, 0.130, 0.080)), ("skin3", (0.46, 0.27, 0.18)), ("skin4", (0.135, 0.070, 0.044)), ("hair1", (0.030, 0.022, 0.018)), ("hair2", (0.23, 0.115, 0.045)),
                 ("hair3", (0.50, 0.33, 0.14)), ("jeans", (0.055, 0.105, 0.225)), ("jeans2", (0.13, 0.20, 0.33)), ("khaki", (0.45, 0.35, 0.22)), ("plaid1", (0.56, 0.060, 0.050)), ("plaid2", (0.055, 0.25, 0.20)),
                 ("plaid3", (0.10, 0.20, 0.48)), ("shirt1", (0.80, 0.77, 0.70)), ("shirt2", (0.82, 0.52, 0.09)), ("shirt3", (0.60, 0.16, 0.34)), ("cap1", (0.05, 0.08, 0.20)), ("cap2", (0.75, 0.73, 0.68)),
                 ("felt1", (0.10, 0.060, 0.040)), ("felt2", (0.56, 0.44, 0.30)), ("straw", (0.72, 0.56, 0.28)), ("belt", (0.07, 0.04, 0.025)), ("boot", (0.16, 0.080, 0.040)), ("hide", (0.84, 0.79, 0.68)),
                 ("cloth", (0.66, 0.10, 0.08))):
        M.make(n, c, vary=0.12, scale=3.0)
    return M


def heaven(low, high, power):
    """Light of the sky: one colour at the horizon, another above; the water mirrors it."""
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    geo, sep, cr = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L.new(geo.outputs["Generated"], sep.inputs[0])
    L.new(sep.outputs["Z"], cr.inputs["Fac"])
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.0, 0.55
    cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (*low, 1), (*high, 1)
    L.new(cr.outputs["Color"], N["Background"].inputs[0])
    N["Background"].inputs[1].default_value = power


def setting_sun(px, z, q, strength):
    """Glow that is seen only in the water and on the road."""
    me = bpy.data.meshes.new("mirror")
    x, y = at(px, 1400), 1400
    me.from_pydata([(q * math.cos(a), 0, q * math.sin(a)) for a in (2 * math.pi * i / 24 for i in range(24))], [], [tuple(range(24))])
    m = bpy.data.materials.new("mirror")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    co, flat, ramp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeValToRGB")
    flat.operation = "DISTANCE"                                                            # bright in the middle, soft towards the rim
    flat.inputs[1].default_value = (0, 0, 0)
    L.new(co.outputs["Object"], flat.inputs[0])
    k = N.new("ShaderNodeMath")
    k.operation, k.inputs[1].default_value = "DIVIDE", q
    L.new(flat.outputs["Value"], k.inputs[0])
    L.new(k.outputs[0], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (1.0, 0.50, 0.17, 1), (0, 0, 0, 1)
    ramp.color_ramp.elements.new(0.30).color = (0.52, 0.19, 0.055, 1)
    ramp.color_ramp.elements.new(0.62).color = (0.13, 0.036, 0.012, 1)
    shine, clear, total = N.new("ShaderNodeEmission"), N.new("ShaderNodeBsdfTransparent"), N.new("ShaderNodeAddShader")
    L.new(ramp.outputs["Color"], shine.inputs["Color"])
    shine.inputs["Strength"].default_value = strength
    L.new(shine.outputs[0], total.inputs[0])                                               # added to the sky behind it
    L.new(clear.outputs[0], total.inputs[1])
    L.new(total.outputs[0], N["Material Output"].inputs["Surface"])
    me.materials.append(m)
    o = bpy.data.objects.new("mirror", me)
    o.location = (x, y, z)
    o.visible_camera = o.visible_diffuse = o.visible_shadow = False
    bpy.context.scene.collection.objects.link(o)


def deck_lights(frame, k, band):
    """Lamps of the bridge: k = how strong, band = where the trailer stands."""
    go, gold = along(frame), (1.0, 0.66, 0.36)
    for u in range(30, 300, 40):                                                               # street lamps
        for s in (-1, 1):
            p = go(u, s * (HALF - 3.4))
            light("street", "SPOT", (*p, 9.3), k * (1500 if u < 80 else 900), gold, 0.3, (*p, 0), 130)
    hues = ((0.20, 0.36, 1.0), (0.46, 0.22, 1.0), (0.90, 0.16, 0.80), (0.46, 0.22, 1.0))       # coloured wash on the steel
    for i in range(1, 2 * PANELS):
        u = i * 10.0
        t, l = chords(u - 1e-6)
        for s in (-1, 1):
            p, q = go(u, s * (HALF - 2.6)), go(u, s * HALF)
            light("wash", "SPOT", (*p, max(l - 9, 1.5)), k * (2600 + 14 * u), hues[(i // 2) % 4], 0.5, (*q, t), 95).visible_glossy = False
    if k == 1:
        for u, v, e, c in ((44, -9, 1500, hues[2]), (52, 0, 1500, hues[1]), (40, 10, 1700, hues[0])):   # the colours shine on the road
            p, q = go(u, v), go(u - 26, v * 0.6)
            light("shine", "AREA", (*p, 15.0), e, c, 5.0, (*q, 0)).visible_camera = False
    light("band", "POINT", (band, 15.6, 3.2), 260 * k, gold, 0.6)
    light("trailer", "SPOT", (band * 0.86, 11.0, 4.5), 520 * k, gold, 0.6, (band, 17.0, 1.4), 75)


def lights(time, bank):
    gold, pool = (1.0, 0.66, 0.36), None
    if time == "day":
        heaven((0.72, 0.84, 1.0), (0.38, 0.60, 1.0), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 4.6, (1.0, 0.92, 0.78), aim=(0.52, 0.55, 49.35))
        s.data.angle = math.radians(0.6)
        return
    if time == "evening" and not bank:                                                         # against the sun
        heaven((1.0, 0.46, 0.24), (0.26, 0.24, 0.56), 0.72)
        s = light("sun", "SUN", (0, 0, 50), 4.2, (1.0, 0.44, 0.18), aim=(0.02, -1.0, 49.86))
        s.data.angle = math.radians(1.5)
        s.visible_glossy = False
        s = light("path", "SUN", (0, 0, 50), 0.30, (1.0, 0.50, 0.20), aim=(0.032, -1.0, 49.944))   # its golden path on the road
        s.data.angle, s.visible_diffuse = math.radians(5), False
        deck_lights(WESTWARD, 0.4, -7.9)
        pool = 1500
    elif time == "evening":
        heaven((1.0, 0.46, 0.24), (0.26, 0.24, 0.56), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 3.4, (1.0, 0.42, 0.17), aim=(0.90, 0.34, 49.76))
        s.data.angle = math.radians(1.5)
        setting_sun(765, 92, 125, 2.4)
        for px in (60, 640, 1250, 1905, 2420, -250):
            light("lamp", "POINT", (at(px, 12.85), 12.4, 3.3), 75, gold, 0.16)
        light("band", "POINT", (at(1600, 11.6), 10.9, 2.7), 70, gold, 0.5)
        light("smoker", "POINT", (at(430, 11.9), 11.3, 1.3), 9, (1.0, 0.45, 0.15), 0.1)
        pool = 700
    else:
        heaven((0.17, 0.20, 0.42), (0.05, 0.08, 0.26), 0.62)
        s = light("moon", "SUN", (0, 0, 50), 0.22, (0.55, 0.68, 1.0), aim=(0.6, 0.5, 49.3))
        s.data.angle = math.radians(2)
        deck_lights(ON_DECK, 1, 7.9)
        pool = 1900
    light("square", "SPOT", (0, 1.0, 11.5), pool, (1.0, 0.80, 0.60), 2.2, (0, 8.5, 0), 112)


def main():
    a = sys.argv[1:]
    time = a[0]
    opt = dict(zip(a[1::2], a[2::2]))
    bank = opt.get("--from") == "bank"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time, bank)
    b = Builder()
    name = "memphis_ufer_" + time if bank else "memphis_" + time
    lamps = river_bank(b, mats, time == "evening") if bank else on_deck(b, mats, time)
    lights(time, bank)
    su, sw, sz, sh = SIGN
    sx, sy = along(WESTWARD if time == "evening" else ON_DECK)(su, 0.0)
    (left, top), (right, low) = canvas(Vector((sx - sw / 2, sy, sz + sh))), canvas(Vector((sx + sw / 2, sy, sz)))
    leds = []
    for p, t, s in lamps:
        x, y = canvas(p) if p.y > 10 else (0, 9999)
        hidden = s > 0 if bank else p.y > sy and left - 4 < x < right + 4 and top - 4 < y < low + 4        # behind the steel or the road sign
        if -330 < x < 2570 and -40 < y < 700 and not hidden:
            leds.append([round(x), round(y), round(max(9.0, 3400 / p.y) if bank else max(12.0, min(30.0, 2850 / p.y)), 1), round(t, 3)])
    with open(os.path.join(REPO, "build", "stages", name + "_leds.json"), "w") as f:
        json.dump(leds, f)
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.1, "evening": 0.35, "night": 0.85}[time])


if __name__ == "__main__":
    main()
