"""Backdrop for the matches in Toronto: the Scarborough Bluffs on Lake Ontario.
On the right the high pale cliffs, washed out by rain and waves into ribs and
spires, woods on top; they run far away to the left along the lake. Before them
a pond, on the left the beach, a breakwater with its beacon and, small across the
water, the city with its tall tower. The fighters stand on a boardwalk. Along it:
a camp fire with red wooden chairs, a canoe, a hut that sells chips with gravy, a
band, geese, a beaver and a raccoon that has found the bin. Day and evening in
autumn; at night it is winter, the pond is frozen and a hockey match is on.
Drawn together for the game, not true to scale.

    /opt/bl/bin/python tools/stages/toronto.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/toronto_<time>.png (transparent where the sky is) and
toronto_<time>_points.json (lamps, lower edge of the sky), and for the moving
waves of day and evening assets/stages/toronto_<tag|abend>_brandung.png (see
copacabana.py). paint.py adds the sky and the brushwork.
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
from bryggen import chain, citizen, hull  # noqa: E402
from bukhansan import crown_shape, pine_shape, red_pine  # noqa: E402
from copacabana import beside, math_node, number, ramp_node, sheet, smooth_line, surf_map, writing  # noqa: E402
from dojo import grow, limb, put, stone  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sevilla import at, light, render  # noqa: E402
from sydney import drum_kit, gull, sailing_boat, sky_edge  # noqa: E402
import sydney  # noqa: E402

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WATER, POND = -1.7, -1.45
sydney.WATER = WATER
DECK = 8.8                                           # the boardwalk ends here
# the line where the lake begins, from far away to near left; the upper edge of the cliffs, from near right to far left
SHORE = [(-470, 1560), (-235, 980), (-118, 690), (-42, 450), (20, 290), (32, 200), (20, 125), (6, 76), (-7, 48), (-25, 36), (-60, 31), (-130, 30), (-260, 30)]
CREST = [(206, 92), (209, 150), (200, 200), (165, 245), (118, 275), (72, 330), (18, 470), (-49, 680), (-146, 950), (-331, 1400), (-470, 1740)]
SHORE_, CREST_ = smooth_line(SHORE), smooth_line(CREST, 40)
BAND = (112, 15.0)
HUT = (1630, 15.5)
FIRE = (880, 13.2)
SIGN = (400, 11.2)
FLAG = (1300, 20.0)
# own outline of a maple leaf, right half from the tip to the stalk
LEAF = [(0.0, 1.00), (0.120, 0.770), (0.235, 0.825), (0.170, 0.435), (0.345, 0.625), (0.385, 0.520), (0.580, 0.560), (0.515, 0.350), (0.610, 0.300), (0.270, 0.020), (0.305, -0.085), (0.022, -0.045), (0.034, -0.400)]
MAPLE = [(x, z) for x, z in LEAF] + [(-x, z) for x, z in LEAF[:0:-1]]


# ---------------------------------------------------------------------------
# land and lake
# ---------------------------------------------------------------------------
def pond(X, Y):
    """< 1 inside the pond."""
    u, v = (X - 35 - 0.45 * (Y - 54)) / 27.0, (Y - 54) / 26.0
    return np.sqrt(u * u + v * v) + 0.16 * (fbm(X, Y, 17.0, 3, 41) - 0.5) * 2


def land(X, Y, off):
    """Height of the ground; off = distance from the lake, negative on land."""
    s = -off
    z = WATER + np.where(s > 0, np.minimum(0.062 * s, 1.20 + 0.004 * s), 0.08 * s)
    z = np.minimum(z, -0.35 - 0.85 * np.clip((Y - 9) / 18, 0, 1) + 1.3 * np.clip((Y - 88) / 60, 0, 1))      # falls towards the pond, so that it can be seen
    z = z + (0.30 * (fbm(X, Y, 14.0, 3, 32) - 0.5) + 0.10 * (fbm(X, Y, 3.0, 3, 31) - 0.5)) * np.clip((s - 3) / 8, 0, 1)
    q = pond(X, Y)
    k = np.clip((q - 0.98) / 0.34, 0, 1)
    k = k * k * (3 - 2 * k)
    low = POND - 0.55 * np.clip(1 - q, 0, 1) ** 0.5
    return np.where(q < 1.32, low * (1 - k) + np.maximum(z, POND + 0.22) * k, z)


def g(x, y):
    """Ground under a point."""
    if y < DECK:
        return 0.0
    X, Y = np.array([float(x)]), np.array([float(y)])
    return float(land(X, Y, beside(SHORE_, X, Y)[0])[0])


def ground(mats, time):
    cols = np.arange(-400, 2660, 8.0)
    d = np.concatenate([np.geomspace(DECK - 0.1, 70, 190), np.geomspace(70.8, 1560, 170)])
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, _ = beside(SHORE_, X, D)
    q = pond(X, D)
    green = np.clip((-off - 17) / 9 + 1.6 * (fbm(X, D, 9.0, 4, 52) - 0.5), 0, 1) * np.clip((q - 1.0) / 0.12, 0, 1)
    sheet("ground", mats["sand"], X, D, land(X, D, off), shore=off, green=green)
    # the lake: short waves that run up the beach
    d = np.concatenate([np.geomspace(29, 150, 420), np.geomspace(150.8, 1990, 300)])
    cols = np.arange(-400, 1500, 6.0)
    D, C = np.meshgrid(d, cols, indexing="ij")
    X = (C - 960) * D / 1100
    off, along = beside(SHORE_, X, D)
    z, foam = np.full(X.shape, WATER), np.zeros(X.shape)
    if time == "night":                                              # ice: plates along the shore, pushed up where they meet the beach
        foam = np.clip(1.25 - off / (34 + 46 * fbm(X, D, 60.0, 3, 77)), 0, 1)
        z = z + 0.42 * np.exp(-((off - 2.5) / 2.6) ** 2) * fbm(X, D, 1.6, 3, 78) * 1.6
    else:
        for k, (mid, h, w) in enumerate(((3.6, 0.20, 1.2), (10.5, 0.34, 1.5), (19.0, 0.30, 1.9), (30.0, 0.20, 2.4), (45.0, 0.15, 3.0))):
            p = off - mid - 2.6 * (fbm(along, along * 0 + k, 30.0, 3, 50 + k) - 0.5) * 2
            size = h * (0.25 + 1.3 * fbm(along, along * 0 + 9 * k, 22.0, 2, 60 + k))
            z = z + size * np.where(p < 0, np.exp(-(p / (0.5 * w)) ** 2), np.exp(-(p / (1.5 * w)) ** 2))
            if k < 2:
                strong = np.clip((size - 0.45 * h) / (0.45 * h), 0, 1) * (0.55, 0.60)[k]
                foam = np.maximum(foam, strong * np.exp(-((p + 0.35 * w) / (0.75 * w)) ** 2))
        foam = np.maximum(foam, 0.85 * np.clip(1.1 - np.abs(off - 0.4) / 1.5, 0, 1))
    near = np.clip(off / 2.0, 0, 1)
    sheet("lake", mats["sea"], X, D, WATER + (z - WATER) * near + np.clip(-off * 0.03, -0.1, 0), shore=off, foam=foam)
    # the pond
    a = np.linspace(0, 2 * np.pi, 121)
    r = np.linspace(0.0, 1.25, 40)
    A, R = np.meshgrid(a, r)
    Y = 54 + 26 * R * np.sin(A)
    X = 35 + 0.45 * (Y - 54) + 27 * R * np.cos(A)
    sheet("pond", mats["ice" if time == "night" else "pond"], X, Y, np.full(X.shape, POND))


# ---------------------------------------------------------------------------
# the cliffs
# ---------------------------------------------------------------------------
STEP = np.sqrt((np.diff(CREST_, axis=0) ** 2).sum(1))
RUN = np.r_[0, np.cumsum(STEP)]


def edge(s):
    """Point of the upper edge and the direction towards the lake."""
    x, y = np.interp(s, RUN, CREST_[:, 0]), np.interp(s, RUN, CREST_[:, 1])
    e = 9.0
    dx = np.interp(s + e, RUN, CREST_[:, 0]) - np.interp(s - e, RUN, CREST_[:, 0])
    dy = np.interp(s + e, RUN, CREST_[:, 1]) - np.interp(s - e, RUN, CREST_[:, 1])
    n = np.hypot(dx, dy) + 1e-9
    return x, y, -dy / n, dx / n


def top(s):
    """Height of the plateau."""
    z = s * 0
    h = 68 + 26 * (fbm(s, z, 130.0, 2, 5) - 0.5) + 9 * (fbm(s, z + 3, 24.0, 3, 6) - 0.5)
    return h + 15 * np.exp(-((s - 205) / 62) ** 2)


def toe(s):
    return 37 + 15 * (fbm(s, s * 0, 46.0, 3, 8) - 0.5)


def cliff_height(S, D):
    """Plateau, wall, ribs with knife edges, spires and the slope of rubble at the foot. D = metres towards the lake."""
    H = top(S)
    zero = S * 0
    w = 22 * (fbm(S, zero, 34.0, 3, 9) - 0.42) + 9 * (fbm(S, zero + 7, 10.0, 3, 10) - 0.5) - 5
    Z = np.minimum(H + 0.10 * np.minimum(0, D) * -1, H - 3.1 * np.maximum(0, D - w))
    r = np.random.default_rng(17)
    at_, L = -10.0, RUN[-1]
    cols = S[0]
    while at_ < L:                                                   # ribs
        far = np.interp(at_, RUN, CREST_[:, 1])
        wide = 1.0 + max(0.0, far - 350) / 420
        at_ += r.uniform(7.0, 17.0) * wide
        f, long_, skew, side = r.uniform(0.60, 0.99), r.uniform(9, 30) * min(1.5, wide), r.uniform(-0.38, 0.38), r.uniform(2.3, 3.3)
        i0, i1 = np.searchsorted(cols, (at_ - 34 * wide, at_ + 34 * wide))
        if i1 - i0 < 3:
            continue
        s, d, h = S[:, i0:i1], D[:, i0:i1], H[:, i0:i1]
        c = h * f - 0.80 * np.maximum(0, d) - 3.0 * np.maximum(0, d - long_)
        c = c + 7.5 * (fbm(d, d * 0 + at_, 7.5, 3, 11, True) - 0.5) * np.clip(d / 5, 0, 1)
        wob = 2.2 * (fbm(d, d * 0 + 3 * at_, 11.0, 2, 12) - 0.5) * 2
        rib = c - side / wide ** 0.5 * np.abs(s - at_ - skew * np.maximum(0, d) - wob)
        Z[:, i0:i1] = np.maximum(Z[:, i0:i1], np.where(d > -1, rib, -99))
    for s0, d0, h0, a in ((118, 17, 54, 1.1), (146, 23, 46, 0.9), (168, 15, 66, 1.2), (190, 26, 52, 1.0), (207, 17, 73, 1.15), (229, 25, 55, 0.95), (252, 16, 61, 1.1), (287, 21, 50, 1.0), (322, 18, 55, 1.1), (88, 22, 44, 1.0), (60, 18, 52, 1.1), (380, 20, 48, 1.1)):
        q = np.sqrt(((S - s0) / a) ** 2 + ((D - d0) * 1.1) ** 2)     # spires that stand alone
        bump = 1 + 0.5 * (fbm(S * 1.0, D * 1.0, 5.0, 3, 13) - 0.5)
        Z = np.maximum(Z, h0 - 3.5 * q * bump - 0.10 * q ** 2)
    Z = Z - 3.2 * np.clip(D / 6, 0, 1) * fbm(S + 0.10 * Z, zero + 11, 6.5, 3, 18, True) ** 2       # rills
    rubble = (toe(S) - D) * 0.68 + 2.6 * (fbm(S, D * 0.35, 8.0, 4, 14) - 0.5) - 1.0
    steep = Z > rubble
    Z = np.where(steep, Z + 2.4 * (fbm(S * 1.0, Z * 0.10 + D * 0.2, 3.4, 3, 15) - 0.5), rubble)
    return Z, steep


def cliffs(mats, time):
    L = RUN[-1]
    s = np.concatenate([np.arange(0, 420, 0.55), np.arange(420, 900, 1.2), np.arange(900, L, 2.6)])
    d = np.concatenate([np.arange(-30, -3, 4.5), np.arange(-3, 40, 0.5), np.arange(40, 66, 2.0)])
    S, D = np.meshgrid(s, d)
    Z, steep = cliff_height(S, D)
    x, y, nx, ny = edge(S)
    cap = np.clip(1 - (top(S) - Z) / 2.2, 0, 1)                      # turf on the edge
    green = np.maximum(cap, np.where(steep, 0, np.clip(1.15 - Z / 22, 0, 1) * np.clip(3.2 * (fbm(S, D, 13.0, 4, 16) - 0.40), 0, 1)))
    k = 13                                                           # darker in the gullies, lighter on the edges
    pad = np.pad(Z, ((0, 0), (k, k)), mode="edge")
    c = np.cumsum(np.pad(pad, ((0, 0), (1, 0))), axis=1)
    hollow = np.clip(((c[:, 2 * k + 1:] - c[:, :-2 * k - 1]) / (2 * k + 1) - Z) / 9 + 0.35, 0, 1) * (D > -2)
    sheet("cliffs", mats["clay"], x + nx * D, y + ny * D, Z, green=green, hollow=hollow)
    return steep


def far_land(b):
    """Woods behind the edge, seen as a soft line, and the flat shore beyond the last cliff."""
    for i in range(22):
        px = 636 - 17 * i
        b.box("far1", at(px, 1960) - 20, at(px, 1960) + 20, -1965, -1960, WATER - 2, WATER + 34 * (1 - i / 24) * (0.75 + 0.35 * math.sin(i * 2.1) ** 2))


# ---------------------------------------------------------------------------
# woods
# ---------------------------------------------------------------------------
AUTUMN = ("maple1", "maple2", "gold", "maple3", "maple1", "leaf", "gold", "maple2")


def woods(mats, time):
    r = np.random.default_rng(3)
    winter = time == "night"
    if winter:
        crowns = [[leaves("twigs%d" % i, mats["twig" if i % 3 else "twig2"], 560, 0.055, crown_shape(300 + i), 310 + i)] for i in range(6)]
    else:
        crowns = [[leaves("crown%d" % i, mats[m], 620, 0.100, crown_shape(300 + i), 310 + i)] for i, m in enumerate(AUTUMN)]
    firs = []
    for i in range(3):
        k = [leaves("fir%d" % i, mats["needle"], 620, 0.10, pine_shape(330 + i), 340 + i)]
        if winter:
            white = pine_shape(330 + i)
            k.append(leaves("firsnow%d" % i, mats["snow"], 300, 0.10, lambda q, w=white: (tuple(Vector(w(q)[0]) + Vector((0, 0, 0.05))), (0, 0, 1)), 350 + i))
        firs.append(k)
    q = Builder()
    q.cyl("bark", 0, 0, -0.4, 1.6, 0.06, 0.035, 7)
    for name, (v, f, _) in q.parts.items():
        trunk = bpy.data.meshes.new("trunk")
        trunk.from_pydata([tuple(p) for p in v], [], f)
        trunk.materials.append(mats[name])
    count = 0
    s = 4.0
    while s < RUN[-1] - 4:
        far = float(np.interp(s, RUN, CREST_[:, 1]))
        k = 1.0 + max(0.0, far - 420) / 700
        for row in range(4):
            a, d = s + r.uniform(-2.2, 2.2) * k, -(1.0 + 5.2 * row * k + r.uniform(0, 3.4))
            x, y, nx, ny = (float(v) for v in edge(np.array(a)))
            z = float(top(np.array([a]))[0])
            size = r.uniform(3.4, 5.8) * k * (1 + 0.10 * row)
            fir = r.random() < 0.20
            for me in (firs[r.integers(3)] if fir else crowns[r.integers(len(crowns))]) + ([] if far > 500 else [trunk]):
                put(me, x + nx * d, y + ny * d, z - 0.3 - (0 if fir else 0.5 * size * 0.55), size, r.uniform(0, 6.3), r.uniform(0.95, 1.35))
                count += 1
        s += r.uniform(3.6, 6.2) * k
    # bushes on the rubble, young trees between the cliffs and the pond
    for _ in range(950):
        a = RUN[-1] * r.random() ** 2.2
        d = toe(np.array([a]))[0] * r.uniform(0.42, 1.30)
        x, y, nx, ny = (float(v) for v in edge(np.array(a)))
        Z, steep = cliff_height(np.array([[a]]), np.array([[d]]))
        if steep[0, 0] or fbm(np.array([a]), np.array([d]), 13.0, 4, 16)[0] < 0.42:
            continue
        px, py = x + nx * d, y + ny * d
        off = float(beside(SHORE_, np.array([px]), np.array([py]))[0][0])
        if off > -7:
            continue
        size = r.uniform(0.7, 1.9) * (1.7 if r.random() < 0.16 else 1.0)
        for me in firs[r.integers(3)] if r.random() < 0.18 else crowns[r.integers(len(crowns))]:
            put(me, px, py, max(float(Z[0, 0]), g(px, py)) - 0.75 * size, size, r.uniform(0, 6.3), r.uniform(0.8, 1.15))
    for _ in range(260):
        px, y = r.uniform(1000, 2600), 74 + 130 * r.random() ** 1.3
        x = at(px, y)
        if pond(np.array([x]), np.array([y]))[0] < 1.28 or float(beside(SHORE_, np.array([x]), np.array([y]))[0][0]) > -18:
            continue
        size = r.uniform(0.8, 2.6)
        for me in (firs[r.integers(3)] if r.random() < 0.3 else crowns[r.integers(len(crowns))]) + [trunk]:
            put(me, x, y, g(x, y) - 0.35 * size, size, r.uniform(0, 6.3), r.uniform(0.9, 1.3))
    print("trees:", count)


def maple_tree(mats, px, y, height, lean, seed, count, winter):
    """The big sugar maple at the edge of the picture, with leaves that have their true shape."""
    r = random.Random(seed)
    b, tips = Builder(), []
    x = at(px, y)
    z = g(x, y) - 0.2
    mid, head_ = (x + lean * height * 0.10, y, z + height * 0.20), (x + lean * height * 0.34, y, z + height * 0.38)
    limb(b, "bark", (x, y, z), mid, height * 0.036, height * 0.029, 12)
    limb(b, "bark", mid, head_, height * 0.029, height * 0.025, 12)
    for i in range(5):
        a = 2 * math.pi * i / 5 + r.uniform(-0.3, 0.3)
        grow(b, r, head_, (math.cos(a) + lean * 1.0, math.sin(a) * 0.6, r.uniform(0.25, 0.9)), height * 0.25, height * 0.020, 3, tips)
    b.finish(mats, "maple_wood_")
    if winter:
        rng = random.Random(seed + 1)
        V, F = [], []
        for t in tips:                                               # snow on the twigs
            for _ in range(2):
                p = Vector(t) + Vector((rng.gauss(0, 0.10), rng.gauss(0, 0.10), 0.03))
                o = len(V)
                V += [tuple(p + Vector((u * 0.11, v * 0.05, 0.02 * (u > 0)))) for u, v in ((-1, 0), (0, -1), (1, 0), (0, 1))]
                F.append((o, o + 1, o + 2, o + 3))
        me = bpy.data.meshes.new("twigsnow")
        me.from_pydata(V, [], F)
        me.materials.append(mats["snow"])
        put(me, 0, 0)
        return
    for i, m in enumerate(("maple1", "maple2", "gold", "maple1", "maple3")):
        rng = random.Random(seed * 7 + i)
        V, F = [], []
        for _ in range(count // 5):
            p = Vector(rng.choice(tips)) + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.7))) * 0.30
            n = Vector((rng.uniform(-0.8, 0.8), -1.0 + rng.uniform(-0.5, 0.9), rng.uniform(0.0, 1.0))).normalized()
            a = Vector((0, 0, -1)) - n * (-n.z)
            a = a.normalized() if a.length > 0.05 else n.orthogonal().normalized()
            a.rotate(Matrix.Rotation(rng.uniform(-0.9, 0.9), 3, n))
            c, s, o = n.cross(a), rng.uniform(0.075, 0.125), len(V)
            V += [tuple(p + c * (u * s * 1.7) + a * ((w - 0.3) * s * 1.35)) for u, w in MAPLE]
            F.append(tuple(range(o, o + len(MAPLE))))
        me = bpy.data.meshes.new("mapleleaves%d" % i)
        me.from_pydata(V, [], F)
        me.materials.append(mats[m])
        put(me, 0, 0)


def reeds(mats, time):
    """Cattails round the pond, tufts of grass on the sand."""
    r = random.Random(21)
    b = Builder()
    for k in range(64):
        a = r.choice([r.uniform(-0.9, 0.7), r.uniform(2.6, 4.1), r.uniform(0.5, 2.9)])
        q = r.uniform(0.98, 1.10)
        y = 54 + 26 * q * math.sin(a)
        x = 35 + 0.45 * (y - 54) + 27 * q * math.cos(a)
        if k < 42 and time == "night":
            continue
        for _ in range(9):
            u, v, h = x + r.gauss(0, 0.5), y + r.gauss(0, 0.4), r.uniform(0.9, 1.8)
            t = (u + r.uniform(-0.25, 0.25), -v, POND + h)
            b.bar("reed", (u, -v, POND - 0.1), t, 0.030)
            if r.random() < 0.4:
                b.cyl("cattail", t[0], t[1], t[2] - 0.05, t[2] + 0.20, 0.045, n=6)
    for _ in range(330):
        px, y = r.uniform(-340, 2560), DECK + 1.0 + 30 * r.random() ** 1.6
        x = at(px, y)
        off = float(beside(SHORE_, np.array([x]), np.array([y]))[0][0])
        if off > -9 or pond(np.array([x]), np.array([y]))[0] < 1.05 or r.random() < 0.45 * (off > -20) or math.hypot(x - at(*FIRE), y - FIRE[1]) < 3.0:
            continue
        z = g(x, y)
        for _ in range(r.randrange(7, 16)):
            a, h = r.uniform(0, 6.28), r.uniform(0.18, 0.48)
            b.bar("grass1" if r.random() < 0.6 else "grass2", (x + 0.05 * math.cos(a), -y + 0.05 * math.sin(a), z - 0.03), (x + h * 0.55 * math.cos(a), -y + h * 0.55 * math.sin(a), z + h), 0.016)
    b.finish(mats, "r_")


# ---------------------------------------------------------------------------
# across the water
# ---------------------------------------------------------------------------
def city(b, night):
    """Toronto, small on the horizon: towers of glass, the dome and the very tall tower with its pod."""
    r = random.Random(33)
    y = 1900.0
    k = y / 1100
    lamps = []
    spots = [(px, 18 + 46 * math.exp(-((px - 430) / 62.0) ** 2) * r.uniform(0.55, 1.25) + 20 * math.exp(-((px - 560) / 26.0) ** 2) * r.uniform(0.6, 1.1)) for px in [300 + 7.6 * i for i in range(42)]]
    for px, h in spots:
        x, w = at(px, y), r.uniform(4.0, 8.5) * k
        m = r.choice(["tower1", "tower2", "tower3", "tower1"])
        d = r.uniform(-20, 20)
        b.box(m, x - w / 2, x + w / 2, -y + d - w / 2, -y + d + w / 2, WATER - 1, WATER + h * k)
        if h > 48:
            b.box(m, x - w * 0.28, x + w * 0.28, -y + d - 4, -y + d + 4, WATER + h * k, WATER + (h + 5) * k)
        if night:
            for _ in range(int(h * 0.55)):
                u, z = x + r.uniform(-0.42, 0.42) * w, WATER + r.uniform(3, h * 0.97) * k
                b.box("warm" if r.random() < 0.7 else "warm2", u - 1.0, u + 1.0, -y + d + w / 2, -y + d + w / 2 + 0.5, z - 0.8, z + 0.8)
    x = at(474, y)                                                   # the tower
    Z = lambda p: WATER + p * k
    for a in (90, 210, 330):
        q = math.radians(a)
        b.cyl("tower2", x + 2.6 * math.cos(q), -y + 30 + 2.6 * math.sin(q), Z(-1), Z(40), 3.6, 1.2, 8)
    b.cyl("tower2", x, -y + 30, Z(-1), Z(84), 4.8, 2.5, 12)
    b.cyl("tower2", x, -y + 30, Z(82), Z(85), 3.0, 8.4, 20)
    b.cyl("tower1", x, -y + 30, Z(85), Z(89), 8.6, 8.2, 20)
    b.cyl("tower2", x, -y + 30, Z(89), Z(91.5), 8.2, 4.0, 20)
    b.cyl("tower2", x, -y + 30, Z(91), Z(103), 2.3, 1.7, 10)
    b.cyl("tower1", x, -y + 30, Z(103), Z(105), 2.9, 2.9, 12)
    b.cyl("tower2", x, -y + 30, Z(105), Z(124), 1.2, 0.35, 8)
    b.ball("tower3", at(520, y), -y + 40, Z(0), 11 * k, 0.72, 20, True)
    if night:
        b.cyl("neon", x, -y + 30, Z(85.6), Z(88.2), 8.8, 8.4, 20)
        for p in (30, 50, 70, 97):
            b.cyl("neon", x, -y + 30, Z(p), Z(p + 1.2), 4.6 - 0.025 * p, n=10)
        b.ball("redlamp", x, -y + 34, Z(124), 2.0, 1, 8)
        lamps.append(Vector((x, y - 30, Z(124))))
    for px, h, w in ((265, 7, 60), (200, 6, 70), (110, 7, 90), (-10, 6, 120), (-150, 7, 120), (-300, 7, 120), (625, 6, 30)):       # low shore beside the city
        for i in range(7):
            b.ball("far1", at(px + w * (i / 7 - 0.5), y), -y, WATER, h * k * r.uniform(0.7, 1.15), 0.9, 8)
    return lamps


def breakwater(b, night):
    r = random.Random(14)
    lamps = []
    for i in range(90):
        t = i / 89
        px, y = 372 + 330 * t, 168 - 26 * t + r.uniform(-1.4, 1.4)
        for z, s in ((WATER - 0.1, 1.6), (WATER + 1.0, 1.15)):
            stone(b, at(px, y), y, z, s * r.uniform(0.75, 1.2), 0.8, 300 + i, "snowrock" if night else "rock")
    x, y = at(386, 166), 166
    with b.push(x, -y, WATER + 1.5):
        b.cyl("s_white", 0, 0, 0, 0.9, 1.9, n=12)
        for k in range(4):
            b.cyl("s_red" if k % 2 == 0 else "s_white", 0, 0, 0.9 + 1.6 * k, 2.5 + 1.6 * k, 1.25 - 0.14 * k, 1.11 - 0.14 * k, 14)
        b.cyl("iron", 0, 0, 7.3, 7.5, 1.25, n=14)
        b.cyl("warm" if night else "glass", 0, 0, 7.5, 8.5, 0.55, n=10)
        b.cyl("s_red", 0, 0, 8.5, 9.3, 0.85, 0.05, 12)
    lamps.append(Vector((x, y - 1, WATER + 9.5)))
    if not night:                                                    # yachts in the shelter of the stones
        for i in range(13):
            px, d = 560 + 23 * i + r.uniform(-7, 7), 255 + r.uniform(-28, 28) + 8 * i
            x = at(px, d)
            if float(beside(SHORE_, np.array([x]), np.array([d]))[0][0]) < 6:
                continue
            with b.push(x, -d, WATER, r.uniform(-25, 25)):
                b.extrude("s_white", [(-4.6, 1.0), (-4.2, -0.3), (3.4, -0.3), (5.2, 1.2)], -1.2, 1.2)
                b.box(r.choice(["s_navy", "s_red", "s_teal"]), -4.4, 4.6, -1.23, 1.23, 0.5, 0.72)
                b.box("s_white", -1.9, 1.2, -0.8, 0.8, 1.0, 1.6)
                b.bar("steel", (0.5, 0, 1), (0.5, 0, r.uniform(11, 14.5)), 0.16)
                b.bar("s_navy", (0.3, 0, 2.1), (-3.9, 0, 2.2), 0.34)
                for q in (-4.4, 5.0):
                    b.bar("steel", (0.5, 0, 11.3), (q, 0, 1.1), 0.05)
    return lamps


# ---------------------------------------------------------------------------
# boardwalk
# ---------------------------------------------------------------------------
def boardwalk(b):
    r = random.Random(9)
    u, k = -13.2, 0
    while u < 15.5:
        w = 0.150
        y = 1.2 + 2.9 * ((k * 0.37) % 1)
        ends = [1.2, y, y + 2.9, y + 5.8, DECK]
        for p, q in zip(ends, ends[1:]):
            q = min(q, DECK)
            if q - p < 0.05:
                continue
            z = r.uniform(-0.004, 0.003)
            b.box(r.choice(["deck1", "deck2", "deck3", "deck2"]), u + 0.004, u + w - 0.005, -q + 0.003, -p - 0.003, -0.05, z)
            for e in (p + 0.10, q - 0.10):
                b.ball("iron", u + w / 2, -e, z, 0.009, 0.4, 6)
        u += w
        k += 1
    b.box("dark", -13.5, 15.6, -DECK + 0.2, -1.0, -0.30, -0.06)
    b.box("deck3", -13.5, 15.6, -DECK - 0.11, -DECK - 0.003, -0.24, 0.004)      # beam along the edge
    for i in range(16):
        u = -13 + 1.9 * i
        b.box("deck1", u - 0.11, u + 0.11, -DECK - 0.24, -DECK - 0.11, -0.9, -0.02)


# ---------------------------------------------------------------------------
# things along the boardwalk
# ---------------------------------------------------------------------------
def person(b, x, y, turn, r, does=None, winter=False, z=None, **k):
    """People of the harbour stage in checked shirts."""
    plain, skirt = b._add, r.choice(["plaid1", "plaid2", "plaid3", "plaid1"])
    swap = {"oil": skirt, "knit1": "plaid1", "s_teal": "plaid2", "s_green": "plaid3"} if not winter else {"oil": r.choice(["parka1", "parka2", "s_red"])}
    b._add = lambda m, *q, **w: plain(swap.get(m, m), *q, **w)
    if does is None:
        does = r.choice(["mug", "crossed", "clap", "cheer", "point", "photo", "", "mug"])
    citizen(b, x, y, turn, r, does, wet=False, z=g(x, y) if z is None else z, **k)
    b._add = plain


def chair(b, x, y, z, turn, m="chair"):
    """Broad wooden garden chair with a fan of slats as its back and wide arms."""
    with b.push(x, -y, z, turn):
        for s in (-0.30, 0.30):
            b.bar(m, (s, 0.42, 0.0), (s, 0.42, 0.56), 0.08)
            b.bar(m, (s, 0.44, 0.36), (s, -0.52, 0.02), 0.085)
            b.box(m, s - 0.10 + (0.06 if s > 0 else -0.06), s + 0.10 + (0.06 if s > 0 else -0.06), -0.34, 0.52, 0.56, 0.59)
            b.bar(m, (s, -0.28, 0.20), (s, -0.34, 0.58), 0.06)
        for k in range(6):
            b.box(m, -0.30, 0.30, 0.40 - 0.13 * k, 0.51 - 0.13 * k, 0.375 - 0.035 * k, 0.400 - 0.035 * k)
        for k in range(7):
            a = (k - 3) * 0.085
            h = 0.86 - 0.030 * (k - 3) ** 2
            b.bar(m, (0.082 * (k - 3), -0.30, 0.20), (0.082 * (k - 3) + math.sin(a) * h * 0.7, -0.30 - 0.36 * h, 0.20 + h), 0.072)
        b.box(m, -0.30, 0.30, -0.44, -0.40, 0.60, 0.68)


def camp_fire(b, x, y, lit):
    r = random.Random(1)
    with b.push(x, -y, g(x, y)):
        for k in range(11):
            a = 2 * math.pi * k / 11
            b.ball("rock", 0.52 * math.cos(a), 0.52 * math.sin(a), 0.07, r.uniform(0.11, 0.16), 0.75, 8)
        for k in range(7):
            a = 2 * math.pi * k / 7 + 0.3
            b.bar("dark" if lit else "log", (0.40 * math.cos(a), 0.40 * math.sin(a), 0.05), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.50), 0.085)
        b.cyl("dark", 0, 0, 0.0, 0.03, 0.44, 0.40, 14)
        if lit:
            for _ in range(16):
                a, q = r.uniform(0, 6.28), r.uniform(0.02, 0.24)
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 0.10, 0.12 + r.uniform(0.5, 1.15) * (1.2 - 2.4 * q), 0.12, 0.0, 7)
            for _ in range(7):                                       # the bright heart of it, nearer to the viewer
                a, q = r.uniform(3.5, 5.9), r.uniform(0.10, 0.26)
                b.cyl("flame2", q * math.cos(a), q * math.sin(a), 0.10, 0.10 + r.uniform(0.30, 0.55) * (1.2 - 2.0 * q), 0.085, 0.0, 7)
        for j in range(5):                                           # logs to burn
            tube(b, "log", (1.55, -0.55 + 0.17 * (j % 3), 0.08 + 0.15 * (j // 3)), (2.25, -0.50 + 0.17 * (j % 3), 0.08 + 0.15 * (j // 3)), 0.080, n=10)


def canoe(b, x, y, z, turn, m="canoe", tilt=0.0):
    """Canoe of cedar and canvas, 4.9 m, with two thwarts and a paddle."""
    with b.push(x, -y, z, turn):
        b.m = b.m @ Matrix.Rotation(math.radians(tilt), 4, "X")
        n, rows = 26, []
        for i in range(n + 1):
            t = 2 * i / n - 1
            rows.append((2.45 * t, 0.43 * (1 - abs(t) ** 2.6) + 0.004, 0.20 * abs(t) ** 3.4, 0.05 * abs(t) ** 6))
        for inner in (0, 1):
            V, F = [], []
            m_ = 9
            for u, w, up, low in rows:
                for j in range(m_ + 1):
                    a = math.pi * j / m_
                    V.append((u * (1 - 0.004 * inner), w * (1 - 0.06 * inner) * math.cos(a) * (abs(math.sin(a)) ** 0.0), low + 0.02 * inner + (0.36 + up) * (1 - math.sin(a) ** 0.55)))
            for i in range(n):
                for j in range(m_):
                    o = i * (m_ + 1) + j
                    F.append((o, o + 1, o + m_ + 2, o + m_ + 1))
            b._add("cedar" if inner else m, V, [q[::-1] for q in F] if inner else F, True)
        for s in (-1, 1):
            for p, q in zip(rows, rows[1:]):
                b.bar("cedar2", (p[0], s * p[1], 0.37 + p[2]), (q[0], s * q[1], 0.37 + q[2]), 0.035)
        for u in (-0.85, 0.85):
            w = np.interp(u, [q[0] for q in rows], [q[1] for q in rows])
            b.box("cedar2", u - 0.05, u + 0.05, -w, w, 0.33, 0.36)
        for u in (-1.55, 1.55):
            b.box("cedar2", u - 0.14, u + 0.14, -0.30, 0.30, 0.27, 0.30)
        b.bar("cedar2", (-1.2, 0.10, 0.39), (0.6, -0.16, 0.42), 0.032)
        b._add("cedar2", [(0.6, -0.10, 0.42), (0.6, -0.22, 0.42), (1.15, -0.32, 0.43), (1.15, -0.14, 0.43)], [(0, 1, 2, 3), (3, 2, 1, 0)])


def goose(b, x, y, z, turn, pose="up", s=1.0):
    """Canada goose: brown body, black neck, white chin."""
    with b.push(x, -y, z, turn):
        b.m = b.m @ Matrix.Scale(s, 4)
        for v in (-0.07, 0.07):
            b.bar("dark", (0.02, v, 0.24), (0.04, v, 0.0), 0.022)
            b.box("dark", 0.0, 0.11, v - 0.04, v + 0.04, 0.0, 0.015)
        chain(b, "goose", [(-0.34, 0, 0.36, 0.045), (-0.16, 0, 0.35, 0.135), (0.06, 0, 0.35, 0.155), (0.20, 0, 0.38, 0.110)], 12)
        b.ball("goose2", 0.16, 0, 0.35, 0.130, 1.0, 10)
        b.ball("s_white", -0.20, 0, 0.27, 0.105, 0.8, 9)
        for v in (-1, 1):
            chain(b, "goose3", [(0.06, v * 0.10, 0.40, 0.085), (-0.18, v * 0.09, 0.39, 0.065), (-0.40, v * 0.05, 0.38, 0.020)], 8)
        b.bar("black", (-0.32, 0, 0.37), (-0.47, 0, 0.35), 0.06)
        neck = {"up": [(0.22, 0, 0.42, 0.065), (0.29, 0, 0.60, 0.042), (0.28, 0, 0.78, 0.038), (0.31, 0, 0.86, 0.050)],
                "eat": [(0.22, 0, 0.40, 0.065), (0.38, 0, 0.40, 0.042), (0.47, 0, 0.24, 0.038), (0.50, 0, 0.12, 0.048)],
                "honk": [(0.22, 0, 0.42, 0.065), (0.36, 0, 0.50, 0.042), (0.52, 0, 0.56, 0.038), (0.62, 0, 0.60, 0.050)]}[pose]
        chain(b, "black", neck, 10)
        u, _, h, _ = neck[-1]
        for v in (-1, 1):
            b.ball("s_white", u - 0.01, v * 0.030, h - 0.018, 0.034, 1.0, 8)
        e = {"up": (0.10, -0.02), "eat": (0.05, -0.09), "honk": (0.10, -0.01)}[pose]
        b.bar("black", (u + 0.02, 0, h), (u + 0.02 + e[0], 0, h + e[1]), 0.030)


def beaver(b, x, y, z, turn):
    """Sits up and gnaws at a birch; the tail lies flat behind it."""
    with b.push(x, -y, z, turn):
        m = "beaver"
        chain(b, m, [(-0.10, 0, 0.16, 0.17), (0.0, 0, 0.32, 0.165), (0.07, 0, 0.47, 0.120), (0.13, 0, 0.60, 0.100)], 14)
        chain(b, m, [(0.17, 0, 0.60, 0.080), (0.25, 0, 0.58, 0.055)], 10)
        b.ball("dark", 0.305, 0, 0.595, 0.024, 0.9, 7)
        b.box("s_yellow", 0.272, 0.290, -0.020, 0.020, 0.500, 0.540)
        for s in (-1, 1):
            b.ball("dark", 0.205, s * 0.062, 0.645, 0.014, 1, 6)
            b.ball("beaver2", 0.095, s * 0.085, 0.685, 0.030, 1, 8)
            chain(b, m, [(0.08, s * 0.10, 0.44, 0.045), (0.24, s * 0.08, 0.40, 0.034)], 8)
            chain(b, "beaver2", [(0.02, s * 0.13, 0.05, 0.055), (0.17, s * 0.14, 0.03, 0.030)], 8)
        V = [(-0.24 - 0.50 * t, w * 0.13 * math.sin(math.pi * (0.16 + 0.80 * t)) ** 0.6, 0.035) for t in [i / 9 for i in range(10)] for w in (-1, 1)]
        b._add("beaver3", V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(9)] + [(2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(9)])
        tube(b, "birch", (0.30, -0.42, 0.36), (0.30, 0.44, 0.44), 0.040, 0.034, 10)


def stump(b, x, y, z, r):
    """Birch felled by the beaver."""
    b.cyl("birch", x, -y, z - 0.1, z + 0.34, 0.115, 0.10, 12)
    b.cyl("cedar", x, -y, z + 0.34, z + 0.52, 0.10, 0.012, 12)
    p, q = (x + 0.15, y + 0.1, z + 0.50), (x + 3.5, y + 0.9, z + 0.18)
    limb(b, "birch", p, q, 0.085, 0.030, 12)
    for i in range(26):
        t = r.uniform(0.05, 0.9)
        c = [p[k] + (q[k] - p[k]) * t for k in range(3)]
        b.box("dark", c[0] - 0.03, c[0] + 0.03, -c[1] - 0.02, -c[1] + 0.10 * (1 - 0.5 * t), c[2] + 0.02, c[2] + 0.034)


def raccoon(b, u, v, z, turn):
    """Out of the bin up to the chest, chips in its paws."""
    with b.push(u, v, z, turn):
        m = "coon"
        chain(b, m, [(0, 0, -0.10, 0.125), (0, 0.02, 0.10, 0.115), (0, 0.05, 0.22, 0.085)], 12)
        b.ball(m, 0, 0.08, 0.33, 0.105, 0.92, 12)
        b.ball("s_white", 0, 0.155, 0.300, 0.058, 0.8, 10)
        b.box("black", -0.085, 0.085, 0.130, 0.172, 0.325, 0.372)
        b.ball("black", 0, 0.212, 0.305, 0.020, 0.9, 7)
        for s in (-1, 1):
            b.ball("s_white", s * 0.040, 0.168, 0.392, 0.026, 0.7, 7)
            b.ball("s_white", s * 0.040, 0.176, 0.350, 0.010, 1, 6)
            b.ball(m, s * 0.078, 0.065, 0.425, 0.036, 1.1, 8)
            chain(b, m, [(s * 0.10, 0.06, 0.16, 0.036), (s * 0.085, 0.20, 0.13, 0.026), (s * 0.035, 0.24, 0.19, 0.022)], 8)
        for k in range(5):
            b.bar("chips", (-0.03 + 0.015 * k, 0.25, 0.17), (-0.05 + 0.025 * k, 0.27, 0.26), 0.014)
    for k in range(6):                                               # the tail hangs over the rim
        t = k / 5
        b.ball("black" if k % 2 else m, u - 0.20 - 0.10 * t, v + 0.16 + 0.04 * t, z + 0.06 - 0.34 * t, 0.058 - 0.012 * t, 1.15, 9)


def flag(b, x, y, z, h, w=2.6):
    """The maple leaf flag in a light wind."""
    b.cyl("s_white", x, -y, z, z + h, 0.045, 0.03, 10)
    b.ball("gold2", x, -y, z + h + 0.05, 0.07, 1, 8)
    wave = lambda t: 0.16 * math.sin(5.2 * t) * min(1, 3 * t)
    d = w / 2
    n = 24
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        m = "s_red" if t1 <= 0.251 or t0 >= 0.749 else "s_white"
        P = [(x + 0.05 + w * t, -y + wave(t), z + h - 0.1 - c - 0.10 * t * t) for t, c in ((t0, 0), (t1, 0), (t1, d), (t0, d))]
        b._add(m, P, [(0, 1, 2, 3), (3, 2, 1, 0)])
    V = []
    for u, v in MAPLE:
        t = 0.5 + u * d * 0.62 / w
        V.append((x + 0.05 + w * t, -y + wave(t) + 0.02, z + h - 0.1 - d * (0.60 - v * 0.47) - 0.025))
    b._add("s_red", V, [tuple(range(len(V)))[::-1], tuple(range(len(V)))])


def hut(b, mats, x, y, r, lit, winter):
    """Log cabin that sells chips with cheese and gravy."""
    z = g(x, y) + 0.10
    with b.push(x, -y, z, look_at_viewer(x, y) + 7):
        w, d = 1.75, 1.15
        b.box("deck3", -w - 0.5, w + 0.5, -d - 0.3, d + 0.75, -0.55, 0.0)
        for k in range(13):                                          # logs, above the counter only at the back and the sides
            q = 0.10 + 0.19 * k
            if q < 1.02 or q > 2.15:
                tube(b, "log2", (-w - 0.14, d, q), (w + 0.14, d, q), 0.100, n=10)
            tube(b, "log2", (-w - 0.14, -d, q), (w + 0.14, -d, q), 0.100, n=8)
            for s in (-1, 1):
                tube(b, "log2", (s * w, -d - 0.14, q + 0.09), (s * w, d + 0.14, q + 0.09), 0.100, n=10)
        b.box("warm3" if lit else "inside", -w + 0.1, w - 0.1, -d + 0.14, -d + 0.18, 0.9, 2.4)
        b.box("cedar2", -w - 0.05, w + 0.05, d - 0.05, d + 0.42, 1.06, 1.11)
        for s in (-1, 1):
            b.bar("log2", (s * (w - 0.06), d + 0.02, 1.0), (s * (w - 0.06), d + 0.02, 2.3), 0.14)
        for s in (-1, 1):                                            # roof
            q = [(s * (d + 0.62), 2.28), (0.0, 3.30), (0.0, 3.42), (s * (d + 0.62), 2.40)]
            b.roof("roofing", -w - 0.45, w + 0.45, q if s > 0 else q[::-1])
            if winter:
                q = [(s * (d + 0.66), 2.40), (0.0, 3.42), (0.0, 3.66), (s * (d + 0.70), 2.58)]
                b.roof("snow", -w - 0.50, w + 0.50, q if s > 0 else q[::-1])
        b.cyl("rock", -1.1, -0.45, 2.6, 3.9, 0.20, n=8)
        with b.push(0, 1.30, 2.84 if winter else 2.66):                                  # board on the roof
            b.box("cedar2", -1.42, 1.42, 0.0, 0.06, -0.05, 0.62)
            b.box("s_red", -1.36, 1.36, 0.06, 0.07, 0.0, 0.57)
            writing(b, mats, "POUTINE", 0.46, 0, 0.075, 0.13)
            for s in (-1, 1):
                b._add("s_white", [(s * 1.12 + u * 0.20, 0.076, 0.27 + v * 0.20) for u, v in MAPLE], [tuple(range(len(MAPLE)))[::-1], tuple(range(len(MAPLE)))])
        b.box("dark", -1.62, -0.98, d + 0.10, d + 0.14, 0.30, 0.92)
        for k, t in enumerate(("Poutine", "Maple Fudge", "Cocoa")):
            writing(b, mats, t, 0.105, -1.30, d + 0.145, 0.76 - 0.17 * k)
        for k in range(5):                                           # paper cups with chips, cheese and gravy
            u = 0.15 + 0.30 * k
            b.cyl("s_white", u, d + 0.20, 1.11, 1.24, 0.060, 0.085, 10)
            for j in range(6):
                a = j * 1.05
                b.bar("chips", (u + 0.03 * math.cos(a), d + 0.20 + 0.03 * math.sin(a), 1.20), (u + 0.075 * math.cos(a), d + 0.20 + 0.075 * math.sin(a), 1.32), 0.020)
            b.ball("gravy", u, d + 0.21, 1.255, 0.062, 0.5, 8)
        for u in (-1.35, -1.05, -0.75):                              # syrup in bottles shaped like a leaf
            b._add("syrup", [(u + p * 0.17, d + 0.24, 1.17 + q * 0.14) for p, q in MAPLE], [tuple(range(len(MAPLE)))[::-1], tuple(range(len(MAPLE)))])
            b.cyl("s_white", u, d + 0.23, 1.29, 1.35, 0.022, n=7)
        citizen(b, 0.98, 0.35, 0, r, "", seller=True)
        with b.push(w + 0.85, d + 0.35, -0.10, -6):                  # the bin and its guest
            b.cyl("s_green", 0, 0, 0, 0.80, 0.27, 0.30, 16)
            b.cyl("dark", 0, 0, 0.78, 0.84, 0.32, n=16)
            b.cyl("s_green", -0.46, 0.22, 0.0, 0.06, 0.33, 0.30, 16)
            raccoon(b, 0, 0.03, 0.86, 12)
            for k in range(4):
                b.bar("chips", (0.3 + 0.1 * k, 0.25 + 0.06 * (k % 2), 0.0), (0.38 + 0.1 * k, 0.30, 0.02), 0.02)
    return Vector((x, y - 2.0, z + 2.1))


def sign(b, mats, x, y):
    """Board of thick planks with carved letters between two logs."""
    z = g(x, y)
    with b.push(x, -y, z, look_at_viewer(x, y) - 4):
        for u in (-1.28, 1.28):
            b.cyl("log2", u, 0, -0.3, 1.16, 0.115, n=12)
            b.cyl("log2", u, 0, 1.16, 1.24, 0.115, 0.03, 12)
        for k, h in enumerate((0.18, 0.46, 0.74)):
            b.box(("cedar2", "cedar", "cedar2")[k], -1.20, 1.20, -0.05, 0.05, h, h + 0.27)
        writing(b, mats, "SCARBOROUGH BLUFFS", 0.178, 0, 0.055, 0.805)
        writing(b, mats, "Lake Ontario", 0.175, 0, 0.055, 0.535)
        writing(b, mats, "TORONTO · CANADA", 0.150, 0, 0.055, 0.265)
    with b.push(x + 1.75, -y - 0.15, z, look_at_viewer(x, y) + 8):      # warning
        b.bar("log2", (0, 0, -0.2), (0, 0, 0.92), 0.09)
        b.extrude("s_yellow", [(0, -0.30), (0.30, 0), (0, 0.30), (-0.30, 0)], 0.05, 0.075, 0, 0.85)
        b._add("black", [(-0.17, 0.077, 0.74), (0.0, 0.077, 0.74), (0.0, 0.077, 0.90), (0.06, 0.077, 0.94), (-0.10, 0.077, 1.02), (-0.17, 0.077, 0.94)], [(0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0)])
        for u, v in ((0.08, 0.86), (0.13, 0.79), (0.07, 0.75)):
            b.extrude("black", disc(0.022, 8), 0.075, 0.079, u, v)


def musician(b, x, y, z, turn, r, plays, winter):
    """Sydney's rock musicians, here in checked shirts, woollen hats and work trousers."""
    plain, shirt, hat = b._add, r.choice(["plaid1", "plaid2", "plaid3"]), r.choice(["s_red", "s_navy", "s_white"])
    swap = {"black": shirt, "s_white": shirt, "s_red": shirt, "s_navy": hat, "s_green": hat, "s_yellow": hat} if plays != "guitar" else {"black": shirt, "s_white": shirt, "s_navy": hat, "s_green": hat, "s_yellow": hat}
    b._add = lambda m, *q, **w: plain(swap.get(m, m), *q, **w)
    sydney.visitor(b, x, y, turn, r, plays, z=z, sits=plays == "drums", band=True)
    b._add = plain


def band(b, r, lit, winter):
    """Four of them on a low stage of logs, a canoe as the roof over their heads."""
    x, y = at(*BAND), BAND[1]
    z = g(x, y) + 0.38
    b.box("deck2", x - 2.9, x + 2.9, -y - 1.7, -y + 0.9, z - 0.08, z)
    for k in range(3):
        tube(b, "log2", (x - 3.0, -y + 0.80 - 1.15 * k, z - 0.22), (x + 3.0, -y + 0.80 - 1.15 * k, z - 0.22), 0.14, n=10)
    for s in (-1, 1):
        b.bar("log2", (x + s * 2.7, -y - 1.5, z), (x + s * 2.55, -y - 1.4, z + 2.75), 0.12)
        b.bar("log2", (x + s * 2.7, -y + 0.6, z), (x + s * 2.55, -y - 1.2, z + 2.75), 0.09)
    canoe(b, x, y + 1.35, z + 3.14, 0, "canoe2", 180)
    if winter:
        chain(b, "snow", [(x - 1.9, -y - 1.35, z + 3.10, 0.07), (x - 0.8, -y - 1.35, z + 3.11, 0.16), (x + 0.8, -y - 1.35, z + 3.11, 0.16), (x + 1.9, -y - 1.35, z + 3.10, 0.07)], 10)
    for u, w in ((-2.15, 0.8), (1.95, 0.9)):
        b.box("black", x + u - w / 2, x + u + w / 2, -y - 1.35, -y - 0.98, z, z + 0.74)
        b.box("dark2", x + u - w / 2 + 0.05, x + u + w / 2 - 0.05, -y - 0.98, -y - 0.97, z + 0.06, z + 0.56)
    drum_kit(b, x, y + 0.75, z, look_at_viewer(x, y))
    musician(b, x - 0.02, y + 1.10, z, look_at_viewer(x, y), r, "drums", winter)
    for u, d, what in ((-1.75, 0.10, "guitar"), (-0.62, -0.50, "sing"), (1.55, 0.05, "bass")):
        musician(b, x + u, y + d, z, look_at_viewer(x + u, y) + (8 if u < 0 else -8), r, what, winter)
    return Vector((x, y - 2.0, z + 2.9)), z


def skater(b, x, y, turn, r, team, goalie=False):
    """Hockey on the pond: bent knees, helmet, stick on the ice."""
    a, c = {"red": ("s_red", "s_white"), "blue": ("s_navy", "s_yellow")}[team]
    f = r.choice((-1, 1))
    with b.push(x, -y, POND + 0.02, turn):
        wide = 0.27 if goalie else r.uniform(0.14, 0.24)
        for s in (-1, 1):
            step = 0.0 if goalie else s * f * r.uniform(0.12, 0.34)
            tube(b, c, (s * wide, step, 0.13), (s * wide * 0.95, step * 0.5 + 0.16, 0.50), 0.066, 0.082)
            tube(b, "dark", (s * wide * 0.95, step * 0.5 + 0.16, 0.48), (s * 0.10, -0.06, 0.84), 0.105, 0.120)
            b.box("black", s * wide - 0.045, s * wide + 0.045, step - 0.12, step + 0.16, 0.04, 0.15)
            b.box("steel", s * wide - 0.008, s * wide + 0.008, step - 0.15, step + 0.18, 0.0, 0.045)
            if goalie:
                b.box("s_white", s * wide - 0.13, s * wide + 0.13, 0.20, 0.27, 0.05, 0.72)
        tube(b, a, (0, -0.05, 0.82), (0, 0.08, 1.05), 0.170, 0.190, 12)
        tube(b, a, (0, 0.08, 1.05), (0, 0.18, 1.34), 0.195, 0.150, 12)
        tube(b, c, (0, -0.03, 0.87), (0, 0.00, 0.93), 0.185, 0.190, 12)
        b.ball("skin1", 0, 0.28, 1.50, 0.095, 1.15, 10)
        b.ball(a, 0, 0.245, 1.545, 0.118, 1.0, 12, True)
        g1, g2 = (f * 0.08, 0.42, 1.10), (f * 0.24, 0.50, 0.80)
        for s, h in ((-f, g1), (f, g2)):
            e = (s * 0.32, 0.22, 1.05)
            tube(b, a, (s * 0.17, 0.15, 1.28), e, 0.075, 0.066)
            tube(b, a, e, h, 0.064, 0.050)
            b.ball("black", *h, 0.062, 1, 8)
        foot = (f * 0.52, 1.02, 0.05)
        b.bar("cedar", (g1[0] - f * 0.05, g1[1] - 0.10, g1[2] + 0.10), foot, 0.032)
        b.bar("black", foot, (foot[0] + f * 0.04, foot[1] + 0.30, 0.05), 0.055)


def hockey(b, r):
    """A match on the frozen pond, string lights on poles round the ice."""
    for x, y, t, team, k in ((11.6, 42.0, -95, "red", 0), (13.6, 39.0, 60, "blue", 0), (16.6, 43.5, -85, "red", 0), (19.0, 38.5, -60, "blue", 0), (14.2, 50, -60, "blue", 0), (21, 50, -110, "red", 0), (25, 42, -100, "red", 0), (36, 46, -90, "blue", 0),
                             (30, 56, 120, "red", 0), (50, 58, -110, "blue", 0), (8.8, 43.5, 90, "blue", 1), (60, 60, -95, "red", 1)):
        skater(b, x, y, t + r.uniform(-25, 25), r, team, bool(k))
    b.cyl("black", 10.6, -41.2, POND + 0.01, POND + 0.06, 0.075, n=10)
    for x, y, t in ((7.3, 43.6, 90), (61.6, 60.3, -95)):             # goals
        with b.push(x, -y, POND, t):
            for s in (-0.92, 0.92):
                b.bar("s_red", (s, 0, 0), (s, 0, 1.22), 0.08)
                b.bar("s_red", (s, 0, 1.22), (s, -0.9, 0.0), 0.05)
            b.bar("s_red", (-0.92, 0, 1.22), (0.92, 0, 1.22), 0.08)
            for i in range(10):
                u = -0.92 + 1.84 * i / 9
                b.bar("s_white", (u, 0, 1.22), (u, -0.9, 0.0), 0.014)
            for i in range(6):
                b.bar("s_white", (-0.92, -0.9 * i / 6, 1.22 - 1.22 * i / 6), (0.92, -0.9 * i / 6, 1.22 - 1.22 * i / 6), 0.014)
    for i in range(150):                                             # snow pushed aside
        a = 2 * math.pi * i / 150 + r.uniform(-0.03, 0.03)
        y = 54 + 26 * 0.95 * math.sin(a)
        x = 35 + 0.45 * (y - 54) + 27 * 0.95 * math.cos(a)
        b.ball("snow", x, -y, POND, r.uniform(0.25, 0.55), 0.50, 8)
    posts = []
    for a in (200, 236, 262, 284, 306, 335, 20, 60, 100, 140, 170):
        y = 54 + 27.5 * math.sin(math.radians(a))
        x = 35 + 0.45 * (y - 54) + 28.5 * math.cos(math.radians(a))
        b.bar("log2", (x, -y, POND - 0.2), (x, -y, POND + 4.3), 0.13)
        posts.append((x, -y, POND + 4.25))
    string_lights(b, posts + posts[:1], True, 1.05, 0.9)
    return [Vector((p[0], -p[1], p[2])) for p in posts]


def life(b, mats, time):
    r = random.Random(31)
    winter, lit = time == "night", time != "day"
    lamps = {}
    lamps["hut"] = hut(b, mats, at(*HUT), HUT[1], r, lit, winter)
    lamps["band"], zb = band(b, r, lit, winter)
    sign(b, mats, at(*SIGN), SIGN[1])
    x, y = at(*FLAG), FLAG[1]
    flag(b, x, y, g(x, y), 7.0)
    # round the fire
    fx, fy = at(*FIRE), FIRE[1]
    camp_fire(b, fx, fy, lit)
    for dx, dy, t, who in ((-1.75, 0.55, 74, True), (-1.25, 1.75, 138, True), (1.35, 1.65, -142, False), (1.95, 0.45, -80, True)):
        u, v = fx + dx, fy + dy
        z = g(u, v)
        chair(b, u, v, z, t)
        if who:
            person(b, u, v, t, r, r.choice(["mug", "mug", ""]), winter, z=z - 0.02, sits=True)
    b.ball("dark", fx + 0.75, -fy + 0.40, g(fx, fy) + 0.16, 0.12, 0.9, 10)      # kettle
    # canoe drawn up on the sand
    u, v = at(640, 20.0), 20.0
    canoe(b, u, v, g(u, v) + 0.02, 10, "canoe", 11)
    # people looking, walking, waiting for their chips
    for px, y, n in ((-270, 11.8, 2), (-60, 12.0, 1), (316, 15.5, 2), (1018, 17.5, 2), (2010, 12.4, 2), (2230, 12.4, 2), (2440, 11.0, 1)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.7, 0.95)
            d = y + r.uniform(-0.3, 0.3)
            person(b, x, d, look_at_viewer(x, d) + r.uniform(-32, 32), r, None, winter, child=r.random() < 0.2)
    for px, y, t in ((1538, 12.9, 196), (1584, 12.6, 176), (1630, 12.8, 168)):  # in the queue, seen from behind
        person(b, at(px, y), y, t, r, "", winter)
    for i in range(26):                                              # far along the beach and round the pond
        y = 24 + 120 * r.random() ** 1.5
        px = r.uniform(-330, 2200)
        x = at(px, y)
        if float(beside(SHORE_, np.array([x]), np.array([y]))[0][0]) > -3 or pond(np.array([x]), np.array([y]))[0] < 1.2:
            continue
        person(b, x, y, r.uniform(0, 360), r, None, winter, child=r.random() < 0.2)
    # animals
    for px, y, t, p, s in ((655, 8.45, 18, "honk", 1.0), (236, 8.5, 190, "eat", 1.0), (586, 14.0, 200, "up", 1.0), (640, 15.2, 175, "eat", 0.95), (672, 14.2, 15, "up", 1.0), (712, 15.6, 190, "eat", 1.0)):
        goose(b, at(px, y), y, g(at(px, y), y) + 0.004, t, p, s)
    u, v = at(1150, 13.4), 13.4
    if not winter:
        beaver(b, u, v, g(u, v), -14)
        stump(b, u + 0.80, v + 0.3, g(u, v), r)
    for px, y, t in ((1452, 10.0, 200), (1900, 10.3, 190), (2040, 10.0, 200)):
        gull(b, at(px, y), y, g(at(px, y), y), t, 0.95)
    for px, y, t in ((2060, 13.5, -30),):                            # drift wood
        x = at(px, y)
        limb(b, "drift", (x - 1.1, y, g(x, y) + 0.12), (x + 1.2, y + 0.4, g(x, y) + 0.20), 0.14, 0.07, 10)
    for px, y, n in ((240, 21.0, 2.0), (30, 24.0, 2.6), (860, 24.0, 2.2), (560, 27.5, 1.8)):
        x = at(px, y)
        limb(b, "drift", (x - n / 2, y, g(x, y) + 0.10), (x + n / 2, y + 0.7, g(x, y) + 0.22), 0.15, 0.06, 10)
        limb(b, "drift", (x + n * 0.1, y + 0.3, g(x, y) + 0.16), (x + n * 0.35, y + 0.6, g(x, y) + 0.75), 0.06, 0.02, 8)
    for i in range(44):                                              # great blocks between beach and pond
        t = i / 43
        x, y = np.interp(t, [0, 0.5, 1], [7.0, 14.0, 29]), np.interp(t, [0, 0.5, 1], [58, 80, 150])
        x += r.uniform(-1.3, 1.3)
        stone(b, x, y, g(x, y) + 0.15, r.uniform(0.4, 0.95), 0.72, 500 + i, "snowrock" if winter else "rock")
    posts = []
    if winter:
        posts = hockey(b, r)
    else:                                                            # on the water
        for px, y, t, s, c in ((700, 420, 20, 1.1, "s_red"), (470, 330, 165, 1.0, "s_white"), (880, 520, 15, 1.2, "s_teal"), (120, 420, 170, 1.1, "s_orange")):
            sailing_boat(b, at(px, y), y, t, s, c)
        for px, y, t, m in ((1440, 47.0, 12, "canoe"), (1760, 58.0, 200, "canoe2")):
            x = at(px, y)
            canoe(b, x, y, POND - 0.06, t, m)
            c_, s_ = math.cos(math.radians(t)), math.sin(math.radians(t))
            for q in (-1.5, 1.5):
                person(b, x + q * c_, y - q * s_, t - 90, r, "point" if q > 0 else "", False, z=POND + 0.02, sits=True)
        for px, y, t in ((1290, 38.0, 0), (1320, 39.5, 10), (1345, 38.6, -10), (1620, 44.0, 180), (1652, 44.9, 180)):      # geese on the pond
            goose(b, at(px, y), y, POND - 0.27, t, "up", 1.15)
        for i in range(60):                                          # fallen leaves on the planks
            x, y = at(r.uniform(-300, 2500), 7.5), r.uniform(5.9, DECK - 0.1)
            x = at(r.uniform(-300, 2500), y)
            a, s = r.uniform(0, 6.28), r.uniform(0.05, 0.08)
            V = [(x + s * (u * math.cos(a) - v * math.sin(a)) * 1.3, -y + s * (u * math.sin(a) + v * math.cos(a)), 0.008 + 0.012 * abs(u)) for u, v in MAPLE]
            b._add(r.choice(["maple1", "maple2", "gold"]), V, [tuple(range(len(V)))[::-1], tuple(range(len(V)))])
    lamps["posts"] = posts
    lamps["fire"] = Vector((fx, fy - 0.3, g(fx, fy) + 0.75)) if lit else None
    # poles with lamps over the fire and the band
    x0, x1 = at(560, 14.8), at(1085, 15.2)
    poles = [(at(*BAND) + 2.55, -BAND[1] - 1.4, zb + 2.7), (x0 + 2.4, -16.0, 2.6), (x1, -15.6, 2.7)]
    for p in poles[1:]:
        b.bar("log2", (p[0], p[1], g(p[0], -p[1]) - 0.2), (p[0], p[1], p[2] + 0.05), 0.11)
    if lit:
        string_lights(b, poles, True, 0.55, 0.5)
    lamps["poles"] = [Vector((p[0] * (1 - t) + q[0] * t, -(p[1] * (1 - t) + q[1] * t), p[2] - 0.5)) for p, q in zip(poles, poles[1:]) for t in (0.15, 0.5, 0.85)] if lit else []
    return lamps


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def strata(snow):
    """Layers of clay and sand in the cliffs, turf where the number 'green' says so; snow on all that is not steep."""
    def extra(N, L, geo, col):
        M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.045, 5.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        h = M("ADD", sep.outputs["Z"], M("MULTIPLY", n.outputs["Fac"], 9.0))
        u = M("FRACT", M("DIVIDE", h, 23.0))
        layer = ramp_node(N, L, u, [(0.0, (0.78, 0.75, 0.73)), (0.14, (1.08, 1.05, 0.99)), (0.23, (0.66, 0.62, 0.61)), (0.29, (1.14, 1.10, 1.02)), (0.50, (0.96, 0.90, 0.80)), (0.59, (0.70, 0.64, 0.59)), (0.70, (1.16, 1.11, 1.01)), (1.0, (0.84, 0.81, 0.79))])
        dim = N.new("ShaderNodeMixRGB")
        dim.blend_type, dim.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, dim.inputs[1])
        L.new(ramp_node(N, L, number(N, L, "hollow"), [(0.0, (1.16, 1.14, 1.10)), (0.35, (1.0, 1.0, 1.0)), (1.0, (0.56, 0.52, 0.50))]), dim.inputs[2])
        mul = N.new("ShaderNodeMixRGB")
        mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(dim.outputs[0], mul.inputs[1])
        L.new(layer, mul.inputs[2])
        turf = N.new("ShaderNodeMixRGB")
        L.new(number(N, L, "green"), turf.inputs[0])
        L.new(mul.outputs[0], turf.inputs[1])
        turf.inputs[2].default_value = (0.30, 0.27, 0.10, 1)
        if not snow:
            return turf.outputs[0]
        nor = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], nor.inputs[0])
        k = M("ADD", nor.outputs["Z"], M("MULTIPLY", M("SUBTRACT", n.outputs["Fac"], 0.5), 0.5))
        white = N.new("ShaderNodeMixRGB")
        L.new(ramp_node(N, L, k, [(0.36, (0, 0, 0)), (0.50, (1, 1, 1))]), white.inputs[0])
        L.new(turf.outputs[0], white.inputs[1])
        white.inputs[2].default_value = (0.80, 0.84, 0.90, 1)
        return white.outputs[0]
    return extra


def sand_and_grass(m, winter):
    """Dark where the last wave has been, turf away from the lake, foot prints."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    old = bsdf.inputs["Base Color"].links[0].from_socket
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    geo = N.new("ShaderNodeNewGeometry")
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.1, 6.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    turf = ramp_node(N, L, n.outputs["Fac"], [(0.30, (0.115, 0.125, 0.040)), (0.50, (0.225, 0.205, 0.070)), (0.70, (0.360, 0.285, 0.120))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(ramp_node(N, L, M("ADD", number(N, L, "green"), M("MULTIPLY", M("SUBTRACT", n.outputs["Fac"], 0.5), 1.3)), [(0.35, (0, 0, 0)), (0.60, (1, 1, 1))]), mix.inputs[0])
    L.new(old, mix.inputs[1])
    L.new(turf, mix.inputs[2])
    col = mix.outputs[0]
    wet = ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 7.0), 7.0), [(0.0, (1, 1, 1)), (0.50, (0.88, 0.86, 0.84)), (0.70, (0.60, 0.56, 0.54)), (1.0, (0.50, 0.47, 0.46))])
    if winter:                                                       # snow, blown thin here and there
        white = N.new("ShaderNodeMixRGB")
        L.new(ramp_node(N, L, n.outputs["Fac"], [(0.28, (0.35,) * 3), (0.42, (1, 1, 1))]), white.inputs[0])
        L.new(col, white.inputs[1])
        white.inputs[2].default_value = (0.82, 0.86, 0.92, 1)
        col = white.outputs[0]
    else:
        mul = N.new("ShaderNodeMixRGB")
        mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, mul.inputs[1])
        L.new(wet, mul.inputs[2])
        col = mul.outputs[0]
        L.new(ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 5.0), 5.0), [(0.0, (0.95,) * 3), (0.35, (0.55,) * 3), (0.75, (0.16,) * 3)]), bsdf.inputs["Roughness"])
    L.new(col, bsdf.inputs["Base Color"])
    f = N.new("ShaderNodeTexNoise")
    f.inputs["Scale"].default_value, f.inputs["Detail"].default_value = 2.4, 3.0
    L.new(geo.outputs["Position"], f.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.55, 0.14
    L.new(f.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def lake_colour(m, time):
    """Milky turquoise over the washed-out clay, blue outside; foam, or plates of ice."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    M = lambda op, a, b=None, c=None: math_node(N, L, op, a, b, c)
    near, mid, far = {"day": ((0.300, 0.560, 0.530), (0.050, 0.330, 0.370), (0.010, 0.120, 0.235)), "evening": ((0.420, 0.330, 0.330), (0.190, 0.190, 0.260), (0.110, 0.095, 0.190)),
                      "night": ((0.060, 0.090, 0.130), (0.022, 0.042, 0.085), (0.012, 0.020, 0.055))}[time]
    water = ramp_node(N, L, M("DIVIDE", M("ADD", number(N, L, "shore"), 3.0), 320.0), [(0.0, near), (0.06, tuple(0.7 * a + 0.3 * c for a, c in zip(near, mid))), (0.28, mid), (1.0, far)])
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.75, 1.3, 1) if time != "night" else (0.16, 0.16, 1)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    if time == "night":
        v = N.new("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        L.new(mp.outputs["Vector"], v.inputs["Vector"])
        white = ramp_node(N, L, M("MULTIPLY", M("SUBTRACT", v.outputs["Distance"], M("MULTIPLY", M("SUBTRACT", 1.0, number(N, L, "foam")), 0.55)), 1.0), [(0.020, (0, 0, 0)), (0.050, (1, 1, 1))])
    else:
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1.0, 6.0, 0.62
        L.new(mp.outputs["Vector"], n.inputs["Vector"])
        white = ramp_node(N, L, M("SUBTRACT", M("ADD", number(N, L, "foam"), M("MULTIPLY", n.outputs["Fac"], 1.15)), 1.02), [(0.0, (0, 0, 0)), (0.10, (1, 1, 1))])
    mix = N.new("ShaderNodeMixRGB")
    L.new(white, mix.inputs[0])
    L.new(water, mix.inputs[1])
    mix.inputs[2].default_value = {"day": (0.90, 0.93, 0.92, 1), "evening": (0.86, 0.76, 0.74, 1), "night": (0.70, 0.76, 0.84, 1)}[time]
    L.new(mix.outputs[0], bsdf.inputs["Base Color"])
    L.new(ramp_node(N, L, white, [(0.0, (0.10,) * 3), (1.0, (0.85,) * 3)]), bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = {"day": 0.24, "evening": 0.5, "night": 0.5}[time]
    w = N.new("ShaderNodeTexNoise")
    w.inputs["Scale"].default_value, w.inputs["Detail"].default_value = 1.0, 4.0
    mp2 = N.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.35, 0.95, 1)
    L.new(geo.outputs["Position"], mp2.inputs["Vector"])
    L.new(mp2.outputs["Vector"], w.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.20 if time != "night" else 0.05, 0.4
    L.new(w.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def still_water(m):
    """Soft ripples that leave the mirror image whole."""
    N, L = m.node_tree.nodes, m.node_tree.links
    geo, mp, n, bump = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (0.25, 1.1, 1)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 2.0
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.10, 0.10
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])


def checked(a, c):
    """Lumberjack check in the cloth: broad stripes across each other."""
    def extra(N, L, geo, col):
        M = lambda op, p, q=None, s=None: math_node(N, L, op, p, q, s)
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        on = lambda v: M("GREATER_THAN", M("FRACT", M("MULTIPLY", v, 1 / 0.13)), 0.5)
        k = M("MULTIPLY", M("ADD", on(M("ADD", sep.outputs["X"], M("MULTIPLY", sep.outputs["Y"], 0.5))), on(sep.outputs["Z"])), 0.5)
        return ramp_node(N, L, k, [(0.0, a), (0.5, tuple(0.5 * (p + q) for p, q in zip(a, c))), (1.0, c)])
    return extra


def snowed(share):
    """Snow trodden into the planks."""
    def extra(N, L, geo, col):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1.5, 8.0, 0.68
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        mix = N.new("ShaderNodeMixRGB")
        L.new(ramp_node(N, L, n.outputs["Fac"], [(0.60 - share * 0.30, (0, 0, 0)), (0.74 - share * 0.30, (1, 1, 1))]), mix.inputs[0])
        L.new(col, mix.inputs[1])
        mix.inputs[2].default_value = (0.80, 0.84, 0.90, 1)
        return mix.outputs[0]
    return extra


def materials(time):
    night = time == "night"
    air = {"day": ((0.66, 0.79, 0.90), 3000), "evening": ((0.80, 0.48, 0.46), 4200), "night": ((0.055, 0.070, 0.165), 1700)}[time]
    M = Materials(*air)
    M.make("clay", (0.560, 0.480, 0.365), vary=0.12, scale=0.05, streaks=0.30, extra=both(patches(38.0, (0.84, 0.83, 0.82), (1.12, 1.10, 1.06), 5.0), strata(night)))
    M.make("sand", (0.690, 0.590, 0.440), vary=0.09, scale=0.5, extra=patches(6.0, (0.90, 0.89, 0.87), (1.07, 1.06, 1.05), 4.0))
    sand_and_grass(M["sand"], night)
    M.make("sea", (0.1, 0.1, 0.1), rough=0.1, vary=0.0)
    lake_colour(M["sea"], time)
    M.make("pond", {"day": (0.050, 0.150, 0.150), "evening": (0.060, 0.060, 0.080), "night": (0, 0, 0)}[time], rough=0.06, vary=0.15, scale=0.2)
    still_water(M["pond"])
    M.make("ice", (0.52, 0.64, 0.76), rough=0.16, vary=0.10, scale=0.5, extra=patches(7.0, (0.72, 0.78, 0.84), (1.20, 1.16, 1.10), 7.0))
    snow = (0.80, 0.84, 0.90)
    M.make("snow", snow, vary=0.05, scale=2.0)
    for n, c in (("deck1", (0.330, 0.275, 0.215)), ("deck2", (0.390, 0.330, 0.260)), ("deck3", (0.270, 0.225, 0.180))):
        M.make(n, c, rough=0.75, vary=0.16, scale=3.0, extra=both(patches(0.35, (0.80, 0.79, 0.78), (1.14, 1.12, 1.10), 6.0, (9, 0.35, 1)), *((snowed(0.62),) if night else ())))
    M.make("rock", (0.420, 0.390, 0.350), vary=0.20, scale=0.8)
    M.make("snowrock", (0.42, 0.42, 0.44), vary=0.20, scale=0.8, extra=snowed(1.05))
    for n, c in (("maple1", (0.560, 0.050, 0.025)), ("maple2", (0.720, 0.170, 0.030)), ("maple3", (0.380, 0.045, 0.040)), ("gold", (0.800, 0.430, 0.050)), ("leaf", (0.210, 0.260, 0.050)), ("needle", (0.035, 0.090, 0.050)), ("needle2", (0.060, 0.125, 0.060)),
                 ("twig", (0.110, 0.088, 0.078)), ("twig2", (0.340, 0.340, 0.370)), ("core", (0.022, 0.050, 0.028))):
        M.make(n, c, vary=0.38, scale=0.7)
    M.make("needlesnow", (0.035, 0.080, 0.050), vary=0.38, scale=0.7, extra=snowed(0.95))
    M.make("bark", (0.165, 0.130, 0.105), vary=0.25, scale=3.0, streaks=0.3)
    M.make("redbark", (0.240, 0.165, 0.120), vary=0.25, scale=3.0, streaks=0.3)
    M.make("birch", (0.780, 0.760, 0.720), vary=0.12, scale=6.0)
    M.make("reed", (0.400, 0.320, 0.140), vary=0.3, scale=2.0)
    M.make("cattail", (0.150, 0.070, 0.030), vary=0.2)
    M.make("grass1", (0.330, 0.300, 0.110), vary=0.3, scale=2.0)
    M.make("grass2", (0.480, 0.380, 0.180), vary=0.3, scale=2.0)
    M.make("drift", (0.540, 0.500, 0.450), vary=0.16, scale=3.0, extra=snowed(0.9) if night else None)
    M.make("far1", (0.20, 0.25, 0.26), vary=0.15, scale=0.01)
    for n, c in (("tower1", (0.30, 0.40, 0.50)), ("tower2", (0.52, 0.55, 0.58)), ("tower3", (0.22, 0.30, 0.40))):
        M.make(n, c if not night else tuple(0.35 * v for v in c), rough=0.35, vary=0.12, scale=0.02)
    M.make("glass", (0.070, 0.115, 0.160), rough=0.12, vary=0.2)
    M.make("inside", (0.060, 0.045, 0.035), vary=0.3, scale=3.0)
    M.make("warm", (0.9, 0.7, 0.4), emit=(1.0, 0.70, 0.36), power=2.4)
    M.make("warm2", (0.8, 0.85, 0.9), emit=(0.80, 0.88, 1.0), power=1.8)
    M.make("warm3", (0.9, 0.6, 0.3), emit=(1.0, 0.62, 0.28), power=0.42)
    M.make("neon", (0.8, 0.1, 0.2), emit=(1.0, 0.10, 0.22), power=2.2)
    M.make("redlamp", (0.8, 0.1, 0.1), emit=(1.0, 0.08, 0.05), power=6.0)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.74, 0.40), power=9.0)
    M.make("white", (0.86, 0.85, 0.80), vary=0.03)
    M.make("flame", (0.0, 0.0, 0.0), rough=1.0, emit=(1.0, 0.26, 0.03), power=1.9)
    M.make("flame2", (0.0, 0.0, 0.0), rough=1.0, emit=(1.0, 0.62, 0.14), power=2.1)
    M.make("steel", (0.55, 0.57, 0.60), rough=0.4, vary=0.08)
    M.make("silver", (0.72, 0.73, 0.76), rough=0.25, vary=0.05)
    M.make("brass", (0.78, 0.56, 0.20), rough=0.3, vary=0.06)
    M.make("gilt", (0.78, 0.56, 0.20), rough=0.3, vary=0.06)
    M.make("gold2", (0.72, 0.42, 0.10), rough=0.35, vary=0.06)
    M.make("iron", (0.055, 0.055, 0.060), rough=0.5, vary=0.1)
    M.make("dark", (0.030, 0.030, 0.034), rough=0.45, vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.090), rough=0.7, vary=0.1)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5)
    M.make("boots", (0.120, 0.070, 0.035), rough=0.5, vary=0.1)
    M.make("log", (0.330, 0.210, 0.120), vary=0.2, scale=3.0)
    M.make("log2", (0.380, 0.235, 0.125), rough=0.6, vary=0.18, scale=2.0, streaks=0.1)
    M.make("roofing", (0.100, 0.170, 0.110), vary=0.15, scale=2.0, streaks=0.2)
    M.make("cedar", (0.620, 0.370, 0.170), rough=0.5, vary=0.12, scale=3.0)
    M.make("cedar2", (0.440, 0.240, 0.105), rough=0.45, vary=0.14, scale=3.0)
    M.make("wood2", (0.46, 0.27, 0.12), rough=0.45, vary=0.2, scale=5.0)
    M.make("canoe", (0.560, 0.045, 0.030), rough=0.30, vary=0.05)
    M.make("canoe2", (0.040, 0.190, 0.110), rough=0.30, vary=0.05)
    M.make("chair", (0.660, 0.050, 0.035), rough=0.45, vary=0.07, scale=3.0, extra=snowed(0.45) if night else None)
    M.make("letters", (0.96, 0.94, 0.86), rough=0.5, vary=0.0, emit=(0.96, 0.92, 0.82) if time != "day" else None, power=0.35)
    M.make("chips", (0.860, 0.560, 0.150), vary=0.1)
    M.make("gravy", (0.260, 0.110, 0.035), rough=0.25, vary=0.1)
    M.make("syrup", (0.520, 0.190, 0.030), rough=0.12, vary=0.05)
    M.make("goose", (0.330, 0.260, 0.190), vary=0.14, scale=9.0)
    M.make("goose2", (0.580, 0.520, 0.440), vary=0.10, scale=9.0)
    M.make("goose3", (0.220, 0.165, 0.120), vary=0.20, scale=9.0)
    M.make("beaver", (0.200, 0.110, 0.055), vary=0.25, scale=14.0)
    M.make("beaver2", (0.110, 0.065, 0.040), vary=0.2, scale=9.0)
    M.make("beaver3", (0.085, 0.075, 0.072), rough=0.6, vary=0.3, scale=16.0)
    M.make("coon", (0.300, 0.290, 0.280), vary=0.25, scale=16.0)
    M.make("gull_grey", (0.42, 0.45, 0.49), vary=0.05)
    M.make("sailcloth", (0.88, 0.87, 0.84), vary=0.04)
    M.make("fiddle", (0.420, 0.170, 0.060), rough=0.3, vary=0.1)
    M.make("wood4", (0.560, 0.330, 0.150), rough=0.4, vary=0.1)
    M.make("plaid1", (0.5, 0.1, 0.1), vary=0.0, extra=checked((0.640, 0.045, 0.035), (0.060, 0.022, 0.025)))
    M.make("plaid2", (0.1, 0.2, 0.3), vary=0.0, extra=checked((0.090, 0.270, 0.480), (0.030, 0.040, 0.085)))
    M.make("plaid3", (0.1, 0.3, 0.1), vary=0.0, extra=checked((0.620, 0.480, 0.200), (0.045, 0.130, 0.070)))
    for n, c in (("skin1", (0.62, 0.39, 0.27)), ("skin2", (0.42, 0.235, 0.145)), ("skin3", (0.25, 0.130, 0.080)), ("skin4", (0.13, 0.068, 0.043)), ("skin5", (0.70, 0.46, 0.35)), ("hair1", (0.030, 0.022, 0.018)), ("hair2", (0.13, 0.065, 0.030)), ("hair3", (0.52, 0.34, 0.14)),
                 ("hair4", (0.42, 0.42, 0.43)), ("hair5", (0.40, 0.13, 0.04)), ("denim", (0.13, 0.21, 0.36)), ("khaki", (0.52, 0.42, 0.27)), ("straw", (0.80, 0.62, 0.32)), ("felt", (0.62, 0.45, 0.22)), ("s_red", (0.70, 0.045, 0.040)), ("s_blue", (0.05, 0.25, 0.70)),
                 ("s_white", (0.86, 0.86, 0.84)), ("s_yellow", (0.94, 0.66, 0.05)), ("s_teal", (0.03, 0.47, 0.45)), ("s_pink", (0.92, 0.27, 0.42)), ("s_green", (0.04, 0.26, 0.12)), ("s_navy", (0.035, 0.065, 0.20)), ("s_orange", (0.93, 0.33, 0.05)), ("s_black", (0.03, 0.03, 0.035)),
                 ("knit1", (0.50, 0.50, 0.50)), ("knit2", (0.56, 0.10, 0.08)), ("knit3", (0.12, 0.20, 0.34)), ("oil", (0.80, 0.50, 0.05)), ("parka1", (0.16, 0.24, 0.16)), ("parka2", (0.85, 0.42, 0.06)), ("s_palms", (0.05, 0.42, 0.52))):
        M.make(n, c, rough=0.75, vary=0.08, scale=3.0)
    return M


def lights(time, lamps):
    gold = (1.0, 0.70, 0.40)
    if time == "day":                                                # from the left over our shoulder: every rib throws its shadow
        heaven((0.78, 0.88, 1.0), (0.30, 0.54, 1.0), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 4.9, (1.0, 0.91, 0.76), aim=(0.80, 0.36, 49.46))
        s.data.angle = math.radians(0.6)
        return
    if time == "evening":
        heaven((1.0, 0.55, 0.42), (0.36, 0.30, 0.62), 0.58)
        s = light("sun", "SUN", (0, 0, 50), 5.0, (1.0, 0.46, 0.18), aim=(0.84, 0.46, 49.84))
        s.data.angle = math.radians(1.4)
        k = 0.45
    else:
        heaven((0.17, 0.20, 0.38), (0.05, 0.09, 0.27), 0.50)
        s = light("moon", "SUN", (0, 0, 50), 1.15, (0.58, 0.72, 1.0), aim=(0.72, 0.42, 49.45))
        s.data.angle = math.radians(1.2)
        k = 1.0
        for i, p in enumerate(lamps["posts"]):                       # lamps round the ice
            light("rink", "POINT", (p.x, p.y, p.z - 0.5), 620, (1.0, 0.78, 0.52), 0.5).visible_glossy = False
        light("rink_up", "SPOT", (30, 46, 9.0), 15000, (1.0, 0.84, 0.64), 2.0, (34, 54, POND), 140).visible_glossy = False
        for x, y, tx, ty, e in ((92, 168, 150, 236, 3.2), (132, 172, 176, 226, 3.2), (40, 210, 100, 268, 2.6), (150, 130, 196, 190, 2.6)):      # the cliffs are lit from below
            light("bluff", "SPOT", (x, y, 2), e * 78000, (1.0, 0.72, 0.46), 4.0, (tx, ty, 40), 84).visible_glossy = False
    if lamps["fire"]:
        p = lamps["fire"]
        light("fire", "POINT", p, 190 if time == "night" else 170, (1.0, 0.46, 0.14), 0.25)
        light("fire2", "POINT", (p.x, p.y - 1.2, p.z + 0.5), 60, (1.0, 0.46, 0.14), 0.4).visible_glossy = False
    p = lamps["hut"]
    light("hut", "POINT", p, k * 120, (1.0, 0.76, 0.48), 0.25).visible_glossy = False
    light("hut2", "POINT", (p.x - 0.1, p.y + 1.5, p.z - 0.2), k * 45, (1.0, 0.70, 0.40), 0.25).visible_glossy = False
    p = lamps["band"]
    light("band", "SPOT", (p.x * 0.8, 9.6, 4.4), k * 620, (1.0, 0.80, 0.56), 0.5, (p.x, BAND[1] + 0.3, 1.2), 62).visible_glossy = False
    for p in lamps["poles"]:
        light("string", "POINT", p, k * 42, gold, 0.3).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 800 if time == "evening" else 620, (1.0, 0.84, 0.66), 2.2, (0, 8.5, 0), 112).visible_glossy = False
    for px in (150, 1330, 1650, 2250):
        light("walk", "SPOT", (at(px, 9.2), 9.2, 5.5), k * 330, (1.0, 0.82, 0.60), 0.8, (at(px, 9.2) * 1.05, 12.5, 0), 95).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    night = time == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    ground(mats, time)
    cliffs(mats, time)
    far_land(b)
    dots = city(b, night) + breakwater(b, night)
    boardwalk(b)
    lamps = life(b, mats, time)
    b.finish(mats, "b_")
    reeds(mats, time)
    woods(mats, time)
    maple_tree(mats, 2215, 11.8, 9.8, -0.50, 5, 6000, night)
    p = Builder()                                                    # wind-bent white pine on the left
    x = at(-140, 11.0)
    red_pine(p, dict(mats, needle=mats["needlesnow"], needle2=mats["needlesnow"]) if night else mats, x, 11.0, g(x, 11.0) - 0.1, 8.2, 0.55, 12, 10, 0.085, 2600)
    p.finish(mats, "pine_")
    lights(time, lamps)
    name = "toronto_" + time
    if "--part" in opt:                                              # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.10, "night": 0.55}[time])
    if "--part" not in opt:
        line = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda q, near, low: [round(c) for c in canvas(q)] + [round(max(low, near / q.y))]
        glow = []
        if night:
            glow = [dot(q, 620, 14.0) for q in lamps["posts"]] + [dot(q, 900, 8.0) for q in dots]
        if time != "day":
            glow += [dot(lamps["hut"], 700, 20.0), dot(lamps["fire"], 1400, 40.0)] + [dot(q, 420, 14.0) for q in lamps["poles"]]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "edge": line}, f)
        if float(opt.get("--scale", 1)) == 1 and not night:
            surf_map(time, "toronto")


if __name__ == "__main__":
    main()
