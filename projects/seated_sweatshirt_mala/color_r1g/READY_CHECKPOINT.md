# Bust READY 130 mm: checkpoint 2026-12-10 23:20 (12 min in)

## Done
- Input: `color_r1g/final_r1i.npz`. A copy is kept as `ready/r1i_accepted.npz`.
- Clean-up:
  - shared `colour_cleanup.py` (`ready/cleanup_ready.json`; the face box and eye/bindi windows are protected) changed 0 faces;
  - islands < 0.5 mm²: 0 inside the face zone and 0 outside it (17 pieces in total, all bigger).
- Export 1 (r1i as it is): verify PASS. Gate FAIL on three counts:
  - print_gate: 32 degenerate triangles after the slicer-style weld;
  - autocheck: 2 strands >= 0.5 mm², both present since r1;
  - slice: not run.
- Weld fix (C10): `weld_safe.py` repair through `ready/a3_weld.py`.
  - 21 collapses; 147 face rows moved by at most 0.0007 mm.
  - Labels are identical per row.
  - Plate frame after the repair: 0 degenerate, 0 open, 0 non-manifold.
  - Result: `final_r1i_ready.npz`.
- Diff vs r1i: 0 changed faces in total, 0 in the protect mask, 0 in the face zone.
- `declared.json`: the 2 strands, each with its reason:
  - white neck rib between two mala beads;
  - temple skin seen edge-on from the back.
- `circles.json`: 13 fixtures from the accepted r1i (brows, moustache, irises/lash, eye whites, bindi, mala, lips not black). 13/13 PASS.
- Pause plan at -45 (minimising planner): 4 colours on 4 heads, 0 stops.
- Export 2 (welded, `models/print/seated_sweatshirt_mala-final_r1i_ready-U1.3mf`): verify PASS.
  - Watertight, 1 body, 112.67 x 89.55 x 130.00 mm.
- READY file `models/print_ready/Bust-130mm-U1-tilt45-READY.3mf`: tilt -45, support enforcer 5788 mm² on the base, 0.16 mm, gyroid 10 %, 0 pauses. verify PASS.
- Renders in `renders/ready130/`: hero_front, turnaround, face_person1, eyes, plus look_face (yaw 0/±35/±60/±90). Looked at them: the face matches r1i.

## Next
- `fig.py gate --slice` on export 2 (running).
- `check_ready.py` (the one READY slice).
- Fragile gate (reusing the slice G-code if it can).
- PRINT_NOTES.txt and READY_REPORT.md.
