# Scarf lady + Labrador (semi-realistic, art stage)

Owner 2026-12-19: "Make this in printable colors and make it printable simplified scarf", "Use chatgpt also fix that palm position", "The palm should be other side as arm proportion".

Art made in ChatGPT (owner's account, Chrome), one chat:
- v1 (renders/chatgpt_v1.png): flat colours + 5-band scarf + hand, but turned cartoon (face and dog changed): rejected by me.
- v2: "start from my ORIGINAL ... keep the semi-realistic style, her real face": likeness back. Hand still palm down.
- v3 (renders/chatgpt_v3.png): only the hand changed, palm up, biscuit across the fingers, thumb on top. Sent to the owner.
- v4 (renders/gemini_v4.png, Gemini on the tejasnnnp account): owner "No pam should be other side use gemini": her LEFT hand with the palm to the camera, thumb on top. Sent.
- v6 (renders/composite_v6.png): owner "Her head seems compressed?": Gemini v5 restored the face width from the original (and wrongly the old scarf); v6 = v5 head composited on v4. Sent.
- v7 (renders/composite_v7.png): owner sent a reference with MUFFIN on the harness + "Make 3d model use all our latest things". Gemini added the plate but also brought back knit + striped scarf, so only the harness area (1480-1960 x 750-1230 px) was pasted onto v6.
- Views (multiview recipe): Gemini 2x2 sheet (gemini_4views_v1.png) broke the side views (dog turned away, left view not turned); second ask with the camera spelled out per side (gemini_sides_v2.png) held the pose: from the dog's back + from her back. ChatGPT flatten skipped: Gemini output already flat.
- Open before Tripo: owner OK on the set, size (130/150/180/200), spend (~55 cr multiview / ~40 single).

Spools (measured CIEDE2000 from the owner's art to docs/filament_seed.json):
| Part | Art | Spool | dE |
|---|---|---|---|
| skin | warm | Apricot #E6BAA8 | (lit sample; standard skin) |
| hair, trousers, harness, dog nose | #2F2A27 / #3D3938 / #242128 | Black #0E0E10 | 9 / 14 / 7 |
| sweater + scarf blue | teal #215D76 | Royal Blue #01387B | 16 (no teal spool on the shelf) |
| scarf yellow, biscuit | #FDC02F / #FECA61 | Yellow #FFCC33 | 4 / 5 |
| scarf grey | #8B9193 | Simply Silver #8C979D | 3 |
| dog, cup, shoes | #F4CFA1 / #F2D5B3 / #FDE0C2 | Light Beige #D7CAAB | 8 / 7 / 9 |
| eye whites, teeth | | Pure White | |
| dog tongue | #B3665A | Pink #F1B3C0 | |
Base in the art = black disc; our base is made separately (A1), smallest.
Next: owner approves the art (and the Tripo spend) -> Gemini side/back views (pose holds) -> ChatGPT flat -> Tripo.

## Tripo (2026-12-19, owner "Go on", "150mm")
Studio HD Model, single image approved/scarf_lady_muffin_v7.png (the 3/4 side views were not fed to Tripo: Studio multi-view wants orthographic sides), Ultra, 4K, Remove Lighting, PBR, 2 M polycount. 70 credits (2190 -> 2120). Task 7ad6fa04-2e84-4fba-b089-7a307fe4590d (models/tasks.json), ~4 min.
Intake: 1,962,302 faces, 162.7 x 122.4 x 150.0 mm (150 includes Tripo's thin oval base), open edges 0, non-manifold 0, 1 body, soles 100 % on the floor. MUFFIN letters and scarf bands are sculpted (raised / grooved). Intake found 1 head (dog not counted) and no eyes for person1: overrides needed before the face step.
Open: keep Tripo's base as the plinth or cut it and make our smallest A1 base (owner).
