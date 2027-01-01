# Weltkarte

[`make_map.py`](make_map.py) baut alles in `assets/map` und `data/countries.json`:

| Ergebnis | Inhalt |
|---|---|
| `world.jpg` | Relief der Erde, Küsten und Ländergrenzen |
| `XX_map.png` | Umriss eines Landes in der Projektion der Karte |
| `XX_card.png` | derselbe Umriss groß, für die Tafel |
| `XX_flag.png` | seine Flagge |
| `data/countries.json` | wo die Umrisse auf der Karte liegen |

Die Umrisse sind Abstandsbilder: Mittelgrau ist die Grenze, heller ist innen. So bleiben
sie in jeder Größe scharf, und die Shader (`land.gdshader`) zeichnen daraus Füllung,
Rand und Leuchten.

```bash
python3 -I tools/map/make_map.py QUELLEN            # alles
python3 -I tools/map/make_map.py QUELLEN shapes     # nur die Umrisse
```

Gebraucht werden numpy, scipy und Pillow, für die Flaggen auch Chromium. Welche Dateien
im Ordner `QUELLEN` liegen müssen, steht am Anfang des Skripts.

Die Projektion ist die stereographische Zylinderprojektion nach Gall, von 84° Nord bis
59° Süd. Sie füllt genau ein Bild in 16 : 9 und bläst den Norden weniger auf als
Mercator. Der linke Rand liegt in der Beringstraße (169° West).

## Quellen

| Daten | Herkunft | Nutzung |
|---|---|---|
| Höhen und Meerestiefen | [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), Zoomstufe 5 | frei mit Nachweis, siehe unten |
| Länder, Grenzen, Seen | [Natural Earth](https://www.naturalearthdata.com/), 1 : 10 Mio., Ländergrenzen in der deutschen Fassung (`_deu`) | gemeinfrei |
| Farben des Landes | NASA Blue Marble, in der Fassung aus dem npm-Paket [three-globe](https://www.npmjs.com/package/three-globe) | nur als Farbvorlage, das Bild selbst ist nicht enthalten |
| Flaggen | [country-flags](https://github.com/hampusborgos/country-flags), aus Wikimedia Commons | gemeinfrei |

Die Flaggen sind nicht urheberrechtlich geschützt, für ihre Verwendung können in den
Ländern aber eigene Regeln gelten.

Nachweis für die Höhendaten, wie ihn die
[Herausgeber](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) verlangen:

* ArcticDEM terrain data DEM(s) were created from DigitalGlobe, Inc., imagery and
  funded under National Science Foundation awards 1043681, 1559691, and 1542736;
* Australia terrain data © Commonwealth of Australia (Geoscience Australia) 2017;
* Austria terrain data © offene Daten Österreichs – Digitales Geländemodell (DGM)
  Österreich;
* Canada terrain data contains information licensed under the Open Government
  Licence – Canada;
* Europe terrain data produced using Copernicus data and information funded by the
  European Union - EU-DEM layers;
* Global ETOPO1 terrain data U.S. National Oceanic and Atmospheric Administration
* Mexico terrain data source: INEGI, Continental relief, 2016;
* New Zealand terrain data Copyright 2011 Crown copyright (c) Land Information New
  Zealand and the New Zealand Government (All rights reserved);
* Norway terrain data © Kartverket;
* United Kingdom terrain data © Environment Agency copyright and/or database right
  2015. All rights reserved;
* United States 3DEP (formerly NED) and global GMTED2010 and SRTM terrain data
  courtesy of the U.S. Geological Survey.
