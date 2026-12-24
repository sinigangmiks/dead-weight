extends CanvasLayer

## Smart loading screen transition manager (BOOT, VS_MATCH, PRACTICE, LOCKER, REMATCH_WIPE, POST_MATCH).
## Guarantees MOUSE_FILTER_IGNORE on fade-out so UI buttons are never locked.

signal transition_started(mode: String, target_path: String)
signal transition_finished(mode: String, target_path: String)

const MODE_BOOT: String = "BOOT"
const MODE_VS_MATCH: String = "VS_MATCH"
const MODE_PRACTICE: String = "PRACTICE"
const MODE_LOCKER: String = "LOCKER"
const MODE_REMATCH_WIPE: String = "REMATCH_WIPE"
const MODE_POST_MATCH: String = "POST_MATCH"

const MODE_BACKDROPS: Dictionary = {
	MODE_BOOT: "res://assets/loading/boot_yard.webp",
	MODE_VS_MATCH: "res://assets/loading/vs_concrete.webp",
	MODE_PRACTICE: "res://assets/loading/practice_lab.webp",
	MODE_LOCKER: "res://assets/loading/locker_bay.webp",
	MODE_REMATCH_WIPE: "res://assets/loading/vs_concrete.webp",
	MODE_POST_MATCH: "res://assets/loading/boot_yard.webp",
}

var _root: Control = null
var _backdrop: TextureRect = null
var _dimmer: ColorRect = null
var _status_label: Label = null
var _is_transitioning: bool = false
var _lan_barrier_ready: bool = true


func _ready() -> void:
	layer = 110
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build_ui()


func _build_ui() -> void:
	_root = Control.new()
	_root.name = "TransitionRoot"
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.modulate.a = 0.0
	_root.visible = false
	add_child(_root)

	_dimmer = ColorRect.new()
	_dimmer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_dimmer.color = Color(0.05, 0.06, 0.08, 1.0)
	_dimmer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_dimmer)

	_backdrop = TextureRect.new()
	_backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	_backdrop.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_backdrop.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_backdrop)

	_status_label = Label.new()
	_status_label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_status_label.offset_top = -72.0
	_status_label.offset_bottom = -28.0
	_status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status_label.add_theme_font_size_override("font_size", 18)
	_status_label.add_theme_color_override("font_color", Color(0.92, 0.72, 0.42, 1.0))
	_status_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_status_label)


func set_lan_barrier_ready(ready_state: bool) -> void:
	_lan_barrier_ready = ready_state


func is_transitioning() -> bool:
	return _is_transitioning


func get_overlay_mouse_filter() -> Control.MouseFilter:
	return _root.mouse_filter if _root != null else Control.MOUSE_FILTER_IGNORE


func transition_to(target_scene_path: String, mode: String = MODE_BOOT) -> void:
	if _is_transitioning:
		return
	_is_transitioning = true
	transition_started.emit(mode, target_scene_path)

	# Load backdrop for this transition mode only
	var card_path: String = str(MODE_BACKDROPS.get(mode, MODE_BACKDROPS[MODE_BOOT]))
	if ResourceLoader.exists(card_path):
		_backdrop.texture = load(card_path) as Texture2D
	else:
		_backdrop.texture = null

	_status_label.text = "LOADING // %s" % mode
	_root.visible = true
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.modulate.a = 1.0

	await get_tree().process_frame
	if ResourceLoader.exists(target_scene_path):
		get_tree().change_scene_to_file(target_scene_path)
	await get_tree().process_frame

	# Wait briefly if LAN ready barrier is held
	var wait_frames: int = 0
	while not _lan_barrier_ready and wait_frames < 120:
		wait_frames += 1
		await get_tree().process_frame

	# Immediate backdrop purge and fade-out with MOUSE_FILTER_IGNORE guaranteed
	_backdrop.texture = null
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tw: Tween = create_tween()
	tw.tween_property(_root, "modulate:a", 0.0, 0.22)
	await tw.finished
	_root.visible = false
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_is_transitioning = false
	transition_finished.emit(mode, target_scene_path)


static func freeze_subviewport(vp: SubViewport) -> void:
	if vp != null:
		vp.render_target_update_mode = SubViewport.UPDATE_ONCE
