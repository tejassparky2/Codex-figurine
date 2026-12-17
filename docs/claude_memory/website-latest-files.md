---
name: website-latest-files
description: Every time a print file or base is SENT, the website piece and docs/print_files.json must point to that newest file at once - one command, scripts/publish_file.py set (owner 2026-12-18)
metadata:
  type: feedback
---
When a new version of a print file is sent (v2 bride, a rebuilt base, a patched READY), replace the old one on the website straight away: `python scripts/publish_file.py set JOB/PIECE FILE --printer U1|A1 --hours H --grams '{...}' --pauses '[...]'`. It updates `docs/print_files.json` (what the website's Open link opens) and the website piece (ready, hours, grams, pauses), then runs `publish_file.py check`.

**Why:** owner 2026-12-18: "Always replace with latest new files in website" (after bust bride v2 replaced v1).

**How to apply:** never hand-edit the list or POST by hand. Move the superseded file into an `old/` folder next to it. `publish_file.py check` must say OK before closing a turn that sent files. See [[open-print-file-from-website]], [[slice-only-after-approval]].
