# Klänge

`raw/` enthält das Rohmaterial, daraus baut `tools/sounds/make_sounds.py` die 133 Klänge in `assets/sounds`
(schneiden, Schläge und Tritte mit eigenen, berechneten Knall-, Klopf- und Wuchtanteilen schichten, schmaler,
angezerrter Klang mit kurzem Hall wie in einer alten Filmsynchronisation). Welcher Klang wann kommt, steht in
`data/sounds.json`. Die beiden Klänge zum neuen Gürtel (`rise`, `master`) sind ganz berechnet: gezupfte Saiten,
Glöckchen und Trommeln, beim schwarzen Gürtel kommt der Gong dazu. Auch der Stier der Bonusrunde ist ganz
berechnet: Hufe (`hoof`), Schnauben (`snort`), Prusten (`huff`) und Stöhnen (`moan`), in Monas Runde dazu das
Bremsen (`skid`), sein Muhen (`moo`, fragend `moo_ask`) und die Herzchen (`pop`).

| Dateien | Inhalt | Quelle |
|---|---|---|
| `punch_*`, `kick_*` | Schlag und Tritt gegen einen Anzug | mirelo_text_to_sfx_2 |
| `swish_*`, `swoosh_*` | Luft bei Faust und Bein | mirelo_text_to_sfx_2 |
| `fall_*`, `land_*`, `gong_*` | Sturz, Landung, Gong | mirelo_text_to_sfx_2 |
| `kiai_high_1/2` | hohe, schrille Kampfschreie (Spielerfigur) | seed_audio_1_5 |
| `kiai_deep` | tiefe, raue Kampfschreie (Männer) | seed_audio_1_5 |
| `kiai_woman`, `kiai_woman_low` | Kampfschreie (Frauen, hell und tief) | seed_audio_1_5 |
| `pain_man`, `pain_old`, `pain_woman` | kurze Schmerzlaute und lange Schreie (im Spiel je auf ein Viertel gekürzt) | seed_audio_1_5 |

Alles ist für dieses Spiel erzeugt (das Rohmaterial über Higgsfield, nur nach Textbeschreibung). Es wurden keine Filme gesampelt und
keine Stimmen wirklicher Personen nachgebildet.
