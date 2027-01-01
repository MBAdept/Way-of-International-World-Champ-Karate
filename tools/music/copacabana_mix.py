"""More pepper for the drums of the Rio track, with the tools of flamenco_mix.py.
Its bass stays exactly as it is: below 250 Hz nothing is changed and hardly
anything is added. The recorded drums are taken out above that, sharpened and
brought to the front, and the percussion of a samba school plays along: snare
drum (caixa), a small frying-pan drum (tamborim), a lead drum with rolls
(repinique), a two-tone bell (agogo), a rattle (ganza), hands, a light big drum
(surdo). All added sounds are synthesised here, no samples.

    python3 -I tools/music/copacabana_mix.py IN.wav OUT.wav [--hard] [--full]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 164 bpm in
eighths of 0.183 s (82 in samba time), low strokes on 1 and 5, snare on 4 and 7.
It was put together from two parts; 42 ms are missing at the joint after 118 s,
they are filled in. The phrases have four bars, one bar in the middle stands
alone and is a break: here the percussion has its solo. The loop leaves out the
first four bars and takes 93, so that the chords run on over the seam.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
from flamenco_mix import SR, T, Track, band, clap, compress, curve, db, follow, limit, noise, sharpen, split  # noqa: E402

E = 60 / 328
BAR = 8 * E
SKIP, BARS = 4, 93
ONE = 0.187                                          # first downbeat of the recording
GAP, JOINT = 0.0425, (118.04, 118.46)                # missing time, and where it may be filled in
HOLE = 76                                            # at the joint the recording is silent for half a second: loud fill
# samba = with tamborim and bell in front, break = the recording pauses, only percussion
SECTIONS = [(0, 4, "full"), (4, 12, "full"), (12, 20, "samba"), (20, 28, "full"), (28, 36, "samba"), (36, 40, "calm"), (40, 48, "full"), (48, 49, "break"),
            (49, 57, "finale"), (57, 65, "full"), (65, 73, "samba"), (73, 81, "full"), (81, 89, "finale"), (89, 93, "finale")]
R = np.random.default_rng(71)


def fill_gap(x):
    """Lengthens the recording by the missing 42 ms, where it repeats itself best."""
    d, k = int(round(GAP * SR)), int(0.030 * SR)
    best = (-2, 0)
    for p in range(int(JOINT[0] * SR), int(JOINT[1] * SR), 11):
        a, b = x[p + d - k:p + d].ravel(), x[p - k:p].ravel()
        best = max(best, (float(a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9), p))
    c, p = best
    w = np.linspace(0, 1, k)[:, None]
    print("gap filled at %.3f s, likeness %.2f" % (p / SR, c))
    return np.concatenate([x[:p + d - k], x[p + d - k:p + d] * (1 - w) + x[p - k:p] * w, x[p:]])


# --- instruments (mono, start at the attack) ---------------------------------
def modes(length, parts):
    t = T(length)
    return sum(a * np.sin(2 * np.pi * f * t + 0.7 * i) * np.exp(-t / d) for i, (f, a, d) in enumerate(parts))


def caixa(wires=1.0):
    """Shallow snare drum, tuned high: crack and a dry rattle of wires."""
    t = T(0.28)
    bend = 1 + 0.10 * np.exp(-t / 0.006)
    turn = 2 * np.pi * np.cumsum(bend) / SR
    y = 0.80 * np.sin(262 * turn) * np.exp(-t / 0.030) + 0.50 * np.sin(431 * turn) * np.exp(-t / 0.022) + 0.25 * np.sin(1180 * turn) * np.exp(-t / 0.012)
    y += 1.50 * band(noise(0.28), 1800, 9000) * np.exp(-t / 0.007)
    y += wires * 0.75 * band(noise(0.28), 3200, 15500) * np.exp(-t / 0.055) * np.minimum(1, t / 0.002)
    return np.tanh(1.5 * y)


def crack():
    """The loud stroke on 4 and 7: skin and rim together."""
    t = T(0.30)
    y = caixa(1.15)
    y = np.r_[y, np.zeros(len(t) - len(y))]
    return np.tanh(1.3 * (y + 0.9 * modes(0.30, ((905, 0.5, 0.016), (1710, 0.4, 0.012), (2630, 0.25, 0.008))) + 0.8 * band(noise(0.30), 4500, 15000) * np.exp(-t / 0.030)))


def tamborim(shut=False):
    """Hand-sized drum, hit with a whip of plastic rods."""
    k = 0.45 if shut else 1.0
    t = T(0.14)
    y = modes(0.14, ((690, 1.0, 0.020 * k), (1095, 0.60, 0.015 * k), (1610, 0.34, 0.010 * k)))
    for d in (0.0, 0.0016, 0.0035):                   # the rods land one after another
        i = int(d * SR)
        y[i:] += 0.9 * (band(noise(0.14), 2500, 12500) * np.exp(-t / 0.0030))[:len(y) - i]
    return np.tanh(1.3 * y) * (0.55 if shut else 1.0)


def repinique(kind):
    """Lead drum: o = open with the stick, r = rim shot, h = hand."""
    t = T(0.32)
    f = 196 * (1 + 0.16 * np.exp(-t / 0.012))
    turn = 2 * np.pi * np.cumsum(f) / SR
    d = {"o": 0.060, "r": 0.042, "h": 0.028}[kind]
    y = sum(a * np.sin(turn * q + i) * np.exp(-t / (d * s)) for i, (q, a, s) in enumerate(((1.0, 0.9, 1.0), (1.59, 0.55, 0.7), (2.14, 0.40, 0.55), (2.65, 0.25, 0.4))))
    hit = {"o": 0.9, "r": 1.7, "h": 0.5}[kind]
    y += hit * band(noise(0.32), 1500 if kind != "h" else 700, 9500 if kind != "h" else 3500) * np.exp(-t / 0.006)
    if kind == "r":
        y += 0.8 * modes(0.32, ((1240, 0.6, 0.020), (2080, 0.45, 0.014), (3320, 0.25, 0.009)))
    return np.tanh(1.5 * y)


def agogo(f):
    """Cone of sheet iron."""
    y = modes(0.30, ((f, 1.0, 0.060), (f * 1.51, 0.45, 0.045), (f * 2.42, 0.40, 0.030), (f * 3.60, 0.25, 0.020), (f * 5.1, 0.12, 0.012)))
    return y / 1.5 + 0.35 * band(noise(0.30), 4000, 13000) * np.exp(-T(0.30) / 0.0025)


def ganza(length, k=1.0):
    """Tin tubes filled with steel balls."""
    t = T(length + 0.05)
    shape = np.minimum(1, t / (0.35 * length)) ** 1.5 * np.exp(-np.maximum(0, t - 0.35 * length) / (0.28 * length))
    return band(noise(length + 0.05), 6200, 18000) * shape * k


def surdo():
    """Big drum, here only the skin and a short warm tone: the depth belongs to the bass."""
    t = T(0.5)
    f = 98 * (1 + 0.25 * np.exp(-t / 0.018))
    turn = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(turn) * np.exp(-t / 0.085) + 0.45 * np.sin(1.59 * turn) * np.exp(-t / 0.050) + 0.28 * np.sin(2.30 * turn) * np.exp(-t / 0.035)
    return np.tanh(1.4 * y) + 0.6 * band(noise(0.5), 350, 2600) * np.exp(-t / 0.008)


def beater():
    """Only the attack of a kick, set on the recorded one."""
    t = T(0.10)
    f = 110 + 190 * np.exp(-t / 0.006)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.016) + 1.1 * band(noise(0.10), 1900, 7500) * np.exp(-t / 0.004)


def shine():
    """Cymbal for the start of a section."""
    t = T(1.8)
    y = np.zeros(len(t))
    for _ in range(60):
        f = np.exp(R.uniform(np.log(2800), np.log(14500)))
        y += np.sin(2 * np.pi * f * t + R.uniform(0, 6)) * np.exp(-t / (0.55 * R.uniform(0.4, 1.2) * (2800 / f) ** 0.4)) * R.uniform(0.3, 1)
    return (y / np.sqrt(60) + 0.9 * band(noise(1.8), 3000, 16000) * np.exp(-t / 0.35)) * np.minimum(1, (1.8 - t) / 0.4)


# --- what they play: two bars of eight --------------------------------------
TELECO = "x.x.xx.x.x.xx.x."                         # tamborim, X = open, x = with the finger on the skin
ROLL = [(0, 0.34), (1, 0.15), (2, 0.24), (4, 0.34), (5, 0.16), (7, 0.30), (8, 0.34), (9, 0.16), (10, 0.26), (12, 0.34), (13, 0.18), (15, 0.34)]     # quiet strokes of the snare drum
BELL = [(0, 1), (2, 0), (3, 0), (5, 1), (7, 0), (8, 0), (10, 1), (11, 1), (13, 0), (14, 1)]                       # 1 = high
TALK = ["r.oh.oo.", "r.o.roo.", "roo.r.oh"]          # repinique
# fills in half steps, o r h as above, s = snare drum, . = rest
FILLS = ["r.ooroorooroorrr", "oooorrrroooorrrr", "r.r.roorr.r.rrrr", "s.ssr.oos.ssrrrr"]


def percussion(n, tops):
    front, back, deep = Track(n), Track(n), Track(n)
    snares, loud = [caixa() for _ in range(7)], [crack() for _ in range(4)]
    pans = {"x": [tamborim() for _ in range(6)], ".": [tamborim(True) for _ in range(3)]}
    lead = {c: [repinique(c) for _ in range(4)] for c in "orh"}
    bells = [agogo(740.0), agogo(987.8)]
    tins = {k: [ganza(k) for _ in range(5)] for k in (0.050, 0.085)}
    palms = [(clap(True), R.uniform(-0.7, 0.7)) for _ in range(8)]
    S, K, Z = surdo(), beater(), [shine(), shine()]
    late = lambda: float(np.clip(R.normal(0.0, 0.0018), -0.004, 0.005))

    def rep(t, c, g, p=0.28):
        if c == "s":
            front.hit(snares[R.integers(7)], t, 0.9 * g, -0.12)
        elif c in "orh":
            front.hit(lead[c][R.integers(4)], t + late(), g * {"o": 0.80, "r": 1.0, "h": 0.6}[c], p)
        else:
            return
        back.hit(lead["o"][0] if c == "s" else lead[c][0], t, 0.35 * g, -p)

    def fill(t0, text, g0, g1, more=1.55):
        for i, c in enumerate(text):
            rep(t0 + i * E / 2, c, more * (g0 + (g1 - g0) * i / len(text)) * (1.0 if i % 4 == 0 else 0.84))

    for a, b, kind in SECTIONS:
        if kind in ("full", "samba", "finale"):
            front.hit(Z[a % 2], a * BAR, 0.34 if kind != "finale" else 0.46, -0.4 if a % 2 else 0.4)
            back.hit(Z[a % 2], a * BAR, 0.12)
        for bar in range(a, b):
            t0, k = bar * BAR, bar - a
            at = lambda e: t0 + e * E
            last, half = bar == b - 1, 8 * (k % 2)
            big = kind == "finale"
            top = tops[bar * 16:bar * 16 + 16]
            if kind == "break":                                                             # alone: call of the lead drum, all answer
                for e, c in ((0, "r"), (1.5, "r"), (3, "r"), (4, "o"), (4.5, "o"), (5, "r"), (5.5, "o"), (6, "o"), (6.5, "r"), (7, "r"), (7.25, "r"), (7.5, "r"), (7.75, "r")):
                    rep(at(e), c, 2.4 if e < 4 else 1.7 + 0.25 * (e - 4))
                for e in (0, 1.5, 3, 7):
                    front.hit(loud[R.integers(4)], at(e), 2.0, -0.05)
                    back.hit(loud[0], at(e), 0.5)
                    deep.hit(S, at(e), 1.8)
                    for _ in range(4):
                        y, p = palms[R.integers(8)]
                        front.hit(y, at(e) + R.uniform(0, 0.008), 0.60, p)
                for e in range(4, 8):
                    front.hit(snares[R.integers(7)], at(e), 0.70 + 0.2 * (e - 4), -0.1)
                continue
            stop = 4 if last or k % 8 == 7 or (k % 4 == 3 and kind != "calm") else 8                            # here a fill begins
            if last and b - a >= 8:
                stop = 0
            calm = 0.55 if kind == "calm" else 1.0
            # on top of the recorded kick and snare
            for e, g in ((0, 1.0), (4, 0.85)):
                deep.hit(K, at(e), 0.75 * g * calm)
            for e, g in ((3, 0.72), (6, 1.0)):
                if e < stop or e == 6 and stop == 4:
                    y = loud[R.integers(4)]
                    front.hit(y, at(e), 0.80 * g * calm, 0.05)
                    back.hit(y, at(e), 0.42 * g * calm)
                    for _ in range(4 if big else 2):
                        c, p = palms[R.integers(8)]
                        front.hit(c, at(e) + R.uniform(0, 0.009), (0.26 if big else 0.17) * g * calm, p)
            # quiet strokes of the snare drum in between
            for e, g in ROLL:
                if half <= e < half + 8 and e - half < stop and kind != "calm":
                    front.hit(snares[R.integers(7)], at(e - half) + late(), 0.72 * g * (1.15 if big else 1.0), -0.18)
            # big drum: answers on 5, runs up to the one
            deep.hit(S, at(4), 0.62 * calm)
            if kind != "calm":
                deep.hit(S, at(0), 0.28)
                if half:
                    deep.hit(S, at(7), 0.36)
            # small drum
            loudest = {"samba": 0.62, "finale": 0.56, "full": 0.36, "calm": 0.40}[kind]
            for e in range(8):
                c = TELECO[half + e]
                if c == "x" or kind in ("samba", "finale"):
                    for p, g in ((0.55, 1.0), (-0.60, 0.7)) if kind in ("samba", "finale") else ((0.55, 1.0),):
                        front.hit(pans[c][R.integers(len(pans[c]))], at(e) + late() + (0.004 if p < 0 else 0), loudest * g * (1.0 if c == "x" else 0.45), p)
                    if c == "x":
                        back.hit(pans[c][0], at(e), 0.10)
            # bell
            if kind in ("samba", "finale"):
                for e, w in BELL:
                    if half <= e < half + 8:
                        front.hit(bells[w], at(e - half), 0.17, -0.45)
                        back.hit(bells[w], at(e - half), 0.06)
            # rattle on every step, long on the beat, finer where it gets dense
            for s in range(16):
                if s % 2 and not (big or top[s] > 0.45):
                    continue
                long = s % 4 == 0
                g = (0.40 if long else 0.24) if s % 2 == 0 else 0.13
                y = tins[0.085 if long else 0.050][R.integers(5)]
                front.hit(y, at(s / 2) - (0.030 if long else 0.018), g * (0.75 if kind == "calm" else 1.0), 0.40 if s % 4 < 2 else -0.45)
            # lead drum: a few words, and the fills
            if kind in ("full", "finale") and stop == 8 and k % 2:
                for e, c in enumerate(TALK[(bar // 2) % 3]):
                    rep(at(e), c, 0.34, -0.35)
            text = FILLS[(bar // 4) % 4]
            if stop == 0:
                fill(at(0), text, 0.50, 0.95)
            elif stop == 4:
                fill(at(4), text[8:], 0.55 * calm + 0.05, 0.95 * calm + 0.05, 2.6 if bar == HOLE else 1.55)
    return front.x, mix.square(back.x), deep.x


def main():
    src, out = sys.argv[1:3]
    hard = "--hard" in sys.argv
    whole = fill_gap(mix.load(src))
    first = ONE + SKIP * BAR
    mix.tune(E, first, BARS, [(a, b, "full") for a, b, _ in SECTIONS], None)
    hits = split(whole)
    n, s, fade = int(round(BARS * BAR * SR)), int(round(first * SR)), int(0.030 * SR)
    w = np.linspace(0, 1, fade)[:, None]

    def loop(x):                                                                            # the end glides into what comes before the start
        y = x[s:s + n].copy()
        y[-fade:] = y[-fade:] * np.sqrt(1 - w) + x[s - fade:s] * np.sqrt(w)
        return y

    unit = 10 ** (db(whole[s:s + n]) / 20)
    seg, hits = loop(whole) / unit, loop(hits) / unit
    tops, _ = mix.played(hits)

    # the recording: untouched below 250 Hz, a little clearer above
    music = curve(seg, [(20, 0), (1200, 0), (2500, 1.5), (6000, 3.0), (11000, 3.5), (16000, 0)], True)
    # its drums, only above the bass, attacks up
    own = curve(hits, [(150, -60), (250, -14), (400, -2), (900, 0), (2500, 2), (6000, 4), (11000, 6), (13000, 0)], True)
    own = sharpen(own, 1.5)
    own *= 10 ** (-15 / 20) / 10 ** (db(own) / 20)
    hi = band(own, 3500, 9500)                                                              # nothing above 12 kHz in the file: harmonics of its own hits
    own = own + 0.9 * curve(np.tanh(hi * 6) ** 3 * 0.20, [(8000, -60), (11000, -4), (13000, 0), (18000, -3)], True)

    front, room, deep = percussion(n, tops)
    push = follow(front + 0.5 * deep, 2, 55)                                                # voices and keys make way for a moment, the bass does not
    push = np.clip(push / np.percentile(push, 98), 0, 1)[:, None]
    middle = curve(music, [(250, -60), (420, -6), (700, 0), (5000, 0), (9000, -3), (14000, -20)], True)
    music = music - middle * (0.44 if hard else 0.36) * push

    add = curve(deep, [(40, -40), (75, -9), (110, -2), (160, 0)], True) * 0.42 + front * (0.78 if hard else 0.62) + room * 0.10
    add = np.tanh(add * 0.45) / 0.45
    beat = add + own * (1.9 if hard else 1.55)
    song = music + beat
    song = curve(song, [(18, -24), (28, 0), (9000, 0), (13000, 1.5), (17000, 1)], True) * 0.118
    drive = 1.20 if hard else 1.0
    song = np.tanh(song * drive) / np.tanh(drive)
    song = limit(song * 1.30, 0.86)
    print("music %.1f dB, its drums %.1f dB, percussion %.1f dB, song %.1f dB RMS, peak %.2f" % (db(music), db(own), db(add), db(song), np.abs(song).max()))
    if "--full" in sys.argv:                                                                # for listening: fade out at the end
        k = int(2.5 * SR)
        song[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    mix.save(out, song)


if __name__ == "__main__":
    main()
