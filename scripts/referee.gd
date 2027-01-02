class_name Referee
extends Karateka
## The referee: same sprite sheet, seen from the front, as an old master in a
## black gi (entry "referee" of data/opponents.json). He steps
## in next to the fighter he has to announce and points at him: arm stretched
## out sideways = half point, raised = full point or win.

const FADE := 0.18
## distance from the body of the fighter he points at, room he needs at least
## next to anyone, room at the edges
const BESIDE := 165.0
const ROOM := 90.0
const EDGE := 130.0
const WIDTH := 1920.0
## his mouth, seen from the feet
const MOUTH := Vector2(0.0, -312.0)

## something happens to him, now and then
var prank := Prank.new()
## the place from which he still wears something, until the next fight begins
var keeps := ""

var _balloon := Balloon.new()
var _tween: Tween
var _leaving := false
## the dye of the Blender render while the drawn figure is shown
var _dyed: Material


func _ready() -> void:
	super()
	var profile: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Fight.OPPONENTS_PATH))["referee"]
	look = profile["look"]
	gi = HeadLook.color(profile["gi"])
	rest = &"ref_stand"
	keep_last = true      # the arm stays up until he leaves
	visible = false
	min_x = 0.0
	max_x = WIDTH
	add_child(prank)
	add_child(_balloon)


## In the drawn look he is a figure of his own, with his own head and gi: nothing
## to dye or to put on.
func _fit_dye() -> void:
	if not showing_drawn():
		if _dyed != null:
			sprite.material = _dyed
		super()
		return
	if sprite.material != null:
		_dyed = sprite.material
		sprite.material = null
	if _head != null:
		_head.visible = false


## Appear at `x`, arms down.
func step_in(x := WIDTH * 0.5) -> void:
	_end_prank()
	var moved := absf(x - position.x) > 1.0
	reset_to(x, facing, &"ref_stand")
	if visible and not _leaving and not moved:
		return
	if moved or not visible:
		modulate.a = 0.0
	visible = true
	_leaving = false
	_fade(1.0)


## Announce a point or the winner. scorer / others: left and right end of the
## fighters in the picture. He stands next to the scorer where there is room,
## if possible not between him and the others.
func call_point(full: bool, scorer: Vector2, others: Array[Vector2]) -> void:
	step_in(_place_beside(scorer, others))
	facing = 1 if scorer.x + scorer.y > 2.0 * position.x else -1
	play_move(&"ref_full" if full else &"ref_half")


## Announce something that concerns nobody in particular: as far in the middle
## as there is room.
func call_all(everyone: Array[Vector2]) -> void:
	step_in(_place_beside(Vector2.ONE * WIDTH * 0.5, everyone, 0.0))


func _place_beside(target: Vector2, others: Array[Vector2], beside := BESIDE) -> float:
	var best := INF
	var place := WIDTH * 0.5
	for x in range(int(EDGE), int(WIDTH - EDGE) + 1, 5):
		var side := 1 if 2.0 * x > target.x + target.y else -1
		var cost := absf(_gap(x, target) - beside)
		if beside > 0.0:
			cost += maxf(ROOM - _gap(x, target), 0.0) * 8.0
		for o in others:
			cost += maxf(BESIDE - _gap(x, o), 0.0) + maxf(ROOM - _gap(x, o), 0.0) * 8.0
			if beside > 0.0 and side * (o.x + o.y - target.x - target.y) > 0.0:
				cost += 40.0
		if cost < best:
			best = cost
			place = x
	return place


## Distance from `x` to a body, negative inside.
static func _gap(x: float, body: Vector2) -> float:
	return maxf(body.x - x, x - body.y)


## Stand next to a fighter and only tell him something.
func stand_by(who: Vector2, others: Array[Vector2] = []) -> void:
	step_in(_place_beside(who, others))
	facing = 1 if who.x + who.y > 2.0 * position.x else -1


## In words, in a speech balloon, until he leaves: on the side away from the one he
## points at if there is room. "" = nothing.
func say(words: String) -> void:
	var side := -facing
	var end := position.x + side * _balloon.reach(words)
	if end < 20.0 or end > WIDTH - 20.0:
		side = -side
	_balloon.say(words, MOUTH, side)


func saying() -> String:
	return _balloon.text


## He stands in the middle, and things take their course (see Prank): the mode calls
## prank.advance() until prank.done. looks = the side of the arm he raises at the end.
func suffer(place: String, looks: int, lines: Array = []) -> void:
	leave(true)
	step_in()
	if _tween != null:
		_tween.kill()
	modulate.a = 1.0
	visual.visible = false
	prank.start(place, looks, lines)


## The next fight begins, and he still has it on.
func show_off(everyone: Array[Vector2]) -> void:
	if keeps == "" or not drawn:
		return
	call_all(everyone)
	visual.visible = false
	prank.still(keeps)


func _end_prank() -> void:
	_balloon.say("")
	prank.close()
	visual.visible = true


func leave(at_once := false) -> void:
	if at_once:
		if _tween != null:
			_tween.kill()
		_gone()
	elif visible and not _leaving:
		_leaving = true
		_fade(0.0)


func _fade(to: float) -> void:
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "modulate:a", to, FADE)
	if to <= 0.0:
		_tween.tween_callback(_gone)


func _gone() -> void:
	visible = false
	_leaving = false
	_end_prank()
