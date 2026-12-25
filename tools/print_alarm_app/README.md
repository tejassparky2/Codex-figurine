# Print alarm: one tap on the print page sets a ringing alarm

Small Android app for the owner's Samsung phone. A link on the website's print page opens it, it sets its own
exact alarm and goes back to the browser. A web page cannot set an alarm in the phone's clock app, so this app
rings by itself. Plain Java, no libraries, no trackers. Since v3.3 it has the internet permission for one thing only:
telling the website what he tapped on a ringing alarm (below); it never loads or runs anything.

## The link (for the website)

```
yours3dalarm://plan?id=<print>&job=<name>&start=<time>&p1=<pause>&p2=<pause>...   all pauses of a print, one tap
yours3dalarm://set?id=<print>/<n>&at=<time>&from=<spool>&to=<spool>&job=&layer=&start=   one pause
yours3dalarm://cancel?id=<print or print/n>      also everything below it: `saint` removes `saint/figure/1`
```

| Field | Rule |
|---|---|
| `id` | Always the same for that print / pause, e.g. `saint/figure` and `saint/figure/1`. Letters, digits and `. _ : / -`, up to 80. **The same id replaces the old alarm**; `plan` replaces all alarms of that print and gives them `<id>/1`, `<id>/2`, ... |
| `p1`...`p20` | `time|out|in|layer`, e.g. `1797529500000|Red#BB1D11|Black|397` (layer may be left out). Pauses that are over are skipped. |
| `end` | v3.2 and later, in `plan`: `time|text`, e.g. `1797619980000|Saint finished. Next on U1: Krishna`. The print is finished: alarm `<id>/done`. Over: skipped. Older versions ignore it. |
| `at`, time | The pause time itself, never earlier. Epoch **milliseconds** (13 digits), or ISO time with a zone. In the future, at most 7 days ahead. |
| spool | The name, up to 30 letters, optionally with its colour: `Red#BB1D11`. The owner's spools are known by name, others are grey without a colour. |
| `job` | Print name, up to 30 letters. Optional. |
| `layer` | The pause layer only. Optional. |
| `start` | When the print started. Optional, for the app, at present not shown. |
| `text` | Instead of `from` and `to`: one plain line, cut at 120, e.g. `Print finished`. |
| `site`, `key` | v3.3 and later, in `plan` and `set`: where his taps on these alarms go. `site` only `yours3dindia.com` or `sparky3dcraft.tech`; `key` 16 to 80 letters and digits (the website's `printAlarmKey("<job>/<piece>")`, valid for that print only). Wrong or missing: the alarms are still set, nothing is sent. |

**Never a toolhead number, never the total of layers** (owner 2026-12-17: he maps colours to heads in the slicer).
The app takes `, head 3` and ` of 479` out of any text and ignores `head` and `layers` fields.

```js
const link = 'yours3dalarm://plan?' + new URLSearchParams({ id: 'krishna/figure', job: 'Krishna', start: startMs,
  p1: pauseMs + '|Yellow#FFCC33|Black|378' });        // URLSearchParams does all the escaping
// <a href="${link}">Set alarms</a>
```

- It must be a real tap on a normal `<a href>`: Chrome ignores such links from scripts and timers.
- The page cannot know whether an alarm was set. When a pause moves, offer the button again with the same ids.
- v3.3 reports his taps (owner 2026-12-18: "i only do in print alarm not in website so take input from it"):
  `POST https://<site>/api/print-alarm {"id":"saint/figure/1","event":"stop","at":<ms>,"key":"..."}`. Events: `stop`
  (swapped and printing again, owner 2026-12-18: "it means 2 things it's swapped and print resumed"; the website marks
  the pause Continued; on a finish: taken off, the website marks it printed), `later` (he is out, does it when back),
  `again` (Printing again = Continued on the website), `done` (Done after Later on a finish = Printed). Snooze and a
  missed alarm send nothing. No network or 5xx/429: the tap waits (3 days at most, oldest first) and Android's job
  scheduler sends it when there is a network, also after a restart. 2xx and other 4xx: done.
- If the app is not installed, Chrome does nothing on a tap.
- Finish alarm alone: `set?id=<print>/done&at=<time>&job=<name>&text=<text>`. An id ending in `/done` is never read as a swap.
- A wrong link sets nothing and the app says why. Unknown extra fields are ignored.

## What it does

- Confirms "Alarm set 11:25 PM" (or "3 alarms set" with the list), then closes itself after some seconds.
- Rings at the time: full screen over the lock screen in the two filament colours ("Take out Red", "Put in Black",
  "Layer 397"), sound (Beacon, Bells, Siren, or his own song, file or phone ringtone), vibration, and a voice that says the swap (can be switched off). Stop,
  Later (v3.3: out, will swap later), Snooze 5 min. Alarm volume at least 80 % while it rings, put back after. Soft during a call.
- Stop (since v3.3) = swapped and printing again: the screen closes and the later pauses of that print move by the time
  since the pause ("Later pauses moved by 4 min").
- Not answered (missed): "Printer waiting 04:12". **Printing again** moves the later pauses of that print by the waiting time.
  Forgotten: the card closes when the next pause of that print rings, or after 12 h; nothing moves.
- After Later (v3.3): "Swap later 01:12" and Printing again, also on the home screen. On a finish: "Take it off later" and Done.
- Print finished (`/done`): green screen with its text. After Stop it goes to Done, no "Printer waiting". "Printing again" moves it too.
- 5 minutes before each pause (v3.5, owner 2026-12-18: "make it send notification 5 minutes before"): a
  notification "Pause in 5 min, at 8:38 PM" with the pause text, normal notification sound (channel "5 minutes before
  a pause", can be muted on its own). Only before the first ring of a pause: not for snoozes, Later, a waiting
  printer or a finished print. Gone when the pause rings (or after 6 min). A moved or deleted pause gives none.
  The alarm at the pause time is unchanged. Tested on the pretend phone: notice at 8:33, ring at 8:38, notice gone.
- Follows the printer by itself (v3.6, owner 2026-12-18: "whenever print starts pause and finish alarm goes straight
  to app ... without much manual input"). Every alarm link from /admin/print carries `live=<key>`; the app keeps it
  and then reads `GET https://<site>/api/print-live?key=...` every minute while something prints, every 10 min
  otherwise (also on opening the app and after a restart). Per print it sets, moves or removes the pause and
  finish alarms (`<job>/<piece>/<n>`, `/done`). Rules (`FeedPlan.java`, `AlarmBook.follow/left`, PC-tested):
  only pauses the website is sure of (`sure`, not `continued`) get an alarm, so it never rings before the real
  pause; `live.status` "paused" at the next pause = rings at once (once); an alarm that rang, waits or is Later is
  never touched; a print he moved or edited by hand keeps his times (the next website link gives it back to the
  feed); a print leaving the feed: its finish rings at once only if the printer was printing its last part, else
  its quiet alarms go. Stop / Later / Done still post to /api/print-alarm with the print's `report` key.
  Strict input: shop sites only, no redirects, answer <= 300 KB, strict JSON, every time and text through the same
  checks as a link. Settings: "Follow prints from the website" switch. Home screen: "Following 1 print from the
  website. Checked 1 s ago". Tested on the pretend phone with a fake feed (a scratch build that allowed
  10.0.2.2): link -> feed moved pause 1 from +20 to +8 min; printer "paused" early -> rang 5 s after the check;
  Stop posted; printer went on -> next pause set, waiting card closed; print left while printing its last part ->
  finish rang; 0 crashes. The live site answers a wrong key with 403 (checked). Not yet seen with a real print.
- Battery (v3.7, owner 2026-12-18: "every 10 minute ... if battery is draining alot if battery is ok then 1 minute
  works"): the feed is read every 10 min instead of every minute when the battery is at 30 % or less and not
  charging, when the phone's power saving is on, or when he turns on Settings > "Save battery: every 10 minutes".
  Battery from the sticky ACTION_BATTERY_CHANGED broadcast (BatteryManager's capacity ignored the emulator's set
  level). Home screen adds ", every 10 min to save battery". Pretend phone: next check +55 s normal, +9 m 55 s at
  20 % unplugged, +55 s at 20 % charging, +9 m 55 s with power saving at 80 %, switch on +9 m 55 s / off +55 s; 0 crashes.
- Never before the printer (v3.8, owner 2026-12-18 "Update alarm accordingly for printer": the family-4 boy's
  pause rang at ~23:46 at layer 450 while the pause is at 456 (~23:51), and his Stop marked it Continued on the
  website before the printer paused). The feed now carries the printer's own layer (PC bridge, every 5 min):
  a pause more than 3 layers ahead of the printer (not paused) is held and looked at again every 2 min; just before
  a followed pause rings the app reads the feed once more (4 s at most; no answer = it rings as set); its time
  passed and the printer within 3 layers, or "paused" = rings now. Stop counts (and goes to the website) only when
  the printer is paused or at/after the pause's layer; before that Stop only quiets it ("The printer is not at this
  pause yet ..."), nothing is posted, and it rings again once the printer really paused. A print leaving the feed
  within 10 layers of its last = finished (finish rings now); further away = cancelled (its alarms just go).
  Pretend phone with a fake feed, the boy's case: link at layer 450 -> held at +2 min; estimate passed at 450 ->
  quiet 150 s; layer 454 -> rang; Stop -> quiet, 0 posts, held again; paused at 456 -> rang; Stop -> 1 post;
  left at layer 600 of 900 -> quiet, finish alarm gone; 0 crashes. 264 PC checks.
- No tap needed (v3.9, owner 2026-12-19: "I don't want to tap ... The website should automatically update set
  alarms everything"): build.py builds the live feed site + key into the APK from `print-live.txt` in the private
  key folder (ALARM_KEYS, next to the signing key; line 1 site, line 2 key; written there by the website session,
  never in the repo or a message). A key from a website link still wins (it updates the app if the admin password
  changes). An update starts following by itself (MY_PACKAGE_REPLACED -> first check after 30 s). Pretend phone:
  3.8 updated to 3.9 without opening it -> 45 s later it had read the live site and set the family-4 boy's finish
  for 1:39 AM; home screen "Following 1 print from the website"; 0 crashes.
- Asks only near a pause or finish (v3.10, owner 2026-12-19: "only ask or send request few minutes before pause or
  finish to check if anything change constant asking is no need"): `FeedPlan.pace`: every 15 min (nothing printing,
  or the next pause/finish far away; the look lands when its last 10 min start), every minute in the last 10 min,
  every 5 min while a pause waits for him, plus the look just before it rings. Saving battery: 30 min / 3 min /
  10 min. ~70 looks for a 10 h print with 2 pauses instead of ~600. Live site on the pretend phone: finish 1:40 AM,
  next look 15 min later; 0 crashes.
- Finished / cancelled from the printer (v3.11): the website's new bridge (live printer events, deployed 2026-12-19
  00:34 IST) keeps a finished print 15 min with live.status "finished" (pauses [], finish null) and a cancelled
  one with "cancelled". Finished: its pauses go and its finish rings at once (made if it had no finish alarm, text
  "<name> finished."), never twice. Cancelled: its alarms go, quietly. The print's report key is kept from every
  feed read, so Stop on any of its alarms reaches the website. Pretend phone with a fake feed: Boy (finish alarm in
  40 min) and Mom (no finish alarm) finished -> both rang at once; Dad cancelled -> his pause alarm gone; Stop
  posted; the next read while still "finished" did not ring again; 0 crashes.
- Filament-load stops (v3.12, owner via the website session 2026-12-19): after a swap the U1 stops by itself the
  first time the new head is used, loads the filament and goes on (tonight layer 476; the pause was 456). The feed
  shows that as "paused". `FeedPlan.atPause`: "paused" counts only within 3 layers of an unfinished pause (then it
  rings at once, even before its time); anywhere else it is ignored and the alarms stay; Stop counts there too.
  Pretend phone with a fake feed: printing 470 -> paused 476 -> printing 480: quiet, alarm kept at 1:05; paused
  at 599 for the 600 pause: rang at once; 0 crashes. 278 PC checks.
- Main screen (v3.13, owner via the figurines session 2026-12-19 while it followed the bust bride): above the spool
  "Couple bust: Bride · U1 · layer 460 / 734 · 62%" (piece from the id, job cut at its first comma; printer and
  layer from the feed); under the alarm rows a "Then" list with the rest of that print's plan, "~" where the time
  is a guess; texts read "Couple bust: Bride · Orange to Pure White"; Orange drawn #F07A1E (3.14, owner: "Normal orange not yellow"; #F9A800
  is Lemon Yellow); the end of the Done list clears the Add button (nav-bar inset + 140 dp). Kept: countdown,
  spool, status line, Done with "Waited", 15 min / last-10-min pace, ring only at the pause.
- Nobody answers: rings 5 min, quiet 5 min, 6 times, then a "Missed alarm" notification.
- Survives a restart, also before the first unlock. Due while the phone was off: rings right after the restart
  (more than 12 h late: only a "Missed alarm" notification).
- His own sound: Settings > "Song or file" or "Phone ringtones". The app keeps a copy (up to 50 MB), so it rings when the
  song is deleted and before the first unlock. A file that cannot be played is refused; if the copy breaks, the Beacon rings.
- App screen: the time to the next swap as filament on a spool (one turn = one hour, countdown in the middle); the strand
  runs down through the list of swaps and changes colour at each cut. Below: the last swaps with their waiting time. Tap an alarm: -5 / +5 / +15 min (later pauses move too), Edit (time, spools, name, layer)
  or Delete. A new tap on the website button puts the website's values back. Add an alarm by hand: wind the time on a spool with a finger (one turn = 1 h, one click = 1 min), or a clock time. Home screen widget.
  Follows the phone's light or dark mode.
- Other apps and pages can only use the links above; nothing is loaded or executed.

## Build

Needs numpy, a JDK 21 and Google's command-line tools; nothing else (no Gradle, no Android Studio).

```powershell
python tools\print_alarm_app\build.py          # tests, lint, APK, checks on the finished APK
python tools\print_alarm_app\build.py --test   # tests only
```

- For a new version raise `VERSION_CODE` and `VERSION_NAME` in `build.py`.
- APK: `C:\Android-build\out\PrintAlarm-<version>.apk`. Never in the repo.
- **Signing key: `Documents\print-alarm-key\` in the owner's user folder** (key + password file). Never in the repo.
  Updates need this same key; without it he must uninstall the app first. Keep a backup. `--new-key` makes one and
  never overwrites.
- Installed 2026-12-17 in `C:\Android-build` (1.1 GB, can be deleted and reinstalled): Temurin JDK 21.0.13.1 (zip,
  sha256 checked), Google command-line tools 24.0 (sha1 checked), `platforms/android-36`, `build-tools/36.0.0`,
  `platform-tools`. `sdkmanager` is now a wrapper round `android.exe`: package names use `/`, not `;`:
  `android.exe --no-metrics --sdk=C:\Android-build\sdk sdk install platforms/android-36`.

- Pretend phone for screenshots (2026-12-17, owner said yes; about 6 GB, can be deleted: `emulator`, `system-images`, `avd`):
  set `ANDROID_AVD_HOME=C:\Android-build\avd`, then `sdk\emulator\emulator.exe -avd test -no-window -no-audio -gpu host`.

## Code

| File | Job |
|---|---|
| `LinkParser.java` | all checks on the link (plain Java, tested) |
| `Swap.java` | the two colours, the layer, the spoken line, the owner's spool colours (plain Java, tested) |
| `AlarmBook.java` | the list and every rule about the next ring (plain Java, tested) |
| `Alarms.java` | saves the list, gives it to `AlarmManager.setAlarmClock` |
| `AlarmReceiver`, `RingService`, `RingActivity` | the ring: wake, sound, full screen |
| `LinkActivity`, `MainActivity`, `AddActivity`, `SettingsActivity`, `Checks` | confirmation, app screen, add by hand, sound and phone settings |
| `OwnSound` | copies and checks the sound he picks |
| `CoilView`, `ThreadView`, `DialView` | the spool with the countdown, the strand in the list, the time dial |
| `NextWidget`, `Spool`, `SpoolView`, `Voice`, `Ui` | widget, drawn spools, speech, small helpers |
| `RestoreReceiver` | sets the alarms again after a restart or an update |
| `Report.java` | v3.3: which tap goes where, saved waiting taps (plain Java, tested) |
| `Reports.java` | v3.3: sends them on its own thread, `Reports$Job` tries again when there is a network |

## Tested

- PC, v2.0: 145 checks on links, plan, shift, waiting, snooze, missed, restart rules, v1.0 alarms kept; lint without issues;
  signature, permissions and entry points read back from the finished APK.
- Pretend phone (Android 16, 1080x2340), v2.0: update over v1.0 keeps the alarm; locked and dark screen wakes and rings
  full screen; Stop (screen and pop-up), Snooze, nobody answers (rings again), Printing again moves later pauses; restart
  with an alarm waiting; real taps on `test/try_link.html` in a browser for set, move, plan and remove; widget; light, dark, text size 1.6.
- Owner's phone: v1.0 "It rings". **Open on his phone:** the tap from Chrome, the voice (the pretend phone has no speech
  engine and no speaker), the loudness of the three sounds, the widget on Samsung's home screen, Samsung's battery rules.

- v2.1 own sound, pretend phone: song picked and played, broken file refused, phone ringtone picked, song deleted + restart:
  the alarm rang with the copy. Open on his phone: Samsung's own file and ringtone pickers.

- v3.0 look, pretend phone: all screens in dark, light and text size 1.6, ring over a locked dark screen, snooze, widget.

- v3.1 Edit, pretend phone: time, spool and layer of a website alarm changed, the later pause moved, plain-text alarm: time only.
- Owner's Samsung 2026-12-17 23:00: v3.0 runs, the website button set its alarm (seen in his screenshot).
- v3.2 finish alarm, pretend phone: plan with `end`, ring over a locked dark screen, Stop -> Done. 167 checks on the PC.
- v3.3 Later + reports: 196 checks on the PC, lint without issues, APK checks; the website side by its own tests
  (unit + e2e `tests/e2e/40-print-alarm.spec.ts` in the website repo).

## Battery (measured on the pretend phone, 2026-12-17, v3.0)

- Waiting with 4 alarms, widget on, screen off 6 min 23 s: 10 ms of CPU, no wake lock, no wake-up, no service. Android's alarm clock
  does the waiting.
- App open: 5 ms CPU per second (a first try that moved all the time: 370 ms). Keep screens still; animate once, under 1 s.
- Ringing is the only real use: screen + sound, at most 5 min at a time, 6 times.
- Up to v2.1 the widget woke the phone every 30 min (`updatePeriodMillis`) to keep the word "Today" right. Now 0: it names the weekday.
- mAh on his Samsung: not measured. He can see it in Settings > Battery.

## Owner's taste

- 2026-12-17 "I don't like that printing layer thing": no figure growing layer by layer, no layer lines in digits or colours. Removed.

## Learnt

- `directBootAware` on `<application>` does not reach the parts: each activity, service and receiver needs its own,
  else a phone that restarts at night stays silent until it is unlocked.
- Lint given a source folder in `project.xml` reads no Java and still says "0 errors": list every file.
- Signed for Android 9+ only, so the signature is v3; `apksigner verify` then shows v2 as false. That is right.
- Samsung's Auto Blocker can stop the install of any app that is not from a store.
- The ring notification pops up over the app's own ring screen: use a quiet channel while that screen is open, and the loud
  one again when he leaves it, but not when the screen goes off (it would switch on again at once).
- `SweepGradient` leaves a dotted line where it starts. Autosizing text needs a fixed height (weight), else it overlaps.
- An old `adb` (version 32) on this PC fights with ours on port 5037: use another `ANDROID_ADB_SERVER_PORT` (5041).
  Never kill it, it is not ours. The emulator starts the `adb` it finds in PATH on OUR port: put `sdk\platform-tools` first in PATH.
- The emulator crashed once with `-gpu swiftshader_indirect`; `-gpu host` ran without trouble.

## v3.15 (owner "Yes send all to alaram", review docs/app_reviews/REVIEW_2026-12-19_print_alarm_and_work.md, fixes 1-7)
- Old printer news never holds a pause: when the website's `live.at` is over 10 min old, or "printing" shows the
  same layer for 15 min (the app notes when the layer last changed), the pause rings by its time, even if that
  time passed long ago (FeedPlan.stale); a Stop then counts at once.
- A print missing from one good answer is kept; the app looks again in a minute and removes it only on the second
  miss ("cancelled" still clears at once).
- Delete sticks: a deleted alarm of a followed print is not set again by the next look.
- Stop / Later / Snooze answer only the alarm on screen (the notification buttons carry its id); the next one then
  shows. The ring screen's top line starts with the printer ("U1 · 3:38 AM · Couple bust: Bride").
- The network call holds no lock; the look just before a ring waits at most 5 s, then it rings.
- Status line amber after 35 min with no good answer (30 + the battery-saving pace), red after an hour: "Lost the
  website 40 min: using the last times". The missed-alarm channel is now HIGH ("missed_loud").
- v3.16: the old-news rule counts only while "printing" (the website session: the bridge sends no progress while
  paused, so live.at ages during a long wait at a pause by design).
- Settings warns when Print alarm is installed on both the personal and the work side (both would ring).
Tested on the pretend phone with a fake feed: U1 (old news) and A1 ringing together, one Stop each, 2 POSTs;
one empty answer kept the alarm, the second a minute later removed it; Delete stayed deleted; 0 crashes.
Not tested on a phone: the amber/red line (needs 35 min without the website).


## v3.17 (owner 2026-12-24 "again no alaram rang on first pause i was sleeping"; "Yes" to the update)
Cause: his phone did not reach the website from some time after 5:48 AM; the lady's 4 pauses never came, and the app showed only a grey
line and "No swaps coming". Why the phone had no connection is NOT known (his status bar showed power saving on; on the pretend phone
power saving alone did not block the app).
- Website not reached: amber line at once with the reason in plain words, also when no print is followed; the empty screen says "Pauses not
  known"; looks again after 2 min (5 times), then every 5 min (saving battery 3, then 10); after 15 min a warning that sounds once at ALARM
  volume, again every 3 h; it goes away when the website is back.
- Do not disturb that blocks alarms is noticed too when it is "priority" without alarms (a sleep mode can be), not only total silence: a
  warning once, and "Allow" in Settings for a day after, with the time it was seen.
- A look that comes 25 min or more late while the phone was on: "The phone stopped this app from X to Y" (Work apps switch off, app put to sleep).
- Settings, bottom: "What the app did", 60 lines, on the phone only: each ring with the alarm volume, Stop, no answer, website lost / back.
- Tested: 312 checks on the PC, lint clean, APK checks PASS; pretend phone: update over 3.16 kept following, internet off -> amber -> retry
  after 2 min -> warning after 16 min -> none 5 min later -> gone when back; total silence noticed and shown after it was off; test alarm rang and was logged.
- Not tested on a phone: "The phone stopped this app" (PC checks only), a "priority" Do not disturb without alarms (the pretend phone would not
  take that rule), his Samsung.

## v3.18 (owner 2026-12-24: "Dnd should be bypassed" by this app; "if I [sleep] by turning internet off on night atlest it should run already set alarm rather then deleting them")
- He turns the internet OFF to sleep. No version deleted set alarms then, but up to 3.17 only the NEXT pause was set (later pauses and the finish
  waited for the website). Now a print's pauses and finish are ALL set at the first look. "~" = moves with the wait at the pause before it (`Entry.guess`).
- Internet off: they ring by their time; his Stop moves the later ones by the wait. A pause he slept through (6 rings) rings AGAIN at the next pause's
  time (never the next colours while the printer still waits at the old pause), then every 2 h until he answers.
- Quiet note "4 alarms are set ... with the internet off too" when a new print is set. Internet off with none set: told once, normal notification
  sound, not at alarm volume. A website that fails while the phone HAS internet: loud after 15 min as in 3.17.
- Do not disturb (`Through.java`): blocked alarm sound -> the same alarm also plays as CALL sound (Android never mutes that usage) on the
  loudspeaker, call volume at full and put back after; vibration too. Not during a real call. The work side cannot get Android's own "Do not disturb access".
- Tested: 350 checks on the PC, lint clean, APK checks PASS. Pretend phone, total silence: `dumpsys audio` shows the alarm player muted
  (opPlayAudio) and the call-sound player started, not muted, on the speaker; stops with Stop, call volume back. Internet off + total silence + clock
  moved to pause 2: it rang. Limit: with the screen off the full-screen alarm did NOT open in total silence; he opens Print alarm to press Stop.
- Not tested: his Samsung (its sleep mode, the loudness of the call sound).

## v3.19 (owner 2026-12-24 19:42 "Already swapped but alarm ran 2 time", 19:46 "Alarm ran again now total 3 times")
- Cause, replayed with the old rules: the website's time is whole minutes, so near a pause it can be up to a minute early. The alarm rang one layer
  before the stop, his Stop did not count yet ("printer not there"), so it came back at the real stop. And an alarm he never answered on the phone
  (he swapped and pressed continue at the printer) rang again every 10 minutes: nothing told it that the printer runs again.
- `FeedPlan.almost`: while the printer said less than 3 minutes ago that it still prints 1 to 3 layers below the pause, the ring waits, 45 s at a time.
  "paused" rings at once as before; news older than 3 minutes: rings by its time (never lost).
- `AlarmBook.ranOn` + `Alarms.ranOn`: the website says the pause was continued -> its alarm is over (also while it sounds, also the one that would come
  back in 3 or 10 minutes) and goes to the list of done swaps.
- Tested: 365 checks on the PC, lint clean, APK checks PASS. Pretend phone with a test feed (website a minute early, printer stops, runs again 70 s later): silent before
  the stop, rang once 42 s after it, went quiet by itself at the next look after the printer ran on, next pause set, 0 crashes. Not tested on his Samsung.
- Old against new, same evening (website 0 / 20 / 50 s early): with his Stop 1 / 2 / 2 rings -> 1 / 1 / 1; without his Stop 2 / 3 / 3 -> 1 / 1 / 1.

## v3.20 (owner 2026-12-25 06:33 "Today alarm ran 3 times for single swap twice make sure it won't happen")
- Causes found: (1) his Stop while the printer still stood was sent as "swapped": the website closed the pause, got a sure end 4 h too early, and "finished" rang at 01:17
  while the lady stood at layer 601. (2) A pause he had quieted or missed came back when the guessed end of the print was reached. (3) A ring that comes back after 10 minutes
  did not ask the printer first, so it could ring after he had swapped. (4) Stop one layer early, with news 3 to 5 minutes old, still came back (left over from 3.19).
- `FeedPlan.stopMeans`: SWAPPED (past the pause, or no news / no internet), HEARD (stands at it, or 1 to 3 layers before: quiet for good, nothing sent, the printer closes it), AGAIN (rang long before).
- Before EVERY ring the app asks the printer (`AlarmReceiver`); after a ring it looks every minute until the pause is over; `FeedPlan.over`: it rang and the printer is past the layer.
- The end of a print is never set closer than 15 minutes while a pause is open.
- `Tests.oneRing`: 4000 made-up evenings (website a minute early or late, news every layer or every 5 min, battery saving, internet off, filament stops, Stop at any moment or never): one ring per swap
  in all of them. The same test without the end rule: 1705 evenings with more than one ring.
- `Entry.heard`: his Stop is kept over a restart, and with the internet off right after it the next pause rings at its time, this one never again.
- Pretend phone with a test feed: nobody touches it, the printer runs on 4 and 7 min later: one ring each, quiet by itself, nothing 10 min later; Stop in the notification while the printer waits: quiet,
  nothing sent, no more ring; 0 crashes. Not tested on his Samsung.
- Website (commit 7d959f0, website session): a Stop while the U1 stands only notes the tap, a finish tap never closes a waiting print.
- Still on purpose: phone never touched AND swap not done -> it rings again after 10 minutes (he sleeps, the printer waits). Stop or Later ends it.

## v3.21 (REPLACED by 3.22 below) (owner 2026-12-26 02:46 "Can't it check with printer instead of fixed time just as we get notifications from snapmaker or bambu app when it pause or finish")
- New: `PrinterNews.java` (Android notification listener) hears the notifications of the Snapmaker app (= U1) and the Bambu app (= A1), only these two; `Heard.java` (plain Java, tested) decides what they mean.
  "paused" / "filament runout" near the next planned pause, or "finished" with no pause open, is put into the website's plan as the printer's own word: the ring, Stop, one ring per swap and the later pauses work as before.
  It needs neither the PC nor the website; the set times stay as a backup (phone without internet).
- A "runout" more than 8 min before the next pause is the U1 loading the new spool after a swap: no ring (25 min when the website has had no word of the printer for 10 min). A print the website does not know: rings "A1 print finished." / "U1 paused.".
- He switches it on: Settings of the app > "Ring when the printer app says it". A phone that says "Restricted setting": App info > three dots > Allow restricted settings. Android does not let an app on the WORK side listen: Print alarm must be on the personal side.
- Every message of the two apps is written into "What the app did" with what it was taken for: the exact words of the real apps are NOT known yet, the word lists are guesses (`Heard.kind`).
- Tested: 444 checks on the PC, lint clean, APK checks PASS; pretend phone with pretend printer apps: "Print paused" 80 min before the next pause = no ring; A1 "Print finished" = rings; U1 "Printer paused" at 04:11 = rings Royal Blue to Pure White, layer 237. NOT tested on his phone or with the real apps.

## v3.22 (owner 2026-12-26 03:40 "I want it to just run on swap pause finish not on print error or anything")
- Only two things ring: a PLANNED swap, and the end of a print. Fault words in a printer app's message (`Heard.FAULT`: runout, error, failed, clog, jam, HMS ...) never ring, also not close to a swap (then the website or the set time rings it).
- A pause of a print the website does not follow no longer rings ("A1 paused, no swap planned: no ring" in the diary). Its end still rings.
- "Website not reached for 15 min" is a normal notification now, never the alarm sound (3.17 to 3.21: alarm volume). Its channel and `Through.once` are gone.
- Fault of 3.21 fixed: when the website stood still at "paused" somewhere else (the U1 loading a spool as the PC went off), the printer app's word for the next real swap was ignored; the set time still rang.
- Price, told to the owner: a spool that really runs out in the middle of a print does not ring.
- Tested: 456 checks on the PC, lint clean, APK checks PASS. Pretend phone: runout, AMS runout, a pause with no swap = quiet; A1 finished = rings after 8 s; U1 "Print paused. Filament runout" near the swap = quiet, U1 "Printer paused" = rings Royal Blue to Pure White after 7 s. NOT tested with the real apps.
