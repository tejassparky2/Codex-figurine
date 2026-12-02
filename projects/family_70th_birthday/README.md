# Family group, 70th birthday (6 figures) — job notes

- **Input:** `input/render_with_base.png`, the owner's Pixar render of six figures on a black base with a
  "HAPPY 70TH BIRTHDAY MAA!" plate (from a group photo with one man removed, earlier ChatGPT work).
- **2026-12-01, base removed** (owner: "Remove base and make 3d model, will print base separately"):
  ChatGPT edit in Chrome → `art/family70_nobase_v1.png` (1433 x 1098). Faces, glasses, clothes, pose unchanged
  by eye (`art/compare_v1.jpg`). Copied to `approved/` (owner asked for the 3D model = approval).
- **Decisions:** one Tripo run for all six (not separate per person: overlapping arms/hands, EXP-078/084);
  front view only (no ChatGPT side/back views as Tripo input: they re-pose groups); a ChatGPT back view may
  be made later as a COLOUR reference only.
- **Tripo:** H3.5 Preview task `b81115a5-2d98-4544-accd-39a1d97ae53f`, 60 credits (1110 → 1050). See `tasks.json`.
- **Height: 150 mm** (owner, 2026-12-01; heads ~20-25 mm, faces will be suggestion-level).
- **Open:** ~10 colours on 4 heads → plan to split into figures/groups after
  generation (`figurine-split`) and glue on the separate base; flat soles on every part.

## 2026-12-01: H3.5 model checked (task b81115a5)
- GLB `models/h35_b81115a5.glb` (144 MB, 4,719,628 faces, 4K texture). `python scripts/glb_check.py ... --height 150`
  → `models/check/` (mesh.npz, preview-4-sides.png, clay-front/faces/hands.png, tex-faces.png).
- At 150 mm: 175.3 x 55.6 x 150 mm. Welded: **0 open edges, 0 non-manifold, watertight** → no convert_model.
- **3 separate bodies, zero overlap (manifold3d intersection 0.00 mm3 for every pair):**
  grandpa (x -87.7..-40, 1.16 M faces), middle group grandma+dad+girl+boy (2.17 M), mom (1.39 M).
  → print as 3 parts, glue on the separate base.
- Clay: faces clean (no crumpled bands, no bumps); glasses, moustache, dad's teeth sculpted; visible hands look
  5-fingered (dad's hand on grandma, mom's hand on the boy). Grandpa's hand in pocket.
- Texture faults to fix when colouring: **back of grandpa's head is brown** (Tripo back bleed; paint grey);
  a tan diagonal band across grandma's back (check: strap or bleed).
- Soles: 608 mm2 within 0.6 mm of the floor vs 2,271 mm2 within 1.5 mm (27 %) → plane-cut 1-1.5 mm flat before export.
- Colours per part (shelf spools): grandpa ~5 (Silver hair, Apricot skin, Light blue, Black, White eyes);
  mom ~5 (Dark brown, skin, White, Pink/Red stripes + shoes, Black lashes); middle group ~10
  (grey, black, dark brown hair, skin, Red/maroon?, gold, white, tan, pink, light blue glasses) → needs a further
  split or merges. Maroon is not on the shelf (Red or Purple, or buy).

## 2026-12-01: mom's right arm re-posed (owner: option 2 "relaxed at side"; "let men arm be as it is, just change women arm")
- Dad's arm: UNCHANGED (the dad_arm*.py experiments are not used).
- `edit/mom_arm.py build` -> `edit/mesh_mom.npz` (all three bodies; body ids in `edit/face_body_mom.npy`):
  1. her forearm + hand (skin below the elbow, z < 64.5; 19,234 faces) cut off; it was fused to the back of her
     trousers at z 48-56, so a 0.9 mm margin around the contact was removed too and the hole filled
     (pymeshlab close holes, faired, projected onto a local quadratic -> smooth trousers patch);
  2. the forearm closed into a solid, top trimmed flat at z 63.5, rotated 27.5 deg about the elbow so it hangs
     straight down (slightly back) at her side; the upper-arm stump trimmed flat at z 66 inside the arm's own
     outline; the two outlines joined by their convex hull (exact elbow, no balls/teeth);
  3. her own hand is kept; the palm side that touched her hip now faces her thigh.
- Checks: mom+boy body valid (manifold3d), volume 107,538 vs 107,532 mm3, 0 open edges overall,
  ZERO overlap with grandpa and with grandma+dad+girl (still 3 separate printable parts). Front view unchanged.
- Visible leftovers: two hairline seams at the elbow joint and a faint outline of the trousers patch (renders
  `edit/mom_before_after.png`, `edit/mom_after_close.png`, `edit/mom_after_4sides.png`). Not yet coloured.

## 2026-12-01: mom's arm v2 (owner: v1 "hand looks twisted"; "Gemini did better for the 3-family baby hand")
- Gemini's lesson (neon works/family-00025-v7/01_extract_h35_baby_hand.py): keep a genuine sculpted part and
  never show a joint (it hid the baby-arm join inside the T-shirt sleeve). Mom is sleeveless, so v2 has NO cut.
- `edit/mom_arm_v2.py` -> `edit/mesh_mom_v2.npz` (+ face_body_mom_v2.npy):
  1. hand freed from the trousers (0.8 mm contact strip both sides, 3,304 faces); trousers hole filled, fitted to
     the cloth, umbrella-smoothed, cloth colour only; palm closed with a membrane (faces her thigh);
     one 82-face loose fragment left at the old contact removed;
  2. smooth bend at the elbow, 35 deg (angle ramps over 5 mm, no seam);
  3. forearm pronated -65 deg, ramped elbow -> wrist, so the knuckles face outward and the palm faces her thigh.
- Checks: 3 bodies, 0 open edges, mom+boy valid (107,514 vs 107,532 mm3), ZERO overlap with the other two parts;
  front unchanged. Hand clears her body by >= 0.05 mm (118 verts closer than 0.3 mm, at the inner wrist).
- Leftovers: faint outline of the trousers patch; the palm membrane is flat (only seen through the hand-hip gap).
- Renders: edit/mom_v2_before_after.png, mom_v2_close.png, mom_v2_4sides.png. v1 (cut + hull) superseded.

## 2026-12-01: DECISION, keep Tripo's original arms (owner: "3")
- Mom's arm v2 still looked wrong to the owner ("still jagged, not right": bend bulge at the elbow, wavy outline).
- Owner chose to keep Tripo's ORIGINAL sculpt for both mom and dad (mom's hand rests on the back of her hip).
- MASTER mesh = `models/check/mesh.npz` (+ `face_body.npy`), unedited. All `edit/` meshes are superseded.
- Lesson: re-posing a finished stylised sculpt (cut+swing, or bend+twist) reads as broken at figurine scale;
  if a pose must change, use a genuinely sculpted donor part (another generation) and hide the join at a garment
  edge (Gemini's family baby-hand method), or regenerate.

## 2026-12-01: colouring (owner: "Color", zero hand-painting, print STRAIGHT for this job)
- Scripts in `color/`, in order:
  1. `prep.py` → `printable.npz`: 2.63 M faces, 176.5 x 56.0 x 150 mm, soles cut flat at 1 mm.
  2. `segment_people.py` → `person.npy`: a geometric graph cut; mom/boy anchors from a sphere fit to the boy's head.
     `fix_girl_hair.py` moved her hair strand off grandma.
  3. `label.py` → `labels.npy`: graph cut on the texture plus per-person colour rules.
  4. `eyes_pixar.py`: owner's Pixar printed eye (white socket, big black iris, white dot at the upper right,
     0.45-0.5 mm upper lash). Glasses locked for grandpa, grandma and the boy.
  5. `whole_model.py` + `touchup.py` → `whole/final.npz`, used for the renders. Grandparents' brows are black;
     mom's and the girl's brows are dark brown.
  6. `build_parts.py` → `parts/*.npz`: one closed part per person; the glue faces are shared membranes
     relaxed inside the body.
  7. `finish_parts.py <name>` → `models/parts/Family70-<Name>-U1.3mf`: mode filter, specks, contour split,
     eyes, touch-ups, head plan.
- Palette (shelf spools, preview hexes): Apricot skin #DEA485, Black, Pure White, Light blue, Simply Silver,
  Dark chocolate brown #3B2216, Red #C8202C (grandma's kurta prints red: no maroon on the shelf), Yellow/gold,
  Tan, Pink.
- Upright plans on 4 heads: grandpa 1 pause, dad 0, boy 1, mom 2, grandma 7.
  - The girl has NO plan as designed: skin, black, white, hair and the pink headband are all at eye height,
    in every orientation, even with her head printed alone.
  - Zero-paint options for the girl (owner to choose): headband white or brown (1 pause), or hair black (0 pauses).
    Dark brown irises were refused by the owner.
- Customer renders: `renders/family70_{front,right,back,left}.png` and `family70_4sides.png` (Blender, one locked lens).

## 2026-12-01 evening: leak fixes (owner: "so many color leaks... zoom into every corner... use 2d art")
- Chain, in order (all in `color/`):
  1. `label.py`
  2. `art_front.py`: front colours from the approved art, aligned and calibrated per person
  3. `cleanup.py`: own colours, border smoothing, rules, specks; brows, glasses, buttons and the placket protected
  4. Codex `crease_snap.py 6 0.35`
  5. `finalize_labels.py`: mom's stripes from her front, grandma's hem, kurta slivers in the girl's hair
  6. `whole_model.py`: mode filter, contour split and Pixar eyes, each followed by a reset to the person's own colours
  7. `touchup.py`: brows; white in the eye windows that is not the drawn eye
  8. `planecut.py`: exact straight stripes and hem
  9. `zoom_audit.py` (tiles), then the Blender `render_sheet.py` + `compose_sheet.py`
- Upright plans with these colours: grandpa 1 pause, dad 0, mom 1, boy 1.
  - Grandma: 5 pauses as one piece, or head + body split at the neck (head 0, body 2).
  - Girl: no plan as designed. Options: headband white (1 pause), headband brown (1 pause), hair black (0 pauses).
