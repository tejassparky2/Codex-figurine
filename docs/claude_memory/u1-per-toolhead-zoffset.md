---
name: u1-per-toolhead-zoffset
description: Snapmaker U1 prints with gaps after a firmware update — the fix is per-toolhead z_offset in printer.cfg, not calibration
metadata:
  type: project
---

On 2026-09-16 the Snapmaker U1 started printing every model with gaps between
lines — nozzle depositing from too high — immediately after firmware 1.6.0.

**Root cause:** `printer.cfg` holds a SEPARATE `z_offset` for each toolhead
(`[inductance_coil extruder]`, `extruder1`, `extruder2`, `extruder3`, plus a
global) — six occurrences in total. The update left them inconsistent
(e0 was -0.05, e1 was 0). Editing only e0 did nothing when the print ran on a
different head, which is why the setting appeared to be ignored.

**Fix:** set all four toolhead `z_offset` values to the same corrected number
(-0.25 worked), via http://<printer-ip> -> Advanced Mode -> Calibration ->
printer.cfg, then SAVE & RESTART. There is no `SAVE_CONFIG` block at the bottom
of this machine's config, so file values are live.

**What did NOT help, and why:** firmware rollback (reverts code, not stored
values), factory reset, repeated auto bed levelling, manual bed levelling,
changing filament, washing the plate, both 0.16 and 0.20 mm profiles. The
auto-calibration routine recomputes the same wrong value every time, so anything
that ends in "re-run calibration" reproduces the fault.

**How to apply:** do NOT run auto Z-offset calibration after fixing this — it
overwrites the working values. Keep a backup of printer.cfg. If prints suddenly
gap again, check all six z_offset entries before anything else.

**2026-12-16:** owner updated the U1 to firmware 2.2.0 (seen on the screen at 37 %), right before the serpent seat print.
If prints gap after this date, check the z_offset values first. New in it: Nozzle Clumping Detection (reminder only) and
Motor Vibration Compensation (off until calibrated in Settings > Device Calibration).

**2026-12-19 head-pick retries (heads 3+4) after 2.2.0:** log line "Failed to switch extruder, retrying" = the firmware's pogo-pin contact check on pick-up (retries up to 2 more times, so it succeeds on the 3rd). Started 12-18 ~04:00, ~32 h after the 12-16 update; clean before. Fixes users report: clean the 3 pogo pins on top of the head + the carriage contacts, grease the 3 magnetic points (Snapmaker grease), recalibrate pick/park position from the screen, belt tension. Count it with scripts/printer_status.py --toolchange.

**2026-12-19 config check (read-only backup in ~/.config/yours3d/printer_cfg_backup/):** after 2.2.0 the four z_offsets read -0.05 / 0 / 0 / 0 again (the September -0.25 fix is gone; printer.cfg was replaced). Prints since 12-16 had no gap report, so left alone; if gaps appear, this is the first check. Do NOT run auto Z-offset calibration.
