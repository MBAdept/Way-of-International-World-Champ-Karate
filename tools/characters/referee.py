"""Build the drawn referee's sprite cells from still pictures.

    python3 tools/characters/referee.py

He stands still and lifts one arm, so he needs no motion transfer: every arm
position is a picture of its own (art/characters/referee/*.jpg, edits of
stand.jpg). Head, trunk and legs always come from the same picture, only the
raised arm is taken from the others. That way nothing but the arm moves.

    stand.jpg   both arms down
    off.jpg     arm a little away from the body
    low.jpg     arm out, pointing down
    side.jpg    arm out sideways (half point)
    bent.jpg    hand raised, elbow bent
    up.jpg      arm straight up, one finger (full point, winner)
    free.jpg    only used for the side of the trunk that the arm hides

Writes art/motion_test/ref_stand|ref_half|ref_full/NNN.png (600x580 cells like
those of cut.py) and docs/schiedsrichter.jpg. Then run
tools/motion_test/pack_drawn.py.
"""
import json
import os

import numpy as np
from PIL import Image

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(REPO, "art", "characters", "referee")
OUT = os.path.join(REPO, "art", "motion_test")
META = json.load(open(os.path.join(REPO, "assets", "karateka", "karateka.json")))

FRAMES = {
    "ref_stand": ["stand"],
    "ref_half": ["off", "low", "side", "side", "side"],
    "ref_full": ["off", "low", "bent", "up", "up"],
}
# These pictures show him smaller or shifted. Scale, turn and shift that put
# head and chest onto those of stand.jpg (measured with SIFT + RANSAC).
FIT = {
    "side": (1.1256, 0.0027, 9.6, -74.4),
    "bent": (1.0580, 0.0071, -26.5, -33.9),
    "up": (1.2134, 0.0131, -97.5, -217.7),
}
RIGHT, ABOVE = 250, 450       # extra room for the arm, in pixels of the pictures
SEAM_X, SEAM_Y, SOFT = 500, 450, 14      # the arm's part: right of the beard, above the belt
HEIGHT = 364                  # from head to toe in the cell, like the Blender referee
FEET = 515                    # lowest pixel of the feet in the cell


def picture(name):
    """RGB on the larger canvas, aligned to stand.jpg."""
    img = Image.open(os.path.join(SRC, name + ".jpg")).convert("RGB")
    w, h = img.size
    a, b, tx, ty = FIT.get(name, (1.0, 0.0, 0.0, 0.0))
    m = np.array([[a, b, tx], [-b, a, ty + ABOVE], [0, 0, 1]])
    inv = np.linalg.inv(m)
    green = tuple(int(v) for v in np.median(np.asarray(img)[:40, :40].reshape(-1, 3), axis=0))
    return np.asarray(img.transform((w + RIGHT, h + ABOVE), Image.AFFINE, tuple(inv[:2].ravel()),
                                    Image.BICUBIC, fillcolor=green)).astype(np.float32)


def key(rgb):
    """Premultiplied RGBA. White hair, black cloth and grey in between are
    neutral, so the green surplus of a mixed pixel says how much of it is
    background, and that much green can be taken out again."""
    back = np.median(rgb[:60].reshape(-1, 3), axis=0)
    spill = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
    full = back[1] - max(back[0], back[2])
    alpha = np.clip(1.06 - 1.18 * spill / full, 0.0, 1.0)
    col = np.clip(rgb - (1.0 - alpha[..., None]) * back, 0.0, 255.0)
    col[..., 1] = np.minimum(col[..., 1], np.maximum(col[..., 0], col[..., 2]))
    return np.dstack([col, alpha * 255.0])


def ramp(v, at):
    return np.clip((v - at) / SOFT + 0.5, 0.0, 1.0)


def compose(name, cache={}):
    if name not in cache:
        rgb = picture(name)
        if name in FIT:
            yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
            m = (ramp(xx, SEAM_X) * ramp(SEAM_Y + ABOVE - yy, 0))[..., None]
            cache[name] = key(rgb) * m + key(picture("free")) * (1.0 - m)
        else:
            cache[name] = key(rgb)
    return cache[name]


def largest(mask):
    """The biggest connected area."""
    left, best = mask.copy(), None
    while left.any():
        part = np.zeros_like(mask)
        part[tuple(np.argwhere(left)[0])] = True
        while True:
            grown = part.copy()
            grown[1:] |= part[:-1]
            grown[:-1] |= part[1:]
            grown[:, 1:] |= part[:, :-1]
            grown[:, :-1] |= part[:, 1:]
            grown &= left
            if (grown == part).all():
                break
            part = grown
        left &= ~part
        if best is None or part.sum() > best.sum():
            best = part
    return best


def cell(name, box):
    """One 600x580 cell; box = top, bottom and middle of the figure in stand.jpg."""
    top, bottom, middle = box
    k = (bottom - top) / HEIGHT
    w, h = META["cell"]
    x0, y0 = middle - META["anchor"][0] * k, bottom - FEET * k
    img = compose(name)
    pad = max(0, int(np.ceil(max(-x0, -y0, x0 + w * k - img.shape[1], y0 + h * k - img.shape[0]))) + 1)
    img = np.pad(img, ((pad, pad), (pad, pad), (0, 0)))
    bands = [Image.fromarray(img[..., n]).resize((w, h), Image.LANCZOS, box=(x0 + pad, y0 + pad, x0 + pad + w * k, y0 + pad + h * k))
             for n in range(4)]
    out = np.dstack([np.asarray(b) for b in bands])
    alpha = np.clip(out[..., 3:], 0, 255)
    rgb = np.where(alpha > 1, out[..., :3] * 255.0 / np.maximum(alpha, 1), 0)
    ink = alpha[..., 0] > 6
    out = np.dstack([rgb, np.where(largest(ink), alpha[..., 0], 0)])
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out.clip(0, 255).round().astype(np.uint8), "RGBA")


def main():
    solid = compose("stand")[..., 3] > 128
    ys = np.where(solid.any(axis=1))[0]
    feet = np.where(solid[ys.max() - 60:].any(axis=0))[0]
    box = ys.min(), ys.max() + 1, (feet.min() + feet.max() + 1) / 2
    cells = {n: cell(n, box) for names in FRAMES.values() for n in names}
    for anim, names in FRAMES.items():
        assert len(names) == META["animations"][anim]["frames"]
        os.makedirs(os.path.join(OUT, anim), exist_ok=True)
        for i, n in enumerate(names):
            cells[n].save(os.path.join(OUT, anim, "%03d.png" % i))
    order = ["stand", "off", "low", "side", "bent", "up"]
    sheet = Image.new("RGB", (330 * len(order), 480), (112, 124, 140))
    for i, n in enumerate(order):
        c = cells[n].crop((170, 55, 500, 535))
        sheet.paste(c, (330 * i, 0), c)
    sheet.save(os.path.join(REPO, "docs", "schiedsrichter.jpg"), quality=90)
    print("written:", ", ".join("%s (%d)" % (a, len(n)) for a, n in FRAMES.items()))


if __name__ == "__main__":
    main()
