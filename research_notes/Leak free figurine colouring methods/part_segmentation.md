# Geometry-aware 3D mesh part segmentation for colouring stylised Tripo figurines (2024–2026 methods and services)

Research date: 2026-12-01. Stars, licence SPDX id and last push come from `https://api.github.com/repos/<owner>/<repo>`, queried 2026-12-01 ("pushed" is the repo's `pushed_at`, which can lag or lead the last real code change). Nothing here was installed or run on our meshes. Every quality statement is the authors' or vendor's claim unless marked as an inference. This extends the earlier note `research_notes/Figurine colouring pipeline improvements/mesh_segmentation_and_labelling.md` (2026-11-30). Where the two overlap, this note adds runtimes, benchmark numbers, install details and the Tripo status change found today.

---

## 1. Per-method facts: output, input limits, texture, quality on stylised characters, licence, activity, install, and whether it runs on Windows 11 + RTX 3050 Laptop 4 GB / 16 GB RAM

### Takeaway
**Urgent for the pipeline:** Tripo's official docs now say `v1.0-20250506` **"was retired on December 1, 2026 and returns HTTP 400 (`code=2015`)"**, and the default `model` is now `v2.0-20260430`. Any `segment_paint_3mf.py --seg-model v1…` call will now fail. CLAUDE.md's 2026-11-30 note ("docs page … no longer shows any date") is out of date.

Among local tools, **P3-SAM (Hunyuan3D-Part)** is the best fit: about 8 s per mesh, automatic, outputs per-face IDs, and allows commercial use outside the EU, UK and South Korea. It is still unproven on 4 GB of VRAM and on native Windows. **GeoSAM2** (Apache-2.0, click-prompted, per-face labels) is the cleanly licensed option. **PartField** is technically strong but non-commercial. **SAMesh** has no licence and is slow. **SAMPart3D** is MIT but takes about 15 min per object and the repo has been idle since 2025-05.

No source shows any of these separating eyes, brows, lips or glasses on a stylised character. All of them segment *geometric* parts.

### Cited Findings

**Tripo `/v3/mesh/segment` (service; the only option needing no install)**
- Endpoint `POST https://openapi.tripo3d.com/v3/mesh/segment`. Input is a prior `task_id`, a `file_token`, or a public URL. Formats GLB/GLTF/FBX/OBJ/STL, **max 150 MB**. The parameter is named `model` (default **`v2.0-20260430`**, "semantic labeling + geometry segmentation"). Other parameters: `segmentation_granularity` (`simple`/`balanced`/`detailed`, default `balanced`), `split_by_connectivity` (default `true`), and `ref_image` (file_token/URL; when given, granularity and split_by_connectivity "are **ignored**") — [Tripo docs, mesh-segment.md](https://developers.tripo3d.com/en/docs/mesh-segment.md)
- **v1 status:** "Legacy `v1.0-20250506` was retired on December 1, 2026 and returns HTTP 400 (`code=2015`)" — [Tripo docs](https://developers.tripo3d.com/en/docs/mesh-segment.md). Scenario's help page agrees: v1 "stops working on December 1, 2026" and is "no longer in the model catalog" — [Scenario help](https://help.scenario.com/articles/9861107995-tripo-segmentation-the-essentials). **Conflict:** Alibaba Cloud's China (Beijing) region reference still lists v1.0 as default and calls the parameter `model_version`. It may be regional or stale — [Alibaba Model Studio](https://help.aliyun.com/en/model-studio/tripo-segmentation-api-reference)
- `ref_image` is "a color-coded segmentation map, where each color represents a part", ≤20 MB, PNG recommended, v2 only (sending it with v1 gave a 400) — [Alibaba Model Studio](https://help.aliyun.com/en/model-studio/tripo-segmentation-api-reference). *Inference:* we could paint our own colour map of the approved render (hair / skin / clothes / glasses) and pass it as `ref_image` to steer the split.
- Output: `output.model_url` (.glb) and `rendered_image_url` (.webp). Alibaba lists `model_url`, `seg_model_url` and `rendered_image_url`, each valid 2 h. Neither doc says whether parts are named or how many there are — [Tripo docs](https://developers.tripo3d.com/en/docs/mesh-segment.md); [Alibaba](https://help.aliyun.com/en/model-studio/tripo-segmentation-api-reference). Scenario: "the same model with those parts separated into individual components". "A normal render still shows the original textured model" — [Scenario help](https://help.scenario.com/articles/9861107995-tripo-segmentation-the-essentials)
- Cost: sample response `credits_consumed: 40.00` — [Tripo docs](https://developers.tripo3d.com/en/docs/mesh-segment.md). "Billed per task and has no additional billable parameters" — [Alibaba](https://help.aliyun.com/en/model-studio/tripo-segmentation-api-reference)
- v2 claims (vendor-reseller page): identifies "meaningful components (limbs, accessories, mechanical pieces)". Boundaries "come out sharp". Still "in preview", so results "may still change". For very dense meshes it suggests decimating or retopologising first. Its only character example is a v1 swordsman split into "figure and sword and armor pieces" — [Scenario help](https://help.scenario.com/articles/9861107995-tripo-segmentation-the-essentials)
- Tripo Studio (web) has a segmentation module: "Detailed (15+ parts)", a parts panel with colour labels, boundary editing and renaming. Cut surfaces come back open, and "Fill Parts" offers Quick Cap / AI Completion. One free trial segmentation per user. *Source is a search-engine summary of tripo3d.ai pages; direct fetches of [tripo3d.ai/blog/tripo-segmentation-v2](https://www.tripo3d.ai/blog/tripo-segmentation-v2) and [tripo3d.ai/features/ai-model-segmentation](https://www.tripo3d.ai/features/ai-model-segmentation) returned HTTP 403, so this is unverified vendor text* — [Tripo blog: auto split into parts](https://www.tripo3d.ai/blog/auto-split-model-into-parts)

**P3-SAM (Tencent Hunyuan3D-Part)**
- Native 3D point-promptable segmenter: feature extractor + multiple heads + IoU predictor, trained on "nearly 3.7 million models". It has an automatic mask select-and-merge mode as well as interactive clicks — [arXiv 2509.06784](https://arxiv.org/abs/2509.06784)
- Inference samples **N_p = 100,000 points**, uses **400 FPS prompt points** for auto mode, and NMS at IoU 0.9. Point masks are projected to faces by voting. Unlabelled faces are flood-filled with "the most frequent label among its neighboring faces". Runtime is about 8 s (auto) / about 3 ms (interactive). The authors reduced Sonata's voxel size for complex objects — [arXiv HTML 2509.06784](https://arxiv.org/html/2509.06784)
- Stated limitation: it "may rely too heavily on the geometric information of the object's surface", with no volumetric understanding of parts — [arXiv HTML](https://arxiv.org/html/2509.06784)
- Install: "tested on Python 3.10, PyTorch 2.4.0+cu121 and CUDA 12.1". It needs the Sonata packages plus `viser fpsample trimesh numba gradio`, and a compiled `utils/chamfer3D` extension (`python setup.py install`). Run with `python auto_mask.py --ckpt_path … --mesh_path x.glb --output_path …`. No VRAM or OS statement — [GitHub P3-SAM folder](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/tree/main/P3-SAM)
- Sonata deps: `spconv-cu${CUDA}`, `torch-scatter` (PyG wheel index), flash-attention ("not necessary"; use `enable_flash=False` and reduce patch size), `timm`, `huggingface_hub`. Its conda env targets CUDA 12.4 / PyTorch 2.5.0. Code is Apache-2.0, but **"Sonata weight is released under the CC-BY-NC 4.0 license"** — [GitHub facebookresearch/sonata](https://github.com/facebookresearch/sonata)
- Licence: Tencent Hunyuan 3D-Part Community License (2025-09-23). The Territory excludes the EU, UK and South Korea. Royalty-free and commercial use is allowed inside the Territory. A separate licence is needed above 1 M MAU. Outputs may not be used "to improve any other AI model". You must disclose the actual provider when serving others — [LICENSE](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-Part/main/LICENSE)
- Activity: 569★, 64 forks, created 2025-09-25, last push 2025-12-05 — [GitHub API](https://api.github.com/repos/Tencent-Hunyuan/Hunyuan3D-Part). Issues include #21 "Hugging Face demo fails with ZeroGPU worker error / RuntimeError, including bundled examples" (open, 2026-09-04), #19 "Floating point exception (core dumped) on RTX 4090 with Driver 525.105", #12 "AutoMask Throws Errors When Running on GPU Devices Other Than cuda:0", and #9 "How much GPU memory does the x-part need?" (open) — [Issues](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues?q=is%3Aissue)
- HF Space `tencent/Hunyuan3D-Part` shows "Running on Zero" (ZeroGPU) — [HF Space](https://huggingface.co/spaces/tencent/Hunyuan3D-Part). Issue #21 above says it errors even on the bundled examples.
- ComfyUI wrapper: `PozzettiAndrea/ComfyUI-Hunyuan3D-Part` (52★, last push 2026-08-24, licence NOASSERTION). It installs through the experimental `comfy-env`/pixi. No Windows-specific notes were found — [GitHub API](https://api.github.com/repos/PozzettiAndrea/ComfyUI-Hunyuan3D-Part); [comfy.icu listing](https://comfy.icu/extension/PozzettiAndrea__ComfyUI-Hunyuan3D-Part). A third-party page says its `P3SAMSegmentMesh` node outputs per-face IDs — [comfyai.run](https://comfyai.run/documentation/P3SAMSegmentMesh)

**PartField (NVIDIA, ICCV 2025)**
- A feedforward part-feature field. "Up to 20% more accurate and often orders of magnitude faster" than class-agnostic rivals. Clustering gives a hierarchical decomposition — [arXiv 2504.11451](https://arxiv.org/abs/2504.11451)
- On meshes, agglomerative clustering gives "a hierarchical part tree" where "each leaf node corresponds to a single triangle face". `--max_num_clusters` (example 20). For OOM, lower `n_point_per_face` (example 500). Optional pymeshlab cleanup. "Python 3.10 with PyTorch 2.4 and CUDA 12.4", plus torch-scatter, libigl, open3d, pymeshlab, tetgen, vtk, polyscope; the README uses `apt install` lines. Not trained on PartNet for licensing reasons — [GitHub nv-tlabs/PartField](https://github.com/nv-tlabs/PartField)
- Runtime about 10 s per shape — [P3-SAM Table 1](https://arxiv.org/html/2509.06784)
- Licence: "The Work and any derivative works thereof only may be used or intended for use non-commercially" — [LICENSE](https://raw.githubusercontent.com/nv-tlabs/PartField/main/LICENSE)
- 481★, 42 forks, last push 2026-06-02 — [GitHub API](https://api.github.com/repos/nv-tlabs/PartField). Issues include #13 "RuntimeError: Distributed package doesn't have NCCL built in" and #9 "How to get segmented mesh?" — [Issues](https://github.com/nv-tlabs/PartField/issues?q=is%3Aissue)

**SAMesh / Segment Any Mesh (Tang et al.; arXiv v2 2025-03-09)**
- Zero-shot. SAM2 runs on multiview renders (icosahedral layout) of normals + ShapeDiam scalars, and masks are lifted via face-ID renders into a match graph with Leiden community detection. Post-processing: holes < 0.025×N_faces removed, 64 island-smoothing iterations, one alpha-expansion graph cut. Output is **per-face labels**. GPU: single A10. Runtime and face counts are not reported. The test set is 75 watertight generated meshes (objects, architecture, art; no characters) — [arXiv HTML 2408.13679v2](https://arxiv.org/html/2408.13679v2)
- Untextured meshes are fine ("rendering different modalities"). Tested on "python 3.12 and cuda 11.8". There is a `connections_threshold` knob. A SAM2 checkpoint is required — [GitHub gtangg12/samesh](https://github.com/gtangg12/samesh)
- Runtime about 7 min. "Will get stuck when processing watertight meshes due to the high number of faces" — [P3-SAM paper](https://arxiv.org/html/2509.06784)
- **No LICENSE file** in the repo root on 2026-12-01 (files: .gitignore, .gitmodules, README.md, assets, configs, notebooks, pyproject.toml, scripts, src, third_party) — [GitHub API contents](https://api.github.com/repos/gtangg12/samesh/contents/). Issues #22 "No LICENSE file — repo is all-rights-reserved by default" and #23 "Please add a LICENSE file (commercial use of SAMesh)" were both closed (2026-05-28, 2026-11-23) with no licence added. Other issues: #7 "Error when using PBR textured mesh", #9 "My 3D model is divided into a lot of parts", #8 "convert `faces2label` to texture map" — [Issues](https://github.com/gtangg12/samesh/issues?q=is%3Aissue)
- 204★, 20 forks, last push 2026-07-17 — [GitHub API](https://api.github.com/repos/gtangg12/samesh)
- SAM2 itself requires python≥3.10, torch≥2.5.1, and on Windows "it's strongly recommended to use Windows Subsystem for Linux (WSL) with Ubuntu". SAM 2.1 sizes: tiny 38.9M, small 46M, base+ 80.8M, large 224.4M — [GitHub facebookresearch/sam2](https://github.com/facebookresearch/sam2)

**GeoSAM2 (VAST, CVPR 2026)**
- Renders normal + point maps of a textureless mesh, "12 azimuthally-spaced views at 1024×1024 from a fixed elevation". Prompts are "2D point clicks or a 2D mask on any view". Output is "per-face 3D labels for the input mesh". The mesh must fit the normalised render cube. No auto mode is described. Apache-2.0 — [HF model card](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md); [arXiv 2508.14036](https://arxiv.org/html/2508.14036v2)
- Repo `VAST-AI-Research/GeoSAM2`: 77★, created 2026-04-20, last push 2026-05-07, Apache-2.0 — [GitHub API](https://api.github.com/repos/VAST-AI-Research/GeoSAM2). It is SAM2-based, so the SAM2 Windows→WSL recommendation above applies.

**SAMPart3D (Pointcept)**
- Input `.glb`. Blender 4.0 (Linux download linked) renders 16 views. **Per-object training** (`-o ${OBJECT_UID}`) needs a PTv3-object checkpoint. Install is "refer to INSTALL.md" (not read). MIT — [GitHub](https://github.com/Pointcept/SAMPart3D)
- Runtime about 15 min per mesh — [P3-SAM Table 1](https://arxiv.org/html/2509.06784)
- 584★, last push 2025-05-04 — [GitHub API](https://api.github.com/repos/Pointcept/SAMPart3D)

**PartSAM (ICLR 2026)**
- Native-3D promptable model with a triplane dual-branch encoder, trained on ">five million 3D shape-part pairs". Has a "Segment-Every-Part" auto mode. Faces take labels from sampled point predictions, with optional graph-cut refinement on the face-adjacency graph (data + smoothness terms) — [arXiv 2509.21965](https://arxiv.org/abs/2509.21965); [arXiv HTML v3](https://arxiv.org/html/2509.21965v3)
- No code release was confirmed. The project page is [czvvd.github.io/PartSAMPage](https://czvvd.github.io/PartSAMPage/) — [arXiv](https://arxiv.org/abs/2509.21965)

**Older or adjacent methods (flagged as 2023–2024 unless noted)**
- Point-SAM (ICLR 2025): promptable point-cloud segmentation. MIT, 480★, last push 2025-10-05 — [GitHub API](https://api.github.com/repos/zyc00/Point-SAM); [arXiv 2406.17741](https://arxiv.org/html/2406.17741v2)
- PartSLIP++ (2023): SAM masks + max-likelihood lifting. Repo `zyc00/PartSLIP2` is MIT, 50★, last push 2024-05-18. `Colin97/PartSLIP` returns 404 — [GitHub API](https://api.github.com/repos/zyc00/PartSLIP2); [arXiv 2312.03015](https://arxiv.org/html/2312.03015v1)
- PartDistill (CVPR 2024): no licence, 23★, last push 2024-06-30 — [GitHub API](https://api.github.com/repos/ardianumam/PartDistill); [arXiv 2312.04016](https://arxiv.org/html/2312.04016v2)
- MeshSegmenter (ECCV 2024): uses Stable Diffusion textures to help SAM. No usable public code was found (see the earlier note) — [arXiv 2407.13675](https://arxiv.org/abs/2407.13675)
- Find3D: MIT, 129★, last push 2025-07-27 — [GitHub API](https://api.github.com/repos/ziqi-ma/Find3D)
- **"SAM 3D" (Meta, 2025-11-19) is not mesh segmentation.** Given an image plus a mask, point or box, SAM 3D Objects outputs a textured 3D mesh (reconstruction). Custom licence, 7,782★ — [Meta blog](https://ai.meta.com/blog/sam-3d/); [GitHub API](https://api.github.com/repos/facebookresearch/sam-3d-objects)
- PartCrafter (MIT, 2,528★, last push 2026-04-16), OmniPart (MIT, 242★) and HoloPart (MIT, 679★) are **part-aware generators or completers**, not segmenters of an existing mesh. HoloPart completes segments produced by another segmenter — [PartCrafter arXiv 2506.05573](https://arxiv.org/html/2506.05573v1); [OmniPart arXiv 2507.06165](https://arxiv.org/html/2507.06165v1); [HoloPart arXiv 2504.07943](https://arxiv.org/html/2504.07943v1); [GitHub API](https://api.github.com/repos/wgsxm/PartCrafter)

**Torch extension wheels on Windows (relevant to PartField / Sonata)**
- The pytorch_scatter README lists Windows among supported platforms per CUDA version and recommends the PyG wheel index over source builds. Source builds on Windows often fail with MSVC/`cl.exe` errors — [rusty1s/pytorch_scatter](https://github.com/rusty1s/pytorch_scatter); [issue #290](https://github.com/rusty1s/pytorch_scatter/issues/290)

### Inferences
- **Fix needed now:** the pipeline's `segment_paint_3mf.py --seg-model` default and the `figurine-blockcolor` skill should pin `v2.0-20260430`. Pinning v1 now returns HTTP 400 `code=2015` per the docs. The API key returns 403 anyway, so the practical route is Tripo Studio's web segmentation module (40 credits per task by the sample response; owner approval needed).
- **Windows / 4 GB VRAM feasibility (none of it verified, and no source states VRAM):**
  - *P3-SAM:* 100k points through a Sonata/PTv3 sparse-conv backbone is modest. It plausibly fits in 4 GB with flash-attn off and a smaller patch size, but that is untested. spconv, the chamfer3D build and Sonata are a Linux-first stack, so **WSL2 (Ubuntu) is the realistic route**. The ComfyUI wrapper's pixi installer may also work on Windows. Note the Sonata **weights are CC-BY-NC**. Whether P3-SAM's released checkpoint inherits that restriction is unclear.
  - *GeoSAM2 / SAMesh:* SAM2 is officially WSL-recommended on Windows. 12 views at 1024² through SAM2 should fit in 4 GB at tiny or small size.
  - *PartField:* the NCCL error in issue #13 is the classic symptom of running PyTorch distributed code on Windows or macOS, which lack NCCL. Native Windows will need code edits or WSL2.
  - *SAMPart3D:* per-object training plus Blender-on-Linux. Not a this-week option.
  - Disk: about 16 GB free is tight for WSL2 + CUDA PyTorch + checkpoints. Install only one stack.
- **Stylised characters:** every method is trained or evaluated on Objaverse/PartNet-style objects, not chibi figurines. Expect them to split head, hair mass, limbs, glasses frames (if they protrude) and clothing pieces where there is a crease or a disconnected shell. Expect them **not** to isolate flush features (irises, lips, painted brows) on a smooth fused surface. Tripo v2's `split_by_connectivity` helps only where Tripo emitted separate shells (eyeballs, glasses).
- **Licensing ranking for a paid figurine business** (not legal advice): GeoSAM2 (Apache-2.0) and SAMPart3D (MIT) are clean. P3-SAM is OK outside EU/UK/KR, with the open Sonata-weights question. PartField is non-commercial. SAMesh has no licence (all rights reserved by default).

### Gaps
- VRAM and runtime on a 4 GB laptop GPU are unpublished for every method. Whether P3-SAM runs natively on Windows (spconv / chamfer3D build) is untested.
- Whether P3-SAM's released weights carry Sonata's CC-BY-NC terms: the Hunyuan licence and the Sonata weight licence were both read, but neither addresses the other.
- Tripo v2 output: whether parts carry semantic names in the GLB, typical part counts per granularity on a character, and the maximum face count (only the 150 MB file limit is documented). Tripo's own v2 blog returned 403.
- No source shows eyes, brows, lips, teeth, moustache or glasses as separate parts on any stylised character for any method.
- GeoSAM2 install requirements (Python/PyTorch/CUDA) are not on its model card. The repo's requirements.txt was not read.

---

## 2. Transferring part labels from a decimated mesh (50–200k faces) back to the dense mesh, and boundary cleanliness

### Takeaway
The established pattern is: predict on points or a coarse mesh, then **assign faces by nearest point or face (KD-tree), vote, flood-fill the gaps, and finish with a graph cut** whose smoothness term follows mesh adjacency. P3-SAM, PartSAM, SAMesh and PartDistill all do a version of this. Nearest-face transfer on its own leaves boundaries quantised at the coarse mesh's edge length. None of the sources claims boundaries snap to creases unless a graph cut or crease-aware refinement runs on the target mesh.

### Cited Findings
- P3-SAM: point masks are projected to faces by voting. Unlabelled faces take "the most frequent label among its neighboring faces" (or nearest faces without connectivity), repeated until every face is labelled — [arXiv HTML 2509.06784](https://arxiv.org/html/2509.06784)
- PartSAM: "mesh faces are assigned labels according to the point-level predictions sampled on them". Appendix A.2.5 refines per-face labels with a graph cut on the face-adjacency graph (data + smoothness terms) — [arXiv HTML 2509.21965v3](https://arxiv.org/html/2509.21965v3)
- SAMesh: per-face "most-referred label", hole removal below 0.025×N_faces, 64 island-smoothing iterations, one alpha-expansion graph cut — [arXiv HTML 2408.13679v2](https://arxiv.org/html/2408.13679v2)
- PartDistill votes each face from its 5 nearest points — [PartSTAD (describing SATR/PartDistill)](https://arxiv.org/pdf/2401.05906) (via the earlier note)
- PartField's mesh mode clusters on the face-adjacency graph of the mesh it is given, with each leaf one triangle — [GitHub PartField](https://github.com/nv-tlabs/PartField)
- Generic transfer recipes: SubdivNet maps between a raw mesh and its remesh with a nearest-face strategy — [arXiv 2106.02285](https://arxiv.org/pdf/2106.02285). A 3DTeethSeg'22 entry back-projects predictions to the original scan with KNN — [arXiv 2305.18277](https://arxiv.org/pdf/2305.18277)
- An attribute-transfer patent warns that closest-point artefacts are "particularly likely to occur when transferring attributes from a low resolution mesh to a high resolution mesh" — [USPTO 7760201](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7760201) (search-result summary only)
- PartSAM's comparison: SAMesh "exhibits clear boundaries but often generates over-segmented outputs". SAMPart3D and PartField "frequently yield fragmented or semantically meaningless parts" — [arXiv HTML 2509.21965v3](https://arxiv.org/html/2509.21965v3)
- Tripo v2 boundaries "come out sharp" (vendor-reseller claim) — [Scenario help](https://help.scenario.com/articles/9861107995-tripo-segmentation-the-essentials)

### Inferences
- **Recipe for our 1–6 M-face meshes:**
  1. Decimate to about 100–200k faces (quadric, keep boundaries).
  2. Segment.
  3. For each dense face centroid, take a KD-tree k-NN (k≈5) over coarse face centroids and vote, area-weighted.
  4. Flood-fill any disagreement islands below an area threshold.
  5. Re-run a graph cut **on the dense mesh**, restricted to a band (about 2× the coarse edge length) around each label boundary, with a pairwise cost that drops at high dihedral angle or concave creases, so boundaries snap to creases.
  6. Optionally finish with our existing contour split (`maroon_refine.py`, per the clean-edges memory) to cut triangles exactly along the final boundary.
  This keeps the expensive model on the coarse mesh and puts boundary precision where it is cheap.
- Because Tripo's segmentation returns a re-split GLB (separate components, possibly re-meshed), map its parts back to *our* cached `<n>_textured.glb` faces by nearest-face as well, rather than printing Tripo's split pieces. Those have open cut surfaces ("Fill Parts" exists because of this).
- Segmenting the decimated mesh also avoids SAMesh's reported "stuck" behaviour on dense watertight meshes and keeps PartField's face-level agglomerative tree tractable.

### Gaps
- No source measures label-transfer error (decimated → dense) or crease-alignment quality for any of these tools.
- How Tripo v2 re-meshes, if at all, when it splits parts is undocumented, so a correspondence back to the original faces is not guaranteed to be 1:1.

---

## 3. Benchmarks, known failure modes on characters, and runtime per mesh

### Takeaway
On PartObjaverse-Tiny (class-agnostic mIoU), the current order is **PartSAM ≈ P3-SAM > PartField > SAMesh ≈ SAMPart3D ≫ PartSLIP/Find3D**. Mesh connectivity adds about 20–28 points for PartField and P3-SAM. Runtimes range from **about 8–10 s (P3-SAM, PartField, Find3D) to about 7 min (SAMesh) and about 15 min (SAMPart3D)**. No benchmark covers stylised characters' facial features.

### Cited Findings
- P3-SAM paper, PartObjaverse-Tiny mean IoU — [arXiv HTML 2509.06784](https://arxiv.org/html/2509.06784):
  - Without connectivity: Find3D 21.28, SAMPart3D 53.47, PartField 53.93, P3-SAM 59.88.
  - With connectivity: SAMesh 56.86, PartField 79.18, P3-SAM 81.14.
  - Interactive (one click): Point-SAM 27.91, P3-SAM 51.23.
- P3-SAM paper, PartNetE (full): Find3D 21.69, SAMPart3D 56.17, SAMesh 26.66, PartField 59.1, P3-SAM 65.39. Watertight PartObj-Tiny-WT: SAMPart3D 48.79, PartField 51.54, P3-SAM 58.10 — [arXiv HTML 2509.06784](https://arxiv.org/html/2509.06784)
- PartSAM paper, automatic mIoU — [arXiv HTML 2509.21965v3](https://arxiv.org/html/2509.21965v3):
  - PartObjaverse-Tiny: PartSLIP 31.5, Find3D 21.3, SAMPart3D 53.5, SAMesh 56.9, PartField* 51.5, PartSAM 69.5.
  - PartNetE: 34.9 / 21.7 / 56.2 / 26.7 / 59.1 / 72.4.
  - With connectivity: PartField 79.2, PartSAM 81.3.
  - Interactive IoU@1 on PartObj-Tiny: Point-SAM 29.4 vs PartSAM 56.1.
  - (*PartField run with K-Means and no connectivity.) PartSAM does not compare against P3-SAM.
- Runtime table: SAMesh ~7 min, Find3D ~10 s, SAMPart3D ~15 min, PartField ~10 s, Point-SAM ~5 ms (interactive only), P3-SAM ~8 s (auto) / ~3 ms (interactive) — [P3-SAM Table 1](https://arxiv.org/html/2509.06784)
- Failure modes reported:
  - SAMesh over-segments, and it misses parts occluded in most views (e.g. a car interior).
  - SAMPart3D and PartField give "fragmented or semantically meaningless parts" and struggle with "complex and detailed structures".
  - PartField "fails to segment the interior structure" and depends heavily on connectivity.
  - Point-SAM fails from "limited scalability" and misses occluded parts such as "a knee hidden inside a leg".
  - Source: [PartSAM arXiv HTML](https://arxiv.org/html/2509.21965v3)
- PartField's performance "drops significantly without connectivity information" — [P3-SAM paper](https://arxiv.org/html/2509.06784)
- SAMesh's own human study found normals + ShapeDiam renders ranked best (mean rank 2.33 vs 2.52–2.59 for single-modality or untextured renders) — [arXiv HTML 2408.13679v2](https://arxiv.org/html/2408.13679v2)

### Inferences
- PartObjaverse-Tiny mixes object categories, and its part granularity (head / arm / weapon) matches what these models are rewarded for. A Pixar figurine's paint regions (brow, lip, iris, sari border) are finer than this and often have no geometric cue. Expect benchmark rank to carry over to body-part splits (hair vs head vs torso vs limbs) but not to facial-feature splits.
- Tripo's fused single-shell output resembles the "with connectivity" setting (one connected mesh). The large connectivity gain for PartField and P3-SAM suggests running them on the actual mesh (decimated, but connected), not on a bare point cloud.

### Gaps
- No published numbers on characters, humanoids or stylised figurines specifically. No per-category breakdown for the "human/character" class of PartObjaverse-Tiny was retrieved.
- Tripo v1/v2 have no public benchmark.
- GeoSAM2's numeric results were not retrieved in this session (the abstract only claims SOTA on PartObjaverse-Tiny and PartNetE).

---

## 4. Reports of using these for 3D-print colouring or game-asset material assignment

### Takeaway
I found **no first-hand report** (GitHub issue, Reddit, blog) of anyone using PartField, SAMesh, P3-SAM, SAMPart3D or GeoSAM2 to assign filament colours or game materials. The closest evidence is Tripo's own marketing of segmentation for printing and editing, one SAMesh issue asking to turn `faces2label` into a texture map, and 2026 papers on material grouping and printing-oriented texture segmentation.

### Cited Findings
- A Reddit-targeted search for PartField / SAMesh / P3-SAM returned only papers, no threads — [search: P3-SAM arXiv result](https://arxiv.org/html/2509.06784v3) (no Reddit hits)
- SAMesh issue #8 "convert `faces2label` to texture map" (open, 2025-01-22) shows users wanting per-face labels as a material or texture layer — [samesh issues](https://github.com/gtangg12/samesh/issues?q=is%3Aissue)
- Tripo markets segmentation within a generate → segment → complete → texture → rig → export flow. It notes that open cut surfaces cause print failures and offers "Fill Parts" (vendor claim, search summary; direct fetch 403) — [Tripo blog](https://www.tripo3d.ai/blog/auto-split-model-into-parts)
- Hunyuan3D-Part issue #10 "Question about texture of separated part" — [Issues](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues?q=is%3Aissue)
- "Segmenting Geometric Textures of 3D Meshes" (2026-11-06) fine-tunes SAM3 for mid-level geometric texture patterns and names 3D printing as a use. "Material Magic Wand" (2026-03-18) groups repeated parts likely to share a material on untextured meshes — [arXiv 2611.08897](https://arxiv.org/abs/2611.08897); [arXiv 2603.17370](https://arxiv.org/abs/2603.17370) (from the earlier note)

### Inferences
- We would be early adopters. Plan a small A/B on one cached job (no Tripo spend): decimated mesh → P3-SAM (or GeoSAM2 clicks) → nearest-face transfer → compare its part boundaries with our current graph-cut labels on hair/skin and clothes/skin seams. Use the segmentation only as a **constraint/prior** for the existing colour labelling, as the earlier note recommended.

### Gaps
- No community reports on print colouring or material assignment with these tools were found. The Reddit search returned none, and the Tripo blog pages were 403 to direct fetch.
