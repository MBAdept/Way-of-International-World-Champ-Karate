class_name HitTest
## Does a striking limb hit the other fighter, where, and how well?
##
## Works on poses as Karateka.pose() returns them (body point -> position), so
## the same test serves the running fight and the reach table of the computer
## opponent.
##
## Only the fist or the foot itself counts, and it has to touch the body: a
## *full* hit lands cleanly, a *half* hit just catches the near edge. Whoever
## stands too far away, or so close that fist or foot go past the target, does
## not score, even if arm or shin touch it. Only a sweep takes the legs away
## with the shin as well.

enum { MISS, HALF, FULL }

## Radii in px (200 px = 1 m): up to here fist or foot visibly touch the body.
const RADIUS := {"head": 34.0, "body": 36.0, "legs": 22.0}
## up to this share of the radius the hit is clean (full), beyond it a half one
const CLEAN := 0.8
## A half hit catches the near edge. Fist or foot further past the middle than
## this share have gone through him: no hit.
const THROUGH := 0.35
## a headbutt lands with the whole skull, not with a point
const SKULL := 20.0

## reach table: distances from 0 in steps of STEP px
const STEP := 20
const STEPS := 28


## attacker, defender: poses; strike: names of the striking points.
## sweep: only the legs count, any contact with the sweeping lower leg is a
## full hit. clean: share of the radius that is a full hit, for techniques that
## have to land more exactly than others (data/moves.json).
## Returns {} or {zone, quality, at, rank (higher = better hit)}.
static func check(attacker: Dictionary, strike: Array, defender: Dictionary, sweep := false, clean := CLEAN) -> Dictionary:
	var best := {}
	var best_rank := -INF
	var zones := shapes(defender)
	for p: String in strike:
		var tip: Vector2 = attacker[p]
		var extra := SKULL if p == "head" else 0.0
		var ahead := signf(tip.x - attacker["hips"].x)
		for zone: String in zones:
			if sweep and zone != "legs":
				continue
			var r: float = RADIUS[zone]
			for seg: Array in zones[zone]:
				var at := tip
				var middle := Geometry2D.get_closest_point_to_segment(tip, seg[0], seg[1])
				var d := tip.distance_to(middle)
				if sweep:
					var near := Geometry2D.get_closest_points_between_segments(attacker["knee_" + p.right(1)], tip, seg[0], seg[1])
					at = near[0]
					d = near[0].distance_to(near[1])
				var miss := maxf(d - extra, 0.0) / r
				if miss > 1.0:
					continue
				var quality := FULL if sweep or miss <= clean else HALF
				if quality == HALF and (tip.x - middle.x) * ahead > THROUGH * r:
					continue
				var rank := quality * 10.0 - miss
				if rank > best_rank:
					best_rank = rank
					# neck and collar: he reacts as if hit on the head
					var high: bool = zone == "body" and at.y < defender["chest"].y
					best = {"zone": "head" if high else zone, "quality": quality, "at": at, "rank": rank}
	return best


## Head, trunk and legs as line segments (each with its RADIUS around it).
static func shapes(d: Dictionary) -> Dictionary:
	var legs := []
	for s: String in ["L", "R"]:
		var knee: Vector2 = d["knee_" + s]
		legs.append([(d["hips"] + knee) * 0.5, knee])
		legs.append([knee, d["heel_" + s]])
	var feet: Vector2 = d["heel_L"] - d["heel_R"]
	if absf(feet.y) < 30.0:      # standing: a kick does not slip through between the legs
		legs.append([d["hips"], d["heel_R"] + feet * 0.5])
	return {"head": [[d["head"], d["head"]]], "body": [[d["chest"], d["hips"]]], "legs": legs}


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
			for frame in range(int(st["from"]), Karateka.strike_end(info) + 1):
				# in a jump the foot flies on while the picture stays
				for part: float in ([0.0, 0.34, 0.67] if info.has("flight") else [0.0]):
					var me := f.pose_of(anim, frame, Vector2.ZERO, 1, part)
					for i in STEPS:
						if row[i] < FULL:
							var hit := check(me, st["points"], targets[side][i], techniques[anim].get("sweep", false), techniques[anim].get("clean", CLEAN))
							row[i] = maxi(row[i], hit.get("quality", MISS))
			entry[side] = row
		table[anim] = entry
	return table
