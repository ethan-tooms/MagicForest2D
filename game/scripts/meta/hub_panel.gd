class_name HubPanel
extends Control
## G-2: base for the hub's panels (cart, recipe board, quick menu). Rebuilds its contents on refresh();
## Esc or Tab closes. Keyboard (arrows + Enter/Space) and mouse both work.

signal closed
signal choose(id: String)

var box: VBoxContainer
var _panel: PanelContainer


func open(title: String, pos := Vector2(560, 120), size := Vector2(800, 0)) -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.45)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.size = Vector2(1920, 1080)
	add_child(dim)
	_panel = UIKit.panel(pos, size)
	add_child(_panel)
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 10)
	_panel.add_child(outer)
	outer.add_child(UIKit.label(title, 30, UIKit.EDGE))
	box = VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	outer.add_child(box)
	outer.add_child(UIKit.label("Esc: close", 17, UIKit.DIM))
	refresh()


func refresh() -> void:
	for c in box.get_children():
		c.queue_free()
	build()
	await get_tree().process_frame
	for c in box.get_children():
		if c is Button and not (c as Button).disabled:
			(c as Button).grab_focus()
			return
		for cc in c.get_children():
			if cc is Button and not (cc as Button).disabled:
				(cc as Button).grab_focus()
				return


func build() -> void:
	pass


func close() -> void:
	closed.emit()
	queue_free()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("quick_menu"):
		get_viewport().set_input_as_handled()
		close()
