# Couple bust — likeness restart (customer rejected the earlier bust as "totally different people")

Real photo: `input/customer_real_photo_screenshot.jpg`. It is a 930x2048 phone screenshot, about 170 px per face.
Face crops at 4x: `input/groom_face_x4.png`, `input/bride_face_x4.png`.

## Art (ChatGPT, chat "Create Wedding Bust Image")
1. `art/likeness_bust_v1.png` — likeness-first, detailed real outfits. Recognisably the same couple.
   - Prompt: real photo + both face crops, each face's distinguishing features listed, "do not beautify".
2. `art/likeness_bust_printable_v1.png` — the same faces in a chunky printable style:
   - plain colour blocks
   - one gold band on the turban
   - one thick pearl strand fused to his chest
   - mundavalya strands fused flat against her cheek
   - palette limited to red, white, gold, royal blue, green, skin and dark brown
   - The bride drifted generic.
3. `art/likeness_bust_printable_v2.png` — the bride corrected: round face, big open smile with teeth, jasmine bun with red flowers. Her cheeks may be slightly too full.

## Next, only after the CUSTOMER approves one printable version face-by-face
- Ask the customer for full-resolution originals and face close-ups.
- Generate the 4 views (front / behind bride / back / behind groom) from the approved image, the same way as `tripo_body_join/regen/bust_cg`.
- Run Tripo multi-view, H3.0 first: H3.1 opened the groom's eyes in earlier jobs.
- Check the sculpted faces in clay next to the real photo BEFORE colouring.
- 7 filaments (red, white, gold, royal blue, green, skin, dark brown). The U1's 4 heads would need a split or M600 swaps.

See EXP-087 in `docs/auto_coloring.md`.
