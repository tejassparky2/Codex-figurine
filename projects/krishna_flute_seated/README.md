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

## READY-v4 (2026-12-17 evening): leak check, strength, print file -> owner OK and sent 2026-12-17 ~21:15
Folder `leak/`: `readback.py` (file -> colours as printed), `b1.py` (pieces), `clay_snap` yellow:green, `b3.py` (belt crease, stole, cord), `f1.py` (lashes, brows), `c1.py` (crumbs),
`p1_file.sh` (patch3mf + `solid_boxes.py`), `tr.py` = trace kit (polygon in a camera view -> conforming cut; numbers read off `gz.py`, clay | paint with a mm grid), `ba.py` (before | now). Numbers: `models/print_ready/PRINT_NOTES.txt`.
Learnt: (1) read the job log before closing gaps: I first joined moustache and beard, which the owner had asked to keep apart. (2) `fragile_gate --slice` cannot find the U1 machine preset any more
("preset not found"); use `--gcode-dir` with the check_ready slice (+ the single-object 3MF as `sliced.3mf`), which also tests the real settings. (3) polygons must overlap where two views meet, or a notch stays.

## READY-v8-onegold (2026-12-23): one gold, no yellow
Owner: "why krishna has 2 same colors yellow and gold? ... use gold for all or yellow for all", then "go gold for all will use numaker molten golds". Yellow dhoti -> gold, every gold part = Numakers Silk Molten Gold.
`ready4/onegold.py` (paint codes only, same clay), `ready4/unblock.py` (support blocker opened on the hidden underside of the beard, z 67.4-69.2, 80 mm2: a 5 mm2 island started in the air there), repacked with 7-Zip (25 MiB, same contents).
17 h 14 (was 18 h 02), 2 pauses (was 3): layer 485 +12 h 16 Grass Green out, Pure White in; layer 622 +14 h 58 Pure White out, Grass Green in. Gold 78.5 g, Apricot 51.5, Black 36.8, Grass Green 36.5, Pure White 0.8.
Heads changed so that only two spools move after mom: gold on Matte Beige's place, Grass Green on Pure White's place, Apricot and Black stay.
Checks: verify, check_ready, line check, plate map PASS; colours read back 0.00 mm2 wrong; no support on face skin. `qa/float_check.py` still lists 5 spots of 0.3-1.8 mm2 (two hair tips at the forehead / temple, an eyelid edge, a finger, a back curl): support is blocked there on purpose so the face stays clean.
