"""Finish a rendered stage: painted sky, brushwork, colours.

    /opt/bl/bin/python tools/stages/paint.py sevilla|krakau|machu_picchu day|night [small]

Reads build/stages/<place>_<time>.png, writes assets/stages/<place>_<tag|abend>.jpg
(with "small" only a preview next to the input).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
NAME = {"day": "_tag", "night": "_abend"}
# sky of every place: seeds of the clouds, how much of them, colours by height
# (0 = top, 1 = horizon), moon (column, height, radius of the full size picture)
SKY = {
    "sevilla": {
        "seed": (9, 4), "cover": 0.50, "moon": (950, 270, 34),
        "day": [(0, (66, 118, 176)), (0.4, (112, 160, 204)), (0.75, (170, 200, 220)), (1.0, (240, 222, 190))],
        "night": [(0, (9, 14, 44)), (0.35, (18, 30, 82)), (0.65, (48, 56, 122)), (0.85, (122, 84, 124)), (1.0, (226, 128, 92))],
        "glow": [(0, (30, 36, 84)), (0.6, (92, 70, 124)), (1, (240, 132, 96))]},
    "krakau": {
        "seed": (23, 17), "cover": 0.44, "moon": (1985, 250, 40),
        "day": [(0, (58, 112, 182)), (0.45, (108, 164, 214)), (0.8, (176, 208, 228)), (1.0, (232, 232, 220))],
        "night": [(0, (12, 12, 40)), (0.35, (26, 28, 80)), (0.62, (74, 54, 118)), (0.82, (164, 84, 116)), (1.0, (244, 150, 92))],
        "glow": [(0, (40, 34, 82)), (0.55, (128, 70, 122)), (0.85, (232, 110, 96)), (1, (252, 168, 104))]},
    "machu_picchu": {
        "seed": (41, 6), "cover": 0.47, "moon": (690, 215, 36),
        "day": [(0, (38, 96, 176)), (0.4, (84, 150, 212)), (0.75, (158, 200, 228)), (1.0, (222, 232, 232))],
        "night": [(0, (12, 10, 38)), (0.24, (34, 26, 82)), (0.40, (104, 54, 114)), (0.54, (206, 96, 102)), (0.68, (250, 162, 96)), (1.0, (252, 196, 130))],
        "glow": [(0, (44, 32, 80)), (0.35, (138, 66, 116)), (0.55, (244, 122, 92)), (1, (255, 190, 118))]},
}


def fbm(h, w, base, octaves, seed, stretch=2.6):
    """Smooth noise 0..1, wider than high."""
    r = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        c = base / 2 ** o
        n = r.random((int(h / c) + 3, int(w / (c * stretch)) + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC))
        tot += amp
        amp *= 0.52
    return out / tot


def gradient(y, stops):
    """Colour by height, stops = [(y 0..1, (r, g, b))]."""
    p = [s[0] for s in stops]
    return np.stack([np.interp(y, p, [s[1][k] for s in stops]) for k in range(3)], -1)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def sky(h, w, night, look):
    v = w / 2.4                                          # height of the view, the picture reaches further down
    y = np.arange(h) / (v * 0.55)                        # 1 = horizon
    s = gradient(y, look["night" if night else "day"])
    s = np.repeat(s[:, None, :], w, 1).astype(np.float32)
    n = fbm(h, w, v * 0.34, 6, look["seed"][night])
    wisp = fbm(h, w, v * 0.10, 5, 31, 7.0)
    yy = np.clip(y, 0, 1)[:, None]
    if night:
        a = smooth(n * 0.6 + wisp * 0.4, look["cover"], look["cover"] + 0.18) * (0.15 + 0.6 * yy) * 0.75
        col = gradient(y, look["glow"])[:, None, :]
        r = np.random.default_rng(2)
        k = int(260 * w / 2880)
        sx, sy, sb = r.integers(0, w, k), (r.random(k) ** 1.5 * v * 0.36).astype(int), r.random(k) ** 2 * 170 + 40
        st = np.zeros((h, w), np.float32)
        st[sy, sx] = sb
        soft = Image.fromarray(st.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9 * w / 2880 + 0.2))
        st = st + np.asarray(soft, np.float32) * 2.2
        s += (st * (1 - a) * (1 - yy))[..., None] * np.array([0.95, 0.97, 1.0])
    else:
        a = smooth(n * 0.72 + wisp * 0.28, look["cover"], look["cover"] + 0.20) * (0.35 + 0.65 * yy) * 0.9
        dy, dx = int(v * 0.02), int(v * 0.03)
        lit = smooth(n - np.pad(n, ((dy, 0), (dx, 0)), mode="edge")[:h, :w], -0.05, 0.05)[..., None]
        col = np.array([206, 208, 222]) * (1 - lit) + np.array([255, 244, 224]) * lit
    s = s * (1 - a[..., None]) + col * a[..., None]
    if night:                                            # moon
        cx, cy, q = (c * w / 2880 for c in look["moon"])
        Y, X = np.mgrid[:h, :w]
        d = np.hypot(X - cx, Y - cy)
        s += (np.exp(-d / (q * 3.2)) * 70)[..., None] * np.array([0.9, 0.95, 1.0])
        m = np.clip(q - d + 0.5, 0, 1)[..., None]
        face = 236 + 26 * (fbm(h, w, q * 0.9, 3, 8, 1.0) - 0.5)[..., None] * np.array([1.6, 1.6, 1.3])
        s = s * (1 - m) + face * np.array([1.0, 0.98, 0.92]) * m
    return s


def boxmean(a, r):
    c = np.cumsum(np.cumsum(np.pad(a, ((1, 0), (1, 0)), mode="constant"), 0, np.float64), 1)
    k = r + 1
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def brush(img, r):
    """Kuwahara filter: every pixel takes the mean of its calmest quarter -
    flat dabs of colour, sharp edges."""
    h, w, _ = img.shape
    p = np.pad(img, ((r, r), (r, r), (0, 0)), mode="edge")
    lum = p @ np.array([0.3, 0.59, 0.11])
    mean = np.stack([boxmean(p[..., k], r) for k in range(3)], -1)
    var = boxmean(lum * lum, r) - boxmean(lum, r) ** 2
    best, out = None, None
    for dy in (0, r):
        for dx in (0, r):
            v, m = var[dy:dy + h, dx:dx + w], mean[dy:dy + h, dx:dx + w]
            if best is None:
                best, out = v.copy(), m.copy()
            else:
                t = v < best
                best[t], out[t] = v[t], m[t]
    return out


def main():
    place, time, small = sys.argv[1], sys.argv[2], "small" in sys.argv
    night = time == "night"
    src = os.path.join(REPO, "build", "stages", "%s_%s%s.png" % (place, time, "_small" if small else ""))
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    a = np.asarray(im, np.float32)
    rgb, al = a[..., :3], a[..., 3:] / 255
    out = rgb * al + sky(h, w, night, SKY[place]) * (1 - al)
    if night:                                            # lamps and lit walls glow
        hot = np.clip(out - 205, 0, 50) * 5.1 * al
        g = np.asarray(Image.fromarray(hot.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(w / 160)), np.float32)
        out = 255 - (255 - out.clip(0, 255)) * (1 - g / 255 * 0.5)
    r = max(1, round(w / 960))
    out = brush(out, r) * 0.75 + out * 0.25
    # a little contrast, more colour, darker towards the lower edge
    x = out / 255
    x = x + (0.10 if night else 0.14) * (x - x * x) * (2 * x - 1) * 4 * 0.5
    grey = (x @ np.array([0.3, 0.59, 0.11]))[..., None]
    x = grey + (x - grey) * (1.08 if night else 1.16)
    yy = (np.arange(h) / (w / 2.4))[:, None, None]
    x *= 1 - 0.28 * smooth(yy, 0.72, 1.05)
    res = Image.fromarray((x * 255).clip(0, 255).astype(np.uint8))
    if small:
        res.save(src.replace(".png", ".jpg"), quality=92)
    else:
        d = os.path.join(REPO, "assets", "stages")
        os.makedirs(d, exist_ok=True)
        res.save(os.path.join(d, place + NAME[time] + ".jpg"), quality=91, subsampling=0)
        print(place + NAME[time], res.size, os.path.getsize(os.path.join(d, place + NAME[time] + ".jpg")) // 1024, "KB")


if __name__ == "__main__":
    main()
