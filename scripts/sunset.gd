class_name Sunset
extends ColorRect
## Backdrop of the title screen: the sun goes down over the sea. The sun sinks
## slower and slower and never quite disappears. The pictures of the sky
## (tools/title) belong to fixed heights of the sun and are mixed in between, the
## sea is drawn by assets/title/sunset.gdshader.

const SHADER := preload("res://assets/title/sunset.gdshader")
const FOLDER := "res://assets/title/"
## height of the sun in degrees for every picture of the sky
const HEIGHTS := [5.0, 3.6, 2.4, 1.4, 0.6, 0.0]
## colour of the sun and of the rest of the sky at these heights
const SUN := [Vector3(1.0, 0.72, 0.36), Vector3(1.0, 0.64, 0.27), Vector3(1.0, 0.54, 0.19), Vector3(0.98, 0.43, 0.125), Vector3(0.92, 0.33, 0.08), Vector3(0.84, 0.26, 0.06)]
const SKY := [Vector3(0.40, 0.33, 0.33), Vector3(0.38, 0.31, 0.32), Vector3(0.36, 0.28, 0.31), Vector3(0.33, 0.25, 0.30), Vector3(0.30, 0.22, 0.28), Vector3(0.27, 0.19, 0.26)]
const START := 4.6             # degrees
const LAST := 0.35
const SINKING := 75.0          # after so many seconds about two thirds of the way are done
## pixels for one metre at a distance of one metre, and the horizon (see the shader)
const FOCUS := 1300.0
const HORIZON := 580.0
const SUN_X := 1440.0
## so far beyond the 1920 x 1080 canvas, for other window shapes
const REACH := Rect2(-900, -600, 3720, 2300)

var seconds := 0.0
var height := START

var _skies: Array[Texture2D] = []
var _shown := -1


func _init() -> void:
	position = REACH.position
	size = REACH.size
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	for n in HEIGHTS.size():
		_skies.append(load(FOLDER + "sky_%d.jpg" % n))
	var m := ShaderMaterial.new()
	m.shader = SHADER
	for part: String in ["shore", "waves", "foam"]:
		m.set_shader_parameter(part, load(FOLDER + part + ".png"))
	m.set_shader_parameter("corner", REACH.position)
	material = m
	advance(0.0)


func _process(delta: float) -> void:
	advance(delta)


func advance(delta: float) -> void:
	seconds += delta
	height = LAST + (START - LAST) * exp(-seconds / SINKING)
	var n := 0
	while n < HEIGHTS.size() - 2 and height < HEIGHTS[n + 1]:
		n += 1
	var k := clampf((HEIGHTS[n] - height) / (HEIGHTS[n] - HEIGHTS[n + 1]), 0.0, 1.0)
	var m := material as ShaderMaterial
	if n != _shown:
		_shown = n
		m.set_shader_parameter("sky_a", _skies[n])
		m.set_shader_parameter("sky_b", _skies[n + 1])
	m.set_shader_parameter("sky_mix", k)
	m.set_shader_parameter("time", seconds)
	m.set_shader_parameter("sun", sun())
	m.set_shader_parameter("sun_light", (SUN[n] as Vector3).lerp(SUN[n + 1], k))
	m.set_shader_parameter("sky_light", (SKY[n] as Vector3).lerp(SKY[n + 1], k))


## Where the sun stands on the canvas.
func sun() -> Vector2:
	return Vector2(SUN_X, HORIZON - FOCUS * tan(deg_to_rad(height)))


## 0 = the sun is still up, 1 = it touches the horizon
func dusk() -> float:
	return clampf((START - height) / (START - LAST), 0.0, 1.0)
