# Automatic reviewer (owner 2026-12-18: "How can we automate my manual review work can any ai as sam do that")

**Answer in one line:** our mesh checks FIND his spots but cannot tell a fault from a clean edge; Claude looking at numbered
close-ups CAN tell them apart, but not well enough yet to be a pass/fail gate. Today it is a shortlist: ~15 spots to look at
before sending instead of hundreds. Local open models (Florence-2, Qwen3-VL-2B) were measured and dropped.

## How to run
```
PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
$PY scripts/qa/auto_review.py MESH.npz OUT --pal "skin=#E6BAA8,black=#0E0E10,..." (or JOB.yaml) [--art approved.png] [--zone ...]   # exit 3 = judge next
#   a Claude agent (model opus) reads OUT/JUDGE.md, looks at OUT/sheets/s*.jpg with Read, writes OUT/answers.json
$PY scripts/qa/auto_review.py MESH.npz OUT --answers OUT/answers.json      # findings.json + findings.jpg; exit 1 = HOLD, 0 = PASS
```
Step 1 runs bare_edge, wrong_colour and clay_snap --dry side by side (unchanged), joins findings closer than 1.2 mm into spots,
ranks them (checkers agreeing, printable, area) and draws the top 80 as clay | paint | paint-wide close-ups (`scripts/qa/review_crops.py`,
quick_render no-shadow mode). 2 M faces: 70 s to 4 min for the checks, 18 s for 80 close-ups; judge about 4 min for 10 sheets.
Pictures never leave the PC except to Claude itself (no outside service).

## Numbers
### 1. Mesh checkers alone (the 12-15 harness, 144 circles, 23 rejected meshes)
- Recall 128/144 for all four together, but with 130-670 spots per figure, and the same count on the fixed meshes.
  So "recall" there is mostly coverage: nothing separates rejected from approved (also bare_edge on 12-18: 12/12 on round 1 and
  12/12 on the approved mesh).
- Joined into spots and ranked: top 20 spots per mesh hold 70/144 circles, top 40: 89, top 80: 105, top 150: 128.
- The 16 no checker reaches: whole parts in the wrong colour (bangles skin, thumb purple, bodice side, forearm gold, shoe toe under
  the hem), beard / moustache SHAPE (soul patch, goatee side edges, moustache upper edge, corner wedge), brow ends, cuff edge, cheek line.

### 2. Blind judge on close-ups (new; `scripts/qa/circle_recall/judge_sheets.py`)
Every circle drawn twice with one camera: on the mesh he rejected and on the next fixed mesh; shuffled, the judge does not know which.
Judge = Claude agent with the checklist only (no art). "Fault" counted at sure >= 2 of 3.

| Judge | circled spots called fault | same spots after the fix called fault | sheets |
|---|---|---|---|
| Opus, all 144-set items | 87/140 (62 %) | 22/106 (21 %) | 31 |
| Opus, any sureness | 97/140 (69 %) | 41/106 (39 %) | |
| Opus, first 80 items | 31/49 | 6/31 | 10 (16 s a sheet) |
| Fable 5.2, same 80 | 26/49 | 7/31 | (9 s a sheet, 20 sheets) |
| Sonnet, same 80 | 24/49 | 6/31 | (5 s a sheet) |
| Haiku, same 80 | 18/49 | 6/31 | (6 s a sheet) |

- This is the first check that separates rejected from fixed (62 % against 21 %; some "fixed" spots were circled again later, so 21 % is an upper bound).
- Of the 16 circles no checker reaches, the judge calls 9 a fault when shown the spot (thumb, right bangles, forearm, both brow ends, cuff,
  goatee edge, moustache corner, hem toe). The problem moves to "who shows it the spot".
- Weak: teeth 5/23 and the football job 3/16 (camera looks along the surface normal; inside a mouth that is a bad view), jewellery 7/12.
- **Judge model: Opus.** It caught the most in both sets with the fewest false alarms; Sonnet is 7 circles behind on 49, Haiku 13. No cheaper model is "within a few".

### 3. Newest circles (docs/CIRCLE_LOG.md), spots = what the fix changed (`circle_recall/diff_circles.py`, >= 1 mm2)
Rejected mesh against the APPROVED one, 13-14 biggest spots per job, blind, sure >= 2:

| Job | Opus: rejected / approved | Fable | Sonnet | Haiku |
|---|---|---|---|---|
| couple bust bride r3p -> r3q (brows past the sculpt, tails, hairline) | 11/14 / 1/14 | 11 / 1 | 9 / 3 | 8 / 1 |
| beach couple r1 -> ready | 6/13 / 1/13 | 5 / 1 | 4 / 0 | 2 / 2 |
| three men r1 -> ready | 3/13 / 0/13 | 2 / 0 | 1 / 0 | 0 / 2 |
| all | 20/39 / 2/40 | 18 / 2 | 14 / 3 | 10 / 5 |

False alarms on approved spots: 2/40 (5 %) for Opus. Three men is poor (3/13): not looked into yet (small bare tips and glasses edges; probably the view).
NOT added: family of 4 circles (the parts were moved for printing, so rejected and approved meshes are not in one frame; the three saved
pictures are in `projects/family_four_heart/color_r1/renders/`), couple bust r3f-r3n pictures, saint jagged edges (rejected saint meshes were in a Temp folder that is gone).
Out of scope for a colour reviewer (CIRCLE_LOG rows marked n/a): earring strength / looks, pause planning, print faults, design or customer changes.

### 4. The whole command, end to end (beach couple, top 80 spots, Opus judge)
| Mesh | spots found | confirmed faults | of the 13 fixed spots confirmed |
|---|---|---|---|
| round 1 (he asked for fixes) | 191 | 18 | 5 |
| approved print mesh | 144 | 13 | 2 |

So an APPROVED figure still gets HOLD with 13 confirmed spots (teeth edge, lash spike, beard notches, a brow strip; small, some are real and
were accepted, some are below what he cares about). With `--art` the judge also listed "shorts pink, art khaki" and "irises black, art brown":
both are our own approved choices. **Not a gate yet.** One job only.

## 2026-12-22: the camera did not always see the spot (fixed), judge = Opus 5.6
`Crops.view` looked along the average surface normal and never checked for something in the way: 28 of the 246 blind-test spots were hidden (rays, embreex).
Now, when that camera sees < 30 % of the spot, it takes the direction that sees most of it (yaw every 15 deg, 7 heights). Spots that were seen keep their view.
Redrawn: 36 spots, seen 4 % -> 58 % on average. Blind, reshuffled: circled spots caught 6/20 (Opus 5.5, old camera) -> 18/20 (Opus 5.6, new camera); fixed spots
called fault 2/16 -> 7/16. Same judge both ways (12 spots): 4/8 -> 8/8 and 0/4 -> 2/4. Test: `selftest_pipeline.py review`. This does item 1 of "Next" for hidden spots.
Opus 5.6 against 5.5 on the same first 80 items: 38/49 + 14/31 false (5.5: 31/49 + 6/31): stricter, not proven sharper (`docs/OPUS_5_6.md`).

## Research: what else exists (Dec 2026; desk research, nothing uploaded)
| Tool | Could catch | Runs on | Licence | Verdict |
|---|---|---|---|---|
| Florence-2-large (measured here) | boxes for a phrase | 4 GB card, 1.7 GB, 3.8 s a picture | MIT | **Dropped.** Box on the fault: 18/30 circled, 14/30 fixed: no separation; most boxes are the whole tile |
| Qwen3-VL-2B (tried here) | grounding boxes | fp16 4.3 GB: does not fit; CPU 282 s a picture, junk output | Apache 2.0 | **Dropped** (owner: "If it's week then useless") |
| Qwen3.5 / Qwen3-VL 4B-9B, InternVL3.5, Gemma 4, MiniCPM-V | crop triage | 4-bit, 3-6 GB (estimates) | mostly Apache | Benchmarks say weaker than a frontier model on small differences; not tested |
| Molmo 2 / MolmoPoint | points at things (best open pointer) | 4-8B | licence not verified | Points at objects, not at faults; not tested |
| "Zoom by itself" research (ZoomEye, DeepEyes, Mini-o3, Chain-of-Focus, Pixel-Reasoner) | model crops and looks again | 7B+ models, rented GPU | research code | Not searched in depth. They zoom on photos to answer questions; we already know where to zoom (the mesh checks and every head / hand), so our fixed close-ups do the same job without the search |
| anomalib PatchCore / EfficientAD / WinCLIP | "unlike the good ones" | 1-3 GB | Apache | Need many pictures of ONE fixed product; every figurine is new |
| DINOv2 patch features (AnomalyDINO style) | match art regions to model regions (bangles skin, art gold) | < 2 GB | Apache | Best untested idea for wrong-part colours; expect false alarms from shading |
| DINOv3 | same, sharper | < 2 GB | Meta licence, needs reading | only if DINOv2 is too blurry |
| MASt3R, MDFLD | - | - | non-commercial | no |
| Slicer / 3D print paint QA software | - | - | - | none found that checks looks |
- Evidence that vision models are weak at small differences: VLM-SubtleBench 2026 (best open 65 %, GPT-5 78 %, people 96 %), DiffSpot 2026 (best model
  finds 47 % of one-property changes, but invents a change only 0.4 % of the time), MMAD (people beat the best model). Cropping without zooming out
  raised recall by up to 0.28 in one study: this is why the close-ups work better than whole sheets.
- With a rented 24 GB GPU: fine-tune an 8-9B open model on his logged circles (the one case in the papers where a small model passed a frontier one). A proposal, not done.
- "Is there an AI that zooms, sees and marks?": models that mark boxes exist (Qwen grounding, Molmo, Florence-2) but they mark OBJECTS. The one we measured cannot
  mark a paint fault. Our own zoom (mesh checks choose the spot, quick_render draws it, Claude judges it) measured 62 % against 21 %.

## Fault types
Caught automatically now (spot found by a checker AND confirmed by the judge): leaks, bare edges, jagged edges, brows past the sculpt, specks, hairline notches.
Still needs his eyes: whole part in the wrong colour when no checker points there, beard / moustache shape against the photo, teeth, eye shape and symmetry
(iris round, brows the same both sides), anything "not like the art".

## What failed / not done
- SAM 3 art-against-render region comparison: NOT built (time). The side-by-side art | model picture for the judge gave 2 false regions on an approved job.
- Family of 4, r3f-r3n and saint circles not in the harness (see 3). The 12-15 scores of the old checkers were not re-run; 4 saint circles can no longer be scored.
- A ranking that lifts real faults to the top: top 80 holds 105/144; no better order found among agree / area / strict.
- Timeline: 0:45 blind sheets built; 1:30 Opus judge scored, Florence / Qwen measured; 2:15 model comparison + newest circles; 3:00 command + end-to-end run.

## Next (in order)
1. Views: several fixed head views (yaw 0 / +-35 / +-60, above, below) per spot instead of one along the normal (teeth, three men).
2. Fixed close-ups of every head and hand, judged the same way, so wrong parts and face shape get seen without a checker pointing there.
3. Lower the approved-mesh count: show the judge the last approved round of the same job as a reference pair; tune on more than one job.
4. Every new circle -> `diff_circles.py` after its fix -> `judge_sheets.py --sets`; re-score when the checklist or views change.
