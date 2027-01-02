class_name Fight
extends Node
## Two or more fighters, everyone against everyone: hit detection, points,
## reactions, keeping the bodies apart. Runs after all fighters have moved.

## who: 0 = player, 1, 2 = opponents; at: where the hit landed
signal scored(who: int, points: int, full: bool, technique: Dictionary, at: Vector2)
## The same hit, seen from the other side: who has been struck (before `scored`).
signal struck(who: int, victim: int, full: bool, at: Vector2)
## The fight begins or its time is up. soft = it goes on after a point.
signal gong(soft: bool)

const OPPONENTS_PATH := "res://data/opponents.json"
## Free fight: at a quarter and three quarters of the picture. NEAR = the marks
## used before, for comparison (key N).
const START_X: Array[float] = [480.0, 1440.0]
const START_X_NEAR: Array[float] = [680.0, 1240.0]
const MIN_X := 180.0
const MAX_X := 1740.0
## two standing fighters do not get closer than this (body to body: headbutt range)
const GAP := 76.0
const PUSH := 900.0
## from this height (px) on someone is in the air and not just lifting off or landing
const AIRBORNE := 20.0

@export var player: Karateka
@export var opponent: Karateka
## only on the stage in levels with two opponents
@export var opponent_2: Karateka

## there is a fight on the stage (not in training)
var active := false
## The fight is running: hits count, player and computer may act. A mode stops
## it for bows and announcements.
var live := false
## the opponents do nothing by themselves (practice)
var tame := false
## the computer controls the player as well (demo)
var auto_player := false
## how many of them have a player of their own, the first ones; the rest is the computer
var humans := 1
## voice of the player's figure (data/sounds.json)
var voice := "hero"
## everything per fighter: 0 = player, then the opponents
var fighters: Array[Karateka] = []
var points: Array[int] = [0, 0]
## who gets nothing any more for his hits (set by the mode, cleared with the points)
var closed: Array[int] = []
var brains: Array[Brain] = []
## the opponents' entries of data/opponents.json
var profiles: Array[Dictionary] = []
## anim -> entry of data/moves.json (name, half, full, ...), both movesets
var techniques: Dictionary = {}
var rules: Dictionary = {}
var reach: Dictionary = {}
var motion := ""
## start from the closer marks used before
var near := false

## all that exist, whether they take part or not
var _all: Array[Karateka] = []
var _all_brains: Array[Brain] = []
var _book: Dictionary = {}
## per attacker: whom the running technique has already hit
var _struck: Array[Array] = []
## per pair of fighters, see _keep_apart
var _were_apart: Dictionary = {}
var _side: Dictionary = {}
var _last_x: Array[float] = []


func setup(moves: Dictionary) -> void:
	process_priority = 10
	rules = moves["hits"]
	for id: String in moves["sets"]:
		for key: String in moves["sets"][id]["moves"]:
			var mv: Dictionary = moves["sets"][id]["moves"][key]
			if mv.has("full"):
				techniques[mv["anim"]] = mv
	for mv: Dictionary in moves["linked"]:
		techniques[mv["anim"]] = mv
	_book = JSON.parse_string(FileAccess.get_file_as_string(OPPONENTS_PATH))["opponents"]
	_all = [player, opponent, opponent_2]
	reach = HitTest.reach_table(player, techniques)
	motion = player.motion
	for i in _all.size():
		_all[i].move_started.connect(_on_move_started.bind(i))
		_all_brains.append(Brain.new(_all[i], reach, techniques))
		_struck.append([])
		_last_x.append(0.0)
	set_opponents([_book.keys()[0]])
	set_active(false)


## How everyone moves: a variant of data/motion.json. The computer has to learn
## again how far its techniques reach.
func set_motion(variant: String) -> void:
	if variant == motion:
		return
	motion = variant
	for f in _all:
		f.motion = variant
	reach.clear()      # the brains hold the same dictionary
	reach.merge(HitTest.reach_table(player, techniques))


## Who fights: entries of data/opponents.json (colour, look and behaviour) or such an
## entry itself, from left to right; none = the player has the stage for himself. An opponent with the head the player has chosen
## gets the one of the player's own figure. brain: behaviour that replaces the one of the entries.
func set_opponents(ids: Array, brain := {}) -> void:
	assert(ids.size() < _all.size())
	fighters = _all.slice(0, ids.size() + 1)
	brains = _all_brains.slice(0, fighters.size())
	profiles.clear()
	for i in ids.size():
		var profile: Dictionary = ids[i] if ids[i] is Dictionary else _book[ids[i]]
		profiles.append(profile)
		var head: Dictionary = profile.get("look", {})
		var twin: bool = i + 1 >= humans and player.look.get("face", "") == head.get("face", "-")
		fighters[i + 1].look = {} if twin else head
		fighters[i + 1].gi = profile["gi"] if profile["gi"] is Color else HeadLook.color(profile["gi"])
		fighters[i + 1].white_belt = profile.get("white_belt", false)
		brains[i + 1].setup((profile["brain"] as Dictionary).merged(brain, true))
	for i in fighters.size():
		brains[i].foes = fighters.filter(func(f: Karateka) -> bool: return f != fighters[i])
	reset_points()
	_show()


## Entry of data/opponents.json.
func entry(id: String) -> Dictionary:
	return _book[id]


func set_active(on: bool) -> void:
	active = on
	live = false
	tame = false
	auto_player = false
	humans = 1
	_show()


## Whoever does not take part is neither seen nor moved.
func _show() -> void:
	for f in _all.slice(1):
		var on: bool = active and f in fighters
		f.visible = on
		f.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


func reset_points() -> void:
	points.clear()
	closed.clear()
	for f in fighters:
		points.append(0)


## Free fight from the starting positions, score cleared.
func restart() -> void:
	reset_points()
	place(START_X_NEAR if near else START_X)
	go()


func go() -> void:
	live = true
	gong.emit(points.any(func(p: int) -> bool: return p > 0))


## The time is up: the gong, then as `stop`.
func time_over(stay_down := true) -> void:
	gong.emit(false)
	stop(stay_down)


## No more hits. Techniques and falls are played to their end. Whoever is on
## the ground stays there, or gets up as usual.
func stop(stay_down := true) -> void:
	live = false
	for f in fighters:
		f.hold = false
		f.walk(0)
		f.stay_down = stay_down


## All have done what they were told and stand.
func all_ready() -> bool:
	return fighters.all(func(f: Karateka) -> bool: return not f.busy)


## Nobody is moving any more, standing or lying.
func all_settled() -> bool:
	return fighters.all(func(f: Karateka) -> bool: return f.settled())


## Duel: on which side of the other one is he? 1 = right.
func side_of(who: int) -> int:
	return 1 if fighters[who].ground_x() > fighters[1 - who].ground_x() else -1


## Left and right end of his body in the picture.
func extent(who: int) -> Vector2:
	var pose := fighters[who].pose()
	var x := Vector2(INF, -INF)
	for p: String in pose:
		x = Vector2(minf(x.x, pose[p].x), maxf(x.y, pose[p].x))
	return x


## Everyone but `who`: left and right ends of their bodies.
func others(who: int) -> Array[Vector2]:
	var out: Array[Vector2] = []
	for i in fighters.size():
		if i != who:
			out.append(extent(i))
	return out


## Put all on their marks. The player looks right, the opponents look left.
func place(start_x: Array, pose_name: StringName = &"idle") -> void:
	_were_apart.clear()
	for i in fighters.size():
		fighters[i].min_x = MIN_X
		fighters[i].max_x = MAX_X
		fighters[i].reset_to(start_x[i], 1 if i == 0 else -1, pose_name)
		_struck[i].clear()
		brains[i].reset()


func _on_move_started(_anim: StringName, i: int) -> void:
	_struck[i].clear()


func _process(delta: float) -> void:
	if not active:
		return
	if live:
		# all are judged before anyone reacts, so two techniques can hit each other
		var hits: Array[Dictionary] = []
		for i in fighters.size():
			hits.append_array(_judge(i))
		var down := {}      # whom a technique has put down in this very moment
		for hit in hits:
			_apply(hit, down)
	_keep_apart(delta)
	if not live:      # may have been stopped by a hit just now
		return
	if tame or fighters.size() < 2:
		return
	for i in range(0 if auto_player else humans, fighters.size()):
		brains[i].think(delta * fighters[i].time_scale)


## The hits that attacker `i` lands in this frame. A technique hits one
## fighter, the one it catches best; only one with a "double" score (split
## kick) can take two.
func _judge(i: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var a := fighters[i]
	if not a.is_striking(true) or not techniques.has(String(a.current)):
		return out
	var mv: Dictionary = techniques[String(a.current)]
	var free: int = (2 if mv.has("double") else 1) - _struck[i].size()
	if free <= 0:
		return out
	for v in fighters.size():
		if v == i or v in _struck[i] or fighters[v].is_down() or not a.is_striking(_airborne(fighters[v])):
			continue
		var hit := _judge_pair(a, fighters[v], mv)
		if not hit.is_empty():
			hit.merge({"who": i, "victim": v, "technique": mv})
			out.append(hit)
	out.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x["rank"] > y["rank"])
	return out.slice(0, free)


func _airborne(f: Karateka) -> bool:
	return f.height() > AIRBORNE


func _judge_pair(a: Karateka, d: Karateka, mv: Dictionary) -> Dictionary:
	var sweep: bool = mv.get("sweep", false)
	# whoever is in the air himself cannot dodge: there the usual share is enough
	var clean: float = HitTest.CLEAN if _airborne(d) else mv.get("clean", HitTest.CLEAN)
	var hit := HitTest.check(a.pose(), a.strike_points(), d.pose(), sweep, clean)
	if hit.is_empty():
		return {}
	if hit["quality"] == HitTest.HALF:
		# the first touch can be a graze although the technique is still coming in
		if _full_to_come(a, d, sweep, clean):
			return {}
		if not sweep and _behind_him(a, d, hit["at"]):
			return {}
	return hit


## Will this technique still land cleanly? Both go on with what they are doing:
## a kick in flight and a somersault close in on each other at 2000 px/s.
func _full_to_come(a: Karateka, d: Karateka, sweep: bool, clean: float) -> bool:
	if not a.info(a.current).has("ticks"):      # moves without own timing: picture by picture
		for next in a.strikes_to_come():
			if HitTest.check(next, a.strike_points(), d.pose(), sweep, clean).get("quality", HitTest.MISS) == HitTest.FULL:
				return true
		return false
	var ticks := 1.0
	while true:
		var next := a.pose_after(ticks, true, _airborne(d))
		if next.is_empty():
			return false
		if HitTest.check(next, a.strike_points(), d.pose_after(ticks), sweep, clean).get("quality", HitTest.MISS) == HitTest.FULL:
			return true
		ticks += 1.0
	return false


## Has fist or foot gone past the place where he stands? Someone who leans back
## can be touched there, but he staggers upright, in front of it.
func _behind_him(a: Karateka, d: Karateka, tip: Vector2) -> bool:
	var stance := d.pose_of(&"idle", 0, Vector2(d.ground_x(), d.position.y), d.facing)
	var ahead := signf(d.ground_x() - a.ground_x())
	return (tip.x - stance["chest"].x) * ahead > HitTest.THROUGH * HitTest.RADIUS["body"]


func _apply(hit: Dictionary, down: Dictionary) -> void:
	var i: int = hit["who"]
	var a := fighters[i]
	var d := fighters[hit["victim"]]
	var mv: Dictionary = hit["technique"]      # his animation may already be a fall, if both hit at once
	_struck[i].append(hit["victim"])
	# a technique without a half score (split kick) always counts in full
	var full: bool = hit["quality"] == HitTest.FULL or not mv.has("half")
	if d.take_hit(_reaction(hit["zone"], full, mv, _from_behind(a, d))):
		if d.is_down():
			down[hit["victim"]] = true
	elif not down.has(hit["victim"]):      # two hit him in the same moment: both score
		return
	var stop := Motion.hit_stop(motion, full)
	if stop > 0.0:
		a.freeze(stop)
		d.freeze(stop)
	var score := 0 if i in closed else int(mv["full"] if full else mv["half"])
	struck.emit(i, hit["victim"], full, hit["at"])
	points[i] += score
	scored.emit(i, score, full, mv, hit["at"])


## Half points make him stagger, full points put him down (data/moves.json, "hits").
func _reaction(zone: String, full: bool, mv: Dictionary, behind: bool) -> StringName:
	if full and mv.has("fall"):
		return StringName(mv["fall"])
	return StringName(rules["behind" if behind else zone]["full" if full else "half"])


func _from_behind(a: Karateka, d: Karateka) -> bool:
	return (a.ground_x() - d.ground_x()) * d.looks() < 0.0


## Fighters on their feet do not walk through each other: a walking one stops at
## the other, a technique that gains ground pushes him along. Only somersaults
## and jumps get past; whoever lands on top of the other is moved apart gently.
func _keep_apart(delta: float) -> void:
	# pushing one away can bring him too close to the third, so go round twice
	for turn in 2 if fighters.size() > 2 else 1:
		for i in fighters.size():
			for j in range(i + 1, fighters.size()):
				_keep_pair_apart(i, j, delta)
	for i in fighters.size():
		_last_x[i] = fighters[i].ground_x()


func _keep_pair_apart(i: int, j: int, delta: float) -> void:
	var pair := Vector2i(i, j)
	var a := fighters[i]
	var b := fighters[j]
	if a.is_down() or b.is_down() or a.height() > 20.0 or b.height() > 20.0:
		_were_apart.erase(pair)
		return
	var gap := b.ground_x() - a.ground_x()
	var apart := _were_apart.has(pair)
	if apart and signf(gap) != _side[pair]:
		gap = _side[pair] * minf(absf(gap), 1.0)      # ran through each other within one frame
	var lack := GAP - absf(gap)
	if lack > 0.0:
		var dir := signf(gap) if gap != 0.0 else float(a.facing)
		var step := lack if apart else minf(lack, PUSH * delta)
		var ya := _yields(i)
		var yb := _yields(j)
		var share := 0.5 if ya == yb else float(ya < yb)      # what the first one gives way
		var open := step - absf(a.shove(-dir * step * share)) - absf(b.shove(dir * step * (1.0 - share)))
		if open > 0.01:      # someone has the edge of the stage behind him
			open -= absf(a.shove(-dir * open))
			b.shove(dir * open)
	gap = b.ground_x() - a.ground_x()
	_side[pair] = signf(gap)
	if absf(gap) >= GAP - 1.0:
		_were_apart[pair] = true
	else:
		_were_apart.erase(pair)


## Who gives way: a walking fighter before a standing one, a technique last.
func _yields(i: int) -> int:
	if fighters[i].busy:
		return 2
	return 0 if absf(fighters[i].ground_x() - _last_x[i]) > 0.01 else 1
