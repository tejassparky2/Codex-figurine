# Gemini round 2 (2026-12-14): summary of what the owner pasted

The owner's note: Gemini answered very fast, possibly without thinking. The code below is a proposal: untested, and
it needs checking.

## 1. Merged architecture (Gemini's critique of both round-1 plans)
- **Hybrid representation:**
  - macro regions (skin, hair, cloth, gold) as signed geodesic distance fields on a ~350k proxy, with geodesic
    opening/closing r = 0.22 mm and island pruning >= 0.5 mm²;
  - hero arcs (eyes, iris clip, brow pad, lips, hems) as ChatGPT's shared curve network on the ORIGINAL-resolution
    head patch (60k-120k triangles). A proxy is too coarse for a 0.425 mm lash.
- **Semantic IDs kept apart from filament IDs** (lash, brow and hair are all black but stay separate parts).
- **Bounded art warp:** camera pose first; local warp capped at <= 0.40 mm with det(J) > 0.5. A larger mismatch is
  flagged as "follow clay or follow art?", never warped away.
- **Lash:** +0.425 mm on the skin side (agrees with ChatGPT and our rule). Widen only if the coupon shows dropouts.
- **Art targets:** SAM2 for macro regions; a vector trace and anchors for eyes, brows and lips, confirmed once.
- **G-code check:** ChatGPT's state machine + per-layer slab sweep + ray cast. It beats capsule tubes.
- **One compile:** all fields and curves go into one multi-label field Phi on the 2M mesh, then one exact cut.

## 2. The A-to-Z auto-checker: 14 checks (runtime ~35-55 s, plus the slice)
| # | Check | Threshold (to calibrate on past circles and the coupon) |
|---|---|---|
| 1 | Topology: 2 faces per edge, winding, degenerate faces, T-junctions, volume change | all 0; dV/V < 1e-5 |
| 2 | Unlabelled faces / tool id valid in the decoded 3MF | 0 |
| 3 | Islands (edge-connected, area) + necks (geodesic erosion r 0.20 splits a component) | 0 < 0.5 mm²; 0 necks < 0.40 mm (whitelist prongs) |
| 4 | Band width: cross-sections every 0.05 mm along the lash/border guides | lash 0.40-0.45 outside the caps, 0 gaps; border ± 5 % |
| 5 | Edge roughness: 24 azimuths x 3 elevations; quadratic fit over 0.4 mm | p95 residual <= 0.03 mm; <= 2 zig-zag reversals/mm (relaxed on hair-hair edges) |
| 6 | Art fidelity per feature: bidirectional contour distance + corner shift | median <= 0.08, p95 <= 0.15, no 0.3 mm arc > 0.20; corners <= 0.15 mm |
| 7 | Paint follows relief: distance to the curvature valley/ridge where tagged follow_clay | p95 <= 0.15, max <= 0.25 mm (where curvature exceeds noise) |
| 8 | **Eye symmetry and gaze:** mirror across the head's symmetry plane | iris area diff <= 8 %, opening height diff <= 0.15 mm, gaze divergence <= 3° (vs the art's own L/R ratio) |
| 9 | **Forbidden contacts:** semantic adjacency graph vs a matrix (iris-skin, hair-sclera, lip-hair, ...) | 0 shared edge length |
| 10 | **Hidden zones:** cameras at the back of the head, under the chin, behind and inside the ears, armpits, neck folds; arcs never seen with cos > 0.5 | 0 stray labels; spawn a normal camera for unseen arcs |
| 11 | Decoded 3MF vs intended (independent parser, 3 points per face) | 0 mismatches |
| 12 | Orca segmentation diff: outer-wall contours per layer vs the 3MF slice | no sustained shift > 0.20 mm, no feature dropped |
| 13 | As-printed G-code: outer-wall slabs per layer/tool, ray cast vs intended | dropout <= 0.60 mm; diff blob <= 0.5 mm²; no rogue tool per Z band; dots < 1.2 mm = warn |
| 14 | **Regression lock:** 50k fixed (face, barycentric) probes in accepted regions outside the edit corridor | 0 changes |

- **Fixtures:**
  - every past human circle -> circles.json (view, bbox, 3D hit, feature, defect type);
  - a hit = a warning within 1.5 mm in 3D;
  - calibrate the thresholds for checks 5/6/7/13 to >= 95 % recall on P0/P1 faults, <= 3 false alarms per figurine,
    split by figurine.
- **One-page HTML report:**
  - a PASS/FAIL banner and 14 pills;
  - a strip of art | warped-art overlay | 3MF render | G-code render;
  - the top-5 worst crops, each with an arrow, the value and the threshold;
  - an 8-angle 3MF vs G-code sheet.

## 3. Round 1 right
- **A pre-colour gate.** Before colouring, the human:
  - confirms the auto-traced hero curves (eyes, iris, brow, lips) on the art and clay, 0-4 nudges;
  - drops 2-3 seed clicks on ambiguous unseen arcs (sideburn end, behind the ear, the nape);
  - picks follow-clay or follow-art for any mismatch > 0.35 mm.

## 4. Code (in the owner's paste; re-implement and verify, do not trust as-is)
- **(a) Multi-label isoline cut.**
  - Per-vertex fields Phi (N x K); triangles whose 3 vertices share the argmax are copied (~96 %).
  - The others are clipped in barycentric space by the half-spaces phi_k - phi_j >= 0.
  - Edge crossings are cached by (min, max) vertex id, so no T-junctions; snap eps 1e-3, so no slivers.
- **(b) G-code parser:**
  - a state machine (G90/91, M82/83, G92, T, ;TYPE:Outer wall, ;WIDTH, ;HEIGHT);
  - Shapely buffers per (z, tool) -> extruded slabs -> Open3D RaycastingScene;
  - compare the printed tool image with the intended one.
- **(c) Edge roughness:**
  - cv2 contours per label, resampled 0.05 mm, local quadratic over 0.4 mm, corners > 40° excluded, sign reversals
    per mm;
  - bidirectional contour distance with cKDTree.
- **Speed:** Numba for the adjacency, flood fill and cut loops; Clipper2 if the Shapely union is slow; skip custom
  CUDA.

## 5. New methods, Gemini's ranking
1. **SAM2 video propagation** round a 36-frame turntable of the clay/texture render (prompt the front frame, track
   the hairline and ears round the head). ~3 GB VRAM, ~15 s.
2. **De-shading the Tripo texture:** regress L* against diffuse lighting + AO and divide it out, so shadowed skin
   stops reading as brow or hair.
3. **Geodesic exponential-map (decal/tattoo) projection** of the art around each feature centre (potpourri3d Vector
   Heat log map): no foreshortening on curved skin.
4. **Dental-CAD margin method:** a harmonic field u between inside/outside seeds, the u = 0.5 isoline snapped into
   the curvature valley (brow pads, jewellery rims, ear roots).
5. **Thickness bake** (inverted-normal AO) to separate thin ears from hair masses.
6. **Turnaround art before Tripo** (front + side + back): the best upstream fix.
- **Will NOT work:** neural fields / 3DGS texture recovery (blur, no hard widths); multi-view diffusion for projection
  (shifts features 1-3 mm).

## Gemini round 3 (2026-12-14 afternoon): zip `sculpt_paint_round3`
- Unpacked locally in `external/gemini_round3/` (git-excluded).
- 1,872 lines of pure numpy/scipy: relief_seg (socket-safe base surface + relief), eyeball_fit (occluded sphere, lower-lid rule), hair_strands, surface_snake, sliver_gate (ignores input slivers, rejects only slivers created by the cut), paint_follows_clay QA, and a pipeline with locked layers and a regression lock.
- Its own 7 synthetic tests (28k-face synthetic head) PASS on this PC; I ran them myself.
- Trial running on the real couple heads: stage 3 (rejected by the owner) vs 4c (clay-traced). Is the check a usable gate?
