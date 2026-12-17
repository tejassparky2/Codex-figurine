---
name: log-every-circle
description: Owner 2026-12-18 "Always log all circles and fix i say so we can automate it": every circled picture + his words + the fix goes into the circle log the same turn
metadata:
  type: feedback
---
Every time the owner sends a circled picture (or names a fault in words), the SAME turn:
1. save the picture as `projects/<job>/<round>/renders/owner_circles_<round>_<what>.jpg` (local only, never pushed);
2. append one row to `docs/CIRCLE_LOG.md` (pushed, no images, no customer names): date-time, job, round, mesh path, what he circled (place + fault type), his exact words, the fix (script + what changed), and whether our checks had caught it before he did;
3. after the fix, add the circle to the circle-recall harness (`scripts/qa/circle_recall/`) so every auto checker is scored on it.

**Why:** the owner wants his manual review automated (2026-12-18, Fable auto-reviewer task); circles from 12-17/18 were logged only in words, so the harness never learnt from them.
**How to apply:** treat a circle like a failing test: log it, fix it, and keep it as a test case. Related: [[measure-colour-rounds]], [[auto-check-before-sending]].
