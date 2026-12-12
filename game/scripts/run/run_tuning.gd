class_name RunTuning
extends RefCounted
## G-1 tuning numbers in one place (the playtest list). Times in seconds, distances in world px.

# lantern oil: the run's clock (D-045). 1.0 = a full lantern.
# D-048/D-050: the oil TANK (Progress gear 'oil', economy.json) sets seconds of bright light; these two set the ratio
# (dim lasts 2.67x longer). The starting tank is 90 s bright.
const OIL_BRIGHT := 1.0 / 90.0      # per second: the starting lantern lasts 90 s bright
const OIL_DIM := 1.0 / 240.0        # 4 min dim
const OIL_SHUT := 0.0
const OIL_MOTHS := 2.0              # drain multiplier while moths swarm the lantern
const OIL_WAYSTONE := 0.5           # refill at the camp (once a night)
const OIL_TALLOW := 0.25            # a tallow pickup
const NIGHT_LENGTH := 720.0         # s of real time from moonrise to dawn
const DAWN_PENALTY := 0.3           # quality lost by the freshest third of the haul at dawn

# what the forager gives away
const LIGHT_R := {"bright": 360.0, "dim": 190.0, "shut": 0.0, "out": 0.0}
const NOISE := {"still": 0.0, "sneak": 0.08, "walk": 0.35, "run": 1.0, "harvest": 0.5}
const NOISE_WATER := 0.3
const SNEAK_SCALE := 0.45

# consequences (D-045): never a health bar
const HIT_OIL := 0.12               # a charge or a strike
const HIT_DROP := Vector2i(1, 2)    # items knocked loose
const CATCH_OIL := 0.2              # the Gloamjaw's catch
const CATCH_BASKET := 1.0 / 3.0

# lures
const LURES_PER_NIGHT := 3
const LURE_LIFE := 9.0
const LURE_RANGE := 280.0

# creatures
const MOTH_NOTICE := 460.0          # a bright lantern within this draws the swarm
const BRAMBLE_SIGHT := 220.0        # base sight range; + lantern bonus below
const BRAMBLE_LIGHT_BONUS := {"bright": 240.0, "dim": 90.0, "shut": 0.0, "out": 0.0}
const BRAMBLE_CONE := 0.42          # half-angle (rad)
const BRAMBLE_CHARGE := 560.0
const WADER_RANGE := 400.0          # sees your reflection within this, when you stand in water
const GLOAM_CREEP := 70.0
const GLOAM_HUNT := 150.0           # in total darkness
const GLOAM_RECOIL_R := 280.0       # a bright lantern this close makes it recoil
const GLOAM_STRIKE_R := 64.0
const GLOAM_WARN := 0.9             # s of warning before a strike (counterplay: brighten)
const GLOAM_LATE := 0.55            # night fraction after which it can appear outside the Deep
