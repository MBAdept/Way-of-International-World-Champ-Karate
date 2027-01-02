"""The reggae of Negril, with the tools of flamenco_mix.py. Nothing is added and
nothing taken out: the recording only becomes as loud as the other songs, a little
clearer in the treble, and begins again without a gap.

    python3 -I tools/music/negril_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit. The recording runs at exactly 82.5 bpm in 4/4 and is
56 bars long, every one of them is used. In the last two the band stops and plays a
few strokes alone; the rest that follows them lasts until the next bar would begin,
and there the song starts anew.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000
BAR = 4 * 60 / 82.5
BARS = 56
LOUD = -15.5                                         # dB RMS before the limiter: -12 LUFS like the other songs


def main():
    src, out = sys.argv[1:3]
    n, k = int(round(BARS * BAR * mix.SR)), int(0.004 * mix.SR)
    x = mix.load(src)[:n]
    x[-k:] *= np.linspace(1, 0, k)[:, None]
    x = np.concatenate([x, np.zeros((n - len(x), 2), x.dtype)])
    x = mix.curve(x, [(24, -30), (34, -3), (45, 0), (1500, 0), (3000, 1.0), (6000, 2.5), (11000, 4.0), (16000, 3.0), (20000, 0)], True)
    x *= 10 ** ((LOUD - mix.db(x)) / 20)
    y = mix.limit(x, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / mix.SR, mix.db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
