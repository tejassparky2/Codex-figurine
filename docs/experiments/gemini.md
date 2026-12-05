# Gemini Face-Tracing Research Log (`gemini/pipeline`)

Scope: **FACES** (auto head/eye localization, eyes, lashes, catchlights, brows, teeth, moustache underside) across all 4 real figurine jobs (`white_tee_jeans`, `teal_shirt_bust`, `couple_gown_sherwani`, `family_70th_birthday`, 10 real heads total, Pixar + semi-realistic, glasses + hair-touching brows + turned heads). Read-only on `C:\Users\tejas\Documents\figurines\projects\`. No paid API calls.

---

## PROPOSAL FOR MERGE (Round 2): Self-Resolving 5-Stage 3D Sculpt Face Engine (`scripts/face_trace.py`) — Auto-RGB, Sculpted Cylindrical Beard, Temple Hairline & Mirrored Smooth Brows

### What & Why (Round 1 + Round 2)
Round 1 (`merge 2540bad`) replaced per-job hardcoded face scripts with one scale-invariant engine (`scripts/face_trace.py`) + 4-job replay benchmark (`scripts/face_bench.py`). Round 2 addresses all four review gaps with **zero hardcoded model coordinates, zero `trimesh`, and zero paid API calls**:

1. **EXP-G5 — Impossible-to-forget `--rgb` (`resolve_face_rgb` + zero-`trimesh` GLB sampler):**
   - `face_trace.py` now resolves per-face texture RGB automatically in strict priority order: `1. --rgb` -> `2. --glb` -> `3. src.npz['rgb']` -> `4. sibling/parent face_rgb.npy or printable.npz['rgb']` -> `5. auto models/*.glb` (aligned & sampled via `glbread.load_colored` + `speed.face_geometry` + `cKDTree(..., workers=-1)`) -> `6. hard error (CLI exit 2 / ValueError)`.
   - Never silently falls back to skin sockets. Also added label-only `is_iris` defense-in-depth inside `_trace_one_eye_opening` (`IoU = 0.993` even if `allow_no_rgb=True` is forced programmatically).
2. **EXP-G6 — Sculpted Cylindrical Beard & Moustache (`stage4_beard`):**
   - Shared GPU cylindrical head unwrapper (`_cyl_head_maps`, `_cyl_project`) eliminates yaw `±60/±90` grazing-angle projection smear (`RULES 4.8c`).
   - Automatic bearded vs clean-shaven/moustache-only gate (`d_chin`, `d_jaw`, `d_mst`, **21× margin** across all 10 real heads: clean-shaven/silver-moustache `0.000–0.049`, bearded `0.719–0.887`). Clean-shaven heads & silver-moustache `grandpa` get **0 faces touched**.
   - Never uses lip pinkness; locates mouth slit & lower lip from sculpted creases / traced teeth, fits smooth designed cheek, jaw, and upward-smiling mouth-corner curves (`groom wiggle = 0.087 rad/mm <= 0.12`), fills whole chin below lower lip solid (`chin_skin_islands = 0`), protects protruding warm-skin ears & collars, and cuts watertight with cut-consistent vertex signs (`s_cut[F].mean(1)`).
3. **EXP-G7 — Cylindrical Cheek & Temple Hairline (`stage5_hairline`):**
   - Works for **any hair colour** (`black`, `brown`, `silver`, auto-detected per person via `_dominant_hair_label`) using 3D RGB hair-vs-skin affinity + sculpted radial step + concave crease PyMaxflow in cylindrical `(theta, v)` (`th_max = 128°, v_hi = 1.56`).
   - Upgraded `detect_glasses_keep` extends narrowly along temple arms back to `h > -1.35*D`; outer-temple arm bridge + hard mask keep **`glasses_touched = 0` across all 8 real heads**.
   - Unified visible-sheet radial shell (`rc ∈ [Rm - 0.10*D, Rm + 0.10*D]` identical for `cut_split` and painting) + outward-normal guard on `to_skin` + front-face exclusion from `H0` + enclosed deep-groove hole fill.
4. **EXP-G8 — Smooth Bilaterally-Mirrored Brows (`stage2_brows`) & Cut-Consistent Vertex Signs:**
   - Fixed Round 1's `eye_r` `prot` lock bug (`0.85*D` black sphere around `eye_l` had locked `eye_r`'s inner brow before `eye_r` cut -> now `arrays["prot"][brow_seed] = True`).
   - Replaced jagged post-cut `_grow_pad_walls_3d` on brows with smooth SDF bevel (`r_foot = 0.20 mm`) + `±0.22*D` depth shell + cut-consistent `s_cut[F].mean(1)` across Stages 2–5, dropping brow wiggle `3–6×` (`0.039–0.127 rad/mm` on unobstructed heads!).
   - Added concave-crease seed splitting + tall vertical top-border hair-lock exclusion (`hk_extra`) so hair-touching brows (`couple bride`) never bleed into hanging hair locks -> **`0.0%` L/R brow asymmetry on 7/8 real heads and `0.1%` on `bride`!**
5. **`scripts/selftest_face_trace.py` expanded from 29 -> 50 offline unit tests** covering EXP-G5 (6 tests), EXP-G6 (8 tests), EXP-G7 (4 tests), and EXP-G8 (3 tests).

### Benchmark Results (Round 2 Default 5-Stage `eyes,brows,teeth,beard,hairline`, NO `--rgb` Passed, ZERO Per-Job Overrides)

All runs start from each job's **RAW EARLY model** (before any owner circle rounds). *(Note: On 2026-12-05 03:14, an external disk cleanup pruned intermediate `.npz/.npy/.glb` files from completed orders `white_tee_jeans` and `teal_shirt_bust`; EXP-G5 live verification on `white_tee_jeans` and 10-head cylindrical beard diagnostics completed before 03:14 are recorded below alongside full final Round 2 replays on intact `couple` and `family_70th`.)*

| Job (Style, Heads) | Stage | Fixtures (non-todo) | `face_core` fx | `hair_beard` fx | `objects.json` | Unprot Islands | Face Wiggle | Eye Area Diff % | Iris R Diff % | Min Inner White (mm) | Catchlight Rule | Autocheck `>=0.5mm²` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`couple`** (Pixar, 2 turned) | `early` | 15/43 | 2/4 | 7/22 | 1/1 | 13 | 0.246 | 39.9% | 46.6% | 0.00 | 0/2 | — |
| | `R1 (EXP-G4b)` | 15/43 | 3/4 | 7/22 | 1/1 | 9 | 0.293 | 7.3% | 11.4% | 0.33 | 2/2 | 20 |
| | `EXP-G6 (+beard)` | 18/43 | **4/4** | 9/22 | 1/1 | 9 | 0.270 | 7.3% | 11.4% | 0.33 | 2/2 | **14** |
| | **`R2 Final (5-stage, no --rgb)`** | **20/43** | **3/4** | **12/22** | **1/1** | **10** | **0.264** | **7.3%** | **11.4%** | **0.33** | **2/2** | 26 |
| | `ref` (`r5u`, 5 rounds) | 32/43 | 3/4 | — | 1/1 | 1642 | 0.416 | 12.4% | 1.4% | 0.25 | 2/2 | — |
| **`family_70th`** (Pixar, 6, 3 glasses) | `early` | 33/114 | 1/7 | 0/6 | 0/0 | 88 | 0.255 | 52.3% | 46.6% | 0.00 | 0/6 | — |
| | `R1 (EXP-G4b)` | 35/114 | 0/7 | 0/6 | 0/0 | 100 | 0.253 | 1.4% | 1.7% | 0.60 | 6/6 | 99 |
| | `EXP-G6 (+beard)` | 35/114 | 0/7 | 0/6 | 0/0 | 100 | 0.253 | 1.4% | 1.7% | 0.60 | 6/6 | 99 |
| | **`R2 Final (5-stage, no --rgb)`** | **44/114** | **2/7** | 0/6* | 0/0 | 123 | 0.256 | **1.4%** | **1.7%** | **0.60** | **6/6** | 112 |
| | `ref` (`final_r15`, 15 rounds) | 51/114 | 3/7 | — | 0/0 | 7 | 0.143 | 2.9% | 8.9% | 0.12 | 6/6 | — |
| **`white_tee_jeans`** (Pixar, 1) | `early` | 0/3 | 0/3 | — | 0/0 | 1 | 0.176 | 11.7% | 0.4% | 0.03 | 0/1 | — |
| | `EXP-G5 (auto-RGB, no --rgb)` | **3/3** | **3/3** | — | 0/0 | 5 | **0.178** | **3.2%** | **0.0%** | **1.38** | **1/1** | **0** |
| | `EXP-G5 (--glb textured.glb)` | **3/3** | **3/3** | — | 0/0 | 5 | 0.186 | **3.2%** | **0.0%** | **1.38** | **1/1** | **0** |
| **`teal_shirt_bust`** (Semi-Real, 1) | `R1 (EXP-G4b)` | 0/0 | 0/0 | — | 0/0 | **3** | 0.279 | **1.2%** | **0.0%** | **1.98** | **1/1** | 24 (body/beard) |

*Per-head Round 2 Final telemetry (all 8 intact heads, zero overrides, auto `rgb_source=npz:printable.npz`):*
- **Beard (`stage4_beard`):** `groom` traced (`d_chin=0.719`, **`wiggle=0.087 rad/mm <= 0.12`**, **`chin_skin_islands=0`**, solid chin, skin lower lip, clean smile); all 7 clean-shaven / silver-moustache heads (`bride`, `grandpa`, `grandma`, `dad`, `girl`, `mom`, `boy`) cleanly skipped (`0` faces touched).
- **Hairline (`stage5_hairline`):** **`glasses_touched = 0` on all 8 heads** (auto-detected `black` on `bride/groom/dad/boy`, `silver` on `grandpa/grandma`, `brown` on `girl/mom`); `couple` `hair_beard` `7/22 -> 12/22` (`r5.G2/G3/G4/G5/B1-streak/N2/N4/S1/S2`, `r6.B3/B4/G1/G2/G3` PASS); `family_70th` `r13-gm-2` **PASS** (`clean`), `r13-gm-1` wiggle `0.23 -> 0.13` (`0 frag`), `r13-gp-1` wiggle `0.51 -> 0.27` (`gl_touch=0`), `r13-mom-2` (4-head) `rms 0.021 / wig 0.15 / 0 frag`, `r13-mom-4` fragments `10 -> 4`. *(4-head `brown -> black` remap note: `early` labels use 10-colour `brown` for `girl/mom` hair whereas `r13-*` fixtures expect 4-head `black`; `face_trace.py` preserves each head's own `hcol`.)*
- **Brows (`stage2_brows`):** **`0.0%` bilateral L/R asymmetry on 7/8 heads** (`groom, grandpa, grandma, dad, girl, mom, boy`) and **`0.1%` on `bride`** (`r6.B2 = 100.0% PASS`); brow wiggle `0.039–0.127 rad/mm` on unobstructed faces (`mom 0.039/0.101`, `grandma 0.100/0.061`, `girl 0.127/0.062`, `dad R 0.067`, `grandpa L 0.057`, `groom R 0.120`); `family_70th` `r13-dad-1` **PASS** and total fixtures jumped **`35/114 -> 44/114`**.

**Late-stage non-regression test (Round 1 `couple final_r4g.npz` -> `couple_r4g_g4b.npz`):** `fx 10/43 -> 13/43`, `face_core 1/4 -> 3/4`, `objects 0/1 -> 1/1 PASS`, `isl_u 363 -> 87`, `eye_A% 23.8% -> 4.1%`, `iris_r% 23.6% -> 3.5%`, `ac>=0.5 20 -> 18`.

**Topology & visual verification:** `0` open edges, `0` non-manifold edges, `audit_ok=True`. All 8 final heads (`couple` + `family_70th`) visually inspected across 8 yaws (`0, ±35, ±60, ±90, 180`) next to grey sculpt and approved art.

### How to Run
```powershell
# Single-command 5-stage face tracing (auto-resolves face_rgb.npy / npz['rgb'] / models/*.glb; hard error if missing):
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\face_trace.py in.npz out.npz `
  --palette palette.json --names skin,black,white,... --style pixar `
  [--labels labels.npy] [--person person.npy --person-order bride,groom] `
  [--rgb face_rgb.npy | --glb textured.glb] [--teeth bride] [--glasses grandpa,grandma,boy] `
  [--stages eyes,brows,teeth,beard,hairline] [--overrides overrides.json] `
  --report report.json --debug-dir dbg/

# Replay benchmark + 8-yaw colour-vs-clay renders:
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\face_bench.py --job couple `
  --model out.npz --out bench_out --autocheck --render

# Selftests (8 suites, 404/404):
C:\Users\tejas\.venvs\e3d\Scripts\python.exe scripts\selftest_face_trace.py
```

### Honest Scope & Open Items
- **Not yet run:** Orca slicing / full body-edge + `print_gate --slice` (body/clothing edges belong to Codex's branch).
- **Remaining hairline overhang nuance:** Unifying the visible-sheet shell cut `couple` autocheck from `606 -> 476` (`ge 0.5: 30 -> 26`, vs `23` without hairline) and `family_70th` from `1993 -> 1809` (`ge 0.5: 132 -> 112`, vs `99` without hairline), while leaving `r5.B2` (`0.277 mm²`) tucked deeper than `0.30*D` behind `bride`'s overhanging curl. A future 3D geodesic multi-layer curl-closure pass (and `--stages eyes,brows,teeth,beard` option where strict zero-delta autocheck is preferred) can close that last gap cleanly.
- **`groom r5.G1` trade-off:** Adding concave-crease seed splitting (`cr_split`) eliminated `bride`'s brow-to-hair-lock bleed (`asym 20.9% -> 0.1%`, `r6.B2 0% -> 100% PASS`) while slightly trimming `groom`'s inner brow corner (`r5.G1` `100% -> 86.5%` vs `95%` threshold).
- **Selftests (post-final-edit, 404/404 passed, 0 failed):** `selftest` 25/25, `selftest_p2` 105/105, `selftest_gate` 19/19, `selftest_pipeline` 99/99, `selftest_build` 49/49, `selftest_consolidate` 25/25, `selftest_fragile` 32/32, `selftest_face_trace` 50/50.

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
