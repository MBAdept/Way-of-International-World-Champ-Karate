"""Backdrop for the matches in Rio de Janeiro: the promenade of Copacabana with
its waves of black and white stones, the beach below it, the surf and the open
sea. On the left the bay runs along its row of hotels to the rock of Leme, behind
it stands the Sugarloaf with its cable car. On the sand: parasols, a castle and
a toucan of sand, the painted boats of the fishermen, a game of footvolley; a
kiosk with green coconuts, and a samba band. Drawn together for the game, not
true to scale.

    /opt/bl/bin/python tools/stages/copacabana.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/copacabana_<time>.png (transparent where the sky is) and
copacabana_<time>_points.json (lamps, lower edge of the sky), and for the moving
surf assets/stages/copacabana_<tag|abend|nacht>_brandung.png: red = where the sea
and the wet sand can be seen, green = how far from the shore. paint.py adds the
sky and the brushwork.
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
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from bryggen import chain, hull, umbrella  # noqa: E402, F401
from dojo import put, ripples  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import head  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import gull, sailing_boat, sky_edge  # noqa: E402
import sydney  # noqa: E402

WATER = -6.2
sydney.WATER = WATER
# the line where the sea begins and the edge of the promenade, both from near right to far left
SHORE = [(190, 36), (130, 50), (85, 70), (45, 82), (10, 94), (-25, 110), (-62, 142), (-100, 190), (-170, 285), (-282, 490), (-366, 760), (-380, 1050), (-310, 1300), (-200, 1420)]
WALK = [(60, 5.0), (30, 9.0), (12, 10.7), (0, 11.2), (-8, 12.2), (-20, 16.5), (-62, 46), (-134, 125), (-219, 255), (-334, 480), (-426, 760), (-442, 1050), (-372, 1320)]
KIOSK = (150, 13.0)
BAND = (1672, 14.6)
CASTLE = (1238, 16.5)
# rocks and hills: middle (canvas column, distance), half axes, height, steepness, lean, seed
HILLS = {"sugarloaf": (905, 1720, 165, 150, 398, 0.44, 26, 3), "urca": (742, 1640, 190, 120, 205, 0.50, -10, 5), "leme": (640, 1440, 150, 100, 118, 0.55, 20, 8),
         "left1": (-60, 1650, 330, 160, 300, 0.75, 20, 11), "left2": (330, 1800, 260, 120, 232, 0.72, -20, 13), "left3": (-330, 1300, 260, 160, 260, 0.75, 0, 17),
         "isle1": (1300, 1480, 92, 60, 52, 0.62, 10, 21), "isle2": (1452, 1640, 60, 40, 24, 0.6, 0, 23), "head": (2230, 300, 105, 52, 26, 0.55, 6, 29)}
GREEN = {"sugarloaf": 0.30, "urca": 0.80, "leme": 0.66, "left1": 0.92, "left2": 0.86, "left3": 0.95, "isle1": 0.72, "isle2": 0.5, "head": 0.55}


# ---------------------------------------------------------------------------
# beach and sea
# ---------------------------------------------------------------------------
def smooth_line(pts, n=24):
    P = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-2]])


SHORE_, WALK_ = smooth_line(SHORE), smooth_line(WALK)


def beside(line, X, Y):
    """Distance from a line, positive on its right (towards the sea), and how far along it."""
    shape = np.shape(X)
    p = np.stack([np.ravel(X), np.ravel(Y)], 1).astype(float)
    a, d = line[:-1], np.diff(line, axis=0)
    l2 = (d ** 2).sum(1)
    run = np.r_[0, np.cumsum(np.sqrt(l2))]
    far, along = np.empty(len(p)), np.empty(len(p))
    for i in range(0, len(p), 4000):
        q = p[i:i + 4000, None, :] - a[None]
        t = np.clip((q * d).sum(2) / l2, 0, 1)
        e = q - t[..., None] * d
        k = (e ** 2).sum(2).argmin(1)
        j = np.arange(len(k))
        side = np.sign(q[j, k, 0] * d[k, 1] - q[j, k, 1] * d[k, 0])
        far[i:i + 4000] = np.sqrt((e[j, k] ** 2).sum(1)) * side
        along[i:i + 4000] = run[k] + t[j, k] * np.sqrt(l2[k])
    return far.reshape(shape), along.reshape(shape)


def sand(X, Y, off):
    """Height of the beach; off = distance from the sea, negative on land."""
    s = -off
    z = WATER + np.where(s > 0, np.minimum(3.5, 0.030 * s + 0.040 * np.maximum(0, s - 6)), 0.10 * s)
    u, v = (X - at(*CASTLE) + 0.9) / 4.6, (Y - CASTLE[1] + 0.3) / 3.4                    # heaped up where the sculptures stand
    z = z + (-0.55 - z) * np.clip(2.2 - 1.6 * np.sqrt(u * u + v * v), 0, 1)
    rough = 0.16 * (fbm(X, Y, 5.0, 3, 31) - 0.5) + 0.35 * (fbm(X, Y, 21.0, 3, 32) - 0.5)
    return z + rough * np.clip((s - 5) / 10, 0, 1) * np.clip((Y - 9) / 6, 0, 1)


def g(x, y):
    """Ground under a point of the beach or the promenade."""
    X, Y = np.array([float(x)]), np.array([float(y)])
    if beside(WALK_, X, Y)[0][0] < 0:
        return 0.0
    return float(sand(X, Y, beside(SHORE_, X, Y)[0])[0])


def sheet(name, mat, X, Y, Z, **more):
    """Grid of points as a mesh; more = numbers kept at every point for the material."""
    n, m = X.shape
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + m + 1, i + m], 1).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    for k, v in more.items():
        a = me.attributes.new(k, "FLOAT", "POINT")
        a.data.foreach_set("value", v.ravel().astype(np.float32))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def shores(mats, time):
    cols = np.arange(-380, 2640, 7.0)
    d = np.concatenate([np.geomspace(8.6, 60, 150), np.geomspace(60.6, 1500, 170)])
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, along = beside(SHORE_, X, D)
    walk = beside(WALK_, X, D)[0]
    sheet("beach", mats["sand"], X, D, np.where(walk < 0.3, -0.35, sand(X, D, off)), shore=off)
    # the sea: swell that rises towards the beach, breaks and runs out
    d = np.concatenate([np.geomspace(30, 150, 560), np.geomspace(150.8, 1990, 330)])
    cols = np.arange(-380, 2640, 6.0)
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, along = beside(SHORE_, X, D)
    z, foam = np.full(X.shape, WATER), np.zeros(X.shape)
    for k, (mid, h, w) in enumerate(((7.0, 0.42, 2.0), (21.0, 0.85, 2.6), (39.0, 0.95, 3.6), (60.0, 0.60, 4.6), (84.0, 0.42, 5.5), (112.0, 0.32, 6.5))):
        p = off - mid - 5.0 * (fbm(along, along * 0 + k, 46.0, 3, 50 + k) - 0.5) * 2
        size = h * (0.30 + 1.25 * fbm(along, along * 0 + 9 * k, 34.0, 2, 60 + k))
        z = z + size * np.where(p < 0, np.exp(-(p / (0.50 * w)) ** 2), np.exp(-(p / (1.5 * w)) ** 2))
        if k < 3:                                                    # the front breaks where it stands high
            strong = np.clip((size - 0.45 * h) / (0.45 * h), 0, 1) * (0.55, 0.75, 0.55)[k]      # the rest of it moves in the game
            foam = np.maximum(foam, strong * np.exp(-((p + 0.35 * w) / (0.75 * w)) ** 2))
            foam = np.maximum(foam, 0.52 * strong * np.clip(1 - p / (4.0 * w), 0, 1) * (p > -0.3 * w))     # lace on its back
    foam = np.maximum(foam, np.clip(1.15 - np.abs(off - 0.5) / 2.4, 0, 1))                                    # the last of it on the sand
    near = np.clip(off / 3.0, 0, 1)
    sheet("sea", mats["sea"], X, D, WATER + (z - WATER) * near + np.clip(-off * 0.02, -0.1, 0), shore=off, foam=foam)


def promenade(b):
    edge = [tuple(p) for p in WALK_[::3]]
    n = len(edge)
    inner = [(x - 9 - 0.075 * y, y - 6 - 0.02 * y) for x, y in edge]
    inner[0], inner[-1] = (80, -8), (edge[-1][0] - 90, edge[-1][1])
    for i, (x, y) in enumerate(inner):
        if y < 30:
            inner[i] = (x, -8.0)
    b._add("mosaic", [(x, -y, 0.0) for x, y in edge + inner], [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)])
    for (x0, y0), (x1, y1) in zip(edge, edge[1:]):
        b.bar("kerb", (x0, -y0, -0.02), (x1, -y1, -0.02), 0.26)
        b._add("kerb", [(x0, -y0, 0), (x1, -y1, 0), (x1, -y1, -1.2), (x0, -y0, -1.2)], [(0, 1, 2, 3), (3, 2, 1, 0)])


# ---------------------------------------------------------------------------
# rocks and hills
# ---------------------------------------------------------------------------
def dome(name, a, t):
    """Point of a hill: a = direction, t = 0 at the foot .. 1 at the top."""
    px, y, rx, ry, h, steep, lean, seed = HILLS[name]
    r = (1 - t ** (2.2 / steep * 0.62)) ** (0.62 if steep < 0.6 else 0.85)
    wob = fbm(np.cos(a) * 2.2 + seed, np.sin(a) * 2.2 + 2.6 * t, 1.0, 4, seed) - 0.5
    r = r * (1 + 0.34 * wob)
    z = WATER - 3 + (h + 3) * (t + 0.05 * wob * t * (1 - t) * 4)
    return at(px, y) + lean * t + rx * r * np.cos(a), y + ry * r * np.sin(a), z


def hills(mats, time):
    r = random.Random(7)

    def crown(rr):
        q, c = rr.uniform(0, 6.283), rr.uniform(-0.3, 1)
        s = math.sqrt(1 - c * c)
        out = (s * math.cos(q), s * math.sin(q), c)
        w = 5.0 * (0.86 + 0.14 * math.sin(3 * q) + rr.uniform(-0.12, 0.05))
        return (out[0] * w, out[1] * w, 2.6 + out[2] * w * 0.8), out
    trees = [leaves("jungle%d" % k, mats[m], 190, 1.35, crown, 30 + k) for k, m in enumerate(("jungle1", "jungle2", "jungle3"))]
    count = 0
    for name, (px, y, rx, ry, h, steep, lean, seed) in HILLS.items():
        A, T = np.meshgrid(np.linspace(0, 2 * np.pi, 145), np.concatenate([np.linspace(0, 0.9, 54), 1 - np.geomspace(0.095, 0.0005, 16)]))
        x, d, z = dome(name, A, T)
        x[:, -1], d[:, -1], z[:, -1] = x[:, 0], d[:, 0], z[:, 0]
        sheet(name, mats["rock"], x, d, z)
        # jungle where it is not too steep
        n = int({"sugarloaf": 1500, "urca": 2600, "leme": 1700, "left1": 3600, "left2": 2400, "left3": 2200, "isle1": 420, "isle2": 90, "head": 260}[name])
        q, t = np.array([r.uniform(math.pi, 2 * math.pi) for _ in range(n)]), np.array([r.random() for _ in range(n)])
        if name == "sugarloaf":                                      # only at its foot and on its head
            t = np.where(t < 0.72, 0.30 * (t / 0.72) ** 1.3, 0.93 + 0.066 * (t - 0.72) / 0.28)
        bare = fbm(np.cos(q) * 3 + seed, t * 5, 1.0, 3, seed + 2)
        x, d, z = dome(name, q, t)
        for i in range(n):
            if bare[i] > GREEN[name] * (0.55 + 0.30 * GREEN[name]) + 0.10 and name != "sugarloaf":
                continue
            s = r.uniform(0.7, 1.35) * (0.55 if name == "head" else 1.0) * (0.75 if name == "sugarloaf" and t[i] > 0.9 else 1)
            put(r.choice(trees), float(x[i]), float(d[i]), float(z[i]) - 1.5, s, r.uniform(0, 6.28), r.uniform(0.8, 1.2))
            count += 1
    print("jungle:", count)
    return trees


def cable_car(b, night):
    def top(name, du=0.0):
        px, y, rx, ry, h, steep, lean, seed = HILLS[name]
        return at(px, y) + lean + du, y, WATER + h
    (x0, y0, z0), (x1, y1, z1) = top("urca", 30), top("sugarloaf", -22)
    lamps = []
    for x, y, z, w in ((x0, y0, z0, 15), (x1, y1, z1, 13), (at(742, 1640) - 45, 1640, WATER + 190, 10)):
        b.box("stone_w", x - w, x + w, -y + 6, -y + 20, z - 14, z + 4)
        b.box("warm" if night else "glass", x - w + 1, x + w - 1, -y + 20, -y + 20.4, z - 3, z + 1.5)
        b.box("stone_w", x - w - 2, x + w + 2, -y + 4, -y + 22, z + 4, z + 5.6)
        lamps.append(Vector((x, y - 20, z)))
    wire = lambda t: (x0 + (x1 - x0) * t, -(y0 + (y1 - y0) * t) + 14, z0 + (z1 - z0) * t - 62 * t * (1 - t) + 2)
    for i in range(24):
        for q in (-2.2, 2.2):
            p, e = wire(i / 24), wire((i + 1) / 24)
            b.bar("wire", (p[0], p[1] + q, p[2]), (e[0], e[1] + q, e[2]), 0.85)
    for t in (0.36, 0.70):
        x, v, z = wire(t)
        b.bar("wire", (x, v, z), (x, v, z - 5), 0.7)
        b.box("s_yellow", x - 5.5, x + 5.5, v - 3, v + 3, z - 11, z - 4.5)
        b.box("warm" if night else "glass", x - 5.0, x + 5.0, v + 3, v + 3.2, z - 9, z - 5.8)
        lamps.append(Vector((x, -v - 4, z - 8)))
    return lamps


# ---------------------------------------------------------------------------
# the row of hotels
# ---------------------------------------------------------------------------
def block(b, r, x, y, turn, w, h, d, night, fine):
    """Apartment house on the avenue: balconies, a shop below, a tank on the roof."""
    m = r.choice(["stone_w", "stone_w", "cream", "cream", "rosy", "sand_w", "grey_w"])
    lit = lambda q: r.choice(["warm", "warm", "warm2"]) if night and r.random() < q else "glass"
    with b.push(x, -y, 0, turn):
        b.box(m, -w / 2, w / 2, -d, 0, -2, h)
        floors, bays = int((h - 4) / 3.1), max(2, int(w / (4.4 if fine else 6.5)))
        style = r.randrange(3)
        for k in range(floors):
            z = 4.2 + k * 3.1
            if style == 0:
                b.box(lit(0.5), -w / 2 + 0.8, w / 2 - 0.8, 0.0, 0.10, z + 0.9, z + 2.6)
                b.box("stone_w", -w / 2, w / 2, 0.0, 1.15, z - 0.12, z + 0.78)
            for i in range(bays):
                u = -w / 2 + (i + 0.5) * w / bays
                if style:
                    b.box(lit(0.45), u - w / bays * 0.34, u + w / bays * 0.34, 0.0, 0.12, z + 0.5, z + 2.5)
                    if style == 2 and i % 2 == 0:
                        b.box("stone_w", u - w / bays * 0.44, u + w / bays * 0.44, 0.0, 1.05, z - 0.1, z + 0.85)
                elif i:
                    b.box(m, -w / 2 + i * w / bays - 0.12, -w / 2 + i * w / bays + 0.12, 0.0, 1.05, z - 0.1, z + 2.9)
            for i in range(4):                                       # the sides, one of them looks at us
                v = -d + (i + 0.5) * d / 4
                for s in (-1, 1):
                    b.box(lit(0.4), s * w / 2 - 0.12, s * w / 2 + 0.12, v - 1.25, v + 1.25, z + 0.6, z + 2.4)
        b.box("warm" if night else "glass", -w / 2 + 0.6, w / 2 - 0.6, 0.0, 0.15, 0.4, 3.2)
        b.box("stone_w", -w / 2 - 0.3, w / 2 + 0.3, -d - 0.3, 1.3, h, h + 0.7)
        b.box("grey_w", -w * 0.25, w * 0.2, -d * 0.7, -d * 0.25, h, h + 3.4)


def palace_hotel(b, x, y, turn, night):
    """The grand white hotel of the twenties, with flags."""
    w, h = 62, 31
    with b.push(x, -y, 0, turn):
        b.box("stone_w", -w / 2, w / 2, -24, 0, -2, h)
        b.box("stone_w", -w / 2 - 1, w / 2 + 1, -25, 1.2, h, h + 1.2)
        b.box("stone_w", -w / 2 - 1, w / 2 + 1, 0, 1.0, 8.4, 9.2)
        for q in (-1, 1):
            b.box("stone_w", q * 25 - 6, q * 25 + 6, -24, 1.8, -2, h + 3.2)
            b.box("stone_w", q * 25 - 6.6, q * 25 + 6.6, -24.6, 2.4, h + 3.2, h + 4.2)
            b.bar("steel", (q * 25, -6, h + 4), (q * 25, -6, h + 12), 0.25)
            b.box("s_green" if q > 0 else "s_blue", q * 25, q * 25 + 4.6, -6.1, -5.9, h + 9, h + 12)
        for k in range(8):
            for i in range(17):
                u = -w / 2 + 1.9 + i * 3.63
                deep = 1.8 if abs(abs(u) - 25) < 6 else 0.0
                b.extrude("warm" if night and random.random() < 0.62 else "glass", [(-0.75, 0), (0.75, 0), (0.75, 1.7), (0, 2.3 if k == 1 else 1.7), (-0.75, 1.7)], deep - 0.1, deep + 0.12, u, 1.2 + k * 3.7)


def avenue(b, mats, time):
    night = time != "day"
    r = random.Random(12)
    random.seed(5)
    L = smooth_line(WALK, 60)
    step = np.sqrt((np.diff(L, axis=0) ** 2).sum(1))
    run = np.r_[0, np.cumsum(step)]
    spot = lambda s: (np.interp(s, run, L[:, 0]), np.interp(s, run, L[:, 1]))
    s, lamps = 118.0, []
    while s < run[-1] - 20:
        x0, y0 = spot(s)
        far = y0 > 520
        w = r.uniform(17, 30) * (1.75 if far else 1)
        hotel = 300 < y0 < 372
        if hotel:
            w = 66
        x, y = spot(s + w / 2)
        xa, ya = spot(s + w / 2 - 4)
        xb, yb = spot(s + w / 2 + 4)
        dx, dy = xb - xa, yb - ya
        n = math.hypot(dx, dy)
        out = (-dy / n, dx / n) if -dy < 0 else (dy / n, -dx / n)      # away from the sea
        px, py = x + out[0] * 40, y + out[1] * 40
        turn = math.degrees(math.atan2(out[0], out[1]))
        if hotel:
            palace_hotel(b, px, py, turn, night)
        else:
            block(b, r, px, py, turn, w - 0.6, r.choice([33, 36, 36, 39, 42, 47]) * r.uniform(0.94, 1.05) * (1.75 if far else 1), 20, night, not far)
        s += w + (r.uniform(9, 13) if r.random() < 0.22 else 0.4)
    for s in range(95, int(run[-1]), 38):                            # lamps along the avenue
        x, y = spot(s)
        b.bar("steel", (x - 3, -y, 0), (x - 3, -y, 9), 0.22 if y < 300 else 0.5)
        b.ball("globe", x - 3, -y, 9.2, 0.55 if y < 300 else 0.9, 1, 8)
        lamps.append(Vector((x - 3, y, 9.2)))
    return lamps, spot, run[-1]


# ---------------------------------------------------------------------------
# palms
# ---------------------------------------------------------------------------
def coco_palm(b, h, seed, lean=0.0, bow=0.0, fronds=24, leaflets=34, nuts=True):
    """Coconut palm: a thin bowed trunk, long feathers that hang over."""
    r = random.Random(seed)
    spot = lambda t: Vector((lean * h * t ** 1.7, bow * h * math.sin(1.6 * t), h * t))
    n = int(h / 0.30)
    for i in range(n):
        p, q = spot(i / n), spot((i + 1) / n)
        w = 0.150 - 0.055 * i / n + 0.10 * math.exp(-i * 0.9)
        tube(b, "palmbark" if i % 2 else "palmbark2", tuple(p), tuple(q), w * 1.08, w, 9)
    top = spot(1.0)
    for i in range(fronds):
        a = 2 * math.pi * (i * 0.381966 + r.uniform(-0.03, 0.03))
        e = math.radians(74 - 92 * (i / fronds) + r.uniform(-7, 7))
        L = r.uniform(3.5, 4.3) * (0.82 if e < 0 else 1)
        d, side = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))), Vector((-math.sin(a), math.cos(a), 0))
        P = [top + d * L * t + Vector((0, 0, -2.0 * t ** 2.1 * L / 4)) for t in [k / leaflets for k in range(leaflets + 1)]]
        for k in range(0, leaflets, 3):
            b.bar("frond2", tuple(P[k]), tuple(P[min(k + 3, leaflets)]), 0.045 - 0.030 * k / leaflets)
        m = "frond3" if i > fronds - 4 else "frond" if i % 3 else "frond2"
        V, F = [], []
        for k in range(4, leaflets):
            t = (P[k + 1] - P[k]).normalized()
            l = 0.92 * math.sin(math.pi * min(1, 0.16 + 0.80 * k / leaflets)) ** 0.7
            for s in (-1, 1):
                out = (side * s * 0.78 + t * 0.62).normalized()
                mid = P[k] + out * l * 0.55 + Vector((0, 0, -0.10 * l))
                o = len(V)
                V += [tuple(P[k] - t * 0.035), tuple(P[k] + t * 0.040), tuple(mid + t * 0.030), tuple(mid - t * 0.030), tuple(P[k] + out * l + Vector((0, 0, -0.52 * l + r.uniform(-0.05, 0.05))))]
                F += [(o, o + 1, o + 2, o + 3), (o + 3, o + 2, o + 4)]
        b._add(m, V, F)
    if nuts:
        for i in range(9):
            a = 2.4 * i
            b.ball(r.choice(["coconut", "coconut", "coconut2"]), top.x + 0.27 * math.cos(a), top.y + 0.27 * math.sin(a), top.z - 0.20 - 0.07 * (i % 3), 0.135, 1.2, 9)


def palms(b, mats, spot, length):
    for px, y, h, seed, lean, bow in ((-20, 13.4, 8.3, 3, 0.16, 0.05), (-215, 15.0, 9.6, 8, -0.10, 0.02), (1872, 11.6, 7.4, 5, -0.13, 0.04), (2120, 14.5, 9.4, 6, 0.06, 0.03), (2430, 12.5, 7.6, 9, -0.12, 0.0)):
        x = at(px, y)
        with b.push(x, -y, g(x, y) - 0.05, seed * 40):
            b.m = b.m @ Matrix.Rotation(math.radians(-seed * 40), 4, "Z")
            coco_palm(b, h, seed, lean, bow)
    b.finish(mats, "p_")
    kinds = []
    for k in range(3):                                               # light ones for the long avenue
        q = Builder()
        coco_palm(q, 9 + 1.5 * k, 60 + k, 0.06 * (k - 1), 0.02, 15, 12, False)
        kinds.append([])
        for name, (v, f, _) in q.parts.items():
            me = bpy.data.meshes.new("avenue%d%s" % (k, name))
            me.from_pydata([tuple(p) for p in v], [], f)
            me.materials.append(mats[name])
            kinds[-1].append(me)
    r = random.Random(4)
    for s in range(118, int(length), 13):
        x, y = spot(s + r.uniform(-3, 3))
        x += r.uniform(-1, 3)
        if 960 + 1100 * x / y < -420:
            continue
        t, c = r.uniform(0, 6.3), r.uniform(0.85, 1.2)
        for me in r.choice(kinds):
            put(me, x, y, -0.2, c * (1.0 if y < 300 else 1.35), t)
    for px, y, c in ((1905, 262, 1.1), (1968, 268, 1.3), (2040, 265, 1.0), (2110, 270, 1.25), (2380, 262, 1.2)):      # on the headland
        for me in kinds[int(px) % 3]:
            put(me, at(px, y), y, WATER + 13, 1.1 * c, px)


# ---------------------------------------------------------------------------
# things on the beach
# ---------------------------------------------------------------------------
PAIRS = [("s_red", "s_white"), ("s_yellow", "s_green"), ("s_blue", "s_white"), ("s_orange", "s_yellow"), ("s_pink", "s_white"), ("s_teal", "s_yellow"), ("s_green", "s_white"), ("s_violet", "s_orange")]


def parasol(b, x, y, z, pair, r, s=1.0):
    with b.push(x, -y, z, r.uniform(0, 360)):
        b.m = b.m @ Matrix.Rotation(math.radians(r.uniform(4, 13)), 4, "X")
        b.bar("stone_w", (0, 0, -0.2), (0, 0, 2.25 * s), 0.045)
        n = 12
        R = lambda a, q, h: (q * s * math.cos(a), q * s * math.sin(a), h * s)
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            P = [R(a0, 1.25, 1.80), R(a1, 1.25, 1.80), R(a1, 0.80, 2.10), R(a0, 0.80, 2.10), (0, 0, 2.28 * s), R(a0, 1.27, 1.66), R(a1, 1.27, 1.66)]
            b._add(pair[k % 2], P, [(0, 1, 2, 3), (3, 2, 4), (5, 6, 1, 0)])


def chair(b, x, y, z, turn, m):
    """Folding beach chair, low, with a stretched cloth."""
    with b.push(x, -y, z, turn):
        for s in (-0.27, 0.27):
            b.bar("steel", (s, 0.30, 0.0), (s, -0.28, 0.42), 0.03)
            b.bar("steel", (s, -0.30, 0.0), (s, 0.30, 0.36), 0.03)
            b.bar("steel", (s, -0.18, 0.30), (s, -0.50, 0.95), 0.03)
        b._add(m, [(-0.26, 0.30, 0.37), (0.26, 0.30, 0.37), (0.26, -0.18, 0.30), (-0.26, -0.18, 0.30), (0.26, -0.49, 0.94), (-0.26, -0.49, 0.94)], [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)])


def towel(b, x, y, z, turn, m, m2):
    with b.push(x, -y, z, turn):
        b.box(m, -0.45, 0.45, -0.9, 0.9, -0.05, 0.05)
        for v in (-0.7, 0.0, 0.7):
            b.box(m2, -0.45, 0.45, v - 0.09, v + 0.09, 0.05, 0.056)


def castle(b, x, y):
    """Castle of sand, with flags; beside it a big toucan on a branch, all of sand."""
    z0 = g(x, y)
    with b.push(x, -y, z0, look_at_viewer(x, y) - 6):
        b.m = b.m @ Matrix.Scale(0.72, 4)
        m = "wetsand"
        for w, d, z, h in ((1.75, 1.0, -0.6, 0.95), (1.30, 0.72, 0.30, 0.42), (0.80, 0.50, 0.68, 0.45)):
            b._add(m, [(s * w * k, v * d * k, zz) for zz, k in ((z, 1.12), (z + h, 0.97)) for s, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))],
                   [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            n = int(w / 0.14)
            for i in range(n + 1):
                u = (-w + 2 * w * i / n) * 0.95
                b.box(m, u - 0.05, u + 0.05, d * 0.86, d * 0.95, z + h - 0.02, z + h + 0.09)
        for u, v, z, r0, h, top in ((-1.55, 0.72, -0.3, 0.30, 1.15, 0.52), (1.55, 0.72, -0.3, 0.30, 1.15, 0.52), (-1.02, 0.45, 0.3, 0.22, 1.05, 0.46), (1.02, 0.45, 0.3, 0.22, 1.05, 0.46), (-0.52, 0.2, 0.7, 0.19, 1.05, 0.5), (0.52, 0.2, 0.7, 0.19, 1.05, 0.5), (0.0, 0.0, 0.9, 0.25, 1.35, 0.62)):
            b.cyl(m, u, v, z, z + h, r0 * 1.12, r0 * 0.92, 14)
            b.cyl(m, u, v, z + h, z + h + 0.07, r0 * 1.14, r0 * 1.14, 14)
            b.cyl(m, u, v, z + h + 0.07, z + h + 0.07 + top, r0 * 1.02, 0.01, 14)
            for k in range(3):
                b.box("sand_dark", u - 0.035, u + 0.035, v + r0 * 0.93, v + r0 * 1.02, z + h * (0.30 + 0.22 * k), z + h * (0.30 + 0.22 * k) + 0.13)
            if r0 > 0.24 or u == 0:
                t = z + h + 0.07 + top
                b.bar("steel", (u, v, t - 0.1), (u, v, t + 0.36), 0.014)
                f = "s_green" if u < 0 else "s_yellow" if u else "s_blue"
                b._add(f, [(u, v, t + 0.34), (u + 0.26, v + 0.03, t + 0.26), (u, v, t + 0.16)], [(0, 1, 2), (2, 1, 0)])
        b.extrude("sand_dark", [(-0.18, 0), (0.18, 0), (0.18, 0.30), (0.10, 0.42), (-0.10, 0.42), (-0.18, 0.30)], 1.0, 1.06, 0, -0.10)
        for i in range(9):                                            # ditch and little domes round it
            a = math.pi * (i + 0.5) / 9
            b.ball(m, 2.15 * math.cos(a), 1.35 * math.sin(a), 0.0, 0.17, 1.0, 10)
    x2, y2 = x - 2.55, y + 0.1                                     # the toucan
    with b.push(x2, -y2, g(x2, y2), look_at_viewer(x2, y2) + 4):
        b.m = b.m @ Matrix.Scale(0.70, 4)
        m = "wetsand"
        b.cyl(m, 0, 0, -0.3, 0.50, 1.15, 0.62, 18)
        chain(b, m, [(-0.85, 0, 0.58, 0.10), (-0.30, 0, 0.66, 0.13), (0.35, 0, 0.64, 0.13), (0.92, 0, 0.76, 0.07)], 10)
        chain(b, m, [(-0.40, 0, 0.42, 0.06), (-0.27, 0, 0.80, 0.13), (-0.13, 0, 1.12, 0.29), (0.02, 0, 1.45, 0.25), (0.10, 0, 1.72, 0.19), (0.13, 0, 1.88, 0.20)], 16)      # tail, body, head
        for s in (-1, 1):
            chain(b, m, [(-0.02, s * 0.20, 1.42, 0.10), (-0.16, s * 0.27, 1.15, 0.13), (-0.32, s * 0.22, 0.82, 0.05)], 10)
            b.ball("sand_dark", 0.22, s * 0.165, 1.93, 0.035, 1, 8)
            chain(b, m, [(0.02, s * 0.10, 0.92, 0.06), (0.05, s * 0.11, 0.74, 0.05)], 8)
        chain(b, m, [(0.24, 0, 1.90, 0.150), (0.48, 0, 1.94, 0.145), (0.72, 0, 1.88, 0.110), (0.88, 0, 1.76, 0.040)], 12)                        # the great beak
        b.bar("sand_dark", (0.33, 0.135, 1.875), (0.80, 0.085, 1.80), 0.02)
        for k in range(4):
            b.ball(m, 0.45 * math.cos(1.1 + 1.5 * k), 0.70, 0.30 + 0.05 * (k % 2), 0.10, 0.6, 8)


def boat(b, x, y, turn, a, c, name_):
    """Painted boat of the fishermen, drawn up on the beach."""
    z = g(x, y)
    with b.push(x, -y, z + 0.18, turn):
        b.m = b.m @ Matrix.Rotation(math.radians(5), 4, "X")
        n, rows = 18, []
        for i in range(n + 1):
            t = i / n
            w = 0.92 * math.sin(math.pi * (0.10 + 0.84 * t)) ** 0.62 * (1 if t < 0.5 else max(0.02, 1 - ((t - 0.5) / 0.5) ** 3.2))
            up = 0.30 * (2 * t - 0.9) ** 2
            rows.append((-3.1 + 6.4 * t, w, up))
        for lo, hi, k0, k1, m in ((0.0, 0.42, 0.42, 0.86, a), (0.42, 0.60, 0.86, 0.95, "s_white"), (0.60, 0.92, 0.95, 1.0, c)):
            for s in (-1, 1):
                V = []
                for u, w, up in rows:
                    V += [(u, s * w * k0, lo + up * (0.6 + 0.4 * lo)), (u, s * w * k1, hi + up * (0.6 + 0.4 * hi))]
                F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
                b._add(m, V, F + [q[::-1] for q in F], True)
        b._add("plank", [(u, s * w * 0.9, 0.50 + up * 0.8) for u, w, up in rows for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
        for s in (-1, 1):
            for (u0, w0, h0), (u1, w1, h1) in zip(rows, rows[1:]):
                b.bar("s_white", (u0, s * w0, 0.93 + h0), (u1, s * w1, 0.93 + h1), 0.07)
        for u in (-1.6, 0.1, 1.5):
            b.box("plank", u - 0.13, u + 0.13, -0.80, 0.80, 0.72, 0.77)
        b.ball("net", -0.8, 0, 0.72, 0.52, 0.55, 12)
        b.ball("s_orange", 0.75, 0.25, 0.80, 0.16, 1, 8)
        b.bar("plank", (-2.2, 0.3, 0.9), (2.4, 0.55, 1.05), 0.06)
    for u in (-1.5, 1.6):                                            # rollers
        c_, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        b.box("plank", x + u * c_ - 0.12, x + u * c_ + 0.12, -(y + u * s_) - 0.9, -(y + u * s_) + 0.9, z - 0.1, z + 0.2)


def volley(b, x, y, r, time):
    """Footvolley: a net on the sand, four players, the ball in the air."""
    z = g(x, y)
    for u in (-4.3, 4.3):
        b.bar("s_yellow", (x + u, -y, z - 0.3), (x + u, -y, z + 2.35), 0.10)
    for k in range(9):
        b.bar("net", (x - 4.3, -y, z + 1.35 + 0.11 * k), (x + 4.3, -y, z + 1.35 + 0.11 * k), 0.018)
    for k in range(40):
        u = -4.3 + 8.6 * k / 39
        b.bar("net", (x + u, -y, z + 1.35), (x + u, -y, z + 2.24), 0.016)
    for h in (1.33, 2.26):
        b.bar("s_white", (x - 4.3, -y, z + h), (x + 4.3, -y, z + h), 0.075)
    for dx, dy, turn, does in ((-2.4, -2.6, 170, "cheer"), (1.6, -3.3, 200, ""), (-0.6, 3.0, 10, "cheer"), (2.9, 2.4, -20, "")):
        visitor(b, x + dx, y + dy, turn, r, does, z=g(x + dx, y + dy))
    b.ball("s_white", x - 1.2, -y + 1.2, z + 2.75, 0.17, 1, 12)


def dog(b, x, y, turn, z=0.0):
    """Caramel-coloured street dog, everybody's friend."""
    with b.push(x, -y, z, turn):
        m = "caramel"
        chain(b, m, [(-0.24, 0, 0.42, 0.115), (0.0, 0, 0.43, 0.120), (0.20, 0, 0.45, 0.130), (0.34, 0, 0.56, 0.085), (0.42, 0, 0.66, 0.088)], 10)
        b.ball(m, 0.44, 0, 0.68, 0.100, 1, 10)
        chain(b, m, [(0.48, 0, 0.67, 0.066), (0.60, 0, 0.645, 0.045)], 9)
        b.ball("dark", 0.632, 0, 0.655, 0.022, 1, 7)
        for s in (-1, 1):
            b.ball("dark", 0.525, s * 0.052, 0.715, 0.013, 1, 6)
            chain(b, "caramel2", [(0.42, s * 0.070, 0.76, 0.030), (0.40, s * 0.115, 0.70, 0.034), (0.42, s * 0.125, 0.64, 0.016)], 7)
            chain(b, m, [(0.22, s * 0.07, 0.40, 0.050), (0.23, s * 0.075, 0.20, 0.030), (0.24, s * 0.075, 0.03, 0.030)], 8)
            chain(b, m, [(-0.24, s * 0.07, 0.40, 0.070), (-0.30, s * 0.075, 0.22, 0.034), (-0.25, s * 0.075, 0.03, 0.030)], 8)
        chain(b, m, [(-0.33, 0, 0.47, 0.035), (-0.47, 0, 0.62, 0.030), (-0.46, 0.02, 0.78, 0.020)], 8)
        b.ball("s_white", 0.27, 0, 0.36, 0.075, 1, 8)
        b.cyl("s_red", 0.335, 0, 0.545, 0.575, 0.100, n=12)


def macaw(b, u, v, z, turn, a="s_red", c="s_blue"):
    with b.push(u, v, z, turn):
        chain(b, a, [(0, 0, 0.10, 0.070), (0, 0.02, 0.24, 0.085), (0, 0.04, 0.36, 0.060)], 10)
        b.ball(a, 0, 0.06, 0.43, 0.072, 1.05, 10)
        b.ball("s_white", 0, 0.105, 0.425, 0.045, 1, 8)
        chain(b, "dark", [(0, 0.135, 0.445, 0.030), (0, 0.165, 0.415, 0.022), (0, 0.155, 0.385, 0.008)], 8)
        for s in (-1, 1):
            chain(b, "s_yellow", [(s * 0.07, 0.01, 0.30, 0.045), (s * 0.085, -0.02, 0.20, 0.042)], 7)
            chain(b, c, [(s * 0.085, -0.02, 0.20, 0.042), (s * 0.06, -0.08, 0.02, 0.018)], 7)
            b.ball("dark", s * 0.045, 0.110, 0.445, 0.010, 1, 6)
        chain(b, a, [(0, -0.05, 0.08, 0.040), (0, -0.10, -0.14, 0.028), (0, -0.12, -0.36, 0.008)], 7)


def lamp_post(b, x, y, h=5.2):
    b.cyl("iron", x, -y, 0, 0.5, 0.11, 0.075, 10)
    b.cyl("iron", x, -y, 0.5, h, 0.055, 0.045, 8)
    for s in (-1, 1):
        b.bar("iron", (x, -y, h - 0.1), (x + s * 0.55, -y, h + 0.12), 0.05)
        b.ball("globe", x + s * 0.60, -y, h + 0.02, 0.20, 1, 12)
    return Vector((x, y, h))


def writing(b, mats, text, size, u, v, z, mat="letters", back=False):
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.align_x, cu.extrude, cu.offset = text, size, "CENTER", 0.004, 0.003
    cu.materials.append(mats[mat])
    o = bpy.data.objects.new("text", cu)
    o.matrix_world = b.m @ Matrix.Translation((u, -v, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
    bpy.context.scene.collection.objects.link(o)


def terrace(b, x, y, w, d, turn):
    """Piece of the promenade pushed out over the beach."""
    with b.push(x, -y, 0, turn):
        q = [(w * math.cos(a) * (1.0 if d else 1), (d or w) * math.sin(a)) for a in [2 * math.pi * k / 40 for k in range(40)]] if not d else [(-w, -d), (w, -d), (w, d), (-w, d)]
        n = len(q)
        b._add("mosaic", [(u, v, 0.004) for u, v in q], [tuple(range(n))])
        b._add("kerb", [(u, v, z) for z in (0.0, -4.0) for u, v in q], [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)])


def sign(b, mats, x, y):
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        for u in (-0.86, 0.86):
            b.box("iron", u - 0.04, u + 0.04, -0.09, -0.01, 0, 1.52)
        b.box("tileblue", -1.06, 1.06, -0.03, 0.02, 0.72, 1.46)
        for z in (0.68, 1.44):
            b.box("s_white", -1.10, 1.10, -0.04, 0.04, z, z + 0.05)
        b.box("s_green", -1.06, 1.06, 0.02, 0.024, 0.73, 0.77)
        b.box("s_yellow", -1.06, 1.06, 0.02, 0.024, 0.77, 0.80)
        writing(b, mats, "COPACABANA", 0.27, 0, 0.026, 1.16)
        writing(b, mats, "Rio de Janeiro", 0.20, 0, 0.026, 0.88)


def kiosk(b, mats, x, y, r, night):
    """Round hut with a roof of palm leaves; green coconuts, fruit, juice."""
    terrace(b, x, y, 3.3, 0, 0)
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        n = 14
        for k in range(n):                                           # counter of bamboo, open above
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            b._add("tileblue" if k % 2 else "s_white", [(1.55 * math.cos(a), 1.55 * math.sin(a), z) for z in (0.0, 1.02) for a in (a0, a1)], [(0, 1, 3, 2), (2, 3, 1, 0)])
        b.cyl("plank", 0, 0, 1.02, 1.09, 1.78, n=28)
        b.cyl("wood2", 0, 0, 0, 2.5, 0.10, n=10)
        for k in range(7):
            a = 2 * math.pi * (k + 0.5) / 7
            tube(b, "bamboo", (1.5 * math.cos(a), 1.5 * math.sin(a), 1.0), (1.5 * math.cos(a), 1.5 * math.sin(a), 2.5), 0.050, n=8)
        for k, (z, q, t) in enumerate(((2.28, 2.35, 3.05), (2.72, 1.72, 3.40), (3.12, 1.10, 3.80))):       # three layers of thatch
            b.cyl("thatch", 0, 0, z, t, q, 0.16, 30)
            for i in range(90):
                a = 2 * math.pi * i / 90 + r.uniform(-0.03, 0.03)
                c, s = math.cos(a), math.sin(a)
                b.bar("thatch2" if i % 3 else "thatch", (q * 0.90 * c, q * 0.90 * s, z + 0.08), (q * r.uniform(1.02, 1.10) * c, q * r.uniform(1.02, 1.10) * s, z - r.uniform(0.10, 0.26)), 0.035)
        for i in range(13):                                          # green coconuts in a heap
            b.ball("coconut" if i % 4 else "coconut2", -0.95 + 0.20 * (i % 6) + 0.06 * (i // 6), 1.28 - 0.12 * (i // 6), 1.19 + 0.17 * (i // 6), 0.115, 1.12, 10)
        for i in range(3):
            b.ball("coconut", 0.52 + 0.24 * i, 1.38, 1.18, 0.10, 1.1, 10)
            b.bar(("s_red", "s_yellow", "s_white")[i], (0.52 + 0.24 * i, 1.38, 1.26), (0.57 + 0.24 * i, 1.42, 1.42), 0.016)
        for i, m in enumerate(("s_orange", "s_yellow", "s_orange", "s_green", "s_red", "s_yellow")):        # fruit hung on strings
            u = -1.15 + 0.46 * i
            b.bar("iron", (u, 1.52, 2.30), (u, 1.52, 2.02), 0.010)
            for j in range(4):
                b.ball(m, u + 0.05 * (j % 2) - 0.025, 1.52 + 0.04 * (j // 2), 2.03 - 0.08 * j, 0.062, 1.1, 8)
        b.box("s_green", -0.98, 0.98, 1.80, 1.84, 2.34, 2.66)
        b.box("s_yellow", -1.02, 1.02, 1.79, 1.83, 2.31, 2.69)
        writing(b, mats, "COCO GELADO", 0.215, 0, 1.846, 2.42)
        macaw(b, -1.25, 1.05, 2.86, 20)
        macaw(b, 1.02, 1.25, 2.84, -25, "s_blue", "s_yellow")
        visitor(b, 0.25, 0.55, 0, r, "", band=False)                 # who sells it
    return Vector((x, y - 1.2, 2.15))


def stools(b, r, x, y):
    for k in range(3):
        u = x + 2.3 + 0.95 * k
        v = y - 0.6 + 0.3 * (k % 2)
        b.cyl("steel", u, -v, 0, 0.45, 0.03, n=8)
        b.cyl(("s_red", "s_yellow", "s_green")[k], u, -v, 0.45, 0.50, 0.20, n=14)


def musician(b, x, y, turn, r, plays, z=0.0):
    """Samba: white trousers, striped shirt, flat straw hat; or a wide dress and a turban."""
    woman = plays in ("sing", "ganza")
    skin = r.choice(["skin2", "skin3", "skin4", "skin2"])
    h = r.uniform(0.97, 1.05)
    with b.push(x, -y, z, turn):
        if woman:
            m = "s_yellow" if plays == "sing" else "s_teal"
            b.cyl("s_white", 0, 0, 0.06 * h, 0.96 * h, 0.40 * h, 0.14 * h, 20)
            for k, (q, w) in enumerate(((0.10, 0.395), (0.34, 0.330), (0.58, 0.262))):
                b.cyl(m, 0, 0, q * h, (q + 0.05) * h, w * h, (w - 0.008) * h, 20)
            b.cyl(m, 0, 0, 0.90 * h, 1.20 * h, 0.140 * h, 0.172 * h, 14)
            b.cyl("s_white", 0, 0, 1.18 * h, 1.33 * h, 0.235 * h, 0.120 * h, 16)
            for k in range(8):
                a = math.pi * (k + 0.5) / 8
                b.ball(("s_red", "s_yellow")[k % 2], 0.115 * h * math.cos(a), 0.115 * h * math.sin(a), (1.335 - 0.05 * math.sin(a)) * h, 0.022 * h, 1, 6)
        else:
            for s in (-0.10, 0.10):
                tube(b, "s_white", (s * 1.15, 0, 0.05), (s * 1.02, 0, 0.50 * h), 0.064 * h, 0.076 * h)
                tube(b, "s_white", (s * 1.03, 0, 0.47 * h), (s * 0.9, 0, 0.92 * h), 0.090 * h, 0.098 * h)
                b.box("s_white", s * 1.15 - 0.05, s * 1.15 + 0.05, -0.08, 0.19 * h, 0, 0.08)
            stripe = r.choice(["s_red", "s_blue", "s_green"])
            for k in range(10):
                z0, z1 = 0.89 + 0.048 * k, 0.89 + 0.048 * (k + 1)
                w = lambda q: 0.160 + (q - 0.89) * 0.075 if q < 1.19 else 0.182 - (q - 1.19) * 0.42
                b.cyl(stripe if k % 2 else "s_white", 0, 0, z0 * h, z1 * h, w(z0) * h, w(z1) * h, 14)
        head(b, h, skin)
        b.ball("hair1", 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if woman:
            b.cyl("s_white" if plays == "sing" else "s_red", 0, -0.02, 1.640 * h, 1.74 * h, 0.113 * h, 0.125 * h, 14)
            b.ball("s_white" if plays == "sing" else "s_red", 0, -0.02, 1.76 * h, 0.115 * h, 0.75, 12)
            b.ball("s_yellow", 0.04 * h, 0.09 * h, 1.76 * h, 0.035 * h, 1, 8)
        else:
            b.cyl("straw", 0, 0, 1.665 * h, 1.680 * h, 0.190 * h, n=20)
            b.cyl("straw", 0, 0, 1.68 * h, 1.765 * h, 0.118 * h, 0.114 * h, 16)
            b.cyl("s_red", 0, 0, 1.682 * h, 1.715 * h, 0.121 * h, n=16)
        sleeve = {"sing": "s_yellow", "ganza": "s_teal"}.get(plays, "s_white")
        hands = {"surdo": ((0.28, 0.36, 1.08), (-0.20, 0.34, 1.30)), "pandeiro": ((0.17, 0.34, 1.34), (-0.13, 0.36, 1.24)), "cavaquinho": ((0.34, 0.24, 1.26), (-0.10, 0.28, 1.14)), "tamborim": ((0.20, 0.36, 1.42), (-0.10, 0.34, 1.38)),
                 "sing": ((0.07, 0.25, 1.44), (-0.42, 0.22, 1.56)), "ganza": ((0.20, 0.34, 1.46), (-0.20, 0.34, 1.40)), "repinique": ((0.18, 0.40, 1.14), (-0.20, 0.38, 1.24))}[plays]
        for i, s in enumerate((1, -1)):
            hand = Vector(hands[i]) * h
            elbow = Vector((s * 0.30 * h, 0.06 * h, 1.13 * h))
            sh = Vector((s * 0.150 * h, 0, 1.335 * h))
            tube(b, sleeve, tuple(sh), tuple(sh.lerp(elbow, 0.55)), 0.066 * h, 0.070 * h)
            tube(b, skin, tuple(sh.lerp(elbow, 0.5)), tuple(elbow), 0.046 * h, 0.042 * h)
            tube(b, skin, tuple(elbow), tuple(hand), 0.040 * h, 0.032 * h)
            b.ball(skin, *hand, 0.044 * h, 1.0, 8)
        if plays == "surdo":
            with b.push(0.0, 0.36, 0.42 * h):
                b.cyl("s_green", 0, 0, 0.0, 0.56, 0.30, n=24)
                b.cyl("s_yellow", 0, 0, 0.18, 0.38, 0.304, n=24)
                for z_ in (0.0, 0.52):
                    b.cyl("silver", 0, 0, z_, z_ + 0.045, 0.315, n=24)
                b.cyl("s_white", 0, 0, 0.566, 0.574, 0.295, n=24)
            b.bar("s_white", (-0.20 * h, 0.14 * h, 0.96 * h), (0.10 * h, 0.11 * h, 1.38 * h), 0.05)
            b.bar("wood2", (0.28 * h, 0.36 * h, 1.08 * h), (0.10 * h, 0.44 * h, 1.05 * h), 0.022)
            b.ball("s_white", 0.10 * h, 0.44 * h, 1.045 * h, 0.055, 1, 9)
        elif plays == "repinique":
            with b.push(0.0, 0.34, 0.80 * h):
                b.cyl("s_blue", 0, 0, 0.0, 0.30, 0.165, n=20)
                for z_ in (0.0, 0.27):
                    b.cyl("silver", 0, 0, z_, z_ + 0.03, 0.172, n=20)
                b.cyl("s_white", 0, 0, 0.301, 0.307, 0.160, n=20)
            b.bar("s_white", (-0.20 * h, 0.14 * h, 0.96 * h), (0.10 * h, 0.11 * h, 1.38 * h), 0.045)
            b.bar("wood2", (0.18 * h, 0.40 * h, 1.14 * h), (0.02 * h, 0.44 * h, 1.16 * h), 0.018)
        elif plays in ("pandeiro", "tamborim"):
            w = 0.155 if plays == "pandeiro" else 0.085
            c = Vector((0.06, 0.40, 1.33 if plays == "pandeiro" else 1.44)) * h
            with b.push(c.x, c.y, c.z):
                b.m = b.m @ Matrix.Rotation(math.radians(62), 4, "X")
                b.cyl("wood2" if plays == "pandeiro" else "s_red", 0, 0, -0.03, 0.03, w, n=20)
                b.cyl("s_white", 0, 0, 0.031, 0.036, w * 0.96, n=20)
                b.cyl("s_white", 0, 0, -0.036, -0.031, w * 0.96, n=20)
                if plays == "pandeiro":
                    for k in range(5):
                        a = 2 * math.pi * k / 5
                        b.ball("gold", (w + 0.005) * math.cos(a), (w + 0.005) * math.sin(a), 0, 0.028, 0.6, 7)
            if plays == "tamborim":
                b.bar("s_yellow", (-0.10 * h, 0.34 * h, 1.38 * h), (0.05 * h, 0.44 * h, 1.47 * h), 0.014)
        elif plays == "cavaquinho":                                   # small guitar with four strings
            for u, v_, w in ((-0.10, 1.12, 0.105), (0.03, 1.155, 0.080), (-0.03, 1.137, 0.080)):
                b.extrude("wood2", disc(w * h, 18), 0.235, 0.300, u * h, v_ * h)
            b.extrude("dark", disc(0.030 * h, 12), 0.300, 0.304, -0.01 * h, 1.145 * h)
            b.bar("plank", (0.05 * h, 0.305, 1.165 * h), (0.38 * h, 0.260, 1.275 * h), 0.036)
            b.box("plank", 0.37 * h, 0.45 * h, 0.245, 0.272, 1.265 * h, 1.320 * h)
        elif plays == "ganza":
            for c in (1, -1):
                p = Vector(hands[0 if c > 0 else 1]) * h
                tube(b, "silver", (p.x - 0.11, p.y + 0.02, p.z), (p.x + 0.11, p.y + 0.02, p.z), 0.040, n=12)
        elif plays == "sing":
            b.ball("dark", 0.045 * h, 0.235 * h, 1.535 * h, 0.040, 1, 9)
            tube(b, "dark", (0.045 * h, 0.235 * h, 1.52 * h), (0.07 * h, 0.25 * h, 1.42 * h), 0.016, n=7)


def band(b, r, night):
    x, y = at(*BAND), BAND[1]
    terrace(b, x, y, 4.1, 2.6, look_at_viewer(x, y))
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        b.box("plank", -3.6, 3.6, -1.25, 1.30, 0.0, 0.26)
        b.box("s_yellow", -3.62, 3.62, 1.30, 1.33, 0.05, 0.22)
        for i in range(25):
            u = -3.5 + 7.0 * i / 24
            b.extrude("s_green" if i % 2 else "s_blue", [(-0.13, 0.18), (0.13, 0.18), (0.0, 0.02)], 1.33, 1.34, u)
        for u in (-3.5, 3.5):
            tube(b, "bamboo", (u, -1.1, 0), (u, -1.1, 3.1), 0.045, n=8)
        for k in range(24):                                          # paper flags on a line
            t0, t1 = k / 24, (k + 1) / 24
            h = lambda t: 3.0 - 1.3 * t * (1 - t)
            b.bar("iron", (-3.5 + 7 * t0, -1.1, h(t0)), (-3.5 + 7 * t1, -1.1, h(t1)), 0.012)
            m = ("s_red", "s_yellow", "s_teal", "s_pink", "s_white")[k % 5]
            b._add(m, [(-3.5 + 7 * t0 + 0.02, -1.1, h(t0)), (-3.5 + 7 * t1 - 0.02, -1.1, h(t1)), (-3.5 + 7 * (t0 + t1) / 2, -1.08, h(t0) - 0.30)], [(0, 1, 2), (2, 1, 0)])
    for u, v, plays in ((-2.9, 0.0, "surdo"), (-1.85, 0.35, "cavaquinho"), (-0.70, 0.55, "sing"), (0.35, 0.30, "pandeiro"), (1.35, 0.45, "ganza"), (2.25, 0.15, "tamborim"), (3.05, -0.2, "repinique")):
        a = math.radians(look_at_viewer(x, y))
        p, q = x + u * math.cos(a) + v * math.sin(a), y - (v * math.cos(a) - u * math.sin(a))
        musician(b, p, q, look_at_viewer(p, q) + r.uniform(-12, 12), r, plays, 0.26)


def visitor(b, *a, white=False, **k):
    """Summer people as on the other stages; on New Year's Eve most of them wear white."""
    plain = b._add
    if white:
        b._add = lambda m, *q, **w: plain("s_white" if m in ("denim", "khaki", "felt") or m.startswith("s_") else m, *q, **w)
    sydney.visitor(b, *a, **k)
    b._add = plain


def crowd_far(b, r, px, y, white):
    """Somebody far down the beach."""
    x = at(px, y)
    off, _ = beside(SHORE_, np.array([x]), np.array([float(y)]))
    if off[0] > 2 or beside(WALK_, np.array([x]), np.array([float(y)]))[0][0] < 1:
        return
    z, h = g(x, y), r.uniform(0.92, 1.06) * (1.0 if r.random() < 0.85 else 0.65)
    shirt = "s_white" if white and r.random() < 0.85 else r.choice(["s_red", "s_blue", "s_white", "s_yellow", "s_teal", "s_pink", "s_green", "s_orange"])
    skin = r.choice(["skin1", "skin2", "skin2", "skin3", "skin4"])
    b.cyl("s_white" if white and r.random() < 0.6 else r.choice(["denim", "s_navy", "s_red", "khaki"]), x, -y, z + 0.38 * h, z + 0.92 * h, 0.15 * h, 0.15 * h, 7)
    b.cyl(skin, x, -y, z, z + 0.42 * h, 0.10 * h, 0.12 * h, 6)
    b.cyl(shirt, x, -y, z + 0.88 * h, z + 1.42 * h, 0.17 * h, 0.13 * h, 8)
    b.ball(skin, x, -y, z + 1.58 * h, 0.115 * h, 1.15, 8)
    b.ball(r.choice(["hair1", "hair1", "hair2", "straw"]), x, -y + -0.02, z + 1.63 * h, 0.118 * h, 1.0, 8)
    for s in (-1, 1):
        up = r.random() < (0.4 if white else 0.15)
        b.bar(skin, (x + s * 0.16 * h, -y, z + 1.36 * h), (x + s * 0.30 * h, -y + 0.05, z + (1.85 if up else 0.90) * h), 0.06 * h)


def cruise_ship(b, px, y, L, turn, night):
    with b.push(at(px, y), -y, WATER, turn):
        k = L / 260
        b.extrude("s_navy", [(-L / 2, 0), (L * 0.44, 0), (L / 2, 13 * k), (-L / 2, 11 * k)], -15 * k, 15 * k)
        b.extrude("stone_w", [(-L / 2, 11 * k), (L / 2, 13 * k), (L * 0.485, 19 * k), (-L / 2, 19 * k)], -15 * k, 15 * k)
        for i in range(7):
            u0, u1 = -L / 2 + (4 + 5 * i) * k, L * 0.42 - 9 * i * k
            z = (19 + 3.6 * i) * k
            b.box("stone_w", u0, u1, -14 * k, 14 * k, z, z + 3.7 * k)
            b.box("warm" if night else "glass", u0 + 2 * k, u1 - 2 * k, 14 * k, 14.3 * k, z + 0.9 * k, z + 2.8 * k)
            n = int((u1 - u0) / (7 * k))
            for j in range(n):
                b.box("stone_w", u0 + (j + 0.5) * 7 * k - 0.7 * k, u0 + (j + 0.5) * 7 * k + 0.7 * k, 14 * k, 14.6 * k, z, z + 3.6 * k)
        for u in (-62 * k, -84 * k):
            b.extrude("s_navy", [(u - 7 * k, 44 * k), (u + 6 * k, 44 * k), (u + 2 * k, 60 * k), (u - 9 * k, 60 * k)], -5 * k, 5 * k)
            b.box("s_yellow", u - 9 * k, u + 4 * k, -5.2 * k, 5.2 * k, 53 * k, 56 * k)
        for i in range(9):
            b.box("warm2" if night else "glass", -L / 2 + (12 + 26 * i) * k, -L / 2 + (15 + 26 * i) * k, 15 * k, 15.3 * k, 14.2 * k, 16.4 * k)
        if night:
            pts = [(-L / 2, 20 * k), (-L * 0.28, 64 * k), (L * 0.20, 52 * k), (L / 2, 15 * k)]
            for (u0, z0), (u1, z1) in zip(pts, pts[1:]):
                n = 14
                for j in range(n + 1):
                    b.ball("bulb", u0 + (u1 - u0) * j / n, 0, z0 + (z1 - z0) * j / n, 0.75 * k + 0.25, 1, 6)


def far_coast(b):
    """Mountains on the other side of the mouth of the bay."""
    for d, seed, h, m, p0, p1 in ((1900, 3, 92, "far1", 935, 1410), (1960, 6, 130, "far2", 860, 1260)):
        xs = np.linspace(at(p0, d), at(p1, d), 110)
        t = np.linspace(0, 1, 110)
        zs = h * (0.20 + 1.15 * fbm(xs, xs * 0 + seed, 300.0, 5, 40 + seed)) * np.clip(np.minimum(t * 5, (1 - t) * 1.35), 0, 1) ** 0.8
        b._add(m, [(x, -d, WATER - 2) for x in xs] + [(x, -d, WATER + z) for x, z in zip(xs, zs)], [(i, i + 1, i + 111, i + 110) for i in range(109)])


def fort(b, night):
    """Low fort on the headland at the right end."""
    px, y = 2180, 268
    with b.push(at(px, y), -y, WATER + 13, 8):
        b._add("stone_w", [(s * w, v * w * 0.45, z) for z, w in ((0, 30), (8, 25)) for s, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)])
        b.ball("grey_w", -8, 0, 8, 7, 0.5, 18, True)
        b.ball("grey_w", 9, 0, 8, 5, 0.5, 18, True)
        for u in (-8, 9):
            b.bar("iron", (u, 4, 10), (u - 3, 16, 11.4), 1.0)
        b.bar("steel", (0, 2, 8), (0, 2, 24), 0.35)
        b.box("s_green", 0.3, 9, 1.9, 2.1, 17.5, 23.5)
        b._add("s_yellow", [(4.65, 2.15, 23.0), (8.4, 2.15, 20.5), (4.65, 2.15, 18.0), (0.9, 2.15, 20.5)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b.extrude("s_navy", disc(1.5, 16), 2.16, 2.2, 4.65, 20.5)


def candles(b, r, x, y, n):
    """New Year: candles and white flowers in the sand."""
    out = []
    for i in range(n):
        u, v = x + r.uniform(-0.45, 0.45), y + r.uniform(-0.35, 0.10)
        z = g(u, v)
        if i % 3 == 0:
            b.ball("s_white", u, -v, z + 0.05, 0.085, 0.7, 7)
            b.ball("s_yellow", u, -v, z + 0.11, 0.030, 1, 6)
        else:
            b.cyl("s_white", u, -v, z - 0.05, z + 0.16, 0.030, n=7)
            b.ball("flame", u, -v, z + 0.21, 0.030, 1.9, 7)
    out.append(Vector((x, y, g(x, y) + 0.3)))
    return out


def life(b, mats, time):
    night = time != "day"
    party = time == "night"
    r = random.Random({"day": 5, "evening": 19, "night": 41}[time])
    posts = [lamp_post(b, at(px, y), y) for px, y in ((-120, 12.0), (372, 11.3), (1395, 10.6), (1985, 10.2))]
    x, y = at(*KIOSK), KIOSK[1]
    warm = [kiosk(b, mats, x, y, r, night)]
    stools(b, r, x, y)
    sign(b, mats, at(508, 11.2), 11.2)
    band(b, r, night)
    castle(b, at(*CASTLE), CASTLE[1])
    for px, y, t, a, c in ((560, 47.0, 158, "s_blue", "s_yellow"), (690, 52.0, 150, "s_red", "s_teal"), (1330, 46.0, 164, "s_green", "s_orange")):
        boat(b, at(px, y), y, t, a, c, "")
    if not party:
        volley(b, at(985, 46), 46, r, time)
    dog(b, at(800, 10.3), 10.3, 158)
    for px, y, t in ((930, 10.0, 20), (1300, 10.2, 200), (1338, 10.6, 190)):
        gull(b, at(px, y), y, 0, t, 0.95)
    # people on the promenade
    spots = [(-205, 11.6, 2), (-50, 11.0, 2), (322, 11.5, 2), (262, 10.6, 1), (1972, 10.0, 2), (2110, 9.9, 3), (2330, 9.6, 3)]
    for px, y, n in spots:
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.66, 0.9)
            d = y + r.uniform(-0.3, 0.3)
            visitor(b, x, d, look_at_viewer(x, d) + r.uniform(-30, 30), r, child=r.random() < 0.18, z=g(x, d), white=party and r.random() < 0.85)
    visitor(b, at(676, 10.9), 10.9, look_at_viewer(at(676, 10.9), 10.9) - 10, r, "board", z=0.0, white=party)
    # parasols in loose rows, chairs and towels below them
    taken = [(at(*CASTLE), CASTLE[1], 4.2), (at(560, 47), 47, 5), (at(690, 52), 52, 5), (at(1330, 46), 46, 5), (at(985, 46), 46, 8.0), (at(*KIOSK), KIOSK[1], 4.0), (at(*BAND), BAND[1], 5.2)]
    count = 0
    for i in range(1500):
        y = 21.0 + 320 * r.random() ** 2.2
        px = r.uniform(-360, 2600)
        if 640 < px < 1180 and y < 110 and r.random() < 0.80:       # here the view goes out to the surf
            continue
        x = at(px, y)
        off = float(beside(SHORE_, np.array([x]), np.array([y]))[0][0])
        if off > -11 or float(beside(WALK_, np.array([x]), np.array([y]))[0][0]) < 2.2 or any(math.hypot(x - a, y - c) < w for a, c, w in taken):
            continue
        if count > (150 if time == "day" else 60 if time == "evening" else 16):
            break
        taken.append((x, y, 3.4 + y * 0.012))
        z = g(x, y)
        parasol(b, x, y, z, r.choice(PAIRS), r, 1.0)
        count += 1
        if y < 130:
            for s in (-1, 1):
                if r.random() < 0.8:
                    u, v, t = x + s * r.uniform(0.7, 1.0), y + r.uniform(-0.7, 0.3), look_at_viewer(x, y) + r.uniform(-25, 25) + (180 if r.random() < 0.6 else 0)
                    chair(b, u, v, g(u, v), t, r.choice(["s_red", "s_blue", "s_yellow", "s_green", "s_orange"]))
                    if r.random() < (0.7 if not party else 0.3) and y < 70:
                        visitor(b, u, v + 0.05, t, r, r.choice(["", "crossed", "photo", "ice"]), z=g(u, v) - 0.06, sits=True, white=party)
            if r.random() < 0.5:
                towel(b, x + r.uniform(-2, 2), y - 1.6, g(x, y - 1.6), r.uniform(0, 180), r.choice(["s_teal", "s_pink", "s_yellow"]), "s_white")
    for i in range(70 if time == "day" else 50 if time == "evening" else 150):                                  # close enough to have faces
        y = 14.5 + 42 * r.random() ** 1.3
        px = r.uniform(-330, 2600)
        x = at(px, y)
        if float(beside(WALK_, np.array([x]), np.array([y]))[0][0]) < 1.0 or float(beside(SHORE_, np.array([x]), np.array([y]))[0][0]) > -1.5 or math.hypot(x - at(*CASTLE) + 1.2, y - CASTLE[1]) < 6.5 or any(math.hypot(x - a, y - c) < w * 0.42 for a, c, w in taken):
            continue
        t = look_at_viewer(x, y) + (180 if r.random() < (0.75 if party else 0.5) else 0) + r.uniform(-40, 40)
        visitor(b, x, y, t, r, "cheer" if party and r.random() < 0.5 else None, child=r.random() < 0.15, z=g(x, y), white=party and r.random() < 0.88)
    for i in range({"day": 420, "evening": 300, "night": 1500}[time]):
        crowd_far(b, r, r.uniform(-330, 2300), 55 + 420 * r.random() ** 2.0, party)
    flames = []
    if party:
        for px, y in ((560, 10.9), (900, 10.8), (985, 10.9), (1090, 10.8), (1180, 10.7), (1335, 10.5), (420, 11.2), (2030, 10.1), (2250, 9.8)):
            flames += candles(b, r, at(px, y), y, 15)
    # on the water
    if time != "night":
        for px, y, t, s, c in ((1010, 420, 25, 1.0, "s_red"), (1120, 560, 15, 1.2, "s_yellow"), (1560, 360, 165, 1.0, "s_teal"), (1690, 520, 20, 1.2, "s_pink"), (880, 700, 170, 1.4, "sailcloth")):
            sailing_boat(b, at(px, y), y, t, s, c)
        cruise_ship(b, 1575, 1250, 250, 4, night)
    else:
        for px, y, L, t in ((1160, 1050, 240, 5), (1560, 1180, 260, -6), (1830, 980, 230, 8)):
            cruise_ship(b, px, y, L, t, True)
        for px, y in ((980, 420), (1260, 400), (1420, 440), (1690, 410)):                                       # rafts the rockets rise from
            b.box("iron", at(px, y) - 14, at(px, y) + 14, -y - 6, -y + 6, WATER - 1, WATER + 2.2)
            for k in range(6):
                b.ball("bulb", at(px, y) - 12 + 4.8 * k, -y + 6, WATER + 2.8, 0.40, 1, 6)
    return posts, warm, flames


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def math_node(N, L, op, a, b=None, c=None):
    m = N.new("ShaderNodeMath")
    m.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            L.new(v, m.inputs[i])
    return m.outputs[0]


def ramp_node(N, L, fac, stops):
    c = N.new("ShaderNodeValToRGB")
    e = c.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for q, (p, col) in zip(e, stops):
        q.position, q.color = p, (*col, 1)
    L.new(fac, c.inputs["Fac"])
    return c.outputs["Color"]


def number(N, L, name):
    a = N.new("ShaderNodeAttribute")
    a.attribute_name = name
    return a.outputs["Fac"]


def waves(light_, dark):
    """The pattern of the promenade: broad waves of light and dark stones, every
    stone a little different, thin joints."""
    def extra(N, L, geo, col):
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
        # the waves run along the edge, which falls a little to the right
        v = M("ADD", sep.outputs["Y"], M("MULTIPLY", sep.outputs["X"], 0.045))
        v = M("ADD", v, M("MULTIPLY", M("MULTIPLY", sep.outputs["X"], sep.outputs["X"]), 0.0035))
        bend = M("MULTIPLY", M("SINE", M("MULTIPLY", sep.outputs["X"], 2 * math.pi / 5.6)), 0.52)
        u = M("FRACT", M("DIVIDE", M("ADD", v, bend), 1.95))
        vor = N.new("ShaderNodeTexVoronoi")                         # the single stones
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 17.0
        vor.inputs["Randomness"].default_value = 0.55
        L.new(geo.outputs["Position"], vor.inputs["Vector"])
        tint = N.new("ShaderNodeSeparateColor")
        L.new(vor.outputs["Color"], tint.inputs[0])
        edge = N.new("ShaderNodeTexVoronoi")
        edge.feature = "DISTANCE_TO_EDGE"
        edge.inputs["Scale"].default_value = 17.0
        edge.inputs["Randomness"].default_value = 0.55
        L.new(geo.outputs["Position"], edge.inputs["Vector"])
        u = M("ADD", u, M("MULTIPLY", M("SUBTRACT", tint.outputs[1], 0.5), 0.035))      # ragged border, stone by stone
        which = ramp_node(N, L, u, [(0.0, (1, 1, 1)), (0.495, (1, 1, 1)), (0.505, (0, 0, 0)), (0.992, (0, 0, 0)), (1.0, (1, 1, 1))])
        mix = N.new("ShaderNodeMixRGB")
        L.new(which, mix.inputs[0])
        mix.inputs[1].default_value, mix.inputs[2].default_value = (*dark, 1), (*light_, 1)
        shade = ramp_node(N, L, tint.outputs[0], [(0.0, (0.82, 0.82, 0.83)), (1.0, (1.14, 1.12, 1.08))])
        mul = N.new("ShaderNodeMixRGB")
        mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(mix.outputs[0], mul.inputs[1])
        L.new(shade, mul.inputs[2])
        joint = ramp_node(N, L, edge.outputs["Distance"], [(0.0, (0.76, 0.74, 0.71)), (0.10, (1, 1, 1))])
        mu2 = N.new("ShaderNodeMixRGB")
        mu2.blend_type, mu2.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(mul.outputs[0], mu2.inputs[1])
        L.new(joint, mu2.inputs[2])
        return mu2.outputs[0]
    return extra


def sea_colour(m, time):
    """Green over the sand, deep blue outside; foam on top."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    near, mid, far = {"day": ((0.150, 0.420, 0.400), (0.010, 0.215, 0.300), (0.004, 0.085, 0.215)), "evening": ((0.330, 0.270, 0.300), (0.130, 0.140, 0.230), (0.100, 0.085, 0.190)),
                      "night": ((0.050, 0.090, 0.120), (0.016, 0.036, 0.080), (0.010, 0.018, 0.055))}[time]
    water = ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 4.0), 260.0), [(0.0, near), (0.05, tuple(0.6 * a + 0.4 * c for a, c in zip(near, mid))), (0.16, mid), (0.75, far)])
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 1.1, 1)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1.0, 6.0, 0.62
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    k = M("SUBTRACT", M("ADD", number(N, L, "foam"), M("MULTIPLY", n.outputs["Fac"], 1.15)), 1.02)
    white = ramp_node(N, L, k, [(0.0, (0, 0, 0)), (0.10, (1, 1, 1))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(white, mix.inputs[0])
    L.new(water, mix.inputs[1])
    mix.inputs[2].default_value = {"day": (0.90, 0.93, 0.93, 1), "evening": (0.84, 0.78, 0.80, 1), "night": (0.62, 0.66, 0.74, 1)}[time]
    L.new(mix.outputs[0], bsdf.inputs["Base Color"])
    rough = ramp_node(N, L, white, [(0.0, (0.10,) * 3), (1.0, (0.9,) * 3)])
    L.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = {"day": 0.28, "evening": 0.5, "night": 0.5}[time]
    # small waves, calmer with the distance
    w = N.new("ShaderNodeTexNoise")
    w.inputs["Scale"].default_value, w.inputs["Detail"].default_value = 1.0, 4.0
    mp2 = N.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.30, 0.85, 1)
    L.new(geo.outputs["Position"], mp2.inputs["Vector"])
    L.new(mp2.outputs["Vector"], w.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.22, 0.5
    L.new(w.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def sand_colour(m):
    """Dark and shining where the last wave has been."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    old = bsdf.inputs["Base Color"].links[0].from_socket
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    wet = ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 14.0), 14.0), [(0.0, (1, 1, 1)), (0.42, (0.90, 0.88, 0.86)), (0.62, (0.60, 0.55, 0.52)), (1.0, (0.50, 0.46, 0.45))])
    mul = N.new("ShaderNodeMixRGB")
    mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(old, mul.inputs[1])
    L.new(wet, mul.inputs[2])
    L.new(mul.outputs[0], bsdf.inputs["Base Color"])
    L.new(ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 10.0), 10.0), [(0.0, (0.95,) * 3), (0.35, (0.55,) * 3), (0.75, (0.16,) * 3)]), bsdf.inputs["Roughness"])
    geo = N.new("ShaderNodeNewGeometry")                             # footprints
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 2.4, 3.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.55, 0.16
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def moss(N, L, geo, col):
    """Green on everything that is not steep."""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Normal"], sep.inputs[0])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.018, 6.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    k = math_node(N, L, "ADD", sep.outputs["Z"], math_node(N, L, "MULTIPLY", math_node(N, L, "SUBTRACT", n.outputs["Fac"], 0.5), 1.1))
    f = ramp_node(N, L, k, [(0.44, (0, 0, 0)), (0.56, (1, 1, 1))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(f, mix.inputs[0])
    L.new(col, mix.inputs[1])
    mix.inputs[2].default_value = (0.070, 0.140, 0.045, 1)
    return mix.outputs[0]


def materials(time):
    night = time != "day"
    air = {"day": ((0.60, 0.76, 0.92), 4200), "evening": ((0.72, 0.42, 0.50), 6500), "night": ((0.050, 0.060, 0.150), 1700)}[time]
    M = Materials(*air)
    M.make("mosaic", (0.5, 0.5, 0.5), rough=0.50 if not night else 0.40, vary=0.0,
           extra=both(waves((0.470, 0.445, 0.395), (0.090, 0.092, 0.102)) if time != "night" else waves((0.470, 0.455, 0.440), (0.070, 0.073, 0.088)), patches(3.2, (0.86, 0.86, 0.86), (1.10, 1.10, 1.09), 4.0)))
    M.make("kerb", (0.56, 0.54, 0.50), vary=0.10, scale=1.2)
    M.make("sand", (0.760, 0.610, 0.410), vary=0.10, scale=0.5, extra=both(patches(9.0, (0.90, 0.89, 0.87), (1.08, 1.07, 1.06), 4.0), patches(0.55, (0.90, 0.90, 0.90), (1.06, 1.06, 1.06), 3.0)))
    sand_colour(M["sand"])
    M.make("sea", (0.1, 0.1, 0.1), rough=0.1, vary=0.0)
    sea_colour(M["sea"], time)
    M.make("rock", (0.300, 0.255, 0.225), vary=0.22, scale=0.03, streaks=0.34, extra=both(patches(60.0, (0.78, 0.78, 0.82), (1.25, 1.18, 1.10), 6.0, (1, 1, 0.35)), moss))
    for n, c in (("jungle1", (0.060, 0.135, 0.035)), ("jungle2", (0.095, 0.180, 0.045)), ("jungle3", (0.045, 0.105, 0.040))):
        M.make(n, c, vary=0.45, scale=0.05)
    M.make("far1", (0.20, 0.27, 0.26), vary=0.15, scale=0.01)
    M.make("far2", (0.24, 0.31, 0.34), vary=0.12, scale=0.01)
    for n, c in (("stone_w", (0.80, 0.78, 0.74)), ("cream", (0.78, 0.69, 0.53)), ("rosy", (0.70, 0.50, 0.42)), ("sand_w", (0.66, 0.57, 0.45)), ("grey_w", (0.48, 0.49, 0.50))):
        M.make(n, c, vary=0.08, scale=0.1, streaks=0.10)
    M.make("glass", (0.070, 0.115, 0.160), rough=0.12, vary=0.2)
    M.make("warm", (0.9, 0.7, 0.4), emit=(1.0, 0.70, 0.36), power=2.2)
    M.make("warm2", (0.8, 0.85, 0.9), emit=(0.80, 0.88, 1.0), power=1.6)
    M.make("globe", (0.94, 0.92, 0.86), rough=0.3, vary=0.02, emit=(1.0, 0.80, 0.50) if night else None, power=2.6)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.76, 0.42), power=9.0)
    M.make("flame", (1.0, 0.7, 0.3), emit=(1.0, 0.56, 0.16), power=14.0)
    M.make("wire", (0.12, 0.12, 0.13), rough=0.5)
    M.make("steel", (0.55, 0.57, 0.60), rough=0.4, vary=0.08)
    M.make("silver", (0.72, 0.73, 0.76), rough=0.25, vary=0.05)
    M.make("gold", (0.80, 0.56, 0.16), rough=0.3, vary=0.05)
    M.make("iron", (0.055, 0.075, 0.075), rough=0.5, vary=0.1)
    M.make("dark", (0.030, 0.030, 0.034), rough=0.45, vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.090), rough=0.7, vary=0.1)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5)
    M.make("plank", (0.36, 0.22, 0.12), vary=0.25, scale=2.5)
    M.make("wood2", (0.46, 0.27, 0.12), rough=0.45, vary=0.2, scale=5.0)
    M.make("bamboo", (0.66, 0.50, 0.24), rough=0.5, vary=0.2, scale=3.0)
    M.make("thatch", (0.50, 0.36, 0.18), vary=0.3, scale=6.0)
    M.make("thatch2", (0.62, 0.47, 0.25), vary=0.3, scale=6.0)
    M.make("net", (0.16, 0.30, 0.30), vary=0.3, scale=6.0)
    M.make("wetsand", (0.560, 0.410, 0.250), vary=0.10, scale=3.0, bump=0.10)
    M.make("sand_dark", (0.250, 0.170, 0.100), vary=0.1)
    M.make("tileblue", (0.045, 0.170, 0.400), rough=0.3, vary=0.08, scale=1.5)
    M.make("letters", (0.96, 0.95, 0.90), rough=0.5, vary=0.0, emit=(0.96, 0.94, 0.88) if night else None, power=0.5)
    M.make("palmbark", (0.42, 0.35, 0.27), vary=0.2, scale=4.0)
    M.make("palmbark2", (0.33, 0.27, 0.21), vary=0.2, scale=4.0)
    M.make("frond", (0.125, 0.255, 0.050), rough=0.42, vary=0.35, scale=1.6)
    M.make("frond2", (0.210, 0.300, 0.070), rough=0.45, vary=0.35, scale=1.6)
    M.make("frond3", (0.330, 0.260, 0.110), rough=0.6, vary=0.35, scale=1.6)
    M.make("coconut", (0.170, 0.360, 0.060), rough=0.4, vary=0.2, scale=4.0)
    M.make("coconut2", (0.420, 0.400, 0.090), rough=0.4, vary=0.2, scale=4.0)
    M.make("caramel", (0.560, 0.290, 0.100), vary=0.12, scale=4.0)
    M.make("caramel2", (0.360, 0.170, 0.060), vary=0.12, scale=4.0)
    M.make("gull_grey", (0.42, 0.45, 0.49), vary=0.05)
    M.make("sailcloth", (0.88, 0.87, 0.84), vary=0.04)
    for n, c in (("skin1", (0.62, 0.39, 0.27)), ("skin2", (0.42, 0.235, 0.145)), ("skin3", (0.25, 0.130, 0.080)), ("skin4", (0.13, 0.068, 0.043)), ("hair1", (0.030, 0.022, 0.018)), ("hair2", (0.13, 0.065, 0.030)), ("hair3", (0.52, 0.34, 0.14)),
                 ("denim", (0.13, 0.21, 0.36)), ("khaki", (0.52, 0.42, 0.27)), ("straw", (0.80, 0.62, 0.32)), ("felt", (0.62, 0.45, 0.22)), ("s_red", (0.74, 0.055, 0.045)), ("s_blue", (0.05, 0.25, 0.70)), ("s_white", (0.88, 0.87, 0.84)),
                 ("s_yellow", (0.94, 0.66, 0.05)), ("s_teal", (0.03, 0.47, 0.45)), ("s_pink", (0.92, 0.27, 0.42)), ("s_green", (0.05, 0.40, 0.13)), ("s_navy", (0.035, 0.065, 0.20)), ("s_orange", (0.93, 0.33, 0.05)), ("s_violet", (0.33, 0.12, 0.52))):
        M.make(n, c, rough=0.75, vary=0.08, scale=3.0)
    M.make("s_palms", (0.05, 0.42, 0.52), vary=0.1, scale=3.0, extra=patches(0.07, (0.55, 0.9, 0.9), (6.0, 1.7, 0.9), 2.0, lo=0.50, hi=0.56))
    return M


def lights(time, posts, warm, flames, spot):
    gold = (1.0, 0.70, 0.40)
    if time == "day":
        heaven((0.76, 0.88, 1.0), (0.28, 0.54, 1.0), 0.66)
        s = light("sun", "SUN", (0, 0, 50), 4.6, (1.0, 0.93, 0.80), aim=(0.42, 0.50, 49.25))
        s.data.angle = math.radians(0.6)
        return
    if time == "evening":                                            # the sun goes down behind the town and behind our back
        heaven((1.0, 0.52, 0.42), (0.34, 0.28, 0.62), 0.60)
        s = light("sun", "SUN", (0, 0, 50), 4.2, (1.0, 0.46, 0.20), aim=(0.55, 0.80, 49.80))
        s.data.angle = math.radians(1.6)
        k = 0.45
    else:
        heaven((0.17, 0.17, 0.34), (0.05, 0.08, 0.26), 0.46)
        s = light("moon", "SUN", (0, 0, 50), 0.42, (0.60, 0.72, 1.0), aim=(-0.20, -0.75, 49.4))
        s.data.angle = math.radians(2)
        k = 1.0
        # the rockets light up sea, sand and rock
        for px, y, z, e, c in ((1060, 330, 130, 1500000, (1.0, 0.40, 0.55)), (1420, 340, 150, 1700000, (1.0, 0.75, 0.35)), (1760, 330, 120, 1300000, (0.45, 0.60, 1.0))):
            light("rocket", "POINT", (at(px, y), y, z), e, c, 12.0).visible_glossy = False
        s = light("glow", "SUN", (0, 0, 50), 0.55, (1.0, 0.62, 0.55), aim=(-0.05, -0.80, 49.45))
        s.data.angle = math.radians(50)
        for x, y, z, e in ((at(905, 1720) - 150, 1420, 20, 6500000), (at(905, 1720) + 160, 1440, 20, 4200000)):            # the Sugarloaf is lit from below
            light("loaf", "SPOT", (x, y, z), e, (0.95, 0.88, 1.0), 6.0, (at(905, 1720) + 10, 1720, 230), 84).visible_glossy = False
    for p in posts:
        for s in (-0.6, 0.6):
            light("post", "POINT", (p.x + s, p.y - 0.25, p.z - 0.25), k * 95, gold, 0.18)
    for p in warm:
        light("kiosk", "POINT", p, k * 75, (1.0, 0.78, 0.50), 0.2).visible_glossy = False
        light("kiosk2", "POINT", (p.x, p.y + 1.1, 2.0), k * 60, (1.0, 0.78, 0.50), 0.2).visible_glossy = False
    for p in flames:
        light("flame", "POINT", p, 16, (1.0, 0.52, 0.20), 0.3).visible_glossy = False
    x = at(*BAND)
    light("band", "SPOT", (x * 0.78, 9.4, 4.6), k * 560, (1.0, 0.82, 0.60), 0.5, (x, BAND[1] + 0.2, 1.4), 66).visible_glossy = False
    x = at(*CASTLE)
    light("castle", "SPOT", (x - 2.6, 11.4, 2.4), k * 150, (1.0, 0.74, 0.44), 0.3, (x - 1.0, CASTLE[1], 0.0), 70).visible_glossy = False
    for s in range(100, 1500, 60):                                   # the avenue before the hotels, floodlights on the beach
        q, y = spot(s)
        light("avenue", "SPOT", (q + 4, y, 11), k * (1500 + 30 * y), (1.0, 0.72, 0.44), 1.0, (q - 30, y, 9), 120).visible_glossy = False
        if s < 900:
            light("beach", "SPOT", (q, y, 13), k * (4200 + 30 * y), (1.0, 0.86, 0.70), 1.0, (q + 30, y + 6, -2), 120).visible_glossy = False
    for px, y in ((520, 9.4), (1120, 9.0), (1560, 8.8)):
        light("sands", "SPOT", (at(px, y), y, 9.0), k * 1900, (1.0, 0.86, 0.68), 1.2, (at(px, y) * 1.3, 27, -2), 105).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 1050 if time == "evening" else 720, (1.0, 0.84, 0.68), 2.2, (0, 8.5, 0), 112).visible_glossy = False


def surf_map(time, place="copacabana"):
    """A second picture of the same view: red = sea and wet sand, green = distance from the shore."""
    sc = bpy.context.scene
    for m in bpy.data.materials:
        N, L = m.node_tree.nodes, m.node_tree.links
        out = N["Material Output"]
        e = N.new("ShaderNodeEmission")
        e.inputs["Color"].default_value = (0, 0, 0, 1)
        if m.name in ("sea", "sand"):
            M = lambda op, a, b=None: math_node(N, L, op, a, b)
            off = number(N, L, "shore")
            on = M("MULTIPLY", M("GREATER_THAN", off, -8.0), M("LESS_THAN", off, 120.0))
            c = N.new("ShaderNodeCombineColor")
            L.new(on, c.inputs[0])
            L.new(M("MULTIPLY", on, M("SQRT", M("DIVIDE", M("MAXIMUM", M("ADD", off, 8.0), 0.0), 128.0))), c.inputs[1])
            L.new(c.outputs[0], e.inputs["Color"])
        L.new(e.outputs[0], out.inputs["Surface"])
    sc.cycles.samples, sc.cycles.use_denoising, sc.render.film_transparent = 16, False, False
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    sc.view_settings.view_transform, sc.view_settings.exposure = "Raw", 0.0
    sc.render.image_settings.color_mode = "RGB"
    name = os.path.join(REPO, "build", "stages", "%s_%s_surf.png" % (place, time))
    sc.render.filepath = name
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    w = Image.open(name).size[0]
    Image.open(name).convert("RGB").crop((0, round(650 * w / 2880), w, round(890 * w / 2880))).save(os.path.join(REPO, "assets", "stages", "%s_%s_brandung.png" % (place, {"day": "tag", "evening": "abend", "night": "nacht"}[time])), optimize=True)


def main():
    a = sys.argv[1:]
    time = a[0]
    night = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    promenade(b)
    shores(mats, time)
    hills(mats, time)
    cars = cable_car(b, night)
    street, spot, length = avenue(b, mats, time)
    far_coast(b)
    fort(b, night)
    posts, warm, flames = life(b, mats, time)
    if time == "evening":                                            # at New Year the sky is kept free for the rockets
        string_lights(b, [(p.x, -p.y, p.z - 0.3) for p in posts[1:3]], True, 0.55, 0.9)
    b.finish(mats, "b_")
    palms(b, mats, spot, length)
    lights(time, posts, warm, flames, spot)
    name = "copacabana_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.15, "night": 0.62}[time])
    if "--part" not in opt:
        edge = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda p, near, low: [round(c) for c in canvas(p)] + [round(max(low, near / p.y))]
        glow = [dot(Vector((p.x + s, p.y, p.z)), 620, 14.0) for p in posts for s in (-0.6, 0.6)] + [dot(p, 700, 7.0) for p in street + cars] + [dot(p, 420, 14.0) for p in flames] if night else []
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "edge": edge}, f)
        if float(opt.get("--scale", 1)) == 1:
            surf_map(time)


if __name__ == "__main__":
    main()
