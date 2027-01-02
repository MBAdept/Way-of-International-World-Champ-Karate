class_name GameMode
extends Node
## Base of all game modes. A mode runs one level from the first bow to the
## result and says so with `finished`; which level comes next is decided by
## Campaign. The mode owns the rules and the course of the level, Fight does
## the hit detection, Referee and HUD only show what the mode tells them.
##
## A new mode = a script that extends this class + an entry under "modes" in
## data/levels.json.

## won: the player goes on to the next level
signal finished(won: bool)
## Something besides the fighters makes a noise, strikes or falls: "hoof", "snort",
## "huff", "moan", "down", "skid", "scrape", "moo", "moo_ask", "punch", "blow", "ram", or
## a heart that appears or bursts: "pop", "burst". dir: where it goes, 1 = to the right.
signal moment(what: String, at: Vector2, dir: float)

## a key press this soon after a new announcement belongs to the fight before
const SKIP_AFTER := 0.35
## seconds to black and back while the fighters change places
const VEIL := 0.16

var fight: Fight
var referee: Referee
## values of the mode from data/levels.json, overridden by those of the level
var cfg: Dictionary = {}

## ---- what the HUD shows ----
## names of the fighters as the referee calls them, 0 = player
var names: Array[String] = []
var time_left := 0.0
## points of each fighter that count for winning
var tally: Array[float] = []
## announcement: {title, text, note, who (index, -1 = nobody), and (optional, a
## second one named with him)}, {} = none
var banner: Dictionary = {}
## 0 = picture visible, 1 = black (while the fighters change places)
var veil := 0.0
## points just taken from a fighter: {who, text, at, t (seconds ago)}, {} = none
var loss: Dictionary = {}

## where the level takes place (data/places.json), and is it the last one there?
var place := ""
var last_here := false
## the match between two players this round belongs to, null = a level
var versus: Versus = null
## something has happened to the referee, his arm is up already
var pranked := false

## seconds since the current phase began
var _t := 0.0
var _skip := false
var _scene := 0


func start() -> void:
	pass


## The box in the middle: title ("" = which level it is), text, hot = it is getting urgent;
## heart: a heart instead of the text.
func dial() -> Dictionary:
	return {"title": "", "text": str(seconds()), "hot": seconds() <= 5}


## Fire was pressed: go on with whatever is being shown.
func skip() -> void:
	pass


## This fighter collects no more points.
func is_full(_who: int) -> bool:
	return false


## ---- for the modes ----

## Everything to zero, all on their marks.
func _reset_round() -> void:
	names.assign([cfg["player"]] + fight.profiles.map(func(p: Dictionary) -> String: return p["name"]))
	tally.clear()
	for n in names:
		tally.append(0.0)
	fight.live = false      # the level may have been started in the middle of another fight
	fight.reset_points()
	time_left = cfg["time"]
	_to_marks()


## Everyone back to his starting place (key N: the closer one used before).
func _to_marks() -> void:
	fight.place(cfg["start_x_near"] if fight.near and cfg.has("start_x_near") else cfg["start_x"], &"stand")


## The current announcement has been up long enough, or fire was pressed.
func _done(pace: String) -> bool:
	return _skip or _t >= float(cfg["pace"][pace])


## Before the names are called: he may still wear something from the last place.
func _welcome() -> void:
	referee.show_off(fight.others(-1))


## ---- something happens to the referee ----

## Does it happen now, before he names the winner? Only he knows.
func _prank_due() -> bool:
	return not pranked and referee.drawn and referee.prank.due(place, last_here)


func _begin_prank() -> void:
	pranked = true
	_scene = 0
	referee.prank.prepare(place)


## One step of it; true = over, he stands there with his arm raised. The fighters
## step aside while the picture is black. who = the winner.
func _play_prank(who: int, dt: float) -> bool:
	var prank := referee.prank
	match _scene:
		0:
			veil = minf(_t / VEIL, 1.0)
			if veil >= 1.0 and prank.prepared():
				fight.place(prank.rules["marks"][str(fight.fighters.size())], &"stand")
				referee.suffer(place, -1 if who == 0 else 1, prank.pick_lines(place))
				_scene = 1
				_t = 0.0
		1:
			veil = maxf(1.0 - _t / VEIL, 0.0)
			if veil <= 0.0:
				_scene = 2
		2:
			if _skip:
				prank.finish()
			prank.advance(dt)
			if prank.done:
				referee.keeps = place if prank.rules["places"][place].has("keeps") else ""
				return true
	return false


func _all_bow() -> void:
	referee.keeps = ""
	referee.leave()
	for f in fight.fighters:
		f.play_move(&"bow")


func _all_take_stance() -> void:
	for f in fight.fighters:
		f.play_move(&"ready")
		f.rest = &"idle"


## Who has just won the whole match between two players, -1 = nobody yet.
func _decided() -> int:
	return versus.decided() if versus != null else -1


## Better tally, then higher score: 1 = a is ahead of b, -1 = behind, 0 = equal.
func _compare(a: int, b: int) -> int:
	if absf(tally[a] - tally[b]) > 0.001:
		return 1 if tally[a] > tally[b] else -1
	return signi(fight.points[a] - fight.points[b])


## 1.5 -> "1½"
static func count(v: float) -> String:
	var whole := int(v)
	var half := "½" if v - whole > 0.25 else ""
	return half if whole == 0 and half != "" else str(whole) + half


## Seconds as they are displayed and counted for the bonus.
func seconds() -> int:
	return ceili(time_left)
