class_name GameMode
extends Node
## Base of all game modes. A mode runs one level from the first bow to the
## result and says so with `finished`; which level comes next is decided by
## Campaign. The mode owns the rules and the course of the level, Fight does
## the hit detection, Referee and HUD only show what the mode tells them.
##
## A new mode = a script that extends this class + an entry under "modes" in
## data/levels.json.

signal finished(won: bool)

var fight: Fight
var referee: Referee
## values of the mode from data/levels.json, overridden by those of the level
var cfg: Dictionary = {}

## ---- what the HUD shows ----
## names of the fighters as the referee calls them
var names: Array[String] = ["", ""]
var time_left := 0.0
## points of each fighter that count for winning
var tally: Array[float] = [0.0, 0.0]
## announcement: {title, text, note, who (0 / 1, -1 = nobody)}, {} = none
var banner: Dictionary = {}
## 0 = picture visible, 1 = black (while the fighters change places)
var veil := 0.0


func start() -> void:
	pass


## Fire was pressed: go on with whatever is being shown.
func skip() -> void:
	pass


## Seconds as they are displayed and counted for the bonus.
func seconds() -> int:
	return ceili(time_left)
