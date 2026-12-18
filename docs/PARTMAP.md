# Own colour-mode segmentation (`scripts/auto/partmap.py`), 2026-12-17
Textured Tripo mesh -> one filament colour per triangle. Free, local, 6-7 min (RTX 3050 4 GB, SAM 3 peak 2.0 GB). Replaces the 40-credit Tripo colour mode
as the FIRST BODY PASS. It does not finish a figure: the face step, edge cleaning and the gates follow as before.

    python scripts/auto/partmap.py MODEL.glb|mesh.npz OUT.npz --job JOB.yaml --prompts prompts.json --work WORK --masks sam3 --height MM
    python scripts/qa/partmap_score.py OUT.npz ACCEPTED.npz [...] --names skin,black,...      (only when accepted colours exist)
SAM 3 weights: `C:\Users\tejas\models\facebook_sam3` (gated; downloaded with the owner's own Hugging Face sign-in). Prompts: one JSON per job, `<colour> <thing>` as the ART shows it
("beige dress", not "gown"); examples: `projects/_partmap/{bust/prompts_used,gown/prompts}.json`.

| Figure | Ours | Tripo colour mode | auto_colour.py from the texture |
|---|---|---|---|
| Couple bust (built on it) | 6.57 % | 7.01 % (best colour per part) | 28.07 % |
| Gown + sherwani couple (held out, ONE run, defaults, prompts from the art) | **5.09 %** | not bought | 35.25 % |

Held-out recall: skin 96.6, black 93.5, gold 95.6, purple 95.5 %. 2,504 of 42,224 mm2 not compared (no accepted face within 0.6 mm). That run used 150 mm instead of 130
(npz input ignored --height; fixed afterwards, not re-run).
**Known faults, do not trust:** faces (light beard -> skin 234 mm2, eyes, brows), white spills from the "teeth" prompt (buttons, earring, sleeve), gold round patches from "gold button"
(forehead, his back), chain edges not smoothed. Saw-teeth not measured.
**Decision (rule set before the test: < 7 % on the second figure):** keep as first body pass on the next real order. No more tuning, no rented GPU, no training until it has been used on an order.
Failed / no gain: clay edge price and lambda rule in auto_colour (area unchanged), pieces as hard units, votes spread to hidden faces (lost a bangle), texture off (5.9 % but small parts lost),
SAM 2.1 (no names; 89 % vs 94.5 % in 2D). Research: `research_notes/Own mesh colour segmentation tool/`.

## First real order (three men, 2026-12-17)
Used as the body pass, owner approved round 1. Spill: brown 219 mm2 and grey 34 mm2 in the sons' hair, removed by colour zones per person (`projects/birthday_dad_three_men/color_r1/tools/b1_body.py`). Body edges were good; faces were ours.

## Four orders scored against the approved colours (2026-12-18, owner: "see how we can tune and improve it more")
Part map output (`color_r1/work/pm.npz`) vs the colours each job was approved with (`final_r1`/`final_r2`), `scripts/qa/partmap_score.py`:
three men 1.10 %, family of 4 3.18 %, kick girl 0.81 % (its hair was named "black" in the prompts, merged), beach couple 1.22 %; mean 1.58 %.
Where: heads (hairline, fringe, beard, brows: redone by the face step anyway); family white clog/sneaker soles -> pink / grey ~360 mm2
(Tripo's texture painted the sneaker sole pink where it touches the girl's pink clog, (247,134,132); SAM 3 votes said white 0.74 vs pink 0.57, the
texture won); thin sole stripes on the boy's clogs; slivers < 3 mm2 along edges (80-660 mm2 a job: triangle-size limit, the edge tools finish them).
**Tried, no gain (kept defaults):** vote weight `--wa 2` mean 1.58 %, `--wa 3` 1.10 % on 3 jobs (family run died; three men worse 1.02 vs 0.93),
texture weight `--wb 0.5` 1.57 %: two jobs better, two worse by the same amount. Runner `projects/_partmap/tools/p6_orders_run.sh TAG [args]`
(cached views + masks, ~1.5 min a job) + `p6_orders_sum.py TAG`.

## Colour round 1 vs the approved file (2026-12-18)
After colour round 1 only 0.31 % (three men), 0.01 % (kick girl), 0.21 % (beach couple) of the surface changed before the owner approved:
nearly all head-zone edges, hairline and brow bare strips of 3-12 mm2 each. `scripts/qa/bare_edge.py` flags 12/12 and 7/7 of those spots on round 1,
but still 12/12 and 6/7 on the APPROVED files (223 -> 153 mm2, 61 -> 40 mm2): full recall, no separation, not a gate yet (handed to the
auto-reviewer work, docs/AUTO_REVIEW.md).

## Piece vote and automatic bare-edge repair (2026-12-18, both NOT kept)
- **Piece vote** (`projects/_partmap/tools/p7_piecevote.py`, sweep `p7_pv_sweep.py`): split at sculpted grooves (edge curvature < g), each piece of
  0.5..amax mm2 takes its majority colour when it holds >= share. 12 settings on 7 jobs (3 semi-real + 4 Pixar), % of surface differing from approved:
  base saree 2.29, football 4.56, krishna 7.38, three men 1.10, family 3.18, kick 0.81, beach 1.22 (mean 2.93). Best mean 2.87 (g -0.5, amax 60,
  share 0.65): krishna 7.38 -> 6.96, family 3.18 -> 2.98, but saree 2.29 -> 2.54. Every setting makes at least one job worse (+0.16..+0.78):
  a whole piece is NOT always one colour (borders and prints run across pieces). Not kept.
- **bare_edge.py --fix on all findings of colour round 1** (`--bare`, eyes declared): three men 144 -> 166 mm2 from the approved paint, beach 51 -> 55:
  the check finds the real strips but also repaints strips the owner accepted. Repairs need a choice (person or judge): auto-reviewer work.
