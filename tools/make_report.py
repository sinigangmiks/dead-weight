#!/usr/bin/env python3
"""
DEAD WEIGHT - Anti-Cheat Verification Report Builder.

Auto-invoked at the end of tools/local_verify.py.
Writes:
  - tools/journals/last_report.md
  - tools/journals/reports/M0_report.md
Includes raw Stage 0-4 output tails, exact _assert count in tools/smoke_test.gd,
ORPHAN_NODE_COUNT, total assets/ bytes, and git status --short.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
JOURNALS = ROOT / "tools" / "journals"
REPORTS = JOURNALS / "reports"
LAST_REPORT = JOURNALS / "last_report.md"
M2_REPORT = REPORTS / "M2_report.md"
STAGE_CACHE = JOURNALS / "_last_run_stages.json"


def count_smoke_asserts() -> int:
    st = ROOT / "tools" / "smoke_test.gd"
    if not st.is_file():
        return 0
    txt = st.read_text(encoding="utf-8", errors="replace")
    return len(re.findall(r"^\s*_assert\s*\(", txt, re.M))


def total_assets_bytes() -> tuple[int, int]:
    assets = ROOT / "assets"
    if not assets.is_dir():
        return 0, 0
    files = [p for p in assets.rglob("*") if p.is_file()]
    return sum(p.stat().st_size for p in files), len(files)


def git_status_short() -> str:
    res = subprocess.run(["git", "status", "--short"], cwd=str(ROOT), capture_output=True, text=True)
    return res.stdout.strip() or "(clean)"


def main() -> int:
    JOURNALS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    stages: List[Dict[str, object]] = []
    overall_ok = True
    orphan_count = "unknown"
    runtime_asserts = "unknown"
    schema_hash = "unknown"
    det_600f_hash = "unknown"
    replay_1800f_hash = "unknown"
    if STAGE_CACHE.is_file():
        data = json.loads(STAGE_CACHE.read_text(encoding="utf-8"))
        stages = data.get("stages", [])
        overall_ok = bool(data.get("overall_ok", False))
        orphan_count = str(data.get("orphan_node_count", "unknown"))
        runtime_asserts = str(data.get("runtime_assert_count", "unknown"))
        schema_hash = str(data.get("schema_hash", "unknown"))
        det_600f_hash = str(data.get("det_600f_hash", "unknown"))
        replay_1800f_hash = str(data.get("replay_1800f_hash", "unknown"))

    static_asserts = count_smoke_asserts()
    assets_bytes, assets_files = total_assets_bytes()
    assets_mb = assets_bytes / (1024.0 * 1024.0)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines: List[str] = [
        "# DEAD WEIGHT — Milestone 2 Verification Report",
        "",
        f"- **Generated:** `{now}`",
        f"- **Overall Result:** **{'PASS' if overall_ok else 'FAIL'}**",
        f"- **`smoke_test.gd` `_assert()` calls (static):** `{static_asserts}`",
        f"- **`smoke_test.gd` assertions executed (runtime):** `{runtime_asserts}`",
        f"- **`ORPHAN_NODE_COUNT`:** `{orphan_count}`",
        f"- **`SCHEMA_HASH`:** `{schema_hash}`",
        f"- **`DET_600F_HASH`:** `{det_600f_hash}`",
        f"- **`REPLAY_1800F_HASH`:** `{replay_1800f_hash}`",
        f"- **`assets/` total size:** `{assets_bytes:,}` bytes (`{assets_mb:.2f}` MB across `{assets_files}` files)",
        "",
        "## Stage Summary",
        "",
    ]

    for st in stages:
        status = "PASS" if st.get("ok") else "FAIL"
        lines.append(f"- **[{status}]** {st.get('label')}: `{st.get('detail')}`")

    lines.append("")
    lines.append("## Stage 0–4 Raw Output Tails")
    for st in stages:
        lines.append("")
        lines.append(f"### {st.get('label')}")
        lines.append("```text")
        tail = str(st.get("tail", "")).rstrip()
        lines.append(tail if tail else "(no output)")
        lines.append("```")

    lines.extend([
        "",
        "## `git status --short`",
        "```text",
        git_status_short(),
        "```",
        "",
    ])

    report_md = "\n".join(lines)
    LAST_REPORT.write_text(report_md, encoding="utf-8")
    M2_REPORT.write_text(report_md, encoding="utf-8")
    print(f"[make_report] Wrote {LAST_REPORT.relative_to(ROOT).as_posix()} and {M2_REPORT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
