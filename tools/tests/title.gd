extends SceneTree
## The title screen: the letters are made of triangles, the menu works and keeps
## what was chosen, the fighters come and go, the sun goes down, the game starts
## and Esc leads back.
##
##     godot --headless --path . --fixed-fps 60 -s tools/tests/title.gd

const KEPT := "user://test_title.cfg"
const SCORES := "user://test_title_scores.json"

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


func _tap(action: String) -> void:
	Input.action_press(action)
	await _frames(2)
	Input.action_release(action)
	await _frames(2)


func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var key := InputEventKey.new()
		key.physical_keycode = code
		key.pressed = down
		root.push_input(key)
	await _frames(2)


func _click(at: Vector2) -> void:
	var button := InputEventMouseButton.new()
	button.button_index = MOUSE_BUTTON_LEFT
	button.pressed = true
	button.position = at
	root.push_input(button, true)
	await _frames(2)


func _initialize() -> void:
	Prank.when = Prank.NEVER
	DirAccess.remove_absolute(ProjectSettings.globalize_path(KEPT))
	Settings.path = KEPT
	Highscores.path = SCORES
	change_scene_to_file("res://scenes/title.tscn")
	await _frames(3)
	var title := current_scene as Title
	_check(title != null, "the title is shown")

	# --- letters
	var strokes := {"W": 4, "O": 4, "I": 1, "C": 3, "H": 3, "A": 3, "K": 3}
	var sum := 0
	for letter in Logo.TEXT:
		sum += strokes[letter]
		_check(Logo.LETTERS[letter].size() - 1 == strokes[letter], "strokes of " + letter)
	_check(Logo.TEXT == "WOIWCHAK" and title.logo.count() == sum, "one triangle for every stroke")
	for w: PackedVector2Array in title.logo._wedges:
		_check(w.size() == 3 and w[0].distance_to(w[1]) * 2.0 < w[2].distance_to((w[0] + w[1]) * 0.5), "a long triangle")
	_check(title.logo.position.x > 40.0 and title.logo.position.x + title.logo.size.x < 1880.0, "the name fits")

	# --- menu
	_check(title.row == Title.START, "the cursor begins on the start button")
	_check(Settings.music and title.music.playing and not title.music.stream_paused, "music plays")
	var theme := title.music.stream as AudioStreamOggVorbis
	_check(theme.loop and theme.loop_offset == 0.0, "the theme repeats from the beginning")
	_check(absf(theme.get_length() - 184 * 16 * Logo.BEAT) < 0.001, "a stroke of the name is a sixteenth of its 184 bars")
	await _tap("kk_up")
	_check(title.row == Title.SCORES, "up: high scores")
	await _tap("kk_right")
	_check(title.row == Title.SCORES and not title.page.visible, "nothing to choose there")
	await _tap("kk_enter")
	_check(title.page.visible and not title.page.writing, "Enter: the high scores")
	await _tap("kk_up")
	_check(title.row == Title.SCORES, "the menu waits behind them")
	await _frames(20)
	await _key(KEY_SPACE)
	_check(not title.page.visible and not title.leaving, "fire: back to the menu")
	await _frames(3)
	await _tap("kk_up")
	_check(title.row == 2, "up: music")
	await _tap("kk_right")
	_check(not Settings.music and title.music.stream_paused, "right: music off")
	await _tap("kk_right")
	_check(not Settings.music, "right again: still off")
	await _tap("kk_left")
	_check(Settings.music and not title.music.stream_paused, "left: music on")
	await _tap("kk_enter")
	_check(not Settings.music, "Enter changes over")
	await _tap("kk_up")
	await _tap("kk_up")
	_check(title.row == 0, "up: players")
	await _tap("kk_right")
	_check(title.players == 2 and title.chosen(0) == 1, "right: two players")
	await _tap("kk_left")
	_check(title.players == 1, "left: one")
	await _tap("kk_up")
	_check(title.row == Title.QUIT, "round to the last row: leave the game")
	await _tap("kk_up")
	_check(title.row == Title.START, "the start button again")
	Settings.music = true
	Settings._open = false
	Settings.open()
	_check(not Settings.music and not Settings.fullscreen, "the choice has been kept")
	for box: Array in title._boxes:
		if box[1] == 2 and box[2] == 0:
			await _click(title.to_global((box[0] as Rect2).get_center()))
			break
	_check(Settings.music and title.row == 2, "a click on \"An\"")
	await _key(KEY_M)
	_check(not Settings.music, "M")

	# --- everybody on the list exists
	var moves: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Karateka.META_PATH))["animations"]
	for who: Array in Title.PARADE:
		_check(who[0] == "" or title._book.has(who[0]) or Roster.figure(who[0])["id"] == who[0], "fighter " + who[0])
		for anim: String in who[1]:
			_check(moves.has(anim) and not moves[anim]["loop"], "technique " + anim)

	# --- they come one after the other, show something and go again; the sun sinks
	var height := title.sunset.height
	var seen := {}
	var shown := {}
	var last: BeachFighter = null
	for i in 60 * 75:
		await process_frame
		_check(title.sunset.height <= height and title.sunset.height > 0.0, "the sun sinks")
		height = title.sunset.height
		var f := title.fighter
		if f != null and is_instance_valid(f):
			if f != last:
				last = f
				var x := f.get_global_transform_with_canvas().origin.x
				_check(x < 0.0 or x > root.get_visible_rect().size.x, "he comes from outside")
			seen[f.get_instance_id()] = true
			if f.busy:
				shown[f.get_instance_id()] = true
				_check(absf(f.position.x - 960.0) > 300.0, "beside the menu: %s at %d" % [f.current, f.position.x])
		_check(title._stage.get_child_count() <= 1, "one at a time")
	_check(seen.size() >= 4 and shown.size() >= 4, "%d fighters in 75 s" % seen.size())

	# --- start, the setting goes along, Esc leads back
	title.row = Title.START
	await _tap("kk_fire")
	await _frames(5)
	_check(title.select.visible and not title.logo.visible and not title.leaving, "first the choice of the figure")
	await _tap("kk_fire")
	await _frames(150)
	_check(current_scene != null and current_scene.name == "Main", "the game has started")
	if current_scene != null and current_scene.name == "Main":
		_check(current_scene.play == "levels" and current_scene.campaign.index == 0, "level 1")
		_check(current_scene.stage.music.muted, "without music, as chosen")
		await _key(KEY_M)
		_check(Settings.music and not current_scene.stage.music.muted, "M in the game is kept, too")
		await _key(KEY_ESCAPE)
		await _frames(5)
		_check(current_scene is Title, "Esc: title")
		_check(InputMap.action_get_events("kk_fire").size() == 5, "the keys are registered only once")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(KEPT))
	print("title: %d checks, %d FAIL" % [_good + _bad, _bad])
	quit(1 if _bad > 0 else 0)
