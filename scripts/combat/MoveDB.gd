class_name MoveDB
extends RefCounted

## Loads all 65 moves (5 styles x 13 moves) + 15 ultimates into strictly integer dictionaries.
## Computes deterministic hit_segments for multi-hit hit_group_mask and combat_schema_hash.

const STYLE_ORDER: Array[String] = [
	"streetfighting",
	"dirty_boxing",
	"wrestling",
	"kickboxing",
	"martial_arts",
]

const ULTIMATES_PATH: String = "res://data/ultimates.json"

# Heights
const HEIGHT_HIGH: int = 0
const HEIGHT_MID: int = 1
const HEIGHT_LOW: int = 2
const HEIGHT_OVERHEAD: int = 3
const HEIGHT_THROW: int = 4
const HEIGHT_PARRY: int = 5
const HEIGHT_LOW_MID: int = 6
const HEIGHT_HIGH_MID: int = 7

# Hit advantage types
const ADV_NORMAL: int = 0
const ADV_LAUNCH: int = 1
const ADV_KD: int = 2
const ADV_SPLAT: int = 3

# Starter types for ultimates
const STARTER_STRIKE: int = 0
const STARTER_GRAB: int = 1
const STARTER_COUNTER_OR_STRIKE: int = 2

# Property bitflags
const PROP_CHAIN_5L_ONCE: int = 1 << 0
const PROP_STARTER_SCALE_850: int = 1 << 1
const PROP_PLUS_ON_BLOCK: int = 1 << 2
const PROP_COUNTER_CRUMBLE: int = 1 << 3
const PROP_CANCEL_ON_HIT: int = 1 << 4
const PROP_CANCEL_ON_BLOCK: int = 1 << 5
const PROP_NO_BLOCK_CANCEL: int = 1 << 6
const PROP_ANTI_AIR: int = 1 << 7
const PROP_JUMP_CANCEL_ON_HIT: int = 1 << 8
const PROP_OVERHEAD: int = 1 << 9
const PROP_LOW_CRUSH: int = 1 << 10
const PROP_THROW: int = 1 << 11
const PROP_WALL_WHIP: int = 1 << 12
const PROP_WALL_SPLAT: int = 1 << 13
const PROP_PARRY_HIGH_MID: int = 1 << 14
const PROP_PARRY_OVH: int = 1 << 15
const PROP_COMMAND_GRAB: int = 1 << 16
const PROP_SIDE_SWITCH: int = 1 << 17
const PROP_HARD_KD: int = 1 << 18
const PROP_ADVANCING: int = 1 << 19
const PROP_HEAVY_PUSHBACK: int = 1 << 20
const PROP_LONG_REACH: int = 1 << 21
const PROP_SHORT_REACH: int = 1 << 22
const PROP_WALL_CARRY: int = 1 << 23
const PROP_EXTRA_HYPE: int = 1 << 24
const PROP_MULTI_HIT: int = 1 << 25
const PROP_WIDE_GRAB: int = 1 << 26
const PROP_LONG_WALL_WHIP: int = 1 << 27
const PROP_SPECIAL_A: int = 1 << 28
const PROP_SPECIAL_B: int = 1 << 29

var moves_by_num_id: Dictionary = {}
var moves_by_style_input: Dictionary = {}
var ultimates_by_id: Dictionary = {}
var ultimates_by_num_id: Dictionary = {}
var _sorted_move_ids: Array[int] = []
var _sorted_ult_ids: Array[int] = []
var _schema_hash: int = 0


func _init() -> void:
	load_all()


func load_all() -> void:
	moves_by_num_id.clear()
	moves_by_style_input.clear()
	ultimates_by_id.clear()
	ultimates_by_num_id.clear()
	_sorted_move_ids.clear()
	_sorted_ult_ids.clear()

	for style_id: String in STYLE_ORDER:
		var path: String = "res://data/moves/%s.json" % style_id
		if not FileAccess.file_exists(path):
			continue
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not (parsed is Dictionary):
			continue
		var raw_moves: Variant = (parsed as Dictionary).get("moves", [])
		if not (raw_moves is Array):
			continue
		for item: Variant in raw_moves:
			if item is Dictionary:
				var mv: Dictionary = _normalize_move(style_id, item as Dictionary)
				var num_id: int = int(mv["num_id"])
				moves_by_num_id[num_id] = mv
				moves_by_style_input["%s:%s" % [style_id, str(mv["input"])]] = mv
				_sorted_move_ids.append(num_id)

	_sorted_move_ids.sort()

	if FileAccess.file_exists(ULTIMATES_PATH):
		var uparsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ULTIMATES_PATH))
		if uparsed is Dictionary:
			var raw_ults: Variant = (uparsed as Dictionary).get("ultimates", [])
			if raw_ults is Array:
				var next_num: int = 901
				for uitem: Variant in raw_ults:
					if uitem is Dictionary:
						var u: Dictionary = _normalize_ultimate(next_num, uitem as Dictionary)
						ultimates_by_id[str(u["id"])] = u
						ultimates_by_num_id[next_num] = u
						_sorted_ult_ids.append(next_num)
						next_num += 1
	_sorted_ult_ids.sort()
	_schema_hash = BuildResolver.compute_combat_schema_hash(self)


func _normalize_height(h_str: String) -> int:
	match h_str.to_lower():
		"high":
			return HEIGHT_HIGH
		"mid":
			return HEIGHT_MID
		"low":
			return HEIGHT_LOW
		"overhead":
			return HEIGHT_OVERHEAD
		"throw":
			return HEIGHT_THROW
		"parry":
			return HEIGHT_PARRY
		"low_mid":
			return HEIGHT_LOW_MID
		"high_mid":
			return HEIGHT_HIGH_MID
		_:
			return HEIGHT_MID


func _normalize_move(style_id: String, raw: Dictionary) -> Dictionary:
	var props_mask: int = 0
	var armor_start: int = 0
	var armor_end: int = 0
	var invuln_start: int = 0
	var invuln_end: int = 0

	var raw_props: Variant = raw.get("properties", [])
	if raw_props is Array:
		for p: Variant in raw_props:
			var ps: String = str(p)
			if ps.begins_with("armor_"):
				var parts: PackedStringArray = ps.split("_")
				if parts.size() == 3:
					armor_start = int(parts[1])
					armor_end = int(parts[2])
			elif ps.begins_with("strike_invuln_"):
				var iparts: PackedStringArray = ps.split("_")
				if iparts.size() == 4:
					invuln_start = int(iparts[2])
					invuln_end = int(iparts[3])
			match ps:
				"chain_5l_once": props_mask |= PROP_CHAIN_5L_ONCE
				"starter_scale_850": props_mask |= PROP_STARTER_SCALE_850
				"plus_on_block": props_mask |= PROP_PLUS_ON_BLOCK
				"counter_crumble": props_mask |= PROP_COUNTER_CRUMBLE
				"cancel_on_hit": props_mask |= PROP_CANCEL_ON_HIT
				"cancel_on_block": props_mask |= PROP_CANCEL_ON_BLOCK
				"no_block_cancel": props_mask |= PROP_NO_BLOCK_CANCEL
				"anti_air": props_mask |= PROP_ANTI_AIR
				"jump_cancel_on_hit": props_mask |= PROP_JUMP_CANCEL_ON_HIT
				"overhead": props_mask |= PROP_OVERHEAD
				"low_crush": props_mask |= PROP_LOW_CRUSH
				"throw": props_mask |= PROP_THROW
				"wall_whip": props_mask |= PROP_WALL_WHIP
				"wall_splat": props_mask |= PROP_WALL_SPLAT
				"parry_high_mid": props_mask |= PROP_PARRY_HIGH_MID
				"parry_high_mid_ovh": props_mask |= (PROP_PARRY_HIGH_MID | PROP_PARRY_OVH)
				"command_grab": props_mask |= (PROP_COMMAND_GRAB | PROP_THROW)
				"side_switch": props_mask |= PROP_SIDE_SWITCH
				"hard_kd": props_mask |= PROP_HARD_KD
				"advancing": props_mask |= PROP_ADVANCING
				"heavy_pushback": props_mask |= PROP_HEAVY_PUSHBACK
				"long_reach": props_mask |= PROP_LONG_REACH
				"short_reach": props_mask |= PROP_SHORT_REACH
				"wall_carry": props_mask |= PROP_WALL_CARRY
				"extra_hype": props_mask |= PROP_EXTRA_HYPE
				"multi_hit": props_mask |= PROP_MULTI_HIT
				"wide_grab_range": props_mask |= PROP_WIDE_GRAB
				"long_wall_whip": props_mask |= (PROP_LONG_WALL_WHIP | PROP_WALL_WHIP)
				"special_a": props_mask |= PROP_SPECIAL_A
				"special_b": props_mask |= PROP_SPECIAL_B

	var active_frames: int = maxi(1, int(raw.get("active", 3)))
	var hit_segments: Array[Dictionary] = []
	var raw_mh: Variant = raw.get("multi_hit_active", [])
	if raw_mh is Array and not (raw_mh as Array).is_empty():
		props_mask |= PROP_MULTI_HIT
		var cursor: int = 0
		var idx: int = 0
		for seg_dur_v: Variant in raw_mh:
			var seg_dur: int = maxi(1, int(seg_dur_v))
			hit_segments.append({
				"idx": idx,
				"start": cursor,
				"end": cursor + seg_dur - 1,
				"bit": 1 << idx,
			})
			cursor += seg_dur
			idx += 1
		active_frames = maxi(active_frames, cursor)
	else:
		hit_segments.append({
			"idx": 0,
			"start": 0,
			"end": active_frames - 1,
			"bit": 1,
		})

	var hit_adv_raw: Variant = raw.get("hit_adv", 0)
	var adv_type: int = ADV_NORMAL
	var hit_adv_val: int = 0
	if hit_adv_raw is String:
		match str(hit_adv_raw).to_lower():
			"launch": adv_type = ADV_LAUNCH
			"kd": adv_type = ADV_KD
			"splat": adv_type = ADV_SPLAT
	else:
		hit_adv_val = int(hit_adv_raw)

	var input_key: String = str(raw.get("input", ""))
	var height_int: int = _normalize_height(str(raw.get("height", "mid")))
	var hb: Array[int] = _default_hitbox(input_key, height_int, props_mask)

	return {
		"num_id": int(raw.get("num_id", 0)),
		"style_id": style_id,
		"input": input_key,
		"name": str(raw.get("name", input_key)),
		"height": height_int,
		"cancel_tier": int(raw.get("cancel_tier", 0)),
		"startup": int(raw.get("startup", 5)),
		"active": active_frames,
		"recovery": int(raw.get("recovery", 10)),
		"damage": int(raw.get("damage", 40000)),
		"guard_damage": int(raw.get("guard_damage", 8000)),
		"hit_adv_type": adv_type,
		"hit_adv": hit_adv_val,
		"block_adv": int(raw.get("block_adv", 0)),
		"hitstun": int(raw.get("hitstun", 14)),
		"blockstun": int(raw.get("blockstun", 11)),
		"props": props_mask,
		"armor_start": armor_start,
		"armor_end": armor_end,
		"invuln_start": invuln_start,
		"invuln_end": invuln_end,
		"hit_segments": hit_segments,
		"hx_min": hb[0],
		"hx_max": hb[1],
		"hy_min": hb[2],
		"hy_max": hb[3],
	}


func _default_hitbox(input_key: String, height_int: int, props_mask: int) -> Array[int]:
	var reach: int = 112000
	var y_min: int = 56000
	var y_max: int = 148000
	match input_key:
		"5L":
			reach = 104000; y_min = 95000; y_max = 165000
		"2L":
			reach = 102000; y_min = 0; y_max = 62000
		"6L":
			reach = 122000; y_min = 75000; y_max = 152000
		"5K":
			reach = 126000; y_min = 52000; y_max = 136000
		"2K":
			reach = 128000; y_min = 0; y_max = 58000
		"5H":
			reach = 136000; y_min = 66000; y_max = 160000
		"2H":
			reach = 118000; y_min = 42000; y_max = 236000
		"6H":
			reach = 132000; y_min = 60000; y_max = 178000
		"5G", "6G":
			reach = 88000; y_min = 0; y_max = 162000
		"2G_A", "2G_B":
			reach = 138000 if height_int != HEIGHT_THROW else 104000
			y_min = 24000; y_max = 168000
	if (props_mask & PROP_SHORT_REACH) != 0:
		reach -= 16000
	if (props_mask & PROP_LONG_REACH) != 0:
		reach += 28000
	if (props_mask & PROP_WIDE_GRAB) != 0:
		reach += 24000
	if (props_mask & PROP_ANTI_AIR) != 0:
		y_max = maxi(y_max, 236000)
	return [10000, reach, y_min, y_max]


func _normalize_ultimate(num_id: int, raw: Dictionary) -> Dictionary:
	var st_str: String = str(raw.get("starter_type", "strike")).to_lower()
	var st_type: int = STARTER_STRIKE
	if st_str == "grab":
		st_type = STARTER_GRAB
	elif st_str == "counter_or_strike":
		st_type = STARTER_COUNTER_OR_STRIKE

	var inv_arr: Array = raw.get("invuln_window", [0, 0]) as Array
	var arm_arr: Array = raw.get("armor_window", [0, 0]) as Array
	var beats: Array[Dictionary] = []
	var raw_beats: Variant = raw.get("beats", [])
	if raw_beats is Array:
		for rb: Variant in raw_beats:
			if rb is Dictionary:
				var bd: Dictionary = rb as Dictionary
				beats.append({
					"frame": int(bd.get("frame", 12)),
					"clip": str(bd.get("clip", "strike_5H")),
					"dmg": int(bd.get("dmg", 65000)),
					"hitstop": int(bd.get("hitstop", 6)),
					"sfx": str(bd.get("sfx", "hit_heavy_1")),
					"cam_zoom_permille": int(bd.get("cam_zoom_permille", 1160)),
					"shake_px": int(bd.get("shake_px", 5)),
					"is_final_blow": 1 if bool(bd.get("is_final_blow", false)) else 0,
					"knockback_vx": int(bd.get("knockback_vx", 13500)),
					"knockback_vy": int(bd.get("knockback_vy", 4500)),
				})

	return {
		"num_id": num_id,
		"id": str(raw.get("id", "")),
		"display_name": str(raw.get("display_name", "FINISHER")),
		"base_style": str(raw.get("base_style", "streetfighting")),
		"owner_icon_id": str(raw.get("owner_icon_id", "")),
		"super_flash_frames": int(raw.get("super_flash_frames", 18)),
		"starter_type": st_type,
		"starter_startup": int(raw.get("starter_startup", 10)),
		"starter_active": int(raw.get("starter_active", 4)),
		"starter_recovery_whiff": int(raw.get("starter_recovery_whiff", 34)),
		"starter_recovery_block": int(raw.get("starter_recovery_block", 28)),
		"invuln_start": int(inv_arr[0]) if inv_arr.size() >= 2 else 0,
		"invuln_end": int(inv_arr[1]) if inv_arr.size() >= 2 else 0,
		"armor_start": int(arm_arr[0]) if arm_arr.size() >= 2 else 0,
		"armor_end": int(arm_arr[1]) if arm_arr.size() >= 2 else 0,
		"execute_eligible": 1 if bool(raw.get("execute_eligible", true)) else 0,
		"scaling_floor_permille": int(raw.get("scaling_floor_permille", 500)),
		"phase2_total_frames": int(raw.get("phase2_total_frames", 114)),
		"counter_bonus_dmg": int(raw.get("counter_bonus_dmg", 0)),
		"beats": beats,
	}


func get_move_count() -> int:
	return moves_by_num_id.size()


func get_ultimate_count() -> int:
	return ultimates_by_id.size()


func get_move(num_id: int) -> Dictionary:
	return moves_by_num_id.get(num_id, {}) as Dictionary


func get_move_by_style_input(style_id: String, input_key: String) -> Dictionary:
	return moves_by_style_input.get("%s:%s" % [style_id, input_key], {}) as Dictionary


func get_ultimate(ult_id: String) -> Dictionary:
	return ultimates_by_id.get(ult_id, {}) as Dictionary


func get_ultimate_by_num_id(num_id: int) -> Dictionary:
	return ultimates_by_num_id.get(num_id, {}) as Dictionary


func get_default_ultimate_for_style(style_id: String) -> Dictionary:
	for uid: int in _sorted_ult_ids:
		var u: Dictionary = ultimates_by_num_id[uid] as Dictionary
		if str(u.get("base_style", "")) == style_id and str(u.get("owner_icon_id", "")).is_empty():
			return u
	if not _sorted_ult_ids.is_empty():
		return ultimates_by_num_id[_sorted_ult_ids[0]] as Dictionary
	return {}


func get_sorted_move_ids() -> Array[int]:
	return _sorted_move_ids


func get_sorted_ultimate_ids() -> Array[int]:
	return _sorted_ult_ids


func get_combat_schema_hash() -> int:
	return _schema_hash


static func style_to_index(style_id: String) -> int:
	var idx: int = STYLE_ORDER.find(style_id)
	return idx if idx >= 0 else 0


static func index_to_style(idx: int) -> String:
	if idx >= 0 and idx < STYLE_ORDER.size():
		return STYLE_ORDER[idx]
	return STYLE_ORDER[0]
