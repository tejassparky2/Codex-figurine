# couple bust r3l: bride lashes only (renders only)

r3k regressed the lashes in the hero view (skin lash shelf, dashed line): its lash was designed in her front camera only.
r3l = r3k parts + (1) the thin sculpted lash blades folded onto their base (`tools/l2_flatten.py`, 12,804 vertices moved,
median 0.07 mm, max 1.07 mm; faces and edges unchanged, zero-area faces 36 = as before), (2) the whole shelf black by
the clay (6.08 mm2 skin -> black) + leftover thin fins joined to it (0.144 mm2). White / iris faces changed: 0.
Groom = r3k groom, untouched.

| Item | State | Evidence |
|---|---|---|
| Hero view: solid lash, no skin shelf, far-eye tips black | done | `renders/hero_lash_ikl.png` (r3i, r3k, r3l), `renders/r3l_lash.jpg`; lash_shelf hero view 1.797 -> 0 mm2 |
| Her front and +-30: no skin on the shelf | done | lash_shelf 1.25-1.61 -> 0 mm2 |
| Irises, whites, cut edges kept | done | iris edge off the disc 0.106 / 0.11 mm (limit 0.21); 0 white / iris faces changed |
| Smooth top edge, clean taper from her front | NOT done | top edge follows the sculpted shelf: ragged, prongs at the outer corners (r3l_lash.jpg rows 3-4); less clean than r3k from the front |
| Both lashes the same height | not measured again | eye_rules rows in work/eye_rules_b.log |
| Check added | done | `scripts/qa/lash_shelf.py`: r3f FAIL 2.793, r3k FAIL 1.797, r3g / r3i / r3l PASS 0 mm2 |
| Groom disc row INFO | done | `--disc-info` in eye_opening.py and eye_rules.py; used in gates.sh |
| Left eye UNSURE | part found | the 1.09 mm2 "skin inside" was the skin shelf (now 0.021); UNSURE stays because lid support is 0.84 < 0.85 on the cut mesh: cause not found |

Open: the ragged lash top from her front (needs the shelf's free edge trimmed or smoothed along its length, not only
folded); +-60 and elevation +25 looked at only at small size (work/v4.jpg); no export, no slice.
