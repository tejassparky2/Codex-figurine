# r3q (2026-12-18): bride brows, bindi, back edges
Input `color_r3p/parts/bride.npz`; groom unchanged (r3p).
1. `tools/q1_brows.py color_r3p/parts/bride.npz color_r3q/work/q1.npz`
2. `tools/q2_back.py color_r3q/work/q1.npz color_r3q/parts/bride.npz`
3. `tools/q3_tails.py` (brow tails), 4. `tools/q4_cheek.py` (cheek strands) -> `parts/bride.npz` (the version of steps 1-2 is kept in `parts_v1/`).
5. `tools/q5_hairline.py parts/bride.npz work/q5.npz`, 6. `tools/q6_left.py work/q5.npz work/q6.npz` -> `parts/bride.npz` (the version before = `work/q4.npz`). Views: `tools/hz.py`, `tools/hv.py`.
Pictures: `scripts/quick_render.py`.
Checks: `tools/bv.py` (brows, paint + clay), `tools/sv.py` (back arm). Clay moved max 0.24 mm, edges not shared by 2 faces: 0.
Open, hidden behind the groom: ragged purple edge at her neck front, small teeth where the hair meets the blouse on her right shoulder.
Not run: autocheck, B4 sweep, fragile gate, glue fit, export. Not approved yet.
