"""Small math helpers shared by the karateka pipeline (no Blender dependency)."""
import math

import numpy as np


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def smooth(x):
    """Smoothstep on [0, 1]."""
    x = clamp(x)
    return x * x * (3.0 - 2.0 * x)


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------------------
# Shape preserving cubic interpolation (Fritsch-Carlson / PCHIP).
# Used for body cross sections and for animation channels: it never
# overshoots a key, so "hold" keys stay still and strikes do not wobble.
# ---------------------------------------------------------------------------
def _end_slope(h0, h1, d0, d1):
    s = ((2.0 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
    s = np.where(np.sign(s) != np.sign(d0), 0.0, s)
    s = np.where((np.sign(d0) != np.sign(d1)) & (np.abs(s) > 3.0 * np.abs(d0)), 3.0 * d0, s)
    return s


def pchip_slopes(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    h = np.diff(x)
    delta = np.diff(y, axis=0) / h[:, None]
    d = np.zeros_like(y)
    if n == 2:
        d[:] = delta[0]
        return d
    for i in range(1, n - 1):
        w1 = 2.0 * h[i] + h[i - 1]
        w2 = h[i] + 2.0 * h[i - 1]
        a, b = delta[i - 1], delta[i]
        ok = (a * b) > 0.0
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / np.where(ok, a, 1.0) + w2 / np.where(ok, b, 1.0))
        d[i] = np.where(ok, hm, 0.0)
    d[0] = _end_slope(h[0], h[1], delta[0], delta[1])
    d[-1] = _end_slope(h[-1], h[-2], delta[-1], delta[-2])
    return d


class Pchip:
    """Vector valued PCHIP: y has shape (n, m)."""

    def __init__(self, x, y, periodic=False):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        if y.ndim == 1:
            y = y[:, None]
        self.period = None
        if periodic:
            # x[0]..x[-1] is one full cycle and y[-1] == y[0] (+ linear drift allowed)
            self.period = x[-1] - x[0]
            drift = y[-1] - y[0]
            x = np.concatenate([[x[-2] - self.period], x, [x[1] + self.period]])
            y = np.concatenate([[y[-2] - drift], y, [y[1] + drift]], axis=0)
            self.t0 = x[1]
            self.drift = drift
        self.x, self.y = x, y
        self.d = pchip_slopes(x, y)

    def __call__(self, t):
        x, y, d = self.x, self.y, self.d
        add = 0.0
        if self.period:
            k = math.floor((t - self.t0) / self.period)
            t = t - k * self.period
            add = k * self.drift
        t = min(max(t, x[0]), x[-1])
        i = int(np.searchsorted(x, t, side="right") - 1)
        i = min(max(i, 0), len(x) - 2)
        h = x[i + 1] - x[i]
        s = (t - x[i]) / h
        h00 = (1 + 2 * s) * (1 - s) ** 2
        h10 = s * (1 - s) ** 2
        h01 = s * s * (3 - 2 * s)
        h11 = s * s * (s - 1)
        return h00 * y[i] + h10 * h * d[i] + h01 * y[i + 1] + h11 * h * d[i + 1] + add
