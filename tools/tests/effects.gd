extends SceneTree
## Test of dust, flashes and the shaking picture: does every place have its
## ground, does the right thing happen on it, does the picture come to rest again,
## and is the fight the same with and without all this?
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/effects.gd

var main: Node
var fx: Effects
var fight: Fight
var fails := 0


func _check(ok: bool, text: String, got: Variant = "") -> void:
	print(("ok    " if ok else "FAIL  ") + text + ("" if ok else "  " + str(got)))
	fails += 0 if ok else 1


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _quiet() -> void:
	for b in fight._all_brains:
		b._next = 9999.0
		b.caution = 0.0
		b._dir = 0


## The two stand so far apart, nothing is in the air.
func _stand(gap: float, ground := "") -> void:
	if ground != "":
		main.stage.show_stage(ground)
	_quiet()
	fight.fighters[0].reset_to(800, 1)
	fight.fighters[1].reset_to(800 + gap, -1)
	fx.clear()
	await _step(2)


func _off() -> Vector2:
	return root.canvas_transform.origin


## Plays until it is over and reports what there was: the most clouds, grains,
## rings at once, the widest shaking, and the first shift that could be seen.
func _watch(n: int) -> Dictionary:
	var seen := {"clouds": 0, "grains": 0, "rings": 0, "flashes": 0, "far": 0.0, "first": Vector2.ZERO, "left": INF, "right": -INF}
	for i in n:
		await process_frame
		seen["clouds"] = maxi(seen["clouds"], fx._clouds.size())
		seen["grains"] = maxi(seen["grains"], fx._grains.size())
		seen["rings"] = maxi(seen["rings"], fx._rings.size())
		seen["flashes"] = maxi(seen["flashes"], fx._flashes.size())
		seen["far"] = maxf(seen["far"], _off().length())
		if seen["first"] == Vector2.ZERO and _off().length() > 0.5:
			seen["first"] = _off()
		for c in fx._clouds:
			if c["color"] != Effects.JACKET:
				seen["left"] = minf(seen["left"], c["at"].x)
				seen["right"] = maxf(seen["right"], c["at"].x)
	return seen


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
	Highscores.path = "user://test_effects.json"
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	fx = main.effects
	fight = main.fight
	fx.seed_with(1)
	main.set_play("free")
	_places()
	await _falls()
	await _hits()
	await _moves()
	await _slow()
	await _switch()
	await _same_fight()
	await _crowd()
	await _leave()
	print("effects: %s" % ("OK" if fails == 0 else "%d errors" % fails))
	quit(1 if fails > 0 else 0)


func _places() -> void:
	var stages: Dictionary = main.stage._data["stages"]
	var bad: Array = []
	var used := {}
	for i in main.campaign.levels.size():
		var id: String = main.campaign.level(i)["stage"]
		var ground: Dictionary = stages[id].get("floor", {})
		if not fx.rules["floors"].has(ground.get("kind", "")) or (ground["dust"] as Array).size() != 3:
			bad.append(id)
			continue
		used[ground["kind"]] = true
		main.stage.show_stage(id)
		if fx.floor_kind != ground["kind"] or not is_equal_approx(fx.dust.r, ground["dust"][0]):
			bad.append(id + " not used")
	_check(bad.is_empty(), "every level has its ground", bad)
	_check(used.size() == fx.rules["floors"].size(), "seven kinds of ground, all in use", used.keys())


func _falls() -> void:
	var much := {}
	for id: String in ["dojo_morgen", "sevilla_tag", "sakkara_tag", "bryggen_abend", "istanbul_nacht"]:
		await _stand(900.0, id)
		var f: Karateka = fight.fighters[1]
		f.take_hit(&"fall_back")
		while f.sprite.frame < int(f.info(&"fall_back")["impact"]) - 1:
			await process_frame
		_check(fx.quiet(), "%s: nothing before he hits the ground" % id)
		var seen := await _watch(30)
		much[id] = seen
		_check(seen["clouds"] > 2 and seen["far"] > 4.0 and absf(seen["first"].y) > absf(seen["first"].x), "%s: dust, and a thud downwards" % id, seen)
		var at := f.ground_x()
		_check(absf((seen["left"] + seen["right"]) * 0.5 - at) < 130.0 and seen["right"] - seen["left"] > 80.0, "%s: all along under the body" % id, [seen["left"], seen["right"], at])
		await _step(100)
		_check(fx.quiet() and _off() == Vector2.ZERO, "%s: everything settles" % id, [fx.count(), _off()])
	_check(much["sakkara_tag"]["clouds"] > much["sevilla_tag"]["clouds"] and much["sevilla_tag"]["clouds"] > much["dojo_morgen"]["clouds"], "sand more than stone, stone more than wood")
	_check(much["bryggen_abend"]["rings"] > 2 and much["bryggen_abend"]["grains"] > 20 and much["sakkara_tag"]["rings"] == 0, "the wet ground splashes")
	_check(much["sakkara_tag"]["grains"] > 20 and much["dojo_morgen"]["grains"] == 0, "sand flies, there is none on wood")


func _hits() -> void:
	# who strikes, where the picture goes first
	for who in 2:
		await _stand(205.0, "dojo_morgen")
		fight.fighters[who].play_move(&"front_kick")
		var seen := await _watch(24)
		_check(seen["flashes"] == 1 and seen["clouds"] >= 3, "a full hit flashes, dust from the jacket", seen)
		_check(seen["far"] > 7.0 and signf(seen["first"].x) == (1.0 if who == 0 else -1.0), "and shakes the picture the way the blow goes", seen)
		await _step(150)
	await _stand(266.0, "dojo_morgen")
	fight.fighters[0].play_move(&"low_kick")
	var seen := await _watch(24)
	_check(seen["flashes"] == 1 and seen["clouds"] == 0 and seen["far"] > 1.0 and seen["far"] < 5.0, "a half hit: smaller, no dust", seen)
	await _step(60)
	_check(main.hud.get_global_transform_with_canvas().origin == Vector2.ZERO and main.get_node("HudLayer").transform.origin == Vector2.ZERO, "the display on top never shakes")


func _moves() -> void:
	# the stage, the move, clouds expected
	for c: Array in [["madagaskar_tag", &"jump", true], ["madagaskar_tag", &"somersault_forward", true], ["madagaskar_tag", &"flik_flak", true], ["madagaskar_tag", &"leg_sweep", true], ["madagaskar_tag", &"punch_head", false], ["madagaskar_tag", &"bow", false]]:
		await _stand(900.0, c[0])
		fight.fighters[0].play_move(c[1])
		var seen := await _watch(70)
		_check((seen["clouds"] > 0) == c[2], "%s: %s" % [c[1], "dust" if c[2] else "no dust"], seen)
		await _step(90)
	for c: Array in [["sakkara_tag", true], ["istanbul_nacht", true], ["sevilla_tag", false], ["dojo_morgen", false]]:
		await _stand(900.0, c[0])
		Input.action_press("kk_right")
		var seen := await _watch(50)
		Input.action_release("kk_right")
		_check((seen["clouds"] > 0) == c[1] and seen["far"] == 0.0, "walking in %s: %s" % [c[0], "dust" if c[1] else "nothing"], seen)
		await _step(90)


func _slow() -> void:
	await _stand(900.0, "sakkara_tag")
	for f in fight.fighters:
		f.time_scale = 0.25
	fx._on_moment(0, fight.fighters[0], "land")
	await _step(60)
	var still := fx._clouds.size()
	for f in fight.fighters:
		f.time_scale = 1.0
	await _step(100)
	_check(still > 0 and fx.quiet(), "slow motion: the dust is slow as well", still)


func _switch() -> void:
	await _stand(205.0, "sakkara_tag")
	await _key(KEY_C)
	_check(not fx.shaking and not Settings.shake and main.note["text"] == "Bildwackeln aus", "C: the picture stays still", main.note)
	_quiet()
	fight.fighters[0].reset_to(800, 1)
	fight.fighters[1].reset_to(1005, -1)
	fight.fighters[0].play_move(&"front_kick")
	var seen := await _watch(90)
	_check(seen["far"] == 0.0 and seen["flashes"] == 1 and seen["clouds"] > 5, "flash and dust are still there", seen)
	await _key(KEY_C)
	_check(fx.shaking and Settings.shake, "C again: on")
	await _step(100)


## The computer against itself, twice the same, with and without the effects.
func _same_fight() -> void:
	var results: Array = []
	for on in [true, false]:
		main.set_play("free")
		main.stage.show_stage("sakkara_tag")
		fight.auto_player = true
		fx.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
		fx.shaking = on
		fight.restart()
		for i in fight.brains.size():      # they remember nothing of the time before
			fight.brains[i].rng.seed = 100 + i
			fight.brains[i]._last = &""
			fight.brains[i].reset()
		fx.clear()
		seed(5)
		var line: Array = []
		for i in 2400:
			await process_frame
			if i % 40 == 0:
				line.append([snappedf(fight.fighters[0].ground_x(), 0.1), snappedf(fight.fighters[1].ground_x(), 0.1), fight.points.duplicate()])
		results.append(line)
		fight.auto_player = false
	fx.process_mode = Node.PROCESS_MODE_INHERIT
	fx.shaking = true
	_check(results[0] == results[1] and results[0][-1][2].max() > 0, "the fight is the same without the effects", results[0][-1])
	fx.clear()


## Everybody falls all the time: it does not get more and more.
func _crowd() -> void:
	await _stand(900.0, "sakkara_tag")
	var most := 0
	var far := 0.0
	for i in 60:
		for f in fight.fighters:
			fx._on_moment(0, f, "fall")
			fx.hit(f.point("chest"), 1.0, true)
		await process_frame
		most = maxi(most, fx.count())
		far = maxf(far, _off().length())
	_check(most > 200 and most <= Effects.MOST, "never too much at once", most)
	_check(far <= float(fx.rules["shake"]["most"]) + 0.01, "the picture never goes far", far)
	await _step(150)
	_check(fx.quiet() and _off() == Vector2.ZERO, "and it is over soon")


func _leave() -> void:
	fx.hit(Vector2(900, 700), 1.0, true)
	await _step(1)
	var moved := _off()
	main.queue_free()
	await _step(2)
	_check(moved != Vector2.ZERO and _off() == Vector2.ZERO, "the next scene begins with the picture in its place", moved)
