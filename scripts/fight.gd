class_name Fight
extends Node
## Two fighters against each other: hit detection, points, reactions, keeping
## the bodies apart. Runs after both fighters have moved.

## who: 0 = player, 1 = opponent; at: where the hit landed
signal scored(who: int, points: int, full: bool, technique: Dictionary, at: Vector2)

const OPPONENTS_PATH := "res://data/opponents.json"
const START_X: Array[float] = [680.0, 1240.0]
const MIN_X := 180.0
const MAX_X := 1740.0
## two standing fighters do not get closer than this (body to body: headbutt range)
const GAP := 76.0
const PUSH := 900.0

@export var player: Karateka
@export var opponent: Karateka

## both fighters are on the stage
var active := false
## The fight is running: hits count, player and computer may act. A mode stops
## it for bows and announcements.
var live := false
## the computer controls the player as well (demo)
var auto_player := false
var points: Array[int] = [0, 0]
var profile: Dictionary = {}
## anim -> entry of data/moves.json (name, half, full, ...), both movesets
var techniques: Dictionary = {}
var rules: Dictionary = {}
var reach: Dictionary = {}
var brains: Array[Brain] = []

var fighters: Array[Karateka] = []
var _profiles: Dictionary = {}
## per attacker: the running technique has already hit
var _spent: Array[bool] = [false, false]
var _were_apart := false
var _side := 1.0
var _last_x: Array[float] = [0.0, 0.0]


func setup(moves: Dictionary) -> void:
	process_priority = 10
	rules = moves["hits"]
	for id: String in moves["sets"]:
		for key: String in moves["sets"][id]["moves"]:
			var mv: Dictionary = moves["sets"][id]["moves"][key]
			if mv.has("full"):
				techniques[mv["anim"]] = mv
	_profiles = JSON.parse_string(FileAccess.get_file_as_string(OPPONENTS_PATH))["opponents"]
	fighters = [player, opponent]
	reach = HitTest.reach_table(player, techniques)
	for i in 2:
		fighters[i].move_started.connect(_on_move_started.bind(i))
		brains.append(Brain.new(fighters[i], fighters[1 - i], reach, techniques))
	set_opponent(_profiles.keys()[0])
	set_active(false)


## Colour and behaviour of an entry in data/opponents.json.
func set_opponent(id: String) -> void:
	profile = _profiles[id]
	brains[1].setup(profile["brain"])
	var c: Array = profile["gi"]
	opponent.gi = Color(c[0], c[1], c[2])


func set_active(on: bool) -> void:
	active = on
	live = false
	auto_player = false
	opponent.visible = on
	opponent.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED


func reset_points() -> void:
	points = [0, 0]


## Free fight from the starting positions, score cleared.
func restart() -> void:
	reset_points()
	place(START_X)
	go()


func go() -> void:
	live = true


## No more hits. Techniques and falls are played to their end, but whoever is
## on the ground stays there.
func stop() -> void:
	live = false
	for f in fighters:
		f.hold = false
		f.walk(0)
		f.stay_down = true


## Both have done what they were told and stand.
func both_ready() -> bool:
	return not player.busy and not opponent.busy


## Nobody is moving any more, standing or lying.
func both_settled() -> bool:
	return player.settled() and opponent.settled()


## On which side of the other one is he? 1 = right.
func side_of(who: int) -> int:
	return 1 if fighters[who].ground_x() > fighters[1 - who].ground_x() else -1


## Left and right end of his body in the picture.
func extent(who: int) -> Vector2:
	var pose := fighters[who].pose()
	var x := Vector2(INF, -INF)
	for p: String in pose:
		x = Vector2(minf(x.x, pose[p].x), maxf(x.y, pose[p].x))
	return x


## Put both on their marks, facing each other.
func place(start_x: Array, pose_name: StringName = &"idle") -> void:
	_were_apart = false
	for i in 2:
		fighters[i].min_x = MIN_X
		fighters[i].max_x = MAX_X
		fighters[i].reset_to(start_x[i], 1 if i == 0 else -1, pose_name)
		_spent[i] = false
		brains[i].reset()


func _on_move_started(_anim: StringName, i: int) -> void:
	_spent[i] = false


func _process(delta: float) -> void:
	if not active:
		return
	if live:
		# both are judged before anyone reacts, so two techniques can hit each other
		var hits: Array[Dictionary] = [_judge(0), _judge(1)]
		for i in 2:
			if not hits[i].is_empty():
				_apply(i, hits[i])
	_keep_apart(delta)
	if not live:      # may have been stopped by a hit just now
		return
	if auto_player:
		brains[0].think(delta * player.time_scale)
	brains[1].think(delta * opponent.time_scale)


## The hit that attacker `i` lands in this frame, {} for none.
func _judge(i: int) -> Dictionary:
	var a := fighters[i]
	var d := fighters[1 - i]
	if _spent[i] or not a.is_striking() or d.is_down() or not techniques.has(String(a.current)):
		return {}
	var mv: Dictionary = techniques[String(a.current)]
	var sweep: bool = mv.get("sweep", false)
	var hit := HitTest.check(a.pose(), a.strike_points(), d.pose(), sweep)
	if hit.is_empty():
		return {}
	if hit["quality"] == HitTest.HALF:
		# the first touch can be a graze although the technique is still coming in
		for next in a.strikes_to_come():
			if HitTest.check(next, a.strike_points(), d.pose(), sweep).get("quality", HitTest.MISS) == HitTest.FULL:
				return {}
		if _behind_him(a, d, hit["at"]):
			return {}
	hit["technique"] = mv
	return hit


## Has fist or foot gone past the place where he stands? Someone who leans back
## can be touched there, but he staggers upright, in front of it.
func _behind_him(a: Karateka, d: Karateka, tip: Vector2) -> bool:
	var stance := d.pose_of(&"idle", 0, Vector2(d.ground_x(), d.position.y), d.facing)
	var ahead := signf(d.ground_x() - a.ground_x())
	return (tip.x - stance["chest"].x) * ahead > HitTest.THROUGH * HitTest.RADIUS["body"]


func _apply(i: int, hit: Dictionary) -> void:
	var a := fighters[i]
	var d := fighters[1 - i]
	var mv: Dictionary = hit["technique"]      # his animation may already be a fall, if both hit at once
	_spent[i] = true
	# a technique without a half score (split kick) always counts in full
	var full: bool = hit["quality"] == HitTest.FULL or not mv.has("half")
	if not d.take_hit(_reaction(hit["zone"], full, mv, _from_behind(a, d))):
		return
	var score := int(mv["full"] if full else mv["half"])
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
	if player.is_down() or opponent.is_down() or player.height() > 20.0 or opponent.height() > 20.0:
		_were_apart = false
		return
	var gap := opponent.ground_x() - player.ground_x()
	if signf(gap) != _side and _were_apart:
		gap = _side * minf(absf(gap), 1.0)      # ran through each other within one frame
	var lack := GAP - absf(gap)
	if lack > 0.0:
		var dir := signf(gap) if gap != 0.0 else float(player.facing)
		var step := lack if _were_apart else minf(lack, PUSH * delta)
		var a := _yields(0)
		var b := _yields(1)
		var share := 0.5 if a == b else float(a < b)      # what the player gives way
		var open := step - absf(player.shove(-dir * step * share)) - absf(opponent.shove(dir * step * (1.0 - share)))
		if open > 0.01:      # someone has the edge of the stage behind him
			open -= absf(player.shove(-dir * open))
			opponent.shove(dir * open)
	gap = opponent.ground_x() - player.ground_x()
	_side = signf(gap)
	_were_apart = absf(gap) >= GAP - 1.0
	_last_x = [player.ground_x(), opponent.ground_x()]


## Who gives way: a walking fighter before a standing one, a technique last.
func _yields(i: int) -> int:
	if fighters[i].busy:
		return 2
	return 0 if absf(fighters[i].ground_x() - _last_x[i]) > 0.01 else 1
