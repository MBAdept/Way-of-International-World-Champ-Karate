class_name BeltLook
extends RefCounted
## Where the belt is in a frame: assets/belt has a mask for each picture of both
## looks, cut to the belt and packed on one page per look by
## tools/characters/belts.py. The colour is up to assets/gi_tint.gdshader.

const DATA_PATH := "res://assets/belt/belts.json"
const PAGE_PATH := "res://assets/belt/%s.png"

static var _boxes: Dictionary = {}
static var _pages: Dictionary = {}


static func _load() -> void:
	if not _boxes.is_empty():
		return
	_boxes = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	for set_name: String in _boxes:
		_pages[set_name] = load(PAGE_PATH % set_name)


## [x and y on the page, width, height, left, top seen from the fighter's
## origin], [] = the belt cannot be seen in this frame
static func box(anim: String, frame: int, drawn: bool) -> Array:
	_load()
	var rows: Array = _boxes["drawn" if drawn else "blender"].get(anim, [])
	return rows[frame] if frame < rows.size() else []


static func show_frame(anim: String, frame: int, drawn: bool, body: ShaderMaterial) -> void:
	var b := box(anim, frame, drawn)
	body.set_shader_parameter("belt_amount", 0.0 if b.is_empty() else 1.0)
	if b.is_empty():
		return
	body.set_shader_parameter("belt_page", _pages["drawn" if drawn else "blender"])
	body.set_shader_parameter("belt_box", Vector4(b[4], b[5], b[2], b[3]))
	body.set_shader_parameter("belt_at", Vector2(b[0], b[1]))
