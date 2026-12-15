# couple bust r3m: bride upper lashes = comb removed + band on the surface (renders only)

Start: color_r3k parts. Groom = r3k groom. Run: `run_r3m.sh`.

1. Geometry (`tools/m1_membrane.py`, helpers `m0.py`): lash patch per eye = thin shelf blades + the lid strip within
   0.35 mm of the r3k lash outline + every thin spike (inward ray < 0.40 mm) within 1.1 mm, upper side only, eyeball
   faces excluded; border fixed, inside = uniform Laplace membrane, same triangles.
   - viewer-left: 28,007 faces, 18.14 -> 8.65 mm2, 13,534 vertices moved, median 0.29, max 1.41 mm
   - viewer-right: 31,773 faces, 21.56 -> 8.56 mm2, 15,401 vertices moved, median 0.57, max 1.82 mm
   - eyeball vertices moved 0; open / non-manifold edges 0; faces turned away from the front 5,088 -> 867 and
     4,005 -> 393; zero-area faces 0 -> 156 and 0 -> 454 (collapsed, not subdivided). Self-crossing not measured.
   - a strip 0.9 mm wide flattened the lid crease (first try); 0.35 + spikes keeps it.
   - left: a few small spikes at the viewer-right outer wing end, and the fine saw-tooth of the lid crease (not lash).
   - lower lid rim comb: not touched.
2. Paint (`tools/m2_band.py`): seed line = mesh edge eyeball / lid along the upper lid line + a 0.8 mm wing; band =
   geodesic distance (edge Dijkstra, field smoothed) < 0.60 mm, from a point over the first 1 mm at the inner corner,
   half width at the outer corner, wing to a point; triangles cut on the outline (1,482 edges; 2,272,530 -> 2,275,494
   faces, 0 bad edges); band 6.93 mm2; old lash black outside it -> skin 3.08 mm2; eyeball faces relabelled 0.
   Width 0.60, not 0.50: the bevel faces down, so 0.50 reads thin from her front (0.5 / 0.6 / 0.7 / 0.8 compared).
3. Looked at: hero crop (`renders/hero_lash_klm.png`), hero both eyes + elevation 25, her front both eyes, +-30,
   +-60, front elevation 25 (`renders/r3m_lash.jpg`): one even black line in each. One small black dot under the
   viewer-right outer corner from her front; no visible wing on the viewer-left eye.

Checks: lash_shelf PASS (0 mm2; there are no thin blades left, so it passes trivially). eye_opening and eye_rules do
NOT work on this geometry: without the lid-margin step their almond trace takes the bevel as part of the opening
(4.98 x 1.82 and 4.80 x 2.06 mm, r3k 4.74 x 1.55 / 4.63 x 1.63), read the lash as iris and refit the disc (r 0.83):
eye_opening left UNSURE, right FAIL; eye_rules 13 failing rows, lash width rows included. The irises are the r3k ones
(no eyeball vertex or label changed). face_gate and clay_check not run.
