# Where the time goes, and what we made faster

Owner, 2026-12-18: "See what all we use and what all we can speed and do better, like we replaced Blender with our own engine".
Measured on the couple bust bride (1.9 M triangles), the same PC, cProfile + wall clock. Every new path was checked
against the old one on real files: same numbers, same bytes (`scripts/selftest_fast3mf.py`).

## Found
The maths was never the slow part. Reading and writing TEXT was: a print file holds the mesh as ~100 MB of XML, and
every tool re-read it with Python regular expressions (8-15 s each, 5-6 times per print file). G-code (~60 MB) the same.

## Done (2026-12-18)
| Step | Before | After | How |
|---|---|---|---|
| Read a print file (`mesh3mf.read_3mf`, used by ~30 tools) | 9-15 s | 1.1-1.6 s | `scripts/fast3mf.py` machine-code reader (numba); falls back to the old one on anything unusual |
| Read G-code (fragile gate, support check) | 6-9 s | 0.3-0.4 s | `fast3mf.gcode` |
| support_touch.py | 12.3 s | 5.1 s | fast G-code |
| block_lens_supports.py (blocker paint) | 12.7 s | 5.6 s | fast reader + byte splice; output byte-identical |
| qa/readback.py | 9.3 s | 4.2 s | fast reader |
| fragile_gate.py (on a slice) | 30.3 s | 20.1 s | fast G-code; fragile.json identical |
| Glue-fit cut (`qa/joint_relief.py`) | did not finish in 15 min | 81 s | cut only where it still bites, small blocks, one subtraction |
| All checks of a READY file | one after another, 149 s | 87 s | `scripts/ready_checks.py`: verify ‖ slice, then fragile ‖ touch ‖ readback |
| Whole bride print file (export -> READY -> all checks) | ~260 s | 120 s | the above |
| Pictures (earlier, 2026-12-18) | Blender 1-3.5 min | 1-2 s | `scripts/quick_render.py` |

## Next, biggest first (measured, not done)
1. Orca slicing ~60 s per file: cannot replace (it IS the printer's slicer); slice once, reuse the G-code for every check (done in ready_checks).
2. verify_3mf 43-53 s: most is trimesh (the deliberately independent second reader). Keep it, it runs beside the slice now.
3. tilt_project 22-28 s and fig.py export 11-16 s: XML writing + zip compression (3.8 s at level 6). A numba writer would save ~15 s.
4. Selftests: `selftest_gate` slice_cli and 2 sliced cases of `selftest_fragile` fail on the OLD code too (slicer path), to fix.
