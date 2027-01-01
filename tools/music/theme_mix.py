"""Harder drums for the title theme, with the tools of flamenco_mix.py and the
rock kit of sydney_mix.py. Along with the recorded drums plays a hard kit (kick
with double strokes, fat snare in a tiled room, toms, cymbals), and around it the
drums of a dojo: a big barrel drum, a small tightly laced one and its wooden rim.
All added sounds are synthesised here, no samples.

    python3 -I tools/music/theme_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit; so is everything in here. The recording runs at
exactly 148 bpm in 4/4, snare on 2 and 4, and every one of its 184 bars is used:
the end leads back to the beginning. It is a good recording, so unlike the other
songs it keeps its sound: no compressor and no distortion on it, it only makes
room for the drums at the moment they strike.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402

mix.SR = 48000                                       # before the kit takes it over
import sydney_mix as kit  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, compress, curve, db, follow, noise, square  # noqa: E402

E = 60 / 296
BAR = 8 * E
FIRST = 0.0205                                       # first downbeat
BARS = 184
LOUD = -13.1                                         # dB RMS, before the last limiter
SECTIONS = [(0, 2, "logo"), (2, 8, "drive"), (8, 16, "full"), (16, 24, "riff"), (24, 26, "gap"), (26, 36, "drive"), (36, 50, "lean"), (50, 52, "stop"),
            (52, 64, "full"), (64, 82, "drive"), (82, 90, "half"), (90, 98, "half"), (98, 114, "full"), (114, 116, "stop"), (116, 128, "finale"),
            (128, 140, "drive"), (140, 156, "lean"), (156, 170, "full"), (170, 184, "riff")]
TUNING = 440 * 2 ** (5 / 1200)                       # the recording is in E minor, 5 cents sharp
LETTERS = (0, 4, 8, 9, 13, 16, 19, 22)               # the 25 strokes of the name on the screen: here a new letter begins


def note(n):
    """Semitones from A4 -> Hz."""
    return TUNING * 2 ** (n / 12)


# --- instruments (mono, start at the attack) ---------------------------------
def barrel(k=1.0):
    """Big barrel drum, as wide as a man is tall: the skin sags after the stroke."""
    t = T(1.1)
    turn = 2 * np.pi * np.cumsum(note(-34) * (1 + 0.42 * np.exp(-t / 0.030))) / SR
    y = np.sin(turn) * np.exp(-t / 0.26) + 0.55 * np.sin(1.52 * turn + 0.4) * np.exp(-t / 0.15) + 0.34 * np.sin(2.31 * turn + 1.1) * np.exp(-t / 0.09)
    y += 0.16 * np.sin(3.60 * turn) * np.exp(-t / 0.05)
    y = np.tanh(1.9 * y)
    y += 0.75 * band(noise(1.1), 220, 1500) * np.exp(-t / 0.014) + 0.55 * band(noise(1.1), 1800, 6500) * np.exp(-t / 0.0045)      # stick on leather
    return y * k * np.minimum(1, (1.1 - t) / 0.1)


def laced(k=1.0):
    """Small drum, laced so tight that it cracks."""
    t = T(0.20)
    turn = 2 * np.pi * np.cumsum(note(-2) * (1 + 0.07 * np.exp(-t / 0.005))) / SR
    y = np.sin(turn) * np.exp(-t / 0.034) + 0.6 * np.sin(1.59 * turn) * np.exp(-t / 0.022) + 0.4 * np.sin(2.30 * turn) * np.exp(-t / 0.014)
    return np.tanh(1.5 * (y + 1.3 * band(noise(0.20), 2200, 10500) * np.exp(-t / 0.0042))) * k


def rim():
    """Stick on the wooden edge of the big drum."""
    t = T(0.12)
    y = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((1130, 0.9, 0.016), (1760, 0.7, 0.012), (2890, 0.5, 0.008), (4400, 0.3, 0.005)))
    return y + 0.7 * band(noise(0.12), 2500, 9500) * np.exp(-t / 0.003)


def fat_snare():
    """The snare of the Sydney kit with a second, deeper shell and more rattle."""
    y = kit.snare()
    t = np.arange(len(y)) / SR
    y = y + 0.55 * np.sin(2 * np.pi * (note(-17) * t + 1.1 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.085)
    y = y + 0.95 * band(noise(0.6)[:len(y)], 2200, 12500) * (np.exp(-t / 0.010) + 0.38 * np.exp(-t / 0.095))
    return np.tanh(1.25 * y)


# fills of one bar in sixteenths: s = snare, 1 2 3 = toms from high to low, b = barrel, l = laced drum, x = all together
FILLS = {"a": "........ssl.1123", "b": "....s.ss11222333", "c": "........x.x.ssss", "d": "x..x..x..x.ss123", "e": "......ss1.12.233",
         "f": "x..x..ssx..x1123", "roll": "s.s.ssssssssssss", "toms": "1111222233333bbb"}
SMALL = ("a", "c", "e", "a", "d", "c")               # every fourth bar


def drums(n, hard, tops, lows):
    low, mid, room = Track(n), Track(n), Track(n)
    K, B = kit.rock_kick(hard), [barrel() for _ in range(3)]
    snares = [fat_snare() for _ in range(6)]
    gates = [kit.tiled_room(s) for s in snares[:3]]
    small, wood = [laced() for _ in range(6)], [rim() for _ in range(4)]
    toms = [(kit.tom(note(-17), 0.15), -0.5), (kit.tom(note(-22), 0.19), 0.05), (kit.tom(note(-29), 0.27), 0.55)]      # E B E
    crashes = [(kit.crash(), -0.6), (kit.crash(), 0.6)]
    rides = [kit.ride() for _ in range(4)]
    shut, wide = [kit.hat() for _ in range(7)], [kit.hat(True) for _ in range(3)]
    V = np.random.default_rng(5)                     # so that bars with the same strokes sound the same
    drop = lambda: float(np.clip(V.normal(0, 0.0012), -0.003, 0.003))

    def foot(t, g):
        low.hit(K, t, g)

    def bang(t, g, i=0):
        mid.hit(snares[i], t, 1.10 * g, 0.03)
        for y, p in zip(gates[i], (-0.95, 0.95)):
            mid.hit(y, t, 0.42 * g, p)
        room.hit(snares[i], t, 0.8 * g)

    def tap(t, g, i=3):
        mid.hit(snares[i], t + drop(), g, -0.08)

    def drum(t, which, g):
        y, p = toms[which]
        mid.hit(y, t, 1.05 * g, p)
        low.hit(y, t, (0.10, 0.22, 0.46)[which] * g, p * 0.4)
        room.hit(y, t, 0.5 * g, -p)

    def big(t, g, i=0):
        mid.hit(B[i], t, 0.72 * g, -0.12)
        low.hit(B[i], t, 0.50 * g)
        room.hit(B[i], t, 0.85 * g)

    def lace(t, g, i=0, p=0.34):
        mid.hit(small[i], t + drop(), 0.62 * g, p)
        room.hit(small[i], t, 0.30 * g, -p)

    def splash(t, g, which=0):
        y, p = crashes[which]
        mid.hit(y, t, 0.46 * g, p)
        room.hit(y, t, 0.18 * g, -p)

    def fill(t0, text, g0, g1, start=0):
        for i, c in enumerate(text):
            if i < start or c == ".":
                continue
            g = (g0 + (g1 - g0) * i / len(text)) * (1.0 if i % 2 == 0 else 0.86)
            t = t0 + i * E / 2
            if c == "s":
                bang(t, g, i // 4 % 3) if i % 4 == 0 else tap(t, 0.95 * g, 3 + i % 3)
            elif c in "123":
                drum(t, int(c) - 1, g)
            elif c == "b":
                big(t, g, i % 3)
            elif c == "l":
                lace(t, 1.3 * g, i % 6)
            elif c == "x":
                bang(t, g, i % 3); big(t, g, i % 3); foot(t, 0.9 * g); drum(t, 2, 0.8 * g)

    for a, b, kind in SECTIONS:
        if kind not in ("gap", "logo"):
            splash(a * BAR, 1.0, a // 2 % 2)
            low.hit(boom(), a * BAR, 0.70)
            big(a * BAR, 0.95)
        if kind in ("full", "riff", "finale", "half"):
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.14)
        for bar in range(a, b):
            t0, k, last = bar * BAR, bar - a, bar == b - 1
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            if kind == "logo":                                                            # a stroke lands on the screen on every sixteenth from the third on
                if k == 0:
                    splash(t0, 0.8), low.hit(boom(), t0, 0.6), big(t0, 0.8), foot(t0, 1.0)
                for s in range(16):
                    n_ = bar * 16 + s - 2
                    if 0 <= n_ < 25:
                        lace(at(s / 2), 0.55 + 0.018 * n_, s % 6, -0.7 + n_ / 24 * 1.4)        # from left to right, like the letters
                        if n_ in LETTERS:
                            big(at(s / 2), 0.55 + 0.012 * n_, n_ % 3)
                            drum(at(s / 2), 2, 0.5)
                for s in (4, 12) if k == 0 else (4,):
                    bang(at(s / 2), 0.9), foot(at(s / 2 + 1), 0.8)
                if k == 1:                                                                # the last stroke, then off we go
                    fill(t0, "..........x.ssss", 0.85, 1.05)
            elif kind == "gap":                                                           # the basses are gone: rims, then a fill
                for s in (0, 3, 6, 8, 11, 14):
                    mid.hit(wood[s % 4], at(s / 2), 0.40, 0.45 if s % 2 else -0.45)
                    room.hit(wood[s % 4], at(s / 2), 0.30)
                big(at(0), 0.85), big(at(3), 0.40, 1)
                if last:
                    fill(t0, FILLS["b"], 0.70, 1.08)
                else:
                    bang(at(2), 0.6), bang(at(6), 0.7), big(at(5), 0.45, 2)
            elif kind == "stop":                                                          # the band stops and so does the kit
                if k == 0:
                    fill(t0, "x.....x.........", 0.66, 0.90)
                    for s in (10, 12, 13, 14):
                        mid.hit(wood[s % 4], at(s / 2), 0.34, 0.45 if s % 2 else -0.45)
                        room.hit(wood[s % 4], at(s / 2), 0.30)
                else:
                    big(at(0), 0.8)
                    for s in range(2, 8):
                        lace(at(s / 2), 0.25 + 0.09 * s, s % 6, 0.4 if s % 2 else -0.4)
                    fill(t0, "........b.b.ssss", 0.62, 1.05)
            elif kind == "half":                                                          # half as fast: the snare only on three, barrel and toms in front
                more = a == 90
                splash(t0, 0.55, k % 2) if k and k % 2 == 0 else None
                for s, g in ((0, 1.0), (3, 0.62), (6, 0.80), (11, 0.66), (14, 0.72)):
                    foot(at(s / 2), g)
                    big(at(s / 2), 0.78 * g, s % 3)
                if last:
                    fill(t0, "........" + FILLS["toms" if more else "b"][8:], 0.80, 1.08)
                else:
                    bang(at(4), 1.12, bar % 3)
                    for s, w, g in ((10, 0, 0.55), (11, 1, 0.55), (13, 1, 0.60), (14, 2, 0.75)) if k % 2 else ((14, 2, 0.6),):
                        drum(at(s / 2), w, g)
                for s in range(0, 8 if last else 16, 2):
                    mid.hit(rides[s // 2 % 4], at(s / 2), 0.42 if s % 4 == 0 else 0.20, 0.42)
                for s in range(16) if more and not last else ():
                    if s % 8 not in (0, 3, 6):
                        lace(at(s / 2), 0.34 if s % 2 else 0.44, s % 6, 0.4 if s % 2 else -0.4)
            else:                                                                         # drive, lean, full, riff, finale
                name = None if not last and k % 4 != 3 else ("b", "f", "roll")[a // 4 % 3] if last else SMALL[bar // 4 % 6]
                if bar == BARS - 1:
                    name = "roll"                                                         # back to the beginning
                text = FILLS[name] if name else ""
                free = next((i for i, c in enumerate(text) if c != "."), 16)               # the fill begins here
                strong = kind in ("full", "riff", "finale")
                feet = [(0, 1.0), (6, 0.92), (10, 0.90)]                                   # in sixteenths
                if kind == "drive":
                    feet += [(7, 0.55)] if k % 2 else [(14, 0.60)]
                if strong:
                    feet += [(3, 0.58), (14, 0.72), (15, 0.60)] if k % 2 else [(7, 0.60), (11, 0.62)]
                if kind in ("riff", "finale") and k % 4 in (1, 2):                         # both feet
                    feet = [(s, 0.95 if s % 4 == 0 else 0.80 if s % 2 == 0 else 0.66) for s in range(16) if s not in (4, 12)]
                for s, g in feet:
                    if s < max(free, 1):
                        foot(at(s / 2), g * (0.90 + 0.10 * bot[s]))
                for s in (4, 12):
                    if s < free:
                        bang(at(s / 2), 1.08 if strong else 1.0, bar % 3)
                for s, g in ((3, 0.14), (7, 0.18), (9, 0.16), (15, 0.20)):                 # ghost notes
                    if s < free and kind != "lean":
                        tap(at(s / 2), g, 3 + s % 3)
                for s, g in ((0, 0.62), (6, 0.54), (10, 0.46)) if strong or k % 4 == 0 else ():
                    if s < free and (s or k):
                        big(at(s / 2), g, s % 3)
                for s, g in ((2, 0.5), (3, 0.4), (8, 0.5), (9, 0.35), (13, 0.5), (14, 0.42)) if kind in ("riff", "finale") or (kind == "lean" and k % 2) else ():
                    if s < free:
                        lace(at(s / 2), g, s % 6, 0.4 if s % 2 else -0.4)
                for s in range(0, 16, 2):
                    if s >= free:
                        break
                    if strong:
                        mid.hit(rides[s // 2 % 4], at(s / 2), 0.30 if s % 4 == 0 else 0.17, 0.42)
                    else:
                        y = wide[k % 3] if s == 14 and k % 2 else shut[s // 2 % 7]
                        mid.hit(y, at(s / 2), (0.42 if s % 4 == 0 else 0.29) + 0.08 * top[s], -0.38)
                        if top[s + 1] > 0.3 and kind == "drive":
                            mid.hit(shut[(s + 3) % 7], at((s + 1) / 2), 0.15, -0.38)
                if k and (k % 4 == 0 or kind in ("riff", "finale") and k % 2 == 0):
                    splash(t0, 0.66 if strong else 0.55, k // 2 % 2)
                if text:
                    fill(t0, text, 0.72, 1.08)
    return low.x, mid.x, square(room.x)


def tracks(src):
    """The recording, which makes room for the drums, and the drums."""
    mix.tune(E, FIRST, BARS, SECTIONS, drums)
    whole = mix.load(src)
    n, s, k = int(round(BARS * BAR * SR)), int(round(FIRST * SR)), int(0.020 * SR)
    hits = mix.split(whole)
    w = np.linspace(0, np.pi / 2, k)[:, None]

    def loop(x):                                                                          # the end glides into what comes before the start
        y = x[s:s + n].copy()
        y[-k:] = y[-k:] * np.cos(w) + x[s - k:s] * np.sin(w)
        return y

    unit = 10 ** (db(whole[s:s + n]) / 20)
    song, hits = loop(whole) / unit, loop(hits) / unit
    low, mid, wet = drums(n, True, *mix.played(hits))

    # the recording: a little less boom, a little more air; its own drums with a sharper attack on top
    song = curve(song, [(24, -24), (36, -5), (55, -0.5), (90, 0), (220, -1.5), (420, -1), (1000, 0), (3000, 1.0), (8000, 2.5), (14000, 3.0), (20000, 1)], True)
    own = mix.sharpen(curve(hits, [(70, -40), (130, -8), (200, 0), (900, 0), (4000, 1.5), (10000, 2.5), (20000, 0)], True), 1.2)
    own *= 1 / 10 ** (db(own) / 20)

    def push(x, release):                                                                 # 0..1, a moment early
        e = follow(x, 2, release)
        return np.roll(np.clip(e / np.percentile(e, 98), 0, 1), -int(0.012 * SR))[:, None]
    foot, hand = push(low, 55), push(mid, 45)
    deep = curve(song, [(90, 0), (150, -3), (260, -18), (500, -60)], True)
    music = 0.118 * ((song - deep) * (1 - 0.24 * hand) + deep * (1 - 0.60 * foot))
    beat = 0.64 * (0.50 * low + 0.37 * mid + 0.075 * wet) + 0.022 * own
    beat = beat + 0.16 * np.tanh(compress(beat, -30, 5, 3, 90, 9.0))                      # a dense layer under the open one: the kit gets thicker, not only louder
    return music, beat


def main():
    src, out = sys.argv[1:3]
    music, beat = tracks(src)
    print("recording %.1f dB, drums %.1f dB RMS" % (db(music), db(beat)))
    y = music + beat
    y = curve(y, [(24, -30), (34, -6), (48, 0), (110, 0.5), (300, -0.8), (900, 0), (6000, 0.8), (12000, 1.2), (20000, 0)], True)
    y = compress(y, -11, 1.5, 15, 90, 0)
    y *= 10 ** ((LOUD - db(y)) / 20)
    y = np.where(np.abs(y) < 0.5, y, np.sign(y) * (0.5 + 0.55 * np.tanh((np.abs(y) - 0.5) / 0.55)))      # only the peaks are rounded
    y = mix.limit(y, 0.80)
    mix.save(out, y)
    print("%.4f s, %.1f dB RMS, peak %.2f" % (len(y) / SR, db(y), np.abs(y).max()))


if __name__ == "__main__":
    main()
