"""Hair and beards of opponents and referee as separate sprite layers.

    python tools/blender/heads.py render [--moves a,b] [--layers bald,hair.tail]
                                         [--shard i/n] [--threads n]
    python tools/blender/heads.py pack

For every frame of build.py this renders small pictures around the head:

    bald         the head without hair and brows; replaces the head of the sprite
    beard.<b>    brows and beard, beard.none = only the brows,
                 beard.glasses = brows and glasses, in the colour of the hair
    hair.<h>     a hair style

Hair and beard are stored without a colour: red = shading, green = hair (1) or
ink line (0), alpha = coverage. The game dyes them (assets/hair_tint.gdshader).
Whatever lies in front of the hair (arms, shoulders) is already cut out.
"""
import argparse
import hashlib
import inspect
import json
import math
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(REPO, "build", "heads")
OUT = os.path.join(REPO, "assets", "heads")

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import kk_heads  # noqa: E402
import kk_model  # noqa: E402
import kk_moves  # noqa: E402
import kk_pose  # noqa: E402
import kk_render as kr  # noqa: E402

SS = 2
SAMPLES = 24            # like the fighter, the head has to match the neck
SAMPLES_HAIR = 10
PAGE = 2048
PAD = 2
LAYERS = ["bald"] + ["beard." + b for b in kk_heads.BEARD] + ["hair." + h for h in kk_heads.HAIR]
IDS = {"hair": [kk_model.PID["hair"]], "beard": [kk_model.PID["beard"], kk_model.PID["brow"]]}
REACH = {"bald": 0.19, "curls": 0.21, "spiky": 0.20, "mohawk": 0.21, "bun": 0.21}


# worn by the referee only, and he only has his signals
REFEREE = ("beard.sage", "hair.mane")


def moves():
    return kk_moves.MOVES


def layers(name):
    """What is needed for a move."""
    if name.startswith("ref_"):
        return ["bald", *REFEREE]
    return [ly for ly in LAYERS if ly not in REFEREE]


class Camera:
    def __init__(self, stage):
        self.stage = stage
        sc = stage.scene
        sc.render.use_border = True
        sc.render.use_crop_to_border = True

    def rect(self, points, reach):
        """Pixel box (x0, y0, x1, y1) in the cell around some points."""
        q = np.array([self.stage.project(p) for p in points])
        r = reach * self.stage.px
        x0, y0 = np.floor(q.min(axis=0) - r).astype(int)
        x1, y1 = np.ceil(q.max(axis=0) + r).astype(int)
        return max(int(x0), 0), max(int(y0), 0), min(int(x1), self.stage.w), min(int(y1), self.stage.h)

    def shoot(self, path, rect, samples, floor_z, aux):
        st, sc = self.stage, self.stage.scene
        x0, y0, x1, y1 = rect
        rd = sc.render
        eps = 1e-6
        rd.border_min_x, rd.border_max_x = x0 / st.w + eps, x1 / st.w + eps
        rd.border_min_y, rd.border_max_y = 1.0 - y1 / st.h + eps, 1.0 - y0 / st.h + eps
        st.floor.location.z = floor_z
        rd.filepath = path
        if not aux:
            sc.cycles.samples = samples
            sc.render.image_settings.color_depth = "8"
            bpy.ops.render.render(write_still=True)
        else:
            keep = (sc.cycles.samples, sc.cycles.use_denoising, sc.view_settings.view_transform,
                    sc.cycles.filter_width, sc.cycles.use_adaptive_sampling)
            sc.cycles.samples = 1
            sc.cycles.use_denoising = False
            sc.cycles.use_adaptive_sampling = False
            sc.cycles.filter_width = 0.01
            sc.view_settings.view_transform = "Raw"
            sc.render.image_settings.color_depth = "16"
            bpy.ops.render.render(write_still=True)
            (sc.cycles.samples, sc.cycles.use_denoising, sc.view_settings.view_transform,
             sc.cycles.filter_width, sc.cycles.use_adaptive_sampling) = keep
            sc.render.image_settings.color_depth = "8"
        img = kr._load(path, raw=aux)
        assert img.shape[:2] == ((y1 - y0) * SS, (x1 - x0) * SS), (img.shape, rect)
        return img


def lines(a):
    """Ink of an aux picture, the same rules as kk_render.postprocess:
    (line strength, outline coverage, part ids)."""
    raw = np.clip(np.rint(a[..., 0] * 32.0).astype(np.int32), 0, 31)
    cov = a[..., 3] > 0.5
    raw[~cov] = 0
    pid = kr.LINE_GROUP[raw]
    depth = a[..., 1].astype(np.float64) * 10.0
    depth[~cov] = 1e3
    edge = np.zeros(pid.shape)
    for axis in (0, 1):
        for sgn in (1, -1):
            pn, dn = np.roll(pid, sgn, axis=axis), np.roll(depth, sgn, axis=axis)
            both = cov & (pn > 0)
            step = both & (dn < depth - 0.030)
            idl = both & kr.LINE[pid, pn] & (dn <= depth + 1e-4)
            edge = np.maximum(edge, np.maximum(step * 1.0, idl * 0.85))
    edge = np.clip(kr._blur(kr._dilate(edge, 1.0 * SS / 2.0), 1) * 1.25, 0.0, 1.0)
    grown = kr._blur(kr._dilate(cov.astype(np.float64), 1.4 * SS), 1)
    return edge * 0.82, grown, raw


def layer(beauty, aux, aux_bald, ids):
    """Colourless layer of the parts `ids`: what has to be put over the bald
    fighter to get the fighter with this hair."""
    k1, out1, raw = lines(aux)
    k0, out0, _ = lines(aux_bald)
    hair = np.isin(raw, ids)
    shade = beauty[..., :3].astype(np.float64) @ np.array([0.30, 0.59, 0.11])
    # the anti-aliased rim is darker than the hair itself: take the shade from inside
    w = hair.astype(np.float64)
    fill = kr._blur(shade * w, 2) / np.maximum(kr._blur(w, 2), 1e-3)
    shade = np.where(hair, np.maximum(shade, fill * 0.9), fill)
    # ink the hair adds: around it against the background, and on the body behind it
    ink = np.maximum(np.clip(k1 - k0, 0.0, 1.0), np.where(raw == 0, np.clip(out1 - out0, 0.0, 1.0), 0.0))
    near = kr._dilate(hair.astype(np.float64), 1.4 * SS + 1.0)      # nothing far away from it
    alpha = np.where(hair, 1.0, np.maximum(ink * near, 0.0))
    green = np.where(hair, 1.0 - k1, 0.0)
    prem = np.stack([shade * alpha, green * alpha, alpha * 0.0, alpha], axis=-1)
    d = kr._down(prem, SS)
    out = np.zeros_like(d)
    nz = d[..., 3] > 1e-4
    out[..., :3][nz] = d[..., :3][nz] / d[..., 3][nz][:, None]
    out[..., 3] = d[..., 3]
    return np.clip(out, 0.0, 1.0)


def bald(beauty, aux):
    """The usual post process, on a cut-out."""
    k, grown, _ = lines(aux)
    rgb, alpha = beauty[..., :3].astype(np.float64), beauty[..., 3].astype(np.float64)
    soft = np.stack([kr._blur(rgb[..., i], 2) for i in range(3)], axis=-1)
    ink = soft * 0.30 * np.array([0.80, 0.86, 1.10]) + kr.INK * 0.4
    rgb = rgb * (1.0 - k[..., None]) + ink * k[..., None]
    out_a = np.maximum(alpha, grown)
    mix = np.where(out_a > 1e-6, alpha / np.maximum(out_a, 1e-6), 0.0)[..., None]
    rgb = rgb * mix + kr.INK * (1.0 - mix)
    d = kr._down(np.concatenate([rgb * out_a[..., None], out_a[..., None]], axis=-1), SS)
    out = np.zeros_like(d)
    nz = d[..., 3] > 1e-5
    out[..., :3][nz] = d[..., :3][nz] / d[..., 3][nz][:, None]
    out[..., 3] = d[..., 3]
    return np.clip(out, 0.0, 1.0)


def cut(img, box, rect):
    """Part `rect` of a picture that shows `box` (both in cell pixels)."""
    return img[(rect[1] - box[1]) * SS:(rect[3] - box[1]) * SS, (rect[0] - box[0]) * SS:(rect[2] - box[0]) * SS]


def _source_hashes():
    """layer -> hash of everything it depends on: the common code and its own
    style function, so that a new or changed style leaves the others alone."""
    h = hashlib.sha1()
    for fn in ("kk_model.py", "kk_render.py", "kk_pose.py", "kk_heads.py", "heads.py"):
        with open(os.path.join(HERE, fn), encoding="utf-8") as f:
            text = f.read().split("# --- pack")[0]
        if fn == "kk_heads.py":
            text = re.sub(r"(?ms)^def [hb]_\w+\(\):\n.*?(?=^\S)", "", text)       # the styles
            text = re.sub(r"(?ms)^(HAIR|BEARD|COMB) = \{.*?\}\n", "", text)
        elif fn == "heads.py":
            text = re.sub(r"(?m)^(REACH|REFEREE) = .*$", "", text)
        h.update(text.encode())
    out = {}
    for ly in LAYERS:
        kind, _, style = ly.partition(".")
        make = {"hair": kk_heads.HAIR, "beard": kk_heads.BEARD}.get(kind, {}).get(style)
        own = inspect.getsource(make) if make else ""
        own += "%s %s" % (kk_heads.COMB.get(style), REACH.get(style or ly))
        out[ly] = hashlib.sha1((h.hexdigest() + own).encode()).hexdigest()
    return out


def cmd_render(args):
    from PIL import Image
    names = [m.name for m in moves()]
    if args.moves:
        names = [n for n in args.moves.split(",") if n]
    if args.shard:
        i, n = (int(v) for v in args.shard.split("/"))
        names = [nm for k, nm in enumerate(names) if k % n == i]
    char = kk_model.build_character()
    stage = kr.Stage(char, ss=SS, samples=SAMPLES)
    if args.threads:
        stage.scene.render.threads_mode = "FIXED"
        stage.scene.render.threads = args.threads
    heads = kk_heads.Heads(char)
    cam = Camera(stage)
    src = _source_hashes()
    tmp = os.path.join(CACHE, "tmp_%d" % os.getpid())
    os.makedirs(tmp, exist_ok=True)
    seen = {}
    t0, done, shots = time.time(), 0, 0
    for name in names:
        mv = kk_moves.BY_NAME[name]
        frames = mv.sample()
        want = args.layers.split(",") if args.layers else layers(name)
        drift = kk_pose.resolve(mv.keys[-1][1])["root"]["x"] if mv.loop else 0.0
        before = kk_moves.BY_NAME["ref_stand"].sample()[0] if name.startswith("ref_") else None
        chains = {}
        for i, fr in enumerate(frames):
            base = os.path.join(CACHE, name, "%03d" % i)
            os.makedirs(os.path.dirname(base), exist_ok=True)
            pose = ",".join("%.4f" % v for v in kk_pose.flatten(fr["pose"]))
            want_hash = {ly: hashlib.sha1((src[ly] + pose).encode()).hexdigest() for ly in want}
            meta = {}
            if os.path.exists(base + ".json"):
                with open(base + ".json") as f:
                    meta = json.load(f)
            todo = [ly for ly in want if args.force or meta.get(ly, {}).get("hash") != want_hash[ly]]
            if not todo:
                continue
            kk_pose.apply(char["arm"], fr["D"])
            bpy.context.view_layer.update()
            head = fr["D"]["head"]
            middle = head @ kk_model.HEAD_C
            floor = -fr["travel"][1]
            p = os.path.join(tmp, "x.png")
            plan = []           # (layer, key, aux box, reach)
            for ly in todo:
                kind, _, style = ly.partition(".")
                key, ph = (kind, style), want_hash[ly]
                if key in heads.ropes:
                    if key not in chains:
                        chains[key] = kk_heads.simulate(heads.ropes[key], frames, mv.fps, mv.loop, drift, before)
                    ch = chains[key][i]
                    heads.pose_ropes(key, ch, head)
                    r1 = cam.rect([middle], 0.17)
                    r2 = cam.rect([Vector(q) for c in ch for q in c], 0.06)
                    plan.append((ly, key, (min(r1[0], r2[0]), min(r1[1], r2[1]), max(r1[2], r2[2]), max(r1[3], r2[3]))))
                elif (ly, ph) in seen:          # the same pose in another move
                    twin = seen[(ly, ph)]
                    with open(twin + ".json") as f:
                        meta[ly] = json.load(f)[ly]
                    if meta[ly]["rect"]:
                        shutil.copy("%s.%s.png" % (twin, ly), "%s.%s.png" % (base, ly))
                else:
                    plan.append((ly, key, cam.rect([middle], REACH.get(style or ly, 0.17))))
            # first all part maps, then all pictures: changing the materials is slow
            got = {}
            if plan:
                stage._swap(True)
                heads.show()
                big = plan[0][2]
                for _ly, _key, r in plan:
                    big = (min(big[0], r[0]), min(big[1], r[1]), max(big[2], r[2]), max(big[3], r[3]))
                aux0 = cam.shoot(p, big, 0, floor, True)
                shots += 1
                for ly, key, rect in plan:
                    if ly == "bald":
                        got[ly] = (rect, cut(aux0, big, rect))
                        continue
                    kind = key[0]
                    heads.show(key, brows=kind == "beard")
                    a = cam.shoot(p, rect, 0, floor, True)
                    shots += 1
                    raw = np.clip(np.rint(a[..., 0] * 32.0).astype(np.int32), 0, 31) * (a[..., 3] > 0.5)
                    ys, xs = np.where(np.isin(raw, IDS[kind]))
                    if len(ys) == 0:
                        got[ly] = None
                        continue
                    m = 5       # only what can be seen, plus room for the ink
                    small = (max(rect[0] + int(xs.min()) // SS - m, rect[0]), max(rect[1] + int(ys.min()) // SS - m, rect[1]),
                             min(rect[0] + int(xs.max()) // SS + 1 + m, rect[2]), min(rect[1] + int(ys.max()) // SS + 1 + m, rect[3]))
                    got[ly] = (small, cut(a, rect, small))
                stage._swap(False)
            for ly, key, _r in plan:
                ph = want_hash[ly]
                if got[ly] is None:
                    meta[ly] = {"hash": ph, "rect": None}
                    continue
                rect, a = got[ly]
                if ly == "bald":
                    heads.show()
                    img = bald(cam.shoot(p, rect, SAMPLES, floor, False), a)
                else:
                    heads.show(key, brows=key[0] == "beard")
                    img = layer(cam.shoot(p, rect, SAMPLES_HAIR, floor, False), a, cut(aux0, big, rect), IDS[key[0]])
                shots += 1
                Image.fromarray((img * 255.0 + 0.5).astype(np.uint8), "RGBA").save(base + "." + ly + ".png")
                meta[ly] = {"hash": ph, "rect": list(rect)}
                done += 1
                if key not in heads.ropes:
                    seen[(ly, ph)] = base
            with open(base + ".json", "w") as f:
                json.dump(meta, f)
            print("[%s] %s %d/%d  (%.0fs, %d layers, %d shots)" % (args.shard or "-", name, i + 1, len(frames), time.time() - t0, done, shots), flush=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    print("heads done: %d layers in %.0fs" % (done, time.time() - t0))


# --- pack ------------------------------------------------------------------
# layers that came later go on the last page, so that the others stay as they are
LATER = ("beard.glasses",)


def cmd_pack(_args):
    """All layers on common pages plus heads.json: for every layer and animation
    one entry per frame [page, x, y, width, height, left, top] (left and top
    seen from the anchor of the fighter), or null where nothing can be seen."""
    from PIL import Image
    ax = int(round(kr.CANVAS_M[0] * 0.5 * kr.PX_PER_M))
    ay = int(round((kr.CANVAS_Z0 + kr.CANVAS_M[1]) * kr.PX_PER_M))
    pics, order, table = {}, [], {ly: {} for ly in LAYERS}
    for mv in moves():
        for i in range(len(mv.times())):
            base = os.path.join(CACHE, mv.name, "%03d" % i)
            with open(base + ".json") as f:
                meta = json.load(f)
            for ly in layers(mv.name):
                rows = table[ly].setdefault(mv.name, [])
                if not meta[ly]["rect"]:
                    rows.append(None)
                    continue
                img = np.asarray(Image.open("%s.%s.png" % (base, ly)).convert("RGBA"))
                x0, y0 = meta[ly]["rect"][:2]
                if ly != "bald":            # the bald head replaces a whole box, the others are trimmed
                    ys, xs = np.where(img[..., 3] > 2)
                    if len(ys) == 0:
                        rows.append(None)
                        continue
                    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
                    x0, y0 = x0 + int(xs.min()), y0 + int(ys.min())
                key = hashlib.sha1(img.tobytes() + repr(img.shape).encode()).hexdigest()
                if key not in pics or (pics[key]["later"] and ly not in LATER):
                    if key in pics:
                        order.remove(key)
                    pics[key] = {"img": img, "later": ly in LATER}
                    order.append(key)
                rows.append((key, x0 - ax, y0 - ay))
    # shelves, tallest first
    order.sort(key=lambda k: (pics[k]["later"], -pics[k]["img"].shape[0]))
    pages = []
    for k in order:
        h, w = (v + PAD for v in pics[k]["img"].shape[:2])
        for pi, pg in enumerate(pages):
            if pics[k]["later"] and pi < len(pages) - 1:
                continue
            sh = next((s for s in pg["shelves"] if s["h"] >= h and s["x"] + w <= PAGE), None)
            if sh is None and pg["y"] + h <= PAGE:
                sh = {"x": 0, "y": pg["y"], "h": h}
                pg["shelves"].append(sh)
                pg["y"] += h
            if sh:
                break
        else:
            sh = {"x": 0, "y": 0, "h": h}
            pages.append({"shelves": [sh], "y": h})
            pi = len(pages) - 1
        pics[k]["at"] = (pi, sh["x"], sh["y"])
        sh["x"] += w
    os.makedirs(OUT, exist_ok=True)
    for fn in os.listdir(OUT):
        if fn.startswith("heads_") and fn.split(".")[0][6:].isdigit() and int(fn.split(".")[0][6:]) >= len(pages):
            os.remove(os.path.join(OUT, fn))
    for pi, pg in enumerate(pages):
        canvas = np.zeros(((pg["y"] + 3) // 4 * 4, PAGE, 4), dtype=np.uint8)
        for k in order:
            p, x, y = pics[k]["at"]
            if p == pi:
                h, w = pics[k]["img"].shape[:2]
                canvas[y:y + h, x:x + w] = pics[k]["img"]
        Image.fromarray(canvas, "RGBA").save(os.path.join(OUT, "heads_%d.png" % pi), optimize=True)
        print("page %d: %dx%d" % (pi, canvas.shape[1], canvas.shape[0]))
    out = {"pages": len(pages), "layers": {}}
    for ly in LAYERS:
        out["layers"][ly] = {}
        for name, rows in table[ly].items():
            out["layers"][ly][name] = [None if r is None else [*pics[r[0]]["at"], pics[r[0]]["img"].shape[1], pics[r[0]]["img"].shape[0], r[1], r[2]]
                                       for r in rows]
    with open(os.path.join(OUT, "heads.json"), "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print("packed %d layers, %d different pictures, %d pages" % (sum(len(r) for t in table.values() for r in t.values()), len(pics), len(pages)))


def main():
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "pack"])
    ap.add_argument("--moves", default="")
    ap.add_argument("--layers", default="")
    ap.add_argument("--shard", default="")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "render":
        cmd_render(args)
    else:
        cmd_pack(args)


if __name__ == "__main__":
    main()
