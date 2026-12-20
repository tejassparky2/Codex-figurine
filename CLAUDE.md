# figurines — project context

> **"Read all" (owner command): read `docs/READ_ALL.md` fully, then every file in its must-read list, before doing anything else.**

> **ALL LESSONS (owner 2026-12-20 "don't keep forgetting"): `docs/LESSONS_ALL.md`** (every non-face lesson by stage + the
> BEFORE ANY ROUND / PRINT FILE pre-flight every brief copies) and **`docs/FACE_LESSONS.md`** (faces).

> **TOOLS + SPEED (owner 2026-12-20): `docs/READ_FIRST_TOOLS.md`** = which tool fixes which fault, the gates before
> pictures, the speed rules. Copy its sections 2-4 into EVERY worker brief. Never re-invent a method it lists.

> **LATEST HANDOFF (2026-12-20 ~02:15): read `docs/HANDOFF_2026-12-20.md` FIRST.** It has the printer state (kick girl
> printing, pause layer 520 Yellow -> Black), every order, the scarf lady job waiting for the owner's OK, and the rules
> broken most often lately. Start prompt to paste in a new account: `docs/START_PROMPT.md` (top block).

> **Several Claude sessions share this folder.** Read `SESSION_LOG.md` first.
> After every meaningful step, update it with what you did, what you learnt and
> what comes next, then commit it. Stage only specific paths.
>
> **Then push** (owner rule, 2026-12-02: "always push every method, every
> success, every failure, every finding to GitHub", and "push useful things:
> scripts, findings, improvements, rules, fixes, gates, pipelines, not models"):
> `git push origin master:figurines`. `origin` is
> https://github.com/tejassparky2/Codex-figurine, which is **public**, so never
> push keys, `.env`, customer photos or client inputs.
> Owner, 2026-12-03: "if this account hit limit i will continue with other account": after EVERY step the branch
> must be enough for a new account to continue (code, what worked, findings, fixes, open work, chat decisions).
> - Push: scripts, job notes and READMEs, SESSION_LOG, docs, gate and check reports, and the owner's requests and
>   decisions in `docs/OWNER_REQUESTS.md` (their words; raw transcripts stay local: email and customer names).
>   Job code and notes under `projects/` are tracked (`*.py`, `*.md`, `*.sh`, `*.txt`).
> - Never push: GLB/OBJ/STL/3MF, npz/npy, textures, renders, photos, G-code, Blender files.
> - Copy memory files into `docs/claude_memory/` when you change them.
> - `docs/DATA_MANIFEST.md` (`scripts/data_manifest.py`) lists what exists locally,
>   including every Tripo GLB, so nobody pays for a model twice.
> - Log what failed as well as what worked, with numbers.

## PERFECT COLOUR WORK (2026-12-15): continue from `docs/perfect_colour/HANDOFF_2026-12-15.md`
Face step, clay-line check, circle recall: paths, numbers, open list and the questions waiting for the owner.

## SIMPLE 3-STEP DEFAULT (owner 2026-12-14 "Yes"): `docs/SIMPLE_DEFAULT.md`
Body in one pass, face in one pass with the FIXED proven scripts (no new methods), one render round, then READY. Target ~3-4 h + one owner round; small leftovers the owner brushes in Orca.
**Every Pixar colour job starts with `python scripts/quick_start.py NEW_JOB --from couple|solo|group` and follows `docs/QUICK_PIXAR_RECIPE.md`** (owner 2026-12-17: "today's colors were quick and good please save this for future models").

## "MAKE PRINT FILE" = THE WHOLE CHAIN (owner 2026-12-17)
"leaks check and fix uncolored eged fix frglie fix all parts strong to ship and remove supporte and all our print settings and support paints".
Do all of it unasked: leak sheet + fixes -> fragile check + strength (hidden from the front) -> our settings (0.16 mm, tilt rule, easy supports, pauses)
-> support enforcers / blockers painted -> verify_3mf, ONE check_ready, leak sheet on the file's own paint -> pictures to the owner -> the file after his OK.
Read the job's log first: some gaps are his wishes (Krishna: the moustache must not join the beard).

## PICTURES AND CLAY (owner 2026-12-18)
- All pictures: `scripts/quick_render.py OUT mesh.npz --pal JOB.yaml` (1-2 s each; `--shot name:yaw:box`, `--clay`), never wait for Blender. Own working checks: add `--fast` (no shadows, 0.06-0.1 s; owner 2026-12-18); the lit mode is for pictures the owner or a customer sees. Forma was measured: slower, 200 000-face limit.
- **Clay follows paint**: paint drawn to match the art but off the sculpted line = smooth the leftover clay (`scripts/auto/clay_smooth.py`).

## PROVEN METHODS ARE THE DEFAULT (owner 2026-12-08: "Please don't keep forgetting things what we got from so many hard works and tries")
**`docs/PROVEN_METHODS.md`** lists what worked, per feature: glasses strength, eyes, jewellery, borders, pause plan,
print files. Every brief links it. Every worker applies every row without being asked. **`docs/SCRIPT_REGISTRY.md`** names the exact script per step (reuse what passed on >= 3 models; new code only for GAP rows; ~45 min time box). Every report ends with a row
table (done / not done + evidence + reason). Never downgrade a proven fix to "just report it".

## HANDOFF: open work on 2026-12-04 ~17:30 (read first if you are a new account)

**NEW ACCOUNT, START HERE (2026-12-04 late):** the method that fixed the family 70th (trace every feature to the
sculpt + cut along it; a coordinator + ONE worker on the live model) is written in **`docs/SCULPT_TRACE_METHOD.md`**.
Any session or agent may write model-specific code when it helps (owner). **Owner 2026-12-15: Fable 5.2 (`model: "fable"`) ONLY for hard tasks and building good shared tools; Opus 5.5 (`model: "opus", effort: "xhigh"`) runs everything else.** Earlier: worker as Opus xhigh instead of Fable,
because Fable uses all the usage at once. Start prompt for a new session: `docs/START_PROMPT.md`. **Every session starts with `git fetch origin; git merge origin/figurines`** (the other account may have pushed). The sections below the table are the older round-4 notes.

The owner moved to a second account (weekly limit 93 %). Everything is committed and pushed; models live only on this
PC. Owner's words: `docs/OWNER_REQUESTS.md`. Detail: the last entries of `SESSION_LOG.md`. Raw chat transcripts stay
local (`C:\Users\tejas\.claude\projects\C--Users-tejas-Documents-figurines\*.jsonl`).

### Order status (owner asked "All order ready to print?")
| Order | State |
|---|---|
| Teal bust 130 mm (`projects/teal_shirt_bust`) | PRINTED, owner 2026-12-05: "came out quick and good". Was printed from the owner's OWN painted project (1 stop, layer 458 = 73.3 mm at 0.16: head 4 Yellow -> Pure White, ~8 h 11 in). Do NOT rebuild it. |
| White tee + jeans 130 mm (`projects/white_tee_jeans`) | SENT `models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY.3mf`: 0 stops, support enforcer on the soles, 0.20/0.16 layers (6 h 18). Gate PASS. Owner approved the look (round 2). |
| Family 70th: grandpa, dad | printed |
| Family 70th: grandma | file sent (`models/parts/Family70-Grandma-U1.3mf`), STRAIGHT, 2 stops; pauses NOT in the file (heights in `models/parts/PRINT_NOTES.md`). Can be re-made READY: `tilt_project.py ... --tilt-x 0 --pause Z:HEAD ...`. |
| Family 70th: girl (0 stops), mom (0), boy (1) | NO READY files yet. Make them with `tilt_project.py` (-45, support base, all 0.16 mm). Mom: gate FAIL (soles 79.9 % < 80 %: plane-cut ~1 mm; designed stripes to declare). Boy: recompute the 1 pause at -45 (PRINT_NOTES says 58.00 mm, SESSION_LOG says window 42.3-52.6 at -45). |
| Family 70th: base | `base/out/Family70-base-U1.3mf`, flat, verify PASS. |
| Couple gown + sherwani 130 mm | ROUND r5u SENT 2026-12-04 late, waiting for the owner's OK (gate PASS, 29/29 fixtures, `models/parts_r5u/`, sheets `renders/r5u_*`). After OK: `tilt_project.py` READY files (-45, support base, all 0.16 mm, groom `--pause 76.17` T2 Yellow -> Pure White). Round history r4 -> r5u: SESSION_LOG. If more circles: docs/SCULPT_TRACE_METHOD.md section 3. |

### Couple round 4 (`projects/couple_gown_sherwani`; owner: "fix his beard and her eyes and theeth", then round 3 refused: "still not fixed ... do what you did for family of 7")
- Method = the one that worked on white_tee_jeans this week (owner OK in 1-2 rounds): designed features on a FRONT
  camera, then `decal_refine` at sub-triangle resolution. Tools to copy from `projects/white_tee_jeans/color/tools/`:
  `design_fig.py` (Pixar eyes RULES 4.9: opening from the texture eye component, lash 0.45 mm perpendicular, iris 0.52 x
  opening, catchlight 0.3 x iris at +0.42R/+0.42R, symmetric gaze; teeth = one crescent, deg-4 fit pinned at corners;
  brow pads), `grow_features.py`, `decal_refine.py`, `protect_fig.py`, `labview_bust.py`.
- The heads are TURNED, so round 4 works in a head frame: `color/r4/headcam.py NAME` (frames in `color/r4/frames.json`)
  maps x' = (p-o).right, y' = -(p-o).normal, z' = (p-o).up + 100, and renders printable.npz face ids at 80 px/mm
  -> `r4/NAME/ids.npy, tex.png, lab.png, tex_grid.png, lab_grid.png, labp.npy, frame.json` (labp = printable-face
  label = majority of the final_r2v children). Groom frame from `intake/measure.json` (person2). DONE: groom rendered.
  Bride: intake found no frame (person1): estimate origin/right/up/normal from her eyes in the texture, then render.
- Labels 0 skin #E6BAA8, 1 black, 2 white, 3 gold #FFCC33, 4 purple #854C83. Start mesh `color/whole/final_r2v.npz`
  (whole couple, 150 mm frame, 4.09 M faces, `parent` -> printable.npz faces which carry `rgb`). NOT ac/r3c (its beard
  redraw is what the owner refused).
- Groom target (art `approved/couple_v2.png`): short trimmed SOLID beard = jaw band from the sideburns, joined to the
  moustache at the mouth corners and covering the WHOLE chin below the lower lip (r3 left big skin patches on the chin
  sides and a thin goatee sliver: wrong); lower lip skin; smooth outer edge on the cheek; no stubble dots. Eyes: one
  catchlight (r3 had a doubled dot), clean lash. Brows: smooth pads.
- Bride target: Pixar eyes (r3 lashes were spiky blobs, ragged white rims), teeth one crescent (r3 teeth decal was OK),
  smooth hairline at the cheeks.
- Then: design -> transform the final mesh into the head frame -> decal_refine (`--cam X0 Z1 PPM` of that frame;
  windows: eyes with --levels 2, beard with --levels 1, two runs) -> transform the vertices back (M orthonormal:
  p = (q - [0,0,100]) @ M + o) -> `relabel_parts.py <new whole>.npz parts130_r2 parts130_r4` -> `fig.py export --tilt
  -45 --no-gate` -> `fig.py gate --slice` (declared.json holds the groom watch) -> verify_3mf -> `tilt_project.py` per
  part (groom had 1 pause at 76.39 mm T2 Yellow -> White in r3: re-read the new print-notes) -> preview_sheets -> send
  hero + face close-ups for the owner's OK before print files.
- Never fix autocheck "strands" on buttons (false positives, `cleanup.json` `_removed`). autocheck --fix with a protect
  mask wrecked both eyes in r3 (discarded).

### Couple round 4 progress (2026-12-04 ~18:00, owner: "they looks so jagged and both pupil white dot should be looking same side as art"; circled the chin skin patches: "art has hair here but model don't")
- Catchlight on the art's side: UPPER LEFT on both eyes of both people (`catch_side: -1` in `color/r4/design.json`).
- DONE designs (`color/r4/design_head.py NAME`, params `r4/design.json`, output `r4/NAME/cls.npy`, `design_grid.png`):
  groom = solid beard over the whole chin (lips = two designed arcs, RULES 4.3), brows re-smoothed, eyes RULES 4.9;
  bride frame computed from her irises + face normal (`r4/frames.json` bride), eyes traced from the texture sclera in an
  ellipse round each iris (`eye_from_tex`, `eye_ellipse`, `lid_smooth`), irises at the texture iris (`iris_at_tex`),
  teeth crescent. Tried and FAILED on the bride: label-component openings (white wings in the lash flicks); lips by
  pinkness (G-B) on the groom (lips too thin, beard climbed the cheeks); a 1.2 mm closing at 80 px/mm (minutes: now
  done at 20 px/mm); smoothing inside a box (cut rectangles into the hair: smooth on the whole image, apply in the box).
- Paint order (decal_refine cannot run on the whole mesh before relabel_parts: relabel needs identical triangles):
  1 `r4/apply.py whole/final_r2v.npz whole/final_r4a.npz` (levels 0 repaint per head) ->
  2 `relabel_parts.py whole/final_r4a.npz parts130_r2 parts130_r4a` (prints the z shift DZ) ->
  3 `r4/part_decal.py parts130_r4a parts130_r4 DZ` (eyes + teeth at --levels 2 per part, protect mask) ->
  4 export / gate / verify / tilt_project (all 0.16 mm, support base) / preview_sheets.
  ACTUAL run: step 3 (part_decal, --levels 2) was DROPPED: face triangles are already 0.035 mm median at print size and
  it made 6.4 M / 5.9 M-face parts; `r4/protect_parts.py` adds the protect mask instead. Gate r4a FAILED: groom 26
  leaks / bride 5 (r3: 14 / 4), mostly strands on sideburns, ear rims and eye corners seen at 40-90 deg (the camera
  smears the design on grazing faces) + 3 button islands (false positives). Fix in test: `r4/revert_grazing.py`
  (grazing faces cos < 0.45 back to r2 labels) -> final_r4b -> parts130_r4b -> parts130_r4 -> `r4/run_r4.sh`
  (log color/r4/run_r4b.log). Bride teeth boundary check (objects.json) also FAILED: wiggle 0.37 rad/mm, 1 island.
- Dot (owner's assistant) finding, NOT fixed: an art-vs-model agreement checker ignores mismatches within 0.35 mm of
  ANY edge, including edges made by the bad paint itself, so a streak thinner than ~0.7 mm escapes. Fix: build the
  tolerance band from the target (art) edges only; add the boy's blue streak behind the glasses as a fixture (clean
  passes, streaked fails). Find the script with `grep -rn edge_tol_mm` (not in scripts/; likely Codex-figurine).

### New owner rules on 2026-12-04 (all in docs/RULES.md)
- Sizes 130 / 150 / 180 mm only, never 120 (9.12). `fig.py export` does not scale: scale the npz, circles.json and
  declared.json first. Areas grow x1.17 from 120 to 130: islands just under 0.5 mm2 cross the gate limit; declare them
  only when they are real geometry (bust lip corner, jeans forearm gap), with the reason.
- Tilted files: support ENFORCER painted on the base (5.12). `tilt_project.py` does it by default (`--support-base 2`).
- Layers: **0.16 mm for the whole print** (5.13, owner 2026-12-05: "from now let all print in 0.16 only by saving 1 hours quality getting loss"). `tilt_project.py`
  default `--layer 0.16`; `--fine-from` (the retired 0.20 body / 0.16 face split, jeans 7 h 25 -> 6 h 18) is refused
  unless `--mixed-layers`.
- Never rebuild a file the owner already painted and started.
- Why 11 h for the 130 mm bust: 697 head changes + 743 layers at 0.16 + a big solid bust (tower 36.5 g).

### READY file tool
`projects/family_70th_birthday/color/tools_ac/tilt_project.py part.3mf <owner project>.3mf out.3mf --tilt-x -45
[--pause Z:HEAD ...] [--layer 0.16] [--support-base MM]`; owner template = `projects/family_70th_birthday/models/parts/
Family70-Grandpa-U1.3mf`. Check by slicing headless: `"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe" --slice 0
--outputdir OUT file.3mf` (plate_1.gcode with the owner's settings; 2-5 min).
**Every READY file before sending:** `python scripts/check_ready.py READY.3mf --expect Z:HEAD ...` (slices it; FAILS if the
M600s do not match the planned pauses or any layer is not 0.16 mm; prints the minute of each pause; warns on lost
tree-support branches). Added 2026-12-05 after Dot found pauses could vanish silently.

Photo → Pixar render → 3D model → coloured multi-filament 3MF for printing.

Built from a pipeline specification (the "document"). `README.md` is the full
spec. `docs/auto_coloring.md` is the experiment log — the measured "why" behind
every tuning knob. `skills/` holds four procedure skills that carry the negative
results; **move them to `.claude/skills/` so they load automatically** (see
"First actions" below).

## Two hard gates — do not cross either one silently

1. **Approval gate, end of Stage 2.** Stages 1–2 are cheap fal.ai image
   generation. Stage 3 spends real Tripo credits (~35/model). Never run a Tripo
   command until a human has approved a specific render. The approved file goes
   in `projects/<slug>/approved/`, and that folder is the sole input to Stage 3.
   `live_test.py --stage 3456` refuses to start if it is empty — that refusal is
   a feature, not an obstacle to route around.
2. **Verification gate, Stage 5.** A coloured 3MF that passes every
   programmatic check can still open blank or wrongly-coloured in the slicer.
   `render_3mf.py` and `verify_3mf.py` both run, every time, on every file.

## Cost model — where to spend effort

Tripo generation is the only expensive step and is **run once per image**; its
artefacts are cached on disk (`<n>_tasks.json`, `<n>_textured.glb`,
`<n>_geometry.3mf`) and re-used. Colour tuning is free and local — iterate
there endlessly. **Never delete `<n>_tasks.json`**: Tripo has no task-listing
endpoint, so an id that never reached disk is a paid-for orphan.

## State of the build

**Default workflow = Workflow V2 (2026-12-02).** Rules: `docs/RULES.md`. Design:
`docs/WORKFLOW_V2.md`. Tools, measurements and limits: `pipeline/README.md`.
Order of every job: JOB.yaml → intake → plan → colour → contacts pre → crease cut →
contacts post → specks → soles → parts → export → gate → preview → base.
Shared and tested: `fig.py` (JOB.yaml, measure, plan, soles, parts, export, gate,
base), `intake.py`, `mesh_fix.py`, `contacts.py`, `face_primitives.py`,
`circles.py`, `object_score.py`, `kit.py`, `export_paint.py`, `preview_sheets.py`.
Still job code: the colour labels and the crease cut (the one shared colour cut is
not built). Retired P1/P2 tools are in `scripts/legacy/`; a stub at each old path
keeps old commands and imports working. `scripts/` is the one source: do not copy
`prep_glb.py`, `repair.py`, `orient.py` or `decal_refine.py` from an old job folder.

**Verified offline** — six selftests, no keys, no network, no credits (counts on
2026-12-02): `selftest.py` 25, `selftest_p2.py` 105, `selftest_gate.py` 17,
`selftest_pipeline.py` 98 (GPU cases skip without a GL context),
`selftest_build.py` 49, `selftest_consolidate.py` 25, `selftest_fragile.py` 32 (2026-12-03, incl. `--front-hidden` and the deep-rim sheet skeleton; its slice cases skip without Orca). `selftest.py` covers the 3MF round trip in both encodings, GLB
parsing and texture sampling, the whole Stage 4 colour path, `--black-chroma`
taking black from 41.5% → 14.6% on a fixture built to reproduce the
ambient-occlusion defect, `--open` removing thin bands while keeping thick ones,
the part-space→mm global affine recovering a rotated up-axis at 0.0000 mm with
100% verbatim paint transfer, the bare-3MF hard stop, and `verify_3mf.py`
rejecting a file with an emptied `<build>`.

**Live API status (updated 2026-11-30).** The pipeline was built in a cloud
sandbox that could not reach `*.fal.run` or `*.tripo3d.ai`. On this machine:

- **Tripo API key returns 403**, so `scripts/tripo.py` / `image_to_3d.py` are
  still unproven live. Generation runs through the Tripo Studio web account
  (memory: figurines-live-api-status). The quick-upload endpoint
  (`POST /v2/openapi/upload`) is still unconfirmed.
- **Tripo segmentation model choice.** `/v3/mesh/segment` takes `"model"`:
  `v1.0-20250506` (geometric, the API default) or `v2.0-20260430` (beta,
  semantic, takes `segmentation_granularity` and an optional `ref_image`). A
  Codex research note quoted the docs saying v1 "stops working on December 1,
  2026"; the docs page fetched on 2026-11-30 no longer shows any date.
  `segment_paint_3mf.py --seg-model` pins it explicitly; if v1 starts failing,
  switch to v2.
- **`paint_color` codes are confirmed.** `mesh3mf.PAINT_CODES`
  (`4, 8, 0C, 1C, 2C, …`) matches OrcaSlicer `TriangleSelector.cpp`
  (checked 2026-11-30). Never deliver colorgroup: Snapmaker Orca imports it
  uncoloured.

Research behind the improvement plan: `reports/Figurine colouring pipeline improvements.md`.

## Architecture note

Deliberately **no `trimesh` dependency** in the pipeline proper. The two
encodings that matter — `<m:colorgroup>` per-triangle indices and Bambu's
`paint_color` — are dropped by every general mesh loader, and the pipeline needs
`process=False` semantics throughout (re-welding vertices invents
non-watertightness, and can cause it). So 3MF and GLB handling is implemented
directly on numpy/scipy/Pillow in `mesh3mf.py`, `glbread.py`, `glbwrite.py`,
`meshutil.py`. `trimesh` is used in exactly one place — `verify_3mf.py`, as an
*independent second opinion* on whether a file actually loads. Keep it that way.

## Running it

```powershell
# one-time
python -m pip install -r scripts\requirements.txt
Set-Content .env "FAL_KEY=<key>"          # Claude cannot write .env for you
Add-Content .env "TRIPO_API_KEY=<key>"

$py = "C:\Users\tejas\.venvs\e3d\Scripts\python.exe"     # the venv every V2 tool runs in
foreach ($t in "selftest","selftest_p2","selftest_gate","selftest_pipeline","selftest_build","selftest_consolidate","selftest_fragile") { & $py scripts\$t.py }

# a job (default workflow; the full command list is README.md § Script reference)
$J = "projects\<job>"
& $py scripts\fig.py init $J --product figure_group --style pixar --height 150   # JOB.yaml
& $py scripts\fig.py validate $J\JOB.yaml
#   -> art, owner approves the render AND the Tripo spend; GLB saved to $J\models\
& $py scripts\fig.py measure $J\JOB.yaml $J\models\x.glb $J\intake              # intake
& $py scripts\fig.py plan $J\JOB.yaml rough_or_final.3mf                         # plan before colouring
#   colour -> contacts.py --stage pre -> crease cut -> face_primitives.py + contacts.py --stage post -> contacts.py specks
& $py scripts\fig.py parts $J\JOB.yaml final.npz parts\ --person person.npy --soles   # or: fig.py soles
& $py scripts\fig.py export $J\JOB.yaml $J\models\parts\ (gci parts\*.npz).FullName --slice
& $py scripts\fig.py gate $J\JOB.yaml (gci $J\models\parts\*.3mf).FullName --npz (gci parts\*.npz).FullName --slice
& $py scripts\preview_sheets.py (gci $J\models\parts\*.3mf).FullName -o $J\renders --measure $J\intake\measure.json
& $py scripts\fig.py base $J\JOB.yaml $J\base --figure (gci parts\*.npz).FullName --render

# old path (P1/P2 texture router), still runnable
python scripts\live_test.py --stage 12    # Stages 1-2, cents, stops at the gate
#   -> projects\livetest\review.pdf ; copy chosen PNG into approved\
python scripts\live_test.py --stage 3456  # Stages 3-6, SPENDS CREDITS
```

`live_test.py` drives the real CLIs with the exact flags the document
specifies — it is a driver, not a reimplementation. It uses whatever photos are
already in `projects/<slug>/input/`, and generates a synthetic portrait of a
fictional person only if that folder is empty.

Individual scripts are documented in `README.md` § Script reference and
`pipeline/README.md`, and every one has a real `--help`. The four skills in
`.claude/skills/` describe the same default workflow.

## Conventions

- Heights: ONLY 130, 150 or 180 mm (+ 200 mm for semi-realistic full body, owner 2026-12-07) (owner 2026-12-04: "We don't do 120mm our options are 130 150 180"); ask which
  when the job does not say. Never 120. `fig.py export` does not scale: scale the final npz first (RULES 9.12).
- Every script is idempotent — existing outputs are skipped; delete a file to
  regenerate it.
- `projects/` and `archive/` are gitignored. **Anything worth keeping
  permanently goes into `docs/auto_coloring.md` or a skill file**, never only
  into a project folder. Per job, write `projects/<slug>/README.md` with the
  palette, the exact commands used, and any deviations.
- Always pass `--obj` when colourising. Never ship `--encoding basematerials` —
  it shows no colour in Bambu.
- Never sign off on colour with `colorize_3mf.py --preview`; it fakes speckle
  that is not in the model. Use `render_3mf.py`.

## Handoff reporting

Every delivered file gets `verify_3mf.py` and `print_gate.py --slice` run on
it (the gate slices with OrcaSlicer 2.4.2 from the command line and checks the
G-code; EXP-094), and the report states:
path, height and W×D×H, filament count **with the hex list**, watertight/open
edges/body count, face distribution percentages, the `_views.png` render, **any
deviation from the approved art**, and **which checks were actually run** —
including saying plainly if the file has not been opened in a slicer.

## First actions in a fresh session

1. `Move-Item skills .claude\skills` (create `.claude` first) so the four
   procedure skills load automatically. Remote tools were blocked from writing
   into `.claude`, which is the only reason they are not already there.
2. Read `HANDOFF.md` for the live-test state and what is still unproven.
3. Before changing anything in the geometry or colour code, run
   `python scripts\selftest.py`; re-run it after.

## Print orientation: TILTED face-up (owner rule, 2026-11-22 / 2026-11-27)
- **The owner prints every figurine tilted back about the X axis, face to the sky,** so tree supports never touch the face (support marks on a face cannot be cleaned). He now tilts about **−45°** (was −34.5° until 2026-12-03; the hiker was sliced at −53°); `pipeline/rules.py TILT_DEG`, the JOB.yaml template and the gate slice (0.16 mm preset) follow it. Ask for the angle, or detect it from his G-code.
- **If the tilt makes the pause/swap plan impossible, print straight (upright)** (owner rule, 2026-12-01). Check the tilt first; when no 4-head pause plan exists at the tilt, plan upright, and say so in the print notes.
- **Tilt only when the tilted print needs 0, 1 or 2 stops; with more, print straight** (owner rule, 2026-12-03:
  "1 to no pause let's tilt so support won't grow on face more then 2 pause let it print straight", then "2 stops:
  tilt"). The owner now tilts about 45°. Count STOPS (swaps whose height windows overlap
  share one stop: `pause_plan.count_stops`), from a planner that minimises swaps (`assign_heads_min_pauses`; the
  greedy one over-counts: boy at 45° showed 2 swaps where 1 is enough). Family 70th: grandma straight (5 pauses),
  the other five tilted.
- **Tilted files get a support enforcer painted on the base** (owner rule, 2026-12-04: "for tilted models always paint
  support like this so it prints right being tilted", with the bust's flat bottom painted green in Orca). Tilted, the
  flat bottom or the soles face the plate at 45 deg. `tilt_project.py` paints it by default (`--support-base 2.0`).
- **Several people: ONE PIECE exactly as Tripo made it; NEVER split without asking the owner** (owner 2026-12-05: "But who said you to split never split before asking me").
  Couples and the family of 3 were always one piece; only the 6-person family was split. Plan pauses on the whole piece
  (turn about Z x tilt scan if needed: `projects/couple_gown_sherwani/tools/orient_scan.py`); if nothing works, ask.
  Split only for big models (6-person family) or when no pause plan exists, and only after the owner says yes.
- RETIRED (needs the owner's OK each time): split per person and glue on the base (2026-12-01). Use whichever split is better: our local per-person segmentation, or Tripo mesh segmentation (the owner allows it when ours does not work well).
- **Every pause and head-swap plan is computed at the tilted Z.** Rotate the mesh by the tilt, recompute each colour's Z range, then assign heads and pause heights. Upright pause heights are wrong once the model is tilted: leaning back raises the front and lowers the back.
- **Feasibility check before promising a plan:**
  - Count the colours present at every height, with a 0.3 mm margin. With 4 heads, more than 4 colours at one height means **no pause plan exists at that tilt**.
  - Example: the hiker at −34.5° has skin (hands), grey (mat), navy, blue and black all between 58 and 74 mm.
  - Then tell the owner which colours collide, and offer:
    - (a) merge the smallest colliding colour into one already loaded at that height (hiker: mat and scarf print blue, or straps and shoes print navy; either works with one pause);
    - (b) a smaller tilt;
    - (c) upright, with support blockers painted on the face or supports set to "on build plate only".
- **When the owner sends a G-code:**
  - Detect the tilt and the scale by matching each head's model-extrusion Z range against the 3MF (within about 0.3 mm). The hiker G-code matched 0.86 scale at −53°.
  - Grep for the pauses (Orca "Add pause" writes `machine_pause_gcode`, M600 on the U1). Report any missing pause.
- **Print notes always state the tilt angle and the pause heights for that tilt.** Design the colour → head plan for the tilt from the start of colouring, not after slicing.

## Fragile parts: glasses and anything thin (owner rule, 2026-12-02)
- Every file with glasses, fingers, staffs, strands or other thin features goes through the **fragile parts gate**
  (`scripts/fragile_gate.py`, or `fig.py gate --fragile --slice`, with supports, at the print tilt).
- If it fails, `scripts/fragile_fix.py` can strengthen glasses, but it is **experimental**: it can show black between
  brow and rim from the front. Owner OK on renders before shipping its output.
- Never answer "is it strong enough?" by comparing with an earlier print: three glasses prints broke or failed.
- What worked, what failed, the numbers and the thresholds: **`docs/FRAGILE_PARTS.md`**.

## Hand-painting: avoid it (owner rule, 2026-12-01)
- Design every colour plan for **zero hand-painting**.
- Before leaving any colour to paint, in this order:
  1. add pause swaps at the print tilt (`pause_plan.py`), for the whole model / all people on one plate (owner 2026-12-05);
  2. re-plan the turn/tilt of the whole piece; 3. only then ASK the owner (never split without his OK, 2026-12-05);
  3. re-plan the tilt or a part's orientation;
  4. merge into a shelf colour, only with the owner's OK.
- Paint only what is still left, and state its area in mm² in the print notes.
