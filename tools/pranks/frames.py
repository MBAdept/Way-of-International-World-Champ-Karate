"""First and last picture of the clips in which something happens to the referee.

    python3 tools/pranks/frames.py OUT_DIR [HEIGHT FEET]

Writes start.png (he stands, arms down) and end.png (arm up: the verdict), both on
flat green, 1920x1080, always the same size and place, made from the same pictures as
his sprites (tools/characters/referee.py). Every clip begins and ends on them, so that
it joins his sprites without a jump; tools/pranks/cut.py relies on HEIGHT, MIDDLE and
FEET to bring the clips back into the game. Where many come he has to be smaller:
HEIGHT and FEET as arguments, and the same two numbers next to the film in CROWDS there.
"""
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters"))
import referee as ref  # noqa: E402

SIZE = (1920, 1080)
HEIGHT = 600        # from head to toe
MIDDLE, FEET = 960, 990
GREEN = (0, 200, 40)


def figure(name):
    """Premultiplied RGBA in the size of the clip."""
    solid = ref.compose("stand")[..., 3] > 128
    ys = np.where(solid.any(axis=1))[0]
    feet = np.where(solid[ys.max() - 60:].any(axis=0))[0]
    top, bottom, middle = ys.min(), ys.max() + 1, (feet.min() + feet.max() + 1) / 2
    k = (bottom - top) / HEIGHT
    img = ref.compose(name)
    x0, y0 = middle - MIDDLE * k, bottom - FEET * k
    pad = int(max(0, -x0, -y0, x0 + SIZE[0] * k - img.shape[1], y0 + SIZE[1] * k - img.shape[0])) + 2
    img = np.pad(img, ((pad, pad), (pad, pad), (0, 0)))
    box = (x0 + pad, y0 + pad, x0 + pad + SIZE[0] * k, y0 + pad + SIZE[1] * k)
    return np.dstack([np.asarray(Image.fromarray(img[..., n].astype(np.float32)).resize(SIZE, Image.LANCZOS, box=box)) for n in range(4)])


def on_green(rgba):
    a = np.clip(rgba[..., 3:] / 255.0, 0, 1)
    solid = a[..., 0] > 0.02
    keep = ref.largest(solid[::4, ::4])      # no specks of the old background
    for _ in range(2):
        for axis in (0, 1):
            keep = keep | np.roll(keep, 1, axis) | np.roll(keep, -1, axis)
    keep = keep.repeat(4, 0).repeat(4, 1)
    a = a * keep[..., None]
    out = np.clip(rgba[..., :3], 0, 255) * keep[..., None] + (1 - a) * np.array(GREEN, np.float32)
    return Image.fromarray(out.clip(0, 255).round().astype(np.uint8))


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    if len(sys.argv) > 3:
        HEIGHT, FEET = int(sys.argv[2]), int(sys.argv[3])
    for file, name in (("start", "stand"), ("end", "up")):
        on_green(figure(name)).save(os.path.join(sys.argv[1], file + ".png"))
