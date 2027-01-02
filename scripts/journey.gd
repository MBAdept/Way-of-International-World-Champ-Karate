class_name Journey
extends Control
## Between two places: the world map. The player flies to the next country, which
## then shows its flag, and a card says where he is. Fire goes on.
##
## The places are listed in data/places.json, the pictures come from
## tools/map/make_map.py.

## he has seen enough, and the picture is black: the level can begin
signal done
## something to hear: "fly" or "land"
signal heard(what: String)

const PLACES_PATH := "res://data/places.json"
const COUNTRIES_PATH := "res://data/countries.json"
const ART := "res://assets/map/"
const FIGHTER := preload("res://scenes/karateka.tscn")
const POSE := &"jump_kick"
const POSE_FRAME := 7

const COL_PAPER := Color(0.93, 0.88, 0.77, 0.98)
const COL_INK := Color(0.13, 0.10, 0.10)
const COL_RED := Color(0.66, 0.09, 0.07)
const COL_GOLD := Color(1.0, 0.86, 0.45)
## width of the map in the units of countries.json
const ROUND := 1920.0
## how close it gets in the end: a small country shall be about NEAR pixels long
const ZOOM := Vector2(1.5, 2.5)
const NEAR := 230.0
## seconds: to black and out of it, before he takes off, the card comes in, and
## how long it stays if the computer plays
const VEIL := 0.3
const START := 0.5
const CARD_IN := 0.45
const AUTO := 4.0
## fire from the fight before does not count that long
const CALM := 0.35
const CARD := Vector2(600, 900)
const EDGE := 56.0

var places: Dictionary = {}
var music := ""
var font: Font
## the computer plays: goes on by itself
var auto := false
## how he looks
var drawn := true
var belt := Color(1, 1, 1, 0)
var figure := ""
var belt_sheen := 0.05

## the place the map shows, "" = none
var to := ""
var _from := ""
var _been: Array = []
var _level := ""
var _head := ""
var _countries: Dictionary = {}
var _t := 0.0                  # since the map has been there, < 0 = on the way to black
var _out := -1.0               # since he has gone on, < 0 = not yet
var _told := false
var _landed := false
var _map_high := 1080.0

# the flight on the map, x is not wrapped around
var _a := Vector2.ZERO
var _b := Vector2.ZERO
var _fly := 0.0                # how long
var _close := 1.5

# camera: this point of the window shows that point of the map
var _anchor := Vector2.ZERO
var _centre := Vector2.ZERO
var _zoom := 1.0

var _sea := ColorRect.new()
var _lands := Control.new()
var _way := Control.new()
var _hero: Karateka = null
var _pin := Control.new()
var _cloth := ColorRect.new()
var _card := Control.new()
var _shape := Land.new()
var _mark := Control.new()
var _veil := ColorRect.new()


## A country on the map or on the card.
class Land:
	extends Control
	var picture: Texture2D
	var rects: Array[Rect2] = []

	func _draw() -> void:
		for r in rects:
			draw_texture_rect(picture, r, false)


func _ready() -> void:
	font = get_theme_default_font()
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PLACES_PATH))
	places = book["places"]
	music = book["music"]
	_countries = JSON.parse_string(FileAccess.get_file_as_string(COUNTRIES_PATH))
	var p: Dictionary = _countries["projection"]
	_map_high = (_north(p["north"]) - _north(p["south"])) * ROUND
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	for c: Control in [_sea, _lands, _way, _pin, _card, _veil]:
		add_child(c)
		c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sea.material = ShaderMaterial.new()
	_sea.material.shader = load(ART + "sea.gdshader")
	_cloth.material = ShaderMaterial.new()
	_cloth.material.shader = load(ART + "cloth.gdshader")
	_pin.add_child(_cloth)
	_card.add_child(_shape)
	_card.add_child(_mark)
	_veil.color = Color.BLACK
	_way.draw.connect(_draw_way)
	_pin.draw.connect(_draw_pin)
	_card.draw.connect(_draw_card)
	_mark.draw.connect(_draw_mark)
	hide()


## been = the places before it, the last one is where he comes from. level = the
## line about the levels there. sudden = nothing to fade out before.
func show_trip(place: String, been: Array, level: String, sudden := false) -> void:
	to = place
	_been = been.duplicate()
	_from = been[-1] if not been.is_empty() else ""
	_level = level
	_head = "Die Reise beginnt" if been.is_empty() else ("Letzte Station" if place == places.keys()[-1] else "Nächste Station")
	_t = -VEIL if not sudden else 0.0
	_out = -1.0
	_told = false
	_landed = false
	_b = on_map(place)
	var code: String = places[place]["country"]
	var body: Array = _countries[code]["body"]
	var land := _box(code).size * Vector2(body[2], body[3])
	_close = clampf(NEAR / maxf(land.x, land.y), ZOOM.x, ZOOM.y)
	_a = _b
	_fly = 0.9
	if _from != "":
		_a = on_map(_from)
		_a.x += roundf((_b.x - _a.x) / ROUND) * ROUND      # the shorter way round
		_fly = 1.3 + _a.distance_to(_b) / ROUND * 2.0
	_sea.material.set_shader_parameter("world", load(ART + "world.jpg"))
	_dress_lands()
	_dress_hero()
	_dress_card()
	show()
	_process(0.0)


func close() -> void:
	to = ""
	hide()
	_sea.material.set_shader_parameter("world", null)      # a big picture
	_undress()


## The level behind it is not to be seen.
func covers() -> bool:
	return visible and _t >= 0.0 and _out < VEIL


## The map still wants something from the player.
func waiting() -> bool:
	return visible and _out < 0.0


func arrived() -> bool:
	return _t >= START + _fly + CARD_IN


## Fire: first everything that is still on its way arrives, then he goes on.
func fire() -> void:
	if not waiting() or _t < CALM:
		return
	if arrived():
		_out = 0.0
	else:
		_t = START + _fly + CARD_IN


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	if _out >= 0.0:
		var before := _out
		_out += delta
		if before < VEIL and _out >= VEIL:
			_out = VEIL
			_undress()
			done.emit()
			return
		if _out >= 2.0 * VEIL:
			close()
			return
	elif auto and _t > START + _fly + CARD_IN + AUTO:
		fire()
	_veil.color.a = clampf(1.0 - _out / VEIL if _out > VEIL else _out / VEIL, 0.0, 1.0) if _out >= 0.0 else clampf(1.0 - absf(_t) / VEIL, 0.0, 1.0)
	if _out >= VEIL:
		_veil.color.a = clampf(2.0 - _out / VEIL, 0.0, 1.0)
	var there := covers()
	for c: Control in [_sea, _lands, _way, _pin, _card]:
		c.visible = there
	if not there:
		return
	if not _told and _t >= START and _from != "":
		_told = true
		if not arrived():
			heard.emit("fly")
	if not _landed and _t >= START + _fly:
		_landed = true
		heard.emit("land")
	_move_camera()
	_place_lands()
	_place_hero()
	_place_pin()
	_place_card()
	_way.queue_redraw()
	_pin.queue_redraw()


# ------------------------------------------------------------------ map ----
## Gall's stereographic projection, in turns around the globe.
static func _north(lat: float) -> float:
	return (1.0 + sqrt(0.5)) * tan(deg_to_rad(lat) * 0.5) / (TAU * sqrt(0.5))


func on_map(place: String) -> Vector2:
	var p: Dictionary = _countries["projection"]
	var at: Array = places[place]["at"]
	return Vector2(fposmod(at[0] - p["west"], 360.0) / 360.0, _north(p["north"]) - _north(at[1])) * ROUND


func on_screen(m: Vector2) -> Vector2:
	return _anchor + (m - _centre) * _zoom


## At first the whole world, then closer to where he goes, beside the card.
func _move_camera() -> void:
	var cover := maxf(size.x / ROUND, size.y / 1080.0)
	var e := smoothstep(0.0, 1.0, clampf((_t - START * 0.5) / (START * 0.5 + _fly + 0.25), 0.0, 1.0))
	var free := size.x - CARD.x - EDGE
	var spot := Vector2(free * 0.5 + (0.0 if _card_right() else CARD.x + EDGE), size.y * 0.54)
	_zoom = cover * lerpf(1.0, _close, e) * (1.0 + 0.012 * maxf(_t - START - _fly, 0.0) / (1.0 + 0.2 * maxf(_t - START - _fly, 0.0)))
	_centre = Vector2((_a.x + _b.x) * 0.5, _map_high * 0.5).lerp(_b, e)
	_anchor = (size * 0.5).lerp(spot, e)
	_anchor.y = clampf(_anchor.y, size.y - (_map_high - _centre.y) * _zoom, _centre.y * _zoom)
	var m := _sea.material as ShaderMaterial
	m.set_shader_parameter("window", size)
	m.set_shader_parameter("map_size", Vector2(ROUND, _map_high))
	m.set_shader_parameter("anchor", _anchor)
	m.set_shader_parameter("centre", _centre)
	m.set_shader_parameter("zoom", _zoom)
	m.set_shader_parameter("spot", on_screen(_b))
	m.set_shader_parameter("dim", 0.5 * smoothstep(0.0, 0.8, _t - START - _fly))


func _dress_lands() -> void:
	for c in _lands.get_children():
		c.free()
	for id: String in _been:
		if id != to:
			_lands.add_child(_land(id, false))
	_lands.add_child(_land(to, true))


func _land(id: String, flag: bool) -> Land:
	var code: String = places[id]["country"]
	var land := Land.new()
	land.name = id
	land.picture = load(ART + code + "_map.png")
	land.material = ShaderMaterial.new()
	land.material.shader = load(ART + "land.gdshader")
	var box := _box(code)
	if flag:
		var b: Array = _countries[code]["body"]
		_hang(land, id, Rect2(b[0], b[1], b[2], b[3]))
		land.material.set_shader_parameter("from", (on_map(id) - box.position) / box.size)
		land.material.set_shader_parameter("ratio", box.size.x / box.size.y)
	else:
		land.material.set_shader_parameter("flag_amount", 0.0)
		land.material.set_shader_parameter("line", Color(1.0, 0.88, 0.55, 0.75))
		land.material.set_shader_parameter("line_width", 1.0)
	return land


## The flag on a country: as much of it as fits, squeezed only a little.
func _hang(land: Land, id: String, body: Rect2) -> void:
	var flag: Texture2D = load(ART + places[id]["country"] + "_flag.png")
	var shape := body.size * land.picture.get_size()
	var fit := (shape.x / shape.y) / (float(flag.get_width()) / flag.get_height())
	var part := Vector2(minf(pow(fit, 0.55), 1.0), minf(pow(1.0 / fit, 0.55), 1.0))
	if fit > 0.85 and fit < 1.18:
		part = Vector2.ONE
	var left := clampf(float(places[id]["flag"]) - part.x * 0.5, 0.0, 1.0 - part.x)
	var m := land.material as ShaderMaterial
	m.set_shader_parameter("flag", flag)
	m.set_shader_parameter("flag_part", Vector4(left, (1.0 - part.y) * 0.5, part.x, part.y))
	m.set_shader_parameter("body", Vector4(body.position.x, body.position.y, body.size.x, body.size.y))


func _box(code: String) -> Rect2:
	var b: Array = _countries[code]["map"]
	return Rect2(b[0], b[1], b[2], b[3])


func _place_lands() -> void:
	for land: Land in _lands.get_children():
		var box := _box(places[String(land.name)]["country"])
		var turn := roundf((_centre.x - box.get_center().x) / ROUND) * ROUND
		land.rects.clear()
		for more: float in [-ROUND, 0.0, ROUND]:           # it may show at both ends
			var r := Rect2(on_screen(box.position + Vector2(turn + more, 0)), box.size * _zoom)
			if r.end.x > 0.0 and r.position.x < size.x:
				land.rects.append(r)
		land.queue_redraw()
	var m := (_lands.get_child(-1) as Land).material as ShaderMaterial
	var s := _t - START - _fly
	m.set_shader_parameter("spread", clampf(s / 0.7, 0.0, 1.0))
	m.set_shader_parameter("glow", 0.42 + 0.28 * sin(_t * 3.4))
	m.set_shader_parameter("line_width", 1.6)


# --------------------------------------------------------------- flight ----
static func _curve(a: Vector2, b: Vector2, s: float) -> Vector2:
	var up := Vector2(0.0, -28.0 - 0.30 * a.distance_to(b))
	var m := (a + b) * 0.5 + up
	return a.lerp(m, s).lerp(m.lerp(b, s), s)


func _progress() -> float:
	return smoothstep(0.0, 1.0, clampf((_t - START) / _fly, 0.0, 1.0)) if _from != "" else 1.0


func _draw_way() -> void:
	var near := func(m: Vector2) -> Vector2: return Vector2(m.x + roundf((_centre.x - m.x) / ROUND) * ROUND, m.y)
	for i in range(1, _been.size()):
		var a := on_map(_been[i - 1])
		var b := on_map(_been[i])
		a.x += roundf((b.x - a.x) / ROUND) * ROUND
		for more: float in [-ROUND, 0.0, ROUND]:
			_dashes(a + Vector2(more, 0), b + Vector2(more, 0), 1.0, 2.2, Color(1, 0.95, 0.80, 0.42))
	for id: String in _been:
		var p := on_screen(near.call(on_map(id)))
		_way.draw_circle(p, 7.0, Color(0.08, 0.10, 0.16, 0.75), true, -1.0, true)
		_way.draw_circle(p, 4.6, COL_GOLD, true, -1.0, true)
	if _from == "":
		return
	_dashes(_a, _b, _progress(), 4.2, Color(1, 0.98, 0.90))


func _dashes(a: Vector2, b: Vector2, until: float, width: float, color: Color) -> void:
	var steps := maxi(int(a.distance_to(b) / 2.0), 12)
	var way := 0.0
	var last := _curve(a, b, 0.0)
	var dash: PackedVector2Array = []
	for i in range(1, steps + 1):
		var s := float(i) / steps
		if s > until:
			break
		var p := _curve(a, b, s)
		way += last.distance_to(p)
		last = p
		if fmod(way, 15.0) < 9.0:
			dash.append(on_screen(p))
		else:
			_dash(dash, width, color)
			dash = []
	_dash(dash, width, color)


func _dash(points: PackedVector2Array, width: float, color: Color) -> void:
	if points.size() > 1:
		_way.draw_polyline(points, Color(0.05, 0.08, 0.14, 0.55 * color.a), width + 3.0, true)
		_way.draw_polyline(points, color, width, true)


func _dress_hero() -> void:
	if _hero != null:
		_hero.free()
		_hero = null
	if _from == "":
		return
	_hero = FIGHTER.instantiate()
	_hero.facing = 1 if _b.x >= _a.x else -1
	add_child(_hero)
	move_child(_hero, _pin.get_index())
	_hero.belt_sheen = belt_sheen
	_hero.belt = belt
	if figure != "":
		Roster.dress(_hero, figure)
	_hero.drawn = drawn
	_hero.shadow.hide()
	_hero._play(POSE)
	_hero.sprite.pause()
	_hero.sprite.frame = POSE_FRAME
	_hero.sprite.position = Vector2.ZERO
	_hero.set_process(false)


func _place_hero() -> void:
	if _hero == null:
		return
	var s := _progress()
	var gone := clampf((_t - START - _fly) / 0.22, 0.0, 1.0)
	_hero.visible = gone < 1.0
	_hero.modulate.a = minf(1.0 - gone, clampf(_t / 0.3, 0.0, 1.0))
	var p := on_screen(_curve(_a, _b, s))
	var toward := on_screen(_curve(_a, _b, minf(s + 0.02, 1.0))) - on_screen(_curve(_a, _b, maxf(s - 0.02, 0.0)))
	_hero.rotation = clampf(toward.angle() if _hero.facing > 0 else wrapf(toward.angle() - PI, -PI, PI), -0.5, 0.5) * 0.45
	_hero.scale = Vector2.ONE * (0.30 + 0.10 * sin(PI * s)) * (size.y / 1080.0)
	_hero.position = p + Vector2(0, 205.0).rotated(_hero.rotation) * _hero.scale.y


func _undress() -> void:
	if _hero != null:
		_hero.queue_free()
		_hero = null
	for c in _lands.get_children():
		c.queue_free()
		_lands.remove_child(c)


## The flag on its pole, rammed into the place.
func _rise() -> float:
	var s := clampf((_t - START - _fly) / 0.42, 0.0, 1.0)
	return 1.0 + 2.7 * pow(s - 1.0, 3.0) + 1.7 * pow(s - 1.0, 2.0) if s > 0.0 else 0.0


func _place_pin() -> void:
	var flag: Texture2D = load(ART + places[to]["country"] + "_flag.png")
	var up := _rise()
	_cloth.visible = up > 0.02
	var high := 104.0
	var wide := high * flag.get_width() / flag.get_height()
	_cloth.size = Vector2(wide, high * 1.4)
	_cloth.scale = Vector2(up, up)
	_cloth.position = on_screen(_b) + Vector2(2.0, -196.0 - high * 0.2) * up
	_cloth.material.set_shader_parameter("flag", flag)


func _draw_pin() -> void:
	var p := on_screen(_b)
	var s := _t - START - _fly
	if s < 0.0:
		return
	for k in 2:
		var r := fmod(s * 0.7 + k * 0.5, 1.0)
		_pin.draw_arc(p, 8.0 + 46.0 * r, 0.0, TAU, 48, Color(1, 0.95, 0.75, 0.85 * (1.0 - r)), 3.0, true)
	_pin.draw_circle(p, 7.5, Color(0.08, 0.08, 0.12, 0.85), true, -1.0, true)
	_pin.draw_circle(p, 4.8, Color(1, 0.97, 0.88), true, -1.0, true)
	var top := p + Vector2(0, -202.0) * _rise()
	_pin.draw_line(p, top, Color(0.10, 0.08, 0.08, 0.9), 7.0, true)
	_pin.draw_line(p, top, Color(0.94, 0.88, 0.74), 3.6, true)
	_pin.draw_circle(top, 7.0, Color(0.10, 0.08, 0.08, 0.9), true, -1.0, true)
	_pin.draw_circle(top, 5.0, COL_GOLD, true, -1.0, true)


# ----------------------------------------------------------------- card ----
func _card_right() -> bool:
	return places[to]["side"] == "right"


## The country big on the card.
func _dress_card() -> void:
	var code: String = places[to]["country"]
	_shape.picture = load(ART + code + "_card.png")
	_shape.material = ShaderMaterial.new()
	_shape.material.shader = load(ART + "land.gdshader")
	var margin := Vector2.ONE * float(_countries[code]["card"][4]) / _shape.picture.get_size()
	_hang(_shape, to, Rect2(Vector2.ZERO, Vector2.ONE).grow_individual(-margin.x, -margin.y, -margin.x, -margin.y))
	_shape.material.set_shader_parameter("line", Color(COL_INK, 0.9))
	_shape.material.set_shader_parameter("line_width", 1.5)
	_shape.material.set_shader_parameter("shadow", 0.38)
	_shape.rects.assign([_shape_rect()])
	_shape.queue_redraw()


func _place_card() -> void:
	var s := clampf((_t - START - _fly) / CARD_IN, 0.0, 1.0)
	var e := 1.0 - pow(1.0 - s, 3.0)
	_card.modulate.a = e
	_card.set_anchors_preset(Control.PRESET_TOP_LEFT)
	_card.size = CARD
	var x := size.x - CARD.x - EDGE if _card_right() else EDGE
	_card.position = Vector2(x + (1.0 - e) * (90.0 if _card_right() else -90.0), (size.y - CARD.y) * 0.5)
	if s > 0.0:
		_card.queue_redraw()
		_mark.queue_redraw()


func _draw_card() -> void:
	var here: Dictionary = places[to]
	_card.draw_rect(Rect2(Vector2(7, 9), CARD), Color(0, 0, 0, 0.35))
	_card.draw_rect(Rect2(Vector2.ZERO, CARD), COL_PAPER)
	_card.draw_rect(Rect2(Vector2.ZERO, CARD).grow(-7.0), Color(COL_INK, 0.35), false, 2.0)
	_line(62.0, _head, 27, COL_RED)
	_line(128.0, here["name"], 60, COL_INK)
	_line(172.0, here["land"], 33, Color(COL_INK, 0.72))
	var lines := _even_lines(here["info"], 30, CARD.x - 90.0)
	for i in lines.size():
		_line(690.0 + 42.0 * (i - (lines.size() - 1) * 0.5), lines[i], 30, COL_INK)
	_card.draw_line(Vector2(200, 790), Vector2(CARD.x - 200, 790), Color(COL_INK, 0.25), 2.0)
	_line(828.0, _level, 26, Color(COL_INK, 0.72))
	if arrived():
		_line(868.0, "Feuer: weiter", 26, Color(COL_RED, 0.65 + 0.35 * sin(_t * 4.0)))


## As few lines as possible, and those about equally long.
func _even_lines(text: String, font_size: int, room: float) -> PackedStringArray:
	var lines := _broken(text, font_size, room)
	for w in range(int(room) - 10, 200, -10):
		var closer := _broken(text, font_size, w)
		if closer.size() > lines.size():
			break
		lines = closer
	return lines


func _broken(text: String, font_size: int, room: float) -> PackedStringArray:
	var lines: PackedStringArray = [""]
	for word in text.split(" "):
		var longer := (lines[-1] + " " + word).strip_edges()
		if lines[-1] != "" and font.get_string_size(longer, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x > room:
			lines.append(word)
		else:
			lines[-1] = longer
	return lines


func _shape_rect() -> Rect2:
	var pic := _shape.picture.get_size()
	var k := minf((CARD.x - 70.0) / pic.x, 372.0 / pic.y)
	return Rect2(Vector2(CARD.x * 0.5, 378.0) - pic * k * 0.5, pic * k)


func _draw_mark() -> void:
	var c: Array = _countries[places[to]["country"]]["card"]
	var at: Array = places[to]["at"]
	var r := _shape_rect()
	var p := r.position + Vector2(c[4] + (at[0] - c[0]) * c[2], c[4] + (c[1] - at[1]) * c[3]) * r.size.x / _shape.picture.get_width()
	var s := fmod(_t * 0.8, 1.0)
	_mark.draw_arc(p, 9.0 + 20.0 * s, 0.0, TAU, 40, Color(COL_INK, 0.8 * (1.0 - s)), 3.0, true)
	_mark.draw_circle(p, 10.0, Color(1, 0.98, 0.92), true, -1.0, true)
	_mark.draw_circle(p, 6.5, COL_INK, true, -1.0, true)


func _line(y: float, text: String, font_size: int, color: Color) -> void:
	var room := CARD.x - 70.0
	var wide := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	if wide > room:
		font_size = int(font_size * room / wide)
	_card.draw_string(font, Vector2(0, y), text, HORIZONTAL_ALIGNMENT_CENTER, CARD.x, font_size, color)
