extends SceneTree
## Pictures for the Steam library (Steam Deck, Big Picture), made of the game's own
## sunset, lettering and drawn fighters. Sizes as in the Steamworks documentation.
##
##     godot --path . --rendering-driver opengl3 -s tools/release/artwork.gd -- OUT [name ...]
##
## OUT/cover.png 600 x 900, header.png 920 x 430, hero.png 3840 x 1240 (without the
## name, as Steam wants it), logo.png 1280 wide on nothing, icon.png 512 x 512.

const FIGHTER := preload("res://scenes/karateka.tscn")
const BACKLIGHT := preload("res://assets/title/backlight.gdshader")
const CREAM := Color(0.99, 0.94, 0.86)
const EDGE := Color(0.10, 0.015, 0.04, 0.88)

## at = the point of the beach in the middle of the picture, zoom = pixels for one
## of its points, sun = seconds after which it stands so low.
## fighters: [opponent ("" = player), technique, picture of it, x, y, looks, size]
## names: [text, width, middle, top], lines: [text, size, middle, baseline]
const PICTURES := {
	"cover": {"size": Vector2i(600, 900), "at": Vector2(1500, 540), "zoom": 1.0, "sun": 42.0,
		"fighters": [["nachtblau", "hit_head", 1, 1608.0, 912.0, -1, 1.06], ["", "jump_kick", 7, 1246.0, 900.0, 1, 1.06]],
		"names": [["WOIW", 530.0, 300.0, 30.0], ["CHAK", 530.0, 300.0, 186.0]],
		"lines": [["The Way Of International World Champ Karate", 24, 300.0, 872.0]]},
	"header": {"size": Vector2i(920, 430), "at": Vector2(1250, 704), "zoom": 0.80, "sun": 34.0,
		"fighters": [["nachtblau", "hit_head", 1, 1630.0, 950.0, -1, 1.06], ["", "jump_kick", 7, 1268.0, 940.0, 1, 1.06]],
		"names": [["WOIW", 410.0, 236.0, 42.0], ["CHAK", 410.0, 236.0, 164.0]],
		"lines": [["The Way Of International", 30, 236.0, 340.0], ["World Champ Karate", 30, 236.0, 380.0]]},
	"hero": {"size": Vector2i(3840, 1240), "at": Vector2(1130, 712), "zoom": 2.0, "sun": 30.0,
		"fighters": [["nachtblau", "hit_head", 1, 1640.0, 985.0, -1, 1.10], ["", "jump_kick", 7, 1262.0, 975.0, 1, 1.10]],
		"names": [], "lines": []},
	"logo": {"size": Vector2i(1280, 290), "names": [["WOIWCHAK", 1232.0, 640.0, 26.0]],
		"lines": [["The Way Of International World Champ Karate", 47, 640.0, 262.0]]},
	"icon": {"size": Vector2i(512, 512), "at": Vector2(1440, 600), "zoom": 1.25, "sun": 46.0,
		"fighters": [], "names": [["W", 420.0, 256.0, 62.0]], "lines": [], "round": 92.0},
}

var _people: Dictionary = {}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0]
	DirAccess.make_dir_recursive_absolute(out)
	_people = JSON.parse_string(FileAccess.get_file_as_string("res://data/opponents.json"))["opponents"]
	await process_frame
	for id: String in PICTURES:
		if args.size() == 1 or id in args:
			await _paint((PICTURES[id] as Dictionary).duplicate(), out.path_join(id + ".png"))
	quit()


func _paint(p: Dictionary, path: String) -> void:
	var view := SubViewport.new()
	view.size = p["size"]
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	if p.has("at"):
		_beach(view, p)
	for entry: Array in p["names"]:
		var logo := Logo.new(entry[0])
		view.add_child(logo)
		logo.scale = Vector2.ONE * (float(entry[1]) / logo.size.x)
		logo.position = Vector2(entry[2] - entry[1] * 0.5, entry[3])
		logo.set_process(false)
		logo.advance(logo.landing() + 3.0)
	if p.has("at"):
		_fighters(view, p)
	var text := Control.new()
	view.add_child(text)
	text.draw.connect(func() -> void:
		for entry: Array in p["lines"]:
			var at := Vector2(entry[2] - 2000.0, entry[3])
			text.draw_string_outline(ThemeDB.fallback_font, at, entry[0], HORIZONTAL_ALIGNMENT_CENTER, 4000.0, entry[1], int(entry[1] * 0.32), EDGE)
			text.draw_string(ThemeDB.fallback_font, at, entry[0], HORIZONTAL_ALIGNMENT_CENTER, 4000.0, entry[1], CREAM))
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	var picture := view.get_texture().get_image()
	picture.convert(Image.FORMAT_RGBA8)
	if p.has("round"):
		_round_off(picture, p["round"])
	elif p.has("at"):
		picture.convert(Image.FORMAT_RGB8)
	else:
		_free(picture)
	picture.save_png(path)
	print(path, " ", picture.get_size())
	view.queue_free()


func _place(view: SubViewport, p: Dictionary) -> Node2D:
	var world := Node2D.new()
	world.scale = Vector2.ONE * float(p["zoom"])
	world.position = Vector2(p["size"]) * 0.5 - (p["at"] as Vector2) * float(p["zoom"])
	view.add_child(world)
	return world


func _beach(view: SubViewport, p: Dictionary) -> void:
	var sunset := Sunset.new()
	_place(view, p).add_child(sunset)
	sunset.set_process(false)
	sunset.advance(p["sun"])
	p["sunset"] = sunset


func _fighters(view: SubViewport, p: Dictionary) -> void:
	var world := _place(view, p)
	var sunset: Sunset = p["sunset"]
	for entry: Array in p["fighters"]:
		var group := CanvasGroup.new()
		group.fit_margin = 60.0
		group.clear_margin = 60.0
		var m := ShaderMaterial.new()
		m.shader = BACKLIGHT
		group.material = m
		world.add_child(group)
		var body: Node2D = FIGHTER.instantiate()
		body.set_script(BeachFighter)
		var fighter := body as BeachFighter
		fighter.drawn = true
		fighter.facing = entry[5]
		if entry[0] != "":
			fighter.look = _people[entry[0]]["look"]
			fighter.gi = HeadLook.color(_people[entry[0]]["gi"])
		fighter.position = Vector2(entry[3], entry[4])
		fighter.scale = Vector2.ONE * float(entry[6])
		fighter.sun = world.to_global(sunset.sun())
		group.add_child(fighter)
		fighter.walk(0)
		fighter.play_move(entry[1])
		fighter.sprite.set_frame_and_progress(entry[2], 0.0)
		fighter._place()
		fighter._fit_dye()
		fighter.sprite.pause()
		fighter.set_process(false)
		var dusk := sunset.dusk()
		m.set_shader_parameter("shade", Vector3(0.96, 0.86, 0.82).lerp(Vector3(0.74, 0.60, 0.60), dusk))
		m.set_shader_parameter("edge", Vector3(1.0, 0.74, 0.36).lerp(Vector3(1.0, 0.50, 0.18), dusk))
		m.set_shader_parameter("breadth", 7.0 * float(p["zoom"]))
		m.set_shader_parameter("towards", sunset.sun() - (fighter.position - Vector2(0, 250)))


## On an empty ground the colours come out multiplied with their cover.
func _free(picture: Image) -> void:
	for y in picture.get_height():
		for x in picture.get_width():
			var c := picture.get_pixel(x, y)
			if c.a > 0.0 and c.a < 1.0:
				picture.set_pixel(x, y, Color(minf(c.r / c.a, 1.0), minf(c.g / c.a, 1.0), minf(c.b / c.a, 1.0), c.a))


func _round_off(picture: Image, radius: float) -> void:
	var half := Vector2(picture.get_size()) * 0.5
	for y in picture.get_height():
		for x in picture.get_width():
			var d := (Vector2(x + 0.5, y + 0.5) - half).abs() - half + Vector2(radius, radius)
			var cover := clampf(radius + 0.5 - d.max(Vector2.ZERO).length(), 0.0, 1.0)
			if cover < 1.0:
				var c := picture.get_pixel(x, y)
				picture.set_pixel(x, y, Color(c, cover))
