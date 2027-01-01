"""Stage "Bukhansan": own model of a mountain path above Seoul in autumn. Behind
a rope railing rise the three bare granite summits that once gave the mountain
its name, Samgaksan, "mountain with three horns"; on the left a pavilion and the
fortress wall with one of its gates, on the right the city far below. In the
morning mist fills the valleys, in the evening the granite glows, at night one
looks down on the lights of the city.

    /opt/bl/bin/python tools/stages/bukhansan.py morning|evening|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/bukhansan_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Not to scale: moved together for the view of the game.
Same eye point as in sevilla.py.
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
import madagaskar  # noqa: E402
from build3d import Builder, Materials, leaves  # noqa: E402
from dojo import big_tree, limb, put  # noqa: E402
from machu_picchu import blend, clouds, fbm, fitted, peak  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402

PATH = ([11.5, 15, 22, 32, 45, 62, 80, 92], [-4.9, -5.2, -6.5, -10.3, -15.0, -21.0, -24.7, -26.5])      # middle of the path to the gate: distance, x
GATE = (-25.0, 84.0)
PLAIN = -60.0                                           # where the city begins; it climbs towards the hills behind it
PAVILION = (-16.0, 20.5)
BAND = (-7.7, 12.9)                                     # flat rock of the musicians


# ---------------------------------------------------------------------------
# the land
# ---------------------------------------------------------------------------
def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def domes(X, Y):
    """The three summits of bare granite."""
    U = X + 9 * (fbm(X, Y, 70, 3, 5) - 0.5)
    left = blend(peak(U, Y, 740, 420, 166, 62, 62, 76, 1.7), peak(U, Y, 648, 428, 124, 54, 48, 66, 1.8), 6)          # Mangyeongdae, craggy
    left = left + (fbm(X, Y * 0.5, 22, 4, 11, True) - 0.55) * 20
    mid = blend(peak(U, Y, 1024, 432, 194, 76, 84, 92, 1.9), peak(U, Y, 908, 438, 138, 60, 66, 76, 1.9), 7)         # Baegundae, the highest
    mid = mid + (fbm(X, Y * 0.5, 36, 3, 12, True) - 0.55) * 13
    right = blend(peak(X, Y, 1330, 442, 172, 60, 66, 70, 2.7), peak(X, Y, 1232, 437, 112, 32, 36, 46, 2.4), 5)       # Insubong, smooth as a bell
    right = right + (fbm(X, Y * 0.5, 48, 2, 13) - 0.5) * 7
    z = blend(blend(left, mid, 5), right, 5)
    turn = X * 0.9 + 14 * fbm(X, Y, 50, 2, 14)                                 # gullies down the face
    z = z - 5.5 * smooth(np.abs(np.sin(turn / 11.0)), 0.16, 0.0) * smooth(z, 20, 60)
    return z + (fbm(X, Y, 7, 2, 15) - 0.5) * 2.4


def land(X, Y):
    """Height of the ground everywhere; the fighters stand on a level piece of the path, z = 0."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    edge = 11.75 + 0.35 * np.sin(X * 0.55 + 1) + 0.7 * (fbm(X, Y, 4, 2, 3) - 0.5)
    d = np.maximum(0, Y - edge)
    z = -44 * (1 - np.exp(-d * 0.62 / 44)) - 16 * np.clip((Y - 330) / 150, 0, 1)
    c, w, top = (np.interp(Y, [11, 16, 24, 45, 85, 130, 200], v) for v in ([-9.5, -10, -11.5, -17, -27, -60, -110], [9, 8, 8, 8.5, 13, 34, 60], [0, 0.55, 0.55, 0.3, 4.0, 14, 12]))
    ridge = top - 0.8 * np.maximum(0, np.abs(X - c) - w * 0.72)
    z = blend(z, ridge, 0.8)
    far = Y > 40
    if far.any():
        hill = peak(X, Y, 268, 150, 44, 92, 74, 72, 1.25)
        z = np.where(far, blend(z, hill, 4), z)
    if (Y > 200).any():
        foot = blend(peak(X, Y, 820, 335, 40, 240, 130, 105, 1.5), peak(X, Y, 1250, 350, 37, 130, 56, 105, 1.6), 14)
        foot = blend(foot, peak(X, Y, 480, 330, 46, 170, 130, 110, 1.4), 12)
        z = np.where(Y > 200, blend(z, blend(foot, domes(X, Y), 8), 6), z)
    rough = (fbm(X, Y, 6, 3, 21) - 0.5) * 0.9 + (fbm(X, Y, 26, 3, 22) - 0.5) * 7 * np.clip((Y - 60) / 60, 0, 1)
    way = np.abs(X - np.interp(Y, *PATH))
    calm = np.where(Y < 95, smooth(way, 0.8, 3.0), 1.0)                         # the path itself is trodden flat
    z = z + rough * calm * smooth(Y, 15, 30)
    return z * smooth(Y, 11.2, 12.8)


def g(x, y):
    return float(land(np.array([[float(x)]]), np.array([[float(y)]]))[0, 0])


dojo.g = g                                              # big_tree stands on this ground


def forest(X, Y, Z):
    """0 bare granite .. 1 wooded."""
    line = 50 + 40 * (fbm(X, Y, 45, 3, 31) - 0.5)
    low = 1 - smooth(Z, line - 7, line + 9)
    ledge = smooth(fbm(X, Y * 0.4, 17, 4, 32), 0.57, 0.64) * (1 - smooth(Z, 95, 135)) * 0.9
    return np.where(Y > 230, np.maximum(low, ledge), 1.0)


def sheet(name, mat, x0, x1, y0, y1, step, height=land, low=0.0, **fields):
    """Mesh of a piece of the land; fields: values at its points that the materials can read."""
    xs, ys = np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y) + low
    n, m = X.shape
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + m + 1, i + m], 1).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    for key, f in fields.items():
        me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", f(X, Y, Z).astype(np.float32).ravel())
    me.update()
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, me))


def slabs(X, Y, Z):
    """1 where the bare rock shows in the path."""
    a = fbm(X + 0.6 * np.sin(Y * 1.3), Y * 1.7, 2.6, 4, 47)
    return smooth(a, 0.53, 0.61)


def trodden(X, Y, Z):
    return 1 - smooth(np.abs(X - np.interp(Y, *PATH)), 0.75, 1.5)


def terrain(mats):
    def near(X, Y):
        k = slabs(X, Y, 0)
        return land(X, Y) + (0.045 * k + 0.012 * (fbm(X, Y, 0.5, 2, 42) - 0.5) * (1 - k) + 0.02 * (fbm(X, Y, 1.6, 2, 43) - 0.5) * k) * smooth(Y, 1.2, 3.0) - 0.03
    sheet("trail", mats["trail"], -17, 21, 1.2, 12.9, 0.06, near, rock=slabs)
    sheet("slope", mats["floor"], -48, 62, 12.6, 46, 0.25, low=-0.03, rock=trodden)
    sheet("hillside", mats["floor"], -190, 190, 45.5, 200, 1.0, low=-0.05, rock=trodden)
    sheet("valley", mats["mountain"], -420, 420, 198, 322, 3.0, low=-0.1, wood=forest)
    sheet("domes", mats["mountain"], at(340, 420), at(1680, 420), 318, 455, 0.8, wood=forest)

    def ranges(peaks, size, amp, seed):
        def height(X, Y):
            z = np.full_like(X, PLAIN - 20.0)
            for q in peaks:
                z = blend(z, peak(X, Y, *q), 24)
            return z + (fbm(X, Y, size, 5, seed, True) - 0.55) * amp * np.clip((z - PLAIN) / 60, 0, 1)
        return height
    sheet("range1", mats["range"], at(-420, 900), at(1250, 900), 700, 980, 5.0, ranges([(330, 900, 226, 260, 210, 190), (40, 920, 170, 240, 240, 200), (-260, 900, 205, 260, 260, 200), (640, 900, 150, 230, 260, 200)], 130, 92, 51))
    sheet("range2", mats["range"], at(1150, 1800), at(2750, 1800), 1640, 1860, 8.0, ranges([(1560, 1800, 120, 320, 300, 150, 1.3), (1900, 1800, 128, 260, 260, 150, 1.3), (2210, 1800, 216, 300, 330, 150, 1.25), (2580, 1800, 128, 300, 320, 150, 1.3)], 190, 84, 52))
    sheet("hill", mats["range0"], at(1380, 1250), at(2150, 1250), 1110, 1330, 4.0, ranges([(1690, 1250, 62, 95, 120, 110, 1.4), (1950, 1260, 20, 130, 130, 100, 1.5)], 60, 18, 53))


# ---------------------------------------------------------------------------
# roofs, the pavilion, the gate, the wall
# ---------------------------------------------------------------------------
def tiled_roof(b, w, d, h, ridge, up, step, t=0.10, rafters=True):
    """Korean roof on eaves of the half widths w and d: hollow slopes, corners swung upwards, rows of round tiles.
    ridge: half its length, 0 = the slopes meet in a point. Foot of the eaves at z = 0."""
    corner = [(-w, d), (w, d), (w, -d), (-w, -d)]
    top = [(-ridge, 0), (ridge, 0), (ridge, 0), (-ridge, 0)]

    def spot(k, s, q, lift=0.0):
        e = [corner[k][i] + (corner[(k + 1) % 4][i] - corner[k][i]) * s for i in (0, 1)]
        r = [top[k][i] + (top[(k + 1) % 4][i] - top[k][i]) * s for i in (0, 1)]
        bow = abs(2 * s - 1) ** 2.4
        out = 1 + 0.05 * bow * (1 - q)
        return ((e[0] * out) + (r[0] - e[0] * out) * q, (e[1] * out) + (r[1] - e[1] * out) * q, h * (0.55 * q + 0.45 * q * q) + up * bow * (1 - q) ** 2 + lift)

    for k in range(4):
        n, m = 16, 7
        P = [spot(k, i / n, j / m) for j in range(m + 1) for i in range(n + 1)]
        F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        b._add("tile", P, F, True)
        b._add("danch", [(x, y, z - t * 1.3) for x, y, z in P], F, True)
        long_ = 2 * (w if k % 2 == 0 else d)
        for i in range(n):                                                      # edge of the eaves, a board under it
            a, c = spot(k, i / n, 0, -t * 0.4), spot(k, (i + 1) / n, 0, -t * 0.4)
            b.bar("tile2", a, c, t * 1.1)
            b.bar("danch_red", (a[0], a[1], a[2] - t), (c[0], c[1], c[2] - t), t * 0.8)
        rows = max(4, round(long_ / step))
        for i in range(rows + 1):
            s = i / rows
            lo = [spot(k, s, j / 5, t * 0.35) for j in range(6)]
            for a, c in zip(lo, lo[1:]):
                b.bar("tile2", a, c, step * 0.42)
            b.ball("tile2", *lo[0], step * 0.30, 1.0, 7)
            if rafters and i < rows:
                a, c = spot(k, s + 0.5 / rows, 0.02, -t * 2.0), spot(k, s + 0.5 / rows, 0.42, -t * 2.3)
                b.bar("danch", a, c, step * 0.36)
                b.ball("danch_white", *a, step * 0.22, 1.0, 6)
        hip = [spot(k, 0, j / 6, t * 0.9) for j in range(7)]                     # ribs on the corners: white mortar under dark tiles
        for a, c in zip(hip, hip[1:]):
            b.bar("mortar", a, c, t * 1.7)
            b.bar("tile2", (a[0], a[1], a[2] + t * 0.9), (c[0], c[1], c[2] + t * 0.9), t * 1.3)
    if ridge:
        b.box("mortar", -ridge, ridge, -t, t, h - t * 0.5, h + t * 2.2)
        b.box("tile2", -ridge - t, ridge + t, -t * 1.3, t * 1.3, h + t * 2.2, h + t * 3.2)
        for s in (-1, 1):
            b.box("tile2", s * ridge - t * 1.5, s * ridge + t * 1.5, -t * 1.6, t * 1.6, h - t, h + t * 5.0)
    else:
        b.cyl("mortar", 0, 0, h - t, h + t * 2, t * 2.2, t * 1.6, 12)
        b.ball("tile2", 0, 0, h + t * 3.4, t * 1.9, 0.85, 10)
        b.cyl("tile2", 0, 0, h + t * 4.5, h + t * 7.0, t * 0.9, t * 0.15, 8)


def lotus_lamp(b, x, y, z, s, colour, lit):
    """Round paper lantern with petals, as they hang at the temples."""
    m = ("lamp_" if lit else "paper_") + colour
    b.ball(m, x, -y, z, 0.16 * s, 0.86, 12)
    for k in range(8):
        a = 2 * math.pi * k / 8
        b.ball("paper_" + colour, x + 0.10 * s * math.cos(a), -y + 0.10 * s * math.sin(a), z - 0.10 * s, 0.065 * s, 0.9, 6)
    b.bar("paper_green", (x, -y, z - 0.17 * s), (x, -y, z - 0.36 * s), 0.035 * s)
    b.bar("black", (x, -y, z + 0.13 * s), (x, -y, z + 0.24 * s), 0.012)


LAMP_COLOURS = ("red", "yellow", "pink", "green", "blue", "orange")
GLOW = {"red": (1.0, 0.10, 0.05), "yellow": (1.0, 0.62, 0.10), "pink": (1.0, 0.25, 0.42), "green": (0.22, 0.85, 0.25), "blue": (0.16, 0.42, 1.0), "orange": (1.0, 0.33, 0.05)}


def lamp_string(b, p, q, sag, step, lit, k0=0, s=1.0):
    """Lanterns on a rope between two points of the world. Returns where they hang."""
    n = max(2, round((Vector(q) - Vector(p)).length / step))
    spots, last = [], None
    for i in range(n * 3 + 1):
        t = i / (n * 3)
        c = tuple(p[k] + (q[k] - p[k]) * t for k in (0, 1)) + (p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t),)
        if last:
            b.bar("black", (last[0], -last[1], last[2]), (c[0], -c[1], c[2]), 0.016)
        if i % 3 == 1:
            lotus_lamp(b, c[0], c[1], c[2] - 0.24 * s, s, LAMP_COLOURS[(i // 3 + k0) % 6], lit)
            spots.append((c[0], c[1], c[2] - 0.24 * s, LAMP_COLOURS[(i // 3 + k0) % 6]))
        last = c
    return spots


def pavilion(b, lit):
    """Open pavilion of painted wood on a terrace of granite."""
    x, y = PAVILION
    z = g(x, y)
    with b.push(x, -y, z, 20):
        b.box("block", -2.75, 2.75, -2.75, 2.75, -2.2, 0.30)
        b.box("kerb", -2.85, 2.85, -2.85, 2.85, 0.22, 0.34)
        b.box("plank", -2.15, 2.15, -2.15, 2.15, 0.72, 0.84)
        for s in (-1, 1):
            for v in (-2.0, 0, 2.0):
                b.cyl("kerb", s * 2.0, v, 0.3, 0.62, 0.26, 0.20, 8, smooth=False)
                b.cyl("danch_red", s * 2.0, v, 0.62, 3.35, 0.125, n=12)
            for v in (-2.0, 2.0):                                                # beams and railing on all four sides
                for (u0, v0), (u1, v1) in (((-2.0, v), (2.0, v)), ((v, -2.0), (v, 2.0))):
                    if s > 0:
                        b.bar("danch", (u0, v0, 3.24), (u1, v1, 3.24), 0.24)
                        b.bar("danch", (u0, v0, 2.86), (u1, v1, 2.86), 0.15)
                        for q, m in ((0.05, "danch_red"), (0.10, "danch_white"), (0.15, "danch_blue"), (0.20, "danch_gold"), (0.80, "danch_gold"), (0.85, "danch_blue"), (0.90, "danch_white"), (0.95, "danch_red")):
                            c = [u0 + (u1 - u0) * q, v0 + (v1 - v0) * q]
                            e = [u0 + (u1 - u0) * (q + 0.035), v0 + (v1 - v0) * (q + 0.035)]
                            b.bar(m, (*c, 3.24), (*e, 3.24), 0.255)
                        front = v0 == v1 and v > 0
                        for h in (1.04, 1.30):
                            for a, c in (((0.0, 0.32), (0.68, 1.0)) if front else ((0.0, 1.0),)):              # open at the steps
                                b.bar("danch_red", (u0 + (u1 - u0) * a, v0 + (v1 - v0) * a, h), (u0 + (u1 - u0) * c, v0 + (v1 - v0) * c, h), 0.07)
                        for i in range(21):
                            q = i / 20
                            if not (front and 0.32 < q < 0.68):
                                b.bar("danch", (u0 + (u1 - u0) * q, v0 + (v1 - v0) * q, 0.84), (u0 + (u1 - u0) * q, v0 + (v1 - v0) * q, 1.30), 0.035)
        for i, h in enumerate((0.34, 0.50, 0.66)):
            b.box("kerb", -0.75, 0.75, 2.1, 2.95 - 0.28 * i, h - 0.2, h + 0.06)
        for u in np.linspace(-2.0, 2.0, 7):                                     # brackets under the eaves
            for v in (-2.0, 2.0):
                for p in ((u, v), (v, u)):
                    b.box("danch_blue", p[0] - 0.09, p[0] + 0.09, p[1] - 0.09, p[1] + 0.09, 3.36, 3.46)
                    b.box("danch_gold", p[0] - 0.14, p[0] + 0.14, p[1] - 0.14, p[1] + 0.14, 3.46, 3.56)
        b.box("danch", -2.15, 2.15, -2.15, 2.15, 3.55, 3.66)
        b.box("black", -0.62, 0.62, 2.10, 2.16, 2.92, 3.34)                     # board with the name
        with b.push(0, 0, 3.72):
            tiled_roof(b, 3.35, 3.35, 2.15, 0, 0.52, 0.27)
        m = b.m.copy()
    return [m @ Vector(p) for p in ((-3.1, -3.1, 3.72), (3.1, -3.1, 3.72), (0, 0, 2.6))]


def gate(b):
    """Gate of the mountain fortress: an arch of granite, a wooden hall on top."""
    x, y = GATE
    z = g(x, y) - 0.3
    with b.push(x, -y, z, 10):
        W, H = 7.4, 6.0
        arch = [(1.9 * math.cos(t), 2.5 + 1.9 * math.sin(t)) for t in [math.pi * i / 14 for i in range(15)]]
        b.extrude("ashlar", [(-W, -4), (-1.9, -4), (-1.9, 0)] + arch[::-1] + [(1.9, 0), (1.9, -4), (W, -4), (W - 0.35, H), (-W + 0.35, H)], -3.2, 3.2)
        for t0, t1 in zip(range(14), range(1, 15)):                             # ring of wedge stones
            a, c = math.pi * (t0 + 0.06) / 14, math.pi * (t1 - 0.06) / 14
            b.extrude("kerb", [(r * math.cos(t), 2.5 + r * math.sin(t)) for r, t in ((1.9, a), (2.5, a), (2.5, c), (1.9, c))], 3.1, 3.32)
        for s in (-1, 1):                                                        # the doors stand open
            b.box("door", s * 1.85 - 0.1, s * 1.85 + 0.1, 0.6, 2.9, -1, 3.0)
        b.box("kerb", -W + 0.2, W - 0.2, -3.35, 3.35, H, H + 0.28)
        for v in (3.0, -3.0):
            for i in range(7):
                u = -W + 1.25 + i * 2.05
                b.box("block", u - 0.9, u + 0.9, v - 0.28, v + 0.28, H + 0.28, H + 1.25)
                b.extrude("tile2", [(-1.0, 0), (1.0, 0), (0.95, 0.22), (-0.95, 0.22)], v - 0.42, v + 0.42, u, H + 1.25)
        for u in (-4.5, -1.5, 1.5, 4.5):
            for v in (-1.9, 1.9):
                b.cyl("danch_red", u, v, H + 0.2, H + 3.4, 0.20, n=10)
        b.box("danch", -4.8, 4.8, -2.1, 2.1, H + 3.0, H + 3.7)
        for i in range(17):
            b.box("danch_gold" if i % 2 else "danch_blue", -4.8 + i * 0.58, -4.5 + i * 0.58, 2.05, 2.25, H + 3.35, H + 3.75)
        b.box("plank", -4.4, 4.4, -1.7, -1.5, H + 0.3, H + 3.0)
        with b.push(0, 0, H + 3.8):
            tiled_roof(b, 6.6, 4.0, 3.1, 3.5, 0.95, 0.62, 0.17)
    return z


def fortress_wall(b, points, h=3.6, part=2.5):
    """Wall over hill and dale: it follows the ground in steps, on top of it a parapet with gaps and loopholes."""
    P = [Vector(p) for p in points]
    line = []
    for p, q in zip(P, P[1:]):
        n = max(1, round((q - p).length / part))
        line += [p.lerp(q, i / n) for i in range(n)]
    line.append(P[-1])
    Z = [g(p.x, p.y) for p in line]
    k = part / 2.5
    for i, (p, q) in enumerate(zip(line, line[1:])):
        c = (p + q) / 2
        L = (q - p).length / 2
        top = (Z[i] + Z[i + 1]) / 2 + h
        with b.push(c.x, -c.y, 0, math.degrees(math.atan2(q.y - p.y, q.x - p.x))):
            b.box("ashlar", -L - 0.05, L + 0.05, -1.0 * k, 1.0 * k, min(Z[i], Z[i + 1]) - 3, top)
            b.box("block", -L * 0.88, L * 0.88, 0.45 * k, 0.95 * k, top, top + 1.15 * k)
            b.box("black", -0.12 * k, 0.12 * k, 0.90 * k, 0.97 * k, top + 0.35 * k, top + 0.70 * k)
            b.extrude("tile2", [(-L * 0.94, 0), (L * 0.94, 0), (L * 0.90, 0.24 * k), (-L * 0.90, 0.24 * k)], 0.32 * k, 1.08 * k, 0, top + 1.15 * k)


WALL_LEFT = [(-32.2, 85.2), (-38, 91), (-44, 99), (-51, 107), (-59, 115), (-67, 124), (-76, 134), (-86, 143), (-97, 150), (-112, 155), (-130, 158)]
WALL_RIGHT = [(-17.8, 82.8), (-11, 85), (-4, 92), (3, 102), (9, 116)]
WALL_FAR = [(at(px, d), d) for px, d in ((560, 262), (620, 272), (690, 276), (742, 290), (800, 297), (868, 300), (930, 306), (985, 322), (1030, 338))]


# ---------------------------------------------------------------------------
# the city
# ---------------------------------------------------------------------------
def town(y):
    """Height of the ground of the city."""
    return PLAIN + 0.030 * (y - 500)


def city(b, night):
    r = random.Random(12)
    b._add("plain", [(-900, -470, town(470)), (2600, -470, town(470)), (3400, -1990, town(1990)), (-900, -1990, town(1990))], [(0, 1, 2, 3)])
    river = [(at(px, d), d) for px, d in ((1380, 1120), (1620, 1060), (1800, 1020), (2000, 1060), (2250, 1130), (2700, 1090))]
    wide = [(at(px, d), d) for px, d in ((1380, 1290), (1620, 1260), (1800, 1230), (2000, 1290), (2250, 1400), (2700, 1330))]
    n = len(river)
    b._add("river", [(x, -y, town(y) + 0.5) for x, y in river + wide], [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)])

    def dry(x, y):
        px = 960 + x * 1100 / y
        lo, hi = (np.interp(px, [960 + q[0] * 1100 / q[1] for q in s], [q[1] for q in s]) for s in (river, wide))
        return not lo - 25 < y < hi + 25

    def house(x, y, w, d, h, mat, turn):
        with b.push(x, -y, town(y), turn):
            b.box(mat, -w / 2, w / 2, -d / 2, d / 2, -3, h)
            if night:
                size = y / 1100 * 2.1                                            # rows of windows, about half of them lit
                n, m = max(1, int(w / (size * 1.7))), max(1, int(h / (size * 1.9)))
                busy, own = r.uniform(0.20, 0.62), r.choice(["lit1", "lit1", "lit3", "lit2"])
                for i in range(n):
                    for k in range(m):
                        if r.random() < busy:
                            u, z = -w / 2 + (i + 0.5) * w / n, (k + 0.5) * h / m
                            b.box(own if r.random() < 0.7 else r.choice(["lit1", "lit2", "lit3"]), u - size * 0.36, u + size * 0.36, d / 2, d / 2 + 0.1, z - size * 0.30, z + size * 0.30)
            elif h > 12:
                for k in range(int(h / 5)):
                    b.box("window", -w / 2 * 0.92, w / 2 * 0.92, d / 2, d / 2 + 0.05, 2 + k * 5, 4.0 + k * 5)

    for _ in range(260):                                                        # rows of apartment blocks
        y = r.uniform(520, 1750)
        x = at(r.uniform(1380, 2720), y)
        if not dry(x, y):
            continue
        h, turn, mat = r.uniform(24, 44), r.uniform(-25, 25), r.choice(["apt1", "apt1", "apt2", "apt3"])
        for k in range(r.randint(2, 5)):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            house(x + k * 27 * s * 0.5 + k * 23 * c, y + k * 18, 20, 8, h, mat, turn)
    for _ in range(700):                                                        # lower houses between them
        y = 500 + 1300 * r.random()
        x = at(r.uniform(1380, 2720), y)
        if dry(x, y):
            house(x, y, r.uniform(10, 24), r.uniform(9, 16), r.uniform(6, 16), r.choice(["apt2", "apt3", "brick", "apt1"]), r.uniform(-30, 30))
    for px, d, m, spread in ((1590, 900, 16, 36), (1800, 860, 13, 30), (2100, 960, 20, 70), (1945, 1560, 14, 40), (2380, 1500, 16, 70)):         # towers in clusters
        for _ in range(m):
            y = d + r.uniform(-40, 40)
            x = at(px + r.gauss(0, spread), y)
            house(x, y, r.uniform(13, 22), r.uniform(12, 20), r.uniform(42, 96), r.choice(["glass", "glass", "apt3", "apt1"]), r.uniform(-20, 20))
    x, y = at(2168, 1480), 1480.0                                               # one much higher than all others, pointed
    with b.push(x, -y, town(y), 20):
        for k in range(10):
            b.cyl("glass", 0, 0, k * 19, (k + 1) * 19, 18 - 1.55 * k, 18 - 1.55 * (k + 1), 8, smooth=False)
            if night:
                for q in range(9):
                    a = r.uniform(0, math.pi)
                    w, z = (17.4 - 1.55 * k) * math.cos(a), k * 19 + 2 * q
                    b.box("lit2", w - 0.9, w + 0.9, (18 - 1.55 * k) * math.sin(a), (18 - 1.55 * k) * math.sin(a) + 0.3, z, z + 1.8)
    x, y = at(1690, 1250), 1250.0                                               # tower on the hill in the middle of the city
    z = 57.0
    with b.push(x, -y, z, 0):
        b.cyl("mast", 0, 0, 0, 34, 2.6, 2.0, 10)
        b.cyl("mast", 0, 0, 30, 36, 3.0, 5.6, 14)
        b.cyl("tower_lamp" if night else "window", 0, 0, 36, 42, 5.8, n=14)
        b.cyl("mast", 0, 0, 42, 46, 5.0, 2.4, 14)
        b.cyl("mast", 0, 0, 46, 74, 1.1, 0.5, 8)
    if night:                                                                   # streets, a bridge over the river
        for _ in range(64):
            y0 = r.uniform(520, 1700)
            px0 = r.uniform(1400, 2600)
            a = r.choice([0.15, -0.2, 1.3, 1.75]) + r.uniform(-0.1, 0.1)
            for k in range(r.randint(10, 26)):
                x, y = at(px0, y0) + k * 11 * math.cos(a), y0 + k * 11 * math.sin(a)
                if y < 1900 and dry(x, y):
                    b.ball("street", x, -y, town(y) + 3.5, 0.00085 * y, 1, 5)
        for px in (1745, 2240):
            x0, x1 = at(px, 1010), at(px + 26, 1420)
            for k in range(30):
                t = k / 29
                b.ball("street", x0 + (x1 - x0) * t, -(1010 + 410 * t), town(1010 + 410 * t) + 8, 0.95, 1, 5)
    else:
        for px in (1745, 2240):
            b.bar("apt3", (at(px, 1010), -1010, town(1010) + 5), (at(px + 26, 1420), -1420, town(1420) + 5), 3.5)


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
JACKETS = ("wear_red", "wear_orange", "wear_yellow", "wear_teal", "wear_blue", "wear_violet", "wear_pink", "wear_lime")


def head(b, r, h, z, woman=None):
    tone, hair = r.choice(["skin1", "skin1", "skin2", "skin3"]), r.choice(["hair1", "hair1", "hair1", "hair2", "hair3"])
    b.cyl(tone, 0, 0, z - 0.20 * h, z - 0.06 * h, 0.052 * h, n=8)
    b.ball(tone, 0, 0.012, z, 0.098 * h, 1.22, 12)
    b.ball(hair, 0, -0.020, z + 0.042 * h, 0.107 * h, 1.02, 14)
    for s in (-1, 1):
        b.ball("hair1", s * 0.034 * h, 0.103 * h, z + 0.004 * h, 0.0105 * h, 1.2, 7)
        b.bar(hair, (s * 0.020 * h, 0.108 * h, z + 0.028 * h), (s * 0.052 * h, 0.098 * h, z + 0.029 * h), 0.008 * h)
        b.ball(tone, s * 0.098 * h, 0.0, z, 0.018 * h, 1.5, 7)
    b.ball(tone, 0, 0.112 * h, z - 0.018 * h, 0.013 * h, 1.3, 7)
    b.bar("lips", (-0.020 * h, 0.099 * h, z - 0.052 * h), (0.020 * h, 0.099 * h, z - 0.052 * h), 0.008 * h)
    if woman:
        b.ball(hair, 0, -0.07, z - 0.07 * h, 0.085 * h, 1.3, 10)
    return tone, hair


def hiker(b, x, y, turn, r, z=None, sits=False, lamp=False):
    """Colourful jacket, rucksack, boots, a sun hat or cap, often poles."""
    h = r.uniform(0.92, 1.05)
    z = g(x, y) if z is None else z
    jacket, pack = r.sample(JACKETS, 2)
    pants = r.choice(["pants1", "pants1", "pants2", "pants3"])
    with b.push(x, -y, z - (0.46 * h if sits else 0), turn):
        for s in (-0.10, 0.10):
            if sits:
                tube(b, pants, (s, 0, 0.92 * h), (s * 1.6, 0.45 * h, 0.96 * h), 0.09 * h, 0.075 * h)
                tube(b, pants, (s * 1.6, 0.45 * h, 0.96 * h), (s * 1.6, 0.44 * h, 0.52 * h), 0.072 * h, 0.06 * h)
                b.box("boot", s * 1.6 - 0.055, s * 1.6 + 0.055, 0.38 * h, 0.66 * h, 0.46 * h, 0.58 * h)
            else:
                tube(b, pants, (s * 1.2, 0, 0.08), (s * 0.9, 0, 0.92 * h), 0.070 * h, 0.095 * h)
                b.box("boot", s * 1.2 - 0.055, s * 1.2 + 0.055, -0.09, 0.18 * h, 0, 0.14)
                b.cyl("sock", s * 1.2, 0, 0.13, 0.19, 0.075, n=8)
        b.cyl(jacket, 0, 0, 0.84 * h, 1.16 * h, 0.170 * h, 0.185 * h, 14)
        b.cyl(jacket, 0, 0, 1.16 * h, 1.40 * h, 0.185 * h, 0.095 * h, 14)
        b.cyl(jacket, 0, 0, 1.36 * h, 1.44 * h, 0.085 * h, 0.075 * h, 10)
        b.bar("black", (0, 0.172 * h, 0.86 * h), (0, 0.10 * h, 1.38 * h), 0.014)
        for s in (-1, 1):
            b.box("black", s * 0.105 * h - 0.030 * h, s * 0.105 * h + 0.030 * h, 0.140 * h, 0.150 * h, 0.945 * h, 0.953 * h)
        b.box(pack, -0.17 * h, 0.17 * h, -0.40 * h, -0.15 * h, 0.92 * h, 1.36 * h)
        b.ball(pack, 0, -0.27 * h, 1.36 * h, 0.165 * h, 0.55, 10)
        b.box("black", -0.13 * h, 0.13 * h, -0.43 * h, -0.39 * h, 0.96 * h, 1.12 * h)
        for s in (-1, 1):
            b.bar("black", (s * 0.095 * h, 0.168 * h, 1.02 * h), (s * 0.085 * h, 0.09 * h, 1.38 * h), 0.035 * h)
        tone, _ = head(b, r, h, 1.58 * h, r.random() < 0.5)
        k = r.random()
        cap = r.choice(JACKETS + ("cap1", "cap2", "cap2"))
        if lamp:
            b.ball(cap, 0, 0, 1.640 * h, 0.113 * h, 1.0, 12, True)               # knitted cap
            b.cyl("black", 0, 0, 1.640 * h, 1.665 * h, 0.117 * h, n=14)
            b.ball("headlamp", 0, 0.120 * h, 1.652 * h, 0.026 * h, 1, 8)
        elif k < 0.45:                                                           # hat with a wide soft brim
            b.cyl(cap, 0, 0, 1.618 * h, 1.672 * h, 0.190 * h, 0.112 * h, 18)
            b.ball(cap, 0, 0, 1.66 * h, 0.112 * h, 0.85, 12, True)
        elif k < 0.85:                                                           # cap with a peak
            b.ball(cap, 0, 0, 1.635 * h, 0.112 * h, 0.95, 12, True)
            b.box(cap, -0.065 * h, 0.065 * h, 0.08 * h, 0.21 * h, 1.64 * h, 1.66 * h)
        pose = r.choice(["poles", "poles", "clap", "down", "photo"]) if not sits else "lap"
        for s in (1, -1):
            hand = {"poles": (s * 0.30, 0.24, 1.06), "clap": (s * 0.04, 0.32, 1.24), "down": (s * 0.25, 0.08, 0.86), "photo": (s * 0.07, 0.30, 1.50), "lap": (s * 0.14, 0.36, 1.02)}[pose]
            elbow = (s * 0.27 * h, 0.05 * h, 1.12 * h)
            hand = tuple(c * h for c in hand)
            b.ball(jacket, s * 0.15 * h, 0, 1.33 * h, 0.075 * h, 1, 10)
            tube(b, jacket, (s * 0.155 * h, 0, 1.335 * h), elbow, 0.066 * h, 0.056 * h)
            tube(b, jacket, elbow, hand, 0.054 * h, 0.042 * h)
            b.ball(tone, *hand, 0.044 * h, 1.0, 8)
            if pose == "poles":
                b.bar("steel", (hand[0], hand[1], hand[2] + 0.09), (s * 0.34 * h, 0.34 * h, 0.0), 0.020)
                b.bar("black", (hand[0], hand[1], hand[2] + 0.11), (hand[0], hand[1], hand[2] - 0.05), 0.036)
        if pose == "photo":
            b.box("black", -0.085, 0.085, 0.31 * h, 0.32 * h, 1.47 * h, 1.56 * h)


def musician(b, x, y, z, turn, r, plays, woman):
    """Sits on a mat in a hanbok."""
    coat, skirt = r.choice((("silk1", "silk2"), ("silk3", "silk4"), ("silk5", "silk6"))) if woman else r.choice((("coat1", "coat1"), ("coat2", "coat2")))
    with b.push(x, -y, z, turn):
        b.ball(skirt, 0, 0.06, 0.0, 0.47 if woman else 0.42, 0.62 if woman else 0.48, 18, True)
        b.cyl(coat, 0, -0.02, 0.24, 0.52, 0.165, 0.175, 14)
        b.cyl(coat, 0, -0.02, 0.52, 0.72, 0.175, 0.085, 14)
        b.bar("collar", (-0.07, 0.085, 0.73), (0.05, 0.158, 0.50), 0.030)
        b.bar("collar", (0.07, 0.085, 0.73), (0.02, 0.150, 0.55), 0.030)
        if woman:                                                                # the long ribbon
            b.bar("ribbon", (0.03, 0.17, 0.52), (0.06, 0.36, 0.22), 0.040)
        tone, hair = head(b, r, 1.0, 0.90, woman)
        if woman:
            b.ball("hair1", 0, -0.12, 0.84, 0.062, 0.8, 10)
            b.bar("danch_gold", (-0.13, -0.13, 0.85), (0.13, -0.13, 0.84), 0.018)
        else:                                                                    # hat of black horsehair
            b.cyl("gat", 0, 0, 0.965, 0.975, 0.255, 0.25, 22)
            b.cyl("gat", 0, 0, 0.97, 1.13, 0.088, 0.078, 14)
            for s in (-1, 1):
                b.bar("black", (s * 0.095, 0.02, 0.96), (s * 0.02, 0.10, 0.78), 0.010)
        hands = {"janggu": ((0.37, 0.42, 0.44), (-0.37, 0.42, 0.44)), "gayageum": ((0.33, 0.42, 0.36), (-0.06, 0.42, 0.31)), "daegeum": ((-0.24, 0.20, 0.74), (-0.52, 0.19, 0.68)),
                 "haegeum": ((0.13, 0.28, 0.62), (-0.20, 0.34, 0.37)), "buk": ((0.30, 0.44, 0.50), (-0.28, 0.42, 0.58))}[plays]
        for s, hand in zip((1, -1), hands):
            elbow = (0.5 * (s * 0.17 + hand[0]) + s * 0.10, 0.08, 0.42 if plays != "daegeum" else 0.50)
            b.ball(coat, s * 0.145, -0.02, 0.645, 0.072, 1, 10)
            tube(b, coat, (s * 0.15, -0.02, 0.65), elbow, 0.064, 0.072)          # sleeves wide in the middle
            tube(b, coat, elbow, hand, 0.076, 0.046)
            b.ball(tone, *hand, 0.040, 1.0, 8)
        if plays == "janggu":                                                    # drum like an hourglass
            tube(b, "lacquer", (-0.27, 0.46, 0.22), (-0.05, 0.46, 0.22), 0.155, 0.060, 16)
            tube(b, "lacquer", (0.27, 0.46, 0.22), (0.05, 0.46, 0.22), 0.155, 0.060, 16)
            tube(b, "lacquer", (-0.06, 0.46, 0.22), (0.06, 0.46, 0.22), 0.062, 0.062, 12)
            for s in (-1, 1):
                tube(b, "hide", (s * 0.265, 0.46, 0.22), (s * 0.292, 0.46, 0.22), 0.205, 0.205, 20)
                b._add("hide", [(s * 0.293, 0.46 + 0.205 * math.cos(a), 0.22 + 0.205 * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(20)]], [tuple(range(20))])
            for i in range(10):
                a, c = 2 * math.pi * i / 10, 2 * math.pi * (i + 0.5) / 10
                b.bar("collar", (-0.28, 0.46 + 0.19 * math.cos(a), 0.22 + 0.19 * math.sin(a)), (0.28, 0.46 + 0.19 * math.cos(c), 0.22 + 0.19 * math.sin(c)), 0.012)
            b.bar("bamboo", (0.37, 0.42, 0.44), (0.31, 0.50, 0.24), 0.014)
        elif plays == "gayageum":                                                # long zither over the knees
            b.extrude("wood", [(-0.86, 0.10), (0.56, 0.26), (0.56, 0.31), (-0.86, 0.15)], 0.32, 0.54)
            for i in range(12):
                u = -0.55 + 0.072 * i
                b.box("hide", u, u + 0.018, 0.34 + 0.014 * i, 0.36 + 0.014 * i, 0.19 + 0.008 * i, 0.235 + 0.008 * i)
        elif plays == "daegeum":                                                 # bamboo flute, held across
            tube(b, "bamboo", (0.10, 0.17, 0.875), (-0.72, 0.17, 0.66), 0.024, 0.021, 9)
        elif plays == "haegeum":                                                 # fiddle with two strings
            tube(b, "wood", (0.10, 0.20, 0.30), (0.10, 0.34, 0.30), 0.062, 0.050, 12)
            tube(b, "bamboo", (0.10, 0.27, 0.32), (0.13, 0.27, 0.88), 0.015, 0.012, 7)
            b.bar("collar", (-0.34, 0.37, 0.36), (0.32, 0.37, 0.40), 0.012)
        elif plays == "buk":                                                     # barrel drum
            tube(b, "lacquer", (-0.20, 0.46, 0.24), (0.20, 0.46, 0.24), 0.225, 0.225, 20)
            for s in (-1, 1):
                b._add("hide", [(s * 0.202, 0.46 + 0.225 * math.cos(a), 0.24 + 0.225 * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(20)]], [tuple(range(20))])
            b.bar("bamboo", (-0.28, 0.42, 0.58), (-0.06, 0.52, 0.50), 0.026)


# ---------------------------------------------------------------------------
# along the path
# ---------------------------------------------------------------------------
def boulder(b, x, y, z, s, flat=0.7, seed=0, wide=1.0, mat="granite", turn=0.0):
    """Granite block, rounded by the weather."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.3) for _ in range(8)]
    n, rows = 26, 15
    P = []
    c, q = math.cos(turn), math.sin(turn)
    for i in range(rows + 1):
        t = -math.pi / 2 + math.pi * i / rows
        for k in range(n):
            a = 2 * math.pi * k / n
            u, v, w = math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)
            w = math.copysign(abs(w) ** 0.8, w)
            f = 1 + 0.10 * math.sin(2.1 * u + 1.7 * w + ph[0]) * 1.2 + 0.08 * math.sin(3.3 * v - 2.0 * u + ph[1]) + 0.05 * math.sin(5.1 * w + 3.9 * u + ph[2]) + 0.03 * math.sin(8.3 * v + 6.1 * w + ph[3])
            u, v, w = u * f * s * wide, v * f * s, w * f * s * flat
            P.append((x + u * c - v * q, -(y + u * q + v * c), z + w))
    b._add(mat, P, [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(rows) for k in range(n)], True)


def cairn(b, x, y, h, seed):
    """Stones piled up by people passing by, every one a wish."""
    r = random.Random(seed)
    z, w = g(x, y), 0.50 * h
    while w > 0.07 * h:
        n = max(1, round(w / (0.19 * h) * 2.2))
        t = h * r.uniform(0.085, 0.12)
        for k in range(n):
            a = 2 * math.pi * k / n + r.uniform(-0.3, 0.3)
            q = max(0.0, w - 0.13 * h) if n > 1 else 0
            boulder(b, x + q * math.cos(a), y + q * math.sin(a), z + t * 0.5, 0.15 * h * r.uniform(0.85, 1.25), 0.42, r.randint(0, 9999), r.uniform(1.0, 1.35), r.choice(["granite", "granite", "stone2"]), a)
        z += t * 0.86
        w *= r.uniform(0.84, 0.92)
    for k in range(3):
        boulder(b, x, y, z + 0.04 * h, 0.075 * h * (1 - 0.2 * k), 0.6, seed + k)
        z += 0.075 * h * (1 - 0.15 * k)


def signpost(b, mats, x, y):
    """Arrows of wood in Korean and in Latin letters."""
    with b.push(x, -y, 0, 0):
        b.cyl("post", 0, 0, -0.2, 2.42, 0.075, 0.070, 10)
        b.cyl("post", 0, 0, 2.42, 2.50, 0.085, 0.02, 10)
        for z, way, text, turn in ((2.04, 1, "백운대 Baegundae 1.2 km", -6), (1.70, -1, "북한산성 Fortress 0.4 km", 7), (1.36, 1, "서울 Seoul 5.8 km", -3)):
            with b.push(0, 0.08, z, turn):
                L = 1.02
                b.extrude("board", [(-L, 0), (L * 0.88, 0), (L, 0.13), (L * 0.88, 0.26), (-L, 0.26)] if way > 0 else [(-L * 0.88, 0), (L, 0), (L, 0.26), (-L * 0.88, 0.26), (-L, 0.13)], -0.02, 0.025)
                cu = bpy.data.curves.new("text", "FONT")
                cu.body, cu.size, cu.align_x, cu.extrude = text, 0.155, "CENTER", 0.002
                cu.materials.append(mats["letters"])
                o = bpy.data.objects.new("text", cu)
                o.matrix_world = b.m @ Matrix.Translation((-0.03 * way, -0.030, 0.082)) @ Matrix.Rotation(math.radians(90), 4, "X")
                bpy.context.scene.collection.objects.link(o)


def railing(b, lit):
    """Posts with two ropes along the edge; in the evening lanterns hang on them."""
    r = random.Random(4)
    X = [-3.3 + 1.62 * i for i in range(16)]
    spots, last = [], None
    for i, x in enumerate(X):
        y = 11.35 + 0.10 * math.sin(x * 0.9)
        b.cyl("post", x, -y, -0.3, 1.04, 0.058, 0.052, 9)
        b.cyl("post", x, -y, 1.04, 1.09, 0.066, 0.03, 9)
        if last:
            for z in (0.52, 0.94):
                n, c = 6, None
                sag = r.uniform(0.04, 0.10)
                for k in range(n + 1):
                    t = k / n
                    p = (last[0] + (x - last[0]) * t, -(last[1] + (y - last[1]) * t) + 0.06, z - sag * 4 * t * (1 - t))
                    if c:
                        b.bar("rope", c, p, 0.036)
                    c = p
            if lit:
                m = ((x + last[0]) / 2, (y + last[1]) / 2 - 0.06)
                lotus_lamp(b, m[0], m[1], 0.62, 1.15, LAMP_COLOURS[i % 6], lit)
                spots.append((m[0], m[1], 0.62, LAMP_COLOURS[i % 6]))
        last = (x, y)
    return spots


def rocks(b):
    r = random.Random(15)
    for px, y, s, flat, wide, seed in ((420, 13.9, 0.8, 0.8, 1.2, 1), (700, 12.9, 0.75, 0.7, 1.4, 2), (1990, 12.9, 1.35, 0.72, 1.15, 3), (2240, 12.3, 1.2, 0.7, 1.2, 4),                                        (2480, 11.6, 1.5, 0.8, 1.2, 6), (-310, 12.2, 1.5, 0.75, 1.3, 7), (-60, 13.4, 0.9, 0.7, 1.3, 8), (1545, 12.35, 0.55, 0.6, 1.5, 9), (1010, 12.5, 0.62, 0.6, 1.7, 10), (1235, 12.6, 0.5, 0.6, 1.5, 11)):
        x = at(px, y)
        boulder(b, x, y, min(0.0, g(x, y)) + s * flat * 0.30, s, flat, seed, wide, turn=r.uniform(-0.3, 0.3))
    boulder(b, *BAND, g(*BAND) + 0.02, 2.0, 0.17, 20, 1.45)                       # the musicians sit here
    for i in range(60):                                                         # stones on the slope and at the edge of the path
        y = r.uniform(11.6, 15.0)
        x = at(r.uniform(-300, 2500), y)
        if abs(x - PATH[1][0]) < 1.3:
            continue
        boulder(b, x, y, g(x, y), r.choice([0.12, 0.16, 0.2, 0.3]), 0.65, 100 + i, r.uniform(1, 1.5), turn=r.uniform(0, 3))
    for i in range(5):                                                          # steps up to the pavilion and the gate
        y = 11.9 + 0.62 * i
        x = float(np.interp(y, *PATH))
        for k in range(3):
            w = r.uniform(0.62, 0.78)
            u = x - 1.05 + k * 0.72
            with b.push(u + w / 2, -y, 0, r.uniform(-3, 3)):
                b.box(r.choice(["kerb", "granite"]), -w / 2, w / 2 - 0.02, -0.75, r.uniform(-0.02, 0.03), -0.3, 0.115 * (i + 1) + r.uniform(-0.012, 0.012))


def life(b, mats, time):
    lit = time != "morning"
    r = random.Random(23)
    spots = railing(b, lit)
    x, y = BAND
    z = g(x, y) + 0.34
    with b.push(x, -y, z, look_at_viewer(x, y)):
        b.box("mat", -2.45, 2.45, -0.75, 0.85, -0.02, 0.02)
        b.box("mat2", -2.52, 2.52, -0.82, 0.92, -0.03, 0.0)
    for i, (plays, woman) in enumerate((("buk", False), ("gayageum", True), ("janggu", False), ("haegeum", True), ("daegeum", False))):
        u = -1.95 + 0.98 * i
        musician(b, x + u, y + 0.12 * abs(i - 2), z + 0.02, look_at_viewer(x, y) + r.uniform(-10, 10) - u * 5, r, plays, woman)
    night = time == "night"
    for px, d, n in ((-270, 10.6, 2), (35, 10.9, 2), (655, 10.9, 1), (1448, 10.9, 1), (715, 10.5, 1), (2125, 10.3, 3), (2290, 10.9, 2), (2450, 10.2, 2)):
        for k in range(n):
            x, y = at(px, d) + (k - (n - 1) / 2) * r.uniform(0.62, 0.95), d + r.uniform(-0.45, 0.35)
            hiker(b, x, y, look_at_viewer(x, y) + r.uniform(-38, 38), r, 0.0, lamp=night and r.random() < 0.5)
    for px, d, turn in ((1172, 11.0, 168), (1228, 11.02, 196)):                   # two are looking at the summits
        hiker(b, at(px, d), d, turn, r, 0.0)
    for px, d, z in ((1925, 12.0, 0.80), (2030, 11.95, 0.84)):                    # having a rest on the rocks
        hiker(b, at(px, d), d, look_at_viewer(at(px, d), d), r, z, sits=True)
    for d in (16.5, 24.0, 25.2, 37.0, 52.0, 53.5, 70.0):                          # on the way up to the gate
        x = float(np.interp(d, *PATH)) + r.uniform(-0.4, 0.4)
        hiker(b, x, d, r.choice([170, 195, 10, -15]), r, lamp=night)
    px, py = PAVILION
    for u, v in ((-0.9, -0.2), (1.1, 0.3)):
        hiker(b, px + u, py - v, look_at_viewer(px, py) + 18, r, g(px, py) + 1.0, sits=True)
    for px, d, h, seed in ((1318, 10.75, 1.35, 1), (1374, 10.95, 0.72, 2), (560, 15.6, 1.0, 3)):
        cairn(b, at(px, d), d, h, seed)
    signpost(b, mats, at(815, 10.9), 10.9)
    eaves = pavilion(b, lit)
    gate(b)
    fortress_wall(b, WALL_LEFT)
    fortress_wall(b, WALL_RIGHT)
    fortress_wall(b, WALL_FAR, 4.2, 4.4)
    if lit:
        pole = (at(560, 12.4), 12.4, 4.3)
        b.cyl("post", pole[0], -pole[1], 0, 4.4, 0.06, 0.045, 8)
        spots += lamp_string(b, tuple(eaves[1]), pole, 0.55, 0.95, lit)
        spots += lamp_string(b, tuple(eaves[0]), tuple(eaves[1]), 0.10, 1.0, lit, 2)
        for i, d in enumerate(np.arange(15.5, 82, 3.9)):                         # both sides of the path, all the way up
            for s in (-1, 1):
                x = float(np.interp(d, *PATH)) + s * 1.35
                z = g(x, d)
                b.bar("post", (x, -d, z), (x, -d, z + 1.1), 0.05)
                lotus_lamp(b, x, d, z + 0.95, 1.25 + d * 0.012, LAMP_COLOURS[(i * 2 + (s > 0)) % 6], lit)
                spots.append((x, d, z + 0.95, LAMP_COLOURS[(i * 2 + (s > 0)) % 6]))
    # flag on the highest summit
    x, y = at(1024, 431), 431.0
    top = max(g(x + u, y) for u in np.linspace(-6, 6, 13)) - 0.5
    b.bar("steel", (x, -y, top), (x, -y, top + 9), 0.35)
    b._add("flag", [(x, -y, top + 9), (x, -y, top + 5.4), (x + 5.4, -y, top + 5.0), (x + 5.6, -y, top + 8.5)], [(0, 1, 2, 3), (3, 2, 1, 0)])
    b.ball("flag_red", x + 2.8, -y + 0.1, top + 7.1, 0.85, 1, 10, True)
    b.ball("flag_blue", x + 2.8, -y + 0.05, top + 6.9, 0.85, 1, 10)
    return spots


# ---------------------------------------------------------------------------
# trees
# ---------------------------------------------------------------------------
def red_pine(b, mats, x, y, z, height, way, seed, pads=9, leaf=0.085, count=2600):
    """Korean red pine: a winding trunk, orange-red towards the top, a crown of flat clouds."""
    r = random.Random(seed)
    n = 12
    pts = [Vector((x, y, z))]
    for i in range(1, n + 1):
        t = i / n
        pts.append(Vector((x + way * height * (0.50 * t ** 1.3 + 0.075 * math.sin(t * 7.5)), y + 0.03 * height * math.sin(t * 5), z + height * 0.90 * t)))
    w = lambda t: height * 0.036 * (1 - 0.72 * t) + 0.01
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        limb(b, "bark" if i < 3 else "redbark", p, q, w(i / n), w((i + 1) / n), 12)
        b.ball("bark" if i < 3 else "redbark", q.x, -q.y, q.z, w((i + 1) / n), 1.0, 12)
    clouds_ = [(pts[-1] + Vector((0, 0, 0.03 * height)), 0.17 * height)]
    for i in range(pads):
        t = 0.50 + 0.46 * i / max(1, pads - 1)
        p = pts[0].lerp(pts[-1], 0)
        k = t * n
        p = pts[int(k)].lerp(pts[min(n, int(k) + 1)], k - int(k))
        a = i * 2.4 + r.uniform(-0.4, 0.4)
        reach = height * (0.40 - 0.24 * (t - 0.5) / 0.46) * r.uniform(0.75, 1.1)
        m = p + Vector((math.cos(a) * reach * 0.55, math.sin(a) * reach * 0.4, height * r.uniform(-0.01, 0.03)))
        c = p + Vector((math.cos(a) * reach, math.sin(a) * reach * 0.75, height * r.uniform(0.02, 0.06)))
        limb(b, "redbark", p, m, w(t) * 0.62, w(t) * 0.42)
        limb(b, "redbark", m, c, w(t) * 0.42, w(t) * 0.20)
        clouds_.append((c, height * r.uniform(0.11, 0.155)))
        if r.random() < 0.7:
            clouds_.append((m + Vector((r.uniform(-0.4, 0.4), r.uniform(-0.3, 0.3), 0.045 * height)), height * r.uniform(0.07, 0.10)))
    for i, (c, s) in enumerate(clouds_):
        lumps = [(r.uniform(-0.8, 0.8), r.uniform(-0.6, 0.6), r.uniform(-0.25, 0.45), r.uniform(0.32, 0.62)) for _ in range(9)]
        for lx, ly, lz, q in lumps:
            b.ball("core", c.x + lx * s, -(c.y + ly * s), c.z + lz * s * 0.4, q * s * 0.62, 0.42, 9)

        def shape(q):
            lx, ly, lz, k = q.choice(lumps)
            p = Vector((q.gauss(0, 1), q.gauss(0, 1), abs(q.gauss(0, 1)) - 0.25)).normalized() * k * q.uniform(0.75, 1.08)
            return (c.x + (lx + p.x) * s, c.y + (ly + p.y) * s, c.z + (lz + p.z) * s * 0.55), (p.x * 0.5, p.y * 0.5, 1.0)
        put(leaves("pine%d_%d" % (seed, i), mats["needle" if i % 3 else "needle2"], int(count * (s / (0.13 * height)) ** 1.5), leaf, shape, seed * 31 + i), 0, 0)


def crown_shape(seed):
    r = random.Random(seed)
    lumps = [(r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(-0.35, 0.65), r.uniform(0.42, 0.72)) for _ in range(9)]

    def crown(q):
        lx, ly, lz, s = q.choice(lumps)
        p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized() * s * q.uniform(0.7, 1.05)
        return (lx + p.x, ly + p.y, 1.55 + lz + p.z * 0.85), tuple(p)
    return crown


def pine_shape(seed):
    r = random.Random(seed)
    pads = [(r.uniform(-0.62, 0.62) * (1.2 - t), r.uniform(-0.62, 0.62) * (1.2 - t), 1.2 + 2.0 * t, r.uniform(0.42, 0.62) * (1.15 - 0.5 * t)) for t in [i / 8 for i in range(9)]]

    def pine(q):
        lx, ly, lz, s = q.choice(pads)
        p = Vector((q.gauss(0, 1), q.gauss(0, 1), abs(q.gauss(0, 1)) - 0.2)).normalized() * s * q.uniform(0.6, 1.05)
        return (lx + p.x, ly + p.y, lz + p.z * 0.45), (p.x * 0.4, p.y * 0.4, 1.0)
    return pine


AUTUMN = ("maple1", "maple2", "gold", "maple3", "rust", "leaf", "maple2", "gold")


def woods(mats):
    """Maples, oaks and pines: single ones near the path, whole woods below the summits."""
    r = np.random.default_rng(6)

    def kinds(tag, count, size, pines):
        a = [leaves("%s%d" % (tag, i), mats[m], count, size * (1.0 if count > 400 else 1.1), crown_shape(200 + i), 210 + i) for i, m in enumerate(AUTUMN)]
        c = [leaves("%spine%d" % (tag, i), mats["needle" if i % 2 else "needle2"], int(count * 1.1), size * 0.95, pine_shape(230 + i), 240 + i) for i in range(4)]
        return a, c, pines

    wall = [Vector(p) for p in WALL_LEFT + [GATE] + WALL_RIGHT]
    trunks = Builder()

    def scatter(kind, n, y0, y1, px0, px1, s0, s1, allowed, power=1.0):
        crowns, pines, share = kind
        Y = y0 + (y1 - y0) * r.random(n) ** power
        PX = r.uniform(px0, px1, n)
        X = at(PX, Y)
        Z = land(X[None], Y[None])[0]
        W = forest(X[None], Y[None], Z[None])[0]
        for x, y, z, w, px in zip(X, Y, Z, W, PX):
            s = r.uniform(s0, s1)
            pine = r.random() < share
            top = 660 - (z + (3.4 if pine else 2.75) * s - 1.2) * 1100 / y
            if r.random() > w or not allowed(x, y, px, top):
                continue
            put((pines if pine else crowns)[r.integers(0, len(pines if pine else crowns))], x, y, z - 0.3, s, r.uniform(0, 6.3), r.uniform(0.9, 1.15))
            if y < 60:
                trunks.cyl("redbark" if pine else "bark", x, -y, z - 0.5, z + 1.7 * s, 0.085 * s, 0.05 * s, 7)

    def near(x, y, px, top):
        """Keep the view open: path and gate, pavilion, the foot of the summits, the city."""
        if px < 760:
            return top > (745 if y < 23 else 700)
        return top > (668 if px < 1480 else 742 if px < 2150 else 640) and top < 800

    def middle(x, y, px, top):
        if 530 < px < 745 and y < 90:
            return False
        p = Vector((x, y))
        for a, c in zip(wall, wall[1:]):
            d = c - a
            t = max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
            q = a + d * t
            if (p - q).length < (5.5 if y < q.y else 3.5):
                return False
        return top > (290 if y > 95 or y > 78 and px < 430 else 430 if px < 300 else 590 if px < 530 else 560)

    scatter(kinds("near", 3000, 0.085, 0.25), 1500, 12.6, 30, -400, 2600, 1.3, 2.2, near)
    scatter(kinds("mid", 700, 0.16, 0.30), 3200, 26, 200, -420, 900, 1.5, 2.6, middle, 0.8)
    scatter(kinds("far", 130, 0.34, 0.36), 9500, 205, 452, 330, 1760, 1.8, 3.3, lambda x, y, px, top: True)
    scatter(kinds("ledge", 130, 0.34, 0.42), 9000, 330, 432, 520, 1500, 1.5, 2.9, lambda x, y, px, top: top > 190)
    trunks.finish(mats, "trunks_")

    # big ones close by
    b = Builder()
    x = at(1985, 12.7)
    red_pine(b, mats, x, 12.7, 0.75, 7.0, -0.62, 41, 11, 0.075, 4200)
    for px, y, h, way, seed in ((452, 31.0, 6.2, 0.35, 43), (-130, 27.0, 8.0, 0.5, 44), (2330, 14.5, 7.5, -0.4, 45)):
        red_pine(b, mats, at(px, y), y, g(at(px, y), y) - 0.2, h, way, seed, 7, 0.085 if y < 20 else 0.12, 1500)
    b.finish(mats, "pines_")
    big_tree("left", mats, ("maple1", "maple1", "maple2"), at(-262, 12.7), 12.7, (0.16, 0.0), 7.6, 4, 30000, 0.085, 0.50)
    big_tree("gold", mats, ("gold", "gold", "maple3"), at(330, 34), 34.0, (-0.2, 0.0), 5.6, 9, 13000, 0.13, 0.62)
    big_tree("glow", mats, ("maple1", "maple2"), at(842, 24.5), 24.5, (0.1, 0.0), 9.3, 12, 15000, 0.13, 0.70)


def undergrowth(mats):
    """Dry grass and fallen leaves."""
    r = random.Random(31)
    madagaskar.mats_.update(mats)
    tufts = [madagaskar.blades("tuft%d" % i, m, 70, 0.30, 0.16, 300 + i) for i, m in enumerate(("grass", "grass2", "grass"))]
    for _ in range(330):
        y = r.uniform(11.35, 15.5)
        x = at(r.uniform(-400, 2600), y)
        if abs(x - float(np.interp(y, *PATH))) < 1.35 or math.hypot((x - BAND[0]) / 3.0, (y - BAND[1]) / 1.7) < 1:
            continue
        put(r.choice(tufts), x, y, g(x, y) - 0.03, r.uniform(0.7, 1.5), r.uniform(0, 6))

    def lying(q):
        return (q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(0.0, 0.012)), (0, 0, 3)
    strewn = [leaves("strewn%d" % i, mats[m], n, 0.034, lying, 320 + i) for i, (m, n) in enumerate((("maple1", 7), ("gold", 8), ("maple2", 6), ("rust", 9)))]
    for _ in range(190):
        y = 2.2 + 10.0 * r.random() ** 0.7
        put(r.choice(strewn), r.uniform(-13, 17), y, 0.012, r.uniform(0.5, 1.2), r.uniform(0, 6))
    for _ in range(260):                                                        # blown together at the edge
        y = r.uniform(10.9, 12.4)
        put(r.choice(strewn), at(r.uniform(-400, 2600), y), y, 0.02, r.uniform(0.3, 0.7), r.uniform(0, 6))


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def field(name, colour, tint, rough=0.35, size=0.3, soft=0.18, grain=False):
    """Second colour where the field of the mesh is 1; its border is frayed. grain: speckled and cracked like granite."""
    def extra(N, L, geo, col):
        a = N.new("ShaderNodeAttribute")
        a.attribute_name = name
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1 / size, 5.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        q = N.new("ShaderNodeMath")
        q.operation = "MULTIPLY_ADD"
        L.new(n.outputs["Fac"], q.inputs[0])
        q.inputs[1].default_value = rough * 2
        L.new(a.outputs["Fac"], q.inputs[2])
        edge = N.new("ShaderNodeValToRGB")
        edge.color_ramp.elements[0].position, edge.color_ramp.elements[1].position = (0.5 + rough - soft), min(1.0, 0.5 + rough + soft)
        L.new(q.outputs[0], edge.inputs["Fac"])
        c = N.new("ShaderNodeValToRGB")
        c.color_ramp.elements[0].position, c.color_ramp.elements[1].position = 0.32, 0.70
        c.color_ramp.elements[0].color, c.color_ramp.elements[1].color = (*colour, 1), (*tint, 1)
        L.new(n.outputs["Fac"], c.inputs["Fac"])
        own = c.outputs["Color"]
        if grain:
            own = both(patches(0.035, (0.80, 0.79, 0.80), (1.16, 1.14, 1.12), 3.0), patches(0.9, (0.78, 0.76, 0.73), (1.10, 1.09, 1.07), 6.0), cracks(1.5, 0.009, 0.50))(N, L, geo, own)
        m = N.new("ShaderNodeMixRGB")
        L.new(edge.outputs["Color"], m.inputs[0])
        L.new(col, m.inputs[1])
        L.new(own, m.inputs[2])
        return m.outputs[0]
    return extra


def cracks(size, width, dark, stretch=(1, 1, 1)):
    """Joints in the rock."""
    def extra(N, L, geo, col):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = tuple(c / size for c in stretch)
        warp = N.new("ShaderNodeTexNoise")
        warp.inputs["Scale"].default_value, warp.inputs["Detail"].default_value = 1.6 / size, 4.0
        L.new(geo.outputs["Position"], warp.inputs["Vector"])
        add = N.new("ShaderNodeMixRGB")
        add.blend_type, add.inputs[0].default_value = "ADD", 0.9
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        L.new(mp.outputs["Vector"], add.inputs[1])
        L.new(warp.outputs["Color"], add.inputs[2])
        v = N.new("ShaderNodeTexVoronoi")
        v.feature = "DISTANCE_TO_EDGE"
        v.inputs["Scale"].default_value = 1.0
        L.new(add.outputs[0], v.inputs["Vector"])
        k = N.new("ShaderNodeValToRGB")
        k.color_ramp.elements[0].position, k.color_ramp.elements[1].position = width * 0.3, width
        k.color_ramp.elements[0].color, k.color_ramp.elements[1].color = (dark, dark, dark, 1), (1, 1, 1, 1)
        L.new(v.outputs["Distance"], k.inputs["Fac"])
        m = N.new("ShaderNodeMixRGB")
        m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, m.inputs[1])
        L.new(k.outputs["Color"], m.inputs[2])
        return m.outputs[0]
    return extra


def pebbles(N, L, geo, col):
    """Small stones trodden into the sand, each with its own shade."""
    for size, share, seed in ((0.085, 0.07, 0.0), (0.040, 0.15, 7.0), (0.020, 0.20, 3.0)):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / size, 1 / size, 1 / size)
        mp.inputs["Location"].default_value = (seed, seed, seed)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        v = N.new("ShaderNodeTexVoronoi")
        v.voronoi_dimensions = "2D"
        v.inputs["Scale"].default_value = 1.0
        bend = N.new("ShaderNodeTexNoise")                                       # no two alike, no circles
        bend.inputs["Scale"].default_value, bend.inputs["Detail"].default_value = 1.9, 2.0
        L.new(mp.outputs["Vector"], bend.inputs["Vector"])
        add = N.new("ShaderNodeMixRGB")
        add.blend_type, add.inputs[0].default_value = "ADD", 0.75
        L.new(mp.outputs["Vector"], add.inputs[1])
        L.new(bend.outputs["Color"], add.inputs[2])
        L.new(add.outputs[0], v.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateColor")
        L.new(v.outputs["Color"], sep.inputs[0])
        here = N.new("ShaderNodeMath")                                           # only in some cells lies a stone
        here.operation = "LESS_THAN"
        L.new(sep.outputs[0], here.inputs[0])
        here.inputs[1].default_value = share
        near = N.new("ShaderNodeMath")
        near.operation = "LESS_THAN"
        L.new(v.outputs["Distance"], near.inputs[0])
        near.inputs[1].default_value = 0.30
        both_ = N.new("ShaderNodeMath")
        both_.operation = "MULTIPLY"
        L.new(here.outputs[0], both_.inputs[0])
        L.new(near.outputs[0], both_.inputs[1])
        tone = N.new("ShaderNodeValToRGB")
        tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = (0.30, 0.235, 0.17, 1), (0.66, 0.56, 0.44, 1)
        L.new(sep.outputs[1], tone.inputs["Fac"])
        m = N.new("ShaderNodeMixRGB")
        L.new(both_.outputs[0], m.inputs[0])
        L.new(col, m.inputs[1])
        L.new(tone.outputs["Color"], m.inputs[2])
        col = m.outputs[0]
    return col


AIR = {"morning": ((0.80, 0.80, 0.84), 1250), "evening": ((0.78, 0.40, 0.34), 1150), "night": ((0.040, 0.055, 0.145), 1100)}


def materials(time):
    night, lit = time == "night", time != "morning"
    M = Materials(*AIR[time])
    speck = both(patches(0.05, (0.84, 0.84, 0.86), (1.12, 1.10, 1.08), 3.0), patches(1.5, (0.74, 0.72, 0.70), (1.14, 1.12, 1.08), 5.0))
    M.make("granite", (0.50, 0.455, 0.40), vary=0.16, scale=0.9, bump=0.12, extra=both(speck, cracks(2.3, 0.014, 0.45)))
    M.make("stone2", (0.40, 0.375, 0.35), vary=0.2, scale=1.4, extra=speck)
    M.make("kerb", (0.54, 0.50, 0.45), vary=0.12, scale=1.2, extra=speck)
    M.make("trail", (0.50, 0.365, 0.225), vary=0.22, scale=1.1, bump=0.15,
           extra=both(patches(0.10, (0.80, 0.78, 0.76), (1.16, 1.15, 1.14), 4.0), patches(3.2, (0.80, 0.78, 0.75), (1.12, 1.10, 1.08), 5.0),
                      pebbles, field("rock", (0.47, 0.405, 0.33), (0.64, 0.56, 0.46), 0.30, 0.42, 0.035, True)))
    M.make("floor", (0.22, 0.125, 0.055), vary=0.35, scale=0.6, extra=both(patches(0.5, (0.65, 0.62, 0.55), (1.5, 1.2, 0.9), 5.0), field("rock", (0.38, 0.29, 0.19), (0.50, 0.40, 0.28), 0.30, 0.5, 0.15)))
    stains = both(patches(11.0, (0.46, 0.45, 0.46), (1.18, 1.14, 1.08), 6.0, (1, 1, 0.09), 0.36, 0.60), patches(60.0, (0.72, 0.70, 0.70), (1.14, 1.10, 1.05), 4.0), cracks(26.0, 0.035, 0.50, (1, 1, 0.36)))
    M.make("mountain", (0.455, 0.395, 0.33), vary=0.10, scale=0.05, extra=both(stains, field("wood", (0.085, 0.10, 0.035), (0.30, 0.13, 0.035), 0.22, 7.0, 0.14)))
    M.make("range0", (0.13, 0.13, 0.055), vary=0.35, scale=0.03, extra=patches(25.0, (0.6, 0.7, 0.6), (1.8, 1.2, 0.8), 5.0))
    M.make("range", (0.17, 0.16, 0.12), vary=0.3, scale=0.012, extra=patches(70.0, (0.7, 0.75, 0.75), (1.6, 1.3, 1.1), 6.0))
    M.make("plain", (0.30, 0.30, 0.27) if not night else (0.06, 0.06, 0.07), vary=0.3, scale=0.02, extra=patches(40.0, (0.5, 0.62, 0.45), (1.3, 1.25, 1.2), 5.0))
    M.make("river", (0.20, 0.30, 0.38) if not night else (0.03, 0.04, 0.08), rough=0.16, vary=0.05)
    M.make("ashlar", (0.50, 0.455, 0.395), vary=0.12, scale=0.4, streaks=0.2, extra=fitted(1.25, 1.5, 0.06, (0.19, 0.165, 0.14), 0.5, 0.20))
    M.make("block", (0.56, 0.52, 0.46), vary=0.16, scale=0.7, streaks=0.15)
    M.make("mortar", (0.66, 0.64, 0.60), vary=0.1, scale=2.0)
    M.make("tile", (0.085, 0.092, 0.105), rough=0.65, vary=0.2, scale=1.5)
    M.make("tile2", (0.155, 0.165, 0.185), rough=0.6, vary=0.25, scale=2.5)
    M.make("danch", (0.035, 0.235, 0.175), rough=0.6, vary=0.10, scale=2.0)
    M.make("danch_red", (0.42, 0.060, 0.030), rough=0.5, vary=0.12, scale=2.0)
    M.make("danch_blue", (0.045, 0.13, 0.42), rough=0.55, vary=0.08)
    M.make("danch_gold", (0.82, 0.47, 0.07), rough=0.5, vary=0.08)
    M.make("danch_white", (0.84, 0.80, 0.72), rough=0.6, vary=0.05)
    M.make("plank", (0.30, 0.155, 0.065), rough=0.5, vary=0.2, scale=3.0)
    M.make("door", (0.16, 0.055, 0.030), vary=0.2, scale=3.0)
    M.make("post", (0.20, 0.125, 0.070), rough=0.7, vary=0.25, scale=3.0)
    M.make("board", (0.26, 0.135, 0.055), rough=0.6, vary=0.18, scale=4.0)
    M.make("letters", (0.92, 0.90, 0.82), rough=0.5, vary=0.02, emit=(0.92, 0.90, 0.82) if night else None, power=0.25)
    M.make("rope", (0.62, 0.54, 0.40), vary=0.15, scale=8.0)
    M.make("steel", (0.55, 0.56, 0.58), rough=0.4)
    M.make("black", (0.025, 0.025, 0.028), rough=0.5, vary=0.1)
    M.make("gat", (0.018, 0.018, 0.020), rough=0.4)
    M.make("mat", (0.62, 0.50, 0.27), vary=0.15, scale=6.0)
    M.make("mat2", (0.35, 0.05, 0.06), vary=0.1)
    M.make("lacquer", (0.42, 0.045, 0.030), rough=0.35, vary=0.1, scale=3.0)
    M.make("hide", (0.82, 0.75, 0.60), vary=0.06, scale=4.0)
    M.make("wood", (0.36, 0.18, 0.075), rough=0.4, vary=0.2, scale=5.0)
    M.make("bamboo", (0.60, 0.42, 0.16), rough=0.45, vary=0.15, scale=6.0)
    M.make("headlamp", (1, 1, 0.9), emit=(1.0, 0.95, 0.82), power=14.0)
    M.make("flag", (0.90, 0.90, 0.90), vary=0.02, emit=(0.9, 0.9, 0.9), power=0.25 if not night else 0.05)
    M.make("flag_red", (0.72, 0.03, 0.05), vary=0.02)
    M.make("flag_blue", (0.02, 0.08, 0.40), vary=0.02)
    M.reach *= 2.2
    for n, c in (("apt1", (0.72, 0.71, 0.68)), ("apt2", (0.62, 0.55, 0.46)), ("apt3", (0.50, 0.52, 0.55)), ("brick", (0.40, 0.20, 0.13)), ("glass", (0.20, 0.30, 0.40)), ("mast", (0.66, 0.67, 0.70)), ("window", (0.13, 0.17, 0.23))):
        M.make(n, c if not night else tuple(k * 0.55 for k in c), rough=0.3 if n in ("glass", "window") else 0.8, vary=0.08, scale=0.05)
    for n, c, p in (("lit1", (1.0, 0.72, 0.38), 1.9), ("lit2", (0.80, 0.90, 1.0), 1.5), ("lit3", (1.0, 0.50, 0.22), 1.8), ("street", (1.0, 0.58, 0.22), 10.0), ("tower_lamp", (0.45, 0.65, 1.0), 5.0)):
        M.make(n, c, emit=c, power=p)
    M.reach /= 2.2
    for n, c in GLOW.items():
        day = tuple(min(0.9, 0.10 + 0.72 * k) for k in c)
        M.make("lamp_" + n, day, emit=c, power=1.05 if night else 0.9)
        M.make("paper_" + n, day, vary=0.05, emit=c if lit else None, power=0.5 if night else 0.3)
    M.make("bark", (0.16, 0.115, 0.085), vary=0.35, scale=5.0, bump=0.4)
    M.make("redbark", (0.44, 0.185, 0.085), vary=0.30, scale=4.0, bump=0.3)
    M.make("core", (0.030, 0.050, 0.020), vary=0.2)
    for n, c in (("needle", (0.085, 0.175, 0.060)), ("needle2", (0.135, 0.235, 0.070)), ("maple1", (0.66, 0.045, 0.020)), ("maple2", (0.78, 0.22, 0.025)), ("maple3", (0.52, 0.10, 0.030)), ("gold", (0.84, 0.50, 0.050)), ("rust", (0.38, 0.17, 0.055)),
                 ("leaf", (0.20, 0.25, 0.055)), ("grass", (0.50, 0.37, 0.16)), ("grass2", (0.34, 0.32, 0.10))):
        M.make(n, c, rough=0.65, vary=0.40, scale=0.6)
        dojo.thin(M[n], 0.30)
    for n, c in (("skin1", (0.66, 0.43, 0.30)), ("skin2", (0.56, 0.35, 0.235)), ("skin3", (0.46, 0.27, 0.17)), ("hair1", (0.022, 0.018, 0.018)), ("hair2", (0.10, 0.052, 0.028)), ("hair3", (0.45, 0.44, 0.43)), ("lips", (0.42, 0.16, 0.13)), ("boot", (0.13, 0.085, 0.055)),
                 ("sock", (0.60, 0.58, 0.55)), ("pants1", (0.045, 0.050, 0.060)), ("pants2", (0.16, 0.16, 0.15)), ("pants3", (0.30, 0.25, 0.17)), ("cap1", (0.05, 0.07, 0.16)), ("cap2", (0.70, 0.67, 0.58)),
                 ("wear_red", (0.56, 0.05, 0.045)), ("wear_orange", (0.72, 0.23, 0.045)), ("wear_yellow", (0.72, 0.48, 0.08)), ("wear_teal", (0.04, 0.3, 0.31)), ("wear_blue", (0.05, 0.14, 0.42)), ("wear_violet", (0.22, 0.08, 0.32)),
                 ("wear_pink", (0.62, 0.13, 0.26)), ("wear_lime", (0.32, 0.42, 0.09)),
                 ("coat1", (0.82, 0.80, 0.74)), ("coat2", (0.42, 0.58, 0.66)), ("silk1", (0.84, 0.62, 0.12)), ("silk2", (0.66, 0.05, 0.10)), ("silk3", (0.82, 0.80, 0.76)), ("silk4", (0.05, 0.16, 0.46)), ("silk5", (0.84, 0.42, 0.52)),
                 ("silk6", (0.05, 0.36, 0.30)), ("collar", (0.90, 0.88, 0.84)), ("ribbon", (0.60, 0.04, 0.16))):
        M.make(n, c, vary=0.10, scale=3.0)
    return M


def lights(time, spots):
    if time == "morning":
        heaven((0.92, 0.84, 0.80), (0.44, 0.62, 1.0), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 4.7, (1.0, 0.83, 0.62), aim=(0.74, 0.56, 49.60))
        s.data.angle = math.radians(0.8)
        return
    if time == "evening":
        heaven((1.0, 0.50, 0.30), (0.30, 0.27, 0.60), 0.72)
        s = light("sun", "SUN", (0, 0, 50), 4.4, (1.0, 0.43, 0.17), aim=(-0.66, 0.70, 49.80))
        s.data.angle = math.radians(1.2)
    else:
        heaven((0.17, 0.20, 0.42), (0.05, 0.08, 0.26), 0.62)
        s = light("moon", "SUN", (0, 0, 50), 0.60, (0.52, 0.66, 1.0), aim=(0.70, 0.62, 49.45))
        s.data.angle = math.radians(1.5)
    k = 1.0 if time == "night" else 0.45
    for i, (x, y, z, colour) in enumerate(spots):                                # the lanterns colour what is near them
        if y < 40:
            light("lamp", "POINT", (x, y - 0.35, z), 16 * k, tuple(0.25 + 0.75 * c for c in GLOW[colour]), 0.2)
    gold = (1.0, 0.64, 0.32)
    x, y = PAVILION
    light("pavilion", "POINT", (x, y, g(x, y) + 2.9), 210 * k, gold, 0.3)
    light("eaves", "SPOT", (x + 2.2, y - 6.5, 0.4), 1500 * k, gold, 0.5, (x, y, 5.0), 80)
    x, y = GATE
    for u in (-5.5, 5.5):
        light("gate", "SPOT", (x + u, y - 13, 4.6), 13000 * k, gold, 0.6, (x + u * 0.4, y, 10), 75)
    light("arch", "POINT", (x, y + 1, g(x, y) + 2.6), 1300 * k, gold, 0.5)
    for line in (WALL_LEFT, WALL_RIGHT):                                         # the wall is lit from its foot
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            for t in (0.25, 0.75):
                x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                z = g(x + 1.5, y - 5.5)
                light("wall", "SPOT", (x + 1.5, y - 5.5, z + 0.8), 3000 * k, gold, 0.4, (x, y, g(x, y) + 3.0), 120)
    x, y = BAND
    light("band", "SPOT", (x + 1.0, y - 4.5, 4.5), 620 * k, (1.0, 0.76, 0.52), 0.6, (x, y, 0.7), 70)
    light("square", "SPOT", (0, 1.0, 11.5), 1900 * (1.0 if time == "night" else 0.6), (1.0, 0.80, 0.60), 2.2, (0, 8.5, 0), 112)


# mist in the valleys: distance, columns from, to, top, seed, density, size of the billows
MIST = {"morning": ((58, 620, 2700, 1.5, 4.0, 0.80, 26.0), (150, 560, 2700, 6.5, 2.0, 0.92, 55.0), (262, -420, 2700, 20, 9.0, 0.90, 75.0), (372, 300, 1800, 34, 13.0, 0.55, 80.0), (560, 1100, 2700, 11, 17.0, 0.95, 110.0),
                    (1020, 1100, 2700, 8, 23.0, 0.80, 190.0), (690, -420, 1000, 92, 29.0, 0.85, 150.0)),
        "evening": ((262, 300, 2700, 10, 9.0, 0.35, 75.0), (690, -420, 1000, 66, 29.0, 0.55, 150.0))}
MIST_TONES = {"morning": ((0.68, 0.72, 0.82), (1.0, 0.95, 0.90)), "evening": ((0.52, 0.27, 0.36), (1.0, 0.58, 0.40))}


def main():
    a = sys.argv[1:]
    time = a[0]
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    terrain(mats)
    b = Builder()
    rocks(b)
    spots = life(b, mats, time)
    city(b, time == "night")
    b.finish(mats, "b_")
    woods(mats)
    undergrowth(mats)
    if time in MIST:
        clouds(*MIST_TONES[time], MIST[time], PLAIN - 5)
    lights(time, spots)
    lamps = [[round(c) for c in canvas(Vector(s[:3]))] + [round(max(12.0, 520 / s[1]))] for s in spots if s[1] < 45]
    with open(os.path.join(REPO, "build", "stages", "bukhansan_%s_lamps.json" % time), "w") as f:
        json.dump(lamps, f)
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    bpy.context.scene.cycles.transparent_max_bounces = 16
    render("bukhansan_" + time + ("_part" if "--part" in opt else ""), opt, {"morning": 0.05, "evening": 0.35, "night": 0.85}[time])


if __name__ == "__main__":
    main()
