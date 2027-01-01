"""Karateka sprite pipeline.

Run with Blender's Python (either works):

    blender -b -P tools/blender/build.py -- all
    python tools/blender/build.py all            # with the `bpy` wheel installed

Commands
    render [--moves a,b] [--shard i/n] [--force]   render frames into build/frames (cached)
    pack                                           build atlas pages, SpriteFrames and metadata
    blend                                          save tools/blender/karateka.blend with all moves baked
    sheet                                          contact sheet of every move (docs/karateka_moves.jpg)
    all                                            render + pack + blend + sheet
"""
import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.dirname(os.path.dirname(HERE))
CACHE = os.path.join(REPO, "build", "frames")
OUT = os.path.join(REPO, "assets", "karateka")

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import kk_model  # noqa: E402
import kk_moves  # noqa: E402
import kk_pose  # noqa: E402
import kk_render  # noqa: E402

SS = 2
SAMPLES = 24
POINTS = ("fist_L", "fist_R", "ball_L", "ball_R", "heel_L", "heel_R", "knee_L", "knee_R", "head", "chest", "hips")
PAGE = 2048
PAD = 3


def _source_hash():
    h = hashlib.sha1()
    for fn in ("kk_model.py", "kk_render.py", "kk_pose.py"):
        with open(os.path.join(HERE, fn), "rb") as f:
            h.update(f.read())
    h.update(("%d/%d" % (SS, SAMPLES)).encode())
    return h.hexdigest()


def _frame_hash(src, fr):
    h = hashlib.sha1(src.encode())
    h.update(np.round(np.array(kk_pose.flatten(fr["pose"])), 5).tobytes())
    if fr["belt"]:          # belt ends laid on the ground, not part of the pose
        h.update(np.round(np.array([fr["D"]["belt_end." + s] for s in "LR"]), 4).tobytes())
    return h.hexdigest()


def _setup(threads=0):
    char = kk_model.build_character()
    stage = kk_render.Stage(char, ss=SS, samples=SAMPLES)
    if threads:
        stage.scene.render.threads_mode = "FIXED"
        stage.scene.render.threads = threads
    return char, stage


def cmd_render(args):
    from PIL import Image
    names = [m.name for m in kk_moves.MOVES]
    if args.moves:
        names = [n for n in args.moves.split(",") if n]
    if args.shard:
        i, n = (int(v) for v in args.shard.split("/"))
        names = [nm for k, nm in enumerate(names) if k % n == i]
    os.makedirs(CACHE, exist_ok=True)
    open(os.path.join(REPO, "build", ".gdignore"), "a").close()     # keep Godot out of the cache
    char, stage = _setup(args.threads)
    src = _source_hash()
    known = {}          # the same pose in another move (e.g. played backwards) is not rendered again
    for root, _dirs, files in os.walk(CACHE):
        for fn in files:
            if fn.endswith(".json"):
                with open(os.path.join(root, fn)) as f:
                    known[json.load(f).get("hash")] = os.path.join(root, fn[:-5])
    ax, ay = stage.anchor()
    t0 = time.time()
    done = 0
    for name in names:
        mv = kk_moves.BY_NAME[name]
        frames = mv.sample()
        d = os.path.join(CACHE, name)
        os.makedirs(d, exist_ok=True)
        for i, fr in enumerate(frames):
            base = os.path.join(d, "%03d" % i)
            fh = _frame_hash(src, fr)
            meta_path = base + ".json"
            if not args.force and os.path.exists(meta_path) and os.path.exists(base + ".png"):
                with open(meta_path) as f:
                    if json.load(f).get("hash") == fh:
                        continue
            twin = known.get(fh)
            if not args.force and twin and twin != base and os.path.exists(twin + ".png"):
                shutil.copy(twin + ".png", base + ".png")
                with open(twin + ".json") as f:
                    meta = dict(json.load(f), t=fr["t"])
                meta["travel"] = [round(fr["travel"][0] * stage.px, 2), meta["travel"][1]]
                with open(meta_path, "w") as f:
                    json.dump(meta, f)
                continue
            kk_pose.apply(char["arm"], fr["D"])
            bpy.context.view_layer.update()
            stage.render(base, floor_z=-fr["travel"][1])
            img = kk_render.postprocess(base, SS)
            Image.fromarray((img * 255.0 + 0.5).astype(np.uint8), "RGBA").save(base + ".png")
            for suf in ("_a.png", "_b.png"):
                os.remove(base + suf)
            pts = {}
            for p in POINTS:
                x, y = stage.project(fr["info"][p])
                pts[p] = [round(x - ax, 1), round(ay - y, 1)]
            c = math.cos(math.radians(kk_render.TILT))
            meta = {"hash": fh, "t": fr["t"], "points": pts,
                    "travel": [round(fr["travel"][0] * stage.px, 2), round(fr["travel"][1] * stage.px * c, 2)]}
            with open(meta_path, "w") as f:
                json.dump(meta, f)
            known[fh] = base
            done += 1
            print("[%s] %s %d/%d  (%.0fs, %d rendered)" % (args.shard or "-", name, i + 1, len(frames), time.time() - t0, done), flush=True)
        # drop stale frames of a move that got shorter
        for fn in os.listdir(d):
            if fn[:3].isdigit() and int(fn[:3]) >= len(frames):
                os.remove(os.path.join(d, fn))
    print("render done: %d frames in %.0fs" % (done, time.time() - t0))


# ---------------------------------------------------------------------------
def _load_frames():
    from PIL import Image
    data = {}
    for mv in kk_moves.MOVES:
        d = os.path.join(CACHE, mv.name)
        n = len(mv.times())
        frames = []
        for i in range(n):
            base = os.path.join(d, "%03d" % i)
            img = np.asarray(Image.open(base + ".png").convert("RGBA"))
            with open(base + ".json") as f:
                meta = json.load(f)
            frames.append((img, meta))
        data[mv.name] = frames
    return data


def cmd_pack(args):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    data = _load_frames()
    stage_w = int(round(kk_render.CANVAS_M[0] * kk_render.PX_PER_M))
    stage_h = int(round(kk_render.CANVAS_M[1] * kk_render.PX_PER_M))
    ax = kk_render.CANVAS_M[0] * 0.5 * kk_render.PX_PER_M
    ay = (kk_render.CANVAS_Z0 + kk_render.CANVAS_M[1]) * kk_render.PX_PER_M

    # trim ------------------------------------------------------------------
    items = []
    for mv in kk_moves.MOVES:
        for i, (img, meta) in enumerate(data[mv.name]):
            ys, xs = np.where(img[..., 3] > 2)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append({"move": mv.name, "i": i, "img": img[y0:y1, x0:x1], "trim": (int(x0), int(y0), int(x1 - x0), int(y1 - y0))})

    # shelf packing, tallest first ---------------------------------------------
    order = sorted(range(len(items)), key=lambda k: -items[k]["trim"][3])
    pages = []
    cur = None
    for k in order:
        w, h = items[k]["trim"][2] + PAD, items[k]["trim"][3] + PAD
        placed = False
        for pi, pg in enumerate(pages):
            for sh in pg["shelves"]:
                if sh["h"] >= h and sh["x"] + w <= PAGE:
                    items[k]["page"], items[k]["pos"] = pi, (sh["x"], sh["y"])
                    sh["x"] += w
                    placed = True
                    break
            if placed:
                break
            if pg["y"] + h <= PAGE:
                pg["shelves"].append({"x": w, "y": pg["y"], "h": h})
                items[k]["page"], items[k]["pos"] = pi, (0, pg["y"])
                pg["y"] += h
                placed = True
                break
        if not placed:
            pages.append({"shelves": [{"x": w, "y": 0, "h": h}], "y": h})
            items[k]["page"], items[k]["pos"] = len(pages) - 1, (0, 0)
    for old in os.listdir(OUT):
        if old.startswith("karateka_") and old.endswith(".png"):
            os.remove(os.path.join(OUT, old))
    for pi, pg in enumerate(pages):
        used_h = pg["y"]
        used_w = max(sh["x"] for sh in pg["shelves"])
        canvas = np.zeros(((used_h + 3) // 4 * 4, (used_w + 3) // 4 * 4, 4), dtype=np.uint8)
        for it in items:
            if it["page"] != pi:
                continue
            x, y = it["pos"]
            h, w = it["img"].shape[:2]
            canvas[y:y + h, x:x + w] = it["img"]
        Image.fromarray(canvas, "RGBA").save(os.path.join(OUT, "karateka_%d.png" % pi), optimize=True)
        print("page %d: %dx%d" % (pi, canvas.shape[1], canvas.shape[0]))
    for old in os.listdir(OUT):          # Godot import files of pages that no longer exist
        if old.endswith(".png.import") and not os.path.exists(os.path.join(OUT, old[:-7])):
            os.remove(os.path.join(OUT, old))

    # SpriteFrames resource -------------------------------------------------------
    lookup = {(it["move"], it["i"]): it for it in items}
    lines = []
    lines.append('[gd_resource type="SpriteFrames" load_steps=%d format=3]\n' % (len(pages) + len(items) + 1))
    for pi in range(len(pages)):
        lines.append('[ext_resource type="Texture2D" path="res://assets/karateka/karateka_%d.png" id="page%d"]' % (pi, pi))
    lines.append("")
    anims = []
    for mv in kk_moves.MOVES:
        fr_lines = []
        for i in range(len(data[mv.name])):
            it = lookup[(mv.name, i)]
            sid = "%s_%02d" % (mv.name, i)
            tx, ty, tw, th = it["trim"]
            x, y = it["pos"]
            lines.append('[sub_resource type="AtlasTexture" id="%s"]' % sid)
            lines.append('atlas = ExtResource("page%d")' % it["page"])
            lines.append("region = Rect2(%d, %d, %d, %d)" % (x, y, tw, th))
            lines.append("margin = Rect2(%d, %d, %d, %d)\n" % (tx, ty, stage_w - tw, stage_h - th))
            fr_lines.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % sid)
        anims.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %.1f\n}'
                     % (", ".join(fr_lines), "true" if mv.loop else "false", mv.name, float(mv.fps)))
    lines.append("[resource]")
    lines.append("animations = [%s]" % ", ".join(anims))
    with open(os.path.join(OUT, "karateka_frames.tres"), "w") as f:
        f.write("\n".join(lines) + "\n")

    # metadata ----------------------------------------------------------------------
    c = math.cos(math.radians(kk_render.TILT))
    meta = {"px_per_m": kk_render.PX_PER_M, "cell": [stage_w, stage_h], "anchor": [round(ax, 2), round(ay, 2)], "animations": {}}
    for mv in kk_moves.MOVES:
        frames = data[mv.name]
        end = kk_pose.resolve(mv.keys[-1][1])["root"]
        if mv.air:
            end_x = mv.air[3]
        elif mv.anchors:
            end_x = mv.anchors[-1][4]
        else:
            end_x = end["x"]
        a = {"label": mv.label, "fps": mv.fps, "loop": mv.loop, "turn": mv.turn, "frames": len(frames),
             "duration": round(mv.duration, 3),
             "travel": [fr[1]["travel"] for fr in frames],
             "end_travel": [round(end_x * kk_render.PX_PER_M, 2), 0.0],
             "points": {p: [fr[1]["points"][p] for fr in frames] for p in POINTS}}
        if mv.loop:
            a["speed"] = round(end_x * kk_render.PX_PER_M / mv.duration, 2)
        ts = [fr[1]["t"] for fr in frames]
        if mv.impact is not None:
            a["impact"] = min(range(len(ts)), key=lambda i: abs(ts[i] - mv.impact))
        if mv.next:
            a["next"] = mv.next
        if mv.strike:
            idx = [i for i, t in enumerate(ts) if mv.strike["t"][0] - 1e-6 <= t <= mv.strike["t"][1] + 1e-6]
            a["strike"] = {"points": mv.strike["limb"].split("+"), "from": idx[0], "to": idx[-1]}
            if not mv.air:
                # a standing technique stays in its end pose while the input is held,
                # but it only hits when it gets there, not while it is left out
                a["strike"]["hold"] = True
                a["strike"]["until"] = _strike_end(a)
            else:
                # a jump kick hits when the leg is out, not all the way he flies on
                a["strike"]["until"] = min(a["strike"]["from"] + 1, a["strike"]["to"])
            if mv.strike.get("whole"):
                # only makes sense with its whole wind-up, also when changed into
                a["strike"]["whole"] = True
            if mv.strike.get("joins"):
                a["strike"]["joins"] = True
            if mv.strike.get("clear"):
                a["strike"]["clear"] = min(range(len(ts)), key=lambda i: abs(ts[i] - mv.strike["clear"]))
        meta["animations"][mv.name] = a
    with open(os.path.join(OUT, "karateka.json"), "w") as f:
        json.dump(meta, f, separators=(",", ":"))
    print("packed %d frames on %d pages" % (len(items), len(pages)))


def _strike_end(a):
    """Last frame that can hit: one after fist or foot has reached the end pose."""
    st = a["strike"]
    tip = [np.add(p, t) for p, t in zip(a["points"][st["points"][0]], a["travel"])]
    there = next(i for i in range(st["from"], st["to"] + 1) if np.linalg.norm(tip[i] - tip[st["to"]]) <= 6.0)
    return min(there + 1, st["to"])


def cmd_sheet(args):
    """Contact sheet of all moves on a neutral background (for the README)."""
    from PIL import Image, ImageDraw, ImageFont
    data = _load_frames()
    bg = np.array([70, 86, 100], dtype=np.float64)
    scale = 0.5
    rows = []
    for mv in kk_moves.MOVES:
        frames = [f[0] for f in data[mv.name]]
        al = np.max([f[..., 3] for f in frames], axis=0)
        ys, xs = np.where(al > 2)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        step = 2 if len(frames) > 12 else 1
        tiles = []
        for f in frames[::step]:
            c = f[y0:y1, x0:x1].astype(np.float64)
            a = c[..., 3:] / 255.0
            tiles.append(c[..., :3] * a + bg * (1 - a))
        row = np.concatenate(tiles, axis=1).astype(np.uint8)
        im = Image.fromarray(row)
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        rows.append((mv, im))
    W = max(im.width for _, im in rows) + 16
    H = sum(im.height + 26 for _, im in rows) + 10
    sheet = Image.new("RGB", (W, H), tuple(int(v) for v in bg))
    d = ImageDraw.Draw(sheet)
    font, asc = None, False
    for fn in ("DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Arial.ttf", "arial.ttf"):
        try:
            font = ImageFont.truetype(fn, 14)
            break
        except OSError:
            pass
    if font is None:             # the built-in bitmap font has no umlauts
        font, asc = ImageFont.load_default(), True
    y = 6
    for mv, im in rows:
        text = "%s  -  %s" % (mv.name, mv.label)
        if asc:
            for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
                text = text.replace(a, b)
        d.text((8, y - 2), text, fill=(255, 240, 170), font=font)
        sheet.paste(im, (8, y + 16))
        y += im.height + 26
    os.makedirs(os.path.join(REPO, "docs"), exist_ok=True)
    sheet.save(os.path.join(REPO, "docs", "karateka_moves.jpg"), quality=90)
    print("sheet", sheet.size)


def cmd_blend(args):
    """Bake every move onto the timeline (20 fps, one marker per move) and save a .blend."""
    if bpy.data.filepath:        # start from an empty file when run inside Blender
        bpy.ops.wm.read_factory_settings(use_empty=True)
    char, stage = _setup()
    sc = stage.scene
    sc.render.fps = 20
    f = 1
    for mv in kk_moves.MOVES:
        frames = mv.sample()
        hold = max(1, int(round(20 / mv.fps)))
        sc.timeline_markers.new(mv.name, frame=f)
        for fr in frames:
            for _ in range(hold):
                kk_pose.apply(char["arm"], fr["D"], frame=f)
                # jump height as object motion; forward travel stays "in place"
                char["arm"].location = (0.0, 0.0, fr["travel"][1])
                char["arm"].keyframe_insert("location", frame=f)
                f += 1
        f += 4
    sc.frame_start, sc.frame_end = 1, f
    sc.frame_set(1)
    stage.scene.render.filepath = "//render/"
    path = os.path.join(HERE, "karateka.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("saved", path, "frames", f)


def main():
    argv = sys.argv[1:]
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "pack", "blend", "sheet", "all"])
    ap.add_argument("--moves", default="")
    ap.add_argument("--shard", default="")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd in ("render", "all"):
        cmd_render(args)
    if args.cmd in ("pack", "all"):
        cmd_pack(args)
    if args.cmd in ("sheet", "all"):
        cmd_sheet(args)
    if args.cmd in ("blend", "all"):
        cmd_blend(args)


if __name__ == "__main__":
    main()
