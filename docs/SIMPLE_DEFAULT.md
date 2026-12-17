# The simple 3-step default (owner 2026-12-14: "Yes")

**Pixar jobs: use `docs/QUICK_PIXAR_RECIPE.md`** (owner 2026-12-17: "today's colors were quick and good"; first pictures in 22-37 min). Start with `scripts/quick_start.py`.

Why: the couple green saree took days and was still "not perfect nor good". Owner: "we need to try other ways may be
we just doing over complicated overdoing which takes days". The fast jobs were the teal bust (the owner painted it
himself in Orca: "came out quick and good") and white tee + jeans (designed eyes, OK in 1-2 rounds).
The days went into three things:
- reinventing faces on every new model instead of reusing accepted scripts;
- chasing sub-nozzle faults;
- checkers that never checked the design.

**Target: a couple in ~3-4 h of work plus ONE owner round.** This caps the effort; `PROVEN_METHODS.md` still says
HOW each feature is done.

## 1. Body: one pass
- Tripo texture -> filament colours in one pass (the job colour step, palette snap to the JOB.yaml spools).
- Then ONE `scripts/colour_cleanup.py` + `scripts/autocheck.py` (report only).
- Clothes are plain with borders (RULES 3.2), so this is enough. No per-edge redesign rounds on clothes.

## 2. Face: one pass with the FIXED proven scripts (no new methods, no outside brainstorms)
| feature | semi-realistic | Pixar |
|---|---|---|
| eyes | `color_v8/port_r1g/pg1_design.py` (+ pg2, pg3): iris 0.45 W, 17 % under the upper lid, lash 0.40-0.50 | `projects/white_tee_jeans/color/tools/design_fig.py` (RULES 4.9) |
| brows | `color_v8/port_r1j` j1 -> j2 -> j3 (clay pad, crease watershed, csmooth) | same |
| hairline / temples | `port_r1j/k7_crease_fix.py` | same |
| lips, teeth | RULES 4.3 (lips skin, one teeth crescent) | same |
| bindi | `color_v8/q3_bindi.py`, shape and size from the photo | same |
| glasses | S1 in PROVEN_METHODS (deepen_frame + fuse + lens blockers), once | same |

All paths in the table are under `projects/couple_green_saree/` unless they start with `projects/`.
- `scripts/qa/eye_rules.py` must PASS before the owner sees anything.
- `scripts/clay_check.py` must PASS too.

## 3. One render set, then the print files
- Send one render set: lit filament colours, a 4-side turnaround, and face close-ups at 0 / +-35.
- After the owner's OK, build the READY files:
  - glue fit (`scripts/qa/glue_fit.py`) and the fragile check, once each, BEFORE READY;
  - then `check_ready`.
- Small leftovers the owner circles: he brushes them in Orca in minutes (owner agreed 2026-12-14).
- We fix only what is large or repeated.

## What we stop doing
- Fixing anything a 0.4 mm nozzle / 0.16 mm layer will not print (memory print-resolution-is-the-bar).
- New tracing methods on every model.
- 8-angle edge sweeps on every round. One sweep, before the single owner round.
- More than one round of our own before the owner sees renders.
