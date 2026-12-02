# Family 70th, round 15 (Fable)

Input: `color_r14/final_r14b.npz` (round 14 plus Opus's boy back hairline). Output: **`color_r14/final_r15.npz`**
(`v, f, l, parent`), 6,834,330 faces, every edge shared by exactly two faces, each person only in the colours they own.
`protect_r15.npy` marks the designed faces (eyes, brows, teeth, frames). Nothing in `color/`, `models/` or `renders/`
was changed. Rebuild: `bash color_r14/run_r15.sh`.

## How round 14 got so much better (for the owner, in plain words)

- Before round 14 the colours were read from the picture painted on the model. That picture has shadows and soft
  edges, so colours ended up beside the feature they belonged to.
- Round 14 reads the SHAPE of the model instead. The 3D model already has every feature sculpted crisply: the
  eyeball between the lids, the lashes, the raised brows and sideburns, the teeth behind the lip edge, the hair
  standing above the skin.
- Each feature is measured with its own rule. An eye is "the round eyeball surface between the lids". A brow is "the
  raised strip above the eye". Teeth are "what lies behind the lip edge". Hair ends "at the foot of the hair".
- Left and right are measured together, so both eyes of a person get the same size and the same iris.
- The colour edge is then cut INTO the mesh along that outline. An edge is one clean curve, not a row of triangle
  teeth.
- Every stage is looked at from the front, both sides, the back, above and below, next to the grey sculpt. A
  change that looks worse than before is thrown away.
- Numbers back it up: small stray colour islands on the whole model went from 479 to 2, and edge raggedness from
  38.5 to 23.

## What round 15 changes

| Circle | What you saw | What round 15 does | Result |
|---|---|---|---|
| Inner eye corners, all 12 eyes (r15-gm-2, r15-dad-1, r15-dad-2, r15-girl-3, r15-mom-3) | The iris sat against the nose-side corner; no white there | The iris is a little smaller (0.46 of the opening height, was 0.50) and is moved until at least 0.55 mm of white (0.44 mm on the children) is left between it and the inner corner. The corner itself is traced sharper (it was rounded off by 0.3 mm, now 0.12 mm). Same rule on every eye. | Fixed on all 12 |
| Lashes and outer corners (r15-girl-3, r15-mom-3) | The lash teeth made a ragged tuft with skin dots | The lash is one solid stroke: the even band plus a smooth wing over the sculpted lash teeth | Fixed on all 12 |
| r15-gm-1, grandma's temple | A skin wedge with sculpted hair strands in it | The silver edge is re-cut on the sculpt (geometry only) and now ends at the outermost strand | Fixed |
| r15-mom-2, mom's brow under the lock | The brow stopped bluntly at the hair | The art shows the whole brow in front of the lock. The sculpt has it too: a thin tail running along under the lock, which round 14 left skin. It is now black; the brow is 9.0 mm long (the other one 9.35 mm). | Fixed |
| r15-mom-4, under mom's teeth | A white rim on the lower lip | The white had been taken down to the lower lip line, so the dark gap under the teeth was white too. Now only the teeth are white; the lower edge follows the tooth tips. | Fixed |
| r15-girl-2, the girl's brow and the lock | A dark piece joining brow and hair | A hair strand tip ends ON the brow in the sculpt. The tip is trimmed back 0.7 mm so skin shows between brow and hair. The small bump on the brow's top edge is still there: it is sculpted. | Improved, not perfect |
| r15-mom-1, mom's temple | A stepped edge | The edge already sat on the sculpt; it is smoothed (0.35 mm) | Smoother |
| r15-girl-1, the girl's forehead lock | A speckled edge | Same: smoothed (0.35 mm), the edge stays on the lowest strand | Smoother |
| r15-girl-4, the girl's temple by the ear | Hair edge in front of the ear | Edge smoothed only. The sculpt has hair wisps in front of the ear that are still skin colour. | NOT fixed, see below |
| r15-mom-5, white by the hair tip on mom's shoulder | White patch on the strap | Kept white, edge smoothed. It is the top white stripe of the designed stripe cuts; the red neckline band is above it. | Your call, see below |

Before/after of every circle: `report_r15/circles_r15_before_after.jpg` (one file each: `report_r15/circle_<id>.jpg`).

## Pictures

- All 12 eyes, round 15: `report_r15/eyes_r15.jpg` (round 14 for comparison: `report_r15/eyes_r14.jpg`).
- Heads, front and +-40 degrees: `report_r15/head_<name>.jpg`.
- Turnaround of each person, 8 angles plus high and low: `report_r15/turnaround/<name>_body.jpg` and `_head.jpg`.

## Eyes in numbers (mm)

| Person | Opening R (w x h) | Opening L (w x h) | Area R / L (mm2) | Iris r (round 14) | Dot r | Largest shift from the sculpted lid |
|---|---|---|---|---|---|---|
| grandpa | 7.92 x 5.28 | 7.95 x 5.28 | 31.44 / 31.44 | 2.43 (2.64) | 0.73 | 0.09 |
| grandma | 7.10 x 4.78 | 7.10 x 4.78 | 24.84 / 24.84 | 2.20 (2.39) | 0.66 | 0.18 |
| dad | 7.85 x 5.78 | 7.85 x 5.78 | 33.34 / 33.34 | 2.66 (2.89) | 0.80 | 0.14 |
| mom | 7.15 x 5.22 | 7.17 x 5.25 | 27.43 / 27.43 | 2.41 (2.62) | 0.72 | 0.11 |
| girl | 5.75 x 4.20 | 5.75 x 4.20 | 18.25 / 18.26 | 1.93 (2.10) | 0.58 | 0.08 |
| boy | 5.70 x 4.00 | 5.72 x 3.98 | 16.66 / 16.65 | 1.83 (1.99) | 0.55 | 0.08 |

## Numbers, round 14b -> round 15

| Measure | Round 14b | Round 15 |
|---|---|---|
| leak_score: small islands on faces | 2 (1.36 mm2) | 1 (1.36 mm2, a shirt button) |
| leak_score: small islands, whole body | 4 (2.66 mm2) | 2 (2.60 mm2) |
| leak_score: raggedness | 23.0 | 23.8 (mom 3.3 -> 4.1: the tooth edge now follows the tooth tips) |
| leak_score: colours a person does not own | 0 | 0 |
| circles.py fixtures passing (rounds 10-14, 127) | 51 | 56 |
| autocheck findings, six views | not measured (round 14 final: 686) | 690 |

Fixtures: 7 newly pass, 2 newly fail (r10-girl-1 on a 0.018 mm wiggle, r13-gm-7 because the two colours no longer
touch in the circle). Both look the same before and after: `report_r15/fixtures_newly_failing.jpg`. The 13 round-15
circles have no automatic expectation yet; they were judged by eye from the crops.

## Tried and thrown away this round

- A hair cut steered by "strand texture" (hair is ridged, skin is smooth). It flooded grandma's forehead and the
  girl's forehead with hair colour. Not used.
- The geometry-only cut on mom's and the girl's temples. It took the colour off real strands (girl) and cut a notch
  (mom). Only grandma's temple kept it.
- A ridge trace for the girl's temple wisps. It painted the rim of her ear black. Not used.
- The tooth trim on dad. It opened skin wedges between his teeth. His mouth is as in round 14.
- A longer brow re-trace for all 12 brows. It made several brows fatter. Only mom's left brow changed.

## Not fixed, and decisions for you

1. **r15-girl-4.** The sculpted wisps in front of the girl's ear are skin colour. The art shows hair there. They need
   an outline placed by hand; my two automatic attempts were worse than leaving them.
2. **r15-mom-5.** In the art the strap at the shoulder is pink (red). On the model the white piece is the end of the
   top white stripe. Making it red is a one-line change if you want the strap red; I did not, because it would break
   the horizontal stripe there.
3. **Irises are 8 % smaller than in round 14** and sit up to 0.5 mm further from the nose than the sculpted pupil,
   so that white shows on both sides. On the two eyes that moved most (dad's left, grandpa's left) the gaze is a
   touch more outward than before. Look at `report_r15/eyes_r15.jpg`.
4. The girl's right brow keeps a small bump on its top edge where the strand is fused to it in the sculpt.
5. Contact patches between people are untouched, as in round 14.
6. Not run: `build_parts`, export, `verify_3mf`, `print_gate`, the Cycles render, any slicer. Not printed.
   46 faces have near-zero area; `fix_parts_topology` needs the small MICRO value Opus found (0.0003).
