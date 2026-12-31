extends SceneTree
## Former and new movement one above the other, the same pictures at the same
## start, first in real time, then in slow motion. For watching, not a test.
##
## Run:  godot --path . --write-movie out.avi --fixed-fps 60 -s tools/tests/motion_compare.gd
##       [-- --slow=0.3 --moves=jump_kick,front_kick]

const ROWS := [["bisher", 500.0], ["wucht", 1010.0]]
var moves: Array = ["jump", "jump_kick", "somersault_forward", "split_kick", "front_kick", "spin_side_kick", "punch_head", "leg_sweep", "fall_back", "fall_front"]
var slow := 0.3


func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--moves="):
			moves = Array(arg.get_slice("=", 1).split(","))
		elif arg.begins_with("--slow="):
			slow = float(arg.get_slice("=", 1))
	var bg := ColorRect.new()
	bg.color = Color(0.40, 0.45, 0.51)
	bg.size = Vector2(1920, 1080)
	root.add_child(bg)
	var names: Dictionary = {}
	var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/moves.json"))
	for id: String in book["sets"]:
		for key: String in book["sets"][id]["moves"]:
			names[book["sets"][id]["moves"][key]["anim"]] = book["sets"][id]["moves"][key]["name"]
	for r: Dictionary in book["reactions"]:
		names[r["anim"]] = r["name"]
	var fighters: Array[Karateka] = []
	var labels: Array[Label] = []
	for row: Array in ROWS:
		var line := ColorRect.new()
		line.color = Color(0.27, 0.31, 0.36)
		line.position = Vector2(0, row[1])
		line.size = Vector2(1920, 6)
		root.add_child(line)
		var f: Karateka = load("res://scenes/karateka.tscn").instantiate()
		f.motion = row[0]
		f.drawn = true
		f.min_x = -500.0
		f.max_x = 2400.0
		f.position.y = row[1]
		root.add_child(f)
		fighters.append(f)
		var l := Label.new()
		l.position = Vector2(40, row[1] - 480.0)
		l.add_theme_font_size_override("font_size", 38)
		l.add_theme_constant_override("outline_size", 8)
		l.add_theme_color_override("font_outline_color", Color(0.05, 0.06, 0.1))
		root.add_child(l)
		labels.append(l)
	await process_frame
	for anim: String in moves:
		var falls: bool = anim.begins_with("fall") or anim.begins_with("hit")
		for speed: float in [1.0, slow]:
			for i in 2:
				var f := fighters[i]
				f.time_scale = speed
				f.reset_to(1150.0 if falls else 700.0, 1)
				var a := f.info(StringName(anim))
				var ticks := roundi(float(a["duration"]) * 60.0) if a.has("ticks") else int(a["frames"]) * 3
				labels[i].text = "%s: %s · %d ms%s" % ["Bisher" if i == 0 else "Neu", names.get(anim, anim), roundi(ticks * 1000.0 / 60.0), "" if speed == 1.0 else " · Zeitlupe"]
			for n in 25:
				await process_frame
			for f in fighters:
				if falls:
					f.take_hit(StringName(anim))
				else:
					f.play_move(StringName(anim))
			while not fighters.all(func(f: Karateka) -> bool: return f.settled()):
				await process_frame
			for n in 20:
				await process_frame
	quit()
