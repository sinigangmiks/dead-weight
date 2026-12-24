class_name MatchReplay
extends RefCounted

## Compact binary .dwrep (DWR1) replay format.
## - 56 B fixed header
## - 296 B setup metadata (frozen 32 B FighterMods + 51 B RGB LUTs per fighter)
## - Flat 4 B/frame [p1_mask: u16, p2_mask: u16], pre-allocated 18000 frames in RAM
## - 279 B round checkpoints (round_idx: u8 + frame_num: u32 + reserved: u16 + 272 B snapshot)
## - 30f sparse FNV-1a hash table (8 B/entry)
## Rejects combat_schema_hash mismatch cleanly and supports Replay Takeover.

const MAGIC_ASCII: String = "DWR1"
const FORMAT_VER: int = 1
const HEADER_SIZE: int = 56
const SETUP_SIZE: int = 296
const MAX_FRAMES: int = 18000
const CHECKPOINT_SIZE: int = 279
const HASH_INTERVAL_FRAMES: int = 30
const HASH_ENTRY_SIZE: int = 8

const FLAG_PINNED: int = 1 << 0
const FLAG_DESYNC_FLAGGED: int = 1 << 1
const FLAG_CPU_P2: int = 1 << 2
const FLAG_GEAR_MODE: int = 1 << 3

var flags: int = 0
var combat_schema_hash: int = 0
var match_seed: int = 0x6D2B79F5
var total_frames: int = 0
var setup_bytes: PackedByteArray = PackedByteArray()
var setup_meta: Dictionary = {}

# Pre-allocated 18000 * 4 = 72000 bytes in RAM (zero per-frame heap alloc)
var _input_stream: PackedByteArray = PackedByteArray()
var _checkpoints: Array[Dictionary] = []
var _sparse_hashes: Array[Dictionary] = []


func _init() -> void:
	_input_stream.resize(MAX_FRAMES * 4)
	setup_bytes.resize(SETUP_SIZE)


func begin_recording(sim: CombatSim, cfg: Dictionary, p1_lut_rgb: PackedByteArray, p2_lut_rgb: PackedByteArray, is_cpu_p2: bool = true) -> void:
	combat_schema_hash = sim.schema_hash
	match_seed = int(cfg.get("match_seed", sim.rng_state)) & 0xFFFFFFFF
	flags = 0
	if is_cpu_p2:
		flags |= FLAG_CPU_P2
	if int(cfg.get("build_mode", BuildResolver.MODE_FAIR)) == BuildResolver.MODE_GEAR:
		flags |= FLAG_GEAR_MODE
	total_frames = 0
	_checkpoints.clear()
	_sparse_hashes.clear()
	setup_meta = cfg.duplicate(true)
	setup_bytes = _pack_setup(sim, cfg, p1_lut_rgb, p2_lut_rgb)
	# Record round 0 opening checkpoint immediately!
	record_checkpoint(0, 0, sim.pack_snapshot())


func _write_fixed_ascii(buf: StreamPeerBuffer, text: String, byte_len: int) -> void:
	var raw: PackedByteArray = text.to_utf8_buffer()
	for i: int in range(byte_len):
		buf.put_u8(int(raw[i]) if i < raw.size() else 0)


static func _read_fixed_ascii(buf: StreamPeerBuffer, byte_len: int) -> String:
	var bytes: PackedByteArray = PackedByteArray()
	for _i: int in range(byte_len):
		var b: int = buf.get_u8()
		if b != 0:
			bytes.append(b)
	return bytes.get_string_from_utf8()


func _pack_setup(sim: CombatSim, cfg: Dictionary, p1_lut_rgb: PackedByteArray, p2_lut_rgb: PackedByteArray) -> PackedByteArray:
	var buf: StreamPeerBuffer = StreamPeerBuffer.new()
	buf.big_endian = false
	# 32B + 32B = 64B
	var m1: PackedByteArray = sim.mods_p1.pack_mods()
	var m2: PackedByteArray = sim.mods_p2.pack_mods()
	buf.put_data(m1)
	buf.put_data(m2)
	# 51B + 51B = 102B (total 166B)
	for i: int in range(51):
		buf.put_u8(int(p1_lut_rgb[i]) if i < p1_lut_rgb.size() else 0)
	for i: int in range(51):
		buf.put_u8(int(p2_lut_rgb[i]) if i < p2_lut_rgb.size() else 0)
	# 12B metadata (total 178B)
	buf.put_u16(int(sim.loadout_p1.get("ultimate_num_id", 0)) & 0xFFFF)
	buf.put_u16(int(sim.loadout_p2.get("ultimate_num_id", 0)) & 0xFFFF)
	buf.put_u8(MoveDB.style_to_index(str(cfg.get("p1_style1", "dirty_boxing"))))
	buf.put_u8(MoveDB.style_to_index(str(cfg.get("p1_style2", "streetfighting"))))
	buf.put_u8(MoveDB.style_to_index(str(cfg.get("p2_style1", "wrestling"))))
	buf.put_u8(MoveDB.style_to_index(str(cfg.get("p2_style2", "streetfighting"))))
	buf.put_u8(sim.left_boundary & 0xFF)
	buf.put_u8(sim.right_boundary & 0xFF)
	buf.put_u8(int(cfg.get("build_mode", BuildResolver.MODE_FAIR)) & 0xFF)
	buf.put_u8(int(cfg.get("cpu_tier", CpuBot.TIER_STREET)) & 0xFF)
	# 118B fixed strings (total 296B exact!)
	_write_fixed_ascii(buf, str(cfg.get("arena_id", "balen_abu_yard")), 24)
	_write_fixed_ascii(buf, str(cfg.get("p1_fighter_id", "datu")), 15)
	_write_fixed_ascii(buf, str(cfg.get("p2_fighter_id", "braga")), 15)
	_write_fixed_ascii(buf, str(sim.loadout_p1.get("ultimate_id", "datu_grave_shift")), 32)
	_write_fixed_ascii(buf, str(sim.loadout_p2.get("ultimate_id", "braga_port_hook")), 32)
	return buf.data_array


static func _unpack_setup(bytes: PackedByteArray) -> Dictionary:
	if bytes.size() != SETUP_SIZE:
		return {}
	var buf: StreamPeerBuffer = StreamPeerBuffer.new()
	buf.big_endian = false
	buf.data_array = bytes
	var m1_res: Array = buf.get_data(32)
	var m2_res: Array = buf.get_data(32)
	var l1_res: Array = buf.get_data(51)
	var l2_res: Array = buf.get_data(51)
	var p1_ult_num: int = buf.get_u16()
	var p2_ult_num: int = buf.get_u16()
	var p1_s1: String = MoveDB.index_to_style(buf.get_u8())
	var p1_s2: String = MoveDB.index_to_style(buf.get_u8())
	var p2_s1: String = MoveDB.index_to_style(buf.get_u8())
	var p2_s2: String = MoveDB.index_to_style(buf.get_u8())
	var lb: String = "crowd" if buf.get_u8() == CombatState.BOUNDARY_CROWD else "wall"
	var rb: String = "wall" if buf.get_u8() == CombatState.BOUNDARY_WALL else "crowd"
	var build_mode: int = buf.get_u8()
	var cpu_tier: int = buf.get_u8()
	var arena_id: String = _read_fixed_ascii(buf, 24)
	var p1_fid: String = _read_fixed_ascii(buf, 15)
	var p2_fid: String = _read_fixed_ascii(buf, 15)
	var p1_ult_id: String = _read_fixed_ascii(buf, 32)
	var p2_ult_id: String = _read_fixed_ascii(buf, 32)
	return {
		"p1_mods_bytes": m1_res[1] as PackedByteArray,
		"p2_mods_bytes": m2_res[1] as PackedByteArray,
		"p1_lut_rgb": l1_res[1] as PackedByteArray,
		"p2_lut_rgb": l2_res[1] as PackedByteArray,
		"p1_ultimate_num_id": p1_ult_num,
		"p2_ultimate_num_id": p2_ult_num,
		"p1_style1": p1_s1,
		"p1_style2": p1_s2,
		"p2_style1": p2_s1,
		"p2_style2": p2_s2,
		"left_boundary": lb,
		"right_boundary": rb,
		"build_mode": build_mode,
		"cpu_tier": cpu_tier,
		"arena_id": arena_id,
		"p1_fighter_id": p1_fid,
		"p2_fighter_id": p2_fid,
		"p1_ultimate_id": p1_ult_id,
		"p2_ultimate_id": p2_ult_id,
	}


func record_frame(p1_mask: int, p2_mask: int, post_step_sim: CombatSim = null) -> bool:
	if total_frames >= MAX_FRAMES:
		return false
	var off: int = total_frames * 4
	var m1: int = p1_mask & 0xFFFF
	var m2: int = p2_mask & 0xFFFF
	_input_stream[off] = m1 & 0xFF
	_input_stream[off + 1] = (m1 >> 8) & 0xFF
	_input_stream[off + 2] = m2 & 0xFF
	_input_stream[off + 3] = (m2 >> 8) & 0xFF
	total_frames += 1

	if post_step_sim != null and (total_frames % HASH_INTERVAL_FRAMES) == 0:
		_sparse_hashes.append({
			"frame": total_frames,
			"hash": post_step_sim.compute_state_hash(),
		})
	return true


func record_checkpoint(round_idx: int, frame_idx: int, snapshot_bytes: PackedByteArray) -> void:
	if snapshot_bytes.size() != CombatState.SNAPSHOT_SIZE_BYTES:
		return
	_checkpoints.append({
		"round_idx": round_idx & 0xFF,
		"frame_num": frame_idx & 0xFFFFFFFF,
		"snapshot": snapshot_bytes,
	})


func get_frame_inputs(frame_idx: int) -> Vector2i:
	if frame_idx < 0 or frame_idx >= total_frames:
		return Vector2i.ZERO
	var off: int = frame_idx * 4
	var p1_m: int = int(_input_stream[off]) | (int(_input_stream[off + 1]) << 8)
	var p2_m: int = int(_input_stream[off + 2]) | (int(_input_stream[off + 3]) << 8)
	return Vector2i(p1_m, p2_m)


func get_checkpoint_count() -> int:
	return _checkpoints.size()


func get_checkpoint(idx: int) -> Dictionary:
	if idx >= 0 and idx < _checkpoints.size():
		return _checkpoints[idx]
	return {}


func get_hash_table() -> Array[Dictionary]:
	return _sparse_hashes


func get_takeover_snapshot(checkpoint_idx: int = 0) -> PackedByteArray:
	var cp: Dictionary = get_checkpoint(checkpoint_idx)
	if cp.is_empty():
		return PackedByteArray()
	return cp["snapshot"] as PackedByteArray


static func lut_texture_to_rgb51(tex: ImageTexture) -> PackedByteArray:
	var out: PackedByteArray = PackedByteArray()
	out.resize(51)
	if tex == null:
		return out
	var img: Image = tex.get_image()
	if img == null or img.get_width() < 17:
		return out
	for i: int in range(17):
		var c: Color = img.get_pixel(i, 0)
		out[i * 3] = clampi(int(roundf(c.r * 255.0)), 0, 255)
		out[i * 3 + 1] = clampi(int(roundf(c.g * 255.0)), 0, 255)
		out[i * 3 + 2] = clampi(int(roundf(c.b * 255.0)), 0, 255)
	return out


func serialize() -> PackedByteArray:
	var inputs_len: int = total_frames * 4
	var setup_offset: int = HEADER_SIZE
	var inputs_offset: int = setup_offset + SETUP_SIZE
	var cp_offset: int = inputs_offset + inputs_len
	var hash_offset: int = cp_offset + (_checkpoints.size() * CHECKPOINT_SIZE)

	# Build payload buffer first to compute exact payload_fnv32
	var payload: StreamPeerBuffer = StreamPeerBuffer.new()
	payload.big_endian = false
	payload.put_data(setup_bytes)
	if inputs_len > 0:
		payload.put_data(_input_stream.slice(0, inputs_len))
	for cp: Dictionary in _checkpoints:
		payload.put_u8(int(cp["round_idx"]) & 0xFF)
		payload.put_u32(int(cp["frame_num"]) & 0xFFFFFFFF)
		payload.put_u16(0)
		payload.put_data(cp["snapshot"] as PackedByteArray)
	for he: Dictionary in _sparse_hashes:
		payload.put_u32(int(he["frame"]) & 0xFFFFFFFF)
		payload.put_u32(int(he["hash"]) & 0xFFFFFFFF)

	var payload_bytes: PackedByteArray = payload.data_array
	var payload_fnv: int = CombatState.fnv1a_32(payload_bytes)

	var hdr: StreamPeerBuffer = StreamPeerBuffer.new()
	hdr.big_endian = false
	hdr.put_data(MAGIC_ASCII.to_ascii_buffer())
	hdr.put_u16(FORMAT_VER)
	hdr.put_u16(flags & 0xFFFF)
	hdr.put_u32(combat_schema_hash & 0xFFFFFFFF)
	hdr.put_u32(match_seed & 0xFFFFFFFF)
	hdr.put_u32(total_frames & 0xFFFFFFFF)
	hdr.put_u32(setup_offset)
	hdr.put_u32(inputs_offset)
	hdr.put_u32(cp_offset)
	hdr.put_u32(hash_offset)
	hdr.put_u32(_checkpoints.size())
	hdr.put_u32(_sparse_hashes.size())
	hdr.put_u32(SETUP_SIZE)
	hdr.put_u32(payload_fnv & 0xFFFFFFFF)
	hdr.put_u32(0)

	var final_buf: PackedByteArray = hdr.data_array
	final_buf.append_array(payload_bytes)
	return final_buf


static func deserialize(bytes: PackedByteArray, expected_schema_hash: int) -> Dictionary:
	if bytes.size() < HEADER_SIZE + SETUP_SIZE:
		return {"ok": false, "error": "TRUNCATED"}
	var hdr: StreamPeerBuffer = StreamPeerBuffer.new()
	hdr.big_endian = false
	hdr.data_array = bytes.slice(0, HEADER_SIZE)
	var magic: PackedByteArray = (hdr.get_data(4)[1]) as PackedByteArray
	if magic != MAGIC_ASCII.to_ascii_buffer():
		return {"ok": false, "error": "BAD_MAGIC"}
	var fmt_ver: int = hdr.get_u16()
	if fmt_ver != FORMAT_VER:
		return {"ok": false, "error": "BAD_VERSION"}
	var r_flags: int = hdr.get_u16()
	var r_schema: int = hdr.get_u32()
	var r_seed: int = hdr.get_u32()
	var r_frames: int = hdr.get_u32()
	var setup_off: int = hdr.get_u32()
	var inputs_off: int = hdr.get_u32()
	var cp_off: int = hdr.get_u32()
	var hash_off: int = hdr.get_u32()
	var cp_count: int = hdr.get_u32()
	var hash_count: int = hdr.get_u32()
	var setup_sz: int = hdr.get_u32()
	var payload_fnv: int = hdr.get_u32()

	if expected_schema_hash != 0 and r_schema != expected_schema_hash:
		return {"ok": false, "error": "SCHEMA_MISMATCH", "replay_schema": r_schema, "expected_schema": expected_schema_hash}

	var payload_bytes: PackedByteArray = bytes.slice(setup_off)
	if CombatState.fnv1a_32(payload_bytes) != payload_fnv:
		return {"ok": false, "error": "CORRUPT_PAYLOAD"}

	var expected_end: int = hash_off + (hash_count * HASH_ENTRY_SIZE)
	if setup_sz != SETUP_SIZE or r_frames > MAX_FRAMES or expected_end > bytes.size():
		return {"ok": false, "error": "INVALID_OFFSETS"}

	var rep: MatchReplay = MatchReplay.new()
	rep.flags = r_flags
	rep.combat_schema_hash = r_schema
	rep.match_seed = r_seed
	rep.total_frames = r_frames
	rep.setup_bytes = bytes.slice(setup_off, setup_off + SETUP_SIZE)
	rep.setup_meta = _unpack_setup(rep.setup_bytes)
	if r_frames > 0:
		var in_slice: PackedByteArray = bytes.slice(inputs_off, inputs_off + r_frames * 4)
		for i: int in range(in_slice.size()):
			rep._input_stream[i] = in_slice[i]

	var cp_buf: StreamPeerBuffer = StreamPeerBuffer.new()
	cp_buf.big_endian = false
	cp_buf.data_array = bytes.slice(cp_off, cp_off + cp_count * CHECKPOINT_SIZE)
	for _c: int in range(cp_count):
		var r_idx: int = cp_buf.get_u8()
		var f_num: int = cp_buf.get_u32()
		var _res: int = cp_buf.get_u16()
		var snap_bytes: PackedByteArray = (cp_buf.get_data(CombatState.SNAPSHOT_SIZE_BYTES)[1]) as PackedByteArray
		rep._checkpoints.append({
			"round_idx": r_idx,
			"frame_num": f_num,
			"snapshot": snap_bytes,
		})

	var h_buf: StreamPeerBuffer = StreamPeerBuffer.new()
	h_buf.big_endian = false
	h_buf.data_array = bytes.slice(hash_off, hash_off + hash_count * HASH_ENTRY_SIZE)
	for _h: int in range(hash_count):
		var hf: int = h_buf.get_u32()
		var hh: int = h_buf.get_u32()
		rep._sparse_hashes.append({"frame": hf, "hash": hh})

	return {"ok": true, "replay": rep}
