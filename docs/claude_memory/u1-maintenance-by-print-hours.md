---
name: u1-maintenance-by-print-hours
description: U1 maintenance is counted in print hours (scripts/print_hours.py, docs/print_log.json), not dates; log every print the owner reports
metadata:
  type: feedback
---

Owner 2026-12-12: "You slice print right that gives you how many hour print takes and I always said you what printed and what next" -> remind U1 maintenance by print hours.

**Why:** the U1 runs near-nonstop; dates do not match wear, the sliced times do.

**How to apply:** whenever the owner says a print started/finished/failed or what prints next, run
`scripts/print_hours.py add JOB HOURS --file F --status printing|planned` or `mark JOB printed|failed` (hours from the
check_ready log: `print_hours.py hours LOG`), then `print_hours.py status`; when anything says DUE NOW, tell the owner
with the steps. When they say maintenance is done: `print_hours.py done regular|quarter|pogo`. Intervals 300 / 1000 /
1500 h (Snapmaker U1 Core Components Maintenance Guide, halved for heavy use). Commit + push docs/print_log.json.
LOW PRIORITY (owner 2026-12-12: "If it makes you forget other things then no need it because coloring is v import"): one log line at the END of a turn, never in the middle of colour work, never at the cost of any colouring rule. The date-based task "u1-maintenance-every-2-weeks" is paused. Related: [[printer-snapmaker-u1]].
