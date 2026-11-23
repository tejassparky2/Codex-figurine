# Actionable Implementation Roadmap

**Companion to:** [`AUDIT.md`](AUDIT.md)  
**Guiding principles:**
- Follow `FIGURINE-AGENT-PROMPT.md §9–10`: every change is A/B-tested on the same meshes and cameras, validated by `approved_match_selftest.py` and regression fixtures, and posted to `improvements/` once confirmed.
- Keep all changes offline, CPU-runnable, zero paid APIs, and commercially license-clean.
- Never rewrite the pipeline monolithically; land incremental, backward-compatible modules in `wedding-u1-skill/coloring/`.

---

## 1. Prioritized Implementation Plan

```mermaid
flowchart LR
    P0["Phase 0: Calibrate Gate + Shared 3MF I/O (Exp #1)"] --> P1["Phase 1: AO De-Shading + Smoothed-Crease/DeltaLab Graph Cut + Auto Locks"]
    P0 --> P2["Phase 2: Closed-Loop Approved-Image Unary Projection"]
    P1 --> P2
    P1 --> P3["Phase 3: MediaPipe + Sculpt-Fusion Auto-Face & Conforming SDF Cuts"]
    P2 --> P3
    P0 --> P4["Phase 4: Orientation-Aware U1 Swap Optimizer + Unified Delivery Gate"]
    P3 --> P4
```

| Priority | Phase | Scope & Key Deliverables | Est. Effort | Primary Impact | Exit Criteria |
|---|---|---|---:|---|---|
| **P0 (First)** | **Phase 0: Gate Calibration & Shared 3MF I/O** | 1. Fix `approved_match.py` (`classify()` anchor-only prototypes + `CHECK ANCHOR` inter-anchor test + Lambertian-shaded `DISOpticalFlow` + GrabCut white-on-white fallback).<br>2. Extract canonical `coloring/io_3mf.py` (transform-aware + 1–32 slots + `TriangleSelector` decoder).<br>3. Seed `coloring/run_regressions.py` from existing wedding & man-with-drink defects. | 2–3 days | Repairs the measurement ruler; eliminates false `CANNOT_JUDGE` and false drift/anchor noise; prevents silent regressions across all later phases. | `approved_match_selftest.py` PASS (30- & 1,500-face leaks caught `< 0.8 mm`); `man-with-drink` leaves `CANNOT_JUDGE` (`ambiguous_pct < 2%`, false `suspect_anchors = 0`); `wedding-couple` preserves `contours < reviewed < leak-candidate` ordering with `drift.p95 < 1.5 mm`. |
| **P1** | **Phase 1: De-Shaded, Multi-Ring Crease + ΔLab Graph Cut & Auto Locks** | 1. Upgrade `sample_texture.py` (bilinear UV + robust surface projection).<br>2. Add `coloring/deshade.py` (per-face embree AO + isotonic de-shading + `shadow_islands`).<br>3. Build `coloring/auto_label.py` and upgrade `crease_snap.py` / `part_lock.py` to multi-ring `edge_curvature()` + de-shaded chroma `ΔLab` gradient.<br>4. Add `coloring/auto_locks.py` (cached whole-mesh cone thickness -> auto thin-network & bimodal contact detection) + fold-protected `contour_split.py`. | 4–5 days | Cuts baked-shadow patches, hairline/beard/cuff leaks, and manual XYZ bounding-box tuning across every new model. | Zero manual `PROTO` / leak boxes needed to beat baseline `broad.npy` on `man-with-drink-r2`, `wedding-couple`, `couple-army-doctor`, and `family-00025`; zero brow/lip erosion on `family-00025`; `wedding-couple` gate error beats `0.859%` automatically. |
| **P2** | **Phase 2: Closed-Loop Approved-Image-to-3D Unary Fusion** | 1. Add `coloring/project_approved.py`: project calibrated `approved_match.py` posteriors (eroded `0.6 mm` from boundaries, normal-weighted) onto visible faces.<br>2. Auto-fit per-slot GLB Lab multi-prototypes from confident visible faces to color hidden back/side surfaces without hand-typed hexes.<br>3. Wire into `auto_label.py` as soft unary terms. | 2–3 days | Enforces `FIGURINE-AGENT-PROMPT.md` Rule 1 automatically; eliminates hand-typed `PROTO` hexes and GLB-vs-approved color disagreements (brass→silver, smeared backs). | Auto-generated `broad.npy` on `wedding-couple` and `man-with-drink-r2` achieves higher per-slot IoU and lower `hard_mismatch_pct` than GLB-only `auto_label.py`, with zero boundary ghosting (`boundary_offset_mm.p95` unchanged or lower). |
| **P3** | **Phase 3: Automated Facial Features & Exact Conforming SDF Cuts** | 1. Promote `family-00025/tools/roundify.py` into `coloring/sdf_cut.py` (vectorized local refinement + exact SDF/circle cuts + watertightness assertions).<br>2. Build `coloring/auto_face.py` using Apache-2.0 MediaPipe Face Landmarker + `sculpt_features.eye_opening()` + clay-brow high-pass + declarative `face_spec.json` honoring `PLAYBOOK §1` (`--style realistic\|stylized`, never black in mouth, upper teeth default). | 4–6 days | Eliminates the #1 recurring manual bottleneck (10–30 commits/model of manual eye/brow/mouth polygon tracing). | Detects **8/8** faces across `man-with-drink-r2`, `couple-army-doctor`, `family-00025`, and `wedding-couple` (`< 0.4 mm` eye-center error); produces watertight exact-cut eyes/brows/mouths with zero black blobs or black mouth interiors. |
| **P4** | **Phase 4: Orientation-Aware U1 Optimizer & Unified Delivery Gate** | 1. Build `coloring/u1_planner.py` (`scipy.optimize.milp` 4-head interval + pause scheduler + tilt-sweep safety report + automatic swap-plane splitting/keep-masking) + `stock_filaments.json`.<br>2. Build canonical `coloring/export_3mf.py` (1–32 slots, `u1_schedule.json`).<br>3. Build `coloring/verify_delivery.py` (topology + self-intersections + printability + finish-vs-U1 swap simulation + generalized G-code verifier from `tilted_wedding.py`). | 4–5 days | Replaces bespoke per-job `export*.py` scripts; prevents tilt-induced swap overlaps before slicing; closes the verification gap between finish guide and U1 print file. | Reproduces or beats hand-planned U1 schedules on all 4 repo jobs with `over_head_count == 0` at 0.08 & 0.20 mm; catches `-34.5°` wedding tilt overlap automatically; catches all synthetic topology/swap/decode faults in `run_regressions.py`. |

---

## 2. Single Best Experiment to Implement Next

### Experiment #1: Calibrate `approved_match.py` (`classify()` Anchor Isolation + Shading-Consistent Local Alignment)

#### Why This Is the Single Best First Experiment
1. **Fix the ruler before tuning the model (`FIGURINE-AGENT-PROMPT.md §0.4`):** Every subsequent coloring improvement (de-shading, smoothed creases, auto locks, auto faces) must be A/B-evaluated by `approved_match.py`. Right now, `approved_match.py` returns `CANNOT_JUDGE` on `man-with-drink` (`6.74%` ambiguous, 7/12 false `suspect_anchors`, whisky IoU `0.067`) and saturates its 2.0 mm drift cap (`p95 = 2.0 mm`) on both scoreboard runs while rejecting alignment outright on `man-with-drink-r2`.
2. **Highest signal-to-effort ratio:** It is a tightly scoped, ~60–100 line surgical change inside a single file (`wedding-u1-skill/coloring/approved_match.py`), requires **zero new Python packages**, costs **\$0**, takes **< 1 day** to build and verify, and carries minimal blast radius because `approved_match.py` never mutates models.
3. **Directly cuts manual intervention AND unlocks Phase 2:** Immediately eliminates dozens of bogus `ERROR`/`REVIEW` patch crops and false `CHECK ANCHOR` warnings that humans currently triage by eye — and directly produces the clean, aligned per-pixel posterior map required by `project_approved.py` (Phase 2).

#### Concrete Hypothesis
1. **Anchor isolation (`classify()`, L207–259):** Excluding the stock filament swatch hex `h` from `protos` whenever `@x,y,r` anchors are provided for slot `k` — and running `CHECK ANCHOR` against leave-one-out inter-slot anchor prototypes rather than raw plastic swatches — will eliminate false skin↔whisky and cream↔skin competition without hurting detection of genuine mis-placed anchors.
2. **Shading-consistent alignment (`run_view()`, L322–360):** Replacing the unlit flat `model_look` input to `DISOpticalFlow` with a Lambertian-shaded render of the mesh (1-parameter ambient + 3-vector directional light fit by linear least squares against `img` over confident foreground pixels, using mesh face normals already available from `(v, f)`) will stop 3D lighting gradients from masquerading as geometric drift, lowering spurious drift `p95` below the 2.0 mm cap and stabilizing alignment on `man-with-drink-r2`.

#### Exact Experimental Protocol (A/B, Same Meshes & Judges)
1. **Control (Baseline):** Record current outputs of `approved_match.py` (unmodified) on 4 existing benchmarks:
   - **B1 (Self-test clean + 30-face & 1,500-face leaks):** `approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf <work_ctrl>`
   - **B2 (Wedding progression):** `Wedding-150mm-reviewed-paint-guide.3mf`, `Wedding-leak-candidate-guide.3mf`, `codex works/Wedding-contours-guide.3mf` against `jobs/wedding-couple/judge/`
   - **B3 (Man-with-drink r1):** `claude works/man-with-drink/out/Man-with-drink-220mm-finish-guide.3mf` against `jobs/man-with-drink/judge/`
   - **B4 (Man-with-drink r2):** `claude works/man-with-drink-r2/out/Man-with-drink-220mm-finish-guide.3mf` against `claude works/man-with-drink-r2/reference/photo-front.jpg` + `judge/anchors.json`
   - **B5 (Negative anchor-error sanity test):** Deliberately move 1 anchor in `jobs/wedding-couple/judge/anchors.json` onto the wrong garment (e.g., maroon anchor placed on gold trim) and verify `CHECK ANCHOR` still flags it!
2. **Treatment A (Anchor isolation only):** Apply Hypothesis 1 alone; re-run B1–B5 and log deltas.
3. **Treatment A+B (Anchor isolation + Lambertian-shaded flow):** Add Hypothesis 2; re-run B1–B5 and visually inspect `side_by_side.png` and top-5 `patches/patch-NNN.png` for each benchmark.

#### Quantitative Pass/Fail Acceptance Criteria
Adopt the change (and post an entry to `improvements/` + `wedding-u1-skill/LEARNING-LOG.md`) **only if ALL of the following hold:**
- **B1 (Self-test):** Clean model `PASS` (`yaw/pitch` error `< 0.2°`); planted 30-face (`6.8 mm²`) and 1,500-face leaks both `FAIL` with centroid error `< 0.8 mm` (zero degradation vs baseline).
- **B2 (Wedding ranking & drift):** Strict ranking preserved (`Wedding-contours < reviewed < leak-candidate`), false `suspect_anchors` on ivory drop `2 -> 0`, and `shape_drift_mm.p95` drops strictly below the `2.0 mm` cap while `silhouette_iou` stays `>= 0.95`.
- **B3 (`man-with-drink` r1):** `ambiguous_pct` drops from `6.74% -> < 2.0%` (eliminating false `CANNOT_JUDGE`), false skin-as-whisky `suspect_anchors` drop from `7 -> <= 1`, and slot 4 (whisky) false-positive approved area drops from `244.9 mm² -> < 70 mm²` (real mismatches like clear-vs-silver glass remain clearly reported as `FAIL`, proving the gate did not go blind).
- **B4 (`man-with-drink-r2`):** `local_align` is accepted (`rejected != true`) with improved label agreement and reduced false patch count vs baseline (`103` patches).
- **B5 (Deliberate bad anchor):** `CHECK ANCHOR` catches the intentionally mis-placed anchor with 100% precision.

#### What Immediately Follows If Experiment #1 Succeeds
Immediately launch **Experiment #2 (Phase 1 core)**: build `wedding-u1-skill/coloring/deshade.py` + `auto_label.py` (per-face AO de-shading + smoothed `edge_curvature()` + de-shaded chroma `ΔLab` edge weights) and score it against `broad.npy` / `final.npy` on all 4 models using the newly calibrated `approved_match.py`.
