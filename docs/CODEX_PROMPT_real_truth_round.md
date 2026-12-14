# Prompt for the Codex team: real-model truth round (2026-12-14, late)

The owner, after the benchmark round: "Next round for codex so it uses real model and real numbers and make more improve and advance".

The synthetic benchmark checks that nothing has broken. Every fault in this round is real: either the owner found and fixed it himself, or it was fixed before printing. This data is used only on this PC. Never upload it.

```text
You are continuing the "codex 3d model color" workspace (Documents\codex 3d model color). Read README.md, CHANGES.md (the benchmark section) and real_truth\README.md first.
Rules (unchanged): only this workspace's code and open-source libraries; no other team's folders; no paid services; no uploads (customer data). Run one heavy job at a time, and check free RAM before loading the 1.3-1.7 M-face models. Work until done and verified; do not stop to ask me. Never say "done" without evidence.

GOAL: make your wrong_colour detector (surface_color/bench, wrong_colour.scan) find REAL faults on REAL printed models, scored with real numbers. Your synthetic bench gave 36/36, but on the family it produced 392 candidates: far too many to review by hand. A useful detector catches the faults the owner actually fixed, and ranks them near the top of a short list.

REAL GROUND TRUTH (real_truth\, see its README):
1. groom_owner_repaint\  THE OWNER'S OWN FIXES.
   - ours_before.npz: our coloured groom, 200 mm, 1,326,266 faces. Keys: v (mm), f, l (label), cap (glue-cap faces, ignore them).
   - owner_painted.3mf: the SAME triangles after the owner hand-painted faults in Snapmaker Orca and saved. Per-triangle paint is in Orca's paint_color attribute. Decode it robustly: the XML attribute order varies (paint_supports can come before v1), so parse attributes in ANY order; 1,326,266 faces must decode. Then map each filament state to our labels by majority over the faces he did not touch.
   - Every connected region whose colour he changed is a TRUE fault on ours_before. Reference figures from our own decode: 22,144 faces changed, 415.6 mm², 29 regions of 0.25 mm² or more.
2. bride_clean_round\  A CLEAN-UP ROUND BEFORE PRINTING.
   - before.npz: 1,538,982 faces, with the faults.
   - after.npz: 1,656,048 faces. The mesh was refined, so faces do not match one-to-one: map by nearest face centroid, with matching normals.
   - What changed between them is truth: about 180 mm² in total, including necklace and bangle halos (52 mm²), 24 islands and specks, and a 3.6 mm² notch in the back of the pallu.
   - Designed features that must NOT be flagged are listed in bride_declared.json, if present; otherwise flagging the nose ring (nath), bindi and earring drops counts as a false alarm.
3. saint_circles\  THREE FAULTS THE OWNER CIRCLED ON RENDERS (photos owner_circle_*.jpg).
   - saint_r1.npz and serpent_r1.npz at 150 mm; palette.json lists the hex colours, in label order.
   - (a) Orange robe colour on the fingertips of the hand resting on the lap: texture bleed across the sculpted finger/robe edge.
   - (b) The white covers the eyeball AND the raised lid rims above and below, and merges into the white V mark between the eyes. Only the eyeball should be white; the lids are skin.
   - (c) The white crescent on the outer-left serpent hood (viewer's left) is broken by a notch where it meets the long vertical stripe. The other 6 hoods are clean, so this is a repeated element that differs from its copies.
   - When saint_r2.npz / serpent_r2.npz appear in that folder (the fixed versions), use the r1 -> r2 change as truth.
5. owner_circles\  EVERY CIRCLE THE OWNER DREW ON OUR PAST ROUNDS (see real_truth\README.md):
   - 106 circles on 19 rejected meshes, with fixed and accepted rounds, for 4 figurines (fixtures.json);
   - PLUS 140 family-of-6 circles from rounds 10-15 (family_70th_birthday\circles\circles.json), each a 3D point + radius + an "expect" rule. That is the same model as your family_of_6.
   For each rejected mesh, score:
   - caught = a printable finding within max(1.5 mm, radius) of the circle point;
   - the rank of that finding in your list;
   - false alarms on the ACCEPTED rounds.
   For the family:
   - run all 140 expect rules on final_r15_whole.npz (must all pass);
   - run them on YOUR family_of_6 build (register it first) and report which circles your build still fails;
   - report how many of those failing points your detector already flags.
   Reference: our own older checker caught 78/106 (74 %), but only 34 were in its top 20, with 200-350 false spots on accepted rounds.
4. Source textured GLBs (what Tripo intended): couple_source_textured.glb for the groom and bride, and saint_circles\saint_source_textured.glb. Our models are scaled and partly re-meshed, so register them to the GLB and report the registration error.

TASKS
A. Truth extraction. Turn all three sets into truth files in your bench schema: each region with its faces, area in mm², type where known, and printable at a 0.4 mm nozzle / 0.16 mm layer. Report the counts and areas, and check them against the reference figures above.
B. Score your current detector on each real set:
   - recall of TRUE printable regions, both by count and by area;
   - the rank of each true region in your output (how many rows the owner would read before reaching it);
   - the number of printable candidates per model, and how many of those are false;
   - run time per model.
C. Improve the detector until, on the real sets:
   - at least 80 % of the owner's repainted AREA falls in printable findings;
   - every saint circle (a, b, c) is in the top 10;
   - at least 85 % of the 106 circles caught, at least 60 % of them in the top 20, and false alarms on accepted rounds cut by at least half versus your current detector;
   - your family_of_6 build passes every one of the 140 family circle rules, or each failure is listed with a close-up;
   - there are at most 40 printable candidates per model.
   Ideas (your choice):
   - rank by printed visibility: front-facing, not hidden by other geometry, near the face weighs more;
   - group neighbouring candidates into one finding;
   - repeated-element consistency (hoods, fingers, flowers);
   - "feature on the wrong sculpted part" rules (eye white on the lids);
   - paint that crosses a clay edge onto another body part.
   Every change must still pass your synthetic bench (36/36, 0 false alarms) and the alternate-seed test, so you cannot overfit either set.
D. Hold-out test: tune on the groom, the saint and the owner_circles sets EXCEPT football_dad_son; report the bride and football_dad_son UNTOUCHED as the hold-out score. Then the family_of_6 / elf / couple candidate counts before and after.
E. One command for any model: model npz (+ optional GLB) -> ranked findings.json + a review sheet with a zoomed close-up per finding. Add it to Run-Bench.ps1.

REPORT in CHANGES.md:
- a table per real set: recall by count and by area, the rank of each truth region, the candidate count and the false count, run time;
- before vs after your changes;
- the hold-out bride score, marked clearly as hold-out;
- what is still missed, with a close-up of each miss;
- a row table: done / not done + evidence.
```
