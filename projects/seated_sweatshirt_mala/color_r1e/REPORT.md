# seated_sweatshirt_mala r1e: smooth, even brows + moustache (Opus xhigh, ~21 min, renders only)

Owner on r1d: "Not smooth and even see photo and other bust model". Final `color_r1e/final_r1e.npz`: 1,441,652 faces,
0 open / 0 non-manifold / 1 body; skin 13.50 %, black 25.36 %, white 57.03 %, red 4.11 %; changed 34.85 mm², outside
the boxes 0.0000.
- Brows = designed stroke (union of disks along ONE robust cubic mid-line fitted to both brows, mirrored about the face
  midline, 0.26 mm height offset allowed, rms 0.13 mm); ONE shared width profile: round inner cap 2.62 mm, widest 2.91
  at 30 %, tail tip 1.02 mm; width scale at the 0.65 quantile of the half-width the r1d band needs.
- Moustache = r1d mask closed 1 mm -> SDF averaged with its mirror about the moustache centre -> gauss 0.45 -> +0.15 mm.
- Coverage of r1d strand black: brows 96.35 %, moustache 95.78 %. hair_edge wiggle brows 0.274 -> 0.054, moustache
  0.282 -> 0.092. view_sawtooth head FAIL 6 spots (0.06 mm²) at stroke tips (grazing faces kept r1d labels); neck PASS.
- Tries: 0.85 quantile -> 5.0 mm brows (too wide); per-brow fits sank the inner end 1 mm; pointier tail dropped coverage
  to 94.85 %.
Faults: blunt image-left tail end (~0.7 mm short), tail tips rounded 1.02 mm, tiny tooth on the moustache top near the
left curl, brows 2.6 mm median (r1d 2.4). Renders: renders/r1e_owner_view.png, r1e_ends_bust_front, r1e_face_*,
r1e_hero, r1e_turnaround, r1e_art_vs_model.
