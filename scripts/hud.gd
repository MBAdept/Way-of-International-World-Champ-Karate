extends Control
## On-screen help: list of all techniques with their input and scores, the current
## move, a little joystick display and the key bindings.

const DIRS := {
	"up": Vector2(0, -1), "up_forward": Vector2(1, -1), "forward": Vector2(1, 0), "down_forward": Vector2(1, 1),
	"down": Vector2(0, 1), "down_back": Vector2(-1, 1), "back": Vector2(-1, 0), "up_back": Vector2(-1, -1),
}
const COL_PANEL := Color(0.05, 0.07, 0.12, 0.72)
const COL_TEXT := Color(0.93, 0.94, 0.97)
const COL_DIM := Color(0.77, 0.82, 0.90)
const COL_HOT := Color(1.0, 0.86, 0.35)
const COL_FIRE := Color(0.96, 0.36, 0.26)
const COL_ACRO := Color(0.30, 0.66, 1.0)
const LIST_ROOM := 592.0       # height of all rows of the move list

var main: Node = null
var font: Font


func setup(main_node: Node) -> void:
	main = main_node
	font = get_theme_default_font()


func _process(_delta: float) -> void:
	queue_redraw()


func _text(pos: Vector2, text: String, size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string_outline(font, pos, text, align, width, size, 6, Color(0.03, 0.04, 0.08, 0.85))
	draw_string(font, pos, text, align, width, size, color)


func _arrow(c: Vector2, dir: Vector2, r: float, color: Color) -> void:
	var d := dir.normalized()
	var n := Vector2(-d.y, d.x)
	var tip := c + d * r
	var base := c + d * (r * 0.15)
	draw_line(c - d * r, base, color, r * 0.32, true)
	draw_colored_polygon(PackedVector2Array([tip, base + n * r * 0.62, base - n * r * 0.62]), color)


func _button(c: Vector2, r: float, color: Color) -> void:
	draw_circle(c, r, color)
	draw_arc(c, r, 0, TAU, 20, Color(0.1, 0.05, 0.05), 2.0, true)


func _draw() -> void:
	if main == null or main.page.visible or main.journey.covers():      # the high scores are on the screen
		return
	var fighter: Karateka = main.fighter
	if main.play == "levels":
		_draw_level()
	elif main.play == "match":
		_draw_match()
	elif main.play == "free":
		_draw_fight()
	elif main.play == "timing":
		_draw_timing()
	else:
		_draw_title(fighter)
	if main.show_list:
		_draw_list(fighter)
		if main.play != "match":
			_draw_stick()
	if not main.fight.active:
		_draw_current()
	if not main.note.is_empty():
		_text(Vector2(0, get_size().y - 150), main.note["text"], 34, Color(COL_HOT, clampf(main.note["left"] / 0.4, 0.0, 1.0)),
				HORIZONTAL_ALIGNMENT_CENTER, get_size().x)
	_draw_promotion()
	_draw_help()


func _draw_title(fighter: Karateka) -> void:
	_text(Vector2(40, 62), "KARATE · Proof of Concept", 40, COL_TEXT)
	var look := "gezeichnet per Motion-Transfer" if fighter.drawn else "Blender"
	_text(Vector2(42, 96), "Karateka-Sprite · %s · %s" % [Roster.figure(Settings.figures[0])["name"], look], 22, COL_DIM)


func _draw_list(fighter: Karateka) -> void:
	var facing := float(fighter.facing)
	var order: Array = (main.moves["order"] as Array).filter(func(key: String) -> bool: return main.table.has(key))
	var row_h := minf(37.0, LIST_ROOM / order.size())
	var panel := Rect2(30, 144 if not main.fight.active else 200, 640, 62 + row_h * order.size())
	draw_rect(panel, COL_PANEL)
	draw_rect(panel, Color(1, 1, 1, 0.10), false, 2.0)
	_text(panel.position + Vector2(18, 38), main.set_label(), 28, COL_HOT)
	if main.play != "match":
		_text(panel.position + Vector2(panel.size.x - 18 - 300, 36), "Tab: bisherige Steuerung" if main.set_id == "two" else "Tab: wechseln", 20, COL_DIM,
				HORIZONTAL_ALIGNMENT_RIGHT, 300)
	var active: String = main.current_key()
	var y := panel.position.y + 58.0
	for key: String in order:
		var mv: Dictionary = main.table[key]
		var parts := key.split("+")
		var hot := key == active
		if hot:
			draw_rect(Rect2(panel.position.x + 4, y + 2, panel.size.x - 8, row_h - 3), Color(1.0, 0.86, 0.35, 0.16))
		var c := Vector2(panel.position.x + 34, y + row_h * 0.5)
		var d: Vector2 = DIRS[parts[0]]
		_arrow(c, Vector2(d.x * facing, d.y), 12.0, COL_HOT if hot else COL_TEXT)
		if parts.size() > 1:
			_button(c + Vector2(34, 0), 10.0, COL_ACRO if parts[1] == "acro" else COL_FIRE)
		var line := y + row_h * 0.5 + 7.5
		_text(Vector2(panel.position.x + 96, line), mv.get("name", ""), 21, COL_HOT if hot else COL_TEXT)
		var sc := ""
		if mv.has("half"):
			sc = "%d / %d" % [int(mv["half"]), int(mv["full"])]
		elif mv.has("double"):
			sc = "%d / 2× %d" % [int(mv["full"]), int(mv["double"])]
		_text(Vector2(panel.position.x + panel.size.x - 18 - 200, line), sc, 21, COL_HOT if hot else COL_DIM,
				HORIZONTAL_ALIGNMENT_RIGHT, 200)
		y += row_h
	_text(Vector2(panel.position.x + 18, panel.end.y + 28), "Punkte: halber / voller Punkt", 18, COL_DIM)
	if main.has_acro():
		var x := panel.end.x - 18.0
		for entry: Array in [["Akrobatik", COL_ACRO], ["Feuer", COL_FIRE]]:
			x -= font.get_string_size(entry[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
			_text(Vector2(x, panel.end.y + 28), entry[0], 18, COL_DIM)
			_button(Vector2(x - 16.0, panel.end.y + 22), 8.0, entry[1])
			x -= 46.0
	_text(Vector2(panel.position.x + 18, panel.end.y + 84), "Hoher Fußstoß: Feuer halten, unten zur anderen Seite = halbe Drehung", 18, COL_DIM)
	if fighter.drawn:
		var dc := fighter.drawn_count()
		var what := "alle Animationen" if dc.x == dc.y else "%d von %d Animationen, der Rest aus Blender" % [dc.x, dc.y]
		_text(Vector2(panel.position.x + 18, panel.end.y + 56), "G: Aussehen · gezeichnet: " + what, 18, COL_HOT)
	else:
		_text(Vector2(panel.position.x + 18, panel.end.y + 56), "G: Aussehen · Blender", 18, COL_DIM)


func _draw_stick() -> void:
	var size := get_size()
	var jc := Vector2(size.x - 150, 250 if main.fight.active else 150)
	draw_circle(jc, 86.0, COL_PANEL)
	draw_arc(jc, 86.0, 0, TAU, 48, Color(1, 1, 1, 0.14), 2.0, true)
	var st: Vector2i = main.stick()
	for key: String in DIRS:
		var d: Vector2 = DIRS[key]
		var on := st.x == int(d.x) and st.y == int(d.y)
		_arrow(jc + d.normalized() * 56.0, d, 11.0, COL_HOT if on else Color(1, 1, 1, 0.25))
	draw_circle(jc + Vector2(st).normalized() * 22.0, 15.0, COL_TEXT)
	var down: String = main.button()
	var at := jc + Vector2(-140, 44)
	var buttons := [["Feuer", "fire", COL_FIRE]]
	if main.has_acro():
		buttons.push_front(["Akrobatik", "acro", COL_ACRO])
	for b: Array in buttons:
		draw_circle(at, 26.0, b[2] if down == b[1] else Color((b[2] as Color).darkened(0.62), 0.9))
		draw_arc(at, 26.0, 0, TAU, 32, Color(1, 1, 1, 0.3), 2.0, true)
		_text(at + Vector2(-60, 60), b[0], 20, COL_DIM, HORIZONTAL_ALIGNMENT_CENTER, 120)
		at.x -= 110.0


func _draw_current() -> void:
	var size := get_size()
	var cur: Dictionary = main.current_move()
	if not cur.is_empty():
		_text(Vector2(0, size.y - 92), cur.get("name", ""), 46, COL_TEXT, HORIZONTAL_ALIGNMENT_CENTER, size.x)
		_text(Vector2(0, size.y - 50), main.score_text(cur), 28, COL_HOT, HORIZONTAL_ALIGNMENT_CENTER, size.x)


func _draw_help() -> void:
	var size := get_size()
	var help := "Pfeile/WASD: Richtung   Leertaste/Strg: Feuer   K: Level spielen   G: Aussehen   T: Zeitlupe   H: Trefferpunkte   1–5: Treffer einstecken   P: Demo   M: Musik   V: Klänge   F11: Vollbild   Esc: Titel"
	if main.fight.active:
		help = "Pfeile/WASD: Richtung   Leertaste/Strg: Feuer   Tab: Steuerung   L: Techniktafel   R: neuer Kampf   K: Training   U: Übung   B: Bewegung   N: Abstand   G: Aussehen   T: Zeitlupe   P: Computer   M/V: Ton   C: Wackeln   Esc: Titel"
	if main.play == "levels":
		help = "Pfeile/WASD: Richtung   Leertaste/Strg: Feuer   Tab: Steuerung   L: Techniktafel   R: Level neu   Bild auf/ab: Level   K: freier Kampf   B: Bewegung   N: Abstand   G: Aussehen   T: Zeitlupe   P: Computer   M/V: Ton   C: Wackeln   Esc: Titel"
	if main.has_acro():
		help = help.replace("Strg: Feuer", "Strg: Feuer   Umschalt: Akrobatik")
	if main.play == "timing":
		help = "Hoch + Feuer: Sprungtritt   B: neue / bisherige Bewegung   N: neuer / bisheriger Startabstand   T: Zeitlupe   H: Trefferzonen   R: von vorn   U: zurück zum freien Kampf"
	if main.play == "match":
		help = "%s: W A S D, F Feuer, G Akrobatik   %s: Pfeile, Strg rechts Feuer, Umschalt rechts Akrobatik   L: Techniktafel   M: Musik   F11: Vollbild   Esc: Titel" % Versus.sides(Settings.figures).map(func(s: Dictionary) -> String: return s["name"])
	if main.demo or main.fight.auto_player:
		help = "DEMO läuft – P beendet"
	var letters := 19
	while letters > 12 and font.get_string_size(help, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x > size.x - 50.0:
		letters -= 1
	_text(Vector2(0, size.y - 14), help, letters, COL_DIM, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 30)


const COL_WHITE := Color(0.93, 0.93, 0.95)
const COL_PAPER := Color(0.93, 0.88, 0.77, 0.97)
const COL_INK := Color(0.13, 0.10, 0.10)
## height of the strip with the rank under the player's board
const RANK_H := 58.0


## Free fight: score boards at the top, the last judgement between them.
func _draw_fight() -> void:
	var size := get_size()
	var names := ["Spieler" if not main.fight.auto_player else "Spieler (Computer)", main.fight.profiles[0]["name"]]
	for i in 2:
		_board(i, names[i], str(main.fight.points[i]))
	var c: Dictionary = main.call_out
	if not c.is_empty():
		var fade := clampf(c["left"] / 0.3, 0.0, 1.0)
		var col := COL_HOT if c["who"] == 0 else Color(0.45, 0.85, 0.88)
		_text(Vector2(480, 70), "%s: +%d" % [names[c["who"]], c["points"]], 40, Color(col, fade),
				HORIZONTAL_ALIGNMENT_CENTER, size.x - 960)
		_text(Vector2(480, 110), c["text"], 26, Color(COL_TEXT, fade), HORIZONTAL_ALIGNMENT_CENTER, size.x - 960)


## Practice: time from the gong to the start of the kick on a scale, with the
## measured window.
func _draw_timing() -> void:
	const LAST := 50.0
	var d: TimingDrill = main.drill
	var box := Rect2(get_size().x * 0.5 - 520.0, 26.0, 1040.0, 236.0)
	draw_rect(box, COL_PANEL)
	draw_rect(box, Color(1, 1, 1, 0.10), false, 2.0)
	_text(box.position + Vector2(24, 40), "Timing-Übung: Sprungtritt gegen Vorwärtssalto", 28, COL_TEXT)
	_text(box.position + Vector2(24, 72), "%s · Startabstand %s" % [Motion.label(main.fight.motion), "35 % / 65 %" if main.fight.near else "25 % / 75 %"], 21, COL_DIM)
	_text(box.position + Vector2(24, 40), "Volle Treffer %d / %d" % [d.hits, d.tries], 24, COL_DIM, HORIZONTAL_ALIGNMENT_RIGHT, box.size.x - 48)
	var bar := Rect2(box.position + Vector2(40, 142), Vector2(box.size.x - 80, 30))
	var px := bar.size.x / LAST
	draw_rect(bar, Color(1, 1, 1, 0.10))
	var air: Array = d.window("air")
	var busy: Array = d.window("busy")
	if not busy.is_empty():
		draw_rect(Rect2(bar.position.x + busy[0] * px, bar.position.y, (busy[1] - busy[0] + 1) * px, bar.size.y), Color(0.45, 0.72, 0.35, 0.45))
	if not air.is_empty():
		draw_rect(Rect2(bar.position.x + air[0] * px, bar.position.y, (air[1] - air[0] + 1) * px, bar.size.y), Color(0.45, 0.85, 0.35, 0.95))
	for i in range(0, int(LAST) + 1, 5):
		var x := bar.position.x + i * px
		draw_line(Vector2(x, bar.end.y), Vector2(x, bar.end.y + 8), COL_DIM, 2.0)
		_text(Vector2(x - 40, bar.end.y + 28), str(i), 17, COL_DIM, HORIZONTAL_ALIGNMENT_CENTER, 80)
	_text(Vector2(bar.position.x, bar.end.y + 52), "Bilder (1/60 s) vom Gong bis zum Start des Tritts · hellgrün: Treffer im Flug · dunkelgrün: Treffer bei der Landung", 18, COL_DIM)
	if d.delay >= 0:
		var x := bar.position.x + (minf(d.delay, LAST - 0.5) + 0.5) * px
		draw_line(Vector2(x, bar.position.y - 8), Vector2(x, bar.end.y + 8), COL_HOT, 5.0)
	var text := "Achtung …"
	var col := COL_TEXT
	match d.phase:
		TimingDrill.Phase.RUN:
			text = "Jetzt!"
			col = COL_FIRE
		TimingDrill.Phase.SHOW:
			var said: String = {"full": "voller Treffer", "half": "halber Treffer", "miss": "daneben", "none": "kein Sprungtritt"}[d.result]
			text = said if d.delay < 0 else "%d Bilder = %d ms nach dem Gong: %s" % [d.delay, roundi(d.delay * 1000.0 / 60.0), said]
			col = COL_HOT if d.result == "full" else COL_TEXT
	_text(Vector2(bar.position.x, bar.position.y - 18), text, 30, col, HORIZONTAL_ALIGNMENT_CENTER, bar.size.x)


func _gi(who: int) -> Color:
	var c: Color = main.fight.fighters[who].gi
	return c if c.a > 0.0 else COL_WHITE


## Name and score of a fighter, player on the left, the opponents on the right
## in the order in which they start. Returns the panel.
func _board(who: int, title: String, score: String) -> Rect2:
	var w := 420.0 if main.fight.fighters.size() < 3 else 400.0
	var from_right: int = main.fight.fighters.size() - 1 - who
	var box := Rect2(30.0 if who == 0 else get_size().x - 30.0 - w - from_right * (w + 20.0), 26.0, w, 104.0)
	draw_rect(box, COL_PANEL)
	draw_rect(box, Color(1, 1, 1, 0.10), false, 2.0)
	draw_rect(Rect2(box.position.x if who == 0 else box.end.x - 10.0, box.position.y, 10.0, box.size.y), _gi(who))
	var align := HORIZONTAL_ALIGNMENT_LEFT if who == 0 else HORIZONTAL_ALIGNMENT_RIGHT
	_text(box.position + Vector2(26, 36), title, 24, COL_DIM, align, w - 52)
	_text(box.position + Vector2(26, 86), score, 46, COL_TEXT, align, w - 52)
	if who == 0 and main.play != "match":
		_draw_rank(box)
	return box


## Under the player's board: the belt he wears, his grade and what comes next.
func _draw_rank(board: Rect2) -> void:
	var rank: int = main.grading.rank
	var box := Rect2(board.position.x, board.end.y, board.size.x, RANK_H)
	draw_rect(box, COL_PANEL)
	BeltIcon.draw(self, Rect2(box.position + Vector2(0, 2), Vector2(box.size.x, 16)), rank)
	_text(box.position + Vector2(84, 44), Ranks.grade(rank), 24, COL_TEXT)
	var next := "höchster Grad"
	if rank + 1 < Ranks.size():
		var other := Ranks.belt_name(rank + 1) != Ranks.belt_name(rank)
		next = "%s ab %d" % [Ranks.belt_name(rank + 1) if other else Ranks.grade(rank + 1), Ranks.from(rank + 1)]
	_text(box.position + Vector2(150, 42), next, 19, COL_DIM, HORIZONTAL_ALIGNMENT_RIGHT, box.size.x - 168)


## A new belt: a paper strip comes in from the left, under the player's board.
func _draw_promotion() -> void:
	var news: Dictionary = main.grading.news
	if news.is_empty():
		return
	var t: float = news["t"]
	var inside := ease(clampf(t / 0.25, 0.0, 1.0), 0.3) * ease(clampf((Grading.SHOW - t) / 0.25, 0.0, 1.0), 0.3)
	var rank: int = news["rank"]
	var box := Rect2(30.0 - (1.0 - inside) * 480.0, 130.0 + RANK_H + 14.0, 420.0, 128.0)
	draw_rect(Rect2(box.position + Vector2(6, 8), box.size), Color(0, 0, 0, 0.35))
	draw_rect(box, COL_PAPER)
	draw_rect(box.grow(-6.0), Color(COL_INK, 0.35), false, 2.0)
	var fresh: bool = Ranks.belt_name(rank) != Ranks.belt_name(news["before"])
	_ink(box, 46.0, "Neuer Gürtel!" if fresh else "Aufstieg!", 36, COL_INK)
	BeltIcon.draw(self, Rect2(box.position + Vector2(0, 60), Vector2(box.size.x, 18)), rank)
	_ink(Rect2(box.position + Vector2(50, 0), box.size - Vector2(50, 0)), 110.0, Ranks.title(rank), 28, COL_INK)


## Levels: score boards with the points won, clock, announcement.
func _draw_level() -> void:
	var size := get_size()
	var camp: Campaign = main.campaign
	var mode := camp.mode
	if mode == null:
		return
	if mode.veil > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.03, 0.05, mode.veil))
	for who in mode.names.size():
		var title := mode.names[who]
		if who == 0 and main.fight.auto_player:
			title += " (Computer)"
		var box := _board(who, title, str(camp.score() if who == 0 else main.fight.points[who]))
		_draw_pips(box, who, mode)
		if mode.loss.get("who", -1) == who:
			_draw_loss(box, mode.loss)
	_draw_clock("Level %d / %d" % [camp.index + 1, camp.levels.size()], mode.dial())
	if camp.state == Campaign.State.LOST:
		_announce({"title": "Level %d verloren" % (camp.index + 1), "text": _result(camp.score()), "note": "Feuer: Highscores" if camp.back_to_start() else "Feuer: noch einmal", "who": 1 if mode.names.size() == 2 else -1})
	elif camp.state == Campaign.State.DONE:
		_announce({"title": "Alle %d Level geschafft" % camp.levels.size(), "text": _result(camp.score()), "note": "Feuer: Highscores", "who": 0})
	elif not mode.banner.is_empty():
		_announce(mode.banner)


## The points that count for winning the level or the round, in the board.
func _draw_pips(box: Rect2, who: int, mode: GameMode) -> void:
	var need := ceili(maxf(float(mode.cfg.get("win_at", 0.0)), mode.tally[who]))
	var r := 17.0 if need < 4 else 11.0
	var in_row := need if need < 9 else ceili(need / 2.0)      # many points: two rows
	var top := 68.0 if in_row == need else 42.0
	for k in need:
		var dx := r * 2.0 + r * 2.6 * (in_row - 1 - k % in_row)
		var c := Vector2(box.end.x - dx if who == 0 else box.position.x + dx, box.position.y + top + (k / in_row) * 32.0)
		_pip(c, clampf(mode.tally[who] - k, 0.0, 1.0), r, COL_FIRE if mode.is_full(who) and who > 0 else COL_HOT)


func _draw_clock(title: String, dial: Dictionary) -> void:
	var clock := Rect2(get_size().x * 0.5 - 90.0, 26.0, 180.0, 104.0)
	draw_rect(clock, COL_PANEL)
	draw_rect(clock, Color(1, 1, 1, 0.10), false, 2.0)
	_text(clock.position + Vector2(0, 32), dial["title"] if dial["title"] != "" else title, 22, COL_DIM, HORIZONTAL_ALIGNMENT_CENTER, clock.size.x)
	_text(clock.position + Vector2(0, 90), dial["text"], 58, COL_FIRE if dial["hot"] else COL_TEXT, HORIZONTAL_ALIGNMENT_CENTER, clock.size.x)
	if dial.get("heart", false):
		draw_colored_polygon(Transform2D(0.0, Vector2.ONE * 25.0, 0.0, clock.position + Vector2(90, 69)) * Hearts.shape(), COL_FIRE)


## Match between two players: the boards show what has been collected since the
## first round, the strip below how far it is to the goal.
func _draw_match() -> void:
	var v: Versus = main.versus
	var mode := v.mode
	if mode == null:
		return
	if mode.veil > 0.0:
		draw_rect(Rect2(Vector2.ZERO, get_size()), Color(0.03, 0.03, 0.05, mode.veil))
	for who in mode.names.size():
		var title := "%s · %s" % [mode.names[who], Roster.figure(Settings.figures[who])["name"] if who < main.fight.humans else "Computer"]
		var shown := ""
		match v.rule["count"]:
			"points": shown = GameMode.count(v.sum_points(who))
			"score": shown = Versus.number_text(v.sum_score(who))
			"last": shown = Versus.number_text(main.fight.points[who])
		var box := _board(who, title, shown)
		_draw_pips(box, who, mode)
		_draw_goal(box, who, v)
	_draw_clock("Runde %d" % v.number, mode.dial())
	if v.state == Versus.State.DONE:
		var rounds := "nach %d Runden" % v.number if v.number > 1 else "in der ersten Runde"
		var text: String = "%s %s" % [v.standing(v.winner), rounds]
		if v.rule["count"] == "last":
			text = "%s war %s Letzter" % [mode.names[1 - v.winner], rounds]
		_announce({"title": v.texts["match"].format({"winner": mode.names[v.winner]}), "text": text,
				"note": "Feuer: Revanche · Esc: Titel", "who": v.winner}, 196.0)
	elif not mode.banner.is_empty():
		_announce(mode.banner, 196.0)


## Under a board in a match: a bar up to the goal, or his place in this round.
func _draw_goal(board: Rect2, who: int, v: Versus) -> void:
	var box := Rect2(board.position.x, board.end.y, board.size.x, 44.0)
	draw_rect(box, COL_PANEL)
	var goal: float = v.rule["goal"]
	if goal <= 0.0:
		var ahead := 0
		var level := 0
		for i in v.mode.names.size():
			if i != who:
				var c := v.mode._compare(who, i)
				ahead += int(c < 0)
				level += int(c == 0)
		var said: String = "gleichauf" if level > 0 else ["Erster", "Zweiter", "Letzter!"][ahead]
		_text(box.position + Vector2(0, 30), said, 24, COL_FIRE if ahead == 2 else (COL_HOT if ahead == 0 and level == 0 else COL_DIM),
				HORIZONTAL_ALIGNMENT_CENTER, box.size.x)
		return
	var done := clampf(v.value(who) / goal, 0.0, 1.0)
	var bar := Rect2(box.position + Vector2(18, 10), Vector2(box.size.x - 36, 24))
	draw_rect(bar, Color(0, 0, 0, 0.45))
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * done, bar.size.y)), Color(COL_HOT, 0.75))
	draw_rect(bar, Color(1, 1, 1, 0.35), false, 2.0)
	var score: bool = v.rule["count"] == "score"
	var left := "noch %s" % (Versus.number_text(int(goal - v.value(who))) if score else GameMode.count(goal - v.value(who)))
	_text(bar.position + Vector2(0, 20), left if done < 1.0 else "geschafft!", 19, COL_TEXT, HORIZONTAL_ALIGNMENT_CENTER, bar.size.x)


func _result(score: int) -> String:
	return "Punkte %d · %s" % [score, Ranks.title(Ranks.of(score))]


## Points have been taken from a fighter: his board flashes, the loss rises
## above him.
func _draw_loss(box: Rect2, loss: Dictionary) -> void:
	var t: float = loss["t"]
	var fade := clampf(1.0 - t / Endurance.LOSS_TIME, 0.0, 1.0)
	draw_rect(box, Color(COL_FIRE, 0.45 * fade * fade))
	draw_rect(box, Color(COL_FIRE, fade), false, 5.0)
	var at: Vector2 = loss["at"] + Vector2(-100, -70.0 - 50.0 * t)
	draw_string_outline(font, at, loss["text"], HORIZONTAL_ALIGNMENT_CENTER, 200, 76, 16, Color(0.10, 0.02, 0.03, 0.9 * minf(1.0, fade * 2.0)))
	draw_string(font, at, loss["text"], HORIZONTAL_ALIGNMENT_CENTER, 200, 76, Color(COL_FIRE, minf(1.0, fade * 2.0)))


## A point as a disc: empty, half or full.
func _pip(c: Vector2, value: float, r: float, color := COL_HOT) -> void:
	draw_circle(c, r, Color(0, 0, 0, 0.45))
	if value > 0.75:
		draw_circle(c, r - 3.0, color)
	elif value > 0.25:
		var pts := PackedVector2Array()
		for i in 17:
			pts.append(c + Vector2.from_angle(PI * 0.5 + PI * i / 16.0) * (r - 3.0))
		draw_colored_polygon(pts, color)
	draw_arc(c, r, 0, TAU, 32, Color(1, 1, 1, 0.45), 2.0, true)


## Paper strip with what the referee calls out, edged in the colour of the
## fighter, or of the two he has named.
func _announce(b: Dictionary, top := 158.0) -> void:
	var w := 860.0
	var box := Rect2(get_size().x * 0.5 - w * 0.5, top, w, 178.0)
	draw_rect(Rect2(box.position + Vector2(6, 8), box.size), Color(0, 0, 0, 0.35))
	draw_rect(box, COL_PAPER)
	draw_rect(box.grow(-7.0), Color(COL_INK, 0.35), false, 2.0)
	if b["who"] >= 0:
		var second: int = b["and"] if b.get("and", -1) >= 0 else b["who"]
		for side: Array in [[box.position.x, b["who"]], [box.end.x - 26.0, second]]:
			var edge := Rect2(side[0], box.position.y, 26.0, box.size.y)
			draw_rect(edge, _gi(side[1]))
			draw_rect(edge, Color(COL_INK, 0.6), false, 2.0)
	_ink(box, 66.0, b["title"], 54, COL_INK)
	_ink(box, 116.0, b["text"], 36, COL_INK)
	_ink(box, 156.0, b["note"], 25, Color(COL_INK, 0.72))


func _ink(box: Rect2, y: float, text: String, font_size: int, color: Color) -> void:
	var w := box.size.x - 72.0
	while font_size > 12 and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x > w:
		font_size -= 1
	draw_string(font, box.position + Vector2(36, y), text, HORIZONTAL_ALIGNMENT_CENTER, w, font_size, color)
