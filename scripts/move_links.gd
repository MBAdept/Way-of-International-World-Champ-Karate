class_name MoveLinks
extends RefCounted
## The way from one technique straight into another, without going back to the
## stance in between. There are no pictures of its own for this: a few frames
## of the way back of the old technique are followed by the end of the way into
## the new one. Which frames fit best is worked out from the body points.

## A step of this size (px per frame, the limb that moves most) looks natural;
## bigger ones get expensive quickly.
const STRIDE := 120.0
## cost of every frame the change takes
const TIME := 0.7
## at most this many frames of the way back in a row
const BACK := 3
## A jump of the whole body is more noticeable than one of an arm or leg.
const BODY := {"hips": 3.0, "chest": 1.5, "head": 1.2}


## The technique stays in its end pose while the input is held, so it can be
## changed from and into.
static func holds(a: Dictionary) -> bool:
	return (a.get("strike", {}) as Dictionary).get("hold", false)


## From frame `now` of `a` into `b`: {out = frames of `a` that are still shown,
## into = first frame of `b`}. After the way back one later frame of it may be
## picked out as a stepping stone (half upright, when he comes out of a squat).
static func find(a: Dictionary, now: int, b: Dictionary) -> Dictionary:
	if b["strike"].get("joins", false):      # made to follow on this end pose
		return {"out": [], "into": 0}
	# kicked with his back to the camera: he turns round before anything else
	var clear := maxi(now, int(a["strike"].get("clear", 0)))
	var hit := int(b["strike"]["from"])
	# a turn or spin has to be seen from its beginning
	var latest := 1 if b["turn"] or b["strike"].get("whole", false) else hit - 1
	var ahead: Array[float] = []      # cost of the rest of the way per frame of b
	ahead.resize(hit + 1)
	ahead[hit] = 0.0
	for enter in range(hit - 1, -1, -1):
		ahead[enter] = ahead[enter + 1] + _cost(_step(_points(b, enter), _points(b, enter + 1)))
	var best := INF
	var found := {}
	var last := int(a["frames"]) - 1
	var back := 0.0
	for leave in range(now, mini(maxi(int(a["strike"]["to"]) + BACK, clear), last - 1) + 1):
		if leave > now:
			back += _cost(_step(_points(a, leave - 1), _points(a, leave)))
		if leave < clear:
			continue
		for stone in range(leave, last + 1):
			var from := _points(a, stone, _turned(a, stone))
			var cost := back + (0.0 if stone == leave else _cost(_step(_points(a, leave), _points(a, stone))))
			for enter in latest + 1:
				var whole := cost + _cost(_step(from, _points(b, enter))) + ahead[enter]
				if whole < best:
					best = whole
					found = {"out": range(now + 1, leave + 1) + ([] if stone == leave else [stone]), "into": enter}
	return found


static func _cost(step: float) -> float:
	return pow(step / STRIDE, 3.0) + TIME


static func _turned(a: Dictionary, frame: int) -> bool:
	return a["turn"] and frame * 2 >= int(a["frames"])


## Body points of a frame. turned: as seen after the change of the facing,
## measured from where he stands by then.
static func _points(a: Dictionary, frame: int, turned := false) -> Dictionary:
	var out := {}
	var way := 0.0 if turned else float(a["travel"][frame][0])
	for p: String in a["points"]:
		var q: Array = a["points"][p][frame]
		var at := Vector2(float(q[0]) + way, float(q[1]))
		if turned:
			at.x = -at.x
			if p.ends_with("_L"):
				p = p.trim_suffix("_L") + "_R"
			elif p.ends_with("_R"):
				p = p.trim_suffix("_R") + "_L"
		out[p] = at
	return out


static func _step(a: Dictionary, b: Dictionary) -> float:
	var most := 0.0
	for p: String in a:
		most = maxf(most, (a[p] as Vector2).distance_to(b[p]) * float(BODY.get(p, 1.0)))
	return most
