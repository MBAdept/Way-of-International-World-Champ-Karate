class_name Referee
extends Karateka
## The referee: same sprite sheet in a grey gi, seen from the front. He steps
## in next to the fighter he has to announce and points at him: arm stretched
## out sideways = half point, raised = full point or win.

const FADE := 0.18
## distance from the body of the fighter he points at, room at the edges
const BESIDE := 165.0
const EDGE := 130.0
const WIDTH := 1920.0

var _tween: Tween
var _leaving := false


func _ready() -> void:
	super()
	rest = &"ref_stand"
	keep_last = true      # the arm stays up until he leaves
	visible = false
	min_x = 0.0
	max_x = WIDTH


## Appear at `x`, arms down.
func step_in(x := WIDTH * 0.5) -> void:
	var moved := absf(x - position.x) > 1.0
	reset_to(x, facing, &"ref_stand")
	if visible and not _leaving and not moved:
		return
	if moved or not visible:
		modulate.a = 0.0
	visible = true
	_leaving = false
	_fade(1.0)


## Announce a point or the winner. scorer / other: left and right end of the
## two fighters in the picture. He stands on the free side of the scorer.
func call_point(full: bool, scorer: Vector2, other: Vector2) -> void:
	var left := scorer.x + scorer.y < other.x + other.y
	var x := scorer.x - BESIDE if left else scorer.y + BESIDE
	if x < EDGE or x > WIDTH - EDGE:      # no room there: behind the other one
		x = maxf(scorer.y, other.y) + BESIDE if left else minf(scorer.x, other.x) - BESIDE
	step_in(x)
	facing = 1 if scorer.x + scorer.y > 2.0 * x else -1
	play_move(&"ref_full" if full else &"ref_half")


func leave(at_once := false) -> void:
	if at_once:
		if _tween != null:
			_tween.kill()
		visible = false
		_leaving = false
	elif visible and not _leaving:
		_leaving = true
		_fade(0.0)


func _fade(to: float) -> void:
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", to, FADE)
	if to <= 0.0:
		_tween.tween_callback(hide)
