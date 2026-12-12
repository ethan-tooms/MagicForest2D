extends Node
## B10 R-3: RunState (autoload). What carries between clearings during one night: the seed, where you are,
## which areas you've entered, the basket and the lantern. G-1 adds oil and the night clock here.

signal basket_changed

var night_seed := 1
var night := 0                       # nights played this session
var current := ""
var path: Array[String] = []         # clearings visited this night, in order
var areas_seen: Array[String] = []
var basket := {}                     # ingredient id (String) -> count
var picked_by_area := {}             # area -> count (for the haul summary)
var lantern_bright := true


func new_night(seed_value: int = -1) -> void:
	night += 1
	night_seed = seed_value if seed_value >= 0 else int(Time.get_unix_time_from_system()) % 100000 + night
	current = ""
	path.clear()
	areas_seen.clear()
	basket.clear()
	picked_by_area.clear()
	lantern_bright = true
	basket_changed.emit()


func enter(id: String) -> bool:
	"""Returns true if this is the first clearing of its area this night (show the area card)."""
	current = id
	path.append(id)
	var a := RunGraph.area_of(id)
	if a in areas_seen:
		return false
	areas_seen.append(a)
	return true


func add_item(id: String, area: String, n: int = 1) -> void:
	basket[id] = int(basket.get(id, 0)) + n
	picked_by_area[area] = int(picked_by_area.get(area, 0)) + n
	basket_changed.emit()


func total() -> int:
	var t := 0
	for k in basket:
		t += int(basket[k])
	return t
