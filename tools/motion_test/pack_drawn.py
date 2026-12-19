"""Pack the drawn frames from the motion test for Godot.

    python3 tools/motion_test/pack_drawn.py

Reads art/motion_test/<anim>/NNN.png (600x580 cells, written by cut.py) for
every animation that has all its frames there, and writes
assets/karateka_drawn/:

    drawn_N.png         atlas pages (trimmed frames)
    drawn_frames.tres   SpriteFrames with the same animation names, frame counts
                        and speeds as the Blender sprite, so the karateka can
                        swap its look per animation (scripts/karateka.gd)

Timing, travel, body points and hit windows stay in assets/karateka/karateka.json.
"""
import json
import os

import numpy as np
from PIL import Image

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(REPO, "art", "motion_test")
OUT = os.path.join(REPO, "assets", "karateka_drawn")
META = os.path.join(REPO, "assets", "karateka", "karateka.json")
PAGE = 2048
PAD = 3


def available(meta):
    """Animations with all their frames in art/motion_test, in the sprite's order."""
    names = []
    for anim, a in meta["animations"].items():
        d = os.path.join(SRC, anim)
        if all(os.path.exists(os.path.join(d, "%03d.png" % i)) for i in range(a["frames"])):
            names.append(anim)
        else:
            print("not drawn yet:", anim)
    return names


def main():
    meta = json.load(open(META))
    cell_w, cell_h = meta["cell"]
    ANIMS = available(meta)
    items = []
    for anim in ANIMS:
        n = meta["animations"][anim]["frames"]
        for i in range(n):
            img = np.asarray(Image.open(os.path.join(SRC, anim, "%03d.png" % i)).convert("RGBA"))
            assert img.shape[:2] == (cell_h, cell_w), (anim, i, img.shape)
            ys, xs = np.where(img[..., 3] > 2)
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            items.append({"anim": anim, "i": i, "img": img[y0:y1, x0:x1],
                          "trim": (int(x0), int(y0), int(x1 - x0), int(y1 - y0))})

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

    lookup = {(it["anim"], it["i"]): it for it in items}
    lines = ['[gd_resource type="SpriteFrames" load_steps=%d format=3]\n' % (len(pages) + len(items) + 1)]
    for pi in range(len(pages)):
        lines.append('[ext_resource type="Texture2D" path="res://assets/karateka_drawn/drawn_%d.png" id="page%d"]'
                     % (pi, pi))
    lines.append("")
    anims = []
    for anim in ANIMS:
        a = meta["animations"][anim]
        frames = []
        for i in range(a["frames"]):
            it = lookup[(anim, i)]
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
    print("packed %d frames of %d animations on %d pages" % (len(items), len(ANIMS), len(pages)))


if __name__ == "__main__":
    main()
