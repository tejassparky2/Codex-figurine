# couple_green_saree round r1g: bride eyes + brows like the owner's reference (Opus high, ~95 min)

Owner: "Please make eyes like this" (reference render, local only in `approved/eye_ref/`). Groom r1e unchanged.

## Result
- `models/parts_r1g/couple_green_saree-r1g-bride-U1.3mf`: 56.67 x 44.43 x 189.63 mm, 1,227,360 faces, watertight,
  1 body. Gate --slice PASS, readback PASS, hair_edge OK, autocheck 0 undeclared (4 declared: 3 bangles + sindoor;
  the r1f brow / eye-white declarations no longer fire), verify PASS. Fixture rows FAIL (none exist).
- Outside the eye/brow box identical to r1f (0.000 mm²). Pauses unchanged: 2 stops at -25.
- Joined hero (`color_r1g/hero/`): glue caps 1087.7 mm² each, 0.000 mm apart.

## Design (`g1_design.py` -> `g_2_ball.py` -> `g_3_specks.py`; PK=0.5 TAIL_SLOPE=1.0 TAIL_L=-6.25 TAIL_R=5.75 LASH_OUT=0.45)
- Almond 0.90 x sculpted width (3.285 mm), upper lid raised 0.12 mm, h/W 0.375 (r1f 0.30; reference ~0.38).
- Iris 0.45 W (r 0.739), centred, 17 % under the upper lid, touching the lower; white 0.75-0.79 mm each side.
- Lash 0.40 -> 0.45 mm (outer half), follows the lid's downward tangent at the outer corner; no flick, no lower black.
- No catchlight (would be ~0.07 mm², below printable).
- Brows 0.45 -> 0.42 mm, on the pad crease, peak at 0.47 of the length (reference 0.6: the pad limits it), tails end at
  / 0.15 mm past the outer eye corner (longer tails crossed the pad's serrated end wall: ragged ends, skin hole).
- Coordinator mid-round: far brow read as an upside-down V at y+-35 -> tail descent 1.6 -> 1.0 mm/mm, tails 0.2 mm shorter.

## Rejected
Tails -7.0/6.65 with peak warped to 0.58 (off the pad, teeth); slope 1.6 + tail 6.45 (blob, skin hole); slope 0.6 +
tail 6.05 (forked end); g3e (2 undeclared brow strands); flat tails slope 0.5 (lost the falling tail, jagged end).

## Minor flaws left
Small teeth on the lash top at y+-35 (serrated lid sculpt); a notch at the bottom of her right brow tail at y+60; a slight kink at her right brow peak at 100 px/mm.
