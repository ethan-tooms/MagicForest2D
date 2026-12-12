class_name RunGraph
extends RefCounted
## B10 R-3: the night's chain of clearings (B10_PLAN §2, D-041). Forward-only:
##   Hollow arch -> Glowcap clearing -> fork (Mirror Fen x2 | Thornwood x2) -> Waystone camp -> go home | Moonroot Deep -> home
## Exit slots are compass directions on screen (n = up). Each exit names the clearing it leads to and the slot you
## arrive at there. "home" is the end of the run.

const AREAS := {
	"hollow": {"name": "Glowcap Hollow", "preview": Color("#5fe0e8")},
	"fen": {"name": "Mirror Fen", "preview": Color("#7fe0c8")},
	"thorn": {"name": "Thornwood", "preview": Color("#c0507a")},
	"deep": {"name": "Moonroot Deep", "preview": Color("#a8c0ff")},
	"home": {"name": "Home", "preview": Color("#ffb066")},
}

const NODES := {
	"hollow_arch": {"area": "hollow", "kind": "start", "title": "The root arch",
		"entry": "s", "exits": {"n": ["hollow_glowcap", "s"]}},
	"hollow_glowcap": {"area": "hollow", "kind": "forage", "title": "Glowcap grove",
		"entry": "s", "exits": {"ne": ["fen_1", "sw"], "nw": ["thorn_1", "se"]}},
	"fen_1": {"area": "fen", "kind": "forage", "title": "The drowned willow",
		"entry": "sw", "exits": {"ne": ["fen_2", "sw"]}},
	"fen_2": {"area": "fen", "kind": "forage", "title": "The reed maze",
		"entry": "sw", "exits": {"n": ["waystone", "s"]}},
	"thorn_1": {"area": "thorn", "kind": "forage", "title": "The antler stone",
		"entry": "se", "exits": {"nw": ["thorn_2", "se"]}},
	"thorn_2": {"area": "thorn", "kind": "forage", "title": "The grazing glade",
		"entry": "se", "exits": {"n": ["waystone", "s"]}},
	"waystone": {"area": "hollow", "kind": "camp", "title": "The Waystone",
		"entry": "s", "exits": {"w": ["home", ""], "n": ["deep_1", "s"]}},
	"deep_1": {"area": "deep", "kind": "forage", "title": "The hall under the roots",
		"entry": "s", "exits": {"n": ["home", ""]}},
}

const START := "hollow_arch"


static func node(id: String) -> Dictionary:
	return NODES.get(id, {})


static func area_of(id: String) -> String:
	if id == "home":
		return "home"
	return String(NODES[id]["area"])


static func clearing_seed(night_seed: int, id: String) -> int:
	return hash("%d:%s" % [night_seed, id]) & 0x7fffffff
