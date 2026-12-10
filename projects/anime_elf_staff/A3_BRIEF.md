# anime_elf_staff A3: union + decimate + COLOUR figure and staff (URGENT, 45 min, renders only)

Read: docs/PROVEN_METHODS.md (every row applies), docs/SCRIPT_REGISTRY.md (use the A rows; new code only for GAPs),
JOB.yaml, A2C report notes below, A2D_REPORT.md, `approved/elf_staff_art.png`, customer ref (local only)
`input/customer_cosplay_ref.webp`. Checkpoint to "main" at ~20 min. No export/slice/READY, no git.

## 0. Geometry (first, ~5 min)
- Union `work/a2d_add.npz` (A2d strength add-ons) into `work/figure_a2c.npz` with manifold3d (as `a2d_build.py` test
  union did); drop void bodies |vol| < 0.01; must be 1 body, watertight. The add-ons carry the host label.
- Decimate the union to ~1.0 M faces (`scripts/f1/bambu_simplify.py`, as `work/tools/a2b_decimate.py`), keep rgb /
  parent / kind via nearest face with matching normal -> `work/figure_a3_geo.npz`. Staff stays `work/staff_a2c.npz`.

## 1. Colours (owner decisions in JOB.yaml)
Figure, 4 heads, 0 stops at -45: Matte Beige skin, Black, Pure White, Yellow (gold).
- Hair + brows -> PURE WHITE (silver cannot fit; owner chose this plan). Hair ties black.
- Coat, cape, skirt, collar -> white; trims, cuffs, epaulette buttons, hem bands -> gold; belt, tights, boots -> black;
  belt buckle + boot buckles (silver in the art) -> white (say so).
- Cuff / collar GEMS (red in the art): label them as their own class `gem` (keep the faces listed) and print them GOLD
  by default; the owner may still choose hand-painted red. Report gem area in mm².
- Tripo red/gold paint on the knuckles and remnants near the sockets -> skin (fingers are skin).
- Eyes: PIXAR rules (RULES 4.9, memory printed-eye-construction): white socket + BIG BLACK iris (never the art's
  brown/red) + ONE white catchlight on the ART's side, same in both eyes + thick upper lash; follow the SCULPTED eye
  opening and the sculpted iris if present (owner rule 2026-12-10: trace features to the sculpt, like the family 70th
  glasses). Use decal_refine (2 levels in the eye windows) + conforming_cut + mean-vertex labels (the ssm r1b fix).
- Mouth: small smile line as sculpted (skin or one dark line only if the art shows it); no lipstick.
Staff (lying-flat part, 2 colours, 0 stops): red rod, red orb, red ribbon, red collar ring (A2c, t 26.2-29.5);
gold crescent, gold collar section with the rings, gold bottom tip (last 6 mm). Split by SHAPE (kind/axis position +
sculpted ring grooves), conforming cut on the edges, not by texture.
## 2. Method
Base labels with the registry's Lab graph cut (`seated_sweatshirt_mala/color_r1/s1_label.py`, edit prototypes) or
texture-nearest + clean; edges traced to the sculpt creases (trims/cuffs/belt are raised: relief map +
conforming_cut); `colour_cleanup.py` with protect masks; `autocheck.py` report only; `hair_edge_score.py`;
`view_sawtooth.py` on the face. `pause_plan` on the final labels: figure at -45 must be 0 stops with 4 colours
(gems gold); staff 0 stops.
## 3. Renders (filament colours, flat-lit, plain sweep; memory: previews-in-slicer-colours, hero = FRONT)
Assembled hero front, 4-side turnaround (one locked lens), face close-ups yaw 0/+-35/+-60/+-90, hands with staff,
staff alone, and art side by side. Report: areas per colour, pause plans, checks, faults, PROVEN row table.
