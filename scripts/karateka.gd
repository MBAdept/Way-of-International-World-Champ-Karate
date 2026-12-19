class_name Karateka
extends Node2D
## The fighter: plays the pre-rendered sprite animations and applies the root
## motion (travel, jump height, turning) that the Blender pipeline exported to
## assets/karateka/karateka.json.
##
## Two looks: the Blender render, and the drawn figure from the motion test
## (assets/karateka_drawn). The drawn set has only some animations; the others
## are shown from the Blender render. Both share timing, travel, body points
## and hit windows.

signal move_started(anim: StringName)
signal move_finished(anim: StringName)

const META_PATH := "res://assets/karateka/karateka.json"
const DRAWN_PATH := "res://assets/karateka_drawn/drawn_frames.tres"
const SHADOW_SQUASH := 0.17
## the shadow is tucked a little under the soles so it does not look detached
const SHADOW_LIFT := 7.0

## 1 = looking right, -1 = looking left
@export var facing: int = 1:
	set(value):
		facing = 1 if value >= 0 else -1
		if is_node_ready():
			visual.scale.x = facing
@export var min_x: float = 220.0
@export var max_x: float = 1700.0
## playback speed (1 = normal, e.g. 0.25 for slow motion)
@export var time_scale: float = 1.0
## show the drawn figure where the drawn set has the animation
@export var drawn: bool = false:
	set(value):
		drawn = value
		if is_node_ready():
			_swap_frames()

@onready var visual: Node2D = $Visual
@onready var sprite: AnimatedSprite2D = $Visual/Sprite
@onready var shadow: AnimatedSprite2D = $Visual/Shadow

var meta: Dictionary = {}
var anims: Dictionary = {}
var _frames_blender: SpriteFrames
var _frames_drawn: SpriteFrames
var current: StringName = &"idle"
## a one-shot move is playing and cannot be interrupted
var busy := false
## -1 walking backward, 1 forward, 0 standing
var walking := 0
## Set by the controller while the input of the running technique is still
## pressed: a standing punch or kick then stays in its hit pose.
var hold := false
var _stopping := false
var _holding := false


func _ready() -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
	anims = meta["animations"]
	_frames_blender = sprite.sprite_frames
	if ResourceLoader.exists(DRAWN_PATH):
		_frames_drawn = load(DRAWN_PATH)
	var anchor := Vector2(meta["anchor"][0], meta["anchor"][1])
	for s: AnimatedSprite2D in [sprite, shadow]:
		s.centered = false
		s.offset = -anchor
	# cheap projected shadow: the same frame, squashed onto the ground
	shadow.scale = Vector2(1.0, -SHADOW_SQUASH)
	shadow.modulate = Color(0.02, 0.03, 0.08, 0.30)
	visual.scale.x = facing
	sprite.animation_finished.connect(_on_animation_finished)
	sprite.animation_looped.connect(_on_animation_looped)
	_play(&"idle")


func has_move(anim: StringName) -> bool:
	return anims.has(String(anim))


func info(anim: StringName) -> Dictionary:
	return anims.get(String(anim), {})


## The drawn set has this animation.
func has_drawn(anim: StringName) -> bool:
	return _frames_drawn != null and _frames_drawn.has_animation(anim)


## Number of animations the drawn set has, of all animations.
func drawn_count() -> Vector2i:
	var n := 0
	for anim: String in anims:
		if has_drawn(anim):
			n += 1
	return Vector2i(n, anims.size())


## The animation on screen is shown in the drawn look.
func showing_drawn() -> bool:
	return sprite.sprite_frames == _frames_drawn


func _frames_for(anim: StringName) -> SpriteFrames:
	return _frames_drawn if drawn and has_drawn(anim) else _frames_blender


## Switch the look of the running animation without restarting it.
func _swap_frames() -> void:
	var frames := _frames_for(current)
	if sprite.sprite_frames == frames:
		return
	var f := sprite.frame
	var p := sprite.frame_progress
	sprite.sprite_frames = frames
	sprite.play(current)
	sprite.set_frame_and_progress(f, p)
	_sync_shadow()


## Start a one-shot move. Returns false while another move is still running.
func play_move(anim: StringName) -> bool:
	if busy or not has_move(anim):
		return false
	if anims[String(anim)]["loop"]:
		return false
	walking = 0
	_stopping = false
	busy = true
	_play(anim)
	move_started.emit(anim)
	return true


## dir: 1 forward, -1 backward, 0 stop. Walking is relative to the facing.
func walk(dir: int) -> void:
	if busy:
		return
	if dir == 0:
		if walking != 0:
			_stopping = true      # finish the current step, then stand
		return
	_stopping = false
	if walking != dir:
		walking = dir
		_play(&"walk_forward" if dir > 0 else &"walk_backward")


func stop_now() -> void:
	if busy:
		return
	walking = 0
	_stopping = false
	_play(&"idle")


func _play(anim: StringName) -> void:
	current = anim
	sprite.position = Vector2.ZERO
	shadow.position = Vector2(0.0, -SHADOW_LIFT)
	sprite.speed_scale = time_scale
	var frames := _frames_for(anim)
	sprite.sprite_frames = frames
	shadow.sprite_frames = frames
	sprite.play(anim)
	_sync_shadow()


func _process(delta: float) -> void:
	_holding = false
	if busy and hold:
		var st: Dictionary = anims[String(current)].get("strike", {})
		_holding = st.get("hold", false) and sprite.frame == int(st["to"])
	sprite.speed_scale = 0.0 if _holding else time_scale * (1.7 if _stopping else 1.0)
	if walking != 0 and not busy:
		var a: Dictionary = anims[String(current)]
		position.x += facing * float(a["speed"]) * delta * sprite.speed_scale
		position.x = clampf(position.x, min_x, max_x)
	elif busy:
		var a: Dictionary = anims[String(current)]
		var travel: Array = a["travel"]
		var t: Array = travel[mini(sprite.frame, travel.size() - 1)]
		sprite.position = Vector2(t[0], -t[1])
		# the shadow stays on the ground and drifts a little with the height
		shadow.position = Vector2(t[0], t[1] * SHADOW_SQUASH - SHADOW_LIFT)
		shadow.modulate.a = 0.30 * clampf(1.0 - float(t[1]) / 500.0, 0.35, 1.0)
	_sync_shadow()


func _sync_shadow() -> void:
	if shadow.sprite_frames != sprite.sprite_frames:
		shadow.sprite_frames = sprite.sprite_frames
	if shadow.animation != sprite.animation:
		shadow.animation = sprite.animation
	shadow.frame = sprite.frame


func _on_animation_looped() -> void:
	if _stopping and not busy:
		stop_now()


func _on_animation_finished() -> void:
	if not busy:
		return
	var a: Dictionary = anims[String(current)]
	position.x = clampf(position.x + facing * float(a["end_travel"][0]), min_x, max_x)
	if a["turn"]:
		facing = -facing
	var done := current
	busy = false
	hold = false
	shadow.modulate.a = 0.30
	_play(&"idle")
	move_finished.emit(done)


## World position of an exported body point (e.g. "fist_R", "ball_R", "head")
## for the frame that is currently shown.
func point(point_name: String) -> Vector2:
	var a: Dictionary = anims[String(current)]
	var pts: Array = a["points"][point_name]
	var p: Array = pts[mini(sprite.frame, pts.size() - 1)]
	return global_position + Vector2(facing * (float(p[0]) + sprite.position.x), -float(p[1]) + sprite.position.y)


## True while the current frame lies inside the move's hit window.
func is_striking() -> bool:
	var a: Dictionary = anims[String(current)]
	if not busy or not a.has("strike"):
		return false
	return sprite.frame >= int(a["strike"]["from"]) and sprite.frame <= int(a["strike"]["to"])


## True while a technique is frozen in its hit pose (see `hold`).
func is_holding() -> bool:
	return _holding


func strike_points() -> Array:
	var a: Dictionary = anims[String(current)]
	return a["strike"]["points"] if a.has("strike") else []
