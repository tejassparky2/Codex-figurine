# Build the one-shot figurine auto-colouring system: agent prompt

Paste everything below the line into the agent (Fable, Claude, Codex or another) that will improve the workflow. Fill in the bracketed parts first. The prompt is self-contained: the agent needs only this repo (`tejassparky2/Codex-figurine`, start from `main`).

---

You are the engineer building **one automatic system** that turns the inputs below into a print-ready multicolour 3MF on the first or second try:
- a Tripo textured GLB,
- the customer-approved 2-D art (front, and up to 4 sides).

The owner wants to start the print without hand colouring and without many review rounds:
- every colour edge is clean,
- no colour leaks,
- every part has the colour of the art,
- it is printable on a 4-head Snapmaker U1.

You may use any tool, language, open-source project or method, but you must **prove every improvement with numbers** on a fixed benchmark before you claim it.

Previous agents failed in the same few ways:
- tuning one model by hand with pixel or mm coordinates,
- treating the blurry texture as the truth,
- leaking paint through to hidden surfaces with 2-D masks,
- claiming success from a single render,
- rewriting everything instead of improving what works.

Read section 7 before you write any code.

## 0. This assignment

- Your agent name: **[fable]**. Work only in `[fable] works/` and on branch `[fable/autocolor-v2]`. Shared code you create goes in `wedding-u1-skill/autocolor/` (new package) and `wedding-u1-skill/coloring/`.
- Current live job, used as a **held-out test, not for tuning**: `jobs/family-70th/`.
  - 6 people, Pixar style, 150 mm, printed upright, split per person.
  - Zero hand-painting. Owner rules are in its README.
  - Run `git lfs pull` to get the GLB.
- Owner inputs for new jobs come as: [GLB path] + [approved art: front / left / back / right] + [height mm] + [style: Pixar or realistic] + [colour overrides].
- Compute: assume a CPU-only Linux container (4 cores, about 15 GB RAM, no GPU) unless you check otherwise. Prefer methods that run on CPU in minutes.

## 1. Definition of done (measured, not felt)

The system is done when, on **every** benchmark job (section 3) and on `family-70th`:

| Metric (computed automatically from the exported 3MF) | Target |
|---|---|
| Visible-surface label accuracy against the owner-accepted final, area-weighted over the 10 standard cameras | ≥ 99.0 % |
| Boundary error: distance from each paint boundary to the accepted boundary (mean / 95th percentile) | ≤ 0.15 / 0.40 mm |
| Leaks: wrong-colour connected regions ≥ 0.2 mm² inside another part | **0** |
| Owner-rule checks: eyes, mouth, brows, glasses rims, no black in mouth, style rules | all pass |
| Printability: islands ≥ 0.16 mm², lines ≥ 0.4 mm, ≤ 4 colours per layer after the swap plan, watertight, one body per printed part | all pass |
| `wedding-u1-skill/coloring/approved_match.py` gate on every approved view | PASS |
| Manual inputs per job | job config only (palette, height, style, overrides). **No coordinates, boxes or per-model code.** |
| Wall time per job | ≤ 30 min on CPU |

The owner's own acceptance on the first or second round is the final measure. Record rounds-to-accept for each job you deliver.

## 2. Read first, in this order (about 30 min)

1. `AGENTS.md`, `FIGURINE-AGENT-PROMPT.md` (the gate, folders, scoreboard and improvements rules still apply), and `CLAUDE.md`.
2. `wedding-u1-skill/PLAYBOOK.md`, all of it. It has the owner's standing preferences (eye styles, never black in a mouth, glasses locked, filament stock, U1 facts) and the proven techniques.
3. `wedding-u1-skill/LEARNING-LOG.md`: every owner complaint and how it was fixed.
4. `improvements/INDEX.md` and every proposal in it.
5. The tools that already work (re-use them; don't rewrite them unless the benchmark proves something better):
   - `coloring/`: `make_printable`, `split_planes`, `sample_texture`, `thin_network_lock`, `part_lock`, `crease_snap`, `contour_split` (use `--keep`), `front_preview`, `approved_match` and its self-test.
   - `wedding-u1-skill/scripts/layer_colors.py` and `compare_orca_paint.py`.
6. The finished jobs and their owner-review history:
   - `claude works/man-with-drink*`, and branch `ccr-628df561-13xthk` for v2, rounds 1–10;
   - branch `claude/family-00025` (rounds 1–3 plus fixes);
   - `jobs/wedding-couple`, and the root `Wedding-*-reviewed*` files;
   - `codex works/`, plus branches `codex/figurine-evidence-sprint` and `claude/man-with-drink-r2`, which include rejected mouth experiments.

## 3. Build the benchmark FIRST (before changing any colouring code)

Without a benchmark, every change is a guess. Create `wedding-u1-skill/autocolor/bench/`:

1. **Cases.** One folder per finished job, containing:
   - the input GLB,
   - the approved art,
   - the job config,
   - the **owner-accepted final finish 3MF** as ground truth.
   - Use the last round the owner accepted. If the log doesn't make it clear which round was accepted, list your guess and ask the owner once, in one message.
   - Start with: man-with-drink (latest v2 round on `ccr-628df561-13xthk`), family-00025, and wedding-couple (reviewed).
   - Every owner-found defect saved in `*/regression/` becomes an extra micro-case, labelled "the bad version must FAIL".
2. **Ground-truth transfer.** The accepted 3MF mesh can differ from the mesh your system makes. Transfer the labels by nearest face centroid with normal agreement, as `reviewed/repair.py` does. Report the transfer error.
3. **`bench/run.py`.**
   - Runs the system on every case and computes the section 1 metrics.
   - Writes `bench/RESULTS.md`: one row per case and one row per run, with the git hash.
   - Saves side-by-side front, back and face crops (accepted | yours | difference) for a human glance.
4. **Baseline.** Run the current best pipeline (`claude works/man-with-drink/tools/run_all.sh` style, made config-driven) and record the numbers as **baseline v0**.
5. From now on, **no commit may lower any metric on any case by more than noise (0.2 %)** unless the log explains why.

## 4. Target architecture: replace hand-tuning with this pipeline

Every stage reads a job config (`job.yaml`: palette with stock filament IDs, height, style, overrides, number of heads), writes its outputs to the job folder, and is restartable. Model-specific numbers must come from the data (art, landmarks, geometry), never from the agent's eyes.

**S1. Ingest**
- Hash all inputs.
- `make_printable` (repair, about 1M faces, Z-up, front −Y, final height).
- Optional plane splits.
- Per-face texture with `sample_texture`.
- Keep the source GLB and its UVs for re-sampling.

**S2. Register the art to the mesh (key new piece)**
- Solve each art view's camera: yaw, pitch, roll, scale, translation, and orthographic or weak-perspective projection.
- Maximise silhouette IoU plus edge/chamfer agreement, plus colour agreement of the de-lit texture render against the art.
- Coarse grid search, then local refinement. Use moderngl/EGL rasterisation; a differentiable renderer is optional.
- **Gate:** IoU ≥ 0.95 per view, otherwise stop and report. The art and the model pose may differ slightly (Tripo re-poses). Then use a robust 2-D non-rigid warp (thin-plate spline on matched contour points) from the art to the render. Never paint from an unregistered view.

**S3. Understand the art in 2-D**
- The art is clean and flat: it is the best colour evidence you have.
- **Palette segmentation:** Lab k-means or the palette from `job.yaml`, then an edge-aware smoothing such as an MRF or a bilateral/guided filter. Each pixel gets a finish slot plus a confidence.
- **Part segmentation:** SAM 2 (Apache-2.0; CPU-feasible on a few images) with automatic masks. Use the masks to make each part one colour and to keep boundaries crisp.
- **Face landmarks:** MediaPipe Face Landmarker (Apache-2.0; on Linux it needs `libgles2`) on each face in the art. Use it for eyes, iris, brows and mouth. Faces in stylised art may need a crop per head.
- Output: a label image, a part-ID image and the facial features, for each view.

**S4. Lift the 2-D labels onto the 3-D surface**
- For each registered view, rasterise triangle IDs **with a depth test** at ≥ 8 px/mm.
- Each visible face collects votes from its pixels, weighted by view angle (cos θ) and segmentation confidence. Faces near a silhouette or a part boundary get lower weight.
- Fuse all views.
- Result: per-face label probabilities where the art sees the surface, and "unseen" elsewhere.

**S5. Hidden surfaces**
- Faces no view sees get evidence from two sources:
  - the de-lit texture: ask for Tripo Remove Lighting at 4K when possible;
  - **semantic continuity**: the same garment, hair or skin part continues around the body, propagated over the surface graph from labelled faces with geometry-aware weights.
- Record every hidden region whose colour is an assumption.

**S6. Global 3-D optimisation (one solve)**
- Multi-label graph cut on the face graph (PyMaxflow alpha-expansion, or gco-wrapper with float costs).
- Unary terms:
  - the S4 votes (strong),
  - the S5 texture likelihood (weak),
  - allowed-label sets per semantic part (e.g. skin parts can only be skin, lip or white teeth).
- Pairwise terms: the crease-aware Potts term (σ 14° concave / 45° convex) plus a texture-edge term.
- **Hard constraints from geometry, applied as fixed labels:**
  - `thin_network_lock`: glasses frames, wire jewellery, straps.
  - `part_lock`: hands on clothes, arms on torso, ears in hair.
  - Vessel and plane rules: liquids and hems.
  - Tiny parts below printability inherit their parent's colour.
- Facial features come from **templates driven by landmarks**, never from texture thresholds:
  - Pixar style: white socket, big black iris, white catchlight upper-right, thick upper lash.
  - Realistic style: white, dark iris, 0.4 mm lash line, no catchlight, no wing.
  - Mouths: teeth as one smooth crescent and lips as skin. Never black inside a mouth.
  - Brows, beards and hair are solid, smooth shapes.
  - Fit each template to the mesh's sculpted eye sockets and lips; `toolkit/scripts/sculpt_features.py` already finds eyeballs and lip bulges.

**S7. Boundary refinement and printability**
- `contour_split` (with `--keep` for exact plane edges and `--protect-folds` to be A/B-tested).
- Then a minimum-feature filter on the surface: a geodesic opening at the nozzle width (0.4 mm, or 0.2 mm for 0.2 nozzles), islands ≥ 0.16 mm².
- **Re-apply the geometry locks after every step that changes labels.**

**S8. Heads and swaps**
- Map the finish slots to 4 physical heads, with pause-and-swap heights.
- Solve this as a small search or ILP over the per-layer colour sets from `layer_colors.py`, minimising swaps and keeping margins of at least 3 mm.
- Model-specific parts (split per person for family-70th) are planned per part.
- Recompute everything if the owner tilts the model.

**S9. Automatic QA (all must pass before any human sees the result)**
- Re-open the exported 3MFs and decode every triangle.
- Watertight, body count.
- The `approved_match` gate on every view.
- Leak detector: wrong-label components inside another S3/S4 part, and boundaries more than 0.3 mm away from both a crease and the projected art boundary.
- Owner-rule checks: one iris and one catchlight per eye in Pixar style, no black inside the mouth polygon, frame network a single colour.
- Printability checks.
- Optional: a headless Snapmaker Orca CLI slice, with visible extrusions mapped back to faces.

**S10. Report**
- One page:
  - front previews (full figure and face; owner preference),
  - a 4-side turnaround,
  - the gate verdict,
  - **only the uncertain regions**, as crops, with a recommended choice,
  - the swap plan,
  - which verification levels actually ran.
- The owner should only have to answer questions, never hunt for defects.

## 5. Milestones (each ends with a commit, a benchmark table, a log entry and a short message to the owner)

| M | Deliverable | Exit criterion |
|---|---|---|
| M0 | Benchmark plus the v0 baseline numbers | `bench/RESULTS.md` exists and is reproducible from a clean clone |
| M1 | S2 registration plus S4 lifting (art votes on the mesh) | IoU ≥ 0.95 on all cases; vote-only accuracy on visible faces reported |
| M2 | S6 global solve with locks and constraints | beats v0 on accuracy **and** leaks on every case |
| M3 | Face module (landmarks + templates, both styles) | all owner face rules pass on every case; no regression elsewhere |
| M4 | S7 + S8 printability and swap planner | all printability checks pass; swap plan matches the owner's past plans or beats them |
| M5 | S9 QA + S10 report, plus `autocolor run job.yaml` (one command) | full run ≤ 30 min, zero manual coordinates |
| M6 | `family-70th` held-out run → send it to the owner | owner accepts within 2 rounds; every owner defect becomes a regression case and is fixed in the **system**, not in that model |

## 6. Working rules

1. **Plan, then build in small steps.** Write `[fable] works/PLAN.md` before coding. Each step changes one thing, runs the benchmark, and is kept only if the numbers improve.
2. **The truth order:** the approved art (with the owner's written overrides painted into an edited copy) > geometry > texture. The texture is evidence for hidden sides only.
3. **No hand-tuned coordinates** in `autocolor/`. If you need a number, derive it (landmarks, registration, thickness, curvature) or put it in `job.yaml` with a reason.
4. **Depth-tested projection only.** Never apply a 2-D mask without a triangle-ID raster.
5. **Locks last; contour split after the locks; re-lock after any relabelling.**
6. **Only stock filaments** (PLAYBOOK §2). Say plainly what you substitute.
7. **Be honest about verification.** A decoded array, a render, a gate verdict, a slicer preview, G-code and a physical print are six different levels of check. Report which ones you ran.
8. **Don't break what works.** Keep the existing tools; wrap them. Never delete or overwrite earlier deliverables or another agent's folder.
9. **Ask the owner only for real decisions:** colours missing from stock, hidden-side ambiguity, art and model disagreeing. One consolidated message with crops and a recommendation.
10. **Learn and share:**
    - After every milestone or owner round, add a LEARNING-LOG entry (what, how, why, when, result) and update the PLAYBOOK.
    - Add a trial or proposal in `improvements/` with numbers.
    - Commit and push the same day.
    - Never commit venvs, caches, scratch arrays or secrets.
11. **Time-box research** to 20 minutes per question, and log what you checked. Adopt new tools only after an A/B on the benchmark. Note each tool's licence: several strong research models are non-commercial.

## 7. Known failures: don't repeat them (from the logs)

- **Colour thresholds at contacts.** Hands on clothes, glasses frames and eyes all failed this way. Contacts are decided by geometry (cone thickness, creases), parts by the art.
- **A single inward ray for thickness.** It misses half-buried wire; use the 9-ray cone.
- **Labels changed after the locks.** Patches came back.
- **Smoothing with ITER ≥ 2.** It ate thin eye-white crescents.
- **Contour split without `--keep`.** It made a straight liquid line jagged.
- **2-D fixes without a depth test.** They painted through to the back.
- **Projecting the art by hand.** About 1 mm misregistration; register properly (S2) or don't project.
- **Rejected mouth and face experiments.** Recesses, grey gaps, black lines in the mouth, smile lines, goggle-shaped eyes, eyes copied from the texture, brown irises in Pixar style. See branches `claude/man-with-drink-r2` and `codex/figurine-evidence-sprint`.
- **The texture over the art.** It gave brass frames when the art showed silver, and orange skin.
- **"Looks fine in one render".** The owner zooms in on faces, brows, beards, hands and hems: always check crops at ≥ 40 px/mm and the back.
- **Re-saving in Orca.** It silently changed 50,276 faces; diff with `compare_orca_paint.py`.

## 8. Your first two hours

1. Set up the environment (newest "Environment setup" entry in the LEARNING-LOG), `git lfs pull`, and run the `approved_match` self-test.
2. Write `PLAN.md`: the milestones, risks, and which existing tools map onto S1–S10.
3. Build the M0 benchmark with the 3 finished jobs, and push it.
4. Report the v0 numbers to the owner in 5 lines, plus the plan for M1.

Start now. Lead every report with problems and numbers, not praise.
