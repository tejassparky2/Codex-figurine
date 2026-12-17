# Print alarm: one tap on the print page sets a ringing alarm

Small Android app for the owner's Samsung phone. A link on the website's print page opens it, it sets its own
exact alarm and goes back to the browser. A web page cannot set an alarm in the phone's clock app, so this app
rings by itself. Plain Java, no libraries, no trackers, **no internet permission**.

## The link (for the website)

```
yours3dalarm://set?id=<id>&at=<time>&text=<text>
yours3dalarm://cancel?id=<id>
```

| Field | Rule |
|---|---|
| `id` | One per pause and always the same for that pause, e.g. `saint/figure/1`. Letters, digits and `. _ : / -`, up to 80, starts with a letter or digit. **The same id replaces the old alarm**: this is how a moved pause works. |
| `at` | The pause time itself, never earlier. Epoch **milliseconds** (13 digits), or ISO time with a zone (`2026-12-17T23:25:00+05:30`, `...Z`). Not seconds, not a time without a zone. In the future, at most 7 days ahead. |
| `text` | Plain text, one line, cut at 120 characters, e.g. `Saint: Red to Black, head 3, layer 397`. |

```js
const link = 'yours3dalarm://set?' + new URLSearchParams({ id: 'saint/figure/1', at: pauseMs, text: 'Saint: Red to Black, head 3, layer 397' });
// <a href="${link}">Set alarm</a>
```

- It must be a real tap on a normal `<a href>`: Chrome ignores such links from scripts and timers.
- The app never reports back: the page cannot know whether an alarm was set. When a pause moves, show
  "Set alarm again" and reuse the same `id`.
- If the app is not installed, Chrome does nothing on a tap.
- A wrong link sets nothing and the app says why ("Alarm NOT set: that time has already passed"). Unknown extra
  fields are ignored, so fields can be added later.

## What it does

- Confirms "Alarm set 11:25 PM" with the text, then closes itself after 4 s.
- Rings at the time: full screen over the lock screen, built-in alarm sound on the alarm volume, vibration, Stop,
  Snooze 5 min. It raises the alarm volume to at least 80 % while it rings and puts it back after. Soft during a call.
- Nobody answers: rings 5 min, quiet 5 min, 6 times, then a "Missed alarm" notification.
- Survives a restart, also before the first unlock. Due while the phone was off: rings right after the restart
  (more than 12 h late: only a "Missed alarm" notification).
- App screen: alarms with Delete, a test alarm (10 s), and only those phone settings that still need a tap.
- Other apps and pages can only use the two links above (set / cancel); nothing is loaded or executed.

## Build

Needs a JDK 21 and Google's command-line tools; nothing else (no Gradle, no Android Studio).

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

## Code

| File | Job |
|---|---|
| `LinkParser.java` | all checks on the link (plain Java, tested) |
| `AlarmBook.java` | the list and every rule about the next ring (plain Java, tested) |
| `Alarms.java` | saves the list, gives it to `AlarmManager.setAlarmClock` |
| `AlarmReceiver`, `RingService`, `RingActivity` | the ring: wake, sound, full screen |
| `LinkActivity`, `MainActivity`, `Checks` | confirmation, app screen, phone settings |
| `RestoreReceiver` | sets the alarms again after a restart or an update |

## Tested

- On the PC (2026-12-17, v1.0): 87 checks on link parsing, replace, snooze, missed, restart rules; a link made with
  `URLSearchParams`; lint without issues; signature, permissions and entry points read back from the finished APK.
- **Not run on any phone or emulator by us.** Only the owner's phone can show: the tap from Chrome, the sound, the
  full screen over the lock screen, vibration, a restart, and Samsung's battery rules. Test page: `test/try_link.html`.

## Learnt

- `directBootAware` on `<application>` does not reach the parts: each activity, service and receiver needs its own,
  else a phone that restarts at night stays silent until it is unlocked.
- Lint given a source folder in `project.xml` reads no Java and still says "0 errors": list every file.
- Signed for Android 9+ only, so the signature is v3; `apksigner verify` then shows v2 as false. That is right.
- Samsung's Auto Blocker can stop the install of any app that is not from a store.
