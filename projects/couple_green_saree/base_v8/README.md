# Couple base for the PRINTED model (v8), 2026-12-17
Owner: "make full body couple base still falling for you (heart)", then "I think we already made it's base check onse".
- The 2026-12-11 base (`base_txt1`) was cut for the older couple model. Best possible placement leaves 485 of 927 mm2 of the v8 soles
  outside its pockets, so it does NOT fit: renamed `...-OLD-MODEL-HOLD.3mf`.
- New: `fig.py base JOB_base_v8.yaml base_v8 --figure color_v8/parts/groom.npz color_v8/parts/bride.npz --name Couple-base --render`,
  then `scripts/a1_base_project.py`. 107 x 69.8 x 15 mm, pocket 1.0 mm, plaque 86.7 x 13.9 mm, letters 7.5 mm, stroke 0.9 mm, red heart.
- A1: Bambu slice Success, warning empty, 0.20 mm, 88 min, 39.3 g black + 0.7 white + 0.4 red; verify_3mf PASS; letter gaps 5.0 mm2.
- `check_feet.py`: the soles of the final print files (groom STRONG-D, bride FACE3-STRONGEAR) equal the pocket source, IoU 1.000.
  Centre of mass 11 mm inside the soles' outline. Not tested: a real dry fit.
- `assemble.py` + `studio4.py` (HERO_BOUNCE=0) = couple on the base, 4 sides.
- Rule: after a model is regenerated, every base made before it is void; check the soles against the pocket before sending.
