---
name: keep-tools-latest
description: "Owner wants every tool kept at the latest version (pip packages, slicers, Blender, Git); upgrade safely with selftests"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-10T13:58:42.607Z
---

Owner 2026-12-10: "And always update all tools we using to lastest versions" (with "look for any new official or
opensource tools ... always stay updated").

**Why:** newer slicers/libraries fix bugs (e.g. Snapmaker Orca 2.4.2 fixed CLI 3MF rejection) and he wants the best results.

**How to apply:** procedure in `docs/TOOL_WATCH.md` "Updating". Apps via `winget upgrade --id ... --silent`
(Blender, SoftFever.OrcaSlicer, Bambulab.Bambustudio, Git, Node); Snapmaker Orca from its GitHub release page.
e3d venv: `pip freeze` backup -> `pip install -U` -> all 7 selftests -> on failure roll back only the package that
broke and log it. Never upgrade while a worker is running in that venv or app. The gate slices with Snapmaker Orca:
re-run `selftest_gate.py` after a slicer update. Related: [[gpu-render-nvidia]], [[quality-first-then-speed]].
