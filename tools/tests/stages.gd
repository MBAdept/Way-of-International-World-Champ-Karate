extends SceneTree
## Test of the places and their music: does every level have its place with all
## files, does the music play on inside a pair of levels, change with the next
## place, fade out where there is none, and does M keep it silent?
##
## Run:  godot --headless --path . --fixed-fps 60 -s tools/tests/stages.gd

var fails := 0
var main: Node


func check(c: bool, m: String) -> void:
	if not c:
		print("FAIL " + m)
		fails += 1


func wait(n: int) -> void:
	for i in n: await process_frame


## The world map before another place is not what this is about.
func past_the_map() -> void:
	if main.campaign.state == Campaign.State.TRAVEL:
		main.journey.close()
		main.campaign.arrive()


func tap(code: Key) -> void:
	for down in [true, false]:
		var ev := InputEventKey.new()
		ev.physical_keycode = code; ev.keycode = code; ev.pressed = down
		Input.parse_input_event(ev)
		await wait(2)
		past_the_map()


func _initialize() -> void:
	Prank.when = Prank.NEVER
	main = load("res://scenes/main.tscn").instantiate()
	root.add_child(main)
	await wait(2)
	var st: Stage = main.stage
	var mu: Music = st.music
	# every level names a known stage, every file of a stage exists
	for i in main.campaign.levels.size():
		check(st.has_stage(main.campaign.level(i)["stage"]), "level %d has no stage" % (i + 1))
	for id: String in st._data["stages"]:
		var e: Dictionary = st._data["stages"][id]
		check(ResourceLoader.exists(e["scene"]), id + " scene")
		if e.has("music"): check(ResourceLoader.exists(e["music"]), id + " music")
		if e["look"].has("picture"): check(ResourceLoader.exists(e["look"]["picture"]), id + " picture")
		if e["look"].has("aurora"): check(ResourceLoader.exists(e["look"]["aurora"]["sky"]), id + " free sky")
		if e["look"].has("surf"): check(ResourceLoader.exists(e["look"]["surf"]["map"]), id + " map of the surf")
	# every place can be shown, with all moving details
	for id: String in st._data["stages"]:
		st.show_stage(id)
		var scene: Node = st.get_child(st.get_child_count() - 1)
		check(scene.has_method("apply"), id + ": the script of the scene does not load")
		var look: Dictionary = st._data["stages"][id]["look"]
		for key: String in look:
			check(scene.get_script() != null and key in (scene.get_script() as GDScript).source_code, id + ": nobody knows \"%s\"" % key)
		await wait(3)
	st.show_stage("dojo_mittag")
	await wait(100)                             # the last music fades out
	for i in 4:
		check(String(main.campaign.level(i)["stage"]).begins_with("dojo"), "level %d not in the dojo" % (i + 1))
	for i in main.campaign.levels.size():
		var own: String = main.campaign.level(i).get("music", "")
		check(own == "" or ResourceLoader.exists(own), "level %d: its music is missing" % (i + 1))
	# levels 1 to 4: the levels bring their own music into the silent dojo
	main.set_play("levels", 0); past_the_map()
	await wait(5)
	check(st.current == "dojo_morgen" and mu.playing and mu.piece.ends_with("dojo_2.ogg"), "level 1: %s %s" % [st.current, mu.piece])
	check(mu.get_playback_position() < 1.0, "level 1 does not begin with the intro")
	var build := mu.stream as AudioStreamOggVorbis
	check(build.loop and build.loop_offset > 1.0 and build.loop_offset < build.get_length() - 10.0, "level 1: the intro would repeat")
	await create_timer(0.6, true, false, true).timeout
	var at := mu.get_playback_position()
	await tap(KEY_PAGEUP)
	check(st.current == "dojo_mittag" and mu.stream == build and mu.get_playback_position() >= at, "music restarted between 1 and 2")
	await tap(KEY_PAGEUP)
	check(st.current == "dojo_abend" and mu.playing and mu.piece.ends_with("dojo_1.ogg"), "level 3: %s %s" % [st.current, mu.piece])
	var second := mu.stream as AudioStreamOggVorbis
	check(second.loop and second.loop_offset > 1.0, "level 3: the intro would repeat")
	await tap(KEY_PAGEUP)
	check(st.current == "dojo_nacht" and mu.playing and mu.stream == second, "level 4: %s playing=%s" % [st.current, mu.playing])
	# the same place without the music of a level: silence
	check(mu.playing, "level 4 is silent")
	st.show_stage("dojo_morgen")
	await wait(100)
	check(st.current == "dojo_morgen" and not mu.playing, "silent dojo: %s playing=%s" % [st.current, mu.playing])
	main.set_play("levels", 3); past_the_map()
	await wait(5)
	await tap(KEY_PAGEUP)
	check(st.current == "sevilla_tag" and mu.playing, "level 5: %s playing=%s" % [st.current, mu.playing])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	var s := mu.stream
	await create_timer(0.6, true, false, true).timeout
	var pos := mu.get_playback_position()
	await tap(KEY_PAGEUP)
	check(st.current == "sevilla_abend" and mu.playing and mu.stream == s and mu.get_playback_position() >= pos, "music restarted between 5 and 6 (%.2f -> %.2f)" % [pos, mu.get_playback_position()])
	check(st.get_child_count() == 2 or st.get_child_count() == 3, "backdrops: %d" % st.get_child_count())
	await tap(KEY_M)
	check(mu.muted and mu.stream_paused, "M does not mute")
	await tap(KEY_PAGEDOWN)
	check(mu.muted and mu.stream_paused, "mute lost at level change")
	await tap(KEY_M)
	check(not mu.muted and not mu.stream_paused and mu.playing, "M does not switch on again")
	await tap(KEY_PAGEUP); await tap(KEY_PAGEUP)
	check(st.current == "sevilla_abend" and main.campaign.in_bonus and mu.stream == s, "bonus round after level 6, same place, same music")
	await tap(KEY_PAGEUP)
	check(st.current == "krakau_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 7: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop in level 7")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "krakau_abend" and mu.stream == s, "music changed between 7 and 8")
	await tap(KEY_PAGEUP)
	check(st.current == "machu_picchu_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 9: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop in level 9")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "machu_picchu_abend" and mu.stream == s and mu.playing, "music changed between 9 and 10")
	await tap(KEY_PAGEUP)
	check(st.current == "madagaskar_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 11: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop in level 11")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "madagaskar_nacht" and mu.stream == s and mu.playing, "music changed between 11 and 12")
	await tap(KEY_PAGEUP)
	check(st.current == "memphis_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 13: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	var grass := mu.stream as AudioStreamOggVorbis
	check(grass.loop and grass.loop_offset > 1.0, "level 13: the intro would repeat")
	await tap(KEY_PAGEUP)
	check(st.current == "memphis_abend" and mu.stream == grass and mu.playing, "music changed between 13 and 14")
	await tap(KEY_PAGEUP)
	check(st.current == "memphis_nacht" and mu.stream == grass and mu.playing, "music changed between 14 and 15")
	await tap(KEY_PAGEUP)
	check(st.current == "bukhansan_morgen" and mu.playing and mu.stream != grass and mu.volume_db == Music.VOLUME, "level 16: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	var song := mu.stream as AudioStreamOggVorbis
	check(song.loop and song.loop_offset > 1.0 and song.loop_offset < song.get_length() - 10.0, "level 16: the intro would repeat")
	await tap(KEY_PAGEUP)
	check(st.current == "bukhansan_abend" and mu.stream == song and mu.playing, "music changed between 16 and 17")
	await tap(KEY_PAGEUP)
	check(st.current == "bukhansan_nacht" and mu.stream == song and mu.playing, "music changed between 17 and 18")
	await tap(KEY_PAGEUP)
	check(st.current == "sydney_tag" and mu.playing and mu.stream != song and mu.volume_db == Music.VOLUME, "level 19: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop in level 19")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "sydney_abend" and mu.stream == s and mu.playing, "music changed between 19 and 20")
	await tap(KEY_PAGEUP)
	check(st.current == "sydney_nacht" and mu.stream == s and mu.playing, "music changed between 20 and 21")
	await wait(260)                             # a few rockets
	await tap(KEY_PAGEUP)
	check(st.current == "sakkara_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 22: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset > 1.0, "level 22: the intro would repeat")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "sakkara_abend" and mu.stream == s and mu.playing, "music changed between 22 and 23")
	await tap(KEY_PAGEUP)
	check(st.current == "sakkara_nacht" and mu.stream == s and mu.playing, "music changed between 23 and 24")
	await wait(20)
	await tap(KEY_PAGEUP)
	check(st.current == "bryggen_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 25: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset > 1.0, "level 25: the intro would repeat")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "bryggen_abend" and mu.stream == s and mu.playing, "music changed between 25 and 26")
	await wait(130)                             # rain on both layers
	await tap(KEY_PAGEUP)
	check(st.current == "bryggen_nacht" and mu.stream == s and mu.playing, "music changed between 26 and 27")
	var night := st.get_child(st.get_child_count() - 1)
	check(night.get_children().any(func(c: Node) -> bool: return c is ColorRect and c.material is ShaderMaterial), "level 27: no northern lights")
	await wait(420)                             # the first pair of eyes
	await tap(KEY_PAGEUP)
	check(st.current == "copacabana_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 28: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop, "no loop in level 28")
	s = mu.stream
	var beach := st.get_child(st.get_child_count() - 1)
	check(beach.get_children().filter(func(c: Node) -> bool: return c is ColorRect and c.material is ShaderMaterial).size() == 1, "level 28: no surf")
	await tap(KEY_PAGEUP)
	check(st.current == "copacabana_abend" and mu.stream == s and mu.playing, "music changed between 28 and 29")
	await tap(KEY_PAGEUP)
	check(st.current == "copacabana_nacht" and mu.stream == s and mu.playing, "music changed between 29 and 30")
	await wait(260)                             # a few rockets
	await tap(KEY_PAGEUP)
	check(st.current == "istanbul_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 31: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and absf((mu.stream as AudioStreamOggVorbis).loop_offset - 30.769) < 0.01, "no loop in level 31")
	s = mu.stream
	await wait(60)                              # petals and the fountain
	await tap(KEY_PAGEUP)
	check(st.current == "istanbul_abend" and mu.stream == s and mu.playing, "music changed between 31 and 32")
	await tap(KEY_PAGEUP)
	check(st.current == "istanbul_nacht" and mu.stream == s and mu.playing, "music changed between 32 and 33")
	await wait(130)                             # snow on both layers
	await tap(KEY_PAGEUP)
	check(st.current == "toronto_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 34: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset == 0.0, "no loop in level 34")
	s = mu.stream
	var lake := st.get_child(st.get_child_count() - 1)
	check(lake.get_children().filter(func(c: Node) -> bool: return c is ColorRect and c.material is ShaderMaterial).size() == 1, "level 34: no surf")
	await wait(60)                              # falling leaves
	await tap(KEY_PAGEUP)
	check(st.current == "toronto_abend" and mu.stream == s and mu.playing, "music changed between 34 and 35")
	await tap(KEY_PAGEUP)
	check(st.current == "toronto_nacht" and mu.stream == s and mu.playing, "music changed between 35 and 36")
	await wait(130)                             # snow on both layers
	await tap(KEY_PAGEUP)
	check(st.current == "namibia_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 37: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset == 0.0, "no loop in level 37")
	s = mu.stream
	await tap(KEY_PAGEUP)
	check(st.current == "namibia_abend" and mu.stream == s and mu.playing, "music changed between 37 and 38")
	await wait(60)                              # fire and lanterns
	await tap(KEY_PAGEUP)
	check(st.current == "namibia_nacht" and mu.stream == s and mu.playing, "music changed between 38 and 39")
	await wait(130)                             # twinkling stars, a meteor
	await tap(KEY_PAGEUP)
	check(st.current == "wien_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 40: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and absf((mu.stream as AudioStreamOggVorbis).loop_offset - 61.855) < 0.01, "no loop in level 40")
	check(main.campaign.mode is Endurance, "level 40 is not an endurance fight")
	s = mu.stream
	await wait(60)                              # the fountain
	await tap(KEY_PAGEUP)
	check(st.current == "wien_abend" and mu.stream == s and mu.playing, "music changed between 40 and 41")
	await wait(60)                              # lamps
	await tap(KEY_PAGEUP)
	check(st.current == "wien_nacht" and mu.stream == s and mu.playing, "music changed between 41 and 42")
	await wait(60)
	await tap(KEY_PAGEUP)
	check(st.current == "kolkata_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 43: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset == 0.0, "no loop in level 43")
	check(main.campaign.mode is Melee, "level 43 is not a fight of three")
	s = mu.stream
	await wait(60)                              # petals, birds, steam
	await tap(KEY_PAGEUP)
	check(st.current == "kolkata_abend" and mu.stream == s and mu.playing, "music changed between 43 and 44")
	await wait(60)                              # lamps
	await tap(KEY_PAGEUP)
	check(st.current == "kolkata_nacht" and mu.stream == s and mu.playing, "music changed between 44 and 45")
	await wait(100)                             # chains of lights, fireworks
	await tap(KEY_PAGEUP)
	check(st.current == "negril_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 46: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset == 0.0, "no loop in level 46")
	check(main.campaign.mode is Melee, "level 46 is not a fight of three")
	s = mu.stream
	await wait(60)                              # surf, gulls, smoke of the grill
	await tap(KEY_PAGEUP)
	check(st.current == "negril_abend" and mu.stream == s and mu.playing, "music changed between 46 and 47")
	await wait(60)                              # torches
	await tap(KEY_PAGEUP)
	check(st.current == "negril_nacht" and mu.stream == s and mu.playing, "music changed between 47 and 48")
	await wait(100)                             # fire, sparks, stars
	await tap(KEY_PAGEUP)
	check(st.current == "sumapaz_tag" and mu.playing and mu.stream != s and mu.volume_db == Music.VOLUME, "level 49: own music")
	print("length %.3f s, title '%s'" % [mu.stream.get_length(), st.title()])
	check((mu.stream as AudioStreamOggVorbis).loop and (mu.stream as AudioStreamOggVorbis).loop_offset == 0.0, "no loop in level 49")
	check(main.campaign.mode is Melee, "level 49 is not a fight of three")
	s = mu.stream
	await wait(60)                              # mist, condors, waterfall, smoke
	await tap(KEY_PAGEUP)
	check(st.current == "sumapaz_abend" and mu.stream == s and mu.playing, "music changed between 49 and 50")
	await wait(60)                              # lanterns, sparks
	await tap(KEY_PAGEUP)
	check(st.current == "sumapaz_nacht" and mu.stream == s and mu.playing, "music changed between 50 and 51")
	check(main.campaign.index == main.campaign.levels.size() - 1, "level 51 is not the last one")
	await wait(100)                             # stars, a meteor, fire
	# into a place without music: fade out, and on again after a return during the fade
	st.show_stage("dojo_nacht")
	await wait(20)
	check(mu.playing, "the music should fade, not cut")
	st.show_stage("sumapaz_nacht")
	await wait(100)
	check(mu.playing and is_equal_approx(mu.volume_db, Music.VOLUME), "music after a return during the fade: %s %.1f" % [mu.playing, mu.volume_db])
	st.show_stage("dojo_nacht")
	await wait(100)
	check(not mu.playing, "music still on in the silent dojo")
	await tap(KEY_M)                            # muted in silence, then level 5
	main.set_play("levels", 4); past_the_map(); await wait(3)
	check(mu.stream_paused, "muted, but the music starts")
	await tap(KEY_M)
	check(mu.playing and not mu.stream_paused, "music does not come back")
	main.set_play("solo"); await wait(100)
	check(not mu.playing and st.current == "dojo_mittag", "training: %s playing=%s" % [st.current, mu.playing])
	print("stages: %d errors" % fails)
	quit(1 if fails > 0 else 0)
