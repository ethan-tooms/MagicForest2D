extends Node
## B10 R-3 + G-1: RunState (autoload). What carries between clearings during one night: the seed, where you are,
## the basket (each item with its quality), the lantern and its oil (the run's clock, D-045), the night clock,
## lures, and what you lost (for the haul summary).

signal basket_changed
signal oil_changed
signal lantern_died
signal dawn

const T := preload("res://scripts/run/run_tuning.gd")

var night_seed := 1
var night := 0                       # nights played this session
var current := ""
var path: Array[String] = []         # clearings visited this night, in order
var trail: Array[String] = []        # G-2: the way back (forward pushes, walking back pops)
var areas_seen: Array[String] = []
var items: Array = []                # [{id, area, q}] in picking order
var basket := {}                     # id -> count (derived from items)
var losses: Array[String] = []       # lines for the haul summary
var lantern := "bright"              # bright / dim / shut / out
var oil := 1.0
var clock := 0.0                     # 0 = moonrise, 1 = dawn
var lures := 3
var waystone_used := false
var moth_swarm := false              # set each frame by the moths
var running := false                 # the clock and oil only run while you're in a clearing
var ended := ""                      # "" / "home" / "dawn"
var picked := {}                     # G-2: clearing id -> [spawn indices taken] (you can walk back through a clearing)
var found := {}                      # G-2: materials found tonight (id -> count)
var lens_on := false                 # G-2: holding the Moon lens (uses oil fast)
var note_at := ""                    # G-3: the clearing holding tonight's Odile note ("" = not placed yet)
var note_id := ""


func new_night(seed_value: int = -1) -> void:
	night += 1
	night_seed = seed_value if seed_value >= 0 else int(Time.get_unix_time_from_system()) % 100000 + night
	current = ""
	path.clear()
	trail.clear()
	areas_seen.clear()
	items.clear()
	losses.clear()
	lantern = "bright"
	oil = 1.0
	clock = 0.0
	lures = int(Progress.gear_value("lures"))
	picked.clear()
	found.clear()
	lens_on = false
	note_at = ""
	note_id = ""
	waystone_used = false
	ended = ""
	_rebuild()


func enter(id: String) -> bool:
	"""Returns true if this is the first clearing of its area this night (show the area card)."""
	current = id
	path.append(id)
	var a := RunGraph.area_of(id)
	if a in areas_seen:
		return false
	areas_seen.append(a)
	return true


func _process(delta: float) -> void:
	if not running or ended != "":
		return
	var rate := 0.0
	var bright_rate := 1.0 / maxf(10.0, Progress.gear_value("oil"))     # D-050: the oil tank sets the night's length
	match lantern:
		"bright": rate = bright_rate
		"dim": rate = bright_rate * (T.OIL_DIM / T.OIL_BRIGHT)        # dim lasts 2.67x longer
	if lens_on and lantern != "out":
		rate += bright_rate * (2.0 if Progress.gear.get("lens", 0) <= 1 else 1.0)
	if current != "" and RunGraph.NODES.has(current) and RunGraph.area_of(current) == "deep":
		rate *= float(Progress.E.get("deep_drain", 1.0))      # G-2: the Deep drinks light
	if moth_swarm and lantern != "shut" and lantern != "out":
		rate *= T.OIL_MOTHS
	rate *= Conditions.oil_k()                           # G-3: drizzle
	if rate > 0.0:
		use_oil(rate * delta)
	clock = minf(1.0, clock + delta / T.NIGHT_LENGTH)
	if clock >= 1.0:
		ended = "dawn"
		_dawn_penalty()
		dawn.emit()


func use_oil(amount: float, why := "") -> void:
	if lantern == "out":
		return
	oil = maxf(0.0, oil - amount)
	if why != "":
		losses.append(why)
	oil_changed.emit()
	if oil <= 0.0:
		lantern = "out"
		lantern_died.emit()


func add_oil(amount: float) -> void:
	oil = minf(1.0, oil + amount)
	if lantern == "out" and oil > 0.0:
		lantern = "dim"
	oil_changed.emit()


func set_lantern(state: String) -> void:
	if lantern == "out":
		return
	lantern = state


func add_item(id: String, area: String, q: float = 1.0) -> void:
	items.append({"id": id, "area": area, "q": clampf(q, 0.1, 1.0)})
	_rebuild()


func take_items(n: int, why: String) -> Array:
	"""Removes n random items (a hit knocks them loose; the Gloamjaw takes them). Returns what was taken."""
	var out: Array = []
	for i in mini(n, items.size()):
		out.append(items.pop_at(randi() % items.size()))
	if not out.is_empty():
		losses.append("%s (%d item%s)" % [why, out.size(), "" if out.size() == 1 else "s"])
	_rebuild()
	return out


func _dawn_penalty() -> void:
	var n := items.size() / 3
	for i in n:
		var it: Dictionary = items[items.size() - 1 - i]
		it["q"] = maxf(0.1, float(it["q"]) - T.DAWN_PENALTY)
	if n > 0:
		losses.append("Swept home at dawn: the freshest %d item%s bruised" % [n, "" if n == 1 else "s"])


func _rebuild() -> void:
	basket.clear()
	for it in items:
		basket[it["id"]] = int(basket.get(it["id"], 0)) + 1
	basket_changed.emit()


func total() -> int:
	return items.size()


func capacity() -> int:
	return int(Progress.gear_value("basket"))


func basket_full() -> bool:
	return items.size() >= capacity()


func has_shutter() -> bool:
	return int(Progress.gear.get("shutter", 0)) > 0


func add_material(id: String) -> void:
	found[id] = int(found.get(id, 0)) + 1
	basket_changed.emit()


func light_radius() -> float:
	return float(T.LIGHT_R[lantern]) * Conditions.light_k()     # G-3: fog shortens how far your light carries
