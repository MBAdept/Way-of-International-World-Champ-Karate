"""Pack the drawn frames from the motion test for Godot.

    python3 tools/motion_test/pack_drawn.py

Reads art/motion_test/<anim>/NNN.png (600x580 cells, written by cut.py) for
every animation that has all its frames there, and writes
assets/karateka_drawn/. A missing frame is taken from another animation when
their Blender frames are the same pose (the crouch before a somersault is the
crouch before a jump).

    drawn_N.png         atlas pages (trimmed frames)
    drawn_frames.tres   SpriteFrames with the same animation names, frame counts
                        and speeds as the Blender sprite, so the karateka can
                        swap its look per animation (scripts/karateka.gd)

Timing, travel, body points and hit windows stay in assets/karateka/karateka.json.
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(REPO, "art", "motion_test")
OUT = os.path.join(REPO, "assets", "karateka_drawn")
META = os.path.join(REPO, "assets", "karateka", "karateka.json")
BLENDER = os.path.join(REPO, "build", "frames")
PAGE = 2048
PAD = 3
SAME_POSE = 2.5      # mean difference of two Blender frames (0..255) that count as one pose


def blender(anim, i, cache={}):
    if (anim, i) not in cache:
        cache[anim, i] = np.asarray(Image.open(os.path.join(BLENDER, anim, "%03d.png" % i)).convert("RGBA"), np.int16)
    return cache[anim, i]


def available(meta):
    """Animations whose frames are all drawn, in the sprite's order, with the
    cell file for each frame."""
    own = {(anim, i): os.path.join(SRC, anim, "%03d.png" % i)
           for anim, a in meta["animations"].items() for i in range(a["frames"])}
    own = {k: p for k, p in own.items() if os.path.exists(p)}
    out = {}
    for anim, a in meta["animations"].items():
        paths = []
        for i in range(a["frames"]):
            p = own.get((anim, i))
            if p is None and any(k[0] == anim for k in own):
                for (other, j), q in own.items():
                    if other != anim and np.abs(blender(anim, i) - blender(other, j)).mean() < SAME_POSE:
                        print("%s/%03d: same pose as %s/%03d, taking its cell" % (anim, i, other, j))
                        p = q
                        break
            paths.append(p)
        if None in paths:
            print("not drawn yet: %s (%d of %d frames)" % (anim, sum(p is not None for p in paths), len(paths)))
        else:
            out[anim] = paths
    return out


def load(path, meta):
    """One frame, with the cloth made neutral. The drawn cloth has yellowish and
    pinkish stains; on the white gi nobody sees them, but in a dyed one they
    would count as skin (assets/gi_tint.gdshader) and stay light."""
    img = np.asarray(Image.open(path).convert("RGBA"))
    if os.path.basename(os.path.dirname(path)).startswith("ref_"):
        return img      # the referee is never dyed
    f = img[..., :3].astype(np.float32)
    top = np.maximum(f.max(-1), 1.0)
    warm = (f[..., 0] - f[..., 2]) / top
    lum = f @ np.array([0.30, 0.59, 0.11], np.float32)
    anim, i = os.path.basename(os.path.dirname(path)), int(os.path.basename(path)[:3])
    x, y = meta["animations"][anim]["points"]["head"][i]
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    far = np.hypot(xx - meta["anchor"][0] - x, yy - meta["anchor"][1] + y)
    # real skin is an area of strong colour (a narrow one in the neckline); what
    # lies next to it is its light and shade
    strong = Image.fromarray(((warm > 0.33) & (lum > 50) & (img[..., 3] > 150)).astype(np.uint8) * 255)
    wide, narrow = (np.asarray(strong.filter(ImageFilter.MinFilter(n)).filter(ImageFilter.MaxFilter(n))) for n in (5, 3))
    skin = Image.fromarray(np.where(far < 95, narrow, wide)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1))
    cloth = (1.0 - np.asarray(skin, np.float32) / 255) * np.clip((lum - 45) / 30, 0, 1)
    cloth *= np.clip((far - 36) / 6, 0, 1)                      # not the hair
    keep = np.minimum(1.0, 0.07 / np.maximum(np.abs(warm), 0.001))
    keep = (1 - cloth * (1 - keep))[..., None]
    out = img.copy()
    out[..., :3] = (lum[..., None] * (1 - keep) + f * keep).clip(0, 255)
    return out


def main():
    meta = json.load(open(META))
    cell_w, cell_h = meta["cell"]
    ANIMS = available(meta)
    items, by_path = [], {}
    for anim, paths in ANIMS.items():
        for p in paths:
            if p in by_path:          # a cell shared by two animations is packed once
                continue
            img = load(p, meta)
            assert img.shape[:2] == (cell_h, cell_w), (p, img.shape)
            ys, xs = np.where(img[..., 3] > 2)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            by_path[p] = {"img": img[y0:y1, x0:x1], "trim": (int(x0), int(y0), int(x1 - x0), int(y1 - y0))}
            items.append(by_path[p])

    # shelf packing, tallest first
    pages = []
    for it in sorted(items, key=lambda it: -it["trim"][3]):
        w, h = it["trim"][2] + PAD, it["trim"][3] + PAD
        placed = False
        for pi, pg in enumerate(pages):
            for sh in pg["shelves"]:
                if sh["h"] >= h and sh["x"] + w <= PAGE:
                    it["page"], it["pos"] = pi, (sh["x"], sh["y"])
                    sh["x"] += w
                    placed = True
                    break
            if not placed and pg["y"] + h <= PAGE:
                pg["shelves"].append({"x": w, "y": pg["y"], "h": h})
                it["page"], it["pos"] = pi, (0, pg["y"])
                pg["y"] += h
                placed = True
            if placed:
                break
        if not placed:
            pages.append({"shelves": [{"x": w, "y": 0, "h": h}], "y": h})
            it["page"], it["pos"] = len(pages) - 1, (0, 0)

    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.startswith("drawn_") and old.endswith(".png"):
            os.remove(os.path.join(OUT, old))
    for pi, pg in enumerate(pages):
        used_w = max(sh["x"] for sh in pg["shelves"])
        canvas = np.zeros(((pg["y"] + 3) // 4 * 4, (used_w + 3) // 4 * 4, 4), np.uint8)
        for it in items:
            if it["page"] == pi:
                x, y = it["pos"]
                h, w = it["img"].shape[:2]
                canvas[y:y + h, x:x + w] = it["img"]
        Image.fromarray(canvas, "RGBA").save(os.path.join(OUT, "drawn_%d.png" % pi), optimize=True)
        print("page %d: %dx%d" % (pi, canvas.shape[1], canvas.shape[0]))
    for old in os.listdir(OUT):
        if old.endswith(".png.import") and not os.path.exists(os.path.join(OUT, old[:-7])):
            os.remove(os.path.join(OUT, old))

    lines = ['[gd_resource type="SpriteFrames" load_steps=%d format=3]\n' % (len(pages) + len(items) + 1)]
    for pi in range(len(pages)):
        lines.append('[ext_resource type="Texture2D" path="res://assets/karateka_drawn/drawn_%d.png" id="page%d"]'
                     % (pi, pi))
    lines.append("")
    anims = []
    for anim, paths in ANIMS.items():
        a = meta["animations"][anim]
        frames = []
        for i, p in enumerate(paths):
            it = by_path[p]
            sid = "%s_%02d" % (anim, i)
            tx, ty, tw, th = it["trim"]
            x, y = it["pos"]
            lines.append('[sub_resource type="AtlasTexture" id="%s"]' % sid)
            lines.append('atlas = ExtResource("page%d")' % it["page"])
            lines.append("region = Rect2(%d, %d, %d, %d)" % (x, y, tw, th))
            lines.append("margin = Rect2(%d, %d, %d, %d)\n" % (tx, ty, cell_w - tw, cell_h - th))
            frames.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % sid)
        anims.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %.1f\n}'
                     % (", ".join(frames), "true" if a["loop"] else "false", anim, float(a["fps"])))
    lines.append("[resource]")
    lines.append("animations = [%s]" % ", ".join(anims))
    with open(os.path.join(OUT, "drawn_frames.tres"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("packed %d cells for %d animations on %d pages" % (len(items), len(ANIMS), len(pages)))


if __name__ == "__main__":
    main()
