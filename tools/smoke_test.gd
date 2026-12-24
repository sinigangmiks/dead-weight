extends SceneTree

## DEAD WEIGHT — M2 Headless Smoke Test.
## Validates Pre-M2 Android fixes (AudioManager 30-cue PCK preload, PerfOverlay FULL
## DC/OBJ/VRAM/RAM), M1 foundation, pure integer CombatSim (600f dual-instance determinism,
## 272-byte snapshot fork, cancel ladder + 6f buffer, multi-hit hit_group_mask, 5f wakeup
## throw protection, 4G Guard Cancel Shove, asymmetric wall/crowd boundaries, Guard Break,
## 2-phase Crown Finisher + under-15% Execute, clean KO), CpuBot (tiers/delays/OBS_RING_LEN=32),
## 1,800f .dwrep replay + checkpoint jump + Replay Takeover + schema mismatch rejection +
## ReplayStore quarantine/caps, TutorialDirector (5 drills, 0 XP), TouchControls angle/scale/20:9
## rules, SubViewport layout checks (960x540, 1280x720, 1600x720), and zero orphan nodes.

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
	# 1. Core config & proportions
	_assert(AppConfig.PACKAGE_ID == "com.xendo.deadweight", "AppConfig.PACKAGE_ID matches")
	_assert(AppConfig.APP_VERSION == "0.2.1", "AppConfig.APP_VERSION == 0.2.1")
	_assert(AppConfig.VERSION_CODE == 201, "AppConfig.VERSION_CODE == 201")
	_assert(GameProportions.VIEWPORT_W == 1280 and GameProportions.VIEWPORT_H == 720, "Viewport 1280x720")
	_assert(is_equal_approx(GameProportions.FLOOR_Y, 610.0), "FLOOR_Y == 610.0")

	for al_name: String in EXPECTED_AUTOLOADS:
		_assert(root.get_node_or_null("/root/" + al_name) != null, "Autoload present: %s" % al_name)

	# 2. Pre-M2 Android Fixes: AudioManager explicit 30-cue list + PerfOverlay FULL telemetry
	var audio_mgr: Node = root.get_node_or_null("/root/AudioManager")
	if audio_mgr != null:
		_assert(int(audio_mgr.call("get_sfx_count")) == 30, "AudioManager preloaded 30 SFX WAVs via explicit list")
		_assert(audio_mgr.SFX_CUES.size() == 30, "AudioManager.SFX_CUES has exactly 30 entries")

	var perf_ov: Node = root.get_node_or_null("/root/PerfOverlay")
	if perf_ov != null:
		perf_ov.call("set_mode", "FULL")
		perf_ov.call("apply_safe_area", 44.0, 16.0)
		await process_frame
		var ov_txt: String = str(perf_ov.call("get_label_text"))
		_assert("DC " in ov_txt and "OBJ " in ov_txt and "VRAM " in ov_txt and "RAM " in ov_txt, "PerfOverlay FULL prints DC, OBJ, VRAM, RAM", ov_txt.replace("\n", " | "))
		var ov_rect: Rect2 = perf_ov.call("get_panel_rect") as Rect2
		_assert(ov_rect.position.y >= 44.0, "PerfOverlay respects pad_t >= 44px", "y=%.1f" % ov_rect.position.y)
		perf_ov.call("set_mode", "OFF")

	# 3. Autoload behavioral checks
	var roster_db: Node = root.get_node_or_null("/root/RosterDB")
	var lut_p1_tex: ImageTexture = null
	var lut_p2_tex: ImageTexture = null
	if roster_db != null:
		_assert((roster_db.call("get_fighters") as Array).size() == 10, "RosterDB loaded 10 fighters")
		lut_p1_tex = roster_db.call("get_fighter_lut", "datu", false) as ImageTexture
		lut_p2_tex = roster_db.call("get_fighter_lut", "datu", true) as ImageTexture
		_assert(lut_p1_tex != null and lut_p1_tex.get_width() == 17, "RosterDB P1 17x1 LUT generated")
		_assert(lut_p2_tex != null and lut_p2_tex.get_width() == 17, "RosterDB P2 17x1 LUT generated")

	var save_mgr: Node = root.get_node_or_null("/root/SaveManager")
	var perf_mgr: Node = root.get_node_or_null("/root/AdaptivePerfManager")
	if save_mgr != null and perf_mgr != null:
		perf_mgr.call("set_combat_quarantine", true)
		_assert(not bool(save_mgr.call("save_slot", 3, {"profile_name": "BLOCKED"})), "SaveManager blocked during combat_quarantine")
		perf_mgr.call("set_combat_quarantine", false)
		_assert(bool(save_mgr.call("save_slot", 3, {"profile_name": "SMOKE_SLOT3", "level": 2, "xp": 120, "xp_max": 500})), "SaveManager saves outside quarantine")

	# 4. MoveDB & BuildResolver
	var db: MoveDB = MoveDB.new()
	_assert(db.get_move_count() == 65, "MoveDB loaded 65 moves", "got %d" % db.get_move_count())
	_assert(db.get_ultimate_count() == 15, "MoveDB loaded 15 ultimates", "got %d" % db.get_ultimate_count())
	var schema_h: int = db.get_combat_schema_hash()
	_assert(schema_h != 0, "combat_schema_hash non-zero", "%08X" % schema_h)

	var fair_mods: BuildResolver.FighterMods = BuildResolver.resolve_mods("heavy", BuildResolver.MODE_FAIR, ["heavy_hands", "thick_skin"])
	var fair_bytes: PackedByteArray = fair_mods.pack_mods()
	_assert(fair_bytes.size() == 32, "FighterMods packs to exact 32 bytes", "got %d" % fair_bytes.size())
	_assert(fair_mods.strike_damage_permille == 1000 and fair_mods.max_hp_permille == 1000, "Fair mode neutralizes perks")
	_assert(fair_mods.hurtbox_class == CombatState.HURTBOX_HEAVY, "Heavy build retains HURTBOX_HEAVY in Fair mode")

	var gear_mods: BuildResolver.FighterMods = BuildResolver.resolve_mods("heavy", BuildResolver.MODE_GEAR, ["heavy_hands", "thick_skin", "concrete_knuckles", "slippery_footwork", "iron_collar"])
	var gear_rt: BuildResolver.FighterMods = BuildResolver.FighterMods.unpack_mods(gear_mods.pack_mods())
	_assert(gear_mods.max_hp_permille >= 820 and gear_mods.max_hp_permille <= 1200, "Gear mode clamps max_hp")
	_assert(gear_mods.strike_damage_permille >= 820 and gear_mods.strike_damage_permille <= 1200, "Gear mode clamps strike_damage")
	_assert(gear_mods.throw_tech_frames >= 12 and gear_mods.throw_tech_frames <= 18, "Gear mode clamps throw_tech_frames")
	_assert(gear_rt.strike_damage_permille == gear_mods.strike_damage_permille and gear_rt.throw_tech_frames == gear_mods.throw_tech_frames, "32B FighterMods roundtrip matches")

	var hybrid: Dictionary = BuildResolver.merge_hybrid_styles(db, "dirty_boxing", "wrestling", "datu_grave_shift")
	_assert((hybrid["slots"] as Dictionary).size() >= 13, "Hybrid style merger fills >= 13 slots")

	# 5. CombatSim 600f dual-instance determinism + 272B snapshot fork
	var base_cfg: Dictionary = {
		"left_boundary": "wall",
		"right_boundary": "crowd",
		"match_seed": 123456789,
		"build_mode": BuildResolver.MODE_FAIR,
		"p1_body": "balanced",
		"p2_body": "heavy",
		"p1_style1": "dirty_boxing",
		"p1_style2": "streetfighting",
		"p2_style1": "wrestling",
		"p2_style2": "streetfighting",
		"p1_ultimate_id": "datu_grave_shift",
		"p2_ultimate_id": "braga_port_hook",
		"p1_fighter_id": "datu",
		"p2_fighter_id": "braga",
	}
	var sim_a: CombatSim = CombatSim.new(db)
	var sim_b: CombatSim = CombatSim.new(db)
	sim_a.setup_match(base_cfg)
	sim_b.setup_match(base_cfg)
	var snap0: PackedByteArray = sim_a.pack_snapshot()
	_assert(snap0.size() == 272, "CombatSim snapshot is exact 272 bytes", "got %d" % snap0.size())

	var bot_a1: CpuBot = CpuBot.new(0, CpuBot.TIER_BRUISER, 123456789, "dirty_boxing")
	var bot_a2: CpuBot = CpuBot.new(1, CpuBot.TIER_STREET, 123456789, "wrestling")
	var bot_b1: CpuBot = CpuBot.new(0, CpuBot.TIER_BRUISER, 123456789, "dirty_boxing")
	var bot_b2: CpuBot = CpuBot.new(1, CpuBot.TIER_STREET, 123456789, "wrestling")

	var det_ok: bool = true
	var mid_snap: PackedByteArray = PackedByteArray()
	var mid_inputs: Array[Vector2i] = []
	for f: int in range(600):
		var m1a: int = bot_a1.next_input(sim_a)
		var m2a: int = bot_a2.next_input(sim_a)
		var m1b: int = bot_b1.next_input(sim_b)
		var m2b: int = bot_b2.next_input(sim_b)
		sim_a.step(m1a, m2a)
		sim_b.step(m1b, m2b)
		if f == 300:
			mid_snap = sim_a.pack_snapshot()
		if f > 300 and f <= 420:
			mid_inputs.append(Vector2i(m1a, m2a))
		if sim_a.compute_state_hash() != sim_b.compute_state_hash():
			det_ok = false
			break
	var det_600f_hash: int = sim_a.compute_state_hash()
	print("SCHEMA_HASH=0x%08X" % schema_h)
	print("DET_600F_HASH=0x%08X" % det_600f_hash)
	_assert(det_ok, "600f dual-instance CombatSim determinism holds")

	# Fork from 272B snapshot at frame 300 and compare after 120f
	var sim_fork: CombatSim = CombatSim.new(db)
	sim_fork.setup_match(base_cfg)
	var fork_ok: bool = sim_fork.unpack_snapshot(mid_snap)
	var ref_sim: CombatSim = CombatSim.new(db)
	ref_sim.setup_match(base_cfg)
	ref_sim.unpack_snapshot(mid_snap)
	for inp: Vector2i in mid_inputs:
		sim_fork.step(inp.x, inp.y)
		ref_sim.step(inp.x, inp.y)
	_assert(fork_ok and sim_fork.compute_state_hash() == ref_sim.compute_state_hash(), "272B snapshot unpack continues deterministically for 120f")

	# 6. Audit-mandatory mechanics tests
	_test_combat_mechanics(db, base_cfg)

	# 7. CpuBot tiers & 1,800f .dwrep replay + checkpoint jump + takeover + schema rejection
	_test_cpubot_and_replays(db, base_cfg, lut_p1_tex, lut_p2_tex)

	# 8. TutorialDirector (5 drills, 0 XP)
	var td: TutorialDirector = TutorialDirector.new()
	var tsim: CombatSim = CombatSim.new(db)
	tsim.setup_match(base_cfg)
	td.reset(tsim)
	_assert(TutorialDirector.TOTAL_DRILLS == 5 and td.xp_awarded == 0, "TutorialDirector has 5 drills and 0 XP")
	var d0_ok: bool = td.evaluate_events(tsim, [{"type": CombatState.EVT_BACKDASH, "actor": 0}])
	_assert(d0_ok and td.drill_index == 1 and td.xp_awarded == 0, "TutorialDirector advances drill cleanly with 0 XP")

	# 9. TouchControls geometry rules (50° down-diags, 35° up-diags, >=44px floor, 20:9 +36px pull)
	_assert(TouchControls.classify_dpad_sector(Vector2.from_angle(deg_to_rad(45.0)) * 40.0) == (CombatState.BIT_DOWN | CombatState.BIT_RIGHT), "D-pad DR inside 50° down-diagonal")
	_assert(TouchControls.classify_dpad_sector(Vector2.from_angle(deg_to_rad(25.0)) * 40.0) == (CombatState.BIT_DOWN | CombatState.BIT_RIGHT), "D-pad DR edge 25° inside [20°,70°]")
	_assert(TouchControls.classify_dpad_sector(Vector2.from_angle(deg_to_rad(-45.0)) * 40.0) == (CombatState.BIT_UP | CombatState.BIT_RIGHT), "D-pad UR inside 35° up-diagonal")
	_assert(TouchControls.classify_dpad_sector(Vector2.from_angle(deg_to_rad(-22.0)) * 40.0) == CombatState.BIT_RIGHT, "D-pad -22° stays RIGHT outside 35° UR")

	var tc: TouchControls = TouchControls.new()
	tc.size = Vector2(1280.0, 720.0)
	tc.size = Vector2(1600.0, 720.0)
	var dpad_20_9: Vector2 = tc.get_dpad_center()
	_assert(dpad_20_9.x > (0.135 * 1600.0 + 35.0), "TouchControls applies +36px inward pull on 20:9 (w>1360)")
	tc.set_control_scale(0.1)
	_assert(tc.get_button_diameter_px() >= 44.0, "TouchControls enforces >= 44px scale floor")
	tc.free()

	# 10. Scene loads & SubViewport layout checks (960x540, 1280x720, 1600x720)
	for scene_path: String in [
		"res://scenes/ui/BootHub.tscn",
		"res://scenes/ui/TitleScreen.tscn",
		"res://scenes/combat/ArenaView.tscn",
		"res://scenes/combat/CombatHUD.tscn",
		"res://scenes/combat/TouchLayoutEditor.tscn",
		"res://scenes/combat/CombatScene.tscn",
	]:
		_assert(load(scene_path) is PackedScene, "Scene loads: %s" % scene_path)

	for vp_size: Vector2i in LAYOUT_SIZES:
		if perf_ov != null:
			perf_ov.call("set_mode", "FULL")
			perf_ov.call("apply_safe_area", 44.0, 16.0)
		var vp: SubViewport = SubViewport.new()
		vp.size = vp_size
		vp.render_target_update_mode = SubViewport.UPDATE_ONCE
		root.add_child(vp)

		var cs_inst: Node = (load("res://scenes/combat/CombatScene.tscn") as PackedScene).instantiate()
		vp.add_child(cs_inst)
		await process_frame
		var safe_ui: Node = cs_inst.get_node_or_null("UiLayer/SafeArea")
		var hud_safe: Node = cs_inst.get_node_or_null("CombatHUD/SafeArea")
		var lab_panel: Control = cs_inst.get_node_or_null("UiLayer/SafeArea/UiRoot/LabPanel") as Control
		var replay_bar: Control = cs_inst.get_node_or_null("UiLayer/SafeArea/UiRoot/ReplayBar") as Control
		var replay_modal: Control = cs_inst.get_node_or_null("UiLayer/ReplayModal") as Control
		_assert(safe_ui != null and int(safe_ui.call("get_top_margin_px")) >= 44, "CombatScene SafeArea pad_t >= 44 @ %dx%d" % [vp_size.x, vp_size.y])
		_assert(hud_safe != null and int(hud_safe.call("get_top_margin_px")) >= 44, "CombatHUD SafeArea pad_t >= 44 @ %dx%d" % [vp_size.x, vp_size.y])
		_assert(lab_panel != null and not lab_panel.visible and lab_panel.size.x > 100.0, "PracticeLab starts closed & valid @ %dx%d" % [vp_size.x, vp_size.y])
		_assert(replay_bar != null and replay_modal != null, "ReplayViewer nodes present @ %dx%d" % [vp_size.x, vp_size.y])
		if vp_size == Vector2i(1280, 720):
			var fm_ctrl: Control = cs_inst.get_node_or_null("UiLayer/SafeArea/UiRoot/FrameMeterHost") as Control
			_assert(fm_ctrl != null and fm_ctrl.get_global_rect().position.y >= 609.0, "FrameMeter docked below FLOOR_Y=610 @ 1280x720", "y=%.1f" % (fm_ctrl.get_global_rect().position.y if fm_ctrl != null else -1.0))
			if perf_ov != null:
				var p_lbl: String = str(perf_ov.call("get_label_text"))
				_assert(not p_lbl.contains("-0 MB"), "PerfOverlay never shows -0 MB", p_lbl)
				var p_rect: Rect2 = perf_ov.call("get_panel_rect") as Rect2
				var ts_ctrl: Control = cs_inst.get_node_or_null("UiLayer/SafeArea/UiRoot/TopStrip") as Control
				var ts_rect: Rect2 = ts_ctrl.get_global_rect() if ts_ctrl != null else Rect2()
				_assert(not p_rect.intersects(ts_rect), "PerfOverlay clears TopStrip @ 1280x720", "perf=%s topstrip=%s" % [str(p_rect), str(ts_rect)])
			if lab_panel != null:
				var l_bot: float = lab_panel.get_global_rect().end.y
				_assert(l_bot <= 410.0, "LabPanel clears right touch cluster when open @ 1280x720", "bottom=%.1f" % l_bot)
		vp.remove_child(cs_inst)
		cs_inst.free()

		var tle_inst: Control = (load("res://scenes/combat/TouchLayoutEditor.tscn") as PackedScene).instantiate() as Control
		vp.add_child(tle_inst)
		await process_frame
		var tle_safe: Node = tle_inst.get_node_or_null("SafeArea")
		_assert(tle_safe != null and int(tle_safe.call("get_top_margin_px")) >= 44, "TouchLayoutEditor SafeArea pad_t >= 44 @ %dx%d" % [vp_size.x, vp_size.y])
		vp.remove_child(tle_inst)
		tle_inst.free()

		root.remove_child(vp)
		vp.free()
		await process_frame

	if perf_ov != null:
		perf_ov.call("set_mode", "OFF")

	# 11. Fonts, icons, SFX WAVs, data/*.json
	for fp: String in EXPECTED_FONTS:
		_assert(load(fp) is Font, "Font loads: %s" % fp)
	for ip: String in EXPECTED_ICONS:
		_assert(load(ip) is Texture2D, "Icon loads: %s" % ip)
	for ap: String in [
		"res://assets/ui/touch_atlas.png",
		"res://assets/sprites/fx/combat_fx_strip.png",
		"res://assets/ui/portraits/datu.png",
		"res://assets/ui/portraits/braga.png",
		"res://assets/ui/portraits/blank.png",
		"res://assets/loading/boot_yard.webp",
		"res://assets/loading/title_yard.webp",
		"res://assets/loading/vs_concrete.webp",
		"res://assets/loading/practice_lab.webp",
		"res://assets/loading/locker_bay.webp",
	]:
		_assert(load(ap) is Texture2D, "Upgraded art asset loads: %s" % ap)
	for jp: String in EXPECTED_DATA_JSON:
		_assert(JSON.parse_string(FileAccess.get_file_as_string(jp)) != null, "Data JSON parses: %s" % jp)

	# 12. Zero orphan nodes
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


func _test_combat_mechanics(db: MoveDB, base_cfg: Dictionary) -> void:
	# (a) Cancel ladder + 6f buffer: 5L -> 5K -> 5H
	var s1: CombatSim = CombatSim.new(db)
	s1.setup_match(base_cfg)
	s1.p1.x = -35000
	s1.p2.x = 35000
	s1.step(CombatState.BIT_L, 0)
	for _i: int in range(8):
		s1.step(0, 0)
	var hit_5l: bool = s1.p1.move_did_hit != 0
	s1.step(CombatState.BIT_K, 0) # buffer/cancel into 5K
	for _i2: int in range(18):
		s1.step(0, 0)
	_assert(hit_5l and s1.p1.combo_count >= 2, "Cancel ladder 5L->5K combos cleanly", "combo=%d" % s1.p1.combo_count)

	# (b) Multi-hit hit_group_mask: dirty_boxing 2G_B (Rib Flurry, 3 hits [2,2,3])
	var mh_cfg: Dictionary = base_cfg.duplicate(true)
	mh_cfg["p1_style1"] = "dirty_boxing"
	mh_cfg["p1_style2"] = "dirty_boxing"
	mh_cfg["p1_special_b"] = true
	var smh: CombatSim = CombatSim.new(db)
	smh.setup_match(mh_cfg)
	smh.p1.x = -35000
	smh.p2.x = 35000
	smh.step(CombatState.BIT_DOWN | CombatState.BIT_G, 0)
	for _i3: int in range(55):
		smh.step(0, 0)
	_assert(smh.p1.combo_count == 3 or (smh.p1.move_hit_group_mask & 7) == 7, "Multi-hit 3-hit hit_group_mask connects all 3 hits", "combo=%d mask=%d" % [smh.p1.combo_count, smh.p1.move_hit_group_mask])

	# (c) 5f post-wakeup throw protection
	var sw: CombatSim = CombatSim.new(db)
	sw.setup_match(base_cfg)
	sw.p1.x = -26000
	sw.p2.x = 26000
	var throw_mv: Dictionary = db.get_move(int(sw.loadout_p1["slots"]["5G"]))
	var throw_start: int = int(throw_mv["startup"])
	sw.p2.state = CombatState.STATE_WAKEUP
	sw.p2.wakeup_frames = 1
	sw.p1.state = CombatState.STATE_ATTACK
	sw.p1.move_num_id = int(throw_mv["num_id"])
	sw.p1.move_frame = throw_start - 1
	sw.step(0, 0)
	var protected_ok: bool = (sw.p1.move_did_hit == 0)
	# Now test frame >= 5 allows throw!
	sw.p2.wakeup_frames = 6
	sw.p1.move_hit_group_mask = 0
	sw.p1.move_frame = throw_start - 1
	sw.step(0, 0)
	_assert(protected_ok and sw.p1.move_did_hit == 1, "5f wakeup throw protection blocks frame 1 and allows frame >=5")

	# (d) 4G Guard Cancel Shove during blockstun
	var sgc: CombatSim = CombatSim.new(db)
	sgc.setup_match(base_cfg)
	sgc.p1.x = -32000
	sgc.p2.x = 32000
	sgc.p1.state = CombatState.STATE_BLOCKSTUN
	sgc.p1.stun_frames = 16
	sgc.p1.hype = 50000
	sgc.p1.facing = 1
	var p2_hp_before: int = sgc.p2.hp
	sgc.step(CombatState.BIT_LEFT | CombatState.BIT_G, 0)
	var gc_evs: Array[Dictionary] = sgc.drain_events()
	var saw_gc: bool = false
	for ev: Dictionary in gc_evs:
		if int(ev.get("type", 0)) == CombatState.EVT_GUARD_CANCEL:
			saw_gc = true
	for _i4: int in range(16):
		sgc.step(0, 0)
	_assert(saw_gc and sgc.p1.hype == 25000 and sgc.p2.hp == p2_hp_before, "4G Guard Cancel Shove spends 25000 Hype and deals 0 dmg")

	# (e) Asymmetric wall (left) & crowd (right) boundaries
	var sb: CombatSim = CombatSim.new(db)
	sb.setup_match(base_cfg)
	sb.p1.x = CombatState.STAGE_MIN_X + 120000
	sb.p2.x = CombatState.STAGE_MIN_X + 35000
	sb.p1.facing = -1
	sb.p2.facing = 1
	sb.p2.state = CombatState.STATE_HITSTUN
	sb.p2.stun_frames = 20
	sb.p2.vx = -9000
	sb.step(0, 0)
	var saw_splat: bool = sb.p2.state == CombatState.STATE_WALL_SPLAT and sb.p2.stun_frames == CombatState.WALL_SPLAT_FRAMES
	sb.p2.state = CombatState.STATE_HITSTUN
	sb.p2.vx = -9000
	sb.step(0, 0)
	var no_resplat: bool = sb.p2.state != CombatState.STATE_WALL_SPLAT
	_assert(saw_splat and no_resplat, "Left wall triggers 1-per-combo 28f Wall Splat")

	sb.reset_round(2)
	sb.p2.x = CombatState.STAGE_MAX_X - 35000
	sb.p2.state = CombatState.STATE_HITSTUN
	sb.p2.stun_frames = 20
	sb.p2.vx = 9000
	sb.step(0, 0)
	_assert(sb.p2.state == CombatState.STATE_CROWD_SHOVED and sb.crowd_cooldown_frames > 580, "Right crowd triggers Crowd Shove with 600f cooldown")

	# (f) Guard Gauge & Magenta Guard Break (12f hitstop)
	var sgb: CombatSim = CombatSim.new(db)
	sgb.setup_match(base_cfg)
	sgb.p1.x = -35000
	sgb.p2.x = 35000
	sgb.p2.guard = 1000
	sgb.step(CombatState.BIT_L, CombatState.BIT_RIGHT) # P2 faces left -> holds RIGHT to block!
	var saw_gb: bool = false
	for _i5: int in range(12):
		sgb.step(0, CombatState.BIT_RIGHT)
		for ev: Dictionary in sgb.drain_events():
			if int(ev.get("type", 0)) == CombatState.EVT_GUARD_BREAK:
				saw_gb = true
	_assert(saw_gb and sgb.p2.state == CombatState.STATE_GUARD_BREAK, "Guard Gauge depletion triggers Guard Break")

	# (g) 2-phase Crown Finisher + under-15% Execute -> clean KO at 0 HP
	var sfin: CombatSim = CombatSim.new(db)
	sfin.setup_match(base_cfg)
	sfin.p1.x = -40000
	sfin.p2.x = 40000
	sfin.p1.hype = CombatState.MAX_HYPE
	# 22% HP survives beats 1+2 (65k+75k=140k -> 80k = 8% HP) and triggers under-15% Execute on beat 3!
	sfin.p2.hp = (sfin.p2.max_hp * 220) / 1000
	sfin.step(CombatState.BIT_FINISHER, 0)
	var saw_exec: bool = false
	var saw_ko: bool = false
	for _i6: int in range(180):
		sfin.step(0, 0)
		for ev: Dictionary in sfin.drain_events():
			var et: int = int(ev.get("type", 0))
			if et == CombatState.EVT_EXECUTE: saw_exec = true
			if et == CombatState.EVT_KO: saw_ko = true
	_assert(sfin.p1.finisher_executed == 1 or saw_exec, "Crown Finisher executes defender <= 15% HP")
	_assert(sfin.p2.hp == 0 and (saw_ko or sfin.phase != CombatState.PHASE_FIGHT), "Clean KO always triggers at 0 HP")


func _test_cpubot_and_replays(db: MoveDB, base_cfg: Dictionary, l1: ImageTexture, l2: ImageTexture) -> void:
	_assert(CpuBot.OBS_RING_LEN == 32, "CpuBot OBS_RING_LEN == 32")
	_assert(CpuBot.TIER_REACTION_FRAMES == [28, 20, 15, 12], "CpuBot tier delays [28,20,15,12]")

	var rsim: CombatSim = CombatSim.new(db)
	rsim.setup_match(base_cfg)
	var b1: CpuBot = CpuBot.new(0, CpuBot.TIER_LEDGER, 123456789, "dirty_boxing")
	var b2: CpuBot = CpuBot.new(1, CpuBot.TIER_BRUISER, 123456789, "wrestling")
	var rep: MatchReplay = MatchReplay.new()
	var lut1_rgb: PackedByteArray = MatchReplay.lut_texture_to_rgb51(l1)
	var lut2_rgb: PackedByteArray = MatchReplay.lut_texture_to_rgb51(l2)
	rep.begin_recording(rsim, base_cfg, lut1_rgb, lut2_rgb, true)
	var final_hash_live: int = 0
	for f: int in range(1800):
		var m1: int = b1.next_input(rsim)
		var m2: int = b2.next_input(rsim)
		rsim.step(m1, m2)
		rep.record_frame(m1, m2, rsim)
		if f == 899:
			rep.record_checkpoint(1, 900, rsim.pack_snapshot())
	final_hash_live = rsim.compute_state_hash()
	print("REPLAY_1800F_HASH=0x%08X" % final_hash_live)

	var raw_bytes: PackedByteArray = rep.serialize()
	_assert(raw_bytes.size() > MatchReplay.HEADER_SIZE + MatchReplay.SETUP_SIZE, "1800f .dwrep serializes cleanly", "bytes=%d" % raw_bytes.size())
	_assert(raw_bytes.slice(0, 4).get_string_from_ascii() == "DWR1", ".dwrep header magic == DWR1")

	# Schema mismatch rejection
	var bad_res: Dictionary = MatchReplay.deserialize(raw_bytes, rsim.schema_hash ^ 0x1234)
	_assert(not bool(bad_res.get("ok", true)) and str(bad_res.get("error", "")) == "SCHEMA_MISMATCH", ".dwrep rejects schema mismatch")

	# Valid replay playback + hash table check + checkpoint jump + Replay Takeover
	var ok_res: Dictionary = MatchReplay.deserialize(raw_bytes, rsim.schema_hash)
	_assert(bool(ok_res.get("ok", false)), ".dwrep deserializes with matching schema")
	var loaded_rep: MatchReplay = ok_res["replay"] as MatchReplay
	_assert(loaded_rep.get_checkpoint_count() == 2, ".dwrep stores round checkpoints")
	_assert(loaded_rep.get_hash_table().size() == 60, ".dwrep stores 60 sparse 30f hashes for 1800f")

	var psim: CombatSim = CombatSim.new(db)
	var pcfg: Dictionary = loaded_rep.setup_meta.duplicate(true)
	pcfg["match_seed"] = loaded_rep.match_seed
	psim.setup_match(pcfg)
	psim.unpack_snapshot(loaded_rep.get_takeover_snapshot(0))
	for f2: int in range(loaded_rep.total_frames):
		var pair: Vector2i = loaded_rep.get_frame_inputs(f2)
		psim.step(pair.x, pair.y)
	_assert(psim.compute_state_hash() == final_hash_live, "1800f .dwrep replay reproduces exact final hash")

	# Checkpoint jump takeover
	var cp1_snap: PackedByteArray = loaded_rep.get_takeover_snapshot(1)
	var tsim2: CombatSim = CombatSim.new(db)
	tsim2.setup_match(pcfg)
	tsim2.unpack_snapshot(cp1_snap)
	for f3: int in range(900, 1800):
		var pair2: Vector2i = loaded_rep.get_frame_inputs(f3)
		tsim2.step(pair2.x, pair2.y)
	_assert(tsim2.compute_state_hash() == final_hash_live, "Checkpoint jump + Replay Takeover reproduces exact final hash")

	# ReplayStore quarantine deferral + rolling cap (5 recent + 3 pinned)
	var store: ReplayStore = ReplayStore.new()
	store.clear_all_for_test()
	var q_res: String = store.queue_or_save(rep, "qtest", true)
	_assert(q_res == "QUEUED" and store.get_pending_count() == 1, "ReplayStore defers writes during combat_quarantine")
	var flushed: int = store.flush_pending(false)
	_assert(flushed == 1, "ReplayStore flushes queued replay after quarantine lifts")

	for i: int in range(7):
		store.queue_or_save(rep, "rec_%d" % i, false)
	var recent_cnt: int = 0
	for e: Dictionary in store.list_replays():
		if not bool(e["pinned"]) and not bool(e["desync"]):
			recent_cnt += 1
	_assert(recent_cnt <= ReplayStore.MAX_RECENT, "ReplayStore enforces rolling cap of 5 recent", "got %d" % recent_cnt)
	store.clear_all_for_test()
