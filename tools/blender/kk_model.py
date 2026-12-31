"""Procedural karateka: meshes, materials and armature.

Everything is generated from code so the character can be rebuilt (and tweaked)
without any binary source asset.  Conventions, in armature space:

    +X = forward (the fighter looks to the right), +Y = fighter's left
    (away from the camera), +Z = up, units = metres.

The rest pose is a neutral standing pose with the arms hanging down.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

from kk_util import Pchip, smooth

# ---------------------------------------------------------------------------
# Skeleton (rest joint positions, left side; right side mirrors Y)
# ---------------------------------------------------------------------------
J = {
    "hips": (0.0, 0.0, 0.98),
    "spine": (0.0, 0.0, 1.08),
    "chest": (0.0, 0.0, 1.24),
    "neck": (0.0, 0.0, 1.50),
    "head": (0.0, 0.0, 1.585),
    "head_top": (0.0, 0.0, 1.81),
    "shoulder": (0.0, 0.188, 1.455),
    "elbow": (0.0, 0.188, 1.165),
    "wrist": (0.0, 0.188, 0.905),
    "hand_end": (0.0, 0.188, 0.80),
    "hipj": (0.0, 0.095, 0.93),
    "knee": (0.0, 0.095, 0.505),
    "ankle": (0.0, 0.095, 0.085),
    "ball": (0.13, 0.095, 0.02),
    "toe_end": (0.20, 0.095, 0.02),
    "knot": (0.132, 0.0, 1.033),
}
SIDES = (("L", 1.0), ("R", -1.0))


def jv(name, side=1.0):
    x, y, z = J[name]
    return Vector((x, y * side, z))


UPPER_ARM = (jv("shoulder") - jv("elbow")).length
FOREARM = (jv("elbow") - jv("wrist")).length
THIGH = (jv("hipj") - jv("knee")).length
SHIN = (jv("knee") - jv("ankle")).length

# part ids for the auxiliary (ink line) pass
PID = {
    "jacket": 1, "sleeve_L": 2, "sleeve_R": 3, "pants_L": 4, "pants_R": 5,
    "belt": 6, "lapel": 7, "skin_head": 8, "skin_chest": 9, "arm_L": 10,
    "arm_R": 11, "leg_L": 12, "leg_R": 13, "hair": 14, "eye": 15, "brow": 16,
    "lapel_under": 17, "belt_end": 18, "ear": 19, "yoke_L": 20, "yoke_R": 21,
}


class SNoise:
    """Cheap smooth pseudo noise (sum of random plane waves), range ~[-1, 1]."""

    def __init__(self, seed, n=6, freq=1.0):
        rng = np.random.default_rng(seed)
        d = rng.normal(size=(n, 3))
        self.dirs = d / np.linalg.norm(d, axis=1)[:, None]
        self.f = freq * (0.6 + rng.random(n) * 1.1)
        self.ph = rng.random(n) * 6.2832
        self.a = 1.0 / np.arange(1, n + 1) ** 0.5

    def __call__(self, p):
        return float(np.sum(self.a * np.sin(self.f * (self.dirs @ np.asarray(p, dtype=float)) + self.ph)) / np.sum(self.a))


# ---------------------------------------------------------------------------
# Generic mesh helpers
# ---------------------------------------------------------------------------
class Builder:
    def __init__(self):
        self.v = []
        self.f = []

    def ring(self, pts):
        i0 = len(self.v)
        self.v.extend([tuple(p) for p in pts])
        return list(range(i0, i0 + len(pts)))

    def bridge(self, r0, r1):
        n = len(r0)
        for j in range(n):
            k = (j + 1) % n
            self.f.append((r0[j], r0[k], r1[k], r1[j]))

    def cap(self, ring, center, flip=False):
        c = len(self.v)
        self.v.append(tuple(center))
        n = len(ring)
        for j in range(n):
            k = (j + 1) % n
            self.f.append((ring[k], ring[j], c) if not flip else (ring[j], ring[k], c))

    def strip(self, r0, r1):
        """Bridge two open point rows."""
        for j in range(len(r0) - 1):
            self.f.append((r0[j], r0[j + 1], r1[j + 1], r1[j]))


def superellipse(cx, cy, z, rx, ry, e, n, mod=None, phase=0.0):
    pts = []
    ex = 2.0 / e
    for j in range(n):
        phi = 2.0 * math.pi * j / n + phase
        c, s = math.cos(phi), math.sin(phi)
        x = rx * math.copysign(abs(c) ** ex, c)
        y = ry * math.copysign(abs(s) ** ex, s)
        k = mod(z, phi, x, y) if mod else 0.0
        r = math.hypot(x, y) or 1.0
        pts.append((cx + x + k * x / r, cy + y + k * y / r, z))
    return pts


class Sections:
    """Stack of horizontal superellipse sections (z, cx, cy, rx, ry, e)."""

    def __init__(self, rows):
        rows = sorted(rows)
        a = np.array(rows, dtype=float)
        self.z0, self.z1 = a[0, 0], a[-1, 0]
        self.p = Pchip(a[:, 0], a[:, 1:])

    def at(self, z):
        return self.p(z)

    def ring(self, z, n, mod=None, grow=0.0, scale=1.0):
        cx, cy, rx, ry, e = self.at(z)
        return superellipse(cx, cy, z, (rx + grow) * scale, (ry + grow) * scale, e, n, mod)

    def point(self, z, phi, grow=0.0):
        cx, cy, rx, ry, e = self.at(z)
        ex = 2.0 / e
        c, s = math.cos(phi), math.sin(phi)
        return Vector((cx + (rx + grow) * math.copysign(abs(c) ** ex, c),
                       cy + (ry + grow) * math.copysign(abs(s) ** ex, s), z))

    def normal(self, z, phi):
        d = 1e-3
        z = min(max(z, self.z0 + d), self.z1 - d)
        t = self.point(z, phi + d) - self.point(z, phi - d)
        u = self.point(z + d, phi) - self.point(z - d, phi)
        return t.cross(u).normalized()


def zrange(z0, z1, step):
    n = max(1, int(round(abs(z1 - z0) / step)))
    return [z0 + (z1 - z0) * i / n for i in range(n + 1)]


def ellipsoid(center, radii, nu=12, nv=8):
    b = Builder()
    cx, cy, cz = center
    rx, ry, rz = radii
    rings = []
    for i in range(1, nv):
        th = math.pi * i / nv
        rings.append(b.ring([(cx + rx * math.sin(th) * math.cos(2 * math.pi * j / nu),
                              cy + ry * math.sin(th) * math.sin(2 * math.pi * j / nu),
                              cz - rz * math.cos(th)) for j in range(nu)]))
    for r0, r1 in zip(rings, rings[1:]):
        b.bridge(r0, r1)
    b.cap(rings[0], (cx, cy, cz - rz))
    b.cap(rings[-1], (cx, cy, cz + rz), flip=True)
    return b


# ---------------------------------------------------------------------------
# Object creation
# ---------------------------------------------------------------------------
class Ctx:
    def __init__(self, coll, arm, mats):
        self.coll, self.arm, self.mats = coll, arm, mats
        self.parts = []

    def add(self, name, b, weight_fn, slots, ids, face_slot=None, subsurf=2, transform=None):
        verts = b.v
        if transform is not None:
            verts = [tuple(transform @ Vector(p)) for p in verts]
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], b.f)
        me.update()
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        for s in slots:
            me.materials.append(self.mats[s])
        if face_slot:
            for p in me.polygons:
                p.material_index = face_slot(p.center)
        # rest position attribute -> stable procedural texturing under deformation
        at = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
        flat = [c for v in me.vertices for c in v.co]
        at.data.foreach_set("vector", flat)
        ob = bpy.data.objects.new(name, me)
        self.coll.objects.link(ob)
        ob["kk_ids"] = [PID[i] for i in ids]
        groups = {}
        for v in me.vertices:
            w = weight_fn(v.co)
            tot = sum(w.values()) or 1.0
            for bone, val in w.items():
                if val <= 1e-4:
                    continue
                g = groups.get(bone)
                if g is None:
                    g = groups[bone] = ob.vertex_groups.new(name=bone)
                g.add([v.index], val / tot, "REPLACE")
        ob.parent = self.arm
        m = ob.modifiers.new("Armature", "ARMATURE")
        m.object = self.arm
        m.use_deform_preserve_volume = True
        if subsurf:
            s = ob.modifiers.new("Subsurf", "SUBSURF")
            s.levels = 1
            s.render_levels = subsurf
        self.parts.append(ob)
        return ob


def rigid(bone):
    return lambda co: {bone: 1.0}


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------
def _principled(name, color, rough, sheen=0.0, sss=0.0, bump=None, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    bs.inputs["Base Color"].default_value = (*color, 1.0)
    bs.inputs["Roughness"].default_value = rough
    for key, val in (("Sheen Weight", sheen), ("Sheen Roughness", 0.45),
                     ("Subsurface Weight", sss), ("Subsurface Scale", 0.012),
                     ("Specular IOR Level", spec)):
        if key in bs.inputs:
            bs.inputs[key].default_value = val
    if sss and "Subsurface Radius" in bs.inputs:
        bs.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    if bump:
        scale, stretch, strength, detail = bump
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "rest"
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        nt.links.new(at.outputs["Vector"], mp.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = 0.55
        if "Distortion" in nz.inputs:
            nz.inputs["Distortion"].default_value = 0.6
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = strength
        bp.inputs["Distance"].default_value = 0.012
        nt.links.new(nz.outputs["Fac"] if "Fac" in nz.outputs else nz.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    return m


def make_materials():
    mats = {
        # slightly cool white heavy cotton for the keikogi
        "gi": _principled("kk_gi", (0.90, 0.905, 0.92), 0.92, sheen=0.25,
                          bump=(13.0, (1.0, 1.0, 0.5), 0.62, 3.0), spec=0.15),
        # the belt is white as well, a touch warmer so it separates from the jacket
        "belt": _principled("kk_belt", (0.95, 0.93, 0.87), 0.8, sheen=0.1,
                            bump=(3.0, (1.0, 1.0, 110.0), 0.5, 0.0), spec=0.2),
        "skin": _principled("kk_skin", (0.80, 0.545, 0.41), 0.55, sss=0.18, spec=0.35),
        "hair": _principled("kk_hair", (0.022, 0.016, 0.013), 0.42, spec=0.5),
        "eye_white": _principled("kk_eye_white", (0.85, 0.85, 0.83), 0.3),
        "eye_dark": _principled("kk_eye_dark", (0.015, 0.01, 0.008), 0.25),
        "lip": _principled("kk_lip", (0.50, 0.27, 0.22), 0.6),
        "skin_dark": _principled("kk_skin_dark", (0.30, 0.17, 0.12), 0.7),
    }
    return mats


_aux_cache = {}


def aux_material(pid):
    """Emission material that encodes part id (R) and camera depth (G)."""
    if pid in _aux_cache:
        return _aux_cache[pid]
    m = bpy.data.materials.new("kk_aux_%02d" % pid)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    cam = nt.nodes.new("ShaderNodeCameraData")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 15.0
    mr.inputs["From Max"].default_value = 25.0
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    comb.inputs["X"].default_value = pid / 32.0
    nt.links.new(cam.outputs["View Z Depth"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"         # flat colours, not lamps: saves most of the time
    _aux_cache[pid] = m
    return m


# ---------------------------------------------------------------------------
# Armature
# ---------------------------------------------------------------------------
BONES = [
    # name, head joint, tail joint, parent, sided
    ("root", (0, 0, 0), (0, 0, 0.25), None, False),
    ("hips", "hips", "spine", "root", False),
    ("spine", "spine", "chest", "hips", False),
    ("chest", "chest", "neck", "spine", False),
    ("neck", "neck", "head", "chest", False),
    ("head", "head", "head_top", "neck", False),
    ("deltoid", "shoulder", "neck", "chest", True),         # follows the arm half way, see kk_pose
    ("upper_arm", "shoulder", "elbow", "chest", True),
    ("forearm", "elbow", "wrist", "upper_arm", True),
    ("hand", "wrist", "hand_end", "forearm", True),
    ("thigh", "hipj", "knee", "hips", True),
    ("shin", "knee", "ankle", "thigh", True),
    ("foot", "ankle", "ball", "shin", True),
    ("toe", "ball", "toe_end", "foot", True),
]
BELT_END_LEN = 0.31


def belt_end_dir(side):
    return Vector((0.10, 0.36 * side, -1.0)).normalized()


def build_armature(coll):
    ad = bpy.data.armatures.new("KaratekaRig")
    arm = bpy.data.objects.new("KaratekaRig", ad)
    coll.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ad.edit_bones

    def pt(j, side):
        return Vector(j) if not isinstance(j, str) else jv(j, side)

    for name, h, t, parent, sided in BONES:
        for sname, side in (SIDES if sided else (("", 1.0),)):
            bname = name + ("." + sname if sided else "")
            b = eb.new(bname)
            b.head, b.tail = pt(h, side), pt(t, side)
            if parent:
                psided = any(p[0] == parent and p[4] for p in BONES)
                b.parent = eb[parent + ("." + sname if psided else "")]
            b.use_connect = False
    for sname, side in SIDES:
        b = eb.new("belt_end." + sname)
        b.head = jv("knot") + Vector((0.0, 0.012 * side, -0.01))
        b.tail = b.head + belt_end_dir(side) * BELT_END_LEN
        b.parent = eb["hips"]
        b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm.show_in_front = True
    return arm


# ---------------------------------------------------------------------------
# Body parts
# ---------------------------------------------------------------------------
JACKET = Sections([
    # z, cx, cy, rx, ry, e
    (0.790, 0.004, 0.0, 0.160, 0.214, 2.25),
    (0.900, 0.004, 0.0, 0.147, 0.202, 2.25),
    (1.000, 0.002, 0.0, 0.121, 0.162, 2.30),
    (1.035, 0.002, 0.0, 0.115, 0.153, 2.30),
    (1.100, 0.004, 0.0, 0.119, 0.159, 2.30),
    (1.240, 0.010, 0.0, 0.131, 0.177, 2.35),
    (1.360, 0.008, 0.0, 0.130, 0.188, 2.30),
    (1.440, 0.000, 0.0, 0.112, 0.190, 2.20),
    (1.485, -0.004, 0.0, 0.090, 0.135, 2.10),
    (1.515, -0.004, 0.0, 0.070, 0.088, 2.00),
    (1.545, -0.002, 0.0, 0.061, 0.067, 2.00),
])
BELT_Z = 1.033
CROSS_Z = 1.235          # where the lapels cross
HEM_Z = 0.790

# lapel centre line of the (upper) left lapel: (z, phi in degrees)
LAPEL_L = [(1.540, 180.0), (1.540, 130.0), (1.535, 98.0), (1.520, 72.0), (1.495, 52.0),
           (1.440, 37.0), (1.340, 19.0), (CROSS_Z, 0.0), (1.140, -18.0), (BELT_Z, -36.0),
           (0.920, -43.0), (HEM_Z + 0.004, -46.0)]
# lapel of the right front panel, disappears under the left one
LAPEL_R = [(1.540, -180.0), (1.540, -130.0), (1.535, -98.0), (1.520, -72.0), (1.495, -52.0),
           (1.440, -37.0), (1.340, -19.0), (CROSS_Z, 0.0), (1.170, 13.0), (1.115, 24.0)]


def _vneck_phi(z):
    """Half opening angle (radians) of the V neck at height z, 0 below the crossing."""
    pts = [(p[0], p[1]) for p in LAPEL_L[2:8]][::-1]
    pts.append((1.545, 112.0))
    zs = [p[0] for p in pts]
    ps = [p[1] for p in pts]
    if z <= zs[0]:
        return 0.0
    return math.radians(float(np.interp(z, zs, ps)))


def torso_weights(co):
    x, y, z = co
    c = smooth((z - 1.17) / 0.16)
    s = smooth((z - 1.00) / 0.12)
    w = {"chest": c, "spine": max(s - c, 0.0), "hips": 1.0 - s}
    if z < 1.0:
        phi = math.atan2(y, x)
        k = 0.56 + 0.2 * math.cos(phi)
        th = smooth((1.0 - z) / 0.2) * k
        sl = smooth(0.5 + y / 0.12)
        w = {"hips": 1.0 - th, "thigh.L": th * sl, "thigh.R": th * (1.0 - sl)}
    return w


def build_jacket(cx):
    n = 40
    fold = SNoise(11, 6, 26.0)

    def mod(z, phi, x, y):
        calm = 1.0 - math.exp(-((z - BELT_Z) / 0.036) ** 2)          # flat under the belt
        # cloth gathers above / below the belt
        g = math.exp(-((z - 1.115) / 0.045) ** 2) + 0.9 * math.exp(-((z - 0.945) / 0.05) ** 2)
        k = 0.0075 * g * math.sin(9.0 * phi + 7.0 * z + 1.2 * math.sin(3.0 * phi))
        # long diagonal tension folds running from the shoulders to the belt
        body = smooth((z - 1.12) / 0.10) * smooth((1.46 - z) / 0.10)
        k += 0.0055 * body * math.sin(5.0 * phi - 13.0 * z + 1.5 * math.sin(2.0 * phi + 4.0 * z))
        # skirt: flared hem with a few deep waves
        hem = smooth((0.96 - z) / 0.15)
        k += 0.012 * hem * math.sin(5.0 * phi + 0.8) + 0.006 * hem * math.sin(11.0 * phi + 9.0 * z)
        k += 0.004 * fold((x, y, z)) * smooth((z - 0.82) / 0.1)
        if z > CROSS_Z - 0.05 and x > 0.0:
            inside = abs(math.atan2(y, x)) - (_vneck_phi(z) + 0.10)
            calm *= smooth(inside / 0.25)
        calm *= smooth((1.50 - z) / 0.04)
        return k * calm

    b = Builder()
    zs = zrange(HEM_Z, 1.545, 0.022)
    rings = [b.ring(JACKET.ring(z, n, mod, grow=-0.017 * smooth((z - 1.492) / 0.03))) for z in zs]
    for r0, r1 in zip(rings, rings[1:]):
        b.bridge(r0, r1)
    # hem thickness (lip turned inwards, open inside)
    lip1 = b.ring(JACKET.ring(HEM_Z - 0.004, n, mod, grow=-0.010))
    lip2 = b.ring(JACKET.ring(HEM_Z + 0.07, n, mod, grow=-0.022))
    b.bridge(lip1, rings[0])
    b.bridge(lip2, lip1)
    top = JACKET.at(1.545)
    b.cap(rings[-1], (top[0], 0.0, 1.548), flip=True)

    cx.add("jacket", b, torso_weights, ["gi"], ["jacket"])

    # bare chest in the V neck: a thin skin patch bounded by the lapel centre lines
    pb = Builder()
    rows = []
    m = 8
    for z in zrange(CROSS_Z - 0.012, 1.540, 0.02):
        half = max(_vneck_phi(z), 0.02)
        rows.append([len(pb.v) + i for i in range(m + 1)])
        pb.v.extend([tuple(JACKET.point(z, half * (2.0 * i / m - 1.0), grow=0.0035)) for i in range(m + 1)])
    for r0, r1 in zip(rows, rows[1:]):
        pb.strip(r0, r1)
    cx.add("chest_skin", pb, torso_weights, ["skin"], ["skin_chest"], subsurf=1)


def _band(path, width, h_top, h_bot, steps=6):
    """Raised cloth band following a (z, phi) path on the jacket surface."""
    zs = [p[0] for p in path]
    ph = [math.radians(p[1]) for p in path]
    t = np.zeros(len(path))
    for i in range(1, len(path)):
        a = JACKET.point(zs[i - 1], ph[i - 1])
        c = JACKET.point(zs[i], ph[i])
        t[i] = t[i - 1] + (c - a).length
    sp = Pchip(t, np.array([zs, ph]).T)
    m = max(2, int(t[-1] / 0.016))
    pts, nrm = [], []
    for i in range(m + 1):
        z, phi = sp(t[-1] * i / m)
        pts.append(JACKET.point(z, phi))
        nrm.append(JACKET.normal(z, phi))
    b = Builder()
    rows = []
    for i, (p, nv) in enumerate(zip(pts, nrm)):
        tan = (pts[min(i + 1, m)] - pts[max(i - 1, 0)]).normalized()
        bi = nv.cross(tan).normalized()
        hw = width * 0.5 * (0.62 + 0.38 * smooth((p.z - 0.95) / 0.10))
        prof = [(-hw, h_bot), (-hw, h_top), (-hw * 0.3, h_top * 1.12), (hw * 0.3, h_top * 1.12), (hw, h_top), (hw, h_bot)]
        rows.append(b.ring([p + bi * u + nv * hgt for u, hgt in prof]))
    for r0, r1 in zip(rows, rows[1:]):
        b.bridge(r0, r1)
    b.cap(rows[0], pts[0], flip=False)
    b.cap(rows[-1], pts[-1], flip=True)
    return b


def build_lapels(cx):
    cx.add("lapel_under", _band(LAPEL_R, 0.044, 0.0045, -0.006), torso_weights, ["gi"], ["lapel_under"], subsurf=1)
    cx.add("lapel", _band(LAPEL_L, 0.046, 0.0085, -0.006), torso_weights, ["gi"], ["lapel"], subsurf=1)


def build_belt(cx):
    n = 32
    b = Builder()
    prof = [(-0.027, -0.004), (-0.027, 0.0075), (-0.021, 0.0105), (0.0, 0.0115), (0.021, 0.0105), (0.027, 0.0075), (0.027, -0.004)]
    rings = [b.ring(JACKET.ring(BELT_Z + dz, n, None, grow=g)) for dz, g in prof]
    for r0, r1 in zip(rings, rings[1:]):
        b.bridge(r0, r1)
    cx.add("belt", b, torso_weights, ["belt"], ["belt"])

    # knot: a rounded block in front of the belly
    k = jv("knot")
    kb = ellipsoid((k.x - 0.004, 0.0, k.z), (0.023, 0.038, 0.030), 10, 6)
    cx.add("belt_knot", kb, torso_weights, ["belt"], ["belt"], subsurf=1)

    # two hanging ends
    for sname, side in SIDES:
        d = belt_end_dir(side)
        h = k + Vector((0.0, 0.012 * side, -0.01))
        across = d.cross(Vector((1, 0, 0))).normalized()
        out = across.cross(d).normalized()
        if out.x < 0:
            out = -out
        eb = Builder()
        rows = []
        segs = 6
        for i in range(segs + 1):
            s = i / segs
            c = h + d * (BELT_END_LEN * s) + out * (0.012 * math.sin(s * math.pi) + 0.004)
            hw, ht = 0.0235, 0.0050
            rows.append(eb.ring([c + across * u + out * w for u, w in
                                 ((-hw, -ht), (-hw, ht), (hw, ht), (hw, -ht))]))
        for r0, r1 in zip(rows, rows[1:]):
            eb.bridge(r0, r1)
        eb.cap(rows[0], h, flip=False)
        eb.cap(rows[-1], h + d * (BELT_END_LEN + 0.004), flip=True)
        cx.add("belt_end_" + sname, eb, rigid("belt_end." + sname), ["belt"], ["belt_end"], subsurf=1)


def limb_weights(upper, lower, zj, delta):
    def fn(co):
        t = smooth((zj + delta - co[2]) / (2.0 * delta))
        return {upper: 1.0 - t, lower: t}
    return fn


def build_legs(cx):
    n = 32
    for sname, side in SIDES:
        y = 0.095 * side
        sec = Sections([
            (1.000, 0.000, 0.090 * side, 0.100, 0.093, 2.1),
            (0.930, 0.000, 0.097 * side, 0.110, 0.101, 2.1),
            (0.780, 0.002, 0.097 * side, 0.100, 0.094, 2.1),
            (0.620, 0.004, 0.096 * side, 0.090, 0.086, 2.05),
            (0.505, 0.008, y, 0.084, 0.081, 2.0),
            (0.400, 0.000, y, 0.081, 0.079, 2.0),
            (0.290, -0.004, y, 0.083, 0.082, 2.0),
            (0.195, -0.004, y, 0.089, 0.088, 2.0),
        ])
        fold = SNoise(21 + (side > 0), 6, 30.0)

        def mod(z, phi, x, yy, fold=fold, side=side):
            k = 0.005 * fold((x, yy, z * 1.6))
            # drapery: long folds running down the leg, deeper towards the hem
            drape = 0.35 + 0.65 * smooth((0.78 - z) / 0.5)
            k += 0.0075 * drape * math.sin(5.0 * phi + 5.5 * z + side + 1.3 * math.sin(7.0 * z))
            # stacked folds at the knee and above the hem
            k += 0.0085 * math.exp(-((z - 0.49) / 0.075) ** 2) * math.sin(62.0 * z + 1.8 * math.cos(phi))
            k += 0.0065 * math.exp(-((z - 0.27) / 0.06) ** 2) * math.sin(80.0 * z + 2.2 * math.sin(phi + 1.0))
            return k * smooth((0.99 - z) / 0.08)

        b = Builder()
        zs = zrange(0.195, 1.0, 0.022)
        rings = [b.ring(sec.ring(z, n, mod)) for z in zs]
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        top = b.ring(sec.ring(1.0, n, None, scale=0.6))
        b.bridge(rings[-1], [i for i in top])
        for i, vi in enumerate(top):
            x, yy, z = b.v[vi]
            b.v[vi] = (x, yy, 1.03)
        b.cap(top, (0.0, 0.090 * side, 1.04), flip=True)
        lip1 = b.ring(sec.ring(0.190, n, None, grow=-0.010))
        lip2 = b.ring(sec.ring(0.270, n, None, grow=-0.024))
        b.bridge(lip1, rings[0])
        b.bridge(lip2, lip1)
        cx.add("pants_" + sname, b, limb_weights("thigh." + sname, "shin." + sname, 0.505, 0.075),
               ["gi"], ["pants_" + sname])

        # bare lower leg
        ssec = Sections([
            (0.470, 0.000, y, 0.050, 0.047, 2.0),
            (0.360, -0.006, y, 0.053, 0.047, 2.0),
            (0.240, -0.004, y, 0.041, 0.038, 2.0),
            (0.140, -0.002, y, 0.033, 0.031, 2.0),
            (0.100, 0.000, y, 0.034, 0.033, 2.0),
            (0.050, 0.004, y, 0.036, 0.034, 2.0),
        ])
        b = Builder()
        rings = [b.ring(ssec.ring(z, 14)) for z in zrange(0.05, 0.47, 0.035)]
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        b.cap(rings[0], (0.0, y, 0.05))
        b.cap(rings[-1], (0.0, y, 0.47), flip=True)

        def shin_w(co, sname=sname):
            t = smooth((0.115 - co[2]) / 0.05)
            return {"shin." + sname: 1.0 - t, "foot." + sname: t}

        cx.add("shin_" + sname, b, shin_w, ["skin"], ["leg_" + sname])

        # foot: lofted along X
        fsec = [(-0.064, 0.014, 0.060), (-0.052, 0.027, 0.088), (-0.022, 0.034, 0.116),
                (0.018, 0.038, 0.108), (0.060, 0.043, 0.074), (0.105, 0.050, 0.049),
                (0.135, 0.052, 0.035), (0.160, 0.050, 0.034), (0.180, 0.046, 0.031), (0.197, 0.034, 0.023)]
        fp = Pchip([s[0] for s in fsec], np.array([[s[1], s[2]] for s in fsec]))
        b = Builder()
        rings = []
        m = 22
        xs = zrange(-0.064, 0.197, 0.016)
        for x in xs:
            wy, top = fp(x)
            # big toe side is a little longer / fuller
            inner = 0.004 * smooth((x - 0.08) / 0.1)
            pts = []
            for j in range(m):
                phi = 2.0 * math.pi * j / m
                c, s = math.cos(phi), math.sin(phi)
                yy = wy * math.copysign(abs(c) ** 0.8, c)
                toes = smooth((x - 0.135) / 0.03) * max(s, 0.0)
                zz = top * 0.5 + top * 0.5 * math.copysign(abs(s) ** 0.72, s)
                zz *= 1.0 + 0.22 * toes * math.cos(yy / 0.052 * math.pi * 4.6)
                pts.append((x, y - side * inner + yy * side, zz))
            rings.append(b.ring(pts))
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        b.cap(rings[0], (-0.068, y, 0.03))
        b.cap(rings[-1], (0.203, y, 0.012), flip=True)

        def foot_w(co, sname=sname):
            t = smooth((co[0] - 0.105) / 0.05)
            return {"foot." + sname: 1.0 - t, "toe." + sname: t}

        cx.add("foot_" + sname, b, foot_w, ["skin"], ["leg_" + sname])
        for ti, ty in enumerate((-0.030, -0.011, 0.008, 0.027)):
            tb = Builder()
            rows = []
            for x in (0.158, 0.170, 0.183, 0.196):
                wy, top = fp(x)
                yy = ty * (1.0 - 0.25 * smooth((x - 0.17) / 0.03))
                cc = min(abs(yy) / wy, 0.999) ** (1.0 / 0.8)
                zt = top * 0.5 + top * 0.5 * (1.0 - cc * cc) ** 0.36 + 0.0012
                wdt = 0.0016
                yc = y - side * 0.004 + yy * side
                rows.append(tb.ring([(x, yc - wdt, zt - 0.004), (x, yc - wdt, zt), (x, yc + wdt, zt), (x, yc + wdt, zt - 0.004)]))
            for r0, r1 in zip(rows, rows[1:]):
                tb.bridge(r0, r1)
            tb.cap(rows[0], (0.156, y + ty * side, 0.03))
            tb.cap(rows[-1], (0.199, y + ty * side * 0.75, 0.012), flip=True)
            cx.add("toe_line_%s%d" % (sname, ti), tb, rigid("toe." + sname), ["skin_dark"], ["leg_" + sname], subsurf=0)

    # seat of the trousers (fills the gap between the legs under the jacket skirt)
    cx.add("pelvis", ellipsoid((0.0, 0.0, 0.955), (0.100, 0.150, 0.085), 16, 8),
           rigid("hips"), ["gi"], ["pants_L"], subsurf=1)


# The sleeve does not end at the shoulder: from the armpit upwards its rings fan
# out around ARMPIT (|y|, z) and run on over the shoulder until they disappear
# under the collar.  On the way the cloth changes from the arm to the chest, so
# a raised arm lifts the shoulder instead of turning in it like a ball joint.
ARMPIT = (0.113, 1.352)
# angle of the fan, distance of the outer edge from ARMPIT, half depth, |y| shift
YOKE = Pchip(np.array([0.0, 25.0, 50.0, 75.0, 90.0, 105.0]),
             np.array([(0.146, 0.077), (0.152, 0.080), (0.156, 0.080), (0.156, 0.076), (0.160, 0.071), (0.168, 0.062)]))
YOKE_SEAM = 1.285       # above this the sleeve gets no ink line towards the jacket


def shoulder_weights(sname):
    """Upper sleeve: arm -> deltoid -> chest around the fan, below it the elbow."""
    elbow = limb_weights("upper_arm." + sname, "forearm." + sname, 1.165, 0.065)

    def fn(co):
        if co[2] < ARMPIT[1] - 0.06:
            return elbow(co)
        u, v = abs(co[1]) - ARMPIT[0], co[2] - ARMPIT[1]
        a = math.degrees(math.atan2(v, max(u, 1e-4))) if v > 0.0 else v / 0.06 * 12.0
        a += 50.0 * math.exp(-(math.hypot(u, v) / 0.045) ** 2)      # the armpit stays with the body
        c = 2.0 * smooth((a + 12.0) / 96.0)
        return {"upper_arm." + sname: max(1.0 - c, 0.0), "chest": max(c - 1.0, 0.0), "deltoid." + sname: 1.0 - abs(c - 1.0)}
    return fn


def build_arms(cx):
    n = 30
    for sname, side in SIDES:
        y = J["shoulder"][1] * side
        sec = Sections([
            (1.352, 0.000, y, 0.077, 0.070, 2.0),
            (1.240, 0.000, y, 0.071, 0.066, 2.0),
            (1.165, 0.000, y, 0.069, 0.066, 2.0),
            (1.090, 0.000, y, 0.072, 0.069, 2.0),
            (1.015, 0.000, y, 0.078, 0.075, 2.0),
        ])
        fold = SNoise(31 + (side > 0), 6, 34.0)

        def mod(z, phi, x, yy, fold=fold, side=side):
            on = smooth((1.40 - z) / 0.07)
            k = 0.0045 * fold((x, yy, z * 1.5))
            k += 0.0060 * math.sin(5.0 * phi - 9.0 * z + 2.0 * side + 1.2 * math.sin(9.0 * z))
            k += 0.0075 * math.exp(-((z - 1.175) / 0.065) ** 2) * math.sin(70.0 * z + 1.8 * math.cos(phi))
            return k * on

        b = Builder()
        zs = zrange(1.015, ARMPIT[1], 0.02)
        rings = [b.ring(sec.ring(z, n, mod)) for z in zs]
        inner = 0.005
        for a in zrange(10.0, 105.0, 10.0):
            out, rx = YOKE(a)
            c, r = (out + inner) * 0.5, (out - inner) * 0.5
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ring = []
            for j in range(n):      # same order of points as in Sections.ring
                phi = 2.0 * math.pi * j / n
                d = c + r * math.sin(phi) * side
                ring.append((rx * math.cos(phi), (ARMPIT[0] + d * ca) * side, ARMPIT[1] + d * sa))
            rings.append(b.ring(ring))
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        out, _rx = YOKE(105.0)
        d = (out + inner) * 0.5
        b.cap(rings[-1], (0.0, (ARMPIT[0] + d * math.cos(math.radians(110.0))) * side, ARMPIT[1] + d * math.sin(math.radians(110.0))), flip=True)
        lip1 = b.ring(sec.ring(1.011, n, None, grow=-0.010))
        lip2 = b.ring(sec.ring(1.085, n, None, grow=-0.022))
        b.bridge(lip1, rings[0])
        b.bridge(lip2, lip1)
        cx.add("sleeve_" + sname, b, shoulder_weights(sname), ["gi", "gi"], ["sleeve_" + sname, "yoke_" + sname],
               face_slot=lambda c: 1 if c.z > YOKE_SEAM else 0)

        # forearm
        fsec = Sections([
            (1.150, 0.000, y, 0.045, 0.042, 2.0),
            (1.085, 0.002, y, 0.047, 0.043, 2.0),
            (1.000, 0.001, y, 0.040, 0.036, 2.0),
            (0.930, 0.000, y, 0.031, 0.026, 2.1),
            (0.900, 0.000, y, 0.031, 0.026, 2.1),
        ])
        b = Builder()
        rings = [b.ring(fsec.ring(z, 14)) for z in zrange(0.90, 1.15, 0.035)]
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        b.cap(rings[0], (0.0, y, 0.90))
        b.cap(rings[-1], (0.0, y, 1.15), flip=True)
        cx.add("forearm_" + sname, b, rigid("forearm." + sname), ["skin"], ["arm_" + sname])

        # fist
        hsec = Sections([
            (0.912, 0.000, y, 0.030, 0.024, 2.3),
            (0.890, 0.002, y, 0.043, 0.031, 2.8),
            (0.858, 0.003, y, 0.047, 0.034, 3.0),
            (0.826, 0.003, y, 0.045, 0.033, 3.0),
            (0.806, 0.002, y, 0.035, 0.026, 2.6),
        ])

        def kn(z, phi, x, yy):
            # knuckle ridges along the finger row
            return 0.0018 * math.cos(x * 290.0) * smooth((0.86 - z) / 0.03)

        b = Builder()
        rings = [b.ring(hsec.ring(z, 16, kn)) for z in zrange(0.806, 0.912, 0.018)]
        for r0, r1 in zip(rings, rings[1:]):
            b.bridge(r0, r1)
        b.cap(rings[0], (0.002, y, 0.800))
        b.cap(rings[-1], (0.0, y, 0.914), flip=True)
        cx.add("fist_" + sname, b, rigid("hand." + sname), ["skin"], ["arm_" + sname])
        cx.add("thumb_" + sname, ellipsoid((0.040, y - side * 0.016, 0.862), (0.014, 0.014, 0.031), 8, 6),
               rigid("hand." + sname), ["skin"], ["arm_" + sname], subsurf=1)


# --- head -------------------------------------------------------------------
HEAD_C = Vector((0.018, 0.0, 1.69))
HEAD_RZ = 0.122


def head_radius(phi, z):
    u = max(-0.999, min(0.999, (z - HEAD_C.z) / HEAD_RZ))
    q = 1.0 - u * u
    c, s = math.cos(phi), math.sin(phi)
    if u >= 0.0:
        rf = 0.094 * q ** 0.46
        rb = 0.102 * q ** 0.5
        ry = 0.080 * q ** 0.5
    else:
        rf = 0.094 * q ** 0.34
        rb = 0.102 * q ** 0.62
        ry = 0.080 * q ** 0.5 * (1.0 - 0.34 * u * u)
    rx = rf if c > 0 else rb
    r = 1.0 / math.sqrt((c / rx) ** 2 + (s / ry) ** 2)
    a = abs(math.degrees(phi))
    if a > 180:
        a = 360 - a

    def bump(amp, z0, sz, a0, sa):
        return amp * math.exp(-((z - z0) / sz) ** 2) * math.exp(-((a - a0) / sa) ** 2)

    r += bump(0.026, 1.676, 0.017, 0.0, 9.0)       # nose
    r += bump(0.008, 1.700, 0.020, 0.0, 7.0)       # nose bridge
    r += bump(0.006, 1.727, 0.011, 0.0, 48.0)      # brow ridge
    r -= bump(0.0065, 1.706, 0.011, 23.0, 11.0)    # eye sockets
    r += bump(0.004, 1.676, 0.016, 42.0, 15.0)     # cheek bones
    r += bump(0.004, 1.640, 0.010, 0.0, 16.0)      # lips
    r -= bump(0.003, 1.622, 0.007, 0.0, 14.0)      # groove above the chin
    r += bump(0.011, 1.600, 0.017, 0.0, 22.0)      # chin
    r += bump(0.004, 1.625, 0.022, 62.0, 16.0)     # jaw angle
    return r


def head_point(phi, z, grow=0.0):
    r = head_radius(phi, z) + grow
    return Vector((HEAD_C.x + r * math.cos(phi), r * math.sin(phi), z))


_HAIRLINE = Pchip([0, 40, 62, 76, 84, 92, 102, 112, 130, 180],
                  np.array([1.770, 1.762, 1.738, 1.702, 1.684, 1.722, 1.724, 1.672, 1.630, 1.612]))


def hairline(phi):
    a = abs(math.degrees(phi)) % 360
    if a > 180:
        a = 360 - a
    return float(_HAIRLINE(a)[0])


def build_head(cx):
    head = rigid("head")
    n = 44
    b = Builder()
    zs = zrange(HEAD_C.z - HEAD_RZ * 0.985, HEAD_C.z + HEAD_RZ * 0.985, 0.011)
    rings = [b.ring([head_point(2 * math.pi * j / n, z) for j in range(n)]) for z in zs]
    for r0, r1 in zip(rings, rings[1:]):
        b.bridge(r0, r1)
    b.cap(rings[0], (HEAD_C.x, 0, HEAD_C.z - HEAD_RZ))
    b.cap(rings[-1], (HEAD_C.x, 0, HEAD_C.z + HEAD_RZ), flip=True)
    cx.add("head", b, head, ["skin"], ["skin_head"])

    # neck
    nsec = Sections([
        (1.440, -0.006, 0.0, 0.058, 0.062, 2.0),
        (1.520, 0.000, 0.0, 0.053, 0.055, 2.0),
        (1.580, 0.008, 0.0, 0.051, 0.053, 2.0),
        (1.640, 0.012, 0.0, 0.054, 0.056, 2.0),
    ])
    b = Builder()
    rings = [b.ring(nsec.ring(z, 16)) for z in zrange(1.44, 1.64, 0.035)]
    for r0, r1 in zip(rings, rings[1:]):
        b.bridge(r0, r1)
    b.cap(rings[0], (0, 0, 1.44))
    b.cap(rings[-1], (0.012, 0, 1.64), flip=True)

    def neck_w(co):
        t = smooth((co[2] - 1.50) / 0.1)
        c = smooth((1.50 - co[2]) / 0.04)
        return {"head": t, "neck": (1.0 - t) * (1.0 - c), "chest": (1.0 - t) * c}

    cx.add("neck", b, neck_w, ["skin"], ["skin_head"])

    # hair: a shell above the hairline with a little tousle on top
    tous = SNoise(5, 6, 55.0)
    b = Builder()
    m = 9
    top = HEAD_C.z + HEAD_RZ * 0.97
    rows = []
    under = b.ring([head_point(2 * math.pi * j / n, hairline(2 * math.pi * j / n) + 0.004, -0.004) for j in range(n)])
    for i in range(m):
        s = i / (m - 1)
        pts = []
        for j in range(n):
            phi = 2 * math.pi * j / n
            z0 = hairline(phi)
            z = z0 + (top - z0) * (s ** 0.85)
            a = abs(math.degrees(phi))
            a = 360 - a if a > 180 else a
            g = 0.003 + 0.011 * smooth(s * 3.5) + 0.004 * smooth((a - 60) / 60.0) * smooth(s * 3.5)
            g += 0.004 * tous((phi * 0.08, s * 0.05, 0.0)) * smooth(s * 4.0)
            g += 0.006 * math.exp(-(a / 40.0) ** 2) * math.exp(-((s - 0.35) / 0.3) ** 2)  # fringe volume
            pts.append(head_point(phi, min(z, top), g))
        rows.append(b.ring(pts))
    b.bridge(under, rows[0])
    for r0, r1 in zip(rows, rows[1:]):
        b.bridge(r0, r1)
    b.cap(rows[-1], (HEAD_C.x - 0.004, 0, HEAD_C.z + HEAD_RZ + 0.014), flip=True)
    cx.add("hair", b, head, ["hair"], ["hair"])

    for sname, side in SIDES:
        # ear
        ep = head_point(side * math.radians(97.0), 1.690)
        cx.add("ear_" + sname, ellipsoid((ep.x, ep.y + side * 0.002, ep.z), (0.015, 0.0085, 0.029), 8, 6),
               head, ["skin"], ["ear"], subsurf=1)
        cx.add("ear_in_" + sname, ellipsoid((ep.x + 0.002, ep.y + side * 0.0075, ep.z + 0.002), (0.0075, 0.004, 0.016), 8, 6),
               head, ["skin_dark"], ["ear"], subsurf=1)
        # eye
        phi = side * math.radians(23.5)
        ec = head_point(phi, 1.7065, -0.0035)
        cx.add("eye_" + sname, ellipsoid(ec, (0.0058, 0.0125, 0.0062), 10, 6), head, ["eye_white"], ["eye"], subsurf=1)
        ic = head_point(phi - side * math.radians(2.5), 1.7065, -0.0005)
        cx.add("iris_" + sname, ellipsoid(ic, (0.0040, 0.0062, 0.0062), 8, 6), head, ["eye_dark"], ["eye"], subsurf=1)
        # upper lid line + eyebrow
        for nm, z0, z1, grow, half, thick, mat, pid in (
                ("lid_", 1.7125, 1.7140, 0.0005, 13.0, 0.0022, "eye_dark", "brow"),
                ("brow_", 1.7215, 1.7290, 0.0030, 15.0, 0.0038, "hair", "brow")):
            bb = Builder()
            rows = []
            for i in range(7):
                s = i / 6.0
                a = math.radians(23.5 + (s - 0.5) * 2.0 * half)
                z = z0 + (z1 - z0) * s            # inner end lower: determined look
                p = head_point(side * a, z, grow)
                nrm = Vector((math.cos(side * a), math.sin(side * a), 0.0))
                taper = 0.55 + 0.45 * math.sin(s * math.pi)
                t2 = thick * taper
                rows.append(bb.ring([p + Vector((0, 0, -t2)), p + nrm * t2 * 0.8, p + Vector((0, 0, t2)), p - nrm * 0.003]))
            for r0, r1 in zip(rows, rows[1:]):
                bb.bridge(r0, r1)
            bb.cap(rows[0], head_point(side * math.radians(23.5 - half - 1.0), z0, grow))
            bb.cap(rows[-1], head_point(side * math.radians(23.5 + half + 1.0), z1, grow), flip=True)
            cx.add(nm + sname, bb, head, [mat], [pid], subsurf=1)
    mp = head_point(0.0, 1.6385, -0.0015)
    cx.add("mouth", ellipsoid(mp, (0.0035, 0.019, 0.0028), 8, 6), head, ["lip"], ["skin_head"], subsurf=1)


# ---------------------------------------------------------------------------
def build_character():
    """Create the whole fighter in a fresh collection and return a handle dict."""
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.lights, bpy.data.cameras):
        for it in list(blk):
            blk.remove(it)
    _aux_cache.clear()
    coll = bpy.data.collections.new("Karateka")
    bpy.context.scene.collection.children.link(coll)
    arm = build_armature(coll)
    cx = Ctx(coll, arm, make_materials())
    build_jacket(cx)
    build_lapels(cx)
    build_belt(cx)
    build_legs(cx)
    build_arms(cx)
    build_head(cx)
    return {"arm": arm, "parts": cx.parts, "mats": cx.mats, "coll": coll}
