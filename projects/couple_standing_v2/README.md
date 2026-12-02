# Standing couple v2 — new photo (2026-11-17)

Input: `input/customer_photo_screen.jpg` — phone photo of a laptop screen showing SMP_4007.JPG (5472x3648 original).
The full-resolution original would give better faces; ask the customer for it.

## Art (ChatGPT, chat "Create Wedding Figurine Image")
- `art/standing_v1_preview.png` — bride and groom only, standing side by side on a round base. Style reference was
  `couple_likeness/art/numakers_A_black.png`. This is a 395x591 screen capture, because Chrome blocks downloads from
  chatgpt.com. Save the full 1024x1536 image from the ChatGPT chat.
- Prompt: only the couple, background and other people removed; full body; matte PLA look; flat colour blocks;
  real faces; outfits simplified into large printable shapes; hair, beard and turban solid black.

## Open points
- The garlands are pink and white. Pink is not in the Numakers list we use. Ask before printing.
- Approval gate: no Tripo spend until the customer approves this render.

## v1 standing, semi-realistic (from customer_photo_standing.jpg) — the current direction
- The user rejected the cartoon `standing_v1_preview.png`. They want semi-realistic figures, the pose of the NEW photo only (no kiss
  reference), Numakers hex colours, and simplified dress patterns.
- ChatGPT chat "Create 3D Figurine". Prompt: same pose as the photo, full body on a round base, only these colours: Pure White #F1ECE1,
  Apricot #E6BAA8, Bahama Yellow #FFCC33, Nuclear Red #BB1E10, Imperial Red #6E0B05, Black #0E0E10.
- `art/standing_filament_v1.png` — 800x1200, captured in two tiles: the blob was redrawn into a fixed full-screen <img>, then zoom
  screenshots were stitched. Chrome still blocks downloads from chatgpt.com.
- `art/real_vs_filament_v1.png` — real photo next to the figurine, for the customer.
- The garland leaves are green, which is not in the palette. They could go to yellow or be dropped.
- v2 (`art/standing_filament_v2_red.png`, `art/real_vs_filament_v2_red.png`): maroon turned to Nuclear Red, at the user's request.
  Maroon is not on the shelf. Use only filament we actually have.

## Tripo models (2026-11-17), H3.1 multi-view, second account; see tasks.json
- Views: `views_full/` and `views_bust/` (front, bride_side, back, groom_side) were made in ChatGPT, one view per prompt in the same chat.
  - The first full-figure side view came out at about 60°. `views_full/bride_side_rejected_60deg.png` was redone as a true profile.
- Slots: Tripo Left = bride side, Right = groom side. The same convention as couple_likeness.
- `models/standing_full_h31.glb` (task 9102f8b8, 1,888,326 faces) and `models/standing_bust_h31.glb` (task 318d7172, 1,936,814 faces).
- Renders are in `renders/full` and `renders/bust`: tex_sheet, tex_hero, clay_sheet. render_bust.py's "right" camera is the BRIDE side.
- Known: the full figure's back texture has gold teardrops bleeding onto the groom's churidar. The colour pass will flatten it.
- Next, once approved: weld, 120 mm, repair, Numakers colour (no maroon), verify_3mf / render_3mf.

## Bust v2 (2026-11-17) — fresh ChatGPT bust and a new Tripo build
- ChatGPT chat "Create Bust Figurine Image". The bust was made straight from customer_photo_standing.jpg: red, no maroon, clear eyes, no pink make-up.
  The sides and back were made in the same chat, one view per prompt. They are in `views_bust2/`.
- Tripo task 9fccb1c4 (H3.1, 55 credits, 1530 → 1475). `models/standing_bust2_h31.glb`.
- Pipeline: `run_print.sh bust2` → `face_features.py` → `eye_whites.py` → export / verify → Blender hero.py + sheet.py.
  - `face_features.py`: brows, lash lines and pupils go black, judged against each face's own skin L, with a gentler threshold in the upper face for brows.
    Lips are red for the BRIDE only; the groom's lips become skin (user instruction). Tilak and bindi stay red: small midline red islands.
  - `eye_whites.py`: the eye island's lighter 40% becomes white, the dark core stays black as the iris. A brow merged with its eye is split at the height of the other eye.
- `print_bust2/output/couple_standing_bust2_120mm.3mf`: 117.5 x 55.8 x 120 mm, watertight, 1 body, verify_3mf passed. Not opened in a slicer.
  Area: white 25.1, black 15.2, red 35.4, green 1.2, apricot 12.9, gold 10.2 %.

## Pixar (studio prompt) version, 2026-11-18 — `pixar/`
Customer agreed to Pixar style. Front made in ChatGPT with the Yours3D studio STEP 1 + STEP 2 (POSE-LOCK variant) plus customer notes:
plain clothes with gold borders, maroon -> Nuclear Red, black hair/beard, bride hair pulled back with a long white jasmine veni.
Then edits, each "DO NOT CHANGE ANYTHING ELSE": garlands pink -> red and green -> gold (5 colours: white, red, gold, black, skin).
Side and back views were made one chat per view from the front, with the near person and face direction named.
Sheet: `pixar/views/four_views.png`. Skin shifted to #DEA485 (skin_to_filament.py); `*_chatgpt.png` are the untouched originals.

### Print file (2026-11-18): `print_pixar/output/*_150mm.3mf`
150 mm, 5 filaments, watertight, 1 body, verify_3mf passed. Painted with projects/pixar_paint.py + pixar_face_pass.py (see EXP-090).
Renders: print_pixar/output/*_hero.png, *_turnaround_sheet.png, *_150mm_views.png. Art comparison: print_pixar/compare_final/.
All 5 colours share layers in the head/upper-body band, so this does not print in one piece on the U1 (4 toolheads). Not opened in a slicer.
