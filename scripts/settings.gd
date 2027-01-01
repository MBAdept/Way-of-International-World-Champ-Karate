class_name Settings
## What has been chosen on the title screen (or with F11, M and C in a fight). It is
## kept in a file, so that the game starts the same way next time. Only the title
## screen opens that file: a test that loads the fight directly starts with the
## values below and leaves the player's choice alone.

static var path := "user://settings.cfg"
static var fullscreen := false
static var music := true
static var shake := true
## the chosen figures of both players (data/fighters.json)
static var figures: Array = ["naoki", "minji"]
## 1 or 2 players, and which match they play (data/versus.json). Not kept in the file.
static var players := 1
static var contest := "points"

static var _open := false


static func open() -> void:
	if _open:
		return
	_open = true
	var file := ConfigFile.new()
	if file.load(path) == OK:
		fullscreen = bool(file.get_value("game", "fullscreen", fullscreen))
		music = bool(file.get_value("game", "music", music))
		shake = bool(file.get_value("game", "shake", shake))
		for i in figures.size():
			figures[i] = str(file.get_value("game", "figure_%d" % (i + 1), figures[i]))
	elif OS.get_environment("SteamDeck") == "1":
		fullscreen = true      # the first start on a Steam Deck


static func save() -> void:
	if not _open:
		return
	var file := ConfigFile.new()
	file.set_value("game", "fullscreen", fullscreen)
	file.set_value("game", "music", music)
	file.set_value("game", "shake", shake)
	for i in figures.size():
		file.set_value("game", "figure_%d" % (i + 1), figures[i])
	file.save(path)


static func set_music(on: bool) -> void:
	music = on
	save()


static func set_shake(on: bool) -> void:
	shake = on
	save()


static func is_full(win: Window) -> bool:
	return win.mode == Window.MODE_FULLSCREEN or win.mode == Window.MODE_EXCLUSIVE_FULLSCREEN


static func set_fullscreen(win: Window, on: bool) -> void:
	fullscreen = on
	save()
	show_window(win)


## Bring the window into the chosen state. A window that already is one keeps
## its size.
static func show_window(win: Window) -> void:
	if is_full(win) != fullscreen:
		win.mode = Window.MODE_FULLSCREEN if fullscreen else Window.MODE_MAXIMIZED
