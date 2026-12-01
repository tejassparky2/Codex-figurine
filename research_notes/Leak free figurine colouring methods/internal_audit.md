# Internal audit: the owner's own colouring work, what got approved fast, and why family 70th leaks

Scope: local files in `C:/Users/tejas/Documents/figurines`, the Codex-figurine clone (all branches, read with
`git show <branch>:<path>`), the agent memory folder, and the Gemini ("neon") work folders and transcripts on this PC.
No web sources. Every citation is a local file path (with line numbers) or a commit hash. "Inference" means my
reading of code or logs; nothing below was re-rendered or re-run.

Abbreviations used in citations:
- `FIG` = `C:/Users/tejas/Documents/figurines`
- `F70` = `FIG/projects/family_70th_birthday/color`
- `CF` = `C:/Users/tejas/Documents/Codex-figurine`
- `MEM` = `C:/Users/tejas/.claude/projects/C--Users-tejas-Documents-figurines/memory`
- `GEM` = `C:/Users/tejas/.gemini/antigravity/brain/18096d80-8617-4def-a2f0-8c7423bc4fb5/.system_generated/logs/chunks/transcript/` (owner messages to Gemini, timestamps in UTC; IST = UTC+5:30)
- Codex PLAYBOOK = `git show origin/ccr-628df561-13xthk:wedding-u1-skill/PLAYBOOK.md` in `CF` (283 lines, the longest branch copy).

---

## Q1. Which past jobs got good colouring in the fewest rounds, how were their faces done, and what did the owner say?

### Takeaway
Only one job in the record was approved with zero colour rejections: the **cap bust** (one person, 120 mm bust, 4 colours, no pauses), whose face was a hand-traced 2-D design at 80 px/mm cut in with `decal_refine`. Every multi-person job (family #00025, army/doctor couple, wedding, garland, family 70th) took many rounds, and that includes Gemini's work: the owner rates Gemini higher, but also sent Gemini repeated "so many color leaks" messages.

### Cited Findings

**Job table (rounds = owner/customer review rounds that asked for colour changes)**

| Job | Style, scale | Who coloured | Rounds / outcome | Face method | Source |
|---|---|---|---|---|---|
| Cap bust | realistic bust, 120 mm, 1 face, 4 colours, 0 pauses | Claude | **1 round. "CUSTOMER APPROVED, as delivered"; "Rejected: nothing"** | `facecam.py` + `design.py`: 2-D smoothing σ 0.2 mm; brows refit; eyes traced (white opening, black iris r 1.49/1.39 mm clipped by lids, 0.22 mm lash); teeth crescent; lips skin; then `contour_split` + `decal_refine.py` ×2 | [cap_bust/README.md:46-58, 86-95](<FIG/projects/cap_bust/README.md>) |
| Army/doctor couple, round 2 (H3.1) | semi-realistic, 150 mm, 2 people | Claude | Playbook heading calls it "customer approved"; "Removed the jagged blob eyes, spiky brows and sawtooth hairlines in one round" | front ortho face-ID render at 80 px/mm; one-hot Gaussian σ 0.2 mm; brows refit as smooth shapes (cubic centre line, quadratic thickness); eyes from traced corners + lid Béziers; teeth as one corner-pinned crescent; `decal_refine.py` two passes (head window, then feature windows). Tools: `CF/claude works/cap-bust/tools/design.py`, `couple-army-doctor/tools/design_r2.py` | [COLORING_PLAYBOOK.md:101-110](<FIG/docs/COLORING_PLAYBOOK.md>) |
| Army/doctor couple, v3-v7 (new Tripo models) | same | Claude, then Gemini, then Claude | v5: owner "No still bad", so the job went to Gemini. Owner then chose to **print Gemini's g_couples** (only colour swaps: red buttons and silver become white). v6/v7 = Gemini's labels + Claude leak fixes, about 10 more face complaints (eyes, pupils, teeth, brows, lipstick). Printed 2026-11-28, upright | v7: her eyes redrawn in the face frame (`fix_neon/faceframe.py` + `eyes_ff.py`); teeth traced on the sculpt | [couple_army_doctor/README.md:195-216, 246-308](<FIG/projects/couple_army_doctor/README.md>); [SESSION_LOG.md:323](<FIG/SESSION_LOG.md>) |
| Gemini g_couples | same model | Gemini | First delivery got "There are so many color leaks" (GEM, 2026-11-26T13:08Z). The owner printed it next day after colour swaps. Later messages to Gemini: "too much color leaks everywhere" (11-27T12:50Z) and "so many color leaks with women and men line ... all are jagged" (11-28T06:23Z) | analytic shapes on a locally 1-to-4 subdivided patch (~0.07 mm); almond eye with sine lid; spline lash; spline-band brows | [GEMINI_METHOD.md:16-26](<FIG/docs/GEMINI_METHOD.md>); GEM transcript chunks |
| Gemini g_hiker | Pixar chibi, 150 mm | Gemini (Claude's version had leaks) | First delivery: "There are so many color leaks dress face eyebrows eye line everything" (GEM 11-27T09:54Z). METHOD.md §4 lists 3 polish lessons from the owner's zoomed review. Claude's hiker needed **5 leak-fix requests** | Pixar eye: big round black iris, white dot, tapered lash; brows aligned to the sculpted brow ridge after a 1 mm miss | [neon works/g_hiker/METHOD.md:74-81, 128-132](<CF/neon works/g_hiker/METHOD.md>); [MEM/learn-from-gemini-neon.md:11-13](<MEM/learn-from-gemini-neon.md>) |
| Family #00025 | semi-realistic, 150 mm, 3 people | Claude (v1-v10), Gemini (v11) | About 17 owner-driven commits on 2026-11-21 alone (eyebrows redone 3 times: `235be9e`, `3526e3f`, `ffd04cd`; dad's lips 3 times: `bedb230`, `67011fc`, `e054660`; pupils `258af2f`, `38f22a2`, `0de72bc`). **Printed twice at a loss.** The file finally printed was Gemini's v11, after 3 more fix requests to Gemini on 12-01 (brows, moustache, hair) | `eye_maps.py` + `decal_refine` level 3 (iris 0.56 × opening height, 0.2 mm lash); brows from a clay high-pass; hairline from the rough-face envelope (`hairline.py`); frames by thickness with limits (`frames.py`) | `git log` in CF (branch `claude/family-00025`); [SESSION_LOG.md:259-320](<FIG/SESSION_LOG.md>); [COLORING_PLAYBOOK.md:68-73, 138-152](<FIG/docs/COLORING_PLAYBOOK.md>); GEM 2026-12-01T05:05-05:40Z |
| Man with drink v1 | caricature, 220 mm, 1 person | Claude (cloud) | **4 rounds**: (1) leaks, Pixar eyes, black mouth, specs patches, brows; (2) specs patches; (3) hand patch | traced eyes on 120 px/mm gridded crops; solid brows (`solid()` in `detail.py`); glasses = cone-thickness network forced silver as the very last step | Codex PLAYBOOK:282; [CF man-with-drink/README.md:19-47](<CF/claude works/man-with-drink/README.md>) (main branch) |
| Man with drink v2 / r4 | same | Claude | v2: rounds 6-10 (finger leak, irises not round, smile, two-tone hair rejected). r4: 21 mesh variants of the mouth (`cs_match1..21`), Codex's smile tried and rejected the same day (`46f0a89` → `245697f`) | crescent teeth traced at decal resolution; iris r ≈ 1.05 × opening height | Codex PLAYBOOK:141-146, 283; [MEM/man-with-drink-job-status.md:15-21](<MEM/man-with-drink-job-status.md>) |
| Barista | semi-realistic, 150 mm, 1 person | Claude | at least 3 rounds: "eyes should be black not brown, leaks in coffee, hair/moustache/eyebrow edges not smooth"; enlarged eyes rejected 11-22 | per-vertex texture field (grey vs skin chroma), 0.45 mm Gaussian, **exact level-set cut**; brows got their own threshold; eyes drawn, not taken from texture | [barista/README.md:187-206](<FIG/projects/barista/README.md>); [COLORING_PLAYBOOK.md:81-99](<FIG/docs/COLORING_PLAYBOOK.md>) |
| Pixar couples (standing, garland) | Pixar, 150 mm, 2 people | Claude | painting 1:1 from the approved art gave 92.4-94.2 % front/back agreement; garland: "Codex did better" | printed-eye face pass (black iris, white shine dot, black lashes and brows) | [auto_coloring.md:2772-2811, 2832-2841](<FIG/docs/auto_coloring.md>); [MEM/codex-figurine-repo.md:12](<MEM/codex-figurine-repo.md>) |
| Family 70th | Pixar, 150 mm, **6 people** | Claude + Gemini + Codex in parallel | Claude: 6 rounds on 2026-12-01 (log entries 16:30, 18:00, 21:00, "late", "night", "late night round 6"), and a 7th circled list is open. Gemini v1 (`neon works/family_70th_birthday/out/*v1-neon.3mf`, 16:20). Codex colour guide (16:46) and recheck (17:37). Owner to Gemini at 14:29Z: the model took "5-6 hour many tries still not well" | see Q4 | [SESSION_LOG.md:72-256](<FIG/SESSION_LOG.md>); CF `neon works/family_70th_birthday/out/`; [codex works/family-70th-birthday/out/](<FIG/codex works/family-70th-birthday/out/Family70-colour-notes.txt>); GEM 2026-12-01T14:29:38Z |

- Owner, in the 12-01 message to Gemini: "was getting better results for pixar before in other session". The same message asks to "color one by one" if all together fails. — GEM 2026-12-01T14:29:38Z
- Memory says the owner rates Gemini's colouring above Claude's. On the army/doctor couple, Claude's was "still bad" and Gemini's good. — [MEM/learn-from-gemini-neon.md:11](<MEM/learn-from-gemini-neon.md>)
- The cap bust's own retrospective credits two things. First, Tripo H3.5 gave "shaped eyes and irises, separate teeth". Second, "Face design at 80 px/mm plus decal_refine gave clean eyes, brows and teeth on the first pass." — [cap_bust/README.md:92-95](<FIG/projects/cap_bust/README.md>)
- Codex PLAYBOOK model log: wedding "Many" rounds; man-with-drink 4; man-with-drink v2 6-9. — Codex PLAYBOOK:278-283

### Inferences
- The fast approvals line up with **subject count and face size**, not with one magic algorithm. The cap bust is one large face with 4 colours. Every 2- to 6-person job at 150 mm took 4 or more rounds, whoever coloured it. This fits [MEM/figurine-faces-need-scale.md:8-21](<MEM/figurine-faces-need-scale.md>): 20 mm heads cannot carry a face in flat filament.
- "Gemini is better" is real but relative. Gemini's wins were on small hard parts (stethoscope, buckles, straps, boots) locked by geometry. On faces, Gemini also drew repeated leak and jaggedness complaints.
- The method behind every face that passed quickly is the same: a **traced/analytic 2-D design for each feature, at high resolution, cut in with `decal_refine` inside tight windows**, on one front-facing face.

### Gaps
- I found no owner verdict on Gemini's family 70th v1 or on Codex's family 70th files. The local logs do not mention them, and the GEM chunks I scanned show no feedback on them.
- "Better results for pixar before in other session" names no job. The candidates are the Pixar couples (EXP-090), the garland couple (Codex) and the hiker (Gemini). None is recorded as a first-pass approval.
- The playbook labels army/doctor "round 2" as customer approved, but the job README shows later rounds. Whether round 2 itself was ever printed is unclear.

---

## Q2. Which methods worked, where is the code, and what does the Gemini method do that the owner rates higher?

### Takeaway
The proven pieces are these:
- **geometric locks** for thin or raised parts: cone thickness, and height above a fitted surface;
- **coarse structural defaults and allowed-colour scopes** before any texture call;
- **traced/analytic faces at decal resolution**;
- **exact straight cuts before contour split**;
- **one clean rebuild** instead of chained cuts.

Gemini's edge comes from deciding each part once, by an explicit 3-D rule (region default, then scope, then lock). It never lets a texture classifier answer a question the geometry already answers.

### Cited Findings

**Gemini ("neon") method**
- Gemini's stated root cause of leaks is "letting a global color classifier ... decide every triangle from Tripo's shaded texture". Its principle: "Never ask a texture classifier a question that 3D geometry already answers." — [neon works/g_hiker/METHOD.md:10-18](<CF/neon works/g_hiker/METHOD.md>)
- **Structural region defaults first** (e.g. z < 50.2 trousers black; torso navy; head black), so shadows inside a garment stay that garment's colour. — [METHOD.md:37-45](<CF/neon works/g_hiker/METHOD.md>)
- **Hard spatial scopes:** a confusable colour (grey) is allowed ONLY inside named parts. Strap trim is split by a per-z centreline. — [METHOD.md:47-57](<CF/neon works/g_hiker/METHOD.md>)
- **Thin raised parts by prominence above a fitted degree-2 surface** (stethoscope ≥ 0.68 mm, laces ≥ 0.26 mm); boots in their own (s, t, z) frame; buckles locked to their strap's column. — [METHOD.md:59-69](<CF/neon works/g_hiker/METHOD.md>); [GEMINI_METHOD.md:36-40](<FIG/docs/GEMINI_METHOD.md>)
- **Protected-mask island denoise** (35-45 faces), **conforming 1-to-4 subdivision only on the face** (~0.07 mm), analytic eyes/brows/teeth. Ears are re-forced to skin after the hair pass. — [METHOD.md:71-81](<CF/neon works/g_hiker/METHOD.md>)
- **Straight cuts BEFORE contour_split**, never a face-level Z clamp after it. Pause gaps ≥ 1 mm by construction; one head never swaps. — [METHOD.md:82-87](<CF/neon works/g_hiker/METHOD.md>)
- **9-panel macro leak audit** before calling anything done. — [METHOD.md:89-98](<CF/neon works/g_hiker/METHOD.md>)
- Lessons from the owner's zoomed review: brows must sit on the **sculpted** ridge (the first analytic brows were 1 mm high and showed skin-coloured clay brow). Do run majority voting plus `contour_split --iter 1 --t-iter 6` on strap edges. **Extend subdivision through the moustache, mouth and cheek-beard.** — [METHOD.md:128-132](<CF/neon works/g_hiker/METHOD.md>)
- Claude's own reading: "Each garment is decided once, by an explicit rule. Fewer later patches means fewer seams between fixes." Cost: "hand-tuned per model ... full of mm coordinates". Best mix: "automatic labels first, then Gemini-style geometric locks". — [GEMINI_METHOD.md:42-55](<FIG/docs/GEMINI_METHOD.md>)
- Gemini's family #00025 v11 fix shows the style. Brows are identified as 4 named components and kept apart from hairlines. The moustache is grown by BFS from a seed onto sculpted hair-strand roughness (> 0.145), excluding mouth, nose underside and ears. It decides in 3-D on the mesh, not in a front image. — [neon works/family-00025-v7/06_build_v11_macro_hairlines.py:194-267](<CF/neon works/family-00025-v7/06_build_v11_macro_hairlines.py>)

**Our and Codex methods that worked (with paths)**
- **Cone-thickness lock**, "the biggest win": 9 inward rays (axis + 8 at 40°), shortest exit. Thin networks become the frame, painted **as the very last step**. — Codex PLAYBOOK:99-114; `CF/wedding-u1-skill/coloring/thin_network_lock.py`. On family #00025 it needed limits: only within 0.8 mm of the existing frame, because ears are thin too. — [COLORING_PLAYBOOK.md:142-145](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Part lock** for hand vs clothes (thin < 7 mm, thick > 10 mm, binary min-cut with a crease prior). — Codex PLAYBOOK:116-121; `CF/wedding-u1-skill/coloring/part_lock.py`
- **Crease snap.** Boundary weight = length × exp(−(angle/σ)²), σ 14° concave and 45° convex. Re-solved in a narrow band. — Codex PLAYBOOK:129-134; `FIG/scripts/crease_snap.py`; [auto_coloring.md:2843-2868](<FIG/docs/auto_coloring.md>)
- **Faces at design resolution** + `decal_refine.py` (subdivides to 0.09 mm, stays watertight). — Codex PLAYBOOK:142; [MEM/fit-geometry-per-model.md:19](<MEM/fit-geometry-per-model.md>); [COLOUR_CHAIN.md:12](<FIG/docs/COLOUR_CHAIN.md>)
- **Mode filter → contour split** generic tail, proven identical to the delivered family v10. — [COLOUR_CHAIN.md:7-15](<FIG/docs/COLOUR_CHAIN.md>); `FIG/scripts/mode_filter.py`; `CF/wedding-u1-skill/coloring/contour_split.py`
- **Exact level-set field cuts** for hair, brows and moustache. Contour split of face labels "still left wavy edges on sliver triangles; the field cut did not." — [COLORING_PLAYBOOK.md:83-86](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Single final rebuild.** Chained exact cuts left about 400k micro edges and 48k non-manifold edges after welding. Fix: experiment on scratch, then cut once on the clean base mesh (`projects/couple_army_doctor/fix_neon/final_cut.py`). — [COLORING_PLAYBOOK.md:129](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Brows from the clay** (surface high-pass > 0.09 mm; the largest raised island above each eye). **Curls by protrusion** (> 0.35 mm proud of a fitted forehead plane). **Hairline by roughness.** — [COLORING_PLAYBOOK.md:69-72](<FIG/docs/COLORING_PLAYBOOK.md>); `CF/claude works/family-00025/tools/hairedge.py`; `CF/claude works/man-with-drink-v2/tools/hairline.py` (Codex PLAYBOOK:222-230)
- **Eyes:** trace the opening on the sculpt; same iris radius and same opening height at the iris in both eyes; **turned heads designed in the face frame**. — [MEM/printed-eye-construction.md:22-26](<MEM/printed-eye-construction.md>); `FIG/projects/couple_army_doctor/fix_neon/faceframe.py`, `eyes_ff.py`
- **Art transfer:** approved art → labels via silhouette fit + DIS optical flow, 92.1 % agreement with the many-round v10. — [auto_coloring.md:2924-2949](<FIG/docs/auto_coloring.md>); `FIG/scripts/art_transfer.py`
- **Leak finding by island listing**, with each suspect rendered from its own normal (`chk_moves.py`). — [COLORING_PLAYBOOK.md:132](<FIG/docs/COLORING_PLAYBOOK.md>)

### Inferences
- Gemini decides in 3-D, per part. We decide in a front 2-D image, per pixel, then patch 3-D faces that image could not see. That one difference explains most of the gap. Gemini's hand-measured boxes are a cost, but each box answers a part question ("is this the moustache?") rather than a pixel question.
- Our best-performing face work (cap bust, army round 2) used the same 2-D design idea as family 70th. It worked there because there was one face, seen straight on, at 120 mm: the front view saw nearly every face triangle that mattered.

### Gaps
- No A/B exists between Gemini's 3-D face rules and our 2-D designs on the same head. Playbook backlog item 1 (contour split vs tangential relaxation) was never run. — [COLORING_PLAYBOOK.md:41-55](<FIG/docs/COLORING_PLAYBOOK.md>)

---

## Q3. What failure modes recur across jobs?

### Takeaway
The same seven failure modes appear on almost every job:
- texture shading becoming paint;
- smoothing eating thin features;
- faces the front view cannot see keeping texture colour;
- cross-contact voting;
- copied per-model constants;
- mismatched eyes;
- the agent shipping before a zoomed audit.

Every round adds a new patch pass with new thresholds.

### Cited Findings
- **Texture shading → paint.** Navy folds read as black, grey piping as mat grey, AO as black dots in ears. — [METHOD.md:12-16](<CF/neon works/g_hiker/METHOD.md>). k-means routing sent shaded cream to gold, forehead shine to white, hem shade to black. — [auto_coloring.md:2776-2781](<FIG/docs/auto_coloring.md>). "Ours classified triangles from texture colour, so baked shadows leaked into paint." — [auto_coloring.md:2841](<FIG/docs/auto_coloring.md>)
- **Smoothing eats thin shapes.** It "destroyed eyebrows, thinned glasses frames and shrank lips". — [COLORING_PLAYBOOK.md:73](<FIG/docs/COLORING_PLAYBOOK.md>). ITER ≥ 2 eats eye-white crescents. — Codex PLAYBOOK:240. Border smoothing and crease snap erased the girl's and mom's brows. — [COLORING_PLAYBOOK.md:177](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Unseen faces keep texture.** "Faces the camera cannot see keep texture. Fix them after the cut." — [COLORING_PLAYBOOK.md:227-231](<FIG/docs/COLORING_PLAYBOOK.md>). The parallel session's newest experiment states it outright: "Every decision so far was made in a 2-D front view and patched in 3D; walls, undersides and curls that the front camera does not see kept texture colours." — [F70/crease_cut.py:3-5](<F70/crease_cut.py>) (written 20:05, 2026-12-01)
- **Cross-contact votes.** The mode filter and contour split vote across people (red in the girl's hair from grandma's kurta). — [COLORING_PLAYBOOK.md:175-176](<FIG/docs/COLORING_PLAYBOOK.md>). Speck clean-up merged her eye whites because the face guard was set at his height. — [COLORING_PLAYBOOK.md:126](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Copied constants.** v1 glass radius limits leaked whisky onto v2's fingers. — [MEM/fit-geometry-per-model.md:11-13](<MEM/fit-geometry-per-model.md>)
- **Eyes.** Rejected 3 times on a turned head; "pupil size and shape is different on each eye". — [MEM/printed-eye-construction.md:22-26](<MEM/printed-eye-construction.md>)
- **Mouths.** Black in a mouth is always rejected. Thresholded teeth come out "thin and ragged". — Codex PLAYBOOK:144-146
- **Chained cuts → micro edges / non-manifold.** — [COLORING_PLAYBOOK.md:129](<FIG/docs/COLORING_PLAYBOOK.md>)
- **Shipping before the audit.** "The owner found every man-with-drink leak by eye over 4 rounds." — Codex PLAYBOOK:244. Family #00025 was "printed twice and still wrong". — [MEM/verify-before-declaring-done.md:23-31](<MEM/verify-before-declaring-done.md>)
- **Fixes regress or get lost between versions.** Family #00025's bracelet and collar fixes "never reached the printed file". — [MEM/verify-before-declaring-done.md:23-25](<MEM/verify-before-declaring-done.md>)

### Inferences
- These modes are not independent. All of them come from deciding colour on pixels or triangles and then fixing exceptions, instead of on parts with hard rules. Each fix is local, needs its own threshold, and can undo an earlier fix.

### Gaps
- No per-job count of "defects found by the owner vs by the agent" exists. `leak_score.py` (F70, 20:03 on 12-01) is the first objective leak metric, and it has no history yet.

---

## Q4. The family 70th chain: what it does, its structural weaknesses, and why each circled defect appears

### Takeaway
The face chain draws **one front orthographic 2-D map per head at 40 px/mm**, seeded from texture-derived labels. It then pushes that map onto a 2.63 M-face mesh (median edge 0.278 mm). Fine detail is refined only inside 18 tight windows, and the faces the camera cannot see are repaired by four later passes, each with its own thresholds.

The circled defects fall into four groups:
1. features that are 1-2 triangles or one extrusion wide at this scale;
2. surfaces the front camera does not see (brow undersides, curl sides, moustache tips, hinge sides, hair tips);
3. features outside every decal window (grandma's smile line, fringe, hair tips);
4. hard-coded algorithm choices in `mouth_geo.py` that produce scallops, drips and broken lines.

### Cited Findings

**The current chain** ([F70/run_chain.sh:6-21](<F70/run_chain.sh>); [SESSION_LOG.md:151-162](<FIG/SESSION_LOG.md>))

Upstream (produces `labels_final.npy`), from [SESSION_LOG.md:185-197](<FIG/SESSION_LOG.md>) and [F70 README.md:94-104](<FIG/projects/family_70th_birthday/README.md>):
- `label.py`: graph cut on Lab texture + per-person rules;
- `art_front.py`: approved art, calibrated per person;
- `cleanup.py`;
- Codex `crease_snap.py`;
- `finalize_labels.py`.

Then:
1. `face_design.py`: front 2-D design from labels. Specs are depth-proud frame-colour pixels; brows are dark pixels in a box; teeth are white pixels in the mouth box; eyes come from `eyes_pixar.py` ([F70/face_design.py:1-10, 63-157](<F70/face_design.py>)).
2. `face_geo.py`: locks the design to the sculpt with front embree depth, round top-hats, hysteresis rims, relief brows, moustache union, lashes, mouths (`mouth_geo.py`), and a watershed snap to Laplacian creases ([F70/face_geo.py:1-17, 152-428](<F70/face_geo.py>)).
3. `whole_model.py`: mode filter, then the design voted onto base faces, then contour split, then `decal_refine --levels 2` in the feature windows ([F70/whole_model.py:35-61](<F70/whole_model.py>)).
4. `touchup.py`: eye-window faces take the design colour; eyeball sides become skin; the grandparents' brow islands become black ([F70/touchup.py:42-76](<F70/touchup.py>)).
5. `project_design.py`: projects the design onto steep faces where it is uniform for 0.2 mm ([F70/project_design.py:37-55](<F70/project_design.py>)).
6. `planecut.py`: z-plane cuts plus side recolouring for hems and stripes ([F70/planecut.py:77-105](<F70/planecut.py>)).
7. `thin_lock.py`: cone-thickness frames, chunky parts, hinge blocks, frame colour behind the frame becomes skin ([F70/thin_lock.py:46-132](<F70/thin_lock.py>)).
8. `islands.py`: islands < 1.5 mm² in the windows merge; colours a person does not own are removed ([F70/islands.py:23-79](<F70/islands.py>)).
9. `quick_view.py` / `render_front.sh`.

`mouth_geo.py` runs inside `face_geo.py` ([F70/face_geo.py:350-364](<F70/face_geo.py>)).

**Structural weaknesses (code facts)**
- **One front projection decides the face.** `id_map` keeps the front-most face per pixel on a camera looking along +y ([F70/eyes_pixar.py:45-57](<F70/eyes_pixar.py>)), used for every head ([F70/face_design.py:44-56](<F70/face_design.py>)). Depth, relief and creases all come from one front ray-cast ([F70/face_geo.py:87-96, 182-191](<F70/face_geo.py>)).
- **The design is seeded from texture labels.** `face_cls_tex.npy` (face_design output) is the base ([F70/face_geo.py:156-159, 203-213](<F70/face_geo.py>)), and face_design builds it by Gaussian-voting `labels_final` ([F70/face_design.py:71-78](<F70/face_design.py>)). Sculpt rules often fall back to the texture shape. Brows: "if the relief brow is under half the drawn one, keep the drawn brow" ([F70/face_geo.py:300-301](<F70/face_geo.py>)). The moustache is "the drawn moustache united with the sculpt" ([F70/face_geo.py:324](<F70/face_geo.py>)).
- **Voting onto the base mesh drops thin features.** A base face takes the design only if ≥ 3 pixels land on it and one class has ≥ 50 % ([F70/whole_model.py:41-47](<F70/whole_model.py>)). The base mesh median edge is **0.278 mm, p90 0.55 mm** (measured on `F70/printable.npz`, 2,633,602 faces).
- **Decal refinement covers only 18 windows:** 12 eye+brow windows, 3 mouths (grandpa, dad, mom) and 3 glasses boxes ([F70/face_design.py:163-169](<F70/face_design.py>); [F70/views/feature_args.txt](<F70/views/feature_args.txt>)). Grandma's, the girl's and the boy's smile-line boxes ([F70/mouth_geo.py:13-14](<F70/mouth_geo.py>): grandma x −33..−13, z 94.5..101.5) fall mostly outside every window. So do the fringe, hairlines, hair tips and any moustache beyond grandpa's mouth box (x −68..−52, z 101.5..107).
- **Occluded and steep faces are repaired by four passes with different rules.** `touchup` only covers eye windows with normal-y < −0.2 ([F70/touchup.py:42-52](<F70/touchup.py>)). `project_design` only acts where the design is uniform for 0.2 mm, so never at a boundary. It only touches faces no more than 1.0 mm behind the seen surface (0.3 mm for frame colours), and normal-y < 0.3 ([F70/project_design.py:37-52](<F70/project_design.py>)). `thin_lock` covers only the 3 glasses boxes ([F70/thin_lock.py:26-28](<F70/thin_lock.py>)). `islands` only touches islands < 1.5 mm² inside the owner person's own window ([F70/islands.py:31-33, 62](<F70/islands.py>)).
- **Hand-tuned constants.** A rough count finds about **523 decimal literals** across the 16 chain scripts: face_geo 135, face_design 87, eyes_pixar 81, mouth_geo 54, thin_lock 46, cleanup 38 (my grep of decimal literals outside comment lines; a count, not an audit of each). Per-person mm boxes are kept in 8 separate tables: `HEADS/MOUTH/GLASSES` ([F70/face_design.py:26-32](<F70/face_design.py>)), `WIN` ([F70/face_geo.py:39-40](<F70/face_geo.py>)), `MOUTHBOX` ([F70/mouth_geo.py:13-14](<F70/mouth_geo.py>)), `BOX` ([F70/thin_lock.py:26-28](<F70/thin_lock.py>)), `EYES` ([F70/eyes_pixar.py:37-42](<F70/eyes_pixar.py>)) and `NECK` ([F70/cleanup.py:29](<F70/cleanup.py>)). The `OWN` colour table is copied into 10 scripts.
- **Ownership is per person, not per part.** `OWN` lets grandma and mom use white anywhere ([F70/islands.py:44-48](<F70/islands.py>)). So white on grandma's hair tips, or on mom's hand, is "allowed" and survives the disallowed-colour rule ([F70/islands.py:63](<F70/islands.py>)).
- **Locks are not last.** `islands.py` runs after `thin_lock.py` ([F70/run_chain.sh:14-17](<F70/run_chain.sh>)) and un-protects frame-colour islands < 1 mm² outside the eyes ([F70/islands.py:61](<F70/islands.py>)). Codex PLAYBOOK:238 says "Changing labels after the locks are applied. Locks must come last."
- **Plane cuts recolour by height, not by part.** For mom, every red or white face between her low line and z 92 takes the stripe colour of its z band ([F70/planecut.py:97-104](<F70/planecut.py>)). Hair-tip faces that the texture labelled white are kept white or turned red.
- **Three cut passes in a row:** contour split, then decal_refine, then planecut, against the "rebuild once" lesson ([COLORING_PLAYBOOK.md:129](<FIG/docs/COLORING_PLAYBOOK.md>)). planecut snaps vertices within 0.012 mm to limit slivers ([F70/planecut.py:16, 24-25](<F70/planecut.py>)).
- **Scale.** 150 mm, 6 figures, heads about 20-25 mm, "faces will be suggestion-level" ([F70 README.md:12](<FIG/projects/family_70th_birthday/README.md>)). Eye half-widths are 3.4-5.4 mm ([F70/eyes_pixar.py:37-42](<F70/eyes_pixar.py>)). The smile line is `LINE_W = 0.45` mm ([F70/mouth_geo.py:16](<F70/mouth_geo.py>)), about one 0.4 mm extrusion.
- **Growth by accretion.** On 12-01 new scripts were added each round: `face_design` → `face_geo` → `mouth_geo` → `project_design` → `thin_lock` extras → `islands` → `fix_person_islands` → `fix_gm_hairtips` → `crease_cut` / `leak_score` (file times 17:15-20:05; [SESSION_LOG.md:73-162](<FIG/SESSION_LOG.md>)). Commits: `f3ac5cc` 15:44, `ad1e400` 16:37, `8bb5827` 17:09, `dad274f` 18:49, `6bb7942` 18:56, `cdcb1ae` 19:52.
- **Three agents on one job.** Gemini built its own v1 (`CF/neon works/family_70th_birthday/out/Family70-*-v1-neon.3mf`, 16:20; owner request at GEM 2026-12-01T09:46Z). Codex worked from **our** `final_cut.npz` with coordinate patches ([codex works/family-70th-birthday/work/refine.py:5-6](<FIG/codex works/family-70th-birthday/work/refine.py>); `detail_fix.py:9-10` lists hand patches). Codex's notes say 9 colours "need separate printer parts" and "No G-code or physical print" ([Family70-colour-notes.txt:26-28](<FIG/codex works/family-70th-birthday/out/Family70-colour-notes.txt>)).

**Each circled defect mapped to its likely mechanism** (inference from code; not checked visually)

| Circled defect | Likely mechanism | Code |
|---|---|---|
| Grandpa: forehead curl lock half skin | A raised lock's lower and side faces are steep or hidden from the front. Gaps are filled only by a 0.6 mm closing above eye height. No curl-protrusion rule was ported from family #00025 (> 0.35 mm proud of a fitted forehead plane). `project_design` skips boundary pixels (not uniform for 0.2 mm) | [face_geo.py:399-404](<F70/face_geo.py>); [project_design.py:37-38, 52](<F70/project_design.py>); [COLORING_PLAYBOOK.md:69](<FIG/docs/COLORING_PLAYBOOK.md>) |
| Grandpa: glasses hinge skin fleck | Hinges come from two threshold rules: face_geo T5 > 1.2 mm, ≤ 15 mm², touching the ring; thin_lock normal-y > −0.5, ≤ 2.5 mm behind the front, cone < 2.5 mm. Hinge faces that fail any limit keep skin, and a fleck joined to temple skin is not an island | [face_geo.py:264-276](<F70/face_geo.py>); [thin_lock.py:118-123](<F70/thin_lock.py>) |
| Grandpa: moustache tip not covered | The moustache zone is limited to 3 mm around the texture moustache, z < 112, a column-wise top limit, and T5 relief > 0.3 mm. Thin drooping tips have low relief and are steep from the front. Tips beyond x −68..−52 / z 101.5..107 are outside the decal window | [face_geo.py:312-327](<F70/face_geo.py>); [feature_args.txt](<F70/views/feature_args.txt>) |
| Grandpa: lower lip | Grandpa has no `MOUTHBOX` (keys 1-5 only) and no smile line ("the moustache covers his mouth"). Below the moustache, the lip keeps texture-derived design colour | [mouth_geo.py:13-15](<F70/mouth_geo.py>); [SESSION_LOG.md:80](<FIG/SESSION_LOG.md>) |
| Grandma: lens-corner black blob | The lash closing (`bclose 0.6`, fill holes) is confined to the lens, so at a lens corner it can fill the gap between lash and rim. thin_lock's "chunky" rule paints any face inside the drawn frame with cone < 3 mm, ≤ 2 mm behind the front | [face_geo.py:333-339](<F70/face_geo.py>); [thin_lock.py:113-117](<F70/thin_lock.py>) |
| Grandma: nose-side rims | Two "nose is not frame" rules: face_geo trims below the bridge beyond 1.5 mm of a lens; thin_lock drops `nosef` faces. Rims fused into the nose also test low relief (T25 < 0.45 mm) | [face_geo.py:253-262](<F70/face_geo.py>); [thin_lock.py:71-86](<F70/thin_lock.py>) |
| Grandma: thin, broken smile line | The line is 0.45 mm. Columns more than 0.25 mm off the median path are dropped, and only the largest component is kept. Her mouth box lies outside every decal window, so the line is voted onto 0.28-0.55 mm triangles (≥ 3 px, ≥ 50 %) | [mouth_geo.py:16, 68-86](<F70/mouth_geo.py>); [whole_model.py:46](<F70/whole_model.py>); [feature_args.txt](<F70/views/feature_args.txt>) |
| Grandma: white hair tips at the neck | Hair tips behind and below the head are not in the front design. The person split had given them to dad (fixed only for "texture-dark" faces, 72 mm²). White is allowed for grandma, so the islands rule ignores it | [fix_gm_hairtips.py](<F70/fix_gm_hairtips.py>); [SESSION_LOG.md:142-144](<FIG/SESSION_LOG.md>); [islands.py:44-63](<F70/islands.py>) |
| Boy: jagged fringe with skin gaps | The notch fill closes only gaps < 3.2 mm (1.6 mm radius). The log says the sculpted bays are wider than 3 mm. The snap uses Laplacian creases of front depth, but a fringe edge is an occlusion step, not a crease. No decal window covers the fringe | [face_geo.py:185-189, 401](<F70/face_geo.py>); [SESSION_LOG.md:99](<FIG/SESSION_LOG.md>) |
| Boy: lash blob under the frame top rim | For spec wearers the lash lives inside the lens. The drawn lash plus a 0.6 mm closing and hole fill can fill the strip between the lash and the top rim | [face_geo.py:333-340](<F70/face_geo.py>) |
| Mom's hand on the boy: white specks | The hand faces belong to mom, but sit in the boy's window. `islands` counts a window only for its own person, so mom's hand is outside every island pass. White is allowed for mom, and the contour-split reset restores her own (texture) white | [islands.py:31-33, 62-63](<F70/islands.py>); [whole_model.py:53-55](<F70/whole_model.py>) |
| Mom: brow gaps | Brow = relief pieces with T25 > 0.25 mm near the texture brow, opened at 0.15 mm, closed at only 0.3 mm. Sculpted strand gaps wider than about 0.6 mm stay open. Growth to the base is limited to 0.5 mm | [face_geo.py:286-304](<F70/face_geo.py>) |
| Mom: jagged teeth scallops | The teeth top is the per-column top of the texture teeth (inherits texture raggedness). Growth stops at any B15 > 0.2 crease, including grooves between the sculpted teeth, which scallops the bottom | [mouth_geo.py:36-46](<F70/mouth_geo.py>) |
| Mom: hair tip leaking white on her shirt | Hair below the head window has only labels. `planecut` assigns stripe colours by z band to every red or white face of mom (hair tips included), not by part | [planecut.py:97-104](<F70/planecut.py>); [face_geo.py:39-40](<F70/face_geo.py>) (mom's window z ≥ 88) |
| Dad: light line under the brow edges | The brow's lower wall faces down and away from the front camera. `project_design` refuses boundary pixels (needs 0.2 mm uniform) and faces > 1 mm behind the seen surface. So underside faces keep skin or texture | [project_design.py:37-52](<F70/project_design.py>); [face_geo.py:303](<F70/face_geo.py>) |
| Dad: teeth white drip | Teeth grow up to 1.2 mm down wherever the sculpted gap is shallow (B15 < 0.2). The 0.25 mm opening removes only drips narrower than 0.5 mm | [mouth_geo.py:43-46](<F70/mouth_geo.py>) |

### Inferences
- **Why 6+ rounds.** Each round's circled items were mostly a new instance of the same structural gap: a surface the front map does not decide, or a feature too thin for the base mesh outside a decal window. Each was fixed by a local rule with new constants, which produced the next set of edge cases (the 7th list repeats brows, teeth, frames, hairline and moustache from rounds 5-6). This matches the playbook's own warning that every fix pass "needs its own threshold" and Gemini's note about "seams between fixes".
- **What differs from the jobs that worked:**
  - The cap bust and army round 2 had one or two large faces seen straight on, with all features inside decal windows.
  - Gemini decides per part in 3-D (region defaults → scopes → locks), never per front pixel.
  - Family 70th has 6 small heads at different depths and turns, one shared front camera, and hair, collars and hands that reach out of the face windows.
- **Where the chain contradicts the house's own lessons:**
  - Locks are not last (Codex PLAYBOOK:238).
  - Cuts are chained (playbook 129).
  - Turned heads are not designed in the face frame ([MEM/printed-eye-construction.md:26](<MEM/printed-eye-construction.md>)). I could not confirm the head turn angles here.
  - Gemini's lesson to extend fine subdivision through the moustache and mouth is not applied ([METHOD.md:132](<CF/neon works/g_hiker/METHOD.md>)); grandma, girl and boy mouths are outside the decal windows.
  - The family #00025 curl-protrusion rule was not ported.
- **A likely better architecture, from the house's own evidence:**
  1. Decide labels on the mesh in 3-D per semantic part (hair, brow, moustache, frame, teeth, garment), with hard locks for the parts geometry can define.
  2. Run a crease-aware graph cut on the mesh for the rest. The parallel session's `crease_cut.py` E1 is exactly this.
  3. Paint every face feature (smile lines included) by decal at design resolution in windows that cover the whole face.
  4. Apply locks last and rebuild once.
  5. Score with `leak_score.py` before the owner sees it.
  
  For scale-bound features (0.45 mm lines, 1-2 triangle brows), either print heads separately at a larger scale or agree up front that faces are suggestion-level, as the family 70th README already says.
- **Three agents in parallel** (Claude, Gemini, Codex) produced three diverging colourings the same afternoon, and Codex patched on top of ours. That split effort and gave the owner three things to review.

### Gaps
- None of the mechanisms above was confirmed by re-rendering the current `whole/final_cut.npz` at the circled spots. Each mapping is a code-level hypothesis, and some (lens-corner blob, hinge fleck) could have more than one cause.
- I did not measure each head's yaw or roll, so I cannot say how much front-view foreshortening adds to the defects.
- No objective leak count exists before `leak_score.py` (20:03, 12-01), so rounds cannot be compared numerically.
- Owner reactions to Gemini's family 70th v1 and to Codex's family 70th files are not recorded anywhere I could find.
- SESSION_LOG times (e.g. "21:00 colour leaks fixed") do not line up with commit times (`f3ac5cc` 15:44 for the same work). The round order is clear; the clock times are not.
