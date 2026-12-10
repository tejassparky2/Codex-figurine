# anime_elf_staff A3d report (Opus xhigh, ~55 min): designed lash bands
- Tool work/tools/a3d_lash.py: sculpted rim heights L 1.80 / R 1.24 -> shared band 1.52 mm; thickness t(s) 0.5 at the
  inner corner, smoothstep to 1.52 by s 0.45; offset polyline of the smoothed upper arc, close 0.4, gauss 0.1;
  3 tapered spikes per eye (L all sculpted s .56/.77/.83; R 1 sculpted + 2 mirrored), shared outer flick.
- Lash 2D L 20.33 / R 20.20 mm² (mesh 33.66 / 33.16). Totals: skin 3040.8, black 3861.2, white 19425.1, gold 2208.6,
  gem 52.9 mm² (cuffs/collar only). Pause: figure 0 stops at -45 and straight; staff 0.
- FINDING: mirrored R spikes came out broken: mesh edges 0.3-0.5 mm at the tips vs 0.1 at sculpted spikes. Fix =
  decal_refine.refine 3 levels near the outline before the cut (+207k faces). RULE: refine before cutting any designed
  shape narrower than ~3 face edges.
- Faults left: R outer-corner black tab ~1 mm into the white; L flecks outside the band; skin slivers inside both whites
  along the upper iris edge -> A3e (15 min). Checks: hair_edge OK, autocheck 318 findings untriaged (pre-refine),
  sawtooth not finished, colour_cleanup not run (no cleanup.json). Trims still texture edges.
