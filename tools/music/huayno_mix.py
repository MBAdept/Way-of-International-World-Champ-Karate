"""More punch for the Peru track, with the tools of flamenco_mix.py: its drums
are taken out, sharpened, given the ring of a drum skin and brought to the
front. A pair of bongos leads (tuned to the song, a fifth apart: D and A), with
a conga below them, a deep Andean bombo, rattles made of goat hooves and hands.
All added sounds are synthesised here, no samples.

    python3 -I tools/music/huayno_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 159 bpm in 4/4
and accents the eighths 1, 4, 5 and 7. It is built of phrases of four bars. The
loop leaves out the first four and the last four bars and takes 100.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, clap, kick, noise, square  # noqa: E402

E = 60 / 318
BAR = 8 * E
FIRST = 0.0809 + 2 * E + 4 * BAR
BARS = 100
SECTIONS = [(0, 8, "build"), (8, 16, "full"), (16, 24, "full"), (24, 32, "talk"), (32, 40, "full"), (40, 48, "full"), (48, 56, "finale"),
            (56, 64, "calm"), (64, 68, "rise"), (68, 72, "full"), (72, 80, "full"), (80, 88, "finale"), (88, 96, "talk"), (96, 100, "rise")]
R = np.random.default_rng(41)
MACHO, HEMBRA, CONGA = 440.0, 293.7, 220.0          # A, D, A
# modes of a round skin: (ratio, strength, decay relative to the lowest)
SKIN = ((1.0, 1.0, 1.0), (1.594, 0.42, 0.55), (2.136, 0.26, 0.40), (2.296, 0.18, 0.34), (2.653, 0.13, 0.28), (2.918, 0.10, 0.24))


def skin(f, ring, length=0.5):
    """Struck skin; the pitch starts a little high and settles."""
    t = T(length)
    turn = 2 * np.pi * np.cumsum(f * (1 + 0.085 * np.exp(-t / 0.012))) / SR
    y = sum(a * np.sin(turn * q + 1.3 * i) * np.exp(-t / (ring * d)) for i, (q, a, d) in enumerate(SKIN))
    return y * np.minimum(1, t / 0.0007) * np.minimum(1, (length - t) / 0.02)


def open_tone(f, ring):
    """Finger off the skin at once: it sings."""
    t = T(0.5)
    y = skin(f * R.uniform(0.994, 1.006), ring * R.uniform(0.92, 1.08))
    y += 0.55 * band(noise(0.5), 1400, 6500) * np.exp(-t / 0.0035)           # the finger
    y += 0.20 * np.sin(2 * np.pi * 860 * t) * np.exp(-t / 0.012)              # the wooden shell
    return np.tanh(1.25 * y)


def slap(f):
    """Cupped hand at the rim: short, bright, loud."""
    t = T(0.5)
    y = 0.7 * skin(f * 1.02, 0.030) + 0.55 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t / 0.014)
    y += 1.15 * band(noise(0.5), 1900, 9000) * (np.exp(-t / 0.006) + 0.22 * np.exp(-t / 0.028))
    return np.tanh(1.5 * y)


def tip(f):
    """Fingertips or thumb on the damped skin, the running notes in between."""
    t = T(0.5)
    return 0.55 * skin(f * R.uniform(0.98, 1.03), 0.018) + 0.6 * band(noise(0.5), 1100, 5200) * np.exp(-t / 0.0045)


def bombo(hard):
    """Big drum of the Andes with a furry skin: low, round, hardly any click."""
    t = T(0.7)
    f = 58 + 52 * np.exp(-t / 0.024)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.15) + 0.34 * np.sin(2 * np.pi * 93 * t + 0.5) * np.exp(-t / 0.10)
    return np.tanh(y * (2.4 if hard else 1.7)) + 0.35 * band(noise(0.7), 250, 1800) * np.exp(-t / 0.008)


def rattle():
    """Bunch of dried hooves: a dozen little knocks close together."""
    y = np.zeros(int(0.2 * SR))
    for _ in range(13):
        t = T(0.03)
        f = R.uniform(2300, 5600)
        k = np.sin(2 * np.pi * f * t) * np.exp(-t / R.uniform(0.002, 0.005)) + 0.5 * band(noise(0.03), 3000, 9000) * np.exp(-t / 0.002)
        i = int(min(R.gamma(2.0, 0.013), 0.16) * SR)
        y[i:i + len(k)] += k * R.uniform(0.3, 1.0)
    return y / np.abs(y).max()


def ring_like_skin(own):
    """Lets the recorded drums ring in the two notes of the bongos."""
    t = T(0.22)
    ir = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((HEMBRA, 1.0, 0.050), (MACHO, 0.9, 0.036), (CONGA, 0.5, 0.055), (HEMBRA * 1.594, 0.3, 0.025)))
    n = len(own)
    m = mix.quick(n + len(ir))
    y = np.fft.irfft(np.fft.rfft(own, m, axis=0) * np.fft.rfft(ir, m)[:, None], m, axis=0)
    y[:len(ir)] += y[n:n + len(ir)]
    y = y[:n]
    return own * 0.92 + y * 0.48 * np.sqrt((own ** 2).mean() / (y ** 2).mean())


# one bar of the bongos in eighths: (drum, stroke, strength); the accents are
# those of the recording, the rest runs through as in the "martillo"
HAMMER = [("m", "o", 1.0), ("m", "t", 0.34), ("h", "t", 0.46), ("h", "o", 0.78), ("m", "s", 0.92), ("m", "t", 0.34), ("h", "o", 1.0), ("m", "t", 0.50)]
ANSWER = [("m", "o", 1.0), ("m", "t", 0.34), ("m", "o", 0.62), ("h", "o", 0.80), ("m", "s", 0.88), ("h", "t", 0.36), ("c", "o", 0.92), ("h", "o", 0.66)]
# fills in sixteenths over half a bar
FILLS = ["m.mmh.hh", "mmhhmmcc", "m.hm.hcc", "mmmmhhhc", "s.mshhcc"]
RUN = "mmhhmmhhmhchmhcc"                             # over a whole bar, into the next section


def drums(n, hard, tops, lows):
    low, mid, room, hands = Track(n), Track(n), Track(n), Track(n)
    K, D = kick(hard), bombo(hard)
    tune = {"m": (MACHO, 0.062, -0.22), "h": (HEMBRA, 0.085, 0.20), "c": (CONGA, 0.120, 0.42)}
    kit = {(d, s): [make(d) for _ in range(5)] for d in tune for s, make in
           (("o", lambda d: open_tone(*tune[d][:2])), ("s", lambda d: slap(tune[d][0])), ("t", lambda d: tip(tune[d][0])))}
    hooves = [rattle() for _ in range(6)]
    palms = [(clap(True), R.uniform(-0.7, 0.7)) for _ in range(7)]
    shakes = [mix.shaker() for _ in range(6)]

    def bongo(t, d, s, g):
        y, p = kit[d, s][R.integers(5)], tune[d][2]
        t += max(-0.004, R.normal(0.0, 0.0025))
        g *= R.uniform(0.90, 1.08)
        hands.hit(y, t, g, p)
        room.hit(y, t, g * (0.20 if s == "t" else 0.42), -p)

    def run(t0, notes, g0, g1):
        """Notes in sixteenths, swelling; s = slap on the high drum."""
        for i, c in enumerate(notes):
            if c != ".":
                g = g0 + (g1 - g0) * i / len(notes)
                bongo(t0 + i * E / 2, "m" if c == "s" else c, "s" if c == "s" else "o", g * (1.1 if i % 4 == 0 else 0.9))

    for a, b, kind in SECTIONS:
        if kind not in ("rise", "talk"):
            low.hit(boom(), a * BAR, 0.85 if kind != "calm" else 0.55)
            room.hit(boom(), a * BAR, 0.45)
        if a and kind in ("full", "finale"):
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.12)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            strong = kind in ("full", "finale", "talk")
            grow = (k + 1) / (b - a) if kind in ("build", "rise") else 1.0
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            # the floor: kick on every beat, bombo on the accents
            for e, g in ((0, 0.92), (2, 0.70), (4, 0.84), (6, 0.70)):
                if kind == "calm":
                    if e == 0:
                        low.hit(D, at(e), 0.62)
                    continue
                low.hit(K, at(e), g * (0.55 + 0.45 * grow) * (0.80 if kind == "talk" else 1.0))
            if kind != "calm":
                for e, g in ((0, 0.50), (3, 0.42), (6, 0.46), (7, 0.18)):
                    low.hit(D, at(e), g * (0.4 + 0.6 * grow) * (0.85 + 0.25 * bot[2 * e]))
            # the bongos: a fill at the end of every second bar where they talk, else every fourth
            fill = last or k % 4 == 3 or (kind in ("talk", "calm") and k % 2 == 1)
            whole = last and kind != "calm"
            loud = {"build": 0.55 + 0.35 * grow, "rise": 0.60 + 0.40 * grow, "calm": 0.72, "talk": 1.0, "full": 0.88, "finale": 0.98}[kind]
            for e, (d, s, g) in enumerate(ANSWER if k % 2 else HAMMER):
                if whole or (fill and e >= 4):
                    break
                bongo(at(e), d, s, g * loud)
                if strong and s == "t" and top[2 * e + 1] > 0.35:               # sixteenths where the recording has them
                    bongo(at(e + 0.5), "m" if e % 4 < 2 else "h", "t", 0.32 * loud * (0.5 + 0.5 * top[2 * e + 1]))
            if whole:
                run(at(0), RUN, 0.50 * loud, 1.0 * loud)
            elif fill:
                run(at(4), FILLS[(bar // 2) % len(FILLS)], 0.62 * loud, 1.0 * loud)
            # two and four: hooves and hands
            for e in (2, 6):
                if kind != "calm":
                    y, p = hooves[R.integers(6)], R.uniform(0.2, 0.6)
                    mid.hit(y, at(e) - 0.012, 0.60 * grow, p)
                    room.hit(y, at(e) - 0.012, 0.30 * grow, -p)
                    for _ in range(3 if strong else 2):
                        c, p = palms[R.integers(7)]
                        mid.hit(c, at(e) + max(-0.004, R.normal(0.003, 0.005)), (0.30 if kind == "finale" else 0.22) * grow, p)
            if kind == "finale":
                for e in (0, 3):
                    mid.hit(hooves[R.integers(6)], at(e) - 0.012, 0.34, -0.45)
            # shaker where the recording has its high drums
            for s in range(16):
                g = 0.02 + 0.13 * top[s] + (0.05 if s % 4 == 2 else 0)
                mid.hit(shakes[R.integers(6)], at(s / 2), g * (1 if strong else 0.7), 0.5 if s % 4 < 2 else -0.4)
    return low.x, mid.x, square(room.x), hands.x


def main():
    loudness = {"rise": "build", "talk": "full"}                               # of the recording itself
    mix.tune(E, FIRST, BARS, [(a, b, loudness.get(k, k)) for a, b, k in SECTIONS], drums, ring_like_skin)
    mix.main()


if __name__ == "__main__":
    main()
