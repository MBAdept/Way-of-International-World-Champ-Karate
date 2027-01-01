"""Stage "Machu Picchu": own model of the Inca town on its ridge, with fields
in steps, roofless gabled houses, the hill of the sun stone and the steep
mountain behind it rising out of the clouds, by day and in the evening.

    /opt/bl/bin/python tools/stages/machu_picchu.py day|night [--scale 0.25] [--samples 48]

--part x0,x1,y0,y1 renders only that piece of the canvas, to check details.
Writes build/stages/machu_picchu_<time>.png (transparent sky); paint.py adds the
sky and the brushwork. Not to scale: moved together for the view of the game.
Same eye point as in sevilla.py.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build3d import Builder, Materials, leaves  # noqa: E402
from sevilla import at, light, render  # noqa: E402

EDGE = 22.5                                             # here the paved terrace of the fighters ends
FIRES = ((150, 24.0), (690, 24.0), (1330, 24.0), (1935, 24.0), (2380, 24.0), (-250, 24.0))


def rise(y):
    """Height of the lawn: it climbs gently, so that one sees more of it."""
    return max(0.0, y - 26.0) * 0.034


# ---------------------------------------------------------------------------
# mountains
# ---------------------------------------------------------------------------
def fbm(x, y, size, octaves, seed, ridged=False):
    """Smooth noise 0..1 at the points x, y."""
    table = np.random.default_rng(seed).random((128, 128))
    out, amp, total = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        u, v = x / size + 17.3 * o, y / size + 9.1 * o
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        s, t = u - i, v - j
        s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
        q = lambda a, b: table[(i + a) % 128, (j + b) % 128]
        n = (q(0, 0) * (1 - s) + q(1, 0) * s) * (1 - t) + (q(0, 1) * (1 - s) + q(1, 1) * s) * t
        out += amp * (1 - np.abs(2 * n - 1) if ridged else n)
        total += amp
        amp *= 0.5
        size *= 0.5
    return out / total


def relief(name, mat, x0, x1, y0, y1, step, height):
    """Mesh of a landscape; height(X, Y) -> Z."""
    xs, ys = np.arange(x0, x1, step), np.arange(y0, y1, step)
    X, Y = np.meshgrid(xs, ys)
    Z = height(X, Y)
    n, m = X.shape
    i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + m + 1, i + m], 1).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)


def peak(X, Y, px, dist, h, left, right, deep, p=1.5):
    """Steep hump: its top at canvas column px, falling off over the given widths."""
    dx, dy = X - at(px, dist), Y - dist
    r = np.sqrt(np.where(dx < 0, dx / left, dx / right) ** 2 + (dy / deep) ** 2)
    return h * (1 - r ** p)


def blend(a, b, k):
    """Maximum of two landscapes with a soft seam."""
    t = np.clip(0.5 + (a - b) / (2 * k), 0, 1)
    return b * (1 - t) + a * t + k * t * (1 - t)


def mountains(mats):
    def huayna(X, Y):
        # wander sideways a little, so that ridges and gullies do not run straight
        U = X + 16 * (fbm(X, Y, 60, 3, 5) - 0.5)
        z = peak(U, Y, 1190, 430, 190, 56, 78, 92, 1.75)
        z = blend(z, peak(U, Y, 1290, 440, 141, 40, 70, 80, 1.6), 7)
        z = blend(z, peak(U, Y, 1096, 424, 88, 40, 44, 70, 1.5), 8)
        z = blend(z, peak(U, Y, 858, 415, 92, 38, 46, 66, 1.45), 8)                      # its little brother
        z = blend(z, peak(U, Y, 1010, 425, 46, 90, 90, 60, 1.4), 12)                      # saddle between them
        z = blend(z, peak(U, Y, 1480, 470, 118, 90, 120, 90, 1.5), 14)
        turn = np.arctan2(Y - 430, U - at(1195, 430))                                      # buttresses running down from the top
        away = np.clip(np.hypot(U - at(1195, 430), Y - 430) / 80, 0, 1.2)
        z += (fbm(turn * 40, away * 14, 17, 3, 15, True) - 0.6) * 46 * away ** 0.8
        z += (fbm(X, Y * 0.35, 34, 4, 11, True) - 0.55) * 24 + (fbm(X, Y, 10, 3, 12) - 0.5) * 10
        for step, k, seed in ((33.0, 0.62, 16), (12.0, 0.58, 18)):                         # ledges and cliffs, broken up and slanting
            q = z + 95 * fbm(X, Y, 55, 3, seed) + 0.25 * X
            z += k * fbm(X, Y, 30, 2, seed + 1) * 1.7 * step / (2 * math.pi) * np.sin(2 * math.pi * q / step)
        return z + (fbm(X, Y, 2.6, 2, 13) - 0.5) * 3.2

    relief("huayna", mats["mountain"], at(560, 420), at(1900, 420), 318, 452, 0.8, huayna)

    def ranges(peaks, size, amp, seed):
        def height(X, Y):
            z = np.full_like(X, -60.0)
            for q in peaks:
                z = blend(z, peak(X, Y, *q), 30)
            return z + (fbm(X, Y, size, 5, seed, True) - 0.55) * amp
        return height

    relief("range1", mats["range"], at(-420, 900), at(2700, 900), 700, 980, 5.0,
           ranges([(470, 900, 235, 330, 300, 190), (120, 920, 300, 340, 260, 200), (-260, 900, 250, 300, 300, 200), (1720, 900, 262, 260, 330, 200),
                   (2150, 930, 345, 330, 380, 210), (2600, 900, 280, 300, 300, 200)], 150, 120, 21))
    relief("range2", mats["range"], at(-420, 1350), at(2700, 1350), 1120, 1440, 7.0,
           ranges([(700, 1350, 330, 420, 380, 260), (1000, 1380, 250, 380, 380, 260), (1560, 1350, 400, 420, 420, 260), (300, 1350, 390, 350, 420, 260),
                   (2350, 1380, 430, 500, 500, 260)], 230, 170, 31))
    relief("snow", mats["snow"], at(-420, 1880), at(2700, 1880), 1640, 1930, 7.0,
           ranges([(620, 1880, 650, 380, 460, 240, 1.0), (430, 1890, 520, 380, 300, 240, 1.1), (850, 1880, 520, 330, 420, 240, 1.1), (1500, 1880, 540, 520, 420, 240, 1.1),
                   (1900, 1880, 490, 420, 500, 240, 1.1)], 210, 330, 44))


BANKS = ((300, -400, 2650, 26, 3.0, 0.95, 60.0), (345, 300, 1500, 52, 9.0, 0.62, 48.0), (380, 1150, 2650, 74, 15.0, 0.62, 60.0), (640, -420, 2700, 105, 21.0, 1.0, 130.0),
         (1060, -420, 2700, 190, 27.0, 0.9, 210.0), (1560, -420, 2700, 290, 33.0, 0.8, 300.0))
TONES = {False: ((0.62, 0.71, 0.82), (0.97, 0.97, 0.96)), True: ((0.105, 0.095, 0.20), (0.40, 0.25, 0.32))}


def clouds(lo, hi, banks=BANKS, foot=-30):
    """Banks of mist between the ridge and the mountains: thin sheets, one behind the other.
    lo, hi: colours in the hollows and where it billows up; banks: (distance, columns from, to, top, seed, density, size)."""
    for k, (dist, x0, x1, top, seed, dense, size) in enumerate(banks):
        m = bpy.data.materials.new("mist%d" % k)
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(N["Principled BSDF"])
        geo = N.new("ShaderNodeNewGeometry")
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / size, 1.0, 2.6 / size)
        mp.inputs["Location"].default_value = (seed * 7.7, seed, seed * 3.1)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Detail"].default_value = 7.0
        noise.inputs["Scale"].default_value = 1.0
        L.new(mp.outputs["Vector"], noise.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])

        def calc(op, a, b):
            q = N.new("ShaderNodeMath")
            q.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    L.new(v, q.inputs[i])
            return q.outputs[0]

        rise = calc("DIVIDE", sep.outputs["Z"], top)                          # 0 below .. 1 at the upper edge
        body = calc("SUBTRACT", calc("ADD", 1.02, calc("MULTIPLY", calc("SUBTRACT", noise.outputs["Fac"], 0.5), 3.4)), calc("MULTIPLY", rise, 1.15))
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.12, 0.85
        L.new(body, ramp.inputs["Fac"])
        fac = calc("MULTIPLY", ramp.outputs["Color"], dense)
        em = N.new("ShaderNodeEmission")
        tone = N.new("ShaderNodeValToRGB")                                      # brighter where it billows up
        tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = (*lo, 1), (*hi, 1)
        tone.color_ramp.elements[0].position, tone.color_ramp.elements[1].position = 0.30, 0.66
        L.new(noise.outputs["Fac"], tone.inputs["Fac"])
        L.new(tone.outputs["Color"], em.inputs["Color"])
        clear = N.new("ShaderNodeBsdfTransparent")
        mix = N.new("ShaderNodeMixShader")
        L.new(fac, mix.inputs[0])
        L.new(clear.outputs[0], mix.inputs[1])
        L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], N["Material Output"].inputs["Surface"])
        me = bpy.data.meshes.new("mist%d" % k)
        a, c = at(x0, dist), at(x1, dist)
        me.from_pydata([(a, dist, foot), (c, dist, foot), (c, dist, top * 1.9), (a, dist, top * 1.9)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        ob = bpy.data.objects.new("mist%d" % k, me)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        bpy.context.scene.collection.objects.link(ob)


# ---------------------------------------------------------------------------
# masonry
# ---------------------------------------------------------------------------
def prism(b, side, top, pts, z0, z1, lean=0.06):
    """Terrace with the outline pts (world x, y, counter-clockwise); its walls lean in."""
    n = len(pts)
    P = np.array(pts, float)
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    Q = P + np.stack([-d[:, 1], d[:, 0]], 1) * (z1 - z0) * lean
    lower, upper = [(x, -y, z0) for x, y in P], [(x, -y, z1) for x, y in Q]
    b._add(side, lower + upper, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
    if top:
        b._add(top, upper, [tuple(range(n))])
    return [tuple(q) for q in Q]


def along(b, p, q, z=0.0):
    """Local frame at world point p with u running towards q; v looks to the right of that."""
    return b.push(p[0], -p[1], z, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


def trapeze(w, h, k=0.80):
    """Opening of the Inca: narrower at the top."""
    return [(-w / 2, 0), (w / 2, 0), (w / 2 * k, h), (-w / 2 * k, h)]


def wall(b, u0, u1, v0, v1, h, holes=(), gable=0.0, mat="ashlar"):
    """Wall with real openings, holes = [(u, z, width, height)]; gable = height of the pointed end on top."""
    cur = u0
    for u, z, w, hh in sorted(holes):
        a, c = u - w / 2, u + w / 2
        k = w / 2 * 0.80
        b.box(mat, cur, a, v0, v1, 0, h)
        if z > 0:
            b.box(mat, a, c, v0, v1, 0, z)
        b.box(mat, a, c, v0, v1, z + hh, h)
        b.extrude(mat, [(a, z), (u - k, z + hh), (a, z + hh)][::-1], v0, v1)
        b.extrude(mat, [(c, z), (c, z + hh), (u + k, z + hh)], v0, v1)
        b.box("lintel", a - 0.12, c + 0.12, v0 - 0.02, v1 + 0.02, z + hh, z + hh + 0.26)
        cur = c
    b.box(mat, cur, u1, v0, v1, 0, h)
    if gable:
        m = (u0 + u1) / 2
        b.extrude(mat, [(u0, h), (u1, h), (m + 0.25, h + gable), (m - 0.25, h + gable)], v0, v1)


def house(b, w, d, h=3.0, gable=2.6, door=1, roof=False, r=random):
    """House with its long side towards the viewer, foot of the front wall at v = 0. Without a roof one sees into it."""
    t = 0.55
    holes = []
    n = max(2, int(w / 2.0))
    for i in range(n):
        u = -w / 2 + (i + 0.5) * w / n
        holes.append((u, 0.0, 1.05, 2.05) if door and i == n // 2 else (u, 1.15, 0.72, 0.95))
    wall(b, -w / 2, w / 2, -t, 0, h, holes)
    wall(b, -w / 2, w / 2, -d, -d + t, h, [(u, 1.2, 0.6, 0.8) for u in (-w / 4, w / 4)])
    for s in (-1, 1):
        with b.push(s * (w / 2 - t / 2), -d / 2, 0, 90):
            wall(b, -d / 2, d / 2, -t / 2, t / 2, h, [(0, 2.9, 0.62, 0.8)] if gable > 2 else [], 0)
            m = d / 2
            b.extrude("ashlar", [(-m, h), (m, h), (0.22, h + gable), (-0.22, h + gable)], -t / 2, t / 2)
            if not roof:                                                       # stone pegs for the roof ropes
                for k in (0.25, 0.55):
                    for q in (-1, 1):
                        b.cyl("lintel", q * m * (1 - k) * 0.96, s * 0.25, h + gable * k, h + gable * k + 0.14, 0.09, n=6)
    b.box("grass", -w / 2 + t, w / 2 - t, -d + t, -t, 0, 0.06)
    if roof:
        o = 0.75
        b.roof("thatch", -w / 2 - o, w / 2 + o, [(o, h - 0.62), (o, h - 0.30), (-d / 2, h + gable + 0.62), (-d - o, h - 0.30), (-d - o, h - 0.62), (-d / 2, h + gable + 0.1)])
        for k in range(int(w / 0.16)):                                         # fringe of the straw
            u = -w / 2 - o + k * 0.16
            b.box("thatch2", u, u + 0.09, o - 0.02, o + 0.04, h - 0.62 - r.uniform(0.02, 0.22), h - 0.4)
        b.bar("thatch2", (-w / 2 - o, -d / 2, h + gable + 0.62), (w / 2 + o, -d / 2, h + gable + 0.62), 0.3)


def steps(b, p, q, z0, z1, w, out):
    """Flight of steps against a terrace wall from p to q (world), climbing from z0 to z1."""
    n = max(2, round((z1 - z0) / 0.30))
    L = math.dist(p, q)
    with along(b, p, q, z0):
        for i in range(n):
            b.box("lintel", i * L / n, L, 0, out, i * (z1 - z0) / n, (i + 1) * (z1 - z0) / n)


# ---------------------------------------------------------------------------
# the town
# ---------------------------------------------------------------------------
def fields(b):
    """Curved terraces for maize and potatoes on the left, the huts of the guards above them."""
    r = random.Random(3)
    cx, cy, n, h = -137.0, 152.0, 120, 3.15

    def outline(k, plus=0.0):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            q = 1 + 0.045 * math.sin(3 * a + 0.4) + 0.030 * math.sin(5 * a + 1.9 + 0.10 * k) + 0.010 * math.sin(11 * a + k)
            out.append((cx + (80.0 - 5.3 * k + plus) * q * math.cos(a), cy + (66.0 - 4.7 * k + plus) * q * math.sin(a)))
        return out

    for k in range(13):
        o = outline(k)
        z = k * h
        prism(b, "wall", "grass", o, z - 0.3, z + h, 0.10)
        inner = outline(k, -0.55)
        for i in range(n):
            (x0, y0), (x1, y1) = inner[i], inner[(i + 1) % n]
            if y0 > cy + 14:
                continue
            m = max(1, int(math.dist(inner[i], inner[(i + 1) % n]) / 1.0))
            for j in range(m):
                x, y = x0 + (x1 - x0) * j / m, y0 + (y1 - y0) * j / m
                if r.random() < 0.40:                                          # coping of larger stones
                    with b.push(x, -y, z + h, math.degrees(math.atan2(y1 - y0, x1 - x0))):
                        b.box("lintel", -0.45, 0.45, -0.3, 0.3, -0.12, r.uniform(0.05, 0.22))
                CROPS.append((x + (cx - x) * 0.012, y + (cy - y) * 0.012, z + h, k))
    for deg in (318, 285):                                                     # steps climbing straight up on the side of the viewer
        for k in range(12):
            o = outline(k)
            i = int(deg / 360 * n)
            steps(b, o[i], o[(i + 2) % n], k * h, (k + 1) * h, 1.0, 0.9)
    with b.push(cx + 3.0, -(cy - 7.0), 13 * h, 14):
        house(b, 10.0, 6.0, 2.8, 3.3, 1, True, r)
    with b.push(cx + 27.0, -(cy - 14.0), 9 * h, 24):
        house(b, 7.0, 4.6, 2.5, 2.5, 1, True, r)


CROPS = []
EDGES = []


def sun_hill(b):
    """Stepped hill with the carved sun stone on it, houses at its foot."""
    r = random.Random(9)
    cx, cy = at(705, 138), 138.0
    pts = [(-27, -10), (-16, -17), (2, -19), (17, -14), (25, -3), (22, 12), (0, 18), (-24, 12)]
    for k in range(6):
        s = 1 - 0.135 * k
        o = [(cx + x * s + 1.2 * k, cy + y * s) for x, y in pts]
        prism(b, "wall", "grass", o, k * 2.9 - 0.2, (k + 1) * 2.9, 0.08)
        for (x0, y0), (x1, y1) in zip(o[:4], o[1:5]):              # grass hanging over the edges towards the viewer
            m = max(1, int(math.dist((x0, y0), (x1, y1)) / 0.9))
            for j in range(m):
                if r.random() < 0.88:
                    EDGES.append((x0 + (x1 - x0) * j / m, y0 + (y1 - y0) * j / m + 0.25, (k + 1) * 2.9 - 0.35))
    z = 6 * 2.9
    with b.push(cx + 5.8, -(cy - 1.0), z):
        b.box("lintel", -3.6, 3.6, -2.4, 2.4, 0, 0.55)
        b.box("lintel", -2.2, 2.4, -1.5, 1.6, 0.55, 1.25)
        b.extrude("lintel", [(-0.7, 1.25), (0.75, 1.25), (0.5, 3.3), (-0.35, 3.1)], -0.5, 0.5)
    for u, k, w in ((-13.5, 1, 7.0), (-2.0, 1, 8.0), (11.0, 1, 7.0), (-9.0, 3, 6.0), (13.5, 3, 5.0)):
        s = 1 - 0.135 * k
        with b.push(cx + u + 1.2 * k, -(cy - 17.2 * s + abs(u) * 0.16 + 2.2), (k + 1) * 2.9, 0):
            house(b, w, 4.0, 2.4, 2.1, 1, False, r)


def town(b):
    """The houses on the right, one row above the other."""
    r = random.Random(14)
    front = [(at(1405, 92), 92.0), (at(1660, 66), 66.0), (at(2060, 47), 47.0), (at(2700, 37), 37.0)]
    back = [(150.0, 37.0), (150.0, 170.0), (at(1405, 92) + 6, 170.0)]
    rows = []
    z = 0.0
    for k, (h, inset) in enumerate(((1.9, 0.0), (2.5, 9.0), (2.9, 18.5), (3.2, 28.5), (3.4, 39.0), (3.4, 49.0))):
        # moved in at right angles to the front
        o = [(x + inset * 0.80, y + inset * 0.60) for x, y in front]
        prism(b, "wall", "grass", [*o, *back[:2], (back[2][0] + inset * 1.15, 170.0)], z - 0.2, z + h, 0.05)
        z += h
        rows.append((o, z))
    for k, (o, z) in enumerate(rows):
        for p, q in zip(o, o[1:]):
            L = math.dist(p, q)
            u = r.uniform(1.0, 3.0)
            while u < L - 6:
                w = r.choice([6.5, 7.5, 8.5, 10.0])
                if u + w > L - 0.5:
                    break
                if r.random() < (0.94 if k else 0.80):
                    with along(b, p, q, z):
                        with b.push(u + w / 2, -2.3 - r.uniform(0, 0.7)):
                            house(b, w, 4.8, r.uniform(2.6, 3.3), r.uniform(2.0, 2.8), 1, r.random() < 0.16, r)
                u += w + r.uniform(0.8, 2.6)
    # flights of steps between the rows
    for k in range(len(rows) - 1):
        o, z = rows[k + 1][0], rows[k][1]
        for (p, q), f in zip(zip(o, o[1:]), (0.55, 0.42, 0.30)):
            L = math.dist(p, q)
            e = [p[i] + (q[i] - p[i]) * f for i in (0, 1)]
            g = [p[i] + (q[i] - p[i]) * (f + 3.6 / L) for i in (0, 1)]
            steps(b, e, g, z, rows[k + 1][1], 1.2, 1.1)
    return rows


def far_side(b):
    """Low terraces and houses where the lawn ends, before the ground falls away."""
    r = random.Random(23)
    y0 = 150.0
    x0, x1 = at(640, y0), at(1480, y0)
    for k in range(3):
        prism(b, "wall", "grass", [(x0 + 5 * k, y0 + 7 * k), (x1 - 4 * k, y0 + 7 * k), (x1 + 30, y0 + 60), (x0 - 20, y0 + 60)], 3.4 + k * 2.0, 5.4 + k * 2.0, 0.05)
    u = x0 + 12
    while u < x1 - 8:
        w = r.choice([7.0, 8.0, 9.5])
        k = r.choice([0, 1, 1, 2])
        if r.random() < 0.72:
            with b.push(u + w / 2, -(y0 + 7 * k + 2.0), 5.4 + k * 2.0):
                house(b, w, 4.8, 2.7, r.uniform(2.0, 2.7), 1, r.random() < 0.2, r)
        u += w + r.uniform(1.5, 7.0)
    # the holy rock: a slab shaped like the mountains behind it
    with b.push(at(925, 112), -112.0, rise(112)):
        b.box("lintel", -5.0, 5.0, -1.2, 1.4, 0, 0.7)
        b.extrude("rock", [(-4.2, 0.7), (4.3, 0.7), (4.0, 2.0), (2.6, 3.0), (1.2, 4.3), (0.1, 3.7), (-1.3, 4.0), (-2.8, 2.6), (-4.0, 2.1)], -0.4, 0.5)


def border(b):
    """Low wall of large fitted stones at the edge of the paved terrace, with two openings."""
    r = random.Random(6)
    x = at(-420, EDGE)
    gaps = [(at(840, EDGE), at(1120, EDGE)), (at(2080, EDGE), at(2210, EDGE))]
    while x < at(2700, EDGE):
        w = r.uniform(0.55, 1.35)
        if not any(a - 0.3 < x + w / 2 < c + 0.3 for a, c in gaps):
            z = 0.0
            for _ in range(2):
                h = r.uniform(0.30, 0.42)
                v = r.uniform(-0.05, 0.05)
                k = 0.045
                P = [(x + 0.01, v - 0.36, z), (x + w - 0.01, v - 0.36, z), (x + w - 0.01, v + 0.36, z), (x + 0.01, v + 0.36, z)]
                Q = [(x + k, v - 0.36 + k, z + h), (x + w - k, v - 0.36 + k, z + h), (x + w - k, v + 0.36 - k, z + h), (x + k, v + 0.36 - k, z + h)]
                with b.push(0, -EDGE):
                    b._add(r.choice(["lintel", "rock", "lintel"]), P + Q, [(4, 7, 6, 5), (3, 2, 6, 7), (2, 1, 5, 6), (0, 3, 7, 4), (1, 0, 4, 5)])
                z += h
                if r.random() < 0.3:
                    break
        x += w
    # a gateway on the left, blocks fitted without mortar, one great lintel
    with b.push(at(405, 27.0), -27.0, 0, 14):
        for s in (-1, 1):
            z = 0.0
            for k, h in enumerate((0.72, 0.55, 0.62, 0.48, 0.52)):
                lean = 0.075 * z
                a, c = 0.72 - lean, 1.72 - lean * 0.6 + (0.12 if k % 2 else 0.0)
                b.box("rock" if (k + (s > 0)) % 2 else "lintel", min(s * a, s * c), max(s * a, s * c), -0.55, 0.45, z + 0.012, z + h)
                z += h
        b.box("lintel", -1.75, 1.75, -0.6, 0.5, z + 0.012, z + 0.62)
        for s in (-1, 1):
            b.box("rock", s * 2.35 - 0.62, s * 2.35 + 0.62, -0.5, 0.4, 0, 1.25)
            b.box("lintel", s * 3.4 - 0.55, s * 3.4 + 0.55, -0.45, 0.35, 0, 0.72)


def fire_bowl(b, x, y, night):
    """Clay bowl on a stone pillar."""
    with b.push(x, -y):
        b.box("lintel", -0.34, 0.34, -0.34, 0.34, 0, 0.18)
        b.extrude("lintel", [(-0.26, 0.18), (0.26, 0.18), (0.20, 1.22), (-0.20, 1.22)], -0.22, 0.22)
        b.cyl("clay", 0, 0, 1.22, 1.52, 0.17, 0.40, 14)
        b.cyl("clay2", 0, 0, 1.46, 1.55, 0.41, 0.42, 14)
        if night:
            r = random.Random(int(x * 10))
            for k in range(7):
                a, q = r.uniform(0, 6.28), r.uniform(0.02, 0.20)
                b.cyl("flame", q * math.cos(a), q * math.sin(a), 1.50, 1.50 + r.uniform(0.35, 0.85) * (1.2 - 2.4 * q), 0.11, 0.0, 7)
        else:
            b.cyl("dark", 0, 0, 1.50, 1.56, 0.36, 0.30, 12)


# ---------------------------------------------------------------------------
# life
# ---------------------------------------------------------------------------
def person(b, x, y, turn, r, plays=None, z=None):
    """People of the Andes: ponchos and knitted caps, wide skirts, shawls and hats."""
    tone, hair = r.choice(["skin1", "skin2"]), "hair1"
    h = r.uniform(0.90, 1.02)
    woman = plays is None and r.random() < 0.5
    with b.push(x, -y, rise(y) if z is None else z, turn):
        if woman:
            c = r.choice(["skirt1", "skirt2", "skirt3"])
            for k, (q, w) in enumerate(((c, 0.44), ("trim", 0.455), (c, 0.40))):
                b.cyl(q, 0, 0, (0.34 + 0.05 * k) * h, (0.40 + 0.6 * (k != 1)) * h, w, 0.17 if k != 1 else w - 0.02, 16)
            for s in (-0.09, 0.09):
                b.cyl(tone, s, 0, 0.0, 0.42 * h, 0.05, n=6)
                b.box("hair1", s - 0.05, s + 0.05, -0.08, 0.14, 0, 0.06)
            b.cyl("shirt1", 0, 0, 0.95 * h, 1.40 * h, 0.17, 0.20, 10)
            shawl = r.choice(["poncho1", "poncho2", "poncho3"])
            b.cyl(shawl, 0, 0, 1.08 * h, 1.44 * h, 0.27, 0.13, 12)
            if r.random() < 0.6:                                               # bundle on her back
                b.ball(r.choice(["poncho1", "poncho3"]), 0, -0.26, 1.18 * h, 0.22, 1.1, 10)
            for s in (-0.07, 0.07):                                            # plaits
                b.bar(hair, (s, -0.10, 1.52 * h), (s * 1.3, -0.17, 1.02 * h), 0.05)
            hat = r.choice(["felt", "felt2"])
            b.cyl(hat, 0, 0, 1.68 * h, 1.70 * h, 0.21, n=14)
            b.cyl(hat, 0, 0, 1.69 * h, 1.83 * h, 0.125, 0.10, 12)
            sleeve = "shirt1"
        else:
            for s in (-0.10, 0.10):
                b.cyl("trousers", s, 0, 0.05, 0.86 * h, 0.075, 0.10, 8)
                b.box("hair1", s - 0.05, s + 0.05, -0.08, 0.16, 0, 0.07)
            c = r.choice(["poncho1", "poncho2", "poncho3"])
            b.cyl(c, 0, 0, 0.80 * h, 1.36 * h, 0.285, 0.225, 14)
            b.cyl(c, 0, 0, 1.36 * h, 1.45 * h, 0.225, 0.09, 14)
            for z, w in ((0.84, 0.285), (1.00, 0.267)):
                b.cyl("trim" if c != "poncho2" else "shirt1", 0, 0, z * h, (z + 0.045) * h, w * 1.02, w * 1.005, 14)
            cap = r.choice(["poncho1", "cap", "poncho3"])
            b.ball(cap, 0, -0.01, 1.63 * h, 0.128, 1.0, 12, True)
            b.cyl("trim", 0, -0.01, 1.625 * h, 1.665 * h, 0.131, 0.128, 12)
            b.ball("trim", 0, -0.01, 1.775 * h, 0.032, 1, 6)
            for s in (-1, 1):                                                  # ear flaps
                b.bar(cap, (s * 0.115, 0, 1.64 * h), (s * 0.12, 0.01, 1.47 * h), 0.05)
            sleeve = c
        b.cyl(tone, 0, 0, 1.40 * h, 1.5 * h, 0.06, n=8)
        b.ball(tone, 0, 0.01, 1.58 * h, 0.105, 1.2, 10)
        b.ball(hair, 0, -0.045, 1.60 * h, 0.112, 1.05, 10)
        hands = {"pipes": ((0.13, 0.20, 1.42), (-0.13, 0.20, 1.42)), "bongos": ((0.17, 0.36, 1.00), (-0.15, 0.36, 1.08)),
                 "bombo": ((0.30, 0.30, 1.02), (-0.24, 0.28, 0.95)), "charango": ((0.34, 0.24, 1.22), (-0.08, 0.28, 1.06))}.get(plays)
        for i, s in enumerate((1, -1)):
            hand = hands[i] if hands else (s * 0.25, 0.14, 0.86)
            elbow = (s * 0.31, 0.06, 1.12 * h)
            b.bar(sleeve, (s * 0.17, 0, 1.36 * h), elbow, 0.10)
            b.bar(tone, elbow, (hand[0], hand[1], hand[2] * h), 0.065)
        if plays == "pipes":
            for k in range(8):
                b.cyl("cane", -0.16 + k * 0.045, 0.19, (1.46 - 0.05 - 0.035 * k) * h - 0.05, 1.47 * h, 0.021, n=6)
            b.box("poncho1", -0.18, 0.18, 0.17, 0.225, 1.36 * h, 1.385 * h)
        elif plays == "bongos":
            for u, w in ((-0.15, 0.135), (0.16, 0.165)):
                b.cyl("drum", u, 0.36, 0.76 * h, 0.96 * h, w * 0.88, w, 14)
                b.cyl("skin", u, 0.36, 0.955 * h, 0.975 * h, w * 1.02, w * 1.0, 14)
            for u, v in ((-0.25, 0.25), (0.27, 0.25), (0.0, 0.62)):
                b.bar("hair1", (0, 0.36, 0.78 * h), (u, v, 0), 0.035)
        elif plays == "bombo":
            with b.push(0, 0.34, 0.86 * h, 0):
                b.cyl("drum", 0, 0, -0.22, 0.22, 0.27, n=16)
                for z in (-0.24, 0.18):
                    b.cyl("skin", 0, 0, z, z + 0.06, 0.285, n=16)
        elif plays == "charango":
            b.ball("drum", -0.10, 0.25, 1.08 * h, 0.13, 1.25, 10)
            b.bar("lintel", (-0.02, 0.26, 1.12 * h), (0.42, 0.24, 1.27 * h), 0.05)


def llama(b, x, y, turn, r, s=1.0, graze=False):
    """Llama with a woven blanket or red tassels in its ears."""
    c, c2 = r.choice([("wool1", "wool1"), ("wool2", "wool1"), ("wool3", "wool3"), ("wool1", "wool2")])
    with b.push(x, -y, rise(y), turn):
        for u in (-0.42, 0.40):
            for v in (-0.13, 0.13):
                b.cyl(c2, u * s, v * s, 0, 0.62 * s, 0.045 * s, 0.085 * s, 8)
                b.box("hair1", (u - 0.05) * s, (u + 0.07) * s, (v - 0.05) * s, (v + 0.05) * s, 0, 0.06 * s)
        for k in range(7):                                                     # woolly body
            u = -0.48 + k * 0.155
            b.ball(c, u * s, 0, (0.86 + 0.03 * math.sin(k)) * s, (0.25 + 0.035 * math.sin(k * 1.1 + 0.4)) * s, 1.05, 12)
        b.ball(c, -0.68 * s, 0, 0.95 * s, 0.10 * s, 1.3, 8)
        if graze:
            pts = [(0.52, 0.95), (0.80, 0.72), (0.98, 0.42), (1.05, 0.22)]
        else:
            pts = [(0.50, 0.98), (0.66, 1.22), (0.72, 1.45), (0.74, 1.62)]
        for (u0, z0), (u1, z1) in zip(pts, pts[1:]):
            for t in (0.0, 0.33, 0.66):
                b.ball(c, (u0 + (u1 - u0) * t) * s, 0, (z0 + (z1 - z0) * t) * s, (0.15 - 0.012 * t) * s, 1, 10)
        hu, hz = pts[-1]
        d = (0.16, -0.10) if graze else (0.20, -0.02)
        b.ball(c2, hu * s, 0, hz * s, 0.115 * s, 1, 10)
        b.bar(c2, (hu * s, 0, hz * s), ((hu + d[0]) * s, 0, (hz + d[1]) * s), 0.11 * s)
        b.bar("hair1", ((hu + d[0]) * s, 0, (hz + d[1]) * s), ((hu + d[0] * 1.15) * s, 0, (hz + d[1] * 1.15) * s), 0.07 * s)
        for v in (-1, 1):
            b.bar(c2, (hu * s, v * 0.06 * s, (hz + 0.07) * s), ((hu - 0.02) * s, v * 0.09 * s, (hz + 0.26) * s), 0.04 * s)
            b.ball(r.choice(["poncho1", "trim"]), (hu - 0.02) * s, v * 0.10 * s, (hz + 0.10) * s, 0.04 * s, 1.4, 6)
        if r.random() < 0.6:
            q = r.choice(["poncho1", "poncho3", "poncho2"])
            b.cyl(q, -0.02 * s, 0, 0.88 * s, 1.17 * s, 0.31 * s, 0.10 * s, 12)
            b.cyl("trim", -0.02 * s, 0, 0.88 * s, 0.93 * s, 0.315 * s, 0.30 * s, 12)


def life(b):
    r = random.Random(12)
    # the band on its platform: panpipes, charango, bongos, bombo
    with b.push(at(1655, 25.3), -25.3):
        b.box("ashlar", -3.1, 3.1, -1.0, 1.0, 0, 0.62)
        b.box("lintel", -3.2, 3.2, -1.1, 1.1, 0.62, 0.74)
    for k, (what, px, y) in enumerate((("pipes", 1560, 25.6), ("charango", 1618, 25.2), ("bongos", 1682, 25.0), ("bombo", 1750, 25.5))):
        x = at(px, y)
        person(b, x, y, math.degrees(math.atan2(x, y)) * -1 + (6 - 4 * k), r, what, 0.74)
    for px, y, n in ((-190, 26, 2), (560, 29, 3), (1010, 41, 2), (1230, 34, 3), (1870, 27.5, 3), (2290, 29, 3), (820, 60, 3), (1370, 55, 3)):
        for k in range(n):
            x = at(px, y) + (k - (n - 1) / 2) * r.uniform(0.75, 0.95)
            d = y + r.uniform(-0.6, 0.6)
            person(b, x, d, math.degrees(math.atan2(x, d)) * -1 + r.uniform(-28, 28), r)
    for px, y, turn, s, g in ((255, 30, 12, 1.05, False), (165, 33, 196, 1.0, True), (60, 28.5, -20, 0.95, False), (735, 36, 170, 1.0, True), (790, 39, 15, 0.7, False),
                              (1120, 52, 8, 1.0, True), (1190, 58, 190, 1.0, False), (985, 74, 0, 1.0, True), (2130, 31, 200, 1.05, False), (2440, 27.5, 170, 1.0, True)):
        llama(b, at(px, y), y, turn, r, s, g)


def plants(mats):
    """The single tree on the lawn, bushes in the ruins, tufts of grass along the walls."""
    col = bpy.context.scene.collection
    r = random.Random(7)

    def put(me, x, y, z=0.0, s=1.0, turn=0.0):
        o = bpy.data.objects.new(me.name, me)
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Scale(s, 4)
        col.objects.link(o)

    lumps = [(0, 0, 0, 1.0)] + [(r.uniform(-0.95, 0.95), r.uniform(-0.8, 0.8), r.uniform(-0.35, 0.55), r.uniform(0.42, 0.7)) for _ in range(10)]

    def crown(q):
        lx, ly, lz, s = q.choice(lumps)
        while True:
            p = [q.uniform(-1, 1) for _ in range(3)]
            d = math.sqrt(sum(c * c for c in p))
            if 0.55 < d <= 1:
                break
        k = 2.2 * s / d * d ** 0.35
        return (lx * 2.6 + p[0] * k, ly * 2.6 + p[1] * k, 5.4 + lz * 2.6 + p[2] * k * 0.8), p

    tree = leaves("tree", mats["leaf"], 9000, 0.24, crown, 3)
    x, y = at(1062, 78), 78.0
    put(tree, x, y, rise(y), 1.25)
    t = Builder()
    for lx, ly, lz, s in lumps:
        t.ball("core", x + 1.25 * lx * 2.6, -(y + 1.25 * ly * 2.6), rise(y) + 1.25 * (5.4 + lz * 2.6), 2.2 * s, 0.8, 10)
    t.cyl("bark", x, -y, 0, rise(y) + 5.4, 0.42, 0.24, 9)
    for a in (0.3, 2.4, 4.4):
        t.bar("bark", (x, -y, rise(y) + 3.2), (x + 2.6 * math.cos(a), -y + 2.0 * math.sin(a), rise(y) + 6.6), 0.2)
    t.finish(mats, "tree_")

    def bush(q):
        p = [q.gauss(0, 1) for _ in range(3)]
        d = math.sqrt(sum(c * c for c in p))
        k = q.uniform(0.7, 1.0) / d
        return (p[0] * k, p[1] * k, abs(p[2]) * k * 0.9), p

    kinds = [leaves("bush%d" % i, mats[m], 700, 0.16, bush, 20 + i) for i, m in enumerate(("leaf", "leaf2", "leaf"))]
    for _ in range(230):                                                       # on the terraces of the town and of the fields
        x, y, z = r.choice(SPOTS)
        put(r.choice(kinds), x + r.uniform(-2, 2), y + r.uniform(-1, 1), z, r.uniform(0.5, 1.5), r.uniform(0, 6))

    def row(q):                                                                # a metre and a half of maize
        x, z = q.uniform(-0.85, 0.85), q.uniform(0.0, 1.55)
        return (x, q.uniform(-0.3, 0.3), z), (q.uniform(-1, 1), -1.0, 0.5)

    maize = [leaves("maize%d" % i, mats[m], 190, 0.27, row, 60 + i) for i, m in enumerate(("blade", "leaf2", "maize"))]
    for x, y, z in EDGES:
        put(maize[0 if r.random() < 0.7 else 1], x, y, z, r.uniform(0.55, 0.95), r.uniform(-0.4, 0.4))
    for x, y, z, k in CROPS:
        if r.random() < 0.93:
            put(maize[(k * 7 + int((x + y) / 14)) % 3], x, y, z, r.uniform(0.75, 1.35), r.uniform(-0.5, 0.5))

    def tuft(q):
        a = q.uniform(0, 6.28)
        return (0.13 * math.cos(a) * q.random(), 0.13 * math.sin(a) * q.random(), q.uniform(0.02, 0.24)), (math.cos(a), math.sin(a), 0.2)

    grass = [leaves("tuft%d" % i, mats["blade"], 34, 0.085, tuft, 40 + i) for i in range(3)]
    bloom = leaves("bloom", mats["bloom"], 26, 0.030, tuft, 50)
    for _ in range(620):
        x = at(r.uniform(-400, 2650), EDGE)
        y = EDGE + r.choice([-1, 1, 1]) * r.uniform(0.38, 0.55) if r.random() < 0.40 else EDGE + r.uniform(0.6, 14)
        put(r.choice(grass), x * y / EDGE, y, rise(y), r.uniform(0.5, 1.15), r.uniform(0, 6))
        if r.random() < 0.16:
            put(bloom, x + 0.1, y, 0.05, 1.2, r.uniform(0, 6))


SPOTS = []


# ---------------------------------------------------------------------------
# materials and light
# ---------------------------------------------------------------------------
def fitted(size, high=1.25, joint=0.055, dark=(0.30, 0.27, 0.24), relief_=0.5, tint=0.30, flat=False):
    """Stones of the Inca: every one with its own shape, fitted without gaps. size = stones per metre."""
    def extra(N, L, geo, col):
        mp = N.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (size, size, size * high)
        L.new(geo.outputs["Position"], mp.inputs["Vector"])
        cell = N.new("ShaderNodeTexVoronoi")
        cell.inputs["Scale"].default_value = 1.0
        cell.inputs["Randomness"].default_value = 0.85
        edge = N.new("ShaderNodeTexVoronoi")
        edge.feature = "DISTANCE_TO_EDGE"
        edge.inputs["Scale"].default_value = 1.0
        edge.inputs["Randomness"].default_value = 0.85
        for q in (cell, edge):
            q.voronoi_dimensions = "2D" if flat else "3D"
            L.new(mp.outputs["Vector"], q.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateColor")
        L.new(cell.outputs["Color"], sep.inputs[0])
        shade = N.new("ShaderNodeValToRGB")
        shade.color_ramp.elements[0].color = (1 - tint, 1 - tint, 1 - tint * 0.9, 1)
        shade.color_ramp.elements[1].color = (1 + tint, 1 + tint * 0.95, 1 + tint * 0.85, 1)
        for at_, c in ((0.33, (1.06, 0.99, 0.90, 1)), (0.66, (0.93, 0.98, 1.05, 1))):          # some reddish, some bluish
            shade.color_ramp.elements.new(at_).color = c
        L.new(sep.outputs[0], shade.inputs["Fac"])
        m1 = N.new("ShaderNodeMixRGB")
        m1.blend_type, m1.inputs[0].default_value = "MULTIPLY", 1.0
        L.new(col, m1.inputs[1])
        L.new(shade.outputs["Color"], m1.inputs[2])
        gap = N.new("ShaderNodeValToRGB")
        gap.color_ramp.elements[0].position, gap.color_ramp.elements[1].position = joint * 0.35, joint
        L.new(edge.outputs["Distance"], gap.inputs["Fac"])
        m2 = N.new("ShaderNodeMixRGB")
        L.new(gap.outputs["Color"], m2.inputs[0])
        m2.inputs[1].default_value = (*dark, 1)
        L.new(m1.outputs[0], m2.inputs[2])
        round_ = N.new("ShaderNodeValToRGB")
        round_.color_ramp.interpolation = "EASE"
        round_.color_ramp.elements[1].position = 0.09
        L.new(edge.outputs["Distance"], round_.inputs["Fac"])
        bump = N.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = relief_
        bump.inputs["Distance"].default_value = 0.10 / size
        L.new(round_.outputs["Color"], bump.inputs["Height"])
        L.new(bump.outputs["Normal"], N["Principled BSDF"].inputs["Normal"])
        return m2.outputs[0]
    return extra


def cliffs(green, dark_green, snow=False):
    """Granite where it is steep, forest on the ledges (or snow)."""
    def extra(N, L, geo, col):
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Normal"], sep.inputs[0])
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = (0.006 if snow else 0.05), 6.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        a = N.new("ShaderNodeMath")
        a.operation = "MULTIPLY_ADD"
        L.new(n.outputs["Fac"], a.inputs[0])
        a.inputs[1].default_value = 0.75
        L.new(sep.outputs["Z"], a.inputs[2])
        ramp = N.new("ShaderNodeValToRGB")
        lo, hi = (0.92, 1.06) if snow else (0.60, 0.72)
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = lo, hi
        L.new(a.outputs[0], ramp.inputs["Fac"])
        n2 = N.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = (0.02 if snow else 0.16), 5.0
        L.new(geo.outputs["Position"], n2.inputs["Vector"])
        g = N.new("ShaderNodeValToRGB")
        g.color_ramp.elements[0].position, g.color_ramp.elements[1].position = 0.35, 0.65
        g.color_ramp.elements[0].color, g.color_ramp.elements[1].color = (*dark_green, 1), (*green, 1)
        L.new(n2.outputs["Fac"], g.inputs["Fac"])
        m = N.new("ShaderNodeMixRGB")
        L.new(ramp.outputs["Color"], m.inputs[0])
        L.new(col, m.inputs[1])
        L.new(g.outputs["Color"], m.inputs[2])
        return m.outputs[0]
    return extra


def lawn(N, L, geo, col):
    """Short grass, bleached in patches and along the trodden path."""
    n = N.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 0.09, 5.0
    L.new(geo.outputs["Position"], n.inputs["Vector"])
    g = N.new("ShaderNodeValToRGB")
    g.color_ramp.elements[0].position, g.color_ramp.elements[1].position = 0.38, 0.68
    g.color_ramp.elements[0].color, g.color_ramp.elements[1].color = (0.80, 0.95, 0.75, 1), (1.55, 1.22, 0.95, 1)
    L.new(n.outputs["Fac"], g.inputs["Fac"])
    m = N.new("ShaderNodeMixRGB")
    m.blend_type, m.inputs[0].default_value = "MULTIPLY", 1.0
    L.new(col, m.inputs[1])
    L.new(g.outputs["Color"], m.inputs[2])
    return m.outputs[0]


def materials(night):
    M = Materials((0.085, 0.075, 0.19) if night else (0.50, 0.65, 0.85), 1500 if night else 1650)
    M.make("wall", (0.50, 0.475, 0.41), streaks=0.25, vary=0.22, scale=0.6, extra=fitted(1.5))
    M.make("ashlar", (0.52, 0.50, 0.45), streaks=0.25, vary=0.18, scale=0.7, extra=fitted(2.3, 1.5))
    M.make("lintel", (0.45, 0.43, 0.385), vary=0.22, scale=1.6, bump=0.25)
    M.make("rock", (0.385, 0.375, 0.345), vary=0.28, scale=2.2, bump=0.35)
    M.make("dark", (0.035, 0.03, 0.03))
    M.make("grass", (0.15, 0.27, 0.055), vary=0.35, scale=0.8, extra=lawn)
    M.make("lawn", (0.155, 0.285, 0.055), vary=0.25, scale=1.6, extra=lawn)
    M.make("paving", (0.36, 0.34, 0.31) if night else (0.425, 0.40, 0.355), rough=0.45 if night else 0.85, vary=0.28, scale=0.45,
           extra=fitted(1.75, 1.0, 0.040, (0.12, 0.16, 0.055), 0.45, 0.24, True))
    M.make("mountain", (0.33, 0.315, 0.29), vary=0.4, scale=0.06, streaks=0.5, extra=cliffs((0.10, 0.20, 0.035), (0.03, 0.08, 0.02)))
    M.make("range", (0.30, 0.29, 0.28), vary=0.3, scale=0.02, extra=cliffs((0.10, 0.18, 0.06), (0.05, 0.10, 0.04)))
    M.make("snow", (0.28, 0.29, 0.33), vary=0.3, scale=0.01, extra=cliffs((0.90, 0.93, 0.98), (0.80, 0.86, 0.95), True))
    M.make("thatch", (0.46, 0.34, 0.16), vary=0.30, scale=3.0, streaks=0.3)
    M.make("thatch2", (0.36, 0.26, 0.12), vary=0.3, scale=3.0)
    M.make("leaf", (0.085, 0.19, 0.035), rough=0.6, vary=0.5, scale=0.9)
    M.make("leaf2", (0.22, 0.34, 0.06), rough=0.6, vary=0.5, scale=0.9)
    M.make("blade", (0.30, 0.52, 0.085), rough=0.7, vary=0.4, scale=2.0)
    M.make("maize", (0.58, 0.55, 0.10), rough=0.7, vary=0.4, scale=1.5)
    M.make("bloom", (0.80, 0.35, 0.05), vary=0.3, scale=2.0)
    M.make("core", (0.02, 0.04, 0.012))
    M.make("bark", (0.13, 0.10, 0.075), vary=0.35, scale=4.0)
    M.make("clay", (0.42, 0.17, 0.08), vary=0.2, scale=3.0)
    M.make("clay2", (0.55, 0.25, 0.11), vary=0.15)
    M.make("flame", (1.0, 0.5, 0.1), emit=(1.0, 0.40, 0.09), power=6.0)
    for n, c in (("skin1", (0.42, 0.23, 0.14)), ("skin2", (0.34, 0.18, 0.11)), ("hair1", (0.022, 0.018, 0.018)), ("trousers", (0.05, 0.05, 0.07)), ("shirt1", (0.74, 0.71, 0.65)),
                 ("poncho1", (0.50, 0.035, 0.045)), ("poncho2", (0.05, 0.13, 0.34)), ("poncho3", (0.36, 0.13, 0.045)), ("trim", (0.80, 0.52, 0.10)), ("cap", (0.10, 0.36, 0.22)),
                 ("skirt1", (0.55, 0.03, 0.16)), ("skirt2", (0.04, 0.22, 0.28)), ("skirt3", (0.03, 0.03, 0.05)), ("felt", (0.16, 0.09, 0.05)), ("felt2", (0.60, 0.55, 0.45)),
                 ("cane", (0.66, 0.50, 0.22)), ("drum", (0.38, 0.16, 0.06)), ("skin", (0.78, 0.70, 0.54)), ("wool1", (0.76, 0.71, 0.62)), ("wool2", (0.36, 0.20, 0.10)),
                 ("wool3", (0.55, 0.40, 0.25))):
        M.make(n, c, vary=0.10, scale=3.0)
    return M


def lights(night, rows):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    if not night:
        bg.inputs[0].default_value = (0.52, 0.68, 1.0, 1)
        bg.inputs[1].default_value = 0.52
        s = light("sun", "SUN", (0, 0, 50), 4.9, (1.0, 0.88, 0.70), aim=(0.42, 0.66, 49.38))
        s.data.angle = math.radians(0.6)
        return
    bg.inputs[0].default_value = (0.14, 0.16, 0.42, 1)
    bg.inputs[1].default_value = 0.44
    s = light("dusk", "SUN", (0, 0, 50), 0.62, (1.0, 0.42, 0.34), aim=(0.93, 0.26, 49.80))          # last light from the left
    s.data.angle = math.radians(5)
    s = light("moon", "SUN", (0, 0, 50), 0.12, (0.55, 0.68, 1.0), aim=(-0.4, 0.7, 49.3))
    s.data.angle = math.radians(2)
    gold = (1.0, 0.60, 0.27)
    for px, y in FIRES:
        light("fire", "POINT", (at(px, y), y - 0.1, 2.35), 330, (1.0, 0.52, 0.20), 0.22)
    r = random.Random(2)
    for o, z in rows[:5]:                                      # fires behind the houses shine through doors and windows
        for p, q in zip(o, o[1:]):
            for f in (0.2, 0.5, 0.8):
                x, y = (p[i] + (q[i] - p[i]) * f for i in (0, 1))
                light("home", "POINT", (x + 3.6, y + 2.9, z + 1.5), 260, gold, 0.35)
                if r.random() < 0.65:
                    light("row", "SPOT", (x - 1.6, y - 1.6, z - 1.2), 330, gold, 0.4, (x + 3, y + 2.4, z + 2.4), 120)
    for deg in range(222, 352, 13):                            # foot of the fields
        c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        for k, e in ((0, 3000), (4, 1500), (8, 1300)):
            u, v = 80 - 5.3 * k, 66 - 4.7 * k
            light("field", "SPOT", (-137 + (u + 7) * c, 152 + (v + 7) * q, k * 3.15 + (3.6 if k == 0 else 0.8)), e, gold, 0.6,
                  (-137 + (u - 9) * c, 152 + (v - 9) * q, k * 3.15 + 9), 115)
    hx = at(705, 138)
    for du in (-18, -6, 6, 18):
        light("hill", "SPOT", (hx + du, 138 - 27, 4.0), 3300, gold, 0.8, (hx + du * 0.6, 138, 14), 95)
    for px in (760, 930, 1100, 1270, 1430):
        light("far", "SPOT", (at(px, 142), 142, 4.4), 3000, gold, 0.8, (at(px, 156), 156, 9), 110)
    light("lawn", "SPOT", (0, 40, 16), 5200, (1.0, 0.70, 0.45), 3.0, (0, 60, 0), 130)
    # the fighters' part of the terrace gets its own warm pool
    light("square", "SPOT", (0, 2, 13), 3300, (1.0, 0.74, 0.48), 2.5, (0, 11, 0), 125)


def main():
    a = sys.argv[1:]
    night = a[0] == "night"
    opt = dict(zip(a[1::2], a[2::2]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = materials(night)
    b = Builder()
    fields(b)
    sun_hill(b)
    rows = town(b)
    far_side(b)
    border(b)
    life(b)
    for px, y in FIRES:
        fire_bowl(b, at(px, y), y, night)
    b._add("paving", [(-60, 10, 0), (60, 10, 0), (60, -EDGE, 0), (-60, -EDGE, 0)], [(0, 3, 2, 1)])
    b._add("lawn", [(-400, -EDGE, -0.02), (400, -EDGE, -0.02), (400, -26, -0.02), (-400, -26, -0.02),
                    (400, -200, rise(200) - 0.02), (-400, -200, rise(200) - 0.02)], [(0, 3, 2, 1), (3, 5, 4, 2)])
    b.finish(mats, "")
    for o, z in rows:
        for p, q in zip(o, o[1:]):
            SPOTS.extend((p[0] + (q[0] - p[0]) * f + 0.8, p[1] + (q[1] - p[1]) * f + 0.7, z) for f in (0.1, 0.3, 0.5, 0.7, 0.9))
    plants(mats)
    mountains(mats)
    clouds(*TONES[night])
    lights(night, rows)
    if "--part" in opt:                                                         # only this piece of the canvas: x0,x1,y0,y1
        x0, x1, y0, y1 = (float(v) for v in opt["--part"].split(","))
        q = bpy.context.scene.render
        q.use_border = q.use_crop_to_border = True
        q.border_min_x, q.border_max_x = (x0 + 320) / 2880, (x1 + 320) / 2880
        q.border_min_y, q.border_max_y = 1 - y1 / 1440, 1 - y0 / 1440
        opt["--scale"] = opt.get("--scale", "0.999")                            # a preview, not the finished picture
    render("machu_picchu_" + a[0] + ("_part" if "--part" in opt else ""), opt, 0.9 if night else 0.12)


if __name__ == "__main__":
    main()
