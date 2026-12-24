extends CanvasLayer

## Release-safe top-right telemetry overlay (layer 120, PROCESS_MODE_ALWAYS).
## Updates at 4 Hz with a 60-sample PackedFloat32Array ring buffer and 1-draw-call sparkline.
## Uses ONLY release-safe Performance monitors (never static memory or orphan node monitors).

const MODE_OFF: String = "OFF"
const MODE_COMPACT: String = "COMPACT"
const MODE_FULL: String = "FULL"
const SAMPLE_COUNT: int = 60
const UPDATE_INTERVAL_SEC: float = 0.25

var _mode: String = MODE_OFF
var _pad_top: float = GameProportions.SAFE_TOP_MIN_PX
var _pad_right: float = 16.0
var _samples_ms: PackedFloat32Array = PackedFloat32Array()
var _write_idx: int = 0
var _filled: int = 0
var _accum_sec: float = 0.0
var _jank_20_count: int = 0
var _jank_33_count: int = 0

var _panel: PanelContainer = null
var _label: Label = null
var _graph: _SparklineControl = null


class _SparklineControl extends Control:
	var points_ms: PackedFloat32Array = PackedFloat32Array()
	var write_idx: int = 0
	var sample_count: int = 0

	func _init() -> void:
		custom_minimum_size = Vector2(248.0, 28.0)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var w: float = size.x
		var h: float = size.y
		if w <= 2.0 or h <= 2.0 or sample_count < 2:
			return
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.06, 0.07, 0.09, 0.8), true)
		var y16: float = h - clampf(16.67 / 40.0, 0.0, 1.0) * h
		var y33: float = h - clampf(33.33 / 40.0, 0.0, 1.0) * h
		draw_line(Vector2(0.0, y16), Vector2(w, y16), Color(0.25, 0.78, 0.45, 0.45), 1.0)
		draw_line(Vector2(0.0, y33), Vector2(w, y33), Color(0.88, 0.34, 0.24, 0.55), 1.0)
		var poly: PackedVector2Array = PackedVector2Array()
		poly.resize(sample_count)
		var total: int = points_ms.size()
		var start_idx: int = (write_idx - sample_count + total) % total
		for i: int in range(sample_count):
			var ms: float = points_ms[(start_idx + i) % total]
			var px: float = (float(i) / float(maxi(1, sample_count - 1))) * w
			var py: float = h - clampf(ms / 40.0, 0.0, 1.0) * h
			poly[i] = Vector2(px, py)
		draw_polyline(poly, Color(0.92, 0.72, 0.42, 0.95), 1.5, false)


func _ready() -> void:
	layer = 120
	process_mode = Node.PROCESS_MODE_ALWAYS
	_samples_ms.resize(SAMPLE_COUNT)
	_samples_ms.fill(16.67)
	_build_ui()
	set_mode(SettingsManager.perf_overlay_mode)


func _build_ui() -> void:
	var root_ctrl: Control = Control.new()
	root_ctrl.name = "PerfOverlayRoot"
	root_ctrl.set_anchors_preset(Control.PRESET_FULL_RECT)
	root_ctrl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root_ctrl)

	_panel = PanelContainer.new()
	_panel.name = "PerfPanel"
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.06, 0.08, 0.78)
	sb.border_color = Color(0.77, 0.52, 0.17, 0.75)
	sb.set_border_width_all(1)
	sb.set_content_margin_all(6)
	_panel.add_theme_stylebox_override("panel", sb)
	root_ctrl.add_child(_panel)

	var vbox: VBoxContainer = VBoxContainer.new()
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_theme_constant_override("separation", 4)
	_panel.add_child(vbox)

	_label = Label.new()
	_label.name = "PerfLabel"
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_size_override("font_size", 11)
	_label.add_theme_color_override("font_color", Color(0.94, 0.91, 0.84, 1.0))
	vbox.add_child(_label)

	_graph = _SparklineControl.new()
	_graph.name = "Sparkline"
	vbox.add_child(_graph)

	_reposition_panel()


func _reposition_panel() -> void:
	if _panel == null:
		return
	# Dock centered cleanly below the top-center timer so it never covers P1/P2 HP/name or REPLAYS/EXIT.
	var vp_w: float = get_viewport().get_visible_rect().size.x if get_viewport() != null else float(GameProportions.VIEWPORT_W)
	var extra_drop: float = 56.0 if vp_w < 1100.0 else 0.0
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 0.0
	_panel.anchor_bottom = 0.0
	_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_panel.offset_top = maxf(GameProportions.SAFE_TOP_MIN_PX, _pad_top) + 74.0 + extra_drop
	_panel.offset_left = -134.0
	_panel.offset_right = 134.0


func apply_safe_area(pad_top: float, pad_right: float = 16.0) -> void:
	_pad_top = maxf(GameProportions.SAFE_TOP_MIN_PX, pad_top)
	_pad_right = maxf(8.0, pad_right)
	_reposition_panel()


func set_mode(mode: String) -> void:
	var upper: String = mode.to_upper()
	if upper not in [MODE_OFF, MODE_COMPACT, MODE_FULL]:
		upper = MODE_OFF
	_mode = upper
	if _panel != null:
		_panel.visible = (_mode != MODE_OFF)
	if _graph != null:
		_graph.visible = (_mode == MODE_FULL)
	_refresh_text()


func get_mode() -> String:
	return _mode


func get_sample_count() -> int:
	return _filled


func get_label_text() -> String:
	return _label.text if _label != null else ""


func get_panel_rect() -> Rect2:
	if _panel == null:
		return Rect2()
	return _panel.get_global_rect()


func _process(delta: float) -> void:
	var frame_ms: float = delta * 1000.0
	_samples_ms[_write_idx] = frame_ms
	_write_idx = (_write_idx + 1) % SAMPLE_COUNT
	if _filled < SAMPLE_COUNT:
		_filled += 1
	if frame_ms > 33.33:
		_jank_33_count += 1
	elif frame_ms > 20.0:
		_jank_20_count += 1

	if _mode == MODE_OFF:
		return
	_accum_sec += delta
	if _accum_sec >= UPDATE_INTERVAL_SEC:
		_accum_sec = 0.0
		_refresh_text()


func _refresh_text() -> void:
	if _label == null:
		return
	var fps: float = Performance.get_monitor(Performance.TIME_FPS)
	var avg_ms: float = 0.0
	var peak_ms: float = 0.0
	var count: int = maxi(1, _filled)
	var sorted_arr: Array[float] = []
	sorted_arr.resize(_filled)
	for i: int in range(_filled):
		var v: float = _samples_ms[i]
		avg_ms += v
		if v > peak_ms:
			peak_ms = v
		sorted_arr[i] = v
	avg_ms /= float(count)
	sorted_arr.sort()
	var low_1_idx: int = clampi(int(floor(float(sorted_arr.size()) * 0.99)), 0, maxi(0, sorted_arr.size() - 1))
	var worst_ms: float = sorted_arr[low_1_idx] if not sorted_arr.is_empty() else 16.67
	var low_1_fps: float = 1000.0 / maxf(1.0, worst_ms)

	if _mode == MODE_COMPACT:
		_label.text = "%.0f FPS | %.1f ms | %s" % [fps, avg_ms, AdaptivePerfManager.current_tier]
	else:
		var draw_calls: int = int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
		var obj_count: int = int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME))
		var vram_mb: float = Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0
		var mem_info: Dictionary = OS.get_memory_info()
		var ram_bytes: float = float(mem_info.get("available", -1.0))
		var line3: String = "DC %d | OBJ %d | VRAM %.1fMB" % [draw_calls, obj_count, vram_mb]
		if ram_bytes >= 1048576.0:
			var free_ram_mb: float = ram_bytes / 1048576.0
			if free_ram_mb >= 1.0:
				line3 += "\nRAM %.0f MB FREE" % free_ram_mb
		_label.text = "FPS %.0f | 1%% %.0f | %.1f/%.1fms | %s\nJANK >20:%d >33:%d\n%s" % [
			fps, low_1_fps, avg_ms, peak_ms, AdaptivePerfManager.current_tier,
			_jank_20_count, _jank_33_count, line3
		]
	if _graph != null and _mode == MODE_FULL:
		_graph.points_ms = _samples_ms
		_graph.write_idx = _write_idx
		_graph.sample_count = _filled
		_graph.queue_redraw()
