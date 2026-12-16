# krishna_flute_seated (seated Krishna with flute, peacock feather; customer art, caricature/semi-real face)
Input: input/krishna_art.jpg (owner "Next make model for this", 2026-12-13).
Art checklist: raised U-shaped TILAK on the forehead -> removed before Tripo (RULES 3.6; paint flat later): ChatGPT edit
of the forehead only, everything else pasted back from the original (SIFT similarity, 1106 inliers; feathered box
x 550-618, y 226-320) -> approved/krishna_notilak.png. Hands: R fist at the cheek (4 fingers + thumb, ring), L hand
holding the flute (fingers shown). Bare feet, toes shown. Hair: curly locks, solid masses. Beard solid.
Thin/fragile: peacock feather, flute ends, dangling earrings, bead strands.
Colours (art): skin (yellow statue tone in the art: Apricot or Matte Beige, owner to pick), black (hair, beard, brows),
yellow dhoti, gold jewellery/crown/flute, green stole + feather, white eyes. Gold: Silk (owner buying Antique Gold).
Tripo: task d6bebe37-0c09-4c62-9c46-00794929f025 (H3.5, 2 M, Ultra, 4K, Remove Lighting, PBR), 70 credits, 490 -> 420.
Height: 130 mm (owner 2026-12-13). Skin: Apricot (owner 2026-12-13).
Tripo GLB: models/krishna_textured.glb, 68.0 MB, sha1 33e08526..., 1,998,440 tris. JOB.yaml: semi_real, 130 mm, palette skin Apricot / black / white / Silk Gold / Yellow / Grass Green (6 colours).

## READY-3 (2026-12-16): gold / yellow mix-ups
The necklace beads were partly yellow (label rule of r1h worked on height + texture, not per bead) and the dhoti cuff and waist beads partly gold. `gold_fix/g2.py`
splits the area at the sculpted grooves into pieces (`clay_lines.curvature`), `g3.py` gives each whole piece one colour (530 mm2 changed), removes crumbs, snaps and
smooths the edges (face, hair and eyes locked) -> `gold_fix/k1.npz`. `scripts/patch3mf.py` wrote it into the READY file in place; pause 1 moved 52.80 -> 60.48 mm.
check_ready PASS: 18 h 00, 208.6 g, pauses 10 h 22 / 12 h 57 / 15 h 40. Customer render: `renders/customer/` (pal.json = spool colours; never use the npz `rgb`, that is Tripo's).
Left as it was: the green cloth edge at his back waist has small steps.
