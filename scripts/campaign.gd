class_name Campaign
extends Node
## Runs the levels of data/levels.json one after the other: picks stage and
## opponents, starts the mode of the level and adds up the player's score.

## The run is over, the high scores are shown: level = how far he has come,
## all = every level won, counts = the computer has not fought for him.
signal ended(score: int, level: int, all: bool, counts: bool)

## On the way to another place: where he has been so far (the last one is where he
## comes from) and the levels there, in words.
signal travels(to: String, been: Array, levels: String)

## What the running mode tells besides the hits, see GameMode.moment.
signal moment(what: String, at: Vector2, dir: float)

const LEVELS_PATH := "res://data/levels.json"
## seconds until the computer goes on by itself (demo)
const AUTO_GO := 3.0

## SCORES: the run is over, the high scores are on the screen; TRAVEL: the world
## map is, before the first level of another place
enum State { OFF, PLAY, LOST, DONE, SCORES, TRAVEL }

@export var fight: Fight
@export var referee: Referee
@export var stage: Stage

var state := State.OFF
## 0 = first level
var index := 0
## the bonus round after this level, not the level itself
var in_bonus := false
## score of the levels already won
var total := 0
## score of the run that has just ended
var final_score := 0
## the computer has fought for the player in this run
var helped := false
var mode: GameMode = null
var levels: Array = []
## the place of the last level (data/places.json), "" = a new run
var here := ""

var _data: Dictionary = {}
var _t := 0.0


func _ready() -> void:
	_data = JSON.parse_string(FileAccess.get_file_as_string(LEVELS_PATH))
	levels = _data["levels"]


## All values of a level: those of its mode, overridden by its own.
func level(i: int) -> Dictionary:
	var own: Dictionary = levels[i]
	var cfg := rules(own.get("mode", _data["default_mode"]))
	cfg.merge(own, true)
	return cfg


## The values of a mode, before a level changes any of them.
func rules(name_of_mode: String) -> Dictionary:
	var cfg: Dictionary = (_data["modes"][name_of_mode] as Dictionary).duplicate(true)
	if Roster.gi(Settings.figures[0]).a > 0.0:      # not in white: the referee calls another colour
		cfg["player"] = Roster.color_name(Settings.figures[0])
	return cfg


## Is there a bonus round after this level?
func has_bonus(i: int) -> bool:
	return (levels[i] as Dictionary).has("bonus")


## All values of the bonus round after a level: those of its mode, at the same place.
## A figure may have one of its own.
func bonus_round(i: int) -> Dictionary:
	var rounds: Dictionary = levels[i]["bonus"]
	var cfg := rules(rounds.get(Settings.figures[0], rounds["all"]))
	for key: String in ["stage", "music"]:
		if (levels[i] as Dictionary).has(key):
			cfg[key] = levels[i][key]
	var number := range(i + 1).filter(has_bonus).size()
	cfg["title"] = cfg["title"] % number
	return cfg


## How the computer fights in a melee: 0 = like in the first level with two
## opponents, then harder and harder up to the last of them.
func brain(step: int) -> Dictionary:
	return _melees()[mini(step, brains() - 1)]["brain"]


func brains() -> int:
	return _melees().size()


func _melees() -> Array:
	return levels.filter(func(l: Dictionary) -> bool: return l.get("mode", "") == "melee")


func place(i: int) -> String:
	return stage.place(level(i).get("stage", ""))


## To this level, by way of the world map if it is somewhere else.
func go(i: int, score := 0) -> void:
	i = clampi(i, 0, levels.size() - 1)
	var to := place(i)
	if to == "" or to == here or state == State.TRAVEL:
		begin(i, score)
		return
	stop()
	fight.stop()
	_set_out(i, score)
	state = State.TRAVEL
	_t = 0.0
	var been: Array = []
	for k in i:
		if place(k) not in been and place(k) not in ["", to]:
			been.append(place(k))
	travels.emit(to, been, _levels_at(i))


## He has arrived.
func arrive() -> void:
	if state == State.TRAVEL:
		begin(index, total)


## "Level 5 und 6 · Zweikampf"
func _levels_at(i: int) -> String:
	var last := i
	while last + 1 < levels.size() and place(last + 1) == place(i):
		last += 1
	var text := "Level %d" % (i + 1)
	if last > i:
		text += (" und %d" if last == i + 1 else " bis %d") % (last + 1)
	return text + " · " + level(i)["name"]


func _set_out(i: int, score: int) -> void:
	index = clampi(i, 0, levels.size() - 1)
	in_bonus = false
	total = score
	if score == 0:
		helped = false


func begin(i: int, score := 0, bonus := false) -> void:
	stop()
	_set_out(i, score)
	here = place(index)
	in_bonus = bonus and has_bonus(index)
	var cfg := bonus_round(index) if in_bonus else level(index)
	stage.show_stage(cfg.get("stage", ""), cfg.get("music", ""))
	if not in_bonus:
		cfg["title"] = "Level %d" % (index + 1)
	cfg["place"] = stage.title()
	fight.set_opponents(cfg.get("opponents", [cfg.get("opponent")]), cfg.get("brain", {}))
	mode = (load(cfg["script"]) as GDScript).new()
	mode.cfg = cfg
	mode.fight = fight
	mode.referee = referee
	mode.place = here
	mode.last_here = index + 1 >= levels.size() or place(index + 1) != here
	add_child(mode)
	mode.finished.connect(_on_finished)
	mode.moment.connect(moment.emit)
	state = State.PLAY
	mode.start()


## The same level or bonus round again, with the score it began with.
func retry() -> void:
	begin(index, total, in_bonus)


## One further (PageUp), bonus rounds included.
func next() -> void:
	if state == State.PLAY and not in_bonus and has_bonus(index):
		begin(index, total, true)
	else:
		go(index + (1 if state != State.TRAVEL else 0), total)


## One back (PageDown), from a bonus round to its level.
func back() -> void:
	go(index - (0 if state == State.PLAY and in_bonus else 1), total)


## A lost level means starting again with level 1 (after_loss in levels.json).
func back_to_start() -> bool:
	return level(index)["after_loss"] == "restart"


func stop() -> void:
	state = State.OFF
	referee.leave(true)
	if mode != null:
		mode.set_process(false)
		remove_child(mode)
		mode.queue_free()
		mode = null


## The player's score including the running level; afterwards the one of the run
## that has just ended.
func score() -> int:
	if state == State.SCORES:
		return final_score
	return total + (fight.points[0] if state in [State.PLAY, State.LOST] else 0)


## Fire was pressed outside the fight.
func fire() -> void:
	match state:
		State.PLAY:
			mode.skip()
		State.LOST:
			if _t > 0.5:
				if back_to_start():
					_show_scores()
				else:
					retry()
		State.DONE:
			if _t > 0.5:
				_show_scores()
		State.SCORES:
			if _t > 0.5:
				here = ""
				go(0)


## The score of the run is used up here: no way back into it with R or PageUp.
func _show_scores() -> void:
	final_score = score()
	var all := state == State.DONE
	state = State.SCORES
	total = 0
	_t = 0.0
	ended.emit(final_score, index + 1, all, not helped)


func _on_finished(won: bool) -> void:
	_t = 0.0
	if not won:
		state = State.LOST
	else:
		total += fight.points[0]
		if not in_bonus and has_bonus(index):
			begin(index, total, true)
		elif index + 1 < levels.size():
			go(index + 1, total)
		else:
			state = State.DONE


func _process(delta: float) -> void:
	_t += delta
	if fight.auto_player and state == State.PLAY:
		helped = true
	if fight.auto_player and state in [State.LOST, State.DONE, State.SCORES] and _t > AUTO_GO:
		fire()
