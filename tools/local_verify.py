#!/usr/bin/env python3
"""
DEAD WEIGHT — Local & CI 4-Stage Headless Verifier.

Runs sequentially from project root:
  Stage 0: python tools/sync_assets.py && python tools/verify_sprites.py
  Stage 1: godot --headless --path . --import
  Stage 2: godot --headless --path . --quit-after 1 --check-only
  Stage 3: godot --headless --path . --script res://tools/smoke_test.gd
  Stage 4: python tools/audit_project.py
Then auto-runs tools/make_report.py to write tools/journals/last_report.md + M0_report.md.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
JOURNALS = ROOT / "tools" / "journals"
STAGE_CACHE = JOURNALS / "_last_run_stages.json"
DEFAULT_WIN_GODOT = Path(r"C:\Users\Neian\Downloads\Godot_v4.8-stable_win64.exe\Godot_v4.8-stable_win64_console.exe")

ERR_PATTERN = re.compile(r"SCRIPT ERROR:|Parse Error:|Failed to load script|custom_samplers|SHADER ERROR|Shader compilation failed")
WARN_PATTERN = re.compile(r"WARNING:|leaked|ObjectDB instances|resources still in use")


def resolve_godot() -> Optional[Path]:
    env_bin = os.environ.get("GODOT_BIN", "").strip()
    if env_bin and Path(env_bin).is_file():
        return Path(env_bin)
    on_path = shutil.which("godot")
    if on_path:
        return Path(on_path)
    if DEFAULT_WIN_GODOT.is_file():
        return DEFAULT_WIN_GODOT
    return None


def run_step(label: str, cmd: List[str], scan_errors: bool, timeout_sec: int = 240) -> Tuple[bool, str, str, str]:
    print(f"\n=== [{label}] ===")
    print("CMD:", " ".join(cmd))
    t0 = time.monotonic()
    lines: List[str] = []
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lines.append(line)
        try:
            rc = proc.wait(timeout=timeout_sec)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            elapsed = time.monotonic() - t0
            return False, f"TIMEOUT after {elapsed:.1f}s", "".join(lines[-25:]), "".join(lines)
    except FileNotFoundError as exc:
        return False, f"Executable not found: {exc}", "", ""
    except Exception as exc:
        return False, f"Exception: {exc}", "", ""

    elapsed = time.monotonic() - t0
    full_out = "".join(lines)
    tail = "".join(lines[-25:])
    err_hits = [ln.strip() for ln in lines if ERR_PATTERN.search(ln)]
    warn_hits = [ln.strip() for ln in lines if WARN_PATTERN.search(ln)]

    if rc != 0:
        return False, f"EXIT {rc} ({elapsed:.1f}s)", tail, full_out
    if scan_errors and err_hits:
        return False, f"{len(err_hits)} script/parse/shader error(s) ({elapsed:.1f}s): {err_hits[0]}", tail, full_out
    if warn_hits:
        return True, f"PASS ({elapsed:.1f}s, {len(warn_hits)} warning/leak line(s))", tail, full_out
    return True, f"PASS ({elapsed:.1f}s)", tail, full_out


def main() -> int:
    JOURNALS.mkdir(parents=True, exist_ok=True)
    godot_bin = resolve_godot()
    if godot_bin is None:
        print("ERROR: Godot 4.8 binary not found. Set GODOT_BIN or add 'godot' to PATH.")
        return 1

    steps = [
        ("Stage 0: Asset Sync", [sys.executable, "tools/sync_assets.py"], False, 120),
        ("Stage 1: Godot Import", [str(godot_bin), "--headless", "--path", ".", "--import"], False, 300),
        ("Stage 2: Godot Check-Only", [str(godot_bin), "--headless", "--path", ".", "--quit-after", "1", "--check-only"], True, 180),
        ("Stage 3: Headless Smoke Test", [str(godot_bin), "--headless", "--path", ".", "--script", "res://tools/smoke_test.gd"], True, 180),
        ("Stage 4: Static Project Audit", [sys.executable, "tools/audit_project.py"], False, 120),
    ]

    recorded: List[Dict[str, object]] = []
    overall_ok = True
    orphan_count = "unknown"
    runtime_assert_count = "unknown"
    schema_hash = "unknown"
    det_600f_hash = "unknown"
    replay_1800f_hash = "unknown"

    for label, cmd, scan_err, timeout_sec in steps:
        ok, detail, tail, full_out = run_step(label, cmd, scan_errors=scan_err, timeout_sec=timeout_sec)
        recorded.append({"label": label, "ok": ok, "detail": detail, "tail": tail})
        if "Smoke Test" in label:
            m_orph = re.search(r"ORPHAN_NODE_COUNT=(\d+)", full_out)
            if m_orph:
                orphan_count = m_orph.group(1)
            m_ass = re.search(r"ASSERT_COUNT=(\d+)", full_out)
            if m_ass:
                runtime_assert_count = m_ass.group(1)
            m_sc = re.search(r"SCHEMA_HASH=(0x[0-9A-Fa-f]+)", full_out)
            if m_sc:
                schema_hash = m_sc.group(1)
            m_d6 = re.search(r"DET_600F_HASH=(0x[0-9A-Fa-f]+)", full_out)
            if m_d6:
                det_600f_hash = m_d6.group(1)
            m_r18 = re.search(r"REPLAY_1800F_HASH=(0x[0-9A-Fa-f]+)", full_out)
            if m_r18:
                replay_1800f_hash = m_r18.group(1)
        if not ok:
            overall_ok = False
            print(f"\nSTEP FAILED -> {label}: {detail}")
            break

    STAGE_CACHE.write_text(
        json.dumps({
            "overall_ok": overall_ok,
            "orphan_node_count": orphan_count,
            "runtime_assert_count": runtime_assert_count,
            "schema_hash": schema_hash,
            "det_600f_hash": det_600f_hash,
            "replay_1800f_hash": replay_1800f_hash,
            "stages": recorded,
        }, indent=2),
        encoding="utf-8",
    )

    subprocess.run([sys.executable, "tools/make_report.py"], cwd=str(ROOT))

    print("\n=== VERIFICATION SUMMARY ===")
    for st in recorded:
        status = "PASS" if st["ok"] else "FAIL"
        print(f"  [{status}] {st['label']}: {st['detail']}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
