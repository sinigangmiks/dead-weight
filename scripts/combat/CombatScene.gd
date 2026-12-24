class_name CombatScene
extends Node

## CombatScene orchestrator supporting 4 modes:
## FREE_PRACTICE, TUTORIAL (5 drills, 0 XP), CPU_SPAR, and REPLAY (+ Replay Takeover).
## Hosts Practice Lab (RESET POS, 272-byte SAVE/LOAD, 1-draw-call FrameMeter, InputHistory,
## Box Viewer, Dummy Drawer with 0F-4F simulated LAN delay) and TouchControls.

const MODE_FREE_PRACTICE: String = "FREE_PRACTICE"
const MODE_TUTORIAL: String = "TUTORIAL"
const MODE_CPU_SPAR: String = "CPU_SPAR"
const MODE_REPLAY: String = "REPLAY"

const FIXED_DT: float = 1.0 / 60.0
const DUMMY_STAND: int = 0
const DUMMY_CROUCH: int = 1
const DUMMY_BLOCK_ALL: int = 2
const DUMMY_BLOCK_RAND: int = 3
const DUMMY_CPU: int = 4
const DUMMY_LABELS: Array[String] = ["STAND", "CROUCH", "BLOCK ALL", "BLOCK RND", "CPU SPAR"]

static var pending_config: Dictionary = {}

@onready var arena_view: ArenaView = $ArenaView
@onready var hud: CombatHUD = $CombatHUD
@onready var ui_safe: SafeAreaMargin = $UiLayer/SafeArea
@onready var touch_controls: TouchControls = $UiLayer/TouchControls
@onready var lab_toggle_btn: Button = $UiLayer/SafeArea/UiRoot/TopStrip/LabToggleButton
@onready var mode_btn: Button = $UiLayer/SafeArea/UiRoot/TopStrip/ModeButton
@onready var replays_btn: Button = $UiLayer/SafeArea/UiRoot/TopStrip/ReplaysButton
@onready var exit_btn: Button = $UiLayer/SafeArea/UiRoot/TopStrip/ExitButton
@onready var lab_panel: PanelContainer = $UiLayer/SafeArea/UiRoot/LabPanel
@onready var tutorial_panel: PanelContainer = $UiLayer/SafeArea/UiRoot/TutorialPanel
@onready var tutorial_title: Label = $UiLayer/SafeArea/UiRoot/TutorialPanel/TutVBox/TutorialTitle
@onready var tutorial_hint: Label = $UiLayer/SafeArea/UiRoot/TutorialPanel/TutVBox/TutorialHint
@onready var replay_bar: PanelContainer = $UiLayer/SafeArea/UiRoot/ReplayBar
@onready var replay_status: Label = $UiLayer/SafeArea/UiRoot/ReplayBar/RepRow/ReplayStatus
@onready var takeover_btn: Button = $UiLayer/SafeArea/UiRoot/ReplayBar/RepRow/TakeoverButton
@onready var replay_modal: PanelContainer = $UiLayer/ReplayModal
@onready var replay_list_vbox: VBoxContainer = $UiLayer/ReplayModal/VBox/Scroll/ListVBox
@onready var close_replay_modal_btn: Button = $UiLayer/ReplayModal/VBox/Footer/CloseReplayModalButton
@onready var frame_meter: FrameMeter = $UiLayer/SafeArea/UiRoot/FrameMeterHost
@onready var input_history: InputHistory = $UiLayer/SafeArea/UiRoot/InputHistoryHost

@onready var reset_pos_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row1/ResetPosButton
@onready var save_state_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row1/SaveStateButton
@onready var load_state_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row1/LoadStateButton
@onready var boxes_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row2/BoxesButton
@onready var refill_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row2/RefillButton
@onready var delay_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row2/LanDelayButton
@onready var dummy_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row3/DummyModeButton
@onready var tier_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row3/CpuTierButton
@onready var touch_edit_btn: Button = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/Row3/TouchEditButton
@onready var lab_status: Label = $UiLayer/SafeArea/UiRoot/LabPanel/LabVBox/LabStatus

var move_db: MoveDB = null
var sim: CombatSim = null
var cpu_bot: CpuBot = null
var tutorial_dir: TutorialDirector = null
var active_replay: MatchReplay = null
var replay_store: ReplayStore = null

var current_mode: String = MODE_FREE_PRACTICE
var pos_preset_idx: int = 0
var dummy_mode: int = DUMMY_STAND
var cpu_tier: int = CpuBot.TIER_STREET
var sim_lan_delay_f: int = 0
var _p1_delay_ring: PackedInt32Array = PackedInt32Array()
var _delay_write: int = 0
var _saved_snapshot: PackedByteArray = PackedByteArray()
var _accum: float = 0.0
var _replay_cursor: int = 0
var _replay_paused: bool = false
var _match_cfg: Dictionary = {}
var _round_over_wait: int = 0


func _ready() -> void:
	move_db = MoveDB.new()
	sim = CombatSim.new(move_db)
	replay_store = ReplayStore.new()
	tutorial_dir = TutorialDirector.new()
	_p1_delay_ring.resize(8)
	_p1_delay_ring.fill(0)

	_wire_ui()
	var init_mode: String = str(pending_config.get("mode", MODE_FREE_PRACTICE))
	var init_rep: MatchReplay = pending_config.get("replay", null) as MatchReplay
	var open_replays: bool = bool(pending_config.get("open_replays", false))
	pending_config = {}
	_start_mode(init_mode, init_rep)
	if open_replays:
		_open_replays_modal()


func _wire_ui() -> void:
	lab_toggle_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("ui_tap")
		lab_panel.visible = not lab_panel.visible
	)
	mode_btn.pressed.connect(_cycle_mode)
	replays_btn.pressed.connect(_open_replays_modal)
	close_replay_modal_btn.pressed.connect(func() -> void: replay_modal.visible = false)
	exit_btn.pressed.connect(_on_exit)

	reset_pos_btn.pressed.connect(_on_reset_pos)
	save_state_btn.pressed.connect(_on_save_state)
	load_state_btn.pressed.connect(_on_load_state)
	boxes_btn.pressed.connect(_on_toggle_boxes)
	refill_btn.pressed.connect(_on_toggle_refill)
	dummy_btn.pressed.connect(_on_cycle_dummy)
	delay_btn.pressed.connect(_on_cycle_lan_delay)
	tier_btn.pressed.connect(_on_cycle_cpu_tier)
	touch_edit_btn.pressed.connect(func() -> void:
		AudioManager.play_sfx("ui_confirm")
		AdaptivePerfManager.set_combat_quarantine(false)
		TouchLayoutEditor.return_scene_path = "res://scenes/combat/CombatScene.tscn"
		TransitionManager.transition_to("res://scenes/combat/TouchLayoutEditor.tscn", TransitionManager.MODE_PRACTICE)
	)
	takeover_btn.pressed.connect(_on_replay_takeover)
	$UiLayer/SafeArea/UiRoot/ReplayBar/RepRow/PauseButton.pressed.connect(func() -> void: _replay_paused = not _replay_paused)
	$UiLayer/SafeArea/UiRoot/ReplayBar/RepRow/StepButton.pressed.connect(func() -> void:
		_replay_paused = true
		_step_replay_one()
	)
	$UiLayer/SafeArea/UiRoot/ReplayBar/RepRow/CpJumpButton.pressed.connect(_on_replay_jump_checkpoint)


func _build_match_cfg(p_mode: String) -> Dictionary:
	var p1_id: String = str(SaveManager.current_data.get("selected_fighter_id", "datu"))
	var f1: Dictionary = RosterDB.get_fighter(p1_id)
	if f1.is_empty():
		p1_id = "datu"
		f1 = RosterDB.get_fighter("datu")
	var p2_id: String = "braga" if p1_id != "braga" else "vuk"
	var f2: Dictionary = RosterDB.get_fighter(p2_id)
	return {
		"arena_id": "balen_abu_yard",
		"left_boundary": "wall",
		"right_boundary": "crowd",
		"match_seed": 0x6D2B79F5 + int(Time.get_ticks_msec() & 0xFFFF),
		"build_mode": BuildResolver.MODE_FAIR,
		"cpu_tier": cpu_tier,
		"infinite_timer": p_mode in [MODE_FREE_PRACTICE, MODE_TUTORIAL],
		"auto_refill": p_mode == MODE_FREE_PRACTICE,
		"p1_fighter_id": p1_id,
		"p2_fighter_id": p2_id,
		"p1_body": str(f1.get("body_build", "balanced")),
		"p2_body": str(f2.get("body_build", "heavy")),
		"p1_style1": str(f1.get("style_slot_1", "dirty_boxing")),
		"p1_style2": str(f1.get("style_slot_2", "streetfighting")),
		"p2_style1": str(f2.get("style_slot_1", "wrestling")),
		"p2_style2": str(f2.get("style_slot_2", "streetfighting")),
		"p1_ultimate_id": str(f1.get("ultimate_id", "datu_grave_shift")),
		"p2_ultimate_id": str(f2.get("ultimate_id", "braga_port_hook")),
	}


func _start_mode(mode: String, rep: MatchReplay = null) -> void:
	# Flush any queued replay before switching modes
	AdaptivePerfManager.set_combat_quarantine(false)
	replay_store.flush_pending(false)

	current_mode = mode
	_replay_cursor = 0
	_replay_paused = false
	_round_over_wait = 0
	frame_meter.clear_meter()
	input_history.clear_history()

	if mode == MODE_REPLAY and rep != null:
		active_replay = rep
		_match_cfg = rep.setup_meta.duplicate(true)
		_match_cfg["match_seed"] = rep.match_seed
		_match_cfg["infinite_timer"] = false
		_match_cfg["auto_refill"] = false
		sim.setup_match(_match_cfg)
		var cp0: PackedByteArray = rep.get_takeover_snapshot(0)
		if not cp0.is_empty():
			sim.unpack_snapshot(cp0)
	else:
		_match_cfg = _build_match_cfg(mode)
		sim.setup_match(_match_cfg)
		cpu_bot = CpuBot.new(1, cpu_tier, int(_match_cfg["match_seed"]), str(_match_cfg["p2_style1"]), str(_match_cfg["p2_fighter_id"]) == "blank")
		if mode == MODE_TUTORIAL:
			tutorial_dir.reset(sim)
		elif mode == MODE_CPU_SPAR:
			active_replay = MatchReplay.new()
			var l1: PackedByteArray = MatchReplay.lut_texture_to_rgb51(RosterDB.get_fighter_lut(str(_match_cfg["p1_fighter_id"]), false))
			var l2: PackedByteArray = MatchReplay.lut_texture_to_rgb51(RosterDB.get_fighter_lut(str(_match_cfg["p2_fighter_id"]), true))
			active_replay.begin_recording(sim, _match_cfg, l1, l2, true)
			AdaptivePerfManager.set_combat_quarantine(true)
		else:
			active_replay = null

	arena_view.set_fighter_luts(str(_match_cfg.get("p1_fighter_id", "datu")), str(_match_cfg.get("p2_fighter_id", "braga")))
	hud.set_fighter_names(str(_match_cfg.get("p1_fighter_id", "DATU")), str(_match_cfg.get("p2_fighter_id", "BRAGA")))
	_sync_mode_ui()
	hud.sync_from_sim(sim)
	arena_view.sync_from_sim(sim, 0.0)


func _sync_mode_ui() -> void:
	mode_btn.text = current_mode.replace("_", " ")
	# Practice LAB drawer ALWAYS starts closed by default to keep draw calls < 60 and touch cluster unobstructed.
	lab_panel.visible = false
	tutorial_panel.visible = (current_mode == MODE_TUTORIAL)
	replay_bar.visible = (current_mode == MODE_REPLAY)
	touch_controls.visible = (current_mode != MODE_REPLAY)
	touch_controls.input_enabled = (current_mode != MODE_REPLAY)
	frame_meter.visible = (current_mode in [MODE_FREE_PRACTICE, MODE_REPLAY])
	input_history.visible = (current_mode == MODE_FREE_PRACTICE)
	boxes_btn.text = "BOXES: %s" % ("ON" if arena_view.show_boxes else "OFF")
	refill_btn.text = "REFILL: %s" % ("ON" if sim.auto_refill_training else "OFF")
	dummy_btn.text = "DUMMY: %s" % DUMMY_LABELS[dummy_mode]
	delay_btn.text = "LAN: %dF" % sim_lan_delay_f
	tier_btn.text = "CPU: %s" % CpuBot.TIER_NAMES[cpu_tier]
	hud.set_mode_banner("%s // HYPE" % current_mode.replace("_", " "))
	if current_mode == MODE_TUTORIAL:
		var d: Dictionary = tutorial_dir.get_current_drill()
		tutorial_title.text = str(d["title"])
		tutorial_hint.text = str(d["hint"])


func _process(delta: float) -> void:
	_accum += minf(delta, 0.05)
	while _accum >= FIXED_DT:
		_accum -= FIXED_DT
		_fixed_tick()
	touch_controls.finisher_ready = (sim.p1.hype >= CombatState.MAX_HYPE)
	hud.sync_from_sim(sim)
	arena_view.sync_from_sim(sim, delta)


func _fixed_tick() -> void:
	if current_mode == MODE_REPLAY:
		if not _replay_paused:
			_step_replay_one()
		return

	var raw_p1: int = touch_controls.sample_input_mask()
	# Simulated LAN delay ring (0F-4F) in Practice Lab!
	_p1_delay_ring[_delay_write] = raw_p1
	var read_idx: int = (_delay_write - sim_lan_delay_f + _p1_delay_ring.size()) % _p1_delay_ring.size()
	var p1_m: int = int(_p1_delay_ring[read_idx])
	_delay_write = (_delay_write + 1) % _p1_delay_ring.size()

	var p2_m: int = _sample_p2_mask()
	sim.step(p1_m, p2_m)
	var events: Array[Dictionary] = sim.drain_events()
	arena_view.handle_sim_events(events, sim)
	frame_meter.push_sim_frame(sim)
	input_history.push_mask(p1_m)

	if current_mode == MODE_TUTORIAL:
		if tutorial_dir.evaluate_events(sim, events):
			AudioManager.play_sfx("ui_confirm")
			var d: Dictionary = tutorial_dir.get_current_drill()
			tutorial_title.text = str(d["title"])
			tutorial_hint.text = str(d["hint"])
	elif current_mode == MODE_CPU_SPAR and active_replay != null:
		active_replay.record_frame(p1_m, p2_m, sim)
		if sim.phase == CombatState.PHASE_ROUND_OVER:
			_round_over_wait += 1
			if _round_over_wait >= 90:
				_round_over_wait = 0
				var r_idx: int = sim.p1_rounds_won + sim.p2_rounds_won
				sim.reset_round(0)
				cpu_bot.reset_round(r_idx)
				active_replay.record_checkpoint(r_idx, active_replay.total_frames, sim.pack_snapshot())
		elif sim.phase == CombatState.PHASE_MATCH_OVER:
			if AdaptivePerfManager.combat_quarantine:
				replay_store.queue_or_save(active_replay, "spar", true)
				AdaptivePerfManager.set_combat_quarantine(false)
				var flushed: int = replay_store.flush_pending(false)
				lab_status.text = "MATCH SAVED (%d replay)" % flushed
				hud.set_mode_banner("MATCH OVER // REPLAY SAVED")


func _sample_p2_mask() -> int:
	if current_mode == MODE_TUTORIAL:
		return tutorial_dir.get_dummy_input(sim)
	if current_mode == MODE_CPU_SPAR:
		return cpu_bot.next_input(sim)
	var back_bit: int = CombatState.BIT_LEFT if sim.p2.facing == 1 else CombatState.BIT_RIGHT
	match dummy_mode:
		DUMMY_CROUCH:
			return CombatState.BIT_DOWN
		DUMMY_BLOCK_ALL:
			return back_bit | CombatState.BIT_DOWN if sim.p1.state == CombatState.STATE_ATTACK else back_bit
		DUMMY_BLOCK_RAND:
			return back_bit if ((sim.frame_num / 20) & 1) == 0 else 0
		DUMMY_CPU:
			return cpu_bot.next_input(sim)
		_:
			return 0


func _step_replay_one() -> void:
	if active_replay == null or _replay_cursor >= active_replay.total_frames:
		_replay_paused = true
		return
	var pair: Vector2i = active_replay.get_frame_inputs(_replay_cursor)
	_replay_cursor += 1
	sim.step(pair.x, pair.y)
	arena_view.handle_sim_events(sim.drain_events(), sim)
	frame_meter.push_sim_frame(sim)
	replay_status.text = "FRAME %d / %d" % [_replay_cursor, active_replay.total_frames]


func _on_replay_jump_checkpoint() -> void:
	if active_replay == null or active_replay.get_checkpoint_count() == 0:
		return
	var next_cp: int = 1 if active_replay.get_checkpoint_count() > 1 and _replay_cursor < int(active_replay.get_checkpoint(1)["frame_num"]) else 0
	var cp: Dictionary = active_replay.get_checkpoint(next_cp)
	sim.unpack_snapshot(cp["snapshot"] as PackedByteArray)
	_replay_cursor = int(cp["frame_num"])
	replay_status.text = "JUMP CP %d -> F%d" % [next_cp, _replay_cursor]


func _on_replay_takeover() -> void:
	AudioManager.play_sfx("ui_confirm")
	var snap: PackedByteArray = sim.pack_snapshot()
	current_mode = MODE_FREE_PRACTICE
	sim.infinite_timer = true
	sim.unpack_snapshot(snap)
	_sync_mode_ui()
	lab_status.text = "TAKEOVER ACTIVE @ F%d" % sim.frame_num


func _cycle_mode() -> void:
	AudioManager.play_sfx("ui_tap")
	match current_mode:
		MODE_FREE_PRACTICE:
			_start_mode(MODE_TUTORIAL)
		MODE_TUTORIAL:
			_start_mode(MODE_CPU_SPAR)
		_:
			_start_mode(MODE_FREE_PRACTICE)


func _on_reset_pos() -> void:
	AudioManager.play_sfx("ui_tap")
	pos_preset_idx = (pos_preset_idx + 1) % 3
	sim.apply_position_preset(pos_preset_idx)
	var names: Array[String] = ["CENTER", "LEFT WALL", "RIGHT CROWD"]
	lab_status.text = "RESET POS -> %s" % names[pos_preset_idx]


func _on_save_state() -> void:
	AudioManager.play_sfx("ui_confirm")
	_saved_snapshot = sim.pack_snapshot()
	lab_status.text = "SAVED %d B (FNV %08X)" % [_saved_snapshot.size(), sim.compute_state_hash()]


func _on_load_state() -> void:
	if _saved_snapshot.size() != CombatState.SNAPSHOT_SIZE_BYTES:
		AudioManager.play_sfx("ui_error")
		lab_status.text = "NO SAVED SNAPSHOT"
		return
	AudioManager.play_sfx("ui_tap")
	sim.unpack_snapshot(_saved_snapshot)
	lab_status.text = "LOADED @ F%d" % sim.frame_num


func _on_toggle_boxes() -> void:
	AudioManager.play_sfx("ui_tap")
	arena_view.show_boxes = not arena_view.show_boxes
	boxes_btn.text = "BOXES: %s" % ("ON" if arena_view.show_boxes else "OFF")


func _on_toggle_refill() -> void:
	AudioManager.play_sfx("ui_tap")
	sim.auto_refill_training = not sim.auto_refill_training
	refill_btn.text = "REFILL: %s" % ("ON" if sim.auto_refill_training else "OFF")


func _on_cycle_dummy() -> void:
	AudioManager.play_sfx("ui_tap")
	dummy_mode = (dummy_mode + 1) % DUMMY_LABELS.size()
	dummy_btn.text = "DUMMY: %s" % DUMMY_LABELS[dummy_mode]


func _on_cycle_lan_delay() -> void:
	AudioManager.play_sfx("ui_tap")
	sim_lan_delay_f = (sim_lan_delay_f + 1) % 5
	delay_btn.text = "LAN: %dF" % sim_lan_delay_f


func _on_cycle_cpu_tier() -> void:
	AudioManager.play_sfx("ui_tap")
	cpu_tier = (cpu_tier + 1) % CpuBot.TIER_NAMES.size()
	if cpu_bot != null:
		cpu_bot.tier = cpu_tier
	tier_btn.text = "CPU: %s" % CpuBot.TIER_NAMES[cpu_tier]


func _open_replays_modal() -> void:
	AudioManager.play_sfx("tape_insert")
	for child: Node in replay_list_vbox.get_children():
		child.queue_free()
	var list: Array[Dictionary] = replay_store.list_replays()
	if list.is_empty():
		var empty_lbl: Label = Label.new()
		empty_lbl.text = "No .dwrep replays saved yet. Finish a CPU SPAR match to record one!"
		empty_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		replay_list_vbox.add_child(empty_lbl)
	else:
		for entry: Dictionary in list:
			var row: HBoxContainer = HBoxContainer.new()
			var play_b: Button = Button.new()
			play_b.custom_minimum_size = Vector2(0.0, 48.0)
			play_b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			play_b.text = "%s%s (%df)" % ["[PIN] " if bool(entry["pinned"]) else "", str(entry["filename"]), int(entry["frames"])]
			var full_p: String = str(entry["path"])
			play_b.pressed.connect(func() -> void:
				var res: Dictionary = replay_store.load_replay(full_p, sim.schema_hash)
				if bool(res.get("ok", false)):
					replay_modal.visible = false
					_start_mode(MODE_REPLAY, res["replay"] as MatchReplay)
				else:
					lab_status.text = "REPLAY ERR: %s" % str(res.get("error", "FAIL"))
			)
			var pin_b: Button = Button.new()
			pin_b.custom_minimum_size = Vector2(72.0, 48.0)
			pin_b.text = "UNPIN" if bool(entry["pinned"]) else "PIN"
			pin_b.pressed.connect(func() -> void:
				replay_store.toggle_pinned(full_p, sim.schema_hash)
				_open_replays_modal()
			)
			row.add_child(play_b)
			row.add_child(pin_b)
			replay_list_vbox.add_child(row)
	replay_modal.visible = true


func _on_exit() -> void:
	AudioManager.play_sfx("ui_back")
	if current_mode == MODE_CPU_SPAR and active_replay != null and active_replay.total_frames >= 30:
		replay_store.queue_or_save(active_replay, "spar_partial", true)
	AdaptivePerfManager.set_combat_quarantine(false)
	replay_store.flush_pending(false)
	TransitionManager.transition_to("res://scenes/ui/TitleScreen.tscn", TransitionManager.MODE_POST_MATCH)
