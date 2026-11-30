# Handoff — figurines pipeline, Windows

Continue work in `C:\Users\tejas\Documents\figurines`. Shell is PowerShell with
Git Bash also available. Python is 3.13 with numpy 2.x (`ndarray.ptp()` was
REMOVED — use `np.ptp(a)`).

## Immediate task

**Install headless Blender and use it to fix colours on the wedding couple
model.** This was explicitly asked for twice; do it rather than substituting
another approach.

Two routes — try B first, fall back to A:

- **A.** `winget install --id BlenderFoundation.Blender -e --accept-package-agreements --accept-source-agreements`
  then drive it as `blender --background --python script.py`.
- **B.** `pip install bpy` — true in-process headless Blender, but the wheel
  requires **Python 3.11** and this machine runs 3.13, so it will probably fail.
  Confirm with `python --version` before spending time on it.

Nothing has been installed yet.

### What Blender is actually for here

The colour source is a single **4096x4096 JPEG texture atlas** inside the GLB.
Useful jobs: high-fidelity Cycles/EEVEE renders to inspect defects properly
(the in-repo renderer is a flat-shaded splat), and UV/texture-space operations
on that atlas. Do NOT try to drive a paint GUI through synthetic clicks — that
was attempted earlier in this project with Bambu Studio and does not work.

## State of the wedding couple job

`projects/wedding couple/` — client model, **supplied by the user as a Tripo
GLB** (so there is no `_tasks.json` for it, and none is needed).

```
models/wedding_couple_textured.glb   source, 4096^2 JPEG atlas, 1 material
models/wedding_couple_6col.3mf       DELIVERED, 6 filaments, verified
models/wedding_couple_5col.3mf       DELIVERED, 5 filaments, verified
models/snapmaker_u1/                 copies of both
work/mesh.npz                        v, f, vcol  (welded mesh + TRUE texture colour per vertex)
work/{build_mesh,paint,fix_bleed,restore_lashes}.py
```

65.29 x 45.00 x 140.00 mm, bodies=1, **1 open edge, 7 non-manifold**, both files
pass `verify_3mf.py`.

Palette: `#6E1F18` maroon (turban/shawl/shoes) · `#10326F` blue (saree) ·
`#C2924A` gold (border/dupatta/jewellery) · `#E7D5B8` cream (sherwani/blouse/
garland) · `#C08A5A` skin · `#2B170E` hair. The 5-colour file merges hair into
maroon.

### Colour work already done — do not redo or undo

1. Geometry taken from the GLB, not from a paid `convert_model` call. Welded by
   position: 10 open edges, 1 body. Four pinhole loops were closed by fanning
   each from its own centroid; one 2-vertex sliver remains.
2. Gathering uses **ten** tones measured on the model, each routed to the
   nearest of the six filaments. Six tones alone put 54.77% of the surface in
   one warm slot because skin/gold/cream sit within ~dE 22.
3. `clean_regions.py --min-area 4.0` removed 6,902 speckle islands (559 mm2).
4. Tripo's texture bleeds the groom's maroon turban onto the bride's hair as a
   genuine `#6B2F17` band. Fixed by `work/fix_bleed.py`, which keys on an
   island's **boundary** (>75% owned by one foreign colour, island <120 mm2).
   A cut plane would have caught the real turban, which drapes over her head.
5. Step 3 silently removed **both sets of eyelashes**. Restored by
   `work/restore_lashes.py`: of the 30.90 mm2 of dark features absorbed into
   skin, `L* < 40` is lash/brow/beard (17.78 mm2, restored as hair) and
   `L* 40-50` is face shadow (correctly left as skin).

### Still open on this job

- The client may report that the **maang tikka chain or the kalgi edge** are
  thinned — same cause as the lashes, same fix, widened to those regions.
- A **bride/groom split** would remove the need to merge anything: each half
  needs exactly five (groom = maroon, cream, gold, skin, hair; bride = blue,
  gold, cream, skin, hair). That is the `figurine-split` skill. Not started.

## Hard rules (from CLAUDE.md — do not cross silently)

1. **Approval gate.** Never run a Tripo command until a human has approved a
   specific render. `projects/<slug>/approved/` is the sole input to Stage 3.
   **Tripo credit is currently exhausted** (HTTP 403, code 2010).
2. **Verification gate.** `render_3mf.py` AND `verify_3mf.py` run on every
   delivered file, every time.
3. **Never delete `<n>_tasks.json`** — Tripo has no task-listing endpoint.
4. **Never `git add -A`.** Stage specific paths by name. `projects/` and
   `archive/` are gitignored; `site/` and `scad/` are the user's own untracked
   work and must be left alone.
5. Durable knowledge goes in `docs/auto_coloring.md` as a numbered EXP entry,
   never only into a project folder. Latest is **EXP-071**.
6. Always pass `--obj` when colourising. Never ship `--encoding basematerials`.
7. Do not edit `figurine.py`, `colorize_3mf.py`, `live_test.py`, `selftest.py`.
8. Run `python scripts/selftest.py` (25 offline checks, free) before and after
   touching geometry or colour code.

## Gotchas that have already cost time

- `render_3mf.py` orbits the Z axis **horizontally**, so on a flat part it only
  shows edge-on profiles, and from the far side art reads **mirrored** — that
  is the camera, not the mesh. Verify with an explicit top-down camera.
- An axis permutation like `v[:, [2,1,0]]` is a **reflection (det -1)**: it
  inverts every normal and mirrors the art. Check the determinant; use a cyclic
  permutation or negate one entry.
- Only **OpenSCAD 2021.01** is installed (`C:\Program Files\OpenSCAD`), which
  has no `textmetrics()`. The user says they run a newer one; its path has not
  been found.
- Area is the wrong discriminator for anything linear (lashes, brows, lip
  lines, thin trim). **Boundary for bleed, lightness for thin features, area
  only for true speckle.**

## Other jobs in flight

- `projects/navy shirt man/` — DELIVERED. `navy_shirt_man_5col.3mf` and a
  4-colour version with **blank eyes** (8.30 mm2, for the client to paint).
  Hair was separated from the navy shirt by **blue chroma** (b* -22 vs +0.5),
  since they are only dE 21 apart and touch at the nape.
- `projects/manya keychain/` — the **relief build**
  (`models/manya_keychain_4col.3mf`) is the good deliverable, verified
  watertight. A separate Tripo-based version has an unresolved colour fault
  (letters print black, the bow prints red) and was abandoned mid-diagnosis;
  Tripo's own texture is correct, so the fault is in the transfer.

Start by reporting what you find, then proceed.
