extends Control

## TitleScreen: title_yard.webp backdrop, profile badge with font-fit,
## live 2x starter fighter + 10-fighter LUT cycler, left menu stack,
## and sticky modal headers/footers strictly outside ScrollContainer.

const LUT_SHADER: Shader = preload("res://assets/shaders/fighter_lut.gdshader")
const BUILDS: Array[String] = ["lean", "balanced", "heavy"]

@onready var profile_badge_label: Label = $SafeArea/Root/TopBar/ProfileBadge/BadgeMargin/ProfileBadgeLabel
@onready var fighter_sprite: Sprite2D = $FighterPreviewAnchor/FighterSprite
@onready var fighter_name_label: Label = $FighterPreviewAnchor/FighterInfoPanel/InfoVBox/FighterNameLabel
@onready var fighter_meta_label: Label = $FighterPreviewAnchor/FighterInfoPanel/InfoVBox/FighterMetaLabel
@onready var p2_mirror_btn: Button = $FighterPreviewAnchor/FighterInfoPanel/InfoVBox/CyclerRow/P2MirrorButton
@onready var prev_fighter_btn: Button = $FighterPreviewAnchor/FighterInfoPanel/InfoVBox/CyclerRow/PrevFighterButton
@onready var next_fighter_btn: Button = $FighterPreviewAnchor/FighterInfoPanel/InfoVBox/CyclerRow/NextFighterButton

@onready var play_lan_btn: Button = $SafeArea/Root/LeftMenu/PlayLanButton
@onready var locker_btn: Button = $SafeArea/Root/LeftMenu/LockerButton
@onready var practice_btn: Button = $SafeArea/Root/LeftMenu/PracticeButton
@onready var mixtape_btn: Button = $SafeArea/Root/LeftMenu/MixtapeButton
@onready var settings_btn: Button = $SafeArea/Root/LeftMenu/SettingsButton
@onready var updates_btn: Button = $SafeArea/Root/LeftMenu/UpdatesButton

@onready var modal_dimmer: ColorRect = $ModalDimmer
@onready var info_modal: PanelContainer = $InfoModal
@onready var modal_title: Label = $InfoModal/VBox/Header/ModalTitle
@onready var modal_body: Label = $InfoModal/VBox/Scroll/ModalBody
@onready var modal_touch_btn: Button = $InfoModal/VBox/Footer/TouchControlsButton
@onready var modal_close_btn: Button = $InfoModal/VBox/Footer/CloseButton
@onready var m2_launcher_modal: PanelContainer = $M2LauncherModal
@onready var free_practice_btn: Button = $M2LauncherModal/VBox/FreePracticeBtn
@onready var tutorial_btn: Button = $M2LauncherModal/VBox/TutorialBtn
@onready var cpu_spar_btn: Button = $M2LauncherModal/VBox/CpuSparBtn
@onready var replays_btn: Button = $M2LauncherModal/VBox/ReplaysBtn
@onready var close_launcher_btn: Button = $M2LauncherModal/VBox/CloseLauncherBtn

var _fighter_idx: int = 0
var _is_p2_mirror: bool = false
var _build_tex: Dictionary = {}
var _build_regions: Dictionary = {}
var _frame_regions: Array[Rect2] = []
var _anim_idx: int = 0
var _anim_timer: float = 0.0
var _lut_mat: ShaderMaterial = null


func _ready() -> void:
	_setup_fighter_preview()
	_setup_profile_badge()
	_wire_buttons()
	_close_modal()
	_refresh_fighter_preview()


func _setup_profile_badge() -> void:
	var txt: String = SaveManager.get_profile_badge_text()
	profile_badge_label.text = txt
	_resize_font_to_fit(profile_badge_label, 280.0, 16, 14)


static func _resize_font_to_fit(lbl: Label, max_width_px: float, start_size: int, min_size: int = 14) -> void:
	if lbl == null:
		return
	var font: Font = lbl.get_theme_font("font")
	var chosen: int = maxi(min_size, start_size)
	if font != null:
		while chosen > min_size:
			var w: float = font.get_string_size(lbl.text, HORIZONTAL_ALIGNMENT_LEFT, -1, chosen).x
			if w <= max_width_px:
				break
			chosen -= 1
	lbl.add_theme_font_size_override("font_size", maxi(min_size, chosen))


func _setup_fighter_preview() -> void:
	_lut_mat = ShaderMaterial.new()
	_lut_mat.resource_local_to_scene = true
	_lut_mat.shader = LUT_SHADER
	_lut_mat.set_shader_parameter("flash_amount", 0.0)
	_lut_mat.set_shader_parameter("flash_color", Color.WHITE)
	fighter_sprite.material = _lut_mat
	fighter_sprite.region_enabled = true
	fighter_sprite.scale = Vector2(float(GameProportions.FIGHTER_SCALE), float(GameProportions.FIGHTER_SCALE))
	fighter_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	_build_tex.clear()
	_build_regions.clear()
	for bname: String in BUILDS:
		var sp_path: String = "res://assets/sprites/verified/%s/sockets.json" % bname
		var regs: Array[Rect2] = []
		if FileAccess.file_exists(sp_path):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(sp_path))
			if parsed is Dictionary:
				var clips: Dictionary = (parsed as Dictionary).get("clips", {}) as Dictionary
				var idle_clip: Dictionary = clips.get("idle", {}) as Dictionary
				var strip_file: String = str(idle_clip.get("strip_file", ""))
				var strip_path: String = "res://assets/sprites/verified/%s/%s" % [bname, strip_file]
				if not strip_file.is_empty() and ResourceLoader.exists(strip_path):
					_build_tex[bname] = load(strip_path) as Texture2D
				for fm: Variant in (idle_clip.get("frames", []) as Array):
					if fm is Dictionary:
						var reg: Array = (fm as Dictionary).get("region", []) as Array
						if reg.size() == 4:
							regs.append(Rect2(float(reg[0]), float(reg[1]), float(reg[2]), float(reg[3])))
		if regs.is_empty():
			regs.append(Rect2(3.0, 3.0, float(GameProportions.FIGHTER_CELL_PX), float(GameProportions.FIGHTER_CELL_PX)))
		_build_regions[bname] = regs
	_apply_build_strip("balanced")


func _wire_buttons() -> void:
	prev_fighter_btn.pressed.connect(func() -> void: _cycle_fighter(-1))
	next_fighter_btn.pressed.connect(func() -> void: _cycle_fighter(1))
	p2_mirror_btn.pressed.connect(_toggle_p2_mirror)

	play_lan_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("ui_confirm")
		TransitionManager.transition_to("res://scenes/ui/LanStub.tscn", TransitionManager.MODE_VS_MATCH)
	)
	locker_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("ui_confirm")
		TransitionManager.transition_to("res://scenes/ui/LockerStub.tscn", TransitionManager.MODE_LOCKER)
	)
	practice_btn.pressed.connect(_open_m2_launcher)
	free_practice_btn.pressed.connect(func() -> void: _launch_combat_mode("FREE_PRACTICE", false))
	tutorial_btn.pressed.connect(func() -> void: _launch_combat_mode("TUTORIAL", false))
	cpu_spar_btn.pressed.connect(func() -> void: _launch_combat_mode("CPU_SPAR", false))
	replays_btn.pressed.connect(func() -> void: _launch_combat_mode("FREE_PRACTICE", true))
	close_launcher_btn.pressed.connect(_close_modal)
	modal_touch_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("ui_confirm")
		_close_modal()
		TouchLayoutEditor.return_scene_path = "res://scenes/ui/TitleScreen.tscn"
		TransitionManager.transition_to("res://scenes/combat/TouchLayoutEditor.tscn", TransitionManager.MODE_PRACTICE)
	)
	mixtape_btn.pressed.connect(_open_mixtape_modal)
	settings_btn.pressed.connect(_open_settings_modal)
	updates_btn.pressed.connect(_open_updates_modal)
	modal_close_btn.pressed.connect(_close_modal)


func _process(delta: float) -> void:
	if _frame_regions.size() <= 1:
		return
	_anim_timer += delta
	if _anim_timer >= 0.16:
		_anim_timer = 0.0
		_anim_idx = (_anim_idx + 1) % _frame_regions.size()
		fighter_sprite.region_rect = _frame_regions[_anim_idx]


func _cycle_fighter(step: int) -> void:
	var list: Array[Dictionary] = RosterDB.get_fighters()
	if list.is_empty():
		return
	AudioManager.play_sfx("ui_tap")
	_fighter_idx = (_fighter_idx + step + list.size()) % list.size()
	_refresh_fighter_preview()


func _toggle_p2_mirror() -> void:
	AudioManager.play_sfx("ui_tap")
	_is_p2_mirror = not _is_p2_mirror
	_refresh_fighter_preview()


func _apply_build_strip(bname: String) -> void:
	var key: String = bname if _build_tex.has(bname) else "balanced"
	if _build_tex.has(key):
		fighter_sprite.texture = _build_tex[key] as Texture2D
	_frame_regions = _build_regions.get(key, []) as Array[Rect2]
	if not _frame_regions.is_empty():
		_anim_idx = _anim_idx % _frame_regions.size()
		fighter_sprite.region_rect = _frame_regions[_anim_idx]


func _refresh_fighter_preview() -> void:
	var list: Array[Dictionary] = RosterDB.get_fighters()
	if list.is_empty():
		fighter_name_label.text = "NO ROSTER"
		fighter_meta_label.text = "data/roster.json missing"
		return
	var f: Dictionary = list[_fighter_idx]
	var fid: String = str(f.get("id", "datu"))
	var bname: String = str(f.get("body_build", "balanced")).to_lower()
	_apply_build_strip(bname)
	var lut: ImageTexture = RosterDB.get_fighter_lut(fid, _is_p2_mirror)
	if _lut_mat != null:
		_lut_mat.set_shader_parameter("palette_lut", lut)
	fighter_sprite.flip_h = _is_p2_mirror
	fighter_name_label.text = "%02d // %s%s" % [
		_fighter_idx + 1,
		str(f.get("display_name", fid.to_upper())),
		" [P2]" if _is_p2_mirror else " [P1]",
	]
	fighter_meta_label.text = "%s | %s + %s" % [
		str(f.get("origin", "")),
		str(f.get("style_slot_1", "")),
		str(f.get("style_slot_2", "")),
	]
	p2_mirror_btn.text = "MIRROR: P2" if _is_p2_mirror else "MIRROR: P1"


func _open_mixtape_modal() -> void:
	AudioManager.play_sfx("tape_insert")
	var tracks: Array[Dictionary] = AudioManager.get_tracks()
	var text: String = "Tracks in manifest: %d\n\n" % tracks.size()
	if tracks.is_empty():
		text += "No OGG tracks bundled yet. Drop CC0/OFL audio into\nincoming_downloads/music/ and run tools/sync_assets.py."
	else:
		for t: Dictionary in tracks:
			text += "- %s (%s)\n" % [str(t.get("title", "")), str(t.get("album", ""))]
	_show_modal("MIXTAPE DECK", text)


func _open_settings_modal() -> void:
	AudioManager.play_sfx("ui_tap")
	var text: String = "Perf Overlay: %s\nGraphics Tier: %s\nReduced Shake: %s\nMicro Haptics: %s\nMaster %.0f%% | Music %.0f%% | SFX %.0f%%\n\nConfigure live toggles and TEST HIT/SHAKE from BootHub Settings." % [
		PerfOverlay.get_mode(),
		AdaptivePerfManager.current_tier,
		"ON" if SettingsManager.reduced_screen_shake else "OFF",
		"ON" if SettingsManager.micro_haptics else "OFF",
		SettingsManager.master_vol * 100.0,
		SettingsManager.music_vol * 100.0,
		SettingsManager.sfx_vol * 100.0,
	]
	_show_modal("SETTINGS", text, true)


func _open_m2_launcher() -> void:
	AudioManager.play_sfx("ui_tap")
	info_modal.visible = false
	modal_dimmer.visible = true
	m2_launcher_modal.visible = true


func _launch_combat_mode(mode_name: String, open_replays: bool) -> void:
	AudioManager.play_sfx("ui_confirm")
	_close_modal()
	CombatScene.pending_config = {"mode": mode_name, "open_replays": open_replays}
	TransitionManager.transition_to("res://scenes/combat/CombatScene.tscn", TransitionManager.MODE_PRACTICE)


func _open_updates_modal() -> void:
	AudioManager.play_sfx("ui_tap")
	_show_modal("UPDATES", "Status: %s\n%s\n\n%s" % [
		Updater.status,
		Updater.last_summary,
		Updater.get_install_hints(),
	])


func _show_modal(title: String, body: String, show_touch_btn: bool = false) -> void:
	modal_title.text = title
	modal_body.text = body
	modal_touch_btn.visible = show_touch_btn
	m2_launcher_modal.visible = false
	modal_dimmer.visible = true
	info_modal.visible = true


func _close_modal() -> void:
	modal_dimmer.visible = false
	info_modal.visible = false
	m2_launcher_modal.visible = false
	modal_touch_btn.visible = false
