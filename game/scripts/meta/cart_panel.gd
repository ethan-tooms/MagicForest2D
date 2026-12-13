class_name CartPanel
extends HubPanel
## G-2 (D-050, D-051, D-053): Brannoch's cart. Buy the next tier of each gear line (coins + materials from tier 3);
## or sell raw ingredients for about 35% of what they'd earn cooked.

var _msg := ""


func build() -> void:
	box.add_child(UIKit.label("Coins: %d      Materials: %s" % [Progress.coins, _mats_owned()], 21))
	if _msg != "":
		box.add_child(UIKit.label(_msg, 20, UIKit.GOOD))
	for line in Progress.E["gear_order"]:
		var g: Dictionary = Progress.E["gear"][line]
		var t := int(Progress.gear.get(line, 0))
		var cost := Progress.next_tier(line)
		var now := _val(line, t)
		var txt: String
		if cost.is_empty():
			txt = "%s   %s   (best there is)" % [g["name"], now]
			box.add_child(UIKit.button(txt, func(): pass, false))
			continue
		var nxt := _val(line, t + 1)
		txt = "%s   %s → %s      %d coins" % [g["name"], now, nxt, int(cost["price"])]
		if cost.has("mat"):
			txt += " + " + UIKit.mats_text(cost["mat"])
		var why := Progress.lock_reason(line)
		if why != "":
			txt = "%s   %s      %s" % [g["name"], now, why]
		box.add_child(UIKit.button(txt, _buy.bind(String(line)), Progress.can_afford(cost) and why == ""))
	box.add_child(UIKit.label("Sell raw ingredients (Brannoch pays about a third of what a dish would):", 19, UIKit.DIM))
	var counts := Progress.pantry_counts()
	if counts.is_empty():
		box.add_child(UIKit.label("  Your pantry is empty.", 19, UIKit.DIM))
	for id in counts:
		var total := 0
		for it in Progress.pantry:
			if it["id"] == id:
				total += Progress.raw_price(id, float(it["q"]))
		box.add_child(UIKit.button("Sell all %s ×%d   for %d coins" % [Progress.E["ingredients"][id]["name"], counts[id], total],
			_sell.bind(String(id))))


func _buy(line: String) -> void:
	_msg = ""
	var known := Progress.recipes_known.duplicate()
	if Progress.buy(line):
		var said := Dialogue.pick("buy_" + line)
		_msg = "Brannoch: \"%s\"" % String(said[0]["text"]) if not said.is_empty() else ""
		var taught: Array = Progress.recipes_known.filter(func(r): return not r in known)
		if not taught.is_empty():
			_msg += ("\n" if _msg != "" else "") + "New pot recipes: " + ", ".join(taught.map(func(r): return String(Progress.recipe(r)["name"])))
	refresh()


func _sell(id: String) -> void:
	_msg = "Sold for %d coins." % Progress.sell_raw(id)
	refresh()


func _val(line: String, t: int) -> String:
	var g: Dictionary = Progress.E["gear"][line]
	var v = g["values"][t]
	match line:
		"oil": return "%d s bright" % int(v)
		"basket": return "%d items" % int(v)
		"lures": return "%d lure%s" % [int(v), "" if int(v) == 1 else "s"]
		"burners": return "%d burner%s" % [int(v), "" if int(v) == 1 else "s"]
		"shutter", "pot": return "owned" if int(v) > 0 else "none"
		"awning": return "%d seats" % int(v)
		"tray": return "carry %d" % int(v)
		"menu_board": return "%d on the menu" % int(v)
	return ["none", "tier 1", "tier 2"][int(v)] if int(v) <= 2 else str(v)


func _mats_owned() -> String:
	var parts := PackedStringArray()
	for m in Progress.materials:
		if int(Progress.materials[m]) > 0:
			parts.append("%s ×%d" % [Progress.E["materials"][m]["name"], int(Progress.materials[m])])
	return ", ".join(parts) if not parts.is_empty() else "none"
