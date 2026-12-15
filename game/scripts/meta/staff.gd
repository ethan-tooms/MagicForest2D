class_name Staff
extends RefCounted
## G-4 §6 (D-076): help at the stall. The rules live here (who's on the board, hiring, wages, growth); the walking,
## order-taking and cooking AI is MarketStaff, one per hired helper, built by the market each evening.
##
## The board opens when Ivette has arrived (Act 2) AND you own 6 seats OR the simmer pot. Three folk candidates a
## week (cook or server), plus any spirit regular who has ever reached 3 hearts (server only: spirits can't make fire).
## Up to 2 hired. Wages are paid only on nights the stall opens; each evening worked raises skill a little, to a cap.

static func S() -> Dictionary:
	return Progress.E["staff"]


static func board_open() -> bool:
	return Progress.flag("met_ivette") and (Progress.gear_value("awning") >= 6.0 or int(Progress.gear.get("pot", 0)) > 0)


static func week() -> int:
	return (Progress.day - 1) / 7


static func wage_for(c: Dictionary) -> int:
	var k := (float(c["speed"]) + float(c["skill"]) + float(c["charm"])) / 3.0
	return int(round(lerpf(float(S()["wage_min"]), float(S()["wage_max"]), clampf(k, 0.0, 1.0))))


static func candidates() -> Array:
	"""This week's board: deterministic from the world seed and the week, so reopening the board shows the same
	people. Hired and fired candidates aren't listed again."""
	var out: Array = []
	var taken: Array = Progress.staff.map(func(h): return String(h["id"]))
	for who in ["pim", "toad", "warden"]:
		if Progress.kin_reached(who, 3) and not "spirit_" + who in taken and not "spirit_" + who in Progress.fired:
			var sp: Dictionary = S()["spirits"][who]
			var c := {"id": "spirit_" + who, "name": {"pim": "Pim", "toad": "A Tallowtoad", "warden": "The Warden"}[who],
				"kind": who, "role": "server", "speed": float(sp["speed"]), "skill": float(sp["skill"]),
				"charm": float(sp["charm"]), "trait": String(sp["note"]), "nights": 0}
			c["wage"] = wage_for(c)
			out.append(c)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("staff:%d:%d" % [Progress.world_seed, week()])
	var names: Array = S()["first_names"]
	var traits: Array = S()["traits"]
	for i in int(S()["candidates_per_week"]):
		var c := {"id": "folk_%d_%d" % [week(), i], "kind": "folk",
			"name": String(names[rng.randi() % names.size()]),
			"role": "cook" if rng.randf() < 0.45 else "server",
			"speed": snappedf(rng.randf_range(0.25, 0.75), 0.05), "skill": snappedf(rng.randf_range(0.25, 0.7), 0.05),
			"charm": snappedf(rng.randf_range(0.2, 0.75), 0.05), "nights": 0}
		var t: Array = traits[rng.randi() % traits.size()]
		c["trait"] = String(t[0])
		c[String(t[1])] = clampf(float(c[String(t[1])]) + float(t[2]), 0.1, 0.95)
		c["wage"] = wage_for(c)
		if not String(c["id"]) in taken and not String(c["id"]) in Progress.fired:
			out.append(c)
	return out


static func can_hire() -> bool:
	return Progress.staff.size() < int(S()["max_hired"])


static func hire(c: Dictionary) -> bool:
	if not can_hire() or not board_open():
		return false
	if Progress.staff.any(func(h): return String(h["id"]) == String(c["id"])):
		return false
	Progress.staff.append(c.duplicate())
	Progress.save_game()
	Progress.changed.emit()
	return true


static func fire(id: String) -> void:
	for h in Progress.staff.duplicate():
		if String(h["id"]) == id:
			Progress.staff.erase(h)
			Progress.fired.append(id)
	Progress.save_game()
	Progress.changed.emit()


static func wages_tonight() -> int:
	var w := 0
	for h in Progress.staff:
		w += int(h["wage"])
	return w


static func end_evening() -> void:
	"""After a night the stall opened: everyone worked, everyone grew a little (wages are paid by the market)."""
	for h in Progress.staff:
		h["nights"] = int(h.get("nights", 0)) + 1
		h["skill"] = minf(float(S()["skill_cap"]), float(h["skill"]) + float(S()["skill_growth"]))
