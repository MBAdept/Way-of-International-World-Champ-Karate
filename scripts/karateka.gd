class_name Karateka
extends Node2D
## The fighter: plays the pre-rendered sprite animations and applies the root
## motion (travel, jump height, turning) that the Blender pipeline exported to
## assets/karateka/karateka.json.
##
## Two looks: the Blender render, and the drawn figure from the motion test
## (assets/karateka_drawn). The drawn set lacks the back handspring and the
## referee; these are shown from the Blender render. Both share timing, travel,
## body points and hit windows.

signal move_started(anim: StringName)
## after a knockdown: emitted with the name of the fall once the fighter stands again
signal move_finished(anim: StringName)
## another picture is on the screen
signal frame_shown(anim: StringName, frame: int)

const META_PATH := "res://assets/karateka/karateka.json"
const DRAWN_PATH := "res://assets/karateka_drawn/drawn_frames.tres"
const TINT := preload("res://assets/gi_tint.gdshader")
const SHADOW_SQUASH := 0.17
## the shadow is tucked a little under the soles so it does not look detached
const SHADOW_LIFT := 7.0
## So many frames after the end pose the next technique can still take over.
const CHANGE_FRAMES := 2
const WHITE_BELT := Color(0.96, 0.96, 0.97)
## a fighter hit in the air cannot stagger, he goes down
const AIR_FALL := {&"hit_head": &"fall_back", &"hit_body": &"fall_front"}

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

## how the moves are played: a variant of data/motion.json
var motion: String = Motion.default_name():
	set(value):
		motion = value
		if is_node_ready():
			anims = Motion.build(meta["animations"], motion)

## colour of the gi; transparent = the white one of the sprite
@export var gi: Color = Color(1, 1, 1, 0):
	set(value):
		gi = value
		if is_node_ready():
			_dye()

## Head, hair, beard and skin (entry "look" of data/opponents.json); empty = the
## head of the sprite.
var look: Dictionary = {}:
	set(value):
		look = value
		if is_node_ready():
			_dye()

## Colour of the belt and its shine on bright folds (see Ranks); transparent =
## as the sprite has it, or like the gi if that is dyed.
var belt: Color = Color(1, 1, 1, 0):
	set(value):
		belt = value
		if is_node_ready():
			_dye()
var belt_sheen := 0.05

## The gi is dyed, the belt is not: without a colour of its own it is white.
var white_belt := false:
	set(value):
		white_belt = value
		if is_node_ready():
			_dye()

## the pose between two moves: "idle" (stance) or "stand" (upright, for the bow)
var rest: StringName = &"idle":
	set(value):
		rest = value
		if is_node_ready() and not busy and walking == 0:
			_play(rest)

## seconds a knocked down fighter lies on the ground before he gets up
@export var down_time: float = 1.1

@onready var visual: Node2D = $Visual
@onready var sprite: AnimatedSprite2D = $Visual/Sprite
@onready var shadow: AnimatedSprite2D = $Visual/Shadow

var meta: Dictionary = {}
var anims: Dictionary = {}
var _frames_blender: SpriteFrames
var _frames_drawn: SpriteFrames
var _head: HeadLook            # for the Blender render
var _drawn_head: DrawnHead     # for the drawn figure
var current: StringName = &"idle"
## a one-shot move is playing and cannot be interrupted
var busy := false
## -1 walking backward, 1 forward, 0 standing
var walking := 0
## Set by the controller while the input of the running technique is still
## pressed: a standing punch or kick then stays in its hit pose.
var hold := false
## A knocked down fighter stays on the ground as long as this is set (end of a
## round, lost match).
var stay_down := false
## Stay on the last frame of a move instead of going back to the resting pose
## (signals of the referee).
var keep_last := false
var _stopping := false
var _holding := false
## seconds for which he still stands frozen (see `freeze`)
var _frozen := 0.0
## how fast the running move is played (see `mime`)
var _gently := 1.0
## change into another technique: which one ("" = none), the frames of the
## running one that still come before, and the frame at which it is entered
var _change: StringName = &""
var _change_out: Array = []
var _change_into := 0
## the hit reaction or fall that is being played out ("" = none)
var _reaction: StringName = &""
## height in px from which a fighter hit in the air still has to come down
var _drop := 0.0
var _down_left := 0.0


func _ready() -> void:
	meta = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
	anims = Motion.build(meta["animations"], motion)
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
	sprite.process_priority = -1      # the picture first, then _place puts it where it belongs
	_dye()
	sprite.frame_changed.connect(_on_frame_changed)
	sprite.animation_finished.connect(_on_animation_finished)
	sprite.animation_looped.connect(_on_animation_looped)
	_play(rest)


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


## Dye gi and belt with the shader (see assets/gi_tint.gdshader).
func _dye() -> void:
	if _head != null:
		_head.queue_free()
		_head = null
	if _drawn_head != null:
		_drawn_head.tail_behind.queue_free()
		_drawn_head.queue_free()
		_drawn_head = null
	if gi.a <= 0.0 and belt.a <= 0.0 and look.is_empty():
		sprite.material = null
		return
	var m := ShaderMaterial.new()
	m.shader = TINT
	m.set_shader_parameter("gi", Vector3(gi.r, gi.g, gi.b))
	m.set_shader_parameter("gi_amount", 1.0 if gi.a > 0.0 else 0.0)
	var tied := belt if belt.a > 0.0 else WHITE_BELT
	m.set_shader_parameter("belt", Vector3(tied.r, tied.g, tied.b))
	m.set_shader_parameter("belt_sheen", belt_sheen)
	sprite.material = m
	if not look.is_empty():
		_head = HeadLook.new()
		_head.wear(look)
		visual.add_child(_head)
		if DrawnHead.has_face(look):
			_drawn_head = DrawnHead.new()
			_drawn_head.wear(look, gi)
			visual.add_child(_drawn_head)
			visual.add_child(_drawn_head.tail_behind)
			visual.move_child(_drawn_head.tail_behind, sprite.get_index())
	_fit_dye()


## The drawn figure has warmer cloth shadows than the Blender render, and each
## look has its own heads.
func _fit_dye() -> void:
	var m := sprite.material as ShaderMaterial
	if m == null:
		return
	var as_drawn := showing_drawn()
	var from := 0.16 if as_drawn else 0.09
	var to := 0.28 if as_drawn else 0.17
	m.set_shader_parameter("skin_from", from)
	m.set_shader_parameter("skin_to", to)
	if belt.a > 0.0 or white_belt:
		BeltLook.show_frame(String(sprite.animation), sprite.frame, as_drawn, m)
	var own := false
	if _head != null:
		_head.visible = false
		if not as_drawn:
			own = _head.show_frame(String(sprite.animation), sprite.frame, sprite.position, m)
	if _drawn_head != null:
		if as_drawn:
			_drawn_head.set_skin_range(from, to)
			own = _drawn_head.show_frame(String(sprite.animation), sprite.frame, sprite.position, m)
		else:
			_drawn_head.hide_all()
	m.set_shader_parameter("own_head", own)
	if not own:
		m.set_shader_parameter("skin", Vector3.ONE)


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


## The same as a mere gesture: slowly, and nobody is told, so that there is no shout
## and no hit (bonus rounds).
func mime(anim: StringName, pace: float) -> bool:
	if busy or not has_move(anim) or anims[String(anim)]["loop"]:
		return false
	walking = 0
	_stopping = false
	busy = true
	_play(anim)
	_gently = pace
	_set_speed()
	return true


## A punch, kick or headbutt is in its end pose, or only just leaving it, and
## can go straight into another one.
func can_change() -> bool:
	if not busy or _change != &"":
		return false
	var a: Dictionary = anims[String(current)]
	if not MoveLinks.holds(a):
		return false
	var end := int(a["strike"]["to"])
	return sprite.frame >= end and sprite.frame <= end + CHANGE_FRAMES


## Go from the end pose of the running technique straight into another one,
## without the stance in between. Not possible with jumps and somersaults.
func change_to(anim: StringName) -> bool:
	if anim == current or not can_change() or not has_move(anim) or not MoveLinks.holds(anims[String(anim)]):
		return false
	var way := MoveLinks.find(anims[String(current)], sprite.frame, anims[String(anim)])
	_change = anim
	_change_out = way["out"]
	_change_into = way["into"]
	hold = false
	_holding = false
	_next_change_frame()
	return true


func _next_change_frame() -> void:
	if _change_out.is_empty():
		_enter_change()
		return
	var anim := _change
	_change = &""      # setting the frame reports a changed frame as well
	sprite.set_frame_and_progress(_change_out.pop_front(), 0.0)
	_change = anim
	_set_speed()
	_place()


func _enter_change() -> void:
	var anim := _change
	var frame := _change_into
	_break_off()      # he stays where the old technique has carried him
	position.x = clampf(position.x, min_x, max_x)
	_play(anim)
	sprite.set_frame_and_progress(frame, 0.0)
	_set_speed()
	_place()
	move_started.emit(anim)


func _on_frame_changed() -> void:
	if _change != &"":
		_next_change_frame()
	else:
		_set_speed()      # every picture has its own duration
		_place()
	frame_shown.emit(current, sprite.frame)


## The fighter is hit: plays a hit reaction (hit_*) or a knockdown (fall_*).
## Unlike play_move this breaks off whatever he is doing. After a fall he lies
## for `down_time` seconds and gets up by himself. Returns false while he is
## already going down, lying or getting up.
func take_hit(anim: StringName) -> bool:
	if not has_move(anim) or is_down():
		return false
	var height := _break_off()
	if height > 8.0:
		anim = AIR_FALL.get(anim, anim)
	busy = true
	hold = false
	_reaction = anim
	_drop = height
	_play(anim)
	move_started.emit(anim)
	return true


## Stand still for a moment: a technique has landed (both fighters).
func freeze(seconds: float) -> void:
	_frozen = maxf(_frozen, seconds)
	_set_speed()


## Knocked down: falling, lying or getting up. Cannot be hit again until he stands.
func is_down() -> bool:
	return _reaction != &"" and (anims[String(_reaction)] as Dictionary).has("next")


## Staggering from a hit, falling, lying or getting up.
func is_hurt() -> bool:
	return _reaction != &""


## Stop the running technique where it is. Returns the height above the ground.
func _break_off() -> float:
	walking = 0
	_stopping = false
	if not busy:
		return 0.0
	var a: Dictionary = anims[String(current)]
	var height := -sprite.position.y
	var side := looks()
	position.x += facing * sprite.position.x
	facing = side
	return maxf(height, 0.0)


## Which way he is looking right now: turning techniques change the facing only
## at their end, the body has turned half way through.
func looks() -> int:
	var a: Dictionary = anims[String(current)]
	return -facing if busy and a["turn"] and sprite.frame * 2 >= int(a["frames"]) else facing


## Where he is on the ground, including the way covered by the running move.
func ground_x() -> float:
	return position.x + facing * sprite.position.x


## Height above the ground in px (jumps, falls out of the air).
func height() -> float:
	return -sprite.position.y


## Push him along the ground. Returns how far he could be moved.
func shove(dx: float) -> float:
	var before := position.x
	position.x = clampf(position.x + dx, min_x, max_x)
	return position.x - before


## Drop everything and stand at `x`.
func reset_to(x: float, face: int, pose_name: StringName = &"idle") -> void:
	busy = false
	hold = false
	stay_down = false
	walking = 0
	_stopping = false
	_reaction = &""
	_drop = 0.0
	_frozen = 0.0
	position.x = x
	facing = face
	shadow.modulate.a = 0.30
	rest = pose_name      # plays it


## Nothing is moving any more: he stands, or lies on the ground.
func settled() -> bool:
	return not busy or anims[String(current)]["loop"]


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
	_play(rest)


func _play(anim: StringName) -> void:
	_change = &""
	_gently = 1.0
	current = anim
	sprite.position = Vector2.ZERO
	shadow.position = Vector2(0.0, -SHADOW_LIFT)
	var frames := _frames_for(anim)
	sprite.sprite_frames = frames
	shadow.sprite_frames = frames
	sprite.play(anim)
	_set_speed()
	_sync_shadow()
	frame_shown.emit(anim, sprite.frame)


## Playback speed: slow motion, held or frozen, duration of the picture shown.
func _set_speed() -> void:
	var speed := 0.0 if _holding or _frozen > 0.0 else time_scale * (1.7 if _stopping else 1.0)
	sprite.speed_scale = speed * _gently * Motion.pace(anims[String(current)], sprite.frame)


func _process(delta: float) -> void:
	_frozen = maxf(_frozen - delta * time_scale, 0.0)
	_holding = false
	if busy and hold:
		var st: Dictionary = anims[String(current)].get("strike", {})
		_holding = st.get("hold", false) and sprite.frame == int(st["to"])
	_set_speed()
	if walking != 0 and not busy:
		var a: Dictionary = anims[String(current)]
		position.x += facing * float(a["speed"]) * delta * sprite.speed_scale
		position.x = clampf(position.x, min_x, max_x)
	elif busy:
		var a: Dictionary = anims[String(current)]
		if a["loop"]:
			_lie(a, delta)
	_place()


## Put the sprite where the running move has carried him. Also called whenever
## the frame changes, so that picture and position always belong together.
func _place() -> void:
	var a: Dictionary = anims[String(current)]
	var squash := Motion.squash(a, sprite.frame, sprite.frame_progress) if busy else 0.0
	visual.scale = Vector2(facing * (1.0 + 0.6 * squash), 1.0 - squash)
	if busy:
		var way := Motion.way(a, sprite.frame, sprite.frame_progress)
		# the edge of the stage stops the body, not only the final position
		var x := facing * (clampf(position.x + facing * way.x, min_x, max_x) - position.x)
		var y := way.y + _drop_height(a)
		sprite.position = Vector2(x, -y)
		# the shadow stays on the ground and drifts a little with the height
		shadow.position = Vector2(x, y * SHADOW_SQUASH - SHADOW_LIFT)
		shadow.modulate.a = 0.30 * clampf(1.0 - y / 500.0, 0.35, 1.0)
	_sync_shadow()
	var m := sprite.material as ShaderMaterial
	if m != null:
		var heads: Array = anims[String(current)]["points"]["head"]
		var h: Array = heads[mini(sprite.frame, heads.size() - 1)]
		m.set_shader_parameter("head", Vector2(float(h[0]), -float(h[1])))


## Lying on the ground: wait, then get up.
func _lie(a: Dictionary, delta: float) -> void:
	_down_left -= delta * time_scale
	if _down_left <= 0.0 and not stay_down:
		_play(StringName(a["next"]))


## Rest of the height of a fighter who was hit in the air: he drops faster and
## faster and reaches the ground with the impact frame of the fall.
func _drop_height(a: Dictionary) -> float:
	if _drop <= 0.0:
		return 0.0
	var s := Motion.elapsed(a, sprite.frame, sprite.frame_progress) / maxf(Motion.elapsed(a, int(a.get("impact", 0))), 1.0)
	if s >= 1.0:
		_drop = 0.0
	return _drop * (1.0 - s * s)


func _sync_shadow() -> void:
	if shadow.sprite_frames != sprite.sprite_frames:
		shadow.sprite_frames = sprite.sprite_frames
	if shadow.animation != sprite.animation:
		shadow.animation = sprite.animation
	shadow.frame = sprite.frame
	_fit_dye()      # after the frame is set, so that head and body belong together


func _on_animation_looped() -> void:
	if _stopping and not busy:
		stop_now()


func _on_animation_finished() -> void:
	if _change != &"":      # the last frame was the stepping stone
		_next_change_frame()
		return
	if not busy or keep_last:
		return
	var a: Dictionary = anims[String(current)]
	position.x = clampf(position.x + facing * float(a["end_travel"][0]), min_x, max_x)
	if a["turn"]:
		facing = -facing
	if a.has("next"):          # fall -> lying (loop) -> getting up
		_down_left = down_time
		_play(StringName(a["next"]))
		return
	var done := current if _reaction == &"" else _reaction
	_reaction = &""
	_drop = 0.0
	busy = false
	hold = false
	shadow.modulate.a = 0.30
	_play(rest)
	move_finished.emit(done)


## World position of an exported body point (e.g. "fist_R", "ball_R", "head")
## for the frame that is currently shown.
func point(point_name: String) -> Vector2:
	var a: Dictionary = anims[String(current)]
	var pts: Array = a["points"][point_name]
	var p: Array = pts[mini(sprite.frame, pts.size() - 1)]
	return global_position + Vector2(facing * (float(p[0]) + sprite.position.x), -float(p[1]) + sprite.position.y)


## All body points at once: name -> world position.
func pose() -> Dictionary:
	var a: Dictionary = anims[String(current)]
	var all := {}
	for p: String in a["points"]:
		all[p] = point(p)
	return all


## The same for any frame of any animation, standing at `at` and facing `face`.
## progress: how much of the frame's time has gone by (a jump flies on meanwhile).
func pose_of(anim: StringName, frame: int, at: Vector2, face: int, progress := 0.0) -> Dictionary:
	var a: Dictionary = anims[String(anim)]
	var t := Motion.way(a, frame, progress)
	var all := {}
	for p: String in a["points"]:
		var q: Array = a["points"][p][frame]
		all[p] = at + Vector2(face * (float(q[0]) + t.x), -float(q[1]) - t.y)
	return all


## Last frame in which a technique can hit. One that can be held hits only when
## it gets to its end pose, after that fist or foot is just standing there. So
## does a jump kick, but someone who is in the air himself (airborne) runs into
## the foot as long as it is stretched out.
static func strike_end(a: Dictionary, airborne := false) -> int:
	var st: Dictionary = a["strike"]
	if airborne and not st.get("hold", false):
		return int(st["to"])
	return int(st.get("until", st["to"]))


## True while the current frame lies inside the move's hit window (airborne: the
## one against an opponent in the air).
func is_striking(airborne := false) -> bool:
	var a: Dictionary = anims[String(current)]
	if not busy or not a.has("strike"):
		return false
	return sprite.frame >= int(a["strike"]["from"]) and sprite.frame <= strike_end(a, airborne)


## Ticks (1/60 s) until the running move is over, 0 = he can act.
func ticks_left() -> float:
	var a: Dictionary = anims[String(current)]
	if not busy or a["loop"] or not a.has("ticks"):
		return 0.0
	return a["since"][int(a["frames"])] - Motion.elapsed(a, sprite.frame, sprite.frame_progress)


## Poses of the rest of the hit window, as if he went on from where he is now.
func strikes_to_come() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not is_striking():
		return out
	var at: Vector2 = point("hips") - pose_of(current, sprite.frame, Vector2.ZERO, facing, sprite.frame_progress)["hips"]
	for frame in range(sprite.frame + 1, strike_end(anims[String(current)]) + 1):
		out.append(pose_of(current, frame, at, facing))
	return out


## The pose `ticks` (1/60 s) from now if he goes on with what he is doing. striking:
## only if the technique can still hit by then, otherwise {}. For moves whose
## pictures have durations (see Motion); anyone else is taken to stand still.
func pose_after(ticks: float, striking := false, airborne := false) -> Dictionary:
	var a: Dictionary = anims[String(current)]
	if not busy or a["loop"] or not a.has("ticks"):
		return {} if striking else pose()
	var frame := sprite.frame
	var t := Motion.elapsed(a, frame, sprite.frame_progress) + ticks
	while frame < int(a["frames"]) - 1 and t >= float(a["since"][frame + 1]):
		frame += 1
	if striking and frame > strike_end(a, airborne):
		return {}
	var part := clampf((t - float(a["since"][frame])) / float(a["ticks"][frame]), 0.0, 1.0)
	var now := pose_of(current, sprite.frame, Vector2.ZERO, facing, sprite.frame_progress)
	var at: Vector2 = point("hips") - now["hips"]
	var x := clampf(at.x, min_x, max_x)
	return pose_of(current, frame, Vector2(x, at.y), facing, part)


## True while a technique is frozen in its hit pose (see `hold`).
func is_holding() -> bool:
	return _holding


func strike_points() -> Array:
	var a: Dictionary = anims[String(current)]
	return a["strike"]["points"] if a.has("strike") else []
