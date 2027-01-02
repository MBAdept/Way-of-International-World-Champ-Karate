extends SceneTree
## Test of the first bonus round, the bull run after level 6 (scripts/modes/bull_run.gd):
## when it comes, who says what, what puts the bull down, what gets over him, what does
## not, how he leaves, and that the 5000 points are given once.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/bull_run.gd

const LEVEL := 5      # level 6
## ticks before the nose is there, in the middle of each window
const AT := {"kneel_punch": 16, "front_kick": 21, "somersault_forward": 33, "somersault_backward": 21, "jump": 14, "jump_kick": 14,
		"punch_head": 14, "high_kick": 16, "flik_flak": 20, "split_kick": 14}

var fails := 0
var checks := 0
var main: Node
var camp: Campaign
var me: Karateka
var run: BullRun
var seen: Array[String] = []


func _check(ok: bool, what: String, value: Variant = "") -> void:
	checks += 1
	if not ok:
		fails += 1
		print("FAIL %s %s" % [what, value])


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _initialize() -> void:
	Prank.when = Prank.NEVER
	Settings.path = "user://test_bull.cfg"
	await process_frame
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _step(2)
	camp = main.campaign
	me = main.fighter
	main.sounds.played.connect(func(_who: int, group: String, _file: String) -> void: seen.append(group))
	await _after_level_6()
	await _knockouts()
	await _overrun()
	await _six_times()
	await _edges()
	await _by_hand()
	await _ways_out()
	await _computer()
	_own_rounds()
	print("bull_run: %s, %d checks" % ["OK" if fails == 0 else "%d errors" % fails, checks])
	main.queue_free()
	await process_frame
	quit(1 if fails > 0 else 0)


func _begin(total := 20000) -> void:
	camp.begin(LEVEL, total, true)
	run = camp.mode as BullRun
	await _step()


## On until this phase has come.
func _until(phase: BullRun.Phase, most := 1500) -> void:
	var n := 0
	while run.phase != phase and n < most:
		await process_frame
		n += 1
	_check(run.phase == phase, "phase %s" % BullRun.Phase.keys()[phase], BullRun.Phase.keys()[run.phase])


## The round is still running. (A freed object equals null.)
func _on() -> bool:
	return camp.mode != null and camp.mode == run


## Ticks until the nose reaches the player's hips.
func _ticks() -> float:
	return (run._ahead(me.ground_x()) - run._ahead(run.bull.target("nose").x)) / run.bull.speed * 60.0


## The next time he comes, do this (and look at him, or away from him for a somersault backward).
func _do(anim: String, late := 0.0) -> void:
	await _until(BullRun.Phase.RUN)
	while run.phase == BullRun.Phase.RUN and _ticks() > float(AT.get(anim, 20)) - late:
		await process_frame
	me.facing = run.bull.facing if anim in ["somersault_backward", "flik_flak"] else -run.bull.facing
	_check(me.play_move(StringName(anim)), "starts " + anim)
	while run.phase == BullRun.Phase.RUN:
		await process_frame


func _after_level_6() -> void:
	camp.begin(LEVEL, 15000)
	await _step(3)
	var music: AudioStream = main.stage.music.stream
	_check(camp.has_bonus(LEVEL) and not camp.in_bonus and main.fight.fighters.size() == 2, "level 6 itself is a duel")
	main.fight.points[0] = 2400
	camp.mode.finished.emit(true)
	await _step()
	run = camp.mode as BullRun
	_check(run != null and camp.in_bonus and camp.index == LEVEL and camp.state == Campaign.State.PLAY, "the bonus round follows at once")
	_check(camp.total == 17400 and camp.score() == 17400, "with the points of level 6", camp.score())
	_check(main.stage.current == "sevilla_abend" and main.stage.music.stream == music and not main.journey.visible, "still in Seville, the music plays on")
	_check(main.fight.fighters.size() == 1 and not main.fight.opponent.visible and not main.fight.opponent_2.visible, "he is alone")
	_check(camp.referee.visible and camp.referee.saying() == "Überlebe den Bullrun!", "the referee", camp.referee.saying())
	_check(run.banner["title"] == "Bonusrunde 1" and run.dial()["text"] == "0 / 6", "what it says", run.banner)
	_check(not main.fight.live and not run.bull.visible, "nothing to do yet")
	await _until(BullRun.Phase.BOW)
	_check(me.current == &"bow", "he bows", me.current)
	await _step(20)
	_check(not camp.referee.visible and camp.referee.saying() == "", "the referee has gone")
	await _until(BullRun.Phase.READY)
	_check(me.current == &"ready", "takes his stance", me.current)
	await _until(BullRun.Phase.WAIT)
	_check(main.fight.live, "and may move")
	seen.clear()
	await _until(BullRun.Phase.RUN)
	_check(run.bull.facing == -1 and run.bull.coming() and run.bull.position.x > 1920.0, "first he comes from the right")
	var n := 0
	while run.bull.coming():
		await process_frame
		n += 1
	_check(n >= 45 and "hoof" in seen and "snort" in seen, "one hears him before one sees him", n)
	_check(_ticks() > 50.0, "time to do something", _ticks())


func _knockouts() -> void:
	for c: Array in [["kneel_punch", false], ["front_kick", false], ["kneel_punch", true], ["front_kick", true]]:
		await _begin()
		if c[1]:      # from the left
			await _do("somersault_forward")
			_check(run.tally[0] == 1.0, "over him", run.tally)
		seen.clear()
		var from := 1 if not c[1] else -1
		await _do(c[0])
		_check(run.outcome == "knockout" and run.bull.facing == -from, "%s, from the %s" % [c[0], "right" if from > 0 else "left"], run.outcome)
		_check(run.bull.state == Bull.DOWN and run.bull.speed == 0.0, "he stops")
		_check(("punch" if c[0] == "kneel_punch" else "kick") in seen and "moan" in seen, "to be heard", seen)
		_check(not main.fight.live and run.fight.points[0] == 0, "no points yet")
		await _until(BullRun.Phase.CALL)
		_check(run.bull.move == "ko" and run.bull.ended, "he lies there")
		_check(run._ahead(me.ground_x()) > run._ahead(run.bull.point("nose").x), "in front of the player")
		_check(camp.referee.saying() == "Bonus per Knockout" and camp.referee.current == &"ref_full", "the referee", camp.referee.saying())
		_check(camp.score() == 25000 and run.banner["title"] == "+5000", "5000 points", camp.score())
		await _until(BullRun.Phase.LEAVE)
		while _on():
			if me.current == &"bow":
				seen.append("bows")
			await process_frame
		_check("bows" in seen, "he bows at the end")
		_check(camp.state == Campaign.State.TRAVEL and camp.index == 6 and camp.total == 25000 and not camp.in_bonus, "on to Krakow, once 5000 more", camp.total)
		await _step()
		_check(_bulls() == 0, "and the bull is gone")


func _overrun() -> void:
	# nothing, and everything that is not meant for it
	for anim: String in ["", "jump", "jump_kick", "split_kick", "flik_flak", "punch_head", "high_kick"]:
		await _begin()
		if anim == "":
			await _until(BullRun.Phase.RUN)
			while run.phase == BullRun.Phase.RUN:
				await process_frame
		else:
			await _do(anim)
		_check(run.phase == BullRun.Phase.TRAMPLED and run.outcome == "none" and me.is_down(), "run over: " + (anim if anim != "" else "standing"), run.outcome)
		if anim == "":
			await _nothing_for_it()
	# too early, too late, looking the other way, or the fist only held out
	for c: Array in [["kneel_punch", -14.0], ["kneel_punch", 9.0], ["somersault_forward", 18.0], ["somersault_backward", -18.0]]:
		await _begin()
		await _do(c[0], c[1])
		_check(run.outcome == "none", "%s, %+d ticks" % c, run.outcome)
	await _begin()
	await _until(BullRun.Phase.RUN)
	while _ticks() > 50.0:
		await process_frame
	me.play_move(&"kneel_punch")
	while run.phase == BullRun.Phase.RUN:
		me.hold = true
		await process_frame
	_check(run.outcome == "none", "a fist held out does not count", run.outcome)
	await _begin()
	await _until(BullRun.Phase.RUN)
	while _ticks() > 16.0:
		await process_frame
	me.facing = run.bull.facing
	me.play_move(&"kneel_punch")
	while run.phase == BullRun.Phase.RUN:
		await process_frame
	_check(run.outcome == "none", "back turned to him", run.outcome)
	_check(me.current in [&"fall_front", &"fall_back"], "falls", me.current)


func _nothing_for_it() -> void:
	_check(run.bull.get_index() > me.get_index(), "he runs over him, not behind him")
	await _until(BullRun.Phase.CALL)
	_check(run.bull.is_out(), "the bull has run on")
	_check(camp.referee.saying() == "Kein Bonus!" and camp.referee.visible, "the referee", camp.referee.saying())
	_check(camp.score() == 20000, "nothing", camp.score())
	while _on():
		await process_frame
	_check(not me.is_down() or camp.state == Campaign.State.TRAVEL, "he gets up")
	_check(camp.state == Campaign.State.TRAVEL and camp.index == 6 and camp.total == 20000, "on to Krakow all the same", [camp.index, camp.total])


func _six_times() -> void:
	for anim: String in ["somersault_forward", "somersault_backward"]:
		await _begin()
		var from := 1
		for k in 6:
			await _until(BullRun.Phase.WAIT)
			var n := 0
			while run.phase == BullRun.Phase.WAIT or run.bull.coming():
				await process_frame
				n += 1
			if k > 0:
				_check(n >= 115 and n <= 185, "%d: after 2 to 3 seconds" % k, n / 60.0)
			_check(run.bull.facing == -from, "%d: from the other side" % k)
			from = -from
			await _do(anim)
			_check(run.tally[0] == float(k + 1), "%s %d" % [anim, k + 1], run.tally)
			if run.outcome == "none":
				return
		_check(run.dial()["text"] == "6 / 6" and run.phase == BullRun.Phase.VISIT, "that was it", BullRun.Phase.keys()[run.phase])
		await _the_end()


func _the_end() -> void:
	seen.clear()
	_check(not main.fight.live and run.outcome == "survived", "nothing can happen any more")
	_check(run.bull.state == Bull.WALK and run.bull.speed < 300.0, "slowly", run.bull.speed)
	await _until(BullRun.Phase.SULK)
	var box := run.bull.extent()
	_check(run.bull.state == Bull.STAND and box.x > 0.0 and box.y < 1920.0, "all of him is in the picture", box)
	_check(absf(run.bull.point("nose").x - me.ground_x()) > 200.0, "at a distance", run.bull.point("nose").x - me.ground_x())
	_check(me.facing == -run.bull.facing, "they look at each other")
	var low := run.bull.position.y - run.bull.point("nose").y
	await _until(BullRun.Phase.TURN)
	_check("huff" in seen, "offended", seen)
	var face := run.bull.facing
	while run.phase == BullRun.Phase.TURN:
		_check(run.bull.move == "turn", "turns round", run.bull.move)
		await process_frame
	var high := run.bull.position.y - run.bull.point("nose").y
	_check(high > low + 60.0, "with his nose in the air", [low, high])
	_check(run.bull.facing == -face and run.bull.state == Bull.WALK, "and goes")
	_check(camp.referee.saying() == "Überlebensbonus 5000 Punkte" and camp.score() == 25000, "the referee", [camp.referee.saying(), camp.score()])
	while _on():
		await process_frame
	_check(camp.state == Campaign.State.TRAVEL and camp.index == 6 and camp.total == 25000, "on to Krakow", camp.total)


## He stands where the bull would like to come in: then he comes from the other side.
func _edges() -> void:
	for x: float in [200.0, 700.0, 960.0, 1300.0, 1720.0]:
		for from in [-1, 1]:
			await _begin()
			await _until(BullRun.Phase.WAIT)
			me.reset_to(x, 1)
			run.tally[0] = 6.0
			run._from = from
			run._enter(BullRun.Phase.VISIT)
			await _until(BullRun.Phase.SULK)
			var gap := absf(run.bull.point("nose").x - me.ground_x())
			_check(gap > 250.0, "room between them at %d" % x, gap)
			var box := run.bull.extent()
			_check(box.x > 0.0 and box.y < 1920.0, "in the picture", box)


func _key(action: String, down: bool) -> void:
	var ev := InputEventAction.new()
	ev.action = action
	ev.pressed = down
	Input.parse_input_event(ev)


## With the keys, as a player does it.
func _by_hand() -> void:
	for c: Array in [[["kk_right", "kk_fire"], 26, "knockout"], [["kk_left", "kk_down"], 21, "knockout"], [["kk_right", "kk_up", "kk_acro"], 36, ""], [["kk_right", "kk_up", "kk_fire"], 30, "none"]]:
		await _begin()
		await _until(BullRun.Phase.RUN)
		while _ticks() > c[1]:
			await process_frame
		for a: String in c[0]:
			_key(a, true)
		await _step(8)
		for a: String in c[0]:
			_key(a, false)
		while run.phase == BullRun.Phase.RUN:
			await process_frame
		_check(run.outcome == c[2], "with the keys %s" % [c[0]], [run.outcome, me.current])


func _tap(code: Key) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = code
		ev.keycode = code
		ev.pressed = down
		Input.parse_input_event(ev)
		await _step(2)


func _ways_out() -> void:
	# fire goes on, but not in the first moment
	await _begin()
	camp.fire()
	await _step(2)
	_check(run.phase == BullRun.Phase.INTRO, "fire in the first moment does not count")
	await _step(30)
	camp.fire()
	await _step(2)
	_check(run.phase == BullRun.Phase.BOW, "fire: on")
	# R in the middle of it, even after the bonus has been given
	await _do("somersault_forward")
	await _do("kneel_punch")
	await _until(BullRun.Phase.CALL)
	_check(camp.score() == 25000, "has it", camp.score())
	await _tap(KEY_R)
	_check(camp.in_bonus and camp.mode != run and camp.total == 20000 and camp.score() == 20000, "R: the round again, without the bonus", camp.score())
	run = camp.mode as BullRun
	_check(run.tally[0] == 0.0 and _bulls() == 1, "from the beginning, with one bull", _bulls())
	await _tap(KEY_PAGEDOWN)
	_check(not camp.in_bonus and camp.index == LEVEL and camp.mode is Duel and camp.total == 20000, "page down: level 6")
	_check(_bulls() == 0 and main.fight.fighters.size() == 2 and main.fight.opponent.visible, "no bull, but an opponent")
	await _tap(KEY_PAGEUP)
	_check(camp.in_bonus and camp.mode is BullRun, "page up: the bonus round")
	await _tap(KEY_PAGEUP)
	_check(camp.index == 6 and not camp.in_bonus, "page up again: level 7", camp.index)
	if camp.state == Campaign.State.TRAVEL:
		main.journey.close()
		camp.arrive()
	await _step(2)
	_check(camp.mode is Duel and main.stage.current == "krakau_tag" and _bulls() == 0, "in Krakow")
	_check(me.min_x == Fight.MIN_X and me.max_x == Fight.MAX_X, "the usual room again", [me.min_x, me.max_x])
	# away to the free fight and back
	await _begin()
	await _until(BullRun.Phase.RUN)
	main.set_play("free")
	await _step(2)
	_check(_bulls() == 0 and main.fight.live and main.fight.fighters.size() == 2, "free fight without a bull")
	main.set_play("levels")
	await _step(2)


func _bulls() -> int:
	return main.get_children().filter(func(n: Node) -> bool: return n is Bull and not n.is_queued_for_deletion()).size()


## The demo does not get stuck here, and mostly gets its bonus.
func _computer() -> void:
	var got := {"knockout": 0, "survived": 0, "none": 0}
	for k in 14:
		await _begin(0)
		main.fight.auto_player = true
		run.rng.seed = k
		var n := 0
		while _on() and n < 4000:
			if run.outcome != "" and run.phase == BullRun.Phase.CALL:
				got[run.outcome] += 1
				break
			await process_frame
			n += 1
	_check(got["knockout"] + got["survived"] >= 13 and got["knockout"] > 1 and got["survived"] > 1, "the computer", got)
	_check(camp.helped, "but that does not count as the player's own")
	main.fight.auto_player = false


## Everybody has this round; a figure can get one of its own in data/levels.json.
func _own_rounds() -> void:
	var old: String = Settings.figures[0]
	var normal := camp.bonus_round(LEVEL)
	Settings.figures[0] = "mona"
	_check(camp.bonus_round(LEVEL)["script"] == normal["script"], "Mona too, for the time being")
	camp.levels[LEVEL]["bonus"]["mona"] = "duel"
	camp._data["modes"]["duel"]["title"] = "Bonusrunde %d"
	_check(camp.bonus_round(LEVEL)["script"] != normal["script"], "until there is another one for her")
	Settings.figures[0] = old
	_check(camp.bonus_round(LEVEL)["script"] == normal["script"], "the others keep this one")
