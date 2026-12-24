# U1 bridge fix: the alarm runs late (owner 2026-12-23 "Na but Alaram always runs late")

The bridge itself lives in the website repo (`tools/u1-bridge/u1_bridge.py`), running on the PC. State: LIVE since 2026-12-23 13:34 (owner "Yes")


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

## No alarm when Muffin finished (owner 2026-12-24 "why no alarm rang after muffin finish")

Facts: the U1 finished 05:48:47, the bridge told the website 05:48:50 (piece marked printed). The bridge's last word before that, 05:48:36, said "finish = now".
Hole: the slicer counts whole minutes, so for the last ~0-1 min of a print the bridge sends a finish time that is already past while the print still runs. If the
phone looks in that moment, the app drops the finish alarm (its time is over) and looks again only 15 min later (30 min in battery saving); the website shows
"finished" for 15 min only. `FinishSim.java` (the app's own classes, 2000 made-up ends): normal looks 1.1 % never ring + 14.6 % more than 5 min late; battery
saving 12.3 % never ring. Pauses do not have this hole. What the phone itself did that night is NOT known (no log from it).
Fix `finish_alarm.patch` (one line in the bridge: while it still prints, the finish is never sooner than now + 2 min): 0 % never, latest 2.0 min after the end; pause
ring times unchanged (`sim_ring_time.py`). State: LIVE since 2026-12-24 08:38 (owner "Yes"), not yet seen on a real print end.
Run the simulation: javac with LinkParser, AlarmBook, Swap, Report, Json, FeedPlan from tools/print_alarm_app/src + FinishSim.java, then java app.yours3d.printalarm.FinishSim.

## No alarm at the scarf lady's first pause (24 Dec 2026, 12:16) + a correction about Muffin

- U1 paused 12:16:33 at layer 177; the website had it at 12:16:34 (feed: pause 1, sure, not continued; checked 12:31 and from the PC with the app's own request: 200 in 0.45 s).
- The owner's phone at ~12:32: "Website not reached (no internet?)", "No swaps coming". So the app had no good answer after 09:07 (one would have set pause 1). The phone's work side did not reach the site; WHY is not known yet.
- Hole in the app (3.16): `Feed.level()` returns 0 when it follows no print (COUNT = 0), so losing the website between two prints gives no warning at all, only a grey line; and it looks again only every 15 min.
- CORRECTION, Muffin: the phone's Done list shows "Dog finished, 5:48 am". An alarm goes to Done only after Stop, after 6 unanswered rings, or as missed: so the app HAD that alarm and tried it. The "dropped finish alarm" above is a real hole in the simulation but was NOT what happened that morning; more likely the sound was not heard or was blocked by the phone (sleep / do not disturb: `Checks.java` only warns for total silence, not for a mode that blocks alarms).
- Built as Print alarm 3.17 the same day (see `tools/print_alarm_app/README.md`): loud warning when the website is not reached, also with no print followed; retry every 2-3 min after a failure; show the real network error; warn when Do not disturb blocks alarms.
