"""Heads of the opponents for the drawn look.

    pip install opencv-python-headless
    python tools/blender/head_pose.py            (once, needs bpy)
    python tools/characters/drawn_heads.py       (about half a minute)

All drawn frames show the player's figure. The character sheets show the head
of every figure from four sides. This finds for every drawn frame which view of
the player's head it shows and where (place, turn), takes the player's head
away and cuts the heads of the opponents out of their sheets, brought to the
same size and place as the player's. The game puts one on the other
(scripts/drawn_head.gd).

Reads  art/motion_test/, art/characters/sheets/, build/head_pose.json,
       art/characters/head_marks.json   eye or ear, chin, nape and cut line of
                                        every head, measured by hand in a cut-out
                                        of the sheet at 2720 px width; `at` is
                                        its corner, `loose` boxes with hair below
                                        the cut line, `solid` boxes with white
                                        highlights, `tail` a ponytail
       data/opponents.json              look.face = which figure an opponent is
       data/fighters.json               the same for figures that only the players have
Writes assets/heads_drawn/faces.png     heads and ponytails, all figures
       assets/heads_drawn/bodies.png    per frame: the surroundings of the head
                                        without it, and what is in front of it
       assets/heads_drawn/heads.json
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "motion_test"))
import pack_drawn  # noqa: E402

SHEETS = os.path.join(REPO, "art", "characters", "sheets")
OUT = os.path.join(REPO, "assets", "heads_drawn")
MARKS = json.load(open(os.path.join(REPO, "art", "characters", "head_marks.json")))
META = json.load(open(os.path.join(REPO, "assets", "karateka", "karateka.json")))
VIEWS = ("front", "quarter", "side", "back")
SHEET_W = 2720
SIDE, BELOW, CROP = 70, 90, (330, 380)          # room around the measured cut-out, its size
ORIGIN, CANVAS = (100, 40), (540, 540)          # corner of the player's cut-out on the common canvas
UNIT = 0.2414                                   # sheet pixel -> sprite pixel, from the height of the figure
SIZE = {"side": 1.05, "quarter": 1.05, "front": 1.07, "back": 1.02}     # the drawn heads are a little larger
LEAN = {"side": -10.0, "quarter": -4.0, "front": 0.0, "back": 0.0}      # and look up a little more than the rig
STORE = 0.5                                     # scale of faces.png against the sheet
HB = 44                                         # half the box around the head in a frame
BEHIND = 88                                     # so many pixels hidden by cloth: the head is behind a shoulder
HAND_IN_FRONT = {("fall_back", 2)}
OVER_SHOULDER = {("pivot_kick", i) for i in range(3, 11)}       # looks back at the target: profile, not back of the head
BEFORE_TRUNK = {("leg_sweep", i) for i in range(3, 9)}          # bent forward: behind the head is the jacket, not the scenery
# colours of loose hair and of the cloth next to it
HAIR = {"opp05": lambda f: (lum(f) < 70) & (f[..., 2] - f[..., 0] < 38),
        "opp03": lambda f: (lum(f) < 52) & (f[..., 2] - f[..., 0] < 20),
        "opp29": lambda f: (f[..., 0] - f[..., 2] > 24) & (f[..., 0] > 90),
        "opp10": lambda f: lum(f) < 50,
        "opp32": lambda f: f[..., 0] - f[..., 1] > 30,
        "opp01": lambda f: (f[..., 0] - f[..., 2] > 24) & (f[..., 0] > 70),
        "opp06": lambda f: lum(f) < 110,
        "mona": lambda f: (lum(f) < 70) & (f[..., 1] - f[..., 0] < 10)}
CLOTH = {"opp05": lambda f: f[..., 2] - f[..., 0] > 30, "opp03": lambda f: f[..., 2] - f[..., 0] > 22,
         "opp10": lambda f: lum(f) > 58, "mona": lambda f: f[..., 1] - f[..., 0] > 13}
WHITE_HAIR = {"opp07"}
EVEN = {"opp10": 40}                            # brightness of the grey jacket next to the dreads


def lum(f):
    return f @ np.array([0.30, 0.59, 0.11], np.float32)


def warmth(f):
    return (f[..., 0] - f[..., 2]) / np.maximum(f.max(-1), 1)


def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def blur(a, s):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)


def above(shape, line, dx=0, dy=0):
    """Mask of everything above a line that goes on level at both ends."""
    h, w = shape
    p = [(x + dx, y + dy) for x, y in line]
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.array([(-w, -h), (2 * w, -h), (2 * w, p[-1][1]), *p[::-1], (-w, p[0][1])]).round().astype(np.int32)], 1)
    return m


# --- heads from the sheets ---------------------------------------------------
def cutouts(who):
    """view -> picture around the head, wider than the measured one."""
    im = Image.open(os.path.join(SHEETS, MARKS[who]["sheet"])).convert("RGB")
    im = np.asarray(im.resize((SHEET_W, round(im.height * SHEET_W / im.width)), Image.LANCZOS))
    big = cv2.copyMakeBorder(im, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    out = {}
    for v in VIEWS:
        x, y = MARKS[who][v]["at"]
        p = big[y + 100:y + 100 + CROP[1] + BELOW, x + 100 - SIDE:x + 100 + CROP[0] + SIDE]
        out[v] = p[:, ::-1].copy() if MARKS[who][v].get("flip") else p.copy()
    return out


def ink(rgb, holes=0, loose=(), solid=()):
    """Coverage of a drawing on white paper. holes = size from which paper that
    shows inside the drawing counts, e.g. between ponytail and neck; 0 = none.
    In the boxes `loose` (hair) every speck of paper counts, in the boxes `solid`
    none: there it is a highlight of the hair."""
    f = rgb.astype(np.int32)
    white = ((f.min(-1) > 226) & (f.max(-1) - f.min(-1) < 14)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    paper = set(np.unique(np.concatenate([lab[0], lab[:260, 0], lab[:260, -1]]))) - {0}
    if holes:
        paper |= {k for k in range(1, n) if st[k][4] > holes}
    for x0, y0, x1, y1 in solid:
        paper -= {k for k in range(1, n) if x0 + SIDE <= st[k][0] and st[k][0] + st[k][2] <= x1 + SIDE and y0 <= st[k][1] and st[k][1] + st[k][3] <= y1}
    for x0, y0, x1, y1 in loose:
        paper |= {k for k in np.unique(lab[max(y0, 0):y1, max(x0 + SIDE, 0):x1 + SIDE]) if 0 < k and 6 < st[k][4]}
    return np.clip((blur(1 - np.isin(lab, list(paper)).astype(np.float32), 0.8) - 0.35) / 0.5, 0, 1)


def without_paper(rgb, a):
    """The edge pixels of dark hair have mixed with the white paper and would
    shine on a dark stage: take the white out. What a pixel should look like is
    shown by the darkest one next to it that lies deeper in the drawing."""
    f = rgb.astype(np.float32)
    depth = cv2.distanceTransform((a > 0.02).astype(np.uint8), cv2.DIST_L2, 5)
    out, cover = f.copy(), a.copy()
    for d in range(1, 8):
        ring = (depth >= d - 0.5) & (depth < d + 0.5)
        deeper = np.where((depth >= d - 0.5)[..., None], f, 255.0)
        pure = cv2.erode(deeper, disk(4))
        dark = np.clip((215 - lum(pure)) / 60, 0, 1)
        c = np.clip((255 - lum(f)) / np.maximum(255 - lum(pure), 1), 0, 1)
        c = np.where(c > 0.93, 1.0, c)
        w = (dark * ring)[..., None]
        mixed = pure * (1 - c[..., None]) + np.minimum(f, 255) * c[..., None]
        out = out * (1 - w) + mixed * w
        cover = cover * (1 - w[..., 0]) + np.minimum(c ** 1.3, a if d < 2 else 1.0) * w[..., 0]
    return out, cover


def head(who):
    """Head and ponytail for each view on the common canvas, in the place of the
    player's head. Returns pictures, position of the hair ties, tone of the skin."""
    marks, ref = MARKS[who], MARKS["player"]
    size = lambda m: m["front"]["chin"][1] - m["front"]["eye"][1]
    s = float(np.clip((size(ref) / size(marks)) ** 0.6, 0.90, 1.06))
    pics, ties, skin = {}, {}, None
    for v, p in cutouts(who).items():
        k, f = marks[v], p.astype(np.float32)
        a = ink(p, 25 if v == "back" and who not in WHITE_HAIR else 90 if any("tail" in marks[w] for w in VIEWS) else 0,
                k.get("loose", ()) if who not in WHITE_HAIR else (), k.get("solid", ()))
        shown, a = without_paper(p, a)
        m = above(a.shape, k["cut"], SIDE)
        loose = np.zeros_like(m)
        if "loose" in k:
            box = np.zeros_like(m)
            for x0, y0, x1, y1 in k["loose"]:
                cv2.rectangle(box, (x0 + SIDE, y0), (x1 + SIDE, y1), 1, -1)
            hair = (HAIR[who](f) & (a > 0.4)).astype(np.uint8)
            hair = cv2.morphologyEx(cv2.morphologyEx(hair, cv2.MORPH_CLOSE, disk(3)), cv2.MORPH_OPEN, disk(4)) & (box | m)
            lab = cv2.connectedComponents(hair)[1]
            grown = set(np.unique(lab[(cv2.dilate(m, disk(3)) & box) > 0])) - {0}       # it hangs down from the head
            loose = cv2.dilate(np.isin(lab, list(grown)).astype(np.uint8), disk(2)) & box
            if who in CLOTH:
                bad = cv2.morphologyEx(CLOTH[who](cv2.GaussianBlur(f, (0, 0), 1.2)).astype(np.uint8), cv2.MORPH_OPEN, disk(1))
                loose = cv2.morphologyEx(loose & (1 - cv2.dilate(bad, disk(1))), cv2.MORPH_OPEN, disk(3))
                n, lab, st, _ = cv2.connectedComponentsWithStats(loose)
                loose = np.isin(lab, [j for j in range(1, n) if st[j][4] > 250]).astype(np.uint8)
        # the skin fades out just above the cut line, hair goes on across it
        a = a * np.maximum(np.clip((blur(m, 4.0) - 0.5) * 2, 0, 1), blur(loose | (cv2.dilate(loose, disk(8)) & m), 0.8))
        a[-14:] *= np.linspace(1, 0, 14, dtype=np.float32)[:, None]
        pairs = [(np.array(ref[v][n], float), np.array(k[n], float)) for n in ("eye", "chin", "nape") if n in k and n in ref[v]]
        t = np.mean([b0 - s * b1 for b0, b1 in pairs], axis=0) + ORIGIN - (s * SIDE, 0)

        def place(cover):
            q = cv2.warpAffine(np.dstack([shown * cover[..., None], cover * 255]), np.array([[s, 0, t[0]], [0, s, t[1]]], np.float32), CANVAS)
            return q                    # premultiplied
        if "tail" in k:
            tail = np.zeros_like(m)
            cv2.fillPoly(tail, [np.array([(x + SIDE, y) for x, y in k["tail"]["outline"]], np.int32)], 1)
            if who in CLOTH:            # collar and back of the jacket: evenly coloured, hair is not
                g = lum(cv2.GaussianBlur(f, (0, 0), 1.0))
                even = np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - cv2.blur(g, (9, 9)) ** 2, 0)) < 5
                even = cv2.morphologyEx((even & (g > EVEN.get(who, 999)) & (g < 90)).astype(np.uint8), cv2.MORPH_OPEN, disk(3))
                bad = cv2.dilate(even, disk(8)) | cv2.dilate(cv2.morphologyEx(CLOTH[who](cv2.GaussianBlur(f, (0, 0), 1.2)).astype(np.uint8), cv2.MORPH_OPEN, disk(2)), disk(3))
                bad &= (np.arange(bad.shape[0]) > k["tail"]["tie"][1] + 60).astype(np.uint8)[:, None]
                a = a * (1 - blur(bad & tail, 0.8))
                thick = cv2.morphologyEx(((a > 0.3) & (tail > 0)).astype(np.uint8), cv2.MORPH_OPEN, disk(3))
                a = np.where(tail > 0, a * blur(cv2.dilate(thick, disk(2)), 0.8), a)       # not the outline of the jacket
            pics[v, "tail"] = place(a * blur(cv2.dilate(tail, disk(1 if who in EVEN else 5)), 1.0))
            ties[v] = (np.array(k["tail"]["tie"]) + (SIDE, 0)) * s + t
            if v == "back":             # it swings in front of the head: there has to be hair below it
                tail = 1 - m
            elif who in EVEN:           # nothing of the dreads outside the outline
                tail = tail | (1 - m)
            a = a * (1 - blur(tail, 0.8))
        pics[v, "head"] = place(a)
        if v == "side":                 # the cheek below the eye
            c = pics[v, "head"][ORIGIN[1] + 148:ORIGIN[1] + 176, ORIGIN[0] + 178:ORIGIN[0] + 216].reshape(-1, 4)
            c = c[c[:, 3] > 250][:, :3]
            c = c[np.argsort(lum(c))]
            skin = np.median(c[len(c) // 2:len(c) * 9 // 10], axis=0)
    return pics, ties, skin


# --- the player's head in the drawn frames -----------------------------------
def kinds(rgb, a):
    """Soft maps of a picture: hair, skin, cloth."""
    f = rgb.astype(np.float32)
    v = lum(f)
    dark = np.clip((95 - v) / 40, 0, 1) * a
    skin = np.clip((warmth(f) - 0.18) / 0.12, 0, 1) * np.clip((v - 70) / 40, 0, 1) * a
    return np.dstack([dark, skin, np.clip(a - dark - skin, 0, 1)]).astype(np.float32)


PLAYER = {}


def player():
    """view -> maps to search for, on the common canvas."""
    if not PLAYER:
        for v, p in cutouts("player").items():
            full = ink(p)
            m = above(full.shape, MARKS["player"][v]["cut"], SIDE)
            a = full * m
            ys, xs = np.where(a > 0.5)
            mid = np.array([(xs.min() + xs.max()) / 2 - SIDE + ORIGIN[0], (ys.min() + ys.max()) / 2 + ORIGIN[1]])
            around = cv2.dilate((a > 0.5).astype(np.uint8), np.ones((33, 33), np.uint8)) * m      # empty next to the head
            shift = np.array([[1, 0, ORIGIN[0] - SIDE], [0, 1, ORIGIN[1]]], np.float32)
            on = lambda q: cv2.warpAffine(q.astype(np.float32), shift, CANVAS)
            PLAYER[v] = {"mid": mid, "maps": blur(on(kinds(p, full) * m[..., None]), 1.5), "around": on(around),
                         "own": on(np.clip((blur(m, 4.0) - 0.5) * 2, 0, 1) * full), "full": on(full)}
    return PLAYER


def turn(view, mirror, rot, scale, to):
    """Canvas -> picture, the middle of the player's head goes to `to`."""
    c, s, f = math.cos(math.radians(rot)) * scale, math.sin(math.radians(rot)) * scale, -1 if mirror else 1
    m = np.array([[c * f, -s], [s * f, c]])
    return np.hstack([m, (np.array(to) - m @ player()[view]["mid"])[:, None]]).astype(np.float32)


def surroundings(path, x, y, r, packed=False):
    im = pack_drawn.load(path, META) if packed else np.asarray(Image.open(path).convert("RGBA"))
    im = cv2.copyMakeBorder(im, 100, 100, 100, 100, cv2.BORDER_CONSTANT)
    return im[y - r + 100:y + r + 100, x - r + 100:x + r + 100].copy()


def find(job):
    """Best place of a view among some turns: (error, turn, x, y)."""
    path, pose, view, mirror, turns = job
    n = 72
    r = n // 2 + 16
    x0, y0 = round(pose[0]), round(pose[1])
    c = surroundings(path, x0, y0, r)
    c = kinds(c[..., :3], c[..., 3].astype(np.float32) / 255)
    best = None
    for rot, penalty in turns:
        m = turn(view, mirror, rot, SIZE[view] * UNIT, (n / 2, n / 2))
        k, w = (cv2.warpAffine(player()[view][q], m, (n, n)) for q in ("maps", "around"))
        e = cv2.matchTemplate(c, k, cv2.TM_SQDIFF, mask=np.dstack([w] * 3)) / max(float(w.sum()), 1.0)
        e = np.where(np.isfinite(e), e, 9.0)
        j, i = np.unravel_index(e.argmin(), e.shape)
        if best is None or e[j, i] + penalty < best[0]:
            def finer(g, q):            # the lowest point between the pixels
                if q in (0, len(g) - 1):
                    return 0.0
                d = g[q - 1] - 2 * g[q] + g[q + 1]
                return 0.5 * (g[q - 1] - g[q + 1]) / d if d > 1e-9 else 0.0
            best = (float(e[j, i]) + penalty, rot, x0 - r + n / 2 + i + finer(e[j], i), y0 - r + n / 2 + j + finer(e[:, i], j))
    return best


def view_of(anim, i, azimuth):
    """Which view shows this frame, and whether it is mirrored (the sheets show
    the profile looking right and the three-quarter view looking left)."""
    a = abs(azimuth)
    if (anim, i) in OVER_SHOULDER:
        return "side", azimuth < 0
    if a > 130:
        return "back", False
    if a < 17:
        return "front", False
    return None, azimuth < 0            # profile or three-quarter: whatever fits better


def locate(pool, frames, poses):
    """(anim, i) -> view, mirrored, turn, x, y"""
    jobs, asked = [], []
    for (anim, i), path in frames.items():
        pose = poses[anim][i]
        v, mir = view_of(anim, i, pose[2])
        for w, m in ([(v, mir)] if v else [("side", mir), ("quarter", not mir)]):
            lean = LEAN[w] * (-1 if m else 1)
            asked.append((anim, i, w, m))
            jobs.append((path, pose, w, m, [(pose[3] + lean + d, 0.09 * (d / 20.0) ** 2) for d in range(-28, 29, 2)]))
    best = {}
    for (anim, i, w, m), r in zip(asked, pool.map(find, jobs, chunksize=8)):
        if (anim, i) not in best or r[0] < best[anim, i][2][0]:
            best[anim, i] = (w, m, r)
    # no jitter: the turn against the rig is the mean of neighbouring frames with the same view
    jobs = []
    for (anim, i), path in frames.items():
        w, m, _ = best[anim, i]
        total = weight = 0.0
        for d, g in ((0, 1.0), (-1, 0.7), (1, 0.7), (-2, 0.25), (2, 0.25)):
            q = best.get((anim, i + d))
            if q and q[:2] == (w, m):
                total += g * (q[2][1] - poses[anim][i + d][3])
                weight += g
        jobs.append((path, poses[anim][i], w, m, [(poses[anim][i][3] + total / weight, 0.0)]))
    return {k: (*best[k][:2], *r[1:], r[0]) for k, r in zip(frames, pool.map(find, jobs, chunksize=8))}


def behead(job):
    """The box around the head without the head, and what lies in front of it."""
    (anim, i), path, (view, mirror, rot, x, y, _) = job
    x0, y0, n = round(x) - HB, round(y) - HB, 2 * HB
    c = surroundings(path, round(x), round(y), HB, packed=True)
    was = c.copy()
    m = turn(view, mirror, rot, SIZE[view] * UNIT, (x - x0, y - y0))
    warp = lambda q: cv2.warpAffine(q.astype(np.float32), m, (n, n))
    own, full = warp(blur(player()[view]["own"], 1.5)), warp(player()[view]["full"])
    cut = MARKS["player"][view]["cut"]
    big = lambda dy: cv2.warpAffine(above((3 * CANVAS[1], 3 * CANVAS[0]), cut, ORIGIN[0] + CANVAS[0], ORIGIN[1] + CANVAS[1] + dy),
                                    m @ np.array([[1, 0, -CANVAS[0]], [0, 1, -CANVAS[1]], [0, 0, 1]], np.float32), (n, n)) > 0
    upper, face = big(-2), big(-12 if view == "front" else -24)        # the head's side of the cut line; same, a bit higher up
    f, a = c[..., :3].astype(np.float32), c[..., 3].astype(np.float32) / 255
    v, warm, far = lum(f), warmth(f), np.hypot(*np.mgrid[-HB:HB, -HB:HB])
    # cloth: large bright areas that go on outside the box, with their ink line
    white = cv2.morphologyEx(((v > 118) & (warm < 0.17) & (a > 0.6)).astype(np.uint8), cv2.MORPH_OPEN, disk(2))
    k, lab, st, _ = cv2.connectedComponentsWithStats(white)
    out = [j for j in range(1, k) if st[j][4] > 60 and (min(st[j][:2]) <= 1 or max(st[j][0] + st[j][2], st[j][1] + st[j][3]) >= n - 1)]
    cloth = cv2.dilate(np.isin(lab, out).astype(np.uint8), disk(2)) > 0
    # hair: dark areas that belong to the head
    hair = cv2.morphologyEx(((v < 92) & (a > 0.35)).astype(np.uint8), cv2.MORPH_OPEN, disk(2))
    lab = cv2.connectedComponents(hair)[1]
    hair = cv2.dilate(np.isin(lab, list(set(np.unique(lab[(own > 0.6) & (hair > 0)])) - {0})).astype(np.uint8), disk(3)) > 0
    near_own = cv2.dilate((own > 0.4).astype(np.uint8), disk(3)) > 0
    gone = (near_own | (hair & (far < 41))) & upper & ~cloth
    front = np.zeros_like(gone)
    if (anim, i) in HAND_IN_FRONT:
        j, k = np.mgrid[0:n, 0:n]
        front = cv2.morphologyEx(((a > 0.3) & (j > HB + 10) & (k < HB - 6) & (v > 95) & (far < 44)).astype(np.uint8), cv2.MORPH_CLOSE, disk(2)) > 0
        gone &= ~front
    hidden = (cloth & (own > 0.6) & upper).sum()
    front |= cloth & ((cv2.dilate((own > 0.5).astype(np.uint8), disk(1)) > 0) & upper if hidden < BEHIND else far < HB + 20)
    # single tips of hair
    k, lab, st, _ = cv2.connectedComponentsWithStats(((a > 0.05) & ~gone).astype(np.uint8), connectivity=4)
    gone |= np.isin(lab, [j for j in range(1, k) if st[j][4] < 90])
    # the neck goes on below the seam: skin in place of the old hair
    seam = gone & upper & ~face & (full > 0.8)
    skin = (warm > 0.22) & (v > 95) & (a > 0.8) & (far < 44)
    gone &= ~seam
    fill = seam & ~skin
    if fill.any() and skin.sum() > 20:
        lab = cv2.distanceTransformWithLabels((~skin).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
        tone = np.zeros((lab.max() + 1, 3), np.float32)
        tone[lab[skin]] = f[skin]
        w = blur(fill, 0.5)[..., None]
        c[..., :3] = (f * (1 - w) + cv2.GaussianBlur(tone[lab], (0, 0), 2) * w).clip(0, 255)
    # a head in front of the trunk: on the side of the face goes on what is next to it
    if (anim, i) in BEFORE_TRUNK:
        hull = np.zeros((n, n), np.uint8)
        cv2.fillConvexPoly(hull, cv2.convexHull(np.argwhere(cloth & ~gone)[:, ::-1].astype(np.int32)), 1)
        hull[:, :HB - 4] = 0
        under, known = gone & (hull > 0), (a > 0.8) & ~gone & (v > 95)
        lab = cv2.distanceTransformWithLabels((~known).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
        tone = np.zeros((lab.max() + 1, 3), np.float32)
        tone[lab[known]] = c[..., :3][known]
        w = blur(under, 0.5)[..., None]
        c[..., :3] = (c[..., :3] * (1 - w) + cv2.GaussianBlur(tone[lab], (0, 0), 2) * w).clip(0, 255)
        c[..., 3] = np.maximum(c[..., 3], under * 255)
        gone &= ~under
    body, over = c, c.copy()
    over[..., 3] = c[..., 3] * np.clip(blur(front, 0.6) * 1.3, 0, 1)
    body[..., 3] = c[..., 3] * (1 - np.clip(blur(gone, 0.6) * 1.4, 0, 1))
    # only the part that differs, with a rim for blending
    def trim(pic, mask, rim):
        ys, xs = np.where(mask)
        l, t, r, b = max(xs.min() - rim, 0), max(ys.min() - rim, 0), min(xs.max() + 1 + rim, n), min(ys.max() + 1 + rim, n)
        return pic[t:b, l:r], [int(x0 + l - META["anchor"][0]), int(y0 + t - META["anchor"][1])]
    return trim(body, (body != was).any(-1), 6), trim(over, over[..., 3] > 8, 2) if front.sum() > 25 else None


# --- one page from many pictures ---------------------------------------------
def page(pics, width, path, pad=4):
    """Shelf packing. Returns [x, y, w, h] for each picture."""
    order = sorted(range(len(pics)), key=lambda i: -pics[i].shape[0])
    x = y = shelf = 0
    at = [None] * len(pics)
    for i in order:
        h, w = pics[i].shape[:2]
        if x + w + pad > width:
            x, y, shelf = 0, y + shelf, 0
        at[i] = [x, y, w, h]
        x, shelf = x + w + pad, max(shelf, h + pad)
    canvas = np.zeros(((y + shelf + 3) // 4 * 4, width, 4), np.uint8)
    for p, (x, y, w, h) in zip(pics, at):
        canvas[y:y + h, x:x + w] = p
    Image.fromarray(canvas, "RGBA").save(path, optimize=True)
    print("%s: %d pictures, %d x %d" % (os.path.basename(path), len(pics), width, canvas.shape[0]))
    return at


def straight(q):
    """Premultiplied floats -> picture."""
    return np.dstack([np.where(q[..., 3:] > 0.5, q[..., :3] * 255 / np.maximum(q[..., 3:], 0.5), 0), q[..., 3]]).clip(0, 255).astype(np.uint8)


def main():
    cv2.setNumThreads(1)
    os.makedirs(OUT, exist_ok=True)
    poses = json.load(open(os.path.join(REPO, "build", "head_pose.json")))
    entries = [*json.load(open(os.path.join(REPO, "data", "opponents.json")))["opponents"].values(),
               *json.load(open(os.path.join(REPO, "data", "fighters.json")))["fighters"]]
    who = sorted({e["look"]["face"] for e in entries if "face" in e.get("look", {})})
    # the referee is a figure of his own and keeps his head
    drawn = {anim: paths for anim, paths in pack_drawn.available(META).items() if not anim.startswith("ref_")}
    shown = {(anim, i): p for anim, paths in drawn.items() for i, p in enumerate(paths)}
    place_of = lambda p: (os.path.basename(os.path.dirname(p)), int(os.path.basename(p)[:3]))       # borrowed cells
    frames = {place_of(p): p for p in shown.values()}
    frames = {k: frames[k] for k in sorted(frames)}
    with ProcessPoolExecutor(4) as pool:
        heads = pool.map(head, ["player"] + who)
        spots = locate(pool, frames, poses)
        boxes = dict(zip(frames, pool.map(behead, [(k, frames[k], spots[k]) for k in frames], chunksize=8)))
        heads = dict(zip(["player"] + who, heads))

    # faces: smaller than the sheet, trimmed
    pics, faces = [], {}
    for w in who:
        cut, ties, skin = heads[w]
        e = faces[w] = {"skin": [round(float(v), 3) for v in skin / heads["player"][2]], "views": {}}
        for (v, part), q in cut.items():
            small = cv2.resize(q, None, fx=STORE, fy=STORE, interpolation=cv2.INTER_AREA)
            n, lab, st, _ = cv2.connectedComponentsWithStats((small[..., 3] > 3).astype(np.uint8))
            small *= np.isin(lab, [j for j in range(1, n) if st[j][4] > 200])[..., None]         # no crumbs
            ys, xs = np.where(small[..., 3] > 3)
            l, t, r, b = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            mid = player()[v]["mid"] * STORE
            d = e["views"].setdefault(v, {})
            d[part] = [len(pics), round(float(l - mid[0]), 2), round(float(t - mid[1]), 2)]
            if part == "tail":
                d["tie"] = [round(float(z), 2) for z in ties[v] * STORE - mid]
            pics.append(straight(small[t:b, l:r]))
    at = page(pics, 2048, os.path.join(OUT, "faces.png"))
    for e in faces.values():
        for d in e["views"].values():
            for part in ("head", "tail"):
                if part in d:
                    d[part] = at[d[part][0]] + d[part][1:]          # x, y, w, h on the page, left, top from the middle
    # bodies
    pics = [p[0] for b in boxes.values() for p in b if p]
    at = iter(page(pics, 2048, os.path.join(OUT, "bodies.png")))
    done = {k: [next(at) + p[1] if p else None for p in b] for k, b in boxes.items()}
    rows = {}
    for (anim, i), p in shown.items():
        k = place_of(p)
        v, mir, rot, x, y, _ = spots[k]
        rows.setdefault(anim, []).append([VIEWS.index(v), -1 if mir else 1, round(rot, 1), round(SIZE[v] * UNIT / STORE, 4),
                                          round(x - META["anchor"][0], 1), round(y - META["anchor"][1], 1), *done[k]])
    with open(os.path.join(OUT, "heads.json"), "w") as f:
        json.dump({"views": VIEWS, "faces": faces, "frames": rows}, f, separators=(",", ":"))
    poor = ["%s/%d %.2f" % (*k, s[5]) for k, s in spots.items() if s[5] > 0.25]
    print("%d figures, %d frames in %d animations; the head is hard to make out in: %s"
          % (len(faces), len(shown), len(rows), ", ".join(poor) or "none"))


if __name__ == "__main__":
    main()
