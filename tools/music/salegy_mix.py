"""More punch for the Madagascar track, with the tools of flamenco_mix.py: its
drums are taken out, sharpened and brought to the front. A djembe leads (open
tone on D, slap and bass), three bass drums of different size play a melody of
their own below it, each a note of the song, with an iron bell on top; the reed
rattle of Madagascar (kaiamba) runs through, hands clap along. All added sounds
are synthesised here, no samples.

    python3 -I tools/music/salegy_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording is in 4/4 at about 167 bpm, but
it breathes: it drifts by up to a tenth of a second. So its eighths are followed
one by one, and the added drums are set on them; the recording itself is not
stretched. The loop leaves out the first ten bars and takes 88.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, clap, kick, noise, square  # noqa: E402

E = 0.17951                                          # eighth on average
BAR = 8 * E
SKIP, BARS = 10, 88
SECTIONS = [(0, 4, "talk"), (4, 16, "full"), (16, 24, "full"), (24, 32, "talk"), (32, 40, "full"), (40, 48, "full"), (48, 56, "finale"),
            (56, 64, "calm"), (64, 68, "rise"), (68, 76, "full"), (76, 84, "finale"), (84, 88, "rise")]
R = np.random.default_rng(53)
D3, A2, D2, A1 = 146.8, 110.0, 73.4, 55.0
# modes of a skin over a goblet: (ratio, strength, decay relative to the lowest)
SKIN = ((1.0, 1.0, 1.0), (1.51, 0.50, 0.62), (1.98, 0.34, 0.46), (2.44, 0.22, 0.36), (2.89, 0.14, 0.28), (3.35, 0.09, 0.22))


# --- the eighths of the recording -------------------------------------------
def attacks(x):
    """How much louder it suddenly gets, over five ranges, in 1 ms steps."""
    m = x.mean(1)
    hop = 88
    n = (len(m) - 2048) // hop
    at = (np.arange(n) * hop + 1024) / SR
    ms = np.arange(int(at[-1] * 1000) + 1) / 1000
    out = np.zeros(len(ms))
    soft = np.exp(-0.5 * (np.arange(-8, 9) / 3.0) ** 2)
    for size, lo, hi in ((1024, 30, 130), (1024, 130, 450), (512, 500, 2000), (512, 2500, 7000), (512, 7000, 11500)):
        win, f = np.hanning(size), np.fft.rfftfreq(size, 1 / SR)
        e = np.empty(n)
        for a in range(0, n, 4000):
            i = np.arange(a, min(n, a + 4000))
            part = m[(i * hop + 1024 - size // 2)[:, None] + np.arange(size)] * win
            e[i] = (np.abs(np.fft.rfft(part, axis=1))[:, (f >= lo) & (f < hi)] ** 2).sum(1)
        e = np.log(e + 0.02 * e.mean())
        o = np.convolve(np.r_[0, 0, np.maximum(0, e[4:] - e[:-4]), 0, 0], soft / soft.sum(), "same")
        usual = np.convolve(o, np.ones(1500) / 1500, "same")
        out += np.interp(ms, at, (o - usual) / (usual + 0.3 * o.mean())) / 5
    return out.clip(-1, 4)


def eighths(x, shortest=168, longest=190, stiff=0.1):
    """Best chain of attacks whose distances change only a little from one to
    the next (dynamic programming over time and distance, both in ms)."""
    o = attacks(x)
    steps = np.arange(shortest, longest + 1)
    n, k = len(o), np.arange(len(steps))
    gain = o + 0.5 * np.r_[np.zeros(90), o[:-90]]                              # sixteenths in between count as well
    cost = -stiff * (steps[:, None] - steps[None, :]) ** 2
    best, back = np.repeat(gain[:, None], len(k), 1), np.zeros((n, len(k)), np.int16)
    for t in range(longest, n):
        q = best[t - steps] + cost
        back[t] = q.argmax(1)
        best[t] = gain[t] + q[k, back[t]]
    t = n - longest + int(best[n - longest:].max(1).argmax())
    i = int(best[t].argmax())
    chain = []
    while t >= longest:
        chain.append(t)
        t, i = t - steps[i], back[t][i]
    b = np.array(chain[::-1]) / 1000
    smooth = [np.polyval(np.polyfit(np.arange(a, z), b[a:z], 1), i) for i in range(len(b)) for a, z in [(max(0, i - 3), min(len(b), i + 4))]]
    return np.array(smooth)


def downbeat(x, b):
    """Which of the first eight eighths is a one: there the bass changes most."""
    size = 8192
    f = np.fft.rfftfreq(size, 1 / SR)
    q = (f > 45) & (f < 230)
    tone = np.round(12 * np.log2(f[q] / 440)).astype(int) % 12
    C = np.zeros((int(np.searchsorted(b, len(x) / SR - 0.2)), 12))
    for s in range(len(C)):
        a = int(b[s] * SR)
        np.add.at(C[s], tone, np.abs(np.fft.rfft(x[a:a + size].mean(1) * np.hanning(size)))[q] ** 2)
    C /= np.linalg.norm(C, axis=1, keepdims=True) + 1e-9
    change = 1 - (C[1:] * C[:-1]).sum(1)
    return (1 + int(np.argmax([change[s::8].mean() for s in range(8)]))) % 8


# --- instruments (mono, start at the attack) ---------------------------------
def skin(f, ring, length=0.5):
    t = T(length)
    turn = 2 * np.pi * np.cumsum(f * (1 + 0.07 * np.exp(-t / 0.010))) / SR
    y = sum(a * np.sin(turn * q + 1.1 * i) * np.exp(-t / (ring * d)) for i, (q, a, d) in enumerate(SKIN))
    return y * np.minimum(1, t / 0.0007) * np.minimum(1, (length - t) / 0.02)


def djembe_tone():
    """Fingers flat on the edge: full and singing."""
    t = T(0.5)
    y = skin(2 * D3 * R.uniform(0.994, 1.006), 0.080 * R.uniform(0.92, 1.08))
    y += 0.55 * band(noise(0.5), 900, 5200) * np.exp(-t / 0.004)
    return np.tanh(1.35 * y)


def djembe_slap():
    """Fingertips snap on the edge: a crack with a high ring."""
    t = T(0.5)
    y = 0.35 * skin(2 * D3 * 1.01, 0.022)
    y += sum(a * np.sin(2 * np.pi * f * R.uniform(0.99, 1.01) * t) * np.exp(-t / d) for f, a, d in ((880, 0.55, 0.045), (1318, 0.42, 0.034), (1990, 0.26, 0.022)))
    y += 1.25 * band(noise(0.5), 1700, 9500) * (np.exp(-t / 0.005) + 0.25 * np.exp(-t / 0.030))
    return np.tanh(1.6 * y)


def djembe_bass():
    """Palm in the middle: the air in the goblet booms."""
    t = T(0.5)
    f = D2 * (1 + 0.55 * np.exp(-t / 0.013))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.105) + 0.30 * skin(D3, 0.035)
    return np.tanh(1.7 * y) + 0.45 * band(noise(0.5), 300, 2200) * np.exp(-t / 0.007)


def djembe_touch():
    t = T(0.5)
    return 0.45 * skin(2 * D3 * R.uniform(0.98, 1.03), 0.016) + 0.65 * band(noise(0.5), 1100, 5200) * np.exp(-t / 0.0045)


def bass_drum(f, ring, hard):
    """Barrel with cowhide on both ends, played with a stick."""
    t = T(0.8)
    g = f * (1 + 0.42 * np.exp(-t / 0.014))
    turn = 2 * np.pi * np.cumsum(g) / SR
    y = np.sin(turn) * np.exp(-t / ring) + 0.42 * np.sin(1.58 * turn + 0.4) * np.exp(-t / (0.55 * ring)) + 0.24 * np.sin(2.24 * turn) * np.exp(-t / (0.35 * ring))
    y = np.tanh(y * (2.3 if hard else 1.6))
    return (y + 0.55 * band(noise(0.8), 500, 3400) * np.exp(-t / 0.006)) * np.minimum(1, (0.8 - t) / 0.05)


def iron_bell(f):
    """Folded iron, struck with a ring: hardly a note, a bright ping."""
    t = T(0.35)
    y = sum(a * np.sin(2 * np.pi * f * q * t + q) * np.exp(-t / d) for q, a, d in ((1, 1.0, 0.075), (1.48, 0.55, 0.055), (2.31, 0.45, 0.040), (3.17, 0.30, 0.028), (4.42, 0.20, 0.018)))
    return y / 1.8 + 0.3 * band(noise(0.35), 4000, 12000) * np.exp(-t / 0.003)


def kaiamba(length):
    """Flat box of reeds with seeds in it: they slide, then strike."""
    y = np.zeros(int((length + 0.05) * SR))
    for _ in range(int(900 * length)):
        i = int(min(1, R.beta(2.6, 1.7)) * length * SR)
        t = T(0.012)
        y[i:i + len(t)] += np.sin(2 * np.pi * R.uniform(3200, 9000) * t + R.uniform(0, 6)) * np.exp(-t / R.uniform(0.0008, 0.003)) * R.uniform(0.2, 1.0)
    return y / np.abs(y).max()


def ring_like_skin(own):
    """Lets the recorded drums ring in the notes of the added ones."""
    t = T(0.24)
    ir = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((2 * D3, 0.9, 0.045), (D3, 1.0, 0.060), (2 * A2, 0.7, 0.050), (A2, 0.7, 0.070), (2 * D3 * 1.51, 0.3, 0.024)))
    n = len(own)
    m = mix.quick(n + len(ir))
    y = np.fft.irfft(np.fft.rfft(own, m, axis=0) * np.fft.rfft(ir, m)[:, None], m, axis=0)
    y[:len(ir)] += y[n:n + len(ir)]
    y = y[:n]
    return own * 0.92 + y * 0.50 * np.sqrt((own ** 2).mean() / (y ** 2).mean())


# --- what they play ----------------------------------------------------------
# two bars in eighths; the accents 1, 4 and 7 (3 + 3 + 2) are those of the
# recorded bass. b = bass, o = open tone, s = slap, . = touch
LEAD = ["b.sob.oo", "s.ob.sbo"]
WIDE = ["bosob.so", "soob.sbo"]
# (eighth, drum, strength): the bass drums answer one another over two bars
FLOOR = [[(0, 2, 1.0), (3, 1, 0.80), (4, 0, 0.58), (6, 2, 0.84), (7, 0, 0.52)], [(0, 2, 0.95), (2, 0, 0.52), (3, 1, 0.84), (5, 0, 0.50), (6, 2, 0.70), (7, 1, 0.74)]]
BELL = [0, 3, 6, 10, 12]                              # over 16 eighths
# fills over half a bar: in sixteenths, and in sixes (the lilt of a salegy)
FILLS = ["oosoosoo", "s.soo.sb", "ooossobb", "sosooobb"]
SIXES = ["soosoo", "oosoob", "ssoobb"]


def drums(n, hard, tops, lows):
    low, mid, room, hands = Track(n), Track(n), Track(n), Track(n)
    K = kick(hard)
    floor = [(bass_drum(A2, 0.16, hard), 0.34), (bass_drum(D2, 0.22, hard), -0.30), (bass_drum(A1, 0.26, hard), 0.0)]
    make = {"b": djembe_bass, "o": djembe_tone, "s": djembe_slap, ".": djembe_touch}
    kit = {s: [f() for _ in range(5)] for s, f in make.items()}
    bells = [iron_bell(1174.7), iron_bell(880.0)]
    reeds = [[kaiamba(d) for _ in range(5)] for d in (0.055, 0.100)]
    palms = [(clap(True), R.uniform(-0.7, 0.7)) for _ in range(8)]

    def djembe(t, s, g, p=-0.10):
        y = kit[s][R.integers(5)]
        t += max(-0.004, R.normal(0.0, 0.002))
        g *= R.uniform(0.90, 1.08) * {"b": 1.05, "o": 0.95, "s": 0.92, ".": 0.34}[s]
        hands.hit(y, t, g, p)
        room.hit(y, t, g * (0.45 if s != "." else 0.15), -2 * p)

    def run(t0, notes, step, g0, g1, p=-0.10):
        for i, c in enumerate(notes):
            djembe(t0 + i * step, c, (g0 + (g1 - g0) * i / len(notes)) * (1.1 if i % (len(notes) // 2) == 0 else 0.92), p)

    for a, b, kind in SECTIONS:
        if kind in ("full", "finale") or a == 0:
            low.hit(boom(), a * BAR, 0.85)
            room.hit(boom(), a * BAR, 0.45)
        if a and kind in ("full", "finale"):
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.12)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            last = bar == b - 1
            strong = kind in ("full", "finale", "talk")
            grow = (k + 1) / (b - a) if kind == "rise" else 1.0
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            # kick on every quarter, the bass drums' melody in between
            for e, g in ((0, 0.62), (2, 0.42), (4, 0.57), (6, 0.42)):
                if kind == "calm":
                    if e == 0:
                        low.hit(K, at(e), 0.32)
                    continue
                low.hit(K, at(e), g * (0.55 + 0.45 * grow) * (0.72 if kind == "talk" else 1.0))
            for e, d, g in FLOOR[bar % 2]:
                y, p = floor[d]
                g *= (0.45 + 0.55 * grow) * (0.62 if kind == "calm" else 1.0) * (0.92 + 0.16 * bot[2 * e])
                low.hit(y, at(e), 0.25 * g, p)
                mid.hit(y, at(e), 0.46 * g, p)                                  # their skins, not only their weight
                room.hit(y, at(e), 0.14 * g, -p)
            # the djembe: fills at the end of every second bar where it talks, else every fourth
            fill = last or k % 4 == 3 or (kind in ("talk", "calm") and k % 2 == 1)
            whole = last and kind != "calm"
            loud = {"rise": 0.60 + 0.40 * grow, "calm": 0.72, "talk": 1.05, "full": 0.90, "finale": 1.0}[kind]
            if whole:                                                            # sixes that tighten into sixteenths
                run(at(0), SIXES[bar % 3], 4 * E / 6, 0.60 * loud, 0.80 * loud)
                run(at(4), FILLS[bar % 4], E / 2, 0.75 * loud, 1.05 * loud)
            else:
                for e, s in enumerate((WIDE if kind in ("talk", "finale") else LEAD)[bar % 2]):
                    if fill and e >= 4:
                        break
                    djembe(at(e), s, loud * (1.0 if e in (0, 3, 6) else 0.80))
                    if strong and s != "b" and top[2 * e + 1] > 0.35:           # sixteenths where the recording has them
                        djembe(at(e + 0.5), ".", loud * (0.6 + 0.6 * top[2 * e + 1]))
                if fill and kind in ("talk", "calm") and k % 4 == 1:
                    run(at(4), SIXES[(bar // 2) % 3], 4 * E / 6, 0.70 * loud, 1.0 * loud)
                elif fill:
                    run(at(4), FILLS[(bar // 2) % 4], E / 2, 0.62 * loud, 1.0 * loud)
            if kind == "finale" and not fill:                                    # a second djembe from the other side
                for e in (1, 4, 7):
                    djembe(at(e), "o" if e != 4 else "s", 0.55, 0.62)
            # iron bell over two bars
            for q in BELL:
                if q // 8 == bar % 2 and kind != "calm":
                    y = bells[0 if q in (0, 6, 12) else 1]
                    mid.hit(y, at(q % 8), 0.17 * grow, 0.55)
                    room.hit(y, at(q % 8), 0.10 * grow, 0.2)
            # reeds on every eighth, longer on the off-beats, and with the recorded cymbals
            for s in range(16):
                long = s % 4 == 2
                g = (0.30 if long else 0.20 if s % 4 == 0 else 0.0) + 0.16 * top[s]
                y = reeds[1 if long else 0][R.integers(5)]
                mid.hit(y, at(s / 2) - (0.070 if long else 0.036), g * (1.0 if strong else 0.75), -0.50 if s % 4 < 2 else 0.35)
            # hands on two and four
            for e in (2, 6):
                if kind != "calm":
                    for _ in range(4 if kind == "finale" else 3):
                        c, p = palms[R.integers(8)]
                        d = max(-0.004, R.normal(0.003, 0.005))
                        mid.hit(c, at(e) + d, (0.32 if kind == "finale" else 0.23) * grow, p)
                        room.hit(c, at(e) + d, 0.16 * grow, p)
    return low.x, mid.x, square(room.x), hands.x


def main():
    x = mix.load(sys.argv[1])
    b = eighths(x)
    one = downbeat(x, b)
    b = b[one + 8 * SKIP:]
    print("downbeat: eighth %d, loop from %.3f s, %.3f s long, %.1f bpm" % (one, b[0], b[8 * BARS] - b[0], 30 * 8 * BARS / (b[8 * BARS] - b[0])))
    mix.tune(E, b[0], BARS, [(a, z, {"rise": "build", "talk": "full"}.get(k, k)) for a, z, k in SECTIONS], drums, ring_like_skin, b)
    mix.main()


if __name__ == "__main__":
    main()
