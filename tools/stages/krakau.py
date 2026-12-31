"""Stage "Kraków, in front of the Barbican": own model of the round Gothic
fortress with the city wall, St Florian's Gate and the towers of St Mary's
behind it, by day and in the evening.

    /opt/bl/bin/python tools/stages/krakau.py day|night [--scale 0.25] [--samples 48]

Writes build/stages/krakau_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Not to scale: moved together for the view of the game. Same
eye point as in sevilla.py.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, disc, leaves, pointed_arch, rect, round_arch  # noqa: E402
from sevilla import at, light, render, street_lamp, wall_of  # noqa: E402

BARBICAN = (600, 62.0)          # canvas column and distance of its middle
GATE = (1330, 92.0)


def ring(b, u, v, r, deg, z=0.0):
    """Local frame on the outside of a round wall, looking outwards. 90 = towards the viewer."""
    a = math.radians(deg)
    return b.push(u + r * math.cos(a), v + r * math.sin(a), z, 90 - deg)


# ---------------------------------------------------------------------------
def barbican(b):
    x, y = at(*BARBICAN), BARBICAN[1]
    R = 15.0
    with b.push(x, -y):
        b.cyl("brick", 0, 0, 0, 3.2, R + 0.7, R, 72)                               # foot, leaning in
        b.cyl("brick", 0, 0, 3.2, 10.2, R, n=72)
        b.cyl("stone", 0, 0, 0, 0.7, R + 0.95, R + 0.8, 72)
        for z in (3.2, 6.5):
            b.cyl("brick2", 0, 0, z, z + 0.28, R + 0.18, n=72)
        for row, z in enumerate((1.5, 4.3, 7.4)):                                  # loopholes, row above row
            for k in range(22):
                deg = 4 + (k + 0.5 * (row % 2)) * 172 / 21
                if row < 2 and abs(deg - 62) < 11:                                 # there is the gate
                    continue
                with ring(b, 0, 0, R + (0.42 if row == 0 else 0.0), deg, z):
                    b.window((round_arch, 0.62, 1.15), 0, 0, "stone", "dark", 0.2, 0.16, True)
        # fighting gallery on brackets
        for k in range(62):
            with ring(b, 0, 0, R, k * 180 / 61, 9.3):
                b.box("stone", -0.17, 0.17, 0, 0.55, 0, 0.55)
                b.box("stone", -0.17, 0.17, 0, 1.0, 0.55, 1.0)
        b.cyl("brick2", 0, 0, 10.2, 10.6, R + 1.15, n=72)
        b.cyl("brick", 0, 0, 10.6, 13.6, R + 1.0, n=72)
        for k in range(40):
            with ring(b, 0, 0, R + 1.0, 2 + k * 176 / 39, 11.1):
                b.window((round_arch, 0.8, 1.7), 0, 0, "brick2", "plaster" if k % 3 else "dark", 0.14, 0.12, False)
        b.cyl("stone", 0, 0, 13.4, 13.7, R + 1.25, n=72)
        b.cyl("tile", 0, 0, 13.7, 16.4, R + 1.5, R - 2.2, 72, smooth=False)
        for k in range(110):                                                        # ribs of the tiles
            a = math.radians(k * 180 / 109)
            c, s = math.cos(a), math.sin(a)
            b.bar("tile2", ((R + 1.52) * c, (R + 1.52) * s, 13.74), ((R - 2.2) * c, (R - 2.2) * s, 16.46), 0.12)
        # seven slender turrets
        for k in range(7):
            deg = 13 + k * 360 / 7
            a = math.radians(deg)
            u, v = (R + 0.5) * math.cos(a), (R + 0.5) * math.sin(a)
            six = k % 2 == 1
            n = 6 if six else 16
            b.cyl("stone", u, v, 9.6, 10.9, 0.7, 1.6, n, smooth=not six)
            b.cyl("brick", u, v, 10.9, 19.2, 1.5, n=n, smooth=not six)
            for z in (14.6, 18.9):
                b.cyl("brick2", u, v, z, z + 0.35, 1.68, n=n, smooth=not six)
            for j in range(6 if six else 7):
                w = deg + (j * 60 + 30 if six else j * 360 / 7)
                with ring(b, u, v, 1.5 * (math.cos(math.pi / 6) if six else 1.0), w, 15.9):
                    b.window((round_arch, 0.5, 1.6), 0, 0, "stone", "dark", 0.13, 0.12, False)
                with ring(b, u, v, 1.5 * (math.cos(math.pi / 6) if six else 1.0), w, 12.0):
                    b.window((round_arch, 0.36, 1.0), 0, 0, "stone", "dark", 0.1, 0.1, False)
            b.cyl("slate", u, v, 19.2, 27.2, 1.95, 0.04, n, smooth=False)
            for j in range(4):
                b.ball("slate", u, v, 21.4 + j * 1.45, 1.42 - j * 0.33, 0.12, 12)
            b.ball("gold", u, v, 27.3, 0.26, 1, 10)
            b.cyl("gold", u, v, 27.5, 28.6, 0.06, 0.02, 6)
        # gate with a little bridge
        with ring(b, 0, 0, R - 0.1, 62):
            b.box("brick", -3.1, 3.1, 0, 1.6, 0, 8.6)
            b.extrude("brick", [(-3.1, 8.6), (3.1, 8.6), (0, 11.6)], 0, 1.6)
            for s in (-1, 1):
                b.bar("stone", (s * 3.3, 1.5, 8.5), (0, 1.5, 11.8), 0.35)
            for k in range(3):
                w = 4.0 - 0.45 * k
                b.frame("stone", pointed_arch(w, 6.0 - 0.3 * k), pointed_arch(w - 0.45, 5.7 - 0.3 * k), 1.5, 2.0 - k * 0.16)
            b.extrude("dark", pointed_arch(2.7, 5.1), 1.5, 1.64)
            for k in range(6):                                                      # portcullis
                b.box("wood", -1.2 + k * 0.48 - 0.06, -1.2 + k * 0.48 + 0.06, 1.64, 1.72, 2.6, 4.3)
            for z in (2.7, 3.3, 3.9):
                b.box("wood", -1.3, 1.3, 1.64, 1.72, z, z + 0.12)
            b.extrude("plaster", [(-0.55, 0.2), (0, -0.5), (0.55, 0.2), (0.55, 1.1), (-0.55, 1.1)], 1.6, 1.75, 0, 7.4)
            b.box("stone", -2.4, 2.4, 1.6, 9.5, 0, 0.35)
            for s in (-1, 1):
                b.box("brick", s * 2.4 - 0.22, s * 2.4 + 0.22, 1.6, 9.5, 0.35, 1.15)
                b.box("stone", s * 2.4 - 0.32, s * 2.4 + 0.32, 1.6, 9.6, 1.15, 1.3)
        # green ring of the old moat behind a low wall
        b.cyl("grass", 0, 0, 0.0, 0.32, R + 8.0, R + 0.6, 72)
        for k in range(60):
            deg = 8 + k * 164 / 59
            if abs(deg - 62) < 7:
                continue
            with ring(b, 0, 0, R + 8.1, deg):
                b.box("brick", -0.58, 0.58, -0.2, 0.2, 0, 0.6)
                b.box("stone", -0.62, 0.62, -0.27, 0.27, 0.6, 0.72)


def helmet(b, z, s):
    """Copper top of a tower in stages: skirt, lantern, onion, needle."""
    b.cyl("copper", 0, 0, z, z + 2.0 * s, 4.6 * s, 2.7 * s, 4, 45, 405, False)
    b.cyl("copper", 0, 0, z + 2.0 * s, z + 3.0 * s, 2.7 * s, 1.7 * s, 8, 22.5, 382.5, False)
    b.cyl("stone", 0, 0, z + 3.0 * s, z + 4.9 * s, 1.35 * s, n=8, a0=22.5, a1=382.5, smooth=False)
    for k in range(8):
        with ring(b, 0, 0, 1.25 * s, k * 45, z + 3.2 * s):
            b.extrude("dark", round_arch(0.6 * s, 1.4 * s), -0.05, 0.05)
    b.cyl("copper", 0, 0, z + 4.9 * s, z + 5.3 * s, 1.8 * s, 1.6 * s, 8, 22.5, 382.5, False)
    b.ball("copper", 0, 0, z + 5.3 * s, 1.55 * s, 0.95, 16, True)
    b.cyl("copper", 0, 0, z + 6.6 * s, z + 9.6 * s, 0.42 * s, 0.05, 8)
    b.ball("gold", 0, 0, z + 9.7 * s, 0.32 * s, 1, 10)
    b.cyl("gold", 0, 0, z + 9.9 * s, z + 11.3 * s, 0.07 * s, 0.03, 6)


def florian_gate(b):
    """Gate tower: rough stone below, brick above, gallery on brackets."""
    x, y = at(*GATE), GATE[1]
    w = 5.0
    with b.push(x, -y):
        b.box("rough", -w, w, -2 * w, 0, 0, 15)
        b.box("brick", -w, w, -2 * w, 0, 15, 23)
        for s in (-1, 1):
            b.box("rough", s * (w + 0.35) - 0.55, s * (w + 0.35) + 0.55, -0.5, 0.75, 0, 10)
        for k in range(3):
            d = 5.4 - 0.55 * k
            b.frame("stone", pointed_arch(d, 7.6 - 0.35 * k), pointed_arch(d - 0.55, 7.25 - 0.35 * k), 0, 0.7 - 0.2 * k)
        b.extrude("street", pointed_arch(3.75, 6.6), 0, 0.12)
        b.extrude("dark", [(-1.9, 4.2), (1.9, 4.2), (1.55, 5.2), (0, 6.6), (-1.55, 5.2)], 0.1, 0.16)
        # stone relief: a plain shield with a crown, own shape
        b.box("stone", -1.5, 1.5, 0, 0.3, 9.2, 12.6)
        b.extrude("plaster", [(-0.95, 1.6), (-0.95, 0.5), (0, -0.55), (0.95, 0.5), (0.95, 1.6)], 0.3, 0.5, 0, 10.2)
        b.extrude("gold", [(-0.7, 0), (0.7, 0), (0.85, 0.6), (0.4, 0.3), (0, 0.7), (-0.4, 0.3), (-0.85, 0.6)], 0.3, 0.5, 0, 11.9)
        for u in (-2.6, 2.6):
            b.window((round_arch, 0.8, 2.0), u, 16.6, "stone", "glass", 0.2, 0.2)
        b.box("brick2", -w - 0.15, w + 0.15, -2 * w, 0.15, 14.9, 15.3)
        for k in range(13):
            u = -w - 0.2 + k * (2 * w + 0.4) / 12
            b.box("stone", u - 0.2, u + 0.2, 0, 0.5, 21.4, 22.2)
            b.box("stone", u - 0.2, u + 0.2, 0, 1.0, 22.2, 23.0)
        b.box("brick", -w - 1, w + 1, -2 * w - 1, 1.1, 23, 26.2)
        for k in range(7):
            b.window((round_arch, 0.75, 1.5), -4.8 + 1.6 * k, 23.9, "brick2", "dark", 0.15, 0.15, False, 1.1)
        b.box("stone", -w - 1.2, w + 1.2, -2 * w - 1.2, 1.3, 26.2, 26.6)
        with b.push(0, -w):
            helmet(b, 26.6, 1.62)


def city_wall(b):
    """Wall with a roofed walk, and two towers left and right of the gate."""
    gx, gy = at(*GATE), GATE[1]

    def stretch(u0, u1):
        with b.push(gx, -gy - 2.0):
            b.box("rough", u0, u1, -1.6, 0, 0, 5.0)
            b.box("brick", u0, u1, -1.6, 0, 5.0, 8.2)
            n = max(1, int((u1 - u0) / 2.2))
            for k in range(n):
                u = u0 + (k + 0.5) * (u1 - u0) / n
                b.window((round_arch, 0.55, 1.1), u, 6.1, "stone", "dark", 0.14, 0.12, False)
                b.box("stone", u - 1.18, u - 1.02, 0, 0.7, 7.7, 8.2)
            b.box("wood", u0, u1, -1.8, 0.75, 8.2, 8.4)
            for k in range(n * 2 + 1):
                u = u0 + k * (u1 - u0) / (2 * n)
                b.box("wood", u - 0.08, u + 0.08, 0.55, 0.7, 8.4, 10.3)
            b.box("wood", u0, u1, 0.52, 0.66, 8.4, 9.3)
            b.box("dark", u0, u1, -1.6, -1.4, 8.4, 10.3)
            b.roof("tile", u0 - 0.2, u1 + 0.2, [(1.25, 10.2), (-0.6, 11.8), (-2.4, 10.2)])

    stretch(-27.5, -5.0)
    stretch(5.0, 27.0)
    stretch(34.0, 60.0)
    # half-round tower with a patterned front, left
    with b.push(gx - 19.5, -gy - 1.5):
        b.cyl("brick", 0, 0, 0, 13.5, 3.8, n=30)
        for k in range(14):                                       # lozenges of glazed bricks
            for z in range(5):
                with ring(b, 0, 0, 3.8, 10 + k * 160 / 13, 2.6 + z * 2.1 + (k % 2) * 1.05):
                    b.extrude("slate", [(-0.3, 0), (0, -0.5), (0.3, 0), (0, 0.5)], -0.1, 0.08)
        for k in range(16):
            with ring(b, 0, 0, 3.8, k * 12, 12.6):
                b.box("stone", -0.14, 0.14, 0, 0.6, 0, 0.9)
        b.cyl("brick2", 0, 0, 13.5, 16.4, 4.4, n=30)
        for k in range(9):
            with ring(b, 0, 0, 4.4, 10 + k * 20, 14.2):
                b.window((round_arch, 0.6, 1.4), 0, 0, "stone", "dark", 0.14, 0.12, False)
        b.cyl("tile", 0, 0, 16.4, 23.5, 5.0, 0.06, 24, smooth=False)
        b.ball("gold", 0, 0, 23.6, 0.28, 1, 8)
    # square tower with a high tiled roof, right
    with b.push(gx + 30.5, -gy - 1.0):
        b.box("rough", -3.9, 3.9, -7, 0, 0, 8)
        b.box("brick", -3.9, 3.9, -7, 0, 8, 15.5)
        for u in (-1.9, 1.9):
            for z in (4.6, 9.6, 12.8):
                b.window((round_arch, 0.8, 1.6), u, z, "stone", "dark" if z < 9 else "glass", 0.18, 0.16)
        for k in range(9):
            b.box("stone", -4.0 + k, -3.72 + k, 0, 0.7, 14.6, 15.5)
        b.box("brick2", -4.5, 4.5, -7.6, 0.75, 15.5, 17.6)
        for k in range(5):
            b.window((rect, 0.7, 0.9), -3.4 + 1.7 * k, 16.1, "stone", "dark", 0.12, 0.1, False, 0.75)
        with b.push(0, -3.4):
            b.cyl("tile", 0, 0, 17.6, 25.5, 7.1, 0.9, 4, 45, 405, False)
        b.box("tile", -0.7, 0.7, -4.1, -2.7, 25.3, 25.7)


def st_mary(b):
    """The two unequal towers far behind the wall."""
    x, y = at(1512, 235), 235
    with b.push(x, -y):
        b.box("brick", -9, 26, -42, -4, 0, 30)
        b.roof("copper", -9, 26, [(-3, 30), (-20, 46), (-42, 30)])
        for u, top in ((-6.0, 54), (12.0, 47)):
            b.box("brick", u - 5, u + 5, -10, 0, 0, top - 14)
            for z in range(12, int(top) - 16, 9):
                b.box("stone", u - 5.2, u + 5.2, -10.2, 0.2, z, z + 0.5)
                for k in (-1, 1):
                    b.window((pointed_arch, 1.7, 5.6), u + 2.1 * k, z + 1.8, "stone", "dark", 0.3, 0.25, False)
            with b.push(u, -5):
                b.cyl("brick", 0, 0, top - 14, top, 5.4, n=8, a0=22.5, a1=382.5, smooth=False)
                for z in (top - 14, top - 7.5, top - 0.6):
                    b.cyl("stone", 0, 0, z, z + 0.6, 5.8, n=8, a0=22.5, a1=382.5, smooth=False)
                for k in range(8):
                    for z in (top - 13, top - 6.3):
                        with ring(b, 0, 0, 5.0, k * 45, z):
                            b.window((pointed_arch, 1.7, 5.0), 0, 0, "stone", "glass", 0.3, 0.25, False)
        with b.push(-6, -5):                                      # high tower: ring of turrets round a needle, with a crown
            for k in range(8):
                a = math.radians(22.5 + 45 * k)
                u, v = 5.0 * math.cos(a), 5.0 * math.sin(a)
                b.cyl("slate", u, v, 54, 58.5, 0.85, n=8)
                b.cyl("slate", u, v, 58.5, 65, 1.1, 0.04, 8, smooth=False)
                b.ball("gold", u, v, 65, 0.3, 1, 6)
            b.cyl("slate", 0, 0, 54, 60, 5.0, 2.6, 8, 22.5, 382.5, False)
            b.cyl("slate", 0, 0, 60, 80, 2.6, 0.08, 8, 22.5, 382.5, False)
            b.frame("gold", disc(2.1, 16), disc(1.8, 16), 0, 0)
            b.cyl("gold", 0, 0, 66.5, 67.4, 2.15, 2.4, 12)
            for k in range(8):
                a = math.radians(45 * k)
                b.cyl("gold", 2.3 * math.cos(a), 2.3 * math.sin(a), 67.2, 69.3, 0.42, 0.03, 5)
            b.ball("gold", 0, 0, 80.2, 0.6, 1, 8)
        with b.push(12, -5):                                      # low tower: onion
            b.cyl("copper", 0, 0, 47, 49.5, 5.6, 3.6, 8, 22.5, 382.5, False)
            b.ball("copper", 0, 0, 51.0, 4.1, 0.85, 16)
            b.cyl("stone", 0, 0, 53.5, 57, 1.8, n=8)
            b.ball("copper", 0, 0, 57, 2.2, 0.9, 12, True)
            b.cyl("copper", 0, 0, 58.6, 65, 0.8, 0.05, 8)
            b.ball("gold", 0, 0, 65.1, 0.5, 1, 8)


def houses(b, a, c, seed, first=0):
    """Town houses along a line from a to c, each (canvas column, distance)."""
    L = wall_of(b, at(*a), a[1], at(*c), c[1])
    r = random.Random(seed)
    walls = ["ochre", "cream", "sage", "rose", "cream", "sky", "ochre", "white"]
    u, i = 0.0, first
    while u < L - 5:
        w = min(L - u, r.uniform(10, 15))
        h = r.choice([12.6, 13.8, 15.2])
        wall = walls[i % len(walls)]
        trim = "white" if wall != "white" else "cream"
        b.box(wall, u, u + w, -11, 0, 0, h)
        b.box("stone", u, u + w, 0, 0.18, 0, 3.6)
        for z in (3.6, h - 0.7):
            b.box(trim, u - 0.05, u + w + 0.05, 0, 0.5, z, z + 0.45)
        b.box(trim, u, u + 0.5, 0, 0.22, 3.8, h)
        b.box(trim, u + w - 0.5, u + w, 0, 0.22, 3.8, h)
        n = max(3, round(w / 3.1))
        floors = 3
        for q in range(n):
            x = u + (q + 0.5) * w / n
            if q == n // 2:
                b.window((round_arch, 1.8, 3.0), x, 0.05, trim, "wood", 0.25, 0.3, False, 0.15)
            else:
                b.window((round_arch, 1.7, 2.6), x, 0.5, trim, "glass", 0.16, 0.25, False, 0.15)
            for fl in range(floors):
                z = 4.7 + fl * (h - 5.4) / floors
                hh = (h - 5.4) / floors * 0.66
                b.window((rect, 1.15, hh), x, z, trim, "glass", 0.2, 0.18)
                b.box(trim, x - 0.04, x + 0.04, 0, 0.12, z, z + hh)
                b.box(trim, x - 0.56, x + 0.56, 0, 0.12, z + hh * 0.6, z + hh * 0.6 + 0.08)
                if fl == 0:
                    b.extrude(trim, [(-0.95, 0), (0.95, 0), (0, 0.55)], 0, 0.35, x, z + hh + 0.3)
        steep = r.uniform(3.6, 5.2)
        b.roof("tile" if i % 3 else "copper", u, u + w, [(0.6, h - 0.1), (-4.6, h + steep), (-11, h - 0.1)])
        for q in range(n - 1):
            x = u + (q + 1) * w / n
            b.box(wall, x - 0.6, x + 0.6, -2.4, -0.7, h, h + 1.9)
            b.extrude("glass", rect(0.7, 1.0), -0.8, -0.62, x, h + 0.55)
            b.roof("tile", x - 0.75, x + 0.75, [(-0.5, h + 1.8), (-1.5, h + 2.5), (-2.6, h + 1.8)])
        b.box("brick", u + w * 0.2, u + w * 0.2 + 1.2, -5.5, -4.6, h + steep - 1.2, h + steep + 1.2)
        u += w
        i += 1
    b.m = Matrix.Identity(4)


# ---------------------------------------------------------------------------
def horse(b, u, v, coat, step):
    """Simple horse looking along +u."""
    b.ball(coat, u - 0.55, v, 1.22, 0.36, 1.0, 12)
    b.ball(coat, u + 0.45, v, 1.22, 0.34, 1.05, 12)
    b.bar(coat, (u - 0.6, v, 1.24), (u + 0.5, v, 1.22), 0.58)
    b.bar(coat, (u + 0.55, v, 1.35), (u + 1.02, v, 1.98), 0.30)
    b.bar(coat, (u + 0.95, v, 2.0), (u + 1.38, v, 1.72), 0.21)
    b.ball(coat, u + 1.0, v, 1.98, 0.17, 1, 8)
    b.bar("mane", (u + 0.45, v, 1.66), (u + 0.92, v, 2.16), 0.10)
    b.bar("red", (u + 1.0, v, 2.12), (u + 1.0, v, 2.42), 0.07)              # plume
    b.bar("mane", (u - 0.88, v, 1.35), (u - 1.08, v, 0.7), 0.12)
    for k, (du, s) in enumerate(((-0.62, 0.0), (-0.5, step), (0.42, -step), (0.55, 0.0))):
        dv = 0.16 if k % 2 else -0.16
        b.bar(coat, (u + du, v + dv, 1.1), (u + du + s * 0.5, v + dv, 0.55), 0.17)
        b.bar(coat, (u + du + s * 0.5, v + dv, 0.56), (u + du + s * 0.35, v + dv, 0.0), 0.11)
    b.box("red", u - 0.35, u + 0.25, v - 0.32, v + 0.32, 1.5, 1.56)


def carriage(b, x, y, turn):
    """Open white carriage with two horses, coachman on the box."""
    with b.push(x, -y, 0, turn):
        for v in (-0.35, 0.35):
            horse(b, 2.1, v, "coat1" if v < 0 else "coat2", 0.22 if v < 0 else -0.18)
        for u, r in ((-1.7, 0.62), (0.15, 0.48)):
            for v in (-0.66, 0.66):
                with b.push(u, v, r):
                    b.frame("gold", disc(r, 20), disc(r - 0.07, 20), -0.03, 0.03)
                    for k in range(8):
                        a = math.pi * k / 4
                        b.bar("gold", (0, 0, 0), ((r - 0.04) * math.cos(a), 0, (r - 0.04) * math.sin(a)), 0.045)
        b.extrude("white", [(-2.5, 0.0), (-0.5, 0.0), (-0.35, 0.55), (-0.95, 0.5), (-1.1, 0.2), (-1.75, 0.2), (-1.9, 0.75), (-2.7, 0.85)], -0.55, 0.55, 0, 0.75)
        b.box("red", -1.75, -1.2, -0.5, 0.5, 0.95, 1.05)
        b.box("white", -0.4, 0.45, -0.45, 0.45, 0.85, 1.35)
        for k in range(5):                                                   # folded hood
            a = math.radians(100 + 17 * k)
            b.bar("hood", (-2.3, -0.5, 1.5), (-2.3 + 0.75 * math.cos(a), -0.5, 1.5 + 0.75 * math.sin(a)), 0.09)
            b.bar("hood", (-2.3, 0.5, 1.5), (-2.3 + 0.75 * math.cos(a), 0.5, 1.5 + 0.75 * math.sin(a)), 0.09)
        b.cyl("coat3", 0.0, 0, 1.35, 1.95, 0.24, 0.2, 10)                      # coachman
        b.ball("skin1", 0.02, 0, 2.12, 0.12, 1.15, 10)
        b.cyl("hood", 0.02, 0, 2.2, 2.42, 0.14, 0.13, 10)
        b.cyl("hood", 0.02, 0, 2.19, 2.22, 0.23, 0.23, 12)
        for s in (-1, 1):
            b.bar("coat3", (0, s * 0.2, 1.85), (0.38, s * 0.12, 1.55), 0.1)
        for v in (-0.35, 0.35):
            b.bar("hood", (0.38, v * 0.3, 1.55), (2.9, v, 1.75), 0.022)
        b.bar("wood", (0.4, 0, 0.75), (2.6, 0, 0.95), 0.07)


def pretzel_cart(b, x, y):
    """Small blue stand with a parasol and pretzel rings behind glass."""
    with b.push(x, -y, 0, 12):
        b.box("bluecart", -0.8, 0.8, -0.4, 0.4, 0.45, 1.05)
        b.box("white", -0.84, 0.84, -0.44, 0.44, 1.05, 1.1)
        b.box("bluecart", -0.8, 0.8, -0.4, 0.4, 1.72, 1.78)
        for u in (-0.76, 0.76):
            for v in (-0.36, 0.36):
                b.box("bluecart", u - 0.03, u + 0.03, v - 0.03, v + 0.03, 1.1, 1.75)
        for k in range(10):
            for z in (1.2, 1.42):
                b.ball("pretzel", -0.62 + k * 0.138, 0.2 - 0.1 * (k % 2), z, 0.085, 0.6, 8)
        for u in (-0.5, 0.5):
            with b.push(u, 0.42, 0.3):
                b.frame("iron", disc(0.3, 16), disc(0.25, 16), 0, 0.04)
        b.cyl("iron", 0.95, -0.1, 0, 2.5, 0.03, n=6)
        for k in range(8):
            b.cyl("bluecart" if k % 2 else "white", 0.95, -0.1, 2.15, 2.75, 1.25, 0.05, 2, k * 45, k * 45 + 45, False)


def person(b, x, y, turn, r):
    """Standing spectator; some in the festive costume of the region."""
    tone = r.choice(["skin1", "skin1", "skin3"])
    hair = r.choice(["hair1", "hair2", "hair2", "hair3", "hair4"])
    h = r.uniform(0.93, 1.06)
    kind = r.random()
    with b.push(x, -y, 0, turn):
        if kind < 0.22:                                            # flowered skirt, bodice, white blouse
            b.cyl(r.choice(["red", "skirt2"]), 0, 0, 0.28 * h, 1.02 * h, 0.42, 0.15, 14)
            b.cyl("shirt1", 0, 0.045, 0.36 * h, 1.0 * h, 0.385, 0.13, 14, 50, 130)
            for s in (-0.08, 0.08):
                b.cyl("red", s, 0, 0.0, 0.3 * h, 0.05, n=6)
            b.cyl("bodice", 0, 0, 1.0 * h, 1.34 * h, 0.14, 0.18, 10)
            b.ball("red", 0, 0.15, 1.33 * h, 0.07, 0.8, 8)
            b.ball(hair, 0, -0.05, 1.655 * h, 0.115, 1, 10)
            b.cyl("red", 0, 0, 1.66 * h, 1.74 * h, 0.12, 0.11, 10)
            sleeve = "shirt1"
        elif kind < 0.44:                                          # long coat, red cap with a feather
            b.cyl("coat3" if r.random() < 0.6 else "shirt1", 0, 0, 0.55 * h, 1.42 * h, 0.28, 0.21, 12)
            for s in (-0.09, 0.09):
                b.cyl("stripe", s, 0, 0.3, 0.62 * h, 0.085, 0.1, 8)
                b.cyl("hair1", s, 0, 0.0, 0.34, 0.08, 0.085, 8)
            b.cyl("red", 0, 0, 0.93 * h, 0.99 * h, 0.25, n=12)
            b.box("red", -0.13, 0.13, -0.13, 0.13, 1.69 * h, 1.80 * h)
            b.bar("feather", (0.1, 0, 1.75 * h), (0.17, -0.03, 2.05 * h), 0.05)
            sleeve = "shirt1"
        else:
            top = r.choice(["shirt1", "shirt2", "shirt3", "shirt4", "shirt5"])
            leg = r.choice(["trousers1", "trousers2", "trousers3"])
            for s in (-0.09, 0.09):
                b.cyl(leg, s, 0, 0.04, 0.88 * h, 0.075, 0.1, 8)
                b.box("hair1", s - 0.06, s + 0.06, -0.08, 0.17, 0, 0.08)
            b.cyl(top, 0, 0, 0.84 * h, 1.42 * h, 0.17, 0.22, 10)
            if r.random() < 0.35:
                b.box(r.choice(["red", "shirt2"]), -0.14, 0.14, -0.33, -0.17, 0.98 * h, 1.38 * h)
            sleeve = top
        b.cyl(tone, 0, 0, 1.40 * h, 1.5 * h, 0.06, n=8)
        b.ball(tone, 0, 0.01, 1.60 * h, 0.105, 1.2, 10)
        if not 0.22 <= kind < 0.44:
            b.ball(hair, 0, -0.045, 1.665 * h, 0.112, 1.0, 10)
        crossed = r.random() < 0.45
        for s in (-1, 1):
            elbow = (s * 0.29, 0.02, 1.10 * h)
            hand = (s * -0.02, 0.24, 1.18 * h) if crossed else (s * 0.27, 0.12, 0.84 * h)
            b.bar(sleeve, (s * 0.2, 0, 1.38 * h), elbow, 0.09)
            b.bar(tone, elbow, hand, 0.07)


def people(b):
    r = random.Random(8)
    for px, y, n in ((-210, 26, 3), (20, 30, 4), (300, 27, 3), (1010, 42, 4), (1180, 38, 3), (1395, 52, 4),
                     (1500, 34, 3), (1745, 30, 4), (2110, 28, 4), (2420, 25, 3)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.62, 0.85)
            d = y + r.uniform(-0.8, 0.8)
            person(b, x, d, math.degrees(math.atan2(x, d)) * -1 + r.uniform(-25, 25), r)


def pigeons(b):
    r = random.Random(4)
    for px, y, n in ((250, 15.5, 7), (1650, 17.0, 9), (2150, 14.5, 5)):
        for _ in range(n):
            x, d, a = at(px, y) + r.uniform(-1.6, 1.6), y + r.uniform(-1.5, 1.5), r.uniform(0, 360)
            with b.push(x, -d, 0, a):
                b.bar("pigeon", (-0.13, 0, 0.13), (0.07, 0, 0.17), 0.10)
                b.ball("pigeon", 0.05, 0, 0.17, 0.065, 1, 6)
                b.ball("pigeon2", 0.11, 0, 0.17 if r.random() < 0.5 else 0.25, 0.04, 1, 6)
                b.bar("pigeon2", (-0.12, 0, 0.14), (-0.23, 0, 0.11), 0.06)
                b.bar("red", (0, 0, 0.0), (0, 0, 0.09), 0.02)


def furniture(b):
    """Benches, litter bins, flower beds at the edge of the park."""
    for px, y, turn in ((-60, 34, 10), (150, 40, 6), (1900, 38, -10), (2230, 33, -14)):
        with b.push(at(px, y), -y, 0, turn):
            for z, v in ((0.45, 0.0), (0.45, 0.16), (0.45, 0.32)):
                b.box("wood", -0.95, 0.95, v, v + 0.12, z, z + 0.05)
            for z in (0.62, 0.78, 0.94):
                b.box("wood", -0.95, 0.95, -0.12, -0.07, z, z + 0.11)
            for u in (-0.8, 0.8):
                b.box("iron", u - 0.04, u + 0.04, -0.12, 0.42, 0, 0.45)
                b.box("iron", u - 0.04, u + 0.04, -0.14, -0.06, 0.4, 1.05)
    r = random.Random(6)
    for px, y, w in ((1010, 36, 5.0), (1960, 44, 6.5), (-330, 40, 6.0)):
        with b.push(at(px, y), -y):
            b.box("stone", -w / 2, w / 2, -0.9, 0.9, 0, 0.22)
            b.box("grass", -w / 2 + 0.1, w / 2 - 0.1, -0.8, 0.8, 0.2, 0.3)
            for _ in range(int(w * 26)):
                b.ball(r.choice(["bloom", "bloom2", "bloom3", "leaf"]), r.uniform(-w / 2 + 0.2, w / 2 - 0.2), r.uniform(-0.7, 0.7), 0.36, r.uniform(0.07, 0.13), 1, 6)


def trees(mats):
    """Old limes and chestnuts of the park around the walls."""
    col = bpy.context.scene.collection
    kinds = []
    for seed in (1, 2, 3):
        rr = random.Random(seed * 31)
        lumps = [(0, 0, 0, 1.0)] + [(rr.uniform(-0.75, 0.75), rr.uniform(-0.75, 0.75), rr.uniform(-0.5, 0.65), rr.uniform(0.5, 0.75)) for _ in range(9)]

        def crown(r, lumps=lumps):
            lx, ly, lz, s = r.choice(lumps)
            while True:
                p = [r.uniform(-1, 1) for _ in range(3)]
                q = math.sqrt(sum(c * c for c in p))
                if 0.6 < q <= 1:
                    break
            k = 3.6 * s / q * (q ** 0.35)
            return (lx * 3.6 + p[0] * k, ly * 3.6 + p[1] * k, 8.6 + lz * 3.9 + p[2] * k), p

        leaf = leaves("tree_leaves%d" % seed, mats["leaf" if seed != 2 else "leaf2"], 9000, 0.34, crown, seed)
        core = Builder()
        for lx, ly, lz, s in lumps:
            core.ball("core", lx * 3.6, -ly * 3.6, 8.6 + lz * 3.9, 3.0 * s, 1, 10)
        core.cyl("bark", 0, 0, 0, 6.5, 0.42, 0.26, 10)
        for a in (0.4, 2.5, 4.6):
            core.bar("bark", (0, 0, 4.2), (2.2 * math.cos(a), 2.2 * math.sin(a), 7.4), 0.22)
        names = set(bpy.data.objects.keys())
        core.finish(mats, "tree%d_" % seed)
        parts = [o for o in bpy.data.objects if o.name not in names]
        parts.append(bpy.data.objects.new("tree_leaves%d" % seed, leaf))
        col.objects.link(parts[-1])
        kinds.append(parts)
    r = random.Random(12)
    spots = [(-590, 38), (-420, 47), (-250, 41), (-90, 55), (40, 64), (-520, 70), (-300, 78), (110, 86), (1030, 78), (985, 100), (905, 104), (945, 120), (1010, 126), (880, 132),
             (160, 96), (300, 112),
             (2010, 60), (2140, 72), (2290, 48), (2480, 40), (1940, 84), (2620, 52), (1850, 100)]
    used = [False] * 3
    for i, (px, y) in enumerate(spots):
        k = i % 3
        s = r.uniform(0.85, 1.1)
        M = Matrix.Translation((at(px, y), y, 0)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(s, 4)
        for o in kinds[k]:
            if not used[k]:
                o.matrix_world = M
            else:
                c = o.copy()
                c.matrix_world = M
                col.objects.link(c)
        used[k] = True


def paving(N, L, geo, col):
    """Grey granite setts with bands of long pale slabs running away from the viewer."""
    def setts(w, h, mortar, c1, c2, cm):
        br = N.new("ShaderNodeTexBrick")
        br.inputs["Color1"].default_value = (*c1, 1)
        br.inputs["Color2"].default_value = (*c2, 1)
        br.inputs["Mortar"].default_value = (*cm, 1)
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = mortar
        br.inputs["Mortar Smooth"].default_value = 0.5
        br.inputs["Brick Width"].default_value = w
        br.inputs["Row Height"].default_value = h
        L.new(geo.outputs["Position"], br.inputs["Vector"])
        return br.outputs["Color"]

    small = setts(0.26, 0.17, 0.014, (1.08, 1.05, 1.02), (0.66, 0.67, 0.72), (0.34, 0.33, 0.33))
    slab = setts(1.1, 0.6, 0.012, (1.62, 1.56, 1.46), (1.30, 1.27, 1.22), (0.55, 0.52, 0.5))
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    masks = []
    for axis, shift, step, width in (("X", 602.4, 7.2, 1.2), ("Y", 599.9, 14.4, 1.2)):
        add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.inputs[1].default_value = shift
        L.new(sep.outputs[axis], add.inputs[0])
        mod = N.new("ShaderNodeMath"); mod.operation = "MODULO"; mod.inputs[1].default_value = step
        L.new(add.outputs[0], mod.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = width
        L.new(mod.outputs[0], lt.inputs[0])
        masks.append(lt.outputs[0])
    either = N.new("ShaderNodeMath"); either.operation = "MAXIMUM"
    L.new(masks[0], either.inputs[0]); L.new(masks[1], either.inputs[1])
    mix = N.new("ShaderNodeMixRGB")
    L.new(either.outputs[0], mix.inputs[0]); L.new(small, mix.inputs[1]); L.new(slab, mix.inputs[2])
    mul = N.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    L.new(col, mul.inputs[1]); L.new(mix.outputs[0], mul.inputs[2])
    return mul.outputs[0]


def bricks(N, L, geo, col):
    """Faint courses of bricks, only by height so that they fit round walls."""
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    mod = N.new("ShaderNodeMath"); mod.operation = "MODULO"; mod.inputs[1].default_value = 0.42
    L.new(sep.outputs["Z"], mod.inputs[0])
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.07
    L.new(mod.outputs[0], lt.inputs[0])
    vor = N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 1.6
    L.new(geo.outputs["Position"], vor.inputs["Vector"])
    vr = N.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.80, 0.78, 0.78, 1)
    vr.color_ramp.elements[1].color = (1.16, 1.12, 1.08, 1)
    L.new(vor.outputs["Color"], vr.inputs["Fac"])
    m1 = N.new("ShaderNodeMixRGB"); m1.blend_type = "MULTIPLY"; m1.inputs[0].default_value = 0.8
    L.new(col, m1.inputs[1]); L.new(vr.outputs["Color"], m1.inputs[2])
    m2 = N.new("ShaderNodeMixRGB"); m2.blend_type = "MULTIPLY"
    m2.inputs[2].default_value = (0.78, 0.76, 0.76, 1)
    L.new(lt.outputs[0], m2.inputs[0]); L.new(m1.outputs[0], m2.inputs[1])
    return m2.outputs[0]


def materials(night):
    M = Materials((0.06, 0.075, 0.17) if night else (0.50, 0.62, 0.78), 700 if night else 900)
    M.make("brick", (0.50, 0.17, 0.085), streaks=0.3, vary=0.2, scale=0.5, extra=bricks)
    M.make("brick2", (0.42, 0.125, 0.065), vary=0.15)
    M.make("stone", (0.62, 0.55, 0.43), streaks=0.25, vary=0.14)
    M.make("rough", (0.50, 0.44, 0.34), streaks=0.35, vary=0.35, scale=1.4, bump=0.4)
    M.make("plaster", (0.70, 0.62, 0.50), streaks=0.3)
    M.make("dark", (0.03, 0.024, 0.026))
    warm = (1.0, 0.60, 0.24)
    M.make("street", (0.16, 0.13, 0.11), emit=warm if night else (0.62, 0.66, 0.74), power=1.1 if night else 0.55)
    M.make("glass", (0.05, 0.065, 0.085), rough=0.25, emit=warm if night else None, power=0.75 if night else 0.0)
    M.make("tile", (0.44, 0.15, 0.075), vary=0.35, scale=2.0)
    M.make("tile2", (0.36, 0.11, 0.055), vary=0.25, scale=2.0)
    M.make("slate", (0.10, 0.125, 0.13), rough=0.55, vary=0.25)
    M.make("copper", (0.17, 0.36, 0.29), rough=0.6, streaks=0.3)
    M.make("gold", (0.75, 0.47, 0.10), rough=0.35, vary=0.08)
    M.make("wood", (0.17, 0.085, 0.04), vary=0.25)
    M.make("iron", (0.02, 0.022, 0.025), rough=0.45)
    M.make("grass", (0.10, 0.22, 0.045), vary=0.4, scale=1.2)
    M.make("leaf", (0.085, 0.20, 0.035), rough=0.6, vary=0.5, scale=0.9)
    M.make("leaf2", (0.15, 0.24, 0.04), rough=0.6, vary=0.5, scale=0.9)
    M.make("core", (0.02, 0.04, 0.012))
    M.make("bark", (0.11, 0.08, 0.06), vary=0.35, scale=4.0)
    M.make("ochre", (0.70, 0.45, 0.14), streaks=0.15, vary=0.08)
    M.make("cream", (0.74, 0.64, 0.44), streaks=0.15, vary=0.08)
    M.make("sage", (0.36, 0.46, 0.32), streaks=0.15, vary=0.08)
    M.make("rose", (0.62, 0.32, 0.25), streaks=0.15, vary=0.08)
    M.make("sky", (0.36, 0.46, 0.55), streaks=0.15, vary=0.08)
    M.make("white", (0.76, 0.74, 0.69), streaks=0.08, vary=0.05)
    M.make("pigeon", (0.22, 0.24, 0.29), vary=0.3, scale=6.0)
    M.make("pigeon2", (0.09, 0.12, 0.15), vary=0.2)
    M.make("feather", (0.05, 0.28, 0.24), vary=0.2)
    M.make("stripe", (0.55, 0.10, 0.10), vary=0.1)
    M.make("pretzel", (0.55, 0.28, 0.08), vary=0.2)
    M.make("bluecart", (0.05, 0.17, 0.42), vary=0.05)
    for n, c in (("skin1", (0.56, 0.34, 0.24)), ("skin3", (0.46, 0.27, 0.18)), ("hair1", (0.02, 0.016, 0.014)), ("hair2", (0.12, 0.06, 0.025)),
                 ("hair3", (0.40, 0.38, 0.35)), ("hair4", (0.42, 0.25, 0.09)), ("red", (0.58, 0.03, 0.035)), ("skirt2", (0.06, 0.22, 0.16)),
                 ("bodice", (0.03, 0.035, 0.09)), ("coat1", (0.72, 0.69, 0.63)), ("coat2", (0.62, 0.59, 0.54)), ("coat3", (0.07, 0.10, 0.22)),
                 ("mane", (0.45, 0.42, 0.38)), ("hood", (0.03, 0.03, 0.035)), ("shirt1", (0.74, 0.72, 0.68)), ("shirt2", (0.08, 0.20, 0.36)),
                 ("shirt3", (0.38, 0.09, 0.07)), ("shirt4", (0.20, 0.29, 0.16)), ("shirt5", (0.62, 0.42, 0.10)), ("trousers1", (0.05, 0.06, 0.09)),
                 ("trousers2", (0.26, 0.21, 0.15)), ("trousers3", (0.10, 0.14, 0.24)), ("bloom", (0.70, 0.04, 0.07)), ("bloom2", (0.80, 0.55, 0.05)),
                 ("bloom3", (0.62, 0.55, 0.62))):
        M.make(n, c, vary=0.08)
    M.make("lamp", (0.85, 0.8, 0.65), rough=0.3, emit=(1.0, 0.70, 0.34), power=16.0 if night else 0.2)
    M.make("ground", (0.27, 0.26, 0.26) if night else (0.38, 0.35, 0.33), rough=0.34 if night else 0.8, vary=0.22, scale=0.45, extra=paving)
    return M


LAMPS = ((330, 26), (1130, 44), (1560, 56), (1820, 36), (2200, 40), (-160, 32))


def lights(night):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    if not night:
        bg.inputs[0].default_value = (0.52, 0.68, 1.0, 1)
        bg.inputs[1].default_value = 0.50
        s = light("sun", "SUN", (0, 0, 50), 4.9, (1.0, 0.84, 0.63), aim=(-0.72, 0.66, 49.42))
        s.data.angle = math.radians(0.6)
        return
    bg.inputs[0].default_value = (0.12, 0.17, 0.42, 1)
    bg.inputs[1].default_value = 0.46
    s = light("moon", "SUN", (0, 0, 50), 0.15, (0.55, 0.68, 1.0), aim=(0.5, 0.7, 49.3))
    s.data.angle = math.radians(2)
    gold = (1.0, 0.62, 0.30)
    bx, by = at(*BARBICAN), BARBICAN[1]
    for deg in range(12, 171, 17):                             # round the fortress, from the moat
        a = math.radians(deg)
        c, q = math.cos(a), math.sin(a)
        light("fort", "SPOT", (bx + 21 * c, by - 21 * q, 0.5), 4300, gold, 0.8, (bx + 14.5 * c, by - 14.5 * q, 9.5), 96)
    for k in range(7):                                        # turrets
        a = math.radians(13 + k * 360 / 7)
        light("turret", "POINT", (bx + 18.2 * math.cos(a), by - 18.2 * math.sin(a), 15.2), 260, (1.0, 0.70, 0.40), 0.4)
    gx, gy = at(*GATE), GATE[1]
    for du in (-6, 6):
        light("gate", "SPOT", (gx + du, gy - 13, 0.5), 9000, gold, 0.8, (gx, gy, 14), 80)
        light("gate_up", "SPOT", (gx + du * 1.4, gy - 12, 1), 14000, (1.0, 0.74, 0.46), 0.8, (gx, gy + 4, 34), 46)
    for du in (-24, -13, 14, 24, 33, 46):
        light("wall", "SPOT", (gx + du, gy - 7, 0.5), 2800, gold, 0.8, (gx + du, gy + 2, 7), 110)
    mx = at(1512, 235)
    for du in (-14, 6, 24):
        light("mary", "SPOT", (mx + du, 205, 12), 90000, gold, 2.0, (mx + du * 0.55, 238, 48), 70)
    for px, y in LAMPS:
        light("lamp", "POINT", (at(px, y), y - 0.7, 4.3), 420, (1.0, 0.70, 0.38), 0.3)
    for px, y in ((2000, 62), (2240, 44), (2500, 30)):
        light("house", "POINT", (at(px, y) - 4, y - 4, 4.6), 800, (1.0, 0.68, 0.36), 0.4)
    # the fighters' part of the square gets its own warm pool
    light("square", "SPOT", (0, 2, 13), 3300, (1.0, 0.76, 0.50), 2.5, (0, 11, 0), 125)


def main():
    a = sys.argv[1:]
    night = a[0] == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(night)
    b = Builder()
    barbican(b)
    city_wall(b)
    florian_gate(b)
    st_mary(b)
    houses(b, (1790, 118), (2640, 44), 5)
    houses(b, (-700, 92), (390, 150), 9, 3)
    carriage(b, at(1235, 29.5), 29.5, 6)
    pretzel_cart(b, at(1655, 28), 28)
    furniture(b)
    people(b)
    pigeons(b)
    for px, y in LAMPS:
        street_lamp(b, at(px, y), y)
    b._add("ground", [(-400, 10, 0), (400, 10, 0), (400, -420, 0), (-400, -420, 0)], [(0, 3, 2, 1)])
    b.finish(mats, "")
    trees(mats)
    lights(night)
    render("krakau_" + a[0], opt, 0.9 if night else 0.12)


if __name__ == "__main__":
    main()
