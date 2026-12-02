# man_black_polo

- Source: owner-supplied Pixar render (black polo, glasses, holding a glass), 2026-11-19.
- Owner chose to run Tripo on the art as is (no cleanup of the wire glasses, streaky grey hair or clear glass).
- Tripo Studio web, Best Quality, task d3a4cb08 (55 credits, balance 750 -> 695). See tasks.json.
- Export: tripo_d3a4cb08.glb (4K GLB, 1,974,166 faces).
- Check: welded 987,049 verts, 0 open edges, 0 non-manifold, 1 body, watertight. Skip convert_model.
- Size at 120 mm: 41.6 W x 44.3 D x 120 H mm.
- tripo_views.png: front / right / back / left point-splat of the texture (the black dots are splat gaps, not the model).
- Next: owner approval of the model, then colouring per docs/COLORING_PLAYBOOK.md.

## Colouring (2026-11-19): Codex-figurine pipeline, round 2
- Ran `claude works/man-with-drink-r2/` in github tejassparky2/Codex-figurine (branch claude/man-with-drink-r2).
  The repo already had this customer as "man-with-drink" (older Tripo model, 220 mm), so the same height and owner
  decisions were reused.
- Delivered (copied here in out/): Man-with-drink-U1-220mm.3mf (print), Man-with-drink-220mm-finish-guide.3mf.
- Palette: Apricot #E6BAA8, Black #0E0E10, Simply Silver #8C979D, Orange #F9A800 -> Pure White #F1ECE1 (pause at 120 mm).
- 76.24 x 81.27 x 220 mm, 1,021,838 faces, watertight, 1 body.
- Faces: silver 38.24%, black 33.78%, skin 27.23%, orange 0.48%, white 0.28%.
- verify_3mf passed both files; render_3mf: out/Man-with-drink-finish_views.png.
- Deviations from the art: silver glass (clear isn't stocked), thick silver frames (Tripo sculpt), black irises and brows, solid grey hair.
- Not sliced, not printed. Practice gate FAIL (see the repo README).

## Round 3 (2026-11-19): customer says the likeness is low
- **Customer's notes:** the smile gap between teeth and gums; head tilt wrong; resemblance low.
- **Their target image is `input/customer_target.jpg`.** It is the Codex round-1 `photo-front.jpg` (identical sha256), NOT `input/original.jpg`, which the round-2 model was made from.
- **Art:** ChatGPT edit of the target, keeping the face, smile, teeth gap and tilt; thicker aviator frames; solid hair and brows → `approved_r3/front.png` (owner approved).
  - Side and back views: one fresh chat each → `approved_r3/{left,right,back}.png`. Sheet: `approved_r3/four_views.png`.
- **Tripo H3.1 multi-view**, task 44d6aa1e (55 cr, 695→640):
  - slots Front / Left = faces image-left / Right = faces image-right / Back;
  - outputs `tripo_r3_44d6aa1e.glb` and free retry `tripo_r3_retry.glb`.
- **Likeness sheet** `likeness_rounds.png` (lit grey geometry, same camera):
  - Round 3 has the customer's wider lower face.
  - But the eyes are sculpted nearly shut, with heavy wrinkles: the art's smiling squint was exaggerated.
  - Round 1 (Tripo from the customer's exact image, one view) has the most open eyes and the closest glasses shape.
  - No owner decision yet.

## Round 4 (2026-11-19): side views edited to open the eyes
- **Art:** `approved_r4/`. Same front as round 3. Left and right views were edited in ChatGPT: "make his eye clearly open ... smooth skin around the eye, no deep wrinkles". Eye before/after: `approved_r4/eyes_before_after.png`.
- **Tripo H3.1 multi-view**, task f40b6cef (55 cr, 640→585):
  - `tripo_r4_f40b6cef.glb` (1,904,884 faces);
  - free retry `tripo_r4_retry.glb` (1,965,596 faces).
- **Likeness** (`likeness_rounds_r4.png`):
  - The deep wrinkles are gone, and the smile is wide with upper teeth showing, like the customer's.
  - The face has the customer's wide lower cheeks.
  - The sculpted lids are still narrower than the art (smiling squint).
  - The retry's eyes are slightly more open; round 4 has the better smile.
  - No owner pick yet.

### Round 4 coloured (2026-11-19)
- Owner picked round 4. Coloured in Codex-figurine `claude works/man-with-drink-r4/` (branch claude/man-with-drink-r2).
- **Files:**
  - print: `out_r4/Man-with-drink-U1-220mm.3mf`;
  - finish guide: `out_r4/Man-with-drink-220mm-finish-guide.3mf`;
  - photo comparison: `out_r4/photo_vs_model_front.png`.
- **Model:** 72.32 x 76.80 x 220 mm, 1,021,412 faces, watertight, 1 body. verify_3mf passed (both); render_3mf: `out_r4/Man-with-drink-finish_views.png`.
- **Palette and faces:** Apricot #E6BAA8 20.39%, Black #0E0E10 34.52%, Simply Silver #8C979D 43.60%, Orange #F9A800 1.31%, Pure White #F1ECE1 0.19%.
- **Swap:** T4 Orange → Pure White at a 120 mm pause (orange ends at 109.0 mm, white starts at 155.0 mm).
- **Deviations from the art:**
  - Apricot skin, silver hair (not streaked), thick silver frames;
  - black brows and irises;
  - silver tumbler with orange whisky to the bottom;
  - a black gap line under the upper teeth (customer request).
- **Not sliced, not printed.**
- **2026-11-20:** the pink mouth gap is now physically cut 1 mm deep (boolean). The section is at `out_r4/cut-section.png`. Same pauses as before. verify_3mf passed. Not sliced.
- **2026-11-20:** the mouth is an empty 4 mm-deep slot with no pink; jaw tapered to the customer's face shape. Only the 120 mm T4 pause remains. verify_3mf passed. Not sliced.
- **2026-11-20:** head shape matched to the customer image 1:1 (silhouette warp + 2.2 mm ear lift); overlay out_r4/match-overlay.png. 73.7 x 78.5 x 220 mm, one pause at 120 mm. verify_3mf passed. Not sliced.
- **2026-11-20:** pink inside the mouth slot again; smile-corner creases added as in the photo. Pauses: 120 T4 orange→white, 152.5 T2 black→pink, 168.9 T2 pink→black. verify_3mf passed. Not sliced.
- **2026-11-20:** smile creases reverted; mouth opened fully (pink inside) + pink lower-lip band as in the art. Pauses 120 / 151.4 / 168.9 mm. verify_3mf passed. Not sliced.
- **2026-11-20:** whisky reduced to about half (liquid line 106.0 mm); eyebrows thinned 0.6 mm all round. verify_3mf passed. Not sliced.
- **2026-11-20:** pink lip band removed; pink only inside the mouth opening (floor visible). verify_3mf passed. Not sliced.
- **2026-11-20:** pink removed (mouth interior skin). One pause at 120 mm. verify_3mf passed. Not sliced.
- **2026-11-20:** mouth gap opened fully under the teeth (~3 mm tall, 6 mm deep, no paint); current mesh cs_match8. One pause at 120 mm. verify_3mf passed. Not sliced.
- **2026-11-20:** brows painted over the whole sculpted brow again (trimming left raised skin edges); current mesh cs_match10. verify_3mf passed. Not sliced.
- **2026-11-20:** inside of the mouth opening black (reads open in the normal render); current mesh cs_match11. One pause. verify_3mf passed. Not sliced.
- **2026-11-20:** inside of the mouth opening is smooth skin (back wall no longer copies the teeth); current mesh cs_match13. One pause. verify_3mf passed. Not sliced.

## 2026-11-20: Codex's mouth (owner: "GPT did mouth better, take its mouth from GitHub")
- Source: Codex `portrait-smile` on branch codex/figurine-evidence-sprint. Their formulas were re-applied to our uncut r4 chain; their own 3MF is crinkly and self-intersecting, so it was not shipped.
- Mesh: `cs_match17.npz` (Codex-figurine claude works/man-with-drink-r4). The chain and all checks are in that README.
- Delivered: `out_r4/Man-with-drink-U1-220mm.3mf`.
  - 73.68 × 78.47 × 220.00 mm; watertight, 1 body.
  - 4 tools: #E6BAA8 #0E0E10 #8C979D #F9A800, with T4 swapped to #F1ECE1 at 120 mm.
  - No black and no pink in the mouth.
- Renders: `Man-with-drink-front.png` (hero), `Man-with-drink-front-face.png`, `out_r4/mouth-codex-compare.png`, `out_r4/Man-with-drink-U1-220mm_views.png`.
- Checks run: verify_3mf passed; render_3mf; layer_colors max 4 colours per band. Not sliced or opened in Orca.
- **REVERTED the same day.** Owner: "No revert it not good". The Codex mouth (cs_match17) was dropped and the delivery is back to `cs_match13.npz` (cut opening, smooth skin inside, upper teeth white). verify_3mf passed; max 4 colours per band. Not sliced.
- **2026-11-20, "mouth don't look good":** the 2.5 mm drop left a flat skin box with sawtooth edges under the teeth. The delivery is now `cs_match18.npz`: the same deep cut with no drop (a thin slit, then the lower lip's own curve). Comparison: `out_r4/mouth-variants.png`. verify_3mf passed; max 4 colours per band. Not sliced.
- **2026-11-20, "just open hollow that part" (circled):** the band under the teeth is now a rounded hollow (`cs_match19.npz`, `hollow_mouth.py`): ~3.5 mm tall, ~5 mm deep, floor falling away at the back, skin inside. Close-up `out_r4/mouth-hollow-closeup.png`, section `out_r4/hollow-section.png`. verify_3mf passed; max 4 colours per band. Not sliced. Check the ~5 mm ceiling under the teeth for bridging/support.
- **2026-11-20, "mouth/lips not matching photo":** the mouth was fitted to lines traced on the approved art (`art_mouth.py` + `weld_micro.py`, mesh `cs_match21.npz`):
  - teeth on the art's arc, full width;
  - the right corner rising like the art;
  - the art's thin crescent cut hollow (skin inside).
  - Comparisons: `out_r4/mouth-art-model.png`, `out_r4/face-art-compare.png`.
  - verify_3mf passed (watertight, 1 body); max 4 colours per band. Not sliced.
