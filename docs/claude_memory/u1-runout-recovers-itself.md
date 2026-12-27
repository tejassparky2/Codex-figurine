---
name: u1-runout-recovers-itself
description: "After a swap the U1 loads the new spool only when that head is picked next, and calls it 'filament runout' (~95 s, goes on by itself); never tell the owner to push the new colour through, nor to go to the printer unless it still stands after 5 min"
metadata:
  type: feedback
---
The U1 sometimes reports "eN_filament runout" although the spool is full, feeds the same filament again ("auto replenish T3 -> T3") and goes on by itself after about 95 s. Seen 5 times on 22-24 Dec 2026, on heads 1, 3 and 4.

Owner 2026-12-24, after I told him the printer was waiting for him: "Run out?? U1 running normally".

**Why:** I reported a stop within a minute, called it a runout, and earlier said he had continued it. Both were guesses.

**How to apply:** report such a stop only when it still stands after 5 min; look at the printer again right before writing. Who continued a print is in moonraker.log: "Requesting job resume" = a person pressed it, only "auto replenish" = the printer. Related: [[check-facts-before-stating]], [[pause-alarm-at-pause-time]].

**Cause, found in the printer's log on 2026-12-25 (the owner said it first):** in a swap stop the U1 only pushes the OLD spool out. "Continue" loads only the head that was printing when it stopped, so the new spool waits in the feeder ("preload_finish"). When that head is picked next, 0.5 mm of missing filament makes the message "eN_filament runout", the printer loads and flushes the new spool (~95 s) and prints on. 25 Dec: swap 12:31, first use 12:41:00, printing 12:42:33.

**At a swap tell him:** old out, new into the feeder until it grips, press continue; then name the layer and time of the FIRST use of the new colour (count the tool in the G-code) as the moment the message comes, "leave it, it goes on by itself". Never "wait until the new colour comes out clean".

**When it does NOT recover (27 Dec 2026, coder's books, Pink):** after Resume the U1 heated to 250 and pushed for 5 min 20, then "Resumes error! extruder[3]: state: load_extruding, error: move_extrude"; Resume only starts the same 5 minutes again (tried twice). A good load takes about 95 s: after 3 min without going on, tell him to stop pressing Resume, unload by hand, cut the chewed tip, load from the Filament screen and look whether plastic comes out of the nozzle; nothing comes = nozzle blocked. [[check-facts-before-stating]]
