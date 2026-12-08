# couple_green_saree round r1d: worker report (Opus, high effort, 2026-12-08)

Saved by the coordinator from the worker's hand-back (subagents cannot write reports). Coordinator review: below.

## Result
- Exports in `models/parts_r1d/`: both parts have **0 undeclared autocheck leaks**, `print_gate --slice` PASS,
  `verify_3mf` PASS (watertight, 1 body), hair_edge PASS, fragile gate PASS on the groom.
- `fig.py gate` overall still FAIL only on `circles.json` / `objects.json not found` (no fixtures for this job yet).
- Not READY files: no tilt_project / check_ready yet. Nothing opened in a slicer GUI.
- Groom `couple_green_saree-r1d-groom-U1.3mf`: 58.83 x 70.75 x 199.00 mm, 1,412,182 faces (final npz);
  #FFCC33 21 %, #00B51B 42 % (-> black at the pause), #E6BAA8 7 %, #FFFFFF 30 %. Tilt -45, 1 pause at 128.92 mm
  (window 126.47-131.37), T2 Grass Green -> Black.
- Bride `couple_green_saree-r1d-bride-U1.3mf`: 56.67 x 44.43 x 189.63 mm, 1,202,262 faces; #FFCC33 #BB1D11 #00B51B
  #E6BAA8. Tilt -25, 3 M600 = 2 stops (147.87 + 155.06 share window 148.09-149.15; then 165.28). Plan unchanged.
- Hand-painting 0 mm² on both.

## Before -> after (r1c final -> r1d final)
| | r1c | r1d |
|---|---|---|
| Groom autocheck | 1 undeclared (lid strip 0.60) + 8 proposed | 0 undeclared, 10 declared |
| Bride autocheck | 0 undeclared, 4 declared | 0 undeclared, 7 declared (3 bangle ring edge-on) |
| Wiggle groom / bride (rad/mm) | 0.200 / 0.209 | 0.209 / 0.212 |
| Mesh islands groom / bride | 0 / 7 | 13 / 9 |
| 41-view sweep 40 px/mm, spots >= 0.5 mm², groom | 89 | 88 |
| Same, bride | 44 | 48 (bangle ring edges seen obliquely) |

## The 7 fixes
1. Glasses rims as one object by geometry: 3D frame union + crease snap R 0.8 / 0.48 (`g2_face.py`). Rim paint on skin 0.17 mm². Both rims 100 % joined.
2. Side fill re-made smooth, forced black. Fragile gate sliced with supports: PASS, 12 thin features 100 % joined, free span 0 (same geometry as r1c).
3. Groom eyes RULES 4.10: mirrored almonds 3.83 x 1.50 mm, iris r 0.87 clipped by the lids, no catchlight. Lash-to-rim join 1.0 / 0.42 mm².
4. Groom brows: designed symmetric pads 5.02 / 5.02 mm².
5. Bride bangles by sculpted rings: wrist axis from the groove-height histogram; 5 bands per wrist (gold / green / gold / green / gold) from per-sector r(t) profiles; plane cuts at each measured step; end bands kept off the saree (`g4_bangles.py`, `g4_rings.py`, `SNAP_R=0 FINAL_GG=0 END_KEEP=1`).
6. Mala by relief (`g3_mala.py`, 182 mm² to gold incl. 55.6 mm² green notches), then `g10_mala.py`: 27 white flecks (2.99 mm²) gold, csmooth gold|white and gold|green.
7. Stole inner border NOT added: the worker found no inner band in the art's lower stole (rows 380-630 go green -> white); the upper inner gold is the mala. Evidence `renders/r1d_stole.png`, `work/art_stole.png`, `work/art_inner.png`.

## Extra fixes from the sweep and gate
- G9 ear/hairline from behind restored to r1c labels (1.9 mm²); G9b 6.3 mm² skin patch in his back hair -> black.
- G11: first export FAILED print_gate (94 non-manifold edges, 1206 degenerate after the slicer weld; g2/g8 head cuts). `g11b_patch.py` welds pairs < 3e-4 mm and re-fills 4-face edges locally -> 0 / 0. In `final2_r1d.sh`.
- G12: g3 had painted his back collar gold; 69.9 mm² back to white (`g12_collar.py`).

## Declarations (`declared_autocheck_{groom,bride}.json`)
- Groom: `frame_rim_nose_edge_on`, `frame_temple_post_edge_on`, `kurta_inside_mala_loop` (26.7 mm² kurta enclosed by the mala; a bead hides most, leaving a 0.51 mm² island) + r1c's.
- Bride: `bangle_ring_edge_on_0..3` (only 0..2 trigger) + r1c's.

## PROVEN_METHODS rows (worker)
| id | done? | evidence / reason |
|---|---|---|
| P1 | done | pause plan re-run: groom 1 stop, bride 2 |
| P2 | done | one piece per part |
| P3 | done | 1.41 M / 1.20 M faces |
| C1 | done | crease snaps (frame), plane cuts (bangles), csmooth elsewhere |
| C2 | n/a | semi-real |
| C3 | done | fix 3 |
| C4 | not done | mouth not in the brief |
| C5 | done | brows designed; hair_edge OK |
| C6 | done | bangles by shape; mala by relief |
| C7 | not done | inner border not in the art (fix 7) |
| C8 | not done | bindi untouched |
| C9 | done | protect masks carried |
| C10 | done | MICRO 3e-4 + split_pinch + drop_micro_bodies + weld check |
| S1 | partly | fused, fragile PASS; deepen_frame, block_lens_supports, READY fragile NOT run |
| S3 | done | fragile at the tilt |
| F1 | plan only | enforcer at READY |
| F2 | done | 0.16 mm |
| F3 | not done | no READY yet |
| F5 | not done | soles untouched |
| B1 | done | fixtures missing |
| B2 | done | renders below |
| B3 | done | each object vs art |
| B4 | done | 41-view sweep x3 |

## Not fixed (worker)
- Gold flecks where the bangle underside meets the saree (seen from 40 deg); jagged white gaps between some mala beads (real kurta); a few lash wisps and rim-inner edges at +-60-90; slight sawtooth on the stole's top green|gold edge at the shoulder.
- Groom wiggle 0.209 vs 0.200.
- No fixtures.

## Failed attempts
- `g4_fit` surface-of-revolution fit diverged; `g4_snap` texture bands did not follow the rings; crease-snapping bangle edges more jagged than plane cuts; `autocheck --fix` on the bride merged the recessed green rings; bangle R_BALL 9.5 put gold spikes on the saree; welding at 2e-3..2e-2 mm made 132-167 non-manifold edges.

## Renders
`renders/r1d_turn_groom.png`, `r1d_turn_bride.png`, `r1d_face_groom.png`, `r1d_hands_bride.png`, `r1d_hands_bride_art.png`, `r1d_mala.png`, `r1d_stole.png`, `r1d_collar_back.png`. Sweeps: `edges/sweep_final3_groom/`, `edges/sweep_final_bride/`.

## Coordinator review (2026-12-08 ~07:20), independent 50 px/mm sweep (`coord_sweep.py`, output local in `coord/`)
- Accepted: 0 undeclared leaks both parts; print_gate --slice PASS; glasses fused 100 % joined, free span 0 (weakest
  rim section 0.63 / 0.66 mm², but joined along its whole length, so no free section to break); stole inner border
  correctly NOT added (the art's lower stole goes green -> white; gold only along the bottom); mala all gold (the art
  has a few green beads in the inner strand: left gold on purpose, too small to print as separate beads).
- Not clean yet -> round r1e (`color_r1e/BRIEF.md`):
  1. groom eyes wall-eyed (iris offset mirrored), irises too big, ragged lash spikes;
  2. groom rim edges with teeth at yaw 0 / +-35;
  3. groom side fill: ragged black blobs through the lens at +-60;
  4. groom shoulder/back stole borders wavy, back collar edge ragged;
  5. bride blouse hem and sleeve hems wavy/jagged from the side and back;
  6. bride bangle stack ends spiky against saree/skin;
  7. bride nath gold outline jagged;
  8. bride iris size check.
