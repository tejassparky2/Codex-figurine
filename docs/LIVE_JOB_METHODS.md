# Live job methods — family 70th (`projects/family_70th_birthday/color/`)

Written 2026-12-01 for the executor. Three open problems, each with ranked methods and how to run them with
the tools already in the job folder. Nothing here was run on the 6.3 M-face model (the machine was busy and
the folder is read-only for this study); every method is a proposal built from reading the code, and each
one names the measurement that proves or kills it. Add each trial as a row in `experiments/LOG.md`.

Facts used below, with their source:
- Chain order and timing: `run_chain.sh`; `chain.log` (22:24 run: 8 min 42 s; `crease_cut` 88 s of it; SAM
  about 5 s per target; `quick_view` 5.7 s).
- Lens code: `lens_clear.py` (front-ray lens clearing, `frame_depth_check`, `frame_object` min-cut; the
  `VOLUME` and `BEHIND` branches are switched off).
- Locks in the cut: `crease_cut.py` L57-129.
- The last logged score is NOT the 19 islands of E13. `chain.log` ends with TOTAL 1274 face islands
  (9.08 mm2), 1890 body islands, ragged 57.8, with dad 473 and mom 432 (neither wears glasses). The "12" quoted
  for visibility-limited locks was not found in any log. Re-run `leak_score.py` on the current
  `whole/final_cut.npz` and log it before trying anything below, so the starting point is known.
- Disk: C: had 4.3 GB free at 23:50. Each full-model `.npz` is 209 MB (`whole/`).

---

## Problem 1: thin black lines on the cheek just inside the grandparents' lenses

### Step 0 (10 minutes, do this first): find out which of five things the line is
The fix differs for each, and round 6 already showed one such "line" was shading, not paint
(SESSION_LOG.md round 6, `QV_MAGENTA_BLACK`).

1. Render the spot from the angles where the owner sees it, with black paint shown magenta:
   ```sh
   QV_MAGENTA_BLACK=1 ~/.venvs/e3d/Scripts/python.exe quick_view.py whole/final_cut.npz \
     --view gm_lens_l -20 -42 -4 101 115 --view gm_lens_r 20 -42 -4 101 115 \
     --view gp_lens_l -20 -90 -40 110 124 --view gp_lens_r 20 -90 -40 110 124
   ```
   No magenta on the line = it is shading in the rim/cheek gap (class E below).
2. If it is paint, pick 3-4 pixels on each line: `python pick.py whole/final_cut.npz <angle> <x0> <x1> <z0> <z1> <px> <py> ...`
   and for each returned face id print five numbers (a 30-line throwaway script; all the pieces exist):
   - `in_obj`: is the face in `views/frame_object_<name>.npy` (written by `lens_clear.frame_object`)?
   - `thick`: `thin_lock.cone_thickness` at that face (mm).
   - `front_vis`: is it the first hit of a front ray (`abs(c.y - yhit) < 0.15`, as in `lens_clear`)?
   - `depth`: how far behind the nearest rim front it lies (the `Y - front` of `frame_depth_check`).
   - `locked`: was it locked in `crease_cut` (re-create the `lock` mask), and which chain step last changed it
     (diff `l` between the step outputs; see Problem 3 for keeping per-step labels cheaply).
3. Classify:

| Class | Signature | What it is | Fix |
|---|---|---|---|
| A | `in_obj` no, `thick` > 3 mm, `front_vis` no | cheek under the rim, hidden from the front | Method 1 |
| B | `in_obj` yes, `thick` > 3 mm | the frame object leaked onto the cheek through the fused spot | Method 1 (thickness unary) |
| C | `in_obj` no, `front_vis` yes, `locked` yes | design frame drawn wider than the real rim, then locked | Method 2 |
| D | `in_obj` yes, `thick` < 1.8 mm | the rim's own inner wall, correctly black, seen through the lens at an angle | Method 4 (owner choice) |
| E | no magenta | shading | Method 5 |

### Method 1 (recommended): make thickness the frame/cheek evidence, in every direction, and forbid frame colour off the object
Why it should work: the front camera cannot see the cheek under a rim that floats 3-6 mm in front of it, so
`frame_object` leaves those faces unseeded and they are decided by a weak prior (`PRIOR = 0.05`) that favours
their CURRENT colour. Thickness does not need a camera. A rim is a wire: the cone test exits within about
1.5 x its diameter. The cheek is skin over a skull: the cone test runs 10 mm or more. `thin_lock.py` already
has the test (9 rays, embree), and shape diameter is the standard signal for separating thin parts (CGAL
`segment_from_sdf_values`; SAMesh feeds SDF renders to SAM for the same reason).

Change in `lens_clear.frame_object` (three edits):
1. Compute `t = cone_thickness(scene, c[ids], nrm[ids])` for the box faces only (a few hundred thousand faces,
   seconds). Cache it to `views/thick_<name>.npy`; it depends on geometry only.
2. Replace the weak colour prior with a thickness unary for faces the front camera does not seed:
   ```python
   T_RIM, T_FACE = 1.8, 3.5          # mm; measure once: print the histogram of t on seed_f and on seed_n faces
   w_t = area[ids] * 4.0
   src = np.where(seed_f[ids], 1e6, np.where(t < T_RIM, w_t, 0.0))      # thin -> frame
   snk = np.where(seed_n[ids], 1e6, np.where(t > T_FACE, w_t, 0.0))     # thick -> face
   ```
   Between the two thresholds the crease-weighted cut decides, which is where the rim is fused to the face.
   Set `T_RIM`/`T_FACE` from the two histograms (they should be two separate humps; if they overlap, report
   that and go to Method 3).
3. Release rule: drop the `& ~vis` term for class-A faces. Every face in the box that is NOT in the frame
   object, is frame-coloured, is thick (`t > T_FACE`) and is not a locked eye/brow/lash design face takes its
   neighbours' colour. Keep the "near the frame" limit for black frames so brows and lashes are untouched.

Then make the decision stick. In `crease_cut.py`, after the frame lock (L86-101), add object exclusivity: for a
person with glasses, inside the glasses box, a face that is not in `frame_object_<name>.npy` and not a locked
design face gets infinite data cost for the frame colour **when that colour is not otherwise owned there**
(light blue for the boy: forbid outright; black for the grandparents: forbid only where `t > T_FACE` and the
face is outside the dilated brow/lash/eye design). Today the cut locks frame pieces but nothing stops frame
colour from surviving, or flowing back, next to them.

Measure: (a) the Step 0 renders, magenta gone at -20 and +20 deg; (b) `frame object` area printed by
`lens_clear` should stay within a few mm2 of the current value (rims complete); (c) `leak_score.py`
`frame_skin` idea in reverse, a new counter "frame colour on thick faces in the glasses box, mm2", target 0.
Risk: hinge blocks and temples are thick where they merge into the head; they are outside `RIM_MM = 1.6` of
the lens openings, so limit the release rule to that rim zone and leave hinges to the existing locks.

### Method 2: stop locking design pixels that see the cheek (class C)
`frame_depth_check` already finds design-frame pixels whose front ray lands more than `DEPTH_MM = 1.5` behind
the nearest rim front. Two gaps: it runs in `lens_clear`, but `crease_cut` then re-locks "frame faces hit
first by front rays on the designed frame" (`fvis`, L76-91) from the same too-wide design; and it tests depth
only. Fix: in `crease_cut`, build `fvis` from design pixels MINUS the `cheek` mask of `frame_depth_check`
(return it from that function and save `views/frame_cheek_<name>.npy`), and add the thickness test
(`t > T_FACE` is never locked as frame). Better still, shrink the design at its source: in `face_geo` trim the
frame class by the same depth test so `views/face_cls.npy` is right for every later step.
Measure: `design lock` and frame-lock face counts printed by `crease_cut` drop by the cheek area that
`frame_depth_check` reports; magenta render clean from the front and at 20 deg.

### Method 3: occlusion test from the cheek side (use if thickness histograms overlap)
For each frame-coloured face in the rim zone, cast a short fan of rays from its centroid along its outward
normal and at 30 deg around it, max length 8 mm. A face on the cheek under a rim is covered: most rays hit
frame-object faces within 3-6 mm. A face on the rim itself looks out at free space, or at the cheek (a
non-frame face). Rule: frame-coloured, not in the frame object, more than half the fan blocked by frame-object
faces = cheek under the rim; release to neighbours. Costs one embree call on a few thousand faces. This is the
many-direction version of the switched-off `BEHIND` branch, which looked only along the front axis.
A cheaper cousin: Euclidean vs geodesic distance. A cheek face is within 3-6 mm of rim seeds in a straight
line but far along the surface (the path runs out to the fused spot and back); scipy `dijkstra` with a limit,
as `lens_clear` already does for the thin-line opening.

### Method 4: if the line is the rim's inner wall (class D), it is a design choice, not a leak
A U-shaped rim that stands 3-6 mm proud has a tall inner wall. Seen through the lens at 20 deg it reads as a
dark band beside the rim. Options to show the owner side by side in two `quick_view` renders (takes minutes):
- (a) keep it: walls are frame colour all the way to the crease (true to a real frame);
- (b) wall rule: frame colour only on faces whose normal is within about 60 deg of the front axis or that
  face outward; the INNER wall (normal pointing toward the lens centre and back) below `TOL_MM` of the front
  face takes skin. The rim then reads thin from every angle. Print check: the wall is then a skin/black
  boundary 0.3-0.5 mm from the front edge, so confirm in a check slice that black still gets one full
  0.4 mm line on the rim front.
Do not decide this silently; it changes how the glasses look.

### Method 5: shading (class E)
The check renderer uses a key/fill/rim light and screen-space normals (`quick_view.py` header), so a 3-6 mm
gap behind a rim is dark. For colour checks add an unlit mode (pure label colour, no lighting) and judge
leaks only there. For customer renders (Cycles) add a front fill so the gap is not black, per rule 7.2 in
`docs/RULES.md`.

### Things not to retry here
Single-ray frame lock, the raised-ring test, "chunky parts within 0.5 mm", the family-00025 halo rule
(SESSION_LOG.md), the `VOLUME` branch (painted the boy's cheek blue, R18 comment in `lens_clear.py`), and
widening SAM additions past 0.6 mm (E12).

---

## Problem 2: an object-level leak check

Today's `leak_score.py` counts islands under 1.5 mm2, colours a person does not own, and raggedness. A whole
region in the wrong (but owned) colour scores clean: grandpa's brown back-of-head, a white sleeve that should
be skin, a missing rim. It also skips every component that touches an eye box (`ce` mask), which Codex's audit
noted (`codex-results/family-70th-birthday/Color-Workflow-Audit.md`). Four checks close the gap. All run on
labels and cached buffers; none needs a new model.

### Check A (strongest, half a day): an object manifest with expected facts
Write `objects.json` once per job: one row per object the customer would name.
```json
{"person": "grandpa", "object": "glasses", "colour": "black", "parts": 1, "area_mm2": [55, 95],
 "must_touch": ["skin"], "must_not_touch": ["white"], "box": "BOX[0]", "pair": null}
{"person": "grandpa", "object": "brow", "colour": "black", "parts": 2, "area_mm2": [3, 9], "pair": "LR"}
{"person": "grandpa", "object": "hair", "colour": "silver", "parts": 1, "covers_back_of_head": true}
{"person": "dad", "object": "teeth", "colour": "white", "parts": 1, "area_mm2": [6, 14]}
{"person": "mom", "object": "top", "colour": "white+red", "stripes": 9}
```
Fill the area ranges from the first good build (plus or minus 20 %), not by hand. `object_score.py` then
reports, per object:
- **count**: connected components of that colour for that person inside the object's zone that are larger
  than 1.5 mm2, against `parts`. Two components where one is expected = a split rim or a second patch. Zero =
  the object is missing (the boy's lost top rim would have been caught).
- **area**: inside the range or not. A wrongly coloured whole region moves an area by far more than 20 %.
- **adjacency**: which colours share a boundary with the object, by boundary length in mm (the same face
  adjacency `leak_score` builds). `must_not_touch` violated = e.g. frame touching hair, teeth touching black.
- **pairs**: left/right ratio of area and of vertical extent for eyes, lenses, brows (0.8-1.25 passes).
- **coverage**: for hair, skin and each garment, the share of that object's zone that has its colour, split
  into front-visible and hidden faces. Hidden faces in another colour are the "texture left on undersides"
  defect, listed with their area and a 3D point for `spots.sh`.

### Check B (one hour): compare with the approved art, per person and per class
`labels_art.npy` (art transfer per base face) already exists. Render two orthographic front label maps at
20 px/mm with the face-ID buffer, one from `labels_art`, one from the current labels, and report per person
and colour: mask IoU, and Boundary IoU with a 0.5 mm band (Cheng et al. 2021: mask IoU under-penalises
boundary errors on large regions; boundary IoU fixes that). Low IoU on a large class = whole-region error.
Cheap: numpy plus `cv2.dilate`, milliseconds per view. Limits: front only (EXP-090: side agreement is only
48-61 %), and the designed eyes/teeth differ from the art on purpose, so mask the design windows out.

### Check C (one hour): owner circles as fixtures, checked on the exported file
Use Codex's `codex works/family-70th-birthday/work/material_gate.py` as it is:
`material_gate.py model.3mf --mesh final_cut.npz --views <dir> --checks checks.json --owner person.npy --report out.json`.
Each fixture is `[x, y, material, radius]` in a cached view, mapped to triangle ids, and the 3MF is read back
with triangle identity checked. Every circle the owner has ever drawn on this job goes into `checks.json`
(rounds 6-11: curl, hinge, moustache, lens, neck, fringe, mom's face, dad's brow and teeth; the list in
`spots.sh`). Keep solver inputs (`corrections.json`) and check points in separate files, as Codex does, so a
correction cannot make its own test pass by construction. Exit code 2 = do not send.

### Check D (30 minutes): symmetry and multi-view component counts
Render 16 unlit label views (8 around, 4 from above 35 deg, 4 from below 25 deg; Gemini's audit layout,
`CF neon works/pipeline/audit_and_export.py`) and count connected components per colour per person per view
with `cv2.connectedComponentsWithStats`. A count that jumps between neighbouring views marks a region visible
only from an angle, exactly the lens-line class. Report the view and pixel so `pick.py` can turn it into a
face.

### One number for the log
`object_fail` = objects failing count, area, adjacency or pair + fixtures failing. Send a round only when
`object_fail` is 0 or every remaining item is listed for the owner with a render. Keep `leak_score` as the
second number.

---

## Problem 3: faster rebuilds (6.3 M faces, about 8 min 40 s, RAM pressure)

Where the time goes (reading `run_chain.sh` and the scripts; only `crease_cut` and SAM print timings, so
first add `time` in front of each line of `run_chain.sh` for one run and log the table):
- 13 steps each `np.load` a 209 MB `.npz`, rebuild normals, areas and face adjacency (7.5 M edges), often
  rebuild an embree scene, then `np.savez` 209 MB again. `grep` counts: 4-9 load/save/adjacency/scene calls
  per script.
- Geometry only changes in `whole_model` (contour split + decal) and `planecut`. Every later step changes
  labels only, yet rewrites vertices and faces.

Ranked by saving per hour of work:

| # | Change | Expected saving | How |
|---|---|---|---|
| 1 | **Run only what changed.** Most rounds touch corrections, the lens rule or one face. | 8.7 min -> under 1.5 min for those rounds | Add `FROM=<step>` to `run_chain.sh` (a `case` that skips earlier lines). Needs item 2 so the earlier outputs still exist. |
| 2 | **Freeze geometry once, pass labels only.** | Removes about 11 x 209 MB of writes and reads per run; frees disk | Move `planecut` before the split inside `whole_model` (plane cuts belong before contour split anyway: Gemini's rule, CF g_hiker METHOD step 7). After that, `whole/geom.npz` (v as float32, f as int32, parent) is written once and each step writes `whole/l_<step>.npy` (uint8, 6 MB). Keeping all 10 label files costs 60 MB instead of deleting 209 MB files to survive. It also gives the per-step label diffs that Problem 1 Step 0 needs. |
| 3 | **Cache what depends on geometry only**, keyed by the hash of `geom.npz`. | Tens of seconds per step that uses them | `cache/adj.npz` (fa, fb, edge verts, edge length, dihedral, concave flag), `cache/face.npz` (normals, areas, centroids as float32), `cache/person.npy`, `cache/thick_<box>.npy`, front face-ID buffers. Open with `np.load(..., mmap_mode="r")` so RAM is shared, not copied. |
| 4 | **Cut only where a boundary can move.** | `crease_cut` 88 s -> an estimated 10-20 s | Build the graph only for faces within N rings (about 1.5 mm) of a label boundary or a speck; all other faces are fixed and act as terminals for their neighbours. This is the banded graph cut (Lombaert et al. 2005). Thin features must stay hard-locked, as they are now, because banded cuts can lose thin structures. Verify once: full cut vs banded cut labels differ on fewer than 0.01 % of faces. |
| 5 | **Work on heads, not the family.** | Face rounds touch about 10 % of the faces | For face-only rounds, extract each person's head window (`WIN` plus 3 mm) as a sub-mesh with an index map, run `thin_lock` -> SAM -> `lens_clear` -> banded cut on it, write labels back by index. `quick_view --view` already renders only that box. |
| 6 | **One embree scene per run.** | One BVH build instead of about 5 | Merge `thin_lock`, `lens_clear` and the lock construction of `crease_cut` into one process (`python -c "import thin_lock, lens_clear, ..."`, or a small `face_objects.py` driver) so the scene is built once; embreex cannot save a BVH. Build it on the head sub-mesh (item 5) and it is small anyway. |
| 7 | **SAM only when its inputs changed.** | About 30-40 s incl. model load | Skip `sam_lift.py` unless the geometry hash or the frame/teeth prompt zones changed; the votes in `views/sam_*.npz` stay valid across label-only rounds. |
| 8 | **Corrections-only loop.** | A circle fix in about 1 minute | `corrections.py` + `leak_score.py` + `spots.sh` on the last `l_crease.npy`; no chain. |

RAM habits that matter at 6.3 M faces (each line is about 150-300 MB saved):
- `np.asarray(z["v"], float)` makes a float64 copy; keep float32 and int32 except inside the exact cut code.
- Do not hold `V[F]` (6.3 M x 3 x 3 floats) longer than the one line that needs it; `TriangleMesh(scene, V[F])`
  can take it and drop it.
- `connected_components` on the full face graph: reuse the cached adjacency; build the sparse matrix once.
- Send embree rays in chunks of 1-2 M.
- Never run two chains at once (two agents, or a chain plus Cycles); check for orphan python processes first
  (MEM/taskstop-leaves-children-windows).

Not worth doing now: decimating for the colour decision (EXP-066: colour needs the full mesh; a proxy with
nearest-face transfer also risks picking the surface behind a thin shell), a GPU graph cut, PartField (no
published VRAM figure; unlikely to fit 4 GB at this size).

---

## Order of work suggested for the next round
1. Log the current `leak_score` (2 min).
2. Problem 3 items 1, 2 and 8 (about 1 hour): every later experiment then costs 1-2 minutes instead of 9.
3. Problem 1 Step 0, then Method 1 or 2 by class (1-2 hours).
4. Problem 2 Check C with all past circles, then Check A (half a day). Send the round only with
   `object_fail` = 0 and the lens views attached at 0 and plus/minus 20 deg.
