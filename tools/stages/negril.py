"""Backdrop for the matches in Jamaica: the long white beach of Negril, looking west
across the calm bay. On the left a painted wooden hut with a smoking grill made of oil
drums, a jetty with a thatched roof at its end, and far out the cliffs with their old
lighthouse; on the water a catamaran, a glass-bottom boat and fishing boats; on the
right a reggae band under palm thatch, a stall with carvings, low wooden houses behind
the palms (none is higher than they are), and the beach that runs on for miles.
Drawn together for the game, not true to scale.

    /opt/bl/bin/python tools/stages/negril.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/negril_<time>.png (transparent where the sky is) and
negril_<time>_points.json (lamps, fires, lower edge of the sky), and for the moving
surf assets/stages/negril_<tag|abend|nacht>_brandung.png (see copacabana.py). paint.py
adds the sky and the brushwork.
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sakkara  # noqa: E402
from bryggen import chain, legs  # noqa: E402
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from copacabana import beside, boat as painted_boat, chair, coco_palm, dog, math_node, number, parasol, ramp_node, sand_colour, sheet, smooth_line, surf_map, writing  # noqa: E402
import copacabana  # noqa: E402
from dojo import put  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import arms, head  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import drum_kit, gull, sky_edge  # noqa: E402

WATER = -0.5
# where the sea begins: from the left end along the picture, then away to the far right
SHORE = [(-260, 60), (-70, 26), (-34, 19.5), (-14, 17.6), (-2, 17.3), (4.5, 18.4), (9.5, 23), (14, 36), (26, 70), (52, 150), (100, 300), (180, 560), (250, 900), (270, 1250)]
SHORE_ = smooth_line(SHORE)[::-1]                  # the other way round: the sea is on its right
HUT = (118, 12.7)                                  # canvas column, distance
GRILL = (392, 11.7)
STAGE = (1602, 18.4)
STALL = (1900, 13.2)
FIRE = (604, 12.6)
JETTY = ((-7.9, 15.6), (-10.6, 45.0))

sakkara.HANDS.update({
    "guitar": ((0.46, 0.22, 1.18), (-0.13, 0.28, 0.98)), "sing": ((0.07, 0.25, 1.44), (-0.44, 0.20, 1.50)), "keys": ((0.20, 0.42, 1.02), (-0.20, 0.42, 1.02)),
    "congas": ((0.20, 0.38, 1.00), (-0.16, 0.38, 1.10)), "drums": ((0.30, 0.42, 1.08), (-0.26, 0.44, 1.16)), "tongs": ((0.20, 0.44, 1.10), (-0.25, 0.10, 0.92)),
    "dance": ((0.38, 0.20, 1.28), (-0.34, 0.16, 1.02)), "sway": ((0.24, 0.22, 1.72), (-0.30, 0.20, 1.16)), "drink": ((0.14, 0.28, 1.28), (-0.25, 0.06, 0.84)),
    "hips": ((0.21, 0.07, 0.98), (-0.21, 0.07, 0.98)), "rest": ((0.16, 0.34, 0.98), (-0.16, 0.34, 0.98)), "kick": ((0.36, 0.04, 1.04), (-0.34, 0.10, 1.10))})


# ---------------------------------------------------------------------------
# beach and sea
# ---------------------------------------------------------------------------
def sand(X, Y, off):
    """Height of the beach; off = distance from the sea, negative on land."""
    s = -off
    z = np.where(s > 0, WATER * (1 - np.clip(s / 6.6, 0, 1)) ** 1.35, WATER + 0.055 * s)
    z = z + 0.55 * np.clip((s - 16) / 22, 0, 1) ** 1.5                           # rises a little towards the trees
    rough = 0.10 * (fbm(X, Y, 3.2, 3, 31) - 0.5) + 0.16 * (fbm(X, Y, 11.0, 3, 32) - 0.5)
    return z + rough * np.clip((s - 3) / 6, 0, 1) * np.clip((Y - 7.5) / 4, 0, 1)


def g(x, y):
    X, Y = np.array([float(x)]), np.array([float(y)])
    return float(sand(X, Y, beside(SHORE_, X, Y)[0])[0])


copacabana.g = g                                   # the boats, chairs and parasols stand on this beach
copacabana.WATER = WATER


def dents(X, Y):
    """Footprints and little hollows near the viewer, as real relief."""
    r = np.random.default_rng(8)
    z = 0.010 * (fbm(X, Y, 0.9, 3, 71) - 0.5) + 0.012 * (fbm(X, Y, 0.35, 2, 72) - 0.5)
    for _ in range(28):                                                          # tracks across the sand
        x, y, a = r.uniform(-9, 9), r.uniform(2.6, 11.5), r.uniform(-0.5, 0.5) + (math.pi if r.random() < 0.5 else 0)
        for k in range(16):
            x, y, a = x + 0.62 * math.cos(a), y + 0.62 * math.sin(a), a + r.uniform(-0.08, 0.08)
            s = 0.11 * (1 if k % 2 else -1)
            cx, cy = x - s * math.sin(a), y + s * math.cos(a)
            near = (np.abs(X - cx) < 0.4) & (np.abs(Y - cy) < 0.4)
            if near.any():
                u, v = (X[near] - cx) * math.cos(a) + (Y[near] - cy) * math.sin(a), -(X[near] - cx) * math.sin(a) + (Y[near] - cy) * math.cos(a)
                heel, ball = np.sqrt(((u + 0.072) / 0.050) ** 2 + (v / 0.036) ** 2), np.sqrt(((u - 0.045) / 0.068) ** 2 + (v / 0.046) ** 2)
                q = np.minimum(heel, ball)
                z[near] += -0.015 * np.exp(-q ** 2.4) + 0.005 * np.exp(-((q - 1.5) / 0.4) ** 2)
    return z


def shores(mats, time):
    cols = np.concatenate([np.arange(-380, 2640, 4.0)])
    d = np.concatenate([np.geomspace(1.55, 15, 420), np.geomspace(15.1, 60, 130), np.geomspace(60.6, 1500, 120)])
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, along = beside(SHORE_, X, D)
    z = sand(X, D, off)
    close = D[:, 0] < 15
    z[close] += dents(X[close], D[close]) * np.clip((-off[close] - 1.0) / 3, 0, 1)
    sheet("beach", mats["sand"], X, D, z, shore=off)
    # the sea: hardly any swell inside the reef, small waves that run out on the sand
    d = np.concatenate([np.geomspace(14, 80, 420), np.geomspace(80.5, 1990, 260)])
    cols = np.arange(-380, 2640, 6.0)
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, along = beside(SHORE_, X, D)
    z, foam = np.full(X.shape, WATER), np.zeros(X.shape)
    for k, (mid, h, w) in enumerate(((1.5, 0.055, 0.45), (4.6, 0.085, 0.8), (9.5, 0.080, 1.3), (17.0, 0.07, 2.0), (28.0, 0.06, 3.0))):
        p = off - mid - 1.6 * (fbm(along, along * 0 + k, 12.0, 3, 50 + k) - 0.5) * 2
        size = h * (0.35 + 1.2 * fbm(along, along * 0 + 9 * k, 9.0, 2, 60 + k))
        z = z + size * np.where(p < 0, np.exp(-(p / (0.50 * w)) ** 2), np.exp(-(p / (1.5 * w)) ** 2))
        if k < 2:
            strong = np.clip((size - 0.5 * h) / (0.45 * h), 0, 1) * (0.9, 0.7)[k]
            foam = np.maximum(foam, strong * np.exp(-((p + 0.3 * w) / (0.7 * w)) ** 2))
    foam = np.maximum(foam, np.clip(1.10 - np.abs(off - 0.10) / 0.34, 0, 1))
    near = np.clip(off / 1.2, 0, 1)
    sheet("sea", mats["sea"], X, D, WATER + (z - WATER) * near + np.clip(-off * 0.02, -0.1, 0), shore=off, foam=foam)


def cliffs(mats):
    """The rocky west end of the bay, steep and flat on top; on it the lighthouse."""
    cols = np.linspace(-420, 566, 300)
    V, F, top = [], [], []
    rows = 26
    for i, c in enumerate(cols):
        t = (c + 420) / 986
        d = 330 + 70 * t
        high = (11.5 + 6.0 * (1 - t) + 3.0 * float(fbm(np.array([c * 0.02]), np.array([1.0]), 1.0, 3, 5)[0])) * min(1, (1 - t) * 9) ** 0.5
        for j in range(rows):
            q = j / (rows - 1)
            h = high * min(1, q / 0.62) ** 0.8
            back = 3.0 * q + (26 * (q - 0.62) / 0.38 if q > 0.62 else 0)
            cut = 2.6 * float(fbm(np.array([c * 0.10]), np.array([h * 0.55]), 1.0, 3, 9)[0]) + 3.5 * float(fbm(np.array([c * 0.035]), np.array([h * 0.10 + 7]), 1.0, 2, 11)[0])
            V.append((at(c, d), d + back + cut * (1 if q < 0.62 else 0.3), WATER - 0.6 + h))
        top.append((at(c, d), d + 14, WATER - 0.6 + high))
    F = [(i * rows + j, (i + 1) * rows + j, (i + 1) * rows + j + 1, i * rows + j + 1) for i in range(len(cols) - 1) for j in range(rows - 1)]
    me = bpy.data.meshes.new("cliff")
    me.from_pydata(V, [], F)
    me.materials.append(mats["cliff"])
    o = bpy.data.objects.new("cliff", me)
    bpy.context.scene.collection.objects.link(o)
    return top


def lighthouse(b, x, y, z, night):
    """Slender white tower of 1894 with a red gallery and lantern."""
    with b.push(x, -y, z):
        b.cyl("white", 0, 0, 0, 20.0, 2.5, 1.7, 20)
        b.cyl("red", 0, 0, 20.0, 20.7, 2.9, n=20)
        for k in range(16):
            a = 2 * math.pi * k / 16
            b.bar("red", (2.75 * math.cos(a), 2.75 * math.sin(a), 20.7), (2.75 * math.cos(a), 2.75 * math.sin(a), 21.9), 0.16)
        b.cyl("red", 0, 0, 21.8, 22.0, 2.85, n=20)
        b.cyl("beam" if night else "glass", 0, 0, 20.7, 23.3, 1.35, n=14)
        b.cyl("red", 0, 0, 23.3, 25.0, 1.9, 0.2, 16)
        for h in (5, 10, 15):
            b.box("dark", -0.4, 0.4, 2.2, 2.6, h, h + 1.3)
        for u, w, m in ((-15, 5.0, "white"), (11, 4.0, "cream")):                # the keeper's houses
            b.box(m, u - w, u + w, -3, 2, 0, 4.0)
            b.roof("red", u - w - 0.6, u + w + 0.6, [(-3.8, 3.8), (-0.5, 6.4), (2.8, 3.8)])
            for k in (-0.5, 0.0, 0.5):
                b.box("lamplight" if night else "glass", u + k * w - 0.5, u + k * w + 0.5, 2.0, 2.1, 1.4, 3.0)
    return Vector((x, y - 2, z + 22))


def islet(b, mats, px, y):
    """Low green cay off the far end of the beach."""
    x = at(px, y)
    for i, (u, w, h) in enumerate(((-34, 30, 5.0), (0, 42, 8.5), (36, 30, 5.5))):
        b.ball("cliffs", x + u, -y, WATER - 1, w * 0.95, 0.10, 20, True)
        b.ball("bush2", x + u, -y, WATER + 0.8, w * 0.8, h / (w * 0.8), 20, True)


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
def big_palms(b, mats, time):
    for px, y, h, seed, lean, bow in ((1352, 12.8, 8.0, 3, -0.30, 0.04), (-36, 15.2, 8.4, 8, 0.10, 0.02), (262, 15.8, 7.0, 11, 0.16, 0.03), (1990, 16.2, 9.0, 5, 0.05, 0.03), (2140, 15.0, 7.6, 6, -0.12, 0.02), (-262, 12.8, 7.4, 14, 0.06, 0.02), (2440, 13.0, 8.2, 9, -0.10, 0.0)):
        x = at(px, y)
        with b.push(x, -y, g(x, y) - 0.05):
            b.m = b.m @ Matrix.Rotation(math.radians(6 * (seed % 3)), 4, "Z")
            coco_palm(b, h, seed, lean, bow, 26, 36)
    for x, y, h, seed, lean in ((-0.6, -1.6, 9.0, 21, 0.0), (10.4, -1.4, 9.6, 23, 0.04), (-9.5, -2.2, 8.4, 25, 0.0)) if time == "day" else ():       # behind the viewer: only their shadows are seen
        with b.push(x, -y, 0):
            coco_palm(b, h, seed, lean, 0.02, 24, 20)
    b.finish(mats, "p_")
    kinds = []
    for k in range(4):
        q = Builder()
        coco_palm(q, 7.0 + 1.3 * k, 60 + k, (-0.14, 0.06, -0.05, 0.13)[k], 0.03, 17, 14, False)
        kinds.append([])
        for name, (v, f, _) in q.parts.items():
            me = bpy.data.meshes.new("far_palm%d%s" % (k, name))
            me.from_pydata([tuple(p) for p in v], [], f)
            me.materials.append(mats[name])
            kinds[-1].append(me)
    r = random.Random(4)
    spots = [(1560, 27.0), (1664, 34.0), (1780, 27.5), (1850, 40.0), (2040, 24.0), (2210, 30.0), (2380, 24.0), (1480, 62.0), (1524, 46.0)]
    for i in range(1, len(SHORE_)):                                              # behind the whole length of the beach
        (x0, y0), (x1, y1) = SHORE_[i - 1], SHORE_[i]
        if y0 < 60 or x0 < 0:
            continue
        for _ in range(max(1, int(math.hypot(x1 - x0, y1 - y0) / 7))):
            t, far = r.random(), r.uniform(15, 75)
            spots.append((None, (x0 + (x1 - x0) * t + far, y0 + (y1 - y0) * t)))
    for px, y in spots:
        x, y = (at(px, y), y) if px is not None else y
        t, c = r.uniform(0, 6.3), r.uniform(0.85, 1.2) * (1.0 if y < 300 else 1.25)
        for me in r.choice(kinds):
            put(me, x, y, g(x, y) - 0.1, c, t)


def greens(mats):
    """Sea grapes and bushes at the edge of the sand."""
    def round_(rng):
        a, t = rng.uniform(0, 2 * math.pi), math.asin(rng.uniform(-0.25, 1))
        q = rng.uniform(0.72, 1.0)
        n = (math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), math.sin(t))
        return (n[0] * q, n[1] * q, n[2] * q), n
    near = [leaves("grape%d" % k, mats[m], 1500, 0.085, round_, 20 + k) for k, m in enumerate(("grape1", "grape2", "grape3"))]
    far = [leaves("bushes%d" % k, mats[m], 900, 0.11, round_, 30 + k) for k, m in enumerate(("bush1", "bush2", "grape1"))]
    r = random.Random(12)
    stems = Builder()
    for px, y, n, w in ((2120, 17.5, 9, 1.5), (1905, 20.5, 8, 1.4), (-170, 17.0, 8, 1.3), (2330, 15.0, 8, 1.4), (1560, 30.0, 7, 1.7)):       # trees with several stems
        x = at(px, y)
        z = g(x, y)
        for k in range(n):
            a = 2.4 * k
            p = (x + 1.35 * w * math.sqrt(k / n) * math.cos(a), y + 0.9 * w * math.sqrt(k / n) * math.sin(a), z + 2.0 + 1.0 * r.random() - 0.9 * k / n)
            tube(stems, "bark", (x + 0.16 * math.cos(a), -y - 0.16 * math.sin(a), z - 0.1), (x + 0.45 * (p[0] - x), -y - 0.45 * (p[1] - y), z + 1.1), 0.085, 0.060, 8)
            tube(stems, "bark", (x + 0.45 * (p[0] - x), -y - 0.45 * (p[1] - y), z + 1.1), (p[0], -p[1], p[2]), 0.060, 0.025, 7)
            for _ in range(2):
                put(near[r.randrange(3)], p[0] + r.uniform(-0.3, 0.3), p[1] + r.uniform(-0.3, 0.3), p[2] - 0.2, w * r.uniform(0.62, 0.85), r.uniform(0, 6))
    stems.finish(mats, "stem_")
    for i in range(1, len(SHORE_)):
        (x0, y0), (x1, y1) = SHORE_[i - 1], SHORE_[i]
        if y0 < 21 or x0 < 0 or y0 > 1100:
            continue
        for _ in range(max(2, int(math.hypot(x1 - x0, y1 - y0) / 3.0))):
            t, off = r.random(), r.uniform(0, 1)
            inland = 17 + 30 * off + 0.05 * y0
            x, y = x0 + (x1 - x0) * t + inland, y0 + (y1 - y0) * t
            s = r.uniform(1.4, 2.9) * (1 + 1.1 * off) * (1 + y / 900)
            put(far[r.randrange(3)], x, y, g(x, y) + 0.1, s, r.uniform(0, 6))


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
SHIRTS = ("s_red", "s_blue", "s_white", "s_yellow", "s_teal", "s_pink", "s_green", "s_orange", "s_flowers", "s_palms", "s_flowers")


def soul(b, x, y, turn, r, does=None, z=None, top=None, low=None, woman=None, dreads=None, hat=None, child=False, sits=False, skin=None, lean=0.0, apron=False, guest=False):
    """Somebody on the beach. Most people here live here, some are guests."""
    skin = skin or (r.choice(("skin1", "skin5", "skin2")) if guest else r.choice(("skin3", "skin4", "skin4", "skin6")))
    hair = r.choice(("hair1", "hair2", "hair3")) if guest else "hair1"
    h = r.uniform(0.95, 1.06) * (0.64 if child else 1.0)
    woman = r.random() < 0.5 if woman is None else woman
    dreads = (not guest and not child and r.random() < 0.35) if dreads is None else dreads
    hat = r.choice((None, None, "straw", "tam", "cap")) if hat is None else hat
    dress = woman and not sits and top is None and low is None and r.random() < 0.5
    top = top or r.choice(SHIRTS)
    low = low or r.choice(("denim", "khaki", "s_navy", "s_teal", "s_red", "s_white"))
    if does is None:
        does = r.choice(("dance", "sway", "drink", "hips", "", "point", "cheer"))
    with b.push(x, -y, (g(x, y) if z is None else z) - (0.44 * h if sits else 0), turn):
        if lean:
            b.m = b.m @ Matrix.Rotation(math.radians(lean), 4, "Y")
        if sits:
            for s in (-0.10, 0.10):
                tube(b, low, (s, 0, 0.92 * h), (s * 1.6, 0.42 * h, 0.94 * h), 0.092 * h, 0.080 * h)
                tube(b, skin, (s * 1.6, 0.42 * h, 0.94 * h), (s * 1.6, 0.40 * h, 0.50 * h), 0.060 * h, 0.045 * h)
                b.box("straw", s * 1.6 - 0.05, s * 1.6 + 0.05, 0.34 * h, 0.60 * h, 0.44 * h, 0.48 * h)
        elif dress:
            b.cyl(top, 0, 0, 0.36 * h, 0.98 * h, 0.31 * h, 0.13 * h, 16)
            for s in (-0.08, 0.08):
                tube(b, skin, (s, 0, 0.04), (s, 0, 0.46 * h), 0.036 * h, 0.052 * h)
                b.box("straw", s - 0.045, s + 0.045, -0.07, 0.16 * h, 0, 0.035)
        else:
            long_ = r.random() < 0.35
            legs(b, h, low, "straw", None if long_ else skin)
        b.cyl(top, 0, 0, 0.90 * h, 1.18 * h, 0.152 * h, (0.168 if woman else 0.182) * h, 14)
        b.cyl(top, 0, 0, 1.18 * h, 1.39 * h, (0.168 if woman else 0.182) * h, 0.088 * h, 14)
        if not woman and not child:                                              # open collar
            b._add(skin, [(-0.045 * h, 0.130 * h, 1.355 * h), (0.045 * h, 0.130 * h, 1.355 * h), (0.0, 0.176 * h, 1.20 * h)], [(0, 1, 2), (2, 1, 0)])
        head(b, h, skin, hair if not woman and not child and r.random() < 0.45 else None)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if dreads:
            n = 17
            for k in range(n):
                a = math.radians(188 + 164 * k / (n - 1) + r.uniform(-4, 4))
                long_ = r.uniform(0.34, 0.50) * h
                p = (0.085 * h * math.cos(a), -0.02 + 0.085 * h * math.sin(a), 1.64 * h)
                q = (0.125 * h * math.cos(a), -0.02 + 0.120 * h * math.sin(a), 1.50 * h)
                s = (0.150 * h * math.cos(a), -0.02 + 0.165 * h * math.sin(a), 1.62 * h - long_)
                chain(b, hair, [(*p, 0.021 * h), (*q, 0.022 * h), (*s, 0.015 * h)], 6)
        elif woman:
            b.ball(hair, 0, -0.075, 1.50 * h, 0.10 * h, 1.6, 10)
        if hat == "straw":
            b.cyl("straw", 0, 0, 1.660 * h, 1.676 * h, 0.220 * h, 0.205 * h, 20)
            b.cyl("straw", 0, 0, 1.672 * h, 1.79 * h, 0.113 * h, 0.092 * h, 16)
            b.cyl(r.choice(("s_red", "dark", "s_green")), 0, 0, 1.674 * h, 1.702 * h, 0.117 * h, 0.115 * h, 16)
        elif hat == "tam":                                                       # big knitted cap, every one in other colours
            bands = r.choice((("s_teal", "s_orange", "s_white"), ("s_yellow", "s_navy", "s_yellow"), ("s_violet", "s_white", "s_violet"), ("s_green", "s_yellow", "s_green"), ("s_orange", "s_white", "s_red")))
            for z0, z1, r0, r1, m in ((1.625, 1.655, 0.118, 0.128, bands[0]), (1.655, 1.695, 0.140, 0.158, bands[1]), (1.695, 1.735, 0.158, 0.148, bands[2])):
                b.cyl(m, 0, -0.022 * h, z0 * h, z1 * h, r0 * h, r1 * h, 16)
            b.ball(bands[0], 0, -0.022 * h, 1.735 * h, 0.147 * h, 0.50, 16, True)
        elif hat == "cap":
            m = r.choice(("s_navy", "s_green", "s_yellow", "s_red"))
            b.ball(m, 0, 0, 1.64 * h, 0.113 * h, 0.95, 12, True)
            b.box(m, -0.065 * h, 0.065 * h, 0.08 * h, 0.20 * h, 1.645 * h, 1.665 * h)
        if apron:
            b._add("s_white", [(-0.13 * h, 0.190 * h, 1.28 * h), (0.13 * h, 0.190 * h, 1.28 * h), (0.19 * h, 0.205 * h, 0.96 * h), (0.20 * h, 0.235 * h, 0.52 * h), (-0.20 * h, 0.235 * h, 0.52 * h), (-0.19 * h, 0.205 * h, 0.96 * h)], [(0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0)])
        arms(b, r, h, does, top if r.random() < 0.0 else skin, skin, False)
        for s in (-1, 1):                                                        # short sleeves
            sh, el = Vector((s * 0.150 * h, 0, 1.335 * h)), Vector((s * 0.28 * h, 0.06 * h, (1.50 if sakkara.HANDS[does][0 if s > 0 else 1][2] > 1.7 else 1.12) * h))
            tube(b, top, tuple(sh), tuple(sh.lerp(el, 0.62)), 0.073 * h, 0.078 * h)
        p = Vector(sakkara.HANDS[does][0]) * h
        if does == "guitar":
            instrument(b, h, r)
        elif does == "sing":
            b.ball("dark", 0.045 * h, 0.235 * h, 1.535 * h, 0.040, 1, 9)
            tube(b, "dark", (0.045 * h, 0.235 * h, 1.52 * h), (0.07 * h, 0.25 * h, 1.42 * h), 0.016, n=7)
        elif does == "drums":
            for s in (0, 1):
                q = sakkara.HANDS[does][s]
                b.bar("straw", (q[0] * h, q[1] * h, q[2] * h), (q[0] * h * 0.6, (q[1] + 0.34) * h, (q[2] - 0.10 + 0.14 * s) * h), 0.018)
        elif does == "drink":                                                    # a green coconut with a straw
            b.ball("coconut", p.x, p.y + 0.05, p.z + 0.02, 0.085, 1.1, 10)
            b.bar("s_red", (p.x, p.y + 0.05, p.z + 0.08), (p.x - 0.04, p.y - 0.01, p.z + 0.25), 0.012)
        elif does == "tongs":
            for s in (-0.012, 0.012):
                b.bar("steel", (p.x + s, p.y, p.z), (p.x + s * 3, p.y + 0.30, p.z - 0.10), 0.012)


def instrument(b, h, r, bass=False):
    k, m = (1.14, "s_navy") if bass else (1.0, "wood2")
    for u, v_, rr in ((-0.20, 0.0, 0.150), (-0.02, 0.02, 0.120), (0.07, 0.11, 0.055), (0.07, -0.07, 0.050)):
        b.extrude(m, disc(rr * k, 18), 0.235, 0.285, u * k, 0.97 * h + v_ * k)
    b.extrude("s_white", disc(0.070 * k, 14), 0.285, 0.292, -0.06 * k, 0.96 * h)
    b.bar("plank", (0.0, 0.295, 0.99 * h), (0.66 * k, 0.235, 1.24 * h), 0.042)
    b.box("dark", 0.64 * k, 0.78 * k, 0.215, 0.245, 1.215 * h, 1.285 * h)


# ---------------------------------------------------------------------------
# the hut, the grill, the stall
# ---------------------------------------------------------------------------
def boards(b, mats_, u0, u1, v, z0, z1, n, deep=0.04):
    """Wall of painted boards, one above the other, each a little different."""
    for k in range(n):
        a, c = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        b.box(mats_[k % len(mats_)], u0, u1, v - deep, v + 0.008 * (k % 2), a + 0.008, c - 0.004)
    b.box("dark", u0, u1, v - deep - 0.01, v - deep, z0, z1)


def iron_roof(b, u0, u1, v0, z0, v1, z1, mats_=("tin", "tin", "rust"), step=0.72):
    """Corrugated sheets from the upper edge (v0, z0) to the lower one (v1, z1)."""
    n = int(round((u1 - u0) / step))
    for k in range(n):
        a, c = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n + 0.03
        m = 22
        up = 0.008 * (k % 3)
        V = [(a + (c - a) * i / m, v, z + up + 0.017 * math.cos(2 * math.pi * 5.5 * i / m)) for v, z in ((v0, z0), (v1, z1)) for i in range(m + 1)]
        F = [(i, i + 1, i + m + 2, i + m + 1) for i in range(m)]
        b._add(mats_[(k * 7 + 2) % len(mats_)], V, F, True)


def hut(b, mats, x, y, r, lit):
    """Small wooden hut, every board painted; the shutter of its counter is propped up."""
    with b.push(x, -y, g(x, y) + 0.04, look_at_viewer(x, y) + 7):
        W, D, Z = 1.85, 2.2, 2.42
        for u in (-W + 0.1, 0, W - 0.1):
            for v in (-0.15, -D + 0.1):
                b.box("plank", u - 0.09, u + 0.09, v - 0.09, v + 0.09, -0.3, 0.20)
        b.box("plank", -W - 0.05, W + 0.05, -D, 0.06, 0.18, 0.26)
        boards(b, ("p_yellow", "p_yellow2"), -W, W, 0.0, 0.26, 1.10, 5)           # below the counter
        boards(b, ("p_green", "p_green2"), -W, -W + 0.42, 0.0, 1.10, Z, 8)
        boards(b, ("p_green", "p_green2"), W - 0.42, W, 0.0, 1.10, Z, 8)
        boards(b, ("p_red", "p_red2"), -W + 0.42, W - 0.42, 0.0, 2.12, Z, 2)
        with b.push(W, 0, 0, 90):                                                # side wall
            boards(b, ("p_green", "p_green2"), 0.0, D, 0.0, 0.26, Z, 13)
        b.box("dim", -W + 0.05, W - 0.05, -D, -D + 0.05, 0.26, Z)
        b.box("dim", -W, -W + 0.05, -D, 0, 0.26, Z)
        b.box("plank", -W + 0.30, W - 0.30, -0.25, 0.30, 1.08, 1.14)             # counter
        for u in (-W, -W + 0.42, W - 0.42, W):
            b.box("s_white", u - 0.045, u + 0.045, 0.0, 0.05, 0.26, Z)
        shelf = -D + 0.35
        for z in (1.35, 1.78):
            b.box("plank", -1.3, 1.3, shelf - 0.15, shelf + 0.15, z - 0.03, z)
            for k in range(13):
                u = -1.2 + 0.2 * k
                b.cyl(("s_red", "s_green", "s_yellow", "glass", "s_orange", "s_teal")[(k * 5 + int(z * 10)) % 6], u, shelf, z, z + 0.20, 0.040, n=8)
                b.cyl("s_white", u, shelf, z + 0.20, z + 0.26, 0.018, n=7)
        # shutter
        q = [(-W + 0.40, 0.03, 2.10), (W - 0.40, 0.03, 2.10), (W - 0.40, 0.92, 2.30), (-W + 0.40, 0.92, 2.30)]
        b._add("p_red", q + [(u, v, z - 0.04) for u, v, z in q], [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (2, 1, 5, 6)])
        for s in (-1, 1):
            b.bar("plank", (s * (W - 0.46), 0.05, 1.20), (s * (W - 0.46), 0.86, 2.26), 0.035)
        iron_roof(b, -W - 0.35, W + 0.35, -D - 0.25, 2.98, 0.48, 2.46, ("tin", "rust", "tin"))
        # the sign on the roof
        for u in (-1.0, 1.0):
            b.bar("plank", (u, 0.28, 2.45), (u, 0.28, 3.20), 0.05)
        b.box("p_blue", -1.36, 1.36, 0.30, 0.34, 2.66, 3.24)
        b.frame("p_yellow", [(-1.42, 2.60), (1.42, 2.60), (1.42, 3.30), (-1.42, 3.30)], [(-1.34, 2.68), (1.34, 2.68), (1.34, 3.22), (-1.34, 3.22)], 0.30, 0.36)
        writing(b, mats, "PEARL'S JERK HUT", 0.245, 0, 0.346, 2.96)
        writing(b, mats, "smoky  *  spicy  *  slow", 0.155, 0, 0.346, 2.765, "sunny")
        # the board with what there is today, leaning on the wall
        b.box("dark", -0.52, 0.52, 0.10, 0.14, 0.30, 1.02)
        b.frame("plank", [(-0.56, 0.26), (0.56, 0.26), (0.56, 1.06), (-0.56, 1.06)], [(-0.50, 0.32), (0.50, 0.32), (0.50, 1.00), (-0.50, 1.00)], 0.10, 0.16)
        for k, t in enumerate(("JERK CHICKEN", "FESTIVAL", "BAMMY", "COLD COCONUT")):
            writing(b, mats, t, 0.120, 0, 0.143, 0.855 - 0.155 * k, ("sunny", "letters", "letters", "minty")[k])
        for k in range(6):                                                       # painted flowers on the yellow boards
            u, z = (-1.62, -1.30, -0.98, 0.94, 1.26, 1.60)[k], 0.52 + 0.24 * (k % 2)
            for j in range(5):
                a = 2 * math.pi * j / 5 + k
                b.extrude(("p_red", "p_blue", "s_pink")[k % 3], disc(0.050, 10), 0.012, 0.016, u + 0.070 * math.cos(a), z + 0.070 * math.sin(a))
            b.extrude("s_white", disc(0.038, 10), 0.016, 0.020, u, z)
        for k in range(7):                                                       # on the counter: coconuts, pineapples, sauces
            b.ball("coconut" if k % 3 else "coconut2", -1.22 + 0.19 * (k % 4) + 0.09 * (k // 4), 0.10, 1.24 + 0.16 * (k // 4), 0.10, 1.1, 10)
        for k in range(3):
            u = 0.62 + 0.26 * k
            b.ball("pine", u, 0.08, 1.28, 0.095, 1.5, 10)
            for j in range(7):
                a = 2 * math.pi * j / 7
                b._add("frond", [(u + 0.05 * math.cos(a), 0.08 + 0.05 * math.sin(a), 1.40), (u + 0.02 * math.cos(a + 1), 0.08 + 0.02 * math.sin(a + 1), 1.40), (u + 0.10 * math.cos(a), 0.08 + 0.10 * math.sin(a), 1.60)], [(0, 1, 2), (2, 1, 0)])
        for k, m in enumerate(("s_red", "s_orange", "s_yellow", "s_red")):
            b.cyl(m, -0.20 + 0.13 * k, 0.14, 1.14, 1.32, 0.030, n=8)
            b.cyl("s_white", -0.20 + 0.13 * k, 0.14, 1.32, 1.37, 0.014, n=7)
        soul(b, 0.18, 1.05, 0, r, "rest", z=0.26, top="s_orange", woman=True, dreads=False, hat="", apron=True)
        b.ball("s_violet", 0.18, -1.05, 1.92, 0.118, 0.9, 12)                     # her headscarf
        lamp = b.m @ Vector((0, 0.25, 1.95))
        if lit:
            b.ball("bulb", 0.0, -0.45, 2.02, 0.075, 1.1, 10)
            b.bar("dark", (0, -0.45, 2.1), (0, -0.45, 2.42), 0.014)
    return lamp


def grill(b, x, y, r, lit):
    """Oil drum cut in half on legs, its lid open: chicken over pimento wood."""
    with b.push(x, -y, g(x, y), look_at_viewer(x, y) - 10):
        n = 14
        arc = [(0.30 * math.cos(math.pi + math.pi * k / n), 0.84 + 0.30 * math.sin(math.pi + math.pi * k / n)) for k in range(n + 1)]
        b.roof("drum", -0.62, 0.62, arc)                                         # lower half
        lid = [(-0.30 + 0.30 * (1 + math.cos(t)) * 0.36 - 0.02, 0.88 + 0.30 * (1 + math.cos(t)) * 0.93 + 0.16 * math.sin(t)) for t in [math.pi * k / n for k in range(n + 1)]]
        b.roof("drum2", -0.62, 0.62, lid)
        for u in (-0.62, 0.62, 0.0):
            b.cyl("rust", u, 0, 0, 0.001, 0.01, n=5)
        for u in (-0.50, 0.50):
            for v in (-0.20, 0.20):
                b.bar("iron", (u, v * 0.9, 0.66), (u * 1.1, v * 1.5, 0), 0.035)
        b.box("coals" if lit else "dim", -0.58, 0.58, -0.25, 0.25, 0.76, 0.80)
        for k in range(20):
            b.bar("iron", (-0.58 + 0.061 * k, -0.28, 0.855), (-0.58 + 0.061 * k, 0.28, 0.855), 0.010)
        for k in range(12):                                                      # chicken legs and corn
            u, v = -0.48 + 0.19 * (k % 6), -0.11 + 0.22 * (k // 6)
            if k % 5 == 3:
                tube(b, "s_yellow", (u - 0.07, v, 0.89), (u + 0.08, v + 0.02, 0.89), 0.030, 0.022, 8)
            else:
                b.ball("roast", u, v, 0.895, 0.062, 0.7, 9)
                tube(b, "roast", (u + 0.03, v, 0.89), (u + 0.12, v + 0.03, 0.89), 0.028, 0.014, 7)
        b.bar("iron", (-0.20, -0.08, 1.50), (0.20, -0.08, 1.50), 0.025)
        for k in range(9):                                                       # pimento wood below
            b.bar("bark", (-0.5 + 0.02 * k, -0.15 + 0.11 * (k % 4), 0.06 + 0.075 * (k // 4)), (0.5 - 0.03 * k, -0.17 + 0.11 * (k % 4), 0.06 + 0.075 * (k // 4)), 0.065)
        top = b.m @ Vector((0, 0, 0.98))
    return top


def stall(b, mats, x, y, r, lit):
    """Carvings, hats and painted cloths under a striped awning."""
    with b.push(x, -y, g(x, y), look_at_viewer(x, y) - 4):
        W = 1.5
        for u in (-W, W):
            tube(b, "bamboo", (u, 0.55, 0), (u, 0.55, 2.10), 0.035, n=8)
            tube(b, "bamboo", (u, -0.75, 0), (u, -0.75, 2.45), 0.035, n=8)
        n = 12
        for k in range(n):
            a, c = -W - 0.12 + (2 * W + 0.24) * k / n, -W - 0.12 + (2 * W + 0.24) * (k + 1) / n
            m = ("p_yellow", "p_green", "s_white", "p_green")[k % 4]
            b._add(m, [(a, -0.85, 2.50), (c, -0.85, 2.50), (c, 0.75, 2.06), (a, 0.75, 2.06), (c, 0.76, 1.90), (a, 0.76, 1.90)], [(3, 2, 1, 0), (0, 1, 2, 3), (5, 4, 2, 3), (3, 2, 4, 5)])
        b.box("plank", -W + 0.05, W - 0.05, -0.10, 0.50, 0.74, 0.79)
        b.box("s_palms", -W + 0.03, W - 0.03, 0.49, 0.51, 0.16, 0.79)
        for u in (-1.28, -0.82):                                                 # carved birds
            chain(b, "wood2", [(u, 0.2, 0.84, 0.050), (u, 0.21, 0.97, 0.062), (u, 0.24, 1.10, 0.045)], 10)
            chain(b, "wood2", [(u, 0.27, 1.11, 0.022), (u + 0.01, 0.34, 1.07, 0.010)], 7)
            chain(b, "plank", [(u, 0.17, 0.96, 0.040), (u, 0.08, 0.82, 0.018)], 7)
        b.ball("wood2", -0.42, 0.24, 0.83, 0.135, 0.55, 14, True)                 # a turtle
        for a in (40, 140, 220, 320):
            b.ball("wood2", -0.42 + 0.14 * math.cos(math.radians(a)), 0.24 + 0.14 * math.sin(math.radians(a)), 0.82, 0.042, 0.5, 8)
        b.ball("wood2", -0.42, 0.42, 0.85, 0.042, 0.8, 9)
        for k in range(3):                                                       # drums
            u = 0.06 + 0.24 * k
            b.cyl(("s_teal", "s_orange", "s_violet")[k], u, 0.18, 0.79, 1.00 + 0.05 * k, 0.075, 0.092, 14)
            b.cyl("s_white", u, 0.18, 1.00 + 0.05 * k, 1.008 + 0.05 * k, 0.090, n=14)
        for k in range(3):                                                       # bowls and a heap of beads
            b.cyl(("wood2", "plank", "wood2")[k], 0.86 + 0.21 * k, 0.22, 0.79, 0.86, 0.045, 0.092, 14)
        for k in range(13):                                                      # chains of beads hanging from the front pole
            u = -1.30 + 0.20 * k
            m = ("s_red", "s_yellow", "s_green", "s_teal", "s_white", "s_orange")[k % 6]
            for j in range(7):
                b.ball(m, u + 0.030 * math.sin(j * 1.05), 0.66, 1.86 - 0.055 * j, 0.016, 1, 6)
        for k in range(4):                                                       # straw hats behind
            u = -1.05 + 0.70 * k
            with b.push(u, -0.66, 1.52):
                b.m = b.m @ Matrix.Rotation(math.radians(-78), 4, "X")
                b.cyl("straw", 0, 0, 0, 0.018, 0.215, 0.20, 18)
                b.cyl("straw", 0, 0, 0.018, 0.12, 0.112, 0.092, 14)
                b.cyl(("s_red", "s_green", "s_navy", "s_orange")[k], 0, 0, 0.020, 0.048, 0.116, 0.114, 14)
        soul(b, -0.30, 0.42, 4, r, "rest", z=0.0, top="s_yellow", woman=False, dreads=True, hat="tam")
        lamp = b.m @ Vector((0, 0.4, 1.95))
        if lit:
            b.ball("bulb", -0.5, 0.3, 1.98, 0.07, 1, 9)
    return lamp


def cloths(b, x0, y0, x1, y1, mats_):
    """Printed beach cloths on a line between two poles."""
    n = len(mats_)
    za, zb = g(x0, y0), g(x1, y1)
    tube(b, "bamboo", (x0, -y0, za), (x0, -y0, za + 2.05), 0.030, n=8)
    tube(b, "bamboo", (x1, -y1, zb), (x1, -y1, zb + 2.05), 0.030, n=8)
    at_ = lambda t: (x0 + (x1 - x0) * t, -(y0 + (y1 - y0) * t), za + (zb - za) * t + 1.98 - 0.22 * t * (1 - t))
    for k in range(24):
        b.bar("s_white", at_(k / 24), at_((k + 1) / 24), 0.010)
    for k, m in enumerate(mats_):
        t0, t1, V, c = (k + 0.08) / n, (k + 0.92) / n, [], 12
        for j in range(8):
            for i in range(c + 1):
                p = at_(t0 + (t1 - t0) * i / c)
                s = j / 7
                V.append((p[0], p[1] + 0.05 * s * math.sin(i * 1.1 + k) + 0.10 * s * math.sin(k * 2.0), p[2] - 1.25 * s))
        F = [(j * (c + 1) + i, j * (c + 1) + i + 1, (j + 1) * (c + 1) + i + 1, (j + 1) * (c + 1) + i) for j in range(7) for i in range(c)]
        b._add(m, V, F, True)


# ---------------------------------------------------------------------------
# thatch: band, jetty, sunshades
# ---------------------------------------------------------------------------
def thatch_roof(b, W, D, z0, z1, r, layers=4, m=("thatch", "thatch2")):
    """Hipped roof of palm leaves; W, D = half sizes at the eaves."""
    for k in range(layers):
        t0, t1 = k / layers, (k + 1.25) / layers
        zl, zh = z0 + (z1 - z0) * t0, min(z1, z0 + (z1 - z0) * t1)
        f = lambda t: (max(0.02, W * (1 - t) + max(0.0, W - D) * t), max(0.02, D * (1 - t)))
        (w0, d0), (w1, d1) = f(t0), f(min(1, t1))
        low, high = [(-w0, d0), (w0, d0), (w0, -d0), (-w0, -d0)], [(-w1, d1), (w1, d1), (w1, -d1), (-w1, -d1)]
        b._add(m[0], [(u, v, zl) for u, v in low] + [(u, v, zh) for u, v in high], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)])
        for (u0, v0), (u1, v1) in zip(low, low[1:] + low[:1]):                    # fringe
            n = int(math.hypot(u1 - u0, v1 - v0) / 0.055)
            out = Vector(((u0 + u1) / 2, (v0 + v1) / 2, 0)).normalized()
            for i in range(n):
                t = (i + r.uniform(0.1, 0.9)) / n
                u, v = u0 + (u1 - u0) * t, v0 + (v1 - v0) * t
                b.bar(m[1] if i % 3 else m[0], (u * 0.985, v * 0.985, zl + 0.10), (u + out.x * r.uniform(0.02, 0.10), v + out.y * r.uniform(0.02, 0.10), zl - r.uniform(0.10, 0.28)), 0.030)
    b.bar(m[0], (-max(0.05, W - D) - 0.1, 0, z1), (max(0.05, W - D) + 0.1, 0, z1), 0.16)


def speaker(b, u, v, z, paint, n=3):
    """Home-made loudspeakers of a sound system, one on top of the other, painted."""
    for k in range(n):
        w, h, z0 = 0.44 - 0.03 * k, (0.86, 0.80, 0.52)[k], z + (0, 0.87, 1.68)[k]
        b.box(paint[k % len(paint)], u - w, u + w, v - 0.62, v, z0, z0 + h)
        if k < 2:
            b.extrude("dark2", disc(0.315, 22), v, v + 0.012, u, z0 + h / 2)
            b.frame("steel", disc(0.345, 22), disc(0.315, 22), v, v + 0.022, u, z0 + h / 2)
            b.extrude("dark", disc(0.105, 16), v + 0.012, v + 0.035, u, z0 + h / 2)
        else:
            for s in (-0.20, 0.20):
                b.extrude("dark2", disc(0.145, 16), v, v + 0.012, u + s, z0 + h / 2)
                b.extrude("steel", disc(0.050, 12), v + 0.012, v + 0.025, u + s, z0 + h / 2)


def band(b, mats, r, lit):
    """Six people under palm thatch: drums, bass, guitar, keys, hand drums, and a voice."""
    px, y = STAGE
    x = at(px, y)
    z, turn = g(x, y) + 0.02, look_at_viewer(x, y)
    spots = []
    with b.push(x, -y, z, turn):
        W, D = 2.95, 1.75
        b.box("plank", -W, W, -D, D, 0.10, 0.34)
        for k in range(30):
            a = -W + 2 * W * k / 30
            b.box("plank" if k % 2 else "deck", a + 0.01, a + 2 * W / 30 - 0.01, -D, D + 0.02, 0.34, 0.365)
        for k in range(18):                                                      # painted front
            a = -W + 2 * W * k / 18
            b.box(("p_red", "p_yellow", "p_green")[k % 3], a + 0.01, a + 2 * W / 18 - 0.01, D + 0.02, D + 0.05, 0.03, 0.335)
        for u in (-W + 0.12, W - 0.12):
            for v in (-D + 0.12, D - 0.12):
                chain(b, "palmbark2", [(u, v, 0.0, 0.085), (u * 1.005, v, 1.4, 0.075), (u, v, 2.72, 0.070)], 9)
        thatch_roof(b, W + 0.45, D + 0.50, 2.66, 3.95, r)
        for s in (-1, 1):
            speaker(b, s * (W + 0.62), 0.9, 0.0, ("p_blue", "p_red", "p_yellow") if s < 0 else ("p_red", "p_blue", "p_green"))
        # cloth with a sun behind them
        b.box("s_teal", -1.75, 1.75, -D + 0.02, -D + 0.04, 0.75, 2.45)
        b.extrude("p_yellow", disc(0.44, 26), -D + 0.045, -D + 0.05, 0.0, 1.66)
        for k in range(16):
            a = 2 * math.pi * k / 16
            c, s, c2, s2 = math.cos(a - 0.10), math.sin(a - 0.10), math.cos(a + 0.10), math.sin(a + 0.10)
            L = 0.80 if k % 2 else 0.68
            b._add("p_yellow", [(0.50 * c, -D + 0.05, 1.66 + 0.50 * s), (0.50 * c2, -D + 0.05, 1.66 + 0.50 * s2), (L * math.cos(a), -D + 0.05, 1.66 + L * math.sin(a))], [(0, 1, 2), (2, 1, 0)])
        for u, w in ((-2.2, 0.8), (2.1, 0.8)):                                   # amplifiers
            b.box("black", u - w / 2, u + w / 2, -1.45, -1.05, 0.365, 1.05)
            b.box("dark2", u - w / 2 + 0.05, u + w / 2 - 0.05, -1.05, -1.04, 0.42, 0.90)
        # keys
        for s in (-0.34, 0.34):
            b.bar("iron", (1.70 + s, 0.55, 0.365), (1.70 - s, 0.55, 1.26), 0.03)
        b.box("dark", 1.14, 2.26, 0.38, 0.70, 1.26, 1.34)
        b.box("s_white", 1.18, 2.22, 0.56, 0.70, 1.34, 1.352)
        for k in range(18):
            if k % 7 not in (2, 6):
                b.box("dark", 1.22 + 0.057 * k, 1.25 + 0.057 * k, 0.56, 0.645, 1.352, 1.362)
        # hand drums
        for k, (u, h) in enumerate(((-2.36, 0.72), (-2.02, 0.80))):
            for (q0, r0), (q1, r1), m in (((0, 0.105), (0.33, 0.150), "p_red"), ((0.33, 0.150), (0.66, 0.155), "p_yellow"), ((0.66, 0.155), (1.0, 0.135), "p_green")):
                b.cyl(m, u, 0.62, 0.365 + q0 * h, 0.365 + q1 * h, r0, r1, 18)
            b.cyl("s_white", u, 0.62, 0.365 + h, 0.375 + h, 0.137, n=18)
            b.cyl("steel", u, 0.62, 0.345 + h, 0.367 + h, 0.143, n=18)
        drum_kit(b, 0.25, 0.75, 0.365, 0)
        put_ = lambda u, v, *a, **k: soul(b, u, -v, *a, z=0.365, **k)
        put_(0.25, -1.12, 0, r, "drums", sits=True, top="s_white", dreads=True, hat="tam", woman=False)
        put_(-2.18, 0.16, 8, r, "congas", top="s_yellow", dreads=True, hat="", woman=False)
        put_(-1.18, 0.35, 6, r, "guitar", top="s_red", dreads=True, hat="", woman=False, lean=3)
        put_(0.02, 1.15, -4, r, "sing", top="s_flowers", low="s_white", dreads=True, hat="", woman=True, lean=-4)
        put_(0.98, 0.95, -6, r, "sway", top="s_orange", low="s_white", dreads=False, hat="straw", woman=True, lean=5)
        put_(1.70, -0.02, -4, r, "keys", top="s_palms", dreads=False, hat="straw", woman=False)
        put_(2.52, 0.62, -12, r, "guitar", top="s_green", dreads=True, hat="tam", woman=False, lean=-3)
        b.bar("steel", (0.06, 1.42, 0.365), (0.06, 1.42, 1.80), 0.022)
        for u in (-1.8, 0, 1.8):
            spots.append(b.m @ Vector((u, -1.0, 2.55)))
            if lit:
                b.ball("bulb", u, 1.0, 2.55, 0.06, 1.1, 9)
    return spots


def jetty(b, r, lit):
    """Planks on posts out into the bay, at the end a thatched roof with benches."""
    (x0, y0), (x1, y1) = JETTY
    L, a = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(x1 - x0, y1 - y0))
    lamps = []
    with b.push(x0, -y0, 0, 0):
        b.m = b.m @ Matrix.Rotation(math.radians(90 - a), 4, "Z")                # local u runs out to sea
        zt = 0.36
        for k in range(int(L / 0.24)):
            b.box("deck" if r.random() < 0.6 else "plank", 0.24 * k, 0.24 * k + 0.215, -0.85 - r.uniform(0, 0.05), 0.85 + r.uniform(0, 0.05), zt - 0.04, zt)
        for v in (-0.62, 0.62):
            b.box("plank", 0, L, v - 0.06, v + 0.06, zt - 0.20, zt - 0.04)
        for k in range(int(L / 2.9) + 1):
            for v in (-0.92, 0.92):
                u = 0.3 + 2.9 * k
                tube(b, "palmbark2", (u, v, WATER - 1.2), (u, v, zt + (0.95 if k % 2 == 0 else 0.10)), 0.085, 0.075, 9)
            if k % 2 == 0 and k:
                lamps.append(b.m @ Vector((u, 0.92, zt + 1.15)))
                lamps.append(b.m @ Vector((u, -0.92, zt + 1.15)))
        for k in range(0, int(L / 2.9), 2):                                      # rope between the tall posts
            for v in (-0.92, 0.92):
                for j in range(8):
                    f = lambda t: (0.3 + 2.9 * (k + 2 * t), v, zt + 0.86 - 1.0 * t * (1 - t))
                    b.bar("rope", f(j / 8), f((j + 1) / 8), 0.035)
        with b.push(L + 1.9, 0, 0):
            b.box("deck", -2.1, 2.1, -2.1, 2.1, zt - 0.06, zt)
            for u in (-1.9, 1.9):
                for v in (-1.9, 1.9):
                    tube(b, "palmbark2", (u, v, WATER - 1.2), (u, v, zt + 2.35), 0.10, 0.085, 9)
            thatch_roof(b, 2.7, 2.7, zt + 2.25, zt + 3.9, r, 4)
            b.box("plank", -1.9, 1.9, 1.45, 1.85, zt + 0.38, zt + 0.44)
            b.box("p_blue", -1.9, -1.84, -1.8, 1.8, zt + 0.45, zt + 0.95)
            lamps.append(b.m @ Vector((0, 0, zt + 2.0)))
            if lit:
                b.ball("bulb", 0, 0, zt + 2.05, 0.16, 1.1, 10)
        for u, v, turn, does, pair in ((9.0, 0.25, -80, "", False), (9.2, -0.35, -95, "", False), (L + 1.5, 0.6, 20, "point", False), (L + 2.4, -0.4, 160, "hips", False)):
            p = b.m @ Vector((u, -v, 0))
            people.append((p.x, p.y, zt, turn, does))
    return lamps


people = []


def shade(b, x, y, r, s=1.0):
    """Sunshade of palm leaves with two loungers."""
    z = g(x, y)
    with b.push(x, -y, z):
        tube(b, "palmbark2", (0, 0, -0.1), (0, 0, 2.3 * s), 0.05, 0.045, 8)
        b.cyl("thatch", 0, 0, 1.78 * s, 2.45 * s, 1.28 * s, 0.05, 22)
        for i in range(60):
            a = 2 * math.pi * i / 60
            q = 1.25 * s
            b.bar("thatch2" if i % 3 else "thatch", (q * 0.9 * math.cos(a), q * 0.9 * math.sin(a), 1.86 * s), (q * 1.08 * math.cos(a), q * 1.08 * math.sin(a), (1.78 - r.uniform(0.08, 0.20)) * s), 0.035)


def lounger(b, x, y, turn, m, z=None):
    with b.push(x, -y, g(x, y) if z is None else z, turn):
        for u in (-0.28, 0.28):
            b.bar("s_white", (u, 0.9, 0.30), (u, -0.35, 0.30), 0.045)
            b.bar("s_white", (u, -0.35, 0.30), (u, -0.95, 0.74), 0.045)
            for v in (0.75, -0.30):
                b.bar("s_white", (u, v, 0.30), (u, v, 0.0), 0.04)
        b._add(m, [(-0.27, 0.9, 0.335), (0.27, 0.9, 0.335), (0.27, -0.35, 0.335), (-0.27, -0.35, 0.335), (0.27, -0.95, 0.775), (-0.27, -0.95, 0.775)], [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)])


def cottage(b, x, y, turn, w, paint, trim, lit, floors=1, z=None):
    """Low wooden house with a veranda, carved boards along the gable."""
    d, h = 4.6, 2.7
    with b.push(x, -y, (g(x, y) if z is None else z) + 0.35, turn):
        b.box("plank", -w - 0.2, w + 0.2, -d, 1.9, -0.6, 0.0)
        for f in range(floors):
            z0 = f * (h + 0.15)
            n = 11
            for k in range(n):
                b.box(paint if k % 2 else paint + "2", -w, w, -d, 0.01 * (k % 2), z0 + h * k / n, z0 + h * (k + 1) / n - 0.02)
            for u in (-w * 0.62, w * 0.62):
                b.box("lamplight" if lit else "glass", u - 0.45, u + 0.45, 0, 0.03, z0 + 0.85, z0 + 2.05)
                b.frame(trim, [(u - 0.55, z0 + 0.75), (u + 0.55, z0 + 0.75), (u + 0.55, z0 + 2.15), (u - 0.55, z0 + 2.15)], [(u - 0.45, z0 + 0.85), (u + 0.45, z0 + 0.85), (u + 0.45, z0 + 2.05), (u - 0.45, z0 + 2.05)], 0, 0.07)
                for s in (-1, 1):
                    b.box(trim, u + s * 0.80 - 0.22, u + s * 0.80 + 0.22, 0.02, 0.07, z0 + 0.80, z0 + 2.10)
            b.box(trim, -0.48, 0.48, 0, 0.05, z0, z0 + 2.1)
            for u in np.linspace(-w, w, 5):                                      # veranda
                b.box(trim, u - 0.06, u + 0.06, 1.6, 1.72, z0, z0 + h)
            b.box(trim, -w, w, 1.62, 1.70, z0 + 0.84, z0 + 0.92)
            for k in range(int(w * 9)):
                u = -w + (2 * w) * k / int(w * 9)
                b.box(trim, u - 0.02, u + 0.02, 1.64, 1.68, z0 + 0.1, z0 + 0.86)
            if f:
                b.box("plank", -w - 0.1, w + 0.1, -0.1, 1.8, z0 - 0.15, z0)
        H = floors * (h + 0.15)
        for s in (-1, 1):                                                        # gable towards us
            b._add("roof_r" if paint != "h_pink" else "roof_g", [(s * (w + 0.45), 2.1, H - 0.15), (0, 2.1, H + 1.75), (0, -d - 0.3, H + 1.75), (s * (w + 0.45), -d - 0.3, H - 0.15)], [(0, 1, 2, 3), (3, 2, 1, 0)])
            n = 14
            for k in range(n):                                                   # fretwork
                t = (k + 0.5) / n
                b.ball(trim, s * (w + 0.45) * t, 2.12, H + 1.75 - 1.90 * t - 0.10, 0.10, 1, 7)
            b.bar(trim, (s * (w + 0.45), 2.12, H - 0.15), (0, 2.12, H + 1.75), 0.14)
        b._add(paint, [(-w, 0.0, H), (w, 0.0, H), (0, 0.0, H + 1.6)], [(0, 1, 2), (2, 1, 0)])


# ---------------------------------------------------------------------------
# on the water
# ---------------------------------------------------------------------------
def catamaran(b, x, y, turn, r, lit):
    """Two hulls, a net between them, a big sail with a rising sun; a party on board."""
    with b.push(x, -y, WATER, turn):
        for v in (-2.5, 2.5):
            n, rows = 16, []
            for i in range(n + 1):
                t = i / n
                w = 0.62 * math.sin(math.pi * min(1, 0.16 + 0.80 * t)) ** 0.6 * (1 if t < 0.6 else max(0.03, 1 - ((t - 0.6) / 0.4) ** 2.4))
                rows.append((-6.5 + 13.5 * t, w, 0.35 * max(0, t - 0.5) ** 1.5))
            V = []
            for u, w, up in rows:
                V += [(u, v - w, 1.25 + up), (u, v - w * 0.7, 0.0), (u, v, -0.35), (u, v + w * 0.7, 0.0), (u, v + w, 1.25 + up)]
            F = [(5 * i + k, 5 * i + 5 + k, 5 * i + 6 + k, 5 * i + 1 + k) for i in range(n) for k in range(4)]
            b._add("s_white", V, F, True)
            b._add("deck", [p for i in range(n + 1) for p in (V[5 * i], V[5 * i + 4])], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
            for u0, u1 in ((-6.3, 5.0),):
                b.box("s_teal", u0, u1, v + 0.50 if v > 0 else v - 0.56, v + 0.56 if v > 0 else v - 0.50, 0.66, 0.86)
        b.box("s_white", -5.6, 1.6, -2.4, 2.4, 1.05, 1.28)
        b.box("s_white", -4.0, 0.2, -1.7, 1.7, 1.28, 2.55)                        # cabin
        b.box("lamplight" if lit else "glass", -3.8, 0.0, 1.70, 1.74, 1.75, 2.35)
        b.box("s_white", -5.2, 1.0, -2.1, 2.1, 2.55, 2.68)
        for k in range(9):
            b.bar("rope", (1.7 + 0.5 * k, -2.3, 1.22), (1.7 + 0.5 * k, 2.3, 1.22), 0.05)
        b.bar("s_white", (6.0, -2.5, 1.40), (6.0, 2.5, 1.40), 0.16)
        tube(b, "steel", (0.6, 0, 1.2), (0.4, 0, 16.2), 0.12, 0.08, 9)
        tube(b, "steel", (0.5, 0.0, 3.3), (-6.0, 0.9, 3.5), 0.09, 0.07, 8)
        b.bar("rope", (6.2, 0, 1.5), (0.45, 0, 15.6), 0.05)
        for s in (-1, 1):
            b.bar("rope", (-0.6, s * 2.5, 1.3), (0.45, 0, 15.2), 0.04)

        def sail(a, c, d, belly, paint):
            n = 30
            P = {}
            for j in range(n + 1):
                for i in range(n + 1):
                    p = Vector(a).lerp(Vector(c), i / n).lerp(Vector(d), j / n)
                    P[i, j] = (p.x, p.y + belly * math.sin(math.pi * i / n) * (1 - j / n), p.z)
            for j in range(n):
                for i in range(n):
                    q = [P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]]
                    b._add(paint((q[0][0] + q[2][0]) / 2, (q[0][2] + q[2][2]) / 2), q, [(0, 1, 2, 3)], True)

        def sun(u, z):
            q = math.hypot(u + 2.1, z - 5.4)
            a = math.atan2(z - 5.4, u + 2.1)
            return "s_orange" if q < 1.05 else ("s_yellow" if q < 2.6 and math.sin(a * 12) > 0.1 and q > 1.25 else "s_teal" if z < 4.3 else "sailcloth")
        sail((0.35, 0, 3.5), (-5.9, 0.9, 3.7), (0.35, 0, 15.9), 0.9, sun)
        sail((6.1, 0, 1.6), (0.9, 1.3, 2.7), (0.5, 0, 14.6), 0.9, lambda u, z: "s_red" if z < 4.0 else "s_yellow" if z < 5.4 else "sailcloth")
        for k in range(13):
            u, v = -5.3 + 0.9 * (k % 7) if k < 7 else 1.9 + 0.55 * (k - 7), (2.1 if k % 2 else 1.5) if k < 7 else r.uniform(-1.6, 2.0)
            soul(b, u, -v, r.uniform(-60, 60), r, r.choice(("cheer", "dance", "drink", "sway")), z=1.28 if k < 7 else 1.24, guest=k % 2 == 0)
        spots = [b.m @ Vector((u, -2.3, 3.0)) for u in (-4.5, -1.5)]
        if lit:
            for (u0, z0), (u1, z1) in (((6.1, 1.9), (0.45, 15.8)), ((0.45, 15.8), (-6.0, 3.8))):
                for k in range(19):
                    b.ball("bulb", u0 + (u1 - u0) * k / 18, 0.1, z0 + (z1 - z0) * k / 18, 0.085, 1, 6)
    return spots


def glass_boat(b, x, y, turn, r, lit):
    """Flat boat with a glass floor and a canopy, for looking at the reef."""
    with b.push(x, -y, WATER, turn):
        b.extrude("p_blue", [(-4.6, 0.75), (-4.3, -0.15), (3.6, -0.15), (4.9, 0.95)], -1.45, 1.45)
        b.extrude("s_white", [(-4.65, 0.88), (-4.6, 0.72), (4.85, 0.90), (5.05, 1.08)], -1.5, 1.5)
        b.extrude("p_yellow", [(-4.5, 0.48), (-4.45, 0.34), (4.2, 0.42), (4.4, 0.56)], -1.47, 1.47)
        for u in (-3.9, -1.3, 1.3, 3.2):
            for v in (-1.35, 1.35):
                b.bar("steel", (u, v, 0.8), (u, v, 2.65), 0.05)
        b.box("s_white", -4.2, 3.5, -1.6, 1.6, 2.65, 2.74)
        for k in range(16):
            b._add(("p_red", "s_white")[k % 2], [(-4.2 + 0.481 * k, 1.61, 2.70), (-4.2 + 0.481 * (k + 1), 1.61, 2.70), (-4.2 + 0.481 * (k + 0.5), 1.61, 2.42)], [(0, 1, 2), (2, 1, 0)])
        for k in range(7):
            soul(b, -3.3 + 0.95 * k, -0.9, r.uniform(-30, 30), r, r.choice(("rest", "point", "hips")), z=0.62, sits=True, guest=k % 2 == 0)
        b.box("steel", -4.95, -4.6, -0.25, 0.25, 0.3, 1.25)
        writing(b, bpy_mats, "CORAL PEARL", 0.42, 0.2, 1.48, 0.50, "letters")


bpy_mats = None


def canoe(b, x, y, turn, a, c, man=None, r=None):
    """Slender fishing boat on the water."""
    with b.push(x, -y, WATER + 0.04, turn):
        n, rows = 16, []
        for i in range(n + 1):
            t = i / n
            rows.append((-3.0 + 6.0 * t, 0.62 * math.sin(math.pi * (0.08 + 0.86 * t)) ** 0.7, 0.34 * (2 * t - 1) ** 2))
        for lo, hi, k0, k1, m in ((-0.1, 0.30, 0.5, 0.9, a), (0.30, 0.52, 0.9, 1.0, c)):
            for s in (-1, 1):
                V = []
                for u, w, up in rows:
                    V += [(u, s * w * k0, lo + up), (u, s * w * k1, hi + up)]
                F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
                b._add(m, V, F + [q[::-1] for q in F], True)
        b._add("plank", [(u, s * w * 0.88, 0.22 + up) for u, w, up in rows for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
        if man:
            soul(b, -1.2, 0, 70, r, "drums" if man == "row" else man, z=0.24, woman=False, hat="straw")
            if man != "row":
                b.bar("bamboo", (-0.9, 0.35, 1.3), (2.6, 0.6, 2.7), 0.03)


def swimmer(b, x, y, r):
    skin = r.choice(("skin1", "skin2", "skin3", "skin4", "skin4"))
    b.ball(skin, x, -y, WATER + 0.16, 0.105, 1.2, 10)
    b.ball(r.choice(("hair1", "hair1", "hair3", "s_red")), x, -y - 0.02, WATER + 0.21, 0.112, 1.0, 10)
    b.ball(skin, x, -y, WATER - 0.05, 0.22, 0.5, 10)
    if r.random() < 0.4:
        for s in (-1, 1):
            tube(b, skin, (x + s * 0.18, -y, WATER), (x + s * 0.36, -y + 0.05, WATER + 0.42), 0.040, 0.032)


def ring(b, x, y, a, c, R=0.48):
    """Swimming ring."""
    n, m = 20, 8
    V = [(x + (R + 0.15 * math.cos(2 * math.pi * j / m)) * math.cos(2 * math.pi * i / n), -y + (R + 0.15 * math.cos(2 * math.pi * j / m)) * math.sin(2 * math.pi * i / n), WATER + 0.08 + 0.15 * math.sin(2 * math.pi * j / m)) for i in range(n) for j in range(m)]
    for i in range(n):
        b._add(a if i // 2 % 2 else c, [V[(i % n) * m + j] for j in range(m)] + [V[((i + 1) % n) * m + j] for j in range(m)], [(j, (j + 1) % m, (j + 1) % m + m, j + m) for j in range(m)] + [(j + m, (j + 1) % m + m, (j + 1) % m, j) for j in range(m)], True)


def pelican(b, x, y, z, turn, s=1.0):
    """Brown pelican, dozing on a post."""
    with b.push(x, -y, z, turn):
        b.m = b.m @ Matrix.Scale(s, 4)
        chain(b, "pel1", [(-0.20, 0, 0.24, 0.09), (-0.05, 0, 0.27, 0.145), (0.10, 0, 0.34, 0.11)], 12)
        chain(b, "pel1", [(-0.28, 0, 0.20, 0.06), (-0.42, 0, 0.16, 0.03)], 8)
        for v in (-0.11, 0.11):
            chain(b, "pel2", [(0.05, v, 0.32, 0.07), (-0.18, v * 1.1, 0.25, 0.07), (-0.36, v * 0.7, 0.18, 0.03)], 9)
            b.bar("dark", (0.0, v * 0.5, 0.16), (0.02, v * 0.5, 0), 0.025)
        chain(b, "s_white", [(0.14, 0, 0.38, 0.060), (0.17, 0, 0.52, 0.042), (0.10, 0, 0.64, 0.045), (0.16, 0, 0.72, 0.062)], 10)
        b.ball("s_yellow", 0.15, 0, 0.765, 0.040, 0.8, 9)
        chain(b, "pel3", [(0.21, 0, 0.71, 0.032), (0.36, 0, 0.56, 0.028), (0.48, 0, 0.42, 0.010)], 8)
        chain(b, "pel2", [(0.19, 0, 0.66, 0.035), (0.30, 0, 0.55, 0.040), (0.42, 0, 0.44, 0.012)], 8)
        for v in (-0.050, 0.050):
            b.ball("dark", 0.185, v, 0.735, 0.011, 1, 6)


def crab(b, x, y, turn, s=1.0):
    with b.push(x, -y, g(x, y), turn):
        b.ball("crab", 0, 0, 0.055 * s, 0.085 * s, 0.55, 12)
        for v in (-1, 1):
            b.ball("s_white", v * 0.03 * s, 0.055 * s, 0.13 * s, 0.014 * s, 1, 7)
            b.ball("dark", v * 0.03 * s, 0.065 * s, 0.132 * s, 0.008 * s, 1, 6)
            b.bar("crab", (v * 0.03 * s, 0.05 * s, 0.09 * s), (v * 0.03 * s, 0.055 * s, 0.125 * s), 0.008 * s)
            chain(b, "crab", [(v * 0.08 * s, 0.05 * s, 0.05 * s, 0.018 * s), (v * 0.15 * s, 0.09 * s, 0.07 * s, 0.016 * s), (v * 0.13 * s, 0.15 * s, 0.09 * s, 0.032 * s)], 7)
            for k in range(4):
                u = -0.05 + 0.032 * k
                chain(b, "crab", [(v * 0.07 * s, u * s, 0.05 * s, 0.010 * s), (v * 0.145 * s, (u - 0.01) * s, 0.075 * s, 0.009 * s), (v * 0.185 * s, (u - 0.02) * s, 0.0, 0.005 * s)], 5)


def shells(b, r):
    for px, y in ((664, 4.9), (1204, 7.6), (1490, 5.2), (330, 7.2), (870, 9.0), (1760, 7.0), (90, 5.6), (2100, 6.2)):
        x = at(px, y)
        z = g(x, y)
        k = r.randrange(3)
        if k == 0:                                                               # starfish
            for j in range(5):
                a = 2 * math.pi * j / 5 + px
                chain(b, "s_orange", [(x, -y, z + 0.012, 0.022), (x + 0.085 * math.cos(a), -y + 0.085 * math.sin(a), z + 0.008, 0.008)], 7)
        elif k == 1:                                                             # conch
            chain(b, "shell", [(x - 0.07, -y, z + 0.02, 0.014), (x - 0.03, -y, z + 0.035, 0.036), (x + 0.025, -y + 0.01, z + 0.045, 0.050), (x + 0.085, -y + 0.01, z + 0.03, 0.020)], 9)
            b.ball("s_pink", x + 0.03, -y + 0.04, z + 0.035, 0.030, 0.8, 8)
        else:
            b.ball("s_white", x, -y, z + 0.004, 0.036, 0.5, 9)


def fire(b, x, y, lit, s=1.0):
    r = random.Random(1)
    z = g(x, y)
    with b.push(x, -y, z):
        for k in range(11):
            a = 2 * math.pi * k / 11
            b.ball("cliffs", 0.52 * s * math.cos(a), 0.52 * s * math.sin(a), 0.05, 0.11 * s, 0.75, 8)
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.3
            b.bar("bark" if not lit else "dim", (0.40 * s * math.cos(a), 0.40 * s * math.sin(a), 0.05), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.62 * s), 0.085 * s)
        if lit:
            b.cyl("coals", 0, 0, 0.0, 0.05, 0.36 * s, 0.30 * s, 14)
            for _ in range(17):
                a, q = r.uniform(0, 6.28), r.uniform(0.02, 0.25) * s
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 0.10, 0.10 + r.uniform(0.60, 1.30) * s * (1.2 - 2.2 * q / s), 0.13 * s, 0.0, 7)
            for k in range(7):                                                   # hotter inside, seen in front
                b.cyl("flame2", 0.045 * (k - 3) * s, 0.26 * s, 0.08, 0.08 + (0.28, 0.44, 0.38, 0.62, 0.40, 0.48, 0.26)[k] * s, 0.060 * s, 0.0, 7)
    return Vector((x, y, z + 0.75))


def torch(b, x, y, lit):
    z = g(x, y)
    tube(b, "bamboo", (x, -y, z - 0.1), (x, -y, z + 1.62), 0.030, 0.034, 8)
    b.cyl("plank", x, -y, z + 1.60, z + 1.80, 0.055, 0.080, 10)
    if lit:
        for k in range(3):
            b.cyl("flame", x + 0.02 * (k - 1), -y, z + 1.78, z + 2.04 + 0.08 * (k % 2), 0.058, 0.0, 7)
        b.cyl("flame2", x, -y + 0.055, z + 1.78, z + 1.96, 0.032, 0.0, 7)
    return Vector((x, y, z + 1.95))


# ---------------------------------------------------------------------------
def life(b, mats, time):
    lit = time != "day"
    party = time == "night"
    r = random.Random({"day": 5, "evening": 19, "night": 43}[time])
    out = {}
    x, y = at(*HUT), HUT[1]
    out["hut"] = hut(b, mats, x, y, r, lit)
    x, y = at(*GRILL), GRILL[1]
    out["grill"] = grill(b, x, y, r, lit)
    soul(b, x + 0.98, y + 0.10, look_at_viewer(x, y) + 62, r, "tongs", top="s_teal", low="khaki", woman=False, dreads=True, hat="", skin="skin4")
    out["stall"] = stall(b, mats, at(*STALL), STALL[1], r, lit)
    cloths(b, at(2150, 11.4), 11.4, at(2420, 12.6), 12.6, ("s_palms", "s_flowers", "s_sun", "s_teal"))
    out["band"] = band(b, mats, r, lit)
    people.clear()
    out["jetty"] = jetty(b, r, lit)
    for px, py, z, turn, does in people:
        soul(b, px, py, turn, r, does, z=z, guest=r.random() < 0.5)
    (x0, y0), (x1, y1) = JETTY
    t = 0.3 / math.hypot(x1 - x0, y1 - y0)
    pelican(b, x0 + 0.95, y0 + 6.1, 1.31, 150, 0.95)
    # drawn up on the sand
    for px, y, turn, a, c in ((1306, 16.4, 16, "p_blue", "p_yellow"),):
        painted_boat(b, at(px, y), y, turn, a, c, "")
    dog(b, at(1118, 11.0), 11.0, 196, g(at(1118, 11.0), 11.0))
    crab(b, at(520, 6.6), 6.6, 24, 0.85)
    crab(b, at(1388, 8.2), 8.2, -30, 0.8)
    shells(b, r)
    for px, y, turn in ((742, 13.5, 30), (1046, 14.6, 200), (1075, 14.9, 170)):
        if not party:
            gull(b, at(px, y), y, g(at(px, y), y), turn, 0.95)
    # houses behind the palms
    for px, y, turn, w, m, trim, f in ((2075, 29, -34, 3.4, "h_pink", "s_white", 1), (1846, 36, -26, 3.6, "h_blue", "s_white", 2), (1632, 50, -20, 3.4, "h_yellow", "s_white", 1), (1552, 74, -16, 3.8, "h_mint", "s_white", 2), (1500, 108, -12, 4.0, "h_pink", "s_white", 1),
                                       (1462, 160, -10, 4.2, "h_yellow", "s_white", 2), (1432, 232, -8, 4.5, "h_blue", "s_white", 1), (2330, 23, -42, 3.0, "h_yellow", "s_white", 1)):
        x = at(px, y)
        cottage(b, x, y, turn, w, m, trim, lit, f)
    # sunshades and loungers
    shades = [(1420, 29.0), (1452, 40.0), (1420, 56.0), (1398, 78.0), (1408, 100.0), (1380, 135.0), (1376, 175.0), (1362, 225.0), (1356, 290.0), (1526, 24.0), (-150, 14.6), (-292, 15.6)]
    for px, y in shades:
        x = at(px, y)
        shade(b, x, y, r)
        if y < 110:
            for s in (-1, 1):
                t = look_at_viewer(x, y) + 180 + r.uniform(-16, 16)
                lounger(b, x + s * 0.75, y - 0.3, t, r.choice(("s_red", "s_teal", "s_yellow", "s_blue", "s_white")))
    if not party:
        x, y = at(806, 13.1), 13.1                                                # two loungers that look out to sea
        for k, m in ((-0.62, "s_teal"), (0.62, "s_yellow")):
            lounger(b, x + k, y + 0.05 * k, 184 + 10 * k, m)
        z = g(x, y)
        b.cyl("plank", x, -y + 0.1, z, z + 0.36, 0.20, 0.22, 14)
        b.ball("coconut", x - 0.05, -y + 0.1, z + 0.45, 0.09, 1.1, 12)
        b.bar("s_red", (x - 0.05, -y + 0.1, z + 0.52), (x - 0.01, -y + 0.16, z + 0.70), 0.012)
        b.ball("coconut2", x + 0.11, -y + 0.16, z + 0.44, 0.08, 1.1, 12)
    # people on the sand
    near = [(28, 11.2, 1), (-96, 11.2, 2), (-250, 11.5, 2), (2160, 10.6, 2), (1490, 14.0, 2), (1712, 12.9, 1)]
    if party:
        near += [(1420, 14.4, 3), (1600, 14.8, 3), (1262, 13.4, 2), (760, 14.8, 2), (1760, 14.4, 2), (1120, 15.6, 2)]
    for px, y, n in near:
        back = 1380 < px < 1930                                                  # in front of the band: they look at it
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.66, 0.9), y + r.uniform(-0.3, 0.3)
            turn = look_at_viewer(x, d) + r.uniform(-30, 30) + (180 - 20 if back else 0)
            soul(b, x, d, turn, r, r.choice(("dance", "sway", "cheer", "dance")) if back or party else None, child=r.random() < 0.16, guest=r.random() < 0.35, lean=r.uniform(-6, 6) if back or party else 0)
    for i in range({"day": 46, "evening": 30, "night": 60}[time]):                # farther along the beach
        for _ in range(40):
            y = 22 + 210 * r.random() ** 2.0
            px = r.uniform(1330, 1660)
            x = at(px, y)
            off = float(beside(SHORE_, np.array([x]), np.array([y]))[0][0])
            if -14 < off < -0.8:
                break
        else:
            continue
        soul(b, x, y, r.uniform(0, 360), r, guest=r.random() < 0.5, child=r.random() < 0.2)
    # a couple walking where the waves run out, children with a ball
    for px, y, t, d in ((1130, 16.6, 96, ""), (1172, 16.9, 92, "")):
        soul(b, at(px, y), y, t, r, d, guest=px > 1150, hat="straw" if px > 1150 else "")
    if time == "day":
        for px, y, t, d in ((1010, 15.6, 100, "kick"), (1056, 16.0, -80, "cheer")):
            soul(b, at(px, y), y, t, r, d, child=True)
        b.ball("s_white", at(1034, 15.3), -15.3, g(at(1034, 15.3), 15.3) + 0.5, 0.11, 1, 12)
    # on and in the water
    out["catamaran"] = catamaran(b, at(1236, 92), 92, 196, r, lit)
    if not party:
        glass_boat(b, at(868, 64), 64, 8, r, lit)
        canoe(b, at(1010, 41), 41, 14, "p_green", "p_yellow", "point", r)
    canoe(b, at(560, 30), 30, 155, "p_red", "s_white")
    canoe(b, at(1096, 27), 27, 22, "p_yellow", "p_blue")
    if time == "day":
        for px, y in ((700, 23), (742, 24.5), (770, 22), (905, 26), (980, 22.5), (1030, 24), (1240, 31), (1262, 30), (468, 24), (420, 27), (1290, 48), (1275, 56)):
            swimmer(b, at(px, y), y, r)
        ring(b, at(845, 23.5), 23.5, "s_red", "s_white")
        ring(b, at(1215, 36), 36, "s_yellow", "s_teal")
    top = cliffs(mats)
    k = min(range(len(top)), key=lambda i: abs(960 + 1100 * top[i][0] / top[i][1] - 496))
    out["light"] = lighthouse(b, *top[k], lit)
    islet(b, mats, 1242, 640)
    # fire and light
    out["flames"] = []
    if party:
        x, y = at(*FIRE), FIRE[1]
        out["fire"] = fire(b, x, y, True, 1.1)
        for k, (dx, dy) in enumerate(((-1.55, 0.35), (-0.95, 1.25), (0.35, 1.50), (1.35, 0.90), (1.75, 0.05))):
            u, v = x + dx, y + dy
            z = g(u, v)
            t = -math.degrees(math.atan2(dx, dy))
            with b.push(u, -v, z, t):
                tube(b, "bark", (-0.45, -0.05, 0.20), (0.45, -0.05, 0.20), 0.20, 0.19, 12)
            soul(b, u, v, t, r, ("congas", "drink", "rest", "cheer", "drink")[k], sits=True, z=z, dreads=k % 2 == 0)
            if k == 0:
                b.cyl("p_red", u + 0.40, -v + 0.18, z, z + 0.52, 0.13, 0.16, 16)
                b.cyl("s_white", u + 0.40, -v + 0.18, z + 0.52, z + 0.53, 0.157, n=16)
    if lit:
        for px, y in ((470, 13.6), (760, 13.8), (1330, 12.2), (1462, 13.4), (1985, 14.5), (30, 10.6), (-190, 11.2), (2220, 11.2)):
            out["flames"].append(torch(b, at(px, y), y, True))
        string_lights(b, [(at(262, 15.8) + 0.6, -15.8, 4.3), (at(470, 14.4), -14.4, 2.9)], True, 0.42, 0.5)
        p0, p1, p2 = (at(1340, 12.8) - 0.35, -12.6, 4.2), (at(1560, 14.5), -14.5, 3.5), (at(1930, 15.6), -15.6, 4.6)
        string_lights(b, [p0, p1, p2], True, 0.42, 0.5)
        string_lights(b, [p2, (at(2140, 15.0), -15.0, 4.2), (at(2330, 12.5), -12.5, 3.6)], True, 0.42, 0.4)
        tube(b, "bamboo", (at(470, 14.4), -14.4, g(at(470, 14.4), 14.4)), (at(470, 14.4), -14.4, 2.95), 0.035, n=8)
        for p in out["jetty"][:-1]:
            b.ball("bulb", p.x, -p.y, p.z, 0.085, 1.1, 9)
    return out


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def sea_colour(m, time):
    """Clear over the sand, turquoise far out, dark over the reef, deep blue at the horizon."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    sand_, near, mid, far, reef = {
        "day": ((0.560, 0.640, 0.520), (0.110, 0.560, 0.520), (0.010, 0.330, 0.400), (0.004, 0.095, 0.260), (0.014, 0.150, 0.190)),
        "evening": ((0.520, 0.380, 0.330), (0.300, 0.280, 0.320), (0.120, 0.150, 0.240), (0.070, 0.070, 0.170), (0.070, 0.080, 0.150)),
        "night": ((0.100, 0.130, 0.160), (0.026, 0.085, 0.120), (0.010, 0.036, 0.080), (0.006, 0.014, 0.048), (0.006, 0.020, 0.048))}[time]
    geo = N.new("ShaderNodeNewGeometry")

    def noise(scale, stretch, detail=4.0, rough=0.55):
        mp, n = N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value = stretch
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n.outputs["Fac"]
    off = M("ADD", number(N, L, "shore"), M("MULTIPLY", M("SUBTRACT", noise(0.05, (1, 1, 1)), 0.5), 14.0))
    water = ramp_node(N, L, M("POWER", M("DIVIDE", M("MAXIMUM", number(N, L, "shore"), 0.0), 520.0), 0.5), [(0.0, sand_), (0.085, tuple(0.45 * a + 0.55 * c for a, c in zip(sand_, near))), (0.17, near), (0.40, tuple(0.45 * a + 0.55 * c for a, c in zip(near, mid))), (0.62, mid), (1.0, far)])
    patch = ramp_node(N, L, noise(0.045, (0.55, 1.0, 1.0), 5.0), [(0.50, (0, 0, 0)), (0.60, (1, 1, 1))])
    where = M("MULTIPLY", M("SMOOTH_MIN", M("DIVIDE", M("MAXIMUM", M("SUBTRACT", off, 26.0), 0.0), 40.0), 1.0, 0.1), 0.62)
    mix0 = N.new("ShaderNodeMixRGB")
    L.new(M("MULTIPLY", patch, where), mix0.inputs[0])
    L.new(water, mix0.inputs[1])
    mix0.inputs[2].default_value = (*reef, 1)
    k = M("SUBTRACT", M("ADD", number(N, L, "foam"), M("MULTIPLY", noise(1.0, (2.2, 3.4, 1), 6.0, 0.62), 1.05)), 1.02)
    white = ramp_node(N, L, k, [(0.0, (0, 0, 0)), (0.12, (1, 1, 1))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(white, mix.inputs[0])
    L.new(mix0.outputs[0], mix.inputs[1])
    mix.inputs[2].default_value = {"day": (0.92, 0.95, 0.94, 1), "evening": (0.86, 0.74, 0.70, 1), "night": (0.50, 0.55, 0.64, 1)}[time]
    L.new(mix.outputs[0], bsdf.inputs["Base Color"])
    L.new(ramp_node(N, L, white, [(0.0, (0.09,) * 3), (1.0, (0.9,) * 3)]), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = {"day": 0.24, "evening": 0.5, "night": 0.5}[time]
    bump, bump2 = N.new("ShaderNodeBump"), N.new("ShaderNodeBump")               # cat's paws; calm water
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.20, 0.35
    L.new(noise(1.0, (0.55, 1.5, 1)), bump.inputs["Height"])
    bump2.inputs["Strength"].default_value, bump2.inputs["Distance"].default_value = 0.22, 0.06
    L.new(noise(1.0, (4.0, 9.0, 1)), bump2.inputs["Height"])
    L.new(bump.outputs["Normal"], bump2.inputs["Normal"])
    L.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])


def sand_wet(m, time):
    """Fine pale sand, dark and shining where the last wave has been."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    old = bsdf.inputs["Base Color"].links[0].from_socket
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    geo = N.new("ShaderNodeNewGeometry")
    n0 = N.new("ShaderNodeTexNoise")
    n0.inputs["Scale"].default_value = 0.6
    L.new(geo.outputs["Position"], n0.inputs["Vector"])
    edge = M("ADD", number(N, L, "shore"), M("MULTIPLY", M("SUBTRACT", n0.outputs["Fac"], 0.5), 1.2))
    wet = ramp_node(N, L, M("DIVIDE", M("ADD", edge, 4.0), 4.0), [(0.0, (1, 1, 1)), (0.40, (0.96, 0.95, 0.94)), (0.62, (0.70, 0.66, 0.62)), (1.0, (0.60, 0.57, 0.54))])
    weed = ramp_node(N, L, M("ABSOLUTE", M("ADD", edge, 2.65)), [(0.0, (1, 1, 1)), (0.10, (1, 1, 1)), (0.22, (0, 0, 0))])        # a broken line of seaweed
    n1 = N.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 5.0, 5.0
    L.new(geo.outputs["Position"], n1.inputs["Vector"])
    weed = M("MULTIPLY", weed, ramp_node(N, L, n1.outputs["Fac"], [(0.52, (0, 0, 0)), (0.60, (1, 1, 1))]))
    mul, mix = N.new("ShaderNodeMixRGB"), N.new("ShaderNodeMixRGB")
    mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(old, mul.inputs[1])
    L.new(wet, mul.inputs[2])
    L.new(M("MULTIPLY", weed, 0.7), mix.inputs[0])
    L.new(mul.outputs[0], mix.inputs[1])
    mix.inputs[2].default_value = (0.16, 0.10, 0.05, 1)
    L.new(mix.outputs[0], bsdf.inputs["Base Color"])
    L.new(ramp_node(N, L, M("DIVIDE", M("ADD", edge, 3.0), 3.0), [(0.0, (0.95,) * 3), (0.45, (0.55,) * 3), (0.80, (0.17,) * 3)]), bsdf.inputs["Roughness"])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 9.0, 5.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.40, 0.03
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def flowers(ground, petal, size=0.10, heart=(0.95, 0.75, 0.10)):
    """Cloth with big blossoms."""
    def extra(N, L, geo, col):
        v = N.new("ShaderNodeTexVoronoi")
        v.feature = "F1"
        v.inputs["Scale"].default_value, v.inputs["Randomness"].default_value = 1 / size, 0.6
        L.new(geo.outputs["Position"], v.inputs["Vector"])
        return ramp_node(N, L, v.outputs["Distance"], [(0.0, heart), (0.11, heart), (0.14, petal), (0.38, petal), (0.43, ground)])
    return extra


def overgrown(N, L, geo, col):
    """Green on top of the cliffs, bare rock on their face."""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.16, 6.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    k = math_node(N, L, "ADD", math_node(N, L, "ABSOLUTE", sep.outputs["Z"]), math_node(N, L, "MULTIPLY", math_node(N, L, "SUBTRACT", n.outputs["Fac"], 0.5), 1.0))
    mix = N.new("ShaderNodeMixRGB")
    L.new(ramp_node(N, L, k, [(0.52, (0, 0, 0)), (0.66, (1, 1, 1))]), mix.inputs[0])
    L.new(col, mix.inputs[1])
    mix.inputs[2].default_value = (0.060, 0.135, 0.040, 1)
    return mix.outputs[0]


def materials(time):
    lit = time != "day"
    air = {"day": ((0.62, 0.80, 0.94), 3800), "evening": ((0.92, 0.50, 0.38), 3600), "night": ((0.040, 0.060, 0.150), 1500)}[time]
    M = Materials(*air)
    M.make("sand", {"day": (0.690, 0.560, 0.385), "evening": (0.740, 0.610, 0.450), "night": (0.720, 0.620, 0.490)}[time], vary=0.09, scale=0.5, extra=both(patches(6.0, (0.92, 0.91, 0.89), (1.06, 1.06, 1.05), 4.0), patches(0.50, (0.92, 0.92, 0.92), (1.05, 1.05, 1.05), 4.0)))
    sand_wet(M["sand"], time)
    M.make("sea", (0.1, 0.1, 0.1), rough=0.1, vary=0.0)
    sea_colour(M["sea"], time)
    M.make("cliff", (0.420, 0.370, 0.300), vary=0.30, scale=0.25, streaks=0.35, extra=both(patches(9.0, (0.70, 0.70, 0.72), (1.25, 1.20, 1.12), 6.0, (1, 1, 2.4)), overgrown))
    M.make("cliffs", (0.440, 0.390, 0.320), vary=0.25, scale=3.0)
    for n, c in (("bush1", (0.050, 0.135, 0.035)), ("bush2", (0.080, 0.170, 0.040)), ("grape1", (0.085, 0.215, 0.060)), ("grape2", (0.130, 0.260, 0.070)), ("grape3", (0.215, 0.230, 0.070))):
        M.make(n, c, rough=0.5, vary=0.40, scale=1.2)
    M.make("bark", (0.300, 0.235, 0.180), vary=0.2, scale=4.0)
    M.make("white", (0.86, 0.85, 0.82), vary=0.05, scale=0.5, streaks=0.10)
    M.make("cream", (0.80, 0.71, 0.55), vary=0.08)
    M.make("stone_w", (0.80, 0.78, 0.74), vary=0.08)
    M.make("red", (0.62, 0.065, 0.045), vary=0.08)
    M.make("glass", (0.060, 0.120, 0.160), rough=0.12, vary=0.2)
    M.make("beam", (1.0, 0.95, 0.8), emit=(1.0, 0.92, 0.70), power=12.0)
    M.make("lamplight", (0.9, 0.7, 0.4), emit=(1.0, 0.68, 0.32), power=2.4)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.76, 0.42), power=9.0)
    M.make("flame", (0.02, 0.01, 0.005), emit=(1.0, 0.34, 0.04), power=2.4 if time == "evening" else 1.5)
    M.make("flame2", (0.02, 0.01, 0.005), emit=(1.0, 0.72, 0.22), power=4.0 if time == "evening" else 2.4)
    M.make("coals", (0.4, 0.1, 0.04), emit=(1.0, 0.26, 0.05), power=3.5)
    M.make("steel", (0.55, 0.57, 0.60), rough=0.4, vary=0.08)
    M.make("brass", (0.78, 0.56, 0.20), rough=0.3, vary=0.08)
    M.make("iron", (0.060, 0.060, 0.065), rough=0.5, vary=0.1)
    M.make("dark", (0.030, 0.030, 0.034), rough=0.5, vary=0.1)
    M.make("dim", (0.060, 0.045, 0.035), vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.090), rough=0.7, vary=0.1)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5)
    M.make("tin", (0.480, 0.500, 0.510), rough=0.45, vary=0.15, scale=1.5, streaks=0.20, extra=patches(0.8, (1.0, 1.0, 1.0), (1.05, 0.72, 0.50), 6.0, lo=0.52, hi=0.72))
    M.make("rust", (0.420, 0.200, 0.100), rough=0.8, vary=0.3, scale=2.0, streaks=0.25)
    M.make("drum", (0.090, 0.075, 0.070), rough=0.6, vary=0.3, scale=4.0)
    M.make("drum2", (0.150, 0.095, 0.070), rough=0.6, vary=0.4, scale=4.0)
    M.make("roast", (0.300, 0.110, 0.035), rough=0.4, vary=0.35, scale=12.0)
    M.make("plank", (0.360, 0.235, 0.135), vary=0.25, scale=2.5)
    M.make("deck", (0.460, 0.360, 0.255), vary=0.22, scale=2.5)
    M.make("wood2", (0.400, 0.190, 0.075), rough=0.4, vary=0.25, scale=5.0)
    M.make("bamboo", (0.66, 0.50, 0.24), rough=0.5, vary=0.2, scale=3.0)
    M.make("rope", (0.62, 0.52, 0.36), vary=0.1)
    M.make("net", (0.16, 0.30, 0.30), vary=0.3, scale=6.0)
    M.make("thatch", (0.400, 0.290, 0.155), vary=0.3, scale=6.0)
    M.make("thatch2", (0.560, 0.430, 0.240), vary=0.3, scale=6.0)
    # paint, weathered by sun and salt
    for n, c in (("p_yellow", (0.900, 0.620, 0.060)), ("p_green", (0.050, 0.380, 0.140)), ("p_red", (0.700, 0.075, 0.045)), ("p_blue", (0.035, 0.290, 0.560))):
        M.make(n, c, rough=0.6, vary=0.12, scale=2.5, extra=patches(0.35, (1.0, 1.0, 1.0), (1.30, 1.28, 1.25), 6.0, (1, 1, 2), lo=0.52, hi=0.70))
        M.make(n + "2", tuple(0.86 * v for v in c), rough=0.6, vary=0.14, scale=3.0, extra=patches(0.35, (1.0, 1.0, 1.0), (1.35, 1.32, 1.28), 6.0, (1, 1, 2), lo=0.50, hi=0.70))
    for n, c in (("h_pink", (0.800, 0.360, 0.360)), ("h_blue", (0.180, 0.480, 0.620)), ("h_yellow", (0.840, 0.640, 0.240)), ("h_mint", (0.300, 0.620, 0.480))):
        M.make(n, c, vary=0.08, scale=1.0)
        M.make(n + "2", tuple(0.90 * v for v in c), vary=0.08, scale=1.0)
    M.make("roof_r", (0.480, 0.130, 0.085), vary=0.15, scale=1.5, streaks=0.15)
    M.make("roof_g", (0.130, 0.300, 0.230), vary=0.15, scale=1.5, streaks=0.15)
    glow = lambda c: dict(emit=c if lit else None, power=0.45)
    M.make("letters", (0.96, 0.95, 0.90), rough=0.5, vary=0.0, **glow((0.96, 0.94, 0.88)))
    M.make("sunny", (1.0, 0.74, 0.14), rough=0.5, vary=0.0, **glow((1.0, 0.72, 0.14)))
    M.make("minty", (0.45, 0.90, 0.62), rough=0.5, vary=0.0, **glow((0.45, 0.90, 0.62)))
    M.make("palmbark", (0.42, 0.35, 0.27), vary=0.2, scale=4.0)
    M.make("palmbark2", (0.33, 0.27, 0.21), vary=0.2, scale=4.0)
    M.make("frond", (0.110, 0.265, 0.045), rough=0.42, vary=0.35, scale=1.6)
    M.make("frond2", (0.200, 0.320, 0.065), rough=0.45, vary=0.35, scale=1.6)
    M.make("frond3", (0.330, 0.260, 0.110), rough=0.6, vary=0.35, scale=1.6)
    M.make("coconut", (0.170, 0.360, 0.060), rough=0.4, vary=0.2, scale=4.0)
    M.make("coconut2", (0.420, 0.400, 0.090), rough=0.4, vary=0.2, scale=4.0)
    M.make("pine", (0.620, 0.370, 0.060), rough=0.5, vary=0.45, scale=30.0)
    M.make("caramel", (0.560, 0.290, 0.100), vary=0.12, scale=4.0)
    M.make("caramel2", (0.360, 0.170, 0.060), vary=0.12, scale=4.0)
    M.make("pel1", (0.300, 0.255, 0.220), vary=0.2, scale=9.0)
    M.make("pel2", (0.185, 0.145, 0.120), vary=0.2, scale=9.0)
    M.make("pel3", (0.520, 0.430, 0.330), vary=0.1)
    M.make("crab", (0.680, 0.230, 0.080), rough=0.4, vary=0.2, scale=20.0)
    M.make("shell", (0.800, 0.620, 0.480), rough=0.5, vary=0.15, scale=20.0)
    M.make("gull_grey", (0.42, 0.45, 0.49), vary=0.05)
    M.make("sailcloth", (0.88, 0.87, 0.84), vary=0.04)
    for n, c in (("skin1", (0.62, 0.39, 0.27)), ("skin5", (0.66, 0.43, 0.32)), ("skin2", (0.42, 0.235, 0.145)), ("skin3", (0.25, 0.130, 0.080)), ("skin4", (0.145, 0.074, 0.047)), ("skin6", (0.19, 0.098, 0.060)), ("hair1", (0.030, 0.022, 0.018)), ("hair2", (0.13, 0.065, 0.030)), ("hair3", (0.52, 0.34, 0.14)),
                 ("denim", (0.13, 0.21, 0.36)), ("khaki", (0.52, 0.42, 0.27)), ("straw", (0.80, 0.62, 0.32)), ("felt", (0.62, 0.45, 0.22)), ("s_red", (0.74, 0.055, 0.045)), ("s_blue", (0.05, 0.25, 0.70)), ("s_white", (0.88, 0.87, 0.84)),
                 ("s_yellow", (0.94, 0.66, 0.05)), ("s_teal", (0.03, 0.47, 0.45)), ("s_pink", (0.92, 0.27, 0.42)), ("s_green", (0.05, 0.40, 0.13)), ("s_navy", (0.035, 0.065, 0.20)), ("s_orange", (0.93, 0.33, 0.05)), ("s_violet", (0.33, 0.12, 0.52))):
        M.make(n, c, rough=0.75, vary=0.08, scale=3.0)
    M.make("s_palms", (0.05, 0.42, 0.52), vary=0.1, scale=3.0, extra=patches(0.07, (0.55, 0.9, 0.9), (6.0, 1.7, 0.9), 2.0, lo=0.50, hi=0.56))
    M.make("s_flowers", (0.5, 0.5, 0.5), vary=0.05, extra=flowers((0.030, 0.200, 0.400), (0.930, 0.900, 0.840), 0.105))
    M.make("s_sun", (0.5, 0.5, 0.5), vary=0.05, extra=flowers((0.930, 0.420, 0.050), (0.720, 0.060, 0.090), 0.17))
    return M


def lights(time, out):
    gold = (1.0, 0.66, 0.34)
    if time == "day":                                                            # the sun stands behind us, over the land
        heaven((0.74, 0.89, 1.0), (0.24, 0.52, 1.0), 0.72)
        s = light("sun", "SUN", (0, 0, 50), 4.3, (1.0, 0.93, 0.80), aim=(-0.46, 0.44, 49.20))
        s.data.angle = math.radians(0.6)
        return
    if time == "evening":                                                        # it sinks into the sea, before us
        heaven((1.0, 0.50, 0.30), (0.42, 0.32, 0.62), 0.78)
        s = light("sun", "SUN", (0, 0, 50), 3.6, (1.0, 0.47, 0.18), aim=(-0.136, -1.0, 49.905))
        s.data.angle = math.radians(1.6)
        s = light("back", "SUN", (0, 0, 50), 1.15, (1.0, 0.62, 0.50), aim=(0.25, 0.80, 49.45))                 # what the sky in the east sends back
        s.data.angle = math.radians(60)
        s.visible_glossy = False
        k = 0.50
    else:
        heaven((0.13, 0.17, 0.36), (0.04, 0.07, 0.24), 0.50)
        s = light("moon", "SUN", (0, 0, 50), 0.60, (0.60, 0.74, 1.0), aim=(-0.05, -1.0, 49.70))
        s.data.angle = math.radians(1.5)
        s = light("soft", "SUN", (0, 0, 50), 0.16, (0.55, 0.66, 1.0), aim=(0.3, 0.7, 49.3))
        s.data.angle = math.radians(60)
        s.visible_glossy = False
        k = 1.0
    hide = lambda o: setattr(o, "visible_glossy", False)
    p = out["hut"]
    hide(light("hut", "POINT", (p.x, p.y + 0.5, p.z - 0.05), k * 70, gold, 0.15))
    hide(light("hut2", "SPOT", (p.x + 0.4, p.y - 4.2, 3.2), k * 260, (1.0, 0.76, 0.50), 0.4, (p.x, p.y, 1.5), 62))
    p = out["grill"]
    hide(light("grill", "POINT", (p.x, p.y - 0.1, p.z + 0.12), k * 26, (1.0, 0.40, 0.12), 0.2))
    p = out["stall"]
    hide(light("stall", "POINT", (p.x, p.y - 0.5, p.z - 0.05), k * 55, gold, 0.15))
    for p in out["band"]:
        hide(light("band", "POINT", (p.x, p.y, p.z), k * 75, (1.0, 0.72, 0.42), 0.2))
    x, y = at(*STAGE), STAGE[1]
    hide(light("front", "SPOT", (x * 0.80, y - 5.6, 4.2), k * 640, (1.0, 0.76, 0.54), 0.5, (x, y, 1.3), 62))
    for p in out["jetty"]:
        hide(light("jetty", "POINT", (p.x, p.y, p.z + 0.1), k * 16, gold, 0.12))
    for p in out["flames"]:
        light("torch", "POINT", (p.x, p.y, p.z + 0.1), k * 34, (1.0, 0.50, 0.18), 0.12)
    if "fire" in out:
        p = out["fire"]
        light("fire", "POINT", (p.x, p.y, p.z + 0.15), 260, (1.0, 0.46, 0.14), 0.35)
    for p in out["catamaran"]:
        hide(light("cat", "POINT", p, k * 260, gold, 0.6))
    for px, y in ((1846, 31), (1632, 44), (1552, 66), (2075, 24), (1500, 98), (1440, 130), (1400, 200)):                # under the palms
        hide(light("houses", "POINT", (at(px, y) - 2, y, 4.0), k * (240 + 7 * y), gold, 1.0))
    for px in (-60, 1560, 2050):
        hide(light("palms", "SPOT", (at(px, 14.0), 14.0, 0.6), k * 420, (1.0, 0.80, 0.50), 0.4, (at(px, 15.5), 15.6, 8.5), 80))
    hide(light("leaning", "SPOT", (at(1330, 11.6), 11.6, 0.4), k * 420, (1.0, 0.78, 0.48), 0.4, (at(1180, 12.6), 12.6, 7.6), 70))
    hide(light("square", "SPOT", (0, 0.8, 11.0), 860 if time == "evening" else 620, (1.0, 0.82, 0.64), 2.2, (0, 7.8, 0), 112))


def main():
    global bpy_mats
    a = sys.argv[1:]
    time = a[0]
    lit = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = bpy_mats = materials(time)
    b = Builder()
    shores(mats, time)
    out = life(b, mats, time)
    b.finish(mats, "b_")
    big_palms(b, mats, time)
    greens(mats)
    lights(time, out)
    name = "negril_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" + opt.get("--tag", "") if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.12, "night": 0.62}[time])
    if "--part" not in opt:
        edge = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda p, near, low: [round(c) for c in canvas(p)] + [round(max(low, near / p.y))]
        glow = []
        if lit:
            glow = [dot(p, 460, 14.0) for p in out["flames"]] + [dot(p, 420, 9.0) for p in out["jetty"]] + [dot(Vector(out["light"]), 9000, 15.0)]
            glow += [dot(p, 420, 14.0) for p in out["band"]]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "edge": edge, "smoke": [round(c) for c in canvas(out["grill"])], "fire": [round(c) for c in canvas(out["fire"])] if "fire" in out else None}, f)
        if float(opt.get("--scale", 1)) == 1:
            surf_map(time, "negril")


if __name__ == "__main__":
    main()
