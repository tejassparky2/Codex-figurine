# Saint (serpent throne) colour round on the NEW Tripo model (v3 coils) - brief 2026-12-15 ~18:10
Owner: "Yes start saint colouring use the same script we used to that model before so it can be speed up".
RENDERS ONLY: no export, no READY, no slice (owner OK first). Time box 60 min, checkpoint at 25 min in color_v3/CHECKPOINT.txt.
RAM: 2-3 other workers run; check free RAM >= 3 GB before every heavy step, one heavy step at a time.

INPUT: models/saint_coils_v3_textured.glb (Tripo 036cc7d2, H3.5 multi-view, 1,991,112 faces, sha1 c3456338...).
Art: approved/saint_optionA_pot.png (colours) + approved/saint_coils_v3_front.png / _back.png (shape: 7 hood backs,
7 straight parallel necks behind him, one coil at the seat). Height 150 mm (whole assembled piece).

REUSE THE r1-r4 SCRIPTS (work/), copy into color_v3/ and change paths/numbers only. Read work/NOTES_r1.txt .. NOTES_r4.txt first:
  s0_load.py (150 mm) -> s1_seed.py -> s2_split.py (saint | serpent | pot | seat-base, manifold3d; never as_original())
  -> s3_label.py (per-part graph cut, allowed colours per part) -> s4_cleanup.py -> s7_fix.py (shadow skin, thumb bleed)
  -> face: r2_eyes.py --outer --groove 1.2 (+ r3_eyes_art.py) -> r3_lap.py + r4_smooth.py (lap teeth, V-wall flakes)
  -> r3_flat.py (flat bottom, rescale to 150.0) -> s5_plan.py (stops at -45 and 0) -> s6_marks.py -> s9_fit.py (pairwise
  glue) -> s8_renders.py. DO NOT use assembly_split --fill / procedural coils (owner: "stiff tubes"); the new Tripo
  model already has the real coils.
PALETTE (option A, work/palette.json): skin Rust Copper #8D4931, Orange #F9A800, Red #BB1D11, White, Black, Silk Gold
#D4AF37 (pot only), Dark Brown #4C2C21 (seat / base on the A1). Serpent: Black / Orange / White hood stripes.
PARTS as r1: saint (skin/orange/red/white + black pupils by pause), serpent plate (serpent + gold pot, 0 stops),
seat-base (brown, A1). Check the new shape: the necks now run straight behind him and one coil sits at the seat, so the
saint|serpent split and the slide direction may be simpler; glue seams at the back, glue_fit (or s9_fit per pair) PASS.
Proven rows to apply: docs/PROVEN_METHODS.md (eyes, borders, pause plan), RULES change-only-what-asked, clay decides
edges / art decides colours, print resolution is the bar, no open rows before reporting (whole-body sweep).
Known r4 faults to avoid repeating: skin wedge between the near eye inner corner and the namam V at yaw +-35, lower
groove under the lid still skin, lap robe-fold teeth at yaw +35/+60, flat coil ends.

DELIVER: per-part npz in color_v3/work/; renders r5_hero_front.png, r5_turnaround.jpg, r5_back_vs_ref.jpg (back vs the
temple photo input/ref_real_temple_photo.jpg), r5_face.jpg (yaw 0/+-35/+-60), r5_lap.jpg; pause plan per part; glue
check; row table (done / not done + evidence). Commit text files (py/sh/md/txt/json) with git add -f, push
(GIT_TERMINAL_PROMPT=0 git -c credential.interactive=never push -q origin master:figurines), one SESSION_LOG line.
Put the full report text in your final message (workers cannot write REPORT.md).
