class_name Title
extends Node2D
## Title screen: a sunset at the sea, the name of the game, the menu, and the
## fighters, who come along the beach one after the other.
##
## Arrows / WASD / pad / mouse choose, fire or Enter goes on to the choice of the
## figures (select_page.gd), and then the game starts. With
## arguments for the game on the command line (see main.gd) it is skipped.

const GAME := "res://scenes/main.tscn"
const FIGHTER := preload("res://scenes/karateka.tscn")
const BACKLIGHT := preload("res://assets/title/backlight.gdshader")
const THEME := "res://assets/music/theme.ogg"
const CANVAS := Vector2(1920, 1080)
const SUBTITLE := "The Way Of International World Champ Karate"
const LOGO_Y := 78.0
const SUB_Y := 392.0
const MENU_Y := 490.0
const ROW := 62.0
const LABEL_X := 690.0         # names of the rows, their choices
const VALUE_X := 930.0
const GROUND := 1008.0
const FADE := 0.45
const COL_SUB := Color(0.70, 0.085, 0.065)
const COL_TEXT := Color(0.96, 0.93, 0.90)
const COL_DIM := Color(0.90, 0.87, 0.88)
const COL_HOT := Color(1.0, 0.84, 0.38)
const COL_EDGE := Color(0.07, 0.03, 0.08, 0.80)
const COL_PANEL := Color(0.07, 0.035, 0.09, 0.40)
## [name, choices]
const ROWS := [["Spieler", ["1", "2"]], ["Anzeige", ["Fenster", "Vollbild"]], ["Musik", ["An", "Aus"]],
		["Highscores", []], ["Spiel starten", []], ["Beenden", []]]
const SCORES := 3
const START := 4
const QUIT := 5
## Who shows what: entries of data/opponents.json ("" = the player's own figure).
## More than one technique: one after the other.
const PARADE := [["", ["high_kick"]], ["ocker", ["somersault_forward"]], ["weinrot", ["jump_kick"]], ["tuerkis", ["spin_side_kick"]],
		["", ["punch_head", "front_kick"]], ["violett", ["split_kick"]], ["gold", ["leg_sweep"]], ["blau", ["turn_high_kick"]],
		["braun", ["bow"]], ["rosa", ["jump_kick"]], ["", ["somersault_backward"]], ["schwarz", ["high_kick"]],
		["gruen", ["kneel_punch", "punch_head"]], ["kupfer", ["somersault_forward"]], ["flieder", ["spin_side_kick"]], ["sand", ["pivot_kick"]],
		["mona", ["turn_high_kick"]], ["oliv", ["front_kick"]], ["nachtblau", ["turn_punch_body"]], ["petrol", ["headbutt"]]]
## beside the menu, on the near or the far side
const SPOTS := [1470.0, 480.0, 400.0, 1510.0, 440.0, 1450.0, 1530.0, 420.0, 380.0, 1490.0]
const FIRST_AFTER := 4.0
const NEXT_AFTER := 1.6
## his canvas is a little bigger than himself
const MARGIN := 40.0

var sunset := Sunset.new()
var logo := Logo.new()
var menu := Control.new()
var page := ScorePage.new()
var select := SelectPage.new()
var music := Music.new()
var font: Font
## the row the cursor is on
var row := START
var players := Settings.players
var leaving := false
var seconds := 0.0
## who is on the beach right now (null = nobody)
var fighter: BeachFighter = null

var _veil := ColorRect.new()
var _top := ColorRect.new()    # the same over the pages
var _stage := CanvasGroup.new()
var _shown := 0                # how many have been here
var _wait := FIRST_AFTER
var _quiet := false            # the key that closed the high scores is still down
var _book: Dictionary = {}
var _panel := StyleBoxFlat.new()
var _boxes: Array = []         # [rectangle, row, choice] for the mouse


func _ready() -> void:
	Controls.register()
	Input.joy_connection_changed.connect(_on_pad)
	Settings.open()
	Highscores.open()
	var args := OS.get_cmdline_user_args()
	if not args.is_empty() and get_tree().current_scene == self:
		visible = false
		set_process(false)
		set_process_unhandled_input(false)
		get_tree().change_scene_to_file.call_deferred(GAME)
		return
	Settings.show_window(get_window())
	_book = JSON.parse_string(FileAccess.get_file_as_string(Fight.OPPONENTS_PATH))["opponents"]
	font = ThemeDB.fallback_font
	add_child(sunset)
	_stage.material = ShaderMaterial.new()
	_stage.material.shader = BACKLIGHT
	_stage.fit_margin = MARGIN
	_stage.clear_margin = MARGIN
	add_child(_stage)
	add_child(logo)
	logo.position = Vector2((CANVAS.x - logo.size.x) * 0.5, LOGO_Y)
	_panel.bg_color = COL_PANEL
	_panel.set_corner_radius_all(14)
	_panel.shadow_color = Color(COL_PANEL, 0.16)
	_panel.shadow_size = 18
	menu.size = CANVAS
	menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	menu.draw.connect(_draw_menu)
	add_child(menu)
	_veil.color = Color.BLACK
	_veil.position = Sunset.REACH.position
	_veil.size = Sunset.REACH.size
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_veil)
	create_tween().tween_property(_veil, "color:a", 0.0, FADE)
	_top.color = Color(0, 0, 0, 0)
	_top.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var layer := CanvasLayer.new()
	add_child(layer)
	layer.add_child(page)
	page.closed.connect(func() -> void: _quiet = true)
	layer.add_child(select)
	select.closed.connect(func() -> void: _quiet = true)
	select.chosen.connect(start)
	layer.add_child(_top)
	add_child(music)
	music.muted = not Settings.music
	music.change(THEME)
	get_viewport().size_changed.connect(_fit)
	_fit()


func _on_pad(_pad: int, _there: bool) -> void:
	Controls.share_pads()


## The picture is made for 16:9. In a window of another shape it stays in the
## middle, and there is a little more sky.
func _fit() -> void:
	var more := get_viewport_rect().size - CANVAS
	position = Vector2(more.x * 0.5, more.y - minf(more.y * 0.5, 50.0))


func _process(delta: float) -> void:
	seconds += delta
	_steer()
	_parade(delta)
	logo.visible = not page.visible and not select.visible
	menu.visible = logo.visible
	_stage.visible = not select.visible
	menu.queue_redraw()


# ----------------------------------------------------------------- menu ----
func _steer() -> void:
	if leaving or page.visible or select.visible:
		return
	if _quiet:
		_quiet = Input.is_action_pressed("kk_enter") or Input.is_action_pressed("kk_fire")
		return
	var v := int(Input.is_action_just_pressed("kk_down")) - int(Input.is_action_just_pressed("kk_up"))
	if v != 0:
		row = posmod(row + v, ROWS.size())
	var h := int(Input.is_action_just_pressed("kk_right")) - int(Input.is_action_just_pressed("kk_left"))
	if h != 0 and row < SCORES:
		choose(row, clampi(chosen(row) + h, 0, 1))
	if Input.is_action_just_pressed("kk_enter") or Input.is_action_just_pressed("kk_fire"):
		if row >= SCORES:
			go()
		else:
			choose(row, 1 - chosen(row))


func _unhandled_input(event: InputEvent) -> void:
	if leaving:
		return
	if event.is_action_pressed("kk_fullscreen"):
		choose(1, 1 - chosen(1))
	elif event.is_action_pressed("kk_music"):
		choose(2, 1 - chosen(2))
	if select.visible:
		select.event(event)
		return
	var mouse := event as InputEventMouse
	if mouse == null:
		return
	var at: Vector2 = make_input_local(mouse).position
	var button := event as InputEventMouseButton
	var click := button != null and button.pressed and button.button_index == MOUSE_BUTTON_LEFT
	for box: Array in _boxes:
		if not (box[0] as Rect2).has_point(at):
			continue
		row = box[1]
		if click and row >= SCORES:
			go()
		elif click and box[2] >= 0:
			choose(row, box[2])
		break


## Which of its choices a row stands on.
func chosen(r: int) -> int:
	match r:
		0: return players - 1
		1: return int(Settings.is_full(get_window()))
		2: return int(not Settings.music)
	return 0


func choose(r: int, n: int) -> void:
	match r:
		0: players = n + 1
		1: Settings.set_fullscreen(get_window(), n == 1)
		2:
			Settings.set_music(n == 0)
			if music.muted == Settings.music:
				music.toggle()


## The rows without choices.
func go() -> void:
	match row:
		SCORES: page.show_list()
		START: select.open(players)
		QUIT: leave(get_tree().quit)


func start() -> void:
	leave(func() -> void: get_tree().change_scene_to_file(GAME))


## The picture goes dark, then something else comes.
func leave(then: Callable) -> void:
	if leaving:
		return
	leaving = true
	music.change("")
	var tween := create_tween()
	tween.tween_property(_veil, "color:a", 1.0, FADE)
	tween.parallel().tween_property(_top, "color:a", 1.0, FADE)
	tween.tween_callback(then)


func _text(at: Vector2, text: String, font_size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0, edge := 10) -> void:
	menu.draw_string_outline(font, at, text, align, width, font_size, edge, Color(COL_EDGE, COL_EDGE.a * color.a))
	menu.draw_string(font, at, text, align, width, font_size, color)


func _draw_menu() -> void:
	# the subtitle comes when the last stroke of the name stands
	var shown := clampf((seconds - logo.landing()) / 0.5, 0.0, 1.0)
	menu.draw_string_outline(font, Vector2(0, SUB_Y), SUBTITLE, HORIZONTAL_ALIGNMENT_CENTER, CANVAS.x, 50, 8, Color(0.10, 0.015, 0.04, 0.80 * shown))
	menu.draw_string(font, Vector2(0, SUB_Y), SUBTITLE, HORIZONTAL_ALIGNMENT_CENTER, CANVAS.x, 50, Color(COL_SUB, shown))
	_boxes.clear()
	menu.draw_style_box(_panel, Rect2(620, MENU_Y - 62, 680, 6 * ROW + 52))
	_text(Vector2(CANVAS.x - 420.0, CANVAS.y - 22.0), "v" + str(ProjectSettings.get_setting("application/config/version")), 22, Color(COL_DIM, 0.60), HORIZONTAL_ALIGNMENT_RIGHT, 396.0, 6)
	for r in ROWS.size():
		var y := MENU_Y + r * ROW + (14.0 if r == START else (20.0 if r == QUIT else 0.0))
		var here := r == row
		if r == START:
			var box := Rect2(CANVAS.x * 0.5 - 220, y - 46, 440, 64)
			menu.draw_style_box(_button(here), box)
			_text(Vector2(box.position.x, y), ROWS[r][0], 38, COL_TEXT if here else COL_DIM, HORIZONTAL_ALIGNMENT_CENTER, box.size.x)
			_boxes.append([box, r, -1])
			continue
		if here:
			var beat := 4.0 * sin(seconds * 6.0)
			menu.draw_colored_polygon(PackedVector2Array([Vector2(LABEL_X - 48 + beat, y - 25), Vector2(LABEL_X - 48 + beat, y + 1), Vector2(LABEL_X - 20 + beat, y - 12)]), COL_HOT)
		_text(Vector2(LABEL_X, y), ROWS[r][0], 36, COL_TEXT if here else COL_DIM)
		var x := VALUE_X
		var names: Array = ROWS[r][1]
		for n in names.size():
			var on := chosen(r) == n
			var wide := font.get_string_size(names[n], HORIZONTAL_ALIGNMENT_LEFT, -1, 36).x
			_text(Vector2(x, y), names[n], 36, COL_HOT if on else COL_DIM)
			if on:
				menu.draw_line(Vector2(x, y + 11), Vector2(x + wide, y + 11), COL_HOT, 3.0, true)
			_boxes.append([Rect2(x - 14, y - 44, wide + 28, 60), r, n])
			x += wide + 54
		_boxes.append([Rect2(LABEL_X - 50, y - 44, 620, 60), r, -1])


func _button(here: bool) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.62, 0.06, 0.05, 0.90) if here else Color(0.16, 0.07, 0.11, 0.62)
	box.border_color = COL_HOT if here else Color(COL_DIM, 0.45)
	box.set_border_width_all(3 if here else 2)
	box.set_corner_radius_all(6)
	box.anti_aliasing = true
	return box


# ------------------------------------------------------------- fighters ----
func _parade(delta: float) -> void:
	if fighter == null and not leaving:
		_wait -= delta
		if _wait <= 0.0:
			_enter()
	var m := _stage.material as ShaderMaterial
	var dusk := sunset.dusk()
	m.set_shader_parameter("shade", Vector3(0.74, 0.63, 0.62).lerp(Vector3(0.56, 0.42, 0.46), dusk))
	m.set_shader_parameter("edge", Vector3(1.0, 0.74, 0.36).lerp(Vector3(1.0, 0.44, 0.14), dusk))
	if fighter != null:
		fighter.sun = to_global(sunset.sun())
		m.set_shader_parameter("towards", sunset.sun() - (fighter.position - Vector2(0, 200)))


func _enter() -> void:
	var who: Array = PARADE[_shown % PARADE.size()]
	var side := 1 if _shown % 2 == 0 else -1
	var body: Node2D = FIGHTER.instantiate()
	body.set_script(BeachFighter)
	fighter = body
	fighter.drawn = true
	fighter.facing = side
	fighter.show_moves = (who[1] as Array).duplicate()
	fighter.spot = SPOTS[_shown % SPOTS.size()]
	var out := position.x + 170.0
	fighter.left_end = -out
	fighter.right_end = CANVAS.x + out
	fighter.position = Vector2(fighter.left_end + 5.0 if side > 0 else fighter.right_end - 5.0, GROUND)
	if _book.has(who[0]):
		fighter.look = _book[who[0]]["look"]
		fighter.gi = HeadLook.color(_book[who[0]]["gi"])
	elif who[0] != "":
		Roster.dress(fighter, who[0])
	fighter.gone.connect(_leave)
	_stage.add_child(fighter)
	_shown += 1


func _leave() -> void:
	fighter.queue_free()
	fighter = null
	_wait = NEXT_AFTER
