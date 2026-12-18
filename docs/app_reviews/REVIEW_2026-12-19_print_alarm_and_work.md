# Review: Print alarm 3.13 and Yours3D Work 1.8/1.9 (2026-12-19, read-only)

This review was written by a figurines-session agent at about 03:30, after the owner asked: "deeply review both app fully all features design ui work completely and suggest improvements". Nothing in it has been done yet.

**What was checked:** all Java source, res, manifests, both build.py, READMEs, COMPARISON.md, and the last 30 commits.
- Both apps: plain Java 8, no Gradle; aapt2 + javac + d8 + apksigner; minSdk 28, targetSdk 36.
- Not checked: nothing was run on a device, the website feed rules were not seen, and Samsung battery behaviour was not tested.
- workspace Main.java was mid-edit during the review (v1.9), so its line numbers may move.

## Print alarm: what it does today
- **Alarms from the website:** website links (plan/set/cancel) set exact alarm-clock alarms (Alarms.java:875). The app follows the website feed with a key built into the APK. It checks every 15 min, every minute in the last 10 min before a pause or finish, and every 5 min while a pause is waiting (FeedPlan.pace).
- **Waiting for the printer:** a pause rings only when the printer is within 3 layers of it, or shows "paused". The U1's own filament-load stops are ignored. A finished print rings at once; a cancelled print is cleared quietly.
- **The ring:** full screen over the lock screen, split into the two filament colours. Sound plus vibration plus a voice readout. Volume is raised to at least 80 %. It rings 5 min, rests 5 min, up to 6 times, then shows "Missed".
- **Buttons:** Stop / Later / Snooze 5. Stop, Later, Printing again and Done are sent to the website, retried when offline.
- **Notice:** 5 min before each pause.
- **Home screen:** the countdown, a progress line, a "Then" list and the Done list.
- **Hand controls:** -5 / +5 / +15, Edit, Delete, and a manual add dial.
- **Also:** home-screen widget; settings checks with fix buttons; works after reboot, even before the first unlock.

## Print alarm: bugs and risks
1. **Old printer data can hold a pause forever.** If live.layer is more than 3 layers below the pause, the alarm moves to now + 2 min on every check (FeedPlan.java:531-533). The printer data has no time stamp (FeedPlan.read :414-418). If the PC bridge stops while the feed still shows the old layer, the pause never rings.
   - How sure: medium-high on the app side.
   - Fix: send `live.at`; ignore printer data older than 10 min and ring by time.
2. **One empty feed answer deletes alarms** (Feed.java:206-212). A deploy or database hiccup can remove them until the next look, up to 15 min later.
   - Fix: remove only on "cancelled", or after 2 missing reads in a row.
3. **Delete doesn't stick for followed prints.** AlarmBook.follow (:141-151) adds the alarm back on the next check.
   - Fix: mark the pause as rung or by hand.
4. **Two printers ringing together: one Stop answers both** (RingService.stopAll/laterAll/snoozeAll :62-79, Notes.java:51-53). Stop for the U1 marks the A1 swap done too.
5. **The ring can start 10-20 s late.** Feed.check holds a lock during the network call (:159); the pre-ring look waits for it (AlarmReceiver:943-955).
6. **Two installed copies ring twice:** for example personal + work side, because the feed key is in every APK.
7. **Pausing the work profile stops alarms.** Yours3D Work also offers Freeze, Take off and Uninstall for Print alarm with no confirmation (workspace Main.java:782-794, pause tip :121).
8. **Security.**
   - Good: HTTPS only, two allowed sites, no redirects, a size limit, allowBackup=false.
   - The feed key travels in the URL query (Feed.java:165), so it ends up in server and CDN logs. A header is better.
   - The key can be read from the APK (build.py:463-475): keep the APK private.
9. **A missed alarm ends quietly:** the missed-alarm channel is DEFAULT importance (Notes.java:31).
10. **Font scaling:** countdown and ring text are sized in dp (main.xml), so they ignore the phone's text size. Touch sizes and contrast are fine.

## Print alarm: UI
- Good order: status, then countdown, then plan, then Done. Big Stop button.
- The ring screen is a large bright filament-colour area at 3 AM (RingActivity:173-186).
- With two printers, the second print is only a small row.
- The status line looks the same when the website is lost as when it is fine.
- The icon is a red spool, not the Y logo. The app follows the phone's light/dark setting, while Yours3D Work is always dark with marigold.

## Yours3D Work: what it does today
- It is the admin app for the work profile. Android does not allow a work app to be the home screen.
- **Shared with the personal side:** copy/paste, sharing, file picking, APK installs and accounts, with an open/LOCKED status list.
- **Apps:** clone personal apps (Play apps through the Lister link), install an APK, uninstall, take off.
- **Freeze:** freeze = hide; work hours and days follow a day ring. Print alarm is "always on". Frozen apps freeze again after use.
- **Other:** pin to home screen, lock work.
- **Look:** greeting card ("Up late", a spinning Y, confetti), 6 themes, small or big icons, Most used. v1.9 pins Print alarm on top and folds away system apps.

## Yours3D Work: bugs and risks
- Print alarm can be silenced from this app (item 7 above).
- The greeting text is drawn at fixed sizes in a 168 dp card (Hero.java:106, 151-162), so it overlaps at a large font size. A screen reader only says "Greeting. Tap for confetti".
- Tiles are a fixed 104 / 124 dp tall (Main.java:584), so labels clip at large font sizes.
- Every action rebuilds the whole screen and reloads every icon on a new thread (Main.java:101-106, 272-281, 820). Threads can finish out of order and the scroll jumps.

## Yours3D Work: UI
- Warm, personal and on-brand. Sub-labels at 12-13 sp are small for 3 AM.
- The two apps share no colours, corner sizes or button styles. Use one shared look: dark base, marigold, the Y.

## Ideas, best value first
1. **Make the alarm fail loudly:** fix risks 1-4, and show an amber/red status when the last good check is more than 30 min old.
2. **Protect Print alarm in Yours3D Work:** no Freeze, Take off or Uninstall, or ask first. Fix the pause tip.
3. **Night ring mode** (11 PM-6 AM): dark background, two big spool circles, brightness ramps up over 10 s.
4. **One ring card per printer**, each with its own Stop, the printer name in big letters, and its own sound or vibration.
5. **Android 16 Live Update notification:** colour segments with pause marks, on the lock screen / Now Bar (check his Android version first).
6. **Two-printer timeline:** 12 h, one lane per printer, hours after 4 AM shaded, and a "pause after your bedtime" warning.
7. **Better 5-min notice:** "Have Pure White ready · Orange comes out" plus whether the website got the tap.
8. **Spool colours from docs/filament_seed.json** at build time, so a wrong colour cannot creep back.
9. **Print log:** print hours per printer, with reminders at 300 / 1000 / 1500 h (matches scripts/print_hours.py).
10. **Workspace extras (offline):** a "Tonight" notes strip, quick-action chips, and a tip to put Print alarm's widget on the personal home screen.

Skip: Wear OS (alarm notifications already reach a watch), quiet hours (he wants rings at the pause), and a filament stock check (no data for it).

## Top 10 next steps
| # | What | Why | Effort | Risk |
|---|---|---|---|---|
| 1 | Ignore printer data older than 10 min (website sends live.at) | No silent all-night missed swap | S+S | Low |
| 2 | Remove alarms only on "cancelled" or 2 misses in a row | A website hiccup can't delete a pause | S | Low |
| 3 | Stop/Later/Snooze per alarm; one card per printer | Two printers stay correct | M | Med |
| 4 | Make Delete stick | His delete is respected | S | Low |
| 5 | Protect Print alarm in Work; check for a second copy | No silenced or double alarms | S | Low |
| 6 | Release the lock during the network call | The ring is never late | S | Low |
| 7 | Amber/red "lost website" status; missed-alarm channel HIGH | He knows when to trust the times | S | Low |
| 8 | Night ring mode | Readable at 3 AM without glare | S-M | Low |
| 9 | Live Update notification | Next swap on the lock screen | M | Med |
| 10 | Two-printer timeline + bedtime warning | Pauses while awake | M | Low |
