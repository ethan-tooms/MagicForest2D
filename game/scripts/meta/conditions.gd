class_name Conditions
## G-3 (D-063, D-066): the day's moon phase and weather. One roll per day covers that evening's market and the next
## forest night. Deterministic from the save's world seed and the day, so a reload never rerolls. Every effect is a
## multiplier capped at about +/-35%.

const PHASES := ["new", "waxing", "first_half", "gibbous_wax", "full", "gibbous_wane", "last_half", "waning"]
const PHASE_NAME := {"new": "New moon", "waxing": "Waxing crescent", "first_half": "Half moon", "gibbous_wax": "Gibbous moon",
	"full": "Full moon", "gibbous_wane": "Gibbous moon", "last_half": "Half moon", "waning": "Waning crescent"}
const WEATHER_NAME := {"clear": "clear", "fog": "fog", "drizzle": "drizzle"}


static var force := {}                     # probes and captures: {"moon": .., "weather": ..}


static func moon(day: int) -> String:
	if force.has("moon"):
		return String(force["moon"])
	return PHASES[day % 8]                     # day 1 = waxing crescent (not the darkest night to learn on); first full moon day 4


static func weather(day: int) -> String:
	if force.has("weather"):
		return String(force["weather"])
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([Progress.world_seed, day, "weather"])
	var r := rng.randf()
	if day <= 2:
		return "clear"                         # the first two days teach the basics in plain weather
	return "clear" if r < 0.55 else ("fog" if r < 0.80 else "drizzle")


static func today() -> Dictionary:
	return {"moon": moon(Progress.day), "weather": weather(Progress.day)}


static func label(c := {}) -> String:
	if c.is_empty():
		c = today()
	var w := String(c["weather"])
	return "%s · %s" % [PHASE_NAME[c["moon"]], "clear sky" if w == "clear" else WEATHER_NAME[w]]


static func _m() -> String:
	return moon(Progress.day)


static func _w() -> String:
	return weather(Progress.day)


# ------------------------------------------------------------------ the forest
static func ambient_k() -> float:
	return {"new": 0.65, "waxing": 0.85, "waning": 0.85, "gibbous_wax": 1.15, "gibbous_wane": 1.15, "full": 1.35}.get(_m(), 1.0)


static func sight_k() -> float:
	var k: float = {"new": 0.8, "gibbous_wax": 1.1, "gibbous_wane": 1.1, "full": 1.2}.get(_m(), 1.0)
	if _w() == "fog":
		k *= 0.65
	return clampf(k, 0.65, 1.35)


static func water_sight_k() -> float:
	"""The Glasswader: drizzle puts reflections everywhere."""
	return clampf(sight_k() * (1.25 if _w() == "drizzle" else 1.0), 0.65, 1.35)


static func noise_k() -> float:
	return 0.6 if _w() == "drizzle" else 1.0


static func oil_k() -> float:
	return 1.1 if _w() == "drizzle" else 1.0


static func light_k() -> float:
	"""How far your light reaches (what creatures can see by it)."""
	return 0.8 if _w() == "fog" else 1.0


static func fog_alpha() -> float:
	return 0.55 if _w() == "fog" else (0.38 if _w() == "drizzle" else 0.3)


static func false_lights() -> int:
	return 3 if _m() == "new" else 2


static func gloam_late_chance() -> float:
	return 0.9 if _m() == "new" else 0.6


static func rice_bonus() -> float:
	return 0.15 if _m() == "full" else 0.0


# ------------------------------------------------------------------ the market (D-066)
static func customers_k() -> float:
	var k := 1.0
	match _w():
		"drizzle": k *= 0.8
		"fog": k *= 0.7
	match _m():
		"full": k *= 1.2
		"new": k *= 0.85
	return clampf(k, 0.65, 1.35)


static func patience_k() -> float:
	return 1.25 if _w() == "fog" else 1.0


static func craving_weight(tag: String) -> float:
	if tag == "warm" and _w() == "drizzle":
		return 2.0
	if tag == "glowing" and _m() == "new":
		return 2.0
	return 1.0


static func warm_tip_k() -> float:
	return 1.15 if _w() == "drizzle" else 1.0


static func owl_k() -> float:
	return 1.5 if _m() == "full" else 1.0


static func brannoch_hint() -> String:
	if _w() == "drizzle":
		return "Wet night. Steam something."
	if _w() == "fog":
		return "Fog. Fewer of them, but they'll wait."
	if _m() == "full":
		return "Full moon. They'll come in crowds. Night owls too."
	if _m() == "new":
		return "No moon. Folk want something that glows."
	return "Ordinary night. Cook ordinary well."
