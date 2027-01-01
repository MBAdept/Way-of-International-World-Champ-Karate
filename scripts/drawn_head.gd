class_name DrawnHead
extends Node2D
## Head of an opponent in the drawn look. The drawn frames all show the
## player's figure; tools/characters/drawn_heads.py has measured where its head
## is in each of them and has cut the heads of the other figures out of their
## character sheets, from four sides. For each frame this takes the player's
## head out of the sprite (assets/gi_tint.gdshader), puts the matching view of
## the opponent's head there and lays on top what is in front of it, e.g. a
## shoulder. A ponytail is a picture of its own: it hangs behind the body and
## swings.
##
## look (data/opponents.json): face = figure of art/characters, e.g. "opp05".

const DATA_PATH := "res://assets/heads_drawn/heads.json"
const FACES_PATH := "res://assets/heads_drawn/faces.png"
const BODIES_PATH := "res://assets/heads_drawn/bodies.png"
const TINT := preload("res://assets/gi_tint.gdshader")
enum {VIEW, MIRROR, TURN, SCALE, X, Y, BODY, FRONT}        # entries of a frame
## ponytail: pull towards the ground (1/s2), damping (1/s), how fast (px/s) he
## has to move for the air to push as hard as the ground pulls
const PULL := 90.0
const DAMPING := 5.0
const WIND := 450.0
## how far it can turn at its tie: away from the head, against the head
const OUTWARD := deg_to_rad(110.0)
const INWARD := deg_to_rad(25.0)

static var _data: Dictionary = {}
static var _faces: Texture2D
static var _bodies: Texture2D

## the ponytail behind the body; belongs into the tree before the body sprite
var tail_behind := _picture()
var _face := _picture()
var _tail_before := _picture()
var _front := _picture()
var _views: Dictionary = {}
var _skin := Vector3.ONE
var _view := ""
var _mirror := 1.0
var _turn := 0.0
var _scale := 1.0
var _tie := Vector2.ZERO
var _length := 0.0
var _angle := 0.0           # of the ponytail in the picture, clockwise, 0 = hangs down
var _speed := 0.0
var _last := Vector2.INF
var _wind := Vector2.ZERO


static func _load() -> void:
	if _data.is_empty() and ResourceLoader.exists(FACES_PATH):
		_data = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
		_faces = load(FACES_PATH)
		_bodies = load(BODIES_PATH)


static func has_face(look: Dictionary) -> bool:
	_load()
	return not _data.is_empty() and _data["faces"].has(look.get("face", ""))


## The head of a figure from the front.
static func portrait(face: String) -> Texture2D:
	_load()
	var h: Array = _data["faces"][face]["views"]["front"]["head"]
	var t := AtlasTexture.new()
	t.atlas = _faces
	t.region = Rect2(h[0], h[1], h[2], h[3])
	return t


static func _picture() -> Sprite2D:
	var s := Sprite2D.new()
	s.centered = false
	s.region_enabled = true
	s.region_filter_clip_enabled = true
	s.visible = false
	return s


func _init() -> void:
	for s: Sprite2D in [_face, _tail_before, _front]:
		add_child(s)
	_face.visible = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(tail_behind) and not tail_behind.is_inside_tree():
		tail_behind.free()


## Take over an entry "look" and set what stays the same in every frame.
func wear(look: Dictionary, gi: Color) -> void:
	var f: Dictionary = _data["faces"][look["face"]]
	_views = f["views"]
	_skin = Vector3(f["skin"][0], f["skin"][1], f["skin"][2])
	for s: Sprite2D in [_face, _tail_before, tail_behind]:
		s.texture = _faces
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var m := ShaderMaterial.new()
	m.shader = TINT
	m.set_shader_parameter("gi", Vector3(gi.r, gi.g, gi.b))
	m.set_shader_parameter("gi_amount", 1.0 if gi.a > 0.0 else 0.0)
	m.set_shader_parameter("skin", _skin)
	m.set_shader_parameter("head_radius", 0.0)
	_front.texture = _bodies
	_front.material = m


func set_skin_range(from: float, to: float) -> void:
	(_front.material as ShaderMaterial).set_shader_parameter("skin_from", from)
	(_front.material as ShaderMaterial).set_shader_parameter("skin_to", to)


func hide_all() -> void:
	visible = false
	tail_behind.visible = false
	_last = Vector2.INF


## Head for one frame. at = position of the body sprite. Returns false if there
## is none, then the sprite keeps the head it has.
func show_frame(anim: String, frame: int, at: Vector2, body: ShaderMaterial) -> bool:
	var rows: Array = _data["frames"].get(anim, [])
	if rows.is_empty():
		hide_all()
		return false
	var r: Array = rows[mini(frame, rows.size() - 1)]
	visible = true
	position = at
	var b: Array = r[BODY]
	body.set_shader_parameter("skin", _skin)
	body.set_shader_parameter("head_page", _bodies)
	body.set_shader_parameter("head_at", Vector2(b[0], b[1]))
	body.set_shader_parameter("head_box", Vector4(b[4], b[5], b[2], b[3]))
	_front.visible = r[FRONT] != null
	if _front.visible:
		var f: Array = r[FRONT]
		_front.region_rect = Rect2(f[0], f[1], f[2], f[3])
		_front.position = Vector2(f[4], f[5])
	_view = _data["views"][int(r[VIEW])]
	_mirror = r[MIRROR]
	_turn = deg_to_rad(r[TURN])
	_scale = r[SCALE]
	var v: Dictionary = _views[_view]
	_put(_face, v["head"], Vector2.ZERO)
	_face.transform = _placed(_turn, Vector2(r[X], r[Y]))
	var tail := tail_behind if _view != "back" else _tail_before
	for s: Sprite2D in [tail_behind, _tail_before]:
		s.visible = s == tail and v.has("tail")
	if v.has("tail"):
		var tie := Vector2(v["tie"][0], v["tie"][1])
		_put(tail, v["tail"], tie)
		_tie = _face.transform * tie
		_length = (tail.offset.y + tail.region_rect.size.y) * _scale
		_hang()
	return true


## x, y, width, height on the page, left, top seen from the middle of the head
func _put(s: Sprite2D, p: Array, pivot: Vector2) -> void:
	s.region_rect = Rect2(p[0], p[1], p[2], p[3])
	s.offset = Vector2(p[4], p[5]) - pivot


func _placed(turn: float, to: Vector2) -> Transform2D:
	return Transform2D(Vector2(cos(turn), sin(turn)) * _mirror * _scale, Vector2(-sin(turn), cos(turn)) * _scale, to)


func _process(delta: float) -> void:
	if not visible or _length <= 0.0 or not (tail_behind.visible or _tail_before.visible) or delta <= 0.0:
		return
	# movement of the tie, in the direction the picture looks
	var now := global_position + (_tie * global_transform.get_scale()) * Vector2(signf(global_transform.x.x), 1.0)
	var moved := Vector2.ZERO if _last == Vector2.INF else (now - _last) / delta
	_last = now
	if moved.length() < 3000.0:         # not when he is put somewhere else
		moved.x *= signf(global_transform.x.x)
		_wind = _wind.lerp(moved / WIND, 1.0 - exp(-12.0 * delta))
	var pull := Vector2.DOWN - _wind
	for step in 2:
		_speed += (PULL * pull.dot(Vector2(-cos(_angle), -sin(_angle))) - DAMPING * _speed) * delta * 0.5
		_angle += _speed * delta * 0.5
	_hang()


## Keep the ponytail out of the head and out of the ground, and draw it.
func _hang() -> void:
	var outward := _mirror if _view == "side" else -_mirror
	var low := -INWARD if outward > 0.0 else -OUTWARD
	var high := OUTWARD if outward > 0.0 else INWARD
	if _view == "front" or _view == "back":
		low = -INWARD
		high = INWARD
	var wanted := wrapf(_angle - _turn, -PI, PI)
	var to_head := clampf(wanted, low, high)
	# on the ground it lies down to the side that is free
	var height := -(position.y + _tie.y) + 4.0
	if height < _length:
		var flat := acos(clampf(height / _length, -0.2, 1.0))
		var angle := wrapf(_turn + to_head, -PI, PI)
		if absf(angle) < flat:
			var a := wrapf(flat - _turn, -PI, PI)
			var b := wrapf(-flat - _turn, -PI, PI)
			var miss := func(x: float) -> float: return maxf(low - x, x - high)
			to_head = a if miss.call(a) < miss.call(b) else b
	if not is_equal_approx(wanted, to_head):
		_speed = 0.0
	_angle = _turn + to_head
	var tail := tail_behind if tail_behind.visible else _tail_before
	tail.transform = _placed(_angle, _tie + (position if tail == tail_behind else Vector2.ZERO))
