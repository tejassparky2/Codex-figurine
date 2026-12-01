# Colouring playbook: the current best method

**One page, kept current.** For every step of colouring a figurine, this says the best method we know
**today**, where it came from, and what to try next. The evidence lives elsewhere:
- **`docs/auto_coloring.md`:** our experiments, EXP-001 onwards.
- **Codex repo:** `C:\Users\tejas\Documents\Codex-figurine` (github tejassparky2/Codex-figurine); its
  A–Z method is `wedding-u1-skill/NEW-MODEL-PROMPT.md`.
- **Agent memories:** findings saved by the coding agent between sessions.

**Rule (owner, 2026-11-18): every model makes the next one easier.**
1. Before a job, read this page.
2. After a job, run the retrospective at the bottom.
3. Promote any winner into the table, and record the loser with its reason.
4. Never keep a better method only inside a project folder.

Source codes: **C** = Codex repo · **EXP-n** = our experiment log · **M** = agent memory ·
**R** = research report.

## The pipeline, step by step: current best

| # | Step | Current best | Source | Don't |
|---|---|---|---|---|
| 1 | **Likeness at the art step** | Pixar/chibi art with plain clothes and borders only. Customer likeness is decided HERE (EXP-087). For realistic family busts, edit the *approved* image minimally (one change per edit, "keep everything else exactly"). **Remove bindis, moles and any dots from the art before Tripo** (it sculpts them as bumps); paint them flat on the model afterwards (EXP-092). **Hair and beards: solid masses with one clean edge.** No wisps, flyaways, baby hairs or salt-and-pepper speckle (Tripo makes unprintable clay strands and ragged colour edges); clean them in the art and verify at full resolution before any Tripo spend (owner, 2026-11-18). | EXP-087, M | Re-generate an approved face. |
| 2 | **Choose the 3D generation** | Render textured Tripo vs Meshy from front, side **and back**; pick per job. **Then compare the model's faces to the approved art before any colouring.** Faces drift here (family job, 2026-11). | EXP-079, family job | Colour a model whose face already drifted. |
| 3 | **Geometry prep** | Weld by position first (round 5 dp in mm). Count open edges before paying for convert_model. Keep TWO meshes: the original (texture, UVs) for colour and a working copy for edits. | EXP-070/077, C | Load raw GLB index arrays into Blender. |
| 4 | **Texture quality** | Tripo Texture tool, **Remove Lighting**, 4K (20 cr) when baked shadows make patches. Re-texture from the colour-corrected views (e.g. maroon groom). | M (retexture-delight) | Fight baked shadows with thresholds. |
| 5 | **Broad regions** | Graph cut (PyMaxflow): **cheap to change colour at sculpted creases, expensive on smooth surfaces** (C). Lab rules with a **separate head tone list at full lightness weight** (EXP-080). Lightness, not area, protects lashes (EXP-071). | C step 2, EXP-080/071 | One tone list for body and head. |
| 6 | **Material rules** | Decide MATERIAL first, then colour: jewellery centres solid gold, hair black, skin between hands and sleeves, flowers ivory, mouths never black. Use 3D distance and adjacency, not texture alone. | C (matfix), M | Let a shadow become paint. |
| 7 | **Contact boundaries** (hand/garland, sleeve/flowers). Small solid parts (beads, buttons) | Random forest trained on *confident interiors* + vote propagation on the surface graph + **GrabCut** per contact. All masks **depth-buffered**, so nothing paints through to hidden surfaces. **Crease snap** (`scripts/crease_snap.py`) cleans finger and frame bases. **Patch majority** (fold faces as a dilated barrier, patches < 80 mm² take one colour) makes beads solid; contact caps between touching beads still mix (EXP-092). | C (reviewed/paint.py, manual.py), EXP-092 | Project a 2D mask without a depth test. |
| 8 | **Faces** | **Trace from the approved art**, never infer from the texture: Bézier eye/lip/teeth curves from a recorded front camera, each pupil at its measured fraction in ITS eye opening. Printed eyes: socket-shaped white, big round iris, catchlight dot, lash outline. Closed eyes: lid line. Customer option: blank white eyes, painted in the slicer. | C (clean-detail, wgaze), EXP-090/073, M | Ellipse-fit irises (goggle eyes); black in mouths. |
| 9 | **Clean edges** | **Mode filter** (`scripts/mode_filter.py`, 0.5 mm / 60 % / 3 passes) then **contour split** (Codex `coloring/contour_split.py`; see `docs/COLOUR_CHAIN.md`). Formerly `maroon_refine.py`: cut triangles along the smoothed boundary; geometry unchanged, still watertight. Alternative: C's tangential relaxation (move boundary vertices ≤0.28 mm). A/B not yet run (see backlog). | M (clean-edges), C (smoothu) | Smooth labels with ITER≥2 (eats thin crescents). |
| 10 | **Final cleanup** | Merge islands under 0.75 mm²; smooth only a narrow boundary band; protect the face. Directional speckle rules on faces. | C (flatjob), EXP-081 | Global smoothing over faces. |
| 11 | **Encode** | Orca/U1: `paint_color` codes via `mesh3mf.write_bambu_project`. Orca ignores colorgroup. Never `--encoding basematerials`. Read user-saved projects with **`scripts/orca_paint_decode.py`** (brush trees). | M, EXP-074, this playbook | Trust verify_3mf on a project Orca re-saved. |
| 12 | **Two outputs** | A **finish guide** (all intended colours) + a **printer file** (physical heads + swap plan). Render "as printed" vs "after hand-paint" with the same cameras. | C step 9–11 | One file trying to be both. |
| 13 | **Layer and swap plan** | **`scripts/pause_plan.py`** at the print tilt (default −34.5°): colour Z ranges per triangle, specks that stretch a range, gaps where a head can swap, >4 colours at one height refused with the owner's three options, heads assigned with as few pauses as possible (EXP-094). Move a swap so the cheap paint job wins (black over red is easy; red over black needs primer). | EXP-094, C, M (tilt) | Reuse 36/76 mm on another model or tilt; plan upright and print tilted. |
| 14 | **Slicer settings** | U1: any head can be swapped at a pause (screen), and auto-purges on its turn. Supports, raft and wipe tower on white (silk gold sticks badly). Walls and solid infill = default (paint decides). | M | Set walls/solid infill to one filament. |
| 15 | **Verify** | **`scripts/print_gate.py --slice`** on every deliverable: encoding, welded non-manifold/micro edges, smooth-border leaks, specks, thin colour lines, soles (`--base`), pause feasibility, then a real command-line slice (`slice_cli.py`, OrcaSlicer 2.4.2) checked by `verify_gcode.py` (per-tool Z vs mesh, pauses, outer-wall paint on the right tool). Plus `verify_3mf.py`, `render_3mf.py`, and the 10-view close-up audit. Owner G-code: `verify_gcode.py --detect` finds his tilt and scale. | EXP-094, CLAUDE.md, C | Sign off from a slicer screenshot; ship a file the gate failed. |

## Backlog: experiments that would move a row

Run one per job when there is time. Record the result as a new EXP and update the row.

1. **A/B edge cleanup (row 9):** contour split vs tangential relaxation on the same model. Score jagged-edge
   length in close-ups and check the mesh stays watertight.
2. **Generic contact solver (row 7):** turn Codex's random-forest + GrabCut stage into a reusable script.
   Today its masks and thresholds are wedding-specific.
3. **Automatic face placement (row 8):** MediaPipe face landmarks (`tools/models/face_landmarker.task`)
   on the approved art, to place eye and mouth curves without hand tracing.
4. **Likeness gate (row 2):** (art_transfer.py's registration, EXP-095, is the first half of this) compare landmark distances between a neutral render of the model's face and
   the approved art. Refuse to colour above a threshold. It would have caught the family job.
5. **DONE 2026-11-30 (EXP-094): `verify_gcode.py`.** G-code verifier script (row 15): promote today's ad-hoc checks into `scripts/gcode_colour_check.py`:
   build-transform mapping, head mounted at each pause layer, first and last layer per colour.
6. **Leak audit on our pipeline (row 15):** run Codex `leak_audit.py` on one of OUR outputs. A tool
   built for one pipeline may not fit the other.

## Retrospective: after every delivered model (5 minutes)

Append to `projects/<slug>/README.md` and, if anything is new, to `docs/auto_coloring.md` as an EXP:

- What did the customer or owner reject, and at which row did it originate?
- Which row's method worked better or worse than this page claims? **Update the row.**
- Any new tool, script or setting worth keeping? Move it into `scripts/` or a skill.
- What would have made this job one step shorter? Add it to the backlog.
- Which checks actually ran (render, verify, slicer, G-code, physical print)? Report the gaps honestly.

## Change log

- 2026-11-21 (family #00025, owner review "hair and bracelet not coloured properly"):
  - **Hairlines (row 7/10):** sculpted strands at the hairline carry skin texture. Fix them from the SHAPE: per-face roughness (normal vs 0.6 mm neighbourhood mean, then 0.8 mm average) in a band at the hairline above the brows. Rough → black, smooth → skin, low-weight length smoothing. Smooth sculpted curls need a protrusion test (> 0.35 mm proud of a fitted forehead plane). Beard combs: a shortest-boundary cut in a 10-ring band with a slight lean to black. A crease-weighted cut keeps the comb.
  - **Beads (row 7):** a concave-crease split did not separate beads joined by smooth necks. Split by angle around the ring (necks = area minima). Tripo's bead colours are unreliable, so take the art's pattern (alternate) and put any repeated pair at the back.
  - Tool: Codex-figurine `claude works/family-00025/tools/hairedge.py`.
  - **Brows follow the CLAY, not the texture** (owner: "baby have different eyebrows clay and you painted other"). When the texture brow is faint, find the sculpted brow by surface high-pass (face minus its 1.6 mm neighbourhood mean along the normal, > 0.09 mm). The largest raised island above each eye is the brow. Never draw arcs from the texture band.
  - **Edge smoothing (shortest boundary) eats thin shapes:** it destroyed eyebrows, thinned glasses frames and shrank lips. Keep brows, frames and lips OUT of any boundary-smoothing band (owner: "why you destroyed eyebrows").

- 2026-11-18 (later): EXP-092. Crease snap and patch majority tested on the family remake. Bumps rule added to row 1. The Codex session's thickness locks (`thin_network_lock`, `part_lock`) are next in the A/B.

- 2026-11-18: page created. Merged our EXP-001…090 and memories with the Codex wedding workflow.
  Added the Orca brush-paint decoder (`scripts/orca_paint_decode.py`), the tilt/swap lesson and the
  U1 pause behaviour.

### 2026-11-21 — barista round 3 (Snapmaker Orca)
- **colorgroup 3MFs import uncoloured in Snapmaker Orca.** Every delivery is `paint_color`, placed at the U1 plate
  centre (135.5, 136; printable 0.5..270.5 x 1..271).
- **Smooth edges = exact level-set cuts, not face labels.** Hair / brows / moustache: per-vertex texture field
  (grey chroma vs skin chroma), 0.45 mm gaussian on the vertices, cut at 0.5 through the triangles. Contour-split of
  face labels still left wavy edges on sliver triangles; the field cut did not.
- Brows are lighter grey-brown than the hair (chroma 18-35): a global hair threshold either drops them or their
  tails; give brows their own threshold inside brow boxes.
- Moustache must reach the teeth (owner: a skin strip there reads as a leak).
- Eyes: never paint from the texture's dark pixels (catchlights and lid shadow make blotches). Draw them: white
  opening with skin holes closed, iris circle r = 0.62 x opening height, centred +0.22 mm above the middle so the lid
  clips it, 0.22 mm lash line, old lash faces folded into the eye.
- Drink / latte art: a clean shape by exact SDF (crema circle + Quilez heart), not the texture's rosetta.
- REVERTED 2026-11-22: owner rejected the enlarged eyes ("same as customer approved"). Eye size follows the approved render / sculpt, not a recipe. Old note kept for history -- Barista eyes round 2 (owner: "not big as our realistic rule"): a smiling sculpt gives slit openings (4.8 x 1.2 mm);
  fitting the iris to the slit reads small. Scale the man-with-drink recipe instead: almond opening 0.33 x eye width
  tall (sculpted upper lid, extended down onto the lower lid), iris r = 0.25 x width clipped by the lids, lash line
  0.25 mm overlapping the lid edge by 0.15 mm.
- **Bug to avoid with chained exact cuts:** a field for a second cut must be computed from POSITION after the first
  cut. Padding the new vertices with +1 left a white strip along the lid edge between lash line and iris.

### 2026-11-25: army/doctor couple round 2 and the cap bust (customer approved)
- **Faces at design resolution (row 8):**
  - Render the printable mesh's face IDs on a front ortho camera at 80 px/mm and draw a 2-D class map:
    - one-hot Gaussian boundary smoothing, sigma 0.2 mm;
    - brows refit as smooth shapes (cubic centre line, quadratic thickness) from the texture or label brow;
    - eyes from traced corners and lid points (quadratic Beziers): white opening, round iris clipped by the lids, 0.22 mm lash line tapering to the inner corner;
    - teeth as one corner-pinned crescent.
  - Paint it with `decal_refine.py`, two passes: the head window, then the feature windows.
  - Tools: Codex-figurine `claude works/cap-bust/tools/design.py`, `couple-army-doctor/tools/design_r2.py`.
  - Removed the jagged blob eyes, spiky brows and sawtooth hairlines in one round.
- **Generation (row 2):**
  - Tripo H3.5 Preview: sharper sculpt (eyes, teeth, logos); about 4.8 M faces and about 140 MB GLB; 20-75 min; can fail silently and refund.
  - On a couple it improved his likeness but added fabric noise. Compare against H3.1 per job.
- **Slicing (row 15):** the Snapmaker Orca CLI crashes (segfault) on our 3MFs even with flattened U1 presets. Pause times still have to come from the GUI slider or exported G-code.

- 2026-11-27: **Tilt rule for all agents** (owner: "I want it tilted so supports won't grow on the face"). Plan every pause at the tilted Z; >4 colours at one height means no plan. The rule is in CLAUDE.md here, and in Codex-figurine AGENTS.md, CLAUDE.md, FIGURINE-AGENT-PROMPT.md and wedding-u1-skill/PLAYBOOK.md. Hiker at −53°: 5 colours between 52 and 66 mm, so it was fixed by merging one colour (one pause).

### 2026-11-27: army doctor couple v6 (Gemini's colouring + our leak fixes, `projects/couple_army_doctor/fix_neon/`)
- **Start from the best finished labels**, Gemini's here, and fix only the leaks. Don't recolour from scratch.
- **Sculpted emblems (stars, badges, buttons) by RELIEF:** local high-pass of the surface (150 Laplacian passes) > 0.13 mm, compact components (elongation < 3.5) inside the board, cut exactly along the hp level set. Gemini's texture-based yellow missed one star and smeared the rest.
- **Redraw printed plates** (name tags) as exact rectangles on a fitted plane, with an even border.
- **Hairlines and garment edges:** smoothed indicator (sigma 0.3–0.4 mm) + exact cut, with brows, lashes and eyes protected by a 6-ring guard.
- **Don't smooth bead bracelets.** It turns the gaps between beads into wrist. Keep the original beads and only remove drips.
- **Pause plan:** put each pause in the middle of its gap, and keep the before colour <= pause − 0.5 mm. Above that it prints on the never-swapped white head and gets painted.
- Audit sheet: 12 fixed close-ups (faces, hairlines, collar, name tag, shoulders, neckline, hands, hems), before and after.
- **Speck clean-up must protect EVERY face, each at its own height.** On the couple, the face guard was 'z > 130' (his), so her eye whites (z ~125) were merged into her irises. Owner: "why eyes are destroyed". Build the protect mask per person from face boxes, and audit both faces after every clean-up pass.

### Lessons from the army doctor couple v7 (2026-11-28)
- **Chained exact cuts leave micro edges.** Five smoothing/cut passes in a row left about 400k edges shorter than 5 microns. The 3MF writer rounds to 6 decimals, the slicer welds those vertices, and verify_3mf then reported 48k non-manifold edges. Fix: do the experiments on a scratch mesh, then rebuild ONCE on the clean base mesh. Sample the final label field at its vertices and make a single cut that snaps cut points lying within 8 % of a corner onto that corner. Split each crossed triangle into polygons and fan them from a new cut point so neighbouring triangles always agree (no T-junctions). Script: projects/couple_army_doctor/fix_neon/final_cut.py.
- **Weight Gaussian label smoothing by vertex area.** Dense cut points along old edges otherwise outvote the rest, and the brows came out lumpy.
- **Crease snap after smoothing** (graph cut: unary = (distance to colour / 0.6 mm)², pairwise = 0.5 × edge length × crease weight) moves edges onto the sculpt. It put the stethoscope black back onto the tube, the collar white onto the collar edge, and the cuff skin at the sleeve edge. Re-check pause heights afterwards: it can drag a colour down (here trouser green to 8.06 mm). Restore the hem with a straight cut.
- **Find leaks by island listing** (label on neighbour, area, location). Render each suspect from its own normal, using only the surface within 6 mm of it (chk_moves.py), so nothing in front hides it.
- **Check the owner's reference colouring first** (couple: neon works/g_couples/owner_reference_colouring.jpg). Compare every hero render with it side by side before sending.
- **Skin-fade haircuts:** the texture fades from dark to skin. The hair label must follow the texture's darkness (0.5 at mid-fade, about luminance 110 against skin 145), smoothed on the surface. A forehead line painted from the front leaves bald temples and no sideburns. Merge dark ear canals afterwards.
- **Lips:** soft coral (#D9807C), lower lip no fuller than the sculpt shows. A dark rose read as heavy lipstick. Lips print as skin and are hand-painted when all 4 heads are busy at mouth height.
- **Renders:** always anti-alias (render at 3x, LANCZOS down). Aliased stair-steps made the owner think the edges were jagged.

### 2026-11-30: family #00025 v10 (Tripo H3.5, owner: "fix colour leaks, smooth edges")
- **Majority (mode) filter before contour_split** (`claude works/family-00025-r5/tools/modefilter.py`):
  - each face takes the label holding more than 60 % of the area within 0.5 mm, on the same side (normals within 70°), for 3 passes;
  - dots, brows and the eye windows are protected;
  - it removes triangle sawtooth and specks without moving straight edges.
- **Glasses by thickness, with limits** (`frames.py`): an inward ray shorter than 4 mm means a thin part, which is frame.
  - Only take thin faces within 0.8 mm of the existing black frame: ears are thin too, and they got black specks.
  - Only clear thick black below the lens line. Tripo fuses the frame top and bridge into the face, so they test thick.
- **Jagged edges that are really the sculpt:** the moustache, hair and lip edges can't be smoothed by labels, because the sculpted strand tips are pointed. Check the clay render before chasing them.
- **Hairline under sculpted curls** (`hairline.py`): take the lower envelope of rough faces (normal deviation over 0.5 mm), smooth it along x, and paint black above it.
- **Designed eyes** (`eye_maps.py` + decal_refine, levels 3):
  - the eye opening comes from low-chroma texture;
  - iris radius = 0.56 × opening height, clipped by the lids;
  - a 0.2 mm lash line on the upper rim;
  - round dots are drawn on the same decal map.
- **Hero render = straight front.** The family `render_outputs.py` had a 24° turn, and the owner asked for the earlier view.

### 2026-11-30: research report applied (owner: "apply all, keep improving")
- **Row 15 is now a tool chain:** `print_gate.py --slice` → `slice_cli.py` (OrcaSlicer 2.4.2 CLI) → `verify_gcode.py`. Every deliverable gets a real slice before it goes out (EXP-094).
- **Row 13:** `pause_plan.py` plans heads and pauses at the tilt; it reproduced the family hand plan exactly.
- **Rows 9–11:** the generic tail (`mode_filter.py`, Codex `contour_split.py`, `decal_refine.py`, `export_paint.py`) is shared and proven identical to v10 (`docs/COLOUR_CHAIN.md`).
- **Row 5, next A/B:** `art_transfer.py` labels front-visible faces from the approved art via optical flow: 92.1 % agreement with the hand-tuned v10 after two cluster confirmations (EXP-095). Try it as a unary prior in the graph cut on the next job.
- **Before Tripo:** `docs/ART_CHECKLIST.md`. **Before colouring:** a signed `SPEC.md` (`docs/JOB_SPEC_TEMPLATE.md`).
- **Fixed:** `mesh3mf` wrote `%.6g` (0.001 mm above 100 mm), which made micro edges degenerate. It now writes `%.6f`.

### 2026-12-01: family 70th (6 people, Pixar). Owner: "so many color leaks, zoom into every corner"; "use 2d art for front colour"
- **Audit what prints, zoomed.** Use the assembled model in flat filament colours, front, back and both sides, each
  cut into tiles (`zoom_audit.py`). Per-person sheets show the insides at the glue cuts, and the owner reads those
  as leaks.
- **Art transfer works for groups only after a fix.** `art_mask` kept the largest blob only, so grandpa (not
  touching the others) was dropped and the fit slid the art by one person (24 % agreement).
  - Fixed: keep every blob ≥ 2 % of the largest (IoU 0.945, plus DIS flow).
  - `art_transfer.py` now also writes `art_face_lab.npy`.
- **Calibrate art → spool per person** (`art_front.py`). Generic nearest-spool sent art skin to gold or tan.
  - Learn each person's prototypes from interior, camera-facing faces.
  - Change a face only when the art is clearly nearer (ratio 0.75).
  - The art may only choose among colours within about 2.5 mm, otherwise highlights read white and hair shadow black.
- **Filters on a group must stay inside each person.** Mode filter and contour split vote across contacts (red in the
  girl's hair from grandma's kurta). Reset any face to its own person's colours after each step.
- **Protect brows**, as dark faces in a box above each eye. Border smoothing and crease snap erased the girl's and
  mom's thin brows.
- **Straight things get exact plane cuts** (`planecut.py`): stripes and hems.
  - It cuts conforming triangles at z = const and snaps vertices within 0.012 mm onto the plane; 0 non-manifold.
  - Mom's stripes were measured from her FRONT (all-round averaging merged them) and applied all round.
- **Hem rims:** gold faces pointing down are the hem's underside and stay gold. Sideways gold below the rim is
  trouser bleed. A ray-up test wrongly took the whole rim.
- **Crease snap** (Codex `crease_snap.py`) after smoothing pulls sleeve and cuff edges onto the sculpt. Revert
  protected faces and other people's colours afterwards.
- **Customer renders:** filament colours plus the designed Pixar eyes, never the Tripo texture (owner rule).
- **Faces drawn as a 2-D design, not texture labels** (`face_design.py`; owner: "teeth, hair, specs, eyebrows, eyes
  jagged"). One front map per head at 40 px/mm, cut in with decal_refine level 2:
  - base labels one-hot Gaussian 0.2 mm inside the person;
  - specs = frame-colour components containing pixels > 0.8 mm proud of the local skin, kept only where
    > 0.3 mm proud;
  - brows = dark islands apart from the hair mass, smoothed 0.3 mm;
  - teeth from the ORIGINAL labels (the speck clean-up had eaten mom's), holes filled;
  - eyes = convex-hull almond + iris + dot + solid upper lash.
  - Then every front-facing face in an eye window takes the design colour, including sub-faces under the lid
    overhang that the camera does not see. Eyeball sides at the corners print skin.
- **Thickness frame lock failed here.** Lower eyelids are thin flaps over the eyeball, so the ray test painted them
  frame black inside the lenses. Use depth-proud design frames instead, or exclude eye windows from the thin test.
- Renders: 64 Cycles samples + OptiX denoise is plenty for flat PLA colours. The 11 M-face turnaround took about
  6 min at 160 samples on the RTX 3050 laptop. Leave RAM free: a 2.3 GB numpy allocation failed while Blender was
  open (16 GB box).

### 2026-12-01 night: family 70th, faces LOCKED TO THE SCULPT (owner: "lock colors to its object")
- **A 2-D design traced from texture labels inherits the texture's raggedness.** It also loses parts the texture
  coloured wrong: the boy's top spec rim was texture skin, so the design dropped it.
- **The Tripo sculpt is the clean source.** Use a front embree depth map at 40 px/mm (`geom_view.py`). A round
  top-hat (the height above what a 2.5 mm brush reaches from behind) shows complete frame rings, brows, moustache,
  lash spikes and lid ridges. Hairlines are depth steps.
  - Compute the top-hat at 10 px/mm on block minima, then resample. A square window leaves seams that cut rims.
  - Avoid `binary_*` with big disks (MemoryError at 200 px); use distance transforms.
- **`face_geo.py` recipe:**
  - **Frame:**
    - Hysteresis 0.45 / 0.8 mm, growing only along the drawn frame.
    - Keep the pieces that enclose a lens opening (hole ≥ 8 mm²). "Largest piece" dropped a lens.
    - Trim above and below each lens. Between the lenses, below the bridge, trim anything more than 1.8 mm from an
      opening: that is the nose. Trimming the whole gap took the inner rims.
  - **Brows:**
    - The relief next to the drawn brow, more than 0.6 mm from the frame.
    - If the relief brow is under half the drawn one, keep the drawn brow, smoothed.
    - Release the texture brow to SKIN, never to unknown: unknown strips between two black features flood black.
  - **Moustache:** the drawn moustache united with the sculpt (the sculpt only adds), with a column-wise top limit
    to stay off the nose.
  - **Lashes:** sculpted spikes plus the upper-lid ridge, closed into one solid lash; loose spikes become skin.
  - **Snapping:** a watershed into sculpted CREASES (Laplacian valleys) within 1 mm.
    - It falls back to a smoothed prior boundary, so texture jaggies never return.
    - The band shrinks to 0.25 mm next to sculpt features.
- **Faces the camera cannot see keep texture.** Fix them after the cut:
  - `project_design.py`: the design colour where the design is uniform for 0.2 mm;
  - `thin_lock` extras: chunky frame parts inside the drawn frame (cone < 3 mm) become frame; frame colour on thick
    faces behind the frame becomes skin;
  - `islands.py`: islands under 1.5 mm² merge into their surroundings.
- **Colour checks don't need Cycles.** `quick_view.py` (moderngl; per-face label texture read with
  `gl_PrimitiveID`, flat normals from `dFdx`/`dFdy`, 2x2 supersampling) renders 6 views of a 6 M-face model in
  about 7 s. Keep Blender for the customer images only.

### 2026-12-01 late: family 70th round 7. The method change (report "Leak free figurine colouring methods")
- **Measure before sending.** `leak_score.py` (islands < 1.5 mm², disallowed colours, raggedness) plus renders of the
  owner's circled spots (`spots.sh`, 5 s). A round is not sent until the circled spots are visibly fixed.
- **One 3D regulariser instead of more patch passes:** `crease_cut.py` (alpha-expansion on PyMaxflow; Potts weight =
  edge length x exp(-dihedral/12 deg) on concave edges, /30 deg on convex). Run it after `thin_lock`, with eyes, frames,
  teeth and smile lines locked. It removes specks and pulls edges onto creases, but cannot fix a whole object that has
  the wrong colour.
- **Whole-object errors** (a skin curl-lock tip, the boy's fringe tips): raised ribbons attached to the hair, above
  the brows, are hair (face_geo, front-view top-hat > 0.3 mm). Neither 3D relief height nor dihedral patches separate
  objects on a smooth AI sculpt.
- **Owner circles map to `corrections.json`:** `pick.py` turns the pixel into a face; then a bucket fill / brush /
  art-mode line is replayed every rebuild. Faster and safer than a new heuristic.
- **Check the art before "fixing" a hem:** mom's top ends in a RED stripe; the earlier white-band rule was half wrong.
