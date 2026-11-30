# Verification and geometry tools for coloured figurine meshes (research notes, 2026-11-30)

Scope: open-source tools and methods to (a) verify and repair printable, per-triangle-coloured figurine meshes (1.5–5M triangles, 4–6 filament labels, paint_color 3MF, Snapmaker U1, 0.4 mm nozzle, 120–150 mm tall) and (b) check the 3D result against a customer-approved 2D chibi/Pixar image for likeness and colour. Notation: **[unverified]** = from prior knowledge, not confirmed by a source fetched in this pass. **Licence matters**: the figurines are sold, so "non-commercial / research-only" licences are flagged as blockers.

Defect key used below: LEAK = colour leak, SPECK = isolated specks, JAG = jagged colour edges, FEAT = wrong eyes/brows/lips, LIKE = likeness drift, FING = wrong finger count, SOLE = curved soles, NM = micro-edges / slicer non-manifold reports, THIN = parts below nozzle width.

## 1. Mesh geometry libraries and repair (attribute preservation, speed, licence)

### Takeaway
Only **manifold3d** (Apache-2.0, Windows wheels, current release 3.5.5 from 2026-11-13) has built-in provenance tracking (`runOriginalID`, per-triangle `faceID`) that lets per-triangle paint labels survive booleans and simplification, and its simplifier keeps every edge between triangles with different `faceID`s. Every other repair tool (PyMeshFix, PyMeshLab, fTetWild, voxel remeshing) should be treated as attribute-destroying. Labels then have to be re-projected from the original mesh with a closest-point query (Open3D `RaycastingScene`) or a vertex-collapse map (fast-simplification). MeshLib is technically strong but needs a paid licence for commercial use.

### Cited Findings
**manifold3d (Manifold)**
- PyPI `manifold3d` 3.5.5, released 2026-11-13. Apache Software License. Python ≥3.9, wheels for CPython 3.9–3.15 including **Windows x86-64 and ARM64**. Claims "full support for arbitrary vertex properties" and IDs that track which input object and face each output face came from — [PyPI manifold3d](https://pypi.org/project/manifold3d/)
- The PyPI page recommends trimesh for Python file I/O when using vertex properties or materials. It advises against STL (lossy, can lose manifoldness on re-import) in favour of 3MF, or glTF with `EXT_mesh_manifold`. Python API docs are thin: use `help(manifold3d)` and the C++ docs — [PyPI manifold3d](https://pypi.org/project/manifold3d/)
- `MeshGL.runOriginalID`: the ID of the input mesh each output triangle run came from, "ideal for reapplying materials to the output mesh". `faceID`: an optional per-triangle source-face ID; when auto-generated it is a triangle index into the original mesh. **"Simplification will maintain all edges between triangles with different faceIDs."** — [Manifold MeshGLP docs](https://manifoldcad.org/docs/html/structmanifold_1_1_mesh_g_l_p.html)
- Converting MeshGL → Manifold keeps vertex properties and merges only positions via the merge vectors — [Manifold MeshGLP docs](https://manifoldcad.org/docs/html/structmanifold_1_1_mesh_g_l_p.html)
- I did not confirm how `faceID` / `runOriginalID` are exposed on the Python `MeshGL` object — [search summary of Manifold docs](https://manifoldcad.org/docs/html/mesh_8h_source.html) (marked as a gap below)

**MeshLib (`pip install meshlib`)**
- Free only for non-commercial and educational use. Commercial use needs a paid licence. It is not under an OSI-approved licence — [MeshLib licence docs](https://meshlib.io/documentation/License.html), [MeshLib licence options](https://meshlib.io/license/), [Wikipedia: MeshLib](https://en.wikipedia.org/wiki/MeshLib)
- The C++ API has `computeRayThicknessAtVertices` (distance along the inverted normal to the nearest mesh hit, FLT_MAX if no hit) and `computeInSphereThicknessAtVertices` (diameter of the maximal inscribed sphere; settings `maxRadius`, `maxIters`, `minShrinkage`). The older `computeThicknessAtVertices` is deprecated. A C binding exists — [MeshLib MRMeshThickness.h](https://meshlib.io/documentation/Cpp/MRMeshThickness_8h_source.html), [C API](https://meshlib.io/documentation/C/MRMeshThickness_8h_source.html)
- The vendor markets wall-thickness and gap analysis for QA and offsetting for 3D printing. A smaller `meshlib-core` package exists for headless use — [PyPI meshlib](https://pypi.org/project/meshlib/)

**PyMeshLab (MeshLab filters in Python)**
- Repair filters: `meshing_repair_non_manifold_edges` (removes non-manifold edges by deleting faces or splitting vertices), `meshing_repair_non_manifold_vertices`, `meshing_remove_duplicate_vertices`, `meshing_remove_null_faces` (zero-area faces), `meshing_remove_connected_component_by_diameter`, `meshing_remove_connected_component_by_face_number`, `meshing_close_holes` — [PyMeshLab filter list](https://pymeshlab.readthedocs.io/en/latest/filter_list.html)
- Diagnostics: `compute_selection_by_self_intersections_per_face`, `compute_selection_by_small_disconnected_components_per_face`, and the shape-diameter (thickness) filters `compute_scalar_by_shape_diameter_function_per_vertex` (CPU, rays shot inward) and `..._gpu` (cone of rays, depth peeling). Ambient occlusion is `compute_scalar_ambient_occlusion` (Embree3) — [PyMeshLab filter list](https://pymeshlab.readthedocs.io/en/latest/filter_list.html)
- Colour transfer filters: `compute_color_from_texture_per_vertex`, `compute_color_transfer_face_to_vertex`, `compute_color_transfer_vertex_to_face`, `compute_color_transfer_mesh_to_face` — [PyMeshLab filter list](https://pymeshlab.readthedocs.io/en/latest/filter_list.html)
- Licence: PyMeshLab is GPL-3.0 **[unverified in this pass]** — [repo](https://github.com/cnr-isti-vclab/PyMeshLab)

**PyMeshFix**
- Wraps Marco Attene's MeshFix (hole filling and repair). The current project is GPL-3.0. Upstream MeshFix is dual-licensed (GPL or commercial). Some third-party metadata wrongly lists MIT or AGPL — [GitHub pyvista/pymeshfix](https://github.com/pyvista/pymeshfix), [PyPI pymeshfix](https://pypi.org/project/pymeshfix), [SourceForge MeshFix](https://sourceforge.net/projects/meshfix/)
- The API takes vertex and face arrays only (`MeshFix(v, f).repair()`), so there is no attribute channel — [PyPI pymeshfix 0.10](https://pypi.org/project/pymeshfix/0.10/)

**libigl Python bindings**
- Wrapper and core are MPL-2.0. `igl.copyleft` is GPL. The nanobind bindings are "still under active development and should still be considered alpha quality". Install with `pip install libigl` — [libigl-python-bindings](https://www.github.com/libigl/libigl-python-bindings)
- `igl.ambient_occlusion(v, f, p, n, num_samples)` is exposed. `shape_diameter_function` exists in C++ (per-vertex or per-face overloads). A Python binding was added in a 2017 fork, but I found no current nanobind signature — [igl docs](https://libigl.github.io/libigl-python-bindings/igl_docs), [old binding commit](https://git.inf-cv.uni-jena.de/3DFaces/libigl_Martin/src/c68759b41d81d3c6ba5422fc40ead209317272f6/python?lang=mn-MN)
- OrcaSlicer vendors libigl, including `shape_diameter_function.h` in `deps_src/libigl` — [Orca mirror](https://git.trueserve.org/PublicCodeMirror/OrcaSlicer-bambulab/src/branch/main/deps_src/libigl/igl/shape_diameter_function.h)

**Open3D**
- `open3d.t.geometry.RaycastingScene.cast_rays` returns `t_hit`, `geometry_ids`, `primitive_ids` (triangle index of the hit, or `INVALID_ID`), `primitive_uvs` (barycentrics) and `primitive_normals` — [Open3D ray casting tutorial](https://www.open3d.org/docs/latest/tutorial/geometry/ray_casting.html), [RaycastingScene API](https://www.open3d.org/html/python_api/open3d.t.geometry.RaycastingScene.html)
- Licence MIT, Embree backend **[unverified in this pass]** — [Open3D repo](https://github.com/isl-org/Open3D)

**fTetWild / pytetwild**
- fTetWild is MPL-2.0. The `pytetwild` wrapper (MPL-2.0) has prebuilt wheels for Python 3.8–3.12 on **Windows** and Linux x64: `pytetwild.tetrahedralize("in.ply")` → vertices and tets — [PyPI pytetwild](https://pypi.org/project/pytetwild), [fTetWild repo index](https://awesome.ecosyste.ms/projects/github.com%2Fwildmeshing%2FfTetWild)
- It handles self-intersections, gaps and imperfections using exact rationals plus a tolerance. The winding-number step still needs reasonably consistent orientation — [fTetWild paper (arXiv 1908.03581)](https://arxiv.org/abs/1908.03581v2)

**Decimation with attribute mapping**
- `fast-simplification` (pyvista; Python wrapper of Fast-Quadric-Mesh-Simplification): `simplify(..., return_collapses=True)` returns the collapse sequence. `replay_simplification` returns an original→decimated vertex index map, which "can be used to transfer field data". `simplify_mesh` stores collapses in field data `fast_simplification_collapses` — [GitHub fast-simplification](https://github.com/pyvista/fast-simplification), [replay example](https://pyvista.github.io/fast-simplification/examples/replay.html)

**Slicer-side "non-manifold" reports (NM)**
- Common definition: a non-manifold edge is shared by more than two faces. Duplicate (overlapping) vertices "create phantom edges and false non-manifold warnings" (vendor blog) — [Meshy blog](https://www.meshy.ai/blog/fix-non-manifold-edges-stl-repair)
- Anecdote: Orca's "Fix Model" took about 2 s, but after export and re-import Bambu Studio still flagged fewer than 10 non-manifold edges — [Bambu forum](https://forum.bambulab.com/t/how-long-should-fixing-a-model-take/252982)
- PrusaSlicer reports e.g. "16 open edges, auto-repaired 106 errors" and repairs can leave artefacts — [Prusa forum / OpenSCAD list](https://lists.openscad.org/empathy/thread/KB6GS2JJ7H6A3FGAB7UWRFJLOOERD663), [Prusa forum](https://forum.prusa3d.com/forum/prusaslicer/looking-for-a-workflow-to-fix-open-edges-in-my-model)

### Inferences
- **Attribute-preserving repair strategy.** Run any destructive repair (PyMeshFix, fTetWild, PyMeshLab non-manifold repair, voxel remesh) only on geometry. Then **re-transfer labels**: for each output triangle centroid, call Open3D `RaycastingScene.compute_closest_points` **[method name from prior knowledge, verify]** against the original painted mesh and take that triangle's label. Clean boundaries afterwards with the existing contour-split step. This keeps trimesh out of the core and works with any repair tool.
- **manifold3d as a colour-aware simplifier/cleaner.** If the colour label (or a label×region ID) is written into `faceID`, the documented rule "simplification will maintain all edges between triangles with different faceIDs" means `Manifold.simplify()` can shrink a 5M-triangle mesh without moving colour boundaries. Verify on a fixture that the Python binding accepts a user-supplied `faceID` array.
- **Micro-edge / NM root cause.** Slicer counts can diverge from our numpy check if the slicer welds vertices differently (exact float32 match vs tolerance) or if our export keeps near-duplicate vertices or zero-area slivers. That is consistent with the "phantom edges" note. A local check should mirror the slicer: (1) cast to float32 as written in the 3MF; (2) weld exact duplicates only; (3) count edges with incidence ≠ 2; (4) count triangles with area < 1e-6 mm² or an edge < 1e-4 mm; (5) count T-junctions. Thresholds are illustrative.
- **Licence triage for a commercial shop.** Safe: manifold3d (Apache), libigl core (MPL), fTetWild (MPL), fast-simplification (MIT **[unverified]**), Open3D (MIT **[unverified]**). GPL tools (PyMeshLab, PyMeshFix) are fine as internal tools that are not distributed **[legal interpretation, not advice]**. MeshLib needs a paid licence.

### Gaps
- No published benchmark found for any of these libraries on 1.5–5M-triangle meshes (repair, simplify, ray-cast throughput). This needs a local timing run.
- Python exposure of manifold3d `faceID` / `runOriginalID` is not confirmed. Check `help(manifold3d.Mesh)`.
- CGAL Python bindings (cgal-swig-bindings) and OpenVDB / pyopenvdb Windows availability and licence were not researched in this pass.
- Whether PyMeshLab's quadric edge collapse preserves face colours or quality was not confirmed (that part of the filter list was not retrieved).
- How OrcaSlicer (and the Snapmaker Orca fork) counts "non-manifold edges" (open edges after which weld?) was not found. Read `libslic3r` TriangleMesh stats in the source.

## 2. Printability analysis (thin walls, feature size vs nozzle, overhangs, flat base, islands, colour-feature width)

### Takeaway
No maintained open-source "printability analyser" covers our needs. The building blocks exist: ray-based thickness (Open3D ray casting, PyMeshLab SDF, MeshLib ray / in-sphere thickness), Blender's 3D Print Toolbox checks (thin, sharp, overhang, intersections, degenerate), and the voxel thin-region method of Telea & Jalba. Colour-feature width versus the 0.4 mm line width, per-layer colour counts at the owner's tilt, and flat-sole detection have to be built in-house.

### Cited Findings
- Blender 3D Print Toolbox checks:
  - **Solid** (non-manifold, bad contiguous edges), **Intersections**, **Degenerate** (zero-area faces, zero-length edges);
  - **Distorted**, **Thickness** ("Faces that form very thin geometry might be missed entirely by the slicer ... marked as Thin"), **Sharp edges**, **Overhang**;
  - **Make Manifold** clean-up, and in Edit Mode it selects the offending elements.

  Sources: [Blender manual 4.1](https://docs.blender.org/manual/en/4.1/addons/mesh/3d_print_toolbox.html), [Blender manual 3.6](https://docs.blender.org/manual/en/3.6/addons/mesh/3d_print_toolbox.html)
- In Blender 4.2+ the toolbox ships via the Extensions platform rather than bundled **[unverified]**.
- Voxel-based printability method: voxelises a closed mesh, classifies thin regions against a user thickness and computes printability metrics (Telea & Jalba, ISMM 2011) — [paper PDF](https://webspace.science.uu.nl/~telea001/uploads/PAPERS/ISMM11/paper.pdf)
- Survey (Open Source Ecology wiki): mostly paid printability analysers, no free open-source equivalent — [OSE wiki](https://wiki.opensourceecology.org/wiki/Analyzing_STL_Files)
- Commercial references: Shapeways' wall-thickness visualisation (safe / suspect / unsafe) and PTC Creo printability checks (thin walls, narrow gaps). Meshy's API thin-wall check uses a 1.0 mm FDM minimum — [Shapeways blog](https://shapeways.com/blog/?p=2482), [PTC Creo help](https://support.ptc.com/help/creo/creo_plus/usascii/manufacturing/3d_printing/About_3D_Printing_Analysis.html), [Meshy API](https://docs.meshy.ai/api/analyze-printability.md)
- Thickness primitives: MeshLib ray and in-sphere thickness — [MeshLib](https://meshlib.io/documentation/Cpp/MRMeshThickness_8h_source.html). PyMeshLab SDF CPU/GPU — [PyMeshLab](https://pymeshlab.readthedocs.io/en/latest/filter_list.html). libigl `shape_diameter_function` — [libigl header mirror](https://git.inf-cv.uni-jena.de/3DFaces/libigl_Martin/src/master/include/igl/shape_diameter_function.h). SDF is "a scalar function ... measuring the neighborhood diameter of the object at each point" — [Fast and robust SDF (PLoS One / PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5786294/)
- A small open-source script (`bambu-studio-ai/analyze.py`) runs trimesh-based wall and overhang checks with printer and material settings. It is a Chinese-language mirror page, quality unknown — [gitcode mirror](https://gitcode.csdn.net/6a262d9310ee7a33f27939ca.html)

### Inferences
Designs for checks to build ourselves. All operate on our own numpy arrays with per-triangle labels and need no trimesh.

- **THIN: wall thickness map.**
  - Build one Open3D `RaycastingScene` on the welded mesh.
  - For each face centroid, offset by ε along −n and cast K rays in a 60–120° cone around −n. Thickness is the median `t_hit` (this is the SDF).
  - Flag faces below 0.8 mm (two 0.4 mm perimeters) as "risky" and below 0.4 mm as "will vanish".
  - Group flagged faces into connected components and report the area and location of each (fingers, ear tips, hair strands, garland strings).
  - About 5M faces × 8 rays is 40M rays, a size Embree-class CPU ray casting is designed for (timing unverified).
- **THIN for colour: feature width under line width.**
  - For each label region, compute an in-surface "erosion": geodesic distance from the region boundary over the face-adjacency graph (Dijkstra on centroid distances, or the heat method).
  - Any region whose maximum interior distance is below about 0.2–0.3 mm (half a 0.4 mm line) cannot be laid down as its own extrusion line. It becomes speckle or vanishes in the slicer.
  - This targets brows, lash lines, lip lines, saree borders and pupil dots. Report as "features < 1 line wide", with a render crop.
- **SPECK / LEAK:** run connected components per label over face adjacency. Any component with area below about 1 mm² (illustrative), or fewer than N faces, is a speck. A component of label L that touches a semantic region where L is not allowed (e.g. black inside skin outside eye/brow masks) is a leak. Semantic regions come from the face/hand masks in §4/§5.
- **JAG:** for each colour boundary polyline, compute the ratio of its length to the length of a smoothed copy (e.g. Laplacian-smoothed polyline). A sawtooth along triangle edges gives a ratio of about 1.3–1.4 versus about 1.0 for a clean cut. Flag boundaries above a threshold set on golden fixtures.
- **SOLE: flat-base check.**
  - In the owner's tilted print frame (−34.5° default, per CLAUDE.md), take faces within 0.2 mm of the plate plane.
  - Require normals within about 5° of −Z and a contact-area ratio of at least about 70% of the sole's convex hull.
  - Also check the glue plane: the sole's planarity RMS in the figure's own frame should be below 0.1 mm.
  - A curved sole shows as a small contact patch with high RMS.
- **Overhang / support on face:** in the tilted frame, mark faces whose normal points down by more than the overhang angle (e.g. 45° from vertical, illustrative). Intersect them with the face/hair semantic mask. Any support contact on the face is a fail.
- **Per-layer colour count at the tilt (head-swap feasibility):** rotate by the tilt and bin faces by Z in 0.3 mm windows. Count distinct labels per window; more than 4 means there is no pause plan. This is the CLAUDE.md rule automated.
- **Islands per layer:** slice at layer height (e.g. 0.2 mm) by intersecting triangles with Z-planes in numpy. Count new 2D components that have no overlap with the previous layer (island starts). Flag islands that are not supported by the plate or by a support region.

### Gaps
- No open-source tool found that measures colour-region width against extrusion width. This appears to be novel, so build it.
- No validated threshold numbers for Snapmaker U1 PLA minimum printable wall or feature size were found in this pass.
- Orca / Snapmaker Orca printability warnings (thin walls, "detect thin wall" behaviour) were not documented here.

## 3. Rendering for QA (headless, Windows, NVIDIA; triangle-ID label maps)

### Takeaway
For depth-tested triangle-ID / label maps on Windows, the lowest-risk options are:
- **Open3D ray casting** (CPU, `primitive_ids` per pixel, no GPU context needed);
- **moderngl** standalone WGL context (GPU, writing triangle IDs into an integer framebuffer);
- the **bpy** wheel for final beauty renders.

**nvdiffrast** gives triangle IDs directly but its licence forbids commercial use. **PyTorch3D** has no official Windows wheels. **pyrender** headless needs EGL or OSMesa, which are Linux-centric.

### Cited Findings
- **nvdiffrast**:
  - The rasteriser output is a float32 image with (u, v, z/w, triangle_id). The ID is offset by one, and empty pixels are 0 — [nvdiffrast docs](https://nvlabs.github.io/nvdiffrast)
  - On Windows it needs an external compiler for the CUDA kernels — [nvdiffrast docs](https://nvlabs.github.io/nvdiffrast)
  - Install: `pip install git+https://github.com/NVlabs/nvdiffrast.git --no-build-isolation` — [GitHub](https://github.com/NVlabs/nvdiffrast)
  - Licence: "Nvidia Source Code License (1-Way Commercial)". The work "only may be used or intended for use non-commercially", meaning "research or evaluation purposes only and not for any direct or indirect monetary gain" — [LICENSE.txt](https://raw.githubusercontent.com/NVlabs/nvdiffrast/main/LICENSE.txt)
- **Open3D ray casting**: `cast_rays` returns per-ray `primitive_ids` and `t_hit`. The tutorial builds a pinhole ray grid (`create_rays_pinhole`) to render depth or ID images — [Open3D ray casting tutorial](https://www.open3d.org/docs/latest/tutorial/geometry/ray_casting.html)
- **bpy**:
  - Windows x86-64 wheels exist, e.g. `bpy-4.5.0-cp311-cp311-win_amd64.whl` (326.6 MB). Each release is tied to one Python version (cp311 for 4.x) — [PyPI bpy 4.5.0](https://pypi.org/project/bpy/4.5.0/)
  - Older versions are removed from PyPI but can be installed from `download.blender.org/pypi/` — [PyPI bpy](https://pypi.org/project/bpy/)
  - A 5.0.0 listing exists — [PyPI bpy 5.0.0](https://pypi.org/project/bpy/5.0.0/)
  - Building Blender as a module is "not officially supported" in the regular-release sense — [Blender wiki](https://wiki.blender.org/wiki/Building_Blender/python_module/)
- **moderngl**: the default Windows backend is WGL (opengl32.dll). A headless context is `moderngl.create_context(standalone=True)`, with offscreen rendering via `ctx.simple_framebuffer(...)`. The EGL backend is Linux-only — [moderngl docs](https://moderngl.readthedocs.io/en/stable/topics/context.html)
- **pyrender**: headless needs EGL (GPU) or OSMesa (CPU) set via `PYOPENGL_PLATFORM`, and the docs do not cover Windows — [pyrender offscreen docs](https://pyrender.readthedocs.io/en/latest/examples/offscreen.html)
- **PyTorch3D**: no official Windows install instructions. An older forum statement says conda builds are Linux-only and pip Mac-only. Community wheels exist, e.g. `pytorch3d-0.7.8+pt2.6.0cu118-cp312-cp312-win_amd64.whl` — [PyTorch forum](https://discuss.pytorch.org/t/pytorch3d-install-options/137532), [Zenn](https://zenn.dev/kurogane/scraps/b461a6f34a6420), [prebuilt wheels discussion](https://github.com/facebookresearch/pytorch3d/discussions/1752)
- **Mitsuba 3**: tested on Windows x86_64 (3.3.0 listing). GPU variants load CUDA libraries dynamically ("no need to manually install any specific version of CUDA"). The licence was not confirmed in this pass — [PyPI mitsuba 3.3.0](https://pypi.org/project/mitsuba/3.3.0), [Mitsuba compiling docs](https://mitsuba.readthedocs.io/en/latest/src/developer_guide/compiling.html)
- Blender issue: offscreen rendering with `bgl` depth test giving black images on Windows only (old bug) — [Blender issue #85709](https://projects.blender.org/blender/blender/issues/85709)

### Inferences
- **Recommended label-map renderer:**
  - Open3D `RaycastingScene` with one ray per pixel gives `primitive_ids`, so `label = face_label[prim_id]`.
  - This is exact, depth-tested and aliasing-free per pixel, with no OpenGL or driver issues on Windows. It is easily batched for 4 views (front / right / back / left, matching the "always four-side turnaround" rule) at e.g. 1024².
  - The same hit gives `t_hit` (depth) and `primitive_normals`, which can be used for flat shading and normal-map montages for VLM judges (§6).
- **GPU alternative:** a moderngl integer framebuffer (R32UI) with the fragment shader writing `gl_PrimitiveID + 1` **[GLSL feature, prior knowledge]**. This is millisecond-scale per view on an NVIDIA GPU and avoids nvdiffrast's licence.
- Keep Blender (bpy or the CLI) for client-facing hero and turnaround renders only, not for QA metrics.
- **Avoid for production:** nvdiffrast (licence), PyTorch3D (Windows build friction), pyrender (headless on Windows).

### Gaps
- No measured frame-time numbers on Windows were found for any renderer with 5M triangles.
- I did not verify whether the current Open3D Windows wheel supports `OffscreenRenderer` (Filament) headless.
- The Mitsuba 3 licence was not confirmed (believed BSD-3 **[unverified]**).

## 4. Image comparison against the approved art (perceptual metrics, dense registration, segmentation)

### Takeaway
Pixel-by-pixel label comparison fails under pose drift. Instead:
- **register first** with a dense matcher (RoMa, MIT code with an Apache DINOv2 backbone);
- compare **per semantic part** using SAM 2 (Apache-2.0) or SAM 3 (custom licence permitting commercial use) masks on both images;
- use a learned perceptual distance (DreamSim, LPIPS) only as a global or per-crop "likeness" score calibrated on past jobs.

### Cited Findings
- **DreamSim**:
  - Concatenates CLIP, OpenCLIP and DINO embeddings, fine-tuned on about 20k human-judged image triplets.
  - 96.16% agreement with human judgments on its NIGHTS test (96.2% on PyPI). Single-branch DINOv2 B/14 reaches 95.0%.
  - The paper is CC BY-NC-SA; the code licence was not confirmed.

  Sources: [GitHub dreamsim](https://github.com/ssnl/dreamsim), [PyPI dreamsim](https://pypi.org/project/dreamsim/), [arXiv 2306.09344](https://arxiv.org/html/2306.09344v3)
- **LPIPS**: `pip install lpips`, `lpips.LPIPS(net='alex')`. Last PyPI release 0.1.4 (2021-08-25), BSD licence (BSD-2-Clause per indexes) — [PyPI lpips](https://pypi.org/project/lpips/), [ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Frichzhang%2FPerceptualSimilarity)
- **RoMa**:
  - Dense matcher using frozen DINOv2 features plus ConvNet fine features.
  - "All our code except DINOv2 is MIT license. DINOv2 has an Apache 2 license" — [GitHub Parskatt/RoMa](https://github.com/Parskatt/roma), [arXiv 2305.15404](https://arxiv.org/abs/2305.15404v2)
  - **RoMa v2** (Nov 2025) uses DINOv3. Its licence was not found — [arXiv 2511.15706](https://arxiv.org/abs/2511.15706v2)
- **SAM 2 / SAM 3**:
  - SAM 2 is listed as Apache-2.0. One source claims the Hiera backbone weights are CC BY-NC 4.0; this conflict is unresolved — [Roboflow SAM 2 licence](https://roboflow.com/model-licenses/segment-anything-2), [Zenn note](https://zenn.dev/bilzard/scraps/06885684bba0ba)
  - SAM 3 uses Meta's custom "SAM License" (2025-11-19): royalty-free and allows commercial use, with conditions (no military use, no reverse engineering, licence terminates on IP suit against Meta). This is a secondary summary — [Roboflow SAM 3 licence](https://roboflow.com/model-licenses/segment-anything-3), [ScanCode licence DB](https://scancode-licensedb.aboutcode.org/sam-2025-11-19.html)
- SAM 3 "generalizes well to stylized and non-human faces" but gives coarser boundaries than landmark methods. The OmniFaceRig paper (2026) uses it as the fallback for stylised characters — [arXiv 2606.08043](https://arxiv.org/pdf/2606.08043)
- Eval3D (2025) uses consistency between foundation models as probes for pixel-wise, 3D-localised quality feedback. It reports about 16% better text–3D alignment with humans than GPT-4V and 36% better geometric-consistency alignment than baselines — [arXiv 2504.18509](https://arxiv.org/pdf/2504.18509)

### Inferences
Design for **"approval gate v2"**, which removes the manual anchors:
1. Render the flat-shaded label map plus a shaded image from the camera our existing silhouette solve gives. Coarse-to-fine: if the solve fails, fall back to a few fixed front views.
2. Run RoMa between the approved art and the shaded render, then fit a robust homography or thin-plate spline from confident matches (RANSAC). This absorbs pose drift (head tilt, arm angle) and replaces the manual anchors.
3. Warp the art into render space. Run SAM 2 or SAM 3 with the same box prompts on both (face, each eye, brows, lips, hair, each hand, garment border).
4. Compare per part:
   - IoU of part masks (shape and placement);
   - mean ΔE2000 between the part's art colour and the assigned filament colour. This is where "near-identical colours" belong: compare against the *palette* assignment, not raw pixels.
   - centroid offset in mm.
5. DreamSim or DINOv2 cosine on tight crops of the face (art vs render), as a likeness drift alarm with thresholds learned from approved vs rejected past jobs.
- DreamSim and LPIPS are trained on natural / diffusion images. Absolute values on flat-shaded filament renders vs painted art will be offset, so use **relative** thresholds (this job vs historical distribution), never fixed ones.

### Gaps
- No published evaluation of RoMa, LoFTR or RAFT matching between a 2D stylised illustration and a render of its 3D reconstruction was found.
- LoFTR and RAFT licences were not verified in this pass (believed Apache-2.0 and BSD-3 **[unverified]**). The DISTS licence was not checked.
- The DreamSim code licence was not confirmed.

## 5. Likeness and face checks; finger counting on stylised renders

### Takeaway
Human-trained face landmarkers (MediaPipe, dlib, InsightFace) are not validated on chibi / Pixar faces, and the literature says landmark methods "struggle" on stylised faces. InsightFace weights are also non-commercial. Hand detectors fail at the palm-detection stage on unusual hands, and VLMs systematically answer "five fingers" for six-fingered hands. So **finger count should be measured geometrically on the mesh**, and facial features should be checked with segmentation plus part-wise comparison rather than human landmark models.

### Cited Findings
- MediaPipe Face Landmarker estimates 478 3D landmarks, designed for human faces — [MediaPipe Face Landmarker guide](https://ai.google.dev/mediapipe/solutions/vision/face_landmarker)
- OmniFaceRig (2026): landmark-based methods work on human faces but struggle on stylised ones. MediaPipe is used only as a fallback, giving "high-precision eye, mouth, and face-boundary cues on human and near-human faces" — [arXiv 2606.08043](https://arxiv.org/pdf/2606.08043)
- Stylised-face landmark resources:
  - **OccFace** (2026): Genie-Face dataset of rendered human, cartoon and non-human faces, 100 points with per-point visibility — [arXiv 2602.10728](https://arxiv.org/pdf/2602.10728)
  - **MDFLD v2**: cartoon 68-point weights, research use only — [Hugging Face](https://huggingface.co/zenonlee/MDFLD)
  - **CaricatureFace**: 8K caricatures with 68 points and 3D shapes — [arXiv 2004.09190](https://arxiv.org/pdf/2004.09190)
  - **Manga landmarks** — [arXiv 1811.03214](https://arxiv.org/pdf/1811.03214)
  - **PriSM** (ECCV 2026): domain adaptation from real faces to cartoon, anime and caricature — [PDF](https://vllab.cs.nycu.edu.tw/images/paper/2026/eccv-yang26.pdf)
- InsightFace code is MIT, but "all models are available for non-commercial research purposes only". A 2025-11-24 README update directs buffalo_l licensing to a contact address — [model zoo README](https://github.com/deepinsight/insightface/blob/e68b8b076fb11e9f75c87244d234385f0f318181/model_zoo/README.md), [README](https://raw.githubusercontent.com/deepinsight/insightface/HEAD/README.md)
- MediaPipe Hand Landmarker is two-stage (palm detector, then 21 landmarks). It was trained on about 30K real images plus rendered synthetic hands — [Hand Landmarker guide](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker), [MediaPipe Hands paper](https://arxiv.org/pdf/2006.10214)
- A 2026 study found MediaPipe's detection rate was 0.414 on real images and 0.314 on generated hand images. It suggests generated hands may not be recognised "as palm-shaped" — [arXiv 2606.01896](https://arxiv.org/pdf/2606.01896)
- VLMs and fingers:
  - Mechanistic analysis of a VLM predicting "five" for a six-finger hand, driven by a "hand + five" visual feature — [arXiv 2602.20330](https://arxiv.org/pdf/2602.20330)
  - CDH-Bench uses "How many fingers does the hand have?" as a canonical commonsense-hallucination case — [arXiv 2603.27982](https://arxiv.org/html/2603.27982)
  - "VLMs are Biased" (ICLR 2026): 17.05% average counting accuracy on counterfactual images (e.g. a 4-stripe Adidas logo); removing backgrounds adds 21.09 points — [arXiv 2505.23941](https://arxiv.org/abs/2505.23941)

### Inferences
- **FING, geometric finger count (recommended).**
  - Isolate each hand region: SAM mask on a render, back-projected through `primitive_ids` to faces, or a semantic label.
  - Compute geodesic distance from the wrist ring or palm centroid with the heat method or Dijkstra.
  - Count local maxima (fingertips) whose geodesic prominence exceeds about 4 mm (illustrative for 120 mm chibi hands).
  - Cross-check with the count of "finger" branches from a mesh skeleton or Reeb graph.
  - Expected: 5 per visible hand, or fewer if the art shows a fist or a hidden thumb. Compare with an art-side count entered at approval time.
  - This sidesteps both palm-detector failures and VLM "five" priors.
- **FEAT (eyes, brows, lips).**
  - Get SAM 2/3 part masks on art and render (§4), plus label-composition statistics inside each mask, e.g. eye: % white socket, % iris colour, % black, matching the owner's eye-construction rule.
  - Check the left/right symmetry of brow length and angle and mouth width relative to face width.
  - Flag deviations beyond tolerances learned from approved jobs.
  - Optionally test OccFace or MDFLD-style cartoon landmarkers as an *advisory* signal. Licences must be checked before production use; MDFLD is research-only.
- **LIKE:** a face-crop DreamSim or DINOv2 distance between art and flat render, tracked per job against the history. Do not use ArcFace / InsightFace identity embeddings, because of the licence and because they are trained on photos.

### Gaps
- No published accuracy figures were found for MediaPipe Face or Hand on Pixar/chibi *3D renders* specifically. A local test set (past jobs) is needed.
- The OccFace / Genie-Face code and weights licence and availability were not checked.
- The "VLMs are Biased" abstract does not report a hand / finger subset number. Finger-specific accuracy figures were not found.

## 6. Vision-language models as QA judges for 3D renders

### Takeaway
VLM judges are now well studied for 3D generation (GPTEval3D CVPR'24, 3DGen-Bench, Eval3D, Gen3DEval CVPR'25, Hi3DEval NeurIPS'25, 3D-DefectBench Oct 2026). The consistent findings:
- the model matters most;
- six RGB views are a good default;
- position bias forces order-swapping;
- too many images per call degrade answers;
- judging without a reference rewards "clean but wrong" outputs;
- the best VLMs still trail trained human labellers on fine-grained defects.

Low-level counting and small-detail perception remain weak unless crops are enlarged and backgrounds removed. Use VLMs as a **triage layer** on targeted crops, not as the gate.

### Cited Findings
- **GPTEval3D** (CVPR 2024): GPT-4V compares two 3D assets on user-defined criteria, and the pairwise results feed Elo ratings. Reported strong alignment with human preference. Code at github.com/3DTopia/GPTEval3D — [CVPR paper](https://openaccess.thecvf.com/content/CVPR2024/html/Wu_GPT-4Vision_is_a_Human-Aligned_Evaluator_for_Text-to-3D_Generation_CVPR_2024_paper.html), [GitHub](https://github.com/3dtopia/gpteval3d)
- **3DGen-Bench** (Zhang et al., Mar 2025, v3 Jul 2025): text-to-3D and image-to-3D. Human preferences from the 3DGen-Arena battle platform (public plus experts). Two evaluators: **3DGen-Score** (CLIP-based) and **3DGen-Eval** (MLLM-based), claiming better rank correlation than existing metrics. Code at github.com/3DTopia/3DGen-Bench — [arXiv 2503.21745](https://arxiv.org/abs/2503.21745)
- **Gen3DEval** (CVPR 2025): judges multi-view RGB plus **normal maps** for artefacts (floaters, transparency errors). Reported significantly better human alignment than GPT-4o — [CVPR 2025 paper](https://openaccess.thecvf.com/content/CVPR2025/papers/Maiti_Gen3DEval_Using_vLLMs_for_Automatic_Evaluation_of_Generated_3D_Objects_CVPR_2025_paper.pdf), [arXiv 2504.08125](https://arxiv.org/html/2504.08125v1)
- **Hi3DEval** (NeurIPS 2025 D&B): object-level plus part-level evaluation. Part-level flaws are localised with 3D features, not a VLM. Annotations come from a multi-agent MLLM pipeline — [arXiv 2508.05609](https://arxiv.org/abs/2508.05609v1), [project](https://zyh482.github.io/Hi3DEval)
- **3D-DefectBench** (Roblox / UC Berkeley / Stanford, submitted 2026-10-06):
  - Factorial study of 84 pipeline designs varying VLM × camera protocol × visual input × prompt schema, over 9 binary defects (geometry, texture, prompt adherence).
  - **Model choice dominates.** Six-view RGB ≈ denser views or adding depth/normals.
  - The best of 12 VLMs still trails trained human labellers. Texture agreement drops on noisier labels. Binary judges recover most defects humans rate severe.
  - Recommendation: evaluate the judge as a whole pipeline, calibrated against several human reference regimes.

  Source: [alphaXiv 2607.10826](https://www.alphaxiv.org/abs/2607.10826)
- **Asaria et al., June 2026 (2606.18451)**: a 24-view headless render rig. Pairs are queried in **both orders** and only order-consistent verdicts are kept ("mandatory"). Inter-family judge agreement κ = 0.66. Geometry-validity proxies track the judge only when the defect is visually salient. **Render-CLIP is at chance** — [arXiv 2606.18451](https://arxiv.org/abs/2606.18451)
- **Companion paper (2606.20364)**, failure modes:
  - **image overload**: with a reference plus a 7-image panel, Qwen2.5-VL answered by position;
  - splat renders hide geometry defects, fixed with a 4-view **normal-map montage**;
  - **reference-free judging rewards clean-but-wrong outputs**.

  Judges were Qwen2.5-VL-7B and InternVL3-8B. Results are directional (8 objects) — [arXiv 2606.20364](https://arxiv.org/abs/2606.20364), [search snippet with failure-mode detail](https://arxiv.org/pdf/2606.20364)
- **Low-level perception limits**: "VLMs are blind" — BlindTest's 7 simple tasks average 58.57%, best 74.01% (Sonnet-3.5) in v4. Accuracy is near 100% when shapes are spaced further apart. v6 shows the vision encoders contain the information but the language models fail to decode it — [arXiv 2407.06581](https://arxiv.org/abs/2407.06581)
- Bias on counterfactual counting: 17.05% average. Background removal adds 21.09 points — [arXiv 2505.23941](https://arxiv.org/abs/2505.23941)
- A 2025 paper notes the closed, black-box nature of GPT-4V raises bias concerns, which motivates open trained scorers — [arXiv 2503.21745 context via search](https://arxiv.org/pdf/2503.21745v2)

### Inferences
Prompt and crop design for our VLM triage (any of Claude / GPT / Gemini / Qwen-VL):
- **One question per call, binary, with a reference.** Example: "Image A is the approved art crop of the LEFT EYE; image B is the 3D print-colour render crop of the same eye. Does B have [white socket / iris / pupil dot / lash line] in the same arrangement as A? Answer YES/NO, then list differences." Use at most 2–4 images per call, given the overload finding.
- **Crops, not full figures:** face, each eye, mouth, each hand, feet / sole, hair line, garland. Upscale crops so features fill the frame and remove backgrounds (blindness and bias findings).
- **Two render types per crop:** the filament-colour flat render (colour leaks, specks, wrong colours) and a normal-map / flat-grey render (geometry: crumpled cheeks, missing fingers, curved soles). This follows Gen3DEval and the normal-montage fix.
- **Swap order and require consistency;** run two model families and keep only agreeing flags (κ ≈ 0.66 between families).
- **Never ask a VLM to count fingers as the gate.** Use the geometric count from §5. The VLM may only be asked "does this hand match the reference hand?", with both visible.
- **Calibrate on a defect fixture set** (§8) before trusting it. Track precision and recall per defect class, per 3D-DefectBench's "pipeline not model" advice.

### Gaps
- No paper found that tests VLM judges on *stylised figurine / chibi* models or on *print-colour quantised* renders specifically.
- The specific model list and per-model numbers in 3D-DefectBench were not retrieved (the page does not list them). The full PDF is needed.
- The exact position-bias flip rate (a search snippet said about 26%) could not be confirmed from the abstract page of 2606.18451.

## 7. G-code-level verification (map per-tool extrusion back to geometry and colour)

### Takeaway
No existing tool maps multi-tool FDM extrusion back to painted mesh regions. Build it: slice headlessly with the Orca CLI, parse the G-code into per-tool extrusion segments (pyrobopath-style T-command grouping, or our own parser), and look up each segment's nearest painted triangle with Open3D. This yields "tool vs paint" mismatch maps, pause-height checks and tilt / scale detection automatically.

### Cited Findings
- **OrcaSlicer CLI**: `orca-slicer model.3mf --load-settings "process.json;printer.json" --load-filaments filament.json --arrange 1 --slice 0 --export-3mf output.3mf`. Settings flags use the hyphenated form (`--layer-height`) — [Orca wiki CLI mode](https://www.orcaslicer.com/wiki/cli/cli_mode), [CLI actions](https://www.orcaslicer.com/wiki/cli/cli_actions)
- `--slice 0` slices all plates. The G-code lives in the exported 3MF at `Metadata/plate_1.gcode`. CLI flags override `--load-settings`, which override settings embedded in the 3MF. This is third-party documentation — [Printago Orca CLI reference](https://printago.io/blog/orca-slicer-cli-reference)
- `--export-gcode` and `--info` are listed by DeepWiki but unverified against the official wiki — [DeepWiki](https://deepwiki.com/SoftFever/OrcaSlicer/10.2-cli-mode-and-headless-operation)
- Bambu Studio has a similar documented CLI — [BambuStudio wiki](https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage)
- **pyrobopath** parses `G1` and `T` tool changes into contours tagged with the tool. Only positive-extrusion moves count — [pyrobopath source](https://pyrobopath.readthedocs.io/en/latest/_modules/pyrobopath/toolpath/toolpath_core.html)
- **gcode-viewer** (PyPI) parses G-code into per-layer segments rendered as PyVista actors with PNG export. Tool handling is unclear — [PyPI gcode-viewer](https://pypi.org/project/gcode-viewer/)
- **pyGCodeDecode** (JOSS) does time-accurate extrusion simulation — [KIT publication](https://publikationen.bibliothek.kit.edu/1000175806/155349798)
- **gcodeparser** is a generic Python G-code parser — [PyPI gcodeparser](https://pypi.org/project/gcodeparser/0.1.1/)

### Inferences
Design for **`verify_gcode.py`**:
1. Slice the delivered 3MF with Orca CLI (Snapmaker profile, owner's tilt) or take the owner's G-code. Unzip `Metadata/plate_N.gcode`.
2. Parse moves. Track the active tool (`T0..T3`) and pauses (`M600` / `machine_pause_gcode` on U1, per CLAUDE.md). Keep only segments with positive E. Optionally keep only outer-wall features if Orca's `;TYPE:` / `;FEATURE:` comments are present **[comment format unverified]**.
3. Sample points along the segments. Apply the inverse of slicer placement (bed offset, the tilt rotation and scale detected by matching per-tool Z ranges to the 3MF, as CLAUDE.md already describes) to get back to model space.
4. Look up each point with `RaycastingScene.compute_closest_points` against the painted mesh, which gives triangle → expected label → expected tool via the head plan. Report:
   - % of outer-wall extrusion per tool that lands on the wrong label, as a 3D heat map rendered with the label renderer;
   - colours that never appear in the G-code (dropped features below line width);
   - Z of every tool change and pause versus the planned pause heights.
5. This also catches slicer-side losses that mesh checks cannot see, such as thin colour features the slicer merged away or wrong paint codes in the 3MF.

### Gaps
- No existing open-source tool found that does mesh-label ↔ G-code tool reconciliation.
- Snapmaker Orca fork CLI compatibility and the U1 pause / M600 comment conventions were not verified in this pass.
- Whether Orca's CLI emits mesh-error statistics (non-manifold counts) in machine-readable form was not confirmed.

## 8. Regression testing practice (golden files, defect fixtures)

### Takeaway
Use `pytest-regressions` (`ndarrays_regression` with tolerances, `image_regression` with a `diff_threshold`) or `syrupy` snapshots. Pin NumPy, because snapshot files can break across NumPy major versions. Pair them with a **library of small synthetic defect fixtures**, one per defect class, that each check must catch. Our existing selftest (25/25, which includes an AO-defect fixture) is already this pattern.

### Cited Findings
- `pytest-regressions`: `ndarrays_regression` compares dicts of NumPy arrays to a stored NPZ with `default_tolerance`. `image_regression` compares image bytes with `diff_threshold`. Install with `pip install pytest-regressions[dataframe,num,image]` — [PyPI pytest-regressions](https://pypi.org/project/pytest-regressions), [API docs](https://pytest-regressions.readthedocs.io/en/stable/api.html), [test source](https://sources.debian.org/src/pytest-regressions/2.5.0%2Bds-3/tests/test_ndarrays_regression.py)
- `syrupy` provides a `snapshot` fixture (`assert snapshot == result`). NumPy snapshot files are tied to the NumPy major version: pin NumPy and regenerate with `pytest --snapshot-update` after upgrades — [modflow-devtools snapshot docs](https://modflow-devtools.readthedocs.io/en/latest/md/snapshots.html)
- 3D-DefectBench's recommendation to calibrate judges against multiple human reference regimes applies equally to fixture-based calibration of automated checks — [alphaXiv 2607.10826](https://www.alphaxiv.org/abs/2607.10826)

### Inferences
Fixture set to add to `scripts/selftest.py`. Each fixture is small (≤50k triangles) and generated procedurally so it lives in git. Each asserts that the specific check fires, plus a clean control that must pass:
- **SPECK**: sphere with 30 random single-triangle label flips → speck detector count ≥ 30.
- **LEAK**: skin region with a black strip bridging the eye to the hairline → leak detector fires.
- **JAG**: two labels split along a staircase of triangle edges vs a contour-split straight cut → tortuosity flags only the staircase.
- **NM**: duplicate near-coincident vertices (1e-6 mm apart), a zero-area sliver and a T-junction → the slicer-mirror check counts each.
- **THIN**: cylinder "finger" of 0.3 mm diameter on a body, plus 0.25 mm-wide brow stripe labels → thickness and feature-width checks fire.
- **SOLE**: a domed foot bottom vs a plane-cut foot → flat-base check fails and passes respectively.
- **FING**: procedural hand with 6 capsules → geometric finger count = 6.
- **G-code**: a tiny two-colour cube sliced once (store the G-code as a golden file) with a deliberately wrong tool on one face → `verify_gcode.py` reports a mismatch.
- **Golden real jobs**: keep 3–5 approved past jobs (art, final 3MF, renders) as end-to-end goldens, comparing metrics (not pixels) with tolerances. Keep known-rejected versions too, so likeness and VLM thresholds can be set between "approved" and "rejected" distributions.
- Store golden render metrics (per-part IoU, ΔE, DreamSim distance, label histograms) with `ndarrays_regression`, not raw PNGs. Renderer or driver changes then do not break tests on anti-aliasing noise. This is why Open3D ray-cast label maps (deterministic, no rasteriser AA) suit goldens.

### Gaps
- No published case study found of golden-file testing specifically for 3D-print colouring pipelines. The practice above is adapted from general snapshot testing.
- No community sources (Reddit r/3Dprinting, r/computervision) were consulted in this pass, because the tool budget was used on primary sources.
