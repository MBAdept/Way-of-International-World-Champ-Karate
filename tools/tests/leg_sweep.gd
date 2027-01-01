extends SceneTree
## Test of the leg sweep (scripts/hit_test.gd, data/moves.json): foot against
## foot. The nearer foot of the other one is a full hit, the one behind it a half
## one, in between the leg goes through. Whoever stands on one leg always falls.
## And: the jump kick lands at the chin and passes above the sweep.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/leg_sweep.gd

const SWEEP := &"leg_sweep"

var fight: Fight
var me: Karateka
var foe: Karateka
var hits: Array[Dictionary] = []
var fails := 0


func _initialize() -> void:
	Prank.when = Prank.NEVER
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	fight = main.fight
	main.set_play("free")
	main.set_process(false)
	me = fight.player
	foe = fight.opponent
	fight.scored.connect(func(who: int, _points: int, full: bool, mv: Dictionary, at: Vector2) -> void:
		hits.append({"who": who, "full": full, "anim": mv["anim"], "high": foe.position.y - at.y, "foe": foe.current}))

	# the lead leg, flat along the ground, head and trunk low
	var end: int = me.info(SWEEP)["strike"]["to"]
	var p := me.pose_of(SWEEP, end, Vector2.ZERO, 1)
	_check(me.info(SWEEP)["strike"]["points"] == ["ball_L"], "the lead leg sweeps")
	_check(absf(p["ball_L"].y) < 30.0 and absf(p["knee_L"].y) < 50.0, "flat: foot %d px, knee %d px high" % [-p["ball_L"].y, -p["knee_L"].y])
	_check(-p["head"].y < 80.0 and -p["chest"].y < 80.0, "head %d px, chest %d px high" % [-p["head"].y, -p["chest"].y])
	_check(absf(p["fist_L"].y) < 20.0 and absf(p["fist_R"].y) < 20.0, "both fists on the ground")

	for face in [-1, 1]:      # he looks at the sweep, or away from it
		var row := ""
		for d in range(60, 400, 10):
			row += await _sweep_at(float(d), face)
		print("      %s, 60 to 390 px: %s" % ["looks at him" if face < 0 else "looks away", row])
		var near := row.rfind("F") * 10 + 60
		_check(row.count("F") >= 3 and row.count("F") <= 9 and "F".repeat(row.count("F")) in row, "a full hit over %d px, up to %d" % [row.count("F") * 10, near])
		_check(row.find("h") < row.find("F") and "." in row.substr(row.find("h"), row.find("F") - row.find("h")), "closer: first nothing, then the foot behind for half a point")

	# standing on one leg
	for d in [150.0, 200.0, 240.0]:
		fight.place([700.0, 700.0 + d])
		_start()
		foe.play_move(&"high_kick")
		foe.hold = true
		for i in 14:
			await process_frame
		hits.clear()
		var stands := foe.pose()
		var foot: float = minf(absf(stands["heel_R"].x - me.ground_x()), absf(stands["heel_L"].x - me.ground_x()) if stands["heel_L"].y > foe.position.y - 30.0 else INF)
		if foot < 170.0 or foot > 230.0:
			continue
		me.play_move(SWEEP)
		await _wait(24)
		_check(hits.any(func(h: Dictionary) -> bool: return h["who"] == 0 and h["full"]), "on one leg: full, foot %d px away" % foot)
	foe.hold = false

	# the jump kick: at the chin of someone who stands, above someone who sweeps
	var chin := 290.0
	for d in [330.0, 360.0, 390.0]:
		fight.place([700.0, 700.0 + d])
		_start()
		me.play_move(&"jump_kick")
		await _wait(30)
		_check(hits.size() == 1 and absf(hits[0]["high"] - chin) <= 15.0, "jump kick from %d px lands %d px high (chin %d)" % [d, hits[0]["high"] if hits else 0, chin])
		fight.place([700.0, 700.0 + d])
		_start()
		me.play_move(&"jump_kick")
		await _wait(3)
		foe.play_move(SWEEP)
		await _wait(30)
		_check(not hits.any(func(h: Dictionary) -> bool: return h["who"] == 0), "... and passes above a sweep")

	print("leg sweep: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	fails += int(not ok)
	print("%s  %s" % ["ok  " if ok else "FAIL", what])


func _start() -> void:
	fight.go()
	var brain := fight.brains[1]
	brain._next = 1e9
	brain.caution = 0.0
	brain.nerve = 0.0
	foe.hold = false
	hits.clear()


func _wait(ticks: int) -> void:
	for i in ticks:
		await process_frame


func _sweep_at(d: float, face: int) -> String:
	fight.place([700.0, 700.0 + d])
	foe.reset_to(700.0 + d, face)
	_start()
	me.play_move(SWEEP)
	await _wait(22)
	return "." if hits.is_empty() else ("F" if hits[0]["full"] else "h")
