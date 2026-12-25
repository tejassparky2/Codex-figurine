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

**Within 3 minutes** (owner 2026-12-17: "Well make that 10 minutes estimate to 3 minutes", after the saint's pause came 23:15, not 23:25):
never give the slicer's minutes. `scripts/pause_time.py plate_1.gcode --at LAYER HH:MM` (layer on the printer screen + clock; best 1-3 h
before the pause), or `--start HH:MM`; website `h` = its corrected hours (check_ready prints it). Never use the screen's "Remaining"
(27 min wrong). Measured on 1 print so far: after every pause he reports, add a row to `docs/pause_times_real.json`.

2026-12-18: alarm rang 9 min early (boy at layer 205 instead of 219). Times from the START now use `pause_time.from_start` = slicer minutes + 5 min start-up, never shortened (the saint gain only applies from a mid-print layer + clock, `--at`).

2026-12-19 (owner, corrected): "alarm keeps checking 15 minutes before for any pause changes happened for example the head 3 case so it ring an only pause time". The alarm app sets itself from the website when he starts a print, re-checks the printer from 15 min before each pause (delays such as head-3 pick retries), and RINGS ONLY AT THE PAUSE TIME. So the website pause data (layer, colours, h from check_ready) must be right when the file is sent.
Polling (owner 2026-12-19, his choice to save battery): the app checks the website every ~15 min, and every minute only in the 15 min before a pause or the finish. So "nothing printing" right after a start is normal for up to 15 min; not a bug.

**2026-12-24:** the owner turns the phone's internet OFF to sleep, so every pause and the finish must already be on the phone and ring without it; the alarm app must also ring through Do Not Disturb (owner: "Dnd should be bypassed"). Print alarm 3.18 does both (`tools/print_alarm_app/README.md`). Before he sleeps: tell him to open Print alarm once after the print starts, until the pauses show.

**Owner 2026-12-26 03:40: "I want it to just run on swap pause finish not on print error or anything".** Print alarm 3.22+: only planned swaps and the end of a print ring; no errors, no runout, no website warning at alarm volume. Do not add other rings.
