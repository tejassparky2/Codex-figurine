---
name: opus-5-6-measured
description: "Opus 5.6 (owner switched 2026-12-22): Anthropic claims better 3D, spatial and code work; ours: stricter reviewer, 5 real bugs found in our print scripts, spot repair with named colours; docs/OPUS_5_6.md"
metadata:
  type: project
---
Owner 2026-12-22: "i switched from opus 5.5 to newer version 5.6 use all features it provides so we can do better".

Facts and our own blind tests are in `docs/OPUS_5_6.md`. Short: 5.6 catches more of his circles (38/49 against 31/49) but raises more false alarms (14/31 against 6/31). The bigger win was our tool: the automatic reviewer could not see 28 of 246 spots; fixed in `scripts/qa/review_crops.py`.

The same evening it found real bugs by reading our print scripts (wrong head after a pause, old slice accepted, pauses wiped on the website), all fixed with tests (`scripts/selftest_ready.py`). Spot repair works when the reviewer names the colour (`scripts/qa/spot_fix.py`), not blind.

**Why:** he asks for real gains, not claims; never tell him a newer model is better without a number.

**How to apply:** on every model change re-run the blind sheets (`projects/_perfect_colour_review/work/auto_review/judge`) before saying anything about quality. Run `auto_review.py --top 40` before pictures go out, and check each hit from normal viewing angles. 5.6 follows written rules literally, so remove outdated rules instead of adding notes beside them. Related: [[fable-improves-opus-runs]], [[auto-check-before-sending]].
