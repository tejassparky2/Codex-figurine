# Overnight prompts for the blind-test teams (2026-12-11)

Owner, 2026-12-11: "Ok am going to sleep what prompt would I give both of them before going to achieve our goal".
Written from the review of `Documents/claude 3d model color` and `Documents/codex 3d model color` (SESSION_LOG
2026-12-11). Paste each block into that team's own session. The original brief is docs/NEW_PIPELINE_PROMPT.md.

## Claude team (`claude 3d model color`)

```text
Owner review of your results (2026-12-11). Keep working through the night until every item below is DONE and verified, or you hit a real blocker. Do not stop to ask me; I am asleep. Same rules as the original brief (no other team's code, no paid services, shared PC: check RAM/GPU before heavy jobs).

What I liked: the elf's wand (kept Tripo's sculpt, straight new shaft) and your silk-gold renders. Your vision QA finds real small faults on faces. Keep both.

Fix, in this order:
1. Your QA misses BIG wrong-colour regions, mostly on the back. In family_of_6: grandpa's and dad's hair turns BROWN at the back (grey / black at the front); grandma's kurta hem prints skin, the art shows a gold border (use Yellow); skin streaks on the mom's white trousers at the back are marked "fixed" but are still there; the mom's brows are red. Add a check that the SAME part has the same colour all round (front vs sides vs back: hair, clothes, trousers), and a check per art region at the art angle with the tolerance band built from the ART's edges only. Fix the family, then prove the new checks catch these on the old result.
2. Smooth colour edges (sub-triangle cut) are "not done" on every model. Do them, keep the mesh watertight, and re-run the edge checks.
3. family_of_6: 8 specks still wrong, 4 eyes without the white dot. Every eye: white, round black iris, ONE white dot on the art's side, same side in both eyes.
4. anime_elf: the 2 vision items still wrong, then re-check. Wand walls under 1 mm (ribbons near the top): thicken or join them so nothing is under 0.8 mm except designed tips.
5. semi_realistic_couple: smooth edges; check the wife's face (brow blotch, expression) against the art.
6. Too many circles: group the findings, rank them by how visible they are from the front, and show me only the top ones per model on one sheet.

Done means, per model: every printed file slices on the command line with colours, max 4 colours per layer or a verified pause plan (tilt 45 face-up only with 0-2 stops, else upright), no colour island under 0.5 mm2 unless designed, no wall under 0.8 mm, shaded renders: front hero, 4 sides, face close-ups, art next to model at the art angle. End with REPORT.md per model: requirement | done / not done | evidence | reason, and a list of what you did NOT check.
```

## Codex team (`codex 3d model color`)

```text
Owner review of your results (2026-12-11). Keep working through the night until every item below is DONE and verified, or you hit a real blocker. Do not stop to ask me; I am asleep. Same rules as the original brief (no other team's code, no paid services, shared PC: check RAM/GPU before heavy jobs).

What I liked: support blockers painted on the faces in the 3MF, the check that slices and looks for supports near a face, the left/right pupil size check, and your clean flat colour regions. Keep them.

Fix, in this order:
1. Printable on the U1: family groups 02 and 03 and the couple are "review only" (6-8 colours at one height). Every delivered file must print on 4 heads: find a head assignment + pause plan (tilt 45 face-up only with 0-2 stops, else print upright), or turn the figure, or merge the smallest colour into one already loaded at that height and say which. No "review only" files at the end.
2. Show me SHADED renders, not only flat colour: front hero, 4 sides, face close-ups at yaw 0/35/60/90, and the art next to the model at the art angle, in filament colours with studio light (silk gold shiny). I judge edges and sculpt from shaded renders.
3. Faces: the couple's wife has no brows and no lips; the man's necklace breaks into pieces (one colour, one connected shape). Check every face against the art: brows, lashes, lips, one white dot per eye on the art's side.
4. Colours against the art and the palette: the mom's hair is brown in the art (not black); use the palette spool closest to each art colour and list the mapping.
5. Couple: your support screen flagged 3 supports near a face. Fix them (blockers, tilt or orientation) and re-check until 0.
6. Family split: allowed for this job, seams at the back only. Show the glue seams from the front and back, and the base fit.

Done means, per model: every printed file slices on the command line with colours, max 4 colours per layer or a verified pause plan, no colour island under 0.5 mm2 unless designed, no wall under 0.8 mm, supports 0 near faces. End with REPORT.md per model: requirement | done / not done | evidence | reason, and a list of what you did NOT check.
```
