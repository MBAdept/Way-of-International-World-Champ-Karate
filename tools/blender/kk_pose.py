"""Pose description -> bone transforms.

A pose is a plain nested dict.  Positions are metres, angles degrees, all in
the fighter's *root frame* (+X forward, +Y fighter's left, +Z up) unless noted:

    root   : x, z (travel, exported as root motion, not rendered), yaw, pitch,
             roll, piv (height of the pivot used for pitch/roll flips)
    hips   : x, y, z (pelvis centre), yaw, pitch, roll
    chest  : yaw, pitch, roll        (absolute in the root frame)
    head   : yaw, pitch, roll        (absolute in the root frame)
    hand_L/R: x, y, z (wrist target), pole (elbow hint), twist
    foot_L/R: x, y, z (ankle target, z=None -> planted on the ground),
              yaw, pitch (>0 = toes down), roll, toe (None = auto), pole (knee hint)

Arms and legs are solved with analytic two bone IK, the spine is distributed
between pelvis and chest.  The solver returns one rigid 4x4 "delta" matrix per
bone that maps rest space to posed space; `apply` converts those into pose
bone matrices of the Blender armature.
"""
import copy
import math

from mathutils import Matrix, Quaternion, Vector

from kk_model import BONES, FOREARM, J, SHIN, SIDES, THIGH, UPPER_ARM, jv

ANKLE_H = J["ankle"][2]


def Rx(d):
    return Matrix.Rotation(math.radians(d), 4, "X")


def Ry(d):
    return Matrix.Rotation(math.radians(d), 4, "Y")


def Rz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")


def T(v):
    return Matrix.Translation(Vector(v))


def ypr(yaw, pitch, roll):
    return Rz(yaw) @ Ry(pitch) @ Rx(roll)


def about(pivot, rot):
    return T(pivot) @ rot @ T(-Vector(pivot))


def planted_z(pitch):
    """Ankle height so that the sole touches the ground (ball or heel as pivot)."""
    p = math.radians(pitch)
    if pitch >= 0.0:   # heel lifted, standing on the ball of the foot
        return J["ball"][0] * math.sin(p) + ANKLE_H * math.cos(p)
    return 0.05 * math.sin(-p) + ANKLE_H * math.cos(p)


# ---------------------------------------------------------------------------
# pose dict helpers
# ---------------------------------------------------------------------------
DEFAULT = {
    "root": dict(x=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0, piv=1.0),
    "hips": dict(x=0.0, y=0.0, z=0.98, yaw=0.0, pitch=0.0, roll=0.0),
    "chest": dict(yaw=0.0, pitch=0.0, roll=0.0),
    "head": dict(yaw=0.0, pitch=0.0, roll=0.0),
    "hand_L": dict(x=0.02, y=0.24, z=0.92, pole=(-1.0, 0.3, -0.2), twist=0.0),
    "hand_R": dict(x=0.02, y=-0.24, z=0.92, pole=(-1.0, -0.3, -0.2), twist=0.0),
    "foot_L": dict(x=0.0, y=0.095, z=None, yaw=0.0, pitch=0.0, roll=0.0, toe=None, pole=(1.0, 0.1, 0.0)),
    "foot_R": dict(x=0.0, y=-0.095, z=None, yaw=0.0, pitch=0.0, roll=0.0, toe=None, pole=(1.0, -0.1, 0.0)),
}


def P(base=None, **kw):
    """Copy `base` (or the default pose) and override the given channels."""
    p = copy.deepcopy(base if base is not None else DEFAULT)
    for part, vals in kw.items():
        if part not in p:
            raise KeyError(part)
        for k, v in vals.items():
            if k not in p[part]:
                raise KeyError("%s.%s" % (part, k))
            p[part][k] = v
    return p


def mirror(pose, yaw=-180.0):
    """Left/right swapped pose facing the other way (== horizontal flip of the image)."""
    m = copy.deepcopy(pose)
    for a, b in (("hand_L", "hand_R"), ("foot_L", "foot_R")):
        m[a], m[b] = copy.deepcopy(pose[b]), copy.deepcopy(pose[a])
    for part in ("hand_L", "hand_R", "foot_L", "foot_R"):
        d = m[part]
        d["y"] = -d["y"]
        px, py, pz = d["pole"]
        d["pole"] = (px, -py, pz)
        for k in ("yaw", "roll", "twist"):
            if k in d:
                d[k] = -d[k]
    for part in ("hips", "chest", "head"):
        d = m[part]
        d["yaw"] = -d["yaw"]
        d["roll"] = -d["roll"]
        if "y" in d:
            d["y"] = -d["y"]
    m["root"]["yaw"] = pose["root"]["yaw"] + yaw
    return m


def root_matrix(r, travel=True):
    m = about((0.0, 0.0, r["piv"]), ypr(r["yaw"], r["pitch"], r["roll"]))
    if travel:
        m = T((r["x"], 0.0, r["z"])) @ m
    return m


# flat channel vector <-> pose (used for interpolation) -----------------------
CHANNELS = []
for _part, _vals in DEFAULT.items():
    for _k, _v in _vals.items():
        if _k == "pole":
            CHANNELS += [(_part, "pole", i) for i in range(3)]
        else:
            CHANNELS.append((_part, _k, None))


def resolve(pose):
    """Fill in automatic values (planted feet, toe bend) -> fully numeric pose."""
    p = copy.deepcopy(pose)
    for s in ("L", "R"):
        f = p["foot_" + s]
        planted = f["z"] is None
        if planted:
            f["z"] = planted_z(f["pitch"])
        if f["toe"] is None:
            f["toe"] = -f["pitch"] if (planted and f["pitch"] > 0) else 0.0
    return p


def flatten(p):
    out = []
    for part, k, i in CHANNELS:
        v = p[part][k]
        out.append(float(v[i]) if i is not None else float(v))
    return out


def unflatten(vec):
    p = {part: {} for part in DEFAULT}
    for (part, k, i), v in zip(CHANNELS, vec):
        if i is None:
            p[part][k] = float(v)
        else:
            p[part].setdefault(k, [0.0, 0.0, 0.0])[i] = float(v)
    return p


# ---------------------------------------------------------------------------
# solver
# ---------------------------------------------------------------------------
def _ik(S, target, a, b, pole):
    v = target - S
    d = v.length
    dirv = v / d if d > 1e-8 else Vector((0, 0, -1))
    over = d - (a + b)
    d = max(min(d, (a + b) * 0.9992), abs(a - b) + 1e-3)
    cosA = max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d)))
    sinA = math.sqrt(max(0.0, 1.0 - cosA * cosA))
    p = Vector(pole) - dirv * Vector(pole).dot(dirv)
    if p.length < 1e-5:
        p = Vector((0, 0, 1)).cross(dirv)
        if p.length < 1e-5:
            p = Vector((1, 0, 0))
    p.normalize()
    E = S + dirv * (a * cosA) + p * (a * sinA)
    return E, S + dirv * d, p, over


def _frame(a_dir, f_dir):
    a = a_dir.normalized()
    f = (f_dir - a * f_dir.dot(a))
    if f.length < 1e-6:
        f = Vector((1, 0, 0)) - a * a.x
        if f.length < 1e-6:
            f = Vector((0, 1, 0))
    f.normalize()
    h = a.cross(f)
    m = Matrix.Identity(3)
    m.col[0], m.col[1], m.col[2] = a, f, h
    return m


_REST_ARM = _frame(Vector((0, 0, -1)), Vector((1, 0, 0)))     # elbow folds the forearm forward
_REST_LEG = _frame(Vector((0, 0, -1)), Vector((-1, 0, 0)))    # knee folds the shin backward


def _limb(S, target, a, b, pole, rest, rest_upper, rest_lower):
    E, Tc, p, over = _ik(S, target, a, b, pole)
    up = E - S
    lo = Tc - E
    f = lo - up.normalized() * lo.dot(up.normalized())
    if f.length < 0.02 * b:
        f = -p
    Bu = _frame(up, f)
    h = Bu.col[2]
    Bl = Matrix.Identity(3)
    ln = lo.normalized()
    Bl.col[0], Bl.col[1], Bl.col[2] = ln, h.cross(ln).normalized(), h
    Du = T(S) @ (Bu @ rest.transposed()).to_4x4() @ T(-rest_upper)
    Dl = T(E) @ (Bl @ rest.transposed()).to_4x4() @ T(-rest_lower)
    return Du, Dl, E, Tc, over


def _deltoid(chest, arm, side):
    """The shoulder between chest and upper arm: half of the arm's rotation
    (swing and twist apart), and it rises with the arm."""
    joint = jv("shoulder", side)
    R = (chest.inverted() @ arm).to_3x3()
    down = Vector((0.0, 0.0, -1.0))
    d = (R @ down).normalized()
    swing = down.rotation_difference(d)
    q = swing.inverted() @ R.to_quaternion()
    twist = 2.0 * math.atan2(q.z, q.w)
    twist = (twist + math.pi) % (2.0 * math.pi) - math.pi
    half = Quaternion().slerp(swing, 0.5) @ Quaternion((0.0, 0.0, 1.0), twist * 0.5)
    up = 1.0 + d.z                                      # 0 hanging, 1 level, 2 straight up
    lift = Vector((0.0, -0.012 * side * max(up - 1.0, 0.0), 0.024 * up))
    return chest @ T(joint + lift) @ half.to_matrix().to_4x4() @ T(-joint)


def solve(pose, travel=False, warn=None):
    """Return ({bone: 4x4 delta}, info) for a resolved pose."""
    D = {}
    info = {}
    h, c, hd = pose["hips"], pose["chest"], pose["head"]
    Qh = ypr(h["yaw"], h["pitch"], h["roll"])
    Qc = ypr(c["yaw"], c["pitch"], c["roll"])
    Qd = ypr(hd["yaw"], hd["pitch"], hd["roll"])
    D["hips"] = T((h["x"], h["y"], h["z"])) @ Qh @ T(-jv("hips"))
    Qs = Qh.to_quaternion().slerp(Qc.to_quaternion(), 0.5).to_matrix().to_4x4()
    D["spine"] = T(D["hips"] @ jv("spine")) @ Qs @ T(-jv("spine"))
    D["chest"] = T(D["spine"] @ jv("chest")) @ Qc @ T(-jv("chest"))
    Qn = Qc.to_quaternion().slerp(Qd.to_quaternion(), 0.5).to_matrix().to_4x4()
    D["neck"] = T(D["chest"] @ jv("neck")) @ Qn @ T(-jv("neck"))
    D["head"] = T(D["neck"] @ jv("head")) @ Qd @ T(-jv("head"))

    for sname, side in SIDES:
        a = pose["hand_" + sname]
        S = D["chest"] @ jv("shoulder", side)
        Du, Dl, E, W, over = _limb(S, Vector((a["x"], a["y"], a["z"])), UPPER_ARM, FOREARM, a["pole"],
                                   _REST_ARM, jv("shoulder", side), jv("elbow", side))
        D["upper_arm." + sname], D["forearm." + sname] = Du, Dl
        D["deltoid." + sname] = _deltoid(D["chest"], Du, side)
        D["hand." + sname] = Dl @ about(jv("wrist", side), Rz(a["twist"]))
        info["wrist_" + sname], info["elbow_" + sname] = W, E
        info["fist_" + sname] = D["hand." + sname] @ (jv("wrist", side) + Vector((0, 0, -0.06)))
        if warn is not None and over > 0.01:
            warn.append("hand_%s out of reach by %.3f" % (sname, over))

        f = pose["foot_" + sname]
        H = D["hips"] @ jv("hipj", side)
        Du, Dl, K, A, over = _limb(H, Vector((f["x"], f["y"], f["z"])), THIGH, SHIN, f["pole"],
                                   _REST_LEG, jv("hipj", side), jv("knee", side))
        D["thigh." + sname], D["shin." + sname] = Du, Dl
        Df = T(A) @ ypr(f["yaw"], f["pitch"], f["roll"]) @ T(-jv("ankle", side))
        D["foot." + sname] = Df
        D["toe." + sname] = Df @ about(jv("ball", side), Ry(f["toe"]))
        info["ankle_" + sname], info["knee_" + sname] = A, K
        info["ball_" + sname] = Df @ jv("ball", side)
        info["heel_" + sname] = Df @ (jv("ankle", side) + Vector((-0.05, 0, -0.07)))
        if warn is not None and over > 0.01:
            warn.append("foot_%s out of reach by %.3f" % (sname, over))

    # belt ends: hang with gravity, loosely following the pelvis
    Rr = root_matrix(pose["root"], travel=False)
    for sname, side in SIDES:
        head = jv("knot") + Vector((0.0, 0.012 * side, -0.01))
        rest_dir = (Vector((0.10, 0.36 * side, -1.0))).normalized()
        down_local = (Rr.inverted().to_3x3() @ Vector((0, 0, -1)))
        want = (D["hips"].to_3x3() @ rest_dir) * 0.35 + down_local * 0.65 + (D["hips"].to_3x3() @ Vector((0.06, 0.10 * side, 0)))
        cur = D["hips"].to_3x3() @ rest_dir
        q = cur.rotation_difference(want.normalized()).to_matrix().to_4x4()
        D["belt_end." + sname] = T(D["hips"] @ head) @ q @ D["hips"].to_3x3().to_4x4() @ T(-head)

    Droot = root_matrix(pose["root"], travel=travel)
    D = {k: Droot @ v for k, v in D.items()}
    D["root"] = Droot
    info = {k: Droot @ v for k, v in info.items()}
    info["head"] = D["head"] @ Vector((0.03, 0, 1.69))
    info["chest"] = D["chest"] @ Vector((0.0, 0, 1.33))
    info["hips"] = D["hips"] @ jv("hips")
    return D, info


def parent_of(bone):
    if bone.startswith("belt_end"):
        return "hips"
    base, _, side = bone.partition(".")
    for name, _h, _t, parent, _sided in BONES:
        if name == base:
            if parent is None:
                return None
            psided = any(b[0] == parent and b[4] for b in BONES)
            return parent + ("." + side if psided else "")
    raise KeyError(bone)


def apply(arm, D, frame=None):
    """Write solved deltas into the armature's pose bones (optionally keyframe)."""
    for pb in arm.pose.bones:
        Rb = pb.bone.matrix_local
        par = parent_of(pb.name)
        Dp = D[par] if par else Matrix.Identity(4)
        L = Rb.inverted() @ Dp.inverted() @ D[pb.name] @ Rb
        loc, rot, _scale = L.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot
        if frame is not None:
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
