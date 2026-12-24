class_name TouchControls
extends Control

## Multi-touch combat input overlay with strict InputEventScreenTouch/Drag pointer isolation.
## 8-sector D-pad: 50° down-diagonals, 35° up-diagonals.
## L / K / H / G + contextual FINISHER (>= 44px scale floor).
## Automatically pulls controls +36px inward on 20:9 displays (width > 1360).
## Persists normalized offsets & scale in SettingsManager.touch_layout.

const MIN_BTN_DIAMETER_PX: float = 44.0
const WIDE_THRESHOLD_PX: float = 1360.0
const WIDE_INWARD_PULL_PX: float = 36.0

var input_enabled: bool = true
var finisher_ready: bool = false
var current_mask: int = 0

var _dpad_finger_id: int = -1
var _dpad_dir_mask: int = 0
var _btn_fingers: Dictionary = {} # finger_id -> String ("L", "K", "H", "G", "FINISHER")
var _keyboard_mask: int = 0

# Normalized layout centers in [0..1] relative to control size
var _dpad_norm: Vector2 = Vector2(0.135, 0.77)
var _cluster_norm: Vector2 = Vector2(0.865, 0.76)
var _finisher_norm: Vector2 = Vector2(0.755, 0.62)
var _control_scale: float = 1.0

var _dpad_base_radius: float = 78.0
var _btn_base_radius: float = 31.0
var _finisher_base_radius: float = 34.0
var _knob_offset: Vector2 = Vector2.ZERO
var _atlas_tex: Texture2D = null
var _atlas_rects: Dictionary = {}


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_load_touch_atlas()
	load_layout_from_settings()
	resized.connect(queue_redraw)


func _load_touch_atlas() -> void:
	const ATLAS_PNG: String = "res://assets/ui/touch_atlas.png"
	const ATLAS_JSON: String = "res://assets/ui/touch_atlas.json"
	if ResourceLoader.exists(ATLAS_PNG) and FileAccess.file_exists(ATLAS_JSON):
		_atlas_tex = load(ATLAS_PNG) as Texture2D
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ATLAS_JSON))
		if parsed is Dictionary:
			_atlas_rects.clear()
			for k: Variant in (parsed as Dictionary).keys():
				var arr: Array = (parsed as Dictionary)[k] as Array
				if arr.size() == 4:
					_atlas_rects[str(k)] = Rect2(float(arr[0]), float(arr[1]), float(arr[2]), float(arr[3]))


func load_layout_from_settings() -> void:
	var sm: Node = get_node_or_null("/root/SettingsManager")
	if sm == null:
		return
	var cfg: Dictionary = sm.get("touch_layout") as Dictionary if sm.get("touch_layout") is Dictionary else {}
	if cfg.has("dpad_x") and cfg.has("dpad_y"):
		_dpad_norm = Vector2(clampf(float(cfg["dpad_x"]), 0.08, 0.42), clampf(float(cfg["dpad_y"]), 0.35, 0.90))
	if cfg.has("cluster_x") and cfg.has("cluster_y"):
		_cluster_norm = Vector2(clampf(float(cfg["cluster_x"]), 0.58, 0.92), clampf(float(cfg["cluster_y"]), 0.35, 0.90))
	if cfg.has("finisher_x") and cfg.has("finisher_y"):
		_finisher_norm = Vector2(clampf(float(cfg["finisher_x"]), 0.50, 0.90), clampf(float(cfg["finisher_y"]), 0.25, 0.88))
	if cfg.has("scale"):
		set_control_scale(float(cfg["scale"]))
	queue_redraw()


func set_control_scale(s: float) -> void:
	var min_scale: float = MIN_BTN_DIAMETER_PX / (_btn_base_radius * 2.0)
	_control_scale = clampf(s, min_scale, 1.45)
	queue_redraw()


func get_control_scale() -> float:
	return _control_scale


func get_button_diameter_px() -> float:
	return _btn_base_radius * 2.0 * _control_scale


func get_dpad_center() -> Vector2:
	var pull: float = WIDE_INWARD_PULL_PX if size.x > WIDE_THRESHOLD_PX else 0.0
	return Vector2(_dpad_norm.x * size.x + pull, _dpad_norm.y * size.y)


func get_cluster_center() -> Vector2:
	var pull: float = WIDE_INWARD_PULL_PX if size.x > WIDE_THRESHOLD_PX else 0.0
	return Vector2(_cluster_norm.x * size.x - pull, _cluster_norm.y * size.y)


func get_finisher_center() -> Vector2:
	var pull: float = WIDE_INWARD_PULL_PX if size.x > WIDE_THRESHOLD_PX else 0.0
	return Vector2(_finisher_norm.x * size.x - pull, _finisher_norm.y * size.y)


func get_button_positions() -> Dictionary:
	var c: Vector2 = get_cluster_center()
	var step: float = 52.0 * _control_scale
	return {
		"L": c + Vector2(-step, 0.0),
		"H": c + Vector2(0.0, -step),
		"K": c + Vector2(0.0, step),
		"G": c + Vector2(step, 0.0),
		"FINISHER": get_finisher_center(),
	}


static func classify_dpad_sector(delta: Vector2, deadzone: float = 14.0) -> int:
	## 8-sector D-pad with 50° down-diagonals and 35° up-diagonals.
	## Returns CombatState direction bitmask (BIT_UP/DOWN/LEFT/RIGHT).
	if delta.length() < deadzone:
		return 0
	var deg: float = rad_to_deg(atan2(delta.y, delta.x)) # [-180, 180], +Y is down
	# Down half: DR [20, 70] (50°), DOWN (70, 110) (40°), DL [110, 160] (50°)
	if deg >= 20.0 and deg <= 70.0:
		return CombatState.BIT_DOWN | CombatState.BIT_RIGHT
	elif deg > 70.0 and deg < 110.0:
		return CombatState.BIT_DOWN
	elif deg >= 110.0 and deg <= 160.0:
		return CombatState.BIT_DOWN | CombatState.BIT_LEFT
	# Up half: UR [-62.5, -27.5] (35°), UP (-117.5, -62.5) (55°), UL [-152.5, -117.5] (35°)
	elif deg >= -62.5 and deg <= -27.5:
		return CombatState.BIT_UP | CombatState.BIT_RIGHT
	elif deg > -117.5 and deg < -62.5:
		return CombatState.BIT_UP
	elif deg >= -152.5 and deg <= -117.5:
		return CombatState.BIT_UP | CombatState.BIT_LEFT
	# Horizontal cardinals: RIGHT (-27.5, 20) (47.5°), LEFT rest (47.5°)
	elif deg > -27.5 and deg < 20.0:
		return CombatState.BIT_RIGHT
	else:
		return CombatState.BIT_LEFT


func _input(event: InputEvent) -> void:
	if not input_enabled or not visible:
		return
	if event is InputEventScreenTouch:
		var st: InputEventScreenTouch = event as InputEventScreenTouch
		var local_pos: Vector2 = st.position - global_position
		if st.pressed:
			_handle_touch_down(st.index, local_pos)
		else:
			_handle_touch_up(st.index)
		_recompute_mask()
	elif event is InputEventScreenDrag:
		var sd: InputEventScreenDrag = event as InputEventScreenDrag
		var local_drag: Vector2 = sd.position - global_position
		_handle_touch_drag(sd.index, local_drag)
		_recompute_mask()


func _handle_touch_down(fid: int, pos: Vector2) -> void:
	var btns: Dictionary = get_button_positions()
	var br: float = _btn_base_radius * _control_scale * 1.25
	var fr: float = _finisher_base_radius * _control_scale * 1.25
	if finisher_ready and pos.distance_to(btns["FINISHER"] as Vector2) <= fr:
		_btn_fingers[fid] = "FINISHER"
		queue_redraw()
		return
	for bname: String in ["L", "K", "H", "G"]:
		if pos.distance_to(btns[bname] as Vector2) <= br:
			_btn_fingers[fid] = bname
			queue_redraw()
			return
	var d_center: Vector2 = get_dpad_center()
	var dr: float = _dpad_base_radius * _control_scale * 1.45
	if _dpad_finger_id == -1 and (pos.distance_to(d_center) <= dr or pos.x < size.x * 0.45):
		_dpad_finger_id = fid
		_update_dpad_vector(pos - d_center)
		queue_redraw()


func _handle_touch_drag(fid: int, pos: Vector2) -> void:
	if fid == _dpad_finger_id:
		_update_dpad_vector(pos - get_dpad_center())
		queue_redraw()


func _handle_touch_up(fid: int) -> void:
	if fid == _dpad_finger_id:
		_dpad_finger_id = -1
		_dpad_dir_mask = 0
		_knob_offset = Vector2.ZERO
	elif _btn_fingers.has(fid):
		_btn_fingers.erase(fid)
	queue_redraw()


func _update_dpad_vector(delta: Vector2) -> void:
	var max_r: float = _dpad_base_radius * _control_scale * 0.65
	_knob_offset = delta.limit_length(max_r)
	_dpad_dir_mask = classify_dpad_sector(delta, 14.0 * _control_scale)


func _poll_keyboard_mask() -> int:
	var km: int = 0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		km |= CombatState.BIT_UP
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		km |= CombatState.BIT_DOWN
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		km |= CombatState.BIT_LEFT
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		km |= CombatState.BIT_RIGHT
	if Input.is_key_pressed(KEY_J) or Input.is_key_pressed(KEY_Z):
		km |= CombatState.BIT_L
	if Input.is_key_pressed(KEY_K) or Input.is_key_pressed(KEY_X):
		km |= CombatState.BIT_K
	if Input.is_key_pressed(KEY_U) or Input.is_key_pressed(KEY_C):
		km |= CombatState.BIT_H
	if Input.is_key_pressed(KEY_I) or Input.is_key_pressed(KEY_V):
		km |= CombatState.BIT_G
	if Input.is_key_pressed(KEY_SPACE):
		km |= CombatState.BIT_FINISHER
	return km


func _recompute_mask() -> void:
	var touch_m: int = _dpad_dir_mask
	for k: Variant in _btn_fingers.keys():
		var bname: String = str(_btn_fingers[k])
		match bname:
			"L": touch_m |= CombatState.BIT_L
			"K": touch_m |= CombatState.BIT_K
			"H": touch_m |= CombatState.BIT_H
			"G": touch_m |= CombatState.BIT_G
			"FINISHER": touch_m |= CombatState.BIT_FINISHER
	_keyboard_mask = _poll_keyboard_mask()
	current_mask = (touch_m | _keyboard_mask) & CombatState.MASK_ALL_BITS


func sample_input_mask() -> int:
	_recompute_mask()
	return current_mask


func get_active_button_count() -> int:
	return _btn_fingers.size()


func _draw() -> void:
	# Single-atlas metallic arcade touch pad (1 batched GPU draw call when touch_atlas.png is loaded!).
	var dc: Vector2 = get_dpad_center()
	var dr: float = _dpad_base_radius * _control_scale
	var dpad_active: bool = (_dpad_finger_id != -1)
	var btns: Dictionary = get_button_positions()
	var active_set: Array[String] = []
	for k: Variant in _btn_fingers.keys():
		active_set.append(str(_btn_fingers[k]))

	if _atlas_tex != null and _atlas_rects.size() >= 7:
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		# D-pad base + puck (same texture -> batched!)
		var d_sz: float = dr * 2.15
		draw_texture_rect_region(
			_atlas_tex, Rect2(dc - Vector2(d_sz * 0.5, d_sz * 0.5), Vector2(d_sz, d_sz)),
			_atlas_rects["dpad_base"] as Rect2, Color(1.0, 0.96, 0.88, 0.95 if dpad_active else 0.80)
		)
		var puck_pos_a: Vector2 = dc + _knob_offset + (Vector2(0.0, 2.0) if dpad_active else Vector2.ZERO)
		var p_sz: float = 54.0 * _control_scale
		draw_texture_rect_region(
			_atlas_tex, Rect2(puck_pos_a - Vector2(p_sz * 0.5, p_sz * 0.5), Vector2(p_sz, p_sz)),
			_atlas_rects["dpad_puck"] as Rect2, Color(1.0, 0.98, 0.90, 1.0) if dpad_active else Color(0.90, 0.90, 0.92, 0.88)
		)
		var b_sz: float = _btn_base_radius * 2.18 * _control_scale
		for bname: String in ["L", "K", "H", "G"]:
			var pressed_a: bool = bname in active_set
			var bp_a: Vector2 = (btns[bname] as Vector2) + (Vector2(0.0, 2.5) if pressed_a else Vector2.ZERO)
			var mod_a: Color = Color(1.22, 1.16, 1.02, 1.0) if pressed_a else Color(0.94, 0.94, 0.96, 0.86)
			draw_texture_rect_region(
				_atlas_tex, Rect2(bp_a - Vector2(b_sz * 0.5, b_sz * 0.5), Vector2(b_sz, b_sz)),
				_atlas_rects["btn_" + bname] as Rect2, mod_a
			)
		var fin_pressed_a: bool = "FINISHER" in active_set
		var f_sz: float = _finisher_base_radius * 2.22 * _control_scale
		var fp_a: Vector2 = (btns["FINISHER"] as Vector2) + (Vector2(0.0, 2.5) if fin_pressed_a else Vector2.ZERO)
		var f_mod: Color = Color(1.25, 1.15, 0.92, 1.0) if (finisher_ready and fin_pressed_a) else (Color(1.0, 0.96, 0.84, 0.98) if finisher_ready else Color(0.60, 0.60, 0.64, 0.36))
		draw_texture_rect_region(
			_atlas_tex, Rect2(fp_a - Vector2(f_sz * 0.5, f_sz * 0.5), Vector2(f_sz, f_sz)),
			_atlas_rects["btn_FIN"] as Rect2, f_mod
		)
		return

	# Fallback vector rings (only used if touch_atlas.png is missing).
	# Draw ALL untextured geometry first, then ALL text labels last to keep GPU draw calls minimal!
	var oct_pts: PackedVector2Array = PackedVector2Array()
	for oi: int in range(8):
		var a: float = deg_to_rad(float(oi) * 45.0 - 22.5)
		oct_pts.append(dc + Vector2.from_angle(a) * (dr * 0.94))
	draw_colored_polygon(oct_pts, Color(0.06, 0.07, 0.09, 0.56))
	oct_pts.append(oct_pts[0])
	draw_polyline(oct_pts, Color(0.84, 0.62, 0.28, 0.88 if dpad_active else 0.60), 2.5, false)
	draw_arc(dc, dr * 1.04, 0.0, TAU, 32, Color(0.20, 0.22, 0.26, 0.72), 3.0)
	draw_circle(dc, dr * 0.50, Color(0.11, 0.12, 0.15, 0.62))
	draw_arc(dc, dr * 0.50, 0.0, TAU, 24, Color(0.70, 0.54, 0.30, 0.45), 1.5)

	# Octagonal notches + 50° down-diagonals / 35° up-diagonals sector ticks
	for ang_deg: float in [20.0, 70.0, 110.0, 160.0, -27.5, -62.5, -117.5, -152.5]:
		var dir: Vector2 = Vector2.from_angle(deg_to_rad(ang_deg))
		draw_line(dc + dir * (dr * 0.60), dc + dir * (dr * 0.92), Color(0.86, 0.68, 0.38, 0.42), 1.5)

	# Cardinal chevron notches (L/R/U/D)
	for card_deg: float in [0.0, 90.0, 180.0, -90.0]:
		var cdir: Vector2 = Vector2.from_angle(deg_to_rad(card_deg))
		var perp: Vector2 = Vector2(-cdir.y, cdir.x)
		var tip: Vector2 = dc + cdir * (dr * 0.86)
		var base: Vector2 = dc + cdir * (dr * 0.68)
		var tri_col: Color = Color(0.95, 0.76, 0.38, 0.75)
		if (card_deg == 0.0 and (_dpad_dir_mask & CombatState.BIT_RIGHT) != 0) or (card_deg == 90.0 and (_dpad_dir_mask & CombatState.BIT_DOWN) != 0) or (card_deg == 180.0 and (_dpad_dir_mask & CombatState.BIT_LEFT) != 0) or (card_deg == -90.0 and (_dpad_dir_mask & CombatState.BIT_UP) != 0):
			tri_col = Color(1.0, 0.92, 0.56, 0.98)
		draw_colored_polygon(PackedVector2Array([tip, base + perp * (dr * 0.11), base - perp * (dr * 0.11)]), tri_col)

	# Thumb puck with industrial rim highlight
	var puck_pos: Vector2 = dc + _knob_offset + (Vector2(0.0, 2.0) if dpad_active else Vector2.ZERO)
	var puck_r: float = 24.0 * _control_scale
	draw_circle(puck_pos, puck_r, Color(0.16, 0.17, 0.21, 0.90 if dpad_active else 0.76))
	draw_arc(puck_pos, puck_r, 0.0, TAU, 24, Color(0.96, 0.76, 0.38, 0.95 if dpad_active else 0.68), 2.5)
	draw_circle(puck_pos, puck_r * 0.42, Color(0.90, 0.68, 0.32, 0.88 if dpad_active else 0.46))

	var palette: Dictionary = {
		"L": Color(0.24, 0.62, 0.88, 0.92),
		"K": Color(0.92, 0.66, 0.20, 0.92),
		"H": Color(0.88, 0.26, 0.22, 0.92),
		"G": Color(0.42, 0.78, 0.38, 0.92),
	}
	var br: float = _btn_base_radius * _control_scale
	var label_draws: Array[Dictionary] = []

	for bname: String in ["L", "K", "H", "G"]:
		var pressed: bool = bname in active_set
		var bp: Vector2 = (btns[bname] as Vector2) + (Vector2(0.0, 2.0) if pressed else Vector2.ZERO)
		var ring_col: Color = palette[bname] as Color
		var base_bg: Color = Color(ring_col.r * 0.32, ring_col.g * 0.32, ring_col.b * 0.32, 0.88 if pressed else 0.64)
		# Outer steel socket bezel
		draw_circle(bp, br * 1.10, Color(0.05, 0.06, 0.08, 0.62))
		# Inner arcade cap
		draw_circle(bp, br * 0.94, ring_col if pressed else base_bg)
		draw_arc(bp, br * 0.96, 0.0, TAU, 24, ring_col if not pressed else Color(1.0, 0.96, 0.84, 1.0), 3.0 if pressed else 2.2)
		# Top bevel sheen arc
		draw_arc(bp, br * 0.76, deg_to_rad(-155.0), deg_to_rad(-25.0), 12, Color(1.0, 1.0, 1.0, 0.34 if not pressed else 0.56), 1.5)
		label_draws.append({
			"pos": bp, "text": bname, "fs": maxi(14, int(19.0 * _control_scale)),
			"col": Color(0.08, 0.07, 0.06, 1.0) if pressed else Color(0.98, 0.96, 0.92, 0.96),
		})

	# Contextual FINISHER arcade ring
	var fin_pressed: bool = "FINISHER" in active_set
	var fp: Vector2 = (btns["FINISHER"] as Vector2) + (Vector2(0.0, 2.0) if fin_pressed else Vector2.ZERO)
	var fr: float = _finisher_base_radius * _control_scale
	draw_circle(fp, fr * 1.12, Color(0.05, 0.06, 0.08, 0.62 if finisher_ready else 0.30))
	draw_circle(fp, fr * 0.96, Color(0.96, 0.72, 0.18, 0.92 if finisher_ready else 0.18))
	draw_arc(fp, fr * 0.98, 0.0, TAU, 24, Color(1.0, 0.94, 0.68, 1.0 if finisher_ready else 0.34), 3.0 if finisher_ready else 1.5)
	label_draws.append({
		"pos": fp, "text": "FIN", "fs": maxi(12, int(14.0 * _control_scale)),
		"col": Color(0.08, 0.06, 0.04, 0.98 if finisher_ready else 0.45),
	})

	# Single batched font pass LAST!
	var font: Font = get_theme_font("font")
	if font != null:
		for ld: Dictionary in label_draws:
			var t: String = str(ld["text"])
			var fs: int = int(ld["fs"])
			var sz: Vector2 = font.get_string_size(t, HORIZONTAL_ALIGNMENT_CENTER, -1, fs)
			draw_string(font, (ld["pos"] as Vector2) + Vector2(-sz.x * 0.5, fs * 0.35), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, ld["col"] as Color)
