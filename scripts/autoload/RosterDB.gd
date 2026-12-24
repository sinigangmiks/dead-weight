extends Node

## Loads and validates core JSON databases, builds cached 17x1 LUT textures
## (with P2 Cyan/Ice mirrors), and resolves Rival VS quotes.

var fighters: Array[Dictionary] = []
var fighters_by_id: Dictionary = {}
var ledger_files: Dictionary = {}
var perks: Dictionary = {}
var progression: Dictionary = {}
var ultimates: Dictionary = {}

var _lut_cache_p1: Dictionary = {}
var _lut_cache_p2: Dictionary = {}


func _ready() -> void:
	load_all_databases()


func load_all_databases() -> void:
	fighters.clear()
	fighters_by_id.clear()
	_lut_cache_p1.clear()
	_lut_cache_p2.clear()

	var roster_data: Dictionary = _load_json_dict("res://data/roster.json")
	var raw_fighters: Variant = roster_data.get("fighters", [])
	if raw_fighters is Array:
		for item: Variant in raw_fighters:
			if item is Dictionary:
				var f: Dictionary = item as Dictionary
				var fid: String = str(f.get("id", ""))
				if not fid.is_empty():
					fighters.append(f)
					fighters_by_id[fid] = f

	ledger_files = _load_json_dict("res://data/ledger_files.json")
	perks = _load_json_dict("res://data/perks.json")
	progression = _load_json_dict("res://data/progression.json")
	ultimates = _load_json_dict("res://data/ultimates.json")


func _load_json_dict(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var txt: String = FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(txt)
	if parsed is Dictionary:
		return parsed as Dictionary
	return {}


func get_fighters() -> Array[Dictionary]:
	return fighters


func get_fighter(fighter_id: String) -> Dictionary:
	if fighters_by_id.has(fighter_id):
		return fighters_by_id[fighter_id] as Dictionary
	return {}


func get_vs_quote(attacker_id: String, defender_id: String) -> String:
	var f: Dictionary = get_fighter(attacker_id)
	if f.is_empty():
		return ""
	var rivals: Variant = f.get("rival_vs_quotes", {})
	if rivals is Dictionary and (rivals as Dictionary).has(defender_id):
		return str((rivals as Dictionary)[defender_id])
	return str(f.get("default_vs_quote", ""))


func get_fighter_lut(fighter_id: String, is_p2: bool = false) -> ImageTexture:
	var cache: Dictionary = _lut_cache_p2 if is_p2 else _lut_cache_p1
	if cache.has(fighter_id):
		return cache[fighter_id] as ImageTexture
	var f: Dictionary = get_fighter(fighter_id)
	var hex_list: Variant = f.get("palette_17_hex", [])
	var tex: ImageTexture = _build_lut_texture(hex_list, is_p2)
	cache[fighter_id] = tex
	return tex


func _is_cool_accent(c: Color) -> bool:
	return (c.b - c.r) > 0.10 or ((c.g - c.r) > 0.18 and c.b > 0.35)


func _build_lut_texture(hex_list: Variant, is_p2: bool) -> ImageTexture:
	var img: Image = Image.create(GameProportions.LUT_ENTRY_COUNT, 1, false, Image.FORMAT_RGBA8)
	var arr: Array = hex_list as Array if hex_list is Array else []
	var accent_is_cool: bool = false
	if is_p2 and arr.size() > 15:
		var accent_mid: Color = Color.from_string(str(arr[15]), Color.MAGENTA)
		accent_is_cool = _is_cool_accent(accent_mid)
	for i: int in range(GameProportions.LUT_ENTRY_COUNT):
		var c: Color = Color(0.0, 0.0, 0.0, 0.0)
		if i == 0:
			c = Color(0.0, 0.0, 0.0, 0.0)
		elif i < arr.size():
			c = Color.from_string(str(arr[i]), Color.MAGENTA)
			c.a = 1.0
		if is_p2 and i > 0:
			if accent_is_cool:
				# P1 already wears cool blue/cyan/teal -> shift P2 mirror to warm Amber/Crimson.
				if i == 14:
					c = Color(0.561, 0.149, 0.102, 1.0)
				elif i == 15:
					c = Color(0.851, 0.306, 0.157, 1.0)
				elif i == 16:
					c = Color(0.961, 0.643, 0.259, 1.0)
				elif i >= 5 and i <= 7:
					c = Color(clampf(c.r * 1.22 + 0.08, 0.0, 1.0), clampf(c.g * 0.96, 0.0, 1.0), c.b * 0.80, 1.0)
			else:
				# Default P2 mirror accent: high-readability Cyan/Ice.
				if i == 14:
					c = Color(0.094, 0.361, 0.447, 1.0)
				elif i == 15:
					c = Color(0.180, 0.690, 0.808, 1.0)
				elif i == 16:
					c = Color(0.573, 0.925, 0.988, 1.0)
				elif i >= 5 and i <= 7:
					c = Color(c.r * 0.85, clampf(c.g * 1.04, 0.0, 1.0), clampf(c.b * 1.18 + 0.055, 0.0, 1.0), 1.0)
		img.set_pixel(i, 0, c)
	return ImageTexture.create_from_image(img)
