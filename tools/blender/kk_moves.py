"""Pose library and move (animation) definitions.

All numbers are metres / degrees in the fighter's root frame (see kk_pose).
The fighter looks to the right (+X); the camera sees his right side.
"""
from mathutils import Vector

from kk_anim import K, Move
from kk_pose import P, mirror, planted_z, root_matrix

# ---------------------------------------------------------------------------
# Fighting stance (kamae): left leg leads, chest turned towards the camera.
# ---------------------------------------------------------------------------
STANCE = P(
    hips=dict(x=0.0, y=0.0, z=0.865, yaw=-38.0, pitch=2.0, roll=0.0),
    chest=dict(yaw=-48.0, pitch=7.0, roll=0.0),
    head=dict(yaw=-14.0, pitch=4.0, roll=0.0),
    hand_L=dict(x=0.40, y=0.07, z=1.22, pole=(-0.3, 0.5, -1.0), twist=0.0),
    hand_R=dict(x=0.17, y=-0.16, z=1.04, pole=(-0.8, -0.5, -0.6), twist=0.0),
    foot_L=dict(x=0.29, y=0.10, yaw=-6.0, pole=(1.0, 0.05, 0.0)),
    foot_R=dict(x=-0.33, y=-0.15, yaw=-52.0, pole=(0.62, -0.78, 0.0)),
)
S = STANCE
FOOT_L_W = dict(x=0.29, y=0.10, yaw=-6.0)       # stance feet in stage space
FOOT_R_W = dict(x=-0.33, y=-0.15, yaw=-52.0)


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


MOVES = []


def move(*a, **kw):
    m = Move(*a, **kw)
    MOVES.append(m)
    return m


# ---------------------------------------------------------------------------
# idle + walking
# ---------------------------------------------------------------------------
_breath = P(S, hips=dict(z=0.851, x=0.006), chest=dict(pitch=8.8), head=dict(pitch=5.0),
            hand_L=dict(x=0.392, z=1.202), hand_R=dict(x=0.175, z=1.028))
move("idle", [K(0.0, S), K(0.8, _breath), K(1.6, S)], fps=10, loop=True, label="Kamae")

_wf = [
    P(S, root=dict(x=0.10), hips=dict(z=0.872), foot_L=dict(x=0.39, z=0.165, pitch=-10.0), foot_R=dict(x=-0.43, pitch=10.0),
      hand_L=dict(x=0.41, z=1.23), hand_R=dict(x=0.16, z=1.05)),
    P(S, root=dict(x=0.20), hips=dict(z=0.835, x=0.01), foot_L=dict(x=0.49), foot_R=dict(x=-0.53, pitch=30.0),
      hand_L=dict(x=0.39, z=1.21)),
    P(S, root=dict(x=0.30), hips=dict(z=0.868), foot_L=dict(x=0.39), foot_R=dict(x=-0.43, z=0.175, pitch=28.0),
      hand_R=dict(x=0.18, z=1.03)),
    P(S, root=dict(x=0.40)),
]
move("walk_forward", [K(0.0, S), K(0.125, _wf[0]), K(0.25, _wf[1]), K(0.375, _wf[2]), K(0.5, _wf[3])],
     loop=True, label="Vorwärts")

_wb = [
    P(S, root=dict(x=-0.10), hips=dict(z=0.872), foot_R=dict(x=-0.43, z=0.165, pitch=22.0), foot_L=dict(x=0.39),
      hand_L=dict(x=0.39, z=1.23)),
    P(S, root=dict(x=-0.20), hips=dict(z=0.835, x=-0.01), foot_R=dict(x=-0.53), foot_L=dict(x=0.49)),
    P(S, root=dict(x=-0.30), hips=dict(z=0.868), foot_L=dict(x=0.39, z=0.16, pitch=12.0), foot_R=dict(x=-0.43),
      hand_R=dict(x=0.16, z=1.05)),
    P(S, root=dict(x=-0.40)),
]
move("walk_backward", [K(0.0, S), K(0.125, _wb[0]), K(0.25, _wb[1]), K(0.375, _wb[2]), K(0.5, _wb[3])],
     loop=True, label="Rückwärts")

# ---------------------------------------------------------------------------
# punches
# ---------------------------------------------------------------------------
PUNCH_WIND = P(S, hips=dict(yaw=-46.0, x=-0.02), chest=dict(yaw=-60.0, pitch=5.0),
               hand_R=dict(x=-0.02, y=-0.25, z=1.02, pole=(-1.0, -0.3, -0.2)),
               hand_L=dict(x=0.44, y=0.05, z=1.27))
PUNCH_HEAD = P(S, hips=dict(yaw=-2.0, x=0.09, z=0.85, pitch=4.0), chest=dict(yaw=24.0, pitch=9.0),
               head=dict(yaw=-6.0, pitch=3.0),
               hand_R=dict(x=0.72, y=-0.04, z=1.47, pole=(0.0, -0.4, -1.0), twist=-90.0),
               hand_L=dict(x=0.10, y=0.23, z=1.03, pole=(-1.0, 0.4, -0.2)),
               foot_R=dict(pitch=28.0, yaw=-25.0))
PUNCH_HEAD2 = P(PUNCH_HEAD, hand_R=dict(x=0.70, z=1.465), hips=dict(x=0.085))
PUNCH_BODY = P(PUNCH_HEAD, hips=dict(z=0.80, x=0.10), chest=dict(yaw=24.0, pitch=15.0),
               hand_R=dict(x=0.72, y=-0.04, z=1.08), hand_L=dict(z=0.98))
PUNCH_BODY2 = P(PUNCH_BODY, hand_R=dict(x=0.70), hips=dict(x=0.095))

move("punch_head", [K(0.0, S), K(0.09, PUNCH_WIND), K(0.20, PUNCH_HEAD), K(0.30, PUNCH_HEAD2), K(0.52, S)],
     strike=dict(limb="fist_R", t=(0.17, 0.32)), label="Fauststoß zum Kopf")

KNEEL_WIND = P(S, hips=dict(x=0.02, z=0.68, yaw=-32.0, pitch=4.0), chest=dict(yaw=-48.0, pitch=12.0),
               hand_R=dict(x=-0.02, y=-0.25, z=0.86, pole=(-1.0, -0.3, -0.2)), hand_L=dict(x=0.42, y=0.06, z=1.08),
               foot_R=dict(pitch=40.0))
KNEEL_PUNCH = P(S, hips=dict(x=0.04, z=0.55, yaw=-5.0, pitch=2.0), chest=dict(yaw=22.0, pitch=14.0),
                head=dict(yaw=-6.0, pitch=0.0),
                foot_L=dict(x=0.33, y=0.11, pole=(1.0, 0.1, 0.3)),
                foot_R=dict(x=-0.46, y=-0.14, pitch=62.0, yaw=-10.0, pole=(0.55, -0.1, -1.0)),
                hand_R=dict(x=0.72, y=-0.05, z=1.03, pole=(0.0, -0.4, -1.0), twist=-90.0),
                hand_L=dict(x=0.10, y=0.23, z=0.76, pole=(-1.0, 0.4, -0.2)))
KNEEL_PUNCH2 = P(KNEEL_PUNCH, hand_R=dict(x=0.70), hips=dict(z=0.545))
move("kneel_punch", [K(0.0, S), K(0.12, KNEEL_WIND), K(0.25, KNEEL_PUNCH), K(0.36, KNEEL_PUNCH2), K(0.60, S)],
     strike=dict(limb="fist_R", t=(0.22, 0.38)), label="Kniestand + Fauststoß zum Bauch")

# ---------------------------------------------------------------------------
# kicks (rear / right leg)
# ---------------------------------------------------------------------------
FK_CHAMBER = P(S, hips=dict(x=0.10, z=0.90, yaw=-18.0, pitch=-2.0), chest=dict(yaw=-28.0, pitch=2.0),
               foot_R=dict(x=0.22, y=-0.10, z=0.62, pitch=35.0, yaw=0.0, pole=(1.0, -0.15, 0.5)),
               hand_L=dict(x=0.36, y=0.10, z=1.28), hand_R=dict(x=0.14, y=-0.22, z=1.08))
FK_KICK = P(S, hips=dict(x=0.15, z=0.90, yaw=-8.0, pitch=-10.0), chest=dict(yaw=-20.0, pitch=-10.0),
            head=dict(yaw=-10.0, pitch=2.0),
            foot_R=dict(x=0.95, y=-0.07, z=1.03, pitch=-48.0, toe=-30.0, yaw=0.0, pole=(0.0, -0.1, 1.0)),
            foot_L=dict(yaw=8.0),
            hand_L=dict(x=0.30, y=0.12, z=1.25), hand_R=dict(x=-0.08, y=-0.27, z=1.00, pole=(-1.0, -0.4, -0.3)))
FK_KICK2 = P(FK_KICK, foot_R=dict(x=0.93, z=1.02))
FK_BACK = P(FK_CHAMBER, foot_R=dict(x=0.24, z=0.58), hips=dict(x=0.08))
move("front_kick", [K(0.0, S), K(0.12, FK_CHAMBER), K(0.22, FK_KICK), K(0.30, FK_KICK2), K(0.42, FK_BACK), K(0.60, S)],
     strike=dict(limb="ball_R", t=(0.19, 0.32)), label="Fußstoß vorwärts")

HK_CHAMBER = P(S, hips=dict(x=0.10, z=0.92, yaw=-5.0, pitch=-6.0), chest=dict(yaw=-18.0, pitch=-6.0),
               foot_R=dict(x=0.20, y=-0.14, z=0.80, pitch=40.0, yaw=0.0, pole=(1.0, -0.2, 1.0)),
               hand_L=dict(x=0.34, y=0.10, z=1.30), hand_R=dict(x=0.10, y=-0.24, z=1.10))
HK_KICK = P(S, hips=dict(x=0.16, z=0.94, yaw=10.0, pitch=-22.0), chest=dict(yaw=0.0, pitch=-30.0),
            head=dict(yaw=-10.0, pitch=-6.0),
            foot_R=dict(x=0.74, y=-0.06, z=1.50, pitch=-70.0, toe=-25.0, yaw=0.0, pole=(-0.3, -0.2, 1.0)),
            foot_L=dict(yaw=22.0),
            hand_L=dict(x=0.20, y=0.14, z=1.22), hand_R=dict(x=-0.20, y=-0.26, z=0.95, pole=(-1.0, -0.5, 0.0)))
HK_KICK2 = P(HK_KICK, foot_R=dict(x=0.73, z=1.48))
HK_BACK = P(HK_CHAMBER, foot_R=dict(x=0.22, z=0.70), hips=dict(x=0.08, z=0.90))
move("high_kick", [K(0.0, S), K(0.12, HK_CHAMBER), K(0.24, HK_KICK), K(0.32, HK_KICK2), K(0.45, HK_BACK), K(0.64, S)],
     strike=dict(limb="ball_R", t=(0.21, 0.34)), label="Hoher Fußstoß")

LK_CHAMBER = P(S, hips=dict(x=0.08, z=0.84, yaw=-22.0), chest=dict(yaw=-34.0),
               foot_R=dict(x=0.10, y=-0.12, z=0.34, pitch=30.0, yaw=0.0, pole=(1.0, -0.2, 0.2)))
LK_KICK = P(S, hips=dict(x=0.13, z=0.80, yaw=-12.0, pitch=-4.0), chest=dict(yaw=-24.0, pitch=0.0),
            foot_R=dict(x=0.82, y=-0.06, z=0.30, pitch=-25.0, toe=-20.0, yaw=0.0, pole=(0.3, -0.1, 1.0)),
            hand_L=dict(x=0.34, y=0.10, z=1.20), hand_R=dict(x=0.0, y=-0.27, z=1.0, pole=(-1.0, -0.4, -0.3)))
LK_KICK2 = P(LK_KICK, foot_R=dict(x=0.80, z=0.29))
move("low_kick", [K(0.0, S), K(0.10, LK_CHAMBER), K(0.20, LK_KICK), K(0.27, LK_KICK2), K(0.46, S)],
     strike=dict(limb="ball_R", t=(0.17, 0.29)), label="Tiefer Fußstoß")

SW_SIDE = P(S, hips=dict(x=0.14, y=0.03, z=0.46, yaw=-40.0, pitch=6.0), chest=dict(yaw=-40.0, pitch=22.0),
            head=dict(yaw=-12.0, pitch=-5.0),
            foot_L=dict(x=0.29, y=0.10, pitch=35.0, pole=(1.0, 0.3, 0.3)),
            foot_R=dict(x=0.20, y=-0.78, z=0.10, pitch=-10.0, yaw=-80.0, pole=(0.3, -0.5, 1.0)),
            hand_L=dict(x=0.36, y=0.16, z=0.80), hand_R=dict(x=0.05, y=-0.30, z=0.62))
SW_FRONT = P(SW_SIDE, hips=dict(x=0.14, y=0.03, z=0.44, yaw=-10.0, pitch=0.0), chest=dict(yaw=-15.0, pitch=14.0),
             foot_R=dict(x=0.90, y=-0.10, z=0.11, pitch=-25.0, yaw=-10.0, pole=(0.0, -0.3, 1.0)),
             hand_L=dict(x=0.38, y=0.14, z=0.82), hand_R=dict(x=-0.10, y=-0.30, z=0.56))
SW_FOLLOW = P(SW_FRONT, hips=dict(yaw=2.0), foot_R=dict(x=0.86, y=0.16, z=0.11, yaw=18.0))
SW_BACK = P(S, hips=dict(x=0.06, z=0.58, yaw=-32.0, pitch=6.0), chest=dict(yaw=-44.0, pitch=18.0),
            foot_L=dict(pitch=12.0), foot_R=dict(x=-0.26, y=-0.18, pitch=30.0),
            hand_L=dict(x=0.38, y=0.10, z=0.95), hand_R=dict(x=0.14, y=-0.20, z=0.78))
move("leg_sweep", [K(0.0, S), K(0.14, SW_SIDE), K(0.26, SW_FRONT), K(0.34, SW_FOLLOW), K(0.50, SW_BACK), K(0.68, S)],
     strike=dict(limb="ball_R", t=(0.22, 0.36)), label="Fußfeger")

# ---------------------------------------------------------------------------
# turning moves: end in the mirrored stance (the game flips the facing)
# ---------------------------------------------------------------------------
def _turn_mid(**kw):
    p = P(S, root=dict(yaw=-90.0), hips=dict(yaw=0.0, z=0.85, x=0.0), chest=dict(yaw=6.0, pitch=6.0),
          head=dict(yaw=-62.0, pitch=4.0),
          hand_L=dict(x=0.06, y=0.25, z=1.03, pole=(-1.0, 0.4, -0.2)),
          hand_R=dict(x=0.30, y=-0.12, z=1.24, pole=(-0.3, -0.5, -1.0)), **kw)
    p["foot_L"]["pole"] = (1.0, 0.45, 0.0)
    p["foot_R"]["pole"] = (1.0, -0.45, 0.0)
    return world_feet(p, L=dict(x=0.31, y=-0.02, yaw=-67.0, pitch=14.0), R=dict(x=-0.31, y=-0.03, yaw=-113.0, pitch=14.0))


move("turn_punch_head",
     [K(0.0, S), K(0.14, _turn_mid()), K(0.27, mirror(PUNCH_HEAD)), K(0.37, mirror(PUNCH_HEAD2)), K(0.58, mirror(S))],
     turn=True, strike=dict(limb="fist_L", t=(0.24, 0.39)), label="Drehung + Fauststoß zum Kopf")
move("turn_punch_body",
     [K(0.0, S), K(0.14, _turn_mid()), K(0.27, mirror(PUNCH_BODY)), K(0.37, mirror(PUNCH_BODY2)), K(0.58, mirror(S))],
     turn=True, strike=dict(limb="fist_L", t=(0.24, 0.39)), label="Drehung + Fauststoß zum Bauch")
move("turn_high_kick",
     [K(0.0, S), K(0.15, _turn_mid()), K(0.28, mirror(HK_CHAMBER)), K(0.40, mirror(HK_KICK)), K(0.48, mirror(HK_KICK2)),
      K(0.61, mirror(HK_BACK)), K(0.80, mirror(S))],
     turn=True, strike=dict(limb="ball_L", t=(0.37, 0.50)), label="Drehung + hoher Fußstoß")

# spinning side kick: full 360 degree spin on the leading foot ------------------
_sk1 = world_feet(
    P(S, root=dict(x=0.14, yaw=-80.0), hips=dict(x=0.0, y=0.0, z=0.87, yaw=0.0, pitch=3.0),
      chest=dict(yaw=-12.0, pitch=8.0), head=dict(yaw=-65.0, pitch=4.0),
      hand_L=dict(x=0.26, y=0.14, z=1.18), hand_R=dict(x=0.24, y=-0.14, z=1.15, pole=(-0.3, -0.5, -1.0))),
    L=dict(x=0.27 - 0.14, y=0.06, yaw=-90.0, pitch=12.0), R=dict(x=-0.25 - 0.14, y=-0.18, yaw=-110.0, pitch=30.0))
_sk2 = world_feet(
    P(S, root=dict(x=0.24, yaw=-200.0), hips=dict(x=0.0, y=-0.02, z=0.90, yaw=0.0, pitch=0.0, roll=-10.0),
      chest=dict(yaw=-10.0, pitch=12.0, roll=-14.0), head=dict(yaw=-95.0, pitch=5.0),
      hand_L=dict(x=0.26, y=0.16, z=1.16), hand_R=dict(x=0.26, y=-0.10, z=1.22, pole=(-0.3, -0.5, -1.0)),
      foot_R=dict(x=0.10, y=-0.22, z=0.62, pitch=20.0, yaw=0.0, roll=-30.0, pole=(0.6, -0.6, 0.6))),
    L=dict(x=0.02, y=0.04, yaw=-195.0, pitch=14.0, pole=(1.0, 0.1, 0.0)))
_sk3 = world_feet(
    P(S, root=dict(x=0.24, yaw=-268.0), hips=dict(x=0.0, y=0.05, z=0.93, yaw=0.0, pitch=0.0, roll=-28.0),
      chest=dict(yaw=8.0, pitch=4.0, roll=-42.0), head=dict(yaw=-80.0, pitch=0.0, roll=-8.0),
      hand_R=dict(x=0.26, y=-0.02, z=1.28, pole=(-0.3, -0.5, -1.0)), hand_L=dict(x=0.28, y=0.27, z=1.10),
      foot_R=dict(x=0.0, y=-0.66, z=1.50, yaw=0.0, pitch=10.0, roll=-125.0, pole=(0.25, -0.2, 1.0))),
    L=dict(x=0.01, y=0.03, yaw=-250.0, pitch=0.0, pole=(1.0, 0.1, 0.0)))
_sk4 = P(_sk3, root=dict(yaw=-274.0), foot_R=dict(y=-0.65, z=1.48))
world_feet(_sk4, L=dict(x=0.01, y=0.03, yaw=-254.0, pitch=0.0, pole=(1.0, 0.1, 0.0)))
_sk5 = world_feet(
    P(S, root=dict(x=0.16, yaw=-325.0), hips=dict(x=0.0, y=0.0, z=0.90, yaw=-10.0, roll=-8.0),
      chest=dict(yaw=-22.0, pitch=6.0, roll=-10.0), head=dict(yaw=-30.0, pitch=3.0),
      foot_R=dict(x=0.0, y=-0.26, z=0.50, pitch=25.0, yaw=-20.0, pole=(0.7, -0.6, 0.3))),
    L=dict(x=0.10, y=0.06, yaw=-325.0, pitch=8.0, pole=(1.0, 0.1, 0.0)))
move("spin_side_kick",
     [K(0.0, S), K(0.12, _sk1), K(0.23, _sk2), K(0.32, _sk3), K(0.40, _sk4), K(0.53, _sk5),
      K(0.70, P(S, root=dict(yaw=-360.0)))],
     strike=dict(limb="heel_R", t=(0.29, 0.42)), label="Gedrehter Seitstoß zum Kopf")

# ---------------------------------------------------------------------------
# headbutt
# ---------------------------------------------------------------------------
HB_WIND = P(S, hips=dict(x=-0.04, z=0.86, pitch=-4.0), chest=dict(pitch=-10.0, yaw=-30.0), head=dict(pitch=-18.0, yaw=-8.0),
            hand_L=dict(x=0.28, y=0.14, z=1.12), hand_R=dict(x=0.10, y=-0.22, z=1.0))
HB_HIT = P(S, hips=dict(x=0.22, z=0.80, yaw=-12.0, pitch=14.0), chest=dict(yaw=-10.0, pitch=42.0), head=dict(yaw=-5.0, pitch=28.0),
           hand_L=dict(x=0.05, y=0.27, z=0.95, pole=(-1.0, 0.3, 0.1)), hand_R=dict(x=-0.05, y=-0.28, z=0.92, pole=(-1.0, -0.3, 0.1)),
           foot_L=dict(x=0.42), foot_R=dict(pitch=30.0, yaw=-30.0))
HB_HIT2 = P(HB_HIT, hips=dict(x=0.21), chest=dict(pitch=40.0))
move("headbutt", [K(0.0, S), K(0.10, HB_WIND), K(0.21, HB_HIT), K(0.30, HB_HIT2), K(0.52, S)],
     strike=dict(limb="head", t=(0.18, 0.32)), label="Kopfstoß")

# ---------------------------------------------------------------------------
# jumps (feet are interpolated relative to the root, flight is ballistic)
# ---------------------------------------------------------------------------
CROUCH = P(S, hips=dict(z=0.70, pitch=8.0, yaw=-30.0), chest=dict(pitch=24.0, yaw=-36.0), head=dict(pitch=6.0),
           hand_L=dict(x=0.10, y=0.24, z=0.80, pole=(-1.0, 0.4, 0.2)), hand_R=dict(x=-0.16, y=-0.26, z=0.78, pole=(-1.0, -0.4, 0.2)),
           foot_R=dict(pitch=10.0))
TAKEOFF = P(S, hips=dict(z=0.97, pitch=0.0, yaw=-25.0), chest=dict(pitch=2.0, yaw=-30.0), head=dict(pitch=-4.0),
            hand_L=dict(x=0.34, y=0.20, z=1.55, pole=(-0.5, 0.6, -0.6)), hand_R=dict(x=0.26, y=-0.24, z=1.50, pole=(-0.5, -0.6, -0.6)),
            foot_L=dict(x=0.25, y=0.10, z=0.14, pitch=48.0), foot_R=dict(x=-0.25, y=-0.14, z=0.14, pitch=48.0, yaw=-30.0))
LAND = P(S, hips=dict(z=0.73, pitch=8.0), chest=dict(pitch=24.0), head=dict(pitch=2.0),
         hand_L=dict(x=0.42, y=0.10, z=1.02), hand_R=dict(x=0.22, y=-0.20, z=0.92))

J_APEX = P(S, hips=dict(z=0.98, pitch=8.0, yaw=-25.0), chest=dict(pitch=18.0, yaw=-30.0), head=dict(pitch=6.0),
           foot_L=dict(x=0.16, y=0.10, z=0.55, pitch=25.0, pole=(1.0, 0.15, 0.6)),
           foot_R=dict(x=-0.02, y=-0.13, z=0.52, pitch=30.0, yaw=-20.0, pole=(1.0, -0.3, 0.5)),
           hand_L=dict(x=0.38, y=0.12, z=1.38), hand_R=dict(x=0.22, y=-0.22, z=1.20))
J_DOWN = P(S, hips=dict(z=0.97), chest=dict(pitch=10.0),
           foot_L=dict(z=0.14, pitch=30.0), foot_R=dict(z=0.14, pitch=30.0),
           hand_L=dict(x=0.40, y=0.12, z=1.30), hand_R=dict(x=0.20, y=-0.22, z=1.12))
move("jump", [K(0.0, S), K(0.09, CROUCH), K(0.16, TAKEOFF), K(0.38, J_APEX), K(0.56, J_DOWN), K(0.66, LAND), K(0.82, S)],
     feet="local", air=(0.13, 0.63, 0.70, 0.0), label="Sprung")

JK_CHAMBER = P(S, hips=dict(z=0.98, yaw=-10.0, pitch=-5.0), chest=dict(yaw=-20.0, pitch=0.0),
               foot_R=dict(x=0.20, y=-0.10, z=0.72, pitch=30.0, yaw=0.0, pole=(1.0, -0.1, 0.8)),
               foot_L=dict(x=-0.05, y=0.10, z=0.58, pitch=30.0, pole=(1.0, 0.2, 0.2)),
               hand_L=dict(x=0.36, y=0.12, z=1.36), hand_R=dict(x=0.12, y=-0.24, z=1.18))
JK_KICK = P(S, hips=dict(x=0.0, z=0.98, yaw=5.0, pitch=-14.0), chest=dict(yaw=-12.0, pitch=-16.0), head=dict(pitch=-2.0),
            foot_R=dict(x=0.82, y=-0.05, z=0.98, pitch=-40.0, toe=-25.0, yaw=0.0, pole=(0.0, -0.1, 1.0)),
            foot_L=dict(x=0.02, y=0.10, z=0.56, pitch=35.0, pole=(1.0, 0.2, 0.3)),
            hand_L=dict(x=0.30, y=0.14, z=1.32), hand_R=dict(x=-0.12, y=-0.27, z=1.06, pole=(-1.0, -0.4, -0.2)))
JK_KICK2 = P(JK_KICK, foot_R=dict(x=0.81, z=0.97))
JK_DOWN = P(S, hips=dict(z=0.97, yaw=-20.0), chest=dict(pitch=8.0, yaw=-30.0),
            foot_R=dict(x=-0.20, y=-0.14, z=0.20, pitch=25.0), foot_L=dict(x=0.25, y=0.10, z=0.14, pitch=30.0),
            hand_L=dict(x=0.40, y=0.12, z=1.30), hand_R=dict(x=0.20, y=-0.22, z=1.12))
move("jump_kick",
     [K(0.0, S), K(0.09, CROUCH), K(0.16, TAKEOFF), K(0.30, JK_CHAMBER), K(0.40, JK_KICK), K(0.50, JK_KICK2),
      K(0.61, JK_DOWN), K(0.70, LAND), K(0.86, S)],
     feet="local", air=(0.13, 0.67, 0.62, 0.55), strike=dict(limb="ball_R", t=(0.37, 0.52)), label="Sprungtritt")

SP_TUCK = P(root=dict(yaw=-80.0), hips=dict(z=0.98, yaw=0.0, pitch=0.0), chest=dict(yaw=0.0, pitch=5.0), head=dict(yaw=0.0),
            foot_L=dict(x=0.10, y=0.25, z=0.60, pitch=20.0, pole=(1.0, 0.6, 0.5)),
            foot_R=dict(x=0.10, y=-0.25, z=0.60, pitch=20.0, pole=(1.0, -0.6, 0.5)),
            hand_L=dict(x=0.25, y=0.16, z=1.25, pole=(-0.3, 0.6, -1.0)), hand_R=dict(x=0.25, y=-0.16, z=1.25, pole=(-0.3, -0.6, -1.0)))
SP_SPLIT = P(SP_TUCK, root=dict(yaw=-90.0), hips=dict(z=1.0, pitch=6.0), chest=dict(pitch=12.0), head=dict(pitch=6.0),
             foot_L=dict(x=0.0, y=0.92, z=0.86, yaw=90.0, pitch=-80.0, pole=(0.2, 0.3, 1.0)),
             foot_R=dict(x=0.0, y=-0.92, z=0.86, yaw=-90.0, pitch=-80.0, pole=(0.2, -0.3, 1.0)),
             hand_L=dict(x=0.16, y=0.42, z=1.22, pole=(-0.6, 0.3, -1.0)), hand_R=dict(x=0.16, y=-0.42, z=1.22, pole=(-0.6, -0.3, -1.0)))
SP_SPLIT2 = P(SP_SPLIT, foot_L=dict(z=0.84), foot_R=dict(z=0.84))
SP_DOWN = P(S, root=dict(yaw=-40.0), hips=dict(z=0.97, yaw=-10.0), chest=dict(pitch=8.0, yaw=-12.0),
            foot_L=dict(x=0.16, y=0.20, z=0.18, pitch=30.0), foot_R=dict(x=-0.16, y=-0.22, z=0.18, pitch=30.0),
            hand_L=dict(x=0.36, y=0.16, z=1.25), hand_R=dict(x=0.22, y=-0.24, z=1.12))
move("split_kick",
     [K(0.0, S), K(0.09, CROUCH), K(0.16, P(TAKEOFF, root=dict(yaw=-15.0))), K(0.29, SP_TUCK), K(0.40, SP_SPLIT),
      K(0.49, SP_SPLIT2), K(0.60, SP_DOWN), K(0.72, LAND), K(0.88, S)],
     feet="local", air=(0.13, 0.69, 0.72, 0.0), strike=dict(limb="heel_L+heel_R", t=(0.37, 0.51)),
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
         hand_L=dict(x=0.40, y=0.20, z=1.20, pole=(-0.5, 0.8, -0.5)), hand_R=dict(x=0.34, y=-0.24, z=1.10, pole=(-0.5, -0.8, -0.5)))
F_TAKEOFF = P(TAKEOFF, root=dict(pitch=22.0), chest=dict(pitch=16.0, yaw=-12.0), hips=dict(yaw=-10.0, pitch=6.0),
              hand_L=dict(x=0.42, y=0.20, z=1.62), hand_R=dict(x=0.38, y=-0.22, z=1.58),
              foot_L=dict(x=0.06, y=0.10), foot_R=dict(x=-0.08, y=-0.12, yaw=-10.0))
move("somersault_forward",
     [K(0.0, S), K(0.10, CROUCH), K(0.17, F_TAKEOFF), K(0.30, P(TUCK, root=dict(pitch=115.0))),
      K(0.44, P(TUCK, root=dict(pitch=222.0))), K(0.57, P(OPEN, root=dict(pitch=312.0))),
      K(0.72, P(LAND, root=dict(pitch=357.0))), K(0.90, P(S, root=dict(pitch=360.0)))],
     feet="local", air=(0.14, 0.72, 0.70, 0.90), floor=True, label="Salto vorwärts")

B_TAKEOFF = P(TAKEOFF, root=dict(pitch=-22.0), chest=dict(pitch=-16.0, yaw=-10.0), hips=dict(yaw=-8.0, pitch=-6.0),
              head=dict(pitch=-28.0),
              hand_L=dict(x=-0.02, y=0.20, z=1.92, pole=(-1.0, 0.5, 0.0)), hand_R=dict(x=-0.06, y=-0.22, z=1.90, pole=(-1.0, -0.5, 0.0)),
              foot_L=dict(x=0.06, y=0.10), foot_R=dict(x=-0.08, y=-0.12, yaw=-10.0))
move("somersault_backward",
     [K(0.0, S), K(0.10, CROUCH), K(0.17, B_TAKEOFF), K(0.30, P(TUCK, root=dict(pitch=-118.0))),
      K(0.44, P(TUCK, root=dict(pitch=-225.0))), K(0.57, P(OPEN, root=dict(pitch=-312.0))),
      K(0.72, P(LAND, root=dict(pitch=-357.0))), K(0.90, P(S, root=dict(pitch=-360.0)))],
     feet="local", air=(0.14, 0.72, 0.70, -0.80), floor=True, label="Salto rückwärts")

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
