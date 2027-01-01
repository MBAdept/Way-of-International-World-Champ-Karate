# Messung: Sprungtritt gegen Vorwärtssalto

Testsituation: Im Moment des Kampfbeginns („Gong“) springt der Gegner einen Vorwärtssalto auf den
Spieler zu, der Spieler antwortet mit dem Sprungtritt. Der Start des Tritts wird Bild für Bild
(1/60 s) von 0 bis 75 Bildern nach dem Gong verschoben, alles andere bleibt gleich. Es gibt keinen
Zufall, jeder Lauf liefert dieselben Zahlen.

```bash
godot --headless --path . --fixed-fps 60 -s tools/tests/somersault_vs_jump_kick.gd
```

Mit `-- --out=data/salto_timing.json` schreibt der Test seine Ergebnisse dorthin, wo die Übung im
Spiel (Taste U) sie abliest. Eigene Werte: `--motion=<Variante aus data/motion.json>` und
`--start=480,1440`.

## Zeitfenster für einen vollen Treffer

| Bewegung | Startpositionen | Treffer im Flug: Start des Tritts nach dem Gong | Breite | bis zum Ende der Landung |
|---|---|---|---|---|
| bisher | 35 % / 65 % (680 / 1240 px) | Bild 7–9 = 117–150 ms | **3 Bilder = 50 ms** | nichts zusätzlich |
| bisher | 25 % / 75 % (480 / 1440 px) | nicht möglich | – | – |
| neu | 35 % / 65 % (680 / 1240 px) | Bild 0–9 = 0–150 ms | 10 Bilder = 167 ms | nichts zusätzlich |
| **neu** | **25 % / 75 % (480 / 1440 px)** | **Bild 10–16 = 167–267 ms** | **7 Bilder = 117 ms** | nur halbe Treffer, Bild 21–32 = 350–533 ms |

- Ein Bild ist hier immer 1/60 s = 16,7 ms.
- „Treffer im Flug“: Der Gegner ist noch in der Luft, wenn der Fuß ihn trifft. „Landung“: Er steht
  schon wieder auf dem Boden, kann aber noch nichts tun.
- Bis Version 0.2.0 traf der Sprungtritt während des ganzen Flugs, auch stehende Gegner. Das Fenster
  war 11 Bilder = 183 ms breit (Bild 10–20), mit Landung 22 Bilder. Seit 0.2.1 trifft er Stehende nur
  noch, wenn das Bein gerade ankommt. Seit 0.2.2 fliegt er höher und trifft auf Kinnhöhe; das
  Fenster bei 25 % / 75 % ist gleich geblieben. Das Video [salto_sprungtritt.mp4](salto_sprungtritt.mp4) zeigt
  noch die früheren Werte.
- Mit den bisherigen Werten kommen sich beide bei 25 % / 75 % nicht nahe genug (Salto 220 px, Tritt
  120 px plus Beinlänge, Abstand 960 px).
- Bei der neuen Bewegung aus dem alten Abstand müsste man fast im selben Moment losspringen wie der
  Gegner. Neue Bewegung und neuer Abstand gehören also zusammen.

## Was sich an den beiden Sprüngen geändert hat

| | Sprungtritt bisher | neu | Salto vorwärts bisher | neu |
|---|---|---|---|---|
| Eingabe bis Trefferphase | 300 ms | 150 ms | – | – |
| Zeit in der Luft | 500 ms | 300 ms | 600 ms | 400 ms |
| Höhe der Flugbahn | 126 px | 95 px | 197 px | 140 px |
| Weite | 120 px | 360 px | 220 px | 540 px |
| Landung bis wieder handlungsfähig | 200 ms | 217 ms | 150 ms | 217 ms |
| gesamt | 850 ms | 617 ms | 900 ms | 767 ms |
