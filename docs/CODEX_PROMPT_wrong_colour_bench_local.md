# Prompt for the Codex team: wrong-colour / leak benchmark (2026-12-14)

Owner, 2026-12-14: asked for reusable scripts and a reusable leak / wrong-colour detector instead of per-model scripts. This round builds a synthetic benchmark that MEASURES detectors, including your own. Paste the block below.

```text
You are continuing the "codex 3d model color" workspace (Documents\codex 3d model color). Read README.md and CHANGES.md first. Same rules as before: only this workspace's code and open-source libraries, no other team's folders, no paid services, no uploads, one heavy job at a time. Work until done and verified; do not stop to ask me. Never say "done" without evidence.

GOAL: a synthetic BENCHMARK that scores any leak / wrong-colour detector on painted figurine meshes, so detectors are measured instead of trusted. Then score YOUR OWN detector on it (surface_color quality / relief_audit / owner_audit / acceptance, whatever finds colour faults) and improve it until the scores are good. Keep it reusable: one command per model, no per-model code.

PRINTER FACTS (thresholds must follow them): Snapmaker U1, 0.4 mm nozzle, 0.16 mm layers. Faults that print: islands about 0.5 mm2 or bigger, strands about 0.4 mm wide or wider, halos about 0.4 mm or wider, boundary saw-teeth taller than about 0.12 mm. Smaller ones do not print: list them separately, never fail a model on them.

1. surface_color\bench\make_fixtures.py OUT_DIR
   Deterministic (fixed seeds), CPU only, under 60 s.
   Meshes:
   - a subdivided sphere (~25 mm head), a cylinder (~20 mm arm) and a draped wavy sheet (cloth);
   - median edge ~0.2-0.25 mm;
   - each with raised bumps (jewellery, bangles) and a sculpted crease (a clay edge).
   Each fixture is an .npz with: v (N,3) float64 mm, f (M,3) int64, l (M,) int64 painted label, tex_l (M,) int64 intended label, cap (M,) bool. Add a palette.json.
   Plant KNOWN faults, each with its face set and a printable flag:
   - islands 0.1 / 0.3 / 0.5 / 1.0 / 3.0 mm2;
   - strands 0.15 / 0.3 / 0.45 / 0.7 mm wide, 3 mm long;
   - halos: the bump colour spilling 0.1 / 0.25 / 0.5 mm onto the surface round a raised bump;
   - wrong regions: 4-20 mm2 where l differs from tex_l. Include one 0.5 mm streak lying within 0.35 mm of a PAINT edge: a detector whose tolerance band is built from paint edges misses it; a band built from CLAY edges catches it;
   - saw-tooth boundaries, teeth 0.05 / 0.12 / 0.3 / 0.6 mm.
   Controls that must NOT be flagged:
   - designed features: a 0.8 mm pupil disc, a 1 mm namam stripe, a declared nath curve; list them in declared.json, each with a reason;
   - a boundary that follows the crease exactly, with only sub-resolution jitter.
   Write truth.json (per fault: id, type, faces, area_mm2, width_mm or tooth_mm, printable) and declared.json.

2. surface_color\bench\score.py --fixtures DIR --findings findings.json
   The findings schema every detector writes: {"findings": [{"type": "island|strand|halo|wrong_region|sawtooth", "faces": [...], "area_mm2": x, "printable": true}]}
   Match a finding to the truth by face IoU >= 0.3.
   Report per type and per size bucket:
   - recall on printable faults;
   - false positives on clean, declared and sub-resolution items;
   - printable-flag accuracy;
   - runtime.
   Write score.json and a short text table.

3. A simple baseline detector, surface_color\bench\baseline.py, as the floor: connected components per label, width by mesh-graph erosion, distance to crease. Then an adapter that runs YOUR real detector on the fixtures and writes the same schema. Score both. Improve your real detector until it beats the baseline: printable recall >= 95 %, false positives on controls 0.

4. Run your improved detector on your three real jobs (elf, family, couple) and report what it finds, with run time per model.

5. A selftest:
   - the fixtures generate;
   - truth areas within +-10 % of the planted sizes;
   - the scorer gives 100 % on the truth itself;
   - the baseline runs end to end.
   Add it to Run-Studio.ps1, or document how to run it.

REPORT in CHANGES.md:
- the commands;
- the score table for the baseline and for your detector, before and after your changes;
- run time per model;
- what is still missed and why;
- a row table: done / not done + evidence.
```
