class_name SafeAreaMargin
extends MarginContainer

## Enforces safe cutout padding on mobile screens (pad_t >= 44px).

@export var min_top_px: float = GameProportions.SAFE_TOP_MIN_PX
@export var side_pad_px: float = 20.0
@export var bottom_pad_px: float = 16.0


func _ready() -> void:
	apply_safe_area()


func apply_safe_area() -> void:
	var pad_t: float = maxf(min_top_px, GameProportions.SAFE_TOP_MIN_PX)
	var pad_l: float = side_pad_px
	var pad_r: float = side_pad_px
	var pad_b: float = bottom_pad_px

	if OS.has_feature("mobile"):
		var safe: Rect2i = DisplayServer.get_display_safe_area()
		var win_size: Vector2i = DisplayServer.window_get_size()
		if win_size.y > 0 and safe.size.y > 0:
			var scale_y: float = float(GameProportions.VIEWPORT_H) / float(win_size.y)
			var top_inset: float = float(safe.position.y) * scale_y
			pad_t = maxf(pad_t, top_inset)
			var right_inset: float = float(win_size.x - (safe.position.x + safe.size.x)) * (float(GameProportions.VIEWPORT_W) / maxf(1.0, float(win_size.x)))
			pad_r = maxf(pad_r, right_inset)
			var left_inset: float = float(safe.position.x) * (float(GameProportions.VIEWPORT_W) / maxf(1.0, float(win_size.x)))
			pad_l = maxf(pad_l, left_inset)

	add_theme_constant_override("margin_top", int(ceilf(pad_t)))
	add_theme_constant_override("margin_left", int(ceilf(pad_l)))
	add_theme_constant_override("margin_right", int(ceilf(pad_r)))
	add_theme_constant_override("margin_bottom", int(ceilf(pad_b)))

	if is_inside_tree():
		var overlay: Node = get_node_or_null("/root/PerfOverlay")
		if overlay != null and overlay.has_method("apply_safe_area"):
			overlay.apply_safe_area(pad_t, pad_r)


func get_top_margin_px() -> int:
	return get_theme_constant("margin_top")
