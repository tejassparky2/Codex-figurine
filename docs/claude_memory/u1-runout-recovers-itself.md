---
name: u1-runout-recovers-itself
description: "U1 'filament runout' stops of about 95 s are fed again by the printer itself; never tell the owner to go to the printer unless it still stands after 5 min"
metadata:
  type: feedback
---
The U1 sometimes reports "eN_filament runout" although the spool is full, feeds the same filament again ("auto replenish T3 -> T3") and goes on by itself after about 95 s. Seen 5 times on 22-24 Dec 2026, on heads 1, 3 and 4.

Owner 2026-12-24, after I told him the printer was waiting for him: "Run out?? U1 running normally".

**Why:** I reported a stop within a minute, called it a runout, and earlier said he had continued it. Both were guesses.

**How to apply:** report such a stop only when it still stands after 5 min; look at the printer again right before writing. Who continued a print is in moonraker.log: "Requesting job resume" = a person pressed it, only "auto replenish" = the printer. Related: [[check-facts-before-stating]], [[pause-alarm-at-pause-time]].
