class_name Fixtures
extends RefCounted
## G-4 queue item 1: repeatable starting states for the evening before Vessa is eligible, her arrival, the first
## cook-off and the third victory (plus the staff night and the P-3 summary). Launch with
##   godot --path game -- --run --fixture=<name>
## Each fixture rebuilds its state from scratch on every launch and saves only to user://fixture_<name>.json:
## Progress refuses to save a fixture anywhere else, so a fixture can never overwrite the player's save.

const NAMES := ["vessa_before", "vessa_arrival", "vessa_contest", "vessa_third", "after_contest", "staff_night"]
const IVETTE_DAY := 10


static func path_for(name: String) -> String:
	return "user://fixture_%s.json" % name


static func build(name: String) -> bool:
	if not name in NAMES:
		push_warning("unknown fixture " + name)
		return false
	Progress.reset()
	Progress.world_seed = 20261215                      # the same world every time
	Progress.coins = 400
	Progress.reputation = 0.45
	Progress.day = IVETTE_DAY
	Progress.set_flag("met_ivette")                     # anchors Vessa's calendar on day 10
	Progress.gear["burners"] = 1
	Progress.gear["tray"] = 1
	for g in ["glowcap", "fen_pearl_rice", "thornberry", "moonroot_sap"]:
		Progress.seen.append(g)
	Progress.teach_possible()
	_stock({"glowcap": 14, "fen_pearl_rice": 14, "thornberry": 10, "moonroot_sap": 4})
	var after := IVETTE_DAY + int(Progress.E["vessa"]["arrive_after_days"])
	match name:
		"vessa_before":
			Progress.day = after - 1                    # tonight is an ordinary evening; she's eligible tomorrow
		"vessa_arrival":
			Progress.day = after                        # tonight her lane introduction plays, then normal service
		"vessa_contest", "vessa_third", "after_contest":
			Progress.day = after
			Vessa.arrive()
			Progress.set_flag("vessa_arrived")
			Progress.day = after + int(Progress.E["vessa"]["contest_every_days"])
			if name == "vessa_third":
				Vessa.st()["wins"] = 2                  # two wins already (weeks 1 and 3; one loss between)
				Vessa.st()["losses"] = 1
				Vessa.st()["trust"] = 2
				Vessa.st()["contests"] = 3
				Vessa.st()["resolved"] = [0, 1, 2]
			if name == "after_contest":                 # tonight is the evening after a cook-off: ordinary service
				Vessa.st()["contests"] = 1
				Vessa.st()["resolved"] = [0]
				Vessa.st()["next_contest"] = Progress.day + 6
				Progress.add_kinship("pim", 1.2)
				Progress.gear["pot"] = 1
				Progress.gear["awning"] = 1
				Progress.seen.append("warden_moss")
				Progress.teach_possible()
				_stock({"warden_moss": 4})
				Staff.hire({"id": "fx_cook", "kind": "folk", "name": "Hobb", "role": "cook", "trait": "steady",
					"speed": 0.5, "skill": 0.55, "charm": 0.4, "wage": 13, "nights": 2})
		"staff_night":
			Progress.day = after - 1
			Progress.gear["awning"] = 1
			Progress.gear["pot"] = 1
	Progress.pending_say.clear()
	Progress.save_game()
	return true


static func _stock(d: Dictionary) -> void:
	for g in d:
		for i in int(d[g]):
			Progress.pantry.append({"id": g, "area": "fixture", "q": 0.9, "age": 0})
