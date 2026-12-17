---
name: pause-in-wake-hours
description: Pick each pause layer so its real clock time falls in the owner's awake hours (owner 2026-12-18); earliest layer only when that time is awake
metadata:
  type: feedback
---
Owner 2026-12-18 (three men, after I suggested always pausing right after the colour ends): "We will plan pause according to my wake and sleep cycle".

**Why:** a pause while he sleeps stops the printer for hours; where in the colour's window the pause sits is free to choose.

**How to apply:** every pause has a window (first layer after colour A ends .. last layer before colour B starts). With the planned start time, convert layers to clock times (`scripts/pause_time.py --start HH:MM`, real-time corrected) and choose a layer whose time is inside his awake hours; say the clock time + layer + colour out -> in. If no layer in the window lands awake, tell him before he starts and give the start time that makes it work. Known so far: up till ~4 AM, phone on Do Not Disturb until 9 AM (2026-12-18) He has no fixed cycle (2026-12-18: "Will plan accordingly"): for EACH print file ask when he will start it and when he is awake, then place the pauses. Related: [[pause-alarm-at-pause-time]], [[upright-or-tilted-report]].
