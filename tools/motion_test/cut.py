"""Cut a motion-transfer result back into sprite cells and build comparisons.

    python3 tools/motion_test/cut.py RESULT.mp4 CLIP [--idle]

Reads ref_<CLIP>.mp4 and timeline_<CLIP>.json (make_ref.py). Measures where
the result sits in time and space - the model may drop the start of the clip
and move or resize the figure - and writes:

    <anim>/NNN.png        600x580 cells at the Blender sprite's scale and foot
                          point, looking right (frames shown mirrored in the
                          clip are mirrored back); stance frames only with --idle
    compare_<CLIP>.mp4    Blender left, result right, real speed
    keyframes_<CLIP>.jpg  per technique: Blender row above result row
"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

VID, CLIP = sys.argv[1], sys.argv[2]
WITH_IDLE = "--idle" in sys.argv[3:]
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(REPO, "art", "motion_test")
REF = os.path.join(HERE, f"ref_{CLIP}.mp4")
TL = json.load(open(os.path.join(HERE, f"timeline_{CLIP}.json")))
S, ANCHOR, GROUND = TL["scale"], TL["anchor"], TL["ground"]
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    st = j["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return st["width"], st["height"], float(j["format"]["duration"]), float(num) / float(den)


def grab(path, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", path, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def all_frames(path, w=320, h=180):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)


def ref_mask(rgb):
    return np.abs(rgb.astype(np.int16) - 127).max(axis=-1) > 25      # figure on grey


def res_mask(rgb):
    f = rgb.astype(np.int16)
    return f[..., 1] - np.maximum(f[..., 0], f[..., 2]) < 40          # figure on green


def bbox(m):
    ys, xs = np.where(m)
    return np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], float)


def key(rgb):
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    spill = g - np.maximum(r, b)
    alpha = np.clip(1.0 - (spill - 25.0) / 45.0, 0.0, 1.0)
    g2 = np.where(spill > 0, np.maximum(r, b) + 0.2 * spill, g)   # despill
    out = np.dstack([r, np.minimum(g, g2), b, alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def measure_timing(fps):
    """Result time = a * reference time + b, found by matching the outline of
    the figure over the whole clip."""
    def sig(m):
        out = []
        for f in m:
            cols, rows = np.where(f.any(axis=0))[0], np.where(f.any(axis=1))[0]
            out.append([cols.max(), cols.min(), rows.min()] if cols.size else [0, 0, 0])
        return np.array(out, float)
    sr, ss = sig(ref_mask(all_frames(REF))), sig(res_mask(all_frames(VID)))
    best = None
    for a in np.linspace(0.94, 1.04, 101):
        for b in np.arange(-30, 30.01, 0.5):
            idx = np.round(a * np.arange(len(sr)) + b).astype(int)
            ok = (idx >= 0) & (idx < len(ss))
            if ok.sum() < 0.8 * len(sr):
                continue
            e = np.abs(sr[ok] - ss[idx[ok]]).mean()
            if best is None or e < best[0]:
                best = (e, a, b)
    e, a, b = best
    print("timing: result = %.3f * ref %+.2f s (outline error %.1f px at 320 px)" % (a, b / fps, e))
    return a, b / fps


def measure_geometry(w, h, a, b, dur):
    """How the result places the figure, from the stance frames: size factor,
    and the foot point as a function of the reference foot point and facing
    (fx = p * ax + q + r * facing, fy = ay + e)."""
    k = w / 1280.0
    rows = []
    for s in TL["slots"]:
        tm = (s["t0"] + s["t1"]) / 2
        t = tm * a + b
        if s["anim"] != "idle" or t < 0 or t > dur - 0.02:
            continue
        rows.append((s, bbox(ref_mask(grab(REF, tm, 1280, 720))) * k, bbox(res_mask(grab(VID, t, w, h)))))
    sc = float(np.median([(sb[3] - sb[1]) / (rb[3] - rb[1]) for _, rb, sb in rows]))
    ax = np.array([s["ax"] * k for s, _, _ in rows])
    fa = np.array([s["facing"] for s, _, _ in rows], float)
    fx = np.array([(sb[0] + sb[2]) / 2 - sc * ((rb[0] + rb[2]) / 2 - s["ax"] * k) for s, rb, sb in rows])
    fy = np.array([sb[3] - sc * (rb[3] - s["ay"] * k) - s["ay"] * k for s, rb, sb in rows])
    spread = np.ptp(ax) > 100              # enough positions to see whether travel is scaled
    turns = len(set(fa)) > 1
    cols = ([ax] if spread else []) + [np.ones_like(ax)] + ([fa] if turns else [])
    coef = np.linalg.lstsq(np.stack(cols, 1), fx if spread else fx - ax, rcond=None)[0]
    p = float(coef[0]) if spread else 1.0
    q = float(coef[1] if spread else coef[0])
    r = float(coef[-1]) if turns else 0.0
    e = float(np.median(fy))
    rest = float(np.abs(p * ax + q + r * fa - fx).mean())
    print("geometry: size %.3f, foot x = %.3f * x %+.1f %+.1f * facing (rest %.1f px), y %+.1f px, %d stance frames"
          % (sc, p, q, r, rest, e, len(rows)))
    return dict(sc=sc, p=p, q=q, r=r, e=e, k=k)


def to_cell(img, s, g):
    """Crop one frame back into a 600x580 cell at the Blender sprite's scale."""
    k = g["k"]
    gy = GROUND[1] * k
    fx = g["p"] * s.get("ax", GROUND[0]) * k + g["q"] + g["r"] * s.get("facing", 1)
    fy = gy + g["e"] + g["p"] * (s.get("ay", GROUND[1]) * k - gy)
    z = g["sc"] * S * k
    x0, y0 = fx - ANCHOR[0] * z, fy - ANCHOR[1] * z
    cell = img.crop((round(x0), round(y0), round(x0 + 600 * z), round(y0 + 580 * z))).resize((600, 580), Image.LANCZOS)
    return ImageOps.mirror(cell) if s.get("facing", 1) < 0 else cell


def main():
    w, h, dur, fps = probe(VID)
    print("result:", w, h, round(dur, 2), fps)
    a, b = measure_timing(fps)
    geo = measure_geometry(w, h, a, b, dur)
    pairs = []
    for s in TL["slots"]:
        t = (s["t0"] + s["t1"]) / 2 * a + b
        if t < 0 or t > dur - 0.02:
            continue
        cell = to_cell(key(grab(VID, t, w, h)), s, geo)
        src = os.path.join(REPO, "build", "frames", s["anim"], f"{s['frame']:03d}.png")
        pairs.append((s, Image.open(src).convert("RGBA"), cell))
        if s["anim"] == "idle" and not WITH_IDLE:
            continue
        os.makedirs(os.path.join(HERE, s["anim"]), exist_ok=True)
        # frames shown several times (stance, walk cycles): the last one wins
        cell.save(os.path.join(HERE, s["anim"], f"{s['frame']:03d}.png"))

    # side-by-side animation at real speed (20 fps): Blender left, result right
    bg = (96, 104, 112, 255)
    d = tempfile.mkdtemp()
    for n, (s, a_, b_) in enumerate(pairs):
        fr_ = Image.new("RGBA", (1000, 470), bg)
        for i, c in enumerate((a_, b_)):
            fr_.alpha_composite(c.crop((50, 60, 550, 560)).resize((440, 440), Image.LANCZOS), (30 + i * 500, 20))
        dr = ImageDraw.Draw(fr_)
        dr.text((14, 10), "Blender", fill="white", font=FONT)
        dr.text((514, 10), "Motion-Transfer", fill="white", font=FONT)
        dr.text((14, 440), s["anim"], fill=(220, 220, 220), font=FONT)
        fr_.convert("RGB").save(os.path.join(d, f"{n:04d}.png"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "20", "-i", os.path.join(d, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    os.path.join(HERE, f"compare_{CLIP}.mp4")], check=True)

    # key frames per technique: Blender row above result row
    moves = []
    for s, _, _ in pairs:
        if s["anim"] != "idle" and s["anim"] not in moves:
            moves.append(s["anim"])
    tw, th = 120, 125
    rows = []
    for m in moves:
        ps = {}
        for s, a_, b_ in pairs:
            if s["anim"] == m:
                ps[s["frame"]] = (a_, b_)
        row = Image.new("RGBA", (tw * len(ps), 2 * th + 26), (255, 255, 255, 255))
        ImageDraw.Draw(row).text((6, 4), m, fill="black", font=FONT)
        for i, f in enumerate(sorted(ps)):
            for j, c in enumerate(ps[f]):
                tile = Image.new("RGBA", (600, 580), (225, 228, 232, 255))
                tile.alpha_composite(c)
                tile = tile.crop((40, 20, 560, 560)).resize((tw, th), Image.LANCZOS)
                row.paste(tile, (i * tw, 26 + j * th))
        rows.append(row)
    W = max(r.width for r in rows)
    sheet = Image.new("RGB", (W, sum(r.height for r in rows)), "white")
    y = 0
    for r in rows:
        sheet.paste(r.convert("RGB"), (0, y))
        y += r.height
    sheet.save(os.path.join(HERE, f"keyframes_{CLIP}.jpg"), quality=88)
    print("done:", len(pairs), "slots,", len(moves), "techniques")


main()
