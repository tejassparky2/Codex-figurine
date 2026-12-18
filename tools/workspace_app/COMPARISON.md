# Yours3D Work vs Shelter, Island, Insular, Hail (checked 2026-12-18)

Owner: "Check shelter island and smilar app opensouce codes features things and compare what we missing".
Read from their own pages and code (sources at the end). "?" = their pages did not say.

## What each one has

| Feature | Shelter | Island | Insular | Hail | **Yours3D Work 1.3** |
|---|---|---|---|---|---|
| Make a work side (work profile) | yes | yes | yes | no (freezer only) | **yes** |
| Nothing locked: copy/paste, share, open files both ways | file shuttle | ? | file dialog tabs | - | **yes, every item open + status list** |
| Add (clone) personal apps to the work side | yes | yes | yes | - | **yes** |
| Install an APK file straight into the work side | yes (button) | ? | ? | - | **yes, 1.4** (button) |
| Really uninstall a work app | yes | ? | ? | root only | **yes, 1.4** (Take off still hides, data kept) |
| Freeze = hide (stops background work) | yes (setApplicationHidden, in its code) | yes | yes | hide / suspend / disable | **yes (measured: no wake-ups)** |
| Unfreeze-and-open shortcut on the home screen | yes | yes | yes | yes (intent) | **yes (pin + tap a frozen tile)** |
| Freeze all in one tap | yes | ? | re-freeze marked apps | yes | **yes (button + icon menu)** |
| Auto-freeze soon after the screen goes off (delay setting) | **yes** (delay, skip the app on screen) | only with Greenify | ? | yes (Auto freeze action) | **partly**: freezes again in Android idle time (~1 h) |
| Never-freeze list | ? | ? | ? | whitelist | **yes (Always on)** |
| Groups of apps (freeze one group) | no | no | no | **yes (tags)** | **no** |
| Freeze all and lock in one tap | no | no | no | **yes** | **no** (separate buttons) |
| Work hours and work days (freeze on a clock) | no | no | no | no | **yes, only ours** |
| Lock the work side now | no | no | no | lock screen | **yes** |
| Work events in the personal calendar, work caller names | ? | ? | ? | - | **yes** |
| Widgets of work apps on the personal home screen | yes | ? | ? | - | **yes** |
| Block contacts search between sides | yes (option) | ? | no | - | no (we open it; could be a switch) |
| Fake camera (pick a photo instead) | yes | no | yes (extra app) | - | no (skipped on purpose) |
| Payment / NFC stub | yes (option) | ? | ? | - | no |
| Block USB debugging on the work side | no | ? | yes | - | no |
| VPN only for a group of apps | no | ? | yes | - | no |
| Freeze PERSONAL apps too ("Managed Mainland" / device owner) | no | yes (adb, remove all accounts, may boot-loop) | yes (same) | yes (device owner / Shizuku / root) | no (skipped: risky, needs a reset or adb) |
| Open commands for other apps (Tasker etc.) | intents | open API | delegation API | hail:// links, adb | no (ours are private on purpose) |
| Battery checked and written down | no | no | no | says suspend does NOT stop background | **yes (measured)** |
| Still maintained | "maintenance mode" (last 1.9.1, Dec 2023) | yes | yes (Aug 2025) | yes | yes |

## Owner's use (2026-12-18): "I won't be using freezer much because i will only add handful of app whatsapp chrome and Instagram few so don't add freeze thing everywhere"

So the freeze items below (1, 2, 4) are NOT to be built, and no more freeze controls are added to the screen. What
matters for a few apps: adding them, sharing photos and files both ways, notifications, the lock. Only 3 and 5 (and
maybe the contacts switch) are left as useful.

## What we are missing (list as found, before the owner's note above)

1. **Auto-freeze shortly after the screen goes off** (Shelter's main feature): pick 5 / 15 / 30 min; the app on screen
   is skipped. Ours waits for Android's idle time (about an hour). Can be done without a running service: one alarm
   only while woken apps exist.
2. **Freeze all + lock in one tap** (Hail): one button and one home-screen shortcut.
3. **Install an APK file into the work side** (Shelter): a button that opens the file picker. DONE in 1.4.
4. **Groups** (Hail tags): e.g. "Shop", "Social"; freeze or wake a group in one tap.
5. **Really uninstall a work app** (Shelter), to free space; Take off stays for "hide, keep data". DONE in 1.4.
6. Small switches: block work contacts in personal search (privacy); block USB debugging on the work side (Insular).

Left out on purpose: freezing personal apps (needs adb or a factory reset and removing every account; Island warns it
can boot-loop), fake camera (the Android 11+ picker already has Work / Personal tabs), open commands for other apps
(any app could freeze his work apps), "suspend" freeze (measured: it does not stop background work).

## Sources
- Shelter: https://github.com/PeterCxy/Shelter (README; app/src/main/res/xml/preferences_settings.xml: auto freeze,
  auto freeze delay, don't freeze foreground, cross-profile file chooser, block contacts searching, payment stub;
  services/ShelterService.java: freeze = setApplicationHidden, installApk, uninstallApp, cross-profile widgets),
  https://f-droid.org/packages/net.typeblog.shelter/
- Island: https://island.oasisfeng.com/ , https://island.oasisfeng.com/setup.html , https://github.com/oasisfeng/island
- Insular: https://secure-system.gitlab.io/Insular/ (faq.html comparison table, files.html, setup.html),
  https://f-droid.org/packages/com.oasisfeng.island.fdroid/
- Hail: https://github.com/aistra0528/Hail (README: freeze methods table, intents FREEZE_TAG, LAUNCH, LOCK_FREEZE,
  FREEZE_AUTO, whitelist; "Suspend does not prevent the app from running in the background")
