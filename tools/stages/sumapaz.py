"""Backdrop for the matches in Colombia: the Páramo de Sumapaz, high moorland in
the clouds. A clearing of moss and short grass, behind it a dark lagoon with a
landing stage; on the slopes hundreds of frailejones, the silvery woolly plants
with their coats of dead leaves; further back slanting ridges of rock with mist
between them. A farmhouse with a roof of corrugated iron, people in ruanas and
rubber boots, a band, a horse, a dog, far off a spectacled bear and deer. And from
match to match there are more capybaras, who do not live up here at all.
Drawn together for the game, not true to scale.

    /opt/bl/bin/python tools/stages/sumapaz.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/sumapaz_<time>.png (transparent where the sky is) and
sumapaz_<time>_points.json (lamps, chimney, waterfall, lower edge of the sky).
paint.py adds the sky and the brushwork.
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import namibia  # noqa: E402
from build3d import Builder, Materials, disc  # noqa: E402
from bukhansan import JACKETS, head, hiker  # noqa: E402
from copacabana import dog, math_node, number, ramp_node, sheet, writing  # noqa: E402
from dojo import put, stone, thin  # noqa: E402
from machu_picchu import blend, clouds, fbm, peak, relief  # noqa: E402
from madagaskar import blades, both, look_at_viewer, mats_, patches, tube  # noqa: E402
from memphis import canvas, heaven  # noqa: E402
from namibia import barrel, camp_fire, drum, fan, lantern, legs4  # noqa: E402
from negril import iron_roof  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import sky_edge  # noqa: E402

F = 1100.0
WATER = -0.78
LAKE = (at(790, 51), 51.0, 27.0, 32.0)                             # middle and half axes of the lagoon
SIGN = (158, 11.2)
BAND = (1600, 14.8)
FIRE = (452, 13.8)
HOUSE = (1786, 35.0)
JETTY = ((676, 12.9), (664, 18.2), (842, 25.5))                    # boardwalk from the clearing out into the lagoon


# ---------------------------------------------------------------------------
# the lie of the land
# ---------------------------------------------------------------------------
def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def lake(X, Y):
    """0 in the middle of the lagoon, 1 on its shore."""
    u, v = (X - LAKE[0] - 0.10 * (Y - LAKE[1])) / LAKE[2], (Y - LAKE[1]) / LAKE[3]
    return np.sqrt(u * u + v * v) * (1 + 0.16 * (fbm(X, Y, 15.0, 3, 71) - 0.5) + 0.10 * (fbm(X, Y, 4.0, 2, 72) - 0.5))


def land(X, Y):
    near = smooth((Y - 11) / 18)
    z = 0.06 * (fbm(X, Y, 3.2, 3, 3) - 0.5) * smooth((Y - 2) / 3) + near * 0.55 * (fbm(X, Y, 12.0, 4, 5) - 0.5)
    hill = np.zeros_like(z)
    for px, d, h, rx, ry in ((2240, 150, 41, 92, 96), (1560, 205, 21, 52, 70), (-380, 165, 37, 88, 100), (215, 230, 24, 62, 72), (900, 260, 3.2, 130, 60), (2750, 60, 17, 46, 44), (-640, 62, 15, 40, 44)):
        hill = np.maximum(hill, h * np.exp(-((X - at(px, d)) / rx) ** 2 - ((Y - d) / ry) ** 2))
    far = smooth((Y - 24) / 50)
    z = z + near * hill + far * (4.6 * (fbm(X, Y, 48.0, 4, 7) - 0.45) + 1.6 * (fbm(X, Y, 13.0, 3, 9) - 0.5)) * np.clip(hill / 8, 0.15, 1)
    hx, hy = at(*HOUSE), HOUSE[1]                                   # the farm stands a little higher
    lift = smooth(1.9 - np.sqrt(((X - hx) / 7.0) ** 2 + ((Y - hy) / 6.6) ** 2))
    z = z * (1 - lift) + 2.05 * lift
    q = lake(X, Y)
    bowl = WATER + 1.9 * (q - 1) + 7.0 * np.maximum(0, q - 1.35) ** 2
    return -blend(-z, -bowl, 0.16)


def g(x, y):
    return float(land(np.array([float(x)]), np.array([float(y)]))[0])


namibia.g = g                                                      # the camp fire stands on this ground
RIDGE = ((330, 690, 196, 560, 70, 230), (702, 640, 158, 430, 52, 190), (1196, 660, 232, 560, 76, 220), (1420, 610, 118, 300, 50, 170), (1830, 700, 186, 600, 84, 230), (2210, 690, 236, 560, 96, 230), (2640, 700, 214, 480, 90, 230), (-90, 720, 226, 520, 84, 230))


def cuchillas(X, Y):
    """Slanting slabs of rock: they rise gently to the right and break off there."""
    U = X + 26 * (fbm(X, Y, 90, 3, 5) - 0.5) + 10 * (fbm(X, Y, 24, 3, 6) - 0.5)
    z = np.full_like(X, -40.0)
    for q in RIDGE:
        z = blend(z, peak(U, Y, *q, 1.05), 5)
    z += (fbm(X, Y * 0.5, 70, 5, 11, True) - 0.55) * 34 + (fbm(X, Y, 16, 3, 12) - 0.5) * 8
    for step, k, seed in ((36.0, 0.95, 16), (12.0, 0.80, 18)):     # the strata run with the slope
        q = z - 0.36 * U + 30 * fbm(X, Y, 120, 3, seed)
        z += k * (0.35 + 1.2 * fbm(X, Y, 50, 2, seed + 1)) * step / (2 * math.pi) * np.sin(2 * math.pi * q / step)
    return z + (fbm(X, Y, 3.5, 2, 13) - 0.5) * 3.0


def far_ranges(peaks, size, amp, seed):
    def height(X, Y):
        U = X + 40 * (fbm(X, Y, 190, 3, seed + 1) - 0.5)
        z = np.full_like(X, -60.0)
        for q in peaks:
            z = blend(z, peak(U, Y, *q, 1.1), 14)
        z += (fbm(X, Y, size, 5, seed, True) - 0.55) * amp
        q = z - 0.5 * U
        return z + 9 * np.sin(2 * math.pi * q / 60.0)
    return height


def terrain(mats, fine):
    for k, ys in enumerate((np.geomspace(1.35, 12, 200), np.geomspace(11.9, 430, 420))):
        X, Y = fan(-430, 2670, 9 if k == 0 else 5, ys)
        Z = land(X, Y)
        wet = np.clip(1.30 - lake(X, Y), 0, 0.3) / 0.3 + 0.55 * np.clip((fbm(X, Y, 2.6, 4, 33) - 0.60) * 7, 0, 1) * (Y > 7)
        sheet("moor%d" % k, mats["moor"], X, Y, Z, wet=np.clip(wet, 0, 1), far=np.clip((Y - 16) / 60, 0, 1))
    x0, y0, rx, ry = LAKE
    X, Y = np.meshgrid(np.linspace(x0 - 1.5 * rx, x0 + 1.5 * rx, 40), np.linspace(y0 - 1.35 * ry, y0 + 1.35 * ry, 40))
    sheet("lagoon", mats["lagoon"], X, Y, np.full_like(X, WATER))
    s = 1.5 if fine else 3.0
    relief("ridge1", mats["ridge"], at(-420, 700), at(2700, 700), 404, 740, s, cuchillas)
    relief("ridge2", mats["ridge"], at(-420, 1500), at(2700, 1500), 1110, 1560, 2.5 * s,
           far_ranges([(150, 1480, 440, 1150, 190, 340), (700, 1500, 520, 1150, 200, 340), (1010, 1460, 380, 800, 170, 300), (1590, 1500, 470, 1200, 200, 340), (2040, 1500, 560, 1150, 230, 340), (2560, 1500, 500, 1100, 230, 340)], 210, 110, 31))


def waterfall(mats):
    """White thread down the broken-off end of a ridge. Returns its ends on the canvas."""
    b = Builder()
    px, top, low = 1262, None, None
    best = [(y, float(cuchillas(np.array([at(px, y)]), np.array([float(y)]))[0])) for y in range(500, 660, 2)]
    rows = [(660 - (z - 1.2) * F / y, y, z) for y, z in best]
    seen, pts = 1e9, []
    for row, y, z in rows:                                         # only where nothing nearer hides it
        if row < seen:
            seen = row
            pts.append((row, y, z))
    pts = [p for p in pts if 372 < p[0] < 560]
    for i in range(len(pts) - 1):
        (r0, y0, z0), (r1, y1, z1) = pts[i], pts[i + 1]
        w0, w1 = (0.75 + 0.35 * math.sin(k * 0.9) + 0.5 * k / len(pts) for k in (i, i + 1))
        x0, x1 = (at(px, y) + 0.7 * math.sin(k * 0.35) for k, y in ((i, y0), (i + 1, y1)))
        b._add("fall", [(x0 - w0, -(y0 - 2.5), z0 + 1.2), (x0 + w0, -(y0 - 2.5), z0 + 1.2), (x1 + w1, -(y1 - 2.5), z1 + 1.2), (x1 - w1, -(y1 - 2.5), z1 + 1.2)], [(0, 1, 2, 3)])
    b.finish(mats, "fall_")
    return [px, round(min(p[0] for p in pts)), round(max(p[0] for p in pts))] if pts else []


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
class Plant:
    """One mesh of several materials, to be set up many times."""
    def __init__(self, *names):
        self.names, self.V, self.F, self.I = names, [], [], []

    def add(self, m, pts, faces):
        o, k = len(self.V), self.names.index(m)
        self.V += [tuple(p) for p in pts]
        for f in faces:
            self.F.append(tuple(o + i for i in f))
            self.I.append(k)

    def leaf(self, m, p, d, length, width, droop):
        """Long woolly leaf from p towards d, bending down towards its tip."""
        p, d = Vector(p), Vector(d).normalized()
        side = d.cross(Vector((0, 0, 1)))
        side = (side if side.length > 0.05 else Vector((1, 0, 0))).normalized() * width / 2
        q = [p + d * length * t - Vector((0, 0, droop * length * t * t)) for t in (0.0, 0.32, 0.70, 1.0)]
        self.add(m, [q[0] - side * 0.45, q[0] + side * 0.45, q[1] - side, q[1] + side, q[2] - side * 0.82, q[2] + side * 0.82, q[3]], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)])

    def stem(self, m, p, q, r0, r1, n=5):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        s = d.orthogonal().normalized()
        t = d.cross(s)
        self.add(m, [c + (s * math.cos(a) + t * math.sin(a)) * w for c, w in ((p, r0), (q, r1)) for a in [2 * math.pi * i / n for i in range(n)]], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])

    def disk(self, m, p, out, r, n=7):
        out = Vector(out).normalized()
        s = out.orthogonal().normalized()
        t = out.cross(s)
        self.add(m, [Vector(p) + (s * math.cos(a) + t * math.sin(a)) * r for a in [2 * math.pi * i / n for i in range(n)]], [tuple(range(n))])

    def mesh(self, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.V, [], self.F)
        for n in self.names:
            me.materials.append(mats[n])
        me.polygons.foreach_set("material_index", self.I)
        me.update()
        return me


def way(a, e):
    """Direction: a round the stem, e up from the level."""
    return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def frailejon(mats, name, trunk, seed, bloom=0, size=1.0, detail=2):
    """Espeletia: stem in a coat of dead leaves, on top a rosette of silvery wool, yellow flowers on long stalks."""
    r = random.Random(seed)
    p = Plant("skirt", "skirt2", "wool", "wool2", "young", "stalk", "daisy", "core")
    lean = Vector((r.uniform(-0.09, 0.09), r.uniform(-0.09, 0.09), 0))
    spot = lambda z: lean * z * z * 0.35 + Vector((0, 0, z))
    n = 9 if detail == 2 else 6
    thick = 0.105 * size
    for k in range(3):
        p.stem("core", spot(trunk * k / 3 - 0.1 * (k == 0)), spot(trunk * (k + 1) / 3), thick * 1.3, thick * 1.3, n)
    coat = int((115 if detail == 2 else 26) * max(0.25, trunk))
    for k in range(coat):                                          # the dead leaves stay on and keep the frost away
        z = trunk * (k + r.random()) / coat
        a = k * 2.4 + r.uniform(-0.3, 0.3)
        e = math.radians(r.uniform(-76, -48))
        d = way(a, e)
        p.leaf(r.choice(["skirt", "skirt", "skirt2"]), spot(z + 0.10) + Vector((d.x, d.y, 0)) * thick * 1.1, d, r.uniform(0.26, 0.40) * size, 0.060 * size * (1 if detail == 2 else 2.0), r.uniform(-0.1, 0.35))
    count = 165 if detail == 2 else 44
    top = spot(trunk + 0.05)
    for k in range(count):
        t = k / count                                              # from the lowest leaf to the heart
        a = k * 2.39996
        e = math.radians(-24 + 104 * t ** 0.85 + r.uniform(-7, 7))
        L = (0.50 - 0.27 * t) * size * r.uniform(0.90, 1.10)
        d = way(a, e)
        m = ("wool" if t < 0.45 else ("wool2" if t < 0.84 else "young")) if detail == 2 else ("wool2" if t < 0.5 else "young")
        p.leaf(m, top + Vector((d.x, d.y, 0)) * 0.085 * size + Vector((0, 0, 0.16 * t * size)), d, L, (0.070 - 0.022 * t) * size * (1 if detail == 2 else 2.9), 0.30 * (1 - t))
    for k in range(bloom):                                         # the stalks grow out from under the heart
        a = k * 2 * math.pi / bloom + r.uniform(-0.4, 0.4)
        q = top + way(a, 0.3) * 0.16 * size + Vector((0, 0, 0.06))
        d = way(a, math.radians(r.uniform(38, 62)))
        for i in range(3):
            to = q + d * r.uniform(0.13, 0.19) * size
            p.stem("stalk", q, to, 0.012 * size, 0.010 * size, 4)
            if i >= 1:
                for j in range(3):
                    s = (d + way(r.uniform(0, 6.3), r.uniform(-0.2, 0.8)) * 0.9).normalized()
                    end = to + s * r.uniform(0.08, 0.15) * size
                    p.stem("stalk", to, end, 0.007 * size, 0.006 * size, 3)
                    look = (s + Vector((0, 0, 0.5))).normalized()
                    p.disk("daisy", end, look, 0.040 * size, 9)
                    p.disk("daisy", end + look * 0.004, (look + way(r.uniform(0, 6.3), 0) * 0.8), 0.034 * size, 9)
                    p.disk("core", end + look * 0.009, look, 0.017 * size, 6)
            q = to
            d = (d + Vector((0, 0, r.uniform(-0.05, 0.35)))).normalized()
    return p.mesh(name, mats)


def puya(mats, name, seed, tall):
    """Spiny rosette with a flower spike like a club."""
    r = random.Random(seed)
    p = Plant("spine", "spike", "spike2")
    for k in range(120):
        t = k / 120
        p.leaf("spine", way(k * 2.4, 0) * 0.05, way(k * 2.4, math.radians(8 + 74 * t)), r.uniform(0.55, 0.78) * (1 - 0.4 * t), 0.036, 0.25 * (1 - t))
    p.stem("spike2", (0, 0, 0), (0.03, 0, tall), 0.05, 0.035, 7)
    for k in range(320):
        t = k / 320
        z = tall * (0.34 + 0.66 * t)
        a = k * 2.4
        w = 0.15 * math.sin(math.pi * min(1, 0.25 + 0.80 * t)) + 0.02
        p.leaf(r.choice(["spike", "spike", "spike2"]), (0.03 * z / tall, 0, z), way(a, math.radians(r.uniform(15, 50))), w * 1.25, 0.05, 0.2)
    return p.mesh(name, mats)


def lupin(mats, name, seed):
    """Blue candles over silvery fingers of leaves."""
    r = random.Random(seed)
    p = Plant("wool2", "lupin", "lupin2", "stalk")
    for _ in range(5):
        a, q = r.uniform(0, 6.3), r.uniform(0, 0.16)
        o, h = Vector((q * math.cos(a), q * math.sin(a), 0)), r.uniform(0.38, 0.72)
        p.stem("stalk", o, o * 1.5 + Vector((0, 0, h)), 0.010, 0.006, 4)
        for k in range(46):
            t = k / 46
            z = h * (0.42 + 0.60 * t)
            p.leaf(r.choice(["lupin", "lupin", "lupin2"]), o * 1.5 * (z / h) + Vector((0, 0, z)), way(k * 2.4, 0.5), 0.058 * (1.15 - 0.75 * t), 0.034, 0.1)
        for k in range(12):
            p.leaf("wool2", o * 1.2 + Vector((0, 0, h * r.uniform(0.06, 0.34))), way(r.uniform(0, 6.3), r.uniform(0.2, 1.0)), r.uniform(0.10, 0.17), 0.026, 0.2)
    return p.mesh(name, mats)


def turf(mats, name, seed, size, count, h0, h1, kinds=("turf", "turf", "turf2", "turf2", "straw")):
    """Piece of short moorland lawn."""
    r = random.Random(seed)
    p = Plant("turf", "turf2", "straw", "straw2")
    for _ in range(count):
        x, y, h = r.uniform(-size, size) / 2, r.uniform(-size, size) / 2, r.uniform(h0, h1)
        a, e = r.uniform(0, 6.3), r.uniform(0.7, 1.5)
        d, w = way(a, e) * h, way(a + 1.57, 0) * r.uniform(0.0035, 0.0065)
        o = Vector((x, y, -0.006))
        p.add(r.choice(kinds), [o - w, o + w, o + d], [(0, 1, 2)])
    return p.mesh(name, mats)


def club_moss(mats, name, seed):
    """Lycopodium: a clump of upright red fingers."""
    r = random.Random(seed)
    p = Plant("redmoss", "redmoss2")
    for _ in range(34):
        a, q = r.uniform(0, 6.3), 0.13 * r.random() ** 0.6
        o = Vector((q * math.cos(a), q * math.sin(a), 0))
        h = r.uniform(0.08, 0.19) * (1.2 - 2.5 * q)
        p.stem(r.choice(["redmoss", "redmoss2"]), o, o * 1.3 + Vector((0, 0, h)), 0.013, 0.009, 5)
        p.disk("redmoss", o * 1.3 + Vector((0, 0, h)), (0, 0, 1), 0.011, 5)
    return p.mesh(name, mats)


NO_GO = ((at(*BAND), BAND[1] + 0.6, 4.2, 1.9), (at(*FIRE), FIRE[1] + 0.5, 2.9, 2.4), (at(*HOUSE), HOUSE[1] + 1.0, 7.4, 5.8), (at(*SIGN), SIGN[1], 1.7, 1.0), (at(1786, 26), 26.0, 5.0, 4.0))


def free(x, y, more=0.0):
    """True where nothing stands and the boardwalk does not run."""
    if any(((x - u) / (a + more)) ** 2 + ((y - v) / (c + more)) ** 2 < 1 for u, v, a, c in NO_GO):
        return False
    P = [Vector((at(*q), q[1])) for q in JETTY]
    for a, c in zip(P, P[1:]):
        d = c - a
        t = max(0, min(1, (Vector((x, y)) - a).dot(d) / d.length_squared))
        if (Vector((x, y)) - a - d * t).length < 1.1 + more:
            return False
    return True


HEROES = [(34, 9.4, 3, 1.02, 0.4), (-176, 9.0, 2, 1.05, 2.1), (292, 17.2, 2, 1.0, 1.2), (1938, 9.9, 4, 1.0, 3.0), (2110, 9.2, 1, 1.15, 0.9), (2312, 10.4, 3, 1.0, 5.2), (-330, 11.5, 4, 1.0, 4.1),
          (1322, 21.5, 2, 1.05, 2.2), (1246, 24.0, 1, 1.0, 5.0), (1398, 25.5, 4, 0.95, 0.2), (1160, 21.0, 0, 1.0, 1.0), (196, 21.5, 4, 1.0, 1.9), (88, 24.0, 3, 1.0, 0.1), (380, 24.5, 1, 1.0, 3.6),
          (1996, 15.5, 3, 1.0, 1.0), (2230, 17.0, 4, 1.05, 2.6), (1500, 24.0, 3, 1.0, 4.4), (1072, 19.0, 5, 1.0, 1.0), (902, 17.2, 5, 1.0, 2.0), (20, 14.5, 1, 1.0, 2.5), (1872, 13.4, 5, 1.1, 0.7), (348, 12.0, 5, 1.0, 4.0)]


def plants(mats):
    r = random.Random(29)
    near = [frailejon(mats, "esp%d" % k, t, 40 + k, b, 1.0) for k, (t, b) in enumerate(((0.28, 6), (0.95, 7), (1.55, 8), (2.15, 9), (2.85, 8), (0.05, 5)))]
    wide = [frailejon(mats, "far%d" % k, t, 60 + k, b, 1.32, 1) for k, (t, b) in enumerate(((0.05, 0), (0.30, 3), (0.65, 0), (1.05, 3), (1.55, 0)))]
    for px, y, k, s, a in HEROES:
        put(near[k], at(px, y), y, g(at(px, y), y) - 0.04, s, a)

    def sow(n, y0, y1, power, size, limit, gap, meshes, s0, s1, seed, wet=1.16, k0=-430, k1=2670):
        y = y0 + (y1 - y0) * np.array([r.random() for _ in range(n)]) ** power
        x = (np.array([r.uniform(k0, k1) for _ in range(n)]) - 960) * y / F
        keep = (fbm(x, y, size, 3, seed) > limit) & (lake(x, y) > wet)
        z = land(x, y)
        m = 0
        for u, v, w in zip(x[keep], y[keep], z[keep]):
            px = 960 + u * F / v
            if (v < 46 and not free(u, v, gap)) or (v < 24 and 470 < px < 1330 and lake(np.array([u]), np.array([v]))[0] < 2.2):
                continue
            put(r.choice(meshes), u, v, w - 0.05, r.uniform(s0, s1) * (1 + 0.5 * smooth((v - 90) / 200)), r.uniform(0, 6.3))
            m += 1
        return m

    print("frailejones", sow(900, 15, 62, 0.8, 11.0, 0.47, 0.6, near, 0.72, 1.08, 61), sow(7200, 58, 400, 0.85, 34.0, 0.40, 0.0, wide, 0.9, 1.35, 62))
    straw = [blades("tussock%d" % k, m, 95, h, 0.15, k) for k, (m, h) in enumerate((("straw", 0.52), ("straw2", 0.62), ("straw", 0.44), ("turf2", 0.50)))]
    print("tussocks", sow(3600, 12.5, 62, 0.75, 7.0, 0.46, 0.15, straw, 0.8, 1.5, 63, 1.03), sow(5200, 55, 300, 0.8, 26.0, 0.36, 0.0, straw, 1.8, 3.4, 64, 1.05))
    lawn = [turf(mats, "turf%d" % k, 80 + k, 0.62, 330, 0.022, 0.060) for k in range(4)]
    long_ = [turf(mats, "long%d" % k, 90 + k, 0.62, 300, 0.05, 0.13) for k in range(3)]
    dry = [turf(mats, "dry%d" % k, 70 + k, 0.62, 330, 0.030, 0.085, ("straw", "straw", "straw2", "turf2", "straw")) for k in range(4)]
    n = 0
    for v in np.arange(1.5, 15.0, 0.44):                            # the clearing itself: short, so that the feet stay visible
        half = 1560 * v / F + 0.5
        for u in np.arange(-half, half, 0.44):
            x, y = u + r.uniform(-0.2, 0.2), v + r.uniform(-0.2, 0.2)
            if fbm(np.array([x]), np.array([y]), 1.9, 3, 65)[0] < 0.40:
                continue
            old = fbm(np.array([x]), np.array([y]), 4.2, 3, 67)[0] + r.uniform(-0.05, 0.05) > 0.52
            put(r.choice(dry if old else (lawn if y < 9.5 or r.random() < 0.5 else long_)), x, y, g(x, y), r.uniform(0.8, 1.2), r.choice([0, 1.57, 3.14, 4.71]) + r.uniform(-0.2, 0.2))
            n += 1
    print("turf", n)
    spikes = [puya(mats, "puya%d" % k, 20 + k, h) for k, h in enumerate((2.3, 1.7, 2.9))]
    for px, y, k in ((226, 13.2, 1), (2052, 12.4, 0), (1448, 19.5, 1), (1106, 27.0, 0), (1266, 34.0, 2), (-60, 18.0, 2), (150, 30.0, 0), (2404, 14.0, 1), (420, 33.0, 1), (1560, 30.0, 0)):
        put(spikes[k], at(px, y), y, g(at(px, y), y) - 0.03, r.uniform(0.9, 1.1), r.uniform(0, 6.3))
    blue = [lupin(mats, "lupin%d" % k, 30 + k) for k in range(3)]
    for px, y, n in ((96, 10.2, 5), (262, 12.2, 4), (1850, 11.0, 5), (2020, 9.6, 4), (-120, 11.5, 4), (1290, 18.0, 6), (1010, 16.6, 4), (560, 17.2, 4), (1420, 16.8, 3), (2200, 12.0, 5), (800, 18.5, 4), (1780, 26.0, 7)):
        for _ in range(n):
            x, v = at(px, y) + r.gauss(0, 0.42), y + r.gauss(0, 0.35)
            put(r.choice(blue), x, v, g(x, v) - 0.02, r.uniform(0.8, 1.3), r.uniform(0, 6.3))
    red = [club_moss(mats, "club%d" % k, 50 + k) for k in range(3)]
    for _ in range(64):
        y = r.uniform(8.6, 24)
        x = at(r.uniform(-400, 2640), y)
        if lake(np.array([x]), np.array([y]))[0] > 1.1 and free(x, y):
            for _ in range(r.choice([1, 1, 2])):
                u, v = x + r.gauss(0, 0.2), y + r.gauss(0, 0.2)
                put(r.choice(red), u, v, g(u, v) - 0.03, r.uniform(0.5, 0.95), r.uniform(0, 6.3))
    b = Builder()
    for k in range(64):                                             # cushions with small white and yellow stars, boulders under lichen
        y = r.uniform(8.6, 30)
        x = at(r.uniform(-400, 2640), y)
        if lake(np.array([x]), np.array([y]))[0] < 1.06 or not free(x, y, 0.3) or (y < 15 and 420 < 960 + x * F / y < 1460):
            continue
        z, s = g(x, y), r.uniform(0.18, 0.42)
        b.ball("cushion", x, -y, z - s * 0.10, s, 0.48, 14, True)
        for _ in range(int(46 * s / 0.3)):
            a, e = r.uniform(0, 6.3), r.uniform(0.25, 1.5)
            d = way(a, e)
            b.ball(r.choice(["star", "star", "daisy"]), x + d.x * s, -y - d.y * s, z - s * 0.10 + d.z * s * 0.48, 0.015, 0.6, 5)
    for k, (px, y, s) in enumerate(((118, 9.9, 0.36), (1906, 10.6, 0.48), (1972, 10.9, 0.28), (-90, 10.2, 0.55), (2176, 10.6, 0.5), (1362, 19.6, 0.62), (1296, 20.2, 0.40), (884, 17.8, 0.34), (530, 20.4, 0.50), (262, 15.0, 0.44),
                                    (1118, 23.0, 0.60), (2420, 12.0, 0.7), (-300, 12.6, 0.6), (1476, 27.0, 0.8), (344, 21.0, 0.5))):
        x = at(px, y)
        stone(b, x, y, g(x, y) + 0.10 * s, s, 0.66, 100 + k, "boulder")
    for k in range(70):                                             # outcrops on the slopes
        y = r.uniform(60, 330)
        x = at(r.uniform(-400, 2640), y)
        if lake(np.array([x]), np.array([y]))[0] < 1.3:
            continue
        for _ in range(3):
            u, v = x + r.gauss(0, 2.2), y + r.gauss(0, 1.5)
            stone(b, u, v, g(u, v), r.uniform(0.8, 2.6), r.uniform(0.5, 0.9), r.randrange(9999), "boulder")
    for _ in range(150):                                            # rushes along the water
        a = r.uniform(0, 6.3)
        q = r.uniform(0.94, 1.06)
        x, y = LAKE[0] + LAKE[2] * q * math.cos(a), LAKE[1] + LAKE[3] * q * math.sin(a)
        px = 960 + x * F / y
        if not 0.90 < lake(np.array([x]), np.array([y]))[0] < 1.10 or not free(x, y) or (y < 34 and (r.random() < 0.55 or 560 < px < 1180)):
            continue
        for _ in range(16):
            u, v, h = x + r.gauss(0, 0.45), y + r.gauss(0, 0.35), r.uniform(0.5, 1.25)
            b.bar(r.choice(["rush", "rush", "straw"]), (u, -v, WATER - 0.1), (u + r.uniform(-0.2, 0.2), -v, WATER + h), 0.022)
    b.finish(mats, "p_")


# ---------------------------------------------------------------------------
# people of the high moor
# ---------------------------------------------------------------------------
RUANAS = (("ruana1", "ruana4"), ("ruana2", "ruana3"), ("ruana3", "ruana1"), ("ruana4", "ruana1"), ("ruana5", "ruana4"), ("ruana6", "ruana4"))
HANDS = {"mug": ((0.10, 0.36, 1.24), None), "clap": ((0.05, 0.38, 1.30), (-0.05, 0.38, 1.27)), "wave": ((0.42, 0.14, 1.86), None), "point": (None, (-0.52, 0.30, 1.52)), "cheer": ((0.34, 0.12, 1.92), (-0.36, 0.14, 1.88)),
         "tiple": ((0.47, 0.30, 1.26), (-0.10, 0.37, 1.05)), "gaita": ((0.03, 0.36, 1.10), (-0.20, 0.42, 1.34)), "tambora": ((0.34, 0.34, 1.16), (-0.34, 0.34, 1.22)), "accordion": ((0.38, 0.32, 1.12), (-0.38, 0.32, 1.12)),
         "guacharaca": ((0.20, 0.40, 1.02), (-0.16, 0.42, 1.18)), "drum": ((0.13, 0.42, 1.04), (-0.13, 0.42, 1.10)), "fire": ((0.20, 0.46, 1.06), (-0.20, 0.46, 1.06))}


def ring(b, mat, stages, n=20, scale=1.0):
    """Cloak: cross-sections like rounded squares, (height, half width, half depth) from the hem up."""
    P = []
    for z, a, c in stages:
        for k in range(n):
            t = 2 * math.pi * k / n
            u, v = math.copysign(abs(math.cos(t)) ** 0.72, math.cos(t)), math.copysign(abs(math.sin(t)) ** 0.72, math.sin(t))
            P.append((u * a * scale, v * c * scale, z - 0.035 * (z < stages[0][0] + 0.01) * abs(math.sin(2 * t))))
    b._add(mat, P, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(stages) - 1) for k in range(n)], True)


def campesino(b, x, y, turn, r, does="", sits=False, child=False, z=None):
    """Farmers of the páramo: woollen ruana, felt hat, rubber boots."""
    h = r.uniform(0.94, 1.03) * (0.66 if child else 1.0)
    woman = r.random() < 0.5
    cloth, band = r.choice(RUANAS)
    boot, pants = r.choice(["rubber1", "rubber2", "rubber3", "rubber1"]), r.choice(["pants1", "pants2", "denim"])
    with b.push(x, -y, (g(x, y) if z is None else z) - (0.44 * h if sits else 0), turn):
        for s in (-0.10, 0.10):
            if sits:
                tube(b, pants, (s, 0, 0.92 * h), (s * 1.7, 0.42 * h, 0.94 * h), 0.090 * h, 0.076 * h)
                tube(b, boot, (s * 1.7, 0.43 * h, 0.90 * h), (s * 1.7, 0.42 * h, 0.50 * h), 0.070 * h, 0.060 * h)
                b.box(boot, s * 1.7 - 0.055, s * 1.7 + 0.055, 0.36 * h, 0.66 * h, 0.44 * h, 0.53 * h)
            else:
                tube(b, pants, (s * 1.1, 0, 0.36 * h), (s, 0, 0.90 * h), 0.070 * h, 0.088 * h)
                tube(b, boot, (s * 1.12, 0, 0.05), (s * 1.1, 0, 0.42 * h), 0.056 * h, 0.072 * h)
                b.box(boot, s * 1.12 - 0.055, s * 1.12 + 0.055, -0.09 * h, 0.18 * h, 0, 0.085)
        if woman and not sits:
            b.cyl(r.choice(["skirt1", "skirt2", "skirt3"]), 0, 0, 0.34 * h, 0.95 * h, 0.27 * h, 0.17 * h, 16)
        body = [(z_ * h, a * h, c * h) for z_, a, c in ((0.78, 0.375, 0.262), (1.02, 0.345, 0.240), (1.24, 0.290, 0.205), (1.37, 0.190, 0.150), (1.44, 0.095, 0.095), (1.48, 0.075, 0.078))]
        ring(b, cloth, body)
        for z0, z1 in ((0.825, 0.870), (0.895, 0.915)):
            k = lambda q: (0.375 - 0.125 * (q - 0.78), 0.262 - 0.092 * (q - 0.78))
            ring(b, band, [(z0 * h, k(z0)[0] * h, k(z0)[1] * h), (z1 * h, k(z1)[0] * h, k(z1)[1] * h)], scale=1.015)
        b.bar(band, (0, 0.205 * h, 1.24 * h), (0, 0.10 * h, 1.44 * h), 0.020 * h)
        tone, hair = head(b, r, h, 1.58 * h, woman)
        if woman:
            for s in (-1, 1):
                tube(b, hair, (s * 0.075 * h, -0.05 * h, 1.50 * h), (s * 0.12 * h, 0.14 * h, 1.16 * h), 0.030 * h, 0.018 * h, 7)
        q = r.random()
        if q < 0.72:                                                # felt hat
            hat = r.choice(["felt1", "felt2", "felt3", "straw3"])
            b.cyl(hat, 0, 0, 1.655 * h, 1.672 * h, 0.208 * h, 0.196 * h, 20)
            b.cyl(hat, 0, 0, 1.668 * h, 1.800 * h, 0.116 * h, 0.092 * h, 16)
            b.cyl("black", 0, 0, 1.672 * h, 1.702 * h, 0.118 * h, 0.115 * h, 16)
        else:                                                       # knitted cap with a bobble
            cap = r.choice(["wear_red", "wear_teal", "ruana5", "ruana6"])
            b.ball(cap, 0, -0.004, 1.632 * h, 0.117 * h, 1.05, 14, True)
            b.cyl(band, 0, -0.004, 1.622 * h, 1.660 * h, 0.121 * h, 0.120 * h, 16)
            b.ball(band, 0, -0.004, 1.775 * h, 0.034 * h, 1, 8)
        for s, hand in zip((1, -1), HANDS.get(does, (None, None))):
            if hand is None:
                continue
            p = Vector(hand) * h
            high = p.z > 1.6 * h
            elbow = Vector((s * 0.33 * h, 0.10 * h, 1.40 * h)) if high else Vector((s * 0.285 * h, 0.16 * h, 1.05 * h)) * 0.6 + p * 0.4
            tube(b, cloth, (s * 0.14 * h, 0.02, 1.34 * h), elbow, 0.080 * h, 0.076 * h)
            tube(b, "sleeve", elbow, p, 0.050 * h, 0.040 * h)
            b.ball(tone, *p, 0.043 * h, 1.0, 8)
        if does == "mug":
            b.cyl("enamel", 0.07 * h, 0.40 * h, 1.20 * h, 1.29 * h, 0.040, n=12)
            b.cyl("dark", 0.07 * h, 0.40 * h, 1.288 * h, 1.292 * h, 0.034, n=12)
    return h


def guitar(b, h, small=True):
    """Tiple: a small guitar with twelve strings."""
    for u, v, rr in ((-0.22, 0.0, 0.150), (-0.02, 0.05, 0.112)):
        b.extrude("wood2", disc(rr, 20), 0.27, 0.345, u, (1.02 + v) * h)
        b.extrude("tipletop", disc(rr * 0.94, 20), 0.345, 0.352, u, (1.02 + v) * h)
    b.extrude("dark", disc(0.042, 14), 0.352, 0.356, -0.07, 1.055 * h)
    b.bar("wood", (0.06, 0.350, 1.085 * h), (0.50, 0.330, 1.255 * h), 0.046)
    b.box("dark", 0.48, 0.63, 0.315, 0.345, 1.235 * h, 1.315 * h)
    b.box("dark", -0.31, -0.20, 0.350, 0.362, 0.975 * h, 1.00 * h)


def band(b, r):
    """Tiple, long cane flute, big drum, accordion, scraper and a hand drum on reed mats."""
    x0, y0 = at(*BAND), BAND[1]
    for k, (u, w, t, m) in enumerate(((-1.95, 2.2, 5, "mat1"), (0.25, 2.2, -4, "mat2"), (2.35, 2.0, 7, "mat1"))):
        with b.push(x0 + u, -y0, g(x0 + u, y0) + 0.05 + 0.004 * k, t):
            b.box(m, -w / 2, w / 2, -0.85, 0.85, 0, 0.016)
            for j in range(4):
                b.box("ruana4" if j % 2 else "wear_red", -w / 2 + 0.05, w / 2 - 0.05, -0.74 + 0.46 * j, -0.69 + 0.46 * j, 0.016, 0.020)
    for u, d, kind in ((-2.55, 0.25, "tiple"), (-1.50, -0.05, "gaita"), (-0.25, 0.35, "tambora"), (0.95, -0.05, "accordion"), (1.95, 0.30, "drum"), (2.90, 0.10, "guacharaca")):
        x, y = x0 + u, y0 + d
        z, t = g(x, y) + 0.06, look_at_viewer(x, y) + (7 if u < 0 else -7)
        h = campesino(b, x, y, t, r, kind, z=z)
        with b.push(x, -y, z, t):
            if kind == "tiple":
                guitar(b, h)
            elif kind == "gaita":                                   # head of wax and charcoal, mouthpiece of a quill, in the other hand a rattle
                tube(b, "cane", (0.0, 0.20 * h, 1.47 * h), (0.02, 0.52, 0.74 * h), 0.021, 0.021, 9)
                b.ball("dark", 0.0, 0.17 * h, 1.525 * h, 0.040, 1.4, 9)
                b.ball("gourd", -0.20, 0.43, 1.50 * h, 0.080, 1.1, 11)
                b.bar("wood", (-0.20, 0.42, 1.30 * h), (-0.20, 0.43, 1.45 * h), 0.024)
            elif kind == "tambora":                                 # lies on a stand, a skin at either end
                tube(b, "wood2", (-0.30, 0.50, 0.66), (0.30, 0.50, 0.66), 0.27, 0.27, 22)
                for s in (-1, 1):
                    tube(b, "hide", (s * 0.30, 0.50, 0.66), (s * 0.335, 0.50, 0.66), 0.285, 0.282, 22)
                    b._add("hide", [(s * 0.336, 0.50 + 0.282 * math.cos(a), 0.66 + 0.282 * math.sin(a)) for a in [2 * math.pi * i / 22 for i in range(22)]], [tuple(range(22)) if s < 0 else tuple(range(22))[::-1]])
                    for v in (0.32, 0.68):
                        b.bar("wood", (s * 0.22, v, 0.0), (s * 0.22, 1.0 - v, 0.56), 0.042)
                    b.bar("wood2", (s * 0.34, 0.36, 1.16 if s > 0 else 1.22), (s * 0.20, 0.52, 0.95), 0.024)
                for i in range(10):
                    a, c = 2 * math.pi * i / 10, 2 * math.pi * (i + 0.5) / 10
                    b.bar("ruana4", (-0.30, 0.50 + 0.276 * math.cos(a), 0.66 + 0.276 * math.sin(a)), (0.30, 0.50 + 0.276 * math.cos(c), 0.66 + 0.276 * math.sin(c)), 0.014)
            elif kind == "accordion":
                for s in (-1, 1):
                    b.box("wear_red", s * 0.30 - 0.055, s * 0.30 + 0.055, 0.26, 0.44, 0.96 * h, 1.34 * h)
                    b.box("enamel", s * 0.30 - 0.030, s * 0.30 + 0.030, 0.44, 0.452, 1.00 * h, 1.30 * h)
                for k in range(9):
                    u_ = -0.235 + 0.0588 * k
                    b.box("black" if k % 2 else "ruana4", u_ - 0.030, u_ + 0.030, 0.265 + 0.012 * (k % 2), 0.435 - 0.012 * (k % 2), 0.98 * h, 1.32 * h)
            elif kind == "drum":
                drum(b, 0, 0.46, 0, 0.92, 0.17, 0.115, ["wear_red", "ruana4", "wear_teal"])
            elif kind == "guacharaca":
                tube(b, "cane", (0.26, 0.40, 0.90), (-0.28, 0.44, 1.26), 0.032, 0.026, 9)
                for k in range(14):
                    t_ = (k + 1) / 15
                    b.ball("dark", 0.26 - 0.54 * t_, 0.43 + 0.04 * t_, 0.90 + 0.36 * t_ + 0.01, 0.017, 0.5, 5)
    return Vector((x0, y0 - 1.5, 2.4))


# ---------------------------------------------------------------------------
# animals
# ---------------------------------------------------------------------------
def capybara(b, x, y, turn, s=1.0, pose="sit", z=None, flower=False):
    """Barrel on short legs, blunt muzzle, eyes half shut. Looks along +u and at nothing in particular."""
    with b.push(x, -y, g(x, y) if z is None else z, turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        body = lambda rings: barrel(b, [(u * s, w * s, c * s, d * s) for u, w, c, d in rings], ((38, "capy3"), (181, "capy")), 20)
        neck = 0.0
        if pose == "swim":
            b.ball("capy", *q(-0.20, 0, -0.10), 0.28 * s, 0.62, 14)
            hx, hz = 0.22, 0.10
        elif pose == "sit":                                         # the back slopes, the forelegs are short and straight
            body([(-0.60, 0.20, 0.02, 0.03), (-0.56, 0.21, 0.19, 0.18), (-0.42, 0.27, 0.265, 0.262), (-0.20, 0.35, 0.275, 0.295), (0.02, 0.44, 0.245, 0.290), (0.18, 0.52, 0.205, 0.260), (0.30, 0.59, 0.155, 0.200), (0.35, 0.62, 0.02, 0.03)])
            for v in (-0.13, 0.13):
                tube(b, "capy", q(0.17, v, 0.40), q(0.21, v, 0.05), 0.088 * s, 0.048 * s, 9)
                b.ball("capy2", *q(0.25, v, 0.030), 0.058 * s, 0.6, 8)
                b.ball("capy", *q(-0.34, v * 1.60, 0.17), 0.185 * s, 0.92, 12)
                tube(b, "capy2", q(-0.28, v * 1.85, 0.035), q(-0.02, v * 1.95, 0.030), 0.050 * s, 0.040 * s, 8)
            hx, hz, neck = 0.30, 0.74, 0.200
        elif pose == "lie":
            body([(-0.62, 0.20, 0.02, 0.03), (-0.57, 0.21, 0.19, 0.18), (-0.38, 0.235, 0.275, 0.240), (-0.05, 0.24, 0.285, 0.245), (0.22, 0.25, 0.245, 0.235), (0.38, 0.29, 0.16, 0.19), (0.42, 0.32, 0.02, 0.03)])
            for v in (-0.20, 0.20):
                tube(b, "capy2", q(0.24, v, 0.05), q(0.50, v, 0.03), 0.052 * s, 0.038 * s, 8)
            hx, hz, neck = 0.40, 0.42, 0.190
        else:
            legs4(b, ("capy", "capy2"), s, 0.30, -0.34, 0.30, 0.14, 0.03)
            body([(-0.62, 0.44, 0.02, 0.03), (-0.58, 0.43, 0.16, 0.18), (-0.38, 0.42, 0.245, 0.255), (-0.05, 0.41, 0.260, 0.265), (0.24, 0.43, 0.220, 0.245), (0.40, 0.48, 0.14, 0.175), (0.44, 0.50, 0.02, 0.03)])
            hx, hz, neck = 0.42, 0.58, 0.190
        if neck:
            tube(b, "capy", q(hx - 0.22, 0, hz - 0.22), q(hx + 0.04, 0, hz - 0.03), neck * s, 0.125 * s, 16)
            b.ball("capy", *q(hx - 0.11, 0, hz - 0.035), 0.165 * s, 1.02, 16)
        # the head is a brick: as deep in front as at the back, and it ends abruptly
        barrel(b, [((hx + u) * s, (hz + w) * s, c * s, d * s) for u, w, c, d in ((-0.15, -0.02, 0.02, 0.03), (-0.12, -0.02, 0.09, 0.10), (-0.02, 0.0, 0.142, 0.162), (0.12, -0.012, 0.134, 0.156), (0.24, -0.032, 0.122, 0.140), (0.33, -0.045, 0.116, 0.130))], ((181, "capy"),), 18)
        barrel(b, [((hx + u) * s, (hz + w) * s, c * s, d * s) for u, w, c, d in ((0.325, -0.045, 0.116, 0.130), (0.375, -0.048, 0.110, 0.122), (0.400, -0.050, 0.088, 0.098), (0.408, -0.050, 0.01, 0.01))], ((181, "capy2"),), 18)
        for v in (-1, 1):
            b.ball("dark", *q(hx + 0.400, v * 0.045, hz + 0.005), 0.017 * s, 1, 6)
            b.ball("dark", *q(hx + 0.075, v * 0.126, hz + 0.072), 0.022 * s, 0.75, 7)
            tube(b, "capy2", q(hx + 0.035, v * 0.126, hz + 0.096), q(hx + 0.120, v * 0.120, hz + 0.086), 0.016 * s, 0.013 * s, 6)
            b.ball("capy2", *q(hx - 0.075, v * 0.098, hz + 0.145), 0.042 * s, 1.05, 8)
            b.bar("dark", q(hx + 0.404, v * 0.012, hz - 0.080), q(hx + 0.330, v * 0.112, hz - 0.108), 0.010 * s)
        if flower:                                                   # somebody has put a flower on its head
            for k in range(9):
                a = 2 * math.pi * k / 9
                b.ball("daisy", *q(hx + 0.01 + 0.050 * math.cos(a), 0.050 * math.sin(a), hz + 0.172), 0.022 * s, 0.5, 6)
            b.ball("dark", *q(hx + 0.01, 0, hz + 0.180), 0.024 * s, 0.6, 7)


def deer(b, x, y, turn, s=1.0, stag=False, graze=False):
    """White-tailed deer."""
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        legs4(b, ("deer", "deer"), s, 0.36, -0.38, 0.62, 0.095, 0.035)
        barrel(b, [(u * s, w * s, a * s, c * s) for u, w, a, c in ((-0.58, 0.84, 0.01, 0.02), (-0.53, 0.83, 0.10, 0.13), (-0.36, 0.80, 0.145, 0.175), (-0.05, 0.78, 0.155, 0.185), (0.26, 0.80, 0.145, 0.185), (0.46, 0.86, 0.090, 0.130), (0.52, 0.89, 0.01, 0.02))], ((52, "star"), (181, "deer")), 14)
        b.ball("star", *q(-0.57, 0, 0.80), 0.075 * s, 1.7, 9)
        poll, nose = ((0.78, 0.44), (0.90, 0.22)) if graze else ((0.70, 1.28), (0.92, 1.18))
        tube(b, "deer", q(0.42, 0, 0.92), q(poll[0], 0, poll[1]), 0.110 * s, 0.060 * s, 9)
        tube(b, "deer", q(poll[0], 0, poll[1]), q(nose[0], 0, nose[1]), 0.068 * s, 0.038 * s, 8)
        b.ball("dark", *q(nose[0] + 0.02, 0, nose[1]), 0.026 * s, 1, 7)
        for v in (-1, 1):
            tube(b, "deer", q(poll[0] - 0.02, v * 0.05, poll[1] + 0.03), q(poll[0] - 0.07, v * 0.17, poll[1] + 0.10), 0.034 * s, 0.012 * s, 7)
            if stag:
                p = [q(poll[0], v * 0.04, poll[1] + 0.05), q(poll[0] - 0.10, v * 0.15, poll[1] + 0.24), q(poll[0] + 0.08, v * 0.22, poll[1] + 0.42)]
                tube(b, "cane", p[0], p[1], 0.014 * s, 0.011 * s, 6)
                tube(b, "cane", p[1], p[2], 0.011 * s, 0.005 * s, 6)
                tube(b, "cane", p[1], q(poll[0] - 0.02, v * 0.16, poll[1] + 0.40), 0.009 * s, 0.004 * s, 5)


def bear(b, x, y, turn, s=1.0):
    """Spectacled bear, busy with the heart of a puya."""
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        legs4(b, ("bear", "bear"), s, 0.42, -0.46, 0.55, 0.20, 0.05)
        for u, v in ((0.42, -0.2), (0.42, 0.2), (-0.46, -0.2), (-0.46, 0.2)):
            tube(b, "bear", q(u, v, 0.55), q(u + 0.03, v, 0.08), 0.15 * s, 0.10 * s, 9)
        barrel(b, [(u * s, w * s, a * s, c * s) for u, w, a, c in ((-0.78, 0.72, 0.02, 0.03), (-0.72, 0.72, 0.22, 0.25), (-0.45, 0.72, 0.32, 0.33), (0.0, 0.70, 0.32, 0.32), (0.38, 0.74, 0.30, 0.31), (0.58, 0.78, 0.20, 0.22), (0.64, 0.80, 0.02, 0.03))], ((181, "bear"),), 16)
        b.ball("bear", *q(0.78, 0, 0.86), 0.21 * s, 1, 13)
        tube(b, "bearface", q(0.90, 0, 0.82), q(1.06, 0, 0.77), 0.105 * s, 0.070 * s, 10)
        b.ball("dark", *q(1.08, 0, 0.79), 0.036 * s, 1, 7)
        for v in (-1, 1):
            b.ball("bear", *q(0.70, v * 0.15, 1.04), 0.065 * s, 1, 8)
            b.ball("bearface", *q(0.90, v * 0.115, 0.92), 0.075 * s, 1, 9)
            b.ball("dark", *q(0.955, v * 0.125, 0.925), 0.026 * s, 1, 6)


def horse(b, x, y, turn, r, s=1.0):
    """Small mountain horse, saddled, two milk cans on it."""
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        legs4(b, ("horse", "horse2"), s, 0.50, -0.54, 0.84, 0.14)
        barrel(b, [(u * s, w * s, a * s, c * s) for u, w, a, c in ((-0.80, 1.06, 0.02, 0.03), (-0.74, 1.05, 0.17, 0.21), (-0.55, 1.03, 0.235, 0.265), (-0.15, 0.99, 0.250, 0.270), (0.25, 0.99, 0.240, 0.275), (0.52, 1.05, 0.190, 0.265), (0.68, 1.12, 0.110, 0.180), (0.73, 1.16, 0.02, 0.03))], ((181, "horse"),), 18)
        tube(b, "horse", q(0.55, 0, 1.14), q(0.98, 0, 1.56), 0.195 * s, 0.110 * s, 12)
        tube(b, "horse", q(0.96, 0, 1.58), q(1.30, 0, 1.30), 0.115 * s, 0.072 * s, 11)
        b.ball("horse2", *q(1.31, 0, 1.29), 0.074 * s, 1, 9)
        for k in range(9):
            t = k / 8
            tube(b, "horse2", q(0.56 + 0.42 * t - 0.05, 0, 1.33 + 0.36 * t), q(0.50 + 0.42 * t, 0.15, 1.14 + 0.36 * t), 0.045 * s, 0.020 * s, 6)
        for v in (-1, 1):
            tube(b, "horse", q(0.95, v * 0.055, 1.66), q(0.97, v * 0.075, 1.79), 0.032 * s, 0.008 * s, 6)
            b.ball("dark", *q(1.06, v * 0.088, 1.53), 0.019 * s, 1, 6)
        tube(b, "horse2", q(-0.76, 0, 1.18), q(-0.93, 0, 0.45), 0.070 * s, 0.085 * s, 9)
        ring_ = [(u * s, 1.0 * s, 0.262 * s, 0.290 * s) for u in (-0.28, 0.20)]
        barrel(b, ring_, ((60, "horse"), (181, "ruana6")), 18)
        for v in (-1, 1):
            b.cyl("steel", -0.04 * s, v * 0.37 * s, 0.84 * s, 1.16 * s, 0.115 * s, 0.115 * s, 14)
            b.cyl("steel", -0.04 * s, v * 0.37 * s, 1.16 * s, 1.24 * s, 0.115 * s, 0.065 * s, 14)
            b.cyl("steel", -0.04 * s, v * 0.37 * s, 1.24 * s, 1.30 * s, 0.075 * s, 0.075 * s, 14)
        b.bar("cane", q(-0.04, -0.38, 1.24), q(-0.04, 0.38, 1.24), 0.035 * s)


def rabbit(b, x, y, turn, s=1.0):
    with b.push(x, -y, g(x, y), turn):
        b.ball("rabbit", -0.04 * s, 0, 0.11 * s, 0.105 * s, 1.0, 11)
        b.ball("rabbit", 0.09 * s, 0, 0.19 * s, 0.062 * s, 1, 10)
        b.ball("star", -0.145 * s, 0, 0.09 * s, 0.034 * s, 1, 7)
        for v in (-1, 1):
            tube(b, "rabbit", (0.07 * s, v * 0.025 * s, 0.23 * s), (0.03 * s, v * 0.045 * s, 0.37 * s), 0.018 * s, 0.010 * s, 6)
            b.ball("dark", 0.125 * s, v * 0.045 * s, 0.205 * s, 0.010 * s, 1, 6)
            tube(b, "rabbit", (0.07 * s, v * 0.035 * s, 0.10 * s), (0.11 * s, v * 0.035 * s, 0.01), 0.022 * s, 0.016 * s, 6)


def hummingbird(b, x, y, z, turn, s=1.0):
    """Stands in the air before a flower."""
    with b.push(x, -y, z, turn):
        tube(b, "humming", (-0.05 * s, 0, -0.035 * s), (0.03 * s, 0, 0.02 * s), 0.016 * s, 0.026 * s, 9)
        b.ball("humming2", 0.050 * s, 0, 0.040 * s, 0.024 * s, 1, 9)
        tube(b, "dark", (0.068 * s, 0, 0.040 * s), (0.135 * s, 0, 0.030 * s), 0.0045 * s, 0.002 * s, 5)
        b._add("humming", [(-0.04 * s, -0.012 * s, -0.03 * s), (-0.04 * s, 0.012 * s, -0.03 * s), (-0.13 * s, 0.03 * s, -0.10 * s), (-0.13 * s, -0.03 * s, -0.10 * s)], [(0, 1, 2, 3)])
        for v in (-1, 1):
            b._add("wing", [(0.02 * s, v * 0.018 * s, 0.03 * s), (0.05 * s, v * 0.10 * s, 0.10 * s), (0.0, v * 0.155 * s, 0.13 * s), (-0.04 * s, v * 0.09 * s, 0.06 * s)], [(0, 1, 2, 3)])


# ---------------------------------------------------------------------------
# what people have built
# ---------------------------------------------------------------------------
def farmhouse(b, x, y, turn, r, lit):
    """Whitewashed clay walls with a green foot, a veranda, a roof of corrugated iron, smoke from the kitchen."""
    W, D, H = 4.3, 4.6, 2.55
    with b.push(x, -y, g(x, y - 1.5) + 0.10, turn):
        b.box("boulder", -W - 0.5, W + 0.5, -D - 0.2, 1.75, -1.4, 0.0)
        b.box("plank", -W - 0.45, W + 0.45, 0.0, 1.70, 0.0, 0.04)
        b.box("lime", -W, W, -D, 0, 0, H)
        b.box("foot", -W - 0.02, W + 0.02, -D - 0.02, 0.02, 0, 0.72)
        b.box("foot2", -W - 0.025, W + 0.025, -D - 0.025, 0.025, 0.72, 0.78)
        pane = "window" if lit else "pane"
        b.box("paintwood", -0.98, 0.14, 0.0, 0.045, 0, 2.14)
        b.box("warm" if lit else "dark", -0.90, 0.06, 0.03, 0.055, 0.02, 2.08)                    # the door stands open
        b.box("paintwood", 0.06, 0.12, 0.0, 0.95, 0.02, 2.08)
        for u in (-2.95, 1.55, 3.15):
            b.box("paintwood", u - 0.62, u + 0.62, 0.0, 0.05, 0.92, 2.02)
            b.box(pane, u - 0.52, u + 0.52, 0.045, 0.060, 1.02, 1.92)
            for k in (-0.52, 0.0, 0.52):
                b.box("paintwood", u + k - 0.022, u + k + 0.022, 0.055, 0.080, 1.0, 1.94)
            b.box("paintwood", u - 0.52, u + 0.52, 0.055, 0.080, 1.45, 1.49)
            for s in (-1, 1):
                b.box("paintwood2", u + s * 0.92 - 0.27, u + s * 0.92 + 0.27, 0.02, 0.055, 0.94, 2.0)
            b.box("plank", u - 0.66, u + 0.66, 0.04, 0.26, 0.83, 0.90)
            for k in range(4):                                                                  # geraniums in old tins
                c = u - 0.42 + 0.28 * k
                b.cyl(("rust", "enamel", "tin", "foot2")[k], c, 0.16, 0.90, 1.04, 0.065, 0.075, 10)
                for _ in range(9):
                    b.ball(r.choice(["leafgreen", "leafgreen", "geranium", "geranium2"]), c + r.uniform(-0.09, 0.09), 0.17 + r.uniform(-0.06, 0.07), 1.06 + r.uniform(0, 0.17), 0.040, 1, 6)
        ridge, eave = 4.05, 2.28
        iron_roof(b, -W - 0.55, W + 0.55, -D / 2, ridge, 1.95, eave, ("tin", "tin", "rust"))
        iron_roof(b, -W - 0.55, W + 0.55, -D / 2, ridge, -D - 0.5, 2.5, ("tin", "rust", "tin"))
        b.box("tin", -W - 0.55, W + 0.55, -D / 2 - 0.14, -D / 2 + 0.14, ridge - 0.01, ridge + 0.05)
        for s in (-1, 1):
            b._add("lime", [(s * W, 0.0, H), (s * W, -D, H), (s * W, -D / 2, ridge - 0.10)], [(0, 1, 2) if s < 0 else (2, 1, 0)])
        for k in range(6):
            u = -W - 0.2 + (2 * W + 0.4) * k / 5
            b.box("plank", u - 0.06, u + 0.06, 1.50, 1.62, 0.04, 2.36)
        b.box("plank", -W - 0.3, W + 0.3, 1.48, 1.62, 2.26, 2.38)
        b.box("lime", 2.72, 3.22, -3.3, -2.8, 3.0, 4.55)                                          # chimney of the kitchen
        b.box("rust", 2.66, 3.28, -3.36, -2.74, 4.55, 4.64)
        for s in (-1, 1):                                                                       # bench and wood for the stove
            b.box("plank", -2.9 + s * 0.6 - 0.04, -2.9 + s * 0.6 + 0.04, 0.35, 0.68, 0.04, 0.44)
        b.box("plank2", -3.7, -2.1, 0.30, 0.72, 0.44, 0.50)
        for i in range(5):
            for k in range(9 - i):
                tube(b, r.choice(["dead2", "wood"]), (1.0 + 0.17 * k + 0.085 * i, 0.30, 0.13 + 0.15 * i), (1.0 + 0.17 * k + 0.085 * i, 0.78, 0.13 + 0.15 * i), 0.078, n=8)
        for u in (2.95, 3.35, 3.75):                                                            # milk cans
            b.cyl("steel", u, 0.62, 0.04, 0.50, 0.155, 0.155, 16)
            b.cyl("steel", u, 0.62, 0.50, 0.62, 0.155, 0.085, 16)
            b.cyl("steel", u, 0.62, 0.62, 0.72, 0.095, 0.100, 16)
        if lit:
            b.ball("glow", -0.42, 1.25, 2.02, 0.075, 1.1, 10)
    a = math.radians(turn)
    spot = lambda u, v, z: Vector((x + u * math.cos(a) - v * math.sin(a) * -1 * -1, y - v * math.cos(a) - u * math.sin(a) * 0, g(x, y - 1.5) + 0.10 + z))
    return spot(2.97, -3.05, 4.75), spot(-0.42, 1.25, 1.95)


def clothes_line(b, r, x0, y0, x1, y1):
    """Ruanas and blankets drying in the wind."""
    z0, z1 = g(x0, y0), g(x1, y1)
    for x, y, z in ((x0, y0, z0), (x1, y1, z1)):
        tube(b, "dead2", (x, -y, z - 0.2), (x, -y, z + 1.9), 0.05, 0.04, 8)
    n = 5
    for k in range(n):
        t0, t1 = (k + 0.12) / n, (k + 0.84) / n
        m, c = r.choice(RUANAS)
        P, hang = [], r.uniform(0.85, 1.15)
        for j in range(6):
            s = j / 5
            for t in np.linspace(t0, t1, 7):
                sag = 0.22 * (4 * t * (1 - t))
                wave = 0.13 * s * math.sin(7 * t * n + k) + 0.10 * s
                P.append((x0 + (x1 - x0) * t + wave, -(y0 + (y1 - y0) * t) + 0.3 * wave, z0 + (z1 - z0) * t + 1.84 - sag - hang * s))
        for j in range(5):
            b._add(c if j == 3 else m, P, [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for i in range(6)], True)
    last = None
    for t in np.linspace(0, 1, 13):
        p = (x0 + (x1 - x0) * t, -(y0 + (y1 - y0) * t), z0 + (z1 - z0) * t + 1.85 - 0.22 * (4 * t * (1 - t)))
        if last:
            b.bar("dark", last, p, 0.014)
        last = p


def jetty(b, r):
    """Boardwalk over the wet moor and out onto the lagoon. Returns points along its right edge and its end."""
    P = [Vector((at(*q), q[1])) for q in JETTY]
    out, run = [], 0.0
    for a, c in zip(P, P[1:]):
        d = c - a
        n = int(d.length / 0.24)
        t = math.degrees(math.atan2(d.y, d.x))
        for k in range(n + 1):
            p = a + d * k / n
            z = max(g(p.x, p.y) + 0.02, WATER + 0.34)
            with b.push(p.x, -p.y, z, t):
                b.box(r.choice(["plank", "plank2", "plank"]), -0.105, 0.105, -0.72 + r.uniform(-0.03, 0.03), 0.72 + r.uniform(-0.03, 0.03), 0, 0.05)
            run += d.length / n
            if k % 9 == 0:
                u = Vector((d.y, -d.x)).normalized()
                for s in (-1, 1):
                    e = p + u * 0.70 * s
                    tube(b, "dead2", (e.x, -e.y, WATER - 0.9), (e.x, -e.y, z + 0.12), 0.055, 0.050, 8)
                out.append((p + u * 0.62, z))
    end = P[-1]
    with b.push(end.x, -end.y, WATER + 0.34, 0):                                                 # platform at its end
        for k in range(13):
            b.box(r.choice(["plank", "plank2"]), -1.56 + 0.24 * k - 0.11, -1.56 + 0.24 * k + 0.11, -1.25, 1.25, 0, 0.055)
        for u in (-1.5, 0, 1.5):
            for v in (-1.15, 1.15):
                tube(b, "dead2", (u, v, -1.2), (u, v, 0.10), 0.07, 0.06, 8)
    return out, end, WATER + 0.395


def board(b, mats, x, y):
    """Signpost of weathered wood."""
    with b.push(x, -y, g(x, y), look_at_viewer(x, y) - 4):
        for u in (-1.05, 1.05):
            tube(b, "dead2", (u, 0.0, -0.2), (u + 0.02, 0.0, 1.58), 0.075, 0.062, 10)
        b.box("plank", -1.24, 1.24, 0.06, 0.11, 0.96, 1.40)
        b.box("plank2", -1.18, 1.20, 0.06, 0.11, 0.58, 0.91)
        writing(b, mats, "SUMAPAZ", 0.330, 0, 0.115, 1.065)
        writing(b, mats, "PÁRAMO · COLOMBIA", 0.158, 0, 0.115, 0.690)
        for s in (-1, 1):                                                                       # little roof
            b.bar("plank2", (0, 0.02, 1.80), (s * 1.42, 0.02, 1.50), 0.07)
        b._add("plank2", [(-1.45, -0.18, 1.50), (-1.45, 0.24, 1.50), (0, 0.24, 1.84), (0, -0.18, 1.84)], [(0, 1, 2, 3)])
        b._add("plank2", [(1.45, -0.18, 1.50), (1.45, 0.24, 1.50), (0, 0.24, 1.84), (0, -0.18, 1.84)], [(3, 2, 1, 0)])


def table(b, x, y, turn, lit):
    """Hot cane juice, fresh cheese and bread for everybody."""
    with b.push(x, -y, g(x, y), turn):
        b.box("plank", -0.95, 0.95, -0.36, 0.36, 0.72, 0.77)
        for s in (-0.82, 0.82):
            for v in (-0.28, 0.28):
                b.bar("dead2", (s, v, 0), (s, v, 0.74), 0.06)
        b.cyl("enamel2", -0.52, 0.0, 0.77, 1.02, 0.175, 0.165, 18)                                 # big enamel pot
        b.cyl("enamel2", -0.52, 0.0, 1.02, 1.05, 0.178, 0.10, 18)
        b.ball("dark", -0.52, 0, 1.07, 0.025, 1, 7)
        for k in range(6):
            b.cyl(("enamel", "enamel2")[k % 2], -0.20 + 0.12 * k, 0.20 + 0.03 * (k % 2), 0.77, 0.86, 0.040, n=12)
        b.cyl("cheese", 0.16, -0.04, 0.77, 0.86, 0.14, n=18)
        b.cyl("cheese", 0.50, -0.06, 0.77, 0.87, 0.15, n=18)
        for k in range(8):
            b.ball("bread", 0.74 + 0.09 * math.cos(k * 0.8), 0.06 + 0.10 * math.sin(k * 0.8), 0.81 + 0.045 * (k > 4), 0.056, 0.7, 8)
    a = math.radians(turn)
    return lantern(b, x + 0.86 * math.cos(a), -y + 0.86 * math.sin(a), g(x, y) + 0.77, lit, 0.9)


def life(b, mats, time):
    r = random.Random(53)
    lit = time != "day"
    lamps = {"small": []}
    board(b, mats, at(*SIGN), SIGN[1])
    lamps["band"] = band(b, r)
    hx, hy = at(*HOUSE), HOUSE[1]
    lamps["chimney"], lamps["porch"] = farmhouse(b, hx, hy, 0, r, lit)
    side, end, deck = jetty(b, r)
    for p, z in (side[1], side[-2]):
        lamps["small"].append(lantern(b, p.x, -p.y, z + 0.05, lit, 1.25))
    lamps["small"].append(lantern(b, end.x + 1.35, -end.y + 1.0, deck, lit, 1.3))
    lamps["small"].append(table(b, at(1172, 15.8), 15.8, -4, lit))
    fx, fy = at(*FIRE), FIRE[1]
    lamps["fire"] = camp_fire(b, fx, fy, lit)
    # round the fire
    for dx, dy, t in ((-1.55, 0.50, 72), (-0.95, 1.50, 148), (1.00, 1.50, -150)):
        u, v = fx + dx, fy + dy
        with b.push(u, -v, g(u, v), t):
            b.cyl("dead2", 0, -0.02, 0, 0.44, 0.20, 0.19, 12)
        campesino(b, u, v, t, r, r.choice(["mug", "fire"]), sits=True, z=g(u, v) - 0.02)
    # watching, chatting, clapping
    for px, y, n in ((-240, 13.0, 3), (40, 16.0, 2), (2010, 14.0, 3), (2400, 12.4, 2), (1246, 16.6, 2), (1092, 16.9, 1)):
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.85, 1.05), y + r.uniform(-0.3, 0.3)
            campesino(b, x, d, look_at_viewer(x, d) + r.uniform(-30, 30), r, r.choice(["clap", "mug", "", "point", "clap", "cheer", ""]), child=r.random() < 0.25)
    for px, y, t in ((350, 15.8, 10), (1946, 16.8, -14), (-130, 15.2, 20), (2250, 15.6, -20)):       # visitors with rucksacks
        hiker(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, z=g(at(px, y), y), lamp=time == "night")
    for px, y, t in ((1722, 30.4, 10), (1968, 31.0, -25)):                                           # at the house
        campesino(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, "mug")
    campesino(b, hx - 2.9, hy - 0.5, 0, r, "mug", sits=True, z=g(hx, hy - 1.5) + 0.16)
    # animals
    horse(b, at(1560, 28.0), 28.0, 196, r, 1.0)
    campesino(b, at(1500, 28.4), 28.4, 40, r, "")
    clothes_line(b, r, at(2070, 33.0), 33.0, at(2260, 31.0), 31.0)
    dog(b, at(1385, 14.2), 14.2, 160, g(at(1385, 14.2), 14.2))
    for px, y, t, s, stag, e in ((1300, 64.0, 190, 1.25, True, False), (1346, 70.0, 165, 1.15, False, True), (1262, 76.0, 12, 1.1, False, True)):
        deer(b, at(px, y), y, t, s, stag, e)
    bear(b, at(152, 58.0), 58.0, 8, 1.45)
    for px, y, t in ((1232, 13.4, 200), (1392, 11.7, 20), (1968, 9.9, 170)):
        rabbit(b, at(px, y), y, t, 1.15)
    for px, y, row, t in ((112, 8.8, 486, 190), (1846, 9.2, 452, -5)):                               # before the flowers of the tall ones
        hummingbird(b, at(px, y), y, 1.2 + (660 - row) * y / F, t, 1.05)
    # and they
    ex, ey = end.x, end.y
    capybara(b, ex + 0.45, ey - 0.45, 196, 1.30, "sit", deck)
    if time != "day":
        capybara(b, ex - 1.05, ey - 0.25, 296, 1.20, "sit", deck)
        capybara(b, at(1010, 27.0), 27.0, 186, 1.25, "swim", WATER)
    if time == "night":
        capybara(b, at(548, 14.7), 14.7, 205, 1.10, "sit", flower=True)                             # by the fire
        capybara(b, at(604, 13.4), 13.4, 172, 1.0, "lie")
        capybara(b, at(1090, 31.0), 31.0, 200, 1.25, "swim", WATER)
        capybara(b, at(1290, 14.4), 14.4, 20, 1.15, "sit")                                           # listens to the music
    for px, y in ((20, 10.4), (246, 10.8), (1414, 11.6), (1276, 12.4), (1846, 11.4), (-170, 10.8), (2130, 10.8)):
        x = at(px, y)
        lamps["small"].append(lantern(b, x, -y, g(x, y), lit, 1.25))
    return lamps


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def moor(m):
    """Moss, short straw-coloured grass and black peat; wet towards the lagoon."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry")

    def noise(scale, detail, rough=0.6):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        return n.outputs["Fac"]

    close = ramp_node(N, L, noise(0.75, 8.0, 0.66), [(0.28, (0.045, 0.036, 0.024)), (0.38, (0.088, 0.110, 0.028)), (0.50, (0.155, 0.190, 0.045)), (0.60, (0.255, 0.240, 0.075)), (0.74, (0.400, 0.325, 0.130))])
    wide = ramp_node(N, L, noise(0.055, 9.0, 0.70), [(0.30, (0.085, 0.095, 0.030)), (0.46, (0.175, 0.170, 0.055)), (0.58, (0.270, 0.225, 0.085)), (0.72, (0.360, 0.280, 0.120))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(number(N, L, "far"), mix.inputs[0])
    L.new(close, mix.inputs[1])
    L.new(wide, mix.inputs[2])
    wet = N.new("ShaderNodeMixRGB")
    L.new(math_node(N, L, "MULTIPLY", number(N, L, "wet"), 0.88), wet.inputs[0])
    L.new(mix.outputs[0], wet.inputs[1])
    wet.inputs[2].default_value = (0.034, 0.028, 0.018, 1)
    L.new(wet.outputs[0], bsdf.inputs["Base Color"])
    rough = math_node(N, L, "SUBTRACT", 0.95, math_node(N, L, "MULTIPLY", number(N, L, "wet"), 0.62))
    L.new(rough, bsdf.inputs["Roughness"])
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.8, 0.06
    L.new(noise(7.0, 7.0, 0.7), b.inputs["Height"])
    L.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def rock_and_grass(m):
    """Ridges: bare grey rock where it is steep, tawny moorland where anything can hold on."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    geo, sep = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.030, 9.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    steep = math_node(N, L, "ADD", sep.outputs["Z"], math_node(N, L, "MULTIPLY", math_node(N, L, "SUBTRACT", n.outputs["Fac"], 0.5), 0.75))
    rock = ramp_node(N, L, n.outputs["Fac"], [(0.30, (0.085, 0.082, 0.085)), (0.52, (0.205, 0.195, 0.190)), (0.70, (0.335, 0.315, 0.290))])
    green = ramp_node(N, L, n.outputs["Fac"], [(0.30, (0.070, 0.092, 0.030)), (0.55, (0.155, 0.155, 0.050)), (0.72, (0.270, 0.225, 0.090))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(ramp_node(N, L, steep, [(0.56, (0, 0, 0)), (0.70, (1, 1, 1))]), mix.inputs[0])
    L.new(rock, mix.inputs[1])
    L.new(green, mix.inputs[2])
    mp, f = N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise")                         # cracks and bedding
    mp.inputs["Rotation"].default_value, mp.inputs["Scale"].default_value = (0, math.radians(20), 0), (0.030, 0.045, 0.16)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], f.inputs["Vector"])
    f.inputs["Scale"].default_value, f.inputs["Detail"].default_value, f.inputs["Roughness"].default_value = 1.0, 9.0, 0.68
    dark = N.new("ShaderNodeMixRGB")
    dark.blend_type, dark.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(mix.outputs[0], dark.inputs[1])
    L.new(ramp_node(N, L, f.outputs["Fac"], [(0.36, (0.48, 0.47, 0.50)), (0.50, (1.0, 1.0, 1.0)), (0.66, (1.28, 1.24, 1.16))]), dark.inputs[2])
    L.new(dark.outputs[0], bsdf.inputs["Base Color"])
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.9, 9.0
    L.new(f.outputs["Fac"], b.inputs["Height"])
    L.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def still(m, time):
    """Black water of the moor: a mirror with a breath of wind on it."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.6
    geo, mp, n, bump = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (0.16, 0.9, 1)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 3.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.10, 0.10
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def lichen(N, L, geo, col):
    """Pale and orange spots on the stone."""
    v = N.new("ShaderNodeTexNoise")
    v.inputs["Scale"].default_value, v.inputs["Detail"].default_value, v.inputs["Roughness"].default_value = 3.4, 9.0, 0.72
    L.new(geo.outputs["Position"], v.inputs["Vector"])
    m = N.new("ShaderNodeMixRGB")
    L.new(ramp_node(N, L, v.outputs["Fac"], [(0.55, (0, 0, 0)), (0.60, (1, 1, 1))]), m.inputs[0])
    L.new(col, m.inputs[1])
    L.new(ramp_node(N, L, v.outputs["Fac"], [(0.60, (0.42, 0.45, 0.36)), (0.68, (0.46, 0.44, 0.24)), (0.74, (0.62, 0.30, 0.06))]), m.inputs[2])
    return m.outputs[0]


def materials(time):
    night = time == "night"
    M = Materials({"day": (0.60, 0.73, 0.88), "evening": (0.66, 0.38, 0.47), "night": (0.060, 0.080, 0.175)}[time], {"day": 3000, "evening": 3000, "night": 1700}[time])
    M.make("moor", (0.2, 0.2, 0.06), rough=0.95)
    moor(M["moor"])
    M.make("ridge", (0.2, 0.19, 0.18), rough=0.95)
    rock_and_grass(M["ridge"])
    M.make("lagoon", (0.010, 0.013, 0.014), rough=0.04, vary=0.1)
    still(M["lagoon"], time)
    M.make("fall", (0.86, 0.90, 0.94), rough=0.5, vary=0.05, emit=(0.80, 0.88, 1.0), power={"day": 0.42, "evening": 0.16, "night": 0.045}[time])
    for n, c, v, share in (("skirt", (0.270, 0.180, 0.100), 0.40, 0), ("skirt2", (0.420, 0.300, 0.175), 0.35, 0), ("core", (0.075, 0.046, 0.028), 0.3, 0), ("wool", (0.360, 0.430, 0.285), 0.20, 0.24), ("wool2", (0.480, 0.545, 0.375), 0.16, 0.24),
                           ("young", (0.660, 0.690, 0.500), 0.10, 0.20), ("stalk", (0.400, 0.400, 0.215), 0.15, 0), ("daisy", (0.900, 0.620, 0.035), 0.12, 0.20), ("turf", (0.130, 0.170, 0.040), 0.35, 0.25), ("turf2", (0.225, 0.235, 0.065), 0.30, 0.25),
                           ("straw", (0.470, 0.370, 0.150), 0.28, 0.25), ("straw2", (0.580, 0.470, 0.220), 0.25, 0.25), ("spine", (0.250, 0.320, 0.190), 0.20, 0.10), ("spike", (0.560, 0.560, 0.330), 0.20, 0.10), ("spike2", (0.330, 0.300, 0.170), 0.25, 0),
                           ("lupin", (0.130, 0.120, 0.540), 0.25, 0.20), ("lupin2", (0.300, 0.220, 0.700), 0.20, 0.20), ("redmoss", (0.440, 0.105, 0.040), 0.25, 0), ("redmoss2", (0.330, 0.150, 0.050), 0.30, 0), ("rush", (0.190, 0.220, 0.070), 0.30, 0.15)):
        M.make(n, c, rough=0.85, vary=v, scale=0.9)
        if share:
            thin(M[n], share)
    M.make("cushion", (0.120, 0.200, 0.050), vary=0.30, scale=16.0, bump=0.6)
    M.make("star", (0.850, 0.850, 0.790), vary=0.05)
    M.make("boulder", (0.230, 0.220, 0.215), vary=0.35, scale=2.2, bump=0.6, extra=lichen)
    M.make("rock", (0.23, 0.22, 0.21), vary=0.3, scale=5.0, bump=0.4)
    M.make("lime", (0.800, 0.775, 0.710), vary=0.07, scale=1.2, streaks=0.14)
    M.make("foot", (0.060, 0.235, 0.150), vary=0.15, scale=2.0, streaks=0.10)
    M.make("foot2", (0.620, 0.120, 0.060), vary=0.10)
    M.make("paintwood", (0.440, 0.085, 0.045), vary=0.15, scale=5.0)
    M.make("paintwood2", (0.065, 0.260, 0.170), vary=0.15, scale=5.0)
    M.make("tin", (0.420, 0.440, 0.455), rough=0.45, vary=0.16, scale=1.4, streaks=0.16)
    M.make("rust", (0.340, 0.155, 0.075), vary=0.35, scale=2.6, streaks=0.25)
    M.make("steel", (0.560, 0.570, 0.580), rough=0.35, vary=0.08)
    M.make("plank", (0.340, 0.255, 0.180), vary=0.28, scale=5.0, streaks=0.3)
    M.make("plank2", (0.270, 0.200, 0.140), vary=0.28, scale=5.0, streaks=0.3)
    M.make("dead2", (0.200, 0.145, 0.100), vary=0.35, scale=5.0, bump=0.4)
    M.make("wood", (0.270, 0.165, 0.095), vary=0.3, scale=5.0)
    M.make("wood2", (0.400, 0.195, 0.080), rough=0.5, vary=0.2, scale=5.0)
    M.make("tipletop", (0.700, 0.460, 0.210), rough=0.4, vary=0.1, scale=6.0)
    M.make("cane", (0.560, 0.420, 0.210), vary=0.2, scale=6.0)
    M.make("hide", (0.800, 0.690, 0.510), vary=0.12, scale=6.0)
    M.make("gourd", (0.600, 0.360, 0.130), rough=0.5, vary=0.2, scale=6.0)
    M.make("letters", (0.930, 0.870, 0.690), vary=0.05)
    M.make("pane", (0.080, 0.105, 0.120), rough=0.08)
    M.make("window", (1.0, 0.72, 0.36), emit=(1.0, 0.60, 0.24), power=2.6 if night else 1.5)
    M.make("warm", (0.80, 0.42, 0.18), emit=(1.0, 0.50, 0.18), power=1.3 if night else 0.8)
    M.make("glow", (1.0, 0.80, 0.45), emit=(1.0, 0.68, 0.30), power=9.0 if night else 5.0)
    M.make("lampglass", (0.86, 0.86, 0.80), rough=0.15)
    M.make("lamp_red", (0.50, 0.050, 0.030), rough=0.35)
    M.make("flame", (1.0, 0.5, 0.1), emit=(1.0, 0.36, 0.07), power=6.5)
    M.make("flame2", (1.0, 0.75, 0.3), emit=(1.0, 0.66, 0.22), power=9.0)
    M.make("headlamp", (1, 1, 1), emit=(0.85, 0.92, 1.0), power=14.0)
    M.make("dark", (0.030, 0.026, 0.026))
    M.make("black", (0.022, 0.022, 0.026), rough=0.5)
    M.make("wing", (0.55, 0.58, 0.60), rough=0.4)
    M.make("humming", (0.030, 0.420, 0.250), rough=0.25, vary=0.15, scale=20.0)
    M.make("humming2", (0.240, 0.110, 0.560), rough=0.25, vary=0.15, scale=20.0)
    for n, c in (("ruana1", (0.360, 0.330, 0.300)), ("ruana2", (0.700, 0.640, 0.530)), ("ruana3", (0.235, 0.140, 0.085)), ("ruana4", (0.820, 0.770, 0.660)), ("ruana5", (0.420, 0.060, 0.055)), ("ruana6", (0.075, 0.125, 0.255)),
                 ("sleeve", (0.300, 0.330, 0.400)), ("skirt1", (0.050, 0.055, 0.085)), ("skirt3", (0.300, 0.070, 0.110)), ("denim", (0.095, 0.145, 0.260)), ("pants1", (0.110, 0.105, 0.110)), ("pants3", (0.170, 0.190, 0.140)),
                 ("rubber1", (0.030, 0.032, 0.036)), ("rubber2", (0.800, 0.560, 0.050)), ("rubber3", (0.060, 0.190, 0.090)), ("felt1", (0.055, 0.046, 0.042)), ("felt2", (0.300, 0.205, 0.130)), ("felt3", (0.190, 0.180, 0.175)), ("straw3", (0.740, 0.620, 0.390)),
                 ("skin1", (0.620, 0.380, 0.260)), ("skin2", (0.480, 0.280, 0.180)), ("skin3", (0.720, 0.480, 0.360)), ("hair1", (0.022, 0.017, 0.015)), ("hair2", (0.065, 0.040, 0.026)), ("hair3", (0.400, 0.390, 0.380)), ("lips", (0.420, 0.130, 0.110)),
                 ("wear_red", (0.620, 0.050, 0.045)), ("wear_orange", (0.820, 0.270, 0.040)), ("wear_yellow", (0.820, 0.590, 0.060)), ("wear_teal", (0.030, 0.330, 0.340)), ("wear_blue", (0.050, 0.170, 0.500)), ("wear_violet", (0.260, 0.100, 0.400)),
                 ("wear_pink", (0.720, 0.140, 0.300)), ("wear_lime", (0.420, 0.580, 0.080)), ("cap1", (0.780, 0.760, 0.700)), ("cap2", (0.090, 0.110, 0.200)), ("boot", (0.180, 0.110, 0.070)), ("sock", (0.620, 0.600, 0.560)),
                 ("mat1", (0.560, 0.430, 0.230)), ("mat2", (0.440, 0.340, 0.190)), ("enamel", (0.820, 0.840, 0.850)), ("enamel2", (0.060, 0.170, 0.400)), ("cheese", (0.900, 0.860, 0.720)), ("bread", (0.640, 0.380, 0.150)),
                 ("leafgreen", (0.090, 0.210, 0.060)), ("geranium", (0.760, 0.050, 0.060)), ("geranium2", (0.840, 0.300, 0.420)), ("capy3", (0.470, 0.310, 0.165)),
                 ("deer", (0.360, 0.235, 0.140)), ("bear", (0.026, 0.023, 0.024)), ("bearface", (0.700, 0.590, 0.430)), ("horse", (0.300, 0.130, 0.060)), ("horse2", (0.050, 0.035, 0.030)), ("rabbit", (0.380, 0.300, 0.220)),
                 ("caramel", (0.560, 0.330, 0.150)), ("caramel2", (0.340, 0.180, 0.080)), ("s_white", (0.820, 0.800, 0.760)), ("s_red", (0.640, 0.070, 0.050))):
        M.make(n, c, vary=0.12, scale=4.0)
    M.make("capy", (0.370, 0.215, 0.100), vary=0.28, scale=9.0, streaks=0.25)
    M.make("capy2", (0.170, 0.100, 0.060), vary=0.2, scale=9.0)
    M.make("pants2", (0.210, 0.180, 0.150), vary=0.12, scale=4.0)
    mats_.update(M)
    return M


SUN = (1296, 370)                                                                              # canvas: where it sinks behind the ridges
MOON = (1120, 196)
MIST = {"day": ((0.70, 0.78, 0.86), (0.96, 0.97, 0.98)), "evening": ((0.74, 0.43, 0.43), (1.0, 0.70, 0.42)), "night": ((0.050, 0.068, 0.150), (0.24, 0.30, 0.46))}


def lights(time, lamps):
    gold = (1.0, 0.62, 0.30)
    if time == "day":
        heaven((0.80, 0.88, 0.98), (0.34, 0.52, 0.88), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 6.0, (1.0, 0.90, 0.73), aim=(0.86, 0.30, 49.58))
        s.data.angle = math.radians(1.6)
        return
    if time == "evening":
        heaven((1.0, 0.56, 0.40), (0.34, 0.26, 0.64), 0.80)
        light("afterglow", "SUN", (0, 0, 50), 1.35, (1.0, 0.40, 0.30), aim=(0.84, 0.50, 49.58)).data.angle = math.radians(16)
        d = Vector(((SUN[0] - 960) / F, 1.0, (660 - SUN[1]) / F))
        light("sun", "SUN", (0, 0, 50), 9.0, (1.0, 0.52, 0.22), aim=(-d.x, -d.y, 50 - d.z)).data.angle = math.radians(1.5)
        k = 0.42
    else:
        heaven((0.13, 0.19, 0.46), (0.050, 0.085, 0.27), 0.52)
        d = Vector(((MOON[0] - 960) / F, 1.0, (660 - MOON[1]) / F))
        light("moon", "SUN", (0, 0, 50), 1.5, (0.56, 0.70, 1.0), aim=(-d.x, -d.y, 50 - d.z)).data.angle = math.radians(1.2)
        light("starlight", "SUN", (0, 0, 50), 0.75, (0.44, 0.58, 1.0), aim=(0.86, 0.34, 49.6)).data.angle = math.radians(8)
        k = 1.0
    p = lamps["fire"]
    light("fire", "POINT", p, 270, (1.0, 0.46, 0.14), 0.25)
    light("fire2", "POINT", (p.x, p.y - 1.4, p.z + 0.5), 90, (1.0, 0.46, 0.14), 0.4).visible_glossy = False
    for q in lamps["small"]:
        light("lamp", "POINT", (q.x, q.y - 0.14, q.z + 0.1), k * 26, gold, 0.06).visible_glossy = False
    p = lamps["band"]
    light("band", "SPOT", (p.x * 0.85, 9.4, 4.2), k * 620, (1.0, 0.74, 0.46), 0.5, (p.x, BAND[1] + 0.3, 1.1), 64).visible_glossy = False
    p = lamps["porch"]
    light("porch", "POINT", (p.x, p.y - 0.25, p.z), k * 150, gold, 0.1).visible_glossy = False
    light("yard", "SPOT", (p.x - 3.0, p.y - 9.0, 4.6), k * 950, (1.0, 0.74, 0.46), 0.6, (p.x + 0.4, p.y, 1.4), 62).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 640 if time == "evening" else 760, (1.0, 0.82, 0.62), 2.2, (0, 8.5, 0), 112).visible_glossy = False
    for px, y, n, s, a in HEROES[:12]:                                                            # the tall ones, lit from the ground
        x = at(px, y)
        side = 1 if px < 960 else -1
        light("plant", "SPOT", (x + side * 1.5, y - 2.6, 0.35), k * (170 + 8 * y), (1.0, 0.64, 0.34), 0.25, (x, y, 1.7), 76).visible_glossy = False
    if time == "night":                                                                         # light of other farms on the slopes
        for px, y, e in ((2240, 92, 1.0), (1500, 120, 0.8), (-40, 96, 0.9), (330, 130, 0.7)):
            x = at(px, y)
            light("farm", "POINT", (x, y, g(x, y) + 4), e * 5200, (1.0, 0.56, 0.24), 1.0).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    terrain(mats, float(opt.get("--scale", 1)) > 0.6)
    fall = waterfall(mats)
    lo, hi = MIST[time]
    thick = {"day": 1.0, "evening": 0.72, "night": 0.80}[time]
    clouds(lo, hi, ((398, -420, 2700, 48, 3.0, 0.60 * thick, 190.0), (880, -420, 2700, 130, 9.0, 0.92 * thick, 230.0)))
    b = Builder()
    lamps = life(b, mats, time)
    b.finish(mats, "b_")
    plants(mats)
    lights(time, lamps)
    name = "sumapaz_" + time
    if "--part" in opt:                                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")
    render(name + ("_part" + opt.get("--tag", "") if "--part" in opt else ""), opt, {"day": 0.05, "evening": 0.12, "night": 0.62}[time])
    if "--part" not in opt:
        line = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda q, near, low: [round(c) for c in canvas(q)] + [round(max(low, near / q.y))]
        glow = []
        if time != "day":
            glow = [dot(lamps["fire"], 1400, 40.0), dot(lamps["porch"], 900, 20.0)] + [dot(q, 420, 14.0) for q in lamps["small"]]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "smoke": [round(c) for c in canvas(lamps["chimney"])], "fire": [round(c) for c in canvas(lamps["fire"])], "fall": fall, "edge": line}, f)


if __name__ == "__main__":
    main()
