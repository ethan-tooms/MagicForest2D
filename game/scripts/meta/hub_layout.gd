class_name HubLayout
extends RefCounted
## G-2 (D-049): the home hub, a small cottage yard at dusk. Same layout dictionary as a forest clearing, so the
## greybox clearing builds it (lighting, the forager, collision); the four stations are added on top.

const STATIONS := [
	{"id": "stall", "title": "Your stall cart", "pos": Vector2(-330, 40), "hint": "Open the market tonight"},
	{"id": "cart", "title": "Brannoch's cart", "pos": Vector2(330, 30), "hint": "Gear, and he buys raw ingredients"},
	{"id": "board", "title": "Recipe board", "pos": Vector2(-120, -170), "hint": "Recipes, mastery, the pantry"},
	{"id": "gate", "title": "The forest gate", "pos": Vector2(0, -250), "hint": "Set out for the next night"},
]
const DESK := {"id": "desk", "title": "Ivette's desk", "pos": Vector2(330, -190), "hint": "Field requests and research"}
const HELP := {"id": "help", "title": "Help Wanted", "pos": Vector2(140, -230), "hint": "Hire help for the stall"}


static func stations() -> Array:
	"""G-3: Ivette's desk joins the yard once she has arrived (D-061)."""
	var out: Array = STATIONS.duplicate()
	if Progress.flag("met_ivette"):
		out.append(DESK)
	if Staff.board_open():
		out.append(HELP)                     # G-4 §6 (D-076): Act 2 done AND six seats or the pot
	return out


static func build() -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4242
	var L := {"id": "hub", "area": "hollow", "kind": "hub", "title": "Home", "recipe": ClearingLayout.RECIPES["hollow"],
		"rx": 640.0, "ry": 400.0}
	L["boundary"] = ClearingLayout._boundary(L["rx"], L["ry"], rng)
	var s_pos := ClearingLayout.edge_point(L, "s")
	L["exits"] = {"s": {"slot": "s", "pos": s_pos, "dir": s_pos.normalized()}}
	L["entry"] = "s"
	var path := PackedVector2Array()
	for i in 13:
		path.append(s_pos.lerp(Vector2(0, -250), i / 12.0))
	L["paths"] = [path]
	L["props"] = [{"kind": "rock", "pos": Vector2(-470, -60), "r": 50.0}, {"kind": "shrub", "pos": Vector2(480, -150), "r": 60.0},
		{"kind": "fern", "pos": Vector2(220, 230), "r": 40.0}, {"kind": "fern", "pos": Vector2(-250, 250), "r": 40.0}]
	var wall: Array = []
	for i in 30:
		var a := TAU * i / 30.0
		var low := sin(a) > 0.25
		var k := 1.12 if not low else 1.08
		wall.append({"kind": "fern" if low else "tree", "pos": Vector2(cos(a) * L["rx"] * k, sin(a) * L["ry"] * k),
			"r": 40.0 if low else rng.randf_range(70, 100)})
	L["wall"] = wall
	L["foliage"] = []
	L["water"] = []
	L["landmark"] = {"kind": "cottage", "pos": Vector2(-420, -250)}
	L["spawns"] = []
	return L
