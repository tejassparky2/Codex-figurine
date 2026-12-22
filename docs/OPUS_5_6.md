# Opus 5.6 for the figurine work (owner 2026-12-22: "use all features it provides so we can do better")

Source: Anthropic's model guide for 5.6 plus our own blind tests on 2026-12-22. Only what matters for us.

## What it is
- Same price, same memory size and same limits as Opus 5.5. The guide lists NO new picture feature over 5.5.
- It follows written rules more literally, so an old or contradicting rule does more harm: one rule, one place, delete the old one.
- It may treat another agent's warning as an order and stop, or write too short. Neither is an owner's instruction.
- Effort: start at medium; go higher only where a gain is measured.
- Fast mode is not listed for 5.6 (it exists on 5.5).

## Measured here
| Test | Result |
|---|---|
| Blind test on the owner's circles (first 80 spots, same sheets as 5.5), sure >= 2 | 5.6 calls 38/49 circled spots a fault (5.5: 31/49), but also 14/31 fixed spots (5.5: 6/31) |
| Same, sure = 3 only | 24/49 circled, 3/31 fixed (5.5: 14/49, 2/31) |
| Meaning | 5.6 is STRICTER, not proven sharper. Good for a "look again" list, still not a pass/fail gate |
| Tiny marks on a 2520 x 5880 sheet, which the model sees at 44 % | 47/47 specks of 3-6 px and 55/55 lines of 1-3 px found, 0 false: our big sheets do not hide faults that contrast; no tool change needed |
| Reviewer's camera | 28 of 246 test spots were not visible at all (a nostril instead of a tooth). FIXED in `scripts/qa/review_crops.py` |
| The 36 spots it redrew, blind, new order | circled 18/20 caught (5.5 with the old camera 6/20); fixed spots called fault 7/16 (2/16) |
| Same judge (5.6), the 12 of them seen both ways | circled 4/8 -> 8/8, fixed 0/4 -> 2/4: the gain is the camera, not the model |

Limits: one judge, small numbers, and some "fixed" meshes still had real faults there, so the false alarms are an upper bound.

## So, how we work now
1. Before pictures go to the owner: `auto_review.py MESH OUT --pal JOB.yaml --top 40` (14 s on a 0.7 M-face figure), look at every sheet, then look at each
   suspicious spot from normal angles (yaw all round, elev -20..40) before calling it a fault: most hits sit in deep folds.
2. The session does the work itself; Fable only if the owner asks.
