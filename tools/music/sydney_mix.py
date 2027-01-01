"""A rhythm section for the Sydney track, with the tools of flamenco_mix.py. The
recording has hardly any drums (20 dB below its bass) and a thin bass. So a pub
rock kit plays along: kick, a fat snare in a tiled room, three toms tuned to the
song, hi-hat, ride and crash; and an electric bass, played hard with a pick,
doubles the bass notes of the recording an eighth at a time, with a deep layer
below it and a growl on top. The recorded bass makes way for it. All added
sounds are synthesised here, no samples.

    python3 -I tools/music/sydney_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 165 bpm in 4/4,
but it was put together from two parts: after 71 bars half a bar is too much.
It is cut out, which leaves an even grid of 112 bars; the loop takes them all.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, curve, kick, noise, square  # noqa: E402

E = 60 / 330
BAR = 8 * E
FIRST = 0.0170 + 3 * E                               # first downbeat
END_A, START_B = FIRST + 71 * BAR, 0.0460 + 575 * E   # the same downbeat at the end of part one and in part two
BARS = 112
SECTIONS = [(0, 4, "riff"), (4, 16, "full"), (16, 28, "full"), (28, 32, "finale"), (32, 44, "half"), (44, 48, "rise"), (48, 56, "full"), (56, 64, "finale"),
            (64, 68, "calm"), (68, 72, "rise"), (72, 84, "full"), (84, 96, "finale"), (96, 104, "half"), (104, 112, "finale")]
TUNING = 440 * 2 ** (9 / 1200)                       # the recording is 9 cents sharp
R = np.random.default_rng(61)

# the notes of the recorded bass, eighth by eighth, eight bars a line (B = b flat)
NOTES = """
DDDDDDDD FFFFFFFF DDDDDDFF FFFFCCCC DDDFFFFF DDDDDDCC AAAAADDD DDDDDDDD
DDBBFFFF DDAACCAG DDBBCCFF DDFFFGGD BBBBBBBB CCCCCCCC DDAADDDD DDAFFFFA
DDDDDDFF CCCCCCAA GGGGFFFF DDDDDDFF DDDDDCFF GGGGGGFF DDDDDDDF DDDDDDFA
GGGGGGGG CCCCDDDD DDDDDDFF DDAAACGA BBBBBBBA CCCCCCCC DDDDDDDD DDDDDDFA
DDFFFFAA AAAEEFFF FFFFFFFE EEEEAADD DDDDDDDD DDGGCCGG DDDDDDFF FFFFFFFF
GGGGDDFF DDCCCCAF DDAADDFF DDFFFFFF DDFFDCFD GGGGGGFF DDDDDDDD DDGGFFFF
DDGGDFFD DDDDEEEE DDCDDDFF DDFFFFFF GGFDDGGD DDDDDDCC DDDDDDFF DDDDDCFA
GGGGBBBB CCCCDDDD DDDDDDFF GGGAACCC BBBBBBBA CCCCCCCC DDDDDDDD DDDDDDDD
DDDDDDDD DDEEEEEE DDDDDDFF DDFFFFFF CCCCCCCC DDDFFFFF DDDDDDDF FFFFFFFF
DDDDDDFF DDDDDDDD DDDFCCCD DDDDDDDD DDBBBBFF DDDACCAG DDBBCCFF DDDFFFDD
BBBBBBBB CCCCCCCG DDAAACCA DDAFFFFA DDDDFFFG GGGGAAAA DDDDDDFF DDDDDCFA
GGGGBBBB CCCCDDDD DDDDDDFF GGGAACGA BBBBBBBA CCCCCCCC DDDDDDDF FFFDDDFF
DDDDDDDD GGGFFFFF FFFFFFFF EEEECCCC DDAAAAAA DDDDCCGG AAAAADDD DDDDCCCD
FFFFFFGG GGGGGGGG DDDCCDFF FFDDDDAA FFFFFFFF FFFFFFFF DDDDDDDD FFFFFFFA
"""
PITCH = {"E": 28, "F": 29, "G": 31, "A": 33, "B": 34, "C": 36, "D": 38}      # E1 to D2


def splice(x):
    """Takes out the half bar between the two parts."""
    k, lead = int(0.030 * SR), int(0.006 * SR)       # glide just before the downbeat
    a, b = int(round(END_A * SR)) - lead, int(round(START_B * SR)) - lead
    w = np.linspace(0, np.pi / 2, k)[:, None]
    return np.concatenate([x[:a - k], x[a - k:a] * np.cos(w) + x[b - k:b] * np.sin(w), x[b:]])


# --- instruments (mono, start at the attack) ---------------------------------
def rock_kick(hard):
    """Deep kick with a hard beater."""
    t = T(0.42)
    y = kick(hard) + 0.55 * band(noise(0.42), 2600, 7000) * np.exp(-t / 0.0035)
    return y + 0.45 * np.sin(2 * np.pi * (52 * t + 1.2 * (1 - np.exp(-t / 0.02)))) * np.exp(-t / 0.11)


def snare(k=1.0):
    """Metal shell, tuned low, hit on the rim as well: crack, body, rattle."""
    t = T(0.5)
    bend = np.exp(-t / 0.010)
    y = 1.00 * np.sin(2 * np.pi * (196 * t + 0.9 * (1 - bend))) * np.exp(-t / 0.070)
    y += 0.55 * np.sin(2 * np.pi * (331 * t + 0.9 * (1 - bend))) * np.exp(-t / 0.045)
    y += 0.22 * np.sin(2 * np.pi * 911 * t) * np.exp(-t / 0.030)                            # rim
    y += 1.55 * band(noise(0.5), 1400, 9500) * (0.80 * np.exp(-t / 0.014) + 0.42 * np.exp(-t / 0.110))
    y += 0.60 * band(noise(0.5), 4500, 15000) * np.exp(-t / 0.060)
    return np.tanh(1.5 * y) * k


def tiled_room(y):
    """Loud, short, cut off: the room of a pub, tiled up to the ceiling."""
    n = int(0.20 * SR)
    t = np.arange(n) / SR
    out = []
    for _ in range(2):
        ir = band(R.standard_normal(n), 250, 8000) * (0.55 + 0.45 * np.exp(-t / 0.05)) * np.clip((0.20 - t) / 0.03, 0, 1) * np.minimum(1, t / 0.004)
        m = mix.quick(len(y) + n)
        w = np.fft.irfft(np.fft.rfft(y, m) * np.fft.rfft(ir, m), m)[:len(y) + n]
        out.append(w / np.abs(w).max())
    return out


def tom(f, ring):
    t = T(0.7)
    turn = 2 * np.pi * np.cumsum(f * (1 + 0.38 * np.exp(-t / 0.035))) / SR
    y = np.sin(turn) * np.exp(-t / ring) + 0.38 * np.sin(1.59 * turn) * np.exp(-t / (0.5 * ring)) + 0.18 * np.sin(2.14 * turn) * np.exp(-t / (0.3 * ring))
    return (np.tanh(1.9 * y) + 0.75 * band(noise(0.7), 900, 6000) * np.exp(-t / 0.006)) * np.minimum(1, (0.7 - t) / 0.05)


def metal(seconds, lo, hi, decay, tones):
    """Cymbals: a cloud of partials that fit nowhere, and noise."""
    t = T(seconds)
    y = np.zeros(len(t))
    for _ in range(tones):
        f = np.exp(R.uniform(np.log(lo), np.log(hi)))
        y += np.sin(2 * np.pi * f * t + R.uniform(0, 6)) * np.exp(-t / (decay * R.uniform(0.5, 1.2) * (lo / f) ** 0.4)) * R.uniform(0.3, 1)
    y = y / np.sqrt(tones) + 0.9 * band(noise(seconds), lo, hi * 1.2) * np.exp(-t / (0.7 * decay))
    return y * np.minimum(1, (seconds - t) / (0.2 * seconds))


def crash():
    t = T(2.0)
    return 0.75 * metal(2.0, 2600, 13500, 0.60, 70) + 0.7 * band(noise(2.0), 900, 5000) * np.exp(-t / 0.05)


def ride():
    t = T(0.7)
    return 0.45 * metal(0.7, 3300, 12500, 0.26, 40) + 0.55 * (np.sin(2 * np.pi * 3520 * t) + 0.6 * np.sin(2 * np.pi * 5270 * t)) * np.exp(-t / 0.045)


def hat(open_=False):
    return metal(0.34, 5600, 15500, 0.17, 40) if open_ else metal(0.09, 6200, 15500, 0.022, 30)


def drums(n, hard, tops, lows):
    low, mid, room = Track(n), Track(n), Track(n)
    K = rock_kick(hard)
    snares = [snare() for _ in range(6)]
    gates = [tiled_room(s) for s in snares[:3]]
    toms = [(tom(146.8, 0.15), -0.45), (tom(110.0, 0.19), 0.05), (tom(73.4, 0.26), 0.50)]
    crashes = [(crash(), -0.55), (crash(), 0.55)]
    rides = [ride() for _ in range(4)]
    shut, wide = [hat() for _ in range(7)], [hat(True) for _ in range(3)]

    def bang(t, g):
        """Snare on the beat, with its room."""
        i = R.integers(3)
        mid.hit(snares[i], t, g, 0.04)
        for y, p in zip(gates[i], (-0.9, 0.9)):
            mid.hit(y, t, 0.34 * g, p)
        room.hit(snares[i], t, 0.7 * g)

    def tap(t, g):
        mid.hit(snares[R.integers(6)], t + R.normal(0, 0.0015), g, -0.08)

    def drum(t, which, g):
        y, p = toms[which]
        mid.hit(y, t, 0.95 * g, p)
        low.hit(y, t, (0.10, 0.20, 0.42)[which] * g, p * 0.4)
        room.hit(y, t, 0.5 * g, -p)

    def splash(t, g, which=0):
        y, p = crashes[which]
        mid.hit(y, t, 0.42 * g, p)
        room.hit(y, t, 0.18 * g, -p)

    def fill(t0, text, g0, g1):
        """s = snare, 1 2 3 = toms from high to low, k = kick; in sixteenths."""
        for i, c in enumerate(text):
            g = (g0 + (g1 - g0) * i / len(text)) * (1.0 if i % 2 == 0 else 0.84)
            if c == "s":
                bang(t0 + i * E / 2, g) if i % 4 == 0 else tap(t0 + i * E / 2, 0.85 * g)
            elif c in "123":
                drum(t0 + i * E / 2, int(c) - 1, g)
            elif c == "k":
                low.hit(K, t0 + i * E / 2, 0.7 * g)

    half = ["s.ss1122", "ss112233", "s.s.1123", "1.122.33"]
    whole = ["s.sss.ss11222333", "sss.111.222.3333", "ssss1111ssss3333"]

    for a, b, kind in SECTIONS:
        if kind != "rise":
            splash(a * BAR, 1.0 if kind != "calm" else 0.55, 0)
            low.hit(boom(), a * BAR, 0.75 if kind != "calm" else 0.5)
        if a and kind in ("full", "finale", "half"):
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.14)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            grow = (k + 1) / (b - a) if kind == "rise" else 1.0
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            stop = 0 if last and kind in ("full", "finale", "rise") else 4 if last or k % 4 == 3 else 8      # here the fill begins
            if kind in ("riff", "full", "finale"):
                pushes = [(0, 1.0), (3, 0.66), (4, 0.92), (7, 0.52)] if k % 2 else [(0, 1.0), (2, 0.58), (4, 0.92), (5, 0.62)]
                if kind == "finale":
                    pushes = [(0, 1.0), (2, 0.78), (4, 0.95), (6, 0.78), (3 if k % 2 else 5, 0.60)]
                for e, g in pushes:
                    if e < max(stop, 1):
                        low.hit(K, at(e), g * (0.88 + 0.12 * bot[2 * e]))
                for e in (2, 6):
                    if e < stop:
                        bang(at(e), 0.98)
                for e, g in ((1.5, 0.13), (3.5, 0.17), (4.5, 0.11), (7.5, 0.16)):         # ghost notes
                    if e < stop and kind != "riff":
                        tap(at(e), g)
                for e in range(8):
                    if e >= stop:
                        break
                    if kind == "finale":                                                  # ride on the beat, crash on every second one
                        mid.hit(rides[R.integers(4)], at(e), (0.34 if e % 2 == 0 else 0.20), 0.42)
                    else:
                        y = wide[R.integers(3)] if e == 7 and k % 2 else shut[R.integers(7)]
                        mid.hit(y, at(e), (0.34 if e % 2 == 0 else 0.23) + 0.08 * top[2 * e], -0.38)
                        if top[2 * e + 1] > 0.3:
                            mid.hit(shut[R.integers(7)], at(e + 0.5), 0.12, -0.38)
                if kind == "finale" and k % 2 == 0 and k:
                    splash(t0, 0.62, k // 2 % 2)
                if last:
                    fill(at(0), whole[a % 3], 0.62, 1.0)
                    for e in (0, 2, 4, 6):
                        low.hit(K, at(e), 0.72)
                elif stop == 4:
                    fill(at(4), half[bar // 4 % 4], 0.62, 0.95)
            elif kind == "half":                                                          # half as fast: one heavy snare per bar, toms roll below it
                for e, g in ((0, 1.0), (1, 0.50), (3, 0.72), (6, 0.66)) if k % 2 == 0 else ((0, 1.0), (3, 0.72), (5, 0.55), (7, 0.60)):
                    if e < stop:
                        low.hit(K, at(e), g)
                if stop > 4:
                    bang(at(4), 1.08)
                for e, w, g in ((1.5, 2, 0.36), (2, 2, 0.50), (3, 1, 0.40), (5.5, 2, 0.34), (6, 1, 0.46), (7, 2, 0.54)):
                    if e < stop:
                        drum(at(e), w, g)
                for e in (0, 2, 4, 6):
                    if e < stop:
                        mid.hit(wide[R.integers(3)] if e == 6 else shut[R.integers(7)], at(e), 0.34, -0.38)
                if k and k % 4 == 0:
                    splash(t0, 0.7, 1)
                if stop == 4:
                    fill(at(4), half[(bar // 4 + 1) % 4], 0.66, 1.0)
            elif kind == "calm":                                                          # only a pulse on the low tom and a foot on the hat
                low.hit(K, at(0), 0.55)
                for e, w, g in ((0, 2, 0.36), (1.5, 2, 0.20), (3, 2, 0.30), (4, 1, 0.24), (6, 2, 0.32), (7, 1, 0.20)):
                    drum(at(e), w, g)
                for e in (2, 6):
                    mid.hit(shut[R.integers(7)], at(e), 0.26, -0.38)
            else:                                                                         # rise: ever denser on the snare and the low tom
                for e in (0, 2, 4, 6):
                    low.hit(K, at(e), 0.60 + 0.30 * grow)
                for s in range(0, 16, 1 if grow > 0.7 else 2):
                    if last and s >= 8:
                        break
                    tap(at(s / 2), (0.16 + 0.44 * grow) * (1.0 if s % 4 == 0 else 0.72))
                    if s % 4 == 0:
                        drum(at(s / 2), 2, 0.30 + 0.4 * grow)
                if last:
                    fill(at(4), "ss112233", 0.75, 1.05)
    return low.x, mid.x, square(room.x)


# --- bass --------------------------------------------------------------------
def pluck(f, length, bite):
    """A string of an electric bass, struck near the bridge with a pick."""
    t = T(length + 0.02)
    y = np.zeros(len(t))
    for h in range(1, 23):
        if h * f > 5200:
            break
        g = np.sin(np.pi * h * 0.17) / h ** 0.72                                        # where the pick strikes the string
        y += g * np.sin(2 * np.pi * h * f * np.sqrt(1 + 0.00009 * h * h) * t) * np.exp(-t * (1.1 + 0.9 * h * (f / 73)))
    y += 0.35 * band(noise(length + 0.02), 1800, 5200)[:len(t)] * np.exp(-t / 0.004) * bite
    return y * np.minimum(1, t / 0.0025) * np.clip((length + 0.014 - t) / 0.014, 0, 1)


def line():
    """(start in eighths, length, midi note, strength) of every stroke."""
    text = "".join(NOTES.split())
    assert len(text) == 8 * BARS
    out = []
    for a, b, kind in SECTIONS:
        for bar in range(a, b):
            notes = [PITCH[c] for c in text[8 * bar:8 * bar + 8]]
            if kind in ("half", "calm"):                                                 # lets the notes ring, strikes when they change and on 1, 4 and 7
                starts = [e for e in range(8) if e in ((0, 3, 6) if kind == "half" else (0, 4)) or (e and notes[e] != notes[e - 1])]
            else:
                starts = list(range(8))
            for e, z in zip(starts, starts[1:] + [8]):
                g = 1.0 if e == 0 else 0.90 if e % 2 == 0 else 0.80
                up = 12 if kind == "finale" and e in (3, 7) and notes[e] < 36 else 0      # jumps up an octave off the beat
                out.append((8 * bar + e, z - e, notes[e] + up, g * (0.85 if kind == "calm" else 1.0)))
    return out


def bass(n, hard):
    deep, string = Track(n), Track(n)
    for e, length, note, g in line():
        f = TUNING * 2 ** ((note - 69) / 12)
        s = length * E * (0.93 if length > 1 else 0.88)
        string.hit(pluck(f, s, 1.0), e * E, g)
        t = T(s + 0.02)
        body = np.sin(2 * np.pi * f * t) + 0.50 * np.sin(4 * np.pi * f * t + 0.3) + 0.16 * np.sin(6 * np.pi * f * t)
        deep.hit(body * np.exp(-t / 0.9) * np.minimum(1, t / 0.006) * np.clip((s + 0.014 - t) / 0.014, 0, 1), e * E, g)
    lo = deep.x / np.sqrt((deep.x ** 2).mean())
    st = string.x / np.sqrt((string.x ** 2).mean())
    lo = np.tanh(0.9 * lo) / 0.9                                                         # dense and even
    clean = curve(st, [(40, -20), (90, 0), (700, 0), (2500, -3), (5000, -14), (9000, -50)], True)
    amp = np.tanh((2.6 if hard else 1.9) * curve(st, [(60, -30), (160, 0), (1200, 2), (3000, 0), (6000, -20)], True))
    amp = curve(amp, [(90, -40), (220, -5), (600, 0), (1300, 2), (2600, 0), (4200, -12), (8000, -50)], True)     # loudspeaker
    amp[:, 1] = np.roll(amp[:, 1], int(0.0007 * SR))
    return 0.105 * curve(lo, [(28, -30), (38, -4), (48, 0), (230, 0), (400, -20), (800, -60)], True) + 0.030 * clean + (0.046 if hard else 0.038) * amp


def main():
    kinds = [(a, b, {"riff": "full", "half": "full", "rise": "build"}.get(k, k)) for a, b, k in SECTIONS]      # loudness of the recording itself
    mix.tune(E, FIRST, BARS, kinds, drums, bassline=bass, prepare=splice, gains=(1.30, 0.92, 0.86))
    mix.main()


if __name__ == "__main__":
    main()
