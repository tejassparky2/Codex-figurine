# Recovered from the earlier repo (tejassparky2/Figurine, branch ccr-1c4b82e1-glr44d, commit ef6b24e, 17-23 Nov 2026)

Owner, 2026-12-05: "Yes take and use them if useful why not".

- `REPORT_figurine_multicolor_coloring_tools.md` + 5 research notes: mesh segmentation, face features, de-lighting /
  albedo re-texturing, colour transfer / quantization / 3MF libraries, slicer and practitioner workflows.
- `auto_coloring_original_nov.md`: the original experiment log. EXP-002 to EXP-015 were missing from ours and are now
  appended to `docs/auto_coloring.md`.
- Tools (reference only, not wired into the pipeline): `scripts/legacy/figurine_repo_nov/`
  - `leak_fix.py`: a colour patch is a leak if its border does NOT follow a sculpted edge (crease fraction).
    Same idea as docs/SCULPT_TRACE_METHOD.md; tested as a checker on the combine run (see SESSION_LOG 2026-12-05).
  - `photo_match_report.py`, `measure_face_match.py`: model vs approved art, pixel by pixel / per face feature.
  - `face_feature_labels.py`: face features from mediapipe landmarks on a flat texture render.
  - `printable_cleanup.py`: specks and slivers below the nozzle width (uses trimesh; ours is colour_cleanup.py).
- Left out: old projection / segment colouring (replaced), nameplates, piggy banks, keychains, props (other products),
  and another user's AI memory files.

## Tested 2026-12-05: the crease-fraction leak idea on the combined b0 run (combo2)
`scripts/legacy/figurine_repo_nov/crease_leaks_test.py` (numpy rewrite of leak_fix's analysis, no trimesh): one-colour
regions <= 60 mm2 whose border is <= 35 % on a sculpted edge (dihedral > 15 / 22 / 35 deg) and >= 60 % one neighbour.
- Groom (953k faces): flagged 37-39 regions (~240 mm2); it also flags only 15 of the 39 autocheck findings >= 0.1 mm2,
  and 31-33 flagged regions have no autocheck finding near them.
- Bride (714k faces): flagged 59-71 regions (155 mm2); it agrees with autocheck on only 5 of 46 findings.
- False alarms: the gold buttons (6 mm2 each, real raised parts) score crease share 0.00, because on a 0.26 mm b0 mesh
  their rounded feet bend less than 15 deg per triangle.
- Misses: every strand. A strand is part of a large region, so a per-region test never sees it.
- Right once: the bride's bangle end wall that autocheck calls a strand has crease share 0.27-0.64. That supports
  declaring it as real geometry.
- Verdict: not usable as a leak checker on our meshes. Per-face dihedral is too weak a crease signal there; the
  height-map / plateau traces of docs/SCULPT_TRACE_METHOD.md are the working form of the same idea. The crease share
  can still serve as evidence when deciding a declaration.
- The research notes mostly repeat `reports/Figurine colouring pipeline improvements.md` (paint_color, de-lighting,
  slicer texture-to-colour, MediaPipe). The new information is the 14 recovered experiments.
