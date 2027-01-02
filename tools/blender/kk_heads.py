"""Hair styles and beards for the opponents: meshes and the swing of long hair.

Nothing here changes the fighter of kk_model.py.  Every style is an extra set of
objects on the head bone; tools/blender/heads.py renders them as separate layers
that the game puts over a bald head and dyes in any colour.

A style may have ropes (pony tail, strands, long beard): chains of points that
hang on the head and are simulated through every move (gravity, momentum,
collision with head, body and ground).
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import kk_model
from kk_model import HEAD_C, HEAD_RZ, Builder, SNoise, _principled, ellipsoid, hairline, head_point, rigid
from kk_util import Pchip, smooth

kk_model.PID.setdefault("beard", 22)
TOP = HEAD_C.z + HEAD_RZ * 0.97
SUBSTEPS = 10
GRAVITY = 9.8


def _deg(phi):
    a = abs(math.degrees(phi)) % 360.0
    return 360.0 - a if a > 180.0 else a


# ---------------------------------------------------------------------------
# Mesh helpers
# ---------------------------------------------------------------------------
def shell(grow, line=hairline, n=44, m=9, cap=0.010):
    """Cap of hair above the hair line. grow(a, phi, s): thickness; a = angle
    from the front in degrees, s = 0 at the hair line and 1 on top."""
    b = Builder()
    phis = [2.0 * math.pi * j / n for j in range(n)]
    under = b.ring([head_point(p, line(p) + 0.004, -0.004) for p in phis])
    rows = []
    for i in range(m):
        s = i / (m - 1)
        rows.append(b.ring([head_point(p, min(line(p) + (TOP - line(p)) * s ** 0.85, TOP),
                                       0.003 + (grow(_deg(p), p, s) - 0.003) * smooth(s * 3.5)) for p in phis]))
    b.bridge(under, rows[0])
    for r0, r1 in zip(rows, rows[1:]):
        b.bridge(r0, r1)
    b.cap(rows[-1], (HEAD_C.x - 0.004, 0, HEAD_C.z + HEAD_RZ + cap), flip=True)
    return b


def patch(a0, a1, lower, upper, grow, na=17, nz=7, shift=None):
    """Hair on a part of the head: angles a0..a1 (degrees, 0 = front), between
    the heights lower(a) and upper(a). The rim sinks into the skin."""
    b = Builder()
    rows = []
    for i in range(nz):
        s = i / (nz - 1)
        pts = []
        for j in range(na):
            u = j / (na - 1)
            a = a0 + (a1 - a0) * u
            rim = min(1.0, 5.0 * min(u, 1.0 - u)) * min(1.0, 4.0 * min(s, 1.0 - s))
            z = lower(a) + (upper(a) - lower(a)) * s
            p = head_point(math.radians(a), z, -0.003 + (grow(a, s) + 0.003) * smooth(rim))
            if shift:
                p = p + Vector(shift(a, s)) * smooth(rim)
            pts.append(p)
        rows.append(b.ring(pts))
    for r0, r1 in zip(rows, rows[1:]):
        b.strip(r0, r1)
    return b


def cone(b, foot, tip, r, n=7):
    d = (tip - foot).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    rows = []
    for s, k in ((0.0, 1.0), (0.45, 0.72), (0.85, 0.28)):
        c = foot.lerp(tip, s)
        rows.append(b.ring([c + (x * math.cos(t) + y * math.sin(t)) * r * k for t in (2 * math.pi * j / n for j in range(n))]))
    for r0, r1 in zip(rows, rows[1:]):
        b.bridge(r0, r1)
    b.cap(rows[-1], tip, flip=True)


def merge(*builders):
    out = Builder()
    for b in builders:
        k = len(out.v)
        out.v.extend(b.v)
        out.f.extend(tuple(i + k for i in f) for f in b.f)
    return out


def scalp(n, seed=3, low=0.012):
    """About n evenly spread points on the hairy part of the head: (point, normal)."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n * 2):
        z = 1.0 - 2.0 * (i + 0.5) / (n * 2)
        phi = i * 2.399963 + rng.random() * 0.25
        zz = HEAD_C.z + HEAD_RZ * 0.97 * z
        if zz < hairline(phi) + low:
            continue
        p = head_point(phi, zz)
        nrm = Vector(((p.x - HEAD_C.x) / 0.096 ** 2, p.y / 0.080 ** 2, (p.z - HEAD_C.z) / 0.122 ** 2)).normalized()
        out.append((p, nrm))
    return out


# ---------------------------------------------------------------------------
# Ropes
# ---------------------------------------------------------------------------
class Rope:
    """root and rest direction in head space, length in metres; width / thick:
    half axes along the rope as (position 0..1, metres) pairs; stiff: how firmly
    the root keeps its rest direction; hold: how firmly neighbouring ropes stick
    together; face: may hang in front of the face (beard); gi: so long that it
    lies on the gi, 1 = in front of the shoulders, -1 = on the back."""

    def __init__(self, root, rest, length, width, thick=None, n=7, stiff=0.5, hold=0.0, face=False, gi=0):
        self.root, self.rest = Vector(root), Vector(rest).normalized()
        self.length, self.n, self.stiff, self.hold, self.face = length, n, stiff, hold, face
        self.gi = gi
        self.w = Pchip([p[0] for p in width], np.array([p[1] for p in width]))
        t = thick or width
        self.t = Pchip([p[0] for p in t], np.array([p[1] for p in t]))


# front and back of the trunk in its gi (x in chest space), over |y| and z
GI_Y = np.array((0.0, 0.03, 0.06, 0.08, 0.10, 0.12, 0.14, 0.17))
GI_Z = np.array((1.28, 1.32, 1.36, 1.40, 1.42, 1.44, 1.46, 1.48, 1.50))
GI_FRONT = np.array((
    (0.146, 0.147, 0.139, 0.129, 0.120, 0.113, 0.104, 0.055), (0.144, 0.144, 0.143, 0.140, 0.126, 0.112, 0.103, 0.069),
    (0.141, 0.140, 0.140, 0.139, 0.133, 0.112, 0.100, 0.075), (0.132, 0.131, 0.128, 0.128, 0.125, 0.116, 0.092, 0.070),
    (0.124, 0.123, 0.119, 0.117, 0.117, 0.110, 0.088, 0.068), (0.115, 0.114, 0.110, 0.107, 0.107, 0.102, 0.088, 0.068),
    (0.104, 0.103, 0.099, 0.094, 0.090, 0.090, 0.070, 0.066), (0.092, 0.090, 0.084, 0.078, 0.079, 0.068, 0.054, 0.042),
    (0.078, 0.076, 0.066, 0.063, 0.054, 0.040, 0.025, 0.035)))
GI_BACK = -np.array((
    (0.115, 0.117, 0.118, 0.116, 0.111, 0.103, 0.090, 0.050), (0.118, 0.121, 0.121, 0.118, 0.113, 0.103, 0.089, 0.048),
    (0.121, 0.124, 0.123, 0.119, 0.111, 0.100, 0.085, 0.070), (0.121, 0.121, 0.118, 0.112, 0.104, 0.094, 0.082, 0.082),
    (0.117, 0.117, 0.112, 0.107, 0.100, 0.091, 0.082, 0.083), (0.112, 0.110, 0.106, 0.101, 0.095, 0.087, 0.078, 0.078),
    (0.105, 0.103, 0.098, 0.093, 0.086, 0.077, 0.069, 0.068), (0.095, 0.092, 0.086, 0.079, 0.069, 0.057, 0.056, 0.049),
    (0.078, 0.075, 0.066, 0.054, 0.037, 0.035, 0.027, 0.027)))


def _table(tab, y, z):
    j = np.clip(np.searchsorted(GI_Y, y) - 1, 0, len(GI_Y) - 2)
    i = np.clip(np.searchsorted(GI_Z, z) - 1, 0, len(GI_Z) - 2)
    u = np.clip((y - GI_Y[j]) / (GI_Y[j + 1] - GI_Y[j]), 0.0, 1.0)
    v = np.clip((z - GI_Z[i]) / (GI_Z[i + 1] - GI_Z[i]), 0.0, 1.0)
    return ((tab[i, j] * (1 - u) + tab[i, j + 1] * u) * (1 - v) + (tab[i + 1, j] * (1 - u) + tab[i + 1, j + 1] * u) * v)


def _off_gi(P, r, M, inv, side):
    """Long hair lies on the gi: side 1 = strands in front of the shoulders,
    -1 = down the back, 0 = other ropes."""
    I, B = inv["chest"], M["chest"]
    q = P @ I[:3, :3].T + I[:3, 3]
    y, z = np.abs(q[:, 1]), q[:, 2]
    near = (side != 0) & (y < 0.185) & (z > 1.24) & (z < 1.515)
    front, back = _table(GI_FRONT, y, z) + r + 0.004, _table(GI_BACK, y, z) - r - 0.004
    fwd = near & (side > 0) & (q[:, 0] < front)
    rear = near & (side < 0) & (q[:, 0] > back)
    if fwd.any() or rear.any():         # a little at a time, not with a jerk
        q[fwd, 0] += np.minimum(front[fwd] - q[fwd, 0], 0.012)
        q[rear, 0] -= np.minimum(q[rear, 0] - back[rear], 0.012)
        hit = fwd | rear
        P[hit] = q[hit] @ B[:3, :3].T + B[:3, 3]


def _push_out(P, r, M, inv):
    """Keep points out of head, neck and trunk (rough bodies in bone space)."""
    def inside(bone, c, ax, z0=None, z1=None):
        I, B = inv[bone], M[bone]
        q = P @ I[:3, :3].T + I[:3, 3]
        d = (q - c) / (np.asarray(ax) + r[:, None])
        if z0 is not None:
            d[:, 2] = 0.0
        k = np.linalg.norm(d, axis=1)
        hit = k < 1.0
        if z0 is not None:
            hit &= (q[:, 2] > z0) & (q[:, 2] < z1)
        if hit.any():
            e = q[hit].copy()
            s = 1.0 / np.maximum(k[hit], 0.2)[:, None]
            if z0 is None:
                e = c + (e - c) * s
            else:
                e[:, :2] = c[:2] + (e[:, :2] - c[:2]) * s
            P[hit] = e @ B[:3, :3].T + B[:3, 3]
    inside("head", np.array(HEAD_C), (0.092, 0.076, 0.112))
    inside("neck", np.array((0.004, 0.0, 1.52)), (0.050, 0.052, 1.0), 1.44, 1.60)
    inside("chest", np.array((0.0, 0.0, 1.30)), (0.112, 0.150, 1.0), 1.12, 1.455)
    inside("hips", np.array((0.0, 0.0, 1.02)), (0.125, 0.165, 1.0), 0.86, 1.14)


def _mat(m):
    return np.array([list(row) for row in m])


def simulate(ropes, frames, fps, loop, drift, before=None):
    """Point positions of all ropes for every frame, in the space the fighter is
    rendered in (without the travel of the move): [frame][rope] -> (n, 3).
    before: frame the fighter stands in before the move, else the first one."""
    bones = ("head", "neck", "chest", "hips")
    n_f = len(frames)

    def state(i, lap=0):
        fr = frames[i] if i >= 0 else before
        off = np.array((fr["travel"][0] + lap * drift, 0.0, fr["travel"][1]))
        out = {}
        for b in bones:
            m = fr["D"][b].copy()
            m.translation = m.translation + Vector(off)
            out[b] = m
        return out, off

    N = sum(r.n for r in ropes)
    starts = np.cumsum([0] + [r.n for r in ropes])
    local = np.zeros((N, 3))
    seg = np.zeros(N)
    stiff = np.zeros(N)
    rad = np.zeros(N)
    first = np.zeros(N, dtype=bool)
    hold = np.zeros(N)
    off_face = np.zeros(N, dtype=bool)
    on_gi = np.zeros(N)
    flank = np.zeros(N)         # side of the head the root is on
    same = all(r.n == ropes[0].n for r in ropes) and len(ropes) > 1
    for r, k in zip(ropes, starts):
        for i in range(r.n):
            s = i / (r.n - 1)
            local[k + i] = r.root + r.rest * (r.length * s)
            seg[k + i] = r.length / (r.n - 1)
            stiff[k + i] = r.stiff * max(0.0, 1.0 - s * 1.8) ** 2
            rad[k + i] = float(r.t(s)[0]) * 0.55
            hold[k + i] = r.hold * smooth(s * 1.6)
            off_face[k + i] = not r.face
            on_gi[k + i] = r.gi
            flank[k + i] = 1.0 if r.root.y > 0.0 else -1.0
        first[k] = True
    rest_i = ~first
    dt = 1.0 / fps / SUBSTEPS

    last = [None]

    def step(P, Q, M, floor):
        H = _mat(M["head"])
        mats = {b: _mat(M[b]) for b in bones}
        inv = {b: np.linalg.inv(mats[b]) for b in bones}
        goal = local @ H[:3, :3].T + H[:3, 3]
        # drag of the air, part of which moves along with the head
        wind = (H[:3, 3] - last[0]) * 0.6 if last[0] is not None else np.zeros(3)
        last[0] = H[:3, 3].copy()
        V = wind + (P - Q - wind) * 0.966
        Q[:] = P
        P += V
        P[:, 2] -= GRAVITY * dt * dt
        P += (goal - P) * (stiff * 0.22)[:, None]
        if same:                # strands stay together with their neighbours
            g = P.reshape(len(ropes), -1, 3)
            mean = g.copy()
            mean[1:-1] = (g[:-2] + g[2:]) * 0.5
            mean[0], mean[-1] = g[1], g[-2]
            P += (mean.reshape(-1, 3) - P) * hold[:, None]
        q = P @ inv["head"][:3, :3].T + inv["head"][:3, 3]
        # not across the face; what lies on the gi is free below the chin
        wrong = off_face & (q[:, 0] > 0.045) & (q[:, 2] < 1.80) & ((on_gi == 0) | (q[:, 2] > 1.60))
        if wrong.any():
            q[wrong, 0] += (0.045 - q[wrong, 0]) * 0.30
            P[wrong] = q[wrong] @ H[:3, :3].T + H[:3, 3]
        if on_gi.any():         # beside the beard, each strand on its side
            y = q[:, 1] * flank
            wrong = (on_gi > 0) & (q[:, 2] < 1.70) & (q[:, 0] > -0.02) & (y < 0.080)
            if wrong.any():
                q[wrong, 1] += (0.080 - y[wrong]) * flank[wrong] * 0.30
                P[wrong] = q[wrong] @ H[:3, :3].T + H[:3, 3]
        P[first] = goal[first]
        for _ in range(6):
            d = P[1:] - P[:-1]
            ln = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
            ok = rest_i[1:]
            corr = d * ((ln - seg[1:]) / ln)[:, None]
            wa = np.where(first[:-1], 0.0, 0.5)[:, None]
            corr[~ok] = 0.0
            for par in (0, 1):          # red / black, so that neighbours do not fight
                sel = np.arange(par, N - 1, 2)
                d = P[sel + 1] - P[sel]
                ln = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
                c = d * ((ln - seg[sel + 1]) / ln)[:, None]
                c[~ok[sel]] = 0.0
                a = wa[sel]
                P[sel] += c * a
                P[sel + 1] -= c * (1.0 - a)
            _push_out(P, rad, mats, inv)
            if on_gi.any():
                _off_gi(P, rad, mats, inv, on_gi)
            P[first] = goal[first]
        low = floor + rad
        under = P[:, 2] < low
        P[under, 2] = low[under]
        Q[under] += (P[under] - Q[under]) * 0.4      # friction on the ground

    begin = 0 if before is None else -1
    M0, off0 = state(begin)
    H = _mat(M0["head"])
    P = local @ H[:3, :3].T + H[:3, 3]
    Q = P.copy()
    for _ in range(int(2.0 / dt)):
        step(P, Q, M0, 0.0)
    out = [None] * n_f
    laps = 3 if loop else 1
    out[0] = (P - off0).copy()
    prev = M0
    for lap in range(laps):
        for i in range(n_f):
            if lap == 0 and i == begin:
                continue
            M1, off = state(i, lap)
            for k in range(1, SUBSTEPS + 1):
                u = k / SUBSTEPS
                step(P, Q, {b: prev[b].lerp(M1[b], u) for b in bones}, 0.0)
            prev = M1
            out[i] = (P - off).copy()
    return [[p[starts[j]:starts[j + 1]] for j in range(len(ropes))] for p in out]


def _smooth_path(p, sub=3):
    """Catmull-Rom through the points of a rope."""
    n = len(p)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(n - 1):
        a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-1])
    return np.array(out)


RING = 8


def rope_verts(ropes, pts, head):
    """Vertices of all rope tubes for one frame."""
    centre = np.array(head @ HEAD_C)
    out = []
    for r, p in zip(ropes, pts):
        q = _smooth_path(p)
        tan = np.gradient(q, axis=0)
        tan /= np.maximum(np.linalg.norm(tan, axis=1), 1e-9)[:, None]
        away = q - centre
        side = np.cross(tan, away)
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        nrm = np.cross(side, tan)
        for i in range(len(q)):
            s = i / (len(q) - 1)
            w, t = float(r.w(s)[0]), float(r.t(s)[0])
            for j in range(RING):
                a = 2 * math.pi * j / RING
                out.append(q[i] + side[i] * w * math.cos(a) + nrm[i] * t * math.sin(a))
    return np.array(out)


def rope_rest(ropes):
    """Rope space for the strands of the material: around the rope and along it."""
    out = []
    for k, r in enumerate(ropes):
        rows = (r.n - 1) * 3 + 1
        for i in range(rows):
            s = i / (rows - 1)
            for j in range(RING):
                a = 2 * math.pi * j / RING
                out.append((float(r.w(0.5)[0]) * math.cos(a) + k * 0.31, float(r.w(0.5)[0]) * math.sin(a), -s * r.length))
    return np.array(out)


def rope_faces(ropes):
    faces, k = [], 0
    for r in ropes:
        rows = (r.n - 1) * 3 + 1
        for i in range(rows - 1):
            for j in range(RING):
                j2 = (j + 1) % RING
                faces.append((k + i * RING + j, k + i * RING + j2, k + (i + 1) * RING + j2, k + (i + 1) * RING + j))
        faces.append(tuple(k + j for j in range(RING)))
        faces.append(tuple(k + (rows - 1) * RING + j for j in range(RING)))
        k += rows * RING
    return faces


# ---------------------------------------------------------------------------
# Styles.  Each returns (static mesh or None, [ropes])
# ---------------------------------------------------------------------------
_tous = SNoise(11, 6, 60.0)
_curl = SNoise(7, 8, 95.0)


def _slick(a, phi, s):
    return 0.007 + 0.0015 * _tous((math.cos(phi) * 0.3, math.sin(phi) * 0.3, s * 0.05))


def h_short():
    return shell(lambda a, phi, s: 0.0065 + 0.0025 * _tous((math.cos(phi) * 0.1, math.sin(phi) * 0.1, s * 0.1)), cap=0.007), []


def h_swept():
    b = shell(lambda a, phi, s: 0.015 + 0.005 * smooth((a - 50) / 70.0) + 0.004 * _tous((math.cos(phi) * 0.25, math.sin(phi) * 0.25, s * 0.06)), cap=0.017)
    rng = np.random.default_rng(8)
    # fringe falling to one side, tufts over the ears and at the neck
    for a, z, d, ln in [(x, 1.786, (0.55, 0.9, -1.0), 0.062) for x in (-34, -20, -7, 6, 19, 32)] + \
                       [(s2 * x, 1.728, (-0.5, s2 * 0.35, -1.0), 0.045) for s2 in (1, -1) for x in (74, 90, 108)] + \
                       [(x, 1.655, (-0.45, 0.0, -1.0), 0.040) for x in (130, 147, 164, 180, 196, 213, 230)]:
        foot = head_point(math.radians(a), z, 0.006)
        cone(b, foot, foot + Vector(d).normalized() * ln * (0.85 + 0.3 * rng.random()), 0.018)
    return b, []


def h_spiky():
    b = shell(lambda a, phi, s: 0.012, cap=0.013)
    rng = np.random.default_rng(4)
    for p, n in scalp(42):
        d = (n * 0.8 + Vector((-0.18, 0.0, 0.62))).normalized()
        size = 0.75 + 0.5 * rng.random()
        cone(b, p - n * 0.004, p + d * 0.052 * size, 0.021)
    return b, []


def h_tail():
    b = merge(shell(_slick, cap=0.010), ellipsoid((-0.092, 0.0, 1.758), (0.016, 0.019, 0.019), 10, 6))
    ropes = []
    for y, ln, k in ((-0.010, 0.285, 0.85), (-0.005, 0.265, 0.75), (0.0, 0.305, 1.0), (0.005, 0.27, 0.8), (0.010, 0.28, 0.85)):
        w = [(0.0, 0.010), (0.2, 0.019 * k), (0.55, 0.023 * k), (0.8, 0.016 * k), (1.0, 0.003)]
        ropes.append(Rope((-0.096, y * 0.6, 1.758), (-0.80, y * 9.0, -0.25 - ln * 0.4), ln, w, n=8, stiff=0.42, hold=0.02))
    return b, ropes


def h_bun():
    return merge(shell(_slick, cap=0.010), ellipsoid((-0.040, 0.0, 1.810), (0.024, 0.024, 0.014), 10, 6),
                 ellipsoid((-0.050, 0.0, 1.838), (0.041, 0.041, 0.033), 14, 8)), []


def h_long():
    ropes = []
    for a in list(range(74, 180, 13)) + [180] + [360 - a for a in range(74, 180, 13)]:
        phi = math.radians(a)
        z = 1.752 if _deg(phi) > 90 else 1.735
        p = head_point(phi, z, 0.004)
        out = Vector((math.cos(phi), math.sin(phi), -0.9))
        ln = 0.255 if _deg(phi) > 100 else 0.235
        ropes.append(Rope(p, out, ln, [(0, 0.016), (0.3, 0.025), (0.75, 0.024), (1, 0.005)],
                          [(0, 0.008), (0.3, 0.015), (0.75, 0.013), (1, 0.003)], stiff=0.35, hold=0.025))
    return shell(lambda a, phi, s: 0.011 + 0.003 * _tous((math.cos(phi) * 0.2, math.sin(phi) * 0.2, s * 0.05)), cap=0.013), ropes


def h_mane():
    """Long hair with a parting in the middle, over the shoulders to the chest."""
    ropes = []
    half = [58, 68, 78, 90, 103, 117, 132, 148, 164]
    for a in half + [180] + [360 - v for v in reversed(half)]:
        phi, side = math.radians(a), _deg(math.radians(a))
        p = head_point(phi, 1.788, 0.002)
        fwd = 0.55 * smooth((108.0 - side) / 40.0)          # the front strands fall in front of the shoulders
        ln = 0.50 - 0.05 * abs(math.sin(a * 1.7))
        ropes.append(Rope(p, (math.cos(phi) * 0.8 + fwd, math.sin(phi), -0.9), ln,
                          [(0, 0.006), (0.12, 0.022), (0.35, 0.027), (0.7, 0.026), (0.9, 0.017), (1, 0.004)],
                          [(0, 0.003), (0.12, 0.012), (0.35, 0.017), (0.7, 0.016), (0.9, 0.011), (1, 0.003)],
                          n=11, stiff=0.32, hold=0.015, gi=1 if side < 100 else -1))
    b = shell(lambda a, phi, s: 0.012 + 0.003 * _tous((math.cos(phi) * 0.2, math.sin(phi) * 0.2, s * 0.05)), cap=0.005)
    return b, ropes


def h_dreads():
    ropes = []
    rng = np.random.default_rng(9)
    for z, step, a0 in ((1.742, 17, 66), (1.782, 24, 60)):
        for a in np.arange(a0, 360 - a0 + 1, step):
            phi = math.radians(float(a) + rng.uniform(-3, 3))
            p = head_point(phi, z, 0.004)
            out = Vector((math.cos(phi), math.sin(phi), -0.35))
            w = [(0, 0.012), (0.5, 0.0135), (0.92, 0.012), (1, 0.005)]
            ropes.append(Rope(p, out, 0.27 + rng.uniform(-0.03, 0.03), w, stiff=0.4, hold=0.012))
    return shell(lambda a, phi, s: 0.010 + 0.004 * _tous((math.cos(phi), math.sin(phi), s * 0.2)), cap=0.012), ropes


def h_curls():
    b = shell(lambda a, phi, s: 0.026 + 0.012 * smooth((a - 30) / 90.0), cap=0.034)
    rng = np.random.default_rng(6)
    for p, n in scalp(74, seed=5, low=0.004):
        r = 0.019 + 0.007 * rng.random()
        k = 0.020 + 0.014 * smooth((p.z - 1.70) / 0.08) + 0.010 * smooth((HEAD_C.x - p.x) / 0.08)
        c = p + n * k
        b = merge(b, ellipsoid(c, (r, r, r), 8, 5))
    return b, []


def h_mohawk():
    b = Builder()
    rng = np.random.default_rng(2)
    n = 15
    rows = []
    for i in range(n):
        s = i / (n - 1)
        th = math.radians(38 + 158 * s)            # over the top from the forehead to the neck
        d = Vector((math.cos(th), 0.0, math.sin(th)))
        r = 1.0 / math.sqrt((d.x / (0.094 if d.x > 0 else 0.102)) ** 2 + (d.z / HEAD_RZ) ** 2)
        foot = HEAD_C + d * (r - 0.006)
        h = 0.014 + 0.060 * math.sin(math.pi * min(1.0, 0.12 + s * 0.88)) ** 0.7 * (0.82 + 0.36 * (i % 2)) * (0.92 + 0.16 * rng.random())
        lean = (d + Vector((-0.30, 0.0, 0.10))).normalized()
        tip = foot + lean * h
        w = 0.021 * min(1.0, 4.0 * min(s, 1 - s) + 0.35)
        mid = foot.lerp(tip, 0.55)
        y = Vector((0, 1, 0))
        rows.append(b.ring([foot + y * w, mid + y * w * 0.62, tip + y * w * 0.12, tip - y * w * 0.12, mid - y * w * 0.62, foot - y * w]))
    for r0, r1 in zip(rows, rows[1:]):
        b.bridge(r0, r1)
    b.f.append(tuple(rows[0]))
    b.f.append(tuple(rows[-1]))
    return b, []


def h_wreath():
    up = Pchip([60, 90, 120, 180], np.array([1.722, 1.748, 1.752, 1.745]))
    return patch(66, 294, lambda a: hairline(math.radians(a)) - 0.002, lambda a: float(up(_deg(math.radians(a)))[0]),
                 lambda a, s: 0.013, na=33, nz=8), []


def _beard(depth, drop):
    lo = Pchip([0, 30, 60, 80, 95], np.array([1.572, 1.574, 1.590, 1.622, 1.660]))
    up = Pchip([0, 12, 24, 45, 70, 95], np.array([1.630, 1.632, 1.654, 1.652, 1.668, 1.712]))
    return patch(-95, 95, lambda a: float(lo(abs(a))[0]), lambda a: float(up(abs(a))[0]),
                 lambda a, s: depth * (1.0 - 0.45 * smooth((abs(a) - 45) / 50.0)) + 0.0015 * _tous((a * 0.02, s * 0.2, 0.0)),
                 na=41, nz=11, shift=lambda a, s: (0.0, 0.0, -drop * (1.0 - s) ** 1.2 * math.exp(-(a / 38.0) ** 2)))


def _moustache(half=27.0, droop=0.012, grow=0.010):
    return patch(-half, half, lambda a: 1.6435 - droop * (abs(a) / half) ** 2, lambda a: 1.6615 - droop * 0.55 * (abs(a) / half) ** 2,
                 lambda a, s: grow, na=17, nz=6)


def b_moustache():
    return _moustache(30.0, 0.014, 0.012), []


def b_goatee():
    return merge(_moustache(24.0, 0.016, 0.007),
                 patch(-26, 26, lambda a: 1.576, lambda a: 1.629, lambda a, s: 0.011, na=13, nz=8,
                       shift=lambda a, s: (0.008 * (1 - s), 0.0, -0.034 * (1.0 - s) * math.exp(-(a / 13.0) ** 2)))), []


def b_full():
    return merge(_beard(0.014, 0.016), _moustache(27.0, 0.012, 0.010)), []


def b_long():
    ropes = []
    for a, ln in ((-26, 0.15), (-13, 0.19), (0, 0.21), (13, 0.19), (26, 0.15)):
        p = head_point(math.radians(a), 1.598, 0.002)
        ropes.append(Rope(p, (0.55, math.sin(math.radians(a)) * 0.35, -1.0), ln,
                          [(0, 0.016), (0.4, 0.017), (0.8, 0.011), (1, 0.003)], [(0, 0.012), (0.4, 0.013), (0.8, 0.009), (1, 0.003)],
                          n=6, stiff=0.7, hold=0.03, face=True))
    return merge(_beard(0.013, 0.012), _moustache(28.0, 0.018, 0.010)), ropes


def b_sage():
    """Even more beard: broad and bushy down to the chest, moustache with long ends."""
    ropes = []
    tip = [(0, 0.010), (0.4, 0.010), (0.8, 0.007), (1, 0.002)]
    ropes.append(Rope(head_point(math.radians(-24), 1.650, 0.006), (0.35, -0.55, -1.0), 0.19, tip, n=8, stiff=0.6, face=True))
    for a, ln in ((-62, 0.18), (-46, 0.27), (-31, 0.35), (-16, 0.40), (0, 0.42), (16, 0.40), (31, 0.35), (46, 0.27), (62, 0.18)):
        r = math.radians(a)
        p = head_point(r, 1.600 + 0.022 * (abs(a) / 62.0) ** 2, 0.003)
        ropes.append(Rope(p, (0.50 * math.cos(r) + 0.10, math.sin(r) * 0.75, -1.0), ln,
                          [(0, 0.019), (0.35, 0.025), (0.75, 0.019), (1, 0.004)], [(0, 0.014), (0.35, 0.019), (0.75, 0.014), (1, 0.003)],
                          n=8, stiff=0.75, hold=0.02, face=True))
    ropes.append(Rope(head_point(math.radians(24), 1.650, 0.006), (0.35, 0.55, -1.0), 0.19, tip, n=8, stiff=0.6, face=True))
    return merge(_beard(0.021, 0.018), _moustache(30.0, 0.016, 0.014)), ropes


def b_glasses():
    """No beard but glasses with a thin frame: two rounded rims, bridge, temples."""
    b = Builder()
    front = lambda y, z: Vector((0.1215 - 5.5 * y * y + (z - 1.704) * 0.10, y, z))

    def wire(path, r, closed=False):
        rows = []
        for i, p in enumerate(path):
            a = path[i - 1] if i or closed else p
            c = path[(i + 1) % len(path)] if i + 1 < len(path) or closed else p
            d = (c - a).normalized()
            x = d.cross(Vector((0.3, 0.2, 0.9))).normalized()
            y = d.cross(x)
            rows.append(b.ring([p + (x * math.cos(t) + y * math.sin(t)) * r for t in (2 * math.pi * j / 6 for j in range(6))]))
        for r0, r1 in zip(rows, rows[1:] + (rows[:1] if closed else [])):
            b.bridge(r0, r1)
        if not closed:
            b.cap(rows[0], path[0])
            b.cap(rows[-1], path[-1], flip=True)
    for side in (1, -1):
        rim = []
        for j in range(20):
            t = 2.0 * math.pi * j / 20
            c, s = math.cos(t), math.sin(t)
            k = (abs(c) ** 3.2 + abs(s) ** 3.2) ** (-1.0 / 3.2)           # between ellipse and rectangle
            rim.append(front(side * (0.0365 + 0.0245 * k * c), 1.7035 + 0.0175 * k * s))
        wire(rim, 0.0019, True)
        wire([front(side * 0.0605, 1.712), front(side * 0.066, 1.713)] +
             [head_point(side * math.radians(a), 1.713, 0.005) for a in (58, 68, 78, 88, 98)] +
             [head_point(side * math.radians(106), 1.704, 0.005)], 0.0019)
    wire([front(y, 1.7085 + 0.0035 * math.cos(y * 120.0)) for y in (-0.0125, -0.006, 0.0, 0.006, 0.0125)], 0.0019)
    return b, []


HAIR = {"short": h_short, "swept": h_swept, "spiky": h_spiky, "tail": h_tail, "bun": h_bun, "long": h_long, "mane": h_mane,
        "dreads": h_dreads, "curls": h_curls, "mohawk": h_mohawk, "wreath": h_wreath}
BEARD = {"none": None, "moustache": b_moustache, "goatee": b_goatee, "full": b_full, "long": b_long, "sage": b_sage,
         "glasses": b_glasses}


def hair_material(name, comb):
    """Neutral grey with strands along the combing direction (stretch of the noise)."""
    m = _principled(name, (0.42, 0.42, 0.42), 0.50, bump=(15.0, comb, 0.75, 2.0), spec=0.45)
    nt = m.node_tree
    bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    nz = next(n for n in nt.nodes if n.type == "TEX_NOISE")
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.34, 0.66
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.29, 0.53
    nt.links.new(nz.outputs["Fac"] if "Fac" in nz.outputs else nz.outputs[0], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], bs.inputs["Base Color"])
    return m


# strands: along x (combed back), along z (hanging) or none in particular
COMB = {"tail": (0.5, 4.0, 4.0), "bun": (0.5, 4.0, 4.0), "short": (3.0, 3.5, 3.0), "spiky": (3.0, 3.0, 1.2),
        "curls": (2.0, 2.0, 2.0), "mohawk": (4.5, 1.0, 0.7), "swept": (2.2, 3.0, 0.8), "wreath": (1.6, 3.0, 1.6)}


class Heads:
    """All styles as objects next to the fighter; show() picks what is rendered."""

    def __init__(self, char):
        self.char = char
        mats = dict(char["mats"])
        grey = mats["plain"] = _principled("kk_hair_grey", (0.42, 0.42, 0.42), 0.50, spec=0.45)
        cx = kk_model.Ctx(char["coll"], char["arm"], mats)
        by_name = {ob.name: ob for ob in char["parts"]}
        brows = [by_name["brow_L"], by_name["brow_R"]]
        for ob in brows:
            ob.data.materials[0] = grey
        # the hair of the player himself is never shown here
        self.objects = {None: [by_name["hair"]]}
        self.ropes = {}
        self.brows = brows
        for kind, table in (("hair", HAIR), ("beard", BEARD)):
            for name, make in table.items():
                if make is None:
                    self.objects.setdefault((kind, name), [])
                    continue
                b, ropes = make()
                mats[name] = hair_material("kk_%s_%s" % (kind, name), COMB.get(name, (3.5, 3.5, 0.7)))
                obs = [cx.add("%s_%s" % (kind, name), b, rigid("head"), [name], [kind], subsurf=1)]
                if ropes:
                    me = bpy.data.meshes.new("%s_%s_ropes" % (kind, name))
                    n = sum(((r.n - 1) * 3 + 1) * RING for r in ropes)
                    me.from_pydata([(0, 0, 0)] * n, [], rope_faces(ropes))
                    me.materials.append(mats[name])
                    at = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
                    at.data.foreach_set("vector", rope_rest(ropes).astype(np.float32).ravel())
                    for p in me.polygons:
                        p.use_smooth = True
                    ob = bpy.data.objects.new(me.name, me)
                    char["coll"].objects.link(ob)
                    ob["kk_ids"] = [kk_model.PID[kind]]
                    cx.parts.append(ob)
                    obs.append(ob)
                    self.ropes[(kind, name)] = ropes
                self.objects[(kind, name)] = obs
        char["parts"].extend(cx.parts)
        self.show(None)

    def show(self, *keys, brows=False):
        for obs in self.objects.values():
            for ob in obs:
                ob.hide_render = True
        for k in keys:
            if k:
                for ob in self.objects[k]:
                    ob.hide_render = False
        for ob in self.brows:
            ob.hide_render = not brows

    def pose_ropes(self, key, pts, head):
        me = self.objects[key][-1].data
        me.vertices.foreach_set("co", rope_verts(self.ropes[key], pts, head).astype(np.float32).ravel())
        me.update()
