# figurines

Photo → Pixar render → 3D model → coloured print.

A client photo goes in; a watertight, multi-filament 3MF a slicer can print
comes out.

```
  ┌─ STAGE 1 ─────────┐   ┌─ STAGE 2 ──────────────┐   ┌─ STAGE 3 ────────┐   ┌─ STAGE 4 ───────┐
  │ photo             │   │ PIXARIFICATION         │   │ 3D GENERATION    │   │ COLOURING       │
  │  → extract people │ → │  → styled render       │ → │  → textured GLB  │ → │  → N-filament   │
  │  → remove bg      │   │  → proportion fix      │   │  → watertight    │   │    3MF          │
  │                   │   │  → review PDF          │   │    3MF           │   │                 │
  └───────────────────┘   └───────────┬────────────┘   └──────────────────┘   └────────┬────────┘
     local + fal.ai          fal.ai   │  GPT-image-2         Tripo3D (credits)  local   │
                                      ▼                                                ▼
                            ⛔ HUMAN APPROVAL GATE                            ⛔ STAGE 5: VERIFY
                            Nothing below this line runs                      (never skippable)
                            until a human approves a render.                            │
                                                                                        ▼
                                                                          STAGE 6: SPLIT (optional)
                                                                          only if colours > printer slots
```

Two hard gates define the economics and the safety:

1. **The approval gate (end of Stage 2).** Stages 1–2 are cheap image
   generation. Stage 3 spends real 3D-generation credits. *Never cross this line
   without explicit human approval of a specific render.*
2. **The verification gate (Stage 5).** A coloured 3MF that looks fine to every
   programmatic check can still open blank or wrongly-coloured in the slicer.
   Verification is a separate, mandatory step with its own tool.

## Cost and iteration model

| Stage | Cost | Time | Iterate freely? |
|---|---|---|---|
| 1. Photo prep | fal.ai, cents | seconds | Yes |
| 2. Pixarification | fal.ai GPT-image-2; `high` ≈ 3–4× `medium` | ~1 min/variant | Yes, at `medium` |
| 3. Tripo generation | **credits** (~35/model; +40 for segmentation) | 2–4 min/model | **No — run once per image** |
| 4. Colouring / quantising | free, local | ~1–2 min/run | **Yes, endlessly** |
| 5. Verification | free, local | seconds | Always run |
| 6. Splitting | 30–40 credits, then cached free | ~2 min | Pass 1 paid, pass 2 free |

The single most important consequence: **get the geometry from Tripo once, then
tune colour locally as many times as you like.** All Tripo artefacts are cached
on disk and re-used, so re-running a colour pass costs nothing.

## Setup

```bash
cd figurines
pip install -r scripts/requirements.txt
cp .env.example .env         # then fill in the two keys
```

Two services:

| Key | Used for | Where to get it |
|---|---|---|
| `FAL_KEY` | person detection, background removal, GPT-image-2 renders | <https://fal.ai/dashboard/keys> |
| `TRIPO_API_KEY` | image→3D, format conversion, segmentation, hole closing | <https://platform.tripo3d.ai/api-keys> |

Keys live in `figurines/.env`, **not** at a repo root. The scripts read that
file directly, so on Windows/PowerShell nothing extra is needed. On POSIX the
documented flow also works:

```bash
set -a; source .env; set +a
```

Verify the install without spending anything:

```bash
python3 scripts/selftest.py     # 25 offline checks, no keys, no network
```

## Directory layout

```
figurines/
├── .env                  # API keys live HERE
├── scripts/              # the pipeline code
├── docs/
│   └── auto_coloring.md  # experiment log (EXP-0NN) — the "why" for everything
├── .claude/skills/       # agent-facing procedures
├── projects/             # one folder per client batch — gitignored
└── archive/
```

Per-job, created fresh for every batch:

```
projects/<slug>/
├── input/          # original photo(s)
├── extracted/      # per-person crops (group photos only)
├── nobg/           # background removed → white bg, cropped, square
├── renders/        # raw styled variants: <name>_v1.png, <name>_v2.png
├── renders_fixed/  # after proportion fix — THIS is what ships to the client
├── approved/       # the render(s) the client actually chose
├── models/         # all 3D output
│   ├── <n>_tasks.json     # Tripo task ids (resume/caching — DO NOT DELETE)
│   ├── <n>_textured.glb   # colour source
│   ├── <n>_geometry.3mf   # watertight geometry
│   ├── <n>_colored.3mf    # DELIVERABLE
│   ├── <n>_colored.obj/.mtl
│   └── <n>_views.png      # verification render
├── review.pdf
└── README.md       # palette, exact commands, deviations — write this
```

`projects/` is gitignored, so **anything worth keeping permanently must go into
`docs/auto_coloring.md` or the skill files**, never only into a project folder.

## The skills

The procedures live as four agent skills under `.claude/skills/`. Since 2026-12-02 they describe the default
workflow (see "Script reference") and point at `docs/RULES.md` for every owner rule.

| Skill | Covers |
|---|---|
| `pixar-figurine-render` | JOB.yaml and the art: photo -> render -> art checklist -> review. Stops at the approval gate. |
| `figurine-colorize` | The default job after approval: intake -> plan -> colour -> contacts -> ... -> gate -> preview -> base. |
| `figurine-blockcolor` | Designed edges and flat blocks: contacts and face primitives (free); Tripo segmentation as the paid fallback. |
| `figurine-split` | The end of a job: soles -> parts -> export -> gate -> preview -> base, with the pause plan. |

## The whole pipeline in one block

```bash
cd figurines
set -a; source .env; set +a
NAME=myjob

# ── Stage 1: photo prep ────────────────────────────────────────────────
mkdir -p projects/$NAME/input && cp ~/Downloads/photo.jpg projects/$NAME/input/
python3 scripts/extract_people.py projects/$NAME/input -o projects/$NAME/extracted   # group only
python3 scripts/remove_bg.py      projects/$NAME/input -o projects/$NAME/nobg

# ── Stage 2: pixarification ────────────────────────────────────────────
python3 scripts/generate_render.py projects/$NAME/nobg -o projects/$NAME/renders \
  -s pixar -q medium -v 2
python3 scripts/generate_render.py projects/$NAME/renders -o projects/$NAME/renders_fixed \
  -s proportion_fix -q medium
python3 scripts/make_review_pdf.py projects/$NAME/nobg projects/$NAME/renders_fixed \
  -o projects/$NAME/review.pdf --source-dir projects/$NAME/input --title "Figurine Review"

# ⛔ STOP. Send review.pdf. Wait for approval. Copy the chosen render to approved/.

# ── Stage 3: 3D generation (costs credits) ─────────────────────────────
python3 scripts/gen_textured_for_color.py projects/$NAME/approved/me.png projects/$NAME/models

# ── Stage 4: colour (free, iterate here) ───────────────────────────────
python3 scripts/colorize_3mf.py projects/$NAME/models/me_textured.glb \
  --geometry projects/$NAME/models/me_geometry.3mf \
  -o projects/$NAME/models/me_colored.3mf \
  --palette "#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E" --height 120 --obj \
  --black-chroma 8 --color-space lab --luma-weight 0.35

# ── Stage 5: verify (mandatory) ────────────────────────────────────────
python3 scripts/render_3mf.py projects/$NAME/models/me_colored.3mf \
  -o projects/$NAME/models/me_views.png
python3 scripts/verify_3mf.py projects/$NAME/models/me_colored.3mf

# ── Stage 6: split, only if colours > printer slots ────────────────────
python3 scripts/colorgroup_to_painted.py projects/$NAME/models/me_colored.3mf \
  -o projects/$NAME/models/me_painted.3mf
python3 scripts/split_painted_3mf.py projects/$NAME/models/me_painted.3mf \
  -o projects/$NAME/models/split                                    # pass 1: inspect
python3 scripts/split_painted_3mf.py projects/$NAME/models/me_painted.3mf \
  -o projects/$NAME/models/split \
  --group HEAD=0 --group BODY=1,2,3 --sweep HEAD=1C --sweep BODY=4  # pass 2: write
python3 scripts/verify_3mf.py projects/$NAME/models/split/*.3mf
```

## Running a job — the menu driver

```bash
python scripts\figurine.py
```

One interactive menu that drives the whole pipeline. It picks or creates the
job folder, shows what each job already has, and lets you **enter at whatever
stage you actually have material for**:

| Step | Start from | Produces |
|---|---|---|
| 1 | a client photo (or a group photo) | `renders_fixed/` + `review.pdf` — cents |
| 2 | a stylised render you already have | puts it through the approval gate |
| 3 | an approved render | textured GLB + watertight 3MF — **~35 credits** |
| 4 | GLB + geometry 3MF | **TWO** coloured 3MFs + views — **free, repeat freely** |
| 5 | a coloured 3MF | Bambu project with `paint_color` |
| 6 | any 3MF | render + `verify_3mf.py` |
| 7 | a painted 3MF | split into parts — 30–40 credits |

Shortcuts: `--job <slug>` skips the job picker, `--step N` runs one step and
exits (`python scripts\figurine.py --job priya --step 4`).

Already have a GLB or 3MF from elsewhere? Drop them in
`projects/<job>/models/` as `<name>_textured.glb` and `<name>_geometry.3mf` and
go straight to step 4. **Both halves must come from the same Tripo task** or
they will not share a coordinate frame and the fusion is meaningless.

What the driver enforces, so you do not have to remember it:

- **The approval gate.** Step 3 refuses to run while `approved/` is empty.
- **Verification.** Every file it writes is rendered *and* verified.
- **The eye fix (EXP-029)** is built into the render prompt for every client —
  large flat cartoon eyes with pure white sclera, and solid dark hair with no
  ombré, because both are needed to survive Tripo's texture bake.
- **The palette preflight.** It seeds a palette by k-means from the approved
  art, forces a black and a white slot in, prints the Lab-L gaps, and warns on
  a muted warm mid-dark slot — the one that makes eyebrows and irises print
  brown (EXP-030).
- **The palette comes from the model**, clustered in Lab and weighted by
  surface area, with the quantisation error reported as a number. It
  offers an area-optimal palette and one with black+white forced in, with
  both errors shown — take the second unless you have a reason not to
  (EXP-031). Never reuse another client's palette.
- **Mesh repair runs automatically** after colouring, so the file opens
  without the slicer asking to Repair.
- **The colour recipe** is the measured one: `--color-space lab
  --luma-weight 0.35`, `--obj`, `--open` on the lightest slot at radius 6 and
  on the skin slot at radius 12, and **no** `--black-chroma`.

**Step 4 always writes two files, not one** — this is the default, not an
option:

- `<name>_print<N>.3mf` at the printer's real slot count (default 5), which
  prints as-is; and
- `<name>_hifi<N>.3mf` at full fidelity (default 9), whose slots you map to
  spools by hand in the slicer's import dialog.

Both are repaired, rendered and verified.

The palette is a suggestion — press enter to accept it or paste your own. Redo
step 4 as often as you like; it costs nothing and the Tripo artefacts are cached.

## Script reference

**Default workflow (Workflow V2, 2026-12-02).** Rules: `docs/RULES.md`. Design: `docs/WORKFLOW_V2.md`. Tools,
measurements and limits: `pipeline/README.md`. The order of every job:

`JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks -> soles -> parts
-> export -> gate -> preview -> base`

```powershell
$py = "C:\Users\tejas\.venvs\e3d\Scripts\python.exe"; $J = "projects\<job>"
& $py scripts\fig.py init $J --product figure_group --style pixar --height 150      # 1  JOB.yaml
& $py scripts\fig.py validate $J\JOB.yaml
& $py scripts\fig.py measure $J\JOB.yaml $J\models\x.glb $J\intake                 # 2  intake (+ JOB.lock.yaml)
& $py scripts\fig.py plan $J\JOB.yaml rough_or_final.3mf                            # 3  plan, BEFORE colouring
#                                                                                   4  colour: the job's label chain -> a.npz
& $py scripts\contacts.py apply contacts.json a.npz b.npz --palette palette.json --names $J\JOB.yaml --stage pre    # 5
#                                                                                   6  the job's crease cut, ONCE -> c.npz
& $py scripts\face_primitives.py $J\JOB.yaml $J\intake\measure.json -o face_contacts.json                          # 7
& $py scripts\contacts.py apply face_contacts.json c.npz d.npz --palette palette.json --stage post
& $py scripts\contacts.py apply contacts.json d.npz e.npz --palette palette.json --names $J\JOB.yaml --stage post
& $py scripts\contacts.py specks e.npz final.npz                                    # 8  specks
& $py scripts\fig.py soles $J\JOB.yaml final.npz final_flat.npz                     # 9  soles (one figure)
& $py scripts\fig.py parts $J\JOB.yaml final.npz parts\ --person person.npy --soles # 10 parts (several people)
& $py scripts\fig.py export $J\JOB.yaml $J\models\parts\ (gci parts\*.npz).FullName --slice  # 11 export + print notes
& $py scripts\fig.py gate $J\JOB.yaml (gci $J\models\parts\*.3mf).FullName --npz (gci parts\*.npz).FullName --slice   # 12 gate
& $py scripts\preview_sheets.py (gci $J\models\parts\*.3mf).FullName -o $J\renders --measure $J\intake\measure.json  # 13
& $py scripts\fig.py base $J\JOB.yaml $J\base --figure (gci parts\*.npz).FullName --render   # 14 base
```
Steps 4 and 6 are still job code (the one shared colour cut is not built yet; `pipeline/README.md` says what is
missing). Every script has a real `--help`.

| Script | Step | What it does |
|---|---|---|
| `fig.py` | all | One driver for a job spec: `init`, `validate`, `measure`, `plan`, `soles`, `parts`, `export`, `gate`, `base` |
| `intake.py` | intake | Any Tripo GLB -> `mesh.npz` (welded, Z up, mm), `measure.json` (topology, soles, heads, face frames, eye and mouth openings), measure sheets. Replaces the per-job `prep_glb.py` copies |
| `glb_check.py` | intake | Quick free check of a fresh GLB before any spend: weld, open edges, bodies, 4-side strip |
| `mesh_fix.py` | intake | Close pinholes and fix winding on the working `.npz`. Replaces the per-job `repair.py` / `orient.py` copies |
| `contacts.py` | contacts, specks | Contact boundaries and small objects as designed shapes (`primitive`, `refit`, `grow`, `proud`, `cut`); `--stage pre / post`; `specks` |
| `face_primitives.py` | contacts post | Eyes, lash, teeth, brows, dots per style from the measured landmarks -> a contacts file |
| `decal_refine.py` | contacts post | Sub-triangle paint from a 2-D class map (irises, lash lines). The one copy |
| `mode_filter.py`, `crease_snap.py`, `art_transfer.py` | colour | Shared pieces a job's label chain can call (majority filter tail, crease-following boundaries, labels from the approved art) |
| `circles.py` | measure | Owner circles -> 3-D regression fixtures, checked on the exported 3MF; `render`, `add`, `from-screenshot`, `check`, `readback` |
| `object_score.py` | measure | Object-level leak check against `objects.json`; `summary` scoreboard; `holes` |
| `kit.py` | soles, parts, export, base | The builders behind `fig.py soles / parts / export / base` |
| `export_paint.py` | export | Labels -> the owner's `paint_color` 3MF with slots, pause swaps and the placement sidecar; runs the gate |
| `pause_plan.py` | plan, export | Heads and pause heights at the print tilt |
| `print_gate.py` | gate | Delivery gate on the exported file; `--slice` slices with OrcaSlicer and checks the G-code; `--declared` for designed bands |
| `verify_3mf.py` | gate | Structural check: zip order, `<build>` items, independent `trimesh` load, geometry, filaments |
| `slice_cli.py`, `verify_gcode.py`, `strength_check.py` | gate | Headless slice, G-code vs model check, thin-part and support-contact check |
| `preview_sheets.py` | preview | Fixed sheets from the exported file(s): hero front, turnaround, unlit paint, face cards, eye strip |
| `render_3mf.py` | preview | Older renderer (first mesh only); still named by CLAUDE.md's verification gate |
| `orca_paint_decode.py` | check | Per-face slot weights of a project re-saved from Orca (brush-split triangles) |
| `gcode_time.py`, `resume_from_layer.py`, `make_test_plate.py`, `optimize_toolchanges.py`, `decimate_3mf.py` | printer | Print-time breakdown, resume an interrupted print, a short diagnostic plate, toolchange and triangle-count reduction |
| `extract_people.py`, `remove_bg.py`, `generate_render.py`, `edit_render.py`, `detect_spectacles.py`, `make_review_pdf.py`, `flatten_art.py`, `palette_from_input.py` | art | fal.ai photo prep, styled renders, targeted edits, review PDF, N-colour flattening of client art |
| `image_to_3d.py`, `gen_textured_for_color.py`, `tripo.py` | 3D (paid) | Tripo API calls. The API key returns 403 on this machine; generation runs through the Tripo Studio web account |
| `selftest.py`, `selftest_p2.py`, `selftest_gate.py`, `selftest_pipeline.py`, `selftest_build.py`, `selftest_consolidate.py` | tests | 25 + 105 + 17 + 98 + 49 + 25 offline checks; no keys, no network, no credits |

**One implementation per task (2026-12-02).** Shared modules: `mesh3mf.py` (3MF read/write), `glbread.py` /
`glbwrite.py`, `meshops.py` (weld, edge topology, bodies, adjacency, normals, areas, `close_pinholes`,
`orient_outward`), `paintcodes.py` (the one `paint_color` decoder), `pipeline/` (camera, model loader, render,
boundary, fixtures, objects, contact, face, intake, job, rules, solecut, parts, basekit). `meshutil.py` keeps the
old P1/P2 signatures and label-map filters and calls `meshops`. Do not copy `prep_glb.py`, `repair.py`,
`orient.py` or `decal_refine.py` from an old job folder into a new one: `scripts/` is the one source.

**Retired, in `scripts/legacy/`** (moved with `git mv`; a stub at each old path keeps old commands and imports
working; see `scripts/legacy/README.md`): `figurine2.py`, `quantize.py`, `smooth_labels.py`, `clean_regions.py`,
`transfer_color.py`, `segment_paint_3mf.py`, `split_painted_3mf.py`, `colorgroup_to_painted.py`,
`recolor_slots.py`, `rescue_feature.py`, `paint_exact.py`, `confine_slot_z.py`, `repair_3mf.py`,
`insert_m600.py`. Old path, not moved because they must not be edited: `figurine.py` (menu driver),
`colorize_3mf.py`, `live_test.py`. The sections above this one ("The whole pipeline in one block", "Running a
job - the menu driver") describe that old path.

**Common flags across the art scripts:** `-n/--limit N`, `-w/--workers N` (default 5), `-o/--output-dir`. All are
**idempotent**: existing outputs are skipped, so delete a file to regenerate it.

## Consolidated trap catalogue

Each line cost real time or real credits.

**Process**

1. **Never spend Tripo credits before a human approves a render.**
2. **Default `-q medium` for renders.** `high` is 3–4× and every pixar job is two passes.
3. **Branch every edit off the pristine approved image.** Chained edits go "deep fried".
4. **Check for uncommitted work before building a new tool.** Two tools were once reinvented badly in a worktree while working versions sat uncommitted in the main checkout.

**Generation**

5. **`pbr=False`** on the textured call — PBR bakes lighting in and defeats flat quantisation.
6. **Both Tripo halves must come from the same model task**, or they don't share a coordinate frame.
7. **`convert_model` with `format: glb` returns HTTP 400.** Must be `3mf`.
8. **Write task ids to disk before polling.** Tripo cannot list tasks; an unsaved id is paid-for and unrecoverable. Never delete `<n>_tasks.json`.
9. **Treat `expired` as terminal** — it reports `progress=100` with empty output.

**Colour**

10. **`--black-chroma 8` on every human model.** Preflight: a Lab-L gap >30 above black predicts bleed.
11. **`--luma-weight` cannot fix shadows-going-black** and makes it slightly worse.
12. **The light rim on hairlines is spatial, not chromatic.** Only `--open` touches it.
13. **Never a majority filter** for fringe — measured worse on both counts.
14. **`--dark-below` requires `--color-space lab`.** In RGB, mid-grey snaps to red.
15. **Try the free `--black-chroma` before paying 40 credits for segmentation.**
16. **Strict block colour drops anything without its own geometry** — hair, logos, printed text. Use hybrid (`--mixed-frac 0.95`), and disclose what's lost.
17. **Map segmentation back with one global affine.** Per-part inflates; skipping it silently degrades to the per-vertex result.
18. **`--encoding basematerials` shows no colour in Bambu.** Use `colorgroup`, and pass `--obj`.

**Verification**

19. **Never sign off with `colorize_3mf.py --preview`** — it fakes speckle that isn't in the model.
20. **Run `verify_3mf.py`, never your own parser.** Triangles can all be correct while the file opens blank, because placement lives in `<build>`.
21. **`trimesh.load()` raising `KeyError: 'world'` means the build graph is empty.** Never wave it away.
22. **Load with `process=False`.** `process=True` invents non-watertightness.
23. **Don't chase sub-nozzle mesh defects.** Bambu auto-repairs them.

**Splitting**

24. **Convert bare 3MF → Bambu project first** (`colorgroup_to_painted.py`), or parts open blank.
25. **`--sweep` is effectively mandatory** — unswept strays keep the part on the full palette.
26. **Read the palette out of `Metadata/project_settings.config`. Never rank-match it.**
27. **`quick_cap`, never `ai_completion`, never PyMeshFix on small parts.**
28. **Apply node transforms**, and compute the affine **once, globally**. Match error must read 0.000 mm.
29. **No horizontal cut planes.** The split must be semantic.
30. **A split only pays if a *half* drops below the slot count.** Build the groups and measure.
31. **Never write to the client's painted file.** Copy, and prove it with md5.

## Handoff checklist

Run `verify_3mf.py` on **every** file, every time, then report per model or part:

- [ ] file path
- [ ] height and W×D×H
- [ ] colour/filament count, **with the hex list** so they load the right spools
- [ ] watertight / open edges / body count
- [ ] face distribution percentages
- [ ] the `<n>_views.png` verification render, attached
- [ ] **any deviation from the approved art**, called out explicitly — a colour the budget couldn't cover, a feature the block pass dropped, **any surface Tripo invented** (it fabricates back faces it cannot see; one model's flag came out blue in front and red behind)
- [ ] for splits: cap faces invented (and that they're interior); stray faces swept and from which colour; source md5 unchanged; any part with `bodies > 1`
- [ ] **which checks you actually ran** — and say plainly if you have not opened the file in a slicer

On `bodies > 1`: merged groups have one shell per member. They abut on their
shared cut curve and slice as one mass, but Bambu displays them as separate
parts. This is expected — say it rather than treating it as a defect.

## Notes on this build

Two things to verify against the live services on first real use:

- **Bambu `paint_color` codes.** `mesh3mf.PAINT_CODES` maps filament slot 1..N
  to `4, 8, 0C, 1C, 2C, …`, as recorded in the source spec. If Bambu shows the
  wrong filament per region on the first painted file, check that table against
  a project Bambu itself saved. `split_painted_3mf.py` never assumes it — it
  reads codes out of the file.
- **The Tripo quick-upload endpoint.** `tripo.py` posts to
  `POST /v2/openapi/upload` (multipart field `file`) and accepts
  `image_token`, `file_token` or `token` in the response.

`trimesh` is optional and used only for `verify_3mf.py`'s independent second
opinion; everything else runs on numpy, scipy, Pillow and requests. Install it —
that second opinion is the check that caught the blank-plate defect.
