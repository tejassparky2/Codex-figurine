# football_dad_son color_r1: pause plan (PROVEN P1, done FIRST) - 2026-12-08 ~16:20

## Result: with EVERY feature in the art, NO pause plan exists (owner decision needed)
Coarse designed labels (`work/plan_labels2.npz`): texture graph cut (`s1_label.py`) on the 1.16 M mesh + dad eye whites
(intake outline) + boy teeth white (28.1 mm2) + boy lips skin + boy watch all orange + dad watch black (275.5 mm2).
Planner: `pause_plan.assign_heads_min_pauses` + `count_stops`, margin 0.3, min gap 1.0, 4 heads; turn -90..+90 step 15
x tilt 0 / -15 / -20 / -30 / -45 / -50 / -55 / -60 (`plan_check.py`, `plan_ablate.py`, `plan_fine.py`).

- **5 colours at one height** -> no plan at ANY turn x tilt with any number of stops (`plan_check.json`):
  - dad's BLACK watch (left wrist, z 70-84 straight) sits at the same height as the WHITE ball, ORANGE trims (boy's
    watch, shorts hem), blue and skin;
  - boy's WHITE teeth (z 124-128 straight) sit at the height of BLACK hair (boy's nape), ORANGE collars, blue, skin.
- Only knife-edge exception: tilt -59/-60, turn 0/-1: 2 stops but the stop windows are 0.1-1.1 mm wide
  (109.5-110.1 / 131.1-131.3 at turn 0 tilt -60); -58 and -61 have no plan. Not robust: the final labels will move it.

## Ablations (stops at each turn, `plan_ablate_*.json`)
| variant | -45 | other |
|---|---|---|
| all features | none | none at 0..-55; -60 turn 0 knife-edge |
| boy teeth skin | 2 stops at turns +15..+45 | -30: +15..+75 |
| **dad watch -> Royal Blue** (merge) | **2 stops at turns -30, -15** | -30: turns -60..-15 |
| dad watch -> orange or white | 2 stops at turns -30, -15 | same |
| watch blue + teeth skin | 2 at -30..+45 | straight 2 at all turns |

## Options for the owner (worker does NOT pick a merge: RULES / CLAUDE.md "merge only with the owner's OK")
- **A (recommended):** dad's watch prints **Royal Blue** (#01387B, dark navy; reads near-black). Tilt **-45**, turn **-15**,
  **2 stops**, wide windows:
  - heads T1 skin | T2 orange -> white | T3 white -> black | T4 blue;
  - stop 1 at ~130 mm (window 126.5-134.2): T3 white -> black;
  - stop 2 at ~147 mm (window 142.8-150.7): T2 orange -> white;
  - (turn -10: windows 121.9-131.2 / 141.9-148.0, swaps T3 white -> black and T4 blue -> white).
- **B:** watch orange (like the boy's) or white: same plan as A.
- **C:** keep the black watch, print the watch Royal Blue and hand-paint it black: 275.5 mm2 of hand paint (strap + dial).
- **D:** keep every colour at tilt -60, turn 0, 2 stops with ~0.5 mm stop windows: fragile, needs a re-check on the
  final labels; supports nearer vertical.
- **E:** boy's teeth skin (no white teeth, against the art and RULES 4.3 teeth crescent): -45 turn +30, 2 stops.

## What the worker does meanwhile
Colours EVERY feature at full design (watch black by shape, teeth white crescent). The watch colour is a single label
swap at export; the plan is re-run on the final labels for the chosen option. Provisional export orientation = option
A (turn -15, tilt -45), until the owner answers.

## FINAL (owner chose option B, 2026-12-08: dad's watch ORANGE; teeth stay a white crescent)
Re-run on the exported mesh (`welded/whole.npz`, 1,261,464 faces (final 3MF after s9e/s9g: 1,261,848), after the six review fixes + the final ball / mouth / hairline passes): `final_plan.json`
(`plan_final.py welded/whole.npz final_plan.json -15`). Tilt **-45** about X, turn **-15** about Z (baked into the 3MF),
**2 stops**, 0.16 mm layers, plate height 185.3 mm:
- T1 Orange #F9A800: 0.0-142.5 (no swap)
- T2 Pure White #FFFFFF 2.4-126.2 -> **STOP 1 at 130.36 mm** (layer 815; window 126.52-134.20) -> Black #0E0E10 134.5-185.3
- T3 Royal Blue #01387B 23.2-140.8 -> **STOP 2 at 144.78 mm** (layer 905; window 141.08-148.47) -> Pure White 148.8-172.1
- T4 Apricot #E6BAA8 31.4-182.0 (no swap)
Turn scan at -45 on the same mesh: 2 stops for turns -35..-5 (windows widest at -15/-20), none at 0 / +5.
Hand-painting 0 mm2. Pauses are in the print notes (`models/parts_r1/football_dad_son-r1.print-notes.txt`); the READY
file with the M600s is made by `tilt_project.py` after the owner OK (check with `scripts/check_ready.py --expect`).
