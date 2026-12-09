class_name EnvTuning
extends Resource
## FS-6 environment motion. Edited live in the F6 panel (below the movement values); saved to res://data/env_tuning.tres.

@export var motion := true                                 # everything below off at once (comparisons; --no-motion)
@export_range(0.0, 2.0) var sway := 1.0                    # foliage sway and the willow's strands
@export_range(0.0, 2.0) var pulse := 1.0                   # glow pulses (emission + the lights they cast)
@export_range(0.0, 2.0) var flicker := 1.0                # lantern flicker
@export_range(0.0, 2.0) var fireflies := 1.0               # firefly wander speed
@export_range(0.0, 2.0) var mist_drift := 1.0              # mist drift and breathing, moon-shaft shimmer
@export_range(0.15, 1.0) var lantern_dim_power := 0.35     # dim lantern: light power x this
@export_range(0.3, 1.0) var lantern_dim_radius := 0.6      # ...and radius x this
@export_range(0.05, 1.0) var lantern_dim_time := 0.3       # s to ease between bright and dim
