# Saint v3 colour round r5 (Tripo 036cc7d2, 150 mm). Saved by the coordinator ~19:05. Renders only. Commit d7c323f. 18:04-18:43.
Split: the r1 colour-component rule FAILED on v3 (neck stripes touch the robe drape at his L shoulder -> 1,004 mm2 hood orange on the
saint, glue face 22,000 mm2). NEW work/s2a_serp.py: serpent|saint surface seeds by a 2-label min-cut (6 tries); all 7 hoods (stripes,
crescents, back rims) on the serpent, robe back sides on the saint; r1 Voronoi split unchanged on these seeds.
Parts (1 body, 0 open, 0 non-manifold; base flat z 0.35, 95.1 % contact; x1.002339 -> 150.000 mm):
saint 1,184,534 f, 105.4x62.9x122.3, skin 31.5 / orange 36.9 / red 12.0 / white 4.5 / brown 15.1 %, black 10 mm2 (pupils);
serpent 1,154,054 f, 105.4x40.0x141.4, black 88.5 / orange 6.3 / white 5.3 %; pot 65,706 f, 18.2x21.1x18.2, gold;
seat-base 44,846 f, 105.9x62.0x7.7, brown, flat 6,247 mm2 (A1).
glue_fit --pairs --slide: overlap PASS (saint|serpent 0.0002 mm3, gap p95 0). ASSEMBLY FAIL: after 2 mm slide saint|serpent >= 2,073 mm3
in every direction (best ~+y); saint|pot 10.7, serpent|pot 0.96. v3_undercut.py: 466 mm2 of saint surface sits behind the coils that
wrap forward at the hips (z 40-80, |x| 40-44; seat z 8-20): orange 332, brown 67, red 37, skin 29; 533 mm2 coil black in front of the
saint's back. Options: (a) depth split along +y, that robe -> serpent part (red/skin/brown new there); (b) that coil black -> saint part;
(c) one piece: no pause plan (6 colours at z 50-89 at -45, 40-93 upright).
Pause plans (4 heads, margin 0.3, gap 1.0): saint -45: 2 stops (H1 Dark Brown -> Pure White 54.33-59.76; H3 Red -> Black 89.10-104.39;
H2 Orange, H4 Rust Copper); saint upright 2 stops (20.35-41.30, 93.06-107.46). Serpent + pot plate 0 stops both. Base brown, A1.
Eyes: r2_eyes --outer --groove NOT run (v3 lid rims are not separate ridges: L pieces 1.7 / 2.5 mm2, R none); texture eyes kept
(white almond, V joined). Face edges: ball smooth ~3 mm2 + scripts/auto/edge_cut.py 5.18 mm2 (watertight); torn pupil edge gone.
r3_lap DROPPED (grew skin into the orange border 178.9 mm2); light smoothing 6.3 mm2. Cleanup 0.5 / 1.5 mm2, s7 2.49 mm2.
Autocheck report only: saint 291, serpent 668 (strands/islands). Not run: hood crescent fix, face-mark widths, eye_rules / face_gate /
bump_gate, pins, fragile, whole-body sweep (time box).
Open: 1 assembly; 2 teeth 0.1-0.3 mm on the white V / upper lid edges and the orange centre stripe base; 3 R pupil straight cut (texture);
4 red speck on a lap fingertip (45 deg above); 5 back render very dark (neck columns hard to see; shape = v3 back art);
6 temple photo in back-vs-ref sheet is a front photo.
Renders color_v3/renders/r5_hero_front.png, r5_turnaround.jpg, r5_back_vs_ref.jpg, r5_face.jpg, r5_lap.jpg, r5_art_vs_model.jpg, r5_parts.jpg.
