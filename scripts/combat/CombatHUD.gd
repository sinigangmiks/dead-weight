class_name CombatHUD
extends CanvasLayer

## Combat HUD (16:9 and 20:9 safe, pad_t >= 44px).
## Displays HP/Guard bars, colorblind P1 Triangle / P2 Diamond badges,
## round timer, round win pips, bottom-center Hype apron, and combo counters.

const STENCIL_FONT: FontFile = preload("res://assets/fonts/DW_IronStencil.ttf")
const IMPACT_FONT: FontFile = preload("res://assets/fonts/DW_ImpactPixel.ttf")

@onready var safe_area: SafeAreaMargin = $SafeArea
@onready var p1_header: HBoxContainer = $SafeArea/HudRoot/TopRow/P1Block/P1Header
@onready var p2_header: HBoxContainer = $SafeArea/HudRoot/TopRow/P2Block/P2Header
@onready var p1_name_label: Label = $SafeArea/HudRoot/TopRow/P1Block/P1Header/P1Name
@onready var p2_name_label: Label = $SafeArea/HudRoot/TopRow/P2Block/P2Header/P2Name
@onready var p1_hp_bar: ProgressBar = $SafeArea/HudRoot/TopRow/P1Block/P1HpBar
@onready var p2_hp_bar: ProgressBar = $SafeArea/HudRoot/TopRow/P2Block/P2HpBar
@onready var p1_guard_bar: ProgressBar = $SafeArea/HudRoot/TopRow/P1Block/P1GuardBar
@onready var p2_guard_bar: ProgressBar = $SafeArea/HudRoot/TopRow/P2Block/P2GuardBar
@onready var timer_label: Label = $SafeArea/HudRoot/TopRow/TimerPanel/TimerLabel
@onready var p1_combo_label: Label = $SafeArea/HudRoot/ComboRow/P1ComboLabel
@onready var p2_combo_label: Label = $SafeArea/HudRoot/ComboRow/P2ComboLabel
@onready var mode_label: Label = $SafeArea/HudRoot/HypeApron/ApronVBox/ModeStatusLabel
@onready var p1_hype_bar: ProgressBar = $SafeArea/HudRoot/HypeApron/ApronVBox/HypeBarsRow/P1HypeBar
@onready var p2_hype_bar: ProgressBar = $SafeArea/HudRoot/HypeApron/ApronVBox/HypeBarsRow/P2HypeBar
@onready var p1_rounds_label: Label = $SafeArea/HudRoot/TopRow/P1Block/P1Header/P1Rounds
@onready var p2_rounds_label: Label = $SafeArea/HudRoot/TopRow/P2Block/P2Header/P2Rounds

var p1_marker: _MarkerBadge = null
var p2_marker: _MarkerBadge = null


class _MarkerBadge extends Control:
	@export var is_p2: bool = false

	func _init() -> void:
		custom_minimum_size = Vector2(20.0, 20.0)
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c: Vector2 = size * 0.5
		if not is_p2:
			# P1 Crimson Triangle
			draw_colored_polygon(PackedVector2Array([
				Vector2(c.x, c.y + 8.0),
				Vector2(c.x - 8.0, c.y - 6.0),
				Vector2(c.x + 8.0, c.y - 6.0),
			]), Color(0.90, 0.28, 0.22, 1.0))
		else:
			# P2 Cyan Diamond
			draw_colored_polygon(PackedVector2Array([
				Vector2(c.x, c.y - 8.0),
				Vector2(c.x + 8.0, c.y),
				Vector2(c.x, c.y + 8.0),
				Vector2(c.x - 8.0, c.y),
			]), Color(0.22, 0.82, 0.92, 1.0))


func _ready() -> void:
	layer = 10
	p1_marker = _MarkerBadge.new()
	p1_marker.is_p2 = false
	p1_header.add_child(p1_marker)
	p1_header.move_child(p1_marker, 0)
	p2_marker = _MarkerBadge.new()
	p2_marker.is_p2 = true
	p2_header.add_child(p2_marker)
	timer_label.add_theme_font_override("font", STENCIL_FONT)
	p1_combo_label.add_theme_font_override("font", IMPACT_FONT)
	p2_combo_label.add_theme_font_override("font", IMPACT_FONT)
	_apply_bar_style(p1_hp_bar, Color(0.86, 0.28, 0.22, 1.0), Color(0.14, 0.14, 0.16, 0.92))
	_apply_bar_style(p2_hp_bar, Color(0.20, 0.78, 0.88, 1.0), Color(0.14, 0.14, 0.16, 0.92))
	_apply_bar_style(p1_guard_bar, Color(0.92, 0.72, 0.26, 1.0), Color(0.10, 0.10, 0.12, 0.88))
	_apply_bar_style(p2_guard_bar, Color(0.92, 0.72, 0.26, 1.0), Color(0.10, 0.10, 0.12, 0.88))
	_apply_bar_style(p1_hype_bar, Color(0.95, 0.68, 0.20, 1.0), Color(0.12, 0.12, 0.14, 0.90))
	_apply_bar_style(p2_hype_bar, Color(0.32, 0.82, 0.95, 1.0), Color(0.12, 0.12, 0.14, 0.90))
	p1_combo_label.text = ""
	p2_combo_label.text = ""


func _apply_bar_style(bar: ProgressBar, fill_col: Color, bg_col: Color) -> void:
	# StyleBoxFlat explicitly allowed on solid meter fills per docs/ART_BIBLE.md
	var bg: StyleBoxFlat = StyleBoxFlat.new()
	bg.bg_color = bg_col
	var fg: StyleBoxFlat = StyleBoxFlat.new()
	fg.bg_color = fill_col
	bar.add_theme_stylebox_override("background", bg)
	bar.add_theme_stylebox_override("fill", fg)


func set_fighter_names(p1_name: String, p2_name: String) -> void:
	p1_name_label.text = p1_name.to_upper()
	p2_name_label.text = p2_name.to_upper()


func set_mode_banner(text: String) -> void:
	mode_label.text = text


func sync_from_sim(sim: CombatSim) -> void:
	if sim == null:
		return
	p1_hp_bar.max_value = float(maxi(1, sim.p1.max_hp))
	p1_hp_bar.value = float(sim.p1.hp)
	p2_hp_bar.max_value = float(maxi(1, sim.p2.max_hp))
	p2_hp_bar.value = float(sim.p2.hp)

	p1_guard_bar.max_value = float(maxi(1, sim.p1.max_guard))
	p1_guard_bar.value = float(sim.p1.guard)
	p2_guard_bar.max_value = float(maxi(1, sim.p2.max_guard))
	p2_guard_bar.value = float(sim.p2.guard)

	# Magenta guard tint on guard break
	var g1_fill: StyleBoxFlat = p1_guard_bar.get_theme_stylebox("fill") as StyleBoxFlat
	if g1_fill != null:
		g1_fill.bg_color = Color(0.96, 0.24, 0.80, 1.0) if sim.p1.guard_crush_flag != 0 else Color(0.92, 0.72, 0.26, 1.0)
	var g2_fill: StyleBoxFlat = p2_guard_bar.get_theme_stylebox("fill") as StyleBoxFlat
	if g2_fill != null:
		g2_fill.bg_color = Color(0.96, 0.24, 0.80, 1.0) if sim.p2.guard_crush_flag != 0 else Color(0.92, 0.72, 0.26, 1.0)

	p1_hype_bar.max_value = float(CombatState.MAX_HYPE)
	p1_hype_bar.value = float(sim.p1.hype)
	p2_hype_bar.max_value = float(CombatState.MAX_HYPE)
	p2_hype_bar.value = float(sim.p2.hype)

	var h1_fill: StyleBoxFlat = p1_hype_bar.get_theme_stylebox("fill") as StyleBoxFlat
	if h1_fill != null:
		h1_fill.bg_color = Color(1.0, 0.90, 0.34, 1.0) if sim.p1.hype >= CombatState.MAX_HYPE else Color(0.95, 0.62, 0.20, 1.0)

	if sim.infinite_timer:
		timer_label.text = "INF"
	else:
		var secs: int = maxi(0, (sim.round_timer + 59) / 60)
		timer_label.text = "%02d" % secs

	p1_rounds_label.text = "●".repeat(mini(2, sim.p1_rounds_won)) + "○".repeat(maxi(0, 2 - sim.p1_rounds_won))
	p2_rounds_label.text = "●".repeat(mini(2, sim.p2_rounds_won)) + "○".repeat(maxi(0, 2 - sim.p2_rounds_won))

	p1_combo_label.text = ("%d HITS\n%d DMG" % [sim.p1.combo_count, sim.p1.combo_damage / CombatState.FP]) if sim.p1.combo_count >= 2 else ""
	p2_combo_label.text = ("%d HITS\n%d DMG" % [sim.p2.combo_count, sim.p2.combo_damage / CombatState.FP]) if sim.p2.combo_count >= 2 else ""
