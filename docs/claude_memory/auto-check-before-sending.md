---
name: auto-check-before-sending
description: "Owner goal 2026-12-02 - GLB + 2D art in, leak-free colouring out in 1-2 tries; the system finds leaks itself (scripts/autocheck.py) before anything is sent, the owner should not have to circle"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-01T23:09:59.420Z
---

Owner (2026-12-02, family 70th round 13, after 20 more circles): "the ultimate goal is: I give the Tripo texture GLB +
2D front art (all 4 sides later) and the system colours every edge perfectly without a single colour leak, following
the art's colours and the geometry, so I print in 1-2 tries. Any tool, language, open-source software or method." And:
"there are still many colour leaks in the render you sent; I want you to auto check all and fix it, want no leaks."

Owner, 2026-12-02 04:25: "I want to focus on the business side and leave 3D model colouring to you completely, without any manual colouring." The system must identify every body part and every dress part, colour each one right, and check all edges A to Z (leaks, uncoloured edges, wrong-coloured parts, jagged lines, every dimension). Semantic parts: scripts/semantic_parts.py (Fable, in progress).

**Why:** every round so far ended with the owner circling 15-20 spots; he wants the checking automated, not delegated
to him.

Owner, 2026-12-02 04:39, after round 14: "See, even after hours, how many leaks for a single model." Fourteen rounds of
spot-patching texture-derived boundaries kept producing new circles. No render goes to the owner again until:
- every earlier circle passes a close-up review (all rounds);
- every person has been checked from all angles;
- features are traced from the sculpt (teeth inside lips, mirrored eyes and brows, lash line on the lid edge).

**How to apply:**
- Before sending any colour render, run `scripts/autocheck.py` on all six views (0, ±40, ±90, 180) to MEASURE.
  Never use `--fix`: it does not converge (family 2494 -> 4297 findings, hiker islands 19 -> 518). Fix in 3D with
  `regularize_labels.smooth_mm` / `despeck`, designed features protected.
- Also run the recall test against the previous owner circles (`--fixtures circles.json --round-filter N`).
- Look at close-up crops of every finding class yourself.
- `scripts/regularize_labels.py smooth_mm` (3D ball majority, isotropic in mm) smooths texture-derived boundaries
  (hairlines, sideburns, teeth). Run it per zone/pair with designed features protected: drawn eyes, glasses frames,
  buttons, buckle, brow bands.
- Do not use its graph-diffusion `regularize()` on contour-split or plane-cut edges (stripes, highlights): it made
  them wavy and 7 passing fixtures regressed.

Owner, 2026-12-03 (couple gown + sherwani, 9 circles on the first render): "There are still so many color leaks our auto
check guard didn't run? Apply the same as worked for 6 of family one", then "I already said you save it when it worked
so we apply what worked for other models". The couple was coloured from scratch and never auto-checked: the family-6
fixes lived only as that job's scripts.
- **What worked is a shared step now:** `scripts/colour_cleanup.py in.npz out.npz --config cleanup.json --person
  person.npy [--rgb printable.npz] --check palette.json` (moves, crease cuts, smooth_mm zones, specks; every model
  number in the job's `cleanup.json`; `--check` runs autocheck on the result). Start each new job's cleanup.json
  from the last job's (couple: `projects/couple_gown_sherwani/color/cleanup.json`).
- **The guard is in the gate:** `fig.py gate ... --npz` runs autocheck on every part and FAILS on island / contact /
  strand findings >= 0.5 mm2 (JOB.yaml `checks.autocheck_fail_mm2`); without --npz the gate fails "autocheck not run".
- When something works on one model, make it a shared script with a job config the same day, never leave it as job
  code only.

Related: [[measure-colour-rounds]], [[fable-improves-opus-runs]], [[keep-improving-coloring]].
