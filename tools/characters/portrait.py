#!/usr/bin/env python3
"""Portrait of the player's figure for the choice of fighters. The other figures have
their heads on assets/heads_drawn/faces.png; the player's own one is part of his frames,
so it is cut out of the character sheet, along the line of head_marks.json.

    python3 tools/characters/portrait.py        -> assets/title/naoki.png
"""
import json
import cv2
import numpy as np

FULL = 2720                     # width of the picture the marks were set in
SIZE = 0.80                     # his head is drawn larger than the others
marks = json.load(open("art/characters/head_marks.json"))["player"]
sheet = cv2.imread("art/characters/sheets/" + marks["sheet"])
s = sheet.shape[1] / FULL
m = marks["front"]
at = lambda p: (np.array(p) + m["at"]) * s
x0, y0 = (at(m["eye"]) - (70, 90)).astype(int)
pic = sheet[max(y0, 0):int(at(m["chin"])[1]) + 4, x0:x0 + 140].astype(np.float32)
y0 = max(y0, 0)

# paper: everything bright that hangs together with the upper edge
bright = (pic.min(-1) > 205).astype(np.uint8)
lab = cv2.connectedComponents(bright)[1]
paper = np.isin(lab, [v for v in np.unique(lab[0]) if v]).astype(np.uint8)
edge = cv2.dilate(paper, np.ones((5, 5), np.uint8)) > 0
a = np.where(paper > 0, 0.0, np.where(edge, np.clip((235.0 - pic.min(-1)) / 150.0, 0, 1), 1.0)).astype(np.float32)
# below the cut line there is the neck
line = np.array([at(p) - (x0, y0) for p in m["cut"]], np.float32)
below = np.zeros(a.shape, np.uint8)
h, w = a.shape
poly = np.vstack([[(0, line[0][1])], line, [(w, line[-1][1]), (w, h), (0, h)]]).astype(np.int32)
cv2.fillPoly(below, [poly], 1)
a *= 1 - cv2.GaussianBlur(below.astype(np.float32), (0, 0), 0.8)
a = np.clip(a, 0, 1)
rgb = np.clip((pic - 250.0 * (1 - a[..., None])) / np.maximum(a[..., None], 0.05), 0, 255)      # without the paper behind the edge
ys, xs = np.where(a > 0.03)
cut = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
out = np.dstack([rgb * a[..., None], a * 255])[cut]
out = cv2.resize(out, None, fx=SIZE, fy=SIZE, interpolation=cv2.INTER_AREA)
out[..., :3] /= np.maximum(out[..., 3:] / 255.0, 0.004)
cv2.imwrite("assets/title/naoki.png", np.clip(out, 0, 255).round().astype(np.uint8))
