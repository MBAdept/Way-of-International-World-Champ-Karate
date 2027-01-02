class_name Versus
extends Node
## A match between two players, alone or with the computer as the third one: round
## after round at the places of the levels, until one of the rules of
## data/versus.json has decided it. No belts, no high scores.

## DONE: decided, the result is on the screen
enum State { OFF, PLAY, DONE }

const PATH := "res://data/versus.json"
## two gis closer than this (distance of their colours, 0 to 1 each) look alike
const ALIKE := 0.5

var fight: Fight
var referee: Referee
var stage: Stage
var campaign: Campaign

var state := State.OFF
## entry of data/versus.json
var rule: Dictionary = {}
var texts: Dictionary = {}
## 1 = the first one
var number := 0
## what everyone has brought along from the rounds before
var points: Array[float] = []
var scores: Array[int] = []
var mode: GameMode = null
## who has won the match, -1 = still open
var winner := -1
## the place in the list of levels where the match has begun; -1 = drawn by lot
var first_level := -1

var _first := 0
var _rival := ""
var _t := 0.0

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	return _data


static func kinds() -> Array:
	return data()["kinds"]


static func kind(id: String) -> Dictionary:
	var all := kinds()
	return all[maxi(all.find_custom(func(k: Dictionary) -> bool: return k["id"] == id), 0)]


## Name and gi of both players. The second one is in red, or in the colour of his
## figure if the first one does not have it already.
static func sides(figures: Array) -> Array:
	var second: Dictionary = data()["second"]
	var out := [{"name": Roster.color_name(figures[0]), "gi": Roster.gi(figures[0])},
			{"name": second["name"], "gi": HeadLook.color(second["gi"])}]
	if figures[1] != figures[0] and Roster.gi(figures[1]).a > 0.0:
		out[1] = {"name": Roster.color_name(figures[1]), "gi": Roster.gi(figures[1])}
	return out


func begin(id: String) -> void:
	rule = kind(id)
	texts = data()["texts"]
	number = 0
	winner = -1
	var n := 2 if rule["mode"] == "duel" else 3
	points.assign(range(n).map(func(_i: int) -> float: return 0.0))
	scores.assign(range(n).map(func(_i: int) -> int: return 0))
	_first = first_level
	if _first < 0:
		var starts := range(campaign.levels.size()).filter(func(i: int) -> bool: return i == 0 or campaign.place(i) != campaign.place(i - 1))
		_first = starts.pick_random()
	# a head that none of the players has, and a colour that can be told from theirs
	var heads := Settings.figures.map(func(f: String) -> String: return Roster.look(f).get("face", ""))
	var suits := sides(Settings.figures).map(func(s: Dictionary) -> Color: return s["gi"])
	_rival = data()["rivals"].filter(func(r: String) -> bool:
		var c := HeadLook.color(fight.entry(r)["gi"])
		return fight.entry(r)["look"]["face"] not in heads and suits.all(func(s: Color) -> bool:
			return s.a <= 0.0 or Vector3(s.r - c.r, s.g - c.g, s.b - c.b).length() > ALIKE)).pick_random()
	next_round()


func next_round() -> void:
	stop()
	number += 1
	var at := (_first + number - 1) % campaign.levels.size()
	var level := campaign.level(at)
	var cfg := campaign.rules(rule["mode"])
	cfg.merge(rule["round"], true)
	(cfg["texts"] as Dictionary).merge(texts, true)
	stage.show_stage(level.get("stage", ""), level.get("music", ""))
	cfg["title"] = "Runde %d" % number
	cfg["place"] = stage.title()
	var second: Dictionary = (data()["second"] as Dictionary).duplicate()
	second.merge(sides(Settings.figures)[1], true)
	second["white_belt"] = second["gi"] == Roster.gi(Settings.figures[1])
	second["look"] = Roster.look(Settings.figures[1])
	second["voice"] = Roster.voice(Settings.figures[1])
	fight.humans = 2
	var others: Array = [second]
	if points.size() > 2:
		var rival := fight.entry(_rival).duplicate()
		rival["brain"] = campaign.brain(_hardness())
		others.append(rival)
	fight.set_opponents(others)
	mode = (load("res://scripts/modes/versus_melee.gd" if points.size() > 2 else cfg["script"]) as GDScript).new()
	mode.cfg = cfg
	mode.fight = fight
	mode.referee = referee
	mode.versus = self
	mode.place = campaign.place(at)
	mode.last_here = campaign.place((at + 1) % campaign.levels.size()) != mode.place
	add_child(mode)
	mode.finished.connect(_on_finished)
	state = State.PLAY
	mode.start()


## The computer starts like in the first level with two opponents. The longer the
## match lasts, or the nearer somebody is to the goal, the harder he fights.
func _hardness() -> int:
	if rule["goal"] <= 0:
		return number - 1
	var best := 0.0
	for i in points.size():
		best = maxf(best, value(i))
	return int(best / float(rule["goal"]) * campaign.brains())


func stop() -> void:
	if state == State.OFF:
		return
	state = State.OFF
	referee.leave(true)
	if mode != null:
		mode.set_process(false)
		remove_child(mode)
		mode.queue_free()
		mode = null


## Points and score, this round included.
func sum_points(who: int) -> float:
	return points[who] + (mode.tally[who] if state == State.PLAY else 0.0)


func sum_score(who: int) -> int:
	return scores[who] + (fight.points[who] if state == State.PLAY else 0)


## What counts in this match.
func value(who: int) -> float:
	return float(sum_score(who)) if rule["count"] == "score" else sum_points(who)


## Who has reached the goal: the one who has more. If two have exactly the same, it
## goes on.
func decided() -> int:
	if rule["goal"] <= 0:
		return -1
	var best := -1
	var shared := false
	for i in points.size():
		if value(i) < float(rule["goal"]) - 0.001:
			continue
		if best < 0 or value(i) > value(best) + 0.001:
			best = i
			shared = false
		elif value(i) > value(best) - 0.001:
			shared = true
	return -1 if shared else best


## "7½ : 5" or "23400 : 18900", the winner's side first if there is one.
func standing(first := 0) -> String:
	var order := range(points.size())
	order.erase(first)
	order.push_front(first)
	return " : ".join(order.map(func(i: int) -> String: return Versus.number_text(sum_score(i)) if rule["count"] == "score" else GameMode.count(sum_points(i))))


## 23400 -> "23.400"
static func number_text(n: int) -> String:
	var s := str(n)
	for at in range(s.length() - 3, 0, -3):
		s = s.insert(at, ".")
	return s


## Fire was pressed.
func fire() -> void:
	if state == State.PLAY:
		mode.skip()
	elif state == State.DONE and _t > 0.5:
		begin(rule["id"])


func _process(delta: float) -> void:
	_t += delta


func _on_finished(_won: bool) -> void:
	for i in points.size():
		points[i] += mode.tally[i]
		scores[i] += fight.points[i]
	state = State.DONE      # the sums are complete now
	_t = 0.0
	if winner < 0:
		winner = decided()
	if winner < 0:
		next_round()
