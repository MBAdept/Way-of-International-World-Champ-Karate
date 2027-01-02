class_name Balloon
extends Node2D
## A speech balloon: opens from the mouth of whoever carries this node and stays
## until something else or nothing is said.

## letters, room around them, time to open
const LETTERS := 34
const ROOM := Vector2(30.0, 20.0)
const POP := 0.12
const PAPER := Color(0.99, 0.98, 0.94)
const INK := Color(0.10, 0.09, 0.12)

## "" = nothing
var text := ""
## width of a line
var line := 330.0

var _mouth := Vector2.ZERO
var _side := 1
var _open := 0.0
var _font := FontVariation.new()


func _init() -> void:
	z_index = 20      # in front of the fighters
	_font.base_font = ThemeDB.fallback_font
	_font.variation_embolden = 0.7


## mouth: seen from this node; side: the balloon is to the right (1) or left (-1) of it.
func say(words: String, mouth := Vector2.ZERO, side := 1) -> void:
	if words == text:
		return
	text = words
	_mouth = mouth
	_side = side
	_open = 0.0
	queue_redraw()


## From the mouth to the far edge, with these words in it.
func reach(words: String) -> float:
	return 74.0 + _size(words).x + 2.0 * ROOM.x


func _size(words: String) -> Vector2:
	return _font.get_multiline_string_size(words, HORIZONTAL_ALIGNMENT_CENTER, line, LETTERS)


func _process(delta: float) -> void:
	if text != "" and _open < POP:
		_open += delta
		queue_redraw()


func _draw() -> void:
	if text == "":
		return
	var words := _size(text)
	var box := Rect2(Vector2.ZERO, words + 2.0 * ROOM)
	box.position = Vector2(_mouth.x + _side * 74.0 - (box.size.x if _side < 0 else 0.0), _mouth.y - box.size.y - 52.0)
	var root := Vector2(box.end.x - 54.0 if _side < 0 else box.position.x + 54.0, box.end.y - 3.0)
	# it opens from his mouth
	var grow := clampf(_open / POP, 0.05, 1.0)
	grow += 0.10 * sin(grow * PI)
	draw_set_transform(_mouth * (1.0 - grow), 0.0, Vector2.ONE * grow)
	var tip := _mouth + Vector2(_side * 30.0, -4.0)
	var tail := PackedVector2Array([root + Vector2(-21, 0), tip, root + Vector2(21, 0)])
	var shade := StyleBoxFlat.new()
	shade.bg_color = PAPER
	shade.border_color = INK
	shade.set_border_width_all(5)
	shade.set_corner_radius_all(int(minf(box.size.y * 0.5, 38.0)))
	draw_style_box(shade, box)
	draw_colored_polygon(tail, PAPER)
	draw_polyline(tail, INK, 5.0, true)
	draw_multiline_string(_font, box.position + ROOM + Vector2(0, _font.get_ascent(LETTERS)), text,
			HORIZONTAL_ALIGNMENT_CENTER, words.x, LETTERS, -1, INK)
