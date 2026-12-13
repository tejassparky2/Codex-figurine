# Krishna r1b (worker report, saved by the coordinator 2026-12-14 ~02:25)
work/krishna_r1b.npz 1,805,016 faces, 0 open / 0 non-manifold, 1 body. Chain r1 -> d1 brows+beard -> e2 eyes -> f1 back
-> h1 hairline -> k1 specks -> k2 head csmooth -> k3 white fragments.
1 Brows whole pad DONE: r1 got 0 mm2 because s4_face.py removed every black pixel as hair (texture brows were black).
  d1: relief (rad 1.5, ball 8) > 0.10 mm in the brow box, only black hair > 300 mm2 excluded; R 19.1 / L 19.9 mm2.
2 Beard by clay (C11) DONE: roughness R = gauss(|H - gauss(H,0.12)|) > 0.035 or r1 black; close 0.4, fill < 1.5,
  open 0.35, drop < 3 mm2, gauss 0.3, SDF cut. 147.4 mm2 (r1 125.6). Moustache reaches the mouth line; chin skin U kept.
3 Hairline: forehead watershed crease cut (h1) + csmooth on 13 skin/black chains (k2, max dev 0.47 mm). NOT: temples,
  crown edge gold/black.
4 Eyes from clay relief < 0.06 mm (e1), opening 5.53 / 5.88 mm wide, 1.64 mm high -> iris 0.58 x r 0.95, lash 0.4,
  no catchlight. Lower lash row painted (clay has a bead row 0.5 mm below the white).
5 Back panel notch 37 mm2 -> green; specks cleaned. NOT: back bead string (bump map patchy), R armlet green specks,
  anklet stub.
6 Feather rib PROPOSAL (not applied): 6 black cylinders r 0.9 mm z 110-121, free tip ~9 mm; separate bodies, not
  gated. work/p1_rib.npz.
Pause plan: straight, 3 stops, 52.80 / 77.76 / 104.48 still fit (plan_final_r1b.json).
Checks r1 -> r1b: clay_check HOLD flatrelief 895.8 (designed gold), spill 15.5, offcrease 26.2, uncoloured 4.3;
hair_edge WARN wiggle 0.251 (beard 0.26), notches 33, slivers 5 -> 34 (worse); face sawtooth 29/0.42 -> 13/0.14 mm2.
Coordinator view of r1b_face_vs_art.jpg: brows + beard outline much closer; LOWER LASH reads as eyeliner (art has
none) -> remove; brows heavier/blunter than the art's taper; chin tuft blob; NOT sendable yet -> r1c.
