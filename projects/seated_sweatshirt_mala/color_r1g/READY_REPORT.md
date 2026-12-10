# Bust READY 130 mm: report (2026-12-10, 23:08-23:29)

## Files
- READY: `models/print_ready/Bust-130mm-U1-tilt45-READY.3mf`; notes: `models/print_ready/PRINT_NOTES.txt`.
- Export: `models/print/seated_sweatshirt_mala-final_r1i_ready-U1.3mf` (paint_color, 130 mm, not rescaled).
  - The first export, from the un-welded r1i, is kept in `models/print/old_unwelded/`.
- Working npz: `color_r1g/final_r1i_ready.npz` = r1i with 21 weld collapses.
- Job files written: `circles.json` (13 fixtures from r1i), `objects.json` (empty), `declared.json` (2 strands, each with its reason).
- Tools: `color_r1g/ready/a1_islands.py` (islands + diff vs r1i), `a2_fixtures.py`, `a3_weld.py`. Logs are in `color_r1g/ready/`.
- Renders: `renders/ready130/` (hero_front, turnaround, face_person1, eyes, labels_front, look_face, look_full).

## Numbers
- Size: 112.67 x 89.55 x 130.00 mm. On the plate at -45: 112.7 x 126.0 x 141.1 mm.
- Mesh: 1,449,978 faces, watertight, 1 body, 0 open edges.
- 4 filaments:
  | Head | Filament | Hex | Faces | Area |
  |---|---|---|---|---|
  | T1 | Pure White | #FFFFFF | 39.48 % | 23,941 mm² |
  | T2 | Red | #BB1D11 | 6.89 % | 1,726 mm² |
  | T3 | Matte Beige | #B79A77 | 21.25 % | 5,712 mm² |
  | T4 | Black | #0E0E10 | 32.37 % | 10,603 mm² |
- Face diff vs final_r1i:
  - 0 changed faces anywhere;
  - 0 inside the protect mask (147,845 faces);
  - 0 inside the face zone (393,927 faces: eyes, brows, moustache, lips, bindi).

## Checks
1. `colour_cleanup.py` (`ready/cleanup_ready.json`; face box + eye/bindi windows protected): 0 patches, 0 mm² changed.
2. Islands < 0.5 mm²: 0 outside the face zone, 0 inside it. 17 pieces in total, all larger.
3. First gate (r1i as it was): FAIL.
   - print_gate: 32 degenerate triangles after the slicer weld.
   - autocheck: 2 strands >= 0.5 mm².
4. C10 weld fix: `weld_safe.py` repair (wrapper `a3_weld.py`).
   - Why the wrapper: weld_safe.py withholds its output because of 2 non-manifold edges in the raw npz frame. They were there before the repair and are not in the plate frame the slicer sees.
   - Result: 21 collapses, 147 face rows moved by at most 0.0007 mm, labels identical per row.
   - Plate frame after: 0 degenerate, 0 open, 0 non-manifold.
5. autocheck after the fix: 91 findings, 0 leaks >= 0.5 mm². The 2 strands are declared, not repainted:
   - (-5.68, -15.1, 52.27) white rib between two mala beads, 0.55 mm² (rule: never fix mala strands);
   - (-18.06, -8.85, 92.19) temple skin seen edge-on past the hair from straight behind, 0.78 mm². This is face geometry; painting it black would add a sideburn.
   - Both have been there since r1.
6. Gate on the welded export, all PASS:
   - spec; circles 13/13; objects; readback paint == labels; autocheck (as above);
   - hair_edge OK (0 notches, 0 slivers, 0 specks);
   - print_gate geometry: 0 degenerate after the weld.
7. `print_gate --slice` could not run, for a tool reason. Upstream OrcaSlicer now ships its profiles as `.opc` packs, so `slice_cli.py` reports "preset not found: machine/Snapmaker U1 (0.4 nozzle)".
   - Fix needed in `scripts/slice_cli.py` (or use `--slicer snapmaker`); not done here.
   - Instead, `verify_gcode.py` was run on the check_ready G-code: PASS. Each tool's Z range matches the mesh; paint check 1.93 % of outer-wall samples on the wrong tool.
8. Pause plan at -45 (`pause_plan.py`, minimising planner): 4 colours on 4 heads, 0 stops, so the file is tilted.
9. `verify_3mf`: PASS on the export and on the READY file.
10. READY file (`tilt_project.py`): -45, support enforcer 28,687 faces / 5,788 mm² on the bust bottom, 0.16 mm, gyroid 10 %, 3 walls, 0 pauses.
11. `check_ready.py` (the ONE slice; Snapmaker Orca CLI, owner settings): PASS.
    - 0 M600; 881 layers, all 0.16 mm.
    - Print time 15 h 14 min.
    - Filament: White 121.05 g, Red 10.47 g, Beige 37.86 g, Black 40.93 g = 210.3 g. 805 tool changes.
    - No lost-branch warnings.
12. Fragile gate (-45, owner supports anywhere, using the check_ready G-code, voxel 0.25 mm): FAIL, 2 of 21 features.
    - #15, black hair lock on the forehead at (23.9, -39.3, 105.6): centre line 13.8 mm, 69 % joined (limit 70), free span 4.3 mm, free section 0.61 mm² (limit 1.9). 630 support touches, 72 % on joined material, 0 trapped.
    - #3, figure-right ear at (-16.1, -10.7, 90.6): 100 % joined, but 14 support touches are trapped inside the ear opening.
    - NOT fixed. The proven S1/S3 fixes would change the sculpt:
      - fusing the hair lock to the forehead changes the accepted face, so it needs the owner's OK;
      - a support blocker in the ear would be a READY-file change.
    - The r1 run (no slice, mala focus) passed 13/13 features. The mala and the other 18 features pass.

## Renders I looked at
- `renders/ready130/hero_front.png` next to `color_r1g/renders/r1i_hero.png`: same brows, moustache tips, eyes and bindi.
- `look_face.png` (grey | flat at yaw 0/±35/±60/±90), `turnaround.png`, `eyes.png`, and the autocheck crops of the 2 strands.
- In `eyes.png`, tiny white specks under the right eye's lash are visible in the "finished" view (the same as r1i). They disappear in "as printed".

## Deviations from r1i
- None in paint. Geometry moved by at most 0.0007 mm (weld).

## Not checked
- Not opened in the Snapmaker Orca GUI.
- `print_gate --slice` (tool broken, see check 7).
- `view_sawtooth` not re-run (labels identical to r1i).
- Fragile fixes not applied.

## Row table
| Row | Status | Evidence / reason |
|---|---|---|
| C9 protect / cleanup | done | 0 changed; protect diff 0 |
| C10 weld | done | 32 -> 0 degenerate |
| P1 pause plan | done | 0 stops at -45 |
| F1 tilt + enforcer | done | -45, 5,788 mm² |
| F2 layers / infill | done | 0.16 everywhere, gyroid 10 %, 3 walls |
| F3 check_ready | done | PASS. Fragile gate FAIL, 2 features, not fixed: owner OK needed |
| S3 thin parts | not done | Hair lock 0.61 mm² < 1.9; a fix changes the accepted sculpt |
| B1 gate | done except the print_gate slice | Tool issue; verify_gcode PASS instead |
| B2 renders | done | `renders/ready130` |
| T10 accepted region | done | 0 faces differ |
| T5 one slice | done | check_ready only |
| Git | not done | The coordinator commits. Paths to stage: `color_r1g/ready/*.py`, `READY_*.md`, `models/print_ready/PRINT_NOTES.txt` (circles.json / declared.json are gitignored) |
