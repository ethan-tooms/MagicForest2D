class_name PlayerTuning
extends Resource
## FS-2 movement and camera feel. Edited live with the F6 panel; saved to res://data/player_tuning.tres.
## Speeds are ground speeds in screen px per second along the screen's horizontal (93.9 px = 1 m).

@export_range(60.0, 500.0) var walk_speed := 205.0        # ~2.2 m/s
@export_range(100.0, 800.0) var run_speed := 375.0        # ~4.0 m/s
@export_range(0.02, 0.6) var accel_time := 0.12           # seconds from standstill to full speed
@export_range(0.02, 0.6) var decel_time := 0.15           # seconds from full speed to standstill
@export_range(0.02, 0.6) var turn_time := 0.10            # extra braking when reversing direction
@export_range(0.4, 1.0) var vertical_factor := 0.5        # screen-vertical speed / horizontal (0.5 = true dimetric)
@export var step_bob := true                              # FS-2 placeholder; off once the FS-3b walk frames are present
@export_range(0.0, 20.0) var turn_hysteresis_deg := 10.0  # FS-3b-2: degrees past a 45-degree sector edge before she turns
@export_range(150.0, 450.0) var run_on_speed := 300.0     # FS-3b-3: ground speed above which the run cycle plays
@export_range(150.0, 450.0) var run_off_speed := 260.0    # FS-3b-3: ...and below which it returns to the walk (hysteresis)
@export_range(1.0, 10.0) var blink_min_s := 2.5           # FS-3b-3: random interval between idle blinks
@export_range(1.0, 12.0) var blink_max_s := 6.0
@export_range(0.0, 6.0) var step_bob_px := 2.0
@export_range(10.0, 80.0) var step_length_px := 34.0      # distance per bob step

@export_range(0.03, 1.0) var camera_smooth_time := 0.28   # critically damped follow
@export_range(0.0, 200.0) var look_ahead_x := 70.0
@export_range(0.0, 120.0) var look_ahead_y := 35.0
@export_range(0.05, 2.0) var look_ahead_time := 0.45      # how gently the look-ahead eases in and out

@export var show_prompt := true                           # FS-5: the key glyph over a harvestable in range (placeholder UI)
@export_range(30.0, 140.0) var interact_range_x := 70.0   # FS-5: harvest range round the next cap's foot (ground ellipse)
@export_range(15.0, 80.0) var interact_range_y := 40.0
