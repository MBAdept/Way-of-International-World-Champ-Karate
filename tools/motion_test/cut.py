"""Cut the motion-transfer result back into sprite cells and build comparisons.

    python3 tools/motion_test/cut.py RESULT.mp4

Writes art/motion_test/<move>/NNN.png (600x580 cells, same anchor as the
Blender sprite), compare.mp4 (Blender left, result right, real speed) and
keyframes.jpg (Blender row above result row).
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID = sys.argv[1]
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(REPO, "art", "motion_test")
TL = json.load(open(os.path.join(HERE, "timeline.json")))
S, ANCHOR, GROUND = TL["scale"], TL["anchor"], TL["ground"]
REF_DUR = TL["slots"][-1]["t1"]
T_RATE, T_SHIFT = 0.997, -11.5 / 30   # measured: result starts 0.38 s into the reference
DX, DY = 40, 10                      # measured: result figure sits right / lower
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    st = j["streams"][0]
    return st["width"], st["height"], float(j["format"]["duration"]), st["r_frame_rate"]


def grab(t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", VID, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def key(rgb):
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    spill = g - np.maximum(r, b)
    alpha = np.clip(1.0 - (spill - 25.0) / 45.0, 0.0, 1.0)
    g2 = np.where(spill > 0, np.maximum(r, b) + 0.2 * spill, g)   # despill
    out = np.dstack([r, np.minimum(g, g2), b, alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def to_cell(img, w, h):
    # canvas was 1280x720; result may differ in size
    k = w / 1280.0
    x0 = (GROUND[0] - ANCHOR[0] * S + DX) * k
    y0 = (GROUND[1] - ANCHOR[1] * S + DY) * k
    box = (round(x0), round(y0), round(x0 + 600 * S * k), round(y0 + 580 * S * k))
    return img.crop(box).resize((600, 580), Image.LANCZOS)


def main():
    w, h, dur, fr = probe(VID)
    print("result:", w, h, dur, fr)
    pairs = []
    for s in TL["slots"]:
        t = (s["t0"] + s["t1"]) / 2 * T_RATE + T_SHIFT
        if t < 0 or t > dur - 0.02:
            continue
        cell = to_cell(key(grab(t, w, h)), w, h)
        if s["anim"] != "idle":
            os.makedirs(os.path.join(HERE, s["anim"]), exist_ok=True)
            cell.save(os.path.join(HERE, s["anim"], f"{s['frame']:03d}.png"))
        src = os.path.join(REPO, "build", "frames", s["anim"], f"{s['frame']:03d}.png")
        pairs.append((s, Image.open(src).convert("RGBA"), cell))

    # side-by-side animation at real speed (20 fps): Blender left, result right
    bg = (96, 104, 112, 255)
    seq = []
    for s, a, b in pairs:
        fr_ = Image.new("RGBA", (1000, 470), bg)
        for i, c in enumerate((a, b)):
            c2 = c.crop((100, 120, 600, 560)).resize((500, 385), Image.LANCZOS)
            fr_.alpha_composite(c2, (i * 500, 60))
        d = ImageDraw.Draw(fr_)
        d.text((14, 14), "Blender", fill="white", font=FONT)
        d.text((514, 14), "Motion-Transfer", fill="white", font=FONT)
        d.text((14, 440), s["anim"], fill=(220, 220, 220), font=FONT)
        seq.append(fr_.convert("RGB"))
    d = tempfile.mkdtemp()
    for i, f in enumerate(seq):
        f.save(os.path.join(d, f"{i:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "20", "-i", os.path.join(d, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    os.path.join(HERE, "compare.mp4")], check=True)

    # key frames per move: Blender row above result row
    moves = ["front_kick", "high_kick", "punch_head", "low_kick"]
    rows = []
    for m in moves:
        ps = [(s, a, b) for s, a, b in pairs if s["anim"] == m]
        tw = 150
        row = Image.new("RGBA", (tw * len(ps), 2 * 169 + 26), (255, 255, 255, 255))
        dr = ImageDraw.Draw(row)
        dr.text((6, 4), m, fill="black", font=FONT)
        for i, (s, a, b) in enumerate(ps):
            for j, c in enumerate((a, b)):
                tile = Image.new("RGBA", (600, 580), (225, 228, 232, 255))
                tile.alpha_composite(c)
                tile = tile.crop((130, 110, 530, 560)).resize((tw, 169), Image.LANCZOS)
                row.paste(tile, (i * tw, 26 + j * 169))
        rows.append(row)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows)), "white")
    y = 0
    for r in rows:
        sheet.paste(r.convert("RGB"), (0, y)); y += r.height
    sheet.save(os.path.join(HERE, "keyframes.jpg"), quality=88)
    print("done:", len(pairs), "cells")


main()
