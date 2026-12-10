# anime_elf_staff: plan (2026-12-10, URGENT order)

Owner: "next this anime one is urgent order make sure all overhangs are strong enough to survive support removals and
shipping". Art: `approved/elf_staff_art.png` (chibi elf girl, silver twin tails, white coat + cape with gold trim, black
belt/tights/boots, red staff with gold crescent + red orb + red ribbon). Style pixar (chibi). Eyes: RULES 4.9 (big BLACK
iris + one catchlight; the art's irises are brown, which we do not print).

## Measured on the art (overall height incl. staff = 1393 px)
At 150 mm overall: 0.108 mm/px. Staff rod 2.0-3.0 mm wide (rows 800-1620 px); ribbon 0.4-2.2 mm wide and paper-thin;
staff free span above the upper hand ~66 mm, below the lower hand ~44 mm. At 180 mm: rod 2.4-3.6 mm.
=> As drawn, the staff and ribbon would snap at support removal or in shipping (S3 needs >= 1.9 mm² sections with no
free span; a 66 mm free rod of 2.5 mm is far weaker than the glasses that broke).

## Strength plan (proposed; owner decides the split)
1. Staff = clean designed geometry, not Tripo's lumpy rod: rod 4.5 mm, orb, crescent >= 3 mm section, end caps.
   - Option A (NOT chosen): print the staff SEPARATELY lying flat (layers run along the rod = strongest), glue it into
     both fists (sockets in the hands; the joint hides inside the fist). Also takes red + gold off the figure plate.
   - Option B (OWNER CHOSE 2026-12-10, "try to print together and make it strongest"): keep it one piece: rod 4.5 mm fused to both hands, fragile gate with supports at the tilt.
2. Ribbon: fused to the rod along its whole length, >= 1.5 mm thick, no free tail.
3. Twin tails: joined to the back/cape where they touch, tips >= 2 mm thick; no free hanging tip.
4. Ears: tips rounded to >= 1.9 mm² section.
5. Fingers round the staff: fused (S3). Fragile gate (`scripts/fragile_gate.py`, supports at the print tilt) on the
   final file; owner OK on renders before any READY file.

## Colours (6 on 4 heads: fig.py validate warns)
Skin (Matte Beige? art is tan), Simply Silver (hair, brows), Pure White, Yellow/gold, Black, Red.
With option A the figure has skin, silver, white, gold, black + tiny red gems (merge gems into gold, or 1 pause);
the staff prints on its own in red + gold. Pause plan at the tilt after the mesh (P1).

## Steps
Tripo (H3.5, ~2 M polycount, owner approves the spend) -> intake/measure -> P1 plan -> strength geometry -> colour
(SCRIPT_REGISTRY, eyes RULES 4.9, edges traced to the sculpt) -> renders for the owner -> after OK: export, gate,
fragile gate, READY, one slice.
