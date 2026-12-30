class_name Brain
extends RefCounted
## Simple computer opponent. Every now and then it looks at the distance and
## decides: strike with a technique that reaches, close in, wait or step back.
## It knows the reach of its techniques (HitTest.reach_table) but not what the
## other fighter is about to do.

## Most techniques land cleanly between these distances (px). He stops there
## when he closes in, and gets out of a clinch, where fist and foot go past.
const NEAR := 130.0
const FAR := 200.0

var me: Karateka
var foe: Karateka
var reach: Dictionary
var techniques: Dictionary
## seconds between two decisions (shortest, longest)
var pause := Vector2(0.30, 0.75)
## chance to strike when something reaches
var nerve := 0.55
## chance to back off from a technique that is coming in
var caution := 0.35
var rng := RandomNumberGenerator.new()

var _next := 0.6
var _dir := 0
## 0-1: how much there is to choose from at this distance. At long range only
## the jump kick and the sweep reach, there he rather closes in.
var _options := 1.0
var _last: StringName = &""
## he is walking backwards to get out of a clinch
var _clinch := false
var _dodged: StringName = &""


func _init(fighter: Karateka, other: Karateka, reach_table: Dictionary, moves: Dictionary) -> void:
	me = fighter
	foe = other
	reach = reach_table
	techniques = moves


func setup(values: Dictionary) -> void:
	pause = Vector2(values.get("pause", [pause.x, pause.y])[0], values.get("pause", [pause.x, pause.y])[1])
	nerve = values.get("nerve", nerve)
	caution = values.get("caution", caution)


func reset() -> void:
	_next = 0.6
	_dir = 0
	_clinch = false
	_dodged = &""


func think(delta: float) -> void:
	me.hold = false
	if me.busy:
		_dir = 0
		return
	_next -= delta
	if _next <= 0.0:
		_next = rng.randf_range(pause.x, pause.y)
		_decide()
	elif _in_danger():
		_dir = -1
	elif not foe.is_down() and _at_range():
		_dir = 0
		_next = minf(_next, pause.x)
	if not me.busy:
		me.walk(_dir)


func _decide() -> void:
	var gap := foe.ground_x() - me.ground_x()
	var dist := absf(gap)
	var ahead := gap * me.facing >= 0.0
	_dir = 0
	_clinch = dist < NEAR
	if foe.is_down():
		# give him room to get up, but stay close enough to go on
		if ahead and dist < 280.0:
			_dir = -1
		elif dist > 420.0:
			_dir = 1 if ahead else 0
		return
	var choice := _pick("front" if ahead else "back", dist)
	if not ahead:
		# he got behind: turn round, with a hit if possible
		me.play_move(choice if choice != &"" else &"turn_punch_head")
		return
	if choice != &"" and rng.randf() < nerve * _options:
		me.play_move(choice)
	elif dist > FAR:
		_dir = 1
	elif dist < NEAR:
		_dir = -1 if rng.randf() < 0.75 else 0
	elif rng.randf() < 0.4:
		_dir = -1 if rng.randf() < 0.5 else 1


## Walking has brought him to a good distance: closing in or backing out of a clinch.
func _at_range() -> bool:
	var dist := absf(foe.ground_x() - me.ground_x())
	return (_dir > 0 and dist < (NEAR + FAR) * 0.5) or (_dir < 0 and _clinch and dist > NEAR)


## A technique that reaches at this distance. Clean hits are preferred, also a
## different one than last time and those that only fit at few distances.
func _pick(side: String, dist: float) -> StringName:
	var i := roundi(dist / HitTest.STEP)
	if i >= HitTest.STEPS:
		return &""
	var names := []
	var weights := PackedFloat32Array()
	var total := 0.0
	for anim: String in reach:
		var q: int = reach[anim][side][i]
		if q == HitTest.MISS:
			continue
		var weight := (4.0 if q == HitTest.FULL else 0.5) * (0.3 if StringName(anim) == _last else 1.0)
		total += weight
		names.append(anim)
		weights.append(weight / maxf(Array(reach[anim][side]).count(HitTest.FULL), 2.0))
	if names.is_empty():
		return &""
	_options = clampf(total / 14.0, 0.0, 1.0)
	_last = names[rng.rand_weighted(weights)]
	return _last


## The other one has started a technique that will reach. Decided once per technique.
func _in_danger() -> bool:
	if not foe.busy or foe.is_down():
		_dodged = &""
		return false
	if _dodged == foe.current:
		return false
	_dodged = foe.current
	if not reach.has(String(foe.current)):
		return false
	var gap := me.ground_x() - foe.ground_x()
	var i := roundi(absf(gap) / HitTest.STEP)
	var side := "front" if gap * foe.facing >= 0.0 else "back"
	return i < HitTest.STEPS and reach[String(foe.current)][side][i] != HitTest.MISS and rng.randf() < caution
