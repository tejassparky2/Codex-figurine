---
name: slice-only-after-approval
description: Fix rounds show renders only; ASK the owner before building any READY file; export, gate and ONE slice only after his OK (owner 2026-12-08)
metadata:
  type: feedback
---

Owner, 2026-12-08 (football_dad_son, after "45-60 minutes only to fix 3-4 things but why" and "Our previous pipeline
was quick it was doing full model in 20 minutes"): "do slice only at last when i approve" and "don't do full only after
I approve slice".

**Why:** each Orca slice of a 1.2 M-face model costs 2-6 min and the full gate several more; repeating them after every
small fix made a 3-4 item round take 45-60 min.

**How to apply:**
- Fix rounds end with close-up renders (grey clay vs colour, next to the art) of the npz. No export, no gate, no
  verify, no slice.
- After the owner's OK: export -> gate (no --slice) + verify -> READY (tilt_project) -> ONE slice: check_ready.
- ALWAYS ASK before building a READY / print file, even right after a fix he asked for (owner 2026-12-08, after
  I started a READY build following the teeth fix: "Always ask me before going for print ready file"). Show the
  renders, ask "build the READY file?", wait for a yes.
- Briefs and worker messages say this explicitly. PROVEN_METHODS T5.
Related: [[quality-first-then-speed]], [[apply-proven-methods-by-default]].
