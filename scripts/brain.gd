class_name Brain
extends RefCounted
## Simple computer opponent. Every now and then it looks at the distance and
## decides: strike with a technique that reaches, close in, wait or step back.
## It knows the reach of its techniques (HitTest.reach_table) but not what the
## other fighter is about to do. With more than one opponent it turns to the
## one who is easiest to get at. Somersaults bring him in from far away, over
## the other one's head or out of the way of a technique.

## Most techniques land cleanly between these distances (px). He stops there
## when he closes in, and gets out of a clinch, where fist and foot go past.
const NEAR := 130.0
const FAR := 200.0
## Choice of the opponent: how much further away (px) one may be than another
## and still be preferred, because the other one stands behind him, is lying on
## the ground or is not the one he is fighting right now.
const TURN_COST := 160.0
const DOWN_COST := 500.0
const CHANGE_COST := 60.0
const WHIM := 120.0

var me: Karateka
## all the others; foe = the one he is fighting right now
var foes: Array[Karateka] = []:
	set(value):
		foes = value
		foe = value[0]
var foe: Karateka
var reach: Dictionary
var techniques: Dictionary
## seconds between two decisions (shortest, longest)
var pause := Vector2(0.30, 0.75)
## chance to strike when something reaches
var nerve := 0.55
## chance to back off from a technique that is coming in
var caution := 0.35
## chance of a somersault where one is of use
var flip := 0.25
var rng := RandomNumberGenerator.new()

var _next := 0.6
var _dir := 0
## 0-1: how much there is to choose from at this distance. At long range only
## the jump kick and the sweep reach, there he rather closes in.
var _options := 1.0
var _last: StringName = &""
## he is walking backwards to get out of a clinch
var _clinch := false
## he starts the fight with a somersault
var _opening := false
## fighter -> his running technique, if it has already been thought about
var _seen: Dictionary = {}


func _init(fighter: Karateka, reach_table: Dictionary, moves: Dictionary) -> void:
	me = fighter
	reach = reach_table
	techniques = moves


func setup(values: Dictionary) -> void:
	pause = Vector2(values.get("pause", [pause.x, pause.y])[0], values.get("pause", [pause.x, pause.y])[1])
	nerve = values.get("nerve", nerve)
	caution = values.get("caution", caution)
	flip = values.get("flip", flip)


func reset() -> void:
	_opening = rng.randf() < flip
	# a little later or earlier after the gong, so it has to be seen, not learned
	_next = rng.randf_range(0.0, 0.35) if _opening else 0.6
	_dir = 0
	_clinch = false
	_seen.clear()
	foe = foes[0]


func think(delta: float) -> void:
	me.hold = false
	if me.busy:
		_dir = 0
		return
	_next -= delta
	if _next <= 0.0:
		_next = rng.randf_range(pause.x, pause.y)
		_decide()
	else:
		var from := _danger()
		if from != null:      # away from him
			_dir = -1 if (from.ground_x() - me.ground_x()) * me.facing >= 0.0 else 1
			if _dir < 0 and rng.randf() < flip:
				_flip_back()
		elif not foe.is_down() and _at_range():
			_dir = 0
			_next = minf(_next, pause.x)
	if not me.busy:
		me.walk(_dir)


func _decide() -> void:
	_choose_foe()
	var gap := foe.ground_x() - me.ground_x()
	var dist := absf(gap)
	var ahead := gap * me.facing >= 0.0
	var opening := _opening
	_opening = false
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
	if _flip_in(dist, opening):
		return
	if choice != &"" and rng.randf() < nerve * _options:
		me.play_move(choice)
	elif dist > FAR:
		_dir = 1
	elif dist < NEAR:
		if rng.randf() >= flip * 0.5 or not _flip_back():
			_dir = -1 if rng.randf() < 0.75 else 0
	elif rng.randf() < 0.4:
		_dir = -1 if rng.randf() < 0.5 else 1


## Closing in with a somersault: from far away he lands in front of the other
## one, from half that distance behind his back. In between he would come down
## on top of him.
func _flip_in(dist: float, opening: bool) -> bool:
	var short := dist - float(me.info(&"somersault_forward")["end_travel"][0])      # what is missing when he lands
	var chance := 0.0
	if short > NEAR:
		chance = 1.0 if opening else flip
	elif short < -90.0 and short > -260.0:
		chance = flip
	if rng.randf() >= chance:
		return false
	me.play_move(&"somersault_forward")
	_next = pause.x * rng.randf_range(0.3, 1.0)
	return true


## Out of reach with a somersault, if there is room behind him.
func _flip_back() -> bool:
	var x := me.ground_x() + me.facing * float(me.info(&"somersault_backward")["end_travel"][0])
	if x < me.min_x or x > me.max_x:
		return false
	me.play_move(&"somersault_backward")
	return true


func _choose_foe() -> void:
	if foes.size() < 2:
		return
	var best := INF
	var before := foe
	for f in foes:
		var gap := f.ground_x() - me.ground_x()
		var cost := absf(gap) + rng.randf() * WHIM
		if gap * me.facing < 0.0:
			cost += TURN_COST
		if f.is_down():
			cost += DOWN_COST
		if f != before:
			cost += CHANGE_COST
		if cost < best:
			best = cost
			foe = f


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
		if q == HitTest.MISS or techniques[anim].has("from"):      # from = only out of another technique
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


## Someone has started a technique that will reach him, and he backs off from it
## (null = no). Decided once per technique.
func _danger() -> Karateka:
	for f in foes:
		if not f.busy or f.is_down():
			_seen.erase(f)
			continue
		if _seen.get(f, &"") == f.current:
			continue
		_seen[f] = f.current
		if not reach.has(String(f.current)):
			continue
		var gap := me.ground_x() - f.ground_x()
		var i := roundi(absf(gap) / HitTest.STEP)
		var side := "front" if gap * f.facing >= 0.0 else "back"
		if i < HitTest.STEPS and reach[String(f.current)][side][i] != HitTest.MISS and rng.randf() < caution:
			return f
	return null
