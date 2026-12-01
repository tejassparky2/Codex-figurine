# scripts/legacy/ — retired tools (moved 2026-12-02, Workflow V2)

These are the P1/P2 texture-router and colorgroup tools. They were moved here with `git mv`, unchanged.
Each has a three-line stub at its old path (`scripts/<name>.py`) that runs this code, so old commands,
old imports, `selftest.py`, `selftest_p2.py`, `live_test.py` and job folders keep working.
`python scripts/selftest_consolidate.py` checks the stubs.

Do not start new work on them. The default workflow is in `pipeline/README.md`.

| Retired | Use instead |
|---|---|
| `figurine2.py` (and `figurine.py`, `colorize_3mf.py`, `live_test.py --stage 3456`, which stay in `scripts/` because they must not be edited) | `fig.py` (JOB.yaml -> intake -> plan -> ... -> gate) |
| `quantize.py`, `smooth_labels.py`, `clean_regions.py`, `transfer_color.py`, `rescue_feature.py`, `paint_exact.py` | the job's label chain + `contacts.py` (pre / post / specks), `face_primitives.py`, `mode_filter.py`, `decal_refine.py` |
| `segment_paint_3mf.py`, `split_painted_3mf.py` | `fig.py parts` (`kit.py split`): one closed part per person, paint carried |
| `colorgroup_to_painted.py`, `recolor_slots.py`, `confine_slot_z.py` | `fig.py export` (`kit.py export` -> `export_paint.py`): paint_color only, slots and pause swaps planned at the print tilt |
| `repair_3mf.py` | `mesh_fix.py` on the working `.npz` (weld, close pinholes, orient), before colouring |
| `insert_m600.py` | pauses come from `pause_plan.py` / `kit.py export` print notes; the owner adds them in Orca ("Add pause") |

To run one directly from this folder, put `scripts/` on `PYTHONPATH` (they import their old neighbours).
`render_3mf.py` is NOT retired: CLAUDE.md's verification gate names it. `preview_sheets.py` is the new
renderer for an exported paint_color file (all meshes, several files).
