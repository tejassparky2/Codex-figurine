# pipeline/ — Workflow V2 shared tools

Design: `docs/WORKFLOW_V2.md`. Rules: `docs/RULES.md`. Tests: `python scripts/selftest_pipeline.py`
(offline, no customer data; GPU cases are skipped when no GL context can be made).

No model coordinates live in this package. Per-job numbers go in the job's JSON files.

| Module | What it is |
|---|---|
| `camera.py` | The quick_view / pick camera as data (`Camera.framed`, `.rays`, `.project`, sidecar `.cam.json`), and `first_hit` ray casting without embree |
| `model.py` | One loader for a working `.npz` (v, f, l) or an EXPORTED paint_color `.3mf` read back from disk; colour names -> palette index by hex; `readback` |
| `render.py` | moderngl check renders: lit, unlit (paint only, no shading) and a face-id buffer |
| `boundary.py` | Pieces, islands, and boundary raggedness in mm (`rms_mm`, `wiggle`); thresholds in `RAGGED` with their calibration |
| `fixtures.py` | `circles.json` format and the fixture checks |

## Step 1 — owner circles as regression fixtures (`scripts/circles.py`)

A fixture is a 3D point (model mm), a radius and an expectation. It is not a face id or a pixel, so it survives
every rebuild and is checked on the file that is delivered. Solver inputs (`corrections.json`) and fixtures
(`circles.json`) stay separate files, so a correction cannot make its own test pass.

`circles.json`:
```json
{"job": "job-id",
 "palette": {"skin": ["#DEA485", "#E6BAA8"], "black": "#141414", "white": "#F4F4F2"},
 "fixtures": [
  {"id": "r10-gp-temple", "round": 10, "note": "temple arm near the hinge",
   "at": [-78.35, -16.27, 118.17], "radius": 1.8, "view_dir": [0, 1, 0],
   "expect": {"kind": "clean_boundary", "colours": ["skin", "black"], "allow": [], "max_islands": 0}}]}
```
Palette names map to one or more hexes (preview hex and slicer hex of the same spool); the checker finds the
nearest filament in the file's own `filament_colour`, so per-part files with remapped slots work.

| `expect.kind` | Passes when |
|---|---|
| `colour` | at least `min_share` (0.98) of the circle's area facing the camera has that colour |
| `not` | at most `max_mm2` (0.05) of that colour is inside the circle |
| `clean_boundary` | only the named colours (+ `allow`) are present; no island under 1.5 mm2; every boundary between the named colours is smooth (`boundary.RAGGED`: wiggle <= 0.12 rad/mm, rms <= 0.045 mm); the colours do touch |
| `todo` | never: a circle nobody has given an expectation yet fails on purpose |

Commands:
```sh
PY=~/.venvs/e3d/Scripts/python.exe
# circled screenshot -> fixture stubs (kind todo) + an overlay PNG to confirm where they landed
$PY scripts/circles.py from-screenshot shot.jpg --model whole/final_cut.npz --palette palette.json \
    --ref ../renders/close_heads_left_front.png --view heads_left 0 -90 0 82 151 \
    --circles circles.json --round 10 --prefix gp
# one circle by hand from a pixel of a render made with `circles.py render` (camera sidecar)
$PY scripts/circles.py render whole/final_cut.npz --palette palette.json -o chk --view gp 0 -90 -40 96 135 [--unlit]
$PY scripts/circles.py add --model whole/final_cut.npz --palette palette.json --cam chk/gp.png.cam.json \
    --px 812 440 --r-px 40 --circles circles.json --id r10-gp-temple --expect clean_boundary:skin,black
# the gate: exit 1 if any fixture fails, is still todo, or is absent from every file given
$PY scripts/circles.py check models/parts/*.3mf --circles circles.json --report circles_report.json
$PY scripts/circles.py check whole/final_cut.npz --palette palette.json --circles circles.json   # while working
# paint in the 3MF == labels in the working file, triangle for triangle
$PY scripts/circles.py readback Part.3mf --npz part_final.npz [--to-slot 0,1,2,3,2]
```

How `from-screenshot` works, and its limits:
- `--ref` is the image that was sent to the owner; the screenshot is registered to it (SIFT, similarity). Pen
  pixels are the red pixels that differ from the reference, so red clothes do not become circles. A stroke drawn
  on top of a red garment cannot be seen this way: add that circle with `circles.py add`.
- If the reference has a `.cam.json` sidecar (any image made by `circles.py render`), positions are exact
  (selftest: 0.04 mm). If it does not (a Cycles render), `--view` gives a matching framing, the reference is
  registered to our own render by a homography, and positions are good to about 1-2 mm. The command prints the
  inlier counts and refuses under 12 / 15.
- Long loops (around a fringe or a mouth) are tiled into several circles along their long axis.
- Every stub records `seen_mm2` (colours inside it now) and a `suggest`ed expectation. Someone must still write
  the real expectation: the tool cannot know which of the colours is the leak.
- A full-model 3MF of 6 M faces is slow and memory-hungry to parse; run `check` on the per-part files, or on the
  working `.npz`.

## Step 2 — object-level leak check (`scripts/object_score.py`, `pipeline/objects.py`)

`leak_score.py` counts specks. This check knows which objects must exist. `objects.json` holds, per object: a
zone box, a seed point on each piece, expected pieces, an area range, `must_touch` / `must_not_touch` colours,
and the neighbours against which its edge must be `smooth`. It also holds `pairs` (left/right area and height
ratios) and `boundaries` (one contact to watch: hand|trousers, fringe|forehead, buckle|belt).

| Reported problem | Defect it stands for |
|---|---|
| `missing at seed` | the object is gone or in another colour (a lost rim, a hand painted as shirt) |
| `N piece(s), expected M` / `extra piece(s)` | a split object, a broken-off brow end |
| `runs out of its zone: fused` | a brow merged with a hair lock |
| `area ... outside [lo, hi]` | a flooded or shrunken object |
| `does not touch X` / `touches X` | wrong neighbours (frame colour meeting hair, teeth meeting black) |
| `edge to X ragged` / boundary `ragged` | a texture-guessed edge (wiggle above 0.12 rad/mm, or broken into bits) |
| `N island(s)` on a boundary | specks along a contact |
| `undeclared <colour> piece` (`--undeclared`) | a NEW region no object claims: texture colour left on a back or an underside |

Commands:
```sh
PY=~/.venvs/e3d/Scripts/python.exe
# draft from a GOOD build, then edit: rename ids, add pairs, review smooth / must_not_touch
$PY scripts/object_score.py init whole/final_cut.npz --palette palette.json --names circles.json -o objects.json \
    [--zone X0 X1 Y0 Y1 Z0 Z1] [--min-area 3]
# one contact boundary to watch
$PY scripts/object_score.py add-boundary objects.json --id "boy.fringe|forehead" --zone 33 53 -25 -12 83 90 \
    --colours skin,black
# the check (exit 1 when object_fail > 0); --all lists passes; --undeclared also hunts unclaimed pieces
$PY scripts/object_score.py check whole/final_cut.npz --palette palette.json --objects objects.json
$PY scripts/object_score.py check models/parts/*.3mf --objects objects.json --report objects_report.json
```

Notes from the first run on real data (family 70th `final_cut.npz`, 2026-12-02):
- Five contacts the owner circled in round 10 all fail as boundaries: fringe|forehead wiggle 0.44, mom's hand on
  the boy's shirt 0.43, the girl's fist on her dress 0.95, the buckle 0.29 with 20 islands, grandpa's hand in the
  pocket 0.13 plus an island. A plane-cut hem passes (0.02). The check takes about 3 s on 6.3 M faces.
- Whole outlines of small sculpt-following objects (brows, lash + iris, eye whites) score 0.18-0.47 in that build,
  above the limit. `init` therefore records `max_wiggle` = 1.25 x the drafted value on such objects, so the check
  is a regression guard there, and prints which objects they are. Delete `max_wiggle` to demand a designed edge.
- A designed eye has legitimate small pieces (the catchlight is under 1.5 mm2). `init` records them as
  `specks_ok`; a boundary entry over an eye needs `max_islands` set by hand.
- `init` without `--zone` and `check --undeclared` build the whole face adjacency: about 1.5 GB of RAM at 6 M
  faces. Zone-limited drafts and the plain check stay small.
- The area tolerance is +-20 %; tighten `area_mm2` by hand for objects that matter (irises, teeth).

### Scoreboard without a manifest (`object_score.py summary`)

One line per file: islands (pieces under 1.5 mm2), boundary length, length-weighted wiggle and rms over every
colour pair, share of the boundary that is in loose bits. Baseline on delivered files, 2026-12-02:

| File | Faces | Islands (mm2) | Wiggle | In bits |
|---|---|---|---|---|
| Cap bust (semi-real, approved first time) | 3.54 M | 9 (4.8) | 0.21 | 0.09 % |
| Barista (semi-real) | 2.43 M | 15 (9.7) | 0.20 | 0.51 % |
| Family #00025 v9 -> v10 ("fix colour leaks, smooth edges") | 2.5 M | 140 (38.0) -> 72 (25.1) | 0.25 -> 0.24 | 1.66 -> 0.93 % |
| Army couple v6 -> v7 (semi-real) | 1.6-1.8 M | 38 (21.2) -> 21 (15.3) | 0.25 -> 0.17 | 1.79 -> 1.54 % |
| Hiker, Claude (Pixar) | 2.12 M | 19 (7.4) | 0.22 | 0.35 % |
| Hiker, Gemini (Pixar) | 1.86 M | 143 (27.2) | 0.22 | 7.31 % |
| Garland couple (Pixar) | 2.03 M | 172 (22.8) | 0.19 | 2.94 % |
| Family 70th, round 10 working model (Pixar) | 6.34 M | 161 (27.6) | 0.18 | 2.93 % |

What this table does and does not show:
- Between versions of the SAME job it moves the way the owner's requests did (v9 -> v10, v6 -> v7), and the one
  first-time approval has the fewest islands and the least boundary in bits.
- It does not rank jobs or agents. Gemini's hiker, which the owner preferred, has 143 "islands": designed small
  details (laces, buckles) are under 1.5 mm2 and look like specks without a manifest that names them.
- Whole-model wiggle is 0.17-0.25 on every delivered file, the approved one included, so the 0.12 limit is a
  LOCAL limit for circled contacts and listed objects. It is not a whole-model gate, and "ragged pairs %" in the
  summary is not a pass/fail number.

## Step 4 — JOB.yaml, rules as numbers, plan before colouring, one gate (`scripts/fig.py`)

| Piece | What it does |
|---|---|
| `pipeline/rules.py` | `docs/RULES.md` as constants (eye ratios per style, lash widths, margins, shelf spools, contour-split settings), each citing its section; `eye_design(style, opening_mm)` |
| `pipeline/job.py` | `JOB.yaml` template, loader, `validate` (errors and owner warnings), `derive` (sizes that follow from measured openings), `palette_hexes` (names for circles / objects / contacts files) |
| `fig.py init` | writes `JOB.yaml` in a job folder |
| `fig.py validate` | unknown style, spool not on the shelf, colour not in the palette, brown irises, lipstick, smile lines, two-tone hair = errors; more colours than heads on one person, faces too small = warnings |
| `fig.py plan` | feasibility BEFORE colouring on a rough or finished painted 3MF: `pause_plan.py` at the tilt and upright per file, the verdict in the owner's rule order, designed eye sizes against the nozzle; writes `PLAN.md` |
| `fig.py gate` | one exit code: spec, circle fixtures, objects, read-back (`--npz`), `print_gate.py` (`--slice`). A missing circles.json / objects.json or a skipped read-back is a FAIL, never a silent skip |

```sh
PY=~/.venvs/e3d/Scripts/python.exe
$PY scripts/fig.py init projects/<job> --product couple --style semi_real
$PY scripts/fig.py validate projects/<job>/JOB.yaml
$PY scripts/fig.py plan projects/<job>/JOB.yaml rough_or_final.3mf [part2.3mf ...]
$PY scripts/fig.py gate projects/<job>/JOB.yaml Part-A.3mf Part-B.3mf --npz a_final.npz b_final.npz --slice
```

`fig.py plan` replayed on delivered files (2026-12-02) against what each job's record says:

| File | Tilted -34.5 | Upright | Record |
|---|---|---|---|
| Hiker finish guide (6 colours) | no plan, 5 colours at one height | plan exists | matches: "no 4-head plan above about 5 deg", printed upright |
| Cap bust (4) | plan | plan | matches: 4 heads, no pauses, tilted |
| Army couple v7 finish guide (5) | no plan | no plan | matches: hand-paint was needed at every orientation (297 mm2 upright) |
| Garland couple, 6-colour (6) | no plan | no plan | matches: gold and red were hand-painted |
| Family #00025 finish guide (5) | plan | no plan | differs from the README (pause at 100 mm upright). The finish guide carries the red dot as a fifth colour; the U1 file prints it white. Not checked further |

Not built yet (WORKFLOW_V2.md section 6 steps 8-11): shared part and base builders, the one colour cut, thin-object
locks, the consolidation of duplicate tools, rewritten skills, and the before/after rebuild benchmarks.

## Step 6 — intake + measure for any Tripo GLB (`scripts/intake.py`, `pipeline/intake.py`)

One command replaces the per-job `prep_glb / repair / orient / facecam` copies. Nothing in it is a model coordinate.

```sh
PY=~/.venvs/e3d/Scripts/python.exe
$PY scripts/intake.py models/x.glb intake/ --height 150 [--cache] [--no-mesh] [--overrides ov.json]
$PY scripts/fig.py measure projects/<job>/JOB.yaml models/x.glb projects/<job>/intake   # + writes JOB.lock.yaml
```
| Output | What |
|---|---|
| `mesh.npz` | v, f, rgb: welded, Z up, front -Y, mm at the ordered height, on z = 0 |
| `measure.json` | topology (open / non-manifold edges, bodies), soles (contact share, the plane cut that reaches 80 %), texture (shadow-dark share), people (head box + seed per head, left to right: the hook for the people split), per head a FACE frame (origin, right, up, normal, yaw / pitch / roll) and landmarks |
| `measure_<id>.png` | per head in the face frame at 40 px/mm: texture, grey sculpt, sculpt + traced openings. Look at it before designing a face |
| `sides-texture.png`, `front-clay.png` | 4 sides at one scale; the grey sculpt for fingers, dots, crumpled bands |
| `JOB.lock.yaml` | with `--job` / `fig.py measure`: the measured block; `job.load` merges it, so `fig.py validate` derives iris, catchlight and lash sizes from the measured openings |

How the landmarks are found:
- OpenCV's bundled Haar cascades find faces and the two eyes on the texture render (no download). They only say
  where to look. The side with faces becomes the front (the model is turned if needed).
- The face frame comes from the two eye points and the surface normal below them; every map after that is rendered
  in that frame, so a turned head is measured as if it faced the camera (selftest: a head turned 25 deg measures the
  same openings within 0.3 mm).
- Eye opening: a watershed on the sculpt's crease map between a seed on the eyeball (the darkest texture spot near
  the detected eye) and a ring outside the eye; the ring shrinks until the basin stops short of it (glasses rims).
  Reported: corners, width, height at the iris, outline. Left / right = the viewer's.
- Mouth: the widest level crease under the nose (corners = its ends). When the texture shows teeth, the opening is
  the basin around them bounded by the lip creases, so a teeth crescent can fill it to the lip crease.
- Status `check` when a trace runs into its ring, the two eyes differ by more than 25 % (width) / 30 % (height), or
  the mouth is not found. `overrides.json` takes eye points or head boxes for what a detector misses.

Measured on past jobs (2026-12-02, RTX 3050, 35-120 s per model while another build was running):

| GLB | Style | Heads found | Eye openings (w x h mm) | Mouth | Notes |
|---|---|---|---|---|---|
| Cap bust, 4.81 M faces, 120 mm | semi-real | 1 of 1 | 5.65 x 1.98, 5.62 x 1.90 | line 17.0, teeth opening 12.35 x 1.5 | hand-traced in the approved job: heights 2.16 / 2.00 (ours 0.1-0.2 lower), corner-to-corner 6.82 / 6.00 (ours 0.4-1.2 shorter: the trace stops at the visible opening, the hand trace ran into the inner corner). Derived iris r 1.52 mm; the approved file used 1.49 / 1.39 |
| Hiker, 4.72 M, 150 mm | Pixar | 1 of 1 | 9.05 x 5.03, 8.88 x 5.10 | teeth opening 14.95 x 1.6 (no clean lip crease: beard) | 1 non-manifold edge; soles 66 % |
| Garland couple, 1.94 M, 150 mm | Pixar | 2 of 2 | 8.75 x 5.20 / 8.05 x 4.97; 7.33 x 4.12 / 7.50 x 4.85 | found on both | heads turned 26 and -19 deg; 12 open edges; soles 15 % |
| Family #00025 H3.5, 4.89 M, 150 mm | semi-real | 3 of 3 | dad (glasses) 4.92 x 2.25 / 5.17 x 2.35; mom (glasses) 8.43 x 2.58 / 9.35 x 2.62; baby 6.62 x 2.42 / 4.0 x 1.77 | dad and mom found, baby not | baby flagged `check` (eyes differ, mouth missing). Mom's widths look too long on the sheet and are NOT flagged: read the sheet |

Limits, stated plainly:
- Not benchmarked against the 0.3 mm / 0.1 mm target of WORKFLOW_V2 step 6 beyond the cap bust row above; no other
  job has hand-traced numbers on the raw GLB frame.
- Haar cascades have not been tried on a head turned more than 26 deg, on statues, or on faces under about 60 px
  in the front render. The army couple has no textured GLB on disk, so that job was not measured.
- A closed, smiling baby mouth gave no level crease. Glasses, brows, moustache, hairline and nose are not measured
  yet (step 7 uses the sculpt relief for brows and moustache).
- mediapipe 1.2.3 is installed but its `face_landmarker.task` model is not on this PC; it was not downloaded.
- The geometry cache (`--cache`) is off by default: about 27 bytes per face on disk, and C: had 2.8 GB free.
- People split itself, flat-sole cutting and repair are not done here; intake only measures and reports them.

## Step 7 — face primitives per style, grow + refit, the order, holes, loop fixtures

**Default order of a colour chain (family 70th round 12: a stroke on a smooth surface was erased by a crease cut
that ran after it):**
```sh
PY=~/.venvs/e3d/Scripts/python.exe
# 1 labels + plane cuts (job chain)
$PY scripts/contacts.py apply contacts.json a.npz b.npz --palette palette.json --names <names> --stage pre   # grow / proud / cut
# 3 the job's crease cut, ONCE
$PY scripts/face_primitives.py projects/<job>/JOB.yaml intake/measure.json -o face_contacts.json               # eyes, lash, teeth, brows, dots
$PY scripts/contacts.py apply face_contacts.json c.npz d.npz --palette palette.json --stage post           # designed shapes
$PY scripts/contacts.py apply contacts.json d.npz e.npz --palette palette.json --names <names> --stage post  # the job's own primitives / refits
$PY scripts/contacts.py specks e.npz final.npz        # the ONLY step after designs: merges undesigned pieces < 1.5 mm2
$PY scripts/object_score.py holes final.npz --palette palette.json --names <names> --surround black,silver   # skin seen through hair
```
`apply` writes a `designed` array (faces a primitive or refit painted); `specks` never changes those.

| New | What | Measured |
|---|---|---|
| `face_primitives.py` + `pipeline/face.py` | measure.json + JOB.yaml + rules -> contacts: eye white = the traced opening as a smooth almond, iris r = ratio x opening (0.52 pixar / 0.80 semi-real) clipped by the lids and equal in both eyes, catchlight (pixar only), lash at the rule width, teeth crescent filling the traced opening to the lip crease, brow / moustache refits, flat dots | Cap bust GLB, nothing typed: iris r 1.487 mm (approved file: 1.49 / 1.39), lash 0.22, no catchlight. Hiker GLB: iris r 2.58 from a 4.97 mm opening, catchlight r 0.78, lash 0.45, teeth 20.4 mm2. Both looked right in a face-frame render (not shown to the owner) |
| contact method `refit` | grow, then replace the piece by a designed band (brow / stroke) or a pinned crescent (teeth), cut exactly on the front shell; other pieces of the colour are untouched | selftest: brow wiggle 0.85 -> 0.01 rad/mm, teeth 1.19 -> 0.0, area kept within 10 %. Round 12 on the live job (executor's own version): regressions 11 -> 6 |
| shapes `polygon`, `clip` | a traced outline as a shape; any shape clipped by another | iris clipped by an almond: 9.83 of 12.57 mm2 |
| `contacts.py specks` | merge undesigned pieces under 1.5 mm2 into the longest-border neighbour | selftest |
| `object_score.py holes` | a colour seen THROUGH a gap in another object, found in 4 views by a depth step (default 0.5 mm) | selftest: a 2.7 mm2 gap found, closed shell passes. Not yet run on a customer file |
| `circles.py from-screenshot` | every circle of one hand-drawn loop becomes ONE fixture (`at` + `more_at`); `--split-loops` gives the old behaviour | not re-run on the round-12 screenshots (they are in the live job folder) |

Limits:
- Brows: the sculpt trace in intake (top-hat + darker-than-skin texture) is rough: on the cap bust one brow was a
  thin strip, on the hiker the mask ran under the brow. It is used only as the `at` of a brow refit, so brows still
  need a rough brow colour in the labels; with none the refit is skipped and says so.
- Refits run before the eye primitives so a brow refit cannot pick up a lash or an iris (it did in the first run).
- A semi-real pair that differs by more than 10 % gets the smaller eye's almond mirrored (RULES 4.10); under 10 %
  each eye keeps its own traced opening. Not yet shown to the owner on a turned head.
- Glasses, hairline and moustache are not designed from the sculpt; moustache is a refit of the rough piece.
- Teeth polygon on the hiker left a slightly uneven lower-left edge where the opening meets the lip wall.

## Step 8 — one preview renderer on the exported file (`scripts/preview_sheets.py`)

```sh
$PY scripts/preview_sheets.py Part-A.3mf [Part-B.3mf ...] -o renders/ [--measure intake/measure.json] [--nozzle 0.4]
```
Reads the paint_color 3MF back (all meshes, several files together) and writes fixed sheets: `hero_front.png`
(straight front), `turnaround.png` (4 sides, one scale), `labels_front.png` (unlit paint), `face_<id>.png` (face
frame: finished | as printed) and `eyes.png` (every eye at ONE scale, finished over as-printed). Flat-lit, filament
colours, white background; skin in the preview hex unless `--slicer-hex`.

Run on delivered files (2026-12-02): cap bust 3.54 M faces and hiker 2.12 M faces, heads and eyes found on the
coloured render without a measure file. What the sheets showed:
- cap bust: the 0.22 mm lash disappears in "as printed" (RULES 9.2 is still an open owner decision);
- hiker U1 file: the two delivered eyes differ (catchlight and white shapes), visible only side by side.
Limits: "as printed" is a per-view estimate (features under one nozzle line are removed), not a slice. A U1 file
with remapped slots shows the remapped colours (hiker: navy face); render the finish-guide file for looks. Head
detection on the coloured render is untested on groups; pass `--measure` there. Cycles stays for customer images.

## Step 3 — contact boundaries as designed objects (`scripts/contacts.py`, `pipeline/contact.py`)

Owner, round 10: "do how you do in Blender". Each contact in `contacts.json` names ONE method; there is no
default. The record behind the choice is the executor's round 11 on family 70th (fixtures 12 -> 14 of 31):

| Method | Use it for | Record |
|---|---|---|
| `primitive` | buckle frame, teeth crescent, brow curve, hairline join, buttons | Worked. A 2-D shape (ellipse, rect, frame, crescent, stroke) in a local frame; triangles are cut exactly along the outline (watertight, surface unchanged); painted on the whole front shell (`shell_mm`, default 1.0), because visible-only painting left hidden walls in the old colour. `fit` measures the shape from the rough pieces already there |
| `grow` | brows and other raised features that are only partly coloured | Worked (0.35 mm, 12 deg). Geodesic growth over the feature's own relief, never across a concave crease sharper than `crease_deg` |
| `proud` | a thumb or fist resting on a garment | Worked. Faces near a seed standing `min_height` above a quadric fitted to the surrounding base ring |
| `cut` | ONLY one clear crease: a hand going into a pocket | Failed on teeth (more ragged), buckle (frame turned black), thumb (painted garment colour). The tool reverts a cut that makes the edge more ragged; `"force": true` overrides |

Not offered, measured to fail: front top-hat relief thresholds for small parts on a curved base.

```sh
PY=~/.venvs/e3d/Scripts/python.exe
$PY scripts/contacts.py methods                                   # the format and the record, in full
$PY scripts/contacts.py apply contacts.json whole/in.npz whole/out.npz --palette palette.json \
    [--only ID ...] [--report contacts_report.json] [--dry-run]
```
Place in a chain: after the labels and plane cuts, BEFORE the crease cut; run the crease cut once afterwards
(2-D designs leave specks on faces they do not cover). `out.npz` can have more faces than `in.npz` (primitives
split triangles); its `parent` array maps each face back to the input's parent, so per-base-face arrays such as
`person.npy` still index correctly. Then `object_score.py check` and `circles.py check`.

Colour names (all three tools: `contacts.py`, `circles.py`, `object_score.py`): the JSON's own `palette` block
is optional. When the job's `palette.json` is a bare hex list, pass the names in label order, or JOB.yaml:
```sh
$PY scripts/contacts.py apply contacts.json in.npz out.npz --palette palette.json     --names skin,black,white,lblue,silver,brown,red,gold,tan,pink        # "-" skips a slot
#   also: --names a=#hex,b=#hex | --names circles.json | --names JOB.yaml | a "names": [...] list inside palette.json
```
A colour name without a hex stops the run with the list of known names (it is never skipped silently).

After the first run on a customer mesh (family 70th round 12, 2026-12-02):
- `grow`: `at` snaps to the nearest face of the feature's colour within `snap_mm` (default 1.5; circle positions
  from screenshots are good to 1-2 mm). The report gives `snapped_mm`; a miss says how far the nearest face is.
- `proud`: the base surface is now a robust (Huber) fit and the report gives `base_fit_mad_mm` and
  `ring_outlier_share`. On that run the two warned contacts had a typical misfit of 1.11 mm (arm on hair) and
  0.65 mm (hair tip on a top) against `min_height` 0.3 / 0.5: the base really is not smooth there (hair strands),
  so the warning now says to use a primitive or to raise `min_height` above 2 x the misfit.

Limits:
- Synthetic tests: 26 selftest cases. First customer run: family 70th round 12 (grow worked for brows and teeth). The executor's own
  `projects/family_70th_birthday/color/contact_cut.py` is the job-specific version these methods generalise.
- `fit` takes the outer extent of the rough pieces (1st-99th percentile), so a blob with long spikes fits too
  large: on the selftest's noisy 9 x 7 mm ring it returned 9.7 x 8.1 mm. Keep the zone tight, check `fitted` in
  the report, or give `w` / `h` by hand without `fit`.
- A primitive is flat-projected along the frame normal. On strongly curved surfaces the far ends of a long shape
  stretch; split it into two contacts or use a `stroke` through `points3d` picked on the surface.
- `proud` warns when its base ring does not fit a smooth quadric (folds in the ring): read the warning.

## Step 9 — shared builders for the end of a job (`scripts/kit.py`, also `fig.py soles | parts | base | export`)

Tests: `python scripts/selftest_build.py` (48 cases: soles, split, base, export, swaps, gaps).
Order: colour the whole model -> soles -> parts -> export -> base.

```sh
PY=~/.venvs/e3d/Scripts/python.exe
$PY scripts/fig.py parts  JOB.yaml whole/final.npz parts/ --person person.npy --soles   # cut soles, split, clean, check
$PY scripts/fig.py export JOB.yaml models/parts/ parts/*.npz [--names skin,black,...] [--slice] [--gate-args=--base]
$PY scripts/fig.py base   JOB.yaml base/ --figure parts/*.npz [--render]
$PY scripts/fig.py soles  JOB.yaml whole/final.npz whole/final_flat.npz                 # one figure, no split
```
| Tool | What | Fails (exit 1) on |
|---|---|---|
| `kit.py soles` / `pipeline/solecut.py` | exact plane cut of the bottom (at most 1.5 mm), stepping 0.2 mm deeper until 80 % of the footprint touches; cap triangulated on the section's own vertices; `parent`, `l` and every per-face array carried | soles still under 80 % at the deepest cut |
| `kit.py split` / `pipeline/parts.py` | one closed part per `people` entry: islands and pinches fixed, shared glue membranes (harmonic, relaxed inside the solid with embree parity), shells lying on a neighbour dropped, micro edges collapsed (0.002 mm) + weld-coincident vertices nudged (0.003 mm) | open edges, extra bodies, duplicate faces, non-manifold / degenerate after a 0.1 um weld, soles under 80 %, over 0.5 % of glue vertices outside the solid, more than three people meeting at one seam |
| `kit.py export` | per part: 4-head plan at the print tilt, else upright (owner 2026-12-01), else exit 2 with the colliding colours, their areas and the owner's options; 3MF via `export_paint.py`, `<name>.plan.json`, `<name>.print-notes.txt` (tilt, pause heights + layers, 0 mm2 hand-paint) | a pause gap under 0.5 mm, a swap clash, `print_gate` |
| `kit.py base` / `pipeline/basekit.py` | wedge base + plaque from the parts' own footprint; JOB.yaml `base:` (text lines, `heart`, `flat_top`, sizes); Latin through a font file, Indic through OpenSCAD + Nirmala UI; paint_color 3MF read back triangle for triangle | open or multi-body mesh, a glyph the font lacks, a letter stroke under 0.45 mm, an unknown setting |

`export_paint.py` now writes `<out>.3mf.placement.json` (+ `.finish.npy` when `--finish-palette` is given; `kit.py export`
always gives it): the offset on the plate, `to_slot`, the swaps, glue-face points. `pipeline/model.load` reads it, so
`circles.py check`, `object_score.py` and `preview_sheets.py` see an exported part in MODEL mm and, for a file with
pause swaps, in its FINISH colours (accepted only when they reproduce the painted slots; `as_printed=True` gives the
raw slots). Keep the sidecars next to the 3MF while checking; the owner's copy does not need them.
`print_gate.py --declared declared.json` (model mm zones / spheres) lists designed bands and contact surfaces as
declared instead of failing them as leaks; glue faces are declared automatically from the sidecar. `kit.py export`
passes `declared.json` from the job folder when it exists.
`export_paint.py --swap`: a label may be swapped more than once (each swap owns the faces up to the next one).

Measured (2026-12-02; inputs read from job folders, outputs in a scratch folder, nothing in a job folder changed):
- Family 70th `printable.npz` + `person.npy` + `labels.npy` (2.63 M faces, 3 bodies, 6 people): 48 s, 1.4 GB peak.
  Six parts, each 1 body, 0 open edges, manifold; volumes add to the whole (431,829 mm3). 292 island faces moved;
  glue vertices outside the solid 6,252 -> 0 (the job's own log: 95 left after 60 rounds); weld check on mom 2 and
  boy 4 degenerate triangles -> 0. Soles after the cut 86-98 % per part. These are the pre-final labels, so the
  pause plans printed for them are a tool test, not the job's plan.
- Army couple v6 file (1.56 M faces): floor contact 322 of 573 mm2 (56 %; the record says 306 of 546) -> 85 % after
  a 0.5 mm cut, closed, 1 body, 5 s.
- Base: synthetic figures only, plus the family footprint (190 x 88.5 x 22 mm, flat top). No past base was rebuilt
  and compared number for number.
Limits: the split supports loops and "three people along one line" only. Membranes are not checked for crossing each
other. `--own-colours` is untested on real data. The Indic route needs OpenSCAD and a font NAME installed in Windows.
The finish-colour preview needs the sidecar; a 3MF alone still shows the first spool of each swapped head.
Tool consolidation and the skill / README / CLAUDE.md rewrites: Step 10 below. Benchmarks: "Measured" at the end.

## Step 10 — one implementation per task, legacy moved (2026-12-02)

Tests: `python scripts/selftest_consolidate.py` (25 cases: each shared function against a reference copy of the
code it replaced, `decal_refine.py`, the stubs). All six selftests pass after the change (25, 105, 17, 98, 49, 25).

| Duplicate | The one implementation | Who delegates |
|---|---|---|
| weld, edge topology, body count, face pairs, normals, areas (`meshutil` vs `meshops`, plus copies in `glb_check`, `pipeline/intake`, `print_gate`) | `scripts/meshops.py` | `meshutil.py` keeps its old signatures and its label-map filters and calls `meshops`; `glb_check.weld`, `pipeline.intake.weld`, `print_gate.face_adjacency` call it |
| `paint_color` tree decoder (`orca_paint_decode` vs `paintcodes`) | `scripts/paintcodes.py` | `orca_paint_decode.py` is now a command line over `paintcodes.decode` (same `.npz` output; 408 codes compared) |
| `decal_refine.py` (5 trimesh copies in Codex-figurine job folders + 1 in `projects/couple_army_doctor/fix_neon`, all one hash) | `scripts/decal_refine.py` (numpy port, now with a selftest) | job folders are not edited; do not copy the old file again |
| `prep_glb.py` (18 copies under `projects/`, 2 variants) | `scripts/intake.py` -> `mesh.npz` | - |
| `repair.py` (22 copies, 6 variants), `orient.py` (19 copies, 2 variants) | `meshops.close_pinholes`, `meshops.orient_outward`, command `scripts/mesh_fix.py in.npz out.npz` | - |

- `close_pinholes` is the job copies' method (cut non-manifold faces, fan-fill boundary loops, widen and retry) with
  one fix: a vertex shared by two holes. The job copy kept only one outgoing boundary edge per vertex; on the
  selftest box with three touching triangle holes that closed the mesh with a 5.9 mm3 dent (994.1 of 1000 mm3).
  The shared version cuts the walk into simple loops (1000.0 mm3).
- `orient_outward` is vectorised (the job copy built a Python dict per face pair) and turns each body outward by its
  own signed volume. A nested inner shell would be turned outward too: drop inner shells first (`pipeline/parts.py`).
- Retired to `scripts/legacy/` with `git mv` (commit f4b40fe, pure renames): `figurine2`, `quantize`,
  `smooth_labels`, `clean_regions`, `transfer_color`, `segment_paint_3mf`, `split_painted_3mf`,
  `colorgroup_to_painted`, `recolor_slots`, `rescue_feature`, `paint_exact`, `confine_slot_z`, `repair_3mf`,
  `insert_m600`. A stub at each old path executes the legacy file in its own namespace, so `python scripts/x.py`,
  `import x` and `Path(__file__)` lookups behave as before. `scripts/legacy/README.md` maps each to its replacement.
- NOT moved, and why: `figurine.py`, `colorize_3mf.py`, `live_test.py` (must not be edited; `selftest.py` drives
  them); `render_3mf.py` (CLAUDE.md's verification gate names it).
- Not measured: `mesh_fix.py` on a customer GLB (selftest fixtures only), and the trimesh `decal_refine.py` against
  the numpy port on a new mesh (COLOUR_CHAIN.md records them byte-identical on family #00025 v10).
- The four skills, README "Script reference" and CLAUDE.md ("State of the build", "Running it") now describe this
  order: JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks -> soles ->
  parts -> export -> gate -> preview -> base.

## Measured — before / after on past jobs (2026-12-02)

Method. "Before" is the file the owner received. "After" is that file's own finish labels sent through the new
shared tail only: `fig.py soles` -> `contacts.py specks` -> `fig.py export` (plan, print notes, `print_gate`) ->
`fig.py gate` -> `preview_sheets.py`. Nothing was re-coloured: the one shared colour cut is not built, so a full
rebuild from JOB.yaml could not be measured. Inputs were read from job folders; every output went to a scratch
folder and was deleted. JOB.yaml files were written in scratch (palette = the file's own hexes). Faces within one
interocular distance of each detected head were marked `designed`, so `specks` could not touch eyes.
Each replay took 4 to 7 minutes per job on this PC. Nothing was sliced (C: had 1.4-2.7 GB free).

| | Cap bust (semi-real, approved first time) | Hiker (Pixar) | Family #00025 (semi-real group) | Garland couple (Pixar) |
|---|---|---|---|---|
| Faces | 3.54 M | 2.12 M | 2.52 M | 2.03 M |
| Islands under 1.5 mm2 (mm2), before -> after | 9 (4.8) -> 5 (3.4) | 19 (7.4) -> 7 (2.9) | 72 (25.1) -> 10 (4.2) | 172 (22.8) -> 0, NOT VALID (see below) |
| Boundary in loose bits | 0.09 -> 0.07 % | 0.35 -> 0.11 % | 0.93 -> 0.14 % | 2.94 -> 0.06 %, not valid |
| Whole-model wiggle (rad/mm) | 0.206 -> 0.199 | 0.224 -> 0.228 | 0.243 -> 0.246 | 0.191 -> 0.195 |
| Soles contact (upright) | 71 -> 84 % (0.1 mm cut) | 73 -> 82 % (0.3 mm cut) | 98 %, no cut | 15 -> 88 % (0.6 mm cut) |
| Plan the delivered U1 file carries | 4 heads, no pause, tilted | 4 slots, no pause (colours merged in the U1 file) | 4 heads, no pause (red dot printed white) | 4 slots; gold and red were hand-painted |
| Plan from `fig.py export` on the finish colours | tilted, no pause, 0 mm2 paint | no plan at -34.5 (5 colours at one height), so upright with 3 pauses, 0 mm2 paint; narrowest window 0.32 mm (100.65-100.97) | tilted, 3 pauses on one head (white / red at 115.7, 124.2, 141.2 mm), 0 mm2 paint | exit 2, NO PLAN in either orientation (6 colours between 40.8 and 113.6 mm upright): the tool stops and prints the owner's options |
| `print_gate` (not sliced), before -> after | PASS -> PASS | FAIL -> FAIL, same check both times (1 enclosed island of 15 mm2 or more off a crease) | PASS -> PASS | PASS -> no file |
| Paint read back from the new 3MF == labels | yes | yes | yes | no file |
| `verify_3mf.py` on the new file | pass | pass | pass | no file |
| Objects of the delivered file still intact after the tail (`object_score init` on before, `check` on after) | 13 of 13 | 53 of 57 | 43 of 44 | not measured |
| `fig.py gate` failing lines, before -> after | 3 -> 1 | 4 -> 3 | 3 -> 2 | 3 -> no file |
| `preview_sheets.py` heads found without a measure file | 1 of 1 | 1 of 1 | 3 of 3 | 0 of 2 |

What the table shows:
- The tail removes specks without touching anything a customer would name on the two semi-realistic jobs
  (13 of 13, 43 of 44 objects), and it makes soles gluable (RULES 5.7) where the delivered files were not.
- It does NOT make edges smoother: whole-model wiggle is unchanged (within 0.007). Edge quality comes from the
  colour step and the designed contacts, which this replay could not exercise.
- Hiker: the 4 failing objects are 2 new black pieces of 2.7 mm2 at the feet (the sole cut's cap faces), one ragged
  edge and one 0.87 mm2 speck. The gate failure is in the delivered colours and needs the colour step.
- `fig.py export` reproduces the recorded answers: cap bust 4 heads tilted, hiker upright, garland no plan.
  Family #00025 differs from what was shipped: it keeps the red dot with 3 pauses where the shipped file printed it
  white with none. That is a choice for the owner (pauses against a white dot), not an error.
- `fig.py gate`: the lines that fail on the delivered files are "no circles.json", "no objects.json", "no read-back".
  After the tail the read-back passes and the objects check runs. The circles line still fails on every past job,
  because no past job has saved circles.

Not valid, or not measured, said plainly:
- Garland: head detection on the coloured render found 0 of 2 heads (they are turned 26 and -19 deg), so nothing was
  protected and `specks` merged 288 pieces, small eye details among them. Treat "0 islands" as a tool-limit finding:
  run `specks` only on a model that carries the `designed` array, or pass `--measure`. No file was exported, so no
  after-gate or after-preview exists for this job.
- Family #00025: 2 of 3 heads were protected (the detector found 3 on the U1 file, 2 on the finish file).
- Circles: no job except family 70th has a `circles.json`, so `circles.py check` could not be run on any of the four.
- No slice, no print, nothing opened in Snapmaker Orca. No owner has looked at any "after" file.
- Two sole measures disagree: `fig.py soles` reads 82 % on the cut hiker (triangles rasterised), `print_gate` reads
  72.8 % on the same file (its own count). `print_gate --base` could fail a part that `fig.py soles` passed. Open.
- The spool names in the scratch JOB.yaml files were the nearest shelf colour to each hex (navy came out as
  "Dark Brown"); only the hexes are from the delivered files.
- A full rebuild (labels, crease cut, contacts, face primitives from JOB.yaml) on these four jobs: not done.
  It needs `colour_cut.py`. So "leak-free in 1-2 rounds" is NOT shown by this benchmark.
- Found and fixed during the replay: print notes listed "Black -> Black" as a swap (commit a48b6ab).

### autocheck.py and regularize_labels.py (the executor's round-13 tools), measured on the same delivered files

`autocheck.py` (no `--fix`, default 6 views, face region protected) and `regularize_labels.py --radius 0.45`:

| | Cap bust | Hiker | Family #00025 | Garland (nothing protected) |
|---|---|---|---|---|
| autocheck findings on the delivered file | 252 (170 island, 82 strand) | 896 (467, 429) | 1795 (1225, 570) | 1424 (882, 542) |
| autocheck time | 46 s | 54 s | 112 s | 73 s |
| regularize: faces changed (mm2) | 1,329 (3.2) | 8,721 (90.4) | 527 (14.5) | 687 (9.4) |
| findings after regularize | 236 | 857 | 1807 | 1262 |
| islands under 1.5 mm2 after regularize | 9 (was 9) | 21 (was 19) | 70 (was 72) | 101 (was 172) |
| objects of the delivered file failing after regularize | 0 of 13 | 4 of 57 | 0 of 44 | 7 of 91 |

- **Precision is the problem.** The cap bust was approved on its first colour pass and autocheck reports 252
  findings on it. Of its 170 island findings, 35 lie on a 3-D piece under 0.6 mm2, and the whole model has only 8
  such pieces. Hiker: 467 island findings, 28 on a real 3-D piece (16 pieces). Most "islands" are parts of a larger
  3-D region that one view sees as separate.
- **Recall on the owner's circles** (family 70th `whole/final_cut.npz`, the model circled in round 13; read only):
  1370 findings (576 island, 793 strand, 1 jaggy); a finding within radius + 1 mm of the circle counts.
  Round 13: 14 of 17. Round 12: 37 of 66. Round 10: 24 of 31. Two cautions: 15.6 % of the model's surface lies within
  3 mm of some finding, so part of this is chance; and rounds 10 and 12 were circled on earlier models that are no
  longer on disk, so a hit there may be another defect at the same place.
- **A 3-D confirmation alone is not the fix.** Keeping only island findings that sit on a real 3-D piece under
  0.6 mm2, and strand findings seen from two or more angles, leaves 337 findings (2.7 % of the surface within 3 mm)
  and recall drops to 9 of 17, 17 of 66, 7 of 31. The owner's circles are mostly shape errors of 1-2 mm (hairline
  bumps, a strip, a wedge), not specks.
- **`autocheck.py --fix` harms a model.** Delivered hiker, 3 rounds: findings 1508 -> 2576, 43,332 faces changed,
  islands 19 (7.4 mm2) -> 518 (51.3 mm2), wiggle 0.224 -> 0.369, boundary in bits 0.35 -> 9.62 %, a navy object grew
  from about 617 to 899 mm2. Same direction as the executor's family run (2494 -> 4297). Do not use `--fix`.
- **`regularize_labels.py` at one global radius does little on a finished file** (findings down 0 to 11 %) and it
  damaged named objects where nothing protected them (hiker 4 of 57, garland 7 of 91: edges of small objects moved
  past the object-score limits, two black pieces of 21.7 mm2 appeared at the hiker's feet). With the face protected
  and few small objects it was harmless (cap bust 0 of 13, family 0 of 44).
- Not measured: `--design` (no front design map exists for the past jobs), `contact` findings (none were reported
  on any file; not checked why), the per-zone radii used on family 70th, and the cap bust under `--fix` (stopped).

Where they fit the default order (proposal, not yet a default):
`... contacts post -> regularize (zones, protect = designed) -> specks -> autocheck (measure only) -> soles ...`
- `regularize_labels.py` goes after the designed contacts and before `specks`, with `--protect` = the `designed`
  array that `contacts.py apply` writes plus the job's frame / button / buckle faces, and with `--zone` /
  `--only-labels` per pair (skin against hair, teeth), as on family 70th. Run `object_score.py check` right after
  it: any object that fails goes into the protect set or the zone is narrowed. No global radius by default.
- `specks` stays the only 3-D merge after designs.
- `autocheck.py` runs after `specks` as a REPORT (`--sheet` for the tiles). It is not a gate line yet and `--fix`
  stays off. It becomes a gate only when both numbers hold on the benchmark set: at most about 10 findings on the
  cap bust and the delivered hiker, and at least 90 % of the family 70th circles of the round being checked.

Next improvement target (owner, 2026-12-02: "auto check all and fix it, I want no leaks"):
1. Findings as 3-D objects, not pixels: group pixels of all views by the 3-D piece or boundary segment they lie on,
   count each once, and report its area, its width on the surface and the views that saw it.
2. Shape errors need a reference, because they are not specks: compare each boundary with (a) the designed front map
   from the approved art (`--design`; the owner's stated goal is to follow the art's colours and the geometry) and
   (b) the sculpt, as `object_score` does for listed objects (wiggle, rms, expected neighbours). A hairline bump is a
   boundary that leaves both.
3. Calibrate on the benchmark set above and keep the two numbers (findings on approved files, recall on circles)
   in this file for every change to the checker.
4. Fix in 3-D only (designed contacts, zone-limited regularize, speck merge), then re-measure. Image-space fixes
   carried to faces did not converge.
## Decided faces after small parts

The combined runner gives the crease cut, guarded leak repair and garment trace
the same `--decided MASK.npy` input. The mask is a one-dimensional boolean array
in the current NPZ face order. A true entry holds the face's material assignment.
The runner builds it from the small-parts edits grown by 0.6 mm and the forehead
mask. Keep that order through face-preserving stages and inherit the decision
on every child if a contour split adds faces.

This mask restricts paint edits. It lives beside the mesh, outside its
`protect` field. Autocheck and the release gate measure those faces normally.
The crease and garment CLIs also accept the older `--protect` spelling for the
external edit mask.
