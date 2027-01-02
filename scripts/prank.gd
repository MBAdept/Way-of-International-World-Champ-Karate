class_name Prank
extends Node2D
## Now and then something happens to the referee before he names the winner of the
## last fight at a place: a short drawn clip in which he is standing where he always
## stands, and which ends with his arm raised. It has no influence on anything.
##
## The pictures and sounds are in assets/pranks (written by tools/pranks/cut.py),
## what belongs to which place in data/pranks.json. The game mode decides when
## (GameMode.prank_due), the referee carries this node and hides his own figure
## meanwhile.

## he says something (again)
signal said(text: String)
## true = it begins, false = it is over: the music steps back meanwhile
signal running(on: bool)

const RULES := "res://data/pranks.json"
const DIR := "res://assets/pranks/"
## as with the fighters: the same picture, squashed onto the ground
const SHADOW := Color(0.02, 0.03, 0.08, 0.30)

## BY_CHANCE: as in data/pranks.json, only after the last fight at a place;
## ALWAYS: after every fight (key O, --prank); NEVER: for tests and films
enum { BY_CHANCE, ALWAYS, NEVER }
static var when := BY_CHANCE

var rules: Dictionary = {}
var rng := RandomNumberGenerator.new()
## the place whose clip is being shown, "" = none
var place := ""
## 1 = as drawn, -1 = mirrored
var facing := 1
## the clip has come to its end: he stands there with his arm raised
var done := true
## what he is saying, "" = nothing
var saying := ""

var _clips: Dictionary = {}
var _clip: Dictionary = {}
var _texture: Texture2D
var _lines: Array = []
var _t := 0.0             # in the clip
var _talk := -1.0         # seconds since he began to speak, -1 = not yet
var _step := 0
var _still := -1          # this picture only
var _sound := AudioStreamPlayer.new()
var _balloon := Balloon.new()
var _wanted := ""


func _ready() -> void:
	rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
	_clips = JSON.parse_string(FileAccess.get_file_as_string(DIR + "clips.json"))
	add_child(_sound)
	add_child(_balloon)
	visible = false


# ------------------------------------------------------------- when, what ----
func has(where: String) -> bool:
	return (rules["places"] as Dictionary).has(where)


## Does something happen now? last = the last fight at this place has been decided.
func due(where: String, last: bool) -> bool:
	if when == NEVER or not has(where):
		return false
	return when == ALWAYS or (last and rng.randf() < float(rules["chance"]))


## Now and then he has something to say: [line, line, ...] with a pause in between.
func pick_lines(where: String) -> Array:
	var talk: Dictionary = rules["talk"]
	if rng.randf() >= float(talk["chance"]):
		return []
	var own: Array = rules["places"][where].get("lines", [])
	return own if not own.is_empty() and rng.randf() < float(talk["own"]) else talk["lines"]


## The pictures are big, they are loaded only when they are needed.
func prepare(where: String) -> void:
	_wanted = _file(where)
	if not ResourceLoader.has_cached(_wanted):
		ResourceLoader.load_threaded_request(_wanted)


func prepared() -> bool:
	return ResourceLoader.has_cached(_wanted) or ResourceLoader.load_threaded_get_status(_wanted) != ResourceLoader.THREAD_LOAD_IN_PROGRESS


func _file(where: String) -> String:
	return DIR + String(rules["places"][where]["clip"]) + ".webp"


# ------------------------------------------------------------------ show ----
## From the first picture on. looks = where the raised arm should be: 1 = right.
func start(where: String, looks: int, lines: Array = []) -> void:
	_show(where, looks)
	_lines = lines
	_t = 0.0
	_talk = -1.0
	_step = 0
	done = false
	var track := DIR + String(rules["places"][where]["clip"]) + ".ogg"
	_sound.stream = load(track) if ResourceLoader.exists(track) else null
	_sound.bus = Sounds.BUS
	_sound.volume_db = float(rules["volume"])
	if _sound.stream != null and DisplayServer.get_name() != "headless":
		_sound.play()
	running.emit(true)


## A single picture out of it: what he still wears when he comes to the next place.
func still(where: String) -> void:
	_show(where, 1)
	_still = int(_clip["still"])
	done = true


func _show(where: String, looks: int) -> void:
	place = where
	_clip = _clips[_entry()["clip"]]
	facing = looks * int(_clip["arm"]) if _entry().get("flip", true) else 1
	var path := _file(where)
	_texture = ResourceLoader.load_threaded_get(path) if path == _wanted and not ResourceLoader.has_cached(path) else load(path)
	_wanted = ""
	_still = -1
	saying = ""
	_balloon.say("")
	visible = true
	queue_redraw()


func close() -> void:
	if not done:
		running.emit(false)
	place = ""
	done = true
	saying = ""
	visible = false
	_texture = null
	_step = 0
	_sound.stop()


## Fire: straight to the last picture.
func finish() -> void:
	if place != "" and not done:
		_step = steps() - 1
		_sound.stop()
		_end()


## Pictures one after the other, those that stay for a while counted each time.
func steps() -> int:
	return (_clip["play"] as Array).size()


func step() -> int:
	return _step


func _entry() -> Dictionary:
	return rules["places"][place]


func _end() -> void:
	done = true
	running.emit(false)
	saying = ""
	_balloon.say("")
	queue_redraw()


## dt = game time, slower in slow motion.
func advance(dt: float) -> void:
	if done or place == "":
		return
	_sound.pitch_scale = clampf(dt / maxf(get_process_delta_time(), 0.0001), 0.05, 1.0)
	var fps := float(_clip["fps"])
	var calm := mini(int(_clip["calm"]), steps() - 1)
	if not _lines.is_empty() and _talk_time() > _talk and _step >= calm:
		_speak(dt)
		return
	_t += dt
	var now := int(_t * fps)
	if not _lines.is_empty() and _talk < 0.0:
		now = mini(now, calm)
	if now >= steps():
		_step = steps() - 1
		if _lines.is_empty() or _talk >= _talk_time():
			_end()
		return
	if now != _step:
		_step = now
		queue_redraw()


# --------------------------------------------------------------- balloon ----
## Nobody moves while he speaks.
func _speak(dt: float) -> void:
	if _talk < 0.0:
		_talk = 0.0
		_sound.stream_paused = true
	_talk += dt
	var at := 0.0
	var text := ""
	for i in _lines.size():
		if _talk >= at and _talk < at + _showing(i):
			text = _lines[i]
		at += _showing(i) + float(rules["talk"]["pause"])
	if text != saying:
		saying = text
		_show_words()
		if text != "":
			said.emit(text)
	if _talk >= _talk_time():
		saying = ""
		_balloon.say("")
		_sound.stream_paused = false


func _showing(i: int) -> float:
	return float(rules["talk"]["show"]) + 0.03 * maxf(String(_lines[i]).length() - 15.0, 0.0)


func _talk_time() -> float:
	var all := float(rules["talk"]["pause"]) * (_lines.size() - 1) + 0.25
	for i in _lines.size():
		all += _showing(i)
	return all


## Beside his head, where nothing is going on.
func _show_words() -> void:
	var e := _entry()
	var at: Array = e.get("mouth", rules["mouth"])
	_balloon.say(saying, Vector2(float(at[0]) * facing, float(at[1])), int(e.get("side", rules["side"])) * facing)


# --------------------------------------------------------------- picture ----
func _draw() -> void:
	if place == "" or _texture == null:
		return
	var f: Array = _clip["frames"][_still if _still >= 0 else int(_clip["play"][_step])]
	var from := Rect2(f[0], f[1], f[2], f[3])
	var to := Rect2(f[4], f[5], f[2], f[3])
	draw_set_transform(Vector2(0.0, -Karateka.SHADOW_LIFT), 0.0, Vector2(facing, -Karateka.SHADOW_SQUASH))
	draw_texture_rect_region(_texture, to, from, SHADOW)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(facing, 1.0))
	draw_texture_rect_region(_texture, to, from)
