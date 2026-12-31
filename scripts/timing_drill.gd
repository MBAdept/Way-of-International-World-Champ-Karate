class_name TimingDrill
extends Node
## Practice for one situation: at the gong the opponent throws himself forward
## in a somersault, the player answers with a jump kick (up + fire). Shows how
## many pictures (1/60 s) after the gong the kick started and what came of it,
## next to the window measured by tools/tests/somersault_vs_jump_kick.gd.

const MEASURED := "res://data/salto_timing.json"
const TICKS := 60.0
## seconds until the gong: never the same, so that he has to react
const WAIT := Vector2(0.9, 1.9)
const SHOW := 2.2

enum Phase { OFF, WAIT, RUN, SHOW }

var fight: Fight
var phase := Phase.OFF
## kick by itself with these delays, one after the other (video); [] = the player kicks
var plan: Array = []
## pictures from the gong to the start of the kick, -1 = no kick yet
var delay := -1
## "", "full", "half", "miss"
var result := ""
var tries := 0
var hits := 0

var _t := 0.0
var _ticks := 0.0
## ticks that this picture adds; the player's input comes before they are counted
var _to_add := 0.0
var _book: Array = []


func _ready() -> void:
	process_priority = 5      # after the fighters, before the fight
	if FileAccess.file_exists(MEASURED):
		_book = JSON.parse_string(FileAccess.get_file_as_string(MEASURED))


func start(f: Fight) -> void:
	if fight == null:
		fight = f
		fight.scored.connect(_on_scored)
		fight.player.move_started.connect(_on_move)
	tries = 0
	hits = 0
	_again()


func stop() -> void:
	phase = Phase.OFF


## First and last picture of the measured window for the present settings:
## part "air" = hit in flight, "busy" = before he can act again; [] = none.
func window(part: String) -> Array:
	var marks: Array = Fight.START_X_NEAR if fight.near else Fight.START_X
	for row: Dictionary in _book:
		if row["motion"] == fight.motion and is_equal_approx(row["start"][0], marks[0]):
			return row[part][0] if not (row[part] as Array).is_empty() else []
	return []


func _again() -> void:
	fight.reset_points()
	fight.place(Fight.START_X_NEAR if fight.near else Fight.START_X)
	fight.live = false
	phase = Phase.WAIT
	delay = -1
	result = ""
	_t = randf_range(WAIT.x, WAIT.y) if plan.is_empty() else 1.0


func _process(delta: float) -> void:
	var dt := delta * fight.player.time_scale if fight != null else delta
	_to_add = 0.0
	match phase:
		Phase.WAIT:
			_t -= dt
			if _t <= 0.0:
				phase = Phase.RUN
				_ticks = 0.0
				fight.go()
				fight.opponent.play_move(&"somersault_forward")
				_kick_by_plan()
				_to_add = dt * TICKS
		Phase.RUN:
			_ticks += dt * TICKS
			_kick_by_plan()
			_to_add = dt * TICKS
			if result != "" or (delay >= 0 and not fight.player.busy) or _ticks > 150.0:
				if result == "":
					result = "miss" if delay >= 0 else "none"
				tries += 1
				hits += int(result == "full")
				phase = Phase.SHOW
				_t = SHOW
		Phase.SHOW:
			_t -= dt
			if _t <= 0.0 and fight.all_settled():
				if not plan.is_empty():
					plan.pop_front()
					if plan.is_empty() and OS.has_feature("movie"):
						get_tree().quit()
						return
				_again()


func _kick_by_plan() -> void:
	if not plan.is_empty() and delay < 0 and roundi(_ticks) >= int(plan[0]):
		fight.player.play_move(&"jump_kick")


func _on_move(anim: StringName) -> void:
	if phase == Phase.RUN and delay < 0 and anim == &"jump_kick":
		delay = roundi(_ticks + _to_add)


func _on_scored(who: int, _points: int, full: bool, _technique: Dictionary, _at: Vector2) -> void:
	if phase == Phase.RUN and who == 0 and result == "":
		result = "full" if full else "half"
