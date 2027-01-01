"""Stage "Bergen, Bryggen": own model of the old wooden houses on the harbour. Leaning
gables in red, ochre and white, between them narrow alleys; on the walls old
carvings and trophies: a stag's head, a moose, a white unicorn, a crowned
stockfish, a king with a wavy beard, dragon heads on the roof. On the left the
harbour with a tall ship, behind the roofs the mountain with its cable railway.
By day after a shower, in the evening in the rain, at night under northern lights.

    /opt/bl/bin/python tools/stages/bryggen.py day|evening|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/bryggen_<time>.png (transparent sky); paint.py adds the sky
and the brushwork. Also bryggen_<time>_points.json: lamps, steam
and the eyes that glint at night, for data/stages.json, and for the night
assets/stages/bryggen_nacht_himmel.png: where the sky is free, for the northern lights. Not to scale: moved
together for the view of the game. Same eye point as in sevilla.py.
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
import sakkara  # noqa: E402
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from dojo import put, ripples  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import arms, head  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import gull  # noqa: E402

dojo.g = sakkara.g = lambda x, y: 0.0
WATER = -1.5
START, TURN = (at(250, 54.0), 54.0), -28.0               # far end of the row; the houses stand to the right of it, turned towards the viewer
QUAY = [(-9.0, 1.0), (-13.5, 9.0), (-18.5, 18.0), (-27.0, 33.0), (-38.0, 54.0), (-47.0, 72.0), (-60.0, 96.0), (-96.0, 150.0)]      # edge of the water
RIDGE = ([150, 215, 300, 420, 560, 700, 900, 1100, 1400, 2000, 2600], [0, 12, 104, 186, 236, 270, 296, 300, 286, 310, 330])        # height of the mountain by canvas column
RAIL = ((at(596, 250), 250.0), (at(884, 600), 600.0))    # cable railway: foot and top
BAND = (1640, 15.8)
STALL = (420, 20.5)
TROLL = (1322, 22.4)

sakkara.HANDS.update({
    "fiddle": ((0.335, 0.285, 1.375), (-0.185, 0.335, 1.335)), "accordion": ((0.30, 0.25, 1.13), (-0.30, 0.25, 1.15)), "guitar": ((0.47, 0.22, 1.18), (-0.13, 0.29, 0.98)),
    "contrabass": ((0.02, 0.34, 1.52), (-0.20, 0.44, 0.98)), "drum": ((0.20, 0.38, 1.13), (-0.14, 0.40, 1.20)), "umbrella": ((0.13, 0.25, 1.22), (-0.25, 0.06, 0.84)),
    "mug": ((0.10, 0.30, 1.26), (-0.25, 0.06, 0.84)), "sell": ((0.24, 0.40, 1.08), (-0.20, 0.42, 1.12))})


def row(u, v=0.0, z=0.0):
    """Point of the world: u along the houses, v in front of them."""
    c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    return Vector((START[0] + u * c + v * s, START[1] + u * s - v * c, z))


def in_row(b):
    return b.push(START[0], -START[1], 0, TURN)


# ---------------------------------------------------------------------------
# carvings and trophies; local frame: u right, v out of the wall, z up
# ---------------------------------------------------------------------------
def chain(b, mat, pts, n=10):
    """Limb through points (u, v, z, radius)."""
    b.ball(mat, *pts[0][:3], pts[0][3], 1, n)
    for p, q in zip(pts, pts[1:]):
        tube(b, mat, p[:3], q[:3], p[3], q[3], n)
        b.ball(mat, *q[:3], q[3], 1, n)


def shield(b, s, mat="oak"):
    edge = [(0.0, -0.62), (0.30, -0.42), (0.44, -0.10), (0.42, 0.34), (0.22, 0.46), (0.0, 0.56)]
    out = [(x * s, z * s) for x, z in edge] + [(-x * s, z * s) for x, z in edge[-2:0:-1]]
    b.extrude(mat, out, 0.0, 0.09 * s)
    b.frame("gilt", [(x * 1.07, z * 1.07) for x, z in out], out, 0.0, 0.12 * s)


def stag(b, s=1.0):
    """Head of a red deer with twelve points, on a wooden shield."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    shield(b, 1.0)
    chain(b, "deer", [(0, 0.05, -0.12, 0.27), (0, 0.24, 0.02, 0.215), (0, 0.38, 0.22, 0.165), (0, 0.44, 0.36, 0.150)], 14)
    b.ball("deer2", 0, 0.13, -0.17, 0.235, 1.15, 14)                                          # pale mane at the throat
    chain(b, "deer", [(0, 0.44, 0.40, 0.155), (0, 0.60, 0.34, 0.125), (0, 0.78, 0.25, 0.085), (0, 0.88, 0.205, 0.072)], 14)
    b.ball("deer2", 0, 0.86, 0.165, 0.062, 0.8, 10)
    b.ball("dark", 0, 0.945, 0.215, 0.042, 0.8, 10)
    for q in (-1, 1):
        b.ball("eye", q * 0.118, 0.575, 0.405, 0.027, 1, 10)
        b.ball("deer2", q * 0.108, 0.555, 0.435, 0.040, 0.5, 8)
        chain(b, "deer", [(q * 0.13, 0.40, 0.47, 0.040), (q * 0.29, 0.40, 0.53, 0.062), (q * 0.42, 0.42, 0.56, 0.014)], 8)
        beam = [(q * 0.060, 0.42, 0.52, 0.054), (q * 0.17, 0.36, 0.74, 0.048), (q * 0.37, 0.32, 0.98, 0.044), (q * 0.52, 0.34, 1.24, 0.040), (q * 0.55, 0.40, 1.50, 0.032), (q * 0.47, 0.44, 1.72, 0.010)]
        chain(b, "antler", beam, 8)
        for i, tip, w in ((1, (q * 0.13, 0.66, 0.90), 0.036), (1, (q * 0.27, 0.62, 1.02), 0.030), (2, (q * 0.36, 0.64, 1.22), 0.033), (4, (q * 0.72, 0.48, 1.70), 0.030), (4, (q * 0.62, 0.30, 1.82), 0.027)):
            p = beam[i]
            m = tuple((p[k] + tip[k]) / 2 + (0, 0.02, -0.03)[k] for k in range(3))
            chain(b, "antler", [(*p[:3], w), (*m, w * 0.85), (*tip, 0.006)], 7)


def moose(b, s=1.0):
    """Moose with broad shovels and a long nose."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    shield(b, 1.0)
    chain(b, "moose", [(0, 0.05, -0.05, 0.30), (0, 0.30, 0.08, 0.24), (0, 0.46, 0.22, 0.20)], 14)
    chain(b, "moose", [(0, 0.48, 0.28, 0.190), (0, 0.72, 0.16, 0.145), (0, 0.96, -0.02, 0.135), (0, 1.08, -0.11, 0.130)], 14)
    b.ball("moose2", 0, 1.08, -0.18, 0.115, 0.8, 12)
    chain(b, "moose", [(0, 0.60, 0.02, 0.060), (0, 0.62, -0.18, 0.050), (0, 0.62, -0.32, 0.012)], 8)   # beard
    for q in (-1, 1):
        b.ball("dark", q * 0.060, 1.185, -0.085, 0.026, 1, 8)
        b.ball("eye", q * 0.140, 0.66, 0.285, 0.026, 1, 10)
        chain(b, "moose", [(q * 0.15, 0.42, 0.36, 0.050), (q * 0.30, 0.40, 0.44, 0.070), (q * 0.42, 0.42, 0.46, 0.014)], 8)
        chain(b, "antler", [(q * 0.10, 0.44, 0.44, 0.050), (q * 0.36, 0.42, 0.60, 0.050), (q * 0.56, 0.42, 0.66, 0.060)], 8)
        palm = [(0.46, 0.52), (0.72, 0.50), (0.98, 0.58), (1.02, 0.72), (1.18, 0.78), (1.10, 0.92), (1.22, 1.04), (1.06, 1.10), (1.10, 1.28), (0.94, 1.22), (0.90, 1.38), (0.78, 1.20), (0.62, 1.02), (0.50, 0.80)]
        pts = [(q * x, z) for x, z in palm]
        b.extrude("antler", pts if q > 0 else pts[::-1], 0.40, 0.45)


def unicorn(b, s=1.0):
    """White unicorn leaping along a beam, seen from the side; carved and painted. Runs to the left."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    b.box("oak", -1.30, 1.25, 0.0, 0.34, -0.24, -0.06)
    for u in (-0.95, 0.90):
        b.bar("oak", (u, 0.0, -0.75), (u, 0.30, -0.24), 0.10)
    v = 0.24
    c = "horse"
    chain(b, c, [(0.62, v, 0.74, 0.245), (0.30, v, 0.84, 0.215), (-0.05, v, 0.96, 0.220), (-0.34, v, 1.10, 0.235)], 14)
    chain(b, c, [(-0.36, v, 1.14, 0.215), (-0.56, v, 1.40, 0.155), (-0.66, v, 1.66, 0.120), (-0.72, v, 1.80, 0.112)], 14)
    chain(b, c, [(-0.74, v, 1.82, 0.118), (-0.92, v, 1.70, 0.086), (-1.06, v, 1.59, 0.064)], 12)
    b.ball("dark", -1.105, v + 0.045, 1.60, 0.016, 1, 6)
    b.ball("eye", -0.80, v + 0.100, 1.84, 0.022, 1, 8)
    chain(b, c, [(-0.66, v + 0.05, 1.90, 0.030), (-0.63, v + 0.06, 2.06, 0.006)], 7)
    tip, foot = Vector((-1.36, v, 2.52)), Vector((-0.83, v, 1.90))                                # the horn, twisted
    tube(b, "gilt", tuple(foot), tuple(tip), 0.046, 0.006, 10)
    for k in range(9):
        p = foot.lerp(tip, 0.05 + k * 0.095)
        b.ball("gilt", *p, 0.054 * (1 - k * 0.09), 0.55, 9)
    for side in (-1, 1):                                                                        # front legs raised, hind legs on the beam
        d = v + side * 0.11
        k = 0.10 * side
        chain(b, c, [(-0.42, d, 1.02, 0.115), (-0.78 + k, d, 0.98 + k, 0.066), (-0.74 + k, d, 0.66 + k, 0.046), (-0.86 + k, d, 0.58 + k, 0.050)], 9)
        b.ball("gilt", -0.90 + k, d, 0.555 + k, 0.060, 0.8, 8)
        chain(b, c, [(0.66, d, 0.66, 0.175), (0.50 + k, d, 0.36, 0.090), (0.78 + k, d, 0.20, 0.052), (0.66 + k, d, 0.02, 0.046)], 9)
        b.ball("gilt", 0.63 + k, d, 0.00, 0.066, 0.7, 8)
    for k in range(9):                                                                          # mane and tail in golden locks
        t = k / 8
        p = Vector((-0.62 + 0.40 * t, v, 1.94 - 0.66 * t))
        chain(b, "gilt", [(p.x, p.y, p.z, 0.060), (p.x + 0.15, p.y + 0.06, p.z - 0.03, 0.050), (p.x + 0.20, p.y + 0.07, p.z - 0.20, 0.010)], 7)
    chain(b, "gilt", [(0.84, v, 0.84, 0.060), (1.06, v, 1.06, 0.075), (1.20, v, 0.90, 0.090), (1.16, v, 0.62, 0.080), (1.30, v, 0.36, 0.015)], 9)


def crowned_fish(b, s=1.0):
    """Golden stockfish under a crown, on a red shield that hangs from an iron arm."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    b.bar("iron", (0, 0.0, 1.50), (0, 0.50, 1.50), 0.05)
    b.bar("iron", (0, 0.0, 1.10), (0, 0.42, 1.48), 0.035)
    edge = [(0.0, -1.20), (0.34, -0.92), (0.56, -0.45), (0.60, 0.30), (0.60, 0.95), (0.30, 1.02), (0.0, 0.94)]
    out = [(x, z) for x, z in edge] + [(-x, z) for x, z in edge[-2:0:-1]]
    b.extrude("crest", out, 0.34, 0.42)
    b.frame("gilt", [(x * 1.08, z * 1.06) for x, z in out], out, 0.32, 0.46)
    for u in (-0.4, 0.4):
        b.bar("iron", (u, 0.38, 0.98), (u * 0.4, 0.38, 1.50), 0.025)
    body = [(0.00, 0.52), (0.15, 0.40), (0.205, 0.18), (0.165, -0.12), (0.085, -0.42), (0.050, -0.60), (0.20, -0.84), (0.0, -0.74)]
    b.extrude("gilt", body + [(-x, z) for x, z in body[-2:0:-1]], 0.42, 0.49)
    chain(b, "gilt", [(0, 0.47, 0.44, 0.06), (0, 0.49, 0.18, 0.105), (0, 0.48, -0.14, 0.080), (0, 0.46, -0.50, 0.030)], 10)
    for q in (-1, 1):
        for z0, z1, w in ((0.20, 0.02, 0.34), (-0.12, -0.26, 0.26)):
            b.extrude("gilt", [(q * 0.14, z0), (q * w, z1), (q * 0.12, z1 - 0.02)][:: q], 0.42, 0.47)
        b.ball("crest", q * 0.070, 0.525, 0.36, 0.022, 1, 7)
    crown = [(-0.27, 0.58), (0.27, 0.58), (0.32, 0.84), (0.19, 0.71), (0.11, 0.89), (0.0, 0.72), (-0.11, 0.89), (-0.19, 0.71), (-0.32, 0.84)]
    b.extrude("gilt", crown, 0.42, 0.50)
    for x, z in ((-0.32, 0.86), (-0.11, 0.91), (0.11, 0.91), (0.32, 0.86)):
        b.ball("gilt", x, 0.46, z, 0.034, 1, 8)


def old_king(b, s=1.0):
    """Carved head of a sea king: crown, big nose, beard like waves."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    b.ball("carved", 0, 0.10, 0.20, 0.40, 1.18, 18)
    b.ball("carved", 0, 0.42, 0.42, 0.20, 0.45, 12)                                             # brow
    chain(b, "carved", [(0, 0.48, 0.34, 0.060), (0, 0.60, 0.16, 0.080), (0, 0.58, 0.08, 0.090)], 10)
    beard = [(0.40, 0.02), (0.44, -0.16), (0.37, -0.38), (0.34, -0.56), (0.20, -0.80), (0.10, -1.02), (0.0, -1.12)]
    b.extrude("beard", beard + [(-x, z) for x, z in beard[-2::-1]], 0.02, 0.30)
    for q in (-1, 1):
        b.ball("s_white", q * 0.150, 0.440, 0.285, 0.056, 0.9, 10)
        b.ball("eye", q * 0.145, 0.490, 0.285, 0.030, 1, 8)
        chain(b, "beard", [(q * 0.06, 0.48, 0.455, 0.050), (q * 0.17, 0.48, 0.475, 0.050), (q * 0.29, 0.40, 0.425, 0.022)], 8)
        b.ball("carved", q * 0.21, 0.40, 0.11, 0.100, 0.8, 10)
        chain(b, "beard", [(0, 0.56, 0.015, 0.055), (q * 0.15, 0.53, -0.01, 0.060), (q * 0.29, 0.45, 0.055, 0.045), (q * 0.37, 0.43, 0.13, 0.012)], 9)      # moustache
        for k, u in enumerate((0.07, 0.19, 0.31, 0.40)):
            w = 0.088
            chain(b, "beard", [(q * u, 0.42 - 0.35 * u, -0.05 + 0.50 * u, w), (q * (u + 0.07), 0.46 - 0.35 * u, -0.22 + 0.36 * u, w), (q * (u - 0.02), 0.44 - 0.35 * u, -0.42 + 0.32 * u, w),
                               (q * (u * 0.9 + 0.02), 0.40 - 0.35 * u, -0.68 + 0.44 * u, w * 0.9), (q * (u * 0.55), 0.36 - 0.30 * u, -1.02 + 0.66 * u, 0.018)], 8)
    b.ball("crest", 0, 0.47, -0.065, 0.055, 0.5, 8)
    n = 14
    for k in range(n):                                                                          # crown of fish tails
        a = math.pi * (k + 0.5) / n
        u, v = 0.43 * math.cos(a), 0.10 + 0.40 * math.sin(a)
        b.ball("gilt", u, v, 0.62, 0.058, 1.0, 8)
        if k % 2 == 0:
            chain(b, "gilt", [(u, v, 0.64, 0.050), (u * 1.10, v * 1.05, 0.84, 0.030), (u * 1.16, v * 1.08, 0.98, 0.012)], 7)
            b.ball("gilt", u * 1.16, v * 1.08, 0.99, 0.034, 1, 7)


def dragon(b, mat="dragon", s=1.0):
    """Dragon head at the end of a ridge: neck in an S, open jaws."""
    b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
    chain(b, mat, [(0, -0.1, -0.15, 0.13), (0, 0.28, 0.20, 0.12), (0, 0.36, 0.58, 0.105), (0, 0.26, 0.92, 0.100), (0, 0.38, 1.20, 0.110)], 9)
    chain(b, mat, [(0, 0.40, 1.24, 0.120), (0, 0.66, 1.27, 0.085), (0, 0.90, 1.35, 0.050)], 9)
    chain(b, mat, [(0, 0.44, 1.14, 0.080), (0, 0.66, 1.06, 0.055), (0, 0.82, 1.06, 0.025)], 8)
    chain(b, "crest", [(0, 0.56, 1.16, 0.030), (0, 0.84, 1.18, 0.022), (0, 1.02, 1.10, 0.006)], 6)
    for q in (-1, 1):
        b.ball("gilt", q * 0.085, 0.52, 1.32, 0.032, 1, 7)
        chain(b, mat, [(q * 0.06, 0.36, 1.32, 0.045), (q * 0.10, 0.18, 1.50, 0.030), (q * 0.08, 0.06, 1.72, 0.006)], 7)
    for k in range(5):                                                                          # comb
        z = 0.30 + 0.20 * k
        v = (0.16, 0.24, 0.20, 0.14, 0.18)[k]
        b._add(mat, [(0, v, z), (0, v - 0.20, z + 0.16), (0, v, z + 0.18), (0.02, v, z + 0.09)], [(0, 1, 2), (2, 1, 0)])


# ---------------------------------------------------------------------------
# the houses
# ---------------------------------------------------------------------------
def half_width(w, eave, ridge, z):
    return w / 2 if z <= eave else w / 2 * max(0.0, (ridge - z) / (ridge - eave))


def sash(b, u, z, w, h, glass, cols=2, rows=3, trim="trim", v=0.04, cap=True):
    """Window with muntins; (u, z) = middle of its foot."""
    b.box(glass, u - w / 2, u + w / 2, v - 0.03, v + 0.02, z, z + h)
    for u0, u1, z0, z1 in ((-w / 2 - 0.10, -w / 2, -0.02, h + 0.10), (w / 2, w / 2 + 0.10, -0.02, h + 0.10), (-w / 2, w / 2, h, h + 0.10), (-w / 2, w / 2, -0.02, 0.05)):
        b.box(trim, u + u0, u + u1, v - 0.03, v + 0.07, z + z0, z + z1)
    for i in range(1, cols):
        x = u - w / 2 + w * i / cols
        b.box(trim, x - (0.035 if cols % 2 == 0 and i == cols // 2 else 0.018), x + (0.035 if cols % 2 == 0 and i == cols // 2 else 0.018), v, v + 0.045, z, z + h)
    for i in range(1, rows):
        b.box(trim, u - w / 2, u + w / 2, v, v + 0.04, z + h * i / rows - 0.018, z + h * i / rows + 0.018)
    if cap:
        b.box(trim, u - w / 2 - 0.15, u + w / 2 + 0.15, v - 0.03, v + 0.13, z + h + 0.10, z + h + 0.16)
        b.box(trim, u - w / 2 - 0.13, u + w / 2 + 0.13, v - 0.03, v + 0.12, z - 0.08, z - 0.02)


def hatch(b, u, z, w, h, mat, hinge="iron"):
    """Loading door of planks with long iron hinges."""
    for i in range(6):
        x = u - w / 2 + w * i / 6
        b.box(mat, x + 0.01, x + w / 6 - 0.01, 0.0, 0.08, z, z + h)
    for z0 in (z + h * 0.18, z + h * 0.78):
        for q in (-1, 1):
            b.box(hinge, u + (q * w / 2 if q < 0 else 0.04), u + (-0.04 if q < 0 else w / 2), 0.08, 0.095, z0, z0 + 0.05)
    for u0, u1, z0, z1 in ((-w / 2 - 0.12, -w / 2, 0, h + 0.12), (w / 2, w / 2 + 0.12, 0, h + 0.12), (-w / 2, w / 2, h, h + 0.12), (-w / 2 - 0.2, w / 2 + 0.2, -0.10, 0)):
        b.box("trim", u + u0, u + u1, 0.0, 0.11, z + z0, z + z1)


def hoist(b, r, u, z, load):
    """Beam with a wheel under the ridge, something hanging from it."""
    b.box("oak", u - 0.11, u + 0.11, -0.3, 1.25, z, z + 0.20)
    b.bar("oak", (u, 0.0, z - 0.65), (u, 0.75, z), 0.10)
    with b.push(u, 1.02, z - 0.20, 90):
        b.extrude("iron", disc(0.17, 16), -0.03, 0.03)
    drop = r.uniform(1.5, 2.1)
    b.bar("rope", (u, 1.02, z - 0.30), (u, 1.02, z - drop), 0.035)
    if load == "barrel":
        b.cyl("barrel", u, 1.02, z - drop - 0.95, z - drop - 0.50, 0.26, 0.33, 14)
        b.cyl("barrel", u, 1.02, z - drop - 0.50, z - drop - 0.05, 0.33, 0.26, 14)
        for k in (0.13, 0.36, 0.64, 0.87):
            rr = 0.27 + 0.065 * (1 - abs(2 * k - 1))
            b.cyl("iron", u, 1.02, z - drop - 0.95 + 0.9 * k - 0.025, z - drop - 0.95 + 0.9 * k + 0.025, rr + 0.01, n=14)
    elif load == "fish":                                                                        # a bundle of stockfish
        for k in range(9):
            a = 2 * math.pi * k / 9
            fish(b, u + 0.13 * math.cos(a), 1.02 + 0.13 * math.sin(a), z - drop, 1.05, a)
        b.cyl("rope", u, 1.02, z - drop - 0.22, z - drop - 0.14, 0.19, n=12)
    else:
        b.ball("sack", u, 1.02, z - drop - 0.45, 0.33, 1.3, 12)
        b.cyl("sack", u, 1.02, z - drop - 0.12, z - drop + 0.05, 0.08, 0.16, 10)


def fish(b, u, v, z, L, a=0.0):
    """Dried cod, hanging by the tail."""
    c, s = math.cos(a), math.sin(a)
    P = [(0.0, 0.0), (0.085, -0.02), (0.035, -0.16), (0.085, -0.42), (0.105, -0.70), (0.065, -0.98), (0.0, -1.0), (-0.065, -0.98), (-0.105, -0.70), (-0.085, -0.42), (-0.035, -0.16), (-0.085, -0.02)]
    b._add("cod", [(u + x * L * c, v + x * L * s + (0.03 if i % 2 else 0), z + y * L) for i, (x, y) in enumerate(P)], [tuple(range(len(P))), tuple(range(len(P) - 1, -1, -1))])


def fish_rack(b, u0, u1, z, v=0.75):
    """Stockfish drying on a pole along the wall."""
    for u in (u0, u1):
        b.bar("oak", (u, 0, z - 0.35), (u, v, z), 0.07)
        b.box("oak", u - 0.04, u + 0.04, 0, v + 0.05, z - 0.02, z + 0.06)
    b.bar("oak", (u0 - 0.2, v, z + 0.08), (u1 + 0.2, v, z + 0.08), 0.08)
    n = int((u1 - u0) / 0.21)
    r = random.Random(4)
    for i in range(n):
        fish(b, u0 + (i + 0.5) * (u1 - u0) / n, v + (0.07 if i % 2 else -0.05), z + 0.04, r.uniform(0.95, 1.15), r.uniform(-0.5, 0.5))


def wall_lamp(b, u, z, night, v=0.05):
    b.bar("iron", (u, v, z + 0.28), (u, v + 0.34, z + 0.34), 0.03)
    b.cyl("iron", u, v + 0.34, z + 0.24, z + 0.34, 0.15, 0.03, 8)
    b.cyl("globe", u, v + 0.34, z, z + 0.24, 0.075, 0.115, 8)
    b.cyl("iron", u, v + 0.34, z - 0.03, z, 0.05, 0.08, 8)
    return b.m @ Vector((u, -(v + 0.34), z + 0.12))


def flag(b, u, v, z, w, h, phase=0.0, sway=0.16):
    """Norwegian flag from its pole at u to the left: red, in it a blue cross with white edges. 22 x 16 parts."""
    U, Z = [0, 6, 7, 9, 10, 14, 18, 22], [0, 6, 7, 9, 10, 16]
    P = lambda i, j: (u - w * i / 22, v + sway * i / 22 * math.sin(phase + 5.5 * i / 22), z + h * j / 16 - 0.10 * h * (i / 22) ** 1.5 + 0.02 * math.sin(phase + 7 * i / 22))
    for a, c in zip(U, U[1:]):
        for d, e in zip(Z, Z[1:]):
            m = "f_blue" if (a == 7 or d == 7) else "f_white" if (a in (6, 9) or d in (6, 9)) else "f_red"
            n = max(1, (c - a) // 2)
            for k in range(n):
                i, j = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
                q = [P(i, d), P(j, d), P(j, e), P(i, e)]
                b._add(m, q, [(0, 1, 2, 3)], True)


def shop(b, r, w, style, night):
    """Ground floor: show windows, a door with a painted portal."""
    lamps = []
    wall, paint = style["low"], style["portal"]
    n = int(w / 0.24)
    for i in range(n):                                                                          # upright planks
        b.box(wall, w * i / n + 0.008, w * (i + 1) / n - 0.008, 0.0, 0.045 + 0.012 * (i % 2), 0.18, 3.05)
    b.box("stone", -0.02, w + 0.02, -0.1, 0.10, -0.1, 0.20)
    b.box("trim", -0.04, w + 0.04, 0.0, 0.16, 3.02, 3.20)
    b.box("trim", -0.04, w + 0.04, 0.0, 0.26, 3.20, 3.26)
    d = w * style.get("door", 0.5)
    if style.get("gate"):                                                                       # open passage into the yard
        b.box("dark", d - 1.05, d + 1.05, 0.0, 0.075, 0.0, 2.62)
        b.box("passage", d - 0.95, d + 0.95, 0.075, 0.08, 0.05, 2.50)
        for q in (-1, 1):
            b.box("oak", d + q * 1.16 - 0.13, d + q * 1.16 + 0.13, 0.0, 0.20, 0.0, 2.75)
            b.bar("oak", (d + q * 1.05, 0.10, 2.10), (d + q * 0.45, 0.10, 2.66), 0.14)
        b.box("oak", d - 1.45, d + 1.45, 0.0, 0.24, 2.62, 2.86)
    else:
        b.box("dark", d - 0.72, d + 0.72, 0.0, 0.05, 0.05, 2.30)
        for q in (-1, 1):                                                                       # two leaves with panels
            b.box(paint, d + q * 0.36 - 0.335, d + q * 0.36 + 0.335, 0.05, 0.09, 0.08, 2.20)
            for z0, z1 in ((0.22, 0.95), (1.08, 2.05)):
                b.frame("trim", [(-0.24, 0), (0.24, 0), (0.24, z1 - z0), (-0.24, z1 - z0)], [(-0.19, 0.05), (0.19, 0.05), (0.19, z1 - z0 - 0.05), (-0.19, z1 - z0 - 0.05)], 0.09, 0.115, d + q * 0.36, z0)
            b.ball("gilt", d + q * 0.07, 0.13, 1.06, 0.032, 1, 7)
            b.box(paint, d + q * 0.92 - 0.14, d + q * 0.92 + 0.14, 0.0, 0.18, 0.10, 2.42)        # pilasters
            b.box("gilt", d + q * 0.92 - 0.17, d + q * 0.92 + 0.17, 0.0, 0.22, 2.36, 2.46)
            b.box("trim", d + q * 0.92 - 0.17, d + q * 0.92 + 0.17, 0.0, 0.22, 0.05, 0.28)
            b.box("trim", d + q * 0.92 - 0.05, d + q * 0.92 + 0.05, 0.18, 0.195, 0.42, 2.25)
        b.box(paint, d - 1.12, d + 1.12, 0.0, 0.20, 2.46, 2.66)
        b.extrude(paint, [(-1.20, 0), (1.20, 0), (0.66, 0.34), (0.30, 0.52), (0, 0.58), (-0.30, 0.52), (-0.66, 0.34)], 0.0, 0.18, d, 2.66)
        b.extrude("gilt", disc(0.15, 14), 0.18, 0.22, d, 2.90)
    left, right = (0.30, d - (1.50 if style.get("gate") else 1.28)), (d + (1.50 if style.get("gate") else 1.28), w - 0.30)
    for a, c in (left, right):
        if c - a < 0.9:
            continue
        k = max(1, round((c - a) / 1.9))
        for i in range(k):
            m = a + (c - a) * (i + 0.5) / k
            ww = (c - a) / k - 0.34
            sash(b, m, 0.92, ww, 1.72, "show", max(2, round(ww / 0.36)), 4, v=0.075)
            for j in range(int(ww / 0.20)):                                                     # something in the window
                x = m - ww / 2 + 0.12 + j * 0.20
                b.ball(r.choice(("s_red", "s_white", "s_blue", "gilt", "s_yellow", "oak")), x, 0.10, 0.99 + r.uniform(0, 0.05), r.uniform(0.045, 0.085), r.uniform(0.9, 1.8), 7)
    for q in (-1, 1):
        x = d + q * (1.62 if style.get("gate") else 1.20)
        if 0.2 < x < w - 0.2:
            lamps.append(wall_lamp(b, x, 2.20, night, 0.10))
    return lamps


def house(b, r, u, style, night):
    """One gabled house, u = its left corner. Returns lamps and places for the carvings."""
    w, eave, ridge, mat = style["w"], style["eave"], style["ridge"], style["mat"]
    lamps = []
    with b.push(u, style.get("v", 0.0), 0):
        b.m = b.m @ Matrix.Shear("XY", 4, (0, 0)) @ Matrix(((1, 0, style.get("lean", 0.0), 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))      # old timber leans a little
        b.extrude(mat, [(0, 0), (w, 0), (w, eave), (w / 2, ridge), (0, eave)], -17.0, 0.0)
        z = 3.26
        step = 0.175
        while z < ridge - 0.12:                                                                 # weatherboards, every one laid over the one below
            a, c = half_width(w, eave, ridge, z), half_width(w, eave, ridge, z + step)
            m = mat if r.random() < 0.72 else mat + "b"
            b._add(m, [(w / 2 - a, 0.045, z), (w / 2 + a, 0.045, z), (w / 2 + c, 0.006, z + step), (w / 2 - c, 0.006, z + step), (w / 2 - a, 0.0, z), (w / 2 + a, 0.0, z)], [(0, 1, 2, 3), (1, 0, 4, 5)])
            z += step
        for x in (0.0, w - 0.20):                                                               # corner boards
            b.box(style.get("corner", "trim"), x, x + 0.20, 0.0, 0.075, 3.26, eave)
        floors = [3.26, 3.26 + (eave - 3.26) / 2, eave]
        for z in floors[1:]:
            a = half_width(w, eave, ridge, z + 0.1)
            b.box(style.get("corner", "trim"), w / 2 - a, w / 2 + a, 0.0, 0.085, z - 0.08, z + 0.07)
        lamps += shop(b, r, w, style, night)
        n = style.get("n", max(2, round(w / 1.55)))
        skip = style.get("skip", ())
        for f, z in enumerate(floors[:2]):
            for i in range(n):
                x = w * (i + 0.5) / n
                if (f, i) in skip:
                    continue
                if (f, i) in style.get("doors", ()):
                    hatch(b, x, z + 0.32, 1.02, 1.85, style["hatch"])
                    continue
                sash(b, x, z + 0.66, 0.84, 1.42, r.choice(("warm", "warm", "warm2")) if night and r.random() < 0.62 else "pane", 2, 3)
                q = r.random()
                if q < 0.50:                                                                    # curtains
                    for side in (-1, 1):
                        b._add("curtain", [(x + side * 0.42, 0.065, z + 2.08), (x + side * 0.04, 0.065, z + 2.08), (x + side * 0.24, 0.065, z + 1.45), (x + side * 0.30, 0.065, z + 0.72), (x + side * 0.42, 0.065, z + 0.72)], [(0, 1, 2, 3, 4)[:: side]])
                elif q < 0.66:
                    b.box("curtain", x - 0.42, x + 0.42, 0.055, 0.065, z + 1.72, z + 2.08)
                if r.random() < 0.34:                                                           # flowers on the sill
                    b.box("green", x - 0.46, x + 0.46, 0.05, 0.30, z + 0.40, z + 0.60)
                    for k in range(15):
                        b.ball("herb" if k % 3 == 0 else style.get("bloom", "bloom1"), x - 0.42 + 0.06 * k, 0.19 + r.uniform(-0.07, 0.09), z + 0.66 + r.uniform(-0.04, 0.09), r.uniform(0.050, 0.085), 0.9, 6)
        g = ridge - eave
        if style.get("top", "hatch") == "hatch":
            hatch(b, w / 2, eave + 0.22, 1.10, min(1.85, g * 0.42), style["hatch"])
            for q in (-1, 1):
                sash(b, w / 2 + q * 1.42, eave + 0.42, 0.66, 1.05, r.choice(("warm", "warm2")) if night and r.random() < 0.6 else "pane", 2, 2)
            hoist(b, r, w / 2, eave + g * 0.66, style["load"])
            if g > 4:
                sash(b, w / 2, eave + g * 0.74, 0.42, 0.50, "pane", 2, 2, cap=False)
        elif style["top"] == "windows":
            for q in (-0.72, 0.72):
                sash(b, w / 2 + q, eave + 0.45, 0.80, 1.25, r.choice(("warm", "warm2")) if night and r.random() < 0.6 else "pane", 2, 3)
            sash(b, w / 2, eave + g * 0.60, 0.60, 0.72, "warm" if night else "pane", 2, 2)
        # roof: rows of pantiles on both slopes, white boards along the gable
        L = math.hypot(w / 2, g)
        rows = int((L + 0.35) / 0.34)
        for q in (-1, 1):
            e = lambda t, up: (w / 2 + q * (w / 2) * t - q * up * g / L * -1, ridge - g * t + up * (w / 2) / L)
            for i in range(rows):
                t0, t1 = i * 0.34 / L, (i + 1) * 0.34 / L + 0.01
                (x0, z0), (x1, z1) = e(t0, 0.07), e(t1, 0.13)
                xl, zl = e(t1, 0.05)
                for k in range(3 if i < rows - 1 else 1):
                    v0, v1 = (-17.0, -9.0, -3.0)[k] if i < rows - 1 else -17.0, (-9.0, -3.0, 0.40)[k] if i < rows - 1 else 0.40
                    f = [(0, 1, 2, 3), (3, 2, 5, 4)]
                    b._add(r.choice((style["roof"], style["roof"], "tile3")), [(x0, v0, z0), (x0, v1, z0), (x1, v1, z1), (x1, v0, z1), (xl, v0, zl), (xl, v1, zl)], f if q < 0 else [p[::-1] for p in f])
            if q > 0 and style.get("ribs", True):
                for i in range(46):                                                             # the waves of the tiles, seen on the side that shows
                    v = 0.25 - i * 0.30
                    (x0, z0), (x1, z1) = e(0.02, 0.10), e(1.04, 0.14)
                    b.bar(style["roof"], (x0, v, z0), (x1, v, z1), 0.085)
            (x0, z0), (x1, z1), (x2, z2), (x3, z3) = e(0, 0.10), e(1.06, 0.12), e(1.06, -0.24), e(0, -0.26)
            b.extrude("trim", [(x0, z0), (x1, z1), (x2, z2), (x3, z3)][:: q], 0.30, 0.42)
        b.box(style["roof"], w / 2 - 0.16, w / 2 + 0.16, -17, 0.42, ridge + 0.02, ridge + 0.20)
        if style.get("chimney"):
            cu = w / 2 + 0.9
            b.box("brick", cu - 0.35, cu + 0.35, -6.4, -5.7, ridge - 1.6, ridge + 1.15)
            b.box("stone", cu - 0.42, cu + 0.42, -6.47, -5.63, ridge + 1.10, ridge + 1.22)
        if style.get("dragon"):
            with b.push(w / 2, 0.35, ridge + 0.15):
                dragon(b, "dragon", 1.0)
        # carvings
        x, z, s = style.get("spot", (w / 2, 6.0, 1.0))
        eyes = []
        kind = style.get("thing")
        if kind:
            with b.push(x, 0.05, z, style.get("look", 0.0)):
                {"stag": stag, "moose": moose, "unicorn": unicorn, "fish": crowned_fish, "king": old_king}[kind](b, s)
                for p in {"stag": ((-0.118, 0.61, 0.405), (0.118, 0.61, 0.405)), "moose": ((-0.140, 0.69, 0.285), (0.140, 0.69, 0.285)), "king": ((-0.145, 0.52, 0.285), (0.145, 0.52, 0.285)), "unicorn": ((-0.80, 0.37, 1.84),)}.get(kind, ()):
                    eyes.append(b.m @ Vector((p[0], -p[1], p[2])))
            lamps.append(wall_lamp(b, x - (1.0 if kind != "unicorn" else 1.75) * s, z - (0.85 if kind != "unicorn" else 0.9) * s, night))
        if style.get("rack"):
            fish_rack(b, *style["rack"])
        if style.get("flag"):
            fu, fz = style["flag"]
            p, q = (fu, 0.05, fz), (fu, 1.85, fz + 1.35)
            b.bar("trim", p, q, 0.06)
            b.ball("gilt", *q, 0.07, 1, 8)
            with b.push(fu, 1.05, fz + 0.72, 0):                                                # hangs from the slanting pole
                flag(b, 0.0, 0.0, -1.55, 1.9, 1.38, fu, 0.22)
    return lamps, eyes


HOUSES = [
    {"w": 6.4, "eave": 7.7, "ridge": 11.6, "mat": "white", "low": "white", "portal": "green", "hatch": "greyblue", "load": "sack", "roof": "tile", "corner": "greyblue", "door": 0.5, "chimney": True},
    {"w": 7.2, "eave": 8.3, "ridge": 12.9, "mat": "red", "low": "redb", "bloom": "bloom2", "portal": "ochre", "hatch": "green", "load": "barrel", "roof": "tile2", "door": 0.35, "dragon": True, "lean": 0.008},
    {"alley": 1.9},
    {"w": 6.0, "eave": 7.9, "ridge": 12.0, "mat": "ochre", "low": "ochreb", "portal": "red", "hatch": "red", "load": "fish", "roof": "tile", "door": 0.68, "lean": -0.010, "flag": (1.2, 5.3)},
    {"w": 7.6, "eave": 8.6, "ridge": 13.3, "mat": "rust", "low": "rustb", "portal": "cream", "hatch": "cream", "load": "barrel", "roof": "tile2", "door": 0.5, "n": 5, "skip": ((1, 1), (1, 2), (1, 3)), "thing": "unicorn",
     "spot": (3.95, 6.55, 1.12), "top": "windows", "chimney": True},
    {"alley": 2.0},
    {"w": 6.6, "eave": 8.0, "ridge": 12.4, "mat": "cream", "low": "creamb", "portal": "red", "hatch": "red", "load": "sack", "roof": "tile", "corner": "red", "door": 0.34, "n": 5, "skip": ((1, 2), (0, 2)), "thing": "fish", "spot": (3.3, 5.45, 1.10),
     "look": 12.0, "lean": 0.006},
    {"w": 8.0, "eave": 8.8, "ridge": 13.8, "mat": "red", "low": "redb", "bloom": "bloom2", "portal": "ochre", "hatch": "ochre", "load": "barrel", "roof": "tile2", "gate": True, "door": 0.5, "n": 5, "skip": ((0, 1), (0, 2), (0, 3), (1, 2)), "thing": "stag",
     "spot": (4.0, 4.75, 1.60), "look": 16.0, "dragon": True},
    {"alley": 1.9},
    {"w": 7.0, "eave": 8.2, "ridge": 12.9, "mat": "ochre", "low": "ochreb", "portal": "green", "hatch": "green", "load": "fish", "roof": "tile", "door": 0.30, "n": 5, "skip": ((0, 1), (0, 2), (0, 3)), "thing": "moose", "spot": (3.5, 4.55, 1.40),
     "look": 18.0, "lean": -0.007},
    {"w": 7.6, "eave": 8.5, "ridge": 13.4, "mat": "rust", "low": "rustb", "portal": "cream", "hatch": "cream", "load": "sack", "roof": "tile2", "door": 0.62, "n": 5, "skip": ((0, 2), (0, 1), (0, 3)), "thing": "king", "spot": (3.8, 4.75, 1.25),
     "look": 22.0, "chimney": True},
    {"alley": 1.8},
    {"w": 7.8, "eave": 8.4, "ridge": 13.2, "mat": "white", "low": "white", "portal": "red", "hatch": "red", "load": "barrel", "roof": "tile", "corner": "red", "door": 0.5, "n": 4, "skip": ((0, 0), (0, 1), (0, 2), (0, 3)), "rack": (0.9, 6.9, 5.7)},
    {"w": 8.0, "eave": 8.6, "ridge": 13.4, "mat": "red", "low": "redb", "bloom": "bloom2", "portal": "ochre", "hatch": "ochre", "load": "fish", "roof": "tile2", "door": 0.4, "dragon": True},
]


def alley(b, r, u, w, night):
    """Narrow lane between two houses: plank floor, galleries above, a lantern inside."""
    with b.push(u, 0, 0):
        b.box("passage", 0, w, -16.9, -16.7, 0, 9)
        for i in range(56):
            b.box(r.choice(("deck1", "deck2")), 0, w, -0.3 - 0.3 * (i + 1), -0.3 - 0.3 * i - 0.02, 0.0, 0.10)
        for z in (3.1, 5.9):
            b.box("oak", 0, w, -0.28, -0.02, z, z + 0.26)
            for v in (-4.0, -8.0, -12.0):
                b.box("oak", 0, w, v - 0.9, v, z, z + 0.14)
                for k in range(5):
                    b.box("oak", 0, w, v - 0.05, v, z + 0.30 + 0.17 * k, z + 0.36 + 0.17 * k)
        for q in (0.10, w - 0.10):
            b.bar("oak", (q, -0.15, 2.3), (w / 2 + (q - w / 2) * 0.35, -0.15, 3.1), 0.12)
        b.cyl("iron", w / 2, -2.6, 2.72, 2.86, 0.16, 0.03, 8)
        b.cyl("globe", w / 2, -2.6, 2.46, 2.72, 0.08, 0.12, 8)
        b.bar("iron", (w / 2, -2.6, 2.86), (w / 2, -2.6, 3.1), 0.025)
        return b.m @ Vector((w / 2, 2.6, 2.58))


def street(b, night):
    r = random.Random(6)
    lamps, lanes, eyes, u = [], [], [], 0.0
    with in_row(b):
        b.box("passage", -0.5, 1.0, -17, -9, 0, 7)
        for h in HOUSES:
            if "alley" in h:
                lanes.append(alley(b, r, u, h["alley"], night))
                u += h["alley"]
                continue
            l, e = house(b, r, u, h, night)
            lamps += l
            eyes += e
            u += h["w"]
        # boardwalk along the houses
        for k in range(15):
            v = 0.16 + k * 0.265
            x = -1.0 - r.uniform(0, 2)
            while x < u + 1:
                L = r.uniform(3.2, 4.8)
                b.box(r.choice(("deck1", "deck2", "deck3")), x + 0.012, x + L - 0.012, v, v + 0.245, 0.0, 0.11 + r.uniform(-0.006, 0.006))
                x += L
        b.box("oak", -1.5, u + 1, 4.12, 4.26, -0.02, 0.10)
    print("row: %.1f m" % u)
    return lamps, lanes, eyes


# ---------------------------------------------------------------------------
# quay, ships, the other side of the harbour
# ---------------------------------------------------------------------------
def quay(b):
    far = [(x, -y) for x, y in QUAY]
    b._add("setts", [(x, -y, 0) for x, y in QUAY] + [(120, -150, 0), (120, -1, 0)], [tuple(range(len(QUAY) + 2))])
    for (x0, y0), (x1, y1) in zip(QUAY, QUAY[1:]):
        L, t = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
        with b.push(x0, -y0, 0, t):
            b.box("stone2", 0, L, -0.3, 0.0, WATER - 1, -0.02)
            n = max(1, int(L / 1.6))
            for i in range(n):
                b.box("stone", i * L / n + 0.01, (i + 1) * L / n - 0.01, -0.03, 0.62, -0.3, 0.035)
            for i in range(int(L / 6.0)):                                                       # iron bollards, old tyres
                x = (i + 0.5) * 6.0
                b.cyl("iron", x, 0.35, 0.0, 0.36, 0.17, 0.13, 12)
                b.ball("iron", x, 0.35, 0.42, 0.21, 0.5, 12)
    b._add("water", [(-2600, -3, WATER), (400, -3, WATER), (400, -1990, WATER), (-2600, -1990, WATER)], [(0, 3, 2, 1)])
    return far


def hull(b, mat, L, W, D, sheer, z0=-0.6, band=None, stern=0.72):
    """Ship's body along u, bow to the right; D = height of the side in the middle."""
    n, m = 26, 7
    V = []
    for i in range(n + 1):
        t = i / n
        u = -L / 2 + L * t
        full = min(1.0, stern + (1 - stern) * min(1, t / 0.25)) * (1 - max(0.0, (t - 0.62) / 0.38) ** 2.1)
        top = D + sheer * (2 * t - 0.9) ** 2
        for j in range(m + 1):
            q = j / m
            half = W / 2 * full * (0.35 + 0.65 * q ** 0.5)
            V.append((u + (0.10 * L * q ** 1.5 if t > 0.9 else 0) * (t - 0.9) / 0.1, half, z0 + (top - z0) * q))
    o = len(V)
    V += [(u, -v, z) for u, v, z in V]
    for j in range(m):
        k = band if band and j == m - 2 else mat
        F = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n)]
        b._add(k, V, F + [tuple(o + c for c in f[::-1]) for f in F], True)
    b._add("deck2", V, [(i * (m + 1) + m, (i + 1) * (m + 1) + m, o + (i + 1) * (m + 1) + m, o + i * (m + 1) + m) for i in range(n)] + [tuple(range(m + 1)) + tuple(o + j for j in range(m, -1, -1))])


def tall_ship(b, x, y, turn, s, night):
    """Three-masted barque with furled sails."""
    lamps = []
    with b.push(x, -y, WATER, turn):
        b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
        hull(b, "s_white", 58, 9.5, 4.6, 1.5, band="f_red")
        b.box("oak", -22, -12, -3, 3, 4.6, 7.0)
        b.box("s_white", -4, 6, -2.6, 2.6, 4.6, 6.8)
        for u in (-20.5, -18.5, -16.5, -14.0, -3, -1, 1, 3, 5):
            b.box("warm" if night else "pane", u - 0.5, u + 0.5, 2.6 if u > -5 else 3.0, 2.65 if u > -5 else 3.05, 5.4, 6.3)
        for i in range(16):
            b.extrude("dark", disc(0.24, 8), 4.75, 4.86, -22 + i * 2.7, 2.6)
        b.bar("gilt", (26, 0.8, 5.6), (31, 0.2, 6.9), 0.35)
        tube(b, "mast", (28, 0, 6.0), (43, 0, 10.5), 0.42, 0.18, 8)
        tops = []
        for u, h, yards in ((15, 46, (13, 21, 28, 34, 39.5)), (-1, 48, (13, 21.5, 29, 35.5, 41)), (-17, 40, ())):
            tube(b, "mast", (u, 0, 4), (u, 0, h), 0.46, 0.13, 10)
            tops.append((u, 0, h))
            for k, z in enumerate(yards):
                half = 12.5 - 2.0 * k
                tube(b, "mast", (u, -half, z), (u, half, z), 0.20, 0.10, 8)
                # seen nearly from the side, so the yards are braced round towards the viewer
                c = 0.82 * half
                b.bar("mast", (u - c, half * 0.5, z), (u + c, -half * 0.5, z), 0.34)
                for q in (-1, 1):
                    chain(b, "canvas", [(u + c * t, -half * 0.5 * t, z + 0.34, w) for t, w in ((q * 0.03, 0.42), (q * 0.20, 0.50), (q * 0.36, 0.40), (q * 0.54, 0.45), (q * 0.74, 0.34), (q * 0.93, 0.16))], 8)
            for d in (-4.2, 4.2):                                                               # shrouds with ratlines
                for k in range(5):
                    b.bar("rope2", (u - 1.6 + k * 0.8, d, 4.8), (u, 0, h * 0.62), 0.07)
                for k in range(12):
                    t = k / 13
                    b.bar("rope2", (u - 1.6 * (1 - t), d * (1 - t), 4.8 + (h * 0.62 - 4.8) * t), (u + 1.6 * (1 - t), d * (1 - t), 4.8 + (h * 0.62 - 4.8) * t), 0.05)
        tube(b, "mast", (-17, 0, 9), (-29, 0, 9.8), 0.20, 0.14, 8)
        tube(b, "mast", (-17, 0, 24), (-25.5, 0, 30), 0.17, 0.10, 8)
        chain(b, "canvas", [(-17.6, 0, 10, 0.55), (-18.0, 0, 16, 0.5), (-18.0, 0, 23, 0.35)], 9)
        stay = [(43, 0, 10.5), tops[0], tops[1], tops[2], (-30, 0, 6.5)]
        for p, q in zip(stay, stay[1:]):
            b.bar("rope2", p, q, 0.08)
        for z, e in ((30, 38), (22, 32)):
            b.bar("rope2", (15, 0, z), (e + 3, 0, 9.2), 0.07)
        for u, h in ((15, 30), (-1, 32)):
            b.bar("rope2", (u, 0, h), (u - 14, 0, 7), 0.07)
        if night:
            string_lights(b, stay, True, 2.2, 1.0)
            for p in stay[1:4]:
                lamps.append(b.m @ Vector((p[0], 0, p[2])))
        with b.push(-31, 0, 6.5, 0):
            tube(b, "trim", (0, 0, 0), (-2.5, 0, 6.5), 0.10, 0.07, 6)
            flag(b, -2.3, 0, 2.6, 5.2, 3.6, 0.6, 0.5)
    return lamps


def fishing_boat(b, x, y, turn, s, mat, night):
    with b.push(x, -y, WATER, turn):
        b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
        hull(b, mat, 9.0, 3.1, 1.25, 0.75, -0.35, band="s_white")
        b.box("s_white", -2.9, -0.8, -0.85, 0.85, 1.0, 3.1)
        b.box(mat, -3.1, -0.6, -1.0, 1.0, 3.1, 3.25)
        for u in (-2.45, -1.85, -1.25):
            b.box("warm" if night else "pane", u - 0.23, u + 0.23, 0.85, 0.88, 2.05, 2.75)
        for v in (-0.45, 0.45):
            b.box("warm" if night else "pane", -0.80, -0.77, v - 0.3, v + 0.3, 2.05, 2.75)
        b.bar("mast", (0.9, 0, 0.9), (0.9, 0, 5.2), 0.11)
        b.bar("mast", (0.9, 0, 1.6), (3.4, 0, 3.9), 0.08)
        for p, q in (((0.9, 0, 5.2), (4.6, 0, 2.2)), ((0.9, 0, 5.2), (-4.2, 0, 1.9)), ((0.9, 0, 5.2), (3.4, 0, 3.9))):
            b.bar("rope2", p, q, 0.03)
        for u in (-3.4, -0.2, 1.8):
            b.ball("float", u, 1.35, 0.95, 0.24, 1.1, 10)
        b.ball("globe", 0.9, 0, 5.3, 0.10, 1, 8)
        for u in (1.6, 2.2):
            b.box("crate", u - 0.28, u + 0.28, -0.4, 0.4, 1.0, 1.45)
        return b.m @ Vector((0.9, 0, 5.3))


def fortress(b, night):
    """Old stone tower by the harbour and the hall beside it."""
    d = 150.0
    with b.push(at(196, d), -d, 0, -8):
        b.box("fort", -6.5, 6.5, -12, 0, -2, 26)
        b.box("fort", -7.0, 7.0, -12.5, 0.5, 25.5, 26.4)
        for i in range(9):
            b.box("fort", -6.9 + i * 1.6, -6.0 + i * 1.6, -0.3, 0.5, 26.4, 27.6)
        b.cyl("tile4", 0, -6, 26.6, 31.5, 5.6, 1.4, 8, smooth=False)
        b.cyl("fort", 0, -6, 31.5, 34.0, 1.3, n=8)
        b.cyl("copper", 0, -6, 34.0, 37.4, 1.6, 0.05, 8, smooth=False)
        for z in (5, 11, 17, 22):
            for u in (-3.6, 0, 3.6):
                b.box("warm" if night and (z + u) % 2 > 0.5 else "pane", u - 0.45, u + 0.45, 0, 0.06, z, z + 1.7)
    with b.push(at(84, 165), -165, 0, -4):                                                       # the king's hall: a long stepped gable
        b.box("fort", -22, 9, -14, 0, -2, 11)
        b.roof("tile4", -22, 9, [(0.5, 11), (-7, 20), (-14.5, 11)])
        for u in range(-20, 9, 4):
            b.box("warm" if night else "pane", u - 0.6, u + 0.6, 0, 0.06, 4.6, 8.8)


def church(b, night):
    """Two slim stone towers behind the roofs."""
    d = 96.0
    for px in (462, 548):
        with b.push(at(px, d), -d, 0, TURN * 0.5):
            b.box("fort2", -2.7, 2.7, -5.4, 0, 0, 24)
            for z in (17.2, 21.0):
                b.box("fort2", -2.85, 2.85, -5.5, 0.12, z, z + 0.3)
                for u in (-1.1, 1.1):
                    b.box("warm" if night else "pane", u - 0.42, u + 0.42, 0, 0.05, z + 0.7, z + 2.3)
            b._add("tile4", [(-2.95, 0.25, 24), (2.95, 0.25, 24), (2.95, -5.65, 24), (-2.95, -5.65, 24), (0, -2.7, 34.0)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
            b.ball("gilt", 0, -2.7, 34.2, 0.30, 1, 8)
            b.bar("gilt", (0, -2.7, 34.2), (0, -2.7, 36.0), 0.12)
            b.bar("gilt", (-0.5, -2.7, 35.3), (0.5, -2.7, 35.3), 0.12)


# ---------------------------------------------------------------------------
# the mountain
# ---------------------------------------------------------------------------
def land(X, Y):
    px = 960 + 1100 * X / np.maximum(Y, 1.0)
    top = np.interp(px, *RIDGE)
    t = np.clip((Y - 135) / 560.0, 0, 1)
    rise = t ** 0.80 * (1 + 0.10 * np.sin(t * 9.0) * (1 - t))
    rough = 26.0 * (fbm(X, Y, 130.0, 4, 11) - 0.5) + 8.0 * (fbm(X, Y, 36.0, 3, 12) - 0.5)
    z = top * rise + rough * np.clip(t * 2.2, 0, 1) * np.clip(top / 120, 0, 1)
    back = np.clip((Y - 700) / 300.0, 0, 1)
    return np.where(top > 1, z * (1 - 0.35 * back), 0) - 3.0 * (px < 240)


def lz(x, y):
    return float(land(np.array([float(x)]), np.array([float(y)]))[0])


def mountain(b, mats, time):
    night = time != "day"
    for k, (x0, x1, y0, y1, step) in enumerate(((-175, 260, 130, 420, 5.0), (-420, 560, 415, 1000, 9.0))):
        xs, ys = np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step)
        X, Y = np.meshgrid(xs, ys)
        Z = land(X, Y) - (1.0 if k else 0)
        n, m = X.shape
        i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
        b._add("slope", np.stack([X.ravel(), -Y.ravel(), Z.ravel()], 1).tolist(), np.stack([i, i + 1, i + m + 1, i + m], 1).tolist(), True)
    # far mountains over the fjord
    for d, seed, h, m in ((1500, 3, 92, "far1"), (1900, 5, 150, "far2")):
        xs = np.linspace(at(-420, d), at(420, d), 90)
        zs = h * (0.35 + 1.0 * fbm(xs, xs * 0 + seed, 420.0, 5, 40 + seed)) * np.interp(xs, [xs[0], xs[40], xs[-1]], [1.0, 0.72, 1.0])
        b._add(m, [(x, -d, -4) for x in xs] + [(x, -d, z) for x, z in zip(xs, zs)], [(i, i + 1, i + 91, i + 90) for i in range(89)])
    (x0, y0), (x1, y1) = RAIL
    r = random.Random(9)
    rail = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
    way = [(960 + 1100 * x / y, 660 - (lz(x, y) + 0.5) * 1100 / y, y) for x, y in (rail(i / 80) for i in range(81))]
    hides = lambda px, y, top, half: any(d > y - 6 and abs(px - c) < half + 7 and top < row_ for c, row_, d in way)      # would stand in front of the track
    off = lambda x, y: abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / math.hypot(x1 - x0, y1 - y0)
    # trees: spruces and birches, every one a copy
    def spruce():
        q = Builder()
        q.cyl("bark", 0, 0, 0, 3, 0.35, 0.3, 6)
        for k in range(6):
            z = 1.6 + 2.5 * k
            w = 3.5 * (1 - k / 6.6)
            n = 9
            P = [(w * (1.0 if i % 2 else 0.62) * math.cos(math.pi * i / n), w * (1.0 if i % 2 else 0.62) * math.sin(math.pi * i / n), z - (0.55 if i % 2 else 0)) for i in range(2 * n)] + [(0, 0, z + 4.0)]
            q._add("x", P, [(i, (i + 1) % (2 * n), 2 * n) for i in range(2 * n)])
        V, F, off_ = [], [], 0
        for name in ("x",):
            v, f, _ = q.parts[name]
            F += [tuple(c + off_ for c in p) for p in f]
            V += [tuple(p) for p in v]
            off_ += len(v)
        me = bpy.data.meshes.new("spruce")
        me.from_pydata(V, [], F)
        return me
    dark = []
    for m in ("spruce1", "spruce2"):
        me = spruce()
        me.materials.append(mats[m])
        dark.append(me)

    def crown(rr):
        a, c = rr.uniform(0, 6.283), rr.uniform(-1, 1)
        s = math.sqrt(1 - c * c)
        out = (s * math.cos(a), s * math.sin(a), c)
        q = 3.2 * (0.86 + 0.14 * math.sin(3 * a) + rr.uniform(-0.12, 0.05))
        return (out[0] * q, out[1] * q, 5.6 + out[2] * q * 1.25), out
    light_ = [leaves("birch%d" % k, mats[m], 420, 0.75, crown, 30 + k) for k, m in enumerate(("birch1", "birch2", "birch3"))]
    homes, lamps = [], []
    for _ in range(700):                                                                         # wooden houses on the lower slope
        px, y = r.uniform(262, 1230), 165 + 290 * r.random() ** 1.5
        x = at(px, y)
        if off(x, y) < 15 or any(math.hypot(x - a, (y - c) * 0.8) < 14 for a, c in homes) or len(homes) > 88 or hides(px, y, 660 - (lz(x, y) + 9) * 1100 / y, 6000 / y):
            continue
        homes.append((x, y))
        z = lz(x, y)
        w, d, h = r.uniform(3.6, 5.2), 8, r.uniform(4.4, 6.4)
        with b.push(x, -y, z - 1.0, r.uniform(-35, 20)):
            m = r.choice(("white", "white", "white", "ochre", "red", "cream", "greyblue"))
            gable = r.random() < 0.6
            if gable:
                b.extrude(m, [(-w, -4), (w, -4), (w, h), (0, h + w * 0.72), (-w, h)], -d, 0)
                for q in (-1, 1):
                    b.extrude(r.choice(("tile", "tile2", "tile4")), [(0, h + w * 0.72 + 0.1), (q * (w + 0.5), h - 0.35), (q * (w + 0.5), h - 0.05), (0, h + w * 0.72 + 0.45)][:: -q], -d - 0.4, 0.5)
            else:
                b.box(m, -w, w, -d, 0, -4, h)
                b.roof(r.choice(("tile", "tile2", "tile4")), -w - 0.5, w + 0.5, [(0.6, h - 0.1), (-d / 2, h + 3.0), (-d - 0.6, h - 0.1)])
            for zz in (1.2, h - 2.3):
                for u in (-w * 0.55, 0, w * 0.55):
                    b.box("warm" if night and r.random() < 0.55 else "pane", u - 0.5, u + 0.5, 0, 0.08, zz, zz + 1.35)
    count = 0
    for _ in range(18000):
        px, y = r.uniform(200, 1960), 150 + 800 * r.random() ** 0.72
        x = at(px, y)
        if y < 260 and r.random() < 0.55 or off(x, y) < 11 or any(abs(x - a) < 7 and -11 < y - c < 9 for a, c in homes):
            continue
        z = lz(x, y)
        if z < 2 or (px > 1000 and 660 - (z + 14) * 1100 / y > 330 - 0.06 * (px - 1000)):
            continue
        high = y > 430 + 120 * math.sin(x * 0.02)
        me = r.choice(dark) if r.random() < (0.80 if high else 0.34) else r.choice(light_)
        s = r.uniform(0.62, 1.12) * (1.0 if me in dark else 1.12)
        if hides(px, y, 660 - (z + 17 * s) * 1100 / y, 3600 * s / y):
            continue
        put(me, x, y, z - 0.6, s, r.uniform(0, 6.28), r.uniform(0.9, 1.2))
        count += 1
    print("trees:", count, "homes:", len(homes))
    # cable railway: track, two cars, the house at the top
    last = None
    for i in range(61):
        t = i / 60
        x, y = rail(t)
        z = max(lz(x, y), lz(x - 3, y), lz(x + 3, y)) + 1.2
        if last:
            for q in (-1.1, 1.1):
                b.bar("rail", (last[0] + q, -last[1], last[2]), (x + q, -y, z), 0.5)
            b.bar("bed", (last[0], -last[1], last[2] - 1.6), (x, -y, z - 1.6), 4.2)
        if i % 5 == 2:
            b.bar("iron", (x + 2.6, -y, z - 1), (x + 2.6, -y, z + 4.2), 0.25)
            b.ball("globe", x + 2.6, -y, z + 4.4, 0.55, 1, 8)
            lamps.append(Vector((x + 2.6, y, z + 4.4)))
        for share, m in ((18, "f_red"), (43, "f_blue")):
            if i == share:
                with b.push(x, -y, z + 0.4, math.degrees(math.atan2(-(x1 - x0), y1 - y0))):
                    b.m = b.m @ Matrix.Diagonal((1.7, 1.7, 1.7, 1))
                    b.box(m, -1.9, 1.9, -3.5, 3.5, 0, 3.6)
                    b.box("s_white", -2.0, 2.0, -3.6, 3.6, 3.6, 4.0)
                    b.box("warm" if night else "pane", -1.6, 1.6, 3.5, 3.56, 1.5, 3.1)
        last = (x, y, z)
    x, y = rail(1.0)
    z = lz(x, y)
    with b.push(x + 4, -y, z - 2, -6):
        b.box("s_white", -19, 19, -12, 0, -8, 8.5)
        b.roof("tile2", -20, 20, [(0.8, 8.2), (-6, 13.0), (-12.8, 8.2)])
        b.box("s_white", -5.5, 5.5, -11, 1.5, 0, 14.5)
        b.extrude("tile2", [(-6.5, 14.2), (6.5, 14.2), (0, 20.0)], -11.5, 2.0)
        for u in (-16, -12.5, -9, 9, 12.5, 16, -2.6, 2.6):
            for zz in (1.4, 5.0):
                b.box("warm" if night else "pane", u - 1.0, u + 1.0, 0 if abs(u) > 6 else 1.5, 0.1 if abs(u) > 6 else 1.6, zz, zz + 2.1)
    return lamps


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
def legs(b, h, mat, shoe="dark", low=None):
    for s in (-0.10, 0.10):
        tube(b, low or mat, (s * 1.15, 0, 0.05), (s * 1.02, 0, 0.50 * h), 0.052 * h if low else 0.060 * h, 0.066 * h if low else 0.074 * h)
        tube(b, mat, (s * 1.03, 0, 0.47 * h), (s * 0.9, 0, 0.92 * h), 0.090 * h, 0.098 * h)
        b.box(shoe, s * 1.15 - 0.05, s * 1.15 + 0.05, -0.08, 0.19 * h, 0, 0.09)


def umbrella(b, h, mat, u=0.13, v=0.20):
    z = 1.98 * h
    b.bar("iron", (u * h, 0.25 * h, 1.12 * h), (u * h, v * h, z + 0.16), 0.018)
    n = 10
    for k in range(n):
        m = mat if k % 2 or mat != "s_red" else "s_white"
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        ring = lambda a, q, d: (u * h + q * math.cos(a), v * h + q * math.sin(a), z + d)
        P = [ring(a0, 0.60, -0.10), ring(a1, 0.60, -0.10), ring(a1, 0.38, 0.08), ring(a0, 0.38, 0.08), (u * h, v * h, z + 0.17)]
        b._add(m, P, [(0, 1, 2, 3), (3, 2, 4), (3, 2, 1, 0), (4, 2, 3)])


def citizen(b, x, y, turn, r, does=None, wet=False, child=False, z=0.0, sits=False, seller=False):
    """People of the harbour town: knitted jerseys, rain jackets, woollen hats."""
    skin, hair = r.choice(["skin1", "skin1", "skin5", "skin2", "skin3"]), r.choice(["hair1", "hair2", "hair3", "hair3", "hair5"])
    h = r.uniform(0.95, 1.05) * (0.64 if child else 1.0)
    rain = wet or r.random() < 0.22
    coat = r.choice(["oil", "oil", "s_red", "s_navy", "s_teal", "s_green"]) if rain else r.choice(["knit1", "knit2", "knit3", "s_navy", "s_teal", "s_red", "knit1"])
    down = r.choice(["denim", "denim", "s_navy", "khaki", "dark2"])
    woman = r.random() < 0.5
    if does is None:
        does = r.choice(["umbrella", "umbrella", "crossed", "", "clap"] if wet else ["photo", "point", "crossed", "clap", "clap", "mug", "", "cheer"])
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            for s in (-0.10, 0.10):
                tube(b, down, (s, 0, 0.92 * h), (s * 1.6, 0.42 * h, 0.94 * h), 0.092 * h, 0.080 * h)
                tube(b, down, (s * 1.6, 0.42 * h, 0.94 * h), (s * 1.6, 0.40 * h, 0.50 * h), 0.060 * h, 0.050 * h)
                b.box("dark", s * 1.6 - 0.05, s * 1.6 + 0.05, 0.34 * h, 0.60 * h, 0.44 * h, 0.51 * h)
        else:
            legs(b, h, down, "boots" if rain else "dark", "boots" if rain and r.random() < 0.6 else None)
        b.cyl(coat, 0, 0, (0.72 if rain else 0.88) * h, 1.18 * h, (0.205 if rain else 0.160) * h, 0.182 * h, 14)
        b.cyl(coat, 0, 0, 1.18 * h, 1.40 * h, 0.182 * h, 0.095 * h, 14)
        if coat.startswith("knit"):                                                             # round yoke with a pattern
            b.cyl("s_white" if coat != "knit3" else "s_red", 0, 0, 1.235 * h, 1.27 * h, 0.168 * h, 0.155 * h, 14)
            b.cyl("s_red" if coat != "knit1" else "s_navy", 0, 0, 1.285 * h, 1.31 * h, 0.151 * h, 0.139 * h, 14)
        if seller:
            b.box("oil", -0.17 * h, 0.17 * h, 0.12 * h, 0.20 * h, 0.50 * h, 1.24 * h)
        head(b, h, skin, r.choice(["hair2", "hair3", "hair4", "hair5"]) if not woman and not child and r.random() < 0.45 else None)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if woman:
            b.ball(hair, 0, -0.075, 1.50 * h, 0.10 * h, 1.6, 10)
        q = r.random()
        if rain and q < 0.55:                                                                   # sou'wester or hood
            b.ball(coat, 0, -0.01, 1.63 * h, 0.122 * h, 1.05, 12, True)
            b.cyl(coat, 0, -0.03, 1.600 * h, 1.650 * h, 0.190 * h, 0.120 * h, 14)
        elif q < 0.85 or seller:                                                                # woollen hat with a bobble
            m = r.choice(["s_red", "s_navy", "s_white", "s_teal", "knit2"])
            b.ball(m, 0, -0.01, 1.64 * h, 0.117 * h, 1.10, 12, True)
            b.cyl("s_white" if m != "s_white" else "s_red", 0, -0.01, 1.615 * h, 1.665 * h, 0.120 * h, n=12)
            b.ball("s_white" if m != "s_white" else "s_red", 0, -0.01, 1.795 * h, 0.038 * h, 1, 8)
        arms(b, r, h, does, coat, skin, False)
        if does == "photo":
            b.box("dark", -0.085 * h, 0.085 * h, 0.25 * h, 0.285 * h, 1.535 * h, 1.63 * h)
        elif does == "mug":
            b.cyl("s_white", 0.10 * h, 0.33 * h, 1.24 * h, 1.33 * h, 0.040 * h, n=9)
        elif does == "umbrella":
            umbrella(b, h, r.choice(["s_red", "s_navy", "s_teal", "s_yellow", "dark", "s_green"]))


def player(b, x, y, turn, r, plays, woman, z=0.0):
    """Musicians in the festive dress of the region: red bodice, white sleeves, white apron; the men in waistcoats and breeches."""
    skin, hair = r.choice(["skin1", "skin5"]), ("hair3", "hair5", "hair2", "hair1", "hair4")[r.randrange(5)]
    h = r.uniform(0.97, 1.05)
    with b.push(x, -y, z, turn):
        if woman:
            b.cyl("s_black", 0, 0, 0.07 * h, 0.95 * h, 0.300 * h, 0.135 * h, 18)
            b.cyl("s_red", 0, 0, 0.13 * h, 0.17 * h, 0.298 * h, 0.290 * h, 18)
            b.cyl("gilt", 0, 0, 0.20 * h, 0.215 * h, 0.286 * h, 0.283 * h, 18)
            b._add("s_white", [(-0.10 * h, 0.155 * h, 0.94 * h), (0.10 * h, 0.155 * h, 0.94 * h), (0.17 * h, 0.285 * h, 0.22 * h), (-0.17 * h, 0.285 * h, 0.22 * h)], [(0, 1, 2, 3), (3, 2, 1, 0)])
            for k in range(7):                                                                  # lace
                b.ball("s_white", (-0.15 + 0.05 * k) * h, 0.28 * h, 0.22 * h, 0.026 * h, 0.6, 7)
            for s in (-0.08, 0.08):
                b.box("dark", s - 0.045, s + 0.045, -0.02, 0.28 * h, 0, 0.06)
            b.cyl("s_red", 0, 0, 0.90 * h, 1.20 * h, 0.138 * h, 0.172 * h, 14)
            b.cyl("s_white", 0, 0, 1.18 * h, 1.40 * h, 0.172 * h, 0.095 * h, 14)
            for q in (-1, 1):
                b.bar("s_red", (q * 0.075 * h, 0.150 * h, 1.18 * h), (q * 0.095 * h, 0.085 * h, 1.37 * h), 0.055 * h)
            for k in range(4):                                                                  # silver on the bodice
                b.ball("silver", 0, 0.172 * h, (0.98 + 0.06 * k) * h, 0.017 * h, 1, 6)
            b.ball("gilt", 0, 0.115 * h, 1.33 * h, 0.030 * h, 1, 8)
            b.box("silver", -0.145 * h, 0.145 * h, -0.14 * h, 0.155 * h, 0.90 * h, 0.94 * h)
        else:
            legs(b, h, "s_black", "dark", "s_white")
            for s in (-0.10, 0.10):
                b.ball("s_black", s * 1.03, 0, 0.50 * h, 0.085 * h, 0.8, 9)
                b.ball("s_red", s * 1.5, 0.02, 0.46 * h, 0.022 * h, 1.6, 6)
            b.cyl("s_white", 0, 0, 0.88 * h, 1.18 * h, 0.145 * h, 0.172 * h, 12)
            vest = ("s_red", "s_green", "s_navy")[r.randrange(3)]
            b.cyl(vest, 0, 0, 0.87 * h, 1.19 * h, 0.160 * h, 0.184 * h, 14)
            b.cyl(vest, 0, 0, 1.19 * h, 1.38 * h, 0.184 * h, 0.105 * h, 14)
            b._add("s_white", [(-0.055 * h, 0.155 * h, 1.34 * h), (0.055 * h, 0.155 * h, 1.34 * h), (0.0, 0.196 * h, 1.12 * h)], [(0, 1, 2), (2, 1, 0)])
            for k in range(5):
                for q in (-1, 1):
                    b.ball("silver", q * 0.040 * h, 0.180 * h, (0.92 + 0.055 * k) * h, 0.014 * h, 1, 6)
        head(b, h, skin, None if woman or r.random() < 0.3 else hair)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if woman:
            for q in (-1, 1):                                                                   # two plaits with red ribbons
                chain(b, hair, [(q * 0.085 * h, -0.02, 1.56 * h, 0.038 * h), (q * 0.125 * h, 0.05 * h, 1.38 * h, 0.034 * h), (q * 0.115 * h, 0.135 * h, 1.20 * h, 0.026 * h)], 8)
                b.ball("s_red", q * 0.115 * h, 0.14 * h, 1.19 * h, 0.034 * h, 0.8, 7)
            b.cyl("s_red", 0, -0.02, 1.665 * h, 1.70 * h, 0.105 * h, 0.095 * h, 14)
        else:
            b.cyl("s_black", 0, 0, 1.655 * h, 1.672 * h, 0.180 * h, 0.172 * h, 18)
            b.cyl("s_black", 0, 0, 1.67 * h, 1.78 * h, 0.112 * h, 0.104 * h, 14)
            b.cyl("s_red", 0, 0, 1.672 * h, 1.695 * h, 0.115 * h, 0.113 * h, 14)
        arms(b, r, h, plays, "s_white", skin, True)
        if plays == "fiddle":                                                                   # on the left shoulder, bow in the right hand
            c, d = Vector((0.135, 0.150, 1.400)) * h, Vector((0.365, 0.330, 1.385)) * h
            a = (d - c).normalized()
            t = Vector((-a.y, a.x, 0.0))
            for k, w in ((0.00, 0.075), (0.07, 0.056), (0.135, 0.066)):
                p = c + a * k * h
                P = [tuple(p + (t * math.cos(2 * math.pi * i / 14) + a * math.sin(2 * math.pi * i / 14)) * w * h + Vector((0, 0, zz))) for zz in (-0.022, 0.022) for i in range(14)]
                b._add("fiddle", P, [tuple(range(14)), tuple(range(27, 13, -1))] + [(i, i + 14, (i + 1) % 14 + 14, (i + 1) % 14) for i in range(14)])
            b.bar("dark", tuple(c + a * 0.10 * h + Vector((0, 0, 0.032))), tuple(d + Vector((0, 0, 0.030))), 0.026)
            b.ball("fiddle", *(d + a * 0.05), 0.030, 1, 8)
            p = c + a * 0.085 * h + Vector((0, 0, 0.05))
            hand = Vector(sakkara.HANDS["fiddle"][1]) * h
            w = (hand - p).normalized()
            b.bar("fiddle", tuple(p - w * 0.16), tuple(hand + w * 0.05), 0.014)
        elif plays == "accordion":
            for q in (-1, 1):
                b.box("s_red", q * 0.235 * h - 0.055, q * 0.235 * h + 0.055, 0.17 * h, 0.37 * h, 0.97 * h, 1.33 * h)
                b.box("gilt", q * 0.235 * h - 0.058, q * 0.235 * h + 0.058, 0.368 * h, 0.376 * h, 1.28 * h, 1.31 * h)
            for k in range(11):
                u = (-0.175 + 0.035 * k) * h
                b.box("dark" if k % 2 else "s_white", u - 0.018 * h, u + 0.018 * h, (0.19 if k % 2 else 0.18) * h, (0.345 if k % 2 else 0.36) * h, 0.985 * h, 1.315 * h)
            for k in range(13):
                b.box("s_white", -0.305 * h, -0.285 * h, 0.27 * h, 0.385 * h, (0.985 + 0.026 * k) * h, (1.006 + 0.026 * k) * h)
        elif plays == "guitar":
            for u, v_, w in ((-0.17, 0.97, 0.165), (0.02, 1.03, 0.125), (-0.07, 1.00, 0.125)):
                b.extrude("wood4", disc(w * h, 20), 0.215, 0.315, u * h, v_ * h)
            b.extrude("dark", disc(0.050 * h, 14), 0.315, 0.319, -0.03 * h, 1.015 * h)
            b.bar("fiddle", (0.06 * h, 0.325, 1.045 * h), (0.60 * h, 0.255, 1.225 * h), 0.048)
            b.box("dark", 0.57 * h, 0.70 * h, 0.235, 0.270, 1.205 * h, 1.275 * h)
        elif plays == "contrabass":
            lean = lambda u, z_: (u + 0.02, 0.40 - 0.05 * z_, z_)
            for u, z_, w in ((0.0, 0.46, 0.300), (0.0, 0.72, 0.215), (0.0, 0.98, 0.235)):
                b.extrude("fiddle", disc(w * h, 22), 0.30, 0.50, u - 0.06, z_ * h)
            for q in (-1, 1):
                b.box("dark", -0.06 + q * 0.11 - 0.012, -0.06 + q * 0.11 + 0.012, 0.50, 0.505, 0.60 * h, 0.82 * h)
            b.box("wood4", -0.15, 0.03, 0.50, 0.545, 0.645 * h, 0.680 * h)
            b.bar("dark", (-0.06, 0.525, 0.88 * h), (-0.02, 0.36, 1.78 * h), 0.055)
            b.ball("fiddle", -0.015, 0.34, 1.86 * h, 0.055, 1.3, 9)
            b.bar("iron", (-0.06, 0.40, 0.0), (-0.06, 0.40, 0.18 * h), 0.02)
        elif plays == "drum":                                                                   # old marching drum at the hip, red and white
            with b.push(0.03, 0.40 * h, 0.72 * h):
                b.cyl("s_red", 0, 0, 0.0, 0.30, 0.205, n=20)
                for z_ in (0.0, 0.27):
                    b.cyl("gilt", 0, 0, z_, z_ + 0.035, 0.215, n=20)
                b.cyl("s_white", 0, 0, 0.305, 0.315, 0.200, n=20)
                for k in range(16):
                    a0, a1 = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
                    z0, z1 = (0.03, 0.275) if k % 2 else (0.275, 0.03)
                    b.bar("s_white", (0.212 * math.cos(a0), 0.212 * math.sin(a0), z0), (0.212 * math.cos(a1), 0.212 * math.sin(a1), z1), 0.014)
            b.bar("s_white", (-0.17 * h, 0.13 * h, 0.96 * h), (0.10 * h, 0.11 * h, 1.38 * h), 0.045)
            for s in (0, 1):
                p = sakkara.HANDS["drum"][s]
                b.bar("wood4", (p[0] * h, p[1] * h, p[2] * h), (p[0] * h * 0.5, (p[1] + 0.13) * h, (1.045 + 0.10 * s) * h), 0.018)


def troll(b, x, y, turn, s=1.0):
    """Big wooden troll in front of a shop: long nose, shaggy hair, a little flag."""
    with b.push(x, -y, 0.11, turn):
        b.m = b.m @ Matrix.Diagonal((s, s, s, 1))
        c = "trollskin"
        b.cyl("oak", 0, 0, 0, 0.16, 0.62, n=18)
        for q in (-1, 1):
            chain(b, c, [(q * 0.24, 0.05, 0.28, 0.13), (q * 0.22, 0, 0.62, 0.16)], 10)
            b.ball(c, q * 0.26, 0.20, 0.25, 0.17, 0.62, 10)
            for k in range(3):
                b.ball(c, q * 0.26 + (k - 1) * 0.09, 0.36, 0.21, 0.055, 0.9, 7)
        b.ball("trollcoat", 0, 0, 0.98, 0.43, 1.08, 16)
        b.ball("trollcoat", 0, 0.05, 0.80, 0.42, 0.75, 16)
        b.cyl("leather", 0, 0.02, 0.84, 0.94, 0.455, n=18)
        b.box("gilt", -0.09, 0.09, 0.44, 0.50, 0.83, 0.95)
        b.ball(c, 0, 0.08, 1.58, 0.33, 1.08, 16)
        chain(b, c, [(0, 0.36, 1.62, 0.085), (0, 0.58, 1.50, 0.095), (0, 0.72, 1.38, 0.115)], 10)
        b.ball(c, 0, 0.30, 1.40, 0.17, 0.7, 12)
        b.box("dark", -0.17, 0.17, 0.43, 0.455, 1.36, 1.385)
        b.box("s_white", -0.10, -0.05, 0.45, 0.465, 1.33, 1.375)
        b.box("s_white", 0.07, 0.11, 0.45, 0.465, 1.33, 1.37)
        for q in (-1, 1):
            b.ball("s_white", q * 0.13, 0.36, 1.70, 0.070, 1, 10)
            b.ball("eye", q * 0.125, 0.42, 1.695, 0.036, 1, 8)
            b.bar("trollhair", (q * 0.04, 0.42, 1.80), (q * 0.24, 0.34, 1.82), 0.055)
            chain(b, c, [(q * 0.30, 0.02, 1.60, 0.06), (q * 0.50, 0.0, 1.70, 0.085), (q * 0.66, 0.0, 1.82, 0.018)], 8)
            chain(b, "trollcoat", [(q * 0.36, 0, 1.22, 0.13), (q * 0.54, 0.14, 0.98, 0.115)], 10)
        chain(b, c, [(0.54, 0.14, 0.98, 0.10), (0.52, 0.44, 1.10, 0.085), (0.50, 0.50, 1.14, 0.11)], 9)
        chain(b, c, [(-0.54, 0.14, 0.98, 0.10), (-0.44, 0.40, 0.84, 0.085), (-0.36, 0.46, 0.84, 0.11)], 9)
        r = random.Random(3)
        for k in range(64):                                                                     # hair stands on end
            a = r.uniform(0, 6.283)
            q = r.uniform(0.05, 0.30)
            p = Vector((q * math.cos(a), 0.03 + q * math.sin(a) * 0.8, 1.58 + math.sqrt(max(0, 0.345 ** 2 - q * q)) * 1.05))
            if p.y > 0.20 and p.z < 1.84:
                continue
            o = Vector((math.cos(a) * 0.9, math.sin(a) * 0.7 - 0.2, r.uniform(0.5, 1.3))) * r.uniform(0.16, 0.30)
            tube(b, "trollhair", tuple(p), tuple(p + o), 0.040, 0.004, 5)
        chain(b, c, [(0, -0.35, 0.72, 0.06), (0.30, -0.60, 0.40, 0.05), (0.62, -0.45, 0.55, 0.035)], 8)
        b.ball("trollhair", 0.66, -0.43, 0.60, 0.085, 1.3, 9)
        b.bar("oak", (0.50, 0.52, 0.90), (0.50, 0.52, 2.15), 0.035)
        flag(b, 0.52, 0.52, 1.70, -0.62, 0.44, 0.4, 0.06)


# ---------------------------------------------------------------------------
# things on the quay
# ---------------------------------------------------------------------------
def barrel(b, x, y, s=1.0, z=0.0, mat="barrel"):
    b.cyl(mat, x, -y, z, z + 0.45 * s, 0.25 * s, 0.315 * s, 14)
    b.cyl(mat, x, -y, z + 0.45 * s, z + 0.90 * s, 0.315 * s, 0.25 * s, 14)
    for k in (0.10, 0.34, 0.66, 0.90):
        b.cyl("iron", x, -y, z + 0.9 * s * k - 0.02, z + 0.9 * s * k + 0.02, (0.26 + 0.066 * (1 - abs(2 * k - 1))) * s, n=14)
    b.cyl("deck2", x, -y, z + 0.86 * s, z + 0.87 * s, 0.235 * s, n=14)


def crate(b, x, y, turn, w=0.9, h=0.55, z=0.0, cod=False):
    with b.push(x, -y, z, turn):
        b.box("crate", -w / 2, w / 2, -0.35, 0.35, 0, h * 0.94 if cod else h)
        for q in (-1, 1):
            b.box("crate2", q * (w / 2 - 0.05) - 0.05, q * (w / 2 - 0.05) + 0.05, -0.37, 0.37, 0, h + 0.01)
        for k in range(4):
            b.box("crate2", -w / 2, w / 2, 0.35, 0.37, k * h / 4 + 0.02, (k + 1) * h / 4 - 0.02)
        if cod:
            r = random.Random(int(x * 7))
            for i in range(9):
                u = -w / 2 + 0.10 + i * (w - 0.2) / 8
                fish(b, u, r.uniform(-0.25, 0.05), h + 0.62 + r.uniform(-0.1, 0.15), 0.85, r.uniform(-0.3, 0.3))


def rope_coil(b, x, y, s=1.0):
    for k in range(5):
        q = (0.40 - 0.03 * (k % 2)) * s
        n = 18
        for i in range(n):
            a, c = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            b.bar("rope", (x + q * math.cos(a), -y + q * math.sin(a), 0.05 + 0.075 * k), (x + q * math.cos(c), -y + q * math.sin(c), 0.05 + 0.075 * k), 0.085 * s)


def anchor(b, x, y, turn):
    with b.push(x, -y, 0, turn):
        b.m = b.m @ Matrix.Rotation(math.radians(-14), 4, "X")
        tube(b, "iron", (0, 0, 0.30), (0, 0, 2.05), 0.085, 0.060, 10)
        pts = [(0.78 * math.sin(a), 0, 1.02 - 0.86 * math.cos(a), 0.085 - 0.03 * abs(a)) for a in [(-1.15 + 2.3 * k / 12) for k in range(13)]]
        chain(b, "iron", pts, 9)
        for q in (-1, 1):
            b.extrude("iron", [(q * 0.52, 0.62), (q * 0.92, 0.66), (q * 0.66, 1.00)][:: q], -0.04, 0.04)
        tube(b, "oak", (-0.62, 0, 1.78), (0.62, 0, 1.78), 0.075, 0.075, 8)
        b.frame("iron", disc(0.17, 14), disc(0.11, 14), -0.03, 0.03, 0, 2.20)


def lamp_post(b, x, y, h=4.4):
    b.cyl("iron", x, -y, 0, 0.55, 0.14, 0.09, 8)
    b.cyl("iron", x, -y, 0.55, h, 0.060, 0.045, 8)
    b.bar("iron", (x - 0.32, -y, h - 0.25), (x + 0.32, -y, h - 0.25), 0.04)
    b.cyl("iron", x, -y, h, h + 0.08, 0.06, 0.15, 6, smooth=False)
    b.cyl("globe", x, -y, h + 0.08, h + 0.48, 0.135, 0.20, 6, smooth=False)
    b.cyl("iron", x, -y, h + 0.48, h + 0.72, 0.245, 0.04, 6, smooth=False)
    b.ball("iron", x, -y, h + 0.76, 0.05, 1, 8)
    return Vector((x, y, h + 0.28))


def flag_pole(b, x, y, h, phase):
    b.cyl("trim", x, -y, 0, h, 0.085, 0.05, 10)
    b.ball("gilt", x, -y, h + 0.07, 0.11, 1, 10)
    flag(b, x - 0.06, -y, h - 2.15, 2.9, 2.1, phase, 0.30)


def fish_stall(b, r, time):
    """Fish market under a striped awning: salmon and cod on ice, prawns, a king crab."""
    px, y = STALL
    x = at(px, y)
    wet = time == "evening"
    with b.push(x, -y, 0, look_at_viewer(x, y) + 6):
        for q in (-1, 1):
            for v in (-1.0, 1.0):
                b.bar("trim", (q * 1.95, v, 0), (q * 1.95, v, 2.45 if v > 0 else 2.9), 0.07)
        for i in range(14):                                                                     # awning
            u0, u1 = -2.15 + i * 4.3 / 14, -2.15 + (i + 1) * 4.3 / 14
            m = "s_red" if i % 2 else "s_white"
            b._add(m, [(u0, -1.2, 2.98), (u1, -1.2, 2.98), (u1, 1.35, 2.45), (u0, 1.35, 2.45), (u1, 1.35, 2.20), ((u0 + u1) / 2, 1.35, 2.12), (u0, 1.35, 2.20)], [(0, 1, 2, 3), (3, 2, 4, 5, 6), (3, 2, 1, 0), (6, 5, 4, 2, 3)])
        b.box("f_blue", -1.95, 1.95, 0.15, 1.05, 0.0, 0.78)
        b.box("s_white", -1.95, 1.95, 1.05, 1.07, 0.52, 0.60)
        tilt = lambda u, v: 0.94 - 0.24 * (v - 0.10)
        b._add("ice", [(-2.0, 0.08, 0.95), (2.0, 0.08, 0.95), (2.0, 1.12, 0.70), (-2.0, 1.12, 0.70)], [(3, 2, 1, 0), (0, 1, 2, 3)])
        for _ in range(260):
            u, v = r.uniform(-1.95, 1.95), r.uniform(0.12, 1.08)
            b.ball("ice", u, v, tilt(u, v), r.uniform(0.02, 0.045), 0.8, 5)
        for k in range(7):                                                                      # salmon
            u = -1.72 + 0.20 * k
            chain(b, "salmon", [(u, 0.22, tilt(u, 0.22) + 0.05, 0.035), (u + 0.01, 0.50, tilt(u, 0.5) + 0.055, 0.082), (u, 0.80, tilt(u, 0.8) + 0.05, 0.070), (u, 0.98, tilt(u, 0.98) + 0.04, 0.025)], 9)
        for k in range(4):                                                                      # fillets
            b.box("fillet", -0.22 + 0.23 * k, -0.04 + 0.23 * k, 0.25, 0.95, tilt(0, 0.9), tilt(0, 0.3) + 0.02)
        for _ in range(90):
            u, v = r.uniform(0.78, 1.25), r.uniform(0.25, 1.0)
            b.ball("prawn", u, v, tilt(u, v) + r.uniform(0.02, 0.10), 0.035, 0.8, 6)
        for u in (1.60,):                                                                       # king crab
            b.ball("crab", u, 0.55, tilt(u, 0.55) + 0.09, 0.15, 0.55, 12)
            for q in (-1, 1):
                for k in range(4):
                    a = -0.9 + 0.55 * k
                    chain(b, "crab", [(u, 0.55, 0.96, 0.035), (u + q * 0.24, 0.55 + 0.22 * a, 1.06, 0.032), (u + q * 0.38, 0.55 + 0.42 * a, 0.84, 0.014)], 7)
        b.bar("iron", (-1.9, 0.9, 2.30), (1.9, 0.9, 2.30), 0.03)
        for k in range(5):
            b.ball("globe", -1.5 + 0.75 * k, 0.9, 2.18, 0.085, 1.1, 9)
        for k in range(8):
            fish(b, -1.75 + 0.16 * k, 0.95, 2.28, 0.72, 0.2 * (k % 3))
        for i, (u, d) in enumerate(((-0.95, "sell"), (0.85, "sell"))):
            citizen(b, u, 0.45, 0, r, d, False, seller=True)
        lamps = [b.m @ Vector((u, -0.9, 2.18)) for u in (-1.5, 0.0, 1.5)]
        # pot of fish soup beside the stall
        b.cyl("iron", 2.75, 0.4, 0.0, 0.62, 0.22, 0.26, 10)
        b.cyl("dark", 2.75, 0.4, 0.62, 1.05, 0.34, 0.38, 18)
        b.cyl("soup", 2.75, 0.4, 1.02, 1.03, 0.35, n=18)
        steam = b.m @ Vector((2.75, -0.4, 1.1))
    return lamps, steam


def board(b, mats, x, y):
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        for u in (-0.72, 0.72):
            b.box("oak", u - 0.05, u + 0.05, -0.09, -0.01, 0, 1.66)
        b.box("crest", -0.90, 0.90, -0.02, 0.03, 0.84, 1.60)
        for z in (0.80, 1.58):
            b.box("gilt", -0.95, 0.95, -0.03, 0.05, z, z + 0.05)
        for z, size, text in ((1.26, 0.27, "BRYGGEN"), (0.95, 0.21, "Bergen")):
            cu = bpy.data.curves.new("text", "FONT")
            cu.body, cu.size, cu.align_x, cu.extrude, cu.offset = text, size, "CENTER", 0.002, 0.003
            cu.materials.append(mats["letters"])
            o = bpy.data.objects.new("text", cu)
            o.matrix_world = b.m @ Matrix.Translation((0, -0.034, z)) @ Matrix.Rotation(math.radians(90), 4, "X")
            bpy.context.scene.collection.objects.link(o)


def cafe(b, r, x, y, wet):
    """Table made of a barrel, stools round it."""
    barrel(b, x, y, 0.92)
    b.cyl("deck3", x, -y, 0.82, 0.87, 0.46, n=20)
    for u, v in ((-0.14, 0.10), (0.16, -0.06)):
        b.cyl("s_white", x + u, -y + v, 0.87, 0.97, 0.045, n=9)
    b.cyl("globe", x, -y, 0.87, 0.97, 0.04, n=8)
    for q in (-1, 1):
        xx = x + q * 0.92
        b.cyl("oak", xx, -y, 0.0, 0.50, 0.17, 0.19, 10)
        b.ball("fleece", xx, -y, 0.50, 0.23, 0.35, 10)
        citizen(b, xx, y, look_at_viewer(xx, y) - q * 38, r, r.choice(("mug", "clap", "mug")), wet, sits=True, z=0.02)
    if wet:
        b.bar("trim", (x, -y, 0.9), (x, -y, 2.45), 0.05)
        n = 12
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            P = [(x + 1.5 * math.cos(a0), -y + 1.5 * math.sin(a0), 2.15), (x + 1.5 * math.cos(a1), -y + 1.5 * math.sin(a1), 2.15), (x, -y, 2.62)]
            b._add("s_red" if k % 2 else "s_white", P, [(0, 1, 2), (2, 1, 0)])


def life(b, mats, time):
    night = time != "day"
    wet = time == "evening"
    r = random.Random({"day": 5, "evening": 15, "night": 27}[time])
    lamps = [lamp_post(b, at(px, y), y) for px, y in ((-210, 17.5), (158, 21.0), (652, 30.0), (900, 24.0), (1905, 14.5), (2380, 12.5), (395, 41.0))]
    for px, y, h, p in ((318, 36.0, 10.5, 0.2), (-128, 24.0, 9.0, 1.4)):
        flag_pole(b, at(px, y), y, h, p)
    stall, steam = fish_stall(b, r, time)
    board(b, mats, at(760, 14.6), 14.6)
    # the band on a low stage of planks between barrels
    px, y = BAND
    x = at(px, y)
    turn = look_at_viewer(x, y)
    with b.push(x, -y, 0, turn):
        b.box("oak", -2.75, 2.75, -1.25, 1.10, 0, 0.30)
        for k in range(10):
            b.box(("deck1", "deck2", "deck3")[k % 3], -2.85, 2.85, -1.30 + k * 0.25, -1.06 + k * 0.25, 0.30, 0.345)
        for u, what, w, v in ((-2.15, "accordion", False, 0.15), (-1.10, "fiddle", True, 0.35), (0.02, "drum", False, -0.15), (1.05, "fiddle", False, 0.35), (2.10, "contrabass", True, -0.05)):
            player(b, u, -v, -5 * u, r, what, w, 0.345)
    barrel(b, x - 3.55, y + 0.3)
    barrel(b, x - 3.30, y - 0.5, 0.85)
    barrel(b, x + 3.55, y + 0.2)
    if night:
        posts = [(x - 3.2, -y - 1.2, 3.3), (x, -y - 1.4, 3.5), (x + 3.2, -y - 1.2, 3.3)]
        for p in posts:
            b.bar("oak", (p[0], p[1], 0), p, 0.08)
        string_lights(b, posts, True, 0.45, 0.25)
    p = row(0, 0)
    troll(b, at(TROLL[0], TROLL[1]), TROLL[1], look_at_viewer(at(TROLL[0], TROLL[1]), TROLL[1]) - 8, 1.10)
    for i, (px, y, t, z, cod) in enumerate(((118, 15.4, 20, 0, False), (62, 15.9, -12, 0, True), (100, 15.6, 8, 0.55, False), (1010, 25.6, -30, 0.11, True), (1075, 24.6, -25, 0.11, False), (2120, 11.6, 15, 0, False), (2210, 11.9, -10, 0, True))):
        crate(b, at(px, y), y, t, z=z, cod=cod)
    for px, y, s in ((-10, 15.0, 1.0), (-52, 15.6, 1.0), (1128, 24.0, 1.0), (1162, 23.3, 0.9), (2035, 12.2, 1.0), (560, 33.0, 1.0), (598, 32.4, 1.0)):
        barrel(b, at(px, y), y, s)
    rope_coil(b, at(196, 14.2), 14.2)
    rope_coil(b, at(-120, 12.5), 12.5, 0.9)
    anchor(b, at(262, 15.6), 15.6, 14)
    for px, y in ((880, 19.0), (1010, 19.8), (1135, 18.4)):
        cafe(b, r, at(px, y), y, wet)
    for px, y, t in ((560, 12.6, 20), (596, 13.0, 200), (655, 12.4, 170), (1185, 12.8, 10), (1222, 13.3, 190)):
        gull(b, at(px, y), y, 0, t, 0.95)
    gull(b, at(196, 14.2), 14.2, 0.40, 30, 1.0)
    gull(b, at(-10, 15.0), 15.0, 0.90, 190, 1.0)
    crowd = ((-262, 13.5, 2), (330, 15.9, 2), (470, 16.3, 2), (545, 17.6, 2), (680, 22.5, 2), (835, 27.5, 3), (1206, 21.0, 1), (1960, 12.8, 2), (2310, 11.2, 2), (700, 33.0, 3), (540, 38.0, 3), (420, 43.0, 3), (600, 29.0, 2), (985, 27.5, 2))
    for px, y, n in crowd:
        for k in range(n):
            x, d = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.70, 0.95) * (1.35 if wet else 1), y + r.uniform(-0.3, 0.3)
            citizen(b, x, d, look_at_viewer(x, d) + r.uniform(-26, 26), r, None, wet, child=r.random() < 0.18)
    for i in range(34):                                                                         # walkers far along the quay
        d = r.uniform(46, 80)
        px = r.uniform(225, 320)
        citizen(b, at(px, d), d, r.uniform(0, 360), r, "", wet)
    return lamps, stall, steam


# ---------------------------------------------------------------------------
# colours and light
# ---------------------------------------------------------------------------
def setts(m, wet, turn):
    """Granite setts in courses, with puddles; wet = 0 dry .. 1 rain."""
    N, L = m.node_tree.nodes, m.node_tree.links
    bsdf = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry")
    wob = N.new("ShaderNodeTexNoise")                                                           # the rows are not quite straight
    wob.inputs["Scale"].default_value, wob.inputs["Detail"].default_value = 1.3, 2.0
    L.new(geo.outputs["Position"], wob.inputs["Vector"])
    add = N.new("ShaderNodeMixRGB")
    add.blend_type, add.inputs[0].default_value = "LINEAR_LIGHT", 0.018
    L.new(geo.outputs["Position"], add.inputs[1])
    L.new(wob.outputs["Color"], add.inputs[2])
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(-turn))
    L.new(add.outputs[0], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.offset = 0.5
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (0.74, 0.74, 0.76, 1), (1.18, 1.15, 1.10, 1)
    br.inputs["Mortar"].default_value = (0.36, 0.34, 0.32, 1)
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.010), ("Mortar Smooth", 0.55), ("Brick Width", 0.185), ("Row Height", 0.118)):
        br.inputs[k].default_value = v
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    old = bsdf.inputs["Base Color"].links[0].from_socket
    mul = N.new("ShaderNodeMixRGB")
    mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(old, mul.inputs[1])
    L.new(br.outputs["Color"], mul.inputs[2])
    pud = N.new("ShaderNodeTexNoise")
    pud.inputs["Scale"].default_value, pud.inputs["Detail"].default_value = 0.36, 3.0
    L.new(geo.outputs["Position"], pud.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB")
    lo = 0.60 - 0.13 * wet
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = lo, lo + 0.05
    L.new(pud.outputs["Fac"], ramp.inputs["Fac"])
    dark = N.new("ShaderNodeMixRGB")
    dark.blend_type = "MULTIPLY"
    dark.inputs[2].default_value = (0.42, 0.44, 0.48, 1)
    L.new(ramp.outputs["Color"], dark.inputs[0])
    L.new(mul.outputs[0], dark.inputs[1])
    L.new(dark.outputs[0], bsdf.inputs["Base Color"])
    rough = N.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.62 - 0.40 * wet, 0.03
    L.new(ramp.outputs["Color"], rough.inputs["Value"])
    L.new(rough.outputs[0], bsdf.inputs["Roughness"])
    flat = N.new("ShaderNodeMapRange")                                                          # water fills the joints
    flat.inputs["To Min"].default_value, flat.inputs["To Max"].default_value = 0.55, 0.04
    L.new(ramp.outputs["Color"], flat.inputs["Value"])
    bump = N.new("ShaderNodeBump")
    bump.invert = True
    bump.inputs["Distance"].default_value = 0.02
    L.new(flat.outputs[0], bump.inputs["Strength"])
    L.new(br.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def materials(time):
    night = time != "day"
    wet = {"day": 0.25, "evening": 1.0, "night": 0.72}[time]
    air = {"day": ((0.66, 0.78, 0.90), 2100), "evening": ((0.30, 0.34, 0.48), 620), "night": ((0.040, 0.075, 0.120), 1100)}[time]
    M = Materials(*air)
    gloss = 0.75 - 0.35 * wet
    old = dict(streaks=0.16, bump=0.05)                                                          # paint washed out by the rain
    for n, c in (("red", (0.375, 0.045, 0.030)), ("ochre", (0.720, 0.390, 0.070)), ("rust", (0.520, 0.165, 0.042)), ("white", (0.760, 0.740, 0.680)), ("cream", (0.740, 0.600, 0.360))):
        M.make(n, c, rough=gloss, vary=0.10, scale=1.1, **old)
        M.make(n + "b", tuple(v * f for v, f in zip(c, (0.84, 0.82, 0.80))), rough=gloss, vary=0.12, scale=1.4, **old)
    M.make("curtain", (0.700, 0.690, 0.660) if not night else (0.800, 0.620, 0.420), vary=0.10, scale=5.0, emit=(1.0, 0.66, 0.34) if night else None, power=0.35)
    M.make("herb", (0.060, 0.170, 0.045), vary=0.3)
    M.make("bloom1", (0.780, 0.035, 0.060), vary=0.15, scale=6.0)
    M.make("bloom2", (0.880, 0.840, 0.800), vary=0.10, scale=6.0)
    M.make("green", (0.050, 0.165, 0.110), rough=0.5, vary=0.10)
    M.make("greyblue", (0.215, 0.300, 0.360), rough=0.6, vary=0.10)
    M.make("trim", (0.820, 0.800, 0.740), rough=0.6, vary=0.06, streaks=0.08)
    M.make("oak", (0.235, 0.135, 0.070), rough=0.7, vary=0.25, scale=4.0)
    for n, c in (("deck1", (0.335, 0.270, 0.205)), ("deck2", (0.270, 0.215, 0.165)), ("deck3", (0.395, 0.320, 0.245))):
        M.make(n, c, rough=0.62 - 0.36 * wet, vary=0.22, scale=3.0, bump=0.1)
    M.make("passage", (0.055, 0.036, 0.026), vary=0.3)
    M.make("dark", (0.026, 0.024, 0.026), rough=0.45, vary=0.1)
    M.make("dark2", (0.085, 0.085, 0.095), rough=0.7, vary=0.1)
    warm = (1.0, 0.60, 0.25)
    M.make("pane", (0.045, 0.065, 0.090), rough=0.08, vary=0.2)
    M.make("warm", (0.9, 0.6, 0.3), rough=0.25, vary=0.10, scale=0.8, emit=warm, power=1.5)
    M.make("warm2", (0.9, 0.5, 0.2), rough=0.25, vary=0.10, scale=0.8, emit=(1.0, 0.46, 0.15), power=0.75)
    M.make("show", (0.30, 0.20, 0.11) if not night else (0.9, 0.6, 0.3), rough=0.12, vary=0.35, scale=1.6, emit=warm, power=0.10 if not night else 0.80)
    M.make("globe", (0.92, 0.88, 0.76), rough=0.3, vary=0.02, emit=(1.0, 0.72, 0.38) if night else None, power=9.0)
    M.make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.72, 0.38), power=8.0)
    M.make("black", (0.020, 0.020, 0.024), rough=0.5, vary=0.1)
    M.make("iron", (0.040, 0.042, 0.048), rough=0.4, vary=0.15)
    M.make("gilt", (0.830, 0.540, 0.130), rough=0.30, vary=0.06)
    M["gilt"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.45
    M.make("silver", (0.75, 0.76, 0.78), rough=0.2, vary=0.05)
    M.make("crest", (0.400, 0.030, 0.030), rough=0.45, vary=0.08)
    for n, c in (("tile", (0.330, 0.125, 0.075)), ("tile2", (0.250, 0.105, 0.072)), ("tile3", (0.205, 0.090, 0.066)), ("tile4", (0.170, 0.170, 0.180))):
        M.make(n, c, rough=0.62 - 0.25 * wet, vary=0.25, scale=1.6)
    M.make("brick", (0.400, 0.170, 0.110), vary=0.2, scale=3.0)
    M.make("stone", (0.440, 0.425, 0.400), rough=0.8 - 0.4 * wet, vary=0.16, scale=1.4, bump=0.1)
    M.make("stone2", (0.300, 0.290, 0.275), vary=0.25, scale=1.0, bump=0.3, streaks=0.3)
    M.make("fort", (0.470, 0.440, 0.390), vary=0.16, scale=0.5, streaks=0.2, bump=0.1)
    M.make("fort2", (0.560, 0.530, 0.480), vary=0.14, scale=0.6, streaks=0.2)
    M.make("copper", (0.200, 0.400, 0.330), vary=0.15)
    M.make("setts", {"day": (0.350, 0.325, 0.295), "evening": (0.270, 0.270, 0.285), "night": (0.200, 0.215, 0.255)}[time], vary=0.14, scale=0.9, extra=both(patches(3.2, (0.80, 0.80, 0.82), (1.14, 1.12, 1.08)), patches(0.16, (0.90, 0.91, 0.94), (1.10, 1.04, 0.98), 1.0)))
    setts(M["setts"], wet, TURN)
    M.make("water", {"day": (0.020, 0.095, 0.135), "evening": (0.035, 0.050, 0.075), "night": (0.008, 0.022, 0.036)}[time], rough=0.09 if time != "evening" else 0.20, vary=0.15, scale=0.05)
    ripples(M["water"])
    # carvings, trophies
    M.make("deer", (0.330, 0.170, 0.085), rough=0.85, vary=0.22, scale=7.0, bump=0.2)
    M.make("deer2", (0.420, 0.250, 0.140), rough=0.85, vary=0.20, scale=8.0, bump=0.2)
    M.make("moose", (0.175, 0.100, 0.060), rough=0.85, vary=0.25, scale=7.0, bump=0.25)
    M.make("moose2", (0.320, 0.215, 0.145), rough=0.85, vary=0.2, scale=7.0)
    M.make("antler", (0.700, 0.570, 0.380), rough=0.5, vary=0.22, scale=5.0)
    M.make("horse", (0.880, 0.860, 0.800), rough=0.45, vary=0.05, scale=3.0)
    M.make("carved", (0.600, 0.365, 0.195), rough=0.55, vary=0.16, scale=6.0, bump=0.1)
    M.make("beard", (0.780, 0.720, 0.580), rough=0.6, vary=0.12, scale=6.0)
    M.make("dragon", (0.105, 0.060, 0.040), rough=0.5, vary=0.2, scale=4.0)
    M.make("eye", (0.020, 0.014, 0.012), rough=0.05, vary=0.0)
    M.make("trollskin", (0.420, 0.305, 0.170), rough=0.7, vary=0.20, scale=6.0, bump=0.2)
    M.make("trollhair", (0.120, 0.070, 0.035), rough=0.8, vary=0.3, scale=9.0)
    M.make("trollcoat", (0.085, 0.180, 0.085), rough=0.85, vary=0.2, scale=6.0, bump=0.2)
    M.make("leather", (0.200, 0.110, 0.055), vary=0.15)
    # harbour
    M.make("mast", (0.620, 0.430, 0.210), rough=0.5, vary=0.10)
    M.make("canvas", (0.800, 0.770, 0.690), vary=0.06)
    M.make("rope", (0.560, 0.440, 0.270), vary=0.12)
    M.make("rope2", (0.120, 0.105, 0.090), vary=0.1)
    M.make("float", (0.900, 0.300, 0.050), rough=0.4, vary=0.08)
    M.make("boat1", (0.035, 0.180, 0.330), rough=0.4, vary=0.08, streaks=0.1)
    M.make("boat2", (0.430, 0.045, 0.035), rough=0.4, vary=0.08, streaks=0.1)
    M.make("barrel", (0.400, 0.235, 0.110), rough=0.6, vary=0.22, scale=4.0)
    M.make("crate", (0.300, 0.205, 0.120), vary=0.2, scale=4.0)
    M.make("crate2", (0.560, 0.405, 0.235), vary=0.2, scale=4.0)
    M.make("sack", (0.560, 0.450, 0.290), vary=0.12, scale=9.0, bump=0.2)
    M.make("cod", (0.690, 0.580, 0.400), rough=0.7, vary=0.20, scale=7.0)
    M.make("ice", (0.820, 0.900, 0.950), rough=0.15, vary=0.05)
    M.make("salmon", (0.480, 0.540, 0.580), rough=0.2, vary=0.25, scale=7.0)
    M.make("fillet", (0.930, 0.330, 0.160), rough=0.35, vary=0.12, scale=14.0)
    M.make("prawn", (0.950, 0.400, 0.260), rough=0.4, vary=0.15)
    M.make("crab", (0.640, 0.085, 0.035), rough=0.4, vary=0.15, scale=9.0)
    M.make("soup", (0.920, 0.720, 0.380), rough=0.2, vary=0.1)
    M.make("fleece", (0.800, 0.770, 0.690), vary=0.15, scale=9.0, bump=0.3)
    M.make("fiddle", (0.420, 0.150, 0.045), rough=0.25, vary=0.15, scale=6.0)
    M.make("wood4", (0.720, 0.480, 0.220), rough=0.35, vary=0.12, scale=6.0)
    M.make("letters", (0.930, 0.800, 0.520), rough=0.5, vary=0.0, emit=(0.95, 0.78, 0.48) if night else None, power=0.5)
    # mountain
    dim = {"day": 1.0, "evening": 0.75, "night": 0.7}[time]
    M.make("slope", tuple(c * dim for c in (0.110, 0.165, 0.065)), vary=0.35, scale=0.05)
    M.make("rail", (0.160, 0.140, 0.130), vary=0.1)
    M.make("bed", (0.480, 0.440, 0.390), vary=0.15)
    for n, c in (("spruce1", (0.030, 0.085, 0.045)), ("spruce2", (0.045, 0.110, 0.050)), ("birch1", (0.150, 0.270, 0.060)), ("birch2", (0.110, 0.220, 0.055)), ("birch3", (0.210, 0.310, 0.070))):
        M.make(n, tuple(v * dim for v in c), rough=0.7, vary=0.30, scale=0.25)
    M.make("far1", (0.130, 0.190, 0.190), vary=0.2, scale=0.01)
    M.make("far2", (0.190, 0.250, 0.290), vary=0.2, scale=0.01)
    for n, c in (("skin1", (0.700, 0.460, 0.340)), ("skin5", (0.760, 0.530, 0.410)), ("skin2", (0.480, 0.280, 0.180)), ("skin3", (0.270, 0.145, 0.090)), ("hair1", (0.040, 0.028, 0.022)), ("hair2", (0.250, 0.130, 0.055)), ("hair3", (0.740, 0.540, 0.250)),
                 ("hair4", (0.620, 0.610, 0.590)), ("hair5", (0.460, 0.170, 0.055)), ("denim", (0.110, 0.180, 0.320)), ("khaki", (0.430, 0.340, 0.220)), ("boots", (0.060, 0.120, 0.080)),
                 ("oil", (0.900, 0.560, 0.030)), ("knit1", (0.780, 0.740, 0.650)), ("knit2", (0.150, 0.180, 0.240)), ("knit3", (0.330, 0.330, 0.340)),
                 ("s_red", (0.640, 0.045, 0.040)), ("s_white", (0.860, 0.850, 0.820)), ("s_blue", (0.060, 0.240, 0.620)), ("s_navy", (0.035, 0.065, 0.190)), ("s_teal", (0.030, 0.360, 0.360)), ("s_green", (0.060, 0.260, 0.120)),
                 ("s_yellow", (0.900, 0.580, 0.050)), ("s_black", (0.030, 0.030, 0.036)), ("gull_grey", (0.420, 0.450, 0.490)), ("f_red", (0.620, 0.030, 0.045)), ("f_white", (0.860, 0.855, 0.840)), ("f_blue", (0.020, 0.060, 0.260))):
        M.make(n, c, rough=0.45 if n == "oil" else 0.75, vary=0.07, scale=3.0)
    return M


def lights(time, posts, walls, lanes, stall, far):
    if time == "day":
        heaven((0.78, 0.86, 0.96), (0.32, 0.54, 1.0), 0.66)
        s = light("sun", "SUN", (0, 0, 50), 4.6, (1.0, 0.92, 0.78), aim=(0.80, 0.52, 49.28))
        s.data.angle = math.radians(0.6)
    elif time == "evening":
        heaven((0.50, 0.44, 0.52), (0.24, 0.29, 0.46), 0.62)                                     # low clouds, the light comes from everywhere
        s = light("sky", "SUN", (0, 0, 50), 0.55, (0.66, 0.70, 0.95), aim=(0.45, 0.55, 49.2))
        s.data.angle = math.radians(60)
    else:
        heaven((0.05, 0.34, 0.25), (0.05, 0.10, 0.22), 0.55)                                     # the green shimmer lies on the roofs
        s = light("aurora", "SUN", (0, 0, 50), 0.34, (0.34, 1.0, 0.66), aim=(0.30, 0.50, 49.1))
        s.data.angle = math.radians(50)
    for p in lanes:
        light("lane", "POINT", p, 46 if time == "day" else 120, (1.0, 0.64, 0.34), 0.12).visible_glossy = False
    if time == "day":
        return
    gold = (1.0, 0.62, 0.30)
    k = 0.75 if time == "evening" else 1.0
    for p in posts:
        light("post", "POINT", (p.x, p.y - 0.30, p.z - 0.15), k * 330, gold, 0.18)
    c, s_ = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))
    for p in walls:
        light("wall", "POINT", (p.x + 0.18 * s_, p.y - 0.18 * c, p.z - 0.05), k * 30, gold, 0.10).visible_glossy = False
    for p in stall:
        light("stall", "POINT", (p.x, p.y, p.z - 0.15), k * 42, (1.0, 0.80, 0.56), 0.10).visible_glossy = False
    for u in range(6, 74, 9):                                                                    # washes the fronts from below
        light("front", "SPOT", row(u, 8.0, 0.4), k * 620, (1.0, 0.66, 0.36), 0.6, row(u - 1.0, 0, 7.4), 84).visible_glossy = False
    for px, y, aim, e in ((462, 88, 20, 2600), (548, 88, 20, 2600), (196, 138, 16, 7000), (60, 150, 8, 7000)):
        light("tower", "SPOT", (at(px, y) - 4, y - 6, 2.0), k * e, gold, 0.8, (at(px, y + 8), y + 8, aim), 80).visible_glossy = False
    light("ship", "SPOT", (at(60, 46), 46, 1.0), k * 6500, (1.0, 0.78, 0.52), 0.8, (at(20, 64), 64, 13), 95).visible_glossy = False
    x = at(*BAND)
    light("band", "SPOT", (x * 0.80, 10.6, 4.4), k * 760, (1.0, 0.80, 0.58), 0.5, (x, BAND[1] + 0.3, 1.3), 62).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 1250 if time == "evening" else 1150, (1.0, 0.82, 0.66), 2.2, (0, 8.5, 0), 112).visible_glossy = False


def sky_mask(name):
    """Free sky of the upper 660 lines as a small grey picture, white = free."""
    from PIL import Image
    a = Image.open(name).getchannel("A").crop((0, 0, 2880, 660)).resize((1440, 330), Image.LANCZOS)
    a.point(lambda v: 255 - v).save(os.path.join(REPO, "assets", "stages", "bryggen_nacht_himmel.png"), optimize=True)


def main():
    a = sys.argv[1:]
    time = a[0]
    night = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    quay(b)
    walls, lanes, eyes = street(b, night)
    posts, stall, steam = life(b, mats, time)
    fortress(b, night)
    church(b, night)
    far = mountain(b, mats, time)
    ship = tall_ship(b, at(20, 64), 64, 6, 0.62, night)
    boats = [fishing_boat(b, at(-62, 33), 33, 14, 1.0, "boat1", night), fishing_boat(b, at(-250, 25), 25, 8, 1.0, "boat2", night)]
    b.finish(mats, "b_")
    lights(time, posts, walls, lanes, stall, far)
    name = "bryggen_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.55, "night": 0.85}[time])
    if "--part" not in opt:
        spot = lambda p, near, low: [round(c) for c in canvas(p)] + [round(max(low, near / p.y))]
        glow = [spot(p, 820, 15.0) for p in posts] + [spot(p, 620, 12.0) for p in walls + stall] + [spot(p, 620, 7.0) for p in far + ship + boats] if night else []
        if time == "night" and float(opt.get("--scale", 1)) == 1:
            sky_mask(bpy.context.scene.render.filepath)
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "eyes": [[round(c, 1) for c in canvas(p)] for p in eyes], "steam": [round(c) for c in canvas(steam)]}, f)


if __name__ == "__main__":
    main()
