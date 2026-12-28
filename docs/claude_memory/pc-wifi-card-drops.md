---
name: pc-wifi-card-drops
description: "The PC's Wi-Fi card (MediaTek MT7921) crashes and vanishes until its power is cut; then both printers look unreachable though they print on. Fix now: hibernate (shutdown /h); for good: LAN cable or another Wi-Fi card"
metadata:
  node_type: memory
  type: project
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-25T18:22:16.610Z
---

Owner 2026-12-25 23:50: "the wifi getiing vanshed from my pc completly the wifi option will not be there and pc go ouffline and it fixes after i restart pc this is old problem".

Windows log: `mtkwlex 5002` + `NDIS 10317` "the miniport has detected an internal error" = the card's driver gives up. On 25 Dec 2026 at 22:47, 22:52 and 23:27, before that on 21 Dec. No setting is left to change: PCIe link power saving off, Wi-Fi at maximum performance, U-APSD off were already set, driver 3.0.1.1338. The same laptop family is reported with the same fault; only cutting the card's power brings it back (hibernate or a full shut-down), a new card is the real repair (Intel AX210, not AX201 / AX211).

**Why:** while it is gone the U1 watch, the website bridge (alarm updates) and this chat are blind; the prints go on.

**How to apply:** `watch_u1.py` says "printer not reached" -> first look at the Wi-Fi events of the PC, never tell him the printer has stopped. Advice given: `shutdown /h` + power button (30 s, programs stay open), a LAN cable for the nights, USB Wi-Fi adapter (from Rs 595) or a new card. Since 2026-12-26 there is `Desktop\WiFi Fix` (repo `scripts/wifi_fix/`, README): auto fix ON since 2026-12-26 01:31, wake from hibernation by timer tested OK (127 s), `Fix WiFi.bat`, `Test wake up.bat`; read `C:\ProgramData\WiFiFix\log.txt` to see which step helped. Also gone 26 Dec 01:14. Change no Windows setting without his yes. Related: [[pause-alarm-at-pause-time]].

**2026-12-26 03:44: first real crash with the auto fix on: it repaired itself in 48 s ("restart the slot of the card"), no hibernate.** Read `C:\ProgramData\WiFiFix\log.txt` before saying anything about a drop.

**2026-12-28 owner: "The wifi script failed it kept saying wifi is good even when it's not".** The script believed the adapter status of Windows ("Up") while the driver hung; the wake test then froze the PC (blue screen 19:34). Rewritten: good = the router or the internet answered twice; a hung step = restart box, no hibernation. New copy on the Desktop, he must run "Auto fix ON (run once).bat" once more. 14 of 20 crashes came in the last 24 h: the card is dying, push the USB stick / LAN cable.
**Lesson:** a check must test the thing itself (does it answer?), never a status flag, and every step needs a time limit.

**Measured 2026-12-28:** since 7 Dec 19 crashes in 167 h on the 2.4 GHz network, 1 in 353 h on 5 GHz (clue, not proof). Keep the PC on 5 GHz; next steps driver roll back, USB stick (he buys a Zebronics 2.4 GHz stick 29 Dec), Intel AX210. 5 GHz network put first on his yes (28 Dec 20:15); Wi-Fi driver 3.0.1.1338 is already the newest for this card; Bluetooth 1.3.17.169 and the new auto fix installed 28 Dec 20:14.
