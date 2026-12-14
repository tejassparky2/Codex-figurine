# Codex prompt: synthetic benchmark for the wrong-colour / leak detector (2026-12-14)

Repo: tejassparky2/Codex-figurine, branch `figurines`. Work on a new branch `codex/wrong-colour-bench` and open a PR into `figurines`.

## Goal
Build a SYNTHETIC benchmark that scores any leak / wrong-colour detector on figurine colour meshes, so we can measure detectors instead of trusting them. A local detector (`scripts/qa/wrong_colour.py`) is being written in parallel. Do NOT write or edit that file. Build only the benchmark that will score it.

## Data format (the repo's standard coloured mesh)
`.npz` with:
- `v` (N,3) float64, millimetres;
- `f` (M,3) int64;
- `l` (M,) int64: the per-face colour label (index into a palette);
- `cap` (M,) bool: glue-cap faces (ignored by detectors).

Benchmark fixtures add:
- `tex_l` (M,) int64: the "intended" label per face (what the Tripo texture says).

The palette goes in a JSON beside the fixture.

## What to build (touch ONLY `scripts/qa/bench/**` and `scripts/selftest_wrong_colour_bench.py`)
1. `scripts/qa/bench/make_fixtures.py OUT_DIR`
   - Deterministic (fixed seeds); numpy/scipy only, NO trimesh (repo rule); runs in < 60 s on CPU.
   - Base surfaces: a subdivided sphere (~25 mm head), a cylinder (~20 mm arm), and a draped wavy sheet (cloth). Each has a few raised bumps (jewellery / bangles) and a crease line (a clay edge). Median edge ~0.2-0.25 mm, like real models.
   - Plant KNOWN faults, each with a ground-truth face set and a flag "printable" (0.4 mm nozzle, 0.16 mm layer):
     - **islands**: wrong-colour patches of 0.1 / 0.3 / 0.5 / 1.0 / 3.0 mm² (printable from about 0.5 mm²);
     - **strands**: thin lines 0.15 / 0.3 / 0.45 / 0.7 mm wide, 3 mm long (printable from about 0.4 mm wide);
     - **halos**: a rim of the bump's colour spilling 0.1 / 0.25 / 0.5 mm onto the surface around a raised bump (printable from about 0.4 mm);
     - **wrong regions**: a 4-20 mm² area whose `l` differs from `tex_l`, including one thin streak 0.5 mm wide inside a 0.35 mm tolerance band near a PAINT edge. A detector that builds its tolerance band from paint edges misses that streak; a band built from CLAY edges catches it.
     - **sawtooth**: a colour boundary with tooth heights 0.05 / 0.12 / 0.3 / 0.6 mm (printable above about 0.12 mm);
     - **designed features that must NOT be flagged**: a 0.8 mm pupil disc, a 1 mm namam stripe, a declared nath curve. Put them in `declared.json` with a reason each.
     - **clean controls**: a boundary that follows the crease exactly, with only sub-resolution jitter.
   - Write `fixture_*.npz`, `palette.json`, `truth.json` (per fault: id, type, face ids, area_mm2, width_mm or tooth_mm, printable) and `declared.json`.
2. `scripts/qa/bench/score.py --fixtures DIR --findings findings.json`
   - Findings schema (detectors write this):
     ```json
     {"findings": [{"type": "island|strand|halo|wrong_region|sawtooth", "faces": [..], "area_mm2": x, "printable": true}]}
     ```
   - Match a finding to the truth by face IoU ≥ 0.3 (any type counts, but report type confusion).
   - Report per fault type and per size bucket:
     - recall on printable faults;
     - false positives on clean / declared / sub-resolution faults;
     - a printable-flag accuracy.
   - Write `score.json` and a short text table.
3. `scripts/qa/bench/baseline_detector.py`: a simple reference detector (connected components per label + area, a width estimate by erosion on the mesh graph, a distance-to-crease test) that writes the findings schema. It shows the benchmark works and gives a floor to beat.
4. `scripts/selftest_wrong_colour_bench.py`:
   - fixtures generate;
   - truth areas within ±10 % of the planted sizes;
   - the scorer gives 100 % on the truth itself;
   - the baseline runs end to end.

## Rules
- Pure numpy / scipy / Pillow. No trimesh, no network, no GPU needed.
- Do not touch any other file in the repo. Commit no models or binaries; fixtures are generated at run time.
- Explain thresholds in comments, with the printer facts above.
- The PR description lists the commands, the runtime, and the baseline detector's scores.
