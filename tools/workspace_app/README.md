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
the repo; APK in C:/Android-build/out, never in the repo). No phone permissions. Status 2026-12-18: v1.2 (freeze by hiding: no battery while frozen) tested on the pretend phone with a work profile. v1.1 (freeze, work hours, separate work lock, widgets, calendar, search) built, lint clean,
checks PASS; NOT yet run on a phone.
