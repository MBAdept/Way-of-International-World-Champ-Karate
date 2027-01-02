# Streiche: was dem Schiedsrichter passiert

Vierzehn kurze Filme, in denen der Schiedsrichter aus dem Spiel gestört wird, bevor er
den Sieger nennt. Im Spiel stecken daraus nur die freigestellten Bilder und die
Geräusche ([`assets/pranks`](../../assets/pranks)), siehe „Streiche“ in der
[README](../../README.md#streiche).

## So sind sie entstanden

1. [`tools/pranks/frames.py`](../../tools/pranks/frames.py) setzt zwei Bilder der
   Spielfigur auf Grün: wie er immer dasteht (`start.png`) und mit erhobenem Arm
   (`end.png`). Nur diese Figur, ein eigener Entwurf, dient als Vorlage.
2. Wo er am Ende anders aussieht (Tauben, Katze, Federn, Binden …), hat Seedream 5.5
   das Endbild nach einer Beschreibung ergänzt: [`ends`](ends), je 1,5 Credits.
3. Seedance 2.0 (720p, 16:9, mit Ton, 4,5 Credits je Sekunde) hat die Bewegung
   zwischen Anfangs- und Endbild gezeichnet. Weil der Film mit seinem Standbild
   beginnt, schließt er im Spiel ohne Sprung an.
4. [`tools/pranks/cut.py`](../../tools/pranks/cut.py) stellt frei, kürzt, legt gleiche
   Bilder zusammen, packt alles in eine Bildseite je Streich und gleicht die
   Lautstärke an:

```bash
python3 -I tools/pranks/cut.py art/pranks --sheets=vorschau
```

Die Schrift auf dem Schild in Memphis stammt nicht aus dem Film: Das Schild war dort
leer, `cut.py` findet es in jedem Bild und schreibt den Text in der passenden Neigung
darauf. In Sydney duckt sich der Schiedsrichter im Film nur einmal; der Schnitt zeigt
diese Stelle zweimal. Musik und Stimmen kommen in keinem der Filme vor.

In Toronto läuft der Mann im Film nur an der kurzen Strecke vorbei, die das Filmbild zeigt.
Sein Gang wiederholt sich aber alle 28 Bilder. `cut.py` trennt ihn deshalb vom Schiedsrichter
und behält einen Umlauf davon; das Spiel setzt die Umläufe aneinander, sodass er den ganzen
Bildschirm überquert. Seine Schritte wandern dabei von links nach rechts.

## Aufträge bei Higgsfield

| Film | Inhalt | Länge | Credits | Job |
| --- | --- | --- | --- | --- |
| `dojo.mp4` | Ein Schüler serviert Tee, der erhobene Arm schleudert die Tasse hoch | 6 s | 27 | `d01a651e-08a9-448e-b5cc-dfe2e8c7f023` |
| `sevilla.mp4` | Eine Flamencotänzerin dreht ihn einmal um sich selbst | 6 s | 27 | `ba3a343f-83d2-4583-ab91-828cde3d0420` |
| `krakau.mp4` | Erst landet eine Taube auf seinem Kopf, dann eine zweite | 6 s | 27 | `11095c24-4aa2-43e1-a971-672bfaa8c7f6` |
| `machu_picchu.mp4` | Ein Lama schaut ihn an, er schaut zurück, es spuckt | 7 s | 31,5 | `5b8ebcd0-a277-4419-a896-9ebe13605814` |
| `madagaskar.mp4` | Zwei Lemuren klettern auf ihm herum, einer zieht am Bart | 7 s | 31,5 | `01155fe8-3b20-47f2-8c22-635eb3815a25` |
| – | derselbe Streich, erster Versuch, nicht verwendet (kurz drei Lemuren, keiner zog) | 7 s | 31,5 | `ae0bd28c-8558-4e5f-af94-6368e194aad8` |
| `memphis.mp4` | Ein Fan hält ihm ein Schild vors Gesicht | 6 s | 27 | `51c07927-c29b-418c-89ab-b9b2cdcb6afb` |
| `bukhansan.mp4` | Ein Wanderer bittet ihn um ein Erinnerungsfoto | 7 s | 31,5 | `c19d33dc-bcd6-4a2e-a144-5781f33e93e9` |
| `sydney.mp4` | Ein Surfer dreht sich mit seinem langen Brett um | 7 s | 31,5 | `e92061a3-4b0e-4ad2-afac-6ab043878ea1` |
| `sakkara.mp4` | Eine Mumie wickelt ihn im Vorbeigehen mit ein | 7 s | 31,5 | `420e3b92-caaf-402b-9bde-e9246958b6d3` |
| `bergen.mp4` | Ein Fisch fliegt durchs Bild, er fängt ihn | 5 s | 22,5 | `d550f16b-25d8-4ea9-a19e-469f411b4abf` |
| `rio.mp4` | Eine Sambatänzerin setzt ihm einen riesigen Federschmuck auf | 6 s | 27 | `844451a6-6df6-47ba-829a-eb14b6f53121` |
| `istanbul.mp4` | Eine Katze springt auf seinen Arm und rollt sich ein | 7 s | 31,5 | `294acded-cb44-48ee-8872-1b030e3aa196` |
| `toronto.mp4` | Ein Mann im weißen Glitzeranzug läuft vorbei, der Schiedsrichter schaut ihm nach | 7 s | 31,5 | `a636b35c-28a0-4e79-9ca2-fd59348bd72e` |
| `namibia.mp4` | Vier Erdmännchen stellen sich neben ihn, und alle fünf schauen in dieselbe Richtung | 7 s | 31,5 | `5fda02bd-a371-4ff5-8807-d1c27447f2c9` |

Zehn Endbilder zu je 1,5 Credits:

| Bild | Job |
| --- | --- |
| Tee | `7f4f86aa-23dc-46d9-9389-58d366fb43c7` |
| Tauben | `a7924bf2-cbbf-4b48-ba4c-f3da4394558a` |
| Lemur | `e239d152-4594-43b4-a707-afa7aff45ac0` |
| Schild | `830fd473-9e80-489e-9b9b-565dc97ac3f9` |
| Liegend | `d10b6294-86b0-46c9-bbbb-708b295678dc` |
| Binden | `fc082ee3-03e7-4fdd-a36c-2a9a39d454cd` |
| Fisch | `3d683b93-f3b3-49b1-b160-e874ad174299` |
| Federschmuck, Arm oben | `9996cbbe-b6a4-4fa7-92df-124cec611257` |
| Federschmuck, stehend (nicht gebraucht) | `18b06782-1931-4129-8cf0-659ad0dafe6a` |
| Katze | `87b05908-f15d-4a8e-bb67-e5c22242ce88` |

Zusammen 456 Credits: 441 für die Filme, 15 für die Bilder.
