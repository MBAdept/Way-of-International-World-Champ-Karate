# Bewegungstest: Motion-Transfer auf die gezeichnete Spielerfigur

Frage: Lässt sich die Bewegung aus dem Blender-Sprite auf die gezeichnete
Spielerfigur aus den Charakterblättern übertragen, sodass ein 2D-Sprite im
Zeichenstil entsteht?

Ergebnis: ja. Die Posen stimmen Bild für Bild mit der Vorlage überein. Die
Figur behält den Zeichenstil des Charakterblatts mit Tuschekontur, Haaren und
Stofffalten. Vor Grün lässt sie sich sauber freistellen.

![Schlüsselbilder: oben Blender, unten Motion-Transfer](keyframes.jpg)

Vergleich in Echtzeit, links Blender, rechts Motion-Transfer:
[compare.mp4](compare.mp4)

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `char.png` | Profilansicht aus Charakterblatt `player_3`, freigestellt, auf Grün, im selben Maßstab und an derselben Fußposition wie die Vorlage |
| `ref.mp4` | Blender-Einzelbilder von Fußstoß vorwärts, hohem Fußstoß, Fauststoß zum Kopf und tiefem Fußstoß, mit Grundstellung dazwischen, in halber Geschwindigkeit (11,1 s, 1280 × 720, 30 fps) |
| `timeline.json` | welches Blender-Bild wann im Referenzvideo steht |
| `<animation>/NNN.png` | herausgeschnittene Einzelbilder der vier Techniken und der Grundstellung (`idle`), 600 × 580 wie das Blender-Sprite, Fußpunkt bei (300, 510) |
| `compare.mp4`, `keyframes.jpg` | Gegenüberstellung |

Erzeugt mit Kling 3.0 Motion Control über Higgsfield, 720p, Hintergrund aus
dem Figurenbild. Kosten: 19 Credits. Das Ergebnisvideo (10,8 s) liegt bei
Higgsfield, Job `1bed1a0d-ce37-4f2e-b780-9f28022d5181`.

Die Vorlage läuft mit halber Geschwindigkeit, damit schnelle Glieder nicht
verwischen. Beim Zurückschneiden wird je Blender-Bild das Videobild in der
Mitte seines Zeitfensters genommen.
So entstehen wieder genau 13 / 13 / 10 / 11 Bilder im 20-fps-Takt des Spiels,
dazu die 16 Bilder der Grundstellung.

## Beobachtungen

- Dem Ergebnis fehlen die ersten 0,38 s der Vorlage; danach stimmen Tempo
  und Ende. Die Figur steht 40 px weiter rechts und 10 px tiefer als in der
  Vorlage und ist 4 % größer. `cut.py` misst beides selbst: die Zeit über den
  Umriss der Figur im ganzen Clip, Lage und Größe über die Bilder der
  Grundstellung. Dann schneidet es die Bilder im Maßstab und am Fußpunkt des
  Blender-Sprites aus.
- Bei einzelnen Bildern ist ein Fuß rötlich eingefärbt, etwa
  `high_kick/012.png`.
- Übertragen wird die Bewegung der Blender-Figur, mit allem, was dort noch
  steif wirkt. Für natürlichere Abläufe braucht es eine bessere Vorlage, etwa
  ein eigenes Video einer echten Ausführung vor neutralem Hintergrund.
- Nach dem Angleichen sitzen die Körperpunkte für die Treffer (`points` in
  `karateka.json`) auf der gezeichneten Figur: Fäuste, Füße, Knie und Kopf.

## Im Spiel

Die gezeichneten Bilder liegen als eigener Atlas in `assets/karateka_drawn/`
(`drawn_frames.tres`, gleiche Animationsnamen, Bildzahlen und Bildraten wie
das Blender-Sprite). In der Demo schaltet **G** (Pad-Taste X) das Aussehen um.
Grundstellung und die vier Techniken erscheinen dann gezeichnet. Alles andere,
auch Gehen, kommt weiter aus Blender. Zeitablauf, Versatz, Körperpunkte und
Trefferfenster kommen für beide aus `assets/karateka/karateka.json`.

![Demo im gezeichneten Look](../../docs/screenshot_drawn.jpg)

## Wiederholen

```bash
python3 tools/motion_test/make_ref.py PLAYER_SHEET.png
```

`char.png` und `ref.mp4` zu Higgsfield hochladen und `motion_control` mit
`scene_control: image` aufrufen. Dann das Ergebnis herunterladen und schneiden:

```bash
python3 tools/motion_test/cut.py RESULT.mp4
python3 tools/motion_test/pack_drawn.py
```

`pack_drawn.py` baut daraus Atlas und SpriteFrames für Godot. Godot importiert
die neuen Atlasseiten beim nächsten Öffnen des Projekts.
