extends SceneTree
## Test of the world map between two places: does every level have a place with all
## that belongs to it, does the map come only when the place changes, what does
## fire do there, what happens to the score, and who bows at the end of a fight?
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/journey.gd

const FILE := "user://test_journey.json"
const ORDER := ["dojo", "sevilla", "krakau", "machu_picchu", "madagaskar", "memphis", "bukhansan", "sydney", "sakkara", "bergen", "rio", "istanbul", "toronto", "namibia", "wien", "kolkata", "negril", "sumapaz"]

var main: Node
var camp: Campaign
var map: Journey
var fails := 0
var heard: Array = []


func _check(ok: bool, text: String, got: Variant = "") -> void:
	print(("ok    " if ok else "FAIL  ") + text + ("" if ok else "  " + str(got)))
	fails += 0 if ok else 1


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _press(action: String) -> void:
	for down in [true, false]:
		var ev := InputEventAction.new()
		ev.action = action
		ev.pressed = down
		Input.parse_input_event(ev)
		await _step(2)


func _key(code: Key) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = code
		ev.keycode = code
		ev.pressed = down
		Input.parse_input_event(ev)
		await _step(2)


func _initialize() -> void:
	Prank.when = Prank.NEVER
	Highscores.path = FILE
	if FileAccess.file_exists(FILE):
		DirAccess.remove_absolute(FILE)
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	camp = main.campaign
	map = main.journey
	map.heard.connect(func(what: String) -> void: heard.append(what))
	_data()
	await _start()
	await _next_place()
	await _same_place()
	await _every_trip()
	await _by_itself()
	await _other_ways_out()
	await _bows()
	print("journey: %s" % ("OK" if fails == 0 else "%d errors" % fails))
	main.queue_free()
	await process_frame
	if FileAccess.file_exists(FILE):
		DirAccess.remove_absolute(FILE)
	quit(1 if fails > 0 else 0)


func _data() -> void:
	var order: Array = []
	var missing: Array = []
	for i in camp.levels.size():
		if not map.places.has(camp.place(i)):
			missing.append(i + 1)
		elif camp.place(i) not in order:
			order.append(camp.place(i))
	_check(missing.is_empty(), "every level has a place on the map", missing)
	_check(order == ORDER, "fifteen places in this order", order)
	_check(order == map.places.keys(), "the list of places has the same order", map.places.keys())
	for id: String in map.places:
		var p: Dictionary = map.places[id]
		var words: int = (p["info"] as String).split(" ", false).size()
		var files := true
		for end: String in ["_map.png", "_card.png", "_flag.png"]:
			files = files and ResourceLoader.exists(Journey.ART + p["country"] + end)
		_check(files and words <= 20 and words >= 10, "%s: pictures, %d words" % [p["name"], words])
		var lines := map._even_lines(p["info"], 30, Journey.CARD.x - 90.0)
		_check(lines.size() <= 4 and " ".join(lines) == p["info"], "%s: fits on the card" % p["name"], lines)
		# the place lies in its country (or on its coast)
		var box := map._box(p["country"]).grow(1.0)
		_check(box.has_point(map.on_map(id)), "%s: in %s" % [p["name"], p["land"]], [box, map.on_map(id)])
		var at: Array = p["at"]
		var c: Array = map._countries[p["country"]]["card"]
		var picture: Image = (load(Journey.ART + p["country"] + "_card.png") as Texture2D).get_image()
		var x := int(c[4] + (at[0] - c[0]) * c[2])
		var y := int(c[4] + (c[1] - at[1]) * c[3])
		_check(picture.get_pixel(x, y).r > 0.3, "%s: the dot is on the land" % p["name"], picture.get_pixel(x, y).r)
	var tune: AudioStreamOggVorbis = load(map.music)
	_check(tune.loop and absf(tune.loop_offset - 32.8045) < 0.001 and tune.get_length() > 70.0, "the music goes on after the intro", [tune.loop, tune.loop_offset])


func _start() -> void:
	_check(camp.state == Campaign.State.TRAVEL and map.visible and map.to == "dojo", "a new game begins on the map", map.to)
	_check(map._from == "" and map._head == "Die Reise beginnt" and map._level == "Level 1 bis 4 · Zweikampf", "Japan", [map._head, map._level])
	_check(main.stage.music.piece == map.music, "with its own music", main.stage.music.piece)
	_check(not main.fight.live, "nobody fights meanwhile")
	await _press("kk_fire")
	_check(not map.arrived() and map.waiting(), "fire in the first moment does not count")
	await _step(40)
	await _press("kk_fire")
	_check(map.arrived() and map.waiting() and camp.state == Campaign.State.TRAVEL, "fire: everything is there at once")
	await _step(300)
	_check(map.waiting(), "it waits for the player")
	await _press("kk_fire")
	_check(not map.waiting() and camp.state == Campaign.State.TRAVEL, "fire again: on")
	await _step(int(Journey.VEIL * 60) + 2)
	_check(camp.state == Campaign.State.PLAY and camp.index == 0 and camp.score() == 0 and camp.here == "dojo", "level 1")
	_check(main.stage.music.piece.ends_with("dojo_2.ogg"), "and its music", main.stage.music.piece)
	_check(map.visible and not map.covers(), "the level appears out of the dark")
	await _step(30)
	_check(not map.visible and map.to == "" and map._lands.get_child_count() == 0, "the map is gone")


## The level is won, or the bonus round after it is over.
func _win(level: int, total: int, here: int) -> void:
	camp.begin(level - 1, total, camp.has_bonus(level - 1))
	await _step(3)
	main.fight.points[0] = here
	camp.mode.finished.emit(true)
	await process_frame


func _next_place() -> void:
	heard.clear()
	await _win(4, 45000, 2600)
	_check(camp.state == Campaign.State.TRAVEL and camp.index == 4 and map.to == "sevilla" and map._from == "dojo", "after level 4: to Sevilla", [map.to, map._from])
	_check(camp.score() == 47600, "with all his points", camp.score())
	_check(not map.covers(), "the old place gets dark first")
	_check(map._hero != null and map._hero.facing == -1 and map._hero.sprite.animation == Journey.POSE and not map._hero.sprite.is_playing(), "he flies west, in a jump kick")
	var at := map._hero.position
	await _step(int((Journey.VEIL + Journey.START + map._fly * 0.5) * 60))
	_check(map.covers() and map._hero.visible and map._hero.position.distance_to(at) > 100.0, "he is on his way")
	_check(map._hero.belt == Ranks.color(Ranks.of(47600)), "with the belt of now")
	_check(heard == ["fly"], "to be heard", heard)
	_check(main.grading.news.is_empty() and main.grading.rank < Ranks.of(47600), "a new belt is not announced behind the map")
	while not map.arrived():
		await process_frame
	await _step(3)
	_check(heard == ["fly", "land"] and not map._hero.visible and map._cloth.visible and map._card.modulate.a == 1.0, "flag and card", heard)
	_check(map.on_screen(map._b).x > Journey.CARD.x + Journey.EDGE, "the card does not hide the place")
	await _press("kk_enter")
	await _step(60)
	_check(camp.state == Campaign.State.PLAY and camp.index == 4 and camp.total == 47600 and camp.here == "sevilla", "Enter: level 5 with the same points", [camp.index, camp.total])
	_check(main.stage.music.piece.ends_with("sevilla.ogg"), "flamenco", main.stage.music.piece)
	await _step(40)
	_check(main.grading.rank == Ranks.of(47600) and not main.grading.news.is_empty(), "but now")


func _same_place() -> void:
	await _win(5, 20000, 100)
	_check(camp.state == Campaign.State.PLAY and camp.index == 5 and not map.visible, "level 6 is in the same place: no map")
	var times := 0
	for i in range(1, camp.levels.size()):
		times += int(camp.place(i) != camp.place(i - 1))
	_check(times == ORDER.size() - 1, "the place changes fourteen times", times)


func _every_trip() -> void:
	for k in range(1, ORDER.size()):
		var first := 0
		while camp.place(first) != ORDER[k]:
			first += 1
		await _win(first, 1000 * first, 0)
		_check(map.to == ORDER[k] and map._from == ORDER[k - 1] and map._been.size() == k, "level %d: %s" % [first + 1, map._level], [map.to, map._from])
		_check(absf(map._a.x - map._b.x) <= Journey.ROUND * 0.5, "the shorter way round")
		await _step(int((Journey.VEIL + 0.4) * 60))
		await _press("kk_fire")
		await _step(3)
		var spot := map.on_screen(map._b)
		var card := Rect2(map._card.position, Journey.CARD)
		_check(map.arrived() and not card.grow(40.0).has_point(spot) and Rect2(Vector2.ZERO, map.size).grow(-60.0).has_point(spot), "in full view", spot)
		_check(map.on_screen(Vector2.ZERO).y <= 0.5 and map.on_screen(Vector2(0, map._map_high)).y >= map.size.y - 0.5, "the map fills the window")
	_check(map._head == "Letzte Station" and map._level == "Level 49 bis 51 · Dreikampf", "the last one", [map._head, map._level])


func _by_itself() -> void:
	main.fight.auto_player = true
	await _win(6, 20000, 0)
	var n := 0
	while camp.state == Campaign.State.TRAVEL and n < 900:
		await process_frame
		n += 1
	main.fight.auto_player = false
	_check(camp.state == Campaign.State.PLAY and camp.index == 6 and n > 240, "if the computer plays, it goes on by itself", n)


func _other_ways_out() -> void:
	await _win(6, 20000, 0)
	await _step(40)
	await _key(KEY_PAGEUP)
	_check(camp.state == Campaign.State.PLAY and camp.index == 6, "page up on the map: this level", camp.index)
	await _step(2)
	_check(not map.visible, "without the map")
	await _win(6, 20000, 0)
	await _step(40)
	await _key(KEY_R)
	await _step(2)
	_check(camp.state == Campaign.State.PLAY and camp.index == 6 and camp.total == 20000 and not map.visible, "R on the map: this level", [camp.index, camp.total])
	await _key(KEY_R)
	_check(camp.state == Campaign.State.PLAY and not map.visible, "R in the level: no map")
	await _win(6, 20000, 0)
	await _step(40)
	await _key(KEY_K)
	await _step(2)
	_check(main.play == "free" and not map.visible and main.fight.live, "K: the free fight, no map")
	main.set_play("levels")
	_check(map.visible and map.to == "dojo" and map._from == "", "back to the levels: Japan again")
	await _step(2)


## At the end of a fight of three the winner bows, as in a duel.
func _bows() -> void:
	# level, points, who bows
	for c: Array in [[16, [3.0, 2.0, 1.0], [0]], [16, [1.0, 3.0, 2.0], [1]], [16, [3.0, 3.0, 1.0], [0, 1]], [16, [2.0, 2.0, 2.0], [0, 1, 2]], [31, [10.0, 2.0, 1.0], [0]], [31, [2.0, 1.0, 10.0], [2]]]:
		camp.begin(c[0] - 1, 5000)
		var mode := camp.mode as Melee
		while mode.phase != Melee.Phase.FIGHT:
			await process_frame
		for b in main.fight._all_brains:
			b._next = 9999.0
			b.caution = 0.0
			b._dir = 0
		mode.tally.assign(c[1])
		main.fight.points.assign([500, 500, 500])
		if c[0] == 16:
			mode.time_left = 0.05
		while mode.phase != Melee.Phase.RESULT:
			await process_frame
		await _step(30)
		await _press("kk_fire")
		var bowed := {}
		var n := 0
		var index := camp.index
		while camp.state == Campaign.State.PLAY and camp.index == index and n < 600:
			if mode.phase == Melee.Phase.LEAVE:
				for i in 3:
					if main.fight.fighters[i].current == &"bow":
						bowed[i] = true
			await process_frame
			n += 1
		var who: Array = bowed.keys()
		who.sort()
		_check(who == c[2] and n < 600, "level %d, %s: bows %s" % [c[0], c[1], c[2]], [who, n])
