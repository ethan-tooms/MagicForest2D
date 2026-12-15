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
# G-3
var world_seed := 0                  # rolls the weather (Conditions) so a reload never rerolls
var flags := {}                      # story/milestone flags: name -> true
var almanac := {}                    # "creature:behaviour" -> sketches; "place:<area>" -> 1
var notes: Array = []                # Odile's notes found (ids)
var said: Array = []                 # dialogue lines marked once, already said
var requests: Array = []             # Ivette's open requests [{id, kind, ...}]
var studies_done: Array = []
var research: Array = []             # unlocked by studies: "false_lights", ...
var ivette_trust := 0
var requests_day := 0                # the day the desk was last restocked
var kinship := {}                    # G-4 (D-075): regular -> hearts 0..5 (float)
var staff: Array = []                # G-4 (D-076): hired helpers [{id, name, kind, role, speed, skill, charm, wage, nights, trait}]
var fired: Array = []                # candidate ids let go (they don't reapply)
var vessa := {}                      # G-4 §7 (D-077): Vessa's state (see Vessa); {} = not arrived
var pending_say: Array = []          # lines to play at home after the market ([{speaker, text}]): heart lines and scenes


func _ready() -> void:
	E = JSON.parse_string(FileAccess.get_file_as_string("res://data/economy.json"))
	var fixture := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--fixture="):
			fixture = a.get_slice("=", 1)
	if fixture != "":
		SAVE_PATH = Fixtures.path_for(fixture)           # G-4: a fixture saves only to its own file, rebuilt each launch
		if Fixtures.build(fixture):
			return
	if "--playtest-staff" in OS.get_cmdline_user_args():
		SAVE_PATH = "user://playtest_staff.json"         # the owner's real save is never touched
	if "--fresh-save" in OS.get_cmdline_user_args() or not load_game():
		reset()
		if "--playtest-staff" in OS.get_cmdline_user_args():
			_playtest_staff_setup()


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
	world_seed = randi()
	flags = {}
	almanac = {}
	notes = []
	said = []
	requests = []
	studies_done = []
	research = []
	ivette_trust = 0
	requests_day = 0
	kinship = {}
	staff = []
	fired = []
	vessa = {}
	pending_say = []
	changed.emit()


# ------------------------------------------------------------------ G-3: flags, the Almanac
func flag(name: String) -> bool:
	return bool(flags.get(name, false))


func set_flag(name: String, on := true) -> void:
	if on:
		if name == "met_ivette" and not flag(name):
			Vessa.note_ivette()                  # D-077: Vessa's calendar anchor is the day Ivette arrives
		flags[name] = true
	else:
		flags.erase(name)


const SKETCHES_PER := 3                  # sketches to complete one behaviour


func add_sketch(creature: String, behaviour: String) -> int:
	"""One more sketch of a behaviour. Returns the new count (capped at SKETCHES_PER)."""
	var k := "%s:%s" % [creature, behaviour]
	almanac[k] = mini(SKETCHES_PER, int(almanac.get(k, 0)) + 1)
	return int(almanac[k])


func sketches(creature: String, behaviour: String) -> int:
	return int(almanac.get("%s:%s" % [creature, behaviour], 0))


func lock_reason(line: String) -> String:
	"""D-061: some gear needs Ivette's research before Brannoch will sell it."""
	if line == "lens" and int(gear.get("lens", 0)) == 0 and not "false_lights" in research:
		return "Brannoch: \"Ask the scholar about false lights first.\""
	return ""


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
	if not can_afford(cost) or lock_reason(line) != "":
		return false
	coins -= int(cost["price"])
	for m in cost.get("mat", {}):
		materials[m] = int(materials[m]) - int(cost["mat"][m])
	gear[line] = int(gear.get(line, 0)) + 1
	teach_possible()
	_save_changed()
	return true


func teach_possible() -> Array:
	"""G-4: recipes whose ingredients you've seen and whose gear you own (the pot), taught at once."""
	var taught: Array = []
	for r in E["recipe_order"]:
		if r in recipes_known:
			continue
		var ok: bool = recipe(r).get("gear", "") == "" or int(gear.get(recipe(r)["gear"], 0)) > 0
		for ing in recipe(r)["needs"]:
			if not ing in seen:
				ok = false
		if ok:
			recipes_known.append(r)
			taught.append(r)
	return taught


func hearts(who: String) -> float:
	return float(kinship.get(who, 0.0))


func add_kinship(who: String, d: float) -> int:
	"""Returns the new whole-heart count if it just crossed one for the FIRST time ever, else -1. Unlocks are
	one-time and never taken back: a heart lost to a walk-out and regained doesn't repeat its line or reward."""
	var before := int(floor(hearts(who)))
	kinship[who] = clampf(hearts(who) + d, 0.0, 5.0)
	var after := int(floor(hearts(who)))
	var first := -1
	for h in range(before + 1, after + 1):
		if not flag("kin_%s_%d" % [who, h]):
			set_flag("kin_%s_%d" % [who, h])
			_kin_reward(who, h)
			first = h
	return first


func kin_reached(who: String, h: int) -> bool:
	"""Has this regular ever reached h hearts (unlocks stay unlocked)."""
	return flag("kin_%s_%d" % [who, h])


func _kin_reward(who: String, h: int) -> void:
	"""D-075 unlocks: 1 their Almanac page, 2 more visits, 3 hireable as a server, 4 a lore scene, 5 a gift."""
	pending_say.append_array(Dialogue.pick("kin_%s_%d" % [who, h]))
	match h:
		4:
			pending_say.append_array(Dialogue.pick("kin_scene_" + who))
		5:
			match who:
				"pim": set_flag("pact_song_pim")                     # a piece of the Pact song (story hook)
				"toad": materials["tallow"] = int(materials.get("tallow", 0)) + 3
				"warden":
					for i in 4:
						pantry.append({"id": "warden_moss", "area": "market", "q": 1.0, "age": 0})
					if not "warden_moss" in seen:
						seen.append("warden_moss")
					teach_possible()


func _playtest_staff_setup() -> void:
	"""G-4 playtest (owner): a mid-game save with the Help Wanted board open. Day 12, Ivette has arrived, 6 seats,
	2 burners, a tray for 2, the simmer pot, a stocked pantry, and Pim at 3 hearts so Pim can be hired too."""
	day = 12
	coins = 600
	reputation = 0.6
	set_flag("met_ivette")
	set_flag("act3")
	gear["awning"] = 1
	gear["burners"] = 1
	gear["tray"] = 1
	gear["pot"] = 1
	for g in ["glowcap", "fen_pearl_rice", "thornberry", "moonroot_sap", "warden_moss"]:
		seen.append(g)
	var stock := {"glowcap": 16, "fen_pearl_rice": 16, "thornberry": 12, "moonroot_sap": 6, "warden_moss": 6}
	for g in stock:
		for i in int(stock[g]):
			pantry.append({"id": g, "area": "playtest", "q": 0.9, "age": 0})
	teach_possible()
	add_kinship("pim", 3.2)
	add_kinship("toad", 1.4)
	pending_say.clear()
	save_game()


func take_pending_say() -> Array:
	var out := pending_say.duplicate()
	pending_say.clear()
	return out


func total_hearts() -> float:
	var t := 0.0
	for k in kinship:
		t += float(kinship[k])
	return t


# ------------------------------------------------------------------ recipes and mastery
func recipe(id: String) -> Dictionary:
	return E["recipes"][id]


func recipe_tags(id: String) -> Array:
	"""D-065: tastes from the ingredients, changed by the technique. Grilling burns off glow and bitterness and adds
	smoke; steaming keeps them and adds warmth."""
	var t: Array = []
	for ing in recipe(id)["needs"]:
		for g in E["ingredients"][ing].get("tags", []):
			if not g in t:
				t.append(g)
	if recipe(id)["tech"] == "grill":
		t.erase("glowing")
		t.erase("bitter")
		t.append("smoky")
	elif not "warm" in t:
		t.append("warm")                       # steaming and simmering keep every taste and add warmth
	return t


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
		var ok: bool = recipe(r).get("gear", "") == "" or int(gear.get(recipe(r)["gear"], 0)) > 0    # G-4: pot recipes need the pot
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
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--fixture=") and not SAVE_PATH.begins_with("user://fixture_"):
			return                                       # a fixture must never write the player's save
	var d := {"v": 1, "day": day, "coins": coins, "reputation": reputation, "gear": gear, "recipes_known": recipes_known,
		"mastery": mastery, "served": served, "pantry": pantry, "materials": materials, "seen": seen,
		"stall_opened_today": stall_opened_today, "world_seed": world_seed, "flags": flags, "almanac": almanac,
		"notes": notes, "said": said, "requests": requests, "studies_done": studies_done, "research": research,
		"ivette_trust": ivette_trust, "requests_day": requests_day, "kinship": kinship,
		"staff": staff, "fired": fired, "pending_say": pending_say, "vessa": vessa}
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
	world_seed = int(d.get("world_seed", world_seed))     # G-3 fields: old saves load with defaults
	flags = d.get("flags", {})
	for k in d.get("almanac", {}):
		almanac[k] = int(d["almanac"][k])
	notes = d.get("notes", [])
	said = d.get("said", [])
	requests = d.get("requests", [])
	studies_done = d.get("studies_done", [])
	research = d.get("research", [])
	ivette_trust = int(d.get("ivette_trust", 0))
	requests_day = int(d.get("requests_day", 0))
	for k in d.get("kinship", {}):
		kinship[k] = float(d["kinship"][k])
	staff = d.get("staff", [])                         # G-4 fields: older saves load with no staff and no hearts
	for h in staff:
		h["wage"] = int(h.get("wage", 10))                 # JSON numbers come back as floats
		h["nights"] = int(h.get("nights", 0))
	fired = d.get("fired", [])
	pending_say = d.get("pending_say", [])
	vessa = d.get("vessa", {})
	for k in ["anchor", "arrived_day", "next_contest", "rep_weeks", "trust", "wins", "losses", "contests"]:
		if vessa.has(k):
			vessa[k] = int(vessa[k])                   # JSON numbers come back as floats
	if vessa.has("resolved"):
		vessa["resolved"] = vessa["resolved"].map(func(x): return int(x))
	changed.emit()
	return true
