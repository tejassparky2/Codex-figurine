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
