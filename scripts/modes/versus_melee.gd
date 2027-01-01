class_name VersusMelee
extends Melee
## Round of a match: two players and the computer. The rules are those of the melee,
## only the referee has something else to say: nobody is out, unless it is the match
## in which the first to come last loses.


func _judge() -> void:
	var order := [0, 1, 2]
	order.sort_custom(func(a: int, b: int) -> bool: return _compare(a, b) > 0)
	var first: int = order[0]
	var second: int = order[1]
	var last: int = order[2]
	var shared := _compare(first, second) == 0
	var who := {"first": names[first], "second": names[second], "last": names[last]}
	var texts: Dictionary = cfg["texts"]
	_verdict = {"title": texts["round" if not shared else "shared"].format(who), "text": "", "note": _reason(),
			"who": first, "and": second if shared else -1}
	if shared and _compare(second, last) == 0:
		_verdict.merge({"title": texts["level"], "who": -1, "and": -1}, true)
	if versus.rule["count"] == "last":
		if _compare(second, last) == 0:
			_verdict["text"] = texts["nobody"]
		elif last >= fight.humans:
			_verdict["text"] = texts["stays"].format(who)
		else:
			versus.winner = 1 - last
			_crown(texts["loses"].format(who))
		return
	_verdict["text"] = "%s : %s : %s" % [0, 1, 2].map(func(i: int) -> String: return Versus.number_text(versus.sum_score(i)))
	if _decided() >= 0:
		versus.winner = _decided()
		_crown(versus.standing(versus.winner))


## Nobody has the points for a round, and there is time left: the match is over.
func _reason() -> String:
	return super() if _leader() >= 0 or time_left <= 0.0 else ""


func _crown(text: String) -> void:
	_verdict = {"title": cfg["texts"]["match"].format({"winner": names[versus.winner]}), "text": text, "note": _reason(),
			"who": versus.winner, "and": -1}
