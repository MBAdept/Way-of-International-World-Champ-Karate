class_name Music
extends AudioStreamPlayer
## Music of the stages, looped. The same piece simply plays on when the next
## stage uses it too, otherwise it fades out.

## leaves room for the sounds of the fight
const VOLUME := -3.0
const FADE := 1.2

var piece := ""
var muted := false

var _tween: Tween = null


## "" = silence
func change(path: String) -> void:
	if path == piece:
		return
	piece = path
	if _tween != null:
		_tween.kill()
	if path != "":
		_start()
	elif playing:
		_tween = create_tween()
		_tween.tween_property(self, "volume_db", -50.0, FADE).set_ease(Tween.EASE_IN)
		_tween.tween_callback(stop)


func toggle() -> void:
	muted = not muted
	stream_paused = muted


func _start() -> void:
	var s: AudioStream = load(piece)
	if s is AudioStreamOggVorbis:
		s.loop = true
	stream = s
	volume_db = VOLUME
	play()
	stream_paused = muted
