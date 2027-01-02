class_name SelectPage
extends Control
## Before the game: with two players the match to play, then the figures. The
## players choose at the same time, each with his own controls and on the same
## field; the game begins when everybody is ready.

## everything has been chosen (and written into Settings)
signal chosen
## back to the menu
signal closed

enum Step { CONTEST, FIGURES }

const FIGHTER := preload("res://scenes/karateka.tscn")
const COL_TEXT := Color(0.96, 0.93, 0.90)
const COL_DIM := Color(0.90, 0.87, 0.88, 0.72)
const COL_HOT := Color(1.0, 0.84, 0.38)
const COL_BACK := Color(0.05, 0.025, 0.07, 0.80)
const COL_TILE := Color(0.20, 0.13, 0.20, 0.92)
## frames and names of the two players
const COL_SIDE := [Color(0.97, 0.97, 1.0), Color(0.94, 0.20, 0.17)]
const COLS := 7                 # the last row may be shorter, then it is in the middle
const TILE := Vector2(128, 154)
const GAP := 10.0
const GRID_Y := 236.0
const CARD := Vector2(1060, 132)
const CARD_Y := 250.0
const BODY_Y := 850.0          # ground under the two figures
const BODY_SCALE := 1.55
## what a figure does when he is taken
const GREETING := &"bow"
## seconds until the game begins when all are ready
const READY := 1.3

var font: Font
var players := 1
var step := Step.FIGURES
## the match under the cursor
var contest := 0
## per player: place in the list, and is he done?
var at: Array[int] = [0, 0]
var ready_now: Array[bool] = [false, false]

var _t := 0.0
var _begin := -1.0             # seconds until it starts, -1 = not yet
var _quiet := true             # the key that opened the page is still down
var _bodies: Array[Karateka] = []
var _sounds: Dictionary = {}   # data/sounds.json
var _files: Dictionary = {}    # data/sound_files.json
var _boxes: Array = []         # [rectangle, number] for the mouse


func _ready() -> void:
	font = get_theme_default_font()
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sounds = JSON.parse_string(FileAccess.get_file_as_string(Sounds.RULES))
	_files = JSON.parse_string(FileAccess.get_file_as_string(Sounds.FILES))
	hide()


func open(count: int) -> void:
	players = count
	step = Step.CONTEST if players == 2 else Step.FIGURES
	contest = Versus.kinds().find(Versus.kind(Settings.contest))
	for i in 2:
		at[i] = Roster.index(Settings.figures[i])
		ready_now[i] = false
	_t = 0.0
	_begin = -1.0
	_quiet = true
	show()
	if step == Step.FIGURES:
		_bring_in()


func close() -> void:
	_send_off()
	hide()


## The figures at the side, in the colours they will fight in.
func _bring_in() -> void:
	_send_off()
	for i in players:
		var f: Karateka = FIGHTER.instantiate()
		f.drawn = true
		f.facing = 1 if i == 0 else -1
		f.scale = Vector2.ONE * BODY_SCALE
		add_child(f)
		f.shadow.hide()            # it would lie on the names
		_bodies.append(f)
	_dress()


func _ids() -> Array:
	return at.map(func(n: int) -> String: return Roster.all()[n]["id"])


## White and red, or the colour of the gi where a figure brings its own.
func _side_color(who: int) -> Color:
	var ids := _ids()
	var gi: Color = Versus.sides(ids)[who]["gi"]
	return gi if gi.a > 0.0 and gi == Roster.gi(ids[who]) else COL_SIDE[who]


## Head and gi of what is under the cursors. Two players never wear the same
## colour, so a choice can change both.
func _dress() -> void:
	var ids := _ids()
	for i in _bodies.size():
		Roster.dress(_bodies[i], ids[i])
	if _bodies.size() == 2:
		var gi: Color = Versus.sides(ids)[1]["gi"]
		_bodies[1].white_belt = gi == _bodies[1].gi
		_bodies[1].gi = gi


func _send_off() -> void:
	for f in _bodies:
		f.queue_free()
	_bodies.clear()


# ---------------------------------------------------------------- input ----
func _prefix(who: int) -> String:
	return "kk" if players == 1 else "p%d" % (who + 1)


func _hit(who: int, what: String) -> bool:
	return Input.is_action_just_pressed("%s_%s" % [_prefix(who), what])


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	for i in _bodies.size():
		_bodies[i].position = Vector2(_body_x(i), BODY_Y)
	queue_redraw()
	if _quiet:
		_quiet = ["kk_fire", "kk_enter", "p1_fire", "p2_fire"].any(func(a: String) -> bool: return Input.is_action_pressed(a))
		return
	if _begin >= 0.0:
		_begin -= delta
		if _begin < 0.0:
			_start()
		return
	if step == Step.CONTEST:
		_steer_contest()
	else:
		for i in players:
			_steer_figure(i)


func _steer_contest() -> void:
	var v := 0
	var go := Input.is_action_just_pressed("kk_enter") or Input.is_action_just_pressed("kk_fire")
	for i in 2:
		v += int(_hit(i, "down")) - int(_hit(i, "up"))
		go = go or _hit(i, "fire")
	if v != 0:
		contest = posmod(contest + v, Versus.kinds().size())
		_tick(false)
	if go:
		take_contest()


func take_contest() -> void:
	Settings.contest = Versus.kinds()[contest]["id"]
	_tick(true)
	step = Step.FIGURES
	_quiet = true
	_bring_in()


func _steer_figure(who: int) -> void:
	if ready_now[who]:
		if _hit(who, "acro"):      # changed his mind
			ready_now[who] = false
			_tick(false)
		return
	var h := int(_hit(who, "right")) - int(_hit(who, "left"))
	var v := int(_hit(who, "down")) - int(_hit(who, "up"))
	if h != 0 or v != 0:
		move_to(who, beside(at[who], h, v))
	if _hit(who, "fire") or (players == 1 and Input.is_action_just_pressed("kk_enter")):
		take(who)


## Tiles in a row.
static func _row(y: int) -> int:
	return mini(COLS, Roster.all().size() - y * COLS)


## How far a row is moved in to stand in the middle, in tiles.
static func _indent(y: int) -> float:
	return (COLS - _row(y)) / 2.0


## The tile next to this one; at the edge it goes on at the other side.
static func beside(n: int, h: int, v: int) -> int:
	var rows := ceili(Roster.all().size() / float(COLS))
	var y := n / COLS
	var x := posmod(n % COLS + h, _row(y))
	if v != 0:
		var to := posmod(y + v, rows)
		x = clampi(roundi(x + _indent(y) - _indent(to)), 0, _row(to) - 1)
		y = to
	return y * COLS + x


func move_to(who: int, n: int) -> void:
	if n == at[who]:
		return
	at[who] = n
	_dress()
	_tick(false)


func take(who: int) -> void:
	ready_now[who] = true
	_bodies[who].play_move(GREETING)
	var voice: Dictionary = _sounds["voices"][Roster.voice(Roster.all()[at[who]]["id"])]
	_play(voice["short"], float(_sounds["volume"]["voice"]), voice["pitch"])
	if range(players).all(func(i: int) -> bool: return ready_now[i]):
		_begin = READY


func _tick(taken: bool) -> void:
	_play("tick", float(_sounds["volume"]["tick"]) - (0.0 if taken else 8.0), 1.0)


## One sound of the group; in tests nothing is really played.
func _play(group: String, volume: float, pitch: float) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var p := AudioStreamPlayer.new()
	p.stream = load(Sounds.DIR + str(_files[group].pick_random()[0]))
	p.bus = Sounds.BUS
	p.volume_db = volume
	p.pitch_scale = pitch
	p.finished.connect(p.queue_free)
	add_child(p)
	p.play()


func _start() -> void:
	for i in players:
		Settings.figures[i] = Roster.all()[at[i]]["id"]
	Settings.players = players
	Settings.save()
	chosen.emit()


func back() -> void:
	_tick(false)
	_begin = -1.0
	if step == Step.FIGURES and players == 2:
		ready_now = [false, false]
		_send_off()
		step = Step.CONTEST
	else:
		close()
		closed.emit()


## The title screen passes on what it gets while this page is open.
func event(e: InputEvent) -> void:
	if e.is_action_pressed("kk_title"):
		back()
		return
	var mouse := e as InputEventMouse
	if mouse == null or _begin >= 0.0:
		return
	var p: Vector2 = make_input_local(mouse).position
	var button := e as InputEventMouseButton
	var click := button != null and button.pressed and button.button_index == MOUSE_BUTTON_LEFT
	if not click and not e is InputEventMouseMotion:
		return
	# the mouse plays for the first one who is not ready
	var who := 0 if not ready_now[0] else 1
	for box: Array in _boxes:
		if not (box[0] as Rect2).has_point(p):
			continue
		if step == Step.CONTEST:
			contest = box[1]
			if click:
				take_contest()
		elif who < players:
			move_to(who, box[1])
			if click:
				take(who)
		break


# -------------------------------------------------------------- picture ----
func _text(pos: Vector2, text: String, font_size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string_outline(font, pos, text, align, width, font_size, 8, Color(0.05, 0.02, 0.06, 0.8 * color.a))
	draw_string(font, pos, text, align, width, font_size, color)


func _middle(y: float, text: String, font_size: int, color: Color) -> void:
	_text(Vector2(0, y), text, font_size, color, HORIZONTAL_ALIGNMENT_CENTER, size.x)


## One player: he stands on the left and the field is beside him. Two: the field is
## between them.
func _body_x(who: int) -> float:
	if players == 1:
		return size.x * 0.5 - 590.0
	return size.x * 0.5 + (-690.0 if who == 0 else 690.0)


func _grid_x() -> float:
	var wide := COLS * TILE.x + (COLS - 1) * GAP
	return size.x * 0.5 - wide * 0.5 + (210.0 if players == 1 else 0.0)


func _tile_box(n: int) -> Rect2:
	var y := n / COLS
	return Rect2(Vector2(_grid_x() + (n % COLS + _indent(y)) * (TILE.x + GAP), GRID_Y + y * (TILE.y + GAP)), TILE)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), COL_BACK)
	_boxes.clear()
	if step == Step.CONTEST:
		_draw_contests()
	else:
		_draw_figures()


func _draw_contests() -> void:
	_middle(150.0, "Welches Spiel?", 64, COL_TEXT)
	var kinds := Versus.kinds()
	for i in kinds.size():
		var here := i == contest
		var box := Rect2(Vector2((size.x - CARD.x) * 0.5, CARD_Y + i * (CARD.y + 18.0)), CARD)
		_tile(box, COL_HOT if here else Color(COL_DIM, 0.25), 4 if here else 2, Color(0.50, 0.06, 0.06, 0.92) if here else COL_TILE)
		_text(box.position + Vector2(36, 62), kinds[i]["name"], 46, COL_HOT if here else COL_TEXT)
		_text(box.position + Vector2(36, 62), kinds[i]["who"], 28, COL_TEXT if here else COL_DIM, HORIZONTAL_ALIGNMENT_RIGHT, CARD.x - 72)
		_text(box.position + Vector2(36, 106), kinds[i]["text"], 28, COL_TEXT if here else COL_DIM)
		_boxes.append([box, i])
	_middle(880.0, "Gekämpft wird in Runden, jede an einem anderen Ort. Ohne Gürtel, ohne Highscores.", 26, COL_DIM)
	_middle(size.y - 40.0, "Hoch / runter: wählen   Feuer: weiter   Esc: zurück", 24, COL_DIM)


func _draw_figures() -> void:
	var all := Roster.all()
	if players == 1:
		_text(Vector2(_grid_x(), 150.0), "Wer kämpft für dich?", 64, COL_TEXT)
	else:
		_middle(110.0, "Wer kämpft?", 64, COL_TEXT)
		_middle(172.0, "%s · %s" % [Versus.kinds()[contest]["who"], Versus.kinds()[contest]["name"]], 32, COL_HOT)
	for n in all.size():
		var box := _tile_box(n)
		_boxes.append([box, n])
		_tile(box, Color(COL_DIM, 0.22), 2, COL_TILE)
		var head := Roster.portrait(all[n]["id"])
		var high := minf(112.0 / head.get_height(), 1.0)
		var wide := head.get_size() * high
		draw_texture_rect(head, Rect2(box.position + Vector2((TILE.x - wide.x) * 0.5, 120.0 - wide.y), wide), false)
		_text(Vector2(box.position.x, box.end.y - 9.0), all[n]["name"], 21, COL_TEXT, HORIZONTAL_ALIGNMENT_CENTER, TILE.x)
	# the frames over everything; two on the same tile: one inside the other
	for i in players:
		var box := _tile_box(at[i])
		var beat := 0.0 if ready_now[i] else 1.5 + 1.5 * sin(_t * 6.0 + PI * i)
		box = box.grow(3.0 + beat - (8.0 if i == 1 and at[0] == at[1] else 0.0))
		_tile(box, _side_color(i) if players == 2 else COL_HOT, 6, Color(0, 0, 0, 0))
	for i in players:
		_draw_side(i, all[at[i]])
	var hint := "Richtung: wählen   Feuer: nehmen   Esc: zurück" if players == 1 else "Jeder wählt für sich, mit Feuer ist er bereit, mit Akrobatik wählt er noch einmal   Esc: zurück"
	_middle(size.y - 40.0, hint, 24, COL_DIM)


## Name and country under the figure, with two players also their keys.
func _draw_side(who: int, figure: Dictionary) -> void:
	var x := _body_x(who) - 240.0
	var col: Color = _side_color(who) if players == 2 else COL_TEXT
	_ellipse(Vector2(_body_x(who), BODY_Y), Vector2(170, 20), Color(0, 0, 0, 0.45))
	_text(Vector2(x, BODY_Y + 72.0), figure["name"], 46, COL_HOT if ready_now[who] else col, HORIZONTAL_ALIGNMENT_CENTER, 480)
	_text(Vector2(x, BODY_Y + 108.0), figure["from"] if not ready_now[who] else "bereit!", 26, COL_HOT if ready_now[who] else COL_DIM, HORIZONTAL_ALIGNMENT_CENTER, 480)
	if players == 1:
		var left := _grid_x()
		_text(Vector2(left, 800.0), "Alle kämpfen gleich stark: dieselben Techniken, dieselbe Reichweite.", 26, COL_DIM)
		_text(Vector2(left, 838.0), "Der Gi bleibt %s, die Farbe des Gürtels verdienst du dir." % figure.get("shade", "weiß"), 26, COL_DIM)
		return
	_text(Vector2(x, 176.0), "Spieler %d · %s" % [who + 1, Versus.sides(_ids())[who]["name"]], 34, col, HORIZONTAL_ALIGNMENT_CENTER, 480)
	# the keys, under the field
	var keys: Array = Controls.HALF_NAMES[who]
	var left := size.x * 0.5 + (-450.0 if who == 0 else 20.0)
	_text(Vector2(left, 788.0), "Spieler %d" % (who + 1) + ("  (oder Pad %d: A und B)" % (who + 1) if Controls.has_pad(who) else ""), 25, col)
	for k in 3:
		_text(Vector2(left, 826.0 + k * 34.0), ["Richtung", "Feuer", "Akrobatik"][k], 23, COL_DIM)
		_text(Vector2(left + 120.0, 826.0 + k * 34.0), keys[k], 23, COL_TEXT)


func _tile(box: Rect2, edge: Color, width: int, fill: Color) -> void:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.draw_center = fill.a > 0.0
	s.border_color = edge
	s.set_border_width_all(width)
	s.set_corner_radius_all(8)
	s.anti_aliasing = true
	draw_style_box(s, box)


func _ellipse(c: Vector2, r: Vector2, color: Color) -> void:
	var pts := PackedVector2Array()
	for i in 32:
		pts.append(c + Vector2.from_angle(TAU * i / 32.0) * r)
	draw_colored_polygon(pts, color)
