# Kurta boy, colour round 1 (owner 2026-12-15 ~17:15: "Start colouring the boy and bust too")

New order. Pixar chibi young man, cream kurta pyjama, brown loafers, hands in pockets. Height **150 mm**, style **pixar**.
Art: approved/kurta_boy_4k.png (owner's art, x4 upscale). GLB: models/kurta_boy_textured.glb (Tripo H3.5 524ea921,
1,999,432 faces, sha1 fd8403598afc..., ORIGINAL download: never re-export, never delete).
RENDERS ONLY this round: no READY file, no slicing (owner approves renders first). Time box 75 min; checkpoints in
color_r1/CHECKPOINT.txt at 25 and 50 min.

## Method = docs/SIMPLE_DEFAULT.md (body one pass, face one pass with FIXED proven scripts, one render set)
Read: CLAUDE.md, docs/SIMPLE_DEFAULT.md, docs/PROVEN_METHODS.md, docs/SCRIPT_REGISTRY.md, docs/RULES.md (4.9 Pixar eyes).
0. `scripts/fig.py init projects/kurta_boy_pixar --product figure_single(or what init accepts) --style pixar --height 150`,
   validate, `fig.py measure` (intake), `fig.py plan` -> pause plan BEFORE colouring (tilt rule: tilt ~45 deg face up only
   if 0-2 stops, else straight; minimising planner; count stops).
1. Palette (shelf spools only; colour identity matters less than clean regions, owner 2026-12-15):
   skin Apricot #E6BAA8, Black (hair, brows, iris, lash), Pure White (eye white, catchlight), kurta + pyjama cream ->
   Ivory White #E6D2B5 (or Pure White if Ivory is not in JOB.yaml spools; say which and why), shoes Dark Brown #4C2C21.
   Mouth: lips skin, one closed smile line / no teeth unless the sculpt shows them (RULES 4.3). Kurta placket embroidery:
   plain (RULES 3.2 borders only), same cream.
2. Pixar eyes per RULES 4.9 / memory printed-eye-construction: white socket, BIG BLACK iris (never brown), one white
   catchlight on the ART's side (same side both eyes), thick upper lash. Proven script:
   projects/white_tee_jeans/color/tools/design_fig.py. Brows: solid pads from the clay. Hairline: by the clay.
3. One sculpted bump = one colour: run scripts/qa/bump_gate.py (--fix) and scripts/qa/face_gate.py; eye_rules.py and
   clay_check.py must PASS (SIMPLE_DEFAULT).
4. Neck: chibi big head -> memory chibi-neck-solid: measure the neck; report min section (widen hidden only if thin).
5. colour_cleanup.py + autocheck.py once (report).

## Deliver (color_r1/)
work/kurta_r1.npz (150 mm); lit renders (filament colours, plain light background, NOT flat/unlit, no AO shadow):
r1_hero_front.png, r1_turnaround.jpg (front/right/back/left, one locked lens), r1_face.jpg (yaw 0 / +-35 / +-60 at >= 40 px/mm),
r1_face_vs_art.jpg; REPORT.md: palette with hex + spool names, pause plan (tilt, stops, heights), row table (done / not
done + evidence + reason), gate numbers, neck section, open list. SESSION_LOG.md one line; commit specific text paths
(git add -f for project .py/.md/.txt/.yaml), push `GIT_TERMINAL_PROMPT=0 git -c credential.interactive=never push -q
origin master:figurines`. Never push meshes, GLBs, renders, art.

## PC (shared: 2 other colour workers run at the same time)
Python C:/Users/tejas/.venvs/e3d/Scripts/python.exe (launcher; the real process is a child python3.13.exe). Before each
heavy step check free RAM >= 3 GB (powershell Win32_OperatingSystem FreePhysicalMemory); if not, wait. One heavy step at
a time in your own job. Total RAM 15.7 GB.
