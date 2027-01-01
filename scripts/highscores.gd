class_name Highscores
## The ten best runs. The list starts with the house fighters of
## data/highscores.json; the player's own runs push them out one after the other
## and are kept in a file.
##
## Only the title screen opens that file (like Settings): a test that loads the
## fight directly has the house list and leaves the player's file alone.

const HOUSE_PATH := "res://data/highscores.json"
const PLACES := 10
const LETTERS := 8

static var path := "user://highscores.json"
## the name entered last, offered the next time
static var last_name := ""

static var _own: Array[Dictionary] = []
static var _house: Dictionary = {}
static var _open := false


static func open() -> void:
	if _open:
		return
	_open = true
	_own = []
	last_name = ""
	if not FileAccess.file_exists(path):
		return
	var json := JSON.new()
	if json.parse(FileAccess.get_file_as_string(path)) != OK or not json.data is Dictionary:
		push_warning("%s cannot be read, kept as .broken" % path)
		DirAccess.rename_absolute(path, path + ".broken")
		return
	last_name = _clean(json.data.get("name", ""))
	var list: Variant = json.data.get("scores", [])
	for e: Variant in (list if list is Array else []):
		if e is Dictionary and (e.get("score") is float or e.get("score") is int) and int(e["score"]) > 0:
			_own.append(_entry(_clean(e.get("name", "")), int(e["score"]), int(e.get("level", 1)), bool(e.get("all", false))))


## Writes a second file first, so that the list survives a crash in between.
static func save() -> void:
	if not _open:
		return
	var file := FileAccess.open(path + ".new", FileAccess.WRITE)
	if file == null:
		push_warning("%s cannot be written" % path)
		return
	file.store_string(JSON.stringify({"name": last_name, "scores": _own}, " "))
	file.close()
	DirAccess.rename_absolute(path + ".new", path)


## The ten places, best first: {name, score, level, all (every level won), own}
static func list() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for e: Dictionary in _book()["house"]:
		_insert(out, {"name": e["name"], "score": int(e["score"]), "level": int(e["level"]), "all": false, "own": false})
	for e in _own:
		_insert(out, e)
	return out


## Place of a score, 0 = first, -1 = not on the list. With as many points as
## somebody else one comes after him.
static func place(score: int) -> int:
	if score <= 0:
		return -1
	var at := 0
	for e in list():
		if e["score"] >= score:
			at += 1
	return at if at < PLACES else -1


## The list as it will be, with a name that is still being written.
static func preview(name: String, score: int, level: int, all: bool) -> Array[Dictionary]:
	var out := list()
	_insert(out, _entry(name, score, level, all))
	return out


## Enters a run and saves it; returns the place.
static func enter(name: String, score: int, level: int, all: bool) -> int:
	var at := place(score)
	if at < 0:
		return -1
	last_name = _clean(name)
	var e := _entry(last_name if last_name != "" else nobody(), score, level, all)
	_insert(_own, e)
	save()
	return at


static func nobody() -> String:
	return _book()["nobody"]


static func _entry(name: String, score: int, level: int, all: bool) -> Dictionary:
	return {"name": name, "score": score, "level": level, "all": all, "own": true}


static func _insert(into: Array[Dictionary], e: Dictionary) -> void:
	var at := 0
	while at < into.size() and into[at]["score"] >= e["score"]:
		at += 1
	into.insert(at, e)
	if into.size() > PLACES:
		into.resize(PLACES)


static func _clean(name: Variant) -> String:
	return str(name).strip_edges().to_upper().left(LETTERS).strip_edges()


static func _book() -> Dictionary:
	if _house.is_empty():
		_house = JSON.parse_string(FileAccess.get_file_as_string(HOUSE_PATH))
	return _house
