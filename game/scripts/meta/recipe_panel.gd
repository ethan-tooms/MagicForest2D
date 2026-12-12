class_name RecipePanel
extends HubPanel
## G-2 (D-054, D-055): the recipe board. Recipes known (and hints for the rest), what tonight's pantry can make,
## mastery levels to buy, and leftovers with their freshness.

var _msg := ""


func build() -> void:
	box.add_child(UIKit.label("Coins: %d" % Progress.coins, 21))
	if _msg != "":
		box.add_child(UIKit.label(_msg, 20, UIKit.GOOD))
	for r in Progress.E["recipe_order"]:
		var rec: Dictionary = Progress.recipe(r)
		if not r in Progress.recipes_known:
			var need := PackedStringArray()
			for ing in rec["needs"]:
				if not ing in Progress.seen:
					need.append(Progress.E["ingredients"][ing]["name"])
			box.add_child(UIKit.label("  ???   bring home %s and Brannoch will show you" % " and ".join(need), 19, UIKit.DIM))
			continue
		var lv := int(Progress.mastery.get(r, 0))
		var head := "%s   %s   %d coins   mastery %d/5   served %d   can make %d" % [rec["name"], rec["tech"],
			int(round(Progress.dish_price(r))), lv, int(Progress.served.get(r, 0)), Progress.servings(r)]
		var c := Progress.mastery_cost(r)
		if c.is_empty():
			box.add_child(UIKit.button(head + "   (mastered)", func(): pass, false))
			continue
		var txt := head + "\n      next level: %d coins + %d %s, after %d served" % [int(c["price"]), int(c["count"]),
			Progress.E["ingredients"][c["ingredient"]]["name"], int(c["served_needed"])]
		box.add_child(UIKit.button(txt, _master.bind(String(r)), Progress.can_master(r)))
	_pantry()


func _master(r: String) -> void:
	if Progress.master(r):
		_msg = "%s is now mastery %d: it sells for more and customers wait longer for it." % [Progress.recipe(r)["name"], int(Progress.mastery[r])]
	refresh()


func _pantry() -> void:
	box.add_child(UIKit.label("Pantry (leftovers lose a quarter of their quality each day):", 19, UIKit.DIM))
	if Progress.pantry.is_empty():
		box.add_child(UIKit.label("  empty", 19, UIKit.DIM))
	var by := {}
	for it in Progress.pantry:
		var a: Array = by.get(it["id"], [])
		a.append(int(round(float(it["q"]) * 100.0)))
		by[it["id"]] = a
	for id in by:
		var qs: Array = by[id]
		qs.sort()
		qs.reverse()
		box.add_child(UIKit.label("  %s ×%d   quality %s%%" % [Progress.E["ingredients"][id]["name"], qs.size(), ", ".join(qs.map(func(x): return str(x)))], 19))
