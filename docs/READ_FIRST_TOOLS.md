# READ FIRST: which tool fixes which fault, and how fast (one page)

> **ALL OTHER LESSONS: `docs/LESSONS_ALL.md`** = every non-face lesson by stage (art, Tripo, colour, edges, strength, glue, tilt, pauses, settings, print-file chain, pictures, printers, website, git, agents, speed) + the 15-line "BEFORE ANY ROUND / BEFORE ANY PRINT FILE" pre-flight that every brief copies.

> **FACES: `docs/FACE_LESSONS.md`** = every face lesson (eyes, iris size/gaze, lashes, corners, brows, teeth, hairline, checks) + the 10-line "BEFORE ANY FACE ROUND" pre-flight that every face brief copies.

Owner 2026-12-20: "please go through all I made in another account all md tools we made build everything" and "We already
made it speed". Every session and EVERY worker brief starts from this page. Details: `SCRIPT_REGISTRY.md` (exact file per
step), `PROVEN_METHODS.md` (how each feature is done), `SPEED.md` (measured speed-ups). Never invent a method a row below covers.

## 1. Pick the recipe by style (caps the effort)
| Job | Recipe | Target |
|---|---|---|
| Pixar (chibi) | `scripts/quick_start.py NEW --from couple|solo|group` + `QUICK_PIXAR_RECIPE.md` | first pictures 22-37 min |
| Semi-realistic | `SIMPLE_DEFAULT.md` (body one pass, face one pass with the FIXED semi-real scripts, one render round) | ~3-4 h + one owner round |
| Anime | `ANIME_METHOD.md` | |
| Body first pass, any style | `scripts/auto/partmap.py` (6-8 min GPU, free; semi-real 2-8 % off: `PARTMAP_SEMIREAL.md`) | |

## 2. Fault -> tool (the owner's usual complaints)
| Owner says / fault | Tool (run as-is, change only numbers) |
|---|---|
| "uncoloured edges" / bare strip at a fold | `scripts/qa/bare_edge.py --bare --sheet` on EVERY head EVERY round, `--fix` or `color_r1/tools/bare_apply.py`; hair tips, brow ends: `projects/birthday_dad_three_men/ready/c1_trace.py` |
| **any marked spot** (owner circle, or a fault from `auto_review.py`) | `scripts/qa/spot_fix.py sheet` (close-ups with a ruler, hidden spots left out) -> picks.json with 3-6 points "this pixel is this colour" -> `spot_fix.py apply` (border goes into the fold, before / after sheet, 5 s). In a finished print file: `scripts/patch3mf.py` |
| **every new model, start to pictures** | `docs/FAST_COLOUR_METHOD.md`, started with `scripts/quick_start.py JOB` |
| thin light rim along hair / beard / brows / beads, raw jagged borders | `scripts/auto/edge_finish.py` (LAST step, after the review; specks, smooth cut, 0.10 mm over the fold), then `scripts/qa/before_after.py` |
| "one last check, all angles, zoomed" before a print file | `scripts/qa/zoom_sweep.py MESH OUTDIR --pal` (16 views, gap-free tiles, place in mm on each) and LOOK at every sheet |
| the spots the eye lets pass (owner 2026-12-23 "Why this didn't got catched?") | `scripts/qa/off_fold.py MESH.npz --pal ..` BEFORE every print file: list of colour edges that are not on a sculpted fold + tiny patches; repair or answer EVERY row |
| a face that differs from the approved picture (owner 2026-12-23, dog Muffin) | `scripts/qa/art_face.py MESH ART --pal --lm --box --out` on EVERY face, animals too, before the first pictures: lists every patch where the picture shows another colour (4+ points seen in both) |
| 3MF over 30 MiB | `scripts/zip_tight.py IN OUT`, then verify_3mf on OUT |
| disk full | `scripts/clean_printed.py` = exact list of printed jobs' files; `--delete LIST --yes` only after his yes |
| a colour must change at a height so 4 heads are enough (beads, buttons) | `scripts/auto/height_recolour.py IN OUT --pal --rule "brown>black:69.28-200"`: cuts the mesh exactly on a layer line (n x 0.16 when upright), closed mesh; then `export_paint.py --to-slot` + `--pause` on the next layer |
| painted part -> READY file | `[PART=Name-U1.3mf] scripts/print_chain.sh WORKDIR OUT.3mf TILT "Z:HEAD ..."` (template, tilt, pauses, easy supports, tower left, verify, one slice, plate map, line check, supports on the model); then `qa/readback.py`, `qa/float_check.py`, `fragile_gate.py --slice --gcode-dir` |
| new website order without a job | `scripts/publish_file.py link JOB "Name" --order N --size MM`, then `set` |
| wrong colour in HIDDEN places (skin inside curls, pale collar lining, border beside the fold) | `scripts/auto/hidden_solve.py IN OUT --pal ..` (2027-01-01, 24 s on 1.9 M triangles): looks at every triangle from 24 sides; what is hardly seen takes the colour the sculpted folds give it. Family bust: borders in a fold 86 -> 95 %, ~30 review spots gone in one run. Run it after the eyes, before `edge_finish.py` |
| a new model's BODY | `scripts/auto/tex_cut.py IN OUT colours.json` (17-19 s), then `scripts/qa/pieces.py` for stray patches |
| a WHOLE PART in the wrong colour (ear, cuff, shoe heel) | `spot_fix.py sheet`, 3-7 points per colour, `apply --keep 0.002 --pin .25-.7` |
| designed EYES (both styles) | `scripts/auto/eye_cut.py` (coordinates read off a spot_fix sheet); lash comb first with `scripts/auto/lash_membrane.py` |
| a small part before it goes to a printer | `scripts/qa/first_layer.py plate_1.gcode`: is the brim really drawn, what holds the part |
| what bare_edge leaves; a tooth / lash corner / cuff half coloured | `scripts/fold_pick.py` (pick 2 colours on a zoom picture, border = the sculpted fold) |
| "pupils same size" | `projects/scarf_lady_labrador/split8/h_iris.py` + `eyes.py`: one circle, ONE face direction for both eyes, then measure width x height |
| small leaks nobody listed; colour edge on flat clay | `projects/scarf_lady_labrador/color_v8/tools/v32_islands.py MESH --sheet` (every small one-colour island) + `projects/scarf_lady_labrador/color_v8/tools/v31_flatedge.py MESH OUT --min 0.6` (target 0); EVERY round (2026-12-22: ~20 real leaks the others missed) |
| leak on a rounded finger, a curl's underside, behind a handle (picture checkers say clean) | `projects/scarf_lady_labrador/color_v8/tools/v43_meshflat.py MESH OUT` (on the mesh, ~12 min, BEFORE sending; v31_flatedge misses these) + `projects/scarf_lady_labrador/color_v8/tools/subset.py` (cut the mesh open and look at the hidden side) + `projects/scarf_lady_labrador/color_v8/tools/spots.sh` (paint over clay for a list of spots) |
| two parts meet in a groove, paint off the groove | `projects/scarf_lady_labrador/color_v8/tools/v34_surf.py` (seeds per colour on a grid picture `projects/scarf_lady_labrador/color_v8/tools/grid3.sh`, contest along the surface; always limit with `near` / `only`); one soft edge = `projects/scarf_lady_labrador/color_v8/tools/v37_linecut.py` (exact spline cut) |
| missing / broken arm on one person | `projects/family_four_heart/arms_fix/arm_pieces.py boy` (push-on forearm, socket cut to the stub, GPU 0.1 mm grid) + `grip.py` (how much is gripped); whole new arm on the body: `mom2.py --arm` -> `hem.py` -> `hem_line.py` (`all.sh`, 38 s) |
| one nick / fleck in a face close-up | `projects/scarf_lady_labrador/color_v8/tools/v37_linecut.py` with a 5-point line whose view centre lies ON the surface (a centre 7 mm behind cut nothing), or `v55_islands.py IN OUT 0.35 --at=x,y,z,mm2`; look with `tools/big.sh` (paint beside clay) |
| "leaks" | `scripts/qa/leak_sheet.py` (clay beside paint, every head, above + below) before pictures AND before print files; `scripts/colour_cleanup.py` for specks |
| jagged / saw-tooth edge | `scripts/auto/clay_snap.py --reach .9 --skeleton .7` then `scripts/auto/edge_cut.py` (`crease_deg=181, valley_k0=0`) |
| "eyebrows not following clay" | whole sculpted pad: semi-real `couple_green_saree/color_v8/port_r1j` j1 -> j2 -> j3; `couple_gown_sherwani/color_r8/s_brows2.py`; ends traced with c1_trace |
| hairline / temples ragged or pale rim | `color_v8/port_r1j/k7_crease_fix.py` (semi-real); `face_features.py --parts wall` (hair wall); check `scripts/qa/face_gate.py` |
| eyes (semi-real) | `color_v8/port_r1g/pg1_design.py` (+pg2, pg3, q4_corners); gate `scripts/qa/eye_rules.py` |
| eyes (Pixar) | `beach_couple_wave/color_r1/tools/heads.py` + `fgrid.py` + `f_face.py` (RULES 4.9) |
| SEMI-REAL sculpted lash comb (teeth) -> specks, skin between teeth | bust r3m (owner OK 2026-12-16): `projects/couple_bust_glasses_saree/color_r3m/tools/m1_membrane.py` (smooth the comb into a bevel, positions only) then `m2_band.py IN OUT 0.6 12` (one geodesic 0.6 mm black band, cut). NEVER paint the teeth one by one (scarf lady r5: specks every round) |
| SEMI-REAL hairline / temple wall painted skin, ragged | bust r3j: `projects/couple_bust_glasses_saree/color_r3j/tools/j4_wall.py` + `j5_hair.py` (gate wall findings 0) |
| skin on lashes / ragged lashes | `beach_couple_wave/color_r1/tools/d_lash.py`; gate `scripts/qa/lash_shelf.py` |
| paint off the sculpted line | `scripts/auto/clay_smooth.py` (clay follows paint) |
| one small area to redo | `scripts/auto/retouch.py look / apply` |
| beads, studs, strands one colour | `scripts/qa/bump_gate.py`, `scripts/qa/strand_gate.py` (`--fix`) |
| colour fix in a READY file | `scripts/patch3mf.py` (never re-export) |
| glasses, thin parts | `fragile_gate.py`; rims `three_men/ready/s2_rims.py`; earrings `couple_bust_glasses_saree/ready/a6_keel.py` |
| split model fit | `scripts/qa/glue_ready.py` (joint_path -> joint_relief -> joint_exact) |

## 3. Gates before ANY picture goes to the owner
`bare_edge.py` (every head) + `leak_sheet.py` + `scripts/clay_check.py` (exit 2 = HOLD) + `eye_rules.py` (semi-real) + open edges 0.
Pictures: `scripts/quick_render.py` (lit for the owner; `--fast` for own checks). Front, +-35, +-60, above, every head + 4 sides, on white.

## 4. Speed rules (put them in every worker brief)
- Copy the last good job's tools (`quick_start.py`); no new scripts unless a row above failed on this model (say how, with numbers).
- Time box ~45 min per round, checkpoint picture at ~20 min; at the box deliver what exists WITH the gate results.
- Sub-0.5 mm2 leftovers and anything a 0.4 mm nozzle will not print: list, don't chase (owner brushes them in Orca).
- `quick_render.py --fast` (0.1 s) for own looks, never Blender. Heavy steps in the background, in parallel.
- `scripts/speed.py` (GPU, all cores, crop/splice) for whole-mesh maths; `scripts/ready_checks.py` for all READY checks at once.
- The session does the work itself (Opus 5.6); Fable only if the owner asks (2026-12-20).

## 5. Print file (after the owner's OK only) = the whole chain
leak_sheet + fixes -> fragile + strength hidden from the front -> `scripts/qa/up_or_tilt.py` -> tilt_project (0.16 mm, support
base, pauses in his awake hours via `pause_time.py`) -> support paint -> `ready_checks.py` (verify, check_ready, readback) ->
pictures -> his OK -> `publish_file.py set`.

**Designed objects in several colours on the A1 (2026-12-23, clock):** one closed body per colour -> `scripts/a1_volumes_project.py` (no paint, exact borders); look at the result with `scripts/qa/printed_view.py plate_1.gcode OUT.png` before any picture is sent. Fewest glued parts first: ask what must move; a show piece can be one print.

| Torn hairline / lash / lip line, bare mouth or eye corner (owner 2026-12-24) | find: `scripts/qa/face_lines.py` (every face, every row answered, `check_ready.py --faces`); his circles -> places: `scripts/qa/circle_spots.py`; repair: `scripts/auto/poly_paint.py` | scarf lady v8 |
