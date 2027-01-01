extends SceneTree
## The controls: every technique can be had without switching over, every input
## leads to the technique of the table, also when it comes in pieces, from the
## keyboard, from the pad and out of a technique that is being held.
##
##     godot --headless --path . --fixed-fps 60 -s tools/tests/controls.gd

const WAYS := {"up": [0, -1], "up_forward": [1, -1], "forward": [1, 0], "down_forward": [1, 1],
		"down": [0, 1], "down_back": [-1, 1], "back": [-1, 0], "up_back": [-1, -1]}
## what the two buttons do, by hand from the concept
const WANTED := {
	"up+fire": "jump_kick", "up_forward+fire": "headbutt", "forward+fire": "front_kick", "down_forward+fire": "high_kick",
	"down_back+fire": "turn_high_kick", "back+fire": "spin_side_kick", "up_back+fire": "split_kick",
	"up_forward+acro": "somersault_forward", "up_back+acro": "somersault_backward", "back+acro": "flik_flak",
	"down_back+acro": "turn_punch_body",
}

var main: Node
var fighter: Karateka
var _bad := 0
var _good := 0


func _check(ok: bool, what: String) -> void:
	if ok:
		_good += 1
	else:
		_bad += 1
		print("FAIL  ", what)


func _frames(n: int) -> void:
	for i in n:
		await process_frame


func _let_go() -> void:
	for a: String in ["kk_left", "kk_right", "kk_up", "kk_down", "kk_fire", "kk_acro"]:
		Input.action_release(a)


## Stand in the middle again, looking this way.
func _ready_again(side: int) -> void:
	_let_go()
	while fighter.busy:
		await process_frame
	fighter.walk(0)
	await _frames(3)
	fighter.reset_to(1280.0, side)
	await _frames(8)


func _push(way: Array, side: int) -> void:
	var x: int = way[0] * side
	for a: Array in [["kk_right", x > 0], ["kk_left", x < 0], ["kk_up", way[1] < 0], ["kk_down", way[1] > 0]]:
		if a[1]:
			Input.action_press(a[0])
		else:
			Input.action_release(a[0])


func _playing() -> String:
	if fighter.busy:
		return String(fighter.current)
	return {1: "walk_forward", -1: "walk_backward"}.get(fighter.walking, "")


func _initialize() -> void:
	Prank.when = Prank.NEVER
	await process_frame
	change_scene_to_file("res://scenes/main.tscn")
	await _frames(3)
	main = current_scene
	main.set_play("solo")
	fighter = main.fighter
	await _frames(3)

	# --- the table
	_check(main.set_id == "two" and main.has_acro(), "two buttons are the standard")
	for key: String in WANTED:
		_check(main.table[key]["anim"] == WANTED[key], "table: " + key)
	var both := {}
	for id: String in ["a", "b"]:
		for key: String in main.moves["sets"][id]["moves"]:
			both[main.moves["sets"][id]["moves"][key]["anim"]] = true
	var here := {}
	for key: String in main.table:
		here[main.table[key]["anim"]] = true
	_check(both.size() == here.size() and both.keys().all(func(a: String) -> bool: return here.has(a)), "all techniques of both movesets without switching")
	_check(main.table.size() == both.size(), "each of them once")
	for key: String in main.table:
		_check(key in main.moves["order"], "in the list: " + key)
	_check(not main.table.has("down+fire") and not main.table.has("down+acro"), "down + fire is still free")

	# --- every direction, without and with each button, looking both ways
	for side: int in [1, -1]:
		for way: String in WAYS:
			for b: String in ["", "fire", "acro"]:
				await _ready_again(side)
				_push(WAYS[way], side)
				if b != "":
					Input.action_press("kk_" + b)
				await _frames(9)
				var key := way + ("+" + b if b != "" else "")
				var want: String = main.table.get(key, {}).get("anim", "")
				if b == "acro" and want == "":
					want = main.table[way]["anim"]      # nothing there: as without the button
				_check(_playing() == want, "%s looking %d: %s instead of %s" % [key, side, _playing(), want])

	# --- how fast: the direction first, then the button: at once
	for key: String in ["up_forward+acro", "back+acro", "back+fire"]:
		await _ready_again(1)
		_push(WAYS[key.get_slice("+", 0)], 1)
		await _frames(3)      # so long that it is a diagonal, too short for a punch
		Input.action_press("kk_" + key.get_slice("+", 1))
		await _frames(2)
		_check(_playing() == main.table[key]["anim"], "%s starts at once, not %s" % [key, _playing()])

	# --- direction and button in the same frame: no delay either, a jump kick is a matter of frames
	for key: String in WANTED:
		await _ready_again(1)
		_push(WAYS[key.get_slice("+", 0)], 1)
		Input.action_press("kk_" + key.get_slice("+", 1))
		await _frames(2)
		_check(_playing() == WANTED[key], "%s together: at once, not %s" % [key, _playing()])

	# --- the button first, then the diagonal in two pieces, one or two frames apart
	for key: String in ["up_forward+acro", "up_back+acro", "down_back+acro", "up_forward+fire", "up_back+fire", "down_back+fire", "down_forward+fire"]:
		var way: Array = WAYS[key.get_slice("+", 0)]
		for gap in [1, 2]:
			for first: Array in [[way[0], 0], [0, way[1]]]:
				await _ready_again(1)
				Input.action_press("kk_" + key.get_slice("+", 1))
				await _frames(4)
				_push(first, 1)
				await _frames(gap)
				_push(way, 1)
				await _frames(7)
				_check(_playing() == main.table[key]["anim"], "%s in pieces %s, %d frames: %s" % [key, first, gap, _playing()])

	# --- both buttons down: the later one counts
	for pair: Array in [["fire", "acro"], ["acro", "fire"]]:
		await _ready_again(1)
		Input.action_press("kk_" + pair[0])
		await _frames(3)
		Input.action_press("kk_" + pair[1])
		await _frames(2)
		_push(WAYS["up_back"], 1)
		await _frames(6)
		_check(_playing() == WANTED["up_back+" + pair[1]], "%s, then %s: %s" % [pair[0], pair[1], _playing()])

	# --- the second button alone does nothing, and does not stop a walk
	await _ready_again(1)
	Input.action_press("kk_acro")
	await _frames(12)
	_check(_playing() == "", "acrobatics alone: nothing")
	_push(WAYS["forward"], 1)
	await _frames(12)
	_check(_playing() == "walk_forward", "he walks with the button down")

	# --- out of a technique that is held: the other button changes it, fire + other corner still turns
	await _ready_again(1)
	_push(WAYS["down_back"], 1)
	await _frames(2)
	Input.action_press("kk_acro")
	for i in 60:
		await process_frame
		if fighter.is_holding():
			break
	_check(fighter.is_holding() and _playing() == "turn_punch_body", "the punch stays out while the input is held")
	await _ready_again(1)
	_push(WAYS["down_forward"], 1)
	await _frames(2)
	Input.action_press("kk_fire")
	for i in 60:
		await process_frame
		if fighter.is_holding():
			break
	_check(fighter.is_holding() and _playing() == "high_kick", "the high kick is held")
	_push(WAYS["down_back"], 1)
	var seen := {}
	for i in 30:
		await process_frame
		seen[_playing()] = true
	_check(seen.has("pivot_kick"), "half turn out of the held high kick, not %s" % [seen.keys()])

	# --- real keys and pad buttons
	for pressed: Array in [[KEY_SHIFT, "kk_acro"], [KEY_Z, "kk_acro"], [KEY_SPACE, "kk_fire"], [KEY_CTRL, "kk_fire"]]:
		_let_go()
		await _frames(2)
		var key := InputEventKey.new()
		key.physical_keycode = pressed[0]
		key.pressed = true
		_check(key.is_action_pressed(pressed[1]), "key %d" % pressed[0])
	for pressed: Array in [[JOY_BUTTON_A, "kk_fire"], [JOY_BUTTON_B, "kk_acro"]]:
		var pad := InputEventJoypadButton.new()
		pad.button_index = pressed[0]
		pad.pressed = true
		_check(pad.is_action_pressed(pressed[1]), "pad button %d" % pressed[0])

	# --- the former movesets, for comparison
	await _ready_again(1)
	for id: String in ["a", "b", "two"]:
		var tab := InputEventAction.new()
		tab.action = "kk_set"
		tab.pressed = true
		root.push_input(tab)
		await _frames(2)
		_check(main.set_id == id, "Tab: " + id)
	for id: String in ["a", "b"]:
		main._select_set(id)
		for key: String in ["up_forward+fire", "up_back+fire", "back+fire", "down_back+fire"]:
			await _ready_again(1)
			_push(WAYS[key.get_slice("+", 0)], 1)
			Input.action_press("kk_fire")
			Input.action_press("kk_acro")
			await _frames(9)
			_check(_playing() == main.table[key]["anim"], "%s, former controls %s: %s" % [key, id, _playing()])
	_let_go()
	print("controls: %d checks, %d FAIL" % [_good + _bad, _bad])
	quit(1 if _bad > 0 else 0)
