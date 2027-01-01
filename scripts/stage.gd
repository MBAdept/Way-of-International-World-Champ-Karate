class_name Stage
extends Node2D
## Holds the backdrop of the current level. Which scene draws it, and in which
## colours, is listed in data/stages.json, and so is its music.

## another place is shown
signal changed

const STAGES_PATH := "res://data/stages.json"

var current := ""
var music := Music.new()
var _data: Dictionary = {}
var _backdrop: Node = null


func _ready() -> void:
	add_child(music)
	_data = JSON.parse_string(FileAccess.get_file_as_string(STAGES_PATH))
	show_stage(_data["default"])


func has_stage(id: String) -> bool:
	return (_data["stages"] as Dictionary).has(id)


## "" = the default stage. piece = music to play instead of that of the stage.
func show_stage(id: String, piece := "") -> void:
	if not has_stage(id):
		if id != "":
			push_warning("unknown stage: " + id)
		id = _data["default"]
	var entry: Dictionary = _data["stages"][id]
	music.change(piece if piece != "" else entry.get("music", ""))
	if id == current:
		return
	current = id
	if _backdrop != null:
		_backdrop.queue_free()
	_backdrop = (load(entry["scene"]) as PackedScene).instantiate()
	add_child(_backdrop)
	if _backdrop.has_method("apply"):
		_backdrop.apply(entry.get("look", {}))
	changed.emit()


## What the fighters stand on: {"kind": ..., "dust": colour}, see data/effects.json.
func ground() -> Dictionary:
	return _data["stages"][current].get("floor", {})


## Where on the world it is (data/places.json).
func place(id: String) -> String:
	return (_data["stages"] as Dictionary).get(id, {}).get("place", "")


func title() -> String:
	return _data["stages"][current]["name"]
