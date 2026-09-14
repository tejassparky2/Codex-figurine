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

The procedures live as four agent skills under `.claude/skills/`. They carry the
*negative* results — the clever ideas that were tried, measured and rejected.

| Skill | Covers |
|---|---|
| `pixar-figurine-render` | Stages 1–2: photo → renders → review PDF. Stops at the approval gate. |
| `figurine-colorize` | Stages 3–5, per-vertex colouring. The default colour path. |
| `figurine-blockcolor` | Stage 4 alternative: one flat colour per geometric part. |
| `figurine-split` | Stage 6: split a painted model to fit a slot budget. |

> **One-time setup step.** This build ships them at `figurines/skills/` because
> the file bridge that delivered it refuses to write into a `.claude` directory.
> Move them once and Claude picks them up automatically:
>
> ```powershell
> # PowerShell, from inside figurines/
> New-Item -ItemType Directory -Force .claude | Out-Null
> Move-Item skills .claude\skills
> ```
> ```bash
> # bash / WSL
> mkdir -p .claude && mv skills .claude/skills
> ```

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
python scriptsigurine.py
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
exits (`python scriptsigurine.py --job priya --step 4`).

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

| Script | Service | What it does |
|---|---|---|
| `figurine.py` | local | **Interactive menu driver for the whole pipeline.** Enter at any stage; enforces the approval gate, the eye fix and the colour recipe |
| `extract_people.py` | fal.ai Moondream2 | Detects people in group photos, crops each individually |
| `remove_bg.py` | fal.ai BiRefNet v2 | Removes background, composites on white, crops, pads to square |
| `generate_render.py` | fal.ai GPT-image-2 | Styled figurine renders, variants, proportion fix, touch-ups |
| `edit_render.py` | fal.ai GPT-image-2 | Targeted local edits to an approved render; refuses chained edits |
| `make_review_pdf.py` | local (Pillow) | Before/after PDF with variant columns, source photo on title page |
| `detect_spectacles.py` | fal.ai | Detects glasses for render touch-ups |
| `image_to_3d.py` | Tripo3D v2 | **Single-colour path**: render → 3MF, scaled to target height |
| `gen_textured_for_color.py` | Tripo3D v2 | **Coloured path**: textured GLB (colour) + watertight 3MF (geometry) |
| `colorize_3mf.py` | local | Fuses those two into an N-filament 3MF (per-vertex decision) |
| `segment_paint_3mf.py` | Tripo3D v3 | Block colouring: one flat colour per geometric part |
| `colorgroup_to_painted.py` | local | Bridge: bare colorgroup 3MF → real Bambu project with `paint_color`. **Required before splitting** |
| `split_painted_3mf.py` | Tripo3D v3 | Splits a painted 3MF into parts, carrying paint over |
| `repair_3mf.py` | local | Fixes reversed-face winding and non-manifold edges so the slicer stops offering to Repair. Colour-preserving; leaves sub-nozzle open edges alone (EXP-026) |
| `render_3mf.py` | local | Renders a coloured 3MF as the slicer shows it — **the** colour verification tool |
| `verify_3mf.py` | local | Structural check: zip order, `<build>` items, independent load, geometry, filaments |
| `selftest.py` | local | 25 offline checks; no keys, no network, no credits |
| `make_test_fixture.py` | local | Synthetic Stage-3 output pair for offline testing |

Support modules: `_common.py` (env/CLI/parallelism), `fal_utils.py`,
`tripo.py` (task-id persistence), `mesh3mf.py` (3MF read/write),
`glbread.py` / `glbwrite.py`, `meshutil.py` (topology and label-map ops),
`colorspace.py`, `quantize.py`, `align.py` (the global affine).

**Common flags across scripts:** `-n/--limit N`, `-w/--workers N` (default 5),
`-o/--output-dir`. All are **idempotent** — existing outputs are skipped, so
delete a file to regenerate it.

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
