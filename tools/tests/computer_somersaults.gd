extends SceneTree
## Test of the computer opponent's somersaults: does he open the fight with one
## (and not always at the same moment), can the player punish it with a jump
## kick, does he get over the player and out of the way of a technique, and
## does he leave it when there is no room or when "flip" is 0? And: he seldom
## leaps at someone who just stands there and waits, and learns from a hit.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/computer_somersaults.gd

const FORWARD := &"somersault_forward"
const BACKWARD := &"somersault_backward"
## ticks between his jump and the player's answer, middle of the window
## measured in docs/salto_sprungtritt.md
const ANSWER := 13

var fight: Fight
var me: Karateka
var foe: Karateka
var brain: Brain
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
	brain.rng.seed = 5
	fight.auto_player = false

	var starts := {}
	var full := 0
	var hits := [0]
	fight.scored.connect(func(who: int, points: int, _full: bool, _mv: Dictionary, _at: Vector2) -> void:
		if who == 0 and points >= 1000: hits[0] += 1)
	brain.flip = 1.0
	brain.surprise = 1.0
	for n in 20:
		brain.setup({})      # forget the last hit
		var t := await _wait_for(FORWARD, 480.0, 1440.0, 40)
		starts[t] = true
		if t < 0:
			continue
		hits[0] = 0
		for i in ANSWER:
			await process_frame
		me.play_move(&"jump_kick")
		for i in 40:
			await process_frame
		full += hits[0]
	_check(not starts.has(-1) and starts.size() >= 8, "opens with a somersault, start in ticks after the gong: %s" % [starts.keys()])
	_check(full == 20, "a jump kick %d ticks later is a full hit: %d of 20" % [ANSWER, full])

	var over := 0
	brain.setup({})
	for n in 20:
		if await _wait_for(FORWARD, 700.0, 700.0 + 340.0, 60) >= 0:
			while foe.busy:
				await process_frame
			over += int(foe.ground_x() < me.ground_x())
	_check(over == 20, "from 1.70 m he lands behind the player: %d of 20" % over)

	var seldom := [0, 0]
	for waiting in 2:      # 0 = as the opponents are, 1 = after two hits
		brain.setup({"flip": 0.45, "surprise": Brain.new(foe, brain.reach, brain.techniques).surprise})
		brain._lessons = 2 * waiting
		for n in 40:
			seldom[waiting] += int(await _wait_for(FORWARD, 480.0, 1440.0, 90) >= 0)
	_check(seldom[0] >= 1 and seldom[0] <= 12, "he seldom leaps at someone who waits for him: %d of 40" % seldom[0])
	_check(seldom[1] <= 2, "... and hardly ever after two hits: %d of 40" % seldom[1])
	brain.setup({"flip": 1.0, "surprise": 1.0})
	await _wait_for(FORWARD, 480.0, 1440.0, 40)
	for i in ANSWER:
		await process_frame
	me.play_move(&"jump_kick")
	for i in 40:
		await process_frame
	_check(brain._lessons == 1, "a hit out of the air is a lesson")

	brain.caution = 1.0
	_check(await _escapes(900.0) == 20, "backwards out of the way of a kick")
	_check(await _escapes(foe.max_x - 40.0) == 0, "... but not with the edge of the stage behind him")
	brain.caution = 0.0
	brain.flip = 0.0
	var any := 0
	for n in 10:
		any += int(await _wait_for(FORWARD, 480.0, 1440.0, 90) >= 0)
	_check(any == 0, "none with flip = 0")
	print("computer somersaults: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	fails += int(not ok)
	print("%s  %s" % ["ok  " if ok else "FAIL", what])


## Both on their marks: ticks until he does this move, -1 = not in time.
func _wait_for(anim: StringName, x: float, foe_x: float, ticks: int) -> int:
	fight.place([x, foe_x])
	for t in ticks:
		await process_frame
		if foe.current == anim:
			return t
	return -1


## How often in 20 tries he answers a front kick with a somersault backwards.
func _escapes(foe_x: float) -> int:
	var n := 0
	for i in 20:
		fight.place([foe_x - 210.0, foe_x])
		brain._next = 9999.0      # nothing of his own
		await process_frame
		me.play_move(&"front_kick")
		for t in 5:
			await process_frame
		n += int(foe.current == BACKWARD)
	return n
