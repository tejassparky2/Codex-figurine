# teal_shirt_bust: semi-realistic bust, man in a teal shirt, arms crossed (due 2026-12-08)

- Input: `input/owner_render.jpg` (1024², owner 2026-12-03 night: "make a 3d model for this it need to be delivered witin 8th").
- Precedent: `projects/cap_bust` (realistic bust render -> cleaned art -> Tripo Studio H3.5 -> approved on the first colour pass).
- JOB.yaml: bust, semi_real, 120 mm. Palette: Apricot skin, Black (hair, beard, brows, irises), Pure White (eyes, teeth),
  shirt = Royal Blue until the owner confirms (no teal spool), Yellow gold (watch case, bracelet, ring).
  Plan: 5 colours; gold sits low (arms), white high (face) -> one head swap gold -> white, to be checked at the tilt.

## Art (fal `edit_render.py`, gpt-image-2 edit, -q medium, cents)
Every edit branches off the pristine `input/owner_render.jpg`.
- `art/front_clean_v1.png`, `v2`: stubble -> one solid black beard (full jaw), solid side hair, stud removed, plain shirt.
  Reads much heavier than his light stubble.
- `art/front_clean_v3.png`: solid moustache + chin beard only, jaw stubble removed, same other fixes.
- `art/beard_options.jpg`: A = v1, B = v3, C = original. Sent to the owner with the Tripo spend question.

## Status
No credits spent. Waiting on: beard option, shirt spool, Tripo spend (H3.5 ~60 cr, as cap_bust).

## 2026-12-03: owner "Why fal use chatgpt in chrome" + "Just reduce the side of beard"
- Art fixes go through ChatGPT in Chrome (rule 2026-11-30); the fal edits above were a mistake (cents, discarded).
- ChatGPT (owner's account, chat "Edit Image Details"), one edit off the pristine input: solid trimmed black beard,
  full moustache + chin, SIDES thin (slim band along the jaw to the sideburns), solid side hair, stud removed, plain teal
  shirt -> `art/front_chatgpt_v1.png` (1254²). Compare: `art/compare_chatgpt_v1.jpg`. Shirt came out a brighter teal.
- Waiting: owner approval of this file + Tripo spend (H3.5 ~60 cr) + shirt spool.
