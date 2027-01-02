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
                 speak   from here on he may speak, before calm: things go on meanwhile
                 front   from here on he looks at us again with his arms down, so he may
                         be mirrored
                 says    [from, to, x, y, side] for each line of somebody who is in the same
                         pictures as he is: seconds of the scene, his mouth seen from the
                         referee's feet, side of the balloon; the lines are in
                         data/pranks.json (guests)
                 run     he runs away: from = step in which he starts, pace = pixels a step
                 crowd   those who gather round him, a few groups: play = the picture of the
                         group at each step, -1 = not there; their frames have a seventh
                         number, the pictures are drawn so much bigger, and their shadows are
                         painted into them already
                 near    [step, y], ...: up to that step all that is lower than y (seen from
                         the referee's feet) passes in front of the fighters
                 guests  those who walk through the whole picture, on a line of their own:
                         pictures a second, first and last picture (0 = the first of the
                         clip), play = the pictures, over and over again, from = the
                         picture at which play begins, x = where he is in picture 0, pace =
                         pixels from one picture to the next, ground = how far below the
                         referee's line he walks, size = the pictures are drawn so much
                         bigger, says = [from, to] seconds of the clip in which he says what
                         data/pranks.json has for him, mouth = seen from his feet, side =
                         of the balloon, glints = points of his suit, seen from where he
                         is, and a bit for each of his pictures in which there is white
                         cloth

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
# says = see above, in seconds of the scene, so wait and repeated parts count as well
# speak = second of the clip from which he may speak while things go on
# screen = "magenta" if somebody in it wears green; the colours are turned round for the cut
# stripes = black stripes wherever green and yellow cloth meet, half as wide as this (in
#         pixels of a clip 720 px high)
# sink = he falls a little behind the line he stood on; from, to (seconds of the clip)
#        and by how many pixels of the sprites the picture is moved down meanwhile
# sign = text for the empty board
# walk = somebody crosses the picture. In the clip he is there only as long as he is
#        inside of it; here he comes in at one edge of the screen and leaves at the other.
#        All in pictures of the clip (24 a second): cycle = after so many he is in the
#        same position again, clean = where he is whole and touches nobody, first, last =
#        when he comes and goes, behind = the referee is hidden, apart = he is free again,
#        look = the last picture in which he looks after him, speak = when he may begin to
#        speak, rest = [from, to] what follows when the man is gone, front = the first of
#        those in which he looks at us. big = size of the man, ground = how far in front
#        of the referee he walks, heard = the parts of the sound track.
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
    "kolkata": {"wait": 0.35, "cut": [[0.0, 4.04], [4.14, 5.95]], "calm": 5.25, "arm": 1, "fps": 15, "most": 20.0},
    # two lines are spoken, and both parts come twice: nobody reads as fast as he talks
    "negril": {"wait": 0.35, "cut": [[0.0, 37 / 12], [29 / 12, 55 / 12], [47 / 12, 7.9]], "calm": 7.0, "arm": 1, "most": 20.0, "screen": "magenta", "stripes": 4.6,
               "says": [[2.0, 4.2, -262, -452, -1]], "speak": 41 / 12},
    "namibia": {"wait": 0.35, "cut": [[0.0, 5.95]], "calm": 4.95, "arm": -1, "fps": 15, "most": 20.0},
    "toronto": {"fps": 15, "arm": 1, "walk": {
        "cycle": 28, "clean": [[21, 35], [64, 81]], "first": -52, "last": 150, "behind": 48, "apart": 64, "look": 100, "speak": 96,
        "rest": [[102, 118], [126, 142]], "front": 126, "big": 0.86, "ground": 58,
        "heard": [[4, 28], [28, 56], [0, 88], [60, 88], [60, 88], [60, 66], [102, 118], [126, 142]]}},
}

# A longer scene made of several clips, NAME_<clip>.mp4: some people walk by one after the
# other, in their clips on the spot, and the referee answers each of them with a clip of his
# own. Seconds of the scene, if nothing else is said.
# takes = what he does: [when it begins, clip, from, to in seconds of the clip, tempo, (only
#         every so manieth picture)]; in between he stands there. middle = column (of 1920) he stands on in a clip, if not
#         MIDDLE. run = the last take: from that second of the clip on he runs, the pictures
#         of a cycle (from, to) again and again. speak = when he may say the last word.
# guests = clip, tall = height in pixels of the sprites, pace = pixels of the clip his foot
#         on the ground moves from one picture to the next, cycle = pictures after which he
#         is in the same position again, fps = pictures a second in the game, passes = when he
#         is in front of the referee, asks = [second of his clip, second of the scene] that
#         belong together, says = [from, to] the balloon is there, use = [from, to] seconds of
#         his clip that may be used, mouth = [column, row] of 960, shadow = see cut_out.
SCENES = {
    "wien": {
        "fps": 24, "length": 13.9, "arm": 1, "ground": 58, "speak": 13.1,
        "takes": [[2.2, "kopf", 0.95, 2.15, 1.0], [4.55, "kopf", 3.7, 5.35, 1.3, 2], [6.2, "denken", 0.7, 2.0, 1.8, 2], [6.92, "denken", 2.3, 2.9, 1.0, 4],
                  [7.52, "denken", 4.4, 5.85, 1.3], [8.65, "blick", 0.55, 3.05, 3.0], [9.48, "nicken", 0.17, 1.42, 1.0], [10.73, "nicken", 3.0, 3.42, 1.5],
                  [11.0, "blick", 4.0, 9.0, 1.25]],
        "middle": {"blick": 430, "nicken": 430}, "run": [4.35, [5.2, 6.0]],
        "guests": [
            {"clip": "koch1", "tall": 430, "pace": 28.0, "cycle": 18, "fps": 24, "passes": 2.3, "asks": [1.6, 0.6], "says": [0.35, 2.4], "use": [0.1, 3.9], "mouth": [440, 268]},
            {"clip": "koch2", "tall": 428, "pace": 32.0, "cycle": 24, "fps": 22.5, "passes": 4.6, "asks": [1.5, 3.0], "says": [2.75, 4.85], "use": [0.1, 3.9], "mouth": [350, 225], "shadow": [834, [54, 62, 53]]},
            {"clip": "koch3", "tall": 363, "pace": 22.0, "cycle": 22, "fps": 34, "passes": 6.85, "asks": [1.7, 5.4], "says": [5.15, 6.95], "use": [0.1, 3.5], "mouth": [405, 225]},
            {"clip": "dirndl", "tall": 345, "pace": 18.0, "cycle": 28, "fps": 36, "passes": 9.1, "asks": [1.7, 8.3], "use": [0.1, 3.5], "mouth": [500, 190]}]},
}

# Animals come from all sides, sit down round the referee and look at him.
# come, stay = the two clips, frame = HEIGHT and FEET in each of them (see frames.py)
# alone = steps he stands there before that
# ahead = so many pictures before the clip begins they set out already, step = after so many
#         pictures the left, the right ones are in the same position again, pace = pixels of
#         the clip they walk from one picture to the next
# wide = [slope, picture]: up to that picture they walk a bit further out than in the clip (so
#         many pixels for each picture that is left), so that they come in at the edge of the
#         screen and not at the edge of the clip; deep = the same at the lower edge: [row, pixels]
# till = last picture of the first clip, blend = steps to get over to the second one
# takes = what he does in the second clip: [from, to in seconds, tempo]
# speak, calm = seconds of the second clip; noise = [clip, from, to, second of the second clip
#         (None: with the pictures)]
# near = goes into clips.json as it is: some walk by behind the fighters, some before them
CROWDS = {
    "sumapaz": {"come": ["kommen", [340, 800]], "stay": ["scham", [470, 840]], "fps": 12, "arm": 1, "alone": 3,
                "ahead": 12, "step": [20, 16], "pace": 5.3, "wide": [1.25, 106], "deep": [600, 20], "till": 116, "blend": 2,
                "takes": [[0.0, 0.5, 1.0], [0.5, 3.1, 0.72], [3.1, 4.0, 1.0], [4.0, 5.55, 0.60], [5.55, 7.5, 1.0]], "speak": 4.05, "calm": 6.5,
                "noise": [["kommen", 0.0, 4.9, None], ["scham", 3.1, 4.6, 3.1], ["scham", 6.35, 7.6, 6.35]], "near": [[31, 17], [38, 41]]},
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


def sounds(path, cut, wait, out, tempo=1.0, across=0.0, most=9.0):
    """The same parts of the sound track, as loud as those of the other clips.
    across = so many seconds it takes somebody to walk from left to right; most = dB."""
    parts, names = [], ""
    for i, (start, end) in enumerate(cut):
        n = end - start
        parts.append("[0:a]atrim=%g:%g,asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st=%g:d=0.01[p%d]" % (start, end, n - 0.01, i))
        names += "[p%d]" % i
    chain = ";".join(parts) + ";%sconcat=n=%d:v=0:a=1,aformat=sample_rates=44100:channel_layouts=mono,highpass=f=60,adelay=%d" % (names, len(cut), round(wait * 1000))
    if across:
        way = "min(t/%.3f\\,1)" % across
        near = "(0.35+0.65*sin(PI*%s))" % way
        chain += ",atempo=%.5f,asplit[l][r];[l]volume='%s*cos(PI*(0.12+0.26*%s))':eval=frame[l2];[r]volume='%s*sin(PI*(0.12+0.26*%s))':eval=frame[r2];[l2][r2]join=inputs=2:channel_layout=stereo" % (tempo, near, way, near, way)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", chain + ",ebur128=peak=true", "-f", "null", "-"],
                         capture_output=True, text=True).stderr.split("Summary:")[1]
    loud = float(log.split("I:")[1].split("LUFS")[0])
    peak = float(log.split("Peak:")[1].split("dBFS")[0])
    gain = min(LOUD - loud, most)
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


def striped(shot, wide):
    """A black stripe along every seam between green and yellow cloth, shaded like it."""
    r, g, b = (shot[..., n].astype(np.float32) for n in range(3))
    bright = shot.max(axis=2).astype(np.float32)
    green = (g > 1.12 * r) & (g > 1.25 * b) & (bright > 40)
    yellow = (r >= 1.02 * g) & (r < 1.55 * g) & (g > 2.4 * b) & (bright > 90)
    label, n = ndi.label(ndi.binary_opening(green | yellow, iterations=1))
    size = ndi.sum(label > 0, label, np.arange(1, n + 1))
    cloth = ndi.binary_closing(np.isin(label, 1 + np.where(size > 400)[0]), iterations=2)
    # which of the two it is on the whole there: smooth seams in spite of folds and light
    more = ndi.gaussian_filter((cloth & yellow).astype(np.float32) - (cloth & green), 3.2)
    sides = [ndi.binary_opening(cloth & (more * sign > 0.02), iterations=3) for sign in (1, -1)]
    near = [ndi.gaussian_filter(ndi.distance_transform_edt(~side), 1.2) for side in sides]
    w = np.clip(wide + 0.5 - np.maximum(*near), 0, 1) * ndi.gaussian_filter(ndi.binary_dilation(cloth).astype(np.float32), 0.7)
    shade = ndi.gaussian_filter(bright, 2.0) / 200.0
    black = np.stack([c * (0.55 + 0.75 * shade) for c in (30, 28, 31)], -1)
    return (shot * (1 - w[..., None]) + black * w[..., None]).round().astype(np.uint8)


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


def apart(shot):
    """The referee and the other one, each alone on the green."""
    rgb = shot.astype(np.int16)
    solid = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2]) < 100
    label, n = ndi.label(solid)
    h, w = solid.shape
    his = label[h * 2 // 3, w // 2 - 20:w // 2 + 20].max()
    size = ndi.sum(solid, label, np.arange(1, n + 1))
    size[his - 1] = 0
    back = np.median(shot[:20].reshape(-1, 3), axis=0)
    out = []
    for one in (his, 1 + int(np.argmax(size))):
        near = ndi.binary_dilation(label == one, iterations=4) & ((label == one) | (label == 0))
        out.append(np.where(near[..., None], shot, back).astype(np.uint8))
    return out


def walk(every, way, k, ox, oy):
    """Somebody walks by: what the referee does step by step (numbers of pictures), and
    the other one as [cells, entry]."""
    n, first, last = way["cycle"], way["first"], way["last"]
    steps = [0 if i < way["behind"] else max(way["apart"], min(i, way["look"])) for i in range(first, last + 1, 2)]
    calm = len(steps) - 1
    for a, b in way["rest"]:
        steps += list(range(a, b + 1, 2))
    clean = {i % n: i for a, b in way["clean"] for i in range(a, b + 1)}
    assert len(clean) == n, "pictures missing: %s" % sorted(set(range(n)) - set(clean))
    h = every.shape[1]
    alone_ = {p: apart(every[i])[1] for p, i in clean.items()}
    # his quiff: the black at the very top; he walks at an even pace
    top = {}
    for p, shot in alone_.items():
        dark = (shot.max(axis=2) < 60)[:h * 190 // 720]
        top[p] = np.where(dark)[1].mean()
    i = np.array([clean[p] for p in range(n)])
    pace, start = np.polyfit(i, [top[p] for p in range(n)], 1)
    f = k * way["big"]
    feet = max(np.where((s[..., 1].astype(int) - np.maximum(s[..., 0], s[..., 2])) < 60)[0].max() for s in alone_.values()) + 1
    cells, white = [], []
    for p in range(n):
        some, x0, y0, back = part(alone_[p])
        small = shrink(key(some, back), f).round().astype(np.uint8)
        small[small[..., 3] < 5] = 0
        ys, xs = np.where(small[..., 3] > 0)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        small = small[box[1]:box[3], box[0]:box[2]]
        left = x0 * f + box[0] - (start + clean[p] * pace) * f        # seen from his quiff
        upper = y0 * f + box[1] - feet * f + way["ground"] + LOWEST
        cells.append((small, (round(float(left), 1), round(float(upper), 1))))
        # where his suit is white all the time, seen from where he is
        field = np.zeros((600, 400), bool)
        y, x = np.where(ndi.binary_erosion((small[..., :3].min(axis=2) > 150) & (small[..., 3] > 250), iterations=1))
        x = np.round(x + left).astype(int) + 200
        y = np.round(y + upper).astype(int) + 500
        ok = (x >= 0) & (x < 400) & (y >= 0) & (y < 600)
        field[y[ok], x[ok]] = True
        white.append(field)
    white = np.array(white)
    ys, xs = np.where(white.sum(axis=0) > 0.3 * n)
    pick, rnd = [], np.random.default_rng(3)
    for j in rnd.permutation(len(xs)):
        if all(np.hypot(xs[j] - a, ys[j] - b) > 20 for a, b in pick):
            pick.append((int(xs[j]), int(ys[j])))
    return steps, calm, cells, {
        "fps": 30, "first": 0, "last": last - first, "from": -first, "ground": way["ground"],
        "x": round(float((start - MIDDLE * h / TALL + first * pace) * f), 1), "pace": round(float(pace * f), 3),
        "glints": [[a - 200, b - 500, sum(1 << p for p in range(n) if white[p, b, a])] for a, b in pick[:60]]}


def film(path):
    """All pictures, 24 a second."""
    w, h = (int(v) for v in subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], text=True).strip().split(","))
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def heard(path, rate=44100):
    """The sound track, one channel."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-af", "highpass=f=70", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"])
    return np.frombuffer(raw, np.float32)


def cut_out(shot, k, shadow=None):
    """One picture, trimmed, and where its corner lies in the clip at the size of the game.
    shadow = [row, [r, g, b]] painted on the green from that row on: away with it, each
    figure gets its shadow from the game."""
    if shadow:
        low = shot[shadow[0]:].astype(np.int16)
        spot = ndi.binary_opening(np.abs(low - shadow[1]).max(-1) < 34, iterations=2)
        spot = ndi.binary_dilation(spot, iterations=5) & (low[..., 1] >= 38) & (low[..., 1] >= low[..., 0] - 3)
        shot = shot.copy()
        shot[shadow[0]:][spot] = np.median(shot[:40].reshape(-1, 3), 0)
    some, x0, y0, back = part(shot)
    small = shrink(key(some, back), k).round().astype(np.uint8)
    small[small[..., 3] < 5] = 0
    label, n = ndi.label(small[..., 3] > 0, np.ones((3, 3)))
    if n > 1:                                 # specks somewhere else in the picture
        size = ndi.sum(small[..., 3] > 0, label, np.arange(1, n + 1))
        small[np.isin(label, 1 + np.where(size < (120 if shadow else 30))[0])] = 0
    ys, xs = np.where(small[..., 3] > 0)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return small[box[1]:box[3], box[0]:box[2]], x0 * k + box[0], y0 * k + box[1]


def passer(path, g, ground, length):
    """Somebody who walks on the spot in his clip: [cells, entry, where his sounds come from]."""
    every = film(path)
    step = np.array([99.0] + [np.abs(every[i][::4, ::4].astype(np.int16) - every[i - 1][::4, ::4]).mean() for i in range(1, len(every))])
    real = [i for i in range(len(every)) if step[i] > 0.35 * np.median(step)]           # no picture twice
    near = lambda t: int(np.argmin(np.abs(np.array(real) - t * 24)))
    tiny = every[real][:, ::4, ::4].astype(np.float32)
    far = lambda a, b: np.abs(tiny[a] - tiny[b]).mean()
    n, ask = g["cycle"], near(g["asks"][0])
    lo, hi = near(g["use"][0]), near(g["use"][1])
    start = min(range(lo, ask - n + 1), key=lambda i: far(i, i + n))
    wrap = lambda i: start + (i - start) % n
    end = min(range(ask + n, hi + 1), key=lambda i: far(i, wrap(i)))
    green = every[real[start]].astype(np.int16)
    solid = [(q[..., 1].astype(np.int16) - np.maximum(q[..., 0], q[..., 2])) < 20 for q in every[real[start:start + n]]]
    top = np.median([np.where(q.sum(1) > 6)[0].min() for q in solid])
    feet = np.percentile([np.where(q.sum(1) > 6)[0].max() for q in solid], 85) + 1
    middle = np.median([np.where(q[int(top):int(top) + 90])[1].mean() for q in solid])       # his head
    k = g["tall"] / (feet - top) * REFEREE                                                    # as big as on the screen
    pace = g["pace"] * k / REFEREE
    edge = MIDDLE / REFEREE + 330
    passes = g["passes"] * g["fps"]
    first = max(0, int(np.ceil(passes - edge / pace)))
    last = min(int(passes + edge / pace), int(length * g["fps"]))
    which = []
    for i in range(first, last + 1):
        j = ask + i - round(g["asks"][1] * g["fps"])
        which.append(j if start <= j < end else wrap(j))
    used = sorted(set(which))
    cells = []
    for j in used:
        small, left, upper = cut_out(every[real[j]], k, g.get("shadow"))
        cells.append((small, (round(float(left - middle * k), 1), round(float(upper - feet * k + ground * REFEREE), 1))))
    entry = {"fps": g["fps"], "first": first, "last": last, "from": first, "play": [used.index(j) for j in which],
             "x": round(float(-passes * pace), 1), "pace": round(float(pace), 3), "ground": ground, "size": round(1 / REFEREE, 4),
             "mouth": [round(float((g["mouth"][0] * every.shape[2] / 960 - middle) * k / REFEREE)), round(float((g["mouth"][1] * every.shape[1] / 960 - feet) * k / REFEREE))]}
    if "says" in g:
        entry["says"] = g["says"]
    print("  %-7s %d of %d pictures, pictures %d to %d of the clip, seams %.1f and %.1f (next to each other %.1f), %.0f px a second, here from %.1f to %.1f s" % (
        g["clip"], len(used), len(real), start, end, far(start, start + n), far(end, wrap(end)), np.median(step[1:]), pace * g["fps"] * REFEREE, first / g["fps"], last / g["fps"]))
    return cells, entry, [real[j] / 24 for j in which]


REFEREE = 0.86                # his size on the screen


def track(sound, seconds, fps, rate=44100):
    """The sounds that belong to pictures: seconds = where in the clip each of them is."""
    out, i = [], 0
    while i < len(seconds):
        j = i + 1
        while j < len(seconds) and 0 < seconds[j] - seconds[j - 1] < 0.3:
            j += 1
        a, b = seconds[i], (seconds[j - 1] + (seconds[j - 1] - seconds[i]) / max(j - 1 - i, 1)) if j - i > 1 else seconds[i] + 1 / 24
        n = round(j / fps * rate) - round(i / fps * rate)
        piece = np.interp(np.linspace(a, b, n, endpoint=False) * rate, np.arange(len(sound)), sound, right=0.0)
        soft = min(n // 2, 300)
        ramp = np.linspace(0, 1, soft)
        piece[:soft] *= ramp
        piece[n - soft:] *= ramp[::-1]
        out.append(piece)
        i = j
    return np.concatenate(out)


def scene(name, clips):
    """Several clips on one stage, see SCENES."""
    spec, rate = SCENES[name], 44100
    pool = multiprocessing.Pool(3)
    walkers = [pool.apply_async(passer, (os.path.join(clips, "%s_%s.mp4" % (name, g["clip"])), g, spec["ground"], spec["length"])) for g in spec["guests"]]
    fps, length = spec["fps"], spec["length"]
    films, loud = {}, {}
    for clip in {t[1] for t in spec["takes"]}:
        path = os.path.join(clips, "%s_%s.mp4" % (name, clip))
        films[clip], loud[clip] = film(path), heard(path)
    mix = np.zeros((round((length + 0.2) * rate), 2))

    def sound(piece, at, where, gain):
        """where = column of the screen, one number or one for each sample"""
        a = round(at * rate)
        piece = piece[:len(mix) - a] * gain
        w = np.clip(np.broadcast_to(where, piece.shape) if np.isscalar(where) else where[:len(piece)], -300, 2220) / 1920
        near = np.clip(1.25 - 0.9 * np.abs(w - 0.5), 0.0, 1.0)
        mix[a:a + len(piece), 0] += piece * near * np.cos(np.pi * (0.12 + 0.26 * w))
        mix[a:a + len(piece), 1] += piece * near * np.sin(np.pi * (0.12 + 0.26 * w))

    level = lambda s: 0.05 / max(np.sqrt(np.mean(np.square(s))), 1e-4)             # the clips are not equally loud
    # --- the referee
    steps = [None] * round(length * fps)
    takes = sorted(spec["takes"])
    for when, clip, a, b, tempo, *rest in takes:
        every = rest[0] if rest else 1
        n = round((b - a) / tempo * fps)
        for i in range(n):
            s = round(when * fps) + i
            if s < len(steps):
                steps[s] = (clip, int((a + i / fps * tempo) * 24 + 0.5) // every * every)
    off, cycle = spec["run"]
    runs = next(s for s, q in enumerate(steps) if q and q[0] == takes[-1][1] and q[1] >= off * 24)
    still = (takes[0][1], 0)
    steps = [q or still for q in steps]
    kept, play, memo, spot = [], [], {}, {}
    k0 = lambda clip: SPRITE / HEIGHT * TALL / films[clip].shape[1]

    def cell(clip, number):
        q = films[clip]
        k = k0(clip)
        small, left, upper = cut_out(q[min(number, len(q) - 1)], k)
        return small, (left - spec["middle"].get(clip, MIDDLE) * q.shape[1] / TALL * k, upper - (FEET * q.shape[1] / TALL * k - LOWEST))

    # how fast he runs: his middle in the pictures of the cycle
    clip = takes[-1][1]
    numbers = sorted({q[1] for q in steps[runs:] if q[0] == clip and cycle[0] * 24 <= q[1] < cycle[1] * 24})
    centre = []
    for i in numbers:
        c, (l, t) = cell(clip, i)
        centre.append(l + (c[..., 3].sum(0) * np.arange(c.shape[1])).sum() / c[..., 3].sum())
    speed = np.polyfit(numbers, centre, 1)[0]                                       # pixels for each picture of the clip
    tempo = takes[-1][4]
    pace = speed * 24 / fps * tempo
    size = len(numbers)
    for s in range(runs, len(steps)):
        if steps[s][1] > numbers[-1]:
            first = next(j for j in range(runs, len(steps)) if steps[j][1] == numbers[0])
            steps[s] = (clip, numbers[(s - first) % size])
    begin = centre[0] - pace * (steps.index((clip, numbers[0])) - runs)             # he is there when he starts
    for s, q in enumerate(steps):
        if q not in memo:
            small, (left, upper) = cell(*q)
            if s >= runs:
                left -= pace * (s - runs)
            one = (small, (round(float(left), 1), round(float(upper), 1)))
            at = next((i for i in range(len(kept) - 1, -1, -1) if same(kept[i], one)), None) if s < runs else None
            if at is None:
                at = len(kept)
                kept.append(one)
            memo[q] = at
        play.append(memo[q])
    print("  he starts at step %d (%.2f s), %.0f px a second, cycle of %d pictures, off the screen at %.2f s" % (
        runs, runs / fps, pace * fps * REFEREE, size, (runs + (MIDDLE / REFEREE + 100) / pace) / fps))
    for when, c, a, b, tempo, *_ in takes:
        n = min(round((b - a) / tempo * fps), len(steps) - round(when * fps))
        piece = track(loud[c], [steps[round(when * fps) + i][1] / 24 if tempo > 1 and round(when * fps) + i >= runs else a + i / fps * tempo for i in range(n)], fps)
        where = 960 + np.maximum(np.arange(len(piece)) / rate * fps + round(when * fps) - runs, 0) * pace * REFEREE
        sound(piece, when, where, level(loud[c]) * spec.get("loud", {}).get(c, 1.0))
    # --- the others
    guests = []
    for g, crowd in zip(spec["guests"], walkers):
        path = os.path.join(clips, "%s_%s.mp4" % (name, g["clip"]))
        cells, entry, where = crowd.get()
        entry["play"] = [i + len(kept) for i in entry["play"]]
        kept += cells
        guests.append(entry)
        noise = heard(path)
        piece = track(noise, where, g["fps"])
        col = 960 + (entry["x"] + entry["pace"] * (entry["first"] + np.arange(len(piece)) / rate * g["fps"])) * REFEREE
        sound(piece, entry["first"] / g["fps"], col, level(noise) * spec.get("loud", {}).get(g["clip"], 0.8))
    page, at = pack([c for c, _ in kept])
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, name + ".webp"), quality=88, method=4)
    temp = os.path.join(clips, name + "_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(rate), "-ac", "2", "-i", "-", temp], input=mix.astype(np.float32).tobytes(), check=True)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", temp, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]
    lufs = float(log.split("I:")[1].split("LUFS")[0])
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", temp, "-af", "volume=%.2fdB,alimiter=limit=0.8:level=disabled" % (LOUD - lufs), "-c:a", "libvorbis", "-q:a", "4", os.path.join(OUT, name + ".ogg")])
    os.remove(temp)
    entry = {"fps": fps, "calm": len(play) - 1, "speak": round(spec["speak"] * fps), "arm": spec["arm"], "play": play, "run": {"from": runs, "pace": round(float(pace), 3)},
             "frames": [[x, y, c.shape[1], c.shape[0], l, t] for (x, y), (c, (l, t)) in zip(at, kept)], "guests": guests}
    return name, entry, "%-12s %.1f s, %d steps, %d pictures, %d x %d, %d KB, %.1f LUFS %+.1f dB" % (
        name, len(play) / fps, len(play), len(kept), page.shape[1], page.shape[0], os.path.getsize(os.path.join(OUT, name + ".webp")) // 1024, lufs, LOUD - lufs)


def shaded(rgba):
    """With the shadow on the ground, as the game draws it for the fighters: the same picture
    squashed below the feet. Here each of them stands on a line of his own."""
    squash, alpha = 0.17, 0.30
    h, w = rgba.shape[:2]
    a = rgba[..., 3] / 255.0
    solid = a > 0.5
    some = solid.any(0)
    low = np.where(some, h - 1 - np.argmax(solid[::-1], 0), 0).astype(np.float32)
    feet = ndi.gaussian_filter1d(ndi.maximum_filter1d(low, 61), 14)               # the line through the feet, above the bellies
    more = int(h * squash) + 12
    out = np.zeros((h + more, w, 4), np.float32)
    Y, X = np.mgrid[:h + more, :w]
    lift = 4.0                                                                    # the feet stand in it
    up = feet[None, :] - (Y - feet[None, :] + lift) / squash
    # only where somebody really stands on that line, not where it leads over to the next one
    near = np.clip((46.0 - (feet - low)) / 20.0, 0, 1) * some * np.exp(-np.square(np.gradient(feet) / 0.55))
    dark = ndi.map_coordinates(a, [up, X], order=1, mode="constant") * (up <= feet[None, :] + 1) * np.clip((up - feet[None, :] + 120.0) / 50.0, 0, 1)
    dark *= ndi.gaussian_filter1d(near.astype(np.float32), 3)[None, :]
    dark = ndi.gaussian_filter(dark, 0.8) * alpha
    top = np.zeros((h + more, w), np.float32)
    top[:h] = a
    full = top + dark * (1 - top)
    col = np.zeros((h + more, w, 3), np.float32)
    col[:h] = rgba[..., :3]
    out[..., :3] = (col * top[..., None] + np.array([5, 8, 20]) * (dark * (1 - top))[..., None]) / np.maximum(full, 1e-3)[..., None]
    out[..., 3] = full * 255.0
    return out


def gather(name, clips, sheets):
    """Many come and sit down round him, see CROWDS."""
    spec, rate, fps = CROWDS[name], 44100, CROWDS[name]["fps"]
    clip = lambda n: os.path.join(clips, "%s_%s.mp4" % (name, n))
    come, stay = film(clip(spec["come"][0])), film(clip(spec["stay"][0]))
    (tall1, feet1), (tall2, feet2) = spec["come"][1], spec["stay"][1]
    h, w = come.shape[1:3]
    k1, k2 = (SPRITE / t * TALL / h for t in (tall1, tall2))                      # pixels of the clips -> of the sprites
    mid = w // 2
    hole = (SPRITE / k2 * 0.25 + 1) / 1.0                                          # half the room he needs in the second clip
    back = lambda shot: np.median(shot[:20].reshape(-1, 3), axis=0)

    def man(i):
        shot = stay[i].copy()
        shot[:, :int(mid - hole)] = shot[:, int(mid + hole):] = back(shot).astype(np.uint8)
        small, left, upper = cut_out(shot, k2)
        return small, (round(float(left - mid * k2), 1), round(float(upper - feet2 * h / TALL * k2 + LOWEST), 1))

    first = key(come[0].astype(np.float32), back(come[0]))[..., 3] > 8              # he stands still in the first clip
    first[:, :mid - 70] = first[:, mid + 70:] = False
    his = ndi.binary_dilation(first, iterations=4)

    def half(rgba, side):
        out = rgba.copy()
        if side:
            out[:, :mid] = 0
        else:
            out[:, mid:] = 0
        return out

    def moved(rgba, n, far, side):
        """far = so many pixels further out, and stretched a little towards the lower edge"""
        row, px = spec["deep"]
        pad = 320
        H, W = h + px, w + 2 * pad
        y = np.arange(H, dtype=np.float32)
        t = np.linspace(row, h, 400)
        src = np.where(y <= row, y, np.interp(y, t + px * ((t - row) / (h - row)) ** 2, t, right=h + 9))
        x = np.arange(W, dtype=np.float32) - pad + (far if side == 0 else -far)
        q = np.dstack([rgba[..., :3] * rgba[..., 3:] / 255.0, rgba[..., 3]]).astype(np.float32)
        for axis, at in ((0, src), (1, x)):                                         # first the rows, then the columns
            lo = np.floor(at).astype(int)
            part_ = (at - lo).astype(np.float32).reshape((-1, 1, 1) if axis == 0 else (1, -1, 1))
            inside = lambda n: ((n >= 0) & (n < q.shape[axis])).reshape(part_.shape)
            take = lambda n: np.take(q, np.clip(n, 0, q.shape[axis] - 1), axis) * inside(n)
            q = take(lo) * (1 - part_) + take(lo + 1) * part_
        return np.dstack([q[..., :3] * 255.0 / np.maximum(q[..., 3:], 1), q[..., 3]]), -pad

    def cell(rgba, x0, k, feet):
        """Trimmed, in the pixels of the clip, and where its corner lies in those of the sprites."""
        ys, xs = np.where(rgba[..., 3] > 4)
        if not len(xs):
            return None
        y0, left = max(ys.min() - 4, 0), max(xs.min() - 70, 0)
        q = shaded(rgba[y0:ys.max() + 2, left:xs.max() + 70]).round().clip(0, 255).astype(np.uint8)
        q[q[..., 3] < 5] = 0
        x0 += left
        edge = MIDDLE / REFEREE / k + 4                                             # what lies outside of the screen
        q[:, :max(0, int(mid - edge - x0))] = 0
        q[:, int(mid + edge - x0):] = 0
        ys, xs = np.where(q[..., 3] > 0)
        if not len(xs):
            return None
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        return q[box[1]:box[3], box[0]:box[2]], (round(float((x0 + box[0] - mid) * k), 1), round(float((y0 + box[1] - feet * h / TALL) * k + LOWEST), 1), round(k, 4))

    # --- the animals: first on their way, then they only sit there
    seat = key(stay[0].astype(np.float32), back(stay[0]))
    seat[:, int(mid - hole):int(mid + hole)] = 0
    small = np.zeros((h, w, 4), np.float32)                                         # the same at the size of the first clip
    t = shrink(seat, k2 / k1)
    y0, x0 = round(feet1 * h / TALL - feet2 * h / TALL * k2 / k1), round(mid - mid * k2 / k1)
    small[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] = t
    groups = [[], []]                                                              # cells of the left and of the right ones, step by step
    numbers = list(range(-spec["ahead"], spec["till"] + 1, 2))
    sky = 360 * h // 720                                                           # above there are no animals
    for i in numbers:
        for side in (0, 1):
            j = i + spec["step"][side] if i < 0 else i
            shot = np.zeros((h, w, 4), np.float32)
            shot[sky:] = key(come[j][sky:].astype(np.float32), back(come[j]))
            shot[his] = 0
            far = max(0.0, spec["wide"][0] * (spec["wide"][1] - i)) + (spec["step"][side] * spec["pace"] if i < 0 else 0)
            over = max(0, i - spec["till"] + 2 * spec["blend"]) / (2 * spec["blend"] + 2)
            if over:
                a = small[..., 3:] / 255 * over + shot[..., 3:] / 255 * (1 - over)
                shot = np.dstack([(small[..., :3] * small[..., 3:] * over + shot[..., :3] * shot[..., 3:] * (1 - over)) / 255 / np.maximum(a, 1e-3), a * 255])
            groups[side].append(cell(*moved(half(shot, side), j, far, side), k1, feet1))
    wait = len(numbers)
    for side in (0, 1):
        groups[side].append(cell(half(seat, side), 0, k2, feet2))
    # --- the referee
    when = [0.0] * (spec["alone"] + wait)
    for a, b, tempo in spec["takes"]:
        n = round((b - a) / tempo * fps)
        when += [a + i / fps * tempo for i in range(n)]
    kept, play, memo = [], [], {}
    for t in when:
        i = min(int(t * 24 + 0.5), len(stay) - 1) // 2 * 2                            # drawn twelve times a second
        if i not in memo:
            one = man(i)
            at = next((j for j in range(len(kept) - 1, max(len(kept) - 6, -1), -1) if same(kept[j], one)), None)
            if at is None:
                at = len(kept)
                kept.append(one)
            memo[i] = at
        play.append(memo[i])
    crowd = []
    for g in groups:
        line = [-1] * spec["alone"]
        for c in g:
            line.append(-1 if c is None else len(kept))
            if c is not None:
                kept.append(c)
        crowd.append({"play": line + [line[-1]] * (len(play) - len(line))})
    page, at = pack([c for c, _ in kept])
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, name + ".webp"), quality=88, method=4)
    near = lambda t: next(s for s in range(spec["alone"] + wait, len(when)) if when[s] >= t - 1e-6)
    # --- what is to be heard
    mix = np.zeros(round((len(play) / fps + 0.2) * rate))
    for n, a, b, t in spec["noise"]:
        sound = heard(clip(n))[round(a * rate):round(b * rate)].copy()
        sound *= 0.05 / max(np.sqrt(np.mean(np.square(sound))), 1e-4)
        ramp = np.linspace(0, 1, rate // 12)
        sound[:len(ramp)] *= ramp
        sound[-len(ramp):] *= ramp[::-1]
        o = round(((spec["alone"] + spec["ahead"] / 2 if t is None else near(t)) / fps) * rate)
        sound = sound[:len(mix) - o]
        mix[o:o + len(sound)] += sound
    temp = os.path.join(clips, name + "_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(rate), "-ac", "1", "-i", "-", temp], input=mix.astype(np.float32).tobytes(), check=True)
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", temp, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[1]
    lufs = float(log.split("I:")[1].split("LUFS")[0])
    subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", temp, "-af", "volume=%.2fdB,alimiter=limit=0.8:level=disabled" % (LOUD - lufs), "-c:a", "libvorbis", "-q:a", "4", os.path.join(OUT, name + ".ogg")])
    os.remove(temp)
    entry = {"fps": fps, "calm": near(spec["calm"]), "speak": near(spec["speak"]), "arm": spec["arm"], "play": play, "crowd": crowd, "near": spec["near"],
             "frames": [[x, y, c.shape[1], c.shape[0], *to] for (x, y), (c, to) in zip(at, kept)]}
    return name, entry, "%-12s %.1f s, %d steps, %d pictures, %d x %d, %d KB, sit at step %d, speaks at step %d, calm at step %d, %.1f LUFS %+.1f dB" % (
        name, len(play) / fps, len(play), len(kept), page.shape[1], page.shape[0], os.path.getsize(os.path.join(OUT, name + ".webp")) // 1024, spec["alone"] + wait, entry["speak"], entry["calm"], lufs, LOUD - lufs)


def make(name, clips, sheets):
    spec = CLIPS[name]
    fps = spec.get("fps", 12)
    clip = os.path.join(clips, name + ".mp4")
    way = spec.get("walk")
    shots, when = frames(clip, 24 if way else fps, spec.get("cut", [[0.0, 7.0]]))
    if "stripes" in spec:
        shots = [striped(s, spec["stripes"]) for s in shots]
    turned_ = spec.get("screen") == "magenta"                # the opposite of magenta is green
    if turned_:
        shots = [255 - s for s in shots]
    if "sign" in spec:
        shots = letter(shots, spec["sign"])
    before = round(spec.get("wait", 0) * fps)
    shots, when = [alone(shots[0])] * before + shots, [-1.0] * before + when
    h, w = shots[0].shape[:2]
    k = SPRITE / HEIGHT * TALL / h                       # pixels of the clip -> of the sprites
    ox, oy = MIDDLE * h / TALL * k, FEET * h / TALL * k - LOWEST
    guest = []
    if way:
        every = np.array(shots)
        numbers, calm, guest, walker = walk(every, way, k, ox, oy)
        free = {i: apart(every[i])[0] if i < way["rest"][0][0] else alone(every[i]) for i in set(numbers)}
        shots, when = [free[i] for i in numbers], [i / 24 for i in numbers]
    fade = np.clip(np.minimum(np.arange(w + GRID), w - 1 - np.arange(w + GRID)) * k / SIDE, 0, 1)
    kept, play = [], []
    sink = spec.get("sink", [0, 1, 0])
    done = {}
    for shot, t in zip(shots, when):
        if round(t * 24) in done:                            # a part that is shown again
            play.append(done[round(t * 24)])
            continue
        some, x0, y0, back = part(shot)
        rgba = key(some, back)
        if turned_:
            rgba[..., :3] = 255 - rgba[..., :3]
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
        done[round(t * 24)] = at
    man, kept = len(kept), kept + guest
    page, at = pack([c for c, _ in kept])
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(page, "RGBA").save(os.path.join(OUT, name + ".webp"), quality=88, method=4)
    near = lambda t: len(when) - 1 - int(np.argmin(np.abs(np.array(when[::-1]) - t)))
    entry = {"fps": fps, "calm": calm if way else near(spec["calm"]), "arm": spec["arm"], "play": play,
             "frames": [[x, y, c.shape[1], c.shape[0], l, t] for (x, y), (c, (l, t)) in zip(at, kept)]}
    if "still" in spec:
        entry["still"] = play[near(spec["still"])]
    if "says" in spec:
        entry["says"] = spec["says"]
        entry["speak"] = near(spec["speak"])
    if way:
        entry["speak"] = (way["speak"] - way["first"]) // 2
        entry["front"] = len(numbers) - 1 - numbers[::-1].index(way["front"])
        entry["guests"] = [dict(walker, play=list(range(man, len(kept))))]
    parts = [[a / 24, b / 24] for a, b in way["heard"]] if way else spec["cut"]
    loud, peak, gain = sounds(clip, parts, spec.get("wait", 0), os.path.join(OUT, name + ".ogg"),
                              *((fps / 12, (way["last"] - way["first"]) / 24 / (fps / 12), 20.0) if way else ()))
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
    names = args[1:] or [n for n in CLIPS if os.path.exists(os.path.join(args[0], n + ".mp4"))] + [
        n for n in SCENES if os.path.exists(os.path.join(args[0], "%s_%s.mp4" % (n, SCENES[n]["guests"][0]["clip"])))] + [
        n for n in CROWDS if os.path.exists(os.path.join(args[0], "%s_%s.mp4" % (n, CROWDS[n]["come"][0])))]
    with multiprocessing.Pool(4) as pool:
        done = pool.starmap(make, [(n, args[0], opts.get("sheets")) for n in names if n in CLIPS])
    done += [scene(n, args[0]) for n in names if n in SCENES] + [gather(n, args[0], opts.get("sheets")) for n in names if n in CROWDS]
    path = os.path.join(OUT, "clips.json")
    book = json.load(open(path)) if os.path.exists(path) else {}
    for name, entry, text in done:
        print(text)
        book[name] = entry
    with open(path, "w") as f:
        f.write("{\n" + ",\n".join("  %s: %s" % (json.dumps(n), json.dumps(book[n])) for n in sorted(book)) + "\n}\n")


if __name__ == "__main__":
    main()
