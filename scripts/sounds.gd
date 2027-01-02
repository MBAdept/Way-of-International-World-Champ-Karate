class_name Sounds
extends Node2D
## Everything one hears of the fight: swings, hits, shouts, cries of pain,
## landings, falls, steps, the gong and the new belt. Listens to the fighters and to the
## fight and decides nothing in them. What belongs to which move is in
## data/sounds.json, the files are listed in data/sound_files.json.
##
## Swings and shouts have to begin before the hit, so they are put on a list
## when the technique starts and played when their time has come.

## for tests: something is played (who = -1: gong, new belt)
signal played(who: int, group: String, file: String)
## something touches the ground: "step", "leap", "land" or "fall" (for the dust)
signal moment(who: int, f: Karateka, what: String)

const RULES := "res://data/sounds.json"
const FILES := "res://data/sound_files.json"
const DIR := "res://assets/sounds/"
const BUS := &"Sounds"
## sounds at the same time, besides one voice per fighter
const PLAYERS := 14
## how far to the side a sound goes at the edge of the picture (1 = completely)
const PANNING := 0.55
## played as they are, without a random pitch
const TUNED := ["gong", "rise", "master", "tick"]

var rules: Dictionary = {}
var muted := false:
	set(value):
		muted = value
		AudioServer.set_bus_mute(AudioServer.get_bus_index(BUS), value)

## Without a window (tests) nothing is really played. Such runs show thousands of
## pictures per second, and the engine frees the volume of a playing sound two
## pictures after a change, even if its mixer is still reading it: a rare crash.
var _silent := DisplayServer.get_name() == "headless"
var _fight: Fight
var _files: Dictionary = {}      # group -> [[stream, lead, name], ...]
var _last: Dictionary = {}       # group -> index played last
var _pool: Array[AudioStreamPlayer2D] = []
var _voices: Array[AudioStreamPlayer2D] = []
## still to come: {who, left (seconds), call}
var _queue: Array[Dictionary] = []
## per fighter: seconds until he may shout again
var _breath: Array[float] = []
## per fighter: seconds until the next step can be heard
var _stride: Array[float] = []
## per fighter: moments of the running move that have been heard already
var _heard: Array[Dictionary] = []
var _rng := RandomNumberGenerator.new()


func setup(fight: Fight, all: Array[Karateka]) -> void:
	_fight = fight
	rules = JSON.parse_string(FileAccess.get_file_as_string(RULES))
	var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILES))
	for group: String in list:
		_files[group] = (list[group] as Array).map(func(e: Array) -> Array: return [load(DIR + e[0]), float(e[1]), e[0]])
	for i in PLAYERS:
		_pool.append(_player())
	for i in all.size():
		_voices.append(_player())
		_breath.append(0.0)
		_stride.append(0.0)
		_heard.append({})
		all[i].move_started.connect(_on_move.bind(i, all[i]))
		all[i].frame_shown.connect(_on_frame.bind(i, all[i]))
	fight.scored.connect(_on_scored)
	fight.gong.connect(_on_gong)


func toggle() -> void:
	muted = not muted


## The same sequence of random choices every time (tests, videos).
func seed_with(value: int) -> void:
	_rng.seed = value


func _player() -> AudioStreamPlayer2D:
	var p := AudioStreamPlayer2D.new()
	p.bus = BUS
	p.attenuation = 0.0      # only left and right, nobody is farther away
	p.max_distance = 6000.0
	p.panning_strength = PANNING
	add_child(p)
	return p


func _process(delta: float) -> void:
	var dt := delta * _fight.player.time_scale
	for i in _breath.size():
		_breath[i] = maxf(_breath[i] - dt, 0.0)
		_stride[i] = maxf(_stride[i] - dt, 0.0)
	var due: Array[Dictionary] = []
	for e in _queue:
		e["left"] -= dt
		if e["left"] <= 0.0:
			due.append(e)
	for e in due:
		_queue.erase(e)
		(e["call"] as Callable).call()


# --------------------------------------------------------------- moments ----
func _on_move(anim: StringName, who: int, f: Karateka) -> void:
	_queue = _queue.filter(func(e: Dictionary) -> bool: return e["who"] != who)      # broken off
	_heard[who].clear()
	var a := f.info(anim)
	if String(anim).begins_with("hit_") or a.has("impact"):
		# at the very moment of the hit its crack would swallow the short cry
		_later(who, float(rules["shout"]["pain"]), _say.bind(who, f, "down" if a.has("impact") else "hurt"))
		return
	var mv: Dictionary = rules["moves"].get(String(anim), {})
	if not a.has("strike"):
		return
	var until := _seconds_to(a, int(a["strike"]["from"]), f)
	if mv.has("air"):
		var pick := _pick(mv["air"])
		_later(who, until - pick[1], _play.bind(who, f, mv["air"], pick))
	if mv.has("shout"):
		var chance: float = rules["shout"]["chance"][0 if who < _fight.humans else 1]
		if _breath[who] <= 0.0 and (mv.get("sure", false) or _rng.randf() < chance):
			_later(who, until - float(rules["shout"]["lead"]), _say.bind(who, f, mv["shout"]))


## Time until the running move shows this picture.
func _seconds_to(a: Dictionary, frame: int, f: Karateka) -> float:
	var steps := Motion.elapsed(a, frame) - Motion.elapsed(a, f.sprite.frame, f.sprite.frame_progress)
	return maxf(steps / (Motion.TICKS if a.has("ticks") else float(a["fps"])), 0.0)


func _on_frame(anim: StringName, frame: int, who: int, f: Karateka) -> void:
	if not f.is_visible_in_tree() or f.process_mode == Node.PROCESS_MODE_DISABLED:
		return
	if not f.busy:
		if _stride[who] <= 0.0 and frame in _ints(rules["steps"].get(String(anim), [])):
			_stride[who] = 0.1
			_play(who, f, "step", _pick("step"))
			moment.emit(who, f, "step")
		return
	if _heard[who].has(frame):      # a held or resumed picture is reported again
		return
	_heard[who][frame] = true
	if frame == int(f.info(anim).get("impact", -1)):
		_play(who, f, "fall", _pick("fall"))
		moment.emit(who, f, "fall")
		return
	var mv: Dictionary = rules["moves"].get(String(anim), {})
	if frame == int(mv.get("leap", -1)):
		_play(who, f, "leap", _pick("leap"))
		moment.emit(who, f, "leap")
	if frame in _ints(mv.get("land", [])):
		_play(who, f, "land", _pick("land"))
		moment.emit(who, f, "land")


func _on_scored(who: int, _points: int, full: bool, technique: Dictionary, _at: Vector2) -> void:
	var f := _fight.fighters[who]
	var group: String = rules["moves"].get(technique["anim"], {}).get("hit", "punch")
	if full:
		_play(who, f, group, _pick(group))
		_play(who, f, "graze", _pick("graze"), -5.0)      # the slap on top of the blow
		var t: Array = rules["shout"]["triumph"]
		if who < _fight.humans and _rng.randf() < float(t[0]):
			_later(who, float(t[1]), _say.bind(who, f, "long"))
	else:
		_play(who, f, "graze", _pick("graze"))
		_play(who, f, group, _pick(group), float(rules["half"]) - 5.0)


func _on_gong(soft: bool) -> void:
	_play(-1, null, "gong", _pick("gong"), -7.0 if soft else 0.0)


## The bull of the bonus round, see GameMode.moment. He can be heard before he is to be
## seen, fainter the farther away he is.
func beast(what: String, at: Vector2, _dir: float) -> void:
	var away := maxf(maxf(-at.x, at.x - 1920.0) - 200.0, 0.0)
	match what:
		"hoof", "snort", "huff", "moan", "skid", "moo", "moo_ask", "pop":
			_play_at(-1, at.x, what, _pick(what), -away / 80.0)
		"down":
			_play_at(-1, at.x, "fall", _pick("fall"))
		"burst":
			_play_at(-1, at.x, "pop", _pick("pop"), -9.0)
		"punch", "blow", "ram":
			var group := "punch" if what == "punch" else "kick"
			_play_at(-1, at.x, group, _pick(group))
			_play_at(-1, at.x, "graze", _pick("graze"), -5.0)


## The player gets a new belt, or a black one (master).
func promotion(master: bool) -> void:
	var group := "master" if master else "rise"
	_play(-1, null, group, _pick(group))


## The world map: he takes off, and the flag is rammed into the ground.
func journey(what: String) -> void:
	var group := "swoosh" if what == "fly" else "land"
	_play(-1, null, group, _pick(group), 0.0 if what == "fly" else 6.0)


## Writing a name: the cursor moves, or a letter is taken.
func tick(taken: bool) -> void:
	_play(-1, null, "tick", _pick("tick"), 0.0 if taken else -8.0)


# --------------------------------------------------------------- playing ----
func _later(who: int, seconds: float, call: Callable) -> void:
	if seconds <= 0.0:
		call.call()
	else:
		_queue.append({"who": who, "left": seconds, "call": call})


## One of the group, but not the same as last time: [stream, lead, name]
func _pick(group: String) -> Array:
	var all: Array = _files[group]
	var i := _rng.randi_range(0, all.size() - 1)
	if all.size() > 1 and i == int(_last.get(group, -1)):
		i = (i + _rng.randi_range(1, all.size() - 1)) % all.size()
	_last[group] = i
	return all[i]


func _play(who: int, f: Karateka, group: String, pick: Array, louder := 0.0) -> void:
	_play_at(who, f.ground_x() if f != null else 960.0, group, pick, louder)


func _play_at(who: int, x: float, group: String, pick: Array, louder := 0.0) -> void:
	var p := _free_player()
	p.position = Vector2(x, 540.0)
	var vary := 0.0 if group in TUNED else float(rules["vary"])
	_start(p, pick, float(rules["volume"][group]) + louder, _rng.randf_range(1.0 - vary, 1.0 + vary))
	played.emit(who, group, pick[2])


## A fighter has one voice: a cry of pain cuts off his shout.
func _say(who: int, f: Karateka, what: String) -> void:
	var voice := _voice(who)
	var pick := _pick(voice[what])
	var p := _voices[who]
	p.position = Vector2(f.ground_x(), 540.0)
	_start(p, pick, float(rules["volume"]["voice"]), float(voice["pitch"]) * _rng.randf_range(0.97, 1.03))
	if what == "short" or what == "long":
		_breath[who] = float(rules["shout"]["rest"])
	played.emit(who, voice[what], pick[2])


func _voice(who: int) -> Dictionary:
	var id := _fight.voice
	if who > 0 and who <= _fight.profiles.size():
		id = _fight.profiles[who - 1].get("voice", "man")
	return rules["voices"][id]


func _start(p: AudioStreamPlayer2D, pick: Array, volume: float, pitch: float) -> void:
	p.stream = pick[0]
	p.volume_db = volume
	p.pitch_scale = pitch * (0.6 if _fight.player.time_scale < 0.5 else 1.0)      # slow motion
	if not _silent:
		p.play()


## The first idle one; if all are busy the one that has played longest.
func _free_player() -> AudioStreamPlayer2D:
	var oldest := _pool[0]
	for p in _pool:
		if not p.playing:
			return p
		if p.get_playback_position() > oldest.get_playback_position():
			oldest = p
	return oldest


static func _ints(list: Array) -> Array:
	return list.map(func(v: float) -> int: return int(v))
