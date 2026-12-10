# anime_elf_staff A3 report (Opus xhigh, ~55 min): union + decimate + first colour
- Geometry: A2d add-ons unioned into figure_a2c (2.09 M faces, 1 body, 100,357 mm3; one void body dropped), then
  bambu_simplify to 1.00 M (edge median 0.215 mm) -> work/figure_a3_geo.npz (tools/a3_geo.py).
- Colour (tools/a3_color.py): s1_label graph cut, silver -> white; skin 3060, black 3855, white 19408, gold 2209,
  gem 57 mm² (real gems ~46-53: 3 false face gems from iris paint). Eyes RULES 4.9 from the TEXTURE (iris 0.52 x H,
  catchlight upper right as in the art, lash 0.48, decal_refine + 4 conforming cuts).
- Staff (tools/a3_staff.py): tip gold by t, orb by sphere fit (R 5.343, rms 0.099) + conforming cut; ribbon left GOLD
  (wrong).
- Pause: figure -45 4 colours 0 stops (straight 0); staff 0 stops.
- Coordinator review (renders/a3_face.png): eyes NOT on the sculpt (sculpt has big round eyeballs, raised lid rim,
  lash spikes, brow pads) -> double lash, white wedges, gold specks. Trims keep texture edges. Checks not run.
-> A3b (A3B_BRIEF.md): eyes/brows on the sculpt, ribbon red, trims traced + csmooth, cleanup + checks.
