"""Eight clouds of dust for the effects (scripts/effects.gd), calculated only.

    python3 -I tools/effects/make_puffs.py [--sheet=preview.png]

Each cloud is a heap of balls lit from the upper left, like a painted cloud of
dust: a light side, a soft shadow below. The colours are grey, the game tints them
with the dust of the place. The alpha channel is not how opaque a pixel is but how
dense the dust is there (1 = core): the shader (assets/effects/puff.gdshader) lets
the thin parts go first, so a cloud breaks up into wisps instead of fading away.

Needs numpy, scipy and Pillow.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CELL, FINE = 192, 2           # size in the picture, and so many times finer to begin with
COLS, ROWS = 4, 2


def noise(rng, n, first, octaves):
    """Soft clouds of noise between 0 and 1."""
    out, weight = np.zeros((n, n)), 0.0
    for o in range(octaves):
        k = first * 2 ** o
        grid = rng.random((k + 3, k + 3))
        big = ndi.zoom(grid, n / k, order=3)[:n, :n]
        out += big * 0.5 ** o
        weight += 0.5 ** o
    out /= weight
    return np.clip((out - 0.5) * 1.5 + 0.5, 0, 1)


def puff(rng):
    n = CELL * FINE
    y, x = np.mgrid[0:n, 0:n] / n * 2 - 1
    # torn edges: the picture is bent by two scales of noise
    for k, bend in ((3, 0.16), (9, 0.07)):
        x = x + bend * (noise(rng, n, k, 3) - 0.5) * 2
        y = y + bend * (noise(rng, n, k, 3) - 0.5) * 2
    thick = np.zeros((n, n))      # how much dust one looks through
    front = np.zeros((n, n))      # the side towards us, for the light
    for i in range(46):
        a = rng.uniform(0, 2 * np.pi)
        r = 0.60 * np.sqrt(rng.random())
        bx, by = r * np.cos(a) * 1.15, r * np.sin(a) * 0.72 + 0.06
        br = rng.uniform(0.10, 0.27) * (1.25 - 0.9 * r)
        ball = np.sqrt(np.clip(br * br - (x - bx) ** 2 - (y - by) ** 2, 0, None))
        thick += ball
        front = np.maximum(front, ball + 0.34 * (1 - r) * (ball > 0))
    thick = ndi.gaussian_filter(thick, 5 * FINE)
    front = ndi.gaussian_filter(front, 4 * FINE)
    gy, gx = np.gradient(front, 2 / n)
    light = (0.45 * gx + 0.80 * gy + 0.9) / np.sqrt(gx ** 2 + gy ** 2 + 1)
    light = ndi.gaussian_filter(np.clip(light * 0.55 + 0.25, 0, 1), 2 * FINE)
    # lighter above, and only a hint of painted steps
    light = np.clip(light + 0.16 * (-y), 0, 1)
    tone = 0.60 + 0.40 * (0.45 * light + 0.55 / (1 + np.exp(-(light - 0.60) * 9)))
    density = 1 - np.exp(-thick * 2.1)
    density *= 0.45 + 0.75 * noise(rng, n, 4, 5)
    density *= np.clip((1.0 - np.maximum(abs(x), abs(y))) / 0.25, 0, 1)
    rgba = np.dstack([tone, tone, tone, density])
    rgba = rgba.reshape(CELL, FINE, CELL, FINE, 4).mean((1, 3))
    return (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)


rng = np.random.default_rng(20)
sheet = np.zeros((ROWS * CELL, COLS * CELL, 4), np.uint8)
for i in range(ROWS * COLS):
    r, c = divmod(i, COLS)
    sheet[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = puff(rng)
os.makedirs(os.path.join(REPO, "assets", "effects"), exist_ok=True)
Image.fromarray(sheet).save(os.path.join(REPO, "assets", "effects", "puffs.png"), optimize=True)

for arg in sys.argv[1:]:
    if arg.startswith("--sheet="):      # as the shader shows them: fresh, half way, almost gone
        rows = []
        for life in (0.0, 0.35, 0.7):
            cut = 0.04 + 0.80 * life
            a = np.clip((sheet[..., 3] / 255 - cut) / 0.55, 0, 1)
            a = a * a * (3 - 2 * a) * 0.75 * (1 - life) ** 0.5
            tint = np.array([0.93, 0.78, 0.56])
            ground = np.array([0.62, 0.45, 0.32])
            rows.append(sheet[..., :3] / 255 * tint * a[..., None] + ground * (1 - a[..., None]))
        Image.fromarray((np.vstack(rows) * 255).astype(np.uint8)).save(arg[8:])
