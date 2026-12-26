# Opus 5.6 for the figurine work (owner 2026-12-22: "use all features it provides so we can do better")

Source: Anthropic's announcement (anthropic.com/news/claude-opus-5-6, 21 Dec 2026), the developer guide, and our own tests on 2026-12-22. Only what matters for us.

## What it is
- Same price, same memory size and same limits as Opus 5.5.
- Anthropic says: "particular improvements in vision and spatial awareness", much better at producing 3D models. Their numbers, 5.6 against 5.5: CAD with tools (BenchCAD 2.1) 91.4 % / 65.3 %, agentic coding (FrontierCode 2.0) 57.6 % / 47.3 %, spatial robotics (RoboDojo Sim) 82.2 % / 39.4 %; "does more to check its work". Testers: finds more bugs, also more false positives (= what we measured below). No accuracy number for looking at pictures. (Corrected the same evening: my first version had read only the developer guide, which lists no new picture feature.)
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

## What it gave us the same evening (code + 3D)
| Found by reading our own scripts | Was | Now |
|---|---|---|
| `patch3mf.py` | a repainted spot got the head that prints MOST of that colour; colours change heads at pauses (lady: black low = one head, hair = another) | the head of that colour at that height; a colour without a head is refused |
| `check_ready.py`, `slice_cli.py` | if the slicer failed, an old slice in the folder could pass | old slices are removed first, the slicer's exit code counts |
| `publish_file.py` | leaving out `--pauses` wiped them on the website = silent alarm; exit 1 for unrelated problems | refuses unless the pauses match the file; reads back from the website; atomic list |
| `set_tower_back.py` | default place was still behind the figure | left, x 15 y 150 (since 2026-12-27: behind, x 119 y 188) |
| gate slicing (`fig.py gate --slice`, fragile gate `--slice`) | broken since Orca 2.5.3 (11 Dec) | slices with the owner's own Snapmaker Orca, placement worked out from the G-code |
Tests: `scripts/selftest_ready.py` 17 / 17 (the old scripts fail 8 of 14), `selftest_gate.py` 19 / 19 (was 15 of 16, then a crash), `selftest_fragile.py` 32 / 32.

**Repair of a marked spot** (`scripts/qa/spot_fix.py` + `scripts/auto/fix_spot.py`), measured on 109 old circles (`scripts/qa/circle_recall/hint_score.py`, `fix_score.py`):
- fully by itself: NO gain (wrong paint inside the circles 149 -> 151 mm2, and it moves paint the owner had accepted). The clay does not know which side is right. Do not try again without new information.
- when the reviewer names the right colour at 1 / 2 / 3 points: 147 -> 105 / 75 / 62 mm2. On the lady 5 spots right at the first try in 5 s (hand-made repair: same within 0.5 mm2 on three, tidier on one).

## So, how we work now
0. A new Tripo model: `scripts/qa/model_look.py` (8 sides, clay | texture) and close-ups of every hand BEFORE it is accepted. After the review of a coloured model: `spot_fix.py sheet` -> name the colours -> `spot_fix.py apply` -> look.
1. Before pictures go to the owner: `auto_review.py MESH OUT --pal JOB.yaml --top 40` (14 s on a 0.7 M-face figure), look at every sheet, then look at each
   suspicious spot from normal angles (yaw all round, elev -20..40) before calling it a fault: most hits sit in deep folds.
2. The session does the work itself; Fable only if the owner asks.

## First two models made with the new steps (2026-12-22 evening)
Saint (order 52, semi-real) and hugging couple (order 53, Pixar): body colours in 17-19 s with `tex_cut.py`, then named points for what the texture had wrong, eyes with `eye_cut.py`, checks side by side. Both have pictures the same evening as the Tripo model; nothing hand-traced. Judged by the owner: not yet.
