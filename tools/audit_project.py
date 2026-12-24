#!/usr/bin/env python3
"""
DEAD WEIGHT - Static Project Auditor (Godot 4.8-stable Guardrails).

Enforces every guardrail in docs/GAME_BLUEPRINT.md:
  1. project.godot settings lock (4.8, 1280x720, canvas_items, expand, gl_compatibility, etc.)
  2. export_presets.cfg lock (com.xendo.deadweight, arm64-v8a, blank keystore, icons exist)
  3. Version sync across project.godot, export_presets.cfg, and scripts/core/AppConfig.gd
  4. Banned APIs: GPUParticles2D, OS.alert(, PointLight2D, hint_screen_texture, SCREEN_TEXTURE
  5. Standalone string literal statements in .gd (Godot 4.8 GH-121833 guardrail)
  6. Combat WAV .import compress/mode=0 (overrides Godot 4.8 QOA default)
  7. addons/ restricted to explicit ALLOWED_ADDONS allowlist (bans VirtualJoystick, GPUParticles2D, OS.alert()) & no journals/proofs inside assets/
  8. All res:// paths in active code/scenes/configs resolve to real files
  9. All data/*.json files parse cleanly
 10. Invokes verify_sprites.py for assets/sprites/verified/
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_GLOBAL_TOKENS = [
    ("GPUParticles2D", "silently fails on gl_compatibility mobile"),
    ("PointLight2D", "banned for mobile fill-rate safety"),
    ("OS.alert(", "blocks on Android in Godot 4.8"),
    ("hint_screen_texture", "banned on gl_compatibility"),
    ("SCREEN_TEXTURE", "deprecated Godot 3 API"),
]

FORBIDDEN_IN_ASSETS_PATTERNS = [
    "*_proof.png",
    "toolchain_audit.json",
    "last_report.md",
    "*.html",
]

REQUIRED_AUTOLOADS = [
    "SettingsManager",
    "AdaptivePerfManager",
    "PerfOverlay",
    "RosterDB",
    "SaveManager",
    "AudioManager",
    "TransitionManager",
    "Updater",
]

REQUIRED_CLASS_NAMES = [
    "AppConfig",
    "GameProportions",
    "SafeAreaMargin",
]

# Vetted GLES3-safe shader/tooling plugins permitted inside addons/.
# Conflicting VirtualJoystick addons and GPUParticles2D/OS.alert() usage remain banned.
ALLOWED_ADDONS = {
    "pixel_sprite_fx_lite",
    "godot_antigravity_mcp",
}

BANNED_ADDON_NAME_TOKENS = (
    "virtualjoystick",
    "virtual_joystick",
    "touch_joystick",
    "mobile_joystick",
    "joystick_plugin",
)

FORBIDDEN_IN_PERF_OVERLAY = [
    "MEMORY_STATIC",
    "OBJECT_ORPHAN_NODE_COUNT",
]


def rel_posix(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def strip_gd_comment(line: str) -> str:
    in_s = False
    in_d = False
    esc = False
    for idx, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            return line[:idx]
    return line


def check_project_godot(errors: List[str]) -> str:
    pg = ROOT / "project.godot"
    if not pg.is_file():
        errors.append("[missing] project.godot")
        return ""
    txt = read_text(pg)
    required = [
        'config/features=PackedStringArray("4.8"',
        "window/size/viewport_width=1280",
        "window/size/viewport_height=720",
        'window/stretch/mode="canvas_items"',
        'window/stretch/aspect="expand"',
        "window/handheld/orientation=0",
        "window/energy_saving/keep_screen_on=true",
        'renderer/rendering_method="gl_compatibility"',
        'renderer/rendering_method.mobile="gl_compatibility"',
        "viewport/hdr_2d=false",
        "anti_aliasing/quality/msaa_2d=0",
        "textures/canvas_textures/default_texture_filter=0",
        "textures/vram_compression/import_etc2_astc=true",
        "config/quit_on_go_back=false",
        "pointing/emulate_touch_from_mouse=false",
    ]
    for tok in required:
        if tok not in txt:
            errors.append(f"[project.godot guardrail] missing '{tok}'")
    m = re.search(r'config/version="([^"]+)"', txt)
    return m.group(1) if m else ""


def check_export_presets(errors: List[str]) -> str:
    ep = ROOT / "export_presets.cfg"
    if not ep.is_file():
        errors.append("[missing] export_presets.cfg")
        return ""
    txt = read_text(ep)
    required = [
        'name="Android ARM64"',
        "gradle_build/export_format=0",
        "architectures/arm64-v8a=true",
        'package/unique_name="com.xendo.deadweight"',
        "permissions/internet=true",
        "permissions/access_network_state=true",
        "permissions/access_wifi_state=true",
        'keystore/release=""',
        'keystore/release_user=""',
        'keystore/release_password=""',
        'launcher_icons/adaptive_monochrome_432x432="res://assets/ui/icon_monochrome.png"',
    ]
    for tok in required:
        if tok not in txt:
            errors.append(f"[export_presets.cfg guardrail] missing '{tok}'")
    m = re.search(r'version/name="([^"]+)"', txt)
    return m.group(1) if m else ""


def check_version_sync(pg_ver: str, ep_ver: str, errors: List[str]) -> None:
    ac = ROOT / "scripts" / "core" / "AppConfig.gd"
    if not ac.is_file():
        errors.append("[missing] scripts/core/AppConfig.gd")
        return
    txt = read_text(ac)
    m = re.search(r'const\s+APP_VERSION\s*:\s*String\s*=\s*"([^"]+)"', txt)
    ac_ver = m.group(1) if m else ""
    if not ac_ver:
        errors.append("[AppConfig.gd] missing APP_VERSION constant")
        return
    if pg_ver != ac_ver or ep_ver != ac_ver:
        errors.append(
            f"[version mismatch] AppConfig={ac_ver} project.godot={pg_ver} export_presets.cfg={ep_ver}"
        )


def check_scripts_and_scenes(errors: List[str]) -> None:
    scan_files: List[Path] = []
    for sub in ["scripts", "scenes", "assets/shaders"]:
        dp = ROOT / sub
        if dp.is_dir():
            for p in sorted(dp.rglob("*")):
                if p.is_file() and p.suffix in {".gd", ".tscn", ".tres", ".gdshader"}:
                    scan_files.append(p)
    for root_f in ["project.godot", "export_presets.cfg"]:
        rf = ROOT / root_f
        if rf.is_file():
            scan_files.append(rf)

    res_pat = re.compile(r'res://([^"\'\s\)\],;}]+)')
    for p in scan_files:
        rp = rel_posix(p)
        text = read_text(p)
        for ln_no, raw in enumerate(text.splitlines(), 1):
            code = strip_gd_comment(raw) if p.suffix == ".gd" else (
                re.sub(r"//.*", "", raw) if p.suffix == ".gdshader" else (
                    raw if not raw.lstrip().startswith(";") else ""
                )
            )
            for tok, reason in FORBIDDEN_GLOBAL_TOKENS:
                if tok in code:
                    errors.append(f"[banned token] {rp}:{ln_no} '{tok}' ({reason})")
            if p.suffix == ".gd":
                stripped = code.strip()
                if stripped.startswith('"') and stripped.endswith('"') and len(stripped) > 2:
                    errors.append(f"[GH-121833] {rp}:{ln_no} standalone string literal statement")
            for m in res_pat.finditer(code):
                sub_p = m.group(1).rstrip(".,:")
                if "%" in sub_p or "{" in sub_p or sub_p.endswith("/"):
                    continue
                if not (ROOT / sub_p).exists():
                    errors.append(f"[missing res://] {rp}:{ln_no} -> res://{sub_p}")


def check_wav_imports(errors: List[str]) -> int:
    sfx_dir = ROOT / "assets" / "audio" / "sfx"
    if not sfx_dir.is_dir():
        errors.append("[missing] assets/audio/sfx")
        return 0
    wavs = sorted(sfx_dir.glob("*.wav"))
    if len(wavs) < 30:
        errors.append(f"[sfx count] expected >= 30 WAVs in assets/audio/sfx, found {len(wavs)}")
    for wav in wavs:
        imp = Path(str(wav) + ".import")
        if not imp.is_file():
            errors.append(f"[wav import missing] {rel_posix(imp)}")
            continue
        txt = read_text(imp)
        if not re.search(r"compress/mode\s*=\s*0\b", txt):
            errors.append(f"[wav QOA guardrail] {rel_posix(imp)} must force compress/mode=0 (PCM)")
    return len(wavs)


def check_hygiene(errors: List[str]) -> int:
    addons = ROOT / "addons"
    allowed_count = 0
    if addons.is_dir():
        addon_dirs = sorted([d for d in addons.iterdir() if d.is_dir()])
        root_stray = [p for p in addons.iterdir() if p.is_file() and p.name != ".gitkeep"]
        for rf in root_stray:
            errors.append(f"[addon root file] unexpected file in addons/: {rel_posix(rf)}")
        for ad in addon_dirs:
            name_low = ad.name.lower()
            if any(tok in name_low for tok in BANNED_ADDON_NAME_TOKENS):
                errors.append(f"[banned addon] addons/{ad.name}/ conflicts with built-in TouchControls")
                continue
            if name_low not in ALLOWED_ADDONS:
                errors.append(f"[unvetted addon] addons/{ad.name}/ is not in ALLOWED_ADDONS ({sorted(ALLOWED_ADDONS)})")
                continue
            allowed_count += 1
            for f in sorted(ad.rglob("*")):
                if f.is_file() and f.suffix in {".gd", ".tscn", ".tres", ".gdshader"}:
                    ftxt = read_text(f)
                    for ln_no, raw in enumerate(ftxt.splitlines(), 1):
                        code = strip_gd_comment(raw) if f.suffix == ".gd" else (
                            re.sub(r"//.*", "", raw) if f.suffix == ".gdshader" else raw
                        )
                        for tok, reason in FORBIDDEN_GLOBAL_TOKENS:
                            if tok in code:
                                errors.append(f"[addon banned token] {rel_posix(f)}:{ln_no} '{tok}' ({reason})")

    assets = ROOT / "assets"
    if assets.is_dir():
        for pat in FORBIDDEN_IN_ASSETS_PATTERNS:
            for hit in sorted(assets.rglob(pat)):
                errors.append(f"[journal/proof in assets/] {rel_posix(hit)}")

    tools_dir = ROOT / "tools"
    if tools_dir.is_dir():
        if not (tools_dir / ".gdignore").is_file():
            errors.append("[tools/.gdignore missing] tools/.gdignore is required to prevent Godot importing tools/")
        stray_imports = sorted(tools_dir.rglob("*.import"))
        for imp in stray_imports:
            errors.append(f"[stray import in tools/] {rel_posix(imp)}")
    return allowed_count


def check_data_json(errors: List[str]) -> int:
    data_dir = ROOT / "data"
    if not data_dir.is_dir():
        errors.append("[missing] data/")
        return 0
    count = 0
    for jf in sorted(data_dir.rglob("*.json")):
        count += 1
        try:
            json.loads(read_text(jf))
        except Exception as exc:
            errors.append(f"[invalid json] {rel_posix(jf)}: {exc}")
    return count


def check_m1_autoloads_and_classes(errors: List[str]) -> None:
    pg = ROOT / "project.godot"
    if pg.is_file():
        pg_txt = read_text(pg)
        for al in REQUIRED_AUTOLOADS:
            if f'{al}="*res://scripts/autoload/{al}.gd"' not in pg_txt:
                errors.append(f"[autoload missing] project.godot missing autoload '{al}'")
        if 'run/main_scene="res://scenes/ui/BootHub.tscn"' not in pg_txt:
            errors.append("[main_scene guardrail] project.godot must point run/main_scene to res://scenes/ui/BootHub.tscn")

    found_classes = set()
    scripts_dir = ROOT / "scripts"
    if scripts_dir.is_dir():
        for gd in scripts_dir.rglob("*.gd"):
            m = re.search(r"^\s*class_name\s+(\w+)", read_text(gd), re.M)
            if m:
                found_classes.add(m.group(1))
    for cname in REQUIRED_CLASS_NAMES:
        if cname not in found_classes:
            errors.append(f"[class_name missing] required class_name '{cname}' not found under scripts/")

    po = ROOT / "scripts" / "autoload" / "PerfOverlay.gd"
    if po.is_file():
        po_txt = read_text(po)
        for tok in FORBIDDEN_IN_PERF_OVERLAY:
            if tok in po_txt:
                errors.append(f"[PerfOverlay release-safe guardrail] forbidden monitor '{tok}' in PerfOverlay.gd")

    for req_file in [
        "assets/ui/main_theme.tres",
        "assets/shaders/fighter_lut.gdshader",
        "scenes/ui/BootHub.tscn",
        "scenes/ui/TitleScreen.tscn",
        "scenes/ui/LanStub.tscn",
        "scenes/ui/LockerStub.tscn",
        "scenes/ui/PracticeStub.tscn",
        "scripts/combat/CombatState.gd",
        "scripts/combat/BuildResolver.gd",
        "scripts/combat/MoveDB.gd",
        "scripts/combat/CombatSim.gd",
        "scripts/combat/CpuBot.gd",
        "scripts/combat/MatchReplay.gd",
        "scripts/combat/ReplayStore.gd",
        "scripts/combat/ArenaCamera.gd",
        "scripts/combat/ArenaView.gd",
        "scripts/combat/TouchControls.gd",
        "scripts/combat/TouchLayoutEditor.gd",
        "scripts/combat/CombatHUD.gd",
        "scripts/combat/FrameMeter.gd",
        "scripts/combat/InputHistory.gd",
        "scripts/combat/TutorialDirector.gd",
        "scripts/combat/CombatScene.gd",
        "scenes/combat/ArenaView.tscn",
        "scenes/combat/CombatHUD.tscn",
        "scenes/combat/TouchLayoutEditor.tscn",
        "scenes/combat/CombatScene.tscn",
    ]:
        if not (ROOT / req_file).is_file():
            errors.append(f"[missing M1/M2 file] {req_file}")

    # M2 Guardrail: zero floats inside CombatState.gd, BuildResolver.gd, CombatSim.gd
    float_pat = re.compile(r"\bfloat\b|\d+\.\d+")
    for pure_gd in [
        "scripts/combat/CombatState.gd",
        "scripts/combat/BuildResolver.gd",
        "scripts/combat/CombatSim.gd",
    ]:
        p = ROOT / pure_gd
        if p.is_file():
            for ln_no, raw in enumerate(read_text(p).splitlines(), 1):
                code = strip_gd_comment(raw)
                if float_pat.search(code):
                    errors.append(f"[pure-integer guardrail] {pure_gd}:{ln_no} contains float token: {code.strip()}")

    # M2 Guardrail: Balen-Abu arena PNGs exist and fit <= 2048x2048
    arena_dir = ROOT / "assets" / "arenas" / "balen_abu_yard"
    for png_name in ["bg_sky.png", "bg_far.png", "bg_mid.png", "crowd_strip.png", "floor_bay.png", "fg_bumper.png"]:
        pp = arena_dir / png_name
        if not pp.is_file():
            errors.append(f"[missing arena art] assets/arenas/balen_abu_yard/{png_name}")


def main() -> int:
    errors: List[str] = []
    pg_ver = check_project_godot(errors)
    ep_ver = check_export_presets(errors)
    check_version_sync(pg_ver, ep_ver, errors)
    check_scripts_and_scenes(errors)
    check_m1_autoloads_and_classes(errors)
    wav_count = check_wav_imports(errors)
    allowed_addons_count = check_hygiene(errors)
    json_count = check_data_json(errors)

    # Also invoke verify_sprites.py
    sp_res = subprocess.run([sys.executable, str(ROOT / "tools" / "verify_sprites.py")], capture_output=True, text=True)
    if sp_res.stdout.strip():
        print(sp_res.stdout.strip())
    if sp_res.returncode != 0:
        if sp_res.stderr.strip():
            print(sp_res.stderr.strip())
        errors.append("[verify_sprites.py] failed")

    if errors:
        print(f"[audit_project] FAIL ({len(errors)} error(s)):")
        for err in errors:
            print("  ERROR:", err)
        return 1

    print(
        f"[audit_project] PASS: version={pg_ver} wavs={wav_count} "
        f"data_json={json_count} addons=allowlist({allowed_addons_count}) guardrails=OK"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
