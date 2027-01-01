class_name Pilot
extends RefCounted
## The hand on one fighter: turns a stick and two buttons into techniques. Which
## keys and which pad belong to it is a matter of the prefix of its actions, see
## Controls: "kk" = a player alone, "p1" and "p2" = two of them.
##
## A punch, kick or headbutt stays in its end pose while the input is held;
## another input changes straight into the other technique.

## a direction has to be held this long before a move *without* a button starts,
## so that diagonals and direction + button can be entered cleanly
const INPUT_SETTLE := 0.07
## Two buttons: if the button is down before the direction, a straight direction
## may take this long to become a diagonal. Everything else starts at once.
const DIAGONAL_SETTLE := 0.04
## On the way from one lower corner to the other the stick comes through the
## middle. Only if it stays there for so long, the middle is meant.
const STICK_PASSING := 0.15

var fighter: Karateka
var prefix: String
## input -> technique (data/moves.json), and those that exist only out of another one
var table: Dictionary = {}
var links: Array = []
## the second button exists
var acro := true
## the running technique, with its "key"
var current: Dictionary = {}

## stick and button ("", "fire" or "acro"): last frame, and those that started the
## running technique
var _last_input: Array = [Vector2i.ZERO, ""]
var _held_input: Array = [Vector2i.ZERO, ""]
var _stable := 0.0             # seconds since the last change
var _button_first := false     # that change was the stick's, with the button already down
var _newest := "fire"          # the button that was pressed last


func _init(who: Karateka, actions := "kk") -> void:
	fighter = who
	prefix = actions


func stick() -> Vector2i:
	return Vector2i(int(_down("right")) - int(_down("left")), int(_down("down")) - int(_down("up")))


func _down(what: String) -> bool:
	return Input.is_action_pressed(prefix + "_" + what)


## The button that counts: "", "fire" or "acro". If both are down, the later one.
func button() -> String:
	var fire := _down("fire")
	var flip := acro and _down("acro")
	if fire and flip:
		return _newest
	return "fire" if fire else ("acro" if flip else "")


## Stick + button -> key of data/moves.json, relative to where the fighter looks.
## Where there is nothing for the second button, it does not matter.
func input_key(looks: int) -> String:
	var s := stick()
	var fwd := s.x * looks
	var dir := ""
	if s.y < 0:
		dir = "up"
	elif s.y > 0:
		dir = "down"
	if fwd != 0:
		dir = ("" if dir == "" else dir + "_") + ("forward" if fwd > 0 else "back")
	match button():
		"fire":
			return "fire" if dir == "" else dir + "+fire"
		"acro" when table.has(dir + "+acro"):
			return dir + "+acro"
	return dir


## Once per frame, as long as he may act.
func step(delta: float) -> void:
	for b: String in ["fire", "acro"]:
		if Input.is_action_just_pressed(prefix + "_" + b):
			_newest = b
	var input := [stick(), button()]
	if input != _last_input:
		_button_first = input[1] != "" and input[1] == _last_input[1]
		_last_input = input
		_stable = 0.0
	else:
		_stable += delta
	if fighter.busy:
		# a punch, kick or headbutt stays out as long as its input is held
		if input == _held_input:
			fighter.hold = input != [Vector2i.ZERO, ""]
			return
		var turning: bool = input[1] == "fire" and _held_input[1] == "fire" and _can_link()
		fighter.hold = turning and _stable < STICK_PASSING
		if _stable >= (STICK_PASSING if turning and input[0].x == 0 else INPUT_SETTLE):
			_change_technique()
		return
	var key := input_key(fighter.facing)
	if key == "" or key == "fire":
		fighter.walk(0)
		return
	if "+" in key:
		if acro and _button_first and input[0].x * input[0].y == 0 and _stable < DIAGONAL_SETTLE:
			return
	elif _stable < INPUT_SETTLE:
		return
	execute(key)


## The input has changed: from the end pose straight into the technique that
## belongs to the new one. Without a technique, or if it is a jump, the fighter
## goes back to the stance first.
func _change_technique() -> void:
	if not fighter.can_change():
		return
	var key := input_key(fighter.looks())
	var mv := linked(key)
	if not mv.is_empty():
		key = current.get("key", "")      # stays the same technique in the list
	else:
		mv = table.get(key, {})
	if fighter.change_to(StringName(mv.get("anim", ""))):
		current = mv.duplicate()
		current["key"] = key
		_held_input = _last_input


## Technique that this input leads to only from the one that is being held.
func linked(key: String) -> Dictionary:
	for mv: Dictionary in links:
		if mv["key"] == key and String(fighter.current) in mv["from"]:
			return mv
	return {}


func _can_link() -> bool:
	return links.any(func(mv: Dictionary) -> bool: return String(fighter.current) in mv["from"])


func execute(key: String) -> void:
	var mv: Dictionary = table.get(key, {})
	var anim: String = mv.get("anim", "")
	if anim == "walk_forward":
		fighter.walk(1)
	elif anim == "walk_backward":
		fighter.walk(-1)
	elif anim != "":
		current = mv.duplicate()
		current["key"] = key
		_held_input = _last_input
		fighter.play_move(anim)
	else:
		fighter.walk(0)
