extends Node

## 3-slot atomic JSON save manager (tmp -> validate -> bak -> rename).
## Hard-blocked during AdaptivePerfManager.combat_quarantine.

signal save_blocked(reason: String)
signal slot_loaded(slot_id: int)
signal slot_saved(slot_id: int)

const SAVE_DIR: String = "user://saves"
const MAX_SLOTS: int = 3

var active_slot: int = 1
var current_data: Dictionary = {}


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)
	current_data = _default_slot_data(active_slot)


func _slot_path(slot_id: int) -> String:
	return "%s/slot_%d.json" % [SAVE_DIR, clampi(slot_id, 1, MAX_SLOTS)]


func _default_slot_data(slot_id: int) -> Dictionary:
	return {
		"schema_version": AppConfig.SAVE_SCHEMA_VERSION,
		"slot_id": slot_id,
		"profile_name": "PLAYER %d" % slot_id,
		"selected_fighter_id": "datu",
		"level": 1,
		"xp": 0,
		"xp_max": 500,
		"xp_limiter": {
			"day_key": "",
			"earned_today": 0,
			"daily_cap": 1500,
		},
		"style_xp": {
			"dirty_boxing": 0,
			"kickboxing": 0,
			"martial_arts": 0,
			"streetfighting": 0,
			"wrestling": 0,
		},
		"custom_build": {
			"body_build": "balanced",
			"style_slot_1": "dirty_boxing",
			"style_slot_2": "streetfighting",
			"ultimate_id": "datu_grave_shift",
		},
	}


static func format_stat_clamped(cur: int, max_val: int) -> String:
	var safe_max: int = maxi(1, max_val)
	var safe_cur: int = clampi(cur, 0, safe_max)
	return "%d / %d" % [safe_cur, safe_max]


func save_slot(slot_id: int = active_slot, payload: Dictionary = {}) -> bool:
	if AdaptivePerfManager.combat_quarantine:
		save_blocked.emit("combat_quarantine")
		return false

	var sid: int = clampi(slot_id, 1, MAX_SLOTS)
	var data: Dictionary = payload if not payload.is_empty() else current_data
	if data.is_empty():
		data = _default_slot_data(sid)
	data["schema_version"] = AppConfig.SAVE_SCHEMA_VERSION
	data["slot_id"] = sid

	DirAccess.make_dir_recursive_absolute(SAVE_DIR)
	var final_path: String = _slot_path(sid)
	var tmp_path: String = final_path + ".tmp"
	var bak_path: String = final_path + ".bak"
	var json_text: String = JSON.stringify(data, "\t")

	var f_tmp: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if f_tmp == null:
		return false
	f_tmp.store_string(json_text)
	f_tmp.flush()
	f_tmp.close()

	# Validate written JSON before rotating backup
	var verify_text: String = FileAccess.get_file_as_string(tmp_path)
	var parsed: Variant = JSON.parse_string(verify_text)
	if not (parsed is Dictionary):
		DirAccess.remove_absolute(tmp_path)
		return false

	if FileAccess.file_exists(final_path):
		if FileAccess.file_exists(bak_path):
			DirAccess.remove_absolute(bak_path)
		DirAccess.rename_absolute(final_path, bak_path)

	var rename_err: Error = DirAccess.rename_absolute(tmp_path, final_path)
	if rename_err != OK:
		return false

	active_slot = sid
	current_data = (parsed as Dictionary).duplicate(true)
	slot_saved.emit(sid)
	return true


func load_slot(slot_id: int = active_slot) -> Dictionary:
	var sid: int = clampi(slot_id, 1, MAX_SLOTS)
	var final_path: String = _slot_path(sid)
	var bak_path: String = final_path + ".bak"
	var candidate: Dictionary = _try_parse_file(final_path)
	if candidate.is_empty():
		candidate = _try_parse_file(bak_path)
	if candidate.is_empty():
		candidate = _default_slot_data(sid)
	active_slot = sid
	current_data = candidate
	slot_loaded.emit(sid)
	return current_data


func _try_parse_file(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if parsed is Dictionary:
		return parsed as Dictionary
	return {}


func get_profile_badge_text() -> String:
	var pname: String = str(current_data.get("profile_name", "PLAYER 1"))
	var lv: int = int(current_data.get("level", 1))
	var xp_cur: int = int(current_data.get("xp", 0))
	var xp_max: int = int(current_data.get("xp_max", 500))
	return "%s | LV %02d | XP %s" % [pname, lv, format_stat_clamped(xp_cur, xp_max)]
