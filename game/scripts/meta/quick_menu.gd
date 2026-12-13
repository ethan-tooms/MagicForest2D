class_name QuickMenu
extends HubPanel
## G-2 (D-049): the hub quick menu (Tab), Dave the Diver-style: jump to any station, see the day at a glance.


func build() -> void:
	var counts := Progress.pantry_counts()
	var pan := PackedStringArray()
	for id in counts:
		pan.append("%s ×%d" % [Progress.E["ingredients"][id]["name"], counts[id]])
	box.add_child(UIKit.label("Day %d   ·   %d coins   ·   reputation %d%%" % [Progress.day, Progress.coins, int(Progress.reputation * 100.0)], 21))
	box.add_child(UIKit.label("Pantry: " + (", ".join(pan) if not pan.is_empty() else "empty"), 19, UIKit.DIM))
	box.add_child(UIKit.label("Tonight: " + Conditions.label(), 19, UIKit.EDGE))
	for st in HubLayout.stations():
		var sid := String(st["id"])
		var txt := "%s   ·   %s" % [st["title"], st["hint"]]
		var ok := true
		if sid == "stall" and Progress.stall_opened_today:
			txt += "   (done for today)"
			ok = false
		box.add_child(UIKit.button(txt, _go.bind(sid), ok))
	box.add_child(UIKit.button("The Forager's Almanac   ·   J", _go.bind("almanac")))


func _go(sid: String) -> void:
	choose.emit(sid)
	close()
