extends SceneTree
## Saves the referee's frames as he looks in the game (black gi, own head) for
## make_review.py.   args: OUTPUT_DIRECTORY
func _initialize() -> void:
	await process_frame
	var dir: String = OS.get_cmdline_user_args()[0]
	var view := SubViewport.new()
	view.size = Vector2i(600, 580)
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var f := Referee.new()
	var scene: Karateka = load("res://scenes/karateka.tscn").instantiate()
	for c in scene.get_children():
		c.owner = null
		scene.remove_child(c)
		f.add_child(c)
	scene.free()
	view.add_child(f)
	f.visible = true
	f.position = Vector2(300, 510)
	f.set_process(false)
	for anim: String in ["ref_stand", "ref_half", "ref_full"]:
		DirAccess.make_dir_recursive_absolute(dir.path_join(anim))
		for i in int(f.anims[anim]["frames"]):
			f._play(StringName(anim))
			f.sprite.pause()
			f.sprite.frame = i
			f._sync_shadow()
			f.shadow.visible = false
			for k in 3: await process_frame
			await RenderingServer.frame_post_draw
			view.get_texture().get_image().save_png(dir.path_join(anim).path_join("%03d.png" % i))
	quit()
