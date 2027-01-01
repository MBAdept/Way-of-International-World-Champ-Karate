"""Packs the belt masks of both looks for the game: one grey page per look and
the place of every frame on it.

    python3 tools/characters/belts.py

Reads   build/belt/<move>/NNN.png       rendered by tools/blender/belt.py
        art/belt_masks/<move>/NNN.png   drawn look (see art/belt_masks/README.md)
Writes  assets/belt/{blender,drawn}.png and assets/belt/belts.json:
        look -> move -> [[x, y on the page, width, height, left, top seen from
        the fighter's origin], ...]; [] = the belt cannot be seen in this frame.
A mask is white where the belt is; scripts/belt_look.gd hands it to the shader.
"""
import glob
import json
import os

import numpy as np
from PIL import Image

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(REPO, "assets", "belt")
SOURCES = {"blender": "build/belt", "drawn": "art/belt_masks"}
WIDTH = 2048
## empty pixels between two masks, so that the filter never reads a neighbour
GAP = 2


def pieces(folder):
    for move in sorted(os.listdir(folder)):
        files = sorted(glob.glob(os.path.join(folder, move, "*.png")))
        for i, path in enumerate(files):
            assert os.path.basename(path) == "%03d.png" % i, path
            mask = np.asarray(Image.open(path).convert("L"))
            ys, xs = np.nonzero(mask > 8)
            if len(ys) == 0:
                yield move, i, None, 0, 0
                continue
            x0, x1, y0, y1 = xs.min() - 1, xs.max() + 2, ys.min() - 1, ys.max() + 2      # with an empty rim
            yield move, i, mask[y0:y1, x0:x1], int(x0), int(y0)


def pack(folder, anchor):
    found = list(pieces(folder))
    boxes = {move: [] for move, *_ in found}
    for move, *_ in found:
        boxes[move].append([])
    x = y = row = 0
    placed = []
    for move, i, mask, left, top in sorted((p for p in found if p[2] is not None), key=lambda p: (-p[2].shape[0], p[0], p[1])):
        h, w = mask.shape
        if x + w > WIDTH:
            x, y, row = 0, y + row + GAP, 0
        placed.append((x, y, mask))
        boxes[move][i] = [x, y, w, h, left - anchor[0], top - anchor[1]]
        x, row = x + w + GAP, max(row, h)
    page = np.zeros((y + row, WIDTH), np.uint8)
    for x, y, mask in placed:
        page[y:y + mask.shape[0], x:x + mask.shape[1]] = mask
    return page, boxes


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(REPO, "assets", "karateka", "karateka.json")) as f:
        anchor = json.load(f)["anchor"]
    data = {}
    for look, folder in SOURCES.items():
        page, data[look] = pack(os.path.join(REPO, folder), anchor)
        Image.fromarray(page).save(os.path.join(OUT, look + ".png"), optimize=True)
        count = [len(v) for v in data[look].values()]
        empty = ["%s_%02d" % (m, i) for m, v in data[look].items() for i, b in enumerate(v) if not b]
        print("%-8s %d moves, %d frames, page %d x %d, without a belt: %s" % (look, len(count), sum(count), page.shape[1], page.shape[0], " ".join(empty) or "-"))
    with open(os.path.join(OUT, "belts.json"), "w") as f:
        f.write("{\n" + ",\n".join(' "%s": {\n%s\n }' % (look, ",\n".join('  "%s": %s' % (m, json.dumps(v, separators=(",", ":"))) for m, v in boxes.items()))
                                  for look, boxes in data.items()) + "\n}\n")


if __name__ == "__main__":
    main()
