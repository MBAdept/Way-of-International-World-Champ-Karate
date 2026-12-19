"""Build the inputs for the motion-transfer test (art/motion_test/).

ref.mp4        Blender frames of four ground moves with stance in between, at
               half speed, 1280x720, 30 fps, on grey
char.png       player profile from a character sheet, cut out and placed on
               green at the same scale and foot position
timeline.json  which source frame is shown when, for cutting the result back

    python3 tools/motion_test/make_ref.py SHEET.png

SHEET is a full-size player sheet (player_3.png from Higgsfield). The frames
come from build/frames/ (tools/blender/build.py render).
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SHEET = sys.argv[1]
OUT = os.path.join(REPO, "art", "motion_test")
W, H = 1280, 720
S = 1.6                     # cell px -> canvas px
ANCHOR = (300, 510)         # foot point in the 600x580 cell
GROUND = (586, 667)         # where the foot point sits on the canvas
FPS_OUT = 30
SLOW = 2                    # 20 fps source shown at 10 fps
REF_BG = (127, 127, 127)
CHAR_BG = (0, 177, 64)
PLAYER_H = 1.76 * 200 * S   # standing height on the canvas

SEQ = [("idle", 8), "front_kick", ("idle", 6), "high_kick", ("idle", 6),
       "punch_head", ("idle", 6), "low_kick", ("idle", 6)]


def frames_of(anim):
    d = os.path.join(REPO, "build", "frames", anim)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".png")]


def build_ref():
    slots = []                      # one entry per 20 fps source slot
    idle = frames_of("idle")
    k = 0
    for item in SEQ:
        if isinstance(item, tuple):
            for _ in range(item[1]):
                f = idle[k % len(idle)]
                slots += [("idle", k % len(idle), f)] * 2   # idle runs at 10 fps
                k += 1
        else:
            slots += [(item, i, f) for i, f in enumerate(frames_of(item))]
    d = tempfile.mkdtemp()
    os.makedirs(OUT, exist_ok=True)
    per = FPS_OUT * SLOW // 20      # output frames per source slot
    n = 0
    timeline = []
    for s, (anim, i, f) in enumerate(slots):
        cell = Image.open(f).convert("RGBA")
        cell = cell.resize((round(600 * S), round(580 * S)), Image.LANCZOS)
        canvas = Image.new("RGBA", (W, H), REF_BG + (255,))
        x = round(GROUND[0] - ANCHOR[0] * S)
        y = round(GROUND[1] - ANCHOR[1] * S)
        canvas.alpha_composite(cell, (x, y))
        rgb = canvas.convert("RGB")
        timeline.append(dict(slot=s, anim=anim, frame=i, t0=n / FPS_OUT, t1=(n + per) / FPS_OUT))
        for _ in range(per):
            rgb.save(os.path.join(d, f"{n:04d}.png"))
            n += 1
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS_OUT), "-i",
                    os.path.join(d, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "14", os.path.join(OUT, "ref.mp4")], check=True)
    json.dump(dict(fps=FPS_OUT, slow=SLOW, scale=S, anchor=ANCHOR, ground=GROUND,
                   slots=timeline), open(os.path.join(OUT, "timeline.json"), "w"), indent=1)
    print("ref:", len(slots), "slots,", n, "frames,", n / FPS_OUT, "s")


def build_char():
    sheet = Image.open(SHEET).convert("RGB")
    a = np.asarray(sheet)
    ink = (a.min(axis=2) < 235)
    cols = ink.sum(axis=0) > 3
    segs, start = [], None
    for x, c in enumerate(cols):
        if c and start is None:
            start = x
        if not c and start is not None:
            segs.append((start, x)); start = None
    if start is not None:
        segs.append((start, len(cols)))
    segs = sorted(sorted(segs, key=lambda s: s[1] - s[0])[-4:])
    x0, x1 = segs[2]                              # third view = profile
    rows = np.where(ink[:, x0:x1].sum(axis=1) > 0)[0]
    y0, y1 = rows[0], rows[-1] + 1
    fig = sheet.crop((x0 - 4, y0 - 4, x1 + 4, y1 + 4))
    # background = near-white connected to the border
    bg = np.asarray(fig).min(axis=2) >= 240
    reach = np.zeros_like(bg)
    reach[0, :] = bg[0, :]; reach[-1, :] = bg[-1, :]; reach[:, 0] = bg[:, 0]; reach[:, -1] = bg[:, -1]
    while True:                                   # flood fill from the border
        grow = reach.copy()
        grow[1:, :] |= reach[:-1, :]; grow[:-1, :] |= reach[1:, :]
        grow[:, 1:] |= reach[:, :-1]; grow[:, :-1] |= reach[:, 1:]
        grow &= bg
        if (grow == reach).all():
            break
        reach = grow
    alpha = Image.fromarray(((~reach) * 255).astype(np.uint8))
    fig.putalpha(alpha)
    fig = fig.crop(alpha.getbbox())
    sc = PLAYER_H / fig.height
    fig = fig.resize((round(fig.width * sc), round(PLAYER_H)), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), CHAR_BG + (255,))
    cx = GROUND[0] + round(15 * S)                # idle stance centre
    canvas.alpha_composite(fig, (cx - fig.width // 2, GROUND[1] - fig.height + 4))
    canvas.convert("RGB").save(os.path.join(OUT, "char.png"))
    print("char:", fig.size, "segments", segs)


build_ref()
build_char()
