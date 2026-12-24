extends SceneTree

## DEAD WEIGHT — M0 Headless Smoke Test.
## Validates core configs, BootPlaceholder scene, bespoke fonts, 30 SFX WAVs,
## 5 launcher icons, data/*.json parsing, and orphan node count.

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

	# 3. Main placeholder scene load + instantiate + free
	var packed: PackedScene = load("res://scenes/BootPlaceholder.tscn") as PackedScene
	_assert(packed != null, "BootPlaceholder.tscn loads")
	if packed != null:
		var inst: Node = packed.instantiate()
		_assert(inst != null, "BootPlaceholder.tscn instantiates")
		if inst != null:
			root.add_child(inst)
			await process_frame
			var lbl: Label = inst.get_node_or_null("TitleLabel") as Label
			_assert(lbl != null and not lbl.text.is_empty(), "BootPlaceholder TitleLabel exists")
			root.remove_child(inst)
			inst.free()
			await process_frame

	# 4. 3 bespoke fonts
	for fp: String in EXPECTED_FONTS:
		var fres: Resource = load(fp)
		_assert(fres is Font, "Font loads: %s" % fp)

	# 5. 5 launcher icons
	for ip: String in EXPECTED_ICONS:
		var ires: Resource = load(ip)
		_assert(ires is Texture2D, "Icon loads: %s" % ip)

	# 6. 30 DSP WAV SFX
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

	# 7. Seeded data/*.json parse cleanly
	for jp: String in EXPECTED_DATA_JSON:
		var txt: String = FileAccess.get_file_as_string(jp)
		var parsed: Variant = JSON.parse_string(txt)
		_assert(parsed != null, "Data JSON parses: %s" % jp)

	# 8. Orphan check (test-only monitor)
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
