# The colour chain: generic tail, in one place

Every job so far rebuilt this tail by hand in its own folder (79 Python files in one army-couple folder).
The steps after the job-specific labelling are now shared scripts, each **proven identical to the version
that produced an owner-delivered file** (family #00025 v10, 2026-11-30):

| Step | Command | Proven |
|---|---|---|
| 0. Labels | job-specific: graph cut + material rules → `labels.npy` (one int per face) on `printable.npz` (`v`, `f`) | — |
| 1. Mode filter | `python scripts/mode_filter.py printable.npz m.npz --labels labels.npy --r 0.5 --share 0.6 --iter 3 --protect eyes_dots.npy --protect-labels 5` | 0 of 1,500,000 faces differ from v10's `final_m.npy` |
| 2. Contour split | `python <Codex-figurine>/wedding-u1-skill/coloring/contour_split.py m.npz m_l.npy cs.npz --t-iter 10` (`m_l.npy` = `l` from step 1) | published on Codex `main`; asserts watertight + area unchanged |
| 3. Designed eyes / dots | `python scripts/decal_refine.py cs.npz face_cls.npy face_id.npy cs_e.npz --cam X0 Z1 PPM --win … --levels 3 --lock lock.npy` | byte-identical to the Codex version on the v10 mesh |
| 4. Export | `python scripts/export_paint.py cs_e.npz Job-U1.3mf --palette "<slot hexes>" --to-slot <finish→slot> --swap "L:S@Z" --tilt-x -34.5` | 0 of 2,524,446 faces differ from the shipped v10 U1 file |
| 5. Gate | runs automatically after export: `print_gate.py` (add `--gate-args "--slice"` for the G-code check) | `selftest_gate.py` 17/17 |
| 6. Pause notes | `python scripts/pause_plan.py Job-U1.3mf --tilt-x -34.5` | reproduces the family hand plan |

Notes
- `export_paint.py --swap` uses Z **at the print tilt**; get Z from `pause_plan.py` (the "absent … can swap" line).
- Step 3's class map and windows come from the job's face design (eyes per `printed-eye-construction`).
  Save the `--cam`/`--win` arguments to the job folder; v10's were only printed and cannot be replayed.
- Everything here is numpy/scipy only (no trimesh), per CLAUDE.md, except contour_split, which lives in Codex.
- Still job-specific (the next thing to generalise): step 0 and the face design maps.
  See `reports/Figurine colouring pipeline improvements.md` items 6–7.
