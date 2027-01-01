extends SceneTree
## Test of the two jump kicks (data/moves.json, data/motion.json, scripts/brain.gd):
## they hit only when the leg is out, not all along the flight, they have to land
## more exactly than a standing kick, a somersault can still be countered in the
## air, and the computer ducks or steps back, does not walk into a long jump,
## and punishes a miss.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/jump_kicks.gd

const JUMP := &"jump_kick"
const SPLIT := &"split_kick"

var fight: Fight
var me: Karateka
var foe: Karateka
var brain: Brain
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
	brain = fight.brains[1]
	brain.rng.seed = 3
	fight.scored.connect(func(who: int, _points: int, full: bool, mv: Dictionary, _at: Vector2) -> void:
		hits.append({"who": who, "full": full, "anim": mv["anim"]}))

	# someone who just stands there
	var ranges := {}
	for anim: StringName in [JUMP, SPLIT, &"front_kick"]:
		ranges[anim] = await _full_range(anim)
	_check(ranges[JUMP].size() * 10 <= 130 and ranges[JUMP].size() * 10 >= 90, "jump kick: full hit over %d px, %s to %s" % [ranges[JUMP].size() * 10, ranges[JUMP][0], ranges[JUMP][-1]])
	_check(ranges[SPLIT].size() <= ranges[&"front_kick"].size() and ranges[SPLIT].size() >= 3, "split kick: has to land at least as exactly as a front kick: %s, %s" % [ranges[SPLIT], ranges[&"front_kick"]])

	# he leaps himself
	var air: Array[int] = []
	for delay in 32:
		fight.place([480.0, 1440.0])
		_start(0.0)
		foe.play_move(&"somersault_forward")
		for i in delay:
			await process_frame
		me.play_move(JUMP)
		await _wait(40)
		if not hits.is_empty() and hits[0]["full"] and hits[0]["who"] == 0:
			air.append(delay)
	_check(air.size() >= 5 and air.size() <= 9 and air[-1] - air[0] == air.size() - 1, "a somersault at the gong can be countered in the air, kick after %s ticks" % [air])

	# the computer knows what is coming
	for anim: StringName in [JUMP, SPLIT]:
		var near: float = ranges[anim][0]
		var far: float = ranges[anim][-1]
		var caught := [0, 0]
		var ways := {}
		for careful in 2:
			brain.flip = 0.4
			for n in 40:
				fight.place([700.0, 700.0 + lerpf(near, far, n / 39.0)])
				_start(float(careful))
				me.play_move(anim)
				for t in 30:
					await process_frame
					if careful == 1 and t == 2:
						ways[String(foe.current)] = ways.get(String(foe.current), 0) + 1
				caught[careful] += int(hits.any(func(h: Dictionary) -> bool: return h["who"] == 0))
		_check(caught[0] >= 36, "%s: whoever does not watch out is hit: %d of 40" % [anim, caught[0]])
		_check(caught[1] <= 2, "%s: whoever does gets away: hit %d of 40, with %s" % [anim, caught[1], ways])

	# ... and does not walk into a kick that would fall short
	var ran := [0, 0]
	for careful in 2:
		for n in 20:
			fight.place([700.0, 700.0 + 430.0 + 2.0 * n])
			_start(float(careful))
			brain._dir = 1
			await _wait(1)
			me.play_move(JUMP)
			for t in 26:
				await process_frame
				if careful == 0:
					brain._dir = 1
			ran[careful] += int(hits.any(func(h: Dictionary) -> bool: return h["who"] == 0))
	_check(ran[0] >= 15 and ran[1] <= 1, "walking in: hit %d of 20, whoever watches out: %d of 20" % [ran[0], ran[1]])

	# a miss is punished
	var paid := [0, 0]
	for eager in 2:
		for n in 20:
			fight.place([700.0, 700.0 + 460.0 + 4.0 * n])      # too far away for the kick
			_start(0.0)
			brain.nerve = float(eager)
			brain.flip = 0.0
			me.play_move(JUMP)
			await _wait(45)
			paid[eager] += int(hits.any(func(h: Dictionary) -> bool: return h["who"] == 1))
	_check(paid[0] == 0 and paid[1] >= 12, "a jump kick that falls short is punished: %d of 20 (nerve 0: %d)" % [paid[1], paid[0]])

	print("jump kicks: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	fails += int(not ok)
	print("%s  %s" % ["ok  " if ok else "FAIL", what])


## The fight is on; the computer does nothing of its own but may react.
func _start(caution: float) -> void:
	fight.go()
	brain._next = 1e9
	brain.caution = caution
	hits.clear()


func _wait(ticks: int) -> void:
	for i in ticks:
		await process_frame


## Distances (px, in steps of 10) from which this technique puts him down.
func _full_range(anim: StringName) -> Array[float]:
	var out: Array[float] = []
	for d in range(150, 480, 10):
		fight.place([700.0, 700.0 + d])
		_start(0.0)
		me.play_move(anim)
		await _wait(26)
		if not hits.is_empty() and hits[0]["full"]:
			out.append(float(d))
	return out
