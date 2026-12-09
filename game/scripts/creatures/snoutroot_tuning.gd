class_name SnoutrootTuning
extends Resource
## FS-7 snoutroot behaviour (D-040). Distances are ground px (screen x, screen y / 0.5). F6 panel; data/snoutroot_tuning.tres.

@export_range(100.0, 500.0) var notice_bright := 260.0     # notices a walking forager with the lantern bright
@export_range(60.0, 400.0) var notice_dim := 150.0         # ...with it dim (light-shy)
@export_range(1.0, 2.0) var notice_run_k := 1.4            # running: noticed from further
@export_range(0.4, 1.0) var notice_still_k := 0.7          # standing still: closer
@export_range(0.0, 120.0) var calm_margin := 40.0          # back off this far past the notice distance and it calms down
@export_range(40.0, 250.0) var flee_dist := 110.0          # this close: it flees at once
@export_range(0.2, 3.0) var alert_min := 0.6               # s frozen in the alert before it decides
@export_range(0.2, 3.0) var alert_max := 1.2
@export_range(5.0, 60.0) var press_px := 15.0              # coming this much closer during the alert counts as pressing on
@export_range(20.0, 120.0) var walk_speed := 45.0
@export_range(80.0, 300.0) var flee_speed := 170.0
@export_range(100.0, 500.0) var home_rx := 130.0           # home range (ellipse, screen px) around the home patch
@export_range(50.0, 300.0) var home_ry := 65.0
@export_range(200.0, 800.0) var hide_clear := 400.0        # it comes back up once you've been this far away...
@export_range(1.0, 20.0) var hide_min := 6.0               # ...for this long (s, random between min and max)
@export_range(1.0, 20.0) var hide_max := 10.0
@export_range(1.0, 20.0) var track_fade := 8.0             # s for a footprint to fade
@export var debug_draw := false                            # F9 also shows it
