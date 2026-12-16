# Lifting 2D masks + texture + geometry to clean per-triangle colour labels, with edges on the sculpted creases

Research date 2026-12-16. Read first: `reports/Leak free figurine colouring methods.md`, `docs/PROVEN_METHODS.md`, `scripts/auto/auto_colour.py`, plus the heads of `clay_snap / clay_vote / edge_cut / edge_lock`. This file adds only what is new to those.

**Marks.** CONFIRMED = I read it at the linked source in this run. SECOND-HAND = seen only in a search result or in our own older notes. NOT FOUND = looked for, not found or the page did not load. INFERENCE = my reasoning. OWN TEST = a small test I ran on this PC.

**Scope warning.** Most fusion papers below measure indoor scans (ScanNet) or untextured shapes, in mIoU or AP. None measures colour edges in mm on a figurine. They support the order of steps and the rules of thumb, not final quality.

**Pages that did not load:** HAL PDF of Rouhani et al. (bot check, not bypassed), STAG 2017 PDF (proxy error), Eurographics page of Kaplansky & Tal (403), Lai et al. PDF (service unavailable), Bambu wiki texture-to-color (402), Fabbaloo (JavaScript wall). Nothing below relies on them unless marked SECOND-HAND.

## 1. Multi-view mask fusion to mesh faces: weights, inconsistent masks, number of views, hidden faces

### Takeaway
Give each IMAGE one vote per face (not each pixel), multiply probabilities (sum the logs), subtract votes from views that see the face but leave it outside the mask, and keep only the few best views per region. After about 10-12 good views, more views stop helping; coverage and close-ups matter more. Voting per geometric piece instead of per point is the best-supported single improvement (about +5 to +6 AP in two papers).

### Cited Findings

**Voting weights**
- CONFIRMED. Equal weight per image beats equal weight per pixel, for every aggregator. Weight of pixel k = 1 / (number of pixels of that image on that face). Pixel accuracy, first 100 ScanNet training scenes, network alone 57.53 %: max-sum 62.85 -> 64.00; sum 62.89 -> 64.04; **product of probabilities 63.18 -> 64.07**. Validation: 52.05 % -> 58.25 %. — [Fervers et al. 2111.11103](https://arxiv.org/html/2111.11103)
- CONFIRMED. Same paper: above 20 % of the frames, extra frames give no significant gain; sub-triangle texels add at most 0.03 % when the mesh is already fine. — [2111.11103](https://arxiv.org/html/2111.11103)
- CONFIRMED. The most complete published face-vote formula (Nov 2026, "Segmenting Geometric Textures of 3D Meshes"): V(r,f) = sum over views of [mask confidence x cos(angle between normal and view) x W] / number of views that see f, with **W = +2 inside the mask, -1 when f is visible but outside**. A face needs at least 3 positive hits. Parts with 3D IoU >= 0.8 are merged. — [2611.08897](https://arxiv.org/html/2611.08897v1)
- CONFIRMED. Its ablation (panoptic quality PQ50): full 59.32; without the filter that drops mixed masks 48.55; without clustering masks across views 32.79; with zero-shot SAM 3 instead of the fine-tuned one 29.15. The authors say it fails on weak relief and heavy occlusion. The +2/-1 weights and the cosine were NOT ablated separately. — [2611.08897](https://arxiv.org/html/2611.08897v1)
- CONFIRMED. MeshSegmenter uses the same idea: +c for faces in the mask, -c for visible faces outside, summed over views, cut at 0. It also averages the score from textured and untextured renders. Evidence in the paper is pictures, no number for this step. — [2407.13675](https://arxiv.org/html/2407.13675)
- CONFIRMED. SATR: geodesic distance weighting + visibility smoothing raises fine-grained mIoU 41.96 -> 46.01 and coarse 81.16 -> 82.46. This is for boxes, not masks. Its full box method beats GLIP+SAM masks on fine parts (46.01 vs 27.52). — [SATR 2304.04909](https://arxiv.org/html/2304.04909)
- CONFIRMED. Simple average of features beat picking the class with the maximum probability in Virtual Multi-view Fusion. — [2007.13138](https://arxiv.org/pdf/2007.13138)
- SECOND-HAND. Rosu et al. warn that a viewing-angle weight can hurt semantic fusion. I opened the paper and confirmed only that semantic fusion weights by distance, while vignetting and viewing angle are added for COLOUR. The warning itself comes from a search summary. — [1906.07029](https://ar5iv.labs.arxiv.org/html/1906.07029)
- CONFIRMED (code read). A working open pipeline rejects grazing pixels with a hard cut instead of a weight: view-space normal z > 0.15. — [amspaint sam_lifter.py](https://github.com/Booyaka101/amspaint/blob/main/src/amspaint/segment/sam_lifter.py)

**How many views**
- CONFIRMED. ~12 rendered views per scene match the accuracy of ~1,700 original photos (60.1 mIoU), with diminishing returns after that. — [2007.13138](https://arxiv.org/pdf/2007.13138)
- CONFIRMED. "More than 10 views has minimal impact" (3-By-2, same seen in PartSLIP). — [2407.09648](https://arxiv.org/html/2407.09648)
- CONFIRMED. **Best views beat all views.** Open3DIS, views kept per proposal: top 1 = 21.2 AP, **top 5 = 23.7**, top 10 = 22.6, top 20 = 22.5, all = 22.5. Reason given: poor, occluded 2D masks enter. — [2312.10671](https://arxiv.org/html/2312.10671)
- CONFIRMED. SAM3D-style frame-by-frame merging stops improving beyond 5 % of the views; merging on geometric pieces (SAI3D) keeps improving. — [2312.11557](https://arxiv.org/html/2312.11557)
- CONFIRMED. SATR: plain grey renders beat coloured ones for geometric parts (fine mIoU grey 46.01, skin colour 44.58, blue 42.58, red 40.67). — [2304.04909](https://arxiv.org/html/2304.04909)

**SAM masks that disagree between views, and merge graphs**

| Method | How masks of different views are joined | Published numbers | Source |
|---|---|---|---|
| MaskClustering | Two masks belong together when most OTHER views hold one mask containing both. Containment 0.8, agreement rate 0.9; a mask that splits in > 20 % of the views is dropped | AP 10.0 -> 12.0 with mixed-mask filter + iterative clustering. Stable when thresholds move | CONFIRMED [2401.07745](https://arxiv.org/html/2401.07745) |
| Open3DIS | Masks vote on geometric superpoints, then hierarchical merging | Points only 12.0 AP; superpoints 15.9; + feature filter 18.2 | CONFIRMED [2312.10671](https://arxiv.org/html/2312.10671) |
| SAI3D | Superpoints = graph nodes; edge = cosine similarity of their mask histograms, weighted by visible share of both | Points 19.5 -> superpoints 24.2 AP; + multi-level merging 28.4; everything 30.8 | CONFIRMED [2312.11557](https://arxiv.org/html/2312.11557) |
| SAMesh | Face overlap graph, mutual ratio threshold, Leiden communities | Beats shape diameter in a human study (rank 1.18 vs 1.82). Normals + thickness renders best | CONFIRMED [2408.13679](https://arxiv.org/html/2408.13679v2) |
| SAM3D | Pairwise bidirectional merging, optional ensemble with a normal-based over-segmentation | Pictures only | CONFIRMED [2306.03908](https://arxiv.org/html/2306.03908) |
| SAMPro3D | 3D prompts projected to all views | Frame gap 5 fine, 10-20 degrades; too few prompts lose small objects; a better SAM (HQ-SAM) carries over to 3D | CONFIRMED [2311.17707](https://arxiv.org/html/2311.17707) |

- CONFIRMED warning. MaskClustering avoids superpoints on purpose, because geometry cannot separate things on the same smooth surface ("posters on walls"). That is our bindi, iris on a smooth eyeball, or painted border on flat cloth. — [2401.07745](https://arxiv.org/html/2401.07745)

**Hidden faces**
- CONFIRMED. Published fills are simple: SAMesh grows the frontier one face at a time (64 iterations) and then runs the graph cut; amspaint does the same with neighbour majority and a nearest-centroid fallback. — [2408.13679](https://arxiv.org/html/2408.13679v2); [amspaint](https://github.com/Booyaka101/amspaint/blob/main/src/amspaint/segment/sam_lifter.py)
- CONFIRMED. Rendering with back-face culling lets a camera see from places that are physically blocked. Used to widen context, not measured for occluded faces. — [2007.13138](https://arxiv.org/pdf/2007.13138)

### Inferences
- The palette is a shared label space, so masks that already carry a label ("hair", "saree") need no merge graph. Use the MaskClustering test only for class-agnostic masks, and above all its filter: a mask that other views split is mixed, drop it.
- Frontier filling and nearest-centroid filling are the wrong model for figurines: the nearest labelled face in space can be the other person, and the growth front stops half way, not at a crease. Give unseen faces NO data term and let the cut find the crease.
- To see under arms and between people, use **clipped views** (render one person only, or near plane moved past the occluder). We already split people, so this is cheap. INFERENCE from back-face culling, untested.

### Gaps
- NOT FOUND: any ablation of "ignore pixels near the mask edge", or of cosine weight alone. Our 2 px rule stays unproven.
- NOT FOUND: any published test on figurines, faces or jewellery at 1-3 mm.
- Segment3D and SA3D: not read in usable detail in this run; no claim made.

## 2. Super-faces: cutting the mesh into pieces at creases first, then labelling pieces

### Takeaway
Strong evidence that deciding per piece improves the DECISION (about +5 to +6 AP). No evidence found that it improves edge accuracy in mm. An edge can only be as good as the piece borders, so use pieces to decide and a fine graph cut to place the edge.

### Cited Findings
- CONFIRMED. Removing the pieces costs Open3DIS 18.2 -> 12.0 AP overall (15.9 -> 12.0 for pieces alone) and SAI3D 24.2 -> 19.5 AP. — [2312.10671](https://arxiv.org/html/2312.10671); [2312.11557](https://arxiv.org/html/2312.11557)
- CONFIRMED. Both use a normal-based graph cut (Felzenszwalb type) to make the pieces. — [2312.11557](https://arxiv.org/html/2312.11557); [2306.03908](https://arxiv.org/html/2306.03908)
- CONFIRMED (abstract only). "Fast and Scalable Mesh Superfacets": k-means-like growing with shortest paths; results comparable to normalized cuts on the Princeton benchmark, with orders of magnitude less time and memory. — [Simari et al.](https://users.umiacs.umd.edu/~deflo/publication/dblp-journalscgf-simari-pf-14)
- SECOND-HAND. Urban textured meshes: Rouhani et al. label superfacets with a random forest + MRF using geometric and photometric features. Exact terms NOT FOUND (HAL blocked). — [HAL record](https://hal.archives-ouvertes.fr/hal-01469502)

### Inferences
- Why our E2 test failed (20-30 degree walls, whole head in one piece) and what to change: the dihedral per edge is tiny when a crease is soft. Arithmetic with our own weight exp(-(ang/25)^2): one 60 degree edge gives 0.003; the same 60 degrees spread over four edges gives 0.70 each. **So the current `auto_colour.py` pairwise term sees almost no discount on a soft Tripo crease.** The curvature of smoothed normals at a fixed mm scale (already in `clay_lines.py`, sigma 0.12 mm) sees it. This is the cheapest likely improvement in the shared tool.
- Make pieces by watershed on that curvature, with **deliberate over-segmentation** (many small pieces, never merged across a line). Add the texture edge to the piece border strength so flat painted features get their own pieces (answers the MaskClustering warning).
- Never hard-assign a piece with a mixed vote. Below ~80 % agreement, split it or hand it to the triangle-level cut.

### Gaps
- NOT FOUND: a comparison of dihedral / SDF / random walker / VCCL / Felzenszwalb / watershed pieces by distance of the final edge to the true edge. We must measure this ourselves (test A below).

## 3. Graph-cut energy: terms and weights that worked

### Takeaway
All readable recipes share one form: data term = -log of fused votes, plus a length cost that gets cheap at creases. Weights do not transfer between papers because units differ. Set lambda from the smallest feature that must survive; the formula and its check are below.

### Cited Findings
- CONFIRMED. CGAL: e1 = -log(max(P, eps1)); e2 = -log(w x max(1 - |angle|/pi, eps2)) when labels differ; concave w = 1, convex w = 0.08; smoothing 0.26 and 5 clusters by default. Any per-face scalar scaled to 0-1 may be the input. — [CGAL manual](https://doc.cgal.org/latest/Surface_mesh_segmentation/index.html)
- CONFIRMED. Mesh labelling from image votes: E = E_data + 0.2 E_normal + 0.2 E_discontinuity + 1.0 E_smooth. E_data = -log(sum of image likelihoods over the face area); E_smooth = 1 when labels differ. The discontinuity term favours label changes where normals differ. The same weights were reused on all datasets. — [Romanoni & Matteucci 1807.09999](https://ar5iv.labs.arxiv.org/html/1807.09999)
- CONFIRMED. SAMesh: 1 alpha-expansion iteration, lambda 6 (human study), 1-15 range on Princeton. — [2408.13679](https://arxiv.org/html/2408.13679v2)
- CONFIRMED (code). amspaint: data cost 1 for leaving the voted label, edge cost 2.0 x exp(-angle / 0.25 rad), one sweep. No edge length in the cost, so it depends on mesh density. — [sam_lifter.py](https://github.com/Booyaka101/amspaint/blob/main/src/amspaint/segment/sam_lifter.py)
- CONFIRMED (closed source, author's numbers). ReColor "Smooth paint" is a graph cut: colour error vs border length, cheaper along sharp edges. AI model 100 mm: 18 h 53 -> 11 h 58 (Light) / 11 h 30 (Strong) on an H3C. It admits that the strong setting can repaint thin parts such as cables. — [ReColor README](https://github.com/o0mdg0o/ReColor)

**Small parts: the shrinking problem and published cures**
- CONFIRMED. The shrinking bias of length cost is "widely recognized"; a convexity prior avoids it. — [Gorelick et al. ECCV 2014](https://www.csd.uwo.ca/~yboykov/Papers/eccv14_convex.pdf)
- CONFIRMED. Curvature cost has no such bias (total curvature of a closed convex curve is 2 pi), but needs a large linear program. — [Schoenemann et al. 1102.3830](https://arxiv.org/pdf/1102.3830)
- CONFIRMED. Cooperative cuts: edges are grouped by type, and after a threshold further cutting of the SAME type gets cheaper (square-root discount). It uses standard graph cuts as a subroutine. Plain cut keeps twigs only with weak smoothing and a high overall error; the cooperative cut does both at once (per-image figures not quoted: their labels could not be matched safely in the PDF text). On shaded images the error falls by up to two thirds, using **log intensity ratios** across the edge, which cancel shading. — [Jegelka & Bilmes CVPR 2011](https://people.csail.mit.edu/stefje/papers/cvpr11.pdf)

### Inferences
- **Survival formula (derivation).** With data contrast d per mm2 (cost of the wrong label minus the right one) and cut cost lambda per mm on smooth surface: a band survives if its width > 2 lambda / d; a disc survives if its diameter > 4 lambda / d.
- **OWN TEST** (PyMaxflow, flat sheet, 0.25 mm triangles, two directions, "survives" = more than 80 % kept). Real limits are larger than theory because the cut follows triangle sides: **band 1.0-1.8 x, disc 1.2-1.4 x** for features above mesh size.

| lambda per mm | contrast d | band kept from | disc kept from |
|---|---|---|---|
| 5 (our default) | 10 | 1.3-1.4 mm | 2.5 mm |
| 5 | 20 | 0.7-0.8 mm | 1.4 mm |
| 5 | 40 | 0.4 mm | 0.6 mm |
| 2 | 10 | 0.4-0.7 mm | 1.0 mm |
| 2 | 20 | 0.4 mm | 0.5 mm |

- So with lambda 5 and weak texture contrast (Lab cost 10), **our default removes a 1 mm brow and a 2 mm iris unless a crease or a lock saves them**. Rule: lambda <= w_min x d / 3.6. For w_min 0.5 mm, d 20: lambda <= 2.8. For votes as -log P with 90 % agreement (d = 2.2): lambda <= 0.3.
- Cheap version of the cooperative cut: solve once, then multiply the cost of edges of the same colour pair and same local contrast by about 1/(2 sqrt(share already cut)), solve again, 2-3 rounds. My simplification, not the paper's algorithm; untested.

### Gaps
- NOT FOUND: exact terms and weights of Rouhani, Kalogerakis CRF and TextureNet-like papers in this run. Not stated from memory.
- Licence: CONFIRMED PyMaxflow declares **GPL** ([setup.py](https://raw.githubusercontent.com/pmneila/PyMaxflow/master/setup.py)); this settles the older note "no licence file". Relevant if we ever ship the tool to others; check before distribution. `scipy.sparse.csgraph.maximum_flow` is an alternative that takes integer capacities ([docs](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.maximum_flow.html)); its speed on 2 M faces was not tested.

## 4. Baked light and dark shadow in the texture (black hair vs shadow vs lash)

### Takeaway
No open delighting model found is both proven on this problem and cleanly licensed. Two usable ones exist, and neither is documented to remove contact shadow from a 3D texture. The safer answer is in the labelling: treat "dark" as weak evidence where the geometry is occluded, and let part identity decide.

### Cited Findings

| Tool | What it does | Licence | Commercial |
|---|---|---|---|
| StableDelight | Removes SPECULAR reflections, not shadow | Apache-2.0 tag on the weights; no LICENSE file in the repo | Looks usable. CONFIRMED [model card](https://huggingface.co/Stable-X/yoso-delight-v0-4-base) |
| Marigold IID appearance v1.1 | Albedo from one image | openrail++ | Looks usable with its use restrictions; licence text not re-read. CONFIRMED tag [model card](https://huggingface.co/prs-eth/marigold-iid-appearance-v1-1) |
| NVIDIA UniRelight | Albedo + relighting | "ready for non-commercial use" | No. CONFIRMED [card](https://huggingface.co/nvidia/UniRelight) |
| CroCoDiLight | Shadow removal, albedo | CC BY-NC-SA 4.0 | No. CONFIRMED licence, function SECOND-HAND [card](https://huggingface.co/alistairfoggin/CroCoDiLight) |
| PIXLRelight | Relighting | CC BY-NC 4.0 | No. CONFIRMED [card](https://huggingface.co/mlfarinha/pixlrelight) |
| Dante-w (June 2026) | Fuses 2D albedo guesses into one texture on a mesh: the right idea | Code licence NOT FOUND | Unknown. CONFIRMED abstract [2606.30677](https://arxiv.org/html/2606.30677) |

- SECOND-HAND (our November notes): Careaga "Intrinsic" academic only; RGB-X non-commercial; Hunyuan licences exclude EU, UK and South Korea. See `docs/research/figurine_repo_nov/delighting_albedo_retexturing.md`.

### Inferences
- **Occlusion-aware data term.** Compute ambient occlusion AO(f) on our own mesh (0 = deep, 1 = open). Where AO is low, shrink the black evidence: cost_black(f) = cost + k (1 - AO), and lower the weight of L in Lab. Dark AND open surface = real black. Dark AND occluded = undecided, so the neighbours and the clay decide. Hue (a, b) and log-ratios across an edge survive shading better than brightness; the log-ratio part is supported by Jegelka & Bilmes above.
- Black hair vs lash vs shadow is an identity question: take it from named masks (hair, lash) and allowed-colour zones, not from texture.

### Gaps
- NOT FOUND: any paper that divides a generated albedo by geometric AO and reports an error. The k above has no published value.
- VRAM of both usable models on 4 GB: not measured.

## 5. Segmenting in UV / texture space

### Takeaway
Do not segment in UV space on AI meshes. Use UV only to read colour at high resolution.

### Cited Findings
- CONFIRMED. AI-generated meshes are "noisy, bumpy, and poorly conditioned", and unwrapping them often gives highly fragmented charts with poor borders, which harms later steps. — [PartUV 2511.16659](https://arxiv.org/html/2511.16659v1)
- CONFIRMED. Both large slicers sample UV per triangle and then work on the mesh. Bambu averages 7 points per triangle. — [TextureToColor.cpp](https://github.com/bambulab/BambuStudio/blob/master/src/libslic3r/TextureToColor/TextureToColor.cpp)

### Inferences
- Averaging inside a triangle blends two colours at an edge and can invent a third. Better: label each sample, then vote, or keep the share per colour as the data term (INFERENCE; it removes the cause of the third-colour bands in section 7).
- A per-triangle sampled label image (Fervers texels) gives sub-triangle colour edges without UV seams. Worth it only where triangles are coarser than ~0.25 mm.

### Gaps
- NOT FOUND: SAM or any segmenter tested on UV atlases with seam handling.

## 6. Smooth region borders that stay on the crease

### Takeaway
Our present chain (graph cut, snap to the clay valley, smooth signed distance, one cut through triangles) matches the literature. The one tool worth adding is the **signed heat method**: it closes a broken valley line into one smooth curve, which is exactly our "crease has gaps" case. It is MIT, has Python bindings, and runs on the CPU.

### Cited Findings
- CONFIRMED. Signed heat computes signed distance from broken curves (holes, noise, self-crossings) by spreading normals; the zero level gives a completed shape. About 0.1-0.3 s up to 1 s on ~100k faces, mean error 0.16-0.57 %. — [Feng & Crane 2024](https://nzfeng.github.io/research/SignedHeatMethod/SignedDistance.pdf)
- CONFIRMED. `potpourri3d.MeshSignedHeatSolver(V, F).compute_distance(curves, is_signed, points, level_set_constraint="ZeroSet", soft_level_set_weight=-1)`; MIT. — [potpourri3d](https://github.com/nmwsharp/potpourri3d); [geometry-central docs](https://geometry-central.net/surface/algorithms/signed_heat_method/)
- CONFIRMED. The docs warn that every mesh edge a curve crosses should be listed as a curve point; small gaps are bridged. — [geometry-central docs](https://geometry-central.net/surface/algorithms/signed_heat_method/)
- CONFIRMED. Minimum ratio contours (Clements & Zhang 2006): best loop inside a band round the first border, minimising (feature energy) / (length). It is attracted to **negative minimum curvature** and steered along the direction of maximum curvature. Dividing by length means there is no pull towards short loops. Refining the mesh 1-2 levels makes the line smooth. — [PDF](https://www2.cs.sfu.ca/~haoz/pubs/clements_zhang_smi06.pdf)
- CONFIRMED (abstract level). Concavity-aware Laplacian fields: isolines gather at concave seams. — [Wang et al. 2014](https://cs.nju.edu.cn/_upload/tpl/00/cd/205/template205/paper/2014-GMJ.pdf); original Au et al. SECOND-HAND.
- SECOND-HAND. Kaplansky & Tal 2009 (snakes through faces) and STAG 2017 (heat diffusion of a jagged border).
- CONFIRMED (code). Bambu's border smoothing moves the mesh VERTICES: 5 passes of averaging along the border, weight 0.5, projected back to the surface, vertices on edges sharper than 45 degrees pinned. — [ColorUtils.cpp](https://github.com/bambulab/BambuStudio/blob/master/src/libslic3r/TextureToColor/ColorUtils.cpp)

### Inferences
- Smoothing must pin valley points and only bridge between them. Smoothing everything pulls an edge off a curved crease and shrinks small loops.
- For small closed parts (iris, bead, button, bangle ring), the minimum ratio contour fits better than a graph cut, because it has no shrinking bias. Build it only if test B shows small loops still shrink.
- Where the clay has no valley (flat painted border), the line is a design decision: smooth, constant width.

### Gaps
- NOT FOUND: a published number for "distance from final edge to crease" before and after any smoother.

## 7. Open projects: textured mesh to multi-colour 3MF

### Takeaway
Several exist, none solves our problem. The slicers use k-means + a 3-neighbour vote and leave specks. One new MIT project (amspaint) is close to our design but ignores texture. No usable user ratings were found.

### Cited Findings

| Project | Method | Weak point | Licence | Standing |
|---|---|---|---|---|
| Bambu Studio texture-to-color | 7 samples per triangle, k-means or adaptive clusters (CIEDE2000), nearest colour, 3-neighbour flip (20 passes), border averaging. Default 4 colours, smooth 0.5. CONFIRMED [code](https://github.com/bambulab/BambuStudio/tree/master/src/libslic3r/TextureToColor) | No crease term in labelling, no parts. Third-colour bands 2-15 triangles wide; 3,804 islands < 1 mm2 in one report. CONFIRMED [#13224](https://github.com/bambulab/BambuStudio/issues/13224) | AGPL-3.0, CONFIRMED | Issue open; staff suggest Gap Area ~0.05 (off by default) |
| OrcaSlicer texture painting | Per the PR author, the same code as Bambu. CONFIRMED [PR 17684](https://github.com/OrcaSlicer/OrcaSlicer/pull/17684) | Same | Not checked here | PR adds a minimum area in mm2 at print size: 1.5 % of triangles changed, 0.3 s, one-layer patches 449 -> 203. Still open, unmerged |
| amspaint | 16 views, SAM 2.1 large on clay + normal renders, Leiden merge, crease graph cut, SigLIP names each part, swap count. CONFIRMED [repo](https://github.com/Booyaka101/amspaint) | Scores clay crops **without texture**; small eyes need manual fix; > 100k faces reduced to a 60-70k copy; built on an RTX 4090 | MIT, CONFIRMED | Created 2026-12-13, 0 stars |
| ReColor | GLB to painted 3MF, graph-cut smoothing, colour mixes. CONFIRMED [README](https://github.com/o0mdg0o/ReColor) | Thin parts can be repainted | Freeware, source not public | 1 star, beta |
| 3mf-webCLI | Browser GLB to 3MF by colour. Description only | Not read | Not checked | 0 stars |
| Texture to Filament Colors | Blender add-on, sold; GPL. SECOND-HAND [page](https://superhivemarket.com/products/texture-to-filament) | Not tested | GPL per search result | Unknown |

### Inferences
- Reusable ideas: merge small areas in mm2 **at print size**, count a border with another small region as 1 % so small pieces join large ones first (OrcaSlicer PR); SAM settings for dense masks: predicted IoU 0.50, stability 0.70, 20 points per side, smaller masks painted over larger ones (amspaint).
- amspaint could run here only with a smaller SAM model; not tested.

### Gaps
- NOT FOUND: independent user reviews of texture-to-color quality. One forum thread only asks for such a feature ([link](https://forum.bambulab.com/t/add-feature-for-auto-paint/251695)).

## 8. Recommended recipe

### Takeaway
Decide on pieces, place edges on triangles, close edges on the clay line, cut once. Numbers marked (src) come from a source above; (own) from our tools; (start) are starting values to tune.

### Cited Findings
Sources for each step are those in sections 1-7; the ids below point back to them.

**Steps**
1. **Prepare.** One person at a time; contacts between people are hard walls (own). Smooth normals at 0.12 mm and compute signed curvature k per edge (own, `clay_lines.py`). Compute AO per face.
2. **Pieces.** Watershed on border strength B = max(valley strength, texture edge strength). Over-segment on purpose. Keep pieces small on faces (start: <= 2 mm2) and larger on cloth (start: <= 25 mm2).
3. **Views.** 12-16 whole-body views (src: gains flatten after ~10-12) + 8-12 close-ups per head and hand (start) + clipped views per person for hidden zones. Textured AND clay/normal renders (MeshSegmenter, SAMesh). Reject pixels with normal z < 0.15 (src: amspaint).
4. **Clean the masks.** Drop a mask that splits in > 20 % of the other views (src: MaskClustering 0.2). Join unnamed masks at containment 0.8 and agreement 0.9 (src). Named masks take their palette label directly.
5. **Fuse per piece s and label l**, best 5 views only (src: Open3DIS), each image counted once (src: Fervers):
   - S(s,l) = (1/n_s) x sum over views of conf x cos(angle) x (2 x inside share - 1 x outside share) (src: 2611.08897)
   - P(s,l) = softmax(S / T), T set on accepted models (start: 0.5)
6. **Data term per face f in piece s:**
   - D(f,l) = area_f x [ a x (-log P(s,l)) + b x AO_f x texture_cost(f,l) ], with black damped by AO (section 4). (start: a = 1, b so both terms have the same median)
   - Face seen by no view: D = b-term only, and zero if AO is also low. It then takes the label that ends at the cheapest crease.
   - Outside its allowed zone a label costs infinity (own).
7. **Edge term for neighbours f, g:**
   - E(f,g) = lambda x edge length (mm) x clip(exp(k/0.6), 0.03, 2) (own, `clay_snap` values; k negative in valleys). This replaces the per-edge dihedral exp(-(ang/25)^2).
   - lambda = min feature width x d / 3.6, where d is the median data contrast per mm2 (own test). Use a lower lambda inside face and jewellery zones.
8. **Solve** alpha-expansion, pieces first (seconds), then faces, letting only faces within ~1 mm of an edge move.
9. **Protect small parts.** List every designed part with its expected area. After the solve, each must keep >= 90 % of its area (start) and one connected piece; otherwise restore it and lower lambda there. Locks last (own).
10. **Edges.** (a) Valley within 0.9 mm: snap to it (own). (b) Valley broken: pass the good stretches as curves to the signed heat solver and take the zero line (src). (c) No valley: smooth line, constant width, drift <= 0.25-0.35 mm (own). Cut the triangles ONCE.
11. **Clean up in mm2 at print size:** merge islands < 0.3 mm2 (own; 1 mm2 in the OrcaSlicer PR) into the longest-border neighbour, small-small borders counted 1 % (src), designed parts excluded.
12. **Check** with the existing detectors: `clay_check`, `wrong_colour`, `view_sawtooth`.

### Inferences

**Riskiest step A: the pieces (step 2).** Tripo valleys are soft and broken, and our E2 test already failed once. If one piece covers hair and skin, every later step inherits the leak.
- Cheap test, no AI, no credits, about one script: take 3-4 models the owner accepted. Give every piece its majority ACCEPTED label and measure (1) wrong area in mm2 per label pair, (2) 95 % distance of the accepted edge to the nearest piece border, (3) list of designed parts lost. Sweep watershed level and piece size. This is the best result any labelling on these pieces could reach.
- Go if wrong area is below the present island total and no designed part is lost. If not, use the pieces only as a soft bonus for same-piece neighbours, not as units.

**Riskiest step B: the fused votes on small dark parts (steps 5-6).** Masks can be wrong the same way in many views (shadow under the fringe, lash vs hair, thin brow). Voting and smoothing keep such errors.
- Cheap test: on the same accepted models, only the heads. Compare four data terms with everything else fixed: texture only; votes only; both; both + AO damping. Score against the accepted labels for iris, lash, brow, hairline, lips and teeth separately (area kept %, wrong mm2, edge distance). Also plot false black against AO: if false black does not gather at low AO, drop the AO term.
- Add one synthetic check: paint bands of 0.4-1.5 mm and discs of 1-3 mm at known places on a real head, run the solve, and confirm the survival table of section 3 holds on a curved mesh.

**First thing to try, because it is small:** swap the per-edge dihedral in `auto_colour.py` for the smoothed-curvature price that `clay_snap.py` already uses, and set lambda by the formula. Compare on accepted models. No new dependency.

### Gaps
- No source proves this exact combination; it is a synthesis. The gains quoted come from other data.
- Time on 2 M faces for the two-level solve and for the signed heat solver was not measured. The paper's times are for ~100k faces, so run it on a band crop.
