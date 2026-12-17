# r3q (2026-12-18): bride brows, bindi, back edges
Input `color_r3p/parts/bride.npz`; groom unchanged (r3p).
1. `tools/q1_brows.py color_r3p/parts/bride.npz color_r3q/work/q1.npz`
2. `tools/q2_back.py color_r3q/work/q1.npz color_r3q/parts/bride.npz`
Checks: `tools/bv.py` (brows, paint + clay), `tools/sv.py` (back arm). Clay moved max 0.24 mm, edges not shared by 2 faces: 0.
Not run: autocheck, B4 sweep, fragile gate, glue fit, export. Not approved yet.
