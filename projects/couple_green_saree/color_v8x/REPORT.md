# color_v8x: tracing-method experiments on both heads (worker, 2026-12-14 ~05:30; saved by the coordinator)

Baseline: color_v8 `work/final_p.npz`, cropped per head. The adopted chain was re-run on color_v8's 04:29 file and
its gains held. Full tables: `scores/summary.md` / `summary.json`. Sheets: `sheets/<who>_{front,p60,m60}.png`, each
showing art | base | every method at 40 px/mm.

## Decisions
- **ADOPT: planar upper lash on both heads.**
  - A one-sided band 0.425 mm above the locked eye opening, measured in the front-view plane (RULES 4.9). Command:
    `lib/m5_geodesic.py WHO --no-brow --planar --w 0.425`.
  - Front width 0.42-0.46 mm, std/mean 0.04-0.11. hair_edge OK, 0 notches.
  - Sawtooth: groom 6 -> 2 spots, bride 12 -> 11.
  - Groom islands 27 -> 0.
- **Geodesic lash (ChatGPT +0.425 geodesic): DO NOT USE.** It climbs over the sculpted lash clumps: 0.15-0.30 mm
  wide from the front, and spiky.
- **Bride brows + hairline, hybD (m4 art SDF capped at 0.40 mm -> m9 shared curve network -> planar lash):**
  - Numbers:
    - brows IoU 0.602 -> 0.868; brow contour p95 0.59 -> 0.21 mm;
    - hair IoU 0.931 -> 0.983; hairline p95 0.27 -> 0.14 mm;
    - sawtooth 12 -> 6.
  - But hair_edge WARNs with 9 notches at the feathered brow ends.
  - As printed (m6), thin brows lose about 30 % of their black wall.
  - **Coordinator's verdict (from brow_dbg_bride.png): take the art SHAPE, not its ragged lower edge.** The base
    brows are clean but too thick and short-tailed. The hybD brows match the art outline but have feathered,
    notched lower edges, which the owner calls jagged. Smooth the boundary and keep the width >= 0.5 mm.
- **Groom hair: keep color_v8.** m4/m9 notch his fringe tips and the temple.
- **Rejected, with numbers:**
  - m7 SDF and its r 0.22 opening: erases or blobs thin brows; 37-48 notches.
  - Hybrids hybA (m7 -> m9) and hybB (m8 -> m9).
  - m1 ridge snap and m10 harmonic margin: both erase thin brows (IoU 0.10).
  - m2 hair height: hair is flush with the skin at the hairline.
  - m3 torch soft labels: ragged, 51 sawtooth spots.
  - m8 gating alone: 47-56 islands.
  - m11 log-map decal: no gain.

## As printed (m6: one slice of 8 test heads, tilted -45, 0.16 mm)
- Lash survival: 0.425 geodesic vs 0.50 geodesic made no reliable difference (groom 0.69 vs 0.68 outer wall; bride
  0.86 vs 0.86).
- Bride's thin brows: black-wall survival 0.65-0.74. Groom brow zone 0.98.
- The decoded 3MF round trip is exact. Black necks under 0.30 mm: 60-90 per head.
- The adopted heads were NOT sliced: slice them once before READY.
- `lib/m6_proxy.py` (the no-slicer proxy) failed validation: do not use it.

## Questions for the owner (art vs clay, beyond the 0.40 mm warp cap)
- **Groom fringe:** 6.7 mm2 of sculpted strand tips hang lower than the art; 1.7 mm2 of the art's hair reaches past
  the clay. Keep the clay or trim to the art?
- **Eye openings:** both people are about 0.15 mm off the art (p95 0.55 mm).

## Dead ends
- nvdiffrast / PyTorch3D cannot be built here (no nvcc / cl.exe); m3 was done in plain torch instead.
- potpourri3d heat distance gave errors of about 0.5-0.9 mm, so it was replaced by edge-graph Dijkstra.
- Eyeball sphere fit for the lash opening: it turned the irises to skin.
- The first merge_back used a KD weld and made 11k open edges; v2 is fixed.
- SAM2 not tried.

## Files
- Code: `lib/` (common.py, m1-m11, score.py, adopt.sh, merge_back.py, m6_gcode.py, m6_decode.py).
- Adoption: `lib/adopt.sh SRC_WHOLE.npz OUTDIR`, with `CHAIN_groom=lash` and `CHAIN_bride=full|lash`.
