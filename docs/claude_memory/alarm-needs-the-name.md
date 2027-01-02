---
name: alarm-needs-the-name
description: After EVERY start on the U1 run scripts/alarm_check.py; the website rings his phone only when the piece's printName equals the G-code name on the printer (2027-01-02, no alarm for the 15 cm father)
metadata:
  type: feedback
---
Owner 2 Jan 2027, screenshot "No swaps coming": "Why no Alarams". I had copied the G-code to the U1 as `Family-1-Father-Older-Boy-15cm-v4.gcode`; the website piece was called `Family-1-Father-Older-Boy`; the bridge's reports got 404 without a log line, so his pause at 14:31 rang nowhere.

**Why:** the bridge takes the text before `_PLA_` (else the whole file name) and the website must know exactly that name.
**How to apply:** `send_u1.py LOCAL NAME JOB/PIECE` sets the name at the copy; after every start `python scripts/alarm_check.py` must say ALARM OK (`--fix` repairs a lost start). Parts without a website piece (small plates) need one, else no finish alarm. Related: [[pause-alarm-at-pause-time]], [[mark-prints-on-website]].
