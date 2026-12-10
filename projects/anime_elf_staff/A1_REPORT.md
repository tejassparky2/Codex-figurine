# anime_elf_staff A1 report (Opus xhigh, ~48 min) + coordinator merge scan

Intake: GLB 1,999,228 faces, 0 open, 0 non-manifold, 2 bodies (the ORB was a separate floating shell). Already 150 mm
overall incl. staff (62.7 x 67.8 x 150). Intake auto-turn faced -X (wrong): work/raw150.npz turned to front -Y;
measure.json / JOB.lock.yaml still carry the wrong turn; eyes not detected (A2: overrides.eyes). Soles 89 % contact.

Strength (work/tools/a1_build.py, manifold3d with face_id like fuse70.py) -> work/strong_a1.npz (v f l rgb parent kind):
straight rod 4.5 mm (axis fitted to Tripo's 3.0-3.8 mm bent rod, 101 mm, fused through both fists), orb fused by a
3.5 mm gold neck, 3.0 mm tube along the thin crescent tip, blunt bottom tip, ribbon = two 2.4 x 1.5 mm strips fused to
the rod (Tripo's free 0.5 mm strips removed). 1 body, watertight. Fragile gate (vox 0.25, -45, not sliced): 25
features / 5 FAIL -> 21 / 2 FAIL (cape edge 50 mm span and skirt hem 45 mm span: sheets, section >= 12 mm²).
NOT done: twin-tail tip 0.97 mm² (needs >= 2), hair locks 1.0-1.7 mm², ear tip sections, staff bottom 36 mm free.

Pause plan (4 heads): NO plan as designed at -45 or straight: up to 6 colours share z 27-95 (hands skin, belt black,
coat white, gold trim, silver tails, red staff). Coordinator scan (work/tools/a1_merge_scan.py, core ranges):
| variant | -45 | straight |
|---|---|---|
| as designed / gems->gold | NO (6) | NO (6) |
| hair silver->white only | NO (5 over 60 mm) | NO |
| + belt merged (white or gold) | NO (5 over 36 mm) | NO |
| gold trim -> white only | NO (5) | NO |
| staff separate, figure as designed | NO (5: skin black white gold silver) | NO |
| hair white + staff separate | 0 stops | 0 stops |
| hair white + rod GOLD, red only on orb/ribbon top (t>45) | 1 stop | NO |
| hair white + whole staff gold incl. orb | 0 stops | 0 stops |
| hair white + NO gold trim on figure, staff all red | 0 stops | 0 stops |
| hair silver + rod gold + belt gold/white | NO (5) | NO |
=> Silver hair cannot stay with 4 heads unless more is dropped; every one-piece plan changes the look. Owner decides.
