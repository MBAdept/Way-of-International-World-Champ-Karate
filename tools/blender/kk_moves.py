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


def stand_on(p, side, slack=0.003, slope=0.0):
    """Shift the pelvis so that the standing leg is straight and the hip joint
    right above its ankle, or behind it by `slope` degrees (foot put forward)."""
    f = resolve(p)["foot_" + side]
    j = _joint(p, "hipj", side)
    h = p["hips"]
    a = math.radians(slope)
    h["x"] += f["x"] - math.sin(a) * (LEG - slack) - j.x
    h["y"] += f["y"] - j.y
    h["z"] += f["z"] + math.cos(a) * (LEG - slack) - j.z
    return p


BODY_YAW = -84.0        # pelvis and chest opened to the camera
STAND_YAW = -12.0       # standing foot: toes towards the opponent, seen from the side


def _side_on(lean, hip_part=0.9, head_part=0.9, head_yaw=-22.0, stand_yaw=None, stand_x=0.0, slope=0.0):
    """Standing on the right leg under the middle of the stance, body opened to
    the camera and tipped back by `lean` degrees (the pelvis takes `hip_part`
    of it, the head `head_part`).  The standing foot points at the opponent
    unless `stand_yaw` turns it; stand_x, slope: where it stands and how far the
    leg slants forward."""
    p = P(S, hips=dict(x=0.0, y=0.0, **tilt(BODY_YAW, lean * hip_part)), chest=tilt(BODY_YAW, lean),
          head=tilt(head_yaw, lean * head_part),
          foot_R=dict(x=stand_x, y=0.0, yaw=STAND_YAW, pitch=0.0, pole=(1.0, -0.4, 0.0)))
    if stand_yaw is not None:           # standing foot pivoted, the knee follows the toes
        y = math.radians(stand_yaw)
        p["foot_R"].update(yaw=stand_yaw, pole=(math.cos(y), math.sin(y), 0.0))
    return stand_on(p, "R", slope=slope)


def _cross_guard(p, lean=0.0):
    """Forearms crossed in front of the opened body."""
    arm_at(p, "L", *_tilted(lean, 0.12, -0.21, -0.34), pole=(0.5, 0.0, -1.0), twist=0.0)
    arm_at(p, "R", *_tilted(lean, 0.20, -0.25, -0.25), pole=(-0.6, 0.0, -1.0), twist=0.0)
    return p


# knee up towards the opponent, foot hanging below it, body upright
def _chamber(**stand):
    return _cross_guard(leg_to(_side_on(0.0, **stand), "L", elev=-54.0, over=0.61,
                               pitch=28.0, yaw=-15.0, toe=0.0, pole=(1.0, -0.1, 0.8)))


# All standing kicks share one spot for the standing foot: put forward, so that
# the leg slants (half past 5 on a clock face) while the hip - and with it the
# reach - stays over the middle of the stance.  Going straight from one held
# kick into another the foot does not move.
STAND_X = 0.238
CHAMBER = _chamber(stand_x=STAND_X, slope=12.0)


_KICK_T = (0.10, 0.15, 0.25, 0.40, 0.50, 0.55, 0.70)


def _kick_keys(half, kick, kick2, turned=None):
    poses = (CHAMBER, half, kick, kick2, half, CHAMBER, S)
    if turned is not None:
        poses = [turned(q) for q in poses]
    return [K(t, q) for t, q in zip(_KICK_T, poses)]


# The kicks as a clock face around hip and shoulders, opponent at 3: the lead arm
# is stretched out along the kicking leg, the rear arm straight to 7 as a
# counterweight, the standing leg slants to half past 5 with the toes turned the
# same way.  The bend sits in the waist (the pelvis tilts less than the chest),
# the head stays upright and watches the opponent.
#              kicking leg      lead arm
#   low kick   just before 4    half past 3
#   front kick just before 3    just after 3
#   spin kick  just after 2     just before 3
#   high kick  half past 1      half past 2
SOLE_FOOT = dict(yaw=0.0, roll=0.0, toe=0.0, pole=(0.0, -0.45, 1.0))


def _kick_body(lean, lead, rear=-60.0, slope=15.0, toes=-70.0, over=1.4, hip_part=0.7, stand_x=STAND_X):
    p = _side_on(lean, hip_part=hip_part, head_part=0.3, head_yaw=-55.0, stand_yaw=toes, stand_x=stand_x, slope=slope)
    arm_to(p, "L", elev=lead, azim=-6.0, over=over, pole=(0.0, -0.3, -1.0), twist=0.0)
    return arm_to(p, "R", elev=rear, azim=180.0, over=over, pole=(-0.7, -0.5, 0.0), twist=0.0)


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


def _half_way(elev, lean, lead, rear=-68.0, over=0.92, turn=40.0, flex=12.0, toe=0.0, **body):
    """On the way out and back: knee and elbows a little bent, body half laid back."""
    p = _kick_body(lean, lead, rear, slope=11.0, toes=-42.0, over=0.93, **body)
    leg_to(p, "L", elev=elev, over=over, flex=flex, yaw=0.0, roll=0.0, toe=toe, pole=(0.25, -0.1, 1.0))
    return _roll_leg(p, "L", elev, turn)


def _sole_kick(elev, lean, lead, turn=90.0, **body):
    """Hit pose: leg locked, toes pulled up so the whole sole meets the target,
    the foot turned by `turn` degrees towards the camera (side kick foot)."""
    p = leg_to(_kick_body(lean, lead, **body), "L", elev=elev, flex=0.0, **SOLE_FOOT)
    return _roll_leg(p, "L", elev, turn)


FK_HALF = _half_way(-22.0, 50.0, 0.0)
FK_KICK = _sole_kick(8.0, 84.0, -5.0)
FK_KICK2 = _sole_kick(7.0, 85.0, -5.0)
move("front_kick", [K(0.0, S)] + _kick_keys(FK_HALF, FK_KICK, FK_KICK2),
     strike=dict(limb="ball_L", t=(0.25, 0.40)), label="Fußstoß vorwärts")

HK_HALF = _half_way(10.0, 62.0, 14.0, rear=-66.0, over=0.875, turn=35.0, hip_part=0.72)
HK_KICK = _sole_kick(43.2, 95.0, 17.0, turn=75.0, slope=14.4, hip_part=0.72)
HK_KICK2 = _sole_kick(42.2, 96.0, 17.0, turn=75.0, slope=14.4, hip_part=0.72)
move("high_kick", [K(0.0, S)] + _kick_keys(HK_HALF, HK_KICK, HK_KICK2),
     strike=dict(limb="ball_L", t=(0.25, 0.40)), label="Hoher Fußstoß")

LK_KICK = _sole_kick(-23.0, 42.0, -14.0, slope=16.2)
LK_KICK2 = _sole_kick(-24.0, 43.0, -14.0, slope=16.2)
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


def _sweep(hips, chest, head, hand_L, hand_R, foot_L, foot_R):
    p = P(SQUAT, hips=hips, chest=chest, head=head, hand_L=hand_L, hand_R=hand_R,
          foot_L=dict(dict(y=0.06, yaw=-14.0, roll=0.0, toe=0.0, pole=(0.1, -0.5, 1.0)), **foot_L),
          foot_R=dict(dict(pole=(-0.8, -0.6, -0.05)), **foot_R))
    p["hand_L"].update(pole=(0.9, 0.2, 0.5), twist=0.0)
    p["hand_R"].update(pole=(-0.9, 0.2, 0.5), twist=0.0)
    return p


# The lead leg shoots out flat along the ground.  Meanwhile the fighter drops
# onto both fists, chest towards the camera and head down, the rear leg folded
# to the side under him: half a split.
SW_DROP = _sweep(dict(x=0.10, y=0.0, z=0.34, yaw=-46.0, pitch=16.0, roll=8.0), dict(yaw=-58.0, pitch=44.0, roll=18.0),
                 dict(yaw=-34.0, pitch=28.0, roll=8.0), dict(x=0.16, y=-0.40, z=0.36), dict(x=-0.38, y=-0.40, z=0.38),
                 dict(x=0.58, z=0.07, pitch=0.0), dict(x=-0.22, y=-0.08, pitch=52.0, yaw=-80.0))
SW_OUT = _sweep(dict(x=0.07, y=0.0, z=0.235, yaw=-57.0, pitch=27.0, roll=18.0), dict(yaw=-71.0, pitch=63.0, roll=44.0),
                dict(yaw=-45.0, pitch=45.0, roll=20.0), dict(x=0.05, y=-0.47, z=0.14), dict(x=-0.57, y=-0.42, z=0.14),
                dict(x=0.88, z=0.075, pitch=-20.0), dict(x=-0.24, y=0.02, pitch=59.0, yaw=-106.0))
SW_SPLIT = _sweep(dict(x=0.05, y=0.0, z=0.185, yaw=-64.0, pitch=34.0, roll=26.0), dict(yaw=-80.0, pitch=76.0, roll=62.0),
                  dict(yaw=-52.0, pitch=56.0, roll=30.0), dict(x=-0.02, y=-0.50, z=0.085), dict(x=-0.66, y=-0.42, z=0.085),
                  dict(x=1.10, z=0.075, pitch=-28.0), dict(x=-0.24, y=0.06, pitch=62.0, yaw=-120.0))
SW_SPLIT2 = P(SW_SPLIT, hips=dict(z=0.18), chest=dict(pitch=78.0), head=dict(pitch=58.0))
move("leg_sweep",
     [K(0.0, S), K(0.10, SQUAT), K(0.15, SW_DROP), K(0.20, SW_OUT), K(0.25, SW_SPLIT), K(0.40, SW_SPLIT2),
      K(0.45, SW_OUT), K(0.50, SW_DROP), K(0.57, SQUAT), K(0.70, S)],
     strike=dict(limb="ball_L", t=(0.20, 0.40)), belt="floor", label="Fußfeger")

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
    fists_in(P(S, root=dict(yaw=-110.0), hips=dict(x=0.0, y=0.10, z=0.925, yaw=-25.0, pitch=0.0),
               chest=dict(yaw=-30.0, pitch=2.0), head=dict(yaw=-72.0, pitch=2.0))),
    L=dict(x=0.26, y=0.10, yaw=-125.0, pitch=32.0, pole=(1.0, 0.3, 0.0)),
    R=dict(x=0.16, y=0.0, yaw=-150.0, pole=(0.9, -0.4, 0.0)))
# The leg sweeps round clockwise (seen from above), so it arrives from the far
# side and hits the right half of the opponent's face with the top of the foot:
# foot stretched along the leg, the leg turned in the hip so that the instep
# leads - towards the camera in the fighter's own frame, all the way round.
INSTEP_FOOT = dict(yaw=0.0, roll=0.0, toe=-10.0, pole=(0.0, -0.45, 1.0))


def _instep_kick(elev, lean, lead, turn=90.0, **body):
    p = leg_to(_kick_body(lean, lead, **body), "L", elev=elev, flex=75.0, **INSTEP_FOOT)
    return _roll_leg(p, "L", elev, turn)


def _round(pose, root_yaw):
    """Turning on the standing foot: the root goes round on its spot."""
    return P(pose, root=dict(x=STAND_X, yaw=root_yaw))


SK_CHAMBER = _chamber()                                             # upright over the foot
SK_OUT = _instep_kick(0.0, 66.0, 4.0, slope=0.0, stand_x=0.0)       # leg out, still pointing away from the opponent
SK_ROUND = _instep_kick(10.0, 78.0, 6.0, slope=7.0, stand_x=0.0)    # half way round
SK_KICK = _instep_kick(23.9, 88.0, 6.0, slope=15.4)
SK_KICK2 = _instep_kick(22.9, 89.0, 6.0, slope=15.4)
SK_HALF = _half_way(-8.0, 56.0, 6.0, turn=45.0, flex=50.0, toe=-6.0)
move("spin_side_kick",
     [K(0.0, S), K(0.10, _sk_a), K(0.20, _round(SK_CHAMBER, -180.0)), K(0.30, _round(SK_OUT, -180.0)),
      K(0.38, _round(SK_ROUND, -270.0)), K(0.45, _spun(SK_KICK, -360.0)), K(0.60, _spun(SK_KICK2, -360.0)),
      K(0.70, _spun(SK_HALF, -360.0)), K(0.75, _spun(CHAMBER, -360.0)), K(0.90, _spun(S, -360.0))],
     strike=dict(limb="ball_L", t=(0.45, 0.60), whole=True), label="Gedrehter Seitstoß zum Kopf")

# ---------------------------------------------------------------------------
# half turns out of the high kick, while the kick is held: the leg is drawn in,
# the fighter spins half round on the standing foot and kicks high the other
# way.  It is always the same leg and the same sense of rotation, so the first
# half turn ends with his back to the camera and the second one shows his chest
# again.  Both start in the end pose of the kick before.
# ---------------------------------------------------------------------------
def _flipped(pose, root_yaw):
    """Mirrored pose (see kk_pose.mirror) with the given heading."""
    return P(mirror(pose), root=dict(yaw=root_yaw))


# knee pulled up high and close, fists in, body upright: a narrow spinning top.
# A small hop, because the standing foot has to change over to the other side of
# the body: it slants towards the new opponent again.
def _tuck(hop=0.04):
    p = _side_on(6.0, stand_yaw=-60.0)
    p["foot_R"]["z"] = planted_z(0.0) + hop
    p["hips"]["z"] += hop
    return _cross_guard(leg_to(p, "L", elev=-30.0, over=0.52, pitch=40.0, yaw=-20.0, toe=-10.0, pole=(1.0, -0.2, 0.9)))


TUCK = _tuck()
_PV_T = (0.0, 0.10, 0.20, 0.25, 0.35, 0.45, 0.50, 0.55)
_PV_YAW = (0.0, -40.0, -140.0, -170.0, -180.0, -180.0, -180.0, -180.0)
# Seen from behind the sole is on the far side and stands higher in the picture
# (the camera looks down a little): the leg goes up 2 degrees less, so that the
# kick meets the same spot as from the front.
BK_HALF = _half_way(8.0, 62.0, 14.0, rear=-66.0, over=0.875, turn=35.0, hip_part=0.72)
BK_KICK = _sole_kick(41.2, 95.0, 17.0, turn=75.0, slope=14.4, hip_part=0.72)
BK_KICK2 = _sole_kick(40.2, 96.0, 17.0, turn=75.0, slope=14.4, hip_part=0.72)
_PV_1 = (HK_KICK2, TUCK, TUCK, BK_HALF, BK_KICK, BK_KICK2, BK_HALF, CHAMBER)
_PV_2 = (BK_KICK2, TUCK, TUCK, HK_HALF, HK_KICK, HK_KICK2, HK_HALF, CHAMBER)
# from the kick with his back to the camera the leg goes down behind him
_PV_STEP = _spun(guard(world_feet(
    P(S, hips=dict(x=0.10, y=0.0, z=0.93, yaw=10.0), chest=dict(yaw=5.0, pitch=0.0), head=dict(yaw=4.0)),
    L=dict(x=-0.12, y=0.16, yaw=20.0, pitch=20.0, z=0.24, pole=(1.0, 0.5, 0.0)),
    R=dict(x=0.24, y=-0.02, yaw=0.0, pole=(1.0, -0.1, 0.0)))), -180.0)
move("pivot_kick",
     [K(t, _spun(q, y)) for t, q, y in zip(_PV_T, _PV_1, _PV_YAW)] + [K(0.62, _PV_STEP), K(0.75, mirror(S))],
     turn=True, strike=dict(limb="ball_L", t=(0.35, 0.45), joins=True, clear=0.60), label="Halbe Drehung + hoher Fußstoß")
move("pivot_kick_2",
     [K(t, _flipped(q, -y)) for t, q, y in zip(_PV_T, _PV_2, _PV_YAW)] + [K(0.70, _flipped(S, 180.0))],
     turn=True, strike=dict(limb="ball_R", t=(0.35, 0.45), joins=True), label="Zweite halbe Drehung + hoher Fußstoß")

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

# ---------------------------------------------------------------------------
# being hit: two reactions that stay on the feet, three knockdowns, lying and
# getting up.  All poses are written in stage space; `_rooted` hands the
# travelled distance over to the root.  `next` chains a fall -> lying (loop,
# the game decides how long) -> getting up; `impact` is the moment the body
# reaches the ground.
# ---------------------------------------------------------------------------
def _rooted(pose, x):
    """The same pose in stage space, carried by a root that has moved to `x`."""
    p = P(pose)
    dx = x - p["root"]["x"]
    p["root"]["x"] = x
    for part in ("hips", "hand_L", "hand_R", "foot_L", "foot_R"):
        p[part]["x"] -= dx
    return p


def _body(x, z, lean, chest=None, head=None, yaw=-35.0, chest_yaw=None, head_yaw=-12.0, base=S, **parts):
    """Trunk tipped in the picture plane (lean > 0 backward, 90 = flat on the back)."""
    chest = lean if chest is None else chest
    p = P(base, hips=dict(x=x, y=0.0, z=z, **tilt(yaw, lean)),
          chest=tilt(yaw - 5.0 if chest_yaw is None else chest_yaw, chest),
          head=tilt(head_yaw, chest if head is None else head))
    for part, vals in parts.items():
        _set(p[part], vals)
    return p


# hit to the head: the head snaps back, the rear foot catches the weight
HIT_BACK = -0.20        # both reactions give this much ground
HH_SNAP = _body(-0.06, 0.875, 6.0, chest=16.0, head=40.0, foot_L=dict(pitch=-8.0))
arm_to(HH_SNAP, "L", elev=8.0, azim=10.0, over=0.90, pole=(-0.2, 0.6, -1.0))
arm_to(HH_SNAP, "R", elev=-34.0, azim=-112.0, over=0.90, pole=(-0.6, -0.4, -1.0))
HH_CATCH = _body(-0.22, 0.845, 10.0, chest=24.0, head=32.0, foot_L=dict(pitch=-14.0), foot_R=dict(x=-0.64))
arm_to(HH_CATCH, "L", elev=22.0, azim=14.0, over=0.88, pole=(-0.2, 0.6, -1.0))
arm_to(HH_CATCH, "R", elev=-24.0, azim=-130.0, over=0.92, pole=(-0.6, -0.4, -1.0))
HH_BACK = guard(_body(-0.22, 0.865, -2.0, chest=-6.0, head=-10.0, foot_L=dict(x=0.24), foot_R=dict(x=-0.63)))
move("hit_head",
     [K(0.0, S), K(0.05, HH_SNAP), K(0.15, _rooted(HH_CATCH, -0.12)), K(0.32, _rooted(HH_BACK, HIT_BACK)),
      K(0.45, P(S, root=dict(x=HIT_BACK)))],
     label="Treffer am Kopf")


def _bent(x, z, lean, chest, head, lx, rx, knees=0.0):
    """Doubled over, both forearms pressed to the stomach."""
    p = _body(x, z, lean, chest=chest, head=head, foot_L=dict(x=lx), foot_R=dict(x=rx, pitch=knees))
    h = p["hips"]
    _set(p["hand_L"], dict(x=h["x"] + 0.27, y=-0.10, z=h["z"] + 0.16, pole=(0.2, 1.0, -0.3), twist=0.0))
    _set(p["hand_R"], dict(x=h["x"] + 0.24, y=0.02, z=h["z"] + 0.09, pole=(-0.6, -1.0, 0.2), twist=0.0))
    return p


HB_FOLD = _bent(-0.12, 0.84, -18.0, -42.0, -34.0, 0.40, -0.44)
HB_DEEP = _bent(-0.28, 0.77, -36.0, -78.0, -66.0, 0.24, -0.62)
HB_DEEP2 = _bent(-0.29, 0.76, -37.0, -80.0, -70.0, 0.23, -0.62)
HB_RISE = guard(_body(-0.21, 0.86, -8.0, chest=-18.0, head=-8.0, foot_L=dict(x=0.22), foot_R=dict(x=-0.62)))
move("hit_body",
     [K(0.0, S), K(0.05, HB_FOLD), K(0.13, _rooted(HB_DEEP, -0.12)), K(0.28, _rooted(HB_DEEP2, -0.18)),
      K(0.40, _rooted(HB_RISE, HIT_BACK)), K(0.50, P(S, root=dict(x=HIT_BACK)))],
     label="Treffer am Bauch")

# lying on the back: camera side arm beside the body, the other hand on the
# stomach, far knee up
def _lie_back(breath=0.0):
    return _body(0.0, 0.150, 90.0, chest=90.0 - breath, head=84.0, yaw=-14.0, chest_yaw=-18.0, head_yaw=-34.0,
                 foot_L=dict(x=0.56, y=0.16, yaw=6.0, pitch=0.0, pole=(0.1, 0.25, 1.0)),
                 foot_R=dict(x=0.86, y=-0.16, z=0.085, yaw=-22.0, pitch=-74.0, roll=0.0, toe=0.0, pole=(0.0, -0.4, 1.0)),
                 hand_L=dict(x=-0.20, y=-0.02, z=0.30 + breath * 0.004, pole=(0.2, 1.0, 0.4), twist=0.0),
                 hand_R=dict(x=-0.06, y=-0.40, z=0.065, pole=(-0.2, -1.0, 0.15), twist=0.0))


LIE_BACK = _lie_back()

# hit to the head from the front: knocked off both feet, flat through the air,
# down on the back; the body bounces once and slides on a little
FB_X = -1.10
FB_SNAP = P(HH_SNAP)
FB_TIP = _body(-0.30, 0.86, 32.0, chest=44.0, head=54.0,
               foot_L=dict(x=0.42, y=0.10, z=0.34, pitch=-26.0, toe=0.0, pole=(1.0, 0.1, 0.4)),
               foot_R=dict(x=-0.30, z=0.21, pitch=26.0, toe=-14.0, pole=(1.0, -0.5, 0.2)))
arm_to(FB_TIP, "L", elev=40.0, azim=8.0, over=0.96, pole=(-0.2, 0.6, -1.0))
arm_to(FB_TIP, "R", elev=8.0, azim=-120.0, over=0.94, pole=(-0.6, -0.4, -1.0))
FB_FLY = _body(-0.62, 0.74, 66.0, chest=74.0, head=70.0, yaw=-24.0)
leg_to(FB_FLY, "L", elev=10.0, azim=3.0, over=0.96, flex=14.0, yaw=0.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
leg_to(FB_FLY, "R", elev=-16.0, azim=-6.0, over=0.88, flex=22.0, yaw=-14.0, toe=0.0, pole=(0.4, -0.2, 1.0))
arm_to(FB_FLY, "L", elev=44.0, azim=12.0, over=0.95, pole=(-0.2, 0.8, -0.6))
arm_to(FB_FLY, "R", elev=30.0, azim=-70.0, over=0.92, pole=(-0.6, -0.6, 0.6))
FB_DROP = _body(-0.84, 0.46, 82.0, chest=88.0, head=70.0, yaw=-18.0)
leg_to(FB_DROP, "L", elev=30.0, azim=4.0, over=0.95, flex=10.0, yaw=4.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
leg_to(FB_DROP, "R", elev=12.0, azim=-6.0, over=0.93, flex=14.0, yaw=-14.0, toe=0.0, pole=(-0.1, -0.2, 1.0))
arm_to(FB_DROP, "L", elev=62.0, azim=30.0, over=0.93, pole=(-0.4, 0.8, 0.3))
arm_to(FB_DROP, "R", elev=10.0, azim=-74.0, over=0.90, pole=(-0.8, -0.4, 0.4))


def _slam(x, leg_l, leg_r, head=74.0, lift=0.0, tip=0.0, arm=34.0):
    """On the back, legs still in the air, the camera side arm slaps the ground.
    lift, tip: the seat bounces up by `lift`, the shoulders stay lower."""
    p = _body(x, 0.155 + lift, 86.0 + tip, chest=90.0 + tip, head=head + tip, yaw=-14.0, chest_yaw=-18.0, head_yaw=-30.0)
    leg_to(p, "L", elev=leg_l, azim=4.0, over=0.93, flex=8.0, yaw=4.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
    leg_to(p, "R", elev=leg_r, azim=-6.0, over=0.95, flex=10.0, yaw=-14.0, toe=0.0, pole=(-0.3, -0.2, 1.0))
    arm_to(p, "L", elev=arm, azim=66.0, over=0.90, pole=(-0.4, 0.6, 0.6), twist=0.0)
    s = _joint(p, "shoulder", "R")
    _set(p["hand_R"], dict(x=s.x + 0.24, y=s.y - 0.40, z=0.065 + lift * 1.3, pole=(-1.0, -0.4, 0.5), twist=0.0))
    return p


def _bounce(t, x, dx, leg_l, leg_r, lift):
    """Keys from the impact at time `t` and place `x` to lying `dx` further back."""
    def at(q, u):
        return _rooted(q, x + dx * u)
    return [K(t, at(_slam(x, leg_l, leg_r), 0.0)),
            K(t + 0.08, at(_slam(x + dx * 0.55, leg_l + 8.0, leg_r + 10.0, 66.0, lift, 6.0, 56.0), 0.55)),
            K(t + 0.17, at(_slam(x + dx * 0.88, leg_l - 14.0, leg_r - 16.0, 80.0, 0.0, 0.0, 26.0), 0.88)),
            K(t + 0.35, P(LIE_BACK, root=dict(x=x + dx)))]


move("fall_back",
     [K(0.0, S), K(0.05, _rooted(FB_SNAP, -0.04)), K(0.13, _rooted(FB_TIP, -0.30)), K(0.22, _rooted(FB_FLY, -0.62)),
      K(0.30, _rooted(FB_DROP, -0.84))] + _bounce(0.36, -0.95, FB_X + 0.95, 46.0, 30.0, 0.10),
     impact=0.35, belt="floor", next="lie_back", label="Sturz rückwärts")

# legs swept away: both feet fly up in front, the body is flung up level and
# crashes down from there
FS_X = -0.45
FS_TRIP = _body(-0.02, 0.90, 8.0, chest=2.0, head=-10.0,
                foot_L=dict(x=0.66, z=0.30, pitch=-16.0, toe=0.0, pole=(1.0, 0.1, 0.4)),
                foot_R=dict(x=-0.26, z=0.17, pitch=30.0, toe=-16.0))
arm_to(FS_TRIP, "L", elev=14.0, azim=30.0, over=0.90, pole=(-0.2, 0.6, -1.0))
arm_to(FS_TRIP, "R", elev=-6.0, azim=-60.0, over=0.88, pole=(-0.4, -0.6, -1.0))
FS_FLY = _body(-0.14, 0.98, 50.0, chest=44.0, head=14.0, yaw=-26.0)
leg_to(FS_FLY, "L", elev=24.0, azim=3.0, over=0.97, flex=6.0, yaw=0.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
leg_to(FS_FLY, "R", elev=-14.0, azim=-6.0, over=0.92, flex=16.0, yaw=-12.0, toe=0.0, pole=(0.6, -0.2, 1.0))
arm_to(FS_FLY, "L", elev=50.0, azim=24.0, over=0.95, pole=(-0.2, 0.8, -0.6))
arm_to(FS_FLY, "R", elev=30.0, azim=-76.0, over=0.92, pole=(-0.4, -0.6, -0.6))
FS_LEVEL = _body(-0.26, 0.86, 88.0, chest=88.0, head=58.0, yaw=-18.0)
leg_to(FS_LEVEL, "L", elev=48.0, azim=4.0, over=0.96, flex=8.0, yaw=4.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
leg_to(FS_LEVEL, "R", elev=26.0, azim=-6.0, over=0.96, flex=10.0, yaw=-14.0, toe=0.0, pole=(-0.3, -0.2, 1.0))
arm_to(FS_LEVEL, "L", elev=74.0, azim=40.0, over=0.93, pole=(-0.4, 0.8, 0.3))
arm_to(FS_LEVEL, "R", elev=26.0, azim=-76.0, over=0.90, pole=(-0.8, -0.4, 0.4))
FS_DROP = _body(-0.33, 0.52, 90.0, chest=94.0, head=66.0, yaw=-16.0)
leg_to(FS_DROP, "L", elev=62.0, azim=4.0, over=0.95, flex=8.0, yaw=4.0, toe=0.0, pole=(-0.3, 0.1, 1.0))
leg_to(FS_DROP, "R", elev=42.0, azim=-6.0, over=0.95, flex=10.0, yaw=-14.0, toe=0.0, pole=(-0.3, -0.2, 1.0))
arm_to(FS_DROP, "L", elev=70.0, azim=50.0, over=0.92, pole=(-0.4, 0.8, 0.3))
arm_to(FS_DROP, "R", elev=14.0, azim=-74.0, over=0.90, pole=(-0.8, -0.4, 0.4))
move("fall_sweep",
     [K(0.0, S), K(0.05, FS_TRIP), K(0.13, _rooted(FS_FLY, -0.14)), K(0.22, _rooted(FS_LEVEL, -0.26)),
      K(0.30, _rooted(FS_DROP, -0.33))] + _bounce(0.36, -0.37, FS_X + 0.37, 60.0, 42.0, 0.14),
     impact=0.35, belt="floor", next="lie_back", label="Beine weggefegt")

# lying on the stomach: cheek on the ground, face to the camera, one arm
# bent beside the head, the other stretched out
def _lie_front(breath=0.0):
    return _body(0.0, 0.205, -90.0, chest=-90.0 + breath, head=-90.0, yaw=-10.0, chest_yaw=-12.0, head_yaw=-78.0,
                 foot_L=dict(x=-0.86, y=0.24, z=0.12, yaw=-14.0, pitch=150.0, roll=0.0, toe=0.0, pole=(0.0, 0.7, -0.5)),
                 foot_R=dict(x=-0.88, y=-0.12, z=0.10, yaw=8.0, pitch=150.0, roll=0.0, toe=0.0, pole=(0.0, -0.1, -1.0)),
                 hand_L=dict(x=0.86, y=0.36, z=0.065, pole=(0.2, 1.0, 0.1), twist=0.0),
                 hand_R=dict(x=0.62, y=-0.44, z=0.065, pole=(-0.8, -1.0, 0.1), twist=0.0))


LIE_FRONT = _lie_front()

# hit to the stomach (or from behind): doubles over, drops on both knees, falls on the face
FF_X = 0.30
_ON_TOES = dict(pitch=62.0, roll=0.0)
FR_KNEES = _bent(-0.16, 0.575, -10.0, -44.0, -58.0, -0.54, -0.59)
_set(FR_KNEES["foot_L"], dict(_ON_TOES, y=0.13, yaw=0.0, pole=(0.55, 0.1, -1.0)))
_set(FR_KNEES["foot_R"], dict(_ON_TOES, y=-0.14, yaw=-6.0, pole=(0.55, -0.1, -1.0)))
FR_TIP = _body(0.18, 0.460, -52.0, chest=-72.0, head=-56.0, yaw=-20.0, head_yaw=-36.0,
               foot_L=dict(_ON_TOES, x=-0.57, y=0.15, yaw=0.0, pole=(0.55, 0.1, -1.0)),
               foot_R=dict(_ON_TOES, x=-0.62, y=-0.14, yaw=0.0, pole=(0.55, -0.1, -1.0)))
_set(FR_TIP["hand_L"], dict(x=0.74, y=0.26, z=0.30, pole=(-0.4, 1.0, 0.0), twist=0.0))
_set(FR_TIP["hand_R"], dict(x=0.68, y=-0.34, z=0.24, pole=(-0.6, -1.0, 0.0), twist=0.0))
FR_SLAM = P(LIE_FRONT, hips=dict(z=0.210), head=tilt(-60.0, -84.0),
            foot_L=dict(x=-0.80, z=0.36, pitch=112.0, pole=(0.0, 0.1, -1.0)),
            foot_R=dict(x=-0.84, z=0.29, pitch=122.0), hand_L=dict(x=0.78))
move("fall_front",
     [K(0.0, S), K(0.05, HB_FOLD), K(0.13, _rooted(HB_DEEP, -0.12)), K(0.22, _rooted(HB_DEEP2, -0.14)),
      K(0.35, _rooted(FR_KNEES, -0.12)), K(0.45, _rooted(FR_TIP, 0.12)), K(0.54, P(FR_SLAM, root=dict(x=FF_X))),
      K(0.65, P(LIE_FRONT, root=dict(x=FF_X)))],
     impact=0.55, belt="floor", next="lie_front", label="Sturz nach vorn")

for _name, _lie, _up, _lab in (("lie_back", _lie_back, "get_up_back", "Liegen auf dem Rücken"),
                               ("lie_front", _lie_front, "get_up_front", "Liegen auf dem Bauch")):
    move(_name, [K(0.0, _lie()), K(0.8, _lie(2.5)), K(1.6, _lie())], fps=5, loop=True, belt="floor", next=_up, label=_lab)

# up from the back: curl, sit, squat, stand
UB_X = 0.04
UB_CURL = _body(0.0, 0.155, 72.0, chest=46.0, head=22.0, yaw=-16.0, chest_yaw=-24.0, head_yaw=-16.0,
                foot_L=dict(x=0.46, y=0.13, yaw=4.0, pole=(0.3, 0.2, 1.0)), foot_R=dict(x=0.52, y=-0.14, yaw=-12.0, pole=(0.3, -0.2, 1.0)),
                hand_L=dict(x=0.16, y=0.10, z=0.62, pole=(-0.2, 1.0, -0.4), twist=0.0),
                hand_R=dict(x=-0.42, y=-0.42, z=0.10, pole=(-1.0, -0.4, 0.3), twist=0.0))
UB_SIT = _body(0.05, 0.235, 28.0, chest=4.0, head=-4.0, yaw=-22.0, chest_yaw=-30.0,
               foot_L=dict(x=0.44, y=0.11, yaw=0.0, pole=(0.5, 0.1, 1.0)), foot_R=dict(x=0.26, y=-0.14, yaw=-20.0, pole=(0.5, -0.4, 1.0)),
               hand_L=dict(x=0.46, y=0.08, z=0.66, pole=(-0.3, 0.8, -0.8), twist=0.0),
               hand_R=dict(x=-0.20, y=-0.40, z=0.105, pole=(-1.0, -0.3, 0.2), twist=0.0))
UB_SQUAT = _body(0.10, 0.44, -14.0, chest=-34.0, head=-10.0, yaw=-28.0, chest_yaw=-36.0,
                 foot_L=dict(x=0.45, y=0.09, yaw=-4.0, pole=(1.0, 0.1, 0.4)),
                 foot_R=dict(x=-0.08, y=-0.13, z=0.15, pitch=24.0, yaw=-30.0, pole=(0.9, -0.4, 0.3)),
                 hand_L=dict(x=0.52, y=0.06, z=0.72, pole=(-0.3, 0.8, -0.8), twist=0.0),
                 hand_R=dict(x=0.06, y=-0.34, z=0.36, pole=(-1.0, -0.4, 0.2), twist=0.0))
UB_RISE = guard(_body(0.06, 0.70, -8.0, chest=-18.0, head=-4.0, yaw=-32.0, chest_yaw=-40.0,
                      foot_L=dict(x=0.46), foot_R=dict(x=-0.38, pole=(0.7, -0.7, 0.1))))
move("get_up_back",
     [K(0.0, LIE_BACK), K(0.12, UB_CURL), K(0.22, UB_SIT), K(0.35, UB_SQUAT), K(0.47, _rooted(UB_RISE, UB_X)),
      K(0.60, P(S, root=dict(x=UB_X)))],
     belt="floor", label="Aufstehen vom Rücken")

# up from the stomach: push up, one foot forward, kneel, stand
UF_X = -0.15
UF_HANDS = P(LIE_FRONT, hips=dict(z=0.215), chest=tilt(-13.0, -80.0), head=tilt(-56.0, -66.0),
             foot_L=dict(z=0.19, pitch=104.0), foot_R=dict(z=0.19, pitch=104.0),
             hand_L=dict(x=0.62, y=0.32, z=0.095), hand_R=dict(x=0.52, y=-0.38, z=0.095))
UF_PUSH = _body(-0.04, 0.300, -76.0, chest=-58.0, head=-30.0, yaw=-10.0, chest_yaw=-14.0, head_yaw=-30.0,
                foot_L=dict(_ON_TOES, x=-0.87, y=0.14, yaw=0.0, pole=(0.3, 0.1, -1.0)),
                foot_R=dict(_ON_TOES, x=-0.89, y=-0.13, yaw=0.0, pole=(0.3, -0.1, -1.0)),
                hand_L=dict(x=0.46, y=0.26, z=0.105, pole=(-1.0, 0.8, 0.4), twist=0.0),
                hand_R=dict(x=0.42, y=-0.28, z=0.105, pole=(-1.0, -0.8, 0.4), twist=0.0))
UF_DRAW = _body(-0.10, 0.39, -66.0, chest=-56.0, head=-22.0, yaw=-14.0, chest_yaw=-18.0, head_yaw=-24.0,
                foot_L=dict(x=-0.44, y=0.24, z=0.20, pitch=40.0, yaw=0.0, toe=0.0, pole=(0.7, 0.9, 0.0)),
                foot_R=dict(_ON_TOES, x=-0.86, y=-0.13, yaw=0.0, pole=(0.4, -0.1, -1.0)),
                hand_L=dict(x=0.42, y=0.25, z=0.12, pole=(-1.0, 0.8, 0.3), twist=0.0),
                hand_R=dict(x=0.38, y=-0.28, z=0.11, pole=(-1.0, -0.8, 0.3), twist=0.0))
UF_FOUR = _body(-0.15, 0.49, -56.0, chest=-54.0, head=-16.0, yaw=-18.0, chest_yaw=-22.0, head_yaw=-20.0,
                foot_L=dict(x=0.00, y=0.14, z=0.14, pitch=10.0, yaw=0.0, pole=(1.0, 0.5, 0.6)),
                foot_R=dict(_ON_TOES, x=-0.80, y=-0.14, yaw=0.0, pole=(0.5, -0.1, -1.0)),
                hand_L=dict(x=0.36, y=0.24, z=0.20, pole=(-1.0, 0.8, 0.2), twist=0.0),
                hand_R=dict(x=0.32, y=-0.28, z=0.13, pole=(-1.0, -0.8, 0.2), twist=0.0))
UF_KNEEL = _body(-0.14, 0.585, -14.0, chest=-28.0, head=-8.0, yaw=-22.0, chest_yaw=-30.0,
                 foot_L=dict(x=0.26, y=0.10, yaw=0.0, pole=(1.0, 0.1, 0.3)),
                 foot_R=dict(_ON_TOES, x=-0.60, y=-0.14, yaw=-10.0, pole=(0.55, -0.1, -1.0)),
                 hand_L=dict(x=0.26, y=0.06, z=0.74, pole=(-0.3, 0.8, -0.8), twist=0.0),
                 hand_R=dict(x=0.02, y=-0.28, z=0.62, pole=(-1.0, -0.4, 0.0), twist=0.0))
UF_RISE = guard(_body(-0.13, 0.76, -5.0, chest=-14.0, head=-4.0, yaw=-32.0, chest_yaw=-40.0,
                      foot_L=dict(x=0.27), foot_R=dict(x=-0.57, pitch=14.0, pole=(0.7, -0.7, 0.0))))
move("get_up_front",
     [K(0.0, LIE_FRONT), K(0.05, UF_HANDS), K(0.10, UF_PUSH), K(0.17, UF_DRAW), K(0.24, UF_FOUR), K(0.36, UF_KNEEL), K(0.48, _rooted(UF_RISE, UF_X)),
      K(0.60, P(S, root=dict(x=UF_X)))],
     belt="floor", label="Aufstehen vom Bauch")

# ---------------------------------------------------------------------------
# before and after a fight: standing upright, the bow, stepping into the
# stance and out of it.  `stand` is the resting pose between them.
# ---------------------------------------------------------------------------
STAND = P(hips=dict(x=0.0, z=0.925, yaw=-16.0), chest=dict(yaw=-22.0, pitch=0.0), head=dict(yaw=-10.0, pitch=2.0),
          hand_L=dict(x=0.06, y=0.27, z=0.915, pole=(-1.0, 0.4, 0.0)),
          hand_R=dict(x=0.02, y=-0.27, z=0.915, pole=(-1.0, -0.4, 0.0)),
          foot_L=dict(x=0.02, y=0.085, yaw=-4.0), foot_R=dict(x=-0.02, y=-0.085, yaw=-22.0))
stand_on(STAND, "L")
move("stand", [K(0.0, STAND), K(0.2, STAND)], fps=5, loop=True, label="Aufrecht stehen")


def _bow(lean, back):
    """Straight back, bent at the hips, the hands slide down the thighs."""
    k = lean / 38.0
    p = P(STAND, hips=dict(x=-back, yaw=-10.0 - 6.0 * (1.0 - k), pitch=lean * 0.72),
          chest=dict(yaw=-14.0 - 8.0 * (1.0 - k), pitch=lean), head=dict(yaw=-8.0, pitch=lean + 6.0 * k))
    stand_on(p, "L")
    arm_at(p, "L", 0.02 + 0.03 * k, 0.03, -0.535, pole=(-1.0, 0.4, 0.0))
    arm_at(p, "R", 0.02 + 0.03 * k, -0.03, -0.535, pole=(-1.0, -0.4, 0.0))
    return p


move("bow",
     [K(0.0, STAND), K(0.30, _bow(36.0, 0.085)), K(0.40, _bow(38.0, 0.09)), K(0.50, _bow(36.0, 0.085)), K(0.80, STAND)],
     label="Verbeugung")

_READY1 = P(STAND, hips=dict(x=0.05, z=0.955, yaw=-24.0), chest=dict(yaw=-32.0),
            foot_L=dict(x=0.24, z=0.135, pitch=-8.0, yaw=-5.0), foot_R=dict(yaw=-32.0))
arm_at(_READY1, "L", 0.20, 0.02, -0.30, pole=(-0.6, 0.6, -0.8))
arm_at(_READY1, "R", 0.16, -0.02, -0.42, pole=(-1.0, -0.4, -0.2))
_READY2 = P(S, hips=dict(x=0.06, z=0.915, yaw=-30.0), chest=dict(yaw=-40.0),
            foot_R=dict(x=-0.20, z=0.12, pitch=12.0, yaw=-42.0))
guard(_READY2, lift=-0.05)
move("ready", [K(0.0, STAND), K(0.10, _READY1), K(0.20, _READY2), K(0.30, S)], label="In die Grundstellung")
move("stand_up", [K(0.0, S), K(0.10, _READY2), K(0.20, _READY1), K(0.30, STAND)], label="Aus der Grundstellung")

# ---------------------------------------------------------------------------
# referee: faces the camera, signals to the right of the picture (the game
# mirrors him for the other side).  The last frame is held.
# ---------------------------------------------------------------------------
REF = P(root=dict(yaw=-90.0), hips=dict(z=0.915), chest=dict(pitch=0.0), head=dict(pitch=2.0),
        hand_L=dict(x=0.03, y=0.30, z=0.92, pole=(-0.6, 1.0, 0.0)),
        hand_R=dict(x=0.03, y=-0.30, z=0.92, pole=(-0.6, -1.0, 0.0)),
        foot_L=dict(y=0.17, yaw=16.0, pole=(1.0, 0.3, 0.0)), foot_R=dict(y=-0.17, yaw=-16.0, pole=(1.0, -0.3, 0.0)))
REF["hips"]["z"] = 0.966
move("ref_stand", [K(0.0, REF), K(0.2, REF)], fps=5, loop=True, label="Schiedsrichter")


def _signal(elev, over=1.4, azim=88.0):
    p = P(REF, chest=dict(roll=-3.0), head=dict(yaw=24.0))
    arm_to(p, "L", elev=elev, azim=azim, over=over, pole=(-0.4, 0.3, -1.0))
    arm_at(p, "R", 0.05, -0.05, -0.52, pole=(-0.6, -1.0, 0.0))
    return p


move("ref_half", [K(0.0, REF), K(0.10, _signal(-35.0, 0.80, 70.0)), K(0.22, _signal(2.0)), K(0.25, _signal(0.0)), K(0.30, _signal(0.0))],
     label="Schiedsrichter: halber Punkt")
move("ref_full", [K(0.0, REF), K(0.10, _signal(-10.0, 0.74, 66.0)), K(0.22, _signal(57.0)), K(0.25, _signal(54.0)), K(0.30, _signal(54.0))],
     label="Schiedsrichter: voller Punkt")

BY_NAME = {m.name: m for m in MOVES}
