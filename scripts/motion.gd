class_name Motion
extends RefCounted
## How the moves are played: how long every picture stays, how a jump flies, how
## hard it lands, how long a hit makes both stand still. The pictures and body
## points are always the same (karateka.json); data/motion.json holds several
## variants of the rest, so that they can be compared.
##
## A variant without an entry for a move plays it as exported: every picture
## equally long, the body carried along picture by picture.

const PATH := "res://data/motion.json"
## durations in data/motion.json are given in ticks of 1/60 s
const TICKS := 60.0

static var _book: Dictionary = {}
static var _built: Dictionary = {}


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	return _book


static func names() -> Array:
	return (book()["variants"] as Dictionary).keys()


static func default_name() -> String:
	return book()["default"]


static func label(variant: String) -> String:
	return book()["variants"][variant]["label"]


## Seconds both fighters stand still when a technique lands.
static func hit_stop(variant: String, full: bool) -> float:
	return float(book()["variants"][variant].get("hit_stop", {}).get("full" if full else "half", 0)) / TICKS


## The animations of karateka.json as this variant plays them. All fighters
## with the same variant share the result.
static func build(anims: Dictionary, variant: String) -> Dictionary:
	if _built.has(variant):
		return _built[variant]
	var out := anims.duplicate()
	var moves: Dictionary = book()["variants"][variant].get("moves", {})
	for anim: String in moves:
		out[anim] = _apply((anims[anim] as Dictionary).duplicate(true), moves[anim], anim)
	_built[variant] = out
	return out


## Values that are not in data/motion.json (parameter studies, tests).
static func add(variant: String, entry: Dictionary) -> void:
	book()["variants"][variant] = entry
	_built.erase(variant)


static func _apply(a: Dictionary, own: Dictionary, anim: String) -> Dictionary:
	var n := int(a["frames"])
	var ticks: Array = own.get("ticks", [])
	if ticks.is_empty():
		var each := TICKS / float(a["fps"]) / float(own.get("pace", 1.0))
		ticks.resize(n)
		ticks.fill(each)
	assert(ticks.size() == n, "motion.json: %s needs %d values in ticks" % [anim, n])
	a["ticks"] = ticks
	var since: Array[float] = [0.0]      # ticks from the start to the beginning of each picture
	for t in ticks:
		since.append(since[-1] + float(t))
	a["since"] = since
	a["duration"] = since[n] / TICKS
	if own.has("squash"):
		a["squash"] = own["squash"]
	if own.has("air"):
		var f := {"from": int(own["air"][0]), "to": int(own["air"][1]), "rise": float(own.get("rise", 0.5)),
				"height": float(own["height"]), "dist": float(own["dist"])}
		f["time"] = since[f["to"] + 1] - since[f["from"]]
		a["flight"] = f
		var travel := []
		for i in n:
			var w := way(a, i)
			travel.append([w.x, w.y])
		a["travel"] = travel
		a["end_travel"] = [f["dist"], a["end_travel"][1]]
	return a


## Where a move has carried the body, from the place where it began: x forward,
## y up. progress: 0-1 = how much of the picture's time has gone by.
static func way(a: Dictionary, frame: int, progress := 0.0) -> Vector2:
	var travel: Array = a["travel"]
	var t: Array = travel[mini(frame, travel.size() - 1)]
	if not a.has("flight"):
		return Vector2(float(t[0]), float(t[1]))
	var f: Dictionary = a["flight"]
	if frame < f["from"]:
		return Vector2(0.0, float(t[1]))
	if frame > f["to"]:
		return Vector2(f["dist"], float(t[1]))
	var s: float = (elapsed(a, frame, progress) - a["since"][f["from"]]) / f["time"]
	var rise: float = f["rise"]
	# two halves of a throw: up with one gravity, down with another one
	var u := (rise - s) / rise if s < rise else (s - rise) / (1.0 - rise)
	return Vector2(f["dist"] * s, f["height"] * (1.0 - u * u))


## Time since the start of the move, in ticks (without ticks: in pictures).
static func elapsed(a: Dictionary, frame: int, progress := 0.0) -> float:
	if not a.has("ticks"):
		return frame + progress
	return a["since"][frame] + progress * float(a["ticks"][frame])


## Playback speed for this picture (1 = as exported).
static func pace(a: Dictionary, frame: int) -> float:
	return TICKS / (float(a["fps"]) * float(a["ticks"][frame])) if a.has("ticks") else 1.0


## How far the landing presses the body together, 0 = not at all.
static func squash(a: Dictionary, frame: int, progress: float) -> float:
	if not a.has("squash"):
		return 0.0
	var q: Dictionary = a["squash"]
	var since := elapsed(a, frame, progress) - elapsed(a, int(q["frame"]))
	if since < 0.0 or since >= float(q["ticks"]):
		return 0.0
	var left := 1.0 - since / float(q["ticks"])
	return float(q["by"]) * left * left
