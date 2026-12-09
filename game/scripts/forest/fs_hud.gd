class_name FsHud
extends CanvasLayer
## FS-5 minimal HUD: the basket count, top left (placeholder style until the UI bucket: carved-wood plate, cream text,
## Godot's default font). The number pops when it goes up and the icon gives one teal pulse.

var basket: ForestBasket
var ingredient: Ingredient
var _label: Label
var _icon: TextureRect
var _plate: PanelContainer


func setup(b: ForestBasket, ing: Ingredient) -> void:
	basket = b
	ingredient = ing
	layer = 20
	_plate = PanelContainer.new()
	_plate.position = Vector2(28, 22)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.2, 0.13, 0.09, 0.85)
	sb.border_color = Color(0.48, 0.33, 0.2, 0.95)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(10)
	sb.content_margin_left = 10
	sb.content_margin_right = 16
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	_plate.add_theme_stylebox_override("panel", sb)
	add_child(_plate)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	_plate.add_child(row)
	_icon = TextureRect.new()
	_icon.texture = ing.icon
	_icon.custom_minimum_size = Vector2(44, 44)
	_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(_icon)
	_label = Label.new()
	_label.add_theme_font_size_override("font_size", 30)
	_label.add_theme_color_override("font_color", Color(0.96, 0.89, 0.76))
	_label.add_theme_color_override("font_outline_color", Color(0.08, 0.05, 0.04))
	_label.add_theme_constant_override("outline_size", 6)
	_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(_label)
	_label.text = "× 0"
	basket.added.connect(_on_added)


func _on_added(id: StringName, count: int) -> void:
	if id != ingredient.id:
		return
	_label.text = "× %d" % count
	_label.pivot_offset = _label.size / 2.0
	_label.scale = Vector2(1.25, 1.25)
	var tw := create_tween()
	tw.tween_property(_label, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_icon.modulate = Color(1.7, 2.0, 2.0)
	var tw2 := create_tween()
	tw2.tween_property(_icon, "modulate", Color.WHITE, 0.35)
