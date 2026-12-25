---
name: pause-in-wake-hours
description: "Every swap right after the old colour ends (owner 2026-12-26, coder: 83 layers = 1 h 25 too late at night); later only when he himself picks a clock time; check_ready.py FAILS a late swap"
metadata:
  type: feedback
---
**NEWEST, 2026-12-26 02:42** (photo of the coder's white shoe, swap at layer 176, white ended at 92): "See again you waited so many layers after white finished also to swap please don't do this atlest at night for sleep". Default = the EARLIEST layer: last use of the old colour + 1 to 4 layers. `scripts/qa/swap_window.py` + `check_ready.py` (FAIL over 6 layers, `--late 'why'` only for a time he chose). He told the same on the scarf lady's shoes. Say with every file when each swap comes and until when it can wait.

Older: owner 2026-12-18 (three men, after I suggested always pausing right after the colour ends): "We will plan pause according to my wake and sleep cycle".

**Why:** a pause while he sleeps stops the printer for hours; where in the colour's window the pause sits is free to choose.

**How to apply:** every pause has a window (first layer after colour A ends .. last layer before colour B starts). With the planned start time, convert layers to clock times (`scripts/pause_time.py --start HH:MM`, real-time corrected) and choose a layer whose time is inside his awake hours; say the clock time + layer + colour out -> in. If no layer in the window lands awake, tell him before he starts and give the start time that makes it work. Known so far: up till ~4 AM, phone on Do Not Disturb until 9 AM (2026-12-18) He has no fixed cycle (2026-12-18: "Will plan accordingly"): for EACH print file ask when he will start it and when he is awake, then place the pauses. Related: [[pause-alarm-at-pause-time]], [[upright-or-tilted-report]].
