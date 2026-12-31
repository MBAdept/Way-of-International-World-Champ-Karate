"""More punch for the Kraków track, with the tools of flamenco_mix.py: its drums
are taken out, sharpened and brought to the front, own ones play along on the
same grid. Instead of claps and cajón there are a deep village drum with its
cymbal, boots on a wooden floor, heels struck together, jingles and rolls on a
marching drum. All sounds are synthesised here, no samples.

    python3 -I tools/music/mazurka_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 132 bpm in 4/4;
it hits on the eighths and on the fourth sixteenth of every half bar. After one
bar of upbeat it is built of sections of eight bars. The loop takes 96 bars.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, kick, noise, square  # noqa: E402

E = 60 / 264
BAR = 8 * E
FIRST = 0.1965 + BAR
BARS = 96
SECTIONS = [(0, 8, "build"), (8, 24, "full"), (24, 40, "full"), (40, 56, "finale"), (56, 64, "calm"), (64, 72, "rise"), (72, 80, "finale"),
            (80, 88, "full"), (88, 96, "finale")]
R = np.random.default_rng(29)


def village_drum(hard):
    """Big two-headed drum, played with a wooden mallet."""
    t = T(0.6)
    f = 62 + 74 * np.exp(-t / 0.020)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13)
    y += 0.45 * np.sin(2 * np.pi * 101 * t + 0.6) * np.exp(-t / 0.085) + 0.22 * np.sin(2 * np.pi * 163 * t) * np.exp(-t / 0.045)
    y = np.tanh(y * (2.6 if hard else 1.8))
    return y + 0.7 * band(noise(0.6), 700, 4200) * np.exp(-t / 0.006)


def cymbal():
    """Small dented cymbal on top of the drum, struck with a wire."""
    t = T(0.34)
    y = sum(np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for f, p, d in
            ((3170, 0.3, 0.09), (4210, 1.1, 0.07), (5390, 2.0, 0.10), (6830, 0.7, 0.06), (8210, 1.9, 0.05), (9740, 2.6, 0.04)))
    return 0.16 * y + 0.8 * band(noise(0.34), 5000, 15000) * np.exp(-t / 0.05)


def boot():
    """A boot on wooden boards."""
    t = T(0.2)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((92, 1.0, 0.040), (188, 0.7, 0.028), (415, 0.35, 0.014)))
    return y + 0.9 * band(noise(0.2), 350, 2600) * np.exp(-t / 0.010)


def heels():
    """Heels struck together in a jump: two hard clicks."""
    t = T(0.12)
    f = R.uniform(0.94, 1.06)
    y = sum(a * np.sin(2 * np.pi * q * f * t) * np.exp(-t / d) for q, a, d in ((1240, 0.8, 0.009), (2380, 0.6, 0.007), (3900, 0.4, 0.004)))
    y += 0.9 * band(noise(0.12), 2500, 9000) * np.exp(-t / 0.004)
    i = int(0.009 * SR)
    y[i:] += 0.5 * y[:-i]
    return y


def snare(k=1.0):
    """Deep marching drum with snares."""
    t = T(0.3)
    y = 0.8 * np.sin(2 * np.pi * (186 * t + 1.1 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.045)
    y += 1.2 * band(noise(0.3), 1500, 9500) * (0.75 * np.exp(-t / 0.022) + 0.38 * np.exp(-t / 0.085))
    return np.tanh(1.3 * y) * k


def jingles():
    t = T(0.18)
    y = sum(np.sin(2 * np.pi * f * R.uniform(0.985, 1.015) * t + R.uniform(0, 6)) * np.exp(-t / R.uniform(0.02, 0.05)) for f in (5200, 6400, 7700, 9100, 11200))
    return (0.16 * y + 0.5 * band(noise(0.18), 6000, 16000) * np.exp(-t / 0.022)) * np.minimum(1, t / 0.002)


def drums(n, hard, tops, lows):
    low, mid, room = Track(n), Track(n), Track(n)
    K, D, C = kick(hard), village_drum(hard), cymbal()
    boots = [boot() for _ in range(5)]
    clicks = [heels() for _ in range(5)]
    snares = [snare() for _ in range(6)]
    bells = [jingles() for _ in range(6)]

    def roll(t0, sixteenths, g0, g1):
        """Drum roll in thirty-seconds, swelling."""
        m = sixteenths * 2
        for s in range(m):
            g = (g0 + (g1 - g0) * (s / m) ** 1.5) * (1.2 if s % 4 == 0 else 0.85 if s % 2 else 1.0)
            y = snares[R.integers(6)]
            mid.hit(y, t0 + s * E / 4, g, -0.18)
            room.hit(y, t0 + s * E / 4, g * 0.5, 0.2)

    def stamp(t, g, people=2):
        for _ in range(people):
            y, p = boots[R.integers(5)], R.uniform(-0.6, 0.6)
            d = max(-0.003, R.normal(0.002, 0.004))
            mid.hit(y, t + d, g * R.uniform(0.8, 1.1), p)
            room.hit(y, t + d, g * 0.6, p)

    for a, b, kind in SECTIONS:
        if kind not in ("rise",):
            low.hit(boom(), a * BAR, 0.9 if kind != "calm" else 0.6)
            room.hit(boom(), a * BAR, 0.5)
        if a and kind != "calm":
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.14)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            strong = kind in ("full", "finale")
            grow = (k + 1) / (b - a) if kind in ("build", "rise") else 1.0
            at = lambda e: t0 + e * E
            top = tops[bar * 16:bar * 16 + 16]
            # kick on every beat, the big drum answers in the 3-3-2 of the recording
            for e, g in ((0, 1.0), (2, 0.82), (4, 0.94), (6, 0.82)):
                if kind == "calm":
                    if e == 0 or (e == 4 and k % 2):
                        low.hit(D, at(e), 0.55)
                    continue
                low.hit(K, at(e), g * (0.45 + 0.55 * grow))
            if strong or (kind in ("build", "rise") and grow > 0.4):
                for e, g in ((0, 0.52), (1.5, 0.29), (3, 0.40), (4, 0.43), (5.5, 0.26), (7, 0.31)):
                    low.hit(D, at(e), g * grow)
            # two and four: marching drum, boots; heels on the last eighth
            for e in (2, 6):
                if strong or kind == "build" or (kind == "rise" and grow > 0.4):
                    y = snares[R.integers(6)]
                    mid.hit(y, at(e), 0.80 * (0.5 + 0.5 * grow), 0.05)
                    room.hit(y, at(e), 0.6 * grow)
                    stamp(at(e), 0.34 * grow, 3)
            if strong:
                for e, g in ((1.5, 0.16), (3.5, 0.13), (5.5, 0.18), (7.5, 0.13)):          # ghost notes
                    mid.hit(snares[R.integers(6)], at(e), g, -0.12)
                if k % 2:
                    for e, g in ((6.5, 0.42), (7, 0.50)):
                        y = clicks[R.integers(5)]
                        mid.hit(y, at(e), g, 0.4)
                        room.hit(y, at(e), g * 0.7, 0.2)
            if kind == "finale":
                for e in (0, 1.5, 3, 4):
                    stamp(at(e), 0.24)
            # cymbal of the big drum off the beat, jingles where the recording has its cymbals
            for e in (1, 3, 5, 7):
                mid.hit(C, at(e), (0.20 if strong else 0.10) * (0.4 + 0.6 * grow), 0.3)
            for s in range(16):
                g = 0.02 + 0.15 * top[s] + (0.05 if s % 4 == 0 else 0)
                mid.hit(bells[R.integers(6)], at(s / 2), g * (1 if strong else 0.65), 0.5 if s % 4 < 2 else -0.4)
            # rolls lead over
            if last and kind != "calm":
                roll(at(0 if kind == "rise" else 4), 16 if kind == "rise" else 8, 0.10, 0.55)
            elif k % 4 == 3 and kind != "calm":
                roll(at(6), 4, 0.14, 0.42)
            if kind == "calm" and last:
                roll(at(4), 8, 0.05, 0.3)
    return low.x, mid.x, square(room.x)


def main():
    kinds = [(a, b, "build" if k == "rise" else k) for a, b, k in SECTIONS]      # loudness of the recording itself
    mix.tune(E, FIRST, BARS, kinds, drums)
    mix.main()


if __name__ == "__main__":
    main()
