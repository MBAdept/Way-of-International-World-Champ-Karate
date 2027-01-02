class_name BullRun
extends GameMode
## Bonus round: a little bull runs at the player, from the right at first. A punch
## from one knee on his nose or a front kick at his forehead puts him down, that is the
## bonus at once. Or the player somersaults over him; the bull runs on, comes back from
## that side after a while, and after so many times (`win_at`) he comes in slowly, is
## offended and leaves: the same bonus. In any other case he runs the player over, no
## bonus. The run goes on with the next level either way.

enum Phase { INTRO, BOW, READY, WAIT, RUN, KNOCKOUT, TRAMPLED, VISIT, SULK, TURN, CALL, LEAVE, OVER }

## what puts him down, and what gets over him
const STRIKES: Array[StringName] = [&"kneel_punch", &"front_kick"]
const LEAPS: Array[StringName] = [&"somersault_forward", &"somersault_backward"]
## fist or foot may miss the line along nose and forehead by so much (px)
const REACH := 42.0
## somersault: so much lower than head and back of the bull is still over them
const FORGIVE := 42.0
## standing: the nose is so far from his hips when it hits him
const BODY := 26.0
## he may go so close to the edge of the picture
const EDGE := 110.0
## run over: thrown forward with so many px/s, for a moment
const THROWN := 620.0

var phase := Phase.OVER
var bull := Bull.new()
var rng := RandomNumberGenerator.new()
## "knockout", "survived" or "none", "" = still open
var outcome := ""

## from which side he comes next, 1 = right
var _from := 1
var _wait := 0.0
## the player is over the middle of him: nothing can happen any more this time
var _past := false
var _thrown := 0.0
var _bowed := false
## the computer's plan for this run
var _plan: StringName = &""
var _acted := false


func start() -> void:
	process_priority = 20      # after the fight
	rng.randomize()
	var home := fight.player.get_parent()
	home.add_child(bull)
	home.move_child(bull, fight.player.get_index())      # behind him
	bull.position.y = fight.player.position.y
	bull.heard.connect(func(what: String) -> void: moment.emit(what, bull.position, float(bull.facing)))
	_reset_round()
	# a little more room than in a fight: at the edge a somersault is cut short
	fight.player.min_x = EDGE
	fight.player.max_x = 1920.0 - EDGE
	_enter(Phase.INTRO)


func _exit_tree() -> void:
	if is_instance_valid(bull):
		bull.queue_free()


func skip() -> void:
	if _t >= SKIP_AFTER and phase in [Phase.INTRO, Phase.CALL]:
		_skip = true


func dial() -> Dictionary:
	return {"title": cfg["title"], "text": "%d / %d" % [int(tally[0]), int(cfg["win_at"])], "hot": false}


func _process(delta: float) -> void:
	var me := fight.player
	var dt := delta * me.time_scale
	_t += dt
	bull.advance(dt)
	match phase:
		Phase.INTRO:
			if _done("intro"):
				_enter(Phase.BOW)
		Phase.BOW:
			if fight.all_ready():
				_enter(Phase.READY)
		Phase.READY:
			if fight.all_ready():
				fight.go()
				_enter(Phase.WAIT)
				_wait = cfg["first"]
		Phase.WAIT:
			_computer(dt)
			if _t >= _wait - float(cfg["warning"]):
				_enter(Phase.RUN)
		Phase.RUN:
			_run(dt)
		Phase.KNOCKOUT:
			if bull.ended and _t >= float(cfg["pace"]["down"]) and me.settled():
				_enter(Phase.CALL)
		Phase.TRAMPLED:
			me.shove(bull.facing * _thrown * dt)
			_thrown *= exp(-5.0 * dt)
			if bull.is_out() and me.settled() and _t >= 1.0:
				_enter(Phase.CALL)
		Phase.VISIT:
			if not me.busy:
				_face(bull)
			if bull.state == Bull.WALK and (bull.point("nose").x - (1920.0 if _from > 0 else 0.0)) * bull.facing > float(cfg["visit"]):
				bull.halt()
			elif bull.state == Bull.STAND and bull.ended and me.settled():
				_enter(Phase.SULK)
		Phase.SULK:
			if bull.move == "halt" and _t >= float(cfg["pace"]["look"]):
				bull.play("snub")
				bull.heard.emit("huff")
			elif bull.move == "snub" and _t >= float(cfg["pace"]["look"]) + float(cfg["pace"]["sulk"]):
				_enter(Phase.TURN)
		Phase.TURN:
			if bull.ended:
				bull.strut(cfg["leaving"])
				_enter(Phase.CALL)
		Phase.CALL:
			if _done("call") and (_skip or outcome != "survived" or bull.is_out()):
				_enter(Phase.LEAVE)
		Phase.LEAVE:
			_leave()
	if bull.state == Bull.WALK and bull.is_out() and phase in [Phase.CALL, Phase.LEAVE]:
		bull.vanish()


## The bull is on his way, or runs across the picture.
func _run(dt: float) -> void:
	_computer(dt)
	if _struck():
		_enter(Phase.KNOCKOUT)
	elif _caught():
		_enter(Phase.TRAMPLED)
	elif bull.is_out() and (bull.position.x - 960.0) * bull.facing > 0.0:
		_dodged()


func _enter(next: Phase) -> void:
	phase = next
	_t = 0.0
	_skip = false
	banner = {}
	var texts: Dictionary = cfg["texts"]
	match next:
		Phase.INTRO:
			banner = {"title": cfg["title"], "text": texts["rules"][0] % int(cfg["win_at"]), "note": texts["rules"][1], "who": -1}
			referee.call_all(fight.others(-1))
			_welcome()
			referee.say(texts["begin"])
		Phase.BOW:
			_all_bow()
		Phase.READY:
			_all_take_stance()
		Phase.WAIT:
			_wait = rng.randf_range(cfg["pause"][0], cfg["pause"][1])
		Phase.RUN:
			_past = false
			_acted = false
			_plan = _choose()
			var pace := float(cfg["speed"]) + float(cfg["faster"]) * tally[0]
			bull.come(_from, "run", pace, float(cfg["warning"]))
			bull.heard.emit("snort")
		Phase.KNOCKOUT:
			outcome = "knockout"
			fight.stop()
			bull.knock_out()
		Phase.TRAMPLED:
			outcome = "none"
			fight.stop()
			var me := fight.player
			var home := me.get_parent()
			home.move_child(bull, me.get_index())      # over him, not behind him
			var behind := me.looks() == bull.facing
			moment.emit("ram", me.point("chest"), float(bull.facing))
			me.take_hit(StringName(fight.rules["behind" if behind else "head"]["full"]))
			_thrown = THROWN
		Phase.VISIT:
			outcome = "survived"
			fight.stop()
			# not where there is no room for him
			var room := fight.player.ground_x() if _from < 0 else 1920.0 - fight.player.ground_x()
			if room < float(cfg["visit"]) + 320.0:
				_from = -_from
			bull.come(_from, "walk", cfg["coming"])
		Phase.TURN:
			bull.play("turn")
		Phase.CALL:
			_call()


## What the referee says, and what it is worth.
func _call() -> void:
	var texts: Dictionary = cfg["texts"]
	var me := fight.extent(0)
	if outcome == "none":
		fight.player.stay_down = false      # he may get up
		referee.stand_by(me)
		referee.say(texts["none"])
		return
	var others: Array[Vector2] = []
	if bull.state == Bull.DOWN:
		others.append(bull.extent())
	referee.call_point(true, me, others)
	referee.say(texts[outcome].format({"points": int(cfg["bonus"])}))
	fight.points[0] += int(cfg["bonus"])
	banner = {"title": "+%d" % int(cfg["bonus"]), "text": texts["earned"][outcome], "note": cfg["title"], "who": 0}


## Steps out of the stance and bows, if there was a bonus.
func _leave() -> void:
	referee.leave()
	var me := fight.player
	if me.busy:
		_t = 0.0
	elif outcome != "none" and me.rest != &"stand":
		me.play_move(&"stand_up")
		me.rest = &"stand"
	elif outcome != "none" and not _bowed:
		_bowed = true
		me.play_move(&"bow")
	elif _t >= float(cfg["pace"]["leave"]):
		_enter(Phase.OVER)
		finished.emit(true)


# ------------------------------------------------------- he and the bull ----
func _face(what: Node2D) -> void:
	fight.player.facing = 1 if what.position.x > fight.player.ground_x() else -1


## Ahead of the middle of the bull, in the direction in which he runs.
func _ahead(x: float) -> float:
	return (x - bull.position.x) * bull.facing


## A punch or kick lands, in the moment in which it also counts in a fight.
func _struck() -> bool:
	var me := fight.player
	if not me.current in STRIKES or not me.is_striking() or me.looks() != -bull.facing:
		return false
	var head := [bull.target("nose"), bull.target("brow"), bull.target("poll")]
	for p: String in me.strike_points():
		var tip := me.point(p)
		for i in 2:
			if tip.distance_to(Geometry2D.get_closest_point_to_segment(tip, head[i], head[i + 1])) <= REACH:
				moment.emit("blow" if me.current == &"front_kick" else "punch", tip, -float(bull.facing))
				var stop := Motion.hit_stop(me.motion, true)
				if stop > 0.0:
					me.freeze(stop)
				return true
	return false


## The bull runs into him. In a somersault it is enough that he is over head and back
## of the bull until he is past the middle; everything else does not get him away.
func _caught() -> bool:
	var me := fight.player
	var hips := _ahead(me.point("hips").x)
	if _past or hips < 0.0:
		_past = true
		return false
	var nose := _ahead(bull.target("nose").x)
	if not me.current in LEAPS:
		return hips < nose + BODY
	for p: String in ["head", "chest", "hips", "ball_L", "ball_R"]:
		var at := me.point(p)
		var x := _ahead(at.x)
		if x >= 0.0 and x <= nose and bull.position.y - at.y < _top(x) - FORGIVE:
			return true
	return false


## Height of the bull, x px ahead of his middle.
func _top(x: float) -> float:
	var from := Vector2(0.0, _height("back"))
	for p: String in ["poll", "brow", "nose"]:
		var to := Vector2(_ahead(bull.target(p).x), _height(p))
		if x <= to.x:
			return lerpf(from.y, to.y, (x - from.x) / maxf(to.x - from.x, 1.0))
		from = to
	return from.y


func _height(what: String) -> float:
	return bull.position.y - bull.target(what).y


func _dodged() -> void:
	bull.vanish()
	tally[0] += 1.0
	_from = -_from      # back from where he has gone
	_enter(Phase.WAIT)
	if tally[0] >= float(cfg["win_at"]) - 0.001:
		_enter(Phase.VISIT)


# -------------------------------------------------------------- computer ----
## Demo: what he is going to do this time. He looks at the bull for the blows and the
## somersault forward, for the one backward he has him behind him.
func _choose() -> StringName:
	var me := fight.player
	if me.facing == -_from:
		return &"somersault_backward"
	var room := me.max_x - me.ground_x() if _from > 0 else me.ground_x() - me.min_x
	if rng.randf() < float(cfg["computer"]["blow"]):
		return STRIKES[rng.randi() % 2]
	return &"somersault_forward" if room > 320.0 else STRIKES[0]


func _computer(_dt: float) -> void:
	if not fight.auto_player or phase != Phase.RUN or _acted:
		return
	var me := fight.player
	var ticks := (_ahead(me.ground_x()) - _ahead(bull.target("nose").x)) / bull.speed * 60.0
	if ticks <= float(cfg["computer"][String(_plan)]) and me.play_move(_plan):
		_acted = true
