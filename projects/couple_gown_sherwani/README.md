# Couple: champagne gown + purple sherwani (Pixar/chibi, standing, holding hands)

Owner sent the art 2026-12-03: "Now model for this". Input `input/couple_art.png` (480x640).

## Art prep before Tripo (ART_CHECKLIST, RULES 3), fal edits via `scripts/edit_render.py -q medium`, both off the pristine input
- v1 `art/couple_clean_v1.png`: tilak removed, stubble -> solid beard (came out FULLER than the stubble), sherwani plain
  (collar border, buttons, pocket square kept; embroidery, brooch, chain removed), gown plain, mehndi -> skin, chest dot
  removed, solid hair. Edit also dropped the watch and the hair ornament.
- v2 `art/couple_clean_v2.png` (recommended): same, but a thin close-trimmed solid beard on the stubble outline, watch kept.
- Compare: `art/compare_v1_v2.jpg`.
- Tilak to paint FLAT after colouring: red, centre of his forehead (from the original art).
- Open: bride rule (hair pulled back + jasmine veni) not applied: gown with open curls, owner to say.

## Next
Owner approves one file + the Tripo spend -> copy to `approved/`, generate in Tripo Studio (web account), then the default workflow.

## Tripo (2026-12-03)
Task `a3d743ee-9e54-4036-8b9f-e5d0b915cfcf`, Studio HD Model, 70 credits (1050 -> 980). `models/couple_v2_textured.glb`:
4.82 M faces, 110.2 x 78.6 x 150 mm, 0 open edges, 3 bodies. Intake: `intake/` (`fig.py measure`).

## Round 4 (2026-12-04, in progress): recipe in CLAUDE.md "HANDOFF ... 2026-12-04"
- color/r4/headcam.py groom done (frame from intake person2). Bride frame still to estimate. Start mesh whole/final_r2v.npz.
