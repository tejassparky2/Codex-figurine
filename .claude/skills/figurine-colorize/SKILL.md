---
name: figurine-colorize
description: The default figurine job after the owner approves a render - JOB.yaml, GLB intake and measurement, a plan before colouring, colour with designed contacts and faces, flat soles, per-person parts, paint_color export for the Snapmaker U1, the gate, preview sheets and the base. Use when asked to make a 3D model from an approved render, colour a figurine for printing, produce a multi-filament 3MF, fix colour leaks or owner circles, or deliver print files. Requires prior human approval of a specific render and of every paid step.
---

# Approved render -> leak-free, print-ready U1 files (Workflow V2)

Rules: **`docs/RULES.md`** (one source of truth; it wins over this file). Design and measurements:
`docs/WORKFLOW_V2.md`, `pipeline/README.md`. Read `SESSION_LOG.md` first and update it after each step.
Before colouring also read `docs/COLORING_PLAYBOOK.md` and `docs/GEMINI_METHOD.md` (memory: keep-improving-coloring,
learn-from-gemini-neon), and write the retrospective after the job.

`PY=C:\Users\tejas\.venvs\e3d\Scripts\python.exe`. Every script has a real `--help`.

## Gates you may not cross silently

1. **Approval.** No Tripo, Meshy or fal spend without the owner's approval of that specific spend (RULES 1.1).
   `projects/<job>/approved/` is the only input to 3D (1.2). Save every Tripo task id to `tasks.json` at once and
   never delete one (1.3). The Tripo API key returns 403 here: generation runs through the Tripo Studio web account
   (CLAUDE.md "Live API status").
2. **Verification.** A file that passes every programmatic check can still open blank or wrongly coloured. Every
   delivered file gets `verify_3mf.py`, `print_gate.py --slice` and a render of the EXPORTED file (RULES 6.1, 6.4).
   `fig.py gate` runs the checks with one exit code; a missing circles.json / objects.json is a FAIL, not a skip.

## The default order

`JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks -> soles -> parts
-> export -> gate -> preview -> base`

```sh
J=projects/<job>
# 1 JOB.yaml: product, style (pixar | semi_real; ask when the job does not say, RULES 2), palette from shelf spools
$PY scripts/fig.py init $J --product figure_group --style pixar --height 150
$PY scripts/fig.py validate $J/JOB.yaml
# 2 intake: free checks and measurements on the Tripo GLB (weld, open edges, soles, heads, face frames, openings)
$PY scripts/fig.py measure $J/JOB.yaml $J/models/x.glb $J/intake            # = intake.py + JOB.lock.yaml
$PY scripts/mesh_fix.py $J/intake/mesh.npz $J/intake/mesh_fixed.npz        # only if intake reports open / non-manifold edges
# 3 plan BEFORE colouring (REVIEW 0): heads and pauses at the tilt and upright, eye sizes against the nozzle
$PY scripts/fig.py plan $J/JOB.yaml rough_or_final.3mf [part2.3mf ...]      # writes PLAN.md
# 4 colour: the job's label chain + plane cuts on intake/mesh.npz -> a.npz (v, f, l).  NOT yet one shared tool.
# 5 contacts pre: grow / proud / cut, BEFORE the crease cut
$PY scripts/contacts.py apply contacts.json a.npz b.npz --palette palette.json --names $J/JOB.yaml --stage pre
# 6 crease cut: the job's crease cut, ONCE  (b.npz -> c.npz)
# 7 contacts post: designed faces first, then the job's own primitives / refits
$PY scripts/face_primitives.py $J/JOB.yaml $J/intake/measure.json -o face_contacts.json
$PY scripts/contacts.py apply face_contacts.json c.npz d.npz --palette palette.json --stage post
$PY scripts/contacts.py apply contacts.json d.npz e.npz --palette palette.json --names $J/JOB.yaml --stage post
# 8 specks: the ONLY step after designs
$PY scripts/contacts.py specks e.npz final.npz
# 8b ALWAYS: the cleanup that worked (family 70th r13-14, couple r2), numbers in the job's cleanup.json (start from
#    the last job's), then measured.  Owner 2026-12-03: "apply what worked for other models".
$PY scripts/colour_cleanup.py final.npz final_clean.npz --config cleanup.json --person person.npy --check palette.json
$PY scripts/object_score.py holes final.npz --palette palette.json --names $J/JOB.yaml --surround black,silver
$PY scripts/circles.py check final.npz --palette palette.json --circles circles.json
$PY scripts/object_score.py check final.npz --palette palette.json --objects objects.json
# 9 soles (one figure, AND several people: one piece). 10 parts = split per person: ONLY after the owner says yes
$PY scripts/fig.py soles $J/JOB.yaml final.npz final_flat.npz
$PY scripts/fig.py parts $J/JOB.yaml final.npz parts/ --person person.npy --soles
# 11 export: 4-head plan at the print tilt, else upright, else exit 2 with the colliding colours and the options
$PY scripts/fig.py export $J/JOB.yaml $J/models/parts/ parts/*.npz --slice
# 12 gate: spec, circles, objects, read-back, AUTOCHECK leak guard (every part, six views; fails on leaks >= 0.5 mm2),
#    print_gate --slice.  One exit code.
$PY scripts/fig.py gate $J/JOB.yaml $J/models/parts/*.3mf --npz parts/*.npz --slice
$PY scripts/verify_3mf.py <each delivered .3mf>
# 13 preview sheets of the EXPORTED files: hero front, turnaround, unlit paint, face cards, eye strip
$PY scripts/preview_sheets.py $J/models/parts/*.3mf -o $J/renders/ --measure $J/intake/measure.json
# 14 base + plaque from the parts' own footprint (text only unless asked, RULES 5.8)
$PY scripts/fig.py base $J/JOB.yaml $J/base/ --figure parts/*.npz --render
```

What is NOT shared yet, said plainly: step 4 (labels) and step 6 (the crease cut) are still job code. The one
colour cut (`colour_cut.py`, WORKFLOW_V2 section 6 step 9) and the thin-object locks are not built. Start a job's
chain from the most recent job that used this order, and keep every model number in the job's JSON files
(contacts.json, circles.json, objects.json), never in a shared script (RULES 8.4).

## Owner circles (each review round)

```sh
$PY scripts/circles.py from-screenshot shot.jpg --model final.npz --palette palette.json --ref sent_render.png \
    --view NAME ANGLE X0 X1 Z0 Z1 --circles circles.json --round N      # stubs of kind "todo" + an overlay to check
```
Write the real expectation into each stub (the tool cannot know which colour is the leak). Fix the cause in
`contacts.json` / `corrections.json`; the fixture then stays in `circles.json` so the spot cannot come back
(RULES 4.8). Corrections and fixtures stay separate files. Measure every round before sending.

## Contact methods (one per contact, no default; `contacts.py methods` prints the record)

| Method | Use it for |
|---|---|
| `primitive` (ellipse, rect, frame, crescent, stroke, polygon, clip) | buckle, buttons, teeth crescent, hairline join |
| `refit` | a rough brow / moustache / teeth piece replaced by a designed band or pinned crescent |
| `grow` | raised features only partly coloured (brows); never across a sharp concave crease |
| `proud` | a thumb or fist resting on a garment |
| `cut` | ONE clear crease only (a hand going into a pocket). It failed on teeth, buckle and thumb |

Order matters: a stroke on a smooth surface is erased by a crease cut that runs after it. `--stage pre` holds
grow / proud / cut, `--stage post` holds primitive / refit.

## Owner rules that decide the colouring (full text and sources in RULES.md)

- **Zero hand-painting** (4.1): pause swaps at the print tilt on the whole piece, then re-plan the turn / tilt,
  then ASK the owner (split or merge a colour only with his OK). State leftover paint in mm2.
- **Palette only from shelf spools** (4.2). Skin prints pale peach-beige; see RULES 9.10 for the hexes.
- **Mouth** (4.3): never black inside, no smile lines, teeth = one smooth white crescent pinned at the corners,
  lips stay skin, no pink or grey.
- **Hair, brows, moustache** solid smooth shapes; two-tone hair prints one grey (4.4).
- **Glasses**: complete solid rims and hinges; nothing frame-coloured on lenses, cheeks or nose (4.5).
- **Edges smooth like the art**: cut triangles along the boundary, never triangle sawtooth (4.6).
- **Colour from geometry and the approved art**; the Tripo texture is evidence only; hidden walls and undersides
  take the colour of their object (4.7).
- **Eyes, Pixar** (4.9): white almond = the sculpted opening; big round BLACK iris 0.52 x opening height, clipped
  by both lids; one white catchlight on the ART's side, same side on both eyes; thick black upper lash; never brown; never texture eyes.
- **Eyes, semi-realistic** (4.10): never enlarged; black iris 0.8 x visible opening, clipped by the lids; equal in
  both eyes; thin upper lash; NO catchlight; traced on the grey sculpt; turned heads designed in the face frame.
- **Bindi, tilak, mole** = flat paint, never a bump (3.6). **5 fingers** on every hand, checked on the mesh (3.4).
- **Print tilted face-up** about -45 deg only with 0-2 stops, else straight; every pause and head plan at the
  tilted Z; 0.16 mm layers for the whole print; support enforcer on the base (5.1-5.13; CLAUDE.md "Print
  orientation").
- **Several people: ONE PIECE exactly as Tripo made it; NEVER split without asking the owner** (5.6, owner
  2026-12-05: "never split before asking me"). Find the pause plan on the whole piece (turn about Z x tilt scan:
  `projects/couple_gown_sherwani/tools/orient_scan.py`). Split only for big models (the 6-person family) or when no
  pause plan exists, and only after the owner says yes.
- **Flat soles**, at least 80 % of the footprint (5.7). **paint_color only**, never colorgroup or basematerials (5.9).
- **Previews** (section 7): filament colours and designed eyes, never the Tripo texture; flat-lit; hero = straight
  front; always the 4-side turnaround; plain studio sweep, no props.
- **Heights**: ONLY 130, 150 or 180 mm, never 120 (owner 2026-12-04); ask which when the job does not say. Export does
  not scale: scale the final npz and declared.json to the height first (RULES 9.12).

## Never retry (measured; the table with evidence is RULES section 8)

k-means texture routing as the colour decision; a majority filter as the leak cure by itself; `--black-chroma`
without a mid-dark slot; enlarged, ellipse, texture-blob or brown eyes; mouth sculpting, smile-line painting,
lipstick; two-tone hair in print; contour split `--iter 2` or more; a Z clamp after contour split; PyMeshFix on
small parts; `ai_completion` to close parts; joining two separately generated people; procedural arm re-poses;
colorgroup / basematerials delivery; signing off from `colorize_3mf.py --preview` (it fakes speckle that is not in
the model, EXP-020) or from slicer screenshots.

## Handoff report (every delivered file; RULES 6.2, CLAUDE.md "Handoff reporting")

Path; height and W x D x H; filament count **with the hex list**; watertight / open edges / body count; face
distribution percentages; the render of the exported file; **any deviation from the approved art**; the tilt and
the pause heights at that tilt (`<name>.print-notes.txt` from `fig.py export`); hand-paint area in mm2 (target 0);
and **which checks were actually run**, saying plainly if the file has not been opened in a slicer.
Write `projects/<job>/README.md` with the palette, the exact commands and any deviation; `projects/` is gitignored.

## Old path (retired 2026-12-02, kept runnable)

The P1/P2 texture router (`gen_textured_for_color.py` -> `colorize_3mf.py --palette ... --obj` ->
`render_3mf.py` -> `colorgroup_to_painted.py`) and its knobs (`--black-chroma 8`, `--open "#HEX=6"`,
`--color-space lab --luma-weight 0.35`, `--dark-below`) still run: the retired tools are in `scripts/legacy/` with
stubs at their old paths (`scripts/legacy/README.md`), and `selftest.py` still covers them. Their measured
"why" is `docs/auto_coloring.md` (EXP-020, 022, 023). Use it only for a quick single-figure draft, and never
deliver its colorgroup output. Tripo facts that still hold: `convert_model` takes `format: 3mf` only (glb returns
HTTP 400), status `expired` is terminal, and many GLBs are already watertight after a weld, so check with
`intake.py` before paying for `convert_model` (RULES 1.8).
