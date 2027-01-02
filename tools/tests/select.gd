extends SceneTree
## Choice of the figures: the list, the page with one and with two players, the
## two halves of the keyboard, and the chosen head on the white gi in the game.
##
##   godot --headless --path . --fixed-fps 60 -s tools/tests/select.gd

const FILE := "user://test_select.cfg"

var count := 0
var fails := 0
var title: Title
var page: SelectPage


func _check(ok: bool, what: String, got: Variant = null) -> void:
	count += 1
	if not ok:
		fails += 1
		print("FAIL ", what, "" if got == null else "  (%s)" % [got])


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _key(code: Key, side := KEY_LOCATION_UNSPECIFIED) -> void:
	for down: bool in [true, false]:
		_send(code, down, side)
		await _step(2)


func _send(code: Key, down: bool, side := KEY_LOCATION_UNSPECIFIED) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.location = side
	e.pressed = down
	Input.parse_input_event(e)


func _pad(device: int, button: JoyButton) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.device = device
		e.button_index = button
		e.pressed = down
		Input.parse_input_event(e)
		await _step(2)


func _mouse(at: Vector2, click: bool) -> void:
	var m := InputEventMouseMotion.new()
	m.position = at
	m.global_position = at
	root.push_input(m, true)
	await _step(2)
	if not click:
		return
	for down: bool in [true, false]:
		var b := InputEventMouseButton.new()
		b.button_index = MOUSE_BUTTON_LEFT
		b.position = at
		b.global_position = at
		b.pressed = down
		root.push_input(b, true)
		await _step(2)


func _initialize() -> void:
	Settings.path = FILE
	Highscores.path = "user://test_select.json"
	if FileAccess.file_exists(FILE):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE))
	await process_frame
	_list()
	await _title()
	await _one()
	await _two()
	await _in_the_game()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE))
	print("select: %d checks, %d FAIL" % [count, fails])
	quit(1 if fails > 0 else 0)


func _title() -> void:
	change_scene_to_file("res://scenes/title.tscn")
	await _step(5)
	title = current_scene
	page = title.select


func _list() -> void:
	var all := Roster.all()
	_check(all.size() == 19 and ceili(all.size() / float(SelectPage.COLS)) == 3, "nineteen in three rows", all.size())
	var ids := {}
	var names := {}
	var heads := {}
	var voices: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Sounds.RULES))["voices"]
	for f: Dictionary in all:
		ids[f["id"]] = true
		names[f["name"]] = true
		heads[Roster.look(f["id"]).get("face", "")] = true
		_check(voices.has(Roster.voice(f["id"])), "a voice for " + f["name"])
		var head := Roster.portrait(f["id"])
		_check(head != null and head.get_width() > 50 and head.get_height() > 50, "a portrait of " + f["name"])
	_check(ids.size() == all.size() and names.size() == all.size() and heads.size() == all.size(), "no figure twice")
	_check(Roster.look("naoki").is_empty() and Roster.voice("naoki") == "hero", "the first one is the figure of the sprite")
	_check(Roster.index("nobody") == 0, "an unknown name is the first figure")
	# a figure that brings a colour of her own
	var coloured := all.filter(func(f: Dictionary) -> bool: return Roster.gi(f["id"]).a > 0.0)
	_check(coloured.size() == 1 and coloured[0]["id"] == "mona", "only Mona is not in white", coloured)
	_check(Roster.color_name("mona") == "Mint" and Roster.color_name("minji") == "Weiß", "the colours have names")
	_check(Roster.look("mona")["beard"] == "glasses" and "glasses" in HeadLook.beard_styles() and DrawnHead.has_face(Roster.look("mona")), "her glasses are there in both looks")
	# the last row is shorter and in the middle: every way leads on and back to all of them
	for n in all.size():
		var ok := true
		for way: Array in [[1, 0], [-1, 0], [0, 1], [0, -1]]:
			var to := SelectPage.beside(n, way[0], way[1])
			ok = ok and to >= 0 and to < all.size() and to != n
			ok = ok and (way[0] == 0 or SelectPage.beside(to, -way[0], 0) == n)
		_check(ok, "the tiles beside " + all[n]["name"])
	_check(SelectPage.beside(14, 0, -1) == 8 and SelectPage.beside(8, 0, 1) == 14 and SelectPage.beside(6, 0, -1) == 18 and SelectPage.beside(18, 1, 0) == 14, "up, down and round the last row")


func _one() -> void:
	title.players = 1
	await _key(KEY_ENTER)
	_check(page.visible and page.step == SelectPage.Step.FIGURES and page._bodies.size() == 1, "one player: the figures at once")
	_check(not page.ready_now[0], "the key that opened the page chooses nothing")
	_check(not title.menu.visible and not title._stage.visible, "nothing else is in the way")
	var body := page._bodies[0]
	_check(body.look.is_empty() and body.sprite.material == null, "Naoki as he is drawn")
	await _key(KEY_LEFT)
	_check(page.at[0] == 6, "left of the first: the last one of the row", page.at)
	await _key(KEY_D)
	await _key(KEY_RIGHT)
	_check(page.at[0] == 1, "arrows and WASD", page.at)
	_check(body.look.get("face", "") == Roster.look("anders")["face"], "the figure changes at once")
	await _step(3)
	_check(body.gi.a == 0.0 and (body.sprite.material as ShaderMaterial).get_shader_parameter("gi_amount") == 0.0, "his gi stays white")
	await _key(KEY_UP)
	_check(page.at[0] == 14, "up from the first row: the last one", page.at)
	await _key(KEY_DOWN)
	await _key(KEY_ESCAPE)
	_check(not page.visible and not title.leaving, "Esc: back")
	await _step(2)
	_check(title.menu.visible and Settings.figures[0] == "naoki" and page._bodies.is_empty(), "nothing has been chosen", Settings.figures)
	# the mouse
	await _key(KEY_ENTER)
	await _step(3)
	for box: Array in page._boxes:
		if box[1] == 10:
			var at: Vector2 = (box[0] as Rect2).get_center()
			await _mouse(at, false)
			_check(page.at[0] == 10 and not page.ready_now[0], "the mouse points", page.at)
			await _mouse(at, true)
			break
	_check(page.ready_now[0] and page._bodies[0].busy, "a click takes him, and he bows")
	await _key(KEY_RIGHT)
	_check(page.at[0] == 10, "now it is decided")
	await _step(int(SelectPage.READY * 60.0) + 60)
	_check(current_scene.name == "Main" and current_scene.play == "levels", "the game begins")
	_check(Settings.figures[0] == "ailsa", "kept", Settings.figures)
	Settings.figures[0] = "naoki"
	Settings._open = false
	Settings.open()
	_check(Settings.figures[0] == "ailsa", "... in the file, too", Settings.figures)
	var me: Karateka = current_scene.fighter
	_check(me.look.get("face", "") == Roster.look("ailsa")["face"] and me.gi.a == 0.0, "she fights, in white")
	_check(current_scene.fight.voice == Roster.voice("ailsa"), "with her voice")


func _two() -> void:
	await _title()
	title.players = 2
	Settings.contest = "points"
	await _key(KEY_ENTER)
	_check(page.step == SelectPage.Step.CONTEST and page.contest == 0, "two players: first the match")
	await _key(KEY_DOWN)
	await _key(KEY_S)
	_check(page.contest == 2, "both can choose it", page.contest)
	await _key(KEY_W)
	await _key(KEY_F)
	_check(page.step == SelectPage.Step.FIGURES and Settings.contest == "score" and page._bodies.size() == 2, "then the figures")
	_check(page.ready_now == [false, false], "the same key does not choose the figure")
	# Mona keeps her colour on both sides, but the two never wear the same one
	var before := page.at.duplicate()
	var mint := Roster.gi("mona")
	var mona := Roster.index("mona")
	page.move_to(1, mona)
	_check(page._bodies[1].gi == mint and page._bodies[1].white_belt and page._bodies[0].gi.a == 0.0, "the second one is Mona, in mint green")
	page.move_to(0, mona)
	_check(page._bodies[0].gi == mint and page._bodies[1].gi.r > 0.6 and not page._bodies[1].white_belt, "twice Mona: the second one in red")
	page.move_to(1, before[1])
	_check(page._bodies[0].gi == mint and page._bodies[1].gi.r > 0.6, "only the first one")
	page.move_to(0, before[0])
	_check(page._bodies[0].gi.a == 0.0 and not page._bodies[0].white_belt, "white again")
	_check(page._bodies[1].gi.r > 0.6 and page._bodies[1].facing == -1, "the second one in red, looking at the first")
	var first := page.at[0]
	var second := page.at[1]
	await _key(KEY_D)
	_check(page.at[0] == first + 1 and page.at[1] == second, "D moves only the first", page.at)
	await _key(KEY_LEFT)
	_check(page.at[0] == first + 1 and page.at[1] == second - 1, "the arrow only the second", page.at)
	await _key(KEY_CTRL, KEY_LOCATION_RIGHT)
	_check(page.ready_now == [false, true], "right Ctrl: the second is ready", page.ready_now)
	await _key(KEY_SHIFT, KEY_LOCATION_LEFT)
	_check(page.ready_now == [false, true], "left Shift does not change that")
	await _key(KEY_SHIFT, KEY_LOCATION_RIGHT)
	_check(page.ready_now == [false, false], "right Shift: he chooses once more")
	await _key(KEY_CTRL, KEY_LOCATION_LEFT)
	_check(page.ready_now == [true, false] and page._begin < 0.0, "left Ctrl: the first is ready")
	await _key(KEY_ESCAPE)
	_check(page.visible and page.step == SelectPage.Step.CONTEST, "Esc: back to the match")
	await _key(KEY_SPACE)
	# two pads
	for i in 2:
		Controls.give(i, i)
	_check(Controls.has_pad(0) and Controls.has_pad(1), "two pads")
	var at := page.at.duplicate()
	await _pad(0, JOY_BUTTON_DPAD_DOWN)
	_check(page.at[0] == SelectPage.beside(at[0], 0, 1) and page.at[1] == at[1], "the first pad moves only the first", page.at)
	await _pad(1, JOY_BUTTON_DPAD_RIGHT)
	_check(page.at[0] == SelectPage.beside(at[0], 0, 1) and page.at[1] == SelectPage.beside(at[1], 1, 0), "the second pad only the second", page.at)
	await _pad(0, JOY_BUTTON_A)
	await _pad(1, JOY_BUTTON_A)
	_check(page.ready_now == [true, true] and page._begin > 0.0, "both are ready")
	for i in 2:
		Controls.give(i, -1)
	var chosen := page.at.map(func(n: int) -> String: return Roster.all()[n]["id"])
	await _step(int(SelectPage.READY * 60.0) + 60)
	_check(current_scene.name == "Main" and current_scene.play == "match", "the match begins")
	_check(Settings.figures == chosen and current_scene.versus.rule["id"] == "score", "as it has been chosen", [Settings.figures, chosen])
	var f: Fight = current_scene.fight
	_check(f.player.look == Roster.look(chosen[0]) and f.opponent.look == Roster.look(chosen[1]), "with the two figures")


## A head that an opponent has: he gets the one of the player's own figure.
func _in_the_game() -> void:
	Settings.players = 1
	Settings.figures[0] = "bartek"
	change_scene_to_file("res://scenes/main.tscn")
	await _step(4)
	var f: Fight = current_scene.fight
	var face: String = Roster.look("bartek")["face"]
	_check(f.humans == 1 and f.player.look["face"] == face, "Bartek plays")
	var twins := 0
	for id: String in f._book:
		f.set_opponents([id])
		_check(f.opponent.look.get("face", "") != f.player.look["face"], "no twin: " + id)
		twins += int(f.opponent.look.is_empty())
	_check(twins >= 1, "one of them has lent his head", twins)
	current_scene.set_play("free")
	await _step(5)
	# a belt goes with every head
	f.points[0] = 46000
	await _step(50)
	var m := f.player.sprite.material as ShaderMaterial
	_check(f.player.belt.is_equal_approx(Ranks.color(2)) and m.get_shader_parameter("belt_amount") == 1.0 and m.get_shader_parameter("gi_amount") == 0.0, "orange belt on the white gi")
	_check(f.player.look["face"] == face, "and still his head")
	await _mona()


## Her own gi in the game, with the belt she has earned; the referee calls "Mint".
func _mona() -> void:
	Settings.figures[0] = "mona"
	change_scene_to_file("res://scenes/main.tscn")
	await _step(4)
	var main := current_scene
	main.set_play("levels")
	main.journey.close()
	main.campaign.begin(0, 0)
	await _step(4)
	var f: Fight = main.fight
	var m := f.player.sprite.material as ShaderMaterial
	_check(f.player.look["face"] == "mona" and f.player.gi == Roster.gi("mona") and f.voice == "bright", "Mona plays in her own gi, with her own voice")
	_check(m.get_shader_parameter("gi_amount") == 1.0 and m.get_shader_parameter("belt_amount") == 1.0 and (m.get_shader_parameter("belt") as Vector3).x > 0.9, "mint green gi, white belt")
	_check(main.campaign.mode.names[0] == "Mint", "her name in the fight", main.campaign.mode.names)
	_check(main.hud._gi(0) == Roster.gi("mona"), "her colour on the board")
	main.journey._from = "krakau"
	main.journey._dress_hero()
	_check(main.journey._hero.gi == f.player.gi and main.journey._hero.look == f.player.look, "the same figure on the map")
	main.grading.rank = 2
	main.grading._tie()
	m = f.player.sprite.material
	_check(f.player.belt.is_equal_approx(Ranks.color(2)) and m.get_shader_parameter("belt") == Vector3(Ranks.color(2).r, Ranks.color(2).g, Ranks.color(2).b) and m.get_shader_parameter("gi_amount") == 1.0, "orange belt on the mint green gi")
	f.player.drawn = not f.player.drawn
	await _step(2)
	_check(f.player._head.visible != f.player.showing_drawn() and f.player._drawn_head.has_face(f.player.look), "the other look has her, too")
