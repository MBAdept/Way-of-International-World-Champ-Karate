"""More punch for the Spain track: own drums on the beat grid of the recording,
tighter bass, more top end, louder. Everything is synthesised here, no samples.

    python3 -I tools/music/flamenco_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 148 bpm, 4/4,
accents 3-3-2. Without --full the result is a seamless loop of 88 bars.
"""
import sys
import wave

import numpy as np

SR = 44100
E = 60 / 296                    # an eighth
BAR = 8 * E
FIRST = 0.0324 + E + 0.011      # first downbeat in the recording
BARS = 88
R = np.random.default_rng(12)


def load(path):
    w = wave.open(path)
    assert w.getframerate() == SR and w.getnchannels() == 2
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768


def save(path, x):
    d = (np.random.default_rng(1).random(x.shape) - 0.5) / 32768
    w = wave.open(path, "wb")
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(((x + d).clip(-1, 1) * 32767).astype("<i2").tobytes())


def quick(n):
    """Next length made of 2, 3 and 5: fast to transform."""
    best = 1 << int(np.ceil(np.log2(n)))
    for a in (1, 3, 9, 27, 81, 5, 15, 45, 25, 75):
        best = min(best, a << max(0, int(np.ceil(np.log2(n / a)))))
    return best


def curve(x, points, circular=False):
    """Equaliser: points = [(Hz, dB)], straight lines on a log scale."""
    if circular:                    # wrap the ends, so that a fast FFT length can be used
        k = SR // 2
        return curve(np.concatenate([x[-k:], x, x[:k]]), points)[k:-k]
    n = quick(len(x) + SR // 2)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = 10 ** (np.interp(np.log2(np.maximum(f, 1)), [np.log2(p[0]) for p in points], [p[1] for p in points]) / 20)
    return np.fft.irfft(np.fft.rfft(x, n, axis=0) * (g[:, None] if x.ndim == 2 else g), n, axis=0)[:len(x)]


def band(x, lo, hi, soft=0.35):
    f = lambda a: max(a, 5)
    return curve(x, [(f(lo * 2 ** (-soft * 6)), -72), (f(lo * 2 ** -soft), -14), (f(lo), -1), (f(lo) * 1.15, 0),
                     (hi / 1.15, 0), (hi, -1), (hi * 2 ** soft, -14), (hi * 2 ** (soft * 6), -72)])


def follow(x, attack, release):
    """Envelope in 1 ms steps, back at full rate."""
    k = SR // 1000
    n = len(x) // k
    p = np.abs(x[:n * k]).reshape(n, k, -1).max((1, 2))
    a, r = np.exp(-1 / attack), np.exp(-1 / release)
    y, out = 0.0, np.empty(n)
    for i, v in enumerate(p):
        y = v + (y - v) * (a if v > y else r)
        out[i] = y
    return np.interp(np.arange(len(x)), (np.arange(n) + 0.5) * k, out)


def compress(x, threshold, ratio, attack, release, makeup=0.0):
    e = 20 * np.log10(follow(x, attack, release) + 1e-6)
    g = -np.maximum(0, e - threshold) * (1 - 1 / ratio) + makeup
    return x * 10 ** (g / 20)[:, None]


# --- instruments (mono, start at the attack) --------------------------------
def T(s):
    return np.arange(int(s * SR)) / SR


def noise(s):
    return R.standard_normal(int(s * SR))


def kick(hard=False):
    t = T(0.42)
    f = 56 + 118 * np.exp(-t / 0.026) + 260 * np.exp(-t / 0.004)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.095)
    y = np.tanh(y * (3.4 if hard else 2.2)) / np.tanh(3.4 if hard else 2.2)
    y += 0.9 * band(noise(0.42), 1500, 6500) * np.exp(-t / 0.005)
    return y * np.minimum(1, (0.42 - t) / 0.03)


def cajon_bass():
    t = T(0.3)
    f = 74 + 46 * np.exp(-t / 0.018)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.075)
    y += 0.32 * np.sin(2 * np.pi * 212 * t) * np.exp(-t / 0.030)
    return y + 0.55 * band(noise(0.3), 180, 900) * np.exp(-t / 0.018)


def cajon_slap(k=1.0):
    t = T(0.26)
    y = 1.1 * band(noise(0.26), 1700, 8000) * np.exp(-t / 0.022)
    y += 0.45 * band(noise(0.26), 3500, 13000) * (np.exp(-t / 0.075) * (t > 0.004))       # snares
    y += 0.5 * np.sin(2 * np.pi * (330 * t + 1.5 * np.exp(-t / 0.01))) * np.exp(-t / 0.026)
    return y * k


def clap(bright=True):
    """One pair of hands."""
    t = T(0.16)
    lo = R.uniform(1150, 1900) if bright else R.uniform(620, 950)
    y = band(noise(0.16), lo, lo * (3.4 if bright else 2.1)) * np.exp(-t / (0.011 if bright else 0.017))
    for d in (0.0045, 0.0085):
        i = int(d * SR)
        y[i:] += 0.5 * band(noise(0.16), lo, lo * 3)[:len(y) - i] * np.exp(-t[:len(y) - i] / 0.009)
    return y


def heel():
    t = T(0.12)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((168, 0.8, 0.026), (415, 0.6, 0.016), (930, 0.4, 0.010), (2100, 0.25, 0.005)))
    return y + 0.8 * band(noise(0.12), 2200, 9000) * np.exp(-t / 0.0035)


def shaker(k=1.0):
    t = T(0.09)
    return band(noise(0.09), 7500, 17000) * np.minimum(1, t / 0.008) * np.exp(-t / 0.020) * k


def boom():
    """Big drum for the start of a section."""
    t = T(1.5)
    f = 41 + 42 * np.exp(-t / 0.05)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.42)
    y = np.tanh(1.8 * y) + 0.5 * band(noise(1.5), 90, 700) * np.exp(-t / 0.10)
    return y + 0.55 * band(noise(1.5), 4500, 16000) * np.exp(-t / 0.42) * np.minimum(1, t / 0.002)


def reverse():
    """Swell into a section, one bar long."""
    t = T(BAR)
    return band(noise(BAR), 2500, 14000)[:len(t)] * (t / BAR) ** 3.2


# --- drums --------------------------------------------------------------------
class Track:
    """Hits written into a ring, so that tails run over the loop point."""
    def __init__(self, n):
        self.x = np.zeros((n, 2))

    def hit(self, y, t, gain=1.0, pan=0.0):
        i = (int(round(t * SR)) + np.arange(len(y))) % len(self.x)
        a = (pan + 1) * np.pi / 4
        self.x[i, 0] += y * gain * np.cos(a) * 1.414
        self.x[i, 1] += y * gain * np.sin(a) * 1.414


# bars (from 0) where the recording changes: intro, theme, quiet, theme, quiet, finale
SECTIONS = [(0, 8, "build"), (8, 16, "full"), (16, 24, "calm"), (24, 48, "full"), (48, 64, "calm"), (64, 88, "finale")]


def drums(n, hard):
    low, mid, room = Track(n), Track(n), Track(n)
    K, CB = kick(hard), cajon_bass()
    hands = [(clap(True), R.uniform(-0.75, 0.75)) for _ in range(9)]
    soft = [(clap(False), R.uniform(-0.6, 0.6)) for _ in range(6)]
    heels = [heel() for _ in range(5)]

    def palmas(t, g, who, people=3):
        for _ in range(people):
            y, p = who[R.integers(len(who))]
            d = max(-0.004, R.normal(0.003, 0.005))
            mid.hit(y, t + d, g * R.uniform(0.75, 1.1), p)
            room.hit(y, t + d, g * 0.8, p * 0.7)

    def slap(t, g):
        y = cajon_slap()
        mid.hit(y, t, g, 0.08)
        room.hit(y, t, g * 0.7)

    for a, b, kind in SECTIONS:
        low.hit(boom(), a * BAR, 0.95 if kind != "calm" else 0.6)
        room.hit(boom(), a * BAR, 0.5)
        if a:
            mid.hit(reverse(), (a - 1) * BAR, 0.16)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            strong = kind in ("full", "finale") or (kind == "build" and k >= 4)
            at = lambda e: t0 + e * E
            # low end: the 3-3-2 of the guitar, driven by the kick
            if strong:
                for e, g in ((0, 1.0), (3, 0.82), (6, 0.88)) + (((4, 0.62),) if kind == "finale" or hard else ()):
                    low.hit(K, at(e), g)
                low.hit(CB, at(0), 0.45); low.hit(CB, at(3), 0.4)
            else:
                low.hit(K, at(0), 0.72 if kind == "calm" else 0.55 + 0.08 * k)
                low.hit(CB, at(3), 0.7); low.hit(CB, at(6), 0.62)
            # cajon: back beat and ghost notes
            slap(at(2), 0.42 if strong else 0.2)
            slap(at(4), 0.95 if strong else 0.55)
            slap(at(7), 0.5 if strong else 0.3)
            if strong:
                for e in (1.5, 5.5):
                    slap(at(e), 0.16)
            # palmas: accents on 3-3-2, muffled ones in between
            if kind != "calm" or k >= 4:
                for e in (0, 3, 6):
                    palmas(at(e), 0.40 if strong else 0.26, hands, 4 if strong else 2)
            for e in (1, 2, 4, 5, 7):
                palmas(at(e), 0.20, soft, 2)
            # top
            for s in range(16):
                mid.hit(shaker(), at(s / 2), (0.20 if s % 2 == 0 else 0.12) * (1 if strong else 0.6), 0.45 if s % 4 < 2 else 0.3)
            # heels: roll into every fourth bar, long one into the next section
            if k % 4 == 3 or last:
                for s in range(0 if last else 8, 16):
                    g = (0.30 + 0.035 * s) * (1.15 if s % 4 == 0 else 1.0)
                    y = heels[R.integers(5)]
                    mid.hit(y, at(s / 2), g * 0.95, 0.35 if s % 2 else -0.35)
                    room.hit(y, at(s / 2), g * 0.5, 0.2 if s % 2 else -0.2)
    # stone square: short diffuse echo
    t = T(1.1)
    ir = np.stack([band(R.standard_normal(len(t)), 350, 7500) * np.exp(-t / 0.20) * np.minimum(1, t / 0.006) for _ in range(2)], 1)
    ir /= np.sqrt((ir ** 2).sum(0))
    m = quick(n + len(ir))
    wet = np.fft.irfft(np.fft.rfft(room.x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)
    wet[:len(ir)] += wet[n:n + len(ir)]
    wet = wet[:n]
    return low.x, mid.x, wet


def level(n):
    """Loudness of the recording by section: quiet parts 3 dB down."""
    g = np.concatenate([np.full((b - a) * 8, 0.71 if k == "calm" else 0.89 if k == "build" else 1.0) for a, b, k in SECTIONS])
    g = np.convolve(np.r_[g[-1], g, g[0]], [0.25, 0.5, 0.25], "valid")
    return np.interp(np.arange(n), (np.arange(len(g)) + 0.5) * E * SR, g)[:, None]


def limit(x, ceiling=0.77):
    """Look-ahead limiter in 1 ms steps."""
    k = SR // 1000
    n = -(-len(x) // k)
    p = np.zeros(n)
    m = np.abs(np.pad(x, ((0, n * k - len(x)), (0, 0)))).reshape(n, k, 2).max((1, 2))
    g = np.minimum(1, ceiling / np.maximum(m, 1e-9))
    g = np.min([np.roll(g, s) for s in range(-3, 4)], 0)
    y = 1.0
    for i in range(n):
        y = min(g[i], y + (1 - y) * 0.012)
        p[i] = y
    p = np.convolve(np.r_[p[-2:], p, p[:2]], np.ones(5) / 5, "valid")
    return np.clip(x * np.interp(np.arange(len(x)), (np.arange(n) + 0.5) * k, np.minimum(p, g))[:, None], -ceiling, ceiling)


def db(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)


def main():
    src, out = sys.argv[1:3]
    hard = "--hard" in sys.argv
    x = load(src)
    n = int(round(BARS * BAR * SR))
    s = int(round(FIRST * SR))
    fade = int(0.030 * SR)
    seg = x[s:s + n].copy()                       # loop: the end glides into what comes before the start
    w = np.linspace(0, 1, fade)[:, None]
    pre = x[max(0, s - fade):s]
    seg[-len(pre):] = seg[-len(pre):] * np.sqrt(1 - w[-len(pre):]) + pre * np.sqrt(w[-len(pre):])
    seg /= 10 ** (db(seg) / 20)                   # to 0 dB RMS, levels below are relative

    # recording: take the hum out of the bass, keep the body, add bite and air
    body = curve(seg, [(30, -30), (55, -14), (90, -7), (140, -4), (220, -2.5), (400, -1.5), (900, 0), (2200, 3.0), (5000, 6.0), (10000, 8.0), (16000, 6)], True)
    hi = band(body, 3500, 9000)
    air = curve(np.tanh(hi * 2.5) ** 3 + np.abs(hi) * 0.7, [(7000, -60), (10000, -6), (12000, 0), (18000, -3)], True)
    body = body + 0.9 * air
    body = compress(body * 0.11, -22, 2.6, 8, 90, 4.0) / 0.11
    bass = curve(seg, [(25, -40), (48, -3), (62, 0), (125, 0), (170, -10), (300, -50)], True)
    bass = np.tanh(bass.mean(1, keepdims=True) * (2.2 if hard else 1.5)) * np.ones((1, 2))
    bass = curve(bass, [(30, -30), (50, 0), (180, 0), (700, -9), (2500, -30)], True)

    low, mid, wet = drums(n, hard)
    duck = follow(low, 2, 95)                      # the kick pushes the rest aside: this is what makes it pump
    duck = 1 - (0.62 if hard else 0.5) * np.clip(duck / np.percentile(duck, 99), 0, 1)
    duck = duck[:, None]
    music = (body * 0.150 * (0.45 + 0.55 * duck) + bass * 0.075 * duck ** 1.6) * level(n)
    beat = low * (0.43 if hard else 0.36) + mid * (0.30 if hard else 0.245) + wet * 0.10
    mix = music + beat
    squash = np.tanh(compress(mix, -24, 6, 2, 60, 9.0) * 1.4)   # parallel: dense layer under the open one
    mix = mix + (0.30 if hard else 0.16) * squash
    mix = curve(mix, [(24, -30), (36, -7), (50, -1.5), (100, 0.5), (260, -0.5), (450, -0.5), (1500, 0), (6000, 1.0), (12000, 2.0), (17000, 1)], True)
    mix = compress(mix, -13, 2.0, 12, 110, 0)
    drive = 1.75 if hard else 1.35
    mix = np.tanh(mix * drive) / np.tanh(drive)
    mix = limit(mix * (1.25 if hard else 1.12))
    print("music %.1f dB, drums %.1f dB, mix %.1f dB RMS, peak %.2f" % (db(music), db(beat), db(mix), np.abs(mix).max()))
    if "--full" in sys.argv:                       # for listening: twice round the loop point is not needed, fade out
        mix = mix.copy()
        k = int(2.5 * SR)
        mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    save(out, mix)


if __name__ == "__main__":
    main()
