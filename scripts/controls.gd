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
		InputMap.action_add_event(action, button)
	for spec: Array in STICK:
		var axis := InputEventJoypadMotion.new()
		axis.axis = spec[1]
		axis.axis_value = spec[2]
		InputMap.action_add_event(spec[0], axis)
