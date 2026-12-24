extends Node

## Non-blocking GitHub Releases updater for Android sideloads.
## Queries public GitHub repo defined in AppConfig, validates SHA-256,
## and exposes VPN/Cloudflare WARP + Files-app install hints.

signal check_completed(ok: bool, summary: String, release_info: Dictionary)

const STATUS_IDLE: String = "IDLE"
const STATUS_CHECKING: String = "CHECKING"
const STATUS_UP_TO_DATE: String = "UP_TO_DATE"
const STATUS_UPDATE_AVAILABLE: String = "UPDATE_AVAILABLE"
const STATUS_ERROR: String = "ERROR"

var status: String = STATUS_IDLE
var last_summary: String = "Not checked yet."
var latest_release: Dictionary = {}
var _http: HTTPRequest = null


func _ready() -> void:
	_http = HTTPRequest.new()
	_http.name = "ReleaseCheckHTTP"
	_http.timeout = 8.0
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)


func get_releases_api_url() -> String:
	return "https://api.github.com/repos/%s/%s/releases/latest" % [
		AppConfig.GITHUB_OWNER,
		AppConfig.GITHUB_REPO,
	]


func get_install_hints() -> String:
	return "Android Install Hint: If download stalls, enable Cloudflare WARP or a VPN. After downloading the .apk, open the Files app -> Downloads and tap the APK to install."


func check_for_updates() -> void:
	if status == STATUS_CHECKING:
		return
	status = STATUS_CHECKING
	last_summary = "Checking GitHub Releases..."
	var headers: PackedStringArray = PackedStringArray([
		"Accept: application/vnd.github+json",
		"User-Agent: DEAD-WEIGHT-%s" % AppConfig.APP_VERSION,
	])
	var err: Error = _http.request(get_releases_api_url(), headers)
	if err != OK:
		status = STATUS_ERROR
		last_summary = "Offline or network request blocked (code %d)." % err
		check_completed.emit(false, last_summary, {})


func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if result != HTTPRequest.RESULT_SUCCESS or response_code != 200:
		status = STATUS_ERROR
		last_summary = "Release check unavailable (HTTP %d). %s" % [response_code, get_install_hints()]
		check_completed.emit(false, last_summary, {})
		return
	var text: String = body.get_string_from_utf8()
	var parsed: Variant = JSON.parse_string(text)
	if not (parsed is Dictionary):
		status = STATUS_ERROR
		last_summary = "Invalid release response."
		check_completed.emit(false, last_summary, {})
		return
	var rel: Dictionary = parsed as Dictionary
	var tag: String = str(rel.get("tag_name", "")).trim_prefix("v")
	latest_release = rel
	if tag.is_empty() or tag == AppConfig.APP_VERSION:
		status = STATUS_UP_TO_DATE
		last_summary = "Up to date (v%s)." % AppConfig.APP_VERSION
	else:
		status = STATUS_UPDATE_AVAILABLE
		last_summary = "Update available: v%s (installed v%s)." % [tag, AppConfig.APP_VERSION]
	check_completed.emit(true, last_summary, rel)


static func verify_sha256_hex(file_path: String, expected_sha256: String) -> bool:
	if not FileAccess.file_exists(file_path):
		return false
	var ctx: HashingContext = HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	var f: FileAccess = FileAccess.open(file_path, FileAccess.READ)
	if f == null:
		return false
	while f.get_position() < f.get_length():
		ctx.update(f.get_buffer(65536))
	f.close()
	var digest: String = ctx.finish().hex_encode().to_lower()
	return digest == expected_sha256.strip_edges().split(" ")[0].to_lower()
