"""Pose library and move (animation) definitions.

All numbers are metres / degrees in the fighter's root frame (see kk_pose).
The fighter looks to the right (+X); the camera sees his right side.

Style: classic "stiff" karate.  The fighter stands upright in a wide stance
with straight legs, every technique goes through one or two short transition
poses (chamber) into a fully locked hit pose that is held, and returns the
same way.  Striking arms and legs are straight, the torso stays rigid.
"""
import math

from mathutils import Vector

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
# kicks with the rear (right) leg: stand up tall on the locked left leg, lift
# the knee, then lock the leg out; the torso leans back as one rigid piece
# ---------------------------------------------------------------------------
def _on_one_leg(lean, hips_yaw, chest_yaw, support_yaw=6.0, hips_x=0.30):
    return P(S, hips=dict(x=hips_x, z=0.972, yaw=hips_yaw, pitch=-lean * 0.8), chest=dict(yaw=chest_yaw, pitch=-lean),
             head=dict(yaw=-10.0, pitch=-lean * 0.3), foot_L=dict(yaw=support_yaw))


# knee up, foot hanging below it
CHAMBER = guard(leg_to(_on_one_leg(0.0, -18.0, -28.0), "R", elev=-64.0, over=0.74,
                       pitch=25.0, yaw=0.0, toe=0.0, pole=(1.0, -0.15, 0.3)))


def _half(elev, lean, hips_yaw, chest_yaw):
    """Leg half way out, the torso starts to lean back."""
    p = _on_one_leg(lean, hips_yaw, chest_yaw, hips_x=0.31)
    leg_to(p, "R", elev=elev, over=0.90, flex=40.0, yaw=0.0, toe=-10.0, pole=(0.3, -0.1, 1.0))
    arm_at(p, "L", 0.36, -0.10, -0.02, pole=(-0.3, 0.5, -1.0))
    arm_at(p, "R", 0.05, -0.04, -0.36, pole=(-1.0, -0.4, -0.2))
    return p


def _kick(elev, lean, hips_yaw, chest_yaw, arm_L, arm_R=None, support_yaw=8.0, flex=55.0, head_pitch=None):
    p = _on_one_leg(lean, hips_yaw, chest_yaw, support_yaw=support_yaw, hips_x=0.32)
    if head_pitch is not None:
        p["head"]["pitch"] = head_pitch
    leg_to(p, "R", elev=elev, flex=flex, yaw=0.0, toe=-26.0, pole=(-0.1, -0.15, 1.0))
    arm_to(p, "L", elev=arm_L, azim=-6.0, pole=(-0.2, 0.5, -1.0))          # lead arm locked, pointing at the target
    if arm_R is None:
        arm_at(p, "R", -0.08, -0.05, -0.35, pole=(-1.0, -0.4, -0.2))      # rear fist behind the hip
    else:
        arm_to(p, "R", elev=arm_R, azim=-172.0, pole=(-0.3, -1.0, 0.3))    # rear arm locked, held back
    return p


FK_HALF = _half(-18.0, 9.0, -12.0, -22.0)
FK_KICK = _kick(3.0, 19.0, -8.0, -18.0, arm_L=12.0)
FK_KICK2 = _kick(2.0, 20.0, -8.0, -18.0, arm_L=12.0)
move("front_kick",
     [K(0.0, S), K(0.10, CHAMBER), K(0.15, FK_HALF), K(0.25, FK_KICK), K(0.40, FK_KICK2), K(0.50, FK_HALF),
      K(0.55, CHAMBER), K(0.70, S)],
     strike=dict(limb="ball_R", t=(0.25, 0.40)), label="Fußstoß vorwärts")

HK_HALF = _half(18.0, 24.0, -5.0, -12.0)
HK_KICK = _kick(50.0, 38.0, 6.0, 0.0, arm_L=32.0, arm_R=-46.0, support_yaw=20.0, head_pitch=-12.0)
HK_KICK2 = _kick(49.0, 39.0, 6.0, 0.0, arm_L=32.0, arm_R=-46.0, support_yaw=20.0, head_pitch=-12.0)
move("high_kick",
     [K(0.0, S), K(0.10, CHAMBER), K(0.15, HK_HALF), K(0.25, HK_KICK), K(0.40, HK_KICK2), K(0.50, HK_HALF),
      K(0.55, CHAMBER), K(0.70, S)],
     strike=dict(limb="ball_R", t=(0.25, 0.40)), label="Hoher Fußstoß")


def _low_kick(elev, lean):
    p = _on_one_leg(lean, -12.0, -22.0, hips_x=0.30)
    leg_to(p, "R", elev=elev, flex=50.0, yaw=0.0, toe=-22.0, pole=(-0.1, -0.15, 1.0))
    return guard(p)


LK_KICK = _low_kick(-32.0, 7.0)
LK_KICK2 = _low_kick(-33.0, 8.0)
move("low_kick", [K(0.0, S), K(0.10, CHAMBER), K(0.20, LK_KICK), K(0.35, LK_KICK2), K(0.45, CHAMBER), K(0.60, S)],
     strike=dict(limb="ball_R", t=(0.20, 0.35)), label="Tiefer Fußstoß")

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
move("turn_high_kick",
     [K(0.0, S), K(0.10, FRONTAL), K(0.20, mirror(CHAMBER)), K(0.25, mirror(HK_HALF)), K(0.35, mirror(HK_KICK)),
      K(0.50, mirror(HK_KICK2)), K(0.60, mirror(HK_HALF)), K(0.65, mirror(CHAMBER)), K(0.80, mirror(S))],
     turn=True, strike=dict(limb="ball_L", t=(0.35, 0.50)), label="Drehung + hoher Fußstoß")

# spinning kick: full 360 degree spin on the leading foot, the kicking leg is
# locked from the moment it leaves the floor, the torso leans far away -------------
_sk1 = world_feet(
    fists_in(P(S, root=dict(x=0.12, yaw=-80.0), hips=dict(x=0.0, y=0.0, z=0.90, yaw=0.0, pitch=2.0),
               chest=dict(yaw=-12.0, pitch=4.0), head=dict(yaw=-65.0, pitch=4.0))),
    L=dict(x=FRONT_X - 0.12, y=0.07, yaw=-90.0, pitch=10.0), R=dict(x=-0.22 - 0.12, y=-0.16, yaw=-110.0, pitch=30.0))
_sk2 = world_feet(
    P(S, root=dict(x=0.30, yaw=-200.0), hips=dict(x=0.0, y=-0.02, z=0.945, yaw=0.0, pitch=14.0, roll=-10.0),
      chest=dict(yaw=-10.0, pitch=28.0, roll=-14.0), head=dict(yaw=-95.0, pitch=5.0),
      hand_L=dict(x=0.26, y=0.16, z=1.16), hand_R=dict(x=0.26, y=-0.10, z=1.22, pole=(-0.3, -0.5, -1.0)),
      foot_R=dict(pitch=25.0, yaw=0.0, roll=-30.0, pole=(0.6, -0.6, 0.6))),
    L=dict(x=FRONT_X - 0.30, y=0.05, yaw=-195.0, pitch=12.0, pole=(1.0, 0.1, 0.0)))
leg_to(_sk2, "R", elev=-44.0, azim=-160.0, over=1.15)


def _sk_kick(root_yaw, elev, azim, foot_yaw):
    p = world_feet(
        P(S, root=dict(x=0.34, yaw=root_yaw), hips=dict(x=0.0, y=0.05, z=0.96, yaw=0.0, pitch=0.0, roll=-36.0),
          chest=dict(yaw=8.0, pitch=4.0, roll=-56.0), head=dict(yaw=-80.0, pitch=0.0, roll=-14.0),
          foot_R=dict(yaw=0.0, pitch=10.0, roll=-125.0, pole=(0.25, -0.2, 1.0))),
        L=dict(x=FRONT_X - 0.34, y=0.04, yaw=foot_yaw, pitch=0.0, pole=(1.0, 0.1, 0.0)))
    leg_to(p, "R", elev=elev, azim=azim)
    arm_to(p, "R", elev=22.0, azim=-70.0, pole=(-0.3, -0.5, -1.0))      # along the kicking leg
    arm_to(p, "L", elev=-20.0, azim=100.0, pole=(-0.3, 0.5, -1.0))      # counterweight
    return p


_sk3 = _sk_kick(-268.0, 38.0, -92.0, -250.0)
_sk4 = _sk_kick(-274.0, 37.0, -86.0, -254.0)
_TURNED = dict(root=dict(yaw=-360.0))
move("spin_side_kick",
     [K(0.0, S), K(0.10, _sk1), K(0.20, _sk2), K(0.30, _sk3), K(0.45, _sk4), K(0.55, P(HK_HALF, **_TURNED)),
      K(0.60, P(CHAMBER, **_TURNED)), K(0.75, P(S, **_TURNED))],
     strike=dict(limb="heel_R", t=(0.30, 0.45)), label="Gedrehter Seitstoß zum Kopf")

# ---------------------------------------------------------------------------
# headbutt: the whole body tips forward like a plank, arms locked back
# ---------------------------------------------------------------------------
def _headbutt(pitch, hips_x):
    p = P(S, hips=dict(x=hips_x, z=0.80, yaw=-8.0, pitch=pitch * 0.7), chest=dict(yaw=-6.0, pitch=pitch),
          head=dict(yaw=-4.0, pitch=pitch * 0.72),
          foot_L=dict(x=0.80, yaw=0.0, pole=(1.0, 0.1, 0.3)), foot_R=dict(x=-0.14, yaw=-30.0, pitch=30.0))
    arm_to(p, "L", elev=-28.0, azim=168.0, pole=(-0.2, 1.0, 0.3))
    arm_to(p, "R", elev=-28.0, azim=-168.0, pole=(-0.2, -1.0, 0.3))
    return p


HB_HIT = _headbutt(46.0, 0.36)
HB_HIT2 = _headbutt(45.0, 0.355)
move("headbutt", [K(0.0, S), K(0.10, PRE), K(0.20, HB_HIT), K(0.35, HB_HIT2), K(0.45, PRE), K(0.55, S)],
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
     feet="local", air=(0.15, 0.65, 0.75, 0.0), label="Sprung")


def _fly(elev, lean):
    """Flying kick: body laid back in one line with the locked leg, the other
    leg tucked under, lead arm locked forward."""
    p = P(S, hips=dict(x=0.0, z=0.98, yaw=4.0, pitch=-lean * 0.8), chest=dict(yaw=-8.0, pitch=-lean),
          head=dict(yaw=-8.0, pitch=-lean * 0.3),
          foot_R=dict(toe=-26.0, yaw=0.0, pole=(-0.1, -0.15, 1.0)),
          foot_L=dict(x=-0.04, y=0.11, z=0.64, pitch=42.0, yaw=0.0, pole=(1.0, 0.2, -0.15)),
          hand_L=dict(pole=(-0.2, 0.5, -1.0)), hand_R=dict(pole=(-1.0, -0.4, -0.2)))
    leg_to(p, "R", elev=elev, flex=55.0)
    arm_to(p, "L", elev=-3.0, azim=-8.0)
    arm_at(p, "R", 0.10, -0.04, -0.26)
    return p


JK_FLY = _fly(2.0, 44.0)
JK_FLY2 = _fly(1.0, 45.0)
move("jump_kick",
     [K(0.0, S), K(0.10, CROUCH), K(0.15, TAKEOFF), K(0.25, J_TUCK), K(0.35, JK_FLY), K(0.50, JK_FLY2), K(0.60, J_TUCK2),
      K(0.70, J_DOWN), K(0.77, LAND), K(0.90, S)],
     feet="local", air=(0.15, 0.70, 0.64, 0.60), strike=dict(limb="ball_R", t=(0.35, 0.50)), label="Sprungtritt")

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
