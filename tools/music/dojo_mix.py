"""Prepares the two dojo tracks, the bluegrass of Memphis, the songs of Korea and Norway and the waltz of Vienna.
Nothing is added and nothing taken out: they only become as loud as the other
songs (the bluegrass stays a little softer, it is meant as a background), a
little clearer in the treble, and get a seam that cannot be heard.

    python3 -I tools/music/dojo_mix.py 1|2|memphis|korea|bryggen|wien IN.wav OUT.wav

IN.wav: 44.1 kHz stereo, 16 bit. Each track begins with its own intro, which
plays once. After that only the part from FROM to TO repeats. The two places
sound nearly alike (same bar of the same phrase), and the last moment before TO
glides into the moment before FROM. OUT.wav ends at TO; the game has to jump
back to FROM (loop_offset in the .import file of the finished .ogg).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR  # noqa: E402

# seconds: 150 bpm in 4/4, 56 bars / 120 bpm in 3/4, 80 bars / 165 bpm in 4/4, 72 bars /
# 165 bpm: at 149 s the recording itself begins again with its first theme, 43 ms off the beat /
# 136 bpm in 4/4, 82 bars: at 145 s this recording, too, comes back to its first theme /
# 180 bpm in 3/4, 96 bars: the second theme comes back note by note; only the ending is left out
SEAMS = {"1": (44.831, 134.419), "2": (33.023, 153.025), "memphis": (27.681, 132.426), "korea": (7.291, 154.160), "bryggen": (10.050, 154.752), "wien": (61.855, 157.855)}
GLIDE = 0.120
LOUD = {"1": -14.0, "2": -13.3, "memphis": -16.0, "korea": -14.0, "bryggen": -12.9, "wien": -14.0}        # dB RMS before the limiter: -12 LUFS like the other songs, the bluegrass -13.5


def main():
    which, src, out = sys.argv[1:4]
    a, b = (int(round(t * SR)) for t in SEAMS[which])
    x = mix.load(src)
    x = mix.curve(x, [(25, -30), (35, 0), (1500, 0), (3000, 1.5), (6000, 3.5), (11000, 5.0), (12500, 0)])
    k = int(GLIDE * SR)
    w = np.linspace(0, 1, k)[:, None]
    y = x[:b].copy()
    y[-k:] = y[-k:] * np.cos(w * np.pi / 2) + x[a - k:a] * np.sin(w * np.pi / 2)
    y *= 10 ** (LOUD[which] / 20) / 10 ** (mix.db(y) / 20)
    y = mix.limit(y)
    y[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
    mix.save(out, y)
    print("%s: %.3f s, loop from %.6f s, %.1f dB RMS, peak %.2f" % (which, len(y) / SR, a / SR, mix.db(y), np.abs(y).max()))


main()
