# Codex-figurine Pipeline Technical Audit

**Scope:** Audit-only assessment of `tejassparky2/Codex-figurine` (inspected at `claude/family-00025` `7ab9567`, ancestor `main` `f18bb41`).  
**Objective:** Understand the full geometry, color segmentation, approved-image matching, Snapmaker U1 filament assignment, and 3MF verification pipeline, and identify the **five most important opportunities** to improve automatic color accuracy and reduce manual intervention without paid APIs or non-commercial dependencies.

---

## 1. End-to-End Pipeline Map & Empirical Baseline

| Pillar | Shared / Canonical Modules | Per-Job Ad-Hoc Copies & Legacy Code | Measured Reality Across Repo Jobs |
|---|---|---|---|
| **1. Geometry processing** | `wedding-u1-skill/coloring/make_printable.py`, `split_planes.py`, `sample_texture.py`, `part_lock.py`, `thin_network_lock.py`, `contour_split.py` | `codex works/contour_split.py` (divergent keep-mask); `claude works/family-00025/tools/prep.py`, `roundify.py`, `flatten.py`; `claude works/man-with-drink-r2/tools/remove_lower_teeth.py`; `man-with-drink-r4/tools/match_head.py`, `lift_ears.py` | Watertightness and `contour_split.py` (6.5 s / 1M faces) are solid. However, `sample_texture.py` uses `k=8` centroid KD-tree + nearest-pixel truncation, `split_planes.py` runs a Python loop over 1M faces, `contour_split.py --protect-folds` is untested/disabled (`default=0`), and `roundify.py`'s conforming local refinement + SDF cutter is stranded in one job folder. |
| **2. Color segmentation** | `wedding-u1-skill/coloring/crease_snap.py`; unused toolkit gems in `wedding-u1-skill/toolkit/scripts/clean_colorize.py` (`deshade`, `vertex_ao`, `solve`) and `sculpt_features.py` (`edge_curvature`, `shadow_islands`, `Eye`, `grow_to_crease`) | Copy-pasted `label.py`, `detail.py`, `faces.py`, `eyes.py`, `leakfix.py`, `hairedge.py`, `finalize.py` across `man-with-drink*`, `couple-army-doctor`, `family-00025`; `wedding-u1-skill/reviewed/paint.py`, `leak_audit.py`; `codex works/wedding_contacts.py` | **Largest source of manual work.** Every job hand-types `PROTO` hex tables, XYZ `allowed` boxes, and 2D eye/brow/mouth coordinates. Modern job `label.py` scripts ignore `clean_colorize.deshade()`, `sculpt_features.shadow_islands()`, and smoothed `edge_curvature()`, resulting in baked-shadow dark patches, hairline/beard leaks, and 4–16 owner review commits per model. |
| **3. Approved-image matching** | `wedding-u1-skill/coloring/approved_match.py`, `approved_match_selftest.py`, `scoreboard/score.py` | `jobs/wedding-couple/judge/`, `jobs/man-with-drink/judge/` | **0 real-job gate PASSes** (`scoreboard/SCOREBOARD.md`: wedding Codex = `FAIL 0.695%`, man-with-drink Claude = `CANNOT_JUDGE 6.738% ambiguous`, man-with-drink-r2 = `FAIL 1.868%`). `classify()` mixes raw stock filament hexes into anchored slots, `run_view()` runs grayscale optical flow between unlit flat patches and shaded photos (saturating the 2.0 mm cap), `load_model()` ignores build transforms, and approved-image labels never feed back into 3D coloring. |
| **4. Snapmaker U1 filament assignment** | `wedding-u1-skill/scripts/layer_colors.py` (passive upright CSV checker, ≤8 slots) | Bespoke `export.py` / `export_couple.py` / `export_family.py` / `reviewed/export.py`; wedding-hardcoded `codex works/tilted_wedding.py` | Every job hand-engineers spool starts, pause heights (`S1/S2/S3`, `PAUSE`, `SWAP`), and hand-paint fallback masks. Tilting a model −34.5° turned a +2.7 mm upright gap into a 7.7 mm overlap (`codex works/tilted-print.md`), yet no orientation-aware swap optimizer or generic 3MF exporter exists. |
| **5. 3MF verification** | `wedding-u1-skill/scripts/verify.py` (hash-compare legacy expected/), `compare_orca_paint.py`, `layer_colors.py`, `coloring/front_preview.py`, `approved_match.py` | Copy-pasted inline regex assertions in every `export*.py`; wedding-specific `reviewed/report.py` | 3MF reading is re-implemented 5+ times with regexes and mismatched slot caps (8 vs 16 slots); none decode Orca `TriangleSelector` brush-split paint trees; no generic check verifies finish-guide vs U1-print swap equivalence, self-intersections, or nozzle-width printability (`0.16 mm²` / `0.40 mm`); **zero `regression/` suites exist** despite `FIGURINE-AGENT-PROMPT.md §9.2`. |

---

## 2. Five Most Important Opportunities

Ranked by combined impact on **(a) automatic color accuracy** and **(b) reduction of manual intervention**.

---

### Opportunity 1 — Fix & Close the Loop on Approved-Image Matching (`approved_match.py` Calibration + Approved-Image-to-3D Unary Transfer)

#### Existing Files & Functions Involved
- `wedding-u1-skill/coloring/approved_match.py`: `load_model()` (L44–67), `foreground()` (L118–138), `solve_camera()` (L141–192), `classify()` (L203–298), `run_view()` (L308–501)
- `wedding-u1-skill/coloring/approved_match_selftest.py` (L1–90)
- `scoreboard/score.py`: `run()` (L54–123)
- `claude works/*/tools/label.py` (currently GLB-texture-only, completely disconnected from approved images)
- `jobs/man-with-drink/judge/anchors.json`, `jobs/wedding-couple/judge/anchors.json`, `scoreboard/runs/*/round-1/*/view1/report.json`

#### Failure Addressed
1. **The approval gate misfires on real jobs and blocks automated iteration:**
   - **Palette-swatch pollution in `classify()` (L207–229):** Even when `@x,y,r` anchors are provided for a slot, `classify()` always prepends the raw filament swatch hex `h` (`for hx in [h] + extra.get(str(k + 1), []):`) and runs `CHECK ANCHOR` against raw plastic swatches (L220–226). On `man-with-drink`, orange-tinted photo skin (`#F08949`, `#FDA259`) is closer in Lab to stock whisky filament (`#F9A800`, slot 4) than to stock Apricot (`#E6BAA8`, slot 1). Every skin pixel therefore competes with slot 4's raw hex, flagging **7/12 valid anchors as `suspect_anchors`**, driving `ambiguous_pct = 6.738%` (`> 5%` -> `CANNOT_JUDGE`), and mislabeling `244.9 mm²` of skin as whisky (slot 4 IoU = `0.0672`). The exact same defect occurs in `man-with-drink-r2` (slot 4 IoU = `0.0139`, slot 5 IoU = `0.1284`, 103 reported patches).
   - **Unlit-vs-shaded optical flow in `run_view()` (L326–337):** `DISOpticalFlow` computes grayscale flow between `model_look` (flat, unlit per-slot color blocks) and `img` (fully shaded 3D render/photo). Lighting gradients and shadows in `img` are misinterpreted as geometric warp, saturating the 2.0 mm cap (`p95 = 2.0 mm`, `median = 1.48–1.54 mm` on both scoreboard runs) or causing `local alignment rejected` (`man-with-drink-r2`).
   - **White-on-white background erosion in `foreground()` (L123–138):** Border-median `ΔLab > 7` clips ivory/white garments on white backdrops (bride braid/feather, `PLAYBOOK §4.7`).
   - **Transform-blind 3MF loading (`load_model()`, L53–63):** Ignores `<build><item transform="...">` and rejects `TriangleSelector` brush-split strings.
2. **One-way street ignores the color truth during 3D labeling:** `FIGURINE-AGENT-PROMPT.md` Rule 1 states *"The approved image is the colour truth. The GLB texture is only evidence."* Yet `label.py` uses **only** `face_rgb.npy` from the GLB (which routinely has wrong colors — brass frames vs silver, navy bleed onto white shirts, over-orange skin), forcing agents to hand-code `PROTO` hex lists and XYZ `allowed` overrides, and then fix leaks across 4+ rounds after the fact.

#### Recommended Technical Solution
1. **Part A — Calibrate `approved_match.py`:**
   - **Anchor-exclusive slot models:** When a slot has `@x,y,r` anchors (or explicit art-space overrides in `--prototypes`), **exclude the raw filament swatch hex `h`** from `protos` for that slot (retaining `h` only for un-anchored slots). Update `CHECK ANCHOR` to compare each anchor against *other slots' anchor sets* (leave-one-out inter-slot Lab distance / silhouette score), not raw plastic hexes. Add optional per-slot Lab Mahalanobis / multi-anchor weighting so shaded ramps (e.g., lit-to-dark cream) do not bleed into skin.
   - **Shading-consistent local alignment:** Replace flat `model_look` in `run_view()` with a **Lambertian-shaded render of the mesh** (estimating dominant directional + ambient light coefficients by least squares against `img` over confident foreground pixels) *plus* silhouette signed-distance / edge-magnitude alignment before running `DISOpticalFlow`. Keep the strict monotonic agreement gate (`after > before`) and record flow magnitude per region.
   - **Model-guided foreground refinement:** For white-on-white images without alpha/`--mask`, run a 2-pass GrabCut / border-connected flood-fill seeded by the coarse silhouette from `solve_camera()` (zero non-commercial ML weights required).
2. **Part B — Close the loop into 3D labeling (`coloring/project_approved.py`):**
   - Given the solved camera and calibrated approved-image per-pixel slot probabilities `P_art(u, v, k)` from `approved_match.py`, rasterize depth-tested triangle IDs `ids` and accumulate per-face approved-image evidence **strictly on reliable interior pixels**:
     - erode `target` boundaries by `0.5–0.8 mm` (eliminating the ~1 mm art-vs-geometry boundary misregistration noted in `PLAYBOOK §4.5/§5`),
     - weight by viewing angle `w_view = max(0, -n_face · view_dir)^2` and pixel confidence `gapmap`.
   - **Self-calibrating hidden-side transfer:** For every visible face with high-confidence approved label `k`, collect its de-shaded GLB `face_rgb` Lab vector to automatically fit multi-prototype Lab clusters (`k-means++`, 3–6 prototypes per slot) for the GLB texture. Hidden back/side faces then use those automatically calibrated GLB prototypes (or multi-model consensus when 2–3 GLBs exist), while visible interior faces combine approved-image unaries + de-shaded GLB unaries inside the crease-aware graph cut (Opportunity 2). This eliminates manual `PROTO` hex curation and fixes GLB-vs-approved color disagreements (brass→silver frames, smeared back tees) automatically.

#### Implementation Difficulty & Potential Regression Risks
- **Difficulty:** **Low–Medium** (Part A: ~1–2 days, ~80–120 lines in `approved_match.py`, zero new dependencies; Part B: ~2–3 days for `project_approved.py` + graph-cut integration).
- **Regression Risks & Mitigations:**
  - *Risk 1 (Gate softening):* Loosening anchor checks or flow alignment could let real leaks pass silently. **Mitigation:** Assert `approved_match_selftest.py` continues to PASS clean guides and FAIL planted 30-face (`6.8 mm²`) and 1,500-face leaks within `< 0.8 mm`, and test against planted synthetic color swaps on `man-with-drink` and `wedding-couple`.
  - *Risk 2 (Art-vs-geometry boundary bleed during 3D projection):* Directly projecting raw approved-image pixels paints across silhouettes/nose bridges by ~1 mm (`PLAYBOOK §5`). **Mitigation:** Never apply projected labels directly; erode 0.5–0.8 mm from label/depth discontinuities, down-weight grazing normals (`n·v < 0.35`), and feed strictly as soft unary priors into the crease-aware graph cut so **3D geometry places the exact edge**.
  - *Risk 3 (Stock overrides not painted into approved image):* As on `man-with-drink` (clear glass vs silver filament), un-edited customer photos disagree with owner filament overrides. **Mitigation:** Enforce `FIGURINE-AGENT-PROMPT.md §1.1` (override masks/edits) and support an explicit `--ignore-slot` or `--override-map` flag only for diagnostic runs, never for official gate PASS.

#### How to Test Against Existing Models
1. **Self-test regression:** Run `python -I wedding-u1-skill/coloring/approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf <tmp>` at `--patch-faces 1500` and `--patch-faces 30`; require `PASS` on clean, `FAIL` within `< 0.8 mm` on both planted leaks, and camera error `< 0.2°`.
2. **Existing scoreboard benchmarks:** Re-run `approved_match.py` on:
   - `Wedding-150mm-reviewed-paint-guide.3mf`, `Wedding-leak-candidate-guide.3mf`, and `codex works/Wedding-contours-guide.3mf` against `jobs/wedding-couple/judge/`; verify ranking order stays `contours < reviewed < leak-candidate`, false `suspect_anchors` drop from `2 -> 0`, and `shape_drift_mm.p95` drops well below the 2.0 mm saturation ceiling.
   - `claude works/man-with-drink/out/Man-with-drink-220mm-finish-guide.3mf` and `claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf` against `jobs/man-with-drink/judge/` and `man-with-drink-r2/judge/`; verify `ambiguous_pct` drops from `6.74% -> < 2%` (resolving `CANNOT_JUDGE`), false skin-as-whisky `suspect_anchors` drop from `7 -> 0`, and `local_align` succeeds cleanly on `r2`.
3. **Closed-loop 3D labeling A/B:** On `wedding-couple` (`wedding-u1-skill/inputs/source.glb`) and `man-with-drink-r2` (`inputs-raw/man-with-drink.glb`), compare automated `project_approved.py` + graph cut (with zero hand-typed `PROTO` hexes) against the existing manual `broad.npy` / `final.npy` on per-slot IoU and gate `hard_mismatch_pct`.

---

### Opportunity 2 — Unified De-Shading, Multi-Ring Crease + ΔLab-Gradient Graph Cut, and Automatic Geometry Locks (`auto_label.py`, `crease_snap.py`, `part_lock.py`, `contour_split.py`)

#### Existing Files & Functions Involved
- `wedding-u1-skill/coloring/sample_texture.py` (L1–36)
- `wedding-u1-skill/coloring/crease_snap.py` (L1–29)
- `wedding-u1-skill/coloring/part_lock.py` (L1–37) & `thin_network_lock.py` (L1–23)
- `wedding-u1-skill/coloring/contour_split.py` (L35–63) & `codex works/contour_split.py` (L53–63)
- `wedding-u1-skill/toolkit/scripts/clean_colorize.py`: `vertex_ao()` (L131–139), `isotonic()` (L142–151), `deshade()` (L154–183), `solve()` (L70–119)
- `wedding-u1-skill/toolkit/scripts/sculpt_features.py`: `smooth_vertex_normals()` (L56–62), `edge_curvature()` (L65–75), `face_mean_curvature()` (L78–87), `shadow_islands()` (L619–676), `grow_to_crease()` (L560–602)
- Ad-hoc job scripts replaced/consolidated: `claude works/*/tools/label.py`, `leakfix.py`, `hairedge.py`, `finalize.py`, `codex works/wedding_contacts.py`

#### Failure Addressed
1. **Baked ambient occlusion and shadow islands are completely unaddressed in the active pipeline:** Although `clean_colorize.py` already implements isotonic AO-calibrated `deshade()` and `sculpt_features.py` implements `shadow_islands()` (which catches dark shadow patches under drapes, collars, arms, and shoe soles), **none of the modern jobs (`man-with-drink-r2`, `couple-army-doctor`, `family-00025`) call them** because `clean_colorize.py` writes colorgroup 3MFs and expects single-hex palettes. Every job therefore suffers from shadow-induced black/skin patches (e.g., 1,268 black faces on the `man-with-drink-r2` tumbler foot in `finalize.py:43`, dark shadows on the dad's T-shirt and mother's cheek in `family-00025`, and shaded cream trousers turning skin-colored on `wedding-couple`).
2. **Single-edge dihedral weights fail on Tripo's ~0.18 mm tessellation AND miss smooth-surface color boundaries:** `label.py`, `crease_snap.py:18-19`, `part_lock.py:27-28`, `leakfix.py:29-31`, and `hairedge.py:24-25` all compute boundary weights from raw per-edge `m.face_adjacency_angles`. Yet `sculpt_features.py:66-68` explicitly notes that on ~0.18 mm Tripo faces a real crease spans 3–5 edges, so single-edge dihedrals under-detect smooth sculpted folds (hair side walls, collars, cuffs). Conversely, on smooth surfaces with no crease (flat garment borders, sleeve cuffs, wrist/garland contacts, hairlines), omitting a ΔLab color-gradient term lets boundaries drift away from painted edges — forcing `codex works/wedding_contacts.py` (8 manually traced polygons) and `family-00025/tools/hairedge.py` (which fell back to unweighted `w = LAM * Ln` shortest-boundary smoothing and accidentally **ate the eyebrows and dad's lips**, triggering 4 more owner fix commits!).
3. **Every geometric part lock and thin-network lock requires hand-measured XYZ boxes:** `thin_network_lock.py` and `part_lock.py` proved huge wins on glasses frames (29,673 faces) and thumb-on-trousers (914 faces), but remain unused on `couple-army-doctor` and `family-00025` because an agent must manually measure `x0 x1 y0 y1 z0 z1 thin_mm thick_mm` on gridded renders for every contact.
4. **Texture sampling & contour splitting loose ends:** `sample_texture.py:19-33` uses a `k=8` triangle-centroid KD-tree (which can miss large/skinny triangles) and nearest-pixel integer truncation (`int((1-u[:,1])*th)`) instead of bilinear filtering; `contour_split.py` has `--protect-folds` uncalibrated (using raw dihedrals, `default=0`) and duplicates `codex works/contour_split.py`'s faster `connected_components` keep-mask.

#### Recommended Technical Solution
1. **Per-face AO de-shading (`coloring/deshade.py`):** Port `clean_colorize.deshade()` + `vertex_ao()` (32-ray embree hemisphere AO cached in `ao.npy`) to operate directly on `printable.npz` + `face_rgb.npy` with multi-prototype palettes, followed by `sculpt_features.shadow_islands()` as a soft unary re-solve (never deleting protected facial features). Also upgrade `sample_texture.py` to bilinear texture lookup + `trimesh.proximity.closest_point` (or embree surface queries) for clean seam-free face sampling.
2. **Upgraded pairwise edge weights across `auto_label.py`, `crease_snap.py`, and `part_lock.py`:**
   - Replace raw single-edge `face_adjacency_angles` with **multi-ring smoothed normal curvature** `kappa = edge_curvature(mesh, iters=3)` (concave fold factor `exp(-(max(0, -kappa)/k0)^2)`), matching `sculpt_features.py:65-108`.
   - Combine with a **bounded texture-gradient modulation** from de-shaded Lab (`beta_min + (1 - beta_min) * exp(-0.5 * (ΔLab / sigma_c)^2)`, with `beta_min ≈ 0.25`, `sigma_c ≈ 12`) so boundaries snap to sculpted concave creases first and fall back to crisp color edges on smooth surfaces (`codex works/wedding_contacts.py:30`, `history/Figurine multicolor coloring tools.md:128`).
   - Generalize `hairedge.py` into a **feature-preserving raised-part snap** (`--grow-raised`) using `sculpt_features.grow_to_crease()` + local normal roughness (`hairedge.py:74-96`) with **automatic thin-feature protection** (protecting narrow/small islands `< 8 mm²` or high-aspect-ratio strips so brows, lashes, and lips can never be swallowed by boundary shortening!).
3. **Whole-mesh cached cone thickness & automatic contact/thin-network discovery (`coloring/auto_locks.py`):**
   - Compute 9-ray cone thickness once across the whole mesh (cached in `thickness.npy`, ~4–8 s on 1M faces with embree).
   - **Auto-detect thin networks:** Connected components with `thickness < 1.5–2.0 mm` and `>= 300 faces` whose perimeter touches a contrasting body label (e.g., glasses frames, wire straps, bead necklaces) are automatically surfaced as lock candidates (assigned their dominant/approved interior color).
   - **Auto-detect thin-vs-thick contacts:** Along every current label boundary, measure the thickness jump `Δthickness` between 3-ring interiors on either side across a concave crease (`kappa < -0.5`). Any boundary component with a bimodal thickness ratio (`thick_side / thin_side >= 1.8`, e.g. thumb/hand vs clothes, ear vs hair) automatically triggers a local `part_lock` binary min-cut without manual XYZ bounding boxes.
4. **Consolidate `contour_split.py`:** Merge `codex works/contour_split.py`'s `connected_components` keep-mask into `wedding-u1-skill/coloring/contour_split.py`, upgrade `--protect-folds` to use smoothed `edge_curvature`, and A/B-test default fold protection (`k0` threshold) so smooth contours never pull off sharp concave creases (hairlines, collars, hems).

#### Implementation Difficulty & Potential Regression Risks
- **Difficulty:** **Medium** (~3–5 days total, cleanly modularized into `deshade.py`, `auto_label.py`, `auto_locks.py`, and targeted upgrades to `crease_snap.py` / `contour_split.py`).
- **Regression Risks & Mitigations:**
  - *Risk 1 (Over-deshading dark garments or dark hair):* Aggressive AO division can brighten genuine dark recessed parts (e.g., black hair under a hood or dark maroon folds). **Mitigation:** Follow `clean_colorize.deshade()`'s mid-tone calibration filter (`22 < L < 88`), cap inverse factor `r >= 0.45`, and validate `strength ∈ {0.0, 0.5, 0.8, 1.0}` via A/B.
  - *Risk 2 (False-positive auto thin-network locks on thin ears/fingers/coattails):* Ear tips and fingertips can be `< 2 mm` thick. **Mitigation:** Require thin-network auto-lock candidates to satisfy a strict **max-diameter + low-width-variance** check (`p90(thickness) < 1.8 mm`, high boundary-to-area ratio) OR emit a candidate JSON/preview overlay when confidence is borderline.
  - *Risk 3 (Texture gradient locking onto shadow edges):* Adding `ΔLab` to pairwise weights could snap onto hard cast-shadow borders if applied before de-shading. **Mitigation:** Compute `ΔLab` using chroma-weighted Lab (`[0.35*L, a, b]`) on the **de-shaded** face colors only.

#### How to Test Against Existing Models
Run an ablation matrix (baseline `label.py` vs `+deshade` vs `+smoothed_curvature+ΔLab` vs `+auto_locks` vs `+protect_folds`) using **zero manual XYZ leak/contact scripts** on all four repo jobs:
1. **`man-with-drink-r2`:** Measure broad-pass + auto-lock accuracy against final verified `out/finish_slots.npy` (specifically: glasses frame recall/precision without manual box, thumb-on-trouser leak faces, tumbler foot black-shadow faces eliminated without `finalize.py:43`, hair side-wall skin faces eliminated without manual `hairedge.py`).
2. **`wedding-couple`:** Run on `wedding-u1-skill/inputs/source.glb` + reviewed baseline; verify whether `auto_locks` + `ΔLab`-weighted `crease_snap` reduces bride-hand / groom-cuff / garland leaks on `jobs/wedding-couple/judge/` relative to `0.859%` (reviewed) and `0.695%` (manual `wedding_contacts.py`).
3. **`family-00025` & `couple-army-doctor`:** Measure face-level agreement against their verified `final.npy`, specifically confirming **zero brow/lip erosion** (the exact regression that happened in `family-00025/tools/hairedge.py`) and clean hairlines/sleeves.

---

### Opportunity 3 — Automated Landmark-Guided Facial Feature Pipeline with Exact Conforming SDF Cuts (`auto_face.py` + `sdf_cut.py`)

#### Existing Files & Functions Involved
- `claude works/man-with-drink-r2/tools/detail.py` (`solid()`, `EYES`, `TEETH`, L15–76) & `facecam.py`
- `claude works/couple-army-doctor/tools/faces.py` (L1–50) & `eyes.py` (L1–63)
- `claude works/family-00025/tools/eyes.py` (`EYES_TRIED` failure comment L24–27, clay-brow high-pass L58–81), `dots.py`, `hairedge.py` (dad lip protection L36–61), `roundify.py` (`refine()`, `sdf_cut()`, `circle()`, L18–222)
- `wedding-u1-skill/toolkit/scripts/sculpt_features.py` (`grow_sphere()`, `eye_opening()`, `Eye`, `lips_region()`, L163–556 & L706–800)
- `wedding-u1-skill/history/Figurine multicolor coloring tools.md` (L150–195: MediaPipe Face Landmarker local test & commercial license audit)

#### Failure Addressed
1. **Facial features dominate manual labor and owner review rounds across EVERY figurine:**
   - `man-with-drink` required 4+ review rounds and 30+ commits across `detail.py`, `remove_lower_teeth.py`, `redraw_brows.py`, `cut_mouth.py`, `art_mouth.py`, `hollow_mouth.py`, manually tracing 16–20 polygon vertices per eye and mouth on 60–120 px/mm gridded PNG crops.
   - `couple-army-doctor` required hand-tuned `FACES` ellipses (`faces.py:14-15`) and hand-measured eye centers/angles/half-widths (`eyes.py:14-17`) because broad labeling merged eyes with brows and dropped faint brows.
   - `family-00025` required **10+ owner-feedback commits** across `eyes.py`, `dots.py`, `hairedge.py`, and `roundify.py`: crude 2D-ellipse construction (`EYES_TRIED`) turned small 1.2–1.9 mm eyes into black blobs (`eyes.py:24-25`), baby eyebrows vanished (`235be9e`), then missed the clay brow sculpt (`3526e3f`), then looked jagged (`ffa885f`), and dad's pupils looked smaller than mom's (`0de72bc`).
2. **Hard-won geometric solutions are trapped inside one-off job scripts:** `family-00025/tools/roundify.py` finally cracked clean small-scale eyes, brows, and bindis via conforming red-green local refinement (`refine()`) + exact marching-triangles signed-distance cuts (`sdf_cut()`, `circle()`), and `family-00025/tools/eyes.py:58-81` cracked clay-sculpted brow detection via local surface high-pass — yet neither exists in `wedding-u1-skill/coloring/`. Meanwhile `sculpt_features.py`'s 3D sphere-fit `eye_opening()` is never invoked by modern jobs.

#### Recommended Technical Solution
1. **Promote `sdf_cut.py` into `wedding-u1-skill/coloring/sdf_cut.py`:**
   - Extract and vectorize `roundify.py`'s `refine()`, `sdf_cut()`, and `circle()` into a reusable geometry module with strict assertions (`is_watertight`, `is_winding_consistent`, `body_count` unchanged, `edges_unique_inverse == 2`, relative area unchanged to `1e-6`).
   - Support arbitrary 2D-charted polygons, tapered arcs (brows/lash lines), and exact circles (irises, catchlights, bindis/dots) cut cleanly into the mesh **after** `contour_split.py` (or protected via `--keep` so `contour_split` never distorts exact circles).
2. **Build `wedding-u1-skill/coloring/auto_face.py` (Apache-2.0 MediaPipe + 3D Sculpt Fusion):**
   - **Commercial-safe landmarking:** Render an auto-framed orthographic front view of each detected head (using existing `front_preview` / `Raster` EGL renderer, hiding any detected `thin_network_lock` glasses frame first as in `facecam.py`!). Run **MediaPipe Face Landmarker** (Apache-2.0, CPU wheel, already verified 3/3 on this repo's Tripo renders *including behind thick glasses* in `history/Figurine multicolor coloring tools.md:156-162`; explicitly **avoid** CelebAMask-HQ BiSeNet due to non-commercial weight terms).
   - **Depth-tested 2D→3D seed projection:** Back-project MediaPipe's eye contours, iris centers (landmarks 468/473), brow polylines, mouth/lip contours, and glabella/forehead bindi point through the depth-tested triangle-ID raster onto 3D mesh surfaces.
   - **Sculpt-first refinement (honoring `PLAYBOOK §1` standing orders):**
     - **Eyes:** Feed each 3D eye seed into `sculpt_features.eye_opening()` to snap the sclera opening to the sculpted lid-rim crease; if the mesh lacks a sculpted eyeball (`not eye.ok`, common on tiny 150 mm multi-person faces), fall back to the MediaPipe eye-contour spline projected onto the local tangent chart. Enforce **equal iris radii per person** (`roundify.py:146-156`), shared horizontal gaze offset, `--style realistic` (white sclera + dark iris + 0.22–0.40 mm upper lash line, **no catchlight, no wing**) vs `--style stylized` (adds catchlight dot), and nozzle-aware scaling (below ~1.4 mm opening height, flag or simplify automatically).
     - **Brows:** Inside the MediaPipe brow band above each eye, fuse local surface high-pass elevation (`family-00025/tools/eyes.py:63-80` — catching raised clay brows even when faint in texture!) with texture lightness drop, fit a smooth Gaussian-smoothed tapered envelope (`roundify.py:187-207`), and cut via `sdf_cut.py`.
     - **Mouth & lips:** Enforce `PLAYBOOK §1` automatically: **never black inside a mouth**; lock lip skin from beard/hair passes (preventing the `family-00025` lip-swallowing bug); default to **upper teeth only** inside the MediaPipe inner-mouth polygon intersected with low-chroma texture (`chroma < 40`, `detail.py:55`), or closed-smile skin if no low-chroma tooth region is detected.
   - **Declarative `face_spec.json` escape hatch:** Emit all detected 3D eye/brow/mouth/dot primitives to `face_spec.json` and render a gridded verification sheet before cutting. If an owner asks to adjust iris radius or open a lid by 0.3 mm, the agent tweaks one number in JSON instead of writing custom Python geometry code.

#### Implementation Difficulty & Potential Regression Risks
- **Difficulty:** **Medium–High** (~4–6 days: 1 day to extract/vectorize/test `sdf_cut.py`; 3–4 days for MediaPipe integration, multi-head cropping for couples/families, sculpt-fusion fallback, and `face_spec.json` schema).
- **Regression Risks & Mitigations:**
  - *Risk 1 (MediaPipe misses stylized/caricature or multi-person small faces):* In the repo's local test (`history/Figurine multicolor coloring tools.md:162`), untextured clay found 1/3 faces globally but 3/3 on head crops. **Mitigation:** Run MediaPipe on the textured front render first, then auto-crop individual head bounding regions (from top silhouette peaks / connected head clusters) at 360–560 px per head, and fall back to clay/approved-image projection via the solved `approved_match.py` camera if a face still fails detection.
  - *Risk 2 (Over-refinement exploding triangle count or creating slivers):* `roundify.py:18-56` subdivides locally down to `hmax = 0.05–0.07 mm`. **Mitigation:** Cap refinement iterations and enforce `EPS = 0.012 mm` vertex-snap margin + watertight/non-manifold/area assertions inside `sdf_cut.py`.
  - *Risk 3 (Glasses occlusion or nose-bridge intersection):* Hiding the glasses frame in `facecam.py` requires the `thin_network_lock` mask first. **Mitigation:** Run `auto_locks.py` before `auto_face.py`, pass `--hide-mask frame_mask.npy` to the orthographic face renderer, and always re-apply the frame lock last (`FIGURINE-AGENT-PROMPT.md §1.4`).

#### How to Test Against Existing Models
1. **Conforming `sdf_cut.py` unit test:** Run on `claude works/family-00025/cs.npz` (and `Wedding-150mm-reviewed-paint-guide.3mf`); assert 0 open/non-manifold edges, 1 body, consistent winding, area preserved to `1e-6`, and exact visual/array parity with `family-00025/tools/roundify.py`.
2. **Multi-model face detection & accuracy benchmark (6 faces across 3 styles):**
   - `man-with-drink-r2` (1 caricature face behind thick glasses),
   - `couple-army-doctor` (2 faces, faint female brows, closed male smile vs open female smile),
   - `family-00025` (3 faces: dad with glasses + beard, mom with glasses + bindi, baby with sculpted faint clay brows),
   - `wedding-couple` (2 stylized faces from `wedding-u1-skill/inputs/source.glb`).
   - Measure: face detection recall (target **8/8**), eye-center error vs hand-traced ground truth (target `< 0.4 mm`), iris/sclera/brow IoU vs delivered `final.npy`, and `approved_match.py` face-tile verdict.

---

### Opportunity 4 — Orientation-Aware Snapmaker U1 Filament & Swap-Schedule Optimizer + Canonical 3MF Exporter (`u1_planner.py` + `export_3mf.py`)

#### Existing Files & Functions Involved
- `wedding-u1-skill/scripts/layer_colors.py` (L1–53)
- `wedding-u1-skill/reviewed/export.py` (L1–19)
- `codex works/tilted_wedding.py` (L1–42) & `codex works/tilted-print.md`
- `claude works/man-with-drink-r2/tools/export.py` (L1–59)
- `claude works/couple-army-doctor/tools/export_couple.py` (L1–85)
- `claude works/family-00025/tools/export_family.py` (L1–70)
- `wedding-u1-skill/coloring/split_planes.py` (L1–30) & `contour_split.py` (L52–63)

#### Failure Addressed
1. **Every job manually solves a combinatorial 4-head scheduling puzzle and copy-pastes a 70-line XML exporter:**
   - `man-with-drink` manually hard-coded `SWAP = 120.0` (T4 orange → white).
   - `couple-army-doctor` manually worked out a 3-pause schedule (`S1 = 6.9`, `S2 = 12.0`, `S3 = 88.3` across T1, T3, T2) plus 4 hand-painted accents (`368 mm²` total) and had to split yellow dress faces at `S3 - GAP` manually.
   - `family-00025` went through multiple manual re-assignments (0 pauses -> 1 pause at `PAUSE = 100` for mother bindi -> baby forehead dot pushed to hand-paint because 5 colors met at its height).
2. **Swap heights silently break under tilted print orientations:** `PLAYBOOK §2` and `codex works/tilted-print.md` document that tilting the wedding couple −34.5° about X destroyed both upright swap margins, turning a `+2.7 mm` clean gap into a **`7.7 mm` overlap** (causing ~119 mm of wrong-color outer wall per swap!). Yet `layer_colors.py` only inspects the single transform already in the 3MF, caps at 8 slots (`known = ['4'..'5C']`), and cannot plan or search safe tilt angles.
3. **Unsplit swap boundaries cause jagged edges or clearance violations:** In `couple-army-doctor/tools/export_couple.py:24` (`y & (hi <= S3 - GAP)` vs `hi > S3 - GAP`), triangles straddling the swap height are pushed wholesale into hand-paint white without plane-splitting or `--keep` protection in `contour_split.py`.
4. **Stock filament rules and slicer metadata are manual prose:** Silk gold bed-adhesion rules (supports/wipe tower on white), Apricot preview-vs-slicer hexes (`#DEA485` vs `#E6BAA8`), and 1–16+ slot `paint_color` encodings are duplicated manually across every script's `print_notes` string.

#### Recommended Technical Solution
1. **Create `wedding-u1-skill/coloring/stock_filaments.json` + `u1_planner.py`:**
   - Input: `mesh.npz`, `finish_slots.npy`, slot-to-stock-filament mapping, `heads=4`, target layer heights `(0.08, 0.20)` mm, `gap_mm >= 0.25`, optional orientation `(rx, ry, rz)` or `--tilt-sweep X:-40:40:5`, and optional `max_pauses` / `allow_handpaint_slots`.
   - **Exact interval-scheduling solver (small-scale DP / MILP via `scipy.optimize.milp`, already bundled in SciPy!):**
     - Partition each finish slot's connected components (or height intervals) under the oriented Z coordinate `z' = (R @ v.T)[2]`.
     - Decide for each finish slot/component: assign to a physical head `h ∈ {0,1,2,3}` across its Z-interval, insert a pause swap on head `h` at height `z_swap` (enforcing `z_top(old) + gap <= z_swap <= z_bot(new) - gap` so BOTH 0.08 mm and 0.20 mm layer bands have strictly zero overlap!), OR fall back to a printable base head (white/skin) for hand-painting with cost proportional to surface area (`mm²`), minimizing `(num_pauses, handpaint_mm2)` lexicographically (or via user weights).
     - **Automatic tilt safety report:** Sweep tilts (e.g., `rx ∈ [-40°, +40°]`) and report the exact safe tilt envelope (e.g., `"clean up to ±10° X-tilt; overlaps above 12°"`), directly automating the `PLAYBOOK §2 & §7` tilt check before slicing!
   - **Clean swap-plane splitting:** When a finish color must transition to hand-paint at a cut height `z_cut` (like `couple-army-doctor`'s yellow dress at `S3 - GAP`), `u1_planner.py` outputs the exact `z_cut` heights to vectorised `split_planes.py` (replacing its Python loop at `split_planes.py:15-26` with vectorized NumPy splits) and generates a `--keep` mask around `z_cut ± 0.5 mm` for `contour_split.py`.
2. **Create canonical `wedding-u1-skill/coloring/export_3mf.py`:**
   - Single reusable writer supporting 1–32 Orca `paint_color` codes (`CONST_FILAMENTS`, uppercase hex), proper U1 bed centering (`270 × 270 mm`), `Metadata/project_settings.config`, structured `Metadata/u1_schedule.json` (start spools, pause heights, expected Z ranges, hand-paint mask, orientation, silk-gold support-on-white flag), and human-readable `Metadata/README.txt`.
   - Eliminates all copy-pasted `write()` functions across jobs.

#### Implementation Difficulty & Potential Regression Risks
- **Difficulty:** **Medium** (~3 days: 1.5 days for `u1_planner.py` MILP/interval solver + tilt sweep; 1 day for canonical `export_3mf.py` + `stock_filaments.json`; 0.5 day to vectorize `split_planes.py`).
- **Regression Risks & Mitigations:**
  - *Risk 1 (Solver picks many pauses to save 10 mm² of hand-paint):* Owners prefer 0–2 pauses over 5 pauses for tiny dots. **Mitigation:** Weight each pause heavily (e.g., equivalent to `500–1,000 mm²` of hand-paint, configurable via `--pause-cost-mm2` and `--max-pauses`) and always emit top-3 Pareto plans (0-pause, 1-pause, minimal-hand-paint) for quick owner choice.
  - *Risk 2 (Slicer compatibility regression in Snapmaker Orca 2.4.1):* Adding extra metadata files or changing XML headers could trip Orca's importer (`history/Figurine multicolor coloring tools.md:61`). **Mitigation:** Keep exact XML schema validated on existing delivered U1 3MFs (`Application="Figurine Colorize"`, never `BambuStudio-`), and diff generated 3MF archive structure against `Man-with-drink-U1-220mm.3mf` and `Family-00025-U1-150mm.3mf`.
  - *Risk 3 (Hand-paint base color mismatch):* Printing red/gold/yellow details over black or dark maroon ruins hand-painting (`PLAYBOOK §2`: *"red over black needs primer"*). **Mitigation:** Encode explicit light-base preference (`Pure White` > `Apricot` > never `Black`/`Maroon`/`Navy`) as a hard constraint in `u1_planner.py`.

#### How to Test Against Existing Models
Run `u1_planner.py` + `export_3mf.py` (with zero manual schedule inputs) on all 4 existing finish guides:
1. **`man-with-drink-r2` (`5` finish colors):** Must automatically discover the 1-pause T4 Orange→White plan with `> 40 mm` swap clearance (`102.3 mm .. 149.3 mm`) and `0 mm²` hand-paint.
2. **`couple-army-doctor` (`8` finish colors):** Must match or beat the hand-engineered 3-pause plan (`<= 368 mm²` hand-paint, `>= 0.25 mm` gap on all pauses at 0.08 & 0.20 mm).
3. **`family-00025` (`8` finish colors):** Must automatically generate both the 0-pause plan and the 1-pause (`~100 mm` T4 Navy→Red) plan with exact `>= 0.25 mm` clearance and zero over-head layers.
4. **`Wedding-150mm-reviewed-paint-guide.3mf` (`7` finish colors):** Upright must discover a valid 2-pause schedule; at `-34.5° X` tilt must automatically detect the exact gold/skin and red/black overlaps documented in `codex works/tilted-print.md` and confirm the safe tilt bound `<= 10°`.

---

### Opportunity 5 — Unified 3MF I/O, End-to-End Delivery Verification Gate, and Automated Historical Regression Suite (`io_3mf.py` + `verify_delivery.py` + `run_regressions.py`)

#### Existing Files & Functions Involved
- `wedding-u1-skill/coloring/approved_match.py`: `load_model()` (L44–67)
- `wedding-u1-skill/coloring/front_preview.py` (L9–15)
- `wedding-u1-skill/scripts/layer_colors.py` (L19–53)
- `wedding-u1-skill/scripts/compare_orca_paint.py`: `read_mesh()` (L13–48)
- `wedding-u1-skill/scripts/verify.py` (L1–27)
- `wedding-u1-skill/reviewed/report.py` (L7–12)
- `codex works/tilted_wedding.py` (L9–42)
- `claude works/*/tools/export*.py` (duplicated inline verification assertions)
- Missing `<agent> works/<job>/regression/` directories mandated by `FIGURINE-AGENT-PROMPT.md §9.2` and `CLAUDE.md §6`

#### Failure Addressed
1. **Brittle, duplicated, and mutually inconsistent 3MF readers:** Five separate scripts parse `3D/3dmodel.model` differently:
   - `approved_match.py:53-55` and `front_preview.py:12-14` use raw regexes, **ignore `<build><item transform>`**, and silently diverge on slot caps (`front_preview.py` & `layer_colors.py` crash above 8 slots `5C`; `approved_match.py` supports 16 slots `DC`).
   - **None** of `approved_match.py`, `front_preview.py`, or `layer_colors.py` decode Orca `TriangleSelector` brush-split paint strings, even though `PLAYBOOK §2` warns that saving a brush-edited project in Orca emits `TriangleSelector` trees and once silently repainted **50,276 faces**!
2. **Critical blind spots between "finish guide PASS" and "physical print is right":**
   - `approved_match.py` verifies ONLY the finish guide. No generic tool verifies that the **exported U1 3MF + pause schedule** actually reproduces the finish guide (minus declared hand-paint regions) at 0.08 mm and 0.20 mm layer heights! (Only `reviewed/report.py:12` simulated swaps, hardcoded to wedding heights `36` and `76 mm`.)
   - No verification gate checks **printability constraints from `PLAYBOOK §2`** (`min_island >= 0.16 mm²`, minimum stripe width `>= 0.40 mm`), **0 self-intersections** (critical after `remove_lower_teeth.py` / `match_head.py` / `flatten.py` warps), or **generic G-code outer-wall truth** (currently `codex works/tilted_wedding.py` is hardcoded to wedding slot pairs `[(0,0,4),(1,1,5)]`).
3. **Zero automated regression suite:** Although `FIGURINE-AGENT-PROMPT.md §9.2` requires every owner-found defect to become a regression fixture that the gate must `FAIL` on the defective mesh, **zero `regression/` directories exist anywhere in the repository**, and `scripts/verify.py` only hashes the 6 legacy wedding flat-release files. Consequently, regressions (such as `leak_audit.py` worsening visible front disagreement `0.859% -> 0.932%`, or `hairedge.py` swallowing dad's lips and eyebrows) are only discovered manually.

#### Recommended Technical Solution
1. **Single canonical 3MF reader (`wedding-u1-skill/coloring/io_3mf.py`):**
   - Streaming `expat` parser (adopted from `compare_orca_paint.py:13-48`) that applies `<build><item transform>`, parses `Metadata/project_settings.config` + optional `Metadata/u1_schedule.json`, supports full 1–32 `CONST_FILAMENTS` solid codes, AND decodes Orca `TriangleSelector` nibble trees (porting the documented bit-packing algorithm from `PLAYBOOK §2` / `orca_paint_decode.py` to return dominant per-triangle slot + split-face flag).
   - Refactor `approved_match.py`, `front_preview.py`, `layer_colors.py`, and `compare_orca_paint.py` to call `io_3mf.load_3mf()`.
2. **Unified delivery gate (`wedding-u1-skill/coloring/verify_delivery.py`):**
   - Operates strictly on the **exported** finish-guide 3MF + U1 print 3MF (+ optional `.gcode` and `u1_schedule.json`), producing a single machine-readable `verification.json` covering all 5 verification tiers (`CLAUDE.md:31`):
     1. **Geometry & bed check:** Watertight, 1 body, consistent winding, `0` non-manifold edges, `0` self-intersections (`pymeshlab.get_topological_measures` / `compute_selection_by_self_intersections_per_face`), Z-min on bed (`|z_min| < 0.05 mm`), XY within Snapmaker U1 `270 × 270 mm`.
     2. **Printability & nozzle check:** Connected-component island area check (flag `< 0.16 mm²` islands), boundary-to-area thin-feature warning (flag stripes narrower than nozzle `0.40 mm`), and 0.08 mm + 0.20 mm layer-band head counts (`over_head_count == 0` on U1 3MF).
     3. **Finish-vs-U1 swap simulation:** Apply the declared `u1_schedule.json` pauses (at actual oriented Z) to the decoded U1 3MF triangles, assert zero triangles straddle `[z_pause - gap, z_pause + gap]`, and verify 100% agreement with the decoded finish guide outside the explicitly declared hand-paint regions (reporting exact hand-paint `mm²` per color).
     4. **Optional generalized G-code truth check:** Generalize `codex works/tilted_wedding.py` to read any `u1_schedule.json`, align G-code outer/overhang walls back to the 3MF via rigid ICP, and report real first/last printed layer per head + any overlap/unintended color leakage (like the upper-lip black strip caught by G-code inspection in `PLAYBOOK §2`).
3. **Seed & automate historical regression suite (`wedding-u1-skill/coloring/run_regressions.py`):**
   - Create permanent regression fixtures using existing repo models (no new assets required):
     - `wedding-couple`: reviewed vs leak-candidate vs contour-split (assert `contours` beats `reviewed`, planted hand/cuff leaks FAIL).
     - `man-with-drink-r2`: planted glasses skin patch, thumb-on-trouser leak, black-mouth interior, and hair side-wall skin leak (assert gate FAILs each bad state and PASSes fixed state).
     - `family-00025` & `couple-army-doctor`: swap-clearance violation test (assert `verify_delivery.py` rejects a straddling pause), brow/lip erosion check, and brush-split `TriangleSelector` round-trip test.

#### Implementation Difficulty & Potential Regression Risks
- **Difficulty:** **Low–Medium** (~2–3 days: 1 day for `io_3mf.py` + `TriangleSelector` decoder + wiring; 1 day for `verify_delivery.py`; 0.5–1 day to seed `run_regressions.py`).
- **Regression Risks & Mitigations:**
  - *Risk 1 (PyMeshLab self-intersection check runtime on 1M+ face meshes):* Exact self-intersection detection can take 10–30 s on 1.2M triangles. **Mitigation:** Run bounding-box/localized check or make full PyMeshLab self-intersection check default-on with `--fast` opt-out during inner loops, always mandatory at final export.
  - *Risk 2 (`TriangleSelector` nibble-tree edge cases on multi-depth Orca splits):* Orca allows recursive splits up to several levels deep. **Mitigation:** Unit-test `io_3mf.py`'s decoder against real Orca-saved projects (including split codes like `88880C81A80C…` documented in `PLAYBOOK §2`) and verify dominant-area weighting rather than leaf-count majority.
  - *Risk 3 (Overly strict island/width checks blocking intentional tiny details like eye catchlights or 0.38 mm bindis):* Look at `family-00025/tools/roundify.py:210` (baby cheek dot `r = 0.38 mm`, area `0.45 mm²`). **Mitigation:** Separate hard FAIL checks (topology, non-manifold, `over_head_count > 0`, swap overlap, decode mismatch) from WARNING checks (islands `0.16–0.50 mm²`, narrow stripes `< 0.40 mm`) that require explicit acknowledgment in `verification.json`.

#### How to Test Against Existing Models
1. **3MF decode parity:** Verify `io_3mf.load_3mf()` produces bit-for-bit identical `(v, f, labels, palette)` on `Wedding-150mm-reviewed-paint-guide.3mf`, `Wedding-U1-150mm-reviewed.3mf`, `codex works/Wedding-contours-guide.3mf`, `claude works/man-with-drink-r2/out/*.3mf`, and synthetic `TriangleSelector` brush-painted fixtures + non-identity `<build>` transforms.
2. **Delivery gate validation:** Run `verify_delivery.py` on all delivered finish+U1 pairs in the repo:
   - Must PASS topology/swap-consistency on `man-with-drink-r2`, `couple-army-doctor`, `family-00025`, and upright `wedding-couple`.
   - Must **FAIL** intentionally corrupted variants: (a) a U1 3MF tilted `-34.5°` with upright pause heights, (b) a 1-triangle swap-gap violation, (c) a 1-face decode mismatch, and (d) an introduced self-intersection.
3. **Regression runner:** Run `run_regressions.py` + `approved_match_selftest.py` and confirm 100% deterministic pass in `< 3 minutes` offline on CPU.

---

## 3. Additional Cross-Cutting Observations (Non-Blocking Cleanup)

1. **Duplicate `contour_split.py` fork:** `wedding-u1-skill/coloring/contour_split.py` and `codex works/contour_split.py` are identical except lines 53–63 (fixed-point loop vs `connected_components`). Consolidating into `wedding-u1-skill/coloring/contour_split.py` removes drift.
2. **Slow Python loop in `split_planes.py`:** `wedding-u1-skill/coloring/split_planes.py:15-26` iterates over every triangle in pure Python; vectorizing just the crossing faces (~0.5% of 1M triangles) cuts runtime from seconds to milliseconds.
3. **Commercial license guardrails (verified from `history/Figurine multicolor coloring tools.md`):** Any automation adopted into `wedding-u1-skill/coloring/` must stick strictly to commercially clean licenses (**MediaPipe Apache-2.0**, **trimesh/SciPy/OpenCV/onnxruntime MIT/BSD**, **PyMaxflow/PyMeshLab GPL-3.0 internal-use safe**) and must **exclude** non-commercial weights/datasets (CelebAMask-HQ BiSeNet, PartField, SAMesh, dlib 68-pt, InsightFace, Careaga Intrinsic, Hunyuan3D-Part).
4. **Scoreboard judge readiness:** Neither `jobs/wedding-couple/judge/judge.json` nor `jobs/man-with-drink/judge/judge.json` is marked `"official": true` yet (wedding lacks the exact generation image; man-with-drink lacks the silver-glass override painted onto `approved-front.jpg`). Keeping `approved_match.py` improvements strictly verifiable via `approved_match_selftest.py` + practice judges avoids blocking on external owner assets.
