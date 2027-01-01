extends SceneTree
## Test of the endurance mode: whoever hits the player takes the points from him,
## never below zero and never from his score; 10 points win at once; an opponent
## with 10 points collects nothing more but still takes; at the end of the time
## only more points than each of the others will do.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/endurance.gd

const FIRST := 30      # level 31

var fails := 0
var main: Node
var fight: Fight
var camp: Campaign
var f: Array[Karateka]


func check(c: bool, m: String) -> void:
	if not c:
		print("FAIL " + m)
		fails += 1


func wait(n: int) -> void:
	for i in n: await process_frame


func m() -> Endurance:
	return camp.mode as Endurance


func quiet() -> void:
	for b in fight._all_brains:
		b._next = 9999.0
		b.caution = 0.0
		b._dir = 0


func fire() -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = KEY_SPACE; ev.keycode = KEY_SPACE; ev.pressed = down
		Input.parse_input_event(ev)
		await wait(2)


func until(p: Melee.Phase, limit := 1500) -> void:
	var i := 0
	while m().phase != p and i < limit:
		await process_frame
		i += 1
	check(i < limit, "never reached %s" % Melee.Phase.keys()[p])


## Fighter `who` kicks `victim`, the third one stands far away. Returns what the
## hit was worth.
func kick(who: int, victim: int, full := true) -> void:
	quiet()
	var third := 3 - who - victim
	f[who].reset_to(700, 1)
	f[victim].reset_to(900 if full else 930, -1)
	f[third].reset_to(1600, -1)
	await wait(1)
	# only the course of the mode is tested here, so the hit is handed over as fight.gd does it
	var mv: Dictionary = fight.techniques["front_kick"]
	fight._apply({"who": who, "victim": victim, "technique": mv, "quality": HitTest.FULL if full else HitTest.HALF, "zone": "body", "at": f[victim].position + Vector2(0, -200)}, {})
	await wait(2)


func start(i := FIRST) -> void:
	camp.begin(i, 5000)
	f = fight.fighters
	await until(Melee.Phase.FIGHT)
	quiet()


func _initialize() -> void:
	Prank.when = Prank.NEVER
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await wait(2)
	fight = main.fight
	camp = main.campaign
	for i in 3:
		check(camp.level(FIRST + i)["mode"] == "endurance" and String(camp.level(FIRST + i)["stage"]).begins_with("istanbul"), "level %d" % (FIRST + 1 + i))
	var full := int(fight.techniques["front_kick"]["full"])
	var half := int(fight.techniques["front_kick"]["half"])

	# names, then the rules, both can be passed with fire
	camp.begin(FIRST, 5000)
	f = fight.fighters
	check(f.size() == 3 and m().time_left == 120.0 and m().banner["text"].count("gegen") == 2, "opening %s" % [m().banner])
	await wait(30)
	await fire()
	check(m().phase == Melee.Phase.INTRO and "10 Punkte in 120 Sekunden" == m().banner["text"] and m().banner["note"].begins_with("Wer Weiß trifft"), "rules %s" % [m().banner])
	await wait(30)
	await fire()
	check(m().phase == Melee.Phase.BOW and m().banner.is_empty(), "the rules do not go away")
	await until(Melee.Phase.FIGHT)

	# hits of the player count as always, nothing stops the fight
	await kick(0, 1)
	check(m().tally == [1.0, 0.0, 0.0] and fight.points == [full, 0, 0], "player hits %s %s" % [m().tally, fight.points])
	await kick(0, 2, false)
	check(m().tally == [1.5, 0.0, 0.0] and fight.points == [full + half, 0, 0], "player hits half %s %s" % [m().tally, fight.points])
	# the opponents hit each other: nobody loses anything
	await kick(1, 2)
	check(m().tally == [1.5, 1.0, 0.0] and m().loss.is_empty(), "opponent hits opponent %s" % [m().tally])
	# a hit on the player: half or full point, his score stays
	await kick(1, 0, false)
	check(m().tally == [1.0, 1.5, 0.0] and fight.points[0] == full + half and m().loss["text"] == "−½", "half point taken %s %s" % [m().tally, m().loss])
	await kick(2, 0)
	check(m().tally == [0.0, 1.5, 1.0] and fight.points[0] == full + half and m().loss["text"] == "−1" and camp.score() == 5000 + full + half, "full point taken %s" % [m().tally])
	# never below zero
	await wait(80)
	await kick(2, 0)
	check(m().tally == [0.0, 1.5, 2.0] and m().loss.is_empty(), "below zero %s" % [m().tally])
	m().tally[0] = 0.5
	await kick(2, 0)
	check(m().tally == [0.0, 1.5, 3.0] and m().loss["text"] == "−½", "half a point left %s" % [m().tally])
	check(m().phase == Melee.Phase.FIGHT and fight.live, "the fight goes on")

	# an opponent reaches 10: he stays, collects nothing, takes on
	m().tally.assign([6.0, 9.5, 3.0])
	var had := fight.points[1]
	await kick(1, 2)
	check(m().tally == [6.0, 10.0, 3.0] and fight.points[1] == had + full and m().is_full(1) and m().phase == Melee.Phase.FIGHT, "opponent at 10: %s" % [m().tally])
	await kick(1, 2)
	check(m().tally == [6.0, 10.0, 3.0] and fight.points[1] == had + full, "collects on %s %s" % [m().tally, fight.points])
	await kick(1, 0)
	check(m().tally == [5.0, 10.0, 3.0] and fight.points[1] == had + full, "does not take any more %s" % [m().tally])
	await kick(2, 1, false)
	check(m().tally == [5.0, 10.0, 3.5], "the third one %s" % [m().tally])
	# the player reaches 10 after him and wins all the same, at once
	m().tally[0] = 9.5
	m().time_left = 50.0
	await kick(0, 2, false)
	check(m().tally == [10.0, 10.0, 3.5] and m().phase == Melee.Phase.END and m().time_left > 49.0, "player at 10: %s %s" % [m().tally, Melee.Phase.keys()[m().phase]])
	await until(Melee.Phase.RESULT)
	check(not m().out and m().banner["who"] == 0 and m().banner["note"] == "Weiß hat 10 Punkte", "won %s" % [m().banner])
	var score := camp.score()
	while camp.index == FIRST: await process_frame
	check(camp.index == FIRST + 1 and camp.total == score, "level 32, score %d" % camp.total)

	# both hit in the same moment: the tenth point comes first
	await start()
	m().tally.assign([9.0, 4.0, 2.0])
	await wait(1)
	fight.struck.emit(0, 1, true, Vector2.ZERO)
	fight.struck.emit(1, 0, true, Vector2.ZERO)
	check(m().tally == [10.0, 4.0, 2.0], "same moment %s" % [m().tally])
	await wait(2)
	check(m().phase == Melee.Phase.END, "same moment: not won")

	# the time runs out
	for c: Array in [[[6.0, 5.5, 3.0], true, "hält durch", 0], [[6.0, 6.0, 3.0], false, "gleichauf", 0], [[6.0, 3.0, 6.0], false, "gleichauf", 0], [[6.0, 6.5, 3.0], false, "gewinnt", 1],
			[[6.0, 2.0, 10.0], false, "gewinnt", 2], [[1.0, 2.0, 3.0], false, "gewinnt", 2], [[1.0, 4.0, 4.0], false, "beide Erste", 1], [[0.0, 0.0, 0.0], false, "Alle drei", -1], [[9.5, 10.0, 10.0], false, "beide Erste", 1], [[4.0, 5.0, 4.0], false, "gewinnt", 1]]:
		await start()
		m().tally.assign(c[0])
		fight.points.assign([99999, 0, 0])      # a higher score does not help
		m().time_left = 0.05
		await until(Melee.Phase.RESULT)
		check(m().out != c[1] and String(m().banner["title"]).contains(c[2]) and m().banner["who"] == c[3] and m().banner["note"].begins_with("Die Zeit ist um"), "time up at %s: %s" % [c[0], m().banner])
		for line: String in [m().banner["title"], m().banner["text"], m().banner["note"]]:
			check(not "{" in line and not "%" in line, "text " + line)
	# lost: high scores, then level 1
	while camp.state == Campaign.State.PLAY: await process_frame
	check(camp.state == Campaign.State.LOST, "not lost")
	await wait(40)
	await fire()
	check(camp.state == Campaign.State.SCORES, "no high scores")
	check(main.page.writing, "enough points, but no name asked")
	main.page.finish()
	await wait(40)
	await fire()
	check(camp.state == Campaign.State.TRAVEL and camp.index == 0 and camp.score() == 0 and fight.closed.is_empty(), "not on the way to level 1")

	print("endurance: %s" % ("OK" if fails == 0 else "%d errors" % fails))
	quit(1 if fails > 0 else 0)
