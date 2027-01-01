class_name Music
extends AudioStreamPlayer
## Music of the stages, looped. The same piece simply plays on when the next
## stage uses it too, otherwise it fades out. A piece with an intro repeats from
## its loop_offset on (set in the import settings of the file).

## leaves room for the sounds of the fight, which also push it back a little
## while they last (compressor of the bus, default_bus_layout.tres)
const VOLUME := -4.0
const BUS := &"Music"
const FADE := 1.2
## it steps back while something is going on that wants to be heard (Prank)
const HUSHED := -11.0
const HUSH := 0.35

var piece := ""
var muted := false

var _tween: Tween = null


func _init() -> void:
	bus = BUS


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


func hush(on: bool) -> void:
	if piece == "" or not playing:
		return
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(self, "volume_db", VOLUME + (HUSHED if on else 0.0), HUSH if on else 2.0 * HUSH)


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
