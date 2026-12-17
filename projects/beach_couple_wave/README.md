# beach_couple_wave: Pixar couple, 130 mm (2026-12-17)
Owner: "130mm make 3d model", "skin color is matte beige", "Beige skin so Apricot short".

- Art: owner's picture, cleaned once in ChatGPT (solid curls, clean beard edge, plain cloth, no chest hair), faces unchanged. `approved/couple_art.png`.
- Model: Tripo H3.5, 70 credits (690 left, 1 free retry unused), 1,919,382 faces, 0 open edges, 1 body. 75.3 x 58.6 x 130 mm. Hands 5 fingers, feet 5 toes.
- Colours (4, so 0 pauses on the 4 heads): skin Matte Beige, hair / brows / beard / dress / watch / eyes Black, shirt / teeth / eye whites Pure White, shorts Apricot.
- Numakers Beige Brown PLA+ (#986E52) was tried on the shorts: too dark brown (dE 14 to the art). It is NOT the same as Matte Beige (#B79A77), dE 15.

## Run (in color_r1)
`partmap.py` (part map, 7.5 min, GPU) -> `tools/run_r1.sh` (all steps to `work/final_r2.npz`) -> `tools/leak.sh` (clay | paint close-ups) -> `tools/hero.sh r2` (4 sides, 4.5 min).
- `b1_body.py` islands, black strip under the shirt hem -> removed; `clay_snap.py`; `f_face.py` faces in each head's own frame (`heads.py`); `edge_all.py`; `c_fix.py`; `d_lash.py`.
- Worked: both faces with ONE script, only the frame and 6 numbers differ. `d_lash.py`: lash tips = clay standing proud of a quadratic fitted to the cheek; replaced a round black blob.
- Failed first: closing gaps at the lash with a 0.45 mm radius made the blob; "white facing down = lip" at nz < -0.3 ate the teeth (they lean forward), nz < -0.75 is right.

## Open
- Owner's OK on the colours. Base text unknown. Then: flat soles (0.4 mm cut reaches 80 %), fragile check (waving wrist, necks), READY file + slice. None of these are done.
