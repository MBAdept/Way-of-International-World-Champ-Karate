extends SceneTree
## Matches between two players: the four rules of data/versus.json, both halves of
## the keyboard in the fight, the rounds, the end and the return match.
##
##   godot --headless --path . --fixed-fps 60 -s tools/tests/versus.gd

var count := 0
var fails := 0
var main: Node2D
var v: Versus
var fight: Fight


func _check(ok: bool, what: String, got: Variant = null) -> void:
	count += 1
	if not ok:
		fails += 1
		print("FAIL ", what, "" if got == null else "  (%s)" % [got])


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _send(code: Key, down: bool, side := KEY_LOCATION_UNSPECIFIED) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.location = side
	e.pressed = down
	Input.parse_input_event(e)


func _key(code: Key, side := KEY_LOCATION_UNSPECIFIED) -> void:
	for down: bool in [true, false]:
		_send(code, down, side)
		await _step(2)


## Fire until the fight runs (or the match is over).
func _until_live() -> void:
	var n := 0
	while not fight.live and v.state == Versus.State.PLAY and n < 4000:
		n += 1
		if n % 25 == 0:
			v.fire()
		await process_frame
	_check(n < 4000, "the fight begins")


## A technique lands.
func _score(who: int, points: int, full := true) -> void:
	fight.points[who] += points
	fight.scored.emit(who, points, full, {"name": "Prüftritt", "anim": "front_kick"}, Vector2(900, 500))
	await _step(2)


## The next round or the end.
func _until_next() -> void:
	var round_now := v.number
	var n := 0
	while v.state == Versus.State.PLAY and v.number == round_now and n < 6000:
		n += 1
		if n % 25 == 0:
			v.fire()
		await process_frame
	_check(n < 6000, "the round comes to an end")


func _begin(id: String, level := 4) -> void:
	v.first_level = level
	v.begin(id)
	await _until_live()


## The clock runs out.
func _time_up() -> void:
	v.mode.time_left = 0.01
	await _step(3)


func _initialize() -> void:
	Settings.path = "user://test_versus.cfg"
	Highscores.path = "user://test_versus.json"
	Prank.when = Prank.NEVER
	Settings.players = 2
	Settings.contest = "points"
	Settings.figures = ["ailsa", "modou"]
	await process_frame
	change_scene_to_file("res://scenes/main.tscn")
	await _step(3)
	main = current_scene
	v = main.versus
	fight = main.fight
	var scores := Highscores.list()
	_check(main.play == "match" and v.state == Versus.State.PLAY and v.rule["id"] == "points", "the match has begun")
	_check(main.campaign.state == Campaign.State.OFF and not main.journey.visible, "no levels, no map")
	_check(Versus.kinds().size() == 4, "four of them")
	await _keys()
	await _points()
	await _sums()
	await _last()
	await _race()
	await _mint()
	await _end()
	_check(Highscores.list() == scores and not FileAccess.file_exists(Highscores.path), "no high scores")
	print("versus: %d checks, %d FAIL" % [count, fails])
	quit(1 if fails > 0 else 0)


func _keys() -> void:
	await _begin("points")
	_check(fight.humans == 2 and fight.fighters.size() == 2 and v.mode.names == ["Weiß", "Rot"], "white against red", v.mode.names)
	var one := fight.player
	var two := fight.opponent
	_check(two.gi.r > 0.6 and two.belt.a == 0.0 and one.gi.a == 0.0, "the colours")
	var a := one.position.x
	var b := two.position.x
	_send(KEY_D, true)
	await _step(30)
	_check(one.position.x > a + 20.0 and two.position.x == b, "D: only white walks", [one.position.x - a, two.position.x - b])
	_send(KEY_D, false)
	await _step(20)
	a = one.position.x
	_send(KEY_LEFT, true)
	await _step(30)
	_check(two.position.x < b - 20.0 and one.position.x == a, "arrow: only red walks", [one.position.x - a, two.position.x - b])
	_send(KEY_LEFT, false)
	await _step(20)
	# both at the same time, each his own technique
	fight.place([500.0, 1400.0], &"idle")
	_send(KEY_D, true)
	_send(KEY_CTRL, true, KEY_LOCATION_LEFT)
	_send(KEY_LEFT, true)
	_send(KEY_UP, true)
	_send(KEY_CTRL, true, KEY_LOCATION_RIGHT)
	await _step(8)
	var t: Dictionary = main.table
	_check(String(one.current) == t["forward+fire"]["anim"] and String(two.current) == t["up_forward+fire"]["anim"], "both strike at once", [one.current, two.current])
	_send(KEY_CTRL, false, KEY_LOCATION_RIGHT)
	_send(KEY_LEFT, false)
	_send(KEY_UP, false)
	await _step(90)
	_check(one.is_holding() and not two.busy, "white still holds his, red does not", [one.current, two.current])
	_send(KEY_D, false)
	_send(KEY_CTRL, false, KEY_LOCATION_LEFT)
	await _step(60)
	# the second button
	_send(KEY_LEFT, true)
	_send(KEY_UP, true)
	_send(KEY_SHIFT, true, KEY_LOCATION_RIGHT)
	await _step(8)
	_check(String(two.current) == t["up_forward+acro"]["anim"] and not one.busy, "right Shift: red's acrobatics", [one.current, two.current])
	_send(KEY_LEFT, false)
	_send(KEY_UP, false)
	_send(KEY_SHIFT, false, KEY_LOCATION_RIGHT)
	await _step(120)
	# keys of the one-player game between the hands
	var drawn := one.drawn
	for code: Key in [KEY_G, KEY_T, KEY_K, KEY_R, KEY_V, KEY_C, KEY_B, KEY_TAB, KEY_P, KEY_1]:
		await _key(code)
	_check(one.drawn == drawn and one.time_scale == 1.0 and main.play == "match" and not main.sounds.muted and main.set_id == "two"
			and v.number == 1 and not fight.auto_player and fight.live, "the test keys do nothing here")
	# a real hit, by the second player
	fight.place([800.0, 1000.0], &"idle")
	await _step(2)
	for x in range(880, 620, -20):
		if not fight.live:
			break
		fight.place([float(x - 60), 1000.0], &"idle")
		await _step(2)
		_send(KEY_LEFT, true)
		_send(KEY_CTRL, true, KEY_LOCATION_RIGHT)
		await _step(40)
		_send(KEY_LEFT, false)
		_send(KEY_CTRL, false, KEY_LOCATION_RIGHT)
		await _step(40)
	_check(fight.points[1] > 0 and fight.points[0] == 0, "red has hit white", fight.points)


func _points() -> void:
	await _begin("points")
	var place := main.stage.title() as String
	await _score(0, 800)
	_check(v.sum_points(0) == 0.0, "the referee has to call it first")
	await _until_live()
	_check(v.sum_points(0) == 1.0 and v.number == 1, "a full point", v.points)
	await _score(1, 400, false)
	await _until_live()
	_check(v.sum_points(1) == 0.5, "half a point")
	await _score(0, 800)
	await _step(60)
	while v.mode.phase != Duel.Phase.RESULT:
		await process_frame
		v.fire()
	_check("Gesamt 2 : ½" in v.mode.banner["text"] and v.mode.banner["title"] == "Weiß gewinnt die Runde.", "the referee knows the sum", v.mode.banner)
	await _until_next()
	_check(v.number == 2 and v.state == Versus.State.PLAY, "two points: the next round")
	_check(v.points == [2.0, 0.5] and v.scores == [1600, 400], "both take along what they have; there is no bonus", [v.points, v.scores])
	await _until_live()
	_check(main.stage.title() != place or v.first_level < 0, "another place or another time of day", main.stage.title())
	_check(v.mode.cfg["title"] == "Runde 2", "round 2")
	await _time_up()
	await _until_next()
	_check(v.number == 3 and v.winner == -1, "a draw: the next round, nobody gets anything", v.points)
	# the twelfth point ends it in the middle of a round
	v.points.assign([10.0, 11.0])
	await _until_live()
	await _score(1, 800)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 1 and v.sum_points(1) == 12.0, "12 points: red has won", [v.state, v.winner, v.points])
	_check(v.number == 3, "without another round")
	# both at once
	await _begin("points")
	v.points.assign([11.5, 11.5])
	fight.points[0] += 400
	fight.points[1] += 400
	fight.scored.emit(0, 400, false, {"name": "Prüftritt", "anim": "front_kick"}, Vector2(900, 500))
	fight.scored.emit(1, 400, false, {"name": "Prüftritt", "anim": "front_kick"}, Vector2(900, 500))
	await _step(200)
	_check(v.decided() == -1, "both have 12: not decided")
	await _until_live()
	await _score(0, 400, false)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 0, "the next hit decides", [v.points, v.winner])


func _sums() -> void:
	await _begin("score")
	await _score(0, 1000)
	await _until_live()
	v.mode.time_left = 20.0
	await _score(0, 1000)
	await _until_next()
	_check(v.scores[0] == 4000 and v.number == 2, "score: with the bonus for the time left", v.scores)
	v.scores.assign([48500, 30000])
	await _until_live()
	_check(main.grading.rank == 0 and fight.player.belt.a == 0.0 and main.score() == 0, "no belt, whatever the score is")
	await _score(0, 1000)
	await _until_live()
	_check(v.state == Versus.State.PLAY, "49500 are not enough", v.sum_score(0))
	await _score(0, 600, false)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 0 and v.sum_score(0) >= 50000, "50000: won in the middle of a round", v.scores)
	# by the bonus
	await _begin("score")
	v.scores.assign([10000, 47000])
	await _score(1, 1000)
	await _until_live()
	v.mode.time_left = 15.0
	await _score(1, 1000)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 1 and v.scores[1] == 50500, "the bonus counts, too", v.scores)


func _last() -> void:
	await _begin("last", 16)
	_check(fight.fighters.size() == 3 and v.mode is VersusMelee and v.mode.names.size() == 3, "three fighters")
	var rival := fight.opponent_2
	_check(fight.profiles[1]["look"]["face"] not in [Roster.look("ailsa")["face"], Roster.look("modou")["face"]] and rival.gi != fight.opponent.gi, "the computer has a head and a colour of his own")
	var easy: Dictionary = fight.profiles[1]["brain"]
	await _score(0, 1000)
	await _score(1, 800)
	await _time_up()
	await _until_next()
	_check(v.state == Versus.State.PLAY and v.number == 2, "the computer is last: it goes on")
	await _until_live()
	_check(fight.profiles[1]["brain"] != easy and fight.opponent_2.look == rival.look, "the same opponent, but harder")
	await _score(2, 1000)
	await _time_up()
	await _until_next()
	_check(v.number == 3 and v.state == Versus.State.PLAY, "two share the last place: it goes on")
	await _until_live()
	await _score(2, 1000)
	await _score(1, 400, false)
	await _time_up()
	while v.mode.banner.get("title", "") == "":
		await process_frame
	_check(v.mode.banner["title"] == "Rot gewinnt das Spiel!" and v.mode.banner["who"] == 1, "the referee names the winner", v.mode.banner)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 1, "white is last: red wins, although the computer was first", [v.winner])
	await _begin("last", 16)
	await _score(0, 1000)
	await _score(2, 1000)
	await _time_up()
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 0 and v.number == 1, "and the other way round", v.winner)


func _race() -> void:
	await _begin("race", 30)
	await _score(1, 1000)
	await _score(2, 400, false)
	await _time_up()
	await _until_next()
	_check(v.number == 2 and v.scores == [0, 1000, 400], "everyone collects", v.scores)
	v.scores.assign([99000, 20000, 98000])
	await _until_live()
	await _score(0, 800)
	_check(fight.live, "99800: still running")
	await _score(0, 400, false)
	_check(not fight.live, "100200: over at once")
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 0, "white has won", v.scores)
	await _begin("race", 30)
	v.scores.assign([99000, 20000, 99500])
	await _score(2, 800)
	await _until_next()
	_check(v.state == Versus.State.DONE and v.winner == 2 and v.mode.names[2] == fight.profiles[1]["name"], "the computer can win it, too", v.winner)


## Mona fights in mint green on either side, and the computer never looks like her.
func _mint() -> void:
	var mint := Roster.gi("mona")
	Settings.figures = ["ailsa", "mona"]
	await _begin("points")
	_check(v.mode.names == ["Weiß", "Mint"] and fight.opponent.gi == mint and fight.opponent.white_belt and fight.player.gi.a == 0.0, "the second player in mint green", v.mode.names)
	await _score(1, 800)
	for i in 200:
		if v.mode.banner.is_empty():
			await process_frame
	_check("Mint" in v.mode.banner["title"], "the referee calls her colour", v.mode.banner)
	Settings.figures = ["mona", "mona"]
	main._wear_figure()
	await _begin("points")
	_check(v.mode.names == ["Mint", "Rot"] and fight.player.gi == mint and fight.opponent.gi.r > 0.6 and not fight.opponent.white_belt, "twice Mona: mint green against red", v.mode.names)
	var rivals := {}
	for i in 40:
		v.begin("last")
		rivals[v._rival] = true
	_check(rivals.size() > 4 and not rivals.has("tuerkis"), "nobody in a similar colour", rivals.keys())
	Settings.figures = ["ailsa", "modou"]
	main._wear_figure()
	await _begin("race", 30)
	_check(v.mode.names[0] == "Weiß" and v.mode.names[1] == "Rot" and fight.player.gi.a == 0.0 and not fight.player.white_belt and not fight.opponent.white_belt, "white and red again", v.mode.names)
	v.state = Versus.State.DONE


func _end() -> void:
	await _step(60)
	await _key(KEY_CTRL, KEY_LOCATION_RIGHT)
	_check(v.state == Versus.State.PLAY and v.number == 1 and v.scores == [0, 0, 0] and v.winner == -1, "fire: a return match", v.scores)
	await _step(10)
	# every start is at the first level of a place
	v.first_level = -1
	var starts := {}
	for i in 30:
		v.begin("points")
		starts[v._first] = true
		_check(v._first == 0 or main.campaign.place(v._first) != main.campaign.place(v._first - 1), "begins with a new place", v._first)
	_check(starts.size() > 4, "not always the same", starts.keys())
	main.set_play("levels")
	await _step(5)
	_check(v.state == Versus.State.OFF and fight.humans == 1 and main.pilots.size() == 1 and main.pilot.prefix == "kk", "one player again")
	_check(main.fight.opponent.visible and main.campaign.state != Campaign.State.OFF, "the levels")
	main.set_play("match")
	await _step(5)
	await _key(KEY_ESCAPE)
	await _step(5)
	_check(current_scene is Title and current_scene.players == 2, "Esc: title, still two players")
