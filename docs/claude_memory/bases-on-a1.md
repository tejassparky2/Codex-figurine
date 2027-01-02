---
name: bases-on-a1
description: Printer split - bases AND any small part with few or no colour changes on the Bambu A1, coloured figurines on the Snapmaker U1 (owner 2026-12-06, 2026-12-17)
metadata:
  type: feedback
---

Bases (plinths, name plaques) always go to the **Bambu Lab A1**; figurines always go to the **Snapmaker U1**.

**Why:** owner 2026-12-06: "bases always goes to bmabu lab A1 and figurine U1" (after I sent the family base as a U1 file).

**How to apply:** deliver every base as a Bambu A1 project 3MF: `scripts/slice_cli.py base.3mf -o out --slicer-exe "C:/Program Files/Bambu Studio/bambu-studio.exe" --machine "Bambu Lab A1 0.4 nozzle" --process "0.20mm Standard @BBL A1" --filament "Generic PLA @BBL A1" --filaments N --set "machine.curr_bed_type=Textured PEI Plate" --set process.wall_loops=3 --set process.sparse_infill_density=10% --set process.sparse_infill_pattern=crosshatch`, then set `filament_colour` per slot in the exported project (one filament.json gives every slot the same colour), re-slice it with bambu-studio on its own settings and require an empty `warning_message` ([[check-in-bambu-before-sending]]). Example: projects/family_70th_birthday/base/out/Family70-base-A1.3mf. Figurine READY files stay U1 ([[print-tilt-face-up]]).

Base print settings (owner 2026-12-07, Bambu screenshot): **0.20 mm layers (0.20mm Standard @BBL A1), 3 walls, sparse infill 10 %, Cross Hatch** (0.20 confirmed 2026-12-07; figurines stay 0.16) (Bambu key `crosshatch`). Plain bases (no text) are 10 mm tall, not the 22 mm plaque height.

**Owner 2026-12-17: "Saint pot goes on A1 anything with little and no color changes goes to A1".** So single-colour or nearly single-colour parts (pot, stands, props) are made as A1 files from the start; the U1 is only for pieces with many colour changes. Tool: `scripts/a1_base_project.py in.3mf out.3mf WORK HEX enable_support=1 layer_height=0.16 ...` (saint pot: 22 min, warning empty).

**Owner 2026-12-18: coloured figurines go to the A1 ONLY when there are many orders and shipping is close, and then only the pieces with the FEWEST colour changes** ("what has less colors change only that for a1 when only many orders and shipping nearby"). The A1 has one nozzle: time ≈ U1 time + ~1.3 min per colour change, plus ~0.3 g of purge per change. Measured: boy 873 changes 7.3 h -> 25.8 h; three men 1500 changes 17.2 h -> 54.7 h; couple bust groom 448 changes 8.0 h -> 19.9 h (sent to the A1 for the Dec 21 rush). Make the file with `scripts/a1_base_project.py` using the U1 file's own settings; Bambu calls Orca's "organic" support style **"tree_organic"** ("organic" silently became "default"). Run fragile_gate + support_touch on the A1 slice (convert "; FEATURE: " -> ";TYPE:" and "; Z_HEIGHT: " -> ";Z:"). Website piece -> printer A1, printName null.

**Owner 2026-12-22: "I said single color print goes to a1 not u1"** (I had made the family-of-4 boy's arm, one colour, as a U1 file). Count the colours of every loose part BEFORE choosing the printer: 1 colour = A1, always. Example: `projects/family_four_heart/ready/a1_arm.py` (30 min, two copies).

**2026-12-22: the groom printed on the A1 came out rough** (owner photos: "for some reason a1 made bad finish on this man print"): frayed glasses, dots at the eyes, balls under the nose; the bride from the U1 is clean. Faces with eyes or glasses go on the U1, also in a rush; the A1 gets bases and parts with few or no colour changes. Causes + fix: docs/LESSONS_ALL.md X24, check with scripts/qa/finish_check.py.

**Owner 2027-01-02:** small silver + black plate (golf sticks, car badge): first "We should print that small plate in a1 rather then u1?", then, told 2 h 43 on the A1 against 1 h on the U1: **"it's triple the time and nothing to lose if it goes on u1 so let's keep it for u1 only"**. So: slice BOTH before answering; a small 2-colour plate goes to the A1 only when it is not more than about twice as slow (about 1.9 min per colour change). Test: `right-printer` in `scripts/owner_rules.py`.
