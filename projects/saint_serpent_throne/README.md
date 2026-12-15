# saint_serpent_throne (seated saint on the seven-hooded serpent)

Owner 2026-12-14: "See how we can print this", then "simplify so it can be printed in 4 toolhead".

## Art round 1
- `renders/simplified_v1.png`: `scripts/edit_render.py input/art_original.png -q medium` (prompt in SESSION_LOG).
- Changes from the original: the serpent is all black; maroon and green borders became one gold band each; the white
  jasmine strands are gone; the namam is kept on the forehead only (neck, chest and arm marks dropped); the base slab
  is black.

## 4-head plan (to confirm on the model with pause_plan after Tripo)
- T1 skin (Apricot), T2 Orange, T3 Gold (silk gold), T4 Black.
- Gold covers the borders, the marigold garland and the pot. Black covers the cobras, the eyes, the brows and the
  base.
- 1 stop above the shoulders (no orange or gold higher up): T2 Orange -> Pure White (namam), T3 Gold -> Red (tilak line).
- The namam is removed from the Tripo input art and painted flat afterwards (RULES 3.6).

## Open
- Size: 180 or 200 mm.
- Owner OK on the art.
- Tripo spend: ask first.

## Art round 2 (owner: "Add all those white marks on body")
- With a black serpent, white body marks are a 5th colour at chest height (skin, orange, gold, black + white). No pause
  plan fixes that.
- `renders/simplified_v2.png` (from the pristine original): the serpent is pearl WHITE (Adishesha is traditionally
  white), so white covers the serpent, every namam mark and the jasmine. Gold borders, garland and pot are kept.
- Plan: T1 skin, T2 Orange, T3 Gold, T4 Pure White. 1 stop above the shoulders: Orange -> Black (his eyes, brows, the
  cobra eyes), Gold -> Red (tilak line).
- Base: dark brown slab on the A1.
- The hood U marks are white on white, so only the sculpt shows.

## Art round 3 (owner: "Let's prinr snake body seperate and glue snake should be as in photo")
- SPLIT APPROVED by the owner: the serpent throne and the saint print as separate parts and are glued together. The
  joint goes at his back and seat (RULES 5.14).
- `renders/simplified_v3.png`: the serpent is as in the original photo. The saint keeps the v2 simplification (gold
  borders, all white namam marks, garland).
- Serpent part: Simply Silver (grey body), Tan (belly scales), Pure White (hood marks), Black (eyes). 4 heads, 0 stops.
- Saint part: Apricot skin, Orange, Gold, Pure White. 1 stop above the shoulders: Orange -> Black, Gold -> Red.
- Pot: gold, with the saint part (or as a separate small print).
- Base slab: on the A1.
- After Tripo (one model, owner OK on the spend): split along the contact, `scripts/qa/glue_fit.py` PASS, joint check
  from the front.

## Art round 4 (owner: "create 2 version in chatgpt one with black snake one will army green snake")
- ChatGPT (owner's account, Chrome), from `renders/simplified_v3.png`, recolouring the serpent only:
  - `renders/chatgpt_serpent_black.png`
  - `renders/chatgpt_serpent_armygreen.png`
- Bellies stay Tan, the hood U marks stay White.
- Serpent part palette: Black / Tan / White (3 heads; its eyes are black on black), or Army Green #4B5320 / Tan / White / Black.

## Art round 5 (owner's own art `input/art_owner_v4.jpg`: black serpent with orange + white hood stripes, copper skin, orange robe, maroon borders with gold lines, wooden seat)
- Owner: "This with colors we have". My local repaint + snap (`renders/owner_v4_shelf.png`) was refused: "Use chatgpt your edits not good".
- ChatGPT (owner's account, Chrome) repaint in 8 spools -> `renders/saint_v4_chatgpt_spools.png`. Spools: Copper #8D4931, Orange #F9A800, Red #BB1D11, Silk Gold #EFC13A, Black, White, Dark Brown #4C2C21 seat, Grass Green leaves.
- RULE learned: art repaints to shelf colours go through ChatGPT, not local recolour scripts.
- Colour count, saint part: skin + orange + red + gold + white at chest height = 5 > 4 heads. Options: plain red borders (drop the gold lines) and orange marigolds, or a pause if the heights allow.

## Art round 6: two printable options for the customer (owner: "show both options will send customer to choose make both in chatgpt")
- Made in ChatGPT from `renders/saint_v4_chatgpt_spools.png`:
  - `renders/option_A_red_borders.png`: plain red borders (gold lines dropped), orange marigolds, no leaves. Saint part: skin / orange / red / white, plus 1 pause above the shoulders (red -> black pupils).
  - `renders/option_B_gold_borders.png`: plain gold borders, gold marigolds, no leaves. Saint part: skin / orange / gold / white, plus 1 pause above the shoulders (gold -> black pupils).
- Serpent part (both options): Black / Orange / White, 3 heads, 0 stops. Seat (Dark Brown): printed as the base on the A1.
- The counts come from the art. Re-check them on the Tripo model with the height scan at the print tilt.

## Art round 7: gold pot added to both options (owner circled the kamandalu in the earlier art)
- `renders/option_A_red_borders_pot.png`, `renders/option_B_gold_borders_pot.png` (ChatGPT, from `input/owner_pot_ref.jpg`).
- Pot = Silk Gold. In option A the robe has no gold, so print the pot as its own small single-colour part and glue it onto the seat. That keeps the saint at 4 heads. In option B it can print with the saint, or separately.

## Chosen render (owner, 2026-12-14 ~19:45): `approved/saint_optionA_pot.png`
- Option A: red borders, orange marigolds, gold pot.
- Owner asked for the pot in orange, then took it back: "Na let it be gold no swap possible for it?". The pot stays GOLD.
- A swap cannot carry it: at pot height the saint already has skin, orange, red and white (garland, hands), so gold would be a 5th colour at the same heights.
- The pot prints as its own small object ON THE SERPENT PLATE, in the free 4th head (serpent: Black / Orange / White + Silk Gold pot). No extra print; glued onto the seat.
- Still waiting for: the Tripo spend OK (about 35 credits) and the size (180 or 200 mm).

## 2026-12-14 ~20:45 Tripo + size
- Tripo H3.5, task de7b1f5e-a572-4fa4-9e87-8d0d6c5221d3: 70 credits (owner OK), balance 510, 1.98 M faces, about 6 min.
  - GLB: `models/saint_h35_textured.glb`, sha1 ff5fd7dc…
- Owner: height **150 mm** for the assembled piece.
- Worker: split, colour and renders (simple default).

## Art round 8 (2026-12-15, owner: "regenerate saint model as we discussed": serpent body as coils, Tripo again)
- ChatGPT (owner's account, Chrome) from `approved/saint_optionA_pot.png` + `input/ref_narasimha_coil_back.jpg`, one image front|back.
- v1 `renders/coils_v1_chatgpt_narasimha_back.png`: front OK (coils at the sides), back copied the Narasimha's single narrow neck.
- Owner: "Not seven because there is difference in where snake head sands on Narasimha ... so back matches proportions", then
  "Just match back to real photo" (+ temple photo, `input/ref_real_temple_photo.jpg`).
- v2: seven hood backs in the wide fan, necks merging into stacked coils above the waist.
- v3 (from the temple photo): seven hood backs, seven straight parallel necks down behind him, one coil at seat level.
  Screen preview `renders/coils_v3_screen_preview.png`; full-res `renders/coils_v3_chatgpt_real_back.png` (owner sent it).
