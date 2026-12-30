class_name Duel
extends GameMode
## One against one. Both bow and step into the stance, then the clock runs.
## Every hit stops fight and clock: the referee names the colour, half or full
## point and the score, both go back to their places and bow again. Whoever has
## `win_at` points has won and gets a bonus for every second left.
## If the time runs out, the better tally wins, then the higher score; if both
## are equal the level is repeated.

enum Phase { INTRO, BOW, READY, FIGHT, HIT, CALL, BACK, RESULT, BONUS, LEAVE, OVER }

## seconds to black and back while the fighters return to their places
const VEIL := 0.16
## a key press this soon after a new announcement belongs to the fight before
const SKIP_AFTER := 0.35

var phase := Phase.OVER
## 0 / 1 = winner, -1 = still open, 2 = draw
var winner := -1

var _t := 0.0
var _calls: Array[Dictionary] = []
var _skip := false
var _moved := false
var _bowed := false


func start() -> void:
	process_priority = 20      # after the fight
	names = [cfg["player"], fight.profile["name"]]
	fight.scored.connect(_on_scored)
	_restart()


func _restart() -> void:
	fight.reset_points()
	tally = [0.0, 0.0]
	time_left = cfg["time"]
	winner = -1
	_calls.clear()
	fight.place(cfg["start_x"], &"stand")
	_enter(Phase.INTRO)


func skip() -> void:
	if _t >= SKIP_AFTER and phase in [Phase.INTRO, Phase.CALL, Phase.RESULT, Phase.BONUS]:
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
			if fight.both_ready():
				_enter(Phase.READY)
		Phase.READY:
			if fight.both_ready():
				_enter(Phase.FIGHT)
		Phase.FIGHT:
			if not _calls.is_empty():
				_enter(Phase.HIT)
				return
			time_left = maxf(time_left - dt, 0.0)
			if time_left <= 0.0:
				fight.stop()
				winner = _better()
				_enter(Phase.HIT)
		Phase.HIT:      # let the techniques and falls come to their end
			if _t >= float(cfg["pace"]["hit"]) and fight.both_settled():
				_enter(Phase.CALL if not _calls.is_empty() else Phase.RESULT)
		Phase.CALL:
			if _done("call"):
				_calls.pop_front()
				if not _calls.is_empty():
					_enter(Phase.CALL)
				elif maxf(tally[0], tally[1]) >= float(cfg["win_at"]) - 0.001:
					winner = _better()
					_enter(Phase.RESULT)
				else:
					_enter(Phase.BACK)
		Phase.BACK:
			veil = clampf(_t / VEIL if not _moved else 2.0 - _t / VEIL, 0.0, 1.0)
			if _t >= VEIL and not _moved:
				_moved = true
				referee.leave(true)
				fight.place(cfg["start_x"], &"stand")
			if _t >= 2.0 * VEIL:
				veil = 0.0
				if winner == 2:
					_restart()
				else:
					_enter(Phase.BOW if winner < 0 else Phase.LEAVE)
		Phase.RESULT:
			if _done("result"):
				if winner == 2:
					_enter(Phase.BACK)
				else:
					_enter(Phase.BONUS if seconds() > 0 else _exit())
		Phase.BONUS:
			if _done("bonus"):
				_enter(_exit())
		Phase.LEAVE:
			_leave()


## The current announcement has been up long enough, or fire was pressed.
func _done(pace: String) -> bool:
	return _skip or _t >= float(cfg["pace"][pace])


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
		Phase.BOW:
			referee.leave()
			for f in fight.fighters:
				f.play_move(&"bow")
		Phase.READY:
			for f in fight.fighters:
				f.play_move(&"ready")
				f.rest = &"idle"
		Phase.FIGHT:
			fight.go()
		Phase.CALL:
			var c := _calls[0]
			var kind := "full" if c["full"] else "half"
			tally[c["who"]] += float(cfg[kind])
			banner = {"title": names[c["who"]], "text": "%s · +%d" % [texts[kind], c["points"]], "note": c["name"], "who": c["who"]}
			_point(c["who"], c["full"])
		Phase.RESULT:
			var note: String = texts["time_up"] if time_left <= 0.0 else ""
			if winner == 2:
				banner = {"title": texts["draw"], "text": texts["again"], "note": note, "who": -1}
				referee.step_in()
			else:
				banner = {"title": texts["winner"] % names[winner], "text": "%s : %s" % [count(tally[winner]), count(tally[1 - winner])],
						"note": note, "who": winner}
				_point(winner, true)
		Phase.BONUS:
			var bonus := seconds() * int(cfg["bonus_per_second"])
			fight.points[winner] += bonus
			banner = {"title": "+%d" % bonus, "text": texts["bonus"] % [seconds(), int(cfg["bonus_per_second"])],
					"note": texts["winner"] % names[winner], "who": winner}


func _point(who: int, full: bool) -> void:
	referee.call_point(full, fight.extent(who), fight.extent(1 - who))


## Better tally, then higher score, else draw.
func _better() -> int:
	for v: Array in [tally, fight.points]:
		if absf(float(v[0]) - float(v[1])) > 0.001:
			return 0 if v[0] > v[1] else 1
	return 2


## If the loser is still on his feet, the two may stand body to body: back to the
## marks first, so that the winner has room to bow.
func _exit() -> Phase:
	return Phase.LEAVE if fight.fighters[1 - winner].is_down() else Phase.BACK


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


## 1.5 -> "1½"
static func count(v: float) -> String:
	var whole := int(v)
	var half := "½" if v - whole > 0.25 else ""
	return half if whole == 0 and half != "" else str(whole) + half
