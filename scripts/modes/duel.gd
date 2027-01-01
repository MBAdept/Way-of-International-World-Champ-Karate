class_name Duel
extends GameMode
## One against one. Both bow and step into the stance, then the clock runs.
## Every hit stops fight and clock: the referee names the colour, half or full
## point and the score, both go back to their places and bow again. Whoever has
## `win_at` points has won and gets a bonus for every second left.
## If the time runs out, the better tally wins, then the higher score; if both
## are equal the level is repeated.

enum Phase { INTRO, BOW, READY, FIGHT, HIT, CALL, BACK, PRANK, RESULT, BONUS, LEAVE, OVER }

var phase := Phase.OVER
## 0 / 1 = winner, -1 = still open, 2 = draw
var winner := -1

var _calls: Array[Dictionary] = []
var _moved := false
var _bowed := false


func start() -> void:
	process_priority = 20      # after the fight
	fight.scored.connect(_on_scored)
	_restart()


func _restart() -> void:
	_reset_round()
	winner = -1
	_calls.clear()
	_enter(Phase.INTRO)


func skip() -> void:
	if _t >= SKIP_AFTER and phase in [Phase.INTRO, Phase.CALL, Phase.PRANK, Phase.RESULT, Phase.BONUS]:
		_skip = true


func _on_scored(who: int, points: int, full: bool, technique: Dictionary, _at: Vector2) -> void:
	if phase != Phase.FIGHT:
		return
	fight.stop()      # both techniques of a double hit have been judged by now
	_calls.append({"who": who, "points": points, "full": full, "name": technique["name"]})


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
			if not _calls.is_empty():
				_enter(Phase.HIT)
				return
			time_left = maxf(time_left - dt, 0.0)
			if time_left <= 0.0:
				fight.time_over()
				winner = _better()
				_enter(Phase.HIT)
		Phase.HIT:      # let the techniques and falls come to their end
			if _t >= float(cfg["pace"]["hit"]) and fight.all_settled():
				_enter(Phase.CALL if not _calls.is_empty() else _verdict())
		Phase.CALL:
			if _done("call"):
				_calls.pop_front()
				if not _calls.is_empty():
					_enter(Phase.CALL)
				elif _decided() >= 0 or maxf(tally[0], tally[1]) >= float(cfg["win_at"]) - 0.001:
					winner = _decided() if _decided() >= 0 else _better()
					_enter(_verdict())
				else:
					_enter(Phase.BACK)
		Phase.BACK:
			veil = clampf(_t / VEIL if not _moved else 2.0 - _t / VEIL, 0.0, 1.0)
			if _t >= VEIL and not _moved:
				_moved = true
				referee.leave(true)
				_to_marks()
			if _t >= 2.0 * VEIL:
				veil = 0.0
				if winner == 2:
					_restart()
				else:
					_enter(Phase.BOW if winner < 0 else Phase.LEAVE)
		Phase.PRANK:
			if _play_prank(winner, dt):
				_enter(Phase.RESULT)
		Phase.RESULT:
			if _done("result"):
				if winner == 2 and versus != null:
					_enter(Phase.OVER)
					finished.emit(false)
				elif winner == 2:
					_enter(Phase.BACK)
				else:
					var bonus: bool = seconds() > 0 and cfg["bonus_per_second"] > 0 and _decided() < 0
					_enter(Phase.BONUS if bonus else _exit())
		Phase.BONUS:
			if _done("bonus"):
				_enter(_exit())
		Phase.LEAVE:
			_leave()


func _enter(next: Phase) -> void:
	phase = next
	_t = 0.0
	_skip = false
	_moved = false
	_bowed = false
	banner = {}
	var texts: Dictionary = cfg["texts"]
	match next:
		Phase.INTRO:
			banner = {"title": cfg["title"], "text": texts["versus"] % names, "note": cfg["place"], "who": -1}
			_welcome()
		Phase.BOW:
			_all_bow()
		Phase.READY:
			_all_take_stance()
		Phase.FIGHT:
			fight.go()
		Phase.CALL:
			var c := _calls[0]
			var kind := "full" if c["full"] else "half"
			tally[c["who"]] += float(cfg[kind])
			banner = {"title": names[c["who"]], "text": "%s · +%d" % [texts[kind], c["points"]], "note": c["name"], "who": c["who"]}
			_point(c["who"], c["full"])
		Phase.PRANK:
			_begin_prank()
		Phase.RESULT:
			var note: String = texts["time_up"] if time_left <= 0.0 else ""
			if winner == 2:
				banner = {"title": texts["draw"], "text": texts["again"], "note": note, "who": -1}
				referee.step_in()
			else:
				banner = {"title": texts["winner"] % names[winner], "text": "%s : %s" % [count(tally[winner]), count(tally[1 - winner])],
						"note": note, "who": winner}
				if versus != null:
					_add_match()
				if not pranked:
					_point(winner, true)
		Phase.BONUS:
			var bonus := seconds() * int(cfg["bonus_per_second"])
			fight.points[winner] += bonus
			banner = {"title": "+%d" % bonus, "text": texts["bonus"] % [seconds(), int(cfg["bonus_per_second"])],
					"note": texts["winner"] % names[winner], "who": winner}


## Two players: the referee also says how the match stands.
func _add_match() -> void:
	var texts: Dictionary = cfg["texts"]
	if _decided() >= 0:
		banner["title"] = texts["match"].format({"winner": names[winner]})
		banner["text"] = versus.standing(winner)
	else:
		banner["title"] = texts["round"].format({"first": names[winner]})
		banner["text"] += "   ·   Gesamt %s" % versus.standing(winner)


func _point(who: int, full: bool) -> void:
	referee.call_point(full, fight.extent(who), fight.others(who))


## The winner is named, but something may come in between.
func _verdict() -> Phase:
	return Phase.PRANK if winner != 2 and _prank_due() else Phase.RESULT


## Better tally, then higher score, else draw.
func _better() -> int:
	return [1, 2, 0][_compare(0, 1) + 1]


## If the loser is still on his feet, the two may stand body to body: back to the
## marks first, so that the winner has room to bow.
func _exit() -> Phase:
	return Phase.LEAVE if pranked or fight.fighters[1 - winner].is_down() else Phase.BACK


## The winner gets up if he has to, steps out of the stance and bows.
func _leave() -> void:
	referee.leave()
	var f := fight.fighters[winner]
	f.stay_down = false
	if f.busy:
		_t = 0.0
	elif f.rest != &"stand":
		f.facing = fight.side_of(1 - winner)
		f.play_move(&"stand_up")
		f.rest = &"stand"
	elif not _bowed:
		_bowed = true
		f.play_move(&"bow")
	elif _t >= float(cfg["pace"]["leave"]):
		_enter(Phase.OVER)
		finished.emit(winner == 0)
