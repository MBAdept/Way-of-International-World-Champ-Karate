"""A clear bass for the Djoser track, with the tools of flamenco_mix.py. Its drums
are fine and stay as they are, only what rings on below 150 Hz after every stroke
is cut short: in the recording the bass is hardly more than this blur around
84 Hz, without definite notes. In its place a plucked bass plays exact notes,
locked to the strokes of the drums, and the roots follow the sustained tones of
the melody: A - C - A - F - E - A. All added sounds are synthesised here.

    python3 -I tools/music/djoser_mix.py IN.wav OUT.wav

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 158 bpm in 4/4:
a pickup of six eighths, then 8 + 32 + 16 + 32 + 16 bars. OUT.wav holds the
pickup, all 104 bars and the first eight once more, this time with the last tone
of the melody dying away over them. The game jumps from the end back to bar 8
(loop_offset in the .import file of the finished .ogg, printed at the end).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, compress, curve, db, follow, limit, sharpen  # noqa: E402

E = 60 / 316                                         # an eighth
BAR = 8 * E
FIRST = 0.044 + 6 * E                                # first downbeat, here the band comes in
BARS, AGAIN = 104, 8
TUNING = 440 * 2 ** (2 / 1200)
NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}

# one bar each: (eighth, length, note), all on strokes of the recorded drums. The groove
# of the outer parts strikes on 0, 3, 5 and 7, that of the inner ones on 0, 2, 4, 5 and 7.
RIFFS = {
    "a0": "0:5:A1 5:3:E2",
    "a1": "0:3:A1 3:2:A1 5:2:E2 7:1:G1",
    "a2": "0:3:A1 3:2:A1 5:1:E2 6:1:D2 7:1:G1",
    "a3": "0:3:A1 3:2:E2 5:1:G2 6:1:E2 7:1:D2",
    "a4": "0:2:A1 2:1:G1 3:2:A1 5:1:A2 6:1:G2 7:1:E2",
    "c1": "0:2:C2 2:2:C2 4:1:C2 5:2:G2 7:1:Bb1",
    "c2": "0:2:C2 2:2:G1 4:1:G1 5:2:Bb1 7:1:Bb1",
    "c3": "0:2:C2 2:2:C2 4:1:C2 5:1:G2 6:1:F2 7:1:Bb1",
    "b1": "0:2:Bb1 2:2:Bb1 4:1:Bb1 5:2:F2 7:1:Bb1",
    "b2": "0:2:Bb1 2:2:F2 4:1:F2 5:1:G2 6:1:Bb2 7:1:B1",
    "x1": "0:2:A1 2:2:A1 4:1:A1 5:2:E2 7:1:G1",
    "x2": "0:2:A1 2:2:E2 4:1:E2 5:1:G2 6:1:E2 7:1:B1",
    "f0": "0:2:F1 2:2:F1 4:1:F1 5:2:C2 7:1:F1",
    "g0": "0:2:G1 2:2:G1 4:1:G1 5:2:D2 7:1:G1",
    "g1": "0:2:G1 2:2:G1 4:1:G1 5:1:D2 6:1:G1 7:1:G#1",
    "f1": "0:3:F1 3:2:F1 5:3:C2",
    "f2": "0:3:F1 3:2:F2 5:2:C2 7:1:F1",
    "f3": "0:3:F1 3:2:F1 5:1:C2 6:1:B1 7:1:F2",
    "e1": "0:2:E2 2:2:E2 4:1:E1 5:2:F2 7:1:D2",
    "e2": "0:2:E2 2:1:F2 3:1:E2 4:1:E1 5:1:G#2 6:1:F2 7:1:E2",
    "e3": "0:2:E2 2:2:B1 4:1:E1 5:1:D2 6:1:E2 7:1:F2",
    "e4": "0:2:E2 2:1:G#2 3:1:F2 4:1:E1 5:1:A2 6:1:G#2 7:1:F2",
    "e5": "0:7:E1",                                       # the band stops
    "e6": "4:1:E2 5:1:F2 6:1:G#2 7:1:B2",                 # and runs up into the last part
}
SONG = ("a0 a0 a0 a3  a1 a2 a1 a3 "                                                        # bars 0
        "c1 c2 c1 c3  c1 c2 c1 c3  c1 c2 c1 c3  x1 x2 x1 x2  c1 c2 c1 c3  b1 b2 b1 b2  c1 c2 c1 c3  f0 f0 g0 g1 "      # 8
        "a1 a2 a1 a3  a1 a2 a1 a3  a1 a4 a1 a3  a1 a4 a1 a3 "                              # 40
        "f1 f2 f1 f2  f1 f2 f1 f2  f1 f2 f1 f3 "                                           # 56
        "e1 e3 e1 e2  e1 e2 e1 e4  e1 e2 e3 e4  e1 e2 e1 e4  e1 e2 e5 e6 "                 # 68
        "a1 a4 a1 a3  a1 a4 a1 a3  a1 a2 a1 a3  a1 a2 a1 a3").split()                      # 88


def line():
    """(start in eighths, length, frequency, strength) of every stroke."""
    assert len(SONG) == BARS
    for bar, name in enumerate(SONG):
        for stroke in RIFFS[name].split():
            e, length, note = stroke.split(":")
            midi = NAMES[note[:-1]] + 12 * (int(note[-1]) + 1)
            g = 1.0 if e == "0" else 0.94 if e in ("3", "4", "5") else 0.82
            yield 8 * bar + int(e), int(length), TUNING * 2 ** ((midi - 69) / 12), g


def pluck(f, s):
    """A round-wound string, plucked with the finger: every tone starts alike and stops cleanly."""
    t = T(s + 0.03)
    y = np.zeros(len(t))
    for h in range(1, 26):
        if h * f > 3600:
            break
        y += np.sin(np.pi * h * 0.21) / h ** 0.80 * np.sin(2 * np.pi * h * f * np.sqrt(1 + 0.00007 * h * h) * t) * np.exp(-t * (1.2 + 0.75 * h * (f / 73) ** 0.5))
    y += 0.30 * band(mix.noise(s + 0.03), 900, 3200)[:len(t)] * np.exp(-t / 0.006)
    return y * np.minimum(1, t / 0.003) * np.clip((s + 0.016 - t) / 0.016, 0, 1)


def bass(n):
    deep, string = Track(n), Track(n)
    for e, length, f, g in line():
        s = length * E - (0.030 if length == 1 else 0.045)                                 # a short gap before the next stroke: that makes the outline
        string.hit(pluck(f, s), e * E, g)
        t = T(s + 0.02)
        low = 1.0 if f > 50 else 0.75                                                      # the lowest notes live more on their octave
        y = low * np.sin(2 * np.pi * f * t) + (0.42 if f > 50 else 0.85) * np.sin(4 * np.pi * f * t + 0.3) + 0.12 * np.sin(6 * np.pi * f * t)
        y *= 1 + 0.55 * np.exp(-t / 0.045)                                                 # a firm start
        deep.hit(y * np.exp(-t / 0.75) * np.minimum(1, t / 0.005) * np.clip((s + 0.016 - t) / 0.016, 0, 1), e * E, g)
    lo, st = (v.x / np.sqrt((v.x ** 2).mean()) for v in (deep, string))
    lo = curve(np.tanh(0.75 * lo) / 0.75, [(28, -30), (37, -5), (46, 0), (190, 0), (340, -14), (700, -60)], True)
    clean = curve(st, [(60, -24), (130, -4), (300, 0), (800, 2), (1600, 2), (3000, -4), (6000, -40)], True)
    edge = curve(np.tanh(2.2 * clean), [(150, -40), (320, -6), (700, 0), (1900, 1), (3200, -6), (6000, -50)], True)
    return lo, clean, edge


def main():
    src, out = sys.argv[1:3]
    whole = mix.load(src)
    whole /= np.sqrt((whole ** 2).mean())
    n, s, fade = int(round(BARS * BAR * SR)), int(round(FIRST * SR)), int(0.030 * SR)
    w = np.linspace(0, 1, fade)[:, None]
    ring = whole[s:s + n].copy()                     # the end glides into the moment before the first bar
    ring[-fade:] = ring[-fade:] * np.sqrt(1 - w) + whole[s - fade:s] * np.sqrt(w)

    def tone(x, circular):
        """The recording without its blurred bass: clearer on top, strokes below 150 Hz short and firm."""
        low = curve(x, [(28, -30), (40, 0), (120, 0), (165, -6), (260, -30), (500, -70)], circular)
        rest = x - low
        low = sharpen(low, 1.7)
        low *= 0.50 / np.sqrt((low ** 2).mean())
        rest = curve(rest, [(100, 0), (230, -1.0), (420, -1.0), (900, 0), (2200, 2.0), (5000, 4.0), (9000, 6.0), (11800, 6.5), (13500, 0)], circular)
        hi = band(rest, 3500, 9000)
        air = curve(np.tanh(hi * 2.0) ** 3 + np.abs(hi) * 0.6, [(7000, -60), (10000, -6), (12000, 0), (18000, -3)], circular)
        return low, rest + 0.5 * air

    low, rest = tone(ring, True)
    lo, clean, edge = bass(n)
    hit = follow(low, 2, 45)                         # the strokes of the drum push the long notes aside for a moment
    duck = 1 - 0.38 * np.clip(hit / np.percentile(hit, 99), 0, 1)[:, None]
    under = lo * 0.62 * duck + clean * 0.16 + edge * 0.24
    room = 1 - 0.20 * np.clip(follow(lo, 4, 60) / 1.6, 0, 1)[:, None]                      # and the recording leaves the bass its range
    mid = curve(rest, [(90, -60), (130, 0), (330, 0), (520, -40)], True)
    song = low * 0.62 + rest - mid * (1 - room) * 1.6 + under

    plow, prest = tone(whole[:s + SR], False)
    pickup = (plow * 0.62 + prest)[:s]
    # the lead tone that is still sounding at the end dies away over the first bar
    after = whole[s + n - fade:s + n + int(1.1 * BAR * SR)]
    lead = curve(after - mix.split(after), [(600, -60), (900, 0), (4500, 0), (7000, -30)])[fade:]
    lead = lead * np.cos(np.linspace(0, np.pi / 2, len(lead)))[:, None] ** 2
    lead[:200] *= np.linspace(0, 1, 200)[:, None]

    again = song[:int(round(AGAIN * BAR * SR))].copy()
    again[:len(lead)] += lead * 0.9
    y = np.concatenate([pickup, song, again])
    y = compress(y * 0.185, -17, 2.0, 12, 110, 2.0)
    y = curve(y, [(24, -30), (34, -6), (46, 0), (1500, 0), (12000, 0.5)])
    y = np.tanh(y * 1.25) / np.tanh(1.25)
    y = limit(y * 1.34)
    y[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
    mix.save(out, y)
    print("%.3f s, loop from %.6f s, %.1f dB RMS, peak %.2f; bass %.1f dB against the recording"
          % (len(y) / SR, (s + len(again)) / SR, db(y), np.abs(y).max(), db(under) - db(song - under)))


if __name__ == "__main__":
    main()
