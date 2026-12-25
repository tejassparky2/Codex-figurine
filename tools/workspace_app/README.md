# Yours3D Work: our own work profile (owner 2026-12-18)

Owner: "Can I build my own workspace in my phone for managing yours3d so personal and work don't get mix?", then Island and
Shelter "have many restrictions says contact admin", "Can we make our own island with no restrictions?", "Copy share files sharing".

A work profile's locks are set by its admin app. With Island or Shelter that admin is them; here it is this app, and it opens:

| Opened | How (DevicePolicyManager, as profile owner) |
|---|---|
| Copy and paste both ways | clear `no_cross_profile_copy_paste` |
| Share personal -> work | clear `no_sharing_into_profile` |
| Share / open / pick files both ways (share sheet Work + Personal tabs, file picker tabs, camera) | cross-profile intent filters, both flags: SEND, SEND_MULTIPLE, VIEW, EDIT, GET_CONTENT, OPEN_DOCUMENT(_TREE), CREATE_DOCUMENT, PICK, IMAGE/VIDEO_CAPTURE |
| Install any APK on the work side | clear `no_install_unknown_sources(_globally)` |
| Accounts, Bluetooth sharing, credentials | clear `no_modify_accounts`, `no_bluetooth_sharing`, `no_config_credentials` |
| Work caller names on personal calls, contact search | setCrossProfileCallerIdDisabled(false), ContactsSearch, Bluetooth contacts |
| Play Store + Files on the work side | enableSystemApp |

NOT openable by any app: Android's own work-profile limits (a work app cannot be the home screen or SMS app; some
Settings pages always say "managed by your admin") and anything Samsung itself blocks. The work side screen lists each
item as open or LOCKED (it reads the phone's real restrictions, so a phone-maker lock shows too).

Use: install the APK, open it, "Create the work side" (Android's own setup screens). Only ONE work profile per phone:
remove an Island/Shelter one first (their remove button, or Settings > Accounts and backup > Manage accounts > Work).
Then on the work side: add apps from the list (Add / Hide), install new ones from the briefcase Play Store. Pause all
work apps with Android's "Work apps" quick-settings switch.

## v1.8 the personal list really arrives on a Samsung (owner 2026-12-18, screenshot: "Still no whatsapp", "Island and shelter lists all correctly")
- 1.7 asked over the "share" bridge. On a real phone many apps accept "share anything" (Quick Share, Drive,
  WhatsApp), so the question could open a picker instead of reaching our helper: the list stayed built-in only.
- Island's code (oasisfeng/island, read 2026-12-18): it lists from the personal side (LauncherApps) and crosses
  sides with a private action + category through Android's forwarder (ShuttleCarrierActivity, CrossProfile.kt);
  it clones a Play Store app from the personal copy's files (EXTRA_APP_INFO), the same as our 1.7 Add.
- Now: a private action + private type that only Yours3D Work answers. FOUND on Android 16: a cross-profile
  filter added with FLAG_MANAGED_CAN_ACCESS_PARENT alone is silently dropped (not stored in
  package-restrictions.xml); with both flags it is kept. The app sets the link up itself when it is missing.
- The helper also accepts the request when Android's forwarder shows as the caller ("android", some phones),
  keeps its answer under ~400 KB (WEBP icons, names only if too big), and reports errors.
- The add card now says what happened: "N apps from your personal side" or why the personal side did not answer.
- Tested on the pretend phone: 13 personal apps listed; an app removed from the work side showed again, search
  "printalarm" found it, Add -> Install -> on the work side. 0 crashes, lint clean, 65 KB.

## v1.7 every personal app can be added (owner 2026-12-18: "There many apps mission when i click add app list whatsapp also")
- Why apps were missing: from the work side Android shows only the personal side's BUILT-IN apps. Apps from the
  Play Store (WhatsApp, WA Business, Instagram...) never appeared in "+ Add apps". And even if they had, Android
  lets only a phone-wide owner clone them in one step (`installExistingPackage`: "neither the device owner or
  affiliated user's profile owner"), so 1.4-1.6 could add built-in apps only.
- Fix: `Lister` (personal side, see-through, answers only Yours3D Work itself, switched off on the work side)
  sends the work side its app list: names, icons and where each app's install files are. The work side asks
  through the existing "share" bridge with a private type (`application/x-yours3d-applist`); a custom action
  set up with `addCrossProfileIntentFilter` was NOT forwarded on Android 16 (tested). "+ Add" on a Play Store
  app copies its files (base + split APKs) into an install session, like Shelter; Android asks Install once.
- Search also matches the package name: "whatsapp" finds "WA Business" (com.whatsapp.w4b).
- Tested on the pretend phone (Android 16): an app installed only on the personal side appeared in the list,
  search by package found it, Add -> Android's Install -> on the work side (user 10 installed=true). 0 crashes,
  lint clean, 65 KB.

## v1.6 the Yours3D logo (owner 2026-12-18: "Please change the logo use yours3d logo with some creative added")
- App icon = the website's brand mark (the "3D Layer Y", `icon/yours3d_mark.svg`, copied from the website's
  public/brand/mark.svg) unchanged in the middle, plus: a warm gold glow on the dark tile, a gold orbit ring that goes
  behind the Y's arms and in front of its stem with a little planet on it, a big and a small twinkle star, three faint
  stars. Also a monochrome layer for Android's themed icons. All made by `python icon/make_icon.py icon/yours3d_mark.svg
  preview.png` (writes res/drawable/ic_bg.xml, ic_front.xml, ic_mono.xml, y_mark.xml).
- Greeting card: the plain cube is now the Y on its dark tile, turning like a coin with a breathing twinkle; a tap
  spins it and throws the confetti.
- Checked on the pretend phone: icon in the app list (rounded tile), card turns and flips, no crashes.

## v1.5 fun and personal (owner 2026-12-18: "I want ui to be more good fun personlized and creative")
- **Top card** (Hero.java): "Good morning / afternoon / evening / Up late" + his name, the date and the number of work
  apps, a fun shop line, and a turning Yours3D cube on the theme's gradient. Tap it: confetti, a fast spin, a new line.
  Installing an app also throws confetti. It moves only ~2.6 s after opening or a tap, then stands still (battery).
- **Make it yours** card: name for the greeting (24 characters, kept only on the phone), six colour themes (Marigold,
  Ocean, Coral, Mint, Violet, Lime: the whole app follows, gradient buttons and section bars), Small or Big icons
  (4 or 3 per row).
- **Most used**: up to four big cards of the apps he opens most from here, in each app's own colour, with the count
  (counted on the phone only, prefs "use").
- App tiles sit on a soft pad in the icon's own colour, pop in one after another and squash/bounce when pressed.
- Fix: the Sharing card no longer crashes the screen when Android has not loaded the work side's admin yet.
  (Found on the pretend phone after a hard shutdown: Android dropped the admin at boot; a clean restart brought it back.)
- Tested on the pretend phone: name, Ocean/Violet/Marigold, big icons, Most used, confetti, no crashes; lint clean, 53 KB.

## v1.4 apps first, install and uninstall (owner 2026-12-18: "Yes apps first and add install apk and uninstall")
- The work side opens on the app grid (tap opens, hold for: Open, Pin to home screen, Uninstall work copy, Take off).
  Below it: **+ Add apps** and **Install APK file**, then Lock (Lock work now, Set work lock), Sharing, and one closed
  **Freeze and work hours** section at the bottom (day ring, Freeze all / Wake all, hours, days, freeze again).
  Owner: "I won't be using freezer much ... don't add freeze thing everywhere": the icon long-press menu now only has
  Lock work, and the "always on" marks show only while work hours are on.
- **Install APK file**: pick the file (Personal tab in the picker for downloads), Android asks "install this app?".
  First time only: Android asks to allow "Install unknown apps" for Yours3D Work; after allowing, tap Install APK file
  again (Android drops that first try). The app clears the work side's own "no unknown sources" lock first.
  An APK older than the copy already on the phone is refused ("A newer version is already on this phone: use + Add apps").
- **Uninstall work copy**: removes the app and its work data from the work side only; the personal copy stays.
  Android asks once. Apps that are part of the phone can only be taken off (hidden).
- New permissions: REQUEST_INSTALL_PACKAGES and REQUEST_DELETE_PACKAGES (they only let the app ask Android; Android
  shows its own confirm each time). Still no internet permission.
- Tested on the pretend phone (Android 16, real work profile): installed Print alarm 3.4 into the work side (tile
  appeared at once), uninstalled it (work gone, personal 3.3 stayed), older 3.2 file gave the message, no crashes.

## v1.3 look and extras (owner 2026-12-18: "Make the ui cool and creative and add any needed and also advanced options which makes easy and upgrade quality of life")

- Dark look. The day ring: 24 h, midnight at the top, today's work hours in gold, frozen hours with ice flakes, a dot
  for now, OPEN / FROZEN in the middle with "freezes at 23:00, in 5 h 41 min". Winds in once, then redraws once a minute
  only while on screen.
- Work apps in a grid: frozen = grey under ice with a snowflake, ALWAYS ON = gold bolt. Tap = open (a frozen app wakes
  first). Hold = a bottom sheet: open, freeze / wake and keep awake, always on, pin to home screen, take off.
- Filters All / Frozen / Always on with counts, search, "Add apps from your personal side" folds open.
- Work days (S M T W T F S): a day off keeps every work app frozen all day (hours past midnight belong to the day they start).
- Freeze again after use (default on): apps woken with one tap freeze again in Android's idle time (JobScheduler, idle
  + persisted; no extra wake-up).
- Pin a work app to the home screen: one tap wakes and opens it (`Go`, not exported: only the home screen starts it).
- Long-press the app icon: Freeze all, Wake all, Lock work (dynamic shortcuts).
- Lock work (DevicePolicyManager.lockNow, `force-lock` in device_admin.xml). Without a separate work lock it opens the
  set-lock screen instead of locking the whole phone. A work side made by v1.2 or older cannot lock: Android keeps the
  admin rights it was made with (tested: "No active admin ... for policy force-lock"); one made with 1.3 can (tested:
  deviceLocked=1).
- Organisation name "Yours3D" (Settings shows "managed by Yours3D"). After every update everything is opened again.
- Tested on the pretend phone with a real work profile: freeze -> iced tile; tap -> woken and opened; idle job -> frozen
  again; day off -> all frozen but the print alarm, back on -> woken; pin dialog; shortcuts listed; lock; personal side.

## Battery (owner 2026-12-18: "Also check for battery usage and optimization"; measured on the pretend phone, Android 16, with a real work profile)

| What | Measured |
|---|---|
| v1.1 freeze = suspend (grey icon) | A suspended work app STILL woke at its alarm and ran; only its screen and notification were blocked. No battery saved. Hail's docs say the same. |
| v1.2 freeze = hide (as Island and Shelter do) | Its alarms were deleted at once (2 -> 0) and it did NOT wake at its time. Icon goes away; data and accounts are kept; Unfreeze brings it back. |
| Moving from v1.1 | Apps v1.1 froze (suspended) are hidden by themselves after the update (tested with Clock). |
| This app itself | 2 planned wake-ups a day, only with work hours on (start and end; Android may run them up to 10 min late). 10 ms CPU in 5 min, screen off. Nothing runs in between. The app list (icons) is read only while the screen is open. |
| Re-checks the clock | phone restart, clock or time-zone change, app update; each runs once and ends. |

Hidden-freeze side effect: alarms and reminders a frozen app had set are deleted while it is frozen (most apps set them again
when opened). So the print alarm stays ALWAYS ON, and its menu says "Freeze (its pause alarms are deleted)".
The biggest saver is Android's own "Work apps" switch in quick settings: it stops the whole work side. Only Android and
the home-screen app may flip it, so this app cannot do it on a clock.

Build: `python tools/workspace_app/build.py` (key once with `--new-key`; key in ~/Documents/workspace-app-key, OUTSIDE
the repo; APK in C:/Android-build/out, never in the repo). No phone permissions. Status 2026-12-18: v1.3 (new look, work days, tap to wake, freeze again, pins, lock), tested on the pretend phone. v1.2 (freeze by hiding: no battery while frozen) tested on the pretend phone with a work profile. v1.1 (freeze, work hours, separate work lock, widgets, calendar, search) built, lint clean,
checks PASS; NOT yet run on a phone.

## v1.9 (owner 2026-12-19, via the figurines session)
- Print alarm pinned as one wide card above Most used (it is what he checks most at night).
- The phone's own apps Android copies into the work profile (Android Auto, Digital Wellbeing, Galaxy Store,
  Google: `Main.NOT_WORK`) are left out of the grid; "Show N hidden apps" under the grid and search still find
  them; hold any app for "Hide from Work apps" / "Show in Work apps".
- No "N opens" under Most used, no "N work apps" in the header. Header and quote unchanged (his point 1 was "no").

## v1.10 (review fix 5)
- Freeze, Take off and Uninstall of Print alarm ask first ("Pause alarms will stop"); "Freeze all" never freezes
  it; its "Not always on" item is gone. The quick-settings tip says pausing work apps stops Print alarm too.
- A second installed copy is warned about inside Print alarm itself (Settings, "Print alarm is on both sides").

## v1.11 (owner 2026-12-20: "Access blocked by your IT admin" picking work photos in a personal app; "i don't want any kind of restrictions")
- Android's photo picker (PICK_IMAGES, and GET_CONTENT with CATEGORY_OPENABLE + a type, which Android 14+ sends to
  the picker) may now cross both ways: personal apps see work photos and work apps see personal ones.
- Pretend phone (Android 16): before, "Blocked by your admin: Accessing Work data from a Personal app is not
  permitted"; after the update (rules re-applied on MY_PACKAGE_REPLACED) both pickers switch sides both ways.


## Notification access on the work side: not possible (owner 2026-12-26 03:08 "It says notification access not available for apps in your work profile so add that feature to yours3d work")
- Android's own rule (NotificationListenerService page, read 2026-12-26): "The system also ignores notification listeners running in a work profile." No profile owner right changes it, so Yours3D Work cannot open it.
- Ways round, looked at and not built: a listener in the PERSONAL copy of Yours3D Work that wakes Print alarm on the work side. The two sides can only reach each other in the background with "connected apps" consent (profile owners are left out, from memory, not tested) or by opening a screen from the background (needs "display over other apps"). More permissions and less sure than an alarm should be.
- Answer: Print alarm belongs on the personal side. It then also rings while "Work apps" is paused.
