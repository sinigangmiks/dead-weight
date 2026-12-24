class_name ReplayStore
extends RefCounted

## Manages .dwrep replay persistence under user://replays/ with atomic write,
## combat_quarantine deferral queue, and rolling cap: 5 recent + 3 pinned/DESYNC_FLAGGED.

const REPLAY_DIR: String = "user://replays"
const MAX_RECENT: int = 5
const MAX_PINNED_OR_FLAGGED: int = 3

var _pending_queue: Array[Dictionary] = []
var _write_seq: int = 0


func _init() -> void:
	DirAccess.make_dir_recursive_absolute(REPLAY_DIR)


func queue_or_save(replay: MatchReplay, label: String, quarantine_active: bool) -> String:
	var raw: PackedByteArray = replay.serialize()
	_write_seq += 1
	var fname: String = "%s_%d_%d_%03d.dwrep" % [
		label.to_lower().replace(" ", "_"),
		replay.match_seed & 0xFFFF,
		replay.total_frames,
		_write_seq,
	]
	if quarantine_active:
		_pending_queue.append({"filename": fname, "bytes": raw, "flags": replay.flags})
		return "QUEUED"
	return _write_atomic(fname, raw)


func get_pending_count() -> int:
	return _pending_queue.size()


func flush_pending(quarantine_active: bool) -> int:
	if quarantine_active or _pending_queue.is_empty():
		return 0
	var written: int = 0
	var items: Array[Dictionary] = _pending_queue.duplicate()
	_pending_queue.clear()
	for it: Dictionary in items:
		var path: String = _write_atomic(str(it["filename"]), it["bytes"] as PackedByteArray)
		if not path.is_empty():
			written += 1
	return written


func _write_atomic(filename: String, data: PackedByteArray) -> String:
	DirAccess.make_dir_recursive_absolute(REPLAY_DIR)
	var final_path: String = "%s/%s" % [REPLAY_DIR, filename]
	var tmp_path: String = final_path + ".tmp"
	var f: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if f == null:
		return ""
	f.store_buffer(data)
	f.flush()
	f.close()
	var check_bytes: PackedByteArray = FileAccess.get_file_as_bytes(tmp_path)
	if check_bytes.size() != data.size():
		DirAccess.remove_absolute(tmp_path)
		return ""
	if FileAccess.file_exists(final_path):
		DirAccess.remove_absolute(final_path)
	if DirAccess.rename_absolute(tmp_path, final_path) != OK:
		return ""
	enforce_rolling_cap()
	return final_path


func list_replays() -> Array[Dictionary]:
	DirAccess.make_dir_recursive_absolute(REPLAY_DIR)
	var out: Array[Dictionary] = []
	var da: DirAccess = DirAccess.open(REPLAY_DIR)
	if da == null:
		return out
	da.list_dir_begin()
	var nm: String = da.get_next()
	while not nm.is_empty():
		if not da.current_is_dir() and nm.ends_with(".dwrep"):
			var full: String = "%s/%s" % [REPLAY_DIR, nm]
			var raw: PackedByteArray = FileAccess.get_file_as_bytes(full)
			var flags_val: int = 0
			var frames_val: int = 0
			if raw.size() >= MatchReplay.HEADER_SIZE:
				var hdr: StreamPeerBuffer = StreamPeerBuffer.new()
				hdr.big_endian = false
				hdr.data_array = raw.slice(0, MatchReplay.HEADER_SIZE)
				var _m: Array = hdr.get_data(4)
				var _v: int = hdr.get_u16()
				flags_val = hdr.get_u16()
				var _sc: int = hdr.get_u32()
				var _sd: int = hdr.get_u32()
				frames_val = hdr.get_u32()
			var mtime: int = int(FileAccess.get_modified_time(full))
			out.append({
				"filename": nm,
				"path": full,
				"bytes": raw.size(),
				"frames": frames_val,
				"flags": flags_val,
				"pinned": (flags_val & MatchReplay.FLAG_PINNED) != 0,
				"desync": (flags_val & MatchReplay.FLAG_DESYNC_FLAGGED) != 0,
				"mtime": mtime,
			})
		nm = da.get_next()
	da.list_dir_end()
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var ma: int = int(a["mtime"])
		var mb: int = int(b["mtime"])
		if ma != mb:
			return ma > mb
		return str(a["filename"]) > str(b["filename"])
	)
	return out


func enforce_rolling_cap() -> void:
	var all_entries: Array[Dictionary] = list_replays()
	var recent: Array[Dictionary] = []
	var pinned_or_flagged: Array[Dictionary] = []
	for e: Dictionary in all_entries:
		if bool(e["pinned"]) or bool(e["desync"]):
			pinned_or_flagged.append(e)
		else:
			recent.append(e)
	for i: int in range(MAX_RECENT, recent.size()):
		DirAccess.remove_absolute(str(recent[i]["path"]))
	for j: int in range(MAX_PINNED_OR_FLAGGED, pinned_or_flagged.size()):
		DirAccess.remove_absolute(str(pinned_or_flagged[j]["path"]))


func load_replay(path: String, expected_schema_hash: int) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {"ok": false, "error": "NOT_FOUND"}
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(path)
	return MatchReplay.deserialize(bytes, expected_schema_hash)


func toggle_pinned(path: String, expected_schema_hash: int) -> bool:
	var res: Dictionary = load_replay(path, expected_schema_hash)
	if not bool(res.get("ok", false)):
		return false
	var rep: MatchReplay = res["replay"] as MatchReplay
	rep.flags = rep.flags ^ MatchReplay.FLAG_PINNED
	var fname: String = path.get_file()
	return not _write_atomic(fname, rep.serialize()).is_empty()


func clear_all_for_test() -> void:
	for e: Dictionary in list_replays():
		DirAccess.remove_absolute(str(e["path"]))
	_pending_queue.clear()
