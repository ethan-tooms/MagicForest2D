extends Node
## Registers the game's input actions at startup.
## Keeping them in code keeps the bindings readable and reviewable.
## Gamepad (FS-2): left stick moves, B or right trigger runs.

const KEY_ACTIONS := {
	"move_left": [KEY_A, KEY_LEFT],
	"move_right": [KEY_D, KEY_RIGHT],
	"move_up": [KEY_W, KEY_UP],
	"move_down": [KEY_S, KEY_DOWN],
	"run": [KEY_SHIFT],
	"jump": [KEY_SPACE],
	"toggle_lantern": [KEY_L],
	"interact": [KEY_E],
	"shutter": [KEY_Q],                 # G-1: close the lantern's shutter (dark at once, no oil used)
	"sneak": [KEY_CTRL, KEY_C],         # G-1: slow, silent walk
	"throw_lure": [KEY_F],              # G-1: throw a small light
	"lens": [KEY_R],                    # G-2: hold to look through the Moon lens
	"quick_menu": [KEY_TAB],            # G-2: the hub quick menu
	"observe": [KEY_V],                 # G-3: hold to sketch a creature (D-060)
	"almanac": [KEY_J],                 # G-3: the Forager's Almanac
	"toggle_debug": [KEY_F3],
	"compare_reference": [KEY_F4],
	"camera_reset": [KEY_HOME],
	"open_vx1_archive": [KEY_F10],
	"toggle_tuning": [KEY_F6],
	"toggle_colliders": [KEY_F7],
	"toggle_free_camera": [KEY_F8],
	"toggle_sort_debug": [KEY_F9],
	"prototype_1": [KEY_1],
	"prototype_2": [KEY_2],
	"prototype_3": [KEY_3],
	"back_to_menu": [KEY_ESCAPE],
}


func _enter_tree() -> void:
	for action: String in KEY_ACTIONS:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for keycode: Key in KEY_ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = keycode
			InputMap.action_add_event(action, ev)
	_add_gamepad()


func _add_gamepad() -> void:
	for pair in [["move_left", JOY_AXIS_LEFT_X, -1.0], ["move_right", JOY_AXIS_LEFT_X, 1.0],
			["move_up", JOY_AXIS_LEFT_Y, -1.0], ["move_down", JOY_AXIS_LEFT_Y, 1.0]]:
		var ev := InputEventJoypadMotion.new()
		ev.axis = pair[1]
		ev.axis_value = pair[2]
		InputMap.action_add_event(pair[0], ev)
		InputMap.action_set_deadzone(pair[0], 0.2)
	var b := InputEventJoypadButton.new()
	b.button_index = JOY_BUTTON_B
	InputMap.action_add_event("run", b)
	var rt := InputEventJoypadMotion.new()
	rt.axis = JOY_AXIS_TRIGGER_RIGHT
	rt.axis_value = 1.0
	InputMap.action_add_event("run", rt)
	var ia := InputEventJoypadButton.new()          # FS-5: A gathers
	ia.button_index = JOY_BUTTON_A
	InputMap.action_add_event("interact", ia)
	var iy := InputEventJoypadButton.new()          # FS-6: Y dims / brightens the lantern
	iy.button_index = JOY_BUTTON_Y
	InputMap.action_add_event("toggle_lantern", iy)
	for pair in [["shutter", JOY_BUTTON_LEFT_SHOULDER], ["sneak", JOY_BUTTON_LEFT_STICK], ["throw_lure", JOY_BUTTON_X],
			["observe", JOY_BUTTON_RIGHT_SHOULDER], ["almanac", JOY_BUTTON_BACK]]:
		var jb := InputEventJoypadButton.new()
		jb.button_index = pair[1]
		InputMap.action_add_event(pair[0], jb)
