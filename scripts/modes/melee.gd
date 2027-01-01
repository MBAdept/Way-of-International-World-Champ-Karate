class_name Melee
extends GameMode
## Everyone against everyone: the player and two opponents who also fight each
## other. Hits do not interrupt the fight, whoever is on the ground cannot be
## hit until he stands again. The round ends when the time is up or somebody
## has `win_at` points; only then the referee speaks.
##
## The player is out if both opponents are ahead of him (fewer points, then the
## lower score). If he is level with one of them he stays in.

enum Phase { INTRO, BOW, READY, FIGHT, END, PRANK, RESULT, LEAVE, OVER }

var phase := Phase.OVER
## the player has been eliminated in this round
var out := false

## what the referee has to say: the banner of the result
var _verdict: Dictionary = {}
## who has won, as the referee has just said
var _first: Array[Karateka] = []
var _bowed := false


func start() -> void:
	process_priority = 20      # after the fight
	fight.scored.connect(_on_scored)
	_reset_round()
	_enter(Phase.INTRO)


func skip() -> void:
	if _t >= SKIP_AFTER and phase in [Phase.INTRO, Phase.PRANK, Phase.RESULT]:
		_skip = true


func _on_scored(who: int, _points: int, full: bool, _technique: Dictionary, _at: Vector2) -> void:
	if phase == Phase.FIGHT:
		tally[who] += float(cfg["full" if full else "half"])


func _process(delta: float) -> void:
	var dt := delta * fight.player.time_scale
	_t += dt
	match phase:
		Phase.INTRO:
			if _done("intro"):
				_enter(Phase.BOW)
		Phase.BOW:
			if fight.all_ready():
				_enter(Phase.READY)
		Phase.READY:
			if fight.all_ready():
				_enter(Phase.FIGHT)
		Phase.FIGHT:
			time_left = maxf(time_left - dt, 0.0)
			if time_left <= 0.0 or _leader() >= 0 or _decided() >= 0:
				_enter(Phase.END)
		Phase.END:      # all come to their end and stand again
			if _t >= float(cfg["pace"]["hit"]) and fight.all_ready():
				_judge()
				_enter(Phase.PRANK if _alone() and _prank_due() else Phase.RESULT)
		Phase.PRANK:
			if _play_prank(_verdict["who"], dt):
				_enter(Phase.RESULT)
		Phase.RESULT:
			if _done("result"):
				_first = _winners()
				_enter(Phase.LEAVE)
		Phase.LEAVE:
			_leave()


func _enter(next: Phase) -> void:
	phase = next
	_t = 0.0
	_skip = false
	_bowed = false
	banner = {}
	match next:
		Phase.INTRO:
			banner = {"title": cfg["title"], "text": cfg["texts"]["versus"] % names, "note": cfg["place"], "who": -1}
			_welcome()
		Phase.BOW:
			_all_bow()
		Phase.READY:
			_all_take_stance()
		Phase.FIGHT:
			fight.go()
		Phase.END:
			fight.time_over(false)
		Phase.PRANK:
			_begin_prank()
		Phase.RESULT:
			banner = _verdict
			if pranked:
				pass      # his arm is up
			elif _alone():
				referee.call_point(true, fight.extent(banner["who"]), fight.others(banner["who"]))
			else:
				referee.call_all(fight.others(-1))


func _winners() -> Array[Karateka]:
	var all: Array[Karateka] = []
	for i in fight.fighters.size():
		if banner["who"] < 0 or i in [banner["who"], banner.get("and", -1)]:
			all.append(fight.fighters[i])
	return all


## All step out of the stance, and the winner bows.
func _leave() -> void:
	referee.leave()
	if not fight.all_ready():
		_t = 0.0
	elif fight.fighters.any(func(f: Karateka) -> bool: return f.rest != &"stand"):
		for f in fight.fighters:
			f.play_move(&"stand_up")
			f.rest = &"stand"
	elif not _bowed:
		_bowed = true
		for f in _first:
			f.play_move(&"bow")
	elif _t >= float(cfg["pace"]["leave"]):
		_enter(Phase.OVER)
		finished.emit(not out)


## Who has enough points to end the round, -1 = nobody.
func _leader() -> int:
	for i in tally.size():
		if tally[i] >= float(cfg["win_at"]) - 0.001:
			return i
	return -1


## One has won, and nobody is level with him.
func _alone() -> bool:
	return _verdict["who"] >= 0 and _verdict["and"] < 0


## The referee's words depend on where the player has ended up.
func _judge() -> void:
	var rivals := [1, 2]
	if _compare(2, 1) > 0:
		rivals = [2, 1]
	var better: int = rivals[0]
	var worse: int = rivals[1]
	var to_better := _compare(0, better)
	var to_worse := _compare(0, worse)
	out = to_better < 0 and to_worse < 0
	var key := ""
	var first := better      # whom the referee points at
	var also := -1
	if out:
		key = "out" if _compare(better, worse) != 0 else "out_shared"
		if key == "out_shared":
			also = worse
	elif to_better > 0:
		key = "first"
		first = 0
	elif to_better == 0 and to_worse == 0:
		key = "all_level"
		first = -1
	elif to_better == 0:
		key = "first_shared"
		first = 0
		also = better
	else:
		key = "second" if to_worse > 0 else "second_shared"
	var said: Array = []
	for line: String in cfg["texts"][key]:
		said.append(line.format({"player": names[0], "a": names[1], "b": names[2], "better": names[better], "worse": names[worse]}))
	_verdict = {"title": said[0], "text": said[1], "note": _reason(), "who": first, "and": also}


func _reason() -> String:
	var i := _leader()
	if i < 0:
		return cfg["texts"]["time_up"]
	return cfg["texts"]["reached"] % [names[i], count(tally[i])]
