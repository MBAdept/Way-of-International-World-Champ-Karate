extends SceneTree
## Test of the ranks: does every score lead to the right belt, does the player
## rise a moment after the points (once, with one sound), does a new game start
## with the white belt again, and is there a belt mask for every frame of both
## looks?
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/belts.gd

## as agreed: points, grade, belt
const PLAN := [
	[0, "9. Kyu", "Weißgurt"], [21000, "8. Kyu", "Gelbgurt"], [45000, "7. Kyu", "Orangegurt"], [66000, "6. Kyu", "Grüngurt"],
	[90000, "5. Kyu", "Blaugurt"], [120000, "4. Kyu", "Violettgurt"], [150000, "3. Kyu", "Braungurt"], [180000, "2. Kyu", "Braungurt"],
	[210000, "1. Kyu", "Braungurt"], [240000, "1. Dan", "Schwarzgurt"]]
const DAN_STEP := 45000

var main: Node
var grading: Grading
var me: Karateka
var heard: Array[String] = []
var rises: Array[int] = []
var fails := 0


func _initialize() -> void:
	Prank.when = Prank.NEVER
	_table()
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	grading = main.grading
	me = main.fighter
	main.fight.tame = true
	main.sounds.played.connect(func(who: int, group: String, _file: String) -> void:
		if who < 0 and group != "gong":
			heard.append(group))
	grading.promoted.connect(func(rank: int) -> void: rises.append(rank))
	_masks()
	await _free()
	await _levels()
	await _looks()
	print("belts: %d errors" % fails)
	quit(1 if fails > 0 else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
	print("%s  %s" % ["ok  " if ok else "FAIL", what])


func _step(n := 1) -> void:
	for i in n:
		await process_frame


func _table() -> void:
	var wrong := []
	for i in PLAN.size():
		var p: Array = PLAN[i]
		if Ranks.of(p[0]) != i or Ranks.grade(i) != p[1] or Ranks.belt_name(i) != p[2]:
			wrong.append(p)
		if p[0] > 0 and Ranks.of(p[0] - 1) != i - 1:
			wrong.append([p[0] - 1])
	for d in range(1, 11):
		var at := 240000 + (d - 1) * DAN_STEP
		var r := Ranks.of(at)
		if Ranks.grade(r) != "%d. Dan" % d or Ranks.dan(r) != d or Ranks.dan(Ranks.of(at - 1)) != d - 1:
			wrong.append(at)
	_check(wrong.is_empty() and Ranks.size() == 19, "19 ranks, each from its first point on %s" % [wrong])
	_check(Ranks.grade(Ranks.of(645000)) == "10. Dan" and Ranks.of(99999999) == Ranks.of(645000), "the 10th Dan has no upper end")
	_check(Ranks.color(0).a == 0.0 and Ranks.color(1).a == 1.0, "a white belt stays as it is drawn")


func _masks() -> void:
	var size := {"blender": me._frames_blender, "drawn": me._frames_drawn}
	for look: String in size:
		var frames: SpriteFrames = size[look]
		var page: Texture2D = load(BeltLook.PAGE_PATH % look)
		var count := 0
		var missing := []
		var outside := []
		for anim: String in frames.get_animation_names():
			if not me.anims.has(anim) or anim.begins_with("ref_"):
				continue
			if look == "drawn" and not me.has_drawn(anim):
				continue
			BeltLook.box(anim, 0, look == "drawn")
			var rows: Array = BeltLook._boxes[look].get(anim, [])
			if rows.size() != int(me.anims[anim]["frames"]):
				missing.append(anim)
			for b: Array in rows:
				count += 1
				if not b.is_empty() and (b[0] + b[2] > page.get_width() or b[1] + b[3] > page.get_height()):
					outside.append(anim)
		_check(missing.is_empty() and outside.is_empty() and count > 300, "%s: a belt mask for each of %d frames %s %s" % [look, count, missing, outside])


func _free() -> void:
	main.set_play("free")
	await _step(5)
	_check(grading.rank == 0 and me.belt.a == 0.0 and me.sprite.material == null, "starts with the white belt, without a shader")
	main.fight.points[0] = 20999
	await _step(60)
	_check(grading.rank == 0 and heard.is_empty(), "20999 points: still white")
	main.fight.points[0] = 21000
	await _step(int(Grading.WAIT * 60.0) - 4)
	_check(grading.rank == 0, "21000 points: the belt waits until the hit has faded")
	await _step(8)
	_check(grading.rank == 1 and me.belt.is_equal_approx(Ranks.color(1)) and not grading.news.is_empty(), "... then it is yellow, with a message")
	_check(heard == ["rise"] and rises == [1], "... and with one sound %s" % [heard])
	await _step(int(Grading.SHOW * 60.0) + 5)
	_check(grading.news.is_empty() and heard.size() == 1, "the message goes away by itself")
	main.fight.points[0] = 241000
	await _step(45)
	_check(Ranks.grade(grading.rank) == "1. Dan" and heard == ["rise", "master"] and rises.size() == 2, "a big jump counts as one rise; the black belt has its own sound")
	main.fight.restart()
	await _step(2)
	_check(grading.rank == 0 and me.sprite.material == null and grading.news.is_empty() and heard.size() == 2, "a new fight: white again, without a word")


func _levels() -> void:
	heard.clear()
	main.set_play("levels", 0)
	var camp: Campaign = main.campaign
	camp.begin(3, 44900)
	await _step(45)
	_check(grading.rank == 1, "the score of the levels already won counts")
	main.fight.points[0] = 200
	await _step(45)
	_check(grading.rank == 2, "... together with the points of this level")
	camp.retry()
	await _step(3)
	_check(grading.rank == 1 and main.score() == 44900, "the same level again: back to the belt it began with")
	main.fight.points[0] = 200
	await _step(45)
	camp._on_finished(false)
	await _step(3)
	_check(grading.rank == 2, "after a defeat he still wears it")
	camp._show_scores()
	await _step(3)
	_check(camp.final_score == 45100 and grading.rank == 2, "... and on the high score page")
	camp.begin(0)
	await _step(3)
	_check(grading.rank == 0 and camp.score() == 0, "a new game starts with the white belt")
	main.set_play("solo")
	await _step(3)
	_check(grading.rank == 0 and main.score() == 0, "no belt to win in training")


## The dye has to follow the animation, and it must leave the opponents alone.
func _looks() -> void:
	main.set_play("free")
	main.fight.points[0] = 91000
	await _step(45)
	for drawn: bool in [true, false]:
		main._set_look(drawn)
		await _step(2)
		var wrong := 0
		for anim: String in ["front_kick", "somersault_forward", "leg_sweep"]:
			me.play_move(anim)
			while me.busy:
				await process_frame
				var m := me.sprite.material as ShaderMaterial
				var b := BeltLook.box(String(me.sprite.animation), me.sprite.frame, me.showing_drawn())
				if b.is_empty():
					wrong += int(m.get_shader_parameter("belt_amount") != 0.0)
				else:
					wrong += int(m.get_shader_parameter("belt_box") != Vector4(b[4], b[5], b[2], b[3]))
		_check(wrong == 0, "%s: every frame gets its own mask" % ["drawn" if drawn else "Blender"])
	_check(main.fight.opponent.belt.a == 0.0, "the opponent keeps his belt")
