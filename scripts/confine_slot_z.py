"""RETIRED 2026-12-02 (Workflow V2): the code is scripts/legacy/confine_slot_z.py, moved with git mv, unchanged.

This stub keeps old commands (`python scripts/confine_slot_z.py ...`) and old imports working.
The default workflow is in pipeline/README.md; do not start new work on this tool.
"""
import pathlib as _pl

_src = _pl.Path(__file__).resolve().parent / "legacy" / "confine_slot_z.py"
exec(compile(_src.read_text(encoding="utf-8"), str(_src), "exec", dont_inherit=True), globals())
