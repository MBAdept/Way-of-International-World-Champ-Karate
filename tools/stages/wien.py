"""Backdrop for the endurance matches in Vienna: the gravel before the pond below the
Gloriette in the gardens of Schönbrunn. The long arcade of 1775 with its glazed middle,
trophies of armour, lions on the stairs and the eagle on top, clipped hedges and woods
beside it. On the gravel a cafe under parasols, a white pair of horses with their
carriage, musicians in the dress of the emperor's time, couples who waltz, a dachshund,
ducks, and behind the hedge a giraffe from the zoo next door. Three moods: a morning in
May, a concert in the evening, the night of the ball. Drawn together for the game, not
true to scale.

    /opt/bl/bin/python tools/stages/wien.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/wien_<time>.png (transparent where the sky is) and
wien_<time>_points.json (lamps, candles on the water, lower edge of the sky).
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
from bryggen import chain, legs  # noqa: E402
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from copacabana import dog, math_node, ramp_node  # noqa: E402
from dojo import put  # noqa: E402
from istanbul import bench, lamp_post, see_through, text, tree  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import arms, head  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import sky_edge, visitor  # noqa: E402

FRONT = 70.0                                        # distance of the arcade
LOW = 1.6                                           # its floor above the terrace
RISE, FOOT, TOP = 3.3, 53.5, 65.0                    # the bank before it: height, first and last distance
POND = (0.0, 29.5, 14.5, 13.0)                      # middle, half width, half depth
CAFE = ((-95, 12.6), (158, 13.6), (372, 15.2))      # tables: column, distance
STAGE = (1716, 14.6)
COACH = (1420, 21.5)

sakkara.HANDS.update({"violin": ((0.235, 0.345, 1.395), (-0.100, 0.380, 1.300)), "cello": ((0.14, 0.40, 1.36), (-0.24, 0.50, 0.98)), "bow_bass": ((0.16, 0.34, 1.52), (-0.24, 0.46, 1.02)),
                      "lead": ((0.36, 0.34, 1.52), (-0.30, 0.36, 1.40)), "tray": ((0.30, 0.20, 1.44), (-0.20, 0.02, 0.96)), "cup": ((0.12, 0.30, 1.26), (-0.25, 0.10, 0.94)),
                      "waltz_m": ((0.46, 0.20, 1.34), (-0.12, 0.40, 1.16)), "waltz_f": ((-0.02, 0.28, 1.34), (-0.46, 0.20, 1.34)), "rein2": ((0.14, 0.36, 1.10), (-0.14, 0.36, 1.10)),
                      "parasol": ((0.16, 0.20, 1.20), (-0.25, 0.06, 0.84)), "leash": ((0.26, 0.20, 0.96), (-0.25, 0.06, 0.84)), "fan": ((0.14, 0.30, 1.34), (-0.25, 0.06, 0.84))})


# ---------------------------------------------------------------------------
# the building; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
def arch_wall(b, mat, u, w, h, aw, ah, v0, v1, z):
    """A bay of wall, w wide and h high, with a round arch through it."""
    r = aw / 2
    top = [(-r * math.cos(t), ah - r + r * math.sin(t)) for t in [math.pi * i / 20 for i in range(21)]]
    P = [(-w / 2, 0), (-r, 0)] + top + [(r, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    b.extrude(mat, P, v0, v1, u, z)


def archivolt(b, u, aw, ah, v0, v1, z, t=0.42, mat="stone"):
    """Moulding round the arch with a keystone."""
    r = aw / 2
    an = [math.pi * i / 20 for i in range(21)]
    for p, q in zip(an, an[1:]):
        P = [(-k * math.cos(a), ah - r + k * math.sin(a)) for k, a in ((r, p), (r, q), (r + t, q), (r + t, p))]
        b.extrude(mat, [P[0], P[1], P[2], P[3]], v0, v1, u, z)
    b.extrude(mat, [(-0.26, ah - 0.05), (0.26, ah - 0.05), (0.42, ah + 1.0), (-0.42, ah + 1.0)], v0, v1 + 0.16, u, z)
    for s in (-1, 1):
        b.box(mat, u + s * (r + t / 2) - t / 2 - 0.1, u + s * (r + t / 2) + t / 2 + 0.1, v0, v1 + 0.05, z + ah - r - 0.38, z + ah - r)


def column(b, u, v, z0, z1, r, foot=1.3):
    """Tuscan column on a pedestal."""
    w = r * 1.55
    b.box("stone", u - w, u + w, v - w, v + w, z0, z0 + foot)
    b.box("stone", u - w - 0.08, u + w + 0.08, v - w - 0.08, v + w + 0.08, z0 + foot - 0.18, z0 + foot)
    b.cyl("stone", u, v, z0 + foot, z0 + foot + 0.24, r * 1.35, r * 1.22, 18)
    b.cyl("stone", u, v, z0 + foot + 0.24, z1 - 0.62, r, r * 0.84, 18)
    b.cyl("stone", u, v, z1 - 0.78, z1 - 0.70, r * 0.98, n=18)
    b.cyl("stone", u, v, z1 - 0.50, z1 - 0.26, r * 0.90, r * 1.28, 18)
    b.box("stone", u - r * 1.38, u + r * 1.38, v - r * 1.38, v + r * 1.38, z1 - 0.26, z1)


def entablature(b, u0, u1, v, z, h, step=1.25):
    """Architrave, frieze with triglyphs, cornice; v = its face."""
    b.box("stone", u0, u1, v - 1.2, v, z, z + 0.30 * h)
    b.box("stone", u0 - 0.06, u1 + 0.06, v - 1.2, v + 0.08, z + 0.27 * h, z + 0.32 * h)
    b.box("plaster", u0, u1, v - 1.2, v - 0.04, z + 0.32 * h, z + 0.72 * h)
    n = max(1, round((u1 - u0) / step))
    for i in range(n):
        u = u0 + (i + 0.5) * (u1 - u0) / n
        for d in (-0.16, 0.0, 0.16):
            b.box("stone", u + d - 0.055, u + d + 0.055, v - 0.1, v + 0.04, z + 0.33 * h, z + 0.72 * h)
    b.box("stone", u0 - 0.25, u1 + 0.25, v - 1.2, v + 0.28, z + 0.72 * h, z + 0.84 * h)
    b.box("stone", u0 - 0.45, u1 + 0.45, v - 1.2, v + 0.50, z + 0.84 * h, z + h)


def vase(b, u, v, z, s):
    b.box("stone", u - 0.42 * s, u + 0.42 * s, v - 0.42 * s, v + 0.42 * s, z, z + 0.25 * s)
    b.cyl("stone", u, v, z + 0.25 * s, z + 0.5 * s, 0.30 * s, 0.14 * s, 14)
    b.ball("stone", u, v, z + 0.95 * s, 0.46 * s, 1.0, 14)
    b.cyl("stone", u, v, z + 1.15 * s, z + 1.55 * s, 0.32 * s, 0.50 * s, 14)
    b.ball("stone", u, v, z + 1.62 * s, 0.30 * s, 1.5, 12)


def helmet(b, u, v, z, s, mat="relief"):
    b.ball(mat, u, v, z, 0.34 * s, 1.1, 12)
    b.cyl(mat, u, v + 0.04 * s, z - 0.16 * s, z - 0.06 * s, 0.44 * s, 0.38 * s, 12)
    chain(b, mat, [(u, v + 0.34 * s, z + 0.30 * s, 0.07 * s), (u, v + 0.06 * s, z + 0.56 * s, 0.11 * s), (u, v - 0.26 * s, z + 0.40 * s, 0.12 * s), (u, v - 0.48 * s, z - 0.02 * s, 0.08 * s)], 8)


def trophy(b, u, v, z, s, lean=0, mat="relief"):
    """Armour on a pole, shields, standards and spears round it, as the Romans piled them up."""
    with b.push(u, v, z):
        b.box("stone", -1.0 * s, 1.0 * s, -0.7 * s, 0.7 * s, 0, 0.30 * s)
        for a in (-62, -48, -35, 35, 48, 62):                                     # spears and standards
            q = math.radians(a)
            L = (2.9 if abs(a) > 40 else 3.2) * s
            p, e = (0.35 * s * math.sin(q), -0.18 * s, 0.55 * s), (L * math.sin(q), -0.28 * s, 0.35 * s + L * math.cos(q))
            b.bar(mat, p, e, 0.10 * s)
            d = (Vector(e) - Vector(p)).normalized()
            if abs(a) == 48:                                                      # a flag in heavy folds
                t = Vector(e) - d * 0.35 * s
                for k in range(4):
                    c = t - d * 0.34 * s * k + Vector((math.copysign(0.10 * s * k, a), 0.03 * s, -0.22 * s - 0.05 * s * k))
                    b.ball(mat, *c, (0.36 - 0.03 * k) * s, 1.25, 9)
                b.ball(mat, *e, 0.16 * s, 1.2, 8)
            else:
                b.cyl(mat, e[0], e[1], e[2] - 0.05 * s, e[2] + 0.42 * s, 0.15 * s, 0.01, 6)
        b.cyl(mat, 0, 0, 0.30 * s, 0.85 * s, 0.62 * s, 0.44 * s, 14)              # skirt of leather straps
        b.cyl(mat, 0, 0, 0.85 * s, 1.55 * s, 0.42 * s, 0.60 * s, 14)              # cuirass
        for q in (-1, 1):
            b.ball(mat, q * 0.24 * s, 0.34 * s, 1.36 * s, 0.25 * s, 0.9, 10)
            b.ball(mat, q * 0.66 * s, 0, 1.52 * s, 0.25 * s, 0.9, 10)
            with b.push(q * 0.98 * s, 0.34 * s, 0.72 * s, q * 24):                # round shields leaning against it
                b.extrude(mat, disc(0.58 * s, 20), -0.07 * s, 0.03 * s)
                b.frame("stone", disc(0.60 * s, 20), disc(0.50 * s, 20), -0.06 * s, 0.10 * s)
                b.ball("stone", 0, 0.04 * s, 0, 0.16 * s, 1, 10)
        b.cyl(mat, 0, 0, 1.55 * s, 1.80 * s, 0.50 * s, 0.20 * s, 12)
        helmet(b, 0, 0, 2.08 * s, s, mat)


def lion(b, u, v, z, s, turn, mat="relief"):
    """Lying lion, the head raised; looks along +u before it is turned."""
    with b.push(u, v, z, turn):
        chain(b, mat, [(-0.95 * s, 0, 0.42 * s, 0.40 * s), (-0.3 * s, 0, 0.50 * s, 0.38 * s), (0.35 * s, 0, 0.62 * s, 0.42 * s), (0.62 * s, 0, 0.92 * s, 0.36 * s)], 12)
        b.ball(mat, 0.72 * s, 0, 1.12 * s, 0.50 * s, 1.05, 12)                     # mane
        b.ball(mat, 0.98 * s, 0, 1.20 * s, 0.30 * s, 1.0, 12)
        b.ball(mat, 1.22 * s, 0, 1.10 * s, 0.17 * s, 0.8, 10)
        for q in (-1, 1):
            b.ball(mat, 0.80 * s, q * 0.24 * s, 1.52 * s, 0.11 * s, 1, 7)
            chain(b, mat, [(0.40 * s, q * 0.28 * s, 0.35 * s, 0.17 * s), (1.25 * s, q * 0.26 * s, 0.14 * s, 0.13 * s), (1.40 * s, q * 0.26 * s, 0.13 * s, 0.15 * s)], 9)
            chain(b, mat, [(-0.95 * s, q * 0.34 * s, 0.38 * s, 0.28 * s), (-0.45 * s, q * 0.42 * s, 0.16 * s, 0.14 * s)], 9)
        chain(b, mat, [(-1.25 * s, 0, 0.30 * s, 0.10 * s), (-1.50 * s, 0.25 * s, 0.14 * s, 0.07 * s), (-1.20 * s, 0.55 * s, 0.12 * s, 0.07 * s), (-0.95 * s, 0.60 * s, 0.16 * s, 0.12 * s)], 8)


def eagle(b, u, v, z, s, mat="bronze"):
    """Eagle with half spread wings on a globe with a laurel wreath."""
    with b.push(u, v, z):
        b.ball("globe2", 0, 0, 0.95 * s, 0.95 * s, 1, 20)
        b.cyl("bronze", 0, 0, 0.88 * s, 1.02 * s, 0.97 * s, n=22)
        for a in range(0, 360, 20):                                               # wreath at its foot
            q = math.radians(a)
            b.ball("bronze", 1.0 * s * math.cos(q), 1.0 * s * math.sin(q), 0.16 * s, 0.20 * s, 0.8, 7)
        chain(b, mat, [(0, 0, 2.05 * s, 0.34 * s), (0, 0.04 * s, 2.65 * s, 0.46 * s), (0, 0.06 * s, 3.25 * s, 0.34 * s), (-0.06 * s, 0.10 * s, 3.66 * s, 0.22 * s)], 12)
        b.ball(mat, -0.10 * s, 0.14 * s, 3.88 * s, 0.24 * s, 1, 10)
        tube(b, mat, (-0.24 * s, 0.18 * s, 3.90 * s), (-0.56 * s, 0.20 * s, 3.74 * s), 0.11 * s, 0.02 * s, 7)
        for q in (-1, 1):
            b.cyl(mat, q * 0.22 * s, 0, 1.75 * s, 2.15 * s, 0.10 * s, 0.20 * s, 8)
            for k in range(9):                                                    # feathers, the longest outside
                t = k / 8
                p = (q * (0.30 + 0.95 * t) * s, -0.06 * s, (3.05 + 0.62 * math.sin(1.9 * t)) * s)
                e = (q * (0.42 + 1.95 * t) * s, -0.16 * s, (1.70 + 0.75 * t + 0.10 * (k % 2)) * s)
                P = Vector(p)
                E_ = Vector(e)
                n = (E_ - P).normalized()
                w = Vector((-n.z, 0, n.x)) * 0.17 * s
                F = [P - w, P + w, E_ + w * 0.7, E_ + n * 0.16 * s, E_ - w * 0.7]
                b._add(mat, [tuple(c + Vector((0, 0.04 * s, 0))) for c in F] + [tuple(c - Vector((0, 0.04 * s, 0))) for c in F],
                       [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)])
            chain(b, mat, [(q * 0.26 * s, 0, 3.10 * s, 0.24 * s), (q * 0.80 * s, -0.02 * s, 3.50 * s, 0.20 * s), (q * 1.28 * s, -0.05 * s, 3.66 * s, 0.14 * s)], 9)
        for k in range(5):
            b.bar(mat, (0, -0.10 * s, 2.0 * s), ((k - 2) * 0.17 * s, -0.42 * s, 1.35 * s), 0.16 * s)


def glazing(b, u, w, h, v, z, lit):
    """High window in an arch: small panes, a door below."""
    r = w / 2
    P = [(-r, 0), (r, 0)] + [(r * math.cos(t), h - r + r * math.sin(t)) for t in [math.pi * i / 20 for i in range(21)]]
    b.extrude("warm" if lit else "glass", P, v - 0.06, v, u, z)
    for k in range(-3, 4):
        x = k * w / 7
        top = h - r + math.sqrt(max(r * r - x * x, 0))
        b.box("bars", u + x - 0.045, u + x + 0.045, v, v + 0.07, z, z + top)
    for k in range(1, int(h / 0.92) + 1):
        zz = k * 0.92
        half = r if zz < h - r else math.sqrt(max(r * r - (zz - h + r) ** 2, 0))
        b.box("bars", u - half, u + half, v, v + 0.07, z + zz - 0.04, z + zz + 0.04)
    b.box("bars", u - r, u + r, v, v + 0.14, z + h - r - 0.14, z + h - r + 0.10)


def gloriette(b, mats, lit):
    lamps = []
    with b.push(0, -FRONT, RISE):
        b.box("stone2", -46.5, 46.5, -11, 1.6, 0, LOW - 0.25)
        b.box("stone", -46.7, 46.7, -11, 1.75, LOW - 0.25, LOW)
        for k in range(9):                                                        # steps along the middle
            b.box("stone", -14.5, 14.5, 1.6, 5.2 - 0.40 * k, 0.178 * k, 0.178 * (k + 1))
        # middle, like a triumphal arch
        H = 11.4
        for u in (-8.4, 0.0, 8.4):
            arch_wall(b, "plaster", u, 8.4, H, 5.3, 9.7, 0.0, 2.0, LOW)
            archivolt(b, u, 5.3, 9.7, 1.9, 2.14, LOW)
            glazing(b, u, 5.3, 9.7, 0.55, LOW, lit)
        for s in (-1, 1):
            b.box("plaster", min(s * 12.6, s * 13.8), max(s * 12.6, s * 13.8), -11, 2.0, LOW, LOW + H)
            b.box("plaster", min(s * 12.6, s * 13.8), max(s * 12.6, s * 13.8), -11, 2.0, LOW + H, LOW + H + 4)
            for u in (4.2, 12.75):
                for d in (-0.78, 0.78):
                    column(b, s * u + d, 3.05, LOW, LOW + H, 0.56, 1.7)
                    b.box("stone", s * u + d - 0.50, s * u + d + 0.50, 1.9, 2.12, LOW + 1.7, LOW + H)
        b.box("plaster", -13.8, 13.8, -11, -10.4, LOW, LOW + H + 4)
        entablature(b, -14.1, 14.1, 2.75, LOW + H, 2.2)
        for s in (-1, 1):
            for u in (4.2, 12.75):
                entablature(b, s * u - 1.72, s * u + 1.72, 3.95, LOW + H, 2.2)
        A = LOW + H + 2.2                                                         # attic
        b.box("plaster", -13.7, 13.7, -10.6, 2.2, A, A + 3.3)
        b.box("stone", -14.0, 14.0, -10.9, 2.55, A + 3.3, A + 3.75)
        b.box("stone", -13.9, 13.9, -10.7, 2.35, A, A + 0.35)
        b.box("stone", -6.3, 6.3, -2.0, 2.9, A, A + 4.5)
        b.box("plaster", -5.4, 5.4, 2.9, 2.94, A + 0.75, A + 3.65)
        b.box("stone", -6.7, 6.7, -2.3, 3.25, A + 4.5, A + 4.95)
        text(b, mats, "MDCCLXXV", 1.55, 0, 2.98, A + 1.65, "letters_dark")
        for s in (-1, 1):
            for u in (7.4, 10.1, 12.9):
                b.box("stone", s * u - 0.55, s * u + 0.55, 2.2, 2.5, A + 0.35, A + 3.3)
            b.balustrade("stone", min(s * 7.0, s * 13.8), max(s * 7.0, s * 13.8), 2.3, A + 3.75, 1.15, 0.62)
            trophy(b, s * 9.3, 1.3, A + 3.75, 1.30)
            vase(b, s * 13.2, 1.9, A + 4.9, 1.0)
        for w, h in ((4.2, 0.8), (3.1, 1.5), (2.2, 2.1)):
            b.box("stone", -w, w, 0.9 - w * 0.5, 0.9 + w * 0.5, A + 4.95, A + 4.95 + h)
        for s in (-1, 1):                                                         # garlands and captured arms at its feet
            helmet(b, s * 3.5, 1.9, A + 6.05, 1.15)
            with b.push(s * 2.6, 2.5, A + 6.4, s * 20):
                b.extrude("relief", disc(0.72, 18), -0.1, 0.06)
                b.ball("stone", 0, 0.05, 0, 0.2, 1, 9)
        eagle(b, 0, 0.9, A + 7.0, 1.28)
        # the open wings
        W, HW = 7.65, 9.1
        for s in (-1, 1):
            for k in range(4):
                u = s * (13.8 + W * (k + 0.5))
                arch_wall(b, "plaster", u, W, HW, 4.7, 7.7, -0.9, 0.5, LOW)
                archivolt(b, u, 4.7, 7.7, 0.4, 0.64, LOW, 0.36)
                arch_wall(b, "plaster2", u, W, HW, 4.7, 7.7, -10.4, -9.2, LOW)
                lamps.append(Vector((u, FRONT + 4.5, RISE + LOW + 6.4)))
                b.cyl("iron", u, -4.5, LOW + 6.7, LOW + HW, 0.03, n=6)
                b.cyl("globe", u, -4.5, LOW + 6.0, LOW + 6.7, 0.26, 0.34, 8)
            for k in range(1, 5):
                u = s * (13.8 + W * k)
                for d in (-0.66, 0.66):
                    if k == 4 and d * s > 0:
                        continue
                    column(b, u + d, 1.35, LOW, LOW + HW, 0.46, 1.35)
                b.box("plaster2", u - 0.7, u + 0.7, -9.2, -0.9, LOW + HW - 0.9, LOW + HW)
            a, e = 13.8, 13.8 + 4 * W
            b.box("plaster2", min(s * a, s * e), max(s * a, s * e), -10.4, 0.5, LOW + HW - 0.05, LOW + HW + 0.5)
            entablature(b, min(s * a, s * (e + 0.3)), max(s * a, s * (e + 0.3)), 1.05, LOW + HW, 1.75)
            for k in range(1, 5):
                u = s * (13.8 + W * k)
                entablature(b, u - (1.3 if k < 4 else 1.0), u + (1.3 if k < 4 else 1.0), 1.95, LOW + HW, 1.75)
                b.box("stone", u - 0.8, u + 0.8, 0.2, 1.5, LOW + HW + 1.75, LOW + HW + 3.1)
                if k % 2:
                    vase(b, u, 0.85, LOW + HW + 3.1, 1.05)
                else:
                    trophy(b, u, 0.85, LOW + HW + 3.1, 0.92)
            b.balustrade("stone", min(s * a, s * e), max(s * a, s * e), 1.0, LOW + HW + 1.75, 1.15, 0.62)
            # stairs at the end, lions and armour on their walls
            for k in range(11):
                b.box("stone", min(s * 46.5, s * (46.5 + 0.42 * (k + 1))), max(s * 46.5, s * (46.5 + 0.42 * (k + 1))), -9.0, -1.2, 0, LOW * (1 - (k + 0.5) / 11.5))
            b.box("stone", min(s * 44.6, s * 51.6), max(s * 44.6, s * 51.6), -1.2, 1.9, 0, 2.5)
            b.box("stone2", min(s * 44.4, s * 51.8), max(s * 44.4, s * 51.8), -1.4, 2.1, 2.5, 2.9)
            lion(b, s * 50.0, 0.35, 2.9, 1.20, 0 if s > 0 else 180)
            trophy(b, s * 46.6, 0.3, 2.9, 1.45)
    return lamps


# ---------------------------------------------------------------------------
# garden
# ---------------------------------------------------------------------------
def oval(t, grow=0.0):
    x, y, a, c = POND
    return x + (a + grow) * math.cos(t), y + (c + grow) * math.sin(t)


def pond(b):
    n = 96
    an = [2 * math.pi * i / n for i in range(n)]
    for g0, g1, z, m in ((0.0, 0.55, 0.10, "stone"), (0.55, 2.1, 0.06, "lawn")):
        b._add(m, [(oval(t, g0)[0], -oval(t, g0)[1], z) for t in an] + [(oval(t, g1)[0], -oval(t, g1)[1], z) for t in an],
               [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)])
    for g, m, z0, z1 in ((0.0, "stone2", -0.3, 0.10), (0.55, "stone", 0.0, 0.10), (2.1, "kerb", 0.0, 0.07)):
        P = [(oval(t, g)[0], -oval(t, g)[1], z) for z in (z0, z1) for t in an]
        b._add(m, P, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
    for k in range(9):
        t = 2 * math.pi * k / 8
        x, y = (POND[0], POND[1]) if k == 8 else (POND[0] + 3.2 * math.cos(t), POND[1] + 3.2 * math.sin(t))
        b.cyl("stone", x, -y, -0.3, 0.05, 0.16 if k < 8 else 0.9, n=12)
        b.cyl("bronze", x, -y, 0.05, 0.22, 0.06, 0.04, 8)
    b._add("pool", [(oval(t)[0], -oval(t)[1], -0.06) for t in an], [tuple(range(n))[::-1]])


def lily(b, r, x, y, n):
    for _ in range(n):
        u, v = x + r.gauss(0, 0.8), y + r.gauss(0, 0.8)
        b.cyl("lily", u, -v, -0.055, -0.045, r.uniform(0.16, 0.30), n=12, a0=r.uniform(0, 360), a1=None or 700)
        if r.random() < 0.34:
            for k in range(7):
                a = 2 * math.pi * k / 7
                b.bar(r.choice(("f_white", "f_pink")), (u, -v, 0.0), (u + 0.13 * math.cos(a), -v + 0.13 * math.sin(a), 0.11), 0.05)
            b.ball("f_yellow", u, -v, 0.05, 0.04, 1, 6)


def duck(b, x, y, turn, drake, s=1.0, z=-0.06):
    with b.push(x, -y, z, turn):
        body, hd = ("d_grey", "d_green") if drake else ("d_brown", "d_brown")
        b.ball(body, 0, 0, 0.07 * s, 0.17 * s, 0.75, 12)
        b.ball(body, -0.13 * s, 0, 0.10 * s, 0.12 * s, 0.8, 10)
        b.ball("d_breast" if drake else body, 0.11 * s, 0, 0.08 * s, 0.12 * s, 0.9, 10)
        tube(b, body, (-0.2 * s, 0, 0.12 * s), (-0.33 * s, 0, 0.19 * s), 0.05 * s, 0.01, 6)
        tube(b, hd, (0.15 * s, 0, 0.12 * s), (0.19 * s, 0, 0.29 * s), 0.045 * s, 0.04 * s, 8)
        b.ball(hd, 0.205 * s, 0, 0.31 * s, 0.068 * s, 0.95, 10)
        b.bar("beak", (0.25 * s, 0, 0.30 * s), (0.34 * s, 0, 0.28 * s), 0.045 * s)
        if drake:
            b.cyl("s_white", 0.175 * s, 0, 0.19 * s, 0.21 * s, 0.050 * s, n=9)


def hedge_mesh(mats, name, w, h, d, count, size, seed):
    """Clipped hedge: leaves on a box, w wide, d deep, standing on the ground."""
    def shape(q):
        k = q.random() * (w * h * 2 + w * d + 2 * d * h)
        if k < w * h * 2:
            s = -1 if k < w * h else 1
            return (q.uniform(-w / 2, w / 2), s * d / 2, q.uniform(0, h)), (0, s * 1.6, 0.2)
        if k < w * h * 2 + w * d:
            return (q.uniform(-w / 2, w / 2), q.uniform(-d / 2, d / 2), h), (0, 0, 1.6)
        s = q.choice((-1, 1))
        return (s * w / 2, q.uniform(-d / 2, d / 2), q.uniform(0, h)), (s * 1.6, 0, 0.2)
    return leaves(name, mats["hedge"], count, size, shape, seed)


def hedges(b, mats):
    big = [hedge_mesh(mats, "hedge%d" % i, 6.0, 6.4, 1.6, 15000, 0.085, i) for i in range(2)]
    for s in (-1, 1):
        for i, (u, y, turn) in enumerate(((28.5, 31, 68), (30.8, 36.6, 68), (33.2, 42.2, 68), (35.6, 47.8, 68), (38.0, 53.4, 68), (32.0, 27.0, 0), (38.0, 27.0, 0), (44.0, 27.0, 0))):
            a = math.radians(turn * s)
            put(big[i % 2], s * u, y, 0, 1.0, a)
            with b.push(s * u, -y, 0, turn * s):
                b.box("core", -2.98, 2.98, -0.74, 0.74, 0, 6.34)
    low = [hedge_mesh(mats, "low%d" % i, 1.2, 0.34, 0.30, 900, 0.030, 20 + i) for i in range(2)]
    return low


def bank(b, mats):
    """Slope with a broad flight of steps; scrolls of blossoms and box lie on the lawn."""
    b._add("lawn", [(-400, -FOOT, 0), (400, -FOOT, 0), (400, -TOP, RISE), (-400, -TOP, RISE)], [(0, 1, 2, 3)])
    b._add("gravel", [(-400, -TOP, RISE), (400, -TOP, RISE), (400, -240, RISE), (-400, -240, RISE)], [(0, 1, 2, 3)])
    n = 20
    for k in range(n):
        y0 = FOOT - 1.5 + (TOP - FOOT + 1.5) * k / n
        b.box("stone", -8.5, 8.5, -TOP - 0.5, -y0, RISE * k / n, RISE * (k + 1) / n)
    for s in (-1, 1):
        b.box("core", min(s * 41, s * 150), max(s * 41, s * 150), -61, -60, 0, 9.5)  # no sky between the hedges
        for k in range(4):                                                        # cheeks of the steps with vases
            y0, y1 = FOOT - 1.9 + 3.4 * k, FOOT - 1.9 + 3.4 * (k + 1)
            z = RISE * max(0, (y1 - FOOT) / (TOP - FOOT)) + 0.55
            b.box("stone2", min(s * 8.5, s * 9.6), max(s * 8.5, s * 9.6), -y1, -y0, -0.1, z)
            b.box("stone", min(s * 8.4, s * 9.7), max(s * 8.4, s * 9.7), -y1, -y0 + 0.08, z, z + 0.16)
            vase(b, s * 9.05, -y0 - 0.7, z + 0.16, 0.72)
            b.ball("stalk", s * 9.05, -y0 - 0.7, z + 1.42, 0.36, 0.8, 9)
            for i in range(11):
                a = i * 2.4
                w = 0.36 * math.sqrt(1 - (i / 11) ** 2)
                b.ball("f_red" if i % 3 else "f_white", s * 9.05 + w * math.cos(a), -y0 - 0.7 + w * math.sin(a), z + 1.45 + 0.29 * i / 11, 0.10, 0.9, 6)
        lie = lambda u, t: Vector((s * u, FOOT + t * (TOP - FOOT), t * RISE + 0.16))

        def line(mat, pts, w, m):
            for p, q in zip(pts, pts[1:]):
                d = (q - p).length
                for i in range(max(1, int(d / (w * 0.9)))):
                    c = p.lerp(q, i * w * 0.9 / d)
                    b.ball(mat, c.x, -c.y, c.z, w, m, 7)
        for u0 in (11.2, 20.6, 30.0):                                             # three scrolls on either side
            for turn, c0, m in ((1, u0 + 2.3, "f_red"), (-1, u0 + 6.6, "f_red")):
                pts = []
                for i in range(60):                                               # a spiral that runs out in a stem
                    a = i / 59 * 4.6 * math.pi
                    w = 0.10 + 0.9 * (i / 59)
                    pts.append(lie(c0 + turn * 2.05 * w * math.cos(a), 0.52 + 0.36 * w * math.sin(a)))
                line(m, pts, 0.17, 0.8)
                line("f_yellow", [lie(c0 - 0.1, 0.52), lie(c0 + 0.1, 0.52)], 0.30, 0.8)
            line("f_white", [lie(u0 + 4.45, t) for t in (0.10, 0.90)], 0.18, 0.8)
        for t, m in ((0.03, "core"), (0.97, "core")):
            line(m, [lie(10.4, t), lie(39.0, t)], 0.30, 1.0)
        line("f_white", [lie(10.6, 0.075), lie(38.8, 0.075)], 0.17, 0.8)


def topiary(b, mats):
    cone = leaves("cone", mats["hedge"], 5200, 0.055, lambda q: (lambda t, a: ((0.10 + 0.72 * (1 - t)) * math.cos(a), (0.10 + 0.72 * (1 - t)) * math.sin(a), 0.25 + 2.5 * t) and
                  (((0.06 + 0.76 * (1 - t)) * math.cos(a), (0.06 + 0.76 * (1 - t)) * math.sin(a), 0.25 + 2.5 * t), (math.cos(a) * 1.4, math.sin(a) * 1.4, 0.4)))(1 - math.sqrt(q.random()), q.uniform(0, 6.283)), 4)
    for px, y in ((338, 19.6), (1582, 19.6), (-210, 21.5), (2130, 21.5), (500, 46.0), (1420, 46.0), (652, 49.0), (1268, 49.0)):
        x = at(px, y)
        put(cone, x, y, 0.32)
        b.cyl("core", x, -y, 0.5, 2.95, 0.72, 0.04, 14)
        b.box("stone", x - 0.55, x + 0.55, -y - 0.55, -y + 0.55, 0, 0.10)
        b.box("tub", x - 0.48, x + 0.48, -y - 0.48, -y + 0.48, 0.05, 0.62)


def flowers(mats, name, colour, seed, w=0.62, d=0.40, n=34, h=0.24):
    """A piece of a bed: bushy leaves and blossoms on them."""
    r = random.Random(seed)
    b = Builder()
    for _ in range(n * 3):
        u, v, z = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), r.uniform(0.05, h)
        a = r.uniform(0, 6.28)
        q = Vector((math.cos(a), math.sin(a), r.uniform(-0.2, 0.5))) * 0.055
        t = Vector((-math.sin(a), math.cos(a), 0)) * 0.026
        p = Vector((u, v, z))
        b._add("stalk", [tuple(p), tuple(p + q * 0.5 + t), tuple(p + q), tuple(p + q * 0.5 - t)], [(0, 1, 2, 3)])
    for _ in range(n):
        u, v, z = r.uniform(-w / 2, w / 2), r.uniform(-d / 2, d / 2), h + r.uniform(-0.04, 0.05)
        b.ball(colour, u, v, z, r.uniform(0.030, 0.046), 0.7, 6)
    out = []
    for k, (v, f, s) in b.parts.items():
        me = bpy.data.meshes.new("bed_%s_%s" % (name, k))
        me.from_pydata([tuple(p) for p in v], [], f)
        me.polygons.foreach_set("use_smooth", s)
        me.materials.append(mats[k])
        out.append(me)
    return out


def beds(b, mats, low):
    """Two parterres beside the pond: red and white ribbons between low box hedges."""
    kinds = {c: [flowers(mats, "%s%d" % (c, k), "f_" + c, 10 * i + k) for k in range(3)] for i, c in enumerate(("red", "white", "pink", "yellow", "violet"))}
    r = random.Random(5)
    for s in (-1, 1):
        x0, x1 = sorted((s * at(1548, 17.4), s * 19.0))
        for y in (17.0, 20.6):
            n = round((x1 - x0) / 1.2)
            for i in range(n):
                put(r.choice(low), x0 + (i + 0.5) * (x1 - x0) / n, y, 0.0, 1.0, r.choice((0, math.pi)))
        b._add("lawn", [(x0, -17.0, 0.03), (x1, -17.0, 0.03), (x1, -20.6, 0.03), (x0, -20.6, 0.03)], [(0, 1, 2, 3)])
        n = round((x1 - x0) / 0.56)
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            w = math.sin(i * 0.52)
            for k in range(7):
                q = k - 3 - 1.7 * w
                c = "red" if abs(q) < 1.1 else "white" if abs(q) < 2.2 else ("yellow" if (i // 6 + k) % 5 == 0 else "violet") if abs(q) > 3.4 else None
                if c:
                    for me in r.choice(kinds[c]):
                        put(me, x + r.uniform(-0.05, 0.05), 17.35 + 0.44 * k, 0.03 + 0.045 * k, 1.0, r.choice((0, math.pi)) + r.uniform(-0.1, 0.1))


def woods(b, mats):
    """Trees behind the arcade and beside it."""
    crowns = []
    for i, m in enumerate(("leaf1", "leaf2", "leaf3", "leaf1")):
        r = random.Random(40 + i)
        puffs = [(Vector((r.gauss(0, 1.9), r.gauss(0, 1.9), r.uniform(4.0, 11.5))), r.uniform(1.7, 2.7)) for _ in range(15)]

        def shape(q, puffs=puffs):
            c, w = q.choice(puffs)
            d = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized()
            return tuple(c + d * w * q.uniform(0.82, 1.05)), tuple(d + Vector((0, 0, 0.3)))
        crowns.append((leaves("crown%d" % i, mats[m], 9000, 0.34, shape, 60 + i), puffs))
    r = random.Random(12)
    spots = [(r.uniform(-95, 95), r.uniform(104, 128)) for _ in range(64)]
    spots += [(s * r.uniform(54, 92), r.uniform(62, 98)) for s in (-1, 1) for _ in range(20)]
    spots += [(s * r.uniform(41, 62), r.uniform(33, 56)) for s in (-1, 1) for _ in range(11)]
    for x, y in spots:
        me, puffs = r.choice(crowns)
        k, a = r.uniform(0.95, 1.30), r.uniform(0, 6.28)
        z = RISE if y > TOP else 0.0
        put(me, x, y, z, k, a)
        for c, w in puffs[::2]:
            p = Matrix.Rotation(a, 3, "Z") @ (c * k)
            b.ball("core", x + p.x, -(y + p.y), z + p.z, w * k * 0.80, 1, 8)
        b.cyl("bark", x, -y, z, z + 5.5 * k, 0.34 * k, 0.24 * k, 8)


def giraffe(b, x, y, turn, s=1.0):
    """Only head and neck are seen over the hedge."""
    with b.push(x, -y, 0, turn):
        pts = [(0.0, 0, 3.0 * s, 0.52 * s), (0.45 * s, 0, 4.6 * s, 0.38 * s), (0.95 * s, 0, 6.4 * s, 0.28 * s), (1.30 * s, 0, 7.75 * s, 0.25 * s)]
        chain(b, "giraffe", pts, 16)
        chain(b, "g_mane", [(-0.35 * s, 0, 4.4 * s, 0.12 * s), (0.62 * s, 0, 6.5 * s, 0.11 * s), (1.05 * s, 0, 7.9 * s, 0.10 * s)], 7)
        chain(b, "giraffe", [(1.34 * s, 0, 7.90 * s, 0.30 * s), (1.80 * s, 0, 7.72 * s, 0.22 * s)], 12)
        chain(b, "g_nose", [(1.90 * s, 0, 7.67 * s, 0.20 * s), (2.16 * s, 0, 7.56 * s, 0.18 * s)], 12)
        for q in (-1, 1):
            tube(b, "giraffe", (1.22 * s, q * 0.13 * s, 8.10 * s), (1.14 * s, q * 0.17 * s, 8.48 * s), 0.055 * s, 0.045 * s, 8)
            b.ball("g_mane", 1.13 * s, q * 0.17 * s, 8.52 * s, 0.085 * s, 1, 8)
            tube(b, "giraffe", (1.14 * s, q * 0.24 * s, 8.02 * s), (0.98 * s, q * 0.66 * s, 8.16 * s), 0.12 * s, 0.03 * s, 8)
            b.ball("dark", 1.50 * s, q * 0.235 * s, 7.98 * s, 0.070 * s, 1, 8)
            b.ball("dark", 2.26 * s, q * 0.08 * s, 7.60 * s, 0.030 * s, 1, 6)
        b.bar("leafy", (2.10 * s, -0.25 * s, 7.42 * s), (2.28 * s, 0.55 * s, 7.30 * s), 0.05 * s)
        for k in range(5):
            b.ball("leafy", (2.2 + 0.05 * (k % 2)) * s, (0.20 + 0.10 * k) * s, (7.38 - 0.03 * k) * s, 0.10 * s, 0.5, 6)


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
GOWNS = ("g_rose", "g_sky", "g_cream", "g_mint", "g_gold", "g_wine", "g_lilac", "g_night")


def skirt(b, mat, h, wide=0.52, sway=(0.0, 0.0), n=22):
    """Ball gown from the waist to the ground, in folds."""
    rows = ((0.985, 0.135), (0.90, 0.20), (0.70, 0.32), (0.40, 0.43), (0.12, 0.50), (0.03, 0.52))
    P, F = [], []
    for z, w in rows:
        k = 1 - z
        for i in range(n * 2):
            a = math.pi * i / n
            q = w * wide / 0.52 * (1 + (0.07 * k if i % 2 else -0.05 * k))
            P.append((q * h * math.cos(a) + sway[0] * k * k, q * h * math.sin(a) + sway[1] * k * k, z * h))
    m = n * 2
    for r_ in range(len(rows) - 1):
        F += [(r_ * m + i, (r_ + 1) * m + i, (r_ + 1) * m + (i + 1) % m, r_ * m + (i + 1) % m) for i in range(m)]
    b._add(mat, P, F, True)


def lady(b, x, y, turn, r, does, gown=None, mask=False, z=0.0, sway=(0.0, 0.0), day=False):
    """Long gown, bare or gloved arms, hair pinned up."""
    skin, hair = r.choice(("skin1", "skin5", "skin2", "skin3")), r.choice(("hair1", "hair2", "hair3", "hair5", "hair3"))
    h = r.uniform(0.94, 1.00)
    gown = gown or r.choice(GOWNS)
    with b.push(x, -y, z, turn):
        skirt(b, gown, h, 0.40 if day else 0.52, sway)
        b.cyl("s_white" if day else gown, 0, 0, 0.965 * h, 1.02 * h, 0.140 * h, 0.137 * h, 16)
        b.cyl(gown, 0, 0, 0.96 * h, 1.22 * h, 0.130 * h, 0.168 * h, 14)
        b.cyl(gown if day else skin, 0, 0, 1.22 * h, 1.39 * h, 0.166 * h, 0.085 * h, 14)
        for q in (-1, 1):
            b.ball(gown, q * 0.165 * h, 0, 1.285 * h, 0.085 * h, 0.9, 10)
        head(b, h, skin)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        b.ball(hair, 0, -0.085, 1.71 * h, 0.070 * h, 0.9, 10)
        if day and r.random() < 0.7:
            b.cyl("straw", 0, 0, 1.665 * h, 1.682 * h, 0.235 * h, 0.215 * h, 18)
            b.cyl("straw", 0, 0, 1.68 * h, 1.77 * h, 0.110 * h, 0.095 * h, 14)
            b.cyl("s_red", 0, 0, 1.682 * h, 1.71 * h, 0.113 * h, 0.111 * h, 14)
        elif not day:
            b.ball("g_gold" if mask else "pearl", 0, 0.045, 1.725 * h, 0.030 * h, 0.8, 8)
        if mask:
            b.box(r.choice(("g_gold", "s_white", "dark")), -0.088 * h, 0.088 * h, 0.088 * h, 0.120 * h, 1.585 * h, 1.632 * h)
        arms(b, r, h, does, "gloves" if not day else gown, "gloves" if not day else skin, False)
        if does == "parasol":
            p = sakkara.HANDS["parasol"][0]
            b.bar("wood2", (p[0] * h, p[1] * h, (p[2] - 0.15) * h), (p[0] * h, p[1] * h - 0.06, 2.06 * h), 0.022)
            m, R = 12, 0.58
            top = (p[0] * h, p[1] * h - 0.06, 2.14 * h)
            for k in range(m):
                a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m
                P = [(top[0] + R * math.cos(a0), top[1] + R * math.sin(a0), top[2] - 0.24), (top[0] + R * math.cos(a1), top[1] + R * math.sin(a1), top[2] - 0.24), top]
                b._add("s_white" if k % 2 else "g_rose", P, [(0, 1, 2)])
        elif does == "cup":
            cup(b, 0.12 * h, 0.32 * h, 1.27 * h)
        elif does == "fan":
            for k in range(7):
                a = math.radians(-60 + 20 * k)
                b.bar("s_white", (0.14 * h, 0.33 * h, 1.34 * h), (0.14 * h + 0.19 * math.sin(a), 0.34 * h, 1.34 * h + 0.19 * math.cos(a)), 0.035)


def cup(b, u, v, z):
    b.cyl("s_white", u, v, z - 0.012, z, 0.055, n=12)
    b.cyl("s_white", u, v, z, z + 0.055, 0.028, 0.038, 10)
    b.cyl("coffee", u, v, z + 0.052, z + 0.057, 0.034, n=10)


def gentleman(b, x, y, turn, r, does, coat="tails", hat=None, mask=False, z=0.0, sits=False):
    """Black tailcoat, white shirt front and bow tie."""
    skin, hair = r.choice(("skin1", "skin5", "skin2", "skin1")), r.choice(("hair1", "hair2", "hair3", "hair4"))
    h = r.uniform(1.0, 1.06)
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            seated(b, h, "tails2", "dark")
        else:
            legs(b, h, "tails2")
            for q in (-1, 1):                                                     # the tails
                b._add(coat, [(q * 0.02, -0.15 * h, 0.95 * h), (q * 0.15 * h, -0.10 * h, 0.95 * h), (q * 0.11 * h, -0.13 * h, 0.52 * h), (q * 0.03 * h, -0.17 * h, 0.50 * h)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b.cyl(coat, 0, 0, 0.90 * h, 1.18 * h, 0.152 * h, 0.182 * h, 14)
        b.cyl(coat, 0, 0, 1.18 * h, 1.39 * h, 0.182 * h, 0.095 * h, 14)
        b._add("s_white", [(-0.062 * h, 0.150 * h, 1.36 * h), (0.062 * h, 0.150 * h, 1.36 * h), (0.075 * h, 0.186 * h, 1.16 * h), (0.050 * h, 0.168 * h, 0.95 * h), (-0.050 * h, 0.168 * h, 0.95 * h), (-0.075 * h, 0.186 * h, 1.16 * h)], [(0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0)])
        for q in (-1, 1):
            b.ball("s_white" if coat == "tails" else "dark", q * 0.030 * h, 0.120 * h, 1.395 * h, 0.026 * h, 0.7, 7)
        head(b, h, skin, hair if r.random() < 0.35 else None)
        b.ball(hair, 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if hat == "top":
            b.cyl("tails", 0, 0, 1.665 * h, 1.682 * h, 0.180 * h, 0.172 * h, 18)
            b.cyl("tails", 0, 0, 1.68 * h, 1.90 * h, 0.108 * h, 0.116 * h, 16)
        elif hat == "bowler":
            b.cyl("tails", 0, 0, 1.655 * h, 1.675 * h, 0.168 * h, 0.160 * h, 18)
            b.ball("tails", 0, 0, 1.675 * h, 0.116 * h, 1.05, 14, True)
        if mask:
            b.box(r.choice(("s_white", "dark", "g_gold")), -0.088 * h, 0.088 * h, 0.088 * h, 0.120 * h, 1.585 * h, 1.632 * h)
        arms(b, r, h, does, coat, "gloves" if coat == "tails" and not sits else skin, False)
        if does == "cup":
            cup(b, 0.12 * h, 0.32 * h, 1.27 * h)
        if does == "tray":                                                        # the waiter
            b.box("s_white", -0.155 * h, 0.155 * h, 0.155 * h, 0.172 * h, 0.52 * h, 0.96 * h)
            b.cyl("silver", 0.30 * h, 0.22 * h, 1.475 * h, 1.49 * h, 0.20, n=20)
            cup(b, 0.22 * h, 0.22 * h, 1.50 * h)
            cup(b, 0.36 * h, 0.16 * h, 1.50 * h)
            b.cyl("torte", 0.32 * h, 0.30 * h, 1.49 * h, 1.545 * h, 0.055, n=12)
            b.bar("s_white", (-0.27 * h, 0.06 * h, 1.00 * h), (-0.27 * h, 0.06 * h, 0.72 * h), 0.09)


def seated(b, h, mat, shoe, low=None):
    for s in (-0.10, 0.10):
        tube(b, mat, (s, 0, 0.92 * h), (s * 1.5, 0.42 * h, 0.94 * h), 0.090 * h, 0.076 * h)
        tube(b, low or mat, (s * 1.5, 0.42 * h, 0.94 * h), (s * 1.5, 0.40 * h, 0.50 * h), 0.060 * h, 0.046 * h)
        b.box(shoe, s * 1.5 - 0.05, s * 1.5 + 0.05, 0.34 * h, 0.60 * h, 0.44 * h, 0.51 * h)


def couple(b, x, y, turn, r, mask=False, hat=None):
    """In waltz hold, face to face; the skirt swings out."""
    a = math.radians(turn)
    fx, fy = math.sin(a), -math.cos(a)                                            # where he looks
    d = 0.21
    q = r.uniform(-0.3, 0.3)
    gentleman(b, x - fx * d, y - fy * d, turn, r, "waltz_m", mask=mask, hat=hat)
    lady(b, x + fx * d, y + fy * d, turn + 180, r, "waltz_f", mask=mask, sway=(0.42 * math.cos(q), 0.10 + 0.3 * math.sin(q)))


def thonet(b, x, y, turn, z=0.0):
    """Bentwood chair."""
    with b.push(x, -y, z, turn):
        b.cyl("bent", 0, 0, 0.44, 0.47, 0.20, n=18)
        for u, v in ((-0.14, 0.14), (0.14, 0.14), (-0.14, -0.14), (0.14, -0.14)):
            tube(b, "bent", (u, v, 0.45), (u * 1.3, v * 1.3, 0.0), 0.016, 0.014, 6)
        P = [(0.19 * math.cos(t), -0.17, 0.46 + 0.48 * math.sin(t)) for t in [math.pi * i / 12 for i in range(13)]]
        for p, q in zip(P, P[1:]):
            tube(b, "bent", p, q, 0.016, 0.016, 6)
        P = [(0.11 * math.cos(t), -0.17, 0.46 + 0.34 * math.sin(t)) for t in [math.pi * i / 10 for i in range(11)]]
        for p, q in zip(P, P[1:]):
            tube(b, "bent", p, q, 0.011, 0.011, 6)


def cafe_table(b, r, x, y, time, parasol=True):
    """Marble top, coffee and cake, two guests."""
    for k in range(3):
        a = 2.1 * k
        tube(b, "iron", (x, -y, 0.10), (x + 0.26 * math.cos(a), -y + 0.26 * math.sin(a), 0.0), 0.022, 0.016, 6)
    b.cyl("iron", x, -y, 0.06, 0.70, 0.028, n=8)
    b.cyl("marble", x, -y, 0.70, 0.73, 0.38, n=26)
    cup(b, x - 0.16, -y + 0.16, 0.742)
    cup(b, x + 0.20, -y + 0.05, 0.742)
    b.cyl("s_white", x + 0.02, -y - 0.06, 0.73, 0.742, 0.11, n=16)
    b.cyl("torte", x + 0.02, -y - 0.06, 0.742, 0.80, 0.085, n=16, a0=40, a1=340)
    b.cyl("s_white", x - 0.05, -y + 0.25, 0.73, 0.85, 0.026, n=8)
    for q in (-1, 1):
        xx = x + q * 0.74
        t = look_at_viewer(xx, y) - q * 52
        thonet(b, xx, y, t)
        if time == "day":
            if (q > 0) == (r.random() < 0.5):
                visitor(b, xx, y, t, r, "", sits=True, z=0.04)
            else:
                gentleman(b, xx, y, t, r, "cup", "suit", sits=True, z=0.04)
        elif q > 0:
            gentleman(b, xx, y, t, r, "cup", sits=True, z=0.04, mask=time == "night")
        else:
            lady(b, xx, y, t, r, "cup", mask=time == "night", z=-0.40)
    if parasol:
        b.cyl("wood2", x, -y - 0.55, 0.0, 2.95, 0.028, n=8)
        b.cyl("iron", x, -y - 0.55, 0.0, 0.08, 0.26, n=14)
        m, R = 10, 1.62
        for k in range(m):
            a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m
            c = (x, -y - 0.55)
            lo = [(c[0] + R * math.cos(a), c[1] + R * math.sin(a)) for a in (a0, a1)]
            P = [(*lo[0], 2.42), (*lo[1], 2.42), (*c, 2.98), (*lo[1], 2.24), (*lo[0], 2.24)]
            b._add("s_red" if k % 2 else "s_white", P, [(0, 1, 2), (0, 4, 3, 1)])


def violin_body(b, c, a, t, k, big=1.0):
    """Body and neck along a; t lies in its top, k scales it."""
    nrm = Vector(a).cross(Vector(t)).normalized()
    for q, w in ((0.00, 0.082), (0.075, 0.058), (0.145, 0.070)):
        p = c + a * q * k
        P = [tuple(p + (t * math.cos(2 * math.pi * i / 16) + a * math.sin(2 * math.pi * i / 16)) * w * k + nrm * zz) for zz in (-0.024 * big, 0.024 * big) for i in range(16)]
        b._add("fiddle", P, [tuple(range(16)), tuple(range(31, 15, -1)), tuple(range(15, -1, -1)), tuple(range(16, 32))] + [(i, i + 16, (i + 1) % 16 + 16, (i + 1) % 16) for i in range(16)] + [((i + 1) % 16, (i + 1) % 16 + 16, i + 16, i) for i in range(16)])


def musician(b, x, y, turn, r, plays, coat, z=0.0):
    """Player of the imperial time: white wig, embroidered coat, breeches, white stockings."""
    skin, h = r.choice(("skin1", "skin5")), r.uniform(0.98, 1.04)
    sits = plays == "cello"
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            seated(b, h, "breeches", "dark", "s_white")
            for s in (-1, 1):
                b.bar("bent", (s * 0.16, -0.14, 0.44 * h), (s * 0.16, -0.14, 1.38 * h), 0.03)
                for v in (-0.14, 0.14):
                    b.bar("bent", (s * 0.16, v, 0.44 * h), (s * 0.15, v, 0.88 * h), 0.03)
            b.box("s_red", -0.19, 0.19, -0.18, 0.19, 0.84 * h, 0.89 * h)
        else:
            legs(b, h, "breeches", "dark", "s_white")
            for q in (-1, 1):                                                     # skirts of the coat
                b._add(coat, [(q * 0.06 * h, 0.140 * h, 0.98 * h), (q * 0.165 * h, 0.03 * h, 0.98 * h), (q * 0.13 * h, -0.13 * h, 0.98 * h), (q * 0.17 * h, -0.20 * h, 0.52 * h), (q * 0.25 * h, 0.02 * h, 0.52 * h), (q * 0.15 * h, 0.15 * h, 0.54 * h)],
                       [(0, 1, 4, 5), (1, 2, 3, 4), (5, 4, 1, 0), (4, 3, 2, 1)])
        b.cyl(coat, 0, 0, 0.90 * h, 1.18 * h, 0.156 * h, 0.184 * h, 14)
        b.cyl(coat, 0, 0, 1.18 * h, 1.39 * h, 0.184 * h, 0.095 * h, 14)
        b._add("s_cream", [(-0.055 * h, 0.155 * h, 1.34 * h), (0.055 * h, 0.155 * h, 1.34 * h), (0.060 * h, 0.190 * h, 1.16 * h), (0.055 * h, 0.172 * h, 0.94 * h), (-0.055 * h, 0.172 * h, 0.94 * h), (-0.060 * h, 0.190 * h, 1.16 * h)], [(0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0)])
        for q in (-1, 1):
            b.bar("gilt", (q * 0.066 * h, 0.186 * h, 0.95 * h), (q * 0.062 * h, 0.150 * h, 1.34 * h), 0.016)
        for k in range(3):
            b.ball("s_white", 0, 0.165 * h, (1.34 - 0.045 * k) * h, (0.046 - 0.006 * k) * h, 0.7, 8)
        head(b, h, skin)
        b.ball("wig", 0, -0.028, 1.625 * h, 0.113 * h, 1.05, 12)                   # wig with rolls and a tail
        for q in (-1, 1):
            for k in range(2):
                tube(b, "wig", (q * 0.110 * h, 0.045 * h, (1.555 - 0.055 * k) * h), (q * 0.110 * h, -0.055 * h, (1.555 - 0.055 * k) * h), 0.030 * h, 0.030 * h, 8)
        b.ball("dark", 0, -0.135 * h, 1.53 * h, 0.040 * h, 0.8, 8)
        tube(b, "wig", (0, -0.13 * h, 1.52 * h), (0, -0.17 * h, 1.30 * h), 0.034 * h, 0.018 * h, 8)
        arms(b, r, h, plays, coat, skin, False)
        for s, i in ((1, 0), (-1, 1)):                                            # lace at the cuffs
            p = sakkara.HANDS[plays][i]
            b.ball("s_white", p[0] * 0.92 * h, p[1] * 0.90 * h, p[2] * h - 0.02, 0.050 * h, 0.9, 8)
        hand = Vector(sakkara.HANDS[plays][1]) * h
        if plays == "violin":
            c, d = Vector((0.130, 0.160, 1.405)) * h, Vector((0.300, 0.400, 1.395)) * h
            a = (d - c).normalized()
            t = Vector((-a.y, a.x, 0.0))
            violin_body(b, c, a, t, h)
            b.bar("dark", tuple(c + a * 0.10 * h + Vector((0, 0, 0.032))), tuple(c + a * 0.37 * h + Vector((0, 0, 0.030))), 0.026)
            b.ball("fiddle", *(c + a * 0.39 * h), 0.030, 1, 8)
            p = c + a * 0.10 * h + Vector((0, 0, 0.055))
            w = (hand - p).normalized()
            b.bar("fiddle", tuple(p - w * 0.22), tuple(hand + w * 0.05), 0.014)
            b.bar("s_white", tuple(p - w * 0.22 + Vector((0, 0, -0.022))), tuple(hand + w * 0.02 + Vector((0, 0, -0.022))), 0.008)
        elif plays in ("cello", "bow_bass"):
            k = 3.0 if plays == "cello" else 3.9
            c = Vector((0.0, 0.34 * h, (0.72 if plays == "cello" else 0.42) * h))
            a = Vector((0.05, -0.16, 1.0)).normalized()
            t = Vector((1, 0, 0))
            violin_body(b, c, a, t, k * 0.92, 4.0)
            e = c + a * 0.44 * k
            out = Vector((0, 0.10, 0.02))
            b.bar("dark", tuple(c + a * 0.10 * k + out), tuple(e + out * 0.4), 0.050)
            b.ball("fiddle", *(e + a * 0.05 + out * 0.4), 0.055, 1.2, 8)
            b.bar("fiddle", tuple(c - a * 0.02 + out), tuple(c - a * 0.02 + t * 0.05 + out), 0.10)
            b.bar("iron", tuple(c - a * 0.08 * k), tuple(c - a * 0.14 * k), 0.022)
            p = c + a * 0.10 * k + out * 1.3
            w = (hand - p)
            w.z = 0
            w.normalize()
            b.bar("fiddle", tuple(p - w * 0.25), tuple(p + w * 0.42), 0.018)
        elif plays == "lead":
            b.bar("s_white", (-0.30 * h, 0.36 * h, 1.40 * h), (-0.22 * h, 0.66 * h, 1.60 * h), 0.014)


def music_stand(b, x, y, turn, z):
    with b.push(x, -y, z, turn):
        for k in range(3):
            a = 2.1 * k + 0.5
            tube(b, "gilt", (0, 0, 0.14), (0.20 * math.cos(a), 0.20 * math.sin(a), 0), 0.012, 0.010, 6)
        b.cyl("gilt", 0, 0, 0.12, 1.02, 0.012, n=6)
        b._add("wood2", [(-0.24, 0.05, 1.0), (0.24, 0.05, 1.0), (0.24, -0.10, 1.32), (-0.24, -0.10, 1.32)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b._add("s_white", [(-0.20, 0.03, 1.03), (0.20, 0.03, 1.03), (0.20, -0.095, 1.30), (-0.20, -0.095, 1.30)], [(0, 1, 2, 3), (3, 2, 1, 0)])


def orchestra(b, r, time):
    """Strings on a round carpeted step, a light roof on gilded poles over them."""
    x, y = at(*STAGE), STAGE[1]
    turn = look_at_viewer(x, y) + 8
    a = math.radians(turn)
    spot = lambda u, v: (x + u * math.cos(a) + v * math.sin(a), y - (v * math.cos(a) - u * math.sin(a)))
    with b.push(x, -y, 0, turn):
        b.cyl("stone", 0, 0, 0, 0.12, 2.75, n=40)
        b.cyl("s_wine", 0, 0, 0.12, 0.24, 2.55, n=40)
        b.cyl("gilt", 0, 0, 0.13, 0.17, 2.57, n=40)
        for k in range(6):
            q = math.pi / 6 + k * math.pi / 3
            u, v = 2.40 * math.cos(q), 2.40 * math.sin(q)
            b.cyl("s_white", u, v, 0.2, 3.05, 0.045, n=10)
            b.ball("gilt", u, v, 3.12, 0.085, 1, 10)
            b.cyl("gilt", u, v, 0.2, 0.42, 0.085, 0.05, 10)
        m = 24
        for k in range(m):
            a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m
            c = "s_white" if k % 2 else "s_red"
            f = lambda q, w, z_: (w * math.cos(q), w * math.sin(q), z_)
            b._add(c, [f(a0, 2.75, 3.00), f(a1, 2.75, 3.00), f(a1, 1.35, 3.62), f(a0, 1.35, 3.62), (0, 0, 4.15)], [(0, 1, 2, 3), (3, 2, 4)])
            mid = (a0 + a1) / 2
            b._add(c, [f(a0, 2.75, 3.00), f(a1, 2.75, 3.00), f(a1, 2.78, 2.84), f(mid, 2.79, 2.72), f(a0, 2.78, 2.84)], [(0, 1, 2, 3, 4)])
        b.ball("gilt", 0, 0, 4.22, 0.14, 1.3, 12)
    for u, v, plays, coat in ((-1.55, 0.35, "violin", "c_red"), (-0.72, 0.85, "violin", "c_blue"), (0.45, 0.95, "cello", "c_red"), (1.52, 0.35, "violin", "c_gold"), (0.95, -0.75, "bow_bass", "c_blue")):
        p, q = spot(u, v)
        musician(b, p, q, look_at_viewer(p, q) + r.uniform(-12, 12) - u * 9, r, plays, coat, 0.24)
        if plays != "bow_bass":
            p, q = spot(u * 0.92 - 0.30, v + 0.55)
            music_stand(b, p, q, look_at_viewer(p, q) + 168, 0.24)
    return [Vector((*spot(0, 0.6), 2.9))]


def horse(b, v, step, coat, mane):
    """Light grey horse looking along +u, harnessed."""
    chain(b, coat, [(-0.62, v, 1.22, 0.33), (-0.15, v, 1.16, 0.31), (0.35, v, 1.20, 0.32), (0.58, v, 1.34, 0.27)], 14)
    chain(b, coat, [(0.62, v, 1.45, 0.25), (0.88, v, 1.80, 0.17), (1.02, v, 2.02, 0.14)], 12)
    chain(b, coat, [(1.02, v, 2.06, 0.13), (1.22, v, 1.92, 0.105), (1.40, v, 1.74, 0.080)], 10)
    b.ball("d_grey", 1.43, v, 1.71, 0.078, 1, 9)
    for q in (-1, 1):
        b.cyl(coat, 0.98, v + q * 0.07, 2.15, 2.30, 0.035, 0.005, 6)
        b.ball("dark", 1.14, v + q * 0.105, 2.03, 0.022, 1, 6)
    chain(b, mane, [(1.00, v, 2.20, 0.06), (0.80, v, 1.98, 0.08), (0.58, v, 1.70, 0.09)], 8)
    chain(b, mane, [(-0.90, v, 1.38, 0.07), (-1.06, v, 1.05, 0.09), (-1.06, v, 0.55, 0.04)], 8)
    for k, (u, s) in enumerate(((-0.66, -step), (-0.60, step), (0.46, step * 1.2), (0.52, -step * 0.6))):
        w = v + (0.15 if k % 2 else -0.15)
        lift = 0.16 if k == 2 else 0.0
        chain(b, coat, [(u, w, 1.05, 0.15), (u + s * 0.5, w, 0.60 + lift, 0.075), (u + s * (0.2 if k == 2 else 0.75), w, 0.13 + lift, 0.055)], 9)
        e = u + s * (0.2 if k == 2 else 0.75)
        b.cyl("dark", e + 0.02, w, lift, 0.10 + lift, 0.085, 0.062, 9)
    for p, q in (((0.30, 1.52), (0.34, 0.90)), ((-0.35, 1.50), (-0.35, 0.86))):                 # harness
        for w in (-0.33, 0.33):
            b.bar("s_red", (p[0], v + w * 0.55, p[1]), (q[0], v + w, (p[1] + q[1]) / 2), 0.04)
            b.bar("s_red", (q[0], v + w, (p[1] + q[1]) / 2), (q[0], v + w * 0.5, q[1]), 0.04)
    b.bar("s_red", (0.62, v + 0.33, 1.25), (-0.95, v + 0.33, 1.12), 0.035)
    b.bar("s_red", (0.62, v - 0.33, 1.25), (-0.95, v - 0.33, 1.12), 0.035)
    b.bar("dark", (0.98, v - 0.15, 2.0), (0.98, v + 0.15, 2.0), 0.03)
    for q in (-1, 1):
        b.bar("dark", (1.00, v + q * 0.13, 2.12), (1.30, v + q * 0.10, 1.80), 0.022)
    for k in range(5):
        b.bar("s_white" if k % 2 else "s_red", (0.98, v, 2.2), (0.98 - 0.10 + 0.05 * k, v, 2.48), 0.035)


def fiaker(b, r, x, y, turn, lit):
    """Open carriage with two greys, the coachman in a bowler hat; guests on the back seat."""
    with b.push(x, -y, 0, turn):
        for v, s in ((-0.42, 0.26), (0.42, -0.24)):
            with b.push(2.35, 0, 0):
                horse(b, v, s, "h_white" if v > 0 else "h_grey", "h_mane")
        b.bar("lack", (0.3, 0, 0.72), (2.9, 0, 0.92), 0.07)
        for u, R in ((-1.75, 0.60), (0.05, 0.46)):
            for v in (-0.70, 0.70):
                with b.push(u, v, R):
                    b.frame("s_red", disc(R, 24), disc(R - 0.06, 24), -0.03, 0.03)
                    b.frame("dark", disc(R + 0.02, 24), disc(R - 0.01, 24), -0.035, 0.035)
                    for k in range(5):
                        a = math.pi * k / 5
                        b.bar("s_red", (-(R - 0.04) * math.cos(a), 0, -(R - 0.04) * math.sin(a)), ((R - 0.04) * math.cos(a), 0, (R - 0.04) * math.sin(a)), 0.035)
                    b.ball("gilt", 0, 0.03, 0, 0.07, 1, 8)
        side = [(-2.55, 0.30), (-1.55, 0.02), (-0.45, 0.0), (-0.25, 0.40), (-0.42, 0.46), (-0.72, 0.18), (-1.30, 0.18), (-1.62, 0.55), (-2.45, 0.95), (-2.70, 0.90)]
        b.extrude("lack", side, -0.58, 0.58, 0, 0.72)
        for v in (-0.60, 0.60):
            for p, q in zip(side[7:] + side[:1], side[8:] + side[:2]):
                b.bar("gilt", (p[0], v, p[1] + 0.72), (q[0], v, q[1] + 0.72), 0.022)
        b.box("s_wine", -2.25, -1.45, -0.50, 0.50, 1.10, 1.24)
        b.extrude("s_wine", [(-2.50, 1.20), (-2.28, 1.20), (-2.42, 1.78), (-2.62, 1.72)], -0.50, 0.50)
        for k in range(6):                                                        # the hood folded back
            a = math.radians(98 + 15 * k)
            for v in (-0.54, 0.54):
                b.bar("tails", (-2.35, v, 1.45), (-2.35 + 0.72 * math.cos(a), v, 1.45 + 0.72 * math.sin(a)), 0.07)
            b.bar("tails", (-2.35 + 0.72 * math.cos(a), -0.54, 1.45 + 0.72 * math.sin(a)), (-2.35 + 0.72 * math.cos(a), 0.54, 1.45 + 0.72 * math.sin(a)), 0.07)
        b.box("lack", -0.42, 0.42, -0.44, 0.44, 0.95, 1.32)
        b.box("s_wine", -0.40, 0.25, -0.42, 0.42, 1.32, 1.42)
        for v in (-0.52, 0.52):
            b.box("gilt", 0.20, 0.34, v - 0.07, v + 0.07, 1.10, 1.36)
            b.box("globe", 0.215, 0.325, v - 0.055, v + 0.055, 1.14, 1.32)
        for v in (-0.30, 0.30):
            b.bar("dark", (0.42, v * 0.4, 1.70), (3.0, v * 1.4, 1.62), 0.016)
        b.bar("bent", (0.38, -0.20, 1.75), (1.35, -0.30, 2.95), 0.020)            # the whip
    a = math.radians(turn)
    spot = lambda u, v: (x + u * math.cos(a) + v * math.sin(a), y - (v * math.cos(a) - u * math.sin(a)))
    p, q = spot(-0.12, 0.0)
    gentleman(b, p, q, turn + 90, r, "rein2", "suit", "bowler", z=1.02, sits=True)
    for v in (-0.24, 0.26):
        p, q = spot(-1.95, v)
        if v > 0:
            lady(b, p, q, turn + 90, r, "fan", "g_sky", z=0.62, day=True)
        else:
            gentleman(b, p, q, turn + 90, r, "", "tails", "top", z=0.84, sits=True)
    return [Vector((*spot(0.27, 0.6), 1.23))]


def buffet(b, mats, r, x, y, time):
    """Counter with a striped roof: cakes under glass, a coffee machine, the menu on a slate."""
    turn = look_at_viewer(x, y) + 6
    with b.push(x, -y, 0, turn):
        b.box("s_white", -1.9, 1.9, -0.30, 0.35, 0, 0.98)
        for k in range(6):
            u = -1.58 + 0.632 * k
            b.box("gilt", u - 0.25, u + 0.25, 0.35, 0.362, 0.18, 0.82)
            b.box("s_white", u - 0.225, u + 0.225, 0.362, 0.368, 0.205, 0.795)
        b.box("marble", -2.0, 2.0, -0.36, 0.42, 0.98, 1.04)
        for u in (-1.85, 1.85):
            b.cyl("s_white", u, -0.9, 0, 2.95, 0.045, n=10)
            b.cyl("s_white", u, 0.35, 1.0, 2.55, 0.035, n=10)
        n = 14
        for k in range(n):
            u0, u1 = -2.1 + 4.2 * k / n, -2.1 + 4.2 * (k + 1) / n
            m = "s_red" if k % 2 else "s_white"
            b._add(m, [(u0, -1.0, 3.0), (u1, -1.0, 3.0), (u1, 0.75, 2.52), (u0, 0.75, 2.52)], [(0, 1, 2, 3), (3, 2, 1, 0)])
            b._add(m, [(u0, 0.75, 2.52), (u1, 0.75, 2.52), (u1, 0.77, 2.38), ((u0 + u1) / 2, 0.77, 2.27), (u0, 0.77, 2.38)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])
        for u, w in ((-1.25, 0.21), (-0.62, 0.17)):                               # cakes on stands
            b.cyl("silver", u, 0.02, 1.04, 1.20, 0.07, 0.03, 10)
            b.cyl("silver", u, 0.02, 1.20, 1.22, w + 0.05, n=20)
            b.cyl("torte", u, 0.02, 1.22, 1.36, w, n=22, a0=30, a1=330)
            b.ball("s_white", u, 0.02, 1.37, 0.035, 0.7, 7)
        b.box("brass", 0.20, 0.72, -0.18, 0.16, 1.04, 1.50)                       # coffee machine
        b.ball("brass", 0.46, 0.0, 1.50, 0.20, 0.8, 14, True)
        b.ball("gilt", 0.46, 0.0, 1.69, 0.045, 1.3, 8)
        b.cyl("dark", 0.46, 0.17, 1.22, 1.26, 0.05, n=8)
        for k in range(4):
            cup(b, 0.95 + 0.15 * k, 0.08, 1.052)
        for k in range(3):
            cup(b, 1.02 + 0.15 * k, 0.05, 1.125)
        b.box("dark", 2.28, 2.92, 0.30, 0.34, 0.25, 1.32)                          # slate
        b.box("wood2", 2.22, 2.98, 0.28, 0.325, 0.19, 1.38)
        b.bar("wood2", (2.30, 0.28, 1.3), (2.30, -0.12, 0.0), 0.035)
        b.bar("wood2", (2.90, 0.28, 1.3), (2.90, -0.12, 0.0), 0.035)
        for i, (t, s) in enumerate((("Heute:", 0.150), ("Beuschl", 0.158), ("Schnitzi", 0.158), ("Sachertorte", 0.118))):
            text(b, mats, t, s, 2.60, 0.345, 1.11 - 0.235 * i, "chalk" if i else "chalk2")
        gentleman_at = b.m @ Vector((-0.1, 0.62, 0))
    gentleman(b, gentleman_at.x, gentleman_at.y, turn - 8, r, "crossed", "suit")


def signpost(b, mats, x, y):
    with b.push(x, -y, 0, look_at_viewer(x, y)):
        for u in (-0.92, 0.92):
            b.cyl("iron", u, 0, 0, 1.55, 0.035, n=8)
            b.ball("gilt", u, 0, 1.59, 0.055, 1, 8)
        b.box("gilt", -1.00, 1.00, -0.02, 0.025, 0.82, 1.48)
        b.box("s_green", -0.965, 0.965, 0.02, 0.035, 0.855, 1.445)
        text(b, mats, "GLORIETTE", 0.245, 0, 0.040, 1.175)
        text(b, mats, "Schönbrunn · Wien", 0.155, 0, 0.040, 0.945)


def life(b, mats, time):
    r = random.Random({"day": 6, "evening": 21, "night": 34}[time])
    lit = time != "day"
    posts = []
    for px, y in ((-215, 11.6), (512, 14.3), (1380, 14.3), (2140, 11.6)):
        posts += lamp_post(b, at(px, y), y, 4.4)
    posts2 = []
    for px, y in ((372, 27.0), (1548, 27.0), (474, 40.0), (1446, 40.0), (700, 51.0), (1220, 51.0)):
        posts2 += lamp_post(b, at(px, y), y, 4.2)
    for px, y in CAFE:
        cafe_table(b, r, at(px, y), y, time, time != "night")
    buffet(b, mats, r, at(-20, 17.0), 17.0, time)
    gentleman(b, at(262, 12.6), 12.6, look_at_viewer(at(262, 12.6), 12.6) - 42, r, "tray", "suit")
    stage = orchestra(b, r, time)
    coach = fiaker(b, r, at(*COACH), COACH[1], -14, lit)
    signpost(b, mats, at(640, 13.2), 13.2)
    bench(b, at(2260, 12.4), 12.4, look_at_viewer(at(2260, 12.4), 12.4))
    # on the water
    wr = random.Random(3)
    for x, y, n in ((-7.2, 24.5, 15), (7.8, 27.0, 14), (-3.0, 36.0, 10), (9.5, 33.0, 8)):
        lily(b, wr, x, y, n)
    for x, y, t, drake in ((-1.8, 20.4, 20, True), (-0.9, 21.0, 200, False), (3.6, 20.9, 160, True), (5.0, 24.5, 30, False), (-5.0, 29.0, 190, True)):
        duck(b, x, y, t, drake, 1.7)
    for k in range(5):
        duck(b, 1.0 + 0.55 * k, 19.3 + 0.06 * k, 184, False, 0.85 if k else 1.7)
    candles = []
    if time == "night":                                                           # lights set afloat
        for _ in range(34):
            t, q = wr.uniform(0, 6.283), math.sqrt(wr.uniform(0.02, 0.86))
            x, y = POND[0] + q * POND[2] * math.cos(t), POND[1] + q * POND[3] * math.sin(t)
            b.cyl("lily", x, -y, -0.06, 0.0, 0.17, 0.20, 10)
            b.cyl("candle", x, -y, 0.0, 0.20, 0.10, 0.11, 9)
            candles.append(Vector((x, y, 0.12)))
    # people
    if time == "day":
        for px, y, t, does, g in ((772, 13.0, 32, "parasol", "g_sky"), (1142, 13.3, -36, "parasol", "g_cream")):
            lady(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, does, g, day=True)
        gentleman(b, at(826, 13.1), 13.1, 20, r, "", "suit", "top")
        lady(b, at(1268, 12.9), 12.9, 66, r, "leash", "g_wine", day=True)
        for px, y, t, does, child in ((956, 14.1, 168, "point", True), (1002, 14.0, 190, "", True), (1046, 13.9, 176, "photo", False), (690, 14.0, 150, "photo", False), (1888, 11.8, 10, None, False), (1960, 11.9, -20, None, False), (2040, 12.2, -30, "ice", True)):
            visitor(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, does, child)
    else:
        for px, y, t in (((742, 13.2, 64), (900, 14.0, -40), (1060, 13.3, 118), (1214, 13.9, 10)) if time == "evening" else ((778, 13.0, 40), (868, 14.5, -70), (956, 13.2, 104), (1078, 14.2, -20), (1196, 13.1, 74), (1300, 14.4, 150))):
            couple(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, time == "night")
        for i, (px, y, t) in enumerate(((1890, 11.7, 20), (1968, 11.9, -24), (2052, 12.1, -36))):
            if i != 1:
                lady(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, "fan", (("g_mint", "g_wine"), ("g_gold", "g_lilac"))[time == "night"][i // 2], mask=time == "night")
            else:
                gentleman(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, "crossed", hat="top", mask=time == "night")
    x = {"day": 1206, "evening": 1010, "night": 632}[time]
    dachshund(b, at(x, 12.3), 12.3, 172)
    far = random.Random(9)
    for i in range({"day": 46, "evening": 40, "night": 46}[time]):                # round the pond, on the steps, in the arcade
        k = far.random()
        if k < 0.50:
            s = far.choice((-1, 1))
            y = far.uniform(44, 52)
            x = far.uniform(-26, 26)
        elif k < 0.75:
            y, x = far.uniform(68.5, 70.0), far.choice((-1, 1)) * far.uniform(16, 42)
        else:
            s = far.choice((-1, 1))
            y = far.uniform(24, 44)
            x = s * far.uniform(17.5, 22)
        z = RISE + LOW if y > 68.3 else 0.0
        t = look_at_viewer(x, y) + far.uniform(-180, 180)
        if time == "day":
            visitor(b, x, y, t, r, None, r.random() < 0.15, z)
        elif far.random() < 0.5:
            lady(b, x, y, t, r, "fan", mask=time == "night", z=z)
        else:
            gentleman(b, x, y, t, r, "crossed", mask=time == "night", z=z)
    giraffe(b, -35.6, 44.0, -8, 1.22)
    return posts, posts2, stage, coach, candles


def dachshund(b, x, y, turn):
    with b.push(x, -y, 0, turn):
        chain(b, "dackel", [(-0.34, 0, 0.24, 0.085), (0.0, 0, 0.23, 0.080), (0.26, 0, 0.25, 0.095)], 12)
        chain(b, "dackel", [(0.30, 0, 0.30, 0.070), (0.40, 0, 0.42, 0.055)], 10)
        b.ball("dackel", 0.43, 0, 0.45, 0.075, 0.95, 12)
        tube(b, "dackel", (0.46, 0, 0.44), (0.62, 0, 0.40), 0.050, 0.026, 9)
        b.ball("dark", 0.63, 0, 0.405, 0.020, 1, 7)
        for q in (-1, 1):
            b.ball("dackel2", 0.395, q * 0.075, 0.40, 0.048, 1.7, 9)
            b.ball("dark", 0.485, q * 0.045, 0.475, 0.012, 1, 6)
            for u in (-0.32, 0.24):
                tube(b, "dackel", (u, q * 0.055, 0.20), (u + 0.02, q * 0.06, 0.02), 0.036, 0.026, 8)
                b.ball("dackel2", u + 0.035, q * 0.06, 0.02, 0.030, 0.7, 7)
        chain(b, "dackel", [(-0.40, 0, 0.27, 0.030), (-0.56, 0, 0.36, 0.018), (-0.64, 0, 0.46, 0.008)], 7)
        b.cyl("s_red", 0.345, 0, 0.325, 0.355, 0.072, n=12)


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def gravel(N, L, geo, col):
    """Fine stones, raked, darker where many feet have passed."""
    v = N.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 95.0
    L.new(geo.outputs["Position"], v.inputs["Vector"])
    sep = N.new("ShaderNodeSeparateColor")
    L.new(v.outputs["Color"], sep.inputs[0])
    f = ramp_node(N, L, sep.outputs[0], [(0.0, (0.74, 0.73, 0.72)), (0.5, (1.0, 1.0, 1.0)), (1.0, (1.20, 1.18, 1.15))])
    m = N.new("ShaderNodeMixRGB")
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, m.inputs[1])
    L.new(f, m.inputs[2])
    return m.outputs[0]


def spots(N, L, geo, col):
    """Coat of a giraffe."""
    v = N.new("ShaderNodeTexVoronoi")
    v.feature = "DISTANCE_TO_EDGE"
    v.inputs["Scale"].default_value = 2.5
    L.new(geo.outputs["Position"], v.inputs["Vector"])
    f = ramp_node(N, L, v.outputs["Distance"], [(0.045, (1, 1, 1)), (0.085, (0, 0, 0))])
    m = N.new("ShaderNodeMixRGB")
    L.new(f, m.inputs[0])
    m.inputs[1].default_value = (0.42, 0.17, 0.05, 1)
    L.new(col, m.inputs[2])
    return m.outputs[0]


def rippled(m, strength):
    """Small waves on the pond."""
    N, L = m.node_tree.nodes, m.node_tree.links
    geo, mp, n, bump = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump")
    mp.inputs["Scale"].default_value = (0.55, 1.5, 1.0)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.6, 3.0
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    L.new(n.outputs["Fac"], bump.inputs["Height"])
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = strength, 0.05
    L.new(bump.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])


def materials(time):
    lit, night = time != "day", time == "night"
    air = {"day": ((0.70, 0.82, 0.94), 1300), "evening": ((0.86, 0.56, 0.46), 1000), "night": ((0.050, 0.070, 0.180), 900)}[time]
    M = Materials(*air)
    make = M.make
    make("gravel", (0.60, 0.51, 0.39), rough=0.95, vary=0.07, scale=0.9, extra=both(gravel, patches(3.4, (0.86, 0.85, 0.84), (1.10, 1.09, 1.07), 5.0), patches(0.55, (0.93, 0.93, 0.92), (1.05, 1.05, 1.05), 4.0, (0.35, 1.6, 1.0))))
    make("lawn", (0.110, 0.235, 0.050), vary=0.25, scale=2.2, extra=patches(3.0, (0.80, 0.84, 0.80), (1.18, 1.14, 1.05), 5.0))
    make("kerb", (0.58, 0.55, 0.50), vary=0.10, scale=1.5)
    make("plaster", (0.760, 0.590, 0.290), vary=0.06, scale=0.16, streaks=0.10, extra=patches(8.0, (0.92, 0.91, 0.90), (1.06, 1.05, 1.03), 5.0, (1, 1, 0.5)))
    make("plaster2", (0.700, 0.540, 0.290), vary=0.06, scale=0.16, streaks=0.08)
    make("stone", (0.730, 0.680, 0.580), vary=0.07, scale=0.4, streaks=0.12)
    make("stone2", (0.560, 0.510, 0.430), vary=0.09, scale=0.4, streaks=0.16)
    make("relief", (0.660, 0.610, 0.520), vary=0.10, scale=0.8, streaks=0.18)
    make("bronze", (0.155, 0.150, 0.120), rough=0.45, vary=0.20, scale=1.5, extra=patches(0.8, (0.8, 0.9, 0.85), (1.3, 1.6, 1.5), 4.0))
    make("globe2", (0.200, 0.215, 0.180), rough=0.4, vary=0.20, scale=1.5)
    make("marble", (0.800, 0.790, 0.770), rough=0.3, vary=0.05, scale=3.0)
    make("glass", (0.090, 0.125, 0.165), rough=0.10, vary=0.25)
    make("warm", (0.9, 0.7, 0.4), emit=(1.0, 0.62, 0.26), power=0.85 if night else 1.0)
    make("bars", (0.640, 0.600, 0.520), vary=0.04)
    make("pool", (0.030, 0.085, 0.075) if not night else (0.010, 0.025, 0.045), rough=0.03, vary=0.15, scale=0.6)
    rippled(M["pool"], 0.22)
    make("lily", (0.080, 0.230, 0.060), rough=0.5, vary=0.25, scale=5.0)
    make("hedge", (0.055, 0.150, 0.038), vary=0.38, scale=2.0)
    make("core", (0.016, 0.040, 0.014), vary=0.2)
    make("tub", (0.180, 0.300, 0.190), vary=0.08, scale=3.0)
    make("bark", (0.170, 0.125, 0.090), vary=0.25, scale=3.0)
    make("stalk", (0.085, 0.215, 0.055), vary=0.28, scale=6.0)
    for n, c in (("leaf1", (0.085, 0.210, 0.045)), ("leaf2", (0.060, 0.165, 0.045)), ("leaf3", (0.140, 0.260, 0.060)), ("leafy", (0.16, 0.34, 0.06))):
        make(n, c, vary=0.32, scale=0.6)
    for n, c in (("red", (0.780, 0.025, 0.030)), ("yellow", (0.950, 0.680, 0.040)), ("white", (0.900, 0.880, 0.840)), ("pink", (0.900, 0.330, 0.470)), ("violet", (0.300, 0.080, 0.420))):
        make("f_" + n, c, rough=0.6, vary=0.10, scale=8.0)
    for n, c in (("grey", (0.44, 0.43, 0.41)), ("green", (0.015, 0.170, 0.085)), ("brown", (0.300, 0.200, 0.115)), ("breast", (0.200, 0.085, 0.045))):
        make("d_" + n, c, rough=0.6, vary=0.14, scale=14.0)
    make("beak", (0.850, 0.560, 0.060), rough=0.5)
    make("giraffe", (0.820, 0.640, 0.380), vary=0.05, extra=spots)
    make("g_mane", (0.240, 0.110, 0.045), vary=0.1)
    make("g_nose", (0.620, 0.480, 0.330), vary=0.08)
    make("h_white", (0.800, 0.785, 0.750), rough=0.6, vary=0.06, scale=2.0)
    make("h_grey", (0.660, 0.650, 0.630), rough=0.6, vary=0.12, scale=3.0)
    make("h_mane", (0.740, 0.720, 0.680), vary=0.10, scale=6.0)
    make("dackel", (0.190, 0.070, 0.025), rough=0.5, vary=0.12, scale=8.0)
    make("dackel2", (0.330, 0.140, 0.050), rough=0.5, vary=0.12, scale=8.0)
    make("lack", (0.035, 0.050, 0.035), rough=0.18, vary=0.05)
    make("iron", (0.040, 0.065, 0.050), rough=0.5, vary=0.1)
    make("dark", (0.030, 0.030, 0.034), rough=0.45, vary=0.1)
    make("black", (0.020, 0.020, 0.024), rough=0.5)
    make("gilt", (0.860, 0.600, 0.160), rough=0.26, vary=0.05, emit=(1.0, 0.68, 0.25) if lit else None, power=0.15)
    make("globe", (0.94, 0.92, 0.86), rough=0.3, vary=0.02, emit=(1.0, 0.76, 0.42) if lit else None, power=5.0)
    make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.78, 0.46), power=8.0)
    make("candle", (0.95, 0.75, 0.5), emit=(1.0, 0.58, 0.22), power=4.5)
    make("brass", (0.700, 0.450, 0.140), rough=0.24, vary=0.08)
    make("silver", (0.72, 0.73, 0.76), rough=0.22, vary=0.05)
    make("steel", (0.55, 0.57, 0.60), rough=0.4, vary=0.08)
    make("bent", (0.200, 0.085, 0.035), rough=0.35, vary=0.15, scale=4.0)
    make("wood2", (0.300, 0.165, 0.080), vary=0.2, scale=4.0)
    make("wood3", (0.160, 0.260, 0.150), vary=0.1, scale=4.0)
    make("wood4", (0.720, 0.470, 0.220), rough=0.4, vary=0.15, scale=5.0)
    make("fiddle", (0.420, 0.140, 0.035), rough=0.25, vary=0.15, scale=6.0)
    make("torte", (0.080, 0.030, 0.014), rough=0.18, vary=0.05)
    make("coffee", (0.340, 0.190, 0.095), rough=0.3, vary=0.05)
    make("letters", (0.95, 0.90, 0.70), rough=0.5, vary=0.0, emit=(0.95, 0.88, 0.66) if lit else None, power=0.5)
    make("letters_dark", (0.170, 0.130, 0.085), rough=0.5, vary=0.0)
    make("chalk", (0.90, 0.90, 0.88), vary=0.06, emit=(0.9, 0.9, 0.88) if lit else None, power=0.35)
    make("chalk2", (0.95, 0.78, 0.35), vary=0.06, emit=(0.95, 0.78, 0.35) if lit else None, power=0.35)
    make("straw", (0.80, 0.62, 0.32), vary=0.1)
    make("felt", (0.62, 0.45, 0.22), vary=0.1)
    make("pearl", (0.90, 0.88, 0.84), rough=0.2, vary=0.02)
    make("gloves", (0.86, 0.84, 0.80), vary=0.04)
    make("wig", (0.800, 0.790, 0.770), vary=0.10, scale=14.0)
    make("tails", (0.022, 0.022, 0.028), rough=0.6, vary=0.1)
    make("tails2", (0.030, 0.030, 0.038), rough=0.6, vary=0.1)
    make("suit", (0.055, 0.060, 0.075), rough=0.7, vary=0.1)
    make("breeches", (0.720, 0.660, 0.520), vary=0.06, scale=3.0)
    for n, c in (("c_red", (0.560, 0.035, 0.045)), ("c_blue", (0.050, 0.110, 0.380)), ("c_gold", (0.620, 0.400, 0.120)), ("g_rose", (0.850, 0.360, 0.440)), ("g_sky", (0.300, 0.540, 0.800)), ("g_cream", (0.860, 0.790, 0.640)), ("g_mint", (0.360, 0.680, 0.540)),
                 ("g_gold", (0.840, 0.580, 0.160)), ("g_wine", (0.440, 0.030, 0.090)), ("g_lilac", (0.560, 0.400, 0.760)), ("g_night", (0.060, 0.080, 0.300))):
        make(n, c, rough=0.42, vary=0.08, scale=3.0)
    for n, c in (("skin1", (0.660, 0.430, 0.310)), ("skin5", (0.740, 0.510, 0.390)), ("skin2", (0.500, 0.295, 0.190)), ("skin3", (0.270, 0.145, 0.090)), ("skin4", (0.13, 0.068, 0.043)), ("hair1", (0.032, 0.022, 0.018)), ("hair2", (0.140, 0.070, 0.032)),
                 ("hair3", (0.420, 0.250, 0.110)), ("hair4", (0.560, 0.550, 0.530)), ("hair5", (0.330, 0.120, 0.045)), ("denim", (0.110, 0.180, 0.320)), ("khaki", (0.430, 0.340, 0.220)), ("s_red", (0.700, 0.050, 0.045)), ("s_blue", (0.05, 0.25, 0.70)),
                 ("s_white", (0.86, 0.85, 0.82)), ("s_cream", (0.84, 0.76, 0.60)), ("s_yellow", (0.92, 0.62, 0.05)), ("s_teal", (0.03, 0.42, 0.42)), ("s_pink", (0.88, 0.30, 0.42)), ("s_green", (0.030, 0.160, 0.085)), ("s_navy", (0.035, 0.065, 0.20)),
                 ("s_wine", (0.340, 0.025, 0.050)), ("s_black", (0.030, 0.030, 0.036)), ("s_palms", (0.05, 0.42, 0.52)), ("gold2", (0.80, 0.50, 0.12))):
        make(n, c, rough=0.75, vary=0.08, scale=3.0)
    return M


def lights(time, posts, posts2, stage, coach, wings, candles):
    gold = (1.0, 0.70, 0.40)
    if time == "day":
        heaven((0.84, 0.92, 1.0), (0.32, 0.56, 1.0), 0.66)
        light("sun", "SUN", (0, 0, 50), 4.3, (1.0, 0.93, 0.80), aim=(0.56, 0.62, 49.36)).data.angle = math.radians(0.6)
        for p in stage:                                                           # the players sit in the shade of their roof
            light("fill", "SPOT", (p.x * 0.72, p.y - 5.0, 3.4), 420, (1.0, 0.96, 0.90), 1.0, (p.x, p.y, 1.3), 52).visible_glossy = False
        return
    if time == "evening":                                                         # low from the right, straight onto the columns
        heaven((1.0, 0.58, 0.40), (0.38, 0.34, 0.66), 0.56)
        light("sun", "SUN", (0, 0, 50), 3.9, (1.0, 0.55, 0.26), aim=(-0.72, 0.68, 49.76)).data.angle = math.radians(1.4)
        k, wall = 0.40, 0.16
    else:
        heaven((0.150, 0.155, 0.300), (0.040, 0.060, 0.190), 0.62)
        light("moon", "SUN", (0, 0, 50), 0.40, (0.58, 0.70, 1.0), aim=(0.42, 0.62, 49.34)).data.angle = math.radians(2)
        k, wall = 1.0, 1.0
    y0 = FRONT - 4.6 - 4.4
    for u in range(-42, 43, 12):                                                  # lamps in the lawn before the building
        light("front", "SPOT", (u, y0, RISE + 0.3), wall * (3000 if abs(u) < 18 else 8000), (1.0, 0.78, 0.50), 1.2, (u * 0.99, FRONT + 1, RISE + 7.5), 92).visible_glossy = False
    for u in (-9, 0, 9):
        light("high", "SPOT", (u, y0 - 2, RISE + 0.4), wall * 11000, (1.0, 0.82, 0.58), 1.2, (u * 0.6, FRONT, RISE + 21), 50).visible_glossy = False
    for p in wings:
        light("wing", "POINT", (p.x, p.y - 0.5, p.z - 0.9), (0.45 if time == "evening" else 1.0) * 430, (1.0, 0.68, 0.36), 0.4).visible_glossy = False
    for p in posts:
        light("post", "POINT", (p.x, p.y - 0.22, p.z - 0.1), k * 95, gold, 0.16)
    for p in posts2:
        light("post2", "POINT", (p.x, p.y - 0.3, p.z - 0.1), k * 210, gold, 0.25).visible_glossy = False
    for p in stage:
        light("stage", "POINT", p, k * 230, (1.0, 0.80, 0.54), 0.5).visible_glossy = False
        light("stage2", "SPOT", (p.x * 0.72, p.y - 5.0, 4.4), k * 520, (1.0, 0.82, 0.60), 0.6, (p.x, p.y, 1.2), 60).visible_glossy = False
    for p in coach:
        light("coach", "POINT", (p.x, p.y - 0.3, p.z), k * 30, gold, 0.1).visible_glossy = False
    for p in candles[::3]:
        light("candle", "POINT", (p.x, p.y, p.z + 0.35), 9, (1.0, 0.52, 0.20), 0.1).visible_glossy = False
    light("cafe", "POINT", (at(110, 12), 11.0, 3.6), k * 260, (1.0, 0.80, 0.56), 0.8).visible_glossy = False
    light("buffet", "POINT", (at(-20, 17), 15.9, 2.3), k * 120, (1.0, 0.80, 0.56), 0.4).visible_glossy = False
    light("floor", "SPOT", (0, 7.5, 9.5), k * 900, (1.0, 0.84, 0.64), 1.6, (0, 13.4, 0), 105).visible_glossy = False    # the dancers
    light("square", "SPOT", (0, 1.0, 11.5), {"evening": 1000, "night": 760}[time], (1.0, 0.86, 0.70), 2.2, (0, 8.5, 0), 112).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    lit = time != "day"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    b = Builder()
    n = 96                                                                        # gravel all round the pond
    ring = [oval(2 * math.pi * i / n, 0.5) for i in range(n)]
    far = [(x * 30, POND[1] + (y - POND[1]) * (1.4 if y < POND[1] else 30)) for x, y in ring]
    b._add("gravel", [(x, -y, 0) for x, y in ring] + [(x, -y, 0) for x, y in far], [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)])
    b._add("gravel", [(-440, -10.86, -0.004), (440, -10.86, -0.004), (440, -0.8, -0.004), (-440, -0.8, -0.004)], [(3, 2, 1, 0)])
    pond(b)
    bank(b, mats)
    wings = gloriette(b, mats, lit)
    low = hedges(b, mats)
    topiary(b, mats)
    posts, posts2, stage, coach, candles = life(b, mats, time)
    if lit:
        w = [(p.x, -p.y, p.z + 0.45) for p in posts]
        string_lights(b, [w[1], w[2]], True, 0.50, 0.9)
        string_lights(b, [w[3], w[4]], True, 0.50, 1.1)
        string_lights(b, [w[5], (at(1716, 14.6), -14.6, 4.35)], True, 0.50, 0.4)
    b.finish(mats, "b_")
    woods(b, mats)
    b.finish(mats, "w_")
    beds(b, mats, low)
    b.finish(mats, "g_")
    lights(time, posts, posts2, stage, coach, wings, candles)
    name = "wien_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" + opt.get("--tag", "") if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.12, "night": 0.60}[time])
    if "--part" not in opt:
        edge = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda p, near, low_: [round(v) for v in canvas(p)] + [round(max(low_, near / p.y))]
        lamps = [dot(p, 560, 12.0) for p in posts] + [dot(p, 620, 7.0) for p in posts2] + [dot(p, 420, 9.0) for p in wings] if lit else []
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": lamps, "candles": [dot(p, 200, 5.0) for p in candles], "edge": edge}, f)


if __name__ == "__main__":
    main()
