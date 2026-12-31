class_name HeadLook
extends Node2D
## Hair, beard and skin of an opponent in the Blender look (the drawn look has
## scripts/drawn_head.gd). All opponents share the pictures of the
## fighter; for each frame this finds the matching pictures in assets/heads:
## the bald head goes into the sprite itself (assets/gi_tint.gdshader), beard
## and hair are two layers on top, dyed by assets/hair_tint.gdshader.
##
## look (data/opponents.json): hair and beard = name of a style, hair_color,
## skin (colours). hair "bald" = no hair.

const DATA_PATH := "res://assets/heads/heads.json"
const PAGE_PATH := "res://assets/heads/heads_%d.png"
const HAIR_TINT := preload("res://assets/hair_tint.gdshader")
## colour of the lit skin in the sprite; other skins are mixed relative to it
const SKIN := Color(0.86, 0.70, 0.60)

static var _layers: Dictionary = {}
static var _pages: Array[Texture2D] = []

var _beard := Sprite2D.new()
var _hair := Sprite2D.new()
var _look: Dictionary = {}
var _skin := Vector3.ONE


static func hair_styles() -> Array:
	return _names("hair.")


static func beard_styles() -> Array:
	return _names("beard.")


static func _names(kind: String) -> Array:
	_load()
	return _layers.keys().filter(func(k: String) -> bool: return k.begins_with(kind)).map(
			func(k: String) -> String: return k.trim_prefix(kind))


static func _load() -> void:
	if not _layers.is_empty():
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	_layers = data["layers"]
	for i in int(data["pages"]):
		_pages.append(load(PAGE_PATH % i))


func _init() -> void:
	_load()
	for s: Sprite2D in [_beard, _hair]:
		s.centered = false
		s.region_enabled = true
		s.region_filter_clip_enabled = true
		s.material = ShaderMaterial.new()
		(s.material as ShaderMaterial).shader = HAIR_TINT
		add_child(s)


static func color(rgb: Array) -> Color:
	return Color(rgb[0], rgb[1], rgb[2])


## Take over an entry "look" and set what stays the same in every frame.
func wear(look: Dictionary) -> void:
	_look = look
	var c := color(look["hair_color"])
	for s: Sprite2D in [_beard, _hair]:
		(s.material as ShaderMaterial).set_shader_parameter("hair", c)
	var skin := color(look["skin"])
	_skin = Vector3(skin.r / SKIN.r, skin.g / SKIN.g, skin.b / SKIN.b)


## Pictures for one frame. at = position of the body sprite. Returns false if
## there are none, then the sprite keeps the head it has.
func show_frame(anim: String, frame: int, at: Vector2, body: ShaderMaterial) -> bool:
	var rows: Array = _layers["bald"].get(anim, [])
	visible = not rows.is_empty()
	if not visible:
		return false
	frame = mini(frame, rows.size() - 1)
	var b: Array = rows[frame]
	var page := _pages[int(b[0])]
	body.set_shader_parameter("skin", _skin)
	body.set_shader_parameter("head_page", page)
	body.set_shader_parameter("head_box", Vector4(b[5], b[6], b[3], b[4]))
	body.set_shader_parameter("head_at", Vector2(b[1], b[2]))
	position = at
	_put(_beard, "beard." + String(_look["beard"]), anim, frame)
	_put(_hair, "hair." + String(_look["hair"]), anim, frame)
	return true


func _put(s: Sprite2D, layer: String, anim: String, frame: int) -> void:
	var rows: Array = _layers.get(layer, {}).get(anim, [])
	s.visible = frame < rows.size() and rows[frame] != null
	if s.visible:
		var r: Array = rows[frame]
		s.texture = _pages[int(r[0])]
		s.region_rect = Rect2(r[1], r[2], r[3], r[4])
		s.position = Vector2(r[5], r[6])
