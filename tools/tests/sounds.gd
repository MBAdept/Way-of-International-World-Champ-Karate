extends SceneTree
## Test of the sounds: are all files there, does every technique have its sound,
## and does it come at the right moment (loudest moment of the swing = first
## picture that can hit, shout just before it, thud = picture of the impact)?
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/sounds.gd

const TICK := 1.0 / 60.0

var main: Node
var fight: Fight
var sounds: Sounds
var me: Karateka
var foe: Karateka
var log_: Array[Dictionary] = []
var tick := 0
var fails := 0


func _initialize() -> void:
	Prank.when = Prank.NEVER
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	fight = main.fight
	sounds = main.sounds
	me = fight.player
	foe = fight.opponent
	main.set_play("free")
	main.set_process(false)
	fight.tame = true
	sounds.played.connect(func(who: int, group: String, file: String) -> void: log_.append({"tick": tick, "who": who, "group": group, "file": file}))
	sounds.seed_with(3)
	_files()
	for variant: String in Motion.names():
		fight.set_motion(variant)
		await _swings(variant)
	await _hits()
	await _rounds()
	main.set_play("free")
	sounds.toggle()
	_check(AudioServer.is_bus_mute(AudioServer.get_bus_index(Sounds.BUS)), "V switches the sounds off")
	_check(not AudioServer.is_bus_mute(AudioServer.get_bus_index(Music.BUS)), "... but not the music")
	sounds.toggle()
	print("sounds: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
	print("%s  %s" % ["ok  " if ok else "FAIL", what])


func _step(n := 1) -> void:
	for i in n:
		await process_frame
		tick += 1


func _heard(who: int, groups: Array) -> Array:
	return log_.filter(func(e: Dictionary) -> bool: return e["who"] == who and e["group"] in groups)


func _files() -> void:
	var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Sounds.FILES))
	var missing := 0
	var count := 0
	for group: String in list:
		for e: Array in list[group]:
			count += 1
			if not ResourceLoader.exists(Sounds.DIR + e[0]):
				missing += 1
	_check(missing == 0 and count > 0, "%d files in %d groups, missing: %d" % [count, list.size(), missing])
	var without: Array = me.meta["animations"].keys().filter(func(a: String) -> bool:
		return me.meta["animations"][a].has("strike") and not sounds.rules["moves"].has(a))
	_check(without.is_empty(), "every technique has sounds %s" % [without])
	var unknown := []
	for a: String in sounds.rules["moves"]:
		for k: String in ["air", "hit"]:
			var g: String = sounds.rules["moves"][a].get(k, "punch")
			if not list.has(g) or not sounds.rules["volume"].has(g):
				unknown.append(g)
	for v: String in sounds.rules["voices"]:
		for k: String in ["short", "long", "hurt", "down"]:
			if not list.has(sounds.rules["voices"][v][k]):
				unknown.append(sounds.rules["voices"][v][k])
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Fight.OPPONENTS_PATH))["opponents"]
	for o: String in book:
		if not sounds.rules["voices"].has(book[o].get("voice", "")):
			unknown.append("voice of " + o)
	_check(unknown.is_empty(), "all groups and voices are known %s" % [unknown])


## Every technique into thin air: how far is the loudest moment from the hit?
func _swings(variant: String) -> void:
	var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Sounds.FILES))
	var worst := 0.0
	var early := []
	var bad := []
	for anim: String in sounds.rules["moves"]:
		fight.place([300.0, 1700.0])
		await _step(60)
		log_.clear()
		var a := me.info(anim)
		me.play_move(anim)
		var strike := -1
		var landed := []
		while me.busy:
			if strike < 0 and a.has("strike") and me.sprite.frame >= int(a["strike"]["from"]):
				strike = tick
			if me.sprite.frame in (sounds.rules["moves"][anim].get("land", []) as Array).map(func(v: float) -> int: return int(v)) and not me.sprite.frame in landed:
				landed.append(me.sprite.frame)
			await _step()
		if a.has("strike"):
			var air := _heard(0, ["swing", "swoosh"])
			if air.size() != 1:
				bad.append(anim)
				continue
			var lead := 0.0
			for e: Array in list[air[0]["group"]]:
				if e[0] == air[0]["file"]:
					lead = e[1]
			var off: float = (air[0]["tick"] - strike) * TICK + lead
			# a technique can be faster than the swing: then it starts at once
			if air[0]["tick"] > strike - roundi(lead / TICK) + 2 and air[0]["tick"] <= strike - me_ticks(a) + 1:
				early.append("%s %+.0f ms" % [anim, off * 1000.0])
			else:
				worst = maxf(worst, absf(off))
		if _heard(0, ["land"]).size() != landed.size():
			bad.append(anim + " (landing)")
	_check(bad.is_empty(), "%s: one swing per technique, one sound per landing %s" % [variant, bad])
	_check(worst <= 0.034, "%s: swing and hit at most %.0f ms apart; starts too late to fit: %s" % [variant, worst * 1000.0, early])


func me_ticks(a: Dictionary) -> int:
	return roundi((Motion.elapsed(a, int(a["strike"]["from"])) / (Motion.TICKS if a.has("ticks") else float(a["fps"]))) / TICK)


func _hits() -> void:
	fight.set_motion(Motion.default_name())
	var pains := {}
	for reaction: String in ["hit_head", "hit_body", "fall_back", "fall_front", "fall_sweep"]:
		fight.place([300.0, 1500.0])
		await _step(30)
		foe.play_move(&"jump_kick")      # shouts for certain
		await _step(4 if reaction.begins_with("hit_") else 10)      # in the air every hit is a fall
		log_.clear()
		foe.take_hit(reaction)
		var now := tick
		var impact := -1
		while foe.busy:
			if impact < 0 and foe.info(reaction).has("impact") and foe.current == StringName(reaction) and foe.sprite.frame >= int(foe.info(reaction)["impact"]):
				impact = tick
			await _step()
		var cry := _heard(1, ["man_hurt", "man_down"])
		pains[reaction] = cry.size() == 1 and absi(cry[0]["tick"] - now - roundi(sounds.rules["shout"]["pain"] / TICK)) <= 1 and _heard(1, ["deep_short", "deep_long", "swoosh"]).is_empty()
		var thud := _heard(1, ["fall"])
		if foe.info(reaction).has("impact") or not thud.is_empty():
			pains[reaction] = pains[reaction] and thud.size() == 1 and absi(thud[0]["tick"] - impact) <= 1
	_check(pains.values().all(func(v: bool) -> bool: return v), "a cry of pain right after the hit, a thud at the impact, no shout any more: %s" % [pains])
	# full and half hits, from far to near
	var kinds := {}
	for gap in range(300, 120, -10):
		fight.place([900.0, 900.0 + gap])
		await _step(30)
		log_.clear()
		var before := fight.points[0]
		me.play_move(&"front_kick")
		await _step(40)
		var won := fight.points[0] - before
		var heard := [_heard(0, ["kick"]).size(), _heard(0, ["graze"]).size(), _heard(1, ["man_hurt"]).size(), _heard(1, ["man_down"]).size()]
		var want: Array = {0: [0, 0, 0, 0], 200: [1, 1, 1, 0], 400: [1, 1, 0, 1]}[won]
		kinds[won] = kinds.get(won, true) and heard == want
	_check(kinds.size() == 3 and kinds.values().all(func(v: bool) -> bool: return v), "miss, half and full hit sound right %s" % [kinds])
	# in a row they are not all the same
	var names := {}
	for i in 12:
		names[sounds._pick("kick")[2]] = true
	_check(names.size() >= 4, "%d different kicks in 12" % names.size())


## Gong at the start and when the time is up, in both kinds of level.
func _rounds() -> void:
	for level: int in [0, 15]:
		log_.clear()
		main.set_play("levels", level)
		main.journey.close()
		main.campaign.arrive()
		fight.tame = true
		var started := -1
		for i in 900:
			await _step()
			fight.tame = true
			if fight.live:
				started = tick
				break
		var gong := _heard(-1, ["gong"])
		_check(gong.size() == 1 and absi(gong[0]["tick"] - started) <= 1, "level %d: gong when the fight begins" % (level + 1))
		main.campaign.mode.time_left = 0.05
		await _step(10)
		_check(_heard(-1, ["gong"]).size() == 2, "level %d: gong when the time is up" % (level + 1))
