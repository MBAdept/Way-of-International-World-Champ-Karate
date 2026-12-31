extends SceneTree
## Reproducible test: the opponent does a forward somersault at the very moment
## the fight begins, the player answers with a jump kick. The start of the kick
## is varied picture by picture (1/60 s) to find the window in which it hits.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/somersault_vs_jump_kick.gd
##       [-- --motion=wucht --start=480,1440 --out=docs/salto_sprungtritt.json --quiet]
## Without options every motion variant is tried from both starting distances.

const LAST_DELAY := 75
const PATIENCE := 150

var fight: Fight
var me: Karateka
var foe: Karateka
var hit: Dictionary = {}
var tick := 0


func _initialize() -> void:
	var opts := {}
	for arg in OS.get_cmdline_user_args():
		var kv := arg.trim_prefix("--").split("=")
		opts[kv[0]] = kv[1] if kv.size() > 1 else ""
	var main: Node = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	fight = main.fight
	main.set_play("free")
	main.set_process(false)
	main.stage.music.toggle()
	me = fight.player
	foe = fight.opponent
	fight.scored.connect(_on_scored)

	var motions: Array = [opts["motion"]] if opts.has("motion") else Motion.names()
	var starts: Array = [Fight.START_X_NEAR, Fight.START_X]
	if opts.has("start"):
		starts = [Array(opts["start"].split(",")).map(func(v: String) -> float: return float(v))]
	var report := []
	for motion: String in motions:
		fight.set_motion(motion)
		for start: Array in starts:
			var row := await _sweep(start)
			row.merge({"motion": motion, "start": start})
			report.append(row)
			_print(row, opts.has("quiet"))
	if opts.has("out"):
		var f := FileAccess.open(opts["out"], FileAccess.WRITE)
		f.store_string(JSON.stringify(report, "\t") + "\n")
	main.queue_free()
	await process_frame
	quit()


func _on_scored(who: int, points: int, full: bool, _technique: Dictionary, at: Vector2) -> void:
	if who == 0 and hit.is_empty():
		hit = {"tick": tick, "full": full, "points": points, "at": [roundi(at.x), roundi(at.y)]}


## Where the opponent is when he is hit.
func _phase() -> String:
	if foe.current != &"somersault_forward":
		return "stand"
	if foe.height() > 3.0:
		return "air"
	var a := foe.info(foe.current)
	return "takeoff" if foe.sprite.frame * 2 < int(a["frames"]) else "landing"


func _sweep(start: Array) -> Dictionary:
	var out := {"delays": []}
	for delay in LAST_DELAY + 1:
		fight.reset_points()
		fight.place(start)
		fight.go()
		for b in fight.brains:
			b._next = 1e9
			b.caution = 0.0
		hit = {}
		tick = 0
		foe.play_move(&"somersault_forward")
		var phase := ""
		var height := 0.0
		var done := false
		while tick < PATIENCE and hit.is_empty() and not done:
			if tick == delay:
				me.play_move(&"jump_kick")
			phase = _phase()
			height = foe.height()
			await process_frame
			tick += 1
			done = tick > delay and not me.busy
		var row := {"delay": delay, "result": "miss"}
		if not hit.is_empty():
			row = {"delay": delay, "result": "full" if hit["full"] else "half", "tick": hit["tick"],
					"phase": phase, "height": roundi(height), "at": hit["at"]}
		out["delays"].append(row)
	for kind: String in ["air", "busy", "any"]:
		out[kind] = _windows(out["delays"], kind)
	return out


## Runs of neighbouring delays with a full hit: [first, last]. air = he is hit
## in flight, busy = before he can act again, any = also standing.
func _windows(rows: Array, kind: String) -> Array:
	var runs := []
	for r: Dictionary in rows:
		var ok: bool = r["result"] == "full" and (kind == "any" or r["phase"] == "air" or (kind == "busy" and r["phase"] != "stand"))
		if not ok:
			continue
		if not runs.is_empty() and runs[-1][1] == r["delay"] - 1:
			runs[-1][1] = r["delay"]
		else:
			runs.append([r["delay"], r["delay"]])
	return runs


static func ms(ticks: int) -> int:
	return roundi(ticks * 1000.0 / 60.0)


func _print(row: Dictionary, quiet: bool) -> void:
	print("\n== %s, start %s ==" % [row["motion"], row["start"]])
	var line := ""
	for r: Dictionary in row["delays"]:
		var c := "."
		if r["result"] != "miss":
			c = {"air": "F", "landing": "L", "takeoff": "T", "stand": "S"}[r["phase"]]
			if r["result"] == "half":
				c = c.to_lower()
		line += c
	print("delay 0..%d (1/60 s): %s" % [LAST_DELAY, line])
	print("F/f full/half in the air, L/l landing, S/s standing again, . miss")
	for kind: String in ["air", "busy", "any"]:
		for w: Array in row[kind]:
			var n: int = w[1] - w[0] + 1
			print("full hit (%s): start of the kick %d-%d pictures = %d-%d ms after the gong, window %d pictures = %d ms" % [kind, w[0], w[1], ms(w[0]), ms(w[1]), n, ms(n)])
		if row[kind].is_empty():
			print("full hit (%s): not possible" % kind)
	if not quiet:
		for r: Dictionary in row["delays"]:
			if r["result"] != "miss" and r["phase"] != "stand":
				print("  %2d  %s  at tick %d  %s  height %d  at %s" % [r["delay"], r["result"], r["tick"], r["phase"], r["height"], r["at"]])
