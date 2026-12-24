extends SceneTree

## DEAD WEIGHT — M1 Headless Smoke Test.
## Validates core configs, all 8 autoloads, BootHub/TitleScreen/stubs,
## 9-slice theme, fighter LUT shader, SubViewport layout checks (960x540,
## 1280x720, 1600x720, pad_t=44, PerfOverlay=FULL), fonts, icons, SFX WAVs,
## data/*.json parsing, and zero orphan nodes.

const EXPECTED_FONTS: Array[String] = [
	"res://assets/fonts/DW_IronStencil.ttf",
	"res://assets/fonts/DW_ImpactPixel.ttf",
	"res://assets/fonts/DW_LedgerUI.ttf",
]

const EXPECTED_ICONS: Array[String] = [
	"res://icon.png",
	"res://assets/ui/icon_192.png",
	"res://assets/ui/icon_adaptive_fg.png",
	"res://assets/ui/icon_adaptive_bg.png",
	"res://assets/ui/icon_monochrome.png",
]

const EXPECTED_DATA_JSON: Array[String] = [
	"res://data/roster.json",
	"res://data/ledger_files.json",
	"res://data/perks.json",
	"res://data/progression.json",
	"res://data/ultimates.json",
	"res://data/arenas/balen_abu_yard.json",
	"res://data/moves/dirty_boxing.json",
	"res://data/moves/kickboxing.json",
	"res://data/moves/martial_arts.json",
	"res://data/moves/streetfighting.json",
	"res://data/moves/wrestling.json",
]

const EXPECTED_AUTOLOADS: Array[String] = [
	"SettingsManager",
	"AdaptivePerfManager",
	"PerfOverlay",
	"RosterDB",
	"SaveManager",
	"AudioManager",
	"TransitionManager",
	"Updater",
]

const LAYOUT_SIZES: Array[Vector2i] = [
	Vector2i(960, 540),
	Vector2i(1280, 720),
	Vector2i(1600, 720),
]

var _ran: bool = false
var _assert_count: int = 0
var _failures: Array[String] = []


func _process(_delta: float) -> bool:
	if _ran:
		return false
	_ran = true
	_run_all()
	return false


func _assert(cond: bool, label: String, detail: String = "") -> void:
	_assert_count += 1
	if cond:
		print("[PASS] %s" % label)
	else:
		var msg: String = label if detail.is_empty() else "%s (%s)" % [label, detail]
		print("[FAIL] %s" % msg)
		_failures.append(msg)


func _run_all() -> void:
	# 1. Core config constants
	_assert(AppConfig.PACKAGE_ID == "com.xendo.deadweight", "AppConfig.PACKAGE_ID matches")
	_assert(AppConfig.APP_VERSION == "0.1.0", "AppConfig.APP_VERSION == 0.1.0")
	_assert(AppConfig.VERSION_CODE == 100, "AppConfig.VERSION_CODE == 100")
	_assert(AppConfig.GODOT_VERSION_LOCK == "4.8-stable", "AppConfig.GODOT_VERSION_LOCK == 4.8-stable")
	_assert(not AppConfig.GITHUB_OWNER.is_empty() and not AppConfig.GITHUB_REPO.is_empty(), "AppConfig GitHub repo configured")

	# 2. Proportions lock
	_assert(GameProportions.VIEWPORT_W == 1280 and GameProportions.VIEWPORT_H == 720, "Viewport 1280x720")
	_assert(is_equal_approx(GameProportions.FLOOR_Y, 610.0), "FLOOR_Y == 610.0")
	_assert(GameProportions.FIGHTER_CELL_PX == 128 and GameProportions.FIGHTER_SCALE == 2, "Fighter 128px @ 2x")
	_assert(is_equal_approx(GameProportions.FIGHTER_RENDER_H_PX, 192.0), "Fighter render height 192px")

	# 3. Verify all 8 autoload singletons registered under /root
	for al_name: String in EXPECTED_AUTOLOADS:
		var al_node: Node = root.get_node_or_null("/root/" + al_name)
		_assert(al_node != null, "Autoload present: %s" % al_name)

	# 4. Autoload behavioral checks
	var roster_db: Node = root.get_node_or_null("/root/RosterDB")
	if roster_db != null:
		var flist: Array = roster_db.call("get_fighters")
		_assert(flist.size() == 10, "RosterDB loaded 10 fighters", "got %d" % flist.size())
		var lut_p1: Texture2D = roster_db.call("get_fighter_lut", "datu", false) as Texture2D
		var lut_p2: Texture2D = roster_db.call("get_fighter_lut", "datu", true) as Texture2D
		_assert(lut_p1 != null and lut_p1.get_width() == 17 and lut_p1.get_height() == 1, "RosterDB P1 17x1 LUT generated")
		_assert(lut_p2 != null and lut_p2.get_width() == 17 and lut_p2.get_height() == 1, "RosterDB P2 17x1 LUT generated")
		var quote: String = str(roster_db.call("get_vs_quote", "datu", "braga"))
		_assert(not quote.is_empty(), "RosterDB rival VS quote resolved")

	var save_mgr: Node = root.get_node_or_null("/root/SaveManager")
	var perf_mgr: Node = root.get_node_or_null("/root/AdaptivePerfManager")
	if save_mgr != null and perf_mgr != null:
		_assert(save_mgr.call("format_stat_clamped", 999, 500) == "500 / 500", "SaveManager.format_stat_clamped clamps high")
		_assert(save_mgr.call("format_stat_clamped", -10, 500) == "0 / 500", "SaveManager.format_stat_clamped clamps low")
		perf_mgr.call("set_combat_quarantine", true)
		var blocked_ok: bool = not bool(save_mgr.call("save_slot", 3, {"profile_name": "QUARANTINE_TEST"}))
		_assert(blocked_ok, "SaveManager hard-blocked during combat_quarantine")
		perf_mgr.call("set_combat_quarantine", false)
		var saved_ok: bool = bool(save_mgr.call("save_slot", 3, {"profile_name": "SMOKE_SLOT3", "level": 2, "xp": 120, "xp_max": 500}))
		_assert(saved_ok, "SaveManager atomic save succeeds outside quarantine")
		var loaded: Dictionary = save_mgr.call("load_slot", 3) as Dictionary
		_assert(str(loaded.get("profile_name", "")) == "SMOKE_SLOT3", "SaveManager atomic load matches")

	var audio_mgr: Node = root.get_node_or_null("/root/AudioManager")
	if audio_mgr != null:
		_assert(int(audio_mgr.call("get_sfx_count")) == 30, "AudioManager preloaded 30 SFX WAVs")

	var trans_mgr: Node = root.get_node_or_null("/root/TransitionManager")
	if trans_mgr != null:
		_assert(int(trans_mgr.call("get_overlay_mouse_filter")) == Control.MOUSE_FILTER_IGNORE, "TransitionManager starts MOUSE_FILTER_IGNORE")

	var updater: Node = root.get_node_or_null("/root/Updater")
	if updater != null:
		var api_url: String = str(updater.call("get_releases_api_url"))
		_assert(api_url.begins_with("https://api.github.com/repos/"), "Updater GitHub Releases URL valid")

	# 5. Theme & Shader resources
	var theme_res: Resource = load("res://assets/ui/main_theme.tres")
	_assert(theme_res is Theme, "main_theme.tres loads as Theme")
	var shader_res: Resource = load("res://assets/shaders/fighter_lut.gdshader")
	_assert(shader_res is Shader, "fighter_lut.gdshader loads as Shader")

	# 6. PerfOverlay FULL mode + SubViewport layout verification (960x540, 1280x720, 1600x720, pad_t=44)
	var perf_ov: Node = root.get_node_or_null("/root/PerfOverlay")
	if perf_ov != null:
		perf_ov.call("set_mode", "FULL")
		perf_ov.call("apply_safe_area", 44.0, 16.0)
		await process_frame
		_assert(str(perf_ov.call("get_mode")) == "FULL", "PerfOverlay switches to FULL")
		var ov_rect: Rect2 = perf_ov.call("get_panel_rect") as Rect2
		_assert(ov_rect.position.y >= 44.0, "PerfOverlay respects pad_t >= 44px", "y=%.1f" % ov_rect.position.y)

	for scene_path: String in [
		"res://scenes/ui/BootHub.tscn",
		"res://scenes/ui/TitleScreen.tscn",
		"res://scenes/ui/LanStub.tscn",
		"res://scenes/ui/LockerStub.tscn",
		"res://scenes/ui/PracticeStub.tscn",
	]:
		var packed: PackedScene = load(scene_path) as PackedScene
		_assert(packed != null, "Scene loads: %s" % scene_path)

	for vp_size: Vector2i in LAYOUT_SIZES:
		var vp: SubViewport = SubViewport.new()
		vp.size = vp_size
		vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		root.add_child(vp)

		var boot_packed: PackedScene = load("res://scenes/ui/BootHub.tscn") as PackedScene
		var boot_inst: Control = boot_packed.instantiate() as Control
		vp.add_child(boot_inst)
		await process_frame
		var enter_btn: Button = boot_inst.get_node_or_null("SafeArea/RootVBox/ActionStack/EnterGameButton") as Button
		var safe_area: Node = boot_inst.get_node_or_null("SafeArea")
		_assert(enter_btn != null and enter_btn.custom_minimum_size.y >= 48.0, "BootHub ENTER GAME >= 48px @ %dx%d" % [vp_size.x, vp_size.y])
		_assert(safe_area != null and int(safe_area.call("get_top_margin_px")) >= 44, "BootHub SafeArea pad_t >= 44 @ %dx%d" % [vp_size.x, vp_size.y])
		vp.remove_child(boot_inst)
		boot_inst.free()

		var title_packed: PackedScene = load("res://scenes/ui/TitleScreen.tscn") as PackedScene
		var title_inst: Control = title_packed.instantiate() as Control
		vp.add_child(title_inst)
		await process_frame
		var badge: Label = title_inst.get_node_or_null("SafeArea/Root/TopBar/ProfileBadge/BadgeMargin/ProfileBadgeLabel") as Label
		_assert(badge != null and badge.get_theme_font_size("font_size") >= 14, "TitleScreen profile badge >= 14px @ %dx%d" % [vp_size.x, vp_size.y])
		vp.remove_child(title_inst)
		title_inst.free()

		root.remove_child(vp)
		vp.free()
		await process_frame

	if perf_ov != null:
		perf_ov.call("set_mode", "OFF")

	# 7. 3 bespoke fonts
	for fp: String in EXPECTED_FONTS:
		var fres: Resource = load(fp)
		_assert(fres is Font, "Font loads: %s" % fp)

	# 8. 5 launcher icons
	for ip: String in EXPECTED_ICONS:
		var ires: Resource = load(ip)
		_assert(ires is Texture2D, "Icon loads: %s" % ip)

	# 9. 30 DSP WAV SFX
	var wav_count: int = 0
	var wav_bad: Array[String] = []
	var da: DirAccess = DirAccess.open("res://assets/audio/sfx")
	if da != null:
		da.list_dir_begin()
		var nm: String = da.get_next()
		while not nm.is_empty():
			if not da.current_is_dir() and nm.ends_with(".wav"):
				wav_count += 1
				var wpath: String = "res://assets/audio/sfx/" + nm
				var wres: Resource = load(wpath)
				if not (wres is AudioStreamWAV):
					wav_bad.append(nm)
			nm = da.get_next()
		da.list_dir_end()
	_assert(wav_count == 30, "SFX WAV count == 30", "got %d" % wav_count)
	_assert(wav_bad.is_empty(), "All SFX WAVs load as AudioStreamWAV", str(wav_bad))

	# 10. Seeded data/*.json parse cleanly
	for jp: String in EXPECTED_DATA_JSON:
		var txt: String = FileAccess.get_file_as_string(jp)
		var parsed: Variant = JSON.parse_string(txt)
		_assert(parsed != null, "Data JSON parses: %s" % jp)

	# 11. Orphan check (test-only monitor)
	await process_frame
	var orphans: int = int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT))
	print("ASSERT_COUNT=%d" % _assert_count)
	print("ORPHAN_NODE_COUNT=%d" % orphans)
	_assert(orphans == 0, "Zero orphan nodes", "orphans=%d" % orphans)

	if _failures.is_empty():
		print("SMOKE_TEST: PASS (%d assertions)" % _assert_count)
		quit(0)
	else:
		print("SMOKE_TEST: FAIL (%d failure(s))" % _failures.size())
		for f: String in _failures:
			print("  FAIL: %s" % f)
		quit(1)
