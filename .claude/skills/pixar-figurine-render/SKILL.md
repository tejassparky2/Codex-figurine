---
name: pixar-figurine-render
description: The start of a figurine job - JOB.yaml, the art (Pixar/chibi or semi-realistic render from a client photo), the art checklist and the review for the owner. Use when asked to pixarify a photo, make a figurine render, prep photos for a figurine job, or build a client review PDF. STOPS at the human approval gate; never spends 3D credits.
---

# Photo -> approved art (the start of a job)

Rules: **`docs/RULES.md`** sections 1 (money and approval), 2 (style words), 3 (art before Tripo) and
7 (previews). `docs/ART_CHECKLIST.md` is the checklist to pass before any 3D spend.
Place in the default order:
**`JOB.yaml`** `-> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks -> soles ->
parts -> export -> gate -> preview -> base`. This skill covers JOB.yaml and the art that comes before intake.
**It stops at the approval gate and never runs a Tripo command.**

`PY=C:\Users\tejas\.venvs\e3d\Scripts\python.exe`.

## 0. JOB.yaml first

```sh
$PY scripts/fig.py init projects/<job> --product figure_group --style pixar --height 150   # writes JOB.yaml
$PY scripts/fig.py validate projects/<job>/JOB.yaml
```
`style` is `pixar` or `semi_real`. **When the job does not say which style, ask before any art** (RULES 2).
The palette names spools on the shelf only (RULES 4.2). `validate` refuses brown irises, lipstick, smile lines,
two-tone hair and unknown spools, and warns when one person needs more colours than the 4 heads or the faces
are too small to carry a face (RULES 3.11: a 150 mm couple gives about 20 mm heads; say so now, or print the bust).
`JOB.yaml` replaces `docs/JOB_SPEC_TEMPLATE.md` / `SPEC.md`. Send its summary with the render so the owner
approves both.

## What the two style words mean (RULES 2)

- **Pixar** = chibi caricature: big head, big round eyes, small smooth toy body, and still the person (hair,
  beard, smile, face shape). Attach a `projects/style_reference/` example to every prompt (RULES 3.1).
- **Semi-realistic** = natural proportions; the face must match the approved render exactly.
  Standing couples, any size: 6.5 heads tall, body slightly wider, still realistic, shown beside a natural version (RULES 3.12).

## Art rules to apply BEFORE the owner sees it (RULES 3)

- Plain solid clothes, borders only. Simplify the front first, then derive the sides (3.2).
- Solid hair and beard: no wisps, no speckle (3.3).
- 5 fingers on every hand, counted in the art (3.4).
- Nothing cropped: Tripo cannot rebuild a figure the art cuts off (3.5).
- Remove bindi, tilak, kaala tika and moles from the art; they are painted flat later, never a bump (3.6).
- Bride hair as in the customer photo (bun, veni or open); no fixed style; never a plait over the front unless the photo shows it (3.7).
- Couples facing each other: front + back views only. Groups: front only. ChatGPT side views re-pose people (3.8).
- Do not change the Studio art prompts (`website/yourideas3d/lib/ai/render.ts`) without asking (1.5). The
  prompts in `generate_render.py` differ from them (memory: studio-pixar-prompts).
- Never put customer photos, models or names on GitHub or any outside service (1.7).

## The scripted route (fal.ai, cents per image; `FAL_KEY` in `.env`, which Claude cannot write)

```sh
NAME=<job>
$PY scripts/extract_people.py projects/$NAME/input -o projects/$NAME/extracted     # group photos only
$PY scripts/remove_bg.py projects/$NAME/input -o projects/$NAME/nobg               # white, cropped, square
$PY scripts/generate_render.py projects/$NAME/nobg -o projects/$NAME/renders -s pixar -q medium -v 2
$PY scripts/generate_render.py projects/$NAME/renders -o projects/$NAME/renders_fixed -s proportion_fix -q medium
$PY scripts/detect_spectacles.py projects/$NAME/renders_fixed                      # is a fix_spectacles pass needed?
$PY scripts/make_review_pdf.py projects/$NAME/nobg projects/$NAME/renders_fixed -o projects/$NAME/review.pdf \
    --source-dir projects/$NAME/input --title "Pixar-Style Figurine Render - Review"
```
Facts worth not rediscovering:
- `generate_render.py` defaults to `-s funko`; pass `-s pixar`. Other styles: `proportion_fix` (second pass, on
  renders, never on photos; required for pixar), `proportion_fix_pet`, `fix_spectacles`.
- `-q medium` is the default and the right choice; `high` costs about 3-4x and every pixar job is two passes.
- Every script is idempotent: an existing PNG is skipped. Delete one to regenerate it.
- `renders_fixed/` is what ships; the PDF is built from it, not from `renders/`.
- Targeted edit of an approved render: `edit_render.py approved/x.png -o approved/x_fixed.png -p "Remove the tikka."`
  **Always branch a new edit off the pristine approved image.** Chained edits degrade fast; the script refuses
  its own output unless `--chain` is passed.
- When the client's art is already the figurine they want, do not regenerate it: `flatten_art.py` reduces it to N
  printable colours without redrawing.

Art fixes through ChatGPT run in Chrome on the owner's account (SESSION_LOG.md "Rules learned" 2026-11-30).

## Look before you send

Open every image and check: the head size for the style, likeness to the photo, clothing colours, no stray text or
logos, no invented base or plinth, and every line of `docs/ART_CHECKLIST.md`.

## THE APPROVAL GATE

**Do not run any Tripo command until a human has approved a specific render and that specific spend** (RULES 1.1).
If you are not certain which render is approved, stop and ask. The approved file goes in
`projects/<job>/approved/`; that folder is the only input to 3D (1.2).

Then hand off to `figurine-colorize` (the default workflow from intake to the base). A plain single-colour print
uses `scripts/image_to_3d.py`.

## Previews for the customer after colouring (RULES 7)

Filament colours and designed eyes, never the Tripo texture; flat-lit, no shadow look; hero = the straight FRONT
full figure, never 3/4; always the front / right / back / left turnaround with one locked lens; a plain light
studio sweep, no props, no wood. `scripts/preview_sheets.py` makes the check sheets from the exported file.

## Record keeping

`projects/` is gitignored. Anything worth keeping goes into `docs/RULES.md`, `docs/auto_coloring.md` or a skill
file, never only into a project folder. Write `projects/<job>/README.md` with the palette, the exact commands
and any deviation.
