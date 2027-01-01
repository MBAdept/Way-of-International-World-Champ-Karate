class_name Grading
extends Node
## The player rises with his score: the belt he wears is the one that belongs to
## the points on his board (data/belts.json). A new belt is awarded a moment
## after the points, with a message (drawn by the HUD) and a sound. With a new
## game the score starts again, and the belt goes back without a word.

signal promoted(rank: int)

## seconds between the points and the new belt: the sound of the hit is over
const WAIT := 0.6
## how long the message stays
const SHOW := 3.4
## how long the new belt glows
const GLOW := 0.9

var fighter: Karateka
var rank := 0
## the belt just awarded: {rank, before, t (seconds)}
var news: Dictionary = {}

var _wait := 0.0


## Called every frame with the points on the board.
func follow(score: int, delta: float) -> void:
	var now := Ranks.of(score)
	if now < rank:
		rank = now
		news = {}
		_wait = 0.0
		_tie()
	elif now > rank:
		_wait += delta
		if _wait >= WAIT:
			_wait = 0.0
			news = {"rank": now, "before": rank, "t": 0.0}
			rank = now
			_tie()
			promoted.emit(rank)
	if news.is_empty():
		return
	news["t"] += delta
	_glow(clampf(1.0 - news["t"] / GLOW, 0.0, 1.0))
	if news["t"] >= SHOW:
		news = {}


func _tie() -> void:
	fighter.belt_sheen = Ranks.sheen(rank)
	fighter.belt = Ranks.color(rank)


func _glow(amount: float) -> void:
	var m := fighter.sprite.material as ShaderMaterial
	if m == null or fighter.belt.a <= 0.0:
		return
	var c := fighter.belt.lerp(Color(1.0, 0.97, 0.80), amount * amount)
	m.set_shader_parameter("belt", Vector3(c.r, c.g, c.b))
	m.set_shader_parameter("belt_sheen", fighter.belt_sheen + 0.6 * amount)
