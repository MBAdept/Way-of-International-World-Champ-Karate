class_name BeachFighter
extends Karateka
## One of the fighters who come along the beach of the title screen: he walks in
## from one side, shows a technique and walks out again. He stands between us and
## the low sun, so his shadow falls towards us, long and away from it.

signal gone

const LONG := 2.3              # length of the shadow
const SOLES := 20.0            # it begins under the soles
const PAUSE := 0.30            # before and after the technique

var sun := Vector2(1440, 480)
## where he shows which techniques, and where he is out of the picture
var spot := 960.0
var show_moves: Array = []
var left_end := -200.0
var right_end := 2120.0

var _wait := PAUSE
var _leaving := false


func _ready() -> void:
	super()
	min_x = -INF
	max_x = INF
	shadow.modulate = Color(0.10, 0.04, 0.09, 0.50)
	walk(1)


func _process(delta: float) -> void:
	super(delta)
	if busy:
		return
	if _leaving:
		if position.x < left_end or position.x > right_end:
			set_process(false)
			gone.emit()
	elif (spot - position.x) * facing <= 0.0:
		if walking != 0:
			walk(0)
			return
		_wait -= delta
		if _wait > 0.0:
			return
		_wait = PAUSE
		if show_moves.is_empty():
			_leaving = true
			walk(1)
		else:
			play_move(show_moves.pop_front())


func _place() -> void:
	super()
	# the shadow starts at his feet, leans away from the sun and is far away
	# as soon as he jumps
	var up := height()
	shadow.scale = Vector2(1.0, -LONG)
	shadow.position.y = maxf(up, 0.0) * LONG + SOLES
	shadow.skew = clampf((sun.x - global_position.x) / 1900.0, -0.6, 0.6) * facing
	shadow.modulate.a = 0.50 * clampf(1.0 - up / 220.0, 0.25, 1.0)
