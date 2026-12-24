extends Node

## Single-owner Mixtape deck + preloaded mono PCM WAV SFX pool.
## Includes 1-frame silent warmup tick on boot and Low-Pass muffled/open bus switching.

const SFX_DIR: String = "res://assets/audio/sfx"
const MANIFEST_PATH: String = "res://assets/music/albums/manifest.json"
const BUS_MUSIC: String = "Music"
const BUS_SFX: String = "SFX"
const SFX_VOICES: int = 6

# Explicit 30-cue list so Android exported PCKs preload every mono PCM WAV
# without relying on DirAccess returning unremapped *.wav filenames.
const SFX_CUES: Array[String] = [
	"whiff_light",
	"whiff_heavy",
	"hit_light_1",
	"hit_light_2",
	"hit_light_3",
	"hit_mid_1",
	"hit_mid_2",
	"hit_mid_3",
	"hit_heavy_1",
	"hit_heavy_2",
	"hit_heavy_3",
	"hit_counter",
	"block_light",
	"block_heavy",
	"guard_break",
	"parry_reversal",
	"backdash_scuff",
	"clinch_grab",
	"throw_tech",
	"body_slam",
	"wall_splat",
	"crowd_shove",
	"ko_drop",
	"ui_tap",
	"ui_confirm",
	"ui_back",
	"ui_error",
	"tape_insert",
	"tape_eject",
	"match_bell",
]

var _sfx_pool: Dictionary = {}
var _sfx_players: Array[AudioStreamPlayer] = []
var _sfx_voice_idx: int = 0
var _music_player: AudioStreamPlayer = null
var _music_tween: Tween = null
var _manifest_tracks: Array[Dictionary] = []
var _warmup_done: bool = false
var _current_track_id: String = ""
var _lowpass_idx: int = -1


func _ready() -> void:
	_ensure_buses()
	_preload_sfx_pool()
	_load_manifest()
	_music_player = AudioStreamPlayer.new()
	_music_player.name = "MixtapeDeck"
	_music_player.bus = BUS_MUSIC
	add_child(_music_player)

	for i: int in range(SFX_VOICES):
		var sp: AudioStreamPlayer = AudioStreamPlayer.new()
		sp.name = "SfxVoice_%d" % i
		sp.bus = BUS_SFX
		add_child(sp)
		_sfx_players.append(sp)

	SettingsManager.setting_changed.connect(_on_setting_changed)
	_apply_volumes()
	call_deferred("_run_silent_warmup")


func _ensure_buses() -> void:
	if AudioServer.get_bus_index(BUS_MUSIC) == -1:
		var idx: int = AudioServer.bus_count
		AudioServer.add_bus(idx)
		AudioServer.set_bus_name(idx, BUS_MUSIC)
		AudioServer.set_bus_send(idx, "Master")
		var lp: AudioEffectLowPassFilter = AudioEffectLowPassFilter.new()
		lp.cutoff_hz = 20000.0
		AudioServer.add_bus_effect(idx, lp)
		_lowpass_idx = 0
	else:
		var m_idx: int = AudioServer.get_bus_index(BUS_MUSIC)
		if AudioServer.get_bus_effect_count(m_idx) > 0:
			_lowpass_idx = 0
	if AudioServer.get_bus_index(BUS_SFX) == -1:
		var s_idx: int = AudioServer.bus_count
		AudioServer.add_bus(s_idx)
		AudioServer.set_bus_name(s_idx, BUS_SFX)
		AudioServer.set_bus_send(s_idx, "Master")


func _preload_sfx_pool() -> void:
	_sfx_pool.clear()
	for cue: String in SFX_CUES:
		var path: String = "%s/%s.wav" % [SFX_DIR, cue]
		if ResourceLoader.exists(path):
			var stream: Resource = load(path)
			if stream is AudioStreamWAV:
				_sfx_pool[cue] = stream


func _load_manifest() -> void:
	_manifest_tracks.clear()
	if not FileAccess.file_exists(MANIFEST_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST_PATH))
	if parsed is Dictionary:
		var raw_tracks: Variant = (parsed as Dictionary).get("tracks", [])
		if raw_tracks is Array:
			for t: Variant in raw_tracks:
				if t is Dictionary:
					_manifest_tracks.append(t as Dictionary)


func _run_silent_warmup() -> void:
	if _warmup_done or _sfx_players.is_empty() or _sfx_pool.is_empty():
		_warmup_done = true
		return
	var first_key: String = str(_sfx_pool.keys()[0])
	var sp: AudioStreamPlayer = _sfx_players[0]
	var prev_db: float = sp.volume_db
	sp.stream = _sfx_pool[first_key] as AudioStream
	sp.volume_db = -80.0
	sp.play()
	await get_tree().process_frame
	sp.stop()
	sp.volume_db = prev_db
	_warmup_done = true


func _on_setting_changed(key: String, _value: Variant) -> void:
	if key in ["master_vol", "music_vol", "sfx_vol"]:
		_apply_volumes()


func _apply_volumes() -> void:
	var master_idx: int = AudioServer.get_bus_index("Master")
	var music_idx: int = AudioServer.get_bus_index(BUS_MUSIC)
	var sfx_idx: int = AudioServer.get_bus_index(BUS_SFX)
	if master_idx >= 0:
		AudioServer.set_bus_volume_db(master_idx, linear_to_db(maxf(0.0001, SettingsManager.master_vol)))
	if music_idx >= 0:
		AudioServer.set_bus_volume_db(music_idx, linear_to_db(maxf(0.0001, SettingsManager.music_vol)))
	if sfx_idx >= 0:
		AudioServer.set_bus_volume_db(sfx_idx, linear_to_db(maxf(0.0001, SettingsManager.sfx_vol)))


func get_sfx_count() -> int:
	return _sfx_pool.size()


func get_track_count() -> int:
	return _manifest_tracks.size()


func get_tracks() -> Array[Dictionary]:
	return _manifest_tracks


func play_sfx(cue_id: String, pitch_scale: float = 1.0, volume_db: float = 0.0) -> void:
	if not _sfx_pool.has(cue_id) or _sfx_players.is_empty():
		return
	var sp: AudioStreamPlayer = _sfx_players[_sfx_voice_idx]
	_sfx_voice_idx = (_sfx_voice_idx + 1) % _sfx_players.size()
	sp.stream = _sfx_pool[cue_id] as AudioStream
	sp.pitch_scale = pitch_scale
	sp.volume_db = volume_db
	sp.play()


func set_music_muffled(muffled: bool) -> void:
	var music_idx: int = AudioServer.get_bus_index(BUS_MUSIC)
	if music_idx < 0 or _lowpass_idx < 0 or _lowpass_idx >= AudioServer.get_bus_effect_count(music_idx):
		return
	var fx: AudioEffect = AudioServer.get_bus_effect(music_idx, _lowpass_idx)
	if fx is AudioEffectLowPassFilter:
		(fx as AudioEffectLowPassFilter).cutoff_hz = 1200.0 if muffled else 20000.0


func stop_music() -> void:
	if _music_tween != null and _music_tween.is_valid():
		_music_tween.kill()
		_music_tween = null
	if _music_player != null:
		_music_player.stop()
	_current_track_id = ""


func play_track(track_id: String, use_preview_start: bool = false) -> bool:
	stop_music()
	for t: Dictionary in _manifest_tracks:
		if str(t.get("id", "")) == track_id:
			var path: String = str(t.get("path", ""))
			if not path.is_empty() and ResourceLoader.exists(path):
				var stream: Resource = load(path)
				if stream is AudioStream:
					_music_player.stream = stream as AudioStream
					var start_sec: float = float(t.get("preview_start_sec", 0.0)) if use_preview_start else 0.0
					_music_player.play(start_sec)
					_current_track_id = track_id
					return true
	return false
