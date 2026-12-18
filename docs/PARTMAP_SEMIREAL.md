# Part map on SEMI-REALISTIC figurines (held-out test, 2026-12-18)
Owner: "As after sam 3 mostly we did are pixar so i want to test it on semi realstic". One run per job, partmap.py defaults, prompts written from the approved art
(`projects/_partmap/semireal/<job>/prompts.json`), no tuning. Scorer `scripts/qa/partmap_score.py` (tol 0.6 mm), grouping `projects/_partmap/semireal/analyse.py`.

**Read the Pixar numbers with care:** the four 12-17 Pixar orders (1-3 %) were COLOURED STARTING FROM the part map, so their approved finals are biased towards it.
These semi-real jobs were coloured before the part map existed: this is the first truly held-out test on real orders.

| Job (height) | Truth used (approved, owner OK) | Differs | Without face features | Without job decisions | Biggest misses (mm2) |
|---|---|---|---|---|---|
| couple_green_saree (200) | color_v8/work/final_s4.npz (whole, before the split; = v8 READY paint) vs color_v8/intake/mesh.npz, same frame (median 0.0 mm) | **2.28 %** | 2.14 % | 2.27 % | groom shoe tops gold->skin 170+126+31 (Tripo painted skin on the shoe; sculpt = shoe); bride back under his arm red->skin 130; kurta/stole strip white->green 69; edge slivers < 3 mm2: 391 mm2 in 2281 bits |
| football_dad_son (180) | color_r1b/final/football_dad_son.npz, turned back +15 deg about Z, +1.0 mm z (median 0.03 mm) | **4.35 %** | 4.13 % | 2.56 % | dad's back boot sole orange (job choice, not in art) 1151; ball pentagons blue->white 238 (pale texture on the far side); dad watch orange (owner; texture black) 153; collar/cuff orange<->blue slivers 283; boy fringe skin->black 93 |
| krishna_flute_seated (130) | leak/final.npz (READY-v4 paint), back to intake frame p/1.01166 + [0,0,1.5] (median 0.012 mm); 2713 mm2 below the 1.5 mm base cut not compared | **7.67 %** | 7.48 % | 4.64 % | BACK PANEL green (job choice; Tripo texture yellow) 1203; stole/dhoti edges green<->gold 220; gold<->yellow (beads, cuffs) ~350; "eye" prompt put white on lashes/irises 133 (face step redoes it) |
| saint_serpent_throne (150) | edge/box_final_b + edge/c4 + gluesim/g_pot, glue caps left out (median 0.10 mm vs color_v3/work/raw.npz) | run not finished when this was written (see SESSION_LOG) | | | |

Compare: Pixar orders 0.8-3.2 % (biased), couple bust 6.6 % (built on it), gown couple held-out 5.1 %.

## What it gets wrong on semi-real
1. **Job decisions the art does not show** (back panel colour, upturned boot sole, watch recoloured by the owner): 1.2-1.6 % of the surface on Krishna / football. Not a model error; a human must say the colour.
2. **The texture lies about a sculpted part**: groom shoe tops painted skin, ball patches washed pale on the far side. The sculpt shows one closed piece.
3. **Edge slivers** along correct boundaries (< 3 mm2 bits): 391 / 425 / 663 mm2 per job, mostly collars, borders, necklace beads, hairline.
4. **Faces**: brows, lash lines, hairline under a fringe, boy's mouth inside (orange). Small in area (97-259 mm2) but the face step redoes them anyway.
5. Gold vs yellow on Krishna (beads, cuffs, belt): similar texture colours, same fault as READY-3 by hand.
Bodies themselves are good: green saree recall 94-99 % for every colour, borders kept (small red pieces 3/6, gold 8/11 kept).

## Fast vs slow to fix with what we have
- FAST (minutes, existing tools): edge slivers (colour_cleanup + clay_snap + edge_cut); whole sculpted pieces in the wrong colour (gold_fix g2/g3 piece vote: one colour per piece split at grooves -> shoe tops, ball pentagons, watch, beads); faces (face step, always).
- FAST once decided: job decisions (back panel, boot sole) = one piece repaint after the owner names the colour.
- SLOW: boundaries with no sculpted line (Krishna's stole/dhoti edge at the back): needs a drawn cut (leak/tr.py trace kit).

## Would it have saved time?
Yes on bodies: green saree body clothes (kurta, saree, stole, borders, necklaces) would have come out ~98 % right in one 9-minute run; the owner's 12-14 complaints
("colors leaks even on dress") were body leaks of this kind. Not on faces (owner time went mostly to eyes, brows, hairline, nath), which stay with the face step.

## Suggestions (not implemented)
1. Piece vote after the cut: split at sculpted grooves (gold_fix/g2) and give each closed piece one colour (fixes shoe tops, ball patches, beads, watch).
2. Ask for unseen-in-art parts up front: list big pieces no art view covers (back panel, soles) with the proposed colour, before painting.
3. Semi-real prompt rule: do not give "eye" to white (it paints lashes/irises); leave eye whites to the face step.
