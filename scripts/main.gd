extends Node2D
## Proof of concept stage: one karateka, joystick style input (8 directions +
## fire) mapped through data/moves.json, two switchable movesets.
##
## Keys:  arrows / WASD = direction, Space / Ctrl / J = fire
##        (a punch or kick stays in its hit pose while the input is held)
##        Tab = switch moveset, G = drawn / Blender look, T = slow motion,
##        H = hit points, 1-5 = the fighter is hit, P = demo, F11 = fullscreen
## Command line (after "--"):  --demo   --drawn   --shots=<directory>

const MOVES_PATH := "res://data/moves.json"
## a direction has to be held this long before a move *without* fire starts,
## so that diagonals and direction + fire can be entered cleanly
const INPUT_SETTLE := 0.07
## how long the demo keeps a punch or kick in its hit pose
const DEMO_HOLD := 0.4
const HOME_X := 1280.0

@onready var fighter: Karateka = $Karateka
@onready var hud: Control = $HudLayer/Hud
@onready var markers: Node2D = $Markers

var moves: Dictionary = {}
var set_id := "a"
var table: Dictionary = {}
var show_points := false
var demo := false

var _last_key := ""
var _stable := 0.0
var _demo_list: Array = []
var _demo_wait := 0.0
var _demo_round := 0
var _demo_hold := 0.0
var _popup_done := false
var _current: Dictionary = {}


func _ready() -> void:
	_register_inputs()
	moves = JSON.parse_string(FileAccess.get_file_as_string(MOVES_PATH))
	_select_set("a")
	fighter.move_started.connect(_on_move_started)
	fighter.move_finished.connect(_on_move_finished)
	markers.draw.connect(_draw_markers)
	var args := OS.get_cmdline_user_args()
	fighter.drawn = args.has("--drawn")
	for arg in args:
		if arg == "--demo":
			demo = true
		elif arg.begins_with("--shots="):
			_run_shots(arg.trim_prefix("--shots="))
	hud.setup(self)


# ---------------------------------------------------------------- input ----
func _register_inputs() -> void:
	var keys := {
		"kk_left": [KEY_LEFT, KEY_A], "kk_right": [KEY_RIGHT, KEY_D],
		"kk_up": [KEY_UP, KEY_W], "kk_down": [KEY_DOWN, KEY_S],
		"kk_fire": [KEY_SPACE, KEY_CTRL, KEY_J, KEY_X],
		"kk_set": [KEY_TAB], "kk_look": [KEY_G], "kk_slow": [KEY_T], "kk_points": [KEY_H], "kk_demo": [KEY_P],
		"kk_fullscreen": [KEY_F11],
	}
	for action: String in keys:
		if not InputMap.has_action(action):
			InputMap.add_action(action, 0.4)
		for code: Key in keys[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = code
			InputMap.action_add_event(action, ev)
	var pad := {
		"kk_left": JOY_BUTTON_DPAD_LEFT, "kk_right": JOY_BUTTON_DPAD_RIGHT,
		"kk_up": JOY_BUTTON_DPAD_UP, "kk_down": JOY_BUTTON_DPAD_DOWN,
		"kk_fire": JOY_BUTTON_A, "kk_set": JOY_BUTTON_Y, "kk_look": JOY_BUTTON_X,
	}
	for action: String in pad:
		var ev := InputEventJoypadButton.new()
		ev.button_index = pad[action]
		InputMap.action_add_event(action, ev)
	for spec in [["kk_left", JOY_AXIS_LEFT_X, -1.0], ["kk_right", JOY_AXIS_LEFT_X, 1.0],
			["kk_up", JOY_AXIS_LEFT_Y, -1.0], ["kk_down", JOY_AXIS_LEFT_Y, 1.0]]:
		var ev := InputEventJoypadMotion.new()
		ev.axis = spec[1]
		ev.axis_value = spec[2]
		InputMap.action_add_event(spec[0], ev)


func stick() -> Vector2i:
	return Vector2i(
		int(Input.is_action_pressed("kk_right")) - int(Input.is_action_pressed("kk_left")),
		int(Input.is_action_pressed("kk_down")) - int(Input.is_action_pressed("kk_up")))


func fire_pressed() -> bool:
	return Input.is_action_pressed("kk_fire")


## Stick + fire -> key of data/moves.json, relative to the fighter's facing.
func input_key() -> String:
	var s := stick()
	var fwd := s.x * fighter.facing
	var dir := ""
	if s.y < 0:
		dir = "up"
	elif s.y > 0:
		dir = "down"
	if fwd != 0:
		dir = ("" if dir == "" else dir + "_") + ("forward" if fwd > 0 else "back")
	if fire_pressed():
		return "fire" if dir == "" else dir + "+fire"
	return dir


func _unhandled_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key != null and key.pressed and not key.echo:
		var n := int(key.physical_keycode) - KEY_1
		if n >= 0 and n < (moves["reactions"] as Array).size():
			_hit(moves["reactions"][n])
	if event.is_action_pressed("kk_set"):
		_select_set("b" if set_id == "a" else "a")
	elif event.is_action_pressed("kk_look"):
		fighter.drawn = not fighter.drawn
	elif event.is_action_pressed("kk_slow"):
		fighter.time_scale = 0.25 if fighter.time_scale > 0.5 else 1.0
	elif event.is_action_pressed("kk_points"):
		show_points = not show_points
	elif event.is_action_pressed("kk_fullscreen"):
		var win := get_window()
		var full := win.mode == Window.MODE_FULLSCREEN or win.mode == Window.MODE_EXCLUSIVE_FULLSCREEN
		win.mode = Window.MODE_MAXIMIZED if full else Window.MODE_FULLSCREEN
	elif event.is_action_pressed("kk_demo"):
		demo = not demo
		_demo_list.clear()
		_demo_round = 0
		fighter.walk(0)


# ---------------------------------------------------------------- moves ----
func _select_set(id: String) -> void:
	set_id = id
	var s: Dictionary = moves["sets"][id]
	table = {}
	if s.has("inherits"):
		table = (moves["sets"][s["inherits"]]["moves"] as Dictionary).duplicate()
	for key: String in s["moves"]:
		table[key] = s["moves"][key]


func set_label() -> String:
	return moves["sets"][set_id]["label"]


func _process(delta: float) -> void:
	markers.queue_redraw()
	if fighter.busy and not _popup_done and fighter.is_striking():
		_popup_done = true
		_score_popup()
	if demo:
		_demo_step(delta)
		return
	var key := input_key()
	# a punch or kick stays out as long as its input is held
	fighter.hold = fighter.busy and key == _current.get("key", "")
	if key != _last_key:
		_last_key = key
		_stable = 0.0
	else:
		_stable += delta
	if fighter.busy:
		return
	if key == "" or key == "fire":
		fighter.walk(0)
		return
	if not key.ends_with("fire") and _stable < INPUT_SETTLE:
		return
	_execute(key)


func _execute(key: String) -> void:
	var mv: Dictionary = table.get(key, {})
	var anim: String = mv.get("anim", "")
	if anim == "walk_forward":
		fighter.walk(1)
	elif anim == "walk_backward":
		fighter.walk(-1)
	elif anim != "":
		_current = mv.duplicate()
		_current["key"] = key
		fighter.play_move(anim)
	else:
		fighter.walk(0)


## There is no opponent yet: the number keys and the demo stand in for his hits.
func _hit(reaction: Dictionary) -> void:
	if fighter.take_hit(StringName(reaction["anim"])):
		# in the air a stagger turns into a fall: show what is really played
		_current = _reaction(String(fighter.current)).duplicate()


func current_move() -> Dictionary:
	return _current if fighter.busy else {}


func current_key() -> String:
	if fighter.busy:
		return _current.get("key", "")
	if fighter.walking > 0:
		return "forward"
	if fighter.walking < 0:
		return "back"
	return ""


func _on_move_started(_anim: StringName) -> void:
	_popup_done = false


func _on_move_finished(_anim: StringName) -> void:
	pass


static func score_text(mv: Dictionary) -> String:
	if mv.has("info"):
		return mv["info"]
	var parts: PackedStringArray = []
	if mv.has("half"):
		parts.append("Halber Punkt %d" % int(mv["half"]))
	if mv.has("full"):
		parts.append("Voller Punkt %d" % int(mv["full"]))
	if mv.has("double"):
		parts.append("Doppeltreffer %d" % int(mv["double"]))
	return " · ".join(parts) if parts.size() > 0 else "keine Wertung"


## Floating score values at the striking limb (there is no opponent yet, so
## this only visualises where and when the move would score).
func _score_popup() -> void:
	var mv := _current
	if not (mv.has("half") or mv.has("full")):
		return
	var pts := fighter.strike_points()
	if pts.is_empty():
		return
	var text := ""
	if mv.has("half"):
		text = "%d / %d" % [int(mv["half"]), int(mv["full"])]
	else:
		text = "%d / 2× %d" % [int(mv["full"]), int(mv.get("double", 0))]
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 34)
	label.add_theme_color_override("font_color", Color(1.0, 0.92, 0.45))
	label.add_theme_color_override("font_outline_color", Color(0.08, 0.06, 0.12))
	label.add_theme_constant_override("outline_size", 8)
	label.position = fighter.point(pts[0]) + Vector2(-60, -70)
	add_child(label)
	var tw := create_tween()
	tw.tween_property(label, "position:y", label.position.y - 70.0, 0.9)
	tw.parallel().tween_property(label, "modulate:a", 0.0, 0.9).set_ease(Tween.EASE_IN)
	tw.tween_callback(label.queue_free)


func _draw_markers() -> void:
	if not show_points:
		return
	for p: String in ["head", "chest", "hips", "fist_L", "fist_R", "ball_L", "ball_R"]:
		markers.draw_circle(fighter.point(p), 5.0, Color(0.3, 0.9, 1.0, 0.8))
	if fighter.is_striking():
		for p: String in fighter.strike_points():
			var c := fighter.point(p)
			markers.draw_circle(c, 16.0, Color(1.0, 0.3, 0.2, 0.55))
			markers.draw_arc(c, 22.0, 0.0, TAU, 32, Color(1.0, 0.9, 0.3), 3.0)


# ----------------------------------------------------------------- demo ----
func _demo_step(delta: float) -> void:
	if fighter.busy:
		if fighter.is_holding():
			_demo_hold -= delta
		fighter.hold = _demo_hold > 0.0
		return
	_demo_wait -= delta
	if _demo_wait > 0.0:
		return
	if fighter.walking != 0:
		fighter.walk(0)          # finish the step, then go on
		_demo_wait = 0.5
		return
	if _demo_list.is_empty():
		if _demo_round >= 2 and OS.has_feature("movie"):
			get_tree().quit()      # a recorded demo ends after both movesets
			return
		if _demo_round > 0:
			_select_set("b" if set_id == "a" else "a")
		_demo_round += 1
		for k: String in moves["order"]:
			if table.get(k, {}).get("anim", "") != "":
				_demo_list.append(k)
		if set_id == "a":
			for r: Dictionary in moves["reactions"]:
				_demo_list.append("hit:" + r["anim"])
	var key: String = _demo_list[0]
	var hit := key.begins_with("hit:")
	var anim: String = key.trim_prefix("hit:") if hit else table[key]["anim"]
	# a move that would carry the fighter too far from the middle is preceded
	# by a turn, so the demo stays on stage
	var dx := 0.0
	if anim.begins_with("walk"):
		dx = 240.0 if anim == "walk_forward" else -240.0
	else:
		dx = float(fighter.info(anim).get("end_travel", [0.0, 0.0])[0])
	var off := fighter.position.x - HOME_X
	var target := off + fighter.facing * dx
	if absf(target) > 330.0 and absf(target) > absf(off):
		_execute("up_back")
		_demo_wait = 0.3
		return
	_demo_list.pop_front()
	if hit:
		_hit(_reaction(anim))
		_demo_wait = 0.45
		return
	_demo_hold = DEMO_HOLD
	_execute(key)
	_demo_wait = 1.0 if anim.begins_with("walk") else 0.45


func _reaction(anim: String) -> Dictionary:
	for r: Dictionary in moves["reactions"]:
		if r["anim"] == anim:
			return r
	return {}


func _run_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	await get_tree().create_timer(0.6).timeout
	var shots := [["idle", 0, "a", ""], ["punch_head", 4, "a", "up_forward"], ["high_kick", 5, "a", "down_forward+fire"],
			["spin_side_kick", 9, "a", "back+fire"], ["leg_sweep", 6, "a", "down"], ["jump_kick", 8, "a", "up+fire"],
			["split_kick", 7, "b", "up_back+fire"], ["flik_flak", 7, "b", "back+fire"],
			["turn_high_kick", 7, "b", "down_back+fire"],
			["hit_head", 2, "a", "hit:hit_head"], ["hit_body", 3, "a", "hit:hit_body"],
			["fall_back", 3, "a", "hit:fall_back"], ["fall_sweep", 3, "a", "hit:fall_sweep"],
			["lie_back", 1, "a", "hit:fall_back"], ["get_up_back", 4, "a", "hit:fall_back"],
			["fall_front", 8, "a", "hit:fall_front"], ["lie_front", 1, "a", "hit:fall_front"],
			["get_up_front", 5, "a", "hit:fall_front"]]
	if fighter.drawn:
		# every drawn animation that has a shot
		shots.append(["front_kick", 6, "a", "forward+fire"])
		shots.append(["low_kick", 5, "a", "down_forward"])
		shots.append(["somersault_forward", 7, "a", "up_forward+fire"])
		shots = shots.filter(func(sh: Array) -> bool: return fighter.has_drawn(sh[0]))
	show_points = false
	for shot in shots:
		_select_set(shot[2])
		if shot[3] != "":
			if shot[3].begins_with("hit:"):
				_hit(_reaction(shot[3].trim_prefix("hit:")))
			else:
				_execute(shot[3])
			while fighter.busy and (fighter.current != StringName(shot[0]) or fighter.sprite.frame < int(shot[1])):
				await get_tree().process_frame
			fighter.time_scale = 0.0
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var tag := "_drawn" if fighter.drawn else ""
		get_viewport().get_texture().get_image().save_png(dir.path_join("%s%s.png" % [shot[0], tag]))
		fighter.time_scale = 1.0
		while fighter.busy:
			await get_tree().process_frame
		if fighter.facing < 0:
			fighter.facing = 1
		fighter.position.x = HOME_X
		await get_tree().create_timer(1.0).timeout      # let the score popup fade out
	get_tree().quit()
