"""Harder drums for the title theme, with the tools of flamenco_mix.py and the
rock kit of sydney_mix.py. Along with the recorded drums plays a hard kit (kick
with double strokes, fat snare in a tiled room, toms, cymbals), and around it the
drums of a dojo: a big barrel drum, a small tightly laced one and its wooden rim.
All added sounds are synthesised here, no samples.

    python3 -I tools/music/theme_mix.py IN.wav OUT.wav [--soft]

IN.wav: 44.1 kHz stereo, 16 bit. The recording runs at exactly 143 bpm in 4/4,
kick on 1, 2+ and 3+, snare on 2 and 4. Its first nine bars are the intro and
play once. After bar 97 comes a second part that keeps changing its speed; it is
left out. Instead the game jumps from there back to bar 9 (loop_offset in the
.import file of the finished .ogg, printed at the end): the eight bars without
drums before it then swell into the main part again.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamenco_mix as mix  # noqa: E402
import sydney_mix as kit  # noqa: E402
from flamenco_mix import SR, T, Track, band, boom, curve, db, noise, square  # noqa: E402

E = 60 / 286
BAR = 8 * E
FIRST = 0.1258                                       # first downbeat
BACK, END = 9, 97                                    # the loop, in bars
LOUD = -14.0                                         # dB RMS of the main part, before the last limiter
SECTIONS = [(0, 5, "intro"), (5, 9, "swell"), (9, 10, "lead"), (10, 18, "drive"), (18, 26, "drive"), (26, 28, "gap"), (28, 34, "full"), (34, 44, "lean"), (44, 52, "drive"),
            (52, 60, "calm"), (60, 69, "full"), (69, 70, "stop"), (70, 78, "finale"), (78, 87, "finale"), (87, 89, "end"), (89, 93, "still"), (93, 97, "swell"), (97, 99, "off")]
R = np.random.default_rng(83)


# --- instruments (mono, start at the attack) ---------------------------------
def barrel(k=1.0):
    """Big barrel drum, as wide as a man is tall: the skin sags after the stroke."""
    t = T(1.1)
    turn = 2 * np.pi * np.cumsum(61 * (1 + 0.42 * np.exp(-t / 0.030))) / SR
    y = np.sin(turn) * np.exp(-t / 0.26) + 0.55 * np.sin(1.52 * turn + 0.4) * np.exp(-t / 0.15) + 0.34 * np.sin(2.31 * turn + 1.1) * np.exp(-t / 0.09)
    y += 0.16 * np.sin(3.60 * turn) * np.exp(-t / 0.05)
    y = np.tanh(1.9 * y)
    y += 0.75 * band(noise(1.1), 220, 1500) * np.exp(-t / 0.014) + 0.55 * band(noise(1.1), 1800, 6500) * np.exp(-t / 0.0045)      # stick on leather
    return y * k * np.minimum(1, (1.1 - t) / 0.1)


def laced(k=1.0):
    """Small drum, laced so tight that it cracks."""
    t = T(0.20)
    turn = 2 * np.pi * np.cumsum(418 * (1 + 0.07 * np.exp(-t / 0.005))) / SR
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
    y = y + 0.55 * np.sin(2 * np.pi * (168 * t + 1.1 * (1 - np.exp(-t / 0.012)))) * np.exp(-t / 0.085)
    y = y + 0.95 * band(noise(0.6)[:len(y)], 2200, 12500) * (np.exp(-t / 0.010) + 0.38 * np.exp(-t / 0.095))
    return np.tanh(1.25 * y)


# fills of one bar in sixteenths: s = snare, 1 2 3 = toms from high to low, b = barrel, l = laced drum, x = all together
FILLS = {"lead": "x..x..x.ssss1123", "a": "........ssl.1123", "b": "....s.ss11222333", "c": "........x.x.ssss", "d": "x..x..x..x.ss123",
         "roll": "s.s.ssssssssssss", "toms": "1111222233333bbb"}


def drums(n, hard, tops, lows):
    low, mid, room = Track(n), Track(n), Track(n)
    K, B = kit.rock_kick(hard), [barrel() for _ in range(3)]
    snares = [fat_snare() for _ in range(6)]
    gates = [kit.tiled_room(s) for s in snares[:3]]
    small, wood = [laced() for _ in range(6)], [rim() for _ in range(4)]
    toms = [(kit.tom(138.0, 0.16), -0.5), (kit.tom(104.0, 0.20), 0.05), (kit.tom(69.0, 0.28), 0.55)]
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
        if kind in ("drive", "full", "finale", "lean"):
            splash(a * BAR, 1.0, a % 2)
            low.hit(boom(), a * BAR, 0.70)
            big(a * BAR, 0.95)
        if kind in ("full", "finale", "lead"):
            mid.hit(mix.reverse(), (a - 1) * BAR, 0.16)
        for bar in range(a, b):
            t0, k, last = bar * BAR, bar - a, bar == b - 1
            at = lambda e: t0 + e * E
            top, bot = tops[bar * 16:bar * 16 + 16], lows[bar * 16:bar * 16 + 16]
            if kind == "intro":                                                           # alone in the hall
                if k in (1, 3):
                    big(at(0), 0.62)
                if k >= 3:
                    big(at(0), 0.42), big(at(3), 0.22, 1)
            elif kind == "still":
                big(at(0), 0.50 if k else 0.8)
                big(at(3), 0.24, 1)
                if k >= 2:
                    mid.hit(wood[0], at(6), 0.20, 0.5), mid.hit(wood[1], at(7), 0.14, -0.5)
            elif kind == "swell":                                                         # bars 5 to 8 and 93 to 96 are the same, so the jump is not heard
                V = np.random.default_rng(40 + k)
                g = 0.34 + 0.20 * k
                big(at(0), 0.75 * g + 0.2), big(at(3), 0.6 * g, 1), big(at(5), 0.45 * g, 2)
                for s in range(16):
                    if s % 2 == 0 or k >= 2:
                        lace(at(s / 2), g * (1.0 if s % 4 == 0 else 0.62 if s % 2 == 0 else 0.44), s % 6, 0.34 if s % 4 < 2 else -0.34)
                if k >= 1:
                    for e in (0, 2, 4, 6):
                        foot(at(e), 0.45 + 0.13 * k)
                if k == 2:
                    for s in range(8, 16):
                        tap(at(s / 2), 0.16 + 0.025 * s, 3 + s % 3)
                if k == 3:
                    for s in range(16):
                        tap(at(s / 2), 0.26 + 0.035 * s, 3 + s % 3)
                        if s >= 12:
                            drum(at(s / 2), 2, 0.30 + 0.05 * (s - 12))
            elif kind == "lead":
                fill(t0, FILLS["lead"], 0.9, 1.1)
                splash(t0, 0.8, 1)
            elif kind == "gap":                                                           # the recording nearly stops: rims, then a fill
                for s in (0, 3, 6, 8, 11, 14):
                    mid.hit(wood[s % 4], at(s / 2), 0.34, 0.45 if s % 2 else -0.45)
                    room.hit(wood[s % 4], at(s / 2), 0.30)
                big(at(0), 0.8), big(at(4), 0.5, 1)
                if last:
                    fill(t0, FILLS["b"], 0.70, 1.05)
            elif kind == "stop":
                fill(t0, "x.......x.x.ssss", 1.0, 1.05)
                splash(t0, 0.9)
            elif kind == "end":                                                           # the last strokes, together with the recording
                for e, g in ((0, 1.0), (4, 1.1)):
                    fill(at(e), "x", g, g)
                    splash(at(e), 1.0, int(e > 0))
                if k == 0:
                    fill(t0, "............3333", 0.7, 1.0, 12)
                else:
                    low.hit(boom(), at(4), 1.0)
            elif kind == "calm":                                                          # half as fast: barrel and toms carry it
                big(at(0), 0.85), big(at(3), 0.45, 1), big(at(5), 0.55, 2)
                foot(at(0), 0.70)
                if k >= 4:
                    foot(at(3), 0.5), foot(at(5), 0.5)
                bang(at(4), 0.72 if k >= 4 else 0.55)
                for s, g in ((3, 0.34), (7, 0.28), (10, 0.36), (11, 0.24), (14, 0.42), (15, 0.34)):
                    lace(at(s / 2), g * (0.9 if k < 4 else 1.2), s % 6)
                if last:
                    fill(t0, FILLS["toms"], 0.55, 1.05, 4)
            elif kind != "off":                                                           # drive, lean, full, finale
                name = None if not last and k % 4 != 3 else "b" if last else ("a", "c", "a", "d")[bar // 4 % 4]
                if kind == "finale" and last:
                    name = "roll"
                text = FILLS[name] if name else ""
                free = next((i for i, c in enumerate(text) if c != "."), 16)               # the fill begins here
                strong = kind in ("full", "finale")
                feet = [(0, 1.0), (6, 0.92), (10, 0.90)]                                   # in sixteenths
                if kind == "drive":
                    feet += [(7, 0.55)] if k % 2 else [(14, 0.60)]
                if strong:
                    feet += [(3, 0.58), (14, 0.72), (15, 0.60)] if k % 2 else [(7, 0.60), (11, 0.62)]
                if kind == "finale" and k % 4 in (1, 2):                                   # both feet
                    feet = [(s, 0.95 if s % 4 == 0 else 0.80 if s % 2 == 0 else 0.66) for s in range(16) if s not in (4, 12)]
                for s, g in feet:
                    if s < max(free, 1):
                        foot(at(s / 2), g * (0.90 + 0.10 * bot[s]))
                for s in (4, 12):
                    if s < free:
                        bang(at(s / 2), 1.06 if strong else 0.98, bar % 3)
                for s, g in ((3, 0.14), (7, 0.18), (9, 0.16), (15, 0.20)):                 # ghost notes
                    if s < free and kind != "lean":
                        tap(at(s / 2), g, 3 + s % 3)
                for s, g in ((0, 0.60), (6, 0.52), (10, 0.44)) if strong or k % 4 == 0 else ():
                    if s < free and (s or k):
                        big(at(s / 2), g, s % 3)
                for s, g in ((2, 0.5), (3, 0.4), (8, 0.5), (9, 0.35), (13, 0.5), (14, 0.42)) if kind == "finale" or (kind == "lean" and k % 2) else ():
                    if s < free:
                        lace(at(s / 2), g, s % 6, 0.4 if s % 2 else -0.4)
                for s in range(0, 16, 2):
                    if s >= free:
                        break
                    if strong:
                        mid.hit(rides[s // 2 % 4], at(s / 2), 0.40 if s % 4 == 0 else 0.24, 0.42)
                    else:
                        y = wide[k % 3] if s == 14 and k % 2 else shut[s // 2 % 7]
                        mid.hit(y, at(s / 2), (0.42 if s % 4 == 0 else 0.29) + 0.08 * top[s], -0.38)
                        if top[s + 1] > 0.3 and kind == "drive":
                            mid.hit(shut[(s + 3) % 7], at((s + 1) / 2), 0.15, -0.38)
                if k and (k % 4 == 0 or kind == "finale" and k % 2 == 0):
                    splash(t0, 0.80 if strong else 0.6, k // 2 % 2)
                if text:
                    fill(t0, text, 0.72, 1.08)
    return low.x, mid.x, square(room.x)


def main():
    src, out = sys.argv[1:3]
    args = sys.argv
    if "--soft" not in args:
        args.append("--hard")
    kinds = [(a, b, "calm" if k == "off" else "full") for a, b, k in SECTIONS]                # the recording keeps its own dynamics
    mix.tune(E, FIRST, SECTIONS[-1][1], kinds, drums, gains=(1.35, 0.90, 1))
    mix.main()
    y = mix.load(out)
    a, b, k = (int(round(t * SR)) for t in (BACK * BAR, END * BAR, 0.030))
    w = np.linspace(0, 1, k)[:, None]
    y = y[:b].copy()
    y[-k:] = y[-k:] * np.cos(w * np.pi / 2) ** 2 + y[a - k:a] * np.sin(w * np.pi / 2) ** 2
    y = curve(y, [(24, -20), (34, 0), (3000, 0), (9000, 1.0), (14000, 2.0), (18000, 0)])
    s = slice(int(10 * BAR * SR), int(88 * BAR * SR))
    y *= 10 ** (LOUD / 20) / 10 ** (db(y[s]) / 20)
    y = mix.limit(y, 0.86)
    y[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
    mix.save(out, y)
    print("%.3f s, loop from %.6f s, main part %.1f dB RMS, peak %.2f" % (len(y) / SR, a / SR, db(y[s]), np.abs(y).max()))


if __name__ == "__main__":
    main()
