# Karate – Proof of Concept: Karateka-Sprite

Ein vorgerendertes Spielersprite für ein Karate-Kampfspiel mit klassischer
Joystick-Steuerung (8 Richtungen + Feuer): Karateka im weißen Keikogi mit
weißem Gürtel, 20 Animationen, 257 Einzelbilder.

Figur, Animationen und Kulisse sind Eigenentwicklungen. Übernommen ist nur die
Spielmechanik – also die Belegung „Richtung (+ Feuer) → Technik“ samt Punkten
aus der Move-Tabelle. Namen, Grafik und Musik bestehender Spiele werden nicht
verwendet.

![Alle Animationen](docs/karateka_moves.jpg)

![Demo-Szene in Godot](docs/screenshot.png)

Alle Techniken in Bewegung: [docs/demo.mp4](docs/demo.mp4) (50 Sekunden,
Demo-Modus mit beiden Movesets).

## Ausprobieren

Projekt in **Godot 4** öffnen (`project.godot`) und mit F5 starten. Getestet
mit Godot 4.7.2 und dem Renderer „Compatibility“; die Skripte nutzen nichts,
was neuer als 4.3 ist.

| Taste | Funktion |
|---|---|
| Pfeiltasten / WASD, Steuerkreuz, linker Stick | Richtung |
| Leertaste, Strg, J, X, Pad-Taste A | Feuer |
| Tab, Pad-Taste Y | Moveset A ↔ B |
| T | Zeitlupe (25 %) |
| H | Körper- und Trefferpunkte einblenden |
| P | Demo: spielt alle Techniken beider Movesets nacheinander ab |
| F11 | Vollbild |

Die Eingaben gelten relativ zur Blickrichtung: „vorwärts“ ist dort, wohin die
Figur schaut. Nach einer Drehung sind links und rechts also vertauscht.
Techniken ohne Feuer starten erst, wenn die Richtung 70 ms stabil anliegt,
damit sich Diagonalen und Richtung + Feuer sauber eingeben lassen.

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

## Das Sprite

| | |
|---|---|
| Maßstab | 200 px pro Meter, die Figur ist rund 350 px hoch |
| Zelle | 600 × 580 px, Fußpunkt (Anker) bei (300, 510) |
| Bildrate | 20 fps, Grundstellung 10 fps |
| Blickrichtung | nach rechts gerendert, nach links wird gespiegelt |
| Stil | Cycles-Render mit Tuschekontur an Silhouette und Stoffkanten |

Dateien in `assets/karateka/`:

- `karateka_N.png` – Atlasseiten (beschnittene Einzelbilder)
- `karateka_frames.tres` – `SpriteFrames` für `AnimatedSprite2D`, alle Bilder
  als `AtlasTexture` mit `margin`, sodass jedes Bild wieder in der vollen Zelle
  liegt
- `karateka.json` – Metadaten je Animation

```jsonc
"jump_kick": {
  "label": "Sprungtritt", "fps": 20, "loop": false, "turn": false,
  "frames": 16, "duration": 0.86,
  "travel": [[x, y], …],          // Versatz der Figur je Bild in px (x vorwärts, y hoch)
  "end_travel": [110.0, 0.0],     // bleibender Versatz nach der Technik
  "points": {"fist_R": [[x, y], …], "ball_R": …, "head": …},   // Körperpunkte relativ zum Anker
  "strike": {"points": ["ball_R"], "from": 7, "to": 9}         // Trefferfenster (Bildnummern)
}
```

Körperpunkte: `fist_L/R`, `ball_L/R`, `heel_L/R`, `knee_L/R`, `head`, `chest`,
`hips`. Damit lassen sich später Trefferprüfung (schlagender Punkt gegen
Körperpunkte des Gegners) und halbe / volle Punkte nach Trefferqualität bauen.
`turn: true` heißt: Die Animation endet in der gespiegelten Grundstellung, die
Figur schaut danach in die andere Richtung.

### Animationen

| Name | Bilder | Technik |
|---|---|---|
| `idle` | 16 | Grundstellung (Schleife) |
| `walk_forward`, `walk_backward` | je 10 | Gleitschritt vor / zurück (Schleife) |
| `punch_head` | 9 | Fauststoß zum Kopf |
| `kneel_punch` | 11 | Kniestand + Fauststoß zum Bauch |
| `front_kick` | 11 | Fußstoß vorwärts |
| `high_kick` | 12 | Hoher Fußstoß |
| `low_kick` | 8 | Tiefer Fußstoß |
| `leg_sweep` | 13 | Fußfeger |
| `turn_punch_head`, `turn_punch_body` | je 11 | Drehung + Fauststoß (Kopf / Bauch) |
| `turn_high_kick` | 15 | Drehung + hoher Fußstoß |
| `spin_side_kick` | 13 | Gedrehter Seitstoß zum Kopf |
| `headbutt` | 9 | Kopfstoß |
| `jump` | 15 | Sprung |
| `jump_kick` | 16 | Sprungtritt |
| `split_kick` | 17 | Grätsch-Sprungtritt |
| `somersault_forward`, `somersault_backward` | je 17 | Salto vor / zurück |
| `flik_flak` | 16 | Flick-Flack rückwärts |

### In eigenen Szenen verwenden

`scenes/karateka.tscn` instanziieren (Skript `scripts/karateka.gd`,
`class_name Karateka`):

```gdscript
fighter.facing = -1                  # 1 = schaut nach rechts, -1 = nach links
fighter.walk(1)                      # 1 vor, -1 zurück, 0 stehen bleiben
fighter.play_move(&"high_kick")      # false, solange noch eine Technik läuft
fighter.is_striking()                # aktuelles Bild liegt im Trefferfenster
fighter.point("ball_R")              # Weltposition eines Körperpunkts
fighter.move_finished.connect(...)   # Signale: move_started, move_finished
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

Ein kompletter Render dauert auf 4 CPU-Kernen etwa 25 Minuten (Cycles auf der
CPU, eine GPU wird nicht benötigt).

| Datei | Inhalt |
|---|---|
| `kk_model.py` | Prozedurales Modell: Körper, Gi mit Faltenwurf, Gürtel mit Knoten, Kopf, Materialien, Rig |
| `kk_pose.py` | Posenbeschreibung (Hüfte, Brust, Kopf, Hände, Füße) und IK-Löser für Arme und Beine |
| `kk_anim.py` | Schlüsselposen → Einzelbilder: formtreue Interpolation, Flugbahnen, Bodenkontakt |
| `kk_moves.py` | Alle Techniken als Schlüsselposen mit Trefferfenster |
| `kk_render.py` | Kamera, Licht, Render und Nachbearbeitung (Konturen, Kantenglättung) |
| `build.py` | Kommandozeile, Cache, Atlas-Packer, Export für Godot |

Anpassungen:

- **Neue oder geänderte Technik:** in `kk_moves.py` Schlüsselposen eintragen,
  dann `render` und `pack`. Es werden nur die geänderten Bilder neu gerendert.
- **Farben von Gi und Gürtel:** `make_materials()` in `kk_model.py`.
- **Auflösung:** `PX_PER_M` in `kk_render.py`.

Änderungen an Modell, Pose-Löser oder Render-Einstellungen machen den Cache
ungültig und lösen einen vollständigen Render aus.

## Stand und offene Punkte

- Die Demo zeigt eine Figur ohne Gegner. Punkte erscheinen nur zur Anschauung
  am schlagenden Körperteil, wenn das Trefferfenster beginnt.
- Es fehlen noch: Trefferreaktionen und Fallen, Block, Verbeugung, Sieg- und
  Niederlage-Posen.
- Weitere Gürtel- und Gi-Farben brauchen bisher einen neuen Render. Ein
  Maskenkanal im Atlas würde das Umfärben im Shader erlauben.
- Timing und Reichweiten der Techniken sind Schätzwerte und gehören beim Bau
  des eigentlichen Spiels abgestimmt.
