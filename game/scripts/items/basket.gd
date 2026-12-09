class_name ForestBasket
extends Node
## FS-5: what the forager has gathered this visit, counted by ingredient id. Resets with the scene (no saving yet).

signal added(id: StringName, count: int)

var counts: Dictionary = {}             # StringName -> int


func add(id: StringName, n: int = 1) -> void:
	counts[id] = int(counts.get(id, 0)) + n
	added.emit(id, counts[id])


func count(id: StringName) -> int:
	return int(counts.get(id, 0))


func total() -> int:
	var t := 0
	for k in counts:
		t += int(counts[k])
	return t
