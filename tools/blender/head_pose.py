"""Where the fighter's head is and how it is turned, for every frame.

    python tools/blender/head_pose.py        (needs bpy, renders nothing)

Writes build/head_pose.json: animation -> per frame [x, y, azimuth, roll]:
the middle of the head in the sprite cell, the side it is seen from (0 = face,
90 = profile looking right, -90 = looking left, 180 = back of the head) and
its turn in the picture, clockwise, all in degrees. tools/characters/
drawn_heads.py uses it as the starting point for the drawn heads.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "..", "..", "build", "head_pose.json")

import bpy  # noqa: E402

import kk_model  # noqa: E402
import kk_moves  # noqa: E402
import kk_render as kr  # noqa: E402

stage = kr.Stage(kk_model.build_character(), ss=2, samples=1)
bpy.context.view_layer.update()
view = stage.scene.camera.matrix_world.to_3x3().inverted()
poses = {}
for move in kk_moves.MOVES:
    rows = poses[move.name] = []
    for fr in move.sample():
        head = fr["D"]["head"]
        x, y = stage.project(head @ kk_model.HEAD_C)
        m = view @ head.to_3x3()        # columns: ahead, left, up of the head; rows: right, up, near in the picture
        rows.append([round(v, 2) for v in (x, y, math.degrees(math.atan2(-m[2][1], m[2][0])),
                                           math.degrees(math.atan2(m[0][2], m[1][2])))])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump(poses, f)
print("head poses of %d animations" % len(poses))
