---
description: Run DEAD WEIGHT asset sync, full 4-stage headless Godot verification, static audit, and print tools/journals/last_report.md.
---

# DEAD WEIGHT Verify Gate Workflow

Run the full non-destructive verification gate and inspect the resulting report.

## Steps
1. Sync incoming assets and regenerate `tools/journals/code_index.md`:
   ```powershell
   python tools/sync_assets.py
   ```
2. Run the 4-stage headless verifier (asset sync, Godot import, check-only, headless smoke test, static project audit + `verify_sprites.py`, and report generation):
   ```powershell
   python tools/local_verify.py
   ```
3. Read and print `tools/journals/last_report.md` verbatim.
4. Confirm:
   - Overall result is **PASS**
   - Zero `SCRIPT ERROR:` / `Parse Error:` / `SHADER ERROR`
   - `ORPHAN_NODE_COUNT=0`
   - `addons=allowlist(...)` with zero unvetted or conflicting addons
   - Do not commit, tag, or push unless explicitly instructed.
