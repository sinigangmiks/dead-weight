@warning_ignore_start("integer_division")
class_name CpuBot
extends RefCounted

## Deterministic integer CPU sparring bot.
## Uses inline masked xorshift32 PRNG, OBS_RING_LEN=32 delayed opponent perception
## (zero frame-0 input reading), 8 states, 4 tiers (ROOKIE/STREET/BRUISER/LEDGER),
## and per-style personality biases (BLANK rotates per round).

const OBS_RING_LEN: int = 32

# 8 states
const AI_APPROACH: int = 0
const AI_FOOTSIES: int = 1
const AI_PRESSURE: int = 2
const AI_COMBO_CONFIRM: int = 3
const AI_DEFEND: int = 4
const AI_PUNISH: int = 5
const AI_EVADE: int = 6
const AI_OKIZEME: int = 7

# 4 tiers
const TIER_ROOKIE: int = 0
const TIER_STREET: int = 1
const TIER_BRUISER: int = 2
const TIER_LEDGER: int = 3

const TIER_NAMES: Array[String] = ["ROOKIE", "STREET", "BRUISER", "LEDGER"]
const TIER_REACTION_FRAMES: Array[int] = [28, 20, 15, 12]
const TIER_AGGRESSION_PERMILLE: Array[int] = [340, 500, 680, 820]
const TIER_BLOCK_PERMILLE: Array[int] = [280, 460, 660, 820]
const TIER_COMBO_PERMILLE: Array[int] = [260, 480, 700, 880]

# Per-style bias table: [pref_dist_px, poke_bias, throw_bias, parry_bias, dash_bias]
const STYLE_BIASES: Dictionary = {
	"streetfighting": [105, 580, 260, 140, 320],
	"dirty_boxing": [86, 640, 240, 260, 360],
	"wrestling": [72, 340, 560, 180, 460],
	"kickboxing": [128, 720, 160, 180, 300],
	"martial_arts": [112, 620, 200, 420, 340],
}

var actor_idx: int = 1
var tier: int = TIER_STREET
var rng_state: int = 0x9E3779B9
var ai_state: int = AI_FOOTSIES
var state_hold_frames: int = 0
var base_style_id: String = "wrestling"
var is_blank_fighter: bool = false
var current_round_idx: int = 0

var _obs_ring: Array[Dictionary] = []
var _obs_write: int = 0
var _obs_count: int = 0
var _tap_phase: int = 0


func _init(p_actor_idx: int = 1, p_tier: int = TIER_STREET, match_seed: int = 0x6D2B79F5, style_id: String = "wrestling", p_is_blank: bool = false) -> void:
	actor_idx = clampi(p_actor_idx, 0, 1)
	tier = clampi(p_tier, TIER_ROOKIE, TIER_LEDGER)
	var mixed_seed: int = (match_seed ^ ((actor_idx + 1) * 0x27D4EB2F)) & 0xFFFFFFFF
	rng_state = mixed_seed if mixed_seed != 0 else 0x6D2B79F5
	base_style_id = style_id if STYLE_BIASES.has(style_id) else "streetfighting"
	is_blank_fighter = p_is_blank
	reset_round(0)


func reset_round(round_idx: int) -> void:
	current_round_idx = round_idx
	ai_state = AI_APPROACH
	state_hold_frames = 0
	_obs_write = 0
	_obs_count = 0
	_tap_phase = 0
	_obs_ring.resize(OBS_RING_LEN)
	for i: int in range(OBS_RING_LEN):
		_obs_ring[i] = {}


func _xorshift32() -> int:
	var x: int = rng_state & 0xFFFFFFFF
	x = (x ^ ((x << 13) & 0xFFFFFFFF)) & 0xFFFFFFFF
	x = (x ^ (x >> 17)) & 0xFFFFFFFF
	x = (x ^ ((x << 5) & 0xFFFFFFFF)) & 0xFFFFFFFF
	rng_state = x if x != 0 else 0x6D2B79F5
	return rng_state


func _rand_permille() -> int:
	return _xorshift32() % 1000


func get_reaction_frames() -> int:
	return TIER_REACTION_FRAMES[tier]


func get_active_style_bias() -> Array:
	var key: String = base_style_id
	if is_blank_fighter:
		key = MoveDB.index_to_style((current_round_idx + 1) % MoveDB.STYLE_ORDER.size())
	return STYLE_BIASES.get(key, STYLE_BIASES["streetfighting"]) as Array


func _record_observation(sim: CombatSim) -> void:
	var me: CombatState.FighterState = sim.get_fighter(actor_idx)
	var opp: CombatState.FighterState = sim.get_fighter(1 - actor_idx)
	var opp_mv: Dictionary = {}
	var opp_height: int = -1
	var opp_rec_rem: int = 0
	if opp.state == CombatState.STATE_ATTACK:
		opp_mv = sim.move_db.get_move(opp.move_num_id)
		if not opp_mv.is_empty():
			opp_height = int(opp_mv["height"])
			var total_f: int = int(opp_mv["startup"]) + int(opp_mv["active"]) + int(opp_mv["recovery"])
			opp_rec_rem = maxi(0, total_f - opp.move_frame)
	elif opp.state == CombatState.STATE_FINISHER_START:
		opp_height = MoveDB.HEIGHT_MID
		opp_rec_rem = 20

	_obs_ring[_obs_write] = {
		"frame": sim.frame_num,
		"opp_x": opp.x,
		"opp_y": opp.y,
		"opp_state": opp.state,
		"opp_height": opp_height,
		"opp_move_frame": opp.move_frame,
		"opp_rec_rem": opp_rec_rem,
		"opp_hp": opp.hp,
		"my_x": me.x,
		"my_hp": me.hp,
		"my_hype": me.hype,
		"my_facing": me.facing,
		"my_state": me.state,
		"my_move_did_hit": me.move_did_hit,
	}
	_obs_write = (_obs_write + 1) % OBS_RING_LEN
	if _obs_count < OBS_RING_LEN:
		_obs_count += 1


func _read_delayed_obs() -> Dictionary:
	if _obs_count == 0:
		return {}
	var delay: int = clampi(TIER_REACTION_FRAMES[tier], 1, OBS_RING_LEN - 1)
	var use_delay: int = mini(delay, _obs_count - 1)
	var idx: int = (_obs_write - 1 - use_delay + OBS_RING_LEN) % OBS_RING_LEN
	return _obs_ring[idx]


func next_input(sim: CombatSim) -> int:
	_record_observation(sim)
	var me: CombatState.FighterState = sim.get_fighter(actor_idx)
	var obs: Dictionary = _read_delayed_obs()
	if obs.is_empty():
		return 0

	var opp_x: int = int(obs["opp_x"])
	var opp_state: int = int(obs["opp_state"])
	var opp_height: int = int(obs["opp_height"])
	var opp_rec_rem: int = int(obs["opp_rec_rem"])
	var dist_px: int = absi(opp_x - me.x) / CombatState.FP
	var fwd_bit: int = CombatState.BIT_RIGHT if me.facing == 1 else CombatState.BIT_LEFT
	var back_bit: int = CombatState.BIT_LEFT if me.facing == 1 else CombatState.BIT_RIGHT
	var bias: Array = get_active_style_bias()
	var pref_dist: int = int(bias[0])
	var poke_bias: int = int(bias[1])
	var throw_bias: int = int(bias[2])
	var parry_bias: int = int(bias[3])
	var dash_bias: int = int(bias[4])

	var agg: int = TIER_AGGRESSION_PERMILLE[tier]
	var blk: int = TIER_BLOCK_PERMILLE[tier]
	var cmb: int = TIER_COMBO_PERMILLE[tier]

	# Delayed perception-based 8-state selection
	if state_hold_frames > 0:
		state_hold_frames -= 1
	else:
		if me.state == CombatState.STATE_ATTACK and me.move_did_hit != 0:
			ai_state = AI_COMBO_CONFIRM
			state_hold_frames = 8
		elif opp_state in [CombatState.STATE_KNOCKDOWN, CombatState.STATE_WALL_SPLAT]:
			ai_state = AI_OKIZEME
			state_hold_frames = 14
		elif opp_state in [CombatState.STATE_ATTACK, CombatState.STATE_FINISHER_START]:
			if opp_rec_rem > 10 and dist_px <= 140 and _rand_permille() < blk:
				ai_state = AI_PUNISH
				state_hold_frames = 12
			elif _rand_permille() < blk:
				ai_state = AI_DEFEND
				state_hold_frames = 12
			else:
				ai_state = AI_EVADE
				state_hold_frames = 10
		elif dist_px > pref_dist + 65:
			ai_state = AI_APPROACH
			state_hold_frames = 12
		elif dist_px < 92:
			if _rand_permille() < agg:
				ai_state = AI_PRESSURE
				state_hold_frames = 10
			else:
				ai_state = AI_EVADE
				state_hold_frames = 10
		else:
			if _rand_permille() < (agg * 7) / 10:
				ai_state = AI_FOOTSIES
				state_hold_frames = 10
			else:
				ai_state = AI_APPROACH
				state_hold_frames = 10

	var mask: int = 0
	_tap_phase = (_tap_phase + 1) & 3

	match ai_state:
		AI_APPROACH:
			if _tap_phase == 0 and _rand_permille() < dash_bias and dist_px > 180:
				mask |= fwd_bit
			elif _tap_phase == 1:
				mask = 0
			else:
				mask |= fwd_bit
			if dist_px <= 125 and _rand_permille() < poke_bias / 4:
				mask |= CombatState.BIT_K

		AI_FOOTSIES:
			if dist_px > pref_dist + 16:
				mask |= fwd_bit
			elif dist_px < pref_dist - 16:
				mask |= back_bit
			if _tap_phase == 0 and _rand_permille() < poke_bias / 3:
				var r: int = _rand_permille()
				if r < 350:
					mask |= CombatState.BIT_L
				elif r < 700:
					mask |= CombatState.BIT_K
				else:
					mask |= CombatState.BIT_H

		AI_PRESSURE:
			if me.hype >= CombatState.MAX_HYPE and dist_px <= 130 and _rand_permille() < (agg / 2):
				mask |= CombatState.BIT_FINISHER
			elif _tap_phase == 0:
				var rp: int = _rand_permille()
				if rp < throw_bias and dist_px <= 88:
					mask |= CombatState.BIT_G
					if _rand_permille() < 400:
						mask |= fwd_bit
				elif rp < throw_bias + 280:
					mask |= CombatState.BIT_L | (CombatState.BIT_DOWN if _rand_permille() < 400 else 0)
				elif rp < throw_bias + 540:
					mask |= CombatState.BIT_K | (CombatState.BIT_DOWN if _rand_permille() < 350 else 0)
				else:
					mask |= CombatState.BIT_H | (fwd_bit if _rand_permille() < 260 else 0)
			else:
				mask |= fwd_bit if dist_px > 76 else 0

		AI_COMBO_CONFIRM:
			if me.state == CombatState.STATE_ATTACK and me.move_did_hit != 0 and _rand_permille() < cmb:
				var cur_mv: Dictionary = sim.move_db.get_move(me.move_num_id)
				var ct: int = int(cur_mv.get("cancel_tier", 1))
				if ct == 1:
					mask |= CombatState.BIT_K
				elif ct == 2:
					mask |= CombatState.BIT_H
				elif ct == 3:
					mask |= CombatState.BIT_DOWN | CombatState.BIT_G
				elif ct >= 4 and me.hype >= CombatState.MAX_HYPE:
					mask |= CombatState.BIT_FINISHER
			elif _tap_phase == 0:
				mask |= CombatState.BIT_L

		AI_DEFEND:
			if me.state == CombatState.STATE_BLOCKSTUN and me.hype >= CombatState.GUARD_CANCEL_COST and _rand_permille() < parry_bias / 3:
				mask |= back_bit | CombatState.BIT_G
			elif opp_height == MoveDB.HEIGHT_LOW:
				mask |= back_bit | CombatState.BIT_DOWN
			elif _tap_phase == 0 and dist_px <= 115 and _rand_permille() < parry_bias / 4:
				mask |= back_bit | CombatState.BIT_G
			else:
				mask |= back_bit
				if _rand_permille() < 350:
					mask |= CombatState.BIT_DOWN

		AI_PUNISH:
			if dist_px > 105:
				mask |= fwd_bit
			elif _tap_phase == 0:
				if me.hype >= CombatState.MAX_HYPE:
					mask |= CombatState.BIT_FINISHER
				else:
					mask |= CombatState.BIT_L if _rand_permille() < 550 else CombatState.BIT_H

		AI_EVADE:
			if _tap_phase in [0, 2]:
				mask |= back_bit
			else:
				mask = 0

		AI_OKIZEME:
			if dist_px > 96:
				mask |= fwd_bit
			elif _tap_phase == 0:
				mask |= (CombatState.BIT_DOWN | CombatState.BIT_L) if _rand_permille() < 550 else CombatState.BIT_H

	return mask & CombatState.MASK_ALL_BITS
