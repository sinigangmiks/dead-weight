class_name ArenaCamera
extends Camera2D

## 100% read-only combat camera. Never mutates CombatSim!
## Midpoint X clamped to [-220, +220], Y lift <= 48px, zoom 0.94..1.08 (1.32x Execute),
## defender-only hitstop jitter (±2px/±4px), directional shake scaled to 30% on reduced_screen_shake,
## optional mobile Input.vibrate_handheld().

const CENTER_X: float = 640.0
const CENTER_Y: float = 360.0
const MAX_OFFSET_X: float = 220.0
const MAX_LIFT_Y: float = 48.0
const ZOOM_MIN: float = 0.94
const ZOOM_MAX: float = 1.08
const ZOOM_EXECUTE: float = 1.32

var _shake_amp: float = 0.0
var _shake_dir: Vector2 = Vector2.RIGHT
var _shake_time: float = 0.0
var _shake_dur: float = 0.16
var _target_zoom: float = 1.0
var _cur_zoom: float = 1.0
var _zoom_hold_timer: float = 0.0
var _jitter_phase: int = 0


func _ready() -> void:
	position = Vector2(CENTER_X, CENTER_Y)
	zoom = Vector2.ONE
	enabled = true


func trigger_shake(strength_px: float, dir_x: float = 1.0, duration_sec: float = 0.16, haptic_ms: int = 0) -> void:
	var scale: float = 0.30 if SettingsManager.reduced_screen_shake else 1.0
	_shake_amp = maxf(_shake_amp, strength_px * scale)
	_shake_dir = Vector2(signf(dir_x) if absf(dir_x) > 0.01 else 1.0, 0.25).normalized()
	_shake_dur = maxf(0.06, duration_sec)
	_shake_time = _shake_dur
	if haptic_ms > 0 and SettingsManager.micro_haptics and OS.has_feature("mobile"):
		Input.vibrate_handheld(haptic_ms)


func trigger_zoom_pulse(target_z: float, hold_sec: float = 0.35) -> void:
	_target_zoom = clampf(target_z, ZOOM_MIN, ZOOM_EXECUTE)
	_zoom_hold_timer = maxf(_zoom_hold_timer, hold_sec)


func get_defender_jitter(actor_idx: int, sim: CombatSim, heavy: bool = false) -> Vector2:
	if sim == null or sim.hitstop_frames <= 0 or sim.hitstop_owner != actor_idx:
		return Vector2.ZERO
	var mag: float = 4.0 if heavy else 2.0
	var sign_v: float = 1.0 if ((_jitter_phase & 1) == 0) else -1.0
	return Vector2(mag * sign_v, 0.0)


func update_from_sim(sim: CombatSim, delta: float) -> void:
	if sim == null:
		return
	_jitter_phase += 1
	var p1x: float = float(sim.p1.x) / float(CombatState.FP)
	var p2x: float = float(sim.p2.x) / float(CombatState.FP)
	var p1y: float = float(sim.p1.y) / float(CombatState.FP)
	var p2y: float = float(sim.p2.y) / float(CombatState.FP)

	var mid_x: float = clampf((p1x + p2x) * 0.5, -MAX_OFFSET_X, MAX_OFFSET_X)
	var lift_y: float = clampf(maxf(p1y, p2y) * 0.32, 0.0, MAX_LIFT_Y)
	var sep_px: float = absf(p2x - p1x)

	if _zoom_hold_timer > 0.0:
		_zoom_hold_timer = maxf(0.0, _zoom_hold_timer - delta)
	else:
		# Closer fighters -> slightly tighter zoom (1.08), far apart -> wider (0.94)
		var t: float = clampf((sep_px - 180.0) / 520.0, 0.0, 1.0)
		_target_zoom = lerpf(ZOOM_MAX, ZOOM_MIN, t)

	_cur_zoom = lerpf(_cur_zoom, _target_zoom, clampf(delta * 8.5, 0.0, 1.0))
	zoom = Vector2(_cur_zoom, _cur_zoom)

	var shake_vec: Vector2 = Vector2.ZERO
	if _shake_time > 0.0:
		_shake_time = maxf(0.0, _shake_time - delta)
		var decay: float = _shake_time / _shake_dur
		var osc: float = 1.0 if ((_jitter_phase & 1) == 0) else -1.0
		shake_vec = _shake_dir * (_shake_amp * decay * osc)
		if _shake_time <= 0.0:
			_shake_amp = 0.0

	var target_pos: Vector2 = Vector2(CENTER_X + mid_x, CENTER_Y - lift_y) + shake_vec
	position = position.lerp(target_pos, clampf(delta * 14.0, 0.0, 1.0))
	if _shake_time > 0.0:
		position += shake_vec * 0.5
