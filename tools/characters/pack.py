#!/usr/bin/env python3
"""Pack the generated character sheets for the repo.

Input:  a folder with the full-size PNGs from Higgsfield, named
        <figure>_<variant>.png (e.g. player_1.png, opp07_3.png). Figures
        that are not in it keep the sheets they have.
Output: art/characters/sheets/<figure>/<figure>_<variant>.jpg  (1600 px wide)
        art/characters/overview_<n>.jpg   (6 figures per page, 4 variants per row)

    python3 tools/characters/pack.py RAW_DIR
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "art", "characters")
SHEET_W = 1600
JPG_Q = 85
PER_PAGE = 6
CELL_W = 600
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def main():
    raw = sys.argv[1]
    data = json.load(open(os.path.join(OUT, "cast.json")))
    cast, variants = data["cast"] + data["later"], data["variants"]
    count = lambda c: c.get("variants", variants)

    for c in cast:
        d = os.path.join(OUT, "sheets", c["id"])
        os.makedirs(d, exist_ok=True)
        for v in range(1, count(c) + 1):
            png = os.path.join(raw, f"{c['id']}_{v}.png")
            if not os.path.exists(png):
                continue
            im = Image.open(png).convert("RGB")
            h = round(im.height * SHEET_W / im.width)
            im.resize((SHEET_W, h), Image.LANCZOS).save(
                os.path.join(d, f"{c['id']}_{v}.jpg"), quality=JPG_Q, optimize=True)

    font = ImageFont.truetype(FONT, 22)
    cell_h = round(CELL_W * 1536 / 2720)
    head = 34
    pages = [cast[i:i + PER_PAGE] for i in range(0, len(cast), PER_PAGE)]
    for n, page in enumerate(pages, 1):
        sheet = Image.new("RGB", (CELL_W * variants, (head + cell_h) * len(page)), "white")
        draw = ImageDraw.Draw(sheet)
        for r, c in enumerate(page):
            y = r * (head + cell_h)
            draw.rectangle((0, y, sheet.width, y + head - 1), fill=(240, 240, 240))
            draw.text((8, y + 5), f"{c['id']}   {c['label']}   {c['body']}", fill="black", font=font)
            for v in range(1, count(c) + 1):
                im = Image.open(os.path.join(OUT, "sheets", c["id"], f"{c['id']}_{v}.jpg"))
                sheet.paste(im.resize((CELL_W, cell_h), Image.LANCZOS), ((v - 1) * CELL_W, y + head))
        sheet.save(os.path.join(OUT, f"overview_{n}.jpg"), quality=82, optimize=True)
    print(f"{len(cast)} figures, {sum(map(count, cast))} sheets, {len(pages)} overview pages")


if __name__ == "__main__":
    main()
