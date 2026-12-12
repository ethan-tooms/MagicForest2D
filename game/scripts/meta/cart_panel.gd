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
		box.add_child(UIKit.button(txt, _buy.bind(String(line)), Progress.can_afford(cost)))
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
	_msg = "Brannoch: \"%s\"" % _line_for(line) if Progress.buy(line) else ""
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
		"shutter": return "owned" if int(v) > 0 else "none"
	return ["none", "tier 1", "tier 2"][int(v)] if int(v) <= 2 else str(v)


func _mats_owned() -> String:
	var parts := PackedStringArray()
	for m in Progress.materials:
		if int(Progress.materials[m]) > 0:
			parts.append("%s ×%d" % [Progress.E["materials"][m]["name"], int(Progress.materials[m])])
	return ", ".join(parts) if not parts.is_empty() else "none"


func _line_for(line: String) -> String:
	match line:
		"oil": return "Bigger tank. Don't waste it on the moths."
		"basket": return "More room. Now fill it with something worth cooking."
		"lures": return "Throw them AWAY from you. People forget that part."
		"shutter": return "Click, and you're gone. Best thing I ever bought."
		"boots": return "Soft soles. The forest won't hear you coming. Probably."
		"lens": return "Look through it at anything too pretty. Trust me."
		"burners": return "Two pans at once. Don't burn both."
		"awning": return "Bigger awning, bigger crowd. Bigger complaints."
	return "Mind how you go."
