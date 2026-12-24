extends Control

## BootHub: lightweight (< 10 draw calls) main scene.
## Never auto-loads fighters, arenas, or album audio.

@onready var root_container: Control = $SafeArea/RootVBox
@onready var enter_btn: Button = $SafeArea/RootVBox/ActionStack/EnterGameButton
@onready var updates_btn: Button = $SafeArea/RootVBox/ActionStack/UpdatesButton
@onready var settings_btn: Button = $SafeArea/RootVBox/ActionStack/SettingsButton
@onready var diag_btn: Button = $SafeArea/RootVBox/ActionStack/DiagnosticsButton
@onready var status_label: Label = $SafeArea/RootVBox/StatusLabel
@onready var version_label: Label = $SafeArea/RootVBox/VersionLabel

@onready var modal_dimmer: ColorRect = $ModalDimmer
@onready var settings_modal: PanelContainer = $SettingsModal
@onready var diag_modal: PanelContainer = $DiagnosticsModal
@onready var updates_modal: PanelContainer = $UpdatesModal
@onready var diag_body: Label = $DiagnosticsModal/VBox/Scroll/DiagBody
@onready var updates_body: Label = $UpdatesModal/VBox/Scroll/UpdatesBody
@onready var overlay_mode_btn: Button = $SettingsModal/VBox/Scroll/Content/OverlayModeButton
@onready var tier_btn: Button = $SettingsModal/VBox/Scroll/Content/TierButton
@onready var shake_toggle_btn: Button = $SettingsModal/VBox/Scroll/Content/ShakeToggleButton
@onready var touch_controls_btn: Button = $SettingsModal/VBox/Scroll/Content/TouchControlsButton
@onready var test_hit_btn: Button = $SettingsModal/VBox/Scroll/Content/FeelRow/TestHitButton
@onready var test_shake_btn: Button = $SettingsModal/VBox/Scroll/Content/FeelRow/TestShakeButton

var _shake_time: float = 0.0
var _shake_strength: float = 0.0
var _base_pos: Vector2 = Vector2.ZERO


func _ready() -> void:
	_base_pos = position
	version_label.text = "v%s (CODE %d) | GODOT %s" % [
		AppConfig.APP_VERSION,
		AppConfig.VERSION_CODE,
		AppConfig.GODOT_VERSION_LOCK,
	]
	enter_btn.pressed.connect(_on_enter_game)
	updates_btn.pressed.connect(_on_open_updates)
	settings_btn.pressed.connect(_on_open_settings)
	diag_btn.pressed.connect(_on_open_diagnostics)

	$SettingsModal/VBox/Footer/CloseSettingsButton.pressed.connect(_close_modals)
	$DiagnosticsModal/VBox/Footer/CloseDiagButton.pressed.connect(_close_modals)
	$UpdatesModal/VBox/Footer/CloseUpdatesButton.pressed.connect(_close_modals)
	$UpdatesModal/VBox/Footer/CheckNowButton.pressed.connect(_on_check_updates_now)

	overlay_mode_btn.pressed.connect(_on_cycle_overlay_mode)
	tier_btn.pressed.connect(_on_cycle_tier)
	shake_toggle_btn.pressed.connect(_on_toggle_shake)
	touch_controls_btn.pressed.connect(_on_open_touch_controls)
	test_hit_btn.pressed.connect(_on_test_hit)
	test_shake_btn.pressed.connect(_on_test_shake)

	Updater.check_completed.connect(_on_updater_completed)
	_sync_settings_labels()
	_close_modals()


func _process(delta: float) -> void:
	if _shake_time > 0.0:
		_shake_time = maxf(0.0, _shake_time - delta)
		var decay: float = _shake_time / 0.18
		var amp: float = _shake_strength * decay
		position = _base_pos + Vector2(randf_range(-amp, amp), randf_range(-amp, amp))
		if _shake_time <= 0.0:
			position = _base_pos


func _close_modals() -> void:
	modal_dimmer.visible = false
	settings_modal.visible = false
	diag_modal.visible = false
	updates_modal.visible = false


func _on_enter_game() -> void:
	AudioManager.play_sfx("ui_confirm")
	TransitionManager.transition_to("res://scenes/ui/TitleScreen.tscn", TransitionManager.MODE_BOOT)


func _on_open_settings() -> void:
	AudioManager.play_sfx("ui_tap")
	_sync_settings_labels()
	modal_dimmer.visible = true
	settings_modal.visible = true


func _on_open_diagnostics() -> void:
	AudioManager.play_sfx("ui_tap")
	diag_body.text = "DEAD WEIGHT — %s (%s)\nEngine: Godot %s | Target: %d FPS\nGraphics Tier: %s | PerfOverlay: %s\nSFX Pool Loaded: %d mono PCM WAVs\nMixtape Tracks: %d (manifest)\nRoster Entries: %d fighters\nRepo: github.com/%s/%s\n\nCREDITS:\nCustom fonts (DW_IronStencil, DW_ImpactPixel, DW_LedgerUI),\n30 procedural DSP SFX, 9-slice steel UI plates, 17-index LUT shader." % [
		AppConfig.APP_VERSION,
		AppConfig.PACKAGE_ID,
		AppConfig.GODOT_VERSION_LOCK,
		AppConfig.TARGET_FPS,
		AdaptivePerfManager.current_tier,
		PerfOverlay.get_mode(),
		AudioManager.get_sfx_count(),
		AudioManager.get_track_count(),
		RosterDB.get_fighters().size(),
		AppConfig.GITHUB_OWNER,
		AppConfig.GITHUB_REPO,
	]
	modal_dimmer.visible = true
	diag_modal.visible = true


func _on_open_updates() -> void:
	AudioManager.play_sfx("ui_tap")
	updates_body.text = "Status: %s\n%s\n\n%s" % [
		Updater.status,
		Updater.last_summary,
		Updater.get_install_hints(),
	]
	modal_dimmer.visible = true
	updates_modal.visible = true


func _on_check_updates_now() -> void:
	AudioManager.play_sfx("ui_confirm")
	updates_body.text = "Checking %s ..." % Updater.get_releases_api_url()
	Updater.check_for_updates()


func _on_updater_completed(_ok: bool, summary: String, _release_info: Dictionary) -> void:
	if updates_modal.visible:
		updates_body.text = "Status: %s\n%s\n\n%s" % [
			Updater.status,
			summary,
			Updater.get_install_hints(),
		]
	status_label.text = summary


func _sync_settings_labels() -> void:
	overlay_mode_btn.text = "PERF OVERLAY: %s" % PerfOverlay.get_mode()
	tier_btn.text = "GRAPHICS TIER: %s" % AdaptivePerfManager.current_tier
	shake_toggle_btn.text = "REDUCED SHAKE: %s" % ("ON" if SettingsManager.reduced_screen_shake else "OFF")


func _on_cycle_overlay_mode() -> void:
	AudioManager.play_sfx("ui_tap")
	var next_mode: String = PerfOverlay.MODE_COMPACT
	match PerfOverlay.get_mode():
		PerfOverlay.MODE_OFF:
			next_mode = PerfOverlay.MODE_COMPACT
		PerfOverlay.MODE_COMPACT:
			next_mode = PerfOverlay.MODE_FULL
		_:
			next_mode = PerfOverlay.MODE_OFF
	SettingsManager.set_value("perf_overlay_mode", next_mode)
	PerfOverlay.set_mode(next_mode)
	_sync_settings_labels()


func _on_cycle_tier() -> void:
	AudioManager.play_sfx("ui_tap")
	var next_tier: String = AdaptivePerfManager.TIER_BALANCED
	match AdaptivePerfManager.current_tier:
		AdaptivePerfManager.TIER_LOW:
			next_tier = AdaptivePerfManager.TIER_BALANCED
		AdaptivePerfManager.TIER_BALANCED:
			next_tier = AdaptivePerfManager.TIER_HIGH
		_:
			next_tier = AdaptivePerfManager.TIER_LOW
	AdaptivePerfManager.set_tier(next_tier)
	_sync_settings_labels()


func _on_toggle_shake() -> void:
	AudioManager.play_sfx("ui_tap")
	SettingsManager.set_value("reduced_screen_shake", not SettingsManager.reduced_screen_shake)
	_sync_settings_labels()


func _on_open_touch_controls() -> void:
	AudioManager.play_sfx("ui_confirm")
	_close_modals()
	TouchLayoutEditor.return_scene_path = "res://scenes/ui/BootHub.tscn"
	TransitionManager.transition_to("res://scenes/combat/TouchLayoutEditor.tscn", TransitionManager.MODE_PRACTICE)


func _on_test_hit() -> void:
	AudioManager.play_sfx("hit_heavy_1")
	status_label.text = "TEST HIT: played hit_heavy_1.wav"


func _on_test_shake() -> void:
	AudioManager.play_sfx("body_slam")
	_shake_time = 0.18
	_shake_strength = 3.0 if SettingsManager.reduced_screen_shake else 9.0
	status_label.text = "TEST SHAKE: %.0fpx impulse" % _shake_strength
