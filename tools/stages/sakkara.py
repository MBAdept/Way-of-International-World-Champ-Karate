"""Stage "Sakkara": own model of the great court in front of the step pyramid of
Djoser. On the left the limestone wall with its niches and the row of cobras, on
the right chapels with slender fluted columns, in the sand between them camels,
traders, travellers and a tent with musicians. By day under a blue desert sky, in
the evening in the last red light, at night with fire bowls under the full moon.

    /opt/bl/bin/python tools/stages/sakkara.py day|evening|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/sakkara_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Also sakkara_<time>_points.json: lamps and fires, for
data/stages.json. Not to scale: moved together for the view of the game. Same
eye point as in sevilla.py.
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
import dojo  # noqa: E402
from build3d import Builder, Materials, disc  # noqa: E402
from dojo import put, stone  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402

PYRAMID = ((at(985, 168), 168.0), -22.0, 1.06)           # middle, direction, scale
TIERS = [(62.0, 55.5, 0.0, 11.6), (53.0, 46.5, 11.6, 22.3), (44.0, 37.5, 22.3, 32.6), (35.0, 28.5, 32.6, 42.6), (26.0, 19.5, 42.6, 52.4), (17.0, 10.5, 52.4, 62.0)]      # half width, half depth, foot, top
LEAN = 0.20                                              # how far the faces lean back
WALL = ((at(-420, 25.0), 25.0), (at(520, 46.0), 46.0))   # the wall with the cobras, from left to right
TENT = (at(1690, 18.6), 18.6)
FIRE = (at(742, 18.6), 18.6)
ROWS = [(560, 19.5), (1262, 19.5), (668, 31.0), (1180, 31.0), (752, 47.0), (1120, 47.0), (812, 70.0), (1086, 70.0)]      # fire bowls along the way


# ---------------------------------------------------------------------------
# the ground: sand, trodden in the court, dunes behind
# ---------------------------------------------------------------------------
def ground(X, Y):
    far = np.clip((Y - 60) / 200.0, 0, 1)
    z = 0.05 * (fbm(X, Y, 6.0, 4, 3) - 0.5) * np.clip((Y - 10) / 8, 0.25, 1)
    z += far * (15.0 * (fbm(X, Y, 260.0, 4, 8) - 0.42) + 2.0 * (fbm(X, Y, 50.0, 3, 9) - 0.5)) * np.clip((Y - 120) / 400, 0, 1)
    left = np.clip((-X / np.maximum(Y, 1) - 0.30) / 0.5, 0, 1)                                 # the edge of the desert rises on the left
    return z + 46.0 * np.clip((Y - 380) / 500.0, 0, 1) * left * (0.6 + 0.8 * fbm(X, Y, 170.0, 4, 21))


def g(x, y):
    return float(ground(np.array([float(x)]), np.array([float(y)]))[0])


dojo.g = g


def terrain(mats):
    r = np.random.default_rng(4)
    prints = [(x, y, r.uniform(-0.6, 0.6) + (0 if r.random() < 0.6 else 1.57)) for x, y in zip(r.uniform(-9, 9, 230), r.uniform(1.8, 14.0, 230))]
    for k, (x0, x1, y0, y1, step, low) in enumerate(((-22.5, 22.5, 1.3, 15.0, 0.05, 0.0), (-72, 72, 14.9, 48, 0.2, 0.0), (-280, 280, 47.8, 190, 1.0, -0.02), (-900, 900, 189, 700, 7.0, -0.2), (-3000, 3000, 690, 1990, 30.0, -0.6))):
        xs, ys = np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)
        X, Y = np.meshgrid(xs, ys)
        Z = ground(X, Y) + low
        if k < 2:                                                                            # ripples of the wind, trodden away in the middle
            way = Y * 0.9 + X * 0.42 + 0.9 * (fbm(X, Y, 3.0, 3, 15) - 0.5)
            calm = np.clip(2.6 * fbm(X, Y, 5.5, 3, 16) - 0.95, 0, 1) * np.clip((np.abs(X) - 2.0) / 5.0, 0.15, 1)
            Z += 0.010 * calm * np.sin(way * 2 * math.pi / (0.24 if k == 0 else 0.6))
        if k == 0:
            for px, py, a in prints:
                for side in (-1, 1):
                    cx, cy = px + side * 0.10 * math.cos(a) + side * 0.17 * math.sin(a), py - side * 0.10 * math.sin(a) + side * 0.17 * math.cos(a)
                    i0, i1 = np.searchsorted(xs, (cx - 0.3, cx + 0.3))
                    j0, j1 = np.searchsorted(ys, (cy - 0.3, cy + 0.3))
                    u, v = X[j0:j1, i0:i1] - cx, Y[j0:j1, i0:i1] - cy
                    q = np.hypot((u * math.cos(a) - v * math.sin(a)) / 0.062, (u * math.sin(a) + v * math.cos(a)) / 0.145)
                    Z[j0:j1, i0:i1] += 0.011 * np.exp(-((q - 1.35) / 0.3) ** 2) - 0.024 * np.clip(1.25 - q, 0, 1)
        n, m = X.shape
        i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
        me = bpy.data.meshes.new("ground%d" % k)
        me.from_pydata(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + m + 1, i + m], 1).tolist())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(mats["sand" if k < 3 else "desert"])
        me.update()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("ground%d" % k, me))


# ---------------------------------------------------------------------------
# the pyramid: every face is laid stone by stone, weather has eaten into it
# ---------------------------------------------------------------------------
def face(b, r, half, out, z0, z1, seed, across):
    """One side of a step. half = half its length, out = distance from the middle; across swaps u and v."""
    course = 0.66
    n = int(round((z1 - z0) / course))
    table = np.random.default_rng(seed)
    grid = np.linspace(-half, half, 400)
    worn = fbm(grid, grid * 0 + seed, 9.0, 4, 50 + seed)                                      # wide hollows
    crack = np.clip(1 - np.abs(fbm(grid, grid * 0 + 3 * seed, 15.0, 3, 70 + seed) - 0.5) / 0.012, 0, 1)      # seams between the layers of masonry
    for i in range(n):
        z = z0 + i * course
        edge = half - LEAN * (z - z0)
        u = -edge
        top = (i + 1) / n
        while u < edge - 0.1:
            w = min(table.uniform(0.9, 1.9), edge - u)
            k = int(np.clip((u + w / 2 + half) / (2 * half) * 399, 0, 399))
            bite = max(0.0, worn[k] - 0.52 + 0.10 * top) * 1.5 + 0.7 * crack[k]
            p = out - LEAN * (z - z0) + table.normal(0, 0.050) - bite * table.uniform(0.3, 1.0)
            if table.random() < 0.015 + 0.12 * bite:
                p -= table.uniform(0.3, 0.8)
            h = course * (1.0 if i < n - 1 else table.choice([0.35, 0.7, 1.0, 1.0, 1.2]))
            m = ("dim1", "dim2", "dim1")[int(table.integers(0, 3))] if i < 2 + 2.2 * worn[k] + table.uniform(0, 1.5) else ("lime3", "lime5", "lime1")[int(table.integers(0, 3))] if i > n - 4 else ("lime1", "lime1", "lime2", "lime3", "lime1", "lime4")[int(table.integers(0, 6))]
            e = 0.045
            if across:
                b.box(m, out - 9, p, -(u + w - e), -(u + e), z, z + h - 0.06)
            else:
                b.box(m, u + e, u + w - e, out - 9, p, z, z + h - 0.06)
            u += w


def rubble(b, r, half, out, z, across, low, high, spread, count, seed):
    """Sand and fallen stones along the foot of a wall."""
    U = np.linspace(-half - spread * 0.7, half + spread * 0.7, max(40, int(half * 2.2)))
    tall = low + (high - low) * np.clip(1.7 * fbm(U, U * 0 + seed, 13.0, 4, 90 + seed) - 0.35, 0, 1)
    V = []
    for u, h in zip(U, tall):
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            d = out + spread * t * (0.5 + 0.5 * h / high) - 0.4
            q = z + h * (1 - t) ** 1.5 + 0.10 * h * r.uniform(-1, 1) * (t < 1) - 0.05
            V.append((d, -u, q) if across else (u, d, q))
    m = 5
    b._add("rubble", V, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)[:: -1 if across else 1] for i in range(len(U) - 1) for j in range(m - 1)])
    for _ in range(count):
        k = r.randrange(len(U))
        t = r.random() ** 0.8
        d, h = out + spread * t * 1.15 - 0.3, tall[k] * (1 - min(1, t)) ** 1.5
        s = r.uniform(0.25, 0.75) * (1.5 if r.random() < 0.12 else 1)
        u = U[k] + r.uniform(-0.5, 0.5)
        with b.push(*((d, -u) if across else (u, d)), z + h, r.uniform(0, 90)):
            b.box(r.choice(("lime1", "lime2", "lime3")), -s, s, -s * 0.7, s * 0.7, -0.3, s * r.uniform(0.5, 1.1))


def pyramid(b):
    (x, y), turn, k = PYRAMID
    r = random.Random(3)
    with b.push(x, -y, 0, turn):
        b.m = b.m @ Matrix.Diagonal((k, k, k, 1))
        for i, (w, d, z0, z1) in enumerate(TIERS):
            q = LEAN * (z1 - z0)
            b._add("lime4", [(s * (w - 1.9 - c * q), t * (d - 1.9 - c * q), z) for c, z in ((0, z0), (1, z1 - 0.5)) for s, t in ((-1, 1), (1, 1), (1, -1), (-1, -1))],
                   [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            face(b, r, w, d, z0, z1, i * 2, False)
            face(b, r, d, w, z0, z1, i * 2 + 1, True)
            if i:
                rubble(b, r, w, d, z0, False, 0.2, 2.1, 4.6, 110, i * 2)
                rubble(b, r, d, w, z0, True, 0.2, 2.1, 4.6, 80, i * 2 + 1)
        rubble(b, r, 60.5, 54.5, 0, False, 0.3, 3.6, 10.0, 420, 21)
        rubble(b, r, 54.5, 60.5, 0, True, 0.3, 3.6, 10.0, 240, 22)


def far_pyramids(b):
    for px, d, half, h, turn, worn in ((1772, 1500, 62, 82, -20, 0), (1868, 1640, 56, 74, -20, 0), (1950, 1700, 34, 42, -20, 0), (2260, 900, 40, 44, 14, 1)):
        with b.push(at(px, d), -d, 0, turn):
            if worn:                                                                          # an old one, hardly more than a hill
                n, rows = 26, 9
                r = random.Random(5)
                V = [(half * (1 - j / rows) ** 0.85 * math.cos(6.2832 * i / n) * r.uniform(0.92, 1.08) * 1.25, half * (1 - j / rows) ** 0.85 * math.sin(6.2832 * i / n) * 1.25, h * (j / rows) * r.uniform(0.95, 1.04)) for j in range(rows + 1) for i in range(n)]
                b._add("lime2", V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rows) for i in range(n)])
            else:
                c = [(-half, half), (half, half), (half, -half), (-half, -half)]
                b._add("lime1", [(u, v, -8) for u, v in c] + [(0, 0, h)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])


# ---------------------------------------------------------------------------
# the wall with the niches, the cobras, the chapels
# ---------------------------------------------------------------------------
def cobra(b, u, v, z, s):
    """Raised cobra with spread hood, carved of limestone: flat from behind, the body a thick band up the front."""
    edge = [(0.20, 0.0), (0.165, 0.10), (0.175, 0.24), (0.26, 0.40), (0.335, 0.56), (0.345, 0.68), (0.28, 0.82), (0.17, 0.93), (0.11, 1.02)]
    b.extrude("tura2", [(w * s, h * s) for w, h in edge] + [(-w * s, h * s) for w, h in edge[::-1]], v - 0.10 * s, v + 0.06 * s, u, z)
    for (w0, h0), (w1, h1) in zip(edge, edge[1:]):
        tube(b, "tura2", (u, v + (0.05 + 0.10 * h0) * s, z + h0 * s), (u, v + (0.05 + 0.10 * h1) * s, z + h1 * s), 0.115 * s, 0.115 * s, 10)
    for k in range(7):                                                                        # scales of the belly
        h = 0.10 + 0.12 * k
        b.box("tura", u - 0.095 * s, u + 0.095 * s, v + 0.10 * s, v + (0.175 + 0.10 * h) * s, z + h * s, z + (h + 0.045) * s)
    tube(b, "tura2", (u, v + 0.06 * s, z + 1.02 * s), (u, v + 0.36 * s, z + 1.06 * s), 0.130 * s, 0.085 * s, 12)
    b.ball("tura2", u, v + 0.10 * s, z + 1.04 * s, 0.135 * s, 0.85, 12)
    b.ball("tura2", u, v + 0.36 * s, z + 1.06 * s, 0.085 * s, 0.8, 10)
    for w in (-1, 1):
        b.ball("gap", u + w * 0.095 * s, v + 0.23 * s, z + 1.10 * s, 0.026 * s, 1, 6)


def niches(b, L, h, seed=1, bay=3.1):
    """Panelled wall along u from 0 to L, its face at v = 0: piers and recesses, in every one a slim false door."""
    b.box("tura", 0, L, -4.2, -0.85, 0, h)
    n = max(1, round(L / bay))
    w = L / n
    for i in range(n):
        u = i * w
        for u0, u1, v in ((u, u + w * 0.52, 0.0), (u + w * 0.52, u + w * 0.60, -0.28), (u + w * 0.92, u + w, -0.28)):
            b.box("tura", u0, u1, -0.95, v, 0, h)
        for m, v in ((u + w * 0.26, 0.0), (u + w * 0.76, -0.85)):                             # slits
            b.box("gap", m - 0.17, m + 0.17, v - 0.02, v + 0.012, 0.55, h - 0.85)
            b.box("tura", m - 0.33, m - 0.20, v - 0.02, v + 0.07, 0.35, h - 0.62)
            b.box("tura", m + 0.20, m + 0.33, v - 0.02, v + 0.07, 0.35, h - 0.62)
            b.box("tura", m - 0.33, m + 0.33, v - 0.02, v + 0.07, h - 0.85, h - 0.62)
    b.box("tura", -0.1, L + 0.1, -4.3, 0.10, h, h + 0.34)
    b.box("tura2", -0.1, L + 0.1, 0.0, 0.16, h + 0.06, h + 0.24)
    b.box("tura", -0.15, L + 0.1, -4.2, 0.28, 0, 0.30)


def cobra_wall(b):
    (x0, y0), (x1, y1) = WALL
    L, turn = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
    h = 6.6
    with b.push(x0, -y0, 0, turn):
        niches(b, L, h)
        b.box("tura", 0, L, -2.6, -0.5, h + 0.34, h + 0.62)
        n = int(L / 0.82)
        for i in range(n):
            if i not in (13, 14, 27):                                                         # a few are lost
                cobra(b, 0.5 + i * (L - 1.0) / (n - 1), -0.72, h + 0.60, 1.42)
        r = random.Random(8)
        rubble(b, r, L * 0.5, 0.2, 0, False, 0.1, 0.7, 2.6, 0, 31)
    with b.push(x1, -y1, 0, turn + 62):                                                       # goes on lower, broken down, towards the pyramid
        r = random.Random(12)
        for i in range(17):
            hh = max(0.8, 4.9 - 0.20 * i + r.uniform(-0.5, 0.5))
            b.box("tura", i * 1.9, (i + 1) * 1.9 + 0.02, -2.6, 0.0 if i % 2 else -0.5, 0, hh)


def fluted(b, mat, u, v, z0, z1, r0, r1, ribs=13):
    """Slender column with sharp flutes."""
    n = ribs * 2
    P = [(u + q * (1.0 if i % 2 else 0.86) * math.cos(math.pi * i / ribs), v + q * (1.0 if i % 2 else 0.86) * math.sin(math.pi * i / ribs), z) for z, q in ((z0, r0), (z1, r1)) for i in range(n)]
    b._add(mat, P, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(n, 2 * n))[::-1]])


def chapel(b, x, y, turn, w, h, rise, broken=0.0, door=-0.25):
    """Front of a chapel: corner pilasters, three tall engaged columns, a curved cornice."""
    with b.push(x, -y, 0, turn):
        top = h * (1 - broken)
        arc = [(-w / 2 + w * i / 16, top + (rise * (1 - (2 * i / 16 - 1) ** 2) if not broken else (0.0, 0.5, 0.2, 0.9, 1.3, 0.8, 1.1, 0.4, 0.0, 0.3, -0.4, -0.2, -0.9, -1.2, -1.0, -1.6, -1.8)[i])) for i in range(17)]
        b.extrude("tura", [(w / 2, 0)] + arc[::-1] + [(-w / 2, 0)], -7.0, 0.0)
        for s in (-1, 1):
            b.box("tura", s * (w / 2 - 0.35) - 0.35, s * (w / 2 - 0.35) + 0.35, -0.1, 0.34, 0, (arc[0] if s < 0 else arc[-1])[1] - 0.05)
        b.box("tura", -w / 2, w / 2, -0.1, 0.45, 0, 0.5)
        for k, u in enumerate((-w * 0.25, 0.0, w * 0.25)):
            tall = top + (rise * (1 - (2 * u / w) ** 2) - 0.75 if not broken else (-0.4, -1.6, -3.9)[k])
            fluted(b, "tura2", u, 0.10, 0.5, tall, 0.40, 0.31)
            if not broken:                                                                    # capital: two hanging leaves and a small block
                for s in (-1, 1):
                    b.box("tura2", u + s * 0.34 - 0.10, u + s * 0.34 + 0.10, 0.10, 0.42, tall - 1.25, tall)
                b.box("tura2", u - 0.46, u + 0.46, 0.0, 0.52, tall, tall + 0.30)
        if not broken:
            for (u0, z0), (u1, z1) in zip(arc, arc[1:]):
                b._add("tura2", [(u0, 0, z0 - 0.42), (u1, 0, z1 - 0.42), (u1, 0.62, z1 - 0.10), (u0, 0.62, z0 - 0.10), (u0, 0.62, z0 + 0.12), (u1, 0.62, z1 + 0.12), (u0, -0.1, z0 + 0.12), (u1, -0.1, z1 + 0.12)], [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 7, 6)])
        u = door * w * 0.5
        b.box("gap", u - 0.62, u + 0.62, -0.1, 0.03, 0.0, 2.7)
        b.box("tura2", u - 0.82, u + 0.82, -0.1, 0.20, 2.7, 3.05)


def chapels(b):
    for px, y, turn, w, h, rise, broken, door in ((1700, 64.0, -34, 8.0, 8.8, 1.5, 0.30, -0.5), (1852, 57.0, -38, 8.6, 10.4, 2.0, 0, -0.5), (2030, 50.0, -42, 8.6, 10.4, 2.0, 0, 0.5), (2250, 43.5, -46, 8.6, 10.4, 2.0, 0, -0.5), (2520, 37.5, -50, 8.6, 10.4, 2.0, 0, -0.5)):
        chapel(b, at(px, y), y, turn, w, h, rise, broken, door)
    r = random.Random(6)
    for px, y, h, rr in ((1480, 44.0, 3.6, 0.55), (1552, 46.0, 1.5, 0.55), (1424, 50.0, 5.2, 0.55), (205, 27.5, 1.3, 0.50), (290, 29.0, 2.5, 0.50)):      # stumps of columns
        x, z = at(px, y), 0.0
        b.cyl("tura", x, -y, -0.1, 0.25, rr * 1.5, n=20)
        while z < h:
            d = min(0.72, h - z)
            fluted(b, "tura2", x + r.uniform(-0.03, 0.03), -y, 0.25 + z, 0.25 + z + d - 0.03, rr * (1 - 0.02 * z), rr * (1 - 0.02 * z - 0.01), 15)
            z += d
    for px, y, s, t in ((1452, 40.0, 0.55, 30), (1590, 41.0, 0.5, 70), (150, 25.0, 0.5, 20), (1375, 36.0, 0.42, 50), (345, 26.0, 0.45, 65), (1500, 33.0, 0.40, 10)):      # fallen blocks and drums
        with b.push(at(px, y), -y, 0, t):
            b.box("tura", -s * 1.3, s * 1.3, -s, s, -0.1, s * 1.1)
    for px, y, t in ((1400, 42.5, 20), (258, 24.6, -35)):
        x = at(px, y)
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        tube(b, "tura2", (x, -y, 0.42), (x + 1.2 * c, -y + 1.2 * s, 0.40), 0.48, 0.47, 18)


# ---------------------------------------------------------------------------
# camels
# ---------------------------------------------------------------------------
def camel(b, x, y, turn, r, s=1.0, lies=False, saddle=True, rider=False):
    """Dromedary, looks along +u."""
    c = r.choice(["camel1", "camel2", "camel3"])
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        o = -0.98 if lies else 0.0
        for u in (0.62, -0.66):
            for side in (-1, 1):
                if lies:
                    tube(b, c, q(u, side * 0.27, 0.52), q(u + (0.42 if u > 0 else 0.50), side * 0.36, 0.14), 0.150 * s, 0.085 * s, 10)
                    tube(b, c, q(u + (0.42 if u > 0 else 0.50), side * 0.36, 0.12), q(u - 0.20, side * 0.34, 0.07), 0.072 * s, 0.055 * s, 8)
                    continue
                step = 0.10 * side * (1 if u > 0 else -1)
                tube(b, c, q(u, side * 0.17, 1.38), q(u + step + 0.03, side * 0.17, 0.74), 0.165 * s if u < 0 else 0.13 * s, 0.072 * s, 10)
                b.ball(c, *q(u + step + 0.03, side * 0.17, 0.72), 0.080 * s, 1.1, 8)
                tube(b, c, q(u + step + 0.03, side * 0.17, 0.74), q(u + step * 1.2 - 0.02, side * 0.17, 0.07), 0.060 * s, 0.046 * s, 8)
                b.ball(c, *q(u + step * 1.2 + 0.03, side * 0.17, 0.045), 0.095 * s, 0.55, 10)
        for k in range(10):                                                                   # trunk, drawn in towards the back legs
            u = -0.78 + 0.166 * k
            b.ball(c, *q(u, 0, 1.50 + o + 0.05 * math.cos((k - 4) * 0.5) - (0.03 if k > 6 else 0)), (0.285 + 0.085 * math.sin(math.pi * (k + 0.7) / 10.6) + (0.02 if k > 5 else 0)) * s, 1.12, 14)
        for u, z, w in ((-0.10, 1.84, 0.33), (-0.12, 2.00, 0.27), (-0.12, 2.16, 0.18)):
            b.ball(c, *q(u, 0, z + o), w * s, 0.95, 14)
        neck = [(0.72, 1.46, 0.235), (1.02, 1.30, 0.190), (1.28, 1.34, 0.160), (1.46, 1.60, 0.135), (1.54, 1.92, 0.120), (1.58, 2.20, 0.112)]
        for (u0, z0, w0), (u1, z1, w1) in zip(neck, neck[1:]):
            tube(b, c, q(u0, 0, z0 + o), q(u1, 0, z1 + o), w0 * s, w1 * s, 12)
            b.ball(c, *q(u1, 0, z1 + o), w1 * s, 1.0, 12)
        b.ball(c, *q(1.62, 0, 2.27 + o), 0.140 * s, 0.95, 12)
        tube(b, c, q(1.62, 0, 2.26 + o), q(1.97, 0, 2.15 + o), 0.120 * s, 0.078 * s, 12)
        b.ball(c, *q(1.98, 0, 2.145 + o), 0.082 * s, 0.95, 10)
        b.ball(c, *q(1.93, 0, 2.06 + o), 0.062 * s, 0.7, 8)
        for side in (-1, 1):
            b.ball("dark", *q(1.72, side * 0.108, 2.31 + o), 0.024 * s, 1, 7)
            b.ball("dark", *q(2.035, side * 0.035, 2.165 + o), 0.014 * s, 1, 5)
            tube(b, c, q(1.54, side * 0.10, 2.36 + o), q(1.50, side * 0.16, 2.47 + o), 0.036 * s, 0.014 * s, 6)
        tube(b, c, q(-1.02, 0, 1.56 + o), q(-1.12, 0.02, 1.08 + max(o, -0.75)), 0.035 * s, 0.022 * s, 6)
        b.ball("dark", *q(-1.12, 0.02, 1.02 + max(o, -0.75)), 0.045 * s, 1.8, 7)
        if not saddle:
            return
        # blankets in stripes, draped over hump and belly, with tassels along the hem
        cols = r.choice([("w_red", "w_cream", "w_blue", "w_yellow"), ("w_blue", "w_yellow", "w_red", "w_cream"), ("w_green", "w_cream", "w_red", "w_yellow")])

        def hull(u, t, grow):
            """Point on the blanket, t = -1 (left hem) .. 1 (right hem)."""
            a = t * math.radians(118)
            hump = 0.46 * math.exp(-((u + 0.11) / 0.40) ** 2) * max(0.0, math.cos(a * 0.9)) ** 3
            k = (u + 0.78) / 0.166
            w = 0.300 + 0.085 * math.sin(math.pi * (k + 0.7) / 10.6) + grow
            return q(u, math.sin(a) * (w + 0.02), 1.51 + o + math.cos(a) * (w * 1.10 + 0.01) + hump)
        for lo, hi, grow, pal in ((-0.62, 0.42, 0.030, cols), (-0.44, 0.24, 0.055, cols[2:] + cols[:2])):
            m, n = 14, 16
            for i in range(m):
                u0, u1 = lo + (hi - lo) * i / m, lo + (hi - lo) * (i + 1) / m
                V = [hull(u, -1 + 2 * j / n, grow) for u in (u0, u1) for j in range(n + 1)]
                mat = pal[(0, 1, 0, 2, 2, 3, 0, 0, 3, 2, 2, 0, 1, 0)[i]]
                b._add(mat, V, [(j, j + 1, j + n + 2, j + n + 1) for j in range(n)], True)
                for e in (0, n):
                    p = V[e]
                    b.bar(pal[i % 4], p, (p[0], p[1], p[2] - 0.13 * s), 0.035 * s)
        for u in (-0.50, 0.30):                                                               # pommels of the saddle
            b.bar("wood2", q(u, 0, 1.96 + o), q(u * 1.05, 0, 2.42 + o), 0.06 * s)
            b.ball("brass", *q(u * 1.05, 0, 2.44 + o), 0.045 * s, 1, 8)
            for side in (-1, 1):
                b.bar("wood2", q(u, side * 0.36, 1.72 + o), q(u, 0, 2.05 + o), 0.05 * s)
        for side in (-1, 1):                                                                  # saddle bag
            b.box(cols[0], -0.36 * s, 0.10 * s, side * 0.44 * s - 0.05 * s, side * 0.44 * s + 0.05 * s, (1.12 + o) * s, (1.55 + o) * s)
            for k in range(4):
                b.box(cols[1 + k % 3], (-0.33 + 0.115 * k) * s, (-0.27 + 0.115 * k) * s, side * 0.44 * s - 0.056 * s, side * 0.44 * s + 0.056 * s, (1.18 + o) * s, (1.49 + o) * s)
        for u, z, w in ((1.84, 2.19, 0.104), (1.66, 2.27, 0.146)):                            # bridle
            for k in range(12):
                a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
                b.bar(cols[0], q(u - 0.25 * w * math.sin(a0), w * math.cos(a0), z + o + w * math.sin(a0)), q(u - 0.25 * w * math.sin(a1), w * math.cos(a1), z + o + w * math.sin(a1)), 0.026 * s)
        for k in range(13):                                                                   # collar of tassels
            a = math.pi * k / 12
            p = q(1.20 + 0.10 * math.sin(a), 0.20 * math.cos(a), 1.50 + o - 0.27 * math.sin(a))
            b.ball(cols[k % 4], *p, 0.040 * s, 1.2, 7)
            b.bar(cols[(k + 1) % 4], p, (p[0], p[1], p[2] - 0.11 * s), 0.028 * s)
        tube(b, "rope", q(1.95, 0, 2.09 + o), q(1.55, 0.30, 1.05 + o * 0.6), 0.012 * s, 0.012 * s, 5)
    if rider:
        c_, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        native(b, x - 0.12 * s * c_, y - 0.12 * s * s_, turn - 90, r, "rein", z=g(x, y) + (2.20 - 0.92) * s, sits=True)


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
HANDS = {"darbuka": ((0.27, 0.36, 1.17), (0.06, 0.35, 1.235)), "riq": ((0.16, 0.34, 1.28), (-0.15, 0.34, 1.20)), "oud": ((0.50, 0.25, 1.20), (-0.10, 0.34, 1.02)), "nay": ((-0.10, 0.30, 1.38), (-0.22, 0.42, 1.18)),
         "bass": ((0.56, 0.22, 1.20), (-0.13, 0.28, 0.96)), "tea": ((0.10, 0.32, 1.24), (-0.20, 0.30, 0.98)), "clap": ((0.045, 0.32, 1.22), (-0.045, 0.32, 1.22)), "rein": ((0.10, 0.34, 1.08), (-0.10, 0.34, 1.06)),
         "point": ((0.50, 0.26, 1.46), (-0.25, 0.06, 0.84)), "staff": ((0.33, 0.20, 1.14), (-0.25, 0.06, 0.84)), "cheer": ((0.30, 0.10, 1.84), (-0.30, 0.10, 1.84)), "crossed": ((-0.10, 0.22, 1.13), (0.10, 0.24, 1.17)),
         "photo": ((0.07, 0.25, 1.53), (-0.07, 0.25, 1.53)), "": ((0.25, 0.06, 0.84), (-0.25, 0.06, 0.84))}


def arms(b, r, h, does, sleeve, skin, wide):
    for i, s in enumerate((1, -1)):
        hand = tuple(c * h for c in HANDS[does][i])
        high = hand[2] > 1.7 * h
        elbow = Vector((s * (0.33 if does in ("bass", "oud", "darbuka", "riq") else 0.28) * h, 0.06 * h, (1.50 if high else 1.12) * h))
        sh = Vector((s * 0.150 * h, 0, 1.335 * h))
        tube(b, sleeve, tuple(sh), tuple(elbow), 0.068 * h, 0.064 * h)
        b.ball(sleeve, *elbow, 0.064 * h, 1, 8)
        m = elbow.lerp(Vector(hand), 0.72 if wide else 0.15)
        tube(b, sleeve, tuple(elbow), tuple(m), 0.060 * h, 0.078 * h if wide else 0.056 * h)
        tube(b, skin, tuple(elbow), hand, 0.038 * h, 0.030 * h)
        b.ball(skin, *hand, 0.044 * h, 1.0, 8)


def head(b, h, skin, beard=None):
    b.cyl(skin, 0, 0, 1.36 * h, 1.50 * h, 0.055 * h, n=8)
    b.ball(skin, 0, 0.012, 1.58 * h, 0.100 * h, 1.22, 12)
    b.ball(skin, 0, 0.112 * h, 1.575 * h, 0.020 * h, 1.2, 6)
    for s in (-1, 1):
        b.ball("dark", s * 0.036 * h, 0.104 * h, 1.605 * h, 0.013 * h, 1, 6)
    if beard:
        b.ball(beard, 0, 0.050, 1.505 * h, 0.074 * h, 1.15, 10)
        b.box(beard, -0.038 * h, 0.038 * h, 0.095 * h, 0.118 * h, 1.535 * h, 1.552 * h)


def native(b, x, y, turn, r, does=None, child=False, z=None, sits=False):
    """People of the village: long galabiyas, turbans, bright scarves. Seated = on a cushion, legs crossed."""
    skin = r.choice(["skin2", "skin2", "skin3", "skin3", "skin4"])
    h = r.uniform(0.94, 1.03) * (0.64 if child else 1.0)
    band = does in ("darbuka", "riq", "oud", "nay", "bass")
    woman = not band and does not in ("rein", "staff") and r.random() < 0.45
    robe = r.choice(["w_red", "w_green", "w_violet", "w_blue", "s_teal", "s_pink"] if woman else ["g_white", "g_white", "g_blue", "g_grey", "g_sand", "g_brown", "g_blue"])
    if does is None:
        does = r.choice(["clap", "", "point", "crossed", "clap", "cheer"])
    if z is None:
        z = g(x, y)
    with b.push(x, -y, z - (0.92 * h - 0.20 if sits else 0), turn):
        if sits:
            for s in (-1, 1):
                knee = (s * 0.36 * h, 0.30 * h, 0.90 * h)
                tube(b, robe, (s * 0.09 * h, 0, 0.95 * h), knee, 0.115 * h, 0.085 * h, 10)
                b.ball(robe, *knee, 0.088 * h, 1, 10)
                tube(b, robe, knee, (-s * 0.06 * h, 0.40 * h, 0.83 * h), 0.080 * h, 0.060 * h, 10)
            b.ball(robe, 0, 0.02, 0.93 * h, 0.20 * h, 0.75, 14)
        else:
            b.cyl(robe, 0, 0, 0.07 * h, 0.95 * h, 0.235 * h, 0.155 * h, 16)
            for k in range(7):                                                                # folds
                a = 0.5 + 0.35 * k
                b.bar(robe, (0.235 * h * math.cos(a), 0.235 * h * math.sin(a), 0.07 * h), (0.150 * h * math.cos(a), 0.150 * h * math.sin(a), 0.92 * h), 0.035 * h)
            for s in (-0.085, 0.085):
                b.box("leather", s - 0.045, s + 0.045, -0.02, 0.24 * h, 0, 0.06)
        b.cyl(robe, 0, 0, 0.90 * h, 1.18 * h, 0.160 * h, 0.180 * h, 12)
        b.cyl(robe, 0, 0, 1.18 * h, 1.40 * h, 0.180 * h, 0.095 * h, 12)
        head(b, h, skin, None if woman or child or r.random() < 0.35 else r.choice(["hair1", "hair1", "hair4"]))
        if woman:                                                                             # scarf round head and shoulders
            sc = r.choice([c for c in ("w_cream", "w_yellow", "s_pink", "w_blue", "w_red", "s_teal") if c != robe])
            b.ball(sc, 0, -0.030, 1.610 * h, 0.124 * h, 1.12, 14)
            b.cyl(sc, 0, -0.012, 1.24 * h, 1.53 * h, 0.190 * h, 0.082 * h, 14)
            b.ball(sc, 0, -0.06, 1.42 * h, 0.13 * h, 1.3, 12)
        elif child or r.random() < 0.22:                                                      # crocheted cap
            b.ball("hair1", 0, -0.022, 1.600 * h, 0.106 * h, 1.05, 12)
            b.cyl(r.choice(["g_white", "w_red", "w_cream"]), 0, -0.008, 1.645 * h, 1.715 * h, 0.103 * h, 0.088 * h, 14)
        else:                                                                                 # wound turban
            tc = r.choice(["g_white", "g_white", "w_cream", "w_red", "w_blue"])
            for k, (zz, w) in enumerate(((1.655, 0.118), (1.690, 0.124), (1.725, 0.108))):
                b.ball(tc, 0.006 * (-1) ** k, -0.010, zz * h, w * h, 0.42, 14)
            b.ball(tc, 0, -0.010, 1.745 * h, 0.072 * h, 0.55, 10)
            b.bar(tc, (-0.07 * h, 0.085 * h, 1.66 * h), (0.07 * h, 0.095 * h, 1.72 * h), 0.030 * h)
            tube(b, tc, (-0.07 * h, -0.07 * h, 1.64 * h), (-0.12 * h, -0.07 * h, 1.30 * h), 0.032 * h, 0.040 * h)
            if r.random() < 0.5:                                                              # scarf over the shoulders
                sc = r.choice(["w_red", "w_blue", "w_cream", "g_brown"])
                b.cyl(sc, 0, 0, 1.33 * h, 1.44 * h, 0.135 * h, 0.085 * h, 14)
                tube(b, sc, (0.085 * h, 0.085 * h, 1.38 * h), (0.095 * h, 0.180 * h, 1.02 * h), 0.042 * h, 0.046 * h)
        arms(b, r, h, does, robe, skin, True)
        if does == "darbuka":                                                                 # goblet drum across the knee
            tube(b, "clay", (-0.34, 0.34, 1.02), (-0.10, 0.34, 1.045), 0.115, 0.065, 16)
            tube(b, "clay", (-0.10, 0.34, 1.045), (0.06, 0.34, 1.065), 0.065, 0.150, 16)
            tube(b, "pearl", (0.06, 0.34, 1.065), (0.16, 0.34, 1.078), 0.150, 0.155, 16)
            tube(b, "s_white", (0.16, 0.34, 1.078), (0.172, 0.34, 1.080), 0.150, 0.146, 16)
        elif does == "riq":
            b.frame("wood2", disc(0.160, 22), disc(0.140, 22), 0.36, 0.42, 0.0, 1.30 * h)
            b.extrude("s_white", disc(0.142, 22), 0.395, 0.405, 0.0, 1.30 * h)
            for k in range(8):
                a = 2 * math.pi * k / 8 + 0.2
                b.ball("brass", 0.155 * math.cos(a), 0.39, 1.30 * h + 0.155 * math.sin(a), 0.026, 1, 6)
        elif does == "oud":
            for u, zz, w in ((-0.14, 0.965, 0.205), (-0.03, 1.005, 0.175), (0.07, 1.045, 0.120)):
                b.ball("wood3", u * h, 0.24, zz * h, w * h, 0.96, 16)
                b.extrude("wood4", disc(w * 0.96 * h, 22), 0.30, 0.345 + 0.002 * u, u * h, zz * h)
            for u, zz, w in ((-0.06, 1.0, 0.058), (-0.17, 1.04, 0.026), (-0.13, 0.90, 0.026)):
                b.extrude("dark", disc(w * h, 14), 0.34, 0.349, u * h, zz * h)
            b.bar("wood2", (0.10 * h, 0.335, 1.06 * h), (0.52 * h, 0.290, 1.225 * h), 0.046)
            b.bar("wood2", (0.52 * h, 0.290, 1.225 * h), (0.56 * h, 0.12, 1.205 * h), 0.040)
            b.box("dark", -0.27 * h, -0.24 * h, 0.345, 0.356, 0.88 * h, 1.02 * h)
        elif does == "nay":
            tube(b, "reed", (0.005, 0.125 * h, 1.535 * h), (-0.30 * h, 0.50, 1.05 * h), 0.014, 0.014, 8)
        elif does == "bass":                                                                  # the one modern instrument in the tent
            k, m = 1.12, "s_red"
            for u, v_, rr in ((-0.20, 0.0, 0.150), (-0.02, 0.02, 0.120), (0.07, 0.11, 0.055), (0.07, -0.07, 0.050)):
                b.extrude(m, disc(rr * k, 18), 0.235, 0.285, u * k, 0.97 * h + v_ * k)
            b.extrude("s_white", disc(0.070 * k, 14), 0.285, 0.292, -0.06 * k, 0.96 * h)
            b.bar("wood2", (0.0, 0.295, 0.99 * h), (0.66 * k, 0.235, 1.24 * h), 0.042)
            b.box("dark", 0.64 * k, 0.78 * k, 0.215, 0.245, 1.215 * h, 1.285 * h)
            b.bar("dark", (-0.16, 0.20, 1.06 * h), (0.10, 0.14, 1.38 * h), 0.045)
        elif does == "tea":
            p = HANDS[does][0]
            b.cyl("teaglass", p[0] * h, p[1] * h + 0.03, p[2] * h, (p[2] + 0.07) * h, 0.022, 0.027, 8)
        elif does == "staff":
            tube(b, "wood2", (0.35 * h, 0.22 * h, 0), (0.33 * h, 0.20 * h, 1.62 * h), 0.016, 0.014, 6)


def traveller(b, x, y, turn, r, does=None, child=False):
    """Visitors: light shirts, sun hats, rucksacks."""
    skin, hair = r.choice(["skin1", "skin1", "skin2", "skin4"]), r.choice(["hair1", "hair2", "hair3"])
    h = r.uniform(0.95, 1.05) * (0.64 if child else 1.0)
    shirt, legs = r.choice(["g_white", "s_teal", "w_yellow", "g_blue", "s_pink", "w_red", "khaki"]), r.choice(["khaki", "denim", "g_sand", "g_brown"])
    if does is None:
        does = r.choice(["photo", "photo", "point", "cheer", "", "crossed"])
    with b.push(x, -y, g(x, y), turn):
        for s in (-0.10, 0.10):
            tube(b, legs, (s * 1.15, 0, 0.05), (s * 1.02, 0, 0.50 * h), 0.060 * h, 0.074 * h)
            tube(b, legs, (s * 1.03, 0, 0.47 * h), (s * 0.9, 0, 0.92 * h), 0.088 * h, 0.098 * h)
            b.box("leather", s * 1.15 - 0.05, s * 1.15 + 0.05, -0.08, 0.18 * h, 0, 0.09)
        b.cyl(shirt, 0, 0, 0.90 * h, 1.18 * h, 0.152 * h, 0.178 * h, 12)
        b.cyl(shirt, 0, 0, 1.18 * h, 1.40 * h, 0.178 * h, 0.095 * h, 12)
        head(b, h, skin)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if r.random() < 0.5:
            b.ball(hair, 0, -0.075, 1.50 * h, 0.10 * h, 1.6, 10)
        if r.random() < 0.75:
            b.cyl("straw", 0, 0, 1.655 * h, 1.672 * h, 0.235 * h, 0.215 * h, 18)
            b.cyl("straw", 0, 0, 1.67 * h, 1.79 * h, 0.113 * h, 0.090 * h, 14)
            b.cyl(r.choice(["dark", "w_red", "w_blue"]), 0, 0, 1.672 * h, 1.70 * h, 0.116 * h, 0.114 * h, 14)
        if r.random() < 0.6 and not child:
            b.box(r.choice(["w_red", "w_blue", "w_green"]), -0.15 * h, 0.15 * h, -0.34 * h, -0.13 * h, 0.95 * h, 1.38 * h)
            for s in (-1, 1):
                b.bar("dark", (s * 0.10 * h, -0.12 * h, 1.39 * h), (s * 0.115 * h, 0.17 * h, 1.15 * h), 0.030)
        arms(b, r, h, does, shirt, skin, False)
        if does == "photo":
            b.box("dark", -0.085 * h, 0.085 * h, 0.25 * h, 0.285 * h, 1.535 * h, 1.63 * h)


# ---------------------------------------------------------------------------
# tent, stall, rugs, lanterns, fire
# ---------------------------------------------------------------------------
def rug(b, x, y, turn, w, d, a="w_red", c="w_cream", e="w_blue", z=0.03):
    with b.push(x, -y, z, turn):
        def flat(m, pts, up):
            b._add(m, [(u, v, up) for u, v in pts], [tuple(range(len(pts)))])
        rect_ = lambda k: [(-w / 2 + k, d / 2 - k), (w / 2 - k, d / 2 - k), (w / 2 - k, -d / 2 + k), (-w / 2 + k, -d / 2 + k)]
        b.box(a, -w / 2, w / 2, -d / 2, d / 2, -0.03, 0.012)
        for k, m in ((0.07, c), (0.11, e), (0.24, c), (0.28, a)):
            flat(m, rect_(k), 0.014 + 0.02 * k)
        n = max(1, int((w - 0.7) / 0.62))
        for i in range(n):
            u = (i - (n - 1) / 2) * 0.62
            for q, m in ((1.0, c), (0.78, e), (0.45, c), (0.25, a)):
                flat(m, [(u - 0.28 * q, 0), (u, (d / 2 - 0.34) * q), (u + 0.28 * q, 0), (u, -(d / 2 - 0.34) * q)], 0.022 + 0.004 * (1 - q))
        for i in range(int(d / 0.09)):
            for s in (-1, 1):
                v = -d / 2 + 0.045 + i * 0.09
                b.bar(c, (s * w / 2, v, 0.0), (s * (w / 2 + 0.11), v, -0.015), 0.022)


def cushion(b, x, y, m, turn=0):
    with b.push(x, -y, 0.03, turn):
        b.ball(m, 0, 0, 0.10, 0.30, 0.38, 14)
        b.cyl("w_cream", 0, 0, 0.205, 0.216, 0.055, n=10)


def fanous(b, u, v, z, s, m):
    """Lantern of brass and coloured glass; z = where it hangs. Returns its light."""
    b.bar("brass", (u, v, z), (u, v, z - 0.16 * s), 0.014)
    b.cyl("brass", u, v, z - 0.34 * s, z - 0.16 * s, 0.13 * s, 0.02 * s, 8, smooth=False)
    b.cyl(m, u, v, z - 0.62 * s, z - 0.34 * s, 0.085 * s, 0.115 * s, 8, smooth=False)
    b.cyl("brass", u, v, z - 0.68 * s, z - 0.62 * s, 0.06 * s, 0.09 * s, 8, smooth=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        b.bar("brass", (u + 0.088 * s * math.cos(a), v + 0.088 * s * math.sin(a), z - 0.62 * s), (u + 0.118 * s * math.cos(a), v + 0.118 * s * math.sin(a), z - 0.34 * s), 0.012 * s)
    return b.m @ Vector((u, -v, z - 0.48 * s))


def applique(b, u0, u1, z0, z1, v):
    """Hanging of the tent makers: stars and diamonds sewn in bright cloth."""
    b.box("w_red", u0, u1, v - 0.04, v, z0, z1)
    for z, h in ((z0 + 0.02, 0.10), (z1 - 0.12, 0.10)):
        b.box("w_blue", u0, u1, v, v + 0.006, z, z + h)
        for i in range(int((u1 - u0) / 0.2)):
            b.extrude("w_cream", [(0, -0.04), (0.05, 0), (0, 0.04), (-0.05, 0)], v + 0.006, v + 0.010, u0 + 0.1 + 0.2 * i, z + h / 2)
    size = (z1 - z0 - 0.28) / 2
    n = int((u1 - u0) / size)
    w = (u1 - u0) / n
    for i in range(n):
        for j in range(2):
            u, z = u0 + (i + 0.5) * w, z0 + 0.14 + (j + 0.5) * size
            q = size * 0.46
            b.extrude(("w_green", "w_blue")[(i + j) % 2], [(-w * 0.48, -size * 0.48), (w * 0.48, -size * 0.48), (w * 0.48, size * 0.48), (-w * 0.48, size * 0.48)], v, v + 0.006, u, z)
            star = [(q * (1 if k % 2 == 0 else 0.58) * math.cos(math.pi * k / 8), q * (1 if k % 2 == 0 else 0.58) * math.sin(math.pi * k / 8)) for k in range(16)]
            b.extrude("w_cream", star, v + 0.006, v + 0.012, u, z)
            b.extrude(("w_red", "w_yellow")[(i + j) % 2], [(c * 0.66, d * 0.66) for c, d in star], v + 0.012, v + 0.018, u, z)
            b.extrude("w_blue", disc(q * 0.22, 12), v + 0.018, v + 0.022, u, z)


def tent(b, r, night):
    """Wide open tent of goat hair with woven bands, in it the musicians."""
    x, y = TENT
    turn = look_at_viewer(x, y) * 0.75
    lamps = []
    half, back, front = 4.3, -2.7, 1.25
    with b.push(x, -y, 0, turn):
        poles = (-half, -half / 3, half / 3, half)

        def roof(u, v):
            t = (v - back) / (front - back)
            h = (1.75 + 1.60 * t / 0.62) if t < 0.62 else (3.35 - 0.95 * (t - 0.62) / 0.38)
            k = (u + half) / (2 * half) * 3
            sag = math.sin(math.pi * (k - math.floor(min(k, 2.999)))) ** 1 if 0 <= k <= 3 else 0
            return h - 0.20 * sag * (0.5 + 0.5 * t) - (0.25 if abs(u) > half - 0.01 else 0)
        n, m = 48, 22
        U, W = [-half + 2 * half * i / n for i in range(n + 1)], [back + (front - back) * j / m for j in range(m + 1)]
        bands = ["goat", "goat", "goat", "w_red", "goat", "w_cream", "goat", "goat", "w_red", "w_cream", "w_red", "goat", "goat", "w_blue", "w_cream", "w_blue", "goat", "goat", "w_red", "w_yellow", "w_red", "goat"]
        for j in range(m):
            V = [(u, v, roof(u, v)) for v in (W[j], W[j + 1]) for u in U] + [(u, v, roof(u, v) - 0.03) for v in (W[j], W[j + 1]) for u in U]
            k = n + 1
            b._add(bands[j], V, [(i, i + 1, i + 1 + k, i + k) for i in range(n)] + [(i + 2 * k, i + 3 * k, i + 1 + 3 * k, i + 1 + 2 * k) for i in range(n)], True)
        for i in range(n):                                                                    # fringe with pennants
            u0, u1 = U[i], U[i + 1]
            z0, z1 = roof(u0, front), roof(u1, front)
            b._add(("w_red", "w_cream", "w_blue", "w_cream")[i % 4], [(u0, front, z0), (u1, front, z1), (u1, front + 0.02, z1 - 0.13), ((u0 + u1) / 2, front + 0.02, (z0 + z1) / 2 - 0.27), (u0, front + 0.02, z0 - 0.13)], [(0, 1, 2, 3, 4)])
        applique(b, -half + 0.05, half - 0.05, 0.04, 1.84, back + 0.10)
        for s in (-1, 1):                                                                     # sides, half rolled up
            b._add("goat", [(s * half, back, 0), (s * half, back, 1.55), (s * half, -0.5, 2.55), (s * half * 1.02, -0.3, 0)], [(0, 1, 2, 3)])
            tube(b, "w_red", (s * half, -0.35, 0.1), (s * half, -0.55, 2.5), 0.09, 0.08)
        for u in poles:
            tube(b, "wood2", (u, front - 0.05, 0), (u, front - 0.05, roof(u, front) + 0.05), 0.045, 0.038)
            tube(b, "wood2", (u, 0.0, 0), (u, 0.0, roof(u, 0.0)), 0.045, 0.038) if abs(u) > half - 0.1 else None
            b.bar("rope", (u, front, roof(u, front)), (u * 1.06, front + 1.9, 0.02), 0.022)
            b.cyl("wood2", u * 1.06, front + 1.9, 0, 0.16, 0.03, n=6)
        for u, m_ in zip((-2.85, -1.43, 0.0, 1.43, 2.85), ("glass_a", "glass_b", "glass_c", "glass_a", "glass_b")):
            lamps.append(fanous(b, u, front - 0.18, roof(u, front - 0.18) - 0.02, 0.85, m_))
        w = lambda u, v: (lambda p: (p.x, p.y))(b.m @ Vector((u, -v, 0)))
        places = [w(u, v) for u, v in ((-3.05, -0.35), (-1.60, 0.10), (0.0, 0.25), (1.60, 0.10), (3.05, -0.35))]
        table = w(-0.78, 0.92)
        rugs = [(w(-2.2, -0.3), 3.7, 2.1, "w_red", "w_cream", "w_blue"), (w(2.1, -0.3), 3.9, 2.1, "w_blue", "w_cream", "w_red"), (w(0.0, 1.0), 3.0, 1.5, "w_green", "w_cream", "w_red")]
        b.box("black", 3.55, 4.1, -1.9, -1.45, 0, 0.72)                                        # a small amplifier
        b.box("dark2", 3.60, 4.05, -1.45, -1.44, 0.06, 0.60)
    for i, ((u, v), w_, d_, a, c, e) in enumerate(rugs):
        rug(b, u, v, turn, w_, d_, a, c, e, 0.03 + 0.008 * i)
    for (u, v), what, m_ in zip(places, ("nay", "riq", "darbuka", "oud", "bass"), ("w_yellow", "w_blue", "w_red", "w_green", "w_violet")):
        t = look_at_viewer(u, v)
        if what == "bass":
            native(b, u, v, t - 5, r, what)
        else:
            cushion(b, u, v, m_, t)
            native(b, u, v, t + {"nay": 9, "riq": 5, "darbuka": 0, "oud": -4}[what], r, what, z=0.10, sits=True)
    with b.push(table[0], -table[1], 0.04):                                                    # brass tray with tea
        b.cyl("wood2", 0, 0, 0, 0.24, 0.16, 0.20, 8)
        b.cyl("brass", 0, 0, 0.24, 0.262, 0.33, 0.345, 24)
        b.cyl("steel", 0.03, 0.0, 0.262, 0.40, 0.085, 0.060, 12)
        b.ball("steel", 0.03, 0.0, 0.41, 0.055, 0.7, 10)
        b.bar("steel", (0.10, 0, 0.31), (0.20, 0.02, 0.40), 0.022)
        for k in range(4):
            a = 2.0 + 0.75 * k
            b.cyl("teaglass", 0.23 * math.cos(a), 0.23 * math.sin(a), 0.262, 0.345, 0.024, 0.030, 8)
    return lamps


def stall(b, r, night):
    """Trader under a striped awning: spices, pots, scarves, lanterns."""
    px, y = 62, 18.8
    x = at(px, y)
    lamps = []
    with b.push(x, -y, 0, look_at_viewer(x, y) * 0.8):
        for u in (-1.9, 1.9):
            tube(b, "wood2", (u, 0.9, 0), (u, 0.9, 2.25), 0.04, 0.035)
            tube(b, "wood2", (u, -0.9, 0), (u, -0.9, 2.75), 0.04, 0.035)
        n = 15
        for i in range(n):
            u0, u1 = -2.05 + 4.1 * i / n, -2.05 + 4.1 * (i + 1) / n
            m = "w_cream" if i % 2 else "w_blue"
            b._add(m, [(u0, -1.0, 2.80), (u1, -1.0, 2.80), (u1, 0.0, 2.48), (u0, 0.0, 2.48), (u1, 1.1, 2.24), (u0, 1.1, 2.24), (u1, 1.12, 2.02), ((u0 + u1) / 2, 1.12, 1.93), (u0, 1.12, 2.02)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7, 8)])
        b.box("wood2", -1.8, 1.8, -0.15, 0.95, 0.72, 0.80)
        for u in (-1.7, 1.7):
            for v in (-0.05, 0.85):
                b.box("wood2", u - 0.05, u + 0.05, v - 0.05, v + 0.05, 0, 0.74)
        b.box("w_red", -1.82, 1.82, 0.95, 0.965, 0.18, 0.80)
        for i in range(9):
            b.extrude("w_yellow", [(0, -0.20), (0.13, 0), (0, 0.20), (-0.13, 0)], 0.965, 0.972, -1.6 + 0.4 * i, 0.49)
        for i, m in enumerate(("spice1", "spice2", "spice3", "spice4", "spice2", "spice5", "spice1", "spice3")):      # cones of spices
            u = -1.58 + 0.44 * i
            b.cyl("basket", u, 0.64, 0.80, 0.93, 0.16, 0.20, 14)
            b.cyl(m, u, 0.64, 0.93, 1.14, 0.185, 0.015, 14)
        for i in range(5):
            u = -1.4 + 0.66 * i
            b.cyl("basket", u, 0.18, 0.80, 0.95, 0.20, 0.25, 14)
            for k in range(8):
                b.ball(("orange", "date", "orange")[i % 3], u + 0.13 * math.cos(k * 0.79), 0.18 + 0.13 * math.sin(k * 0.79), 0.99, 0.060, 1, 7)
        for i, m in enumerate(("w_red", "s_teal", "w_yellow", "w_violet", "s_pink", "w_green", "w_blue")):      # scarves on a line
            u = -1.55 + 0.50 * i
            b.box(m, u - 0.14, u + 0.14, -0.93, -0.90, 1.45, 2.45)
        for u, m in ((-1.35, "glass_a"), (-0.45, "glass_c"), (0.45, "glass_b"), (1.35, "glass_a")):
            lamps.append(fanous(b, u, 0.95, 2.18, 0.80, m))
        w = lambda u, v: (lambda p: (p.x, p.y))(b.m @ Vector((u, -v, 0)))
        trader, buyers = w(0.2, -0.45), (w(-1.0, 1.9), w(0.9, 2.0))
        for u, v, s in ((2.35, 0.9, 1.0), (2.75, 0.5, 1.25), (3.15, 1.1, 0.8), (-2.45, 1.0, 1.1), (-2.9, 0.5, 0.9)):      # jars
            for z0, z1, r0, r1 in ((0, 0.12, 0.08, 0.17), (0.12, 0.34, 0.17, 0.235), (0.34, 0.52, 0.235, 0.16), (0.52, 0.64, 0.16, 0.075), (0.64, 0.74, 0.075, 0.085), (0.74, 0.78, 0.115, 0.105)):
                b.cyl("clay", u, v, z0 * s, z1 * s, r0 * s, r1 * s, 16)
            for sd in (-1, 1):
                b.bar("clay", (u + sd * 0.085 * s, v, 0.70 * s), (u + sd * 0.19 * s, v, 0.55 * s), 0.03 * s)
    native(b, *trader, look_at_viewer(*trader), r, "point")
    native(b, *buyers[0], 170, r, "")
    traveller(b, *buyers[1], 195, r, "")
    return lamps


def fire_bowl(b, x, y, night, s=1.0):
    """Bronze bowl on a limestone pillar."""
    z = g(x, y)
    with b.push(x, -y, z):
        b.box("tura", -0.30 * s, 0.30 * s, -0.30 * s, 0.30 * s, -0.1, 0.18 * s)
        b.cyl("tura2", 0, 0, 0.18 * s, 1.02 * s, 0.21 * s, 0.17 * s, 14)
        b.cyl("bronze", 0, 0, 1.02 * s, 1.10 * s, 0.10 * s, 0.13 * s, 14)
        b.cyl("bronze", 0, 0, 1.10 * s, 1.32 * s, 0.14 * s, 0.36 * s, 18)
        b.cyl("dark", 0, 0, 1.315 * s, 1.325 * s, 0.33 * s, n=16)
        if night:
            r = random.Random(int(x * 10 + y))
            for _ in range(12):
                a, q = r.uniform(0, 6.28), r.uniform(0.0, 0.22)
                b.cyl("flame", q * s * math.cos(a), q * s * math.sin(a), 1.30 * s, (1.30 + r.uniform(0.35, 0.80) * (1.2 - 2.6 * q)) * s, 0.10 * s, 0.0, 7)
    return Vector((x, y, z + 1.58 * s))


def board(b, mats, x, y):
    """Wooden board for the visitors."""
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        for u in (-0.72, 0.72):
            b.box("wood2", u - 0.05, u + 0.05, -0.09, -0.01, 0, 1.78)
        b.box("wood5", -0.90, 0.90, -0.02, 0.03, 0.78, 1.72)
        for z in (0.75, 1.70):
            b.box("wood2", -0.95, 0.95, -0.03, 0.05, z, z + 0.05)
        for z, size, text in ((1.43, 0.215, "SAKKARA"), (1.16, 0.175, "Step Pyramid"), (0.90, 0.175, "of Djoser")):
            cu = bpy.data.curves.new("text", "FONT")
            cu.body, cu.size, cu.align_x, cu.extrude, cu.offset = text, size, "CENTER", 0.002, 0.003
            cu.materials.append(mats["letters"])
            o = bpy.data.objects.new("text", cu)
            o.matrix_world = b.m @ Matrix.Translation((0, -0.034, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
            bpy.context.scene.collection.objects.link(o)


def camp_fire(b, r, night):
    x, y = FIRE
    rug(b, x - 1.75, y + 0.55, 62, 2.0, 1.2, "w_blue", "w_cream", "w_red")
    rug(b, x + 1.80, y + 0.55, -60, 2.0, 1.2, "w_red", "w_cream", "w_green")
    for k in range(10):
        a = 2 * math.pi * k / 10
        stone(b, x + 0.44 * math.cos(a), y + 0.44 * math.sin(a), 0.06, 0.12, 0.7, k, "rock")
    with b.push(x, -y, 0):
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            b.bar("dark" if night else "wood2", (0.34 * math.cos(a), 0.34 * math.sin(a), 0.05), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.40), 0.07)
        b.cyl("dark", 0, 0, 0.0, 0.03, 0.38, 0.34, 14)
        if night:
            q = random.Random(1)
            for _ in range(13):
                a, d = q.uniform(0, 6.28), q.uniform(0.02, 0.20)
                b.cyl("flame", d * math.cos(a), d * math.sin(a), 0.08, 0.10 + q.uniform(0.45, 0.95) * (1.2 - 2.4 * d), 0.10, 0.0, 7)
        else:
            b.cyl("steel", 0, 0, 0.40, 0.60, 0.11, 0.07, 12)
    for dx, dy, turn, what in ((-1.75, 0.15, 74, "tea"), (-1.65, 1.05, 48, "clap"), (1.75, 0.15, -72, "clap"), (1.70, 1.05, -50, "tea")):
        native(b, x + dx, y + dy, turn, r, what, z=0.05, sits=True)


def life(b, mats, time):
    night = time != "day"
    r = random.Random({"day": 21, "evening": 34, "night": 55}[time])
    lamps = tent(b, r, night) + stall(b, r, night)
    bowls = [fire_bowl(b, at(px, y), y, night, 1.0 if y < 40 else 1.15) for px, y in ROWS]
    camp_fire(b, r, night)
    # camels: one resting, one waiting with its master, a caravan further back
    camel(b, at(312, 15.0), 15.0, 172, r, 0.95, lies=True)
    x, y = at(440, 20.4), 20.4
    camel(b, x, y, 10, r, 1.0)
    native(b, x - 1.5, y - 0.85, look_at_viewer(x, y) + 20, r, "staff")
    camel(b, at(2230, 14.6), 14.6, 168, r, 1.0)
    native(b, at(2110, 13.9), 13.9, look_at_viewer(at(2110, 13.9), 13.9) - 15, r, "rein")
    for i, px in enumerate((846, 912, 980, 1046)):
        camel(b, at(px, 62.0 + i * 1.3), 62.0 + i * 1.3, 176, r, 1.0, rider=i != 2)
    for px, y, t in ((1330, 56.0, 20), (1385, 58.0, 165)):
        camel(b, at(px, y), y, t, r, 0.95, lies=px > 1350)
    # spectators and people passing by
    for px, y, n, kind in ((-215, 13.2, 3, "n"), (212, 16.2, 2, "t"), (880, 24.0, 2, "n"), (838, 30.0, 3, "t"), (1010, 34.0, 4, "t"), (1120, 23.5, 3, "n"), (1190, 27.0, 2, "t"), (1160, 20.0, 2, "n"),
                           (1990, 14.6, 2, "t"), (2430, 12.6, 3, "n"), (700, 38.0, 3, "n"), (1290, 38.0, 3, "n"), (940, 52.0, 4, "t"), (1075, 56.0, 3, "n"), (1800, 40.0, 3, "t"), (1990, 42.0, 2, "n"), (2200, 36.0, 3, "t"), (560, 40.0, 3, "t")):
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.66, 0.9), y + r.uniform(-0.35, 0.35)
            (native if kind == "n" else traveller)(b, x, d, look_at_viewer(x, d) + r.uniform(-26, 26), r, child=r.random() < 0.2)
    for _ in range(34):                                                                       # small ones at the foot of the pyramid
        d = r.uniform(74, 104)
        x = at(r.uniform(620, 1560), d)
        (native if r.random() < 0.4 else traveller)(b, x, d, r.uniform(0, 360), r, "")
    for _ in range(150):                                                                      # stones in the sand
        d = 12 + 44 * r.random() ** 1.4
        x = at(r.uniform(-320, 2560), d)
        if abs(x) > 3.5 or d > 15:
            stone(b, x, d, g(x, d) + 0.02, r.uniform(0.04, 0.15), 0.7, r.randrange(99), r.choice(("lime1", "lime2", "rock")))
    board(b, mats, at(1332, 15.6), 15.6)
    return lamps, bowls


# ---------------------------------------------------------------------------
# date palms
# ---------------------------------------------------------------------------
def palm_mesh(b, h, seed, lean=0.0, fronds=44, leaflets=26, dates=True):
    """Trunk with the stubs of old leaves, a round head of feathers, clusters of dates."""
    r = random.Random(seed)
    spot = lambda t: Vector((lean * h * t * t, 0.03 * h * math.sin(2 * t), h * t))
    n = int(h / 0.24)
    for i in range(n):
        p, q = spot(i / n), spot((i + 1) / n)
        w = 0.205 - 0.045 * i / n
        tube(b, "bark2", tuple(p), tuple(q), w, w * 1.16, 10)
        for k in range(5):
            a = 2 * math.pi * (k + 0.5 * (i % 2)) / 5
            o = Vector((math.cos(a), math.sin(a), 0))
            b.bar("bark", tuple(q + o * w * 0.92), tuple(q + o * w * 1.35 + Vector((0, 0, 0.11))), 0.065)
    top = spot(1.0)
    for i in range(fronds):
        a, e = r.uniform(0, 2 * math.pi), math.radians(r.uniform(-32, 82))
        L = r.uniform(2.5, 3.3) * (0.85 if e < 0 else 1)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        side = Vector((-math.sin(a), math.cos(a), 0))
        P = [top + d * L * t + Vector((0, 0, -1.25 * (t ** 2.2) * L / 3)) for t in [k / leaflets for k in range(leaflets + 1)]]
        for k in range(0, leaflets, 4):
            b.bar("frond2", tuple(P[k]), tuple(P[min(k + 4, leaflets)]), 0.034 - 0.022 * k / leaflets)
        m = "frond" if e > 0.1 or i % 3 else "frond3"
        V, F = [], []
        for k in range(3, leaflets):
            t = (P[k + 1] - P[k]).normalized()
            up = side.cross(t)
            l = 0.50 * math.sin(math.pi * min(1, 0.18 + 0.80 * k / leaflets)) ** 0.6
            for s in (-1, 1):
                out = (side * s * 0.80 + t * 0.55 + up * (0.28 if up.z > 0 else -0.28)).normalized()
                o = len(V)
                V += [tuple(P[k] - t * 0.028), tuple(P[k] + out * l + Vector((0, 0, -0.10 * l))), tuple(P[k] + t * 0.028)]
                F.append((o, o + 1, o + 2))
        b._add(m, V, F)
    if dates:
        for i in range(7):
            a = 2 * math.pi * i / 7 + 0.3
            o = Vector((math.cos(a), math.sin(a), 0))
            p = top + o * 0.62 + Vector((0, 0, -0.35))
            b.bar("orange", tuple(top), tuple(p), 0.030)
            for _ in range(26):
                b.ball("date", p.x + r.gauss(0, 0.10), p.y + r.gauss(0, 0.10), p.z - abs(r.gauss(0, 0.24)), 0.040, 1.2, 5)


def palms(b, mats):
    for px, y, h, seed, lean in ((-262, 20.5, 8.6, 3, 0.10), (-150, 23.5, 6.4, 8, -0.06), (2462, 19.5, 8.2, 5, -0.10), (2340, 23.0, 10.2, 6, 0.05), (2010, 47.0, 11.5, 9, -0.05), (1655, 52.0, 9.5, 12, 0.07), (1608, 56.0, 12.0, 14, -0.04), (600, 62.0, 10.5, 16, 0.06)):
        with b.push(at(px, y), -y, g(at(px, y), y) - 0.1, seed * 40):
            palm_mesh(b, h, seed, lean)
    b.finish(mats, "p_")
    kinds = []
    for k in range(4):                                                                        # the grove in the valley, from four light ones
        q = Builder()
        palm_mesh(q, 9 + k * 1.5, 30 + k, 0.05 * (k - 1.5), 20, 9, False)
        kinds.append([])
        for name, (v, f, _) in q.parts.items():
            me = bpy.data.meshes.new("grove%d%s" % (k, name))
            me.from_pydata([tuple(p) for p in v], [], f)
            me.materials.append(mats[name])
            kinds[-1].append(me)
    r = random.Random(4)
    for _ in range(330):
        y = r.uniform(260, 640)
        px = r.uniform(1480, 2600) if r.random() < 0.9 else r.uniform(380, 520)
        x, t, s = at(px, y), r.uniform(0, 6.3), r.uniform(0.85, 1.35)
        for me in r.choice(kinds):
            put(me, x, y, g(x, y) - 0.5, s, t)


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def courses(width, height, turn, dark=0.62, soft=0.15, joint=0.016):
    """Courses of limestone blocks on upright walls; turn = direction of the wall."""
    def extra(N, L, geo, col):
        mp = N.new("ShaderNodeMapping")
        mp.vector_type = "POINT"
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(-turn))
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        sep, com, add = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeCombineXYZ"), N.new("ShaderNodeMath")
        L.new(mp.outputs["Vector"], sep.inputs[0])
        L.new(sep.outputs["X"], add.inputs[0])
        L.new(sep.outputs["Y"], add.inputs[1])
        L.new(add.outputs[0], com.inputs["X"])
        L.new(sep.outputs["Z"], com.inputs["Y"])
        br = N.new("ShaderNodeTexBrick")
        br.offset, br.squash = 0.5, 1.0
        br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (1 - soft, 1 - soft * 1.05, 1 - soft * 1.2, 1), (1 + soft * 0.7, 1 + soft * 0.65, 1 + soft * 0.5, 1)
        br.inputs["Mortar"].default_value = (dark, dark * 0.95, dark * 0.88, 1)
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = joint, 0.4
        br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = width, height
        L.new(com.outputs[0], br.inputs["Vector"])
        m = N.new("ShaderNodeMixRGB")
        m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, m.inputs[1])
        L.new(br.outputs["Color"], m.inputs[2])
        return m.outputs[0]
    return extra


def materials(time):
    night = time != "day"
    air = {"day": ((0.80, 0.78, 0.72), 1500), "evening": ((0.88, 0.54, 0.44), 1700), "night": ((0.060, 0.060, 0.140), 900)}[time]
    M = Materials(*air)
    M.make("sand", (0.66, 0.455, 0.250) if time != "night" else (0.50, 0.37, 0.24), vary=0.10, scale=5.0, bump=0.06,
           extra=both(patches(3.4, (0.83, 0.80, 0.77), (1.14, 1.13, 1.10)), patches(0.035, (0.88, 0.87, 0.85), (1.10, 1.10, 1.10), 2.0)))
    M.make("desert", (0.68, 0.48, 0.28), vary=0.12, scale=0.02, extra=patches(60.0, (0.82, 0.80, 0.78), (1.12, 1.10, 1.08)))
    for n, c in (("lime1", (0.62, 0.465, 0.290)), ("lime2", (0.54, 0.395, 0.240)), ("lime3", (0.70, 0.545, 0.360)), ("lime4", (0.50, 0.365, 0.225)), ("lime5", (0.76, 0.600, 0.410)), ("dim1", (0.37, 0.262, 0.160)), ("dim2", (0.30, 0.210, 0.130))):
        M.make(n, c, vary=0.16, scale=0.9, bump=0.25, extra=patches(11.0, (0.84, 0.81, 0.78), (1.12, 1.10, 1.07), 4.0))
    M.make("rubble", (0.60, 0.435, 0.260), vary=0.22, scale=1.6, bump=0.5)
    turn = math.degrees(math.atan2(WALL[1][1] - WALL[0][1], WALL[1][0] - WALL[0][0]))
    M.make("tura", (0.76, 0.645, 0.475), vary=0.10, scale=0.8, streaks=0.10, bump=0.12, extra=both(courses(0.78, 0.36, turn), patches(2.5, (0.86, 0.83, 0.79), (1.08, 1.07, 1.05))))
    M.make("tura2", (0.80, 0.685, 0.510), vary=0.10, scale=1.2, streaks=0.08, bump=0.08)
    M.make("gap", (0.115, 0.080, 0.055))
    M.make("rock", (0.42, 0.30, 0.20), vary=0.25, scale=5.0, bump=0.4)
    M.make("flame", (1.0, 0.5, 0.1), emit=(1.0, 0.36, 0.07), power=3.6)
    M.make("bronze", (0.30, 0.17, 0.07), rough=0.35, vary=0.1)
    M.make("brass", (0.80, 0.56, 0.18), rough=0.25, vary=0.05)
    M.make("steel", (0.55, 0.56, 0.58), rough=0.25, vary=0.05)
    M.make("teaglass", (0.46, 0.13, 0.03), rough=0.1, vary=0.05)
    for n, c in (("glass_a", (1.0, 0.50, 0.12)), ("glass_b", (0.95, 0.14, 0.07)), ("glass_c", (0.08, 0.62, 0.52))):
        M.make(n, tuple(0.8 * v for v in c), rough=0.15, vary=0.05, emit=c if night else None, power=6.5)
    M.make("goat", (0.105, 0.070, 0.048), vary=0.25, scale=9.0, bump=0.3)
    M.make("rope", (0.55, 0.43, 0.27), vary=0.1)
    M.make("wood2", (0.34, 0.205, 0.105), vary=0.25, scale=5.0)
    M.make("wood5", (0.17, 0.085, 0.045), vary=0.15, scale=5.0)
    M.make("letters", (0.93, 0.84, 0.62), rough=0.6, vary=0.0, emit=(0.93, 0.80, 0.55) if night else None, power=0.35)
    M.make("wood3", (0.30, 0.13, 0.055), rough=0.35, vary=0.2, scale=8.0)
    M.make("wood4", (0.72, 0.50, 0.25), rough=0.45, vary=0.12, scale=6.0)
    M.make("reed", (0.74, 0.56, 0.28), vary=0.1)
    M.make("clay", (0.52, 0.245, 0.120), vary=0.16, scale=4.0)
    M.make("pearl", (0.80, 0.78, 0.72), rough=0.2, vary=0.35, scale=26.0)
    M.make("basket", (0.55, 0.38, 0.18), vary=0.35, scale=16.0)
    M.make("leather", (0.22, 0.125, 0.065), vary=0.15)
    M.make("dark", (0.028, 0.024, 0.024), rough=0.5, vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.090), rough=0.7, vary=0.1, scale=8)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5, vary=0.1)
    M.make("bark", (0.34, 0.245, 0.155), vary=0.25, scale=5.0)
    M.make("bark2", (0.27, 0.190, 0.120), vary=0.25, scale=4.0)
    M.make("frond", (0.125, 0.205, 0.060), rough=0.45, vary=0.35, scale=1.2)
    M.make("frond2", (0.300, 0.300, 0.110), rough=0.5, vary=0.2, scale=1.2)
    M.make("frond3", (0.330, 0.255, 0.105), rough=0.6, vary=0.3, scale=1.2)
    M.make("date", (0.34, 0.105, 0.030), rough=0.4, vary=0.3, scale=9.0)
    M.make("orange", (0.90, 0.38, 0.04), rough=0.5, vary=0.1)
    for n, c in (("skin1", (0.66, 0.43, 0.31)), ("skin2", (0.48, 0.28, 0.17)), ("skin3", (0.34, 0.185, 0.110)), ("skin4", (0.20, 0.105, 0.062)), ("hair1", (0.030, 0.022, 0.020)), ("hair2", (0.25, 0.13, 0.055)), ("hair3", (0.62, 0.43, 0.19)), ("hair4", (0.52, 0.50, 0.47)),
                 ("denim", (0.13, 0.21, 0.36)), ("khaki", (0.52, 0.42, 0.27)), ("straw", (0.80, 0.62, 0.33)), ("camel1", (0.56, 0.360, 0.185)), ("camel2", (0.66, 0.465, 0.265)), ("camel3", (0.46, 0.275, 0.135)),
                 ("g_white", (0.86, 0.84, 0.79)), ("g_blue", (0.36, 0.52, 0.68)), ("g_grey", (0.47, 0.47, 0.49)), ("g_sand", (0.68, 0.55, 0.37)), ("g_brown", (0.27, 0.165, 0.100)),
                 ("w_red", (0.62, 0.050, 0.040)), ("w_blue", (0.045, 0.135, 0.420)), ("w_cream", (0.82, 0.73, 0.54)), ("w_yellow", (0.90, 0.54, 0.060)), ("w_green", (0.055, 0.27, 0.120)), ("w_violet", (0.28, 0.065, 0.300)),
                 ("s_red", (0.72, 0.055, 0.045)), ("s_white", (0.86, 0.85, 0.82)), ("s_teal", (0.03, 0.46, 0.44)), ("s_pink", (0.90, 0.28, 0.42)),
                 ("spice1", (0.86, 0.42, 0.030)), ("spice2", (0.62, 0.060, 0.030)), ("spice3", (0.92, 0.62, 0.080)), ("spice4", (0.20, 0.30, 0.080)), ("spice5", (0.36, 0.180, 0.080))):
        M.make(n, c, rough=0.8, vary=0.10, scale=3.0)
    return M


def lights(time, lamps, bowls):
    if time == "day":
        heaven((0.95, 0.90, 0.80), (0.34, 0.56, 1.0), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 4.9, (1.0, 0.90, 0.72), aim=(0.60, 0.50, 49.18))
        s.data.angle = math.radians(0.6)
        return
    gold = (1.0, 0.56, 0.24)
    if time == "evening":
        heaven((0.95, 0.50, 0.42), (0.26, 0.27, 0.72), 0.40)
        s = light("sun", "SUN", (0, 0, 50), 5.2, (1.0, 0.50, 0.20), aim=(0.90, 0.42, 49.77))      # the last light comes from the left
        s.data.angle, s.visible_glossy = math.radians(1.6), False
        s = light("sky", "SUN", (0, 0, 50), 0.22, (0.80, 0.56, 0.80), aim=(-0.30, 0.70, 49.4))
        s.data.angle = math.radians(40)
        k = 0.42
    else:
        heaven((0.16, 0.19, 0.42), (0.05, 0.08, 0.27), 0.42)
        s = light("moon", "SUN", (0, 0, 50), 0.42, (0.52, 0.66, 1.0), aim=(0.55, 0.45, 49.25))
        s.data.angle = math.radians(2)
        k = 1.0
    for p in bowls:
        light("bowl", "POINT", (p.x, p.y - 0.05, p.z + 0.15), k * (150 + 5.0 * p.y), gold, 0.22)
    light("fire", "POINT", (FIRE[0], FIRE[1] - 0.1, 0.8), k * 330, gold, 0.28)
    for p in lamps:
        light("lantern", "POINT", (p.x, p.y - 0.25, p.z), k * 26, (1.0, 0.62, 0.30), 0.10).visible_glossy = False
    light("band", "SPOT", (at(1650, 12.6), 12.6, 3.4), k * 620, (1.0, 0.74, 0.48), 0.6, (TENT[0], TENT[1] + 0.3, 0.8), 74).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 700 if time == "evening" else 1350, (1.0, 0.76, 0.52), 2.2, (0, 8.5, 0), 112)
    if time == "night":                                                                       # the pyramid and the walls, lit from below
        (x, y), turn, _ = PYRAMID
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        spot = lambda u, v, z: (x + u * c + v * s, y + u * s - v * c, z)
        for u in (-48, -16, 16, 48):
            light("flood", "SPOT", spot(u, 92, 1.5), 66000, (1.0, 0.56, 0.24), 1.5, spot(u * 0.72, 34, 33), 100).visible_glossy = False
        for v in (-30, 8, 40):
            light("flood", "SPOT", spot(100, v, 1.5), 52000, (0.42, 0.50, 1.0), 1.5, spot(40, v * 0.7, 26), 96).visible_glossy = False
        (x0, y0), (x1, y1) = WALL
        for t in (0.12, 0.34, 0.56, 0.78, 0.98):
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            light("wall", "SPOT", (px + 3.0, py - 2.1, 0.3), 620, (1.0, 0.58, 0.26), 0.4, (px - 0.4, py + 0.3, 4.6), 100).visible_glossy = False
        for px, y_ in ((1700, 64.0), (1852, 57.0), (2030, 50.0), (2250, 43.5)):
            light("chapel", "SPOT", (at(px, y_) - 2.0, y_ - 6.0, 0.4), 1500, (1.0, 0.58, 0.26), 0.5, (at(px, y_), y_, 6.0), 96).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    night = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    terrain(mats)
    b = Builder()
    pyramid(b)
    far_pyramids(b)
    cobra_wall(b)
    chapels(b)
    lamps, bowls = life(b, mats, time)
    b.finish(mats, "b_")
    palms(b, mats)
    lights(time, lamps, bowls)
    name = "sakkara_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.12, "night": 0.80}[time])
    if "--part" not in opt:
        glow = [[round(c) for c in canvas(p)] + [round(max(16.0, 800 / p.y))] for p in lamps] + [[round(c) for c in canvas(p)] + [round(max(26.0, 2100 / p.y))] for p in bowls] if night else []
        fire = [round(c) for c in canvas(Vector((FIRE[0], FIRE[1], 0.55)))]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "fire": fire}, f)


if __name__ == "__main__":
    main()
