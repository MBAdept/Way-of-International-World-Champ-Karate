extends SceneTree
## Test of Mona's own bonus round after level 6 (scripts/modes/bull_friend.gd): it
## begins like everybody else's, but the bull knows her, leaves, comes back with a
## flower and gives it to her. No points, whatever the player does meanwhile.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/bull_friend.gd

const LEVEL := 5      # level 6
const HERS := "Keinem Tier wurde bei der Entwicklung dieses Spiels geschadet."
const HIS := "Tierliebe ist der beste Bonus hier."

var fails := 0
var checks := 0
var main: Node
var camp: Campaign
var me: Karateka
var run: BullFriend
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
	Settings.path = "user://test_friend.cfg"
	await process_frame
	Settings.figures[0] = "mona"
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await _step(2)
	camp = main.campaign
	me = main.fighter
	main.sounds.played.connect(func(_who: int, group: String, _file: String) -> void: seen.append(group))
	_who_gets_it()
	await _the_story()
	await _whatever_she_does()
	await _ways_out()
	await _slowly()
	print("bull_friend: %s, %d checks" % ["OK" if fails == 0 else "%d errors" % fails, checks])
	main.queue_free()
	await process_frame
	quit(1 if fails > 0 else 0)


func _begin(total := 20000) -> void:
	camp.begin(LEVEL, total, true)
	run = camp.mode as BullFriend
	await _step()


## The round is still running. (A freed object equals null.)
func _on() -> bool:
	return camp.mode != null and camp.mode == run


func _until(act: BullFriend.Act, most := 1500) -> int:
	var n := 0
	while _on() and run.act < act and n < most:
		await process_frame
		n += 1
	_check(_on() and run.act == act, "act %s" % BullFriend.Act.keys()[act])
	return n


func _who_gets_it() -> void:
	var words: Dictionary = camp.bonus_round(LEVEL)["texts"]
	_check(camp.bonus_round(LEVEL)["script"].ends_with("bull_friend.gd"), "Mona has her own round")
	for id: String in Roster.all().map(func(f: Dictionary) -> String: return f["id"]):
		if id == "mona":
			continue
		Settings.figures[0] = id
		_check(camp.bonus_round(LEVEL)["script"].ends_with("bull_run.gd"), "%s has the usual one" % id)
		_check(camp.bonus_round(LEVEL)["texts"]["begin"] == words["begin"] and camp.bonus_round(LEVEL)["texts"]["rules"] == words["rules"], "the same words at the beginning")
	Settings.figures[0] = "mona"


func _the_story() -> void:
	# level 6 has been won
	camp.begin(LEVEL, 15000)
	await _step(3)
	main.fight.points[0] = 2400
	camp.mode.finished.emit(true)
	await _step()
	run = camp.mode as BullFriend
	_check(run != null and camp.in_bonus and camp.total == 17400, "follows after level 6", camp.total)
	_check(camp.referee.saying() == "Überlebe den Bullrun!" and run.banner["title"] == "Bonusrunde 1" and run.dial()["text"] == "0 / 6", "nobody notices anything yet")
	while run.phase != BullRun.Phase.RUN:
		await process_frame
	_check(main.fight.live and run.bull.facing == -1 and run.bull.coming(), "he comes from the right, and she may move")
	_check(run.bull.speed == float(camp.rules("bull_run")["speed"]), "as fast as with the others")
	await _until(BullFriend.Act.BRAKES)
	_check(not main.fight.live and run.bull.move == "brake", "he brakes at once")
	await _until(BullFriend.Act.WONDERS)
	var box := run.bull.extent()
	_check(run.bull.speed == 0.0 and box.x > me.ground_x() + 250.0 and box.y < 1920.0, "stands before her, all of him in the picture", box)
	_check("skid" in seen and "moo_ask" in seen, "to be heard", seen)
	_check(run.dial()["text"] == "" and run.dial()["heart"], "nothing is counted any more")
	await _until(BullFriend.Act.TURNS)
	_check(me.rest == &"stand", "she is not in her stance any more")
	await _until(BullFriend.Act.GOES)
	_check(run.bull.facing == 1 and run.bull.move == "amble" and not run.flower.visible, "goes back to where he came from")
	_check(run.saying() == "", "she waits")
	await _until(BullFriend.Act.SPEAKS)
	_check(run.bull.is_out() and run.saying() == HERS, "he has gone, she speaks", run.saying())
	var n := await _until(BullFriend.Act.BRINGS)
	_check(absi(n - 180) <= 2, "after three seconds", n)
	_check(run.bull.facing == -1 and run.flower.visible and run.hearts.count() == 0, "he comes back with a flower")
	var near := 0.0
	while run.act == BullFriend.Act.BRINGS:
		near = maxf(near, run.flower.position.distance_to(run.bull.point("lips")))
		await process_frame
	_check(near < 25.0, "in his mouth", near)
	_check(run.saying() == "", "she has finished")
	_check(run.bull.point("nose").x > me.ground_x() + 90.0, "he does not run into her", run.bull.point("nose").x - me.ground_x())
	seen.clear()
	await _until(BullFriend.Act.GIVES)
	_check(me.current == &"kneel_punch" and me.is_holding(), "she kneels and holds her hand out")
	_check(run.flower.position.distance_to(me.point("fist_L")) < 16.0, "right where the flower is", run.flower.position - me.point("fist_L"))
	_check(seen.all(func(s: String) -> bool: return s in ["pop", "burst", "moo"]), "no shout, no blow", seen)
	_check(run.hearts.count() > 0 and "pop" in seen, "hearts over his head", run.hearts.count())
	_check(run.hearts._all.all(func(h: Dictionary) -> bool: return h["at"].y < run.bull.point("poll").y), "over his head")
	await _until(BullFriend.Act.GLAD)
	_check(run.flower.position.is_equal_approx(me.point("fist_L")), "now it is hers")
	while run.phase != BullRun.Phase.CALL:
		await process_frame
	_check(camp.referee.saying() == HIS and camp.referee.visible and camp.referee.current == &"ref_stand", "the referee", camp.referee.saying())
	_check(run.banner.is_empty() and camp.score() == 17400, "no points", camp.score())
	var bows := false
	while _on():
		bows = bows or me.current == &"bow"
		_check(run.flower.position.distance_to(me.point("fist_L")) < 26.0, "she keeps the flower")
		await process_frame
	_check(bows, "she bows to him")
	_check(camp.state == Campaign.State.TRAVEL and camp.index == 6 and camp.total == 17400, "on to Krakow", [camp.index, camp.total])
	_check(_left_over() == 0, "nothing is left over", _left_over())


## What belongs to this round only.
func _left_over() -> int:
	return me.get_parent().get_children().filter(func(n: Node) -> bool: return (n is Bull or n is Flower or n is Hearts or n is Balloon) and not n.is_queued_for_deletion()).size()


## She may run at him, kick, jump or turn away: he never touches her, and the story
## goes on all the same.
func _whatever_she_does() -> void:
	for c: Array in [["somersault_forward", 1, 2], ["somersault_forward", -1, 2], ["front_kick", 1, 1], ["jump_kick", 1, 3], ["flik_flak", 1, 2], ["walk", 1, 1], ["walk", -1, 1], ["jump", 1, 2], ["turn_high_kick", 1, 1]]:
		await _begin()
		while run.phase != BullRun.Phase.WAIT:
			await process_frame
		me.facing = c[1]
		var closest := INF
		var done := 0
		while _on() and run.phase <= BullRun.Phase.RUN:
			if main.fight.live and c[0] == "walk":
				me.walk(1)
			elif main.fight.live and not me.busy and done < c[2]:
				me.play_move(StringName(c[0]))
				done += 1
			if run.act < BullFriend.Act.BRINGS and run.bull.state != Bull.AWAY:
				closest = minf(closest, run.bull.extent().x - me.ground_x())
			if run.act == BullFriend.Act.GIVES and run._hers == 0.0:
				_check(run.flower.position.distance_to(me.point("fist_L")) < 16.0, "%s: gets the flower" % [c], run.flower.position - me.point("fist_L"))
			await process_frame
		_check(closest > 150.0, "%s: he stops in time" % [c], closest)
		_check(_on() and run.phase == BullRun.Phase.CALL and camp.score() == 20000, "%s: no points" % [c], camp.score())
		_check(run.bull.extent().y < 1920.0 and me.facing == 1, "%s: he stands in the picture" % [c], run.bull.extent())


func _tap(code: Key) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = code
		ev.keycode = code
		ev.pressed = down
		Input.parse_input_event(ev)
		await _step(2)


func _ways_out() -> void:
	await _begin()
	await _until(BullFriend.Act.GIVES)
	await _tap(KEY_R)
	_check(camp.in_bonus and not _on() and camp.total == 20000, "R: once more")
	run = camp.mode as BullFriend
	_check(run.act == BullFriend.Act.COMES and run.cfg["win_at"] == 6 and not run.flower.visible and _left_over() == 4, "from the beginning", _left_over())
	await _until(BullFriend.Act.SPEAKS)
	await _tap(KEY_PAGEUP)
	_check(camp.index == 6 and not camp.in_bonus and _left_over() == 0, "page up: level 7", _left_over())
	if camp.state == Campaign.State.TRAVEL:
		main.journey.close()
		camp.arrive()
	await _step(2)
	_check(camp.mode is Duel and me.min_x == Fight.MIN_X and me.max_x == Fight.MAX_X, "the usual room again", [me.min_x, me.max_x])
	# the computer plays
	await _begin()
	main.fight.auto_player = true
	var n := 0
	while _on() and n < 3000:
		await process_frame
		n += 1
	main.fight.auto_player = false
	_check(camp.state == Campaign.State.TRAVEL and camp.total == 20000, "the demo goes on, too", n)


## In slow motion everything takes longer, and nothing else changes.
func _slowly() -> void:
	await _begin()
	me.time_scale = 0.5
	var n := await _until(BullFriend.Act.SPEAKS, 3000)
	n = await _until(BullFriend.Act.BRINGS)
	_check(absi(n - 360) <= 3, "slow motion: twice the time", n)
	await _until(BullFriend.Act.GIVES)
	_check(run.flower.position.distance_to(me.point("fist_L")) < 16.0, "slow motion: the flower", run.flower.position - me.point("fist_L"))
	me.time_scale = 1.0
