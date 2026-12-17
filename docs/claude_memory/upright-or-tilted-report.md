---
name: upright-or-tilted-report
description: Before EVERY print file, slice the model upright AND tilted and report both times + where supports touch the face (owner 2026-12-18)
metadata:
  type: feedback
---

Owner 2026-12-18: "Printing 3 men upstraight saves time? Always check upstairs or tilted and report me".

**Why:** tilt costs about an hour; he wants to choose with numbers, not by habit.

**How to apply:** `python scripts/qa/up_or_tilt.py JOB.yaml MODEL.npz OUT [--tilted existing plate_1.gcode]` -> real hours, stops, grams, mm2 of support on the faces, pink picture. Give him the table in one or two lines + my pick. First result: three men upright 16 h 10 vs tilted 17 h 15, but upright supports touch noses, two eyebrows, hairline and chins (tilted: 0 on the faces) -> tilted. Also ask/know when he sleeps: move a pause inside its free window (`projects/birthday_dad_three_men/ready/move_pause.py`) so it comes while he is awake (he is often up till 4 AM). Related: [[print-tilt-face-up]], [[pause-alarm-at-pause-time]].

**Owner's choice 2026-12-18** ("No i think tilted better bust bust upright of previous model printed well"): full figures = TILTED; busts = UPRIGHT is fine (his earlier upright bust printed clean). Still slice both and report. He said no to a support-settings test piece: do not offer it again; keep the current support settings.
