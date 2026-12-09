class_name TuningPanel
extends PanelContainer
## FS-2 live tuning (F6): sliders for every PlayerTuning value; "Save" writes the resource.
## FS-6: a second section for the environment motion (EnvTuning), saved to its own file.

var tuning: Resource
var save_path := ""
var env_tuning: Resource
var env_path := ""
var _status: Label


func _ready() -> void:
	position = Vector2(1460, 16)
	custom_minimum_size = Vector2(440, 0)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(440, 1040)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var box := VBoxContainer.new()
	scroll.add_child(box)
	_section(box, "Movement & camera tuning (F6)", tuning)
	if env_tuning:
		box.add_child(HSeparator.new())
		_section(box, "Environment motion (FS-6)", env_tuning)
	var save := Button.new()
	save.text = "Save to " + save_path + (" + " + env_path if env_tuning else "")
	save.pressed.connect(_save)
	box.add_child(save)
	_status = Label.new()
	box.add_child(_status)


func _section(box: VBoxContainer, heading: String, res: Resource) -> void:
	var title := Label.new()
	title.text = heading
	box.add_child(title)
	for prop in res.get_property_list():
		if not (prop["usage"] & PROPERTY_USAGE_SCRIPT_VARIABLE):
			continue
		var n: String = prop["name"]
		if prop["type"] == TYPE_BOOL:
			var cb := CheckBox.new()
			cb.text = n
			cb.button_pressed = res.get(n)
			cb.toggled.connect(func(v: bool) -> void: res.set(n, v))
			box.add_child(cb)
		elif prop["type"] == TYPE_FLOAT:
			var parts: PackedStringArray = String(prop["hint_string"]).split(",")
			var lo := float(parts[0]) if parts.size() > 1 else 0.0
			var hi := float(parts[1]) if parts.size() > 1 else 1.0
			var row := HBoxContainer.new()
			var lab := Label.new()
			lab.custom_minimum_size = Vector2(250, 0)
			var sl := HSlider.new()
			sl.min_value = lo
			sl.max_value = hi
			sl.step = (hi - lo) / 200.0
			sl.value = res.get(n)
			sl.custom_minimum_size = Vector2(170, 0)
			lab.text = "%s  %.2f" % [n, sl.value]
			sl.value_changed.connect(func(v: float) -> void:
				res.set(n, v)
				lab.text = "%s  %.2f" % [n, v])
			row.add_child(lab)
			row.add_child(sl)
			box.add_child(row)


func _save() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(save_path.get_base_dir()))
	var err := ResourceSaver.save(tuning, save_path)
	if env_tuning and err == OK:
		err = ResourceSaver.save(env_tuning, env_path)
	_status.text = "saved" if err == OK else "save failed (%d)" % err
