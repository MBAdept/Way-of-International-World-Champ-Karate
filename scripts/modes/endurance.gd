class_name Endurance
extends Melee
## Endurance: the player needs `win_at` points against two opponents, who also
## fight each other. Whenever one of them hits the player, the half or full
## point he gets is taken from the player as well, but never below zero. The
## score for the high score list is not touched by that.
##
## With `win_at` points the player has won at once, whatever the others have.
## When the time is up he needs more points than each of them: level or second
## is not enough. An opponent who has reached `win_at` stays in the fight but
## collects nothing any more, he can only take points from the player.

## how long the HUD shows a loss
const LOSS_TIME := 1.1

## the rules have been shown
var _told := false


func start() -> void:
	super.start()
	fight.struck.connect(_on_struck)


func is_full(who: int) -> bool:
	return tally[who] >= float(cfg["win_at"]) - 0.001


## Counted in _on_struck.
func _on_scored(_who: int, _points: int, _full: bool, _technique: Dictionary, _at: Vector2) -> void:
	pass


func _on_struck(who: int, victim: int, full: bool, at: Vector2) -> void:
	# a hit in the same moment in which the player gets his last point comes too late
	if phase != Phase.FIGHT or is_full(0):
		return
	var value := float(cfg["full" if full else "half"])
	if victim == 0:
		var taken := minf(value, tally[0])
		tally[0] -= taken
		if taken > 0.0:
			loss = {"who": 0, "text": "−" + count(taken), "at": Vector2(fight.fighters[0].ground_x(), at.y), "t": 0.0}
	if is_full(who):
		return
	tally[who] = minf(tally[who] + value, float(cfg["win_at"]))
	if who > 0 and is_full(who):
		fight.closed.append(who)      # this hit still counts for his score


func _process(delta: float) -> void:
	super._process(delta)
	if not loss.is_empty():
		loss["t"] += delta * fight.player.time_scale
		if loss["t"] >= LOSS_TIME:
			loss = {}


## Between the names and the bow the rules are shown.
func _enter(next: Phase) -> void:
	if next == Phase.BOW and not _told:
		_told = true
		super._enter(Phase.INTRO)
		var rules: Array = cfg["texts"]["rules"]
		banner = {"title": rules[0], "text": rules[1] % [count(cfg["win_at"]), seconds()], "note": rules[2].format({"player": names[0]}), "who": -1}
		return
	super._enter(next)


func _done(pace: String) -> bool:
	return super._done("rules" if _told and phase == Phase.INTRO else pace)


## Only the player can end the round before the time is up.
func _leader() -> int:
	return 0 if is_full(0) else -1


## 1 = a has more points than b, 0 = level; the score does not help here.
func _ahead(a: int, b: int) -> int:
	return 0 if absf(tally[a] - tally[b]) < 0.001 else signi(roundi((tally[a] - tally[b]) * 100.0))


func _judge() -> void:
	var better := 1 if _ahead(1, 2) >= 0 else 2
	var worse := 3 - better
	var key := "first"
	var who := 0          # whom the referee points at, -1 = nobody alone
	var also := -1
	if not is_full(0):
		if _ahead(0, better) == 0:
			key = "all_level" if _ahead(0, worse) == 0 else "level"
			who = -1 if key == "all_level" else 0
			also = -1 if key == "all_level" else better
		elif _ahead(0, better) < 0:
			who = better
			if _ahead(better, worse) == 0:
				key = "last_shared"
				also = worse
			else:
				key = "second" if _ahead(0, worse) >= 0 else "last"
	out = key != "first"
	var said: Array = []
	for line: String in cfg["texts"][key]:
		said.append(line.format({"player": names[0], "a": names[1], "b": names[2], "better": names[better], "worse": names[worse]}))
	banner = {"title": said[0], "text": said[1], "note": _reason(), "who": who, "and": also}
	if who >= 0 and also < 0:
		referee.call_point(true, fight.extent(who), fight.others(who))
	else:
		referee.call_all(fight.others(-1))


func _reason() -> String:
	if is_full(0):
		return cfg["texts"]["reached"] % [names[0], count(tally[0])]
	return cfg["texts"]["time_up"] % [count(tally[0]), count(tally[1]), count(tally[2])]
