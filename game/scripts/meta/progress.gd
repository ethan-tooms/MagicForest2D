extends Node
## G-2: Progress (autoload). Everything that lasts between nights: day, coins, reputation, gear tiers, recipes known,
## mastery, dishes served, the pantry (leftover ingredients with quality), materials. Saved to user://save.json.
## The numbers live in res://data/economy.json (shared with tools/sim/economy_sim.py).

signal changed

var SAVE_PATH := "user://save.json"         # probes point this elsewhere

var E: Dictionary                    # economy.json
var day := 1
var coins := 0
var reputation := 0.3
var gear := {}                       # line -> tier (0 = starting kit)
var recipes_known: Array = []
var mastery := {}                    # recipe -> level 0..5
var served := {}                     # recipe -> dishes served (all time)
var pantry: Array = []               # [{id, area, q}]
var materials := {}                  # id -> count
var seen: Array = []                 # ingredient ids ever brought home
var stall_opened_today := false
var save_enabled := true             # probes turn this off


func _ready() -> void:
	E = JSON.parse_string(FileAccess.get_file_as_string("res://data/economy.json"))
	if "--fresh-save" in OS.get_cmdline_user_args() or not load_game():
		reset()


func reset() -> void:
	day = 1
	coins = 0
	reputation = float(E["market"]["rep_start"])
	gear = {}
	for g in E["gear_order"]:
		gear[g] = 0
	recipes_known = []
	for r in E["recipe_order"]:
		if E["recipes"][r].get("start", false):
			recipes_known.append(r)
	mastery = {}
	served = {}
	pantry = []
	materials = {}
	seen = []
	stall_opened_today = false
	changed.emit()


# ------------------------------------------------------------------ gear
func gear_value(line: String) -> float:
	var g: Dictionary = E["gear"][line]
	return float(g["values"][int(gear.get(line, 0))])


func next_tier(line: String) -> Dictionary:
	"""The next tier's {price, mat} or {} when maxed."""
	var g: Dictionary = E["gear"][line]
	var t := int(gear.get(line, 0))
	return g["tiers"][t] if t < g["tiers"].size() else {}


func can_afford(cost: Dictionary) -> bool:
	if cost.is_empty() or coins < int(cost["price"]):
		return false
	for m in cost.get("mat", {}):
		if int(materials.get(m, 0)) < int(cost["mat"][m]):
			return false
	return true


func buy(line: String) -> bool:
	var cost := next_tier(line)
	if not can_afford(cost):
		return false
	coins -= int(cost["price"])
	for m in cost.get("mat", {}):
		materials[m] = int(materials[m]) - int(cost["mat"][m])
	gear[line] = int(gear.get(line, 0)) + 1
	_save_changed()
	return true


# ------------------------------------------------------------------ recipes and mastery
func recipe(id: String) -> Dictionary:
	return E["recipes"][id]


func dish_price(id: String) -> float:
	return float(recipe(id)["price"]) * (1.0 + float(E["mastery"]["price_per_level"]) * int(mastery.get(id, 0)))


func mastery_cost(id: String) -> Dictionary:
	"""{price, ingredient, count, served_needed} for the next level, or {} at level 5."""
	var lv := int(mastery.get(id, 0))
	var M: Dictionary = E["mastery"]
	if lv >= M["served"].size():
		return {}
	var first: String = recipe(id)["needs"].keys()[0]
	return {"price": int(float(recipe(id)["price"]) * float(M["coins_x_price"][lv])), "ingredient": first,
		"count": int(M["ingredients"][lv]), "served_needed": int(M["served"][lv])}


func can_master(id: String) -> bool:
	var c := mastery_cost(id)
	return not c.is_empty() and coins >= int(c["price"]) and int(served.get(id, 0)) >= int(c["served_needed"]) \
		and pantry_count(String(c["ingredient"])) >= int(c["count"])


func master(id: String) -> bool:
	if not can_master(id):
		return false
	var c := mastery_cost(id)
	coins -= int(c["price"])
	take_from_pantry(String(c["ingredient"]), int(c["count"]))
	mastery[id] = int(mastery.get(id, 0)) + 1
	_save_changed()
	return true


func servings(id: String, avail := {}) -> int:
	"""How many of this dish the pantry (or a given count dict) can make."""
	var counts := avail if not avail.is_empty() else pantry_counts()
	var n := 999
	var needs: Dictionary = recipe(id)["needs"]
	for ing in needs:
		n = mini(n, int(counts.get(ing, 0)) / int(needs[ing]))
	return n


# ------------------------------------------------------------------ pantry
func pantry_counts() -> Dictionary:
	var c := {}
	for it in pantry:
		c[it["id"]] = int(c.get(it["id"], 0)) + 1
	return c


func pantry_count(id: String) -> int:
	return int(pantry_counts().get(id, 0))


func take_from_pantry(id: String, n: int) -> Array:
	"""Takes the n best-quality items of this ingredient."""
	var mine: Array = pantry.filter(func(it): return it["id"] == id)
	mine.sort_custom(func(a, b): return float(a["q"]) > float(b["q"]))
	var out: Array = mine.slice(0, n)
	for it in out:
		pantry.erase(it)
	changed.emit()
	return out


func give_back(items: Array) -> void:
	pantry.append_array(items)
	changed.emit()


func raw_price(id: String, q: float) -> int:
	return maxi(1, int(round(float(E["ingredients"][id]["raw"]) * q)))


func sell_raw(id: String) -> int:
	var got := 0
	for it in pantry.filter(func(x): return x["id"] == id):
		got += raw_price(id, float(it["q"]))
		pantry.erase(it)
	coins += got
	_save_changed()
	return got


# ------------------------------------------------------------------ the day
func end_night(items: Array, found: Dictionary) -> Array:
	"""Coming home: a day passes (leftovers lose freshness, the stall can open again), then the basket goes into the
	pantry and the materials into the pouch. Returns the recipes newly taught."""
	var keep: Array = []
	for it in pantry:
		it["q"] = float(it["q"]) - float(E["spoil_per_day"])
		if float(it["q"]) >= 0.1:
			keep.append(it)
	pantry = keep
	day += 1
	stall_opened_today = false
	for it in items:
		pantry.append(it.duplicate())
		if not it["id"] in seen:
			seen.append(it["id"])
	for m in found:
		materials[m] = int(materials.get(m, 0)) + int(found[m])
	var taught: Array = []
	for r in E["recipe_order"]:
		if r in recipes_known:
			continue
		var ok := true
		for ing in recipe(r)["needs"]:
			if not ing in seen:
				ok = false
		if ok:
			recipes_known.append(r)
			taught.append(r)
	_save_changed()
	return taught


func set_out() -> void:
	"""Leaving for tonight's forest (the day itself ends when you come home)."""
	save_game()


func _save_changed() -> void:
	changed.emit()
	save_game()


# ------------------------------------------------------------------ save / load
func save_game() -> void:
	if not save_enabled:
		return
	var d := {"v": 1, "day": day, "coins": coins, "reputation": reputation, "gear": gear, "recipes_known": recipes_known,
		"mastery": mastery, "served": served, "pantry": pantry, "materials": materials, "seen": seen,
		"stall_opened_today": stall_opened_today}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d))


func load_game() -> bool:
	if not FileAccess.file_exists(SAVE_PATH):
		return false
	var d = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
	if typeof(d) != TYPE_DICTIONARY:
		return false
	reset()
	day = int(d.get("day", 1))
	coins = int(d.get("coins", 0))
	reputation = float(d.get("reputation", reputation))
	for k in d.get("gear", {}):
		gear[k] = int(d["gear"][k])
	recipes_known = d.get("recipes_known", recipes_known)
	for k in d.get("mastery", {}):
		mastery[k] = int(d["mastery"][k])
	for k in d.get("served", {}):
		served[k] = int(d["served"][k])
	pantry = d.get("pantry", [])
	for k in d.get("materials", {}):
		materials[k] = int(d["materials"][k])
	seen = d.get("seen", [])
	stall_opened_today = bool(d.get("stall_opened_today", false))
	changed.emit()
	return true
