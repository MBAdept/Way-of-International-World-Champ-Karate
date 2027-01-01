"""Where is the belt?  A mask for every frame of the Blender look, so that the
game can dye the belt on its own (assets/belt/, scripts/belt_look.gd).

    python tools/blender/belt.py [--moves a,b] [--shard i/n] [--threads n]

Uses only the flat pass with the part ids (kk_render.py), which takes well under
a second per frame. Writes build/belt/<move>/NNN.png: one grey channel in the size
of the cell, white = belt. tools/characters/belts.py packs them together with
those of the drawn look.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(REPO, "build", "belt")

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import kk_model  # noqa: E402
import kk_moves  # noqa: E402
import kk_pose  # noqa: E402
import kk_render as kr  # noqa: E402

SS = 4
IDS = [kk_model.PID["belt"], kk_model.PID["belt_end"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--moves", default="")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--threads", type=int, default=0)
    args = ap.parse_args()
    i, n = (int(v) for v in args.shard.split("/"))
    moves = [m for m in kk_moves.MOVES if not args.moves or m.name in args.moves.split(",")][i::n]
    char = kk_model.build_character()
    stage = kr.Stage(char, ss=SS, samples=1)
    sc = stage.scene
    if args.threads:
        sc.render.threads_mode, sc.render.threads = "FIXED", args.threads
    stage._swap(True)
    sc.cycles.use_denoising = sc.cycles.use_adaptive_sampling = False
    sc.cycles.filter_width = 0.01
    sc.view_settings.view_transform = "Raw"
    sc.render.image_settings.color_depth = "16"
    for mv in moves:
        d = os.path.join(OUT, mv.name)
        os.makedirs(d, exist_ok=True)
        for k, fr in enumerate(mv.sample()):
            kk_pose.apply(char["arm"], fr["D"])
            bpy.context.view_layer.update()
            path = os.path.join(d, "%03d.png" % k)
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            a = kr._load(path, raw=True)
            part = np.rint(a[..., 0] * 32.0).astype(int)
            belt = (np.isin(part, IDS) & (a[..., 3] > 0.5)).astype(np.float32)
            belt = belt.reshape(stage.h, SS, stage.w, SS).mean(axis=(1, 3))
            Image.fromarray((belt * 255 + 0.5).astype(np.uint8), "L").save(path)
        print(mv.name, k + 1, flush=True)


if __name__ == "__main__":
    main()
