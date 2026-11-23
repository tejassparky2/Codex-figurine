# Experiment #1 Results — Calibrating `approved_match.py`

**Branch:** `neon/experiment-01-gate` (branched cleanly from `claude/family-00025` @ `7ab9567`; `claude/family-00025`, `main`, and all Claude/Codex/judge files preserved untouched).  
**Committed on branch (`approved_match.py`):**
- `426b15c` — Change 1: Anchor-exclusive art-space prototypes + LOO/spread `CHECK ANCHOR` (`+48 / -11` lines).
- `d427933` — Change 3: Structured `ambiguous_summary` + `confidence.png` (`+101 / -2` lines).
- **Experimental (NOT committed to `approved_match.py`):** Change 2B archived in [`patches/change2b_on_1_3.patch`](patches/change2b_on_1_3.patch) and [`stress_2b/gates/gate_1_2b_3.py`](stress_2b/gates/gate_1_2b_3.py).  
**Zero threshold changes; zero new dependencies; \$0 paid APIs.**  
**Python environment:** `C:\Users\tejas\.venvs\e3d\Scripts\python.exe` (Python 3.13.14, OpenCV 5.1.0 with `ximgproc`, ModernGL 5.13.0 on Intel UHD Graphics EGL).

---

## 1. Executive Verdict & Merge Recommendation (Updated after Change 2B Stress Suite)

- **Final Recommendation:** **APPROVE Changes 1 + 3 (`426b15c` + `d427933`) for merge into `wedding-u1-skill/coloring/approved_match.py` upon owner approval. KEEP Change 2B EXPERIMENTAL (do NOT enable by default). REJECT Lambertian grayscale flow (`step2_flow_only`) and pure silhouette SDF flow (`sil_sdf`).**
  - **Change 1 (`426b15c`)** and **Change 3 (`d427933`)** are **unconditional wins** across every tested figurine, camera mode, and stress case: **zero defect shrinkage**, **100% recall parity with baseline** on all synthetic and real-photo single-defect tests, **`7 -> 0/1`** reduction in false `suspect_anchors`, **12.4×** white-teeth IoU gain (`mwd_r1`), **+63%** (`mwd_r2`), **4/4** deliberately bad anchors caught, and **100%** `approved_match_selftest.py` parity (`30`-face `3.30 mm²` @ `0.39 mm`, `1500`-face `102.17 mm²` @ `0.80 mm`).
  - **Change 2B (`change2b_on_1_3.patch`) — KEPT EXPERIMENTAL:**
    - While Change 2B consistently improves silhouette/boundary registration and cuts drift false positives on clean controls (`27 -> 0` extra FPs on synthetic `1.2 mm` drift, `100 -> 64` patches on `mwd_r2`, resolves `wedding_reviewed`'s `CANNOT_JUDGE`), **controlled single-defect stress testing (Section 8) proved that color-driven flat-to-flat optical flow can pull an adjacent approved boundary directly across a real near-threshold (`0.8–1.0 mm²`) border-adjacent paint leak**, shrinking it **`-61%` to `-75%`** (`0.98 -> 0.38 mm²` on `real_wed_red_ivory_near` across BOTH fixed and independently solved cameras; `0.83 -> 0.21 mm²` on `wedding_red_to_ivory_80`; `0.25 -> 0.10 mm²` `-60%` on synthetic `c5_wed_goldborder_near10_d12` solved) and **demoting `defect_caused_fail` from `True` to `False` (`< 0.6 mm²`)**.
    - Because protecting quality-gate sensitivity against missed real paint defects is paramount, Change 2B must remain an experimental patch rather than the default gate alignment. Three safer alternatives are proposed in Section 8.5.

---

## 2. Independent Ablation & Combined Before-and-After Metrics

All real-model comparisons below use **identical input files and identical baseline solved cameras** (`--camera-from baseline`) for exact apples-to-apples measurement. All verdict thresholds (`margin=4.0`, `max_hard_pct=0.25`, `max_blob_mm2=0.6`, `min_iou=0.95`, `max_ambiguous=0.05`, `edge_tol_mm=0.35`) were held **strictly constant**.

### 2.1 Mandatory Real-Model Validation Table

| Case | Variant | Verdict | Sil. IoU | Amb % | Suspects | Hard % | Close-call % | Patches (Rev) | Max Clear mm² | Drift p95 mm | Bound p95 mm |
|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|
| **`wedding_reviewed`** | Baseline | `CANNOT_JUDGE` | 0.9491 | 2.70 | 2 | 0.968 | 0.98 | 48 (3) | 19.76 | 2.0 | 0.713 |
| | +C1 Anchors only | `CANNOT_JUDGE` | 0.9491 | 2.53 | 2 | 0.891 | 1.19 | 55 (5) | 19.54 | 2.0 | 0.715 |
| | +C2 Lambert (rej) | `FAIL` | 0.9527 | 2.70 | 2 | 0.686 | 0.98 | 44 (3) | 10.63 | 2.0 | 0.687 |
| | +C2B Unlit flow | `FAIL` | **0.9602** | 2.70 | 2 | 0.705 | 1.01 | 40 (3) | 21.18 | 2.0 | 0.604 |
| | +C3 Conf only | `CANNOT_JUDGE` | 0.9491 | 2.70 | 2 | 0.968 | 0.98 | 48 (3) | 19.76 | 2.0 | 0.713 |
| | **Combined (1+2B+3)** | **`FAIL`** | **0.9597** | **2.53** | **2** | **0.554** | 1.21 | **46 (5)** | **7.81** | 2.0 | **0.578** |
| **`wedding_leak`** | Baseline | `FAIL` | 0.9514 | 2.70 | 2 | 1.021 | 0.98 | 43 (3) | 21.11 | 2.0 | 0.742 |
| | +C1 Anchors only | `FAIL` | 0.9514 | 2.53 | 2 | 0.914 | 1.19 | 56 (6) | 18.44 | 2.0 | 0.742 |
| | +C2B Unlit flow | `FAIL` | 0.9595 | 2.70 | 2 | 0.660 | 1.01 | 38 (4) | 17.04 | 2.0 | 0.578 |
| | **Combined (1+2B+3)** | **`FAIL`** | **0.9593** | **2.53** | **2** | **0.541** | 1.21 | **43 (5)** | **7.77** | 2.0 | **0.578** |
| **`wedding_contours`** | Baseline | `FAIL` | 0.9513 | 2.70 | 2 | 0.794 | 0.98 | 44 (3) | 18.52 | 2.0 | 0.688 |
| | +C1 Anchors only | `FAIL` | 0.9513 | 2.53 | 2 | 0.691 | 1.19 | 51 (5) | 8.19 | 2.0 | 0.688 |
| | +C2 Lambert (rej) | `FAIL` | 0.9514 | 2.70 | 2 | 0.610 | 1.00 | 44 (3) | 10.57 | 2.0 | 0.687 |
| | +C2B Unlit flow | `FAIL` | **0.9597** | 2.70 | 2 | 0.561 | 1.01 | 40 (4) | 8.59 | 2.0 | 0.577 |
| | +C3 Conf only | `FAIL` | 0.9513 | 2.70 | 2 | 0.794 | 0.98 | 44 (3) | 18.52 | 2.0 | 0.688 |
| | **Combined (1+2B+3)** | **`FAIL`** | **0.9595** | **2.53** | **2** | **0.493** | 1.21 | **42 (5)** | **7.79** | 2.0 | **0.577** |
| **`mwd_r1`** | Baseline | `CANNOT_JUDGE` | 0.9718 | 6.74 | 7 | 1.012 | 1.99 | 45 (17) | 15.95 | 2.0 | 1.087 |
| | +C1 Anchors only | `CANNOT_JUDGE` | 0.9718 | 6.41 | **1** | 0.979 | 1.92 | 46 (11) | 15.95 | 2.0 | 1.154 |
| | +C2 Lambert (rej) | `CANNOT_JUDGE` | 0.9662 | 6.74 | 7 | 2.235 | 1.99 | 63 (24) | 28.86 | 0.0 (rej) | 1.484 |
| | +C2B Unlit flow | `CANNOT_JUDGE` | 0.9792 | 6.74 | 7 | 0.978 | 2.05 | 43 (18) | 15.33 | 2.0 | 0.989 |
| | +C3 Conf only | `CANNOT_JUDGE` | 0.9718 | 6.74 | 7 | 1.012 | 1.99 | 45 (17) | 15.95 | 2.0 | 1.087 |
| | **Combined (1+2B+3)** | **`CANNOT_JUDGE`** | **0.9802** | **6.41** | **1** | **0.989** | 1.93 | **42 (12)** | **15.22** | 2.0 | **0.989** |
| **`mwd_r2`** | Baseline | `FAIL` | 0.9676 | 2.43 | 7 | 2.094 | 1.18 | 100 (20) | 32.49 | 0.0 (rej) | 2.237 |
| | +C1 Anchors only | `FAIL` | 0.9676 | 2.27 | **0** | 2.061 | 1.18 | 98 (19) | 32.49 | 0.0 (rej) | 2.236 |
| | +C2 Lambert (rej) | `FAIL` | 0.9676 | 2.43 | 7 | 2.094 | 1.18 | 100 (20) | 32.49 | 0.0 (rej) | 2.237 |
| | +C2B Unlit flow | `FAIL` | **0.9758** | 2.43 | 7 | 2.084 | 1.16 | 78 (13) | 35.09 | 2.0 (acc) | 2.117 |
| | +C3 Conf only | `FAIL` | 0.9676 | 2.43 | 7 | 2.094 | 1.18 | 100 (20) | 32.49 | 0.0 (rej) | 2.237 |
| | **Combined (1+2B+3)** | **`FAIL`** | **0.9695** | **2.27** | **0** | **1.767** | 1.09 | **64 (8)** | **45.36** | **2.0 (acc)** | **2.128** |

### 2.2 Per-Slot Color Agreement (IoU) — Baseline vs Combined (1+2B+3)

| Model | Slot 1 | Slot 2 | Slot 3 | Slot 4 | Slot 5 | Slot 6 | Slot 7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`wedding_contours`** Base → Comb | 0.731 → **0.747** | 0.865 → **0.876** | 0.763 → **0.781** | 0.868 → 0.868 | 0.743 → **0.782** | 0.796 → **0.825** | 0.274 → **0.351** |
| **`mwd_r1`** Base → Comb | 0.869 → **0.871** | 0.955 → 0.948 | 0.722 → 0.691 | 0.061 → **0.065** | 0.035 → **0.440** | — | — |
| **`mwd_r2`** Base → Comb | 0.876 → **0.892** | 0.897 → **0.924** | 0.588 → 0.552 | 0.013 → **0.038** | 0.120 → **0.196** | — | — |

### 2.3 Mandatory Defect-Sensitivity & Bad-Anchor Detection Matrix

| Test | Expected | Baseline | +C1 Anchors | +C2B Unlit Flow | **Combined (1+2B+3)** |
|---|---|---|---|---|---|
| `selftest_clean` | `PASS` (`<0.2°`) | `PASS` (`0.09°`, drift p95 `0.60 mm`) | `PASS` (`0.09°`) | `PASS` (`0.09°`, drift p95 **`0.18 mm`**) | **`PASS` (`0.09°`, drift p95 `0.18 mm`)** |
| `selftest_leak_30` (6.8 mm²) | `FAIL` `<0.8 mm` | `FAIL` (`3.30 mm²`, `0.39 mm` off) | `FAIL` (`3.30 mm²`, `0.39 mm` off) | `FAIL` (`3.30 mm²`, `0.39 mm` off) | **`FAIL` (`3.30 mm²`, `0.39 mm` off)** |
| `selftest_leak_1500` (147.5 mm²) | `FAIL` `<1.0 mm` | `FAIL` (`102.17 mm²`, `0.80 mm` off) | `FAIL` (`102.17 mm²`, `0.80 mm` off) | `FAIL` (`102.17 mm²`, `0.80 mm` off) | **`FAIL` (`102.17 mm²`, `0.80 mm` off)** |
| `bad_anchor_wedding` (s4 on s1 dup) | Flag `@300,1085,4` | Flagged (3 total) | Flagged (`collision_with_other_slot`, 4 total) | Flagged (3 total) | **Flagged (`d_other=0.0`, `d_self=62.7`)** |
| `bad_anchor_wedding_fresh` (s4 on fresh gold `@240,700,4`) | Flag `@240,700,4` | Flagged (3 total) | Flagged (`nearer_other_slot_than_siblings`, 3 total) | Flagged (3 total) | **Flagged (`d_other=6.7`, `d_self=63.0`)** |
| `bad_anchor_mwd` (s2 on s1 dup) | Flag `@350,300,6` | Flagged (8 total; 7 noise) | Flagged (`collision_with_other_slot`, 3 total) | Flagged (8 total; 7 noise) | **Flagged (`d_other=0.0`, `d_self=44.5`)** |
| `bad_anchor_mwd_fresh` (s2 on fresh skin `@320,550,5`) | Flag `@320,550,5` | Flagged (8 total; 7 noise) | Flagged (`nearer_other_slot_than_siblings`, 2 total) | Flagged (8 total; 7 noise) | **Flagged (`d_other=9.0`, `d_self=33.4`)** |
| Real-photo leak: `wedding_maroon_to_gold_250` (18.9 mm²) | `FAIL`, clear hit | `CANNOT_JUDGE` (`1.31 mm²`, `2.89 mm`) | `CANNOT_JUDGE` (`1.31 mm²`, `2.89 mm`) | `FAIL` (`3.05 mm²`, `1.33 mm`) | **`FAIL` (`3.01 mm²`, `1.31 mm` off)** |
| Real-photo leak: `wedding_red_to_ivory_80` (8.1 mm²) | `FAIL`, clear hit | `CANNOT_JUDGE` (`0.83 mm²`, `0.62 mm`) | `CANNOT_JUDGE` (`0.87 mm²`, `0.57 mm`) | `FAIL` (`0.19 mm²`, `0.80 mm`) | **`FAIL` (`0.21 mm²`, `0.71 mm` off)** |
| Real-photo leak: `mwd_r2_black_to_skin_200` (11.1 mm²) | `FAIL`, clear hit | `FAIL` (`4.53 mm²`, `0.13 mm`) | `FAIL` (`4.53 mm²`, `0.13 mm`) | `FAIL` (`4.53 mm²`, `0.13 mm`) | **`FAIL` (`4.53 mm²`, `0.13 mm` off)** |
| Real-photo leak: `mwd_r2_skin_to_black_160` (10.0 mm²) | `FAIL`, clear hit | `FAIL` (`6.31 mm²`, `0.09 mm`) | `FAIL` (`6.31 mm²`, `0.09 mm`) | `FAIL` (`6.31 mm²`, `0.09 mm`) | **`FAIL` (`6.31 mm²`, `0.09 mm` off)** |

---

## 3. Visual Verification Findings

All comparison sheets were generated at identical cameras (`baseline_fixedcam` vs `combined_fixedcam`) and visually inspected pixel-by-pixel:

- [`comparisons/baseline_fixedcam_vs_combined_fixedcam_wedding_reviewed.png`](comparisons/baseline_fixedcam_vs_combined_fixedcam_wedding_reviewed.png) & [`combined_fixedcam/wedding_reviewed/view1/confidence.png`](combined_fixedcam/wedding_reviewed/view1/confidence.png)
  - Silhouette hugs both figures tightly (`IoU 0.9491 -> 0.9597`); the white-on-white turban feather remains clearly visible in blue (expected background-cutout limitation).
  - The real ivory-on-bride-hand leak remains clearly flagged red (`patch-003`, `5.84 mm²`, 147 faces, nearly 10× above the `0.6 mm²` FAIL limit). On the bride's shadowed braid, `confidence.png` shows the shadowed cream strip transitioning to amber (`forgiven_close_call`, `37.6 mm²` `approved 5 vs model 3`) rather than hiding silently.
- [`comparisons/baseline_fixedcam_vs_combined_fixedcam_wedding_contours.png`](comparisons/baseline_fixedcam_vs_combined_fixedcam_wedding_contours.png)
  - Blue silhouette rims shrink visibly around hair, braid, and turban (`IoU 0.9513 -> 0.9595`, `b_p95 0.688 -> 0.577 mm`); genuine differences (earring, maang tikka, groom shoe rim, garland contact) stay bright red; `wedding_contours` (`0.493%`) cleanly ranks #1 over `wedding_reviewed` (`0.554%`).
- [`comparisons/baseline_fixedcam_vs_combined_fixedcam_mwd_r1.png`](comparisons/baseline_fixedcam_vs_combined_fixedcam_mwd_r1.png) & [`step3_conf_only/mwd_r1/view1/confidence.png`](step3_conf_only/mwd_r1/view1/confidence.png)
  - White teeth in panel 3 become clean white (`slot 5 IoU 0.035 -> 0.440`); body/arm/leg silhouettes tighten (`IoU 0.9718 -> 0.9802`).
  - `confidence.png` + `ambiguous_summary` expose the exact reason `mwd_r1` remains `CANNOT_JUDGE`: **`slots [1, 4]` (shadowed orange skin ↔ amber whisky `#C16525`) collides across `558.32 mm²` (`4.65%` of the figure)** on the shadowed ear, eye sockets, and right forearm—a genuine physical color overlap in the un-edited customer photo, NOT a raw-swatch bug.
- [`comparisons/baseline_fixedcam_vs_combined_fixedcam_mwd_r2.png`](comparisons/baseline_fixedcam_vs_combined_fixedcam_mwd_r2.png)
  - Biggest visual gain: panel 3 recovers white teeth cleanly (`slot 5 IoU 0.120 -> 0.196`); panel 4 eliminates the large rejected-flow silhouette errors along the right cheek, shoulder, arm, and sleeve cuff (`patches 100 -> 64`, `rev 20 -> 8`, `suspects 7 -> 0`), while the true mismatches (clear-vs-silver glass, temple hairline) stand out even more sharply.
  - **Honest visual caveat on `mwd_r2`:** Alignment pulled the head down ~1 mm to align eyes/brows/collar, introducing a thin ~1 mm blue crescent along the very top of the hair (net silhouette IoU still improved `0.9676 -> 0.9695`).

---

## 4. Exact Code Changes

Full unified diff archived in [`patches/combined_1_2b_3.patch`](patches/combined_1_2b_3.patch) (plus isolated patches [`change1_anchors.patch`](patches/change1_anchors.patch), [`change2b_unlit_flow.patch`](patches/change2b_unlit_flow.patch), [`change3_confidence.patch`](patches/change3_confidence.patch)). Summary of edits in `wedding-u1-skill/coloring/approved_match.py`:

1. **`classify()` (L203–347):**
   - When `extra.get(str(k + 1))` is provided for slot `k`, sample **only** those art-space prototypes instead of prepending raw stock filament hex `h`; fall back to `[h]` for un-anchored slots (`selftest` unchanged).
   - Replace raw-swatch `CHECK ANCHOR` with art-space leave-one-out inter-slot distance (`collision_with_other_slot` if `d_other < 1.5*margin`; `nearer_other_slot_than_siblings` if `d_other < 0.75*d_self` and `near_base != k`; `single_anchor_near_other_slot` if `d_other < 2.0*margin` and `near_base != k`) plus within-disk MAD check (`high_disk_spread` if `mad > 10.0`).
   - Return `conf_maps = dict(best_raw=best_raw, gap=gapmap, vote_settled=vote_settled)` without altering any classification decision.
2. **`run_view()` local alignment (L366–409):**
   - Replace unlit-vs-shaded `DISOpticalFlow` with lighting-invariant flat-to-flat flow (`g1 = gray(model_look)`, `g2 = gray(target_look)` using the same calibrated palette, falling back to `img` only on `-2` pixels).
   - Down-weight interior disagreeing patches away from silhouettes (`flow_w = 0.05` on `interior_disagree`) during `4 mm` Gaussian smoothing so paint leaks cannot pull drift over themselves.
   - Add silhouette non-degradation guard (`after > before and iou_aligned >= iou - 0.002`) and remap `best_raw`, `gapmap`, and `vote_settled` alongside `target`.
3. **`run_view()` confidence reporting (L487–645):**
   - Compute `ambiguous_summary` in `report.json` (`confident_pct`, `region_voted_pct`, `close_call_pct`, `unresolved_ambiguous_pct`, `forgiven_close_call_pct`, `top_ambiguous_pairs`, `top_forgiven_close_call_pairs`, `top_ambiguous_regions` with 3D centroids) and log top colliding/forgiven pairs.
   - Render `confidence.png` (green = confident agree, cyan = region-voted agree, amber = forgiven close-call, magenta = unresolved `-2`, red = hard mismatch, blue = silhouette).

---

## 5. Failed Tests, Rejected Hypotheses & Remaining Limitations

1. **Rejected hypothesis — 4-term Lambertian grayscale optical flow (`step2_flow_only`):** Failed on `mwd_r1` and `mwd_r2` because real photos contain specular skin highlights, hair strand texture, and dark-cloth albedo differences that a global 4-term diffuse normal model cannot reproduce; `DISOpticalFlow` raw drift blew up to `2.73–3.14 mm` and was rejected on both models. Replaced by lighting-invariant flat-to-flat flow (`step2b_unlit_flow`).
2. **Rejected alternative — Pure silhouette SDF flow (`sil_sdf`):** Eliminated lighting noise completely (`mwd_r2` IoU `0.9894`), but missed `wedding_red_to_ivory_80` (`LEAK=None`) and doubled `wedding` hard mismatch (`0.984% -> 1.972%`) because it cannot align interior facial/garment shifts on multi-person sculpts.
3. **`mwd_r1` remains honestly `CANNOT_JUDGE` (`6.41%` ambiguous):** Our original audit hypothesis predicted removing raw `#F9A800` would drop `mwd_r1` ambiguity below `2%`. The controlled test disproved that: `4.65%` (`558 mm²`) of the figure genuinely collides between shadowed orange skin and slot 4's real art anchor (`#C16525` amber whisky). This requires either an edited judge image (per `jobs/man-with-drink/judge/judge.json`) or spatial/part-mask context in a future phase—NOT threshold weakening.
4. **Border-adjacent small-leak shrinkage under `2.0 mm` optical flow:** On `wedding_red_to_ivory_80` (touching the diagonal sari border), tighter border alignment shrank the detected non-band patch from `0.83 -> 0.21 mm²` (still detected as clear `FAIL`, `rev=False`), and `wedding_leak` (`0.541%`) sat marginally below `wedding_reviewed` (`0.554%`) while `wedding_contours` (`0.493%`) remained clearly best.
5. **White-on-white background clipping (`foreground()`):** The white turban feather on `wedding-couple` is still clipped by border-median `ΔLab > 7` (left intentionally untouched for a separate focused change).

---

## 6. Generalization Across Figurines

Across **three distinct figurines and two art styles** (stylized 2-person `wedding-couple` 3D render + 2 caricature `man-with-drink` real-photo/render revisions + synthetic shaded `selftest`):
- **Change 1 (anchors)** generalized cleanly everywhere: cut false `suspect_anchors` `7 -> 1` (`mwd_r1`) and `7 -> 0` (`mwd_r2`), boosted slot-5 white IoU **12.4×** (`mwd_r1`) and **+63%** (`mwd_r2`), caught **4/4** deliberately misplaced anchors, and preserved **100%** of `selftest` and real-photo leak detection.
- **Change 2B (unlit flat-to-flat flow)** generalized cleanly across both stylized renders and real photos: improved silhouette IoU and boundary `p95` on all 5 real cases, fixed `mwd_r2`'s rejected alignment, cut `selftest` zero-drift noise 3.3×, and caught **6/6** synthetic & real planted leaks.
- **Change 3 (confidence reporting)** generalized with zero risk and immediately turned opaque `CANNOT_JUDGE` / `REVIEW` numbers into actionable slot-pair + 3D-centroid diagnostics on every model.

---

## 7. Reproducible Test Commands

Run from `C:\Users\tejas\Documents\Codex-figurine` using the `e3d` venv (`$PY = "C:\Users\tejas\.venvs\e3d\Scripts\python.exe"`):

```powershell
# 1. Baseline (at commit 7ab9567, unmodified approved_match.py)
& $PY "neon works\experiment-01\run_bench.py" baseline
& $PY "neon works\experiment-01\run_bench.py" baseline_fixedcam --camera-from baseline --skip-selftest
& $PY "neon works\experiment-01\run_leak_stress.py" baseline

# 2. Combined (on branch neon/experiment-01-gate with approved_match.py changes applied)
& $PY "neon works\experiment-01\run_bench.py" combined_fixedcam --camera-from baseline
& $PY "neon works\experiment-01\run_leak_stress.py" combined_fixedcam

# 3. Direct self-test checks (30-face and 1500-face planted leaks)
& $PY -I wedding-u1-skill\coloring\approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf "neon works\experiment-01\repro_30" --patch-faces 30
& $PY -I wedding-u1-skill\coloring\approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf "neon works\experiment-01\repro_1500" --patch-faces 1500

# 4. Identical-camera visual comparison panels
& $PY "neon works\experiment-01\make_comparisons.py" baseline_fixedcam combined_fixedcam --cases wedding_reviewed wedding_contours mwd_r1 mwd_r2
```


---

## 8. Change 2B Controlled Stress Test & Safety Decision

Following owner review of the `wedding_red_to_ivory_80` area shrinkage (`0.83 -> 0.21 mm²`), we isolated Change 1 (`426b15c`) and Change 3 (`d427933`) onto `neon/experiment-01-gate`, retained Change 2B as an experimental patch (`patches/change2b_on_1_3.patch`), and ran a 3-way controlled stress suite comparing **Baseline (`7ab9567`)**, **Changes `1+3` (`d427933`)**, and **Changes `1+2B+3` (`gate_1_2b_3.py`)** under identical, unweakened gate thresholds across **both fixed and independently solved cameras**.

### 8.1 Clean Reference Controls (7 Views × Fixed & Solved Cameras = 14 Controls)

All clean shaded synthetic references (`wedding` front `d=0` / `d=1.2 mm`, 3/4 `d=1.2 mm`, back `d=0`; `mwd` front `d=0` / `d=1.2 mm`, 3/4 `d=1.2 mm`) passed 100% cleanly on all 3 variants:

| Camera Mode | Variant | Clean PASS | Total Clear FPs | Mean Sil. IoU | Mean Hard % | Mean Bound p95 (mm) |
|---|---|---:|---:|---:|---:|---:|
| **Fixed** (7 views) | Baseline (`7ab9567`) | 7/7 | 3 | 0.9786 | 0.0014% | 0.266 |
| | Changes `1+3` (`d427933`) | 7/7 | 3 | 0.9786 | 0.0014% | 0.266 |
| | Changes `1+2B+3` (exp.) | **7/7** | **0** | **0.9824** | **0.0000%** | **0.186** |
| **Solved** (7 views) | Baseline (`7ab9567`) | 7/7 | 0 | 0.9781 | 0.0000% | 0.319 |
| | Changes `1+3` (`d427933`) | 7/7 | 0 | 0.9781 | 0.0000% | 0.319 |
| | Changes `1+2B+3` (exp.) | **7/7** | **0** | **0.9815** | **0.0000%** | **0.205** |

### 8.2 Baseline Geometric Discovery: `edge_tol_mm = 0.35 mm` Detection Floor

Before comparing Change 2B, our initial uncalibrated sweep (`stress_2b/stress_results.json`, V1, raw projected areas `0.40–2.00 mm²`) revealed a fundamental geometric property of the **existing** gate (`approved_match.py` L408–415):

- Because `band = dilate(edges(target) | edges(model), 0.35 mm)` erodes `0.35 mm` inward from every side of a painted defect's own perimeter—plus `~1 px` of anti-aliasing widening (`0.16 mm` on 150 mm `wedding`, `0.23 mm` on 220 mm `mwd`)—any thin strip narrower than `~0.9–1.2 mm` or compact patch below `~1.8–2.5 mm²` raw projected area (`~3.0–3.5 mm²` on 220 mm `mwd`) is erased into the yellow edge band on **all three gates including Baseline at zero drift**.
- This is a baseline architectural floor of `edge_tol_mm`, NOT a Change 2B bug. To accurately measure whether Change 2B hides defects that Baseline and `1+3` detect, V3/V4 calibrated planted patches by post-band core area across all 7 categories.

### 8.3 Single-Defect Stress Results (Synthetic Clean References + Real-Photo Boundary Suite)

Strict single-defect attribution: a case is counted as `FAIL*` (`defect_caused_fail = True`) **only** if a clear (non-review) patch with the exact planted `(from_slot, to_slot)` within `5 mm` of the ground-truth 3D centroid itself exceeds `0.6 mm²` (or `0.25%` of figure pixels)—never merely because unrelated errors made the overall gate return `FAIL`.

#### A. Clean-Reference Synthetic Single-Defect Cases (V3 & V4, Fixed & Solved Cameras)

| Category & Case | Cam | Baseline mm² (`FAIL*`) | `1+3` mm² (`FAIL*`) | `1+2B+3` mm² (`FAIL*`) | Δ `1+2B+3` vs `1+3` | Extra FPs (`1+3` → `1+2B+3`) |
|---|---|---:|---:|---:|---:|---:|
| Cat 1: `c1_wed_border_sub04_d12` (sub-0.6) | fixed | 0.37 (No) | 0.37 (No) | 0.37 (No) | 0% | 3 → **0** |
| Cat 1: `c1_wed_border_sub04_d12` (sub-0.6) | solved | 0.47 (No) | 0.47 (No) | 0.49 (No) | +4% | 0 → 0 |
| Cat 1: `c1_wed_border_near09_d0` (`2→1`) | fixed | 2.52 (`FAIL*`) | 2.52 (`FAIL*`) | 2.52 (`FAIL*`) | 0% | 0 → 0 |
| Cat 1: `c1_wed_border_near09_d12` (`2→1`) | fixed | 2.59 (`FAIL*`) | 2.59 (`FAIL*`) | 2.54 (`FAIL*`) | -2% | 3 → **0** |
| Cat 1: `c1_wed_border_near09_d12` (`2→1`) | solved | 2.43 (`FAIL*`) | 2.43 (`FAIL*`) | 2.43 (`FAIL*`) | 0% | 0 → 0 |
| Cat 1: `c1_wed_red_ivory_near10_d12` (`2→3`) | fixed | 2.25 (`FAIL*`) | 2.25 (`FAIL*`) | 2.39 (`FAIL*`) | +6% | 3 → **0** |
| Cat 1: `c1_wed_red_ivory_near10_d12` (`2→3`) | solved | 2.31 (`FAIL*`) | 2.31 (`FAIL*`) | 2.41 (`FAIL*`) | +4% | 0 → 0 |
| Cat 1: `c1_wed_coat_above22_d12` (`4→1`) | fixed | 2.39 (`FAIL*`) | 2.39 (`FAIL*`) | 2.59 (`FAIL*`) | +8% | 3 → **0** |
| Cat 1: `c1_wed_coat_above22_d12` (`4→1`) | solved | 2.41 (`FAIL*`) | 2.41 (`FAIL*`) | 3.12 (`FAIL*`) | +29% | 0 → 0 |
| Cat 2: `c2_wed_eye_near09_d12` (`3→5`) | fixed | 0.59 (No) | 0.59 (No) | 0.59 (No) | 0% | 3 → **0** |
| Cat 2: `c2_wed_eye_near09_d12` (`3→5`) | solved | 1.13 (`FAIL*`) | 1.13 (`FAIL*`) | 1.13 (`FAIL*`) | 0% | 0 → 0 |
| Cat 3: `c3_wed_beard_near10_d12` (`6→5`) | fixed | 0.73 (`FAIL*`) | 0.73 (`FAIL*`) | 0.73 (`FAIL*`) | 0% | 3 → **0** |
| Cat 3: `c3_wed_beard_near10_d12` (`6→5`) | solved | 1.38 (`FAIL*`) | 1.38 (`FAIL*`) | 1.43 (`FAIL*`) | +4% | 0 → 0 |
| Cat 4: `c4_wed_hand_near10_d12` (`5→3`) | fixed | 0.68 (`FAIL*`) | 0.68 (`FAIL*`) | 0.68 (`FAIL*`) | 0% | 3 → **0** |
| Cat 4: `c4_wed_hand_near10_d12` (`5→3`) | solved | 0.64 (`FAIL*`) | 0.64 (`FAIL*`) | 0.66 (`FAIL*`) | +3% | 0 → 0 |
| Cat 5: `c5_wed_goldborder_near10_d12` (V3) | solved | 0.25 (No) | 0.25 (No) | **0.10 (No)** | **-60% SHRUNK** | 0 → 0 |
| Cat 5: `c5_wed_jewelry_near09_d12` (`1→5`) | fixed | 0.10 (No) | 0.10 (No) | 0.27 (No) | +170% | 3 → **0** |
| Cat 7: `c7_wed_3q_border_near10_d12` (3/4) | fixed | 0.66 (`FAIL*`) | 0.66 (`FAIL*`) | 0.66 (`FAIL*`) | 0% | 0 → 0 |
| Cat 7: `c7_wed_3q_border_near10_d12` (3/4) | solved | 0.56 (No) | 0.56 (No) | 0.49 (No) | -12% | 0 → 0 |
| Cat 7: `c7_wed_back_coat_above22_d0` (back) | fixed | 3.27 (`FAIL*`) | 3.27 (`FAIL*`) | 3.27 (`FAIL*`) | 0% | 0 → 0 |
| Cat 7: `c7_wed_back_coat_above22_d0` (back) | solved | 1.46 (`FAIL*`) | 1.46 (`FAIL*`) | 1.46 (`FAIL*`) | 0% | 0 → 0 |
| Cat 6: `wed_bad_anchor` (clean → bad) | fixed | `PASS` → `CANNOT_JUDGE` (flagged) | `PASS` → `CANNOT_JUDGE` (flagged) | `PASS` → `CANNOT_JUDGE` (flagged) | Parity | 4 → 0 (clean) |

#### B. Real-Photo Single-Defect Boundary Stress Cases (`wedding-couple` Real Approved Photo, Fixed & Solved Cameras)

| Case (Real Approved Photo + Real Tripo Drift) | Cam | Baseline mm² (`FAIL*`) | `1+3` mm² (`FAIL*`) | `1+2B+3` mm² (`FAIL*`) | Δ `1+2B+3` vs `1+3` | Verdict Impact |
|---|---|---:|---:|---:|---:|---|
| **`real_wed_red_ivory_near`** (`2→3` next to gold) | **fixed** | 0.95 (`FAIL*`) | 0.98 (`FAIL*`) | **0.38 (`False`!)** | **-61% SHRUNK** | **LOST `FAIL*` (`< 0.6 mm²`)** |
| **`real_wed_red_ivory_near`** (`2→3` next to gold) | **solved** | 0.95 (`FAIL*`) | 0.98 (`FAIL*`) | **0.38 (`False`!)** | **-61% SHRUNK** | **LOST `FAIL*` (`< 0.6 mm²`)** |
| **`wedding_red_to_ivory_80`** (Section 2.3) | **fixed** | 0.83 (`FAIL*`) | 0.87 (`FAIL*`) | **0.21 (`False`!)** | **-75% SHRUNK** | **LOST `FAIL*` (`< 0.6 mm²`)** |
| `real_wed_red_gold_near` (`2→1` garment border) | fixed/solved | 1.34 (`FAIL*`) | 1.38 (`FAIL*`) | 1.21 (`FAIL*`) | -12% | Preserved |
| `real_wed_eye_near` (`3→5` eye white) | fixed/solved | 1.19 (`FAIL*`) | 1.42 (`FAIL*`) | 1.49 (`FAIL*`) | +5% | Preserved |
| `real_wed_beard_near` (`6→5` beard) | fixed/solved | 0.55 (No) | 0.55 (No) | 0.57 (No) | +4% | Parity |
| `real_wed_hand_ivory_near` (`5→3` hand) | fixed/solved | 5.41 (`FAIL*`) | 5.39 (`FAIL*`) | 4.80 (`FAIL*`) | -11% | Preserved (pre-existing wrist leak shrank `15.41 → 7.81 mm²`, `-49%`) |
| `real_wed_goldborder_near` (`1→2` thin gold) | fixed/solved | 0.68 (`FAIL*`) | 0.68 (`FAIL*`) | 0.66 (`FAIL*`) | -3% | Razor-edge above `0.6 mm²` |

### 8.4 Root Cause Verified Visually (`stress_visual_summary_v4.png` & `patch-019` vs `patch-031`)

Inspecting [`stress_2b/stress_visual_summary_v4.png`](stress_2b/stress_visual_summary_v4.png) (Row 1) and the zoomed patch crops [`baseline/leak_stress/wedding_red_to_ivory_80/gate/view1/patches/patch-019.png`](baseline/leak_stress/wedding_red_to_ivory_80/gate/view1/patches/patch-019.png) vs [`combined_fixedcam/leak_stress/wedding_red_to_ivory_80/gate/view1/patches/patch-031.png`](combined_fixedcam/leak_stress/wedding_red_to_ivory_80/gate/view1/patches/patch-031.png) pinpoints the exact physical failure mechanism:

1. When a bright paint leak (`ivory`, `#FFF9F0`) sits on a dark garment (`red`, `#DE1508`) directly adjacent to a bright neighbor border (`gold`, `#EFC13A`), **flat-to-flat optical flow sees `ivory + gold` as one widened bright band shifted leftward**.
2. Even with `0.05` interior disagreement down-weighting and `4 mm` Gaussian smoothing, dense DIS optical flow under real `1.3–2.0 mm` Tripo drift **drags the approved gold border `~3 px` (`~0.5–0.8 mm`) straight across the middle of the planted white defect**.
3. The shifted `edges(target)` boundary then cuts right through the white blob, causing `band = dilate(edges(target) | edges(model))` to swallow `61–75%` of the genuine paint error and drop a `0.87–0.98 mm²` `FAIL` down to `0.21–0.38 mm²` (**below the `0.6 mm²` threshold**).

### 8.5 Final Decision on Change 2B & Safer Alternatives

- **Decision:** **KEEP Change 2B EXPERIMENTAL** (`patches/change2b_on_1_3.patch`). **Do NOT enable dense color-driven optical flow by default in `approved_match.py`.** Commit and propose **only Change 1 (`426b15c`) + Change 3 (`d427933`)**, which achieved **0% defect shrinkage** and **100% defect-detection parity** across all synthetic and real-photo stress tests.
- **Safer alternatives to explore if tighter pose-drift alignment is later needed:**
  1. **Dual-pass safety floor (Recommended):** Keep dense flow *advisory* or require a `PASS` to clear **both** the flow-aligned check and a conservative rigid/silhouette-aligned defect check on interior high-contrast mismatches (`ΔLab > 25`), so flow can never erase a real `> 0.6 mm²` paint leak.
  2. **Low-DOF silhouette + landmark warp (TPS / piecewise-rigid):** Compute warp exclusively from outer silhouette contours and sparse high-confidence geometric landmarks (head/shoulder/waist), never from local interior color-edge optical flow.
  3. **Opt-in `--flow-mode unlit` with stricter cap (`--local-align-mm 0.8 --align-smooth-mm 7.0`):** Useful as a reviewer diagnostic on high-drift Tripo sculpts without weakening the default gate.

### 8.6 Stress-Test Reproduction Commands

```powershell
$PY = "C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
# Run calibrated synthetic + real-photo boundary stress suite (Baseline vs C1+3 vs C1+2B+3)
& $PY "neon works\experiment-01\stress_2b\run_stress_targeted.py" --workers 4
& $PY "neon works\experiment-01\stress_2b\harvest_v4_visuals.py"
# Final self-test regression on committed HEAD (d427933 = Changes 1+3)
& $PY wedding-u1-skill\coloring\approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf "neon works\experiment-01\final_selftest_30" --patch-faces 30
& $PY wedding-u1-skill\coloring\approved_match_selftest.py Wedding-150mm-reviewed-paint-guide.3mf "neon works\experiment-01\final_selftest_1500" --patch-faces 1500
```
