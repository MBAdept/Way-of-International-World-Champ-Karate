# Streiche: was dem Schiedsrichter passiert

Achtzehn kurze Szenen, in denen der Schiedsrichter aus dem Spiel gestört wird, bevor er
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
diese Stelle zweimal. Musik und Sprache kommen in keinem der Filme vor.

In Toronto läuft der Mann im Film nur an der kurzen Strecke vorbei, die das Filmbild zeigt.
Sein Gang wiederholt sich aber alle 28 Bilder. `cut.py` trennt ihn deshalb vom Schiedsrichter
und behält einen Umlauf davon; das Spiel setzt die Umläufe aneinander, sodass er den ganzen
Bildschirm überquert. Seine Schritte wandern dabei von links nach rechts.

Die Szene in Wien dauert 14 Sekunden und besteht aus acht Filmen. Köche und Frau gehen darin
auf der Stelle, jeder in seinem eigenen Film; ihre Vorlagen ([`wien`](wien)) hat Seedream 5.5
gezeichnet. Der Schiedsrichter schüttelt den Kopf, überlegt, schaut ihr nach und nickt in vier
weiteren. `cut.py` misst Schrittlänge und Takt, legt für An- und Abmarsch einen Doppelschritt in
Schleife und setzt den Teil mit der Frage genau dorthin, wo er hingehört. Die Zeitleiste steht
unter `SCENES`, auch die Geräusche der acht Filme mischt das Werkzeug daraus, jedes an der Stelle
des Bildschirms, an der die Figur gerade ist.

In Negril trägt der Mann Grün, deshalb steht dort alles auf Magenta statt auf Grün. `cut.py` kehrt
die Farben für das Freistellen um und danach zurück. Sein Hemd war im Film nur grün und gelb
gestreift; das Werkzeug zieht an jeder Grenze dazwischen einen schwarzen Streifen. Zwei Stellen
zeigt der Schnitt doppelt, damit man beide Sprechblasen in Ruhe lesen kann.

Im Páramo de Sumapaz kommen so viele, dass der Schiedsrichter in den Filmen kleiner steht (`frames.py`
mit Größe und Fußlinie, dieselben Zahlen stehen in `CROWDS` in `cut.py`). Der erste Film zeigt, wie die
Tiere kommen und sich setzen, der zweite, was er dann tut. Dort rühren sie sich nicht, deshalb genügt
von ihnen ein einziges Bild. Auf dem Weg vom Bildrand bis in den Film laufen sie im Kreis derselben
Schrittbilder, und ihre Schatten malt das Werkzeug neu, weil das Freistellen sie mit dem Grün entfernt.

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
| `wien_koch1.mp4` | Der erste Koch trägt ein Beuschl mit Knödel vorbei | 5 s | 22,5 | `9a14e12b-f5a2-403f-96f3-d84de6b90b2c` |
| `wien_koch2.mp4` | Der zweite trägt ein riesiges Schnitzel | 5 s | 22,5 | `685fdf3a-6ea3-4e36-9931-48d7fd0830f4` |
| `wien_koch3.mp4` | Der dritte trägt eine Sachertorte | 5 s | 22,5 | `5b94cb83-7ae7-4d1b-b254-36fdfe3dbe7d` |
| `wien_dirndl.mp4` | Eine Frau im Dirndl geht mit einem Blumenkorb vorbei | 5 s | 22,5 | `77ce8ee7-4c05-4199-94b6-469aaaec19ce` |
| `wien_kopf.mp4` | Er schüttelt zweimal den Kopf | 6 s | 27 | `777ee1f1-8222-4a16-83b2-9b7604411ab3` |
| `wien_denken.mp4` | Er streicht sich überlegend den Bart und schüttelt dann den Kopf | 6 s | 27 | `f9a1f300-762f-4daf-95f4-b8aceccc5ad2` |
| `wien_blick.mp4` | Er schaut ihr nach, dreht sich um und läuft hinterher | 7 s | 31,5 | `cf097847-c8c3-44ec-9042-90627e9adf3e` |
| `wien_nicken.mp4` | Er nickt, dass die Mähne fliegt | 4 s | 18 | `e1a920a4-8e75-42a6-8f73-e64b77e04857` |
| `kolkata.mp4` | Ein Koch reicht ihm eine Schale Curry, die ihm viel zu scharf ist | 6 s | 27 | `d431c0a4-8f3a-424b-8cd7-715b6887c647` |
| `negril.mp4` | Ein Mann mit langen Dreadlocks tippt ihm auf die Schulter, beide wechseln ein paar Worte | 8 s | 36 | `f6df1598-c7ca-44a5-aec0-9bd0e42e4969` |
| `sumapaz_kommen.mp4` | Capybaras kommen von allen Seiten und setzen sich im Halbkreis um ihn | 6 s | 27 | `f1ec8075-2bae-4ea5-baa2-7ec92900bafe` |
| `sumapaz_scham.mp4` | Er schaut eines nach dem anderen an, hält sich die Hände vor die Augen, hebt den Arm | 8 s | 36 | `eba5cd97-e6b6-479b-9a52-a448f7e4a5ea` |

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

Die vier Figuren für Wien, ebenfalls je 1,5 Credits:

| Bild | Job |
| --- | --- |
| Koch mit Beuschl | `b8745d9c-8fc1-46dc-9b7d-902e28702ebc` |
| Koch mit Schnitzel | `119a5d15-ec8b-4414-90c6-2ed964efac25` |
| Koch mit Sachertorte | `d98e45d0-1f93-4350-9a84-14ad1282a421` |
| Frau im Dirndl | `de4ea137-a461-423c-bf4d-c0c47f97b3ef` |

Die beiden Schlüsselbilder mit den Capybaras, ebenfalls je 1,5 Credits: `e1a24b09-9b31-448a-9b57-ef54a13adb5d`,
`6aae135f-2e6e-4a1b-93e5-72b490b6d49f`.

Zusammen 784,5 Credits: 760,5 für die Filme, 24 für die Bilder.
