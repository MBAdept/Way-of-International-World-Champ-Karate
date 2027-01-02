class_name Prank
extends Node2D
## Now and then something happens to the referee before he names the winner of the
## last fight at a place: a short drawn clip in which he is standing where he always
## stands, and which ends with his arm raised. It has no influence on anything.
## Sometimes somebody only walks by, or several one after the other: figures of their own
## (guests) who come in at one edge of the screen and leave at the other. They may say
## something on their way. Once he goes after one of them, and then he is gone. And once
## it is somebody in the same pictures as he who talks to him. Or a whole crowd comes from
## all sides, sits down round him and looks at him.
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
## glitter: so many points flash at a time, each for so many pictures of the guest
const GLINTS := 9
const FLASH := 6
## steps in which he is mirrored when he looks at us again
const TURN := 3
## in front of the fighters, behind the balloons
const NEAR := 4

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
var _arm := 1             # facing when he raises it
var _still := -1          # this picture only
var _sound := AudioStreamPlayer.new()
var _balloon := Balloon.new()
var _balloons: Array[Balloon] = []      # those of the guests
var _near := Node2D.new()               # who passes in front of the fighters
var _wanted := ""


func _ready() -> void:
	rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
	_clips = JSON.parse_string(FileAccess.get_file_as_string(DIR + "clips.json"))
	add_child(_sound)
	add_child(_balloon)
	_near.z_index = NEAR
	_near.draw.connect(func() -> void: _gathered(_near))
	draw.connect(_near.queue_redraw)
	add_child(_near)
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
## Where the line belongs to the story he always says it.
func pick_lines(where: String) -> Array:
	var talk: Dictionary = rules["talk"]
	var own: Array = rules["places"][where].get("lines", [])
	if rules["places"][where].get("always", false):
		return own
	if rng.randf() >= float(talk["chance"]):
		return []
	return own if not own.is_empty() and rng.randf() < float(talk["own"]) else talk["lines"]


## Where the fighters stand meanwhile: [x, x, ...] on the screen.
func marks(where: String, fighters: int) -> Array:
	var own: Dictionary = rules["places"][where].get("marks", {})
	return own.get(str(fighters), rules["marks"][str(fighters)])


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
	_arm = looks * int(_clip["arm"]) if _entry().get("flip", true) else 1
	_step = 0
	_look()
	for b in _balloons:
		b.say("")
	while _balloons.size() < maxi(_guests().size(), _says().size()):
		_balloons.append(Balloon.new())
		_balloons[-1].line = 460.0                 # their lines are broken in the data
		add_child(_balloons[-1])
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
	_hush()
	_sound.stop()


## Fire: straight to the last picture.
func finish() -> void:
	if place != "" and not done:
		_step = steps() - 1
		_look()
		_sound.stop()
		_end()


## Pictures one after the other, those that stay for a while counted each time.
func steps() -> int:
	return (_clip["play"] as Array).size()


func step() -> int:
	return _step


## Where somebody walks by he cannot be mirrored before he looks at us again.
func _look() -> void:
	facing = _arm if _step >= int(_clip.get("front", 0)) else 1


func _entry() -> Dictionary:
	return rules["places"][place]


func _end() -> void:
	done = true
	running.emit(false)
	_hush()
	queue_redraw()


func _hush() -> void:
	saying = ""
	_balloon.say("")
	for b in _balloons:
		b.say("")


## dt = game time, slower in slow motion.
func advance(dt: float) -> void:
	if done or place == "":
		return
	_sound.pitch_scale = clampf(dt / maxf(get_process_delta_time(), 0.0001), 0.05, 1.0)
	var fps := float(_clip["fps"])
	var calm := mini(int(_clip["calm"]), steps() - 1)
	if not _lines.is_empty() and _talk_time() > _talk and _step >= int(_clip.get("speak", calm)):
		_speak(dt, _step >= calm)
		if _step >= calm:
			return
	_t += dt
	_guests_talk()
	_film_talk()
	var now := int(_t * fps)
	if not _lines.is_empty() and _talk < _talk_time():
		now = mini(now, calm)
	if now >= steps():
		_step = steps() - 1
		if _lines.is_empty() or _talk >= _talk_time():
			_end()
		return
	if now != _step:
		_step = now
		_look()
		queue_redraw()
	elif _walks():
		queue_redraw()


# --------------------------------------------------------------- balloon ----
## Nobody moves while he speaks, unless somebody is still walking away.
func _speak(dt: float, quiet: bool) -> void:
	if _talk < 0.0:
		_talk = 0.0
	_sound.stream_paused = quiet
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
	var at := Vector2(_shift(), 0.0)
	if done and _clip.has("run") and _still < 0:
		return                                     # he is gone
	_gathered(self)
	_figure(f, at, facing)
	var left := int(_clip.get("front", 0)) - _step
	if left > 0 and left <= TURN and _arm != facing:
		_figure(f, at, _arm, 1.0 - float(left) / (TURN + 1))
	for g: Dictionary in _guests():
		if _walks_now(g):
			_guest(g)


## ground = how far below the line of the referee.
func _figure(f: Array, at: Vector2, side: int, alpha := 1.0, ground := 0.0, size := 1.0) -> void:
	var from := Rect2(f[0], f[1], f[2], f[3])
	var to := Rect2(float(f[4]) * size, float(f[5]) * size, float(f[2]) * size, float(f[3]) * size)
	var squash := Karateka.SHADOW_SQUASH
	draw_set_transform(at + Vector2(0.0, ground * (1.0 + squash) - Karateka.SHADOW_LIFT), 0.0, Vector2(side, -squash))
	draw_texture_rect_region(_texture, to, from, Color(SHADOW, SHADOW.a * alpha))
	draw_set_transform(at, 0.0, Vector2(side, 1.0))
	draw_texture_rect_region(_texture, to, from, Color(1, 1, 1, alpha))
	draw_set_transform(Vector2.ZERO)


## Those who have come to look at him, mirrored like him. Their shadows are in their pictures.
## On their way some pass behind the fighters, others before them: what is lower than a
## line then belongs to the node in front.
func _gathered(on: Node2D) -> void:
	if place == "":
		return
	var line := INF
	for n: Array in _clip.get("near", []):
		if _step <= int(n[0]):
			line = float(n[1])
			break
	for g: Dictionary in _clip.get("crowd", []):
		var n := int(g["play"][_step])
		if n < 0 or _still >= 0:
			continue
		var f: Array = _clip["frames"][n]
		var size := float(f[6])
		var all := float(f[3])
		var back := clampf((line - float(f[5])) / size, 0.0, all)      # rows that are behind them
		var rows := Vector2(0.0, back) if on == self else Vector2(back, all)
		if rows.y - rows.x <= 0.0:
			continue
		on.draw_set_transform(Vector2.ZERO, 0.0, Vector2(facing, 1.0))
		on.draw_texture_rect_region(_texture, Rect2(f[4], float(f[5]) + rows.x * size, float(f[2]) * size, (rows.y - rows.x) * size),
				Rect2(f[0], float(f[1]) + rows.x, f[2], rows.y - rows.x))
	on.draw_set_transform(Vector2.ZERO)


## Where he runs away the same few pictures come again, each time a bit further on.
func _shift() -> float:
	var run: Dictionary = _clip.get("run", {})
	return 0.0 if run.is_empty() or _still >= 0 else maxf(_step - int(run["from"]), 0.0) * float(run["pace"])


# ---------------------------------------------------------------- guests ----
func _guests() -> Array:
	return _clip.get("guests", [])


## The number of his picture, counted from the first of the clip.
func _picture(g: Dictionary) -> int:
	return floori(_t * float(g["fps"]))


func _walks_now(g: Dictionary) -> bool:
	var i := _picture(g)
	return not done and _still < 0 and i >= int(g["first"]) and i <= int(g["last"])


func _walks() -> bool:
	return _guests().any(_walks_now)


## Where he is, seen from the referee.
func guest_x(n := 0) -> float:
	var g: Dictionary = _guests()[n]
	return float(g["x"]) + float(g["pace"]) * _picture(g)


func _guest(g: Dictionary) -> void:
	var play: Array = g["play"]
	var i := _picture(g)
	var at := float(g["x"]) + float(g["pace"]) * i
	var turn := posmod(i - int(g["from"]), play.size())
	var f: Array = _clip["frames"][int(play[turn])]
	_figure(f, Vector2(at, 0.0), 1, 1.0, float(g["ground"]), float(g.get("size", 1.0)))
	var points: Array = g.get("glints", [])
	for n in (GLINTS if not points.is_empty() else 0):
		var age := i - int(g["first"]) + n * FLASH / GLINTS
		var p: Array = points[hash(Vector2i(age / FLASH, n)) % points.size()]
		var size := sin(PI * (age % FLASH + 0.5) / FLASH)
		if int(p[2]) >> turn & 1:
			_star(Vector2(at + float(p[0]), float(p[1])), 24.0 * size, size)


## What they say stands in data/pranks.json, when they say it in clips.json; the balloon
## goes along with them.
func _guests_talk() -> void:
	var words: Array = _entry().get("guests", [])
	for n in mini(words.size(), _guests().size()):
		var g: Dictionary = _guests()[n]
		var text := ""
		if g.has("says") and _t >= float(g["says"][0]) and _t < float(g["says"][1]):
			text = words[n]
		if text != "" and text != _balloons[n].text:
			said.emit(text)
		_balloons[n].position = Vector2(guest_x(n), float(g["ground"]))
		if text != "" or _balloons[n].text != "":
			var mouth: Array = g["mouth"]
			_balloons[n].say(text, Vector2(mouth[0], mouth[1]), int(g.get("side", -1)))


## Somebody who stands beside him in the same pictures and is mirrored with him.
func _says() -> Array:
	return _clip.get("says", [])


func _film_talk() -> void:
	var words: Array = _entry().get("guests", [])
	for n in mini(words.size(), _says().size()):
		var s: Array = _says()[n]
		var text: String = words[n] if _t >= float(s[0]) and _t < float(s[1]) else ""
		if text == _balloons[n].text:
			continue
		if text != "":
			said.emit(text)
		_balloons[n].position = Vector2.ZERO
		_balloons[n].say(text, Vector2(float(s[2]) * facing, float(s[3])), int(s[4]) * facing)


func _star(at: Vector2, size: float, alpha: float) -> void:
	var tips := PackedVector2Array()
	for k in 8:
		tips.append(at + Vector2.from_angle(k * PI / 4.0) * (size if k % 2 == 0 else size * 0.22))
	draw_circle(at, size * 0.55, Color(1.0, 0.97, 0.80, 0.30 * alpha))
	draw_colored_polygon(tips, Color(1.0, 1.0, 0.96, alpha))
