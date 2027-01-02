# Figurenentwürfe

Charakterblätter für die Spielerfigur und 35 Gegner, je vier Varianten
(144 Blätter), dazu zwei Blätter für [Mona](#mona). Jedes Blatt zeigt dieselbe Figur in vier Ansichten:
vorn, Dreiviertel, Profil nach rechts und hinten. Die Blätter sind
Vorlagen für Aussehen, Proportionen und Kleidung. Bewegt werden alle Figuren
später mit demselben Moveset.

Alle Figuren sind Eigenentwürfe. Die Prompts beschreiben nur Personen,
Körperbau, Kleidung und Zeichenstil; sie nennen kein bestehendes Spiel und
keine bestehenden Figuren, und es wurden keine fremden Bilder als Vorlage
verwendet.

![Übersicht 1](overview_1.jpg)

Weitere Übersichten: [2](overview_2.jpg) · [3](overview_3.jpg) ·
[4](overview_4.jpg) · [5](overview_5.jpg) · [6](overview_6.jpg) ·
[7](overview_7.jpg)

## Inhalt

| Pfad | Inhalt |
| --- | --- |
| `cast.json` | Besetzung mit allen Prompt-Bausteinen und dem fertigen Prompt je Figur |
| `manifest.json` | Job-IDs und URLs der Originale bei Higgsfield (2720 × 1536 PNG) |
| `sheets/<id>/<id>_<n>.jpg` | die 146 Blätter, auf 1600 px Breite verkleinert |
| `overview_1..7.jpg` | je sechs Figuren mit ihren Varianten, auf der letzten Seite nur Mona |
| `head_marks.json` | Messpunkte an den Köpfen der Figuren, die im Spiel sind |

Die Originale in voller Auflösung (zusammen rund 700 MB) liegen nicht im
Repo, sondern bei Higgsfield; `manifest.json` führt die Adressen.

## Stil und Erzeugung

- Modell: Seedream 5.5 über Higgsfield, 16:9, Auflösung 2K,
  1,5 Credits je Bild, zusammen 216 Credits.
- Stil: handgezeichnete 2D-Kampfspielgrafik, Tuschekontur, Cel-Shading mit
  zwei Schattenstufen, etwa 7,5 Kopflängen, neutrales Licht, weißer Hintergrund,
  ruhige Grundhaltung mit hängenden Armen.
- Alle Blätter folgen demselben Aufbau aus `tools/characters/cast.py`
  (Eröffnung, Person, Gesicht, Augen, Haare, Stil, Körper, Kleidung, Pose,
  Ausschlüsse). Damit wirken die Figuren wie eine Besetzung.

## Durchsicht

Alle 144 Blätter zeigen vier Ansichten derselben Figur. Das Profil schaut
durchgehend nach rechts, also in die Blickrichtung des Spiels. Es gibt
keine Schrift oder Beschriftung in den Bildern. Kleine Abweichungen zwischen
den Varianten:

- `opp09` Variante 1 ohne Kniebandage.
- `opp10` Variante 2 mit Brille.
- `opp12` Variante 3 mit Aufnäher auf der Brust.
- `opp19` die Goldkette ist kaum zu sehen.
- `opp34` Variante 4 ist kleiner gezeichnet.
- `opp08` (weißes ärmelloses Oberteil mit ausgefransten Armlöchern, rote
  Handbandagen, braune Stachelfrisur) liegt nah an einem verbreiteten
  Kampfspiel-Archetyp. Wird die Figur genommen, sollten die Bandagen eine
  andere Farbe bekommen.

## Besetzung

Körperbau und Kleidung stehen hier so, wie sie im Prompt stehen (englisch).
Alle Figuren sind barfuß, außer `opp07` (Stoffschuhe).

| ID | Name | m/w | Alter | Größe | Körperbau | Kleidung |
| --- | --- | --- | --- | --- | --- | --- |
| `player` | Spielerfigur | m | 24 | 1,76 m | slim athletic build | white heavy cotton karate gi, the jacket wrapped left over right with a deep V neckline, sleeves to mid-forearm, trousers ending just above the ankles, plain white belt tied in a flat square knot with two equal hanging ends, no jewelry |
| `opp01` | Der Riese | m | 29 | 2,02 m | long-limbed lanky build with very long arms and legs | black heavyweight karate gi with sleeves to the wrist, brown belt |
| `opp02` | Der alte Meister | m | 63 | 1,62 m | compact wiry build with a slightly forward-leaning posture | well-worn unbleached off-white canvas karate gi, frayed black belt faded to grey at the edges |
| `opp03` | Der Koloss | m | 34 | 1,90 m | very heavy powerful build of about 140 kg with a thick neck | sleeveless deep indigo karate gi top with frayed armholes, black karate trousers, black belt |
| `opp04` | Rot | m | 27 | 1,88 m | muscular athletic build with broad shoulders | red karate gi with sleeves to mid-forearm, black belt |
| `opp05` | Blauer Wirbel | w | 23 | 1,64 m | slim agile build | royal blue karate gi, black belt |
| `opp06` | Wirbelwind | w | 31 | 1,70 m | athletic toned build | white karate gi with the sleeves rolled to the elbow, purple belt, red cloth wristbands |
| `opp07` | Der Kranich | m | 58 | 1,68 m | lean slightly stooped build | dark grey silk jacket with a mandarin collar and cloth frog buttons, buttoned closed, long sleeves to the wrist, wide black cotton trousers, black cloth sash, black cloth slip-on shoes |
| `opp08` | Straßenkid | m | 19 | 1,70 m | slim wiry build | white karate jacket with the sleeves torn off at the shoulders and frayed edges, plain grey cotton sweatpants with elastic cuffs at the ankles, orange belt, red hand wraps around knuckles and wrists |
| `opp09` | Der Brocken | m | 41 | 1,83 m | heavy-set build with a solid belly | navy blue karate gi with sleeves to mid-forearm, black belt, elastic support bandage on the right knee over the trouser leg |
| `opp10` | Die Lange | w | 27 | 1,80 m | tall long-legged athletic build | charcoal grey karate gi, black belt |
| `opp11` | Der Fels | m | 36 | 1,78 m | stocky barrel-chested build | white heavyweight karate gi, red-and-white panelled belt |
| `opp12` | Die Klinge | w | 45 | 1,72 m | lean sinewy build | white karate gi with black trim along the lapels, black belt |
| `opp13` | Der Schnelle | m | 24 | 1,68 m | lean muscular build | sleeveless white karate top, black karate trousers, white cotton wraps around the ankles, blue fingerless sparring mitts, black belt |
| `opp14` | Der Ausbilder | m | 44 | 1,86 m | heavy bear-like build | black short-sleeved cotton t-shirt, khaki cargo trousers, black belt tied over the t-shirt at the waist |
| `opp15` | Goldsaum | w | 34 | 1,60 m | compact strong build | maroon karate gi with gold embroidered trim at the lapels and cuffs, black belt |
| `opp16` | Der Schwertlose | m | 30 | 1,80 m | lean tall build | white karate jacket tucked into dark indigo pleated wide trousers (hakama) tied at the waist |
| `opp17` | Der Läufer | m | 22 | 1,85 m | very slender long-limbed runner's build | white karate gi, green belt |
| `opp18` | Die Kleine | w | 38 | 1,55 m | short solid build | dark green karate gi, brown belt |
| `opp19` | Der Lebemann | m | 47 | 1,75 m | slightly paunchy middle-aged build | black karate gi, red belt, thin gold chain around the neck |
| `opp20` | Der Ringer | m | 26 | 1,79 m | broad heavy wrestler's build | dark blue heavy double-weave gi, black belt |
| `opp21` | Die Tänzerin | w | 25 | 1,68 m | slim toned build | white karate gi, blue belt, black elastic ankle supports |
| `opp22` | Der Turm | m | 33 | 1,91 m | tall muscular build | light grey karate gi with short sleeves, black belt, black wristbands |
| `opp23` | Der Bär | m | 55 | 1,73 m | stocky heavy build with a broad belly | dark brown heavy cotton karate gi, black belt |
| `opp24` | Die Wespe | w | 29 | 1,57 m | petite wiry build | crimson karate jacket, black karate trousers, black belt |
| `opp25` | Der junge Bulle | m | 21 | 1,94 m | tall heavy broad build | white karate gi, yellow belt |
| `opp26` | Der Stratege | m | 39 | 1,81 m | athletic build | sand-beige karate gi, black belt |
| `opp27` | Die Lehrerin | w | 52 | 1,58 m | slim upright build | dark navy karate gi, black belt with worn edges |
| `opp28` | Der Wanderer | m | 28 | 1,84 m | lean muscular build | white karate gi with frayed sleeve ends, brown belt |
| `opp29` | Die Sturmfront | w | 22 | 1,76 m | tall athletic build | sky-blue karate gi, black belt |
| `opp30` | Der Trainer | m | 44 | 1,69 m | compact barrel-chested build | white karate jacket worn open over a black tank top, black karate trousers, black belt |
| `opp31` | Der Schatten | m | 35 | 1,66 m | small lean build | black karate gi, black belt |
| `opp32` | Die Hünin | w | 40 | 1,82 m | tall broad strong build | bottle-green karate gi, black belt |
| `opp33` | Der Großvater | m | 60 | 1,77 m | solid heavy build | white karate gi, black belt with a gold embroidered edge |
| `opp34` | Der lange Arm | m | 31 | 1,87 m | lean long-limbed build | dark grey karate gi with the sleeves rolled to the elbow, black belt |
| `opp35` | Die Faust | w | 26 | 1,66 m | compact muscular build | white karate gi, brown belt, red fingerless sparring mitts |

## Mona

![Mona](overview_7.jpg)

`mona` ist später dazugekommen und kein Gegner, sondern eine Figur der
[Charakterwahl](../../README.md#charakterwahl): Sie sieht `opp05` ein wenig ähnlich,
trägt aber eine Brille mit schmaler schwarzer Fassung, keine Strähnen vor den Ohren
und einen Gi in Mintgrün. Ihre Blätter entstanden mit Blatt 1 von `opp05` als Vorlage
für Aufbau und Strich (vier Versuche, 6 Credits). Auf allen vieren hingen noch
Strähnen vor den Ohren, deshalb wurden die beiden besten einmal bearbeitet
(3 Credits). Die Texte dazu stehen in `cast.py` unter `MONA`.

## Im Spiel

Die Köpfe von 18 Figuren sind im gezeichneten Aussehen des Spiels, jeweils aus
Variante 1: die der 17 Gegner und der von Mona. Körper und Anzug kommen von der Spielerfigur, die Anzugfarbe aus
`data/opponents.json`. Wie das geht, steht in der
[README](../../README.md#gezeichnete-köpfe).

| Gegner | Figur | Gegner | Figur | Gegner | Figur |
| --- | --- | --- | --- | --- | --- |
| Sparringspartner | `opp13` | Kupfer | `opp09` | Sand | `opp26` |
| Grün | `opp25` | Oliv | `opp03` | Nachtblau | `opp30` |
| Ocker | `opp06` | Flieder | `opp29` | Gold | `opp01` |
| Violett | `opp05` | Weinrot | `opp14` | Blau | `opp04` |
| Braun | `opp02` | Türkis | `opp10` | Schwarz | `opp07` |
| Petrol | `opp08` | Rosa | `opp32` | | |

`opp08` ist nur mit dem Kopf dabei, ohne Handbandagen und ohne die Kleidung
des Blatts.

![Alle Gegner](../../docs/gegner_gezeichnet.jpg)

## Schiedsrichter

`referee/` enthält den Schiedsrichter: der ältere Bruder des Kämpfers in Schwarz,
mit langen weißen Haaren und großem Bart. `stand.jpg` ist das Ausgangsbild, die
übrigen sind Bearbeitungen davon mit jeweils anderer Armhaltung (Seedream 5.5,
zusammen 13,5 Credits). [`tools/characters/referee.py`](../../tools/characters/referee.py)
stellt sie frei, richtet sie aufeinander aus und schreibt die Spritebilder:

```bash
python3 tools/characters/referee.py
```

```bash
python3 tools/motion_test/pack_drawn.py
```

## Neu erzeugen

```bash
python3 tools/characters/cast.py --batches BATCH_DIR --skip player
```

schreibt `cast.json` und Higgsfield-Batchdateien mit je 12 Aufträgen
(Auftragsnummer = Figur × 4 + Variante). Die Batches werden mit
`generate_image_batch` abgeschickt. Danach die PNGs als
`<id>_<n>.png` in einen Ordner laden und packen:

```bash
python3 tools/characters/pack.py RAW_DIR
```

Figuren ohne PNG im Ordner behalten die Blätter, die sie haben. Einzelne Figuren lassen sich über `--skip` ausnehmen oder in `cast.py`
ändern; jedes neue Bild kostet 1,5 Credits.
