# Family portrait — Meshy and Tripo

Both user-supplied GLBs were downloaded and copied unchanged into input/, alongside family_reference.png. Sources: https://drive.google.com/drive/folders/1e20Vnah9MetDjA9LfmTSBml_Ik9iyufI (actual subfolder 1_DQFYBToUR7ecAi08BD4x3WAxEZNyUkz). No generation or segmentation credits were used. This is a new family job, separate from the wedding couple; all eyes stay OPEN.

Prepared at provisional 150 mm height using the previously discussed size; the new family height/palette question has not been answered. Meshy is recommended for its closer faces/glasses and overall likeness. Both retain AI-generated facial geometry; exact photographic likeness is not claimed.

## Geometry

Meshy measures 181.627 × 139.271 × 150 mm. Welded UV seam duplicates; already closed and consistently oriented.
Tripo measures 172.196 × 116.347 × 150 mm. Welded seams and repaired boundary/nonmanifold topology and orientation. Maximum nearest-source-vertex displacement in this repair was below 0.000008 mm.
Both repaired geometries are watertight, consistently oriented, one connected body. Local conforming triangle refinement smooths the painted eye/forehead-mark boundaries without changing the shape. Final exports are independently reloaded and checked in output_verification.json.

## Colors and edits

Six-color appearance master: white #FFFFFF; navy #17254F; teal #7BB7B4; skin #DEA16D; dark hair/glasses/irises/overalls #202024; muted red lips/forehead marks #B74E4B. Tiny gold ring uses skin, with optional gold hand painting.

Four-color U1 slot order: WHITE / NAVY / SKIN / DARK. Teal becomes navy; muted red becomes skin. White eyes and dark irises are retained. These compromises are intentional.

Transferred source UV colors to repaired geometry and solved coherent filament regions, then restored open-eye whites/irises/upper eye lines, reduced skin gaps in the beard, aligned forehead marks and corrected generated navy contamination on the father's Tripo shirt/back. Glasses-covered meshes did not provide reliable separate spherical eyeballs, so measured front-projection eye boundaries were checked manually. Original facial geometry and glasses are retained.

More than four surface colors overlap at some heights in the six-color version (see the conservative 0.12 mm layer estimate in output_verification.json). Six-color files are editable appearance masters, not six U1 toolheads. No simple two-swap schedule or six-color U1 toolpath is claimed; repeated swaps, splitting, or hand painting would be needed.

## Outputs

For each of meshy and tripo, output/ contains:
- *_family_150mm_U1_4color.3mf: painted U1 four-color project; 0.4 mm nozzles, Generic PLA, 0.12 mm Standard, tree supports, three walls, 12% infill. Tune actual filament profiles to the spools.
- *_family_150mm_6color_painted.3mf: painted six-color appearance/editing master.
- *_family_150mm_6color.3mf: generic per-face six-color master.
- *_family_150mm_6color.blend and *_family_150mm_4color.blend: editable Blender files with filament materials/review camera.

renders/ contains source-texture comparisons and actual exported-file renders from five angles plus face closeups. The final Blender renders use independently parsed exported 3MF data, not the original UV texture.

## Reproduction

Working folder C:\Users\tejas\Documents\figurines. Commands used:

```powershell
.\.venv\Scripts\python.exe projects/family_portrait_compare/inspect_sources.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --python projects/family_portrait_compare/render_sources_blender.py
.\.venv\Scripts\python.exe projects/family_portrait_compare/prepare_geometry.py
.\.venv\Scripts\python.exe projects/family_portrait_compare/color_family.py meshy
.\.venv\Scripts\python.exe projects/family_portrait_compare/color_family.py tripo
.\.venv\Scripts\python.exe projects/family_portrait_compare/refine_family.py
.\.venv\Scripts\python.exe projects/family_portrait_compare/final_details.py
.\.venv\Scripts\python.exe projects/family_portrait_compare/finish_exports.py
```

Color solve: lambda 2.5, sigma 25°, luma weight 0.45, three iterations, minimum island 0.12 mm². Eye/forehead coordinates are stored in refine_family.py and final_details.py. The local painting helper in projects/meshy_body_join/paint_features_compat.py fixes variable shadowing in the installed helper. Native U1 profiles are recursively resolved from installed Snapmaker Orca profiles; sources recorded in U1_profile_sources.json.

## Slicer verification

Initial Meshy four-color project opened in Snapmaker Orca with U1, four PLA slots, correct visible assignments and 0.12 mm layers. Final file import/slicing and final visual results are pending the last exports. No print has been sent.

## Remake, 2026-11-18 (customer #00025: faces drifted in the printed model)

- **Approved render (owner approved 2026-11-18):** `approved/family_bracelet_v2.png`. It is the customer-approved preview `input/family_approved_preview_original.png`, edited minimally in ChatGPT (chat "Edit bracelet image"):
  - adds a red + royal blue bead bracelet on the baby's raised wrist (1–2 colours, as agreed with the customer);
  - chunkier beads;
  - no base. The base is printed separately and glued, so the model bottom must be cut flat.
- **Generation:** Tripo AND Meshy, compared. **Face-likeness check against the approved render BEFORE any colouring** (playbook row 2).
- **Colouring:** follows `docs/COLORING_PLAYBOOK.md`.

### Status, 2026-11-18 21:45
- **Tripo A** (`remake/tripoA_f6cc9170.glb`, task f6cc9170, 55 cr) was made from v2.
  - Watertight and one body; 173.7 × 123.2 × 150 mm.
  - **Likeness check passed**: `remake/likeness_check_tripoA.png`.
  - It has raised bindis and a raised mole, which the customer rejected ("paint it like kaala tika, keep surface smooth").
- The Tripo free retry ran from the same v2 image (1.85M faces); not exported.
- **v3 art** `input/family_smooth_v3.png`: bindis, mole and cheek bump removed in ChatGPT; checked at full resolution. **Owner said WAIT before generating from v3**: another person on the customer's side still has to see it.
- Meshy: not signed in in Chrome; owner to log in or generate it themselves.
- Colour-leak experiments on Tripo A: EXP-092 (`remake/AB_zoom.png`, `remake/expC_zoom.png`).
- **v4 art** `input/family_solidhair_v4.png`: ChatGPT edit of v3 with hairlines cleaned (no wisps, flyaways or baby hairs) and the beard made a solid mass with no stubble speckle (owner rule, 2026-11-18). No bindis or moles. Checked against v3 at full resolution: `remake/v3_vs_v4_hair.png`. **This is the candidate for the next Tripo run; still on WAIT for the customer's side.**
- **Tripo B** `remake/tripoB_d9715d4a.glb` (from v4, 55 cr) and **Tripo C** `remake/tripoC_retry.glb` (its free retry): no bumps, solid hair. Face comparison `remake/likeness_ABC.png`:
  - father: B ≈ C, good;
  - mother: A (from v2) is closest; B and C read rounder and older;
  - baby: A is closest; B and C are slightly wider.
  - **Decision pending with the owner.**
- **Tripo D** `remake/tripoD_b7eeada3.glb` (55 cr) and **E** `remake/tripoE_retry.glb` (its free retry), both from v4. Comparison `remake/likeness_ABCDE.png`.
  - Same pattern as B and C: father good, baby slightly wider, mother rounder and older than the art. **E is cleanest**: watertight, one body.
  - Owner to pick. Next: colour with the playbook (crease snap + patch majority), paint the bindis and kaala tika flat, run the full verify and render.

### 2026-11-19: customer chose Tripo A (v2), with the bumps removed
- `remake/remove_bumps.py` makes `remake/tripoA_nobumps.npz`, keeping the same faces in the same order. The face colours `rgb` still mark each dot, so it can be painted flat.
- Bumps removed: the mother's bindi, the baby's forehead dot, and the dots on both baby cheeks. Heights were 0.54, 0.70, 0.84 and 0.65 mm.
- **Method, per dot:**
  - fit a quadratic skin surface to a ring of skin around the dot (median residual 0.013–0.029 mm);
  - take every face within R of the dot's axis (a cylinder, so the dot's sides and undercut are included);
  - re-place the patch vertices with a fold-free Tutte embedding;
  - project them onto the fitted skin.
- **Tried first and rejected:**
  - plain Laplacian smoothing left dents on the convex cheeks;
  - bi-Laplacian fairing left pinch creases where the dots are fused blobs with undercuts.
- **Checks:**
  - watertight;
  - 0 folded faces in the patches;
  - self-intersections 4 before and 4 after (pre-existing, elsewhere);
  - `remake/bump_report.txt`, before/after picture `remake/tripoA_bumps_removed.png`.
- The father had no dot bumps. His beard and the hair keep Tripo A's strand texture, which is what the customer approved.
- **Next:** colour, with the bindi and kaala tika painted flat at the recorded positions.

### 2026-11-21: coloured (owner: "family of 3, A v2 with removed bumps")
- **Pipeline:** Codex-figurine `claude works/family-00025` (branch claude/family-00025; tools only).
- **Delivered in `output_r2/`:**
  - `Family-00025-U1-150mm.3mf`: print this.
  - `Family-00025-150mm-finish-guide.3mf`.
  - Renders: `Family-00025-front.png` (hero), `-front-face.png`, `Finish-all-sides.png`, `_views.png`.
  - `print-notes.txt`.
- **Model:** flat bottom (cut at 0.5 mm) for gluing onto the separately printed base; 174.24 × 123.59 × 150.00 mm.
- **Heads:** T1 Apricot, T2 Black, T3 Pure White, T4 Navy #17254F, no pauses.
- **Kaala tika:** the mother's bindi, the baby's forehead dot and the cheek dot on the art's side, all black and flat (customer: "paint it like kaala tika"). The second cheek bump Tripo made (not in the art) is not painted.
- **Baby bracelet:** red beads print white for painting; blue beads print navy.
- **Hand-paint:** the baby's light-blue sleeves.
- **Checks:** verify_3mf passed on both files; render_3mf done. Not sliced.
- **2026-11-21, owner review (hair, bracelet, curl, "pupil round and equal on both eyes"):**
  - **Hairlines:** the mother's and the dad's hairline strands are black now (from surface roughness).
  - **Dad's forehead curl:** ONE strand line, traced from the texture.
  - **Beard:** solid, the comb of skin strands filled in.
  - **Bracelet:** 7 solid beads alternating red/blue; the repeated pair sits at the back.
  - **Eyes:** white openings with exact round pupils, the same radius on both eyes (dad 0.67, mother 0.90, baby 0.70 mm).
  - **Dots:** exact circles: red bindi 0.55 mm, red forehead 0.45 mm, black cheek 0.38 mm.
  - **Mesh:** `cs_round.npz`.
  - **Checks:** verify_3mf passed on both files (watertight, 0 non-manifold). MeshLab flags coplanar split pieces as self-intersecting: false positives (area unchanged).

## Round 3 (2026-11-21): owner "turn red beads to white, turn light blue shirt to blue as mom's"
- Bracelet: red beads -> white, blue beads navy (white/navy alternating). Baby T-shirt -> navy #17254F (same as the mother's top).
- U1 file: T1 Apricot, T2 Black, T3 Pure White, T4 Navy; ONE pause at 100.0 mm: swap T4 Navy -> Red #BB1E10 (mother bindi prints red).
  Navy ends 91.34 mm, red starts 119.50 mm.
- Only paint left: baby forehead red dot (0.6 mm2, prints white; 5 colours meet at 80 mm). Optional gold ring.
- Commands (Codex-figurine/claude works/family-00025): python tools/recolor_r3.py; MESH=cs_r3.npz python tools/export_family.py; python tools/render_outputs.py
- Checked: export round-trip asserts, verify_3mf.py passed (watertight, 1 body, 4 codes: skin 33.17%, black 40.71%, white 11.52%, navy 14.60%), render_3mf.py views. Not yet opened in Snapmaker Orca.
- Previous files: output_r2/versions/r2-red-beads-lightblue/
- Then: owner 'turn just one bead to black' -> front-most white bead (60.5 mm2) black. Bracelet now black, navy, white.
- Then: baby T-shirt white instead of navy; bracelet front (viewer left->right) black, white, navy, black (owner, marked screenshot).
- Then: skin tongue under the baby's chin (upward-facing neck shelf, 48 mm2) -> white collar (owner circle).
- Then: black shelf on the baby's shoulder between collar and strap -> white (owner).
- Barista: colorgroup file imported uncoloured in Snapmaker Orca; re-saved as paint_color (projects/barista/Barista-U1-150mm-paint.3mf, tools/to_paintcolor.py).

## Base, 2026-11-26 (owner: "base for it with quote ONE YEAR OF US THREE"; the family is already printed)
- `base/out/Family-base-ONE-YEAR-U1.3mf` (copy in Downloads): two objects, print flat together.
  - Base 190 × 145.5 × 18 mm, black, rounded corners, front sloped 56°. Same design as the Pretty Little Forever base.
  - Plaque 165.7 × 17.5 × 1.5 mm: black, Poppins SemiBold "ONE YEAR OF US THREE" in white (8 mm caps, raised 0.85 mm). Heart removed (owner: only add a heart when asked).
  - Top: 1.0 mm locating pocket shaped like the family's flat bottom (measured from the printed 3MF, +0.8 mm clearance). The whole 174 × 124 mm outline sits on the top with about 5 mm margin.
- Colours: T1 Black #0E0E10, T2 Pure White #F1ECE1. No pauses.
- Commands, in `base/`: `python measure.py`; then, with the e3d venv, `build_base.py` and `render_base.py`.
- Checks:
  - manifold build: both objects watertight, 1 body each;
  - round trip of all 4,272 paint codes;
  - verify_3mf passed. It reports only object 1's codes; the plaque's codes were checked by the round trip.
  - Renders: `base/out/Family-base-front.png`, `-4-sides.png`, `-plaque.png`. render_3mf's views are unusable for multi-object files.
- Not sliced yet.

## Round 4 (2026-11-28): customer saw the print ("Lip looks horrible. I told you to remove that bracelet. Collar is still there")
Owner: "remove the bracelet completely", "collar still there, remove it completely", "man hand got blue instead of white",
"women hand part dress got white color leaked on blue". Chain in Codex-figurine `claude works/family-00025` (e3d venv):
- `tools/no_bracelet.py` (cs_r4 -> cs_r5): bracelet cut out of the SHAPE: slab across the wrist deleted (18.5k faces),
  rims bridged by an arc-length loft, loose bead fragments dropped, new vertices bi-Laplacian faired. Skin, smooth wrist.
- `tools/collar2.py` (cs_r5 -> r6 -> r6b, cs_r9 -> r10 -> r10b): collar faired away on BOTH sides of her neck.
  The 22 Nov fix (cs_r4) missed most of the front lapel because its y < -5 filter excluded the upper chest.
  BOX -6,32,68,100 YMAX 10 NYMAX 0.3; then 8,30,72,86 NYMAX 0.97; right side 16,55,56,92 and 14,60,46,82 (no normal filter).
- `tools/backgrow.py` (r6b -> r7) + `tools/arm_side.py` (r7 -> r8 -> r9): the dad's left upper arm (visible only from
  behind) was navy -> white; back-view depth region growing from a seed on the arm, stops at the silhouette over her back.
- `tools/fold_grow.py` (r10b -> r11): white wedge on her sleeve by the elbow -> navy; 3D growing that stops at the
  fold (concavity at 1.5 mm scale < 0.3). `tools/specks.py`, `tools/sleeve_rim.py` -> cs_r13.
- Lips: the file has always had skin lips; the pink on the print was hand-painted. Leave them skin, or paint a muted rose.
- Export `MESH=cs_r13.npz python tools/export_family.py`: same heads and the same pause (T4 navy -> red at 100 mm).
  verify_3mf passed on both files (174.24 x 123.59 x 150 mm, watertight, 1 body; skin 33.57%, black 40.89%,
  white 14.75%, navy 10.79%). Renders: output_r2/Family-00025-fixes-28nov.png (printed file vs new), Finish-all-sides.png.
  Previous files: output_r2/versions/r3-before-28nov/. Not sliced yet.
- **Same day, owner: "It's round neck so there should not be any crease collar anything just smooth round neck"; "verify
  each and every part before export, each and every side and dimensions".** cs_r13 had a V (skin wedge down to z 70,
  hidden under her chin/behind the baby's head) with a 5 mm step along its left edge.
  `fair_region.py` (cs_r13 -> r14, BOX 12,44,-4.5,14,58,88), `neck_band_fair.py` (r14 -> r16c, BELOW 16 RAD 26, round-neck
  params ZC 81.5 XC 27 HW 13 ZS 87.5 ZB 90), then `round_neck.py MODE=u` (r16c -> r18: exact conforming cut, skin above a
  front-view U (81.5 mm at the throat, 87.5 at the neck sides) blending to a level 90 mm back neckline), `specks.py`.
  Fair BEFORE cutting: fairing after the cut made the neckline edge jagged. Guard: 800 moved vertices offset 0.05 mm
  along their normals, 0 inside the solid (no penetration into the baby's head).
  `audit_views.py` decodes the exported 3MF: out/audit-sides.png (8 sides + top + bottom, size printed on the sheet) and
  out/audit-closeups.png (15 parts). verify_3mf passed both files: 174.24 x 123.59 x 150.00 mm, watertight, 1 body;
  skin 33.31%, black 40.88%, white 14.75%, navy 11.07%. Downloads: Family-00025-U1-150mm-v5-round-neck.3mf.
- **v6, same day: owner "she needs other palm for baby ... both palms had 4 fingers not 5".** The raised hand in the
  file had only 4 digits (thumb + 3 fingers), and the other forearm ended inside the mother's side with no hand at all.
  Codex-figurine `claude works/family-00025`:
  - `tools/baby_hand.py` builds a chubby baby hand as a signed-distance field: palm, pads, 4 fingers in 3 tapered
    segments (hard union between fingers so the grooves stay), a 2-segment thumb, and an elliptical tapered wrist matched
    to the forearm section. Polygonised by marching cubes at 0.06 mm.
  - `tools/replace_hand.py`: the old hand is removed with its convex hull past a wrist plane (guarded against cutting
    other surfaces), the new hand is unioned with manifold3d, labels are carried by face_id, and the new hand is skin.
  - Raised (right) hand, cs_r18 -> r19: palm up and tilted toward the viewer, as in the art. TCUT 1.5, wrist ellipse
    4.32 x 3.55, seam fair 3 / 2.2 mm.
  - Other (left) hand, r19 -> r20: forearm cut 5 mm before it enters her side, where the section is a clean ellipse
    (5.95 x 5.47). A tapered stub inside the hand SDF has the same section, so there is no fairing (fairing made spikes).
    Palm rests on her side, fingers up. The 94 mm2 skin flap left on her side -> navy.
  - `taubin_band.py` (r20 -> r21): seam step measured <= 0.05 mm, below one layer.
  - `weld_tiny.py` (r21 -> r22): 1311 vertex pairs < 0.2 um from the float32 booleans welded, which fixed 58
    non-manifold edges that verify_3mf flagged.
  - verify_3mf passed both files: 174.24 x 123.59 x 150.00 mm, watertight, 1 body, 35.7 MB; skin 53.85%, black 28.28%,
    white 10.20%, navy 7.67%. Hands are dense, from the 0.06 mm marching cubes.
  - Audits: output_r2/audit-sides.png, audit-closeups.png, audit-hands.png.
  - Downloads: Family-00025-U1-150mm-v6-5-finger-hands.3mf. The previous version is in output_r2/versions/v5-round-neck-4finger/.
