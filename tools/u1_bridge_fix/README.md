# U1 bridge fix: the alarm runs late (owner 2026-12-23 "Na but Alaram always runs late")

The bridge itself lives in the website repo (`tools/u1-bridge/u1_bridge.py`), running on the PC. State: PATCH READY AND TESTED, NOT PUT IN; waits for the owner's yes
(copy the patched file in, restart the bridge, commit it in the website repo).

Real pauses (printer's own `klippylogs/klippy.log*`, UTC, +5:30) against the bridge's log:

| pause | really stopped | bridge knew | he pressed resume |
|---|---|---|---|
| girl 162 | 21 Dec 19:35:55 | 19:35:54 | 19:40:47 |
| dad 304 | 22 Dec 02:57:59 | 02:59:02 | 03:04:00 |
| camera man 372 | 22 Dec 13:22:29 | never | 13:25:02 |
| camera man 517 | 22 Dec 15:40:54 | 15:42:17 | 15:44:59 |
| mom 125 | 22 Dec 20:27:07 | never (file name) | 20:29:56 |
| mom 360 | 22 Dec 23:47:12 | never (file name) | 23:50:08 |

Causes:
1. The bridge's live connection dies without a word; the old code never notices and falls back to one look every 5 minutes.
2. The time left is counted at slicer speed; the U1 is ~3-5 % faster, so a time given hours ahead is late (Krishna: 16:01 planned, ~15:30 real).
3. A file named `f4-mom2_wifi_8h8m.gcode` matches no website piece (the bridge needs `<print name>_PLA_<time>.gcode`): no live times at all.

Patch: silence for 45 s = connect again (20 s, not 5 min); time left at the print's own measured speed; in the last 15 min before a pause or the end a
look every minute and at every new layer. `sim_ring_time.py PATCHED.py` (400 made-up pauses, the app's own ring rules, phone reading the site every minute):
old middle +1.0 min, up to 3.4 late; new middle 0.0, all within 0.9 min. `test_silent_connection.py FILE.py`: old does not notice, new does.
Not covered: a phone that blocks the app in the background, a PC that is off, the A1 (no live data).
