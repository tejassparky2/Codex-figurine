# Next-round prompt for the Codex team (`Documents/codex 3d model color`), 2026-12-13

Owner, 2026-12-13: "As we have codex team folder already named codex 3d colouring give it's next round prompt will
give to astra". Written from the team's last outputs (all from 2026-12-11 05:43-06:01; nothing newer), their own
REPORT.md "Not done" rows, the 2026-12-11 review (SESSION_LOG) and the owner's rules since then. Blind test: the prompt
gives requirements and findings, never our code. Paste the block below into the new session.

```text
You are taking over the "codex 3d model color" workspace (Documents\codex 3d model color). Another model built it; you continue it. Start by reading README.md, surface_color\, Run-Pipeline.ps1 and the newest REPORT.md of each job (anime_elf\owner-finished, family_of_6\owner-output, semi_realistic_couple\owner-finished). Keep what works; improve the code, do not restart from zero.

Rules (same as before): use only this workspace's code and open-source libraries; no other team's folders, no paid services, no uploads. The PC is shared: check free RAM/GPU before every heavy step and run one heavy job at a time. Work until every item is DONE and verified or you hit a real blocker; do not stop to ask me. Never say "done" without evidence.

What I liked and you must keep: support blockers painted on the faces in the 3MF, the slice-based "support near a face" screen, the left/right pupil-size check, clay_locks, the per-plate 4-head pause plans, and the clean flat colour regions.

THE MAIN GOAL THIS ROUND: colour must follow the clay. On our side the owner keeps circling the same faults on faces, so make your pipeline catch them before I see them:
1. Uncoloured clay edges. A sculpted brow, lash, lid fold, beard, hairline, button, border or jewellery bead must be coloured over its WHOLE sculpted shape, edge on the sculpted crease/foot, not stopping short (a skin-coloured strip of raised brow or lid left over) and not spilling onto flat skin. Build a check that finds both, per feature, in mm2, from the clay height/relief (not from the paint), and show it as a magenta overlay on close-ups. Target: 0 at any size you can see at 120 px/mm.
2. Brow tails and heads: the colour runs to the END of the sculpted brow (tail crest toward the temple, head by the nose). Thin tips stay >= 0.45 mm wide so they print.
3. Eye corners: the lash colour follows the sculpted upper lid into BOTH corners; the white fills exactly the sculpted eye opening (no white on the lid, no skin rim inside the opening).
4. Even pairs: left and right brows of a person have the same weight (report area, length, mean width each; if the sculpt itself differs, follow the sculpt and say so). Irises: ONE radius for both eyes of a person, visible areas within 5 %, same gaze; report per eye.
5. Clean edges: every colour edge is cut along a smooth line through the triangles (sub-triangle), no sawtooth at 120 px/mm, mesh stays watertight. A labels-only repaint on long sliver triangles looked hairy on our side; measure your triangle size where you cut.
6. Jewellery: gold exactly on the sculpted piece (nose ring, earrings, necklace beads), no gold ticks on skin, no skin on the piece, and a necklace is ONE connected gold shape.

Then, per model (open items from your own reports and my last review):
- semi_realistic_couple: walls under 0.8 mm (9.87 mm2 in your report) fixed or joined; his stole = GREEN with a YELLOW border all along (yours was a solid yellow block at his shoulder and a green strip that stops); match the art's darker green to the closest shelf spool and say which; her face against the art (thin arched brows, lashes, bindi, nose ring, lips).
- family_of_6: the dad's shorts are half white; the same part must have the same colour all round (front, sides, back: hair, clothes); every eye = white, round black iris, ONE white dot on the art's side, same side in both eyes.
- anime_elf: irises need the white catchlight dot (same side both eyes); remove the red rings on her fingers round the staff; both lower lash lines the same length. NECK: on our side an elf with a big head snapped at the neck while the supports were pulled off. Measure the smallest horizontal neck section under the head and prove it is strong (we needed > 75 mm2 at this size plus solid infill in that height band); thicken it hidden under the collar if needed.

Printing rules (owner, all jobs): Snapmaker U1, 4 heads; 0.16 mm layers for the WHOLE print; tilt about 45 deg face-up only when the tilted print needs 0, 1 or 2 stops, otherwise print upright; tilted files get a support ENFORCER painted on the base/soles; count stops with a planner that minimises swaps; never split a model into pieces unless the job allows it (the family job allows it, glue seams at the BACK only, invisible from the front); support removal must be easy (no supports welded to the face).

Show me (in filament colours, studio light, silk gold shiny, never the Tripo texture): front hero, 4 sides, face close-ups at yaw 0/+-35/+-60/+-90 next to the grey clay at the same angle, 120 px/mm zooms of every brow and eye with the magenta "uncoloured clay" overlay before/after, and the art next to the model at the art angle. Rank remaining findings by how visible they are from the front and show me only the top ones per model on one sheet.

Done means, per model: every printed file slices on the command line with colours; max 4 colours per layer or a verified pause plan; uncoloured-clay check ~0; no colour island under 0.5 mm2 unless designed; no wall under 0.8 mm except designed tips; 0 supports near faces; watertight. End with REPORT.md per model: requirement | done / not done | evidence (numbers, file) | reason, then a list of what you did NOT check. Write a short CHANGES.md: what you changed in the code, what failed (with numbers) and why.
```
