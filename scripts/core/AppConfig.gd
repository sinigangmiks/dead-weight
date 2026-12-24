class_name AppConfig
extends RefCounted

## Single source of truth for DEAD WEIGHT build identity, version, and repo metadata.
## Synced with project.godot, export_presets.cfg, and release_android.yml.

const APP_TITLE: String = "DEAD WEIGHT"
const PACKAGE_ID: String = "com.xendo.deadweight"
const APP_VERSION: String = "0.2.1"
const VERSION_CODE: int = 201
const GODOT_VERSION_LOCK: String = "4.8-stable"

# Public GitHub repository queried by Updater.gd (M1+).
const GITHUB_OWNER: String = "sinigangmiks"
const GITHUB_REPO: String = "dead-weight"

const APK_PREFIX: String = "dead-weight"
const TARGET_FPS: int = 60
const SAVE_SCHEMA_VERSION: int = 1
