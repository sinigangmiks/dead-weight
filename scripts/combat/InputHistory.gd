class_name InputHistory
extends Control

## 8-entry rolling Practice Lab input history panel (single _draw() call).

const MAX_ENTRIES: int = 8

var _entries: Array[Dictionary] = [] # {mask, frames}


func _init() -> void:
	custom_minimum_size = Vector2(150.0, 200.0)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func clear_history() -> void:
	_entries.clear()
	queue_redraw()


func push_mask(mask: int) -> void:
	var clean: int = mask & CombatState.MASK_ALL_BITS
	if not _entries.is_empty() and int(_entries[0]["mask"]) == clean:
		_entries[0]["frames"] = mini(99, int(_entries[0]["frames"]) + 1)
	else:
		_entries.push_front({"mask": clean, "frames": 1})
		if _entries.size() > MAX_ENTRIES:
			_entries.pop_back()
	queue_redraw()


func get_entry_count() -> int:
	return _entries.size()


func _format_mask(mask: int) -> String:
	var dir_s: String = "N"
	var u: bool = (mask & CombatState.BIT_UP) != 0
	var d: bool = (mask & CombatState.BIT_DOWN) != 0
	var l: bool = (mask & CombatState.BIT_LEFT) != 0
	var r: bool = (mask & CombatState.BIT_RIGHT) != 0
	if d and l: dir_s = "DL"
	elif d and r: dir_s = "DR"
	elif u and l: dir_s = "UL"
	elif u and r: dir_s = "UR"
	elif d: dir_s = "D"
	elif u: dir_s = "U"
	elif l: dir_s = "L"
	elif r: dir_s = "R"
	var btns: Array[String] = []
	if (mask & CombatState.BIT_L) != 0: btns.append("L")
	if (mask & CombatState.BIT_K) != 0: btns.append("K")
	if (mask & CombatState.BIT_H) != 0: btns.append("H")
	if (mask & CombatState.BIT_G) != 0: btns.append("G")
	if (mask & CombatState.BIT_FINISHER) != 0: btns.append("FIN")
	return dir_s if btns.is_empty() else ("%s+%s" % [dir_s, "/".join(btns)])


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.06, 0.08, 0.72), true)
	var font: Font = get_theme_font("font")
	if font == null:
		return
	draw_string(font, Vector2(8.0, 16.0), "INPUTS (8)", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.92, 0.74, 0.36, 1.0))
	for i: int in range(_entries.size()):
		var e: Dictionary = _entries[i]
		var line: String = "%02df  %s" % [int(e["frames"]), _format_mask(int(e["mask"]))]
		draw_string(font, Vector2(8.0, 38.0 + float(i) * 20.0), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.94, 0.92, 0.86, 0.95))
