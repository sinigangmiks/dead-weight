extends Node

## Manages mobile FPS cap, graphics tiers (LOW/BALANCED/HIGH),
## thermal step-down (>18ms for 3s), and combat_quarantine save guard.

signal tier_changed(new_tier: String)
signal combat_quarantine_changed(active: bool)

const TIER_LOW: String = "LOW"
const TIER_BALANCED: String = "BALANCED"
const TIER_HIGH: String = "HIGH"
const STEP_DOWN_MS: float = 18.0
const STEP_DOWN_DURATION_SEC: float = 3.0

var current_tier: String = TIER_BALANCED
var combat_quarantine: bool = false
var _high_ms_accum_sec: float = 0.0


func _ready() -> void:
	Engine.max_fps = AppConfig.TARGET_FPS
	current_tier = SettingsManager.graphics_tier
	if current_tier not in [TIER_LOW, TIER_BALANCED, TIER_HIGH]:
		current_tier = TIER_BALANCED


func _process(delta: float) -> void:
	report_frame_ms(delta * 1000.0)


func set_tier(tier: String) -> void:
	var upper: String = tier.to_upper()
	if upper not in [TIER_LOW, TIER_BALANCED, TIER_HIGH]:
		return
	if current_tier == upper:
		return
	current_tier = upper
	_high_ms_accum_sec = 0.0
	SettingsManager.set_value("graphics_tier", current_tier)
	tier_changed.emit(current_tier)


func set_combat_quarantine(active: bool) -> void:
	if combat_quarantine == active:
		return
	combat_quarantine = active
	combat_quarantine_changed.emit(combat_quarantine)


func report_frame_ms(frame_ms: float) -> void:
	if current_tier == TIER_LOW:
		_high_ms_accum_sec = 0.0
		return
	if frame_ms > STEP_DOWN_MS:
		_high_ms_accum_sec += frame_ms * 0.001
		if _high_ms_accum_sec >= STEP_DOWN_DURATION_SEC:
			_high_ms_accum_sec = 0.0
			var next_tier: String = TIER_BALANCED if current_tier == TIER_HIGH else TIER_LOW
			set_tier(next_tier)
	else:
		_high_ms_accum_sec = maxf(0.0, _high_ms_accum_sec - frame_ms * 0.0005)
