"""Build an animation the motion transfer did not deliver from drawn cells of
other animations.

    python3 tools/motion_test/reuse_poses.py ANIM

In the air a pose is the same drawing whichever way it is turned: a forward
somersault runs through the poses of a backward one. For every Blender frame of
ANIM this looks for a Blender frame that is already drawn and shows the same
pose after turning and shifting it in the picture plane, and applies that turn
and shift to the drawn cell. Writes nothing when a frame has no match (the
handstand of the flik-flak occurs in no other move).

Writes art/motion_test/<ANIM>/NNN.png and art/motion_test/keyframes_<ANIM>.jpg.
"""
import json
import math
import multiprocessing
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(REPO, "art", "motion_test")
BLENDER = os.path.join(REPO, "build", "frames")
META = json.load(open(os.path.join(REPO, "assets", "karateka", "karateka.json")))
MIN_OVERLAP = 0.70          # outline overlap (intersection / union) that counts as the same pose
TURN_COST = 0.05            # prefer little turning: cost per degree, in colour levels


def path(root, anim, i):
    return os.path.join(root, anim, "%03d.png" % i)


def premultiplied(im):
    a = np.asarray(im.convert("RGBA"), np.float32).copy()
    a[..., :3] *= a[..., 3:] / 255.0
    return a


def straight(a):
    out = a.copy()
    out[..., :3] = np.where(a[..., 3:] > 0, a[..., :3] * 255.0 / np.maximum(a[..., 3:], 1e-3), 0)
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def centre(a):
    ys, xs = np.mgrid[:a.shape[0], :a.shape[1]]
    s = a[..., 3].sum()
    return (a[..., 3] * xs).sum() / s, (a[..., 3] * ys).sum() / s


def move(a, src, deg, dst, size):
    """Turn a counter-clockwise by deg around src and put src at dst."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = (c, -s, src[0] - c * dst[0] + s * dst[1], s, c, src[1] - s * dst[0] - c * dst[1])
    return np.dstack([np.asarray(Image.fromarray(a[..., k]).transform(size, Image.AFFINE, m, Image.BICUBIC))
                      for k in range(4)])


def compare(x, y):
    mx, my = x[..., 3] > 90, y[..., 3] > 90
    union = mx | my
    return float((mx & my).sum() / union.sum()), float(np.abs(x - y)[union].mean())


class Pose:
    """One Blender frame at a reduced scale f."""
    def __init__(self, anim, i, f):
        im = Image.fromarray(premultiplied(Image.open(path(BLENDER, anim, i))).clip(0, 255).astype(np.uint8), "RGBA")
        self.a = np.asarray(im.resize((round(600 * f), round(580 * f)), Image.BOX), np.float32)
        self.c = centre(self.a)


def fit(target, cand, f, degs, reach, step):
    """Best (cost, overlap, deg, dx, dy) for cand on target; dx, dy in cell pixels."""
    n = round(440 * f)
    mid = (n / 2, n / 2)
    x = move(target.a, target.c, 0, mid, (n, n))
    best = None
    for deg in degs:
        for dx in np.arange(-reach, reach + 1e-6, step):
            for dy in np.arange(-reach, reach + 1e-6, step):
                y = move(cand.a, cand.c, deg, (mid[0] + dx * f, mid[1] + dy * f), (n, n))
                o, d = compare(x, y)
                cost = d + TURN_COST * abs(deg)
                if best is None or cost < best[0]:
                    best = (cost, o, deg, float(dx), float(dy))
    return best


def search(job):
    """The best drawn frame for one Blender frame of the animation."""
    anim, i, drawn = job
    t = Pose(anim, i, 0.1)
    rough = sorted((fit(t, Pose(*k, 0.1), 0.1, range(-180, 180, 10), 0, 1), k) for k in drawn)[:8]
    t = Pose(anim, i, 0.4)
    best = None
    for (_, _, deg, _, _), k in rough:
        p = Pose(*k, 0.4)
        r = fit(t, p, 0.4, range(deg - 9, deg + 10, 3), 0, 1)
        r = fit(t, p, 0.4, range(r[2] - 2, r[2] + 3), 5, 2.5)
        if best is None or r < best[0]:
            best = (r, k)
    return best


def main():
    anim = sys.argv[1]
    n = META["animations"][anim]["frames"]
    drawn = [(a, i) for a, m in META["animations"].items() if a != anim
             for i in range(m["frames"]) if os.path.exists(path(HERE, a, i))]
    with multiprocessing.Pool() as pool:
        found = pool.map(search, [(anim, i, drawn) for i in range(n)], chunksize=1)
    plan, bad = [], []
    for i, ((_, o, deg, dx, dy), k) in enumerate(found):
        print("%s/%03d: %s/%03d turned %+d deg, overlap %.2f%s"
              % (anim, i, *k, deg, o, "" if o >= MIN_OVERLAP else "  <- no match"))
        plan.append((k, deg, dx, dy))
        if o < MIN_OVERLAP:
            bad.append(i)
    if bad:
        sys.exit("no drawn pose for frames %s: nothing written" % bad)

    os.makedirs(os.path.join(HERE, anim), exist_ok=True)
    tw, th = 120, 125
    sheet = Image.new("RGB", (tw * n, 2 * th + 26), "white")
    ImageDraw.Draw(sheet).text((6, 4), anim, fill="black", font=ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18))
    for i, (k, deg, dx, dy) in enumerate(plan):
        target, source = premultiplied(Image.open(path(BLENDER, anim, i))), premultiplied(Image.open(path(BLENDER, *k)))
        cell = Image.open(path(HERE, *k))
        if deg or dx or dy or anim != k[0]:
            tc, sc = centre(target), centre(source)
            cell = straight(move(premultiplied(cell), sc, deg, (tc[0] + dx, tc[1] + dy), (600, 580)).clip(0, 255))
        cell.save(path(HERE, anim, i))
        for j, im in enumerate((Image.open(path(BLENDER, anim, i)).convert("RGBA"), cell)):
            tile = Image.new("RGBA", (600, 580), (225, 228, 232, 255))
            tile.alpha_composite(im)
            sheet.paste(tile.crop((40, 20, 560, 560)).resize((tw, th), Image.LANCZOS).convert("RGB"), (i * tw, 26 + j * th))
    sheet.save(os.path.join(HERE, "keyframes_%s.jpg" % anim), quality=88)
    print("written: %d frames" % n)


if __name__ == "__main__":
    main()
