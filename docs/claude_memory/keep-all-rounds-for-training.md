---
name: keep-all-rounds-for-training
description: REPLACED 2026-12-23 - owner: no ML training, printed jobs' models may go; keep tools, lessons, last print file, Tripo originals
metadata:
  node_type: memory
  type: feedback
---

On 2026-12-23 the owner said: "I think we don't do any ml training or anything so delete all already printed models but keep all tools lessons and things we need for future models". This replaces the 2026-12-14 rule (never delete old rounds, they are training data).

**Why:** the 454 GB disk keeps filling up (8.5 GB free that night) and the ML training never happened.

**How to apply:**
- After a job is PRINTED, its working meshes, packed meshes and slices may go: `scripts/clean_printed.py` writes the exact list; `--delete LIST --yes` only after his yes to that list.
- Always stays: scripts, notes, lessons, pictures, art, customer input, Tripo originals (paid), the newest print file of every piece (for a reprint), and the meshes that tools and tests name.
- Jobs not printed yet keep everything.

Related: [[pack-meshes-after-rounds]], [[no-open-rows-before-sending]].
