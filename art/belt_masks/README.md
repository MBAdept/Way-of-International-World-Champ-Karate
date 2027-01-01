# Gürtelmasken der gezeichneten Figur

Je Einzelbild von `assets/karateka_drawn` eine Graustufenmaske in der Größe des
Sprites (600 × 580): weiß, wo der Gürtel zu sehen ist. Damit färbt das Spiel den
Gürtel nach dem [Rang](../../README.md#gürtel-und-ränge), ohne den weißen Gi
mitzufärben. Die Bilder des Schiedsrichters haben keine, er behält seinen Gürtel.

Entstanden sind sie halb von Hand: In rund 80 Schlüsselbildern wurden Gürtel, Knoten
und die beiden Enden umrandet, das frei verfügbare Modell SAM 2.1 (Meta,
Apache-2.0) hat sie auf dem eigenen Rechner durch die übrigen Bilder verfolgt.
Danach wurde jedes Bild angesehen und wo nötig von Hand nachgezeichnet, vor allem
verwischte Zwischenbilder.

Eine Maske lässt sich mit jedem Bildprogramm ändern. Danach:

```bash
python3 tools/characters/belts.py
```

Das packt die Masken nach `assets/belt`. Dafür müssen auch die des Blender-Sprites
in `build/belt` liegen (`tools/blender/belt.py`).
