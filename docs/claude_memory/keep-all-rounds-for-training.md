---
name: keep-all-rounds-for-training
description: owner 2026-12-23 + 2026-12-28 - printed models are not needed, keep only learning, tools, methods, solutions; last print file + Tripo original stay for reprints
metadata:
  node_type: memory
  type: feedback
---

On 2026-12-23 the owner said: "I think we don't do any ml training or anything so delete all already printed models but keep all tools lessons and things we need for future models". This replaces the 2026-12-14 rule (never delete old rounds, they are training data).

**Why:** the 454 GB disk keeps filling up (8.5 GB free that night) and the ML training never happened.

On 2026-12-28, asked again before a delete: "What i do with old already printed models just keep learning and how we solved made coloring not models" and "Keeps tools leaning finding improvement methods solutions". Deleted that day: 91 GB.

**How to apply:**
- Before a delete, look for the learning inside the list: his own corrections and before/after pairs (`codex 3d model color/real_truth`: saint_circles, groom_owner_repaint, bride_clean_round) and the circle test meshes stay.
- After a job is PRINTED, its working meshes, packed meshes and slices may go: `scripts/clean_printed.py` writes the exact list; `--delete LIST --yes` only after his yes to that list.
- Always stays: scripts, notes, lessons, pictures, art, customer input, Tripo originals (paid), the newest print file of every piece (for a reprint), and the meshes that tools and tests name.
- Jobs not printed yet keep everything.

Related: [[pack-meshes-after-rounds]], [[no-open-rows-before-sending]].
