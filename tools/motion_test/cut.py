"""Cut a motion-transfer result back into sprite cells and build comparisons.

    python3 tools/motion_test/cut.py RESULT.mp4 CLIP [--idle] [--take ANIM:0,3,4 ...]

--take writes only the named frames, for a clip that repairs single frames.

Reads ref_<CLIP>.mp4 and timeline_<CLIP>.json (make_ref.py). Measures where
the result sits in time and space - the model may drop the start of the clip
and move or resize the figure - and writes:

    <anim>/NNN.png        600x580 cells at the Blender sprite's scale and foot
                          point, looking right (frames shown mirrored in the
                          clip are mirrored back); stance frames only with --idle.
                          Frames of an animation the result holds only in part
                          are written too; pack_drawn.py decides what is usable
    compare_<CLIP>.mp4    Blender left, result right, real speed
    keyframes_<CLIP>.jpg  per technique: Blender row above result row
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

VID, CLIP = sys.argv[1], sys.argv[2]
WITH_IDLE = "--idle" in sys.argv[3:]
TAKE = None
if "--take" in sys.argv:
    TAKE = {(a, int(f)) for w in sys.argv[sys.argv.index("--take") + 1:] for a, fs in [w.split(":")]
            for f in fs.split(",")}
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


def grab(path, t, w, h, cache={}):
    """The video frame that starts at or right after time t."""
    if path not in cache:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        cache[path] = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3), probe(path)[3]
    frames, fps = cache[path]
    return frames[min(max(math.ceil(t * fps - 0.01), 0), len(frames) - 1)]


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


def tints(cell):
    """Where video compression has shifted the colours of a cell: skin that
    turned red, cloth that turned lilac. Returns both masks and the hue/value."""
    c = cell[..., :3]
    mx, mn = c.max(-1), c.min(-1)
    d = np.maximum(mx - mn, 1e-3)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    hue = np.where(mx == r, (g - b) / d, np.where(mx == g, 2 + (b - r) / d, 4 + (r - g) / d)) * 60.0   # -60..300
    sat = d / np.maximum(mx, 1.0)
    ink = cell[..., 3] > 20
    red = ink & (sat > 0.22) & (mx > 60) & ((hue < 14) | (hue > 290))
    lilac = ink & (sat <= 0.22) & (sat > 0.03) & ((hue < 14) | (hue > 200)) & (mx > 90)
    return red, lilac, mx, mn


def without_shadow(img):
    """The model paints a dark green shadow between the feet; the key leaves it."""
    cell = np.array(img)
    r, g, b = [cell[..., n].astype(np.int16) for n in range(3)]
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    m = (np.minimum(g, b) > r + 14) & (mx - mn > 0.22 * mx)
    m[:380] = False                       # only near the ground
    cell[m] = 0
    return Image.fromarray(cell, "RGBA")


def settle(img):
    """Skin back to a warm hue, cloth back to nearly grey."""
    cell = np.asarray(without_shadow(img)).astype(np.float32)
    red, lilac, mx, mn = tints(cell)
    out = cell.copy()
    # same lightness range, hue 20 degrees (green a third of the way up)
    out[..., 0] = np.where(red, mx, out[..., 0])
    out[..., 1] = np.where(red, mn + (mx - mn) * 0.36, out[..., 1])
    out[..., 2] = np.where(red, mn, out[..., 2])
    grey = cell[..., :3].mean(-1, keepdims=True)
    out[..., :3] = np.where(lilac[..., None], grey + (cell[..., :3] - grey) * 0.3, out[..., :3])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def solid(img):
    return np.asarray(img)[..., 3] > 128


def overlap(a, b):
    return (a & b).sum() / max((a | b).sum(), 1)


def cleanest(cells, pose):
    """The video shows each pose for about three frames, now and then a little
    early or late; the colours are worst right after the change. `cells` are the
    frames around the slot, the middle of the slot first. Find the pose (outline
    of the Blender frame), then take the frame with the least tint among those
    that show it. Returns how well the outlines agree and the cell."""
    masks = [solid(c) for c in cells]
    fit = [overlap(m, pose) for m in masks]
    lead = max(range(len(cells)), key=lambda n: fit[n] + (0.03 if n == 0 else 0.0))
    best = None
    for c, m in zip(cells, masks):
        if overlap(m, masks[lead]) < 0.93:
            continue
        red, lilac, _, _ = tints(np.asarray(c).astype(np.float32))
        n = red.sum() + 0.5 * lilac.sum()
        if best is None or n < best[0]:
            best = (n, c)
    return fit[lead], best[1]


def measure_timing(fps):
    """Result time = a * reference time + b, found by matching the outline of
    the figure over the whole clip. The result may move and resize the figure,
    so each outline measure is compared by correlation, not by distance."""
    def sig(m):
        out = []
        for f in m:
            cols, rows = np.where(f.any(axis=0))[0], np.where(f.any(axis=1))[0]
            out.append([cols.max(), cols.min(), rows.min(), rows.max()] if cols.size else [0, 0, 0, 0])
        return np.array(out, float)
    sr, ss = sig(ref_mask(all_frames(REF))), sig(res_mask(all_frames(VID)))
    need = 0.8 * min(len(sr), len(ss))    # the result may hold only part of the clip

    def search(As, Bs):
        best = None
        for a in As:
            for b in Bs:
                idx = np.round(a * np.arange(len(sr)) + b).astype(int)
                ok = (idx >= 0) & (idx < len(ss))
                if ok.sum() < need:
                    continue
                x, y = sr[ok], ss[idx[ok]]
                x, y = x - x.mean(0), y - y.mean(0)
                c = (x * y).sum(0) / np.sqrt((x * x).sum(0) * (y * y).sum(0) + 1e-9)
                move = x.std(0)              # an edge that hardly moves says little
                c = (c * move).sum() / move.sum()
                if best is None or c > best[0]:
                    best = (c, a, b)
        return best
    _, a, b = search(np.linspace(0.94, 1.04, 26), np.arange(-len(sr), len(ss), 2.0))
    c, a, b = search(np.linspace(a - 0.006, a + 0.006, 13), np.arange(b - 3, b + 3.01, 0.5))
    print("timing: result = %.3f * ref %+.2f s (outline correlation %.3f)" % (a, b / fps, c))
    t0, t1 = max(0.0, -b / a), min(len(sr), (len(ss) - b) / a)
    if t0 > 0.5 * fps or t1 < len(sr) - 0.5 * fps:
        print("WARNING: the result covers only %.2f..%.2f s of the %.2f s reference"
              % (t0 / fps, t1 / fps, len(sr) / fps))
    return a, b / fps, c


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
        rows.append((s, tm, t))
    rows = [(s, bbox(ref_mask(grab(REF, tm, 1280, 720))) * k, bbox(res_mask(grab(VID, t, w, h)))) for s, tm, t in rows]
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
    a, b, corr = measure_timing(fps)
    if corr < 0.75:
        sys.exit("the result does not follow the reference (outline correlation %.2f): nothing written" % corr)
    when = lambda s: (s["t0"] + s["t1"]) / 2 * a + b
    near = lambda t: [x for x in (t + n / fps for n in (0, -1, 1, -2, 2, -3, 3, -4)) if 0 <= x <= dur - 0.02]
    geo = measure_geometry(w, h, a, b, dur)
    pairs, cells = [], {}
    grab(VID, 0, w, h)
    slots = [s for s in TL["slots"] if 0 <= when(s) <= dur - 0.02]
    def draw(s):
        src = Image.open(os.path.join(REPO, "build", "frames", s["anim"], f"{s['frame']:03d}.png")).convert("RGBA")
        fit, cell = cleanest([to_cell(key(grab(VID, x, w, h)), s, geo) for x in near(when(s))], solid(src))
        return src, fit, settle(cell)
    with ThreadPoolExecutor(4) as pool:
        drawn = list(pool.map(draw, slots))
    for s, (src, fit, cell) in zip(slots, drawn):
        pairs.append((s, src, cell))
        # frames shown several times (stance, walk cycles): the best outline wins
        have = cells.setdefault(s["anim"], {})
        if s["frame"] not in have or fit > have[s["frame"]][0]:
            have[s["frame"]] = (fit, cell)
    cells = {anim: {f: c for f, (_, c) in have.items()} for anim, have in cells.items()}
    poor = ["%s/%d %.2f" % (s["anim"], s["frame"], fit) for s, (_, fit, _) in zip(slots, drawn) if fit < 0.7]
    print("outline agrees poorly:", ", ".join(poor) or "nowhere")
    # sprite cells for everything the result holds
    for anim in dict.fromkeys(s["anim"] for s in TL["slots"]):
        if anim == "idle" and not WITH_IDLE:
            continue
        want = {s["frame"] for s in TL["slots"] if s["anim"] == anim}
        have = cells.get(anim, {})
        if not have:
            print("not in the result:", anim)
            continue
        if set(have) != want:
            print("only in part: %s, frames %s missing" % (anim, sorted(want - set(have))))
        os.makedirs(os.path.join(HERE, anim), exist_ok=True)
        for f, cell in have.items():
            if TAKE is not None and (anim, f) not in TAKE:
                continue
            cell.save(os.path.join(HERE, anim, f"{f:03d}.png"))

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
