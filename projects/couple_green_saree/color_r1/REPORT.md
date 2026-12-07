# couple_green_saree colour r1: stopped at the early pause-plan check (owner decision needed)

Worker: Opus xhigh, 2026-12-08. Saved by the coordinator from the worker's hand-back (subagents cannot write reports).

## Result
- **Him:** 1 stop at -45 for turns -45..-90 with all features, his eye whites included.
  - Best turn is -75. Heads: gold | skin | green -> black | white.
  - Stop window 126.4-131.4 mm (last green at 126.1, first black at 131.7). Printed height 157.6 mm.
  - Straight would also be 1 stop (172.6-175.1).
- **Her:** 3 stops at -45 with all features, so there is no plan with 2 stops or fewer at -45. The brief's stop rule applies.
  - Turn +30, tilt -45 (`renders/plan_her_tilt45.png`). Tilted face-up, her nose comes forward:
    - the nath's gold reaches 137.1 mm, inside the eye-white band (135.3-139.2);
    - the bindi's red starts at 139.5 mm.
  - The three swaps cannot share a stop:
    1. green -> black at 117.2-117.8 mm;
    2. red -> white at 128.3-135.0 mm;
    3. gold -> red at 137.4-139.2 mm.
  - At eye height skin, black, white and gold are all loaded, so the bindi would need a fifth head.
  - The nath overlaps the eye whites by 1.8 mm, so finer labels will not remove the collision.

Her stops at -45 by which features are included (`plan_summary.json`):

| Features included | Stops | Turns |
|---|---|---|
| none (texture only) | 1 | +30..+90 |
| eye whites only | 2 | +30..+60 |
| eye whites + bindi + sindoor, no nath | 2 | +30, +45 |
| eye whites + nath, no bindi or sindoor | 2 | +30..+60 |
| eye whites + nath + bindi, no sindoor | 3 | +30..+60 |
| **all features** | **3** | +30..+60 |
| all, but bindi and sindoor black | 2 | +30, +45 |
| bindi + sindoor + nath, no eye whites | 1 | +30..+90 |

All features at other tilts:
- -40, -35 and -30: 3 stops.
- -25: 2 stops at turns -45..-15. At turn -30: windows 161.45-162.54 and 177.8-179.69; heads gold -> red | red -> white | skin | green -> black.
- -20: 2 stops at turns -75..0. At turn 0: windows 158.9-159.0 (narrow) and 174.4-176.8.
- -15: 2 stops at turns -90..+15.
- Straight: 2 stops at any turn, windows 162.9-166.3 and 175.7-178.4.
- The sindoor never changes the count.

Coarse labels behind these numbers:
- rough texture labels;
- eye whites at 0.85 x the intake outline;
- bindi of radius 0.45 mm at brow level;
- sindoor streak 0.7 mm wide, 3 mm into the parting;
- nath of 5 beads of radius 0.65 mm on her LEFT nostril wing.

Planner: `pause_plan.assign_heads_min_pauses` + `count_stops`, margin 0.3, min_gap 1.0, 4 heads.

## Options for the owner (not chosen by the worker)
- **A.** Smaller tilt for her: -25, turn -30, 2 stops. Supports come closer to her face. He stays at -45.
- **B.** Print her straight: 2 stops. Supports on the face side need blockers or "on build plate only".
- **C.** Keep -45 with 3 stops: breaks RULES 5.2a, so only with the owner's explicit OK.
- **D.** Keep -45, leave out the bindi and sindoor: 2 stops. Both are in the customer render.
- **E.** Keep -45, print the bindi and sindoor black: 2 stops.
- **F.** Keep -45, no nath: 2 stops. The owner asked for the nath.
- **G.** Keep -45, nath as a separate glued gold piece: 2 stops. Fragile; not recommended.
- **H.** Keep -45, eyes without whites: 1 stop. Against RULES 4.10; not recommended.

## Done
- **Split, his RIGHT hand now goes to him:**
  - `seg/segment_r1.py` = `tools/segment_couple.py` + 15 anchor points on the grey sculpt (`work/hand_picks.json`, radius 0.7 mm).
  - 16,301 faces moved from her to him. Him 28,432 mm², her 25,751 mm², seam 263.7 mm.
  - A first try with 1.2 mm anchors left a 1 mm flag of her arm beside his fingertip; 0.7 mm is clean.
  - Output: `person_r1.npy` (GLB face order).
- **Seams (RULES 5.14):**
  - Front joint: the palm/finger contact on her arm.
  - Back joint: his left hand stays hers, cut at his wrist behind her shoulder; seen only from the back.
  - Side contact (z about 60-145): in the crevice between their bodies, as in the split already approved.
- **Assembly ray check** (`seg/assembly_check.py`): she slides in from her left (-x) with 0.01 % of samples blocked. They are 35 vertices, all under 1 mm, on the contact faces that the flat glue cut removes. The old split scored 0.00 %.
- **F1 stage 1 texture labels** (`s1_label.py`, internal only): 18.4 s wall / 18.1 s cpu on 1.9 M faces.
  - His back stole comes out white (it needs the designed stole).
  - Part of her back pallu comes out skin.

## Checks run
- Pause-plan ablations (8 variants) and the turn x tilt scans for both people.
- The assembly ray check.
- Seam renders.

Not run, because nothing is exported: gate, verify_3mf, hair_edge_score, autocheck.

## Stage times (wall)
| Stage | Time |
|---|---|
| Segmentation | ~10 s |
| s1_label | 18.4 s |
| One plan_check scan (13 turns x 4 tilts x 2 people) | 1-4 min |
| 7 ablations | ~25 min |
| Her tilt scan | ~6 min |

## Open
- Colouring, compact_paint, soles, parts, export, gate and previews.
- Soles: 34 % contact, and no cut of 1.5 mm or less reaches 80 %. Measure each person once a plan is chosen.
- Questions for the owner:
  1. Which option (A-H)?
  2. Bindi size: planned 0.9 mm; the customer render looks like about 0.6 mm.
  3. Sindoor: yes or no?
  4. Is the side-crevice seam acceptable?
- Renders: `renders/plan_her_tilt45.png`, `seam_sheet_r1.png`, `hand_joint_closeup.png`; `internal_s1_texture_labels_turnaround.png` is internal only.
- Frames: `intake/measure.json` points + `job.OFF` (-1.5138, 3.5985, 0) = the `scan_r1/rough.npz` frame (`job.heads()` does this).
