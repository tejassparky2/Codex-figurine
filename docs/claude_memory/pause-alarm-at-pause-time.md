---
name: pause-alarm-at-pause-time
description: Pause = exact time + colour out -> colour in; never early, never a toolhead number
metadata:
  type: feedback
---

Give pause alarms AT the pause time, not ahead of it (owner 2026-12-17: "Don't say me ahead of pause time just at pause time"). Same for the website print page and the Telegram print bot: one message at the pause, one at the finish.

NEVER name a toolhead in a pause (owner 2026-12-17: "I don't want tool head to be in pause like toolhead 3 toolhead 4 because i don't follow that i will map colors to right toolhead when sending print in slicer so i don't want it in website nor alaram").

**Why:** he sets the alarm on his phone himself, and maps colours to heads in the slicer when he sends the print, so our head numbers are wrong for him.
**How to apply:** "11:25 PM: Red out, Black in (layer 397)". No "10 min before", no "head 3" / "T3", in chat, website, alarm, bot and print notes. See [[open-print-file-from-website]].
