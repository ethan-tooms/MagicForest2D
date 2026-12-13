class_name Dialogue
## G-3 (D-064): every line of dialogue lives in res://data/dialogue.json. A line has a trigger, a speaker, text (one line
## or several), and conditions; `pick(trigger)` returns the lines to say, best priority first, weighted random within it.
## Lines marked "once" are remembered in Progress.said. Scenes are fixed sequences that set flags when they finish.
##
## Conditions (all optional): day [min, max], flag / not_flag (name or list), moon, weather (name or list),
## served_none, seen (ingredient), trust_min, chance (0..1).

const PATH := "res://data/dialogue.json"
static var _d := {}


static func data() -> Dictionary:
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	return _d


static func speaker(id: String) -> Dictionary:
	return data()["speakers"].get(id, {"name": id.capitalize(), "portrait": ""})


static func _list(v) -> Array:
	return v if v is Array else [v]


static func _ok(when: Dictionary) -> bool:
	if when.has("day"):
		var r: Array = when["day"]
		if Progress.day < int(r[0]) or (r.size() > 1 and int(r[1]) >= 0 and Progress.day > int(r[1])):
			return false
	for f in _list(when.get("flag", [])):
		if not Progress.flag(String(f)):
			return false
	for f in _list(when.get("not_flag", [])):
		if Progress.flag(String(f)):
			return false
	if when.has("moon") and not Conditions.moon(Progress.day) in _list(when["moon"]):
		return false
	if when.has("weather") and not Conditions.weather(Progress.day) in _list(when["weather"]):
		return false
	if when.get("served_none", false) and not Progress.served.is_empty():
		return false
	if when.has("seen") and not String(when["seen"]) in Progress.seen:
		return false
	if when.has("trust_min") and Progress.ivette_trust < int(when["trust_min"]):
		return false
	if when.has("chance") and randf() > float(when["chance"]):
		return false
	return true


static func _fill(t: String, ctx: Dictionary) -> String:
	for k in ctx:
		t = t.replace("{%s}" % k, str(ctx[k]))
	return t


static func pick(trigger: String, ctx := {}) -> Array:
	"""[{speaker, text}] for one chosen entry (several lines if its text is a list), or [] when nothing fits."""
	var cands: Array = []
	var best := -999
	for e in data()["lines"]:
		if String(e["trigger"]) != trigger:
			continue
		if e.get("once", false) and String(e["id"]) in Progress.said:
			continue
		if not _ok(e.get("when", {})):
			continue
		var pr := int(e.get("priority", 0))
		if pr > best:
			best = pr
			cands = []
		if pr == best:
			cands.append(e)
	if cands.is_empty():
		return []
	var total := 0.0
	for e in cands:
		total += float(e.get("weight", 1.0))
	var r := randf() * total
	var chosen: Dictionary = cands[0]
	for e in cands:
		r -= float(e.get("weight", 1.0))
		if r <= 0.0:
			chosen = e
			break
	if chosen.get("once", false):
		Progress.said.append(String(chosen["id"]))
	for f in _list(chosen.get("set", [])):
		Progress.set_flag(String(f))
	var out: Array = []
	for t in _list(chosen["text"]):
		out.append({"speaker": String(chosen.get("speaker", "brannoch")), "text": _fill(String(t), ctx)})
	return out


static func scene(id: String, ctx := {}) -> Array:
	var sc: Dictionary = data()["scenes"][id]
	for f in _list(sc.get("set", [])):
		Progress.set_flag(String(f))
	var out: Array = []
	for ln in sc["lines"]:
		out.append({"speaker": String(ln[0]), "text": _fill(String(ln[1]), ctx)})
	return out


static func margin(key: String) -> String:
	return String(data()["margins"].get(key, ""))


static func note(id: String) -> Dictionary:
	return data()["notes"].get(id, {})
