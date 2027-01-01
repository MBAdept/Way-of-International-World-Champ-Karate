extends SceneTree
## Test of the high scores: who gets on the list and where, the file (kept,
## broken, missing), writing a name with the stick and with the keys, and the way
## from a defeat to the list and into the next game.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/highscores.gd

const FILE := "user://test_highscores.json"

var main: Node
var page: ScorePage
var camp: Campaign
var heard: Array[String] = []
var fails := 0


func _initialize() -> void:
	Prank.when = Prank.NEVER
	Highscores.path = FILE
	_forget()
	_places()
	_file()
	_forget()
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	page = main.page
	camp = main.campaign
	main.fight.tame = true
	main.sounds.played.connect(func(who: int, group: String, _file: String) -> void:
		if who < 0 and group != "gong":
			heard.append(group))
	await _write_by_stick()
	await _write_by_keys()
	await _not_good_enough()
	await _helped()
	await _all_levels()
	await _pad_and_mouse()
	_forget()
	print("highscores: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String, more: Variant = "") -> void:
	if not ok:
		fails += 1
	print("%s  %s %s" % ["ok  " if ok else "FAIL", what, more if not ok else ""])


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _forget() -> void:
	for end: String in ["", ".new", ".broken"]:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + end))
	_reopen()


func _reopen() -> void:
	Highscores._open = false
	Highscores.open()


func _names() -> Array:
	return Highscores.list().map(func(e: Dictionary) -> String: return e["name"])


# ----------------------------------------------------------------- list ----
func _places() -> void:
	var list := Highscores.list()
	var falls := true
	for i in range(1, list.size()):
		falls = falls and list[i - 1]["score"] > list[i]["score"]
	_check(list.size() == Highscores.PLACES and falls, "ten house fighters, best first")
	var belts := {}
	for e in list:
		belts[Ranks.belt_name(Ranks.of(e["score"]))] = true
		_check(e["name"].length() <= Highscores.LETTERS and not e["own"], "house: " + e["name"])
	_check(belts.size() == 8, "one of them for every belt", belts.keys())
	_check(Highscores.place(0) == -1 and Highscores.place(8900) == -1 and Highscores.place(9000) == -1, "too few points, or only as many as the last one")
	_check(Highscores.place(9100) == 9 and Highscores.place(240000) == 1 and Highscores.place(240100) == 0, "places 10, 2 and 1")


func _file() -> void:
	_check(Highscores.enter("  tora ", 90000, 9, false) == 6, "as many points as somebody else: behind him")
	_check(Highscores.enter("TORA", 270000, 33, true) == 0, "first")
	_check(Highscores.enter("", 90000, 8, false) == 8, "without a name, behind both")
	_check(Highscores.enter("X", 100, 1, false) == -1, "not on the list")
	var before := Highscores.list()
	_check(before.size() == 10 and before[0]["all"] and before[7]["name"] == "TORA" and before[8]["name"] == "KARATEKA", "the list", _names())
	_reopen()
	_check(Highscores.list() == before, "the same after a new start")
	_check(Highscores.last_name == "", "the name entered last")
	for i in 12:
		Highscores.enter("A%d" % i, 300000 + i * 100, 33, false)
	_reopen()
	_check(_names() == ["A11", "A10", "A9", "A8", "A7", "A6", "A5", "A4", "A3", "A2"], "only the ten best stay", _names())
	_check(Highscores.last_name == "A11" and Highscores._own.size() == 10, "... in the file too")
	for bad: String in ["", "{\"scores\": [", "[1, 2]", "nonsense"]:
		_write(bad)
		_check(_names()[0] == "SCHWARZ" and FileAccess.file_exists(FILE + ".broken"), "a broken file is put aside: '%s'" % bad)
	_write("{\"name\": 5, \"scores\": [7, {\"name\": \"viel zu lang\"}, {\"score\": \"x\"}, {\"name\": \"viel zu lang\", \"score\": 241000}]}")
	_check(_names()[0] == "VIEL ZU" and Highscores._own.size() == 1, "odd entries are left out", _names())
	_write("{\"scores\": {}}")
	_check(Highscores._own.is_empty(), "no list in it")
	Highscores._open = false
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE))
	Highscores.enter("TEST", 270000, 5, false)
	_check(not FileAccess.file_exists(FILE), "without the title screen nothing is written")


func _write(text: String) -> void:
	_forget()
	var file := FileAccess.open(FILE, FileAccess.WRITE)
	file.store_string(text)
	file.close()
	_reopen()


# -------------------------------------------------------------- writing ----
func _press(action: String, frames := 2) -> void:
	for down: bool in [true, false]:
		var e := InputEventAction.new()
		e.action = action
		e.pressed = down
		Input.parse_input_event(e)
		await _step(frames if down else 2)


func _key(code: Key, letter := "") -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = code
		e.keycode = code
		e.unicode = letter.unicode_at(0) if letter != "" else 0
		e.pressed = down
		Input.parse_input_event(e)
		await _step(2)


## The player loses a level with so many points.
func _lose(level: int, total: int, here: int) -> void:
	camp.begin(level - 1, total)
	while not main.fight.live:
		await process_frame
	main.fight.points[0] = here
	camp.mode.finished.emit(false)
	await _step(40)


func _at() -> String:
	return ScorePage.LINES[page.cursor.y][page.cursor.x] if page.cursor.y < 3 else ScorePage.LAST[page.cursor.x][0]


func _write_by_stick() -> void:
	await _lose(18, 70000, 500)
	_check(camp.state == Campaign.State.LOST and not page.visible, "lost")
	heard.clear()
	await _press("kk_fire", 3)
	_check(camp.state == Campaign.State.SCORES and page.writing and page.place == 6, "fire: on the list, place 7", page.place)
	_check(page.size == page.get_viewport_rect().size, "the page fills the window", page.size)
	_check(page.word == "" and _at() == "A", "the field of letters begins with A")
	await _press("kk_take")
	_check(page.word == "", "fire in the first moment does not count")
	await _step(40)
	await _press("kk_take")
	await _press("kk_cursor_right")
	_check(_at() == "B", "right")
	await _press("kk_cursor_down")
	_check(_at() == "O", "down")
	await _press("kk_take")
	await _press("kk_cursor_left")
	await _press("kk_cursor_left")
	_check(_at() == "Z", "left, and round the end", _at())
	await _press("kk_cursor_down")
	_check(_at() == "9", "the line below")
	await _press("kk_cursor_down")
	_check(_at() == "Fertig", "the wide buttons", _at())
	await _press("kk_cursor_up")
	_check(_at() == "9", "back in the same column", _at())
	await _press("kk_cursor_right", 60)
	_check(_at() != "9" and _at() != "Ä" and page.cursor.y == 2, "the stick held: the cursor runs", _at())
	_check(page.word == "AO", "two letters so far", page.word)
	page.cursor = Vector2i(4, 3)
	await _press("kk_take")
	_check(page.word == "A", "a letter taken back", page.word)
	page.cursor = ScorePage.DONE
	var state := camp.state
	await _press("kk_take")
	_check(not page.writing and page.visible and camp.state == state, "done, the list stays")
	_check(Highscores.list()[6]["name"] == "A" and Highscores.list()[6]["score"] == 70500 and Highscores.list()[6]["level"] == 18, "he is on it", Highscores.list()[6])
	_check("tick" in heard and heard[-1] == "rise", "with sounds", heard)
	_check(FileAccess.file_exists(FILE), "and in the file")
	await _press("kk_fire")
	_check(camp.state == Campaign.State.SCORES, "fire right after it does not skip the list")
	await _step(40)
	await _press("kk_fire", 3)
	_check(camp.state == Campaign.State.TRAVEL and camp.index == 0 and camp.score() == 0 and not page.visible, "fire: a new game, on the way to Japan")


func _write_by_keys() -> void:
	var muted: bool = main.stage.music.muted
	var drawn: bool = main.fighter.drawn
	await _lose(33, 240500, 0)
	await _press("kk_fire", 3)
	_check(page.writing and page.place == 0 and page.word == "A" and _at() == "Fertig", "first place, the name from last time is offered")
	await _step(40)
	for l: Array in [[KEY_M, "m"], [KEY_A, "a"], [KEY_X, "x"], [KEY_G, "g"], [KEY_K, "k"], [KEY_UNKNOWN, "ü"]]:
		await _key(l[0], l[1])
	_check(page.word == "MAXGKÜ", "typed letters replace it", page.word)
	_check(main.stage.music.muted == muted and main.fighter.drawn == drawn and main.play == "levels", "they are no commands now")
	await _key(KEY_BACKSPACE)
	await _key(KEY_BACKSPACE)
	await _key(KEY_BACKSPACE)
	await _key(KEY_MINUS, "-")
	for l in "0123456":
		await _key(KEY_0, l)
	_check(page.word == "MAX-0123", "no more than eight", page.word)
	await _key(KEY_SLASH, "/")
	_check(page.word == "MAX-0123", "other signs are left out")
	heard.clear()
	await _key(KEY_ENTER)
	_check(not page.writing and Highscores.list()[0]["name"] == "MAX-0123", "Enter: done", _names())
	_check(heard == ["master"], "the best one hears the gong", heard)
	await _key(KEY_R)
	_check(camp.state == Campaign.State.PLAY and camp.score() == 0, "R does not bring the old score back", camp.score())
	await _step(3)
	_check(not page.visible, "the page is gone")


func _not_good_enough() -> void:
	await _lose(1, 0, 800)
	await _press("kk_fire", 3)
	_check(page.visible and not page.writing and page.place == -1, "800 points: only to look at")
	_check("mehr als" in page._headline(), "it says what it takes", page._headline())
	main.set_play("free")
	await _step(2)
	_check(not page.visible, "the free fight closes the page")
	main.set_play("levels")
	await _lose(1, 0, 800)
	await _press("kk_fire", 3)
	await _step(40)
	await _press("kk_fire", 3)
	_check(camp.state == Campaign.State.TRAVEL and not page.visible, "fire: a new game")


func _helped() -> void:
	camp.begin(9, 150000)
	main.fight.auto_player = true
	await _step(5)
	main.fight.auto_player = false
	await _lose(11, 180500, 0)
	_check(camp.helped, "the computer has fought for him")
	var before := Highscores.list()
	await _press("kk_fire", 3)
	_check(page.visible and not page.writing and Highscores.list() == before, "that does not count")
	await _step(40)
	await _press("kk_fire", 3)
	_check(not camp.helped and camp.state == Campaign.State.TRAVEL, "the next game does")


func _all_levels() -> void:
	camp.begin(camp.levels.size() - 1, 300000)
	while not main.fight.live:
		await process_frame
	main.fight.points[0] = 10000
	camp.mode.finished.emit(true)
	await _step(40)
	_check(camp.state == Campaign.State.DONE, "all levels won")
	await _press("kk_fire", 3)
	_check(page.writing and page.place == 0 and page.run["score"] == 310000 and page.run["all"], "first, every level won", page.run)
	await _step(40)
	await _key(KEY_ESCAPE)
	_check(not page.writing and Highscores.list()[0]["all"] and Highscores.list()[0]["name"] == "MAX-0123", "Esc keeps the name too", _names())
	_check(is_instance_valid(main) and main.is_inside_tree(), "... and stays on the page")


func _pad_and_mouse() -> void:
	await _lose(20, 350000, 0)
	await _press("kk_fire", 3)
	await _step(40)
	page.rub()
	while page.word != "":
		page.rub()
	page.cursor = Vector2i.ZERO
	for value: float in [0.9, 1.0, 0.95, 0.0]:      # the stick trembles on its way
		var stick := InputEventJoypadMotion.new()
		stick.axis = JOY_AXIS_LEFT_X
		stick.axis_value = value
		Input.parse_input_event(stick)
		await _step(2)
	_check(_at() == "B", "pad: one step for one push of the stick", _at())
	await _pad(JOY_BUTTON_A)
	await _pad(JOY_BUTTON_DPAD_DOWN)
	await _pad(JOY_BUTTON_A)
	_check(page.word == "BO", "pad: A takes the letter", page.word)
	await _pad(JOY_BUTTON_B)
	_check(page.word == "B", "pad: B takes it back", page.word)
	for tile: Array in page._tiles_for(page.size):
		if tile[1] == Vector2i(4, 0):
			var click := InputEventMouseButton.new()
			click.button_index = MOUSE_BUTTON_LEFT
			click.pressed = true
			click.position = (tile[0] as Rect2).get_center()
			root.push_input(click, true)
	await _step(2)
	_check(page.word == "BE", "mouse: a click on E", page.word)
	await _pad(JOY_BUTTON_START)
	_check(not page.writing and Highscores.list()[0]["name"] == "BE", "pad: Start is done", _names())


func _pad(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		Input.parse_input_event(e)
		await _step(2)
