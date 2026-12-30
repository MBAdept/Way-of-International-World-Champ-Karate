class_name HitTest
## Does a striking limb hit the other fighter, where, and how well?
##
## Works on poses as Karateka.pose() returns them (body point -> position), so
## the same test serves the running fight and the reach table of the computer
## opponent.
##
## Quality: a *full* hit lands with the fist or the sole itself. It is a *half*
## hit if the limb only grazes the target, or if the attacker stands too close
## and the target meets the arm or shin instead.

enum { MISS, HALF, FULL }

## radii in px (200 px = 1 m), a little larger than the body to be forgiving
const RADIUS := {"head": 34.0, "body": 36.0, "legs": 22.0}
## how far beside the target a fist or foot still grazes it
const GRAZE := 16.0
## a headbutt lands with the whole skull, not with a point
const SKULL := 20.0

## reach table: distances from 0 in steps of STEP px
const STEP := 20
const STEPS := 22


## attacker, defender: poses; strike: names of the striking points.
## sweep: only the legs count, a graze does nothing, contact is a full hit.
## Returns {} or {zone, quality, at}.
static func check(attacker: Dictionary, strike: Array, defender: Dictionary, sweep := false) -> Dictionary:
	var best := {}
	var best_rank := -INF
	var zones := shapes(defender)
	for p: String in strike:
		var tip: Vector2 = attacker[p]
		var extra := SKULL if p == "head" else 0.0
		var root := _limb_root(attacker, p)
		for zone: String in zones:
			if sweep and zone != "legs":
				continue
			var r: float = RADIUS[zone]
			for seg: Array in zones[zone]:
				var d := tip.distance_to(Geometry2D.get_closest_point_to_segment(tip, seg[0], seg[1]))
				var quality := MISS
				var at := tip
				var miss := d / r
				if d <= r + extra:
					quality = FULL
				elif d <= r + extra + GRAZE and not sweep:
					quality = HALF
				else:
					var near := Geometry2D.get_closest_points_between_segments(root, tip, seg[0], seg[1])
					miss = near[0].distance_to(near[1]) / r
					if root != tip and miss <= 1.0:
						quality = HALF
						at = near[0]
				if quality == MISS:
					continue
				if sweep:
					quality = FULL
				var rank := quality * 10.0 - miss
				if rank > best_rank:
					best_rank = rank
					best = {"zone": zone, "quality": quality, "at": at}
	return best


## Head, trunk and both legs as line segments (each with its RADIUS around it).
static func shapes(d: Dictionary) -> Dictionary:
	var legs := []
	for s: String in ["L", "R"]:
		var knee: Vector2 = d["knee_" + s]
		legs.append([(d["hips"] + knee) * 0.5, knee])
		legs.append([knee, d["heel_" + s]])
	return {"head": [[d["head"], d["head"]]], "body": [[d["chest"], d["hips"]]], "legs": legs}


## Inner end of the limb that carries a striking point.
static func _limb_root(a: Dictionary, p: String) -> Vector2:
	if p.begins_with("fist"):
		return a["chest"]
	if p.begins_with("ball") or p.begins_with("heel"):
		return a["knee_" + p.right(1)]
	return a[p]


## From which distances does each technique hit a standing fighter who faces
## the attacker?  anim -> {"front": [quality per STEP], "back": [...]}
static func reach_table(f: Karateka, techniques: Dictionary) -> Dictionary:
	var table := {}
	var targets := {}
	for side: String in ["front", "back"]:
		var dir := 1 if side == "front" else -1
		var row := []
		for i in STEPS:
			row.append(f.pose_of(&"idle", 0, Vector2(dir * i * STEP, 0), -dir))
		targets[side] = row
	for anim: String in techniques:
		var info := f.info(anim)
		if not info.has("strike"):
			continue
		var st: Dictionary = info["strike"]
		var entry := {}
		for side: String in targets:
			var row := PackedInt32Array()
			row.resize(STEPS)
			for frame in range(int(st["from"]), int(st["to"]) + 1):
				var me := f.pose_of(anim, frame, Vector2.ZERO, 1)
				for i in STEPS:
					if row[i] < FULL:
						var hit := check(me, st["points"], targets[side][i], techniques[anim].get("sweep", false))
						row[i] = maxi(row[i], hit.get("quality", MISS))
			entry[side] = row
		table[anim] = entry
	return table
