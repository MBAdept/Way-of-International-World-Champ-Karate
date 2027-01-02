class_name Effects
extends Node2D
## What makes a hit and a fall look heavy: dust, sand, water or snow from the
## ground, the flash of a hit, and the picture that shakes. Only to look at:
## nothing here changes the fight. How much of it is in data/effects.json, the
## ground of a place under "floor" in data/stages.json.
##
## When somebody leaps, lands or falls is known from the sounds (see Sounds), so
## that one sees and hears it at the same moment.

const RULES := "res://data/effects.json"
const PUFFS := preload("res://assets/effects/puffs.png")
const PUFF := preload("res://assets/effects/puff.gdshader")
const CELL := 192.0
const KINDS := 8
## never more than so many clouds and grains at once
const MOST := 420
## a body point this close to the ground touches it
const TOUCH := 30.0
const GRAVITY := 1700.0
## dust that a hard blow knocks out of a jacket
const JACKET := Color(0.97, 0.96, 0.93)

var rules: Dictionary = {}
var floor_kind := ""
var dust := Color(0.8, 0.75, 0.7)
## the picture may shake
var shaking := true:
	set(value):
		shaking = value
		if not value:
			_jolts.clear()
			_shift(Vector2.ZERO)

## behind the fighters; `main` puts it there
var behind := Node2D.new()

var _ground: Dictionary = {}
var _fight: Fight
## clouds: {at, way, drag, rise, size, grow, turn, spin, life, t, kind, color, front}
var _clouds: Array[Dictionary] = []
## grains, drops, flakes: {at, way, fall, size, life, t, color, drop, front, ground}
var _grains: Array[Dictionary] = []
## rings on wet ground: {at, size, life, t}
var _rings: Array[Dictionary] = []
## flashes of hits: {at, dir, t, life, size, spikes: [[angle, length, width], ...], full}
var _flashes: Array[Dictionary] = []
## {dir, much, t}
var _jolts: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()

var _mist: Array[Node2D] = []       # clouds: behind, in front
var _bits: Array[Node2D] = []       # everything else: behind, in front
var _light := Node2D.new()          # adds up to white


func setup(fight: Fight, sounds: Sounds, all: Array[Karateka]) -> void:
	_fight = fight
	rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
	process_priority = 20      # after the fight: where things are in this picture
	for front in 2:
		var home: Node2D = self if front == 1 else behind
		var mist := Node2D.new()
		mist.material = ShaderMaterial.new()
		(mist.material as ShaderMaterial).shader = PUFF
		mist.draw.connect(_draw_clouds.bind(mist, front == 1))
		var bits := Node2D.new()
		bits.draw.connect(_draw_bits.bind(bits, front == 1))
		home.add_child(mist)
		home.add_child(bits)
		_mist.append(mist)
		_bits.append(bits)
	_light.material = CanvasItemMaterial.new()
	(_light.material as CanvasItemMaterial).blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_light.draw.connect(_draw_light)
	add_child(_light)
	sounds.moment.connect(_on_moment)
	for f in all:
		f.frame_shown.connect(_on_frame.bind(f))


func _exit_tree() -> void:
	_shift(Vector2.ZERO)


## The ground of the place: {"kind": "sand", "dust": [r, g, b]}
func set_floor(ground: Dictionary) -> void:
	floor_kind = ground.get("kind", "stein")
	_ground = rules["floors"][floor_kind]
	var c: Array = ground.get("dust", [0.78, 0.74, 0.70])
	dust = Color(c[0], c[1], c[2])
	for m in _mist:
		(m.material as ShaderMaterial).set_shader_parameter("strength", float(_ground["strength"]))
	clear()


func clear() -> void:
	_clouds.clear()
	_grains.clear()
	_rings.clear()
	_flashes.clear()
	_jolts.clear()
	_shift(Vector2.ZERO)


## The same sequence of random choices every time (tests, videos).
func seed_with(value: int) -> void:
	_rng.seed = value


func quiet() -> bool:
	return _clouds.is_empty() and _grains.is_empty() and _rings.is_empty() and _flashes.is_empty() and _jolts.is_empty()


func count() -> int:
	return _clouds.size() + _grains.size() + _rings.size()


# --------------------------------------------------------------- moments ----
func _on_moment(_who: int, f: Karateka, what: String) -> void:
	if what == "fall":
		_thud(f)
	elif what == "step":
		if float(_ground["steps"]) > 0.0:
			_stir(what, _feet(f).slice(0, 1), f.position.y, float(_ground["steps"]))
	else:
		_stir(what, _feet(f), f.position.y)
		_jolt(Vector2(0.0, 1.0), float(rules["moments"][what]["shake"]))


## The bull of the bonus round, see GameMode.moment.
func beast(what: String, at: Vector2, dir: float) -> void:
	match what:
		"hoof":
			_stir("hoof", [at.x + dir * _rng.randf_range(-90.0, 90.0)], at.y)
		"skid", "scrape":
			_stir("skid", [at.x + dir * 105.0, at.x + dir * 75.0, at.x - dir * 20.0], at.y)
		"down":
			_dust(at.x - 130.0, at.x + 130.0, at.y)
		"punch", "blow", "ram":
			hit(at, dir, true)


## The body hits the ground.
func _thud(f: Karateka) -> void:
	var from := INF
	var to := -INF
	for p: Vector2 in f.pose().values():
		from = minf(from, p.x)
		to = maxf(to, p.x)
	_dust(from, to, f.position.y)


## Dust all along under it, flying off to both sides.
func _dust(from: float, to: float, y: float) -> void:
	var rule: Dictionary = rules["moments"]["fall"]
	var middle := (from + to) * 0.5
	var half := maxf((to - from) * 0.5, 40.0)
	for i in _many(float(rule["puffs"]) * float(_ground["puffs"])):
		var u := _rng.randf_range(-1.0, 1.0)
		_cloud(Vector2(middle + u * half, y), u + _rng.randf_range(-0.25, 0.25), float(rule["speed"]), float(rule["size"]))
	_scatter(rule, middle, half, y, 1.0)
	_jolt(Vector2(0.0, 1.0), float(rule["shake"]))


## Feet or hands on the ground.
func _stir(what: String, spots: Array, y: float, much := 1.0) -> void:
	if spots.is_empty():
		return
	var rule: Dictionary = rules["moments"][what]
	var middle := 0.0
	for x: float in spots:
		middle += x / spots.size()
	for i in _many(float(rule["puffs"]) * float(_ground["puffs"]) * much):
		var x: float = spots[i % spots.size()]
		var side := signf(x - middle) if absf(x - middle) > 12.0 else (1.0 if i % 2 == 0 else -1.0)
		_cloud(Vector2(x, y), side * _rng.randf_range(0.35, 1.0), float(rule["speed"]), float(rule["size"]))
	_scatter(rule, middle, 24.0 + 0.5 * absf(spots[0] - spots[-1]), y, much)


func _on_frame(anim: StringName, frame: int, f: Karateka) -> void:
	var rule: Dictionary = rules["scrape"].get(String(anim), {})
	if rule.is_empty() or not f.busy or not f.is_visible_in_tree() or not (float(frame) in rule["frames"]):
		return
	_stir("scrape", [f.point(rule["point"]).x], f.position.y)


## Where hands and feet touch the ground (x), without doubles.
func _feet(f: Karateka) -> Array:
	var out: Array = []
	for p: String in ["ball_L", "ball_R", "fist_L", "fist_R"]:
		var at := f.point(p)
		if f.position.y - at.y < TOUCH and not out.any(func(x: float) -> bool: return absf(x - at.x) < 24.0):
			out.append(at.x)
	return out if not out.is_empty() else [f.ground_x()]


## dir: where the blow goes, 1 = to the right.
func hit(at: Vector2, dir: float, full: bool) -> void:
	var rule: Dictionary = rules["hits"]["full" if full else "half"]
	var n := int(rule["spikes"])
	var spikes: Array = []
	for i in n:
		var a := TAU * (i + _rng.randf_range(-0.28, 0.28)) / n
		# longer where the blow goes, every second one short
		var far := (1.0 + 0.35 * cos(a) * dir) * (1.0 if i % 2 == 0 else 0.62) * _rng.randf_range(0.82, 1.15)
		spikes.append([a, far, _rng.randf_range(0.055, 0.095)])
	_flashes.append({"at": at, "dir": dir, "t": 0.0, "life": float(rule["time"]), "size": float(rule["size"]), "spikes": spikes, "full": full})
	for i in mini(int(rule["sparks"]), MOST - count()):
		var a := _rng.randf_range(-1.25, 1.25)
		var way := Vector2(cos(a) * dir, sin(a)) * _rng.randf_range(260.0, 760.0)
		if _rng.randf() < 0.25:
			way.x *= -0.6
		_grains.append({"at": at, "way": way, "drag": 4.0, "fall": 500.0, "size": _rng.randf_range(1.6, 3.2), "life": _rng.randf_range(0.18, 0.36), "t": 0.0,
				"color": Color(1.0, _rng.randf_range(0.86, 0.98), 0.66), "streak": true, "front": true, "ground": INF})
	for i in int(rule["dust"]):
		_add_cloud({"at": at + Vector2(_rng.randf_range(-16, 16), _rng.randf_range(-26, 22)), "way": Vector2(dir * _rng.randf_range(120, 330), _rng.randf_range(-130, 40)), "drag": 5.0, "rise": 18.0,
				"size": _rng.randf_range(34, 56), "grow": 1.5, "turn": _rng.randf() * TAU, "spin": _rng.randf_range(-1, 1), "life": _rng.randf_range(0.40, 0.65), "t": 0.0,
				"kind": _rng.randi() % KINDS, "color": JACKET, "front": i % 2 == 0, "left": 0.8})
	_jolt(Vector2(dir, 0.18), float(rule["shake"]))


# ------------------------------------------------------------- particles ----
## A number with a fraction: the rest by chance.
func _many(x: float) -> int:
	return int(x) + int(_rng.randf() < x - floorf(x))


func _cloud(at: Vector2, side: float, speed: float, size: float) -> void:
	var front := _rng.randf() < 0.55
	var s := size * float(_ground["size"]) * _rng.randf_range(0.70, 1.25)
	var fast := speed * _rng.randf_range(0.55, 1.25)
	# nearer ones lie lower in the picture
	at.y += (_rng.randf_range(4.0, 20.0) if front else _rng.randf_range(-14.0, 0.0)) - s * 0.16
	_add_cloud({"at": at, "way": Vector2(side * fast, -absf(fast) * _rng.randf_range(0.06, 0.42)), "drag": _rng.randf_range(3.6, 5.2), "rise": _rng.randf_range(6.0, 26.0),
			"size": s * 0.55, "grow": _rng.randf_range(1.1, 1.9), "turn": _rng.randf_range(-0.5, 0.5), "spin": side * _rng.randf_range(0.2, 0.9), "life": float(_ground["time"]) * _rng.randf_range(0.65, 1.1), "t": 0.0,
			"kind": _rng.randi() % KINDS, "color": dust.lightened(_rng.randf_range(0.0, 0.14)), "front": front, "left": 1.0})


func _add_cloud(c: Dictionary) -> void:
	if count() < MOST:
		_clouds.append(c)


## Grains, drops and flakes, whatever the ground has.
func _scatter(rule: Dictionary, middle: float, half: float, y: float, much: float) -> void:
	var n := float(rule["grains"]) * much
	var hard := sqrt(float(rule["speed"]) / 300.0)
	for what: String in ["grains", "drops", "flakes"]:
		for i in _many(n * float(_ground[what])):
			if count() >= MOST:
				return
			var u := _rng.randf_range(-1.0, 1.0)
			var g := {"at": Vector2(middle + u * half, y - 2.0), "t": 0.0, "drag": 0.6, "fall": GRAVITY, "front": _rng.randf() < 0.6, "streak": false,
					"way": Vector2((u + _rng.randf_range(-0.5, 0.5)) * 260.0, -_rng.randf_range(140.0, 430.0)) * hard, "life": 0.9, "size": _rng.randf_range(1.2, 3.0), "color": dust.darkened(_rng.randf_range(0.12, 0.38))}
			g["ground"] = y + (_rng.randf_range(4.0, 22.0) if g["front"] else _rng.randf_range(-12.0, 0.0))
			if what == "drops":
				g["way"] *= Vector2(1.15, 1.2)
				g["streak"] = true
				g["size"] = _rng.randf_range(1.8, 3.6)
				g["color"] = Color(dust.lightened(0.72), 0.9)
			elif what == "flakes":
				g["fall"] = 520.0
				g["drag"] = 2.6
				g["life"] = 1.5
				g["size"] = _rng.randf_range(1.4, 3.4)
				g["color"] = Color(dust.lightened(0.35), 0.95)
			_grains.append(g)
	for i in mini(_many(n * 0.10 * float(_ground["drops"])), MOST - count()):
		_rings.append({"at": Vector2(middle + _rng.randf_range(-1.1, 1.1) * half, y + _rng.randf_range(-8.0, 18.0)), "size": _rng.randf_range(40.0, 100.0) * hard, "life": _rng.randf_range(0.45, 0.8), "t": 0.0})


func _process(delta: float) -> void:
	var dt := delta * _fight.player.time_scale
	# before the time goes on: the first picture already shows the whole jolt
	_shift(_jolted())
	for list: Array[Dictionary] in [_clouds, _grains, _rings, _flashes, _jolts]:
		for e in list:
			e["t"] += dt
	var alive := func(e: Dictionary) -> bool: return e["t"] < e["life"]
	_clouds = _clouds.filter(alive)
	_rings = _rings.filter(alive)
	_flashes = _flashes.filter(alive)
	_grains = _grains.filter(func(e: Dictionary) -> bool: return e["t"] < e["life"] and (e["t"] < 0.05 or _where(e).y < e["ground"]))
	_jolts = _jolts.filter(func(e: Dictionary) -> bool: return e["t"] < 2.0 * float(rules["shake"]["time"]))
	for n: Node2D in _mist + _bits + [_light]:
		n.queue_redraw()


## On its way after `t` seconds: thrown, slowed down by the air, pulled down.
static func _where(e: Dictionary) -> Vector2:
	var t: float = e["t"]
	var k: float = e["drag"]
	var at: Vector2 = e["at"] + e["way"] * (1.0 - exp(-k * t)) / k
	at.y += float(e.get("fall", 0.0)) * 0.5 * t * t - float(e.get("rise", 0.0)) * t
	return at


func _draw_clouds(on: Node2D, front: bool) -> void:
	for c in _clouds:
		if c["front"] != front:
			continue
		var u: float = c["t"] / c["life"]
		var s: float = c["size"] * (1.0 + c["grow"] * (1.0 - pow(1.0 - u, 2.2)))
		var kind: int = c["kind"]
		var col: Color = c["color"]
		col.a = c["left"] * (1.0 - u) * minf(1.0, 0.5 + c["t"] * 12.0)
		on.draw_set_transform(_where(c), c["turn"] + c["spin"] * u, Vector2(s, s * 0.86))
		on.draw_texture_rect_region(PUFFS, Rect2(-1.0, -1.0, 2.0, 2.0), Rect2((kind % 4) * CELL, floorf(kind / 4.0) * CELL, CELL, CELL), col)
	on.draw_set_transform(Vector2.ZERO)


func _draw_bits(on: Node2D, front: bool) -> void:
	if not front:
		for r in _rings:
			var u: float = r["t"] / r["life"]
			on.draw_set_transform(r["at"], 0.0, Vector2(1.0, 0.24))
			on.draw_arc(Vector2.ZERO, r["size"] * (0.15 + 0.85 * sqrt(u)), 0.0, TAU, 28, Color(dust.lightened(0.7), 0.8 * (1.0 - u)), 3.6 * (1.0 - 0.5 * u), true)
		on.draw_set_transform(Vector2.ZERO)
	for g in _grains:
		if g["front"] != front:
			continue
		var u: float = g["t"] / g["life"]
		var at := _where(g)
		var col: Color = g["color"]
		col.a *= 1.0 - u * u
		if g["streak"]:
			var before := g.duplicate()
			before["t"] = maxf(g["t"] - 0.022, 0.0)
			on.draw_line(_where(before), at, col, g["size"] * (1.0 - 0.4 * u), true)
		else:
			on.draw_circle(at, g["size"], col, true, -1.0, true)
	if front:
		for h in _flashes:
			_draw_flash(on, h)


## Pointed rays, warm outside and white inside, and a ring with a full hit.
func _draw_flash(on: Node2D, h: Dictionary) -> void:
	var u: float = h["t"] / h["life"]
	var out := 1.0 - pow(1.0 - u, 3.0)      # quickly out, then slower
	var size: float = h["size"]
	for layer in 2:
		var col := Color(1.0, 0.76, 0.28, 0.95) if layer == 0 else Color(1.0, 0.99, 0.90)
		col.a *= 1.0 - u * u
		var slim := 1.0 if layer == 0 else 0.5
		for s: Array in h["spikes"]:
			var dir := Vector2.from_angle(s[0])
			var far: float = size * s[1]
			var from := dir * far * (0.04 + 0.80 * u)
			var to := dir * far * (0.55 + 0.60 * out) * (1.0 if layer == 0 else 0.90)
			var wide: Vector2 = dir.orthogonal() * far * s[2] * (1.0 - 0.8 * u) * slim
			if from.distance_to(to) > 2.0:
				on.draw_colored_polygon(PackedVector2Array([h["at"] + from, h["at"] + from.lerp(to, 0.28) + wide, h["at"] + to, h["at"] + from.lerp(to, 0.28) - wide]), col)
	if h["full"]:
		on.draw_arc(h["at"], size * (0.25 + 0.95 * out), 0.0, TAU, 48, Color(1.0, 0.96, 0.82, 0.60 * (1.0 - u)), 1.0 + 4.0 * (1.0 - u), true)


func _draw_light() -> void:
	for h in _flashes:
		var u: float = h["t"] / h["life"]
		var glow := pow(maxf(1.0 - u * 1.9, 0.0), 1.5)
		for i in 8:
			_light.draw_circle(h["at"], h["size"] * (0.10 + 0.085 * i) * (0.8 + 0.5 * u), Color(1.0, 0.80, 0.52, glow * (0.12 if h["full"] else 0.09)), true, -1.0, true)


# ----------------------------------------------------------------- shake ----
func _jolt(dir: Vector2, much: float) -> void:
	if shaking and much > 0.0:
		_jolts.append({"dir": dir, "much": much, "t": 0.0})


## Each jolt swings to and fro and dies away; first the way the blow goes.
func _jolted() -> Vector2:
	var rule: Dictionary = rules["shake"]
	var sum := Vector2.ZERO
	for j in _jolts:
		var t: float = j["t"]
		sum += j["dir"] * j["much"] * exp(-3.2 * t / float(rule["time"])) * cos(TAU * float(rule["beats"]) * t)
	return sum.limit_length(float(rule["most"]))


## Only the picture is moved, not the fighters: hits, distances and the display
## on top of it know nothing of it.
func _shift(by: Vector2) -> void:
	if is_inside_tree():
		get_viewport().canvas_transform = Transform2D(0.0, by)
