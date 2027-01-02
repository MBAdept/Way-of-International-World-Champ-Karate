class_name Brain
extends RefCounted
## Simple computer opponent. Every now and then it looks at the distance and
## decides: strike with a technique that reaches, close in, wait or step back.
## It knows the reach of its techniques (HitTest.reach_table) but not what the
## other fighter is about to do. With more than one opponent it turns to the
## one who is easiest to get at. Somersaults bring him in from far away or over
## the other one's head while that one is busy, and out of the way of a
## technique. He ducks under jump kicks or steps back from them.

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
## He can leap in while the other one is busy for at least so many ticks (1/60 s).
const OPENING := 18.0
## Hit so soon (s) after a somersault forward, he leaps in less: this share of
## the chance is left, each time.
const PUNISHED := 1.2
const LESSON := 0.3
## Evading a jump kick: from here on (px) a step back is enough.
const STEP_BACK := 385.0
## Walking towards someone who jumps, he comes this much closer (px) until the
## foot arrives. So he also heeds kicks that only reach him because of that.
const WALK_IN := 60.0
## The foot is past him after so long (s), until then he keeps stepping back.
const PASSING := 0.28
## Jumps are easy to see: he reacts to them more often than to other techniques,
## so much of the way from his caution to "always".
const SEEN := 0.25

var me: Karateka
## all the others; foe = the one he is fighting right now
var foes: Array[Karateka] = []:
	set(value):
		foes = value
		foe = value[0] if not value.is_empty() else null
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
## share of that chance that is left when the other one only has to wait for him
var surprise := 0.12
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
## seconds since his last somersault forward, and how often he has been hit for one
var _leap := INF
var _lessons := 0
## he has just let a jump kick go past
var _counter := false
var _landed := false
## fighter -> his running technique, if it has already been thought about
var _seen: Dictionary = {}


func _init(fighter: Karateka, reach_table: Dictionary, moves: Dictionary) -> void:
	me = fighter
	reach = reach_table
	techniques = moves
	me.move_started.connect(_on_move_started)


func setup(values: Dictionary) -> void:
	pause = Vector2(values.get("pause", [pause.x, pause.y])[0], values.get("pause", [pause.x, pause.y])[1])
	nerve = values.get("nerve", nerve)
	caution = values.get("caution", caution)
	flip = values.get("flip", flip)
	surprise = values.get("surprise", surprise)
	_lessons = 0


func reset() -> void:
	_opening = rng.randf() < flip * surprise * _learnt()
	# a little later or earlier after the gong, so it has to be seen, not learned
	_next = rng.randf_range(0.0, 0.35) if _opening else 0.6
	_dir = 0
	_clinch = false
	_counter = false
	_landed = false
	_leap = INF
	_seen.clear()
	foes = foes      # the first one


func think(delta: float) -> void:
	me.hold = false
	_leap += delta
	if me.busy:
		_dir = 0
		return
	_next -= delta
	if _missed_jump() and rng.randf() < nerve:
		_counter = true
		_next = 0.0
	if _next <= 0.0:
		_next = rng.randf_range(pause.x, pause.y)
		_decide()
	else:
		var from := _danger()
		if from != null and from.info(from.current).has("flight"):
			_evade_jump(from)
		elif from != null:      # away from him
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
	var counter := _counter
	_counter = false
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
	if choice != &"" and rng.randf() < nerve * (1.0 if counter else _options):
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
## on top of him. Whoever stands there and waits kicks him out of the air, so he
## mostly does it while the other one is busy, and learns when it goes wrong.
func _flip_in(dist: float, opening: bool) -> bool:
	var short := dist - float(me.info(&"somersault_forward")["end_travel"][0])      # what is missing when he lands
	var chance := 0.0
	if short > NEAR or (short < -90.0 and short > -260.0):
		chance = flip if foe.ticks_left() >= OPENING else flip * surprise
		chance = 1.0 if opening and short > NEAR else chance * _learnt()
	if rng.randf() >= chance:
		return false
	me.play_move(&"somersault_forward")
	_next = pause.x * rng.randf_range(0.3, 1.0)
	return true


func _learnt() -> float:
	return pow(LESSON, _lessons)


func _on_move_started(anim: StringName) -> void:
	if anim == &"somersault_forward":
		_leap = 0.0
	elif me.is_hurt() and _leap < PUNISHED:
		_lessons += 1
		_leap = INF


## A jump kick is coming: duck under it with a sweep, or just step back if it
## will fall short. (A somersault would take him right through the other one.)
func _evade_jump(from: Karateka) -> void:
	var gap := from.ground_x() - me.ground_x()
	var ahead := gap * me.facing >= 0.0
	_dir = 0
	_clinch = false
	_counter = true
	_next = pause.x * rng.randf_range(0.0, 0.5)
	if ahead and absf(gap) >= STEP_BACK and rng.randf() < 0.5:
		_dir = -1
		_next = maxf(pause.x, PASSING)
	else:
		me.play_move(&"leg_sweep")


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


## The one he is fighting lands from a jump kick that has hit nobody: for a
## moment he cannot do anything. True once per jump.
func _missed_jump() -> bool:
	var a := foe.info(foe.current)
	if not (foe.busy and a.has("flight") and a.has("strike")) or foe.is_down():
		_landed = false
		return false
	if _landed or foe.sprite.frame <= int(a["flight"]["to"]):
		return false
	_landed = true
	return absf(foe.ground_x() - me.ground_x()) < FAR + 60.0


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
		var dist := absf(me.ground_x() - f.ground_x())
		var near := _reaches(f, dist)
		var jump: bool = f.info(f.current).has("flight")
		if jump and not near and _dir > 0 and (f.ground_x() - me.ground_x()) * me.facing >= 0.0:
			near = _reaches(f, dist - WALK_IN)
		if near and rng.randf() < (lerpf(caution, 1.0, SEEN) if jump and caution > 0.0 else caution):
			return f
	return null


## Does the technique of that one reach him from so far away?
func _reaches(from: Karateka, dist: float) -> bool:
	var i := roundi(dist / HitTest.STEP)
	var side := "front" if (me.ground_x() - from.ground_x()) * from.facing >= 0.0 else "back"
	return i >= 0 and i < HitTest.STEPS and reach[String(from.current)][side][i] != HitTest.MISS
