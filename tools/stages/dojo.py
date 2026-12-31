"""Stage "Dojo": own model of a wooden training hall that stands open towards a
garden with a pond, a bridge, stone lanterns and a pagoda on the hill. In
spring (morning, noon) the cherries are in blossom, in autumn (evening, night)
the maples are red and the paper lanterns are lit.

    /opt/bl/bin/python tools/stages/dojo.py morning|noon|evening|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/dojo_<time>.png (transparent sky); paint.py adds the sky and
the brushwork. Same eye point as in sevilla.py.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from machu_picchu import blend, fbm, peak, relief  # noqa: E402
from sevilla import at, light, render  # noqa: E402

BACK = 10.6                                             # row of posts between the hall and the garden
VERANDA = 12.2                                          # outer edge of the veranda
POSTS = (-15.6, -12.6, -9.6, -6.6, -4.2, 4.2, 6.6, 9.6, 12.6, 15.6, 18.6)
LINTEL, CEILING = 4.7, 6.2
WATER = -0.95
TOWER = 912                                             # canvas column of the pagoda
SPRING = ("morning", "noon")


# ---------------------------------------------------------------------------
# the hall
# ---------------------------------------------------------------------------
def hall(b):
    X0, X1 = -19.0, 22.0
    b._add("floor", [(X0, 5, 0), (X1, 5, 0), (X1, -BACK - 0.14, 0), (X0, -BACK - 0.14, 0)], [(0, 3, 2, 1)])
    b.box("veranda", X0, X1, -VERANDA, -BACK - 0.14, -0.30, -0.12)
    b.box("beam", X0, X1, -VERANDA - 0.02, -VERANDA + 0.10, -0.32, -0.10)
    # ceiling: boards between a grid of slats, a heavy beam over every post
    b.box("ceiling", X0, X1, -BACK, 5, CEILING, CEILING + 0.1)
    for k in range(13):
        b.box("slat", X0, X1, -BACK + 0.6 + k * 1.0, -BACK + 0.68 + k * 1.0, CEILING - 0.09, CEILING)
    for k in range(int((X1 - X0) / 1.2)):
        u = X0 + k * 1.2
        b.box("slat", u, u + 0.06, -BACK, 5, CEILING - 0.06, CEILING)
    for x in POSTS:
        b.box("beam", x - 0.16, x + 0.16, -BACK, 5, CEILING - 0.42, CEILING - 0.02)
        b.box("post", x - 0.14, x + 0.14, -BACK - 0.14, -BACK + 0.14, 0, CEILING)
        b.box("iron", x - 0.155, x + 0.155, -BACK - 0.155, -BACK + 0.155, 0, 0.16)
        b.cyl("brass", x, -BACK + 0.20, LINTEL + 0.10, LINTEL + 0.16, 0.05, n=8)
    # lintel, lattice above it, upper beam, a strip of plaster
    b.box("beam", X0, X1, -BACK - 0.12, -BACK + 0.12, LINTEL, LINTEL + 0.16)
    b.box("post", X0, X1, -BACK + 0.10, -BACK + 0.19, LINTEL + 0.03, LINTEL + 0.24)
    b.box("beam", X0, X1, -BACK - 0.10, -BACK + 0.10, 5.62, 5.80)
    b.box("plaster", X0, X1, -BACK - 0.05, -BACK + 0.05, 5.80, CEILING)
    for p, q in zip(POSTS, POSTS[1:]):
        n = round((q - p) / 0.21)
        for i in range(1, n):
            u = p + (q - p) * i / n
            b.box("slat", u - 0.026, u + 0.026, -BACK - 0.03, -BACK + 0.03, LINTEL + 0.16, 5.62)
        for z in (LINTEL + 0.38, 5.40):
            b.box("slat", p, q, -BACK - 0.035, -BACK + 0.035, z - 0.02, z + 0.02)
    b.box("post", X0, X1, -BACK - 0.13, -BACK + 0.13, -0.10, 0.03)              # sill with the grooves of the sliding doors
    # the roof reaches out over the veranda: boards on rafters
    out, z0, z1 = 14.1, 6.05, 5.42
    b._add("ceiling", [(X0, -BACK, z0), (X1, -BACK, z0), (X1, -out, z1), (X0, -out, z1)], [(0, 1, 2, 3), (3, 2, 1, 0)])
    for k in range(int((X1 - X0) / 0.42)):
        u = X0 + k * 0.42
        b.bar("post", (u, -BACK, z0 - 0.07), (u, -out, z1 - 0.07), 0.09)
    b.box("beam", X0, X1, -out - 0.05, -out + 0.05, z1 - 0.16, z1 + 0.06)
    # the hall is closed behind the viewer and at the sides
    b.box("plank", X0, X1, 5, 5.2, 0, CEILING)
    for u in (X0, X1):
        b.box("plank", u - 0.1, u + 0.1, -BACK, 5, 0, CEILING)


def shoji(b, u0, w, y, h=LINTEL, rows=9, cols=4):
    """Sliding door: boards at the foot, paper behind a grid."""
    v = -y
    b.box("slat", u0, u0 + 0.07, v - 0.02, v + 0.02, 0.03, h)
    b.box("slat", u0 + w - 0.07, u0 + w, v - 0.02, v + 0.02, 0.03, h)
    for z0, z1 in ((0.03, 0.15), (0.80, 0.90), (h - 0.09, h)):
        b.box("slat", u0 + 0.07, u0 + w - 0.07, v - 0.02, v + 0.02, z0, z1)       # between the uprights, faces in one place turn black
    b.box("plank", u0 + 0.05, u0 + w - 0.05, v - 0.012, v + 0.008, 0.13, 0.82)
    b._add("paper", [(u0 + 0.05, v - 0.01, 0.88), (u0 + w - 0.05, v - 0.01, 0.88), (u0 + w - 0.05, v - 0.01, h - 0.05), (u0 + 0.05, v - 0.01, h - 0.05)], [(0, 1, 2, 3)])
    for i in range(1, cols):
        u = u0 + w * i / cols
        b.box("slat", u - 0.011, u + 0.011, v - 0.01, v + 0.012, 0.88, h - 0.05)
    for i in range(1, rows):
        z = 0.88 + (h - 0.93) * i / rows
        b.box("slat", u0 + 0.05, u0 + w - 0.05, v - 0.01, v + 0.012, z - 0.011, z + 0.011)


def bays(b):
    """What stands between the posts: doors of paper, walls, in the middle nothing."""
    for p, q in ((-6.6, -4.2), (4.2, 6.6)):                                     # two doors each, slid aside behind one another
        w = (q - p - 0.28) / 2 + 0.04
        for k in range(2):
            shoji(b, p + 0.14 + 0.09 * k if p < 0 else q - 0.14 - w - 0.09 * k, w, BACK - 0.03 + 0.08 * k)
    for p, q in ((-15.6, -12.6), (12.6, 15.6), (-19, -15.6), (15.6, 18.6)):
        n = max(2, round((q - p) / 1.4))
        for k in range(n):
            shoji(b, p + (q - p) * k / n, (q - p) / n, BACK + 0.04 * (k % 2))
    for p, q in ((-9.6, -6.6), (6.6, 9.6), (-12.6, -9.6), (9.6, 12.6), (18.6, 22)):
        b.box("plaster", p, q, -BACK - 0.05, -BACK + 0.05, 1.15, LINTEL)
        b.box("plank", p, q, -BACK - 0.06, -BACK + 0.07, 0, 1.15)
        b.box("beam", p, q, -BACK - 0.06, -BACK + 0.11, 1.12, 1.24)
        b.box("beam", p, q, -BACK - 0.06, -BACK + 0.09, 3.55, 3.66)


def things(b, spring, lit):
    """Rack with staffs and wooden swords, scroll, drum, lamps."""
    # rack on the wall on the left
    v = -BACK + 0.16
    c = -7.95
    for u in (c - 1.0, c + 1.0):
        b.box("post", u - 0.06, u + 0.06, v - 0.06, v + 0.10, 1.35, 3.35)
    for k in range(6):
        z = 1.55 + k * 0.31
        for u in (c - 1.0, c + 1.0):
            b.box("beam", u - 0.05, u + 0.05, v + 0.08, v + 0.24, z - 0.08, z - 0.02)
        if k in (0, 1, 5):                                 # staffs
            b.bar("staff", (c - 1.25, v + 0.16, z + 0.02), (c + 1.25, v + 0.16, z + 0.02), 0.05)
        else:                                              # wooden swords, slightly bent, with a guard
            pts = [(-0.75 + 1.5 * i / 6, 0.07 * (1 - ((i - 3) / 3) ** 2)) for i in range(7)]
            for i, ((u0, a), (u1, e)) in enumerate(zip(pts, pts[1:])):
                b.bar("grip" if i == 0 else "bokken", (c + u0, v + 0.16, z + a), (c + u1, v + 0.16, z + e), 0.048)
            b.box("grip", c - 0.51, c - 0.48, v + 0.11, v + 0.21, z - 0.01, z + 0.11)
    # scroll with a circle drawn in one stroke
    c, v = 8.1, -BACK + 0.07
    b.box("silk", c - 0.62, c + 0.62, v, v + 0.03, 1.55, 3.95)
    b.box("sheet", c - 0.48, c + 0.48, v + 0.02, v + 0.04, 1.95, 3.60)
    for z in (1.55, 3.95):
        b.box("beam", c - 0.70, c + 0.70, v, v + 0.07, z - 0.04, z + 0.04)
    n, a0, a1 = 26, math.radians(70), math.radians(398)
    ring = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    for i, (a, e) in enumerate(zip(ring, ring[1:])):
        t = 0.105 * (1 - 0.75 * i / n)
        b.extrude("ink", [(0.31 * math.cos(a), 0.31 * math.sin(a)), ((0.31 - t) * math.cos(a), (0.31 - t) * math.sin(a)),
                          ((0.31 - t) * math.cos(e), (0.31 - t) * math.sin(e)), (0.31 * math.cos(e), 0.31 * math.sin(e))][::-1], v + 0.03, v + 0.05, c, 2.95)
    b.box("seal", c + 0.18, c + 0.28, v + 0.03, v + 0.05, 2.12, 2.24)
    # the great drum on its stand
    with b.push(5.35, -10.0, 0, -12):
        for s in (-1, 1):
            b.bar("lacquer", (s * 0.52, -0.30, 0.05), (-s * 0.10, -0.30, 0.95), 0.10)
            b.bar("lacquer", (s * 0.52, 0.30, 0.05), (-s * 0.10, 0.30, 0.95), 0.10)
            b.bar("lacquer", (s * 0.52, -0.42, 0.06), (s * 0.52, 0.42, 0.06), 0.11)
        for v0, v1, q in ((-0.45, -0.28, 0.53), (-0.28, 0.28, 0.58), (0.28, 0.45, 0.53)):
            b.extrude("drum", disc(q, 30), v0, v1, 0, 1.16)
        b.extrude("skin", disc(0.50, 30), 0.44, 0.465, 0, 1.16)
        for i in range(26):
            a = 2 * math.pi * i / 26
            b.ball("iron", 0.515 * math.cos(a), 0.45, 1.16 + 0.515 * math.sin(a), 0.022, 1, 6)
        for s in (-1, 1):
            b.bar("staff", (s * 0.20 - 0.12, 0.62, 0.05), (s * 0.20 + 0.14, 0.70, 0.05), 0.045)
    # hanging lamps in the hall, under the eaves in autumn
    for x in (-5.4, 5.4):
        paper_lantern(b, x, 9.6, 3.55, 1.0, lit, CEILING)
    if not spring:
        for x in (-3.1, -1.55, 1.55, 3.1):
            paper_lantern(b, x, 13.3, 4.30, 0.62, lit, 5.6)
    for x in (-3.72, 3.72):                                # standing lamps next to the opening
        with b.push(x, -10.15, 0, 8 if x < 0 else -8):
            for s in (-0.17, 0.17):
                for t in (-0.17, 0.17):
                    b.box("beam", s - 0.018, s + 0.018, t - 0.018, t + 0.018, 0, 0.86)
            for z in (0.12, 0.44, 0.82):
                b.box("beam", -0.185, 0.185, -0.185, 0.185, z, z + 0.025)
            b.box("glow" if lit else "sheet", -0.155, 0.155, -0.155, 0.155, 0.145, 0.82)


def paper_lantern(b, x, y, z, s, lit, hook):
    m = "glow" if lit else "lampion"
    n = 9
    ring = [0.17 + 0.13 * math.sin(math.pi * i / n) ** 0.7 for i in range(n + 1)]
    for i in range(n):
        z0 = z + (-0.38 + 0.76 * i / n) * s
        b.cyl(m, x, -y, z0, z0 + 0.76 / n * s, ring[i] * s, ring[i + 1] * s, 16)
        b.cyl("slat", x, -y, z0 - 0.004 * s, z0 + 0.006 * s, ring[i] * s * 1.012, n=16)
    for q in (-0.44, 0.38):
        b.cyl("lacquer", x, -y, z + q * s, z + (q + 0.06) * s, 0.175 * s, n=14)
    b.bar("iron", (x, -y, z + 0.44 * s), (x, -y, hook), 0.018)
    b.bar("seal", (x, -y, z - 0.44 * s), (x, -y, z - 0.68 * s), 0.035 * s)


def oval(b, mat, rings, cv, n=18):
    """Body made of oval rings (z, half width, half depth), closed at the top."""
    P = [(w * math.cos(2 * math.pi * k / n), cv + d * math.sin(2 * math.pi * k / n), z) for z, w, d in rings for k in range(n)]
    F = [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(len(rings) - 1) for k in range(n)]
    b._add(mat, P, F, True)


def student(b, x, y, turn, r):
    """Pupil kneeling at the edge of the floor, hands on the thighs."""
    h = r.uniform(0.92, 1.08)
    tone, hair = r.choice(["skin1", "skin2", "skin1", "skin3"]), r.choice(["hair1", "hair1", "hair2", "hair3"])
    belt = r.choice(["belt1", "belt2", "belt3", "belt4", "belt5", "belt6"])
    wide = r.uniform(0.92, 1.08)

    def arm(mat, p, q, r0, r1):
        limb(b, mat, (p[0], -p[1], p[2]), (q[0], -q[1], q[2]), r0, r1, 10)
        b.ball(mat, q[0], q[1], q[2], r1, 1, 8)

    with b.push(x, -y, 0, turn):
        for s in (-1, 1):                                                      # sitting on the heels, knees forward
            arm("gi", (s * 0.17, -0.28, 0.08), (s * 0.18, 0.30, 0.08), 0.075, 0.085)
            arm("gi", (s * 0.09, -0.14, 0.20 * h), (s * 0.18, 0.30, 0.125 * h), 0.115, 0.088)
        torso = [(0.12, 0.20, 0.16), (0.24, 0.195, 0.155), (0.33, 0.165, 0.125), (0.46, 0.175, 0.125), (0.60, 0.200, 0.130), (0.685, 0.195, 0.115), (0.735, 0.140, 0.090), (0.775, 0.065, 0.062)]
        torso = [(z * h, w * wide, d) for z, w, d in torso]
        oval(b, "gi", torso, -0.08)

        def front(u, z):                                                       # point on the chest
            w = np.interp(z, [t[0] for t in torso], [t[1] for t in torso])
            d = np.interp(z, [t[0] for t in torso], [t[2] for t in torso])
            return (u, -0.08 + d * math.sqrt(max(0.0, 1 - (u / w) ** 2)) + 0.004, z)

        for side, low in ((1, 0.335), (-1, 0.40)):                             # collar crossing over the chest
            pts = [(side * (0.062 - 0.095 * t), (0.765 - (0.765 - low) * t) * h) for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
            for p, q in zip(pts, pts[1:]):
                b.bar("gi2", front(*p), front(*q), 0.022)
        b._add(tone, [front(-0.040, 0.755 * h), front(0.040, 0.755 * h), front(0.004, 0.60 * h)], [(0, 1, 2), (2, 1, 0)])
        oval(b, belt, [(0.315 * h, 0.176 * wide, 0.136), (0.335 * h, 0.178 * wide, 0.138), (0.365 * h, 0.176 * wide, 0.137)], -0.08)
        b.ball(belt, 0, 0.065, 0.34 * h, 0.028, 0.9, 8)
        for q in (-0.07, 0.08):
            b.bar(belt, (0.0, 0.07, 0.335 * h), (q, 0.115, 0.225 * h), 0.030)
        for s in (-1, 1):
            b.ball("gi", s * 0.178 * wide, -0.08, 0.665 * h, 0.066, 1, 10)
            arm("gi", (s * 0.182 * wide, -0.08, 0.665 * h), (s * 0.245, -0.04, 0.42 * h), 0.064, 0.060)
            arm("gi", (s * 0.245, -0.04, 0.42 * h), (s * 0.195, 0.13, 0.285 * h), 0.060, 0.056)
            arm(tone, (s * 0.195, 0.13, 0.285 * h), (s * 0.165, 0.235, 0.228 * h), 0.030, 0.034)
        b.cyl(tone, 0, -0.075, 0.74 * h, 0.86 * h, 0.046, n=10)
        z = 0.925 * h
        b.ball(tone, 0, -0.055, z, 0.088, 1.26, 16)
        b.ball(tone, 0, -0.030, z - 0.045, 0.062, 1.0, 12)
        b.ball(hair, 0, -0.074, z + 0.030, 0.095, 1.12, 16)
        for s in (-1, 1):
            b.ball("hair1", s * 0.032, 0.026, z + 0.010, 0.0105, 1.1, 8)
            b.bar("hair1", (s * 0.018, 0.030, z + 0.034), (s * 0.048, 0.020, z + 0.036), 0.007)
            b.ball(tone, s * 0.089, -0.060, z, 0.018, 1.5, 8)
        b.ball(tone, 0, 0.036, z - 0.012, 0.011, 1.4, 8)
        k = r.random()
        if k < 0.30:                                                           # knot, plait or full hair
            b.ball(hair, 0, -0.12, z + 0.125, 0.045, 1, 10)
        elif k < 0.55:
            for s in (-1, 1):
                arm(hair, (s * 0.075, -0.08, z + 0.02), (s * 0.085, -0.075, z - 0.13), 0.030, 0.022)


def pupils(b):
    r = random.Random(5)
    for px in (-250, -170, -85, 10, 92, 178, 262, 345, 428, 1712, 1800, 1888, 1974, 2045, 2130, 2300, 2390, 2480):
        y = 9.75 + r.uniform(-0.08, 0.08)
        x = at(px, y)
        student(b, x, y, -math.degrees(math.atan2(x, y)) * 1.25 + r.uniform(-6, 6), r)


# ---------------------------------------------------------------------------
# the garden
# ---------------------------------------------------------------------------
def pond(X, Y):
    """> 0 inside the water."""
    return 1 - ((X - 1.0) / 14.5) ** 2 - ((Y - 26.3) / 8.4) ** 2 + 0.5 * (fbm(X, Y, 7.0, 2, 31) - 0.5)


def ground(X, Y):
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    z = -0.7 + 0.055 * np.maximum(0, Y - 36)
    for cx, cy, rx, ry, h in ((-15, 44, 13, 11, 3.6), (4, 49, 10, 11, 4.4), (21, 46, 13, 12, 4.8), (-32, 38, 15, 14, 4.0), (40, 40, 16, 14, 5.0)):
        z = z + h * np.exp(-((X - cx) / rx) ** 2 * 1.4 - ((Y - cy) / ry) ** 2 * 1.4)
    z = z + (fbm(X, Y, 5.0, 3, 33) - 0.5) * 0.7 * np.clip((Y - 30) / 12, 0.25, 1)
    p = np.clip(pond(X, Y) * 3.2 + 0.55, 0, 1)
    p = p * p * (3 - 2 * p)
    return z * (1 - p) + (WATER - 0.7) * p


def g(x, y):
    return float(ground(np.array([[x]]), np.array([[y]]))[0, 0])


def stone(b, x, y, z, s, flat=0.75, seed=0, mat="rock"):
    """Boulder: a ball with dents."""
    r = random.Random(seed)
    n, rows = 11, 6
    ph = [r.uniform(0, 6.3) for _ in range(5)]
    P, F = [], []
    for i in range(rows + 1):
        t = -math.pi / 2 + math.pi * i / rows
        for k in range(n):
            a = 2 * math.pi * k / n
            q = s * (1 + 0.16 * math.sin(2 * a + ph[0]) + 0.11 * math.sin(3 * a + 2 * t + ph[1]) + 0.10 * math.sin(4 * t + ph[2]) + r.uniform(-0.07, 0.07))
            P.append((x + q * math.cos(t) * math.cos(a), -(y + q * math.cos(t) * math.sin(a)), z + q * flat * math.sin(t)))
    for i in range(rows):
        F += [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for k in range(n)]
    b._add(mat, P, F)


def stone_lantern(b, x, y, s, lit):
    z = g(x, y) - 0.05
    with b.push(x, -y, z, 20):
        b.cyl("rock", 0, 0, 0, 0.16 * s, 0.38 * s, 0.34 * s, 6, smooth=False)
        b.cyl("rock", 0, 0, 0.16 * s, 1.02 * s, 0.14 * s, 0.125 * s, 12)
        b.cyl("rock", 0, 0, 1.02 * s, 1.16 * s, 0.17 * s, 0.31 * s, 6, smooth=False)
        for k in range(6):                                                     # chamber with six windows
            a = math.radians(60 * k)
            b.bar("rock", (0.22 * s * math.cos(a), 0.22 * s * math.sin(a), 1.16 * s), (0.22 * s * math.cos(a), 0.22 * s * math.sin(a), 1.50 * s), 0.07 * s)
        b.cyl("flame" if lit else "hollow", 0, 0, 1.17 * s, 1.49 * s, 0.16 * s, n=6, smooth=False)
        b.cyl("rock", 0, 0, 1.50 * s, 1.56 * s, 0.50 * s, 0.47 * s, 6, smooth=False)
        b.cyl("rock", 0, 0, 1.56 * s, 1.80 * s, 0.47 * s, 0.10 * s, 6, smooth=False)
        b.ball("rock", 0, 0, 1.87 * s, 0.09 * s, 1.35, 8)
    return x, y, z + 1.33 * s


def bridge(b, x0, x1, y, w, rise):
    """Arched wooden bridge painted red."""
    n = 16
    z = lambda t: WATER + 0.45 + rise * math.sin(math.pi * t)
    p = [(x0 + (x1 - x0) * i / n, z(i / n)) for i in range(n + 1)]
    for (u0, a), (u1, e) in zip(p, p[1:]):
        for v in (-w / 2, w / 2):
            b.bar("red", (u0, -y + v, a - 0.12), (u1, -y + v, e - 0.12), 0.24)
            b.bar("red", (u0, -y + v, a + 0.92), (u1, -y + v, e + 0.92), 0.11)
            b.bar("red", (u0, -y + v, a + 0.48), (u1, -y + v, e + 0.48), 0.07)
        b._add("veranda", [(u0, -y - w / 2, a), (u1, -y - w / 2, e), (u1, -y + w / 2, e), (u0, -y + w / 2, a)], [(0, 3, 2, 1), (0, 1, 2, 3)])
    for i in range(0, n + 1, 2):
        u, a = p[i]
        for v in (-w / 2, w / 2):
            b.box("red", u - 0.075, u + 0.075, -y + v - 0.075, -y + v + 0.075, a - 0.1, a + 1.08)
            if i % 4 == 0:
                b.cyl("iron", u, -y + v, a + 1.08, a + 1.13, 0.10, n=8)
                b.ball("iron", u, -y + v, a + 1.20, 0.09, 1.25, 8)
    for i in (4, 8, 12):
        u, a = p[i]
        for v in (-w / 2 + 0.1, w / 2 - 0.1):
            b.cyl("red", u, -y + v, WATER - 0.6, a - 0.1, 0.10, n=8)


def pagoda(b, x, y, z, s):
    """Tower of five floors, every one narrower than the one below."""
    with b.push(x, -y, z, 24):
        b.box("rock", -4.6 * s, 4.6 * s, -4.6 * s, 4.6 * s, -3, 0.9 * s)
        q = 0.9 * s
        for k in range(5):
            w = (3.1 - 0.34 * k) * s
            h = (2.7 - 0.12 * k) * s
            b.box("lath", -w, w, -w, w, q, q + h)
            for i in range(4):
                u = -w + 2 * w * i / 3
                for v in (-w, w):                                              # posts on all four sides
                    b.box("red", u - 0.13 * s, u + 0.13 * s, v - 0.08 * s, v + 0.08 * s, q, q + h)
                    b.box("red", v - 0.08 * s, v + 0.08 * s, u - 0.13 * s, u + 0.13 * s, q, q + h)
            b.box("hall", -0.6 * s, 0.6 * s, w - 0.05, w + 0.04, q + 0.25 * s, q + 0.75 * h)
            b.box("red", -w * 1.04, w * 1.04, -w * 1.04, w * 1.04, q, q + 0.28 * s)
            b.box("red", -w * 1.22, w * 1.22, -w * 1.22, w * 1.22, q + h * 0.98, q + h * 1.06)
            e = q + h * 1.02
            # curved roof with raised corners
            for r0, z0, r1, z1 in ((1.98, 0.0, 1.50, 0.42), (1.50, 0.42, 1.10, 1.0), (1.10, 1.0, 0.78, 1.75)):
                o = [(sx * w * c, sy * w * c) for c in (r0, r1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                m = [((o[i][0] + o[(i + 1) % 4 + i // 4 * 0][0]) / 2, (o[i][1] + o[(i + 1) % 4][1]) / 2) for i in range(4)]
                up = 0.45 * s * (r0 > 1.6)
                P = [(u, v, e + z0 * s + up) for u, v in o[:4]] + [(u, v, e + z1 * s) for u, v in o[4:]] + [(u, v, e + z0 * s) for u, v in m]
                b._add("tile", P, [f for i in range(4) for f in ((i, i + 8, i + 4), (i + 8, (i + 1) % 4, (i + 1) % 4 + 4), (i + 8, (i + 1) % 4 + 4, i + 4))]
                       + [(3, 11, 2, 10, 1, 9, 0, 8)[::-1]])
            q += h + 1.15 * s
        b.cyl("iron", 0, 0, q + 0.2 * s, q + 5.2 * s, 0.10 * s, 0.05 * s, 8)
        for k in range(6):
            b.cyl("brass", 0, 0, q + (1.0 + 0.55 * k) * s, q + (1.16 + 0.55 * k) * s, (0.50 - 0.05 * k) * s, n=12)


def limb(b, mat, p, q, r0, r1, n=8):
    """Round tapered branch between two points of the world."""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    s = d.orthogonal().normalized()
    t = d.cross(s)
    P = [c + (s * math.cos(a) + t * math.sin(a)) * w for c, w in ((p, r0), (q, r1)) for a in [2 * math.pi * i / n for i in range(n)]]
    b._add(mat, [(v.x, -v.y, v.z) for v in P], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], True)


def grow(b, r, p, d, length, width, depth, tips, flat=0.55, mat="bark"):
    """Branching crown; the ends of the twigs are collected in tips."""
    p, d = Vector(p), Vector(d).normalized()
    for _ in range(3):                                                         # a branch bends a little three times
        q = p + d * length / 3
        limb(b, mat, p, q, width, width * 0.86)
        p, width = q, width * 0.86
        d = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.6, 0.7))) * 0.22).normalized()
        if depth <= 2:
            tips.append(p.copy())
    if depth == 0:
        tips.append(p + d * 0.2)
        return
    a = r.uniform(0, 6.3)
    k = 3 if depth > 1 else 2
    for i in range(k):
        c = a + 2 * math.pi * i / k + r.uniform(-0.4, 0.4)
        side = Vector((math.cos(c), math.sin(c), r.uniform(-0.05, 0.35)))
        side.z *= flat
        grow(b, r, p, d * r.uniform(0.35, 0.7) + side * r.uniform(0.8, 1.1), length * r.uniform(0.66, 0.84), width * 0.62, depth - 1, tips, flat, mat)


def put(me, x, y, z=0.0, s=1.0, turn=0.0, sz=1.0):
    o = bpy.data.objects.new(me.name, me)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Diagonal((s, s, s * sz, 1))
    bpy.context.scene.collection.objects.link(o)


def big_tree(name, mats, foliage, x, y, lean, height, seed, count, size, puff=0.55, depth=3):
    """Cherry or maple with trunk and branches; foliage = names of the materials of its leaves."""
    r = random.Random(seed)
    b, tips = Builder(), []
    z = g(x, y) - 0.2
    top = (x + lean[0] * height * 0.42, y + lean[1] * height * 0.42, z + height * 0.36)
    mid = (x + lean[0] * height * 0.12, y, z + height * 0.18)
    limb(b, "bark", (x, y, z), mid, height * 0.055, height * 0.042, 10)
    limb(b, "bark", mid, top, height * 0.042, height * 0.036, 10)
    for i in range(4):
        a = 2 * math.pi * i / 4 + r.uniform(-0.3, 0.3)
        grow(b, r, top, (math.cos(a) + lean[0] * 0.8, math.sin(a) * 0.8 + lean[1], r.uniform(0.35, 0.8)), height * 0.24, height * 0.024, depth, tips)
    b.finish(mats, name + "_wood_")
    for i, m in enumerate(foliage):
        def shape(q):
            t = q.choice(tips)
            p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 0.62)))
            return tuple(t + p * puff * 0.62), tuple(p.normalized() + Vector((0, 0, 0.5)))
        put(leaves("%s_%d" % (name, i), mats[m], count // len(foliage), size, shape, seed * 7 + i), 0, 0)


def pine(b, mats, x, y, height, way, seed):
    """Garden pine, cut into flat clouds, leaning over the water."""
    r = random.Random(seed)
    z = g(x, y) - 0.2
    pts = [Vector((x, y, z))]
    for i in range(1, 7):
        t = i / 6
        pts.append(Vector((x + way * height * (0.42 * t + 0.10 * math.sin(t * 6.5)), y + 0.25 * math.sin(t * 5), z + height * t * 0.92)))
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        limb(b, "bark", p, q, height * 0.040 * (1 - 0.13 * i), height * 0.040 * (1 - 0.13 * (i + 1)))
    pads = [(pts[-1] + Vector((0, 0, 0.25)), 0.23 * height)]
    for i in range(2, 6):
        s = 1 if i % 2 else -1
        c = pts[i] + Vector((s * height * r.uniform(0.17, 0.27), r.uniform(-0.6, 0.6), height * 0.05))
        limb(b, "bark", pts[i], c, height * 0.018, height * 0.010)
        pads.append((c + Vector((0, 0, 0.15)), height * r.uniform(0.15, 0.21)))
    for i, (c, s) in enumerate(pads):
        b.ball("core", c.x, -c.y, c.z - 0.05, s * 0.80, 0.26, 12)

        def shape(q):
            while True:
                p = Vector((q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(-0.35, 1)))
                if 0.45 < p.length <= 1:
                    break
            return (c.x + p.x * s, c.y + p.y * s, c.z + p.z * s * 0.36), tuple(p)
        put(leaves("pine%d_%d" % (seed, i), mats["needle"], int(1500 * (s / 1.2) ** 1.2) + 500, 0.10, shape, seed + i), 0, 0)


def garden(b, mats, spring, lit):
    r = random.Random(8)
    relief("moss", mats["moss"], -62, 72, 13.2, 62, 0.4, ground)
    relief("wood", mats["moss"], -170, 200, 61, 190, 2.0, ground)
    b._add("water", [(-20, -14, WATER), (24, -14, WATER), (24, -40, WATER), (-20, -40, WATER)], [(0, 3, 2, 1)])
    # stones along the shore, on the far side and in the water
    k = 0
    for i in range(150):
        a = 2 * math.pi * i / 150 + r.uniform(-0.02, 0.02)
        for q in np.arange(0.72, 1.45, 0.02):
            x, y = 1.0 + 14.5 * q * math.cos(a), 26.3 + 8.4 * q * math.sin(a)
            if pond(np.array([[x]]), np.array([[y]]))[0, 0] < -0.02:
                break
        if r.random() < 0.72:
            s = r.choice([0.25, 0.32, 0.45, 0.45, 0.75])
            stone(b, x, y, WATER + 0.12 * s, s, r.uniform(0.55, 0.95), 100 + i)
            k += 1
    for x, y, s in ((-3.4, 24.0, 0.7), (-2.4, 24.6, 0.45), (6.8, 27.5, 0.9), (7.9, 27.0, 0.5)):
        stone(b, x, y, WATER, s, 0.9, int(x * 10))
    # waterfall over a pile of rocks at the far shore
    fx, fy, top = at(1012, 34.0), 34.0, 2.75
    for i in range(46):
        t = r.random()
        w = 0.95 + (1 - t) * 1.9 * r.random()
        for s in (-1, 1):
            stone(b, fx + s * w, fy + 0.35 + 1.2 * t + r.uniform(0, 0.8), WATER + t * top * 0.92 - 0.1, r.uniform(0.42, 0.72), 0.95, 300 + i + 60 * s)
    for i in range(9):
        stone(b, fx + r.uniform(-0.3, 0.3), fy + 1.2 + 0.10 * i, WATER + top * i / 9 - 0.15, 0.85, 0.7, 380 + i)
    P = []
    for i in range(11):                                                        # sheet of water, broken by two ledges
        t = i / 10
        v = fy + 0.10 + 0.55 * t + 0.22 * (t > 0.38) + 0.22 * (t > 0.72)
        P.append((-0.50 + 0.10 * t + 0.05 * math.sin(i * 1.9), -v, WATER - 0.05 + top * t))
    P += [(-u + 0.06 * math.sin(i * 2.7), v, z) for i, (u, v, z) in enumerate(P)]
    b._add("fall", [(fx + u, v, z) for u, v, z in P], [(i, i + 11, i + 12, i + 1) for i in range(10)], True)
    b.cyl("fall", fx, -fy + 0.35, WATER - 0.02, WATER + 0.015, 0.85, 0.7, 14)
    bridge(b, at(625, 27), at(900, 27), 27.0, 1.7, 1.25)
    lamps = [stone_lantern(b, at(1262, 18.4), 18.4, 1.15, lit), stone_lantern(b, at(905, 36.5), 36.5, 1.25, lit),
             stone_lantern(b, at(1180, 38.5), 38.5, 1.3, lit), stone_lantern(b, at(572, 18.6), 18.6, 0.95, lit)]
    pagoda(b, at(TOWER, 100), 100.0, g(at(TOWER, 100), 100.0) + 0.5, 0.92)

    # trees near the water
    bloom = ("bloom1", "bloom2", "bloom1") if spring else ("maple1", "maple2", "maple1")
    big_tree("hero", mats, bloom, at(1225, 21.5), 21.5, (-0.55, 0.1), 7.6, 4, 34000, 0.105, 0.62)
    big_tree("left", mats, bloom if spring else ("maple2", "maple3"), at(640, 33), 33.0, (0.35, 0.0), 7.4, 9, 20000, 0.13, 0.66)
    big_tree("far", mats, ("bloom2", "bloom1") if spring else ("maple3", "maple2"), at(1085, 45), 45.0, (0.2, 0.0), 7.0, 15, 14000, 0.17, 0.75)
    pine(b, mats, at(468, 18.4), 18.4, 3.6, -0.40, 21)
    pine(b, mats, at(800, 41), 41.0, 5.6, -0.4, 33)
    pine(b, mats, at(1405, 34), 34.5, 6.4, -0.5, 47)

    # round bushes, cut by hand
    def dome(q):
        p = Vector((q.gauss(0, 1), q.gauss(0, 1), abs(q.gauss(0, 1)))).normalized()
        return tuple(p * q.uniform(0.92, 1.03)), tuple(p)

    kinds = [leaves("dome%d" % i, mats[m], 1500, 0.075, dome, 70 + i) for i, m in enumerate(("leaf", "azalea" if spring else "leaf", "leaf2" if spring else "rust"))]
    core = Builder()
    for i in range(120):
        y = r.uniform(34, 58)
        x = at(r.uniform(380, 1560), y)
        z = g(x, y)
        if pond(np.array([[x]]), np.array([[y]]))[0, 0] > -0.12 or abs(x - fx) < 2.2 and y < 42:
            continue
        s = r.uniform(0.55, 1.25)
        put(r.choice(kinds), x, y, z - 0.1, s, r.uniform(0, 6), 0.72)
        core.ball("core", x, -y, z - 0.1, s * 0.93, 0.72, 10, True)
    for px, y, s in ((520, 17.0, 0.55), (610, 16.6, 0.42), (1385, 17.2, 0.6), (1185, 16.4, 0.38)):
        put(kinds[0 if s > 0.5 else 1], at(px, y), y, g(at(px, y), y) - 0.05, s, 1.0, 0.8)
        core.ball("core", at(px, y), -y, g(at(px, y), y) - 0.05, s * 0.93, 0.8, 10, True)
    core.finish(mats, "domes_")

    # the wood behind: crowns in blossom or colour, dark cedars
    lumps = [(r.uniform(-0.9, 0.9), r.uniform(-0.9, 0.9), r.uniform(-0.3, 0.6), r.uniform(0.45, 0.8)) for _ in range(9)]

    def crown(q):
        lx, ly, lz, s = q.choice(lumps)
        p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized() * s * q.uniform(0.7, 1.05)
        return (lx + p.x, ly + p.y, 1.55 + lz + p.z * 0.8), tuple(p)

    def cedar(q):
        t = q.random() ** 0.7
        a = q.uniform(0, 6.3)
        w = (1 - t) * 0.86 * (0.75 + 0.25 * math.sin(t * 40))
        return (w * math.cos(a), w * math.sin(a), 0.25 + 3.1 * t), (math.cos(a), math.sin(a), 0.4)

    colours = ("bloom1", "bloom2", "leaf2", "leaf") if spring else ("maple1", "maple2", "maple3", "leaf")
    crowns = [leaves("crown%d" % i, mats[m], 2600, 0.12, crown, 80 + i) for i, m in enumerate(colours)]
    cedars = [leaves("cedar%d" % i, mats["needle"], 1500, 0.15, cedar, 90 + i) for i in range(2)]
    trunks = Builder()
    for i in range(330):
        y = 50 + 125 * r.random() ** 1.3
        px = r.uniform(300, 1640)
        x = at(px, y)
        if abs(px - TOWER) < 62 and y < 101:                         # leave the view to the pagoda
            continue
        z = g(x, y) - 0.3
        if r.random() < 0.42:
            put(r.choice(cedars), x, y, z, r.uniform(2.2, 3.9), r.uniform(0, 6))
        else:
            put(r.choice(crowns), x, y, z, r.uniform(1.7, 3.0), r.uniform(0, 6))
        trunks.cyl("bark", x, -y, z - 0.5, z + 3, 0.2, n=6)
    trunks.finish(mats, "trunks_")

    # petals or leaves on the ground, on the water and blown onto the veranda
    def lying(q):
        return (q.uniform(-1, 1), q.uniform(-1, 1), q.uniform(0.0, 0.02)), (0, 0, 3)

    carpet = [leaves("lying%d" % i, mats[m], 60, 0.055, lying, 95 + i) for i, m in enumerate(bloom[:2])]
    for _ in range(420):
        y = r.uniform(17, 46)
        x = at(r.uniform(420, 1500), y)
        if pond(np.array([[x]]), np.array([[y]]))[0, 0] > 0 and r.random() < 0.72:
            continue
        put(r.choice(carpet), x, y, max(g(x, y) + 0.03, WATER + 0.01), r.uniform(0.7, 1.6), r.uniform(0, 6))
    strewn = [leaves("strewn%d" % i, mats[m], 9, 0.040, lying, 99 + i) for i, m in enumerate(bloom[:2])]
    for _ in range(26):
        y = r.uniform(10.2, 12.0)
        put(r.choice(strewn), r.uniform(-4, 4), y, 0.004 if y < BACK else -0.115, r.uniform(0.5, 1.1), r.uniform(0, 6))

    # bamboo behind the paper doors: its shadow falls on them
    for s in (-1, 1):
        for i in range(9):
            x, y = s * r.uniform(8.2, 13.5), r.uniform(13.4, 16.5)
            b.cyl("bamboo", x, -y, -0.7, 8.5, 0.045, 0.03, 7)

            def twig(q):
                h = q.uniform(1.6, 8.0)
                a = q.uniform(0, 6.3)
                w = q.uniform(0.1, 0.75)
                return (w * math.cos(a), w * math.sin(a), h), (math.cos(a), math.sin(a), 0.1)
            put(leaves("bamboo%d%d" % (s, i), mats["leaf2"], 420, 0.13, twig, 400 + i + 20 * s), x, y, -0.7)
    return lamps


def mountains(mats):
    """Wooded ridges, one behind the other."""
    def ridge(peaks, seed, rough, k):
        def h(X, Y):
            U = X + (fbm(X, Y, 60, 3, seed) - 0.5) * 50
            z = np.full_like(X, -30.0)
            for q in peaks:
                z = blend(z, peak(U, Y, *q), k)
            return z + (fbm(X, Y, 42, 4, seed + 1, True) - 0.55) * rough + (fbm(X, Y, 6, 2, seed + 2) - 0.5) * 5
        return h
    relief("near", mats["ridge1"], -330, 420, 230, 420, 3.0, ridge([(520, 330, 62, 150, 160, 110, 1.4), (860, 340, 42, 130, 140, 110, 1.4), (1320, 330, 58, 130, 190, 110, 1.4)], 51, 24, 12))
    relief("middle", mats["ridge2"], -620, 760, 470, 760, 5.0, ridge([(720, 620, 138, 190, 200, 170, 1.3), (1080, 640, 118, 190, 220, 170, 1.3), (330, 640, 110, 220, 230, 170, 1.4), (1500, 620, 130, 220, 260, 170, 1.4)], 61, 46, 20))
    relief("last", mats["ridge3"], -1100, 1300, 900, 1300, 9.0, ridge([(900, 1100, 258, 300, 270, 240, 1.25), (1290, 1120, 225, 280, 360, 240, 1.3), (520, 1100, 215, 330, 330, 240, 1.3)], 71, 70, 30))


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def planks(width, length, along, seam=0.005, grain=0.30):
    """Boards with their own tints, dark seams and grain. along: 0 = they run along x, 1 = along y."""
    def extra(N, L, geo, col):
        def m(op, a, b=0.0):
            n = N.new("ShaderNodeMath")
            n.operation = op
            for i, q in enumerate((a, b)):
                if isinstance(q, (int, float)):
                    n.inputs[i].default_value = q
                else:
                    L.new(q, n.inputs[i])
            return n.outputs[0]

        def white(w):
            n = N.new("ShaderNodeTexWhiteNoise")
            n.noise_dimensions = "1D"
            L.new(w, n.inputs["W"])
            return n.outputs["Value"]

        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        across = m("DIVIDE", sep.outputs[1 - along], width)
        row = m("FLOOR", across)
        run = m("ADD", m("DIVIDE", sep.outputs[along], length), m("MULTIPLY", white(row), 7.3))
        own = white(m("ADD", m("MULTIPLY", row, 17.13), m("MULTIPLY", m("FLOOR", run), 3.71)))
        f, h = m("FRACT", across), m("FRACT", run)
        gap = m("MINIMUM", m("MULTIPLY", m("MINIMUM", f, m("SUBTRACT", 1.0, f)), width), m("MULTIPLY", m("MINIMUM", h, m("SUBTRACT", 1.0, h)), length))
        dark = m("MULTIPLY", m("LESS_THAN", gap, seam), 0.62)
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (14, 0.8, 14) if along == 1 else (0.8, 14, 14)
        shift = N.new("ShaderNodeCombineXYZ")
        L.new(m("MULTIPLY", own, 40.0), shift.inputs[along])
        L.new(shift.outputs[0], mp.inputs["Location"])
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        veins = N.new("ShaderNodeTexNoise")
        veins.inputs["Scale"].default_value = 1.0
        veins.inputs["Detail"].default_value = 5.0
        L.new(mp.outputs["Vector"], veins.inputs["Vector"])
        tone = m("ADD", m("ADD", 0.80, m("MULTIPLY", own, 0.34)), m("MULTIPLY", m("SUBTRACT", veins.outputs["Fac"], 0.5), grain * 2))
        tone = m("MULTIPLY", tone, m("SUBTRACT", 1.0, dark))
        mx = N.new("ShaderNodeMixRGB")
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        L.new(col, mx.inputs[1])
        grey = N.new("ShaderNodeCombineXYZ")
        for i in range(3):
            L.new(tone, grey.inputs[i])
        L.new(grey.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    return extra


def streaming(N, L, geo, col):
    """White threads in falling water."""
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (15, 1, 0.9)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = 3.0
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    k = N.new("ShaderNodeValToRGB")
    k.color_ramp.elements[0].position, k.color_ramp.elements[1].position = 0.38, 0.62
    k.color_ramp.elements[0].color, k.color_ramp.elements[1].color = (0.40, 0.48, 0.52, 1), (1.35, 1.25, 1.2, 1)
    L.new(n.outputs["Fac"], k.inputs["Fac"])
    mx = N.new("ShaderNodeMixRGB")
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    L.new(col, mx.inputs[1])
    L.new(k.outputs["Color"], mx.inputs[2])
    return mx.outputs[0]


def thin(m, share):
    """Lets light through, like paper or a leaf."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    to = bsdf.outputs[0].links[0].to_socket
    t = N.new("ShaderNodeBsdfTranslucent")
    L.new(bsdf.inputs["Base Color"].links[0].from_socket, t.inputs["Color"])
    mix = N.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = share
    L.new(bsdf.outputs[0], mix.inputs[1])
    L.new(t.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], to)


AIR = {"morning": ((0.84, 0.77, 0.78), 700), "noon": ((0.55, 0.72, 0.92), 950), "evening": ((0.86, 0.42, 0.28), 620), "night": ((0.055, 0.075, 0.19), 700)}


def materials(time):
    lit = time in ("evening", "night")
    M = Materials(*AIR[time])
    M.make("floor", (0.35, 0.20, 0.095), rough=0.34, vary=0.10, scale=0.5, extra=planks(0.21, 3.4, 1))
    M.make("veranda", (0.34, 0.21, 0.115), rough=0.55, vary=0.15, scale=0.7, extra=planks(0.24, 4.2, 0))
    M.make("post", (0.115, 0.052, 0.024), rough=0.45, vary=0.3, scale=2.5, streaks=0.2)
    M.make("beam", (0.085, 0.038, 0.018), rough=0.5, vary=0.3, scale=2.0)
    M.make("slat", (0.12, 0.058, 0.028), rough=0.55, vary=0.2, scale=3.0)
    M.make("plank", (0.18, 0.088, 0.040), rough=0.5, vary=0.2, scale=1.5, extra=planks(0.25, 9.0, 0))
    M.make("ceiling", (0.19, 0.105, 0.052), rough=0.7, vary=0.2, scale=1.0)
    M.make("plaster", (0.60, 0.53, 0.41), vary=0.08, scale=1.4)
    M.make("paper", (0.84, 0.79, 0.68), vary=0.03, scale=2.0)
    thin(M["paper"], 0.55)
    M.make("sheet", (0.84, 0.80, 0.70), vary=0.04, scale=3.0)
    M.make("lampion", (0.80, 0.70, 0.52), vary=0.05, scale=3.0)
    M.make("glow", (0.9, 0.6, 0.3), emit=(1.0, 0.60, 0.27), power=0.95 if time == "evening" else 0.62)
    M.make("flame", (0.9, 0.6, 0.3), emit=(1.0, 0.58, 0.24), power=1.5 if time == "evening" else 1.0)
    M.make("hollow", (0.03, 0.03, 0.03))
    M.make("silk", (0.10, 0.17, 0.15), rough=0.6, vary=0.2, scale=9.0)
    M.make("ink", (0.012, 0.011, 0.012))
    M.make("seal", (0.55, 0.035, 0.025))
    M.make("iron", (0.03, 0.03, 0.032), rough=0.45)
    M.make("brass", (0.55, 0.36, 0.10), rough=0.35)
    M.make("staff", (0.46, 0.30, 0.14), rough=0.4, vary=0.15, scale=4.0)
    M.make("bokken", (0.30, 0.135, 0.055), rough=0.4, vary=0.15, scale=4.0)
    M.make("grip", (0.05, 0.03, 0.025), rough=0.6)
    M.make("drum", (0.30, 0.070, 0.028), rough=0.3, vary=0.15, scale=3.0)
    M.make("skin", (0.80, 0.70, 0.52), rough=0.6, vary=0.08, scale=3.0)
    M.make("lacquer", (0.05, 0.018, 0.013), rough=0.3)
    M.make("gi", (0.72, 0.71, 0.68), vary=0.05, scale=4.0)
    M.make("gi2", (0.50, 0.50, 0.50))
    for i, c in enumerate(((0.75, 0.74, 0.70), (0.75, 0.52, 0.05), (0.05, 0.26, 0.10), (0.05, 0.12, 0.42), (0.17, 0.075, 0.03), (0.015, 0.015, 0.017))):
        M.make("belt%d" % (i + 1), c)
    for n, c in (("skin1", (0.60, 0.37, 0.24)), ("skin2", (0.50, 0.29, 0.18)), ("skin3", (0.24, 0.12, 0.07)), ("hair1", (0.018, 0.015, 0.015)), ("hair2", (0.09, 0.045, 0.022)), ("hair3", (0.32, 0.19, 0.07))):
        M.make(n, c, vary=0.05)
    # garden
    M.make("moss", (0.135, 0.225, 0.045), vary=0.45, scale=0.9, bump=0.2)
    M.make("rock", (0.25, 0.25, 0.235), vary=0.35, scale=2.6, bump=0.4)
    M.make("water", (0.022, 0.050, 0.048), rough=0.06, vary=0.2, scale=0.4)
    M.make("fall", (0.56, 0.68, 0.74), rough=0.4, vary=0.35, scale=7.0, extra=streaming)
    M.make("red", (0.52, 0.050, 0.022), rough=0.45, vary=0.12, scale=2.0)
    M.make("lath", (0.62, 0.56, 0.46), vary=0.1)
    M.make("hall", (0.06, 0.03, 0.02))
    M.make("tile", (0.085, 0.095, 0.105), rough=0.6, vary=0.2, scale=1.0)
    M.make("bark", (0.085, 0.058, 0.045), vary=0.4, scale=5.0)
    M.make("core", (0.012, 0.022, 0.008))
    M.make("bamboo", (0.25, 0.36, 0.09), rough=0.4)
    for n, c, t in (("needle", (0.040, 0.105, 0.035), 0.15), ("leaf", (0.080, 0.185, 0.035), 0.3), ("leaf2", (0.21, 0.34, 0.055), 0.4), ("azalea", (0.70, 0.10, 0.26), 0.3),
                    ("rust", (0.36, 0.13, 0.03), 0.3), ("bloom1", (0.86, 0.50, 0.60), 0.45), ("bloom2", (0.90, 0.68, 0.73), 0.45), ("maple1", (0.62, 0.045, 0.018), 0.45),
                    ("maple2", (0.78, 0.17, 0.020), 0.45), ("maple3", (0.82, 0.42, 0.035), 0.45)):
        M.make(n, c, rough=0.6, vary=0.28, scale=1.1)
        thin(M[n], t)
    wood = (0.13, 0.18, 0.07) if not lit else (0.24, 0.13, 0.045)
    M.make("ridge1", wood, vary=0.55, scale=0.10)
    M.make("ridge2", (0.10, 0.15, 0.08), vary=0.45, scale=0.05)
    M.make("ridge3", (0.11, 0.15, 0.13), vary=0.4, scale=0.03)
    ripples(M["water"])
    return M


def ripples(m):
    N, L = m.node_tree.nodes, m.node_tree.links
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.7, 2.6, 1)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = 3.0
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])


def lights(time, lamps):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    sky, power, sun, energy, way, soft = {
        "morning": ((0.80, 0.82, 1.0), 1.0, (1.0, 0.78, 0.55), 6.2, (0.46, -0.62, -0.33), 1.0),
        "noon": ((0.58, 0.74, 1.0), 0.95, (1.0, 0.93, 0.80), 4.6, (0.42, 0.42, -0.80), 0.6),
        "evening": ((0.72, 0.48, 0.52), 0.55, (1.0, 0.44, 0.17), 5.6, (-0.46, -0.62, -0.30), 1.4),
        "night": ((0.12, 0.17, 0.42), 0.50, (0.50, 0.64, 1.0), 0.55, (0.52, -0.42, -0.62), 1.5)}[time]
    bg.inputs[0].default_value = (*sky, 1)
    bg.inputs[1].default_value = power
    s = light("sun", "SUN", (0, 0, 50), energy, sun, aim=(way[0], way[1], 50 + way[2]))
    s.data.angle = math.radians(soft)

    def soft_box(x, y, z, e, color, size, aim):
        o = light("fill", "AREA", (x, y, z), e, color, size, aim)
        o.visible_glossy = False
        o.visible_camera = False

    # the hall itself: light from the open side behind the viewer
    e, c = {"morning": (1300, (1.0, 0.90, 0.78)), "noon": (2100, (1.0, 0.95, 0.86)), "evening": (800, (1.0, 0.70, 0.48)), "night": (330, (1.0, 0.68, 0.42))}[time]
    soft_box(0, -3.5, 5.0, e, c, 7.0, (0, 7.5, 0.5))
    soft_box(-9, -1, 5.0, e * 0.45, c, 5.0, (-8.5, 9, 1.0))
    soft_box(10, -1, 5.0, e * 0.55, c, 5.0, (9.5, 9, 1.0))
    if time in SPRING:
        return
    gold = (1.0, 0.56, 0.24)
    k = 1.0 if time == "night" else 0.6
    for x in (-5.4, 5.4):
        light("lamp", "POINT", (x, 9.6, 2.95), 60 * k, gold, 0.25)
    for x in (-3.72, 3.72):
        light("lamp", "POINT", (x, 9.75, 0.75), 16 * k, gold, 0.15)
    for x in (-3.1, -1.55, 1.55, 3.1):
        light("lamp", "POINT", (x, 13.3, 3.85), 22 * k, gold, 0.18)
    for x, y, z in lamps:
        light("stone", "POINT", (x, y - 0.45, z + 0.1), 55 * k, gold, 0.15)
    if time == "night":                                                         # lamps set into the garden, under the trees and by the water
        for px, y, aim, e in ((1225, 19.6, (1160, 21.5, 5.0), 900), (1120, 20.5, (1050, 24, 4.5), 500), (650, 30.5, (655, 33, 5), 1100), (1085, 42.0, (1080, 45, 7), 1500), (770, 36.0, (790, 41, 4), 900),
                              (1012, 31.0, (1012, 34.6, 0.6), 160), (720, 24.0, (715, 27, 0), 420), (1400, 31.5, (1390, 35, 5), 900)):
            x = at(px, y)
            o = light("tree", "SPOT", (x, y, max(g(x, y), WATER) + 0.3), e, (1.0, 0.62, 0.34), 0.4, (at(aim[0], aim[1]), aim[1], aim[2]), 100)
            o.visible_glossy = False
        x = at(TOWER, 100)
        for dx in (-8, 8):
            light("pagoda", "SPOT", (x + dx, 87, 7), 4500, gold, 1.0, (x, 100, 16), 85)


def main():
    a = sys.argv[1:]
    time = a[0]
    spring, lit = time in SPRING, time not in SPRING
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    hall(b)
    bays(b)
    things(b, spring, lit)
    pupils(b)
    lamps = garden(b, mats, spring, lit)
    b.finish(mats, "")
    mountains(mats)
    lights(time, lamps)
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render("dojo_" + time + ("_part" if "--part" in opt else ""), opt, {"morning": 0.1, "noon": 0.1, "evening": 0.25, "night": 0.9}[time])


if __name__ == "__main__":
    main()
