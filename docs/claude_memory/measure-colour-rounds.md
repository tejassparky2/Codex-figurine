---
name: measure-colour-rounds
description: "Colouring rounds must be measured (leak score + owner's circled spots re-rendered) before sending; owner hates many rounds"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-01T15:23:21.222Z
---

Before sending any colour round to the owner, measure it: run `leak_score.py`, render every spot the owner circled last time (`spots.sh` / `quick_view.py --view`, seconds on the GPU), and check each spot is visibly fixed. Turn new circles into `corrections.json` lines via `pick.py` instead of writing a new heuristic. Log every experiment with its score (`color/experiments/LOG.md` in the job).

**Why:** family 70th (2026-12-01) took 6+ rounds and 6 hours; the owner asked "anything wrong with our workflow?". Root cause was a front-view design patched by many threshold passes, with no metric, so fixes regressed elsewhere. The measured loop (3D crease graph cut + lock-tip rule + corrections) fixed in one round what heuristics had missed for five.

**How to apply:** colour once, by geometry/object (see report `reports/Leak free figurine colouring methods.md`), regularise with the 3D crease cut, keep Cycles renders for the customer only, use fast GPU views for checks. Related: [[keep-improving-coloring]], [[verify-before-declaring-done]], [[learn-from-gemini-neon]].
