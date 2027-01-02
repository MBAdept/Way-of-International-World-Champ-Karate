"""The little bull of the first bonus round and his flower: model, moves, sprites.

    /opt/bl/bin/python tools/blender/bull.py render [--moves run,ko] [--frames 0,3] [--shard 0/4] [--ss 2]
    /opt/bl/bin/python tools/blender/bull.py points      (only the body points, after a change of them)
    /opt/bl/bin/python tools/blender/bull.py pack

An own design, built from nothing but the numbers below: the body is a handful of
ellipsoids and tapered limbs that melt into each other (a distance field, turned
into a mesh for every single picture), horns, eyes, hooves and tufts are put on
top. Camera, light and ink lines are the same as for the fighters (kk_render.py).

`render` writes build/bull/<move>_<n>.png, `pack` puts them on one sheet:
assets/bonus/bull.webp and bull.json (moves, pictures, body points).
x = forward (he looks to the right), y = away from the camera, z = up; metres.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
BUILD, OUT = os.path.join(REPO, "build", "bull"), os.path.join(REPO, "assets", "bonus")

COAT = (0.150, 0.052, 0.022)
DARK = (0.030, 0.016, 0.013)
PALE = (0.62, 0.42, 0.27)
PINK = (0.56, 0.20, 0.17)
HORN = (0.78, 0.66, 0.46)
PETAL = (0.74, 0.022, 0.050)
STEM = (0.085, 0.260, 0.060)
NEAR, FAR = -1.0, 1.0


# ---------------------------------------------------------------- vectors ----
def V(*a):
    return np.array(a, dtype=float)


def rot(pitch=0.0, yaw=0.0, roll=0.0):
    """Degrees. pitch: nose up, yaw: nose away from the camera, roll: to the camera's side."""
    p, y, r = (math.radians(a) for a in (pitch, yaw, roll))
    P = np.array([[math.cos(p), 0, -math.sin(p)], [0, 1, 0], [math.sin(p), 0, math.cos(p)]])
    Y = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    R = np.array([[1, 0, 0], [0, math.cos(r), math.sin(r)], [0, -math.sin(r), math.cos(r)]])
    return Y @ P @ R


def bend(a, b, la, lb, side):
    """Joint between a and b with the bones la and lb; side = which way it points in x."""
    d = b - a
    n = max(float(np.linalg.norm(d)), 1e-6)
    reach = min(n, (la + lb) * 0.999)
    b = a + d / n * reach
    q = (la * la - lb * lb + reach * reach) / (2 * reach)
    h = math.sqrt(max(la * la - q * q, 0.0))
    u = d / n
    w = V(u[2], 0.0, -u[0])
    if w[0] * side < 0:
        w = -w
    return a + u * q + w * h, b


# --------------------------------------------------------- distance field ----
def ell(c, r, R=np.eye(3), k=0.05, paint=COAT):
    return {"c": np.asarray(c, float), "r": np.asarray(r, float), "R": R, "k": k, "paint": paint}


def limb(a, b, ra, rb, k=0.03, paint=COAT, flat=1.0):
    return {"a": np.asarray(a, float), "b": np.asarray(b, float), "ra": ra, "rb": rb, "k": k, "paint": paint, "flat": flat}


def distance(s, p):
    if "c" in s:
        q = (p - s["c"]) @ s["R"]
        k0 = np.linalg.norm(q / s["r"], axis=-1)
        k1 = np.linalg.norm(q / (s["r"] ** 2), axis=-1)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    ab = s["b"] - s["a"]
    t = np.clip((p - s["a"]) @ ab / max(float(ab @ ab), 1e-9), 0.0, 1.0)
    d = p - (s["a"] + t[..., None] * ab)
    d[..., 1] *= s["flat"]
    return np.linalg.norm(d, axis=-1) - (s["ra"] + t * (s["rb"] - s["ra"]))


def ends(s):
    """Lower and upper corner of the box around a shape."""
    if "c" in s:
        r = np.sqrt(((s["R"] * s["r"]) ** 2).sum(axis=1))
        return s["c"] - r, s["c"] + r
    r = max(s["ra"], s["rb"])
    return np.minimum(s["a"], s["b"]) - r, np.maximum(s["a"], s["b"]) + r


def field(shapes, lo, hi, step):
    """Smooth union on a grid; every shape is worked out only around itself."""
    ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
    d = np.full([len(a) for a in ax], 1.0)
    for s in shapes:
        k = s["k"]
        a, b = ends(s)
        at = tuple(slice(*np.searchsorted(ax[i], (a[i] - k - 2 * step, b[i] + k + 2 * step))) for i in range(3))
        p = np.stack(np.meshgrid(*(ax[i][at[i]] for i in range(3)), indexing="ij"), axis=-1)
        e, old = distance(s, p), d[at]
        h = np.maximum(k - np.abs(old - e), 0.0) / k
        d[at] = np.minimum(old, e) - h * h * k * 0.25
    return d


def paint_of(shapes, p):
    w = np.stack([np.exp(-np.maximum(distance(s, p), -0.02) / 0.012) for s in shapes], axis=-1) + 1e-12
    c = np.array([s["paint"] for s in shapes])
    return (w @ c) / w.sum(axis=-1, keepdims=True)


def surface(f, lo, step):
    """Surface nets: one corner per cell the surface runs through."""
    inside = f < 0
    n = np.array(f.shape)
    idx = np.full(n - 1, -1, dtype=np.int64)
    corner = [inside[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    some, every = np.logical_or.reduce(corner), np.logical_and.reduce(corner)
    cells = np.argwhere(some & ~every)
    idx[tuple(cells.T)] = np.arange(len(cells))
    total, hits = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for axis in range(3):
        o = np.eye(3, dtype=int)[axis]
        for u in (0, 1):
            for v in (0, 1):
                off = np.zeros(3, dtype=int)
                off[(axis + 1) % 3], off[(axis + 2) % 3] = u, v
                a = cells + off
                fa, fb = f[tuple(a.T)], f[tuple((a + o).T)]
                cut = (fa < 0) != (fb < 0)
                t = np.where(cut, fa / np.where(cut, fa - fb, 1.0), 0.0)
                total += np.where(cut[:, None], a + t[:, None] * o, 0.0)
                hits += cut
    verts = lo + step * total / hits[:, None]
    faces = []
    for axis in range(3):
        o = np.eye(3, dtype=int)[axis]
        b, c = np.eye(3, dtype=int)[(axis + 1) % 3], np.eye(3, dtype=int)[(axis + 2) % 3]
        m = n - o
        cut = inside[:m[0], :m[1], :m[2]] != inside[o[0]:, o[1]:, o[2]:]
        e = np.argwhere(cut)
        e = e[(e[:, (axis + 1) % 3] > 0) & (e[:, (axis + 2) % 3] > 0)]
        e = e[(e[:, (axis + 1) % 3] < n[(axis + 1) % 3] - 1) & (e[:, (axis + 2) % 3] < n[(axis + 2) % 3] - 1)]
        q = np.stack([idx[tuple((e - b - c).T)], idx[tuple((e - c).T)], idx[tuple(e.T)], idx[tuple((e - b).T)]], axis=1)
        flip = ~inside[tuple(e.T)]
        q[flip] = q[flip][:, ::-1]
        faces.append(q)
    return verts, np.concatenate(faces)


# ------------------------------------------------------------------ parts ----
class Model:
    """Everything that is to be seen in one picture, as plain meshes."""

    def __init__(self):
        self.meshes = []      # (name, verts, faces, colours, part id, roughness)

    def skin(self, shapes, step, pid, rough=0.62):
        box = np.array([ends(s) for s in shapes])
        lo, hi = box[:, 0].min(axis=0) - 0.04, box[:, 1].max(axis=0) + 0.04
        v, f = surface(field(shapes, lo, hi, step), lo, step)
        self.meshes.append(("skin%d" % len(self.meshes), v, f, paint_of(shapes, v), pid, rough))

    def tube(self, pts, radii, paints, pid, rough=0.5, n=12, steps=10, flat=1.0):
        """A tapered tube along the curve through pts."""
        pts, radii, paints = (np.asarray(a, float) for a in (pts, radii, paints))
        t = np.linspace(0, len(pts) - 1, steps * (len(pts) - 1) + 1)
        i = np.minimum(t.astype(int), len(pts) - 2)
        u = (t - i)[:, None]
        p0, p1 = pts[np.maximum(i - 1, 0)], pts[i]
        p2, p3 = pts[i + 1], pts[np.minimum(i + 2, len(pts) - 1)]
        line = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)
        r = np.interp(t, range(len(radii)), radii)
        col = np.stack([np.interp(t, range(len(paints)), paints[:, k]) for k in range(3)], axis=1)
        tang = np.gradient(line, axis=0)
        tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
        side = np.cross(tang, V(0.13, 0.97, 0.21))
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        up = np.cross(side, tang)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        v = (line[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * side[:, None] + flat * np.sin(a)[None, :, None] * up[:, None])).reshape(-1, 3)
        m = len(line)
        f = [(j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k) for j in range(m - 1) for k in range(n)]
        v = np.concatenate([v, line[:1], line[-1:]])
        c = np.concatenate([np.repeat(col, n, axis=0), col[:1], col[-1:]])
        f += [(m * n, (k + 1) % n, k, k) for k in range(n)] + [(m * n + 1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n, (m - 1) * n + (k + 1) % n) for k in range(n)]
        self.meshes.append(("tube%d" % len(self.meshes), v, np.array(f), c, pid, rough))

    def ball(self, c, r, R, paint, pid, rough=0.3, cut=None, n=18):
        """Ellipsoid; cut = (normal, offset): only what lies beyond that plane (in its own axes)."""
        u = np.linspace(0, math.pi, n)
        a = np.linspace(0, 2 * math.pi, 2 * n, endpoint=False)
        q = np.stack([np.outer(np.cos(u), np.ones_like(a)), np.outer(np.sin(u), np.cos(a)), np.outer(np.sin(u), np.sin(a))], axis=-1).reshape(-1, 3)
        if cut is not None:
            nrm = np.asarray(cut[0], float) / np.linalg.norm(cut[0])
            below = np.minimum(q @ nrm - cut[1], 0.0)
            q = q - below[:, None] * nrm
        m = len(a)
        f = [(j * m + k, j * m + (k + 1) % m, (j + 1) * m + (k + 1) % m, (j + 1) * m + k) for j in range(n - 1) for k in range(m)]
        v = np.asarray(c, float) + (q * np.asarray(r, float)) @ np.asarray(R).T
        self.meshes.append(("ball%d" % len(self.meshes), v, np.array(f), np.tile(paint, (len(v), 1)), pid, rough))

    def turn(self, R, pivot, shift):
        out = []
        for name, v, f, c, pid, rough in self.meshes:
            out.append((name, (v - pivot) @ R.T + pivot + shift, f, c, pid, rough))
        self.meshes = out


SKIN, EYE, HOOF, HORNS, TUFT, TONGUE = 10, 11, 13, 12, 14, 5
HEAD_L = 0.40                 # poll to nose
FRONT, HIND = (0.345, 0.255), (0.25, 0.25, 0.235)
BIG = 1.24                    # the head is larger than life

POSE = dict(
    x=0.0, z=0.0, pitch=0.0,          # of the trunk
    arch=0.0,                         # back up (+) or hollow (-)
    squash=0.0,                       # pressed together from the front
    neck=52.0, reach=0.27,            # angle and length of the neck
    head=(-18.0, 0.0, 0.0),           # pitch, yaw, roll in the world
    legs=None,                        # four feet: near front, far front, near hind, far hind: (x, z, tip)
    splay=0.0,                        # 1 = the hind legs lie stretched out behind him
    tail=(150.0, 100.0, 60.0),        # directions of its three pieces
    ears=0.0, lid=0.25, slant=0.0, look=(0.0, 0.0), eye="open",
    mouth=0.0, tongue=0.0, blow=0.0, smile=0.0,
    roll=0.0, yaw=0.0, lift=0.0,      # the whole animal, after everything else
)
STAND = ((0.27, 0.0, 0.0), (0.33, 0.0, 0.0), (-0.47, 0.0, 0.0), (-0.40, 0.0, 0.0))


def build(**pose):
    """-> (Model, body points)"""
    p = {**POSE, **pose}
    m = Model()
    hipc, trunk = V(-0.10 + p["x"], 0, 0.76 + p["z"]), rot(p["pitch"])
    sq = 1.0 - 0.30 * p["squash"]

    def at(x, y, z):
        """A point of the trunk, which bends with the arch of the back."""
        return hipc + trunk @ V(x * sq * 0.90, y * (1 + 0.15 * p["squash"]), z + p["arch"] * 0.10 * (1 - (x / 0.45) ** 2))

    body = [
        ell(at(0.32, 0, 0.02), (0.27, 0.215, 0.280), trunk),
        ell(at(0.02, 0, -0.040), (0.34, 0.215, 0.225), trunk, 0.10),
        ell(at(-0.32, 0, 0.015), (0.225, 0.195, 0.215), trunk, 0.08),
        ell(at(0.36, 0, 0.215), (0.23, 0.125, 0.155), trunk @ rot(4), 0.08),            # the hump
    ]
    base, poll = at(0.46, 0, 0.09), None
    a = math.radians(p["neck"])
    poll = base + V(math.cos(a), 0, math.sin(a)) * p["reach"]
    body.append(limb(base - V(0.08, 0, 0.02), poll, 0.225, 0.150, 0.07))
    body.append(limb(at(0.44, 0, -0.16), poll + V(0.03, 0, -0.12), 0.10, 0.06, 0.09))            # dewlap

    # legs -------------------------------------------------------------------
    feet = p["legs"] or STAND
    hooves = []
    for i, step in enumerate(feet):
        fx, fz, tip, wide = (*step, 0.0)[:4]
        y = (NEAR if i % 2 == 0 else FAR) * 0.125
        tipR = rot(-tip)
        foot = V(fx + p["x"], y + math.copysign(wide, y), fz)
        pastern = foot + tipR @ V(-0.045, 0, 0.115)
        if i < 2:
            top = at(0.34, y, -0.06)
            knee, pastern = bend(top, pastern, FRONT[0], FRONT[1], 1.0)
            body += [ell(at(0.33, y * 1.05, 0.0), (0.15, 0.085, 0.21), trunk @ rot(-14), 0.030),
                     limb(top, top + (knee - top) * 0.55, 0.112, 0.078, 0.04),
                     limb(top + (knee - top) * 0.5, knee, 0.078, 0.056, 0.04),
                     limb(knee, pastern, 0.055, 0.042, 0.025, DARK)]
        else:
            top = at(-0.33, y, 0.0)
            away = pastern - top
            s = -62 + 0.55 * math.degrees(math.atan2(away[0] + 0.02, -away[2]))
            s = math.radians(s + (-148 - s) * p["splay"])
            stifle = top + V(math.cos(s), 0, math.sin(s)) * HIND[0]
            hock, pastern = bend(stifle, pastern, HIND[1], HIND[2], -1.0)
            body += [limb(top + V(-0.03, 0, 0), stifle, 0.172, 0.118, 0.035),
                     limb(stifle, hock, 0.108, 0.055, 0.045),
                     limb(hock, pastern, 0.053, 0.042, 0.025, DARK)]
        foot = pastern - tipR @ V(-0.045, 0, 0.115)
        body.append(limb(pastern, foot + tipR @ V(-0.018, 0, 0.055), 0.042, 0.047, 0.02, DARK))
        hooves.append((foot, tipR))
    for foot, R in hooves:
        m.tube([foot + R @ V(-0.022, 0, 0.060), foot + R @ V(-0.008, 0, 0.030), foot + R @ V(0.0, 0, 0.0)], (0.047, 0.057, 0.064),
               [(0.10, 0.085, 0.075)] * 3, HOOF, 0.35, 14, 4)

    # head -------------------------------------------------------------------
    H = rot(*p["head"])

    def on(x, y, z):
        return poll + H @ V(x, y, z)

    jaw = p["mouth"]
    first = len(m.meshes)
    head = [
        ell(on(0.055, 0, -0.005), (0.145, 0.130, 0.130), H, 0.06),
        limb(on(0.10, 0, -0.005), on(0.32, 0, -0.030), 0.112, 0.082, 0.05),
        ell(on(0.335, 0, -0.030), (0.088, 0.098, 0.078), H, 0.04, PALE),                       # muzzle
        ell(on(0.10, 0, -0.085), (0.12, 0.095, 0.070), H, 0.05),                                # cheeks
        limb(on(0.12, 0, -0.085), on(0.300, 0, -0.095 - 0.07 * jaw), 0.055, 0.043, 0.03 + 0.02 * (1 - jaw), COAT),
        ell(on(0.318, 0, -0.100 - 0.075 * jaw), (0.055, 0.062, 0.032), H, 0.022, PALE),          # lower lip
    ]
    for y in (NEAR, FAR):
        head.append(ell(on(0.135, y * 0.082, 0.060), (0.062, 0.042, 0.030), H @ rot(-8 + p["slant"]), 0.03, COAT))      # brows
        head.append(ell(on(0.385, y * 0.046, 0.000), (0.036, 0.034, 0.030), H, 0.02, PALE))                             # nostrils' rims
    for s in head:
        for key in ("a", "b", "c"):
            if key in s:
                s[key] = poll + (s[key] - poll) * BIG
        for key in ("r", "ra", "rb", "k"):
            if key in s:
                s[key] = s[key] * BIG
    for y in (NEAR, FAR):
        wide = 1.0 + 0.5 * p["blow"]
        m.ball(on(0.408, y * 0.056, 0.002), (0.022, 0.024, 0.017 * wide), H @ rot(0, -25 * y), (0.02, 0.008, 0.008), SKIN, 0.8)
    # the line of the mouth
    lip = [on(0.395, 0, -0.066 - 0.01 * jaw), on(0.372, 0.066 * NEAR, -0.068 - 0.015 * jaw), on(0.300, 0.088 * NEAR, -0.078 - 0.02 * jaw),
           on(0.232, 0.090 * NEAR, -0.088 - 0.03 * max(p["slant"], 0) / 30.0 + 0.050 * p["smile"])]
    m.tube(lip, (0.006, 0.008, 0.008, 0.003), [(0.03, 0.01, 0.01)] * 4, SKIN, 0.9, 8, 6)
    ring = [on(0.414 + 0.040 * math.sin(a) * 0.8, 0.034 * math.cos(a), -0.034 - 0.036 * (1 - math.cos(a * 0.5) * 0) * math.sin(a) ** 2 - 0.018 * math.sin(a)) for a in np.linspace(0.0, math.pi, 9)]
    m.tube(ring, (0.0085,) * 9, [(0.80, 0.52, 0.12)] * 9, EYE, 0.25, 8, 3)
    if p["tongue"] > 0:
        t = p["tongue"]
        m.tube([on(0.30, -0.02, -0.085 - 0.05 * jaw), on(0.375, -0.050, -0.095 - 0.05 * jaw), on(0.40, -0.085, -0.12 - 0.05 * jaw - 0.04 * t), on(0.395, -0.095, -0.13 - 0.05 * jaw - 0.12 * t)],
               (0.030, 0.034, 0.034, 0.020), [PINK] * 4, TONGUE, 0.35, 12, 6, 0.45)

    # eyes, ears, horns, curls -----------------------------------------------
    for y in (NEAR, FAR):
        eye, E = on(0.152, y * 0.092, 0.026), H @ rot(0, -62.0 * -y)
        if p["eye"] == "open":
            m.ball(eye, (0.048,) * 3, E, (0.95, 0.90, 0.78), EYE, 0.18)
            lx, lz = p["look"]
            d = V(1.0, -0.42 * y + 0.5 * lx * -y, 0.05 + 0.6 * lz)
            d /= np.linalg.norm(d)
            m.ball(eye + H @ rot(0, 0) @ V(d[0] * 0.021, y * 0.0335, d[2] * 0.019), (0.025, 0.018, 0.028), E, (0.012, 0.008, 0.007), EYE, 0.12)
            m.ball(eye + H @ V(d[0] * 0.021 + 0.009, y * 0.0505, d[2] * 0.019 + 0.012), (0.0068,) * 3, E, (1, 1, 1), EYE, 0.1, n=8)
        if p["eye"] == "x":
            m.ball(eye, (0.048,) * 3, E, (0.95, 0.90, 0.78), EYE, 0.18)
            for s in (1, -1):
                m.tube([eye + H @ V(-0.027, y * 0.044, -0.027 * s), eye + H @ V(0, y * 0.054, 0), eye + H @ V(0.027, y * 0.044, 0.027 * s)], (0.0095,) * 3, [(0.012, 0.008, 0.007)] * 3, EYE, 0.5, 8, 5)
        # upper lid: a cap that comes down, slanted when he is angry
        lid = 1.0 if p["eye"] in ("shut", "glad") else p["lid"]
        sl = math.radians(p["slant"])
        m.ball(eye, (0.0540,) * 3, H, COAT, SKIN, 0.6, cut=((-math.sin(sl), 0, math.cos(sl)), 0.95 - 1.75 * lid))
        if p["eye"] == "shut":
            m.tube([eye + H @ V(-0.046, y * 0.026, -0.010), eye + H @ V(0.0, y * 0.046, -0.032), eye + H @ V(0.046, y * 0.026, -0.010)], (0.004, 0.0075, 0.004), [(0.012, 0.008, 0.007)] * 3, EYE, 0.5, 8, 6)
        if p["eye"] == "glad":      # shut, and laughing
            m.tube([eye + H @ V(-0.046, y * 0.030, -0.022), eye + H @ V(0.0, y * 0.052, 0.014), eye + H @ V(0.046, y * 0.030, -0.022)], (0.005, 0.0095, 0.005), [(0.012, 0.008, 0.007)] * 3, EYE, 0.5, 8, 6)
        ear = on(0.000, y * 0.105, 0.045)
        e = p["ears"]
        R = H @ rot(-28 * e - 6, 0, 0)
        tip = R @ V(-0.100, y * 0.165, 0.012 - 0.075 * e)
        m.tube([ear, ear + tip * 0.45 + V(0, 0, 0.012), ear + tip], (0.028, 0.060, 0.010), [COAT, COAT, DARK], TUFT, 0.7, 12, 8, 0.45)
        horn = on(0.035, y * 0.075, 0.095)
        m.tube([horn, horn + H @ V(0.005, y * 0.085, 0.022), horn + H @ V(0.045, y * 0.150, 0.085), horn + H @ V(0.075, y * 0.140, 0.185)],
               (0.037, 0.033, 0.022, 0.003), [HORN, HORN, (0.60, 0.46, 0.28), (0.05, 0.035, 0.03)], HORNS, 0.28, 14, 8)
    curls = [ell(on(0.040, 0, 0.112), (0.064, 0.070, 0.050), H, 0.02, DARK)]
    for dx, dy, dz, r in ((0.085, -0.042, 0.112, 0.036), (0.098, 0.024, 0.108, 0.036), (0.128, -0.012, 0.088, 0.032), (0.158, -0.020, 0.062, 0.023),
                          (0.010, -0.045, 0.140, 0.036), (0.016, 0.045, 0.140, 0.036), (0.060, 0.000, 0.145, 0.034), (-0.030, 0.0, 0.120, 0.036)):
        curls.append(ell(on(dx, dy, dz), (r, r, r), H, 0.012, DARK))
    m.skin(curls, 0.008, TUFT, 0.75)
    m.meshes[first:] = [(name, poll + (v - poll) * BIG, f, c, pid, rough) for name, v, f, c, pid, rough in m.meshes[first:]]
    m.skin(body + head, 0.0125, SKIN)

    # tail -------------------------------------------------------------------
    pts = [at(-0.46, 0, 0.13)]
    for ang, ln in zip(p["tail"], (0.17, 0.17, 0.15)):
        pts.append(pts[-1] + V(math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))) * ln)
    pts = [q + V(0, -0.02 * i, 0) for i, q in enumerate(pts)]
    m.tube(pts, (0.044, 0.026, 0.020, 0.016), [COAT] * 4, SKIN, 0.6)
    d = pts[-1] - pts[-2]
    d /= np.linalg.norm(d)
    m.tube([pts[-1] - d * 0.03, pts[-1] + d * 0.02, pts[-1] + d * 0.08 + V(0, 0, 0.008), pts[-1] + d * 0.14 + V(0, 0, 0.002), pts[-1] + d * 0.21 + V(0, 0, -0.03)], (0.016, 0.038, 0.048, 0.034, 0.003), [DARK] * 5, TUFT, 0.8, 12, 8)

    far = lambda *a: poll + (on(*a) - poll) * BIG
    points = {"nose": far(0.40, 0, -0.01), "brow": far(0.16, 0, 0.06), "poll": far(0.0, 0, 0.12), "lips": far(0.385, 0.030 * NEAR, -0.070), "chest": at(0.45, 0, -0.05),
              "back": at(0.0, 0, 0.20), "rump": at(-0.52, 0, 0.05)}
    if p["roll"] or p["yaw"] or p["lift"]:
        R, pivot, shift = rot(0, p["yaw"], p["roll"]), V(p["x"] - 0.05, 0, 0), V(0, 0, p["lift"])
        m.turn(R, pivot, shift)
        points = {k: R @ (v - pivot) + pivot + shift for k, v in points.items()}
    return m, points


def flower():
    """A single carnation, larger than life, upright; "grip" = where one holds it."""
    m = Model()
    z0, lean = 0.60, rot(0, 0, 26)
    grip = V(0, 0, z0)
    top = grip + V(0.012, 0, 0.150)
    m.tube([grip + V(0.010, 0, -0.125), grip + V(0.0, 0, -0.03), grip + V(0.0, 0, 0.07), top], (0.0095, 0.0105, 0.0110, 0.0120), [STEM] * 4, HOOF, 0.6, 10, 6)
    for side, low, long in ((1, 0.035, 0.088), (-1, 0.058, 0.074)):      # leaves
        a = grip + V(0, 0, low)
        m.tube([a, a + V(side * 0.030, -0.012, 0.034), a + V(side * long * 0.8, -0.016, 0.050), a + V(side * long, -0.014, 0.036)], (0.006, 0.014, 0.011, 0.002), [STEM] * 4, HOOF, 0.6, 8, 6, 0.4)
    m.tube([top - V(0, 0, 0.012), top + lean @ V(0, 0, 0.022), top + lean @ V(0, 0, 0.052)], (0.013, 0.027, 0.032), [STEM] * 3, TUFT, 0.6, 14, 6)      # calyx
    # ruffled petals: cups inside each other, the inner ones higher
    for k, (wide, low, high, waves) in enumerate(((0.118, 0.040, 0.066, 9), (0.094, 0.046, 0.100, 8), (0.064, 0.050, 0.126, 6), (0.030, 0.056, 0.138, 4))):
        rows, n = 9, waves * 10
        u = np.linspace(0.0, 1.0, rows)[:, None]
        a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)[None] + k * 0.7
        edge = np.sign(np.sin(waves * a)) * np.abs(np.sin(waves * a)) ** 0.7
        r = wide * u ** 0.75 * (1 + 0.13 * edge * u ** 2)
        z = low + (high - low) * u ** 1.4 + 0.012 * np.cos(waves * a + 0.8) * u ** 2
        v = np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, r.shape)], axis=-1).reshape(-1, 3)
        f = np.array([(j * n + q, j * n + (q + 1) % n, (j + 1) * n + (q + 1) % n, (j + 1) * n + q) for j in range(rows - 1) for q in range(n)])
        c = np.array(PETAL) * (0.42 + 0.50 * u[..., None] ** 1.5 + 0.13 * (edge[..., None] + 0.3) * u[..., None]) * (1.0 + 0.10 * k)
        m.meshes.append(("petal%d" % k, top + v @ lean.T, f, np.broadcast_to(c, (rows, n, 3)).reshape(-1, 3), (TONGUE, SKIN)[k % 2], 0.6))
    return m, {"grip": grip, "blossom": top + lean @ V(0, 0, 0.07)}


# ------------------------------------------------------------------ moves ----
def gait(t, lift, reach, duty, x0, tip=35.0):
    """Path of one foot: on the ground it goes back evenly, then it swings forward. t = 0..1"""
    t %= 1.0
    if t < duty:
        return x0 + reach * (1 - 2 * t / duty), 0.0, 0.0
    u = (t - duty) / (1 - duty)
    s = u * u * (3 - 2 * u)
    up = math.sin(math.pi * u) ** 0.8 * lift
    return x0 + reach * (2 * s - 1), up, tip * math.sin(2 * math.pi * min(u * 1.1, 1.0)) * (1.0 if u < 0.5 else 0.5)


def run(t):
    """Gallop: both hind feet, both front feet, and all four in the air."""
    s = math.sin(2 * math.pi * t)
    c = math.cos(2 * math.pi * t)
    legs = (gait(t - 0.48, 0.25, 0.30, 0.27, 0.30, 55), gait(t - 0.60, 0.25, 0.30, 0.27, 0.34, 55),
            gait(t - 0.02, 0.20, 0.30, 0.27, -0.36, 40), gait(t - 0.13, 0.20, 0.30, 0.27, -0.31, 40))
    return dict(z=-0.02 + 0.035 * math.cos(4 * math.pi * (t - 0.08)), pitch=-3 + 7 * c, arch=0.55 * s, legs=legs,
                neck=61 + 5 * s, reach=0.30, head=(-15 + 4 * s, 0, 0), tail=(140 + 14 * s, 168 + 20 * c, 190 - 24 * s),
                lid=0.42, slant=-26, ears=0.75, look=(0.3, 0.0), blow=0.6)


def walk(t, sulk=1.0):
    s, c = math.sin(2 * math.pi * t), math.cos(2 * math.pi * t)
    legs = (gait(t - 0.25, 0.10, 0.17, 0.62, 0.28, 35), gait(t - 0.75, 0.10, 0.17, 0.62, 0.31, 35),
            gait(t - 0.0, 0.09, 0.17, 0.62, -0.45, 25), gait(t - 0.5, 0.09, 0.17, 0.62, -0.42, 25))
    return dict(z=-0.015 + 0.010 * math.cos(4 * math.pi * t), pitch=0.8 * s, legs=legs, neck=40 - 3 * math.cos(4 * math.pi * t),
                head=(-30 + 3 * math.cos(4 * math.pi * t), 0, 0), tail=(228 + 8 * s, 262 + 14 * s, 272 + 20 * c),
                lid=0.45, slant=10 * sulk, ears=0.5, look=(0.2, -0.3))


def mix(a, b, u):
    u = min(max(u, 0.0), 1.0)
    out = dict(b if u > 0.5 else a)
    for k in set(a) | set(b):
        x, y = a.get(k, POSE[k]), b.get(k, POSE[k])
        if k == "legs":
            x, y = x or STAND, y or STAND
            out[k] = tuple(tuple(i + (j - i) * u for i, j in zip((*f, 0.0)[:4], (*g, 0.0)[:4])) for f, g in zip(x, y))
        elif isinstance(x, tuple):
            out[k] = tuple(i + (j - i) * u for i, j in zip(x, y))
        elif not isinstance(x, str):
            out[k] = x + (y - x) * u
    return out


def soft(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


REST = dict(z=-0.01, legs=STAND, neck=46, head=(-22, 0, 0), tail=(235, 264, 272), lid=0.35, ears=0.2)
# struck on the nose: pressed together, then upright and dazed, then down
HIT = dict(x=0.02, z=-0.05, squash=1.0, arch=0.9, pitch=-4, neck=80, reach=0.17, head=(28, 0, 0), eye="x", lid=0.0, slant=0, ears=-0.9, mouth=0.9,
           legs=((0.42, 0.06, -20), (0.47, 0.02, -10), (-0.16, 0, 0), (-0.10, 0, 0)), tail=(120, 92, 70))
DAZED = dict(z=-0.02, neck=70, reach=0.26, head=(6, 0, 10), eye="x", lid=0.1, ears=0.8, mouth=0.5, tongue=0.3,
             legs=((0.40, 0, 0), (0.26, 0, 0), (-0.58, 0, 0), (-0.40, 0, 0)), tail=(190, 235, 262))
SWAY = dict(DAZED, neck=52, head=(-22, 0, -14), pitch=-4, mouth=0.6, tongue=0.5)
BUCKLE = dict(DAZED, z=-0.20, pitch=-10, neck=40, head=(-26, 0, 6), mouth=0.6, tongue=0.6,
              legs=((0.58, 0.03, -35, 0.06), (0.50, 0.03, -35, 0.06), (-0.66, 0, 20, 0.04), (-0.56, 0, 20, 0.04)), splay=0.25, tail=(170, 200, 240))
FLAT = dict(DAZED, z=-0.475, pitch=0, arch=-0.1, neck=-20, reach=0.27, head=(-11, 0, 20), mouth=0.7, tongue=1.0, ears=1.0,
            legs=((0.82, 0.075, -80, 0.20), (0.74, 0.075, -80, 0.16), (-1.02, 0.015, 80, 0.14), (-0.90, 0.015, 80, 0.10)), splay=1.0, tail=(160, 180, 176))
# proud and hurt: the nose goes up, the eyes shut
SNUB = dict(z=0.0, legs=STAND, neck=78, reach=0.28, head=(26, 0, 0), tail=(140, 100, 60), eye="shut", lid=1.0, slant=14, ears=0.9, mouth=0.0, blow=0.3)
GLARE = dict(REST, neck=50, head=(-18, 0, 0), lid=0.48, slant=-22, look=(0.5, 0.1), ears=0.6)


# at a gallop he sees who stands there: all four feet into the ground, back on his haunches
BRACE = dict(x=-0.05, z=-0.10, pitch=13, arch=0.35, neck=70, reach=0.25, head=(4, 0, 0), lid=0.05, slant=0, look=(0.2, 0.1), ears=-0.5, mouth=0.35, blow=0.8,
             legs=((0.50, 0, -28), (0.58, 0, -28), (-0.14, 0, -12), (-0.06, 0, -12)), tail=(112, 84, 66))
STOP = dict(x=0.03, z=-0.04, pitch=-5, arch=0.25, neck=50, reach=0.28, head=(-16, 0, 0), lid=0.0, slant=0, look=(0.3, 0.1), ears=-0.3, mouth=0.25,
            legs=((0.34, 0, 0), (0.41, 0, 0), (-0.40, 0.02, 20), (-0.32, 0, 10)), tail=(150, 176, 200))
# he knows her: head up, ears up, big eyes
KNOWS = dict(z=0.0, legs=STAND, neck=68, reach=0.285, head=(-6, 0, 0), lid=0.0, slant=0, look=(0.35, 0.15), ears=-0.7, mouth=0.2, tail=(150, 120, 92))
GOOD = dict(neck=56, reach=0.285, head=(-10, 0, 0), lid=0.16, slant=0, look=(0.3, 0.0), ears=-0.15, smile=1.0)
OFFER = dict(z=-0.015, pitch=-2, legs=STAND, neck=47, reach=0.30, head=(-6, 0, 0), eye="glad", slant=0, ears=0.25, smile=1.0, tail=(140, 108, 80))


def amble(t):
    """In good spirits: the head up, the tail swings."""
    s, c = math.sin(2 * math.pi * t), math.cos(2 * math.pi * t)
    return dict(walk(t, 0.0), **dict(GOOD, neck=56 - 2.5 * math.cos(4 * math.pi * t), head=(-10 + 2.5 * math.cos(4 * math.pi * t), 0, 0)), tail=(140 + 12 * s, 112 + 24 * c, 84 + 34 * c))


def move_list():
    """name -> (pictures per second, loops, [pose, ...])"""
    n = 10
    m = {"run": (20, True, [run(i / n) for i in range(n)])}
    keys = [(0, HIT), (2, HIT), (4, DAZED), (7, SWAY), (10, DAZED), (12, BUCKLE), (14, FLAT), (15, dict(FLAT, z=-0.452, neck=-10, head=(2, 0, 12))), (17, FLAT)]
    ko = []
    for i in range(18):
        j = max(k for k in range(len(keys)) if keys[k][0] <= i)
        if j + 1 < len(keys):
            u = (i - keys[j][0]) / (keys[j + 1][0] - keys[j][0])
            ko.append(mix(keys[j][1], keys[j + 1][1], u * u if 12 <= i < 14 else soft(u)))
        else:
            ko.append(keys[j][1])
    ko[1] = dict(HIT, squash=0.75, x=-0.02)
    m["ko"] = (14, False, ko)
    m["walk"] = (11, True, [walk(i / 10) for i in range(10)])
    m["halt"] = (11, False, [mix(walk(0.0), GLARE, soft(u)) for u in (0.35, 0.7, 1.0)])
    m["snub"] = (12, False, [mix(GLARE, SNUB, soft(u)) for u in (0.0, 0.25, 0.55, 0.85, 1.06, 1.0)])
    proud = {k: SNUB[k] for k in ("neck", "reach", "head", "eye", "lid", "slant", "ears", "tail", "blow")}
    m["strut"] = (11, True, [dict(walk(i / 10), **proud, pitch=1.5 * math.sin(2 * math.pi * i / 10)) for i in range(10)])
    turn = []
    for i in range(9):
        u = (i + 1) / 10
        q = dict(SNUB, yaw=180 * soft(u), head=(26 - 4 * u, 34 * math.sin(math.pi * u), 0))
        step = 0.06 * abs(math.sin(2 * math.pi * u))
        q["legs"] = tuple((x * (1 - 0.18 * math.sin(math.pi * u)), step if (k in (0, 3)) == (i % 4 < 2) else 0.0, 0.0) for k, (x, _z, _t) in enumerate(STAND))
        turn.append(q)
    m["turn"] = (12, False, turn)
    # for a friend
    m["brake"] = (16, False, [mix(run(0.55), BRACE, soft(u)) for u in (0.45, 0.9)] + [BRACE, dict(BRACE, pitch=15, z=-0.11, head=(8, 0, 0)), BRACE, mix(BRACE, STOP, 0.55), STOP, mix(STOP, KNOWS, 0.5)])
    wink = dict(KNOWS, lid=0.75)
    m["knows"] = (12, False, [KNOWS] * 4 + [wink, dict(KNOWS, lid=1.0, eye="shut"), wink, KNOWS, KNOWS] + [mix(KNOWS, dict(KNOWS, **GOOD), soft(u)) for u in (0.4, 0.8, 1.0)])
    about = []
    for i, q in enumerate(turn):
        u = (i + 1) / 10
        about.append(dict(legs=q["legs"], yaw=q["yaw"], tail=(150, 112, 84), **dict(GOOD, head=(-10 + 4 * math.sin(math.pi * u), 34 * math.sin(math.pi * u), 0))))
    m["about"] = (13, False, about)
    m["amble"] = (11, True, [amble(i / 10) for i in range(10)])
    m["offer"] = (10, False, [mix(amble(0.0), OFFER, soft(u)) for u in (0.3, 0.7, 1.0)])
    glad = []
    for i in range(8):
        s, c = math.sin(2 * math.pi * i / 8), math.cos(2 * math.pi * i / 8)
        glad.append(dict(OFFER, z=-0.012 + 0.008 * c, neck=53 + 2 * c, head=(-7 + 2 * s, 0, 8 * s), tail=(138 + 10 * s, 104 + 34 * s, 78 + 58 * s), ears=0.1 + 0.15 * c))
    m["glad"] = (12, True, glad)
    m["flower"] = (1, False, [None])
    return m


# ----------------------------------------------------------------- render ----
def materials(bpy):
    cache = {}

    def get(rough):
        if rough not in cache:
            m = bpy.data.materials.new("bull_%d" % int(rough * 100))
            m.use_nodes = True
            nt = m.node_tree
            bs = nt.nodes["Principled BSDF"]
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = "paint"
            nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
            bs.inputs["Roughness"].default_value = rough
            bs.inputs["Specular IOR Level"].default_value = 0.45
            cache[rough] = m
        return cache[rough]
    return get


def flat(bpy, cache={}):
    """The bare paint, without any light."""
    if not cache:
        m = bpy.data.materials.new("bull_flat")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        at, em, out = (nt.nodes.new("ShaderNode" + k) for k in ("Attribute", "Emission", "OutputMaterial"))
        at.attribute_name = "paint"
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        m.cycles.emission_sampling = "NONE"
        cache["m"] = m
    return cache["m"]


def toon(kk, stage, char, prefix, get):
    """Light and shadow in a few clear tones, as on the drawn fighters."""
    import bpy
    sc = stage.scene
    keep = [ob.data.materials[0] for ob in char["parts"]]
    for ob in char["parts"]:
        ob.data.materials[0] = flat(bpy)
    old = sc.cycles.samples, sc.cycles.use_denoising
    sc.cycles.samples, sc.cycles.use_denoising = 4, False
    sc.render.filepath = prefix + "_c.png"
    sc.render.use_border = True
    bpy.ops.render.render(write_still=True)
    sc.render.use_border = False
    sc.cycles.samples, sc.cycles.use_denoising = old
    for ob, mat in zip(char["parts"], keep):
        ob.data.materials[0] = mat
    b, c = kk._load(prefix + "_b.png"), kk._load(prefix + "_c.png")
    lin = lambda v: np.where(v <= 0.04045, v / 12.92, ((np.maximum(v, 0) + 0.055) / 1.055) ** 2.4)
    lit, paint = lin(b[..., :3]), lin(c[..., :3])
    s = lit.sum(axis=-1) / np.maximum(paint.sum(axis=-1), 0.02)
    step = lambda at, wide: np.clip((s - at) / wide + 0.5, 0.0, 1.0) ** 2 * (3 - 2 * np.clip((s - at) / wide + 0.5, 0.0, 1.0))
    tone = np.array([0.34, 0.33, 0.44])
    for at, wide, to in TONES:
        tone = tone + (np.array(to) - tone) * step(at, wide)[..., None]
    out = paint * tone
    shine = np.clip((s - 1.45) / 0.9, 0.0, 1.0)[..., None] * 0.10
    out = np.clip(out + shine * np.array([1.0, 0.86, 0.66]) * np.clip(paint.max(axis=-1, keepdims=True) * 9.0, 0.0, 1.0), 0.0, 1.0)
    b[..., :3] = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
    kk.save_png(b.astype(np.float64), prefix + "_b.png")
    os.remove(prefix + "_c.png")


# from which brightness on a tone begins, how soft its edge is, what it multiplies the paint by
TONES = ((0.42, 0.10, (0.62, 0.58, 0.64)), (0.74, 0.10, (1.06, 1.0, 0.94)), (1.16, 0.12, (1.50, 1.40, 1.26)))


def render(args):
    import bpy
    sys.path.insert(0, HERE)
    import kk_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ss = int(args.get("ss", 2))
    char = {"parts": []}
    stage = kk_render.Stage(char, ss, int(args.get("samples", 10)))
    stage.scene.render.use_persistent_data = False
    if "threads" in args:
        stage.scene.render.threads_mode, stage.scene.render.threads = "FIXED", int(args["threads"])
    get = materials(bpy)
    os.makedirs(BUILD, exist_ok=True)
    i0, n0 = (int(v) for v in args.get("shard", "0/1").split("/"))
    want = args["moves"].split(",") if "moves" in args else None
    only = [int(v) for v in args["frames"].split(",")] if "frames" in args else None
    todo = [(name, k, pose) for name, (_f, _l, poses) in move_list().items() for k, pose in enumerate(poses)
            if (want is None or name in want) and (only is None or k in only)]
    for name, k, pose in todo[i0::n0]:
        model, points = build(**pose) if pose is not None else flower()
        for ob in char["parts"]:
            me = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(me)
        char["parts"] = []
        for part, v, f, c, pid, rough in model.meshes:
            me = bpy.data.meshes.new(part)
            me.from_pydata(v.tolist(), [], [tuple(dict.fromkeys(q)) for q in f.tolist()])
            me.attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], axis=1).astype(np.float32).ravel())
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.materials.append(get(rough))
            ob = bpy.data.objects.new(part, me)
            ob["kk_ids"] = [pid]
            stage.scene.collection.objects.link(ob)
            char["parts"].append(ob)
        prefix = os.path.join(BUILD, "%s_%02d" % (name, k))
        stage.render(prefix)
        toon(kk_render, stage, char, prefix, get)
        kk_render.save_png(kk_render.postprocess(prefix, ss), prefix + ".png")
        for s in ("_a.png", "_b.png"):
            os.remove(prefix + s)
        ax, ay = stage.anchor()
        pts = {q: [round(stage.project(w)[0] - ax, 1), round(ay - stage.project(w)[1], 1)] for q, w in points.items()}
        json.dump({"points": pts, "anchor": [ax, ay]}, open(prefix + ".json", "w"))
        print(name, k, flush=True)


def points():
    """Writes the body points anew, without rendering."""
    import bpy
    sys.path.insert(0, HERE)
    import kk_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage = kk_render.Stage({"parts": []}, 1, 1)
    ax, ay = stage.anchor()
    for name, (_f, _l, poses) in move_list().items():
        for k, pose in enumerate(poses):
            at = (build(**pose) if pose is not None else flower())[1]
            path = os.path.join(BUILD, "%s_%02d.json" % (name, k))
            pts = {q: [round(stage.project(w)[0] - ax, 1), round(ay - stage.project(w)[1], 1)] for q, w in at.items()}
            json.dump({"points": pts, "anchor": [ax, ay]}, open(path, "w"))


def pack():
    """All pictures on one sheet, and what the game has to know about them."""
    from PIL import Image
    wide, gap = 4096, 2
    cuts, out = [], {"moves": {}, "frames": []}
    for name, (fps, loops, poses) in move_list().items():
        out["moves"][name] = {"fps": fps, "loop": loops, "first": len(cuts), "count": len(poses)}
        for k in range(len(poses)):
            path = os.path.join(BUILD, "%s_%02d" % (name, k))
            im = Image.open(path + ".png").convert("RGBA")
            info = json.load(open(path + ".json"))
            box = im.getchannel("A").point(lambda a: 255 * (a > 3)).getbbox()
            cuts.append((im.crop(box), box, info))
    spots, x, y, row = [None] * len(cuts), 0, 0, 0
    for i in sorted(range(len(cuts)), key=lambda i: -cuts[i][0].height):
        w, h = cuts[i][0].size
        if x + w > wide:
            x, y, row = 0, y + row + gap, 0
        spots[i] = (x, y)
        x, row = x + w + gap, max(row, h)
    sheet = Image.new("RGBA", (wide, y + row))
    for (im, box, info), at in zip(cuts, spots):
        sheet.paste(im, at)
        out["frames"].append({"at": [*at, *im.size], "corner": [round(box[0] - info["anchor"][0], 1), round(box[1] - info["anchor"][1], 1)], "points": info["points"]})
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, "bull.webp"), quality=93, method=6, exact=False)
    with open(os.path.join(OUT, "bull.json"), "w") as f:
        f.write('{\n"_comment": "Written by tools/blender/bull.py: moves = first picture, number, pictures a second; frames = place on the sheet (x, y, width, height), '
                'upper left corner seen from the ground point between the feet, and body points (x ahead of it, height above the ground), all in px.",\n"moves": '
                + json.dumps(out["moves"]) + ',\n"frames": [\n' + ",\n".join(json.dumps(q) for q in out["frames"]) + "\n]\n}\n")
    print("%d pictures, %d x %d" % (len(cuts), *sheet.size))


if __name__ == "__main__":
    opts = {}
    rest = sys.argv[2:]
    while rest:
        key = rest.pop(0).lstrip("-")
        opts[key] = rest.pop(0)
    {"render": lambda: render(opts), "points": points, "pack": pack}[sys.argv[1]]()
