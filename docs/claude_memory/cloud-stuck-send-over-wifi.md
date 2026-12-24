---
name: cloud-stuck-send-over-wifi
description: U1 stuck on "downloading" = Snapmaker cloud slow; restart the printer or copy the G-code straight over Wi-Fi with match_loaded.py, never start it myself
metadata:
  type: reference
---

2026-12-22: the U1 sat at "downloading 20 %": the cloud gave it 12-18 KB/s, normal jobs take 30-84 s; Wi-Fi and internet were fine. The owner restarted the U1 and said "send over wifi".

**How to apply:** only when he says "over wifi" ("send lady to print" meant the 3MF: "Just give me in pc i myself will slice and send", 2026-12-24). `scripts/match_loaded.py READY.3mf OUT.3mf ORDER` puts the file's colours in the order of the loaded spools (read them from Moonraker `print_task_config`), then check_ready + readback, then upload to `http://<U1>:7125/server/files/upload` with `print=false` (recipe in SESSION_LOG 2026-12-22 19:05, 49 MB in 31 s). He starts it on the screen. Correct the website pause layers if the slice changed them. See [[spool-swap-list]], [[pause-alarm-at-pause-time]].

The uploaded file must be called `<print name>_PLA_<time>.gcode`: `f4-mom2_wifi_8h8m.gcode` matched no website piece, so the alarm app got no live times (found 2026-12-23).
