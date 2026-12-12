---
name: paint-fix-patch-ready
description: Paint-only fix on an accepted READY 3MF = repaint triangles inside that file + one slice check, never a full re-export
metadata:
  type: feedback
---

Owner 2026-12-12 (elf lower lashes): "when i open in slicer and touch and fix that lower lashes with paint in slicer it's 2-3 minutes but when you just fix that small part it's 30minutes? You should be faster using all cpu gpu ram".

**Why:** re-exporting 3 M faces + re-applying tilt/blockers/supports/solid band took ~25 min for a 9 k-face colour change.

**How to apply:** when only colours change on a file whose geometry is accepted, patch the paint_color attributes of the matching triangles directly in the READY 3MF (match by position, like projects/anime_elf_staff/work/tools/a20_block_tunnel.py), keep every other setting, run check_ready once. Target: minutes. Owner confirmed the same day: "Yes from next don't do from scratch use which was already built" - applies to ANY small change on a built file: start from the existing READY/project, change only what changed. Related: [[ready-files-fast]].
