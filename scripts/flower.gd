class_name Flower
extends Node2D
## A single carnation that somebody carries: this node is the place where it is held,
## its rotation the way the stem points. Made by tools/blender/bull.py, like the bull.

const LIFT := Karateka.SHADOW_LIFT
const SQUASH := Karateka.SHADOW_SQUASH

## height of the ground under it, for the shadow
var ground := 900.0

static var _picture: Dictionary = {}

var _sheet: Texture2D = preload(Bull.SHEET)


func _init() -> void:
	if _picture.is_empty():
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Bull.DATA))
		_picture = data["frames"][int(data["moves"]["flower"]["first"])]
	visible = false


## angle: 0 = upright, positive = it leans to the right.
func put(at: Vector2, angle: float) -> void:
	visible = true
	position = at
	rotation = angle
	queue_redraw()


## The tip of the blossom in the picture.
func blossom() -> Vector2:
	var p: Dictionary = _picture["points"]
	return transform * Vector2(p["blossom"][0] - p["grip"][0], p["grip"][1] - p["blossom"][1])


func _draw() -> void:
	var at: Array = _picture["at"]
	var grip: Array = _picture["points"]["grip"]
	var from := Rect2(at[0], at[1], at[2], at[3])
	var to := Rect2(Vector2(_picture["corner"][0] - grip[0], _picture["corner"][1] + grip[1]), from.size)
	# the same picture, squashed onto the ground, as with the fighters
	var flat := Transform2D(Vector2(1, 0), Vector2(0, -SQUASH), Vector2(0, ground * (1.0 + SQUASH) - LIFT))
	draw_set_transform_matrix(transform.affine_inverse() * flat * transform)
	draw_texture_rect_region(_sheet, to, from, Bull.SHADOW)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	draw_texture_rect_region(_sheet, to, from)
