# figurines — project context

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

## HANDOFF: open work on 2026-12-03 night (read first if you are a new account)

The account was about to hit its limit. Everything below is committed and pushed; models live only on this PC.
Raw chat transcripts are local only (too large to export, 619 MB):
`C:\Users\tejas\.claude\projects\C--Users-tejas-Documents-figurines\*.jsonl`. The memory folder next to them
(`memory/`, copy in `docs/claude_memory/`) carries over on this PC. Owner's words: `docs/OWNER_REQUESTS.md`.
Latest detail: the last entries of `SESSION_LOG.md`.

**1. Family 70th birthday** (`projects/family_70th_birthday/`, print notes `models/parts/PRINT_NOTES.md`)
- Six parts on a Snapmaker U1 (4 heads), glued on a base. Owner prints them one by one.
- **Grandpa:** the first print FAILED. The skin filament (head 2) tangled at about 50 mm on the plate, and the
  printer did not warn. The pocket hand and the whole face/neck came out missing; the file is fine.
  - Owner is reprinting from their OWN project `models/parts/Family70-Grandpa-U1.3mf`, which they saved at 13:05:
    tilt about -44 deg X / 11 deg Y, 0.16 mm, tree supports.
  - It has one pause at layer 580 (92.84 mm), about 6 h 35 min in: head 3 Light blue -> Pure White. Total 9 h 23 min.
  - The G-code they printed first (`Downloads/Family70-Grandpa_PLA_9h22m.gcode`, 12:55) had NO pause in it.
- **Dad:** sent `models/parts/print_ready/Family70-Dad-U1-tilt45-READY.3mf`, ready to slice.
  - Made by `color/tools_ac/tilt_project.py`: the owner's own settings, -45 deg face up, 0 pauses.
  - Owner sliced it: 7 h 34 min, 93 g. Gate PASS; fragile gate at -45 deg PASS.
  - The flat patch on his shorts is the girl's glue face.
- **Grandma:** sent `Family70-Grandma-U1.3mf` (stronger glasses). Prints STRAIGHT with 2 stops:
  - ~16.8 mm: T0 Silver -> Red;
  - ~90.5 mm: T0 -> Silver and T3 Gold -> Black.
- **Not printed yet:** girl (0 stops), mom (0), boy (1 stop at 44-52 mm when tilted 45 deg), the base.
- **Owner preferences:** files must open in Snapmaker Orca READY TO SLICE (tilt + settings + pauses done). Use
  `tilt_project.py part.3mf <owner project>.3mf out.3mf --tilt-x -45 [--pause Z:HEAD]`. Do not send G-code unless
  asked. At night they want 0-1 swaps.
- Desktop control: it was switched on, but its tools only load in a NEW session.

**2. Couple gown + sherwani** (`projects/couple_gown_sherwani/`, prints at 130 mm; job notes `color/cleanup.json`)
- Round 2 files exist (`models/parts_r2b/`) but were NOT sent as print files.
  - Gate: bride PASS. Groom FAIL: a black island = his designed watch; declare it in objects.json.
  - Autocheck findings remain.
- Owner's latest ask: "fix his beard and her eyes and theeth". Round 3 was started by a side session and STOPPED
  before checking (the app was restarted):
  - `color/ac/cleanup_r3.json` -> `color/ac/r3b.npz` (beard + moustache redrawn from the front, neck strip to the
    collar black, teeth one crescent, her left eye outer corner, catchlight).
  - `scripts/colour_cleanup.py` got `redraw` / `smooth_after` / `catchlights` for this. It compiles; there is NO
    selftest for these keys yet.
- **Next:**
  1. Render r3b close-ups (`color/render_lab.py`) and compare them with the art (`color/ac/art_*.png`).
  2. If good, merge `cleanup_r3.json` into `cleanup.json`.
  3. `relabel_parts.py whole/<new>.npz parts130_r2 parts130_r3`.
  4. `fig.py export`, `fig.py gate --slice` (autocheck included), `verify_3mf`, `preview_sheets`.
  5. Send front + turnaround renders to the owner.
- Never fix autocheck "strands" on buttons: they are false positives, see `cleanup.json` `_removed`.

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

- Heights: ONLY 130, 150 or 180 mm (owner 2026-12-04: "We don't do 120mm our options are 130 150 180"); ask which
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
- **The owner prints every figurine tilted back about the X axis, face to the sky,** so tree supports never touch the face (support marks on a face cannot be cleaned). His usual angle is **−34.5°**; the hiker was sliced at **−53°**. Ask for the angle, or detect it from his G-code.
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
- **Several people in one model: split per person and glue on the base** (owner rule, 2026-12-01). Use whichever split is better: our local per-person segmentation, or Tripo mesh segmentation (the owner allows it when ours does not work well).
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
  1. split into parts that each fit the 4 heads, printed separately and glued on the base;
  2. add pause swaps at the print tilt (`pause_plan.py`);
  3. re-plan the tilt or a part's orientation;
  4. merge into a shelf colour, only with the owner's OK.
- Paint only what is still left, and state its area in mm² in the print notes.
