# couple_green_saree r1i: brows with the family-of-3 (Gemini #00025) method (coordinator -> one worker, 2026-12-09)

Owner 2026-12-09: "Trace eyebrows correctly perfectly please on family of 3 codex or gemini did traced spaces correctly
to color". r1h (whole sculpted pad, s_brows2) was rejected by the coordinator: pads are 1.6-2.5x wider than the art
brows, so whole-pad brows look heavy (color_r1h/REPORT.md). TIME BOX 45 min; checkpoint render at ~20 min.

## The method to reuse AS-IS (do not invent a new one)
`C:\Users\tejas\Documents\Codex-figurine\neon works\family-00025-v7\`:
1. `05_build_v10_polish.py` step 3 (lines ~195-270): start from each brow's OWN paint component (connected component of
   black faces nearest a brow centre). Add only (a) a tight 0.35 mm perimeter wrap and (b) the upward-facing top shelf
   within 0.68 mm of the seed (n_z > 0.45), never within 0.95 mm of other black (glasses, hair); flood-fill only from
   the seed. Forehead normal from clean skin 1.6-5.5 mm above. Result: the sculpted bevel / top lip is covered, but the
   brow keeps its natural width (no forehead bloat).
2. `06_build_v11_macro_hairlines.py` `smooth_binary_contour` + `exact_contour_split_binary`: per-vertex +-1 indicator,
   14 passes `g = 0.45 g + 0.55 A g` inside a 1.35 mm halo round each brow (halo stays > 0.80 mm from other black),
   vertices outside the halo or touching other colours locked, exact zero-contour conforming split. Watertight, 1 body.
Copy these functions into `color_r1i/` (credit the source in a comment). Our equivalent shared cut is
`pipeline/conforming_cut.py` if theirs fails on our mesh.

## Seeds (the brow width comes from here)
- Bride: the r1g brows (`color_r1g/work/final/bride.npz`): already a thin designed band 0.42-0.45 mm on her pad, like the
  art (thin arch, ~5.0-5.5 mm long, 0.36-0.48 mm wide). Apply steps 1-2 to them.
- Groom: input `color_r1e/work/final/groom.npz`. His r1e paint is ~1.0 mm wide and fused to the glasses frame top (the
  customer's "heavy band" complaint). Seed = a designed band of ~0.7 mm (art visible width 0.65-0.86 mm) along the
  UPPER edge of his sculpted pad (pad outline/measurements: `color_r1h/brow_measure.json`, `color_r1h/h1_brows.py`),
  length 4.7-6.0 mm, arch peak at ~0.5 of the length, ends tapered >= 0.42 mm. Keep >= 0.3 mm skin between brow and
  frame wherever the sculpt allows; where it cannot, report the length in mm. Old brow paint outside the new band ->
  skin. Then steps 1-2 (the 0.95 mm keep-off from other black protects the frame).
- Masks that never change (carry from r1h `h_common.py`): eyes (+0.4 mm), glasses frame, hair, bindi, nath.

## Checks + output (renders only: no export, no slice, no READY)
- mm² changed outside the brow boxes (must be ~0), open / non-manifold edges 0, autocheck 0 undeclared (via
  `color_r1/leaks.py` like r1h), hair_edge_score, brow width along the length (min / mean / max) vs the art.
- Sheets like `color_r1h/h2_renders.py`: art | grey sculpt | r1e/r1g | r1i at yaw 0, +-35, +-60, +-90, plus 35 deg above
  and below, ~50 px/mm; joined studio hero in APRICOT only (`hero_r1f/prep_studio.py` + `studio.py`).
- Report text in your final reply (you cannot write .md): numbers, render paths, faults, PROVEN row table
  (`docs/PROVEN_METHODS.md`), which scripts were reused from `docs/SCRIPT_REGISTRY.md`. No git, no other projects.
