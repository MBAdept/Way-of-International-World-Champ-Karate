class_name BeltIcon
## A tied belt seen from the front: band, knot and both ends, with a golden
## stripe for every Dan. Drawn on the boards, the messages and the high scores.


static func draw(on: CanvasItem, band: Rect2, rank: int) -> void:
	var col := Ranks.hud_color(rank)
	var black := col.get_luminance() < 0.2
	var rim := Color(0.62, 0.64, 0.70) if black else Color(0.08, 0.07, 0.09)
	var seam := Color(1, 1, 1, 0.22) if black else Color(col.darkened(0.45), 0.55)
	var h := band.size.y
	var knot := band.position + Vector2(h * 2.6, h * 0.5)
	for side: int in [-1, 1]:      # the two ends
		var top := knot + Vector2(side * h * 0.25, 0)
		var low := knot + Vector2(side * h * 1.05, h * 2.35)
		var end := PackedVector2Array([top + Vector2(-h * 0.36, 0), top + Vector2(h * 0.36, 0), low + Vector2(h * 0.36, 0), low + Vector2(-h * 0.36, h * 0.10 * side)])
		on.draw_colored_polygon(end, col.darkened(0.10))
		end.append(end[0])
		on.draw_polyline(end, rim, 2.0, true)
	on.draw_rect(band, col)
	for y: float in [0.34, 0.66]:
		on.draw_line(band.position + Vector2(0, h * y), band.position + Vector2(band.size.x, h * y), seam, 1.5)
	for i in Ranks.dan(rank):
		on.draw_rect(Rect2(band.end.x - h * (0.9 + 0.68 * i), band.position.y, h * 0.34, h), Color(0.95, 0.76, 0.28))
	on.draw_rect(band, rim, false, 2.0)
	var r := h * 0.72
	var shape := PackedVector2Array([knot + Vector2(-r * 0.95, -r * 0.55), knot + Vector2(r * 0.45, -r), knot + Vector2(r * 0.95, r * 0.50), knot + Vector2(-r * 0.40, r)])
	on.draw_colored_polygon(shape, col.lightened(0.10))
	shape.append(shape[0])
	on.draw_polyline(shape, rim, 2.0, true)
