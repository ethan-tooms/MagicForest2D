class_name HelpPanel
extends HubPanel
## G-4 §6: the Help Wanted board in the yard. Hire up to two helpers from this week's candidates, or let one go.
## Placeholder UI on the existing panel kit (the board's art is Codex's).

var _msg := ""


func build() -> void:
	if _msg == "":
		var intro := Dialogue.pick("help_wanted_intro")
		if not intro.is_empty():
			_msg = "Brannoch: \"%s\"" % String(intro[0]["text"])
	if _msg != "":
		var l := UIKit.label(_msg, 19, UIKit.GOOD)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(740, 0)
		box.add_child(l)
	box.add_child(UIKit.label("Your staff (%d/%d) · wages tonight %d coins, paid only if you open" % [
		Progress.staff.size(), int(Staff.S()["max_hired"]), Staff.wages_tonight()], 21, UIKit.EDGE))
	if Progress.staff.is_empty():
		box.add_child(UIKit.label("  Nobody yet.", 19, UIKit.DIM))
	for h in Progress.staff:
		box.add_child(UIKit.button("Let go: %s" % _line(h), _fire.bind(String(h["id"]))))
	box.add_child(UIKit.label("On the board this week:", 21, UIKit.EDGE))
	var cands := Staff.candidates()
	if cands.is_empty():
		box.add_child(UIKit.label("  Nobody new. Check again next week.", 19, UIKit.DIM))
	for c in cands:
		box.add_child(UIKit.button("Hire: %s" % _line(c), _hire.bind(c), Staff.can_hire()))


func _line(c: Dictionary) -> String:
	return "%s, %s (%s) · speed %d skill %d charm %d · %d coins a night" % [
		c["name"], c["role"], c["trait"], int(float(c["speed"]) * 10), int(float(c["skill"]) * 10),
		int(float(c["charm"]) * 10), int(c["wage"])]


func _hire(c: Dictionary) -> void:
	if Staff.hire(c):
		var said := Dialogue.pick("staff_spirit_hired" if String(c["kind"]) != "folk" else "staff_hired")
		_msg = "Brannoch: \"%s\"" % String(said[0]["text"]) if not said.is_empty() else "Hired %s." % c["name"]
	refresh()


func _fire(id: String) -> void:
	Staff.fire(id)
	var said := Dialogue.pick("staff_fired")
	_msg = "Brannoch: \"%s\"" % String(said[0]["text"]) if not said.is_empty() else ""
	refresh()
