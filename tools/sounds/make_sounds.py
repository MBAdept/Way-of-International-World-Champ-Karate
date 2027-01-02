"""Sounds of the fight: cuts the takes in art/sounds/raw, layers the hits with
synthesised cracks and gives everything the narrow, saturated tone and the
short echo of an old dubbed martial arts film.

    python3 tools/sounds/make_sounds.py [--sheet=FILE.wav] [--only=rise,master]

Writes assets/sounds/<group>_<n>.ogg and the list data/sound_files.json:
group -> [[file, lead], ...]; lead = seconds from the start of the file to its
loudest moment, for swings that have to peak when the fist arrives. --sheet
also writes all of them one after the other, for listening. --only makes just
these groups and leaves the other files and their entries alone.
The raw takes were generated for this project (see art/sounds/README.md); no
film was sampled and no real person's voice was copied.
"""
import json
import os
import subprocess
import sys

import numpy as np

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RAW, OUT = os.path.join(REPO, "art", "sounds", "raw"), os.path.join(REPO, "assets", "sounds")
SR = 44100
R = np.random.default_rng(71)
_takes = {}


def take(name, a=0.0, b=None):
    if name not in _takes:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(RAW, name + ".ogg"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        _takes[name] = np.frombuffer(raw, np.float32).astype(np.float64)
    x = _takes[name][int(a * SR):None if b is None else int(b * SR)].copy()
    k = min(len(x) // 4, int(0.004 * SR))
    x[:k] *= np.linspace(0, 1, k)
    k = min(len(x) // 3, int(0.03 * SR))
    x[-k:] *= np.linspace(1, 0, k)
    return x


# ------------------------------------------------------------------ tools ----
def T(s):
    return np.arange(int(s * SR)) / SR


def noise(s):
    return R.standard_normal(int(s * SR))


def curve(x, points):
    """Equaliser: points = [(Hz, dB)], straight lines on a log scale."""
    n = 1 << int(np.ceil(np.log2(len(x) + SR // 4)))
    f = np.fft.rfftfreq(n, 1 / SR)
    g = 10 ** (np.interp(np.log2(np.maximum(f, 1)), [np.log2(p[0]) for p in points], [p[1] for p in points]) / 20)
    return np.fft.irfft(np.fft.rfft(x, n) * g, n)[:len(x)]


def band(x, lo, hi):
    return curve(x, [(lo / 4, -60), (lo / 1.4, -10), (lo, 0), (hi, 0), (hi * 1.4, -10), (hi * 4, -60)])


def add(*layers):
    """Sum of (sound, gain, start in s)."""
    n = max(len(x) + int(t * SR) for x, _, t in layers)
    y = np.zeros(n)
    for x, g, t in layers:
        i = int(t * SR)
        y[i:i + len(x)] += x * g
    return y


def norm(x, peak=1.0):
    return x * peak / (np.abs(x).max() + 1e-9)


def pitch(x, k):
    """Faster and higher (k > 1) or slower and lower."""
    return np.interp(np.arange(0, len(x) - 1, k), np.arange(len(x)), x)


def tape(x, drive=1.6):
    return np.tanh(norm(x) * drive) / np.tanh(drive)


def room(x, wet=0.16, size=0.09):
    """Small hard dubbing room: a slap and a short tail."""
    t = T(0.38)
    ir = band(noise(0.38), 400, 4200) * np.exp(-t / size) * np.minimum(1, t / 0.004)
    ir /= np.sqrt((ir ** 2).sum())
    n = len(x) + len(ir)
    m = 1 << int(np.ceil(np.log2(n)))
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n] * wet
    y[:len(x)] += x
    i = int(0.062 * SR)
    y[i:i + len(x)] += x[:n - i] * wet * 0.9
    return y


FILM = [(60, -30), (120, -9), (220, -1), (500, 1), (1200, 2), (3000, 3), (5500, 1), (8000, -7), (12000, -24)]


def finish(x, peak=0.89, quiet=0.004):
    """Cut the silence at both ends, fade, set the level."""
    x = norm(x)
    loud = np.nonzero(np.abs(x) > quiet * 6)[0]
    a = max(0, loud[0] - int(0.001 * SR))
    b = min(len(x), np.nonzero(np.abs(x) > quiet)[0][-1] + 1)
    x = x[a:b].copy()
    k = min(len(x) // 3, int(0.05 * SR))
    x[-k:] *= np.linspace(1, 0, k)
    x[:22] *= np.linspace(0, 1, 22)
    return x * peak


# ------------------------------------------------------------------- hits ----
def crack(k=1.0, tail=0.030):
    """Whip crack: two bursts of noise 9 ms apart."""
    t = T(0.22)
    y = band(noise(0.22), 1500 * k, 7000 * k) * np.exp(-t / 0.0045)
    i = int(0.009 * SR)
    y[i:] += 1.1 * (band(noise(0.22), 1100 * k, 5200 * k) * np.exp(-t / tail))[:-i]
    return norm(y)


def tock(f=430.0, k=0.026):
    """The hard woody knock in the middle of it."""
    t = T(0.18)
    q = f * (1 + 1.3 * np.exp(-t / 0.006))
    return norm(np.sin(2 * np.pi * np.cumsum(q) / SR) * np.exp(-t / k) + 0.4 * np.sin(2 * np.pi * np.cumsum(q * 2.63) / SR) * np.exp(-t / (k * 0.5)))


def thump(f=70.0, k=0.075, fall=80.0):
    t = T(0.34)
    q = f + fall * np.exp(-t / 0.018)
    return norm(np.sin(2 * np.pi * np.cumsum(q) / SR) * np.exp(-t / k))


def punches():
    parts = [("punch_1", 0.010, 0.22), ("punch_2", 0.036, 0.27), ("punch_3", 0.030, 0.26), ("punch_0", 0.371, 0.62), ("punch_0", 0.70, 0.95)]
    for (name, a, b), f, k in zip(parts, (470, 390, 540, 430, 610), (1.0, 0.86, 1.12, 0.94, 1.2)):
        y = add((norm(take(name, a, b)), 0.80, 0.0), (crack(k), 0.85, 0.001), (tock(f), 0.62, 0.002), (thump(92, 0.045), 0.55, 0.0))
        yield finish(tape(room(curve(tape(y, 2.6), FILM), 0.15), 1.5))


def kicks():
    parts = [("kick_1", 0.004, 0.30), ("kick_2", 0.050, 0.36), ("kick_3", 0.205, 0.46), ("kick_0", 0.018, 0.40), ("kick_1", 0.815, 1.0)]
    for (name, a, b), f, k in zip(parts, (300, 250, 340, 275, 230), (0.80, 0.70, 0.90, 0.76, 0.66)):
        y = add((norm(take(name, a, b)), 0.85, 0.0), (crack(k, 0.042), 0.74, 0.001), (tock(f, 0.036), 0.62, 0.002), (thump(58, 0.095, 95), 0.95, 0.0))
        eq = [(35, -20), (60, -2), (110, 0)] + FILM[2:]
        yield finish(tape(room(curve(tape(y, 2.8), eq), 0.17, 0.11), 1.6))


def grazes():
    """Half hits: only the slap, no weight behind it."""
    for (name, a, b), k in zip((("punch_1", 0.010, 0.12), ("punch_3", 0.030, 0.14), ("land_0", 0.045, 0.15), ("punch_2", 0.036, 0.15)), (1.25, 1.05, 1.15, 0.95)):
        y = add((band(norm(take(name, a, b)), 500, 6000), 0.55, 0.0), (crack(k, 0.016), 0.75, 0.0), (tock(620 * k, 0.014), 0.30, 0.001))
        yield finish(room(curve(tape(y, 2.0), FILM), 0.13, 0.06), 0.80)


# ----------------------------------------------------------------- swings ----
def swing(length, low, high, peak=0.62, sharp=2.2):
    """Air: noise whose pitch rises and falls with the speed of the limb."""
    size, hop = 1024, 256
    n = int(length * SR)
    x = np.r_[np.zeros(size), noise(length), np.zeros(size)]
    win = np.hanning(size)
    f = np.fft.rfftfreq(size, 1 / SR)
    y = np.zeros(len(x))
    for i in range(0, len(x) - size, hop):
        u = np.clip((i + size / 2 - size) / n, 0, 1)
        v = (u / peak if u < peak else (1 - u) / (1 - peak)) ** sharp
        c = low * (high / low) ** v
        g = np.exp(-(np.log2(np.maximum(f, 20) / c) / 0.62) ** 2) * v
        y[i:i + size] += np.fft.irfft(np.fft.rfft(x[i:i + size] * win) * g) * win
    return norm(y[size:size + n])


def at_peak(name, a, b, p, length, peak):
    """A take placed so that its peak p lies where the swing has its own."""
    x = norm(band(take(name, a, b), 260, 7000))
    return x, max(0.0, length * peak - (p - a))


def swings():
    parts = [("swish_0", 0.03, 0.22, 0.105), ("swish_3", 0.05, 0.25, 0.150), ("swish_1", 0.78, 0.98, 0.875), ("swish_0", 0.80, 1.0, 0.885)]
    for (name, a, b, p), s, h in zip(parts, (0.17, 0.19, 0.16, 0.18), (2500, 2100, 2900, 2300)):
        x, t = at_peak(name, a, b, p, s, 0.62)
        yield finish(curve(tape(add((swing(s, 420, h), 1.0, 0.0), (x, 0.45, t)), 1.4), FILM), 0.75, 0.01)


def swooshes():
    parts = [("swoosh_0", 0.66, 0.95, 0.79), ("swoosh_2", 0.42, 0.80, 0.69), ("swoosh_3", 0.24, 0.55, 0.375), ("swoosh_1", 0.12, 0.48, 0.34)]
    for (name, a, b, p), s, h in zip(parts, (0.27, 0.31, 0.25, 0.29), (1500, 1250, 1700, 1400)):
        x, t = at_peak(name, a, b, p, s, 0.62)
        yield finish(curve(tape(add((swing(s, 240, h, 0.62, 1.8), 1.0, 0.0), (x, 0.50, t)), 1.5), [(60, -20), (150, -2)] + FILM[2:]), 0.80, 0.01)


def leaps():
    """Jumps and somersaults: a long swoosh with the cloth beating in it."""
    for s, beats in ((0.42, 3), (0.50, 4), (0.46, 3)):
        t = T(s)
        flap = 0.55 + 0.45 * np.maximum(0, np.sin(2 * np.pi * beats * t / s - 0.7)) ** 2
        y = swing(s, 200, 1100, 0.45, 1.3)[:len(t)] * flap[:len(swing(s, 200, 1100))]
        x, d = at_peak("swoosh_2", 0.42, 0.80, 0.69, s, 0.45)
        yield finish(curve(tape(add((y, 1.0, 0.0), (x, 0.35, d)), 1.4), [(60, -20), (150, -2)] + FILM[2:]), 0.72, 0.01)


# ----------------------------------------------------------------- ground ----
GROUND = [(35, -18), (60, 0), (200, 0), (900, 0), (3500, -1), (7000, -8), (12000, -24)]


def falls():
    parts = [("fall_0", 0.664, 1.10), ("fall_1", 1.015, 1.45), ("fall_3", 0.145, 0.52), ("fall_0", 0.664, 1.0)]
    for i, (name, a, b) in enumerate(parts):
        x = take(name, a, b)
        if i == 3:
            x = pitch(x, 0.84)
        slap = band(noise(0.12), 500, 3000) * np.exp(-T(0.12) / 0.016)
        y = add((norm(x), 0.9, 0.0), (thump(46, 0.13, 70), 1.0, 0.0), (norm(slap), 0.30, 0.004), (thump(60, 0.06, 40), 0.34, 0.115 + 0.012 * i))
        yield finish(tape(room(curve(tape(y, 2.0), GROUND), 0.14, 0.10), 1.4))


def lands():
    parts = [("land_0", 0.048, 0.30), ("land_1", 0.478, 0.80), ("land_2", 0.575, 0.85), ("land_3", 0.018, 0.25)]
    for i, (name, a, b) in enumerate(parts):
        y = add((norm(take(name, a, b)), 0.9, 0.0), (thump(62 + 4 * i, 0.07, 60), 0.85, 0.0), (norm(take(name, a, b)), 0.35, 0.021 + 0.004 * i))
        yield finish(tape(curve(tape(y, 1.8), GROUND), 1.2), 0.85)


def steps():
    for i, (name, a) in enumerate((("land_0", 0.048), ("land_3", 0.018), ("land_2", 0.575), ("land_1", 0.478))):
        yield finish(band(pitch(take(name, a, a + 0.12), 1.25 + 0.07 * i), 120, 2600), 0.6, 0.01)


def gongs():
    for name, k in (("gong_0", 1.0), ("gong_1", 0.94)):
        x = pitch(take(name), k)
        x = x * np.minimum(1, np.linspace(1, 0, len(x)) * 2.5) ** 1.5
        yield finish(tape(x, 1.3), 0.85, 0.002)


# --------------------------------------------------------------- new belt ----
def pluck(f, s=1.4, bright=0.55, seed=5):
    """A plucked string (Karplus-Strong), tuned exactly."""
    n = int(s * SR)
    wait = SR / f - 0.5
    k = int(wait)
    part = wait - k
    x = np.random.default_rng(seed).uniform(-1, 1, k + 2)
    for _ in range(int(4 * (1 - bright))):
        x = 0.5 * (x + np.roll(x, 1))
    y = np.zeros(n + k + 2)
    y[:k + 2] = x - x.mean()
    keep = 0.5 ** (1.0 / (f * 0.32))
    for a in range(k + 2, len(y), k - 1):                            # whole periods at a time
        b = min(a + k - 1, len(y))
        i = np.arange(a, b)
        late = (1 - part) * y[i - k] + part * y[i - k - 1]
        later = (1 - part) * y[i - k - 1] + part * y[np.maximum(i - k - 2, 0)]
        y[a:b] = keep * 0.5 * (late + later)
    return norm(y[:n])


def chime(f, s=1.6, k=0.45):
    t = T(s)
    return norm(sum(a * np.sin(2 * np.pi * f * q * t) * np.exp(-t / (k / r)) for q, a, r in ((1, 1, 1), (2.0, 0.35, 1.5), (2.76, 0.45, 1.9), (5.4, 0.25, 3.5))))


def drum(f=62.0, k=0.16, seed=9):
    t = T(0.5)
    skin = band(np.random.default_rng(seed).standard_normal(len(t)), 180, 1600) * np.exp(-t / 0.03)
    return norm(add((thump(f, k, 55), 1.0, 0.0), (norm(skin), 0.22, 0.0), (tock(190, 0.05), 0.25, 0.001)))


def climb(notes, gap, tail, beats, k=1.0):
    """Strings climb up a scale to a chime, a big drum underneath."""
    parts = [(pluck(f, tail, 0.6, 11 + i), 0.90 + 0.08 * i, 0.10 + gap * i) for i, f in enumerate(notes)]
    last = 0.10 + gap * (len(notes) - 1)
    parts += [(chime(notes[-1] * 2, tail), 0.26 * k, last), (chime(notes[-1] * 3, tail, 0.3), 0.11 * k, last + 0.05), (pluck(notes[0], tail, 0.5, 31), 0.9, last)]
    parts += [(drum(f, 0.16 if t < last else 0.26, 9 + i), 0.6 * a, t) for i, (t, f, a) in enumerate(beats)]
    return finish(tape(room(add(*parts), 0.16, 0.12), 1.15), 0.80, 0.003)


def rises():
    notes = [293.66, 329.63, 392.00, 440.00, 587.33]                 # D E G A D
    yield climb(notes, 0.085, 1.5, ((0.0, 66, 0.9), (0.44, 58, 1.0)))


def masters():
    """Black belt: longer, lower, with the gong behind it."""
    notes = [146.83, 196.00, 220.00, 293.66, 329.63, 392.00, 440.00, 587.33]
    y = climb(notes, 0.10, 2.2, ((0.0, 54, 1.0), (0.20, 62, 0.6), (0.40, 54, 0.9), (0.60, 62, 0.7), (0.80, 48, 1.15)), 1.1)
    gong = pitch(take("gong_0"), 0.84)
    gong = gong * np.minimum(1, np.linspace(1, 0, len(gong)) * 2.5) ** 1.5
    yield finish(add((y, 1.0, 0.0), (norm(gong), 0.38, 0.80)), 0.85, 0.003)


def ticks():
    """Writing a name: a small wood block."""
    x = tock(1180.0, 0.011) * 0.8
    x[int(0.10 * SR):] = 0
    yield finish(add((x, 1.0, 0.0), (tock(1770.0, 0.006), 0.25, 0.0)), 0.55, 0.003)


# --------------------------------------------------------- the little bull ----
def hoofs():
    """One hoof on the paving: a dry knock, a little grit, some weight."""
    for f, k in ((330, 1.0), (292, 0.9), (372, 1.1), (312, 0.95)):
        grit = band(noise(0.10), 1400 * k, 5200 * k) * np.exp(-T(0.10) / 0.010)
        y = add((tock(f, 0.017), 0.8, 0.0), (tock(f * 1.9, 0.008), 0.30, 0.001), (norm(grit), 0.32, 0.002), (thump(74 * k, 0.045, 60), 0.85, 0.0))
        yield finish(tape(room(y, 0.12, 0.06), 1.4), 0.8)


def throat(f0, formants, s, breath=0.05, rough=0.0):
    """A voice out of nothing: f0 and the formants run through the given values, (Hz, width, gain) each."""
    t = T(s)
    u = t / s
    run = lambda v: np.interp(u, np.linspace(0, 1, len(v)), v)
    shake = np.convolve(R.standard_normal(len(t)), np.ones(900) / 30.0, "same")
    f = run(f0) * (1 + 0.012 * shake + 0.012 * np.sin(2 * np.pi * 5.2 * t))
    phase = np.cumsum(f) / SR
    source = np.zeros(len(t))
    for h in range(1, 45):
        source += np.sin(2 * np.pi * h * phase) / h ** 1.15 * (h * f < 7000)
    source *= 1 + rough * np.sin(2 * np.pi * phase * 0.5)
    source += breath * R.standard_normal(len(t))
    # the formants wander: short pieces, each with its own curve
    size, hop = 2048, 512
    win = np.hanning(size)
    x = np.r_[np.zeros(size), source, np.zeros(size)]
    y = np.zeros(len(x))
    q = np.fft.rfftfreq(size, 1 / SR)
    for i in range(0, len(x) - size, hop):
        at = min(max((i - size / 2) / len(t), 0), 1)
        g = np.zeros(len(q))
        for freq, wide, gain in formants:
            c, a = (np.interp(at, np.linspace(0, 1, len(v)), v) for v in (freq, gain))
            g += a / np.sqrt(1 + ((q - c) / wide) ** 2)
        y[i:i + size] += np.fft.irfft(np.fft.rfft(x[i:i + size] * win) * g)
    return norm(y[size:size + len(t)])


def blow(s, lo=350, hi=3600, flutter=27.0, depth=0.5):
    """Air through wide nostrils that flap in it."""
    t = T(s)
    y = band(noise(s), lo, hi) + 0.8 * band(noise(s), 130, 420)
    return norm(y * (1 - depth * (0.5 + 0.5 * np.sin(2 * np.pi * flutter * t + 2 * np.sin(9 * t)))) * np.minimum(1, t / 0.03) * np.minimum(1, (s - t) / (0.55 * s)) ** 1.5)


def snorts():
    for s, k in ((0.42, 1.0), (0.34, 1.15), (0.50, 0.88)):
        y = add((blow(s, 380 * k, 3800 * k, 25 * k), 1.0, 0.0), (blow(s * 0.5, 300 * k, 2600 * k, 31), 0.45, s * 0.72))
        yield finish(tape(room(y, 0.12), 1.6), 0.8)


def huffs():
    """He is offended: hm-HMPH, through the nose and with a closed mouth."""
    for k in (1.0, 1.1):
        nose = [([260, 300], 90, [1, 1]), ([880, 1020], 130, [0.25, 0.35]), ([2100, 2300], 260, [0.05, 0.08])]
        t = T(0.55)
        m = throat([150 * k, 172 * k, 236 * k, 205 * k, 150 * k], nose, 0.55, 0.03, 0.15) * np.interp(t, [0, 0.03, 0.13, 0.19, 0.24, 0.42, 0.55], [0, 0.55, 0.5, 0.12, 1, 0.8, 0])
        yield finish(tape(room(add((m, 1.0, 0.0), (blow(0.40, 420, 4200, 24), 0.62, 0.44)), 0.14), 1.5), 0.85)


def moans():
    """Knocked out: a long muuuh that slides down and comes apart."""
    for k in (1.0, 0.92):
        s = 1.25
        t = T(s)
        mouth = [([260, 430, 400, 300], 85, [1, 1, 1, 1]), ([700, 860, 760, 620], 120, [0.3, 0.8, 0.6, 0.3]), ([2200, 2500, 2400, 2100], 260, [0.05, 0.16, 0.12, 0.04])]
        y = throat([205 * k, 262 * k, 240 * k, 170 * k, 108 * k], mouth, s, 0.05, 0.25)
        wobble = 1 - 0.45 * np.clip((t - 0.55) / 0.5, 0, 1) * (0.5 + 0.5 * np.sin(2 * np.pi * 8.5 * t))
        y = y * wobble * np.interp(t, [0, 0.06, 0.2, 0.8, s], [0, 0.6, 1, 0.7, 0])
        yield finish(tape(room(y, 0.16, 0.12), 1.6), 0.85)


def skids():
    """He brakes on the paving: horn scrapes over stone, and the hooves chatter."""
    for k in (1.0, 1.12):
        s = 0.62
        t = T(s)
        rasp = band(noise(s), 700 * k, 2600 * k) + 0.7 * band(noise(s), 2600 * k, 6800 * k) * (1 - t / s)
        rasp = norm(rasp * (0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, s], [58, 24])) / SR))) * np.interp(t, [0, 0.02, 0.30, 0.52, s], [0, 1, 0.75, 0.2, 0])
        y = [(rasp, 0.75, 0.0)]
        for i, at in enumerate((0.0, 0.055, 0.13, 0.235, 0.39)):
            y.append((add((tock(300 * k + 23 * i, 0.016), 0.8, 0.0), (thump(76, 0.04, 60), 0.6, 0.0)), 0.75 - 0.08 * i, at))
        yield finish(tape(room(add(*y), 0.14, 0.07), 1.5), 0.82)


def moos(ask):
    """Friendly, with a closed mouth that opens late: mmm-uh? or mmmuuuh."""
    for k in ((1.0,) if ask else (1.0, 1.09)):
        s = 0.62 if ask else 1.05
        t = T(s)
        mouth = [([250, 270, 380, 360], 80, [1, 1, 1, 1]), ([760, 720, 820, 760], 110, [0.10, 0.16, 0.50, 0.30]), ([2100, 2200, 2400, 2200], 240, [0.02, 0.03, 0.09, 0.05])]
        y = throat([168, 176, 212, 268] if ask else [178 * k, 214 * k, 226 * k, 204 * k, 176 * k], mouth, s, 0.03, 0.10)
        y = y * (np.interp(t, [0, 0.07, 0.35, 0.50, s], [0, 0.6, 1, 0.8, 0]) if ask else np.interp(t, [0, 0.10, 0.40, 0.75, s], [0, 0.55, 1, 0.75, 0]))
        yield finish(tape(room(y, 0.16, 0.11), 1.3), 0.78)


def pops():
    """A heart comes up like a soap bubble: plop."""
    for f in (420, 500, 590, 690):
        s = 0.16
        t = T(s)
        glide = f * (0.72 + 1.15 * (1 - np.exp(-t / 0.022)))
        y = np.sin(2 * np.pi * np.cumsum(glide) / SR) * np.minimum(1, t / 0.002) * np.exp(-t / 0.026)
        air = norm(band(noise(s), 2500, 8000)) * np.exp(-t / 0.004)
        yield finish(room(add((y, 1.0, 0.0), (air, 0.10, 0.0)), 0.10, 0.05), 0.7, 0.003)


# ----------------------------------------------------------------- voices ----
VOICE = [(70, -36), (160, -14), (280, -2), (700, 0), (1500, 2), (3200, 3), (5200, 0), (7500, -9), (12000, -28)]


def even(x, amount=0.5):
    """Evens out loud and soft parts of a shout."""
    k = SR // 200
    n = len(x) // k
    e = np.sqrt((x[:n * k].reshape(n, k) ** 2).mean(1)) + 1e-4
    e = np.convolve(np.pad(e, 3, mode="edge"), np.ones(7) / 7, "valid")
    g = (e / e.max()) ** -amount
    g = np.minimum(g, 3.0)
    return x * np.interp(np.arange(len(x)), (np.arange(n) + 0.5) * k, g)


# All cries last only this part of the full take: a short bark instead of a
# drawn-out shout. 1.0 = the whole cry.
SHORTEN = 0.25


def loudest(x, part):
    """The strongest stretch of a cry, begun where it swells up, with a soft end."""
    n = int(len(x) * part)
    if n >= len(x):
        return x
    k = SR // 200                                                    # steps of 5 ms
    m = len(x) // k
    e = np.sqrt((x[:m * k].reshape(m, k) ** 2).mean(1))
    w = n // k
    score = [(e[s:s + w] ** 2).mean() ** 0.5 * (1.0 - 0.5 * e[s] / e.max()) for s in range(m - w + 1)]
    a = int(np.argmax(score)) * k
    y = x[a:a + n].copy()
    y[:int(0.006 * SR)] *= np.linspace(0, 1, int(0.006 * SR))
    f = int(0.40 * n)
    y[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 1.5
    return y * np.abs(x).max() / np.abs(y).max()


def voice(name, cuts, longest=9.0, k=1.0, wet=0.15):
    for a, b in cuts:
        x = take(name, max(0, a - 0.01), b + 0.02)
        if len(x) > longest * SR:                                    # long cries die away earlier
            x = x[:int(longest * SR)]
            m = int(0.45 * longest * SR)
            x[-m:] *= np.linspace(1, 0, m) ** 1.4
        if k != 1.0:
            x = pitch(x, k)
        x = curve(tape(even(norm(x)), 1.7), VOICE)
        yield loudest(finish(tape(room(x, wet, 0.10), 1.25), 0.82), SHORTEN)


KIAI = {
    # short, for punches and kicks on the ground
    "hero_short": [("kiai_high_1", (0.05, 0.62)), ("kiai_high_1", (11.52, 12.16)), ("kiai_high_1", (18.57, 18.95)), ("kiai_high_1", (20.09, 20.68)),
                   ("kiai_high_2", (2.22, 2.61)), ("kiai_high_2", (10.38, 10.83)), ("kiai_high_2", (15.20, 15.58)), ("kiai_high_2", (18.58, 18.96)),
                   ("kiai_high_1", (9.79, 10.46))],
    # drawn out, for the flying techniques and after a full point
    "hero_long": [("kiai_high_1", (3.93, 5.10)), ("kiai_high_1", (16.36, 17.24)), ("kiai_high_2", (3.69, 4.72)), ("kiai_high_2", (5.79, 7.10)),
                  ("kiai_high_2", (16.53, 17.72)), ("kiai_high_1", (23.54, 25.15))],
    "deep_short": [("kiai_deep", c) for c in ((0.05, 0.31), (2.65, 3.29), (6.00, 6.58), (9.07, 9.64), (12.88, 13.31), (15.64, 16.24))],
    "deep_long": [("kiai_deep", c) for c in ((18.71, 19.71), (22.09, 22.84), (28.39, 29.58))],
    "woman_short": [("kiai_woman", c) for c in ((0.06, 0.66), (2.29, 2.83), (4.32, 4.55), (8.08, 8.37), (9.83, 10.11), (14.16, 14.42), (15.93, 16.25))],
    "woman_long": [("kiai_woman", c) for c in ((11.37, 12.46), (17.79, 19.14), (6.06, 6.63))],
    "low_woman_short": [("kiai_woman_low", c) for c in ((0.08, 0.32), (1.44, 1.63), (2.72, 2.93), (3.80, 4.07), (5.12, 5.41), (11.19, 11.53))],
    "low_woman_long": [("kiai_woman_low", c) for c in ((7.93, 8.61), (9.57, 10.31), (12.54, 13.16))],
}
PAIN = {
    "man_hurt": ("pain_man", [(0.04, 0.40), (2.23, 2.47), (3.87, 4.17), (5.81, 6.20), (7.55, 7.89), (9.37, 9.82)], 9.0),
    "man_down": ("pain_man", [(11.29, 13.19), (14.53, 17.41), (18.90, 21.29), (22.76, 25.24)], 1.35),
    "old_hurt": ("pain_old", [(1.93, 2.37), (3.50, 3.94), (5.17, 5.62), (6.75, 7.15), (8.32, 8.93)], 9.0),
    "old_down": ("pain_old", [(10.56, 13.04), (14.22, 16.64), (17.79, 19.80)], 1.45),
    "woman_hurt": ("pain_woman", [(0.08, 0.55), (2.20, 2.57), (3.94, 4.40), (5.63, 6.15), (7.44, 8.07), (9.28, 9.78)], 9.0),
    "woman_down": ("pain_woman", [(11.05, 13.73), (14.91, 17.26), (18.64, 20.89), (22.17, 25.72)], 1.35),
}


def groups():
    yield from (("punch", punches()), ("kick", kicks()), ("graze", grazes()), ("swing", swings()), ("swoosh", swooshes()), ("leap", leaps()),
                ("fall", falls()), ("land", lands()), ("step", steps()), ("gong", gongs()))
    for g, cuts in KIAI.items():
        yield g, (x for name, cut in cuts for x in voice(name, [cut], 1.3))
    for g, (name, cuts, longest) in PAIN.items():
        yield g, voice(name, cuts, longest)
    yield from (("rise", rises()), ("master", masters()), ("tick", ticks()))
    yield from (("hoof", hoofs()), ("snort", snorts()), ("huff", huffs()), ("moan", moans()))
    yield from (("skid", skids()), ("moo_ask", moos(True)), ("moo", moos(False)), ("pop", pops()))


def main():
    os.makedirs(OUT, exist_ok=True)
    listing, sheet, jobs = {}, [], []
    path = os.path.join(REPO, "data", "sound_files.json")
    only = [g for arg in sys.argv[1:] if arg.startswith("--only=") for g in arg[7:].split(",")]
    if only:
        with open(path) as f:
            listing = json.load(f)
    for g, sounds in groups():
        if only and g not in only:
            continue
        listing[g] = []
        for i, x in enumerate(sounds, 1):
            name = "%s_%d.ogg" % (g, i)
            e = np.convolve(np.abs(x), np.ones(220) / 220, "same")
            listing[g].append([name, round(float(e.argmax()) / SR, 3)])
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map_metadata", "-1",
                                  "-c:a", "libvorbis", "-q:a", "5", os.path.join(OUT, name)], stdin=subprocess.PIPE)
            p.stdin.write(x.astype(np.float32).tobytes())
            p.stdin.close()
            jobs.append(p)
            sheet += [x, np.zeros(int(0.35 * SR))]
            print("%-18s %.2f s  peak at %.3f  loudness %.1f dB" % (name, len(x) / SR, listing[g][-1][1], 20 * np.log10(np.sqrt((x ** 2).mean()))))
        sheet.append(np.zeros(int(0.8 * SR)))
    assert not any(p.wait() for p in jobs)
    with open(path, "w") as f:
        f.write("{\n" + ",\n".join('  "%s": %s' % (g, json.dumps(v)) for g, v in listing.items()) + "\n}\n")
    for arg in sys.argv[1:]:
        if arg.startswith("--sheet="):
            x = np.concatenate(sheet).astype(np.float32).tobytes()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", arg[8:]], input=x, check=True)


if __name__ == "__main__":
    main()
