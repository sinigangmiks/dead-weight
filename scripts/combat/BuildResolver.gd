class_name BuildResolver
extends RefCounted

## Resolves 32-byte FighterMods with Fair vs Gear hard clamps,
## 2-width hurtbox contract, Hybrid Style merger, and combat_schema_hash.
## ZERO floats, ZERO Node dependencies.

const MODS_BYTE_SIZE: int = 32
const MODE_FAIR: int = 0
const MODE_GEAR: int = 1
const PERKS_JSON_PATH: String = "res://data/perks.json"

const DEFAULT_CLAMPS: Dictionary = {
	"max_hp_permille": [820, 1200],
	"strike_damage_permille": [820, 1200],
	"move_speed_permille": [850, 1180],
	"guard_drain_taken_permille": [780, 1200],
	"backdash_invuln_frames": [4, 9],
	"throw_tech_frames": [12, 18],
}

static var _cached_perks: Dictionary = {}
static var _cached_clamps: Dictionary = {}


class FighterMods extends RefCounted:
	var max_hp_permille: int = 1000
	var strike_damage_permille: int = 1000
	var move_speed_permille: int = 1000
	var guard_drain_taken_permille: int = 1000
	var guard_dmg_permille: int = 1000
	var hype_gain_permille: int = 1000
	var max_guard_permille: int = 1000
	var wall_splat_dmg_permille: int = 1000
	var throw_dmg_permille: int = 1000
	var dash_dist_permille: int = 1000
	var backdash_invuln_frames: int = 6
	var throw_tech_frames: int = 14
	var combo_floor_permille: int = 300
	var counter_dmg_permille: int = 1000
	var low_hp_dmg_permille: int = 1000

	var hurtbox_class: int = CombatState.HURTBOX_NORMAL
	var is_gear_mode: int = MODE_FAIR
	var counter_hitstun_delta: int = 0
	var open_throw_dmg_penalty: int = 0
	var shove_dist_penalty: int = 0
	var high_hp_dmg_penalty: int = 0
	var highlight_hype_bonus: int = 0
	var use_special_b: int = 0

	func pack_mods() -> PackedByteArray:
		var buf: StreamPeerBuffer = StreamPeerBuffer.new()
		buf.big_endian = false
		buf.put_16(max_hp_permille)
		buf.put_16(strike_damage_permille)
		buf.put_16(move_speed_permille)
		buf.put_16(guard_drain_taken_permille)
		buf.put_16(guard_dmg_permille)
		buf.put_16(hype_gain_permille)
		buf.put_16(max_guard_permille)
		buf.put_16(wall_splat_dmg_permille)
		buf.put_16(throw_dmg_permille)
		buf.put_16(dash_dist_permille)
		buf.put_16(backdash_invuln_frames)
		buf.put_16(throw_tech_frames)
		buf.put_16(combo_floor_permille)
		buf.put_16(counter_dmg_permille)
		buf.put_16(low_hp_dmg_permille)
		var flags: int = 0
		flags |= (hurtbox_class & 0x03)
		flags |= ((is_gear_mode & 0x01) << 2)
		flags |= ((clampi(counter_hitstun_delta + 2, 0, 7) & 0x07) << 3)
		if open_throw_dmg_penalty != 0:
			flags |= (1 << 6)
		if shove_dist_penalty != 0:
			flags |= (1 << 7)
		if high_hp_dmg_penalty != 0:
			flags |= (1 << 8)
		if highlight_hype_bonus != 0:
			flags |= (1 << 9)
		if use_special_b != 0:
			flags |= (1 << 10)
		buf.put_u16(flags & 0xFFFF)
		return buf.data_array

	static func unpack_mods(bytes: PackedByteArray) -> FighterMods:
		var m: FighterMods = FighterMods.new()
		if bytes.size() != MODS_BYTE_SIZE:
			return m
		var buf: StreamPeerBuffer = StreamPeerBuffer.new()
		buf.big_endian = false
		buf.data_array = bytes
		m.max_hp_permille = buf.get_16()
		m.strike_damage_permille = buf.get_16()
		m.move_speed_permille = buf.get_16()
		m.guard_drain_taken_permille = buf.get_16()
		m.guard_dmg_permille = buf.get_16()
		m.hype_gain_permille = buf.get_16()
		m.max_guard_permille = buf.get_16()
		m.wall_splat_dmg_permille = buf.get_16()
		m.throw_dmg_permille = buf.get_16()
		m.dash_dist_permille = buf.get_16()
		m.backdash_invuln_frames = buf.get_16()
		m.throw_tech_frames = buf.get_16()
		m.combo_floor_permille = buf.get_16()
		m.counter_dmg_permille = buf.get_16()
		m.low_hp_dmg_permille = buf.get_16()
		var flags: int = buf.get_u16()
		m.hurtbox_class = flags & 0x03
		m.is_gear_mode = (flags >> 2) & 0x01
		m.counter_hitstun_delta = ((flags >> 3) & 0x07) - 2
		m.open_throw_dmg_penalty = 1 if (flags & (1 << 6)) != 0 else 0
		m.shove_dist_penalty = 1 if (flags & (1 << 7)) != 0 else 0
		m.high_hp_dmg_penalty = 1 if (flags & (1 << 8)) != 0 else 0
		m.highlight_hype_bonus = 1 if (flags & (1 << 9)) != 0 else 0
		m.use_special_b = 1 if (flags & (1 << 10)) != 0 else 0
		return m


static func _ensure_perks_loaded() -> void:
	if not _cached_perks.is_empty():
		return
	_cached_clamps = DEFAULT_CLAMPS.duplicate(true)
	if not FileAccess.file_exists(PERKS_JSON_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PERKS_JSON_PATH))
	if parsed is Dictionary:
		var pd: Dictionary = parsed as Dictionary
		var raw_clamps: Variant = pd.get("clamps", {})
		if raw_clamps is Dictionary:
			for k: Variant in (raw_clamps as Dictionary).keys():
				var rng: Variant = (raw_clamps as Dictionary)[k]
				if rng is Array and (rng as Array).size() == 2:
					_cached_clamps[str(k)] = [int((rng as Array)[0]), int((rng as Array)[1])]
		var raw_list: Variant = pd.get("perks", [])
		if raw_list is Array:
			for item: Variant in raw_list:
				if item is Dictionary:
					var id_str: String = str((item as Dictionary).get("id", ""))
					if not id_str.is_empty():
						_cached_perks[id_str] = item as Dictionary


static func _clamp_stat(stat_key: String, val: int) -> int:
	if _cached_clamps.has(stat_key):
		var rng: Array = _cached_clamps[stat_key] as Array
		return clampi(val, int(rng[0]), int(rng[1]))
	return val


static func resolve_hurtbox_class(body_build: String) -> int:
	var low: String = body_build.to_lower()
	if low == "heavy":
		return CombatState.HURTBOX_HEAVY
	return CombatState.HURTBOX_NORMAL


static func resolve_mods(body_build: String, mode: int = MODE_FAIR, perk_ids: Array[String] = [], use_special_b: bool = false) -> FighterMods:
	_ensure_perks_loaded()
	var m: FighterMods = FighterMods.new()
	m.hurtbox_class = resolve_hurtbox_class(body_build)
	m.is_gear_mode = MODE_GEAR if mode == MODE_GEAR else MODE_FAIR
	m.use_special_b = 1 if use_special_b else 0

	if m.is_gear_mode == MODE_FAIR:
		return m

	# Subtle body build baselines only in GEAR mode, hard-clamped below.
	var b_low: String = body_build.to_lower()
	if b_low == "heavy":
		m.max_hp_permille += 50
		m.strike_damage_permille += 40
		m.move_speed_permille -= 40
	elif b_low == "lean":
		m.max_hp_permille -= 40
		m.strike_damage_permille -= 20
		m.move_speed_permille += 50

	for pid: String in perk_ids:
		if not _cached_perks.has(pid):
			continue
		var perk: Dictionary = _cached_perks[pid] as Dictionary
		var pmods: Variant = perk.get("mods", {})
		if not (pmods is Dictionary):
			continue
		var md: Dictionary = pmods as Dictionary
		m.max_hp_permille += int(md.get("max_hp_delta", 0))
		m.strike_damage_permille += int(md.get("strike_dmg_delta", 0))
		m.move_speed_permille += int(md.get("move_speed_delta", 0))
		m.guard_drain_taken_permille += int(md.get("guard_drain_taken_delta", 0))
		m.guard_dmg_permille += int(md.get("guard_dmg_delta", 0))
		m.hype_gain_permille += int(md.get("hype_gain_delta", 0))
		m.max_guard_permille += int(md.get("max_guard_delta", 0))
		m.wall_splat_dmg_permille += int(md.get("wall_splat_dmg_delta", 0))
		m.throw_dmg_permille += int(md.get("throw_dmg_delta", 0))
		m.dash_dist_permille += int(md.get("dash_dist_delta", 0))
		m.backdash_invuln_frames += int(md.get("backdash_invuln_delta", 0))
		m.throw_tech_frames += int(md.get("throw_tech_frames_delta", 0))
		m.counter_dmg_permille += int(md.get("counter_dmg_delta", 0))
		m.counter_hitstun_delta += int(md.get("counter_hitstun_delta", 0))
		m.low_hp_dmg_permille += int(md.get("low_hp_dmg_delta", 0))
		if int(md.get("combo_floor_override", 0)) > m.combo_floor_permille:
			m.combo_floor_permille = int(md.get("combo_floor_override", 0))
		if int(md.get("open_throw_dmg_delta", 0)) < 0:
			m.open_throw_dmg_penalty = 1
		if int(md.get("shove_dist_delta", 0)) < 0:
			m.shove_dist_penalty = 1
		if int(md.get("high_hp_dmg_delta", 0)) < 0:
			m.high_hp_dmg_penalty = 1
		if int(md.get("highlight_hype_delta", 0)) > 0:
			m.highlight_hype_bonus = 1

	# Apply authoritative hard clamps from data/perks.json
	m.max_hp_permille = _clamp_stat("max_hp_permille", m.max_hp_permille)
	m.strike_damage_permille = _clamp_stat("strike_damage_permille", m.strike_damage_permille)
	m.move_speed_permille = _clamp_stat("move_speed_permille", m.move_speed_permille)
	m.guard_drain_taken_permille = _clamp_stat("guard_drain_taken_permille", m.guard_drain_taken_permille)
	m.backdash_invuln_frames = _clamp_stat("backdash_invuln_frames", m.backdash_invuln_frames)
	m.throw_tech_frames = _clamp_stat("throw_tech_frames", m.throw_tech_frames)
	m.max_guard_permille = clampi(m.max_guard_permille, 800, 1200)
	m.guard_dmg_permille = clampi(m.guard_dmg_permille, 800, 1250)
	m.hype_gain_permille = clampi(m.hype_gain_permille, 750, 1250)
	m.wall_splat_dmg_permille = clampi(m.wall_splat_dmg_permille, 850, 1250)
	m.throw_dmg_permille = clampi(m.throw_dmg_permille, 850, 1200)
	m.dash_dist_permille = clampi(m.dash_dist_permille, 850, 1150)
	m.combo_floor_permille = clampi(m.combo_floor_permille, 300, 450)
	m.counter_dmg_permille = clampi(m.counter_dmg_permille, 900, 1200)
	m.counter_hitstun_delta = clampi(m.counter_hitstun_delta, -2, 4)
	m.low_hp_dmg_permille = clampi(m.low_hp_dmg_permille, 900, 1200)
	return m


static func merge_hybrid_styles(move_db: MoveDB, style_slot_1: String, style_slot_2: String, ultimate_id: String, use_special_b: bool = false) -> Dictionary:
	## Hybrid Style Merger:
	## Primary (slot_1) provides punches, parry, and 2G_A.
	## Secondary (slot_2) provides kicks, throws, and 2G_B.
	var s1: String = style_slot_1 if not style_slot_1.is_empty() else "dirty_boxing"
	var s2: String = style_slot_2 if not style_slot_2.is_empty() else s1
	var map: Dictionary = {}
	var primary_slots: Array[String] = ["5L", "2L", "6L", "5H", "2H", "6H", "4G", "2G_A"]
	var secondary_slots: Array[String] = ["5K", "2K", "5G", "6G", "2G_B"]

	for slot: String in primary_slots:
		var mv: Dictionary = move_db.get_move_by_style_input(s1, slot)
		if mv.is_empty():
			mv = move_db.get_move_by_style_input(s2, slot)
		if not mv.is_empty():
			map[slot] = int(mv["num_id"])

	for slot: String in secondary_slots:
		var mv2: Dictionary = move_db.get_move_by_style_input(s2, slot)
		if mv2.is_empty():
			mv2 = move_db.get_move_by_style_input(s1, slot)
		if not mv2.is_empty():
			map[slot] = int(mv2["num_id"])

	if use_special_b and map.has("2G_B"):
		map["2G"] = int(map["2G_B"])
	elif map.has("2G_A"):
		map["2G"] = int(map["2G_A"])

	var ult: Dictionary = move_db.get_ultimate(ultimate_id)
	if ult.is_empty():
		ult = move_db.get_default_ultimate_for_style(s1)
	return {
		"style_slot_1": s1,
		"style_slot_2": s2,
		"slots": map,
		"ultimate_id": str(ult.get("id", "")),
		"ultimate_num_id": int(ult.get("num_id", 0)),
	}


static func compute_combat_schema_hash(move_db: MoveDB) -> int:
	var buf: StreamPeerBuffer = StreamPeerBuffer.new()
	buf.big_endian = false
	# Simulation & 2-width hurtbox contract constants
	buf.put_32(CombatState.FP)
	buf.put_32(CombatState.STAGE_MIN_X)
	buf.put_32(CombatState.STAGE_MAX_X)
	buf.put_32(CombatState.SNAPSHOT_SIZE_BYTES)
	buf.put_32(CombatState.NORMAL_HURT_HW)
	buf.put_32(CombatState.NORMAL_HURT_H)
	buf.put_32(CombatState.NORMAL_PUSH_HW)
	buf.put_32(CombatState.HEAVY_HURT_HW)
	buf.put_32(CombatState.HEAVY_HURT_H)
	buf.put_32(CombatState.HEAVY_PUSH_HW)
	buf.put_32(CombatState.WAKEUP_THROW_PROTECT_FRAMES)
	buf.put_32(CombatState.WALL_SPLAT_FRAMES)
	buf.put_32(CombatState.CROWD_COOLDOWN_FRAMES)
	buf.put_32(CombatState.GUARD_CANCEL_COST)
	buf.put_32(CombatState.EXECUTE_HP_PERMILLE)

	# All moves sorted by num_id
	var move_ids: Array[int] = move_db.get_sorted_move_ids()
	buf.put_32(move_ids.size())
	for mid: int in move_ids:
		var mv: Dictionary = move_db.get_move(mid)
		buf.put_32(int(mv["num_id"]))
		buf.put_32(int(mv["cancel_tier"]))
		buf.put_32(int(mv["height"]))
		buf.put_32(int(mv["startup"]))
		buf.put_32(int(mv["active"]))
		buf.put_32(int(mv["recovery"]))
		buf.put_32(int(mv["damage"]))
		buf.put_32(int(mv["guard_damage"]))
		buf.put_32(int(mv["hitstun"]))
		buf.put_32(int(mv["blockstun"]))
		buf.put_32(int(mv["props"]))
		var segs: Array = mv.get("hit_segments", []) as Array
		buf.put_32(segs.size())

	# All ultimates sorted by num_id
	var ult_ids: Array[int] = move_db.get_sorted_ultimate_ids()
	buf.put_32(ult_ids.size())
	for uid: int in ult_ids:
		var ult: Dictionary = move_db.get_ultimate_by_num_id(uid)
		buf.put_32(uid)
		buf.put_32(int(ult["super_flash_frames"]))
		buf.put_32(int(ult["starter_startup"]))
		buf.put_32(int(ult["starter_active"]))
		buf.put_32(int(ult["starter_recovery_whiff"]))
		buf.put_32(int(ult["starter_recovery_block"]))
		buf.put_32(int(ult["phase2_total_frames"]))
		buf.put_32(int(ult["scaling_floor_permille"]))
		var beats: Array = ult.get("beats", []) as Array
		buf.put_32(beats.size())
		for b: Variant in beats:
			var bd: Dictionary = b as Dictionary
			buf.put_32(int(bd.get("frame", 0)))
			buf.put_32(int(bd.get("dmg", 0)))
			buf.put_32(int(bd.get("is_final_blow", 0)))
	return CombatState.fnv1a_32(buf.data_array)
