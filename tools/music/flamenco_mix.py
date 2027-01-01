"""More punch for the Spain track: the drums of the recording are taken out of
the mix, sharpened and brought to the front, own drums play along with them on
the same grid; tighter bass, more top end, louder. The added sounds are all
synthesised here, no samples.

    python3 -I tools/music/flamenco_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 160 bpm, 4/4,
with a kick on every beat; the harmony changes between A and E every two bars.
Without --full the result is a seamless loop of 88 bars.
"""
import sys
import wave

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

SR = 44100
E = 60 / 320                    # an eighth
BAR = 8 * E
FIRST = 0.0245 + 2 * E          # first downbeat in the recording
BARS = 88
R = np.random.default_rng(12)


def tune(eighth, first, bars, sections, own_drums, recolour=None, beats=None, bassline=None, prepare=None, gains=(1, 1, 1)):
    """Set the script to another song (see mazurka_mix.py). own_drums may return
    a fourth track: a lead drum for which the music makes room. recolour changes
    the sound of the recorded drums (see huayno_mix.py). beats is for songs that
    speed up and slow down: the time of every eighth from the first downbeat on
    (see salegy_mix.py); the own drums then follow the recording. bassline
    plays an own bass, which then takes over from most of the recorded one;
    prepare repairs the recording before anything else, gains weigh recording,
    drums and the finished song (see sydney_mix.py)."""
    global E, BAR, FIRST, BARS, SECTIONS, drums, colour, BEATS, own_bass, repair, GAINS
    own_bass, repair, GAINS = bassline, prepare or repair, gains
    E, BAR, FIRST, BARS, SECTIONS, drums = eighth, 8 * eighth, first, bars, sections, own_drums
    colour = recolour or colour
    BEATS = None if beats is None else np.asarray(beats)[:8 * bars + 1] - beats[0]


BEATS = None
own_bass = None
GAINS = (1, 1, 1)


def repair(x):
    return x


def when(t):
    """Seconds on the even grid -> seconds in the recording, both from the first downbeat."""
    if BEATS is None:
        return t
    turn, rest = np.divmod(t, BARS * BAR)
    return turn * BEATS[-1] + np.interp(rest / E, np.arange(len(BEATS)), BEATS)


def colour(own):
    return own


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
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.068)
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
        i = (int(round(when(t) * SR)) + np.arange(len(y))) % len(self.x)
        a = (pan + 1) * np.pi / 4
        self.x[i, 0] += y * gain * np.cos(a) * 1.414
        self.x[i, 1] += y * gain * np.sin(a) * 1.414


# bars (from 0) where the recording changes: intro, theme, more, break, back in
SECTIONS = [(0, 4, "build"), (4, 28, "full"), (28, 52, "full"), (52, 60, "finale"), (60, 66, "calm"), (66, 68, "build"), (68, 88, "finale")]


def split(x, size=2048, hop=512, width=17):
    """The drums of a recording: what is short in time and wide in frequency
    (median filters along both axes of the spectrogram)."""
    win = np.hanning(size + 1)[:size].astype(np.float32)
    p = np.pad(x, ((size, size), (0, 0))).astype(np.float32)
    n = (len(p) - size) // hop + 1
    F = np.stack([np.fft.rfft(p[np.arange(n)[:, None] * hop + np.arange(size), c] * win, axis=1).astype(np.complex64) for c in (0, 1)], -1)
    A = np.sqrt((np.abs(F) ** 2).sum(-1))[:, :600]          # up to 12.9 kHz, there is nothing above
    tone, hit = np.empty_like(A), np.empty_like(A)
    k = width // 2
    along, across = np.pad(A, ((k, k), (0, 0)), mode="edge"), np.pad(A, ((0, 0), (k, k)), mode="edge")
    for a in range(0, n, 1000):
        tone[a:a + 1000] = np.median(sliding_window_view(along[a:a + 1000 + 2 * k], width, axis=0), axis=-1)
        hit[a:a + 1000] = np.median(sliding_window_view(across[a:a + 1000], width, axis=1), axis=-1)
    M = np.ones((n, F.shape[1]), np.float32)
    M[:, :600] = hit ** 2 / (hit ** 2 + tone ** 2 + 1e-12)
    out = np.zeros((n * hop + size, 2))
    for c in (0, 1):
        y = np.fft.irfft(F[..., c] * M, size, axis=1) * win
        for j in range(size // hop):
            part = y[j::size // hop].reshape(-1)
            out[j * hop:j * hop + len(part), c] += part
    return out[size:size + len(x)] / (size / hop * 0.375)


def sharpen(x, amount):
    """Lifts the attacks and shortens what rings after them."""
    fast, slow = follow(x, 0.5, 25), follow(x, 25, 60)
    g = (fast / (slow + 1e-4)).clip(0.25, 2.6) ** amount
    return x * g[:, None]


def played(hits):
    """How hard the recorded drums hit on every sixteenth: 0..1, for the high
    and the low drums."""
    out = []
    n = BARS * 16
    for lo, hi in ((5000, 11500), (35, 130)):
        e = (band(hits, lo, hi) ** 2).sum(1)
        c = np.r_[0, np.cumsum(e)]
        at = lambda ms: (((when(np.arange(n) * E / 2) + ms / 1000) * SR).astype(int)).clip(0, len(e))
        v = np.sqrt((c[at(45)] - c[at(-3)]).clip(0))
        out.append((v / np.percentile(v, 92)).clip(0, 1))
    return out


def drums(n, hard, tops, lows):
    """Own drums along with the recorded ones: kick on every beat, slap and
    claps on two and four, shaker where the recording has its cymbals."""
    low, mid, room = Track(n), Track(n), Track(n)
    K, CB = kick(hard), cajon_bass()
    hands = [(clap(True), R.uniform(-0.75, 0.75)) for _ in range(9)]
    soft = [(clap(False), R.uniform(-0.6, 0.6)) for _ in range(6)]
    heels = [heel() for _ in range(5)]
    shakes = [shaker() for _ in range(6)]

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
        if kind != "build" or a == 0:
            low.hit(boom(), a * BAR, 0.9 if kind != "calm" else 0.6)
            room.hit(boom(), a * BAR, 0.5)
        if a and kind != "calm":
            mid.hit(reverse(), (a - 1) * BAR, 0.16)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            strong = kind in ("full", "finale")
            grow = (k + 1) / (b - a) if kind == "build" else 1.0
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            # kick: every beat like the recording, its extra strokes as well
            for e, g in ((0, 1.0), (2, 0.84), (4, 0.94), (6, 0.84)):
                if kind == "calm":
                    if e in (0, 4):
                        low.hit(K, at(e), 0.52)
                    continue
                low.hit(K, at(e), g * (0.85 + 0.15 * bot[2 * e]) * (0.55 + 0.45 * grow))
            for e in (1, 3, 5, 7):
                if strong and bot[2 * e] > 0.45:
                    low.hit(K, at(e), 0.28)
                elif e in (3, 7):
                    low.hit(CB, at(e), 0.20 if strong else 0.42)
            # two and four
            for e in (2, 6):
                slap(at(e), 0.95 if strong else 0.45 + 0.25 * grow * (kind == "build"))
                if strong or kind == "build":
                    palmas(at(e), 0.36 * grow, hands, 4)
            # ghost notes and the 3-3-2 of the guitar
            for e, g in ((3, 0.24), (7, 0.18)):
                if strong:
                    slap(at(e), g)
            if kind == "finale" or (strong and k % 8 >= 4):
                for e in (0, 3):
                    palmas(at(e), 0.27, hands, 3)
            for e in (1, 3, 5, 7):
                palmas(at(e), 0.09, soft, 2)
            # shaker
            for s in range(16):
                g = 0.02 + 0.17 * top[s] + (0.06 if s % 4 == 2 else 0)
                mid.hit(shakes[R.integers(6)], at(s / 2), g * (1 if strong else 0.7), 0.45 if s % 4 < 2 else -0.35)
            # heels: roll into every fourth bar, long one into the next section
            if k % 4 == 3 or last:
                for s in range(0 if last and kind != "calm" else 8, 16):
                    g = (0.30 + 0.035 * s) * (1.15 if s % 4 == 0 else 1.0)
                    y = heels[R.integers(5)]
                    mid.hit(y, at(s / 2), g * 0.95, 0.35 if s % 2 else -0.35)
                    room.hit(y, at(s / 2), g * 0.5, 0.2 if s % 2 else -0.2)
    return low.x, mid.x, square(room.x)


def square(x):
    """Stone square: short diffuse echo, running over the loop point."""
    n = len(x)
    t = T(1.1)
    ir = np.stack([band(R.standard_normal(len(t)), 350, 7500) * np.exp(-t / 0.20) * np.minimum(1, t / 0.006) for _ in range(2)], 1)
    ir /= np.sqrt((ir ** 2).sum(0))
    m = quick(n + len(ir))
    wet = np.fft.irfft(np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0), m, axis=0)
    wet[:len(ir)] += wet[n:n + len(ir)]
    return wet[:n]


def level(n):
    """Loudness of the recording by section: quiet parts 4 dB down."""
    g = np.concatenate([np.full((b - a) * 8, 0.64 if k == "calm" else 0.80 if k == "build" else 1.0) for a, b, k in SECTIONS])
    g = np.convolve(np.r_[g[-1], g, g[0]], [0.25, 0.5, 0.25], "valid")
    return np.interp(np.arange(n), when((np.arange(len(g)) + 0.5) * E) * SR, g)[:, None]


def limit(x, ceiling=0.74):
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
    whole = repair(load(src))
    hits = split(whole)
    n = int(round((BARS * BAR if BEATS is None else BEATS[-1]) * SR))
    s = int(round(FIRST * SR))
    fade = int(0.030 * SR)
    w = np.linspace(0, 1, fade)[:, None]

    def loop(x):                                  # the end glides into what comes before the start
        y, pre = x[s:s + n].copy(), x[max(0, s - fade):s]
        y[-len(pre):] = y[-len(pre):] * np.sqrt(1 - w[-len(pre):]) + pre * np.sqrt(w[-len(pre):])
        return y

    unit = 10 ** (db(whole[s:s + n]) / 20)        # to 0 dB RMS, levels below are relative
    seg, hits = loop(whole - hits) / unit, loop(hits) / unit

    # its drums: hum and boom out, attacks up, then dense
    tops, lows = played(hits)
    own = curve(hits, [(60, -40), (110, -8), (180, 0), (400, 0), (900, 0), (2500, 2), (6000, 3), (11000, 5), (13000, 0)], True)
    own = colour(sharpen(own, 1.4))
    own *= 10 ** (-20 / 20) / 10 ** (db(own) / 20)

    # recording: take the hum out of the bass, keep the body, add bite and air
    body = curve(seg, [(30, -30), (55, -14), (90, -7), (140, -4), (220, -2.5), (400, -1.5), (900, 0), (2200, 2.0), (5000, 3.5), (10000, 5.0), (16000, 4)], True)
    hi = band(body, 3500, 9000)
    air = curve(np.tanh(hi * 2.5) ** 3 + np.abs(hi) * 0.7, [(7000, -60), (10000, -6), (12000, 0), (18000, -3)], True)
    body = body + 0.6 * air
    body = compress(body * 0.11, -22, 2.6, 8, 90, 4.0) / 0.11
    bass = curve(seg, [(25, -40), (48, -3), (62, 0), (125, 0), (170, -10), (300, -50)], True)
    bass = np.tanh(bass.mean(1, keepdims=True) * (2.2 if hard else 1.5)) * np.ones((1, 2))
    bass = curve(bass, [(30, -30), (50, 0), (180, 0), (700, -9), (2500, -30)], True)

    low, mid, wet, *lead = drums(n, hard, tops, lows)
    duck = follow(low, 2, 60)                      # the kick pushes the basses aside, the guitar only a little
    duck = 1 - (0.62 if hard else 0.5) * np.clip(duck / np.percentile(duck, 99), 0, 1)
    duck = np.roll(duck, -int(0.018 * SR))[:, None]   # a moment early, so that every kick starts out of a gap
    deep = curve(body, [(200, 0), (300, -3), (450, -16), (900, -50)], True)
    if own_bass is None:
        music = ((body - deep) * 0.150 * (0.80 + 0.20 * duck) + deep * 0.150 * duck + bass * 0.056 * duck ** 2) * level(n)
    else:
        music = ((body - deep) * 0.150 * GAINS[0] * (0.80 + 0.20 * duck) + deep * 0.075 * duck + bass * 0.018 * duck ** 2) * level(n) + own_bass(n, hard) * (0.35 + 0.65 * duck)
    beat = low * (0.50 if hard else 0.42) + mid * (0.34 if hard else 0.28) + wet * 0.07 + own * (0.95 if hard else 0.80) * level(n)
    beat = beat * GAINS[1]
    if lead:                                       # the music steps back in the range of the lead drum
        push = follow(lead[0], 2, 70)
        push = np.clip(push / np.percentile(push, 98), 0, 1)[:, None]
        music = music - curve(music, [(110, -60), (190, -3), (260, 0), (1100, 0), (1700, -6), (3500, -50)], True) * 0.42 * push
        beat = beat + lead[0] * (0.27 if hard else 0.21)
    mix = music + beat
    squash = np.tanh(compress(mix, -24, 6, 2, 60, 9.0) * 1.4)   # parallel: dense layer under the open one
    mix = mix + (0.22 if hard else 0.08) * squash
    mix = curve(mix, [(24, -30), (36, -7), (50, -1.5), (100, 0.5), (260, -0.5), (450, -0.5), (1500, 0), (6000, 1.0), (12000, 2.0), (17000, 1)], True)
    mix = compress(mix, -13, 1.6, 20, 80, 0)
    drive = 1.75 if hard else 1.35
    mix = np.tanh(mix * drive) / np.tanh(drive)
    mix = limit(mix * (1.25 if hard else 1.12), 0.68 if hard else 0.74)
    mix = mix * GAINS[2]
    print("music %.1f dB, drums %.1f dB, mix %.1f dB RMS, peak %.2f" % (db(music), db(beat), db(mix), np.abs(mix).max()))
    if "--full" in sys.argv:                       # for listening: fade out at the end
        mix = mix.copy()
        k = int(2.5 * SR)
        mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    save(out, mix)


if __name__ == "__main__":
    main()
