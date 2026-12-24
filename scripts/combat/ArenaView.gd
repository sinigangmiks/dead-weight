class_name ArenaView
extends Node2D

## Balen-Abu Diesel Yard renderer (< 14 arena draw calls, z_as_relative = false, zero GPUParticles2D).
## Strictly read-only consumer of CombatSim + ArenaCamera.
## Includes 1-draw-call hit sparks, ash motes, ground shadows, colorblind P1 triangle / P2 diamond markers,
## and 1-draw-call Box Viewer toggle (push/hurt/hit).

const ARENA_JSON_PATH: String = "res://data/arenas/balen_abu_yard.json"
const LUT_SHADER: Shader = preload("res://assets/shaders/fighter_lut.gdshader")
const IDLE_TEX: Texture2D = preload("res://assets/sprites/verified/balanced/balanced_idle_strip.png")
const WALK_TEX: Texture2D = preload("res://assets/sprites/verified/balanced/balanced_walk_strip.png")
const STRIKE_TEX: Texture2D = preload("res://assets/sprites/verified/balanced/balanced_strike_5L_strip.png")
const SOCKETS_PATH: String = "res://assets/sprites/verified/balanced/sockets.json"
const IMPACT_FONT: FontFile = preload("res://assets/fonts/DW_ImpactPixel.ttf")

const WORLD_CENTER_X: float = 640.0
const ARENA_W: float = 1560.0
const FOOT_OFFSET_Y: float = -96.0 # 2x scale * (112 - 64) puts foot_anchor exactly on FLOOR_Y=610

var show_boxes: bool = false
var p1_fighter_id: String = "datu"
var p2_fighter_id: String = "braga"

@onready var sky_sprite: Sprite2D = $BgSky
@onready var far_sprite: Sprite2D = $BgFar
@onready var mid_sprite: Sprite2D = $BgMid
@onready var crowd_sprite: Sprite2D = $CrowdStrip
@onready var floor_sprite: Sprite2D = $FloorBay
@onready var fg_sprite: Sprite2D = $FgBumper
@onready var p1_sprite: Sprite2D = $P1Sprite
@onready var p2_sprite: Sprite2D = $P2Sprite
@onready var callout_label: Label = $CalloutLabel
@onready var camera: ArenaCamera = $ArenaCamera

var fx_layer: _ArenaFxLayer = null

var _mat_p1: ShaderMaterial = null
var _mat_p2: ShaderMaterial = null
var _regions: Dictionary = {}
var _crowd_anim_time: float = 0.0
var _crowd_frame: int = 0
var _wall_flash: float = 0.0
var _crowd_flash: float = 0.0
var _p1_flash: float = 0.0
var _p2_flash: float = 0.0
var _p1_flash_col: Color = Color.WHITE
var _p2_flash_col: Color = Color.WHITE
var _callout_timer: float = 0.0
var _super_flash_dim: float = 0.0


class _ArenaFxLayer extends Node2D:
	var ash_pts: Array[Vector3] = [] # x, y, speed
	var sparks: Array[Dictionary] = [] # {pos, life, max_life, col}
	var sim_ref: CombatSim = null
	var show_boxes: bool = false
	var show_ash: bool = true
	var wall_flash: float = 0.0
	var crowd_flash: float = 0.0
	var crowd_cd_ratio: float = 0.0
	var super_flash_dim: float = 0.0

	func _init() -> void:
		z_as_relative = false
		z_index = 30
		for i: int in range(18):
			ash_pts.append(Vector3(float((i * 89) % 1560) - 140.0, float((i * 47) % 560) + 40.0, 14.0 + float(i % 5) * 6.0))

	func spawn_spark(world_pos: Vector2, col: Color) -> void:
		if sparks.size() > 16:
			sparks.pop_front()
		sparks.append({"pos": world_pos, "life": 0.16, "max_life": 0.16, "col": col})

	func tick(delta: float) -> void:
		if show_ash:
			for i: int in range(ash_pts.size()):
				var p: Vector3 = ash_pts[i]
				p.y += p.z * delta
				p.x -= 12.0 * delta
				if p.y > GameProportions.FLOOR_Y:
					p.y = 40.0
					p.x = float((i * 113 + int(Time.get_ticks_msec() / 37)) % 1560) - 140.0
				ash_pts[i] = p
		for i: int in range(sparks.size() - 1, -1, -1):
			var sp: Dictionary = sparks[i]
			sp["life"] = float(sp["life"]) - delta
			if float(sp["life"]) <= 0.0:
				sparks.remove_at(i)
			else:
				sparks[i] = sp
		queue_redraw()

	func _draw() -> void:
		# Super flash dark scrim (drawn in single pass, no extra node!)
		if super_flash_dim > 0.01:
			draw_rect(Rect2(-240.0, -80.0, 1760.0, 900.0), Color(0.02, 0.02, 0.04, super_flash_dim * 0.58), true)

		# Wall / Crowd boundary flash cues
		var min_wx: float = WORLD_CENTER_X + float(CombatState.STAGE_MIN_X) / float(CombatState.FP)
		var max_wx: float = WORLD_CENTER_X + float(CombatState.STAGE_MAX_X) / float(CombatState.FP)
		if wall_flash > 0.01:
			draw_rect(Rect2(min_wx - 28.0, 260.0, 32.0, 350.0), Color(0.95, 0.65, 0.22, wall_flash * 0.55), true)
		if crowd_flash > 0.01:
			draw_rect(Rect2(max_wx - 4.0, 320.0, 40.0, 290.0), Color(0.92, 0.36, 0.24, crowd_flash * 0.55), true)
		if crowd_cd_ratio > 0.0:
			draw_rect(Rect2(max_wx + 4.0, 616.0, 64.0 * (1.0 - crowd_cd_ratio), 5.0), Color(0.88, 0.42, 0.28, 0.72), true)

		if sim_ref != null:
			# Ground shadows + colorblind P1 triangle / P2 diamond markers
			for idx: int in range(2):
				var f: CombatState.FighterState = sim_ref.get_fighter(idx)
				var wx: float = WORLD_CENTER_X + float(f.x) / float(CombatState.FP)
				var wy: float = GameProportions.FLOOR_Y - float(f.y) / float(CombatState.FP)
				var sh_w: float = clampf(44.0 - (float(f.y) / float(CombatState.FP)) * 0.14, 18.0, 44.0)
				draw_rect(Rect2(wx - sh_w, GameProportions.FLOOR_Y - 4.0, sh_w * 2.0, 8.0), Color(0.0, 0.0, 0.0, 0.42), true)
				# Colorblind marker strictly above fighter head
				var my: float = wy - 206.0
				if idx == 0:
					# P1 Crimson Triangle
					draw_colored_polygon(PackedVector2Array([
						Vector2(wx, my + 12.0),
						Vector2(wx - 9.0, my - 4.0),
						Vector2(wx + 9.0, my - 4.0),
					]), Color(0.88, 0.26, 0.22, 0.92))
				else:
					# P2 Cyan Diamond
					draw_colored_polygon(PackedVector2Array([
						Vector2(wx, my - 6.0),
						Vector2(wx + 9.0, my + 4.0),
						Vector2(wx, my + 14.0),
						Vector2(wx - 9.0, my + 4.0),
					]), Color(0.22, 0.80, 0.90, 0.92))

			# 1-draw-call Box Viewer (push green, hurt blue, hit red)
			if show_boxes:
				for idx2: int in range(2):
					var boxes: Dictionary = sim_ref.get_debug_boxes(idx2)
					_draw_sim_rect(boxes.get("push", []) as Array, Color(0.25, 0.90, 0.45, 0.72), false)
					_draw_sim_rect(boxes.get("hurt", []) as Array, Color(0.28, 0.68, 0.98, 0.82), true)
					_draw_sim_rect(boxes.get("hit", []) as Array, Color(0.98, 0.22, 0.22, 0.85), true)

		# Volcanic ash motes (zero GPUParticles2D!)
		if show_ash:
			for p: Vector3 in ash_pts:
				draw_rect(Rect2(p.x, p.y, 2.0, 2.0), Color(0.85, 0.74, 0.56, 0.28), true)

		# Hit sparks
		for sp: Dictionary in sparks:
			var ratio: float = clampf(float(sp["life"]) / float(sp["max_life"]), 0.0, 1.0)
			var pos: Vector2 = sp["pos"] as Vector2
			var col: Color = sp["col"] as Color
			col.a = ratio
			var r: float = 12.0 + (1.0 - ratio) * 28.0
			draw_line(pos + Vector2(-r, 0), pos + Vector2(r, 0), col, 3.0 * ratio)
			draw_line(pos + Vector2(0, -r), pos + Vector2(0, r), col, 3.0 * ratio)
			draw_line(pos + Vector2(-r * 0.65, -r * 0.65), pos + Vector2(r * 0.65, r * 0.65), col, 2.0 * ratio)
			draw_line(pos + Vector2(-r * 0.65, r * 0.65), pos + Vector2(r * 0.65, -r * 0.65), col, 2.0 * ratio)

	func _draw_sim_rect(arr: Array, col: Color, fill_soft: bool) -> void:
		if arr.size() != 4:
			return
		var x1: float = WORLD_CENTER_X + float(arr[0]) / float(CombatState.FP)
		var x2: float = WORLD_CENTER_X + float(arr[1]) / float(CombatState.FP)
		var y_bot: float = GameProportions.FLOOR_Y - float(arr[2]) / float(CombatState.FP)
		var y_top: float = GameProportions.FLOOR_Y - float(arr[3]) / float(CombatState.FP)
		var rect: Rect2 = Rect2(minf(x1, x2), minf(y_top, y_bot), absf(x2 - x1), absf(y_bot - y_top))
		if fill_soft:
			draw_rect(rect, Color(col.r, col.g, col.b, 0.22), true)
		draw_rect(rect, col, false, 2.0)


func _ready() -> void:
	fx_layer = _ArenaFxLayer.new()
	fx_layer.name = "FxLayer"
	add_child(fx_layer)
	_load_sockets()
	_load_arena_layers()
	_setup_fighters()
	callout_label.add_theme_font_override("font", IMPACT_FONT)
	callout_label.visible = false
	callout_label.z_as_relative = false
	callout_label.z_index = 36


func _load_sockets() -> void:
	_regions.clear()
	if not FileAccess.file_exists(SOCKETS_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(SOCKETS_PATH))
	if not (parsed is Dictionary):
		return
	var clips: Dictionary = (parsed as Dictionary).get("clips", {}) as Dictionary
	for cname: Variant in clips.keys():
		var cd: Dictionary = clips[cname] as Dictionary
		var arr: Array[Rect2] = []
		for fm: Variant in (cd.get("frames", []) as Array):
			if fm is Dictionary:
				var reg: Array = (fm as Dictionary).get("region", []) as Array
				if reg.size() == 4:
					arr.append(Rect2(float(reg[0]), float(reg[1]), float(reg[2]), float(reg[3])))
		_regions[str(cname)] = arr


func _load_arena_layers() -> void:
	var layers: Dictionary = {}
	if FileAccess.file_exists(ARENA_JSON_PATH):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(ARENA_JSON_PATH))
		if parsed is Dictionary:
			layers = (parsed as Dictionary).get("layers", {}) as Dictionary
	_apply_layer_tex(sky_sprite, str(layers.get("sky", "res://assets/arenas/balen_abu_yard/bg_sky.png")), 0, Vector2(WORLD_CENTER_X, 190.0))
	_apply_layer_tex(far_sprite, str(layers.get("far", "res://assets/arenas/balen_abu_yard/bg_far.png")), 2, Vector2(WORLD_CENTER_X, 240.0))
	_apply_layer_tex(mid_sprite, str(layers.get("mid", "res://assets/arenas/balen_abu_yard/bg_mid.png")), 4, Vector2(WORLD_CENTER_X, 455.0))
	_apply_layer_tex(crowd_sprite, str(layers.get("crowd_atlas", "res://assets/arenas/balen_abu_yard/crowd_strip.png")), 6, Vector2(WORLD_CENTER_X + 572.0, 546.0))
	crowd_sprite.region_enabled = true
	crowd_sprite.region_rect = Rect2(0.0, 0.0, 256.0, 128.0)
	_apply_layer_tex(floor_sprite, str(layers.get("floor", "res://assets/arenas/balen_abu_yard/floor_bay.png")), 8, Vector2(WORLD_CENTER_X, GameProportions.FLOOR_Y + 70.0))
	_apply_layer_tex(fg_sprite, str(layers.get("fg_frame", "res://assets/arenas/balen_abu_yard/fg_bumper.png")), 40, Vector2(WORLD_CENTER_X, 360.0))


func _apply_layer_tex(sp: Sprite2D, res_path: String, z: int, pos: Vector2) -> void:
	if sp == null:
		return
	sp.z_as_relative = false
	sp.z_index = z
	sp.position = pos
	sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if ResourceLoader.exists(res_path):
		sp.texture = load(res_path) as Texture2D


func _setup_fighters() -> void:
	_mat_p1 = ShaderMaterial.new()
	_mat_p1.resource_local_to_scene = true
	_mat_p1.shader = LUT_SHADER
	_mat_p2 = ShaderMaterial.new()
	_mat_p2.resource_local_to_scene = true
	_mat_p2.shader = LUT_SHADER
	p1_sprite.material = _mat_p1
	p2_sprite.material = _mat_p2
	p1_sprite.z_as_relative = false
	p1_sprite.z_index = 20
	p2_sprite.z_as_relative = false
	p2_sprite.z_index = 21
	p1_sprite.region_enabled = true
	p2_sprite.region_enabled = true
	p1_sprite.scale = Vector2(float(GameProportions.FIGHTER_SCALE), float(GameProportions.FIGHTER_SCALE))
	p2_sprite.scale = Vector2(float(GameProportions.FIGHTER_SCALE), float(GameProportions.FIGHTER_SCALE))
	set_fighter_luts(p1_fighter_id, p2_fighter_id)


func set_fighter_luts(p1_id: String, p2_id: String) -> void:
	p1_fighter_id = p1_id
	p2_fighter_id = p2_id
	if _mat_p1 != null:
		_mat_p1.set_shader_parameter("palette_lut", RosterDB.get_fighter_lut(p1_id, false))
	if _mat_p2 != null:
		_mat_p2.set_shader_parameter("palette_lut", RosterDB.get_fighter_lut(p2_id, true))


func handle_sim_events(events: Array[Dictionary], sim: CombatSim) -> void:
	for ev: Dictionary in events:
		var et: int = int(ev.get("type", 0))
		var actor: int = int(ev.get("actor", 0))
		var txt: String = str(ev.get("text", ""))
		var f: CombatState.FighterState = sim.get_fighter(actor)
		var fpos: Vector2 = Vector2(WORLD_CENTER_X + float(f.x) / float(CombatState.FP), GameProportions.FLOOR_Y - float(f.y) / float(CombatState.FP) - 104.0)
		match et:
			CombatState.EVT_HIT:
				_trigger_flash(actor, Color.WHITE, 0.14)
				fx_layer.spawn_spark(fpos, Color(1.0, 0.85, 0.45))
				camera.trigger_shake(5.0, float(f.facing) * -1.0, 0.12, 18)
				AudioManager.play_sfx("hit_mid_1" if int(ev.get("value", 0)) < 90000 else "hit_heavy_1")
			CombatState.EVT_COUNTER:
				_trigger_flash(actor, Color(1.0, 0.86, 0.30), 0.18)
				fx_layer.spawn_spark(fpos, Color(1.0, 0.72, 0.22))
				camera.trigger_shake(8.0, float(f.facing) * -1.0, 0.16, 28)
				_show_callout("COUNTER!", fpos + Vector2(0.0, -40.0), Color(1.0, 0.82, 0.28))
				AudioManager.play_sfx("hit_counter")
			CombatState.EVT_BLOCK:
				_trigger_flash(actor, Color(0.55, 0.82, 1.0), 0.08)
				fx_layer.spawn_spark(fpos, Color(0.55, 0.85, 1.0))
				AudioManager.play_sfx("block_heavy" if int(ev.get("value", 0)) > 16000 else "block_light")
			CombatState.EVT_PARRY:
				_trigger_flash(actor, Color(0.95, 0.90, 0.45), 0.18)
				fx_layer.spawn_spark(fpos, Color(0.95, 0.95, 0.55))
				camera.trigger_shake(4.0, 1.0, 0.12, 22)
				_show_callout("PARRY!", fpos + Vector2(0.0, -40.0), Color(0.95, 0.92, 0.48))
				AudioManager.play_sfx("parry_reversal")
			CombatState.EVT_GUARD_BREAK:
				_trigger_flash(actor, Color(0.96, 0.22, 0.78), 0.28)
				fx_layer.spawn_spark(fpos, Color(0.98, 0.24, 0.82))
				camera.trigger_shake(10.0, -1.0, 0.22, 42)
				_show_callout("GUARD BREAK!", fpos + Vector2(0.0, -46.0), Color(0.98, 0.34, 0.86))
				AudioManager.play_sfx("guard_break")
			CombatState.EVT_THROW:
				camera.trigger_shake(7.0, 1.0, 0.16, 30)
				_show_callout(txt if not txt.is_empty() else "SLAM!", fpos + Vector2(0.0, -34.0), Color(0.98, 0.76, 0.38))
				AudioManager.play_sfx("body_slam")
			CombatState.EVT_THROW_TECH:
				_show_callout("TECH!", fpos + Vector2(0.0, -40.0), Color(0.65, 0.92, 0.98))
				AudioManager.play_sfx("throw_tech")
			CombatState.EVT_WALL_SPLAT:
				_wall_flash = 1.0
				_trigger_flash(actor, Color(0.98, 0.72, 0.28), 0.22)
				camera.trigger_shake(11.0, 1.0, 0.22, 38)
				_show_callout("WALL SPLAT!", fpos + Vector2(60.0, -48.0), Color(0.98, 0.74, 0.32))
				AudioManager.play_sfx("wall_splat")
			CombatState.EVT_CROWD_SHOVE:
				_crowd_flash = 1.0
				_trigger_flash(actor, Color(0.96, 0.45, 0.28), 0.22)
				camera.trigger_shake(10.0, -1.0, 0.22, 34)
				_show_callout("CROWD SHOVE!", fpos + Vector2(-60.0, -48.0), Color(0.98, 0.56, 0.34))
				AudioManager.play_sfx("crowd_shove")
			CombatState.EVT_GUARD_CANCEL:
				_trigger_flash(actor, Color(0.95, 0.86, 0.42), 0.18)
				_show_callout("GUARD CANCEL!", fpos + Vector2(0.0, -46.0), Color(0.98, 0.90, 0.48))
				AudioManager.play_sfx("crowd_shove")
			CombatState.EVT_BACKDASH:
				AudioManager.play_sfx("backdash_scuff")
			CombatState.EVT_WHIFF:
				AudioManager.play_sfx("whiff_light")
			CombatState.EVT_FINISHER_FLASH:
				_super_flash_dim = 1.0
				_trigger_flash(actor, Color(1.0, 0.86, 0.40), 0.30)
				camera.trigger_zoom_pulse(1.16, 0.45)
				_show_callout(txt if not txt.is_empty() else "FINISHER!", Vector2(WORLD_CENTER_X, 260.0), Color(1.0, 0.82, 0.32))
				AudioManager.play_sfx("match_bell")
			CombatState.EVT_FINISHER_BEAT:
				var zm: float = float(ev.get("value", 1160)) / 1000.0
				var sk: float = float(ev.get("extra", 6))
				camera.trigger_zoom_pulse(zm, 0.28)
				camera.trigger_shake(sk, 1.0, 0.18, 30)
				if not txt.is_empty():
					AudioManager.play_sfx(txt)
			CombatState.EVT_EXECUTE:
				camera.trigger_zoom_pulse(ArenaCamera.ZOOM_EXECUTE, 0.70)
				camera.trigger_shake(14.0, 1.0, 0.32, 60)
				_show_callout("EXECUTE!", Vector2(WORLD_CENTER_X, 230.0), Color(1.0, 0.30, 0.24))
				AudioManager.play_sfx("ko_drop")
			CombatState.EVT_KO:
				camera.trigger_zoom_pulse(1.24, 0.65)
				camera.trigger_shake(12.0, 1.0, 0.28, 55)
				_show_callout("KO!", Vector2(WORLD_CENTER_X, 250.0), Color(1.0, 0.36, 0.26))
				AudioManager.play_sfx("ko_drop")


func _trigger_flash(actor: int, col: Color, strength: float) -> void:
	if actor == 0:
		_p1_flash = 1.0
		_p1_flash_col = col
	else:
		_p2_flash = 1.0
		_p2_flash_col = col
	if strength > 0.20:
		_super_flash_dim = maxf(_super_flash_dim, 0.25)


func _show_callout(msg: String, pos: Vector2, col: Color) -> void:
	callout_label.text = msg
	callout_label.add_theme_color_override("font_color", col)
	callout_label.position = Vector2(clampf(pos.x - 140.0, 80.0, 920.0), clampf(pos.y, 120.0, 420.0))
	callout_label.size = Vector2(280.0, 48.0)
	callout_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	callout_label.visible = true
	_callout_timer = 0.72


func sync_from_sim(sim: CombatSim, delta: float) -> void:
	if sim == null:
		return
	camera.update_from_sim(sim, delta)

	# Decay visual flashes
	_p1_flash = maxf(0.0, _p1_flash - delta * 6.5)
	_p2_flash = maxf(0.0, _p2_flash - delta * 6.5)
	_wall_flash = maxf(0.0, _wall_flash - delta * 3.0)
	_crowd_flash = maxf(0.0, _crowd_flash - delta * 3.0)
	_super_flash_dim = maxf(0.0, _super_flash_dim - delta * 2.2)
	if sim.super_flash_frames > 0:
		_super_flash_dim = 1.0

	if _callout_timer > 0.0:
		_callout_timer -= delta
		if _callout_timer <= 0.0:
			callout_label.visible = false

	# Animate crowd silhouette strip (4 frames)
	_crowd_anim_time += delta
	if _crowd_anim_time >= 0.22:
		_crowd_anim_time = 0.0
		_crowd_frame = (_crowd_frame + 1) % 4
		crowd_sprite.region_rect = Rect2(float(_crowd_frame * 256), 0.0, 256.0, 128.0)
	crowd_sprite.modulate = Color(1.0, 0.75, 0.65, 1.0) if sim.crowd_cooldown_frames > 0 else Color.WHITE

	# Sync fighters (exact 2x scale, grounded strictly on FLOOR_Y=610)
	_sync_fighter_sprite(0, p1_sprite, _mat_p1, sim.p1, sim, _p1_flash, _p1_flash_col)
	_sync_fighter_sprite(1, p2_sprite, _mat_p2, sim.p2, sim, _p2_flash, _p2_flash_col)

	fx_layer.sim_ref = sim
	fx_layer.show_boxes = show_boxes
	fx_layer.show_ash = (AdaptivePerfManager.current_tier != AdaptivePerfManager.TIER_LOW)
	fx_layer.wall_flash = _wall_flash
	fx_layer.crowd_flash = _crowd_flash
	fx_layer.crowd_cd_ratio = float(sim.crowd_cooldown_frames) / float(CombatState.CROWD_COOLDOWN_FRAMES)
	fx_layer.super_flash_dim = _super_flash_dim
	fx_layer.tick(delta)


func _sync_fighter_sprite(actor: int, sp: Sprite2D, mat: ShaderMaterial, f: CombatState.FighterState, sim: CombatSim, flash_amt: float, flash_col: Color) -> void:
	var wx: float = WORLD_CENTER_X + float(f.x) / float(CombatState.FP)
	var wy: float = GameProportions.FLOOR_Y - float(f.y) / float(CombatState.FP)
	var heavy: bool = f.state in [CombatState.STATE_GUARD_BREAK, CombatState.STATE_WALL_SPLAT, CombatState.STATE_FINISHER_CINEMATIC]
	var jitter: Vector2 = camera.get_defender_jitter(actor, sim, heavy)
	sp.position = Vector2(wx, wy + FOOT_OFFSET_Y) + jitter
	sp.flip_h = (f.facing < 0)

	# Pose feedback until M3 animation sheets arrive
	var scale_x: float = float(GameProportions.FIGHTER_SCALE)
	var scale_y: float = float(GameProportions.FIGHTER_SCALE)
	var rot_deg: float = 0.0
	var tex: Texture2D = IDLE_TEX
	var clip_key: String = "idle"
	var frame_idx: int = (sim.frame_num / 10) % 4

	match f.state:
		CombatState.STATE_WALK_FWD, CombatState.STATE_WALK_BACK:
			tex = WALK_TEX; clip_key = "walk"; frame_idx = (sim.frame_num / 7) % 4
		CombatState.STATE_DASH_FWD:
			tex = WALK_TEX; clip_key = "walk"; frame_idx = 2; rot_deg = float(f.facing) * 8.0
		CombatState.STATE_BACKDASH:
			tex = WALK_TEX; clip_key = "walk"; frame_idx = 1; rot_deg = float(f.facing) * -9.0
		CombatState.STATE_CROUCH:
			scale_y = float(GameProportions.FIGHTER_SCALE) * 0.72; sp.position.y += 28.0
		CombatState.STATE_ATTACK, CombatState.STATE_FINISHER_START, CombatState.STATE_FINISHER_CINEMATIC, CombatState.STATE_GUARD_CANCEL:
			tex = STRIKE_TEX; clip_key = "strike_5L"
			frame_idx = clampi(f.move_frame / 3, 0, 3)
			if f.state == CombatState.STATE_FINISHER_CINEMATIC:
				scale_x = float(GameProportions.FIGHTER_SCALE) * 1.08
				scale_y = float(GameProportions.FIGHTER_SCALE) * 1.08
		CombatState.STATE_HITSTUN, CombatState.STATE_WALL_SPLAT, CombatState.STATE_CROWD_SHOVED:
			rot_deg = float(f.facing) * -14.0
		CombatState.STATE_BLOCKSTUN:
			scale_x = float(GameProportions.FIGHTER_SCALE) * 0.94; rot_deg = float(f.facing) * -6.0
		CombatState.STATE_GUARD_BREAK:
			rot_deg = float(f.facing) * -22.0
		CombatState.STATE_KNOCKDOWN, CombatState.STATE_KO:
			rot_deg = float(f.facing) * -82.0; sp.position.y += 66.0

	sp.texture = tex
	sp.scale = Vector2(scale_x, scale_y)
	sp.rotation_degrees = rot_deg
	var regs: Array = _regions.get(clip_key, []) as Array
	if not regs.is_empty():
		sp.region_rect = regs[frame_idx % regs.size()] as Rect2
	if mat != null:
		mat.set_shader_parameter("flash_amount", clampf(flash_amt, 0.0, 1.0))
		mat.set_shader_parameter("flash_color", flash_col)
