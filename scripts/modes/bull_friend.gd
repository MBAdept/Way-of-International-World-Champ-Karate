class_name BullFriend
extends BullRun
## The bonus round of somebody whom the bull knows (Mona). It begins like the others':
## the same words, the same warning, and he comes at a gallop. But then he sees who
## stands there, brakes, turns round and leaves. She has something to say, he comes back
## with a flower in his mouth and gives it to her. No points, something better.

enum Act { COMES, BRAKES, WONDERS, TURNS, GOES, SPEAKS, BRINGS, OFFERS, GIVES, GLAD }

## the bull holds the stem so many px below the place where a hand takes it
const STEM := 17.0
## how far the flower leans forward in his mouth, and in her hand
const IN_MOUTH := 0.95
const IN_HAND := 0.16
const HAND_DOWN := 1.45
## her mouth, seen from the middle of her head, if she looks to the right
const MOUTH := Vector2(18.0, 16.0)

var act := Act.COMES
var flower := Flower.new()
var hearts := Hearts.new()

var _balloon := Balloon.new()
var _next_heart := 0.0
## 0 = the bull has the flower, 1 = she has it
var _hers := 0.0


func start() -> void:
	super()
	var home := bull.get_parent()
	home.add_child(flower)
	home.move_child(flower, bull.get_index() + 1)      # in front of him, behind her: her fist closes round the stem
	flower.ground = bull.position.y
	home.add_child(hearts)
	hearts.heard.connect(func(what: String, at: Vector2) -> void: moment.emit(what, at, 1.0))
	home.add_child(_balloon)
	_balloon.line = 420.0
	# there has to be room for him in front of her
	fight.player.min_x = cfg["room"][0]
	fight.player.max_x = cfg["room"][1]


func _exit_tree() -> void:
	super()
	for n: Node in [flower, hearts, _balloon]:
		if is_instance_valid(n):
			n.queue_free()


## What she says right now.
func saying() -> String:
	return _balloon.text


func dial() -> Dictionary:
	return super() if act == Act.COMES else {"title": cfg["title"], "text": "", "hot": false, "heart": true}


func _process(delta: float) -> void:
	super(delta)
	var dt := delta * fight.player.time_scale
	hearts.advance(dt)
	if act >= Act.OFFERS and phase in [Phase.RUN, Phase.CALL]:
		_blow_hearts(dt)
	_carry(dt)


func _choose() -> StringName:
	return &""


func _computer(_dt: float) -> void:
	pass


func _run(dt: float) -> void:
	var me := fight.player
	if act != Act.COMES and not me.busy and not bull.is_out():
		_face(bull)
		if act < Act.OFFERS and act > Act.BRAKES and me.rest != &"stand":      # nobody to fight here
			me.mime(&"stand_up", 0.7)
			me.rest = &"stand"
	match act:
		Act.COMES:
			if _inside() >= float(cfg["seen"]):
				_go(Act.BRAKES)
		Act.BRAKES:
			if bull.ended and bull.speed <= 0.0:
				_go(Act.WONDERS)
		Act.WONDERS:
			if bull.ended and me.settled():
				_go(Act.TURNS)
		Act.TURNS:
			if bull.ended:
				_go(Act.GOES)
		Act.GOES:
			if bull.is_out():
				bull.vanish()
				_go(Act.SPEAKS)
		Act.SPEAKS:
			if _t >= float(cfg["wait"]):
				_go(Act.BRINGS)
		Act.BRINGS:
			if _balloon.text != "" and _t >= float(cfg["talk"]) - float(cfg["wait"]):
				_balloon.say("")
			_come_closer(dt)
		Act.OFFERS:
			if _t >= float(cfg["pace"]["offer"]) and me.current != &"kneel_punch":
				me.mime(&"kneel_punch", float(cfg["pace"]["gesture"]))
				me.rest = &"idle"
			me.hold = true
			if me.is_holding():
				_go(Act.GIVES)
		Act.GIVES:
			_hers = minf(_hers + dt / 0.35, 1.0)
			me.hold = _t < float(cfg["pace"]["give"])
			if not me.hold:
				_go(Act.GLAD)
		Act.GLAD:
			if _t >= float(cfg["pace"]["glad"]) and me.settled():
				_enter(Phase.CALL)


func _go(next: Act) -> void:
	act = next
	_t = 0.0
	match next:
		Act.BRAKES:
			outcome = "friend"
			cfg["win_at"] = 0      # nothing to count here
			fight.stop()
			bull.brake(float(cfg["skid"]))
		Act.WONDERS:
			bull.wonder()
			bull.heard.emit("moo_ask")
		Act.TURNS:
			bull.play("about")
		Act.GOES:
			bull.strut(float(cfg["leaving"]), "amble")
		Act.SPEAKS:
			_speak(cfg["texts"]["friend"])
		Act.BRINGS:
			bull.come(_from, "amble", float(cfg["coming"]))
			flower.visible = true
		Act.OFFERS:
			bull.stand("offer")
		Act.GIVES:
			bull.stand("glad")
			bull.heard.emit("moo")


## So far he is in the picture.
func _inside() -> float:
	return (bull.point("nose").x - (1920.0 if _from > 0 else 0.0)) * bull.facing


func _speak(words: String) -> void:
	var me := fight.player
	_balloon.position = me.position
	_balloon.say(words, me.point("head") - me.position + MOUTH * Vector2(me.facing, 1.0), me.facing)


## He walks up to her until she can reach the flower, the last steps slowly.
func _come_closer(dt: float) -> void:
	var me := fight.player
	var a := me.info(&"kneel_punch")
	var hand: Vector2 = me.pose_of(&"kneel_punch", int(a["strike"]["to"]), me.position, me.facing)[a["strike"]["points"][0]]
	var mine := bull.place("offer", "lips") + _from_lips(IN_MOUTH)
	var left := (hand.x - (bull.position.x + bull.facing * mine.x)) * bull.facing
	bull.speed = float(cfg["coming"]) * clampf(left / 110.0, 0.45, 1.0)
	if left <= bull.speed * dt:
		_go(Act.OFFERS)


## From his lips to the place where she takes the stem, if he looks to the right.
static func _from_lips(lean: float) -> Vector2:
	return Vector2(sin(lean), -cos(lean)) * STEM


func _carry(_dt: float) -> void:
	if not flower.visible:
		return
	var lean := IN_MOUTH * bull.facing
	var mouth := bull.point("lips") + Vector2(_from_lips(IN_MOUTH).x * bull.facing, _from_lips(IN_MOUTH).y)
	if _hers <= 0.0:
		flower.put(mouth, lean)
		return
	var me := fight.player
	var fist := me.point(me.info(&"kneel_punch")["strike"]["points"][0])
	# the lower the hand, the more the flower leans forward, and she has it by the end of
	# the stem: so it is not hidden behind her
	var low := clampf((190.0 - (me.position.y - fist.y)) / 70.0, 0.0, 1.0)
	var u := smoothstep(0.0, 1.0, _hers)
	var hers := lerpf(IN_HAND, HAND_DOWN, low) * me.facing
	flower.put(mouth.lerp(fist + Vector2.from_angle(hers - PI * 0.5) * 24.0 * low, u), lerp_angle(lean, hers, u))


func _blow_hearts(dt: float) -> void:
	_next_heart -= dt
	if _next_heart <= 0.0:
		_next_heart = hearts.rng.randf_range(0.24, 0.46)
		hearts.blow(bull.point("poll") + Vector2(bull.facing * 14.0, -62.0))


## No arm is raised and nothing is counted.
func _call() -> void:
	referee.stand_by(fight.extent(0), [bull.extent()] as Array[Vector2])
	referee.say(cfg["texts"]["referee"])
