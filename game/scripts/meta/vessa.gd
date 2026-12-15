class_name Vessa
extends RefCounted
## G-4 §7 (D-077): Vessa, the rival cook across the lane. The rules live here; the market shows her stall, diverts
## walk-ins and runs the cook-off. All state is Progress.vessa (saved; older saves load with {} = not arrived).
##
## Calendar anchor (recorded for review):
##   - "anchor" = the day Ivette arrived (set when the met_ivette flag is first set).
##   - She becomes eligible `arrive_after_days` (7) later, and arrives the first evening you open the stall on or
##     after that day (her lane introduction plays once, at the market).
##   - Older Act 2 saves (met_ivette but no anchor) are anchored a week in the past: she is eligible at once.
##   - Cook-offs: the first is `contest_every_days` (7) after her arrival day, then 7 days after each cook-off. A
##     cook-off replaces the first stall evening on or after its due day, so a skipped day delays it rather than
##     losing it.
##   - Her reputation grows once per full week since arrival (lazy, idempotent: loading twice can't apply it twice).

static func V() -> Dictionary:
	return Progress.E["vessa"]


static func st() -> Dictionary:
	return Progress.vessa


static func anchor() -> int:
	if not Progress.flag("met_ivette"):
		return -1
	if not st().has("anchor"):
		st()["anchor"] = Progress.day - int(V()["arrive_after_days"])    # an older Act 2 save: eligible now
	return int(st()["anchor"])


static func note_ivette() -> void:
	"""Called when met_ivette is first set: the calendar anchor is that day."""
	if not st().has("anchor"):
		st()["anchor"] = Progress.day


static func eligible() -> bool:
	return anchor() >= 0 and Progress.day >= anchor() + int(V()["arrive_after_days"])


static func arrived() -> bool:
	return st().has("arrived_day")


static func arrive() -> void:
	if arrived():
		return
	st()["arrived_day"] = Progress.day
	st()["next_contest"] = Progress.day + int(V()["contest_every_days"])
	st()["rep"] = float(V()["rep_start"])
	st()["rep_weeks"] = 0
	st()["trust"] = 0
	st()["wins"] = 0
	st()["losses"] = 0
	st()["contests"] = 0
	st()["resolved"] = []


static func should_arrive_tonight() -> bool:
	return eligible() and not arrived()


static func contest_due() -> bool:
	return arrived() and Progress.day >= int(st()["next_contest"])


static func rep() -> float:
	"""Her reputation: +rep_growth_week per full week since she arrived (applied once each), minus cook-off setbacks."""
	if not arrived():
		return 0.0
	var weeks := (Progress.day - int(st()["arrived_day"])) / 7
	while int(st()["rep_weeks"]) < weeks:
		st()["rep"] = minf(float(V()["rep_max"]), float(st()["rep"]) + float(V()["rep_growth_week"]))
		st()["rep_weeks"] = int(st()["rep_weeks"]) + 1
	return float(st()["rep"])


static func share(player_rep: float) -> float:
	"""The share of ordinary walk-ins her stall takes: mid at equal reputation, 0 to 25% at the extremes."""
	if not arrived():
		return 0.0
	return clampf(float(V()["share_mid"]) + float(V()["share_slope"]) * (rep() - player_rep), 0.0, float(V()["share_max"]))


static func week_of_contest() -> int:
	return int(st().get("contests", 0))


static func targets() -> Array:
	"""Vessa's three bowls tonight (0-10 each): rising over the weeks with a small seeded swing, the same on reload."""
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("vessa:%d:%d" % [Progress.world_seed, week_of_contest()])
	var base := minf(float(V()["target_max"]), float(V()["target_base"]) + float(V()["target_per_week"]) * week_of_contest())
	var out: Array = []
	for i in 3:
		out.append(snappedf(clampf(base + rng.randf_range(-float(V()["target_swing"]), float(V()["target_swing"])), 0.0, 10.0), 0.1))
	return out


static func judge_score(served: bool, fit: bool, q: float, t: float) -> float:
	"""One judge, 0-10: fit, quality and speed. A missing plate scores 0. A dish that doesn't fit the craving still
	scores, at the unfit weight."""
	if not served:
		return 0.0
	var f := 1.0 if fit else float(V()["unfit_fit"])
	var speed := clampf(1.0 - t / float(V()["contest_s"]), 0.0, 1.0)
	return snappedf(10.0 * (float(V()["w_fit"]) * f + float(V()["w_q"]) * clampf(q, 0.0, 1.0) + float(V()["w_speed"]) * speed), 0.1)


static func won(mine: float, hers: float) -> bool:
	"""Tie policy (provisional, for review): you must beat her total; a tie goes to Vessa, the holder."""
	return mine > hers + 0.001


static func resolve(mine: float, hers: float) -> Dictionary:
	"""Applies a cook-off result exactly once (keyed by the cook-off's index). Win: coins, reputation, +1 trust, and her
	reputation knocked back. Loss: a barb and nothing else. The third win (ever) queues the respect scene once."""
	var idx := week_of_contest()
	if idx in st()["resolved"]:
		return {"repeat": true}
	st()["resolved"].append(idx)
	var w := won(mine, hers)
	var out := {"won": w, "coins": 0, "rep": 0.0, "lines": []}
	if w:
		out["coins"] = int(V()["prize_coins"]) + int(V()["prize_per_week"]) * idx
		out["rep"] = float(V()["prize_rep"])
		Progress.coins += int(out["coins"])
		Progress.reputation = clampf(Progress.reputation + float(out["rep"]), 0.0, 1.0)
		st()["trust"] = int(st()["trust"]) + 1
		st()["wins"] = int(st()["wins"]) + 1
		st()["rep"] = maxf(0.0, rep() - float(V()["win_setback"]))
		out["lines"] = Dialogue.pick("vessa_lose")              # she lost: her line
		if int(st()["wins"]) >= 3 and not Progress.flag("vessa_respect"):
			Progress.set_flag("vessa_respect")
			Progress.pending_say.append_array(Dialogue.scene("vessa_respect"))
	else:
		st()["losses"] = int(st()["losses"]) + 1
		out["lines"] = Dialogue.pick("vessa_win")               # she won: a barb
	st()["contests"] = idx + 1
	st()["next_contest"] = Progress.day + int(V()["contest_every_days"])
	return out
