"""Backdrop for the matches in Namibia: the dry clay pan of Sossusvlei. Pale clay,
burst into plates, on it the black skeletons of camel thorn trees that died
centuries ago, all around the high red dunes with their sharp crests. At the edge
of the pan living camel thorns, one of them with the huge nest of the sociable
weavers. Before it a group of drummers with a marimba, a camp fire, a four-wheel
drive with a tent on its roof, oryx, ostriches and springbok. In the morning
balloons drift over the dunes; at night the Milky Way stands above them.
Drawn together for the game, not true to scale.

    /opt/bl/bin/python tools/stages/namibia.py day|evening|night [--scale S] [--samples N] [--part x0,x1,y0,y1] [--threads N]

Writes build/stages/namibia_<time>.png (transparent where the sky is) and
namibia_<time>_points.json (lamps, lower edge of the sky). paint.py adds the sky
and the brushwork.
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, disc, leaves  # noqa: E402
from copacabana import math_node, number, ramp_node, sheet, smooth_line, writing  # noqa: E402
from dojo import grow, limb, put, stone  # noqa: E402
from machu_picchu import fbm  # noqa: E402
from madagaskar import blades, look_at_viewer, mats_, patches, tube  # noqa: E402
from memphis import canvas, heaven  # noqa: E402
from sevilla import at, light, render  # noqa: E402
from sydney import sky_edge  # noqa: E402
import sydney  # noqa: E402

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
F = 1100.0


def crest(*pts):
    """Crest of a dune: (canvas column, distance, canvas row) -> points in the world."""
    return smooth_line([(at(px, y), y, 1.2 + (660 - row) * y / F) for px, y, row in pts], 26)


# every arm of a dune is a line of sand heaps; what stands out highest is the surface
DUNES = [crest((600, 900, 250), (548, 780, 292), (470, 660, 348), (410, 540, 412), (420, 440, 478), (520, 360, 542), (660, 300, 598), (790, 262, 646)),         # the big one, its arm comes down to the pan
         crest((600, 900, 250), (470, 930, 300), (330, 940, 338), (150, 950, 362), (-60, 930, 396), (-320, 900, 418)),
         crest((600, 900, 250), (700, 1040, 330), (880, 1200, 412), (1060, 1380, 468), (1240, 1560, 502)),
         crest((1800, 700, 300), (1852, 610, 338), (1900, 520, 392), (1884, 440, 448), (1780, 370, 510), (1650, 310, 572), (1530, 270, 640)),                       # on the right
         crest((1800, 700, 300), (1950, 740, 346), (2100, 720, 366), (2330, 680, 410), (2560, 650, 420)),
         crest((1800, 700, 300), (1660, 860, 416), (1500, 1040, 478), (1420, 1230, 508)),
         crest((-420, 330, 500), (-250, 310, 486), (-90, 285, 530), (40, 262, 580), (150, 240, 634)),                                                               # low ones at both edges
         crest((2120, 300, 590), (2240, 270, 560), (2400, 280, 530), (2620, 290, 510))]
FAR = [crest((980, 2100, 536), (1130, 2000, 486), (1210, 1900, 470), (1330, 2000, 512), (1480, 2100, 500), (1600, 2200, 530)),
       crest((1210, 1900, 470), (1290, 1700, 520), (1400, 1560, 566)),
       crest((200, 1800, 400), (-100, 1900, 380), (-400, 1900, 400))]

BAND = (1610, 15.2)
TREES = [(318, 12.8, 6.9, 3, -0.10), (1752, 18.0, 6.6, 8, 0.10), (1236, 33.0, 6.2, 5, 0.06), (700, 41.0, 6.8, 11, -0.06), (1010, 62.0, 6.4, 13, 0.05), (1560, 47.0, 5.6, 17, -0.04),
         (480, 58.0, 5.8, 19, 0.07), (1400, 78.0, 6.6, 23, 0.0), (186, 50.0, 6.2, 29, 0.05), (860, 96.0, 6.4, 31, 0.03), (1890, 66.0, 6.0, 37, -0.05), (2200, 30.0, 6.6, 41, -0.08),
         (-180, 26.0, 6.4, 43, 0.08), (1150, 120.0, 6.0, 47, 0.0), (620, 120.0, 6.2, 53, 0.0), (1700, 105.0, 6.4, 59, 0.0), (330, 105.0, 6.0, 61, 0.0)]
FIRE = (655, 13.4)
CAR = (1180, 23.5)
SIGN = (150, 11.0)
LIVING = [(36, 36.0, 1.0, 0), (1985, 44.0, 1.05, 1), (-210, 60.0, 1.0, 1), (560, 168.0, 0.9, 0), (470, 176.0, 0.8, 1), (402, 160.0, 1.0, 2), (790, 190.0, 0.9, 2), (880, 200.0, 0.75, 0),
          (1330, 180.0, 0.9, 1), (1385, 172.0, 0.7, 0), (1480, 190.0, 1.0, 2), (1640, 176.0, 0.9, 0), (1735, 186.0, 0.8, 1), (1840, 170.0, 1.0, 2), (250, 150.0, 0.9, 1), (120, 158.0, 0.8, 2),
          (2180, 130.0, 1.0, 0), (2400, 120.0, 0.9, 1), (1090, 205.0, 0.8, 1)]


# ---------------------------------------------------------------------------
# the pan and the dunes
# ---------------------------------------------------------------------------
def heaps(X, Y, arms):
    """Surface of sand heaped up along the crests: steep on one side, gentler on the other."""
    P = np.concatenate(arms).astype(np.float32)
    h = P[:, 2]
    last = np.cumsum([len(a) for a in arms]) - 1
    on = np.arange(len(P)) + 1                                                         # the next point of the same crest
    on[last] = last
    back = np.arange(len(P)) - 1
    back[np.concatenate([[0], last[:-1] + 1])] += 1
    x, y = X.ravel().astype(np.float32), Y.ravel().astype(np.float32)
    z = np.zeros(len(x), np.float32)
    for i in range(0, len(x), 20000):
        dx, dy = x[i:i + 20000, None] - P[None, :, 0], y[i:i + 20000, None] - P[None, :, 1]
        d = np.sqrt(dx * dx + dy * dy) + 1e-3
        wide = 1.50 - 0.20 * (dx * 0.94 + dy * 0.34) / d                              # the wind comes from the left
        q = h * np.maximum(0, 1 - d / (wide * h)) ** 1.18
        k = q.argmax(1)
        best = q[np.arange(len(k)), k]
        for to in (on, back):                                                           # and the line between the points, else the crest gets teeth
            A, E = P[k], P[to[k]] - P[k]
            u, v = x[i:i + 20000] - A[:, 0], y[i:i + 20000] - A[:, 1]
            t = np.clip((u * E[:, 0] + v * E[:, 1]) / (E[:, 0] ** 2 + E[:, 1] ** 2 + 1e-6), 0, 1)
            u, v, c = u - t * E[:, 0], v - t * E[:, 1], A[:, 2] + t * E[:, 2]
            e = np.sqrt(u * u + v * v) + 1e-3
            best = np.maximum(best, c * np.maximum(0, 1 - e / ((1.50 - 0.20 * (u * 0.94 + v * 0.34) / e) * c)) ** 1.18)
        z[i:i + 20000] = best
    return z.reshape(X.shape)


def pan(X, Y):
    near = np.clip((Y - 9) / 20, 0, 1)
    return 0.05 * (fbm(X, Y, 6.0, 3, 3) - 0.5) + near * 0.30 * (fbm(X, Y, 26.0, 3, 5) - 0.5)


def g(x, y):
    return float(pan(np.array([float(x)]), np.array([float(y)]))[0])


def fan(c0, c1, dc, ys):
    """Grid that is as fine as the picture: columns of the canvas, lines across."""
    cols = np.arange(c0, c1 + dc, dc)
    Y = np.repeat(np.asarray(ys, float)[:, None], len(cols), 1)
    return (cols[None] - 960.0) * Y / F, Y


def terrain(mats, fine):
    for k, ys in enumerate((np.geomspace(1.35, 12, 230), np.geomspace(11.95, 190, 260))):
        X, Y = fan(-430, 2670, 9 if k == 0 else 6, ys)
        Z = pan(X, Y)
        veil = np.clip((fbm(X, Y, 9.0, 5, 21) - 0.50) * 4.2, 0, 1) * np.clip((Y - 8) / 14, 0.35, 1) + np.clip((Y - 110) / 70, 0, 1)
        sheet("pan%d" % k, mats["clay"], X, Y, Z, veil=np.clip(veil, 0, 1))
    dc = 2.0 if fine else 4.0
    X, Y = fan(-430, 2670, dc, np.concatenate([np.arange(150, 420, 1.5 * dc / 2), np.arange(420, 1660, 3.2 * dc / 2)]))
    H = heaps(X, Y, DUNES)
    soft = np.clip(H / 30, 0, 1)
    Z = H + soft * 5.0 * (fbm(X, Y, 95.0, 4, 41) - 0.5) * np.clip(1 - H / 320, 0, 1) + 0.6 * (fbm(X, Y, 18.0, 3, 42) - 0.5) * np.clip(H / 4, 0, 1)
    sheet("dunes", mats["dune"], X, Y, Z + np.where(H > 0.05, 0.25, -0.6), high=H / 300)
    X, Y = fan(-430, 2670, 2 * dc, np.arange(1500, 2500, 7.0))
    H = heaps(X, Y, FAR)
    sheet("far", mats["dune"], X, Y, H - 0.4, high=H / 300)


# ---------------------------------------------------------------------------
# trees and bushes
# ---------------------------------------------------------------------------
def joined(b, mat, p, q, r0, r1, n=8):
    """Like limb, its end rounded, so that no gap opens where the next one bends away."""
    limb(b, mat, p, q, r0, r1, n)
    if r1 > 0.02:
        b.ball(mat, q[0], -q[1], q[2], r1 * 0.995, 1.0, max(8, n))


def branch(b, r, p, d, length, width, depth, mat, n=9):
    """A dead branch: it bends with every step, sheds stumps and ends in a broken point."""
    p, d = Vector(p), Vector(d).normalized()
    parts = 5 if depth > 2 else 4
    for k in range(parts):
        q = p + d * length / parts
        w = width * (1 - 0.11 * (k + 1))
        joined(b, mat, p, q, width * (1 - 0.11 * k), w, n)
        if k and r.random() < (0.72 if depth > 1 else 0.60):                             # stump or twig at the side
            a = r.uniform(0, 6.3)
            s = (d * 0.45 + Vector((math.cos(a), math.sin(a), r.uniform(-0.1, 0.8)))).normalized()
            m = q + s * length * r.uniform(0.14, 0.34)
            limb(b, mat, q, m, w * 0.42, w * 0.20, 6)
            if r.random() < 0.6:
                s = (s + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.3, 0.9))) * 0.7).normalized()
                limb(b, mat, m, m + s * length * r.uniform(0.12, 0.34), w * 0.20, 0.006, 5)
        p = q
        d = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.55, 0.75))) * 0.44).normalized()
    w = width * 0.45
    if depth == 0:
        limb(b, mat, p, p + (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.6, 0.6))) * 0.5) * length * 0.35, w, 0.005, 5)
        return
    a = r.uniform(0, 6.3)
    k = 3 if depth > 2 and r.random() < 0.6 else 2
    for i in range(k):
        c = a + 2 * math.pi * i / k + r.uniform(-0.5, 0.5)
        side = Vector((math.cos(c), math.sin(c) * 0.8, r.uniform(-0.15, 0.55)))
        branch(b, r, p, d * r.uniform(0.35, 0.8) + side * r.uniform(0.6, 1.0), length * r.uniform(0.62, 0.86), width * r.uniform(0.46, 0.58), depth - 1, mat, max(5, n - 1))


def dead_tree(b, px, y, h, seed, lean):
    r = random.Random(seed)
    x, z = at(px, y), g(at(px, y), y)
    w = 0.035 * h
    for k in range(6):                                                                     # roots laid bare by the wind
        a = 6.28 * k / 6 + r.uniform(-0.4, 0.4)
        e = r.uniform(0.55, 1.25)
        limb(b, "dead", (x, y, z + 0.30), (x + 0.55 * e * math.cos(a), y + 0.55 * e * math.sin(a), z + 0.05), w * 0.62, w * 0.34, 7)
        limb(b, "dead", (x + 0.55 * e * math.cos(a), y + 0.55 * e * math.sin(a), z + 0.05), (x + e * 1.3 * math.cos(a + 0.3), y + e * 1.3 * math.sin(a + 0.3), z - 0.05), w * 0.34, w * 0.1, 6)
    p = Vector((x, y, z - 0.15))
    d = Vector((lean, 0, 1)).normalized()
    for k in range(4):
        q = p + d * h * 0.072
        joined(b, "dead", p, q, w * (1.35 - 0.13 * k), w * (1.22 - 0.13 * k), 14)
        p, d = q, (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0.2)) * 0.16).normalized()
    a = r.uniform(0, 6.3)
    for i in range(3):
        c = a + 2.1 * i + r.uniform(-0.3, 0.3)
        branch(b, r, p - d * 0.1, d * r.uniform(0.7, 1.1) + Vector((math.cos(c), 0.7 * math.sin(c), 0.1)) * r.uniform(0.55, 0.9), h * r.uniform(0.25, 0.33), w * r.uniform(0.62, 0.80), 3, "dead")


def fallen(b, px, y, length, turn, seed):
    r = random.Random(seed)
    x = at(px, y)
    a = math.radians(turn)
    branch(b, r, (x, y, g(x, y) + 0.12), (math.cos(a), math.sin(a), 0.05), length * 0.6, 0.15, 1, "dead")


def living_tree(mats, k):
    """Camel thorn in leaf: flat crown, small grey-green leaves. Returns its meshes."""
    r = random.Random(70 + k)
    b, tips = Builder(), []
    p = Vector((0, 0, -0.2))
    d = Vector((r.uniform(-0.15, 0.15), 0, 1)).normalized()
    for _ in range(3):
        q = p + d * 0.75
        limb(b, "bark", p, q, 0.27, 0.23, 10)
        p, d = q, (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0.3)) * 0.15).normalized()
    for i in range(4):
        c = 1.6 * i + r.uniform(-0.3, 0.3)
        grow(b, r, p, d * 0.7 + Vector((math.cos(c), math.sin(c), 0.25)) * 0.85, 2.1, 0.16, 3, tips, 0.45, "bark")
    b.finish(mats, "living%d_" % k)
    wood = bpy.data.objects["living%d_bark" % k]
    me = wood.data
    bpy.data.objects.remove(wood)

    def shape(q):
        t = tips[q.randrange(len(tips))]
        a, e, s = q.uniform(0, 6.3), q.uniform(-0.5, 1.0), 0.72 * q.random() ** 0.5
        out = (math.cos(a) * math.sqrt(1 - e * e * 0.9), math.sin(a) * math.sqrt(1 - e * e * 0.9), e)
        return (t.x + out[0] * s * 1.25, t.y + out[1] * s * 1.25, t.z + out[2] * s * 0.50), out
    return [me, leaves("crown%d" % k, mats["thornleaf"], 5200, 0.105, shape, k), leaves("crownb%d" % k, mats["thornleaf2"], 3000, 0.105, shape, 9 + k)], max(t.z for t in tips)


def weaver_nest(b, mats, x, y, z):
    """Shared nest of many pairs: a thatched heap of straw hanging in the crown."""
    r = random.Random(4)
    for k in range(15):
        a, q = r.uniform(0, 6.3), r.uniform(0, 1.15)
        b.ball("hay", x + q * math.cos(a), -y + 0.7 * q * math.sin(a), z + 0.35 - 0.35 * q + r.uniform(-0.1, 0.1), r.uniform(0.50, 0.78), 0.72, 12)
    for k in range(26):
        a, q = r.uniform(0, 6.3), r.uniform(0.1, 1.35)
        b.cyl("dark", x + q * math.cos(a), -y + 0.7 * q * math.sin(a) + 0.1, z - 0.42, z - 0.1, 0.055, n=7)

    def straw(q):
        a, e, s = q.uniform(0, 6.3), q.uniform(-0.7, 1), 1.65
        return (x + s * math.cos(a) * math.sqrt(1 - e * e), y + 0.7 * s * math.sin(a) * math.sqrt(1 - e * e), z + 0.15 + 0.55 * e), (math.cos(a), math.sin(a), e)
    put(leaves("neststraw", mats["hay"], 2600, 0.12, straw, 5), 0, 0)


def plants(mats):
    r = random.Random(23)
    kinds = [living_tree(mats, k) for k in range(3)]
    for px, y, s, k in LIVING:
        x = at(px, y)
        for me in kinds[k][0]:
            put(me, x, y, g(x, y) + (0.4 if y > 140 else 0) - 0.1, s, r.uniform(0, 6.3) if y > 100 else 0.4 * k)
    b = Builder()
    x, y = at(LIVING[0][0], LIVING[0][1]), LIVING[0][1]
    weaver_nest(b, mats, x + 0.9, y - 1.0, g(x, y) + kinds[0][1] * 0.72)
    b.finish(mats, "nest_")
    tufts = [blades("tuft%d" % k, m, 90, h, 0.17, k) for k, (m, h) in enumerate((("blade", 0.42), ("blade2", 0.55), ("blade", 0.34)))]
    for _ in range(520):                                                                  # dry grass where the sand begins, only a little on the clay
        y = 30 + 150 * r.random() ** 0.6
        x = at(r.uniform(-380, 2620), y)
        if fbm(np.array([x]), np.array([y]), 17.0, 3, 61)[0] < (0.60 if y < 100 else 0.44):
            continue
        for _ in range(4):
            u, v = x + r.gauss(0, 0.9), y + r.gauss(0, 0.9)
            put(r.choice(tufts), u, v, g(u, v) - 0.02, r.uniform(0.9, 1.9) * (1.6 if y > 110 else 1), r.uniform(0, 6.3))
    for px, y, s in ((232, 13.6, 0.9), (1905, 15.0, 1.1), (1985, 13.0, 1.0), (-120, 12.5, 1.0), (1420, 27.0, 1.2), (560, 24.0, 1.1), (820, 30.0, 1.2), (2280, 14.0, 1.1)):
        x = at(px, y)
        for _ in range(5):
            u, v = x + r.gauss(0, 0.35), y + r.gauss(0, 0.3)
            put(r.choice(tufts), u, v, g(u, v) - 0.02, s * r.uniform(0.7, 1.25), r.uniform(0, 6.3))
    # nara: a thorny tangle without leaves, between its stems the pale green melons
    b = Builder()
    for px, y, s in ((1348, 52.0, 1.0), (880, 46.0, 0.9), (380, 84.0, 1.5), (1800, 92.0, 1.5), (2070, 24.0, 1.0), (-60, 34.0, 1.1)):
        x = at(px, y)
        z = g(x, y)
        for _ in range(150):
            a, q = r.uniform(0, 6.3), 1.35 * s * r.random() ** 0.5
            p = Vector((x + q * math.cos(a), y + 0.7 * q * math.sin(a), z))
            w = p + Vector((r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), r.uniform(0.35, 0.95) * s * (1.25 - q / (1.5 * s))))
            limb(b, "nara", p, w, 0.014, 0.006, 4)
        for _ in range(9):
            a, q = r.uniform(3.3, 6.1), r.uniform(0.5, 1.2) * s
            b.ball("melon", x + q * math.cos(a), -(y + 0.7 * q * math.sin(a)), z + 0.13, 0.12, 0.95, 8)
    b.finish(mats, "nara_")


# ---------------------------------------------------------------------------
# people
# ---------------------------------------------------------------------------
sydney.HANDS.update({"tall": ((0.13, 0.33, 1.14), (-0.13, 0.33, 1.20)), "big": ((0.20, 0.30, 1.28), (-0.20, 0.30, 1.10)), "marimba": ((0.26, 0.28, 1.04), (-0.18, 0.28, 1.02)),
                     "clap": ((0.05, 0.30, 1.30), (-0.05, 0.30, 1.28)), "rattle": ((0.24, 0.30, 1.42), (-0.24, 0.30, 1.22)), "lap": ((0.15, 0.36, 1.00), (-0.15, 0.36, 1.00)), "dance": ((0.36, 0.18, 1.52), (-0.34, 0.20, 1.30)),
                     "mug": ((0.10, 0.32, 1.24), (-0.24, 0.10, 0.86)), "look": ((0.24, 0.10, 0.84), (-0.10, 0.20, 1.66))})
NATIVE = {"skin1": "deep1", "skin2": "deep2", "skin3": "deep3", "skin4": "deep2", "hair1": "hair", "hair2": "hair", "hair3": "hair", "s_palms": "print1", "s_white": "print2", "s_pink": "print3"}


def folk(b, x, y, turn, r, does, guest=False, band=False, z=None, **k):
    """Visitors of the harbour stage; most of them at home here, in printed cloths."""
    plain = b._add
    swap = dict(NATIVE, black=r.choice(["print1", "print2", "print3", "s_yellow"])) if not guest else {"s_palms": "khaki", "s_pink": "khaki", "hair3": "hair1"}
    b._add = lambda m, *q, **w: plain(swap.get(m, m), *q, **w)
    sydney.visitor(b, x, y, turn, r, does, z=g(x, y) if z is None else z, band=band, **k)
    b._add = plain


def lady(b, x, y, turn, r, cloth, trim):
    """Festive dress of the Herero: wide skirt to the ground, puffed sleeves, the hat with two points like horns."""
    h, tone = r.uniform(0.97, 1.02), r.choice(["deep1", "deep2"])
    with b.push(x, -y, g(x, y), turn):
        for z0, z1, r0, r1 in ((0.02, 0.30, 0.47, 0.42), (0.30, 0.62, 0.42, 0.31), (0.62, 0.98, 0.31, 0.145)):
            b.cyl(cloth, 0, 0, z0 * h, z1 * h, r0 * h, r1 * h, 22)
        b.cyl(trim, 0, 0, 0.07 * h, 0.13 * h, 0.470 * h, 0.460 * h, 22)
        b.cyl(trim, 0, 0, 0.28 * h, 0.32 * h, 0.432 * h, 0.422 * h, 22)
        b.cyl(cloth, 0, 0, 0.96 * h, 1.18 * h, 0.145 * h, 0.180 * h, 14)
        b.cyl(cloth, 0, 0, 1.18 * h, 1.42 * h, 0.180 * h, 0.075 * h, 14)
        b.cyl(trim, 0, 0, 0.95 * h, 1.00 * h, 0.152 * h, 0.152 * h, 14)
        b.cyl(trim, 0, 0.012, 1.395 * h, 1.43 * h, 0.085 * h, 0.072 * h, 12)
        b.cyl(tone, 0, 0, 1.40 * h, 1.50 * h, 0.052 * h, n=8)
        b.ball(tone, 0, 0.012, 1.58 * h, 0.098 * h, 1.2, 12)
        for s in (-1, 1):
            b.ball("dark", s * 0.036 * h, 0.104 * h, 1.605 * h, 0.013 * h, 1, 6)
            b.ball(cloth, s * 0.205 * h, 0, 1.30 * h, 0.095 * h, 1.1, 10)
            tube(b, cloth, (s * 0.215 * h, 0.0, 1.27 * h), (s * 0.27 * h, 0.07 * h, 1.05 * h), 0.060 * h, 0.046 * h)
            tube(b, cloth, (s * 0.27 * h, 0.07 * h, 1.05 * h), (s * 0.07 * h, 0.25 * h, 1.02 * h), 0.046 * h, 0.036 * h)
            b.ball(tone, s * 0.05 * h, 0.27 * h, 1.02 * h, 0.042 * h, 1, 8)
            tube(b, cloth, (0, 0.03, 1.72 * h), (s * 0.16 * h, 0.05, 1.755 * h), 0.100 * h, 0.082 * h, 10)
            tube(b, cloth, (s * 0.16 * h, 0.05, 1.755 * h), (s * 0.31 * h, 0.07, 1.80 * h), 0.082 * h, 0.022 * h, 10)
        b.ball(cloth, 0, -0.01, 1.66 * h, 0.115 * h, 0.9, 12)
        b.cyl(trim, 0, 0.0, 1.635 * h, 1.665 * h, 0.117 * h, 0.117 * h, 14)


def drum(b, u, v, z, h, r0, r1, paint):
    """Carved drum with a skin held by pegs."""
    b.cyl("wood2", u, v, z, z + h, r1, r0, 18)
    b.cyl("hide", u, v, z + h, z + h + 0.025, r0 * 1.05, r0 * 1.02, 18)
    b.cyl("hide", u, v, z + h - 0.06, z + h, r0 * 1.02, r0 * 1.05, 18)
    for k in range(3):
        t = 0.28 + 0.20 * k
        w = r1 + (r0 - r1) * t
        b.cyl(paint[k % len(paint)], u, v, z + h * t, z + h * (t + 0.065), w * 1.015, w * 1.03, 18)
    for k in range(12):
        a = 2 * math.pi * k / 12
        b.bar("dark", (u + 1.02 * r0 * math.cos(a), v + 1.02 * r0 * math.sin(a), z + h - 0.10), (u + 1.14 * r0 * math.cos(a), v + 1.14 * r0 * math.sin(a), z + h - 0.045), 0.022)


def band(b, r):
    """Four drummers, a marimba and two who sing, on mats in front of the tree."""
    x0, y0 = at(*BAND), BAND[1]
    for k, (u, d, w, t, m) in enumerate(((-2.0, 0.1, 2.3, 4, "mat1"), (0.35, 0.0, 2.3, -3, "mat2"), (2.55, 0.15, 2.1, 6, "mat1"))):
        with b.push(x0 + u, -(y0 + d), g(x0 + u, y0 + d) + 0.03 + 0.004 * k, t):
            b.box(m, -w / 2, w / 2, -0.95, 0.95, 0, 0.018)
            for j in range(5):
                b.box("border" + str(1 + j % 2), -w / 2 + 0.05, w / 2 - 0.05, -0.86 + 0.40 * j, -0.79 + 0.40 * j, 0.018, 0.022)
    for u, d, kind in ((-2.45, 0.35, "tall"), (-1.45, 0.05, "big"), (-0.10, 0.40, "marimba"), (1.42, 0.05, "tall"), (2.35, 0.35, "tall"), (0.72, 1.15, "rattle"), (-0.95, 1.25, "clap"), (3.20, 0.9, "clap")):
        x, y = x0 + u, y0 + d
        t = look_at_viewer(x, y) + (6 if u < 0 else -6)
        folk(b, x, y, t, r, kind, band=True)
        with b.push(x, -y, g(x, y) + 0.03, t):
            if kind == "tall":
                drum(b, 0, 0.36, 0, 1.06, 0.175, 0.125, (["border1", "s_red", "border2"], ["border2", "s_teal", "border1"], ["s_red", "border1", "s_red"])[int(abs(u) * 10) % 3])
            elif kind == "big":
                drum(b, 0, 0.44, 0.10, 0.78, 0.37, 0.33, ["s_red", "border1", "border2"])
                for s in (-1, 1):
                    b.bar("wood", (s * 0.42, 0.44, 0.0), (s * 0.30, 0.44, 0.34), 0.07)
                    b.bar("wood", (s * 0.20, 0.30, 1.28 if s > 0 else 1.10), (s * 0.07, 0.50, 0.93 if s < 0 else 1.10), 0.022)
                    b.ball("hide", s * 0.07, 0.50, 0.93 if s < 0 else 1.10, 0.040, 1, 8)
            elif kind == "marimba":
                for s in (-1, 1):
                    for v in (0.34, 0.74):
                        b.bar("wood", (s * 0.66, v, 0), (s * 0.66, v, 0.86), 0.05)
                    b.bar("wood", (s * 0.66, 0.30, 0.80), (s * 0.66, 0.78, 0.80), 0.05)
                for v in (0.42, 0.66):
                    b.bar("wood", (-0.68, v, 0.84), (0.68, v, 0.84), 0.035)
                for k in range(13):
                    u_ = -0.63 + 0.105 * k
                    half = 0.25 - 0.008 * k
                    b.box("keys", u_ - 0.042, u_ + 0.042, 0.54 - half, 0.54 + half, 0.865, 0.895)
                    b.ball("gourd", u_, 0.54, 0.76 - 0.006 * (12 - k), 0.060 - 0.0016 * k, 1.5, 8)
                for s, q in ((1, 0.20), (-1, -0.30)):
                    b.bar("wood2", ((0.26 if s > 0 else -0.18), 0.28, 1.03), (q, 0.56, 0.93), 0.016)
                    b.ball("s_red", q, 0.56, 0.93, 0.034, 1, 8)
            elif kind == "rattle":
                b.ball("gourd", 0.24, 0.30, 1.56, 0.075, 1.15, 10)
                b.bar("wood", (0.24, 0.30, 1.40), (0.24, 0.30, 1.50), 0.025)
    return Vector((x0, y0 - 1.5, 2.4))


# ---------------------------------------------------------------------------
# animals
# ---------------------------------------------------------------------------
def legs4(b, mats4, s, front, back, top, w, hoof=0.05, cuff=None):
    """Four slim legs with knees: u of the front and hind pair, height of the belly."""
    for k, (u, kn) in enumerate(((front, 0.02), (back, -0.09))):
        for side in (-1, 1):
            du = 0.07 * side * (1 if k else -1)
            a, c, e = (u * s, side * w * s, top * s), ((u + kn + du) * s, side * w * s, top * 0.50 * s), ((u + du) * s, side * w * s, hoof * s)
            tube(b, mats4[0], a, c, 0.088 * s if k == 0 else 0.115 * s, 0.040 * s, 9)
            tube(b, mats4[1], c, e, 0.040 * s, 0.028 * s, 8)
            if cuff:
                b.ball(cuff, *c, 0.046 * s, 1.5, 8)
            b.cyl("dark", e[0], e[1], 0, hoof * 1.3 * s, 0.040 * s, 0.032 * s, 8)


def barrel(b, rings, coats, n=20):
    """Body of an animal along u. rings = (u, height, half width, half height), coats = (upto this angle from below, colour)."""
    P = [(u, a * math.sin(2 * math.pi * k / n), w - c * math.cos(2 * math.pi * k / n)) for u, w, a, c in rings for k in range(n)]
    F = {m: [] for _, m in coats}
    for i in range(len(rings) - 1):
        for k in range(n):
            below = min(k + 0.5, n - k - 0.5) * 360 / n
            F[next(m for upto, m in coats if below <= upto)].append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    for m, f in F.items():
        b._add(m, P, f, True)


def oryx(b, x, y, turn, s=1.0, graze=False, z=None):
    """Gemsbok: grey coat, black bands on flank and legs, black and white face, long straight horns. Looks along +u."""
    with b.push(x, -y, g(x, y) if z is None else z, turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        legs4(b, ("oryx_dark", "oryx_white"), s, 0.46, -0.50, 0.80, 0.13, cuff="oryx_dark")
        barrel(b, [(u * s, w * s, a * s, c * s) for u, w, a, c in ((-0.80, 1.06, 0.02, 0.03), (-0.76, 1.03, 0.13, 0.17), (-0.62, 0.99, 0.205, 0.245), (-0.40, 0.965, 0.225, 0.265), (-0.12, 0.945, 0.245, 0.285), (0.18, 0.95, 0.240, 0.290),
                                                                     (0.42, 0.985, 0.215, 0.290), (0.60, 1.03, 0.170, 0.260), (0.72, 1.07, 0.110, 0.180), (0.78, 1.09, 0.02, 0.03))], ((48, "oryx_white"), (78, "oryx_dark"), (181, "oryx")))
        poll = (1.02, 0.60) if graze else (0.98, 1.50)
        nose = (1.20, 0.24) if graze else (1.30, 1.30)
        tube(b, "oryx", q(0.56, 0, 1.08), q(poll[0], 0, poll[1] - 0.03), 0.190 * s, 0.100 * s, 12)
        tube(b, "oryx_dark", q(0.60, 0, 0.94), q(poll[0] + 0.03, 0, poll[1] - 0.10), 0.110 * s, 0.062 * s, 10)   # stripe of the throat
        b.ball("oryx_white", *q(poll[0] + 0.02, 0, poll[1] + 0.01), 0.108 * s, 1.0, 12)
        tube(b, "oryx_white", q(poll[0], 0, poll[1]), q(nose[0], 0, nose[1]), 0.100 * s, 0.058 * s, 10)
        mid = [poll[i] * 0.45 + nose[i] * 0.55 for i in (0, 1)]
        up = (poll[1] - nose[1]) * 0.20, (nose[0] - poll[0]) * 0.16
        tube(b, "oryx_dark", q(poll[0] + 0.03 + up[0], 0, poll[1] + 0.05), q(mid[0] + up[0] * 0.9, 0, mid[1] + 0.035 + up[1] * 0.4), 0.066 * s, 0.052 * s, 9)
        b.ball("oryx_dark", *q(*((nose[0] + 0.01, 0, nose[1]))), 0.050 * s, 0.9, 8)
        for side in (-1, 1):
            tube(b, "oryx_dark", q(poll[0] + 0.03, side * 0.075, poll[1] + 0.06), q(mid[0], side * 0.070, mid[1] - 0.05), 0.030 * s, 0.026 * s, 7)
            b.ball("dark", *q(poll[0] + 0.07, side * 0.092, poll[1] + 0.025), 0.018 * s, 1, 6)
            tube(b, "oryx", q(poll[0] - 0.05, side * 0.08, poll[1] + 0.04), q(poll[0] - 0.13, side * 0.20, poll[1] + 0.09), 0.042 * s, 0.018 * s, 8)
            back = (-0.62, 0.72) if not graze else (-0.86, 0.50)
            a, c = q(poll[0] - 0.01, side * 0.040, poll[1] + 0.08), q(poll[0] + back[0] * 0.95, side * 0.135, poll[1] + 0.08 + back[1])
            tube(b, "dark", a, c, 0.026 * s, 0.006 * s, 8)
        tube(b, "oryx_dark", q(-0.74, 0, 1.08), q(-0.86, 0.02, 0.72), 0.030 * s, 0.022 * s, 7)
        b.ball("oryx_dark", *q(-0.88, 0.02, 0.58), 0.060 * s, 2.4, 9)


def springbok(b, x, y, turn, s=1.0, graze=False):
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        legs4(b, ("buck", "buck"), s, 0.30, -0.32, 0.50, 0.085, 0.035)
        barrel(b, [(u * s, w * s, a * s, c * s) for u, w, a, c in ((-0.50, 0.68, 0.01, 0.02), (-0.46, 0.665, 0.08, 0.11), (-0.32, 0.64, 0.120, 0.150), (-0.05, 0.62, 0.135, 0.160), (0.22, 0.64, 0.125, 0.160), (0.40, 0.68, 0.080, 0.120), (0.46, 0.70, 0.01, 0.02))],
               ((58, "oryx_white"), (84, "oryx_dark"), (181, "buck")), 14)
        b.ball("oryx_white", *q(-0.45, 0, 0.66), 0.085 * s, 1.2, 9)
        poll, nose = ((0.66, 0.34), (0.76, 0.16)) if graze else ((0.58, 1.00), (0.76, 0.91))
        tube(b, "buck", q(0.34, 0, 0.72), q(poll[0], 0, poll[1]), 0.095 * s, 0.050 * s, 9)
        tube(b, "oryx_white", q(poll[0], 0, poll[1]), q(nose[0], 0, nose[1]), 0.056 * s, 0.030 * s, 8)
        for side in (-1, 1):
            p = [q(poll[0] - 0.01, side * 0.03, poll[1] + 0.04), q(poll[0] - 0.07, side * 0.09, poll[1] + 0.20), q(poll[0] - 0.03, side * 0.055, poll[1] + 0.33)]
            tube(b, "dark", p[0], p[1], 0.014 * s, 0.011 * s, 6)
            tube(b, "dark", p[1], p[2], 0.011 * s, 0.004 * s, 6)
            tube(b, "buck", q(poll[0] - 0.02, side * 0.045, poll[1] + 0.03), q(poll[0] - 0.10, side * 0.13, poll[1] + 0.09), 0.022 * s, 0.008 * s, 6)


def ostrich(b, x, y, turn, s=1.0, hen=False, runs=False, pecks=False):
    coat, wing = ("plume2", "plume2") if hen else ("plume", "oryx_white")
    with b.push(x, -y, g(x, y), turn):
        q = lambda u, v, w: (u * s, v * s, w * s)
        for side, du in ((-1, 0.30 if runs else 0.05), (1, -0.34 if runs else -0.06)):
            hip, knee, foot = (0.0, side * 0.13, 1.18), (0.10 + du * 0.4, side * 0.12, 0.72), (du, side * 0.12, 0.06 + (0.25 if runs and du < 0 else 0))
            tube(b, "bare", q(*hip), q(*knee), 0.105 * s, 0.050 * s, 9)
            tube(b, "bare", q(*knee), q(*foot), 0.045 * s, 0.032 * s, 8)
            tube(b, "bare", q(foot[0] - 0.02, foot[1], foot[2]), q(foot[0] + 0.17, foot[1], foot[2] - 0.03), 0.034 * s, 0.022 * s, 7)
        for u, w, k in ((-0.30, 1.30, 0.27), (-0.10, 1.34, 0.335), (0.12, 1.34, 0.32), (0.30, 1.36, 0.22)):
            b.ball(coat, *q(u, 0, w), k * s, 0.92, 14)
        for side in (-1, 1):
            b.ball(wing, *q(-0.26, side * 0.25, 1.24), 0.17 * s, 0.85, 10)
        for k in range(5):
            b.ball(wing, *q(-0.55 - 0.03 * k, 0.05 * (k - 2), 1.40 + 0.06 * (k % 3)), 0.12 * s, 1.1, 9)
        neck = [(0.38, 1.44), (0.56, 1.62), (0.58, 1.92), (0.60, 2.20)] if not pecks else [(0.38, 1.40), (0.68, 1.30), (0.84, 0.86), (0.92, 0.34)]
        for k, ((u0, z0), (u1, z1)) in enumerate(zip(neck, neck[1:])):
            tube(b, "bare" if k else coat, q(u0, 0, z0), q(u1, 0, z1), (0.085 - 0.018 * k) * s, (0.060 - 0.010 * k) * s, 8)
        u, w = neck[-1]
        b.ball("bare", *q(u + 0.02, 0, w + 0.02), 0.068 * s, 0.9, 9)
        tube(b, "gourd", q(u + 0.05, 0, w), q(u + 0.18, 0, w - 0.02), 0.030 * s, 0.014 * s, 6)


def crow(b, u, v, z, turn, s=1.0):
    """Pied crow: black with a white breast and collar."""
    with b.push(u, v, z, turn):
        tube(b, "black", (-0.27 * s, 0, 0.10 * s), (-0.02 * s, 0, 0.17 * s), 0.016 * s, 0.070 * s, 8)
        b.ball("oryx_white", 0.05 * s, 0, 0.17 * s, 0.078 * s, 1.1, 9)
        b.ball("black", 0.12 * s, 0, 0.275 * s, 0.050 * s, 1, 8)
        tube(b, "black", (0.15 * s, 0, 0.275 * s), (0.235 * s, 0, 0.262 * s), 0.018 * s, 0.005, 6)
        for k in (-0.03, 0.03):
            tube(b, "dark", (0.03 * s, k * s, 0), (0.03 * s, k * s, 0.11 * s), 0.008, n=5)


def skull(b, u, v, z, turn):
    """Bleached skull of an oryx."""
    with b.push(u, v, z, turn):
        tube(b, "bone", (0, 0.02, 0.25), (0, 0.13, 0.02), 0.082, 0.040, 10)
        for s in (-1, 1):
            b.ball("dark", s * 0.058, 0.085, 0.235, 0.028, 1, 8)
            tube(b, "horn", (s * 0.035, -0.02, 0.29), (s * 0.20, -0.30, 1.05), 0.026, 0.006, 8)


# ---------------------------------------------------------------------------
# things
# ---------------------------------------------------------------------------
def lantern(b, u, v, z, lit, s=1.0):
    """Paraffin lamp with a wire handle. Returns the place of its flame."""
    b.cyl("lamp_red", u, v, z, z + 0.075 * s, 0.082 * s, 0.070 * s, 14)
    b.ball("glow" if lit else "lampglass", u, v, z + 0.17 * s, 0.066 * s, 1.15, 12)
    b.cyl("lamp_red", u, v, z + 0.245 * s, z + 0.30 * s, 0.050 * s, 0.026 * s, 12)
    for k in (-1, 1):
        b.bar("steel", (u + k * 0.078 * s, v, z + 0.05 * s), (u + k * 0.070 * s, v, z + 0.29 * s), 0.012 * s)
        b.bar("steel", (u + k * 0.070 * s, v, z + 0.29 * s), (u + k * 0.03 * s, v, z + 0.42 * s), 0.008 * s)
    b.bar("steel", (u - 0.03 * s, v, z + 0.42 * s), (u + 0.03 * s, v, z + 0.42 * s), 0.008 * s)
    return Vector((u, -v, z + 0.18 * s))


def wheel(b, u, v, z, side, R=0.40):
    b.extrude("tyre", disc(R, 26), v - 0.13, v + 0.13, u, z)
    b.extrude("steel", disc(R * 0.56, 18), v + side * 0.10 - 0.04, v + side * 0.10 + 0.045, u, z)
    for k in range(6):
        a = k * math.pi / 3
        b.extrude("dark", disc(R * 0.09, 8), v + side * 0.145 - 0.01, v + side * 0.145 + 0.01, u + 0.34 * R * math.cos(a), z + 0.34 * R * math.sin(a))


def car(b, x, y, turn, lit):
    """Old four-wheel drive, own design; on its rack a tent is folded out. Front towards +u."""
    with b.push(x, -y, g(x, y), turn):
        for u in (-1.42, 1.42):
            for side in (-1, 1):
                wheel(b, u, side * 0.74, 0.40, side)
        body = [(-2.20, 0.58), (-1.98, 0.58), (-1.94, 0.84), (-1.72, 0.96), (-1.12, 0.96), (-0.90, 0.84), (-0.86, 0.52), (0.88, 0.52), (0.92, 0.84), (1.14, 0.96), (1.70, 0.96), (1.90, 0.84), (1.95, 0.62), (2.22, 0.62), (2.24, 1.18), (0.86, 1.26), (-2.22, 1.26)]
        b.extrude("car", body, -0.84, 0.84)
        b.extrude("car2", [(-2.20, 1.26), (0.82, 1.26), (0.48, 1.92), (-2.14, 1.92)], -0.78, 0.78)
        b.box("car", -2.22, 2.10, -0.855, 0.855, 1.10, 1.16)
        for side in (-1, 1):
            v0, v1 = (0.775, 0.795) if side > 0 else (-0.795, -0.775)
            for o in ([(-2.02, 1.34), (-1.20, 1.34), (-1.20, 1.82), (-2.00, 1.82)], [(-1.06, 1.34), (-0.34, 1.34), (-0.34, 1.82), (-1.06, 1.82)], [(-0.22, 1.34), (0.64, 1.34), (0.41, 1.82), (-0.22, 1.82)]):
                b.extrude("pane", o, v0, v1)
            b.box("dark", -0.285, -0.275, side * 0.845 - 0.012, side * 0.845 + 0.012, 0.56, 1.25)
            b.box("dark", 0.79, 0.80, side * 0.845 - 0.012, side * 0.845 + 0.012, 0.56, 1.25)
            b.box("steel", 0.50, 0.62, side * 0.86 - 0.02, side * 0.86 + 0.02, 1.02, 1.05)
            b.box("dark", 0.60, 0.74, side * 1.0 - 0.06, side * 1.0 + 0.06, 1.34, 1.56)                       # mirror
        b._add("pane", [(0.80, -0.70, 1.31), (0.80, 0.70, 1.31), (0.515, 0.66, 1.86), (0.515, -0.66, 1.86)], [(0, 1, 2, 3), (3, 2, 1, 0)])
        b.box("dark", 2.24, 2.26, -0.46, 0.46, 0.84, 1.10)                                                    # grille
        for k in range(7):
            b.box("steel", 2.26, 2.27, -0.42 + 0.14 * k - 0.012, -0.42 + 0.14 * k + 0.012, 0.86, 1.08)
        for side in (-1, 1):
            tube(b, "glow" if lit else "lampglass", (2.22, side * 0.63, 0.97), (2.285, side * 0.63, 0.97), 0.105, 0.100, 16)
        for z_ in (0.58, 0.80, 1.14):                                                                         # bull bar
            tube(b, "dark", (2.44, -0.70, z_), (2.44, 0.70, z_), 0.032, n=8)
        for side in (-0.42, 0.42):
            tube(b, "dark", (2.44, side, 0.50), (2.44, side, 1.16), 0.032, n=8)
            tube(b, "dark", (2.20, side, 0.56), (2.44, side, 0.56), 0.030, n=8)
        tube(b, "tyre", (-2.24, 0.0, 1.10), (-2.44, 0.0, 1.10), 0.38, n=24)                                   # spare wheel
        tube(b, "steel", (-2.44, 0.0, 1.10), (-2.46, 0.0, 1.10), 0.20, n=16)
        for side in (-1, 1):                                                                                  # rack
            tube(b, "dark", (-2.10, side * 0.74, 2.04), (0.95, side * 0.74, 2.04), 0.020, n=6)
            for u in (-2.0, -1.0, 0.0, 0.42):
                tube(b, "dark", (u, side * 0.74, 1.90), (u, side * 0.74, 2.04), 0.016, n=6)
        for k in range(8):
            tube(b, "dark", (-2.06 + 0.42 * k, -0.74, 2.04), (-2.06 + 0.42 * k, 0.74, 2.04), 0.016, n=6)
        for k in range(3):                                                                                    # cans
            b.box("can", -2.02 + 0.22 * k, -1.84 + 0.22 * k, -0.62, -0.18, 2.06, 2.50)
        tent = "tentglow" if lit else "tent"
        b.box("dark", -1.25, 1.00, -0.70, 0.70, 2.06, 2.16)
        b.extrude(tent, [(-1.22, 2.16), (0.98, 2.16), (0.98, 2.62), (0.50, 3.10), (-0.74, 3.10), (-1.22, 2.62)], -0.66, 0.66)
        b.extrude("tentfly", [(-1.38, 2.66), (-0.78, 3.14), (0.54, 3.14), (1.14, 2.66), (1.14, 2.71), (0.56, 3.20), (-0.80, 3.20), (-1.38, 2.71)], -0.84, 0.84)
        b.extrude("net", [(-0.72, 2.28), (0.44, 2.28), (0.44, 2.78), (-0.72, 2.78)], 0.662, 0.672)
        b.box("tentfly", -0.155, -0.125, 0.672, 0.684, 2.28, 2.78)
        for s in (-0.17, 0.17):                                                                               # ladder
            b.bar("steel", (0.72 + s, 1.25, 0.0), (0.72 + s, 0.70, 2.14), 0.035)
        for k in range(8):
            t = 0.10 + 0.115 * k
            b.bar("steel", (0.55, 1.25 - 0.55 * t, 2.14 * t), (0.89, 1.25 - 0.55 * t, 2.14 * t), 0.030)
        for k, m in enumerate(("s_yellow", "s_teal")):                                                         # boards for the dunes
            b.extrude(m, [(-1.50 + 0.34 * k + c * 0.13, z_) for c, z_ in ((-1, 0.10), (1, 0.10), (1, 1.30), (0.6, 1.46), (-0.6, 1.46), (-1, 1.30))], 0.90 + 0.02 * k, 0.93 + 0.02 * k)
    a = math.radians(turn)
    return Vector((x - 0.1 * math.cos(a), y - 1.1, g(x, y) + 2.7)), Vector((x + 2.4 * math.cos(a), y - 2.4 * math.sin(a), g(x, y) + 0.97))


def camp_chair(b, x, y, turn, m):
    with b.push(x, -y, g(x, y), turn):
        for s in (-0.27, 0.27):
            b.bar("dark", (s, 0.24, 0.0), (s, -0.24, 0.60), 0.028)
            b.bar("dark", (s, -0.24, 0.0), (s, 0.24, 0.60), 0.028)
            b.bar("dark", (s, -0.22, 0.42), (s, -0.34, 0.98), 0.028)
            b.box(m, s - 0.035, s + 0.035, -0.24, 0.26, 0.59, 0.615)
        b.box(m, -0.26, 0.26, -0.22, 0.24, 0.395, 0.42)
        b._add(m, [(-0.27, -0.25, 0.54), (0.27, -0.25, 0.54), (0.27, -0.345, 0.98), (-0.27, -0.345, 0.98)], [(0, 1, 2, 3), (3, 2, 1, 0)])


def table(b, x, y, turn, lit):
    """Table with a cloth, drinks against the dust and something to eat."""
    with b.push(x, -y, g(x, y), turn):
        b.box("wood2", -0.92, 0.92, -0.38, 0.38, 0.70, 0.74)
        b.box("print2", -0.96, 0.96, -0.42, 0.42, 0.74, 0.752)
        b.box("print2", -0.96, 0.96, 0.415, 0.425, 0.42, 0.752)
        for k in range(9):
            b.box("s_red" if k % 2 else "border1", -0.94 + 0.21 * k, -0.84 + 0.21 * k, 0.425, 0.431, 0.44, 0.50)
        for s in (-0.8, 0.8):
            for v in (-0.3, 0.3):
                b.bar("wood", (s, v, 0), (s, v, 0.72), 0.05)
        for k, (u, v, m) in enumerate(((-0.62, 0.05, "bottle"), (-0.52, 0.16, "bottle2"), (-0.44, 0.02, "bottle"), (0.44, 0.1, "bottle2"))):
            b.cyl(m, u, v, 0.752, 0.93, 0.036, n=10)
            b.cyl(m, u, v, 0.93, 1.03, 0.034, 0.014, 10)
        for u in (-0.26, -0.14, 0.02, 0.58, 0.70):
            b.cyl("pane", u, 0.22, 0.752, 0.86, 0.026, 0.034, 10)
        b.cyl("wood2", 0.20, 0.06, 0.752, 0.78, 0.17, 0.19, 16)
        for k in range(7):
            b.ball(("orange", "melon", "s_red")[k % 3], 0.20 + 0.10 * math.cos(k * 0.9), 0.06 + 0.10 * math.sin(k * 0.9), 0.83 + 0.03 * (k == 6), 0.052, 1, 8)
    a = math.radians(turn)
    return lantern(b, x + 0.84 * math.cos(a), -y + 0.84 * math.sin(a), g(x, y) + 0.752, lit, 0.9)


def camp_fire(b, x, y, lit):
    r = random.Random(1)
    with b.push(x, -y, g(x, y)):
        for k in range(11):
            a = 2 * math.pi * k / 11
            b.ball("rock", 0.52 * math.cos(a), 0.52 * math.sin(a), 0.06, r.uniform(0.11, 0.16), 0.75, 8)
        for k in range(7):
            a = 2 * math.pi * k / 7 + 0.3
            b.bar("dark" if lit else "wood", (0.40 * math.cos(a), 0.40 * math.sin(a), 0.05), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.50), 0.085)
        b.cyl("dark", 0, 0, 0.0, 0.03, 0.44, 0.40, 14)
        if lit:
            for _ in range(16):
                a, q = r.uniform(0, 6.28), r.uniform(0.02, 0.24)
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 0.10, 0.12 + r.uniform(0.5, 1.15) * (1.2 - 2.4 * q), 0.12, 0.0, 7)
            for _ in range(7):
                a, q = r.uniform(3.5, 5.9), r.uniform(0.10, 0.26)
                b.cyl("flame2", q * math.cos(a), -q * math.sin(a), 0.10, 0.10 + r.uniform(0.30, 0.55) * (1.2 - 2.0 * q), 0.085, 0.0, 7)
        else:                                                                                                # the coffee pot of the morning
            b.cyl("steel", 0.0, 0.0, 0.52, 0.74, 0.11, 0.085, 14)
            b.bar("steel", (0.09, 0, 0.58), (0.19, 0, 0.72), 0.03)
            b.cyl("dark", 0, 0, 0.74, 0.77, 0.085, 0.03, 12)
    return Vector((x, y - 0.3, g(x, y) + 0.75))


def balloon(b, px, y, row, R, colours):
    """Hot-air balloon far over the dunes."""
    x, z = at(px, y), 1.2 + (660 - row) * y / F
    n, rows = 24, 16
    for k in range(n):
        P, Q = [], []
        for i in range(rows + 1):
            t = i / rows                                                                   # 0 = top, 1 = mouth
            q = R * math.sqrt(max(0, 1 - (2 * t / 1.25 - 1) ** 2)) if t < 0.72 else (R * math.sqrt(max(0, 1 - (2 * 0.72 / 1.25 - 1) ** 2))) * (1 - 0.80 * (t - 0.72) / 0.28)
            for j in (k, k + 1):
                a = 2 * math.pi * j / n
                P.append((x + q * math.cos(a), -(y + q * math.sin(a)), z + R * (1.25 - 2.25 * t)))
        for i in range(rows):
            Q.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        b._add(colours[k // 2 % len(colours)], P, Q, True)
    b.box("wood", x - 0.10 * R, x + 0.10 * R, -y - 0.10 * R, -y + 0.10 * R, z - 1.52 * R, z - 1.34 * R)
    for s in (-1, 1):
        b.bar("dark", (x + s * 0.09 * R, -y, z - 1.36 * R), (x + s * 0.18 * R, -y, z - 1.0 * R), 0.012 * R)


def sign(b, mats, x, y):
    """Boards of weathered wood on two stems; the skull of an oryx leans against it."""
    with b.push(x, -y, g(x, y), look_at_viewer(x, y) - 4):
        for u in (-1.02, 1.02):
            limb_p = [(u, 0.0, -0.2), (u + 0.05, 0.02, 0.55), (u - 0.03, 0.0, 1.34)]
            tube(b, "dead", limb_p[0], limb_p[1], 0.075, 0.066, 9)
            tube(b, "dead", limb_p[1], limb_p[2], 0.066, 0.045, 9)
        b.box("plank", -1.16, 1.16, 0.05, 0.10, 0.74, 1.12)
        b.box("plank2", -1.10, 1.12, 0.05, 0.10, 0.40, 0.70)
        writing(b, mats, "SOSSUSVLEI", 0.265, 0, 0.105, 0.835)
        writing(b, mats, "NAMIB · NAMIBIA", 0.170, 0, 0.105, 0.492)
        skull(b, 1.42, 0.22, 0.0, -14)


def life(b, mats, time):
    r = random.Random(37)
    lit = time != "day"
    lamps = {"small": []}
    for px, y, h, seed, lean in TREES:
        dead_tree(b, px, y, h, seed, lean)
    for px, y, n, t, s in ((840, 19.0, 2.4, 12, 1), (1420, 20.0, 2.2, 160, 2), (430, 27.0, 2.4, 25, 3), (2080, 16.0, 2.8, 170, 4), (-90, 17.0, 2.4, 15, 5), (1000, 44.0, 2.6, 8, 6)):
        fallen(b, px, y, n, t, s)
    sign(b, mats, at(*SIGN), SIGN[1])
    lamps["band"] = band(b, r)
    cx, cy = at(*CAR), CAR[1]
    lamps["tent"], lamps["front"] = car(b, cx, cy, 196, lit)
    # drinks beside the car
    tx, ty = at(1030, 19.0), 19.0
    lamps["small"].append(table(b, tx, ty, 6, lit))
    for dx, dy, t, m in ((-1.45, 0.35, 62, "s_green"), (1.40, 0.45, -58, "s_green")):
        camp_chair(b, tx + dx, ty + dy, t, m)
    folk(b, tx - 1.45, ty + 0.40, 58, r, "mug", True, sits=True)
    folk(b, tx + 0.25, ty + 0.95, look_at_viewer(tx, ty), r, "mug", True)
    b.box("s_blue", tx + 1.85, tx + 2.40, -ty - 0.2, -ty + 0.15, g(tx, ty), g(tx, ty) + 0.36)                 # cool box
    b.box("s_white", tx + 1.84, tx + 2.41, -ty - 0.21, -ty + 0.16, g(tx, ty) + 0.36, g(tx, ty) + 0.43)
    # round the fire
    fx, fy = at(*FIRE), FIRE[1]
    lamps["fire"] = camp_fire(b, fx, fy, lit)
    for dx, dy, t, guest in ((-1.60, 0.45, 76, False), (-1.00, 1.45, 148, False), (0.95, 1.50, -150, True), (1.65, 0.40, -76, False)):
        u, v = fx + dx, fy + dy
        z = g(u, v)
        with b.push(u, -v, z, t):
            b.cyl("dead2", 0, -0.02, 0, 0.44, 0.19, 0.18, 12)                                                # seats of dead wood
        folk(b, u, v, t, r, r.choice(["mug", "lap", "mug"]), guest, z=z - 0.02, sits=True)
    # the audience
    for px, y, n, guest in ((-250, 12.5, 3, False), (1330, 15.4, 2, False), (2010, 13.5, 3, True), (2380, 11.5, 2, False), (36, 15.5, 2, True)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.7, 0.95)
            d = y + r.uniform(-0.3, 0.3)
            folk(b, x, d, look_at_viewer(x, d) + r.uniform(-30, 30), r, r.choice(["clap", "cheer", "crossed", "point", "photo", "look", "", "clap"]), guest, child=r.random() < 0.22)
    for px, y, t, c, e in ((408, 14.6, 12, "dress1", "border1"), (474, 15.2, -10, "dress2", "border2"), (1932, 17.2, -24, "dress3", "border1")):
        lady(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, c, e)
    for px, y, t in ((1135, 15.2, 40), (1168, 15.6, -35)):                                                     # two who dance
        folk(b, at(px, y), y, look_at_viewer(at(px, y), y) + t, r, "dance", False, child=px == 1168)
    # walkers on the crest of the big dune
    for k, t in enumerate((0.02, 0.05, 0.13, 0.145, 0.22, 0.30, 0.31, 0.39, 0.47, 0.485, 0.56, 0.64, 0.655, 0.72, 0.80)):
        q = DUNES[0][int(t * (len(DUNES[0]) - 1))]
        folk(b, q[0], q[1], r.uniform(0, 360), r, "", z=float(q[2]) - 0.3)
    for px, y, n in ((640, 74.0, 2), (1290, 66.0, 2), (980, 110.0, 3), (1480, 98.0, 2), (300, 92.0, 2)):        # out on the pan
        for k in range(n):
            folk(b, at(px, y) + 0.9 * k, y + 0.4 * k, r.uniform(0, 360), r, r.choice(["photo", "point", "", "look"]), r.random() < 0.6)
    # animals
    for px, y, t, s, e in ((1414, 23.0, 194, 1.12, False), (1318, 31.0, 168, 1.1, True), (560, 30.0, 14, 1.12, False), (1870, 36.0, 172, 1.1, True)):
        oryx(b, at(px, y), y, t, s, e)
    for px, y, t, hen, runs, pecks in ((842, 30.0, 12, False, False, False), (906, 34.0, 172, True, False, True), (802, 39.0, 25, True, True, False), (1500, 52.0, 185, False, True, False)):
        ostrich(b, at(px, y), y, t, 1.05, hen, runs, pecks)
    for k in range(13):
        px, y = (150 + 27 * k + r.uniform(-9, 9), 66 + r.uniform(-7, 9)) if k < 8 else (1330 + 30 * (k - 8) + r.uniform(-9, 9), 74 + r.uniform(-5, 9))
        springbok(b, at(px, y), y, r.choice([10, 170, 30, 200, 150]), 1.1, r.random() < 0.5)
    # lanterns round the place of the matches
    for px, y in ((28, 10.2), (236, 10.6), (470, 11.0), (1385, 11.2), (1240, 11.6), (1870, 10.8), (-160, 10.4), (2120, 10.4)):
        x = at(px, y)
        lamps["small"].append(lantern(b, x, -y, g(x, y), lit, 1.25))
    return lamps


def balloons(mats):
    """Three of them in the morning; without shadows, on the dunes those look like holes."""
    b = Builder()
    balloon(b, 1268, 560, 338, 14.0, ["s_red", "border1", "s_red", "s_white"])
    balloon(b, 1412, 900, 420, 15.0, ["s_blue", "s_white", "s_yellow"])
    balloon(b, 92, 1000, 262, 15.0, ["s_teal", "border1"])
    b.finish(mats, "sky_")
    for o in bpy.data.objects:
        if o.name.startswith("sky_"):
            o.visible_shadow = False


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def burst(size, edge, warp=0.55, seed=0.0):
    """Nodes: distance to the nearest gap between plates of clay, 0 in the gap."""
    def make(N, L, geo):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.5 / size, 3.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / size, 1 / size, 0.0)
        mp.inputs["Location"].default_value = (seed, seed * 0.7, 0)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        add = N.new("ShaderNodeMixRGB")
        add.blend_type, add.inputs[0].default_value = "ADD", warp
        L.new(mp.outputs["Vector"], add.inputs[1])
        L.new(n.outputs["Color"], add.inputs[2])
        v = N.new("ShaderNodeTexVoronoi")
        v.feature, v.voronoi_dimensions = "DISTANCE_TO_EDGE", "2D"
        v.inputs["Scale"].default_value = 1.0
        L.new(add.outputs[0], v.inputs["Vector"])
        r = N.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = edge * 0.25, edge
        r.interpolation_type = "SMOOTHSTEP"
        L.new(v.outputs["Distance"], r.inputs["Value"])
        return r.outputs[0]
    return make


def clay(m, night):
    """Pale clay in plates, in the gaps and here and there on top of it red sand."""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry")
    col = bsdf.inputs["Base Color"].links[0].from_socket
    big, small = burst(0.70, 0.046)(N, L, geo), burst(0.235, 0.045, 0.5, 7.3)(N, L, geo)
    plates = N.new("ShaderNodeTexNoise")
    plates.inputs["Scale"].default_value, plates.inputs["Detail"].default_value = 0.33, 2.0
    L.new(geo.outputs["Position"], plates.inputs["Vector"])
    where = ramp_node(N, L, plates.outputs["Fac"], [(0.40, (0, 0, 0)), (0.58, (1, 1, 1))])                     # the finer net is not everywhere
    small = math_node(N, L, "MAXIMUM", small, math_node(N, L, "MULTIPLY", where, 0.85))
    gap = math_node(N, L, "MINIMUM", big, math_node(N, L, "ADD", math_node(N, L, "MULTIPLY", small, 0.55), 0.45))
    mix = N.new("ShaderNodeMixRGB")                                                                           # the gaps
    mix.inputs[1].default_value = (0.215, 0.108, 0.055, 1)
    L.new(gap, mix.inputs[0])
    L.new(col, mix.inputs[2])
    veil = N.new("ShaderNodeMixRGB")
    veil.inputs[2].default_value = (0.56, 0.27, 0.12, 1)
    L.new(math_node(N, L, "MULTIPLY", number(N, L, "veil"), 0.78), veil.inputs[0])
    L.new(mix.outputs[0], veil.inputs[1])
    L.new(veil.outputs[0], bsdf.inputs["Base Color"])
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.55, 0.035
    fine = N.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 9.0, 6.0
    L.new(geo.outputs["Position"], fine.inputs["Vector"])
    L.new(math_node(N, L, "ADD", gap, math_node(N, L, "MULTIPLY", fine.outputs["Fac"], 0.35)), b.inputs["Height"])
    L.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def rippled(m):
    """Dunes: paler and greyer at the foot, deep red above; ripples and runs of sand."""
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    geo = N.new("ShaderNodeNewGeometry")
    col = bsdf.inputs["Base Color"].links[0].from_socket
    tint = ramp_node(N, L, number(N, L, "high"), [(0.0, (1.30, 1.55, 1.85)), (0.035, (1.12, 1.22, 1.32)), (0.14, (1.0, 1.0, 1.0)), (0.9, (1.02, 0.94, 0.86))])
    k = N.new("ShaderNodeMixRGB")
    k.blend_type, k.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, k.inputs[1])
    L.new(tint, k.inputs[2])
    L.new(k.outputs[0], bsdf.inputs["Base Color"])
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = (0.030, 0.140, 0.05), (0, 0, 0.5)
    L.new(geo.outputs["Position"], mp.inputs["Vector"])
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 5.0
    L.new(mp.outputs["Vector"], n.inputs["Vector"])
    b = N.new("ShaderNodeBump")
    b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.45, 6.0
    L.new(n.outputs["Fac"], b.inputs["Height"])
    L.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def materials(time):
    night = time == "night"
    M = Materials({"day": (0.72, 0.78, 0.90), "evening": (0.98, 0.50, 0.30), "night": (0.052, 0.070, 0.165)}[time], {"day": 9000, "evening": 3600, "night": 2600}[time])
    M.make("clay", (0.70, 0.555, 0.395), rough=0.95, vary=0.12, scale=0.9, extra=patches(7.0, (0.84, 0.82, 0.80), (1.10, 1.10, 1.12)))
    clay(M["clay"], night)
    M.make("dune", (0.63, 0.205, 0.046), rough=0.95, vary=0.14, scale=0.020, extra=patches(60.0, (0.88, 0.84, 0.80), (1.10, 1.12, 1.14), 5.0, (1, 1, 2.2)))
    rippled(M["dune"])
    M.make("dead", (0.085, 0.058, 0.043), rough=0.9, vary=0.45, scale=3.0, streaks=0.35, bump=0.5)
    M.make("dead2", (0.17, 0.115, 0.080), rough=0.9, vary=0.35, scale=5.0, bump=0.4)
    M.make("bark", (0.115, 0.080, 0.058), vary=0.35, scale=4.0, bump=0.4)
    M.make("thornleaf", (0.155, 0.190, 0.070), rough=0.7, vary=0.45, scale=0.8)
    M.make("thornleaf2", (0.250, 0.265, 0.110), rough=0.7, vary=0.40, scale=0.8)
    M.make("hay", (0.56, 0.41, 0.19), vary=0.35, scale=7.0, bump=0.8)
    M.make("blade", (0.62, 0.50, 0.25), vary=0.30, scale=1.2)
    M.make("blade2", (0.50, 0.38, 0.17), vary=0.30, scale=1.2)
    M.make("nara", (0.20, 0.27, 0.10), vary=0.30, scale=2.0)
    M.make("melon", (0.40, 0.46, 0.14), vary=0.2, scale=6.0)
    M.make("rock", (0.32, 0.23, 0.17), vary=0.3, scale=5.0, bump=0.4)
    M.make("dark", (0.030, 0.026, 0.026))
    M.make("black", (0.022, 0.022, 0.026), rough=0.5)
    M.make("steel", (0.46, 0.46, 0.47), rough=0.4)
    M.make("tyre", (0.040, 0.037, 0.036), rough=0.95)
    M.make("car", (0.55, 0.455, 0.300), rough=0.45, vary=0.07, scale=1.4)
    M.make("car2", (0.70, 0.66, 0.56), rough=0.45, vary=0.05, scale=1.4)
    M.make("can", (0.145, 0.190, 0.095), rough=0.5)
    M.make("pane", (0.065, 0.085, 0.100), rough=0.08)
    M.make("lampglass", (0.86, 0.86, 0.80), rough=0.15)
    M.make("tent", (0.58, 0.52, 0.36), vary=0.08, scale=2.0)
    M.make("tentfly", (0.235, 0.270, 0.155), vary=0.10, scale=2.0)
    M.make("net", (0.13, 0.13, 0.11))
    M.make("tentglow", (0.72, 0.46, 0.22), vary=0.08, scale=2.0, emit=(1.0, 0.62, 0.26), power=0.42 if night else 0.22)
    M.make("lamp_red", (0.50, 0.050, 0.030), rough=0.35)
    M.make("glow", (1.0, 0.80, 0.45), emit=(1.0, 0.68, 0.30), power=9.0 if night else 5.0)
    M.make("flame", (1.0, 0.5, 0.1), emit=(1.0, 0.36, 0.07), power=6.5)
    M.make("flame2", (1.0, 0.75, 0.3), emit=(1.0, 0.66, 0.22), power=9.0)
    M.make("wood", (0.27, 0.165, 0.095), vary=0.3, scale=5.0, streaks=0.2)
    M.make("wood2", (0.36, 0.185, 0.090), vary=0.25, scale=5.0)
    M.make("keys", (0.46, 0.215, 0.105), rough=0.4, vary=0.2, scale=6.0)
    M.make("plank", (0.44, 0.315, 0.205), vary=0.25, scale=5.0, streaks=0.3)
    M.make("plank2", (0.37, 0.260, 0.165), vary=0.25, scale=5.0, streaks=0.3)
    M.make("letters", (0.075, 0.045, 0.030))
    M.make("hide", (0.80, 0.68, 0.50), vary=0.15, scale=6.0)
    M.make("gourd", (0.66, 0.46, 0.20), rough=0.5, vary=0.2, scale=6.0)
    for n, c in (("deep1", (0.215, 0.110, 0.066)), ("deep2", (0.150, 0.076, 0.046)), ("deep3", (0.290, 0.160, 0.098)), ("skin1", (0.72, 0.46, 0.34)), ("skin2", (0.62, 0.38, 0.26)), ("skin3", (0.42, 0.24, 0.155)),
                 ("skin4", (0.78, 0.54, 0.42)), ("hair", (0.016, 0.013, 0.013)), ("hair1", (0.10, 0.060, 0.035)), ("hair2", (0.42, 0.28, 0.13)), ("hair3", (0.035, 0.026, 0.022)), ("s_red", (0.66, 0.075, 0.045)),
                 ("s_blue", (0.060, 0.170, 0.440)), ("s_white", (0.80, 0.78, 0.73)), ("s_yellow", (0.86, 0.54, 0.060)), ("s_teal", (0.035, 0.34, 0.34)), ("s_green", (0.090, 0.240, 0.100)), ("s_navy", (0.040, 0.060, 0.150)),
                 ("s_pink", (0.74, 0.24, 0.30)), ("denim", (0.095, 0.145, 0.260)), ("khaki", (0.44, 0.35, 0.215)), ("straw", (0.68, 0.52, 0.26)), ("felt", (0.20, 0.125, 0.080)), ("gold2", (0.72, 0.47, 0.12)),
                 ("border1", (0.90, 0.66, 0.15)), ("border2", (0.080, 0.065, 0.062)), ("mat1", (0.50, 0.10, 0.060)), ("mat2", (0.085, 0.21, 0.27)), ("dress1", (0.52, 0.060, 0.090)), ("dress2", (0.080, 0.150, 0.420)),
                 ("dress3", (0.060, 0.300, 0.220)), ("oryx", (0.45, 0.365, 0.290)), ("oryx_dark", (0.045, 0.036, 0.032)), ("oryx_white", (0.80, 0.77, 0.71)), ("buck", (0.56, 0.315, 0.150)), ("horn", (0.20, 0.17, 0.145)),
                 ("bone", (0.80, 0.755, 0.650)), ("plume", (0.030, 0.027, 0.030)), ("plume2", (0.235, 0.185, 0.145)), ("bare", (0.58, 0.40, 0.330)), ("bottle", (0.10, 0.25, 0.10)), ("bottle2", (0.34, 0.15, 0.045)), ("orange", (0.86, 0.36, 0.05))):
        M.make(n, c, vary=0.10, scale=3.0)
    for n, a, c in (("print1", (0.80, 0.33, 0.040), (0.10, 0.06, 0.16)), ("print2", (0.84, 0.80, 0.70), (0.55, 0.060, 0.050)), ("print3", (0.040, 0.30, 0.33), (0.90, 0.64, 0.12))):       # printed cloth
        M.make(n, a, vary=0.08, scale=3.0, extra=printed(c))
    mats_.update(M)
    return M


def printed(colour):
    """Rings and dots of a second colour."""
    def extra(N, L, geo, col):
        v = N.new("ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = 9.0
        L.new(geo.outputs["Position"], v.inputs["Vector"])
        w = math_node(N, L, "ABSOLUTE", math_node(N, L, "SUBTRACT", v.outputs["Distance"], 0.34))
        m = N.new("ShaderNodeMixRGB")
        L.new(math_node(N, L, "LESS_THAN", w, 0.085), m.inputs[0])
        L.new(col, m.inputs[1])
        m.inputs[2].default_value = (*colour, 1)
        return m.outputs[0]
    return extra


SUN = (1412, 470)                                                                              # canvas: where it sinks between the dunes


def lights(time, lamps):
    gold = (1.0, 0.62, 0.30)
    if time == "day":                                                                          # from the left: one side of every crest glows, the other lies in the shade
        heaven((0.72, 0.84, 1.0), (0.26, 0.46, 0.92), 0.54)
        s = light("sun", "SUN", (0, 0, 50), 5.4, (1.0, 0.88, 0.70), aim=(0.93, 0.20, 49.70))
        s.data.angle = math.radians(0.6)
        return
    if time == "evening":
        heaven((1.0, 0.50, 0.36), (0.36, 0.26, 0.58), 0.66)
        d = Vector(((SUN[0] - 960) / F, 1.0, (660 - SUN[1]) / F))
        light("afterglow", "SUN", (0, 0, 50), 1.25, (1.0, 0.24, 0.16), aim=(0.90, 0.42, 49.66)).data.angle = math.radians(14)      # red light of the sky on the slopes in the shade
        s = light("sun", "SUN", (0, 0, 50), 6.4, (1.0, 0.46, 0.17), aim=(-d.x, -d.y, 50 - d.z))
        s.data.angle = math.radians(1.2)
        k = 0.42
    else:
        heaven((0.11, 0.16, 0.42), (0.045, 0.080, 0.27), 0.50)
        s = light("starlight", "SUN", (0, 0, 50), 1.05, (0.46, 0.60, 1.0), aim=(0.90, 0.22, 49.66))
        s.data.angle = math.radians(5)
        k = 1.0
    p = lamps["fire"]
    light("fire", "POINT", p, 260, (1.0, 0.46, 0.14), 0.25)
    light("fire2", "POINT", (p.x, p.y - 1.4, p.z + 0.5), 90, (1.0, 0.46, 0.14), 0.4).visible_glossy = False
    for q in lamps["small"]:
        light("lamp", "POINT", (q.x, q.y - 0.14, q.z + 0.1), k * 26, gold, 0.06).visible_glossy = False
    p = lamps["band"]
    light("band", "SPOT", (p.x * 0.85, 9.4, 4.2), k * 620, (1.0, 0.72, 0.44), 0.5, (p.x, BAND[1] + 0.3, 1.1), 64).visible_glossy = False
    p = lamps["tent"]
    light("car", "SPOT", (p.x - 1.2, p.y - 6.5, 3.4), k * 420, (1.0, 0.74, 0.46), 0.5, (p.x, p.y + 1.0, 1.2), 70).visible_glossy = False
    light("square", "SPOT", (0, 1.0, 11.5), 700 if time == "evening" else 760, (1.0, 0.80, 0.58), 2.2, (0, 8.5, 0), 112).visible_glossy = False
    for px, y, h, seed, lean in TREES[:12]:                                                     # the old trees, lit from the ground
        x = at(px, y)
        side = 1 if px < 960 else -1
        light("tree", "SPOT", (x + side * 1.9, y - 3.4, 0.4), k * (330 + 9 * y), (1.0, 0.60, 0.30), 0.3, (x, y, h * 0.52), 74).visible_glossy = False
    if time == "night":                                                                         # the foot of the dunes, lit by other camps
        for px, y, e in ((470, 190, 1.0), (1130, 215, 1.0), (1600, 205, 0.9), (60, 170, 0.8), (1960, 190, 0.9)):
            light("camp", "POINT", (at(px, y), y, 7), e * 60000, (1.0, 0.50, 0.20), 2.0).visible_glossy = False


def main():
    a = sys.argv[1:]
    time = a[0]
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(time)
    terrain(mats, float(opt.get("--scale", 1)) > 0.6)
    b = Builder()
    lamps = life(b, mats, time)
    b.finish(mats, "b_")
    if time == "day":
        balloons(mats)
    plants(mats)
    lights(time, lamps)
    name = "namibia_" + time
    if "--part" in opt:                                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")
    render(name + ("_part" if "--part" in opt else ""), opt, {"day": 0.0, "evening": 0.10, "night": 0.62}[time])
    if "--part" not in opt:
        line = sky_edge(bpy.context.scene.render.filepath)
        dot = lambda q, near, low: [round(c) for c in canvas(q)] + [round(max(low, near / q.y))]
        glow = []
        if time != "day":
            glow = [dot(lamps["fire"], 1400, 40.0)] + [dot(q, 420, 14.0) for q in lamps["small"]]
        with open(os.path.join(REPO, "build", "stages", name + "_points.json"), "w") as f:
            json.dump({"lamps": glow, "edge": line}, f)


if __name__ == "__main__":
    main()
