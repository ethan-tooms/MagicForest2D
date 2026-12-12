class_name ClearingLayout
extends RefCounted
## G-1 / B10 R-3: builds a clearing's layout from the night seed (placeholder until the real clearing art exists).
## Follows the environment rules (ENVIRONMENT_AND_CREATURE_PRINCIPLES.md): one landmark, paths from every exit to the
## heart, props in clusters (never an even scatter), placement by ecology (each ingredient grows where it would).
## Coordinates: world px, origin = the clearing's heart, y down; the walkable floor is a squashed ellipse (iso).

const SLOT_ANGLE := {"e": 0.0, "se": 45.0, "s": 90.0, "sw": 135.0, "w": 180.0, "nw": 225.0, "n": 270.0, "ne": 315.0}

# per area: ground colours, what grows, the ingredient and where it grows
const RECIPES := {
	"hollow": {"ground": Color("#3c4a3c"), "ground2": Color("#2e3c32"), "path": Color("#5a5a48"), "wall": Color("#16201e"),
		"props": [["tree", 7, 40.0, 56.0], ["rock", 4, 22.0, 34.0], ["fern", 6, 18.0, 26.0]],
		"ingredient": "glowcap", "grows_by": "tree", "foliage": 4},
	"fen": {"ground": Color("#34443c"), "ground2": Color("#28382f"), "path": Color("#50584a"), "wall": Color("#121c1c"),
		"props": [["stilt_tree", 4, 36.0, 48.0], ["hummock", 5, 22.0, 32.0], ["reeds", 7, 22.0, 30.0]],
		"ingredient": "fen_pearl_rice", "grows_by": "water", "foliage": 5, "water": 3},
	"thorn": {"ground": Color("#4a3a30"), "ground2": Color("#3a2c26"), "path": Color("#6a5444"), "wall": Color("#1c1418"),
		"props": [["thicket", 9, 52.0, 80.0], ["thorn_tree", 3, 36.0, 46.0], ["shrub", 5, 20.0, 28.0]],
		"ingredient": "thornberry", "grows_by": "thicket", "foliage": 3},
	"deep": {"ground": Color("#4a4a5e"), "ground2": Color("#3a3a50"), "path": Color("#68667c"), "wall": Color("#10101c"),
		"props": [["root", 7, 46.0, 72.0], ["column", 3, 34.0, 44.0], ["silver_fern", 6, 18.0, 26.0]],
		"ingredient": "moonroot_sap", "grows_by": "root", "foliage": 3},
}

const LANDMARK := {"hollow_arch": "root_arch", "hollow_glowcap": "mushroom_tree", "fen_1": "drowned_willow",
	"fen_2": "moon_pool", "thorn_1": "antler_stone", "thorn_2": "glade", "waystone": "waystone", "deep_1": "moonroot"}


static func build(id: String, night_seed: int) -> Dictionary:
	var n := RunGraph.node(id)
	var area := String(n["area"])
	var rec: Dictionary = RECIPES[area]
	var rng := RandomNumberGenerator.new()
	rng.seed = RunGraph.clearing_seed(night_seed, id)
	var L := {"id": id, "area": area, "kind": n["kind"], "title": n["title"], "recipe": rec,
		"rx": rng.randf_range(820.0, 980.0), "ry": rng.randf_range(470.0, 540.0)}
	L["boundary"] = _boundary(L["rx"], L["ry"], rng)
	# exits (and the entry, which is an exit you came in by)
	var exits := {}
	var slots: Array = [n["entry"]]
	for s in n["exits"]:
		slots.append(s)
	for s in slots:
		var p := edge_point(L, String(s))
		var e := {"slot": s, "pos": p, "dir": p.normalized()}
		if n["exits"].has(s):
			e["to"] = n["exits"][s][0]
			e["to_slot"] = n["exits"][s][1]
		exits[s] = e
	L["exits"] = exits
	L["entry"] = n["entry"]
	# paths: each exit to the heart, gently curved
	var paths: Array = []
	for s in exits:
		var a: Vector2 = exits[s]["pos"]
		var mid := a * 0.5 + a.orthogonal().normalized() * rng.randf_range(-90.0, 90.0)
		var pts := PackedVector2Array()
		for i in 13:
			var t := i / 12.0
			pts.append(a.lerp(mid, t).lerp(mid.lerp(Vector2.ZERO, t), t))
		paths.append(pts)
	L["paths"] = paths
	# landmark at the heart, a little off-centre so the paths meet beside it
	var lk := String(LANDMARK.get(id, ""))
	L["landmark"] = {"kind": lk, "pos": Vector2(rng.randf_range(-60.0, 60.0), rng.randf_range(-90.0, -40.0))}
	# water first (it shapes everything else in the fen; a moonpool in the deep and fen_2)
	var water: Array = []
	var nw := int(rec.get("water", 0)) + (1 if lk in ["moon_pool", "moonroot"] else 0)
	for i in nw:
		var c := Vector2.ZERO if (i == 0 and lk in ["moon_pool", "moonroot"]) else _free_spot(L, rng, [], 0.7, 120.0)
		if lk == "moonroot" and i == 0:
			c = L["landmark"]["pos"] + Vector2(0, 110)
		water.append(_blob(c, rng.randf_range(130.0, 230.0), rng.randf_range(70.0, 120.0), rng))
	L["water"] = water
	# props in clusters
	var placed: Array = []
	for pr in rec["props"]:
		var kind := String(pr[0])
		var count := int(pr[1])
		var clusters := maxi(1, count / 3)
		var centres: Array = []
		for c in clusters:
			centres.append(_free_spot(L, rng, placed, 0.85, 150.0))
		for k in count:
			var cc: Vector2 = centres[k % clusters]
			for tries in 30:
				var p := cc + Vector2(rng.randf_range(-170.0, 170.0), rng.randf_range(-100.0, 100.0))
				var r := rng.randf_range(float(pr[2]), float(pr[3]))
				if _ok(L, p, r, placed, 0.9):
					placed.append({"kind": kind, "pos": p, "r": r})
					break
	L["props"] = placed
	# the dark wall beyond the edge: big trees / thickets / roots in the area's kind
	var wall: Array = []
	var wk := {"hollow": "tree", "fen": "stilt_tree", "thorn": "thicket", "deep": "root"}[area] as String
	for i in 46:
		var a := TAU * i / 46.0 + rng.randf_range(-0.04, 0.04)
		var near_exit := false
		for s in exits:
			var ea := deg_to_rad(float(SLOT_ANGLE[s]))
			if absf(angle_difference(a, ea)) < 0.16:
				near_exit = true
		if near_exit:
			continue
		var k := rng.randf_range(1.06, 1.22)
		var kind := wk
		var r := rng.randf_range(60.0, 95.0)
		if sin(a) > 0.25:   # the near (bottom) edge stays low so it never hides the play area (iso convention)
			kind = {"hollow": "rock", "fen": "reeds", "thorn": "shrub", "deep": "silver_fern"}[area]
			r *= 0.6
		wall.append({"kind": kind, "pos": Vector2(cos(a) * L["rx"] * k, sin(a) * L["ry"] * k), "r": r})
	L["wall"] = wall
	# hiding foliage, beside the paths (where you'd want it)
	var foliage: Array = []
	for i in int(rec["foliage"]):
		var pth: PackedVector2Array = paths[rng.randi() % paths.size()]
		var q: Vector2 = pth[rng.randi_range(3, 9)]
		var side := q.orthogonal().normalized() * rng.randf_range(80.0, 120.0) * (1.0 if rng.randf() < 0.5 else -1.0)
		if _ok(L, q + side, 44.0, placed, 0.9, false):
			foliage.append({"pos": q + side, "r": 46.0})
	L["foliage"] = foliage
	# ingredient spots by ecology: ~6 candidates, 3-4 used tonight
	var cands: Array = []
	var by := String(rec["grows_by"])
	for i in 40:
		var p := Vector2.ZERO
		if by == "water" and not water.is_empty():
			var poly: PackedVector2Array = water[rng.randi() % water.size()]
			p = poly[rng.randi() % poly.size()] * 1.0
		else:
			var hosts := placed.filter(func(d): return d["kind"] == by or (by == "tree" and d["kind"] == "fern"))
			if hosts.is_empty():
				hosts = placed
			var h: Dictionary = hosts[rng.randi() % hosts.size()]
			p = h["pos"] + Vector2.from_angle(rng.randf() * TAU) * (float(h["r"]) + 34.0) * Vector2(1.0, 0.6)
		if _inside(L, p, 0.88) and cands.all(func(c): return c.distance_to(p) > 140.0) and _clear_of(p, placed, 18.0):
			cands.append(p)
		if cands.size() >= 6:
			break
	cands.shuffle()
	var used: Array = []
	var want := rng.randi_range(3, 4) if n["kind"] == "forage" else (1 if n["kind"] == "start" else 0)
	for i in mini(want, cands.size()):
		used.append({"id": rec["ingredient"], "pos": cands[i]})
	L["spawns"] = used
	return L


static func edge_point(L: Dictionary, slot: String) -> Vector2:
	var a := deg_to_rad(float(SLOT_ANGLE[slot]))
	return Vector2(cos(a) * L["rx"], sin(a) * L["ry"])


static func _boundary(rx: float, ry: float, rng: RandomNumberGenerator) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var ph := rng.randf() * TAU
	for i in 72:
		var a := TAU * i / 72.0
		var k := 1.0 + 0.05 * sin(a * 3.0 + ph) + 0.03 * sin(a * 7.0 + ph * 2.0)
		pts.append(Vector2(cos(a) * rx * k, sin(a) * ry * k))
	return pts


static func _blob(c: Vector2, rx: float, ry: float, rng: RandomNumberGenerator) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var ph := rng.randf() * TAU
	for i in 28:
		var a := TAU * i / 28.0
		var k := 1.0 + 0.16 * sin(a * 3.0 + ph) + 0.08 * sin(a * 5.0 + ph * 1.7)
		pts.append(c + Vector2(cos(a) * rx * k, sin(a) * ry * k))
	return pts


static func _inside(L: Dictionary, p: Vector2, k: float) -> bool:
	return (p.x / (L["rx"] * k)) ** 2 + (p.y / (L["ry"] * k)) ** 2 < 1.0


static func _clear_of(p: Vector2, placed: Array, r: float) -> bool:
	for d in placed:
		if p.distance_to(d["pos"]) < float(d["r"]) * 0.8 + r:
			return false
	return true


static func _near_path(L: Dictionary, p: Vector2, gap: float) -> bool:
	for pth: PackedVector2Array in L.get("paths", []):
		for i in pth.size() - 1:
			if Geometry2D.get_closest_point_to_segment(p, pth[i], pth[i + 1]).distance_to(p) < gap:
				return true
	return false


static func _ok(L: Dictionary, p: Vector2, r: float, placed: Array, k: float, keep_heart := true) -> bool:
	if not _inside(L, p, k):
		return false
	if keep_heart and p.distance_to(L["landmark"]["pos"]) < 200.0 + r:
		return false
	if _near_path(L, p, 70.0 + r * 0.8):
		return false
	return _clear_of(p, placed, r)


static func _free_spot(L: Dictionary, rng: RandomNumberGenerator, placed: Array, k: float, r: float) -> Vector2:
	for tries in 80:
		var p := Vector2(rng.randf_range(-L["rx"], L["rx"]), rng.randf_range(-L["ry"], L["ry"])) * k
		if _ok(L, p, r * 0.5, placed, k):
			return p
	return Vector2(rng.randf_range(-300.0, 300.0), rng.randf_range(-150.0, 150.0))
