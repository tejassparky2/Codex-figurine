# Wedding couple — regenerated separately, joined (regen v2)

**Deliverable:** `output/couple_regen_150mm.3mf` (+ `.obj/.mtl`). One watertight body,
59.93 x 51.03 x 149.90 mm, 1,312,637 vertices / 2,625,342 faces, 6 filaments.
The groom is 149.9 mm and the bride 129.1 mm, both heights taken from the key.

| slot | filament | hex | area % |
|---|---|---|---|
| 1 | white | #F4F2ED | 23.42 |
| 2 | dark brown | #3B281D | 3.03 |
| 3 | red | #B5212B | 30.57 |
| 4 | blue | #1E3A9E | 12.62 |
| 5 | apricot skin | #E8A87C | 6.44 |
| 6 | gold | #D4A72C | 23.91 |

## Sources
- Key image `images/couple_key_v1.png` (approved). Per-figure views are in `input/{bride,groom}/` and the prompts in `PROMPTS.md`.
- Bride: `models/bride.glb`. Groom: `models/groom_v7_h30.glb`.
  - The groom used Tripo H3.0 because H3.1 sculpted open eyes on 8 of 8 tries; H3.0 gave closed lids.
  - All task ids are in `tripo_jobs.json`.

## Commands (join/)
1. `prep_glb.py` → weld the GLB, convert Y-up to Z-up.
2. `place.py` → fit position and yaw to the key silhouette. Heights are fixed from `key_heights.json` (bride yaw 90, groom -90, residual 0.42 mm).
3. `assemble.py`, `repair.py`, `orient.py` → `*_r.npz`.
4. `overlap_x.py 2.6` → shift the groom +2.6 mm in X (`shift.json`) to clear the torso, legs and hem. The kiss is then <=1.56 mm deep.
5. `cut_bride_hands.py 52` → trim her fingertips past the bangles (x > 52 mm). They were hidden inside his sleeves anyway.
6. `union.py _c` → manifold3d union, welded with manifold's merge vectors.
   - Pinch points were then opened by 20 um: the 3MF's `%.6g` text rounds a 3 um opening back shut.
7. `measure.py` → `tones.json`; `color.py` uses per-figure tone tables plus height rules; `tidy_low.py` folds specks between the jasmine.
8. `paint_lashes.py 0.46 2.1 5.8` → the groom's closed-eye lash lines.
   - Painted dark brown in the bride's style, a little lighter, per the user's request on 2026-11-17.
   - The centre line is a symmetric quadratic fitted to his texture's dark lash arc (z ~128.5).
   - The stroke is a tapered crescent 0.46 mm at its fullest, with an outer flick.
   - The eye regions were refined twice, 1->4, with conforming red-green closure first (still watertight).
   - Output: `couple_fused_l.npz` / `labels_l.npy`. These are what ship.
9. Ship with `mesh3mf.write_colorgroup_3mf` / `write_obj_mtl`.
   - Then run `verify_3mf.py` (passed: watertight, 1 body) and `render_3mf.py`, which writes `output/couple_regen_150mm_views.png`.
10. Run `barista/sheet.py` for the 4-side turnaround and `barista/hero.py` for the hero.

## Deviations from the approved art
- **Hand clasp.** Both Tripo models put their two hands together on their own centre line and fused them to the belly; the geodesic distance from hand to torso is about 15 mm.
  - Placed nose to nose, the bodies are 0.7 mm apart at hand height, while the key shows about 5 mm.
  - In the key the clasp sits in front of both bodies, on the camera side. In 3D the hands interpenetrate.
  - From the hero angle it reads as a clasp, but not as the key's clear "his hand over hers".
  - Tried and rejected:
    - Sliding his fists toward him: they disappear into his own cuff.
    - Bending the forearms: the arms are fused to the belly.
  - A proper fix needs new per-figure art with the clasp hands posed toward the viewer.
- **Groom lashes** are painted (see step 8). The lid geometry is the v7 Tripo sculpt.
- Head-chain beads: the texture's orange beads quantise to gold, and a few tiny ones to skin.

## U1 (4 toolheads)
All 6 filaments are live together from z 59.8 to 123.0 mm: 316 of 750 layers have more than 4. No pair of colours is ever layer-disjoint, so this does not fit 4 heads without a split (EXP-085).

## Checks run
`verify_3mf.py` and `render_3mf.py` on the shipped file, plus Cycles face and eye close-ups, the turnaround and the hero.
**Not yet opened in a slicer.**
