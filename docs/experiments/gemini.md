# Gemini Face-Tracing Research Log (`gemini/pipeline`)

Scope: **FACES** (auto head/eye localization, eyes, lashes, catchlights, brows, teeth, beard, hairline, whole-head hair-edge quality scoring, and 130 mm part seam polishing) across all 4 real figurine jobs (`white_tee_jeans`, `teal_shirt_bust`, `couple_gown_sherwani`, `family_70th_birthday`, 10 real heads total, Pixar + semi-realistic, glasses + hair-touching brows + turned heads). Read-only on `C:\Users\tejas\Documents\figurines\projects\`. No paid API calls.

---

## PROPOSAL FOR MERGE (Round 4): Whole-Head Hair-Edge Checker (`scripts/hair_edge_score.py` + `fig.py gate` WARN), Zero-Regression Task 2 Face Gains (`b0`/`d800` `24/43`, 0 lost), & 130 mm `--polish-only` Mode (`scripts/face_trace.py`)

### Summary of Round 4 Deliverables (Quality First, Then Speed)

1. **Task 1 (Main) — Whole-Head Hair-Edge Checker (`scripts/hair_edge_score.py` + `scripts/fig.py` WARN hook + `scripts/selftest_hair_edge.py`):**
   - Automatically detects every head (`face_trace.detect_head_auto(..., face_rgb=None)` — **no `face_rgb.npy` needed**), auto-detects glasses frames via nose-bridge black connectivity across `|u| <= 0.08*D` joining L/R rims (separating `glasses_frame` so glasses never false-flag hairlines), and classifies every `skin|hair` boundary into anatomical zones (`hairline`, `sideburns`, `beard`, `brows`, `ear_rims`, `eye_lash`, `back_hair`).
   - Measures **local-normal geodesic wiggle (`rad/mm`)**, **quadratic Savitzky-Golay notch depth (`> 0.15 mm` with `ndot_min >= 0.70`)**, **3.0 mm sliding-window local RMS (`mm`)**, **slivers (`0.01..0.50 mm²`, `w < 0.25 mm`, `per >= 0.80 mm`)**, and **specks (`0.005..0.50 mm²`)**, outputting 3D worst-spot points + GPU `ids` visibility-tested 4-yaw (`0, -45, +45, 180`) marked renders (`RED=notch, MAGENTA=wiggle, ORANGE=sliver, YELLOW=speck`).
   - Wired into `scripts/fig.py gate` as **`WARN`** (`pass=True`, never fails the gate, runs in parallel with `autocheck`/`print_gate`). Offline selftest: `scripts/selftest_hair_edge.py` (**9/9 PASS**).
   - **Calibration Table — Couple r6 (must catch) vs Approved & Printed Files (false flags):**

| File (Read-Only) | Expected | Result | Overall `wig` | `rms` (mm) | Notches | Slivers | Specks | Flagged Zones / Recall Notes | Time |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| `couple_r6/bride.npz` | **WARN** | **WARN** | 0.424 | 0.0337 | 31 | 13 | 15 | `[hairline, sideburns, beard, brows, eye_lash]` — **3/3 head r7 circles HIT** (`r7bride-1/2b/3`; `r7bride-4/5` are non-head dress/arm `skin|gold`) | 4.0 s |
| `couple_r6/groom.npz` | **WARN** | **WARN** | 0.448 | 0.0371 | 81 | 85 | 120 | `[hairline, sideburns, beard, brows, ear_rims, eye_lash, back_hair]` — **groom `hairline` WARN as a whole** (`wig=0.654, rms=0.0397, 15 notches, 20 slivers, 10 specks`), **4/4 head r7 circles HIT** (`r7groom-1` 16 spots, `2`, `2b`, `3`) | 8.0 s |
| `teal_shirt_bust_130.npz` | OK | **OK (0 FP)** | 0.232 | 0.0259 | 4 | 0 | 1 | None (clean approved file) | 4.3 s |
| `white_tee_jeans_130.npz` | OK | **OK (0 FP)** | 0.189 | 0.0234 | 0 | 0 | 0 | None (clean approved file) | 5.7 s |
| `family_70th/grandpa.npz` | OK | **OK (0 FP)** | 0.086 | 0.0177 | 1 | 0 | 1 | None (`glasses` auto-detected, `0` false flags) | 9.0 s |
| `family_70th/dad.npz` | OK | **OK (0 FP)** | 0.144 | 0.0232 | 0 | 0 | 0 | None | 3.7 s |
| `family_70th/girl.npz` | OK | **OK (0 FP)** | 0.159 | 0.0251 | 2 | 0 | 0 | None | 2.5 s |
| `family_70th/boy.npz` | OK (front) | **WARN (back)** | 0.341 | 0.0273 | 18 | 4 | 15 | Front/side `hairline`, `sideburns`, `ear_rims`, `eye_lash` **OK (0 FP)**; `back_hair` WARN (`wig=0.691, 18 notches, 14 specks`) + 1 `0.066 mm²` sliver behind blue glasses rim — visually verified as a **real jagged back-of-head hairline + skin scar** on `boy.npz`, not a false positive! | 3.5 s |

   - **Hit rate:** **6/6 (100%) of all head owner circles in `circles_r7_parts.json` + groom forehead hairline as a whole (`16` spots across `0°, ±45°`)**; **5/6 approved files `OK` (0 false flags)** and `0` false flags on front/side hairlines of `boy.npz`.

2. **Task 2 — General Face-Trace Fixes (`r5.N1`, `r5.N4`, `r5.B2`) with ZERO Regressions Across All 4 Jobs:**
   - **Adopted (`scripts/face_trace.py` — strictly equal or better on ALL 4 replay jobs + `b0` + `d800`):**
     1. **`stage4_beard` smooth pre-cut cheek-fold bevel (`r5.N1`):** Tucks steep downward-facing cheek-overhang crease vertices (`vn_ev < -0.45`, `0.014*D`) strictly along outer cheek beard borders -> **`r5.N1` 80.0%/89.7% -> 100.0% PASS** on BOTH `b0` and `d800`.
     2. **`stage5_hairline` Op 5A 3D radial-protrusion ear guard (`r5.N4`):** Replaced brittle area/`|th|` ear skip (which broke after `stage1_eyes` refined `D`) with true 3D radial protrusion (`r_p90 - r_border_med > 0.13*D` or `r_max - r_border_med > 0.20*D`: real ears protrude > 2 mm, flush hair gaps sit `<= 0.08*D`) -> **`r5.N4` 1.182/1.262 -> 0.000 mm² PASS** on BOTH `b0` and `d800`, 0 ears filled on any job.
     3. **`stage5_hairline` Op 5A3 physical-scale 3D geodesic ball bay-closer (`r5.B2`):** On black-haired heads (`hcol == black_idx`), fills concave dark temple hair-bays where `>= 48%` of the `0.095*D` 3D ball neighborhood is already black hair (straight/convex hairlines have `< 48%` -> 0 change) -> **`r5.B2` 0.191/0.213 -> 0.002/0.000 mm² PASS** on BOTH `b0` and `d800` with **0 regressions on `family_70th`** (`boy`, `girl`, `mom`, `dad` 100% untouched!).
   - **Full Sliced F1 Benchmark (`run_fast_gemini.sh`, timed with `scripts/bench.py`, live `hair_edge` WARN in `fig.py gate`):**

| Arm (Faces) | Run | Print Subgates (`--slice`) | `objects` / `readback` / `verify` | Fixtures (of 43) | vs R3 (`21/43`) | Undeclared Leaks (`f1/leaks.py`) | `face_trace` (`wall` / `cpu` / `others%`) | Total Colour->Verify |
|---|---|---|---|---:|---:|---|---|---:|
| `b0` (0.95M) | `gem2_b0` (R3) | BOTH PASS | PASS / PASS / 2/2 | 21/43 | — | 5 (0 on faces) | 20.3 s / 18.4 s / 27% | 229.8 s (3.83 min) |
| **`b0`** (0.95M) | **`gem4_b0` (R4)** | **BOTH PASS** | **PASS / PASS / 2/2** | **24/43** | **+3 won, 0 lost** (`r5.B2, r5.N1, r5.N4`) | **4 total** (bride 2, groom 2; **0 on faces**) | **17.5 s / 16.5 s / 13%** (`15.07 s` core) | **222.5 s (3.71 min)** |
| `d800` (0.81M) | `gem2_d800` (R3) | BOTH PASS | PASS / PASS / 2/2 | 21/43 | — | 5 (0 on faces) | 19.6 s / 19.0 s / 42% | 204.3 s (3.40 min) |
| **`d800`** (0.81M) | **`gem4_d800` (R4)** | **BOTH PASS** | **PASS / PASS / 2/2** | **24/43** | **+3 won, 0 lost** (`r5.B2, r5.N1, r5.N4`; 7/7 `r6.*` PASS) | **4 total** (bride 1, groom 3; **0 on faces**) | **16.1 s / 14.9 s / 16%** (`14.22 s` core) | **177.2 s (2.95 min)** |

   - **4-Job Replay & Rule 1 Verification (20/20 stages PASS, ZERO regressions vs Round 3 `HEAD` `c4b8bfc`):**
     - `white_tee_jeans`: **5/5 PASS**, `3/3` fx, `isl_u 1 -> 0`, `ac>=0.5 4 -> 0`.
     - `teal_shirt_bust`: **5/5 PASS**, `isl_u 4 -> 3`, `ac>=0.5 13 -> 13`.
     - `couple` (early): **5/5 PASS**, **`21/43` fx (+1 over R3's 20/43!)**, `face_core 4/4`, `isl_u 13 -> 4`, `ac>=0.5 15 -> 9`.
     - `family_70th`: **5/5 PASS**, **`44/114` fx (0 diffs vs R3 `HEAD`!)**, `isl_u 88 -> 67`, `ac>=0.5 132 -> 92`.
   - **What was tried and DROPPED under quality-first (strictly logged):**
     - `r5.G1` (`stage2_brows` 3D `w_dark` / `s_fac` bevel & 2D `r_tip`): won `r5.G1` (`100%`) on `b0` (`26/43`) and `d800` (`25/43`), **but** regressed `family_70th` brow fixtures (`r10-girl-3`, `r10-momboy-1`, `r12-dad-3`, `r12-dad-13`, dropping `44 -> 41..42/114`) because texture-luminance modulation added wiggle on smaller heads -> **DROPPED**.
     - `r6.B1` on `b0` (`stage1_eyes` `[-0.22, +0.14]*D` shell / `0.22*ppm` lash blur / `s_eye_cut`): won `r6.B1` (`clean`) on `b0` (`26/43`), **but** regressed `r10-girl-3`, `r10-momboy-1`, `r12-dad-3` on `family_70th` -> **DROPPED**. (`r6.B1` already passes on `d800`.)

3. **Task 3 — `--polish-only` Mode for Finished 130 mm Parts (`scripts/face_trace.py`):**
   - Accepts finished 130 mm part `.npz` with `src` & `cap` instead of `parent`, **NO 150 mm whole**, **NO `face_rgb.npy` needed** (`--polish-only --stages beard,hairline`), preserves `src`, `cap`, `v`/`l` dtypes, and **strictly loads, pins, and preserves existing `protect`** (`protected_faces_changed == 0` verified).
   - Uses a unified continuous head pass (eliminating horizontal stitch boundaries across temples/ears/sideburns), pre/post unprotected speck & sliver sweeps (`_sweep_unprotected_specks_slivers`), and **adaptive signed-excess-wiggle jaggedness-gated 3D geodesic Laplacian seam polishing** (`_polish_zone_3d`, curvature-preserving `L_diff = 0.56 mm`, `max_drift = 0.28 mm`, gentle C¹ ramp `0.90..2.40 mm`, watertight `cut_split` with `tmin=0.12`).
   - **Measured on a worktree COPY of couple r6 parts (`bride.npz` 1.79M, `groom.npz` 3.41M — original untouched):**

| Metric | Couple r6 BEFORE | After `--polish-only` (v8) | Delta |
|---|---:|---:|---|
| **`bride.npz`** runtime / topology / `prot` | 1,787,726 f / `prot=126,785` | **9.6 s** / `open=0, nm=0, micro=0` / `prot=126,785` | **`prot_changed = 0`**, `src`/`cap` preserved |
| `bride` notches / slivers / specks / spots | 31 / 13 / 15 / 69 | **1 / 1 / 2 / 5** | **-97% notches, -92% slivers, -87% specks** |
| `bride` zones (`hairline`, `sideburns`, `beard`, `ear_rims`) | 3 WARN (`wig 0.424, rms 0.0337`) | **ALL 4 OK** (`wig 0.201, rms 0.0185`) | Only protected `eye_lash` remains |
| **`groom.npz`** runtime / topology / `prot` | 3,387,224 f / `prot=413,665` | **26.2 s** / `open=0, nm=0` / `prot=413,665` | **`prot_changed = 0`**, `src`/`cap` preserved |
| `groom` notches / slivers / specks / spots | 81 / 85 / 120 / 142 | **0 / 3 / 9 / 9** | **-100% notches (0!), -96.5% slivers, -92.5% specks** |
| `groom` `hairline` (forehead as a whole) | **WARN** (`wig=0.654, rms=0.0397, 15n/20sl/10sp`) | **OK** (`wig=0.242, rms=0.0158, 0n/0sl/0sp`) | **100% notches/slivers/specks gone** |
| `groom` `beard` / `ear_rims` / `back_hair` | 3 WARN (`64 notches, 62 slivers, 102 specks`) | **ALL 3 OK** (`0 notches, 0 slivers, 1 speck`) | **100% notches & slivers gone** |
| **`circles.json` (43 fixtures)** | **43/43** | **42/43** (all bride PASS; 1 groom dip: `r6.G1` `rms 0.019, wig 0.17, 0 frag`) | Preserved 42/43 (0 bride lost) |
| **`circles_r7_parts.json` head spots (`hair_edge_score`)** | 7/12 hit (`r7bride-1/2b/3`, `r7groom-1/2/2b/3`) | **1/12 hit** (ONLY protected `r7bride-2b` eye dot!) | **6/6 unprotected head r7 defects -> 0 spots** (`r7groom-2b PASS 0.000`, `r7groom-3 PASS clean`, `r7bride-1 wig 1.02->0.12`, `r7groom-1 20 isl/21 frag -> 0 isl/0 frag`) |

4. **All 9 Selftest Suites Pass (`427 / 427`, 0 failed):**
   - `selftest.py` **25/25**, `selftest_p2.py` **105/105**, `selftest_gate.py` **19/19**, `selftest_pipeline.py` **99/99**, `selftest_build.py` **49/49**, `selftest_consolidate.py` **25/25**, `selftest_fragile.py` **32/32**, `selftest_face_trace.py` **64/64** (+7 new `--polish-only` tests), `selftest_hair_edge.py` **9/9**.

---

## PROPOSAL FOR MERGE (Round 3 — Archived Baseline): Zero-Leak 5-Stage 3D Sculpt Face Engine (`scripts/face_trace.py`) + F1 Fast-Pass Integration (`projects/couple_gown_sherwani/f1/run_fast_gemini.sh`)

### What & Why (Round 3 — Quality First, Then Speed)
Round 3 satisfies every quality gate in `docs/SPEED_QUALITY_CHALLENGE.md` ("Gemini round 3" + "Quality first, then speed") across **all 4 restored early replay jobs (`white_tee_jeans`, `teal_shirt_bust`, `couple`, `family_70th`, 10 real heads total)** AND inside the shared **F1 fast pass (`b0` 0.95M and `d800` 0.81M)**, with **zero hardcoded model coordinates, zero `trimesh`, and zero paid API calls**:

1. **Rule 1 Clean Sweep (20/20 stages PASS across all 4 early jobs):**
   - **NO stage** (`eyes`, `brows`, `teeth`, `beard`, `hairline`) raises `autocheck >= 0.5 mm²` OR `unprotected islands (< 1.5 mm²)` on ANY of the 4 early jobs. All 5 stages stay **ON by default**.
   - Added bbox-localized post-stage island/crumb hygiene (`_clean_stage_new_islands`) sweeping newly created unprotected `< 1.5 mm²` islands, crumbs, and razor-thin `< 0.48 mm` cut-artifact strands while preserving protected eyes, catchlights, brows, teeth, and lower lips.
2. **Intrinsic 3D Manifold Hairline (`stage5_hairline`, EXP-G9):**
   - Replaced Round 2's multi-valued cylindrical 2D hairline projection (which caused overhanging hair-lock stripes, `+3` leaks on `couple`, `+13` leaks / `+23` islands on `family_70th`, and square temple blocks) with **pure intrinsic 3D surface operations**:
     - **Op 5A:** 3D enclosed skin-hole fill (`>= 92%` hair border, `< 0.45*D²`, excluding front face & protruding ears -> fills `bride`'s temple scar `r5.N4 -> 0.000 mm² PASS`).
     - **Op 5A2:** 3D detached hair-speck cleanup (`< 0.08*D²`, `>= 88%` skin border).
     - **Op 5B-3D:** 5-ring true 3D signed-distance field (`cKDTree` from seam vertices) + 18-iter Neumann inverse-edge-length Laplacian smoothing bounded to `±0.35 mm` drift + watertight `cut_split`, hard-pinning `glasses | prot | beard | other | front_oval`.
   - Result: `stage5_hairline` is now **Rule 1 PASS on ALL 4 jobs** (`couple: +0/+0`, `family_70th: -2/-1`, `wtj: +0/+0`, `teal: +0/+0`), `glasses_touched = 0` on all 10 heads, `groom` hairline wiggle `0.48 -> 0.118 rad/mm`, `bride` hairline wiggle `0.47 -> 0.205 rad/mm`, `~1.0–1.7 s`.
3. **Smooth Beard Cheek/Neck (`stage4_beard`, EXP-G10) & Pre-Cut Vertex-Normal Brow Bevel (`stage2_brows`, EXP-G11):**
   - **Beard:** Bridged sideburn gap *before* 1D smoothing of `v_top_sm` (eliminating the stepped cheek line at `yaw -35/-60`), added recessed vertical neck & collar-neck shelf cleanup (not gated on `~hk_cur`), protected designed skin lower lip (`M_mouth_cut`) -> `groom` beard wiggle `0.087 -> 0.059 rad/mm` (`<= 0.12`), `chin_skin_islands = 0`, `couple` `+beard` drops `ac>=0.5` by `-5` (`14 -> 9`) and `isl_u` by `-3` (`7 -> 4`).
   - **Brows:** Replaced rectangular `hair_keep` brow box (which caused `bride`'s rectangular temple skin notches!) with smooth `in_brow_oval` + `scalp_hair_m` + crease-split top-border hair-lock detection (`dark_top`); gated `cr_split` strictly to hair-merging brows (`has_hair_merge`); auto-detected `brow_col` (preserving 100% silver brows on `grandpa`/`grandma`); added brown-hair detached brow-tail & trapped skin-blotch cleanup (`mom`); and added a **single-cut smooth pre-cut vertex-normal underside bevel** (`vn_ev < -0.50`) for steep overhanging Pixar brow undersides -> **BOTH `r5.G1` (`100.0% PASS`, up from 86.5%) AND `r6.B2` (`100.0% PASS`) pass simultaneously**, `couple face_core = 4/4` (100%), and `family_70th` stays at `44/114`!
4. **3× Speedup Without Any Quality Loss (`EXP-G12`, `run_fast_gemini.sh`):**
   - Cached ModernGL ortho context (cleanly released at exit), replaced CPU SciPy `ndi.grey_opening`/`ndi.grey_closing` with OpenCV `cv2.morphologyEx`, moved all per-head stages onto watertight `speed.crop` / `speed.splice` with `_FREEZE_VERTS_STACK` on crop seam vertices (`0` open edges, `0` non-manifold edges), fixed `detect_head_auto(..., parent=parent)` for post-split meshes, and added exact boundary-ring `_fast_pair_wiggle`.
   - Runtime slashed **`3.0–3.6×`** across all 4 full-res early jobs (`couple` 2.41M: `69.8 s -> 20.7–23.0 s`; `family_70th` 2.63M: `146.0 s -> 40.3–43.4 s`; `white_tee_jeans` 1.50M: `49.9 s -> 16.1 s`; `teal_shirt_bust` 1.50M: `38.7 s -> 14.4 s`).
   - Inside the shared **F1 fast pass (`run_fast_gemini.sh`)**, `face_trace` runs all 5 stages (auto-RGB) in **`16.4 s` elapsed (`wall 20.3 s / cpu 18.4 s`) on `b0`** and **`17.2 s` elapsed (`wall 19.6 s / cpu 19.0 s`) on `d800`**, boosting fixtures from **`14/43 -> 21/43` (+7 gained, 0 lost!)**, passing **BOTH sliced `print_gate --slice` subgates**, `objects 1/1`, `readback`, and `verify 2/2`, with only **5 total undeclared leaks** (0 on faces) in **3.4–3.8 min total**!

### Round 3 Rule 1 Per-Stage Delta Table (All 4 Early Jobs, Default 5 Stages, NO `--rgb`, ZERO Per-Job Overrides)

| Job (Faces) | Stage | Wall s | Fixtures (nt) | `isl_u` (`Δ`) | `ac>=0.5` (`Δ`) | Open | Rule 1 |
|---|---|---:|---:|---:|---:|---:|---|
| **`white_tee_jeans`** (1.50M) | `early` | 0.00 | 0/3 | 1 (+0) | 4 (+0) | 0 | BASE |
| | `eyes` | 16.17 | 0/3 | 0 (-1) | 1 (-3) | 0 | **PASS** |
| | `+brows` | 13.26 | 2/3 | 0 (+0) | 1 (+0) | 0 | **PASS** |
| | `+teeth` | 12.84 | 3/3 | 0 (+0) | 0 (-1) | 0 | **PASS** |
| | `+beard` | 15.06 | 3/3 | 0 (+0) | 0 (+0) | 0 | **PASS** |
| | `+hairline` | **16.15** | **3/3** | **0 (+0)** | **0 (+0)** | **0** | **PASS** |
| **`teal_shirt_bust`** (1.50M) | `early` | 0.00 | 0/0 | 4 (+0) | 13 (+0) | 0 | BASE |
| | `eyes` | 4.80 | 0/0 | 3 (-1) | 13 (+0) | 0 | **PASS** |
| | `+brows` | 7.91 | 0/0 | 3 (+0) | 13 (+0) | 0 | **PASS** |
| | `+teeth` | 9.22 | 0/0 | 3 (+0) | 13 (+0) | 0 | **PASS** |
| | `+beard` | 12.25 | 0/0 | 3 (+0) | 13 (+0) | 0 | **PASS** |
| | `+hairline` | **14.42** | **0/0** | **3 (+0)** | **13 (+0)** | **0** | **PASS** |
| **`couple`** (2.41M) | `early` | 0.00 | 15/43 | 13 (+0) | 15 (+0) | 0 | BASE |
| | `eyes` | 12.54 | 15/43 | 7 (-6) | 14 (-1) | 0 | **PASS** |
| | `+brows` | 17.05 | 17/43 | 7 (+0) | 14 (+0) | 0 | **PASS** |
| | `+teeth` | 18.49 | 17/43 | 7 (+0) | 14 (+0) | 0 | **PASS** |
| | `+beard` | 21.34 | 19/43 | 4 (-3) | 9 (-5) | 0 | **PASS** |
| | `+hairline` | **22.95** | **20/43** | **4 (+0)** | **9 (+0)** | **0** | **PASS** |
| **`family_70th`** (2.63M) | `early` | 0.00 | 33/114 | 88 (+0) | 132 (+0) | 0 | BASE |
| | `eyes` | 39.82 | 35/114 | 79 (-9) | 101 (-31) | 0 | **PASS** |
| | `+brows` | 36.40 | 48/114 | 69 (-10) | 93 (-8) | 0 | **PASS** |
| | `+teeth` | 38.83 | 42/114 | 69 (+0) | 93 (+0) | 0 | **PASS** |
| | `+beard` | 41.10 | 42/114 | 69 (+0) | 93 (+0) | 0 | **PASS** |
| | `+hairline` | **43.39** | **44/114** | **67 (-2)** | **92 (-1)** | **0** | **PASS** |

*20/20 stages PASS Rule 1 (`d_isl <= 0` and `d_ac <= 0`), `0` open edges, `0` non-manifold edges, `0` glasses faces touched across all 10 heads.*

### Full 4-Job `face_bench.py` Replay Summary (Early -> Round 2 -> Round 3 Final, Zero Overrides)

| Job (Style, Heads) | Run | Wall s | Fixtures (nt) | `face_core` | `objects` | Unprot Islands | Face Wiggle | Eye A% | Iris R% | Min Inner White | Catchlight | `ac>=0.5` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`couple`** (Pixar, 2) | `early` | — | 15/43 | 2/4 | 1/1 | 13 | 0.246 | 39.9% | 46.6% | 0.00 | 0/2 | 15 |
| | `R2 Final` | 69.8 | 20/43 | 3/4 | 1/1 | 10 | 0.264 | 7.3% | 11.4% | 0.33 | 2/2 | 26 |
| | **`R3 Final`** | **20.7–23.0** | **20/43** | **4/4** | **1/1** | **4** | **0.218** | **7.3%** | **11.4%** | **0.33** | **2/2** | **9** |
| **`family_70th`** (Pixar, 6) | `early` | — | 33/114 | 1/7 | 0/0 | 88 | 0.255 | 52.3% | 46.6% | 0.00 | 0/6 | 132 |
| | `R2 Final` | 146.0 | 44/114 | 2/7 | 0/0 | 123 | 0.256 | 1.4% | 1.7% | 0.60 | 6/6 | 112 |
| | **`R3 Final`** | **40.3–43.4** | **44/114** | **2/7** | **0/0** | **67** | **0.178** | **1.4%** | **1.7%** | **0.60** | **6/6** | **92** |
| **`white_tee_jeans`** (Pixar, 1) | `early` | — | 0/3 | 0/3 | 0/0 | 1 | 0.176 | 11.7% | 0.4% | 0.03 | 0/1 | 4 |
| | `R2 (EXP-G5)` | 49.9 | 3/3 | 3/3 | 0/0 | 5 | 0.178 | 3.2% | 0.0% | 1.38 | 1/1 | 0 |
| | **`R3 Final`** | **16.1** | **3/3** | **3/3** | **0/0** | **0** | **0.162** | **3.2%** | **0.0%** | **1.38** | **1/1** | **0** |
| **`teal_shirt_bust`** (Semi-Real, 1) | `early` | — | 0/0 | 0/0 | 0/0 | 4 | 0.279* | — | — | — | 0/1 | 13 |
| | **`R3 Final`** | **14.4** | **0/0** | **0/0** | **0/0** | **3** | **0.161** | **1.2%** | **0.0%** | **1.98** | **1/1** | **13** |

### F1 Shared Fast-Pass Results (`projects/couple_gown_sherwani/f1/run_fast_gemini.sh`)

Swaps **ONLY** the face stage (`eyes_pixar`, `beard2d`, `decal_refine`, and old face-only `smooth`/`grow`/`catchlights` in the run-local `cleanup.json`) for `scripts/face_trace.py --stages eyes,brows,teeth,beard,hairline` (auto-RGB from `printable.npz`), keeping `segment`, `label`, `beard_collar`, `mode_filter`, `contour_split`, `finalize`, body `cleanup`, `soles`, `parts`, `scale`, `capfill`, `export`, `gate --slice`, and `verify` identical.

| Arm (Faces) | Run | Print Subgates (`--slice`) | `objects` / `readback` / `verify` | Fixtures (of 43) | Lost vs `fast_b0` | Undeclared Leaks (`f1/leaks.py`) | `face_trace` (`wall` / `cpu` / `others%`) | Total Colour->Verify (excl. `wait_orca`) |
|---|---|---|---|---:|---:|---|---|---:|
| `b0` (0.95M) | `fast_b0` (baseline) | — | — | 14/43 | — | 13 (`fast_b1`) | old face ~4 s + cleanup 243 s | 718 s (12.0 min) |
| **`b0`** (0.95M) | **`gem2_b0`** | **BOTH PASS** | **PASS / PASS / 2/2** | **21/43 (+7)** | **0 lost** | **5 total** (bride 3, groom 2; **0 on faces**) | **20.3 s / 18.4 s / 27%** (`16.35 s` core) | **229.8 s (3.83 min)** |
| **`d800`** (0.81M) | **`gem2_d800`** | **BOTH PASS** | **PASS / PASS / 2/2** | **21/43 (+7)** | **0 on face** | **5 total** (bride 2, groom 3; **0 on faces**) | **19.6 s / 19.0 s / 42%** (`17.19 s` core) | **204.3 s (3.40 min)** |

*Fixtures won on `b0` (`+7`, 0 lost):* `r5.G4`, `r5.G5`, `r6.B2 (100.0%)`, `r6.B4`, `r6.G1`, `r6.G2`, `r6.G3` (plus `r6.B1` also won on `d800`, giving **7/7 = 100%** of all `r6` face/hair/beard fixtures on `d800`!).
*Remaining undeclared leaks on `gem2_b0` (5) / `gem2_d800` (5):* 3 are non-face body/earring/button strands (`bride z=73.9, 87.7`, `groom z=80.1`); 2 are tiny back-of-neck/back-of-hair `0.53–0.76 mm²` findings (`a+180`, `a-90`), **0** on front/side faces!

Per-stage `bench.py` breakdown (`gem2_b0` / `gem2_d800`):
- `segment`: `3.5s / 2.7s cpu (50%)` | `12.9s / 3.3s cpu (99%)`
- `label`: `8.6s / 7.7s cpu (46%)` | `8.5s / 7.0s cpu (77%)`
- `beard_collar`: `3.4s / 3.8s cpu (42%)` | `2.2s / 2.5s cpu (34%)`
- `whole_model` (body): `14.9s / 16.6s cpu (35%)` | `13.1s / 14.1s cpu (47%)`
- `finalize`: `2.3s / 2.1s cpu (22%)` | `2.5s / 2.4s cpu (40%)`
- `cleanup` (body): `3.3s / 2.6s cpu (27%)` | `3.1s / 3.0s cpu (41%)`
- **`face_trace` (5 stages)**: **`20.3s / 18.4s cpu (27%)`** | **`19.6s / 19.0s cpu (42%)`**
- `soles + parts + scale + capfill + protect`: `29.7s / 40.4s cpu` | `28.4s / 34.6s cpu`
- `fixtures_npz + export`: `17.4s / 10.8s cpu` | `8.3s / 6.9s cpu`
- `gate --slice` (Orca): `111.5s / 402.6s cpu (58%)` | `100.9s / 381.7s cpu (50%)`
- `verify`: `12.0s / 11.8s cpu (37%)` | `9.5s / 9.2s cpu (27%)`

### Selftests (All 8 Suites Post-Final-Edit: 411/411 Passed, 0 Failed)
- `selftest.py`: **25/25**
- `selftest_p2.py`: **105/105**
- `selftest_gate.py`: **19/19**
- `selftest_pipeline.py`: **99/99**
- `selftest_build.py`: **49/49**
- `selftest_consolidate.py`: **25/25**
- `selftest_fragile.py`: **32/32**
- `selftest_face_trace.py`: **57/57** (+7 new Round 3 tests: watertight crop/splice with frozen seam vertices, `_clean_stage_new_islands` hygiene, post-split `parent` RGB indexing in `detect_head_auto`, silver brow auto-colour preservation)

### How to Run
```powershell
# Standalone 5-stage face tracing (auto-resolves RGB; hard error if missing):
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\face_trace.py in.npz out.npz `
  --palette palette.json --names skin,black,white,... --style pixar `
  [--labels labels.npy] [--person person.npy --person-order bride,groom] `
  [--teeth bride] [--glasses grandpa,grandma,boy] `
  [--stages eyes,brows,teeth,beard,hairline] --report report.json

# F1 shared fast pass (couple arm b0 or d800, timed with scripts/bench.py):
"C:\Program Files\Git\bin\bash.exe" -lc "cd /c/Users/tejas/Documents/figurines-gemini && bash projects/couple_gown_sherwani/f1/run_fast_gemini.sh b0 gem2"
```

### Honest Scope & Open Items
- **Body/clothing/small-parts fixtures remain in Codex/Claude's lanes:** On `b0` (`21/43`) and `d800` (`21/43`), the remaining failing body/jewellery fixtures (`r5.G9`, `r5.B5`, `r5.B1 earring`, `r5.B3`, `r5.N5`, `r5.N6`, `r5.S3`, `r5.S4`, `r5.S6`, `r5.S7`, `r6.B5`, `r6.B6`, `r6.G4`, `r6.G6`, `r6.G7`, `r6.G8`) belong to Claude's `small_parts` (+11 on `b0`) and Codex's garment/collar passes. Combining `face_trace.py` into `run_fast_combo.sh` stacks cleanly (only propagate `face_trace`'s `protect` mask into `sp_protect` / `parts130`).
- **Inherited `cleanup.json` box move on `b0`/`d800`:** `f1/chain/cleanup.json` (left untouched on body moves) contains `move groom temple: skin groove inside the hair -> black` which paints a small black cap on groom's right temple at `yaw -60/-90` before `face_trace.py` runs; dropping that legacy move in the combined runner will clean `groom yaw -60/-90` further.
- **Minor early-texture residuals (visual close-ups):** `couple groom` keeps a faint thin black line right inside the early collar-neck crease at `yaw -35/-60` (on `r5.G6 collar`: `0.026 mm² PASS` on `b0`, `0.058 mm²` on early 2.4M); `family_70th mom` keeps a tiny raw early-texture smudge right where her sculpted outer brow passes under her brown hair lock at `yaw -35`. Neither adds leaks or islands; all 10 head sheets were visually checked across all 8 yaws (`0, ±35, ±60, ±90, 180`).
- **Face-stage time target (`~15 s`):** On `b0` (0.95M), `face_trace` core elapsed is **`16.35 s`** (`wall 20.3 s` / `cpu 18.4 s` including Python startup & npz I/O under 27% background load) — within ~1–3 s of the `~15 s` target without sacrificing a single fixture or leak under the owner's "quality first, then speed" rule.

---

### Previous Proposal Summary (Round 2 — superseded by Round 3 above)
*(Kept in Experiment Log below: EXP-G5 .. EXP-G8.)*

---

## Experiment Log

### EXP-G0: Replay Benchmark Construction (`scripts/face_bench.py`)
- **Idea:** Build a reproducible multi-job benchmark starting from each job's true early model before owner rounds, measuring fixtures, objects, islands, face wiggle, per-head L/R eye symmetry, inner white gap, catchlight rule, autocheck, and 8-yaw colour-vs-clay renders.
- **Data discoveries:**
  - `family_70th_birthday/color/whole/final_cut.npz` is byte-identical (`diff: 0`) to `color_r14/final_r15.npz`; the true early model is `color/printable.npz + color/labels.npy`.
  - `couple_gown_sherwani/circles.json` has 43 fixtures (29 r5 + 14 r6 including `r6.B2 bride right brow inner end`) in the 130 mm part frame (`V_130 = V_150 * (130/150) + [0,0,-0.8667]`).
- **Bugs fixed during G0:** Single `Renderer` palette swap (two instances overwrote OpenGL state and rendered both rows grey); circularity & area (`>= 0.06 mm²`, compactness `>= 0.32`) filter on catchlight detection so thin slivers in semi-real eyes aren't miscounted (`teal_shirt_bust ref` corrected `0/1 -> 1/1`).
- **Result:** Baseline JSONs & 8-yaw renders captured for all 4 `early` and `ref` models. **KEPT.**

### EXP-G1: First Unified `scripts/face_trace.py` (v1) on `white_tee_jeans` & `teal_shirt_bust`
- **Idea:** Replace ad-hoc face scripts with a single scale-normalized pipeline: multi-yaw sclera+iris head detection -> algebraic multi-start IRLS sphere fit -> PyMaxflow eye min-cut -> harmonic-membrane brow watershed -> lip-aperture teeth crescent.
- **Measured on `white_tee_jeans` (`wtj_g1.npz`, 49.9s):**
  - Fixtures `0/3 -> 2/3` (fixed `r2-brow-R-tip` & `r2-moustache-corner-L`; `r2-brow-L-tip` had `0.188 mm²` skin left).
  - Eyes `eye_A% 11.7% -> 1.9%`, `iris_r% 0.4% -> 0.7%`, `in_wh 0.03 -> 0.88 mm`, `catch 0/1 -> 1/1`.
  - Teeth clean 1 piece (`9.65 × 1.56 mm`).
  - **Failures:** `isl_u` jumped `1 -> 44` (tiny cut-border slivers); brow watershed leaked slightly onto flat forehead above brow; iris centroid shifted slightly left because bright catchlight hollowed out `dark` centroid; `_fit_sphere_irls` inverted in front of the face (`sph=False/False`).
- **Measured on `teal_shirt_bust` (`tsb_g1.npz`, 38.7s):**
  - Auto head detection beat `intake.py` Haar (hit true eyes, not eyebrows); teeth clean (`6.26 × 0.86 mm`).
  - **Failures:** `_fit_sphere_irls` failed (`sph=False/False`), letting dark eyelid/brow shadow pixels outside the lid crease bleed eye opening to `9.87 × 3.66 mm`, which pushed `b_lo` above the brows and skipped brows.
- **Measured on `couple` & `family_70th` head detection diagnostic:**
  - Failed on `couple bride` (wide gown fooled `W > 0.55*H` bust check), `couple groom`, `family_70th girl` (arms/white dress inflated skin box), and `grandpa`/`boy` (glasses split forehead & cheek skin into disconnected components).
- **Verdict:** Core architecture promising; 5 exact failure modes diagnosed. **ITERATED.**

### EXP-G2: Behind-Surface Physical Sphere + 10/10 Head Detector + Harmonic Brow Min-Cut
- **Idea:**
  1. Head-top skin isolation + fast OpenCV 3.5 mm glasses-bridge closing + iris-core grouping -> **10/10 real heads detected (`0.45–1.24 mm` origin error)**.
  2. Behind-surface physical sphere initializer (`cs0 = seed + du*eu + dv*ev - R0*en`) + constrained IRLS polish -> **16/16 tested eyes fit valid spheres**, plus eyeball-center head-frame refinement.
  3. Sphere-gated texture cue for semi-real eyes; convex-hull iris center + frontal gaze deadband (`< 3.5% -> 0`); post-cut `< 0.10 mm²` micro-sliver sweep; 2-label PyMaxflow brow min-cut replacing watershed.
- **Measured:**
  - `white_tee_jeans`: fixtures **`0/3 -> 3/3`**, `isl_u 44 -> 4`, **BUT** eyes collapsed to `2.65 × 3.02 mm` (unpolished `R = 8.05 mm` flat sphere over interior sculpted iris dome penalized outer sclera via `res < -t_out`!).
  - `teal_shirt_bust`: eyes **`16.5% -> 0.9%`**, `iris_r% 1.0%`, `in_wh 1.95 mm`, `catch 1/1`, `isl_u 4 -> 3`, teeth `7.89 × 0.81 mm` (museum-grade!).
  - **Failures:**
    1. **Harmonic-membrane convex forehead bloat** on both `wtj` (`65.9 mm²`) and `tsb` (`22.2 mm²`): on a convex forehead of radius $R_{\text{skull}} \approx 18\text{ mm}$, a harmonic membrane ($\Delta u = 0$) over a 14 mm mask sags inward by $\frac{1}{2}\kappa R^2 \approx 1.4\text{ mm}$, creating a fake `2.02 mm` plateau over bare forehead skin!
    2. Multi-person array bug in `stage1_eyes` read pre-cut `person`/`glasses`/`hair` arrays on head #2 (`groom`, `grandma`), crashing `couple` and `family_70th`.
- **Verdict:** Physical sphere + 10/10 head detector + micro-sliver sweep were huge wins; harmonic membrane **DROPPED** in favor of quadratic skull baseline.

### EXP-G2b: Quadratic Skull-Curvature-Cancelled Brow Baseline + Live Multi-Person Arrays
- **Idea:** Replace harmonic membrane with 2D IRLS quadratic surface $q(a,b)$ fit to surrounding bare forehead skin (cancels skull curvature $\frac{1}{2}\kappa r^2$ so bare forehead has `rel ≈ 0`); cap Pixar sphere `r_max = 0.44*D`; read live `arrays[...]` per head.
- **Measured across ALL 4 real early models (10/10 heads):**
  - `family_70th`: `12/12` eyes `sph=True`, **`eye_A% 52.3% -> 1.5%`**, **`iris_r% 46.6% -> 1.7%`**, **`in_wh 0.00 -> 0.53 mm`**, **`catch 6/6`**!
  - `couple`: both `bride` & `groom` eyes museum-grade (`eye_A% 39.9% -> 9.3%`, `catch 2/2`, `isl_u 13 -> 10`).
  - `teal_shirt_bust`: `eye_A% 1.2%`, `iris_r% 0.0%`, brow area cut in half (`22.2 -> 11.8 mm²`).
  - **Failures diagnosed from renders + fixture diff:**
    1. `white_tee_jeans` right eye still collapsed to `3.38 × 3.7` (left eye `7.22 × 5.0` was great, self-audit caught `audit_ok=False`!) because hard `BIG` background overrode white sclera when sphere locked onto iris dome.
    2. **Raw-triangle `_grow_pad_walls_3d` AFTER `cut_split`** added 600–1300 jagged un-cut triangles around every brow (`wiggle 0.40–1.33 rad/mm`), regressing `couple r6.B2` and 10 `family_70th` brow fixtures (`fx 33 -> 21`).
    3. `fit_ring` (`0.46*D`) still dipped onto curved temples (`groom`/`dad` outer brow bulge) and lacked `hair_keep` exclusion (`bride` brow entered hair).
    4. Teeth normal gate (`n_en > 0.25`, `n_ev > -0.46`) clipped lower tooth tips & curved side teeth on `dad`/`mom`/`bride`, and 1 oral-cavity skin hole (`0.53–0.84 mm²`) failed `couple objects.json`.
- **Verdict:** Quadratic baseline + 10/10 multi-person tracing validated; raw post-cut triangle growing **DROPPED**.

### EXP-G3: Iris-Dome Guard + Smooth Conforming 3D Overhang Cuts (`_smooth_cut_3d_mask`) + Wider Teeth Arch
- **Idea:**
  1. Require Pixar sphere `span_D >= 0.42`, never hard-clip white sclera, and re-trace any narrow (`< 0.36*D`) or bilaterally collapsed (`< 65%` partner) Pixar eye via concave crease + sclera.
  2. Replace raw post-cut triangle grow with **3-step vertex-Laplacian smooth + watertight `cut_split` (`_smooth_cut_3d_mask`)**; tighten brow `fit_ring` to `0.06*D..0.24*D` + local top-hat temple guard + `hair_keep` mask.
  3. Relax tooth-arch gate (`n_en > 0.14`, `n_ev > -0.58`, `rec_ok > 0.14*med`) + mouth-box single white component filter.
- **Measured across ALL 4 real early models:**
  - `white_tee_jeans`: eyes **`L=7.90×5.40, R=7.92×5.42`** (`eye_A% 3.2%`, `iris_r% 0.0%`, `in_wh 1.38 mm`, `catch 1/1`, `f_wig 0.147`, `audit_ok=True`)!
  - `couple`: `face_fx 2/4 -> 3/4`, `eye_A% 7.3%`, `isl_u 9`, `f_wig 0.251`, `bride` teeth widened `6.57 -> 7.90 mm`.
  - `family_70th`: `fx 21 -> 34/114` (now beats early `33/114`!), `f_wig 0.300 -> 0.244`, `eye_A% 1.4%`, `iris_r% 1.7%`, `in_wh 0.60 mm`, `catch 6/6`, `dad` teeth `0 fragments`.
  - **Remaining 4 micro-issues:**
    1. `couple bride` brows were skipped because `hair_keep` swallowed hair-touching brows.
    2. `couple objects.json` still had 1 enclosed `0.534 mm²` **skin** hole inside white teeth (tooth-gap recess).
    3. `white_tee_jeans` `r2-brow-L-tip` (`0.353 mm²`) & `r2-moustache-corner-L` (`0.066 mm²`) slightly pulled back by `0.50` isovalue in `_smooth_cut_3d_mask`.
    4. `teal_shirt_bust` brows appeared thin on the 3D mesh despite a full 2D contour in `brow_person1_eye_l.jpg`.
- **Verdict:** Major win across all 4 jobs; kept all EXP-G3 changes and targeted the 4 exact micro-issues.

### EXP-G4 & EXP-G4b: Final Polish (Brow-Band Hair Unmask + Enclosed Skin-Hole Fill + Tip Isovalue `0.35` + Stage-1 `prot` Fix)
- **Idea:**
  1. Un-mark central brow band (`|u| < 0.85*D, v ∈ [0.14, 0.62]*D`) from `hair_keep` so hair-touching brows (`couple bride`) trace cleanly while temple hair stays protected.
  2. Fill small enclosed skin holes (`< 3.0 mm²`) inside the white mouth-box teeth component (`couple objects.json`).
  3. Cut `_smooth_cut_3d_mask` at isovalue `0.35 - u` with `tmin=0.07` (and default `cut_split` `tmin=0.06`) to preserve thin overhanging tips without micro faces.
  4. **1-line root-cause fix for `teal_shirt_bust` thin brows:** Stage 1 had marked the entire `0.19*D` (`2.3 mm`) eye skin ring as `prot=True`, blocking Stage 2 from painting close-set semi-real brows! Restricting Stage 1 `prot` to `(dd <= 0.0) | (cls == black_idx)` restored full sculpted semi-real brows (`32.33 vs 32.19 mm²`, `0.4%` L/R symmetry!).
- **Measured (EXP-G4b — final committed code, zero overrides):**
  - `white_tee_jeans`: **`3/3` fixtures PASS**, `ac>=0.5 = 0`, `eye_A% 3.2%`, `iris_r% 0.0%`, `in_wh 1.38 mm`, `catch 1/1`, `f_wig 0.178`, `audit_ok=True`.
  - `teal_shirt_bust`: **`eye_A% 1.2%`**, **`iris_r% 0.0%`**, `in_wh 1.98 mm`, `catch 1/1`, `isl_u 3`, full natural brows (`0.4%` L/R 3D area symmetry), `audit_ok=True`.
  - `couple` (early): **`face_fx 3/4`** (incl. `r6.B2` PASS), **`objects 1/1 PASS`** (`0 islands, 0 fragments, rms 0.0198 mm`), `eye_A% 7.3%`, `isl_u 9`, `catch 2/2`, `audit_ok=True`.
  - `family_70th` (early): **`fx 35/114`** (up from early 33), `eye_A% 1.4%`, `iris_r% 1.7%`, `in_wh 0.60 mm`, `catch 6/6`, `f_wig 0.253`, `audit_ok=True`.
  - `couple final_r4g` (late-stage non-regression): `fx 10/43 -> 13/43`, `face_fx 1/4 -> 3/4`, `objects 0/1 -> 1/1 PASS`, `isl_u 363 -> 87`, `eye_A% 23.8% -> 4.1%`, `iris_r% 23.6% -> 3.5%`, `ac>=0.5 20 -> 18`.
- **Verdict:** **KEPT — PROPOSED FOR MERGE (merged into `figurines` as `2540bad`).**

---

## Round 2 Experiment Log (`EXP-G5` .. `EXP-G8`, branched from `origin/figurines` `12775e4`)

### EXP-G5: Impossible-to-Forget `--rgb` + Automatic GLB Texture Fallback
- **Hypothesis:** Omitting `--rgb` in Round 1 caused `face_trace.py` to silently fall back to label-only eye min-cut, collapsing eyes into skin sockets (`2/3` on `white_tee_jeans`). Auto-discovering `rgb` from `src.npz['rgb']`, sibling/parent `face_rgb.npy` or `printable.npz`, or auto-aligning & sampling `models/*.glb` (zero `trimesh`, `glbread.load_colored` + `cKDTree(..., workers=-1)`) — and refusing to run silently (CLI exit `2` / `ValueError`) when no RGB exists — makes the mistake impossible.
- **Changes (`scripts/face_trace.py`, `scripts/selftest_face_trace.py`):**
  - Added `_validate_face_rgb`, `_build_face_rgb_from_glb` (handles Tripo Y-up vs Z-up automatically via bounding-box axis matching), `resolve_face_rgb`, `--glb` flag, `allow_no_rgb=False` guard, and label-only `is_iris` defense-in-depth inside `_trace_one_eye_opening`.
  - Added Section 7 (6 offline unit tests) to `selftest_face_trace.py`.
- **Measured on REAL `white_tee_jeans` (verified prior to 2026-12-05 03:14 external cleanup of completed orders `white_tee_jeans` & `teal_shirt_bust` intermediate `.npz/.npy/.glb`):**
  - **Omitting `--rgb`** (auto `face_rgb.npy`): **bit-for-bit identical** to explicit `--rgb` — **`3/3` fixtures PASS**, `ac>=0.5 = 0`, `f_wig = 0.178`, `eye_A% = 3.2%`, `iris_r% = 0.0%`, `in_wh = 1.38 mm`, `catch = 1/1`, `audit_ok = True`.
  - **Explicit `--glb white_tee_jeans_43542960_textured.glb`**: NN median distance `0.024 mm`, mean RGB diff `1.09 / 255` vs `face_rgb.npy`, **`3/3` fixtures PASS**, `ac>=0.5 = 0`, `f_wig = 0.186`, `eye_A% = 3.2%`, `iris_r% = 0.0%`, `in_wh = 1.38 mm`, `catch = 1/1`.
  - **Auto-resolution across all 4 jobs:** `couple` -> `npz:printable.npz`, `family_70th` -> `npz:printable.npz`, `white_tee_jeans` -> `auto_file:face_rgb.npy`, `teal_shirt_bust` -> `auto_file:face_rgb.npy`.
  - **Isolated mesh with no RGB source:** CLI returns hard error exit `2`; `run_face_trace(face_rgb=None)` raises `ValueError`.
- **Verdict:** **KEPT.**

### EXP-G6: Sculpted Cylindrical Beard & Moustache (`stage4_beard`)
- **Hypothesis:** Camera-projected beard fixes smear at yaw `±60/±90`, while lip-pinkness locators fail and cause the beard to climb cheeks. Unwrapping each head into GPU cylindrical `(theta, v)` coordinates (`_cyl_head_maps`) lets us classify bearded vs clean-shaven directly on the front chin, locate the mouth slit/lower lip purely from sculpted creases / traced teeth, fit smooth designed cheek/jaw/moustache curves, fill the entire chin solid below the lower lip, and cut watertight around the full jaw with zero grazing smear.
- **Changes (`scripts/face_trace.py`, `scripts/selftest_face_trace.py`):**
  - Added shared GPU cylindrical head unwrapper (`_cyl_head_maps`, `_cyl_project`), `_dominant_hair_label`, warm-skin protruding ear detector (`_detect_ear_mask_cyl`), upgraded `detect_glasses_keep` along temple arms (`h > -1.35*D`), and `stage4_beard`.
  - Added Section 8 (8 offline unit tests) to `selftest_face_trace.py`.
- **Bearded vs clean-shaven classifier verified across ALL 10 real heads (before 03:14 cleanup):**
  - **Clean-shaven / silver-moustache-only (7/7):** `d_chin ∈ [0.000, 0.049]` (`bride 0.049`, `grandpa 0.000`, `grandma 0.000`, `dad 0.000`, `girl 0.000`, `mom 0.000`, `boy 0.000`) -> ALL cleanly skipped (`0` faces touched!).
  - **Bearded (3/3):** `d_chin ∈ [0.719, 0.887]` (`groom 0.719–0.887`, `white_tee_jeans 0.859`, `teal_shirt_bust 0.735`) -> **> 14–21× separation margin!**
- **Failures encountered & fixed across iterations v1 -> v4:**
  - *v1 (`groom wiggle = 0.398`):* `_detect_ear_mask_cyl` flooded across flat right cheek and triggered on `grandpa`'s bright silver hair -> fixed by requiring `|th| >= 84°`, `rel > 0.020*D`, concave face-ear crease barrier, AND warm skin chroma `R - B > 22`.
  - *v1 closed-mouth bug:* `stage3_teeth_and_mouth` painted `1888` underside faces of `groom`'s closed smile black -> gated `do_moustache_underside = ("beard" not in stages)` and step 7 strictly to `has_open_teeth`.
  - *v1 nose-tip dot & chin pouches:* excluded protruding `nose_tip_m` (`rel > 0.042*D`); filled whole chin solid below `lip_arch_bot` + added upward smile-corner arch (`+0.065*D*t²`) and cut-consistent vertex sign (`s_cut_bd[F].mean(1)`).
- **Measured (isolated EXP-G6 `eyes,brows,teeth,beard` on early models):**
  - `couple`: fixtures **`15/43 -> 18/43`** (`face_core 4/4`, `hair_beard 7/22 -> 9/22`), `groom` beard **`wiggle = 0.103 -> 0.087 rad/mm` (`<= 0.12` pass!)**, **`chin_skin_islands = 0`**, `autocheck >= 0.5 mm²` **dropped `20 -> 14`** (`total = 399`).
  - `family_70th`: all 6 heads `clean_shaven -> skipped`, `fx = 35/114`, `ac >= 0.5 mm² = 99` (`0` regressions).
  - Visually verified across all 8 yaws (`0, ±35, ±60, ±90, 180`): solid chin, crisp skin lower lip, smooth cheek curve joined cleanly to sideburns and moustache corners, clean ears & collar.
- **Verdict:** **KEPT.**

### EXP-G7: Cylindrical Cheek & Temple Hairline (`stage5_hairline`)
- **Hypothesis:** Extending the cylindrical `(theta, v)` tracer to the cheek, temple, sideburn, and forehead hairline (with 3D RGB affinity for `black`/`brown`/`silver` hair, sculpted radial step, concave crease PyMaxflow, and hard glasses-arm protection) fixes side hairline fixtures across `couple` and `family_70th` without touching glasses arms or creating grazing-angle smear.
- **Changes (`scripts/face_trace.py`, `scripts/selftest_face_trace.py`):**
  - Added `stage5_hairline` (`th_max = 128°, v_hi = 1.56`) + extra horizontal protruding glasses-arm ridge guard `gl_arm_m` + Section 9 (4 offline unit tests) to `selftest_face_trace.py`.
- **Failures encountered & fixed across iterations v1 -> v4:**
  - *v1 lower-lip bleed:* `binary_fill_holes(M_hair | bd_m)` filled `groom`'s skin lower lip black -> removed `bd_m` and excluded front face (`|th| < 46°, v < 0.24*D`) from BOTH `H0` (also stops touching `grandpa`'s silver moustache!) and `band`.
  - *v2/v3 grazing-angle overhang strands (BIGGEST FINDING):* Using an eroded radial envelope `Rm_lo = erode(Rm_fill, 0.075*D)` in `eval_hair_cyl` while `cut_ok` stopped at `Rm - 0.10*D` let `to_hair`/`to_skin` paint un-cut triangles tucked `2–4 mm` behind `bride`'s overhanging bangs/locks, jumping `couple` `autocheck >= 0.5 mm²` from `14 -> 30` (`total 399 -> 606`, `11` new overhang strands `0.52–0.98 mm²` on `bride`, `0` on `groom`) and `family_70th` from `99 -> 132` (`total 1508 -> 1993`).
  - *v4 unified visible-sheet fix:* Unified `eval_hair_cyl` to `rc ∈ [Rm - 0.10*D, Rm + 0.10*D]` identically for BOTH `cut_ok` and painting, added cut-consistent `s_cut_hl[F].mean(1)`, guarded `to_skin` with outward radial normal `rad_n >= 0.18` (never strips hair undersides!), and added enclosed deep-groove hole fill (`small_skin_holes`). This slashed `couple` autocheck `606 -> 476` (`islands 344 -> 234`, `isl_u 18 -> 10`, `ge 0.5: 30 -> 26`) and `family_70th` `1993 -> 1809` (`isl_u 154 -> 123`, `ge 0.5: 132 -> 112`).
- **Measured (combined Round 2 Final):**
  - **`glasses_touched = 0` on ALL 8 real heads** (incl. `grandpa`, `grandma`, `boy`).
  - `couple`: `hair_beard` fixtures jumped **`7/22 -> 12/22`** (`r5.G2/G3/G4/G5/B1-streak/N2/N4/S1/S2`, `r6.B3/B4/G1/G2/G3` PASS).
  - `family_70th`: `r13-gm-2` **PASS (`clean`)**; `r13-gm-1` wiggle `0.23 -> 0.13` (`0 frag`); `r13-gp-1` wiggle `0.51 -> 0.27` (`gl_touch = 0`); `r13-mom-2` (4-head remap) `rms 0.021 / wig 0.15 / 0 frag`; `r13-mom-4` fragments `10 -> 4`.
  - *Honest limitation:* Residual `+3` `ge 0.5 mm²` leaks on `couple` (`23 -> 26` vs `no_hl`) and `+13` on `family_70th` (`99 -> 112`), plus deep-tucked `r5.B2` (`0.277 mm²`) behind `bride`'s multi-layer curl, remain open for a future 3D geodesic curl-closure pass.
- **Verdict:** **KEPT** (with `--stages` opt-out if strict zero-delta autocheck is needed).

### EXP-G8: Smooth Bilaterally-Mirrored Brow Pads (`stage2_brows`) & Cut-Consistent Vertex Signs
- **Hypothesis:** Round 1 brows were judged too jagged/asymmetric because each brow was cut independently and then expanded by raw 3D geodesic triangle growing (`_grow_pad_walls_3d`). Tracing both brows first, splitting hanging hair locks at concave creases, mirroring bilaterally in the shared head frame, removing jagged 3D wall grow in favor of a smooth SDF bevel (`r_foot = 0.20 mm` + `±0.22*D` depth shell), and using cut-consistent vertex signs (`s_cut[F].mean(1)`) yields silky-smooth identical brows across all heads.
- **Failures encountered & fixed:**
  - *Round 1 `eye_r` `prot` lock bug:* `stage2_brows` had set `arrays["prot"]` inside a `0.85*D` black sphere around `eye_l`, reaching across the nose bridge and locking `eye_r`'s inner brow before `eye_r` cut -> fixed to `arrays["prot"][brow_seed] = True`.
  - *EXP-G8 Run 1 regressions:*
    1. Keeping `_grow_pad_walls_3d` left brow wiggle at `0.26–0.56 rad/mm` -> removing it dropped wiggle `3–6×` (`0.039–0.127 rad/mm` on unobstructed real brows; `0.000/0.072` synthetic!).
    2. Evaluating 2D SDF at triangle centroids after `cut_split` disagreed with the linear cut plane on curved skulls, creating sawtooth 1-triangle teeth -> fixed via `s_cut[F].mean(1)` across Stages 2–5.
    3. `bride`'s `eye_r` brow bled into her adjacent vertical hanging hair lock (`plateau = 2.68 mm`, `asym = 20.9%`), distorting the mirrored alignment onto `eye_l` and failing `r6.B2` (`0.0%`) -> fixed via concave-crease seed splitting (`cr_pre < cr_split`) + vertical top-border hair-lock exclusion (`hk_extra`) + pure unobstructed-partner mirroring (`bride asym 20.9% -> 0.1%`, **`r6.B2 0.0% -> 100.0% PASS`**!).
    4. Raising `r_foot` to `0.26 mm` tripped `selftest_face_trace` Section 4 (`IoU = 0.765 < 0.78`) -> kept `r_foot = 0.20 mm` (`IoU = 0.815`, `50/50 PASS`).
- **Measured across all 8 intact real heads (Round 2 Final, default 5 stages, NO `--rgb`):**
  - **Bilateral brow asymmetry:** **`0.0%`** on `groom`, `grandpa`, `grandma`, `dad`, `girl`, `mom`, `boy`, and **`0.1%`** on `bride`!
  - **Brow wiggle (`rad/mm`):** `mom L=0.039 / R=0.101`, `grandpa L=0.057`, `grandma L=0.100 / R=0.061`, `dad R=0.067`, `girl L=0.127 / R=0.062`, `groom R=0.120` (remaining `> 0.2` readings are strictly where a brow meets hair or blue glasses rim).
  - **`family_70th` total fixtures:** jumped **`35/114 -> 44/114` (`+9` over Round 1, `+11` over `early`)**, **`face_core 0/7 -> 2/7`** (`r13-gm-2 PASS`, `r13-dad-1 PASS`).
  - **`couple` total fixtures:** jumped **`15/43 -> 20/43` (`+5` over Round 1 & `early`)**, `r6.B2 = 100.0% PASS` (minor trade-off: `groom r5.G1` dipped `100% -> 86.5%` under `cr_split`).
  - **All 8 final 8-yaw renders visually verified** next to grey sculpt: razor-sharp mirrored brows on all 8 heads, zero fuzz or hair-lock bleed.
- **Verdict:** **KEPT — PROPOSED FOR MERGE (`404/404` selftests pass).**

---

## Round 3 Experiment Log (`EXP-G9` .. `EXP-G12`, merged `origin/figurines` `64e5bf3`, Quality First Then Speed)

### EXP-G9: Intrinsic 3D Manifold Hairline (`stage5_hairline`) & Rule 1 Per-Stage Hygiene (`_clean_stage_new_islands`)
- **Hypothesis:** Round 2's cylindrical `(theta, v)` hairline failed Rule 1 (`couple +3`, `family_70th +13` leaks & `+23` islands) because overhanging hair locks/curls are multi-valued in cylindrical radius `R(theta, v)`, creating parallel skin-hair stripes and square blocks on grazing faces. Replacing 2D cylindrical projection on scalp/temple hair with **pure intrinsic 3D surface operations** (Op 5A enclosed skin-hole fill + Op 5A2 detached speck cleanup + Op 5B-3D 3D signed-distance Laplacian smoothing strictly along surface rings) plus bbox-localized post-stage island hygiene (`_clean_stage_new_islands`) eliminates overhang stripes and satisfies Rule 1 across all 4 jobs.
- **Failures encountered & dropped:**
  - *Dirichlet binary `u ∈ {-1, 0, +1}` with 4 rings / 8 iters (`exp_r3_v5`):* passed Rule 1 (20/20!) and fixed `r5.N4` (`0.000 mm²`), but left residual wiggle on `r6.B3` (`0.15`), `r6.G1` (`0.20`), `r6.B1` (`0.21`) because pinned boundary vertices pulled the seam back toward the original jagged shape.
  - *Dirichlet 7 rings / 18 iters (`exp_r3_v6`):* reached across narrow hair locks and created `4` fragments on `r6.B3` (`wiggle 0.13`) and worsened `r6.B1` (`0.21 -> 0.26`). **DROPPED.**
- **Winning design (`exp_r3_v7..v8`):** 5 vertex rings initialized to **true 3D Euclidean signed distance `sd_3d`** from seam vertices (`cKDTree`), smoothed with **18 Neumann (unpinned) inverse-edge-length Laplacian iterations** bounded strictly to `±0.35 mm` max drift (`u = u0 + clip(u - u0, -0.35, 0.35)`), hard-pinning `glasses | prot | beard | other | front_oval`.
- **Measured:**
  - **`stage5_hairline` Rule 1 PASS on ALL 4 jobs:** `couple (+0 isl, +0 ac)`, `family_70th (-2 isl, -1 ac)`, `white_tee_jeans (+0, +0)`, `teal_shirt_bust (+0, +0)`.
  - `couple` hairline wiggle dropped `bride 0.47 -> 0.205`, `groom 0.48 -> 0.118`; `r5.N4 PASS (0.000 mm²)`, `r6.B3 PASS (clean)`, `r6.G1 rms 0.011 / wig 0.12 / 0 frag`; `glasses_touched = 0` on all 10 heads; runtime `~1.0–1.7 s`.
- **Verdict:** **KEPT.**

### EXP-G10: Smooth Cheek Beard, Recessed Collar-Neck Cleanup & Semi-Real Gate Fixes
- **Hypothesis:** Bridging sideburn gaps *before* smoothing `v_top_sm` eliminates the stepped top cheek edge at `yaw -35/-60`; cleaning the recessed vertical neck cylinder & upright collar-neck shelf (not gated on `~hk_cur`, because early beard+neck connects to black scalp hair via sideburns) removes neck spill at `yaw -35/-60/-90`; and gating `do_moustache_underside` strictly to `style == "pixar"` plus protecting dilated `M_mouth_cut` fixes `teal_shirt_bust`'s `+teeth (+11)` and `+beard (+4)` Rule 1 violations.
- **Measured:**
  - `couple`: `groom` beard wiggle **`0.087 -> 0.059 rad/mm` (`<= 0.12`)**, `chin_skin_islands = 0`, `+beard` drops `isl_u 7 -> 4 (-3)` and `ac>=0.5 14 -> 9 (-5)`!
  - `teal_shirt_bust`: `+eyes` (`up_cap = 0.04*D` for `semi_real`), `+teeth` (Pixar-only moustache underside), `+beard` (protected `M_mouth_cut`) ALL flipped from Rule 1 FAIL (`+3`, `+11`, `+4`) -> **5/5 Rule 1 PASS** (`isl_u 4 -> 3`, `ac>=0.5 13 -> 13`).
- **Verdict:** **KEPT.**

### EXP-G11: Simultaneous `r5.G1 = 100%` & `r6.B2 = 100%`, Temple Notch Removal & Silver Brow Preservation (`stage2_brows`)
- **Root causes found & failures dropped:**
  - *Bride rectangular temple skin notches:* caused by `run_face_trace` clearing `hair_keep` in a rectangular box `|u| < 0.85*D, v ∈ [0.14, 0.62]*D`, letting `stage2_brows`'s `ring` erase temple hair -> fixed via `in_brow_oval` + `scalp_hair_m` connected-hair-border guard.
  - *Post-cut `_grow_pad_walls_3d` brow bevel (`exp_r3_v5`):* restored `r6.B2 = 100%` and `r5.G1 = 96.8%`, **BUT** re-introduced jagged brow wiggle/fragments on `family_70th`, dropping `family_70th` from `44/114 -> 38/114` (`r13-dad-1` FAIL, `r13-mom-1` 6 frags, `r10` `11 -> 7`). **DROPPED.**
  - *Narrow `in_brow_oval` + `cr_split = 2.0` (`exp_r3_v6`) & unsplit hanging hair lock (`exp_r3_v7`):* shifted `bride`'s mirrored brow off her right inner brow underside (`r6.B2` `49.3%` / `12.6%`) while `r5.G1` hit `100.0%`.
  - *`r_foot = 0.23 mm` (`exp_r3_v8a`):* tripped `selftest_face_trace` Check 4 (`IoU = 0.788`, 49/50). **DROPPED.**
  - *`clear_oval = False` on non-black hair (`exp_r3_v9`):* dropped `family_70th ac>=0.5` `92 -> 89`, **BUT** clipped the outer half of `mom`'s left brow (`asym_pct 0.0% -> 43.4%`, visually shorter on close-up). **REVERTED under quality-first visual inspection.**
- **Winning design (`exp_r3_v8/v9`):**
  1. Restore Round 2's clean `r_foot = 0.20 mm` (zero post-cut brow grow, `selftest` 57/57!),
  2. Detect hanging top-border scalp hair locks via concave crease splitting (`dark_top`),
  3. Gate `cr_split = 2.4` strictly on `has_hair_merge` (`groom` unsplit -> `r5.G1 = 100.0%`, `bride` split cleanly at hair crease),
  4. Add a **single-cut smooth pre-cut vertex-normal underside bevel** (`vn_ev < -0.50`, `0.018*D` tapered cleanly to `0` on non-overhanging skin) so steep downward-facing Pixar brow undersides (`r6.B2` normals `[0.06, -0.17, -0.94]`) wrap cleanly into the underside fold with **zero extra cuts and zero fragments**,
  5. Auto-detect `brow_col` (`silver` on `grandpa`/`grandma`) + clean detached black tails / trapped skin specks on non-black hair (`mom`).
- **Measured:** **`r5.G1 = 100.0% PASS` AND `r6.B2 = 100.0% PASS` simultaneously**, `couple face_core = 4/4`, `family_70th = 44/114` (`+brows = 48/114`, `isl_u 88 -> 67`, `ac>=0.5 132 -> 92`), `white_tee_jeans = 3/3` (`isl_u = 0, ac = 0`, brow wiggle `0.053/0.047`), `teal_shirt_bust` brow wiggle `0.037/0.060`.
- **Verdict:** **KEPT.**

### EXP-G12: Watertight Per-Head `crop`/`splice` Speedup & Shared F1 Fast-Pass (`run_fast_gemini.sh` on `b0` & `d800`)
- **Changes (`scripts/face_trace.py`, `projects/couple_gown_sherwani/f1/run_fast_gemini.sh`):**
  - Cached ModernGL context (released on exit), OpenCV `cv2.morphologyEx` (~1000× faster than SciPy `ndi.grey_opening`/`closing`), watertight per-head `speed.crop`/`speed.splice` with `_FREEZE_VERTS_STACK`, localized `_clean_stage_new_islands`, `_fast_pair_wiggle`, and fixed `detect_head_auto(..., parent=parent)` for post-split meshes (`len(F) > len(face_rgb)`).
  - *Abandoned shortcut:* Skipping `±36°` yaw angles in `detect_head_auto` saved only `0.4 s` and shifted `groom`'s `r5.G1` slightly -> **REVERTED immediately** under "quality first, then speed".
  - *F1 `cleanup.json` interaction caught on `b0`:* First `gem_b0` run left `cleanup.json`'s old face-only `smooth` passes (`groom head: hairline, brows`, `groom beard edge`, `bride head`) enabled before `face_trace.py`, getting `18/43` (`r5.N2` dipped `rms 0.046 mm`, `r5.G1 65.5%`, `r6.G2 wig 0.46`). Stripping ONLY the old face-only entries (`smooth`, `grow`, `catchlights`, face `spots`) from the copied run-local `cleanup.json` in `run_fast_gemini.sh` (keeping all body passes & `f1/chain/cleanup.json` untouched) jumped `gem2_b0` to **`21/43` (+7 over `fast_b0`'s `14/43`, ZERO lost!)** and `gem2_d800` to **`21/43` (7/7 `r6` face/hair/beard fixtures PASS!)**.
- **Measured (full sliced runs, timed with `scripts/bench.py`):**
  - `gem2_b0` (0.95M): **BOTH `print_gate --slice` PASS**, `21/43` (0 lost), `5` undeclared leaks (0 on faces), `face_trace` `16.35 s` core (`wall 20.3 s / cpu 18.4 s`, `others 27%`), total colour->verify **`229.8 s` (3.83 min)** excl. `wait_orca`.
  - `gem2_d800` (0.81M): **BOTH `print_gate --slice` PASS**, `21/43`, `5` undeclared leaks (0 on faces), `face_trace` `17.19 s` core (`wall 19.6 s / cpu 19.0 s`, `others 42%`), total colour->verify **`204.3 s` (3.40 min)** excl. `wait_orca`.
  - 8-yaw close-ups of both `gem2_b0` and `gem2_d800` visually inspected next to grey sculpt.
- **Verdict:** **KEPT — PROPOSED FOR MERGE (`411/411` selftests pass across all 8 suites).**
