---
name: reusable-scripts-first
description: "owner 2026-12-14 - no new per-model scripts unless strong need; improve the shared reusable tools (wrong_colour.py, auto_colour.py, glue_fit, pin_holes) and add each owner circle as a detector class"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-14T15:52:27.512Z
---

On 2026-12-14 the owner said: "Better then doing hours days let's make imprisonment and advance on reusable script and reusable leak wrong color detector making each model own script and lot of agent time didn't worked good". Then: "Perfect no new script unless strong need ... let's keep improving and advancing reusable scrips".

**Why:** per-model script chains (for example saint `work/s0..s9`, and the couple `cleanb/*`) plus long agent rounds cost hours and days, and the next model learned nothing from them.

**How to apply:**
- Every job calls the shared tools with JOB.yaml parameters:
  - `scripts/qa/wrong_colour.py` (the detector);
  - `scripts/auto/auto_colour.py` (texture -> palette);
  - `scripts/qa/glue_fit.py`, generalised for multi-part splits;
  - `scripts/f1/pin_holes.py` (connectors).
- When a shared tool falls short, extend that tool. Write new code only for a strong, stated need.
- Every fault the owner circles becomes a detector class plus a calibration case (before/after truth) in `wrong_colour.py`, so it is caught on future models.
- Agent briefs must say "extend the shared tool, no private copy".

Related: [[simple-3-step-default]], [[apply-proven-methods-by-default]], [[auto-check-before-sending]], [[time-box-workers]].
