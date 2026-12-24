class_name TutorialDirector
extends RefCounted

## 5-Drill Tutorial Director (strictly 0 XP awarded!).
## Feeds deterministic dummy scripts for Drill 3 (block & 4G Guard Cancel Shove)
## and evaluates completion cleanly from decoupled CombatSim events.

const TOTAL_DRILLS: int = 5
const XP_AWARDED: int = 0

const DRILL_DEFS: Array[Dictionary] = [
	{
		"id": "movement",
		"title": "DRILL 1/5: FOOTWORK & BACKDASH",
		"hint": "Double-tap BACK (or walk forward) to test spacing & backdash invuln.",
	},
	{
		"id": "cancel_ladder",
		"title": "DRILL 2/5: CANCEL LADDER",
		"hint": "Chain 2+ hits! Try L -> K -> H (T1 -> T2 -> T3).",
	},
	{
		"id": "guard_cancel",
		"title": "DRILL 3/5: BLOCK & 4G SHOVE",
		"hint": "Hold BACK to block, then press BACK+G during blockstun (25% Hype).",
	},
	{
		"id": "boundaries",
		"title": "DRILL 4/5: WALL SPLAT / CROWD SHOVE",
		"hint": "Use H or 2G special near LEFT wall or RIGHT crowd barricade.",
	},
	{
		"id": "finisher_execute",
		"title": "DRILL 5/5: CROWN FINISHER EXECUTE",
		"hint": "Full Hype vs <=15% HP dummy! Press FIN (or H+G) to EXECUTE!",
	},
]

var drill_index: int = 0
var all_complete: bool = false
var xp_awarded: int = XP_AWARDED
var _step_tick: int = 0


func reset(sim: CombatSim = null) -> void:
	drill_index = 0
	all_complete = false
	xp_awarded = 0
	_step_tick = 0
	if sim != null:
		setup_current_drill(sim)


func get_current_drill() -> Dictionary:
	if all_complete:
		return {
			"id": "done",
			"title": "TUTORIAL COMPLETE (0 XP)",
			"hint": "All 5 drills cleared! Switch to CPU SPAR or FREE PRACTICE.",
		}
	return DRILL_DEFS[clampi(drill_index, 0, TOTAL_DRILLS - 1)]


func setup_current_drill(sim: CombatSim) -> void:
	_step_tick = 0
	sim.infinite_timer = true
	sim.auto_refill_training = false
	sim.reset_round(0)
	match drill_index:
		0:
			pass
		1:
			sim.p1.x = -50000
			sim.p2.x = 40000
		2:
			sim.p1.x = -50000
			sim.p2.x = 40000
			sim.p1.hype = 50000 # Enough for 2 Guard Cancel Shoves
		3:
			sim.apply_position_preset(1) # Left WALL setup
			sim.p1.hype = 50000
		4:
			sim.p1.x = -48000
			sim.p2.x = 48000
			sim.p1.hype = CombatState.MAX_HYPE
			sim.p2.hp = (sim.p2.max_hp * 140) / 1000 # <= 15% execute window!


func get_dummy_input(sim: CombatSim) -> int:
	if all_complete:
		return 0
	_step_tick += 1
	if drill_index == 2:
		# Periodically throw a safe 5L jab so player can block & 4G Guard Cancel!
		if (_step_tick % 48) == 10:
			return CombatState.BIT_L
	elif drill_index == 0:
		return 0
	return 0


func evaluate_events(sim: CombatSim, events: Array[Dictionary]) -> bool:
	if all_complete:
		return false
	var cleared: bool = false
	match drill_index:
		0:
			if sim.p1.state == CombatState.STATE_BACKDASH:
				cleared = true
			for ev: Dictionary in events:
				if int(ev.get("type", 0)) == CombatState.EVT_BACKDASH and int(ev.get("actor", 0)) == 0:
					cleared = true
		1:
			if sim.p1.combo_count >= 2:
				cleared = true
		2:
			for ev: Dictionary in events:
				if int(ev.get("type", 0)) == CombatState.EVT_GUARD_CANCEL and int(ev.get("actor", 0)) == 0:
					cleared = true
		3:
			for ev: Dictionary in events:
				var et: int = int(ev.get("type", 0))
				if et == CombatState.EVT_WALL_SPLAT or et == CombatState.EVT_CROWD_SHOVE:
					cleared = true
		4:
			for ev: Dictionary in events:
				if int(ev.get("type", 0)) == CombatState.EVT_EXECUTE:
					cleared = true
	if cleared:
		drill_index += 1
		if drill_index >= TOTAL_DRILLS:
			all_complete = true
		else:
			setup_current_drill(sim)
		return true
	return false
