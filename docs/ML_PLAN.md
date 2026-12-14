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

## Additions on 2026-12-14 evening (the 05:40 restart must apply these)
- **Elf IN.** Use its rounds (projects/anime_elf_staff/work/ a1 … a18, e4, n4):
  - colour labels from the last owner-accepted round before the strengthening (median distance to the intake < 0.1 mm), else per-region ICP;
  - all consecutive rounds (rejected -> fixed) as fault pairs;
  - add a `style` feature and report LOFO with and without the elf.
- **Baseline to beat:** the Codex detector on held-out models: bride clean round 54.7 % of fault area caught; football_dad_son 1/16. Report ours on the same two cases.
- **RAM guard** (the PC froze at ~22:38 with two heavy jobs):
  - if free RAM is under 3 GB, wait;
  - one large mesh at a time;
  - LightGBM n_jobs <= 6;
  - one render process.
- **GPU:** CuPy for the feature building only when no saint render is running (< 3 GB VRAM); LightGBM stays on the CPU.
- **Rented GPU:** the owner's vast.ai account (memory vast-ai-gpu-rental). Only for stages 2/4, after the local learning curve and Codex's VRAM report. First give the owner the card, $/h, hours and total. Secure Cloud ON for customer data. Destroy the instance after.
- **Codex:** the stage-2 prompt is in docs/CODEX_PROMPT_ml_features.md (the owner runs it with GPT-6.3 Astra on High). Use its features from `codex 3d model color\real_truth\features3d\` when they exist.

## 2026-12-15 restart note (written 2026-12-14 23:59)
- Saint: r4 is CLOSED (coil fill rejected on looks). Do NOT continue it. The next saint step is new art for Tripo, made only when the owner is present (see projects/saint_serpent_throne/work/checkpoint.txt).
- The 05:40 run does the ML stage 1 finish + report only, then reports to the owner.

## Codex round 2 result (2026-12-15 00:30)
- On 9 meshes with texture, held-out per-face accuracy:
  - texture only 40.3 %;
  - PointNet++ + texture 31.0 %, so the pretrained geometry features HURT with this little data;
  - eye region 31 -> 63.5 % and hoods 47 -> 98 % once texture is added;
  - eyelid recall 4.4 %; the circled hood notch 0 %.
- PartField is excluded: non-commercial licence (we sell prints).
- Decision: stage 2 waits for our stage 1. Texture + crease features + graph cut are the main path.
- Any pretrained backbone must have a commercial licence (check the weights licence, not only the code).
- Small features (eyelids, notches) need the crease-snapped graph cut and the owner-circle fault ranker, not a per-face classifier.

## 2026-12-15 ~01:30 ML stage 1 DONE (commit 7d73067)
- Neither learned model beats today on held-out figurines, so both --ml flags stay OFF.
- Colour, area accuracy, ML vs today:
  - the elf: ML wins, 96.8 vs 89.6;
  - 7 of 13 figurines: ML loses by 0.5-6 points.
- Fault ranker, same budget: loses to the wrong_colour order (saree bride 28 vs 64 %, the Codex baseline being 54.7 %; football 1/16 vs 0/16).
- The elf in training helps (+23 points on the saree bride).
- Teal (an owner colour remap) poisons training -> evaluation only.
- Learning curve: flat after about 5 figurines. WHICH data matters more than how much.
- Next useful data: painted multi-colour 3MFs WITH their art (MakerWorld, by the owner); clean accepted rounds of our own.
- Stage 2: PointNet++ mixed; PartField non-commercial. Codex round 3 prompt is ready (SAM 2 multi-view lifting, licence-checked): codex folder PROMPT_part_models_round3_2026-12-15.md.
