# bambu_simplify: Bambu Studio's own "Simplify model" as a command-line exe

Owner, 2026-12-05: "use bambu opensouce tools for detailing level simplify".

## What is here
- `vendor/libslic3r/QuadricEdgeCollapse.cpp`, `QuadricEdgeCollapse.hpp`, `MutablePriorityQueue.hpp`: **unchanged**
  copies from Bambu Studio (https://github.com/bambulab/BambuStudio, AGPL-3.0), commit in `vendor/COMMIT`
  (2273faba1db5df289d62bb06884547c632bb9768, fetched 2026-12-05).
- `vendor/GUI/GLGizmoSimplify.cpp`: unchanged, kept only as the source of the detail-level table (not compiled).
- `shim/TriangleMesh.hpp`, `shim/tbb/parallel_for.h`: the few libslic3r / oneTBB types the vendor file uses
  (indexed_triangle_set, Vec3f/d/i, coord_t, ArithmeticOnly; a std::thread parallel_for). Glue, no algorithm.
- `main.cpp`: reads / writes a small binary mesh and calls `Slic3r::its_quadric_edge_collapse` the way the GUI
  does (error mode: triangle_count 0 + max_error; count mode: wanted count + max float).
- `third_party/eigen-3.4.0`: Eigen headers (MPL-2.0).
- `LICENSE`: AGPL-3.0 (Bambu Studio's). The exe links Bambu code, so it is AGPL; our Python only runs it as a
  separate program (`scripts/f1/bambu_simplify.py`).

## Build (MSVC Build Tools 2022, x64)
`build.bat` -> `bambu_simplify.exe` (about 1 min).
Not in git (rebuild them): `bambu_simplify.exe`, `*.obj`, and `third_party/eigen-3.4.0` (6.9 MB of Eigen 3.4.0
headers: unzip the official eigen-3.4.0 release from https://gitlab.com/libeigen/eigen/-/releases into
`third_party/`).

## Use
```
bambu_simplify.exe in.bin out.bin --max-error 0.01     # GUI detail level 1
bambu_simplify.exe in.bin out.bin --count 800000        # GUI ratio mode
python scripts/f1/bambu_simplify.py model.3mf --levels  # faces at every GUI level
python scripts/f1/decimate.py model.glb out.npz --bambu-level 1 --print-height 130   # F1: before colouring
```
Detail level -> max_error (GLGizmoSimplify.cpp `on_dialog_detail_changed`): 0 -> 1e-3, 1 -> 1e-2, 2 -> 0.1 (the
default), 3 -> 0.5, 4 -> 1.0.  max_error is the quadric error (sum of squared distances to the face planes around a
vertex, unit normals, unweighted: mm^2 of the model as placed), so the mesh must be at PRINT size.
The GUI suggests simplifying an object with one volume and >= 1,000,000 triangles (`triangles_to_suggest_simplify`).

## Checked
Teal bust READY file (1,870,540 triangles, 130 mm): level 0 -> 428,362, **level 1 -> 178,542** (the owner's
screenshot of Bambu Studio's dialog shows exactly 1,870,540 -> 178,542), level 2 -> 72,902, level 3 -> 39,816,
level 4 -> 30,592; about 40 s per level.
