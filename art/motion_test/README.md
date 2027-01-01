# Motion-Transfer auf die gezeichnete Spielerfigur

Die Bewegungen des Blender-Sprites werden per Motion-Transfer auf die
gezeichnete Spielerfigur aus den Charakterblättern übertragen. So entsteht ein
2D-Sprite im Zeichenstil mit denselben Animationen, Bildzahlen und
Fußpunkten wie das Blender-Sprite.

Ergebnis: 34 der 35 Animationen der Kämpfer sind gezeichnet, es fehlt nur der
Flik-Flak. 33 stammen aus dem Motion-Transfer, der Salto vorwärts ist aus
gezeichneten Posen anderer Techniken zusammengesetzt. Die Posen stimmen Bild
für Bild mit der Vorlage überein, auch bei Drehungen, Sprüngen, Stürzen und
Saltos. Die Figur behält den Zeichenstil des Charakterblatts mit Tuschekontur,
Haaren und Stofffalten. Vor Grün lässt sie sich sauber freistellen. Der
Flik-Flak kommt im Spiel weiter aus Blender. Welche Animationen voneinander abhängen, zeigt die
[Abnahme](../../docs/abnahme/README.md).

## Clips

Jeder Clip ist ein eigener Auftrag bei Kling 3.0 Motion Control über
Higgsfield (720p, Hintergrund aus dem Figurenbild). Die Clips a bis d brachten
die ersten 20 Animationen, e und f waren Nachversuche. g bis j übertragen die
fünf Tritte mit ihrer neuen Haltung und die 15 später gebauten Bewegungen, k
und l schließen die Lücken daraus. m bringt den neuen Fußfeger mit dem vorderen
Bein, seine Bilder ersetzen die aus Clip b.

| Clip | Inhalt | Länge | Credits | Job |
| --- | --- | --- | --- | --- |
| a | Fußstoß vorwärts, hoher Fußstoß, Fauststoß zum Kopf, tiefer Fußstoß, Grundstellung | 11,1 s | 19 | `1bed1a0d-ce37-4f2e-b780-9f28022d5181` |
| b | Gehen vor und zurück, Fauststoß kniend, Kopfstoß, Fußfeger, Drehtritt seitwärts, Fauststoß zum Kopf und zum Körper mit Drehung, hoher Fußstoß mit Drehung | 21,8 s | 35 | `f861c296-469f-41b5-855c-044bdc66b397` |
| c | Flik-Flak, Salto vorwärts und rückwärts, Sprung, Sprungtritt, Spagatsprung | 17,4 s | 29, davon 11 erstattet | `608b7cb7-73b6-4f0f-a18b-796aa3c3dd64` |
| d | Flik-Flak, Salto vorwärts und rückwärts (zweiter Versuch) | 9,4 s | 17, davon 8 erstattet | `0a881c7d-a92a-42c5-9948-a746ca5adfca` |
| e | Flik-Flak allein, Figur größer | 3,6 s | 8, ganz erstattet | `3458fe4b-3552-4dfc-8b68-45ef55f4e9d6` |
| f | Salto vorwärts allein, Figur größer | 3,8 s | 8, ganz erstattet | `e6947116-dd5e-4335-99ce-fe8b3a5c8a0f` |
| g | Fußstoß vorwärts, hoher und tiefer Fußstoß, gedrehter Seitstoß, Drehung + hoher Fußstoß, alle in neuer Haltung | 11,0 s | 19 | `bb9d4689-aec4-4be7-866c-1e3338d949c4` |
| h | Halbe Drehung und zweite halbe Drehung aus dem gehaltenen hohen Fußstoß | 6,7 s | 13, davon 3 erstattet | `be576d7a-59b2-4aa6-a8a3-d905f50bdef1` |
| i | Treffer am Kopf, Sturz rückwärts, Beine weggefegt, Liegen, Aufstehen vom Rücken | 7,7 s | 14 | `ddb8f7b5-0c82-447f-9717-724620daf268` |
| j | Verbeugung, Stehen, in die und aus der Grundstellung, Treffer am Bauch, Sturz nach vorn, Liegen | 8,8 s | 16, davon 3 erstattet | `d765d490-4268-432a-8c21-b24c949fef58` |
| k | Aufstehen vom Bauch, rückwärts gezeigt | 3,0 s | 7 | `fcae9155-e20f-426e-a7d6-ae14414304bd` |
| l | Einzelne Bilder aus gedrehtem Seitstoß, zweiter halber Drehung und Sturz nach vorn | 5,9 s | 11 | `3bd86afe-766c-40b7-a18f-e1ea9cf6ebac` |
| m | Fußfeger mit dem vorderen Bein | 3,4 s | 8 | `880583dc-e400-4468-b08f-867ca1bfb9da` |

Bezahlt sind nach Abzug der Erstattungen 81 Credits für a bis f, 74 Credits
für g bis l und 8 für m.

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

Ein Clip für den Schiedsrichter (halber und voller Punkt, 4,6 s) wurde ebenfalls
abgelehnt und ganz erstattet. Seine Bilder (`ref_stand`, `ref_half`, `ref_full`)
baut [`tools/characters/referee.py`](../../tools/characters/referee.py) aus
Einzelbildern mit verschiedenen Armhaltungen.

Auch die Clips h und j kamen gekürzt zurück. Das Modell hört auf, wo es die
Figur aus einer schwer lesbaren Lage neu erkennen muss: h endet, als sich die
Figur aus der Rückansicht herausdreht, j beim Aufstehen aus der Bauchlage.
Zwei Mittel haben geholfen, und beide sind für weitere Clips zu empfehlen:

- **Rückwärts zeigen.** In k und l laufen die fehlenden Bilder aus der
  Grundstellung heraus rückwärts. Das Modell kennt die Figur dann schon, wenn
  sie zu Boden geht. Beide Clips kamen vollständig zurück.
- **Posen doppelt so lange zeigen.** Schnelle Drehbilder, die in g verzeichnet
  waren (`spin_side_kick` 6 und 7), sind in l richtig.

Schlüsselbilder, oben Blender, unten Motion-Transfer:
[a](keyframes_a.jpg), [b](keyframes_b.jpg), [c](keyframes_c.jpg),
[g](keyframes_g.jpg), [h](keyframes_h.jpg), [i](keyframes_i.jpg),
[j](keyframes_j.jpg), [k](keyframes_k.jpg), [l](keyframes_l.jpg).
Vergleich in Echtzeit, links Blender, rechts Motion-Transfer:
[a](compare_a.mp4), [b](compare_b.mp4), [c](compare_c.mp4),
[g](compare_g.mp4), [h](compare_h.mp4), [i](compare_i.mp4),
[j](compare_j.mp4), [k](compare_k.mp4), [l](compare_l.mp4).
Die Tritte in a und b zeigen noch die frühere Haltung, im Spiel sind die aus g.

![Schlüsselbilder Clip i](keyframes_i.jpg)

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `char_<clip>.png` | Profilansicht aus Charakterblatt `player_3`, freigestellt, auf Grün, im Maßstab des Clips an der ersten Fußposition (b, c und d nutzen dasselbe Bild, ebenso g und h sowie j, k und l) |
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
  schreibt es nichts. Kanten, die sich kaum bewegen, zählen dabei wenig.
- Lage und Größe: über die Bilder der Grundstellung. Das Modell stellt die
  Figur in Clip b 25 % größer dar und streckt die Wege im selben Maß. Das
  wird herausgerechnet.

Das Video zeigt jede Pose etwa drei Bilder lang, manchmal etwas zu früh oder
zu spät. Rund um die Mitte des Zeitfensters sucht `cut.py` deshalb die Pose,
deren Umriss am besten zum Blender-Bild passt, und nimmt davon das Bild mit
den saubersten Farben. Es schneidet im Maßstab und am Fußpunkt des
Blender-Sprites aus und spiegelt Bilder mit Blick nach links zurück. Umrisse,
die schlecht passen, listet es auf.

Danach bereinigt es die Farben: Die Videokompression färbt in schnellen
Bildern Haut rötlich und Stoff violett, und zwischen den Füßen bleibt manchmal
ein grüner Bodenschatten stehen. Die Bilder der Clips a bis c sind
nachträglich genauso bereinigt.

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

- Beim Gehen setzt die gezeichnete Figur die Füße kaum um; im Spiel gleitet
  sie dadurch etwas.
- Der Spagatsprung wird flacher als in Blender: Die Beine gehen nicht ganz so
  hoch.
- Übertragen wird die Bewegung der Blender-Figur, mit allem, was dort noch
  steif wirkt. Für natürlichere Abläufe braucht es eine bessere Vorlage, etwa
  ein eigenes Video einer echten Ausführung vor neutralem Hintergrund.
- In den schnellsten Bildern der Stürze verwischt das Modell Hände und Gesicht.
  `fall_back/003.png` ist deshalb nachträglich ausgebessert: Kopf und Oberkörper
  stammen aus Bild 4, um 12 Grad gedreht. Wer Clip i neu schneidet, überschreibt
  das. In `fall_back/002.png` ist die hintere Hand noch unsauber.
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
Grundstellung; `--take` übernimmt nur die genannten Bilder). Clip h vor g
schneiden: h enthält den hohen Fußstoß nur zur Hälfte.

```bash
python3 tools/motion_test/cut.py RESULT.mp4 CLIP [--idle]
python3 tools/motion_test/cut.py RESULT.mp4 l --take spin_side_kick:4,5,6,7 pivot_kick_2:4,5,9,10,11,12 fall_front:7,8
python3 tools/motion_test/reuse_poses.py somersault_forward
python3 tools/motion_test/pack_drawn.py
```

`pack_drawn.py` baut aus allen vollständigen Animationen Atlas und
SpriteFrames für Godot. Fehlende Bilder nimmt es aus einer anderen Animation,
wenn die Blender-Bilder dieselbe Pose zeigen. Godot importiert die neuen
Atlasseiten beim nächsten Öffnen des Projekts. Beim Packen wird der Stoff
farblos gemacht: Das Modell malt gelbliche und rötliche Flecken hinein, die auf
Weiß nicht auffallen, in einem gefärbten Anzug aber wie Haut aussähen. Die
Einzelbilder hier bleiben unverändert.

Danach die Köpfe der Gegner neu setzen:

```bash
python tools/characters/drawn_heads.py
```
