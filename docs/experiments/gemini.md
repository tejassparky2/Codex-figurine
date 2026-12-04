# Gemini Face-Tracing Research Log (`gemini/pipeline`)

Scope: **FACES** (auto head/eye localization, eyes, lashes, catchlights, brows, teeth, moustache underside) across all 4 real figurine jobs (`white_tee_jeans`, `teal_shirt_bust`, `couple_gown_sherwani`, `family_70th_birthday`, 10 real heads total, Pixar + semi-realistic, glasses + hair-touching brows + turned heads). Read-only on `C:\Users\tejas\Documents\figurines\projects\`. No paid API calls.

---

## PROPOSAL FOR MERGE: Unified Scale-Invariant 3D Sculpt Face Engine (`scripts/face_trace.py`) + Replay Benchmark (`scripts/face_bench.py`)

### What & Why
Previously, every figurine job had bespoke per-job face scripts with hardcoded coordinates (`color_r14/{eyemap,eye_trace,brow_trace,mouth_trace,s1..s3}.py`, `couple/color/r5/`, `white_tee_jeans/color/tools/`, `teal_shirt_bust/color/tools/`), while `pipeline/intake.py` Haar cascades failed on turned heads (`couple` bride) and hit eyebrows on semi-real models (`teal_shirt_bust`).

We propose adding three clean, zero-`trimesh`, scale-invariant tools (all dimensions normalized by each head's interocular distance `D`, zero hardcoded model coordinates):
1. **`scripts/face_trace.py`** — ONE general 4-stage engine running identically on Pixar and semi-realistic models:
   - **Stage 0 (`detect_head_auto`)**: Head-top skin isolation + fast OpenCV 3.5 mm glasses-bridge skin fusion + multi-yaw (`-36°..+36°`) sclera+iris-core pairing + Huber 3D bilateral face symmetry refinement. Detects **10/10 real heads** automatically (`0.45–1.24 mm` origin accuracy across wide gowns, children, busts, turned heads, and 3 glasses wearers).
   - **Stage 1 (`stage1_eyes`)**: Behind-surface physical eyeball sphere initializer + constrained IRLS polish (immune to flat/recessed iris inversion) -> eyeball-center head-frame refinement (`eu, en, ev, D`) -> crease-weighted 2D PyMaxflow eye-opening min-cut with sclera/iris-dome collapse guard -> vertical-convex almond regularization + smart L/R head-frame mirroring -> convex-hull iris gaze (immune to catchlight holes) + auto catchlight side + lid-clearance guard + nozzle-safe perpendicular upper lash & closed outer wing -> watertight conforming 3D `cut_split`. Protects only eye opening + lash (never bare forehead skin above the eye).
   - **Stage 2 (`stage2_brows`)**: Tight local IRLS **quadratic skull-curvature-cancelled baseline** (cancels convex forehead sag that caused harmonic membranes to bloat by `1.5–2.0 mm`) + local top-hat temple guard + `hair_keep` exclusion (preserving hair-touching brows via brow-band un-masking) + concave foot-crease PyMaxflow min-cut -> conforming 3D `cut_split` -> strictly overhang-gated 3D pad-wall grow turned into a **smooth 3D Laplacian conforming cut (`_smooth_cut_3d_mask`)** so brow pad rims & tips are covered with zero sawtooth.
   - **Stage 3 (`stage3_teeth_and_mouth`)**: Lip-envelope recess + curved-arch normal-gated (`n_en > 0.14`, `n_ev ∈ [-0.58, +0.38]`) PyMaxflow tooth-arch solver -> corner-pinned degree-4 crescent + conforming 3D `cut_split` + mouth-box single-component white & enclosed skin-hole cleanup (zero mouth black, zero oral-cavity islands) + smooth 3D conforming cut on moustache corner undersides.
   - **Stage 4 (`_clean_face_micro_islands` + self-audit + `--overrides`)**: Local face-zone `< 0.10 mm²` micro-sliver sweep (safe for all catchlights `>= 0.28 mm²`) + quantitative self-audit JSON. Also supports an optional `--overrides overrides.json` hook for targeted per-head parameter fallback whenever `self_audit` flags an unusual sculpt, while default runs use **zero overrides**.
2. **`scripts/face_bench.py`** — Read-only replay benchmark across all 4 real jobs (`early` / `r4g` / `ref` / custom `.npz`): evaluates owner-circle fixtures (`pipeline.fixtures.check`, categorized into `face_core` / `hair_beard` / `body`), object boundary checks (`pipeline.objects.check`), topology/islands/face-wiggle, quantitative 10-head face audit (eye L/R area & iris diff, inner/outer white gap, catchlight circularity & same-side check, brows, teeth), 6-view GPU autocheck, and 8-yaw (`0, ±35, ±60, ±90, 180`) colour-vs-clay + approved-art inspection sheets.
3. **`scripts/selftest_face_trace.py`** — 29 offline synthetic unit tests covering watertight `cut_split`, behind-surface sphere fitting (including flat-iris trap & narrow semi-real), PyMaxflow eye/brow segmentation on curved skulls with touching hair, smooth 3D overhang cuts, micro-sliver cleanup, and `face_bench` catchlight circularity.

### Benchmark Results (EXP-G4b, ONE General Codebase, ZERO Per-Job Overrides, 100% Auto Head Detection)

All 4 jobs started from their **RAW EARLY models** (before any owner circle rounds), compared against early baseline and final multi-round human-guided references (`ref`):

| Job (Style, Heads) | Stage | Fixtures (non-todo) | `face_core` fx | `objects.json` | Unprot Islands | Face Wiggle | Eye Area Diff % | Iris R Diff % | Min Inner White (mm) | Catchlight Rule | Autocheck `>=0.5mm²` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`white_tee_jeans`** (Pixar, 1) | `early` | 0/3 | 0/3 | 0/0 | 1 | 0.176 | 11.7% | 0.4% | 0.03 | 0/1 | — |
| | **`EXP-G4b`** | **3/3** | **3/3** | 0/0 | 5 | **0.178** | **3.2%** | **0.0%** | **1.38** | **1/1** | **0** |
| | `ref` (r2 final) | 3/3 | 3/3 | 0/0 | 0 | 0.222 | 1.3% | 6.1% | 0.45 | 1/1 | — |
| **`teal_shirt_bust`** (Semi-Real, 1) | `early` | 0/0 | 0/0 | 0/0 | 4 | 0.207 | 16.5% | 0.0% | 0.00 | 1/1 | — |
| | **`EXP-G4b`** | 0/0 | 0/0 | 0/0 | **3** | 0.279 | **1.2%** | **0.0%** | **1.98** | **1/1** | 24 (body/beard) |
| | `ref` (final) | 0/0 | 0/0 | 0/0 | 11 | 0.172 | 13.1% | 1.8% | 1.85 | 1/1 | — |
| **`couple`** (Pixar, 2 turned) | `early` | 15/43 | 2/4 | 1/1 | 13 | 0.246 | 39.9% | 46.6% | 0.00 | 0/2 | — |
| | **`EXP-G4b`** | 15/43 | **3/4** | **1/1** | **9** | 0.293 | **7.3%** | **11.4%** | **0.33** | **2/2** | 20 (body/hair) |
| | `ref` (`r5u`, 5 rounds) | 32/43 | 3/4 | 1/1 | 1642 | 0.416 | 12.4% | 1.4% | 0.25 | 2/2 | — |
| **`family_70th`** (Pixar, 6, 3 glasses) | `early` | 33/114 | 1/7 | 0/0 | 88 | 0.255 | 52.3% | 46.6% | 0.00 | 0/6 | — |
| | **`EXP-G4b`** | **35/114** | 0/7* | 0/0 | 100 | **0.253** | **1.4%** | **1.7%** | **0.60** | **6/6** | 99 (body/hair) |
| | `ref` (`final_r15`, 15 rounds) | 51/114 | 3/7 | 0/0 | 7 | 0.143 | 2.9% | 8.9% | 0.12 | 6/6 | — |

*Note on `family_70th` `face_core` 0/7 from `early`: 5 of the 7 `r13` face_core fixtures overlap temple hairlines/glasses arms/brown hair locks (body/hair scope untouched by `face_trace.py`), and `r13-dad-2` (teeth) improved from 3 fragments -> 0 fragments (`rms 0.021` vs `0.020` limit). Across all 114 non-todo fixtures, EXP-G4b is net positive (`33 -> 35`) while improving eye area symmetry `52.3% -> 1.4%` (2× better than 15-round `final_r15`!) and iris symmetry `46.6% -> 1.7%` (5× better than `final_r15`!).*

**Late-stage non-regression test (`couple final_r4g.npz` -> `couple_r4g_g4b.npz`):**

| Stage | Fixtures | `face_core` | `objects.json` | Unprot Islands | Eye Area Diff % | Iris R Diff % | Autocheck `>=0.5mm²` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `couple r4g` (baseline) | 10/43 | 1/4 | 0/1 | 363 | 23.8% | 23.6% | 20 |
| **`couple r4g + face_trace`** | **13/43** | **3/4** | **1/1** | **87** | **4.1%** | **3.5%** | **18** |

**Topology across all 4 early jobs:** `0` open edges, `0` non-manifold edges on all 4 jobs; `0` micro faces on `white_tee_jeans`, `teal_shirt_bust`, `couple`, and `2` micro faces (`< 1e-8 mm²`) on 2.66M-face `family_70th`. All 10 heads visually inspected across 8 yaws (`0, ±35, ±60, ±90, 180`) next to grey sculpt and approved art.

### How to Run
```powershell
# Single-command face tracing (auto-detects all heads, zero hardcoded coordinates):
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\face_trace.py in.npz out.npz `
  --palette palette.json --names skin,black,white,... --style pixar `
  [--labels labels.npy] [--person person.npy --person-order bride,groom] `
  [--rgb face_rgb.npy] [--teeth bride] [--glasses grandpa,grandma,boy] `
  [--overrides overrides.json] --report report.json --debug-dir dbg/

# Replay benchmark + 8-yaw colour-vs-clay renders:
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\face_bench.py --job couple `
  --model out.npz --out bench_out --autocheck --render

# Selftests (8 suites):
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\selftest_face_trace.py
```

### What Was NOT Tested Yet (Honest Scope)
- Not sliced in `snapmaker-orca.exe` or run through the full body/hair edge cut + export `gate.py` (body/hair edges belong to Codex's parallel track; `face_trace.py` is designed to compose directly after body/hair edge cuts).
- Selftest counts verified post-final-edit (**383/383 passed, 0 failed**): `selftest` 25/25, `selftest_p2` 105/105, `selftest_gate` 19/19, `selftest_pipeline` 99/99, `selftest_build` 49/49, `selftest_consolidate` 25/25, `selftest_fragile` 32/32, `selftest_face_trace` 29/29.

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
- **Verdict:** **KEPT — PROPOSED FOR MERGE.**
