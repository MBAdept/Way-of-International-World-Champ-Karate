"""Stage "Sydney": own model of the forecourt of the Opera House. Its broad steps
are full of spectators, above them rise the shells; on the left ferries and sails
on the harbour, behind them the great arch bridge and the towers of the city. By
day under a summer sky, in the evening against the afterglow, at night with
pictures of light thrown on the shells (the game adds fireworks over the bridge).

    /opt/bl/bin/python tools/stages/sydney.py day|evening|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/sydney_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Also sydney_<time>_points.json: lamps, the lamps along the
bridge and the lower edge of the sky, for data/stages.json. Not to scale: moved
together for the view of the game. Same eye point as in sevilla.py.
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
from build3d import Builder, Materials, disc  # noqa: E402
from dojo import big_tree, limb, put, ripples  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights, tower, woods  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402

dojo.g = lambda x, y: 0.0                                # big_tree stands on flat ground
WATER = -1.5
HOUSE = ((52.0, 166.0), 41.0, 1.10)                      # middle of the Opera House, direction of its north, scale
TOP = 9.4                                                # height of the podium
STEPS = (-98.0, -58.0, -46.0, 44.0)                      # the great steps: foot, head, west, east end
BRIDGE = ((at(395, 610), 610.0), -13.0, 0.84, 1.12)      # middle, direction, scale, stretched upwards
SHORE = [(-300, 17.6), (-20, 18.6), (-8.4, 21.0), (-15.0, 60.0), (-27.0, 104.0)]      # west edge of the forecourt
BAND = (11.1, 16.6)


# ---------------------------------------------------------------------------
# the shells: every half is a piece of a sphere, its ribs fan out from one foot
# ---------------------------------------------------------------------------
def centre(a, b, c, radius):
    """Middle of the sphere through three points of the half with v > 0; the one from which the shell bulges outwards."""
    ab, ac = b - a, c - a
    n = ab.cross(ac)
    mid = a + (ac.length_squared * n.cross(ab) + ab.length_squared * ac.cross(n)) / (2 * n.length_squared)
    lift = math.sqrt(max(0.0, radius ** 2 - (mid - a).length_squared))
    n = n.normalized() * lift
    return min((mid + n, mid - n), key=lambda p: p.y)


def shell(b, foot, low, tip, radius=75.0, ribs=15, rows=18):
    """foot = (u, v, z) of the pedestal, low and tip = (u, z) of the two ends of the ridge.
    Returns a function (place along the ridge 0..1, height on the rib 0..1) -> point of the half with v > 0."""
    P, B, T_ = Vector(foot), Vector((low[0], 0, low[1])), Vector((tip[0], 0, tip[1]))
    C = centre(P, B, T_, radius)
    flat = math.sqrt(radius ** 2 - C.y ** 2)
    a0, a1 = (math.atan2(q.z - C.z, q.x - C.x) for q in (B, T_))
    a1 += 2 * math.pi * round((a0 - a1) / (2 * math.pi))
    p = P - C

    def spot(s, t, r=1.0):
        a = a0 + (a1 - a0) * s
        q = Vector((C.x + flat * math.cos(a), 0, C.z + flat * math.sin(a))) - C
        w = p.angle(q)
        return C + (p * math.sin((1 - t) * w) + q * math.sin(t * w)) / math.sin(w) * r

    thick = 1 - 1.5 / radius
    for side in (1, -1):
        put_ = lambda q: (q.x, q.y * side, q.z)
        n, m = ribs * 2, rows
        for mat, r in (("tile", 1.0), ("concrete", thick)):
            V = [put_(spot(i / n, j / m, r)) for i in range(n + 1) for j in range(m + 1)]
            F = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]
            b._add(mat, V, F, True)
        for s in (0.0, 1.0):                                                   # edges of the shell
            V = [put_(spot(s, j / m, r)) for j in range(m + 1) for r in (1.002, thick)]
            b._add("rim", V, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(m)])
        for i in range(1, ribs):                                               # joints between the rows of tiles
            s, d = i / ribs, 0.0045
            V = [put_(spot(s + e * (0.4 + 0.6 * j / m), j / m, 1.0012)) for j in range(2, m + 1) for e in (-d, d)]
            b._add("seam", V, [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(m - 2)], True)
    return spot


def glass_wall(b, spot, way, flare=6.0, s=0.80):
    """Glass in the mouth of a shell, hung from the ribs, its foot pushed out."""
    rows, cols = 9, 12
    V = []
    for j in range(rows + 1):
        t = 0.05 + 0.93 * j / rows
        q = spot(s, t, 0.985)
        for i in range(cols + 1):
            c = -1 + 2 * i / cols
            V.append((q.x + way * flare * (1 - t) ** 1.4 * (1 - 0.55 * c * c), q.y * c, q.z))
    F = [(j * (cols + 1) + i, j * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i + 1, (j + 1) * (cols + 1) + i) for j in range(rows) for i in range(cols)]
    b._add("hall_glass", V, F)
    for i in range(1, cols):
        for j in range(rows):
            b.bar("bronze", V[j * (cols + 1) + i], V[(j + 1) * (cols + 1) + i], 0.34)
    for j in (2, 5):
        for i in range(cols):
            b.bar("bronze", V[j * (cols + 1) + i], V[j * (cols + 1) + i + 1], 0.34)


def side_shell(b, back, mouth, upto=0.62):
    """Closes the side between two shells: tiles above, a glass arch at the foot."""
    m = 12
    for side in (1, -1):
        rows = []
        for j in range(m + 1):
            t = upto * j / m
            p, q = back(0.0, t, 0.992), mouth(1.0, t * 0.92, 0.992)
            row = []
            for i in range(7):
                k = i / 6
                c = p.lerp(q, k)
                row.append((c.x, (c.y - 2.2 * 4 * k * (1 - k) * (1 - t)) * side, c.z))
            rows.append(row)
        for lo, hi, mat in ((0, 4, "hall_glass"), (4, m, "tile")):
            V = [q for r in rows[lo:hi + 1] for q in r]
            b._add(mat, V, [(j * 7 + i, j * 7 + i + 1, (j + 1) * 7 + i + 1, (j + 1) * 7 + i) for j in range(hi - lo) for i in range(6)], True)


def hall(b, k, up=1.16):
    """A hall with four shells: three open to the north (u > 0), one to the city. k = scale."""
    data = [((46, 15, 0), (25, 17), (75, 33)), ((18, 21, 0), (-8, 27), (52, 56)), ((-13, 17, 0), (-36, 13), (6, 41)), ((-36, 15, 0), (-20, 22), (-64, 30))]
    got = []
    for foot, low, tip in data:
        sc = lambda u, z: (u * k, z * k * up)
        got.append(shell(b, (foot[0] * k, foot[1] * k, 0), sc(*low), sc(*tip), 75.0 * k * 1.06))
    for spot, way in zip(got, (1, 1, 1, -1)):
        glass_wall(b, spot, way, 7.0 * k)
    side_shell(b, got[0], got[1])
    side_shell(b, got[1], got[2])
    side_shell(b, got[2], got[3], 0.5)


def height_of_steps(u):
    """Height of the great steps at u, in full steps."""
    a, z, _, _ = STEPS
    n = 30
    return TOP * max(0, min(n, math.floor((u - a) / (z - a) * n) + 1)) / n


def opera_house(b):
    (x, y), turn, k = HOUSE
    a, z, west, east = STEPS
    lamps = []
    with b.push(x, -y, 0, turn):
        b.m = b.m @ Matrix.Diagonal((k, k, k, 1))
        out = [(z, west), (62, west + 2), (84, west + 14), (92, 0), (84, east - 12), (62, east), (z, east)]                # podium seen from above
        n = len(out)
        b._add("granite", [(u, v, TOP) for u, v in out] + [(u, v, WATER - 2) for u, v in out], [tuple(range(n))[::-1]] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
        walk = [(z - 2, west - 9), (66, west - 7), (92, west + 10), (102, 0), (92, east - 9), (66, east + 9), (z - 2, east + 9)]      # lower walk around it
        b._add("granite2", [(u, v, 0.6) for u, v in walk] + [(u, v, WATER - 2) for u, v in walk], [tuple(range(n))[::-1]] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
        b.box("hall_glass", z + 8, 60, east - 0.3, east + 0.12, 3.6, 5.6)                                                     # long window in the side
        b.box("rim", z + 6, 62, east - 0.3, east + 0.7, 5.6, 6.1)
        for i in range(34):                                                                                                  # joints of the slabs
            u = z + 1 + i * 3.5
            b.box("joint", u - 0.07, u + 0.07, east - 0.2, east + 0.05, 0.6, 3.5)
            b.box("joint", u - 0.07, u + 0.07, east - 0.2, east + 0.05, 6.2, TOP)
        b.box("rim", z, 62, east - 0.5, east + 0.06, TOP, TOP + 0.9)
        steps = 30
        for i in range(steps):
            u0, h = a + (z - a) * i / steps, TOP * (i + 1) / steps
            b.box("stair", u0, z, west, east, h - TOP / steps, h - 0.06)
            b.box("stair2", u0 - 0.10, z, west, east, h - 0.07, h)
        for v, w in ((west, -1), (east, 1)):                                                                                 # cheeks
            b._add("granite", [(a, v, 0), (z, v, 0), (z, v, TOP + 0.9), (a, v, 0.9)] + [(a, v + w * 1.2, 0), (z, v + w * 1.2, 0), (z, v + w * 1.2, TOP + 0.9), (a, v + w * 1.2, 0.9)],
                   [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4)])
        for v in (west + 30, west + 60):                                                                                     # handrails
            b.bar("bronze", (a, v, 1.0), (z, v, TOP + 1.0), 0.16)
            for i in range(0, 11):
                u = a + (z - a) * i / 10
                b.bar("bronze", (u, v, height_of_steps(u) - 0.3), (u, v, TOP * i / 10 + 1.0), 0.10)
        with b.push(6, -21, TOP, 3.5):
            hall(b, 1.0)
        with b.push(2, 21, TOP, -3.5):
            hall(b, 0.82)
        with b.push(-46, -34, TOP, 0):                                                                                       # the restaurant: two small ones back to back
            one = shell(b, (4, 7, 0), (-3, 9), (17, 17), 32, 9, 12)
            two = shell(b, (-5, 7, 0), (2, 9), (-18, 16), 32, 9, 12)
            glass_wall(b, one, 1, 3.0)
            glass_wall(b, two, -1, 3.0)
            side_shell(b, one, two, 0.5)
        r = random.Random(14)
        for _ in range(430):                                                                                                 # spectators on the steps
            u, v = a + 1.5 + (z - a - 3) * r.random() ** 0.9, r.uniform(west + 2, east - 2)
            if min(abs(v - west - 30), abs(v - west - 60)) < 1.4 or abs(v - west - 45) < 3.0 * r.random():
                continue
            mite(b, u, v, height_of_steps(u), r, r.random() < 0.72)
        for _ in range(46):
            mite(b, r.uniform(z + 2, 50), east - 1.2, TOP, r, False)
        for _ in range(40):
            mite(b, r.uniform(z + 2, 60), east + r.uniform(2, 7), 0.6, r, False)
        for i in range(11):                                                                                                  # globes along the lower walk
            u = z + 4 + i * 11.5
            b.cyl("dark", u, east + 8.4, 0.6, 4.2, 0.10, n=6)
            b.ball("globe", u, east + 8.4, 4.5, 0.42, 1, 10)
            lamps.append(b.m @ Vector((u, -(east + 8.4), 4.5)))
    return lamps


def mite(b, u, v, z, r, sits):
    """Somebody far away."""
    h = r.uniform(0.92, 1.06) / HOUSE[2] * 1.15
    shirt, skin = r.choice(["s_red", "s_blue", "s_white", "s_yellow", "s_teal", "s_pink", "s_green", "s_navy"]), r.choice(["skin1", "skin1", "skin2", "skin3"])
    low = 0.30 if sits else 0.82
    if sits:
        b.box(r.choice(["denim", "khaki", "s_navy"]), u - 0.55 * h, u + 0.1, v - 0.17, v + 0.17, z, z + 0.30 * h)
    else:
        b.cyl(r.choice(["denim", "khaki", "s_navy"]), u, v, z, z + low * h, 0.13 * h, 0.16 * h, 6)
    b.cyl(shirt, u, v, z + (low - 0.04) * h, z + (low + 0.56) * h, 0.20 * h, 0.15 * h, 7)
    b.ball(skin, u, v, z + (low + 0.72) * h, 0.125 * h, 1.15, 7)
    if r.random() < 0.45:
        b.cyl(r.choice(["straw", "s_white", "s_navy"]), u, v, z + (low + 0.79) * h, z + (low + 0.83) * h, 0.24 * h, 0.2 * h, 8)
    else:
        b.ball(r.choice(["hair1", "hair2", "hair3"]), u, v, z + (low + 0.76) * h, 0.13 * h, 1.0, 7)
    if r.random() < 0.2:
        b.cyl(shirt, u - 0.1, v + 0.24 * h, z + (low + 0.4) * h, z + (low + 1.15) * h, 0.05 * h, 0.04 * h, 5)


# ---------------------------------------------------------------------------
# the bridge, the city, the harbour
# ---------------------------------------------------------------------------
def harbour_bridge(b, night):
    """Steel arch with a road hung below it, two pairs of stone pylons. Returns the lamps on the arch as (point, 0..1)."""
    (x, y), turn, k, up = BRIDGE
    half, panels, lamps = 251.0, 28, []
    with b.push(x, -y, WATER, turn):
        b.m = b.m @ Matrix.Diagonal((k, k, k * up, 1))
        low = lambda u: 9 + 107 * (1 - (u / half) ** 2)
        high = lambda u: 66 + 68 * (1 - abs(u / half) ** 2.15)
        U = [-half + 2 * half * i / panels for i in range(panels + 1)]
        for v in (-15, 15):
            for i, u in enumerate(U):
                b.bar("steel", (u, v, low(u)), (u, v, high(u)), 1.9)
                if i < panels:
                    w = U[i + 1]
                    b.bar("steel", (u, v, low(u)), (w, v, low(w)), 3.6)
                    b.bar("steel", (u, v, high(u)), (w, v, high(w)), 3.2)
                    b.bar("steel", (u, v, high(u)) if i < panels / 2 else (w, v, high(w)), (w, v, low(w)) if i < panels / 2 else (u, v, low(u)), 1.7)
                z0, z1 = sorted((low(u), 54.0))
                b.bar("steel", (u, v, z0), (u, v, z1), 1.1)
        for i, u in enumerate(U):
            b.bar("steel", (u, -15, high(u)), (u, 15, high(u)), 1.6)
            if i < panels:
                b.bar("steel", (u, -15, high(u)), (U[i + 1], 15, high(U[i + 1])), 1.0)
                b.bar("steel", (u, 15, high(u)), (U[i + 1], -15, high(U[i + 1])), 1.0)
        b.box("steel", -760, 760, -24, 24, 51.0, 54.5)
        b.box("steel", -760, 760, 23, 24.4, 54.5, 58.5)
        for s in (-1, 1):
            for v in (-26, 26):                                                                                              # pylons
                u = s * (half + 14)
                b.box("pylon", u - 12, u + 12, v - 9, v + 9, -4, 30)
                b.cyl("pylon", u, v, 30, 84, 13.6, 11.2, 4, 45, 405, False)
                b.box("pylon", u - 9.4, u + 9.4, v - 9.4, v + 9.4, 84, 88)
                b.box("pylon", u - 7, u + 7, v - 7, v + 7, 88, 92)
                b.box("joint", u - 2.0, u + 2.0, v + 8.4, v + 9.9, 60, 76)
            for i in range(1, 6):                                                                                            # approach on piers, steel below the road
                u = s * (half + 26 + 54 * i)
                b.box("pylon", u - 3.5, u + 3.5, -18, 18, -4, 44)
                for e in range(4):
                    q = u - s * 54 + s * 13.5 * e
                    b.bar("steel", (q, 20, 51), (q + s * 6.75, 20, 42), 1.3)
                    b.bar("steel", (q + s * 6.75, 20, 42), (q + s * 13.5, 20, 51), 1.3)
                b.box("steel", min(u, u - s * 54), max(u, u - s * 54), 19, 21, 41, 43)
        for d, m in ((-3.5, "s_navy"), (3.5, "s_red")):                                                                      # two flags on the crown
            b.bar("steel", (d, 0, 134), (d, 0, 152), 0.8)
            b._add(m, [(d, 0, 151.5), (d + 8, 0.4, 150.5), (d + 8, 0.4, 145.5), (d, 0, 146.5)], [(0, 1, 2, 3)])
        for i in range(57):
            u = -half + 2 * half * i / 56
            p = b.m @ Vector((u, -15, high(u) + 2.5))
            lamps.append((p, i / 56))
            if night:
                b.ball("led", u, 15, high(u) + 2.5, 1.1, 1, 6)
        if night:
            for i in range(-52, 53):
                b.ball("bulb", i * 13.5, 24.6, 59.5, 0.9, 1, 6)
    return lamps


def skyline(b, night):
    r = random.Random(21)
    for px, y, w, d, h, m, c in ((-300, 430, 40, 30, 150, "stone1", 0), (-235, 400, 34, 30, 118, "blueglass", 0), (-175, 470, 36, 30, 196, "stone2", 2), (-120, 400, 42, 32, 104, "stone3", 0), (-70, 460, 32, 28, 168, "blueglass", 0),
                                 (-25, 420, 40, 30, 126, "stone1", 1), (36, 500, 34, 30, 142, "stone3", 0), (84, 440, 34, 30, 74, "stone2", 0), (128, 520, 30, 28, 84, "blueglass", 0), (176, 470, 38, 30, 60, "stone1", 0), (226, 540, 34, 28, 104, "blueglass", 2)):
        tower(b, at(px, y), y, w, d, h, m, r, night, WATER + 2, c)
    x, y = at(112, 560), 560                                                                                                  # the tower with the golden turret
    with b.push(x, -y, WATER):
        b.cyl("stone2", 0, 0, 0, 205, 3.6, n=10)
        for a in range(8):
            t = a * math.pi / 4
            b.bar("steel", (11 * math.cos(t), 11 * math.sin(t), 60), (2.5 * math.cos(t + 1.2), 2.5 * math.sin(t + 1.2), 200), 0.7)
        for z0, z1, r0, r1, m in ((196, 203, 5, 15, "gold"), (203, 209, 15, 15, "lit" if night else "gold2"), (209, 214, 15, 12, "gold"), (214, 222, 11, 7, "gold"), (222, 262, 1.4, 0.5, "steel")):
            b.cyl(m, 0, 0, z0, z1, r0, r1, 18)
    for px in range(-320, 330, 23):                                                                                          # low houses and wharves on the far side of the cove
        y, h = r.uniform(285, 320), r.uniform(9, 24)
        tower(b, at(px, y), y, r.uniform(16, 26), 14, h, r.choice(["brick", "stone1", "stone3"]), r, night, WATER + 1, 0)
    b.box("pylon", at(-420, 280), at(345, 300), -330, -276, WATER - 2, WATER + 2.0)


def north_shore(b, night):
    r = random.Random(5)
    for px in range(560, 2560, 19):                                                                                          # houses under red roofs between the trees
        y = r.uniform(820, 930)
        x, z, h = at(px + r.uniform(-9, 9), y), WATER + 8 + 20 * abs(math.sin(px * 0.004 + 0.6)) * r.uniform(0.4, 1), r.uniform(8, 15)
        with b.push(x, -y, z, r.uniform(-20, 20)):
            b.box(r.choice(["stone1", "stone3", "s_white"]), -9, 9, -7, 7, -12, h)
            b._add("rooftile", [(-10, -8, h), (10, -8, h), (10, 8, h), (-10, 8, h), (-4, 0, h + 6), (4, 0, h + 6)], [(3, 2, 5, 4), (1, 0, 4, 5), (0, 3, 4), (2, 1, 5)])
            for i in (-5, 0, 5):
                b.box("lit" if night and r.random() < 0.6 else "glass", i - 1.4, i + 1.4, 6.9, 7.2, h - 5, h - 1.5)
    for px, h in ((620, 52), (705, 70), (1690, 44), (1800, 62), (1868, 48), (2010, 74), (2160, 50)):
        tower(b, at(px, 960), 960, 26, 20, h, r.choice(["stone1", "stone2", "stone3"]), r, night, WATER + 14, 0)
    for px0, px1, y, h in ((-420, 760, 800, 7), (700, 2650, 800, 12)):
        b.box("bush", at(px0, y), at(px1, y), -y - 240, -y, WATER - 2, WATER + h)


def ferry(b, x, y, turn, s, night):
    """Harbour ferry, both ends alike: green hull, cream decks."""
    w = "lit" if night else "glass"
    with b.push(x, -y, WATER, turn):
        def box(m, u0, u1, v0, v1, z0, z1):
            b.box(m, u0 * s, u1 * s, v0 * s, v1 * s, z0 * s, z1 * s)
        b.extrude("ferry_green", [(-23 * s, 2.5 * s), (-20 * s, -0.6 * s), (20 * s, -0.6 * s), (23 * s, 2.5 * s)], -5.5 * s, 5.5 * s)
        box("cream", -23.2, 23.2, -5.7, 5.7, 2.3, 2.9)
        box("cream", -18, 18, -5.0, 5.0, 2.8, 6.0)
        box("ferry_green", -19.5, 19.5, -5.4, 5.4, 5.9, 6.3)
        box("cream", -13, 13, -4.4, 4.4, 6.2, 8.9)
        box("ferry_green", -14.5, 14.5, -4.9, 4.9, 8.8, 9.2)
        for u in (-10.5, 10.5):
            box("cream", u - 2.2, u + 2.2, -2.2, 2.2, 9.1, 11.5)
            box(w, u - 1.9, u + 1.9, 2.2, 2.3, 9.9, 11.0)
            box("ferry_green", u - 2.6, u + 2.6, -2.6, 2.6, 11.4, 11.7)
        b.cyl("gold2", 0, 0, 9.0 * s, 13.0 * s, 1.1 * s, 1.0 * s, 12)
        b.cyl("dark", 0, 0, 13.0 * s, 13.7 * s, 1.1 * s, n=12)
        for i in range(-8, 9):
            box(w, i * 2 - 0.7, i * 2 + 0.7, 5.0, 5.1, 3.7, 5.3)
            if abs(i) < 7:
                box(w, i * 1.9 - 0.65, i * 1.9 + 0.65, 4.4, 4.5, 6.9, 8.3)


def sailing_boat(b, x, y, turn, s, colour, lean=7):
    with b.push(x, -y, WATER, turn):
        b.m = b.m @ Matrix.Rotation(math.radians(lean), 4, "X")
        b.extrude("s_white", [(-5 * s, 1.1 * s), (-4.4 * s, -0.3 * s), (3.6 * s, -0.3 * s), (5.6 * s, 1.3 * s)], -1.2 * s, 1.2 * s)
        b.bar("steel", (0.6 * s, 0, 1 * s), (0.4 * s, 0, 15 * s), 0.18 * s)

        def sail(mat, a, c, d, belly):
            n, V = 7, []
            for j in range(n + 1):
                for i in range(n + 1):
                    p = Vector(a).lerp(Vector(c), i / n).lerp(Vector(d), j / n)
                    V.append((p.x * s, (p.y + belly * math.sin(math.pi * i / n) * (1 - j / n)) * s, p.z * s))
            b._add(mat, V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], True)
        sail("sailcloth", (0.4, 0, 2.0), (-4.8, 0.9, 2.0), (0.4, 0, 14.6), 0.5)
        sail(colour, (0.9, 0, 1.8), (6.4, 1.0, 2.0), (0.6, 0, 13.0), 1.5)


# ---------------------------------------------------------------------------
# people on the forecourt; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
HANDS = {"guitar": ((0.46, 0.22, 1.18), (-0.13, 0.28, 0.98)), "bass": ((0.56, 0.22, 1.20), (-0.13, 0.28, 0.96)), "sing": ((0.10, 0.27, 1.40), (-0.34, 0.24, 1.34)), "drums": ((0.30, 0.42, 1.08), (-0.26, 0.44, 1.16)),
         "photo": ((0.07, 0.25, 1.53), (-0.07, 0.25, 1.53)), "ice": ((0.14, 0.26, 1.34), (-0.25, 0.06, 0.84)), "cheer": ((0.30, 0.08, 1.86), (-0.30, 0.08, 1.86)), "point": ((0.44, 0.26, 1.50), (-0.25, 0.06, 0.84)),
         "crossed": ((-0.10, 0.22, 1.13), (0.10, 0.24, 1.17)), "board": ((0.25, 0.08, 0.84), (-0.31, 0.10, 0.90)), "": ((0.25, 0.06, 0.84), (-0.25, 0.06, 0.84))}


def visitor(b, x, y, turn, r, does=None, child=False, z=0.0, sits=False, band=False):
    """Summer on the harbour: shorts, singlets, sun dresses, broad hats, thongs."""
    skin = r.choice(["skin1", "skin1", "skin2", "skin3", "skin4"])
    hair = r.choice(["hair1", "hair2", "hair3", "hair3"])
    h = r.uniform(0.95, 1.05) * (0.64 if child else 1.0)
    woman = r.random() < 0.5
    dress = woman and not band and not sits and r.random() < 0.55
    shirt = r.choice(["s_red", "s_blue", "s_white", "s_yellow", "s_teal", "s_pink", "s_green", "s_navy", "s_palms"]) if not band else r.choice(["black", "s_white", "s_red", "black"])
    legs = r.choice(["denim", "khaki", "s_navy", "s_teal", "s_red"]) if not band else r.choice(["denim", "black"])
    if does is None:
        does = r.choice(["photo", "ice", "cheer", "point", "crossed", "", "", "cheer"])
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            for s in (-0.10, 0.10):
                tube(b, legs, (s, 0, 0.92 * h), (s * 1.6, 0.42 * h, 0.94 * h), 0.092 * h, 0.080 * h)
                tube(b, legs if band else skin, (s * 1.6, 0.42 * h, 0.94 * h), (s * 1.6, 0.40 * h, 0.50 * h), 0.060 * h, 0.045 * h)
                b.box("dark", s * 1.6 - 0.05, s * 1.6 + 0.05, 0.34 * h, 0.60 * h, 0.44 * h, 0.51 * h)
        elif dress:
            b.cyl(shirt, 0, 0, 0.50 * h, 0.98 * h, 0.28 * h, 0.13 * h, 14)
            for s in (-0.08, 0.08):
                tube(b, skin, (s, 0, 0.04), (s, 0, 0.56 * h), 0.036 * h, 0.055 * h)
                b.box("straw", s - 0.045, s + 0.045, -0.07, 0.16 * h, 0, 0.035)
        else:
            long_ = band or r.random() < 0.25
            for s in (-0.10, 0.10):
                tube(b, legs if long_ else skin, (s * 1.15, 0, 0.05), (s * 1.02, 0, 0.50 * h), 0.058 * h if long_ else 0.042 * h, 0.074 * h if long_ else 0.060 * h)
                tube(b, legs, (s * 1.03, 0, 0.47 * h), (s * 0.9, 0, 0.92 * h), 0.092 * h, 0.098 * h)
                b.box("dark" if long_ else r.choice(["s_blue", "straw", "s_white"]), s * 1.15 - 0.05, s * 1.15 + 0.05, -0.08, 0.18 * h, 0, 0.09 if long_ else 0.04)
        b.cyl(shirt, 0, 0, 0.90 * h, 1.18 * h, 0.152 * h, 0.178 * h, 12)
        b.cyl(shirt, 0, 0, 1.18 * h, 1.40 * h, 0.178 * h, 0.095 * h, 12)
        b.cyl(skin, 0, 0, 1.36 * h, 1.50 * h, 0.055 * h, n=8)
        b.ball(skin, 0, 0.012, 1.58 * h, 0.100 * h, 1.22, 12)
        b.ball(skin, 0, 0.112 * h, 1.575 * h, 0.020 * h, 1.2, 6)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if r.random() < 0.5 and does != "photo":                                                                             # sunglasses
            b.box("dark", -0.085 * h, 0.085 * h, 0.085 * h, 0.118 * h, 1.590 * h, 1.630 * h)
        elif does != "photo":
            for s in (-1, 1):
                b.ball("dark", s * 0.036 * h, 0.104 * h, 1.605 * h, 0.013 * h, 1, 6)
        if woman:
            b.ball(hair, 0, -0.075, 1.50 * h, 0.10 * h, 1.6, 10)
        elif r.random() < 0.3 and not child:
            b.ball(hair, 0, 0.055, 1.505 * h, 0.070 * h, 1.15, 10)
        q = r.random()
        if q < 0.34 and not band:                                                                                            # broad sun hat
            hat = r.choice(["straw", "straw", "s_white", "felt"])
            b.cyl(hat, 0, 0, 1.655 * h, 1.672 * h, 0.235 * h, 0.215 * h, 18)
            b.cyl(hat, 0, 0, 1.67 * h, 1.79 * h, 0.113 * h, 0.090 * h, 14)
            b.cyl("dark", 0, 0, 1.672 * h, 1.70 * h, 0.116 * h, 0.114 * h, 14)
        elif q < 0.6:                                                                                                        # cap
            cap = r.choice(["s_navy", "s_green", "s_yellow", "black"])
            b.ball(cap, 0, 0, 1.64 * h, 0.113 * h, 0.95, 12, True)
            b.box(cap, -0.065 * h, 0.065 * h, 0.08 * h, 0.20 * h, 1.645 * h, 1.665 * h)
        for i, s in enumerate((1, -1)):
            hand = tuple(c * h for c in HANDS[does][i])
            high = hand[2] > 1.7 * h
            elbow = (s * (0.33 if does in ("guitar", "bass", "drums") else 0.28) * h, 0.05 * h, (1.50 if high else 1.13) * h)
            tube(b, shirt, (s * 0.150 * h, 0, 1.335 * h), (s * 0.235 * h, 0.03 * h, (1.44 if high else 1.22) * h), 0.064 * h, 0.060 * h)
            tube(b, skin, (s * 0.235 * h, 0.03 * h, (1.44 if high else 1.22) * h), elbow, 0.046 * h, 0.042 * h)
            tube(b, skin, elbow, hand, 0.040 * h, 0.032 * h)
            b.ball(skin, *hand, 0.044 * h, 1.0, 8)
        if does in ("guitar", "bass"):
            k, m = (1.0, "s_red") if does == "guitar" else (1.12, "gold2")
            for u, v_, rr in ((-0.20, 0.0, 0.150), (-0.02, 0.02, 0.120), (0.07, 0.11, 0.055), (0.07, -0.07, 0.050)):           # body with two horns
                b.extrude(m, disc(rr * k, 18), 0.235, 0.285, u * k, 0.97 * h + v_ * k)
            b.extrude("s_white", disc(0.070 * k, 14), 0.285, 0.292, -0.06 * k, 0.96 * h)
            b.bar("wood2", (0.0, 0.295, 0.99 * h), (0.66 * k, 0.235, 1.24 * h), 0.042)
            b.box("dark", 0.64 * k, 0.78 * k, 0.215, 0.245, 1.215 * h, 1.285 * h)
            b.bar("dark", (-0.16, 0.16, 1.06 * h), (0.10, 0.10, 1.38 * h), 0.045)
        elif does == "sing":
            b.cyl("dark", 0.06, 0.36, 0.0, 0.03, 0.16, n=14)
            b.bar("steel", (0.06, 0.36, 0.0), (0.06, 0.36, 1.40 * h), 0.025)
            b.bar("steel", (0.06, 0.36, 1.40 * h), (0.02, 0.22, 1.50 * h), 0.025)
            b.ball("dark", 0.015, 0.19, 1.515 * h, 0.038, 1, 8)
        elif does == "drums":
            for s in (0, 1):
                p = HANDS[does][s]
                b.bar("straw", (p[0] * h, p[1] * h, p[2] * h), (p[0] * h * 0.6, (p[1] + 0.34) * h, (p[2] - 0.10 + 0.14 * s) * h), 0.018)
        elif does == "photo":
            b.box("dark", -0.085 * h, 0.085 * h, 0.25 * h, 0.285 * h, 1.535 * h, 1.63 * h)
        elif does == "ice":
            p = HANDS[does][0]
            b.cyl("straw", p[0] * h, p[1] * h, p[2] * h, (p[2] + 0.10) * h, 0.012, 0.032, 8)
            b.ball(r.choice(["s_pink", "s_white", "s_teal"]), p[0] * h, p[1] * h, (p[2] + 0.125) * h, 0.042, 1, 8)
        elif does == "board":                                                                                                # surfboard under the arm
            out = [(0.0, 0.0), (0.16, 0.25), (0.25, 0.75), (0.26, 1.15), (0.19, 1.65), (0.0, 2.05)]
            edge = [(-0.44 + c * 0.9, 0.14 + z_) for c, z_ in out] + [(-0.44 - c * 0.9, 0.14 + z_) for c, z_ in reversed(out[1:-1])]
            b.extrude("s_white", edge, -0.03, 0.04)
            b.extrude("s_teal", [(-0.44 + c * 0.86, z_) for c, z_ in ((-0.25, 1.0), (0.25, 1.0), (0.27, 1.22), (-0.27, 1.22))], 0.04, 0.047)
            b.extrude("s_yellow", [(-0.44 + c * 0.86, z_) for c, z_ in ((-0.27, 1.24), (0.27, 1.24), (0.27, 1.30), (-0.27, 1.30))], 0.04, 0.047)


def group(b, r, spots):
    for px, y, n in spots:
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.66, 0.9), y + r.uniform(-0.35, 0.35)
            visitor(b, x, d, look_at_viewer(x, d) + r.uniform(-26, 26), r, child=r.random() < 0.2)


def drum_kit(b, x, y, z, turn):
    with b.push(x, -y, z, turn):
        def drum(u, v, z_, rr, dd, tilt=0):
            b.cyl("s_red", u, v, z_, z_ + dd, rr, n=18)
            b.cyl("s_white", u, v, z_ + dd, z_ + dd + 0.015, rr * 1.01, n=18)
            b.cyl("steel", u, v, z_ + dd - 0.03, z_ + dd, rr * 1.05, n=18)
        b.extrude("s_red", disc(0.29, 24), 0.10, 0.50, 0, 0.29)
        b.extrude("s_white", disc(0.27, 24), 0.50, 0.512, 0, 0.29)
        b.frame("steel", disc(0.305, 24), disc(0.265, 24), 0.46, 0.53, 0, 0.29)
        b.extrude("dark", disc(0.10, 16), 0.512, 0.52, 0.0, 0.29)
        drum(-0.18, 0.28, 0.62, 0.155, 0.17)
        drum(0.18, 0.28, 0.62, 0.155, 0.17)
        drum(0.55, 0.02, 0.28, 0.21, 0.34)
        drum(-0.48, 0.02, 0.52, 0.18, 0.13)
        for u, v, z_, rr in ((-0.74, 0.20, 0.86, 0.19), (-0.50, 0.42, 1.24, 0.24), (0.62, 0.38, 1.20, 0.27)):
            b.bar("steel", (u, v, 0), (u, v, z_), 0.022)
            b.cyl("brass", u, v, z_, z_ + 0.025, rr, 0.03, 18)


def bandstand(b, r, night):
    """A rock band on a low stage: voice, guitar, bass, drums."""
    x, y = BAND
    b.box("black", x - 3.3, x + 3.3, -y - 1.9, -y + 0.9, 0.0, 0.52)
    b.box("plank", x - 3.35, x + 3.35, -y - 1.95, -y + 0.95, 0.52, 0.58)
    for s in (-1, 1):                                                                                                        # truss with lamps
        for d in (0, 0.2):
            b.bar("steel", (x + s * (3.15 - d), -y - 1.7, 0.58), (x + s * (3.15 - d), -y - 1.7, 3.5), 0.045)
        for i in range(10):
            z = 0.62 + i * 0.288
            b.bar("steel", (x + s * 3.15, -y - 1.7, z), (x + s * 2.95, -y - 1.7, z + 0.28), 0.03)
        b.box("black", x + s * 3.95 - 0.36, x + s * 3.95 + 0.36, -y - 0.6, -y + 0.1, 0, 1.75)                                  # loudspeakers
        for z, rr in ((0.45, 0.27), (1.08, 0.23), (1.52, 0.10)):
            b.extrude("dark2", disc(rr, 18), -y + 0.1, -y + 0.115, x + s * 3.95, z)
    for z in (3.3, 3.5):
        b.bar("steel", (x - 3.15, -y - 1.7, z), (x + 3.15, -y - 1.7, z), 0.045)
    for i in range(16):
        b.bar("steel", (x - 3.15 + i * 0.394, -y - 1.7, 3.3), (x - 2.953 + i * 0.394, -y - 1.7, 3.5), 0.03)
    spots = []
    for i in range(6):
        u = x - 2.6 + i * 1.04
        b.cyl("black", u, -y - 1.55, 3.02, 3.26, 0.12, 0.09, 10)
        b.ball(("par1", "par2", "par3")[i % 3], u, -y - 1.52, 3.02, 0.105, 0.7, 10)
        spots.append((u, y + 1.5, 3.0))
    for u, w in ((-2.35, 0.9), (1.75, 1.1)):                                                                                 # amplifiers
        b.box("black", x + u - w / 2, x + u + w / 2, -y - 1.55, -y - 1.15, 0.58, 1.34)
        b.box("dark2", x + u - w / 2 + 0.05, x + u + w / 2 - 0.05, -y - 1.15, -y - 1.14, 0.63, 1.14)
    drum_kit(b, x, y + 1.0, 0.58, look_at_viewer(x, y))
    visitor(b, x - 0.05, y + 1.35, look_at_viewer(x, y), r, "drums", z=0.58, sits=True, band=True)
    for u, d, what in ((-2.15, 0.25, "guitar"), (-0.75, -0.45, "sing"), (1.75, 0.15, "bass")):
        visitor(b, x + u, y + d, look_at_viewer(x + u, y) + 6 * (1 if u < 0 else -1), r, what, z=0.58, band=True)
    return spots


def gull(b, x, y, z, turn, s=1.0):
    with b.push(x, -y, z, turn):
        b.ball("s_white", 0, 0, 0.17 * s, 0.085 * s, 0.85, 10)
        b.ball("s_white", -0.06 * s, 0, 0.16 * s, 0.07 * s, 0.8, 10)
        b.ball("s_white", 0.085 * s, 0, 0.265 * s, 0.048 * s, 1, 9)
        for v in (-0.055, 0.055):
            b.ball("gull_grey", -0.06 * s, v * s, 0.185 * s, 0.075 * s, 0.6, 9)
            b.bar("s_red", (0, v * 0.6 * s, 0.10 * s), (0, v * 0.6 * s, 0), 0.012 * s)
        b.bar("dark", (-0.10 * s, 0, 0.175 * s), (-0.22 * s, 0, 0.165 * s), 0.035 * s)
        b.bar("s_red", (0.12 * s, 0, 0.262 * s), (0.175 * s, 0, 0.252 * s), 0.018 * s)


def ibis(b, x, y, turn, picks=False):
    """White ibis, which likes to dine from the bins."""
    with b.push(x, -y, 0, turn):
        b.ball("s_white", 0, 0, 0.42, 0.15, 0.85, 12)
        b.ball("s_white", -0.12, 0, 0.41, 0.11, 0.8, 10)
        b.bar("dark", (-0.18, 0, 0.44), (-0.33, 0, 0.36), 0.07)
        for v in (-0.05, 0.05):
            b.bar("dark", (0, v, 0.30), (0.02, v, 0.0), 0.02)
        head = Vector((0.30, 0, 0.44)) if picks else Vector((0.22, 0, 0.70))
        tube(b, "s_white", (0.10, 0, 0.47), tuple(head), 0.045, 0.028)
        b.ball("dark", *head, 0.045, 1, 9)
        p = head
        for k in range(5):
            q = p + Vector((0.050 - 0.010 * k, 0, -0.018 - 0.018 * k))
            b.bar("dark", tuple(p), tuple(q), 0.022 - 0.003 * k)
            p = q


def bin_(b, x, y):
    with b.push(x, -y, 0, 0):
        b.cyl("bin", 0, 0, 0, 0.92, 0.25, 0.27, 16)
        b.cyl("steel", 0, 0, 0.92, 0.97, 0.285, n=16)
        b.ball("bin", 0, 0, 0.97, 0.26, 0.45, 14, True)
        for px, pz, m in ((0.36, 0.0, "s_white"), (0.50, 0.0, "s_red"), (-0.38, 0.0, "straw")):
            b.box(m, px - 0.05, px + 0.06, 0.1, 0.2, pz, pz + 0.06)


def signpost(b, mats, x, y):
    with b.push(x, -y, 0, 0):
        b.cyl("dark", 0, 0, 0, 2.72, 0.055, n=10)
        b.ball("dark", 0, 0, 2.74, 0.075, 1, 10)
        for z, way, text, turn in ((2.32, -1, "Circular Quay 500 m", 6), (1.99, -1, "The Rocks 1 km", -5), (1.66, 1, "Botanic Garden 200 m", -4)):
            with b.push(0, 0.06, z, turn):
                L = 0.92
                b.extrude("sign", [(-L, 0), (L * 0.88, 0), (L, 0.125), (L * 0.88, 0.25), (-L, 0.25)] if way > 0 else [(-L * 0.88, 0), (L, 0), (L, 0.25), (-L * 0.88, 0.25), (-L, 0.125)], -0.02, 0.025)
                cu = bpy.data.curves.new("text", "FONT")
                cu.body, cu.size, cu.align_x, cu.extrude = text, 0.158, "CENTER", 0.002
                cu.materials.append(mats["letters"])
                o = bpy.data.objects.new("text", cu)
                o.matrix_world = b.m @ Matrix.Translation((-0.03 * way, -0.030, 0.072)) @ Matrix.Rotation(math.radians(90), 4, "X")
                bpy.context.scene.collection.objects.link(o)


def forecourt(b):
    """Granite slabs down to the water, a rail along the edge."""
    land = [(-300, -20)] + SHORE + [(-20, 190), (150, 250), (165, 180), (110, 118), (400, 105), (400, -20)]
    n = len(land)
    b._add("plaza", [(x, -y, 0.0) for x, y in land], [tuple(range(n))])
    b._add("sandstone", [(x, -y, -0.01) for x, y in land] + [(x, -y, WATER - 2) for x, y in land], [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])
    for (x0, y0), (x1, y1) in zip(SHORE, SHORE[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        k = max(1, round(L / 2.4))
        b.bar("kerb", (x0, -y0, 0.10), (x1, -y1, 0.10), 0.34)
        for z, w in ((1.08, 0.075), (0.82, 0.03), (0.60, 0.03), (0.38, 0.03)):
            b.bar("timber" if z > 1 else "steel", (x0, -y0, z), (x1, -y1, z), w)
        for i in range(k + 1):
            x, y = x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k
            b.box("steel", x - 0.035, x + 0.035, -y - 0.035, -y + 0.035, 0, 1.06)


def lamp_post(b, x, y, h=4.3):
    b.cyl("dark", x, -y, 0, 0.5, 0.10, 0.07, 10)
    b.cyl("dark", x, -y, 0.5, h, 0.05, 0.04, 8)
    b.ball("globe", x, -y, h + 0.20, 0.24, 1, 14)
    b.cyl("dark", x, -y, h - 0.04, h + 0.02, 0.10, n=10)
    return Vector((x, y, h + 0.20))


def life(b, mats, time):
    night = time != "day"
    r = random.Random({"day": 11, "evening": 23, "night": 37}[time])
    lamps = [lamp_post(b, at(px, y), y) for px, y in ((-70, 16.9), (235, 17.5), (530, 20.0), (1060, 41.0), (1330, 30.0), (1945, 21.0))]
    spots = bandstand(b, r, night)
    signpost(b, mats, at(690, 15.4), 15.4)
    bin_(b, at(118, 14.6), 14.6)
    ibis(b, at(74, 13.8), 13.8, 0, True)
    ibis(b, at(180, 15.2), 15.2, 165)
    for px, y, t in ((262, 12.4, 20), (300, 12.9, 200), (1180, 12.2, 170), (1225, 12.7, 10), (1262, 13.4, 190), (900, 14.0, 30), (936, 14.6, 160)):
        gull(b, at(px, y), y, 0, t, 0.95)
    for i, x in enumerate((-17.1, -15.9, -13.4, -12.9, -10.6)):
        gull(b, x, 18.6 + max(0, x + 20) * 0.207, 1.11, 60 * i, 1.3)
    group(b, r, ((-225, 12.6, 3), (-20, 14.2, 2), (330, 15.6, 2), (470, 16.6, 2), (800, 17.0, 3), (900, 27.0, 3), (1000, 22.0, 2), (1120, 17.0, 2), (1200, 25.0, 3), (1290, 15.4, 2), (1965, 13.0, 2), (2160, 12.0, 3), (2400, 11.4, 3),
                 (1010, 34.0, 4), (820, 40.0, 4), (1330, 44.0, 4), (700, 33.0, 3)))
    x, y = at(585, 14.6), 14.6
    visitor(b, x, y, look_at_viewer(x, y) + 14, r, "board")
    for i in range(120):                                                                                                     # walkers further back
        d = r.uniform(45, 92)
        px = r.uniform(640, 1750)
        mite(b, at(px, d), -d, 0, r, False)
    harbour(b, time)
    return lamps, spots


def harbour(b, time):
    night = time != "day"
    ferry(b, at(330, 175), 175, 7, 0.95, night)
    ferry(b, at(60, 262), 262, 172, 1.0, night)
    if time != "night":
        for px, y, t, s, c in ((505, 210, 25, 1.0, "s_red"), (585, 285, 15, 1.1, "s_teal"), (430, 380, 160, 1.3, "s_yellow"), (210, 330, 20, 1.1, "s_pink"), (640, 420, 170, 1.4, "sailcloth"), (1845, 300, 160, 1.3, "s_red"), (1905, 420, 20, 1.5, "s_yellow")):
            sailing_boat(b, at(px, y), y, t, s, c)
    else:
        for px, y in ((500, 230), (590, 320), (180, 340), (1850, 320)):                                                      # boats at anchor watch the fireworks
            sailing_boat(b, at(px, y), y, 10, 1.0, "sailcloth", 0)
            b.ball("bulb", at(px, y), -y, WATER + 15.3, 0.5, 1, 6)


# ---------------------------------------------------------------------------
# trees
# ---------------------------------------------------------------------------
def palm(name, mats, x, y, h, seed):
    """Cabbage palm: a slim ringed trunk, a round head of hanging fans."""
    r = random.Random(seed)
    b = Builder()
    for i in range(9):
        limb(b, "bark2", (x + 0.05 * math.sin(i), y, h * i / 9), (x + 0.05 * math.sin(i + 1), y, h * (i + 1) / 9), 0.17 - 0.006 * i, 0.155 - 0.006 * i, 10)
    for i in range(46):
        a, e = r.uniform(0, 2 * math.pi), r.uniform(-0.5, 1.3)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        p = Vector((x, y, h))
        q = p + d * r.uniform(1.0, 1.35)
        limb(b, "frond", p, q, 0.022, 0.014, 5)
        side = d.cross(Vector((0, 0, 1))).normalized()
        V, F = [q], []
        for k in range(11):
            t = -1.25 + 2.5 * k / 10
            w = (d * math.cos(t) + side * math.sin(t)).normalized() * r.uniform(0.75, 0.95)
            V += [q + w * 0.55 + Vector((0, 0, 0.02)), q + w + Vector((0, 0, -0.34))]
        for k in range(11):
            F.append((0, 1 + 2 * k, 2 + 2 * k))
            if k:
                F.append((0, 2 * k - 1, 1 + 2 * k))
        b._add("frond" if i % 3 else "frond2", [(v.x, -v.y, v.z) for v in V], F)
    b.finish(mats, name)


def trees(mats):
    big_tree("fig", mats, ["leaf3", "leaf", "leaf3"], at(2190, 22.0), 22.0, (-0.22, 0.1), 11.0, 4, 42000, 0.16, 1.35)
    palm("p1", mats, at(-140, 20.0), 20.0, 7.4, 3)
    palm("p2", mats, at(-235, 23.0), 23.0, 9.2, 8)
    palm("p3", mats, at(1865, 46.0), 46.0, 11.5, 5)
    palm("p4", mats, at(1935, 52.0), 52.0, 9.5, 6)
    palm("p5", mats, at(2330, 24.0), 24.0, 8.4, 7)
    woods(mats, [(at(1830, 70), 70, at(2700, 60), 60, 46, 5), (at(1900, 100), 100, at(2700, 100), 100, 40, 8)], 8, 14, 5)
    for o in list(bpy.context.scene.collection.objects):
        if o.name.startswith("wood"):
            o.location.z += 1.6
    r = random.Random(9)                                                                                                     # trees of the north shore and round the cove
    kinds = [o.data for o in bpy.context.scene.collection.objects if o.name.startswith("wood")][:3]
    for i in range(520):
        y = r.uniform(790, 880)
        put(r.choice(kinds), at(r.uniform(330, 2600), y), y, WATER + 4 + 14 * r.random(), r.uniform(16, 27), r.uniform(0, 6), r.uniform(0.6, 0.9))
    for i in range(46):
        y = r.uniform(270, 284)
        put(r.choice(kinds), at(r.uniform(-330, 320), y), y, WATER + 2.5, r.uniform(6, 10), r.uniform(0, 6), r.uniform(0.7, 1.0))


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def slabs(N, L, geo, col):
    """Long granite slabs in running bond, every one of a slightly different tone."""
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-41))
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.offset, br.squash = 0.5, 1.0
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (0.84, 0.82, 0.81, 1), (1.13, 1.10, 1.07, 1)
    br.inputs["Mortar"].default_value = (0.58, 0.54, 0.52, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = 0.011, 0.3
    br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = 0.92, 0.46
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    m = N.new("ShaderNodeMixRGB")
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, m.inputs[1])
    L.new(br.outputs["Color"], m.inputs[2])
    return m.outputs[0]


def projection(m, power):
    """Pictures of light on the shells: wide ribbons of colour winding over them."""
    N, L = m.node_tree.nodes, m.node_tree.links
    geo = N.new("ShaderNodeNewGeometry")
    w = N.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction = "BANDS", "DIAGONAL"
    for k, v in (("Scale", 0.0105), ("Distortion", 9.0), ("Detail", 1.5), ("Detail Scale", 1.3), ("Phase Offset", 1.2)):
        w.inputs[k].default_value = v
    L.new(geo.outputs["Position"], w.inputs["Vector"])
    c = N.new("ShaderNodeValToRGB")
    hues = [(0.00, (0.02, 0.05, 0.55)), (0.16, (0.00, 0.42, 0.90)), (0.30, (0.02, 0.75, 0.62)), (0.44, (0.95, 0.72, 0.10)), (0.58, (1.0, 0.26, 0.08)), (0.72, (0.95, 0.06, 0.42)), (0.86, (0.42, 0.05, 0.85)), (1.00, (0.04, 0.04, 0.50))]
    while len(c.color_ramp.elements) < len(hues):
        c.color_ramp.elements.new(0.5)
    for e, (p, h) in zip(c.color_ramp.elements, hues):
        e.position, e.color = p, (*h, 1)
    L.new(w.outputs["Fac"], c.inputs["Fac"])
    b = N["Principled BSDF"]
    L.new(c.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = power


def materials(time):
    night = time != "day"
    air = {"day": ((0.62, 0.76, 0.92), 3800), "evening": ((0.90, 0.46, 0.38), 2300), "night": ((0.050, 0.055, 0.150), 1500)}[time]
    M = Materials(*air)
    dim = {"day": 1.0, "evening": 1.0, "night": 0.9}[time]
    M.make("tile", tuple(c * dim for c in (0.66, 0.635, 0.575)), rough=0.30, vary=0.05, scale=0.10)
    M.make("seam", tuple(c * dim for c in (0.50, 0.475, 0.42)), rough=0.5, vary=0.05)
    M.make("rim", (0.56, 0.49, 0.42), vary=0.08)
    if time == "night":
        projection(M["tile"], 0.44)
        projection(M["seam"], 0.26)
    M.make("concrete", (0.44, 0.37, 0.31), vary=0.10, emit=(1.0, 0.55, 0.25) if night else None, power=0.25 if time == "night" else 0.14)
    M.make("hall_glass", (0.055, 0.050, 0.045), rough=0.10, vary=0.3, scale=0.2, emit=(1.0, 0.56, 0.22) if night else None, power=1.25 if time == "night" else 0.9)
    M.make("bronze", (0.13, 0.085, 0.05), rough=0.4)
    M.make("granite", (0.47, 0.335, 0.275), vary=0.10, scale=0.25, streaks=0.14)
    M.make("granite2", (0.42, 0.31, 0.26), vary=0.10, scale=0.4)
    M.make("stair", (0.335, 0.235, 0.195), vary=0.08, scale=0.3)
    M.make("stair2", (0.60, 0.455, 0.385), vary=0.10, scale=0.3)
    M.make("joint", (0.12, 0.085, 0.07))
    M.make("plaza", (0.455, 0.370, 0.325) if time != "night" else (0.33, 0.275, 0.265), rough=0.36 if night else 0.62, vary=0.10, scale=0.35, bump=0.02,
           extra=both(slabs, patches(5.0, (0.86, 0.85, 0.85), (1.12, 1.11, 1.10), 4.0), patches(0.018, (0.88, 0.87, 0.87), (1.12, 1.11, 1.10), 2.0)))
    M.make("kerb", (0.62, 0.52, 0.42), vary=0.12)
    M.make("sandstone", (0.55, 0.40, 0.24), vary=0.2, streaks=0.2)
    M.make("timber", (0.30, 0.17, 0.09), rough=0.5, vary=0.2, scale=3)
    M.make("steel", (0.27, 0.285, 0.30) if time != "night" else (0.34, 0.35, 0.38), rough=0.5, vary=0.10, scale=0.2)
    M.make("pylon", (0.56, 0.49, 0.41), vary=0.10, scale=0.1, streaks=0.18)
    M.make("water", {"day": (0.006, 0.105, 0.235), "evening": (0.060, 0.045, 0.075), "night": (0.008, 0.013, 0.034)}[time], rough=0.10, vary=0.15, scale=0.02)
    ripples(M["water"])
    if time == "day":                                                           # deep blue, not only a mirror
        M["water"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.16
    for n, c in (("stone1", (0.56, 0.50, 0.43)), ("stone2", (0.40, 0.41, 0.44)), ("stone3", (0.64, 0.60, 0.55)), ("brick", (0.40, 0.20, 0.13)), ("blueglass", (0.16, 0.27, 0.36))):
        M.make(n, c, rough=0.25 if n == "blueglass" else 0.8, vary=0.10, scale=0.1, streaks=0.10)
    M.make("roof", (0.24, 0.25, 0.26), vary=0.15)
    M.make("rooftile", (0.45, 0.17, 0.10), vary=0.2)
    M.make("steel2", (0.36, 0.38, 0.40), rough=0.5)
    M.make("glass", (0.06, 0.10, 0.15), rough=0.12, vary=0.2)
    M.make("lit", (0.9, 0.7, 0.4), emit=(1.0, 0.68, 0.34), power=2.4)
    M.make("lit2", (0.8, 0.85, 0.9), emit=(0.70, 0.84, 1.0), power=1.9)
    M.make("led", (0.85, 0.85, 0.9), emit=(0.62, 0.66, 1.0), power=6.0)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.74, 0.40), power=8.0)
    M.make("globe", (0.92, 0.90, 0.84), rough=0.3, vary=0.02, emit=(1.0, 0.80, 0.52) if night else None, power=5.0)
    M.make("gold", (0.72, 0.47, 0.12), rough=0.3, vary=0.05)
    M.make("gold2", (0.80, 0.52, 0.10), rough=0.35, vary=0.05)
    M.make("brass", (0.80, 0.58, 0.20), rough=0.25, vary=0.05)
    M.make("ferry_green", (0.035, 0.185, 0.115), rough=0.4, vary=0.08)
    M.make("cream", (0.86, 0.76, 0.52), rough=0.5, vary=0.05)
    M.make("sailcloth", (0.88, 0.87, 0.84), vary=0.04)
    M.make("bush", (0.090, 0.17, 0.055), vary=0.3, scale=0.05)
    M.make("dark", (0.030, 0.030, 0.034), rough=0.45, vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.090), rough=0.7, vary=0.1, scale=8)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5, vary=0.1)
    M.make("plank", (0.17, 0.12, 0.09), vary=0.25, scale=2.5)
    M.make("wood2", (0.42, 0.26, 0.12), rough=0.45, vary=0.2, scale=5.0)
    M.make("bin", (0.07, 0.19, 0.13), rough=0.5, vary=0.08)
    M.make("gull_grey", (0.42, 0.45, 0.49), vary=0.05)
    M.make("sign", (0.055, 0.12, 0.24), rough=0.4, vary=0.05)
    M.make("letters", (0.94, 0.93, 0.90), rough=0.5, vary=0.0, emit=(0.94, 0.93, 0.90) if night else None, power=0.45)
    for n, c in (("par1", (1.0, 0.25, 0.10)), ("par2", (0.20, 0.45, 1.0)), ("par3", (0.95, 0.20, 0.75))):
        M.make(n, c, vary=0.0, emit=c, power=9.0 if night else 1.2)
    M.make("leaf", (0.080, 0.170, 0.045), rough=0.45, vary=0.5, scale=0.7)
    M.make("leaf2", (0.130, 0.230, 0.055), rough=0.5, vary=0.5, scale=0.7)
    M.make("leaf3", (0.050, 0.115, 0.032), rough=0.40, vary=0.4, scale=0.7)
    M.make("frond", (0.120, 0.235, 0.060), rough=0.45, vary=0.35, scale=1.6)
    M.make("frond2", (0.085, 0.170, 0.050), rough=0.45, vary=0.35, scale=1.6)
    M.make("bark", (0.33, 0.27, 0.22), vary=0.25, scale=1.5, bump=0.25)
    M.make("bark2", (0.36, 0.30, 0.24), vary=0.2, scale=3.0, streaks=0.2)
    for n, c in (("skin1", (0.66, 0.43, 0.31)), ("skin2", (0.48, 0.28, 0.18)), ("skin3", (0.27, 0.145, 0.090)), ("skin4", (0.14, 0.075, 0.048)), ("hair1", (0.035, 0.025, 0.020)), ("hair2", (0.25, 0.13, 0.055)), ("hair3", (0.66, 0.46, 0.20)),
                 ("denim", (0.13, 0.21, 0.36)), ("khaki", (0.52, 0.42, 0.27)), ("straw", (0.78, 0.60, 0.31)), ("felt", (0.26, 0.16, 0.09)), ("s_red", (0.72, 0.055, 0.045)), ("s_blue", (0.06, 0.28, 0.72)), ("s_white", (0.86, 0.85, 0.82)),
                 ("s_yellow", (0.92, 0.62, 0.06)), ("s_teal", (0.03, 0.46, 0.44)), ("s_pink", (0.90, 0.28, 0.42)), ("s_green", (0.10, 0.38, 0.14)), ("s_navy", (0.035, 0.065, 0.20))):
        M.make(n, c, rough=0.75, vary=0.08, scale=3.0)
    M.make("s_palms", (0.05, 0.42, 0.52), vary=0.1, scale=3.0, extra=patches(0.07, (0.55, 0.9, 0.9), (6.0, 1.7, 0.9), 2.0, lo=0.50, hi=0.56))
    return M


def house_point(u, v, z):
    (x, y), turn, k = HOUSE
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return (x + k * (u * c + v * s), y + k * (u * s - v * c), k * z)


def lights(time, lamps, spots):
    if time == "day":
        heaven((0.74, 0.86, 1.0), (0.32, 0.56, 1.0), 0.66)
        s = light("sun", "SUN", (0, 0, 50), 4.7, (1.0, 0.93, 0.80), aim=(-0.34, 0.60, 49.35))
        s.data.angle = math.radians(0.6)
        return
    gold = (1.0, 0.72, 0.44)
    if time == "evening":
        heaven((1.0, 0.46, 0.27), (0.30, 0.25, 0.62), 0.55)
        s = light("sun", "SUN", (0, 0, 50), 2.6, (1.0, 0.42, 0.18), aim=(0.74, -0.62, 49.84))
        s.data.angle, s.visible_glossy = math.radians(2.0), False
        s = light("sky", "SUN", (0, 0, 50), 0.75, (1.0, 0.55, 0.52), aim=(-0.42, 0.66, 49.5))                                  # the pink east
        s.data.angle = math.radians(40)
        k = 0.5
    else:
        heaven((0.16, 0.19, 0.42), (0.05, 0.08, 0.27), 0.42)
        s = light("moon", "SUN", (0, 0, 50), 0.25, (0.55, 0.68, 1.0), aim=(-0.3, 0.6, 49.3))
        s.data.angle = math.radians(2)
        k = 1.0
    for u, v, tu, tv, tz, e in ((-88, 20, -40, 21, 14, 1.0), (-88, -22, -40, -21, 16, 1.0), (-20, 66, -10, 22, 18, 1.1), (18, 68, 14, 22, 22, 1.2), (52, 66, 48, 22, 16, 1.0), (-60, 62, -40, 22, 12, 0.9)):      # on the shells
        light("flood", "SPOT", house_point(u, v, 12), (62000 if time == "evening" else 5000) * e, (1.0, 0.78, 0.56) if time == "evening" else (0.75, 0.72, 1.0), 1.5, house_point(tu, tv, tz + TOP), 80).visible_glossy = False
    for v in (-34, -12, 10, 32):                                                                                             # on the steps
        light("steps", "SPOT", house_point(-112, v, 11), k * 13000, gold, 1.0, house_point(-78, v, 3), 100).visible_glossy = False
    for p in lamps[:6]:
        light("globe", "POINT", (p.x, p.y - 0.4, p.z - 0.1), k * 260, gold, 0.25)
    for i, p in enumerate(spots):
        c = ((1.0, 0.25, 0.10), (0.20, 0.45, 1.0), (0.95, 0.20, 0.75))[i % 3]
        light("par", "SPOT", p, k * 620, c, 0.1, (p[0] * 0.96, p[1] - 2.2, 0.6), 75)
    light("band", "SPOT", (BAND[0] * 0.8, 10.5, 4.6), k * 900, (1.0, 0.82, 0.62), 0.5, (BAND[0], BAND[1] + 0.3, 1.5), 62)
    if time == "night":                                                                                                      # stone and steel of the bridge
        (x, y), turn, s, _ = BRIDGE
        c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for u in (-265, 265):
            light("pylon", "SPOT", (x + u * s * c, y + u * s * d - 70, 4), 900000, gold, 3, (x + u * s * c, y + u * s * d, 50), 60)
        for u in range(-210, 211, 70):
            light("arch", "SPOT", (x + u * s * c, y + u * s * d - 75, 20), 700000, (0.35, 0.42, 1.0), 3, (x + u * s * c, y + u * s * d, 90), 70)
        for px, y_, e, c in ((470, 40, 900, (0.95, 0.10, 0.50)), (760, 46, 1100, (0.10, 0.35, 1.0)), (1140, 50, 1100, (0.05, 0.75, 0.80)), (1420, 44, 1000, (1.0, 0.40, 0.10))):      # their colours on the wet granite
            light("shine", "AREA", (at(px, y_), y_, 15.0), e, c, 6.0, (at(px, y_) * 0.4, 10, 0)).visible_camera = False
    light("square", "SPOT", (0, 1.0, 11.5), 1300 if time == "evening" else 1500, (1.0, 0.80, 0.60), 2.2, (0, 8.5, 0), 112)


def sky_edge(name, step=24):
    """Lowest free point of the sky for every column of the canvas, from the finished picture."""
    im = bpy.data.images.load(name)
    w, h = im.size
    import numpy as np
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, 3]
    k = w / 2880
    out = []
    for c in range(0, 1921, step):
        q = a[:, int((c + 320 - step / 2) * k):max(int((c + 320 + step / 2) * k), int((c + 320 - step / 2) * k) + 1)].max(1)
        hit = np.nonzero(q > 0.3)[0]
        out.append(round(float(hit[0]) / k) if len(hit) else 1440)
    return out


def main():
    a = sys.argv[1:]
    time = a[0]
    night = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    forecourt(b)
    lamps, spots = life(b, mats, time)
    far = opera_house(b)
    arch = harbour_bridge(b, night)
    skyline(b, night)
    north_shore(b, night)
    if night:
        string_lights(b, [(at(px, y), -y, 4.2) for px, y in ((1060, 41.0), (1330, 30.0))], True, 0.7, 0.8)
    b._add("water", [(-2600, -20, WATER), (2600, -20, WATER), (2600, -1900, WATER), (-2600, -1900, WATER)], [(0, 3, 2, 1)])
    b.finish(mats, "b_")
    trees(mats)
    lights(time, lamps, spots)
    name = "sydney_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.05, "evening": 0.35, "night": 0.85}[time])
    if "--part" not in opt:
        glow = [[round(c) for c in canvas(p)] + [round(max(14.0, 760 / p.y))] for p in lamps + far] if night else []
        edge = sky_edge(bpy.context.scene.render.filepath)
        leds = [[round(c, 1) for c in canvas(p)] + [9.0, round(t, 3)] for p, t in arch]
        leds = [q for q in leds if 0 <= q[0] < 1920 and q[1] < edge[min(80, round(q[0] / 24))] + 30]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "leds": leds, "edge": edge}, f)


if __name__ == "__main__":
    main()
