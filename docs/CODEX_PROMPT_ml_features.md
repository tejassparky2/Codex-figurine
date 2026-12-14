# Prompt for the Codex team: 3D AI features and open training data (2026-12-15)

The owner's goal is perfect colouring. Our side is training a LightGBM colour model and a fault ranker on our own figurines (plan stage 1). This round gives it two inputs it does not have yet. Paste the block below.

```text
You are continuing the "codex 3d model color" workspace (Documents\codex 3d model color). Read README.md and CHANGES.md first.

Rules: open-source code and pretrained weights only; no paid services; no uploads of customer data (real_truth\ stays on this PC). One heavy GPU job at a time: the GPU is an RTX 3050 laptop with 4 GB. Run nvidia-smi before every GPU step, and if another process is using more than 500 MB, wait and retry. Check free RAM before loading big meshes. Work until done and verified; never say "done" without evidence.

TASK A: PRETRAINED 3D FEATURE EXTRACTOR (the main task)
Build ONE command, `surface_color\features3d\extract.py MESH.npz OUT.npz [--model NAME]`, that runs a pretrained open-source 3D network on a figurine mesh and writes per-face feature vectors.

Candidates, to evaluate in this order: PartField, SAMPart3D, Point Transformer V3 / Sonata, PointNet++ (part segmentation). Pick the ones that:
(1) install on Windows with this workspace's Python, or with a documented separate environment;
(2) run on 4 GB of VRAM. Sample 50-200 k points per chunk, overlap the chunks, and map the results back to faces by nearest point.

Input npz keys:
- v (N,3) in mm, f (M,3), optional l (M,) labels, optional cap (M,) bool;
- meshes have 1-7 M faces;
- examples: real_truth\groom_owner_repaint\ours_before.npz, real_truth\bride_clean_round\after.npz, real_truth\saint_circles\saint_r1.npz, and real_truth\owner_circles\... (many).

Output npz:
- feat (M, D) float16, one row per face;
- model (str), runtime_s, points_used.
Keep D <= 64: if a network gives more, add a PCA step fitted once and saved.

For each model, report:
- runtime and peak VRAM per 1 M faces;
- a QUALITY test: on the labelled meshes, train a simple logistic regression or small LightGBM per face (features alone, and features + face normal + texture colour if present) with leave-one-figurine-out, and report per-face label accuracy by area;
- whether the features separate exactly the hard cases: finger vs robe fold, eyeball vs eyelid rim vs face skin, thin stripes on the serpent hoods.

Write the features for EVERY labelled mesh in real_truth\ to real_truth\features3d\<same relative path>.npz, so another team can use them directly.

TASK B: OPEN TRAINING DATA SAMPLE (Objaverse)
Build `surface_color\opendata\objaverse_pick.py`. It uses the open objaverse Python package and its annotations to pick textured models that look like figurines: people, deities, statues, characters, busts. Licence must be CC0 or CC-BY only. Each pick must be watertight or repairable. Write a CSV: uid, name, licence, author, face count, texture size, tags.
- Download ONLY a 50-model SAMPLE now. Convert each to the same npz format (v in mm at 150 mm tall, f, per-face texture colour `frgb` uint8).
- Report the projected disk size and download time for 1,000 and for 5,000 models, but do NOT download them: the owner decides.
- Keep each model's licence and author attribution in the CSV.

REPORT in CHANGES.md:
- the commands;
- the per-model table (runtime, VRAM, D, leave-one-figurine-out accuracy, the hard cases);
- your recommendation of which feature model to use;
- the Objaverse sample stats and projections;
- a row table: done / not done + evidence.
```
