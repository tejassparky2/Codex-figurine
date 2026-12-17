# Where the time goes, and what we made faster

Owner, 2026-12-18: "See what all we use and what all we can speed and do better, like we replaced Blender with our own engine".
Measured on the couple bust bride (1.9 M triangles), the same PC, cProfile + wall clock. Every new path was checked
against the old one on real files: same numbers, same bytes (`scripts/selftest_fast3mf.py`).

## Why it was not found earlier
Earlier speed work (scripts/speed.py: GPU, Numba) sped up the maths we guessed was slow. Nobody timed the whole chain.
Rule now: profile first (memory `profile-before-speedup`).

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
| Writing the mesh text (`mesh3mf._mesh_xml`, every export) | 5.0 s | 1.3 s | `fast3mf.mesh_xml`, machine code; byte-identical (400 000 edge numbers + the real mesh) |
| Zip compression of the 100 MB mesh (every READY step) | 4-6.6 s | ~1.2 s | `scripts/fastzip.py`: pieces squeezed on all 12 cores, joined pigz-style; content identical, file +0.08 % |
| Building the bride file (export, tilt, supports, blockers) | 72 s | 25 s | the three above |
| Whole bride print file, 2nd pass | 120 s | 114 s | (the rest is Orca 71 s + the independent check beside it) |
| Pictures (earlier, 2026-12-18) | Blender 1-3.5 min | 1-2 s | `scripts/quick_render.py` |

## Colour round (2026-12-18, owner: "Ok now speed up the colour and fix rounds")
Measured on the beach couple round (2 M faces, `color_r1/tools/run_r1.sh` + checks + pictures), output identical at every stage (h1, h2, h3, final_r1, final_r2 compared array by array).

| Step | Before | Now | How |
|---|---|---|---|
| clay_snap | 30.7 s | 12.3 s | nearest-edge search with a 3 mm bound (it was unbounded over every face) + all 12 cores (`workers=-1`) |
| edge_all (edge_cut x2) | 34.6 s | 22.2 s | all cores in the band search; conforming_cut no longer builds a KD tree of ALL vertices per cut (27-cell grid prefilter, same answer) |
| face, her / his | 19.9 / 17.3 s | 11.5 / 10.9 s | the above + `qa_az.render.ortho` builds the ray scene of the window's faces only (ids identical, 4 views tested) |
| c_fix / d_lash | 20.1 / 6.1 s | 18.5 / 5.4 s | the above |
| Computing, whole round | 136 s | 88 s | 1.55x |
| Pictures (hero.sh) | ~4.5 min (Blender) | 10 s | `quick_start.py` now writes a quick_render hero.sh; every kit's hero.sh still called Blender |
| Round + checks + pictures | ~7 min | 1 min 51 s | ~3.8x |

Profiled with py-spy (`py-spy record --subprocesses -r 200 -f raw`; the venv python is a launcher, so --subprocesses is needed). Left: cut_region/c_fix spread thin (V[F].mean on 2 M faces per call, edge_lock Ctx), distance_transform_edt in f_face (~2 s), python start-up + imports ~2 s per step x 11 steps.

## Part map (2026-12-18, owner: "Yes speed up the part map"; then "quality and improvements first then speed")
Beach couple, 1.92 M faces, from the GLB, nothing cached: **453 s -> 233 s (1.9x), pm.npz identical array by array** (v, f, l, frgb, conf).
- SAM 3 text features computed once per prompt (`get_text_features` -> `text_embeds`), not once per prompt per view: masks bit-identical (2 views x 17 prompts tested).
- The mask process starts right after the views; clay + texture clusters run on the CPU meanwhile; votes are read view by view as each mask file appears (same view order, so the float sums are identical; mask files are written to `.part.npz` and renamed).
- Tried and dropped: all 17 prompts in one batch: 12 s instead of 2 s a view on the 4 GB card, and 78-986 pixels differ.
- One full run showed the cut's pass 1 at 85 s (normally 3-8 s): the PC was busy, not the code.
- Left: SAM 3 decoder ~0.11 s per prompt per view (~4 min). Fewer / smaller views would change the result: only if the score against approved colours is equal or better (owner: quality first here).

## Next, biggest first (measured, not done)
1. Orca slicing ~60 s per file: cannot replace (it IS the printer's slicer); slice once, reuse the G-code for every check (done in ready_checks).
2. verify_3mf 43-53 s: most is trimesh (the deliberately independent second reader). Keep it, it runs beside the slice now.
3. DONE 2026-12-18 (see table): writer + all-core zip. Left: Orca 71 s and verify_3mf 50 s side by side.
4. Selftests: `selftest_gate` slice_cli and 2 sliced cases of `selftest_fragile` fail on the OLD code too (slicer path), to fix.
