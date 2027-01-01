class_name Controls
## Keys and pad buttons of the game, shared by the title screen and the fights.

const KEYS := {
	"kk_left": [KEY_LEFT, KEY_A], "kk_right": [KEY_RIGHT, KEY_D],
	"kk_up": [KEY_UP, KEY_W], "kk_down": [KEY_DOWN, KEY_S],
	"kk_fire": [KEY_SPACE, KEY_CTRL, KEY_J, KEY_X],
	"kk_acro": [KEY_SHIFT, KEY_Z],      # physical: the key left of X, Y on a German keyboard
	"kk_set": [KEY_TAB], "kk_look": [KEY_G], "kk_slow": [KEY_T], "kk_points": [KEY_H], "kk_demo": [KEY_P],
	"kk_fullscreen": [KEY_F11], "kk_fight": [KEY_K], "kk_restart": [KEY_R], "kk_list": [KEY_L],
	"kk_music": [KEY_M], "kk_sounds": [KEY_V], "kk_motion": [KEY_B], "kk_near": [KEY_N], "kk_timing": [KEY_U], "kk_shake": [KEY_C], "kk_prank": [KEY_O],
	"kk_level_up": [KEY_PAGEUP], "kk_level_down": [KEY_PAGEDOWN],
	"kk_enter": [KEY_ENTER, KEY_KP_ENTER], "kk_title": [KEY_ESCAPE],
	# writing a name (score_page.gd): the letter keys are letters there
	"kk_cursor_left": [KEY_LEFT], "kk_cursor_right": [KEY_RIGHT], "kk_cursor_up": [KEY_UP], "kk_cursor_down": [KEY_DOWN],
	"kk_take": [KEY_SPACE, KEY_CTRL], "kk_rub": [KEY_BACKSPACE, KEY_DELETE],
}
const BUTTONS := {
	"kk_left": JOY_BUTTON_DPAD_LEFT, "kk_right": JOY_BUTTON_DPAD_RIGHT,
	"kk_up": JOY_BUTTON_DPAD_UP, "kk_down": JOY_BUTTON_DPAD_DOWN,
	"kk_fire": JOY_BUTTON_A, "kk_acro": JOY_BUTTON_B, "kk_set": JOY_BUTTON_Y, "kk_look": JOY_BUTTON_X,
	"kk_list": JOY_BUTTON_LEFT_SHOULDER,
	"kk_enter": JOY_BUTTON_START, "kk_title": JOY_BUTTON_BACK,
	"kk_cursor_left": JOY_BUTTON_DPAD_LEFT, "kk_cursor_right": JOY_BUTTON_DPAD_RIGHT,
	"kk_cursor_up": JOY_BUTTON_DPAD_UP, "kk_cursor_down": JOY_BUTTON_DPAD_DOWN,
	"kk_take": JOY_BUTTON_A, "kk_rub": JOY_BUTTON_B,
}
const STICK := [["kk_left", JOY_AXIS_LEFT_X, -1.0], ["kk_right", JOY_AXIS_LEFT_X, 1.0],
		["kk_up", JOY_AXIS_LEFT_Y, -1.0], ["kk_down", JOY_AXIS_LEFT_Y, 1.0],
		["kk_cursor_left", JOY_AXIS_LEFT_X, -1.0], ["kk_cursor_right", JOY_AXIS_LEFT_X, 1.0],
		["kk_cursor_up", JOY_AXIS_LEFT_Y, -1.0], ["kk_cursor_down", JOY_AXIS_LEFT_Y, 1.0]]

## Two players: each has one half of the keyboard. Ctrl and Shift are on both sides
## and count only on one; they also get through when many keys are down at once. The
## other keys are for keyboards without a right Ctrl, and for hands that prefer them.
const HALVES := [
	{"left": [KEY_A], "right": [KEY_D], "up": [KEY_W], "down": [KEY_S],
			"fire": [KEY_F, [KEY_CTRL, KEY_LOCATION_LEFT]], "acro": [KEY_G, [KEY_SHIFT, KEY_LOCATION_LEFT]]},
	{"left": [KEY_LEFT], "right": [KEY_RIGHT], "up": [KEY_UP], "down": [KEY_DOWN],
			"fire": [[KEY_CTRL, KEY_LOCATION_RIGHT], KEY_PERIOD, KEY_KP_0], "acro": [[KEY_SHIFT, KEY_LOCATION_RIGHT], KEY_SLASH, KEY_KP_PERIOD]},
]
## what the keys of a half are called, for the page where the fighters are chosen
const HALF_NAMES := [["W A S D", "F oder Strg links", "G oder Umschalt links"],
		["Pfeiltasten", "Strg rechts oder Punkt", "Umschalt rechts oder Minus"]]


## May be called by every scene, the actions are made only once.
static func register() -> void:
	if InputMap.has_action("kk_fire"):
		return
	for action: String in KEYS:
		InputMap.add_action(action, 0.4)
		for code: Key in KEYS[action]:
			var key := InputEventKey.new()
			key.physical_keycode = code
			InputMap.action_add_event(action, key)
	for action: String in BUTTONS:
		var button := InputEventJoypadButton.new()
		button.button_index = BUTTONS[action]
		button.device = -1      # any pad
		InputMap.action_add_event(action, button)
	for spec: Array in STICK:
		var axis := InputEventJoypadMotion.new()
		axis.axis = spec[1]
		axis.axis_value = spec[2]
		axis.device = -1
		InputMap.action_add_event(spec[0], axis)
	for i in HALVES.size():
		for what: String in HALVES[i]:
			InputMap.add_action("p%d_%s" % [i + 1, what], 0.4)
	share_pads()


## Two players: the first pad belongs to the first one, the second pad to the other.
## The title screen and the game call this again when a pad comes or goes.
static func share_pads() -> void:
	var pads := Input.get_connected_joypads()
	pads.sort()
	for i in HALVES.size():
		give(i, pads[i] if i < pads.size() else -1)


## The keys of his half and this pad (-1 = none) are the controls of player i.
static func give(i: int, pad: int) -> void:
	for what: String in HALVES[i]:
		var action := "p%d_%s" % [i + 1, what]
		InputMap.action_erase_events(action)
		for entry: Variant in HALVES[i][what]:
			var key := InputEventKey.new()
			key.physical_keycode = entry[0] if entry is Array else entry
			if entry is Array:
				key.location = entry[1]
			InputMap.action_add_event(action, key)
		if pad < 0:
			continue
		var button := InputEventJoypadButton.new()
		button.button_index = BUTTONS["kk_" + what]
		button.device = pad
		InputMap.action_add_event(action, button)
		for spec: Array in STICK:
			if spec[0] == "kk_" + what:
				var axis := InputEventJoypadMotion.new()
				axis.axis = spec[1]
				axis.axis_value = spec[2]
				axis.device = pad
				InputMap.action_add_event(action, axis)


## Does player i have a pad?
static func has_pad(i: int) -> bool:
	return InputMap.action_get_events("p%d_fire" % (i + 1)).any(func(e: InputEvent) -> bool: return e is InputEventJoypadButton)


## Somebody presses fire, on whichever half or pad.
static func is_fire(event: InputEvent) -> bool:
	return ["kk_fire", "p1_fire", "p2_fire"].any(func(a: String) -> bool: return event.is_action_pressed(a))
