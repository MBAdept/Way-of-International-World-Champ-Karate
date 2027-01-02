"""Backdrop for the matches in Kolkata: the square before the Kalighat temple. The
temple of 1809 in the manner of Bengali cottages, one curved silver roof upon the
other, bright bands along the eaves, tiles in diamonds, three gilded spires; beside
it the open hall with its pillars and a smaller shrine of brick. On the square stalls
with marigolds and hibiscus, with sweets, with tea in clay cups, a painter who
hangs out his sheets, drummers with plumed dhaks, a yellow taxi, a rickshaw and a cow
that has the right of way. Three moods: morning, the hour of the lamps, the festival
night. Drawn together for the game, not true to scale; nothing of the inside is shown.

    /opt/bl/bin/python tools/stages/kolkata.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N] [--bengali FONT.ttf]

Writes build/stages/kolkata_<time>.png (transparent where the sky is) and
kolkata_<time>_points.json (lamps, chains of lights, pots that steam, lower edge of
the sky). paint.py adds the sky and the brushwork. With a font that knows Bengali (Noto
Sans Bengali, for instance) the signs carry both scripts, without it only the Latin one.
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
from copacabana import coco_palm, dog, math_node, ramp_node  # noqa: E402
from dojo import put  # noqa: E402
from istanbul import lamp_post, text, tree  # noqa: E402
from madagaskar import both, look_at_viewer, patches, tube, zebu  # noqa: E402
from memphis import canvas, heaven, string_lights  # noqa: E402
from sakkara import arms, head  # noqa: E402
from sevilla import REPO, at, light, render  # noqa: E402
from sydney import sky_edge, visitor  # noqa: E402

T = (0.0, 34.0)                                     # the temple: middle of its front, distance
BASE = 1.5                                          # its floor above the square
BENGALI = None                                      # font with Bengali letters, if there is one

sakkara.HANDS.update({"namaste": ((0.030, 0.26, 1.24), (-0.030, 0.26, 1.24)), "basket": ((0.15, 0.34, 1.05), (-0.15, 0.34, 1.05)), "pour": ((0.24, 0.34, 1.46), (-0.18, 0.38, 1.02)),
                      "dhak": ((0.36, 0.38, 1.20), (-0.02, 0.42, 1.24)), "paint": ((0.10, 0.46, 1.00), (-0.22, 0.34, 0.98)), "load": ((0.20, 0.03, 1.80), (-0.25, 0.06, 0.84)),
                      "pull": ((0.26, 0.28, 0.98), (-0.26, 0.28, 0.98)), "give": ((0.16, 0.42, 1.12), (-0.25, 0.10, 0.90))})


# ---------------------------------------------------------------------------
# the temple; local frame: u right, v towards the viewer, z up
# ---------------------------------------------------------------------------
def eave(a, z, droop, s):
    """Height of a curved eave at s = -1..1."""
    return z - droop * abs(s) ** 2.2


class Chala:
    """Roof of a Bengali cottage: four bulging faces, eaves bent like a bow."""
    def __init__(self, a, d, z, droop, a2, d2, top):
        self.q = a, d, z, droop, a2, d2, top

    def at(self, side, s, t, out=0.0):
        a, d, z, droop, a2, d2, top = self.q
        f = 0.74 * t + 0.26 * math.sin(math.pi / 2 * t)
        g = 0.78 * t + 0.22 * (1 - math.cos(math.pi / 2 * t))
        w, e = a + (a2 - a) * g + out * 0.6, d + (d2 - d) * g + out * 0.6
        lo = eave(a, z, droop, s)
        h = lo + (top - lo) * f + out * 0.8
        return [(s * w, e, h), (w, -s * e, h), (-s * w, -e, h), (-w, s * e, h)][side]

    def build(self, b, mat, n=28, rows=14):
        for side in range(4):
            P = [self.at(side, -1 + 2 * i / n, k / rows) for k in range(rows + 1) for i in range(n + 1)]
            b._add(mat, P, [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for k in range(rows) for i in range(n)], True)
        for side in (0, 1, 3):                                                    # seams of the metal sheets, thick hips
            for i in range(0, 17):
                s = -1 + i / 8
                w = 0.075 if abs(s) < 1 else 0.30
                pts = [self.at(side, s, k / 12, 0.02) for k in range(13)]
                for p, q in zip(pts, pts[1:]):
                    b.bar(mat if abs(s) < 1 else "roof2", p, q, w)

    def bands(self, b, colours, deep=0.9):
        """Coloured mouldings below the eaves, one stepping back behind the other."""
        a, d, z, droop, *_ = self.q
        n, zz, out = 28, 0.06, 0.30
        for mat, h, back in colours:
            for side in (0, 1, 3):
                P = []
                for i in range(n + 1):
                    s = -1 + 2 * i / n
                    lo = eave(a, z, droop, s) + zz
                    w, e = a + out, d + out
                    for hh, inn in ((0, 0), (-h, 0), (-h, deep), (0, deep)):
                        W, E = w - inn, e - inn
                        P.append([(s * W, E, lo + hh), (W, -s * E, lo + hh), None, (-W, s * E, lo + hh)][side])
                F = []
                for i in range(n):
                    for k in range(4):
                        j = (k + 1) % 4
                        F.append((4 * i + k, 4 * i + j, 4 * i + 4 + j, 4 * i + 4 + k))
                b._add(mat, P, F)
            zz -= h
            out -= back


def cusped(w, h, lobes=7, n=6):
    """Arch with scalloped edge, foot in the middle at (0, 0): points from left to right."""
    r = w / 2
    out = [(-r, 0)]
    for k in range(lobes):
        for i in range(n):
            a = math.pi * (k + i / n) / lobes
            q = r * (0.90 + 0.10 * math.sin(math.pi * i / n)) if i else r * 0.90
            out.append((-q * math.cos(a), h - r + q * 1.02 * math.sin(a)))
    return out + [(r * 0.90, h - r), (r, h - r), (r, 0)]


def arch_bay(b, mat, u, w, h, aw, ah, v0, v1, z, trim=None):
    A = cusped(aw, ah)
    b.extrude(mat, [(-w / 2, 0)] + A + [(w / 2, 0), (w / 2, h), (-w / 2, h)], v0, v1, u, z)
    if trim:
        k = 1 + 0.34 / aw
        B = [(x * k, y * (1 + 0.17 / ah)) for x, y in A]
        for p, q, r, s in zip(A, A[1:], B[1:], B):
            b.extrude(trim, [p, q, r, s], v1 - 0.05, v1 + 0.10, u, z)


def rosette(b, mat, u, v, z, r, n=8):
    with b.push(u, v, z):
        b.extrude(mat, disc(r * 0.34, 8), 0, 0.05)
        for k in range(n):
            a = 2 * math.pi * k / n
            b.ball(mat, r * 0.66 * math.cos(a), 0.01, r * 0.66 * math.sin(a), r * 0.27, 1, 6)


def finial(b, u, v, z, s, flag_=False):
    """Gilded pots on top of each other, a spike, the tallest one with a pennant."""
    b.cyl("gold", u, v, z - 0.25 * s, z, 0.62 * s, 0.50 * s, 16)
    b.ball("gold", u, v, z + 0.34 * s, 0.46 * s, 0.85, 16)
    b.cyl("gold", u, v, z + 0.66 * s, z + 0.76 * s, 0.36 * s, 0.36 * s, 14)
    b.ball("gold", u, v, z + 0.98 * s, 0.30 * s, 0.85, 14)
    b.ball("gold", u, v, z + 1.36 * s, 0.19 * s, 0.9, 12)
    b.cyl("gold", u, v, z + 1.45 * s, z + 2.35 * s, 0.075 * s, 0.03 * s, 8)
    if flag_:
        b.bar("gold", (u, v, z + 2.2 * s), (u, v, z + 3.3 * s), 0.07)
        for q in (-1, 1):                                                         # three prongs
            pts = [(u + q * 0.30 * s * math.sin(math.pi / 2 * t), v, z + (2.62 + 0.60 * t ** 1.6) * s) for t in (0, 0.35, 0.7, 1.0)]
            for p, e in zip(pts, pts[1:]):
                b.bar("gold", p, e, 0.055)
        n = 9
        P = []
        for i in range(n + 1):
            t = i / n
            x, w = u + 0.06 + 1.75 * s * t, 0.12 * math.sin(t * 6.0) * t
            P += [(x, v + w, z + (2.45 + 0.03) * s - 0.18 * s * t), (x, v + w, z + (1.62 + 0.38 * t + 0.28 * t) * s)]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        b._add("s_red", P, F + [f[::-1] for f in F], True)


def garland(b, p, q, sag, r, mats, step=0.16, drops=0, size=0.085):
    """Threaded blossoms between two points, with tassels hanging from it."""
    p, q = Vector(p), Vector(q)
    n = max(2, int((q - p).length / step))
    for i in range(n + 1):
        t = i / n
        c = p.lerp(q, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        b.ball(mats[(i // 3) % len(mats)], *c, size * r.uniform(0.9, 1.15), 0.9, 6)
        if drops and i % drops == drops // 2:
            for k in range(1, 5):
                b.ball(mats[(k // 2) % len(mats)] if k < 4 else "f_red", c.x, c.y, c.z - k * size * 1.7, size * (0.95 if k < 4 else 1.25), 1, 6)


def temple(b, mats, r, lit):
    """Main building. Gives back the lamps in the porch and the chains of lights along the eaves."""
    lamps, lines = [], []
    A, D, Z = 9.9, 7.2, 8.9                                                       # half width, half depth, eaves in the middle
    with b.push(T[0], -T[1] - D, 0):
        b.box("red_stone", -12.6, 12.6, -D - 2, D + 2.6, 0, BASE - 0.28)
        b.box("marble", -12.8, 12.8, -D - 2, D + 2.8, BASE - 0.28, BASE)
        for k in range(8):                                                        # steps to the square
            b.box("marble" if k % 2 else "marble2", -6.6, 6.6, D + 2.6, D + 2.6 + 0.42 * (8 - k), BASE / 8 * k, BASE / 8 * (k + 1))
            b.box("s_red", -1.5, 1.5, D + 2.6, D + 2.61 + 0.42 * (8 - k), BASE / 8 * k, BASE / 8 * (k + 1) + 0.01)
            for q in (-1, 1):
                b.box("gold2", min(q * 1.5, q * 1.34), max(q * 1.5, q * 1.34), D + 2.6, D + 2.62 + 0.42 * (8 - k), BASE / 8 * k, BASE / 8 * (k + 1) + 0.015)
        for s in (-1, 1):                                                         # cheeks with lamp bowls
            b.box("red_stone", min(s * 6.6, s * 7.7), max(s * 6.6, s * 7.7), D + 2.6, D + 6.1, 0, BASE + 0.12)
            b.box("marble", min(s * 6.5, s * 7.8), max(s * 6.5, s * 7.8), D + 2.6, D + 6.2, BASE + 0.12, BASE + 0.26)
            b.balustrade("marble", min(s * 7.8, s * 12.7), max(s * 7.8, s * 12.7), D + 2.7, BASE, 1.0, 0.55, 0.28)
            for u in (7.15,):
                b.cyl("brass", s * u, D + 5.5, BASE + 0.26, BASE + 0.9, 0.34, 0.10, 14)
                b.cyl("brass", s * u, D + 5.5, BASE + 0.9, BASE + 1.18, 0.14, 0.44, 16)
                b.cyl("flame" if lit else "soot", s * u, D + 5.5, BASE + 1.10, BASE + 1.16, 0.36, n=14)
                if lit:
                    b.ball("flame", s * u, D + 5.5, BASE + 1.32, 0.20, 1.6, 10)
                    lamps.append(b.m @ Vector((s * u, -D - 5.5, BASE + 1.4)))
        # porch: three scalloped arches, pillars between them
        z1 = 5.6
        b.box("inner", -A, A, -D, D - 2.6, BASE, z1 + 2.6)
        for u in (-3.7, 0.0, 3.7):
            arch_bay(b, "cream", u, 3.7, z1 - BASE, 2.66, 3.62, D - 0.55, D, BASE, "maroon")
            b.box("door", u - 0.95, u + 0.95, D - 2.62, D - 2.52, BASE, BASE + 2.9)
            for q in (-0.48, 0.48):
                for k in range(4):
                    b.box("door2", u + q - 0.36, u + q + 0.36, D - 2.52, D - 2.47, BASE + 0.18 + 0.68 * k, BASE + 0.74 + 0.68 * k)
            b.box("brass", u - 1.12, u + 1.12, D - 2.62, D - 2.44, BASE + 2.9, BASE + 3.06)
            garland(b, (u - 1.1, D - 0.02, BASE + 3.02), (u + 1.1, D - 0.02, BASE + 3.02), 0.42, r, ("f_orange", "f_yellow"), 0.15, 5)
            b.bar("dark", (u, D - 1.3, z1), (u, D - 1.3, BASE + 2.95), 0.025)     # bells in the porch
            b.cyl("brass", u, D - 1.3, BASE + 2.62, BASE + 2.95, 0.23, 0.10, 14)
            b.ball("brass", u, D - 1.3, BASE + 2.60, 0.06, 1, 8)
            lamps.append(b.m @ Vector((u, -D + 1.5, BASE + 3.3)))
        for u in (-5.55, -1.85, 1.85, 5.55):                                      # pillars like bundles of reeds
            for q in (-0.22, 0.0, 0.22):
                b.cyl("cream", u + q, D + 0.10 - abs(q) * 0.5, BASE + 0.55, z1 - 0.35, 0.17, n=10)
            b.box("maroon", u - 0.46, u + 0.46, D - 0.2, D + 0.36, BASE, BASE + 0.42)
            b.box("cream", u - 0.42, u + 0.42, D - 0.2, D + 0.32, BASE + 0.42, BASE + 0.56)
            for z, m in ((BASE + 2.2, "maroon"), (z1 - 0.42, "gold")):
                b.box(m, u - 0.43, u + 0.43, D - 0.1, D + 0.33, z, z + 0.13)
        # wings with tiles in diamonds
        for s in (-1, 1):
            u0, u1 = sorted((s * 5.55, s * A))
            b.box("cream", u0, u1, -D, D - 0.05, BASE, z1)
            b.box("maroon", u0, u1, D - 0.1, D + 0.10, BASE, BASE + 0.5)
            b.box("tiles", u0 + (0.62 if s > 0 else 0.55), u1 - (0.55 if s > 0 else 0.62), D - 0.05, D + 0.03, BASE + 0.75, z1 - 0.35)
            m = (u0 + u1) / 2 + s * 0.02
            for w, h, mat, e in ((1.90, 3.00, "maroon", 0.09), (1.66, 2.86, "cream", 0.12), (1.36, 2.66, "shutter", 0.15)):
                b.extrude(mat, cusped(w, h), D - 0.05, D + e, m, BASE + 0.75)
            for k in range(9):
                b.box("shutter2", m - 0.56, m + 0.56, D + 0.15, D + 0.18, BASE + 0.95 + 0.20 * k, BASE + 1.07 + 0.20 * k)
            b.box("maroon", m - 0.03, m + 0.03, D + 0.15, D + 0.20, BASE + 0.78, BASE + 3.25)
            b.cyl("cream", s * (A - 0.05), D - 0.10, BASE, z1 + 1.2, 0.42, n=16)    # round corners
            for z in (BASE + 0.25, BASE + 2.3, z1 - 0.4):
                b.cyl("maroon", s * (A - 0.05), D - 0.10, z, z + 0.16, 0.48, n=16)
        # friezes, the upper one follows the bend of the eaves
        b.box("cream", -A - 0.12, A + 0.12, -D, D + 0.16, z1, z1 + 0.22)
        b.box("terracotta", -A, A, -D, D + 0.04, z1 + 0.22, z1 + 1.05)
        for k in range(23):
            rosette(b, "terracotta2", -A + 0.45 + (2 * A - 0.9) * k / 22, D + 0.04, z1 + 0.635, 0.34)
        b.box("gold", -A - 0.05, A + 0.05, D, D + 0.14, z1 + 1.05, z1 + 1.13)
        n = 24
        arc = [(A * s, eave(A, Z, 2.0, s) - z1 - 0.5) for s in [1 - 2 * i / n for i in range(n + 1)]]
        b.extrude("tiles2", [(-A, 0.75), (A, 0.75)] + arc, -D, D + 0.02, 0, z1)
        # lower roof, neck, upper roof
        low = Chala(A + 0.65, D + 0.65, Z, 2.0, 4.7, 3.4, Z + 4.5)
        low.build(b, "roof")
        low.bands(b, (("s_red", 0.17, 0.09), ("s_yellow", 0.14, 0.07), ("s_green", 0.14, 0.07), ("s_blue", 0.14, 0.07), ("s_white", 0.12, 0.0)))
        zn = Z + 4.35
        b.box("cream", -4.75, 4.75, -3.45, 3.45, zn, zn + 1.5)
        b.box("tiles", -4.5, 4.5, 3.45, 3.49, zn + 0.30, zn + 1.35)
        for u in (-3.15, -1.05, 1.05, 3.15):
            b.extrude("maroon", cusped(1.12, 1.16), 3.4, 3.54, u, zn + 0.20)
            b.extrude("warm" if lit else "shutter", cusped(0.84, 1.00), 3.4, 3.58, u, zn + 0.22)
        b.box("maroon", -4.9, 4.9, 3.4, 3.6, zn, zn + 0.20)
        up = Chala(6.05, 4.45, zn + 2.05, 1.25, 2.35, 0.25, zn + 5.05)
        b.extrude("tiles2", [(-4.75, 0.6), (4.75, 0.6)] + [(4.75 * s, eave(0, 1.95, 1.05, s)) for s in [1 - 2 * i / n for i in range(n + 1)]], -3.4, 3.47, 0, zn)
        up.build(b, "roof")
        up.bands(b, (("s_red", 0.14, 0.08), ("s_yellow", 0.11, 0.06), ("s_green", 0.11, 0.06), ("s_blue", 0.11, 0.0)), 0.7)
        zt = zn + 5.05
        b.box("roof2", -2.5, 2.5, -0.36, 0.36, zt - 0.12, zt + 0.12)
        for u, s in ((0.0, 0.72), (-1.85, 0.55), (1.85, 0.55)):
            finial(b, u, 0, zt + 0.22, s, u == 0.0)
        for ch, side_, k in ((low, 0, 74), (up, 0, 46)):                          # chains of lights along eaves and hips
            lines.append([b.m @ Vector((p[0], -p[1], p[2])) for p in [ch.at(side_, -1 + 2 * i / k, 0.0, 0.22) for i in range(k + 1)]])
            for s in (-1, 1):
                lines.append([b.m @ Vector((p[0], -p[1], p[2])) for p in [ch.at(0, s, i / 22, 0.20) for i in range(1, 23)]])
        # blossoms along the lowest band
        pts = [low.at(0, -1 + 2 * i / 14, 0.0) for i in range(15)]
        for p, q in zip(pts, pts[1:]):
            garland(b, (p[0], p[1] + 0.42, p[2] - 0.75), (q[0], q[1] + 0.42, q[2] - 0.75), 0.34, r, ("f_orange", "f_orange", "f_yellow"), 0.17, 0, 0.10)
    return lamps, lines


def hall(b, r, lit):
    """Open hall for the singers, left of the temple."""
    lamps = []
    x, y, L, Dp = -22.0, 33.5, 9.2, 5.0
    with b.push(x, -y - Dp, 0, 0):
        b.m = b.m @ Matrix.Diagonal((1.0, 1.0, 1.28, 1.0))
        b.box("red_stone", -L - 0.6, L + 0.6, -Dp, Dp + 0.5, 0, 0.9)
        b.box("marble", -L - 0.7, L + 0.7, -Dp, Dp + 0.6, 0.9, 1.05)
        for k in range(4):
            b.box("marble2", -2.4, 2.4, Dp + 0.5, Dp + 0.5 + 0.4 * (4 - k), 0.26 * k, 0.26 * (k + 1))
        n = 5
        w = 2 * L / n
        for k in range(n):
            u = -L + w * (k + 0.5)
            arch_bay(b, "rose", u, w, 3.9, w - 0.95, 3.25, Dp - 0.45, Dp, 1.05, "s_white")
            arch_bay(b, "rose", u, w, 3.9, w - 0.95, 3.25, -Dp, -Dp + 0.4, 1.05)
            lamps.append(b.m @ Vector((u, 0, 4.0)))
            b.cyl("globe", u, 0, 3.75, 4.05, 0.20, 0.26, 10)
            b.bar("dark", (u, 0, 4.05), (u, 0, 5.0), 0.03)
            garland(b, (u - 1.25, Dp + 0.02, 3.62), (u + 1.25, Dp + 0.02, 3.62), 0.35, r, ("f_yellow", "f_orange"), 0.17, 5)
        for k in range(n + 1):
            u = -L + w * k
            for q in (-0.2, 0.2):
                b.cyl("s_white", u + q, Dp + 0.12, 1.55, 3.75, 0.15, n=12)
            b.box("maroon", u - 0.42, u + 0.42, Dp - 0.1, Dp + 0.36, 1.05, 1.55)
            b.box("s_white", u - 0.42, u + 0.42, Dp - 0.1, Dp + 0.36, 3.75, 3.95)
        b.box("rose", -L - 0.2, L + 0.2, -Dp, Dp + 0.05, 4.95, 5.5)
        b.box("s_white", -L - 0.45, L + 0.45, -Dp, Dp + 0.35, 5.5, 5.72)
        for k in range(21):
            rosette(b, "s_white", -L + 0.3 + (2 * L - 0.6) * k / 20, Dp + 0.05, 5.22, 0.20, 6)
        m = 30                                                                    # parapet bent like the eaves
        arc = [(L * s, 1.45 - 0.75 * abs(s) ** 2.2) for s in [1 - 2 * i / m for i in range(m + 1)]]
        b.extrude("rose", [(-L, 0), (L, 0)] + arc, Dp - 0.5, Dp - 0.1, 0, 5.72)
        for p, q in zip(arc, arc[1:]):
            b.bar("maroon", (p[0], Dp - 0.25, 5.72 + p[1]), (q[0], Dp - 0.25, 5.72 + q[1]), 0.26)
        for s in (-1, 0, 1):
            finial(b, s * (L - 0.1), Dp - 0.3, 5.72 + (1.55 if s == 0 else 0.8), 0.42)
    return lamps


def brick_shrine(b, r, x, y, s):
    """Small shrine of red brick with the same double roof."""
    with b.push(x, -y, 0, look_at_viewer(x, y) * 0.3):
        b.box("red_stone", -3.6 * s, 3.6 * s, -3.6 * s, 3.9 * s, 0, 0.9)
        b.box("brick", -2.9 * s, 2.9 * s, -2.9 * s, 2.9 * s, 0.9, 5.0 * s)
        b.extrude("terracotta2", cusped(1.9 * s, 3.0 * s), 2.85 * s, 3.0 * s, 0, 0.9)
        b.extrude("inner", cusped(1.5 * s, 2.7 * s), 2.85 * s, 3.05 * s, 0, 0.9)
        for q in (-1, 1):
            for k in range(4):
                b.box("terracotta", q * 2.1 * s - 0.55 * s, q * 2.1 * s + 0.55 * s, 2.85 * s, 2.97 * s, (1.3 + 0.85 * k) * s, (1.95 + 0.85 * k) * s)
                rosette(b, "terracotta2", q * 2.1 * s, 2.97 * s, (1.62 + 0.85 * k) * s, 0.28 * s, 6)
        low = Chala(3.3 * s, 3.3 * s, 5.3 * s, 0.75 * s, 1.5 * s, 1.5 * s, 7.0 * s)
        low.build(b, "brick2", 18, 8)
        low.bands(b, (("terracotta", 0.22 * s, 0.08), ("cream", 0.14 * s, 0.05), ("terracotta", 0.18 * s, 0.0)), 0.6)
        b.box("brick", -1.45 * s, 1.45 * s, -1.45 * s, 1.45 * s, 6.8 * s, 7.9 * s)
        up = Chala(1.95 * s, 1.95 * s, 8.0 * s, 0.45 * s, 0.25 * s, 0.25 * s, 9.6 * s)
        up.build(b, "brick2", 14, 8)
        up.bands(b, (("terracotta", 0.16 * s, 0.06), ("cream", 0.12 * s, 0.0)), 0.5)
        finial(b, 0, 0, 9.7 * s, 0.62 * s)


def wall(b, r, x0, x1, y):
    """Boundary wall with painted fields and small bent copings."""
    n = round((x1 - x0) / 3.2)
    w = (x1 - x0) / n
    for k in range(n):
        u = x0 + w * (k + 0.5)
        b.box("rose", u - w / 2, u + w / 2, -y - 0.25, -y, 0, 2.5)
        b.box("maroon", u - w / 2, u + w / 2, -y, -y + 0.05, 0, 0.45)
        b.box("cream", u - w / 2 + 0.45, u + w / 2 - 0.45, -y, -y + 0.04, 0.75, 2.05)
        rosette(b, ("s_blue", "s_red", "s_green")[k % 3], u, -y + 0.04, 1.40, 0.46, 10)
        b.box("s_white", u - w / 2 - 0.22, u - w / 2 + 0.22, -y - 0.35, -y + 0.15, 0, 2.95)
        b.ball("gold", u - w / 2, -y - 0.1, 3.08, 0.17, 1.2, 10)
        arc = [((w / 2 - 0.2) * s, 0.42 - 0.34 * s * s) for s in [1 - i / 6 for i in range(13)]]
        b.extrude("maroon", [(-w / 2 + 0.2, 0), (w / 2 - 0.2, 0)] + arc, -y - 0.32, -y + 0.12, u, 2.5)


# ---------------------------------------------------------------------------
# houses of the old town
# ---------------------------------------------------------------------------
def louvres(b, u, z, w, h, v, mat, open_=0.0):
    for s in (-1, 1):
        u0, u1 = sorted((u + s * 0.03, u + s * w / 2))
        b.box(mat, u0, u1, v, v + 0.05, z, z + h)
        for k in range(int(h / 0.17)):
            b.box("louvre", u0 + 0.06, u1 - 0.06, v + 0.05, v + 0.075, z + 0.06 + 0.17 * k, z + 0.15 + 0.17 * k)


def town_house(b, mats, r, x, y, turn, w, floors, paint, lit, signs, shutter="shutter"):
    """Old house of the merchants: shops below, tall louvred doors and iron balconies above."""
    glow = []
    with b.push(x, -y, 0, turn):
        n = max(2, round(w / 2.9))
        g, f = 3.5, 3.7
        H = g + f * floors
        b.box(paint, -w / 2, w / 2, -7, 0, 0, H)
        b.box("s_cream", -w / 2 - 0.1, w / 2 + 0.1, -7, 0.16, g, g + 0.28)
        for k in range(n):
            u = -w / 2 + w * (k + 0.5) / n
            bw = w / n
            b.box("warm" if lit else "inner", u - bw / 2 + 0.32, u + bw / 2 - 0.32, -0.3, 0.03, 0, 2.75)      # open shop
            for q in range(3):
                b.box("wood2", u - bw / 2 + 0.34, u + bw / 2 - 0.34, 0.03, 0.10, 1.05 + 0.55 * q, 1.10 + 0.55 * q)
                for i in range(7):
                    m = r.choice(("s_red", "s_yellow", "brass", "s_blue", "s_green", "s_pink", "s_white"))
                    b.ball(m, u - bw / 2 + 0.55 + (bw - 1.1) * i / 6, 0.12, 1.22 + 0.55 * q, 0.13, 1, 6)
            b.box("wood2", u - bw / 2 + 0.3, u + bw / 2 - 0.3, 0.03, 0.75, 0, 0.85)
            m = r.choice(("s_blue", "s_red", "s_green", "s_yellow"))
            for q in range(8):                                                    # awning
                a0, a1 = u - bw / 2 + 0.1 + (bw - 0.2) * q / 8, u - bw / 2 + 0.1 + (bw - 0.2) * (q + 1) / 8
                P = [(a0, 0.02, 3.05), (a1, 0.02, 3.05), (a1, 1.45, 2.45), (a0, 1.45, 2.45), (a1, 1.47, 2.25), (a0, 1.47, 2.25)]
                c = m if q % 2 else "s_white"
                b._add(c, P, [(0, 1, 2, 3), (3, 2, 1, 0), (3, 2, 4, 5), (5, 4, 2, 3)])
            if k < len(signs):
                b.box("letters_back", u - bw / 2 + 0.12, u + bw / 2 - 0.12, 0.02, 0.14, 3.03, 3.55)
                text(b, mats, signs[k], 0.40, u, 0.15, 3.16, "letters")
            glow.append(b.m @ Vector((u, -0.9, 2.1)))
        for fl in range(floors):
            z = g + 0.28 + f * fl
            for k in range(n):
                u = -w / 2 + w * (k + 0.5) / n
                on = lit and r.random() < 0.5
                b.extrude("s_cream", [(-0.78, 0), (0.78, 0), (0.78, 2.55), (0.55, 2.95), (0, 3.10), (-0.55, 2.95), (-0.78, 2.55)], -0.02, 0.07, u, z)
                b.extrude("warm" if on else "glass", [(-0.60, 0), (0.60, 0), (0.60, 2.35), (0.42, 2.72), (0, 2.85), (-0.42, 2.72), (-0.60, 2.35)], 0, 0.09, u, z)
                if on:
                    for s in (-1, 1):
                        louvres(b, u + s * 0.93, z + 0.05, 0.60, 2.3, 0.07, shutter)
                    b.box("bars2", u - 0.03, u + 0.03, 0.09, 0.12, z, z + 2.8)
                else:
                    louvres(b, u, z + 0.05, 1.16, 2.3, 0.09, shutter)
                b.box("s_cream", u - 0.95, u + 0.95, 0, 0.26, z + 3.12, z + 3.24)
            b.box("s_cream", -w / 2 + 0.2, w / 2 - 0.2, 0, 1.0, z - 0.14, z)          # balcony
            for k in range(int(w / 0.16)):
                u = -w / 2 + 0.24 + 0.16 * k
                if u < w / 2 - 0.2:
                    b.box("iron", u, u + 0.022, 0.93, 0.955, z, z + 0.86)
                    if k % 3 == 0:
                        b.frame("iron", [(0.14 * p[0], 0.14 * p[1]) for p in disc(1, 9)], [(0.11 * p[0], 0.11 * p[1]) for p in disc(1, 9)], 0.93, 0.955, u + 0.16, z + 0.50)
            b.box("iron", -w / 2 + 0.2, w / 2 - 0.2, 0.90, 0.98, z + 0.86, z + 0.92)
            for k in range(n + 1):
                u = -w / 2 + w * k / n
                b.box("s_cream", max(u - 0.16, -w / 2), min(u + 0.16, w / 2), 0, 0.12, z, z + f - 0.28)
            for _ in range(2):                                                    # washing, flower pots
                u = r.uniform(-w / 2 + 0.8, w / 2 - 0.8)
                m = r.choice(("s_pink", "s_teal", "s_white", "s_yellow", "s_red"))
                b._add(m, [(u - 0.34, 1.0, z + 0.92), (u + 0.34, 1.0, z + 0.92), (u + 0.31, 1.04, z + 0.10), (u - 0.32, 1.02, z + 0.16)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b.box("s_cream", -w / 2 - 0.25, w / 2 + 0.25, -7, 0.35, H - 0.15, H + 0.12)
        b.balustrade("s_cream", -w / 2, w / 2, 0.2, H + 0.12, 0.95, 0.5, 0.25)
        u = r.uniform(-w / 4, w / 4)
        b.cyl("black", u, -2.5, H, H + 2.0, 0.75, 0.70, 14)                        # water tank
        b.cyl("black", u, -2.5, H + 2.0, H + 2.2, 0.70, 0.25, 14)
    return glow


# ---------------------------------------------------------------------------
# people of the town
# ---------------------------------------------------------------------------
SKINS = ("skin2", "skin3", "skin2", "skin6")
SARIS = (("s_white", "s_red"), ("s_red", "gold2"), ("s_yellow", "s_red"), ("s_teal", "gold2"), ("s_pink", "s_teal"), ("s_green", "gold2"), ("sari_violet", "gold2"), ("s_white", "s_red"), ("s_orange", "s_red"), ("s_blue", "gold2"))


def sari(b, x, y, turn, r, does="", cloth=None, z=0.0, veil=None, sits=False):
    """Woman in a sari, its end thrown over the shoulder; flowers in the knot of hair."""
    skin = r.choice(SKINS)
    cloth, hem = cloth or r.choice(SARIS)
    h = r.uniform(0.93, 0.99)
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            from wien import seated
            seated(b, h, cloth, "dark")
        else:
            rows = ((0.98, 0.150), (0.72, 0.195), (0.40, 0.200), (0.10, 0.225), (0.03, 0.230))
            n = 22
            P = [(q * h * math.cos(math.pi * i / n * 2) * (1 + 0.05 * (i % 2)), q * h * 0.86 * math.sin(math.pi * i / n * 2) * (1 + 0.05 * (i % 2)), zz * h) for zz, q in rows for i in range(n)]
            b._add(cloth, P, [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for k in range(len(rows) - 1) for i in range(n)], True)
            b.cyl(hem, 0, 0, 0.03 * h, 0.095 * h, 0.243 * h, 0.240 * h, 20)
            for s in (-1, 1):
                b.ball(skin, s * 0.07, 0.19 * h, 0.03, 0.05, 0.6, 8)
        b.cyl(skin, 0, 0, 0.97 * h, 1.10 * h, 0.140 * h, 0.145 * h, 14)
        b.cyl(hem, 0, 0, 1.10 * h, 1.24 * h, 0.150 * h, 0.168 * h, 14)
        b.cyl(hem, 0, 0, 1.24 * h, 1.39 * h, 0.166 * h, 0.085 * h, 14)
        # the cloth across the front and down the back
        for v, k in ((0.150, 1), (-0.150, -1)):
            P = [(0.155 * h, v * 0.6, 0.96 * h), (0.155 * h, v * 0.7, 1.12 * h), (-0.06 * h, v * 0.72, 1.40 * h), (-0.185 * h, v * 0.35, 1.375 * h), (-0.135 * h, v * 1.18, 1.16 * h), (-0.02 * h, v * 1.22, 0.96 * h)]
            P = [(p[0], p[1] + k * 0.028, p[2]) for p in P]
            b._add(cloth, P, [tuple(range(6)), tuple(range(5, -1, -1))], True)
            for p, q in ((P[1], P[2]), (P[5], P[4]), (P[4], P[3])):
                b.bar(hem, p, q, 0.022)
        b._add(cloth, [(-0.20 * h, -0.14, 1.36 * h), (-0.05 * h, -0.16, 1.38 * h), (-0.02 * h, -0.24, 0.62 * h), (-0.24 * h, -0.22, 0.60 * h)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b.bar(hem, (-0.02 * h, -0.24, 0.62 * h), (-0.24 * h, -0.22, 0.60 * h), 0.04)
        head(b, h, skin)
        b.ball("hair1", 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        b.ball("s_red", 0, 0.112 * h, 1.638 * h, 0.012 * h, 1, 6)                     # bindi
        veil = r.random() < 0.3 if veil is None else veil
        if veil:
            b.ball(cloth, 0, -0.040, 1.620 * h, 0.130 * h, 1.08, 14)
            b.cyl(cloth, 0, -0.06, 1.34 * h, 1.58 * h, 0.155 * h, 0.120 * h, 14)
            b.ball(skin, 0, 0.032, 1.58 * h, 0.098 * h, 1.18, 12)
        else:
            b.ball("hair1", 0, -0.115, 1.58 * h, 0.066 * h, 0.95, 10)
            for k in range(7):
                a = math.pi * k / 6
                b.ball("s_white", 0.066 * h * math.cos(a), -0.125, (1.59 + 0.066 * math.sin(a)) * h, 0.018 * h, 1, 6)
        arms(b, r, h, does, hem, skin, False)
        for i in (0, 1):                                                          # bangles
            p = sakkara.HANDS[does][i]
            b.ball("gold", p[0] * h * 0.99, p[1] * h * 0.90, p[2] * h + (0.045 if p[2] < 0.9 else 0.0) * h, 0.046 * h, 0.5, 9)
        held(b, r, h, does)


def held(b, r, h, does):
    if does in ("basket", "load"):
        u, v, z = (0.0, 0.36, 1.03) if does == "basket" else (0.0, 0.0, 1.75)
        w = 0.20 if does == "basket" else 0.30
        b.cyl("cane", u, v, z * h, z * h + 0.11, w * 0.75, w, 16)
        for k in range(22):
            a, q = r.uniform(0, 6.283), w * math.sqrt(r.random()) * 0.85
            b.ball(r.choice(("f_red", "f_orange", "f_yellow", "f_orange")), u + q * math.cos(a), v + q * math.sin(a), z * h + 0.12 + 0.05 * (1 - q / w), 0.050, 0.8, 6)
    elif does == "give":
        b.cyl("clay", 0.16 * h, 0.44 * h, 1.12 * h, 1.20 * h, 0.028, 0.042, 9)


def kurta(b, x, y, turn, r, does="", top=None, low=None, z=0.0, sits=False, turban=None, cloth=None, beard=None, child=False):
    """Man in a long shirt over a dhoti or wide trousers."""
    skin = r.choice(SKINS)
    h = r.uniform(0.99, 1.05) * (0.64 if child else 1.0)
    top = top or r.choice(("s_white", "s_cream", "s_orange", "s_white", "s_teal", "s_yellow", "s_white"))
    low = low or r.choice(("s_white", "s_white", "s_cream"))
    with b.push(x, -y, z - (0.44 * h if sits else 0), turn):
        if sits:
            from wien import seated
            seated(b, h, low, "dark", skin)
        else:
            legs(b, h, low, "straw", skin if r.random() < 0.5 else low)
            b._add(low, [(-0.05, 0.13, 0.92 * h), (0.07, 0.13, 0.92 * h), (0.10, 0.17, 0.30 * h), (0.02, 0.19, 0.26 * h), (-0.06, 0.16, 0.32 * h)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])
            b.cyl(top, 0, 0, 0.62 * h, 0.94 * h, 0.196 * h, 0.160 * h, 16)
        b.cyl(top, 0, 0, 0.90 * h, 1.18 * h, 0.160 * h, 0.180 * h, 14)
        b.cyl(top, 0, 0, 1.18 * h, 1.39 * h, 0.180 * h, 0.085 * h, 14)
        b.bar("gold2", (0, 0.178 * h, 1.12 * h), (0, 0.120 * h, 1.36 * h), 0.022)
        beard = r.random() < 0.3 if beard is None else beard
        head(b, h, skin, r.choice(("hair1", "hair4", "hair1")) if beard else None)
        if not beard and not child:
            b.box("hair1", -0.042 * h, 0.042 * h, 0.095 * h, 0.120 * h, 1.535 * h, 1.553 * h)
        b.ball(r.choice(("hair1", "hair1", "hair4")), 0, -0.026, 1.615 * h, 0.107 * h, 1.05, 12)
        if turban:
            b.ball(turban, 0, -0.010, 1.665 * h, 0.128 * h, 0.72, 14)
            for k in range(3):
                tube(b, turban, (-0.11 * h, 0.05 * h - 0.02 * k, (1.630 + 0.035 * k) * h), (0.11 * h, 0.05 * h - 0.02 * k, (1.655 + 0.035 * k) * h), 0.030 * h, 0.030 * h, 7)
            b.ball(turban, 0.0, 0.085 * h, 1.715 * h, 0.042 * h, 1.2, 8)
        cloth = r.random() < 0.35 if cloth is None else cloth
        if cloth:                                                                 # checked cloth over the shoulder
            for v in (0.19, -0.19):
                b._add("gamcha", [(0.07 * h, v * 0.35, 1.405 * h), (0.165 * h, v * 0.25, 1.375 * h), (0.170 * h, v, 0.98 * h), (0.070 * h, v * 1.05, 0.96 * h)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        arms(b, r, h, does, top, skin, False)
        held(b, r, h, does)
        if does == "pour":                                                        # pan with a long handle, tea falls in a thread
            p, q = Vector(sakkara.HANDS["pour"][0]) * h, Vector(sakkara.HANDS["pour"][1]) * h
            b.cyl("steel", p.x - 0.10, p.y + 0.08, p.z - 0.02, p.z + 0.08, 0.055, 0.065, 10)
            b.bar("tea", (p.x - 0.14, p.y + 0.09, p.z + 0.02), (q.x + 0.02, q.y + 0.05, q.z + 0.06), 0.014)
            b.cyl("clay", q.x + 0.02, q.y + 0.05, q.z - 0.03, q.z + 0.06, 0.030, 0.044, 9)


def drummer(b, x, y, turn, r, k=0):
    """Dhak: a big drum slung from the shoulder, wrapped in cloth, white plumes on it."""
    top = ("s_yellow", "s_white", "s_yellow")[k % 3]
    kurta(b, x, y, turn, r, "dhak", top, "s_white", turban=("s_red", "s_orange", "s_red")[k % 3], cloth=False, beard=False)
    with b.push(x, -y, 0, turn):
        p, q = Vector((0.33, 0.34, 1.12)), Vector((-0.42, 0.44, 0.66))               # its two heads
        d = (q - p)
        n = 8
        for i in range(n):                                                        # a belly of staves
            a, e = p + d * i / n, p + d * (i + 1) / n
            w = lambda t: 0.205 + 0.055 * math.sin(math.pi * t)
            tube(b, ("s_red", "gold2", "s_white", "s_red")[i % 4] if 1 < i < 6 else "wood4", tuple(a), tuple(e), w(i / n), w((i + 1) / n), 16)
        for c, s in ((p, -1), (q, 1)):
            u = d.normalized()
            tube(b, "s_cream", tuple(c - u * 0.012 * -s), tuple(c + u * 0.012 * s), 0.198, 0.198, 16)
            tube(b, "wood2", tuple(c - u * 0.03), tuple(c + u * 0.03), 0.214, 0.214, 16)
            tube(b, "s_cream", tuple(c), tuple(c + u * s * 0.036), 0.175, 0.170, 16)
        b.bar("s_red", tuple(p + Vector((0, 0, 0.18))), (-0.12, 0.0, 1.40), 0.05)
        b.bar("s_red", tuple(q + Vector((0, 0, 0.20))), (-0.12, 0.0, 1.40), 0.05)
        c = p + d * 0.55 + Vector((0, 0, 0.22))                                    # feathers
        rr = random.Random(60 + k)
        for i in range(46):
            a, t = rr.uniform(0, 6.283), rr.uniform(0.15, 1.0)
            e = c + Vector((0.34 * t * math.cos(a) - 0.10, 0.22 * t * math.sin(a), 0.62 + 0.42 * (1 - t) + rr.uniform(-0.06, 0.10)))
            m = c.lerp(e, 0.6) + Vector((0, 0, 0.10))
            b.bar("s_white", tuple(c), tuple(m), 0.022)
            tube(b, "s_white", tuple(m), tuple(e), 0.040, 0.012, 5)
        b.cyl("s_red", c.x, c.y, c.z - 0.06, c.z + 0.05, 0.09, 0.05, 10)
        for i in (0, 1):                                                          # cane sticks
            hnd = Vector(sakkara.HANDS["dhak"][i])
            b.bar("cane", tuple(hnd), tuple(hnd + Vector(((-0.10, 0.16)[i], 0.12, (0.16, 0.10)[i] - 0.22))), 0.018)


# ---------------------------------------------------------------------------
# stalls
# ---------------------------------------------------------------------------
def awning(b, w, v0, v1, z0, z1, a, c, n=10):
    for k in range(n):
        u0, u1 = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
        m = a if k % 2 else c
        b._add(m, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z1), (u0, v1, z1)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b._add(m, [(u0, v1, z1), (u1, v1, z1), (u1, v1 + 0.02, z1 - 0.16), ((u0 + u1) / 2, v1 + 0.02, z1 - 0.26), (u0, v1 + 0.02, z1 - 0.16)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)])


def sign(b, mats, u, v, z, w, latin, bengali=None):
    b.box("letters_back", u - w / 2, u + w / 2, v, v + 0.05, z, z + 0.44)
    b.box("gold2", u - w / 2 - 0.04, u + w / 2 + 0.04, v - 0.02, v + 0.03, z - 0.04, z + 0.48)
    if BENGALI and bengali:
        q = text(b, mats, bengali, 0.30, u - w * 0.24, v + 0.055, z + 0.13)
        bpy.context.scene.collection.objects[-1].data.font = BENGALI
        text(b, mats, latin, 0.25, u + w * 0.24, v + 0.055, z + 0.13)
    else:
        text(b, mats, latin, 0.28, u, v + 0.055, z + 0.12)


def flower_stall(b, mats, r, x, y):
    """Curtains of marigold, baskets full of hibiscus."""
    turn = look_at_viewer(x, y) + 5
    with b.push(x, -y, 0, turn):
        for u in (-1.75, 1.75):
            b.cyl("cane", u, -0.9, 0, 2.95, 0.045, n=8)
            b.cyl("cane", u, 0.55, 0, 2.55, 0.045, n=8)
        b.bar("cane", (-1.85, 0.55, 2.50), (1.85, 0.55, 2.50), 0.06)
        awning(b, 3.9, -1.0, 0.85, 2.98, 2.50, "s_blue", "s_teal", 8)
        for k in range(17):                                                       # threads of blossoms
            u = -1.62 + 0.2025 * k
            m = ("f_orange", "f_yellow", "f_orange", "f_red", "f_yellow", "f_orange", "f_white")[k % 7]
            n = 12 if k in (0, 1, 15, 16) else 5 + (k % 3)
            for i in range(n):
                b.ball(m, u + 0.01 * math.sin(i), 0.55, 2.43 - 0.098 * i, 0.058, 0.95, 7)
            b.ball("f_red", u, 0.55, 2.43 - 0.098 * n, 0.070, 1.1, 7)
        b.box("wood2", -1.7, 1.7, -0.25, 0.55, 0.0, 0.62)
        b.box("s_red", -1.72, 1.72, 0.55, 0.57, 0.05, 0.62)
        for k, m in enumerate((("f_red",), ("f_orange",), ("f_yellow",), ("f_white", "f_pink"), ("f_red", "f_orange"))):
            u = -1.36 + 0.68 * k
            b.cyl("cane", u, 0.20, 0.62, 0.78, 0.24, 0.31, 16)
            for _ in range(62):
                a, q = r.uniform(0, 6.283), 0.29 * math.sqrt(r.random())
                b.ball(r.choice(m), u + q * math.cos(a), 0.20 + q * math.sin(a), 0.80 + 0.20 * (1 - (q / 0.29) ** 2), 0.056, 0.8, 6)
    sari(b, *(lambda p: (p.x, p.y))(_spot(x, y, turn, -0.15, -0.45)), turn, r, "give", ("s_green", "gold2"), 0.10, False)


def _spot(x, y, turn, u, v):
    """Point of a local frame in columns (x, distance)."""
    a = math.radians(turn)
    return Vector((x + u * math.cos(a) + v * math.sin(a), y - (v * math.cos(a) - u * math.sin(a)), 0))


def sweets_stall(b, mats, r, x, y):
    turn = look_at_viewer(x, y) - 4
    with b.push(x, -y, 0, turn):
        b.box("s_teal", -1.75, 1.75, -0.35, 0.42, 0, 0.92)
        for k in range(5):
            b.box("s_cream", -1.62 + 0.66 * k, -1.06 + 0.66 * k, 0.42, 0.435, 0.16, 0.78)
            rosette(b, "s_red", -1.34 + 0.66 * k, 0.435, 0.47, 0.19, 8)
        b.box("marble", -1.82, 1.82, -0.40, 0.48, 0.92, 0.98)
        for u in (-1.7, 1.7):
            b.cyl("wood2", u, -0.85, 0, 2.95, 0.05, n=8)
            b.cyl("wood2", u, 0.42, 0.98, 2.52, 0.035, n=8)
        awning(b, 3.8, -0.95, 0.85, 2.98, 2.48, "s_red", "s_cream", 10)
        sign(b, mats, 0, 0.88, 1.98 + 0.58, 2.3, "MISHTI", "মিষ্টি" if False else None)
        for k, (m, n, q) in enumerate((("sweet_w", 5, 0.060), ("sweet_b", 5, 0.060), ("sweet_y", 4, 0.070), ("sweet_g", 5, 0.055), ("sweet_w", 4, 0.070))):
            u = -1.36 + 0.68 * k                                                   # pyramids on brass trays
            b.cyl("brass", u, 0.05, 0.98, 1.02, 0.27, 0.31, 20)
            z = 1.02 + q
            for lay in range(n, 0, -1):
                for i in range(lay):
                    for j in range(lay):
                        b.ball(m, u + (i - (lay - 1) / 2) * q * 1.9, 0.05 + (j - (lay - 1) / 2) * q * 1.7, z, q, 1, 7)
                z += q * 1.45
        b.cyl("brass", -1.15, -0.95, 0.0, 0.5, 0.30, 0.36, 16)
    p = _spot(x, y, turn, 0.2, -0.62)
    kurta(b, p.x, p.y, turn, r, "give", "s_white", "s_white", 0.05, turban=None, cloth=True, beard=False)


def tea_stall(b, mats, r, x, y, lit):
    """Coal stove, kettle, towers of clay cups."""
    turn = look_at_viewer(x, y) + 4
    with b.push(x, -y, 0, turn):
        b.box("wood2", -1.15, 1.15, -0.30, 0.38, 0.0, 0.80)
        for k in range(7):
            b.box("s_orange" if k % 2 else "s_blue", -1.15 + 2.3 * k / 7, -1.15 + 2.3 * (k + 1) / 7, 0.38, 0.395, 0.03, 0.78)
        b.box("wood3", -1.22, 1.22, -0.36, 0.44, 0.80, 0.86)
        for lay in range(5):                                                      # cups
            for i in range(6 - lay):
                b.cyl("clay", 0.28 + 0.13 * i + 0.065 * lay, 0.10, 0.86 + 0.105 * lay, 0.955 + 0.105 * lay, 0.038, 0.056, 9)
        b.cyl("clay2", -0.72, 0.05, 0.86, 1.08, 0.20, 0.25, 14)                     # stove
        b.cyl("coal", -0.72, 0.05, 1.05, 1.09, 0.20, n=14)
        b.ball("steel", -0.72, 0.05, 1.28, 0.20, 0.85, 14)
        b.cyl("steel", -0.72, 0.05, 1.42, 1.50, 0.10, 0.06, 10)
        tube(b, "steel", (-0.55, 0.08, 1.28), (-0.36, 0.14, 1.48), 0.045, 0.025, 7)
        for k in range(5):
            a0, a1 = math.pi * k / 5, math.pi * (k + 1) / 5
            b.bar("dark", (-0.72 + 0.17 * math.cos(a0), 0.05, 1.44 + 0.22 * math.sin(a0)), (-0.72 + 0.17 * math.cos(a1), 0.05, 1.44 + 0.22 * math.sin(a1)), 0.028)
        for u in (-1.1, 1.1):
            b.cyl("cane", u, -0.75, 0, 2.70, 0.040, n=8)
            b.cyl("cane", u, 0.38, 0.86, 2.32, 0.030, n=8)
        awning(b, 2.6, -0.85, 0.72, 2.74, 2.28, "s_orange", "s_white", 8)
        sign(b, mats, 0, 0.76, 2.36, 1.5, "CHA", None)
        pot = b.m @ Vector((-0.42, -0.14, 1.52))
        fire = b.m @ Vector((-0.72, -0.35, 1.06))
    p = _spot(x, y, turn, -0.02, -0.52)
    kurta(b, p.x, p.y, turn, r, "pour", "s_cream", "s_white", 0.06, cloth=True, beard=False)
    return pot, fire


def blob(b, mat, u, z, ru, rz, v, rot=0.0, line=0.018, n=16):
    """Flat oval with a dark brush line round it."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    o = lambda g: [((ru + g) * math.cos(t) * c - (rz + g) * math.sin(t) * s, (ru + g) * math.cos(t) * s + (rz + g) * math.sin(t) * c) for t in [2 * math.pi * i / n for i in range(n)]]
    if line:
        b.extrude("ink", o(line), v, v + 0.004, u, z)
    b.extrude(mat, o(0), v + 0.003, v + 0.009, u, z)


def stroke(b, mat, pts, w, v):
    for p, q in zip(pts, pts[1:]):
        d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
        u, z = (q[0] - p[0]) / d * w / 2, (q[1] - p[1]) / d * w / 2
        o = [(p[0] - u * 0.6 + z, p[1] - z * 0.6 - u), (q[0] + u * 0.6 + z, q[1] + z * 0.6 - u), (q[0] + u * 0.6 - z, q[1] + z * 0.6 + u), (p[0] - u * 0.6 - z, p[1] - z * 0.6 + u)]
        b.extrude(mat, o, v, v + 0.005)


def sheet(b, u, z, kind, v=0.0, s=1.0):
    """One painted sheet: bold shapes, thick lines, much empty paper. Own pictures in the
    manner of fair painters."""
    with b.push(u, v, z):
        b.box("paper", -0.33 * s, 0.33 * s, 0, 0.008, -0.43 * s, 0.43 * s)
        m = ("s_red", "s_blue", "s_orange", "s_green")[kind % 4]
        b.frame(m, [(-0.33 * s, -0.43 * s), (0.33 * s, -0.43 * s), (0.33 * s, 0.43 * s), (-0.33 * s, 0.43 * s)], [(-0.28 * s, -0.38 * s), (0.28 * s, -0.38 * s), (0.28 * s, 0.38 * s), (-0.28 * s, 0.38 * s)], 0.006, 0.014)
        B = lambda mat, a, c, ra, rc, d=0.01, rot=0.0, line=0.018: blob(b, mat, a * s, c * s, ra * s, rc * s, d, rot, line * s)
        S = lambda mat, pts, w, d=0.03: stroke(b, mat, [(p[0] * s, p[1] * s) for p in pts], w * s, d)
        if kind == 0:                                                             # cat with a fish
            B("s_yellow", 0.02, -0.12, 0.17, 0.20)
            B("s_yellow", 0.00, 0.14, 0.13, 0.115, 0.02)
            for q in (-1, 1):
                B("s_yellow", q * 0.085, 0.25, 0.035, 0.05, 0.016, -q * 20)
                B("s_white", q * 0.050, 0.155, 0.030, 0.026, 0.03)
                B("ink", q * 0.050, 0.155, 0.010, 0.018, 0.042, 0, 0)
            for k in range(3):
                S("ink", ((-0.11, -0.05 - 0.07 * k), (0.02, -0.02 - 0.07 * k), (0.15, -0.06 - 0.07 * k)), 0.018)
            B("s_blue", 0.02, 0.055, 0.13, 0.040, 0.034, 8)
            S("ink", ((0.17, -0.25), (0.24, -0.15), (0.20, -0.02)), 0.045, 0.02)
        elif kind == 1:                                                           # parrot
            B("s_green", 0.02, 0.00, 0.10, 0.19, 0.01, 18)
            B("s_green", -0.05, 0.20, 0.085, 0.080, 0.02)
            B("s_red", -0.13, 0.19, 0.040, 0.030, 0.03, -30)
            B("s_teal", 0.05, -0.01, 0.055, 0.14, 0.03, 18)
            S("s_green", ((0.07, -0.16), (0.13, -0.33)), 0.06)
            B("s_white", -0.06, 0.215, 0.022, 0.022, 0.034)
            S("ink", ((-0.20, -0.20), (0.22, -0.16)), 0.03)
        elif kind == 2:                                                           # elephant
            B("s_navy", 0.03, 0.00, 0.19, 0.14)
            for a in (-0.09, 0.02, 0.14):
                S("s_navy", ((a, -0.05), (a, -0.24)), 0.075, 0.02)
            B("s_navy", -0.15, 0.09, 0.095, 0.10, 0.02)
            B("s_blue", -0.09, 0.09, 0.055, 0.085, 0.034)
            S("s_navy", ((-0.21, 0.06), (-0.25, -0.08), (-0.21, -0.19)), 0.05, 0.02)
            B("s_red", 0.06, 0.07, 0.10, 0.075, 0.03)
            B("s_white", -0.18, 0.12, 0.014, 0.014, 0.04, 0, 0)
        elif kind == 3:                                                           # two fish
            for q in (-1, 1):
                B("s_red" if q > 0 else "s_orange", 0.0, q * 0.11, 0.19, 0.075, 0.01, q * 8)
                S("ink", ((-0.05, q * 0.05), (-0.08, q * 0.11), (-0.05, q * 0.17)), 0.014)
                B("s_white", -0.11, q * 0.11 + 0.01, 0.018, 0.018, 0.03)
                S("s_yellow", ((0.18, q * 0.13), (0.25, q * 0.19)), 0.05, 0.02)
                S("s_yellow", ((0.18, q * 0.13), (0.25, q * 0.07)), 0.05, 0.02)
        elif kind == 4:                                                           # lotus
            for a in (-62, -38, 38, 62, -14, 14, 0):
                q = math.radians(a)
                B("s_pink", 0.13 * math.sin(q), -0.06 + 0.15 * math.cos(q), 0.050, 0.135, 0.012 + 0.002 * (70 - abs(a)) / 10, -a)
            S("s_green", ((0.0, -0.10), (0.02, -0.34)), 0.035, 0.008)
            B("s_green", 0.14, -0.22, 0.09, 0.035, 0.01, 18)
            B("s_green", -0.12, -0.27, 0.09, 0.035, 0.01, -14)
        else:                                                                     # two fighters
            for q, c in ((-1, "s_white"), (1, "s_navy")):
                B("skin2", q * 0.115, 0.21, 0.042, 0.050, 0.02)
                B("ink", q * 0.120, 0.245, 0.046, 0.028, 0.03, 0, 0)
                S("ink", ((q * 0.12, 0.16), (q * 0.13, -0.02)), 0.105, 0.012)
                S(c, ((q * 0.12, 0.155), (q * 0.13, -0.015)), 0.082, 0.022)
                S("ink", ((q * 0.13, -0.02), (q * 0.19, -0.17), (q * 0.17, -0.32)), 0.075, 0.012)
                S(c, ((q * 0.13, -0.02), (q * 0.19, -0.17), (q * 0.17, -0.31)), 0.052, 0.022)
                S("s_red", ((q * 0.08, -0.005), (q * 0.18, -0.005)), 0.028, 0.04)
                S(c, ((q * 0.10, 0.12), (q * 0.02, 0.07 + 0.03 * q)), 0.042, 0.034)
            S("ink", ((-0.11, -0.02), (0.05, 0.10)), 0.072, 0.014)
            S("s_white", ((-0.11, -0.02), (0.05, 0.10)), 0.050, 0.026)


def painter(b, mats, r, x, y):
    """He hangs his sheets on a cloth and paints the next one on his knees."""
    turn = look_at_viewer(x, y) - 6
    with b.push(x, -y, 0, turn):
        for u in (-1.65, 1.65):
            b.cyl("cane", u, -0.25, 0, 2.75, 0.045, n=8)
        b.bar("cane", (-1.8, -0.25, 2.62), (1.8, -0.25, 2.62), 0.055)
        b.box("s_wine", -1.60, 1.60, -0.30, -0.27, 0.55, 2.60)
        for k in range(4):
            sheet(b, -1.16 + 0.775 * k, 2.08, (0, 2, 5, 1)[k], -0.26)
            if k not in (1, 2):
                sheet(b, -1.16 + 0.775 * k, 1.13, (3, 0, 0, 4)[k], -0.26)
        for k in range(4):
            b.ball("s_white", -1.16 + 0.775 * k, -0.24, 2.53, 0.03, 1, 6)
        sign(b, mats, 0, -0.22, 2.70, 1.9, "PATUA", None)
        b.box("s_teal", -0.85, 0.95, 0.15, 1.25, 0.0, 0.02)                         # mat with pots of colour
        b.box("paper", -0.30, 0.34, 0.62, 1.10, 0.20, 0.215)
        b.box("wood2", -0.34, 0.38, 0.60, 1.12, 0.16, 0.20)
        for k, m in enumerate(("s_red", "s_yellow", "s_blue", "s_green", "ink")):
            b.cyl("clay", 0.55 + 0.13 * (k % 3), 0.70 + 0.20 * (k // 3), 0.02, 0.10, 0.045, 0.058, 9)
            b.cyl(m, 0.55 + 0.13 * (k % 3), 0.70 + 0.20 * (k // 3), 0.085, 0.095, 0.050, n=9)
        b.box("wood2", -0.22, 0.22, 0.02, 0.38, 0.0, 0.30)
    p = _spot(x, y, turn, 0.0, 0.20)
    kurta(b, p.x, p.y, turn - 10, r, "paint", "s_orange", "s_white", -0.10, sits=True, beard=True, cloth=False)


def taxi(b, mats, x, y, turn):
    """Round yellow saloon of the old kind, a blue line along its side."""
    with b.push(x, -y, 0, turn):
        side = [(-2.12, 0.42), (2.10, 0.42), (2.16, 0.62), (2.10, 0.86), (1.55, 0.98), (1.02, 1.02), (0.62, 1.44), (0.25, 1.56), (-0.75, 1.55), (-1.18, 1.36), (-1.50, 1.04), (-1.95, 0.96), (-2.16, 0.78)]
        b.extrude("taxi", side[:6] + side[10:], -0.80, 0.80)
        b.extrude("taxi", [(1.10, 1.00), (0.62, 1.44), (0.25, 1.56), (-0.75, 1.55), (-1.18, 1.36), (-1.55, 1.00)], -0.64, 0.64)
        for v0, v1 in ((0.64, 0.655), (-0.655, -0.64)):
            b.extrude("glass", [(0.86, 1.04), (0.56, 1.40), (0.20, 1.47), (-0.10, 1.47), (-0.10, 1.04)], v0, v1)
            b.extrude("glass", [(-0.20, 1.04), (-0.20, 1.47), (-0.72, 1.46), (-1.04, 1.32), (-1.28, 1.04)], v0, v1)
        b._add("glass", [(1.06, -0.56, 1.04), (1.06, 0.56, 1.04), (0.66, 0.52, 1.42), (0.66, -0.52, 1.42)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        for v in (-0.805, 0.805):
            b.box("s_blue", -2.0, 2.05, min(v, v * 1.004), max(v, v * 1.004), 0.66, 0.73)
            for u in (-0.12, 0.85, -1.25):
                b.box("dark", u - 0.008, u + 0.008, min(v, v * 1.005), max(v, v * 1.005), 0.48, 1.0)
            b.box("steel", -0.35, -0.20, min(v, v * 1.02), max(v, v * 1.02), 0.84, 0.87)
        for u in (-1.35, 1.35):
            for v in (-0.72, 0.72):
                with b.push(u, v, 0.34):
                    b.extrude("black", disc(0.34, 20), -0.11, 0.11)
                    b.extrude("steel", disc(0.19, 16), -0.12, 0.12)
                    b.extrude("taxi", disc(0.07, 10), -0.13, 0.13)
        b.box("steel", 2.06, 2.24, -0.80, 0.80, 0.40, 0.52)
        b.box("steel", -2.24, -2.08, -0.80, 0.80, 0.40, 0.52)
        b.box("steel", 2.12, 2.17, -0.42, 0.42, 0.58, 0.82)
        for v in (-0.60, 0.60):
            b.ball("globe", 2.10, v, 0.78, 0.115, 1, 12)
        b.box("s_white", -0.48, 0.02, -0.16, 0.16, 1.56, 1.76)
        text(b, mats, "TAXI", 0.20, -0.23, 0.17, 1.59, "letters_dark")


def rickshaw(b, r, x, y, turn):
    """Two high wheels, a seat under a folding hood, long shafts resting on the ground."""
    with b.push(x, -y, 0, turn):
        for v in (-0.52, 0.52):
            with b.push(0, v, 0.62):
                b.frame("wood2", disc(0.62, 26), disc(0.54, 26), -0.025, 0.025)
                for k in range(6):
                    a = math.pi * k / 6
                    b.bar("wood4", (-0.56 * math.cos(a), 0, -0.56 * math.sin(a)), (0.56 * math.cos(a), 0, 0.56 * math.sin(a)), 0.030)
                b.ball("brass", 0, 0, 0, 0.075, 1, 8)
            b.bar("wood2", (-0.45, v * 0.8, 0.72), (2.15, v * 0.8, 0.16), 0.055)
        b.box("s_red", -0.42, 0.42, -0.42, 0.42, 0.70, 0.98)
        b.box("s_wine", -0.36, 0.40, -0.40, 0.40, 0.98, 1.08)
        b.extrude("s_red", [(-0.50, 0.95), (-0.36, 0.95), (-0.46, 1.62), (-0.60, 1.58)], -0.42, 0.42)
        for k in range(7):                                                        # hood
            a0, a1 = math.radians(60 + 17 * k), math.radians(60 + 17 * (k + 1))
            f = lambda a, v: (-0.36 + 0.78 * math.cos(a), v, 1.20 + 0.78 * math.sin(a))
            b._add("s_navy", [f(a0, -0.46), f(a0, 0.46), f(a1, 0.46), f(a1, -0.46)], [(0, 1, 2, 3), (3, 2, 1, 0)])
            for v in (-0.46, 0.46):
                b._add("s_navy", [(-0.36, v, 1.20), f(a0, v), f(a1, v)], [(0, 1, 2), (2, 1, 0)])
        b.bar("gold2", (-0.36 + 0.80 * math.cos(math.radians(60)), -0.47, 1.20 + 0.80 * math.sin(math.radians(60))), (-0.36 + 0.80 * math.cos(math.radians(60)), 0.47, 1.20 + 0.80 * math.sin(math.radians(60))), 0.04)


def alpona(b, r, lit):
    """Pattern of rice paste and coloured powder on the ground, small lamps on its edge."""
    cx, cy, k0, lamps = 0.0, 9.7, 0.50, []

    def ribbon(mat, pts, w, z):
        """Flat stripe along the points, in one piece."""
        pts = [Vector((*p, 0)) for p in pts]
        side = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            n = Vector((d.y, -d.x, 0)) * w / 2
            side += [p + n, p - n]
        b._add(mat, [(cx + c.x * k0, -cy + c.y * k0, z) for c in side], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(pts) - 1)])

    def ring(mat, q, w, z, n=96):
        P = [(cx + k0 * e * math.cos(2 * math.pi * i / n), -cy + k0 * e * math.sin(2 * math.pi * i / n), z) for i in range(n) for e in (max(0.0, q - w / 2), q + w / 2)]
        b._add(mat, P, [(2 * i, 2 * i + 1, 2 * ((i + 1) % n) + 1, 2 * ((i + 1) % n)) for i in range(n)])
    for q, m, w in ((6.2, "chalk", 0.24), (5.6, "powder_red", 0.66), (5.0, "chalk", 0.20), (2.5, "chalk", 0.22), (1.9, "powder_yellow", 0.70), (1.3, "chalk", 0.18), (0.6, "powder_red", 1.2)):
        ring(m, q, w, 0.006 + 0.0010 * (7 - q))
    for k in range(16):                                                           # petals and shoots
        a = 2 * math.pi * k / 16
        h = 0.0004 * (k % 2)                                                      # neighbours touch
        rot = lambda p: (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
        out = [(2.7 + 2.1 * t, 0.62 * math.sin(math.pi * t) ** 0.8) for t in [i / 12 for i in range(13)]]
        ribbon("chalk", [rot(p) for p in out], 0.16, 0.0140 + h)
        ribbon("chalk", [rot((p[0], -p[1])) for p in out], 0.16, 0.0150 + h)
        ribbon("powder_orange" if k % 2 else "powder_blue", [rot((3.0, 0)), rot((4.3, 0))], 0.42, 0.012)
        ribbon("chalk", [rot((6.35 + 0.55 * t, 0.55 * math.sin(2.6 * t))) for t in [i / 8 for i in range(9)]], 0.15, 0.0165 + h)
    for k in range(15):                                                           # only behind, nobody shall step into them
        a = math.pi * (0.06 + 0.88 * k / 14)
        u, v = cx + 7.5 * k0 * math.cos(a), cy + 7.5 * k0 * math.sin(a)
        diya(b, u, v, 0.0, lit, 1.15)
        lamps.append(Vector((u, v, 0.13)))
    for _ in range(420):                                                          # petals the wind has left
        a, q = r.uniform(0, 6.283), 3.9 + 3.0 * r.random() ** 2
        u, v = cx + 1.9 * q * math.cos(a), cy + 0.9 * q * math.sin(a)
        if 4.6 < v < 15.5:
            t, c = r.uniform(0, 6.283), r.uniform(0.020, 0.034)
            b._add(r.choice(("f_orange", "f_orange", "f_yellow", "f_red")), [(u + c * math.cos(t + w) * e, -v + c * math.sin(t + w) * e, 0.012 + 0.006 * (w % 2)) for w, e in ((0, 1.3), (1.57, 0.7), (3.14, 1.3), (4.71, 0.7))], [(0, 1, 2, 3), (3, 2, 1, 0)])
    return lamps


def diya(b, x, y, z, lit, s=1.0):
    """Oil lamp of clay."""
    b.cyl("clay", x, -y, z, z + 0.055 * s, 0.050 * s, 0.085 * s, 10)
    b.ball("flame" if lit else "s_cream", x, -y + 0.03 * s, z + 0.10 * s, 0.028 * s if not lit else 0.050 * s, 1.9 if lit else 1.0, 7)


def pigeon(b, x, y, turn, s=1.0, z=0.0):
    with b.push(x, -y, z, turn):
        b.ball("pigeon", 0, 0, 0.13 * s, 0.085 * s, 0.9, 9)
        tube(b, "pigeon", (-0.05 * s, 0, 0.13 * s), (-0.20 * s, 0, 0.10 * s), 0.05 * s, 0.02 * s, 7)
        tube(b, "pigeon2", (0.05 * s, 0, 0.16 * s), (0.085 * s, 0, 0.25 * s), 0.045 * s, 0.032 * s, 7)
        b.ball("pigeon2", 0.095 * s, 0, 0.265 * s, 0.040 * s, 1, 8)
        b.bar("s_orange", (0.12 * s, 0, 0.262 * s), (0.16 * s, 0, 0.25 * s), 0.014 * s)
        for q in (-1, 1):
            b.bar("s_red", (0, q * 0.03 * s, 0.07 * s), (0.01 * s, q * 0.03 * s, 0), 0.012 * s)


def boat_light(b, x, y, z, s, m):
    """Paper lantern with a frame of cane and a tail."""
    b.cyl(m, x, -y, z, z + 0.42 * s, 0.10 * s, 0.24 * s, 8, smooth=False)
    b.cyl(m, x, -y, z + 0.42 * s, z + 0.84 * s, 0.24 * s, 0.10 * s, 8, smooth=False)
    b.bar("dark", (x, -y, z + 0.84 * s), (x, -y, z + 1.1 * s), 0.02)
    for k in range(4):
        a = 1.57 * k + 0.4
        b.bar("s_white", (x + 0.06 * s * math.cos(a), -y + 0.06 * s * math.sin(a), z), (x + 0.10 * s * math.cos(a), -y + 0.10 * s * math.sin(a), z - 0.42 * s), 0.02)


def life(b, mats, time):
    r = random.Random({"day": 11, "evening": 23, "night": 37}[time])
    lit = time != "day"
    posts = []
    for px, y in ((536, 16.6), (1416, 16.6), (-260, 12.0), (2190, 12.0)):
        posts += lamp_post(b, at(px, y), y, 4.3)
    flower_stall(b, mats, r, at(372, 14.8), 14.8)
    tea, fire = tea_stall(b, mats, r, at(1858, 13.6), 13.6, lit)
    sweets_stall(b, mats, r, at(92, 13.8), 13.8)
    painter(b, mats, r, at(1604, 14.8), 14.8)
    with b.push(at(668, 13.4), -13.4, 0, look_at_viewer(at(668, 13.4), 13.4)):
        for u in (-1.02, 1.02):
            b.cyl("iron", u, 0, 0, 1.60, 0.035, n=8)
            b.ball("gold", u, 0, 1.64, 0.055, 1, 8)
        b.box("gold2", -1.10, 1.10, -0.02, 0.025, 0.72, 1.52)
        b.box("s_maroon2", -1.065, 1.065, 0.02, 0.035, 0.755, 1.485)
        if BENGALI:
            text(b, mats, "কালীঘাট", 0.30, 0, 0.040, 1.185)
            bpy.context.scene.collection.objects[-1].data.font = BENGALI
            text(b, mats, "KALIGHAT · KOLKATA", 0.165, 0, 0.040, 0.875)
        else:
            text(b, mats, "KALIGHAT", 0.27, 0, 0.040, 1.19)
            text(b, mats, "Kolkata", 0.20, 0, 0.040, 0.875)
    taxi(b, mats, at(1352, 23.0), 23.0, 180 - 10)
    q = (at(1190, 17.6), 17.6) if time == "day" else (at(566, 20.0), 20.0)
    rickshaw(b, r, *q, 158)
    p = (at(1306, 17.0), 17.0) if time == "day" else (at(640, 18.6), 18.6)
    kurta(b, *p, look_at_viewer(*p) - 30, r, "crossed", "s_teal", "s_white", turban="s_orange", cloth=True)
    # the cow
    x, y = (at(840, 16.2), 16.2) if time != "evening" else (at(880, 16.2), 16.2)
    turn = 176 if time != "evening" else 8
    zebu(b, x, y, turn, r, 1.02, "coat1", z=0.0)
    with b.push(x, -y, 0, turn):
        n, us = 20, [-0.90 + 1.62 * k / 16 for k in range(17)]
        rad = lambda u: 0.318 * max(0.0, 1 - (abs(u + 0.06) / 0.86) ** 3.6) ** 0.5
        def hull(mat, us, out, a0, a1):
            P = [(u, (rad(u) + out) * math.cos(t), 1.005 + (rad(u) + out) * 1.20 * math.sin(t)) for u in us for t in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]
            F = [(k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i) for k in range(len(us) - 1) for i in range(n)]
            b._add(mat, P, F + ([f[::-1] for f in F] if out > 0.01 else []), True)
        hull("coat1", us, 0.006, 0, 2 * math.pi)
        hull("gold2", [-0.56, -0.40, -0.20, 0.0, 0.14], 0.022, -0.34, math.pi + 0.34)
        hull("s_red", [-0.52, -0.40, -0.20, 0.0, 0.10], 0.030, -0.24, math.pi + 0.24)
        for u in (-0.40, -0.21, -0.02):
            for q in (-1, 1):
                b.ball("gold2", u, q * 0.330, 1.10, 0.040, 1, 8)
        for k in range(18):
            a = 2 * math.pi * k / 18
            b.ball(("f_orange", "f_yellow")[k // 2 % 2], 0.80 + 0.10 * math.sin(a), 0.30 * math.cos(a), 1.10 + 0.36 * math.sin(a), 0.062, 1, 6)
    dog(b, at({"day": 1204, "evening": 900, "night": 884}[time], 12.8), 12.8, {"day": 172, "evening": 10, "night": 8}[time])
    # drummers; three play for the festival, one tunes up in the morning
    for k, (px, y, t) in enumerate(((1142, 14.0, 16), (1246, 14.5, 2), (1352, 14.1, -12))):
        if time != "day":
            drummer(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, k)
    # people near by
    near = {"day": ((742, 14.0, 30, "sari", "basket"), (948, 16.0, 176, "sari", "namaste"), (1006, 16.3, 190, "kurta", "namaste"), (1096, 14.6, -40, "sari", "load"), (1330, 13.9, 24, "kurta", "point"), (1408, 14.0, -30, "sari", ""), (1728, 12.6, -14, "visitor", "photo"), (240, 12.5, 158, "sari", ""), (-60, 12.0, 30, "kurta", "crossed"), (1990, 12.2, -30, "sari", "basket")),
            "evening": ((742, 14.0, 30, "kurta", "clap"), (1000, 16.3, 184, "sari", "namaste"), (1052, 16.2, 172, "sari", "basket"), (1440, 13.7, -34, "sari", "clap"), (1736, 12.7, 24, "sari", "basket"), (240, 12.5, 158, "kurta", ""), (212, 12.9, 196, "sari", "load"), (-60, 12.0, 30, "kurta", "crossed"), (1990, 12.2, -30, "sari", "basket")),
            "night": ((742, 14.0, 26, "sari", "clap"), (1000, 16.2, 178, "kurta", "namaste"), (1056, 16.0, 190, "sari", "basket"), (1436, 13.8, -28, "sari", "cheer"), (1494, 13.4, -20, "visitor", "photo"), (1730, 12.7, 22, "kurta", "clap"), (240, 12.5, 158, "sari", ""), (-60, 12.0, 30, "kurta", "crossed"), (1990, 12.2, -30, "sari", "basket"))}[time]
    for px, y, t, who, does in near:
        x = at(px, y)
        t += look_at_viewer(x, y)
        if who == "sari":
            sari(b, x, y, t, r, does)
        elif who == "kurta":
            kurta(b, x, y, t, r, does)
        else:
            visitor(b, x, y, t, r, does)
    for px, y in ((1064, 13.9), (782, 13.8)):
        kurta(b, at(px, y), y, look_at_viewer(at(px, y), y) + 150, r, "", child=True)
    far = random.Random(19)
    for i in range({"day": 46, "evening": 56, "night": 64}[time]):
        k = far.random()
        if k < 0.62:
            y, x = far.uniform(21.5, T[1] - 2.8), far.uniform(-14, 14)
            z = 0.0
        elif k < 0.80:
            y, x, z = far.uniform(T[1] - 1.9, T[1] - 0.5), far.uniform(-11, 11), BASE
        else:
            y, x, z = far.uniform(35, 41), far.uniform(-30, -14), 1.05
        if z == 0 and abs(x) < 7.9 and y > T[1] - 6.4:                               # on a step, not inside of it
            x *= 0.8
            z = BASE / 8 * max(0, min(8, 1 + math.floor((y - T[1] + 5.96) / 0.42)))
        elif z == 0 and y > T[1] - 3.2:
            y -= 3
        t = (look_at_viewer(x, y) + (180 if far.random() < 0.5 else 0)) + far.uniform(-50, 50)
        if far.random() < 0.55:
            sari(b, x, y, t, far, far.choice(("namaste", "basket", "", "", "load")), z=z)
        elif far.random() < 0.85:
            kurta(b, x, y, t, far, far.choice(("namaste", "", "", "crossed")), z=z, turban=far.choice((None, None, "s_orange", "s_red")))
        else:
            visitor(b, x, y, t, far, None, False, z)
    pr = random.Random(4)
    for _ in range(20 if time == "day" else 7):
        y = pr.uniform(13.4, 17.5)
        pigeon(b, at(pr.uniform(560, 1420), y), y, pr.uniform(0, 360), 1.15)
    flames = alpona(b, r, lit)
    for k in range(8):                                                            # lamps on the steps
        for i in range(0 if time == "day" else 11):
            u = -6.0 + 1.2 * i + (0.6 if k % 2 else 0)
            if abs(u) > 1.6 and abs(u) < 6.3:
                y = T[1] - 2.6 - 0.42 * (8 - k) + 0.18
                diya(b, u, y, BASE / 8 * (k + 1), True, 1.7)
                if k % 2 == 0:
                    flames.append(Vector((u, y, BASE / 8 * (k + 1) + 0.2)))
    return posts, tea, fire, flames


def wires(b, r):
    """Cables across the square, as everywhere in the old town."""
    for p, q, sag in (((-13.6, 19.5, 8.2), (13.4, 22.0, 8.9), 1.1), ((-13.4, 20.5, 7.6), (14.0, 21.0, 8.1), 0.8), ((-16, 24, 9.5), (-13.6, 19.5, 8.2), 0.3)):
        last = None
        for i in range(31):
            t = i / 30
            c = (p[0] + (q[0] - p[0]) * t, -(p[1] + (q[1] - p[1]) * t), p[2] + (q[2] - p[2]) * t - sag * 4 * t * (1 - t))
            if last:
                b.bar("black", last, c, 0.022)
            last = c


def greens(b, mats):
    """Palms behind the roofs, a fig tree with red threads beside the stalls."""
    for x, y, h, seed, lean in ((-13.5, 47, 15.5, 2, 0.05), (-17.5, 50, 17.5, 3, -0.06), (13.8, 48, 16.0, 4, -0.05), (17.2, 52, 18.5, 5, 0.05), (30, 47, 15.0, 6, 0.04), (-33, 46, 14.5, 7, -0.04), (36, 50, 16, 8, 0.06)):
        with b.push(x, -y, 0):
            coco_palm(b, h, seed, lean)
    b.finish(mats, "p_")
    tree("fig", mats, ("leaf1", "leaf2", "leaf3"), -19.0, 20.5, (0.10, 0.05), 10.0, 9, 19000, 0.17, 1.0)
    tree("neem", mats, ("leaf2", "leaf3"), 27.0, 33.0, (-0.10, 0.0), 12.5, 15, 15000, 0.20, 1.15)
    tree("mango", mats, ("leaf1", "leaf2"), 20.5, 46.0, (0.0, 0.0), 11.0, 31, 12000, 0.24, 1.3)
    tree("mango2", mats, ("leaf1", "leaf2"), -38.0, 42.0, (0.0, 0.0), 13.0, 33, 12000, 0.24, 1.3)


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def diamonds(size, other, line=None):
    """Chequered tiles standing on their points, seen on walls that face the viewer."""
    def extra(N, L, geo, col):
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        p = math_node(N, L, "DIVIDE", math_node(N, L, "ADD", sep.outputs["X"], sep.outputs["Z"]), size)
        q = math_node(N, L, "DIVIDE", math_node(N, L, "SUBTRACT", sep.outputs["X"], sep.outputs["Z"]), size)
        odd = math_node(N, L, "FLOORED_MODULO", math_node(N, L, "ADD", math_node(N, L, "FLOOR", p), math_node(N, L, "FLOOR", q)), 2.0)
        m = N.new("ShaderNodeMixRGB")
        L.new(math_node(N, L, "GREATER_THAN", odd, 0.5), m.inputs[0])
        L.new(col, m.inputs[1])
        m.inputs[2].default_value = (*other, 1)
        return m.outputs[0]
    return extra


def checks(a, c, size=0.055):
    """Woven squares of the gamcha."""
    def extra(N, L, geo, col):
        t = N.new("ShaderNodeTexChecker")
        t.inputs["Scale"].default_value = 1 / size
        t.inputs["Color1"].default_value, t.inputs["Color2"].default_value = (*a, 1), (*c, 1)
        L.new(geo.outputs["Position"], t.inputs["Vector"])
        return t.outputs["Color"]
    return extra


def flags(N, L, geo, col):
    """Big slabs of sandstone, each of its own shade, dark joints."""
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.011
    br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = 1.24, 0.62
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (1.10, 1.06, 1.02, 1), (0.80, 0.77, 0.76, 1)
    br.inputs["Mortar"].default_value = (0.48, 0.44, 0.42, 1)
    L.new(geo.outputs["Position"], br.inputs["Vector"])
    m = N.new("ShaderNodeMixRGB")
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, m.inputs[1])
    L.new(br.outputs["Color"], m.inputs[2])
    return m.outputs[0]


def bricks(N, L, geo, col):
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    br = N.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value, br.inputs["Mortar Size"].default_value = 1.0, 0.016
    br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = 0.42, 0.14
    br.inputs["Color1"].default_value, br.inputs["Color2"].default_value = (1.12, 1.08, 1.04, 1), (0.80, 0.76, 0.76, 1)
    br.inputs["Mortar"].default_value = (0.62, 0.60, 0.58, 1)
    L.new(mp.outputs["Vector"], br.inputs["Vector"])
    m = N.new("ShaderNodeMixRGB")
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, m.inputs[1])
    L.new(br.outputs["Color"], m.inputs[2])
    return m.outputs[0]


def materials(time):
    lit, night = time != "day", time == "night"
    air = {"day": ((0.74, 0.82, 0.90), 1100), "evening": ((0.90, 0.58, 0.42), 520), "night": ((0.090, 0.070, 0.170), 620)}[time]
    M = Materials(*air)
    make = M.make
    make("square", (0.440, 0.285, 0.215), rough=0.80, vary=0.10, scale=0.8, extra=both(flags, patches(3.2, (0.84, 0.83, 0.84), (1.12, 1.10, 1.06), 5.0)))
    make("roof", (0.700, 0.715, 0.735), rough=0.34, vary=0.05, scale=0.5, streaks=0.10)
    make("roof2", (0.560, 0.575, 0.600), rough=0.38, vary=0.05)
    for n in ("roof", "roof2"):
        M[n].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55
    make("cream", (0.820, 0.735, 0.560), vary=0.05, scale=0.5, streaks=0.10)
    make("rose", (0.800, 0.420, 0.370), vary=0.06, scale=0.4, streaks=0.12)
    make("maroon", (0.360, 0.050, 0.050), vary=0.08, scale=1.0)
    make("s_maroon2", (0.300, 0.030, 0.040), vary=0.05)
    make("terracotta", (0.560, 0.215, 0.110), vary=0.12, scale=1.2)
    make("terracotta2", (0.700, 0.315, 0.170), vary=0.10, scale=1.5)
    make("tiles", (0.840, 0.830, 0.780), rough=0.30, vary=0.04, extra=diamonds(0.34, (0.030, 0.255, 0.130)))
    make("tiles2", (0.060, 0.300, 0.170), rough=0.30, vary=0.06, extra=diamonds(0.26, (0.020, 0.030, 0.030)))
    make("brick", (0.520, 0.170, 0.095), vary=0.10, scale=1.0, extra=bricks)
    make("brick2", (0.560, 0.220, 0.130), vary=0.14, scale=0.8, streaks=0.2)
    make("red_stone", (0.500, 0.200, 0.150), vary=0.10, scale=0.8, streaks=0.12)
    make("marble", (0.800, 0.780, 0.740), rough=0.35, vary=0.05, scale=1.0)
    make("marble2", (0.680, 0.650, 0.610), rough=0.4, vary=0.06, scale=1.0)
    make("gold", (0.900, 0.610, 0.130), rough=0.22, vary=0.04, emit=(1.0, 0.66, 0.20) if lit else None, power=0.25)
    M["gold"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.35
    make("inner", (0.250, 0.120, 0.080) if not lit else (0.620, 0.330, 0.160), vary=0.12)
    make("door", (0.240, 0.090, 0.040), rough=0.5, vary=0.12)
    make("door2", (0.380, 0.150, 0.060), rough=0.5, vary=0.12)
    make("shutter", (0.060, 0.270, 0.200), rough=0.5, vary=0.10)
    make("shutter2", (0.090, 0.370, 0.270), rough=0.5, vary=0.08)
    make("shutter3", (0.110, 0.230, 0.390), rough=0.5, vary=0.10)
    make("louvre", (0.050, 0.180, 0.140), rough=0.6, vary=0.10)
    make("glass", (0.080, 0.105, 0.125), rough=0.12, vary=0.2)
    make("bars2", (0.050, 0.180, 0.140), vary=0.05)
    make("warm", (0.9, 0.60, 0.30), emit=(1.0, 0.52, 0.17), power=0.62 if night else 0.75)
    for n, c in (("house1", (0.800, 0.560, 0.220)), ("house2", (0.560, 0.630, 0.560)), ("house3", (0.740, 0.390, 0.290)), ("house4", (0.420, 0.560, 0.640))):
        make(n, c, vary=0.10, scale=0.4, streaks=0.26, extra=patches(3.0, (0.82, 0.80, 0.78), (1.08, 1.07, 1.05), 5.0))
    make("iron", (0.045, 0.060, 0.055), rough=0.5, vary=0.1)
    make("brass", (0.760, 0.500, 0.150), rough=0.24, vary=0.06)
    make("steel", (0.600, 0.615, 0.640), rough=0.28, vary=0.06)
    make("dark", (0.030, 0.028, 0.030), rough=0.45, vary=0.1)
    make("black", (0.022, 0.022, 0.026), rough=0.5)
    make("ink", (0.025, 0.020, 0.022), rough=0.8, vary=0.0)
    make("soot", (0.060, 0.045, 0.040), vary=0.1)
    make("gilt", (0.860, 0.600, 0.160), rough=0.26, vary=0.05)
    make("globe", (0.94, 0.92, 0.86), rough=0.3, vary=0.02, emit=(1.0, 0.76, 0.42) if lit else None, power=5.0)
    make("bulb", (0.95, 0.85, 0.6), emit=(1.0, 0.74, 0.36), power=9.0)
    make("white", (0.90, 0.88, 0.82), vary=0.02)
    make("flame", (1.0, 0.70, 0.3), emit=(1.0, 0.52, 0.14), power=9.0)
    make("lan_r", (0.90, 0.20, 0.14), vary=0.03, emit=(1.0, 0.16, 0.08) if lit else None, power=2.4)
    make("lan_y", (0.95, 0.66, 0.14), vary=0.03, emit=(1.0, 0.56, 0.10) if lit else None, power=2.2)
    make("lan_b", (0.20, 0.45, 0.85), vary=0.03, emit=(0.14, 0.42, 1.0) if lit else None, power=2.4)
    make("lan_g", (0.16, 0.62, 0.36), vary=0.03, emit=(0.10, 0.80, 0.34) if lit else None, power=2.0)
    make("paper", (0.880, 0.820, 0.690), vary=0.04, scale=3.0, emit=(0.88, 0.80, 0.66) if night else None, power=0.12)
    make("clay", (0.620, 0.300, 0.170), vary=0.10, scale=5.0)
    make("clay2", (0.440, 0.210, 0.130), vary=0.14, scale=5.0)
    make("coal", (0.10, 0.04, 0.03), emit=(1.0, 0.24, 0.05), power=2.0)
    make("tea", (0.480, 0.240, 0.100), rough=0.2, vary=0.02)
    make("cane", (0.620, 0.430, 0.210), vary=0.16, scale=5.0)
    make("wood2", (0.280, 0.150, 0.075), vary=0.2, scale=4.0)
    make("wood3", (0.420, 0.270, 0.150), vary=0.15, scale=4.0)
    make("wood4", (0.600, 0.330, 0.130), rough=0.4, vary=0.15, scale=5.0)
    make("letters", (0.97, 0.90, 0.62), rough=0.5, vary=0.0, emit=(0.97, 0.88, 0.58) if lit else None, power=0.6)
    make("letters_back", (0.060, 0.120, 0.330), rough=0.5, vary=0.05)
    make("letters_dark", (0.050, 0.045, 0.050), rough=0.5, vary=0.0)
    make("chalk", (0.840, 0.820, 0.780), vary=0.05, scale=2.0)
    for n, c in (("red", (0.580, 0.060, 0.065)), ("yellow", (0.820, 0.540, 0.080)), ("orange", (0.780, 0.300, 0.050)), ("blue", (0.090, 0.260, 0.540))):
        make("powder_" + n, c, vary=0.10, scale=3.0)
    for n, c in (("red", (0.760, 0.020, 0.045)), ("yellow", (0.980, 0.690, 0.030)), ("orange", (0.960, 0.330, 0.015)), ("white", (0.900, 0.880, 0.820)), ("pink", (0.900, 0.300, 0.440))):
        make("f_" + n, c, rough=0.7, vary=0.12, scale=9.0)
    for n, c in (("w", (0.900, 0.870, 0.790)), ("b", (0.300, 0.110, 0.040)), ("y", (0.930, 0.620, 0.120)), ("g", (0.560, 0.680, 0.300))):
        make("sweet_" + n, c, rough=0.35, vary=0.05, scale=6.0)
    make("taxi", (0.960, 0.640, 0.030), rough=0.22, vary=0.03)
    make("gamcha", (0.7, 0.1, 0.1), extra=checks((0.700, 0.050, 0.060), (0.860, 0.800, 0.720)))
    make("coat1", (0.560, 0.330, 0.190), rough=0.7, vary=0.08, scale=3.0)
    make("notch", (0.090, 0.070, 0.065), rough=0.5, vary=0.1)
    make("horn", (0.340, 0.290, 0.240), rough=0.4, vary=0.15, scale=4.0)
    make("caramel", (0.560, 0.330, 0.150), rough=0.7, vary=0.12, scale=6.0)
    make("caramel2", (0.400, 0.210, 0.090), rough=0.7, vary=0.12, scale=6.0)
    make("pigeon", (0.380, 0.400, 0.450), rough=0.6, vary=0.15, scale=9.0)
    make("pigeon2", (0.150, 0.230, 0.240), rough=0.5, vary=0.15, scale=9.0)
    make("bark", (0.220, 0.165, 0.120), vary=0.25, scale=3.0)
    for n, c in (("palmbark", (0.300, 0.245, 0.180)), ("palmbark2", (0.235, 0.190, 0.140)), ("frond", (0.085, 0.240, 0.050)), ("frond2", (0.140, 0.310, 0.070)), ("frond3", (0.420, 0.300, 0.120)), ("coconut", (0.180, 0.320, 0.070)), ("coconut2", (0.480, 0.330, 0.110))):
        make(n, c, vary=0.22, scale=1.5)
    for n, c in (("leaf1", (0.070, 0.205, 0.045)), ("leaf2", (0.050, 0.155, 0.042)), ("leaf3", (0.130, 0.270, 0.060))):
        make(n, c, vary=0.32, scale=0.6)
    for n, c in (("skin1", (0.600, 0.370, 0.260)), ("skin2", (0.420, 0.225, 0.130)), ("skin3", (0.290, 0.150, 0.085)), ("skin4", (0.170, 0.090, 0.055)), ("skin6", (0.350, 0.185, 0.105)), ("hair1", (0.026, 0.020, 0.020)), ("hair2", (0.110, 0.060, 0.032)),
                 ("hair3", (0.340, 0.200, 0.090)), ("hair4", (0.580, 0.570, 0.550)), ("denim", (0.110, 0.180, 0.320)), ("khaki", (0.430, 0.340, 0.220)), ("straw", (0.700, 0.500, 0.250)), ("felt", (0.620, 0.450, 0.220)), ("s_palms", (0.05, 0.42, 0.52)),
                 ("s_red", (0.730, 0.035, 0.050)), ("s_blue", (0.040, 0.220, 0.700)), ("s_white", (0.870, 0.850, 0.800)), ("s_cream", (0.840, 0.740, 0.540)), ("s_yellow", (0.950, 0.640, 0.045)), ("s_teal", (0.025, 0.430, 0.430)), ("s_pink", (0.880, 0.170, 0.400)),
                 ("s_green", (0.040, 0.360, 0.130)), ("s_navy", (0.040, 0.070, 0.230)), ("s_wine", (0.300, 0.025, 0.060)), ("s_orange", (0.930, 0.330, 0.030)), ("s_black", (0.030, 0.030, 0.036)), ("sari_violet", (0.360, 0.080, 0.460)), ("gold2", (0.830, 0.540, 0.110))):
        make(n, c, rough=0.72, vary=0.08, scale=3.0)
    return M


def lights(time, posts, porch, hall_, shops, tea, flames, fire):
    gold = (1.0, 0.68, 0.36)
    if time == "day":                                                             # morning sun from the left, straight onto the front
        heaven((1.0, 0.93, 0.82), (0.40, 0.60, 0.95), 0.72)
        light("sun", "SUN", (0, 0, 50), 4.2, (1.0, 0.90, 0.72), aim=(0.58, 0.66, 49.46)).data.angle = math.radians(0.8)
        for p in hall_[1:4]:
            light("hall", "POINT", p, 260, (1.0, 0.94, 0.86), 1.0).visible_glossy = False
        for x, y in ((at(372, 14.8), 14.8), (at(92, 13.8), 13.8), (at(1858, 13.6), 13.6)):    # shade of the awnings
            light("fill", "SPOT", (x * 0.72, y - 5.0, 2.9), 420, (1.0, 0.95, 0.88), 1.0, (x, y, 1.3), 46).visible_glossy = False
        return
    if time == "evening":
        heaven((1.0, 0.56, 0.34), (0.42, 0.32, 0.60), 0.58)
        light("sun", "SUN", (0, 0, 50), 3.5, (1.0, 0.52, 0.24), aim=(-0.74, 0.66, 49.74)).data.angle = math.radians(1.6)
        k, wall_ = 0.42, 0.20
    else:
        heaven((0.200, 0.130, 0.260), (0.050, 0.050, 0.170), 0.62)
        light("moon", "SUN", (0, 0, 50), 0.35, (0.58, 0.68, 1.0), aim=(0.42, 0.62, 49.34)).data.angle = math.radians(2)
        k, wall_ = 1.0, 1.0
    y0 = T[1] - 5.6
    for u, c in ((-11, (1.0, 0.44, 0.40)), (-4, (1.0, 0.74, 0.42)), (4, (1.0, 0.74, 0.42)), (11, (1.0, 0.44, 0.40))):
        light("front", "SPOT", (u, y0, 0.5), wall_ * 2600, c, 1.0, (u * 0.85, T[1], 7.0), 84).visible_glossy = False
        light("roof", "SPOT", (u * 1.15, y0 - 5.0, 0.6), wall_ * 6500, (0.72, 0.62, 1.0) if abs(u) > 5 else (1.0, 0.80, 0.58), 1.2, (u * 0.35, T[1] + 4, 13.0), 46).visible_glossy = False
    for p in porch:
        low = p.z > 4
        light("porch", "POINT", (p.x, p.y + (0.3 if low else -0.3), p.z), k * (210 if low else 150), gold, 0.3).visible_glossy = False
    for p in hall_:
        light("hall", "POINT", (p.x, p.y, p.z - 0.6), k * 260, gold, 0.3).visible_glossy = False
    light("hallfront", "SPOT", (-20, 24, 0.6), wall_ * 2600, (1.0, 0.66, 0.48), 1.2, (-22, 34, 4), 90).visible_glossy = False
    light("shrine", "SPOT", (20, 31, 0.6), wall_ * 3000, (1.0, 0.62, 0.34), 1.0, (23, 40, 6), 70).visible_glossy = False
    for p in posts:
        light("post", "POINT", (p.x, p.y - 0.22, p.z - 0.1), k * 100, gold, 0.16)
    for p in shops:
        light("shop", "POINT", p, k * 70, gold, 0.4).visible_glossy = False
    for x, y, z, w in ((at(372, 14.8), 13.7, 2.35, 130), (at(92, 13.8), 12.7, 2.35, 120), (at(1858, 13.6), 12.6, 2.2, 90), (at(1604, 14.8), 13.2, 2.9, 110), (at(1246, 14.5), 11.8, 3.6, 170)):
        light("stall", "POINT", (x, y, z), k * w, (1.0, 0.80, 0.54), 0.3).visible_glossy = False
    for p in flames[::4]:
        light("diya", "POINT", (p.x, p.y - 0.1, p.z + 0.3), 10 * k + 4, (1.0, 0.50, 0.18), 0.1).visible_glossy = False
    light("fire", "POINT", fire, 14, (1.0, 0.36, 0.10), 0.1).visible_glossy = False
    light("crowd", "SPOT", (0, 7.5, 9.5), k * 1000, (1.0, 0.80, 0.58), 1.6, (0, 15.0, 0), 100).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), {"evening": 1000, "night": 800}[time], (1.0, 0.82, 0.66), 2.2, (0, 8.5, 0), 112).visible_glossy = False


def main():
    global BENGALI
    a = sys.argv[1:]
    time = a[0]
    lit, night = time != "day", time == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "--bengali" in opt:
        BENGALI = bpy.data.fonts.load(opt["--bengali"])
    mats = materials(time)
    b = Builder()
    r = random.Random(8)
    b._add("square", [(-420, 0, 0), (420, 0, 0), (420, -420, 0), (-420, -420, 0)], [(0, 1, 2, 3)])
    porch, lines = temple(b, mats, r, lit)
    hall_ = hall(b, r, lit)
    wall(b, r, 12.9, 33.0, 35.5)
    brick_shrine(b, r, 23.0, 43.0, 1.0)
    shops = town_house(b, mats, random.Random(3), -20.0, 23.5, 30, 11.5, 2, "house1", lit, ("SAREES", "BOOKS", "TABLA"))
    shops += town_house(b, mats, random.Random(5), 21.4, 25.0, -30, 11.5, 2, "house4", lit, ("SWEETS", "BRASS", "SAREES"), "shutter3")
    shops += town_house(b, mats, random.Random(6), -34.0, 30.0, 20, 12, 1, "house2", lit, ("SPICES", "TEA", "MUSIC"))
    shops += town_house(b, mats, random.Random(7), 34.5, 31.0, -20, 12, 3, "house3", lit, ("SILK", "SHOES", "TOYS"))
    posts, tea, fire, flames = life(b, mats, time)
    sk = random.Random(12)
    for k in range(60):
        x, y = -150 + 5.2 * k + sk.uniform(-1.5, 1.5), sk.uniform(80, 130)
        if abs(x / y) > 0.10:
            w, h = sk.uniform(3, 7), sk.uniform(6, 15)
            b.box(("house1", "house2", "house3", "house4", "rose")[k % 5], x - w, x + w, -y - 6, -y, 0, h)
            for i in range(int(w / 1.3)):
                for j in range(int(h / 3)):
                    b.box("warm" if lit and sk.random() < 0.45 else "glass", x - w + 1.0 + 2.6 * i, x - w + 2.1 + 2.6 * i, -y, -y + 0.1, 1.2 + 3 * j, 2.7 + 3 * j)
    wires(b, r)
    leds = []
    if lit:
        for p, q, m in (((-13.5, 19.8, 7.0), (0.0, 20.5, 6.2), 5), ((0.0, 20.5, 6.2), (13.6, 21.5, 7.2), 5)):
            string_lights(b, [(p[0], -p[1], p[2]), (q[0], -q[1], q[2])], True, 0.55, 0.8)
            for i in range(1, m):
                t = i / m
                c = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t - 0.8 * 4 * t * (1 - t))
                boat_light(b, c[0], c[1], c[2] - 0.95, 0.72, ("lan_r", "lan_y", "lan_b", "lan_g")[(i + (m if p[0] < 0 else 0)) % 4])
        for line in lines:
            n = len(line)
            for i, p in enumerate(line):
                b.ball("bulb", p.x, -p.y, p.z, 0.075, 1, 6)
                leds.append((p, i / max(1, n - 1)))
    else:
        for p, q in (((-13.5, 19.8, 7.0), (0.0, 20.5, 6.2)), ((0.0, 20.5, 6.2), (13.6, 21.5, 7.2))):
            garland(b, (p[0], -p[1], p[2]), (q[0], -q[1], q[2]), 0.8, r, ("f_orange", "f_yellow"), 0.26, 6, 0.085)
    b.finish(mats, "b_")
    greens(b, mats)
    lights(time, posts, porch, hall_, shops, tea, flames, fire)
    name = "kolkata_" + time
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render(name + ("_part" + opt.get("--tag", "") if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.12, "night": 0.55}[time])
    if "--part" not in opt:
        edge = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda p, near, low_: [round(v) for v in canvas(p)] + [round(max(low_, near / p.y))]
        lamps = [dot(p, 560, 12.0) for p in posts] + [dot(p, 700, 9.0) for p in porch] + [dot(p, 480, 9.0) for p in hall_] if lit else []
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": lamps, "flames": [dot(p, 170, 5.0) for p in flames] if lit else [], "tea": dot(tea, 0, 0)[:2],
                       "leds": [dot(p, 90, 2.0) + [round(t, 3)] for p, t in leds], "edge": edge}, f)


if __name__ == "__main__":
    main()
