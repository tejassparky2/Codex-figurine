"""RETIRED 2026-12-02 (Workflow V2): the code is scripts/legacy/recolor_slots.py, moved with git mv, unchanged.

This stub keeps old commands (`python scripts/recolor_slots.py ...`) and old imports working.
The default workflow is in pipeline/README.md; do not start new work on this tool.
"""
import pathlib as _pl

_src = _pl.Path(__file__).resolve().parent / "legacy" / "recolor_slots.py"
exec(compile(_src.read_text(encoding="utf-8"), str(_src), "exec", dont_inherit=True), globals())
