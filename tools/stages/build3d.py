"""Small helpers to build stage scenery from code: one mesh per material,
filled with boxes, extruded outlines, cylinders and arches in a local frame
(u = right, v = towards the viewer, z = up; metres)."""
import math
import random

import bpy
from mathutils import Matrix, Vector


def ramp(n, a, b):
    return [a + (b - a) * i / n for i in range(n + 1)]


def round_arch(w, h, n=8):
    """Outline of a round-headed opening, foot in the middle at (0, 0)."""
    r = w / 2
    return [(-r, 0), (r, 0)] + [(r * math.cos(t), h - r + r * math.sin(t)) for t in ramp(n, 0, math.pi)]


def pointed_arch(w, h, n=6):
    """Gothic opening: two arcs with the radius of the full width."""
    s = h - w * math.sqrt(3) / 2
    right = [(-w / 2 + w * math.cos(t), s + w * math.sin(t)) for t in ramp(n, 0, math.pi / 3)]
    return [(-w / 2, 0), (w / 2, 0)] + right + [(-x, z) for x, z in reversed(right[:-1])]


def rect(w, h):
    return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]


def disc(r, n=20):
    return [(r * math.cos(t), r * math.sin(t)) for t in [2 * math.pi * i / n for i in range(n)]]


class Builder:
    def __init__(self):
        self.parts = {}
        self.m = Matrix.Identity(4)
        self._stack = []

    # frames ---------------------------------------------------------------
    def push(self, u=0.0, v=0.0, z=0.0, turn=0.0):
        """Local frame at (u, v, z) of the current one, turned about z (degrees)."""
        self._stack.append(self.m)
        self.m = self.m @ Matrix.Translation((u, -v, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.m = self._stack.pop()

    def _add(self, mat, pts, faces, smooth=False):
        v, f, s = self.parts.setdefault(mat, ([], [], []))
        o = len(v)
        v += [self.m @ Vector((p[0], -p[1], p[2])) for p in pts]
        f += [tuple(i + o for i in q) for q in faces]
        s += [smooth] * len(faces)

    # shapes ---------------------------------------------------------------
    def box(self, mat, u0, u1, v0, v1, z0, z1):
        self.extrude(mat, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], v0, v1)

    def extrude(self, mat, outline, v0, v1, u=0.0, z=0.0):
        n = len(outline)
        pts = [(x + u, v1, y + z) for x, y in outline] + [(x + u, v0, y + z) for x, y in outline]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]
        self._add(mat, pts, faces)

    def roof(self, mat, u0, u1, profile):
        """Prism along u with the outline (v, z)."""
        n = len(profile)
        pts = [(u0, v, z) for v, z in profile] + [(u1, v, z) for v, z in profile]
        self._add(mat, pts, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
                  + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])

    def frame(self, mat, outer, inner, v0, v1, u=0.0, z=0.0):
        """Ring between two outlines with the same number of points."""
        n = len(outer)
        P = [(x + u, v1, y + z) for x, y in outer] + [(x + u, v1, y + z) for x, y in inner]
        P += [(x + u, v0, y + z) for x, y in outer] + [(x + u, v0, y + z) for x, y in inner]
        F = []
        for i in range(n):
            j = (i + 1) % n
            F += [(i, j, j + n, i + n), (j, i, i + 2 * n, j + 2 * n), (i + n, j + n, j + 3 * n, i + 3 * n)]
        self._add(mat, P, F)

    def cyl(self, mat, u, v, z0, z1, r0, r1=None, n=12, a0=0.0, a1=360.0, smooth=True):
        r1 = r0 if r1 is None else r1
        full = a1 - a0 >= 360
        k = n if full else n + 1
        an = [math.radians(a0 + (a1 - a0) * i / n) for i in range(k)]
        pts = [(u + r0 * math.cos(a), v + r0 * math.sin(a), z0) for a in an]
        pts += [(u + r1 * math.cos(a), v + r1 * math.sin(a), z1) for a in an]
        self._add(mat, pts, [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(n)], smooth)
        self._add(mat, pts[k:], [tuple(range(k))[::-1]])

    def ball(self, mat, u, v, z, r, sz=1.0, n=14, half=False):
        rows = n // 2
        lo = 0.0 if half else -math.pi / 2
        pts, F = [], []
        for i in range(rows + 1):
            t = lo + (math.pi / 2 - lo) * i / rows
            pts += [(u + r * math.cos(t) * math.cos(2 * math.pi * k / n), v + r * math.cos(t) * math.sin(2 * math.pi * k / n),
                     z + r * sz * math.sin(t)) for k in range(n)]
        for i in range(rows):
            F += [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for k in range(n)]
        self._add(mat, pts, F, True)

    def bar(self, mat, a, b, w):
        """Square beam from point a to b (u, v, z)."""
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        s = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized() * w / 2
        t = d.cross(s).normalized() * w / 2
        pts = [p + q for p in (a, b) for q in (s + t, s - t, -s - t, -s + t)]
        self._add(mat, pts, [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)])

    # building parts ---------------------------------------------------------
    def window(self, outline, u, z, wall, glass, trim=0.35, deep=0.4, sill=True, v=0.0):
        """Opening with a raised surround. outline(w, h) -> points, given as (function, w, h)."""
        fn, w, h = outline
        big = [(x * (w + 2 * trim) / w, y * (h + trim) / h) for x, y in fn(w, h)]
        self.frame(wall, big, fn(w, h), v - 0.1, v + deep, u, z)
        self.extrude(glass, fn(w, h), v - 0.1, v + 0.06, u, z)
        if sill:
            self.box(wall, u - w / 2 - trim * 1.4, u + w / 2 + trim * 1.4, v - 0.1, v + deep * 1.6, z - 0.3, z)

    def balustrade(self, mat, u0, u1, v, z, h=1.1, step=0.8, deep=0.35):
        self.box(mat, u0, u1, v - deep, v, z, z + 0.22 * h)
        self.box(mat, u0, u1, v - deep, v, z + 0.8 * h, z + h)
        n = max(1, int((u1 - u0) / step))
        for i in range(n + 1):
            x = u0 + (u1 - u0) * i / n
            self.box(mat, x - 0.13, x + 0.13, v - deep * 0.8, v - deep * 0.2, z + 0.2 * h, z + 0.82 * h)

    def pinnacle(self, mat, u, v, z, w, h):
        """Gothic pinnacle: square shaft, gablets, crocketed spire."""
        s = h * 0.42
        self.box(mat, u - w / 2, u + w / 2, v - w, v, z, z + s)
        self.box(mat, u - w * 0.65, u + w * 0.65, v - w * 1.15, v + w * 0.15, z + s, z + s + 0.25)
        self.cyl(mat, u, v - w / 2, z + s, z + h, w * 0.55, 0.05, 4, 45, 405, False)
        for k in (0.25, 0.5, 0.72):
            self.ball(mat, u, v - w / 2, z + s + (h - s) * k, w * 0.62 * (1 - k) + 0.12, 0.45, 6)
        self.ball(mat, u, v - w / 2, z + h, 0.22 * w + 0.08, 1.0, 6)

    # finish -----------------------------------------------------------------
    def finish(self, mats, prefix):
        for name, (v, f, s) in self.parts.items():
            me = bpy.data.meshes.new(prefix + name)
            me.from_pydata([tuple(p) for p in v], [], f)
            me.polygons.foreach_set("use_smooth", s)
            me.materials.append(mats[name])
            me.update()
            ob = bpy.data.objects.new(prefix + name, me)
            bpy.context.scene.collection.objects.link(ob)
        self.parts = {}


def leaves(name, mat, count, size, shape, seed=1):
    """Mesh of small randomly turned leaf quads. shape(rng) -> (point, outward)."""
    rng = random.Random(seed)
    V, F = [], []
    for _ in range(count):
        p, out = shape(rng)
        n = (Vector(out) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 1))) * 0.9).normalized()
        a = n.orthogonal().normalized()
        a.rotate(Matrix.Rotation(rng.uniform(0, 6.3), 3, n))
        b = n.cross(a)
        s = size * rng.uniform(0.6, 1.2)
        o = len(V)
        p = Vector(p)
        V += [p - a * s, p + b * s * 0.5, p + a * s, p - b * s * 0.5]
        F.append((o, o + 1, o + 2, o + 3))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in V], [], F)
    me.materials.append(mat)
    return me


# ---------------------------------------------------------------------------
# materials: every one fades into the air colour with the distance
# ---------------------------------------------------------------------------
class Materials(dict):
    def __init__(self, air, reach):
        super().__init__()
        self.air, self.reach = air, reach

    def make(self, name, color, rough=0.9, vary=0.18, scale=0.35, streaks=0.0, emit=None, power=0.0, bump=0.0, extra=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        bsdf = N["Principled BSDF"]
        out = N["Material Output"]
        bsdf.inputs["Roughness"].default_value = rough
        geo = N.new("ShaderNodeNewGeometry")
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 6.0
        L.new(geo.outputs["Position"], noise.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].position, cr.color_ramp.elements[1].position = 0.3, 0.72
        cr.color_ramp.elements[0].color = [c * (1 - vary) for c in color] + [1]
        cr.color_ramp.elements[1].color = [min(1, c * (1 + vary)) for c in color] + [1]
        L.new(noise.outputs["Fac"], cr.inputs["Fac"])
        col = cr.outputs["Color"]
        if streaks:                       # rain marks: noise stretched along z
            mp = N.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (0.9, 0.9, 0.05)
            L.new(geo.outputs["Position"], mp.inputs["Vector"])
            n2 = N.new("ShaderNodeTexNoise")
            n2.inputs["Scale"].default_value = 1.0
            n2.inputs["Detail"].default_value = 4.0
            L.new(mp.outputs["Vector"], n2.inputs["Vector"])
            r2 = N.new("ShaderNodeValToRGB")
            r2.color_ramp.elements[0].position, r2.color_ramp.elements[1].position = 0.35, 0.6
            r2.color_ramp.elements[0].color = (1 - streaks, 1 - streaks, 1 - streaks * 0.9, 1)
            L.new(n2.outputs["Fac"], r2.inputs["Fac"])
            mx = N.new("ShaderNodeMixRGB")
            mx.blend_type = "MULTIPLY"
            mx.inputs[0].default_value = 1.0
            L.new(col, mx.inputs[1])
            L.new(r2.outputs["Color"], mx.inputs[2])
            col = mx.outputs[0]
        if extra:
            col = extra(N, L, geo, col)
        L.new(col, bsdf.inputs["Base Color"])
        if bump:
            b = N.new("ShaderNodeBump")
            b.inputs["Strength"].default_value = bump
            L.new(noise.outputs["Fac"], b.inputs["Height"])
            L.new(b.outputs["Normal"], bsdf.inputs["Normal"])
        if emit:
            bsdf.inputs["Emission Color"].default_value = (*emit, 1)
            bsdf.inputs["Emission Strength"].default_value = power
        # air
        path = N.new("ShaderNodeLightPath")
        k = N.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = -1.0 / self.reach
        L.new(path.outputs["Ray Length"], k.inputs[0])
        e = N.new("ShaderNodeMath")
        e.operation = "EXPONENT"
        L.new(k.outputs[0], e.inputs[0])
        inv = N.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        L.new(e.outputs[0], inv.inputs[1])
        cam = N.new("ShaderNodeMath")
        cam.operation = "MULTIPLY"
        L.new(inv.outputs[0], cam.inputs[0])
        L.new(path.outputs["Is Camera Ray"], cam.inputs[1])
        haze = N.new("ShaderNodeEmission")
        haze.inputs["Color"].default_value = (*self.air, 1)
        mix = N.new("ShaderNodeMixShader")
        L.new(cam.outputs[0], mix.inputs[0])
        L.new(bsdf.outputs[0], mix.inputs[1])
        L.new(haze.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
        self[name] = m
        return m
