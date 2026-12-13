class_name Ivette
## G-3 (D-061): Ivette's field requests. Studies are hand-written and one-off (res://data/research.json, in order,
## each needing a story flag); errands are generated (bring N of an ingredient at quality Q, or a material) and pay
## about 1.3x what the stall would. Up to 3 open at once (at most 2 studies). Restocked once a day.

static var R := {}


static func data() -> Dictionary:
	if R.is_empty():
		R = JSON.parse_string(FileAccess.get_file_as_string("res://data/research.json"))
	return R


static func study(id: String) -> Dictionary:
	for s in data()["studies"]:
		if s["id"] == id:
			return s
	return {}


static func _open_ids() -> Array:
	return Progress.requests.map(func(r): return String(r["id"]))


static func _baseline(s: Dictionary) -> Dictionary:
	var r := {"id": s["id"], "kind": s["kind"], "target": s["target"], "text": s["text"], "coins": int(s["coins"]),
		"study": true}
	match String(s["kind"]):
		"sketch":
			var p := String(s["target"]).split(":")
			r["base"] = Progress.sketches(p[0], p[1])
		"note":
			r["base"] = Progress.notes.size()
	return r


static func restock(force := false) -> void:
	"""Fill the desk to 3: studies first (in order, those whose flag is met), then errands."""
	if not Progress.flag("met_ivette"):
		return
	if Progress.requests_day == Progress.day and not force:
		return
	Progress.requests_day = Progress.day
	var open := _open_ids()
	var n_study := Progress.requests.filter(func(r): return r.get("study", false)).size()
	for s in data()["studies"]:
		if Progress.requests.size() >= int(data()["slots"]) or n_study >= int(data()["study_slots"]):
			break
		if String(s["id"]) in Progress.studies_done or String(s["id"]) in open:
			continue
		if not Progress.flag(String(s["needs"])):
			continue
		Progress.requests.append(_baseline(s))
		n_study += 1
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([Progress.world_seed, Progress.day, "errand"])
	while Progress.requests.size() < int(data()["slots"]):
		var e := _errand(rng)
		if e.is_empty():
			break
		Progress.requests.append(e)


static func _errand(rng: RandomNumberGenerator) -> Dictionary:
	var pool: Array = Progress.seen.duplicate()
	if pool.is_empty():
		pool = ["glowcap"]
	var id := String(pool[rng.randi() % pool.size()])
	var n := rng.randi_range(2, 4)
	var q: float = [0.5, 0.6, 0.7, 0.8][rng.randi() % 4]
	var dish_value := float(Progress.E["ingredients"][id]["raw"]) / float(Progress.E["raw_share"])
	var pay := int(round(n * dish_value * float(data()["errand_pay_k"]) * q))
	var name := String(Progress.E["ingredients"][id]["name"])
	return {"id": "e_%d_%d" % [Progress.day, rng.randi() % 100000], "kind": "deliver", "target": "%s:%d:%.2f" % [id, n, q],
		"text": "Errand: %d %s at %d%% or better." % [n, name, int(q * 100)], "coins": pay, "study": false}


static func _q_items(id: String, q: float) -> Array:
	return Progress.pantry.filter(func(it): return it["id"] == id and float(it["q"]) >= q - 0.001)


static func ready(r: Dictionary) -> bool:
	var t := String(r["target"])
	match String(r["kind"]):
		"sketch":
			var p := t.split(":")
			var have := Progress.sketches(p[0], p[1])
			return have > int(r.get("base", 0)) or int(r.get("base", 0)) >= Progress.SKETCHES_PER
		"deliver":
			var p := t.split(":")
			return _q_items(p[0], float(p[2])).size() >= int(p[1])
		"material":
			var p := t.split(":")
			return int(Progress.materials.get(p[0], 0)) >= int(p[1])
		"visit":
			return Progress.flag(t)
		"note":
			return Progress.notes.size() > int(r.get("base", 0))
	return false


static func complete(r: Dictionary) -> String:
	"""Hand it over: pays, raises trust, unlocks research. Returns the reward text."""
	if not ready(r):
		return ""
	var t := String(r["target"])
	match String(r["kind"]):
		"deliver":
			var p := t.split(":")
			var items := _q_items(p[0], float(p[2]))
			items.sort_custom(func(a, b): return float(a["q"]) < float(b["q"]))   # hand over the worst that still qualifies
			for i in int(p[1]):
				Progress.pantry.erase(items[i])
		"material":
			var p := t.split(":")
			Progress.materials[p[0]] = int(Progress.materials[p[0]]) - int(p[1])
	Progress.coins += int(r["coins"])
	var reward := "Here: %d coins" % int(r["coins"])
	if r.get("study", false):
		var s := study(String(r["id"]))
		Progress.studies_done.append(String(r["id"]))
		Progress.ivette_trust += int(s.get("trust", 1))
		var res = s.get("research", null)
		if res != null and not String(res) in Progress.research:
			Progress.research.append(String(res))
			reward += ". And " + String(data()["research"][res])
			if res == "warm_thorns":
				Progress.materials["thorn_wire"] = int(Progress.materials.get("thorn_wire", 0)) + 3
	Progress.requests.erase(r)
	Progress.save_game()
	Progress.changed.emit()
	return reward


static func decline(r: Dictionary) -> void:
	"""Turned down: gone; a new one comes tomorrow."""
	Progress.requests.erase(r)
	Progress.save_game()
