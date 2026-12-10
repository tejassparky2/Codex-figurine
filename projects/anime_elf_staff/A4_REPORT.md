# A4 report (2026-12-10, worker Opus xhigh, 16 min of a 35-min box; renders only)

Mesh: `work/figure_a4.npz` (1,698,710 faces, 0 open). Hair mask: `work/a4_hairmask.npy` (559,108 faces, 14,309 mm2).
Chain: `a4_belt.py` (a3e -> figure_a3eb) -> `a4_eyes.py IN=figure_a3eb.npz WSPAN=0.82` (-> figure_a4e) -> `a4_sleeve.py` -> `a4_hair.py`.

| Item | Done? | Evidence / reason |
|---|---|---|
| Liner on iris top (no white crescent) | DONE | refine -> one conforming cut, mean-vertex labels; inner edge lowered L 0.22 / R 0.79 mm; 16.0 mm2 white + 2.5 mm2 skin -> liner |
| Liner shape | PARTLY | heavier than art: outer edge must stay on the sculpted lid rim so the spikes stay attached |
| Lash spikes shorter | NOT DONE | sculpted spikes; skin would leave skin bumps; ridge clip failed (0.37/0.49 mm2); needs geometry |
| Iris size | NO CHANGE | already ~0.70 of eye width = art |
| Catchlights | NO CHANGE | one big upper-right dot both eyes, as art |
| Lower lashes | NOT DONE | sculpted bumps still skin |
| Sleeve patch | DONE | 27.9 + 6.1 mm2 skin -> white; cuff edge still jagged |
| Belt + buckle | DONE | smooth band edges; designed ring + prong in WHITE 14.0 mm2; 5.3 mm2 black->white, 3.9 white->black |
| Belt ends / buckle bars | OPEN | bars blend with white coat; belt ends near the hand still ragged |
| Cuff/cape trim specks | NOT DONE | time box |
| Silver hair mask | DONE | strong_a1 texture "silver" class on white faces + majority vote + brow-rim growth; eye whites excluded |

Owner decision: silver hair works only with silver trims (V2, 0 stops); silver hair + gold trims = 5 colours over z 27-90, no plan.
Renders (local): work/renders/a4_hair_variants.png, a4_eyes_art_a3e_a4.png, a4_eye_close.png, a4_hero_v1/v2, a4_face_v1/v2,
a4_pre/post_belt_close, a4_pre/post_sleeve_close.
