# Workflow V2 — design (Phase 1, for owner approval)

Written 2026-12-01 as a design. **Status 2026-12-02: most of Phase 2 is built; see section 10 "Measured" and
`pipeline/README.md`. The one colour cut (step 9) is not.** The text below is the original design: Commands in section 5 are the PROPOSED interface; scripts that
already exist are named with their real paths. Rules are in `docs/RULES.md`; methods for the open family 70th
problems are in `docs/LIVE_JOB_METHODS.md`.

Goal: take an owner-approved render to a leak-free, print-ready Snapmaker U1 file in 1-2 owner review rounds,
for every product, with one shared set of tools instead of a new folder of scripts per job.

Abbreviations: `P` = `projects\`, `CF` = `C:\Users\tejas\Documents\Codex-figurine`, `MEM` = the memory folder,
`EXP-n` = `docs/auto_coloring.md`.

---

## 1. Root causes, with evidence

| # | Root cause | Evidence |
|---|---|---|
| 1 | **No stable pipeline.** Every job rebuilds labels and faces with model-specific numbers. | 414 `.py` files under `projects\`, 51 of them in family 70th. The 47 scripts in `P/family_70th_birthday/color/` hold 4,650 numeric literals, 805 of them decimals (counted with `tokenize`, 2026-12-01). Gemini's scripts are the same: `02_color_g_couples.py` about 1,551 literals, `02_color_g_hiker.py` about 1,084 (`CF neon works/`). |
| 2 | **Wrong unit of decision.** Colour is decided per front-view pixel from a shadowed texture, then patched in 3D. Hidden faces keep texture colour; pass order changes the result. | `research_notes/Leak free figurine colouring methods/internal_audit.md` (one 40 px/mm front design, four patch passes, about 523 constants). `run_chain.sh` has 13 ordered steps; experiment E4 vs E5 differ only in order (445 vs 49 face islands, `color/experiments/LOG.md`). `crease_cut.py` docstring: "walls, undersides and curls that the front camera does not see kept texture colours". |
| 3 | **The owner is the leak detector.** | `leak_score.py` counts islands under 1.5 mm2, unowned colours and raggedness only, and skips components touching an eye box. Circles are kept as view boxes in `spots.sh` but nothing replays them as pass/fail. Codex-figurine has no regression suite (`CF neon works/AUDIT.md` pillar 5); its `approved_match` gate has 0 real-job passes (scoreboard ledger: FAIL and CANNOT_JUDGE). |
| 4 | **Feasibility is checked too late.** | Family 70th: the girl has "NO plan in any orientation" and grandma needs 5-7 pauses, found after colouring (SESSION_LOG.md 16:30, 18:00). Hiker: 5 colours at one height at any tilt over about 5 deg, found after slicing (MEM/print-tilt-face-up). Face scale named as a limit only after two rejected models (MEM/figurine-faces-need-scale). Army couple: 0.61 mm eye openings (P/couple_army_doctor/README.md). |
| 5 | **Rules are scattered and contradict each other.** | 13 contradictions settled in `docs/RULES.md` section 9, e.g. seven iris ratios, four pause margins, three skin hexes, a skill file that still calls colorgroup the default. `docs/JOB_SPEC_TEMPLATE.md` exists but no job has a `SPEC.md`. |
| 6 | **Three agents colour the same job; tools are copied, not shared.** | Family 70th coloured by Claude, Gemini (`CF neon works/family_70th_birthday`) and Codex (`codex works/family-70th-birthday`) on the same day. `prep_glb.py` 18 copies, `repair.py` 22 (5 diverged), `orient.py` 19, base kit 4 diverged copies, `strip.py` 5 different copies, 12 ad-hoc paint_color writers that bypass `mesh3mf`. `projects/` is gitignored; all of `neon works/` is untracked. |
| 7 | **Verification stops short of the printer.** | 23 of 34 job READMEs carry a "not sliced / not opened in a slicer" statement; positive slicing or printing evidence in 5 jobs. The selftests (25 + 17 + P2) cover none of `meshops`, `mode_filter`, `decal_refine`, `art_transfer`, `export_paint` end to end on a real chain. `render_3mf.py` renders only the first mesh. Family #00025 was "printed twice at a loss" (SESSION_LOG.md). |

What the record says works (keep and build on):

| Method | Measured result | Source |
|---|---|---|
| Designed 2-D face at 80 px/mm + `decal_refine` | The only job approved on its first colour pass | P/cap_bust/README.md |
| 3D crease-aware graph cut with locks | Face islands 258 -> 45; with SAM and ordered locks 19 | `color/experiments/LOG.md` E1, E13 |
| SAM 2.1 multi-view lifting for frames and teeth | About 5 s per target on the RTX 3050 | `chain.log`; `sam_lift.py` |
| Geometric locks (cone thickness; prominence above a fitted surface) | "the biggest win" on glasses; stethoscope, laces, buckles | CF PLAYBOOK L99-114; CF g_hiker METHOD step 5 |
| Art transfer by DIS optical flow | 92.1 % front agreement; sides only 48-61 % | EXP-095, EXP-090 |
| Plane cuts before contour split, pause gaps by construction | Gaps 0.90-2.01 mm, no hand-paint on the hiker | CF `neon works/g_hiker/out/print-notes.txt` |
| One rebuild + `%.6f` writer; full mesh for colour | No micro-edge non-manifolds; no colour loss | EXP-094, EXP-066 |
| CLI slice + `verify_gcode.py` | 98.9 % of outer wall on the right tool, pause plan confirmed | EXP-094 |
| Read-back gate on the exported 3MF with separate check points | 232 spots, 0 mismatches after repair | `codex works/family-70th-birthday/work/material_gate.py` |

One more finding that shapes the design: fast approval tracks **face size and subject count**, not any one
algorithm (internal audit Q1). So the workflow must say "this face is too small" before colouring starts.

---

## 2. Design principles

1. **Numbers live in data.** One `JOB.yaml` per job. Anything that can be measured from the mesh is measured
   and written to `JOB.lock.yaml` by the tools; a human types only what cannot be measured (style, palette,
   names, text). Scripts under `scripts/` contain no model coordinates.
2. **Decide each region once, by object.** An object is something the customer would name: skin, hair, shirt,
   glasses, left eye. Each object gets its colour from the best evidence for its kind, all evidence goes into
   ONE 3D graph cut, and nothing repaints after it except owner corrections.
3. **Feasibility before colouring.** Slots per part, the pause plan at the tilt, minimum widths and face
   scale are computed from a rough colouring and shown to the owner as the first review.
4. **Measure objects, not specks.** The gate knows which objects must exist, how many pieces, how big, what
   they touch. Owner circles become fixtures that every later build must pass.
5. **Verify the exported file, up to G-code.** Checks read the 3MF back; a CLI slice is part of every
   delivery.
6. **One owner agent per job, one shared toolbox in git.**

---

## 3. The target workflow

```
S0 intake -> S1 art check -> [owner approves art + spec] -> S2 3D (paid, approved) -> S3 mesh intake + measure
-> S4 feasibility  [REVIEW 0: plan sheet]  -> S5 colour by object -> S6 measure -> S7 parts + base + export
-> S8 gate + report [REVIEW 1: contact sheet] -> corrections -> S6-S8 again [REVIEW 2: final]
```

### S0. Intake: `JOB.yaml`
One file, written by `fig init` from the approved image and a few answers. It replaces
`docs/JOB_SPEC_TEMPLATE.md` (never used) and Gemini's `job.json` (whose anchors and `head_z_bounds` are still
hand-typed millimetres, `CF neon works/family_70th_birthday/job_v4.json`).

```yaml
job: family-70th                 # job id only; no customer names in git
product: figure_group            # figure | couple | figure_group | bust | idol | cake_topper | base | keychain | clock
style: pixar                     # pixar | semi_real | statue   (ask the owner if unknown)
height_mm: 150
approved: approved/family70_nobase_v1.png
back_art: null                   # optional colour reference only
printer: {heads: 4, nozzle: 0.4, layer: 0.2, tilt_deg: -34.5, allow_upright: true}
palette:                         # shelf spools only; names from MEM/filament-stock
  skin: {spool: Apricot, slicer_hex: "#E6BAA8", preview_hex: "#DEA485"}
  black: {spool: Black, slicer_hex: "#0E0E10"}
people:
  - id: grandpa
    objects:
      skin: skin
      hair: silver               # one solid colour
      brows: black
      moustache: silver
      glasses: {colour: black, kind: full_rim}
      eyes: {style: pixar}       # sizes come from RULES 4.9 and the measured opening
      mouth: {teeth: false}
      garments:
        - {name: shirt, colour: lblue, evidence: art}
        - {name: trousers, colour: black, evidence: art, top_edge: plane}
      details:
        - {name: buttons, colour: black, lock: prominence}
base: {text: ["HAPPY 70TH BIRTHDAY MAA!"], heart: false}
decisions: []                    # dated owner rulings for this job
corrections: corrections.json    # owner circles -> fixes
fixtures: fixtures.json          # owner circles -> tests (kept apart from corrections)
```

`JOB.lock.yaml` is written by the tools and never typed: person segmentation ids, head frames (origin, eye
axis, face normal), eye corners and opening heights, mouth corners, glasses boxes, rim thickness, hem and
stripe plane heights, sole plane, mesh hash, and the sizes derived from the rules (iris radius = 0.52 x measured
opening, etc.). A human override goes in `JOB.yaml` under `overrides:` with a reason; the count of overrides is
a metric (section 7).

### S1. Art check (free)
`docs/ART_CHECKLIST.md`, made into a checked form inside `fig art-check`: style reference attached, plain
clothes, solid hair, 5 fingers, nothing cropped, dots removed, views allowed for this product (RULES 3).
New: the colour count per person is read from the art and compared with 4 heads here, so "the girl has five
colours at eye height" is known before any credit is spent. Output: the spec summary the owner approves
together with the art.

### S2. 3D generation (paid; unchanged gate)
Owner approves the spend; task id saved first; Tripo Studio in Chrome. Unchanged, except that `fig` refuses to
go on without `approved/` and a recorded task id.

### S3. Mesh intake and measurement (free, automatic)
- `scripts/glb_check.py` (exists): weld, open edges, bodies, 4-side strip, clay close-ups. Replaces the 18-22
  copies of `prep_glb/repair/orient`.
- New `fig measure`, writing `JOB.lock.yaml` and a cache folder keyed by mesh hash:
  - geometry cache: adjacency, edge length, dihedral, concave flag, normals, areas, centroids (float32, memory-mapped);
  - thickness per face (the cone test of `thin_network_lock.py` / `thin_lock.py`, embree);
  - 16 face-ID view buffers (moderngl, as `quick_view.py` does) for visibility and for lifting;
  - people: separate bodies first, then the geometric graph cut of `segment_people.py`, seeded from head
    detections instead of typed anchors;
  - head frames and landmarks: mediapipe face landmarks on clay + texture renders of each head, taken in the
    FACE frame, lifted to 3D through the face-ID buffer; eye openings then re-traced on the grey sculpt depth
    map (`geom_view.py` method) because the texture misplaces lids (MEM/printed-eye-construction, 2026-11-28);
  - glasses, straps and other thin objects: SAM 2.1 multi-view lifting gated by thickness (section S5b);
  - straight edges: hems and stripes located on the art and snapped to planes.
  - Every measured item is drawn on one "measure sheet" image so a wrong landmark is seen in 10 seconds.
  - Fallback when a detector fails (chibi faces can defeat mediapipe; not yet tested here): click the 6 points
    per face once with `pick.py`; they go to `overrides:`.

### S4. Feasibility, before colouring (REVIEW 0)
Input: a rough colouring (art transfer on visible faces + nearest-object fill; minutes, not polished).
`fig plan` runs existing tools on it and writes `PLAN.md` + one sheet:
- colours per person and per candidate part vs 4 heads;
- `scripts/pause_plan.py` at -34.5 deg, then at 0 deg, per whole model and per person part; colliding colours
  named, with the options the rules allow in their fixed order (split, pauses, re-orient, merge with OK);
- minimum widths: every designed feature size derived from the measured openings (iris, catchlight, lash,
  teeth height, rim width) against the nozzle. Anything under 0.4 mm is listed; an eye opening under about
  0.7 mm triggers the face-scale warning (RULES 3.11, 9.1);
- `scripts/strength_check.py` on thin parts; sole flatness and the plane cut that reaches 80 %;
- the split plan (which seams, where the glue faces are).
The owner answers the open choices ONCE here (for family 70th: the girl's headband or hair option, grandma's
split at the neck). This removes the rounds that were really plan changes.

### S5. Colour, each region decided once
All evidence becomes unary terms or hard locks in a single multi-label cut per person.

**a. Region objects (skin, hair, garments, shoes)**
- Unary on faces visible from the front (and from the back when a back view exists): the approved art,
  registered by DIS optical flow (`scripts/art_transfer.py`, EXP-095), restricted to the person's own colours.
- Unary on other visible faces: de-lit texture evidence, weak, and only among the colours the object list
  allows there (Gemini's "hard spatial scopes", made automatic by the object list).
- Hidden faces (seen by none of the 16 views): no colour evidence at all; the cut fills them from the object
  they are connected to. This is the fix for texture colour on undersides and walls.
- Structural defaults before texture: each garment's zone is seeded from the art regions lifted to 3D, so a
  shadow inside a shirt can only be "shirt".

**b. Thin and raised objects (glasses, straps, jewellery, buttons, laces, garland)**
- Geometry first: thickness (cone test) for wires and rims, prominence above a fitted quadratic for raised
  bands and buttons (CF g_hiker METHOD step 5).
- SAM 2.1 lifting (`sam_lift.py` generalised) proposes the object from 15 views; a face joins the object only
  if SAM votes for it AND its thickness fits the object kind; first-hit face ids only, masks eroded 2-3 px.
- A two-label min-cut (the `frame_object` idea in `lens_clear.py`, with thickness unaries; see
  LIVE_JOB_METHODS Problem 1) gives one closed object. The object is locked to its colour, and that colour is
  forbidden on non-object faces around it. Object exclusivity is the rule that stops frame colour on cheeks.

**c. Designed features (eyes, lash, brows, teeth, moustache edge, flat dots)**
- Drawn as analytic primitives per style in the face frame at 80 px/mm, from the measured landmarks and the
  ratios in `docs/RULES.md` 4.9 / 4.10. One library, `face_primitives`, merged from
  `CF claude works/cap-bust/tools/design.py`, `eyes_pixar.py`, `P/couple_army_doctor/fix_neon/faceframe.py` +
  `eyes_ff.py`, and `mouth_geo.py` (teeth band only; smile lines are banned).
- Brows and moustache follow the SCULPTED relief (top-hat on the depth map, `face_geo.py`), smoothed; the
  drawn shape only guides which relief is the brow.
- Applied with `scripts/decal_refine.py` in tight windows; locked in the cut.

**d. One cut, then one rebuild**
1. Multi-label alpha-expansion on the mesh (`crease_cut.py` generalised): data = the unaries above; smoothness
   = edge length x crease weight (cheap in concave creases, T 12 deg; dear across smooth and convex surface,
   T 30 deg); infinite cost for colours a person does not own and for locked faces. Banded and cached for speed.
2. Plane cuts: hems, stripes, pause clamps (target gap 1.0 mm), soles. Always before the split.
3. `mode_filter` (0.5 mm, 60 %, 3 passes, protect masks) then `contour_split --iter 0 --t-iter 4`
   (`--t-iter 10` on garments), once.
4. `decal_refine` for the designed features.
5. One rebuild, written with `mesh3mf` (`%.6f`).
No patch passes exist in V2. `touchup`, `project_design`, `islands`, `cleanup`, `finalize_labels`, `fix_*`
are not ported: what each one fixed becomes either evidence in step 1 or an object rule. The only edit after
the cut is `corrections.json` (owner circles), and each correction is reviewed after the job: if it shows a
missing rule, the rule goes into the toolbox; the correction is not copied to the next job.

### S6. Measurement
| Check | What it catches | Built from |
|---|---|---|
| `object_score` | A missing, split, oversized or misplaced object; forbidden neighbours; left/right mismatch; hidden faces in a foreign colour | new; design in LIVE_JOB_METHODS Problem 2, expectations generated from `JOB.yaml` objects |
| Art agreement | Whole-region colour errors on the front: per-person, per-class mask IoU and boundary IoU (0.5 mm band) against the art labels | `art_transfer.py` output |
| `leak_score` | Specks, unowned colours, raggedness (kept as the second number) | `color/leak_score.py`, with the eye-box skip removed |
| Fixtures | Every circle the owner ever drew on this job, as point + expected colour, checked on the exported file | `material_gate.py` (Codex), promoted |
| Read-back | Paint in the 3MF equals the labels, triangle for triangle; one object; unique palette | `material_gate.py` + `verify_3mf.py` |
| Print gate | Watertight, bodies, specks under 0.3 mm2, soles, pause plan at tilt, slice, tool per outer wall, pauses present | `print_gate.py --slice`, `verify_gcode.py` |
| Feature print check | Is each designed feature's filament actually extruded where it was drawn (lash, catchlight, teeth)? | new, on top of `verify_gcode.py` |

One preview renderer for every check and every job: `quick_view.py` promoted to `scripts/`, reading the
EXPORTED 3MF (all meshes), with fixed framings:
- unlit label mode for leak checks, soft studio mode for looks;
- hero front, turnaround with one locked lens, 16-view audit, one close-up per head;
- an eye strip: both eyes of each person side by side at the same scale, in the face frame;
- a three-panel face card per person: approved art | finished | as-printed (features under the nozzle width
  removed or thickened as the slicer would), from Gemini's face compare.
Cycles stays for customer images only.

### S7. Parts, base, export
- `fig parts`: `build_parts.py` promoted (shared membranes, parity-relaxed, `fix_pinches`), soles plane-cut,
  each part planned again with `pause_plan.py` at its own orientation.
- `fig base`: one base kit from `scad/figurine_base.scad` + `scad/export_base.py` (UTF-8 Indic text via
  Nirmala UI) and the newest `P/couple_army_doctor/base/build_base.py` (`FLAT_TOP`); text only by default.
- `scripts/export_paint.py` for every part (gap assertion raised to 0.5 mm, RULES 9.3).

### S8. Gate and report
`fig deliver` runs S6 on the exported files and writes `REPORT.md` from the gate JSON, with every field the
owner asked for (RULES 6.2), the tilt and pause heights (as mm at the tilt and as layer numbers), leftover
hand-paint in mm2, which checks ran, and the sentence "CLI-sliced with OrcaSlicer 2.4.2; not opened in
Snapmaker Orca" unless the owner's own G-code was verified. A failing gate cannot produce a report.

### Styles
The stages are the same; only S5c and the expectations differ.
| | Pixar | Semi-realistic | Statue / idol |
|---|---|---|---|
| Eyes | RULES 4.9 primitive | RULES 4.10 primitive, face frame, equalised opening | from flat art regions; no catchlight rule |
| Brows / moustache | solid, sculpt-following | full sculpted shape | art regions |
| Face-scale warning | opening under about 1.5 mm | opening under about 0.7 mm | none |
| Art evidence | strong (flat art) | medium (shaded render; de-light first) | strong (flatten the art, EXP-061) |

### Non-figure products
| Product | Path through the workflow |
|---|---|
| Bust (120 mm) | Full workflow; no person split; flat bottom instead of soles. The cap bust is the reference job. |
| Idol / statue | S0-S8 with `style: statue`; objects come from the flat art's colour regions; no face primitives unless asked; tilak is flat paint or a pause window (P/krishna/README.md). |
| Cake topper | A figure or bust plus a base variant (pick or disc) from the base kit; food-contact note in the report. |
| Name base / plaque | `fig base` only: `JOB.yaml` text -> scad -> 3MF with a text pause or second head; text only. |
| Relief keychain | Never Tripo (EXP-069; about 35 credits wasted on P/manya keychain). Art -> flat colour regions -> relief heights -> `scad/manya_keychain.scad` plate and ring; S6 checks reduce to palette, widths and slice. |
| Clock | `scad/porsche_clock.scad` parameters in `JOB.yaml`; export parts; slice check only. |

---

## 4. Keep, merge, promote, retire

**Keep as the core (already in `scripts/`):** `glb_check`, `meshops`, `mesh3mf`, `paintcodes`, `mode_filter`,
`decal_refine`, `art_transfer`, `export_paint`, `pause_plan`, `print_gate`, `slice_cli`, `verify_gcode`,
`verify_3mf`, `strength_check`, `crease_snap`, `glbread`, `orca_paint_decode`.

**Promote from job folders into `scripts/` (generalised, constants moved to `JOB.yaml`):**
| From | Becomes |
|---|---|
| `P/family_70th_birthday/color/crease_cut.py` | the one colour cut (`colour_cut.py`) |
| `.../sam_lift.py`, `apply_sam.py`; `CF neon works/pipeline/sam2_lift.py`, `auto_job_init.py` | `object_lift.py` (SAM + thickness gate) |
| `.../thin_lock.py`; `CF wedding-u1-skill/coloring/thin_network_lock.py`, `part_lock.py`; neon prominence locks | `geom_locks.py` |
| `.../lens_clear.py` `frame_object` | part of `geom_locks.py` (object min-cut + exclusivity) |
| `.../face_geo.py`, `geom_view.py`, `eyes_pixar.py`, `mouth_geo.py` (teeth); cap-bust `design.py`; army `faceframe.py`, `eyes_ff.py` | `face_measure.py` + `face_primitives.py` |
| `.../segment_people.py`, `build_parts.py`, `planecut.py` | `people.py`, `parts.py`, `planecut.py` |
| `.../quick_view.py`, `pick.py`, `spots.sh`, `leak_score.py`, `corrections.py` | `quick_view.py`, `pick.py`, `leak_score.py`, `corrections.py` |
| `codex works/family-70th-birthday/work/material_gate.py` | `fixture_gate.py` |
| `CF wedding-u1-skill/coloring/contour_split.py` (and `barista/tools/contour_split_nm.py`, `maroon_refine.py`) | one `contour_split.py` in `scripts/` |
| `P/barista/hero.py`, `sheet.py` (called from 8 places) | folded into `quick_view.py` / the Cycles customer renderer |
| base kit (4 copies), `add_text.py`, `scad/` | `base.py` + `scad/` |
| `fix_topology.py`, `weld_round.py` (army `fix_neon`) | `meshops` functions, with tests |

**Merge:** the three contour splits into one; five-plus `decal_refine` copies into `scripts/decal_refine.py`
(already byte-identical on v10, COLOUR_CHAIN.md); 12 ad-hoc 3MF writers into `export_paint.py`; the four skills
into two (`figurine-art`, `figurine-colour`) that only point at `RULES.md` and this file.

**Retire (move to `scripts/legacy/`, keep their selftests running until Phase 2 step 9):** the P1/P2 texture
routers and colorgroup writers: `colorize_3mf`, `figurine`, `figurine2`, `quantize`, `smooth_labels`,
`clean_regions`, `transfer_color`, `segment_paint_3mf`, `split_painted_3mf`, `colorgroup_to_painted`,
`recolor_slots`, `rescue_feature`, `paint_exact`, `confine_slot_z`, `repair_3mf`, `render_3mf` (first mesh
only), `insert_m600` (check slices only), `live_test` stage 3456. Also retire `docs/JOB_SPEC_TEMPLATE.md`,
`HANDOFF*.md`, and the loose `projects/pixar_*.py`, `maroon_*.py` chain (its lessons are in RULES).
`docs/auto_coloring.md` stays as the experiment log; `docs/COLORING_PLAYBOOK.md` and `GEMINI_METHOD.md`
become history once their rules are in `RULES.md`.

**Environment:** `scripts/requirements.txt` lists almost none of what the core needs. Phase 2 step 0 writes
`requirements-e3d.txt` (frozen from the e3d venv) and `requirements-sam.txt` (system Python 3.13: torch 2.6
cu124, transformers 5.5.4), and `fig doctor` checks both, the EGL shim, OrcaSlicer 2.4.2 and free disk
(C: had 4.3 GB free on 2026-12-01).

---

## 5. How the executor runs a job (proposed commands)

```powershell
$py = "C:\Users\tejas\.venvs\e3d\Scripts\python.exe"
& $py scripts\fig.py init  family-70th --product figure_group --style pixar --height 150   # writes JOB.yaml
& $py scripts\fig.py art-check family-70th          # checklist + colour count; spec summary for the owner
#  --- owner approves art + spec; owner approves the Tripo spend; GLB saved to models\ ---
& $py scripts\fig.py measure family-70th            # glb_check, caches, people, landmarks -> JOB.lock.yaml + measure sheet
& $py scripts\fig.py plan    family-70th            # rough colour, slots, pause plans, widths, split -> PLAN.md   (REVIEW 0)
& $py scripts\fig.py colour  family-70th            # S5: evidence -> one cut -> plane cuts -> split -> decals
& $py scripts\fig.py check   family-70th            # S6 on the working model: object_score, art IoU, leak_score, fixtures
& $py scripts\fig.py parts   family-70th            # per-person parts, soles, base
& $py scripts\fig.py deliver family-70th            # export, read-back, print_gate --slice, renders, REPORT.md (REVIEW 1)
#  --- owner circles ---
& $py scripts\fig.py circle  family-70th --view gm_lens --px 812 440 --expect skin   # adds a fixture AND a correction stub
& $py scripts\fig.py colour  family-70th --from corrections ; & $py scripts\fig.py deliver family-70th   # (REVIEW 2)
```
Every stage is idempotent, keyed by hashes of its inputs, and can be re-run alone (`--from <stage>`). Each
stage appends timing and scores to `projects/<job>/LOG.md`, and `fig` writes the job README from it.

**How the owner's review changes**
| | Today | V2 |
|---|---|---|
| First thing he sees | A coloured render, hours in | REVIEW 0: one plan sheet (parts, heads, pauses at tilt vs upright, features too small, options) before colouring |
| What he checks | Zooms into every corner himself | REVIEW 1: one contact sheet: hero, turnaround, a face card per person (art, finished, as-printed), the eye strip, the object table with any failing rows first |
| How he reports | Screenshots with circles, re-explained each round | Same circles; each becomes a fixture that every later build must pass, so a fixed spot cannot come back |
| What "done" means | A README that says "not sliced" | A report generated only when the gate passes, with the slice result |

---

## 6. Phase 2 build plan (small steps, each with its benchmark)

Replay jobs: **cap bust** (semi-realistic, approved first time: the "do no harm" case), **hiker** (Pixar;
straps, scarf, mat; pause plan), **family #00025 v10/v11** (semi-realistic group, printed; circles known),
**army couple v7** (turned head, small eyes, printed). Family 70th is the live proving ground, not a benchmark.

| Step | Build | Benchmark (pass = ) |
|---|---|---|
| 0 | Requirements files, `fig doctor`, tests folder with small fixtures; move nothing yet | `selftest.py` 25/25 and `selftest_gate.py` 17/17 still pass; doctor green on this PC |
| 1 | `JOB.yaml` schema + loader + validator; write JOB.yaml by hand for the 4 replay jobs | Validator accepts all four; every rule number in code is read from one `rules.py` generated from RULES.md |
| 2 | Geometry cache + `quick_view.py` in `scripts/` reading exported 3MFs (all meshes) with the fixed framings | Renders of the 4 delivered 3MFs match their existing audit sheets by eye; cache build under 60 s on 2 M faces, under 1.5 GB RAM |
| 3 | `fixture_gate.py` (from material_gate) + fixtures for every recorded circle of the 4 jobs (lists in their READMEs) | Delivered files: fixtures for defects the owner later circled FAIL, fixed ones PASS (the gate would have caught them) |
| 4 | `object_score.py` + art agreement | On each job's rejected rounds vs its final round the score separates them (a rejected round has more failing objects); planted errors (swap a sleeve colour, delete a rim, 2 mm2 patch) all FAIL in a unit test |
| 5 | `fig plan` (rough colour + pause_plan + widths + strength) | Reproduces the known answers: hiker "no 4-head plan above 5 deg", family #00025 pause 100 mm upright / about 120 mm tilted, army v7 small-eye warning, cap bust "4 heads, no pauses" |
| 6 | `fig measure`: people, head frames, landmarks, glasses boxes | Eye corners within 0.3 mm and opening heights within 0.1 mm of the hand-traced values in cap bust `design.py` and army `eyes_ff.py`; overrides needed on at most 1 face in 4 |
| 7 | `face_primitives.py` for both styles + `decal_refine` | Cap bust face regenerated from JOB.yaml: at least 98 % label agreement with the approved file inside the face windows; eye strip shows equal irises on army v7 |
| 8 | `geom_locks.py` + `object_lift.py` (thin objects, exclusivity) | Glasses on man-with-drink and family #00025: frame faces agree at least 95 % with the delivered locks; 0 mm2 frame colour on thick faces |
| 9 | `colour_cut.py`: all evidence, one cut, banded; then planecut -> mode filter -> contour split -> decals | Hiker and cap bust rebuilt end to end from JOB.yaml: object_score 0 failures, all fixtures pass, leak_score not worse than the delivered file; fewer than 20 hand-typed numbers per job; full colour stage under 4 min at 2 M faces |
| 10 | `parts.py`, `base.py`, `fig deliver` with REPORT.md and the feature print check | Family #00025 and army couple: parts closed and manifold, soles at least 80 % flat, `print_gate --slice` PASS, report fields complete; lash/catchlight print check answers RULES 9.2 |
| 11 | Skills rewritten (two), CLAUDE.md shortened to point at RULES.md and this file, legacy moved | A fresh session can run the cap bust replay from the docs alone |
| 12 | Live proof on the next new job, counted | Target: at most 2 owner colour rounds; log rounds, corrections and overrides in the job LOG |

Order of value: steps 3-5 pay back first (they work on today's chain too, including family 70th). Steps 6-9
are the real rebuild. Each step is a separate commit with its test.

---

## 7. How we will know it worked
Per job, recorded automatically in `projects/<job>/LOG.md` and summarised in `SESSION_LOG.md`:
- owner colour rounds after REVIEW 0 (target 1-2; today 4-16, `CF neon works/AUDIT.md`);
- circles per round, and circles that reappear after being fixed (target 0);
- hand-typed numbers in `JOB.yaml` overrides (target under 20; today about 800 decimals in scripts);
- scripts written inside the job folder (target 0);
- minutes per full rebuild and per correction rebuild;
- paid runs per approved render; hand-paint mm2; "sliced: yes/no" (target always yes).

---

## 8. Open decisions for the owner
1. **One agent per job.** Proposed: the executor colours with this toolbox; Gemini and Codex are used for
   second-opinion audits (their gates and 16-view audits), not for parallel colouring of the same job.
2. **REVIEW 0.** Will he look at a one-page plan sheet before colouring and answer its choices once?
3. **Rule settlements** in `docs/RULES.md` section 10 (lash width, skin hexes, couple heights, head size).
4. **Where shared tools live.** Proposed: everything in `figurines\scripts\` (local git, no customer data);
   `Codex-figurine` gets no customer-specific files. `contour_split.py` is copied in from Codex `main`.
5. **Legacy.** OK to move the P1/P2 colorgroup tools and old skills to `legacy/` in Phase 2 step 11?
6. **Paid tests waiting** (optional, each needs his OK): de-lit re-texture 20 cr (better texture evidence),
   Tripo segmentation v2 40 cr (people split comparison), Meshy multicolour 10 cr (baseline).
7. **Feature print check.** If the G-code shows thin semi-realistic lashes are not printed, raise to 0.40 mm?

## 9. Risks and what is not proven
- Landmark detection on chibi and on turned or glasses-covered faces is untested on this machine; the click
  fallback keeps the workflow usable.
- Art evidence is strong only on the front (EXP-090). Backs rely on object connectivity and weak texture
  evidence; a back-view colour reference helps when ChatGPT can make one without re-posing.
- The single cut has to carry what five patch passes did; step 9's benchmark (not worse than delivered files)
  is the proof, and it may show that one or two object rules are still missing.
- OrcaSlicer CLI is upstream 2.4.2, not the owner's Snapmaker Orca; a CLI pass is strong evidence, not proof.
- No published method was found for a rim fused to a cheek; LIVE_JOB_METHODS Problem 1 is our own recipe.

---

## 10. Measured (2026-12-02; Phase 2 status)

Status of section 6: circles, object score, JOB.yaml + plan + gate, intake / measure, face primitives, preview
sheets, part / base / export builders, consolidation and the rewritten skills are built (what exists exactly, with
commands and per-step measurements: `pipeline/README.md`). Step 8 (thin-object locks, object lift) and step 9, the
one colour cut (`colour_cut.py`), are NOT built: the colour labels and the
crease cut are still job code. Step 12 (live proof on a new job, counted) has not happened.
Default order now in every doc: JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post
-> specks -> soles -> parts -> export -> gate -> preview -> base.

Before / after on four delivered jobs. "After" = the delivered finish labels through the new shared tail only
(soles -> specks -> export -> gate -> preview). Full tables, method and limits: `pipeline/README.md` "Measured".

| | Cap bust (semi-real) | Hiker (Pixar) | Family #00025 (semi-real) | Garland (Pixar) |
|---|---|---|---|---|
| Islands under 1.5 mm2 | 9 -> 5 | 19 -> 7 | 72 -> 10 | not valid (no head found, nothing protected) |
| Soles contact | 71 -> 84 % | 73 -> 82 % | 98 % | 15 -> 88 % |
| 4-head plan from the finish colours | tilted, no pause | upright, 3 pauses | tilted, 3 pauses | none: exit 2 with the owner's options |
| Hand-paint in the plan | 0 mm2 | 0 mm2 | 0 mm2 | no plan |
| `print_gate` (not sliced) | PASS -> PASS | FAIL -> FAIL (a leak in the delivered colours) | PASS -> PASS | PASS -> no file |
| Named objects intact after the tail | 13 of 13 | 53 of 57 | 43 of 44 | not measured |
| Whole-model edge wiggle | 0.206 -> 0.199 | 0.224 -> 0.228 | 0.243 -> 0.246 | 0.191 -> 0.195 |

What this does and does not show, against section 7:
- Shown: the tail (specks, soles, plan, export, read-back, gate, previews) runs on both styles in 4-7 minutes with
  no job-specific script and no typed model number, reproduces the recorded print plans, and stops with the owner's
  options when no 4-head plan exists.
- Not shown: fewer owner rounds. Edges are not smoother after the tail, the hiker's leak is still there, and no
  past job could be rebuilt from JOB.yaml. That needs step 9, then step 12 on a live job.
- Could not be measured: circle fixtures on past jobs (only family 70th has any), a slice or a print of any "after"
  file, an owner's opinion of any "after" file.

Automatic leak finding (the executor's `autocheck.py`, round 13), measured:
- It reports 252 findings on the cap bust, which the owner approved first time, and 896 on the delivered hiker.
- On the family 70th model the owner circled in round 13 it lands a finding in 14 of 17 circles, with 1370 findings
  that put 15.6 % of the surface within 3 mm of one.
- Its `--fix` made the delivered hiker worse (islands 19 -> 518). `regularize_labels.py` at one global radius
  changed little and harmed unprotected small objects on two of four files.
- So the owner's goal of 2026-12-02 ("auto check all and fix it, no leaks", without circling) is not met yet.
  The next step is a checker that counts findings as 3-D objects and compares each boundary with the approved art
  and the sculpt, calibrated on two numbers: findings on approved files (target about 0) and recall on saved
  circles (target at least 90 %). Proposal and place in the order: `pipeline/README.md` "Measured".
