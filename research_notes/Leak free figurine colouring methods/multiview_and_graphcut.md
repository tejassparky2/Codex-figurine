# Multi-view 2D segmentation lifted to 3D meshes, and crease-aware graph-cut labelling, for leak-free figurine colouring

Scope: turning a textured AI-generated figurine mesh (Tripo GLB, 2.6 M base faces refined to ~6 M) into clean single-colour print regions whose boundaries follow the sculpt, on Windows 11 / RTX 3050 Laptop 4 GB / 16 GB RAM, in a numpy/scipy/embree/moderngl pipeline.

Research date: 2026-12-01. About 20 tool calls. Several primary pages could not be read (Blender manual returned 403; Katz & Tal PDF was binary-only). Those items are listed under Gaps, not presented as facts.

## 1. Which 2D segmenters work on stylised/cartoon 3D renders (2025-2026), and what do they need in VRAM and on Windows?

### Takeaway
SAM 2.1 (tiny/small, image mode) is the realistic class-agnostic workhorse on a 4 GB card. One third-party benchmark puts its footprint well under 1 GB in fp16, but the official repo recommends WSL rather than native Windows. Text-prompted options exist: SAM 3 takes noun phrases natively (848 M params, gated weights, CUDA 12.6+, no published VRAM figure), and Grounded-SAM-2 pairs Grounding DINO or Florence-2 with SAM 2 (VRAM claims conflict, 3-8 GB). For faces specifically, the anime-seg family has fixed classes for eyes, eyebrows, mouth, nose and hair. I found no source showing any of these on 3D figurine renders, so they must be tested on our own renders.

### Cited Findings
- **SAM 2.1 memory (third-party port).** The fastforks HF port reports, at 1080x1920 fp16 on an RTX 5060 Ti 16 GB: hiera-tiny 0.3 GiB peak allocated / 0.4 GiB reserved, hiera-small 0.3/0.4, base-plus 0.4/0.6, large 0.7/0.9 GiB. — [fastforks/sam2 (HF)](https://huggingface.co/fastforks/sam2)
  - A community install guide instead gives "GPU VRAM ~6 GB (tiny model, approximate)". These figures conflict; the benchmark is measured, the guide is not. — [qwe.edu.pl install guide](https://www.qwe.edu.pl/ai-tools/install-meta-sam-2-segment-anything-deployment/)
- **SAM 2 on Windows.** The official SAM 2 repo strongly recommends WSL with Ubuntu on Windows. Install is clone + `pip install -e .`. Native Windows installs tend to hit CUDA-extension build problems. — [facebookresearch/sam2](https://github.com/facebookresearch/sam2); [qwe.edu.pl guide](https://www.qwe.edu.pl/ai-tools/install-meta-sam-2-segment-anything-deployment/)
- **SAM 2.1 tiny exports.** ONNX, LiteRT and MLX exports exist (e.g. `ipsilondev/sam2.1-hiera-tiny-ONNX`). ONNX Runtime is a possible way to avoid the CUDA-extension build on native Windows. Their memory use and Windows support are unverified. — [HF ONNX export](https://huggingface.co/ipsilondev/sam2.1-hiera-tiny-ONNX)
- **SAM 3 capabilities.** SAM 3 ("Segment Anything with Concepts") has 848 M parameters: a detector and a tracker sharing one vision encoder. It segments all instances of a concept given as a short noun phrase (e.g. "red apple") or by exemplars. The image API is `processor.set_text_prompt(state=..., prompt="...")`. — [facebookresearch/sam3](https://github.com/facebookresearch/sam3); [SAM 3 paper, arXiv 2511.16719](https://arxiv.org/html/2511.16719v1)
- **SAM 3 requirements.** Python ≥ 3.12, PyTorch ≥ 2.7, CUDA ≥ 12.6. Checkpoints are gated behind an access request on Hugging Face. SAM 3.1 "Object Multiplex" was released 2026-03-27 for faster multi-object tracking. No VRAM figure was found. — [facebookresearch/sam3 README mirror](https://github.com/Wiktor-99/sam3)
- **Grounded-SAM-2.** Grounding DINO and Florence-2 are its grounding front-ends, feeding SAM 2. Florence-2 can be used alongside Grounding DINO or instead of it. — [IDEA-Research/Grounded-SAM-2](https://github.com/IDEA-Research/Grounded-SAM-2); [DeepWiki: Florence-2 integration](https://deepwiki.com/IDEA-Research/Grounded-SAM-2/2.3-florence-2-integration)
- **Grounded-SAM-2 / Florence-2 VRAM claims conflict.** A GPU-rental guide lists Florence-2 at 8 GB and SAM 2 at 8 GB minimum. Another third-party page says 3 GB. NVIDIA's NIM page lists Linux and Windows as supported for Florence-2. — [clore.ai guide](https://docs.clore.ai/guides/vision-models/vision-models); [ai-build Florence-2 page](https://ai-build.pages.dev/models/florence-2/); [NVIDIA NIM Florence-2](https://docs.api.nvidia.com/nim/reference/microsoft-florence-2)
- **anime-seg (PyPI).** Classes: face, main hair, thin hair, left/right eye, left/right eyebrow, nose, mouth, skin, clothes, background. It loads a DINOv2-based model from Hugging Face. — [anime-seg 0.1.3 on PyPI](https://pypi.org/project/anime-seg/0.1.3/); [0.1.4](https://pypi.org/project/anime-seg/0.1.4/)
- **Other cartoon/anime face segmenters.**
  - `byung-hyun/eye_segmentation_model` is an eye+eyebrow fine-tune of skytnt/anime-seg. — [HF](https://huggingface.co/byung-hyun/eye_segmentation_model)
  - Anzhc's YOLO segmentation models include an anime face model; newer versions include eyebrows and eyelashes. There is also a sclera/eye model and a head+hair model. — [Anzhc/Anzhcs_YOLOs](https://huggingface.co/Anzhc/Anzhcs_YOLOs)
- **HQ-SAM for thin structures.** HQ-SAM (NeurIPS 2023) targets SAM's coarse boundaries and its tendency to miss thin structures (kite-line example). It adds one learnable output token fusing early and late ViT features (<0.5% extra parameters), trained on HQSeg-44K. ViT-B, ViT-L and ViT-Tiny checkpoints are available. — [arXiv 2306.01567](https://arxiv.org/pdf/2306.01567); [SysCV/sam-hq](https://github.com/syscv/sam-hq)
- **Which renders to feed SAM.** In SAMesh, untextured, surface-normal and ShapeDiam-scalar renders were tested as SAM inputs; normals + ShapeDiam worked best for geometric parts. — [SAMesh arXiv 2408.13679v2](https://arxiv.org/html/2408.13679v2)

### Inferences
- **Segmenter roles (suggestion).**
  - SAM 2.1-small in automatic-mask mode is the primary over-segmenter. Its masks are used as region regularisers, not as labels: within each mask, take the majority palette label from texture-sampled colours. This makes class-agnostic masks consistent across views without SAMesh's match graph, because the palette is the shared label space.
  - Text-prompted SAM 3 or Grounded-SAM-2 becomes an optional second pass for named small features ("eyebrow", "glasses", "teeth", "moustache").
  - anime-seg runs on head close-ups for eyes, brows, mouth and hair.
- **Run SAM on two render styles (suggestion).** Run it on (a) the textured, flat-lit render, which gives colour boundaries, and (b) a normal-map or curvature render, which gives sculpt boundaries, as SAMesh found geometry renders segment parts better. A colour boundary that coincides with a geometry-mask boundary is high-confidence.
- **4 GB VRAM plan (inference).**
  - SAM 2.1 tiny/small in fp16 image mode should fit easily, if the 0.3-0.4 GiB benchmark holds.
  - SAM 3 at 848 M params needs roughly 1.7 GB for bf16 weights alone, so it may fit for single images but is untested.
  - Loading Florence-2/Grounding DINO and SAM 2 together is the riskiest combination. Run the models sequentially and free memory between them.
- **Domain gap (inference).** All of these models were trained on photos or 2D anime art, not on flat-lit 3D figurine renders. SAMesh's success on untextured and normal renders suggests SAM transfers to CG renders, but face-part models (anime-seg, BiSeNet face parsing) need a quick validation on 10-20 of our own head renders before trusting them.

### Gaps
- No measured VRAM figure for SAM 3, or for Grounded-SAM-2 with Florence-2, on a 4 GB card. Must be measured locally.
- OneFormer, SEEM and BiSeNet face parsing (CelebAMask-HQ classes) were not researched within the call budget. I found no evidence either way on how they perform on stylised 3D renders.
- No source tests any of these segmenters on rendered 3D-printed-figurine or Pixar-style CG heads; all domain-transfer statements are inference.
- Text prompting for fine parts ("eyebrow", "teeth", "glasses frame") is supported by SAM 3's noun-phrase interface in principle. I found no benchmark of SAM 3 accuracy on such small facial parts.

## 2. Published methods that lift 2D masks onto mesh faces: how do they handle multi-view inconsistency, occlusion and boundary noise?

### Takeaway
The proven recipe has three steps:
- Render face IDs, so visibility is exact z-buffer visibility.
- Run per-view 2D segmentation and vote per face.
- Regularise with mesh connectivity: graph cut, k-NN or frontier smoothing.

SAMesh and GeoSAM2 both do this. SAMesh resolves cross-view label identity with a match graph plus Leiden communities and finishes with an alpha-expansion graph cut. GeoSAM2 uses depth-test visibility and k-NN fill. Both remove small components (1-2.5% of faces), which would delete eyes, brows and lashes on a figurine, so that step must be changed. Occluded regions are an acknowledged weakness of every projection method.

### Cited Findings
- **SAMesh (Segment Any Mesh, arXiv 2408.13679, v2 March 2025).** Zero-shot, two phases: multimodal rendering, then 2D-to-3D lifting. — [arXiv 2408.13679v2](https://arxiv.org/html/2408.13679v2); [abstract](https://arxiv.org/abs/2408.13679)
  - Views: a regular icosahedral layout around the mesh.
  - Rendering: face IDs are rendered per view and used for matching and for removing background masks.
  - 2D masks: SAM 2 in image mode, not video mode, "since the pose changes between views are larger than what SAM2 expects". Prediction-IoU threshold lowered to 0.5 (default 0.8). 2D islands and holes under 1024 px removed.
  - Per-view fusion: binary masks sorted by area, largest at the bottom. Each face takes its most-referred label; ties are broken arbitrarily.
  - Cross-view identity: a match graph whose nodes are 2D region labels. An edge is added when min(overlap/F(r1), overlap/F(r2)) > τ_R and overlap > τ_C = 32. τ_R is set adaptively from a 100-bin histogram. Leiden community detection (igraph) groups the labels.
  - Mesh post-processing: holes below 0.025·N_faces removed; 64 iterations of face-frontier expansion; disconnected regions split; then an alpha-expansion graph cut with cost weight λ = 6 (human study) or 15 (ShapeDiam), searched in [1, 15] on the Princeton benchmark. Run on a single NVIDIA A10; no runtime reported.
  - Noisy masks from the lowered IoU threshold are said to be "filtered out by the 2D to 3D lifting phase". No explicit occlusion handling beyond face-ID visibility is described.
- **GeoSAM2 (arXiv 2508.14036).** — [GeoSAM2 v2](https://arxiv.org/html/2508.14036v2)
  - Views: 12, evenly spaced in azimuth across elevations 25°, 0° and −25°. Each view has a normal map and a point map.
  - Back-projection: mesh normalised to [−0.5, 0.5]³, 5 points sampled per face. A point is visible in a view if its depth error against the rendered depth is < 0.001. The point label is the maximum over visible per-view labels.
  - Cross-view consistency: all 12 views are kept in SAM 2 memory instead of the FIFO window.
  - Post-processing: components under 1% of faces removed; optional connectivity smoothing ("slow"); k-NN voting fills unlabelled faces.
  - About 30 s per object on PartNetE. The authors state it "still struggles with heavily occluded objects due to its inherently multi-view nature".
- **PartSLIP family (point-cloud superpoint voting).**
  - PartSLIP over-segments the point cloud into superpoints and labels each superpoint by votes from 2D detections across views, counting only points visible in each view. — [PartSLIP arXiv 2212.01558](https://arxiv.org/pdf/2212.01558)
  - PartSLIP++ replaces the heuristic lifting with a maximum-likelihood (latent-variable) formulation. — [PartSLIP++ arXiv 2312.03015](https://arxiv.org/pdf/2312.03015)
  - A 2025 follow-up uses view-weighted voting with a 0.5 score threshold. — [arXiv 2506.19331](https://arxiv.org/pdf/2506.19331)
- **Occlusion gap.** Projection-based pipelines leave 3D regions with no 2D prediction; a 2023 distillation paper states this as a known limitation. — [arXiv 2312.04016](https://arxiv.org/pdf/2312.04016)
- **Native-3D alternatives (geometric parts, not colour regions).**
  - PartField (NVIDIA, 2025): a feed-forward 3D feature field, "up to 20% more accurate and often orders of magnitude faster" than recent class-agnostic part segmenters. — [PartField arXiv 2504.11451](https://arxiv.org/html/2504.11451v1)
  - SAMPart3D: needs time-consuming per-shape optimisation. — [SAMPart3D arXiv 2411.07184](https://arxiv.org/html/2411.07184v1)
  - PartSAM and P3-SAM: promptable part segmenters trained natively on 3D data. — [PartSAM arXiv 2509.21965](https://arxiv.org/html/2509.21965v3); [P3-SAM arXiv 2509.06784](https://arxiv.org/pdf/2509.06784v2)

### Inferences
- **Concrete lifting recipe for our pipeline (suggestion, built from the cited methods).**
  1. **Views.**
     - Start from 42 directions: the vertices of a once-subdivided icosphere, which extends SAMesh's icosahedral layout.
     - Add 6-8 low views at −50° to −70° elevation for undersides: chin, under-arms, skirt hems, soles.
     - Add 8-12 head-only close-ups for facial features.
     - GeoSAM2's ±25° elevations alone will miss undersides and overhangs.
  2. **Per view, render with moderngl, or embree rays:**
     - a uint32 face-ID buffer, so occlusion is exact and needs no depth threshold;
     - a flat-lit texture render (the input SAM sees);
     - a normal or curvature render;
     - a depth buffer, used to flag silhouette and depth-discontinuity pixels.
  3. **2D segmentation.** Run SAM 2.1-small automatic masks, plus optional text-prompted masks, at 1024 px.
  4. **Vote.**
     - For every pixel with a valid face ID, add a vote to (face, label) with weight w = max(0, n·v)^p (p ≈ 1-2).
     - Multiply by 0 if the pixel is within 2 px of a mask edge or a depth discontinuity.
     - Multiply by mask confidence (SAM predicted IoU).
     - Accumulate with `np.add.at` or `np.bincount` on (face_id·K + label).
  5. **Unary for the graph cut.** U(f, l) = −log((v_fl + α)/(Σ_l v_fl + Kα)), α ≈ 0.5-1 vote. Faces never seen get a near-uniform unary, so the pairwise term decides them; see §3.
- **Label space (suggestion).** Use palette colours (the filament list), not SAM instance IDs. Each SAM mask is assigned the palette label that wins inside it. This sidesteps SAMesh's Leiden match graph, which exists only because SAM masks have no shared IDs across views.
- **Resolution (inference).**
  - A 120 mm figure in a 1024 px view is about 0.13 mm/px. With ~6 M faces, several faces fall in each pixel, so many faces get no direct hit.
  - Vote on the 2.6 M base mesh, then carry labels to refined children by parent index. Alternatively, rely on the graph cut to fill unhit faces.
  - Head close-ups at about 40 mm per 1024 px (~0.04 mm/px) give a 1 mm eyeglass rim about 25 px of width, which SAM can segment. At full-body scale it is about 8 px, which is marginal.
- **Do not copy the small-component removal (inference).** SAMesh drops holes under 2.5% of faces; GeoSAM2 drops components under 1%. That would delete irises, brows and lashes, which are well under 0.1% of a figurine's faces. Replace it with an area threshold in mm² (e.g. < 0.5 mm², below what one nozzle can print) and protect the thin-feature labels; see §5.

### Gaps
- SAMesh's render resolution and SAM points-per-side are not stated in the paper. I did not fetch the code repository, so its defaults and license are unverified.
- Neither SAMesh nor GeoSAM2 reports results on meshes of 1-6 M faces or on textured characters; their benchmarks are part segmentation of untextured shapes.
- I found no published method that lifts colour-region (texture) segmentation, as opposed to geometric-part segmentation, to mesh faces with crease snapping. The combination proposed here is a synthesis.
- Texture-space SAM on UV atlases: no source found within budget. Inference: Tripo atlases are fragmented into many small islands, so atlas-space segmentation would break regions at seams; view-space is preferable.

## 3. Mesh MRF / graph-cut labelling: Python libraries on Windows, crease-aware pairwise weights, boundary smoothing after the cut, and cost on 1-6 M faces

### Takeaway
Use a Potts MRF on the face-adjacency (dual) graph:
- unary = −log of the multi-view votes;
- pairwise = edge length × a crease weight that is low on concave creases and high on flat surface. CGAL's published form is a good template: concave weight 1, convex 0.08, inside −log(1 − |θ|/π).

Solve with alpha-expansion. Library options:
- gco-wrapper (pyGCO) has a general-graph API, but GCO v3.0 is licensed for research only, and the algorithm is patented in the US.
- PyMaxflow (Boykov-Kolmogorov) is unencumbered by that research clause. Its built-in alpha-expansion is grid-only, so expansion moves on a mesh must be written by hand over its binary `Graph`.

Keep the problem small: label the 2.6 M base mesh, or only a narrow band around uncertain boundaries. Then smooth or straighten the contour and cut triangles along it; the existing contour-split code already does the cutting.

### Cited Findings
- **CGAL Surface_mesh_segmentation energy (the clearest published crease-aware Potts recipe).** — [CGAL Surface Mesh Segmentation manual](https://doc.cgal.org/latest/Surface_mesh_segmentation/index.html)
  - E(x) = Σ_f e₁(f, x_f) + λ Σ_{f,g adjacent} e₂(x_f, x_g).
  - e₁ = −log(max(P(f|x_f), ε₁)).
  - e₂ = −log(w · max(1 − |θ(f,g)|/π, ε₂)) when the labels differ, else 0.
  - θ is the dihedral angle. Concave edges get w = 1, convex edges w = 0.08, so cutting along a convex edge costs log(1/0.08) ≈ 2.5 more than along an equally sharp concave edge.
  - λ ∈ [0, 1], default 0.26 (examples use 0.3); higher λ gives fewer segments.
  - Default 5 clusters. Solved with alpha-expansion (Boykov et al. 2001), using MaxFlow v2.21.
- **Perceptual basis for concave-crease boundaries.** The "minima rule" (Hoffman & Richards; Hoffman & Singh) puts part boundaries along negative minima of principal curvature, i.e. concave creases; deeper concavities give more salient boundaries. Lai et al.'s feature-sensitive mesh segmentation builds on it. — [Lai et al., Feature-sensitive mesh segmentation (PDF)](https://mysite.cs.cf.ac.uk/Yukun.Lai/papers/fsseg.pdf)
- **Katz & Tal 2003 fuzzy cut.** Faces get pairwise distances mixing geodesic and angular distance (a function of the dihedral angle). Fuzzy membership probabilities follow, then the exact boundary inside the fuzzy region is found by a minimum cut. The method targets deep concavities and avoids jaggy boundaries. — [Katz & Tal, PIXL page](https://pixl.cs.princeton.edu/pubs/Katz_2003_HMD/index.php); [Attene et al. comparative study](https://typeset.io/pdf/mesh-segmentation-a-comparative-study-3r2d49jq9d.pdf)
- **gco-wrapper (pyGCO).**
  - Exposes `cut_general_graph`, `cut_grid_graph` and `cut_grid_graph_simple`. Uses ctypes and a C wrapper rather than Cython, supports differently weighted edges, installs with `pip install gco-wrapper`, and bundles gco-v3.0. — [Borda/pyGCO](https://github.com/Borda/pyGCO); [gco-wrapper on PyPI](https://pypi.org/project/gco-wrapper/3.0.8)
  - Older wrappers expose `algorithm='expansion'|'swap'`, label cost and iteration count. — [amueller/gco_python](https://github.com/amueller/gco_python/blob/master/gco_python.pyx)
- **GCO v3.0 license.** "can be used and distributed for research purposes only". Veksler's page warns of a US patent on the main algorithm for commercial use (inventors Zabih, Boykov, Veksler). — [vrichter/gco-v3.0 mirror](https://github.com/vrichter/gco-v3.0); [Veksler code page](https://cs.uwaterloo.ca/~oveksler/OldCode.html)
- **PyMaxflow.**
  - `maxflow.fastmin.aexpansion_grid(D, V, max_cycles, labels)` and `abswap_grid` are "restricted to grids with von Neumann neighborhood". V must be a metric for expansion.
  - The `Graph` class (GraphInt / GraphFloat) has `add_edge`, `add_grid_edges`, `add_grid_tedges` and `get_grid_segments`.
  - It wraps Kolmogorov's implementation of the Boykov-Kolmogorov max-flow algorithm.
  - [PyMaxflow docs](https://pmneila.github.io/PyMaxflow/maxflow.html)
- **Boundary refinement after labelling.**
  - Kaplansky & Tal, "Mesh Segmentation Refinement" (CGF 2009): an active-contour method that lets boundaries pass through faces, giving smoother curves, especially on coarse meshes. — [Eurographics DL](https://diglib.eg.org:443/xmlui/handle/10.2312/CGF.v28i7pp1995-2003)
  - A 2017 STAG paper treats jagged segment boundaries with heat diffusion; the smooth contour is a level set of the diffused function. — [STAG 2017 PDF](https://diglib.eg.org:443/bitstream/handle/10.2312/stag20171222/017-022.pdf)
  - Lavoué & Dupont: separate boundary rectification. Score each boundary edge (using principal curvature directions), then use contour tracking to complete the boundaries. — [Lavoué/Dupont 2005 CAD](https://perso.liris.cnrs.fr/fdupont/publications/2005-CAD.pdf); [2004 CGI](https://perso.liris.cnrs.fr/fdupont/publications/2004-CGI.pdf)

### Inferences
- **Pairwise weight recipe for figurines (suggestion).** For dual-graph edge e between faces f and g:
  - Length term: L_e = shared edge length in mm. Using it makes the cut cost proportional to boundary length in mm, independent of tessellation density. This matters because Tripo triangle sizes vary a lot.
  - Concavity term: c_e = concavity measured at a scale, not the raw per-edge dihedral angle. Raw dihedral angles on a 6 M-face AI mesh are dominated by facet noise. Options:
    - the minimum principal curvature κ_min averaged over a 0.3-0.5 mm geodesic disc (libigl `principal_curvature` with a radius, or a cotan-Laplacian mean curvature smoothed by 2-3 Laplacian steps);
    - the dihedral angle computed on a copy of the mesh smoothed with a few Taubin iterations.
  - Pairwise: w_e = λ · L_e · [ε + (1 − ε) · exp(−max(0, c_e)/σ_cc)] for concave edges. Convex edges get the same form with σ_cv = 3-5 × σ_cc, mirroring CGAL's 1 vs 0.08 asymmetry. ε ≈ 0.02-0.05 sets the cost floor on deep creases.
  - Calibrate σ_cc so a typical sculpted collar or eyelid groove gives exp(...) ≈ 0.05-0.1. Start λ so a 1 mm boundary on flat skin costs as much as about 5-20 faces of strong unary disagreement, then tune by eye on renders.
  - Optionally multiply by a contrast term exp(−β‖c_f − c_g‖²) on texture colour, the GrabCut-style term, so boundaries also prefer real colour edges. This was not sourced in this research.
- **Why this snaps boundaries on hidden surfaces (inference).** Unseen faces under arms and skirts, or inside hems, have near-uniform unaries. The minimum-energy labelling therefore extends the visible label until it reaches a cheap boundary, which is a concave crease. This gives the desired "colour stops at the sculpted edge" behaviour on walls, undersides and overhangs, as long as the crease exists in the sculpt. Where it does not (smooth transitions), the boundary falls wherever its total length is shortest, which is acceptable but not guaranteed to match the art.
- **Scale strategy for 1-6 M faces (inference; no published timings found).**
  1. **Run the MRF on the 2.6 M base mesh, not the 6 M refined mesh.** Refined faces inherit labels by parent index; the conforming boundary split on the refined mesh then gives the sub-face precision.
  2. **Band-limited optimisation.**
     - Fix every face whose vote is confident (e.g. winning share > 0.9 and ≥ N votes) and more than about 1.5 mm from any label change.
     - Only the band faces become free nodes. Typically this is a small fraction of the mesh, so roughly 0.1-0.5 M nodes.
     - Fixed neighbours enter as unary terms on the band nodes.
  3. **Alpha-expansion with PyMaxflow over general graphs.**
     - For each label α, build the standard expansion-move binary graph. For a Potts pair with current labels (a, b) and weight w, the Kolmogorov-Zabih construction applies because Potts is a metric.
     - Add nodes with `add_nodes`, terminal edges with vectorised `add_grid_tedges` on a 1-D node-id array, and pairwise edges with `add_edge` or a vectorised `add_edges` if the installed version has it (unverified).
     - Use 2-3 cycles over K ≈ 5-8 labels, i.e. about 10-25 max-flows.
     - Alternatively use gco-wrapper `cut_general_graph` for prototyping only, given its research-only license; this is a commercial print business.
  4. **Exact binary alternative.** Most boundaries are between exactly two colours. Solve each two-colour band as a single binary min-cut with PyMaxflow, which is exact. Handle the rare three-colour junctions with expansion.
  5. **Memory, rough estimate.** BK max-flow uses on the order of tens of bytes per node and per arc. 6 M nodes with ~9 M dual edges (18 M arcs) is on the order of 1 GB, which fits in 16 GB. Python-side edge arrays (int32/float32) add a few hundred MB. Measure before relying on this.
- **Boundary smoothing and snapping after the cut (suggestion).**
  1. For each label, take the indicator function on vertices. Diffuse it briefly with a few implicit heat steps, (I + tL)u = u₀, with t chosen so the diffusion length is about 0.2-0.4 mm.
     - Lower t, i.e. pin the field, near concave creases, so the 0.5 level set stays on the crease.
     - This is the STAG 2017 level-set idea, made crease-aware.
  2. Cut triangles along the 0.5 iso-line, which the existing contour-split/maroon_refine step already does. The boundary becomes a straight polyline through faces rather than a sawtooth of whole triangles. This matches the Kaplansky & Tal goal of boundaries passing through faces.
  3. Optional snapping, Lavoué/Dupont-style:
     - Extract crease polylines: edges with concavity above a threshold, after non-maximum suppression across the crease, chained.
     - Inside a ±0.5 mm band, replace the cut boundary with the crease chain wherever the two run parallel.

### Gaps
- gco-wrapper's `cut_general_graph` exact signature and dtype rules (int32 costs, scaling) were not documented on the README fetched. Windows wheel availability for gco-wrapper and PyMaxflow was not verified.
- Whether PyMaxflow exposes a vectorised `add_edges(i, j, caps, rcaps)` was not confirmed from the docs page fetched.
- Status of the US alpha-expansion patent in 2026 (possible expiry) was not verified. Legal advice is out of scope.
- Katz & Tal's exact angular-distance formula could not be extracted; the PDF was binary-only. From memory, not verified: Ang_Dist = η(1 − cos α), with η ≈ 0.1-0.2 for convex and 1 for concave. Cross-check with the paper before use.
- No published runtime for alpha-expansion on 1-6 M-face mesh dual graphs was found. All cost figures above are estimates.

## 4. How do game-asset and texturing tools derive "material ID by geometry", and do those ideas transfer?

### Takeaway
Production tools assign IDs per face or polygroup, then bake to a texture ID map. Substance's "Color Map from Mesh" bakes vertex colour, polypaint or material IDs into selection masks. ZBrush transfers polygroups to polypaint before baking. The known failure is that baked ID maps blur or bleed across borders. Per-face labels on the mesh, which is what our paint_color output already is, avoid that failure. The transferable idea is "flood-fill bounded by sharp or crease edges" (Blender select-linked with delimit; ZBrush grouping by normals). That is the zero-smoothness-cost-on-creases limit of the graph cut in §3.

### Cited Findings
- **Substance bakers.** "Color Map from Mesh" bakes vertex colours, polypaint or material IDs into an ID map used to create selection masks. — [Adobe Substance 3D bakers: Color Map from Mesh](https://helpx.adobe.com/substance-3d-bake/bakers-settings/color-map-from-mesh.html); [Experience League copy](https://experienceleague.adobe.com/en/docs/substance-3d/bakers/bakers-settings/color-map-from-mesh)
- **ZBrush to Painter route.** Polypaint > "Polypaint from Polygroups", then export and bake vertex colours as the ID map. — [Polycount: baking material IDs](https://polycount.com/discussion/179705/baking-material-ids); [versluis.com: ID maps from polygroups](https://versluis.com/2021/11/creating-id-maps-from-polygroups-in-zbrush)
- **Known failure: blurred ID maps.** A user reports polygroups "crisp and clear in Zbrush but the ID map in substance is blurred and artifacted (edges bleed to other surfaces etc)". No fix in the thread. — [Adobe community thread](https://community.adobe.com/t5/substance-3d-painter-discussions/id-map-is-not-the-same-as-the-polygroups-in-the-model-file/td-p/12492603)
- **Per-material-ID workaround in Painter.** Bake from a duplicate "ID mesh" carrying multiple material IDs while the low-poly has one, because Painter splits texture sets per material ID. — [Adobe community, SP2021 ID-map regression thread](https://community.adobe.com/t5/substance-3d-painter-discussions/sp2021-regression-for-baking-id-map-from-multiple-materials-on-meshes/m-p/12165709)

### Inferences
- **Transfer 1: crease-delimited "polygroups" as superfaces (suggestion).**
  - Mark crease edges: concavity above a threshold, or dihedral > ~30-40° on a lightly smoothed copy.
  - Take connected components of faces without crossing marked edges.
  - Majority-vote the palette label per component.
  - This is the analogue of Blender's select-linked-with-delimit and ZBrush's grouping by normals or creases. It gives perfectly sculpt-aligned boundaries wherever the crease loop is closed, e.g. a collar, cuff, belt or eyelid rim.
  - It fails where a crease has gaps: a component then leaks into its neighbour, and one leaky component takes a whole region's colour. Use it as a cheap first pass, or as a unary prior. Do not use it alone; the graph cut in §3 handles open creases gracefully.
- **Transfer 2: superfaces as graph-cut nodes (suggestion).** Running the MRF on crease-bounded superfaces, or on SLIC-like surface over-segments, instead of raw faces cuts the graph from millions of nodes to thousands to tens of thousands. Pairwise weights are then summed over shared boundary edges. This is the same move PartSLIP makes with point-cloud superpoints.
- **Transfer 3: stay per-face, avoid bakes.** The Substance blur complaint confirms the existing pipeline rule: deliver per-triangle paint_color, never texture-baked IDs.

### Gaps
- The Blender manual page for "Select Sharp Edges" and "Select Linked > Delimit" returned HTTP 403. Their exact defaults (e.g. a 30° sharpness default) are unverified here.
- ZBrush Auto Groups / "Group by Normals" options and parameters were not found in the searches.
- I found no documentation of a Substance feature that generates IDs automatically from curvature (as opposed to baking curvature maps for masks). Whether that exists is unverified.

## 5. Common failure modes for thin and small features (lashes, ~1 mm glasses rims, teeth, small facial features) and how people fix them

### Takeaway
There are three independent mechanisms that erase thin features, and each needs its own fix:
- **2D model:** SAM's coarse mask boundaries drop thin structures. HQ-SAM was built for exactly this.
- **Lifting:** small-component removal at 1-2.5% of faces deletes them, and coarse full-body renders under-sample them.
- **Potts graph cut:** its perimeter cost penalises long, thin regions most, so smoothing erodes lashes and rims first.

Occluded features (teeth inside a mouth) get few or no votes and are filled from their neighbours. Published methods acknowledge occlusion as a weakness but offer no fix beyond more views.

### Cited Findings
- **SAM boundaries.** SAM has "coarse mask boundaries, often even neglecting the segmentation of thin object structures"; the kite-line example shows broken holes. HQ-SAM's extra output token fixes much of this with <0.5% more parameters. — [HQ-SAM arXiv 2306.01567](https://ar5iv.labs.arxiv.org/html/2306.01567)
- **Thin structures in applied work.** An applied competition entry (PhenoBench crops/weeds) chose HQ-SAM because "SAM encounters difficulty when handling objects with thin lines", and fine-tuned it with LoRA. — [arXiv 2309.13578](https://arxiv.org/pdf/2309.13578)
- **Small-part removal thresholds.** GeoSAM2 removes components under 1% of faces. SAMesh removes holes under 0.025·N_faces and 2D islands under 1024 px. — [GeoSAM2](https://arxiv.org/html/2508.14036v2); [SAMesh](https://arxiv.org/html/2408.13679v2)
- **Occlusion.** GeoSAM2 "still struggles with heavily occluded objects due to its inherently multi-view nature". Projection pipelines leave some 3D regions without 2D predictions. — [GeoSAM2](https://arxiv.org/html/2508.14036v2); [arXiv 2312.04016](https://arxiv.org/pdf/2312.04016)
- **Smoothness vs boundaries.** In CGAL's formulation, a higher λ gives fewer segments because creating boundaries costs more. — [CGAL manual](https://doc.cgal.org/latest/Surface_mesh_segmentation/index.html)

### Inferences
- **Thin features survive the graph cut only if protected (suggestion).** For a strip of width w and length ℓ, the Potts cost is about 2λℓ while its unary support grows with area wℓ. Below a width of roughly 2λ/(unary gain per mm²), the cut deletes the strip. Fixes:
  - (a) label-specific λ, i.e. scale the pairwise weight down on edges where either face has a high vote for a protected label (lash, iris, brow, rim, teeth);
  - (b) hard constraints: lock faces already assigned by a geometric or designed method. In this repo that means the face_geo / decal_refine / designed-eye steps; those faces are excluded from the MRF;
  - (c) a strong unary bonus for protected labels where a dedicated head-close-up or text-prompted mask agrees.
- **Sampling (suggestion).**
  - Render dedicated head close-ups so ~1 mm features span 20+ px.
  - Use HQ-SAM, or SAM 2.1 with a higher points-per-side, on those crops.
  - Replace %-of-faces component filters with an absolute mm² filter tied to printability (roughly the nozzle-width squared).
- **Teeth and mouth interiors (suggestion).**
  - Add views looking into the mouth along its axis.
  - Faces that receive zero votes inside a concave cavity get a dedicated default (e.g. dark interior). Do not let the cut fill them from the lips. This matches the repo's earlier "dark inside a mouth cut" practice.
- **Glasses rims (suggestion).** A rim is convex and thin, bounded by concave lines where it meets the face. Crease-aware pairwise weights help only if the rim is actually sculpted as relief. If Tripo flattened it into the face, the label must come from 2D masks plus a protected-label constraint, or from fitted geometry (the repo's "fit geometry per model" practice).
- **Lashes.** At print scale these are sub-millimetre. The owner's printed-eye spec (thick upper lash) suggests treating lashes as a designed decal region, not a segmented one.

### Gaps
- I found no GitHub issue or forum thread specifically about lashes, glasses rims or teeth being lost when lifting SAM masks to meshes. The failure analysis above is inferred from method parameters, not from reported cases.
- No source quantifies HQ-SAM versus SAM 2.1 on thin structures in CG or stylised renders.
- No published per-label λ or protected-label scheme for mesh graph cuts was found. The proposal is a standard MRF engineering choice, not a cited method.
