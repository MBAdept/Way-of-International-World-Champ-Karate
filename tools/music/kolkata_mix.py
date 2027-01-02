"""The Kolkata track with a clear snare drum and a bass with an outline, with the
tools of flamenco_mix.py and the kit of sydney_mix.py. The recording keeps its
sound: its snare-like drum is a dull thud with hardly anything above 1 kHz, so a
second drum plays exactly its strokes, as hard and at the same moments, and gives
them the crack, the stick and the rattle that are missing; a deep hand drum does
the same for the low strokes. The recorded bass is a blur around 75 to 100 Hz; in
its place a plucked bass plays the same roots, starting only where the drums
strike. All added sounds are synthesised here, no samples.

    python3 -I tools/music/kolkata_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit; so is everything in here. The recording runs at
exactly 164 bpm in 12/8 (four beats of three pulses) and is 112 bars long, every
one of them is used: the end leads back to the beginning.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000                                       # before the kit takes it over
import sydney_mix as kit  # noqa: E402
from flamenco_mix import SR, T, Track, band, compress, curve, db, follow, noise, sharpen, square  # noqa: E402

P = 0.121955                                         # a pulse: a third of a beat
BAR = 12 * P
FIRST = 0.322                                        # first downbeat
BARS = 112
LOUD = -14.0                                         # dB RMS, before the last limiter
TUNING = 440 * 2 ** (-1.5 / 1200)
# the band stops in the last bar of a phrase; three strokes on the last beat lead back in
FILLS = (19, 31, 39, 47, 61, 63, 79, 87, 95, 111)
BELLS = (8, 20, 32, 40, 48, 56, 64, 80, 88, 96, 102)  # small cymbals where a phrase begins
# the roots as the recording plays them, two per bar: from the first beat on and from the
# stroke before the third; "-" = no bass there
ROOTS = """
- -  - -  - -  - -    - -  - -  - -  - -    G E  G B  G F  G G    G G  G D  E E  E E
F C  F C  D E  - -    G G  G E  D B  G E    A D  G B  G E  G G    D D  C C  G D  - D
D D  D D  G D  G D    D D  C C  D -  - -    G D  D B  E B  G B    C C  D B  D -  D -
G B  G A  G D  G D    E B  E B  E E  D D    G G  E E  F F  G C    D D  D -  G G  B -
G G  G D  G G  G D    G G  G D  F G  A D    G D  C G  D D  B B    D -  D -  D -  - -
G E  G E  G E  G E    G D  G B  D -  - B    D B  G G  C G  E E    F C  F C  D D  - -
G G  G D  G G  G D    G -  G -  G D  G E    G E  G B  D -  - -    - -  F -  D -  A G
""".split()                                          # E and B are flat
PITCH = {"C": 36, "D": 38, "E": 39, "F": 41, "G": 43, "A": 45, "B": 46}
SCALE = (36, 38, 39, 41, 43, 45, 46, 48, 50)


# --- instruments ---------------------------------------------------------------
def crack(hard):
    """The snare-like drum: a tight skin struck with a stick, jingling snares under it.
    hard = False: the light strokes in between, only stick and a little rattle."""
    t = T(0.36)
    bend = np.exp(-t / 0.007)
    f = R.uniform(0.985, 1.015)
    y = 0.95 * np.sin(2 * np.pi * f * (228 * t + 1.1 * (1 - bend))) * np.exp(-t / (0.060 if hard else 0.030))
    y += 0.60 * np.sin(2 * np.pi * f * (392 * t + 1.0 * (1 - bend))) * np.exp(-t / (0.036 if hard else 0.020))
    y += 0.38 * np.sin(2 * np.pi * f * 1130 * t) * np.exp(-t / 0.013)                       # stick
    y += 1.35 * band(noise(0.36), 1500, 9000) * np.exp(-t / 0.010)                          # edge
    y += (0.62 if hard else 0.24) * band(noise(0.36), 1800, 8000) * np.exp(-t / (0.085 if hard else 0.030))
    y += 0.18 * band(noise(0.36), 6000, 16000) * np.exp(-t / 0.035)
    return np.tanh(1.5 * y) * np.minimum(1, (0.36 - t) / 0.04)


def deep_drum():
    """A big drum played with the hand: short glide downwards, skin on the attack."""
    t = T(0.40)
    turn = 2 * np.pi * np.cumsum(58 + 62 * np.exp(-t / 0.022)) / SR
    y = np.sin(turn) * np.exp(-t / 0.095) + 0.30 * np.sin(2.1 * turn) * np.exp(-t / 0.040)
    y += 0.55 * band(noise(0.40), 700, 4200) * np.exp(-t / 0.0045)
    return np.tanh(1.8 * y) * np.minimum(1, (0.40 - t) / 0.05)


def bell():
    """A pair of small thick cymbals."""
    t = T(1.1)
    y = sum(g * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for f, g, d, p in
            ((2790, 1.0, 0.30, 0), (2806, 0.8, 0.32, 1), (5480, 0.5, 0.18, 2), (7340, 0.45, 0.13, 3), (9120, 0.3, 0.09, 4)))
    return (y + 0.8 * band(noise(1.1), 5000, 14000) * np.exp(-t / 0.004)) * np.minimum(1, t / 0.0008) * np.minimum(1, (1.1 - t) / 0.2)


def string(f, s):
    """A round string plucked near the bridge: firm start, clean end."""
    t = T(s + 0.03)
    y = np.zeros(len(t))
    for h in range(1, 27):
        if h * f > 4200:
            break
        y += np.sin(np.pi * h * 0.19) / h ** 0.76 * np.sin(2 * np.pi * h * f * np.sqrt(1 + 0.00008 * h * h) * t) * np.exp(-t * (1.3 + 0.85 * h * (f / 73) ** 0.5))
    y += 0.34 * band(noise(s + 0.03), 1200, 4200)[:len(t)] * np.exp(-t / 0.005)
    return y * np.minimum(1, t / 0.0025) * np.clip((s + 0.014 - t) / 0.014, 0, 1)


# --- what the recording plays ----------------------------------------------------
def strokes(hits):
    """Strength 0..1 and moment of every pulse, for the low drum, the snare-like one
    and everything that jingles."""
    n = BARS * 12
    out = {}
    for name, lo, hi, before in (("low", 38, 130, 0.010), ("snare", 1100, 5000, 0.005), ("top", 6000, 14000, 0.005)):
        p = (band(hits, lo, hi) ** 2).sum(1)
        k = SR // 1000
        e = np.sqrt(p[:len(p) // k * k].reshape(-1, k).mean(1))                           # one value per millisecond
        m = len(e)
        level, late = np.empty(n), np.empty(n)
        for i in range(n):
            j = (int(round(i * P * 1000)) + np.arange(-16, 46)) % m
            level[i] = np.sqrt((e[j[8:]] ** 2).mean()) - 0.6 * e[j[:8]].mean()              # what begins here, not what still rings
            rise = np.diff(np.convolve(e[j], np.ones(3) / 3, "same"))[2:32]
            late[i] = np.argmax(rise) - 13
        level = level.clip(0)
        out[name] = (level / np.percentile(level, 94)).clip(0, 1.15), np.clip(late / 1000 - before * 0.5, -0.006, 0.007)
    return out


def drums(n, play):
    low, mid, room = Track(n), Track(n), Track(n)
    D = deep_drum()
    loud, light, B = [crack(True) for _ in range(6)], [crack(False) for _ in range(6)], bell()
    V = np.random.default_rng(43)
    count = dict(low=0, loud=0, light=0)
    for bar in range(BARS):
        for s in range(12):
            at = bar * 12 + s
            t = at * P
            g, d = play["low"][0][at], play["low"][1][at]
            if g > (0.30 if s in (0, 5, 6) else 0.42) and g > 0.8 * play["low"][0][at - 1]:
                low.hit(D, t + d, 0.45 + 0.55 * g)
                count["low"] += 1
            g, d = play["snare"][0][at], play["snare"][1][at]
            if bar in FILLS and s > 8:                                                      # leads back in
                up = (0.50, 0.68, 0.92)[s - 9]
                mid.hit(loud[int(V.integers(6))], t, up, (-0.2, 0.15, 0.0)[s - 9])
                room.hit(loud[0], t, 0.5 * up)
                continue
            accent = g > 0.72 or s in (0, 9) and g > 0.42                                    # one and four carry the groove
            if accent:
                y = loud[int(V.integers(6))]
                mid.hit(y, t + d, 0.58 + 0.42 * g, 0.03)
                low.hit(y, t + d, 0.14 * g)
                room.hit(y, t + d, 0.55 * g)
                count["loud"] += 1
            elif g > 0.20:
                mid.hit(light[int(V.integers(6))], t + d, 0.10 + 0.46 * g, -0.12 if s % 2 else 0.12)
                count["light"] += 1
        if bar in BELLS:
            mid.hit(B, bar * BAR, 0.20, 0.45)
            mid.hit(B, bar * BAR + 6 * P, 0.11, 0.45)
    print("strokes:", count)
    return low.x, mid.x, square(room.x)


def line(play):
    """(pulse, length, midi note, strength) of every stroke of the bass: the roots of the
    recording, struck where its drums strike."""
    assert len(ROOTS) == 2 * BARS
    low, snare = play["low"][0], play["snare"][0]
    out = []
    for bar in range(BARS):
        a, b = ROOTS[2 * bar:2 * bar + 2]
        after = ROOTS[(2 * bar + 2) % (2 * BARS)]
        g = low[12 * bar:12 * bar + 12] + 0.35 * snare[12 * bar:12 * bar + 12]
        turn = 5 if g[5] >= 0.8 * g[6] else 6                                                # the second root comes early, with the drum
        starts = []
        if a != "-":
            starts += [(0, PITCH[a])]
            second = max((2, 3), key=lambda s: g[s])
            if g[second] > 0.45:
                starts += [(second, PITCH[a])]
        if b != "-":
            starts += [(turn, PITCH[b])]
            if b == a and g[8] > 0.35:                                                       # same root: the octave answers
                starts += [(8, PITCH[b] + (12 if PITCH[b] < 42 else -5))]
            if g[9] > 0.35 or after == "-":
                starts += [(9, PITCH[b])]
            if after != "-" and after != b and g[11] + g[10] > 0.5:                          # one step towards the next root
                to = PITCH[after]
                near = [p for p in SCALE if p != to]
                starts += [(11, min(near, key=lambda p: abs(p - to) + (0.5 if (p < to) != (PITCH[b] < to) else 0)))]
        starts = sorted(dict(starts).items())
        end = 12 if b != "-" else 5                                                          # where the band stops, the bass stops as well
        for (s, p), z in zip(starts, [s for s, _ in starts[1:]] + [max(end, starts[-1][0] + 2) if starts else 0]):
            out.append((12 * bar + s, z - s, p, 1.0 if s == 0 else 0.95 if s == turn else 0.80))
    return out


def bass(n, notes):
    deep, strings, on = Track(n), Track(n), np.zeros(n)
    for s, length, note, g in notes:
        f = TUNING * 2 ** ((note - 69) / 12)
        d = length * P - (0.022 if length == 1 else 0.038)                                   # the gap before the next stroke makes the outline
        strings.hit(string(f, d), s * P, g)
        t = T(d + 0.02)
        sub = 0.55 if note >= 43 else 0.0                                                    # the high roots get their lower octave
        y = np.sin(2 * np.pi * f * t) + sub * np.sin(np.pi * f * t) + 0.42 * np.sin(4 * np.pi * f * t + 0.3) + 0.14 * np.sin(6 * np.pi * f * t)
        y *= 1 + 0.60 * np.exp(-t / 0.040)
        deep.hit(y * np.exp(-t / 0.70) * np.minimum(1, t / 0.004) * np.clip((d + 0.014 - t) / 0.014, 0, 1), s * P, g)
        a, b = int(s * P * SR), int((s + length) * P * SR)
        on[a:b] = 1
    lo, st = (v.x / np.sqrt((v.x ** 2).mean()) for v in (deep, strings))
    lo = curve(np.tanh(0.8 * lo) / 0.8, [(28, -30), (38, -4), (47, 0), (200, 0), (340, -14), (700, -60)], True)
    clean = curve(st, [(60, -24), (130, -4), (300, 0), (800, 2), (1700, 2), (3200, -4), (6500, -40)], True)
    edge = curve(np.tanh(2.4 * clean), [(150, -40), (320, -6), (700, 0), (1900, 2), (3200, -5), (6000, -50)], True)
    k = int(0.03 * SR)
    on = np.convolve(np.r_[on[-k:], on, on[:k]], np.ones(2 * k + 1) / (2 * k + 1), "valid")[:n]
    return lo, clean, edge, on[:, None]


R = np.random.default_rng(5)


def main():
    src, out = sys.argv[1:3]
    whole = mix.load(src)
    n, s, k = int(round(BARS * BAR * SR)), int(round(FIRST * SR)), int(0.020 * SR)
    whole = np.pad(whole, ((0, max(0, s + n - len(whole))), (0, 0)))
    hits = mix.split(whole)
    w = np.linspace(0, np.pi / 2, k)[:, None]

    def loop(x):                                                                          # what rings on after the end runs into the start
        y = x[s:s + n].copy()
        y[-k:] = y[-k:] * np.cos(w) + x[s - k:s] * np.sin(w)
        rest = x[s + n:]
        fade = np.linspace(1, 0, len(rest))[:, None] * np.minimum(1, np.arange(len(rest)) / k)[:, None]
        y[:len(rest)] += 0.7 * rest * fade
        return y

    unit = 10 ** (db(whole[s:s + n]) / 20)
    song, hits = loop(whole) / unit, loop(hits) / unit
    play = strokes(hits)
    low, mid, wet = drums(n, play)
    notes = line(play)
    print("bass:", len(notes), "notes")
    lo, clean, edge, on = bass(n, notes)

    # the recording: its blurred bass makes room where the own one plays, less mud, more air
    hum = curve(song - hits, [(30, 0), (125, 0), (170, -8), (280, -30), (500, -70)], True)
    song = song - 0.78 * on * hum
    song = curve(song, [(24, -24), (36, -4), (60, 0), (150, 0), (260, -1.5), (480, -1), (1000, 0), (3000, 1.5), (8000, 3.0), (14000, 4.0), (20000, 1)], True)
    own = sharpen(curve(hits, [(70, -40), (130, -8), (190, 0), (900, 0), (2500, 4.0), (9000, 4.0), (20000, 0)], True), 1.4)
    own *= 1 / 10 ** (db(own) / 20)

    def push(x, release):                                                                 # 0..1, a moment early
        e = follow(x, 2, release)
        return np.roll(np.clip(e / np.percentile(e, 98), 0, 1), -int(0.010 * SR))[:, None]
    foot, hand = push(low, 50), push(mid, 40)
    deep = curve(song, [(90, 0), (150, -3), (260, -18), (500, -60)], True)
    music = 0.118 * ((song - deep) * (1 - 0.30 * hand) + deep * (1 - 0.45 * foot))
    under = (0.086 * lo * (1 - 0.34 * foot) + 0.026 * clean + 0.034 * edge)
    beat = 0.50 * (0.40 * low + 0.43 * mid + 0.060 * wet) + 0.026 * own
    print("recording %.1f dB, drums %.1f dB, bass %.1f dB RMS" % (db(music), db(beat), db(under)))
    y = music + beat + under
    y = curve(y, [(24, -30), (34, -6), (46, 0), (110, 0), (300, -0.8), (900, 0), (6000, 0.0), (12000, 0.0), (20000, 0)], True)
    y = compress(y, -11, 1.5, 15, 90, 0)
    y *= 10 ** ((LOUD - db(y)) / 20)
    y = np.where(np.abs(y) < 0.5, y, np.sign(y) * (0.5 + 0.55 * np.tanh((np.abs(y) - 0.5) / 0.55)))      # only the peaks are rounded
    y = mix.limit(y, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / SR, db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
