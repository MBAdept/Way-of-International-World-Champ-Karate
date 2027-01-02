"""The world map between the places: relief, coasts and borders, the outlines of
the eighteen countries and their flags.

    python3 -I tools/map/make_map.py IN [map] [shapes] [flags]

IN holds the sources, all of them free to use (see README.md next to this file):
    tiles/5/X_Y.png                         heights and depths, zoom 5
    geo/ne_10m_admin_0_countries_deu.geojson, geo/ne_10m_lakes.geojson
    blue_marble.jpg                         colours of the land
    flags/XX.svg
Needs numpy, scipy and Pillow, for the flags also Chromium.

Projection: Gall's stereographic one, 84 degrees north to 59 south. That is just
16:9, and countries far north are not blown up as much as in Mercator's. The
picture begins at 169 degrees west, in the Bering Strait, and joins up there.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(REPO, "assets", "map")
IN = sys.argv[1]
WHAT = sys.argv[2:] or ["map", "shapes", "flags"]

WIDTH = 4096            # of the finished map
SS = 2                  # drawn twice as big
WEST, NORTH, SOUTH = -169.0, 84.0, -59.0
Y = lambda lat: (1 + 2 ** -0.5) * np.tan(np.radians(lat) / 2)      # noqa: E731
LAT = lambda y: np.degrees(2 * np.arctan(y / (1 + 2 ** -0.5)))    # noqa: E731
ROUND = 2 * np.pi * 2 ** -0.5                                     # once around the equator
HEIGHT = int(round(WIDTH * (Y(NORTH) - Y(SOUTH)) / ROUND))

# Country: part of it shown big on the card [west, south, east, north], the rest
# of it (far islands, overseas) only on the map. map: the part that gets the flag there.
PLACES = {
    "jp": ("JPN", [128.5, 30.2, 146.2, 45.7], [122, 24, 149, 46]),
    "es": ("ESP", [-9.6, 35.9, 4.6, 44.0], [-18.5, 27, 4.6, 44]),
    "pl": ("POL", [13.9, 48.9, 24.3, 55.0], [13.9, 48.9, 24.3, 55.0]),
    "pe": ("PER", [-81.6, -18.5, -68.5, 0.1], [-81.6, -18.5, -68.5, 0.1]),
    "mg": ("MDG", [43.0, -25.8, 50.7, -11.8], [43.0, -25.8, 50.7, -11.8]),
    "us": ("USA", [-125, 24.3, -66.8, 49.5], [-168.9, 18.5, -66.8, 71.5]),
    "kr": ("KOR", [125.6, 33.0, 129.7, 38.7], [124.5, 33.0, 131.0, 38.7]),
    "au": ("AUS", [112.8, -43.8, 153.8, -10.0], [112.8, -43.8, 153.8, -10.0]),
    "eg": ("EGY", [24.6, 21.9, 37.0, 31.8], [24.6, 21.9, 37.0, 31.8]),
    "no": ("NOR", [4.3, 57.8, 31.3, 71.3], [4.3, 57.8, 31.3, 71.3]),
    "br": ("BRA", [-74.1, -33.9, -34.6, 5.4], [-74.1, -33.9, -34.6, 5.4]),
    "tr": ("TUR", [25.6, 35.7, 44.9, 42.2], [25.6, 35.7, 44.9, 42.2]),
    "ca": ("CAN", [-141.1, 41.6, -52.5, 83.2], [-141.1, 41.6, -52.5, 83.2]),
    "na": ("NAM", [11.7, -29.0, 25.3, -16.9], [11.7, -29.0, 25.3, -16.9]),
    "at": ("AUT", [9.5, 46.3, 17.2, 49.1], [9.5, 46.3, 17.2, 49.1]),
    "in": ("IND", [68.0, 6.6, 97.5, 35.6], [68.0, 6.6, 97.5, 35.6]),
    "jm": ("JAM", [-78.45, 17.6, -76.1, 18.6], [-78.45, 17.6, -76.1, 18.6]),
    "co": ("COL", [-79.1, -4.3, -66.8, 12.6], [-79.1, -4.3, -66.8, 12.6]),
}


def mx(lon, w):
    """Longitude -> column of a map w wide."""
    return ((np.asarray(lon) - WEST) % 360.0) / 360.0 * w


def my(lat, w):
    return (Y(NORTH) - Y(np.asarray(lat))) / ROUND * w


def features(name):
    with open(os.path.join(IN, "geo", name)) as f:
        return json.load(f)["features"]


def rings(feature):
    """Polygons of a feature, each a list of rings (first one outside) of lon, lat."""
    g = feature["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return [[np.asarray(r, float)[:, :2] for r in p] for p in polys]


def draw(img, polys, place, value=255, hole=0):
    d = ImageDraw.Draw(img)
    for p in polys:
        for i, r in enumerate(p):
            d.polygon([tuple(q) for q in place(r)], fill=hole if i else value)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, np.float32) - a) * t[..., None]


# ------------------------------------------------------------------ map ----
def heights(w, h):
    """Metres above the sea for every pixel, taken from the Mercator tiles."""
    n = 32 * 256
    big = np.zeros((n, n), np.float32)
    for y in range(32):
        for x in range(32):
            t = np.asarray(Image.open(os.path.join(IN, "tiles", "5", "%d_%d.png" % (x, y))).convert("RGB"), np.float32)
            big[y * 256:y * 256 + 256, x * 256:x * 256 + 256] = t[..., 0] * 256 + t[..., 1] + t[..., 2] / 256 - 32768
    lat = LAT(Y(NORTH) - (np.arange(h) + 0.5) / w * ROUND)
    row = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * n - 0.5
    col = ((WEST + (np.arange(w) + 0.5) / w * 360 + 180) / 360 % 1) * n - 0.5
    return ndi.map_coordinates(big, np.meshgrid(row, col, indexing="ij"), order=1, mode="grid-wrap")


def shade(z, scale, toward=(-0.62, -0.62, 0.48)):
    """Light from the upper left on the slopes, 0 = flat."""
    gx = np.gradient(z, axis=1) * scale
    gy = np.gradient(z, axis=0) * scale
    n = np.sqrt(gx * gx + gy * gy + 1)
    return ((-gx * toward[0] - gy * toward[1] + toward[2]) / n - toward[2]).astype(np.float32)


def world():
    w, h = WIDTH * SS, HEIGHT * SS
    z = heights(w, h)
    lat = LAT(Y(NORTH) - (np.arange(h, dtype=np.float32) + 0.5) / w * ROUND)[:, None]
    countries = features("ne_10m_admin_0_countries_deu.geojson")
    land, greenland = Image.new("L", (w, h)), Image.new("L", (w, h))

    def place(r):
        x = (r[:, 0] - WEST) / 360 * w
        return np.c_[x + (w if x.mean() < 0 else 0), my(np.clip(r[:, 1], -75, 84.5), w)]
    lines = Image.new("L", (w, h))
    pen = ImageDraw.Draw(lines)
    for f in countries:
        if f["properties"]["ADM0_A3"] == "ATA":
            continue
        for p in rings(f):
            p = [place(r) for r in p]
            draw(land, [p], lambda r: r)
            if f["properties"]["ADM0_A3"] == "GRL":
                draw(greenland, [p], lambda r: r)
            # the part of Chukotka beyond the left edge
            if p[0][:, 0].max() > w:
                draw(land, [p], lambda r: r - [w, 0])
            for r in p:
                pen.line([tuple(q) for q in r], fill=255, width=3)
    for f in features("ne_10m_lakes.geojson"):
        if f["properties"]["scalerank"] <= 3:
            draw(land, [[place(r) for r in p] for p in rings(f)], lambda r: r, 0, 255)
    land = np.asarray(land) > 127
    lines = ndi.gaussian_filter(np.asarray(lines, np.float32) / 255, 0.7)
    inside = np.minimum(ndi.distance_transform_edt(land), 400).astype(np.float32)
    outside = np.minimum(ndi.distance_transform_edt(~land), 400).astype(np.float32)

    # ---- land: colours of the real one, painted with a broad brush
    bm = np.asarray(Image.open(os.path.join(IN, "blue_marble.jpg")).convert("RGB").resize((2048, 1024), Image.LANCZOS), np.float32) / 255
    row = (90 - lat[:, 0]) / 180 * 1024 - 0.5
    col = (WEST + (np.arange(w) + 0.5) / w * 360 + 180) / 360 % 1 * 2048 - 0.5
    grid = np.meshgrid(row, col, indexing="ij")
    wet = (bm[..., 2] > bm[..., 0] * 1.12) & (bm[..., 2] > bm[..., 1] * 1.05)          # water would bleed into the coasts
    weight = ndi.gaussian_filter((~wet).astype(np.float32), 3.0, mode="wrap") + 1e-4
    blur = lambda v: ndi.map_coordinates(ndi.gaussian_filter(v * ~wet, 3.0, mode="wrap") / weight, grid, order=1, mode="grid-wrap")  # noqa: E731
    r, g, b = (blur(bm[..., i]) for i in range(3))
    dry = smooth((r - g) / (r + g + 0.02), -0.06, 0.13) * smooth(r + g + b, 0.45, 1.25)
    snow = smooth(np.minimum(np.minimum(r, g), b), 0.34, 0.60) * smooth(lat, 43, 52)
    red = smooth((r - g) / (r + g + 0.02), 0.13, 0.24)
    forest, meadow = np.float32([0.25, 0.41, 0.29]), np.float32([0.52, 0.60, 0.38])
    sand, ochre, taiga, tundra, ice = [0.85, 0.74, 0.53], [0.79, 0.55, 0.37], [0.37, 0.48, 0.38], [0.62, 0.63, 0.52], [0.93, 0.95, 0.97]
    c = mix(np.broadcast_to(forest, (h, w, 3)).copy(), meadow, smooth(r + g + b, 0.30, 0.75))
    c = mix(c, sand, dry)
    c = mix(c, ochre, red * 0.8)
    # the picture was taken in winter: no snow on the plains of the north
    cold = mix(np.broadcast_to(np.float32(taiga), (h, w, 3)).copy(), tundra, smooth(np.abs(lat) + z / 400, 62, 71) * np.ones_like(z))
    greenland = smooth(ndi.gaussian_filter(np.asarray(greenland, np.float32) / 255, 16), 0.72, 0.97)
    c = mix(c, [0, 0, 0], snow) + cold * snow[..., None]
    high = smooth(z, 1400, 4200)
    c = mix(c, [0.66, 0.60, 0.52], high * 0.55)
    line = np.interp(np.abs(lat), [0, 32, 40, 46, 60, 70, 80], [4900, 5600, 4100, 2600, 1500, 800, 100])  # above it there is snow all year
    c = mix(c, ice, np.maximum(smooth(z, line - 300, line + 900) * 0.9, np.maximum(greenland, smooth(lat, 76, 79) * 0.75)))
    relief = shade(ndi.gaussian_filter(z, 1.2), 1 / 900) * 0.75 + shade(ndi.gaussian_filter(z, 7), 1 / 260) * 0.45
    c *= (1 + np.clip(relief, -0.62, 0.55))[..., None]
    c = mix(c, [0.13, 0.14, 0.13], lines * 0.20)                                          # borders, only just there
    c = mix(c, [1.0, 0.93, 0.76], np.exp(-inside / 3.0) * 0.50)                          # a bright hem along the coast

    # ---- sea
    deep = np.clip(-z, 0, 6500)
    s = mix(np.broadcast_to(np.float32([0.24, 0.52, 0.60]), (h, w, 3)).copy(), [0.10, 0.31, 0.44], smooth(deep, 20, 1800))
    s = mix(s, [0.050, 0.19, 0.32], smooth(deep, 1800, 5600))
    s *= (1 + np.clip(shade(ndi.gaussian_filter(z, 4), 1 / 1100), -0.3, 0.3) * 0.9)[..., None]
    s = mix(s, [0.56, 0.78, 0.78], np.exp(-outside / 9.0) * 0.55)
    s *= (1 - 0.30 * np.exp(-((np.roll(outside, (7, 7), (0, 1))) / 5.0) ** 2))[..., None]  # the land casts a little shadow
    img = np.where(land[..., None], c, s)

    # ---- the net of the globe, every 15 degrees
    y = np.arange(h)[:, None] + 0.5
    x = np.arange(w)[None, :] + 0.5
    net = np.zeros((h, w), np.float32)
    for lo in range(-180, 180, 15):
        net = np.maximum(net, np.clip(1.6 - np.abs(x - mx(lo, w)), 0, 1) * 0.8)
    for la in range(-45, 90, 15):
        net = np.maximum(net, np.clip(1.6 - np.abs(y - my(la, w)), 0, 1) * (1.6 if la == 0 else 0.8))
    img = mix(img, [0.95, 0.95, 0.85], net * np.where(land, 0.07, 0.11))
    img = img.reshape(HEIGHT, SS, WIDTH, SS, 3).mean((1, 3))
    img = mix(img, [0.45, 0.45, 0.45], np.zeros((HEIGHT, WIDTH), np.float32))
    grey = img.mean(-1, keepdims=True)
    img = grey + (img - grey) * 0.92
    noise = np.random.default_rng(3).normal(0, 0.006, (HEIGHT, WIDTH, 1))                 # against bands in the sea
    Image.fromarray((np.clip(img + noise, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, "world.jpg"), quality=91, subsampling=0)
    print("world.jpg", WIDTH, HEIGHT)


# --------------------------------------------------------------- shapes ----
def outline(polys, box, place, size, reach):
    """Distance to the border, 127 = on it, more = inside; reach in pixels."""
    k = 4
    w, h = size
    img = Image.new("L", (w * k, h * k))
    west, south, east, north = box
    for p in polys:
        r = p[0]
        if r[:, 0].min() > east or r[:, 0].max() < west or r[:, 1].min() > north or r[:, 1].max() < south:
            continue
        if not (west - 0.5 <= r[:, 0].mean() <= east + 0.5 and south - 0.5 <= r[:, 1].mean() <= north + 0.5):
            continue
        draw(img, [[place(q) * k for q in p]], lambda q: q)
    m = np.asarray(img) > 127
    d = np.where(m, ndi.distance_transform_edt(m) - 0.5, 0.5 - ndi.distance_transform_edt(~m)).astype(np.float32) / k
    d = d.reshape(h, k, w, k).mean((1, 3))
    return Image.fromarray(np.clip(127.5 + d / reach * 127.5, 0, 255).astype(np.uint8))


def shapes():
    """XX_map.png in the projection of the map, XX_card.png as the country looks
    from above. Where they lie is written to data/countries.json."""
    found = {f["properties"]["ADM0_A3"]: f for f in features("ne_10m_admin_0_countries_deu.geojson")}
    book = {}
    for code, (iso, near, far) in PLACES.items():
        polys = rings(found[iso])
        # on the map: pixels of a map 1920 wide, `fine` times as many in the picture
        margin = 9.0
        x0, x1 = mx(far[0], 1920) - margin, mx(far[2], 1920) + margin
        y0, y1 = my(far[3], 1920) - margin, my(far[1], 1920) + margin
        fine = min(8.0, 1000.0 / max(x1 - x0, y1 - y0))
        size = int(np.ceil((x1 - x0) * fine)), int(np.ceil((y1 - y0) * fine))
        pic = outline(polys, far, lambda r: np.c_[((r[:, 0] - WEST) / 360 * 1920 - x0) * fine, (my(r[:, 1], 1920) - y0) * fine], size, 8.0 * fine)
        pic.save(os.path.join(OUT, code + "_map.png"), optimize=True)
        on_map = [x0, y0, size[0] / fine, size[1] / fine]
        west, east, top, bottom = mx(near[0], 1920), mx(near[2], 1920), my(near[3], 1920), my(near[1], 1920)
        body = [(west - x0) / on_map[2], (top - y0) / on_map[3], (east - west) / on_map[2], (bottom - top) / on_map[3]]
        # on the card: the longer side of the country is 480 pixels
        squeeze = np.cos(np.radians((near[1] + near[3]) / 2))
        k = 480 / max((near[2] - near[0]) * squeeze, near[3] - near[1])
        edge = 22
        size = int(np.ceil((near[2] - near[0]) * squeeze * k)) + 2 * edge, int(np.ceil((near[3] - near[1]) * k)) + 2 * edge
        pic = outline(polys, near, lambda r: np.c_[(r[:, 0] - near[0]) * squeeze * k + edge, (near[3] - r[:, 1]) * k + edge], size, 20.0)
        pic.save(os.path.join(OUT, code + "_card.png"), optimize=True)
        book[code] = {"map": [round(float(v), 3) for v in on_map], "body": [round(float(v), 4) for v in body], "card": [near[0], near[3], round(float(squeeze * k), 4), round(float(k), 4), edge]}
        print(code, size, [round(float(v)) for v in on_map])
    with open(os.path.join(REPO, "data", "countries.json"), "w") as f:
        note = "Von tools/map/make_map.py erzeugt. map = Lage des Umrisses auf der Karte in px bei 1920 px Kartenbreite (x, y, Breite, Hoehe). body = der Teil davon, ueber den sich die Flagge spannt. card = Umriss auf der Tafel: Laenge und Breite der Ecke oben links, px je Grad nach Osten und Sueden, Rand."
        f.write('{\n  "_comment": %s,\n  "projection": %s,\n' % (json.dumps(note), json.dumps({"west": WEST, "north": NORTH, "south": SOUTH})))
        f.write(",\n".join('  "%s": %s' % (c, json.dumps(v)) for c, v in book.items()) + "\n}\n")


# ---------------------------------------------------------------- flags ----
def flags():
    js = """
const {chromium} = require('playwright'); const fs = require('fs');
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 720, height: 720}});
for (const c of %s) { const d = 'data:image/svg+xml;base64,' + fs.readFileSync(process.argv[2] + '/' + c + '.svg').toString('base64');
  await p.setContent('<body style="margin:0"><img id=i style="display:block;width:600px;height:auto" src="' + d + '">'); await p.waitForFunction(() => document.getElementById('i').complete);
  await p.locator('#i').screenshot({path: process.argv[3] + '/' + c + '_flag.png'}); } await b.close(); })();""" % json.dumps(list(PLACES))
    script = os.path.join(os.environ.get("TMPDIR", "/tmp"), "flags.js")
    with open(script, "w") as f:
        f.write(js)
    subprocess.run(["node", script, os.path.abspath(os.path.join(IN, "flags")), OUT], check=True)
    os.remove(script)
    for c in PLACES:
        p = os.path.join(OUT, c + "_flag.png")
        im = Image.open(p).convert("RGB")
        im = im.crop((0, 0, im.width, im.height - 1))       # the last line may be half a pixel
        im.save(p, optimize=True)
        print(c, im.size)


os.makedirs(OUT, exist_ok=True)
for job in WHAT:
    {"map": world, "shapes": shapes, "flags": flags}[job]()
