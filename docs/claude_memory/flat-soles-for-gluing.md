---
name: flat-soles-for-gluing
description: Figurines glued to a base need flat soles; curved soles print on supports and won't glue (army-doctor couple, 2026-11-30)
metadata:
  type: feedback
---

On 2026-11-30 the owner could not glue the upright army-doctor couple (v7, 150 mm) to its base. He blamed "hard support and uneven down side". Even after removing all the support, it still would not glue.

Measured from `base/fit.json`: only 306 mm² of the soles is within 0.6 mm of the floor, against 546 mm² at 1.5 mm. The rest of the sole curves up, so it printed on supports. Once the supports came off, the figure rocked on a few points, and glue on glossy PLA had almost no contact.

**Why:** a 1 mm locating pocket cannot make up for curved soles plus support scars.

**How to apply:**
- Before exporting any figurine that goes on a base, plane-cut the bottom 1–1.5 mm so every sole is flat, and check that the flat contact is at least about 80% of the 1.5 mm footprint.
- For finished prints, tell the owner:
  - sand the soles flat on sandpaper laid on a tile, using a marker to check that all of each sole is sanded;
  - use super glue gel (owner 2026-12-22: always super glue or gel, NEVER epoxy);
  - add 1.75 mm filament pins for strength.
- A base pocket of 2.5–3 mm cut from the 4 mm foot outline (feet4) gives side grip.

See [[verify-before-declaring-done]] and [[print-tilt-face-up]].

**Update 2026-12-19 (owner photo of printed black shoes with heel blocks):** "Fron now on don't make shoes like this let shoe be flat which helps to glue well not up down like this". The plane cut alone leaves Tripo's heel block + arch gap. From now on every shoe = ONE flat sole: fill the arch down to the floor inside the shoe outline, then cut (RULES 5.7b).  Never tell him to sand ([[split-family6-way]]).

**Update 2026-12-23 (photo of the family of 4 soles, mom circled):** "Again always make shoes like flat to glue not heals or 2 size". Mom was printed AFTER the 19 Dec rule with only 29 of 161 mm2 of one shoe on the floor, because the rule was written down but not in any tool. Now `fig.py soles` fills arch, heel step and hollow heel by default (`pipeline/solecut.py flat_soles`), and `check_ready.py` fails an uneven shoe (`scripts/qa/sole_flat.py FILE.3mf --png`). Run it on every waiting figure, also ones approved earlier.

**Update 2026-12-24 (Krishna would not stick, no activator left):** "For next please make sure all gluing botton are flat to perfectly glue". Not only shoes: seats, knees, every glued bottom. Krishna had 3319 of 5627 mm2 touching. `flat_soles(hang=100)` brings a floating seat down, `sole_flat.py` / `check_ready.py` fail anything uneven, base place 0.4 mm wider than the figure (was 0.8, he could slide).

**Update 2026-12-25 (rule for every job):** for solo, couples and families "always i want both shoes and everything should be same level which touches and glues base unless the design don't support it". Tilted in the slicer the front feet look as if they hang: show him a picture of the figure standing on its base with the file. `sole_flat.py` now counts the bottoms on the floor and `check_ready.py` fails a hanging shoe; a pose that needs it (crossed legs, kick) passes only with `--soles 'why'` and he is told.
