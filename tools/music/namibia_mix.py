"""The bush drums of the Namibia track a little more to the front, with the tools of
flamenco_mix.py and the skins of salegy_mix.py. Nothing new is played: the drums of
the recording are taken out of it, their attack is sharpened and they are put back on
top, and four drums with skins tuned like the recorded ones (D) strike along with
exactly the strokes that are heard, as hard as they are played. All added sounds are
synthesised here, no samples.

    python3 -I tools/music/namibia_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit; so is everything in here. The recording runs at
exactly 156 bpm; the first 104 of its bars are used, then it begins again. The bars
after that are only its ending.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000                                       # before the skins take it over
import salegy_mix as skins  # noqa: E402
from flamenco_mix import SR, Track, band, compress, curve, db, follow, square  # noqa: E402

E = 60 / 312
BAR = 8 * E
FIRST = 0.0565                                       # first stroke of the grid
BARS = 104
LOUD = -14.0                                         # dB RMS, before the last limiter
D3 = 146.8
# name: range in which it is heard, strength from which on it counts, share of the mix, place
DRUMS = {"ngoma": ((45, 105), 0.36, 0.62, 0.0), "tenor": ((105, 240), 0.36, 0.60, -0.32),
         "hand": ((240, 600), 0.42, 0.44, 0.34), "slap": ((600, 2200), 0.55, 0.26, 0.12)}


def strokes(hits, lo, hi):
    """Strength 0..1 and moment of every sixteenth."""
    n = BARS * 16
    p = (band(hits, lo, hi) ** 2).sum(1)
    k = SR // 1000
    e = np.sqrt(p[:len(p) // k * k].reshape(-1, k).mean(1))                               # one value per millisecond
    m = len(e)
    level, late = np.empty(n), np.empty(n)
    for i in range(n):
        j = (int(round(i * E / 2 * 1000)) + np.arange(-14, 46)) % m
        level[i] = np.sqrt((e[j[6:]] ** 2).mean())
        late[i] = np.argmax(np.diff(np.convolve(e[j], np.ones(3) / 3, "same"))[2:32]) - 11
    return (level / np.percentile(level, 95)).clip(0, 1.15), np.clip(late / 1000 - 0.004, -0.007, 0.010)


def drums(n, hits):
    low, mid, room = Track(n), Track(n), Track(n)
    V = np.random.default_rng(37)
    make = {"ngoma": lambda: skins.bass_drum(D3 / 2 * V.uniform(0.99, 1.01), 0.20, False), "tenor": lambda: skins.bass_drum(D3 * V.uniform(0.99, 1.01), 0.12, False),
            "hand": lambda: np.tanh(1.3 * (skins.skin(1.5 * D3 * V.uniform(0.985, 1.015), 0.085) + 0.5 * band(mix.noise(0.5), 900, 5200) * np.exp(-mix.T(0.5) / 0.004))),
            "slap": skins.djembe_slap}
    for name, ((lo, hi), least, share, place) in DRUMS.items():
        kit = [make[name]() for _ in range(6)]
        level, late = strokes(hits, lo, hi)
        count = 0
        for i in range(BARS * 16):
            g = level[i]
            if g < least or g < 0.55 * level[i - 1]:                                      # quiet, or only the one before is still ringing
                continue
            y, t = kit[V.integers(6)], i * E / 2 + late[i]
            g = share * g ** 1.3
            mid.hit(y, t, g * (0.55 if name == "ngoma" else 1.0), place)
            if name in ("ngoma", "tenor"):
                low.hit(y, t, g * (1.0 if name == "ngoma" else 0.35), place * 0.5)
            room.hit(y, t, 0.5 * g, -place)
            count += 1
        print("%-6s %d strokes" % (name, count))
    return low.x, mid.x, square(room.x)


def main():
    src, out = sys.argv[1:3]
    mix.tune(E, FIRST, BARS, [(0, BARS, "full")], None)
    whole = mix.load(src)
    n, s, k = int(round(BARS * BAR * SR)), int(round(FIRST * SR)), int(0.020 * SR)
    hits = mix.split(whole)
    w = np.linspace(0, np.pi / 2, k)[:, None]
    ring = int(0.45 * SR)

    def loop(x):                                                                          # what rings on after the end runs into the start
        y = x[s:s + n].copy()
        y[-k:] = y[-k:] * np.cos(w) + x[s - k:s] * np.sin(w)
        rest = x[s + n:s + n + ring]
        y[:ring] += 0.35 * rest * (np.linspace(1, 0, ring) ** 2 * np.minimum(1, np.arange(ring) / k))[:, None]
        return y

    unit = 10 ** (db(whole[s:s + n]) / 20)
    song, hits = loop(whole) / unit, loop(hits) / unit
    low, mid, wet = drums(n, hits)

    # its own drums: what rings on becomes shorter, the strokes stand out; a little air for the rest
    own = mix.sharpen(curve(hits, [(40, -20), (70, -3), (110, 0), (900, 0), (2200, -1), (5000, -5), (12000, -8), (20000, -12)], True), 1.1)
    own *= 1 / 10 ** (db(own) / 20)
    song = curve(song, [(24, -24), (36, -4), (55, 0), (160, 0), (300, -0.8), (600, 0), (3000, 0.5), (8000, 2.0), (14000, 3.0), (20000, 1)], True)

    def push(x, release):                                                                 # 0..1, a moment early
        e = follow(x, 2, release)
        return np.roll(np.clip(e / np.percentile(e, 98), 0, 1), -int(0.010 * SR))[:, None]
    foot, hand = push(low, 60), push(mid, 50)
    deep = curve(song, [(90, 0), (150, -3), (260, -18), (500, -60)], True)
    music = 0.118 * ((song - deep) * (1 - 0.12 * hand) + deep * (1 - 0.35 * foot))
    beat = 0.036 * own + 0.145 * low + 0.135 * mid + 0.020 * wet
    print("recording %.1f dB, its drums alone %.1f dB, added to them %.1f dB RMS" % (db(music), db(0.118 * hits), db(beat)))
    y = music + beat
    y = curve(y, [(24, -30), (34, -6), (48, 0), (12000, 0.5), (20000, 0)], True)
    y = compress(y, -11, 1.5, 15, 90, 0)
    y *= 10 ** ((LOUD - db(y)) / 20)
    y = np.where(np.abs(y) < 0.5, y, np.sign(y) * (0.5 + 0.55 * np.tanh((np.abs(y) - 0.5) / 0.55)))      # only the peaks are rounded
    y = mix.limit(y, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / SR, db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
