# Motion-Transfer auf die gezeichnete Spielerfigur

Die Bewegungen des Blender-Sprites werden per Motion-Transfer auf die
gezeichnete Spielerfigur aus den Charakterblättern übertragen. So entsteht ein
2D-Sprite im Zeichenstil mit denselben Animationen, Bildzahlen und
Fußpunkten wie das Blender-Sprite.

Ergebnis: 19 der 20 Techniken und Grundbewegungen sind gezeichnet. 18 stammen aus dem
Motion-Transfer, der Salto vorwärts ist aus gezeichneten Posen anderer
Techniken zusammengesetzt. Die Posen stimmen Bild für Bild mit der Vorlage
überein, auch bei Drehungen, Sprüngen und Saltos. Die Figur behält den
Zeichenstil des Charakterblatts mit Tuschekontur, Haaren und Stofffalten. Vor
Grün lässt sie sich sauber freistellen. Es fehlt der Flik-Flak; im Spiel kommt
er weiter aus Blender. Die neun später gebauten Animationen für Treffer,
Stürze, Liegen und Aufstehen sind noch nicht übertragen.

**Stand heute:** Fußstoß vorwärts, hoher und tiefer Fußstoß, gedrehter Seitstoß
und Drehung + hoher Fußstoß haben in Blender inzwischen eine neue Haltung. Ihre
Zeichnungen sind veraltet, die übrigen 14 passen weiter. Welche Animation
aktuell ist und welche voneinander abhängen, zeigt die
[Abnahme](../../docs/abnahme/README.md).

## Clips

Die 20 Animationen sind auf vier Clips verteilt, dazu kommen zwei Nachversuche
(e, f). Jeder Clip ist ein eigener
Auftrag bei Kling 3.0 Motion Control über Higgsfield (720p, Hintergrund aus
dem Figurenbild).

| Clip | Inhalt | Länge | Credits | Job |
| --- | --- | --- | --- | --- |
| a | Fußstoß vorwärts, hoher Fußstoß, Fauststoß zum Kopf, tiefer Fußstoß, Grundstellung | 11,1 s | 19 | `1bed1a0d-ce37-4f2e-b780-9f28022d5181` |
| b | Gehen vor und zurück, Fauststoß kniend, Kopfstoß, Fußfeger, Drehtritt seitwärts, Fauststoß zum Kopf und zum Körper mit Drehung, hoher Fußstoß mit Drehung | 21,8 s | 35 | `f861c296-469f-41b5-855c-044bdc66b397` |
| c | Flik-Flak, Salto vorwärts und rückwärts, Sprung, Sprungtritt, Spagatsprung | 17,4 s | 29, davon 11 erstattet | `608b7cb7-73b6-4f0f-a18b-796aa3c3dd64` |
| d | Flik-Flak, Salto vorwärts und rückwärts (zweiter Versuch) | 9,4 s | 17, davon 8 erstattet | `0a881c7d-a92a-42c5-9948-a746ca5adfca` |
| e | Flik-Flak allein, Figur größer | 3,6 s | 8, ganz erstattet | `3458fe4b-3552-4dfc-8b68-45ef55f4e9d6` |
| f | Salto vorwärts allein, Figur größer | 3,8 s | 8, ganz erstattet | `e6947116-dd5e-4335-99ce-fe8b3a5c8a0f` |

Bezahlt sind nach Abzug der Erstattungen 81 Credits.

Die Überschläge macht das Modell nicht zuverlässig mit:

- Von Clip c kam nur das Ende zurück, ab dem Absprung zum Salto rückwärts
  (10,2 von 17,4 s). Den Rest hat Higgsfield erstattet. Sprung, Sprungtritt
  und Spagatsprung sind vollständig. Vom Salto rückwärts fehlen die beiden
  Bilder der Hocke vor dem Absprung. Diese Blender-Bilder gleichen den ersten
  beiden Bildern des Sprungs, also nimmt `pack_drawn.py` deren gezeichnete
  Fassung.
- Clip d (Flik-Flak und beide Saltos, unter 10 s) kam mit 4,4 s zurück. Es
  setzt mitten im Salto vorwärts ein und folgt der Vorlage danach nicht mehr:
  Die Figur hockt zu lange, winkt und geht aus dem Bild. `cut.py` verwirft
  das Ergebnis (Korrelation der Umrisse 0,57).
- Die Clips e und f hat Higgsfield abgelehnt („Die Eingabe wurde abgelehnt“),
  ohne Grund zu nennen. Vermutlich nutzt das Modell nur den Teil einer
  Vorlage, in dem es die Figur durchgehend erkennt, und bei Überschlägen
  bleibt davon in einem kurzen Clip zu wenig übrig.
- Clip a kam ohne die ersten 0,38 s zurück, das traf nur die Grundstellung.
  Clip b kam vollständig zurück.

Schlüsselbilder, oben Blender, unten Motion-Transfer:
[a](keyframes_a.jpg), [b](keyframes_b.jpg), [c](keyframes_c.jpg).
Vergleich in Echtzeit, links Blender, rechts Motion-Transfer:
[a](compare_a.mp4), [b](compare_b.mp4), [c](compare_c.mp4).

![Schlüsselbilder Clip b](keyframes_b.jpg)

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `char_<clip>.png` | Profilansicht aus Charakterblatt `player_3`, freigestellt, auf Grün, im Maßstab des Clips an der ersten Fußposition (b, c und d nutzen dasselbe Bild) |
| `ref_<clip>.mp4` | Blender-Einzelbilder der Techniken mit Grundstellung dazwischen, in halber Geschwindigkeit, 1280 × 720, 30 fps |
| `timeline_<clip>.json` | welches Blender-Bild wann und wo im Referenzvideo steht |
| `<animation>/NNN.png` | herausgeschnittene Einzelbilder, 600 × 580 wie das Blender-Sprite, Fußpunkt bei (300, 510), Blick nach rechts |
| `compare_<clip>.mp4`, `keyframes_<clip>.jpg` | Gegenüberstellung |

Die Vorlage läuft mit halber Geschwindigkeit, damit schnelle Glieder nicht
verwischen. `make_ref.py` bewegt die Figur dabei wie das Spiel: Gehen mit der
Gehgeschwindigkeit, Techniken mit ihrem Versatz (`travel`, `end_travel`),
Drehungen wechseln die Blickrichtung. So sieht das Modell zusammenhängende
Bewegungen statt springender Einzelbilder.

## Zurückschneiden

`cut.py` misst selbst, wo das Ergebnis in Zeit und Raum liegt:

- Zeit: über den Umriss der Figur im ganzen Clip. Weil das Modell die Figur
  verschiebt und vergrößert, vergleicht es die Umrisse über ihre Korrelation.
  Fehlt dem Ergebnis ein Teil der Vorlage, warnt es und nennt die fehlenden
  Bilder. Folgt das Ergebnis der Vorlage nicht (Korrelation unter 0,75),
  schreibt es nichts.
- Lage und Größe: über die Bilder der Grundstellung. Das Modell stellt die
  Figur in Clip b 25 % größer dar und streckt die Wege im selben Maß. Das
  wird herausgerechnet.

Je Blender-Bild nimmt es das Videobild in der Mitte seines Zeitfensters,
schneidet es im Maßstab und am Fußpunkt des Blender-Sprites aus und spiegelt
Bilder mit Blick nach links zurück.

## Posen wiederverwenden

In der Luft ist eine Pose dieselbe Zeichnung, egal wie sie gedreht ist, und
ein Salto vorwärts durchläuft die Posen eines Saltos rückwärts in umgekehrter
Reihenfolge. `reuse_poses.py` sucht zu jedem Blender-Bild einer fehlenden
Animation ein Blender-Bild, das schon gezeichnet ist und nach Drehen und
Verschieben dieselbe Pose zeigt, und wendet Drehung und Verschiebung auf die
gezeichnete Fassung an.

Beim Salto vorwärts decken sich 17 der 18 Umrisse zu 79 bis 100 %. Nur im
Absprung (Bild 2, 71 %) sind die Beine stärker gebeugt als in Blender. Beim
Flik-Flak findet das Skript für 10 der 16 Bilder nichts, darunter Handstand
und Brücke, und schreibt deshalb nichts.

![Salto vorwärts: oben Blender, unten zusammengesetzt](keyframes_somersault_forward.jpg)

## Beobachtungen

- Bei einzelnen Bildern ist ein Fuß rötlich eingefärbt, etwa
  `high_kick/012.png`.
- Beim Gehen setzt die gezeichnete Figur die Füße kaum um; im Spiel gleitet
  sie dadurch etwas.
- Der Spagatsprung wird flacher als in Blender: Die Beine gehen nicht ganz so
  hoch.
- Übertragen wird die Bewegung der Blender-Figur, mit allem, was dort noch
  steif wirkt. Für natürlichere Abläufe braucht es eine bessere Vorlage, etwa
  ein eigenes Video einer echten Ausführung vor neutralem Hintergrund.
- Nach dem Angleichen sitzen die Körperpunkte für die Treffer (`points` in
  `karateka.json`) auf der gezeichneten Figur: Fäuste, Füße, Knie und Kopf.

## Im Spiel

Die gezeichneten Bilder liegen als eigener Atlas in `assets/karateka_drawn/`
(`drawn_frames.tres`, gleiche Animationsnamen, Bildzahlen und Bildraten wie
das Blender-Sprite). In der Demo schaltet **G** (Pad-Taste X) das Aussehen um.
Zeitablauf, Versatz, Körperpunkte und Trefferfenster kommen für beide aus
`assets/karateka/karateka.json`. Fehlt einer Animation die gezeichnete
Fassung, kommt sie aus Blender.

![Demo im gezeichneten Look](../../docs/screenshot_drawn.jpg)

## Wiederholen

```bash
python3 tools/motion_test/make_ref.py PLAYER_SHEET.png [CLIP ...]
```

`char_<clip>.png` und `ref_<clip>.mp4` zu Higgsfield hochladen und
`motion_control` mit `scene_control: image` aufrufen. Dann das Ergebnis
herunterladen und schneiden (`--idle` nur bei Clip a, er liefert die
Grundstellung):

```bash
python3 tools/motion_test/cut.py RESULT.mp4 CLIP [--idle]
python3 tools/motion_test/reuse_poses.py somersault_forward
python3 tools/motion_test/pack_drawn.py
```

`pack_drawn.py` baut aus allen vollständigen Animationen Atlas und
SpriteFrames für Godot. Fehlende Bilder nimmt es aus einer anderen Animation,
wenn die Blender-Bilder dieselbe Pose zeigen. Godot importiert die neuen
Atlasseiten beim nächsten Öffnen des Projekts.
