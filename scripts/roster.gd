class_name Roster
extends RefCounted
## The figures to choose from (data/fighters.json): name, head, voice, the colour
## of the gi and the portrait on the page where they are chosen.

const PATH := "res://data/fighters.json"
const OWN_PORTRAIT := "res://assets/title/naoki.png"

static var _list: Array = []
static var _book: Dictionary = {}
static var _own: Texture2D = null


static func all() -> Array:
	if _list.is_empty():
		_list = JSON.parse_string(FileAccess.get_file_as_string(PATH))["fighters"]
		_book = JSON.parse_string(FileAccess.get_file_as_string(Fight.OPPONENTS_PATH))["opponents"]
	return _list


## His place in the list; an unknown name is the first figure.
static func index(id: String) -> int:
	return maxi(all().find_custom(func(f: Dictionary) -> bool: return f["id"] == id), 0)


static func figure(id: String) -> Dictionary:
	return all()[index(id)]


## For Karateka.look; empty = the head of the sprite.
static func look(id: String) -> Dictionary:
	var f := figure(id)
	return _book[f["like"]]["look"] if f.has("like") else f.get("look", {})


static func voice(id: String) -> String:
	var f := figure(id)
	return _book[f["like"]]["voice"] if f.has("like") else f.get("voice", "hero")


## For Karateka.gi; transparent = white like almost everybody's.
static func gi(id: String) -> Color:
	var f := figure(id)
	return HeadLook.color(f["gi"]) if f.has("gi") else Color(1, 1, 1, 0)


## What the referee calls him.
static func color_name(id: String) -> String:
	return figure(id).get("color", "Weiß")


## Put head and gi on a fighter; the belt of a coloured gi is white until he has
## earned another one.
static func dress(f: Karateka, id: String) -> void:
	f.look = look(id)
	f.gi = gi(id)
	f.white_belt = f.gi.a > 0.0


## His head from the front.
static func portrait(id: String) -> Texture2D:
	var face: String = look(id).get("face", "")
	if face != "":
		return DrawnHead.portrait(face)
	if _own == null:               # kept: a picture that is let go of is not drawn any more
		_own = load(OWN_PORTRAIT)
	return _own
