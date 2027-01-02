"""The cumbia of Sumapaz, with the tools of flamenco_mix.py. Nothing is added: the
recording only becomes as loud as the other songs, a little clearer in the treble,
and begins again without a gap.

    python3 -I tools/music/sumapaz_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit. The recording runs at exactly 84 bpm in 4/4. In bar 55
the song takes up its beginning again; what follows from there on is not used. A
quarter into that bar everybody rests for a moment: up to there the bar is the one of
the second time, so that what still rings from the bar before rings on, and from there
on the one of the first.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000
BAR = 4 * 60 / 84
FIRST = 0.0372                                       # the first stroke
BARS = 54
REST = BAR * 4.1 / 16                                # in the middle of the rest ...
FADE = 0.060                                         # ... one time turns into the other
LOUD = -14.1                                         # dB RMS before the limiter: -12 LUFS like the other songs


def main():
    src, out = sys.argv[1:3]
    sec = lambda t: int(round(t * mix.SR))
    x = mix.load(src)
    lead = 0.004                                     # the strokes begin a little before the beat
    a, n = sec(FIRST - lead), sec(BARS * BAR)
    y, again = x[a:a + n].copy(), x[a + n:a + n + sec(BAR)]
    r, k = sec(REST), sec(FADE)
    w = np.concatenate([np.ones(r), np.cos(np.linspace(0, np.pi / 2, k)) ** 2])[:, None]
    y[:r + k] = again[:r + k] * w + y[:r + k] * (1 - w)
    y = np.concatenate([y[-sec(1):], y, y[:sec(1)]])                       # so that the filter knows what comes before and after
    y = mix.curve(y, [(24, -30), (34, -3), (45, 0), (1500, 0), (3000, 0.5), (6000, 1.5), (11000, 2.5), (16000, 2.0), (20000, 0)], True)
    y = y[sec(1):-sec(1)]
    y *= 10 ** ((LOUD - mix.db(y)) / 20)
    y = mix.limit(y, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / mix.SR, mix.db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
