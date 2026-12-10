# A5 report (2026-12-10, worker Opus xhigh, 30 min; renders only)
Final: `work/figure_a5.npz` (2,205,438 faces, 0 open), `work/staff_a5.npz` (167,294 faces, 0 open). V1 colours (white hair, gold trims).
Chain (in work/): a5_look -> a5_orb (staff) -> a5_button -> a5_cuff 0.05 -> a5_eyes2 (runs a5_eyes) -> a5_islands -> a5_fill -> a5_renders, a5_eyecmp.

| Item | Done? | Evidence / reason |
|---|---|---|
| Orb all red | DONE | sphere fit R 5.375 (p95 resid 0.133); 56.9 mm2 gold->red |
| Ribbon (skin bit = ear tip between short tails) | NOT DONE | art ribbon is long to the hand: new geometry + fragile gate, needs owner OK |
| Clay lash ridges black (owner: "Even clay geometry not colored properly on eyes") | DONE | 2D face-frame SDF + conforming cut; skin->black L 7.85 / R 9.64 mm2 + 0.55 mm2 pockets |
| Art strokes where the clay has none | DONE | 1 stroke (R upper outer, 0.45-0.65 mm wide) |
| Lash count art vs model | PARTLY | L up 5/~5, L low 4/3, R up 4/~4 (+clay corner spikes), R low 4/~5 |
| Liner weight | NO CHANGE | carries the sculpted spikes |
| Raised-arm cuff gold by sculpt | DONE | 64.1 mm2 white->gold; art's thin white stripe + red gem not made (gem = 5th colour) |
| Shoulder button | DONE | gold disc R 2.25 on the sculpted ring, 28.2 mm2 |
| Specks | PARTLY | islands <0.5 mm2 102 -> 88; 12 are real lower-lash bumps (declare at gate); colour_cleanup not run |
| Mesh density | TODO | 2.21 M faces: compact_paint before export |
FAILED: lash detection by mesh relief (a5_lash.py, coarse cheek faces swamped the tips); first a5_eyes pass painted art strokes beside skin bumps.
