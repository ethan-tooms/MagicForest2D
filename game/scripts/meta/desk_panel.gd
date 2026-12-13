class_name DeskPanel
extends HubPanel
## G-3 (D-061): Ivette's desk. Her open requests, what each pays, hand over or turn down; research unlocked so far.

var _line := ""


func build() -> void:
	if _line == "":
		var got := Dialogue.pick("ivette_desk")
		_line = String(got[0]["text"]) if not got.is_empty() else ""
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 14)
	var tex := TextureRect.new()
	tex.texture = load("res://assets/portraits/ivette.png")
	tex.custom_minimum_size = Vector2(110, 110)
	tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	top.add_child(tex)
	var l := UIKit.label("Ivette: \"%s\"" % _line, 20)
	l.custom_minimum_size = Vector2(800, 0)
	top.add_child(l)
	box.add_child(top)
	box.add_child(UIKit.label("Coins: %d   ·   Ivette's trust: %d   ·   Studies done: %d" % [Progress.coins, Progress.ivette_trust,
		Progress.studies_done.size()], 19, UIKit.DIM))
	if Progress.requests.is_empty():
		box.add_child(UIKit.label("  No requests today. Come back tomorrow.", 19, UIKit.DIM))
	for r in Progress.requests:
		var ok := Ivette.ready(r)
		var tag := "STUDY" if r.get("study", false) else "errand"
		var txt := "[%s]  %s      %d coins%s" % [tag, r["text"], int(r["coins"]), "      ✓ ready: hand over" if ok else ""]
		box.add_child(UIKit.button(txt, _hand.bind(r), ok))
		box.add_child(UIKit.button("      turn this one down", _decline.bind(r)))
	if not Progress.research.is_empty():
		var names := PackedStringArray()
		for k in Progress.research:
			names.append(String(Ivette.data()["research"][k]).split(":")[0])
		box.add_child(UIKit.label("Research: " + ", ".join(names), 19, UIKit.EDGE))


func _hand(r: Dictionary) -> void:
	var reward := Ivette.complete(r)
	if reward != "":
		var got := Dialogue.pick("request_done", {"reward": reward})
		_line = String(got[0]["text"]) if not got.is_empty() else reward
	refresh()


func _decline(r: Dictionary) -> void:
	Ivette.decline(r)
	_line = "Fair. Some of them are silly. I'll think of a less silly one."
	refresh()
