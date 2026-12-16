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
