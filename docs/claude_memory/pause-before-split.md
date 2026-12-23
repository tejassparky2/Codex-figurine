---
name: pause-before-split
description: "Owner rule 2026-12-05: NEVER split a model without asking; print couples/families as ONE PIECE exactly as Tripo made it (not even separate objects on one plate); find the pause plan by turning + tilting the whole piece"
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

**Owner, 2026-12-05 (follow-up):** "Why you split when pause can work we always work on pause right even for family of 3 only splitted family of 6 because there were 6 peoples". Pause and swap is the NORMAL way (family of 3 printed together with pauses); the family 70th was split only because it had 6 people. The couple was split by mistake: I applied the 2026-12-01 "split per person" rule without running the planner on the whole couple first.

**OWNER RULE, 2026-12-05 ~17:05 (strongest):** "no not like this the same way it come from tripo the same way we printed family of 3 why you spliting them even in same place please stop hallucinating"; "i mean oone piece like this not spilitted in plate please see how we manage couples and family before we never did splitting we only did it for family 6"; "But who said you to split never split before asking me".
- NEVER split a model (into parts, or into separate objects on one plate) without asking the owner first. Couples and
  the family of 3 were always printed as ONE PIECE, exactly as Tripo made it. Only the 6-person family was split.
- My mistake: I moved the groom 28 mm aside to get a 1-stop plan; the owner rejected it.
- When the whole piece has no plan at the default turn/tilt, scan turn about Z x tilt (`projects/couple_gown_sherwani/
  tools/orient_scan.py`) before proposing anything else. Couple r6 one piece: no plan at turn 0 for any tilt -60..+30
  (groom collar purple overlaps the eyes' white); turn 20 deg + tilt -45 = 1 stop (T3 purple -> white, window
  82.7-88.6 mm), both faces still pointing up (up-ness groom 0.49, bride 0.63).

**Owner, 2026-12-05 ~17:50 (final form of the rule):** "Splitting only for big models or impossible to print with pause models only after asking me". Split is allowed ONLY when (a) the model is big (like the
6-person family 70th) or (b) no pause plan exists at any turn/tilt, AND only after the owner says yes. Benchmark
split copies inside an agent worktree (never printed) are OK for comparing with historical per-part gates.

**2026-12-23, order 55 ("See for minimum split"):** I had sent a man in nine glued pieces without weighing it. Before any print file: make the colour-by-height table with every item in place, keep each item on the figure when a spool is free at its height (one more stop beats one more glue joint), print everything that stands on the base WITH the base (U1), and say why each loose piece must be loose. Lesson X43 in docs/LESSONS_ALL.md.
