@warning_ignore_start("integer_division")
class_name CombatSim
extends RefCounted

## Pure 60 Hz deterministic integer fixed-point combat engine (FP = 1000).
## ZERO floats, ZERO Node dependencies.
## Supports cancel ladder + 6f buffer, multi-hit hit_group_mask, 5f wakeup throw
## protection, 4G Guard Cancel Shove, asymmetric wall/crowd boundaries,
## Guard Gauge + Magenta Guard Break, 2-phase Crown Finishers + under-15% Execute,
## 272-byte snapshots + FNV-1a state hashing, and decoupled presentation events.

const EVENT_RING_SIZE: int = 64
const DASH_TAP_WINDOW: int = 12
const GUARD_REGEN_PER_FRAME: int = 180
const GUARD_REGEN_DELAY_STATE: int = 0

var move_db: MoveDB = null
var schema_hash: int = 0

var p1: CombatState.FighterState = CombatState.FighterState.new()
var p2: CombatState.FighterState = CombatState.FighterState.new()
var mods_p1: BuildResolver.FighterMods = BuildResolver.FighterMods.new()
var mods_p2: BuildResolver.FighterMods = BuildResolver.FighterMods.new()
var loadout_p1: Dictionary = {}
var loadout_p2: Dictionary = {}

var frame_num: int = 0
var hitstop_frames: int = 0
var hitstop_owner: int = -1
var super_flash_frames: int = 0
var super_flash_owner: int = -1
var round_timer: int = CombatState.DEFAULT_ROUND_FRAMES
var phase: int = CombatState.PHASE_FIGHT
var round_winner: int = -1
var p1_rounds_won: int = 0
var p2_rounds_won: int = 0
var crowd_cooldown_frames: int = 0
var left_boundary: int = CombatState.BOUNDARY_WALL
var right_boundary: int = CombatState.BOUNDARY_CROWD
var rng_state: int = 0x6D2B79F5
var infinite_timer: bool = false
var auto_refill_training: bool = false

# Decoupled presentation event ring (NEVER serialized, NEVER affects hashes)
var _ev_ring: Array[Dictionary] = []
var _ev_head: int = 0
var _ev_count: int = 0


func _init(shared_db: MoveDB = null) -> void:
	move_db = shared_db if shared_db != null else MoveDB.new()
	schema_hash = move_db.get_combat_schema_hash()
	_ev_ring.resize(EVENT_RING_SIZE)
	for i: int in range(EVENT_RING_SIZE):
		_ev_ring[i] = {}


func setup_match(cfg: Dictionary) -> void:
	var lb_str: String = str(cfg.get("left_boundary", "wall")).to_lower()
	var rb_str: String = str(cfg.get("right_boundary", "crowd")).to_lower()
	left_boundary = CombatState.BOUNDARY_CROWD if lb_str == "crowd" else CombatState.BOUNDARY_WALL
	right_boundary = CombatState.BOUNDARY_WALL if rb_str == "wall" else CombatState.BOUNDARY_CROWD
	infinite_timer = bool(cfg.get("infinite_timer", false))
	auto_refill_training = bool(cfg.get("auto_refill", false))

	var seed_val: int = int(cfg.get("match_seed", 0x6D2B79F5)) & 0xFFFFFFFF
	rng_state = seed_val if seed_val != 0 else 0x6D2B79F5

	var mode: int = int(cfg.get("build_mode", BuildResolver.MODE_FAIR))
	var p1_perks: Array[String] = []
	var p2_perks: Array[String] = []
	var raw_p1_perks: Variant = cfg.get("p1_perks", [])
	if raw_p1_perks is Array:
		for pk: Variant in raw_p1_perks:
			p1_perks.append(str(pk))
	var raw_p2_perks: Variant = cfg.get("p2_perks", [])
	if raw_p2_perks is Array:
		for pk2: Variant in raw_p2_perks:
			p2_perks.append(str(pk2))

	if cfg.has("p1_mods_bytes"):
		mods_p1 = BuildResolver.FighterMods.unpack_mods(cfg["p1_mods_bytes"] as PackedByteArray)
	else:
		mods_p1 = BuildResolver.resolve_mods(str(cfg.get("p1_body", "balanced")), mode, p1_perks, bool(cfg.get("p1_special_b", false)))
	if cfg.has("p2_mods_bytes"):
		mods_p2 = BuildResolver.FighterMods.unpack_mods(cfg["p2_mods_bytes"] as PackedByteArray)
	else:
		mods_p2 = BuildResolver.resolve_mods(str(cfg.get("p2_body", "balanced")), mode, p2_perks, bool(cfg.get("p2_special_b", false)))

	loadout_p1 = BuildResolver.merge_hybrid_styles(
		move_db,
		str(cfg.get("p1_style1", "dirty_boxing")),
		str(cfg.get("p1_style2", "streetfighting")),
		str(cfg.get("p1_ultimate_id", "datu_grave_shift")),
		mods_p1.use_special_b != 0
	)
	loadout_p2 = BuildResolver.merge_hybrid_styles(
		move_db,
		str(cfg.get("p2_style1", "wrestling")),
		str(cfg.get("p2_style2", "streetfighting")),
		str(cfg.get("p2_ultimate_id", "braga_port_hook")),
		mods_p2.use_special_b != 0
	)

	p1_rounds_won = 0
	p2_rounds_won = 0
	frame_num = 0
	reset_round(0)


func reset_round(pos_preset: int = 0) -> void:
	hitstop_frames = 0
	hitstop_owner = -1
	super_flash_frames = 0
	super_flash_owner = -1
	round_timer = CombatState.DEFAULT_ROUND_FRAMES
	phase = CombatState.PHASE_FIGHT
	round_winner = -1
	crowd_cooldown_frames = 0

	p1 = CombatState.FighterState.new()
	p2 = CombatState.FighterState.new()
	p1.apply_hurtbox_class(mods_p1.hurtbox_class)
	p2.apply_hurtbox_class(mods_p2.hurtbox_class)
	p1.max_hp = (CombatState.DEFAULT_MAX_HP * mods_p1.max_hp_permille) / 1000
	p2.max_hp = (CombatState.DEFAULT_MAX_HP * mods_p2.max_hp_permille) / 1000
	p1.hp = p1.max_hp
	p2.hp = p2.max_hp
	p1.max_guard = (CombatState.DEFAULT_MAX_GUARD * mods_p1.max_guard_permille) / 1000
	p2.max_guard = (CombatState.DEFAULT_MAX_GUARD * mods_p2.max_guard_permille) / 1000
	p1.guard = p1.max_guard
	p2.guard = p2.max_guard

	apply_position_preset(pos_preset)
	clear_events()


func apply_position_preset(pos_preset: int) -> void:
	## 0 = CENTER, 1 = LEFT WALL, 2 = RIGHT CROWD
	if pos_preset == 1:
		p1.x = CombatState.STAGE_MIN_X + 180000
		p2.x = CombatState.STAGE_MIN_X + 70000
		p1.facing = -1
		p2.facing = 1
	elif pos_preset == 2:
		p1.x = CombatState.STAGE_MAX_X - 180000
		p2.x = CombatState.STAGE_MAX_X - 70000
		p1.facing = 1
		p2.facing = -1
	else:
		p1.x = -140000
		p2.x = 140000
		p1.facing = 1
		p2.facing = -1
	p1.y = 0; p1.vx = 0; p1.vy = 0; p1.state = CombatState.STATE_IDLE; p1.state_frame = 0; p1.stun_frames = 0
	p2.y = 0; p2.vx = 0; p2.vy = 0; p2.state = CombatState.STATE_IDLE; p2.state_frame = 0; p2.stun_frames = 0
	p1.move_num_id = 0; p1.move_frame = 0; p1.move_hit_group_mask = 0; p1.combo_count = 0; p1.combo_damage = 0
	p2.move_num_id = 0; p2.move_frame = 0; p2.move_hit_group_mask = 0; p2.combo_count = 0; p2.combo_damage = 0
	p1.combo_wall_splat_used = 0; p1.combo_crowd_shove_used = 0; p1.combo_scale_permille = 1000
	p2.combo_wall_splat_used = 0; p2.combo_crowd_shove_used = 0; p2.combo_scale_permille = 1000
	crowd_cooldown_frames = 0


func _emit(ev_type: int, actor: int, value: int = 0, extra: int = 0, text: String = "") -> void:
	var slot: int = (_ev_head + _ev_count) % EVENT_RING_SIZE
	if _ev_count >= EVENT_RING_SIZE:
		_ev_head = (_ev_head + 1) % EVENT_RING_SIZE
	else:
		_ev_count += 1
	_ev_ring[slot] = {
		"type": ev_type,
		"actor": actor,
		"value": value,
		"extra": extra,
		"text": text,
		"frame": frame_num,
	}


func drain_events() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i: int in range(_ev_count):
		out.append(_ev_ring[(_ev_head + i) % EVENT_RING_SIZE])
	_ev_head = 0
	_ev_count = 0
	return out


func clear_events() -> void:
	_ev_head = 0
	_ev_count = 0


func get_fighter(idx: int) -> CombatState.FighterState:
	return p1 if idx == 0 else p2


func get_mods(idx: int) -> BuildResolver.FighterMods:
	return mods_p1 if idx == 0 else mods_p2


func get_loadout(idx: int) -> Dictionary:
	return loadout_p1 if idx == 0 else loadout_p2


func step(raw_p1_mask: int, raw_p2_mask: int) -> void:
	var m1: int = raw_p1_mask & CombatState.MASK_ALL_BITS
	var m2: int = raw_p2_mask & CombatState.MASK_ALL_BITS
	frame_num += 1

	if crowd_cooldown_frames > 0:
		crowd_cooldown_frames -= 1

	# Capture rising-edge cancel buffers even during hitstop / super flash!
	_capture_buffer(p1, m1)
	_capture_buffer(p2, m2)

	# Super flash freezes opponent & timer (18f)
	if super_flash_frames > 0:
		super_flash_frames -= 1
		if super_flash_frames == 0:
			var owner: CombatState.FighterState = p1 if super_flash_owner == 0 else p2
			if owner.state == CombatState.STATE_FINISHER_FLASH:
				owner.state = CombatState.STATE_FINISHER_START
				owner.state_frame = 0
				owner.move_frame = 0
				owner.move_did_hit = 0
				owner.move_did_block = 0
				owner.move_hit_group_mask = 0
				owner.finisher_starter_connected = 0
				owner.finisher_executed = 0
		p1.prev_input_mask = m1
		p2.prev_input_mask = m2
		return

	# Hitstop freezes simulation motion while preserving 6f cancel buffer
	if hitstop_frames > 0:
		hitstop_frames -= 1
		if hitstop_frames == 0:
			hitstop_owner = -1
		p1.prev_input_mask = m1
		p2.prev_input_mask = m2
		return

	if phase != CombatState.PHASE_FIGHT:
		p1.state_frame += 1
		p2.state_frame += 1
		p1.prev_input_mask = m1
		p2.prev_input_mask = m2
		return

	# Decrement active buffer TTL on live frames
	_tick_buffer_ttl(p1)
	_tick_buffer_ttl(p2)

	# Update facing strictly when grounded and actionable (or idle/crouch/walk)
	_update_facing(p1, p2)
	_update_facing(p2, p1)

	# Process Guard Cancel Shove first (during blockstun, costs 25000 Hype)
	_check_guard_cancel(0, p1, p2, m1)
	_check_guard_cancel(1, p2, p1, m2)

	# Advance fighter state machines
	_advance_fighter(0, p1, p2, m1, mods_p1, loadout_p1)
	_advance_fighter(1, p2, p1, m2, mods_p2, loadout_p2)

	# Physics & floor/wall integration
	_integrate_fighter(0, p1, p2)
	_integrate_fighter(1, p2, p1)

	# Resolve pushbox separation (grounded & airborne horizontal nudge)
	_resolve_pushboxes()

	# Re-clamp stage boundaries after pushbox separation
	_clamp_stage(p1)
	_clamp_stage(p2)

	# Combat resolution: P1 vs P2 then P2 vs P1 (deterministic order!)
	_resolve_finisher_cinematic(0, p1, p2, mods_p1, loadout_p1)
	_resolve_finisher_cinematic(1, p2, p1, mods_p2, loadout_p2)

	_resolve_attack(0, p1, p2, m2, mods_p1, mods_p2, loadout_p1)
	_resolve_attack(1, p2, p1, m1, mods_p2, mods_p1, loadout_p2)

	# Re-clamp after knockback / throw pushes
	_clamp_stage(p1)
	_clamp_stage(p2)

	# Regenerate guard gauge slowly when neutral
	_regen_guard(p1)
	_regen_guard(p2)

	# Round timer
	if not infinite_timer and round_timer > 0:
		round_timer -= 1
		if round_timer == 0:
			_finish_round_timeout()

	# Auto-refill in practice mode when both fighters return to neutral
	if auto_refill_training and phase == CombatState.PHASE_FIGHT:
		if p1.combo_count == 0 and _is_neutral_state(p2.state):
			p2.hp = p2.max_hp
			p2.guard = p2.max_guard
		if p2.combo_count == 0 and _is_neutral_state(p1.state):
			p1.hp = p1.max_hp
			p1.guard = p1.max_guard

	# Clean KO check (always at 0 HP!)
	if phase == CombatState.PHASE_FIGHT:
		if p1.hp <= 0 or p2.hp <= 0:
			_trigger_ko()

	p1.prev_input_mask = m1
	p2.prev_input_mask = m2


func _capture_buffer(f: CombatState.FighterState, cur_mask: int) -> void:
	var pressed: int = cur_mask & (~f.prev_input_mask)
	var atk_bits: int = CombatState.BIT_L | CombatState.BIT_H | CombatState.BIT_K | CombatState.BIT_G | CombatState.BIT_FINISHER
	if (pressed & atk_bits) != 0:
		# Preserve directional bits with rising attack press for 6f cancel buffer
		f.buffered_input_mask = (cur_mask & 0x0F) | (pressed & atk_bits)
		f.buffer_ttl = CombatState.CANCEL_BUFFER_FRAMES


func _tick_buffer_ttl(f: CombatState.FighterState) -> void:
	if f.buffer_ttl > 0:
		f.buffer_ttl -= 1
		if f.buffer_ttl == 0:
			f.buffered_input_mask = 0


func _update_facing(f: CombatState.FighterState, opp: CombatState.FighterState) -> void:
	if f.y == 0 and f.state in [CombatState.STATE_IDLE, CombatState.STATE_WALK_FWD, CombatState.STATE_WALK_BACK, CombatState.STATE_CROUCH]:
		if opp.x > f.x:
			f.facing = 1
		elif opp.x < f.x:
			f.facing = -1


func _is_neutral_state(st: int) -> bool:
	return st in [CombatState.STATE_IDLE, CombatState.STATE_WALK_FWD, CombatState.STATE_WALK_BACK, CombatState.STATE_CROUCH]


func _dir_bits(f: CombatState.FighterState, mask: int) -> Dictionary:
	var fwd_bit: int = CombatState.BIT_RIGHT if f.facing == 1 else CombatState.BIT_LEFT
	var back_bit: int = CombatState.BIT_LEFT if f.facing == 1 else CombatState.BIT_RIGHT
	return {
		"fwd": (mask & fwd_bit) != 0,
		"back": (mask & back_bit) != 0,
		"down": (mask & CombatState.BIT_DOWN) != 0,
		"up": (mask & CombatState.BIT_UP) != 0,
	}


func _check_guard_cancel(actor: int, f: CombatState.FighterState, opp: CombatState.FighterState, cur_mask: int) -> void:
	if f.state != CombatState.STATE_BLOCKSTUN or f.hype < CombatState.GUARD_CANCEL_COST:
		return
	var d: Dictionary = _dir_bits(f, cur_mask)
	var pressed: int = cur_mask & (~f.prev_input_mask)
	if bool(d["back"]) and (pressed & CombatState.BIT_G) != 0:
		f.hype -= CombatState.GUARD_CANCEL_COST
		f.state = CombatState.STATE_GUARD_CANCEL
		f.state_frame = 0
		f.stun_frames = 0
		f.move_frame = 0
		f.move_did_hit = 0
		f.invuln_frames = CombatState.GUARD_CANCEL_STARTUP
		f.vx = 0
		f.buffered_input_mask = 0
		f.buffer_ttl = 0
		_emit(CombatState.EVT_GUARD_CANCEL, actor, 0, opp.x, "GUARD CANCEL!")


func _try_select_move_from_mask(f: CombatState.FighterState, mask: int, pressed: int, loadout: Dictionary, require_press: bool) -> Dictionary:
	var d: Dictionary = _dir_bits(f, mask)
	var slots: Dictionary = loadout.get("slots", {}) as Dictionary

	var wants_finisher: bool = ((pressed & CombatState.BIT_FINISHER) != 0) or (
		(mask & (CombatState.BIT_H | CombatState.BIT_G)) == (CombatState.BIT_H | CombatState.BIT_G) and (pressed & (CombatState.BIT_H | CombatState.BIT_G)) != 0
	)
	if not require_press and (mask & CombatState.BIT_FINISHER) != 0:
		wants_finisher = true
	if wants_finisher and f.hype >= CombatState.MAX_HYPE:
		var ult_num: int = int(loadout.get("ultimate_num_id", 0))
		if ult_num > 0:
			return {"is_finisher": true, "num_id": ult_num, "key": "FINISHER"}

	var btn_check: int = pressed if require_press else mask
	var key: String = ""
	if (btn_check & CombatState.BIT_G) != 0:
		if bool(d["down"]):
			key = "2G"
		elif bool(d["back"]):
			key = "4G"
		elif bool(d["fwd"]):
			key = "6G"
		else:
			key = "5G"
	elif (btn_check & CombatState.BIT_H) != 0:
		if bool(d["down"]):
			key = "2H"
		elif bool(d["fwd"]):
			key = "6H"
		else:
			key = "5H"
	elif (btn_check & CombatState.BIT_K) != 0:
		key = "2K" if bool(d["down"]) else "5K"
	elif (btn_check & CombatState.BIT_L) != 0:
		if bool(d["down"]):
			key = "2L"
		elif bool(d["fwd"]):
			key = "6L"
		else:
			key = "5L"

	if key.is_empty() or not slots.has(key):
		return {}
	return {"is_finisher": false, "num_id": int(slots[key]), "key": key}


func _can_cancel_into(attacker: CombatState.FighterState, cur_mv: Dictionary, next_pick: Dictionary) -> bool:
	if cur_mv.is_empty() or next_pick.is_empty():
		return false
	if attacker.move_did_hit == 0 and attacker.move_did_block == 0:
		return false
	var props: int = int(cur_mv["props"])
	if attacker.move_did_block != 0 and attacker.move_did_hit == 0:
		if (props & MoveDB.PROP_NO_BLOCK_CANCEL) != 0:
			return false
		if (props & MoveDB.PROP_CANCEL_ON_HIT) != 0 and (props & MoveDB.PROP_CANCEL_ON_BLOCK) == 0:
			return false

	# T5 Finisher can cancel from T1..T4
	if bool(next_pick["is_finisher"]):
		return attacker.hype >= CombatState.MAX_HYPE and int(cur_mv["cancel_tier"]) >= 1

	var next_mv: Dictionary = move_db.get_move(int(next_pick["num_id"]))
	if next_mv.is_empty():
		return false
	var cur_tier: int = int(cur_mv["cancel_tier"])
	var next_tier: int = int(next_mv["cancel_tier"])
	if cur_tier <= 0 or next_tier <= 0:
		return false

	# Special rule: 5L -> 5L once!
	if str(cur_mv["input"]) == "5L" and str(next_mv["input"]) == "5L":
		return attacker.move_chain_5l_used == 0

	# Cancel ladder: T1 -> T2 -> T3 -> T4 -> T5 (strictly upward tier!)
	return next_tier > cur_tier


func _start_attack(actor: int, f: CombatState.FighterState, pick: Dictionary, loadout: Dictionary, is_chain_5l: bool = false) -> void:
	f.buffered_input_mask = 0
	f.buffer_ttl = 0
	f.move_hit_group_mask = 0
	f.move_did_hit = 0
	f.move_did_block = 0
	f.move_frame = 0
	f.state_frame = 0
	f.move_chain_5l_used = 1 if is_chain_5l else 0

	if bool(pick["is_finisher"]):
		var ult: Dictionary = move_db.get_ultimate_by_num_id(int(pick["num_id"]))
		if ult.is_empty():
			return
		f.hype = 0
		f.state = CombatState.STATE_FINISHER_FLASH
		f.move_is_finisher = 1
		f.move_num_id = int(ult["num_id"])
		f.move_finisher_beat_idx = 0
		f.finisher_phase2_hits = 0
		f.finisher_starter_connected = 0
		f.finisher_executed = 0
		f.last_move_startup = int(ult["starter_startup"])
		f.last_move_active = int(ult["starter_active"])
		f.last_move_recovery = int(ult["starter_recovery_whiff"])
		super_flash_frames = int(ult["super_flash_frames"])
		super_flash_owner = actor
		f.vx = 0
		_emit(CombatState.EVT_FINISHER_FLASH, actor, super_flash_frames, int(ult["num_id"]), str(ult["display_name"]))
		return

	var mv: Dictionary = move_db.get_move(int(pick["num_id"]))
	if mv.is_empty():
		return
	f.move_is_finisher = 0
	f.move_num_id = int(mv["num_id"])
	f.last_move_startup = int(mv["startup"])
	f.last_move_active = int(mv["active"])
	f.last_move_recovery = int(mv["recovery"])
	var props: int = int(mv["props"])
	f.armor_hits_left = 1 if int(mv["armor_end"]) > 0 else 0
	if int(mv["height"]) == MoveDB.HEIGHT_PARRY:
		f.state = CombatState.STATE_PARRY
	else:
		f.state = CombatState.STATE_ATTACK
	if (props & MoveDB.PROP_ADVANCING) != 0:
		f.vx = f.facing * 4200
	else:
		f.vx = 0
	_emit(CombatState.EVT_MOVE_START, actor, f.move_num_id, int(mv["height"]), str(mv["input"]))


func _advance_fighter(actor: int, f: CombatState.FighterState, opp: CombatState.FighterState, cur_mask: int, mods: BuildResolver.FighterMods, loadout: Dictionary) -> void:
	f.state_frame += 1
	if f.invuln_frames > 0:
		f.invuln_frames -= 1
	if f.throw_tech_window > 0:
		f.throw_tech_window -= 1
	if f.backdash_tap_timer > 0:
		f.backdash_tap_timer -= 1
	if f.dash_fwd_tap_timer > 0:
		f.dash_fwd_tap_timer -= 1

	var d: Dictionary = _dir_bits(f, cur_mask)
	var pressed: int = cur_mask & (~f.prev_input_mask)
	var back_edge: bool = bool(d["back"]) and f.last_back_held == 0
	var fwd_edge: bool = bool(d["fwd"]) and f.last_fwd_held == 0
	f.last_back_held = 1 if bool(d["back"]) else 0
	f.last_fwd_held = 1 if bool(d["fwd"]) else 0

	match f.state:
		CombatState.STATE_IDLE, CombatState.STATE_WALK_FWD, CombatState.STATE_WALK_BACK, CombatState.STATE_CROUCH:
			# Clear combo counter on victim when returning to neutral
			if opp.state not in [CombatState.STATE_HITSTUN, CombatState.STATE_LAUNCH, CombatState.STATE_WALL_SPLAT, CombatState.STATE_CROWD_SHOVED, CombatState.STATE_GUARD_BREAK, CombatState.STATE_THROWN, CombatState.STATE_FINISHER_CINEMATIC]:
				f.combo_count = 0
				f.combo_damage = 0
				f.combo_wall_splat_used = 0
				f.combo_crowd_shove_used = 0
				f.combo_scale_permille = 1000
			# Check attack start (live press or 6f buffered press)
			var pick: Dictionary = _try_select_move_from_mask(f, cur_mask, pressed, loadout, true)
			if pick.is_empty() and f.buffer_ttl > 0:
				pick = _try_select_move_from_mask(f, f.buffered_input_mask, f.buffered_input_mask, loadout, false)
			if not pick.is_empty():
				_start_attack(actor, f, pick, loadout, false)
				return
			# Double-tap dash / backdash
			if back_edge:
				if f.backdash_tap_timer > 0:
					f.backdash_tap_timer = 0
					f.state = CombatState.STATE_BACKDASH
					f.state_frame = 0
					f.invuln_frames = mods.backdash_invuln_frames
					f.vx = -f.facing * ((CombatState.BACKDASH_VX * mods.dash_dist_permille) / 1000)
					_emit(CombatState.EVT_BACKDASH, actor, mods.backdash_invuln_frames)
					return
				f.backdash_tap_timer = DASH_TAP_WINDOW
			if fwd_edge:
				if f.dash_fwd_tap_timer > 0:
					f.dash_fwd_tap_timer = 0
					f.state = CombatState.STATE_DASH_FWD
					f.state_frame = 0
					f.vx = f.facing * ((CombatState.DASH_FWD_VX * mods.dash_dist_permille) / 1000)
					return
				f.dash_fwd_tap_timer = DASH_TAP_WINDOW

			if bool(d["up"]) and f.y == 0:
				f.state = CombatState.STATE_JUMP
				f.state_frame = 0
				f.vy = CombatState.JUMP_VY_FP
				if bool(d["fwd"]):
					f.vx = f.facing * 5200
				elif bool(d["back"]):
					f.vx = -f.facing * 4800
				else:
					f.vx = 0
			elif bool(d["down"]):
				f.state = CombatState.STATE_CROUCH
				f.vx = 0
			elif bool(d["fwd"]):
				f.state = CombatState.STATE_WALK_FWD
				f.vx = f.facing * ((CombatState.WALK_FWD_VX * mods.move_speed_permille) / 1000)
			elif bool(d["back"]):
				f.state = CombatState.STATE_WALK_BACK
				f.vx = -f.facing * ((CombatState.WALK_BACK_VX * mods.move_speed_permille) / 1000)
			else:
				f.state = CombatState.STATE_IDLE
				f.vx = 0

		CombatState.STATE_DASH_FWD:
			var dash_pick: Dictionary = _try_select_move_from_mask(f, cur_mask, pressed, loadout, true)
			if not dash_pick.is_empty():
				_start_attack(actor, f, dash_pick, loadout, false)
				return
			if f.state_frame >= CombatState.DASH_FWD_FRAMES:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0

		CombatState.STATE_BACKDASH:
			if f.state_frame >= CombatState.BACKDASH_FRAMES:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0

		CombatState.STATE_JUMP:
			# Airborne stays committed until landing
			pass

		CombatState.STATE_ATTACK:
			f.move_frame += 1
			var mv: Dictionary = move_db.get_move(f.move_num_id)
			if mv.is_empty():
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				return
			# Jump cancel on hit for 2H anti-air
			if f.move_did_hit != 0 and (int(mv["props"]) & MoveDB.PROP_JUMP_CANCEL_ON_HIT) != 0 and bool(d["up"]) and f.y == 0:
				f.state = CombatState.STATE_JUMP
				f.state_frame = 0
				f.vy = CombatState.JUMP_VY_FP
				f.vx = f.facing * 4200
				return
			# Cancel ladder + 6f buffer!
			if f.move_did_hit != 0 or f.move_did_block != 0:
				var c_pick: Dictionary = _try_select_move_from_mask(f, cur_mask, pressed, loadout, true)
				if c_pick.is_empty() and f.buffer_ttl > 0:
					c_pick = _try_select_move_from_mask(f, f.buffered_input_mask, f.buffered_input_mask, loadout, false)
				if not c_pick.is_empty() and _can_cancel_into(f, mv, c_pick):
					var is_5l_chain: bool = (not bool(c_pick["is_finisher"])) and str(mv["input"]) == "5L" and str(c_pick["key"]) == "5L"
					_start_attack(actor, f, c_pick, loadout, is_5l_chain)
					return

			var total_f: int = int(mv["startup"]) + int(mv["active"]) + int(mv["recovery"])
			if f.move_frame == int(mv["startup"]) + int(mv["active"]) and f.move_did_hit == 0 and f.move_did_block == 0:
				_emit(CombatState.EVT_WHIFF, actor, f.move_num_id)
			if f.move_frame >= total_f:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.move_num_id = 0
				f.vx = 0
				f.armor_hits_left = 0

		CombatState.STATE_PARRY:
			f.move_frame += 1
			var pmv: Dictionary = move_db.get_move(f.move_num_id)
			var ptotal: int = int(pmv.get("startup", 3)) + int(pmv.get("active", 12)) + int(pmv.get("recovery", 22))
			if f.move_frame >= ptotal:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.move_num_id = 0

		CombatState.STATE_GUARD_CANCEL:
			f.move_frame += 1
			var gc_total: int = CombatState.GUARD_CANCEL_STARTUP + CombatState.GUARD_CANCEL_ACTIVE + CombatState.GUARD_CANCEL_RECOVERY
			if f.move_frame >= CombatState.GUARD_CANCEL_STARTUP and f.move_frame < CombatState.GUARD_CANCEL_STARTUP + CombatState.GUARD_CANCEL_ACTIVE and f.move_did_hit == 0:
				var dist: int = absi(f.x - opp.x)
				if dist <= 132000:
					f.move_did_hit = 1
					var shove_dist: int = 13600 if mods.shove_dist_penalty == 0 else 12500
					opp.vx = f.facing * shove_dist
					opp.vy = 0
					opp.state = CombatState.STATE_BLOCKSTUN
					opp.stun_frames = 14
					opp.state_frame = 0
					opp.move_num_id = 0
					hitstop_frames = 6
					hitstop_owner = 1 - actor
			if f.move_frame >= gc_total:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0

		CombatState.STATE_FINISHER_START:
			f.move_frame += 1
			var ult: Dictionary = move_db.get_ultimate_by_num_id(f.move_num_id)
			if ult.is_empty():
				f.state = CombatState.STATE_IDLE
				return
			var rec: int = int(ult["starter_recovery_block"]) if f.move_did_block != 0 else int(ult["starter_recovery_whiff"])
			var tot: int = int(ult["starter_startup"]) + int(ult["starter_active"]) + rec
			if f.move_frame >= tot:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.move_num_id = 0
				f.move_is_finisher = 0

		CombatState.STATE_FINISHER_CINEMATIC:
			f.move_frame += 1
			var cult: Dictionary = move_db.get_ultimate_by_num_id(f.move_num_id)
			var total_c: int = int(cult.get("phase2_total_frames", 114))
			if f.move_frame >= total_c:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.move_num_id = 0
				f.move_is_finisher = 0
				if opp.state == CombatState.STATE_THROWN and opp.hp > 0:
					opp.state = CombatState.STATE_KNOCKDOWN
					opp.state_frame = 0
					opp.stun_frames = CombatState.KNOCKDOWN_FRAMES

		CombatState.STATE_HITSTUN, CombatState.STATE_BLOCKSTUN:
			f.stun_frames -= 1
			f.vx = (f.vx * 820) / 1000
			if f.stun_frames <= 0:
				f.state = CombatState.STATE_CROUCH if bool(d["down"]) else CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0
				f.counter_hit_flag = 0

		CombatState.STATE_GUARD_BREAK:
			f.stun_frames -= 1
			f.vx = (f.vx * 820) / 1000
			if f.stun_frames <= 0:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.guard = f.max_guard / 2
				f.guard_crush_flag = 0

		CombatState.STATE_WALL_SPLAT:
			f.stun_frames -= 1
			f.vx = 0
			f.vy = 0
			if f.stun_frames <= 0:
				f.state = CombatState.STATE_KNOCKDOWN
				f.state_frame = 0
				f.stun_frames = CombatState.KNOCKDOWN_FRAMES / 2

		CombatState.STATE_CROWD_SHOVED:
			f.stun_frames -= 1
			if f.stun_frames <= 0 and f.y == 0:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0

		CombatState.STATE_LAUNCH:
			if f.y == 0 and f.vy <= 0 and f.state_frame > 3:
				f.state = CombatState.STATE_KNOCKDOWN
				f.state_frame = 0
				f.stun_frames = CombatState.KNOCKDOWN_FRAMES
				f.vx = 0
				_emit(CombatState.EVT_KNOCKDOWN, actor)

		CombatState.STATE_KNOCKDOWN:
			f.stun_frames -= 1
			f.vx = (f.vx * 780) / 1000
			if f.stun_frames <= 0:
				f.state = CombatState.STATE_WAKEUP
				f.state_frame = 0
				f.wakeup_frames = 0
				f.juggle_count = 0
				f.combo_count = 0
				f.combo_damage = 0
				f.combo_wall_splat_used = 0
				f.combo_crowd_shove_used = 0
				f.combo_scale_permille = 1000

		CombatState.STATE_WAKEUP:
			f.wakeup_frames += 1
			if f.wakeup_frames >= CombatState.WAKEUP_TOTAL_FRAMES:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0

		CombatState.STATE_THROWN:
			# Held by attacker throw/finisher until released
			pass

		CombatState.STATE_KO, CombatState.STATE_VICTORY:
			f.vx = (f.vx * 800) / 1000


func _integrate_fighter(actor: int, f: CombatState.FighterState, opp: CombatState.FighterState) -> void:
	f.x += f.vx
	if f.y > 0 or f.vy > 0:
		f.y += f.vy
		f.vy -= CombatState.GRAVITY_FP
		if f.y <= 0:
			f.y = 0
			f.vy = 0
			if f.state == CombatState.STATE_JUMP:
				f.state = CombatState.STATE_IDLE
				f.state_frame = 0
				f.vx = 0
				_emit(CombatState.EVT_LAND, actor)

	# Boundary interactions for launched/knocked-back defenders
	if f.state in [CombatState.STATE_HITSTUN, CombatState.STATE_LAUNCH]:
		var min_x: int = CombatState.STAGE_MIN_X + f.pushbox_half_w
		var max_x: int = CombatState.STAGE_MAX_X - f.pushbox_half_w
		if f.x <= min_x and f.vx <= -5500:
			f.x = min_x
			_trigger_boundary_event(actor, f, opp, left_boundary, 1)
		elif f.x >= max_x and f.vx >= 5500:
			f.x = max_x
			_trigger_boundary_event(actor, f, opp, right_boundary, -1)


func _trigger_boundary_event(victim_idx: int, victim: CombatState.FighterState, attacker: CombatState.FighterState, btype: int, bounce_dir: int) -> void:
	var att_mods: BuildResolver.FighterMods = mods_p1 if victim_idx == 1 else mods_p2
	if btype == CombatState.BOUNDARY_WALL:
		if attacker.combo_wall_splat_used == 0:
			attacker.combo_wall_splat_used = 1
			victim.state = CombatState.STATE_WALL_SPLAT
			victim.state_frame = 0
			victim.stun_frames = CombatState.WALL_SPLAT_FRAMES
			victim.vx = 0
			victim.vy = 0
			var hype_gain: int = 8000 if att_mods.highlight_hype_bonus == 0 else (8000 * 1180) / 1000
			_add_hype(attacker, att_mods, hype_gain)
			_emit(CombatState.EVT_WALL_SPLAT, victim_idx, CombatState.WALL_SPLAT_FRAMES, bounce_dir, "WALL SPLAT!")
		else:
			victim.vx = bounce_dir * 2400
	else:
		# BOUNDARY_CROWD: 1-per-combo Crowd Shove with 600f (10s) stage cooldown
		if crowd_cooldown_frames == 0 and attacker.combo_crowd_shove_used == 0:
			attacker.combo_crowd_shove_used = 1
			crowd_cooldown_frames = CombatState.CROWD_COOLDOWN_FRAMES
			victim.state = CombatState.STATE_CROWD_SHOVED
			victim.state_frame = 0
			victim.stun_frames = CombatState.CROWD_SHOVE_STUN_FRAMES
			victim.vx = bounce_dir * 9500
			victim.vy = 4800
			var c_hype: int = 10000 if att_mods.highlight_hype_bonus == 0 else (10000 * 1180) / 1000
			_add_hype(attacker, att_mods, c_hype)
			_emit(CombatState.EVT_CROWD_SHOVE, victim_idx, CombatState.CROWD_COOLDOWN_FRAMES, bounce_dir, "CROWD SHOVE!")
		else:
			victim.vx = bounce_dir * 2400


func _resolve_pushboxes() -> void:
	if p1.state == CombatState.STATE_THROWN or p2.state == CombatState.STATE_THROWN:
		return
	if p1.state == CombatState.STATE_FINISHER_CINEMATIC or p2.state == CombatState.STATE_FINISHER_CINEMATIC:
		return
	var min_sep: int = p1.pushbox_half_w + p2.pushbox_half_w
	var dx: int = p2.x - p1.x
	var abs_dx: int = absi(dx)
	if abs_dx < min_sep and absi(p1.y - p2.y) < 120000:
		var push_amt: int = (min_sep - abs_dx) / 2 + 1
		var dir: int = 1 if dx >= 0 else -1
		p1.x -= dir * push_amt
		p2.x += dir * push_amt


func _clamp_stage(f: CombatState.FighterState) -> void:
	var min_x: int = CombatState.STAGE_MIN_X + f.pushbox_half_w
	var max_x: int = CombatState.STAGE_MAX_X - f.pushbox_half_w
	if f.x < min_x:
		f.x = min_x
	elif f.x > max_x:
		f.x = max_x


func _compute_hitbox_world(f: CombatState.FighterState, hx_min: int, hx_max: int, hy_min: int, hy_max: int) -> Array[int]:
	var x1: int = f.x + hx_min if f.facing == 1 else f.x - hx_max
	var x2: int = f.x + hx_max if f.facing == 1 else f.x - hx_min
	return [mini(x1, x2), maxi(x1, x2), f.y + hy_min, f.y + hy_max]


func _compute_hurtbox_world(f: CombatState.FighterState) -> Array[int]:
	var h: int = f.hurtbox_h
	if f.state == CombatState.STATE_CROUCH:
		h = (h * 680) / 1000
	return [f.x - f.hurtbox_half_w, f.x + f.hurtbox_half_w, f.y, f.y + h]


static func _rects_overlap(a: Array[int], b: Array[int]) -> bool:
	return a[0] <= b[1] and a[1] >= b[0] and a[2] <= b[3] and a[3] >= b[2]


func _can_block(def: CombatState.FighterState, def_mask: int, height_int: int) -> bool:
	if height_int == MoveDB.HEIGHT_THROW:
		return false
	if def.state not in [CombatState.STATE_IDLE, CombatState.STATE_WALK_BACK, CombatState.STATE_CROUCH, CombatState.STATE_BLOCKSTUN]:
		return false
	var dd: Dictionary = _dir_bits(def, def_mask)
	if not bool(dd["back"]) and def.state != CombatState.STATE_BLOCKSTUN:
		return false
	if height_int == MoveDB.HEIGHT_LOW and not bool(dd["down"]):
		return false
	if height_int == MoveDB.HEIGHT_OVERHEAD and bool(dd["down"]):
		return false
	return true


func _add_hype(f: CombatState.FighterState, mods: BuildResolver.FighterMods, base_amount: int) -> void:
	var gain: int = (base_amount * mods.hype_gain_permille) / 1000
	f.hype = mini(CombatState.MAX_HYPE, f.hype + gain)


func _regen_guard(f: CombatState.FighterState) -> void:
	if f.guard < f.max_guard and f.state in [CombatState.STATE_IDLE, CombatState.STATE_WALK_FWD, CombatState.STATE_CROUCH]:
		f.guard = mini(f.max_guard, f.guard + GUARD_REGEN_PER_FRAME)


func _resolve_finisher_cinematic(actor: int, att: CombatState.FighterState, def: CombatState.FighterState, att_mods: BuildResolver.FighterMods, _loadout: Dictionary) -> void:
	if att.state != CombatState.STATE_FINISHER_CINEMATIC:
		return
	var ult: Dictionary = move_db.get_ultimate_by_num_id(att.move_num_id)
	if ult.is_empty():
		return
	var beats: Array = ult.get("beats", []) as Array
	while att.move_finisher_beat_idx < beats.size():
		var bd: Dictionary = beats[att.move_finisher_beat_idx] as Dictionary
		if att.move_frame >= int(bd["frame"]):
			att.move_finisher_beat_idx += 1
			var is_final: bool = int(bd.get("is_final_blow", 0)) != 0
			# Under-15% Execute BEFORE final blow damage!
			if is_final and int(ult["execute_eligible"]) != 0 and def.hp > 0:
				var exec_thresh: int = (def.max_hp * CombatState.EXECUTE_HP_PERMILLE) / 1000
				if def.hp <= exec_thresh:
					att.finisher_executed = 1
					def.hp = 0
					_emit(CombatState.EVT_EXECUTE, 1 - actor, int(bd.get("cam_zoom_permille", 1320)), int(bd.get("shake_px", 14)), "EXECUTE!")
					_emit(CombatState.EVT_FINISHER_BEAT, actor, int(bd.get("cam_zoom_permille", 1320)), int(bd.get("shake_px", 14)), str(bd.get("sfx", "ko_drop")))
					continue

			var floor_p: int = maxi(CombatState.FINISHER_SCALING_FLOOR_PERMILLE, int(ult.get("scaling_floor_permille", 500)))
			var eff_scale: int = maxi(floor_p, att.combo_scale_permille)
			var raw_dmg: int = int(bd["dmg"])
			var dmg: int = (raw_dmg * eff_scale) / 1000
			dmg = (dmg * att_mods.strike_damage_permille) / 1000
			def.hp = maxi(0, def.hp - dmg)
			att.combo_count += 1
			att.combo_damage += dmg
			att.finisher_phase2_hits += 1
			hitstop_frames = int(bd.get("hitstop", 6))
			hitstop_owner = 1 - actor
			_emit(CombatState.EVT_FINISHER_BEAT, actor, int(bd.get("cam_zoom_permille", 1160)), int(bd.get("shake_px", 6)), str(bd.get("sfx", "hit_heavy_1")))
			if is_final:
				def.state = CombatState.STATE_LAUNCH
				def.state_frame = 0
				def.vx = att.facing * int(bd.get("knockback_vx", 13500))
				def.vy = int(bd.get("knockback_vy", 4500))
		else:
			break


func _resolve_attack(actor: int, att: CombatState.FighterState, def: CombatState.FighterState, def_mask: int, att_mods: BuildResolver.FighterMods, def_mods: BuildResolver.FighterMods, _loadout: Dictionary) -> void:
	if att.state == CombatState.STATE_FINISHER_START:
		_resolve_finisher_starter(actor, att, def, def_mask, att_mods, def_mods)
		return
	if att.state != CombatState.STATE_ATTACK:
		return
	var mv: Dictionary = move_db.get_move(att.move_num_id)
	if mv.is_empty():
		return
	var startup: int = int(mv["startup"])
	var active: int = int(mv["active"])
	if att.move_frame < startup or att.move_frame >= startup + active:
		return

	# Locate multi-hit segment bit from active offset
	var active_rel: int = att.move_frame - startup
	var segs: Array = mv["hit_segments"] as Array
	var seg_idx: int = -1
	var seg_bit: int = 0
	for s: Variant in segs:
		var sd: Dictionary = s as Dictionary
		if active_rel >= int(sd["start"]) and active_rel <= int(sd["end"]):
			seg_idx = int(sd["idx"])
			seg_bit = int(sd["bit"])
			break
	if seg_idx < 0 or (att.move_hit_group_mask & seg_bit) != 0:
		return

	# Defender invulnerability checks
	if def.invuln_frames > 0:
		return
	var mv_height: int = int(mv["height"])
	if mv_height == MoveDB.HEIGHT_THROW:
		# 5f post-wakeup throw protection (WAKEUP frames 0..4)!
		if def.state == CombatState.STATE_WAKEUP and def.wakeup_frames < CombatState.WAKEUP_THROW_PROTECT_FRAMES:
			return
		if def.y > 0 or def.state in [CombatState.STATE_HITSTUN, CombatState.STATE_BLOCKSTUN, CombatState.STATE_KNOCKDOWN, CombatState.STATE_THROWN, CombatState.STATE_WALL_SPLAT, CombatState.STATE_FINISHER_CINEMATIC]:
			return

	# Active strike_invuln check on defender if attacking
	if def.state == CombatState.STATE_ATTACK and mv_height != MoveDB.HEIGHT_THROW:
		var dmv: Dictionary = move_db.get_move(def.move_num_id)
		if not dmv.is_empty() and def.move_frame >= int(dmv["invuln_start"]) and def.move_frame <= int(dmv["invuln_end"]) and int(dmv["invuln_end"]) > 0:
			return

	var hb: Array[int] = _compute_hitbox_world(att, int(mv["hx_min"]), int(mv["hx_max"]), int(mv["hy_min"]), int(mv["hy_max"]))
	var hurt: Array[int] = _compute_hurtbox_world(def)
	if not _rects_overlap(hb, hurt):
		return

	# Mark this segment connected in hit_group_mask!
	att.move_hit_group_mask |= seg_bit

	# Throw resolution + Throw Tech
	if mv_height == MoveDB.HEIGHT_THROW:
		_resolve_throw_hit(actor, att, def, def_mask, mv, att_mods, def_mods)
		return

	# Defender Parry check (4G neutral stance)
	if def.state == CombatState.STATE_PARRY:
		var pmv: Dictionary = move_db.get_move(def.move_num_id)
		if not pmv.is_empty():
			var p_start: int = int(pmv["startup"])
			var p_act: int = int(pmv["active"])
			if def.move_frame >= p_start and def.move_frame < p_start + p_act:
				var pprops: int = int(pmv["props"])
				var parry_ok: bool = mv_height in [MoveDB.HEIGHT_HIGH, MoveDB.HEIGHT_MID, MoveDB.HEIGHT_HIGH_MID]
				if mv_height == MoveDB.HEIGHT_OVERHEAD and (pprops & MoveDB.PROP_PARRY_OVH) != 0:
					parry_ok = true
				if parry_ok:
					att.state = CombatState.STATE_HITSTUN
					att.state_frame = 0
					att.stun_frames = 28
					att.move_num_id = 0
					def.move_did_hit = 1
					var p_hype: int = 12000 if def_mods.highlight_hype_bonus == 0 else (12000 * 1180) / 1000
					_add_hype(def, def_mods, p_hype)
					hitstop_frames = 10
					hitstop_owner = actor
					_emit(CombatState.EVT_PARRY, 1 - actor, int(mv["num_id"]), 0, "PARRY!")
					return

	var seg_count: int = maxi(1, segs.size())
	var seg_dmg_base: int = int(mv["damage"]) / seg_count
	if seg_idx == seg_count - 1:
		seg_dmg_base += int(mv["damage"]) % seg_count
	var seg_guard_base: int = int(mv["guard_damage"]) / seg_count
	if seg_idx == seg_count - 1:
		seg_guard_base += int(mv["guard_damage"]) % seg_count

	# Block vs Hit
	if _can_block(def, def_mask, mv_height):
		att.move_did_block = 1
		var g_dmg: int = (seg_guard_base * att_mods.guard_dmg_permille) / 1000
		g_dmg = (g_dmg * def_mods.guard_drain_taken_permille) / 1000
		def.guard = maxi(0, def.guard - g_dmg)
		_add_hype(att, att_mods, 3500)
		_add_hype(def, def_mods, 2500)
		var push_b: int = 7500 if (int(mv["props"]) & MoveDB.PROP_HEAVY_PUSHBACK) != 0 else 4400
		def.vx = att.facing * push_b
		if def.guard <= 0:
			# Magenta Guard Break (12f hitstop)!
			def.state = CombatState.STATE_GUARD_BREAK
			def.state_frame = 0
			def.stun_frames = CombatState.GUARD_BREAK_STUN
			def.guard_crush_flag = 1
			hitstop_frames = CombatState.GUARD_BREAK_HITSTOP
			hitstop_owner = 1 - actor
			_emit(CombatState.EVT_GUARD_BREAK, 1 - actor, g_dmg, CombatState.GUARD_BREAK_HITSTOP, "GUARD BREAK!")
		else:
			def.state = CombatState.STATE_BLOCKSTUN
			def.state_frame = 0
			def.stun_frames = int(mv["blockstun"])
			att.last_frame_adv = int(mv["block_adv"])
			hitstop_frames = 5 if int(mv["damage"]) < 80000 else 7
			hitstop_owner = 1 - actor
			_emit(CombatState.EVT_BLOCK, 1 - actor, g_dmg, int(mv["blockstun"]), "")
		return

	# Check Armor window on defender
	if def.state == CombatState.STATE_ATTACK and def.armor_hits_left > 0:
		var dmv2: Dictionary = move_db.get_move(def.move_num_id)
		if not dmv2.is_empty() and def.move_frame >= int(dmv2["armor_start"]) and def.move_frame <= int(dmv2["armor_end"]) and int(dmv2["armor_end"]) > 0:
			def.armor_hits_left -= 1
			var chip: int = maxi(1, seg_dmg_base / 2)
			def.hp = maxi(0, def.hp - chip)
			hitstop_frames = 5
			hitstop_owner = 1 - actor
			_emit(CombatState.EVT_HIT, 1 - actor, chip, 0, "ARMOR!")
			return

	# Clean Hit / Counter Hit
	att.move_did_hit = 1
	var is_counter: bool = def.state in [CombatState.STATE_ATTACK, CombatState.STATE_FINISHER_START]
	var dmg: int = (seg_dmg_base * att_mods.strike_damage_permille) / 1000
	if def.state == CombatState.STATE_WALL_SPLAT:
		dmg = (dmg * att_mods.wall_splat_dmg_permille) / 1000
	if is_counter:
		dmg = (dmg * ((1150 * att_mods.counter_dmg_permille) / 1000)) / 1000
	if att.hp * 4 <= att.max_hp:
		dmg = (dmg * att_mods.low_hp_dmg_permille) / 1000
	elif att_mods.high_hp_dmg_penalty != 0 and att.hp * 4 >= att.max_hp * 3:
		dmg = (dmg * 900) / 1000

	# Combo scaling
	var scale_p: int = att.combo_scale_permille
	dmg = (dmg * scale_p) / 1000
	if (int(mv["props"]) & MoveDB.PROP_STARTER_SCALE_850) != 0 and att.combo_count == 0:
		att.combo_scale_permille = maxi(att_mods.combo_floor_permille, 850)
	else:
		att.combo_scale_permille = maxi(att_mods.combo_floor_permille, att.combo_scale_permille - 100)

	def.hp = maxi(0, def.hp - dmg)
	att.combo_count += 1
	att.combo_damage += dmg
	var hit_hype: int = 9000 if (int(mv["props"]) & MoveDB.PROP_EXTRA_HYPE) != 0 else 6500
	_add_hype(att, att_mods, hit_hype)
	_add_hype(def, def_mods, 4000)

	var adv_type: int = int(mv["hit_adv_type"])
	var props: int = int(mv["props"])
	var hstop: int = 5 if int(mv["damage"]) < 65000 else (7 if int(mv["damage"]) < 100000 else 10)
	if is_counter:
		hstop += 2
		def.counter_hit_flag = 1
	hitstop_frames = hstop
	hitstop_owner = 1 - actor

	if adv_type == MoveDB.ADV_LAUNCH:
		def.state = CombatState.STATE_LAUNCH
		def.state_frame = 0
		def.vx = att.facing * 4200
		def.vy = 14800
		def.juggle_count += 1
	elif adv_type == MoveDB.ADV_KD or (props & MoveDB.PROP_HARD_KD) != 0:
		def.state = CombatState.STATE_LAUNCH
		def.state_frame = 0
		def.vx = att.facing * 6800
		def.vy = 8600
	elif adv_type == MoveDB.ADV_SPLAT or (props & MoveDB.PROP_WALL_SPLAT) != 0:
		def.state = CombatState.STATE_HITSTUN
		def.state_frame = 0
		def.stun_frames = 22
		def.vx = att.facing * 12000
		# Check immediate boundary contact!
		if att.facing == 1 and def.x >= CombatState.STAGE_MAX_X - def.pushbox_half_w - 60000:
			def.x = CombatState.STAGE_MAX_X - def.pushbox_half_w
			_trigger_boundary_event(1 - actor, def, att, right_boundary, -1)
		elif att.facing == -1 and def.x <= CombatState.STAGE_MIN_X + def.pushbox_half_w + 60000:
			def.x = CombatState.STAGE_MIN_X + def.pushbox_half_w
			_trigger_boundary_event(1 - actor, def, att, left_boundary, 1)
	else:
		def.state = CombatState.STATE_HITSTUN
		def.state_frame = 0
		var hs: int = int(mv["hitstun"])
		if is_counter:
			hs += 3 + att_mods.counter_hitstun_delta
		def.stun_frames = maxi(8, hs)
		var push_h: int = 8600 if (props & (MoveDB.PROP_HEAVY_PUSHBACK | MoveDB.PROP_WALL_CARRY)) != 0 else 4400
		def.vx = att.facing * push_h
		att.last_frame_adv = int(mv["hit_adv"])

	if is_counter:
		_emit(CombatState.EVT_COUNTER, 1 - actor, dmg, int(mv["num_id"]), "COUNTER!")
	else:
		_emit(CombatState.EVT_HIT, 1 - actor, dmg, int(mv["num_id"]), "")


func _resolve_throw_hit(actor: int, att: CombatState.FighterState, def: CombatState.FighterState, def_mask: int, mv: Dictionary, att_mods: BuildResolver.FighterMods, def_mods: BuildResolver.FighterMods) -> void:
	var props: int = int(mv["props"])
	var is_cmd_grab: bool = (props & MoveDB.PROP_COMMAND_GRAB) != 0
	var def_pressed: int = def_mask & (~def.prev_input_mask)
	if not is_cmd_grab and ((def_pressed & CombatState.BIT_G) != 0 or (def.buffer_ttl > 0 and (def.buffered_input_mask & CombatState.BIT_G) != 0)):
		# Throw Tech!
		def.buffered_input_mask = 0
		def.buffer_ttl = 0
		att.vx = -att.facing * 7500
		def.vx = att.facing * 7500
		att.state = CombatState.STATE_IDLE
		def.state = CombatState.STATE_IDLE
		att.state_frame = 0
		def.state_frame = 0
		hitstop_frames = 8
		hitstop_owner = -1
		_emit(CombatState.EVT_THROW_TECH, 1 - actor, 0, 0, "TECH!")
		return

	att.move_did_hit = 1
	var t_dmg: int = (int(mv["damage"]) * att_mods.throw_dmg_permille) / 1000
	if (props & MoveDB.PROP_WALL_WHIP) == 0 and att_mods.open_throw_dmg_penalty != 0:
		t_dmg = (t_dmg * 900) / 1000
	def.hp = maxi(0, def.hp - t_dmg)
	att.combo_count += 1
	att.combo_damage += t_dmg
	_add_hype(att, att_mods, 10000)
	_add_hype(def, def_mods, 4000)
	hitstop_frames = 8
	hitstop_owner = 1 - actor

	if (props & MoveDB.PROP_SIDE_SWITCH) != 0:
		var tmp_x: int = att.x
		att.x = def.x
		def.x = tmp_x
		att.facing = -att.facing
		def.facing = -def.facing

	if (props & MoveDB.PROP_WALL_WHIP) != 0:
		var whip_vx: int = 16500 if (props & MoveDB.PROP_LONG_WALL_WHIP) != 0 else 13500
		def.state = CombatState.STATE_HITSTUN
		def.state_frame = 0
		def.stun_frames = 26
		def.vx = att.facing * whip_vx
		_emit(CombatState.EVT_THROW, 1 - actor, t_dmg, 1, "WALL WHIP!")
	else:
		def.state = CombatState.STATE_LAUNCH
		def.state_frame = 0
		def.vx = att.facing * 6500
		def.vy = 9200
		_emit(CombatState.EVT_THROW, 1 - actor, t_dmg, 0, "SLAM!")


func _resolve_finisher_starter(actor: int, att: CombatState.FighterState, def: CombatState.FighterState, def_mask: int, _att_mods: BuildResolver.FighterMods, _def_mods: BuildResolver.FighterMods) -> void:
	var ult: Dictionary = move_db.get_ultimate_by_num_id(att.move_num_id)
	if ult.is_empty() or att.move_did_hit != 0 or att.move_did_block != 0:
		return
	var st: int = int(ult["starter_startup"])
	var act: int = int(ult["starter_active"])
	if att.move_frame < st or att.move_frame >= st + act:
		return
	var st_type: int = int(ult["starter_type"])
	var reach: int = 100000 if st_type == MoveDB.STARTER_GRAB else 148000
	var hb: Array[int] = _compute_hitbox_world(att, 0, reach, 0, 180000)
	var hurt: Array[int] = _compute_hurtbox_world(def)
	if not _rects_overlap(hb, hurt):
		return
	if st_type == MoveDB.STARTER_GRAB and def.state == CombatState.STATE_WAKEUP and def.wakeup_frames < CombatState.WAKEUP_THROW_PROTECT_FRAMES:
		return

	if st_type != MoveDB.STARTER_GRAB and _can_block(def, def_mask, MoveDB.HEIGHT_MID):
		att.move_did_block = 1
		def.state = CombatState.STATE_BLOCKSTUN
		def.state_frame = 0
		def.stun_frames = 12
		hitstop_frames = 8
		hitstop_owner = 1 - actor
		_emit(CombatState.EVT_BLOCK, 1 - actor, 0, 12, "BLOCKED!")
		return

	# Starter connected -> Phase 2 Cinematic!
	att.move_did_hit = 1
	att.finisher_starter_connected = 1
	att.state = CombatState.STATE_FINISHER_CINEMATIC
	att.state_frame = 0
	att.move_frame = 0
	att.move_finisher_beat_idx = 0
	att.vx = 0
	def.state = CombatState.STATE_THROWN
	def.state_frame = 0
	def.vx = 0
	def.vy = 0
	def.x = att.x + att.facing * 84000
	_clamp_stage(def)


func _finish_round_timeout() -> void:
	phase = CombatState.PHASE_ROUND_OVER
	if p1.hp >= p2.hp:
		round_winner = 0
		p1_rounds_won += 1
		p1.state = CombatState.STATE_VICTORY
	else:
		round_winner = 1
		p2_rounds_won += 1
		p2.state = CombatState.STATE_VICTORY
	_emit(CombatState.EVT_ROUND_OVER, round_winner, round_timer, 1, "TIME OVER!")
	if p1_rounds_won >= 2 or p2_rounds_won >= 2:
		phase = CombatState.PHASE_MATCH_OVER
		_emit(CombatState.EVT_MATCH_OVER, round_winner, p1_rounds_won, p2_rounds_won, "WINNER!")


func _trigger_ko() -> void:
	phase = CombatState.PHASE_ROUND_OVER
	if p1.hp <= 0 and p2.hp > 0:
		round_winner = 1
		p2_rounds_won += 1
		p1.state = CombatState.STATE_KO
		p2.state = CombatState.STATE_VICTORY
	elif p2.hp <= 0 and p1.hp > 0:
		round_winner = 0
		p1_rounds_won += 1
		p2.state = CombatState.STATE_KO
		p1.state = CombatState.STATE_VICTORY
	else:
		round_winner = -1
		p1.state = CombatState.STATE_KO
		p2.state = CombatState.STATE_KO
	_emit(CombatState.EVT_KO, round_winner, 0, 0, "KO!")
	_emit(CombatState.EVT_ROUND_OVER, round_winner, p1_rounds_won, p2_rounds_won, "")
	if p1_rounds_won >= 2 or p2_rounds_won >= 2:
		phase = CombatState.PHASE_MATCH_OVER
		_emit(CombatState.EVT_MATCH_OVER, round_winner, p1_rounds_won, p2_rounds_won, "WINNER!")


func pack_snapshot() -> PackedByteArray:
	var buf: StreamPeerBuffer = StreamPeerBuffer.new()
	buf.big_endian = false
	buf.put_u32(schema_hash & 0xFFFFFFFF)
	buf.put_u32(frame_num & 0xFFFFFFFF)
	buf.put_32(hitstop_frames)
	buf.put_32(super_flash_frames)
	buf.put_32(super_flash_owner)
	buf.put_32(round_timer)
	buf.put_32(phase)
	buf.put_32(p1_rounds_won)
	buf.put_32(p2_rounds_won)
	buf.put_32(crowd_cooldown_frames)
	buf.put_u8(left_boundary & 0xFF)
	buf.put_u8(right_boundary & 0xFF)
	buf.put_8(round_winner)
	buf.put_8(hitstop_owner)
	buf.put_u32(rng_state & 0xFFFFFFFF)
	p1.write_to_buffer(buf)
	p2.write_to_buffer(buf)
	return buf.data_array


func unpack_snapshot(bytes: PackedByteArray) -> bool:
	if bytes.size() != CombatState.SNAPSHOT_SIZE_BYTES:
		return false
	var buf: StreamPeerBuffer = StreamPeerBuffer.new()
	buf.big_endian = false
	buf.data_array = bytes
	var snap_schema: int = buf.get_u32()
	if snap_schema != schema_hash:
		return false
	frame_num = buf.get_u32()
	hitstop_frames = buf.get_32()
	super_flash_frames = buf.get_32()
	super_flash_owner = buf.get_32()
	round_timer = buf.get_32()
	phase = buf.get_32()
	p1_rounds_won = buf.get_32()
	p2_rounds_won = buf.get_32()
	crowd_cooldown_frames = buf.get_32()
	left_boundary = buf.get_u8()
	right_boundary = buf.get_u8()
	round_winner = buf.get_8()
	hitstop_owner = buf.get_8()
	rng_state = buf.get_u32()
	p1.read_from_buffer(buf)
	p2.read_from_buffer(buf)
	return true


func compute_state_hash() -> int:
	return CombatState.fnv1a_32(pack_snapshot())


func get_frame_meter_tag(actor: int) -> int:
	if hitstop_frames > 0 or super_flash_frames > 0:
		return CombatState.FM_HITSTOP
	var f: CombatState.FighterState = p1 if actor == 0 else p2
	if f.invuln_frames > 0 or f.state == CombatState.STATE_PARRY:
		return CombatState.FM_INVULN
	match f.state:
		CombatState.STATE_HITSTUN, CombatState.STATE_LAUNCH, CombatState.STATE_WALL_SPLAT, CombatState.STATE_CROWD_SHOVED, CombatState.STATE_GUARD_BREAK, CombatState.STATE_THROWN:
			return CombatState.FM_HITSTUN
		CombatState.STATE_BLOCKSTUN:
			return CombatState.FM_BLOCKSTUN
		CombatState.STATE_ATTACK:
			var mv: Dictionary = move_db.get_move(f.move_num_id)
			if not mv.is_empty():
				var st: int = int(mv["startup"])
				var act: int = int(mv["active"])
				if f.move_frame < st:
					return CombatState.FM_STARTUP
				elif f.move_frame < st + act:
					return CombatState.FM_ACTIVE
				return CombatState.FM_RECOVERY
		CombatState.STATE_FINISHER_START:
			var ult: Dictionary = move_db.get_ultimate_by_num_id(f.move_num_id)
			if not ult.is_empty():
				var ust: int = int(ult["starter_startup"])
				var uact: int = int(ult["starter_active"])
				if f.move_frame < ust:
					return CombatState.FM_STARTUP
				elif f.move_frame < ust + uact:
					return CombatState.FM_ACTIVE
				return CombatState.FM_RECOVERY
		CombatState.STATE_GUARD_CANCEL:
			if f.move_frame < CombatState.GUARD_CANCEL_STARTUP:
				return CombatState.FM_STARTUP
			elif f.move_frame < CombatState.GUARD_CANCEL_STARTUP + CombatState.GUARD_CANCEL_ACTIVE:
				return CombatState.FM_ACTIVE
			return CombatState.FM_RECOVERY
	return CombatState.FM_NONE


func get_debug_boxes(actor: int) -> Dictionary:
	var f: CombatState.FighterState = p1 if actor == 0 else p2
	var push: Array[int] = [f.x - f.pushbox_half_w, f.x + f.pushbox_half_w, f.y, f.y + f.hurtbox_h]
	var hurt: Array[int] = _compute_hurtbox_world(f)
	var hit: Array[int] = []
	if f.state == CombatState.STATE_ATTACK:
		var mv: Dictionary = move_db.get_move(f.move_num_id)
		if not mv.is_empty() and f.move_frame >= int(mv["startup"]) and f.move_frame < int(mv["startup"]) + int(mv["active"]):
			hit = _compute_hitbox_world(f, int(mv["hx_min"]), int(mv["hx_max"]), int(mv["hy_min"]), int(mv["hy_max"]))
	return {"push": push, "hurt": hurt, "hit": hit}
