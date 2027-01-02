extends SceneTree
## Test of the referee's misfortunes: only after the last fight at a place, about one
## time in eight, never at a draw; every place but those in WITHOUT has one and its files are complete; he
## raises the arm on the winner's side; winner and points are the same as without;
## fire skips to the verdict; what he says; the feathers stay on until the bow; the man
## in Toronto walks from one edge of the screen to the other; the three cooks and the
## woman in Vienna come one after the other, and the referee leaves with her; in Negril
## first the man beside the referee speaks, then the referee; on the Sumapaz the animals
## come in from both edges of the screen and sit down on both sides of him.
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/pranks.gd

const LASTS := {"dojo": 4, "sevilla": 6, "krakau": 8, "machu_picchu": 10, "madagaskar": 12, "memphis": 15,
	"bukhansan": 18, "sydney": 21, "sakkara": 24, "bergen": 27, "rio": 30, "istanbul": 33, "toronto": 36, "namibia": 39, "wien": 42, "kolkata": 45, "negril": 48, "sumapaz": 51}
## last levels of the places where nothing happens to him (none at present)
const WITHOUT := {}

var fails := 0
var main: Node
var fight: Fight
var camp: Campaign
var said: Array[String] = []


func check(c: bool, m: String) -> void:
	if not c:
		print("FAIL " + m)
		fails += 1


func prank() -> Prank:
	return camp.referee.prank


func phase() -> String:
	var m := camp.mode
	return (Duel.Phase.keys() if m is Duel else Melee.Phase.keys())[m.phase]


func fire() -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = KEY_SPACE; ev.keycode = KEY_SPACE; ev.pressed = down
		Input.parse_input_event(ev)
		for i in 2: await process_frame


func until(want: Callable, what: String, limit := 1500) -> void:
	var i := 0
	while not want.call() and i < limit:
		await process_frame
		i += 1
	check(i < limit, "never: " + what)


## Play level n up to the verdict, with `who` ahead (-1 = nobody). Returns the phases
## from the end of the fight up to the result.
func play(n: int, who: int) -> Array[String]:
	main.journey.close()
	camp.begin(n - 1, 5000)
	await until(func() -> bool: return fight.live, "fight of level %d" % n)
	for b in fight._all_brains:
		b._next = 9999.0; b.caution = 0.0; b._dir = 0
	var tally: Array[float] = camp.mode.tally
	for i in tally.size():
		tally[i] = 1.5 if i == who or who < 0 else 0.5
	camp.mode.time_left = 0.02
	var seen: Array[String] = []
	await until(func() -> bool:
		if seen.is_empty() or seen[-1] != phase():
			seen.append(phase())
		return phase() == "RESULT" or phase() == "PRANK", "verdict of level %d" % n)
	return seen


func talk(chance: float, own: float) -> void:
	prank().rules["talk"]["chance"] = chance
	prank().rules["talk"]["own"] = own


func files() -> void:
	var p := prank()
	for place: String in LASTS:
		check(p.has(place), "nothing happens in " + place)
		var e: Dictionary = p.rules["places"][place]
		var clip: Dictionary = p._clips[e["clip"]]
		check(ResourceLoader.exists(Prank.DIR + e["clip"] + ".ogg"), "no sound: " + place)
		var page: Texture2D = load(Prank.DIR + e["clip"] + ".webp")
		var size := Rect2(Vector2.ZERO, page.get_size())
		check(size.size.x <= 4096 and size.size.y <= 8192, "picture too big: " + place)
		var inside := true
		for f: Array in clip["frames"]:
			inside = inside and size.encloses(Rect2(f[0], f[1], f[2], f[3]))
		check(inside, "frame outside of the picture: " + place)
		var play_list: Array = clip["play"]
		var ok := true
		for i: float in play_list:
			ok = ok and i >= 0 and i < clip["frames"].size()
		check(ok, "picture that does not exist: " + place)
		var long := play_list.size() / float(clip["fps"])
		check(long >= 3.0 and long <= (14.0 if clip.has("run") else 10.0 if clip.has("says") else 16.0 if clip.has("crowd") else 8.0), "%s takes %.1f s" % [place, long])
		check(int(clip["calm"]) > play_list.size() / 2 and int(clip["calm"]) < play_list.size(), "calm: " + place)
		check(e.has("keeps") == clip.has("still"), "keeps something, but what: " + place)
		check(not e.get("lines", []).is_empty(), "nothing to say: " + place)
		# he stands where he always stands: feet on the line, as tall as his own figure
		var first: Array = clip["frames"][int(play_list[0])]
		check(absf(first[5] + first[3]) < 8.0 and absf(first[3] - 364.0) < 14.0 and absf(first[4] + first[2] * 0.5) < 12.0,
				"first picture of %s: %s" % [place, first])
	check(p.rules["places"].size() == LASTS.size(), "a place too many")


func chance() -> void:
	var p := prank()
	var n := 0
	Prank.when = Prank.BY_CHANCE
	p.rng.seed = 4
	for i in 20000:
		if p.due("rio", true): n += 1
	check(n > 2000 and n < 3000, "happens in %.1f %% of the last fights" % (n / 200.0))
	for i in 500:
		if p.due("rio", false): n = -1
	check(n >= 0, "happens before the last fight at a place")
	check(not p.due("nowhere", true), "happens nowhere")
	Prank.when = Prank.ALWAYS
	check(p.due("rio", false), "ALWAYS")
	Prank.when = Prank.NEVER
	check(not p.due("rio", true), "NEVER")
	# which level is the last one at its place
	var lasts := LASTS.values() + WITHOUT.values()
	for i in camp.levels.size():
		main.journey.close()
		camp.begin(i, 0)
		check(camp.mode.last_here == (i + 1 in lasts) and (LASTS.has(camp.mode.place) or WITHOUT.has(camp.mode.place)), "last level at a place: %d" % (i + 1))


func side(n: int, who: int) -> void:
	Prank.when = Prank.NEVER
	talk(0.0, 0.0)
	var plain := await play(n, who)
	await until(func() -> bool: return phase() == "RESULT", "result")
	var banner := camp.mode.banner.duplicate()
	var points := fight.points.duplicate()
	check("PRANK" not in plain, "prank although NEVER")
	check(camp.referee.visual.visible and prank().place == "", "his own figure")

	Prank.when = Prank.ALWAYS
	var seen := await play(n, who)
	var place := camp.mode.place
	check(seen[-1] == "PRANK" and "RESULT" not in seen, "%s: %s" % [place, seen])
	check(not camp.mode.banner.has("title") or camp.mode.banner["who"] == -1 or camp.mode.banner.is_empty(), place + ": the winner is known too early")
	await until(func() -> bool: return prank().place != "", "begin")
	var p := prank()
	check(p.place == place and p.step() == 0 and not camp.referee.visual.visible and camp.referee.visible, place + ": begin")
	check(absf(camp.referee.position.x - 960.0) < 1.0, place + ": in the middle")
	await until(func() -> bool: return p.step() > 8, "a little later")
	check(main.stage.music.volume_db < Music.VOLUME - 8.0, place + ": the music steps back")
	var clear := true
	for f in fight.fighters:
		clear = clear and absf(f.ground_x() - 960.0) > 450.0 and f.current == &"stand"
	check(clear, place + ": fighters in the way")
	check(place != "memphis" or p.facing == 1, "the sign is mirrored")
	await until(func() -> bool: return p.step() >= int(p.steps() / 2.0), "middle")
	check(phase() == "PRANK" and not p.done, place + ": middle")
	await until(func() -> bool: return phase() == "RESULT", "result after the prank")
	check(p.done and p.step() == p.steps() - 1 and p.place == place and not camp.referee.visual.visible, place + ": arm up at the verdict")
	var arm := p.facing * int(p._clip["arm"])
	check(arm == (-1 if who == 0 else 1) or place in ["memphis", "wien"], "%s: wrong arm for %d" % [place, who])
	check(camp.mode.banner == banner, "%s: %s instead of %s" % [place, camp.mode.banner, banner])
	check(fight.points == points, place + ": points")
	await until(func() -> bool: return phase() == "LEAVE", "the winner bows", 2500)
	await until(func() -> bool: return not camp.referee.visible, "referee gone")
	check(absf(main.stage.music.volume_db - Music.VOLUME) < 0.1, place + ": the music is back")
	check(p.place == "" and camp.referee.visual.visible, place + ": his own figure again")


## Where he is left in peace the verdict comes as always.
func peace() -> void:
	Prank.when = Prank.ALWAYS
	for place: String in WITHOUT:
		check(not prank().has(place), "something happens in " + place)
		var seen := await play(WITHOUT[place], 0)
		await until(func() -> bool: return phase() == "RESULT", "result")
		check(camp.mode.place == place and "PRANK" not in seen and camp.referee.visual.visible, "%s: %s" % [place, seen])


func draw() -> void:
	Prank.when = Prank.ALWAYS
	for n in [6, 21]:
		var seen := await play(n, -1)
		await until(func() -> bool: return phase() == "RESULT", "result")
		check("PRANK" not in seen, "prank at a draw in level %d" % n)


func words() -> void:
	Prank.when = Prank.ALWAYS
	talk(1.0, 0.0)
	said.clear()
	await play(33, 0)
	var p := prank()
	await until(func() -> bool: return p.saying != "", "he speaks")
	var at := p.step()
	check(at == int(p._clip["calm"]), "speaks at step %d" % at)
	var t := 0.0
	var gap := 0.0
	while p.step() == at and not p.done and t < 20.0:
		await process_frame
		t += 1.0 / 60.0
		if p.saying == "" and said.size() == 1: gap += 1.0 / 60.0
	check(said == ["Geduld ist eine Tugend.", "Oder so."], "said: %s" % [said])
	check(absf(gap - 2.0) < 0.1, "pause of %.2f s" % gap)
	await until(func() -> bool: return phase() == "RESULT", "result after the talk")
	talk(1.0, 1.0)
	said.clear()
	await play(6, 0)
	await until(func() -> bool: return phase() == "RESULT", "result after the talk")
	check(said == ["Das war kein Drehtritt."], "said: %s" % [said])
	# not every time, and not always the same
	prank().rules = JSON.parse_string(FileAccess.get_file_as_string(Prank.RULES))
	var count := [0, 0, 0]
	for i in 3000:
		var lines := prank().pick_lines("rio")
		count[0 if lines.is_empty() else 1 if lines[0] == "Kein Kommentar." else 2] += 1
	check(count[0] > 1600 and count[1] > 450 and count[2] > 450, "silent, own, patience: %s" % [count])


func skip() -> void:
	Prank.when = Prank.ALWAYS
	talk(1.0, 0.0)
	for stop in ["clip", "talk"]:
		await play(24, 0)
		var p := prank()
		await until(func() -> bool: return p.place != "" and phase() == "PRANK", "begin")
		await until(func() -> bool: return p.step() > 20 if stop == "clip" else p.saying != "", stop)
		await fire()
		check(phase() == "RESULT" and p.step() == p.steps() - 1 and p.saying == "", "fire during the %s: %s" % [stop, phase()])


func feathers() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	await play(30, 0)
	var ref := camp.referee
	await until(func() -> bool: return phase() == "RESULT", "result")
	check(ref.keeps == "rio", "he keeps the feathers")
	await until(func() -> bool: return camp.state == Campaign.State.TRAVEL or camp.index == 30, "next level", 4000)
	main.journey.close()
	if camp.state == Campaign.State.TRAVEL: camp.arrive()
	await until(func() -> bool: return phase() == "INTRO", "next fight")
	await process_frame
	check(ref.visible and prank().place == "rio" and prank()._still >= 0 and not ref.visual.visible, "feathers in the next fight")
	await until(func() -> bool: return phase() == "READY", "bow")
	await until(func() -> bool: return not ref.visible, "gone")
	check(ref.keeps == "" and prank().place == "", "feathers gone after the bow")


## He comes in on the left and leaves on the right, whoever has won; the referee always
## has something to say about it, looks after him meanwhile and then raises the right arm.
func walker() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	for who in [0, 1, 2]:
		said.clear()
		await play(36, who)
		var p := prank()
		await until(func() -> bool: return p.place == "toronto" and p._t > 0.0, "begin")
		var half := 960.0 / camp.referee.scale.x
		check(p.guest_x() < -half and p._walks(), "begins at %.0f" % p.guest_x())
		var x := p.guest_x()
		var jump := 0.0
		var mirrored := false
		var spoke := INF
		while p._walks() and phase() == "PRANK":
			jump = maxf(jump, absf(p.guest_x() - x))
			x = p.guest_x()
			mirrored = mirrored or p.facing != 1
			if p.saying != "": spoke = minf(spoke, x)
			await process_frame
		check(x > half and jump < 30.0, "ends at %.0f, steps of %.0f" % [x, jump])
		check(spoke > 300.0 and spoke < half, "speaks when he is at %.0f" % spoke)
		check(not mirrored, "looks the wrong way")
		check(said == ["A wop baba loo bop\na wop bam boom!"], "said: %s" % [said])
		await until(func() -> bool: return phase() == "RESULT", "result after the walk")
		check(p.facing == (-1 if who == 0 else 1), "arm for %d: %d" % [who, p.facing])


## Each of them comes in on the left and leaves on the right, in this order, and says what
## he has to say on his own way to the referee, before the next one begins; the referee
## has gone after the woman at the end, whoever has won, and is back for the next fight.
func parade() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	for who in [0, 2]:
		said.clear()
		await play(42, who)
		var p := prank()
		await until(func() -> bool: return p.place == "wien" and p._t > 0.0, "begin")
		var half := 960.0 / camp.referee.scale.x
		var n := p._guests().size()
		check(n == 4, "%d guests" % n)
		for f in fight.fighters:
			check(f.ground_x() < 200.0 or f.ground_x() > 1650.0, "a fighter in the way: %.0f" % f.ground_x())
		var passed: Array[float] = []
		var from: Array[float] = []
		var to: Array[float] = []
		var talks: Array[Vector2] = []
		for g in n:
			passed.append(INF); from.append(INF); to.append(-INF); talks.append(Vector2(INF, -INF))
		var away := INF
		while phase() == "PRANK":
			for g in n:
				var x := p.guest_x(g)
				if p._walks_now(p._guests()[g]):
					from[g] = minf(from[g], x)
					to[g] = maxf(to[g], x)
					if x >= 0.0: passed[g] = minf(passed[g], p._t)
				if p._balloons[g].text != "":
					check(p._walks_now(p._guests()[g]) and absf(p._balloons[g].position.x - x) < 1.0, "the balloon of guest %d is not with him" % g)
					talks[g] = Vector2(minf(talks[g].x, x), maxf(talks[g].y, x))
			if p._shift() > half: away = minf(away, p._t)
			await process_frame
		for g in n:
			check(g == 0 or passed[g] > passed[g - 1] + 1.5, "guest %d comes too early: %s" % [g, passed])
			check(from[g] < -half or g == 0, "guest %d begins at %.0f" % [g, from[g]])
			check(to[g] > half, "guest %d ends at %.0f" % [g, to[g]])
			check(g == 3 or (talks[g].x > -half * 0.9 and talks[g].x < -250.0 and talks[g].y < 160.0), "guest %d speaks from %s" % [g, talks[g]])
		check(said == ["Derfs a Beuschl sein,\nder Herr?", "Schnitzi, der Herr,\nOriginal ohne Alles?", "Oder a Sacher-Tortn?", "Machts euch des\nselber aus!"], "said: %s" % [said])
		check(away > passed[3] + 1.0 and away < 15.0, "he is gone at %.1f s, she passed at %.1f s" % [away, passed[3]])
		check(p.facing == 1 and p.done, "he runs the wrong way")
		print("vienna: pass at %s, he is gone at %.1f s" % [passed, away])


## The man with the long hair says his line, then the referee answers, each with a balloon
## of his own on his own side, also where both are mirrored.
func dialogue() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	for who in [0, 2]:
		said.clear()
		await play(48, who)
		var p := prank()
		await until(func() -> bool: return p.place == "negril" and p._t > 0.0, "begin")
		var his := Vector2(INF, -INF)
		var referee := Vector2(INF, -INF)
		var faces := -1 if who == 0 else 1
		while phase() == "PRANK":
			var b: Balloon = p._balloons[0]
			if b.text != "":
				his = Vector2(minf(his.x, p._t), maxf(his.y, p._t))
				check(b.position == Vector2.ZERO and b._side == -faces and b._mouth.x * faces < -200.0, "his balloon: %s %d" % [b._mouth, b._side])
			if p.saying != "":
				referee = Vector2(minf(referee.x, p._t), maxf(referee.y, p._t))
				check(p._balloon._side == faces, "the balloon of the referee is on the wrong side")
			await process_frame
		check(p.facing == faces, "arm for %d: %d" % [who, p.facing])
		check(said == ["No White Hair\nNo Cry!", "But I did not Kill\nThe Claude KI!"], "said: %s" % [said])
		check(his.y - his.x > 1.8 and referee.x > his.y and referee.y - referee.x > 1.5, "the man %s, the referee %s" % [his, referee])
		print("negril: he speaks from %.1f to %.1f s, the referee from %.1f to %.1f s" % [his.x, his.y, referee.x, referee.y])


## The capybaras come in from both edges of the screen, sit down round the referee and stay;
## only then he speaks. Mirrored they do just the same.
func gathering() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	for who in [0, 2]:
		said.clear()
		await play(51, who)
		var p := prank()
		await until(func() -> bool: return p.place == "sumapaz" and p._t > 0.0, "begin")
		var faces := -1 if who == 0 else 1
		var crowd: Array = p._clip["crowd"]
		check(crowd.size() == 2, "%d groups" % crowd.size())
		var first: Array[float] = []
		var last: Array[Rect2] = []
		var old := []
		for g: Dictionary in crowd:
			check((g["play"] as Array).size() == (p._clip["play"] as Array).size(), "a group stops too early")
			first.append(0.0); last.append(Rect2()); old.append(-1)
		var changed := 0.0                         # when one of them moved for the last time
		var spoke := INF
		while phase() == "PRANK":
			check(p._still < 0, "pictures of them kept after the scene")
			for k in crowd.size():
				var n := int(crowd[k]["play"][p._step])
				if n == old[k]: continue
				check(n >= 0, "somebody vanishes")
				var f: Array = p._clip["frames"][n]
				var box := Rect2(float(f[4]), float(f[5]), float(f[2]) * float(f[6]), float(f[3]) * float(f[6]))
				var left := (box.position.x if p.facing == 1 else -box.end.x) * p.global_scale.x + p.global_position.x
				if old[k] < 0:                       # the edge turned to the middle of the screen
					var wide := box.size.x * p.global_scale.x
					first[k] = left + wide if left + wide * 0.5 < 960.0 else left
				old[k] = n; last[k] = Rect2(left, box.position.y, box.size.x * p.global_scale.x, box.size.y); changed = p._t
			if p.saying != "" and spoke == INF:
				spoke = p._t
				check(p._balloon._side == faces, "the balloon is on the wrong side")
			await process_frame
		check(p.facing == faces, "arm for %d: %d" % [who, p.facing])
		check(said == ["Ich weiß: Entspannung\nkann man trainieren."], "said: %s" % [said])
		first.sort()
		check(first[0] < 80.0 and first[1] > 1840.0, "they do not come in from the edges: %s" % [first])
		check(last[0].intersection(last[1]).size.x <= 0.0 and minf(last[0].end.x, last[1].end.x) < 960.0 and maxf(last[0].position.x, last[1].position.x) > 960.0, "not on both sides of him: %s" % [last])
		check(changed < 7.5 and spoke > changed + 3.0, "they sit at %.1f s, he speaks at %.1f s" % [changed, spoke])
		var away := INF                            # the fighters leave them room
		for c in fight.fighters:
			for r in last: away = minf(away, maxf(r.position.x - c.position.x, c.position.x - r.end.x))
		check(away > 40.0, "a fighter stands among them: %.0f px" % away)
		print("sumapaz: in at x %.0f and %.0f, all sit at %.1f s, he speaks at %.1f s, fighters %.0f px away" % [first[0], first[1], changed, spoke, away])


## The level begins again, or something else is played, in the middle of it.
func breaks() -> void:
	Prank.when = Prank.ALWAYS
	talk(0.0, 0.0)
	for how: Callable in [camp.retry, main.set_play.bind("free"), main.set_play.bind("levels", 1)]:
		if main.play != "levels": main.set_play("levels", 1)
		await play(8, 0)
		await until(func() -> bool: return prank().place != "" and prank().step() > 10, "middle")
		how.call()
		for i in 3: await process_frame
		main.journey.close()
		check(prank().place == "" and camp.referee.visual.visible and not prank()._sound.playing, "still there after %s" % how.get_method())
		check(main.play != "levels" or camp.state == Campaign.State.TRAVEL or phase() == "INTRO", "goes on: %s" % how.get_method())


func other_looks() -> void:
	Prank.when = Prank.ALWAYS
	main._set_look(false)
	var seen := await play(6, 0)
	await until(func() -> bool: return phase() == "RESULT", "result")
	check("PRANK" not in seen, "prank with the Blender figure")
	main._set_look(true)


func _initialize() -> void:
	Highscores.path = "user://test_pranks_scores.json"
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	fight = main.fight
	camp = main.campaign
	prank().said.connect(func(t: String) -> void: said.append(t))
	var parts := OS.get_cmdline_user_args()
	if parts.is_empty() or "rules" in parts:
		files()
		chance()
		await draw()
		await peace()
		await words()
		await skip()
		await feathers()
		await walker()
		await parade()
		await dialogue()
		await gathering()
		await breaks()
		if main.play != "levels": main.set_play("levels", 1)
		await other_looks()
	if parts.is_empty() or "places" in parts:
		var who := 0
		for place: String in LASTS:
			await side(LASTS[place], who)
			who = (who + 1) % 2
	print("PRANKS: %s" % ("all good" if fails == 0 else "%d failures" % fails))
	quit(1 if fails else 0)
