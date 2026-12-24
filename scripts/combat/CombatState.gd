class_name CombatState
extends RefCounted

## Pure integer fixed-point state definitions and 272-byte snapshot constants.
## ZERO floats, ZERO Node dependencies.

const FP: int = 1000
const STAGE_MIN_X: int = -480000
const STAGE_MAX_X: int = 480000
const FLOOR_Y: int = 0

# 16-bit input bitmask (docs/COMBAT_SPEC.md)
const BIT_UP: int = 1
const BIT_DOWN: int = 2
const BIT_LEFT: int = 4
const BIT_RIGHT: int = 8
const BIT_L: int = 16
const BIT_H: int = 32
const BIT_K: int = 64
const BIT_G: int = 128
const BIT_FINISHER: int = 256
const MASK_ALL_BITS: int = 511

# Fighter state enum
const STATE_IDLE: int = 0
const STATE_WALK_FWD: int = 1
const STATE_WALK_BACK: int = 2
const STATE_CROUCH: int = 3
const STATE_JUMP: int = 4
const STATE_DASH_FWD: int = 5
const STATE_BACKDASH: int = 6
const STATE_ATTACK: int = 7
const STATE_HITSTUN: int = 8
const STATE_BLOCKSTUN: int = 9
const STATE_LAUNCH: int = 10
const STATE_KNOCKDOWN: int = 11
const STATE_WAKEUP: int = 12
const STATE_WALL_SPLAT: int = 13
const STATE_GUARD_BREAK: int = 14
const STATE_THROWN: int = 15
const STATE_PARRY: int = 16
const STATE_FINISHER_FLASH: int = 17
const STATE_FINISHER_START: int = 18
const STATE_FINISHER_CINEMATIC: int = 19
const STATE_GUARD_CANCEL: int = 20
const STATE_KO: int = 21
const STATE_VICTORY: int = 22
const STATE_CROWD_SHOVED: int = 23

# Arena boundary modes
const BOUNDARY_WALL: int = 0
const BOUNDARY_CROWD: int = 1

# Shared 2-width hurtbox contract (hashed into combat_schema_hash)
const HURTBOX_NORMAL: int = 0
const HURTBOX_HEAVY: int = 1
const NORMAL_HURT_HW: int = 32000
const NORMAL_HURT_H: int = 184000
const NORMAL_PUSH_HW: int = 24000
const HEAVY_HURT_HW: int = 40000
const HEAVY_HURT_H: int = 196000
const HEAVY_PUSH_HW: int = 30000

# Match phases
const PHASE_FIGHT: int = 0
const PHASE_ROUND_OVER: int = 1
const PHASE_MATCH_OVER: int = 2

# Gameplay tuning constants (integer fixed-point)
const DEFAULT_MAX_HP: int = 1000000
const DEFAULT_MAX_GUARD: int = 100000
const MAX_HYPE: int = 100000
const GUARD_CANCEL_COST: int = 25000
const GUARD_CANCEL_STARTUP: int = 8
const GUARD_CANCEL_ACTIVE: int = 4
const GUARD_CANCEL_RECOVERY: int = 12
const CROWD_COOLDOWN_FRAMES: int = 600
const WALL_SPLAT_FRAMES: int = 28
const CROWD_SHOVE_STUN_FRAMES: int = 26
const WAKEUP_TOTAL_FRAMES: int = 12
const WAKEUP_THROW_PROTECT_FRAMES: int = 5
const KNOCKDOWN_FRAMES: int = 30
const CANCEL_BUFFER_FRAMES: int = 6
const GUARD_BREAK_HITSTOP: int = 12
const GUARD_BREAK_STUN: int = 42
const DEFAULT_ROUND_FRAMES: int = 5940
const EXECUTE_HP_PERMILLE: int = 150
const DEFAULT_COMBO_FLOOR_PERMILLE: int = 300
const FINISHER_SCALING_FLOOR_PERMILLE: int = 500
const GRAVITY_FP: int = 920
const JUMP_VY_FP: int = 16500
const WALK_FWD_VX: int = 4900
const WALK_BACK_VX: int = 4100
const DASH_FWD_VX: int = 12200
const DASH_FWD_FRAMES: int = 12
const BACKDASH_VX: int = 10800
const BACKDASH_FRAMES: int = 14
const SNAPSHOT_SIZE_BYTES: int = 272

# FrameMeter read-only categories
const FM_NONE: int = 0
const FM_STARTUP: int = 1
const FM_ACTIVE: int = 2
const FM_RECOVERY: int = 3
const FM_HITSTUN: int = 4
const FM_BLOCKSTUN: int = 5
const FM_INVULN: int = 6
const FM_HITSTOP: int = 7

# Decoupled presentation event types
const EVT_HIT: int = 1
const EVT_BLOCK: int = 2
const EVT_PARRY: int = 3
const EVT_COUNTER: int = 4
const EVT_GUARD_BREAK: int = 5
const EVT_THROW: int = 6
const EVT_THROW_TECH: int = 7
const EVT_WALL_SPLAT: int = 8
const EVT_CROWD_SHOVE: int = 9
const EVT_GUARD_CANCEL: int = 10
const EVT_WHIFF: int = 11
const EVT_BACKDASH: int = 12
const EVT_KNOCKDOWN: int = 13
const EVT_FINISHER_FLASH: int = 14
const EVT_FINISHER_BEAT: int = 15
const EVT_EXECUTE: int = 16
const EVT_KO: int = 17
const EVT_ROUND_OVER: int = 18
const EVT_MATCH_OVER: int = 19
const EVT_MOVE_START: int = 20
const EVT_LAND: int = 21


class FighterState extends RefCounted:
	var x: int = 0
	var y: int = 0
	var vx: int = 0
	var vy: int = 0
	var facing: int = 1

	var hp: int = DEFAULT_MAX_HP
	var max_hp: int = DEFAULT_MAX_HP
	var guard: int = DEFAULT_MAX_GUARD
	var max_guard: int = DEFAULT_MAX_GUARD
	var hype: int = 0

	var state: int = STATE_IDLE
	var state_frame: int = 0
	var stun_frames: int = 0

	var move_num_id: int = 0
	var move_frame: int = 0
	var move_hit_group_mask: int = 0
	var move_did_hit: int = 0
	var move_did_block: int = 0
	var move_chain_5l_used: int = 0
	var move_is_finisher: int = 0
	var move_finisher_beat_idx: int = 0
	var finisher_phase2_hits: int = 0
	var finisher_starter_connected: int = 0
	var finisher_executed: int = 0

	var prev_input_mask: int = 0
	var buffered_input_mask: int = 0
	var buffer_ttl: int = 0
	var backdash_tap_timer: int = 0
	var dash_fwd_tap_timer: int = 0
	var last_back_held: int = 0
	var last_fwd_held: int = 0

	var combo_count: int = 0
	var combo_damage: int = 0
	var combo_scale_permille: int = 1000
	var combo_wall_splat_used: int = 0
	var combo_crowd_shove_used: int = 0
	var counter_hit_flag: int = 0
	var guard_crush_flag: int = 0

	var throw_tech_window: int = 0
	var armor_hits_left: int = 0
	var juggle_count: int = 0
	var invuln_frames: int = 0
	var wakeup_frames: int = 0

	# Derived from BuildResolver 2-width hurtbox contract (hurtbox_class serialized)
	var hurtbox_class: int = HURTBOX_NORMAL
	var hurtbox_half_w: int = NORMAL_HURT_HW
	var hurtbox_h: int = NORMAL_HURT_H
	var pushbox_half_w: int = NORMAL_PUSH_HW

	# Read-only presentation hints (excluded from sim hash)
	var last_move_startup: int = 0
	var last_move_active: int = 0
	var last_move_recovery: int = 0
	var last_frame_adv: int = 0

	func apply_hurtbox_class(hclass: int) -> void:
		hurtbox_class = HURTBOX_HEAVY if hclass == HURTBOX_HEAVY else HURTBOX_NORMAL
		if hurtbox_class == HURTBOX_HEAVY:
			hurtbox_half_w = HEAVY_HURT_HW
			hurtbox_h = HEAVY_HURT_H
			pushbox_half_w = HEAVY_PUSH_HW
		else:
			hurtbox_half_w = NORMAL_HURT_HW
			hurtbox_h = NORMAL_HURT_H
			pushbox_half_w = NORMAL_PUSH_HW

	func pack_move_flags() -> int:
		var flags: int = 0
		if move_did_hit != 0:
			flags |= 1
		if move_did_block != 0:
			flags |= 2
		if move_chain_5l_used != 0:
			flags |= 4
		if move_is_finisher != 0:
			flags |= 8
		if combo_wall_splat_used != 0:
			flags |= 16
		if combo_crowd_shove_used != 0:
			flags |= 32
		if counter_hit_flag != 0:
			flags |= 64
		if guard_crush_flag != 0:
			flags |= 128
		flags |= ((move_finisher_beat_idx & 0xFF) << 8)
		flags |= ((finisher_phase2_hits & 0xFF) << 16)
		if finisher_starter_connected != 0:
			flags |= (1 << 24)
		if finisher_executed != 0:
			flags |= (1 << 25)
		if last_back_held != 0:
			flags |= (1 << 26)
		if last_fwd_held != 0:
			flags |= (1 << 27)
		flags |= ((dash_fwd_tap_timer & 0x0F) << 28)
		return flags & 0xFFFFFFFF

	func unpack_move_flags(flags: int) -> void:
		move_did_hit = 1 if (flags & 1) != 0 else 0
		move_did_block = 1 if (flags & 2) != 0 else 0
		move_chain_5l_used = 1 if (flags & 4) != 0 else 0
		move_is_finisher = 1 if (flags & 8) != 0 else 0
		combo_wall_splat_used = 1 if (flags & 16) != 0 else 0
		combo_crowd_shove_used = 1 if (flags & 32) != 0 else 0
		counter_hit_flag = 1 if (flags & 64) != 0 else 0
		guard_crush_flag = 1 if (flags & 128) != 0 else 0
		move_finisher_beat_idx = (flags >> 8) & 0xFF
		finisher_phase2_hits = (flags >> 16) & 0xFF
		finisher_starter_connected = 1 if (flags & (1 << 24)) != 0 else 0
		finisher_executed = 1 if (flags & (1 << 25)) != 0 else 0
		last_back_held = 1 if (flags & (1 << 26)) != 0 else 0
		last_fwd_held = 1 if (flags & (1 << 27)) != 0 else 0
		dash_fwd_tap_timer = (flags >> 28) & 0x0F

	func pack_meta() -> int:
		var m: int = hurtbox_class & 0xFF
		m |= ((combo_scale_permille & 0xFFFF) << 8)
		m |= ((backdash_tap_timer & 0xFF) << 24)
		return m & 0xFFFFFFFF

	func unpack_meta(m: int) -> void:
		apply_hurtbox_class(m & 0xFF)
		combo_scale_permille = (m >> 8) & 0xFFFF
		if combo_scale_permille <= 0:
			combo_scale_permille = 1000
		backdash_tap_timer = (m >> 24) & 0xFF

	func write_to_buffer(buf: StreamPeerBuffer) -> void:
		buf.put_32(x)
		buf.put_32(y)
		buf.put_32(vx)
		buf.put_32(vy)
		buf.put_32(facing)
		buf.put_32(hp)
		buf.put_32(max_hp)
		buf.put_32(guard)
		buf.put_32(max_guard)
		buf.put_32(hype)
		buf.put_32(state)
		buf.put_32(state_frame)
		buf.put_32(stun_frames)
		buf.put_32(move_num_id)
		buf.put_32(move_frame)
		buf.put_u32(move_hit_group_mask & 0xFFFFFFFF)
		buf.put_u32(pack_move_flags())
		buf.put_u32(prev_input_mask & 0xFFFFFFFF)
		buf.put_u32(buffered_input_mask & 0xFFFFFFFF)
		buf.put_32(buffer_ttl)
		buf.put_32(combo_count)
		buf.put_32(combo_damage)
		buf.put_32(throw_tech_window)
		buf.put_32(armor_hits_left)
		buf.put_32(juggle_count)
		buf.put_32(invuln_frames)
		buf.put_32(wakeup_frames)
		buf.put_u32(pack_meta())

	func read_from_buffer(buf: StreamPeerBuffer) -> void:
		x = buf.get_32()
		y = buf.get_32()
		vx = buf.get_32()
		vy = buf.get_32()
		facing = buf.get_32()
		hp = buf.get_32()
		max_hp = buf.get_32()
		guard = buf.get_32()
		max_guard = buf.get_32()
		hype = buf.get_32()
		state = buf.get_32()
		state_frame = buf.get_32()
		stun_frames = buf.get_32()
		move_num_id = buf.get_32()
		move_frame = buf.get_32()
		move_hit_group_mask = buf.get_u32()
		unpack_move_flags(buf.get_u32())
		prev_input_mask = buf.get_u32()
		buffered_input_mask = buf.get_u32()
		buffer_ttl = buf.get_32()
		combo_count = buf.get_32()
		combo_damage = buf.get_32()
		throw_tech_window = buf.get_32()
		armor_hits_left = buf.get_32()
		juggle_count = buf.get_32()
		invuln_frames = buf.get_32()
		wakeup_frames = buf.get_32()
		unpack_meta(buf.get_u32())


static func fnv1a_32(data: PackedByteArray) -> int:
	var h: int = 0x811c9dc5
	var n: int = data.size()
	for i: int in range(n):
		h = h ^ int(data[i])
		h = (h * 0x01000193) & 0xFFFFFFFF
	return h
