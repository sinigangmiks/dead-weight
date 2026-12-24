extends Node

## Sub-1ms device config singleton persisted to user://settings.cfg.

signal setting_changed(key: String, value: Variant)

const CONFIG_PATH: String = "user://settings.cfg"

var perf_overlay_mode: String = "OFF"
var graphics_tier: String = "BALANCED"
var quick_boot_to_title: bool = false
var auto_check_updates: bool = true
var reduced_screen_shake: bool = false
var micro_haptics: bool = true
var master_vol: float = 0.85
var music_vol: float = 0.70
var sfx_vol: float = 0.90
var touch_layout: Dictionary = {}

var _cfg: ConfigFile = ConfigFile.new()


func _ready() -> void:
	load_settings()


func load_settings() -> void:
	var err: Error = _cfg.load(CONFIG_PATH)
	if err != OK:
		return
	perf_overlay_mode = str(_cfg.get_value("perf", "overlay_mode", perf_overlay_mode))
	graphics_tier = str(_cfg.get_value("perf", "graphics_tier", graphics_tier))
	quick_boot_to_title = bool(_cfg.get_value("boot", "quick_boot_to_title", quick_boot_to_title))
	auto_check_updates = bool(_cfg.get_value("boot", "auto_check_updates", auto_check_updates))
	reduced_screen_shake = bool(_cfg.get_value("feel", "reduced_screen_shake", reduced_screen_shake))
	micro_haptics = bool(_cfg.get_value("feel", "micro_haptics", micro_haptics))
	master_vol = clampf(float(_cfg.get_value("audio", "master_vol", master_vol)), 0.0, 1.0)
	music_vol = clampf(float(_cfg.get_value("audio", "music_vol", music_vol)), 0.0, 1.0)
	sfx_vol = clampf(float(_cfg.get_value("audio", "sfx_vol", sfx_vol)), 0.0, 1.0)
	var layout_var: Variant = _cfg.get_value("input", "touch_layout", {})
	if layout_var is Dictionary:
		touch_layout = (layout_var as Dictionary).duplicate(true)


func save_settings() -> void:
	_cfg.set_value("perf", "overlay_mode", perf_overlay_mode)
	_cfg.set_value("perf", "graphics_tier", graphics_tier)
	_cfg.set_value("boot", "quick_boot_to_title", quick_boot_to_title)
	_cfg.set_value("boot", "auto_check_updates", auto_check_updates)
	_cfg.set_value("feel", "reduced_screen_shake", reduced_screen_shake)
	_cfg.set_value("feel", "micro_haptics", micro_haptics)
	_cfg.set_value("audio", "master_vol", master_vol)
	_cfg.set_value("audio", "music_vol", music_vol)
	_cfg.set_value("audio", "sfx_vol", sfx_vol)
	_cfg.set_value("input", "touch_layout", touch_layout)
	_cfg.save(CONFIG_PATH)


func set_value(key: String, value: Variant) -> void:
	match key:
		"perf_overlay_mode":
			perf_overlay_mode = str(value)
		"graphics_tier":
			graphics_tier = str(value)
		"quick_boot_to_title":
			quick_boot_to_title = bool(value)
		"auto_check_updates":
			auto_check_updates = bool(value)
		"reduced_screen_shake":
			reduced_screen_shake = bool(value)
		"micro_haptics":
			micro_haptics = bool(value)
		"master_vol":
			master_vol = clampf(float(value), 0.0, 1.0)
		"music_vol":
			music_vol = clampf(float(value), 0.0, 1.0)
		"sfx_vol":
			sfx_vol = clampf(float(value), 0.0, 1.0)
		"touch_layout":
			if value is Dictionary:
				touch_layout = (value as Dictionary).duplicate(true)
		_:
			return
	save_settings()
	setting_changed.emit(key, value)


func get_value(key: String, fallback: Variant = null) -> Variant:
	match key:
		"perf_overlay_mode":
			return perf_overlay_mode
		"graphics_tier":
			return graphics_tier
		"quick_boot_to_title":
			return quick_boot_to_title
		"auto_check_updates":
			return auto_check_updates
		"reduced_screen_shake":
			return reduced_screen_shake
		"micro_haptics":
			return micro_haptics
		"master_vol":
			return master_vol
		"music_vol":
			return music_vol
		"sfx_vol":
			return sfx_vol
		"touch_layout":
			return touch_layout
		_:
			return fallback
