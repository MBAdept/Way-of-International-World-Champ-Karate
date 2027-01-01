class_name ScorePage
extends Control
## The high scores. After a run that is good enough the player writes his name
## straight into his row: with the stick and fire on the field of letters, or on
## the keyboard. Also opened from the title screen, then only to look at.

## the name is written: place on the list, 0 = first
signal entered(place: int)
## the cursor has moved (false) or something has been taken (true)
signal touched(taken: bool)
## opened from the title screen: fire or Esc
signal closed

const COL_PAPER := Color(0.93, 0.88, 0.77, 0.98)
const COL_INK := Color(0.13, 0.10, 0.10)
const COL_RED := Color(0.66, 0.09, 0.07)
const COL_MINE := Color(0.96, 0.74, 0.26, 0.55)
const WIDTH := 1160.0
const HIGH := 810.0
const HIGH_WRITING := 960.0
const LIST_Y := 190.0          # baseline of the first row
const ROW := 51.0
const FIELD_Y := 682.0         # top of the field of letters
const TILE := Vector2(74, 50)
## letters, and the last line: [text, columns, what it does]
const LINES := ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "ÄÖÜ0123456789"]
const LAST := [[".", 1, "."], ["-", 1, "-"], ["!", 1, "!"], ["Leer", 2, " "], ["Löschen", 4, "rub"], ["Fertig", 4, "done"]]
const DONE := Vector2i(5, 3)   # where "Fertig" is: index in its line, line
## the stick held: seconds until the cursor runs on, and between two steps
const HOLD := 0.38
const RUN := 0.10
## fire that is still pressed or hit too often does not count that long
const CALM := 0.6

var font: Font
var writing := false
var word := ""
## the run that has just ended: {score, level, all, counts}; empty = only looking
var run: Dictionary = {}
## its place on the list, -1 = not on it
var place := -1
## index in its line, line
var cursor := Vector2i.ZERO

var _t := 0.0
var _offered := false          # the word is the one from last time, untouched
var _calm := 0.0
var _armed := false            # stick and fire have been let go once
var _dir := Vector2i.ZERO
var _next := 0.0
var _column := 0.0             # the cursor keeps its column over wide tiles


func _ready() -> void:
	Controls.register()
	font = get_theme_default_font()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	hide()


## After a run. counts = the player has fought it himself.
func show_run(score: int, level: int, all: bool, counts: bool) -> void:
	run = {"score": score, "level": level, "all": all, "counts": counts}
	place = Highscores.place(score) if counts else -1
	writing = place >= 0
	word = Highscores.last_name if writing else ""
	_offered = word != ""
	cursor = DONE if _offered else Vector2i.ZERO
	_column = _middle(cursor)
	_open()


## Only to look at.
func show_list() -> void:
	run = {}
	place = -1
	writing = false
	_open()


func close() -> void:
	writing = false
	hide()


func _open() -> void:
	_t = 0.0
	_calm = CALM
	_armed = false
	_dir = Vector2i.ZERO
	show()
	queue_redraw()


# --------------------------------------------------------------- writing ----
func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	_calm -= delta
	queue_redraw()
	if not writing:
		return
	var dir := Vector2i(
			int(Input.is_action_pressed("kk_cursor_right")) - int(Input.is_action_pressed("kk_cursor_left")),
			int(Input.is_action_pressed("kk_cursor_down")) - int(Input.is_action_pressed("kk_cursor_up")))
	if not _armed:
		_armed = _calm <= 0.0 and dir == Vector2i.ZERO and not Input.is_action_pressed("kk_take")
		return
	if dir != _dir:
		_dir = dir
		_next = HOLD
		move(dir)
	elif dir != Vector2i.ZERO:
		_next -= delta
		if _next <= 0.0:
			_next += RUN
			move(dir)
	if Input.is_action_just_pressed("kk_take"):
		take()


## While the name is being written every key belongs to this page: letters are
## letters here, not the M for the music.
func _input(event: InputEvent) -> void:
	if not visible:
		return
	if not writing:
		var go := event.is_action_pressed("kk_fire") or event.is_action_pressed("kk_enter")
		if run.is_empty():
			var button := event as InputEventMouseButton
			if go or event.is_action_pressed("kk_title") or (button != null and button.pressed):
				get_viewport().set_input_as_handled()
				if _t > 0.2:
					close()
					closed.emit()
		elif go and _calm > 0.0:
			get_viewport().set_input_as_handled()
		return
	if event.is_action("kk_fullscreen"):
		return
	get_viewport().set_input_as_handled()
	var mouse := event as InputEventMouse
	if mouse != null:
		_point(mouse)
		return
	if event.is_action_pressed("kk_enter") or event.is_action_pressed("kk_title"):
		if _calm <= 0.0:
			finish()
		return
	if event.is_action_pressed("kk_rub", true):
		rub()
		return
	var key := event as InputEventKey
	if key != null and key.pressed and key.unicode > 32:
		write(char(key.unicode).to_upper())


func _point(mouse: InputEventMouse) -> void:
	var at: Vector2 = (make_input_local(mouse) as InputEventMouse).position
	var button := mouse as InputEventMouseButton
	for tile: Array in _tiles_for(size):
		if (tile[0] as Rect2).has_point(at):
			if cursor != tile[1]:
				cursor = tile[1]
				_column = _middle(cursor)
			if button != null and button.pressed and button.button_index == MOUSE_BUTTON_LEFT:
				take()
			return


func move(dir: Vector2i) -> void:
	if dir == Vector2i.ZERO:
		return
	if dir.y != 0:
		cursor.y = posmod(cursor.y + dir.y, LINES.size() + 1)
		cursor.x = _at_column(cursor.y, _column)
	if dir.x != 0:
		cursor.x = posmod(cursor.x + dir.x, _count(cursor.y))
		_column = _middle(cursor)
	touched.emit(false)


## Fire on the field of letters.
func take() -> void:
	if cursor.y < LINES.size():
		write(LINES[cursor.y][cursor.x])
		return
	var what: String = LAST[cursor.x][2]
	match what:
		"rub": rub()
		"done": finish()
		_: write(what)


func write(letter: String) -> void:
	if letter != " " and letter not in "".join(LINES) + ".-!":
		return
	if _offered:          # a new name replaces the one from last time
		word = ""
	_offered = false
	if word.length() < Highscores.LETTERS and not (letter == " " and word == ""):
		word += letter
		touched.emit(true)
	if word.length() == Highscores.LETTERS:
		cursor = DONE
		_column = _middle(cursor)


func rub() -> void:
	_offered = false
	if word != "":
		word = word.left(-1)
		touched.emit(true)


func finish() -> void:
	if not writing:
		return
	writing = false
	_calm = CALM
	place = Highscores.enter(word, run["score"], run["level"], run["all"])
	entered.emit(place)


static func _count(line: int) -> int:
	return LINES[line].length() if line < LINES.size() else LAST.size()


## First column and width of a tile.
static func _span(c: Vector2i) -> Vector2i:
	if c.y < LINES.size():
		return Vector2i(c.x, 1)
	var x := 0
	for i in c.x:
		x += LAST[i][1]
	return Vector2i(x, LAST[c.x][1])


static func _middle(c: Vector2i) -> float:
	var s := _span(c)
	return s.x + s.y * 0.5


static func _at_column(line: int, column: float) -> int:
	for i in _count(line):
		var s := _span(Vector2i(i, line))
		if column < s.x + s.y:
			return i
	return _count(line) - 1


# --------------------------------------------------------------- drawing ----
func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.03, 0.05, 0.6))
	var high := HIGH_WRITING if writing else HIGH
	var box := Rect2((size.x - WIDTH) * 0.5, (size.y - high) * 0.5, WIDTH, high)
	draw_rect(Rect2(box.position + Vector2(6, 8), box.size), Color(0, 0, 0, 0.35))
	draw_rect(box, COL_PAPER)
	draw_rect(box.grow(-7.0), Color(COL_INK, 0.35), false, 2.0)
	_line(box, 76.0, "Highscores", 58, COL_INK)
	_line(box, 118.0, _headline(), 27, COL_RED if place >= 0 else Color(COL_INK, 0.72))
	var list := Highscores.preview(word, run["score"], run["level"], run["all"]) if writing else Highscores.list()
	for i in Highscores.PLACES:
		_draw_row(box, i, list[i] if i < list.size() else {})
	if writing:
		_draw_field()
		_line(box, 932.0, "Joystick und Feuer oder Tastatur   ·   Enter: fertig", 23, Color(COL_INK, 0.72))
		return
	var y := LIST_Y + 10 * ROW + 20.0
	if run.is_empty():
		_line(box, y + 40.0, "Feuer: zurück", 25, Color(COL_INK, 0.72))
		return
	var rank := Ranks.title(Ranks.of(run["score"]))
	_line(box, y, "Deine Punkte: %d   ·   %s" % [run["score"], rank], 33, COL_INK)
	_line(box, y + 46.0, "Feuer: neues Spiel ab Level 1   ·   Esc: Titelscreen", 25, Color(COL_INK, 0.72))


func _headline() -> String:
	if run.is_empty():
		return "Die zehn besten Kämpfer"
	if not run["counts"]:
		return "Hier hat der Computer mitgekämpft, das zählt nicht"
	if place == 0:
		return "Platz 1! Niemand war je besser" + (". Trag dich ein" if writing else "")
	if place > 0:
		return "Platz %d!%s" % [place + 1, " Trag dich ein" if writing else " Gut gekämpft"]
	return "Für Platz %d braucht es mehr als %d Punkte" % [Highscores.PLACES, Highscores.list()[-1]["score"]]


func _draw_row(box: Rect2, i: int, e: Dictionary) -> void:
	var y := box.position.y + LIST_Y + i * ROW
	var x := box.position.x
	var mine := i == place
	if mine:
		var glow := 0.75 + 0.25 * sin(_t * 5.0) if writing else 1.0
		draw_rect(Rect2(x + 40, y - 37, WIDTH - 80, ROW - 3), Color(COL_MINE, COL_MINE.a * glow))
	elif i % 2 == 1:
		draw_rect(Rect2(x + 40, y - 37, WIDTH - 80, ROW - 3), Color(COL_INK, 0.05))
	_cell(x + 56, y, 62, "%d." % (i + 1), HORIZONTAL_ALIGNMENT_RIGHT, Color(COL_INK, 0.7))
	if e.is_empty():
		_cell(x + 240, y, 300, "–", HORIZONTAL_ALIGNMENT_LEFT, Color(COL_INK, 0.45))
		return
	var ink := COL_INK if e["own"] else Color(COL_INK, 0.72)
	var rank := Ranks.of(e["score"])
	BeltIcon.draw(self, Rect2(x + 142, y - 24, 72, 11), rank)
	_cell(x + 240, y, 300, e["name"], HORIZONTAL_ALIGNMENT_LEFT, ink)
	if mine and writing:
		var end := x + 240 + font.get_string_size(word, HORIZONTAL_ALIGNMENT_LEFT, -1, 34).x
		if _offered:
			draw_rect(Rect2(x + 236, y - 32, end - x - 232, 42), Color(COL_RED, 0.18))
		elif word.length() < Highscores.LETTERS and fmod(_t, 0.8) < 0.5:
			draw_rect(Rect2(end + 3, y - 2, 20, 4), COL_RED)
	_cell(x + 520, y, 150, Ranks.grade(rank), HORIZONTAL_ALIGNMENT_LEFT, ink, 28)
	_cell(x + 690, y, 180, "alle Level" if e["all"] else "Level %d" % e["level"], HORIZONTAL_ALIGNMENT_LEFT, ink, 28)
	_cell(x + 880, y, 220, str(e["score"]), HORIZONTAL_ALIGNMENT_RIGHT, ink)


func _draw_field() -> void:
	for t: Array in _tiles_for(size):
		var tile: Rect2 = t[0]
		var c: Vector2i = t[1]
		var here := c == cursor
		var text: String = LINES[c.y][c.x] if c.y < LINES.size() else LAST[c.x][0]
		draw_rect(tile, COL_RED if here else Color(COL_INK, 0.08))
		draw_rect(tile, Color(COL_INK, 0.8 if here else 0.25), false, 3.0 if here else 1.5)
		draw_string(font, tile.position + Vector2(0, 36), text, HORIZONTAL_ALIGNMENT_CENTER, tile.size.x, 30 if text.length() == 1 else 26, Color(1, 0.96, 0.88) if here else COL_INK)


## The field of letters in a window of this size: [rectangle, cursor]
static func _tiles_for(window: Vector2) -> Array:
	var out := []
	var corner := Vector2((window.x - 13 * TILE.x) * 0.5, (window.y - HIGH_WRITING) * 0.5 + FIELD_Y)
	for line in LINES.size() + 1:
		for i in _count(line):
			var s := _span(Vector2i(i, line))
			out.append([Rect2(corner + Vector2(s.x * TILE.x, line * (TILE.y + 4.0)), Vector2(s.y * TILE.x - 4.0, TILE.y)), Vector2i(i, line)])
	return out


func _cell(x: float, y: float, w: float, text: String, align: HorizontalAlignment, color: Color, font_size := 34) -> void:
	draw_string(font, Vector2(x, y), text, align, w, font_size, color)


func _line(box: Rect2, y: float, text: String, font_size: int, color: Color) -> void:
	draw_string(font, box.position + Vector2(0, y), text, HORIZONTAL_ALIGNMENT_CENTER, box.size.x, font_size, color)
