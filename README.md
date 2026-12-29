# Karate – Proof of Concept: Karateka-Sprite

Ein vorgerendertes Spielersprite für ein Karate-Kampfspiel mit klassischer
Joystick-Steuerung (8 Richtungen + Feuer): Karateka im weißen Keikogi mit
weißem Gürtel, 29 Animationen, 364 Einzelbilder.

Figur, Animationen und Kulisse sind Eigenentwicklungen. Übernommen ist die
Spielmechanik – die Belegung „Richtung (+ Feuer) → Technik“ samt Punkten aus
der Move-Tabelle – und der Bewegungsstil klassischer Karatespiele (siehe
[Bewegungsstil](#bewegungsstil)). Namen, Grafik und Musik bestehender Spiele
werden nicht verwendet.

![Alle Animationen](docs/karateka_moves.jpg)

![Demo-Szene in Godot](docs/screenshot.png)

Alle Techniken in Bewegung: [docs/demo.mp4](docs/demo.mp4) (Demo-Modus mit
beiden Movesets). Nur die Treffer und Stürze: [docs/hits.mp4](docs/hits.mp4).

## Ausprobieren

Projekt in **Godot 4** öffnen (`project.godot`) und mit F5 starten. Getestet
mit Godot 4.7.2 und dem Renderer „Compatibility“; die Skripte nutzen nichts,
was neuer als 4.3 ist.

| Taste | Funktion |
|---|---|
| Pfeiltasten / WASD, Steuerkreuz, linker Stick | Richtung |
| Leertaste, Strg, J, X, Pad-Taste A | Feuer |
| Tab, Pad-Taste Y | Moveset A ↔ B |
| G, Pad-Taste X | Aussehen: Blender ↔ gezeichnet (siehe [Figurenentwürfe](#figurenentwürfe)) |
| T | Zeitlupe (25 %) |
| H | Körper- und Trefferpunkte einblenden |
| 1 – 5 | Treffer einstecken: Kopf, Bauch, Sturz rückwärts, Beine weggefegt, Sturz nach vorn |
| P | Demo: spielt alle Techniken beider Movesets und die Treffer nacheinander ab |
| F11 | Vollbild |

Die Eingaben gelten relativ zur Blickrichtung: „vorwärts“ ist dort, wohin die
Figur schaut. Nach einer Drehung sind links und rechts also vertauscht.
Techniken ohne Feuer starten erst, wenn die Richtung 70 ms stabil anliegt,
damit sich Diagonalen und Richtung + Feuer sauber eingeben lassen.

Schläge und Tritte am Boden bleiben in der Trefferpose stehen, solange die
Eingabe gedrückt bleibt. Erst beim Loslassen geht die Figur zurück in die
Grundstellung.

Anders als in modernen Prüglern muss man erst an den Gegner herankommen, und
das geht meist gefahrlos. Schläge und Tritte gewinnen deshalb keinen Raum: Die
Figur steht danach wieder auf dem Punkt, an dem sie die Technik begonnen hat.
Es gibt nur zwei Ausnahmen: den Sprungtritt (0,60 m nach vorn) und die
Drehung + hoher Fußstoß aus Set B. Dort zieht der neue hintere Fuß während der
Drehung bis an die Stelle des alten hinteren Fußes nach und wird zum Standbein,
das Trittbein landet nach dem Tritt vorn. Die Figur steht danach in
Gegenrichtung, eine Grundstellungsbreite (0,84 m) weiter. Distanz überwinden
nur Gehen (0,42 m pro Schrittzyklus), Salto vorwärts (1,10 m), Salto
rückwärts (1,00 m) und Flick-Flack (1,33 m), der Sprung ohne Tritt nur
minimal (0,15 m).

## Movesets

Quelle ist die Tabelle `IK_Moves.ods` (aus dem Gedächtnis, unrecherchiert). Die
Zuordnung steht in [`data/moves.json`](data/moves.json) und lässt sich dort ohne
Codeänderung anpassen. Punkte: halber / voller Punkt.

| Eingabe (Blick nach rechts) | Moveset A | Punkte | Moveset B (falls abweichend) | Punkte |
|---|---|---|---|---|
| ↑ | Sprung | – | | |
| ↑ + Feuer | Sprungtritt | 500 / 1000 | | |
| ↗ | Fauststoß zum Kopf | 400 / 800 | | |
| ↗ + Feuer | Salto vorwärts | – | Kopfstoß | 500 / 1000 |
| → | Vorwärts gehen | – | | |
| → + Feuer | Fußstoß vorwärts | 200 / 400 | | |
| ↘ | Tiefer Fußstoß | 100 / 200 | | |
| ↘ + Feuer | Hoher Fußstoß | 400 / 800 | | |
| ↓ | Fußfeger vorwärts | 100 / 200 | | |
| ↙ | Kniestand + Fauststoß zum Bauch | 200 / 400 | | |
| ↙ + Feuer | Drehung + Fauststoß zum Bauch | 200 / 400 | Drehung + hoher Fußstoß | 400 / 800 |
| ← | Rückwärts gehen | – | | |
| ← + Feuer | Gedrehter Seitstoß zum Kopf | 500 / 1000 | Flick-Flack rückwärts | – |
| ↖ | Drehung + Fauststoß zum Kopf | 400 / 800 | | |
| ↖ + Feuer | Salto rückwärts | – | Grätsch-Sprungtritt | 1000, Doppeltreffer 2000 |
| Feuer | – | | | |

## Bewegungsstil

Die Bewegungen sind bewusst steif und posenbetont gehalten:

- **Grundstellung:** breiter Stand mit gestreckten Beinen, Oberkörper aufrecht,
  vorderer Unterarm angehoben, hintere Faust vor dem Gürtel.
- **Aufbau jeder Technik:** ein bis zwei kurze Übergangsposen (Füße schließen,
  Knie anheben, Hocke), dann die Trefferpose, danach derselbe Weg zurück. Die
  Schlüsselposen liegen 0,05 bis 0,10 s auseinander.
- **Trefferpose:** schlagender Arm oder tretendes Bein sind durchgestreckt, der
  Rumpf bleibt in sich starr und lehnt sich als Ganzes zurück oder vor.
- **Tritte:** mit dem vorderen (linken) Bein. Der hintere Fuß rückt als
  Standbein unter den Körper, das Becken öffnet sich zur Kamera, das Knie kommt
  hoch, das Bein streckt durch, der Oberkörper geht weit in die Rücklage. Der
  Knick sitzt in der Taille, der Kopf bleibt aufrecht und schaut zum Gegner.
  Der Standfuß dreht während des Tritts auf dem Boden zur Kamera ein, das Knie
  folgt ihm (fester Stand, Fuß, Knie und Becken in einer Linie).
  - *Fußstoß, hoher Fußstoß und tiefer Fußstoß* sind Stoßtritte mit der vollen
    Fußsohle (Zehen angezogen). In der Endphase dreht das ganze Bein in der
    Hüfte, sodass die Zehen zur Kamera zeigen (rund 90°, beim hohen Fußstoß
    rund 75°), die Sohle bleibt zum Gegner gerichtet. Die hintere Faust bleibt
    unten am Gürtel, beim tiefen Fußstoß sind die Unterarme vor dem Körper
    gekreuzt. Linie Hüfte–Kopf: rund 60° (Fußstoß), 73° (hoher Fußstoß, fast
    waagerecht), 27° (tiefer Fußstoß).
  - *Gedrehter Seitstoß zum Kopf:* volle Drehung auf dem Standfuß, das
    gestreckte Bein schwingt (von oben gesehen im Uhrzeigersinn) von der
    kamerafernen Seite heran und trifft die rechte Gesichtshälfte des Gegners
    mit dem Fußrücken. Der Fuß ist dazu gestreckt und das Bein so gedreht, dass
    der Fußrücken in Schwungrichtung zeigt. Linie Hüfte–Kopf rund 67°.
- **Sprungtritt:** seitlicher Flugtritt – Oberkörper aufrecht und zur Kamera
  geöffnet, vorderes Bein waagerecht gestreckt, das andere Bein unter dem Körper
  angezogen, vorderer Arm über dem Trittbein, hintere Faust vor der Brust.
- **Kopfstoß:** Technik für die kürzeste Distanz. Körper und Füße bleiben in
  der Grundstellung, die Fäuste gehen an den Körper, der Kopf holt kurz aus
  (Kinn hoch) und stößt aus dem Nacken nach vorn – ohne Einsatz des
  Oberkörpers.
- **Gehen:** Nachstellschritt, die Beine bleiben gestreckt.
- **Sprünge:** kompakte Hocke, eng angezogene Beine in der Luft, kompakte
  Landung. Salti drehen als enge Kugel.
- **Drehungen:** eine frontale Zwischenpose, dann die Technik in die neue
  Richtung.

## Treffer und Stürze

| Taste | Animation | Ablauf |
|---|---|---|
| 1 | Treffer am Kopf | Kopf fliegt zurück, der hintere Fuß fängt das Gewicht ab, 0,20 m Raumverlust, nach 0,45 s wieder in Grundstellung |
| 2 | Treffer am Bauch | klappt über beiden Unterarmen zusammen, 0,20 m Raumverlust, nach 0,50 s wieder in Grundstellung |
| 3 | Sturz rückwärts | hebt mit beiden Füßen ab, fliegt flach nach hinten auf den Rücken, federt einmal nach und rutscht aus, 1,10 m Raumverlust, Aufprall nach 0,35 s |
| 4 | Beine weggefegt | beide Füße fliegen nach vorn hoch, der Körper wird waagerecht hochgeworfen, kracht auf den Rücken und federt nach, 0,45 m Raumverlust, Aufprall nach 0,35 s |
| 5 | Sturz nach vorn | klappt zusammen, geht auf beide Knie und fällt aufs Gesicht, Aufprall nach 0,55 s |

- Nach einem Sturz bleibt die Figur 1,1 s liegen (`down_time`) und steht dann
  in 0,6 s von selbst auf, vom Rücken über den Sitz und die Hocke, vom Bauch
  über den Liegestütz und den Kniestand. Vom Treffer bis zum Stand vergehen
  damit rund 2,3 s.
- Ein Treffer unterbricht jede Technik an der Stelle, an der sie gerade ist.
- Wer in der Luft getroffen wird, taumelt nicht, sondern stürzt immer. Die Figur
  fällt dabei aus ihrer aktuellen Höhe zu Boden.
- Wer fällt, liegt oder aufsteht, kann nicht noch einmal getroffen werden.

Einen Gegner gibt es noch nicht. Die Tasten 1 bis 5 stehen für seine Treffer.
Welcher Treffer welche Reaktion auslöst, wird erst mit ihm festgelegt.

## Das Sprite

| | |
|---|---|
| Maßstab | 200 px pro Meter, die Figur ist rund 350 px hoch |
| Zelle | 600 × 580 px, Fußpunkt (Anker) bei (300, 510) |
| Bildrate | 20 fps, Grundstellung 10 fps, Liegen 5 fps |
| Blickrichtung | nach rechts gerendert, nach links wird gespiegelt |
| Stil | Cycles-Render mit Tuschekontur an Silhouette und Stoffkanten |

Dateien in `assets/karateka/`:

- `karateka_N.png` – Atlasseiten (beschnittene Einzelbilder)
- `karateka_frames.tres` – `SpriteFrames` für `AnimatedSprite2D`, alle Bilder
  als `AtlasTexture` mit `margin`, sodass jedes Bild wieder in der vollen Zelle
  liegt
- `karateka.json` – Metadaten je Animation

```jsonc
"high_kick": {
  "label": "Hoher Fußstoß", "fps": 20, "loop": false, "turn": false,
  "frames": 13, "duration": 0.7,
  "travel": [[x, y], …],          // Versatz der Figur je Bild in px (x vorwärts, y hoch)
  "end_travel": [0.0, 0.0],       // bleibender Versatz nach der Technik
  "points": {"fist_R": [[x, y], …], "ball_L": …, "head": …},   // Körperpunkte relativ zum Anker
  "strike": {"points": ["ball_L"], "from": 4, "to": 7,         // Trefferfenster (Bildnummern)
             "hold": true}        // bleibt auf Bild "to" stehen, solange die Eingabe gehalten wird
}
```

Körperpunkte: `fist_L/R`, `ball_L/R`, `heel_L/R`, `knee_L/R`, `head`, `chest`,
`hips`. Damit lassen sich später Trefferprüfung (schlagender Punkt gegen
Körperpunkte des Gegners) und halbe / volle Punkte nach Trefferqualität bauen.
Stürze haben zusätzlich `impact` (Bild, in dem der Körper am Boden ankommt) und
`next` (Animation, die von selbst folgt: Sturz → Liegen → Aufstehen).
`turn: true` heißt: Die Animation endet in der gespiegelten Grundstellung, die
Figur schaut danach in die andere Richtung.

### Animationen

| Name | Bilder | Technik |
|---|---|---|
| `idle` | 16 | Grundstellung (Schleife) |
| `walk_forward`, `walk_backward` | je 8 | Nachstellschritt vor / zurück (Schleife) |
| `punch_head` | 10 | Fauststoß zum Kopf |
| `kneel_punch` | 11 | Kniestand + Fauststoß zum Bauch |
| `front_kick` | 13 | Fußstoß vorwärts |
| `high_kick` | 13 | Hoher Fußstoß |
| `low_kick` | 11 | Tiefer Fußstoß |
| `leg_sweep` | 13 | Fußfeger |
| `turn_punch_head` | 10 | Drehung + Fauststoß zum Kopf |
| `turn_punch_body` | 13 | Drehung + Fauststoß zum Bauch |
| `turn_high_kick` | 16 | Drehung + hoher Fußstoß, endet 0,84 m weiter |
| `spin_side_kick` | 17 | Gedrehter Seitstoß zum Kopf |
| `headbutt` | 10 | Kopfstoß |
| `jump` | 16 | Sprung |
| `jump_kick` | 17 | Sprungtritt |
| `split_kick` | 17 | Grätsch-Sprungtritt |
| `somersault_forward`, `somersault_backward` | je 18 | Salto vor / zurück |
| `flik_flak` | 16 | Flick-Flack rückwärts |
| `hit_head`, `hit_body` | 8, 9 | Treffer am Kopf, am Bauch |
| `fall_back` | 13 | Sturz rückwärts, endet 1,10 m weiter hinten |
| `fall_sweep` | 13 | Beine weggefegt, endet 0,45 m weiter hinten |
| `fall_front` | 12 | Sturz nach vorn, endet 0,30 m weiter vorn |
| `lie_back`, `lie_front` | je 8 | Liegen auf dem Rücken, auf dem Bauch (Schleife) |
| `get_up_back`, `get_up_front` | je 11 | Aufstehen vom Rücken, vom Bauch |

### In eigenen Szenen verwenden

`scenes/karateka.tscn` instanziieren (Skript `scripts/karateka.gd`,
`class_name Karateka`):

```gdscript
fighter.facing = -1                  # 1 = schaut nach rechts, -1 = nach links
fighter.walk(1)                      # 1 vor, -1 zurück, 0 stehen bleiben
fighter.play_move(&"high_kick")      # false, solange noch eine Technik läuft
fighter.hold = true                  # Trefferpose halten (je Bild setzen, solange die Eingabe anliegt)
fighter.is_striking()                # aktuelles Bild liegt im Trefferfenster
fighter.point("ball_L")              # Weltposition eines Körperpunkts
fighter.take_hit(&"fall_back")       # Treffer: hit_* taumelt, fall_* stürzt; false, solange die Figur am Boden ist
fighter.is_down()                    # fällt, liegt oder steht gerade auf
fighter.stay_down = true             # bleibt liegen, bis der Wert wieder false ist (Rundenende)
fighter.move_finished.connect(...)   # Signale: move_started, move_finished (nach einem Sturz erst im Stand)
```

Die Figur wendet die Bewegung aus den Metadaten selbst an (Schrittweite,
Sprunghöhe, Versatz nach Salto und Flick-Flack, Seitenwechsel bei Drehungen).

## Sprite neu erzeugen (Blender)

Das Sprite entsteht vollständig aus Python-Skripten in `tools/blender/` –
Modell, Posen, Animation, Render und Atlas. Es gibt keine von Hand gebauten
Zwischenschritte.

Am einfachsten mit dem `bpy`-Modul in einer virtuellen Umgebung – so ist das
Sprite entstanden (`bpy` 5.3, Python 3.13):

```bash
pip install bpy pillow numpy
```

```bash
python tools/blender/build.py all
```

Mit einem installierten Blender geht es genauso. Dessen Python braucht dafür
zusätzlich Pillow (einmalig über `python -m pip install pillow` mit dem
Python-Interpreter aus dem Blender-Ordner):

```bash
blender -b -P tools/blender/build.py -- all
```

| Befehl | Wirkung |
|---|---|
| `render [--moves a,b] [--shard i/n] [--threads n] [--force]` | rendert Einzelbilder nach `build/frames/`; unveränderte Bilder kommen aus dem Cache |
| `pack` | Atlasseiten, `karateka_frames.tres` und `karateka.json` |
| `sheet` | Übersichtsbild `docs/karateka_moves.jpg` |
| `blend` | `tools/blender/karateka.blend` mit Modell, Rig und allen Animationen auf der Zeitleiste (ein Marker je Technik) |
| `all` | alles nacheinander |

Ein kompletter Render dauert auf 4 CPU-Kernen etwa eine Stunde (Cycles auf der
CPU, eine GPU wird nicht benötigt).

| Datei | Inhalt |
|---|---|
| `kk_model.py` | Prozedurales Modell: Körper, Gi mit Faltenwurf, Gürtel mit Knoten, Kopf, Materialien, Rig |
| `kk_pose.py` | Posenbeschreibung (Hüfte, Brust, Kopf, Hände, Füße) und IK-Löser für Arme und Beine |
| `kk_anim.py` | Schlüsselposen → Einzelbilder: formtreue Interpolation, Flugbahnen, Bodenkontakt |
| `kk_moves.py` | Alle Techniken als Schlüsselposen mit Trefferfenster; Hilfen für durchgestreckte Arme und Beine |
| `kk_render.py` | Kamera, Licht, Render und Nachbearbeitung (Konturen, Kantenglättung) |
| `build.py` | Kommandozeile, Cache, Atlas-Packer, Export für Godot |

Anpassungen:

- **Neue oder geänderte Technik:** in `kk_moves.py` Schlüsselposen eintragen,
  dann `render` und `pack`. Es werden nur die geänderten Bilder neu gerendert.
- **Farben von Gi und Gürtel:** `make_materials()` in `kk_model.py`.
- **Auflösung:** `PX_PER_M` in `kk_render.py`.

Änderungen an Modell, Pose-Löser oder Render-Einstellungen machen den Cache
ungültig und lösen einen vollständigen Render aus.

## Figurenentwürfe

Für Spielerfigur und Gegner gibt es Charakterblätter aus Higgsfield: die
Spielerfigur und 35 Gegner mit verschiedenen Körpermaßen und Kleidungen, je
vier Varianten mit Front-, Dreiviertel-, Profil- und Rückansicht. Sie sind
Vorlagen für das Aussehen; alle Figuren bekommen dasselbe Moveset. Details,
Besetzungsliste und Neuerzeugung stehen in
[art/characters/README.md](art/characters/README.md).

![Figurenentwürfe, Seite 1](art/characters/overview_1.jpg)

19 der 29 Animationen des Blender-Sprites gibt es auch gezeichnet, per
Motion-Transfer auf die Spielerfigur übertragen:
[art/motion_test/README.md](art/motion_test/README.md). In der Demo schaltet
**G** auf diese gezeichnete Figur um. Den Flik-Flak hat das Modell nicht
mitgemacht; er kommt weiter aus Blender, ebenso Treffer, Stürze, Liegen und
Aufstehen, die erst danach entstanden sind. Mit `-- --drawn` startet die Demo gleich so.

![Demo mit gezeichneter Figur](docs/screenshot_drawn.jpg)

## Stand und offene Punkte

- Die Demo zeigt eine Figur ohne Gegner. Punkte erscheinen nur zur Anschauung
  am schlagenden Körperteil, wenn das Trefferfenster beginnt.
- Es fehlen noch: Block, Verbeugung, Sieg- und Niederlage-Posen.
- Treffer und Stürze gibt es nur als Blender-Bilder. Im gezeichneten Aussehen
  wechselt die Figur dafür kurz zum Blender-Sprite.
- Weitere Gürtel- und Gi-Farben brauchen bisher einen neuen Render. Ein
  Maskenkanal im Atlas würde das Umfärben im Shader erlauben.
- Timing und Reichweiten der Techniken sind Schätzwerte und gehören beim Bau
  des eigentlichen Spiels abgestimmt.
