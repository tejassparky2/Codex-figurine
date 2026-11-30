---
name: pixar-figurine-render
description: Stages 1-2 of the figurine pipeline - turn a client photo into a stylised, printable-looking figurine render and a review PDF. Use when asked to pixarify a photo, make a figurine render, prep photos for a figurine job, or build a client review PDF. STOPS at the human approval gate; never spends 3D credits.
---

# Photo -> figurine render (Stages 1-2)

Cheap, iterable image generation. Everything here costs cents. **This skill
stops at the approval gate and never runs a Tripo command.**

## Before anything

```bash
cd figurines
set -a; source .env; set +a          # PowerShell users: scripts read .env directly
```

`FAL_KEY` is the only key these stages need.

## 1. Scaffold

```bash
NAME=client-jun17                    # short slug: client-jun17, devanshi, couple-realistic
mkdir -p projects/$NAME/input
cp ~/Downloads/<photo>.jpeg projects/$NAME/input/
```

One photo per person. A group photo needs the extraction step.

## 2. Extract individuals (group photos only)

```bash
python3 scripts/extract_people.py projects/$NAME/input -o projects/$NAME/extracted
```

`--padding F` (default 0.05), `--object NAME` (person, dog, ...), `--name BASE`,
`-n N`, `-w N`.

## 3. Remove background

```bash
python3 scripts/remove_bg.py projects/$NAME/input -o projects/$NAME/nobg
#   ...or projects/$NAME/extracted for group jobs
```

Output is composited on **white**, cropped to the subject, padded to **square**.
Square matters: the image model and the review PDF both assume it.

## 4. Pass 1 -- the style render

```bash
python3 scripts/generate_render.py projects/$NAME/nobg -o projects/$NAME/renders \
  -s pixar -q medium -v 2
```

Styles are literally the prompt keys in `generate_render.py`:

| Style | What it does |
|---|---|
| `pixar` | DreamWorks/Pixar-style 3D figurine. The prompt's stated priority is that it be **immediately recognisable as the person**. Single-colour clothing with golden/silver borders. |
| `funko` | Funko Pop style, arms folded, simple smile. **This is the script default** -- pass `-s pixar` explicitly for pixar work. |
| `proportion_fix` | Second-pass fixer: head to ~40% of the image, body shrunk. Run on renders, never on photos. |
| `proportion_fix_pet` | Pet variant -- *keeps* natural head size, sturdy standing pose. |
| `fix_spectacles` | Makes glasses black and slightly thick. |

**`-q medium` is the default and the correct choice.** `high` costs roughly
3-4x, and every pixar job is **two** passes, so `high` everywhere means four
top-tier generations per person. Reserve it for the single final approved pose.

Other flags: `-v/--variants` (default 1; use 2 when the client wants a choice),
`-e/--extra` (appended to the prompt, e.g. `-e "red saree with gold border"`),
`-o`, `-n`, `-w`.

Every script is **idempotent** -- an existing output PNG is skipped. To
regenerate one variant, delete that PNG first.

## 5. Pass 2 -- the proportion fix (required, not optional)

```bash
python3 scripts/generate_render.py projects/$NAME/renders -o projects/$NAME/renders_fixed \
  -s proportion_fix -q medium
```

The base `pixar` render comes out too realistically proportioned to read as a
figurine. **For pixar this is required.** Pets use `-s proportion_fix_pet`
instead.

`renders_fixed/` is what ships. `renders/` is an intermediate.

## 6. Look at the output before building the PDF

Actually open each PNG in `renders_fixed/` and check:

- head clearly oversized (~40% of the frame)
- likeness to the source photo preserved
- clothing colours correct
- no stray text, logos, watermarks, or an invented base/plinth

`python3 scripts/detect_spectacles.py projects/$NAME/renders_fixed` flags which
renders have glasses, if a `fix_spectacles` pass is needed.

## 7. Review PDF

```bash
python3 scripts/make_review_pdf.py projects/$NAME/nobg projects/$NAME/renders_fixed \
  -o projects/$NAME/review.pdf \
  --source-dir projects/$NAME/input \
  --title "Pixar-Style Figurine Render - Review"
```

Before/after layout; `_vN` variants become Option 1, Option 2, ...; originals go
on the title page. Built from `renders_fixed`, **not** `renders`.

## 8. Editing an approved render

Two routes. Choosing the wrong one is a common and visible mistake.

**Targeted, local edit** (remove a tikka, blacken glasses):

```bash
python3 scripts/edit_render.py approved/me.png -o approved/me_fixed.png \
  -p "Remove the tikka from the forehead."
```

It appends "DO NOT CHANGE ANYTHING ELSE." and runs at `-q low`.

**Whole-image transformation** (restyling, converting to a printable look): use
`generate_render.py` with a style.

> **Always branch a new edit off the pristine approved image, never off a
> previous edit.** Chained edits degrade fast -- the image goes visibly "deep
> fried" after two or three passes. `edit_render.py` refuses its own output
> unless you pass `--chain`.

## THE APPROVAL GATE

**Do not run any Tripo command until a human has approved a specific render.**
Tripo spends credits; image generation does not. If you are not certain which
render is approved, stop and ask.

Move the chosen file(s) into `projects/$NAME/approved/`. That folder is the sole
input to Stage 3.

**Before the first Tripo run, pass `docs/ART_CHECKLIST.md`** (fingers counted,
no dots/bindis, solid hair, same pose in every view, nothing cropped) and fill
in `docs/JOB_SPEC_TEMPLATE.md` as `projects/$NAME/SPEC.md`. Send the spec with
the render so the owner approves both. Most paid regenerations in past jobs
came from art defects that this checklist catches.

Then hand off to `figurine-colorize` (coloured print) or run
`scripts/image_to_3d.py` (plain single-colour print).

## Record keeping

`projects/` is gitignored. Anything worth keeping permanently goes into
`docs/auto_coloring.md` or these skill files, never only into a project folder.
Write `projects/$NAME/README.md` with the palette, the exact commands used and
any deviations -- it is the only record.
