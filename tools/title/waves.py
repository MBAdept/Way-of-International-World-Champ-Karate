"""Two seamless textures for the sea of the title screen:

    /opt/bl/bin/python tools/title/waves.py

assets/title/waves.png: red, green = slope of the water to the right and towards
the horizon (0.5 = level), blue = its height; a patch of sea drawn from the
spectrum that wind raises (after Pierson and Moskowitz).
assets/title/foam.png: red = lace of old foam, green = fine bubbles, blue = soft
noise.
"""
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "title")
N = 1024
R = np.random.default_rng(4)


def spectrum(n, size, wind, peak, spread):
    """Heights of a square patch of sea, size in metres, repeating at its edges."""
    k = 2 * np.pi * np.fft.fftfreq(n, size / n)
    kx, kz = np.meshgrid(k, k)
    kk = np.hypot(kx, kz)
    kk[0, 0] = 1
    p = np.exp(-1.25 * (peak / kk) ** 2) / kk ** 4 * np.abs(np.cos((np.arctan2(kz, kx) - wind) / 2)) ** spread * np.exp(-(kk * 0.008) ** 2)
    p[0, 0] = 0
    h = np.fft.ifft2(np.sqrt(p) * (R.standard_normal((n, n)) + 1j * R.standard_normal((n, n))))
    f = np.fft.fft2(h.real)
    sx, sz = np.fft.ifft2(1j * kx * f).real, np.fft.ifft2(1j * kz * f).real
    return h.real, sx, sz


def soft(n, cells, octaves):
    """Noise that repeats at the edges, about 0 .. 1."""
    out, amp = np.zeros((n, n)), 1.0
    for _ in range(octaves):
        g = np.fft.fft2(R.standard_normal((n, n)))
        q = np.hypot(*np.meshgrid(np.fft.fftfreq(n, 1 / n), np.fft.fftfreq(n, 1 / n)))
        w = np.fft.ifft2(g * np.exp(-((q - cells) / (0.45 * cells)) ** 2)).real
        out += amp * w / w.std()
        cells, amp = cells * 2, amp * 0.55
    return np.clip(0.5 + 0.20 * out / np.sqrt(1.4), 0, 1)


def web(n, count, warp):
    """Threads between bubbles: where the two nearest centres are equally far away."""
    p = R.random((count, 2)) * n
    y, x = np.mgrid[0:n, 0:n].astype(float)
    x, y = x + warp * (soft(n, 7, 3) - 0.5), y + warp * (soft(n, 7, 3) - 0.5)
    a, b = np.full((n, n), 1e9), np.full((n, n), 1e9)
    for q in p:
        d = np.hypot((x - q[0] + n / 2) % n - n / 2, (y - q[1] + n / 2) % n - n / 2)
        b = np.minimum(b, np.maximum(a, d))
        a = np.minimum(a, d)
    return (b - a) / (n / np.sqrt(count))


def main():
    os.makedirs(OUT, exist_ok=True)
    h, sx, sz = spectrum(N, 12.0, np.pi / 2, 2.1, 6)
    k = 0.16 / np.hypot(sx, sz).std()
    wave = np.stack([0.5 + 0.5 * np.clip(sx * k / 0.8, -1, 1), 0.5 + 0.5 * np.clip(sz * k / 0.8, -1, 1), np.clip(0.5 + h / h.std() * 0.16, 0, 1)], -1)
    Image.fromarray((wave * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "waves.png"))
    n = 512
    thick = 0.07 + 0.20 * soft(n, 5, 3)
    lace = np.clip(1 - web(n, 70, 130) / thick, 0, 1) ** 0.7
    lace = np.maximum(lace, 0.8 * np.clip(1 - web(n, 340, 60) / (0.9 * thick), 0, 1))
    fine = np.clip(1 - web(n, 1100, 20) / 0.30, 0, 1)
    foam = np.stack([lace, 0.45 * fine + 0.55 * soft(n, 60, 3), soft(n, 4, 5)], -1)
    Image.fromarray((foam * 255 + 0.5).astype(np.uint8)).resize((n, n)).save(os.path.join(OUT, "foam.png"))


if __name__ == "__main__":
    main()
