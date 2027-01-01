"""A little more bass for the Istanbul track, with the tools of flamenco_mix.py.
The song itself stays as it is: no note is added. The bass line of the recording
is taken out, evened out, lifted, and gets a few overtones of its own, so that it
can also be heard on small speakers.

    python3 -I tools/music/istanbul_mix.py IN.wav OUT.wav

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 156 bpm in 4/4.
Its first 20 bars are the intro and play once. Bar 104 sounds like bar 20: there
the game jumps back (loop_offset in the .import file of the finished .ogg,
printed at the end).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, compress, curve, db, limit  # noqa: E402

BAR = 8 * 60 / 312
FROM, TO = 20 * BAR, 104 * BAR
GLIDE = 0.090
LIFT = 4.0             # dB
LOUD = -12.9           # dB RMS before the limiter: about -12 LUFS like the other songs


def main():
    src, out = sys.argv[1:3]
    x = mix.load(src)
    x /= np.sqrt((x ** 2).mean())
    low = curve(x, [(26, -40), (34, -4), (42, 0), (105, 0), (150, -9), (240, -40), (400, -70)])
    rest = x - low
    even = compress(low, db(low) + 2, 2.2, 14, 120, 0.0)                     # soft notes come up, loud ones stay
    even *= np.sqrt((low ** 2).mean() / (even ** 2).mean())
    over = curve(np.tanh(1.6 * even / np.sqrt((even ** 2).mean())), [(70, -60), (115, -6), (160, 0), (330, 0), (600, -18), (1100, -60)])
    over *= np.sqrt((low ** 2).mean() / (over ** 2).mean())
    rest = curve(rest, [(1500, 0), (3000, 1.0), (6000, 2.5), (11000, 4.0), (12500, 0)])
    y = rest + even * 10 ** (LIFT / 20) + over * 0.24
    a, b, k = (int(round(t * SR)) for t in (FROM, TO, GLIDE))
    w = np.linspace(0, 1, k)[:, None]
    y = y[:b].copy()
    y[-k:] = y[-k:] * np.cos(w * np.pi / 2) + y[a - k:a] * np.sin(w * np.pi / 2)
    y *= 10 ** (LOUD / 20) / 10 ** (db(y) / 20)
    y = limit(y)
    y[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
    mix.save(out, y)
    print("%.3f s, loop from %.6f s, %.1f dB RMS, peak %.2f" % (len(y) / SR, a / SR, db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
