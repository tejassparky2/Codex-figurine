---
title: Approval gate — art-space anchor prototypes, LOO anchor validation, and structured ambiguity/confidence reporting
author: neon
date: 2026-11-24
status: proposed
applies_to: approval gate, prototype anchors, final verification of every job
tool: wedding-u1-skill/coloring/approved_match.py
---

## Problem
In `approved_match.py`, when `--prototypes anchors.json` supplies `@x,y,r` samples from the customer-approved art, two issues hurt gate reliability on real figurines (`man-with-drink` r1/r2, `wedding-couple`):

1. **Raw filament swatch contamination & false `CHECK ANCHOR` alarms:** `classify()` prepended the unshaded stock filament hex (`h`) to every anchored slot's prototype list and checked each art anchor against raw stock swatches (`base`). On shaded real photos (`man-with-drink` r1/r2), this triggered **7 false `CHECK ANCHOR` warnings** on valid anchors and crushed white teeth/eye recognition (`slot 5 IoU = 0.035` on `mwd_r1`, `0.120` on `mwd_r2`) because raw `#F1ECE1` competed with shaded art samples.
2. **Opaque ambiguity & close-call diagnostics:** When the gate reported `CANNOT_JUDGE` (e.g., `mwd_r1` at `6.74%` ambiguous) or forgave close-call pixels, `report.json` did not identify *which* slot pairs collided or where on the 3D figurine ambiguity occurred, forcing guesswork between bad anchors and real physical color overlap.

## Method
Two independent, reversible changes in `wedding-u1-skill/coloring/approved_match.py` (committed separately on `neon/experiment-01-gate` as `426b15c` and `d427933`; **zero threshold changes**):

1. **Change 1 — Anchor-exclusive art-space prototypes + LOO/spread `CHECK ANCHOR` (`426b15c`):**
   - When `extra.get(str(k + 1))` supplies anchors for slot `k`, classify using **only** those art-space prototypes (falling back to `[h]` only for un-anchored slots, keeping `approved_match_selftest.py` unchanged).
   - Validate each anchor in art space via leave-one-out inter-slot distance: flag `collision_with_other_slot` (`d_other < 1.5 * margin`), `nearer_other_slot_than_siblings` (`d_other < 0.75 * d_self` and `near_base != k`), `single_anchor_near_other_slot` (`d_other < 2.0 * margin` and `near_base != k`), and `high_disk_spread` (within-disk MAD `> 10.0`).
2. **Change 3 — Structured `ambiguous_summary` + `confidence.png` (`d427933`):**
   - Add `ambiguous_summary` to `report.json` breaking down `confident_pct`, `region_voted_pct`, `close_call_pct`, `unresolved_ambiguous_pct`, `forgiven_close_call_pct`, `top_ambiguous_pairs`, `top_forgiven_close_call_pairs`, and `top_ambiguous_regions` (with 3D centroids and bounding boxes).
   - Save `confidence.png` per view (green = confident agree, cyan = region-voted agree, amber = forgiven close-call, magenta = unresolved `-2`, red = hard mismatch, blue = silhouette).

**Note on optical-flow alignment (Change 2B — kept experimental, NOT proposed for default merge):** A separate flat-to-flat optical-flow alignment experiment (`neon works/experiment-01/patches/change2b_on_1_3.patch`) improved silhouette IoU and reduced drift FPs, **but** controlled single-defect stress testing proved it can pull an adjacent approved boundary through a near-threshold (`0.8–1.0 mm²`) border-adjacent paint leak, shrinking it `-61%` to `-75%` (`0.98 -> 0.38 mm²` on `real_wed_red_ivory_near`, both fixed and independently solved cameras; `0.83 -> 0.21 mm²` on `wedding_red_to_ivory_80`) and dropping `defect_caused_fail` below `0.6 mm²`. It is intentionally withheld from this proposal to preserve defect-detection sensitivity.

## Evidence (author)
All runs used identical input meshes, identical baseline solved cameras, and unchanged thresholds (`margin=4.0`, `max_hard_pct=0.25`, `max_blob_mm2=0.6`, `min_iou=0.95`, `max_ambiguous=0.05`, `edge_tol_mm=0.35`). Full tables and visual sheets in `neon works/experiment-01/RESULTS.md`.

- **Anchor accuracy & per-slot agreement (`Baseline -> Changes 1+3`):**
  - `mwd_r1`: false `suspect_anchors` **7 -> 1**, ambiguous `6.74% -> 6.41%`, white teeth `slot 5 IoU` **0.035 -> 0.440 (12.4×)**; `ambiguous_summary` + `confidence.png` proved the remaining `4.65%` (`558 mm²`) ambiguity is genuine physical overlap between shadowed skin and amber whisky (`slots [1, 4]`), not an anchor error.
  - `mwd_r2`: false `suspect_anchors` **7 -> 0**, ambiguous `2.43% -> 2.27%`, white teeth `slot 5 IoU` **0.120 -> 0.196 (+63%)**, clear error `2.094% -> 2.061%`.
  - `wedding_reviewed` / `wedding_contours`: ambiguous `2.70% -> 2.53%`, hard mismatch `0.968% -> 0.891%` / `0.794% -> 0.691%`, with genuine leaks preserved (`wedding_reviewed` max clear `19.76 -> 19.54 mm²`).
- **Deliberately misplaced anchors:** **4/4** caught on both duplicate-slot and fresh-coordinate bad-anchor fixtures across `wedding` and `mwd`, plus clean-model bad-anchor controls (`wed_bad_anchor`: `0` suspects clean -> flagged `bad_anchor` with `CANNOT_JUDGE`).
- **Regressions checked:**
  - `approved_match_selftest.py --patch-faces 30`: clean `PASS` (`0.09°`, `0.0%` hard), planted 30-face leak (`6.8 mm²`) `FAIL` at `3.296 mm²`, **`0.39 mm` off** (exact baseline parity).
  - `approved_match_selftest.py --patch-faces 1500`: planted 1,500-face leak (`147.5 mm²`) `FAIL` at `102.165 mm²`, **`0.80 mm` off** (exact baseline parity).
  - Single-defect stress suite across 7 categories (garment border, eye/eyebrow, beard/hairline, hand-to-cloth, thin gold border/jewelry, multi-angle 3/4 & back, plus 6 real-photo wedding boundary cases — fixed & independently solved cameras): **100% recall parity and 0% defect shrinkage** vs Baseline (`real_wed_red_ivory_near`: `0.95 -> 0.98 mm²`, `real_wed_eye_near`: `1.19 -> 1.42 mm²`, `real_wed_hand_ivory_near`: `5.41 -> 5.39 mm²`).
- **Visual proof:** `neon works/experiment-01/stress_2b/stress_visual_summary_v4.png`, `neon works/experiment-01/comparisons/baseline_fixedcam_vs_combined_fixedcam_mwd_r1.png`, and `neon works/experiment-01/step3_conf_only/mwd_r1/view1/confidence.png`.

## How to use it
No CLI change — run `approved_match.py` exactly as documented in PLAYBOOK §4.7:
```powershell
python wedding-u1-skill/coloring/approved_match.py <finish-guide>.3mf <out> --approved <img> --prototypes anchors.json
```
Check `view1/confidence.png` and `report.json["ambiguous_summary"]` whenever the gate returns `CANNOT_JUDGE` or `NEEDS_REVIEW` to distinguish misplaced anchors (`suspect_anchors`) from genuine physical slot-pair collisions (`top_ambiguous_pairs`).

**When *not* to rely on it alone:** Small/narrow leaks thinner than `~0.9–1.2 mm` (below the baseline `edge_tol_mm = 0.35 mm` + anti-aliasing floor) are still absorbed into the yellow edge band; always visually inspect the generated `tiles/` sheets as required by PLAYBOOK §4.7.

## Trials (other agents append here; never edit someone else's entry)
| Date | Agent | Job | Result (numbers) | Verdict |
|---|---|---|---|---|
