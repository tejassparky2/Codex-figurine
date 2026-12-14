# ML plan for perfect colouring (owner 2026-12-14 ~23:40)

The owner, after the ML explanation: "Yes let's do all 1,2,3,4 when this first round done it should be best quicks effective the ultimate goal is perfect coloring if session limit it restart all at 5:35 am 15dec".

**Goal:** perfect colouring, quick and effective. The ART decides which colour each sculpted part gets; the CLAY decides every edge (memory clay-is-the-target). Faults are judged at print resolution (0.4 mm nozzle / 0.16 mm layer).

All code lives in the shared module `scripts/ml/`, used by `scripts/auto/auto_colour.py --ml` and `scripts/qa/wrong_colour.py --ml`. There is no per-model code (memory reusable-scripts-first). Model binaries, caches and downloaded data are never pushed.

## Stages

| # | Stage | What | Status |
|---|---|---|---|
| 1 | Trees on our data | LightGBM per-face colour model + crease-aware graph cut; LightGBM fault ranker. Leave-one-figurine-out tests and a learning curve. Data: every printed or owner-painted 3MF, the approved rounds and the round pairs (see the brief in SESSION_LOG) | RUNNING, first round (checkpoint `scripts/ml/CHECKPOINT.txt`) |
| 2 | Pretrained 3D AI as helper features (Codex team builds the extractor + writes features for real_truth: docs/CODEX_PROMPT_ml_features.md) | Open-source pretrained 3D part / segmentation networks run on our meshes. Candidates, checked in this order: PartField, SAMPart3D, Point Transformer V3 / Sonata, PointNet++. Their per-point features are added to the trees. Must fit the RTX 3050 with 4 GB (chunked inference) | NEXT, after stage 1 |
| 3 | More data | (a) MakerWorld painted multi-colour figurine 3MFs, downloaded **by the owner** by hand with licences checked (login and terms of use), decoded with `orca_paint_decode.py`. (b) Objaverse open-licence textured figurines, downloaded by script, for learning texture edges against creases. Never deleted; recorded in DATA_MANIFEST | AFTER stage 1's learning curve |
| 4 | Our own 3D neural net | A small point / mesh network (or a fine-tuned pretrained backbone from stage 2) trained on stage 3 data. On the 3050 if it fits, otherwise a rented cloud GPU for a few hours (cost needs the owner's OK first). It is only adopted if it beats stages 1-2 on hold-out figurines | AFTER stage 3 |

A full Tripo-scale model trained from scratch is out of scope: it would need a research lab's data and GPUs. Stage 4 is the realistic version.

## Rules
- Hold-out first. A stage becomes the default only when it beats the current tools on figurines it never saw. Report the numbers, including where it is worse.
- PC limits:
  - use all CPU;
  - one heavy GPU job at a time (check `nvidia-smi`);
  - check RAM before loading big models;
  - subsample faces.
- Installs are open-source only. Run `pip freeze` before and the selftests after.
- Each stage ends with a SESSION_LOG entry, pushed.

## Restart point (if the usage limit hits)
The usage limit resets at **05:35 on 2026-12-15**. A scheduled task resumes then. A new session should:
1. read this file, SESSION_LOG.md (last entries) and `scripts/ml/CHECKPOINT.txt`;
2. finish stage 1's report if it is missing, then start stage 2;
3. carry on the saint job: projects/saint_serpent_throne (round r4: coil back fill, V/eye join, pins; notes in work/NOTES_r3.txt and work/checkpoint.txt; owner decisions in docs/OWNER_REQUESTS.md).
