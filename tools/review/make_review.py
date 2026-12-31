"""Review material for all animations: Blender next to the drawn figure.

    python3 tools/review/make_review.py [video] [sheets]      (default: both)

Local only, uses the finished frames in build/frames/ (tools/blender/build.py
render) and art/motion_test/ (drawn cells). Writes docs/abnahme/:

    abnahme.mp4        every animation twice at game speed, then at a quarter of
                       it; where a drawn version exists both run in step
    uebersicht.jpg     one key pose per animation
    seite_N_*.jpg      all frames of all animations, numbered as in the video
    README.md          table with status, dependencies and time in the video

A drawn animation counts as out of date when its outlines no longer match the
Blender frames (mean overlap below OUTDATED). The referee is shown as in the
game if tools/review/referee_cells.gd has written build/review/referee/.
"""
import functools
import json
import multiprocessing
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BLENDER = os.path.join(REPO, "build", "frames")
REFEREE = os.path.join(REPO, "build", "review", "referee")
DRAWN = os.path.join(REPO, "art", "motion_test")
OUT = os.path.join(REPO, "docs", "abnahme")
META = json.load(open(os.path.join(REPO, "assets", "karateka", "karateka.json")))["animations"]
AX, AY = 300, 510
FPS, SLOW = 20, 4
OUTDATED = 0.70

SECTIONS = [
    ("Grundbewegungen", ["idle", "walk_forward", "walk_backward"]),
    ("Schläge und Kopfstoß", ["punch_head", "turn_punch_head", "kneel_punch", "turn_punch_body", "headbutt"]),
    ("Tritte", ["front_kick", "high_kick", "low_kick", "spin_side_kick", "turn_high_kick", "pivot_kick",
                "pivot_kick_2", "leg_sweep"]),
    ("Sprünge und Überschläge", ["jump", "jump_kick", "split_kick", "somersault_forward", "somersault_backward",
                                 "flik_flak"]),
    ("Treffer und Stürze", ["hit_head", "fall_back", "fall_sweep", "lie_back", "get_up_back", "hit_body",
                            "fall_front", "lie_front", "get_up_front"]),
    ("Verbeugung und Schiedsrichter", ["stand", "bow", "ready", "stand_up", "ref_stand", "ref_half", "ref_full"]),
]
ORDER = [a for _, l in SECTIONS for a in l]
NO = {a: i + 1 for i, a in enumerate(ORDER)}
assert sorted(ORDER) == sorted(META), set(ORDER) ^ set(META)

# Animations that use the same poses in tools/blender/kk_moves.py or have to
# join up. (short name, what they share, members)
GROUPS = {
    "A": ("Tritthaltung", "gleiche Tritthaltung und gleicher Standfuß",
          ["front_kick", "high_kick", "low_kick", "spin_side_kick", "turn_high_kick", "pivot_kick", "pivot_kick_2"]),
    "B": ("Fauststoß zum Kopf", "gleicher Schlag", ["punch_head", "turn_punch_head"]),
    "C": ("Fauststoß zum Bauch", "gleicher Kniestand und Schlag", ["kneel_punch", "turn_punch_body"]),
    "D": ("Beginn der Drehung", "gleicher Beginn der Drehung",
          ["turn_punch_head", "turn_punch_body", "turn_high_kick"]),
    "E": ("Schritte", "gleiche Schrittfolge", ["walk_forward", "walk_backward"]),
    "F": ("Absprung und Landung", "gemeinsame Hocke und Landung",
          ["jump", "jump_kick", "split_kick", "somersault_forward", "somersault_backward", "flik_flak"]),
    "G": ("Sturz auf den Rücken", "gehen ineinander über",
          ["hit_head", "fall_back", "fall_sweep", "lie_back", "get_up_back"]),
    "H": ("Sturz auf den Bauch", "gehen ineinander über", ["hit_body", "fall_front", "lie_front", "get_up_front"]),
    "I": ("Stehen und Verbeugen", "gehen ineinander über", ["stand", "bow", "ready", "stand_up"]),
    "J": ("Schiedsrichter", "gleiche Haltung", ["ref_stand", "ref_half", "ref_full"]),
}
# what else to know: joins to one other animation, drawn cells taken from others
NOTES = {
    "idle": "Anfang und Ende fast aller Bewegungen. Eine neue Grundstellung betrifft alle.",
    "pivot_kick": "Beginnt im gehaltenen hohen Fußstoß (Nr. %d)." % NO["high_kick"],
    "pivot_kick_2": "Beginnt in der gehaltenen Halbdrehung (Nr. %d). Die gestreckte Haltung ist die Zeichnung aus Nr. %d."
                    % (NO["pivot_kick"], NO["turn_high_kick"]),
    "somersault_forward": "Zeichnung zusammengesetzt aus Nr. %d (15 Bilder) und Nr. %d (3 Bilder)."
                          % (NO["somersault_backward"], NO["jump"]),
    "somersault_backward": "Zeichnung: Bild 1 und 2 stammen aus Nr. %d. Nr. %d ist aus dieser hier gebaut."
                           % (NO["jump"], NO["somersault_forward"]),
    "jump": "Drei Zeichnungen stecken auch in Nr. %d, zwei in Nr. %d."
            % (NO["somersault_forward"], NO["somersault_backward"]),
    "flik_flak": "Motion-Transfer mehrfach gescheitert, bleibt wie entschieden bei Blender.",
    "leg_sweep": "Unabhängig von anderen Techniken.",
    "headbutt": "Unabhängig von anderen Techniken.",
}
BORROWED = {("somersault_backward", 0): ("jump", 0), ("somersault_backward", 1): ("jump", 1),
            **{("pivot_kick_2", i): ("turn_high_kick", 6) for i in (6, 7, 8)}}
KEY_POSE = {"walk_forward": 2, "walk_backward": 2, "jump": 7, "somersault_forward": 7, "somersault_backward": 7,
            "flik_flak": 7, "hit_head": 2, "hit_body": 3, "fall_back": 5, "fall_sweep": 5, "fall_front": 6,
            "get_up_back": 5, "get_up_front": 5, "bow": 7, "ready": 2, "stand_up": 2, "ref_half": 4, "ref_full": 4}

# what comes before and after in the game: (animation, frame, mirrored)
BEFORE = {"pivot_kick": ("high_kick", 7), "pivot_kick_2": ("pivot_kick", 8), "lie_back": None, "lie_front": None,
          "get_up_back": ("lie_back", 0), "get_up_front": ("lie_front", 0), "bow": ("stand", 0), "ready": ("stand", 0),
          "ref_half": ("ref_stand", 0), "ref_full": ("ref_stand", 0)}
AFTER = {"fall_back": ("lie_back", 0), "fall_sweep": ("lie_back", 0), "fall_front": ("lie_front", 0),
         "bow": ("stand", 0), "stand_up": ("stand", 0), "ref_half": ("ref_half", 4), "ref_full": ("ref_full", 4)}

BG, BAR, INK, DIM = (112, 124, 120), (27, 32, 36), (245, 245, 242), (168, 178, 182)
YELLOW, HIT = (255, 214, 92), (255, 150, 60)
STATUS = {
    "ok": ("GEZEICHNET: AKTUELL", (56, 142, 84)),
    "old": ("GEZEICHNET: VERALTET", (200, 52, 46)),
    "none": ("NOCH NICHT GEZEICHNET", (70, 110, 165)),
    "blender": ("BLEIBT IN BLENDER", (128, 88, 160)),
    "ref": ("SCHIEDSRICHTER, NUR BLENDER", (96, 100, 106)),
}


@functools.lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf" % ("-Bold" if bold else ""), size)


@functools.lru_cache(None)
def cell(look, anim, i):
    """600x580 RGBA picture or None."""
    if look == "drawn":
        a, k = BORROWED.get((anim, i), (anim, i))
        p = os.path.join(DRAWN, a, "%03d.png" % k)
    else:
        p = os.path.join(REFEREE, anim, "%03d.png" % i)
        if not os.path.exists(p):
            p = os.path.join(BLENDER, anim, "%03d.png" % i)
    return Image.open(p).convert("RGBA") if os.path.exists(p) else None


def overlap(anim):
    """Mean overlap of the drawn outlines with the Blender outlines, or None."""
    v = []
    for i in range(META[anim]["frames"]):
        d = cell("drawn", anim, i)
        if d is None:
            return None
        x, y = np.asarray(d)[..., 3] > 90, np.asarray(cell("blender", anim, i))[..., 3] > 90
        v.append((x & y).sum() / (x | y).sum())
    return float(np.mean(v))


def status(anim):
    if anim.startswith("ref_"):
        return "ref", None
    if anim == "flik_flak":
        return "blender", None
    o = overlap(anim)
    return ("none" if o is None else "old" if o < OUTDATED else "ok"), o


def links(anim):
    """[(letter, what is shared, numbers of the others)]"""
    return [(g, what, [NO[m] for m in l if m != anim]) for g, (_, what, l) in GROUPS.items() if anim in l]


def link_text(anim):
    return ["Gruppe %s, %s: Nr. %s" % (g, what, ", ".join(map(str, sorted(n)))) for g, what, n in links(anim)]


def hit_frames(anim):
    s = META[anim].get("strike")
    return set(range(s["from"], s["until"] + 1 if "until" in s else s["to"] + 1)) if s else set()


def badge(d, x, y, text, colour, size=26, right=False):
    f = font(size)
    w = d.textlength(text, font=f) + size
    if right:
        x -= w
    d.rounded_rectangle((x, y, x + w, y + size * 1.7), size * 0.35, fill=colour)
    d.text((x + size / 2, y + size * 0.85), text, font=f, fill=(255, 255, 255), anchor="lm")
    return w


# ---------------------------------------------------------------------------
# video
# ---------------------------------------------------------------------------
W, H, TOP, GROUND, FOOT = 1920, 1080, 120, 846, 910


def shots(anim):
    """One pass: before, frames, after, as (animation, frame, x, y, facing, own frame number or None)."""
    a = META[anim]
    n, turn = a["frames"], -1 if a["turn"] else 1
    travel, end = a["travel"] or [[0, 0]] * n, (a.get("end_travel") or [0, 0])[0]
    if a["loop"]:
        cycles = 3 if anim.startswith("walk") else 1
        return [], [(anim, i, travel[i][0] + c * end, 0, 1, i) for c in range(cycles) for i in range(n)], []
    b = BEFORE.get(anim, ("idle", 0))
    pre = (b[0], b[1], 0, 0, -1 if anim == "pivot_kick_2" else 1, None)
    e = AFTER.get(anim, ("idle", 0))
    post = (e[0], e[1], end, 0, turn, None)
    return [pre], [(anim, i, travel[i][0], travel[i][1], 1, i) for i in range(n)], [post]


def script(anim):
    """[(shot, repeats at 20 fps, mode)]"""
    pre, run, post = shots(anim)
    a = META[anim]
    r = round(FPS / a["fps"])
    if a["frames"] == 1:
        return [(run[0], 50, "Standbild")]
    out = []
    for k in range(2):
        mode = "Normalgeschwindigkeit"
        out += [(s, 14 if k == 0 else 7, mode) for s in pre] or ([(run[0], 10, mode)] if k == 0 else [])
        out += [(s, r, mode) for s in run]
        out += [(s, 8, mode) for s in post]
    mode = "Zeitlupe, 1/%d Tempo" % SLOW
    slow = run[:a["frames"]] if anim in ("idle", "lie_back", "lie_front") else run
    out += [(s, 10, mode) for s in pre]
    out += [(s, r * (SLOW if a["fps"] == FPS else 2), mode) for s in slow]
    return out + [(s, 14, mode) for s in post]


def slow_label(anim, mode):
    return mode if META[anim]["fps"] == FPS else mode.replace("1/%d" % SLOW, "1/2")


@functools.lru_cache(None)
def box(look, anim, i, facing):
    c = cell(look, anim, i)
    x0, y0, x1, y1 = c.getbbox()
    if facing < 0:
        x0, x1 = 600 - x1, 600 - x0
    return x0 - AX, y0 - AY, x1 - AX, y1 - AY


@functools.lru_cache(200)
def scaled(look, anim, i, facing, z):
    c = cell(look, anim, i)
    if facing < 0:
        c = ImageOps.mirror(c)          # the foot point is the middle of the cell
    c = Image.fromarray(np.asarray(c.convert("RGBa").resize((round(600 * z), round(580 * z)), Image.LANCZOS)), "RGBa")
    return c.convert("RGBA")


def stage(anim, looks, width):
    """Zoom and horizontal centre so that every shot fits into a panel."""
    b = []
    for s in {s for s, _, _ in script(anim)}:
        for look in looks:
            x0, y0, x1, y1 = box(look, s[0], s[1], s[4])
            b.append((x0 + s[2], y0 - s[3], x1 + s[2], y1 - s[3]))
    b = np.array(b)
    lo, hi = b.min(0), b.max(0)
    z = min(1.6, (width - 70) / (hi[2] - lo[0]), (GROUND - TOP - 62) / -lo[1])
    return round(float(z), 3), float(lo[0] + hi[2]) / 2


def backdrop(anim, st, ov, looks, z, mid):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    pw = W // len(looks)
    d.rectangle((0, GROUND - 6, W, FOOT), fill=(96, 107, 104))
    for p in range(len(looks)):
        cx = p * pw + pw / 2
        for k in range(-20, 21):                       # half a metre from mark to mark
            x = cx + (k * 100 - mid) * z
            if p * pw < x < (p + 1) * pw:
                d.line((x, GROUND + 34, x, GROUND + (54 if k else 60)), fill=(140, 152, 148), width=3)
    if len(looks) == 2:
        d.line((pw, TOP, pw, FOOT), fill=BAR, width=6)
        d.text((24, TOP + 16), "Blender (jetzt)", font=font(28), fill=INK)
        d.text((pw + 24, TOP + 16), "Gezeichnet (Higgsfield)", font=font(28), fill=INK)
        if st == "old":
            d.rectangle((pw + 3, TOP, W - 1, FOOT), outline=STATUS["old"][1], width=8)
            d.text((W - 26, TOP + 18), "zeigt noch die alte Haltung", font=font(26), fill=(255, 214, 208), anchor="ra")
    else:
        d.text((24, TOP + 16), "Blender", font=font(28), fill=INK)
    d.rectangle((0, 0, W, TOP), fill=BAR)
    d.text((26, 60), str(NO[anim]), font=font(64), fill=YELLOW, anchor="lm")
    d.text((130, 44), META[anim]["label"], font=font(42), fill=INK, anchor="lm")
    d.text((132, 92), "%s, %d Bilder" % (anim, META[anim]["frames"]), font=font(24, False), fill=DIM, anchor="lm")
    badge(d, W - 26, 18, *STATUS[st], size=26, right=True)
    if ov is not None:
        d.text((W - 28, 92), "Umrisse decken sich zu %d %%" % round(ov * 100), font=font(22, False), fill=DIM, anchor="rm")
    d.rectangle((0, FOOT, W, H), fill=BAR)
    y = 992
    for t in link_text(anim) + ([NOTES[anim]] if anim in NOTES else []):
        d.text((26, y), t, font=font(24, False), fill=YELLOW if t.startswith("Gruppe") else INK, anchor="lm")
        y += 34
    return im


def footer(im, anim, mode, k):
    d = ImageDraw.Draw(im)
    n = META[anim]["frames"]
    slow = mode.startswith("Zeitlupe")
    d.text((26, 946), slow_label(anim, mode), font=font(30), fill=(130, 205, 255) if slow else INK, anchor="lm")
    if n == 1:
        return
    x0, cw = 560, min(60, 1080 // n)
    for i in range(n):
        x = x0 + i * cw
        on = k == i
        d.rectangle((x, 930, x + cw - 5, 962), fill=INK if on else (62, 71, 77))
        if i in hit_frames(anim):
            d.rectangle((x, 966, x + cw - 5, 972), fill=HIT)
    d.text((x0 + n * cw + 16, 946), "Übergang" if k is None else "Bild %d von %d" % (k + 1, n), font=font(26), fill=INK, anchor="lm")


def segment(job):
    anim, path = job
    st, ov = status(anim)
    looks = ["blender", "drawn"] if st in ("ok", "old") else ["blender"]
    z, mid = stage(anim, looks, W // len(looks))
    base = backdrop(anim, st, ov, looks, z, mid)
    ff = encoder(path)
    n, cache = 0, {}
    for shot, reps, mode in script(anim):
        if (shot, mode) not in cache:
            im = base.copy()
            pw = W // len(looks)
            for p, look in enumerate(looks):
                a, i, x, y, facing, _ = shot
                c = scaled(look, a, i, facing, z)
                im.paste(c, (round(p * pw + pw / 2 + (x - mid - AX) * z), round(GROUND + 24 - (AY + y) * z)), c)
            footer(im, anim, mode, shot[5])
            cache[shot, mode] = im.tobytes()
        for _ in range(reps):
            ff.stdin.write(cache[shot, mode])
        n += reps
    ff.stdin.close()
    assert ff.wait() == 0
    return anim, n


def encoder(path):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-threads", "1",
                             "-pix_fmt", "yuv420p", "-video_track_timescale", "10240", path], stdin=subprocess.PIPE)


def intro(path, states):
    im = Image.new("RGB", (W, H), BAR)
    d = ImageDraw.Draw(im)
    d.text((120, 130), "Abnahme aller Bewegungen", font=font(64), fill=INK, anchor="lm")
    d.text((120, 205), "38 Animationen: zweimal Normalgeschwindigkeit, dann Zeitlupe", font=font(34, False), fill=DIM, anchor="lm")
    y = 300
    for k, what in (("ok", "Zeichnung passt zur Blender-Bewegung"), ("old", "Zeichnung zeigt noch die alte Haltung"),
                    ("none", "Motion-Transfer steht noch aus"), ("blender", "nur der Flik-Flak"),
                    ("ref", "keine Übertragung geplant")):
        badge(d, 120, y, *STATUS[k], size=30)
        d.text((820, y + 26), "%2d ×   %s" % (sum(s == k for s, _ in states.values()), what), font=font(32, False), fill=INK, anchor="lm")
        y += 84
    y += 24
    d.text((120, y), "Gruppe A bis J", font=font(34), fill=YELLOW, anchor="lm")
    d.text((820, y), "Animationen, die voneinander abhängen, mit ihren Nummern", font=font(32, False), fill=INK, anchor="lm")
    d.rectangle((120, y + 66, 400, y + 76), fill=HIT)
    d.text((820, y + 70), "Bilder, in denen ein Treffer zählt", font=font(32, False), fill=INK, anchor="lm")
    ff = encoder(path)
    for _ in range(100):
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0
    return 100


def lengths():
    """Start of every animation in the video, in seconds."""
    t, out = 100, {}
    for a in ORDER:
        out[a] = t / FPS
        t += sum(r for _, r, _ in script(a))
    return out, t / FPS


def clock(t):
    return "%d:%02d" % (int(t) // 60, int(t) % 60)


def video(pool, states):
    d = tempfile.mkdtemp()
    part = {a: os.path.join(d, "%02d.mp4" % NO[a]) for a in ORDER}
    intro(os.path.join(d, "00.mp4"), states)
    big = sorted(ORDER, key=lambda a: -META[a]["frames"])
    done = dict(pool.imap_unordered(segment, [(a, part[a]) for a in big]))
    start, total = lengths()
    with open(os.path.join(d, "list.txt"), "w") as f:
        f.write("".join("file '%s'\n" % p for p in [os.path.join(d, "00.mp4")] + [part[a] for a in ORDER]))
    with open(os.path.join(d, "meta.txt"), "w") as f:
        f.write(";FFMETADATA1\ntitle=Abnahme aller Bewegungen\n")
        for a in ORDER:
            f.write("[CHAPTER]\nTIMEBASE=1/%d\nSTART=%d\nEND=%d\ntitle=%d %s\n"
                    % (FPS, round(start[a] * FPS), round(start[a] * FPS) + done[a], NO[a], META[a]["label"]))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(d, "list.txt"),
                    "-i", os.path.join(d, "meta.txt"), "-map_metadata", "1", "-map", "0:v", "-c", "copy",
                    "-movflags", "+faststart", os.path.join(OUT, "abnahme.mp4")], check=True)
    print("abnahme.mp4: %s, %.1f MB" % (clock(total), os.path.getsize(os.path.join(OUT, "abnahme.mp4")) / 1e6))


# ---------------------------------------------------------------------------
# pictures
# ---------------------------------------------------------------------------
def put(im, c, crop, rect, z):
    """Paste the part `crop` of a cell into rect (x, y, w, h), standing on its lower edge."""
    c = c.crop(crop)
    c = c.convert("RGBa").resize((max(1, round(c.width * z)), max(1, round(c.height * z))), Image.LANCZOS).convert("RGBA")
    x, y, w, h = rect
    im.paste(c, (round(x + (w - c.width) / 2), round(y + h - c.height)), c)


def wrap(d, text, f, width):
    out, line = [], ""
    for w in text.split():
        if line and d.textlength(line + " " + w, font=f) > width:
            out.append(line); line = w
        else:
            line = (line + " " + w).strip()
    return out + [line]


def overview(states, start):
    cols, tw, th, pad = 5, 590, 372, 14
    rows = sum(-(-len(l) // cols) for _, l in SECTIONS)
    im = Image.new("RGB", (cols * (tw + pad) + pad, 210 + rows * (th + pad) + 74 * len(SECTIONS) + 110 + 38 * len(GROUPS)), BAR)
    d = ImageDraw.Draw(im)
    d.text((24, 52), "Alle 38 Bewegungen: links Blender, rechts die Zeichnung", font=font(44), fill=INK, anchor="lm")
    x = 24
    for k in STATUS:
        x += badge(d, x, 96, "%s: %d" % (STATUS[k][0], sum(s == k for s, _ in states.values())), STATUS[k][1], size=25) + 16
    d.text((24, 172), "Gelbe Buchstaben: Gruppen, die voneinander abhängen. Uhrzeit: Stelle im Video abnahme.mp4.",
           font=font(26, False), fill=DIM, anchor="lm")
    y = 210
    for name, l in SECTIONS:
        d.text((24, y + 40), name, font=font(34), fill=YELLOW, anchor="lm")
        y += 74
        for i, a in enumerate(l):
            tx, ty = pad + (i % cols) * (tw + pad), y + (i // cols) * (th + pad)
            st, _ = states[a]
            d.rectangle((tx, ty, tx + tw, ty + th), fill=BG)
            d.rectangle((tx, ty, tx + tw, ty + 12), fill=STATUS[st][1])
            f = font(23)
            while d.textlength(META[a]["label"], font=f) > tw - 160:
                f = font(f.size - 1)
            d.text((tx + 12, ty + 36), str(NO[a]), font=font(32), fill=YELLOW, anchor="lm")
            d.text((tx + 66, ty + 36), META[a]["label"], font=f, fill=INK, anchor="lm")
            d.text((tx + tw - 12, ty + 36), clock(start[a]), font=font(22, False), fill=INK, anchor="rm")
            s = META[a].get("strike")
            k = s["until"] if s and "until" in s else s["to"] if s else KEY_POSE.get(a, 0)
            looks = ["blender", "drawn"] if st in ("ok", "old") else ["blender"]
            bs = [cell(v, a, k).getbbox() for v in looks]
            crop = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
            w = tw / len(looks)
            z = min(0.72, (w - 16) / (crop[2] - crop[0]), (th - 120) / (crop[3] - crop[1]))
            for p, v in enumerate(looks):
                put(im, cell(v, a, k), crop, (tx + p * w, ty + 66, w, th - 112), z)
            t = STATUS[st][0].replace("GEZEICHNET: ", "ZEICHNUNG ")
            d.text((tx + 12, ty + th - 22), t, font=font(19), fill=(255, 226, 220) if st == "old" else INK, anchor="lm")
            g = " ".join(v[0] for v in links(a))
            d.text((tx + tw - 12, ty + th - 22), g, font=font(28), fill=YELLOW, anchor="rm")
            if st == "old":
                d.rectangle((tx, ty, tx + tw, ty + th), outline=STATUS["old"][1], width=7)
        y += -(-len(l) // cols) * (th + pad)
    d.text((24, y + 44), "Gruppen: Ändert sich eine Bewegung, müssen die anderen mitgeprüft werden", font=font(34), fill=YELLOW, anchor="lm")
    y += 92
    for g, (n, what, l) in GROUPS.items():
        d.text((30, y), g, font=font(28), fill=YELLOW, anchor="lm")
        d.text((84, y), "%s (%s): Nr. %s" % (n, what, ", ".join(str(v) for v in sorted(NO[m] for m in l))),
               font=font(26, False), fill=INK, anchor="lm")
        y += 38
    im.save(os.path.join(OUT, "uebersicht.jpg"), quality=88)
    print("uebersicht.jpg", im.size)


def page(job):
    no, name, l, states, start = job
    left, fw, fh = 520, 148, 176
    most = max(META[a]["frames"] for a in l)
    plan, y = [], 112
    for a in l:
        looks = 2 if states[a][0] in ("ok", "old") else 1
        h = max(looks * fh + 44, 250 + 27 * 3 * (len(links(a)) + (a in NOTES)) // 2)
        plan.append((a, y, h)); y += h + 14
    width = left + max(most, 8) * fw + 20
    im = Image.new("RGB", (width, y), BAR)
    d = ImageDraw.Draw(im)
    d.text((24, 46), "Seite %d: %s" % (no, name), font=font(42), fill=INK, anchor="lm")
    d.rectangle((26, 82, 86, 90), fill=HIT)
    d.text((100, 86), "Bilder, in denen ein Treffer zählt", font=font(22, False), fill=DIM, anchor="lm")
    file = "seite_%d_%s.jpg" % (no, name.split()[0].lower().replace("ä", "ae").replace("ü", "ue"))
    for a, y, h in plan:
        st, ov = states[a]
        d.rectangle((0, y, width, y + h), fill=BG)
        d.rectangle((0, y, left - 14, y + h), fill=(44, 51, 56))
        d.rectangle((0, y, 12, y + h), fill=STATUS[st][1])
        d.text((28, y + 36), str(NO[a]), font=font(40), fill=YELLOW, anchor="lm")
        ty = y + 26
        for t in wrap(d, META[a]["label"], font(25), left - 120):
            d.text((92, ty), t, font=font(25), fill=INK, anchor="lm"); ty += 32
        d.text((92, ty), "%s, Video %s" % (a, clock(start[a])), font=font(19, False), fill=DIM, anchor="lm")
        ty += 22
        badge(d, 28, ty, *STATUS[st], size=19)
        ty += 54
        for t in link_text(a) + ([NOTES[a]] if a in NOTES else []):
            for line in wrap(d, t, font(19, False), left - 60):
                d.text((28, ty), line, font=font(19, False), fill=YELLOW if t.startswith("Gruppe") else INK, anchor="lm"); ty += 25
        assert ty < y + h + 14, (a, "text too long")
        looks = ["blender", "drawn"] if st in ("ok", "old") else ["blender"]
        n = META[a]["frames"]
        bs = [cell(v, a, i).getbbox() for v in looks for i in range(n)]
        crop = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
        z = min(0.46, (fw - 6) / (crop[2] - crop[0]), (fh - 8) / (crop[3] - crop[1]))
        for i in range(n):
            x = left + i * fw
            for p, v in enumerate(looks):
                put(im, cell(v, a, i), crop, (x, y + 34 + p * fh, fw, fh - 6), z)
            d.text((x + fw / 2, y + 18), str(i + 1), font=font(20), fill=INK, anchor="mm")
            if i in hit_frames(a):
                d.rectangle((x + 20, y + 30, x + fw - 20, y + 36), fill=HIT)
        if st == "old":
            d.rectangle((left - 8, y + 34 + fh, left + n * fw + 4, y + h - 4), outline=STATUS["old"][1], width=5)
    im.save(os.path.join(OUT, file), quality=86)
    return file, im.size


def table(states, start, pages):
    plain = {"ok": "aktuell", "old": "**veraltet**", "none": "fehlt noch", "blender": "bleibt Blender", "ref": "nicht geplant"}
    s = ["# Abnahme aller Bewegungen", "",
         "Alle 38 Animationen in Blender, daneben synchron die gezeichnete Fassung, wo es sie gibt.", "",
         "- [Video](abnahme.mp4): jede Bewegung zweimal in Normalgeschwindigkeit, dann in Zeitlupe (1/%d, Grundstellung und" % SLOW,
         "  Liegen 1/2), mit Kapiteln", "- [Übersicht](uebersicht.jpg): eine Schlüsselpose je Bewegung",
         "- Alle Einzelbilder: " + ", ".join("[%s](%s)" % (n, f) for (n, _), f in zip(SECTIONS, pages)), "",
         "Nummern und Bildnummern sind in Video, Bildern und Tabelle dieselben. „Veraltet“ heißt: Die Umrisse der",
         "Zeichnung decken sich im Mittel zu weniger als %d %% mit den heutigen Blender-Bildern." % (OUTDATED * 100), ""]
    for name, l in SECTIONS:
        s += ["## " + name, "", "| Nr. | Bewegung | Zeichnung | Umrisse | Gruppe | Video | Hinweis |", "|---|---|---|---|---|---|---|"]
        for a in l:
            st, ov = states[a]
            s.append("| %d | %s (`%s`) | %s | %s | %s | %s | %s |" % (
                NO[a], META[a]["label"], a, plain[st], "–" if ov is None else "%d %%" % round(ov * 100),
                ", ".join(v[0] for v in links(a)) or "–", clock(start[a]), NOTES.get(a, "")))
        s.append("")
    s += ["## Gruppen", "", "Ändert sich in einer Gruppe eine Bewegung, müssen die anderen mitgeprüft werden.", "",
          "| Gruppe | Zusammenhang | Nummern |", "|---|---|---|"]
    s += ["| %s | %s: %s | %s |" % (g, n, what, ", ".join(str(v) for v in sorted(NO[m] for m in l))) for g, (n, what, l) in GROUPS.items()]
    s += ["", "## Neu erzeugen", "", "```bash",
          "xvfb-run -a godot --path . --rendering-driver opengl3 -s tools/review/referee_cells.gd -- $PWD/build/review/referee",
          "python3 tools/review/make_review.py", "```", ""]
    open(os.path.join(OUT, "README.md"), "w").write("\n".join(s))


def main():
    what = sys.argv[1:] or ["video", "sheets"]
    os.makedirs(OUT, exist_ok=True)
    with multiprocessing.Pool(4) as pool:
        states = dict(zip(ORDER, pool.map(status, ORDER)))
        start, _ = lengths()
        for a in ORDER:
            print("%2d %-20s %-8s %s" % (NO[a], a, states[a][0], "" if states[a][1] is None else "%.2f" % states[a][1]))
        if "sheets" in what:
            jobs = [(i + 1, n, l, states, start) for i, (n, l) in enumerate(SECTIONS)]
            r = pool.map_async(page, jobs, chunksize=1)
            overview(states, start)
            pages = [f for f, size in r.get() if print(f, size) is None]
            table(states, start, pages)
        if "video" in what:
            video(pool, states)


if __name__ == "__main__":
    main()
