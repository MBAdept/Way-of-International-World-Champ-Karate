"""Pictures of the title screen out of the numbers of sky.c and shore.c:

    /opt/bl/bin/python tools/title/sky.py FOLDER

FOLDER holds sky_<n>.f32 (n = 0 highest sun .. 5 on the horizon) and shore.u8.
Writes assets/title/sky_<n>.jpg and shore.png. The eye gets used to the dusk, so
the lower the sun, the longer the exposure.
"""
import os
import sys

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "title")
LIGHT = (7.0, 9.0, 12.0, 16.5, 21.0, 25.0)


def film(x):
    return x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)


def picture(a):
    grey = (a @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    c = 0.75 * film(0.6 * a) + 0.25 * a * film(0.6 * grey) / (grey + 1e-6)
    g = (c @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
    c = g + (c - g) * 1.18                                   # a little more colour
    return np.clip(c, 0, 1) ** (1 / 2.2)


def main():
    src = sys.argv[1]
    for n, k in enumerate(LIGHT):
        p = os.path.join(src, "sky_%d.f32" % n)
        if not os.path.exists(p):
            continue
        a = np.fromfile(p, np.float32).reshape(-1, 3)
        w = int(round((len(a) * 3.2) ** 0.5))
        c = picture(a.reshape(-1, w, 3) * k)
        c = c * 255 + np.random.default_rng(n).random(c.shape)          # no steps in the smooth parts
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
        if w != 2560:
            im = im.resize((2560, 800), Image.LANCZOS)
        im.save(os.path.join(OUT, "sky_%d.jpg" % n), quality=90, subsampling=0)
    p = os.path.join(src, "shore.u8")
    if os.path.exists(p):
        Image.fromarray(np.fromfile(p, np.uint8).reshape(560, 2560, 3)).save(os.path.join(OUT, "shore.png"), optimize=True)


if __name__ == "__main__":
    main()
