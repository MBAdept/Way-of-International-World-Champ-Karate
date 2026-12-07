"""Pose library and move (animation) definitions.

All numbers are metres / degrees in the fighter's root frame (see kk_pose).
The fighter looks to the right (+X); the camera sees his right side.

Style: classic "stiff" karate.  The fighter stands upright in a wide stance
with straight legs, every technique goes through one or two short transition
poses (chamber) into a fully locked hit pose that is held, and returns the
same way.  Striking arms and legs are straight, the torso stays rigid.
"""
import math

from mathutils import Euler, Matrix, Vector

from kk_anim import K, Move
from kk_model import FOREARM, SHIN, SIDES, THIGH, UPPER_ARM, jv
from kk_pose import P, mirror, planted_z, resolve, root_matrix, solve

# ---------------------------------------------------------------------------
# Fighting stance: wide, both legs straight, torso upright and turned towards
# the camera, lead (left) forearm raised, rear fist in front of the belt.
# ---------------------------------------------------------------------------
STANCE = P(
    hips=dict(x=0.0, y=0.0, z=0.885, yaw=-35.0, pitch=0.0, roll=0.0),
    chest=dict(yaw=-45.0, pitch=2.0, roll=0.0),
    head=dict(yaw=-12.0, pitch=2.0, roll=0.0),
    hand_L=dict(x=0.42, y=0.04, z=1.38, pole=(-0.3, 0.5, -1.0), twist=0.0),
    hand_R=dict(x=0.18, y=-0.12, z=1.03, pole=(-0.8, -0.5, -0.6), twist=0.0),
    foot_L=dict(x=0.42, y=0.09, yaw=-5.0, pole=(1.0, 0.05, 0.0)),
    foot_R=dict(x=-0.42, y=-0.13, yaw=-48.0, pole=(0.62, -0.78, 0.0)),
)
S = STANCE
FRONT_X = 0.42          # stance feet in stage space
REAR_X = -0.42


def world_feet(p, L=None, R=None):
    """Place feet given in stage space (x, y, yaw, pitch[, z]) into pose `p`."""
    Mi = root_matrix(p["root"], travel=False).inverted()
    for s, w in (("L", L), ("R", R)):
        if w is None:
            continue
        f = p["foot_" + s]
        pitch = w.get("pitch", 0.0)
        z = w.get("z")
        l = Mi @ Vector((w["x"], w["y"], planted_z(pitch) if z is None else z))
        f["x"], f["y"] = l.x, l.y
        f["z"] = None if z is None else l.z
        f["yaw"] = w.get("yaw", 0.0) - p["root"]["yaw"]
        f["pitch"] = pitch
        f["roll"] = w.get("roll", 0.0)
        f["toe"] = w.get("toe")
        if "pole" in w:
            f["pole"] = w["pole"]
    return p


# ---------------------------------------------------------------------------
# Locked limbs.  The target of a locked arm or leg is placed *beyond* reach,
# which straightens the elbow / knee - and because the path between two such
# targets also stays out of reach, the limb remains straight while it swings
# from one key pose to the next.  With over < 1 the same helpers give a bent
# limb that points in a given direction (chamber poses).
# ---------------------------------------------------------------------------
_SIGN = dict(SIDES)
LEG = THIGH + SHIN
ARM = UPPER_ARM + FOREARM


def _joint(p, name, side):
    """Shoulder ("shoulder") or hip joint ("hipj") of pose `p` in the root frame."""
    D, _info = solve(resolve(p))
    bone = "chest" if name == "shoulder" else "hips"
    return D["root"].inverted() @ (D[bone] @ jv(name, _SIGN[side]))


def _dir(elev, azim):
    e, a = math.radians(elev), math.radians(azim)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))


def _set(d, vals):
    for k, v in vals.items():
        if k not in d:
            raise KeyError(k)
        d[k] = v


def leg_to(p, side, elev, azim=0.0, flex=None, over=1.5, **foot):
    """Aim a leg from the hip joint.  elev: degrees above the horizon, azim:
    degrees towards the fighter's left (0 = forward), over: distance of the
    ankle target in leg lengths (>= 1 locks the knee), flex: how far the foot
    is pointed (0 = sole at a right angle to the shin)."""
    t = _joint(p, "hipj", side) + _dir(elev, azim) * LEG * over
    f = p["foot_" + side]
    f["x"], f["y"], f["z"] = t.x, t.y, t.z
    if flex is not None:
        f["pitch"] = flex - (elev + 90.0)
    _set(f, foot)
    return p


def arm_to(p, side, elev, azim=0.0, over=1.4, **hand):
    """Aim an arm from the shoulder (angles as for leg_to, over >= 1 locks the elbow)."""
    t = _joint(p, "shoulder", side) + _dir(elev, azim) * ARM * over
    h = p["hand_" + side]
    h["x"], h["y"], h["z"] = t.x, t.y, t.z
    _set(h, hand)
    return p


def arm_at(p, side, dx, dy, dz, **hand):
    """Wrist at an offset from the shoulder (root frame axes) - for bent arms."""
    t = _joint(p, "shoulder", side)
    h = p["hand_" + side]
    h["x"], h["y"], h["z"] = t.x + dx, t.y + dy, t.z + dz
    _set(h, hand)
    return p


def guard(p, lift=0.0):
    """The stance guard, carried along with wherever the shoulders are now."""
    arm_at(p, "L", 0.29, -0.09, 0.02 + lift, pole=(-0.3, 0.5, -1.0), twist=0.0)
    arm_at(p, "R", 0.31, 0.01, -0.33 + lift, pole=(-0.8, -0.5, -0.6), twist=0.0)
    return p


def fists_in(p):
    """Both fists pulled in to the body: rear fist at the hip, lead fist at the chest."""
    arm_at(p, "L", 0.22, -0.10, -0.16, pole=(-0.3, 0.6, -1.0), twist=0.0)
    arm_at(p, "R", 0.12, -0.02, -0.36, pole=(-1.0, -0.4, -0.2), twist=0.0)
    return p


MOVES = []


def move(*a, **kw):
    m = Move(*a, **kw)
    MOVES.append(m)
    return m


# ---------------------------------------------------------------------------
# idle + walking (stiff step-together-step, the legs stay straight)
# ---------------------------------------------------------------------------
_breath = P(S, chest=dict(pitch=3.4), head=dict(pitch=2.8),
            hand_L=dict(z=1.37, x=0.415), hand_R=dict(z=1.022))
move("idle", [K(0.0, S), K(0.8, _breath), K(1.6, S)], fps=10, loop=True, label="Grundstellung")

STRIDE = 0.48


def _step(root_x, hips_z, lx, rx, lift=None):
    """Walk key: feet given in stage space relative to the start of the cycle."""
    p = P(S, root=dict(x=root_x), hips=dict(z=hips_z),
          foot_L=dict(x=lx - root_x), foot_R=dict(x=rx - root_x))
    if lift == "L":
        _set(p["foot_L"], dict(z=0.125, pitch=-10.0))
    elif lift == "R":
        _set(p["foot_R"], dict(z=0.13, pitch=14.0))
    return guard(p)


_close = FRONT_X - 0.36          # where the rear foot lands next to the front foot
move("walk_forward",
     [K(0.0, S),
      K(0.1, _step(0.12, 0.93, FRONT_X, (REAR_X + _close) / 2.0, "R")),
      K(0.2, _step(0.24, 0.958, FRONT_X, _close)),
      K(0.3, _step(0.36, 0.93, FRONT_X + STRIDE / 2.0, _close, "L")),
      K(0.4, P(S, root=dict(x=STRIDE)))],
     loop=True, label="Vorwärts")

_open = REAR_X + 0.36            # where the front foot lands next to the rear foot
move("walk_backward",
     [K(0.0, S),
      K(0.1, _step(-0.12, 0.93, (FRONT_X + _open) / 2.0, REAR_X, "L")),
      K(0.2, _step(-0.24, 0.958, _open, REAR_X)),
      K(0.3, _step(-0.36, 0.93, _open, REAR_X - STRIDE / 2.0, "R")),
      K(0.4, P(S, root=dict(x=-STRIDE)))],
     loop=True, label="Rückwärts")

# ---------------------------------------------------------------------------
# punches
# ---------------------------------------------------------------------------
# short, upright transition pose: the rear foot closes in, both fists at the body
PRE = fists_in(P(S, hips=dict(x=0.14, z=0.935, yaw=-20.0), chest=dict(yaw=-20.0, pitch=0.0), head=dict(yaw=-8.0),
                 foot_R=dict(x=-0.14, yaw=-35.0)))


def _punch(elev, over, hips_x=0.03):
    """Straight punch out of the stance: the legs stay where they are, the
    torso stays upright, the lead arm locks out, the rear fist goes to the hip."""
    p = P(S, hips=dict(x=hips_x, z=0.868, yaw=-27.0, pitch=2.0), chest=dict(yaw=-34.0, pitch=4.0),
          head=dict(yaw=-8.0, pitch=2.0),
          hand_L=dict(pole=(0.0, 0.4, -1.0), twist=90.0))
    arm_to(p, "L", elev=elev, azim=-9.0, over=over)
    arm_at(p, "R", -0.02, -0.06, -0.34, pole=(-1.0, -0.4, -0.2))        # fist at the hip, elbow back
    return p


PUNCH_HEAD = _punch(25.0, 1.4)
PUNCH_HEAD2 = _punch(25.0, 1.04, hips_x=0.025)
move("punch_head", [K(0.0, S), K(0.10, PRE), K(0.20, PUNCH_HEAD), K(0.35, PUNCH_HEAD2), K(0.45, PRE), K(0.55, S)],
     strike=dict(limb="fist_L", t=(0.20, 0.35)), label="Fauststoß zum Kopf")

# kneeling punch: rear knee on the ground, torso upright, arm locked at stomach height
KNEEL = fists_in(P(S, hips=dict(x=0.03, z=0.57, yaw=-14.0, pitch=0.0), chest=dict(yaw=-12.0, pitch=4.0),
                   head=dict(yaw=-6.0, pitch=0.0),
                   foot_L=dict(x=0.36, y=0.11, yaw=0.0, pole=(1.0, 0.1, 0.3)),
                   foot_R=dict(x=-0.45, y=-0.14, pitch=62.0, yaw=-10.0, pole=(0.55, -0.1, -1.0))))


def _kneel_punch(over, hips_z=0.55):
    p = P(KNEEL, hips=dict(x=0.05, z=hips_z, yaw=-20.0), chest=dict(yaw=-30.0, pitch=5.0),
          hand_L=dict(pole=(0.0, 0.4, -1.0), twist=90.0))
    arm_to(p, "L", elev=1.0, azim=-9.0, over=over)
    arm_at(p, "R", -0.02, -0.06, -0.34, pole=(-1.0, -0.4, -0.2))
    return p


KNEEL_PUNCH = _kneel_punch(1.4)
KNEEL_PUNCH2 = _kneel_punch(1.04, hips_z=0.547)
move("kneel_punch",
     [K(0.0, S), K(0.10, KNEEL), K(0.20, KNEEL_PUNCH), K(0.35, KNEEL_PUNCH2), K(0.45, KNEEL), K(0.60, S)],
     strike=dict(limb="fist_L", t=(0.20, 0.35)), label="Kniestand + Fauststoß zum Bauch")

# ---------------------------------------------------------------------------
# kicks: side kicks with the front (left) leg.  The rear foot closes in under
# the body and becomes the standing leg, the pelvis opens towards the camera,
# the knee comes up, the leg locks out - and the whole torso tips far back,
# away from the opponent.
# ---------------------------------------------------------------------------
def tilt(yaw, lean):
    """Angles of a body part that is turned by `yaw` and then tipped back as a
    whole by `lean` degrees in the picture plane (away from the opponent)."""
    m = Matrix.Rotation(math.radians(-lean), 3, "Y") @ Matrix.Rotation(math.radians(yaw), 3, "Z")
    e = m.to_euler("XYZ")
    return dict(yaw=math.degrees(e.z), pitch=math.degrees(e.y), roll=math.degrees(e.x))


def _tilted(lean, dx, dy, dz):
    return Matrix.Rotation(math.radians(-lean), 3, "Y") @ Vector((dx, dy, dz))


def stand_on(p, side, slack=0.003):
    """Shift the pelvis so that the hip joint is right above the ankle of the
    standing leg and that leg is straight."""
    f = resolve(p)["foot_" + side]
    j = _joint(p, "hipj", side)
    h = p["hips"]
    h["x"] += f["x"] - j.x
    h["y"] += f["y"] - j.y
    h["z"] += f["z"] + LEG - slack - j.z
    return p


BODY_YAW = -84.0        # pelvis and chest opened to the camera
STAND_YAW = -12.0       # standing foot: toes towards the opponent, seen from the side


def _side_on(lean, hip_part=0.9, head_part=0.9, head_yaw=-22.0, stand_yaw=None):
    """Standing on the right leg under the middle of the stance, body opened to
    the camera and tipped back by `lean` degrees (the pelvis takes `hip_part`
    of it, the head `head_part`).  The standing foot points at the opponent
    unless `stand_yaw` turns it."""
    p = P(S, hips=dict(x=0.0, y=0.0, **tilt(BODY_YAW, lean * hip_part)), chest=tilt(BODY_YAW, lean),
          head=tilt(head_yaw, lean * head_part),
          foot_R=dict(x=0.0, y=0.0, yaw=STAND_YAW, pitch=0.0, pole=(1.0, -0.4, 0.0)))
    if stand_yaw is not None:           # standing foot pivoted, the knee follows the toes
        y = math.radians(stand_yaw)
        p["foot_R"].update(yaw=stand_yaw, pole=(math.cos(y), math.sin(y), 0.0))
    return stand_on(p, "R")


def _cross_guard(p, lean=0.0):
    """Forearms crossed in front of the opened body."""
    arm_at(p, "L", *_tilted(lean, 0.12, -0.21, -0.34), pole=(0.5, 0.0, -1.0), twist=0.0)
    arm_at(p, "R", *_tilted(lean, 0.20, -0.25, -0.25), pole=(-0.6, 0.0, -1.0), twist=0.0)
    return p


# knee up towards the opponent, foot hanging below it, body upright
CHAMBER = _cross_guard(leg_to(_side_on(0.0), "L", elev=-54.0, over=0.61,
                              pitch=28.0, yaw=-15.0, toe=0.0, pole=(1.0, -0.1, 0.8)))


_KICK_T = (0.10, 0.15, 0.25, 0.40, 0.50, 0.55, 0.70)


def _kick_keys(half, kick, kick2, turned=None):
    poses = (CHAMBER, half, kick, kick2, half, CHAMBER, S)
    if turned is not None:
        poses = [turned(q) for q in poses]
    return [K(t, q) for t, q in zip(_KICK_T, poses)]


# front and high kick: push kicks with the full sole.  The bend sits in the
# waist (the pelvis tilts less than the chest), the head stays upright and
# watches the opponent, the rear arm hangs down behind the body.  The standing
# foot pivots on the ground until its toes point at the camera (grip).
SOLE_FOOT = dict(yaw=0.0, roll=0.0, toe=0.0, pole=(0.0, -0.45, 1.0))


def _push_body(lean, arm_elev, hip_part=0.7, head_part=0.3, head_yaw=-55.0, fist=(0.10, -0.06, -0.40),
               elbow=(-0.7, -0.5, 0.0), stand_yaw=-85.0):
    p = _side_on(lean, hip_part=hip_part, head_part=head_part, head_yaw=head_yaw, stand_yaw=stand_yaw)
    arm_to(p, "L", elev=arm_elev, azim=-4.0, pole=(0.0, -0.3, -1.0), twist=0.0)
    arm_at(p, "R", *fist, pole=elbow, twist=0.0)          # rear fist down at the belt
    return p


def _roll_leg(p, side, elev, deg, azim=0.0):
    """Turn foot and knee together by `deg` degrees about the axis hip joint ->
    ankle, positive = toes towards the camera (the whole leg rotates in the
    hip, so the ankle does not twist)."""
    if not deg:
        return p
    f = p["foot_" + side]
    r = Matrix.Rotation(math.radians(deg), 3, _dir(elev, azim))
    old = Euler((math.radians(f["roll"]), math.radians(f["pitch"]), math.radians(f["yaw"])), "XYZ")
    e = (r @ old.to_matrix()).to_euler("XYZ")
    # the same orientation has two Euler forms; take the one with the smaller
    # angles so that the key poses interpolate without the foot flipping over
    a = (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))
    b = (a[0] + 180.0, 180.0 - a[1], a[2] + 180.0)
    a, b = [tuple((v + 180.0) % 360.0 - 180.0 for v in c) for c in (a, b)]
    f["roll"], f["pitch"], f["yaw"] = min((a, b), key=lambda c: sum(abs(v) for v in c))
    f["pole"] = tuple(r @ Vector(f["pole"]))
    return p


def _push_half(elev, lean, arm_elev, over=0.92, turn=0.0, stand_yaw=-50.0, **body):
    p = _push_body(lean, arm_elev, stand_yaw=stand_yaw, **body)
    leg_to(p, "L", elev=elev, over=over, flex=12.0, yaw=0.0, roll=0.0, toe=0.0, pole=(0.25, -0.1, 1.0))
    return _roll_leg(p, "L", elev, turn)


def _push_kick(elev, lean, arm_elev, turn=0.0, **body):
    """Hit pose: leg locked, toes pulled up so the whole sole meets the target,
    the foot turned by `turn` degrees towards the camera (side kick foot)."""
    p = leg_to(_push_body(lean, arm_elev, **body), "L", elev=elev, flex=0.0, **SOLE_FOOT)
    return _roll_leg(p, "L", elev, turn)


FK_HALF = _push_half(-22.0, 48.0, 16.0, turn=40.0)
FK_KICK = _push_kick(8.0, 80.0, 18.0, turn=90.0)
FK_KICK2 = _push_kick(7.0, 81.0, 18.0, turn=90.0)
move("front_kick", [K(0.0, S)] + _kick_keys(FK_HALF, FK_KICK, FK_KICK2),
     strike=dict(limb="ball_L", t=(0.25, 0.40)), label="Fußstoß vorwärts")

_HK_BODY = dict(hip_part=0.72, fist=(0.04, -0.06, -0.47))     # rear arm hangs almost straight
HK_HALF = _push_half(10.0, 62.0, 24.0, over=0.875, turn=35.0, **_HK_BODY)
HK_KICK = _push_kick(41.0, 94.0, 30.0, turn=75.0, **_HK_BODY)
HK_KICK2 = _push_kick(40.0, 95.0, 30.0, turn=75.0, **_HK_BODY)
move("high_kick", [K(0.0, S)] + _kick_keys(HK_HALF, HK_KICK, HK_KICK2),
     strike=dict(limb="ball_L", t=(0.25, 0.40)), label="Hoher Fußstoß")


def _low_kick(elev, lean):
    """Low push kick like the front kick (full sole, kicking and standing foot
    turned to the camera, head upright), forearms crossed in front."""
    p = _side_on(lean, hip_part=0.7, head_part=0.3, head_yaw=-55.0, stand_yaw=-85.0)
    leg_to(p, "L", elev=elev, flex=0.0, **SOLE_FOOT)
    _roll_leg(p, "L", elev, 90.0)
    return _cross_guard(p, lean)


LK_KICK = _low_kick(-24.0, 37.0)
LK_KICK2 = _low_kick(-25.0, 38.0)
move("low_kick", [K(0.0, S), K(0.10, CHAMBER), K(0.20, LK_KICK), K(0.35, LK_KICK2), K(0.45, CHAMBER), K(0.60, S)],
     strike=dict(limb="ball_L", t=(0.20, 0.35)), label="Tiefer Fußstoß")

# ---------------------------------------------------------------------------
# leg sweep: deep squat on the left leg, the locked right leg skims over the
# floor from the side to the front
# ---------------------------------------------------------------------------
SQUAT = P(S, hips=dict(x=0.16, y=0.02, z=0.42, yaw=-30.0, pitch=4.0), chest=dict(yaw=-36.0, pitch=16.0),
          head=dict(yaw=-12.0, pitch=0.0),
          foot_L=dict(x=0.40, y=0.10, pitch=34.0, pole=(1.0, 0.3, 0.4)),
          foot_R=dict(x=-0.20, y=-0.20, pitch=40.0, yaw=-40.0, pole=(0.8, -0.6, 0.2)),
          hand_L=dict(x=0.44, y=0.14, z=0.80), hand_R=dict(x=0.22, y=-0.26, z=0.62))


def _sweep(azim, hips_yaw, chest_yaw, foot_yaw, hand_rx):
    p = P(SQUAT, hips=dict(x=0.15, z=0.315, yaw=hips_yaw, pitch=20.0), chest=dict(yaw=chest_yaw, pitch=44.0),
          head=dict(yaw=-10.0, pitch=4.0),
          foot_L=dict(pitch=44.0),
          foot_R=dict(pitch=-16.0, yaw=foot_yaw, pole=(0.2, -0.4, 1.0)))
    arm_at(p, "L", 0.24, -0.06, -0.22, pole=(-0.4, 0.6, -1.0))
    arm_at(p, "R", 0.20 + hand_rx, -0.04, -0.30, pole=(-0.6, -0.8, -0.6))
    return leg_to(p, "R", elev=-11.3, azim=azim)


SW_ARC = [_sweep(-86.0, -38.0, -40.0, -80.0, 0.10), _sweep(-58.0, -30.0, -33.0, -56.0, 0.07),
          _sweep(-30.0, -20.0, -25.0, -30.0, 0.04), _sweep(-3.0, -10.0, -16.0, -8.0, 0.0),
          _sweep(6.0, -4.0, -12.0, 4.0, -0.02)]
SW_RET = P(SQUAT, hips=dict(x=0.15, z=0.44), foot_R=dict(x=0.34, y=-0.16, z=0.20, pitch=5.0, yaw=-30.0, pole=(0.6, -0.5, 0.6)))
move("leg_sweep",
     [K(0.0, S), K(0.10, SQUAT), K(0.15, SW_ARC[0]), K(0.185, SW_ARC[1]), K(0.22, SW_ARC[2]), K(0.25, SW_ARC[3]),
      K(0.40, SW_ARC[4]), K(0.47, SW_RET), K(0.55, SQUAT), K(0.70, S)],
     strike=dict(limb="ball_R", t=(0.20, 0.40)), label="Fußfeger")

# ---------------------------------------------------------------------------
# turning moves: one frontal pose, then the technique in the new direction.
# They end in the mirrored stance (the game flips the facing).
# ---------------------------------------------------------------------------
def _frontal():
    p = P(S, root=dict(yaw=-90.0), hips=dict(yaw=0.0, z=0.885, x=0.0), chest=dict(yaw=0.0, pitch=2.0),
          head=dict(yaw=-38.0, pitch=2.0),
          hand_L=dict(x=0.24, y=0.20, z=1.10, pole=(-0.3, 1.0, -0.5)),
          hand_R=dict(x=0.24, y=-0.20, z=1.10, pole=(-0.3, -1.0, -0.5)))
    p["foot_L"]["pole"] = (1.0, 0.45, 0.0)
    p["foot_R"]["pole"] = (1.0, -0.45, 0.0)
    return world_feet(p, L=dict(x=FRONT_X, y=-0.02, yaw=-68.0), R=dict(x=REAR_X, y=-0.02, yaw=-112.0))


FRONTAL = _frontal()
move("turn_punch_head",
     [K(0.0, S), K(0.10, FRONTAL), K(0.22, mirror(PUNCH_HEAD)), K(0.37, mirror(PUNCH_HEAD2)), K(0.47, mirror(PRE)),
      K(0.57, mirror(S))],
     turn=True, strike=dict(limb="fist_R", t=(0.22, 0.37)), label="Drehung + Fauststoß zum Kopf")
move("turn_punch_body",
     [K(0.0, S), K(0.10, FRONTAL), K(0.20, mirror(KNEEL)), K(0.30, mirror(KNEEL_PUNCH)), K(0.45, mirror(KNEEL_PUNCH2)),
      K(0.55, mirror(KNEEL)), K(0.70, mirror(S))],
     turn=True, strike=dict(limb="fist_R", t=(0.30, 0.45)), label="Drehung + Fauststoß zum Bauch")
# The turning high kick gains ground: after the turn the new rear foot slides up
# to where the new front foot stood and becomes the standing leg, the front leg
# kicks and lands forward - the fighter ends one stance width (0.84 m) further
# on in the new direction.
def _shifted(pose, x):
    return P(pose, root=dict(x=x))


def _landed(x, settle=0.04):
    """Turned stance at root x + settle, the feet already on their final spots
    (the body settles the last few centimetres after the foot has landed)."""
    p = _shifted(mirror(S), x + settle)
    for side in "LR":
        p["foot_" + side]["x"] += settle
    return p


_TK = -FRONT_X          # root during the kick: standing foot on the old rear foot's spot
move("turn_high_kick",
     [K(0.0, S), K(0.10, FRONTAL), K(0.20, _shifted(mirror(CHAMBER), _TK)), K(0.25, _shifted(mirror(HK_HALF), _TK)),
      K(0.35, _shifted(mirror(HK_KICK), _TK)), K(0.50, _shifted(mirror(HK_KICK2), _TK)),
      K(0.60, _shifted(mirror(HK_HALF), _TK)), K(0.65, _shifted(mirror(CHAMBER), _TK)),
      K(0.80, _landed(2.0 * _TK)), K(0.85, _shifted(mirror(S), 2.0 * _TK))],
     turn=True, strike=dict(limb="ball_R", t=(0.35, 0.50)), label="Drehung + hoher Fußstoß")

# spinning side kick: a full turn on the standing foot.  The fighter turns his
# back, lifts the knee, stretches the leg out away from the opponent and swings
# it round - locked - into the side kick, the torso laid out almost flat.
def _spun(pose, root_yaw):
    return P(pose, root=dict(yaw=root_yaw))


_sk_a = world_feet(
    fists_in(P(S, root=dict(yaw=-110.0), hips=dict(x=0.0, y=0.0, z=0.925, yaw=-25.0, pitch=0.0),
               chest=dict(yaw=-30.0, pitch=2.0), head=dict(yaw=-72.0, pitch=2.0))),
    L=dict(x=0.26, y=0.10, yaw=-125.0, pitch=32.0, pole=(1.0, 0.3, 0.0)),
    R=dict(x=0.0, y=0.0, yaw=-150.0, pole=(0.9, -0.4, 0.0)))
# The leg sweeps round clockwise (seen from above), so it arrives from the far
# side and hits the right half of the opponent's face with the top of the foot:
# foot stretched along the leg, the leg turned in the hip so that the instep
# leads - towards the camera in the fighter's own frame, all the way round.
INSTEP_FOOT = dict(yaw=0.0, roll=0.0, toe=-10.0, pole=(0.0, -0.45, 1.0))


def _instep_kick(elev, lean, arm_elev, turn=90.0, **body):
    p = leg_to(_push_body(lean, arm_elev, **body), "L", elev=elev, flex=75.0, **INSTEP_FOOT)
    return _roll_leg(p, "L", elev, turn)


def _instep_half(elev, lean, arm_elev, turn=45.0, stand_yaw=-50.0, over=0.92, **body):
    p = _push_body(lean, arm_elev, stand_yaw=stand_yaw, **body)
    leg_to(p, "L", elev=elev, over=over, flex=50.0, yaw=0.0, roll=0.0, toe=-6.0, pole=(0.25, -0.1, 1.0))
    return _roll_leg(p, "L", elev, turn)


SK_OUT = _instep_kick(0.0, 66.0, 4.0)       # leg out, still pointing away from the opponent
SK_ROUND = _instep_kick(10.0, 78.0, 12.0)   # half way round
SK_KICK = _instep_kick(22.0, 88.0, 21.0)
SK_KICK2 = _instep_kick(21.0, 89.0, 21.0)
SK_HALF = _instep_half(-8.0, 56.0, 20.0)
move("spin_side_kick",
     [K(0.0, S), K(0.10, _sk_a), K(0.20, _spun(CHAMBER, -180.0)), K(0.30, _spun(SK_OUT, -180.0)),
      K(0.38, _spun(SK_ROUND, -270.0)), K(0.45, _spun(SK_KICK, -360.0)), K(0.60, _spun(SK_KICK2, -360.0)),
      K(0.70, _spun(SK_HALF, -360.0)), K(0.75, _spun(CHAMBER, -360.0)), K(0.90, _spun(S, -360.0))],
     strike=dict(limb="ball_L", t=(0.45, 0.60)), label="Gedrehter Seitstoß zum Kopf")

# ---------------------------------------------------------------------------
# headbutt: a close-range technique.  Body and feet stay in the stance, the
# head draws back (chin up) and snaps forward from the neck; both fists are
# pulled in so the raised lead hand does not stand in front of the face.
# ---------------------------------------------------------------------------
def _headbutt(nod):
    return fists_in(P(S, head=dict(yaw=-4.0, pitch=nod)))


HB_PREP = _headbutt(-14.0)
HB_HIT = _headbutt(34.0)
HB_HIT2 = _headbutt(33.0)
move("headbutt", [K(0.0, S), K(0.10, HB_PREP), K(0.20, HB_HIT), K(0.35, HB_HIT2), K(0.45, HB_PREP), K(0.55, S)],
     strike=dict(limb="head", t=(0.20, 0.35)), label="Kopfstoß")

# ---------------------------------------------------------------------------
# jumps (feet are interpolated relative to the root, flight is ballistic):
# compact crouch, tight tuck in the air, compact landing
# ---------------------------------------------------------------------------
CROUCH = P(S, hips=dict(z=0.64, pitch=10.0, yaw=-28.0), chest=dict(pitch=22.0, yaw=-34.0), head=dict(pitch=6.0),
           hand_L=dict(x=0.26, y=0.20, z=0.68, pole=(-1.0, 0.4, 0.2)), hand_R=dict(x=0.16, y=-0.24, z=0.64, pole=(-1.0, -0.4, 0.2)),
           foot_L=dict(x=0.20), foot_R=dict(x=-0.20, yaw=-30.0, pitch=8.0))
TAKEOFF = P(S, hips=dict(z=0.97, pitch=0.0, yaw=-25.0), chest=dict(pitch=4.0, yaw=-30.0), head=dict(pitch=0.0),
            hand_L=dict(x=0.34, y=0.14, z=1.26, pole=(-0.5, 0.6, -0.6)), hand_R=dict(x=0.24, y=-0.22, z=1.16, pole=(-0.5, -0.6, -0.6)),
            foot_L=dict(x=0.16, y=0.10, pitch=48.0), foot_R=dict(x=-0.16, y=-0.13, pitch=48.0, yaw=-30.0))
LAND = P(CROUCH, hips=dict(z=0.68, pitch=8.0), chest=dict(pitch=20.0), head=dict(pitch=2.0),
         hand_L=dict(x=0.36, y=0.14, z=0.92), hand_R=dict(x=0.22, y=-0.22, z=0.80))

# knees pulled up in front, heels under the seat, fists in front of the chest
J_TUCK = P(S, hips=dict(z=0.98, pitch=-2.0, yaw=-25.0), chest=dict(pitch=10.0, yaw=-30.0), head=dict(pitch=4.0),
           foot_L=dict(x=0.15, y=0.10, z=0.60, pitch=35.0, yaw=0.0, pole=(1.0, 0.15, 0.5)),
           foot_R=dict(x=0.11, y=-0.12, z=0.57, pitch=38.0, yaw=-10.0, pole=(1.0, -0.2, 0.5)),
           hand_L=dict(x=0.38, y=0.10, z=1.30), hand_R=dict(x=0.26, y=-0.20, z=1.16))
J_TUCK2 = P(J_TUCK, foot_L=dict(z=0.58), foot_R=dict(z=0.55), chest=dict(pitch=12.0))
J_DOWN = P(S, hips=dict(z=0.95, yaw=-28.0), chest=dict(pitch=10.0, yaw=-34.0),
           foot_L=dict(x=0.18, pitch=30.0), foot_R=dict(x=-0.18, pitch=30.0, yaw=-30.0),
           hand_L=dict(x=0.38, y=0.12, z=1.22), hand_R=dict(x=0.22, y=-0.22, z=1.06))
move("jump",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, TAKEOFF), K(0.30, J_TUCK), K(0.50, J_TUCK2), K(0.65, J_DOWN), K(0.72, LAND),
      K(0.85, S)],
     feet="local", air=(0.15, 0.65, 0.75, 0.15), label="Sprung")


def _fly(elev, lean, hip_tilt):
    """Flying side kick: torso upright and opened to the camera, front leg
    locked towards the opponent, the other leg folded under the body, lead arm
    stretched out above the kicking leg, rear fist at the chest."""
    p = P(S, hips=dict(x=0.0, y=0.0, z=0.98, **tilt(-80.0, hip_tilt)), chest=tilt(-80.0, lean),
          head=tilt(-18.0, lean * 0.5),
          foot_R=dict(pitch=12.0, yaw=0.0, roll=0.0, toe=0.0, pole=(-1.0, -0.1, -0.35)))
    j = _joint(p, "hipj", "R")
    _set(p["foot_R"], dict(x=j.x + 0.22, y=j.y - 0.04, z=j.z - 0.38))      # knee down and back, foot under the seat
    leg_to(p, "L", elev=elev, flex=30.0, yaw=-28.0, toe=-22.0, pole=(0.0, -1.0, 0.25))
    arm_to(p, "L", elev=6.0, azim=-5.0, over=0.955, pole=(0.0, -0.2, -1.0), twist=0.0)
    arm_at(p, "R", 0.15, -0.22, -0.12, pole=(-0.7, -0.2, -1.0), twist=0.0)
    return p


JK_FLY = _fly(0.0, 12.0, 18.0)
JK_FLY2 = _fly(-1.0, 13.0, 19.0)
move("jump_kick",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, TAKEOFF), K(0.25, J_TUCK), K(0.35, JK_FLY), K(0.50, JK_FLY2), K(0.60, J_TUCK2),
      K(0.70, J_DOWN), K(0.77, LAND), K(0.90, S)],
     feet="local", air=(0.15, 0.70, 0.64, 0.60), strike=dict(limb="ball_L", t=(0.35, 0.50)), label="Sprungtritt")

SP_TUCK = P(root=dict(yaw=-80.0), hips=dict(z=0.98, yaw=0.0, pitch=0.0), chest=dict(yaw=0.0, pitch=5.0), head=dict(yaw=0.0),
            foot_L=dict(x=0.10, y=0.25, z=0.60, pitch=20.0, pole=(1.0, 0.6, 0.5)),
            foot_R=dict(x=0.10, y=-0.25, z=0.60, pitch=20.0, pole=(1.0, -0.6, 0.5)),
            hand_L=dict(x=0.25, y=0.16, z=1.25, pole=(-0.3, 0.6, -1.0)), hand_R=dict(x=0.25, y=-0.16, z=1.25, pole=(-0.3, -0.6, -1.0)))


def _split(elev, over):
    p = P(SP_TUCK, root=dict(yaw=-90.0), hips=dict(z=1.0, pitch=6.0), chest=dict(pitch=12.0), head=dict(pitch=6.0),
          foot_L=dict(yaw=90.0, pitch=-80.0, pole=(0.2, 0.3, 1.0)),
          foot_R=dict(yaw=-90.0, pitch=-80.0, pole=(0.2, -0.3, 1.0)),
          hand_L=dict(x=0.16, y=0.42, z=1.22, pole=(-0.6, 0.3, -1.0)), hand_R=dict(x=0.16, y=-0.42, z=1.22, pole=(-0.6, -0.3, -1.0)))
    leg_to(p, "L", elev=elev, azim=90.0, over=over)
    leg_to(p, "R", elev=elev, azim=-90.0, over=over)
    return p


SP_SPLIT = _split(-6.0, 1.5)
SP_SPLIT2 = _split(-7.5, 1.1)
SP_DOWN = P(J_DOWN, root=dict(yaw=-40.0), hips=dict(yaw=-10.0), chest=dict(pitch=8.0, yaw=-12.0),
            foot_L=dict(x=0.14, y=0.18), foot_R=dict(x=-0.14, y=-0.20))
move("split_kick",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, P(TAKEOFF, root=dict(yaw=-15.0))), K(0.25, SP_TUCK), K(0.35, SP_SPLIT),
      K(0.50, SP_SPLIT2), K(0.60, P(SP_TUCK, root=dict(yaw=-60.0))), K(0.70, SP_DOWN), K(0.77, LAND), K(0.90, S)],
     feet="local", air=(0.15, 0.70, 0.74, 0.0), strike=dict(limb="heel_L+heel_R", t=(0.35, 0.50)),
     label="Grätsch-Sprungtritt")

# ---------------------------------------------------------------------------
# somersaults / handspring (root pitch does the flip around the pelvis)
# ---------------------------------------------------------------------------
TUCK = P(hips=dict(x=0.0, z=0.98, yaw=0.0, pitch=20.0), chest=dict(yaw=0.0, pitch=58.0), head=dict(yaw=0.0, pitch=66.0),
         foot_L=dict(x=0.24, y=0.10, z=0.70, pitch=30.0, pole=(1.0, 0.1, 0.7)),
         foot_R=dict(x=0.24, y=-0.10, z=0.70, pitch=30.0, pole=(1.0, -0.1, 0.7)),
         hand_L=dict(x=0.35, y=0.18, z=0.84, pole=(-0.5, 0.8, -0.3)), hand_R=dict(x=0.35, y=-0.18, z=0.84, pole=(-0.5, -0.8, -0.3)))
OPEN = P(hips=dict(x=0.0, z=0.97, yaw=-10.0, pitch=8.0), chest=dict(yaw=-14.0, pitch=28.0), head=dict(yaw=-5.0, pitch=20.0),
         foot_L=dict(x=0.16, y=0.10, z=0.26, pitch=25.0, pole=(1.0, 0.1, 0.3)),
         foot_R=dict(x=-0.06, y=-0.12, z=0.24, pitch=25.0, pole=(1.0, -0.2, 0.3)),
         hand_L=dict(x=0.36, y=0.20, z=1.00, pole=(-0.5, 0.8, -0.5)), hand_R=dict(x=0.30, y=-0.24, z=0.92, pole=(-0.5, -0.8, -0.5)))
# dive off the toes: body stretched and tipped forward, arms down
F_TAKEOFF = P(TAKEOFF, root=dict(pitch=30.0), chest=dict(pitch=14.0, yaw=-12.0), hips=dict(yaw=-10.0, pitch=6.0),
              hand_L=dict(x=0.30, y=0.22, z=0.98, pole=(-1.0, 0.4, 0.0)), hand_R=dict(x=0.24, y=-0.24, z=0.94, pole=(-1.0, -0.4, 0.0)),
              foot_L=dict(x=0.06, y=0.10), foot_R=dict(x=-0.08, y=-0.12, yaw=-10.0))
move("somersault_forward",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, F_TAKEOFF), K(0.30, P(TUCK, root=dict(pitch=110.0))),
      K(0.44, P(TUCK, root=dict(pitch=205.0))), K(0.57, P(TUCK, root=dict(pitch=290.0))),
      K(0.68, P(OPEN, root=dict(pitch=335.0))), K(0.82, P(LAND, root=dict(pitch=358.0))),
      K(0.95, P(S, root=dict(pitch=360.0)))],
     feet="local", air=(0.15, 0.80, 1.00, 1.10), floor=True, label="Salto vorwärts")

B_TAKEOFF = P(TAKEOFF, root=dict(pitch=-26.0), chest=dict(pitch=-12.0, yaw=-10.0), hips=dict(yaw=-8.0, pitch=-6.0),
              head=dict(pitch=-20.0),
              hand_L=dict(x=0.26, y=0.20, z=1.30, pole=(-0.6, 0.6, -0.5)), hand_R=dict(x=0.22, y=-0.22, z=1.26, pole=(-0.6, -0.6, -0.5)),
              foot_L=dict(x=0.06, y=0.10), foot_R=dict(x=-0.08, y=-0.12, yaw=-10.0))
move("somersault_backward",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, B_TAKEOFF), K(0.30, P(TUCK, root=dict(pitch=-112.0))),
      K(0.44, P(TUCK, root=dict(pitch=-208.0))), K(0.57, P(TUCK, root=dict(pitch=-292.0))),
      K(0.68, P(OPEN, root=dict(pitch=-336.0))), K(0.82, P(LAND, root=dict(pitch=-358.0))),
      K(0.95, P(S, root=dict(pitch=-360.0)))],
     feet="local", air=(0.15, 0.80, 1.00, -1.00), floor=True, label="Salto rückwärts")

# flik flak (back handspring): keyed root travel, the floor constraint keeps hands / feet above ground
_ARMS_UP = dict(hand_L=dict(x=0.02, y=0.19, z=2.0, pole=(-1.0, 0.3, 0.0)), hand_R=dict(x=0.02, y=-0.19, z=2.0, pole=(-1.0, -0.3, 0.0)))
FF_SIT = P(S, hips=dict(x=-0.10, z=0.68, yaw=-12.0, pitch=8.0), chest=dict(yaw=-12.0, pitch=22.0), head=dict(yaw=-4.0, pitch=10.0),
           hand_L=dict(x=-0.22, y=0.24, z=0.80, pole=(-1.0, 0.3, 0.3)), hand_R=dict(x=-0.26, y=-0.24, z=0.78, pole=(-1.0, -0.3, 0.3)),
           foot_L=dict(x=0.14, y=0.10, yaw=0.0), foot_R=dict(x=-0.12, y=-0.12, yaw=-10.0, pole=(1.0, -0.2, 0.0)))
FF_JUMP = P(root=dict(pitch=-42.0), hips=dict(z=0.98, yaw=0.0, pitch=-6.0), chest=dict(yaw=0.0, pitch=-20.0),
            head=dict(yaw=0.0, pitch=-34.0),
            foot_L=dict(x=0.04, y=0.10, z=0.13, pitch=48.0), foot_R=dict(x=-0.04, y=-0.10, z=0.13, pitch=48.0), **_ARMS_UP)
FF_ARCH = P(root=dict(pitch=-140.0), hips=dict(z=0.98, yaw=0.0, pitch=-12.0), chest=dict(yaw=0.0, pitch=-26.0),
            head=dict(yaw=0.0, pitch=-30.0),
            foot_L=dict(x=0.16, y=0.10, z=0.16, pitch=40.0, pole=(1.0, 0.1, 0.0)),
            foot_R=dict(x=0.02, y=-0.10, z=0.13, pitch=40.0, pole=(1.0, -0.1, 0.0)),
            hand_L=dict(x=-0.36, y=0.19, z=1.86, pole=(-1.0, 0.3, 0.0)), hand_R=dict(x=-0.36, y=-0.19, z=1.86, pole=(-1.0, -0.3, 0.0)))
FF_HAND = P(root=dict(pitch=-186.0), hips=dict(z=0.98, yaw=0.0, pitch=-2.0), chest=dict(yaw=0.0, pitch=-6.0),
            head=dict(yaw=0.0, pitch=-24.0),
            foot_L=dict(x=0.10, y=0.10, z=0.12, pitch=45.0), foot_R=dict(x=-0.06, y=-0.10, z=0.12, pitch=45.0), **_ARMS_UP)
FF_PIKE = P(root=dict(pitch=-244.0), hips=dict(z=0.98, yaw=0.0, pitch=14.0), chest=dict(yaw=0.0, pitch=24.0),
            head=dict(yaw=0.0, pitch=10.0),
            foot_L=dict(x=0.52, y=0.10, z=0.30, pitch=30.0, pole=(1.0, 0.1, 0.6)),
            foot_R=dict(x=0.44, y=-0.10, z=0.26, pitch=30.0, pole=(1.0, -0.1, 0.6)),
            hand_L=dict(x=0.22, y=0.20, z=1.86, pole=(-1.0, 0.4, 0.0)), hand_R=dict(x=0.22, y=-0.20, z=1.86, pole=(-1.0, -0.4, 0.0)))
FF_SNAP = P(root=dict(pitch=-300.0), hips=dict(z=0.98, yaw=-6.0, pitch=10.0), chest=dict(yaw=-8.0, pitch=18.0),
            head=dict(yaw=0.0, pitch=-10.0),
            foot_L=dict(x=0.76, y=0.10, z=0.52, pitch=10.0, pole=(0.6, 0.1, 1.0)),
            foot_R=dict(x=0.70, y=-0.10, z=0.46, pitch=10.0, pole=(0.6, -0.1, 1.0)),
            hand_L=dict(x=0.42, y=0.22, z=1.50, pole=(-1.0, 0.5, -0.2)), hand_R=dict(x=0.40, y=-0.24, z=1.44, pole=(-1.0, -0.5, -0.2)))
FF_LAND = P(LAND, root=dict(pitch=-354.0), hips=dict(yaw=-20.0), chest=dict(yaw=-26.0, pitch=26.0),
            hand_L=dict(x=0.44, y=0.14, z=1.12), hand_R=dict(x=0.30, y=-0.22, z=1.02))
move("flik_flak",
     [K(0.0, S), K(0.12, FF_SIT), K(0.22, FF_JUMP), K(0.33, FF_ARCH), K(0.41, FF_HAND), K(0.48, FF_PIKE),
      K(0.55, FF_SNAP), K(0.67, FF_LAND), K(0.86, P(S, root=dict(pitch=-360.0)))],
     feet="local", floor=True,
     anchors=[(0.0, 0.15, "feet", 0.0, 0.0), (0.37, 0.44, "hands", 0.41, -0.80), (0.58, 0.86, "feet", 0.86, -1.40)],
     label="Flick-Flack rückwärts")

BY_NAME = {m.name: m for m in MOVES}
