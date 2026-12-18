---
name: printer-firmware-wait
description: Printer firmware (U1, A1) - wait 2-3 weeks after a release and read the forum before installing; never in the middle of an order run
metadata:
  type: feedback
---

Owner 2026-12-19, after U1 2.2.0 (installed 12-16, 9 days after its 12-07 build) was followed by head-pick retries on heads 3+4:
"that's why I should not update and wait at least 2-3 week before doing".

**Why:** a fresh printer firmware cost him reliability twice (1.6.0 in Sept: z_offset gaps; 2.2.0 in Dec: pick retries), and the printers
run customer orders back to back.

**How to apply:** when a printer firmware update shows up, say how old the release is and check the Snapmaker/Bambu forum for problems;
recommend installing only after 2-3 weeks with no bad reports, and only between orders. Back up the printer config first
(~/.config/yours3d/printer_cfg_backup/, read-only GET). This overrides [[keep-tools-latest]] for printer firmware. See [[u1-per-toolhead-zoffset]].

**Owner 2026-12-19, later:** "I will stay in single version until any big thing changed in firmware update". Stay on the installed firmware (U1 2.2.0.262); do NOT suggest routine updates. Mention a new release only when it brings a big change he needs (a fix for a fault he has, or a major feature), still after 2-3 weeks of clean forum reports, between orders, config backed up first.
