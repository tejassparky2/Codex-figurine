---
name: owner-rules-checker
description: every rule the owner says about a print file goes into docs/OWNER_PRINT_RULES.json the SAME TURN (scripts/owner_rules.py add); check_ready.py tests all rows and publish_file.py sends nothing without a PASS
metadata:
  type: feedback
---
Owner 2026-12-27: "Why you make error even after I said you please add everything i say to you checker you did forget many times and I am failing because of it and can't trust you anymore".

**Why:** his rule "tower behind" (20 Dec) was only a note; I put the tower on the left, no check looked, and the saint failed twice (about 9 h of printing lost, one day before its date). A note is not a check.

**How to apply:**
- New rule, correction or complaint about a print: in the same turn `python scripts/owner_rules.py add ID ON "his words" "rule in short"`. It blocks every file at once as a "look" row; then write the test (function in `scripts/owner_rules.py`, `check: auto:NAME`) and a case in `scripts/selftest_owner_rules.py`.
- His newest words change a rule; an answer about one job ("all three") does NOT change a standing rule. Two of his sentences against each other = ask him.
- "Look" rows: really look, write what was seen, with the picture. Never answer them by script.
- A file reaches him only through `publish_file.py set` (website + PRINT NOW); send in chat only a file that `owner_rules.passed()` accepts.
- Not covered by it: pictures, colouring rounds and Tripo models; there the lists in docs/LESSONS_ALL.md and `face_lines.py` count.
Related: [[make-print-file-means]], [[no-open-rows-before-sending]], [[prime-tower-back-wide]].
