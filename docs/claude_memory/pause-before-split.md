---
name: pause-before-split
description: "Owner rule 2026-12-05: if a pause/swap plan exists, print the whole model / all people together with pauses; split into separate prints only when no plan exists"
metadata:
  type: feedback
---

Owner, 2026-12-05: "If pause possible please always go for pause and swap before split". Asked after "in couple why bride and groom are seperate they cant print together?"
and "but cant it be printed with pause and swap?".

**Why:** I had answered "5 colours, 4 heads, so split" without running the planner; at -45 deg the couple needs only
1 stop together (head 3 purple up to 75.2 mm, white from 90.7 mm). The owner prefers one print with a swap over
separate prints.

**How to apply:** for every multi-person or multi-part job, FIRST run `pause_plan.assign_heads_min_pauses` +
`count_stops` on everything together on one plate at the print tilt (colours merged by hex; a colour that a pause
already shares with another slot, like the groom's white eyes on the gold slot above the pause, must be counted as
its real colour). If it fits within the stop rule (tilted 0-2 stops, else straight: [[print-tilt-face-up]]), print
together. Split only when no plan exists. Never answer "can't" from a colour count alone: run the planner.
Related: [[minimize-hand-painting]].
