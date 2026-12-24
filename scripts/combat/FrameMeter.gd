class_name FrameMeter
extends Control

## 1-draw-call 45-frame Practice Lab FrameMeter with numeric readout (START / ACT / REC / ADV).

const SLOTS: int = 45

var _p1_tags: PackedInt32Array = PackedInt32Array()
var _p2_tags: PackedInt32Array = PackedInt32Array()
var _write_idx: int = 0
var _active_count: int = 0
var _stats_text: String = "START 0 | ACT 0 | REC 0 | ADV +0"


func _init() -> void:
	custom_minimum_size = Vector2(460.0, 40.0)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_p1_tags.resize(SLOTS)
	_p2_tags.resize(SLOTS)
	_p1_tags.fill(CombatState.FM_NONE)
	_p2_tags.fill(CombatState.FM_NONE)


func clear_meter() -> void:
	_p1_tags.fill(CombatState.FM_NONE)
	_p2_tags.fill(CombatState.FM_NONE)
	_write_idx = 0
	_active_count = 0
	queue_redraw()


func push_sim_frame(sim: CombatSim) -> void:
	var t1: int = sim.get_frame_meter_tag(0)
	var t2: int = sim.get_frame_meter_tag(1)
	if t1 != CombatState.FM_NONE or t2 != CombatState.FM_NONE:
		_p1_tags[_write_idx] = t1
		_p2_tags[_write_idx] = t2
		_write_idx = (_write_idx + 1) % SLOTS
		if _active_count < SLOTS:
			_active_count += 1
		var f1: CombatState.FighterState = sim.p1
		_stats_text = "START %df | ACT %df | REC %df | ADV %+df" % [
			f1.last_move_startup, f1.last_move_active, f1.last_move_recovery, f1.last_frame_adv
		]
		queue_redraw()


func _tag_color(tag: int) -> Color:
	match tag:
		CombatState.FM_STARTUP: return Color(0.24, 0.78, 0.44, 0.96)
		CombatState.FM_ACTIVE: return Color(0.92, 0.24, 0.22, 0.96)
		CombatState.FM_RECOVERY: return Color(0.26, 0.56, 0.92, 0.96)
		CombatState.FM_HITSTUN: return Color(0.96, 0.80, 0.22, 0.96)
		CombatState.FM_BLOCKSTUN: return Color(0.28, 0.86, 0.94, 0.96)
		CombatState.FM_INVULN: return Color(0.76, 0.36, 0.94, 0.96)
		CombatState.FM_HITSTOP: return Color(0.96, 0.96, 0.96, 0.92)
		_: return Color(0.16, 0.17, 0.20, 0.85)


func _draw() -> void:
	var w: float = maxf(200.0, size.x)
	draw_rect(Rect2(0.0, 0.0, w, size.y), Color(0.05, 0.06, 0.08, 0.88), true)
	draw_rect(Rect2(0.0, 0.0, w, size.y), Color(0.77, 0.52, 0.17, 0.80), false, 1.0)
	var cell_w: float = (w - 12.0) / float(SLOTS)
	var start_idx: int = (_write_idx - _active_count + SLOTS) % SLOTS
	for i: int in range(SLOTS):
		var t1: int = CombatState.FM_NONE
		var t2: int = CombatState.FM_NONE
		if i < _active_count:
			var ri: int = (start_idx + i) % SLOTS
			t1 = _p1_tags[ri]
			t2 = _p2_tags[ri]
		var rx: float = 6.0 + float(i) * cell_w
		draw_rect(Rect2(rx, 15.0, maxf(2.0, cell_w - 1.5), 10.0), _tag_color(t1), true)
		draw_rect(Rect2(rx, 27.0, maxf(2.0, cell_w - 1.5), 10.0), _tag_color(t2), true)
	var font: Font = get_theme_font("font")
	if font != null:
		draw_string(font, Vector2(8.0, 12.0), _stats_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(0.94, 0.90, 0.82, 1.0))
