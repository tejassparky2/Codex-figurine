# Hiker figurine (chibi, backpack + trekking sticks)

- `input/hiker_original.jpg`: art from the owner (2026-11-27).
- **Owner:** "Pant cap stick scarf shoe black".
- **`art/hiker_black_v1.png`** (ChatGPT edit, chat "Edit Image Black Items"):
  - trousers, cap, both trekking sticks, neck scarf and shoes solid black;
  - hair and beard solid black with clean edges;
  - face, pose, navy jacket, blue straps and grey mat unchanged.
  - The wrist strap on the right stick is gone (simpler to print). Side by side: `art/original_vs_v1.png`.
- **Waiting for:** the owner's approval of v1 before any Tripo credits are spent.
- **Approved:** the owner said "Ok make 3d model tripo" on 2026-11-27, so v1 is now `approved/hiker_front.png`. The grey-mat choice is left for colouring.
- **Tripo H3.5 task 411de91b** (single image, 60 credits, balance 1230 → 1170) is recorded in `tasks.json`.
- **Owner, "Shouldn't you make all 4 sides?":** ChatGPT views in `views/` (one fresh chat each, approved front attached). Sheet: `views/four_views_v1.png`.
  - `hiker_back_v1.png` matches the front: backpack, mat, cap strap, sticks at his sides.
  - Both side views (`hiker_side_faceleft_v1.png`, `hiker_side_faceright_v1.png`) move the sticks in front of his chest; in the front view they are held out at his sides.
  - **If a re-run is needed, use front + back only.**
- **Tripo 411de91b result:** `models/hiker_411de91b_textured.glb` (141 MB).
  - 4,718,812 faces; welded: 0 open edges, 1 non-manifold edge, 1 body. At 150 mm tall: 64.4 × 61.1 × 150 mm.
  - Strip `models/hiker_411de91b_tripo_strip.png`; face check `models/hiker_411de91b_face_check.png`.
  - **Front:** the face matches the art; the sculpt has round Pixar eyes and separate teeth.
  - **Back:** Tripo guessed it as a plain blue pack with a flap and the grey mat on top, simpler than the ChatGPT back view. That is fine for printing.
  - **Sticks:** about 2.4 mm thick, so printable but thin.
  - No front+back re-run so far (60 credits saved).

## 2026-11-27: coloured for the U1 (owner: "Colors this and make stick tick so it won't break")
- **Pipeline:** Codex-figurine `claude works/hiker/`.
  1. `make_printable.py inputs-raw/hiker.glb 150 1000000`: watertight, 1 body.
  2. `thicken_sticks.py`: each stick below the hand pushed out 0.9 mm from its own axis, fading over 5 mm under the hand. About 2.6–2.7 mm → about 4.4–4.7 mm thick, still watertight. The original is kept as `printable_thin.npz`.
  3. `sample_texture.py`, then `label.py 4`: 7 classes with height limits.
  4. `smooth3d.py`.
  5. `facecam2.py` (x −18..18, z 96..130), then `design.py`: Pixar eyes (white, iris r 3.0 mm in black, white catchlight, existing lash) and every face edge smoothed.
  6. `contour_split`, then `decal_refine` twice.
  7. `export.py`, `render_outputs.py`.
- **Delivered in `out/`** (U1 copy in Downloads):
  - `Hiker-U1-150mm.3mf`: print this.
  - `Hiker-150mm-finish-guide.3mf`.
  - Renders: `Hiker-4-sides.png`, `Hiker-front.png`, `Hiker-front-face.png`, `_views.png`.
  - `print-notes.txt`.
- **Heads at the start:** T1 Black, T2 Navy #26244F, T3 Blue #1E8FD0, T4 Apricot.
- **Pauses** (each clears both colours by at least 0.46 mm, asserted):
  - A, 81.06 mm: T4 skin → grey (mat);
  - B, 93.96 mm: T2 navy → skin (face);
  - C, 101.11 mm: T3 blue → white (teeth, eyes).
- No hand-painting.
- **Checks:** verify_3mf passed on both files (watertight, 1 body, 64.38 × 61.07 × 150 mm, 1,716,788 faces). render_3mf done. Not sliced.
- **Spools:** check the navy and blue spools against `docs`/filament stock; the colours above are preview values.
- **Owner, "fix color leaks and can shoe have blue as art":** `fix_leaks.py`.
  - Black texture shading became the neighbour colour: gaps between the shoulder straps and the jacket, the mat-roll centres, forearm wedges.
  - Grey padding on the straps → blue. Grey and other specks merged.
  - Kept black: stick grips, chest buckle and zip, mat-strap buckles.
  - **Shoes like the original art:** blue collar and side panels; black sole, rounded toe cap and laces. The blue prints from T3, which is already loaded at that height, so no extra pause.
  - Pause A moved to 82.07 mm (the mat now starts at 83.92). B 93.96 and C 101.11 are unchanged.
  - verify_3mf passed on both files; render_3mf done. Not sliced.
- **Owner, "Please color the strap and shoes correctly":** matched to the original art.
  - **Shoulder straps:** blue with the dark trim along their edges (grey-taupe in the Tripo texture, dark grey in the art). It prints **black**: grey cannot print there, because T4 is skin for the hands until 82 mm. Strap buckles black; the trim's edge smoothed.
  - The earlier "strap padding → blue" was reverted: that padding was this trim.
  - **Shoes:** blue collar and side panels; navy toe cap, heel counter and eyelet strip (T2 navy is free at shoe height); black sole and laces.
  - Heads and pauses unchanged (A 82.07, B 93.96, C 101.11 mm). verify_3mf passed on both files. Side by side: `out/art_vs_model.png`.
- **Owner, "change scarf color to silver same as roll":** `scarf.py` turns the neck scarf grey, the same filament as the sleeping mat.
  - Method: flood fill over black from seeds on the scarf, stopped at sharp creases; downward-facing beard underside and hair behind the ears excluded; small black holes in the folds filled.
  - It starts at 82.35 mm, above pause A, so it never meets the hands' skin on T4. The bottom of the V opening below that stays black.
  - **Pause A moved to 81.29 mm.** B 93.96 and C 101.11 unchanged. verify_3mf passed on both files. Close-up: `out/Hiker-scarf-closeup.png`.
- **Owner, "There are color leaks on scarf and straps please fix them":**
  - **Front straps:** `strap2d.py` redraws them at 40 px/mm on the front camera, then `decal_refine` paints them in.
    - Texture black cleared; compact buckles and the zip kept (blocky-shape test).
    - Navy/blue edge smoothed (sigma 0.3 mm); a clean 0.7 mm trim along the outer edge only. The beard is masked off.
  - **Shoulder sides** (not seen from the front): ragged black cleared, then a smooth 0.6 mm band in front of the strap (`fix_edges.py`).
  - **Scarf:** black and navy streaks in the folds → grey (`fix_edges.py`).
- Mesh: 2,116,826 faces. Pauses unchanged (A 81.29, B 93.96, C 101.11). verify_3mf passed on both files.
- Close-ups: `out/Hiker-straps-scarf-closeups.png`. Not sliced.
- **2026-11-27, owner: "Send this to neon folder, I say it to finish":** copied to Codex-figurine `neon works/g_hiker/` (local only).
  - Files: GLB, the thick-stick printable npz and its script, both art images, the back view, the texture turnaround, `README.md` with all colour rules and U1 constraints, and Claude's attempt in `claude_attempt/`.
  - Gemini is asked to write `METHOD.md`.
  - Claude's memory note `learn-from-gemini-neon` says to compare and learn once Gemini finishes.
- **Owner, "Well it did almost same, can you try colors leaks fix and make sure stick touching base"** (Gemini's g_hiker had the same floating sticks, 3–5 mm off the bed):
  - `sticks_to_base.py`: the bottom 16 mm of each stick is stretched down, giving a flat foot about 3.6 mm across on the bed (z = 0). Both tips were floating at 3.4 and 4.7 mm. Still watertight.
  - `fix_edges.py`: shoulder-side ragged black removed (no band there); grey allowed only on the mat and scarf (Gemini's rule); black specks on the torso merged.
  - `smooth_shoes.py`: shoe panel edges smoothed.
  - Pauses unchanged (81.29 / 93.96 / 101.11). verify_3mf passed. 15-panel leak audit: `out/Hiker-leak-audit.png`; feet on the bed: `out/Hiker-sticks-on-bed.png`.

## Base, 2026-11-27 (owner: "Base for hiker: Keep Climbing, Keep Smiling")
- `base/out/Hiker-base-Keep-Climbing-U1.3mf` (copy in Downloads): owner said the 170 mm one-line base was too wide, so the text is on TWO lines ("Keep Climbing," / "Keep Smiling", 6.1 mm line height). Base 80 x 74.8 x 18 mm, black, sloped front; plaque 55.7 x 17.5 x 1.5 mm, white Poppins SemiBold raised 0.85 mm. No heart, no logo.
- Top pocket 1 mm deep from the 130 mm hiker's own footprint: both shoes AND both stick feet (6 contact patches), +0.8 mm clearance. Glue the stick feet too: it locks both ends of each stick for shipping.
- T1 Black, T2 Pure White. No pauses. Built with `base/build_base.py` (copied from the cap-bust base). Renders `base/out/Hiker-base-front.png` (hiker shown in the printed colours: royal blue jacket, light blue straps).
- Army doctor couple, same day: owner asked for the model; sent Gemini's `neon works/g_couples/out/g_couples-U1-150mm-neon.3mf`. Its pauses (7.89 / 30.00 / 85.56 mm) work upright only: at -34.5 deg yellow overlaps black by 11 mm and skin overlaps green.

## 2026-11-27 evening: hiker print CANCELLED, on hold for Indigo blue
- No navy on the shelf; the owner cancelled the started print and ordered **Indigo blue** (plus Army green) from WOL3D, delivery by Porter.
- When it arrives, print `Hiker-U1-130mm.3mf` upright with T2 = **Indigo blue** (jacket, shoe toe caps), T3 = Blue (straps): same 3 pauses, Orca layers 441 / 509 / 548 (see `out/Hiker-130mm-PRINT-CARD.txt`). Re-check the layers against the new G-code; Orca's layers move if any setting changes.
- Before reprinting: optionally thicken the 2.9-3.2 mm stick neck under each hand to 4 mm (the only thin spot).
- Base `base/out/Hiker-base-Keep-Climbing-U1.3mf` (80 mm, two lines) can be printed meanwhile: black + white only.
