"""Backdrop for the endurance matches in Istanbul: the square before the Hagia
Sophia with its domes, buttresses and four minarets. In front of it the big
fountain, beds of tulips, Judas trees; on the left a row of old wooden houses, on
the right the fountain house of a sultan with its wide eaves, far behind it the
outline of a second mosque. On the square a stall with lamps of coloured glass, a
simit cart, a tree full of blue glass eyes, musicians under an awning, old marble
from the first church, and cats everywhere. Three moods: a day when the
Judas trees bloom, an evening in May, a winter night in the snow. Drawn together for the game, not true to scale.

    /opt/bl/bin/python tools/stages/istanbul.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/istanbul_<time>.png (transparent where the sky is) and
istanbul_<time>_points.json (lamps, jets of the fountain, lower edge of the sky).
paint.py adds the sky and the brushwork.
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sakkara  # noqa: E402
from bryggen import chain, citizen, legs  # noqa: E402
from build3d import Builder, Materials, disc, leaves, round_arch  # noqa: E402
from copacabana import math_node, ramp_node  # noqa: E402
from dojo import grow, limb, put  # noqa: E402
from krakau import ring  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import arms, head, rug  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import gull, sky_edge, visitor  # noqa: E402

CHURCH = (at(985, 140), 140.0, 14.0)               # middle of the great dome, direction
BASIN = (0.0, 39.0, 8.6)                           # the fountain: middle, radius
LAMPS = (168, 13.4)                                # stall with the glass lamps
BAND = (1688, 14.8)
TREE = (1372, 13.2)                                # the one with the glass eyes
SULTAN = (1752, 33.0)

sakkara.HANDS.update({"saz": ((0.50, 0.25, 1.24), (-0.12, 0.33, 1.05)), "klarnet": ((0.03, 0.34, 1.22), (-0.02, 0.28, 1.36)), "kanun": ((0.16, 0.36, 1.02), (-0.16, 0.36, 1.02)),
                      "warm": ((0.10, 0.40, 1.10), (-0.10, 0.40, 1.10)), "throw": ((0.34, -0.10, 1.66), (-0.30, 0.20, 1.20))})


# ---------------------------------------------------------------------------
# domes, windows, minarets; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
def cap(b, u, v, z, R, h, a0=0.0, a1=360.0, n=48, rows=10, ribs=24, mat="lead"):
    """Dome or half dome covered with lead, its seams running up to the top."""
    k = n + 1
    P, F = [], []
    for i in range(rows + 1):
        t = math.pi / 2 * i / rows
        P += [(u + R * math.cos(t) * math.cos(a), v + R * math.cos(t) * math.sin(a), z + h * math.sin(t)) for a in [math.radians(a0 + (a1 - a0) * j / n) for j in range(k)]]
    for i in range(rows):
        F += [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for j in range(n)]
    b._add(mat, P, F, True)
    w = max(0.10, R * 0.014)
    for j in range(ribs + (a1 - a0 < 360)):
        a = math.radians(a0 + (a1 - a0) * j / ribs)
        q = [(u + (R + 0.02) * math.cos(t) * math.cos(a), v + (R + 0.02) * math.cos(t) * math.sin(a), z + (h + 0.02) * math.sin(t)) for t in [math.pi / 2 * i / 8 * 0.94 for i in range(9)]]
        for p, e in zip(q, q[1:]):
            b.bar("lead2", p, e, w)


def drift(b, u0, u1, v, z, d, seed=1):
    """Snow along an edge that faces the viewer, in soft lumps."""
    r = random.Random(seed)
    u = u0
    while u < u1:
        w = d * r.uniform(1.0, 2.2)
        with b.push(min(u + w / 2, u1), v, z):
            m = b.m.copy()
            b.m = b.m @ Matrix.Diagonal((w, d, d * r.uniform(0.55, 0.95), 1.0))
            b.ball("snow", 0, 0, 0, 1.0, 1.0, 12)
            b.m = m
        u += w * 0.9


def finial(b, u, v, z, s):
    """Gilded balls with a crescent on top."""
    b.cyl("gilt", u, v, z, z + 1.9 * s, 0.09 * s, 0.05 * s, 8)
    for h, r in ((0.35, 0.30), (0.85, 0.23), (1.25, 0.16)):
        b.ball("gilt", u, v, z + h * s, r * s, 1.0, 10)
    n = 14
    P = [(0.52 * math.cos(a), 0.52 * math.sin(a)) for a in [math.radians(125 + 290 * i / n) for i in range(n + 1)]]
    P += [(0.40 * math.cos(a), 0.12 + 0.42 * math.sin(a)) for a in [math.radians(118 + 304 * (n - i) / n) for i in range(n + 1)]]
    b.extrude("gilt", [(x * s, y * s) for x, y in P], v - 0.05 * s, v + 0.05 * s, u, z + 2.35 * s)


def glass(r, lit, share):
    return r.choice(["warm", "warm", "warm3"]) if lit and r.random() < share else "glass"


def arched(b, u, z, w, h, m, trim=0.32, deep=0.30, v=0.0, wall="trim"):
    """Round-headed window with a raised surround and a lattice."""
    b.window((lambda a, c: round_arch(a, c, 6), w, h), u, z, wall, m, trim, deep, False, v)
    if w > 1.5:
        for q in (-0.17, 0.17):
            b.box("lattice", u + q * w - 0.06, u + q * w + 0.06, v, v + 0.12, z, z + h * 0.93)
        for q in (0.3, 0.6):
            b.box("lattice", u - w / 2, u + w / 2, v, v + 0.12, z + h * q - 0.06, z + h * q + 0.06)


def drum(b, r, wall, u, v, R, z0, z1, n, a0, a1, lit, w=None, ribs=True):
    """Round wall with a row of windows and a small buttress between every two."""
    b.cyl(wall, u, v, z0, z1, R, n=48 if a1 - a0 >= 360 else 30, a0=a0, a1=a1)
    step = (a1 - a0) / n
    w = w or 0.50 * R * math.radians(step)
    for i in range(n):
        d = a0 + (i + 0.5) * step
        if not -25 < d % 360 < 205 and a1 - a0 >= 360:          # the back is never seen
            continue
        with ring(b, u, v, R * math.cos(math.radians(min(step, 20) / 2)) + 0.02, d, z0):
            arched(b, 0, (z1 - z0) * 0.12, w, (z1 - z0) * 0.74, glass(r, lit, 0.8), 0.14 * w, 0.22)
        if ribs:
            with ring(b, u, v, R, d + step / 2, z0):
                b.roof(wall, -0.16 * w, 0.16 * w, [(0, 0), (0.9, 0), (0.9, (z1 - z0) * 0.72), (0, (z1 - z0) * 0.98)])
                b.roof("lead2", -0.21 * w, 0.21 * w, [(0, (z1 - z0) * 0.98), (1.0, (z1 - z0) * 0.72), (1.0, (z1 - z0) * 0.78), (0, (z1 - z0) * 1.05)])
    b.cyl("trim", u, v, z1 - 0.05, z1 + 0.45, R + 0.45, n=48 if a1 - a0 >= 360 else 30, a0=a0, a1=a1)


def minaret(b, u, v, h, r, mat, night, old=False):
    """Square foot, fluted shaft, balcony on carved rings, pointed lead roof."""
    lamps = []
    f = 0.20 * h
    with b.push(u, v, 0):
        b.box(mat, -1.55 * r, 1.55 * r, -1.55 * r, 1.55 * r, 0, f)
        b.box("trim", -1.70 * r, 1.70 * r, -1.70 * r, 1.70 * r, f, f + 0.5)
        b.cyl(mat, 0, 0, f + 0.5, f + 0.07 * h, 1.95 * r, 1.08 * r, 8, 22.5, 382.5, False)
        z0, z1 = f + 0.07 * h, 0.645 * h
        b.cyl("trim", 0, 0, z0 - 0.2, z0 + 0.35, 1.16 * r, n=20)
        b.cyl(mat, 0, 0, z0, z1, r, 0.94 * r, 10 if old else 18, smooth=old)
        if not old:
            for i in range(18):
                a = 2 * math.pi * i / 18
                b.bar("trim2", (r * math.cos(a), r * math.sin(a), z0 + 0.4), (0.94 * r * math.cos(a), 0.94 * r * math.sin(a), z1 - 0.3), 0.16)
        for i in range(5):                                          # stalactites below the balcony
            w = r * (0.96 + 0.17 * (i + 1))
            z = z1 + 0.42 * i
            b.cyl("trim" if i % 2 else "trim2", 0, 0, z, z + 0.42, w - 0.17 * r, w, 20, smooth=False)
        z = z1 + 2.1
        b.cyl("trim", 0, 0, z, z + 0.22, 1.98 * r, n=24)
        b.cyl("trim2", 0, 0, z + 0.22, z + 1.15, 1.86 * r, n=16, smooth=False)
        b.cyl("trim", 0, 0, z + 1.12, z + 1.28, 1.93 * r, n=16, smooth=False)
        if night:
            for i in range(9):
                a = math.radians(-10 + 25 * i)
                b.ball("bulb", 1.95 * r * math.cos(a), 1.95 * r * math.sin(a), z + 1.45, 0.17, 1, 6)
            lamps.append(b.m @ Vector((0, -1.9 * r, z + 1.6)))
        z2 = 0.845 * h
        b.cyl(mat, 0, 0, z, z2, 0.72 * r, 0.68 * r, 18, smooth=old)
        b.cyl("trim", 0, 0, z2 - 0.5, z2, 0.72 * r, 0.92 * r, 18)
        b.cyl("lead", 0, 0, z2, 0.955 * h, 0.95 * r, 0.10, 18)
        for i in range(9):
            a = 2 * math.pi * i / 9
            b.bar("lead2", (0.95 * r * math.cos(a), 0.95 * r * math.sin(a), z2), (0.1 * math.cos(a), 0.1 * math.sin(a), 0.95 * h), 0.10)
        finial(b, 0, 0, 0.95 * h, 0.85)
    return lamps


# ---------------------------------------------------------------------------
# the great church
# ---------------------------------------------------------------------------
def wall_band(b, r, u0, u1, v, z, h, n, w, lit, wall="trim"):
    """Row of arched windows on a wall that looks to the viewer."""
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        arched(b, u, z, w, h, glass(r, lit, 0.5), 0.26, 0.28, v, wall)


def hagia_sophia(b, lit):
    r = random.Random(6)
    lamps = []
    x, y, turn = CHURCH
    with b.push(x, -y, 0, turn):
        # the cube below the dome
        b.box("rosy", -18.5, 18.5, -18.5, 17.0, 0, 38.6)
        b.box("trim", -19.0, 19.0, -19.0, 17.6, 38.2, 38.9)
        b.roof("lead", -19.0, 19.0, [(-19, 38.9), (17.6, 38.9), (12, 40.2), (-12, 40.2)])
        # the great arch of the front and the wall with windows in it
        b.frame("rosy2", round_arch(36.2, 38.0, 20), round_arch(29.4, 34.6, 20), 16.8, 21.0, 0, 0)
        b.frame("trim", round_arch(36.8, 38.4, 20), round_arch(36.0, 37.9, 20), 16.8, 21.3, 0, 0)
        b.frame("trim", round_arch(30.0, 34.9, 20), round_arch(29.2, 34.5, 20), 16.8, 21.3, 0, 0)
        b.extrude("plaster", round_arch(29.4, 34.6, 20), 16.9, 17.6)
        wall_band(b, r, -13.6, 13.6, 17.6, 21.4, 4.6, 7, 2.1, lit)
        wall_band(b, r, -9.4, 9.4, 17.6, 27.4, 4.2, 5, 2.0, lit)
        # the two towers on each side that hold it
        for s in (-1, 1):
            u0, u1 = sorted((s * 17.6, s * 25.4))
            b.roof("rosy", u0, u1, [(12, 0), (35, 0), (35, 28.6), (12, 36.0)])
            b.roof("lead", u0 - 0.5, u1 + 0.5, [(12, 36.0), (35.6, 28.4), (35.6, 29.2), (12, 36.8)])
            for z in (11.0, 20.6):
                b.box("trim", u0 - 0.25, u1 + 0.25, 12, 35.3, z, z + 0.5)
            for z, h in ((13.0, 4.4), (22.4, 3.6)):
                arched(b, (u0 + u1) / 2, z, 1.9, h, glass(r, lit, 0.5), 0.3, 0.25, 35.0)
            b.cyl("rosy", s * 21.5, 15.0, 34.0, 38.4, 2.7, n=12, smooth=False)
            cap(b, s * 21.5, 15.0, 38.4, 2.9, 2.5, ribs=10, n=24, rows=6)
            finial(b, s * 21.5, 15.0, 40.8, 0.7)
        # the dome
        drum(b, r, "rosy", 0, 0, 17.4, 39.6, 45.2, 40, 0, 360, lit)
        cap(b, 0, 0, 45.5, 17.6, 11.4, ribs=40, n=80, rows=14)
        finial(b, 0, 0, 56.6, 1.9)
        # half domes at both ends, with their own smaller ones
        for s, a0, a1 in ((-1, 90, 270), (1, -90, 90)):
            b.cyl("rosy", s * 17.5, 0, 0, 24.6, 17.0, n=30, a0=a0, a1=a1)
            drum(b, r, "rosy", s * 17.5, 0, 16.6, 24.4, 28.4, 11, a0, a1, lit, 1.9)
            cap(b, s * 17.5, 0, 28.7, 16.8, 10.6, a0, a1, 40, 10, 20)
            for t in (-1, 1):
                b.cyl("rosy", s * 29.0, t * 13.5, 0, 17.6, 8.4, n=24)
                drum(b, r, "rosy", s * 29.0, t * 13.5, 8.2, 17.4, 20.6, 12, 0, 360, lit, 1.6)
                cap(b, s * 29.0, t * 13.5, 20.9, 8.4, 6.0, ribs=18, n=36, rows=8)
                finial(b, s * 29.0, t * 13.5, 26.7, 0.8)
        # aisles, two storeys of windows
        b.box("plaster", -40, 40, -34, 31, 0, 17.4)
        b.box("trim", -40.5, 40.5, -34.5, 31.5, 17.2, 17.9)
        b.roof("lead", -40.5, 40.5, [(-34.5, 17.9), (31.5, 17.9), (18, 20.4), (-18, 20.4)])
        for u in (-35, -29.5, -12, -4, 4, 12, 29.5, 35):                            # low vaults seen from the end
            cap(b, u, 26.0, 18.3, 3.0, 2.2, ribs=8, n=20, rows=5)
        for a, c, n in ((-39, -26.5, 3), (-16.5, 16.5, 7), (26.5, 39, 3)):
            wall_band(b, r, a, c, 31.0, 10.6, 4.6, n, 2.0, lit)
            wall_band(b, r, a, c, 31.0, 2.6, 5.0, n, 2.1, lit)
            b.box("trim", a, c, 31.0, 31.35, 9.3, 9.8)
        # sloping buttresses and the annexes between them
        for u in (-38.5, -27.0, -9.0, 9.0, 27.0, 38.5):
            b.roof("rosy2", u - 1.5, u + 1.5, [(31, 0), (44, 0), (44, 5.0), (31, 14.6)])
            b.roof("lead", u - 1.8, u + 1.8, [(31, 14.6), (44.5, 4.7), (44.5, 5.4), (31, 15.4)])
        for a, c in ((-37, -28.5), (-25.5, -10.5), (-7.5, 7.5), (10.5, 25.5), (28.5, 37)):
            b.box("plaster", a, c, 31, 40.5, 0, 6.6)
            b.roof("lead", a - 0.3, c + 0.3, [(31, 9.4), (41.2, 6.5), (41.2, 7.0), (31, 10.0)])
            wall_band(b, r, a + 0.5, c - 0.5, 40.5, 1.4, 3.9, max(2, int((c - a) / 3.6)), 1.7, lit)
        # the entrance side, seen at an angle
        b.box("plaster", -51, -40, -33, 33, 0, 13.6)
        b.box("trim", -51.5, -40, -33.5, 33.5, 13.4, 14.0)
        b.roof("lead", -51.5, -39.5, [(-33.5, 14.0), (33.5, 14.0), (33.5, 14.5), (-33.5, 14.5)])
        b._add("lead", [(-51.5, -33.5, 14.0), (-51.5, 33.5, 14.0), (-40, 33.5, 17.4), (-40, -33.5, 17.4)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        with b.push(-51, 0, 0, -90):
            for k in range(9):
                arched(b, -28 + 7 * k, 1.2, 3.0, 6.4, glass(r, lit, 0.6), 0.4, 0.4)
                arched(b, -28 + 7 * k, 9.0, 1.9, 3.2, glass(r, lit, 0.5), 0.3, 0.3)
            for k in range(4):
                u = -24.5 + 16.3 * k
                b.roof("rosy2", u - 1.3, u + 1.3, [(0, 0), (9, 0), (9, 4.0), (0, 12.5)])
                b.roof("lead", u - 1.6, u + 1.6, [(0, 12.5), (9.4, 3.7), (9.4, 4.4), (0, 13.3)])
        for k in range(3):
            arched(b, -48.6 + 3.4 * k, 2.0, 1.9, 5.2, glass(r, lit, 0.5), 0.3, 0.3, 33.0)
        # tombs of the sultans in front of it: domes on eight-sided houses
        for u, v, R, h in ((31.0, 54.0, 8.4, 9.6), (47.5, 50.0, 6.4, 8.0), (14.0, 55.0, 6.2, 7.6), (-31.0, 53.5, 6.6, 8.2)):
            b.cyl("marble", u, v, 0, h, R, n=8, a0=22.5, a1=382.5, smooth=False)
            b.cyl("trim", u, v, h * 0.56, h * 0.60, R + 0.15, n=8, a0=22.5, a1=382.5, smooth=False)
            b.cyl("trim", u, v, h - 0.1, h + 0.5, R + 0.5, n=8, a0=22.5, a1=382.5, smooth=False)
            for k in range(8):
                if not 0 <= 45 * k <= 180:
                    continue
                with ring(b, u, v, R * math.cos(math.radians(22.5)) + 0.02, 45 * k):
                    for q in (-0.19, 0.19):
                        arched(b, q * R, h * 0.10, 0.20 * R, h * 0.38, glass(r, lit, 0.7), 0.2, 0.2, wall="rosy2")
                        arched(b, q * R, h * 0.66, 0.18 * R, h * 0.26, glass(r, lit, 0.7), 0.2, 0.2, wall="rosy2")
            b.cyl("marble", u, v, h + 0.4, h + 2.0, R * 0.86, n=24)
            cap(b, u, v, h + 2.0, R * 0.90, R * 0.72, ribs=20, n=40, rows=8)
            finial(b, u, v, h + 1.9 + R * 0.72, 0.95)
        # wall round the precinct with open lattices
        b.box("stone", -62, -4, 64.0, 64.8, 0, 2.9)
        b.box("stone", 4, 66, 64.0, 64.8, 0, 2.9)
        b.box("trim", -62.2, -4, 63.8, 65.0, 2.9, 3.2)
        b.box("trim", 4, 66.2, 63.8, 65.0, 2.9, 3.2)
        for i in range(36):
            u = -61 + i * 3.5
            if abs(u) > 5.5:
                b.box("dark", u - 1.1, u + 1.1, 64.8, 64.86, 1.0, 2.3)
                for k in range(4):
                    b.box("trim", u - 0.9 + 0.55 * k, u - 0.75 + 0.55 * k, 64.84, 64.92, 1.0, 2.3)
        for s in (-1, 1):
            b.box("marble", s * 4.6 - 0.8, s * 4.6 + 0.8, 63.6, 65.2, 0, 4.4)
            b.cyl("lead", s * 4.6, 64.4, 4.4, 5.6, 1.1, 0.1, 4, 45, 405, False)
        b.frame("marble", round_arch(9.6, 6.2, 10), round_arch(6.6, 4.7, 10), 64.0, 64.9)
        # minarets
        for u, v, h, q, m, old in ((-50.0, 41.0, 49.0, 1.75, "stone", False), (-50.0, -40.0, 56.0, 1.9, "stone", False), (51.0, 39.0, 52.0, 1.6, "brick", True), (52.0, -40.0, 57.0, 1.8, "stone", False)):
            lamps += minaret(b, u, v, h, q, m, lit, old)
    return lamps


def far_mosque(b):
    """The other great mosque of the quarter, only its outline."""
    x, y = at(1905, 430), 430
    with b.push(x, -y, 0, -8):
        b.box("far", -34, 34, -30, 30, 0, 20)
        b.box("far", -19, 19, -19, 19, 20, 29)
        b.ball("far2", 0, 0, 29, 13.5, 0.80, 32, True)
        b.cyl("far2", 0, 0, 39, 45, 0.3, 0.1, 6)
        for s in (-1, 1):
            b.ball("far2", s * 15, 4, 21, 11.5, 0.78, 24, True)
            b.ball("far2", s * 27, 10, 19, 6.0, 0.8, 18, True)
            b.ball("far2", s * 16, 18, 20, 5.5, 0.8, 18, True)
        b.ball("far2", 0, 15, 21, 11.0, 0.78, 24, True)
        for i in range(9):
            b.ball("far2", -60 + 15 * i, 46, 9, 4.0, 0.7, 14, True)
        b.box("far", -66, 66, 42, 50, 0, 9)
        for u, v, h in ((-36, 32, 58), (36, 32, 58), (-36, -32, 62), (36, -32, 62), (-68, 46, 50), (68, 46, 50)):
            b.cyl("far", u, v, 0, h * 0.84, 1.5, 1.3, 10)
            b.cyl("far2", u, v, h * 0.84, h, 1.6, 0.05, 10)
            for z in (0.46, 0.60, 0.74):
                b.cyl("far", u, v, h * z - 1.2, h * z, 1.4, 2.6, 10)


# ---------------------------------------------------------------------------
# left and right of the square
# ---------------------------------------------------------------------------
def wooden_house(b, r, w, h, paint, lit, winter=False):
    """Old timber house: stone below, a bay on brackets above, wide eaves."""
    d = 9.0
    b.box("stone", -w / 2, w / 2, -d, 0, 0, 3.0)
    b.box(paint, -w / 2, w / 2, -d, 0, 3.0, h)
    for k in range(int((h - 3.0) / 0.28)):                          # boards
        z = 3.0 + 0.28 * k
        b.box(paint, -w / 2, w / 2, 0, 0.03, z, z + 0.24)
    for u in (-w / 2, w / 2 - 0.22):
        b.box("white", u, u + 0.22, 0, 0.09, 3.0, h)
    b0, b1, out = -w * 0.24, w * 0.24, 1.15
    b.box(paint, b0, b1, 0, out, 3.5, h - 0.5)
    for k in range(int((h - 4.0) / 0.28)):
        z = 3.5 + 0.28 * k
        b.box(paint, b0, b1, out, out + 0.03, z, z + 0.24)
    for u in (b0, b1 - 0.2):
        b.box("white", u, u + 0.2, 0, out + 0.08, 3.5, h - 0.5)
    for u in (b0 + 0.2, 0, b1 - 0.2):                               # brackets
        b._add("white", [(u - 0.1, 0, 2.3), (u + 0.1, 0, 2.3), (u + 0.1, out, 3.45), (u - 0.1, out, 3.45), (u - 0.1, 0, 3.5), (u + 0.1, 0, 3.5)], [(0, 1, 2, 3), (0, 3, 4), (1, 5, 2), (3, 2, 1, 0)])
    floors = 2 if h > 8 else 1

    def sash(u, v, z, ww, hh):
        m = glass(r, lit, 0.65)
        b.box("white", u - ww / 2 - 0.12, u + ww / 2 + 0.12, v, v + 0.10, z - 0.12, z + hh + 0.14)
        b.box(m, u - ww / 2, u + ww / 2, v + 0.10, v + 0.12, z, z + hh)
        b.box("white", u - 0.03, u + 0.03, v + 0.10, v + 0.15, z, z + hh)
        b.box("white", u - ww / 2, u + ww / 2, v + 0.10, v + 0.15, z + hh * 0.62, z + hh * 0.66)
        if r.random() < 0.55:                                       # lattice in front of the lower half
            for k in range(6):
                q = u - ww / 2 + (k + 0.5) * ww / 6
                b.box("lattice2", q - 0.02, q + 0.02, v + 0.14, v + 0.18, z, z + hh * 0.5)
            for k in range(4):
                b.box("lattice2", u - ww / 2, u + ww / 2, v + 0.14, v + 0.18, z + hh * 0.13 * k, z + hh * 0.13 * k + 0.04)
        b._add("white", [(u - ww / 2 - 0.2, v + 0.22, z + hh + 0.14), (u + ww / 2 + 0.2, v + 0.22, z + hh + 0.14), (u, v + 0.22, z + hh + 0.42)], [(0, 1, 2)])
    for k in range(floors):
        z = 4.3 + 3.1 * k
        for u in (b0 + 0.75, 0, b1 - 0.75):
            sash(u, out, z, 0.80, 1.75)
        for u in ((-w / 2 + b0) / 2, (w / 2 + b1) / 2):
            sash(u, 0.03, z, 0.85, 1.75)
    b.box("door", -w * 0.40, -w * 0.40 + 1.1, 0, 0.08, 0.15, 2.4)
    b.box(glass(r, lit, 0.9), -w * 0.02, w * 0.34, 0, 0.06, 0.9, 2.3)
    b.box("white", -w / 2 - 0.9, w / 2 + 0.9, -d - 0.9, out + 0.75, h - 0.10, h + 0.14)
    P = [(-w / 2 - 1.0, out + 0.85, h + 0.14), (w / 2 + 1.0, out + 0.85, h + 0.14), (w / 2 + 1.0, -d - 1, h + 0.14), (-w / 2 - 1.0, -d - 1, h + 0.14), (-w * 0.18, -d * 0.45, h + 2.0), (w * 0.18, -d * 0.45, h + 2.0)]
    b._add("tiles", P, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)])
    if winter:
        drift(b, -w / 2 - 0.8, w / 2 + 0.8, out + 0.75, h + 0.20, 0.17, int(w * h))
        drift(b, b0, b1, out + 0.05, 3.42, 0.07, int(w * h))
    b.box("brick", w * 0.22, w * 0.22 + 0.7, -d * 0.5, -d * 0.5 + 0.7, h + 0.8, h + 2.7)


def old_street(b, lit, winter):
    r = random.Random(3)
    p = Vector((at(478, 52), 52, 0))
    q = Vector((at(-420, 27), 27, 0))
    way = (p - q).normalized()
    turn = math.degrees(math.atan2(way.y, way.x))
    u = 0.0
    lamps = []
    for w, h, m in ((8.6, 10.4, "pink"), (7.6, 9.6, "yellow"), (9.0, 11.0, "blue"), (7.4, 9.4, "green"), (8.4, 10.8, "cream"), (9.0, 10.0, "red"), (8.0, 10.6, "blue")):
        c = p - way * (u + w / 2)
        with b.push(c.x, -c.y, 0, turn):
            wooden_house(b, r, w, h, "h_" + m, lit, winter)
            if lit:
                lamps.append(b.m @ Vector((w * 0.16, -1.6, 2.2)))
        u += w + 0.5
    return lamps


def sultans_fountain(b, lit, winter):
    """Square fountain house: marble and tiles below eaves that reach far out, five little domes."""
    x, y = at(*SULTAN), SULTAN[1]
    lamps = []
    with b.push(x, -y, 0, 20):
        w = 4.6
        b.box("marble", -w - 1.0, w + 1.0, -w - 1.0, w + 1.0, 0, 0.35)
        b.box("marble", -w, w, -w, w, 0.35, 7.0)
        for k in range(4):                                          # round corners with grilles
            a = 45 + 90 * k
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            b.cyl("marble", c * w * 1.28, s * w * 1.28, 0.35, 7.0, 1.55, n=16)
            b.cyl("warm" if lit else "glass", c * w * 1.28, s * w * 1.28, 2.0, 4.2, 1.58, n=16)
            for i in range(16):
                t = 2 * math.pi * i / 16
                b.bar("gilt", (c * w * 1.28 + 1.62 * math.cos(t), s * w * 1.28 + 1.62 * math.sin(t), 2.0), (c * w * 1.28 + 1.62 * math.cos(t), s * w * 1.28 + 1.62 * math.sin(t), 4.2), 0.10)
        for t in (0, 90, -90):
            with b.push(0, 0, 0, t):
                with b.push(0, w, 0):
                    b.frame("gilt", round_arch(3.4, 4.9, 8), round_arch(3.1, 4.7, 8), 0, 0.14, 0, 0.5)
                    b.extrude("tile_t", round_arch(3.1, 4.7, 8), 0, 0.06, 0, 0.5)
                    b.extrude("marble", round_arch(1.5, 2.9, 8), 0.06, 0.12, 0, 0.8)
                    b.box("marble", -1.3, 1.3, 0.1, 0.95, 0.35, 1.05)
                    b.box("tile_t", -w + 0.2, w - 0.2, 0, 0.05, 5.75, 6.35)
                    for i in range(7):
                        b.extrude("gilt", [(0, -0.22), (0.20, 0), (0, 0.22), (-0.20, 0)], 0.05, 0.09, -w + 1.0 + 1.2 * i, 6.05)
                    for q in (-2.9, 2.9):
                        b.extrude("tile_r", round_arch(1.1, 3.6, 6), 0, 0.06, q, 1.0)
        b._add("eaves", [(-8.0, -8.0, 7.6), (8.0, -8.0, 7.6), (8.0, 8.0, 7.6), (-8.0, 8.0, 7.6), (-w, -w, 7.0), (w, -w, 7.0), (w, w, 7.0), (-w, w, 7.0)],
               [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)])
        b.box("gilt", -8.05, 8.05, -8.05, 8.05, 7.6, 7.85)
        b._add("lead", [(-8.1, -8.1, 7.85), (8.1, -8.1, 7.85), (8.1, 8.1, 7.85), (-8.1, 8.1, 7.85), (-3, -3, 9.3), (3, -3, 9.3), (3, 3, 9.3), (-3, 3, 9.3)],
               [(0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0), (4, 7, 6, 5)])
        if winter:
            drift(b, -8.0, 8.0, 8.0, 7.92, 0.24, 5)
            with b.push(0, 0, 0, -90):
                drift(b, -8.0, 8.0, 8.0, 7.92, 0.24, 6)
        for u, v, R in ((0, 0, 1.9), (-4.4, -4.4, 1.15), (4.4, -4.4, 1.15), (-4.4, 4.4, 1.15), (4.4, 4.4, 1.15)):
            z = 9.2 if R > 1.5 else 8.5
            b.cyl("marble", u, v, z - 0.6, z + 0.7, R * 0.92, n=12, smooth=False)
            cap(b, u, v, z + 0.7, R, R * 0.95, ribs=10, n=20, rows=6)
            finial(b, u, v, z + 0.6 + R * 0.95, 0.5 if R < 1.5 else 0.8)
        if lit:
            lamps = [b.m @ Vector((u, -7.2, 1.0)) for u in (-4.5, 4.5)]
    return lamps


# ---------------------------------------------------------------------------
# the garden before the church
# ---------------------------------------------------------------------------
def tulips(mats, name, m, n=70, w=1.0, d=0.5, h=0.42, seed=1):
    """A piece of a bed, w x d metres, as one mesh per material."""
    r = random.Random(seed)
    b = Builder()
    for _ in range(n):
        u, v, z = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), h * r.uniform(0.78, 1.1)
        b.bar("stalk", (u, v, 0), (u + r.uniform(-0.02, 0.02), v, z), 0.012)
        for _k in range(2):
            a = r.uniform(0, 6.28)
            p, q = Vector((u, v, 0)), Vector((u + 0.10 * math.cos(a), v + 0.10 * math.sin(a), z * 0.72))
            s = Vector((-math.sin(a), math.cos(a), 0)) * 0.026
            b._add("stalk", [tuple(p - s), tuple(p + s), tuple((p + q) / 2 + s), tuple(q), tuple((p + q) / 2 - s)], [(0, 1, 2, 3, 4)])
        b.ball(m, u, v, z + 0.035, 0.040, 1.30, 7)
        for k in range(3):                                          # pointed petals, as on old tiles
            a = 2.1 * k + u * 9
            b.cyl(m, u + 0.022 * math.cos(a), v + 0.022 * math.sin(a), z + 0.05, z + 0.125, 0.022, 0.002, 5)
    out = []
    for k, (v, f, s) in b.parts.items():
        me = bpy.data.meshes.new("tulip_%s_%s" % (name, k))
        me.from_pydata([tuple(p) for p in v], [], f)
        me.polygons.foreach_set("use_smooth", s)
        me.materials.append(mats[k])
        out.append(me)
    return out


def inlay(b):
    """Circles of coloured marble in the pavement, one large and a wreath of small ones, as on the old floor of the church."""
    x, y = 0.0, 7.0

    def flat(m, u, v, r0, r1, z, n=64):
        """Disc, or a ring if r1 > 0."""
        ring_ = lambda w: [(x + u + w * math.cos(a), -(y + v + w * math.sin(a)), z) for a in [2 * math.pi * i / n for i in range(n)]]
        if r1 <= 0:
            b._add(m, ring_(r0), [tuple(range(n))])
        else:
            b._add(m, ring_(r0) + ring_(r1), [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
    flat("in_grey", 0, 0, 3.30, 0, 0.004)
    flat("in_white", 0, 0, 3.36, 3.20, 0.006)
    flat("in_white", 0, 0, 1.78, 1.66, 0.006)
    flat("in_red", 0, 0, 1.40, 0, 0.006)
    flat("in_white", 0, 0, 1.48, 1.38, 0.007)
    star = []
    for i in range(32):
        w = 1.24 if i % 2 == 0 else 0.84
        star.append((x + w * math.cos(math.pi * i / 16), -(y + w * math.sin(math.pi * i / 16)), 0.008))
    b._add("in_sand", star, [tuple(range(32))])
    flat("in_green", 0, 0, 0.66, 0, 0.010)
    flat("in_white", 0, 0, 0.72, 0.64, 0.011)
    for k in range(12):
        a = 2 * math.pi * k / 12
        u, v = 2.48 * math.cos(a), 2.48 * math.sin(a)
        flat("in_white", u, v, 0.57, 0.50, 0.007, 36)
        flat(("in_red", "in_green", "in_sand")[k % 3], u, v, 0.50, 0, 0.006, 36)
        flat("in_white", u, v, 0.20, 0, 0.008, 24)


def garden(b, mats, time):
    """Lawn, beds and hedges between the square and the church, the round way at the fountain."""
    winter = time == "night"
    n = 72
    lawn = []                                                       # (canvas columns at the front, at the back, near, far)
    for s0, s1, t0, t1, y0, y1 in ((455, 770, 575, 838, 17.4, 27.5), (1150, 1462, 1082, 1345, 17.4, 27.5), (-360, 365, -360, 470, 19.0, 34.0), (1560, 2620, 1450, 2620, 19.0, 34.0),
                                   (590, 850, 640, 842, 51.0, 66.0), (1070, 1330, 1078, 1280, 51.0, 66.0)):
        P = [(at(s0, y0), y0), (at(s1, y0), y0), (at(t1, y1), y1), (at(t0, y1), y1)]
        lawn.append(P)
        b._add("lawn", [(x, -y, 0.10) for x, y in P], [(0, 1, 2, 3)])
        for p, q in zip(P, P[1:] + P[:1]):
            b.bar("kerb", (p[0], -p[1], 0.05), (q[0], -q[1], 0.05), 0.20)
    # the big basin
    x, y, R = BASIN
    for r0, r1, z0, z1, m in ((R, R, 0, 0.62, "marble"), (R + 0.25, R + 0.25, 0.50, 0.64, "trim")):
        b.cyl(m, x, -y, z0, z1, r0, r1, n)
    b.cyl("ice" if winter else "pool", x, -y, 0.60, 0.655, R - 0.35, n=n)
    b.frame("trim", [(x + (R + 0.3) * math.cos(a), (R + 0.3) * math.sin(a)) for a in [2 * math.pi * i / n for i in range(n)]], [(x + (R - 0.35) * math.cos(a), (R - 0.35) * math.sin(a)) for a in [2 * math.pi * i / n for i in range(n)]], 0, 0.1)
    b.parts["trim"][0][-4 * n:] = [Vector((p.x, y + p.z, 0.64 - 0.5 * p.y)) for p in b.parts["trim"][0][-4 * n:]]      # that ring lies flat on the wall
    for z0, z1, r0, r1 in ((0.6, 1.5, 0.75, 0.55), (1.5, 1.85, 0.6, 2.3), (1.85, 2.5, 0.42, 0.34), (2.5, 2.78, 0.4, 1.35), (2.78, 3.3, 0.25, 0.2), (3.3, 3.5, 0.25, 0.7)):
        b.cyl("marble", x, -y, z0, z1, r0, r1, 28)
    jets = []
    for k in range(22):
        a = 2 * math.pi * (k + 0.5) / 22
        foot, top = Vector((x + (R - 1.1) * math.cos(a), y + (R - 1.1) * math.sin(a), 0.66)), Vector((x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), 0.66))
        jets.append((foot, top, 2.9))
        if not winter:
            q = [foot.lerp(top, t / 14) + Vector((0, 0, 2.9 * 4 * (t / 14) * (1 - t / 14))) for t in range(15)]
            for i, (c, e) in enumerate(zip(q, q[1:])):
                limb(b, "spray", c, e, 0.020 + 0.0035 * i, 0.0235 + 0.0035 * i, 6)
            b.ball("foam", top.x, -top.y, 0.67, 0.30, 0.25, 9)
    if winter:                                                      # frozen over
        r = random.Random(8)
        for z, w in ((1.83, 2.25), (2.76, 1.32), (3.48, 0.68)):
            for k in range(int(26 * w / 2 + 8)):
                a = r.uniform(0, 6.28)
                b.cyl("icicle", x + w * math.cos(a), -y + w * math.sin(a), z - r.uniform(0.25, 0.95), z, 0.005, 0.055, 5)
    else:
        q = [Vector((x, y, 3.5)) + Vector((0, 0, 1.6 * t / 6)) for t in range(7)]
        for i, (c, e) in enumerate(zip(q, q[1:])):
            limb(b, "spray", c, e, 0.05 + 0.02 * i, 0.07 + 0.02 * i, 7)
        b.ball("foam", x, -y, 5.1, 0.24, 1.1, 9)
    # hedges cut to balls and low walls
    for px, yy, s in ((452, 17.0, 0.44), (780, 17.0, 0.44), (1140, 17.0, 0.44), (1470, 17.0, 0.44), (566, 28.6, 0.6), (842, 28.6, 0.6), (1078, 28.6, 0.6), (1352, 28.6, 0.6), (344, 18.6, 0.5), (1580, 18.6, 0.5)):
        xx = at(px, yy)
        b.ball("box", xx, -yy, s * 0.9, s, 1.0, 18)
        put(leaves("boxball", mats["box"], int(1500 * s), 0.055, lambda q, s=s: (lambda p: ((p[0] * s, p[1] * s, p[2] * s), p))(Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized()), int(px)), xx, yy, s * 0.9)
    return lawn, jets


def plant_tulips(mats, time):
    """Long beds in ribbons of colour, the front ones with the pattern of old tiles."""
    kinds = {c: [tulips(mats, "%s%d" % (c, k), "t_" + c, 34, 0.62, 0.40, 0.42, 10 * i + k) for k in range(3)] for i, c in enumerate(("red", "yellow", "white", "pink", "violet", "orange"))}
    r = random.Random(2)
    beds = [((at(478, 17.9), 17.9), (at(752, 17.9), 17.9), 5, 0), (((at(1168, 17.9)), 17.9), (at(1440, 17.9), 17.9), 5, 1), ((at(-340, 20), 20.0), (at(350, 20.0), 20.0), 5, 2), ((at(1575, 20), 20.0), (at(2600, 20.0), 20.0), 5, 3)]
    order = (("red", "yellow", "red", "white", "violet"), ("violet", "white", "red", "yellow", "red"), ("pink", "white", "pink", "violet", "yellow"), ("yellow", "orange", "red", "white", "pink"))
    for (x0, y0), (x1, y1), rows, which in beds:
        n = int((x1 - x0) / 0.56)
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            wave = 0.9 * math.sin(i * 0.42)
            for k in range(rows):
                c = order[which][int(k + 1.0 + wave) % 5] if time == "day" else order[which][(k + i // 4) % 5]
                for me in r.choice(kinds[c]):
                    put(me, x + r.uniform(-0.05, 0.05), y0 + 0.44 * k, 0.10 + 0.085 * k, 1.0, r.choice((0, math.pi)) + r.uniform(-0.1, 0.1))
    # a ring of them round the fountain
    x, y, R = BASIN
    for k in range(96):
        a = 2 * math.pi * k / 96
        if math.sin(a) > 0.25:
            continue
        for q in range(2):
            for me in r.choice(kinds[("red", "yellow")[q] if time == "day" else ("pink", "violet")[q]]):
                put(me, x + (R + 1.0 + 0.5 * q) * math.cos(a), y + (R + 1.0 + 0.5 * q) * math.sin(a), 0.0, 1.0, a + math.pi / 2)


def tree(name, mats, foliage, x, y, lean, height, seed, count, size, puff=0.55, depth=3, mat="bark"):
    """Trunk, branches and, if there are any, leaves or blossoms."""
    r = random.Random(seed)
    b, tips = Builder(), []
    top = (x + lean[0] * height * 0.42, y + lean[1] * height * 0.42, height * 0.36)
    mid = (x + lean[0] * height * 0.12, y, height * 0.18)
    limb(b, mat, (x, y, -0.2), mid, height * 0.050, height * 0.040, 10)
    limb(b, mat, mid, top, height * 0.040, height * 0.034, 10)
    for i in range(4):
        a = 2 * math.pi * i / 4 + r.uniform(-0.3, 0.3)
        grow(b, r, top, (math.cos(a) + lean[0] * 0.8, math.sin(a) * 0.8 + lean[1], r.uniform(0.35, 0.8)), height * 0.24, height * 0.022, depth, tips, 0.55, mat)
    b.finish(mats, name + "_wood_")
    for i, m in enumerate(foliage):
        def shape(q):
            t = q.choice(tips)
            p = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 0.62)))
            return tuple(t + p * puff * 0.62), tuple(p.normalized() + Vector((0, 0, 0.5)))
        put(leaves("%s_%d" % (name, i), mats[m], count // len(foliage), size, shape, seed * 7 + i), 0, 0)
    return tips


def cypress(mats, x, y, h, seed):
    def shape(q):
        t = q.random() ** 0.85
        a, w = q.uniform(0, 6.283), h * 0.105 * math.sin(math.pi * min(1, 0.10 + 0.90 * (1 - t))) ** 0.75
        return (w * math.cos(a), w * math.sin(a), 0.35 + t * h), (math.cos(a), math.sin(a), 0.5)
    put(leaves("cypress%d" % seed, mats["cypress"], int(900 * h), 0.115, shape, seed), x, y)
    b = Builder()
    b.cyl("core", x, -y, 0.5, h * 0.93, h * 0.080, h * 0.02, 10)
    b.cyl("bark", x, -y, -0.1, 0.8, 0.14, n=8)
    b.finish(mats, "cyp_")


def trees(mats, time):
    spring, winter = time == "day", time == "night"
    blossom = ("judas1", "judas2") if spring else () if winter else ("leaf1", "leaf2")
    plane = ("leaf1", "leaf3") if not winter else ()
    for i, (px, y, h, lean, seed) in enumerate(((560, 57, 6.4, (0.1, 0), 3), (700, 66, 5.6, (-0.1, 0), 5), (1290, 60, 6.2, (-0.15, 0), 9), (1150, 68, 5.4, (0.1, 0), 11), (1440, 47, 6.6, (0.12, 0), 14), (372, 36, 5.8, (0.15, 0), 21))):
        tree("judas%d" % i, mats, blossom, at(px, y), y, lean, h, seed, 5200, 0.155, 0.62)
    for i, (px, y, h, lean, seed) in enumerate(((-372, 21.0, 10.5, (0.06, 0.05), 2), (2420, 22.0, 11.0, (-0.06, 0.05), 7), (1985, 64, 13.0, (0.0, 0), 31), (2420, 52, 12.5, (0.1, 0), 33), (1600, 84, 10.0, (0, 0), 35))):
        tree("plane%d" % i, mats, plane, at(px, y), y, lean, h, seed, 9000 if y < 40 else 6500, 0.24 if y < 40 else 0.34, 1.0, 3, "bark2")
    for i, (px, y, h) in enumerate(((1540, 66, 12.5), (1572, 69, 14.0), (1512, 72, 11.0), (2150, 40, 11.5), (2190, 42, 12.8), (468, 74, 11.5), (500, 78, 13.0))):
        cypress(mats, at(px, y), y, h, 50 + i)


# ---------------------------------------------------------------------------
# cats, and the other things on the square
# ---------------------------------------------------------------------------
COATS = {"tabby": ("c_grey", "c_dark", "c_white", "green"), "ginger": ("c_ginger", "c_ginger2", "c_white", "gold"), "black": ("c_black", "c_black", "c_black", "gold"), "white": ("c_white", "c_white", "c_white", "blue"),
         "calico": ("c_white", "c_ginger", "c_black", "green"), "sand": ("c_sand", "c_ginger2", "c_white", "blue")}


def cat(b, x, y, turn, coat, pose, s=1.0, z=0.0, tail=1):
    """A cat; local frame: it looks along +u, v is its right side."""
    m, m2, bib, eye = COATS[coat]
    s *= 1.12
    with b.push(x, -y, z, turn):
        def e(mat, u, v, zz, r, sz=1.0, n=12):
            b.ball(mat, u * s, v * s, zz * s, r * s, sz, n)

        def t(mat, pts):
            chain(b, mat, [tuple(c * s for c in p) for p in pts], 8)
        if pose == "sit":
            t(m, [(-0.07, 0, 0.095, 0.092), (-0.01, 0, 0.17, 0.082), (0.055, 0, 0.255, 0.060)])
            for q in (-1, 1):
                t(m, [(0.055, q * 0.035, 0.22, 0.034), (0.075, q * 0.036, 0.02, 0.022)])
                e(bib, 0.095, q * 0.036, 0.016, 0.026, 0.7)
                e(m, -0.045, q * 0.062, 0.062, 0.062, 1.0)
            e(bib, 0.082, 0, 0.215, 0.044, 1.3)
            t(m2, [(-0.15, 0.02, 0.03, 0.024), (-0.13, tail * 0.13, 0.024, 0.022), (-0.01, tail * 0.17, 0.022, 0.019), (0.08, tail * 0.14, 0.022, 0.015)])
            hx, hz, face = 0.085, 0.345, 0.0
        elif pose == "loaf":
            t(m, [(-0.13, 0, 0.085, 0.085), (0.0, 0, 0.095, 0.092), (0.10, 0, 0.100, 0.074)])
            for q in (-1, 1):
                e(bib, 0.165, q * 0.030, 0.022, 0.024, 0.7)
            e(bib, 0.15, 0, 0.085, 0.045, 1.0)
            t(m2, [(-0.20, 0.0, 0.04, 0.026), (-0.17, tail * 0.11, 0.026, 0.024), (-0.02, tail * 0.13, 0.024, 0.018)])
            hx, hz, face = 0.175, 0.185, 0.0
        elif pose == "sleep":
            for k in range(9):
                a = 0.6 + 0.62 * k
                e(m if k % 3 else m2, 0.095 * math.cos(a), 0.095 * math.sin(a), 0.062, 0.070 - 0.002 * k, 0.9)
            t(m2, [(0.13, -0.08, 0.03, 0.022), (0.17, 0.02, 0.028, 0.020), (0.12, 0.11, 0.026, 0.016)])
            hx, hz, face = 0.085, 0.085, 0.10
        else:                                                       # walk
            t(m, [(-0.15, 0, 0.205, 0.066), (0.0, 0, 0.198, 0.066), (0.13, 0, 0.215, 0.060), (0.20, 0, 0.265, 0.042)])
            for q, u, d in ((-1, 0.13, 0.055), (1, 0.13, -0.045), (-1, -0.15, -0.050), (1, -0.15, 0.050)):
                t(m, [(u, q * 0.035, 0.19, 0.034), (u + d * 0.35, q * 0.036, 0.10, 0.023), (u + d, q * 0.036, 0.022, 0.018)])
                e(bib, u + d + 0.015, q * 0.036, 0.014, 0.022, 0.7)
            e(bib, 0.17, 0, 0.19, 0.040, 1.1)
            t(m2, [(-0.20, 0, 0.225, 0.024), (-0.27, 0, 0.30, 0.021), (-0.28, tail * 0.02, 0.40, 0.019), (-0.24, tail * 0.03, 0.47, 0.015)])
            hx, hz, face = 0.245, 0.315, 0.0
        if coat in ("tabby", "ginger", "calico", "sand") and pose != "sleep":            # stripes or patches over the back
            for k in range(5):
                u = (-0.12 + 0.045 * k) if pose != "sit" else -0.09 + 0.028 * k
                zz = {"sit": 0.155 + 0.030 * k, "loaf": 0.158 + 0.004 * k, "walk": 0.250}[pose]
                e(m2, u, 0, zz, 0.034 if coat != "calico" or k % 2 else 0.055, 0.62)
        # head, turned a little towards us
        with b.push(hx * s, 0, 0, {"sit": -42, "loaf": -38, "walk": -25, "sleep": 0}[pose]):
            e(m, 0.0, face * 0.5, hz, 0.060, 0.92)
            e(bib, 0.045, face * 0.5, hz - 0.018, 0.028, 0.75)
            for q in (-1, 1):
                b.cyl(m, -0.004 * s, (q * 0.036 + face * 0.5) * s, (hz + 0.034) * s, (hz + 0.100) * s, 0.026 * s, 0.002 * s, 6)
                if pose != "sleep":
                    e("eye_" + eye, 0.050, q * 0.024, hz + 0.010, 0.0125, 1.1, 8)
                    e("dark", 0.0605, q * 0.025, hz + 0.010, 0.0055, 1.9, 6)
                e(m2, 0.028, q * 0.020 + face * 0.5, hz + 0.046, 0.016, 0.6, 8)
            e("nose", 0.071, face * 0.5, hz - 0.008, 0.0085, 0.8, 6)


def lamp_post(b, x, y, h=4.5):
    """Iron post with two six-sided lanterns on scrolls."""
    b.cyl("iron", x, -y, 0, 0.18, 0.24, 0.22, 8, smooth=False)
    b.cyl("iron", x, -y, 0.18, 0.85, 0.14, 0.085, 8)
    b.ball("iron", x, -y, 0.9, 0.11, 0.7, 12)
    b.cyl("iron", x, -y, 0.9, h - 0.2, 0.060, 0.045, 8)
    b.ball("gilt", x, -y, h + 0.06, 0.07, 1.2, 10)
    out = []
    for s in (-1, 1):
        pts = [(x + s * 0.62 * t, -y, h - 0.55 + 0.42 * math.sin(math.pi * t * 0.86)) for t in [i / 8 for i in range(9)]]
        for p, q in zip(pts, pts[1:]):
            b.bar("iron", p, q, 0.035)
        u = x + s * 0.62
        b.cyl("iron", u, -y, h - 0.62, h - 0.42, 0.17, 0.03, 6, smooth=False)
        b.cyl("globe", u, -y, h - 0.98, h - 0.62, 0.095, 0.145, 6, smooth=False)
        b.cyl("iron", u, -y, h - 1.06, h - 0.98, 0.03, 0.10, 6, smooth=False)
        out.append(Vector((u, y, h - 0.80)))
    return out


def text(b, mats, body, size, u, v, z, m="letters"):
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.align_x, cu.extrude, cu.offset = body, size, "CENTER", 0.002, 0.003
    cu.materials.append(mats[m])
    o = bpy.data.objects.new("text", cu)
    o.matrix_world = b.m @ Matrix.Translation((u, -v, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
    bpy.context.scene.collection.objects.link(o)


def glass_lamp(b, u, v, z, R, k, chain_to):
    """Ball of coloured glass pieces between brass caps, hanging from chain_to."""
    b.bar("brass", (u, v, chain_to), (u, v, z + R), 0.008)
    b.ball("lamp%d" % (k % 6), u, v, z, R, 0.98, 18)
    b.cyl("brass", u, v, z + R * 0.86, z + R * 1.25, R * 0.42, R * 0.08, 12)
    b.cyl("brass", u, v, z - R * 1.15, z - R * 0.86, R * 0.06, R * 0.36, 12)
    b.ball("brass", u, v, z - R * 1.24, R * 0.12, 1, 7)
    return b.m @ Vector((u, -v, z))


def lamp_stall(b, mats, r, time):
    """Dozens of lamps of coloured glass below a striped cloth."""
    x, y = at(*LAMPS), LAMPS[1]
    glow = []
    with b.push(x, -y, 0, look_at_viewer(x, y) + 4):
        w = 2.05
        b.box("wood2", -w, w, -1.15, -1.05, 0, 2.75)
        for k in range(9):
            b.box("wood", -w + 0.47 * k, -w + 0.47 * k + 0.05, -1.05, -1.02, 0.9, 2.7)
        for u in (-w, w):
            for v in (-1.1, 0.95):
                b.box("wood", u - 0.05, u + 0.05, v - 0.05, v + 0.05, 0, 2.85 if v < 0 else 2.55)
        b.box("wood", -w, w, 0.90, 1.0, 2.46, 2.56)
        b.box("wood", -w, w, -0.1, 0.0, 2.58, 2.68)
        n = 14
        for k in range(n):                                          # the cloth, with points at the front
            u0, u1 = -w - 0.1 + (2 * w + 0.2) * k / n, -w - 0.1 + (2 * w + 0.2) * (k + 1) / n
            m = "s_red" if k % 2 else "s_cream"
            b._add(m, [(u0, -1.2, 2.95), (u1, -1.2, 2.95), (u1, 1.25, 2.58), (u0, 1.25, 2.58)], [(0, 1, 2, 3), (3, 2, 1, 0)])
            b._add(m, [(u0, 1.25, 2.58), (u1, 1.25, 2.58), (u1, 1.27, 2.40), ((u0 + u1) / 2, 1.27, 2.26), (u0, 1.27, 2.40)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])
        if time == "night":
            drift(b, -w - 0.1, w + 0.1, 1.05, 2.66, 0.13, 3)
        b.box("wood2", -w, w, 0.25, 0.95, 0.0, 0.82)                # table
        b.box("s_navy", -w - 0.02, w + 0.02, 0.22, 1.0, 0.80, 0.86)
        for k in range(8):
            u = -1.75 + 0.5 * k
            b.extrude(("tile_t", "tile_r")[k % 2], disc(0.17, 8), 0.95, 0.965, u, 0.42)
            b.extrude("s_cream", [(0.07 * (1 if i % 2 else 0.45) * 2 * math.cos(math.pi * i / 6), 0.07 * (1 if i % 2 else 0.45) * 2 * math.sin(math.pi * i / 6)) for i in range(12)], 0.965, 0.972, u, 0.42)
        k = 0
        for v, top, rows in ((0.94, 2.47, ((0, 0.34), (1, 0.66))), (-0.05, 2.60, ((0, 0.42), (1, 0.80), (0, 1.16))), (-0.75, 2.75, ((1, 0.55), (0, 0.98)))):
            for shift, down in rows:
                for i in range(8 if v > 0 else 9):
                    u = -1.72 + 0.46 * i + 0.20 * shift
                    if u > 1.85 or -0.62 < u < 0.62 and top - down < 1.98:
                        continue
                    p = glass_lamp(b, u + r.uniform(-0.03, 0.03), v + r.uniform(-0.05, 0.05), top - down, r.uniform(0.085, 0.135), k, top)
                    k += 1
                    if k % 5 == 0:
                        glow.append(p)
        for u, h in ((-1.62, 0.30), (-1.15, 0.22), (1.10, 0.24), (1.62, 0.32)):                 # some standing on the table
            b.cyl("brass", u, 0.60, 0.86, 0.90, 0.10, 0.07, 12)
            b.cyl("brass", u, 0.60, 0.90, 0.86 + h, 0.022, n=8)
            b.ball("lamp%d" % (int(u * 10) % 6), u, 0.60, 0.86 + h + 0.12, 0.125, 0.95, 16)
            glow.append(b.m @ Vector((u, -0.60, 0.98 + h)))
        # the seller, with a glass of tea
    vendor(b, x + 0.05, y + 0.25, look_at_viewer(x, y) - 8, r, "tea", time == "night")
    return glow


def vendor(b, x, y, turn, r, does, winter, vest="s_red", hat="flat"):
    """Man of the market: shirt, waistcoat, moustache."""
    h, skin = r.uniform(0.98, 1.04), r.choice(["skin1", "skin2"])
    sleeve = r.choice(["knit2", "s_navy"]) if winter else "s_white"
    with b.push(x, -y, 0, turn):
        legs(b, h, "dark2")
        b.cyl(sleeve, 0, 0, 0.88 * h, 1.18 * h, 0.150 * h, 0.176 * h, 12)
        b.cyl(vest, 0, 0, 0.86 * h, 1.19 * h, 0.164 * h, 0.186 * h, 14)
        b.cyl(vest, 0, 0, 1.19 * h, 1.38 * h, 0.186 * h, 0.105 * h, 14)
        b._add(sleeve, [(-0.055 * h, 0.160 * h, 1.34 * h), (0.055 * h, 0.160 * h, 1.34 * h), (0.0, 0.198 * h, 1.05 * h)], [(0, 1, 2), (2, 1, 0)])
        head(b, h, skin)
        b.ball("hair1", 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        b.box("hair1", -0.045 * h, 0.045 * h, 0.095 * h, 0.120 * h, 1.540 * h, 1.560 * h)
        if winter:
            b.ball("s_red", 0, -0.01, 1.64 * h, 0.117 * h, 1.10, 12, True)
            b.cyl("s_white", 0, -0.01, 1.615 * h, 1.665 * h, 0.120 * h, n=12)
            b.cyl("s_green", 0, 0, 1.35 * h, 1.46 * h, 0.125 * h, 0.095 * h, 12)
        else:
            b.cyl("khaki", 0, 0.01, 1.665 * h, 1.715 * h, 0.125 * h, 0.105 * h, 14)
            b.box("khaki", -0.07 * h, 0.07 * h, 0.09 * h, 0.175 * h, 1.655 * h, 1.672 * h)
        arms(b, r, h, does, sleeve, skin, False)
        if does == "tea":
            p = sakkara.HANDS["tea"][0]
            b.cyl("teaglass", p[0] * h, p[1] * h + 0.03, p[2] * h, (p[2] + 0.07) * h, 0.022, 0.027, 8)


def torus(b, mat, u, v, z, R, w, tilt=90, spin=0, n=14):
    """Ring of bread; tilt 90 = lying flat."""
    with b.push(u, v, z, spin):
        b.m = b.m @ Matrix.Rotation(math.radians(90 - tilt), 4, "X")
        m = 7
        P = [((R + w * math.cos(2 * math.pi * k / m)) * math.cos(2 * math.pi * i / n), (R + w * math.cos(2 * math.pi * k / m)) * math.sin(2 * math.pi * i / n), w * math.sin(2 * math.pi * k / m)) for i in range(n) for k in range(m)]
        b._add(mat, P, [(i * m + k, i * m + (k + 1) % m, ((i + 1) % n) * m + (k + 1) % m, ((i + 1) % n) * m + k) for i in range(n) for k in range(m)], True)


def simit_cart(b, mats, x, y, r, time):
    """Red cart with a glass case full of sesame rings; in winter it sells hot chestnuts."""
    winter = time == "night"
    glow = []
    with b.push(x, -y, 0, look_at_viewer(x, y) - 6):
        w = 0.78
        for s in (-1, 1):                                           # two big wheels
            b.frame("iron", disc(0.34, 20), disc(0.30, 20), 0.36, 0.41, s * 0.48, 0.34)
            for k in range(8):
                a = math.pi * k / 8
                b.bar("s_yellow", (s * 0.48 + 0.31 * math.cos(a), 0.385, 0.34 + 0.31 * math.sin(a)), (s * 0.48 - 0.31 * math.cos(a), 0.385, 0.34 - 0.31 * math.sin(a)), 0.025)
        b.box("s_red", -w, w, -0.34, 0.34, 0.46, 0.98)
        for z in (0.46, 0.92):
            b.box("gilt", -w - 0.01, w + 0.01, -0.35, 0.35, z, z + 0.05)
        text(b, mats, "KESTANE" if winter else "SİMİT", 0.22 if winter else 0.30, 0, 0.352, 0.68 if winter else 0.61, "gold_l")
        if winter:
            b.cyl("brass", 0, 0, 0.98, 1.10, 0.52, 0.60, 24)
            b.cyl("coal", 0, 0, 1.10, 1.115, 0.56, n=24)
            for i in range(70):
                a, q = r.uniform(0, 6.28), 0.54 * math.sqrt(r.random())
                b.ball("chestnut", q * math.cos(a), q * math.sin(a), 1.145, 0.030, 0.75, 7)
            for i in range(9):
                b.cyl("s_cream", -0.66 + 0.02 * (i % 3), 0.20 - 0.06 * i, 1.0, 1.16, 0.025, 0.05, 6)
            glow.append(b.m @ Vector((0, -0.1, 1.45)))
        else:
            b.box("glass2", -w + 0.05, w - 0.05, -0.30, 0.30, 0.98, 1.60)
            for z in (0.99, 1.29):
                for i in range(8):
                    for k in range(3):
                        torus(b, "simit", -0.61 + 0.175 * i, 0.315, z + 0.075 + 0.045 * k, 0.062, 0.020, 74, 0, 12)
            for i in range(5):                                      # a pile on the roof
                for k in range(3 if i % 2 else 4):
                    torus(b, "simit", -0.44 + 0.22 * i, 0, 1.69 + 0.042 * k, 0.085, 0.024, 90, 30 * k, 14)
        for u in (-w, w):
            for v in (-0.32, 0.32):
                b.box("gilt", u - 0.025, u + 0.025, v - 0.025, v + 0.025, 0.98, 2.15)
        n = 10
        for k in range(n):
            u0, u1 = -w - 0.18 + (2 * w + 0.36) * k / n, -w - 0.18 + (2 * w + 0.36) * (k + 1) / n
            m = "s_red" if k % 2 else "s_white"
            b._add(m, [(u0, -0.5, 2.15), (u1, -0.5, 2.15), (u1, 0, 2.42), (u0, 0, 2.42), (u1, 0.55, 2.15), (u0, 0.55, 2.15), (u1, 0.56, 2.02), (u0, 0.56, 2.02)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7), (7, 6, 4, 5), (5, 4, 2, 3)])
        if winter:
            drift(b, -w - 0.15, w + 0.15, 0.40, 2.22, 0.11, 4)
        b.bar("iron", (w, 0, 0.90), (w + 0.45, 0, 0.98), 0.04)
    a = math.radians(look_at_viewer(x, y))
    vendor(b, x + 1.12 * math.cos(a), y + 0.12 + 1.12 * math.sin(a), look_at_viewer(x + 1.1, y) - 14, r, "warm" if winter else "point", winter, "s_white")
    return glow


def eye_bead(b, u, v, z, R, turn=0.0):
    """Blue glass eye against bad luck."""
    with b.push(u, v, z, turn):
        for m, q, d in (("naz_blue", 1.0, 0.020), ("naz_white", 0.62, 0.026), ("naz_sky", 0.44, 0.031), ("dark", 0.22, 0.035)):
            b.extrude(m, [(R * q * math.cos(t), R * q * math.sin(t)) for t in [2 * math.pi * i / 16 for i in range(16)]], -d, d)


def eye_tree(b, mats, r):
    """Small bare tree, hung with glass eyes and ribbons."""
    x, y = at(*TREE), TREE[1]
    tips = tree("eyes", mats, (), x, y, (0.05, 0.0), 3.6, 17, 0, 0.1, depth=2)
    r.shuffle(tips)
    tips = tips[:62]
    b.cyl("marble", x, -y, 0, 0.30, 0.62, n=20)
    b.cyl("earth", x, -y, 0.30, 0.32, 0.54, n=20)
    for i, p in enumerate(tips):
        l, R = r.uniform(0.10, 0.50), r.choice((0.055, 0.065, 0.075, 0.095))
        b.bar("s_red" if i % 3 else "s_yellow", (p.x, -p.y, p.z), (p.x, -p.y, p.z - l), 0.008)
        eye_bead(b, p.x, -p.y, p.z - l - R, R, r.uniform(-30, 30) + look_at_viewer(x, y))


def old_marble(b):
    """Pieces of the first church that lie before the present one."""
    x, y = at(1226, 12.6), 12.6
    with b.push(x, -y, 0, 12):                                      # a capital with leaves, the cats like it
        b.cyl("marble", 0, 0, 0, 0.10, 0.36, 0.34, 20)
        b.cyl("marble", 0, 0, 0.10, 0.50, 0.27, 0.36, 20)
        for row, (z, w) in enumerate(((0.12, 0.30), (0.28, 0.335))):
            for k in range(12):
                a = 2 * math.pi * (k + 0.5 * row) / 12
                b.ball("marble", w * math.cos(a), w * math.sin(a), z + 0.10, 0.075, 1.5, 7)
        b.box("marble", -0.40, 0.40, -0.40, 0.40, 0.50, 0.62)
    x, y = at(1068, 13.4), 13.4
    with b.push(x, -y, 0, -14):                                     # a fallen column with its shaft of drops
        tube(b, "marble", (-1.15, 0, 0.25), (0.95, 0, 0.25), 0.25, 0.235, 22)
        for u in (-1.02, 0.84):
            tube(b, "trim", (u - 0.05, 0, 0.25), (u + 0.05, 0, 0.25), 0.272, 0.272, 22)
        for i in range(9):
            for k in range(5):
                a = math.radians(-15 + 42 * k + 21 * (i % 2))
                b.ball("trim", -0.82 + 0.20 * i, 0.245 * math.cos(a), 0.25 + 0.245 * math.sin(a), 0.050, 0.8, 7)


def bench(b, x, y, turn):
    with b.push(x, -y, 0, turn):
        for u in (-0.72, 0.72):
            b.box("iron", u - 0.03, u + 0.03, -0.24, 0.22, 0, 0.42)
            b.bar("iron", (u, -0.22, 0.40), (u, -0.34, 0.92), 0.05)
        for k in range(4):
            b.box("wood3", -0.95, 0.95, -0.21 + 0.11 * k, -0.12 + 0.11 * k, 0.42, 0.455)
        for k in range(3):
            b.bar("wood3", (-0.95, -0.25 - 0.035 * k, 0.56 + 0.14 * k), (0.95, -0.25 - 0.035 * k, 0.56 + 0.14 * k), 0.06)


def board(b, mats, x, y):
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        for u in (-0.95, 0.95):
            b.box("iron", u - 0.04, u + 0.04, -0.06, 0.02, 0, 1.62)
        b.box("gilt", -1.10, 1.10, -0.02, 0.025, 0.80, 1.60)
        b.box("s_navy", -1.06, 1.06, 0.02, 0.035, 0.84, 1.56)
        text(b, mats, "SULTANAHMET", 0.232, 0, 0.040, 1.25)
        text(b, mats, "İstanbul", 0.215, 0, 0.040, 0.95)


def player(b, x, y, turn, r, plays, z=0.0, sits=False, winter=False, woman=False):
    """Musicians: white shirt, embroidered waistcoat, red sash; the singer's drum in a long dress."""
    h, skin = r.uniform(0.98, 1.05), r.choice(["skin1", "skin2"])
    low = 0.50 * h if sits else 0.0
    vest = {"saz": "s_navy", "klarnet": "s_green", "kanun": "s_wine", "darbuka": "s_navy", "riq": "s_wine"}[plays]
    with b.push(x, -y, z - low, turn):
        if sits:
            b.cyl("wood2", 0, 0, 0.50 * h, 0.88 * h, 0.20, 0.22, 12)
            b.ball("s_red", 0, 0, 0.88 * h, 0.24, 0.3, 12)
            for s in (-0.10, 0.10):
                tube(b, "dark2", (s, 0, 0.95 * h), (s * 1.9, 0.42 * h, 0.97 * h), 0.092 * h, 0.078 * h)
                tube(b, "dark2", (s * 1.9, 0.42 * h, 0.97 * h), (s * 1.9, 0.38 * h, 0.54 * h), 0.066 * h, 0.050 * h)
                b.box("dark", s * 1.9 - 0.05, s * 1.9 + 0.05, 0.32 * h, 0.58 * h, 0.50 * h, 0.57 * h)
        elif woman:
            b.cyl("s_wine", 0, 0, 0.05 * h, 0.96 * h, 0.33 * h, 0.135 * h, 18)
            for q in (0.14, 0.24):
                b.cyl("gilt", 0, 0, q * h, (q + 0.02) * h, (0.325 - 0.20 * q) * h, n=18)
        else:
            legs(b, h, "dark2")
        b.cyl("s_white", 0, 0, 0.88 * h, 1.18 * h, 0.148 * h, 0.174 * h, 12)
        b.cyl(vest, 0, 0, 0.98 * h, 1.19 * h, 0.172 * h, 0.186 * h, 14)
        b.cyl(vest, 0, 0, 1.19 * h, 1.38 * h, 0.186 * h, 0.105 * h, 14)
        b.cyl("s_red", 0, 0, 0.88 * h, 0.985 * h, 0.170 * h, 0.174 * h, 14)
        for s in (-1, 1):
            b.bar("gilt", (s * 0.050 * h, 0.178 * h, 1.02 * h), (s * 0.055 * h, 0.120 * h, 1.34 * h), 0.016)
        b._add("s_white", [(-0.050 * h, 0.168 * h, 1.34 * h), (0.050 * h, 0.168 * h, 1.34 * h), (0.0, 0.200 * h, 1.02 * h)], [(0, 1, 2), (2, 1, 0)])
        head(b, h, skin, None if woman else "hair1" if r.random() < 0.5 else None)
        b.ball("hair1", 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if woman:
            b.ball("hair1", 0, -0.085, 1.47 * h, 0.105 * h, 2.0, 10)
            b.cyl("gilt", 0, 0, 1.655 * h, 1.675 * h, 0.108 * h, n=14)
        else:
            b.box("hair1", -0.042 * h, 0.042 * h, 0.095 * h, 0.120 * h, 1.540 * h, 1.558 * h)
        if winter:
            b.ball("knit1", 0, -0.01, 1.64 * h, 0.117 * h, 1.10, 12, True)
            b.cyl("s_red", 0, 0, 1.35 * h, 1.46 * h, 0.125 * h, 0.095 * h, 12)
        arms(b, r, h, plays, "s_white", skin, True)
        if plays == "saz":                                          # long neck, body like half a pear
            for u, zz, w in ((-0.17, 1.00, 0.150), (-0.08, 1.03, 0.130), (0.01, 1.06, 0.092), (0.07, 1.08, 0.060)):
                b.ball("wood3", u * h, 0.245, zz * h, w * h, 0.96, 14)
                b.extrude("wood4", disc(w * 0.96 * h, 20), 0.285, 0.340 + 0.002 * u, u * h, zz * h)
            b.bar("wood2", (0.08 * h, 0.325, 1.085 * h), (0.86 * h, 0.27, 1.36 * h), 0.032)
            for k in range(9):
                t = k / 9
                b.ball("s_white", (0.14 + 0.66 * t) * h, 0.345 - 0.055 * t, (1.105 + 0.235 * t) * h, 0.0085, 1, 5)
            b.box("wood2", 0.83 * h, 0.95 * h, 0.25, 0.29, 1.34 * h, 1.395 * h)
            b.box("dark", -0.24 * h, -0.22 * h, 0.34, 0.352, 0.94 * h, 1.05 * h)
        elif plays == "klarnet":
            p, q = Vector((0.0, 0.125 * h, 1.535 * h)), Vector((0.015, 0.50 * h, 1.00 * h))
            tube(b, "dark", tuple(p), tuple(q), 0.014, 0.019, 9)
            tube(b, "dark", tuple(q), tuple(q + (q - p).normalized() * 0.09), 0.019, 0.045, 12)
            for k in range(6):
                c = p.lerp(q, 0.22 + 0.13 * k)
                b.ball("silver", c.x + 0.016, c.y + 0.012, c.z, 0.012, 1, 6)
        elif plays == "kanun":                                      # zither across the knees
            b._add("wood4", [(c[0] * h, c[1] * h, z_ * h) for z_ in (0.985, 1.035) for c in ((-0.42, 0.20), (0.34, 0.20), (0.10, 0.58), (-0.42, 0.58))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            for k in range(12):
                v = 0.22 + 0.029 * k
                b.bar("s_cream", (-0.40 * h, v * h, 1.045 * h), ((0.33 - 0.64 * (v - 0.20)) * h, v * h, 1.045 * h), 0.005)
        elif plays == "darbuka":
            tube(b, "silver", (-0.34, 0.34, 1.02), (-0.10, 0.34, 1.045), 0.110, 0.062, 16)
            tube(b, "silver", (-0.10, 0.34, 1.045), (0.06, 0.34, 1.065), 0.062, 0.145, 16)
            tube(b, "tile_t", (0.06, 0.34, 1.065), (0.16, 0.34, 1.078), 0.146, 0.151, 16)
            tube(b, "s_white", (0.16, 0.34, 1.078), (0.172, 0.34, 1.080), 0.148, 0.144, 16)
        elif plays == "riq":                                        # frame drum with jingles
            b.frame("wood2", disc(0.185, 22), disc(0.165, 22), 0.36, 0.42, 0.0, 1.30 * h)
            b.extrude("s_cream", disc(0.167, 22), 0.395, 0.405, 0.0, 1.30 * h)
            for k in range(8):
                a = 2 * math.pi * k / 8 + 0.2
                b.ball("brass", 0.180 * math.cos(a), 0.39, 1.30 * h + 0.180 * math.sin(a), 0.026, 1, 6)


def band(b, r, time):
    """Five musicians on carpets, a red awning over them."""
    x, y = at(*BAND), BAND[1]
    turn = look_at_viewer(x, y)
    a = math.radians(turn)
    spot = lambda u, v: (x + u * math.cos(a) + v * math.sin(a), y - (v * math.cos(a) - u * math.sin(a)))
    with b.push(x, -y, 0, turn):
        b.box("wood2", -2.75, 2.75, -1.15, 1.05, 0, 0.20)
        b.box("gilt", -2.77, 2.77, 1.05, 1.07, 0.04, 0.08)
        for u in (-2.65, 2.65):
            tube(b, "wood2", (u, -1.05, 0), (u, -1.05, 2.95), 0.040, n=8)
            tube(b, "wood2", (u, 1.0, 0), (u, 1.0, 2.55), 0.036, n=8)
            b.ball("gilt", u, 1.0, 2.62, 0.055, 1, 8)
        n = 18
        for k in range(n):
            u0, u1 = -2.85 + 5.7 * k / n, -2.85 + 5.7 * (k + 1) / n
            m = "s_wine" if k % 2 else "s_cream"
            b._add(m, [(u0, -1.15, 2.98), (u1, -1.15, 2.98), (u1, 0, 2.90), (u0, 0, 2.90), (u1, 1.25, 2.56), (u0, 1.25, 2.56)], [(0, 1, 2, 3), (3, 2, 4, 5), (3, 2, 1, 0), (5, 4, 2, 3)])
            b._add(m, [(u0, 1.25, 2.56), (u1, 1.25, 2.56), (u1, 1.27, 2.42), ((u0 + u1) / 2, 1.27, 2.30), (u0, 1.27, 2.42)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])
        if time == "night":
            drift(b, -2.85, 2.85, 1.08, 2.63, 0.13, 7)
    rug(b, *spot(-1.35, 0.10), turn + 2, 2.3, 1.9, "w_red", "w_cream", "w_blue", 0.235)
    rug(b, *spot(1.30, 0.05), turn - 3, 2.3, 1.9, "w_blue", "w_cream", "w_red", 0.235)
    for u, v, plays, sits, woman in ((-2.05, 0.15, "kanun", True, False), (-1.0, 0.30, "saz", False, False), (0.05, 0.45, "riq", False, True), (1.05, 0.25, "klarnet", False, False), (2.05, 0.15, "darbuka", True, False)):
        p, q = spot(u, v)
        player(b, p, q, look_at_viewer(p, q) + r.uniform(-10, 10), r, plays, 0.24, sits, time == "night", woman)
    return [Vector((*spot(u, 0.9), 2.45)) for u in (-1.6, 1.6)]


def tea_table(b, r, x, y, time):
    """Low brass table, stools, tea in glasses like tulips."""
    b.cyl("brass", x, -y, 0.42, 0.45, 0.36, n=22)
    b.cyl("wood2", x, -y, 0, 0.42, 0.05, 0.16, 8)
    for k in range(3):
        a = 2.1 * k + 0.5
        u, v = x + 0.19 * math.cos(a), -y + 0.19 * math.sin(a)
        b.cyl("s_white", u, v, 0.45, 0.458, 0.058, n=12)
        b.cyl("tea", u, v, 0.458, 0.53, 0.022, 0.030, 9)
    for q in (-1, 1):
        xx = x + q * 0.80
        b.cyl("wood3", xx, -y, 0, 0.40, 0.17, 0.19, 10)
        b.cyl("w_red" if q > 0 else "w_blue", xx, -y, 0.40, 0.46, 0.20, n=14)
        person(b, xx, y, look_at_viewer(xx, y) - q * 40, r, time, r.choice(("tea2", "clap", "tea2")), sits=True, z=0.0)


sakkara.HANDS["tea2"] = ((0.10, 0.30, 1.26), (-0.25, 0.06, 0.84))


def person(b, x, y, turn, r, time, does=None, child=False, sits=False, z=0.0):
    """Visitors dressed for the season."""
    if time != "night":
        visitor(b, x, y, turn, r, {"tea2": "crossed", "clap": "cheer"}.get(does, does), child, z, sits)
    else:
        citizen(b, x, y, turn, r, does, wet=False, child=child, sits=sits, z=z)


def snow_cat(b, x, y):
    """No snowman here, a cat as tall as a child; its eyes are two glass beads."""
    with b.push(x, -y, 0, look_at_viewer(x, y) - 14):
        b.ball("snow", 0, 0, 0.34, 0.42, 0.92, 20)
        b.ball("snow", 0, 0.03, 0.78, 0.30, 1.05, 18)
        b.ball("snow", 0, 0.06, 1.18, 0.24, 0.88, 18)
        for s in (-1, 1):
            b.cyl("snow", s * 0.13, 0.05, 1.31, 1.52, 0.085, 0.01, 8)
            tube(b, "snow", (s * 0.13, 0.22, 0.60), (s * 0.13, 0.40, 0.08), 0.085, 0.085, 10)
            b.ball("snow", s * 0.13, 0.45, 0.06, 0.095, 0.7, 10)
            eye_bead(b, s * 0.090, 0.265, 1.225, 0.042)
            for k in range(3):
                b.bar("wood2", (s * 0.06, 0.275, 1.12 - 0.01 * k), (s * 0.30, 0.25, 1.17 - 0.055 * k), 0.010)
        b.ball("s_red", 0, 0.30, 1.145, 0.026, 0.8, 8)
        chain(b, "snow", [(0.25, -0.20, 0.16, 0.085), (0.52, -0.05, 0.10, 0.080), (0.56, 0.22, 0.09, 0.072), (0.40, 0.42, 0.08, 0.060)], 10)
        b.cyl("s_red", 0, 0.03, 0.96, 1.05, 0.245, 0.235, 16)
        tube(b, "s_red", (0.14, 0.22, 1.0), (0.18, 0.32, 0.66), 0.055, 0.065, 8)


def life(b, mats, time):
    winter, lit = time == "night", time != "day"
    r = random.Random({"day": 4, "evening": 15, "night": 27}[time])
    posts = []
    for px, y in ((-150, 12.0), (352, 11.8), (1482, 11.6), (1965, 10.6)):
        posts += lamp_post(b, at(px, y), y)
    posts2 = []
    for px, y in ((640, 30.5), (1290, 30.5), (700, 49.0), (1232, 49.0), (430, 26.0), (1530, 27.0), (880, 66.0), (1052, 66.0)):
        posts2 += lamp_post(b, at(px, y), y, 4.2)
    glow = lamp_stall(b, mats, r, time)
    coals = simit_cart(b, mats, at(460, 12.6), 12.6, r, time)
    stage = band(b, r, time)
    eye_tree(b, mats, r)
    old_marble(b)
    board(b, mats, at(742, 12.3), 12.3)
    if not winter:
        bench(b, at(905, 12.8), 12.8, look_at_viewer(at(905, 12.8), 12.8) + 8)
    bench(b, at(2190, 11.0), 11.0, look_at_viewer(at(2190, 11.0), 11.0))
    # cats
    cat(b, at(1226, 12.6), 12.6, -58, "tabby", "sit", 1.15, 0.62)                                        # the lady of the house
    if not winter:
        cat(b, at(876, 12.75), 12.75, 20, "ginger", "sleep", 1.1, 0.455)
        cat(b, at(946, 12.75), 12.75, -70, "black", "loaf", 1.0, 0.455, -1)
    cat(b, at(1146, 10.9), 10.9, 172, "calico", "walk", 1.1)
    cat(b, at(1058, 13.4), 13.4, -60, "white", "loaf", 1.05, 0.49)
    cat(b, at(300, 11.0), 11.0, -40, "sand", "sit", 1.1)
    cat(b, at(1452, 11.9), 11.9, 200, "black", "sit", 1.05)
    cat(b, at(1555, 11.6), 11.6, 190, "ginger", "loaf", 1.0)
    if not winter:
        cat(b, at(512, 11.3), 11.3, 160, "tabby", "sit", 0.95)                                           # hopes for a piece of simit
        for px, y, t in ((640, 10.9, 30), (668, 11.1, 200), (1300, 11.0, 20)):
            gull(b, at(px, y), y, 0, t, 0.95)
    # people
    spots = [(-240, 11.6, 2), (-70, 11.0, 2), (560, 15.6, 2), (2085, 11.2, 2), (2350, 10.8, 2), (2480, 12.0, 2)]
    if not winter:
        spots += [(800, 16.4, 2), (1140, 16.2, 1)]
    for px, y, n in spots:
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.66, 0.9)
            d = y + r.uniform(-0.3, 0.3)
            does = None if not winter else r.choice(["umbrella", "crossed", "photo", "point", "mug", "umbrella"])
            person(b, x, d, look_at_viewer(x, d) + r.uniform(-30, 30), r, time, does, r.random() < 0.18)
    for px, y in ((-20, 12.6), (1968, 12.9)):
        tea_table(b, r, at(px, y), y, time)
    for i in range({"day": 64, "evening": 74, "night": 38}[time]):   # on the ways of the garden
        y = 29 + 42 * r.random() ** 1.2
        px = r.uniform(440, 1500)
        x = at(px, y)
        if math.hypot(x - BASIN[0], y - BASIN[1]) < BASIN[2] + 1.4:
            continue
        does = None if not winter else r.choice(["umbrella", "crossed", "", "photo", "point"])
        person(b, x, y, look_at_viewer(x, y) + (180 if r.random() < 0.55 else 0) + r.uniform(-50, 50), r, time, does, r.random() < 0.2)
    for s in (-1, 1):                                               # before the houses and the fountain house
        for i in range(12 if not winter else 6):
            y = r.uniform(30, 44)
            x = at(r.uniform(-250, 380), y) if s < 0 else at(r.uniform(1560, 2300), y)
            person(b, x, y, look_at_viewer(x, y) + r.uniform(-90, 90), r, time, None if not winter else r.choice(["umbrella", "", "crossed"]), r.random() < 0.2)
    if winter:
        x, y = at(905, 11.4), 11.4
        snow_cat(b, x, y)
        for dx, dy, t, does in ((-0.95, 0.15, -48, "point"), (1.0, 0.35, 55, "cheer")):
            citizen(b, x + dx, y + dy, t, r, does, child=True)
        for px, y_, t, does in ((1085, 16.4, -60, "throw"), (1262, 16.2, 70, "cheer")):                  # a fight with snowballs
            citizen(b, at(px, y_), y_, t, r, does, child=True)
        for k in range(3):
            b.ball("snow", at(1130 + 38 * k, 16.3), -16.3, 1.35 + 0.18 * math.sin(1.0 + k), 0.055, 1, 8)
    return posts, posts2, glow, coals, stage


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def snowed(lo, hi, rough=0.35):
    """White on everything that is not steep."""
    def extra(N, L, geo, col):
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], sep.inputs[0])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.8, 5.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        k = math_node(N, L, "ADD", sep.outputs["Z"], math_node(N, L, "MULTIPLY", math_node(N, L, "SUBTRACT", n.outputs["Fac"], 0.5), rough))
        f = ramp_node(N, L, k, [(lo, (0, 0, 0)), (hi, (1, 1, 1))])
        mix = N.new("ShaderNodeMixRGB")
        L.new(f, mix.inputs[0])
        L.new(col, mix.inputs[1])
        mix.inputs[2].default_value = (0.80, 0.84, 0.92, 1)
        return mix.outputs[0]
    return extra


def trodden(N, L, geo, col):
    """Snow on the ways, here and there walked through to the stone."""
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 0.55, 7.0, 0.66
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    f = ramp_node(N, L, n.outputs["Fac"], [(0.40, (0.14, 0.14, 0.14)), (0.53, (0.94, 0.94, 0.94))])
    white = N.new("ShaderNodeMixRGB")
    L.new(f, white.inputs[0])
    L.new(col, white.inputs[1])
    white.inputs[2].default_value = (0.74, 0.79, 0.88, 1)
    return white.outputs[0]


def paving(snow):
    """Slabs of light granite, laid in running bond; in winter trodden snow lies on them."""
    def extra(N, L, geo, col):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(14))
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        br = N.new("ShaderNodeTexBrick")
        br.offset, br.squash = 0.5, 1.0
        br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (0.84, 0.82, 0.79, 1), (1.14, 1.10, 1.05, 1)
        br.inputs["Mortar"].default_value = (0.56, 0.53, 0.50, 1)
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value, br.inputs["Mortar Smooth"].default_value = 0.012, 0.3
        br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = 0.66, 0.33
        L.new(mp.outputs["Vector"], br.inputs["Vector"])
        m = N.new("ShaderNodeMixRGB")
        m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, m.inputs[1])
        L.new(br.outputs["Color"], m.inputs[2])
        return trodden(N, L, geo, m.outputs[0]) if snow else m.outputs[0]
    return extra


def see_through(m, share, tint=(1, 1, 1)):
    """Part of the light passes straight on: water in the air, thin glass."""
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N["Material Output"]
    old = out.inputs["Surface"].links[0].from_socket
    t = N.new("ShaderNodeBsdfTransparent")
    t.inputs["Color"].default_value = (*tint, 1)
    mix = N.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = share
    L.new(old, mix.inputs[1])
    L.new(t.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])


def pieces(m, colours, power):
    """Lamp glass: small pieces in the given colours, lit from inside, dark joints."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    co = N.new("ShaderNodeTexCoord")
    v, e = N.new("ShaderNodeTexVoronoi"), N.new("ShaderNodeTexVoronoi")
    e.feature = "DISTANCE_TO_EDGE"
    for q in (v, e):
        q.inputs["Scale"].default_value = 24.0
        L.new(co.outputs["Object"], q.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor")
    L.new(v.outputs["Color"], sep.inputs[0])
    n = len(colours)
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "CONSTANT"
    while len(cr.color_ramp.elements) < n:
        cr.color_ramp.elements.new(0.5)
    for i, (el, c) in enumerate(zip(cr.color_ramp.elements, colours)):
        el.position, el.color = i / n, (*c, 1)
    L.new(sep.outputs[0], cr.inputs["Fac"])
    joint = ramp_node(N, L, e.outputs["Distance"], [(0.02, (0.05, 0.04, 0.03)), (0.09, (1, 1, 1))])
    mix = N.new("ShaderNodeMixRGB")
    mix.blend_type, mix.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(cr.outputs["Color"], mix.inputs[1])
    L.new(joint, mix.inputs[2])
    L.new(mix.outputs[0], bsdf.inputs["Base Color"])
    L.new(mix.outputs[0], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = power


def materials(time):
    winter, lit = time == "night", time != "day"
    air = {"day": ((0.66, 0.78, 0.90), 1500), "evening": ((0.74, 0.46, 0.50), 1300), "night": ((0.110, 0.130, 0.240), 620)}[time]
    M = Materials(*air)
    plain = M.make

    def make(name, color, snow=None, **k):
        """snow = how flat a place has to be to keep it (None: never)."""
        if winter and snow:
            step = snowed(snow, min(0.99, snow + 0.14))
            k["extra"] = both(k["extra"], step) if k.get("extra") else step
        return plain(name, color, **k)
    make("pave", (0.52, 0.475, 0.415), rough=0.62 if not winter else 0.75, vary=0.06, scale=0.8, extra=both(paving(winter), patches(4.0, (0.88, 0.88, 0.88), (1.09, 1.08, 1.07), 4.0)))
    for n, c in (("grey", (0.42, 0.40, 0.38)), ("white", (0.64, 0.61, 0.56)), ("red", (0.40, 0.17, 0.14)), ("green", (0.16, 0.27, 0.22)), ("sand", (0.60, 0.45, 0.27))):
        make("in_" + n, c, rough=0.5, vary=0.10, scale=3.0, extra=both(patches(0.5, (0.82, 0.82, 0.84), (1.14, 1.12, 1.10), 7.0), trodden) if winter else patches(0.5, (0.82, 0.82, 0.84), (1.14, 1.12, 1.10), 7.0))
    make("lawn", (0.105, 0.215, 0.050), 0.4, vary=0.25, scale=2.2, extra=patches(3.0, (0.80, 0.84, 0.80), (1.18, 1.14, 1.05), 5.0))
    make("kerb", (0.58, 0.55, 0.51), 0.75, vary=0.10, scale=1.5)
    make("rosy", (0.590, 0.340, 0.255), 0.72, vary=0.10, scale=0.16, streaks=0.20, extra=patches(7.0, (0.86, 0.85, 0.86), (1.12, 1.08, 1.03), 6.0, (1, 1, 0.5)))
    make("rosy2", (0.640, 0.385, 0.290), 0.72, vary=0.10, scale=0.16, streaks=0.20)
    make("plaster", (0.650, 0.475, 0.360), 0.72, vary=0.10, scale=0.16, streaks=0.22, extra=patches(9.0, (0.86, 0.84, 0.83), (1.10, 1.07, 1.04), 6.0, (1, 1, 0.5)))
    make("trim", (0.760, 0.690, 0.590), 0.78, vary=0.07, scale=0.4, streaks=0.10)
    make("trim2", (0.640, 0.580, 0.500), 0.78, vary=0.07, scale=0.4, streaks=0.10)
    make("stone", (0.660, 0.620, 0.555), 0.78, vary=0.09, scale=0.4, streaks=0.16)
    make("brick", (0.440, 0.185, 0.130), 0.78, vary=0.12, scale=0.6, streaks=0.14)
    make("marble", (0.780, 0.770, 0.745), 0.80, vary=0.06, scale=1.2, extra=patches(0.6, (0.86, 0.87, 0.90), (1.05, 1.05, 1.04), 7.0))
    make("lead", (0.245, 0.285, 0.325), 0.34 if winter else None, rough=0.66, vary=0.10, scale=0.3, streaks=0.10)
    make("lead2", (0.175, 0.208, 0.245), 0.42, rough=0.66, vary=0.08, scale=0.3)
    make("gilt", (0.860, 0.600, 0.160), rough=0.26, vary=0.05, emit=(1.0, 0.68, 0.25) if lit else None, power=0.35)
    make("glass", (0.060, 0.085, 0.115), rough=0.14, vary=0.2)
    make("warm", (0.9, 0.7, 0.4), emit=(1.0, 0.60, 0.24), power=1.15)
    make("warm3", (0.9, 0.7, 0.4), emit=(1.0, 0.72, 0.40), power=0.85)
    make("lattice", (0.560, 0.500, 0.420), vary=0.05)
    make("lattice2", (0.330, 0.200, 0.110), vary=0.1)
    make("far", (0.420, 0.420, 0.440), vary=0.06, scale=0.05)
    make("far2", (0.300, 0.330, 0.380), 0.5, vary=0.06, scale=0.05)
    for n, c in (("h_pink", (0.690, 0.330, 0.330)), ("h_yellow", (0.800, 0.560, 0.200)), ("h_blue", (0.190, 0.360, 0.500)), ("h_green", (0.270, 0.440, 0.300)), ("h_cream", (0.760, 0.650, 0.470)), ("h_red", (0.480, 0.110, 0.085))):
        make(n, c, 0.75, vary=0.08, scale=0.8, streaks=0.12)
    make("white", (0.830, 0.810, 0.760), 0.78, vary=0.04)
    make("tiles", (0.540, 0.215, 0.120), 0.35, vary=0.22, scale=3.0)
    make("door", (0.140, 0.085, 0.050), vary=0.15)
    make("eaves", (0.620, 0.420, 0.200), vary=0.12, scale=1.5, extra=patches(0.9, (0.75, 0.85, 0.9), (1.25, 1.05, 0.85), 2.0))
    make("tile_t", (0.030, 0.300, 0.420), rough=0.25, vary=0.10, scale=3.0, extra=patches(0.26, (0.55, 0.75, 1.1), (3.4, 1.9, 1.2), 2.0, lo=0.46, hi=0.56))
    make("tile_r", (0.620, 0.090, 0.060), rough=0.25, vary=0.10, scale=3.0, extra=patches(0.22, (0.55, 0.9, 1.6), (1.3, 3.2, 3.4), 2.0, lo=0.48, hi=0.58))
    make("pool", (0.030, 0.170, 0.210), rough=0.08, vary=0.15, scale=0.6)
    make("ice", (0.620, 0.720, 0.800), 0.9, rough=0.15, vary=0.10, scale=0.5)
    make("icicle", (0.780, 0.880, 0.960), rough=0.12, vary=0.03)
    make("spray", (0.900, 0.950, 1.000), rough=0.4, vary=0.03)
    see_through(M["spray"], 0.50)
    make("foam", (0.920, 0.950, 0.970), rough=0.7, vary=0.04)
    see_through(M["foam"], 0.25)
    make("snow", (0.840, 0.870, 0.930), rough=0.8, vary=0.04, scale=3.0)
    make("box", (0.050, 0.120, 0.040), 0.42, vary=0.35, scale=3.0)
    make("core", (0.020, 0.045, 0.022), vary=0.2)
    make("cypress", (0.030, 0.080, 0.042), 0.62, vary=0.35, scale=1.5)
    make("stalk", (0.120, 0.300, 0.080), vary=0.25, scale=6.0)
    for n, c in (("red", (0.760, 0.030, 0.035)), ("yellow", (0.950, 0.680, 0.040)), ("white", (0.900, 0.880, 0.820)), ("pink", (0.900, 0.280, 0.420)), ("violet", (0.300, 0.060, 0.360)), ("orange", (0.930, 0.330, 0.040))):
        make("t_" + n, c, rough=0.5, vary=0.10, scale=8.0)
    make("bark", (0.190, 0.140, 0.105), 0.52, vary=0.25, scale=3.0)
    make("bark2", (0.400, 0.360, 0.290), 0.52, vary=0.20, scale=2.0, extra=patches(0.5, (0.70, 0.72, 0.66), (1.20, 1.16, 1.05), 4.0))
    for n, c in (("judas1", (0.800, 0.190, 0.470)), ("judas2", (0.680, 0.120, 0.420)), ("leaf1", (0.110, 0.240, 0.050)), ("leaf2", (0.075, 0.180, 0.045)), ("leaf3", (0.180, 0.300, 0.070))):
        make(n, c, vary=0.30, scale=1.2)
    make("earth", (0.120, 0.080, 0.050), 0.6, vary=0.2, scale=5.0)
    for n, c in (("naz_blue", (0.010, 0.060, 0.480)), ("naz_white", (0.900, 0.920, 0.940)), ("naz_sky", (0.110, 0.480, 0.800))):
        make(n, c, rough=0.10, vary=0.02, emit=c if lit else None, power=0.35)
    for n, c in (("c_grey", (0.300, 0.275, 0.245)), ("c_dark", (0.085, 0.075, 0.068)), ("c_white", (0.840, 0.810, 0.760)), ("c_ginger", (0.720, 0.330, 0.095)), ("c_ginger2", (0.480, 0.185, 0.045)), ("c_black", (0.028, 0.026, 0.030)), ("c_sand", (0.720, 0.580, 0.400))):
        make(n, c, vary=0.10, scale=9.0)
    make("nose", (0.620, 0.260, 0.240), vary=0.05)
    for n, c in (("green", (0.300, 0.780, 0.180)), ("gold", (0.950, 0.640, 0.080)), ("blue", (0.220, 0.600, 0.950))):
        make("eye_" + n, c, rough=0.08, vary=0.02, emit=c, power=0.5 if lit else 0.15)
    make("iron", (0.045, 0.060, 0.055), 0.8, rough=0.5, vary=0.1)
    make("dark", (0.030, 0.030, 0.034), rough=0.45, vary=0.1)
    make("dark2", (0.085, 0.085, 0.095), rough=0.7, vary=0.1)
    make("black", (0.020, 0.020, 0.024), rough=0.5)
    make("globe", (0.94, 0.92, 0.86), rough=0.3, vary=0.02, emit=(1.0, 0.76, 0.42) if lit else None, power=5.0)
    make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.78, 0.46), power=8.0)
    make("brass", (0.700, 0.450, 0.140), rough=0.28, vary=0.08)
    make("silver", (0.72, 0.73, 0.76), rough=0.25, vary=0.05)
    make("wood", (0.220, 0.120, 0.060), 0.85, vary=0.2, scale=4.0)
    make("wood2", (0.300, 0.165, 0.080), 0.85, vary=0.2, scale=4.0)
    make("wood3", (0.460, 0.230, 0.090), 0.85, rough=0.5, vary=0.2, scale=4.0)
    make("wood4", (0.720, 0.470, 0.220), rough=0.4, vary=0.15, scale=5.0)
    make("simit", (0.560, 0.260, 0.070), rough=0.6, vary=0.30, scale=30.0)
    make("chestnut", (0.230, 0.085, 0.030), rough=0.35, vary=0.25, scale=12.0)
    make("coal", (0.120, 0.030, 0.010), emit=(1.0, 0.24, 0.04), power=1.8)
    make("glass2", (0.300, 0.260, 0.200), rough=0.10, vary=0.05)
    make("teaglass", (0.620, 0.200, 0.050), rough=0.1, vary=0.05)
    make("tea", (0.480, 0.110, 0.030), rough=0.1, vary=0.05)
    make("letters", (0.95, 0.93, 0.86), rough=0.5, vary=0.0, emit=(0.95, 0.92, 0.82) if lit else None, power=0.6)
    make("gold_l", (0.980, 0.760, 0.200), rough=0.4, vary=0.0, emit=(1.0, 0.76, 0.22) if lit else None, power=0.6)
    make("gull_grey", (0.42, 0.45, 0.49), vary=0.05)
    make("straw", (0.80, 0.62, 0.32), vary=0.1)
    make("felt", (0.62, 0.45, 0.22), vary=0.1)
    make("gold2", (0.80, 0.50, 0.12), rough=0.3)
    make("steel", (0.55, 0.57, 0.60), rough=0.4, vary=0.08)
    for n, c in (("skin1", (0.660, 0.430, 0.310)), ("skin5", (0.740, 0.510, 0.390)), ("skin2", (0.500, 0.295, 0.190)), ("skin3", (0.270, 0.145, 0.090)), ("skin4", (0.13, 0.068, 0.043)), ("hair1", (0.032, 0.022, 0.018)), ("hair2", (0.140, 0.070, 0.032)),
                 ("hair3", (0.420, 0.250, 0.110)), ("hair4", (0.560, 0.550, 0.530)), ("hair5", (0.330, 0.120, 0.045)), ("denim", (0.110, 0.180, 0.320)), ("khaki", (0.430, 0.340, 0.220)), ("boots", (0.180, 0.085, 0.040)), ("oil", (0.900, 0.560, 0.030)),
                 ("knit1", (0.780, 0.740, 0.650)), ("knit2", (0.150, 0.180, 0.240)), ("knit3", (0.330, 0.330, 0.340)), ("s_red", (0.700, 0.050, 0.045)), ("s_blue", (0.05, 0.25, 0.70)), ("s_white", (0.86, 0.85, 0.82)), ("s_cream", (0.84, 0.76, 0.60)),
                 ("s_yellow", (0.92, 0.62, 0.05)), ("s_teal", (0.03, 0.42, 0.42)), ("s_pink", (0.88, 0.30, 0.42)), ("s_green", (0.05, 0.32, 0.13)), ("s_navy", (0.035, 0.065, 0.20)), ("s_orange", (0.93, 0.33, 0.05)), ("s_violet", (0.33, 0.12, 0.52)),
                 ("s_wine", (0.340, 0.025, 0.050)), ("s_black", (0.030, 0.030, 0.036)), ("w_red", (0.520, 0.045, 0.040)), ("w_cream", (0.800, 0.690, 0.500)), ("w_blue", (0.045, 0.100, 0.270))):
        make(n, c, {"s_red": 0.80, "s_cream": 0.80, "s_wine": 0.80, "s_white": 0.80}.get(n), rough=0.45 if n == "oil" else 0.75, vary=0.08, scale=3.0)
    make("s_palms", (0.05, 0.42, 0.52), vary=0.1, scale=3.0, extra=patches(0.07, (0.55, 0.9, 0.9), (6.0, 1.7, 0.9), 2.0, lo=0.50, hi=0.56))
    R, B, T, G, Y, O, W, V = (0.95, 0.045, 0.03), (0.02, 0.09, 0.85), (0.02, 0.55, 0.62), (0.05, 0.60, 0.10), (1.0, 0.62, 0.05), (1.0, 0.25, 0.02), (1.0, 0.80, 0.52), (0.45, 0.04, 0.60)
    for i, c in enumerate(((R, O, Y, R), (B, T, W, B), (Y, O, W, Y), (T, G, W, T), (V, R, B, W), (G, Y, R, B))):
        make("lamp%d" % i, (0.5, 0.5, 0.5), rough=0.15, vary=0.0)
        pieces(M["lamp%d" % i], c, {"day": 0.55, "evening": 2.0, "night": 2.3}[time])
    return M


def lights(time, posts, posts2, glow, coals, stage, houses, fountain):
    gold = (1.0, 0.70, 0.40)
    if time == "day":
        heaven((0.80, 0.90, 1.0), (0.32, 0.56, 1.0), 0.62)
        s = light("sun", "SUN", (0, 0, 50), 4.4, (1.0, 0.93, 0.80), aim=(0.52, 0.55, 49.35))
        s.data.angle = math.radians(0.6)
        return
    x, y, turn = CHURCH
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    spot = lambda u, v, z: (x + u * c + v * n, y + u * n - v * c, z)
    if time == "evening":                                            # the sun stands low at the left
        heaven((1.0, 0.54, 0.42), (0.36, 0.30, 0.62), 0.52)
        s = light("sun", "SUN", (0, 0, 50), 3.6, (1.0, 0.48, 0.22), aim=(0.90, 0.50, 49.78))
        s.data.angle = math.radians(1.6)
        k, wall = 0.42, 0.34
    else:                                                            # snow clouds send back the light of the town
        heaven((0.34, 0.27, 0.34), (0.11, 0.13, 0.30), 0.60)
        s = light("moon", "SUN", (0, 0, 50), 0.62, (0.60, 0.72, 1.0), aim=(0.30, 0.65, 49.3))
        s.data.angle = math.radians(25)
        k, wall = 1.0, 1.0
    # the church, lit from its own roofs and from the ground
    for u, v, z, e, a, w in ((-15, 47, 3, 21000, (-14, 18, 26), 95), (15, 47, 3, 21000, (14, 18, 26), 95), (-37, 47, 3, 15000, (-32, 12, 22), 95), (36, 46, 3, 15000, (32, 12, 22), 95), (-66, 14, 4, 17000, (-44, 0, 12), 95), (0, 84, 5, 9000, (0, 50, 6), 110)):
        light("front", "SPOT", spot(u, v, z), wall * e, (1.0, 0.70, 0.42), 1.5, spot(*a), w).visible_glossy = False
    for u, v, z, e, a, w in ((-15, 27, 21, 17000, (-9, 0, 47), 90), (15, 27, 21, 17000, (9, 0, 47), 90), (-9, 30, 20, 1700, (-6, 16, 28), 110), (9, 30, 20, 1700, (6, 16, 28), 110), (-36, 24, 19, 15000, (-26, 0, 32), 90), (36, 24, 19, 15000, (26, 0, 32), 90)):
        light("roof", "SPOT", spot(u, v, z), wall * e, (1.0, 0.80, 0.58), 1.0, spot(*a), w).visible_glossy = False
    for u, v, h in ((-50, 41, 49), (-50, -40, 56), (51, 39, 52), (52, -40, 57)):
        for d in (-7, 7):
            light("minaret", "SPOT", spot(u + d, v + 11, 9), wall * 9000, (1.0, 0.86, 0.66), 0.8, spot(u, v, h * 0.62), 50).visible_glossy = False
    for p in posts:
        light("post", "POINT", (p.x, p.y - 0.22, p.z - 0.1), k * 80, gold, 0.16)
    for p in posts2:
        light("post2", "POINT", (p.x, p.y - 0.3, p.z - 0.1), k * 190, gold, 0.25).visible_glossy = False
    for i, p in enumerate(glow):
        light("glass", "POINT", (p.x, p.y - 0.28, p.z), k * 11, ((1.0, 0.45, 0.25), (0.45, 0.65, 1.0), (1.0, 0.75, 0.35), (0.45, 1.0, 0.75), (1.0, 0.40, 0.70))[i % 5], 0.12).visible_glossy = False
    for p in coals:
        light("coal", "POINT", p, 34, (1.0, 0.42, 0.14), 0.25).visible_glossy = False
    for p in stage:
        light("stage", "POINT", (p.x, p.y - 0.2, p.z), k * 62, (1.0, 0.78, 0.52), 0.2).visible_glossy = False
    for p in houses:
        light("house", "POINT", p, k * 130, (1.0, 0.68, 0.38), 0.4).visible_glossy = False
    for p in fountain:
        light("sultan", "POINT", p, k * 210, (1.0, 0.76, 0.48), 0.4).visible_glossy = False
    bx, by, R = BASIN
    for q in (-1, 1):
        light("basin", "SPOT", (bx + q * 6.5, by - 7.0, 1.0), k * 1500, (0.60, 0.85, 1.0), 0.4, (bx, by, 2.4), 70).visible_glossy = False
    for px, yy, e in ((620, 22, 1500), (1300, 22, 1500), (200, 27, 1700), (1700, 27, 1700)):                 # lamps above the garden that are not seen
        light("garden", "SPOT", (at(px, yy), yy - 4, 9), k * e, (1.0, 0.82, 0.62), 1.2, (at(px, yy), yy + 2, 0), 110).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), {"evening": 1050, "night": 640}[time], (1.0, 0.86, 0.70), 2.2, (0, 8.5, 0), 112).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    lit = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    b._add("pave", [(-420, 8, 0), (420, 8, 0), (420, -460, 0), (-420, -460, 0)], [(0, 1, 2, 3)])
    inlay(b)
    _, jets = garden(b, mats, time)
    high = hagia_sophia(b, lit)
    far_mosque(b)
    houses = old_street(b, lit, time == "night")
    fountain = sultans_fountain(b, lit, time == "night")
    posts, posts2, glow, coals, stage = life(b, mats, time)
    if time == "evening":
        string_lights(b, [(p.x, -p.y, p.z + 0.45) for p in (posts[3], posts[4])], True, 0.55, 0.9)
    b.finish(mats, "b_")
    trees(mats, time)
    if time != "night":
        plant_tulips(mats, time)
    lights(time, posts, posts2, glow, coals, stage, houses, fountain)
    name = "istanbul_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" + opt.get("--tag", "") if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.15, "night": 0.55}[time])
    if "--part" not in opt:
        edge = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda p, near, low: [round(v) for v in canvas(p)] + [round(max(low, near / p.y))]
        lamps = [dot(p, 560, 12.0) for p in posts] + [dot(p, 620, 7.0) for p in posts2] + [dot(p, 300, 8.0) for p in glow] + [dot(p, 700, 7.0) for p in high] + [dot(p, 300, 12.0) for p in coals] if lit else []
        water = [[round(v) for v in canvas(f)] + [round(v) for v in canvas(t)] + [round(h * 1100 / f.y)] for f, t, h in jets]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": lamps, "jets": water, "edge": edge, "steam": [[round(v) for v in canvas(p)] for p in coals]}, f)


if __name__ == "__main__":
    main()
