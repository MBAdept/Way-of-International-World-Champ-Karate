"""Stage "Madagaskar": own model of an avenue of old baobabs in the west of the
island, with a sandy road, ponds, zebu cart, thatched stall and a small salegy
band, in the late afternoon and at night under the Milky Way.

    /opt/bl/bin/python tools/stages/madagaskar.py day|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/madagaskar_<time>.png (transparent sky); paint.py adds the
sky and the brushwork. Not to scale: moved together for the view of the game.
Same eye point as in sevilla.py.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, leaves  # noqa: E402
from dojo import grow, limb, put, ripples, stone  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from sevilla import at, light, render  # noqa: E402

# the avenue: x, distance, height, radius of the trunk, shape (0..5)
TREES = [(-11.4, 17.0, 26.0, 1.75, 0), (13.2, 20.5, 25.0, 1.60, 1), (-13.2, 29.0, 23.0, 1.50, 2), (13.6, 35.0, 20.5, 1.45, 3), (-12.6, 43.0, 21.5, 1.40, 4),
         (14.2, 51.0, 24.0, 1.55, 5), (-14.6, 59.0, 25.0, 1.60, 1), (13.6, 71.0, 21.0, 1.35, 0), (-14.0, 79.0, 23.0, 1.50, 3), (12.6, 92.0, 24.0, 1.45, 2),
         (-15.0, 104.0, 24.0, 1.55, 5), (11.0, 122.0, 25.0, 1.55, 4), (-18.0, 138.0, 23.0, 1.45, 0), (6.0, 160.0, 24.0, 1.50, 1), (-24.0, 180.0, 25.0, 1.50, 2),
         # away from the road
         (-43.0, 47.0, 24.0, 1.60, 3), (39.0, 37.0, 21.5, 1.60, 5), (-39.0, 64.0, 22.0, 1.45, 5), (38.0, 60.0, 25.0, 1.60, 2), (52.0, 82.0, 22.0, 1.40, 4),
         (-58.0, 88.0, 25.0, 1.60, 1), (-84.0, 116.0, 24.0, 1.55, 4), (83.0, 104.0, 26.0, 1.60, 0), (44.0, 150.0, 24.0, 1.50, 3), (-50.0, 170.0, 25.0, 1.50, 0),
         (118.0, 165.0, 24.0, 1.50, 1), (-140.0, 190.0, 24.0, 1.50, 2), (70.0, 230.0, 25.0, 1.55, 5), (-95.0, 250.0, 25.0, 1.55, 3), (190.0, 250.0, 24.0, 1.55, 4)]
PONDS = [(30.0, 22.0, 14.0, 8.2), (-31.0, 26.0, 17.0, 9.5), (50.0, 50.0, 14.0, 7.0)]            # x, distance, half axes
WATER = -0.03
TORCHES = [(-9.0, 12.4), (10.5, 12.8), (-7.6, 20.5), (7.6, 23.5), (-7.2, 34.0), (7.0, 38.0), (-7.6, 52.0), (6.2, 58.0)]
FIRE = (-4.5, 17.4)                                                                             # camp fire at the roadside


# ---------------------------------------------------------------------------
# the ground
# ---------------------------------------------------------------------------
def middle(y):
    """The road bends a little to the left in the distance."""
    return -0.0008 * np.maximum(0.0, y - 20.0) ** 2


def road(X, Y):
    """> 0 on the sand: metres to the edge of the road, wide open where the fighters stand."""
    t = np.clip((Y - 13.0) / 12.0, 0, 1)
    half = 11.0 - 6.2 * t * t * (3 - 2 * t)
    return half + 1.6 * (fbm(X, Y, 5.0, 3, 5) - 0.5) - np.abs(X - middle(Y))


def pond(X, Y):
    """< 1 inside a pond."""
    q = np.full_like(X, 9.0)
    for cx, cy, a, c in PONDS:
        q = np.minimum(q, np.hypot((X - cx) / a, (Y - cy) / c))
    return q + 0.30 * (fbm(X, Y, 7.0, 3, 9) - 0.5)


def ground(X, Y):
    s = road(X, Y)
    x = X - middle(Y)
    z = 0.10 * np.clip(-s / 1.4, 0, 1) + 0.16 * (fbm(X, Y, 9.0, 4, 3) - 0.5) * np.clip(0.25 - s * 0.2, 0.25, 1)
    for c, deep in ((-2.75, 0.024), (-1.25, 0.030), (1.30, 0.020), (2.80, 0.028)):               # ruts of the carts
        way = x - c - 0.7 * (fbm(X * 0 + c, Y, 7.0, 3, 13) - 0.5)
        worn = np.clip(s, 0, 1) * np.clip(2.4 * fbm(X * 0.6 + 3 * c, Y, 3.4, 3, 14) - 0.7, 0, 1)                # blown over in places
        z -= worn * (deep * np.exp(-(way / 0.085) ** 2) - 0.009 * np.exp(-((np.abs(way) - 0.19) / 0.07) ** 2))
    k = np.clip((1.12 - pond(X, Y)) / 0.30, 0, 1)
    return z * (1 - k) - 0.55 * k * k * (3 - 2 * k)


def g(x, y):
    return float(ground(np.array([float(x)]), np.array([float(y)]))[0])


def terrain(mats):
    r = np.random.default_rng(4)
    prints = [(px, py, r.uniform(-0.6, 0.6) + (0 if r.random() < 0.6 else 1.57)) for px, py in zip(r.uniform(-7.5, 7.5, 170), r.uniform(1.8, 12.0, 170))]
    for k, (x0, x1, y0, y1, step, low) in enumerate(((-17, 17, 1.3, 11.5, 0.05, 0.0), (-52, 58, 11.4, 34, 0.16, 0.0), (-130, 140, 33.8, 95, 0.55, -0.02), (-520, 520, 94, 420, 3.0, -0.05),
                                                     (-3400, 3400, 415, 2300, 25.0, -0.4))):
        xs, ys = np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)
        X, Y = np.meshgrid(xs, ys)
        Z = ground(X, Y) + low
        if k == 0:
            for px, py, a in prints:                                                           # footprints of the audience
                for side in (-1, 1):
                    cx, cy = px + side * 0.10 * math.cos(a) + side * 0.17 * math.sin(a), py - side * 0.10 * math.sin(a) + side * 0.17 * math.cos(a)
                    i0, i1 = np.searchsorted(xs, (cx - 0.3, cx + 0.3))
                    j0, j1 = np.searchsorted(ys, (cy - 0.3, cy + 0.3))
                    u, v = X[j0:j1, i0:i1] - cx, Y[j0:j1, i0:i1] - cy
                    q = np.hypot((u * math.cos(a) - v * math.sin(a)) / 0.062, (u * math.sin(a) + v * math.cos(a)) / 0.145)
                    Z[j0:j1, i0:i1] += 0.012 * np.exp(-((q - 1.35) / 0.3) ** 2) - 0.026 * np.clip(1.25 - q, 0, 1)
        n, m = X.shape
        i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
        me = bpy.data.meshes.new("ground%d" % k)
        me.from_pydata(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + m + 1, i + m], 1).tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        for name in ("sand", "savanna", "mud"):
            me.materials.append(mats[name])
        s = road(X, Y)
        kind = np.where(s > 0, 0, 1)
        kind[pond(X, Y) < 1.16] = 2
        me.polygons.foreach_set("material_index", kind[:-1, :-1].ravel().astype(np.int32))
        me.update()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("ground%d" % k, me))


# ---------------------------------------------------------------------------
# trees
# ---------------------------------------------------------------------------
def baobab(name, mats, height, radius, seed, notches=False):
    """Mighty smooth column, on top of it a small flat crown. Returns its meshes."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.3) for _ in range(9)]
    lean = (r.uniform(-0.5, 0.5), r.uniform(-0.3, 0.3))
    stem = height * r.uniform(0.76, 0.82)
    n, rows = 48, 46
    b = Builder()

    def spot(t, a, grow_=1.0):
        z = t * stem
        q = radius * (1 + 0.30 * math.exp(-z / 0.8)) * (1 - 0.34 * t ** 1.7) * (1 + 0.045 * math.sin(5.2 * t + ph[0]) + 0.02 * math.sin(13 * t + ph[1]))
        foot = math.exp(-z / 1.6)
        q *= 1 + 0.040 * math.sin(2 * a + ph[2] + 1.3 * t) + (0.026 + 0.05 * foot) * math.sin(3 * a + ph[3] - 0.8 * t) + (0.012 + 0.045 * foot) * math.sin(7 * a + ph[4])
        q *= 1 + 0.008 * math.sin(z * 5.1 + 2 * math.sin(a + ph[5])) + 0.008 * math.sin(13 * a + 1.5 * t + ph[6])
        bend = math.sin(t * math.pi * 0.5)
        return (lean[0] * bend + 0.22 * math.sin(3 * t + ph[7]) + q * grow_ * math.cos(a), lean[1] * bend + q * grow_ * math.sin(a), z)

    P, F = [], []
    for i in range(rows + 1):
        t = (i / rows) ** 1.25
        P += [spot(t, 2 * math.pi * k / n) for k in range(n)]
    for i, (w, up) in enumerate(((0.86, 0.35), (0.55, 0.62), (0.05, 0.74))):                   # shoulders
        for k in range(n):
            x, y, z = spot(1.0, 2 * math.pi * k / n, w)
            P.append((x, y, z + up))
    total = rows + 3
    for i in range(total):
        F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    b._add("bark", [(x, -y, z) for x, y, z in P], F, True)
    if notches:                                                                                 # worn footholds up to the fruit
        z = 0.8
        while z < stem * 0.92:
            a = -1.62 + 0.16 * math.sin(z * 0.5) + r.uniform(-0.07, 0.07)
            x, y, _ = spot(z / stem, a)
            b.ball("notch", x, -y + 0.01, z, r.uniform(0.035, 0.06), 0.8, 8)
            z += r.uniform(0.55, 1.0)

    tips = []
    k = r.randint(8, 10)
    cx, cy, cz = spot(1.0, 0.0, 0.0)
    for i in range(k):
        a = 2 * math.pi * i / k + r.uniform(-0.25, 0.25)
        rise = r.uniform(0.18, 0.75)
        w = radius * r.uniform(0.17, 0.26)
        grow(b, r, (cx + radius * 0.34 * math.cos(a), cy + radius * 0.34 * math.sin(a), cz + r.uniform(-0.15, 0.45)), (math.cos(a), math.sin(a), rise), height * r.uniform(0.085, 0.125), w, 2, tips, 0.45)
    for i in range(3):                                                                          # some straight up
        a = r.uniform(0, 6.3)
        grow(b, r, (cx, cy, cz + 0.3), (0.35 * math.cos(a), 0.35 * math.sin(a), 1), height * 0.07, radius * 0.18, 2, tips, 0.6)
    made = []
    for mat, (v, f, s) in b.parts.items():
        me = bpy.data.meshes.new("%s_%s" % (name, mat))
        me.from_pydata([tuple(p) for p in v], [], f)
        me.polygons.foreach_set("use_smooth", s)
        me.materials.append(mats[mat])
        me.update()
        made.append(me)
    top = max(t.z for t in tips)
    ends = [t for t in tips if t.z > top - height * 0.17]
    for i, mat in enumerate(("leaf", "leaf2", "leaf3")):
        def shape(q):
            t = q.choice(ends)
            p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 0.42)))
            return tuple(t + p * 0.36 + Vector((0, 0, 0.18))), tuple(p.normalized() + Vector((0, 0, 0.7)))
        made.append(leaves("%s_leaf%d" % (name, i), mats[mat], (2300, 1700, 900)[i], 0.17, shape, seed * 9 + i))
    return made


def avenue(mats):
    r = random.Random(3)
    shapes = [baobab("baobab%d" % i, mats, 24.0, 1.55, 50 + i) for i in range(6)]
    for i, (x, y, h, w, k) in enumerate(TREES):
        x += float(middle(np.array(y)))
        if i in (0, 1):                                                                         # the two in front are close enough to look at
            for me in baobab("front%d" % i, mats, h, w, 90 + i, i == 1):
                put(me, x, y, g(x, y) - 0.12)
            continue
        s = w / 1.55
        turn = r.uniform(0, 6.3)
        for me in shapes[k]:
            put(me, x, y, g(x, y) - 0.12, s, turn, h / 24.0 / s)


def fan_palm(b, x, y, h, seed):
    """Low palm of the savanna: fans of stiff blades."""
    r = random.Random(seed)
    z = g(x, y)
    limb(b, "bark2", (x, y, z - 0.1), (x + r.uniform(-0.3, 0.3), y, z + h), 0.17, 0.12, 9)
    for i in range(17):
        a, up = r.uniform(0, 6.3), r.uniform(-0.45, 1.1)
        d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
        p = Vector((x, y, z + h))
        q = p + d * r.uniform(0.7, 1.0)
        limb(b, "palm", p, q, 0.03, 0.02, 5)
        side = d.cross(Vector((0, 0, 1))).normalized()
        face = side.cross(d)
        V, F = [], []
        for k in range(15):
            t = math.radians(-105 + 15 * k)
            w = (d * math.cos(t) + side * math.sin(t)).normalized()
            e = w.cross(face) * 0.055
            o = len(V)
            m = q + w * 0.55 + face * 0.05
            V += [q, m - e, q + w * r.uniform(0.95, 1.15) - face * 0.12, m + e]
            F.append((o, o + 1, o + 2, o + 3))
        b._add("palm" if i % 4 else "straw", [(v.x, -v.y, v.z) for v in V], F)


def blades(name, mat, count, height, spread, seed):
    """Tuft of dry grass."""
    r = random.Random(seed)
    V, F = [], []
    for _ in range(count):
        a, q = r.uniform(0, 6.3), spread * r.random() ** 0.7
        p = Vector((q * math.cos(a), q * math.sin(a), 0))
        h = height * r.uniform(0.5, 1.1)
        out = Vector((math.cos(a), math.sin(a), 0)) * h * r.uniform(0.05, 0.55)
        c = r.uniform(0, 3.2)
        w = Vector((math.cos(c), math.sin(c), 0)) * r.uniform(0.007, 0.013)
        o = len(V)
        V += [p - w, p + w, p + out * 0.4 + w * 0.8 + Vector((0, 0, h * 0.62)), p + out + Vector((0, 0, h)), p + out * 0.4 - w * 0.8 + Vector((0, 0, h * 0.62))]
        F.append((o, o + 1, o + 2, o + 3, o + 4))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in V], [], F)
    me.materials.append(mats_[mat])
    return me


mats_ = {}


def plants(mats):
    r = random.Random(7)
    tufts = [blades("tuft%d" % i, m, 60, h, 0.20, 40 + i) for i, (m, h) in enumerate((("straw", 0.55), ("straw", 0.75), ("blade", 0.45), ("straw2", 0.65), ("blade", 0.32)))]
    reeds = [blades("reed%d" % i, m, 42, h, 0.26, 70 + i) for i, (m, h) in enumerate((("blade", 1.15), ("blade", 0.85)))]

    def bush(q):
        p = [q.gauss(0, 1) for _ in range(3)]
        d = math.sqrt(sum(c * c for c in p))
        k = q.uniform(0.65, 1.0) / d
        return (p[0] * k, p[1] * k, abs(p[2]) * k * 0.85), p

    kinds = [leaves("bush%d" % i, mats[m], 900, 0.11, bush, 20 + i) for i, m in enumerate(("leaf", "leaf3", "leaf2"))]
    for _ in range(15000):                                                                      # grass, thinning out with the distance
        y = 12.0 + 75.0 * r.random() ** 1.9
        x = r.uniform(-1.5, 1.5) * y
        s, w = float(road(np.array([x]), np.array([y]))[0]), float(pond(np.array([x]), np.array([y]))[0])
        if s > -0.15 or w < 1.05:
            continue
        if any(y < cy and abs(x * cy / y - cx) < a * 0.92 for cx, cy, a, _ in PONDS):     # keep the view on the water free
            continue
        low = 0.4 if 370 < 960 + x * 1100 / y < 660 and y < 24 else 1.0                          # trodden down in front of the stall
        put(r.choice(tufts), x, y, g(x, y) - 0.02, r.uniform(0.6, 1.25) * (1 + y / 90) * low, r.uniform(0, 6))
    for cx, cy, a, c in PONDS:                                                                  # reeds and lilies
        for _ in range(230):
            t, q = r.uniform(0, 6.3), r.uniform(0.86, 1.02)
            x, y = cx + a * q * math.cos(t), cy + c * q * math.sin(t)
            if r.random() < (0.10 if math.sin(t) < 0 else 0.9):
                put(r.choice(reeds), x, y, max(g(x, y), WATER) - 0.05, r.uniform(0.6, 1.1), r.uniform(0, 6))
    b = Builder()
    for cx, cy, a, c in PONDS:
        for _ in range(26):                                                                    # in groups
            t, q = r.uniform(0, 6.3), r.uniform(0.1, 0.78)
            for _ in range(r.randint(3, 9)):
                x, y = cx + a * q * math.cos(t) + r.gauss(0, 0.8), cy + c * q * math.sin(t) + r.gauss(0, 0.5)
                if float(pond(np.array([x]), np.array([y]))[0]) < 0.84:
                    b.cyl("lily", x, -y, WATER + 0.004, WATER + 0.018, 0.22, 0.21, 12, 20, 340)
                    if r.random() < 0.22:
                        b.cyl("bloom", x, -y, WATER + 0.02, WATER + 0.17, 0.03, 0.10, 7)
    for px, y, h in ((-210, 31, 2.3), (120, 47, 2.6), (560, 66, 2.8), (1480, 58, 2.6), (1840, 41, 2.2), (2120, 52, 3.0), (2420, 33, 2.4), (380, 92, 3.0), (1700, 95, 3.2)):
        fan_palm(b, at(px, y), y, h, int(px * 3 + y))
    for _ in range(26):
        y = r.uniform(13, 40)
        x = float(middle(np.array(y))) + r.choice([-1, 1]) * r.uniform(5.2, 9.5)
        stone(b, x, y, g(x, y), r.uniform(0.08, 0.24), 0.6, r.randint(0, 99))
    for _ in range(170):                                                                        # pebbles, twigs and fallen fruit on the sand
        y = r.uniform(1.7, 13)
        x = r.uniform(-1.45, 1.45) * y
        q = r.random()
        if q < 0.80:
            stone(b, x, y, g(x, y), r.uniform(0.012, 0.038), 0.6, r.randint(0, 99))
        elif q < 0.95:
            a, k = r.uniform(0, 6.3), r.uniform(0.07, 0.20)
            limb(b, "bark2", (x, y, g(x, y) + 0.012), (x + k * math.cos(a), y + k * math.sin(a), g(x, y) + 0.018), 0.007, 0.004, 5)
        elif y > 8:
            b.ball("fruit", x, -y, g(x, y) + 0.05, 0.065, 1.0, 10)
    b.finish(mats, "wild_")
    for _ in range(150):
        y = r.uniform(26, 130)
        x = r.uniform(-1.6, 1.6) * y
        if float(road(np.array([x]), np.array([y]))[0]) < -4 and float(pond(np.array([x]), np.array([y]))[0]) > 1.25:
            put(r.choice(kinds), x, y, g(x, y) - 0.1, r.uniform(0.5, 1.7), r.uniform(0, 6))
    for _ in range(900):                                                                        # the edge of the forest at the horizon
        y = r.uniform(290, 640)
        x = r.uniform(-1.6, 1.6) * y
        if abs(x - float(middle(np.array(min(y, 300.0))))) > 14:
            put(r.choice(kinds), x, y, -0.8, r.uniform(3.0, 6.5), r.uniform(0, 6), r.uniform(0.7, 1.2))


# ---------------------------------------------------------------------------
# people and animals; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
def tube(b, mat, p, q, r0, r1=None, n=8):
    limb_p, limb_q = Vector((p[0], -p[1], p[2])), Vector((q[0], -q[1], q[2]))
    limb(b, mat, limb_p, limb_q, r0, r0 if r1 is None else r1, n)


def person(b, x, y, turn, r, plays=None, child=False, sits=False):
    """People of the west coast: wrapped printed cloths, light shirts, straw hats."""
    tone = r.choice(["skin1", "skin2", "skin3"])
    h = r.uniform(0.92, 1.03) * (0.66 if child else 1.0)
    woman = plays is None and r.random() < 0.55
    cloth = r.choice(["cloth1", "cloth2", "cloth3", "cloth4", "cloth5"])
    shirt = r.choice([c for c in ("shirt1", "shirt2", "shirt3", "cloth4", "cloth2") if c != cloth])
    drop = 0.46 * h if sits else 0.0                                                            # seated on something
    with b.push(x, -y, g(x, y) - drop, turn):
        if sits:
            for s in (-0.11, 0.11):
                tube(b, cloth, (s, 0.0, 0.90 * h), (s * 1.5, 0.46 * h, 0.94 * h), 0.095 * h, 0.075 * h)
                tube(b, tone, (s * 1.5, 0.46 * h, 0.94 * h), (s * 1.4, 0.42 * h, 0.52 * h), 0.058 * h, 0.042 * h)
                b.box(tone, s * 1.4 - 0.045, s * 1.4 + 0.045, 0.38 * h, 0.62 * h, 0.46 * h, 0.52 * h)
            b.ball(cloth, 0, 0.02, 0.90 * h, 0.19 * h, 0.75, 12)
        elif woman:                                                                             # long wrapped cloth with a border
            b.cyl(cloth, 0, 0, 0.13 * h, 0.98 * h, 0.20 * h, 0.165 * h, 14)
            b.cyl(r.choice(["border1", "border2"]), 0, 0, 0.15 * h, 0.25 * h, 0.203 * h, 0.200 * h, 14)
            for s in (-0.08, 0.08):
                b.box(tone, s - 0.04, s + 0.04, -0.06, 0.17 * h, 0, 0.05)
                tube(b, tone, (s, 0, 0.03), (s, 0, 0.2 * h), 0.042)
        else:
            short = r.random() < 0.6
            for s in (-0.095, 0.095):
                tube(b, tone, (s * 1.1, 0, 0.03), (s * 1.05, 0, 0.5 * h), 0.045 * h, 0.058 * h)
                tube(b, cloth if short else "trousers", (s * 1.05, 0, (0.45 if short else 0.08) * h), (s * 0.9, 0, 0.90 * h), 0.085 * h, 0.10 * h)
                b.box(tone, s * 1.1 - 0.045, s * 1.1 + 0.045, -0.07, 0.17 * h, 0, 0.05)
        b.cyl(shirt, 0, 0, 0.86 * h, 1.18 * h, 0.155 * h, 0.175 * h, 12)
        b.cyl(shirt, 0, 0, 1.18 * h, 1.40 * h, 0.175 * h, 0.10 * h, 12)
        if woman and r.random() < 0.7:                                                          # second cloth over one shoulder
            wrap = r.choice([c for c in ("cloth1", "cloth3", "cloth5") if c != cloth])
            b.cyl(wrap, 0, 0, 0.90 * h, 1.24 * h, 0.185 * h, 0.192 * h, 12)
            tube(b, wrap, (-0.13 * h, 0.10 * h, 1.18 * h), (0.10 * h, 0.03, 1.40 * h), 0.055 * h, 0.05 * h)
        b.cyl(tone, 0, 0, 1.36 * h, 1.50 * h, 0.055 * h, n=8)
        b.ball(tone, 0, 0.012, 1.575 * h, 0.098 * h, 1.22, 12)
        b.ball("hair", 0, -0.022, 1.605 * h, 0.105 * h, 1.05, 12)
        q = r.random()
        if plays or q < 0.45:                                                                   # hat of raffia
            b.cyl("straw", 0, 0, 1.645 * h, 1.665 * h, 0.215 * h, 0.20 * h, 16)
            b.cyl("straw", 0, 0, 1.66 * h, 1.775 * h, 0.108 * h, 0.088 * h, 14)
            b.cyl(r.choice(["border1", "cloth1", "cloth3"]), 0, 0, 1.665 * h, 1.69 * h, 0.111 * h, 0.108 * h, 14)
        elif woman and q < 0.8:                                                                 # basket or head cloth
            if q < 0.62 and not sits:
                b.cyl(cloth, 0, 0, 1.70 * h, 1.74 * h, 0.09, 0.09, 10)
                b.cyl("basket", 0, 0, 1.74 * h, 1.90 * h, 0.17, 0.25, 14)
                for k in range(9):
                    b.ball("fruit", 0.13 * math.cos(k * 0.9), 0.13 * math.sin(k * 0.9), 1.90 * h, 0.075, 1.2, 8)
            else:
                b.ball(cloth, 0, -0.03, 1.64 * h, 0.12 * h, 0.95, 12)
        else:
            b.ball("hair", 0, -0.075, 1.67 * h, 0.075 * h, 1.0, 10)
        hands = {"accordion": ((0.27, 0.27, 1.08), (-0.27, 0.27, 1.08)), "kabosy": ((0.42, 0.24, 1.20), (-0.06, 0.25, 1.04)), "drum": ((0.12, 0.34, 0.99), (-0.12, 0.32, 1.10)),
                 "shaker": ((0.16, 0.36, 1.18), (-0.16, 0.36, 1.18))}.get(plays)
        for i, s in enumerate((1, -1)):
            if hands:
                hand = hands[i]
            elif sits:
                hand = (s * 0.17, 0.36, 1.02)
            else:                                                                               # hanging, clapping or waving
                hand = [(s * 0.25, 0.10, 0.82), (s * 0.05, 0.30, 1.16), (s * 0.25, 0.10, 0.82), (s * 0.30, 0.12, 1.75 if s > 0 and child else 0.82)][int(q * 3.99)]
            elbow = (s * (0.31 if hands else 0.27) * h, 0.05 * h, 1.10 * h)
            hand = tuple(c * h for c in hand)
            tube(b, shirt, (s * 0.15 * h, 0, 1.335 * h), tuple((a * 0.45 + c * 0.55) for a, c in zip((s * 0.15 * h, 0, 1.335 * h), elbow)), 0.062 * h, 0.06 * h)
            tube(b, tone, (s * 0.15 * h, 0, 1.335 * h), elbow, 0.045 * h, 0.040 * h)
            tube(b, tone, elbow, hand, 0.040 * h, 0.030 * h)
            b.ball(tone, *hand, 0.045 * h, 1.0, 8)
        if plays == "accordion":
            for k in range(9):
                b.box("cloth1" if k % 2 else "border2", -0.18 + k * 0.040, -0.14 + k * 0.040, 0.16 + 0.012 * (k % 2), 0.36 - 0.012 * (k % 2), 0.95 * h, 1.24 * h)
            for u in (-0.26, 0.18):
                b.box("wood2", u, u + 0.08, 0.15, 0.37, 0.93 * h, 1.26 * h)
        elif plays == "kabosy":                                                                 # little box guitar
            b.box("wood2", -0.24, 0.10, 0.17, 0.25, 0.93 * h, 1.12 * h)
            b.bar("wood", (0.08, 0.21, 1.05 * h), (0.52, 0.21, 1.24 * h), 0.05)
            b.cyl("notch", -0.07, 0.253, 1.0 * h, 1.05 * h, 0.03, n=8)
        elif plays == "drum":                                                                   # goblet drum on a strap
            b.cyl("wood", 0, 0.34, 0.92 * h - 0.30, 0.92 * h, 0.095, 0.185, 16)
            b.cyl("wood", 0, 0.34, 0.92 * h - 0.62, 0.92 * h - 0.30, 0.13, 0.095, 16)
            b.cyl("hide", 0, 0.34, 0.92 * h, 0.92 * h + 0.025, 0.19, 0.185, 16)
            b.cyl("cloth1", 0, 0.34, 0.92 * h - 0.055, 0.92 * h - 0.03, 0.188, 0.192, 16)
            for k in range(12):
                a = 2 * math.pi * k / 12
                b.bar("hide", (0.187 * math.cos(a), 0.34 + 0.187 * math.sin(a), 0.92 * h - 0.02), (0.105 * math.cos(a + 0.25), 0.34 + 0.105 * math.sin(a + 0.25), 0.92 * h - 0.28), 0.012)
        elif plays == "shaker":
            b.box("straw", -0.24, 0.24, 0.33, 0.41, 1.11 * h, 1.25 * h)
            for k in range(11):
                b.cyl("basket", -0.225 + 0.045 * k, 0.415, 1.11 * h, 1.25 * h, 0.018, n=6)


def zebu(b, x, y, turn, r, s=1.0, coat=None, yoke=False, graze=False, z=None):
    """Cattle of the island: hump, dewlap, long upturned horns. Looks along -u... turned by the frame."""
    c = coat or r.choice(["coat1", "coat2", "coat3"])
    with b.push(x, -y, g(x, y) if z is None else z, turn):
        def q(u, v, w):
            return (u * s, v * s, w * s)
        for u, dv in ((-0.55, 0.17), (0.52, 0.15)):
            for side in (-1, 1):
                k = 0.07 * side * (1 if u > 0 else -1)
                tube(b, c, q(u, side * dv, 0.78), q(u + k, side * dv, 0.40), 0.115 * s, 0.062 * s)
                tube(b, c, q(u + k, side * dv, 0.42), q(u + k * 0.6, side * dv, 0.06), 0.058 * s, 0.045 * s)
                b.cyl("notch", (u + k * 0.6) * s, side * dv * s, 0, 0.08 * s, 0.06 * s, 0.05 * s, 8)
        for k in range(8):                                                                      # belly and back
            u = -0.66 + 0.19 * k
            b.ball(c, *q(u, 0, 0.98 + 0.03 * math.cos(k * 0.9)), (0.245 + 0.055 * math.sin(math.pi * (k + 0.6) / 8.2)) * s, 1.18, 14)
        b.ball(c, *q(0.42, 0, 1.36), 0.20 * s, 1.05, 12)                                        # hump
        b.ball(c, *q(0.34, 0, 1.30), 0.19 * s, 0.9, 12)
        nose = (1.12, 0.35) if graze else (1.28, 1.05)
        poll = (0.98, 0.66) if graze else (0.98, 1.34)
        tube(b, c, q(0.55, 0, 1.10), q(poll[0], 0, poll[1] - 0.05), 0.235 * s, 0.135 * s, 12)
        for k in range(4):                                                                      # loose skin at the throat
            b.ball(c, *q(0.60 + 0.09 * k, 0, 0.84 + 0.055 * k), 0.12 * s, 1.35, 8)
        b.ball(c, *q(*((poll[0], 0, poll[1]))), 0.14 * s, 1.0, 12)
        tube(b, c, q(poll[0], 0, poll[1]), q(nose[0], 0, nose[1]), 0.125 * s, 0.078 * s, 10)
        b.ball("notch", *q(nose[0], 0, nose[1]), 0.078 * s, 0.9, 10)
        for side in (-1, 1):
            p = [q(poll[0] - 0.02, side * 0.08, poll[1] + 0.10), q(poll[0], side * 0.27, poll[1] + 0.22), q(poll[0] + 0.02, side * 0.38, poll[1] + 0.46), q(poll[0], side * 0.34, poll[1] + 0.74)]
            for m, (i, j) in enumerate(zip(p, p[1:])):
                tube(b, "horn", i, j, (0.045 - 0.013 * m) * s, (0.032 - 0.013 * m) * s + 0.004)
            tube(b, c, q(poll[0] - 0.03, side * 0.11, poll[1] + 0.02), q(poll[0] - 0.05, side * 0.30, poll[1] - 0.06), 0.05 * s, 0.025 * s)
            b.ball("notch", *q(poll[0] + 0.10, side * 0.105, poll[1] - 0.03), 0.02 * s, 1, 6)
        tube(b, c, q(-0.80, 0, 1.10), q(-0.90, 0.03, 0.55), 0.03 * s, 0.018 * s)
        b.ball("notch", *q(-0.90, 0.03, 0.48), 0.05 * s, 1.8, 8)


def egret(b, x, y, turn, s=1.0, down=False):
    """White heron wading in the shallow water."""
    with b.push(x, -y, WATER, turn):
        for v in (-0.05, 0.06):
            tube(b, "notch", (0.02, v, -0.05), (0.0, v, 0.42 * s), 0.011, 0.013, 5)
        tube(b, "egret", (-0.34 * s, 0, 0.42 * s), (-0.05 * s, 0, 0.52 * s), 0.02 * s, 0.10 * s, 9)
        tube(b, "egret", (-0.05 * s, 0, 0.52 * s), (0.17 * s, 0, 0.60 * s), 0.10 * s, 0.05 * s, 9)
        neck = [(0.15, 0.59), (0.27, 0.70), (0.20, 0.84), (0.28, 0.97)] if not down else [(0.15, 0.59), (0.32, 0.62), (0.42, 0.48), (0.50, 0.30)]
        for (u0, z0), (u1, z1) in zip(neck, neck[1:]):
            tube(b, "egret", (u0 * s, 0, z0 * s), (u1 * s, 0, z1 * s), 0.036 * s, 0.028 * s, 7)
        u, z = neck[-1]
        b.ball("egret", u * s, 0, z * s, 0.042 * s, 0.9, 8)
        tube(b, "mango", (u * s, 0, z * s), ((u + 0.17) * s, 0, (z - (0.13 if down else 0.03)) * s), 0.016 * s, 0.004, 5)


def cart(b, x, y, turn, r):
    """Zebu cart with high wheels, loaded with hay."""
    with b.push(x, -y, g(x, y), turn):
        for v in (-0.78, 0.78):
            with b.push(0, 0):
                rim = [(0.72 * math.cos(2 * math.pi * k / 28), 0.72 + 0.72 * math.sin(2 * math.pi * k / 28)) for k in range(28)]
                inner = [(0.62 * math.cos(2 * math.pi * k / 28), 0.72 + 0.62 * math.sin(2 * math.pi * k / 28)) for k in range(28)]
                b.frame("wood", rim, inner, v - 0.045, v + 0.045)
                for k in range(10):
                    a = 2 * math.pi * k / 10
                    b.bar("wood", (0.08 * math.cos(a), v, 0.72 + 0.08 * math.sin(a)), (0.64 * math.cos(a), v, 0.72 + 0.64 * math.sin(a)), 0.05)
                b.ball("wood2", 0, v, 0.72, 0.13, 1, 10)
        b.bar("wood2", (0, -0.85, 0.72), (0, 0.85, 0.72), 0.09)
        b.box("wood", -1.25, 1.05, -0.62, 0.62, 0.84, 0.93)
        for v in (-0.62, 0.56):
            b.box("wood2", -1.25, 1.05, v, v + 0.06, 1.18, 1.26)
            for k in range(6):
                b.box("wood2", -1.22 + 0.44 * k, -1.17 + 0.44 * k, v, v + 0.06, 0.93, 1.55)
        for v in (-0.30, 0.30):
            b.bar("wood", (1.0, v, 0.88), (2.55, v * 0.2, 1.10), 0.08)
        b.bar("wood", (2.45, 0, 1.12), (3.75, 0, 1.22), 0.08)
        b.bar("wood2", (3.60, -0.95, 1.40), (3.60, 0.95, 1.40), 0.09)                            # yoke
        for _ in range(26):
            b.ball("hay", r.uniform(-1.0, 0.4), r.uniform(-0.42, 0.42), 1.02 + 0.55 * r.random() ** 1.5, r.uniform(0.20, 0.32), 0.75, 8)
    a = math.radians(turn)
    for v in (-0.52, 0.52):
        # local (u, v) of the frame -> world
        u = 2.95
        wx = x + u * math.cos(a) + v * math.sin(a)
        wy = y + u * math.sin(a) - v * math.cos(a)
        zebu(b, wx, wy, turn, r, 0.98, "coat2" if v < 0 else "coat1", z=g(x, y))
    dx, dy = x + 0.75 * math.cos(a), y + 0.75 * math.sin(a)
    with b.push(0, 0, 0.98 - g(dx, dy) * 0):
        person(b, dx, dy, turn + 90, random.Random(5), sits=True)


def hut(b, x, y, turn, w, d, h, stall=False):
    """House of poles and matting under a steep roof of grass; as a stall open in front."""
    with b.push(x, -y, g(x, y) - 0.05, turn):
        for u in (-w / 2, 0 if not stall else w / 2, w / 2):
            for v in (-d / 2, d / 2):
                b.bar("wood", (u, v, 0), (u, v, h), 0.10)
        b.box("matting", -w / 2, w / 2, -d / 2 - 0.02, -d / 2 + 0.03, 0.05, h)
        for s in (-1, 1):
            b.box("matting", s * w / 2 - 0.025, s * w / 2 + 0.025, -d / 2 + 0.04, d / 2 - (d * 0.45 if stall else 0.04), 0.05, h if not stall else h * 0.6)
        if not stall:
            b.box("matting", -w / 2, -0.45, d / 2 - 0.03, d / 2 + 0.02, 0.05, h)
            b.box("matting", 0.45, w / 2, d / 2 - 0.03, d / 2 + 0.02, 0.05, h)
            b.box("dark", -0.45, 0.45, d / 2 - 0.30, d / 2 - 0.25, 0.05, h)
        e = 0.55
        top = h + d * 0.62
        b.roof("thatch", -w / 2 - e, w / 2 + e, [(-d / 2 - e, h - 0.28), (0, top), (d / 2 + e, h - 0.28), (d / 2 + e, h - 0.06), (0, top + 0.26), (-d / 2 - e, h - 0.06)])
        for s in (-1, 1):
            b.bar("wood", (s * (w / 2 + e * 0.8), 0, top + 0.22), (s * (w / 2 + e * 0.8) + 0.12, 0, top + 0.55), 0.06)
        if stall:
            r = random.Random(8)
            b.box("wood2", -w / 2 + 0.15, w / 2 - 0.15, d / 2 - 0.2, d / 2 + 0.55, 0.74, 0.80)
            for u in (-w / 2 + 0.25, w / 2 - 0.25):
                b.box("wood", u - 0.04, u + 0.04, d / 2 + 0.40, d / 2 + 0.48, 0, 0.74)
            for k in range(5):
                u = -w / 2 + 0.45 + k * (w - 0.9) / 4
                b.cyl("basket", u, d / 2 + 0.18, 0.80, 0.92, 0.17, 0.23, 14)
                for _ in range(8):
                    b.ball(("fruit", "mango", "fruit", "cloth1", "mango")[k], u + r.uniform(-0.13, 0.13), d / 2 + 0.18 + r.uniform(-0.13, 0.13), 0.94 + r.uniform(0, 0.06), 0.068, 1.15, 8)
            for k in range(6):                                                                  # printed cloths on a line
                u = -w / 2 + 0.2 + k * (w - 0.4) / 5.5
                b.box("cloth%d" % (k % 5 + 1), u, u + 0.42, d / 2 - 0.02, d / 2 + 0.01, h - 0.82 + 0.05 * (k % 3), h - 0.12)


def torch(b, x, y, night):
    with b.push(x, -y, g(x, y)):
        for a in (0.4, 2.5, 4.6):
            b.bar("cane", (0.24 * math.cos(a), 0.24 * math.sin(a), 0), (0.02 * math.cos(a), 0.02 * math.sin(a), 0.95), 0.035)
        b.cyl("cane", 0, 0, 0.1, 1.62, 0.036, 0.034, 8)
        b.cyl("clay", 0, 0, 1.60, 1.80, 0.06, 0.15, 12)
        if night:
            r = random.Random(int(x * 10 + y))
            for _ in range(5):
                a, q = r.uniform(0, 6.28), r.uniform(0.01, 0.07)
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 1.78, 1.78 + r.uniform(0.22, 0.46), 0.065, 0.0, 7)
        else:
            b.cyl("dark", 0, 0, 1.795, 1.81, 0.13, 0.11, 10)


def camp_fire(b, x, y, night):
    r = random.Random(1)
    with b.push(x, -y, g(x, y)):
        for k in range(9):
            a = 2 * math.pi * k / 9
            stone(b, 0.46 * math.cos(a), 0.46 * math.sin(a), 0.06, 0.13, 0.7, k)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            b.bar("wood" if not night else "dark", (0.36 * math.cos(a), 0.36 * math.sin(a), 0.05), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.42), 0.075)
        b.cyl("dark", 0, 0, 0.0, 0.03, 0.40, 0.36, 14)
        if night:
            for _ in range(13):
                a, q = r.uniform(0, 6.28), r.uniform(0.02, 0.21)
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 0.10, 0.10 + r.uniform(0.45, 1.05) * (1.2 - 2.4 * q), 0.11, 0.0, 7)


def look_at_viewer(x, y):
    return -math.degrees(math.atan2(x, y))


def life(b, night):
    r = random.Random(17)
    hut(b, at(470, 23.5), 23.5, 24, 3.4, 2.0, 2.05, True)                                       # stall with fruit and cloths
    person(b, at(462, 24.0), 24.0, 14, r)
    for px, y, turn, w in ((1995, 47, -24, 4.6), (2110, 54, 12, 5.0), (-90, 58, 25, 4.8), (60, 66, -8, 4.4)):
        hut(b, at(px, y), y, turn, w, 3.0, 2.0)
    # the band in front of the tree on the right
    b.box("matting", 6.6, 12.0, -17.4, -14.6, -0.02, 0.085)
    for k, (what, px, y) in enumerate((("shaker", 1452, 16.2), ("drum", 1520, 15.6), ("accordion", 1592, 15.9), ("drum", 1664, 15.5), ("kabosy", 1738, 16.0))):
        person(b, at(px, y), y, look_at_viewer(at(px, y), y) + (8, 4, 0, -5, -10)[k], r, what)
    # audience along the road
    for px, y, n in ((-235, 14.0, 3), (75, 13.8, 2), (640, 24.0, 2), (1330, 25.0, 3), (1905, 15.8, 3), (2440, 12.6, 3), (700, 40.0, 3), (1240, 47.0, 3)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.62, 0.85)
            d = y + r.uniform(-0.45, 0.45)
            person(b, x, d, look_at_viewer(x, d) + r.uniform(-24, 24), r, child=r.random() < 0.28)
    for k, (dx, dy, turn) in enumerate(((-1.45, 0.55, 62), (-0.75, 1.25, 20), (0.85, 1.25, -18), (1.5, 0.45, -66))):      # around the fire
        x, y = FIRE[0] + dx, FIRE[1] + dy
        with b.push(x, -y, g(x, y), turn):
            b.cyl("wood", 0, -0.02, 0, 0.42, 0.20, 0.19, 12)
        person(b, x, y, turn, r, sits=True, child=k == 1)
    camp_fire(b, *FIRE, night)
    for px, y, turn, down in ((1812, 18.5, 165, False), (1868, 21.0, 20, True), (2060, 17.2, 190, True), (2290, 19.0, 10, False), (18, 23.0, 5, False), (-110, 20.5, 170, True)):
        egret(b, at(px, y), y, turn, 1.0, down)
    x, y = at(930, 31.0), 31.0
    cart(b, x, y, -118, r)
    for px, y, turn, s, eats in ((1395, 41, 195, 1.0, True), (1445, 46, 160, 1.0, False), (1190, 62, 20, 1.0, True), (2290, 40, 175, 1.0, True), (2360, 44, 30, 0.95, False), (300, 52, 10, 1.0, True),
                                 (215, 57, 190, 0.7, False)):
        zebu(b, at(px, y), y, turn, r, s, graze=eats)


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def patches(size, low, high, detail=5.0, stretch=(1, 1, 1), lo=0.36, hi=0.66):
    """Multiplies the colour with a second, larger pattern."""
    def extra(N, L, geo, col):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = tuple(c / size for c in stretch)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, detail
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        c = N.new("ShaderNodeValToRGB")
        c.color_ramp.elements[0].position, c.color_ramp.elements[1].position = lo, hi
        c.color_ramp.elements[0].color, c.color_ramp.elements[1].color = (*low, 1), (*high, 1)
        L.new(n.outputs["Fac"], c.inputs["Fac"])
        m = N.new("ShaderNodeMixRGB")
        m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, m.inputs[1])
        L.new(c.outputs["Color"], m.inputs[2])
        return m.outputs[0]
    return extra


def both(*steps):
    def extra(N, L, geo, col):
        for s in steps:
            col = s(N, L, geo, col)
        return col
    return extra


def materials(night):
    M = Materials((0.040, 0.050, 0.135) if night else (0.88, 0.72, 0.52), 420 if night else 520)
    M.make("sand", (0.50, 0.265, 0.135) if not night else (0.44, 0.27, 0.17), vary=0.16, scale=7.0, bump=0.10,
           extra=both(patches(2.6, (0.80, 0.76, 0.72), (1.18, 1.16, 1.12)), patches(0.05, (0.86, 0.84, 0.82), (1.12, 1.12, 1.12), 2.0)))
    M.make("savanna", (0.36, 0.25, 0.085), vary=0.30, scale=1.3, bump=0.3, extra=patches(14.0, (0.62, 0.86, 0.62), (1.30, 1.08, 0.86)))
    M.make("mud", (0.20, 0.125, 0.07), rough=0.55, vary=0.25, scale=1.5, bump=0.2)
    M.make("water", (0.045, 0.060, 0.050), rough=0.05, vary=0.1)
    ripples(M["water"])
    # smooth grey-red bark with fine creases across and long marks of the rain
    M.make("bark", (0.42, 0.285, 0.215), rough=0.8, vary=0.20, scale=0.55, streaks=0.30, bump=0.10,
           extra=both(patches(0.30, (0.87, 0.85, 0.84), (1.06, 1.05, 1.04), 5.0, (0.45, 0.45, 2.6)), patches(1.5, (0.72, 0.76, 0.82), (1.18, 1.10, 1.02), 7.0, (1, 1, 0.40))))
    M.make("bark2", (0.20, 0.155, 0.115), vary=0.35, scale=4.0)
    M.make("notch", (0.045, 0.035, 0.030), rough=0.7)
    M.make("leaf", (0.110, 0.185, 0.040), rough=0.6, vary=0.5, scale=0.9)
    M.make("leaf2", (0.185, 0.255, 0.055), rough=0.6, vary=0.5, scale=0.9)
    M.make("leaf3", (0.070, 0.120, 0.030), rough=0.6, vary=0.4, scale=0.9)
    M.make("palm", (0.23, 0.31, 0.15), rough=0.5, vary=0.35, scale=1.6)
    M.make("straw", (0.62, 0.45, 0.17), vary=0.30, scale=1.4)
    M.make("straw2", (0.50, 0.30, 0.12), vary=0.30, scale=1.4)
    M.make("blade", (0.30, 0.36, 0.10), vary=0.35, scale=1.2)
    M.make("hay", (0.66, 0.49, 0.20), vary=0.35, scale=9.0, bump=0.8)
    M.make("lily", (0.12, 0.26, 0.07), rough=0.4, vary=0.3, scale=2.0)
    M.make("bloom", (0.86, 0.62, 0.78), vary=0.1)
    M.make("rock", (0.36, 0.25, 0.18), vary=0.3, scale=5.0, bump=0.4)
    M.make("dark", (0.030, 0.026, 0.026))
    M.make("wood", (0.27, 0.165, 0.095), vary=0.3, scale=5.0, streaks=0.2)
    M.make("wood2", (0.36, 0.205, 0.105), vary=0.25, scale=5.0)
    M.make("cane", (0.58, 0.44, 0.20), vary=0.25, scale=6.0)
    M.make("clay", (0.44, 0.19, 0.09), vary=0.2, scale=4.0)
    M.make("matting", (0.53, 0.39, 0.20), vary=0.22, scale=6.0, extra=patches(0.16, (0.72, 0.70, 0.66), (1.14, 1.12, 1.10), 1.0, (1, 1, 3)))
    M.make("thatch", (0.46, 0.33, 0.165), vary=0.30, scale=4.0, streaks=0.35, bump=0.6)
    M.make("basket", (0.52, 0.35, 0.16), vary=0.35, scale=16.0)
    M.make("flame", (1.0, 0.5, 0.1), emit=(1.0, 0.40, 0.09), power=6.5)
    for n, c in (("skin1", (0.235, 0.120, 0.070)), ("skin2", (0.165, 0.082, 0.048)), ("skin3", (0.320, 0.175, 0.105)), ("hair", (0.016, 0.013, 0.013)), ("trousers", (0.075, 0.080, 0.110)),
                 ("shirt1", (0.76, 0.73, 0.66)), ("shirt2", (0.66, 0.60, 0.47)), ("shirt3", (0.24, 0.40, 0.52)), ("cloth1", (0.70, 0.085, 0.050)), ("cloth2", (0.84, 0.46, 0.040)),
                 ("cloth3", (0.035, 0.33, 0.34)), ("cloth4", (0.86, 0.74, 0.40)), ("cloth5", (0.40, 0.065, 0.26)), ("border1", (0.92, 0.80, 0.26)), ("border2", (0.10, 0.075, 0.07)),
                 ("fruit", (0.50, 0.45, 0.26)), ("mango", (0.86, 0.38, 0.05)), ("hide", (0.80, 0.70, 0.52)), ("coat1", (0.62, 0.50, 0.38)), ("coat2", (0.24, 0.125, 0.065)),
                 ("coat3", (0.72, 0.67, 0.58)), ("horn", (0.36, 0.31, 0.25)), ("egret", (0.86, 0.85, 0.82))):
        M.make(n, c, vary=0.12, scale=3.0)
    return M


def lights(night):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    if not night:
        bg.inputs[0].default_value = (0.56, 0.68, 1.0, 1)
        bg.inputs[1].default_value = 0.50
        s = light("sun", "SUN", (0, 0, 50), 6.0, (1.0, 0.70, 0.42), aim=(0.80, 0.42, 49.56))      # low from the left, over the viewer's shoulder
        s.data.angle = math.radians(0.7)
        return
    bg.inputs[0].default_value = (0.13, 0.18, 0.46, 1)
    bg.inputs[1].default_value = 0.36
    s = light("starlight", "SUN", (0, 0, 50), 0.34, (0.52, 0.64, 1.0), aim=(-0.62, 0.45, 49.36))
    s.data.angle = math.radians(5)
    gold = (1.0, 0.55, 0.22)
    for x, y in TORCHES:
        light("torch", "POINT", (x, y - 0.05, g(x, y) + 2.15), 170, gold, 0.16)
    light("fire", "POINT", (FIRE[0], FIRE[1] - 0.1, 0.85), 420, gold, 0.30)
    light("stall", "POINT", (at(470, 23.0), 23.0, 1.9), 45, gold, 0.12)
    for i, (x, y, h, r, _) in enumerate(TREES[:20]):                                             # glow of fires at the feet of the trees
        x += float(middle(np.array(y)))
        side = 1 if x < 0 else -1
        away = (5.2, 3.5, 2.8)[i] if i < 3 else 4.4                                             # not into the band or the stall
        o = light("tree", "SPOT", (x + side * away * 0.75, y - away, g(x, y) + 0.5), (900, 520)[i] if i < 2 else 800 + 11 * y, (1.0, 0.52, 0.23), 0.4, (x, y, h * 0.26), 84)
        o.visible_glossy = False
    # the fighters' part of the road gets its own warm pool
    light("square", "SPOT", (0, 1.5, 12.5), 2100, (1.0, 0.72, 0.47), 2.0, (0, 9.0, 0), 104)
    o = light("band", "SPOT", (at(1590, 11.0), 11.0, 4.6), 420, gold, 0.6, (at(1590, 15.8), 15.8, 1.0), 80)
    o.visible_glossy = False


def main():
    a = sys.argv[1:]
    night = a[0] == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(night)
    mats_.update(mats)
    terrain(mats)
    avenue(mats)
    b = Builder()
    life(b, night)
    for x, y in TORCHES:
        torch(b, x, y, night)
    for cx, cy, p, q in PONDS:
        b._add("water", [(cx - p * 1.3, -(cy - q * 1.4), WATER), (cx + p * 1.3, -(cy - q * 1.4), WATER), (cx + p * 1.3, -(cy + q * 1.4), WATER), (cx - p * 1.3, -(cy + q * 1.4), WATER)], [(0, 1, 2, 3)])
    b.finish(mats, "")
    plants(mats)
    lights(night)
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render("madagaskar_" + a[0] + ("_part" if "--part" in opt else ""), opt, 0.95 if night else 0.10)


if __name__ == "__main__":
    main()
