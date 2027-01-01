class_name Ranks
extends RefCounted
## The belts of data/belts.json: which grade belongs to a score, and what it is
## called and looks like. A rank is its place in the list, 0 = beginner.

const PATH := "res://data/belts.json"

static var _ranks: Array = []
static var _belts: Dictionary = {}


static func _load() -> void:
	if _ranks.is_empty():
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PATH))
		_ranks = data["ranks"]
		_belts = data["belts"]


static func size() -> int:
	_load()
	return _ranks.size()


## The highest rank this score is enough for.
static func of(score: int) -> int:
	_load()
	var i := _ranks.size() - 1
	while i > 0 and score < from(i):
		i -= 1
	return i


## Points from which on the rank is held.
static func from(rank: int) -> int:
	_load()
	return int(_ranks[rank]["from"])


## "6. Kyu"
static func grade(rank: int) -> String:
	_load()
	return _ranks[rank]["grade"]


## "Grüngurt"
static func belt_name(rank: int) -> String:
	return _belt(rank)["name"]


## "Grüngurt, 6. Kyu"
static func title(rank: int) -> String:
	return "%s, %s" % [belt_name(rank), grade(rank)]


## Stripes on the end of a black belt, 0 below the first Dan.
static func dan(rank: int) -> int:
	_load()
	return int(_ranks[rank].get("dan", 0))


## Colour for Karateka.belt; transparent = the belt stays as it is drawn.
static func color(rank: int) -> Color:
	var c: Array = _belt(rank).get("color", [])
	return Color(1, 1, 1, 0) if c.is_empty() else Color(c[0], c[1], c[2])


static func sheen(rank: int) -> float:
	return _belt(rank).get("sheen", 0.0)


static func hud_color(rank: int) -> Color:
	var c: Array = _belt(rank)["hud"]
	return Color(c[0], c[1], c[2])


static func _belt(rank: int) -> Dictionary:
	_load()
	return _belts[_ranks[rank]["belt"]]
