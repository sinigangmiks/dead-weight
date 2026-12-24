class_name TouchLayoutEditor
extends Control

## Drag-and-drop editor for TouchControls normalized offsets & scale (>= 44px floor).

static var return_scene_path: String = "res://scenes/combat/CombatScene.tscn"

@onready var touch_preview: TouchControls = $TouchPreview
@onready var scale_label: Label = $SafeArea/TopBar/ScaleLabel
@onready var scale_down_btn: Button = $SafeArea/TopBar/ScaleDownButton
@onready var scale_up_btn: Button = $SafeArea/TopBar/ScaleUpButton
@onready var reset_btn: Button = $SafeArea/TopBar/ResetButton
@onready var save_btn: Button = $SafeArea/TopBar/SaveBackButton

var _dragging_target: String = "" # "dpad", "cluster", "finisher"
var _draft: Dictionary = {}


func _ready() -> void:
	touch_preview.input_enabled = false
	touch_preview.finisher_ready = true
	_draft = SettingsManager.touch_layout.duplicate(true)
	if not _draft.has("scale"):
		_draft["scale"] = 1.0
	if not _draft.has("dpad_x"):
		_draft["dpad_x"] = 0.135; _draft["dpad_y"] = 0.77
	if not _draft.has("cluster_x"):
		_draft["cluster_x"] = 0.865; _draft["cluster_y"] = 0.76
	if not _draft.has("finisher_x"):
		_draft["finisher_x"] = 0.755; _draft["finisher_y"] = 0.62
	_sync_preview()

	scale_down_btn.pressed.connect(func() -> void: _adjust_scale(-0.08))
	scale_up_btn.pressed.connect(func() -> void: _adjust_scale(0.08))
	reset_btn.pressed.connect(_on_reset)
	save_btn.pressed.connect(_on_save_back)


func _adjust_scale(delta: float) -> void:
	AudioManager.play_sfx("ui_tap")
	var min_scale: float = TouchControls.MIN_BTN_DIAMETER_PX / 62.0
	_draft["scale"] = clampf(float(_draft["scale"]) + delta, min_scale, 1.45)
	_sync_preview()


func _on_reset() -> void:
	AudioManager.play_sfx("ui_back")
	_draft = {
		"dpad_x": 0.135, "dpad_y": 0.77,
		"cluster_x": 0.865, "cluster_y": 0.76,
		"finisher_x": 0.755, "finisher_y": 0.62,
		"scale": 1.0,
	}
	_sync_preview()


func _on_save_back() -> void:
	AudioManager.play_sfx("ui_confirm")
	SettingsManager.set_value("touch_layout", _draft)
	var target: String = return_scene_path if ResourceLoader.exists(return_scene_path) else "res://scenes/combat/CombatScene.tscn"
	TransitionManager.transition_to(target, TransitionManager.MODE_PRACTICE)


func _sync_preview() -> void:
	touch_preview._dpad_norm = Vector2(float(_draft["dpad_x"]), float(_draft["dpad_y"]))
	touch_preview._cluster_norm = Vector2(float(_draft["cluster_x"]), float(_draft["cluster_y"]))
	touch_preview._finisher_norm = Vector2(float(_draft["finisher_x"]), float(_draft["finisher_y"]))
	touch_preview.set_control_scale(float(_draft["scale"]))
	scale_label.text = "SCALE %.2fx (%.0fpx)" % [touch_preview.get_control_scale(), touch_preview.get_button_diameter_px()]


func _gui_input(event: InputEvent) -> void:
	if size.x <= 1.0 or size.y <= 1.0:
		return
	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event as InputEventMouseButton
		if mb.pressed:
			_pick_target(mb.position)
		else:
			_dragging_target = ""
	elif event is InputEventMouseMotion and not _dragging_target.is_empty():
		_move_target((event as InputEventMouseMotion).position)
	elif event is InputEventScreenTouch:
		var st: InputEventScreenTouch = event as InputEventScreenTouch
		if st.pressed:
			_pick_target(st.position)
		else:
			_dragging_target = ""
	elif event is InputEventScreenDrag and not _dragging_target.is_empty():
		_move_target((event as InputEventScreenDrag).position)


func _pick_target(pos: Vector2) -> void:
	if pos.distance_to(touch_preview.get_dpad_center()) < 96.0:
		_dragging_target = "dpad"
	elif pos.distance_to(touch_preview.get_finisher_center()) < 54.0:
		_dragging_target = "finisher"
	elif pos.distance_to(touch_preview.get_cluster_center()) < 104.0:
		_dragging_target = "cluster"


func _move_target(pos: Vector2) -> void:
	var nx: float = pos.x / size.x
	var ny: float = pos.y / size.y
	match _dragging_target:
		"dpad":
			_draft["dpad_x"] = clampf(nx, 0.08, 0.42)
			_draft["dpad_y"] = clampf(ny, 0.35, 0.90)
		"cluster":
			_draft["cluster_x"] = clampf(nx, 0.58, 0.92)
			_draft["cluster_y"] = clampf(ny, 0.35, 0.90)
		"finisher":
			_draft["finisher_x"] = clampf(nx, 0.50, 0.90)
			_draft["finisher_y"] = clampf(ny, 0.25, 0.88)
	_sync_preview()
