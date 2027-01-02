extends Node2D
## Proof of concept stage: joystick style input (8 directions, fire and a second
## button for acrobatics) mapped through data/moves.json. Three ways to play: the
## levels (scripts/campaign.gd), a free fight against the computer and training
## alone.
##
## Keys:  arrows / WASD = direction, Space / Ctrl / J = fire, Shift = acrobatics
##        (a punch, kick or headbutt stays in its end pose while the input is
##        held; another input changes straight into the other technique.
##        High kick: keep fire pressed and go to the other lower corner for a
##        half turn on the standing foot and a high kick that way, and so on)
##        Tab = two buttons / the former movesets A and B, G = drawn / Blender look, T = slow motion,
##        H = hit points, 1-5 = the fighter is hit, F11 = fullscreen, Esc = title screen
##        K = levels / free fight / training, R = start again, L = move list,
##        PageUp / PageDown = other level, M = music on / off, V = sounds on / off,
##        C = picture shakes on / off, O = the referee's misfortunes after every fight / by chance,
##        P = demo (in a fight the computer takes over the player)
##        For comparison: B = new / former movement (data/motion.json), N = new / former
##        starting distance, U = practice: jump kick against a somersault at the gong
## Command line (after "--"):  --level=<n>   --bonus (the round after that level)   --free   --solo   --watch   --demo
##        --blender   --shots=<directory>   --motion=<variant>   --near   --timing[=<delays>]   --prank

const MOVES_PATH := "res://data/moves.json"
const TITLE := "res://scenes/title.tscn"
## Two players share the keyboard: of the other keys only these do something, the
## letters between their hands are too easily hit.
const MATCH_KEYS := ["kk_list", "kk_music", "kk_fullscreen", "kk_title"]
## how long the demo keeps a punch or kick in its hit pose
const DEMO_HOLD := 0.4
const HOME_X := 1280.0
const CALL_TIME := 1.4
## training: the move list covers the left part of the stage
const SOLO_MIN_X := 800.0
const SOLO_MAX_X := 1780.0

@onready var fighter: Karateka = $Karateka
@onready var opponent: Karateka = $Opponent
@onready var opponent_2: Karateka = $Opponent2
@onready var fight: Fight = $Fight
@onready var campaign: Campaign = $Campaign
@onready var stage: Stage = $Stage
@onready var hud: Control = $HudLayer/Hud
@onready var markers: Node2D = $Markers

## "levels", "free", "solo", "timing" or "match" (two players)
var play := "levels"
var drill := TimingDrill.new()
var versus := Versus.new()
var sounds := Sounds.new()
var grading := Grading.new()
var page := ScorePage.new()
var journey := Journey.new()
var effects := Effects.new()
var moves: Dictionary = {}
## "two", or "a" and "b": one button only, and a key to switch over
var set_id := "two"
var table: Dictionary = {}
var show_points := false
var show_list := true
var demo := false
## last judgement: {who, text, points, left (seconds)}
var call_out: Dictionary = {}
## short message about a setting that has just been changed: {text, left}
var note: Dictionary = {}

## the player's hand on his fighter; in a match there is another one
var pilot: Pilot
var pilots: Array[Pilot] = []
var _demo_list: Array = []
var _demo_wait := 0.0
var _demo_round := 0
var _demo_hold := 0.0
var _demo_turns := 0
var _popup_done := false


func _ready() -> void:
	Controls.register()
	Input.joy_connection_changed.connect(_on_pad)
	stage.music.muted = not Settings.music
	campaign.referee.prank.running.connect(stage.music.hush)
	moves = JSON.parse_string(FileAccess.get_file_as_string(MOVES_PATH))
	pilot = Pilot.new(fighter)
	pilots = [pilot]
	_select_set(set_id)
	fighter.move_started.connect(_on_move_started)
	fighter.move_finished.connect(_on_move_finished)
	markers.draw.connect(_draw_markers)
	fight.setup(moves)
	fight.scored.connect(_on_scored)
	add_child(drill)
	versus.fight = fight
	versus.referee = campaign.referee
	versus.stage = stage
	versus.campaign = campaign
	add_child(versus)
	add_child(sounds)
	var all: Array[Karateka] = [fighter, opponent, opponent_2]
	sounds.setup(fight, all)
	_set_effects(all)
	campaign.moment.connect(effects.beast)
	campaign.moment.connect(sounds.beast)
	grading.fighter = fighter
	add_child(grading)
	grading.promoted.connect(func(rank: int) -> void: sounds.promotion(Ranks.dan(rank) > 0))
	$HudLayer.add_child(page)
	$HudLayer.add_child(journey)
	campaign.travels.connect(_on_travels)
	journey.done.connect(campaign.arrive)
	journey.heard.connect(sounds.journey)
	campaign.ended.connect(page.show_run)
	page.entered.connect(func(place: int) -> void: sounds.promotion(place == 0))
	page.touched.connect(sounds.tick)
	var args := OS.get_cmdline_user_args()
	_set_look(not args.has("--blender"))
	fight.near = args.has("--near")
	hud.setup(self)
	var first := 0
	for arg in args:
		if arg.begins_with("--level="):
			first = int(arg.trim_prefix("--level=")) - 1
		elif arg.begins_with("--shots="):
			play = "solo"
			_run_shots(arg.trim_prefix("--shots="))
		elif arg.begins_with("--motion="):
			fight.set_motion(arg.trim_prefix("--motion="))
		elif arg.begins_with("--timing"):
			play = "timing"
			if "=" in arg:
				drill.plan = Array(arg.get_slice("=", 1).split(",")).map(func(v: String) -> int: return int(v))
	for arg in args:
		if arg.begins_with("--figure="):
			Settings.figures[0] = arg.get_slice("=", 1)
		elif arg.begins_with("--figure2="):
			Settings.figures[1] = arg.get_slice("=", 1)
		elif arg.begins_with("--match="):
			Settings.players = 2
			Settings.contest = arg.get_slice("=", 1)
	if Settings.players == 2:
		play = "match"
	if args.has("--solo") or args.has("--demo"):
		play = "solo"
	elif args.has("--free"):
		play = "free"
	set_play(play, first)
	if args.has("--bonus") and play == "levels" and campaign.has_bonus(campaign.index):
		campaign.begin(campaign.index, 0, true)
	demo = args.has("--demo")
	if args.has("--prank"):
		Prank.when = Prank.ALWAYS
	fight.auto_player = args.has("--watch")


## "levels": the levels one after the other, "free": endless fight against the
## computer, "solo": training alone, "timing": see TimingDrill.
func set_play(id: String, level := 0) -> void:
	play = id
	demo = false
	show_list = id == "solo"
	call_out = {}
	pilot.current = {}
	campaign.stop()
	drill.stop()
	versus.stop()
	fight.set_active(id != "solo")
	pilots = [pilot]
	pilot.prefix = "kk"
	_wear_figure()
	match id:
		"match":
			pilot.prefix = "p1"
			pilots.append(Pilot.new(opponent, "p2"))
			_select_set("two")
			versus.begin(Settings.contest)
		"levels":
			campaign.here = ""
			campaign.go(level)
		"free":
			stage.show_stage("")
			fight.set_opponents(["sparring"])
			fight.restart()
		"timing":
			stage.show_stage("")
			fight.set_opponents(["sparring"])
			fight.tame = true
			drill.start(fight)
		"solo":
			stage.show_stage("")
			fighter.min_x = SOLO_MIN_X
			fighter.max_x = SOLO_MAX_X
			fighter.reset_to(HOME_X, 1)


## The player's figure is the one he has chosen.
func _wear_figure() -> void:
	Roster.dress(fighter, Settings.figures[0])
	fight.voice = Roster.voice(Settings.figures[0])
	journey.figure = Settings.figures[0]


## Dust in front of the fighters and behind them, and the picture shakes.
func _set_effects(all: Array[Karateka]) -> void:
	effects.setup(fight, sounds, all)
	effects.shaking = Settings.shake
	add_child(effects)
	move_child(effects, markers.get_index())
	add_child(effects.behind)
	move_child(effects.behind, stage.get_index() + 1)
	fight.struck.connect(func(who: int, victim: int, full: bool, at: Vector2) -> void:
		var way := fight.fighters[victim].ground_x() - fight.fighters[who].ground_x()
		effects.hit(at, signf(way) if way != 0.0 else float(fight.fighters[who].facing), full))
	stage.changed.connect(func() -> void: effects.set_floor(stage.ground()))
	effects.set_floor(stage.ground())


func _on_travels(to: String, been: Array, levels: String) -> void:
	var rank := Ranks.of(campaign.total)
	journey.belt_sheen = Ranks.sheen(rank)
	journey.belt = Ranks.color(rank)
	journey.drawn = fighter.drawn
	call_out = {}
	stage.music.change(journey.music)
	journey.show_trip(to, been, levels, stage.music.stream == null or been.is_empty())


func _set_look(drawn: bool) -> void:
	for f: Karateka in [fighter, opponent, opponent_2, campaign.referee]:
		f.drawn = drawn


# ---------------------------------------------------------------- input ----
func _on_pad(_pad: int, _there: bool) -> void:
	Controls.share_pads()


func stick() -> Vector2i:
	return pilot.stick()


func has_acro() -> bool:
	return moves["sets"][set_id].has("take")


func button() -> String:
	return pilot.button()


func input_key(looks: int) -> String:
	return pilot.input_key(looks)


func _unhandled_input(event: InputEvent) -> void:
	if journey.waiting():
		if event.is_action_pressed("kk_fire") or event.is_action_pressed("kk_enter"):
			journey.fire()
	elif play == "match":
		if Controls.is_fire(event) or event.is_action_pressed("kk_enter"):
			versus.fire()
	elif event.is_action_pressed("kk_fire") and play == "levels":
		campaign.fire()
	var key := event as InputEventKey
	if play == "match" and not MATCH_KEYS.any(func(a: String) -> bool: return event.is_action_pressed(a)):
		return
	if key != null and key.pressed and not key.echo and play not in ["levels", "match"]:
		var n := int(key.physical_keycode) - KEY_1
		if n >= 0 and n < (moves["reactions"] as Array).size():
			_hit(moves["reactions"][n])
	if event.is_action_pressed("kk_set"):
		_select_set({"two": "a", "a": "b"}.get(set_id, "two"))
		_note("Steuerung: " + ("Feuer und Akrobatik" if has_acro() else "bisher, " + set_label()))
	elif event.is_action_pressed("kk_look"):
		_set_look(not fighter.drawn)
	elif event.is_action_pressed("kk_slow"):
		var speed := 0.25 if fighter.time_scale > 0.5 else 1.0
		for f: Karateka in [fighter, opponent, opponent_2]:
			f.time_scale = speed
	elif event.is_action_pressed("kk_fight"):
		set_play({"levels": "free", "free": "solo"}.get(play, "levels"))
	elif event.is_action_pressed("kk_timing"):
		set_play("timing" if play != "timing" else "free")
	elif event.is_action_pressed("kk_motion"):
		var all := Motion.names()
		fight.set_motion(all[(all.find(fight.motion) + 1) % all.size()])
		_note("Bewegung: " + Motion.label(fight.motion))
		if play == "timing":
			drill.start(fight)
	elif event.is_action_pressed("kk_near"):
		fight.near = not fight.near
		_note("Startabstand: " + ("bisheriger (35 % / 65 %)" if fight.near else "neuer (25 % / 75 %)"))
		if play == "timing":
			drill.start(fight)
	elif event.is_action_pressed("kk_restart"):
		call_out = {}
		if play == "levels":
			campaign.retry()
		elif play == "free":
			fight.restart()
		elif play == "timing":
			drill.start(fight)
	elif event.is_action_pressed("kk_level_up") and play == "levels":
		campaign.next()
	elif event.is_action_pressed("kk_level_down") and play == "levels":
		campaign.back()
	elif event.is_action_pressed("kk_music"):
		stage.music.toggle()
		Settings.set_music(not stage.music.muted)
	elif event.is_action_pressed("kk_sounds"):
		sounds.toggle()
		_note("Klänge aus" if sounds.muted else "Klänge an")
	elif event.is_action_pressed("kk_shake"):
		effects.shaking = not effects.shaking
		Settings.set_shake(effects.shaking)
		_note("Bildwackeln an" if effects.shaking else "Bildwackeln aus")
	elif event.is_action_pressed("kk_prank"):
		Prank.when = Prank.BY_CHANCE if Prank.when == Prank.ALWAYS else Prank.ALWAYS
		_note("Streiche: nach jedem Kampf" if Prank.when == Prank.ALWAYS else "Streiche: ab und zu")
	elif event.is_action_pressed("kk_list"):
		show_list = not show_list
	elif event.is_action_pressed("kk_points"):
		show_points = not show_points
	elif event.is_action_pressed("kk_fullscreen"):
		Settings.set_fullscreen(get_window(), not Settings.is_full(get_window()))
	elif event.is_action_pressed("kk_title"):
		get_tree().change_scene_to_file(TITLE)
	elif event.is_action_pressed("kk_demo") and fight.active:
		fight.auto_player = not fight.auto_player
		pilot.current = {}
		fighter.hold = false
		fighter.walk(0)
	elif event.is_action_pressed("kk_demo"):
		demo = not demo
		_demo_list.clear()
		_demo_round = 0
		fighter.walk(0)


# ---------------------------------------------------------------- moves ----
func _select_set(id: String) -> void:
	set_id = id
	var s: Dictionary = moves["sets"][id]
	table = {}
	if s.has("inherits"):
		table = (moves["sets"][s["inherits"]]["moves"] as Dictionary).duplicate()
	for key: String in s["moves"]:
		table[key] = s["moves"][key]
	for key: String in s.get("take", {}):
		var from: Array = s["take"][key]
		table[key] = moves["sets"][from[0]]["moves"][from[1]]
	for p in pilots:
		_teach(p)


func _teach(p: Pilot) -> void:
	p.table = table
	p.links = moves["linked"]
	p.acro = has_acro()


func _note(text: String) -> void:
	note = {"text": text, "left": 2.5}


## The points on the player's board; training and practice have none.
func score() -> int:
	match play:
		"levels":
			return campaign.score()
		"free":
			return fight.points[0]
	return 0


func set_label() -> String:
	return moves["sets"][set_id]["label"]


func _process(delta: float) -> void:
	markers.queue_redraw()
	if page.visible and campaign.state != Campaign.State.SCORES:
		page.close()
	journey.auto = fight.auto_player
	if journey.waiting() and campaign.state != Campaign.State.TRAVEL:
		journey.close()
	if not journey.visible:
		grading.follow(score(), delta * fighter.time_scale)
	if not call_out.is_empty():
		call_out["left"] -= delta
		if call_out["left"] <= 0.0:
			call_out = {}
	if not note.is_empty():
		note["left"] -= delta
		if note["left"] <= 0.0:
			note = {}
	if not fight.active and fighter.busy and not _popup_done and fighter.is_striking():
		_popup_done = true
		_score_popup()
	if fight.auto_player or (fight.active and not fight.live):
		return
	if demo:
		_demo_step(delta)
		return
	for p in pilots:
		p.step(delta)


## Number keys and demo: be hit without an opponent.
func _hit(reaction: Dictionary) -> void:
	if fighter.take_hit(StringName(reaction["anim"])):
		# in the air a stagger turns into a fall: show what is really played
		pilot.current = _reaction(String(fighter.current)).duplicate()


func current_move() -> Dictionary:
	return pilot.current if fighter.busy else {}


func current_key() -> String:
	if fighter.busy:
		return pilot.current.get("key", "")
	if fighter.walking > 0:
		return "forward"
	if fighter.walking < 0:
		return "back"
	return ""


func _on_move_started(_anim: StringName) -> void:
	_popup_done = false


func _on_move_finished(_anim: StringName) -> void:
	pass


static func score_text(mv: Dictionary) -> String:
	if mv.has("info"):
		return mv["info"]
	var parts: PackedStringArray = []
	if mv.has("half"):
		parts.append("Halber Punkt %d" % int(mv["half"]))
	if mv.has("full"):
		parts.append("Voller Punkt %d" % int(mv["full"]))
	if mv.has("double"):
		parts.append("Doppeltreffer %d" % int(mv["double"]))
	return " · ".join(parts) if parts.size() > 0 else "keine Wertung"


## A technique has hit in the fight.
func _on_scored(who: int, score: int, full: bool, technique: Dictionary, at: Vector2) -> void:
	call_out = {"who": who, "text": "%s · %s" % ["Voller Punkt" if full else "Halber Punkt", technique["name"]],
			"points": score, "left": CALL_TIME}
	if score > 0:
		_popup("+%d" % score, at)


## Training: floating score values at the striking limb show where and when the
## move would score.
func _score_popup() -> void:
	var mv := pilot.current
	if not (mv.has("half") or mv.has("full")):
		return
	var pts := fighter.strike_points()
	if pts.is_empty():
		return
	var text := ""
	if mv.has("half"):
		text = "%d / %d" % [int(mv["half"]), int(mv["full"])]
	else:
		text = "%d / 2× %d" % [int(mv["full"]), int(mv.get("double", 0))]
	_popup(text, fighter.point(pts[0]))


func _popup(text: String, at: Vector2) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 34)
	label.add_theme_color_override("font_color", Color(1.0, 0.92, 0.45))
	label.add_theme_color_override("font_outline_color", Color(0.08, 0.06, 0.12))
	label.add_theme_constant_override("outline_size", 8)
	label.position = at + Vector2(-60, -70)
	add_child(label)
	var tw := create_tween()
	tw.tween_property(label, "position:y", label.position.y - 70.0, 0.9)
	tw.parallel().tween_property(label, "modulate:a", 0.0, 0.9).set_ease(Tween.EASE_IN)
	tw.tween_callback(label.queue_free)


func _draw_markers() -> void:
	if not show_points:
		return
	if fight.active:
		fight.fighters.map(_draw_points)
	else:
		_draw_points(fighter)


## Body points; in a fight also the zones the hit test uses.
func _draw_points(f: Karateka) -> void:
	var pose := f.pose()
	if fight.active and not f.is_down():
		var shapes := HitTest.shapes(pose)
		for zone: String in shapes:
			for seg: Array in shapes[zone]:
				var r: float = HitTest.RADIUS[zone]
				markers.draw_circle(seg[0], r, Color(0.3, 0.9, 1.0, 0.16))
				if seg[0] != seg[1]:
					markers.draw_circle(seg[1], r, Color(0.3, 0.9, 1.0, 0.16))
					markers.draw_line(seg[0], seg[1], Color(0.3, 0.9, 1.0, 0.16), r * 2.0)
	for p: String in ["head", "chest", "hips", "fist_L", "fist_R", "ball_L", "ball_R"]:
		markers.draw_circle(pose[p], 5.0, Color(0.3, 0.9, 1.0, 0.8))
	if f.is_striking():
		for p: String in f.strike_points():
			markers.draw_circle(pose[p], 16.0, Color(1.0, 0.3, 0.2, 0.55))
			markers.draw_arc(pose[p], 22.0, 0.0, TAU, 32, Color(1.0, 0.9, 0.3), 3.0)


# ----------------------------------------------------------------- demo ----
func _demo_step(delta: float) -> void:
	if fighter.busy:
		if fighter.is_holding():
			_demo_hold -= delta
			if _demo_hold <= 0.0 and _demo_turns > 0:
				_demo_turns -= 1
				_demo_hold = DEMO_HOLD
				pilot.current = pilot.linked("down_back+fire").duplicate()
				pilot.current["key"] = "down_forward+fire"
				fighter.change_to(StringName(pilot.current["anim"]))
		fighter.hold = _demo_hold > 0.0
		return
	_demo_wait -= delta
	if _demo_wait > 0.0:
		return
	if fighter.walking != 0:
		fighter.walk(0)          # finish the step, then go on
		_demo_wait = 0.5
		return
	if _demo_list.is_empty():
		if _demo_round >= (1 if has_acro() else 2) and OS.has_feature("movie"):
			get_tree().quit()      # a recorded demo ends after all techniques
			return
		if _demo_round > 0 and not has_acro():
			_select_set("b" if set_id == "a" else "a")
		_demo_round += 1
		for k: String in moves["order"]:
			if table.get(k, {}).get("anim", "") != "":
				_demo_list.append(k)
		if set_id != "b":
			for r: Dictionary in moves["reactions"]:
				_demo_list.append("hit:" + r["anim"])
	var key: String = _demo_list[0]
	var hit := key.begins_with("hit:")
	var anim: String = key.trim_prefix("hit:") if hit else table[key]["anim"]
	# a move that would carry the fighter too far from the middle is preceded
	# by a turn, so the demo stays on stage
	var dx := 0.0
	if anim.begins_with("walk"):
		dx = 240.0 if anim == "walk_forward" else -240.0
	else:
		dx = float(fighter.info(anim).get("end_travel", [0.0, 0.0])[0])
	var off := fighter.position.x - HOME_X
	var target := off + fighter.facing * dx
	if absf(target) > 330.0 and absf(target) > absf(off):
		pilot.execute("up_back")
		_demo_wait = 0.3
		return
	_demo_list.pop_front()
	if hit:
		_hit(_reaction(anim))
		_demo_wait = 0.45
		return
	_demo_hold = DEMO_HOLD
	_demo_turns = 2 if anim == "high_kick" else 0
	pilot.execute(key)
	_demo_wait = 1.0 if anim.begins_with("walk") else 0.45


func _reaction(anim: String) -> Dictionary:
	for r: Dictionary in moves["reactions"]:
		if r["anim"] == anim:
			return r
	return {}


func _run_shots(dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	await get_tree().create_timer(0.6).timeout
	var shots := [["idle", 0, "a", ""], ["punch_head", 4, "a", "up_forward"], ["high_kick", 5, "a", "down_forward+fire"],
			["spin_side_kick", 9, "a", "back+fire"], ["leg_sweep", 6, "a", "down"], ["jump_kick", 8, "a", "up+fire"],
			["split_kick", 7, "b", "up_back+fire"], ["flik_flak", 7, "b", "back+fire"],
			["turn_high_kick", 7, "b", "down_back+fire"],
			["hit_head", 2, "a", "hit:hit_head"], ["hit_body", 3, "a", "hit:hit_body"],
			["fall_back", 3, "a", "hit:fall_back"], ["fall_sweep", 3, "a", "hit:fall_sweep"],
			["lie_back", 1, "a", "hit:fall_back"], ["get_up_back", 4, "a", "hit:fall_back"],
			["fall_front", 8, "a", "hit:fall_front"], ["lie_front", 1, "a", "hit:fall_front"],
			["get_up_front", 5, "a", "hit:fall_front"]]
	if fighter.drawn:
		# every drawn animation that has a shot
		shots.append(["front_kick", 6, "a", "forward+fire"])
		shots.append(["low_kick", 5, "a", "down_forward"])
		shots.append(["somersault_forward", 7, "a", "up_forward+fire"])
		shots = shots.filter(func(sh: Array) -> bool: return fighter.has_drawn(sh[0]))
	show_points = false
	for shot in shots:
		_select_set(shot[2])
		if shot[3] != "":
			if shot[3].begins_with("hit:"):
				_hit(_reaction(shot[3].trim_prefix("hit:")))
			else:
				pilot.execute(shot[3])
			while fighter.busy and (fighter.current != StringName(shot[0]) or fighter.sprite.frame < int(shot[1])):
				await get_tree().process_frame
			fighter.time_scale = 0.0
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var tag := "_drawn" if fighter.drawn else ""
		get_viewport().get_texture().get_image().save_png(dir.path_join("%s%s.png" % [shot[0], tag]))
		fighter.time_scale = 1.0
		while fighter.busy:
			await get_tree().process_frame
		if fighter.facing < 0:
			fighter.facing = 1
		fighter.position.x = HOME_X
		await get_tree().create_timer(1.0).timeout      # let the score popup fade out
	get_tree().quit()
