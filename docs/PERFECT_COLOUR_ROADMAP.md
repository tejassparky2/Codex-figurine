# Roadmap to a near-perfect automatic colouring tool (2026-12-15)

The owner asked: "make a perfect tool, a perfect colour model, using the Tripo textures, the clay geometry, the art and all available resources".

**Measure of success:** owner review rounds per job. Today a job takes 3-5 rounds of circles. Target: 1 round with no circles. Every milestone below is scored on held-out figurines (leave-one-figurine-out), against today's tools, in numbers.

## What each source is good for

| Source | Tells us | Weak at |
|---|---|---|
| **Approved art** (front, often back) | WHICH colour each part should be: the customer's design (gold borders, Pixar eyes, plain clothes) | hidden and side areas; it is a 2D picture, not aligned to the model |
| **Clay / sculpt geometry** | WHERE every edge goes: creases, grooves, part boundaries | which colour a part is |
| **Tripo texture** | a colour guess for every triangle, including the sides and back | shadows, bleed across edges, colours that differ from the design (gold shown as skin) |
| **Rules** (RULES.md, PROVEN_METHODS) | designed features: eye construction, flat bindi, borders, 0.4 mm minimum | only cover what has been written down |
| **Owner history** (circles, repaints, accepted rounds) | what "wrong" looks like to the owner | small amount of data (a few dozen corrections) |

ML stage 1 (2026-12-15) learned from the texture and geometry only. It matched today's tools but could not beat them. It fails exactly where the final colours come from the ART: the gold on the couple bride (cgs bride 62 %) and the family (50 %). The art is the missing input.

## The design

```
art (front + back) --camera fit--> art colour per triangle ---.
Tripo texture -------------------> texture colour per triangle -+--> colour belief per triangle
rules / palette -----------------> allowed colours, designs  --'          |
                                                                          v
clay geometry --> sculpted parts (crease-bounded regions + SAM 2 parts) --> ONE colour per part (vote)
                                                                          |
                                     edges snapped to creases (graph cut) + designed eyes/teeth/borders
                                                                          |
                                     print-resolution cleanup (0.4 mm, specks, pause plan)
                                                                          |
                     checks: wrong_colour + render-vs-art per part + learned fault ranker
                                                                          |
                         owner review -> circles and repaints saved automatically as training data
```

## Milestones, in order

| # | Step | How | Target (held out) | Effort |
|---|---|---|---|---|
| **M1** | **Art onto the model** | Fit the art camera to a render of the model: silhouette + face landmarks, solve the pose and the lens. Project the art colours onto the visible triangles; the back art onto the back; mark hidden triangles "art unknown". Add this as a feature to the stage 1 model | cgs bride 62 -> 85 %, family 50 -> 80 %; mean 0.908 -> 0.95 | 1 day, local |
| **M2** | **One colour per sculpted part** | Split the clay into crease-bounded regions. Each region takes its colour by a weighted vote (art > texture where the art sees it). This is the owner's rule, "art decides which colour, clay decides the edge", applied directly | printable wrong regions halved; boundary p95 < 0.5 mm | 1 day |
| **M3** | **Small parts** (eyelids, notches, stripes) | Codex round 3: SAM 2 on 12-24 rendered views, lifted to the mesh (commercial licence). Plus the shared designed-feature tools for eyes, teeth and bindi | eyelid recall 4 % -> 60 %+; the circled notch caught | Codex, 1 round |
| **M4** | **Fault finder v2** | Add an art-vs-model disagreement per part, and the SAM-part edges, to the ranker. Train on all owner circles and repaints | football >= 8/16, bride >= 80 % at today's budget; precision good enough to be a gate | 1 day |
| **M5** | **Data loop** | Every job saves each round, the circles and the repaints automatically (keep-all-rounds). The owner adds painted MakerWorld 3MFs together with their pictures (licence checked) | +1 labelled figurine per job, automatically | ongoing |
| **M6** | **Own neural net** | Only if M1-M4 plateau: train a model on the art + texture + geometry together, on vast.ai (cost OK first) | beats M1-M4 on held out | later |

## Who does what
- **Claude (this repo):** M1, M2, M4, M5 in the shared tools (`auto_colour.py`, `wrong_colour.py`, `scripts/ml/`). No per-model code.
- **Codex (blind, own code):** M3 (SAM 2), plus an independent check of M1's art-camera fit on the same figurines.
- **Owner:** approves the art and the Tripo spends; picks the MakerWorld files; circles stay the ground truth.

## Rules that hold throughout
- An ML or new step becomes the default only when it beats today on held-out figurines. Show the numbers, including where it is worse.
- Never train on remapped jobs (teal: the art showed teal, the print used Army Green) unless the remap is declared in JOB.yaml.
- Print resolution is the bar (0.4 mm nozzle / 0.16 mm layer).
- Keep every round.

## Fable review (2026-12-15), accepted changes
- **New first step: a NAMED-PART COLOUR SPEC per job.** A table: part name -> spool. A vision model drafts it from the art; the owner confirms it once, before colouring. It covers remaps (teal -> army green, cream saree -> gold), which no pixel source contains. Colouring then means "find the named part on the clay", and checking means "assert the spec".
- M1 art projection: used only as a per-PART vote, never per face and never for edges.
  - First, the 10-min kill test: in the cgs bride's gold area, are the art pixels nearer gold than skin (>= 80 %)?
  - Better variant: render the textured mesh from 8-16 known cameras -> image-edit repaint in flat palette colours -> project back (no camera fitting).
- Re-texture the Tripo mesh from palette-locked flat art (the Tripo texture tool; memory retexture-delight-paintcolor).
- Semi-real faces: a MediaPipe landmark kit (verify the Apache licence) + a mm size table (strokes >= 0.45 mm, blobs >= 0.8 mm), calibrated with a printed face coupon. Jewellery decided in the art (exaggerate to a printable width or drop it).
- Checker: spec assertions + INJECTED faults on accepted figurines (unlimited calibration data) + rule-vs-ML disagreement as an uncertainty map. This replaces the learned ranker.
- Confirm UI: show the owner only the low-confidence parts; one click recolours a whole part; every click is saved as data.
- Dropped / low: M6 own neural net (flat learning curve); MakerWorld (wrong domain for bridal semi-real); Objaverse.

**Order:**
1. Kill tests 2 (art pixels) and 3 (disagreement covers >= 70 % of circle area in <= 10 % of the surface): free, an afternoon.
2. Per-part ceiling (1): retro-write the spec for the 13 jobs.
3. Injected-fault gate (6).
4. Re-texture from flat art (4).
5. Face kit (5).
6. Confirm UI (8).

**Privacy:** customer art and models stay on the PC. Real-data experiments run locally; the cloud session works on code, docs and synthetic data. No Google Drive links of customer art to cloud sessions without the owner's explicit decision. The ChatGPT "Improve the model for everyone" setting should be OFF (the owner to check).

## OWNER CORRECTION (2026-12-15), this overrides the colour-spec emphasis above
"It won't matter if the model colour is blue and I use a green spool in the blue toolhead. The ultimate thing is: colours stay perfectly in their regions, no jagged edges, clear edges. Mainly the face: eyelashes, eyebrows, hair edges, teeth."
- The target is REGIONS and EDGES, not colour identity. The spool for each slot is chosen at print time.
- Metrics, which ignore which colour a region has:
  - region purity: leaks and bleed;
  - correct splits/merges of sculpted parts;
  - boundary distance to the clay crease (mm, p50/p95);
  - edge wiggle at 0.4 mm;
  - face features scored on their own.
- The colour spec shrinks to a light part -> slot map, used only to keep regions separate.
- Re-score ML stage 1 with region/edge metrics. Teal is no longer "poison" once remaps are ignored.
- Priority order:
  1. face edge kit: lashes, brows, hairline, teeth, lips, eye corners, snapped to the clay and smoothed to print resolution;
  2. region purity / leak gate (injected faults);
  3. everything else.

## 2026-12-15 results on the real figurines, and the plan they lead to
Numbers: `scripts/qa/CHECKPOINT_perfect_colour.txt`.

| Idea | Test | Result | Verdict |
|---|---|---|---|
| Project the art and snap its pixels to the palette | bride gown: nearer gold than skin? | 0 % (need 80 %) | DEAD for remapped parts |
| One colour per crease-bounded clay part | 13 figurines, majority label per part | areas 91-99 % (mean 96.9 %); only 27-61 % of true edge length on a crease | KEEP for body regions; NOT enough for face edges |
| Rule vs ML disagreement as a review map | owner circles hit | 13/16, 15/33, 21/42 on ~2 % of the surface | KEEP as a "look here" map (no other detector came close) |
| Reference-free leak checker on the face | 51 injected faults, accepted bride | 8-42 % caught as printable; 28 alarms on the accepted face when made sensitive | DEAD as a face gate |
| MediaPipe landmarks on our own texture renders | 2 brides x 3 yaws | face found 6/6; eyes and lips right; semi-real brows located; Pixar brows not | KEEP as the automatic face locator |

**Plan (face first):** correct by construction, then check against the construction.
1. **Locate** every face feature automatically: landmarks on 3-5 texture renders, lifted to the mesh (no typed boxes).
2. **Shape** each feature from the clay where the clay has it (relief above the smoothed face: brow pads, lash ridges, lips, hair mass, glasses frames), otherwise a designed line with the RULES 4.9 / 4.10 sizes (iris, lash >= 0.45 mm).
3. **Edge**: one smooth signed-distance curve per feature (print resolution, sigma ~0.35 mm), cut exactly into the triangles (`pipeline/conforming_cut.py`), so no edge is ever triangle-jagged.
4. **Check paint == design** per feature (the design is the reference the checkers lacked) + the injected-fault recall on every release of the kit.
5. Body: clay parts for regions + texture vote; fingers and jewellery by shape (relief lock, SAM 2.1 lift); the rule-vs-ML disagreement map picks the few spots a person should look at.
