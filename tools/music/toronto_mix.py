"""Sharper drums for the Toronto track, with the tools of flamenco_mix.py and the
kit of sydney_mix.py. The recording keeps its sound and its drummer: a second kit
plays exactly the strokes that are heard in it, as hard as they are played there
and where they are played (kick, snare on 2 and 4, hi-hat), so that every stroke
gets a clear edge. Only the joints get something new: a cymbal where a part begins
and a short fill before it. All added sounds are synthesised here, no samples.

    python3 -I tools/music/toronto_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit; so is everything in here. The recording runs at
exactly 158 bpm in 4/4 and is 108 bars long, every one of them is used: the end
leads back to the beginning. Bars 40 to 47 are a quiet part with a slow beat, there
the second kit holds back and rolls into the return.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000                                       # before the kit takes it over
import sydney_mix as kit  # noqa: E402
from flamenco_mix import SR, T, Track, band, compress, curve, db, follow, noise, square  # noqa: E402

E = 60 / 316
BAR = 8 * E
FIRST = 0.076                                        # first downbeat
BARS = 108
LOUD = -14.0                                         # dB RMS, before the last limiter
CALM = range(40, 48)
PARTS = (0, 16, 32, 48, 64, 80, 96)                  # a cymbal on the first beat, a fill before it
FILLS = {15: "............s.ss", 31: "..........s.2s33", 47: "s...s...s.s.ssss", 63: "............ss23", 79: "..........ss1123", 95: "............s.ss", 107: "........s.ss1233"}


def crack():
    """Snare: short, dry, tuned a little higher than the one in Sydney, with a clap in it."""
    y = kit.snare()
    t = np.arange(len(y)) / SR
    y = y * np.exp(-t / 0.16) + 0.5 * np.sin(2 * np.pi * (238 * t + 0.8 * (1 - np.exp(-t / 0.008)))) * np.exp(-t / 0.045)
    for d in (0.0, 0.009, 0.019):                    # hands
        i = int(d * SR)
        y[i:] += 0.5 * (band(noise(0.5), 1100, 5200) * np.exp(-T(0.5) / (0.006 if d < 0.019 else 0.030)))[:len(y) - i]
    return np.tanh(1.3 * y)


def strokes(hits):
    """What the drummer plays: strength 0..1 and moment of every sixteenth, for
    kick, snare and hi-hat."""
    n = BARS * 16
    out = {}
    for name, lo, hi, before in (("kick", 38, 120, 0.012), ("snare", 1100, 5000, 0.006), ("hat", 6000, 15000, 0.005)):
        y = band(hits, lo, hi)
        p = (y ** 2).sum(1)
        k = SR // 1000
        e = np.sqrt(p[:len(p) // k * k].reshape(-1, k).mean(1))                           # one value per millisecond
        m = len(e)
        level, late = np.empty(n), np.empty(n)
        for i in range(n):
            c = i * E / 2 * 1000
            j = (int(round(c)) + np.arange(-14, 46)) % m
            level[i] = np.sqrt((e[j[6:]] ** 2).mean())
            rise = np.diff(np.convolve(e[j], np.ones(3) / 3, "same"))[2:32]               # steepest point near the grid
            late[i] = np.argmax(rise) - 11
        out[name] = (level / np.percentile(level, 94)).clip(0, 1.15), (np.clip(late / 1000 - before * 0.5, -0.006, 0.008))
    return out


def drums(n, hits):
    low, mid, room = Track(n), Track(n), Track(n)
    K = kit.rock_kick(True)
    snares = [crack() for _ in range(6)]
    gates = [kit.tiled_room(s) for s in snares[:3]]
    toms = [(kit.tom(185.0, 0.13), -0.45), (kit.tom(139.0, 0.17), 0.05), (kit.tom(98.0, 0.24), 0.5)]
    crashes = [(kit.crash(), -0.55), (kit.crash(), 0.55)]
    shut, wide = [kit.hat() for _ in range(7)], [kit.hat(True) for _ in range(3)]
    V = np.random.default_rng(34)
    play = strokes(hits)
    count = dict(kick=0, snare=0, hat=0)

    def bang(t, g, i):
        mid.hit(snares[i], t, g, 0.02)
        for y, p in zip(gates[i % 3], (-0.95, 0.95)):
            mid.hit(y, t, 0.28 * g, p)
        room.hit(snares[i], t, 0.6 * g)
        low.hit(snares[i], t, 0.16 * g)

    for bar in range(BARS):
        calm = bar in CALM
        t0 = bar * BAR
        fill = FILLS.get(bar, "." * 16)
        busy = min([i for i, c in enumerate(fill) if c != "."] + [16])
        for s in range(16):
            at = bar * 16 + s
            t = t0 + s * E / 2
            # kick: where it is heard; not on the heels of another one
            g, d = play["kick"][0][at], play["kick"][1][at]
            last = play["kick"][0][at - 1]
            if g > (0.34 if s % 2 == 0 else 0.55) and g > 0.9 * last and not (s in (4, 12) and not calm) or s == 0 and not calm:
                low.hit(K, t + d * (g > 0.34), (0.60 + 0.40 * g) * (0.8 if calm else 1.0))
                count["kick"] += 1
            # snare: 2 and 4; elsewhere only the quiet strokes in between that stand out
            g, d = play["snare"][0][at], play["snare"][1][at]
            if s < busy:
                if s in (4, 12) and not calm:
                    bang(t + d, 0.72 + 0.28 * g, int(V.integers(3)))
                    count["snare"] += 1
                elif s % 2 and g > 0.50 and not calm:
                    mid.hit(snares[3 + int(V.integers(3))], t + d, 0.20 * g, -0.1)
                elif calm and s == 12 and bar < 47:
                    bang(t, 0.42, 0)
            # hi-hat: the recorded one with an edge
            g, d = play["hat"][0][at], play["hat"][1][at]
            if g > 0.16 and s not in (4, 12):
                open_ = s == 14 and bar % 4 == 3 and not calm
                y = wide[int(V.integers(3))] if open_ else shut[int(V.integers(7))]
                mid.hit(y, t + d, (0.11 + 0.20 * g) * (1.0 if s % 2 == 0 else 0.6) * (0.5 if calm else 1.0), 0.32)
                count["hat"] += 1
            c = fill[s]
            if c == "s":
                up = 0.45 + 0.45 * s / 15
                mid.hit(snares[s % 6], t, up, -0.05)
                room.hit(snares[s % 6], t, 0.4 * up)
            elif c in "123":
                y, p = toms[int(c) - 1]
                mid.hit(y, t, 0.95, p)
                low.hit(y, t, 0.30, p * 0.4)
                room.hit(y, t, 0.4, -p)
        if bar in PARTS:
            y, p = crashes[PARTS.index(bar) % 2]
            mid.hit(y, t0, 0.42 if bar != 48 else 0.60, p)
            room.hit(y, t0, 0.16, -p)
    print("strokes:", count)
    return low.x, mid.x, square(room.x)


def main():
    src, out = sys.argv[1:3]
    mix.tune(E, FIRST, BARS, [(0, BARS, "full")], None)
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
    low, mid, wet = drums(n, hits)

    # the recording: a little less mud, a little more air; its own drums with a sharper attack on top
    song = curve(song, [(24, -24), (36, -4), (60, 0), (150, 0), (260, -1.5), (480, -1), (1000, 0), (3000, 1.0), (8000, 3.0), (14000, 4.0), (20000, 1)], True)
    own = mix.sharpen(curve(hits, [(70, -40), (130, -8), (200, 0), (900, 0), (4000, 2.0), (10000, 3.5), (20000, 0)], True), 1.4)
    own *= 1 / 10 ** (db(own) / 20)

    def push(x, release):                                                                 # 0..1, a moment early
        e = follow(x, 2, release)
        return np.roll(np.clip(e / np.percentile(e, 98), 0, 1), -int(0.010 * SR))[:, None]
    foot, hand = push(low, 50), push(mid, 40)
    deep = curve(song, [(90, 0), (150, -3), (260, -18), (500, -60)], True)
    music = 0.118 * ((song - deep) * (1 - 0.20 * hand) + deep * (1 - 0.62 * foot))
    beat = 0.60 * (0.46 * low + 0.32 * mid + 0.060 * wet) + 0.026 * own
    print("recording %.1f dB, drums %.1f dB RMS" % (db(music), db(beat)))
    y = music + beat
    y = curve(y, [(24, -30), (34, -6), (48, 0), (110, 0.5), (300, -0.8), (900, 0), (6000, 1.0), (12000, 1.8), (20000, 0)], True)
    y = compress(y, -11, 1.5, 15, 90, 0)
    y *= 10 ** ((LOUD - db(y)) / 20)
    y = np.where(np.abs(y) < 0.5, y, np.sign(y) * (0.5 + 0.55 * np.tanh((np.abs(y) - 0.5) / 0.55)))      # only the peaks are rounded
    y = mix.limit(y, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / SR, db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
