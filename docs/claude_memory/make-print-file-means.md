---
name: make-print-file-means
description: "make print file" from the owner = the WHOLE chain (leak + bare-edge fixes, fragile fixes, strength, our settings, painted supports), never just an export
metadata:
  type: feedback
---

Owner 2026-12-17: "If I say make print file it means leaks check and fix uncolored eged fix frglie fix all parts strong to ship and remove supporte and all our print settings and support paints".

Order of work, all of it unasked:
1. `scripts/qa/leak_sheet.py` (head, body, zooms); fix colour leaks and uncoloured edges; look again until clean.
2. fragile check (`fragile_gate.py --slice`) + `necks.py` sections; strengthen what is thin, hidden from the front; solid boxes inside thin limbs.
3. our settings: 0.16 mm everywhere, straight or -45 by the stop rule, gyroid 10 %, easy supports, pauses recomputed at the print angle.
4. support paint: enforcer on the base of tilted files, blockers on face / hands / thin parts.
5. `verify_3mf`, one `check_ready`, read the file's own paint back and look at it.
6. pictures to the owner, print file only after his OK.

**Why:** files were sent that still had bare hair tips, ragged edges or thin glasses.
**How to apply:** read the job's log first: some gaps are his wishes (Krishna: moustache must NOT join the beard). See [[leak-check-every-print-file]], [[strong-hidden-from-front]], [[fragile-check-once]], [[open-print-file-from-website]], [[no-open-rows-before-sending]].
