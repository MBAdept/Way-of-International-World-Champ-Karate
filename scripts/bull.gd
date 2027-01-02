class_name Bull
extends Node2D
## The little bull of the first bonus round: runs across the picture, falls over
## when he is struck, or comes in slowly at the end, is offended and leaves. If he
## knows somebody, he brakes and is as friendly as can be. He only does what the game
## mode tells him (scripts/modes/bull_run.gd, bull_friend.gd) and says where his nose is. Pictures and body points: assets/bonus, made by tools/blender/bull.py.

## a hoof or the body touches the ground, or he makes a noise: "hoof", "snort",
## "huff", "moan", "down", "skid", "scrape"
signal heard(what: String)

const DATA := "res://assets/bonus/bull.json"
const SHEET := "res://assets/bonus/bull.webp"
const SHADOW := Color(0.02, 0.03, 0.08, 0.30)
const WIDTH := 1920.0
## from the point between his feet: so far he reaches forward and back at most
const AHEAD := 215.0
const BEHIND := 260.0
## he is knocked back a little: first speed (px/s), and how fast that is over
const RECOIL := 260.0
const BRAKE := 6.0
## pictures in which hooves come down
const HOOVES := {"run": [0, 1, 5, 6], "walk": [0, 2, 5, 7], "strut": [0, 2, 5, 7], "amble": [0, 2, 5, 7], "turn": [2, 6], "about": [2, 6], "brake": [6]}
const STAR := Color(1.0, 0.86, 0.30)
## he turns about a point that lies so far behind the one between his feet, twice that
const PIVOT := 20.0
## px/s that fit the legs; faster or slower, the pictures follow
const NATURAL := {"run": 889.0, "walk": 121.0, "strut": 121.0, "amble": 121.0}
const WARNING := Color(0.96, 0.36, 0.26)
const PAPER := Color(1, 0.97, 0.90)
const INK := Color(0.10, 0.07, 0.09)
## seconds for which the "!" stands over his head
const WONDER := 0.9

enum { AWAY, RUN, WALK, STAND, DOWN }

var state := AWAY
## 1 = he looks to the right
var facing := -1
var speed := 0.0
var move := ""
var frame := 0
## the running move has come to its end (those that do not go round)
var ended := false

static var _data: Dictionary = {}
static var _steady: Dictionary = {}

var _sheet: Texture2D = preload(SHEET)
var _t := 0.0             # in the move
var _slide := 0.0
var _hoof := -1
var _since := 0.0         # since he has been struck
var _slow := 0.0          # he brakes: px/s less every second
var _wonder := INF        # seconds since he has seen whom he has before him


func _init() -> void:
	if _data.is_empty():
		_data = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	visible = false


## Outside the picture, on his way in. from: 1 = from the right edge; lead = seconds
## until he is there, one hears him already.
func come(from: int, how: String, pace: float, lead := 0.0) -> void:
	facing = -from
	position.x = WIDTH * 0.5 + from * (WIDTH * 0.5 + AHEAD + pace * lead)
	state = RUN if how == "run" else WALK
	speed = pace
	visible = true
	play(how)


func play(what: String) -> void:
	move = what
	ended = false
	_t = 0.0
	frame = 0
	_hoof = -1
	_step()
	queue_redraw()


## He stops where he is.
func halt() -> void:
	state = STAND
	speed = 0.0
	play("halt")


## Out of the gallop, all four feet into the ground: he comes to a stop after `way` px.
func brake(way: float) -> void:
	state = STAND
	_slow = speed * speed / (2.0 * way)
	play("brake")
	heard.emit("skid")


## He stands and does this.
func stand(what: String) -> void:
	state = STAND
	speed = 0.0
	play(what)


## He stands there and knows who that is.
func wonder() -> void:
	play("knows")
	_wonder = 0.0


## He has turned round and goes, with his nose in the air if nothing else is said.
func strut(pace: float, how := "strut") -> void:
	position.x -= facing * PIVOT
	facing = -facing
	state = WALK
	speed = pace
	play(how)


## Struck on nose or forehead.
func knock_out() -> void:
	state = DOWN
	speed = 0.0
	_slide = RECOIL
	_since = 0.0
	play("ko")
	heard.emit("moan")


func vanish() -> void:
	state = AWAY
	visible = false


## Nothing of him is in the picture any more.
func is_out() -> bool:
	return state == AWAY or (position.x + facing * -BEHIND > WIDTH if facing > 0 else position.x + facing * -BEHIND < 0.0)


## Body point in the last picture of a move, seen from between his feet, as if he
## looked to the right.
func place(how: String, what: String) -> Vector2:
	var m: Dictionary = _data["moves"][how]
	var p: Array = _data["frames"][int(m["first"]) + int(m["count"]) - 1]["points"][what]
	return Vector2(p[0], -p[1])


## Body point in the picture: nose, lips, brow, poll, chest, back, rump.
func point(what: String) -> Vector2:
	var p: Array = _picture()["points"][what]
	return position + Vector2(facing * float(p[0]), -float(p[1]))


## Body point while he runs, without the up and down of the gallop: the moment in
## which one strikes or jumps must not depend on which leg he is on.
func target(what: String) -> Vector2:
	if _steady.is_empty():
		var m: Dictionary = _data["moves"]["run"]
		for p: String in _data["frames"][0]["points"]:
			var sum := Vector2.ZERO
			for i in int(m["count"]):
				var at: Array = _data["frames"][int(m["first"]) + i]["points"][p]
				sum += Vector2(at[0], -at[1])
			_steady[p] = sum / float(m["count"])
	return position + _steady[what] * Vector2(facing, 1.0)


## Left and right end of his body.
func extent() -> Vector2:
	var p := _picture()
	var a := position.x + facing * float(p["corner"][0])
	var b := a + facing * float(p["at"][2])
	return Vector2(minf(a, b), maxf(a, b))


func _picture() -> Dictionary:
	return _data["frames"][int(_data["moves"][move]["first"]) + frame] if move != "" else _data["frames"][0]


## dt = game time; the mode calls it, so that he moves before it looks who has hit whom.
func advance(dt: float) -> void:
	if state == AWAY:
		return
	_since += dt
	position.x += facing * speed * dt
	if _slow > 0.0:
		speed = maxf(speed - _slow * dt, 0.0)
		if speed <= 0.0:
			_slow = 0.0
	if state == DOWN:
		position.x -= facing * _slide * dt
		_slide *= exp(-BRAKE * dt)
	var m: Dictionary = _data["moves"][move]
	var before := frame
	_t += dt * (speed / NATURAL[move] if NATURAL.has(move) else 1.0)
	var now := int(_t * float(m["fps"]))
	if m["loop"]:
		frame = now % int(m["count"])
	else:
		frame = mini(now, int(m["count"]) - 1)
		ended = now >= int(m["count"])
	if frame != before:
		_step()
		if move == "ko" and frame == 14:
			heard.emit("down")
		if move == "brake" and speed > 60.0:
			heard.emit("scrape")
	_wonder += dt
	if frame != before or state == DOWN or coming() or _wonder < WONDER + 0.1:
		queue_redraw()


## He runs, but is not to be seen yet.
func coming() -> bool:
	return state == RUN and (point("nose").x > WIDTH if facing < 0 else point("nose").x < 0.0)


func _step() -> void:
	if frame != _hoof and frame in HOOVES.get(move, []):
		_hoof = frame
		heard.emit("hoof")


func _draw() -> void:
	if state == AWAY or move == "":
		return
	var p := _picture()
	var from := Rect2(p["at"][0], p["at"][1], p["at"][2], p["at"][3])
	var to := Rect2(Vector2(p["corner"][0], p["corner"][1]), from.size)
	draw_set_transform(Vector2(0.0, -Karateka.SHADOW_LIFT), 0.0, Vector2(facing, -Karateka.SHADOW_SQUASH))
	draw_texture_rect_region(_sheet, to, from, SHADOW)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(facing, 1.0))
	draw_texture_rect_region(_sheet, to, from)
	draw_set_transform(Vector2.ZERO)
	if state == DOWN:
		_draw_stars()
	if coming():
		_draw_warning()
	if _wonder < WONDER:
		_draw_wonder()


## At the edge where he will come in.
func _draw_warning() -> void:
	var beat := 0.5 + 0.5 * sin(_t * 22.0)
	var at := Vector2((WIDTH - 64.0 if facing < 0 else 64.0) - position.x, -150.0)
	var r := 40.0 + 5.0 * beat
	var sign_ := PackedVector2Array([at + Vector2(0, -r * 1.15), at + Vector2(r * 1.12, r * 0.80), at + Vector2(-r * 1.12, r * 0.80)])
	draw_colored_polygon(sign_, WARNING.lightened(0.25 * beat))
	sign_.append(sign_[0])
	draw_polyline(sign_, Color(1, 0.97, 0.90), 6.0, true)
	draw_line(at + Vector2(0, -r * 0.50), at + Vector2(0, r * 0.22), Color(1, 0.97, 0.90), 9.0, true)
	draw_circle(at + Vector2(0, r * 0.52), 5.5, Color(1, 0.97, 0.90), true, -1.0, true)


## "!", it jumps up from his head.
func _draw_wonder() -> void:
	var big := minf(_wonder / 0.10, 1.0) + 0.25 * sin(clampf(_wonder / 0.22, 0.0, 1.0) * PI)
	big *= clampf((WONDER - _wonder) / 0.12, 0.0, 1.0)
	draw_set_transform(point("poll") - position + Vector2(facing * 30.0, -74.0), facing * 0.16, Vector2.ONE * maxf(big, 0.01))
	var stroke := PackedVector2Array([Vector2(-13, -84), Vector2(13, -84), Vector2(6, -26), Vector2(-6, -26)])
	for k in 2:      # first the ink around it
		var wide := 12.0 if k == 0 else 0.0
		var with := INK if k == 0 else Color(1.0, 0.86, 0.30)
		if wide > 0.0:
			var ring := stroke.duplicate()
			ring.append(stroke[0])
			ring.append(stroke[1])
			draw_polyline(ring, with, wide, true)
		draw_colored_polygon(stroke, with)
		draw_circle(Vector2(0, -9), 8.5 + wide * 0.5, with, true, -1.0, true)
	draw_set_transform(Vector2.ZERO)


## They circle over his head.
func _draw_stars() -> void:
	var poll := point("poll") - position
	var here := poll + Vector2(facing * 8.0, -74.0)
	var out := clampf((_since - 0.15) / 0.3, 0.0, 1.0)
	for i in 5:
		var a := _since * 3.6 + TAU * i / 5.0
		var deep := sin(a)
		var at := here + Vector2(cos(a) * 78.0, deep * 17.0 - 5.0 * sin(_since * 5.0 + i)) * out
		var r := (13.0 + 3.5 * deep) * out
		var star := PackedVector2Array()
		for k in 10:
			star.append(at + Vector2.from_angle(a * 0.6 + TAU * k / 10.0 - PI * 0.5) * (r if k % 2 == 0 else r * 0.45))
		draw_colored_polygon(star, STAR.darkened(0.12 * (1.0 - deep)))
		star.append(star[0])
		draw_polyline(star, Color(0.16, 0.10, 0.06, 0.9), 2.5, true)
