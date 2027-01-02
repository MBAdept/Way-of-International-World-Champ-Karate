"""Stage "Plaza in Sevilla": own model of the square in front of the cathedral
with the Giralda, by day and in the evening.

    /opt/bl/bin/python tools/stages/sevilla.py day|night [--scale 0.25] [--samples 48]

Writes build/stages/sevilla_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Same eye point as the fighters: they stand 5.5 m in front of
the camera, 200 px per metre, on canvas line 900.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, disc, leaves, pointed_arch, rect, round_arch  # noqa: E402

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
F, HORIZON, EYE = 1100.0, 660.0, 1.2          # px, canvas line, metres
LEFT, WIDTH, HEIGHT = -320, 2880, 1440         # part of the canvas the picture covers, enough for 21:9 and 4:3
rng = random.Random(5)


def at(px, dist):
    """World x of canvas column px at a distance."""
    return (px - 960.0) * dist / F


# ---------------------------------------------------------------------------
def giralda(b):
    """The tower. Local origin: middle of the front of its foot."""
    w = 17.0
    with b.push(0, -w / 2):
        b.box("brick", -w / 2, w / 2, -w / 2, w / 2, 0, 51)
        b.box("stone", -w / 2 - 0.5, w / 2 + 0.5, -w / 2 - 0.5, w / 2 + 0.5, 0, 3.0)
        for turn in (0, 90, -90):
            with b.push(turn=turn):
                f = w / 2
                for u in (-7.7, -2.9, 2.9, 7.7):                                   # flat strips that divide the face
                    b.box("brick", u - 0.55, u + 0.55, f - 0.1, f + 0.35, 3, 47)
                for z in (12.5, 21.5, 47, 50.4):
                    b.box("brick2", -w / 2 - 0.3, w / 2 + 0.3, f - 0.1, f + 0.55, z, z + 0.6)
                for i, z in enumerate((5.5, 14.5, 24, 32.5, 40.5)):                # window axis with balconies
                    for u in (-0.85, 0.85):
                        b.window((round_arch, 1.15, 4.2), u, z, "brick2", "dark", 0.25, 0.45, False, f)
                    b.box("brick2", -2.3, 2.3, f, f + 0.45, z + 5.0, z + 5.5)
                    b.box("stone", -2.2, 2.2, f, f + 1.2, z - 0.5, z - 0.1)
                    b.balustrade("stone", -2.2, 2.2, f + 1.2, z - 0.1, 1.0, 0.5, 0.2)
                for u in (-5.3, 5.3):                                              # lattice panels (sebka)
                    b.box("brick3", u - 1.75, u + 1.75, f, f + 0.08, 23.5, 45.5)
                    for k in range(-2, 12):
                        z = 23.5 + k * 2.0
                        for s in (1, -1):
                            a, c = (u - 1.75 * s, f + 0.14, z), (u + 1.75 * s, f + 0.14, z + 4.0)
                            lo, hi = max(0, (23.5 - z) / 4.0), min(1, (45.5 - z) / 4.0)
                            if hi > lo:
                                p = [tuple(a[i] + (c[i] - a[i]) * t for i in range(3)) for t in (lo, hi)]
                                b.bar("brick2", p[0], p[1], 0.3)
                    b.window((round_arch, 2.4, 5.0), u, 14.8, "brick2", "brick3", 0.3, 0.4, False, f)
                    b.window((round_arch, 0.9, 3.0), u, 6.5, "brick2", "dark", 0.25, 0.4, False, f)
                for k in range(9):                                                 # row of blind arches
                    b.window((round_arch, 1.1, 2.3), -7.0 + k * 1.75, 47.8, "brick2", "brick3", 0.2, 0.35, False, f)
        # belfry
        b.box("stone", -9.3, 9.3, -9.3, 9.3, 51, 52.2)
        b.box("cream", -7.9, 7.9, -7.9, 7.9, 52, 66)
        for turn in (0, 90, -90):
            with b.push(turn=turn):
                f = 7.9
                b.window((round_arch, 2.8, 9.6), 0, 53.2, "stone", "dark", 0.5, 0.6, False, f)
                for u in (-5.6, -2.9, 2.9, 5.6):
                    b.window((round_arch, 1.5, 6.4), u, 53.2, "stone", "dark", 0.3, 0.5, False, f)
                    b.frame("stone", disc(0.85), disc(0.55), f, f + 0.4, u, 61.6)
                    b.extrude("dark", disc(0.55), f, f + 0.08, u, 61.6)
                    b.cyl("bronze", u, f + 0.05, 56.6, 57.9, 0.62, 0.3, 10)
                b.cyl("bronze", 0, f + 0.1, 57.4, 59.8, 1.15, 0.5, 12)
                for u in (-7.4, -4.25, -1.75, 1.75, 4.25, 7.4):
                    b.box("stone", u - 0.3, u + 0.3, f, f + 0.6, 52.2, 64.4)
                b.box("stone", -8.6, 8.6, f - 0.2, f + 0.9, 64.4, 66)
                b.balustrade("cream", -8.4, 8.4, f + 0.6, 66, 1.6, 0.8)
        for u in (-8.1, 8.1):
            for v in (-8.1, 8.1):
                b.cyl("bronze", u, v, 66, 68.6, 0.45, 0.25, 8)
                b.ball("bronze", u, v, 69.4, 0.85, 1.2, 8)
                b.cyl("bronze", u, v, 70, 72.2, 0.2, 0.02, 6)
        # upper storeys
        b.box("cream", -5.2, 5.2, -5.2, 5.2, 66, 77)
        for turn in (0, 90, -90):
            with b.push(turn=turn):
                f = 5.2
                for u in (-3.0, 0, 3.0):
                    b.window((round_arch, 1.7, 6.0), u, 68.2, "stone", "dark", 0.3, 0.45, False, f)
                b.box("stone", -5.8, 5.8, f - 0.2, f + 0.7, 75.4, 77)
                b.balustrade("cream", -5.6, 5.6, f + 0.5, 77, 1.3, 0.7)
        for u in (-5.3, 5.3):
            for v in (-5.3, 5.3):
                b.cyl("bronze", u, v, 77, 80.4, 0.4, 0.04, 6)
        b.cyl("cream", 0, 0, 77, 85, 3.5, n=20)
        b.cyl("cream", 0, 0, 86, 91.5, 2.3, n=18)
        for r, z0, z1, n in ((3.6, 78.2, 84.2, 10), (2.35, 87, 90.8, 8)):
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n
                b.cyl("stone", r * math.cos(a), r * math.sin(a), z0, z1, 0.28, n=8)
                a = 2 * math.pi * k / n
                with b.push(r * 0.97 * math.sin(a), r * 0.97 * math.cos(a), z0 + 0.6, math.degrees(a)):
                    b.extrude("dark", round_arch(0.95, (z1 - z0) * 0.72), -0.2, 0.1)
        b.cyl("stone", 0, 0, 85, 86.1, 4.2, 3.9, 20)
        b.cyl("stone", 0, 0, 91.5, 92.3, 2.9, 2.7, 18)
        b.ball("brick2", 0, 0, 92.3, 2.4, 1.15, 16, True)
        b.ball("bronze", 0, 0, 95.6, 0.8, 1, 10)
        # weather vane: a figure with a round shield, own simple shape
        b.cyl("bronze", 0, 0, 96.2, 99.4, 0.95, 0.4, 10)
        b.ball("bronze", 0, 0, 99.6, 0.6, 1.3, 8)
        b.ball("bronze", 0, 0, 101.0, 0.42, 1.1, 8)
        b.bar("bronze", (0, 0, 99.9), (1.3, 0, 99.5), 0.22)
        b.extrude("bronze", disc(0.85, 12), -0.1, 0.1, 1.5, 99.5)
        b.bar("bronze", (-0.9, 0, 97.2), (-0.9, 0, 102.4), 0.14)


def flank(b, u0, u1):
    """Gothic side of the nave between u0 and u1: chapels, aisle, nave."""
    n = round((u1 - u0) / 11.5)
    d = (u1 - u0) / n
    b.box("stone", u0, u1, -14, 0, 0, 17)
    b.box("stone", u0, u1, -26, -13, 0, 27)
    b.box("stone", u0, u1, -44, -25, 0, 39)
    b.box("stone2", u0, u1, -0.1, 0.8, 0, 2.2)
    for v, z in ((0, 17), (-13, 27), (-25, 39)):
        b.box("stone2", u0, u1, v - 0.2, v + 0.5, z - 0.9, z)
        b.balustrade("stone2", u0, u1, v + 0.3, z, 1.5, 0.95)
    for i in range(n + 1):
        u = u0 + i * d
        b.box("stone2", u - 0.95, u + 0.95, -0.1, 2.0, 0, 13)
        b.box("stone2", u - 0.8, u + 0.8, -0.1, 1.3, 13, 17)
        b.pinnacle("stone2", u, 1.4, 17, 1.5, 9.5)
        b.pinnacle("stone2", u, -12.2, 27, 1.3, 8.0)
        b.pinnacle("stone2", u, -24.4, 39, 1.2, 7.0)
        for k in range(6):                                 # flying buttress as a flat arc
            t0, t1 = k / 6, (k + 1) / 6
            q = [(u, -1.2 - 11.4 * t, 19.5 + 9.5 * t + 1.6 * math.sin(t * math.pi)) for t in (t0, t1)]
            b.bar("stone2", q[0], q[1], 0.8)
            q = [(u, -13 - 12 * t, 28.5 + 7.5 * t + 1.6 * math.sin(t * math.pi)) for t in (t0, t1)]
            b.bar("stone2", q[0], q[1], 0.7)
        if i < n:
            m = u + d / 2
            b.window((pointed_arch, 4.4, 10.0), m, 4.6, "stone2", "glass", 0.5, 0.7)
            for x in (-0.75, 0.75):
                b.box("stone2", m + x - 0.12, m + x + 0.12, 0, 0.35, 4.6, 11.0)
            b.frame("stone2", disc(1.05), disc(0.75), 0, 0.35, m, 12.0)
            with b.push(0, -13):
                b.window((pointed_arch, 3.4, 6.2), m, 18.8, "stone2", "glass", 0.4, 0.6)
                b.box("stone2", m - 0.12, m + 0.12, 0, 0.3, 18.8, 24)
            with b.push(0, -25):
                b.window((pointed_arch, 4.2, 8.4), m, 28.6, "stone2", "glass", 0.4, 0.6)
                for x in (-0.7, 0.7):
                    b.box("stone2", m + x - 0.12, m + x + 0.12, 0, 0.3, 28.6, 34.5)


def transept(b, u):
    """Portal front between two spired turrets, crossing dome behind."""
    with b.push(u, 3.5):
        b.box("stone", -10, 10, -40, 0, 0, 40)
        b.extrude("stone", [(-10, 40), (10, 40), (0, 47)], -1.2, 0)
        b.bar("stone2", (-10.4, 0.2, 40), (0, 0.2, 47.6), 0.9)
        b.bar("stone2", (10.4, 0.2, 40), (0, 0.2, 47.6), 0.9)
        for k in range(4):                                  # stepped portal
            w = 10.4 - k * 1.5
            b.frame("stone2", pointed_arch(w, 15.5 - k * 1.3), pointed_arch(w - 1.2, 14.6 - k * 1.3), 0, 1.6 - k * 0.38, 0, 0)
        b.extrude("dark", pointed_arch(4.8, 10.4), 0, 0.12)
        b.box("wood", -2.2, 2.2, 0.1, 0.25, 0, 6.2)
        b.box("stone2", -9, 9, 0, 0.9, 17, 18)
        b.balustrade("stone2", -9, 9, 0.9, 18, 1.4, 0.9)
        b.frame("stone2", disc(5.0, 28), disc(4.2, 28), 0, 0.9, 0, 28)
        b.extrude("glass", disc(4.2, 28), 0, 0.15, 0, 28)
        for k in range(12):
            a = math.pi * k / 6
            b.bar("stone2", (1.1 * math.cos(a), 0.3, 28 + 1.1 * math.sin(a)), (4.2 * math.cos(a), 0.3, 28 + 4.2 * math.sin(a)), 0.3)
        b.frame("stone2", disc(1.3, 16), disc(0.9, 16), 0, 0.6, 0, 28)
        b.box("stone2", -10, 10, 0, 0.7, 36.6, 37.6)
        for k in range(9):
            b.window((pointed_arch, 1.2, 3.0), -7.2 + k * 1.8, 20.2, "stone2", "dark", 0.2, 0.4, False)
        for s in (-1, 1):
            b.cyl("stone2", s * 11, -0.6, 0, 45, 1.9, n=8, smooth=False)
            for z in (10, 18, 27, 37, 44):
                b.cyl("stone", s * 11, -0.6, z, z + 0.7, 2.25, n=8, smooth=False)
            b.cyl("stone2", s * 11, -0.6, 45, 57, 1.8, 0.05, 8, smooth=False)
            for k in range(6):
                b.ball("stone2", s * 11, -0.6, 46 + k * 1.8, 1.75 - k * 0.27, 0.35, 8)
            for a in range(8):
                t = math.pi * (a + 0.5) / 4
                b.pinnacle("stone2", s * 11 + 1.9 * math.cos(t), -0.4 + 1.9 * math.sin(t), 44.6, 0.5, 4.2)
    with b.push(u, -34):
        b.cyl("stone", 0, 0, 39, 50, 9, n=8, a0=22.5, a1=382.5, smooth=False)
        for a in range(8):
            t = math.pi * (a + 0.5) / 4
            b.pinnacle("stone2", 9 * math.cos(t), 9 * math.sin(t), 48, 1.3, 9)
        b.cyl("stone2", 0, 0, 50, 51, 9.6, n=8, a0=22.5, a1=382.5, smooth=False)
        b.ball("stone", 0, 0, 51, 7.6, 0.85, 16, True)
        b.cyl("stone2", 0, 0, 57, 61, 1.2, 0.9, 8)
        b.cyl("stone2", 0, 0, 61, 64, 1.0, 0.05, 8)


def royal_chapel(b, u):
    """Round apse with half columns, crowned by a dome."""
    with b.push(u, -4):
        for z0, z1, r in ((0, 14, 12.4), (14, 27, 12)):
            b.cyl("cream", 0, 0, z0, z1, r, n=40)
            b.cyl("stone2", 0, 0, z1 - 1.3, z1, r + 0.9, n=40)
            b.cyl("stone2", 0, 0, z1 - 2.4, z1 - 1.9, r + 0.4, n=40)
            for k in range(13):
                a = math.radians(8 + k * 164 / 12)
                b.cyl("stone2", (r + 0.2) * math.cos(a), (r + 0.2) * math.sin(a), z0 + (2.2 if z0 == 0 else 0.8), z1 - 1.3, 0.55, 0.48, 10)
            for k in range(12):
                deg = 8 + (k + 0.5) * 164 / 12
                a = math.radians(deg)
                with b.push(r * math.cos(a), r * math.sin(a), z0 + 3.4, 90 - deg):
                    b.window((round_arch, 1.7, 6.4), 0, 0, "stone2", "dark" if k % 2 else "brick3", 0.3, 0.4)
        b.cyl("stone2", 0, 0, 0, 2.2, 13.2, n=40)
        for k in range(26):
            a = math.radians(4 + k * 172 / 25)
            b.cyl("stone2", 12.4 * math.cos(a), 12.4 * math.sin(a), 27, 28.6, 0.25, n=6)
        for k in range(9):
            a = math.radians(6 + k * 168 / 8)
            b.pinnacle("stone2", 12.4 * math.cos(a), 12.4 * math.sin(a), 27, 0.9, 5.5)
        b.cyl("stone2", 0, 0, 28.5, 28.9, 12.7, n=40)
        b.cyl("cream", 0, -4, 27, 35, 8.6, n=32)
        for k in range(11):
            deg = 10 + k * 16
            a = math.radians(deg)
            with b.push(8.6 * math.cos(a), -4 + 8.6 * math.sin(a), 29, (90 - deg)):
                b.window((round_arch, 1.2, 4.0), 0, 0, "stone2", "glass", 0.25, 0.3, False)
        b.cyl("stone2", 0, -4, 35, 36, 9.3, n=32)
        b.ball("tile", 0, -4, 36, 8.6, 0.95, 32, True)
        for k in range(12):
            a = math.pi * k / 12
            for t in range(8):
                p = [(8.75 * math.cos(q) * math.cos(a), -4 + 8.75 * math.cos(q) * math.sin(a), 36 + 8.3 * math.sin(q))
                     for q in (math.pi * t / 8, math.pi * (t + 1) / 8)]
                b.bar("stone2", p[0], p[1], 0.35)
        b.cyl("cream", 0, -4, 43.6, 48.5, 1.8, n=12)
        b.cyl("stone2", 0, -4, 48.5, 49, 2.2, n=12)
        b.ball("stone2", 0, -4, 49, 1.8, 1.0, 12, True)
        b.cyl("bronze", 0, -4, 50.6, 53.5, 0.18, 0.05, 6)


def cathedral(b):
    b.m = Matrix.Translation((at(1392, 185), 185, 0)) @ Matrix.Rotation(math.radians(-7), 4, "Z")
    giralda(b)
    b.box("stone", -30, -8, -22, -7, 0, 22)
    b.balustrade("stone2", -30, -8.5, -6.8, 22, 1.4, 0.9)
    for u in (-12, -16.5):
        b.window((pointed_arch, 2.4, 7), u, 8, "stone2", "glass", 0.4, 0.5, True, -7)
    royal_chapel(b, -29)
    flank(b, -92, -42)
    transept(b, -103)
    flank(b, -172, -114)
    # low wall and orange court on the other side of the tower
    b.box("stone", 8.5, 60, -16, -6, 0, 15)
    for i in range(18):
        x = 10 + i * 2.9
        b.extrude("stone2", [(x - 0.9, 0), (x + 0.9, 0), (x + 0.9, 1.0), (x + 0.45, 1.0), (x + 0.45, 1.9), (x - 0.45, 1.9), (x - 0.45, 1.0), (x - 0.9, 1.0)],
                  -7, -6.1, 0, 15)
    for i in range(7):
        b.window((round_arch, 2.6, 7.5), 14 + i * 6.8, 3, "stone2", "dark", 0.5, 0.5, True, -6)
    b.m = Matrix.Identity(4)


def wall_of(b, x0, y0, x1, y1):
    """Frame along a house front from (x0, y0) to (x1, y1), seen from the square."""
    L = math.hypot(x1 - x0, y1 - y0)
    b.m = Matrix.Translation((x0, y0, 0)) @ Matrix.Rotation(math.atan2(y1 - y0, x1 - x0), 4, "Z")
    return L


def french_window(b, u, z, w, h, trim, shutter, v=0.0, balcony=True):
    b.window((rect, w, h), u, z, trim, "glass", 0.28, 0.22, not balcony, v)
    b.box(trim, u - 0.05, u + 0.05, v, v + 0.12, z, z + h)
    b.box(trim, u - w / 2, u + w / 2, v, v + 0.12, z + h * 0.62, z + h * 0.62 + 0.09)
    for s in (-1, 1):
        if shutter:
            x = u + s * (w / 2 + 0.32 + w * 0.24)
            b.box(shutter, x - w * 0.24, x + w * 0.24, v, v + 0.12, z, z + h)
    if balcony:
        b.box(trim, u - w * 0.85, u + w * 0.85, v, v + 0.75, z - 0.2, z)
        for k in range(9):
            x = u - w * 0.8 + k * w * 0.2
            b.box("iron", x - 0.025, x + 0.025, v + 0.68, v + 0.73, z, z + 1.0)
        for zz in (0.08, 0.98):
            b.box("iron", u - w * 0.82, u + w * 0.82, v + 0.66, v + 0.75, z + zz, z + zz + 0.06)


def palace(b):
    """Archbishop's palace: red-ochre front with pale stone, right of the square."""
    L = wall_of(b, at(1640, 142), 142, at(2520, 50), 50)
    H = 16.5
    b.box("red", 0, L, -12, 0, 0, H)
    b.box("pale", 0, L, 0, 0.35, 0, 1.5)
    for z in (6.2, 11.6):
        b.box("pale", 0, L, 0, 0.3, z, z + 0.45)
    b.box("pale", -0.4, L, -0.2, 0.9, H - 0.7, H)
    b.extrude("tile", [(-0.6, H), (L, H), (L, H + 0.25), (-0.6, H + 0.25)], -12, 1.3)
    for k in range(int(L / 0.6)):
        b.bar("tile", (k * 0.6, 1.35, H + 0.28), (k * 0.6, -5.8, H + 2.75), 0.22)
    b.roof("tile", -0.6, L, [(1.3, H + 0.2), (-6, H + 2.75), (-13, H + 0.2)])
    n = 15
    d = L / n
    for i in range(n + 1):
        b.box("pale", i * d - 0.38, i * d + 0.38, 0, 0.28, 1.5, H - 0.7)
    for i in range(n):
        u = (i + 0.5) * d
        if i in (6, 7, 8):
            continue
        french_window(b, u, 2.2, 1.7, 2.9, "pale", None, 0, False)
        for k in range(6):
            b.box("iron", u - 0.75 + k * 0.3 - 0.03, u - 0.75 + k * 0.3 + 0.03, 0.2, 0.32, 2.2, 5.1)
        french_window(b, u, 7.2, 1.7, 3.2, "pale", "green")
        french_window(b, u, 12.5, 1.5, 2.1, "pale", "green", 0, False)
    u = 7.5 * d                                              # baroque portal
    b.box("pale", u - 1.45 * d, u + 1.45 * d, 0, 0.6, 0, H + 1.2)
    b.extrude("pale", [(-1.5 * d, 0), (1.5 * d, 0), (0.6 * d, 1.5), (0, 3.4), (-0.6 * d, 1.5)], -0.4, 0.8, u, H + 1.0)
    for s in (-1, 1):
        for x in (0.95, 1.25):
            b.cyl("pale", u + s * x * d, 0.95, 0.8, 7.4, 0.34, 0.28, 12)
            b.cyl("pale", u + s * x * d, 0.85, 8.6, 14, 0.28, 0.24, 12)
        b.ball("pale", u + s * 1.35 * d, 0.3, H + 2.6, 0.5, 1.4, 10)
    b.box("pale", u - 1.5 * d, u + 1.5 * d, 0, 1.5, 7.4, 8.5)
    b.box("pale", u - 1.5 * d, u + 1.5 * d, 0, 1.3, 14, 14.9)
    b.window((round_arch, 3.4, 5.6), u, 0.2, "pale", "wood", 0.4, 0.9, False, 0.5)
    french_window(b, u, 9.0, 2.0, 3.8, "pale", None, 0.6)
    b.frame("pale", disc(1.0), disc(0.7), 0.5, 0.9, u, 16.2)
    b.extrude("dark", disc(0.7), 0.5, 0.66, u, 16.2)
    b.m = Matrix.Identity(4)


def houses(b):
    """White and yellow town houses, left of the square."""
    L = wall_of(b, at(-620, 48), 48, at(330, 150), 150)
    r = random.Random(11)
    u = 0.0
    walls = ["white", "albero", "white", "rose", "white", "albero", "white", "white"]
    i = 0
    while u < L - 4:
        w = min(L - u, r.uniform(9.5, 14.5))
        h = r.choice([9.6, 11.4, 12.6, 13.4])
        wall = walls[i % len(walls)]
        trim = "albero" if wall == "white" else "white"
        b.box(wall, u, u + w, -10, 0, 0, h)
        b.box(trim, u, u + w, 0, 0.12, 0, 1.0)
        b.box(trim, u, u + w, 0, 0.35, h - 0.4, h)
        b.box("tile", u - 0.1, u + w + 0.1, -4, 0.7, h, h + 0.22)
        for k in range(int(w / 0.55)):
            b.bar("tile", (u + 0.2 + k * 0.55, 0.75, h + 0.22), (u + 0.2 + k * 0.55, -4.8, h + 2.05), 0.2)
        b.roof("tile", u, u + w, [(0.7, h + 0.15), (-5, h + 2.05), (-10, h + 0.15)])
        n = 3 if w < 12 else 4
        floors = 3 if h > 10 else 2
        for q in range(n):
            x = u + (q + 0.5) * w / n
            if q == i % n:
                b.window((round_arch, 1.7, 3.0), x, 0.1, trim, "wood", 0.25, 0.25, False)
            else:
                french_window(b, x, 1.2, 1.2, 1.9, trim, None, 0, False)
                for k in range(5):
                    b.box("iron", x - 0.55 + k * 0.275 - 0.025, x - 0.55 + k * 0.275 + 0.025, 0.2, 0.3, 1.2, 3.1)
            for fl in range(1, floors):
                z = 0.4 + fl * (h - 0.6) / floors
                french_window(b, x, z, 1.15, 2.2, trim, "green" if (i + q) % 3 else None)
                if (i * 3 + q + fl) % 2 == 0:
                    for k in range(7):
                        b.ball("bloom" if k % 2 else "leaf", x - 0.85 + k * 0.28, 0.75, z + 0.15 + 0.1 * (k % 3), 0.2, 1, 6)
        u += w
        i += 1
    b.m = Matrix.Identity(4)


def lantern(b, x, y):
    """Fountain with the big street lantern in the middle of the square."""
    with b.push(x, -y):
        b.cyl("pale", 0, 0, 0, 0.25, 3.5, n=8, a0=22.5, a1=382.5, smooth=False)
        b.cyl("pale", 0, 0, 0.25, 0.95, 2.7, 2.8, 8, 22.5, 382.5, False)
        b.cyl("pale", 0, 0, 0.95, 1.1, 3.0, 3.0, 8, 22.5, 382.5, False)
        b.cyl("water", 0, 0, 1.06, 1.12, 2.5, 2.5, 8, 22.5, 382.5, False)
        b.box("pale", -0.95, 0.95, -0.95, 0.95, 0.9, 2.5)
        b.box("pale", -1.1, 1.1, -1.1, 1.1, 2.5, 2.75)
        for s in (-1, 1):
            b.cyl("pale", s * 1.35, 0.0, 1.7, 1.95, 0.25, 0.6, 12)
            b.cyl("pale", s * 0.0, 1.35, 1.7, 1.95, 0.25, 0.6, 12)
            for k in range(5):
                t0, t1 = k / 5, (k + 1) / 5
                p = [(s * (1.5 + 0.8 * t), 0, 2.0 + 0.35 * math.sin(t * 2.4) - 0.95 * t * t) for t in (t0, t1)]
                b.bar("spray", p[0], p[1], 0.06)
        b.ball("pale", 0, 0.95, 2.05, 0.36, 1.15, 10)
        b.cyl("pale", 0, 0, 2.75, 3.3, 0.7, 0.4, 12)
        b.cyl("iron", 0, 0, 3.3, 6.9, 0.17, 0.11, 10)
        for z, r in ((3.4, 0.36), (4.2, 0.26), (5.3, 0.24), (6.2, 0.2)):
            b.ball("iron", 0, 0, z, r, 0.7, 10)
        for a in (0, 90, 180, 270):
            t = math.radians(a + 25)
            cu, cv = math.cos(t), math.sin(t)
            pts = [(0, 5.2), (0.5, 5.0), (1.05, 5.15), (1.4, 5.55)]
            for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
                b.bar("iron", (cu * r0, cv * r0, z0), (cu * r1, cv * r1, z1), 0.09)
            head(b, 1.4 * cu, 1.4 * cv, 5.6, 0.8)
        head(b, 0, 0, 6.9, 1.15)


def head(b, u, v, z, s):
    """Glass lantern."""
    b.cyl("iron", u, v, z, z + 0.1 * s, 0.24 * s, n=6)
    b.cyl("lamp", u, v, z + 0.1 * s, z + 0.85 * s, 0.22 * s, 0.4 * s, 6, smooth=False)
    b.cyl("iron", u, v, z + 0.85 * s, z + 1.2 * s, 0.48 * s, 0.1 * s, 6, smooth=False)
    b.ball("iron", u, v, z + 1.25 * s, 0.1 * s, 1.2, 6)


def street_lamp(b, x, y):
    with b.push(x, -y):
        b.cyl("iron", 0, 0, 0, 0.7, 0.24, 0.14, 8)
        b.cyl("iron", 0, 0, 0.7, 4.0, 0.08, 0.06, 8)
        b.ball("iron", 0, 0, 1.4, 0.14, 0.7, 8)
        head(b, 0, 0, 4.0, 1.0)


def posts(b):
    """Old columns with chains in front of the cathedral."""
    P = [(at(330 + k * 76, 118), 118 + 0.6 * k) for k in range(13)]
    for x, y in P:
        b.cyl("stone2", x, -y, 0, 2.1, 0.32, 0.27, 10)
        b.box("stone2", x - 0.4, x + 0.4, -y - 0.4, -y + 0.4, 2.1, 2.35)
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        q = [(x0 + (x1 - x0) * t, -(y0 + (y1 - y0) * t), 1.75 - 0.75 * 4 * t * (1 - t)) for t in [k / 8 for k in range(9)]]
        for p0, p1 in zip(q, q[1:]):
            b.bar("iron", p0, p1, 0.12)


def terrace(b):
    """Tables with parasols in front of the palace."""
    r = random.Random(3)
    for px, y in ((1700, 60), (1840, 52), (1950, 60), (2085, 46), (2230, 52), (2400, 44)):
        x = at(px, y)
        b.cyl("iron", x, -y, 0, 2.6, 0.04, n=6)
        b.cyl("cloth" if r.random() < 0.6 else "cloth2", x, -y, 2.15, 2.95, 1.75, 0.05, 8, 0, 360, False)
        b.cyl("pale", x, -y, 0.7, 0.76, 0.5, n=12)
        for a in (0.5, 2.4, 4.4):
            u, v = x + 1.0 * math.cos(a), -y + 1.0 * math.sin(a)
            b.box("wood", u - 0.22, u + 0.22, v - 0.22, v + 0.22, 0.4, 0.46)
            b.box("wood", u - 0.22, u + 0.22, v - 0.24, v - 0.2, 0.46, 0.95)
            for s in (-0.18, 0.18):
                b.box("wood", u + s - 0.02, u + s + 0.02, v - 0.02, v + 0.02, 0, 0.42)


def person(b, x, y, turn, r):
    """Simple standing spectator, about 1.7 m."""
    tone = r.choice(["skin1", "skin1", "skin2"])
    hair = r.choice(["hair1", "hair1", "hair2", "hair3"])
    h = r.uniform(0.93, 1.06)
    kind = r.random()
    with b.push(x, -y, 0, turn):
        if kind < 0.42:                                 # dress with flounces
            c = r.choice(["dress1", "dress2", "dress3"])
            b.cyl(c, 0, 0, 0.42 * h, 1.05 * h, 0.27, 0.15, 12)
            for z, q in ((0.10, 0.44), (0.24, 0.38), (0.36, 0.32)):
                b.cyl("dress4" if z == 0.24 else c, 0, 0, z * h, (z + 0.17) * h, q, q * 0.72, 12)
            b.cyl(c, 0, 0, 1.03 * h, 1.42 * h, 0.15, 0.19, 10)
            b.ball(hair, 0, -0.09, 1.62 * h, 0.13, 1, 8)
            b.ball("bloom", 0.09, 0.0, 1.70 * h, 0.05, 1, 6)
            sleeve = c
        else:
            top = r.choice(["shirt1", "shirt2", "shirt3", "shirt4"])
            leg = r.choice(["trousers1", "trousers2"])
            for s in (-0.09, 0.09):
                b.cyl(leg, s, 0, 0.04, 0.88 * h, 0.075, 0.1, 8)
                b.box("hair1", s - 0.06, s + 0.06, -0.08, 0.17, 0, 0.08)
            b.cyl(top, 0, 0, 0.84 * h, 1.42 * h, 0.17, 0.22, 10)
            if kind > 0.8:
                b.cyl("straw", 0, 0, 1.70 * h, 1.73 * h, 0.24, 0.24, 12)
                b.cyl("straw", 0, 0, 1.72 * h, 1.84 * h, 0.13, 0.11, 10)
            sleeve = top
        b.cyl(tone, 0, 0, 1.40 * h, 1.5 * h, 0.06, n=8)
        b.ball(tone, 0, 0.01, 1.60 * h, 0.105, 1.2, 10)
        b.ball(hair, 0, -0.045, 1.665 * h, 0.112, 1.0, 10)
        crossed = r.random() < 0.5
        for s in (-1, 1):
            elbow = (s * 0.29, 0.02, 1.10 * h)
            hand = (s * -0.02, 0.24, 1.18 * h) if crossed else (s * 0.27, 0.12, 0.84 * h)
            b.bar(sleeve, (s * 0.2, 0, 1.38 * h), elbow, 0.09)
            b.bar(tone, elbow, hand, 0.07)


def people(b):
    """Small groups at the edge of the square, looking at the fight."""
    r = random.Random(21)
    for px, y, n in ((-190, 27, 3), (60, 31, 4), (330, 38, 3), (735, 46, 4), (905, 62, 3), (1120, 52, 4), (1300, 44, 3),
                     (1560, 36, 4), (1830, 31, 3), (2060, 27, 4), (2420, 25, 3)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.62, 0.85)
            d = y + r.uniform(-0.8, 0.8)
            person(b, x, d, math.degrees(math.atan2(x, d)) * -1 + r.uniform(-25, 25), r)


# ---------------------------------------------------------------------------
def trees(mats):
    col = bpy.context.scene.collection

    def crown(r):
        """Point on the outside of a lumpy ball."""
        while True:
            p = [r.uniform(-1, 1) for _ in range(3)]
            q = math.sqrt(sum(c * c for c in p))
            if 0.55 < q <= 1:
                break
        a = math.atan2(p[1], p[0])
        k = 1.35 * (1 + 0.13 * math.sin(3 * a + 5 * p[2])) / q * (q ** 0.4)
        return (p[0] * k, p[1] * k, p[2] * k * 0.92 + 3.15), p

    leaf = leaves("orange_leaves", mats["leaf"], 5200, 0.17, crown)
    core = Builder()
    core.ball("core", 0, 0, 3.15, 1.12, 0.92, 14)
    core.cyl("bark", 0, 0, 0, 2.6, 0.13, 0.1, 8)
    core.cyl("pale", 0, 0, 0, 0.16, 0.75, 0.75, 16)
    r = random.Random(7)
    for _ in range(46):
        (x, y, z), _o = crown(r)
        core.ball("fruit", x * 1.0, -y * 1.0, z, 0.1, 1, 6)
    names = set(bpy.data.objects.keys())
    core.finish(mats, "tree_")
    first = [o for o in bpy.data.objects if o.name not in names]
    first.append(bpy.data.objects.new("tree_leaves", leaf))
    col.objects.link(first[-1])
    spots = [(-560, 30), (-270, 33), (-60, 38), (110, 45), (225, 56), (310, 70), (372, 88),
             (1475, 96), (1530, 78), (1610, 90), (2330, 30), (2620, 27), (1745, 104), (1880, 90)]
    for k, (px, y) in enumerate(spots):
        s = r.uniform(0.95, 1.2)
        M = Matrix.Translation((at(px, y), y, 0)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(s, 4)
        for o in first:
            if k == 0:
                o.matrix_world = M
            else:
                c = o.copy()
                c.matrix_world = M
                col.objects.link(c)
    # palms
    V, Fc = [], []
    for k in range(34):
        a = 2.4 * k
        up = 1.15 - 1.75 * (k / 34)
        prev = None
        for j in range(12):
            t = j / 11
            d = 3.7 * t
            z = up * d - 0.27 * d * d
            c = (math.cos(a) * d * 0.92, math.sin(a) * d * 0.92, z)
            side = (-math.sin(a), math.cos(a))
            w = 0.62 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) + 0.03
            for s in (-1, 1):
                o = len(V)
                if prev:
                    p = prev
                    V += [p, (p[0] + side[0] * s * w, p[1] + side[1] * s * w, p[2] - 0.45 * w - 0.05), (c[0] * 0.98, c[1] * 0.98, c[2] * 0.98)]
                    Fc.append((o, o + 1, o + 2))
            prev = c
    me = bpy.data.meshes.new("palm")
    me.from_pydata(V, [], Fc)
    me.materials.append(mats["palm"])
    b = Builder()
    for px, y, h in ((420, 135, 15), (455, 150, 17.5), (520, 160, 14), (1540, 150, 14.5), (-120, 62, 11.5), (2060, 128, 15)):
        x = at(px, y)
        b.cyl("bark", x, -y, 0, h, 0.34, 0.24, 9)
        for s in (0, 1):
            o = bpy.data.objects.new("palm", me)
            o.matrix_world = Matrix.Translation((x, y, h)) @ Matrix.Rotation(px + 1.1 * s, 4, "Z") @ Matrix.Scale(1.0 - 0.12 * s, 4)
            col.objects.link(o)
    b.finish(mats, "palmtrunk_")


def paving(N, L, geo, col):
    """Stone slabs with darker cobble bands every six metres."""
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Color1"].default_value = (1.06, 1.03, 0.98, 1)
    br.inputs["Color2"].default_value = (0.80, 0.79, 0.78, 1)
    br.inputs["Mortar"].default_value = (0.52, 0.48, 0.44, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.013
    br.inputs["Brick Width"].default_value = 0.9
    br.inputs["Row Height"].default_value = 0.45
    L.new(geo.outputs["Position"], br.inputs["Vector"])
    mx = N.new("ShaderNodeMixRGB")
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 1.0
    L.new(col, mx.inputs[1])
    L.new(br.outputs["Color"], mx.inputs[2])
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    masks = []
    for axis, shift in (("X", 3.0), ("Y", 1.4)):
        add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.inputs[1].default_value = shift + 600.0
        L.new(sep.outputs[axis], add.inputs[0])
        mod = N.new("ShaderNodeMath"); mod.operation = "MODULO"; mod.inputs[1].default_value = 6.0
        L.new(add.outputs[0], mod.inputs[0])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.6
        L.new(mod.outputs[0], lt.inputs[0])
        masks.append(lt.outputs[0])
    either = N.new("ShaderNodeMath"); either.operation = "MAXIMUM"
    L.new(masks[0], either.inputs[0]); L.new(masks[1], either.inputs[1])
    vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 7.0
    L.new(geo.outputs["Position"], vor.inputs["Vector"])
    vr = N.new("ShaderNodeValToRGB")
    vr.color_ramp.elements[0].color = (0.38, 0.27, 0.19, 1)
    vr.color_ramp.elements[1].color = (0.20, 0.14, 0.10, 1)
    vr.color_ramp.elements[1].position = 0.62
    L.new(vor.outputs["Distance"], vr.inputs["Fac"])
    band = N.new("ShaderNodeMixRGB")
    L.new(either.outputs[0], band.inputs[0]); L.new(mx.outputs[0], band.inputs[1]); L.new(vr.outputs["Color"], band.inputs[2])
    return band.outputs[0]


def materials(night):
    M = Materials((0.055, 0.085, 0.19) if night else (0.42, 0.56, 0.78), 900 if night else 1500)
    M.make("stone", (0.60, 0.47, 0.31), streaks=0.35, vary=0.2, bump=0.15)
    M.make("stone2", (0.68, 0.55, 0.38), streaks=0.25, vary=0.16)
    M.make("cream", (0.70, 0.55, 0.36), streaks=0.25)
    M.make("brick", (0.58, 0.36, 0.21), streaks=0.2, vary=0.16, scale=0.6)
    M.make("brick2", (0.66, 0.44, 0.27), vary=0.12)
    M.make("brick3", (0.45, 0.26, 0.15), vary=0.12)
    M.make("dark", (0.045, 0.035, 0.035))
    warm = (1.0, 0.56, 0.18)
    M.make("glass", (0.05, 0.06, 0.08), rough=0.25, emit=warm if night else None, power=0.62 if night else 0.0)
    M.make("bronze", (0.13, 0.17, 0.13), rough=0.5)
    M.make("wood", (0.16, 0.08, 0.04))
    M.make("tile", (0.42, 0.17, 0.09), vary=0.35, scale=2.0)
    M.make("red", (0.44, 0.13, 0.07), streaks=0.25)
    M.make("pale", (0.66, 0.58, 0.45), streaks=0.2)
    M.make("green", (0.05, 0.13, 0.08))
    M.make("white", (0.74, 0.71, 0.64), streaks=0.15, vary=0.06)
    M.make("albero", (0.72, 0.43, 0.10), streaks=0.15, vary=0.1)
    M.make("rose", (0.62, 0.30, 0.20), streaks=0.15, vary=0.1)
    M.make("iron", (0.02, 0.022, 0.025), rough=0.45)
    M.make("leaf", (0.085, 0.19, 0.04), rough=0.55, vary=0.45, scale=3.0)
    M.make("core", (0.015, 0.035, 0.01))
    M.make("palm", (0.09, 0.15, 0.04), vary=0.4, scale=2.0)
    M.make("bark", (0.17, 0.12, 0.08), vary=0.35, scale=4.0)
    M.make("fruit", (0.85, 0.27, 0.015), rough=0.5, vary=0.05)
    M.make("bloom", (0.70, 0.04, 0.08), vary=0.2)
    M.make("water", (0.05, 0.13, 0.15), rough=0.08)
    M.make("spray", (0.8, 0.88, 0.92), rough=0.3)
    for n, c in (("skin1", (0.50, 0.29, 0.18)), ("skin2", (0.30, 0.16, 0.09)), ("hair1", (0.02, 0.015, 0.013)),
                 ("hair2", (0.09, 0.045, 0.02)), ("hair3", (0.35, 0.33, 0.30)), ("dress1", (0.55, 0.03, 0.03)),
                 ("dress2", (0.03, 0.10, 0.28)), ("dress3", (0.62, 0.33, 0.04)), ("dress4", (0.78, 0.74, 0.68)),
                 ("shirt1", (0.72, 0.70, 0.66)), ("shirt2", (0.10, 0.20, 0.33)), ("shirt3", (0.32, 0.10, 0.08)),
                 ("shirt4", (0.20, 0.28, 0.16)), ("trousers1", (0.05, 0.055, 0.075)), ("trousers2", (0.26, 0.20, 0.13)),
                 ("straw", (0.66, 0.50, 0.26))):
        M.make(n, c, vary=0.08)
    M.make("cloth", (0.70, 0.62, 0.48), vary=0.05)
    M.make("cloth2", (0.52, 0.07, 0.05), vary=0.05)
    M.make("lamp", (0.85, 0.8, 0.65), rough=0.3, emit=(1.0, 0.68, 0.30), power=16.0 if night else 0.25)
    M.make("ground", (0.52, 0.41, 0.28), rough=0.42 if night else 0.85, vary=0.2, scale=0.5, extra=paving)
    return M


def light(name, kind, loc, power, color, size=1.0, aim=None, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = power, color
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    if kind == "AREA":
        ld.size = size
    if spot:
        ld.spot_size, ld.spot_blend = math.radians(spot), 0.8
    o = bpy.data.objects.new(name, ld)
    o.location = loc
    if aim is not None:
        from mathutils import Vector
        o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def lights(night):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    if not night:
        bg.inputs[0].default_value = (0.50, 0.68, 1.0, 1)
        bg.inputs[1].default_value = 0.42
        s = light("sun", "SUN", (0, 0, 50), 5.2, (1.0, 0.80, 0.55), aim=(0.66, 0.74, 49.46))
        s.data.angle = math.radians(0.6)
        return
    bg.inputs[0].default_value = (0.10, 0.17, 0.42, 1)
    bg.inputs[1].default_value = 0.42
    s = light("moon", "SUN", (0, 0, 50), 0.16, (0.55, 0.68, 1.0), aim=(-0.5, 0.7, 49.3))
    s.data.angle = math.radians(2)
    gold = (1.0, 0.60, 0.26)
    tx = at(1392, 185)
    for du in (-14, 14):                                     # tower
        light("tower", "SPOT", (tx + du, 157, 1), 82000, gold, 1.5, (tx, 191, 42), 62)
        light("tower_up", "SPOT", (tx + du, 150, 1), 95000, (1.0, 0.70, 0.38), 1.5, (tx, 191, 80), 42)
    for px in range(330, 1330, 105):                         # cathedral
        x = at(px, 175)
        light("wall", "SPOT", (x, 158, 0.6), 17500, gold, 1.5, (x + 1, 188, 17), 95)
    for px in range(420, 1320, 180):
        x = at(px, 194)
        light("nave", "POINT", (x, 196, 21), 2600, gold, 1.0)
    for px, y, o in ((1755, 118, 5), (1960, 92, 5), (2200, 66, 5), (2500, 48, 4)):
        near = px == 1960                                    # past the tree that stands there
        light("palace", "SPOT", (at(px, y) + (1 if near else -12), y - (1 if near else 8), 0.8), 3000 if near else 7000,
              (1.0, 0.64, 0.32), 0.8, (at(px, y) + 4, y + 6, 9), 100)
    for px, y in ((-260, 62), (0, 82), (170, 108), (280, 130)):
        light("house", "POINT", (at(px, y) + 6, y - 4, 4.6), 900, (1.0, 0.66, 0.34), 0.4)
    light("fountain", "POINT", (at(585, 44), 43.0, 6.2), 900, (1.0, 0.68, 0.34), 0.5)
    # the fighters' part of the square gets its own warm pool
    light("square", "SPOT", (0, 2, 13), 3300, (1.0, 0.74, 0.46), 2.5, (0, 11, 0), 125)


def render(name, opt, exposure):
    """Picture of the scene from the eye point of the game -> build/stages/<name>.png."""
    scale, samples = float(opt.get("--scale", 1)), int(opt.get("--samples", 48))
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    co.location = (0, 0, EYE)
    co.rotation_euler = (math.radians(90), 0, 0)
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 36.0
    cam.lens = 36.0 * F / WIDTH
    cam.shift_x = ((LEFT + WIDTH / 2) - 960.0) / WIDTH
    cam.shift_y = (HORIZON - HEIGHT / 2) / WIDTH
    cam.clip_end = float(opt.get("--front", 2000))          # only what is nearer than that
    r = sc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = WIDTH, HEIGHT, round(scale * 100)
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    c = sc.cycles
    c.device, c.samples, c.use_denoising = "CPU", samples, True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 2, 2
    c.sample_clamp_indirect = 4.0
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = exposure
    if "--threads" in opt:
        r.threads_mode, r.threads = "FIXED", int(opt["--threads"])
    out = os.path.join(REPO, "build", "stages")
    os.makedirs(out, exist_ok=True)
    r.filepath = os.path.join(out, "%s%s.png" % (name, "" if scale == 1 else "_small"))
    bpy.ops.render.render(write_still=True)
    print("rendered", r.filepath)


def main():
    a = sys.argv[1:]
    night = a[0] == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(night)
    b = Builder()
    cathedral(b)
    palace(b)
    houses(b)
    posts(b)
    terrace(b)
    people(b)
    lantern(b, at(585, 44), 44)
    for px, y in ((1420, 70), (1580, 52), (355, 62), (150, 36), (2150, 34)):
        street_lamp(b, at(px, y), y)
    b._add("ground", [(-400, 10, 0), (400, 10, 0), (400, -420, 0), (-400, -420, 0)], [(0, 3, 2, 1)])
    b.finish(mats, "")
    trees(mats)
    lights(night)
    render("sevilla_" + a[0], opt, 0.9 if night else 0.12)


if __name__ == "__main__":
    main()
