"""Build the inputs for the motion transfer (art/motion_test/).

For each clip:

ref_<clip>.mp4        Blender frames at half speed, 1280x720, 30 fps, on grey.
                      The figure moves over the stage as in the game: walking,
                      travel of jumps and somersaults, turns (the frames are
                      mirrored while it looks left).
char_<clip>.png       player profile from a character sheet, cut out and placed
                      on green at the clip's scale and start position
timeline_<clip>.json  which source frame is shown when, where its foot point is
                      on the canvas and which way the figure looks

    python3 tools/motion_test/make_ref.py SHEET.png [CLIP ...]

SHEET is a full-size player sheet (player_3.png from Higgsfield). The frames
come from build/frames/ (tools/blender/build.py render). Without CLIP all
clips are built.
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageOps

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(REPO, "art", "motion_test")
META = json.load(open(os.path.join(REPO, "assets", "karateka", "karateka.json")))
W, H = 1280, 720
ANCHOR = (300, 510)         # foot point in the 600x580 cell
FPS_OUT = 30
SLOW = 2                    # 20 fps source shown at 10 fps
REF_BG = (127, 127, 127)
CHAR_BG = (0, 177, 64)

# (name, n): stance for n frames, or n cycles of a looping animation;
# (name, [frames]): just these frames, forwards or backwards; the next technique
# follows from the last one
CLIPS = {
    # four ground techniques, large
    "a": dict(scale=1.6, ground=(586, 667), seq=[
        ("idle", 8), "front_kick", ("idle", 6), "high_kick", ("idle", 6),
        "punch_head", ("idle", 6), "low_kick", ("idle", 6)]),
    # walking, the other ground techniques and the turns
    "b": dict(scale=1.1, ground=(640, 682), seq=[
        ("idle", 10), ("walk_forward", 2), ("idle", 4), ("walk_backward", 2), ("idle", 4),
        "kneel_punch", ("idle", 4), "headbutt", ("idle", 4), "leg_sweep", ("idle", 4),
        "spin_side_kick", ("idle", 4), "turn_punch_head", ("idle", 4),
        "turn_punch_body", ("idle", 4), "turn_high_kick", ("idle", 6)]),
    # jumps, somersaults and flik-flak
    "c": dict(scale=1.1, ground=(640, 682), seq=[
        ("idle", 10), "flik_flak", ("idle", 4), "somersault_forward", ("idle", 4),
        "somersault_backward", ("idle", 4), "jump", ("idle", 4), "jump_kick", ("idle", 4),
        "split_kick", ("idle", 6)]),
    # the model kept only the last ten seconds of clip c: the three flips again,
    # in a clip under ten seconds
    "d": dict(scale=1.1, ground=(640, 682), seq=[
        ("idle", 8), "flik_flak", ("idle", 4), "somersault_forward", ("idle", 4),
        "somersault_backward", ("idle", 5)]),
    # clip d came back as 4.4 s that no longer followed the reference: each of
    # the two remaining flips alone, with the figure larger. Both were rejected;
    # reuse_poses.py builds the forward somersault instead
    "e": dict(scale=1.4, ground=(836, 690), seq=[("idle", 6), "flik_flak", ("idle", 4)]),
    "f": dict(scale=1.25, ground=(503, 700), seq=[("idle", 6), "somersault_forward", ("idle", 4)]),
    # the kicks with their new posture
    "g": dict(scale=1.4, ground=(560, 690), seq=[
        ("idle", 4), "front_kick", ("idle", 3), "high_kick", ("idle", 3), "low_kick", ("idle", 3),
        "spin_side_kick", ("idle", 3), "turn_high_kick", ("idle", 4)]),
    # half turns out of the held high kick
    "h": dict(scale=1.4, ground=(640, 690), seq=[
        ("idle", 4), ("high_kick", range(6)), "pivot_kick", ("idle", 3),
        ("high_kick", range(6)), ("pivot_kick", range(8)), "pivot_kick_2", ("idle", 3)]),
    # hits and falls on the back
    "i": dict(scale=1.3, ground=(980, 660), seq=[
        ("idle", 4), "hit_head", ("idle", 2), "fall_back", ("lie_back", 1), "get_up_back", ("idle", 2),
        "fall_sweep", ("lie_back", 1)]),
    # bow, hit and fall on the front
    "j": dict(scale=1.3, ground=(560, 660), seq=[
        ("idle", 3), "stand_up", ("stand", 2), "bow", ("stand", 1), "ready", ("idle", 2), "hit_body", ("idle", 2),
        "fall_front", ("lie_front", 1), "get_up_front", ("idle", 3)]),
    # What h and j left open. The model stops where it has to find a lying or
    # turned figure again, so these run backwards out of the stance, and slower.
    "k": dict(scale=1.3, ground=(560, 660), seq=[
        ("idle", 4), ("get_up_front", [10, 10, 9, 9, 8, 8, 7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0, 0])]),
    "l": dict(scale=1.3, ground=(560, 660), seq=[
        ("idle", 3), ("spin_side_kick", [0, 1, 2, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7, 8, 8, 13, 14, 15, 16]),
        ("idle", 2), ("pivot_kick_2", [12, 12, 11, 11, 10, 9, 5, 5, 4, 4, 9, 10, 11, 12]),
        ("idle", 2), ("fall_front", [0, 1, 3, 4, 5, 6, 7, 7, 8, 8, 8, 9])]),
    # the leg sweep with the lead leg, down into half a split
    "m": dict(scale=1.5, ground=(560, 660), seq=[
        ("idle", 4), ("leg_sweep", [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12]), ("idle", 3)]),
}


def frames_of(anim):
    d = os.path.join(REPO, "build", "frames", anim)
    return [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(".png")]


def plan(clip):
    """Simulate the fighter like scripts/karateka.gd: one entry per 20 fps slot
    with the frame, the canvas foot point and the facing."""
    S, (gx, gy) = clip["scale"], clip["ground"]
    x, facing, k = float(gx), 1, 0
    idle = frames_of("idle")
    slots = []
    for item in clip["seq"]:
        name, *more = item if isinstance(item, tuple) else (item,)
        part = list(more[0]) if more and not isinstance(more[0], int) else None
        n = more[0] if more and not part else 1
        a = META["animations"][name]
        files = frames_of(name)
        if name == "idle":
            for _ in range(n):
                slots += [dict(anim="idle", frame=k % len(idle), file=idle[k % len(idle)],
                               ax=x, ay=gy, facing=facing)] * 2      # stance runs at 10 fps
                k += 1
        elif a["loop"]:                                               # walking
            step = facing * a["speed"] * S / a["fps"]
            for _ in range(n):
                for i, f in enumerate(files):
                    slots.append(dict(anim=name, frame=i, file=f, ax=x, ay=gy, facing=facing))
                    x += step
        else:
            last = len(files) - 1
            show = part or range(len(files))
            half = lambda i: a["turn"] and 2 * i >= len(files)       # turned, as in Karateka.looks()
            moved = lambda i: (0.0 if i == 0 else a["end_travel"][0] if i == last else a["travel"][i][0]) * S
            if half(show[0]):                                         # begins with the turn behind him
                facing = -facing
            if show[0]:
                x -= facing * moved(show[0])
            for i in show:
                tx, ty = a["travel"][i]
                slots.append(dict(anim=name, frame=i, file=files[i], ax=x + facing * tx * S, ay=gy - ty * S,
                                  facing=facing))
            x += facing * moved(show[-1])
            if half(show[-1]):
                facing = -facing
    return slots


def build_ref(name, clip):
    S = clip["scale"]
    slots = plan(clip)
    d = tempfile.mkdtemp()
    per = FPS_OUT * SLOW // 20      # output frames per source slot
    n = 0
    timeline = []
    lo, hi = [W, H], [0, 0]
    for i, s in enumerate(slots):
        cell = Image.open(s["file"]).convert("RGBA")
        if s["facing"] < 0:
            cell = ImageOps.mirror(cell)                 # the anchor sits in the middle of the cell
        cell = cell.resize((round(600 * S), round(580 * S)), Image.LANCZOS)
        canvas = Image.new("RGBA", (W, H), REF_BG + (255,))
        pos = (round(s["ax"] - ANCHOR[0] * S), round(s["ay"] - ANCHOR[1] * S))
        canvas.alpha_composite(cell, pos)
        bb = cell.getbbox()
        lo = [min(lo[0], pos[0] + bb[0]), min(lo[1], pos[1] + bb[1])]
        hi = [max(hi[0], pos[0] + bb[2]), max(hi[1], pos[1] + bb[3])]
        rgb = canvas.convert("RGB")
        timeline.append(dict(slot=i, anim=s["anim"], frame=s["frame"], t0=n / FPS_OUT, t1=(n + per) / FPS_OUT,
                             ax=round(s["ax"], 2), ay=round(s["ay"], 2), facing=s["facing"]))
        for _ in range(per):
            rgb.save(os.path.join(d, f"{n:04d}.png"))
            n += 1
    assert lo[0] >= 0 and lo[1] >= 0 and hi[0] <= W and hi[1] <= H, ("figure leaves the canvas", lo, hi)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS_OUT), "-i",
                    os.path.join(d, "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "14", os.path.join(OUT, f"ref_{name}.mp4")], check=True)
    json.dump(dict(fps=FPS_OUT, slow=SLOW, scale=S, anchor=ANCHOR, ground=clip["ground"],
                   slots=timeline), open(os.path.join(OUT, f"timeline_{name}.json"), "w"), indent=1)
    print("ref_%s: %d slots, %.1f s, figure within x %d..%d, y %d..%d"
          % (name, len(slots), n / FPS_OUT, lo[0], hi[0], lo[1], hi[1]))
    return slots[0]


def cut_profile(sheet_path):
    sheet = Image.open(sheet_path).convert("RGB")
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
    return fig.crop(alpha.getbbox())


def build_char(name, clip, first, fig):
    S = clip["scale"]
    h = 1.76 * 200 * S                            # standing height on the canvas
    fig = fig.resize((round(fig.width * h / fig.height), round(h)), Image.LANCZOS)
    canvas = Image.new("RGBA", (W, H), CHAR_BG + (255,))
    cx = round(first["ax"]) + round(15 * S)        # idle stance centre
    canvas.alpha_composite(fig, (cx - fig.width // 2, round(first["ay"]) - fig.height + 4))
    canvas.convert("RGB").save(os.path.join(OUT, f"char_{name}.png"))
    print("char_%s:" % name, fig.size)


def main():
    sheet = sys.argv[1]
    names = sys.argv[2:] or list(CLIPS)
    os.makedirs(OUT, exist_ok=True)
    fig = cut_profile(sheet)
    for name in names:
        first = build_ref(name, CLIPS[name])
        build_char(name, CLIPS[name], first, fig)


if __name__ == "__main__":
    main()
