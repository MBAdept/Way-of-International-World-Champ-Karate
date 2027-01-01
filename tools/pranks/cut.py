"""Cut the clips in which something happens to the referee into frames for the game.

    python3 -I tools/pranks/cut.py CLIPS_DIR [NAME ...] [--sheets=DIR]

CLIPS_DIR holds NAME.mp4 for the entries of CLIPS below (art/pranks/README.md says
where they come from): videos on flat green that begin on start.png of
tools/pranks/frames.py and end with his arm raised. Writes to assets/pranks:

    NAME.webp    all pictures, trimmed and packed
    NAME.ogg     the sounds, cut in the same places
    clips.json   fps     pictures a second
                 play    which picture comes when; he often stands still, and a picture
                         that looks the same is not kept twice
                 frames  [x, y, width, height, left, top] each: place in the packed
                         picture, and where its upper left corner lies, seen from the
                         point between his feet, in pixels of the sprites (he is 364 px
                         tall, as in the cells of tools/characters/referee.py)
                 calm    from here on nothing happens any more, next he raises his arm
                 arm     on which side of the picture he raises it, 1 = right
                 still   what he looks like with arms down when it is over (if he keeps
                         something)

Needs numpy, scipy, Pillow and ffmpeg.
"""
import json
import multiprocessing
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(REPO, "assets", "pranks")
# the same as in frames.py, for a picture 1080 px high
HEIGHT, MIDDLE, FEET, TALL = 600, 960, 990, 1080
SPRITE = 364                  # his height in the cells of the sprites
LOWEST = 5                    # the cells have the toes this far below the ground line
SIDE = 46                     # the edges of the picture fade: whoever comes in there
PAGE, PAD = 4096, 2
GRID = 100                    # 720 px high: 100 px of the clip are 91 of the sprites
LOUD = -21.0                  # LUFS
FONT = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
SAME = 0.55                   # mean difference (0..255) up to which two pictures are one

# cut = the parts that are used, one after the other, in seconds of the clip
# wait = seconds he stands there alone before that, if somebody comes at once
# calm, still = in seconds of the clip, see above
# sink = he falls a little behind the line he stood on; from, to (seconds of the clip)
#        and by how many pixels of the sprites the picture is moved down meanwhile
# sign = text for the empty board
CLIPS = {
    "dojo": {"cut": [[0.0, 2.55], [2.95, 5.2]], "calm": 5.1, "arm": -1},
    "sevilla": {"cut": [[0.6, 2.75], [3.25, 5.15]], "calm": 4.3, "arm": 1},
    "krakau": {"wait": 0.4, "cut": [[0.0, 5.5]], "calm": 3.95, "arm": -1},
    "machu_picchu": {"wait": 0.3, "cut": [[0.0, 6.75]], "calm": 5.85, "arm": 1},
    "madagaskar": {"cut": [[0.1, 6.9]], "calm": 6.15, "arm": 1},
    "memphis": {"wait": 0.4, "cut": [[0.0, 5.3]], "calm": 4.0, "arm": 1, "sign": ["ELVIS", "IS ALIVE!"]},
    "bukhansan": {"wait": 0.3, "cut": [[0.0, 6.65]], "calm": 5.9, "arm": 1},
    # the surfer turns round twice and he ducks once; the first time is shown twice
    "sydney": {"wait": 0.25, "cut": [[0.0, 3.75], [2.5, 5.05], [5.5, 6.4]], "calm": 5.0, "arm": 1, "sink": [4.33, 4.5, 62]},
    "sakkara": {"wait": 0.2, "cut": [[0.0, 5.17], [5.5, 6.45]], "calm": 5.15, "arm": 1},
    "bergen": {"cut": [[0.85, 4.6]], "calm": 3.4, "arm": 1, "fps": 24},
    "rio": {"wait": 0.4, "cut": [[0.0, 4.6], [4.85, 5.8]], "calm": 4.55, "arm": -1, "still": 4.55},
    "istanbul": {"cut": [[0.4, 0.95], [1.2, 4.3], [5.3, 6.5]], "calm": 4.2, "arm": -1},
}


def frames(path, fps, cut):
    """The pictures of all parts, and for each the second of the clip it comes from."""
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", path]))
    w, h = (probe["streams"][0][k] for k in ("width", "height"))
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    every = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    when = [t for start, end in cut for t in np.arange(start, end - 1e-6, 1.0 / fps)]
    return [every[min(int(t * 24 + 0.5), len(every) - 1)] for t in when], when


def alone(shot):
    """Without anybody at the sides."""
    out, w, side = shot.copy(), shot.shape[1], shot.shape[0] * 200 // 720
    out[:, :w // 2 - side] = out[:, w // 2 + side:] = np.median(shot[:20].reshape(-1, 3), axis=0)
    return out


def sounds(path, cut, wait, out):
    """The same parts of the sound track, as loud as those of the other clips."""
    parts, names = [], ""
    for i, (start, end) in enumerate(cut):
        n = end - start
        parts.append("[0:a]atrim=%g:%g,asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st=%g:d=0.01[p%d]" % (start, end, n - 0.01, i))
        names += "[p%d]" % i
    chain = ";".join(parts) + ";%sconcat=n=%d:v=0:a=1,aformat=sample_rates=44100:channel_layouts=mono,highpass=f=60,adelay=%d" % (names, len(cut), round(wait * 1000))
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", chain + ",ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr.split("Summary:")[1]
    loud = float(log.split("I:")[1].split("LUFS")[0])
    peak = float(log.split("Peak:")[1].split("dBFS")[0])
    gain = min(LOUD - loud, 9.0)
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", path, "-filter_complex",
                           chain + ",volume=%.2fdB,alimiter=limit=0.8:level=disabled" % gain, "-c:a", "libvorbis", "-q:a", "4", out])
    return loud, peak, gain


def board(rgb):
    """Middle, direction to the right and size of the empty white board; only its points
    if a part of it is not in the picture yet; None if there is none."""
    bright = (rgb.min(axis=2) > 205) & (rgb.max(axis=2) - rgb.min(axis=2) < 40)
    label, n = ndi.label(ndi.binary_erosion(bright, iterations=2))
    if not n:
        return None
    size = ndi.sum(label > 0, label, np.arange(1, n + 1))
    edge = [i for i in np.unique(label[:, :4]) if i and size[i - 1] > 60]
    if edge:                                  # it is just coming in from the left
        ys, xs = np.where(label == edge[0])
        return xs, ys
    best = 1 + int(np.argmax(size))
    ys, xs = np.where(label == best)
    if len(xs) < 1500 or not 0.9 < len(xs) / box_area(xs, ys):
        return None
    return turned(xs, ys)


def turned(xs, ys):
    """The smallest turned rectangle around the points."""
    best = None
    for deg in np.arange(-35, 35.5, 0.5):
        d = np.array([np.cos(np.radians(deg)), np.sin(np.radians(deg))])
        u, v = xs * d[0] + ys * d[1], -xs * d[1] + ys * d[0]
        w, h = u.max() - u.min() + 1, v.max() - v.min() + 1
        if best is None or w * h < best[0]:
            cu, cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
            best = (w * h, np.array([cu * d[0] - cv * d[1], cu * d[1] + cv * d[0]]), d, w, h)
    return best[1:]


def box_area(xs, ys):
    _, _, w, h = turned(xs[::7], ys[::7])
    return w * h


def letter(shots, lines):
    """Write on the board wherever it is in the picture."""
    found = [board(s) for s in shots]
    whole = [f for f in found if f is not None and len(f) == 4]
    W, H = (float(np.median([f[i] for f in whole])) for i in (2, 3))
    big = 8
    text = Image.new("L", (int(W * big), int(H * big)), 0)
    draw = ImageDraw.Draw(text)
    y = text.height * 0.10
    for n, line in enumerate(lines):
        tall = text.height * (0.44 if n == 0 else 0.36)
        size = 400
        while True:
            font = ImageFont.truetype(FONT, size)
            l, t, r, b = draw.textbbox((0, 0), line, font=font)
            if b - t <= tall * 0.86 and r - l <= text.width * 0.88:
                break
            size -= 4
        draw.text(((text.width - (r - l)) / 2 - l, y - t), line, font=font, fill=255, stroke_width=size // 40, stroke_fill=255)
        y += tall
    out = []
    for shot, f in zip(shots, found):
        if f is not None:
            if len(f) == 4:
                mid, d = f[:2]
            else:                             # as it is turned later; the lower right corner comes first
                d = whole[0][1]
                mid = d * ((f[0] * d[0] + f[1] * d[1]).max() - W / 2) + np.array([-d[1], d[0]]) * ((f[1] * d[0] - f[0] * d[1]).max() - H / 2)
            # picture -> text
            kx, ky = text.width / W, text.height / H
            m = (d[0] * kx, d[1] * kx, text.width / 2 - (mid @ d) * kx,
                 -d[1] * ky, d[0] * ky, text.height / 2 - (-mid[0] * d[1] + mid[1] * d[0]) * ky)
            s = 4
            big_mask = text.transform((shot.shape[1] * s, shot.shape[0] * s), Image.AFFINE,
                                      (m[0] / s, m[1] / s, m[2], m[3] / s, m[4] / s, m[5]), Image.BILINEAR)
            mask = np.asarray(big_mask.resize((shot.shape[1], shot.shape[0]), Image.BOX), np.float32)[..., None] / 255.0
            shot = (shot * (1 - mask) + np.array([176, 22, 30]) * mask).round().astype(np.uint8)
        out.append(shot)
    print("  board found in %d of %d pictures, %d x %d" % (len([f for f in found if f]), len(shots), W, H))
    return out


def part(rgb):
    """The part with something in it, and its corner. The corners are multiples of GRID,
    so that they fall on whole pixels when it is made smaller."""
    back = np.median(np.concatenate([rgb[:20:3].reshape(-1, 3), rgb[:, :6].reshape(-1, 3), rgb[:, -6:].reshape(-1, 3)]), axis=0)
    h, w = rgb.shape[:2]
    full = np.empty((-(-h // GRID) * GRID, -(-w // GRID) * GRID, 3), np.uint8)
    full[:] = back.astype(np.uint8)
    full[:h, :w] = rgb
    some = full[::2, ::2].astype(np.int16)
    there = (some[..., 1] - np.maximum(some[..., 0], some[..., 2])) < 0.86 * (back[1] - max(back[0], back[2]))
    ys, xs = np.where(ndi.binary_opening(there))
    lo = [max(int(v.min()) * 2 - 8, 0) // GRID * GRID for v in (ys, xs)]
    hi = [-(-(int(v.max()) * 2 + 8) // GRID) * GRID for v in (ys, xs)]
    return full[lo[0]:hi[0], lo[1]:hi[1]], lo[1], lo[0], back


def key(rgb, back):
    """Straight RGBA. The green of the screen is taken out of mixed pixels."""
    rgb = rgb.astype(np.float32)
    spill = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    full = max(back[1] - max(back[0], back[2]), 60.0)
    alpha = np.clip(1.08 - 1.30 * spill / full, 0.0, 1.0)
    # specks of noise on the screen are not part of the picture
    solid = ndi.binary_opening(alpha > 0.35, iterations=1)
    label, n = ndi.label(ndi.binary_dilation(solid, iterations=3))
    if n:
        size = ndi.sum(solid, label, np.arange(1, n + 1))
        alpha *= np.isin(label, 1 + np.where(size > 24)[0])
    else:
        alpha *= 0
    a = alpha[..., None]
    col = np.clip((rgb - (1 - a) * back) / np.maximum(a, 0.05), 0, 255)
    col[..., 1] = np.minimum(col[..., 1], np.maximum(col[..., 0], col[..., 2]) + 6)
    return np.dstack([col, alpha * 255.0])


def shrink(rgba, k):
    """To the size of the sprites, with the colours weighted by their opacity."""
    h, w = rgba.shape[:2]
    size = (round(w * k), round(h * k))
    a = rgba[..., 3:] / 255.0
    pre = np.dstack([rgba[..., :3] * a, rgba[..., 3]])
    pre = np.dstack([np.asarray(Image.fromarray(pre[..., n].astype(np.float32)).resize(size, Image.LANCZOS)) for n in range(4)])
    alpha = np.clip(pre[..., 3:], 0, 255)
    return np.dstack([np.clip(pre[..., :3] * 255.0 / np.maximum(alpha, 1), 0, 255), alpha])


def pack(cells):
    """Rows of similar height; returns the picture and the place of each cell."""
    order = sorted(range(len(cells)), key=lambda i: -cells[i].shape[0])
    width = min(PAGE, max(1024, int(np.ceil(np.sqrt(sum(c.shape[0] * c.shape[1] for c in cells)) * 1.15 / 256) * 256)))
    at, x, y, row = [None] * len(cells), 0, 0, 0
    for i in order:
        h, w = cells[i].shape[:2]
        if x + w + PAD > width:
            x, y, row = 0, y + row + PAD, 0
        at[i] = (x, y)
        x, row = x + w + PAD, max(row, h)
    page = np.zeros((int(np.ceil((y + row) / 4) * 4), width, 4), np.uint8)
    for (x, y), c in zip(at, cells):
        page[y:y + c.shape[0], x:x + c.shape[1]] = c
    return page, at


def same(a, b):
    """Are two cells (pixels and place) as good as the same picture?"""
    (pa, wa), (pb, wb) = a, b
    if max(abs(wa[0] - wb[0]), abs(wa[1] - wb[1]), abs(pa.shape[0] - pb.shape[0]), abs(pa.shape[1] - pb.shape[1])) > 2:
        return False
    x0, y0 = min(wa[0], wb[0]), min(wa[1], wb[1])
    h = int(max(wa[1] + pa.shape[0], wb[1] + pb.shape[0]) - y0) + 1
    w = int(max(wa[0] + pa.shape[1], wb[0] + pb.shape[1]) - x0) + 1
    both = np.zeros((2, h, w, 4), np.float32)
    for n, (p, at) in enumerate((a, b)):
        y, x = int(round(at[1] - y0)), int(round(at[0] - x0))
        both[n, y:y + p.shape[0], x:x + p.shape[1]] = p
    both[..., :3] *= both[..., 3:] / 255.0
    diff = np.abs(both[0] - both[1])
    # on the whole, and nowhere a part that has moved
    return diff.mean() < SAME * 4 and ndi.uniform_filter(diff.mean(axis=2), 9).max() < 26


def make(name, clips, sheets):
    spec = CLIPS[name]
    fps = spec.get("fps", 12)
    clip = os.path.join(clips, name + ".mp4")
    shots, when = frames(clip, fps, spec["cut"])
    if "sign" in spec:
        shots = letter(shots, spec["sign"])
    before = round(spec.get("wait", 0) * fps)
    shots, when = [alone(shots[0])] * before + shots, [-1.0] * before + when
    h, w = shots[0].shape[:2]
    k = SPRITE / HEIGHT * TALL / h                       # pixels of the clip -> of the sprites
    ox, oy = MIDDLE * h / TALL * k, FEET * h / TALL * k - LOWEST
    fade = np.clip(np.minimum(np.arange(w + GRID), w - 1 - np.arange(w + GRID)) * k / SIDE, 0, 1)
    kept, play = [], []
    sink = spec.get("sink", [0, 1, 0])
    for shot, t in zip(shots, when):
        some, x0, y0, back = part(shot)
        rgba = key(some, back)
        rgba[..., 3] *= fade[x0:x0 + rgba.shape[1]]
        down = sink[2] * np.clip((t - sink[0]) / (sink[1] - sink[0]), 0, 1)
        small = shrink(rgba, k).round().astype(np.uint8)
        small[small[..., 3] < 5] = 0
        ys, xs = np.where(small[..., 3] > 0)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        cell = (small[box[1]:box[3], box[0]:box[2]], (round(float(x0 * k + box[0] - ox), 1), round(float(y0 * k + box[1] - oy + down), 1)))
        at = next((i for i in range(len(kept) - 1, max(len(kept) - 6, -1), -1) if same(kept[i], cell)), None)
        if at is None:
            at = len(kept)
            kept.append(cell)
        play.append(at)
    page, at = pack([c for c, _ in kept])
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, name + ".webp"), quality=88, method=4)
    near = lambda t: len(when) - 1 - int(np.argmin(np.abs(np.array(when[::-1]) - t)))
    entry = {"fps": fps, "calm": near(spec["calm"]), "arm": spec["arm"], "play": play,
             "frames": [[x, y, c.shape[1], c.shape[0], l, t] for (x, y), (c, (l, t)) in zip(at, kept)]}
    if "still" in spec:
        entry["still"] = play[near(spec["still"])]
    loud, peak, gain = sounds(clip, spec["cut"], spec.get("wait", 0), os.path.join(OUT, name + ".ogg"))
    text = "%-12s %.1f s, %d steps, %d pictures, %d x %d, %d KB, calm at step %d, %.1f LUFS %+.1f dB" % (
        name, len(play) / fps, len(play), len(kept), page.shape[1], page.shape[0],
        os.path.getsize(os.path.join(OUT, name + ".webp")) // 1024, entry["calm"], loud, gain)
    if sheets:
        cols, cw, ch = 10, 260, 139
        step = fps // 6
        pick = list(range(0, len(play), step))
        sheet = Image.new("RGB", (cols * cw, -(-len(pick) // cols) * ch), (150, 130, 112))
        draw = ImageDraw.Draw(sheet)
        for n, i in enumerate(pick):
            cell, (l, t) = kept[play[i]]
            one = Image.new("RGBA", (round(w * k), round(h * k)))
            one.paste(Image.fromarray(cell, "RGBA"), (round(l + ox), round(t + oy)))
            one = one.resize((cw, ch))
            sheet.paste(one, (n % cols * cw, n // cols * ch), one)
            draw.text((n % cols * cw + 4, n // cols * ch + 2), "%d%s" % (i, " calm" if i <= entry["calm"] < i + step else ""), fill=(255, 255, 255))
        sheet.save(os.path.join(sheets, name + "_cut.jpg"), quality=88)
    return name, entry, text


def main():
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = args[1:] or [n for n in CLIPS if os.path.exists(os.path.join(args[0], n + ".mp4"))]
    with multiprocessing.Pool(4) as pool:
        done = pool.starmap(make, [(n, args[0], opts.get("sheets")) for n in names])
    path = os.path.join(OUT, "clips.json")
    book = json.load(open(path)) if os.path.exists(path) else {}
    for name, entry, text in done:
        print(text)
        book[name] = entry
    with open(path, "w") as f:
        f.write("{\n" + ",\n".join("  %s: %s" % (json.dumps(n), json.dumps(book[n])) for n in sorted(book)) + "\n}\n")


if __name__ == "__main__":
    main()
