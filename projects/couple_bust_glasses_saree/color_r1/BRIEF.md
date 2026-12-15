# Couple bust (glasses + saree), colour round 1 (owner 2026-12-15 ~17:15: "Start colouring the boy and bust too")

New order. Semi-realistic couple BUST: man with black rectangular glasses, short beard, brown bandhgala with buttons;
woman in a purple saree with a gold border, orange blouse, gold jhumka earrings, purple + gold bangles, hair back,
BINDI (removed from the Tripo input; paint it flat, small red dot, from the art). Height **130 mm**, style **semi_real**.
Art: input/owner_art.png (with bindi) and approved/couple_bust_nobindi_4k.png (Tripo input). GLB:
models/couple_bust_textured.glb (Tripo H3.5 a6817c96, 1,943,860 faces, sha1 228b8deca5a7..., ORIGINAL download).
ONE PIECE as Tripo made it: never split (owner rule). RENDERS ONLY this round: no READY, no slicing. Time box 75 min;
checkpoints in color_r1/CHECKPOINT.txt at 25 and 50 min.

## Method = docs/SIMPLE_DEFAULT.md (body one pass, face one pass with FIXED proven scripts, one render set)
Read: CLAUDE.md, docs/SIMPLE_DEFAULT.md, docs/PROVEN_METHODS.md (glasses S1, eyes, jewellery rows), docs/SCRIPT_REGISTRY.md.
0. `scripts/fig.py init` (product: bust / figure_group as init accepts, --style semi_real --height 130), validate, measure,
   plan -> PAUSE PLAN FIRST: colours ~ skin, black, white, brown, purple, orange, gold, red (bindi) = more than 4 heads.
   Tilt ~45 face up only if 0-2 stops, else straight; minimising planner; report stops + heights. If no plan exists, report
   the colliding colours and the options (merge smallest into a loaded colour, e.g. bindi in red only if red is loaded,
   else ask) -- do not invent a split.
1. Palette (shelf spools; colour identity matters less than clean regions): skin Apricot #E6BAA8; Black (hair, beard,
   brows, glasses frame, iris/lash); Pure White (eye whites, teeth); jacket brown -> Tan #976E52 or Dark Brown #4C2C21
   (pick by measured ΔE to the art, show the numbers); Purple #854C83 (saree); orange blouse -> Terracotta Orange #D67842 or
   Outrageous Orange #E25303 (ΔE); gold -> Bahama Yellow #FFCC33 / silk gold (border, jhumka, bangle bands); bindi red.
2. Face (semi-real): eyes `projects/couple_green_saree/color_v8/port_r1g/pg1_design.py` (+pg2, pg3), new corner rule
   variant A (scripts/auto/face_features.py --parts corners, white fill to the corner); brows port_r1j j1->j2->j3; lips
   skin, teeth one crescent if the smile shows them (both smile with teeth in the art); bindi color_v8/q3_bindi.py.
   Beard: solid, edge from the clay (no stubble dots).
3. GLASSES: PROVEN_METHODS S1 once (deepen_frame + fuse + lens blockers); fragile check is LATER (after the owner's OK),
   but report the frame's thinnest section now.
4. Jewellery: one sculpted bump = one colour -> scripts/qa/bump_gate.py --fix (jhumka balls, bangles, buttons, studs);
   scripts/qa/face_gate.py; eye_rules.py and clay_check.py must PASS.
5. colour_cleanup.py + autocheck.py once (report).

## Deliver (color_r1/)
work/bust_r1.npz (130 mm); lit renders (filament colours, plain light background, NOT flat/unlit, no AO shadow):
r1_hero_front.png, r1_turnaround.jpg (4 sides, one locked lens), r1_faces.jpg (each face yaw 0 / +-35 / +-60 at >= 40 px/mm),
r1_vs_art.jpg, r1_jewellery.jpg (jhumka, bangles, glasses close-up); REPORT.md: palette with hex + spool names + ΔE,
pause plan, row table (done / not done + evidence + reason), gate numbers, glasses section, open list. SESSION_LOG.md one
line; commit specific text paths (git add -f for project .py/.md/.txt/.yaml), push `GIT_TERMINAL_PROMPT=0 git -c
credential.interactive=never push -q origin master:figurines`. Never push meshes, GLBs, renders, art, photos.

## PC (shared: 2 other colour workers run at the same time)
Python C:/Users/tejas/.venvs/e3d/Scripts/python.exe (launcher; the real process is a child python3.13.exe). Before each
heavy step check free RAM >= 3 GB (powershell Win32_OperatingSystem FreePhysicalMemory); if not, wait. One heavy step at
a time in your own job. Total RAM 15.7 GB.
