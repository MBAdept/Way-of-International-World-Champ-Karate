"""Moves: key poses over time -> sampled frames (pose deltas + root motion)."""
import bisect
import copy

import numpy as np
from mathutils import Vector

from kk_model import BELT_END_LEN, SIDES, jv
from kk_pose import T, flatten, planted_z, resolve, root_matrix, solve, unflatten
from kk_util import Pchip

FPS = 20


class Move:
    """An animation made of timed key poses.

    feet   'world': feet are interpolated in stage space (planted feet stay put
                    while the root turns or travels)
           'local': feet are interpolated relative to the root (jumps, flips)
    air    (t_takeoff, t_land, height, distance): ballistic root motion that
           replaces root.x / root.z during the flight
    turn   the move ends in the mirrored stance (fighter faces the other way)
    floor  True: lift the root whenever a hand / foot would sink into the ground
           "stick": keep the lowest body point exactly on the ground
    anchors [(t_from, t_to, "feet"|"hands", t_ref, root_x_at_t_ref)]: while a
           contact phase lasts the contact points do not slide; root.x is
           blended in between (used by the handspring)
    strike {"limb": point name, "t": (from, to)} - the active hit window
           "whole": True - may only be shown with its whole wind-up (spin)
           "joins": True - starts in the end pose of the technique before
           "clear": time on the way back from which another technique can follow
    impact  time at which a falling body reaches the ground
    belt    "floor": the belt ends lie down on the ground instead of hanging through it
    next    name of the move that follows by itself (fall -> lying -> getting up)
    """

    def __init__(self, name, keys, fps=FPS, loop=False, feet="world", air=None, turn=False,
                 floor=False, strike=None, label=None, anchors=None, impact=None, belt=None, next=None):
        self.anchors = anchors
        self.impact, self.belt, self.next = impact, belt, next
        self.name, self.keys, self.fps, self.loop = name, keys, fps, loop
        self.feet, self.air, self.turn, self.floor = feet, air, turn, floor
        self.strike, self.label = strike, label or name
        self.duration = keys[-1][0]

    # -- ballistic flight ----------------------------------------------------
    def _air(self, t):
        t0, t1, h, dist = self.air
        s = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
        return dist * s, 4.0 * h * s * (1.0 - s)

    def times(self):
        n = int(round(self.duration * self.fps))
        if self.loop:
            return [i / self.fps for i in range(n)]
        # first and last key are the (mirrored) stance, which the idle shows anyway
        return [(i + 1) / self.fps for i in range(n - 1)]

    def sample(self, verbose=False):
        keys = []
        planted = [tuple(p["foot_" + s]["z"] is None for s in "LR") for _t, p in self.keys]
        kt = [t for t, _p in self.keys]
        for t, p in self.keys:
            q = resolve(p)
            if self.air:
                q["root"]["x"], q["root"]["z"] = self._air(t)
            if self.feet == "world":
                M = root_matrix(q["root"], travel=True)
                for s in "LR":
                    f = q["foot_" + s]
                    w = M @ Vector((f["x"], f["y"], f["z"]))
                    f["x"], f["y"], f["z"] = w.x, w.y, w.z
                    f["yaw"] += q["root"]["yaw"]
            keys.append((t, flatten(q)))
        sp = Pchip([k[0] for k in keys], np.array([k[1] for k in keys]), periodic=self.loop)
        def at(t):
            p = unflatten(sp(t))
            if self.air:
                p["root"]["x"], p["root"]["z"] = self._air(t)
            # a foot that stands on the ground at both neighbouring keys stays exactly on it
            i = max(0, min(len(kt) - 2, bisect.bisect_right(kt, t + 1e-9) - 1))
            for j, s in enumerate("LR"):
                if planted[i][j] and planted[i + 1][j]:
                    f = p["foot_" + s]
                    f["z"] = planted_z(f["pitch"])
            if self.feet == "world":
                Mi = root_matrix(p["root"], travel=True).inverted()
                for s in "LR":
                    f = p["foot_" + s]
                    l = Mi @ Vector((f["x"], f["y"], f["z"]))
                    f["x"], f["y"], f["z"] = l.x, l.y, l.z
                    f["yaw"] -= p["root"]["yaw"]
            warn = []
            D, info = solve(p, travel=False, warn=warn)
            return p, D, info, warn

        def contact_x(info, kind):
            names = ("ball_L", "ball_R") if kind == "feet" else ("fist_L", "fist_R")
            return sum(info[n].x for n in names) / 2.0

        times = self.times()
        raw = [at(t) for t in times]
        if self.anchors:
            xs = [None] * len(times)
            for t0, t1, kind, tref, xref in self.anchors:
                X = xref + contact_x(at(tref)[2], kind)
                for i, t in enumerate(times):
                    if t0 - 1e-6 <= t <= t1 + 1e-6:
                        xs[i] = X - contact_x(raw[i][2], kind)
            known = [i for i, x in enumerate(xs) if x is not None]
            for i in range(len(xs)):
                if xs[i] is None:
                    lo = max([k for k in known if k < i], default=None)
                    hi = min([k for k in known if k > i], default=None)
                    if lo is None or hi is None:
                        xs[i] = xs[hi if lo is None else lo]
                    else:
                        u = (times[i] - times[lo]) / (times[hi] - times[lo])
                        xs[i] = xs[lo] + (xs[hi] - xs[lo]) * u
            for i, x in enumerate(xs):
                raw[i][0]["root"]["x"] = x
        frames = []
        for t, (p, D, info, warn) in zip(times, raw):
            lo = lowest(info)
            if self.floor == "stick":
                p["root"]["z"] = -lo
            elif self.floor and lo + p["root"]["z"] < 0.0:
                p["root"]["z"] = -lo
            if verbose:
                msg = "  t=%.2f  travel=(%.2f, %.2f)  lowest=%.3f" % (t, p["root"]["x"], p["root"]["z"], lo + p["root"]["z"])
                if warn:
                    msg += "  !! " + "; ".join(warn)
                print(msg)
            laid = self.belt == "floor" and lay_belt(D, -p["root"]["z"])
            frames.append({"t": t, "pose": p, "D": D, "info": info, "belt": laid,
                           "travel": (p["root"]["x"], p["root"]["z"])})
        return frames


def lowest(info):
    """Lowest body point of a solved pose (root frame without travel)."""
    lo = 1e9
    for k, v in info.items():
        if k.startswith(("ball_", "heel_")):
            lo = min(lo, v.z - 0.02)
        elif k.startswith("ankle_"):
            lo = min(lo, v.z - 0.07)
        elif k.startswith("fist_"):
            lo = min(lo, v.z - 0.045)
        elif k.startswith("knee_"):
            lo = min(lo, v.z - 0.085)
        elif k == "head":
            lo = min(lo, v.z - 0.12)
    return lo


def lay_belt(D, floor=0.0, clear=0.012):
    """Turn belt ends that would reach below the ground so that they lie on it,
    pointing towards the feet.  Returns True if anything was changed."""
    changed = False
    for sname, side in SIDES:
        key = "belt_end." + sname
        head = jv("knot") + Vector((0.0, 0.012 * side, -0.01))
        rest = Vector((0.10, 0.36 * side, -1.0)).normalized()
        h = D[key] @ head
        d = D[key].to_3x3() @ rest
        dz = (floor + clear - h.z) / BELT_END_LEN
        if d.z >= dz:
            continue
        flat = D["hips"].to_3x3() @ rest
        flat.z = 0.0
        want = flat.normalized() * max(0.0, 1.0 - dz * dz) ** 0.5
        want.z = dz
        q = d.rotation_difference(want.normalized()).to_matrix().to_4x4()
        D[key] = T(h) @ q @ T(-h) @ D[key]
        changed = True
    return changed


def K(t, pose):
    return (t, copy.deepcopy(pose))
