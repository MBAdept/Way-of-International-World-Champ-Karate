extends Node2D
## Stage "dojo": simple original backdrop drawn in code, a hall with paper
## windows, a dark wooden wainscot and a polished plank floor.
## data/stages.json gives it different times of day (apply).

const FLOOR_Y := 716.0
const RAIL_Y := 470.0
const BEAM_Y := 128.0
const X0 := -1600.0
const X1 := 3520.0
const BAY := 640.0
## left edge of the bay with the scroll (the fighter starts in front of it)
const ORIGIN := 960.0

const WOOD_DARK := Color(0.19, 0.12, 0.09)
const WOOD_RAIL := Color(0.36, 0.24, 0.16)

var paper := Color(0.90, 0.80, 0.58)
var light := Color(1.0, 0.88, 0.62, 0.20)
var wall := Color(0.33, 0.37, 0.35)


## Values of "look" in data/stages.json; missing ones keep the midday colours.
func apply(look: Dictionary) -> void:
	paper = _color(look, "paper", paper)
	light = _color(look, "light", light)
	wall = _color(look, "wall", wall)
	modulate = _color(look, "dim", Color.WHITE)
	queue_redraw()


func _color(look: Dictionary, key: String, fallback: Color) -> Color:
	if not look.has(key):
		return fallback
	var c: Array = look[key]
	return Color(c[0], c[1], c[2], c[3] if c.size() > 3 else 1.0)


func _quad(x0: float, y0: float, x1: float, y1: float, top: Color, bottom: Color) -> void:
	draw_polygon(PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(x0, y1)]),
			PackedColorArray([top, top, bottom, bottom]))


func _draw() -> void:
	# plaster wall
	_quad(X0, -600, X1, RAIL_Y, wall.darkened(0.36), wall)
	# wainscot (the fighter's torso stands in front of this dark band)
	_quad(X0, RAIL_Y, X1, FLOOR_Y, Color(0.29, 0.19, 0.13), Color(0.21, 0.14, 0.10))
	var x := X0
	while x < X1:
		draw_line(Vector2(x, RAIL_Y + 22), Vector2(x, FLOOR_Y), Color(0.10, 0.06, 0.05, 0.55), 2.0)
		draw_line(Vector2(x + 3, RAIL_Y + 22), Vector2(x + 3, FLOOR_Y), Color(1, 0.8, 0.6, 0.05), 2.0)
		x += 80.0

	# bays: paper windows, the middle one carries a scroll
	var first := int(floor((X0 - ORIGIN) / BAY))
	var last := int(ceil((X1 - ORIGIN) / BAY))
	for i in range(first, last):
		var bx := ORIGIN + i * BAY
		if i == 0:
			_scroll(bx + BAY * 0.5)
		else:
			_window(bx + 46.0, bx + BAY - 46.0)
	# rail, top beam, posts
	_quad(X0, RAIL_Y, X1, RAIL_Y + 22, WOOD_RAIL.lightened(0.12), WOOD_RAIL.darkened(0.25))
	_quad(X0, BEAM_Y - 34, X1, BEAM_Y, WOOD_RAIL.darkened(0.2), WOOD_DARK)
	for i in range(first, last + 1):
		var px := ORIGIN + i * BAY
		_quad(px - 23, -600, px + 23, FLOOR_Y, WOOD_DARK.lightened(0.06), WOOD_DARK)
		draw_line(Vector2(px - 21, -600), Vector2(px - 21, FLOOR_Y), Color(1, 0.85, 0.65, 0.10), 2.0)

	# floor
	var c_far := Color(0.60, 0.43, 0.27)
	var c_near := Color(0.40, 0.27, 0.17)
	_quad(X0, FLOOR_Y, X1, 1700, c_far, c_near)
	# light of the windows on the polished planks
	for i in range(first, last):
		if i == 0:
			continue
		var bx := ORIGIN + i * BAY
		var a := light
		var z := Color(light, 0.0)
		draw_polygon(PackedVector2Array([Vector2(bx + 60, FLOOR_Y), Vector2(bx + BAY - 60, FLOOR_Y),
				Vector2(bx + BAY - 20, FLOOR_Y + 210), Vector2(bx + 20, FLOOR_Y + 210)]), PackedColorArray([a, a, z, z]))
	# plank seams running towards the vanishing point, a few cross joints
	var vp := Vector2(960, FLOOR_Y - 330.0)
	for i in range(-60, 61):
		var bx := 960.0 + i * 150.0
		var k := (FLOOR_Y - vp.y) / (1700.0 - vp.y)
		draw_line(Vector2(vp.x + (bx - vp.x) * k, FLOOR_Y), Vector2(bx, 1700), Color(0.14, 0.08, 0.06, 0.42), 2.0, true)
	var yy := FLOOR_Y
	var step := 11.0
	while yy < 1700.0:
		draw_line(Vector2(X0, yy), Vector2(X1, yy), Color(0.14, 0.08, 0.06, 0.16), 1.5)
		step *= 1.42
		yy += step
	# skirting board and its contact shadow
	_quad(X0, FLOOR_Y - 14, X1, FLOOR_Y, WOOD_DARK.lightened(0.05), WOOD_DARK.darkened(0.3))
	_quad(X0, FLOOR_Y, X1, FLOOR_Y + 26, Color(0, 0, 0, 0.30), Color(0, 0, 0, 0.0))
	# the hall gets darker towards the ceiling
	_quad(X0, -600, X1, RAIL_Y, Color(0.02, 0.02, 0.05, 0.55), Color(0.02, 0.02, 0.05, 0.0))


func _window(x0: float, x1: float) -> void:
	var y0 := BEAM_Y + 26.0
	var y1 := RAIL_Y - 30.0
	draw_rect(Rect2(x0 - 10, y0 - 10, x1 - x0 + 20, y1 - y0 + 20), WOOD_DARK)
	_quad(x0, y0, x1, y1, paper.darkened(0.10), paper.lightened(0.10))
	# soft glow in the middle of the paper
	var cx := (x0 + x1) * 0.5
	var g := Color(paper.lightened(0.5), 0.22)
	var z := Color(g, 0.0)
	draw_polygon(PackedVector2Array([Vector2(x0, y0), Vector2(cx, y0), Vector2(cx, y1), Vector2(x0, y1)]),
			PackedColorArray([z, g, g, z]))
	draw_polygon(PackedVector2Array([Vector2(cx, y0), Vector2(x1, y0), Vector2(x1, y1), Vector2(cx, y1)]),
			PackedColorArray([g, z, z, g]))
	# lattice
	var cols := 6
	var rows := 4
	for c in range(1, cols):
		var lx := lerpf(x0, x1, c / float(cols))
		draw_line(Vector2(lx, y0), Vector2(lx, y1), WOOD_DARK.lightened(0.08), 5.0 if c == cols / 2 else 3.0)
	for r in range(1, rows):
		var ly := lerpf(y0, y1, r / float(rows))
		draw_line(Vector2(x0, ly), Vector2(x1, ly), WOOD_DARK.lightened(0.08), 3.0)


func _scroll(cx: float) -> void:
	var y0 := BEAM_Y + 40.0
	var y1 := RAIL_Y - 36.0
	var w := 96.0
	draw_rect(Rect2(cx - w - 6, y0 + 8, 2 * w + 16, y1 - y0), Color(0, 0, 0, 0.22))
	_quad(cx - w, y0, cx + w, y1, Color(0.80, 0.74, 0.62), Color(0.70, 0.64, 0.52))
	draw_rect(Rect2(cx - w, y0, 2 * w, 30), Color(0.34, 0.16, 0.14))
	draw_rect(Rect2(cx - w, y1 - 30, 2 * w, 30), Color(0.34, 0.16, 0.14))
	draw_rect(Rect2(cx - w - 10, y0 - 8, 2 * w + 20, 10), WOOD_DARK)
	draw_rect(Rect2(cx - w - 10, y1 - 2, 2 * w + 20, 12), WOOD_DARK)
	# brush circle
	var c := Vector2(cx, (y0 + y1) * 0.5)
	var ink := Color(0.10, 0.09, 0.10, 0.92)
	draw_arc(c, 54.0, deg_to_rad(-60.0), deg_to_rad(250.0), 48, ink, 13.0, true)
	draw_arc(c, 57.0, deg_to_rad(120.0), deg_to_rad(262.0), 32, ink, 7.0, true)
	draw_arc(c, 51.0, deg_to_rad(-60.0), deg_to_rad(20.0), 24, Color(0.10, 0.09, 0.10, 0.55), 5.0, true)
