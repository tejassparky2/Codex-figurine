---
name: figurine-split
description: Flat soles, per-person parts, the paint_color export with its pause plan, and the base - the end of a figurine job (soles -> parts -> export -> gate -> preview -> base). Use when a coloured model has several people, needs more colours than the printer's 4 heads, must be glued on a base, or when asked to split a figurine into parts for printing. Not a colouring tool.
---

# Soles, parts, export, base (the end of a job)

Rules: **`docs/RULES.md`** sections 4.1, 5 and 6. Measurements and limits: `pipeline/README.md` Step 9.
Place in the default order:
`JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks ->`
**`soles -> parts -> export -> gate -> preview -> base`**.
The model is fully coloured before this starts (see `figurine-colorize`). Nothing here repaints: every face
keeps its label through every cut (`parent`, `l` and all per-face arrays are carried).

`PY=C:\Users\tejas\.venvs\e3d\Scripts\python.exe`. Tests: `$PY scripts/selftest_build.py` (49 cases).

```sh
J=projects/<job>
# one figure: plane-cut the bottom (at most 1.5 mm) until 80 % of the footprint touches
$PY scripts/fig.py soles  $J/JOB.yaml whole/final.npz whole/final_flat.npz
# several people: cut soles, one closed part per JOB.yaml `people` entry, glue membranes, clean, check
$PY scripts/fig.py parts  $J/JOB.yaml whole/final.npz parts/ --person person.npy --soles
# per part: 4-head plan at the print tilt, else upright, else exit 2 with the colliding colours and the options
$PY scripts/fig.py export $J/JOB.yaml $J/models/parts/ parts/*.npz [--names skin,black,...] [--slice] [--gate-args=--base]
# the gate on the exported files, one exit code
$PY scripts/fig.py gate   $J/JOB.yaml $J/models/parts/*.3mf --npz parts/*.npz --slice
$PY scripts/verify_3mf.py <each delivered .3mf>
# previews of the EXPORTED files (keep the .placement.json / .finish.npy sidecars next to them while checking)
$PY scripts/preview_sheets.py $J/models/parts/*.3mf -o $J/renders/ --measure $J/intake/measure.json
# wedge base + plaque from the parts' own footprint; JOB.yaml `base:` holds text lines, sizes, flat_top, heart
$PY scripts/fig.py base   $J/JOB.yaml $J/base/ --figure parts/*.npz --render
```
`person.npy` (one person index per face of the whole model) is still made by the job's own people segmentation;
`intake.py` gives a head box and a seed per person as the starting point. Tripo mesh segmentation is allowed when
ours is poor (40 credits, needs the owner's approval; RULES 5.6).

## What each step refuses (exit 1)

| Step | Fails on |
|---|---|
| soles | under 80 % contact at the deepest allowed cut (RULES 5.7) |
| parts | open edges, extra bodies, duplicate faces, non-manifold or degenerate triangles after a slicer weld, glue vertices outside the solid, more than three people meeting at one seam |
| export | a pause gap under 0.5 mm, a swap clash, `print_gate` |
| base | open or multi-body mesh, a glyph the font lacks, a letter stroke under 0.45 mm, an unknown setting |

`export` exit 2 means **no 4-head plan in either orientation**. It prints the colliding colours, their areas and
the owner's options. Do not work around it: take it to the owner.

## Owner rules for this stage

- **Zero hand-painting** (RULES 4.1). Order of remedies: (1) pause swaps at the print tilt, on the whole
  piece; (2) re-plan the turn / tilt of the whole piece; (3) only then ASK the owner (split or merge into a shelf
  colour, never without his OK). Paint only what is left and state its
  area in mm2 in the print notes.
- **Print tilted face-up**, about -45 deg about X, ONLY when the tilted print needs 0-2 stops, else straight (5.1-5.2a;
  detect the angle from his G-code when he sends one). Every pause
  and head plan is computed at the tilted Z. Count colours at every height with a 0.3 mm margin: more than 4 at
  one height means no plan at that tilt; name the colliding colours and offer merge / smaller tilt / upright
  (CLAUDE.md "Print orientation"; RULES 5.1-5.5).
- **If the tilt makes the pause plan impossible, print upright** and say so in the print notes (5.2).
- **Several people: ONE PIECE exactly as Tripo made it; NEVER split without asking the owner** (5.6, owner
  2026-12-05: "never split before asking me"). Find the pause plan on the whole piece (turn about Z x tilt scan:
  `projects/couple_gown_sherwani/tools/orient_scan.py`). Split only for big models (the 6-person family) or when no
  pause plan exists, and only after the owner says yes.
- **Glue joints go BEHIND** (5.14, owner 2026-12-06: "from next please hide glue parts behind it should not look in
  front"): every cut seam on the back of an arm/shoulder or behind a person, never seen from the front or 3/4 views.
  Mark each seam on the front / 3/4 / back turnaround before the owner approves. Family 70th failed this: mom's wrist,
  grandma's cuff and dad's shoulder seams all show from the front.
- **Layers 0.16 mm for the whole print** (5.13); tilted files get a support enforcer on the base (5.12):
  `tilt_project.py` does both; `scripts/check_ready.py` on every READY file before sending.
- **Flat soles**: curved soles print on supports and will not glue (5.7).
- **Base: text only**; a heart or ornament only when asked (5.8).
- **paint_color only** (5.9). During a pause any head can be unloaded and loaded (5.10).
- Print notes always state the tilt angle and the pause heights for that tilt (6.3).

## Fragile parts gate: glasses, fingers, staffs, strands (owner, 2026-12-02)

Owner: "add the gate for checking object like glasses or anything so thin which could break while removing
support or shipping, so the gate should find and make it strong". Three glasses prints broke or failed
(v11 at support removal, the v3 separate pair, and the v4 pair as spaghetti on the A1). **Read
`docs/FRAGILE_PARTS.md` first**: what worked, what failed, the numbers and the thresholds.

- Run after `export`, at the real print tilt, WITH supports: the slicer's real support touches are mapped back onto
  the part, and every touch on a thin feature must land on material joined to the body.
- Pass: centre line joined >= 70 %, free span <= 13 mm, free section >= 1.9 mm² median, 0 support touches inside a
  ring (lens), >= 95 % of frame touches on joined material, lens-top bridges <= 12 mm.
- Fix glasses that are part of the figurine: widen, then join hidden in frame colour (arms to the head, upper rims to
  the brow line, lower rims to the cheeks, never the outer ends), then a lintel under each upper rim plus support
  blockers on the lens tops. Never skin-coloured fins (curtains). Re-check renders from the front, below, above, 3/4.
- Gate (ready): `$PY scripts/fig.py gate $J/JOB.yaml $J/models/parts/*.3mf --fragile --slice`, or per part
  `$PY scripts/fragile_gate.py part.3mf -o out/ --slice --frame-labels 1 [--box ...]` (exit 1 = FAIL,
  `fragile.png` circles each failing feature). Tests: `$PY scripts/selftest_fragile.py` (29). Brow-gap option: `fragile_fix.py --front-hidden` (keeps the skin gap between brow and rim from the front; weaker upper rims; see FRAGILE_PARTS).
- Fix: `scripts/fragile_fix.py` is **EXPERIMENTAL**: it can merge the eyebrows into the rim with black, visible from
  the front. Show the owner before/after renders and get an OK before shipping its output.
- Handoff: say whether the fragile gate ran with supports, and its numbers per part.

## Choosing a split (still true, measured on earlier jobs)

- A split only pays if a PART drops to the head count. Build the parts and read `fig.py plan` / the export plan
  before promising it. When a colour is spread over the whole figure, the answer is a pause swap or a merge.
- Do not reach for a horizontal cut plane to save a colour: on one model every plane left 5 colours on one side,
  because the hair hung to waist height. Split by person or by object.
- Paint codes are slot indices, not colours. Never guess a colour from face-area ranks; read `filament_colour`
  from the file's `Metadata/project_settings.config`. `pipeline/model.py` does this for every check tool.
- Never write to the owner's or client's painted file. Work on a copy.

## Handoff additions

Per part: W x D x H, bodies (must be 1), open edges (0), soles contact %, head -> spool list with hexes, pauses
(height at the print orientation and layer), hand-paint mm2 (target 0), which gate checks ran and which warnings
were accepted, and whether the file was opened in Snapmaker Orca. State where glue faces are.

## Old path (retired 2026-12-02, kept runnable)

`split_painted_3mf.py` (Tripo segmentation + `quick_cap`, 40 + 30 credits) and `colorgroup_to_painted.py` are in
`scripts/legacy/` with stubs at their old paths. Facts worth keeping if that route is ever paid for again:
close segmented parts with `quick_cap`, never `ai_completion` (EXP-018) and never PyMeshFix on small parts
(it deleted 8,371 faces of a 66k torso); Tripo returns parts in a unit box, so map back with ONE global affine and
read the match error, which must be 0.000 mm (`scripts/align.py`).
