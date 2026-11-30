# Mesh segmentation and labelling: methods and open-source tools for turning a textured Tripo character mesh into a few clean, semantically correct per-triangle filament regions

Research date: 2026-11-30. GitHub numbers (stars, licence SPDX id, last push to any branch, open issues + PRs) come from `https://api.github.com/repos/<owner>/<repo>`, queried 2026-11-30. "Last push" is the repo's `pushed_at` value, which can lag or lead the last real code change. Unauthenticated API rate limits cut the run short, so some repos have no metadata. Those entries are marked "metadata not retrieved". Nothing here was run on our meshes. All quality judgements are the authors' or vendors' claims unless marked otherwise.

---

## 1. 3D part segmentation of meshes (SAMPart3D, PartField, SAMesh, Hunyuan3D-Part, PartSLIP/++, PartDistill, Find3D, MeshSegmenter, "SAM 3D", PartCrafter/OmniPart, 2025–2026 successors). Which work on dense character meshes and give clean boundaries?

### Takeaway
None of these methods is a drop-in fix. They segment *geometric parts* (head, arm, torso, garland as an object). They do not segment *paint regions* (a sari border, lips, irises on a smooth surface). None reports results on dense 1.5–5M-triangle stylised characters. The useful role for them is a **geometry-aware over-segmentation or prior** that feeds our graph cut, not the final labelling. Licence matters more than accuracy here. **GeoSAM2 (Apache-2.0)** and **SAMPart3D (MIT)** are commercially usable. **PartField (NVIDIA non-commercial)**, **Hunyuan3D-Part (territory-restricted community licence)** and **SAMesh (no licence file)** are not, or are unclear.

### Cited Findings

**PartField (NVIDIA, ICCV 2025)**
- Feedforward model that predicts a continuous part-feature field. Clustering the field gives a hierarchical part decomposition. The authors claim it is "up to 20% more accurate and often orders of magnitude faster" than other class-agnostic part segmenters — [arXiv 2504.11451](https://arxiv.org/abs/2504.11451)
- Input: mesh `.obj`/`.glb`, Gaussian splats, or point clouds. For meshes it runs agglomerative clustering on a **face-adjacency** graph, so each leaf is one triangle and you cut the tree at `--max_num_clusters` (example: 20). A `--with_knn` MST option and pymeshlab cleanup are offered for messy or fragmented meshes. To avoid running out of memory you lower `n_point_per_face`. Needs CUDA 12.4 and PyTorch 2.4. Runtime and VRAM are not stated. The authors admit "some difficult meshes" still segment badly — [GitHub nv-tlabs/PartField](https://github.com/nv-tlabs/PartField)
- Licence: "NVIDIA License". "The Work and any derivative works thereof only may be used or intended for use non-commercially" — [PartField LICENSE](https://raw.githubusercontent.com/nv-tlabs/PartField/main/LICENSE)
- 479★, last push 2026-06-02, 12 open — [GitHub](https://github.com/nv-tlabs/PartField)

**SAMesh / Segment Any Mesh (Tang et al., 2024)**
- Zero-shot. SAM2 runs on multiview renders of **normals and shape-diameter-function (SDF) scalars**, and the masks are lifted to the mesh using view-consistent **face IDs** to build a match graph. The authors found these "multimodal feature renders" beat plain untextured renders — [arXiv 2408.13679](https://arxiv.org/abs/2408.13679); [arXiv HTML](https://arxiv.org/html/2408.13679v1)
- Configuration: `mode` sets the render modality, and `connections_threshold` sets how many shared faces it takes to merge regions. Tested on Python 3.12 / CUDA 11.8. No VRAM or runtime figures. Notes that low-poly meshes give weak normal/SDF renders. Does not say texture renders are supported — [GitHub gtangg12/samesh](https://github.com/gtangg12/samesh)
- 204★, **no licence detected** by GitHub (`license: null`), last push 2026-07-17, 9 open — [GitHub](https://github.com/gtangg12/samesh)

**Hunyuan3D-Part (Tencent): P3-SAM + X-Part**
- P3-SAM is a "native 3D point-promptable part segmentation model" with SAM-like heads and an IoU predictor. An automatic mask-merge step gives full instance segmentation. It was trained on ~3.7M models — [arXiv 2509.06784](https://arxiv.org/abs/2509.06784)
- X-Part generates complete parts guided by P3-SAM features, and only a "light version" is public (the full one is on Hunyuan3D-Studio). The HF demo's app.py says P3-SAM "will clean your mesh" and offers a "Face ID" label export — [HF tencent/Hunyuan3D-Part](https://huggingface.co/tencent/Hunyuan3D-Part); [HF Space app.py](https://huggingface.co/spaces/tencent/Hunyuan3D-Part/blob/454fc3e46e139f44a7171e72aa78d08ba9378dc1/app.py); [arXiv 2509.08643](https://arxiv.org/abs/2509.08643)
- Licence: "Tencent Hunyuan 3D-Part Community License". It "DOES NOT APPLY IN THE EUROPEAN UNION, UNITED KINGDOM AND SOUTH KOREA", needs a separate licence above 1M MAU, forbids using outputs "to improve any other AI model", and requires disclosure when you serve third parties — [LICENSE](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-Part/main/LICENSE)
- 569★, last push 2025-12-05, 11 open — [GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part). An unofficial mirror also exists — [JDScript/Hunyuan3D-Part](https://github.com/JDScript/Hunyuan3D-Part)

**SAMPart3D (Pointcept)**
- Zero-shot, multi-granularity, no text prompts. It distils a 3D backbone from text-agnostic 2D foundation models — [arXiv 2411.07184](https://arxiv.org/abs/2411.07184)
- Pipeline: Blender 4.0 renders 16 RGB-D views, then **an MLP is trained per object** (checkpoint saved per mesh), then it is evaluated at chosen scales. Input is `.glb`. No per-shape time or VRAM is stated — [GitHub Pointcept/SAMPart3D](https://github.com/Pointcept/SAMPart3D)
- MIT. 584★, last push 2025-05-04, 21 open — [GitHub](https://github.com/Pointcept/SAMPart3D)

**GeoSAM2 (VAST, CVPR 2026)**
- Casts part segmentation as multi-view 2D mask prediction. It renders **normal and point maps** of a textureless object from fixed viewpoints and takes **clicks or boxes** on a view. A SAM2 backbone with LoRA and geometry fusion predicts masks, which are back-projected and aggregated. It claims SOTA class-agnostic results on PartObjaverse-Tiny and PartNetE — [arXiv 2508.14036](https://arxiv.org/abs/2508.14036)
- The model card lists 12 azimuthal views at 1024×1024 from one elevation, prompts as a single 2D click or 2D mask on any view, and output as **per-face 3D part labels**. **Apache-2.0** (derived from SAM2). Code at VAST-AI-Research/GeoSAM2 — [HF VAST-AI/GeoSAM2 README](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md); [CVPR 2026 poster](https://cvpr.thecvf.com/virtual/2026/poster/39096). GitHub metadata not retrieved (rate limit).

**PartSLIP / PartSLIP++ / PartDistill / Find3D / SATR / MeshSegmenter / 3DHighlighter (older lifting family)**
- PartSLIP: GLIP boxes on point-cloud renders, lifted with a 2D-to-3D algorithm — [arXiv 2212.01558](https://arxiv.org/abs/2212.01558). **The repo `Colin97/PartSLIP` returned HTTP 404 on 2026-11-30.**
- PartSLIP++: replaces boxes with SAM pixel masks and adds maximum-likelihood lifting — [arXiv 2312.03015](https://arxiv.org/abs/2312.03015). Code [zyc00/PartSLIP2](https://github.com/zyc00/PartSLIP2): MIT, 50★, last push 2024-05-18
- PartDistill: a VLM teacher's 2D predictions distilled into a 3D student. Each face is voted from its 5 nearest points — [arXiv 2312.04016](https://arxiv.org/abs/2312.04016); [PartSTAD's description of SATR/PartDistill voting](https://arxiv.org/pdf/2401.05906). Repo [ardianumam/PartDistill](https://github.com/ardianumam/PartDistill): no licence, 23★, last push 2024-06-30
- Find3D: "Open-world 3D part segmentation of point clouds", MIT, 129★, last push 2025-07-27 — [GitHub ziqi-ma/Find3D](https://github.com/ziqi-ma/Find3D)
- SATR: GLIP or CLIPSeg boxes from multiple views, plus "topological reweighting" on the surface. Evaluated on human FAUST body parts — [arXiv 2304.04909](https://arxiv.org/abs/2304.04909). MIT, 105★, last push 2023-12-04 — [GitHub Samir55/SATR](https://github.com/Samir55/SATR)
- MeshSegmenter (ECCV 2024): SAM on renders, plus Stable-Diffusion-synthesised textures to help "geometrically non-prominent areas" — [arXiv 2407.13675](https://arxiv.org/abs/2407.13675). Repo [zimingzhong/MeshSegmenter](https://github.com/zimingzhong/MeshSegmenter): no licence, 42★, created and last pushed the same day (2024-07-15). An index snapshot shows a README saying code "will be updated soon" — [ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fzimingzhong%2FMeshSegmenter). **Treat as no usable code.**
- 3DHighlighter: text-driven region localisation, no licence, 102★ — [GitHub threedle/3DHighlighter](https://github.com/threedle/3DHighlighter)

**What "SAM 3D" refers to: the name covers three different projects**
- Meta `facebookresearch/sam-3d-objects` ("SAM 3D Objects"): 7,781★, last push 2026-06-02. GitHub's repo description does not describe it as mesh segmentation — [GitHub](https://github.com/facebookresearch/sam-3d-objects). (My understanding is that it does single-image 3D object reconstruction. That was not verified in this session.)
- Pointcept "SAM3D: Segment Anything in 3D Scenes" (ICCV'23 workshop): scene point clouds, MIT, 1,392★, last push 2024-04-21 — [GitHub](https://github.com/Pointcept/SegmentAnything3D)
- "SAM3D-Part" (arXiv, Sept 2026): prompt-driven **selection and generation of complete part meshes** from a source mesh. It argues promptable 3D segmenters "output partial surfaces" — [arXiv 2609.15639](https://arxiv.org/abs/2609.15639). Code status unknown.
- SA3D (Segment Anything in 3D with NeRFs) is NeRF-based. Apache-2.0, 1,031★ — [GitHub](https://github.com/Jumpat/SegmentAnythingin3D)

**Part-aware generators (they replace Tripo; they do not segment its output)**
- PartCrafter generates several part meshes from one image. MIT, 2,527★, last push 2026-04-16 — [arXiv 2506.05573](https://arxiv.org/abs/2506.05573); [GitHub](https://github.com/wgsxm/PartCrafter)
- OmniPart is guided by **2D part masks**. MIT, 240★ — [arXiv 2507.06165](https://arxiv.org/abs/2507.06165); [GitHub](https://github.com/HKU-MMLab/OmniPart)
- HoloPart does amodal part completion. MIT, 678★ — [arXiv 2504.07943](https://arxiv.org/abs/2504.07943); [GitHub](https://github.com/VAST-AI-Research/HoloPart)
- PartPacker (NVlabs), NOASSERTION licence, 825★ — [GitHub](https://github.com/NVlabs/PartPacker)

**2025–2026 successors (all verified to exist on arXiv)**
- **PartSAM**: native-3D promptable part segmentation with a triplane encoder. Its abstract criticises lifting multi-view masks as "surface-only understanding". The paper says code "will be released soon", and no release was found — [arXiv 2509.21965](https://arxiv.org/abs/2509.21965)
- Point-SAM (ICLR 2025), promptable segmentation of **point clouds**. MIT, 480★, last push 2025-10-05 — [GitHub zyc00/Point-SAM](https://github.com/zyc00/Point-SAM)
- **Point2Part** (2026-09-29): one 3D point prompt per desired part gives a **complete, non-overlapping partition**, from images or meshes — [arXiv 2609.38180](https://arxiv.org/abs/2609.38180). No code found.
- **PartLLM** (2026-09-22): text-guided and interactive part segmentation as autoregressive decomposition — [arXiv 2609.25832](https://arxiv.org/abs/2609.25832)
- **FlexPart** (2026-10-16): text-controlled mesh segmentation using part names plus location and shape clauses, at flexible granularity — [arXiv 2610.23659](https://arxiv.org/abs/2610.23659)
- **CoSMo3D** (2026-03-01): open-world promptable semantic part segmentation in a learned canonical frame — [arXiv 2603.01205](https://arxiv.org/abs/2603.01205)
- **Segmenting Geometric Textures of 3D Meshes** (2026-11-06): fine-tunes **SAM3** to segment mid-level geometric texture patterns, with 3D printing named as a use. Relevant to embossed borders and jewellery — [arXiv 2611.08897](https://arxiv.org/abs/2611.08897)
- MeshFM (2026-07-30): distils 2D foundation features into a feedforward 3D feature predictor — [arXiv 2607.27592](https://arxiv.org/abs/2607.27592). A summary says the authors note that render-and-lift DINOv2 features come out **blurry and lack sharp boundaries** — [alphaxiv overview](https://www.alphaxiv.org/overview/2607.27592) (summary page, not the paper body)
- Material Magic Wand (2026-03-18): groups repeated parts likely to share a material on **untextured** meshes — [arXiv 2603.17370](https://arxiv.org/abs/2603.17370)

### Inferences
- **What our meshes look like to these tools.** Tripo meshes of chibi figures are mostly one connected skin, where clothing, hair and skin are fused into one surface. Geometric part segmenters will find heads, limbs, garlands and hair masses (true geometric protrusions). They will not find lip, iris or border regions that sit on a smooth surface. They therefore answer "which body part is this triangle on" (useful for stopping hand-on-cloth and hair-on-skin leaks). They do not answer "which filament".
- **Best plug-in point.** Run a part segmenter on a decimated copy (~100–300k faces; the papers' benchmarks are on Objaverse-scale meshes). Map clusters back to the full-resolution faces by nearest face. Then use the cluster id two ways: (a) **modulate the graph-cut pairwise term**, cheap to cut across a part boundary and expensive inside a part; (b) **restrict which labels a part may take**, e.g. the "hand" cluster may only be skin or bangle colours. This replaces the hand-written per-model mm boxes with data-driven regions.
- **Commercial-safe choices.** GeoSAM2 (Apache-2.0, click-prompted, per-face output) and SAMPart3D (MIT, but per-object training makes it slow) are usable for a commercial figurine business. PartField is the most practical technically (feedforward, face-adjacency tree) but its licence is non-commercial. P3-SAM is licensed only outside the EU, UK and South Korea, with disclosure and anti-distillation clauses. SAMesh has no licence, which by default means no rights granted. (This is not legal advice.)
- SAMesh's finding that **SDF renders segment better than plain renders** supports our own result that thickness and geometry beat texture for small parts. An SDF/thickness channel is worth adding to our own renders whichever tool is used.
- Promptable 3D models (GeoSAM2, Point2Part, P3-SAM) fit an "operator clicks once per region" workflow. That is a realistic middle ground between full automation and hand-tracing eyes and brows.

### Gaps
- No paper or repo reports results on dense (>1M face) stylised human figurines, couples, or Indian garments. Boundary quality on such meshes is unverified for every method.
- Runtime and VRAM are not published for PartField, SAMesh, GeoSAM2, SAMPart3D or P3-SAM.
- GitHub metadata for GeoSAM2 was not retrieved (rate limit). Code availability for PartSAM, Point2Part, PartLLM, FlexPart and CoSMo3D is unconfirmed.
- The correct current PartSLIP (v1) repo URL was not found (`Colin97/PartSLIP` gives 404).

---

## 2. Multi-view 2D segmentation lifted to the mesh (triangle-ID buffer + SAM 2/3, Grounded-SAM, Florence-2, human parsing, face parsing), and do face-parsing models work on stylised Pixar faces?

### Takeaway
"Render N views with a depth-tested triangle-ID buffer, segment in 2D, vote per face" is the established pattern (SAMesh, SATR, PartSLIP++, GeoSAM2, MeshSegmenter). **SAM 3**, with text concept prompts and a licence that allows commercial use, is the strongest 2D engine for our garment, garland and glasses vocabulary. Photo-trained face and human parsers degrade on stylised characters (Sapiens 62.1% → 87.3% mIoU only after fine-tuning on stylised data). Expect SAM 3 to *find* the facial features with coarse boundaries, and use geometry or decals for the precise edges.

### Cited Findings

**Papers and repos that do exactly the lifting**
- SAMesh uses face IDs for cross-view matching of SAM2 masks — [arXiv 2408.13679](https://arxiv.org/abs/2408.13679)
- GeoSAM2 back-projects SAM2-LoRA masks from 12 views to per-face labels — [HF model card](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md)
- PartSLIP++ uses SAM pixel masks with maximum-likelihood lifting — [arXiv 2312.03015](https://arxiv.org/abs/2312.03015)
- SATR maps each detector box to the face at the box centre, then propagates by geodesic distance — [PartSTAD paper describing SATR](https://arxiv.org/pdf/2401.05906)
- MeshSegmenter runs SAM on renders, both plain and diffusion-textured — [arXiv 2407.13675](https://arxiv.org/abs/2407.13675)

**SAM 3 (Meta, Nov 2025)**
- Detects, segments and tracks every instance matching a **concept prompt**: a short noun phrase such as "yellow school bus", an image exemplar, or both. Its data engine built 4M unique concept labels, including hard negatives — [arXiv 2511.16719](https://arxiv.org/abs/2511.16719)
- 12,431★, last push 2026-11-17, 392 open — [GitHub facebookresearch/sam3](https://github.com/facebookresearch/sam3)
- Licence: the custom SAM License grants a worldwide, royalty-free licence with no user cap. Commercial use is permitted, with bans on military/weapons use and sanctioned parties — [Roboflow licence summary](https://roboflow.com/model-licenses/segment-anything-3); [HF mirror README](https://huggingface.co/AEmotionStudio/sam3/blob/main/README.md)

**SAM 2 and Grounded-SAM-2**
- SAM 2: Apache-2.0, 20,259★, last push 2026-05-30 — [GitHub](https://github.com/facebookresearch/sam2)
- Grounded-SAM-2 combines Grounding DINO / Florence-2 with SAM 2. Apache-2.0, 3,826★, last push 2025-11-11 — [GitHub IDEA-Research/Grounded-SAM-2](https://github.com/IDEA-Research/Grounded-SAM-2)

**Human and face parsers**
- **Sapiens** (Meta) covers body-part segmentation among four human tasks, at native 1K resolution, pretrained on 300M+ human images — [arXiv 2408.12569](https://arxiv.org/abs/2408.12569)
- Its face-segmentation fine-tune (FaceSynthetics) has 18+1 classes: Skin, Nose, R/L Eye, R/L Brow, R/L Ear, Mouth_Interior, Top_Lip, Bottom_Lip, Neck, Hair, Beard, Clothing, **Glasses**, Headwear, Facewear. Example config `sapiens_1b_seg_face-1024x768` — [Sapiens SEG_README](https://github.com/facebookresearch/sapiens/blob/main/docs/finetune/SEG_README.md)
- Sapiens licence: **CC BY-NC 4.0 (non-commercial)** — [LICENSE](https://raw.githubusercontent.com/facebookresearch/sapiens/main/LICENSE). 5,444★, last push 2026-05-26 — [GitHub](https://github.com/facebookresearch/sapiens)
- SCHP (Self-Correction Human Parsing), "out-of-box human parsing". MIT, 1,269★, last push 2024-08-30 — [GitHub](https://github.com/GoGoDuck912/Self-Correction-Human-Parsing)
- Face parsers:
  - BiSeNet face-parsing.PyTorch: MIT, 2,596★, last push 2023-05-21 — [GitHub](https://github.com/zllrunning/face-parsing.PyTorch)
  - yakhyo/face-parsing (real-time BiSeNet): MIT, 339★, last push 2026-10-26 — [GitHub](https://github.com/yakhyo/face-parsing)
  - FaRL: MIT, 466★ — [GitHub](https://github.com/FacePerceiver/FaRL)
  - SegFormer face-parsing on HF (fine-tuned from nvidia/mit-b5 on CelebAMask-HQ) — [HF jonathandinu/face-parsing](https://huggingface.co/jonathandinu/face-parsing)
- Anime parsing: **Danbooru-Parsing / StyleAnime**, described as the first anime portrait parsing dataset, with 17 classes and a downloadable trained parser. Image counts conflict between sources (4,921 vs 1,521) — [GitHub zsl2018/StyleAnime](https://github.com/zsl2018/StyleAnime) (no licence, 53★, last push 2023-02-27); [gwern-hosted PDF](https://www.Gwern.net/doc/ai/anime/danbooru/2023-li-3.pdf)

**Evidence on stylised faces (OmniFaceRig, arXiv 2606.08043, June 2026)**
- Uses a 4-model face-segmentation ensemble on 3D character meshes: landmarks (+MediaPipe fallback), Sapiens-1B, SAM 3, and **fine-tuned Sapiens** (41-class "stylized" and 38-class "humanoid" variants) — [arXiv HTML](https://arxiv.org/html/2606.08043v3)
- Original Sapiens scored 62.1% mIoU on their held-out test set, against 87.3% after fine-tuning. Human faces went from 89.1% to 91.2% — [same](https://arxiv.org/html/2606.08043v3)
- Face detection recall, overall: landmarks 41%, Sapiens 55%, SAM 3 72%, fine-tuned Sapiens 88%, ensemble ~99% — [same](https://arxiv.org/html/2606.08043v3)
- SAM 3 "generalizes well to stylized and non-human faces but produces coarser boundaries". Sapiens "degrades on strongly non-human faces". Failure causes listed include "exaggerated feature proportions" — [same](https://arxiv.org/html/2606.08043v3)
- Masks are lifted by **ray-casting from the frontal render camera** through pixels onto the mesh, with per-region model selection rather than voting — [same](https://arxiv.org/html/2606.08043v3)

**Rasterisation for the triangle-ID buffer**
- NVlabs/nvdiffrast is the usual tool. Its licence and metadata were not retrieved (HTTP 403 rate limit). (Unverified recollection: NVIDIA source-code licence, non-commercial. Check before using.)
- pyrender, moderngl or Blender (which we already use) can produce face-ID passes. *Not sourced in this session.*

### Inferences
- **Recommended recipe.** This is a synthesis of the pattern above plus our constraints.
  1. Decimate a copy, or render the full mesh directly if the GPU allows.
  2. Render 24–40 views: 8–12 azimuths × 2–3 elevations, plus **close-ups of the face, hands and jewellery**. Thin parts such as straps, glasses, the stethoscope and eyelashes must be ≥5–8 px wide in at least a few views.
  3. Render each view in **albedo/flat mode** (delit texture, no AO) plus a triangle-ID pass.
  4. Prompt SAM 3 with the job's garment vocabulary, taken from the per-job README palette, e.g. "garland", "glasses", "saree border", "bangle", "hair", "stethoscope".
  5. Run a face parser (and SAM 3) on the face close-ups.
  6. Accumulate per-face label votes, weighted by view-normal cosine × pixel coverage. Use −log(vote share) as an **extra unary** in the existing PyMaxflow alpha-expansion, next to the Lab colour unary.
- This targets: (1) leaks where parts touch, because SAM's instance masks separate hand from cloth and garland from sleeve even when colours match; (2) thin parts, through high-resolution close-up views and SAM 3's ability to find "glasses" or "straps" as concepts; (3) brows and lips, from the face parser.
- **Licence choice.** Use SAM 3 or SAM 2 (commercial OK), BiSeNet/yakhyo or FaRL code (MIT, but the training data's terms are unverified), and **not Sapiens** (CC BY-NC). The fine-tuned stylised Sapiens from OmniFaceRig does not appear to be released (not checked).
- **Boundaries still need geometry.** Expect SAM 3 boundaries on faces to be coarse, per OmniFaceRig, and lifted DINO-type features to be blurry, per MeshFM. Use the 2D masks for *which region*. Keep the existing contour split, crease snapping and designed decals for *where exactly the edge runs*.

### Gaps
- No source tested face or human parsers specifically on Pixar/chibi renders (big eyes, tiny nose and mouth). OmniFaceRig's numbers are for its own stylised test set.
- Florence-2 licence and quality were not checked in this session.
- Licence terms of the CelebAMask-HQ / FaceSynthetics training data behind the MIT face parsers were not verified.
- No reddit or practitioner reports were found on face-parser accuracy for 3D-printed figurines.

---

## 3. Using the APPROVED 2D art as label truth: register art to the mesh render (camera solve, RoMa, LoFTR, DINOv2 features) and transfer labels; hidden and back sides

### Takeaway
This is probably the single highest-payoff idea, because the art *is* the spec and is already almost flat-coloured. Tripo was conditioned on that exact image, so the front render and the art differ by a near-similarity transform plus small warps. Dense matchers (RoMa, MIT) can absorb the residual warp. No paper solves the back and hidden-side problem directly. The practical answer is front art plus back art (which we already make) plus graph-cut propagation constrained by geometry parts.

### Cited Findings
- **RoMa**: robust dense matching, with frozen DINOv2 coarse features plus ConvNet fine features — [arXiv 2305.15404](https://arxiv.org/abs/2305.15404). MIT, 1,348★, last push 2026-01-23, 66 open — [GitHub Parskatt/RoMa](https://github.com/Parskatt/RoMa)
- LoFTR: Apache-2.0, 2,984★, last push 2024-05-31 — [GitHub](https://github.com/zju3dv/LoFTR)
- LightGlue: Apache-2.0, 4,911★, last push 2026-10-25 — [GitHub](https://github.com/cvg/LightGlue)
- DINOv2: Apache-2.0, 13,577★ — [GitHub](https://github.com/facebookresearch/dinov2)
- DINOv3: custom licence (NOASSERTION), 11,834★ — [GitHub](https://github.com/facebookresearch/dinov3)
- **MASt3R** casts matching as a 3D task (pointmap regression on DUSt3R) and is robust to extreme viewpoint change — [arXiv 2406.09756](https://arxiv.org/abs/2406.09756). Licence not checked.
- **Best Segmentation Buddies** (May 2026): finds segment-to-segment correspondences between images in the wild and **untextured 3D shapes**, by distilling 2D features onto the surface and linking image pixels to vertices — [arXiv 2605.18193](https://arxiv.org/abs/2605.18193); [HTML](https://arxiv.org/html/2605.18193)
- Surface-Aware Distilled 3D Semantic Features address left/right-hand confusions in DINO-feature matching and show 2D-to-3D texture transfer — [arXiv 2503.18254](https://arxiv.org/abs/2503.18254)
- OmniFaceRig puts 2D facial masks onto meshes by **ray-casting from the render camera**. Pixels with no hit use the nearest mesh pixel or interpolate from resolved neighbours — [arXiv HTML 2606.08043](https://arxiv.org/html/2606.08043v3)
- OmniPart conditions part-aware generation on **2D part masks**, so it can generate a model whose parts follow art masks — [arXiv 2507.06165](https://arxiv.org/abs/2507.06165)
- The search found nothing addressing labels for surfaces hidden from the reference view — [search summary, Segmentation Buddies/MeshFM/Geometry Matters results](https://arxiv.org/html/2605.18193)

### Inferences
- **Concrete plug-in. Label art → mesh (front):**
  1. Quantise the approved art in **2D** to the job palette. Flat art makes this easy, and the 2D clean-up (morphology, despeckle) is free.
  2. Render the mesh from the Tripo canonical front (orthographic or long lens) with a triangle-ID pass.
  3. Solve scale and translation (plus a small rotation) by maximising silhouette IoU between the art alpha and the render mask.
  4. Refine with a RoMa dense warp from render to art.
  5. For each front-visible face, sample the art label at its warped pixel footprint, weighted by normal·view.
  6. Feed the result as a **strong unary** in the graph cut, or as hard seeds for confident pixels.
- **Back.** Do the same with the approved back view. Project memory says side views lose the pose, so use front and back only.
- **Sides, under-arms and occluded faces.** Leave these to the graph cut (pairwise smoothness plus Lab colour unary), constrained by part clusters from question 1: a sleeve cluster seeded "maroon" at front and back fills its sides maroon. This replaces the per-garment hand fixes and mm boxes with "the art says so".
- **Eyes, brows and lips.** This generalises our "designed eyes as decals from a front camera" to *every* front-visible label. The decal path stays for features that need designed geometry (iris and lash construction).
- **Risk.** Tripo's geometry differs from the art in places: chibi proportions drift, hands get re-posed. Gate the per-pixel transfer on RoMa match certainty (RoMa outputs one per pixel; check in code) and on normal·view > ~0.5, and fall back to the colour unary elsewhere.

### Gaps
- No published system does "customer-approved flat art → per-triangle print colours" for image-to-3D outputs. The recipe above is our synthesis and is untested.
- RoMa's behaviour between a flat-shaded render and stylised flat art (domain gap) is untested. Licences for MASt3R/DUSt3R and RoMa's weights were not checked.

---

## 4. Texture delighting / intrinsic decomposition before colour classification

### Takeaway
Learned delighters exist, but most are trained for photos or indoor scenes, carry non-commercial or academic terms, and work per *image*, not per texture. For us the cheap, geometry-aware fixes probably give most of the gain: divide out a rendered AO/shading estimate, use a chroma-weighted metric, and use Tripo's own Remove-Lighting re-texture, which project memory already records as working. Hunyuan3D-Delight is the most on-target learned model (built to delight 3D-asset images), under a community licence.

### Cited Findings
- **Hunyuan3D 2.0** runs an image-delighting stage before multi-view texture generation and baking — [arXiv 2501.12202](https://arxiv.org/abs/2501.12202)
- The released `hunyuan3d-delight-v2-0` is a Diffusers-layout pipeline (unet/vae/text_encoder/scheduler), **4.31 GB**, tagged licence `tencent-hunyuan-community` — [HF tencent/Hunyuan3D-2 delight folder](https://huggingface.co/tencent/Hunyuan3D-2/tree/main/hunyuan3d-delight-v2-0)
- EmbodiedGen wraps it as "a model to remove the lighting in image space" — [EmbodiedGen delight_model.py](https://huggingface.co/spaces/HorizonRobotics/EmbodiedGen-Image-to-3D/blob/ddc47cd518d9190a0af5d6a4865387ad9f07db9a/embodied_gen/models/delight_model.py)
- Hunyuan3D-2 repo: 15,617★, last push 2025-10-28 — [GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-2)
- Hunyuan3D 2.1 moves texture output to PBR (albedo/metallic/roughness) — [arXiv 2506.15442](https://arxiv.org/html/2506.15442v1); 4,594★ — [GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1)
- **Colorful Diffuse Intrinsic** (Careaga & Aksoy, TOG 2024) splits an image into **diffuse albedo, colourful diffuse shading and a specular residual** — [arXiv 2409.13690](https://arxiv.org/abs/2409.13690). Code is pip-installable from source and returns `hr_alb`, `dif_shd` and `residual`. The README says "provided for academic use only" and is "safeguarded under intellectual property protection", with licensing via the SFU Technology Licensing Office — [GitHub compphoto/Intrinsic](https://github.com/compphoto/Intrinsic) (396★, last push 2026-04-03)
- **IntrinsicAnything** recovers object materials from **posed multi-view images** under unknown light, using diffusion priors for albedo and specular inside an inverse-rendering optimisation — [arXiv 2404.11593](https://arxiv.org/abs/2404.11593). 300★, licence NOASSERTION, last push 2026-09-15 — [GitHub](https://github.com/zju3dv/IntrinsicAnything)
- **RGB↔X** (Adobe et al.): diffusion RGB→albedo/roughness/metallic/lighting, focused on **interior scenes** — [arXiv 2405.00666](https://arxiv.org/abs/2405.00666). 532★, NOASSERTION — [GitHub zheng95z/rgbx](https://github.com/zheng95z/rgbx)
- **Intrinsic Image Diffusion** targets indoor single-view material estimation — [arXiv 2312.12274](https://arxiv.org/abs/2312.12274). 238★, NOASSERTION — [GitHub](https://github.com/Peter-Kocsis/IntrinsicImageDiffusion)
- **Marigold** (2025 journal version) extends the diffusion-repurposing protocol to image-analysis tasks beyond depth — [arXiv 2505.09358](https://arxiv.org/abs/2505.09358). Repo Apache-2.0, 3,263★, last push 2026-09-06 — [GitHub prs-eth/Marigold](https://github.com/prs-eth/Marigold). (The intrinsic checkpoints' licence and training domain were not verified.)
- PBR3DGen (AAAI 2026) argues that textures with pre-baked shadows and lighting restrict downstream use — [AAAI paper](https://ojs.aaai.org/index.php/AAAI/article/view/38030/41992)
- **Practitioner heuristic**: the AMS Splitter Blender add-on has a "Luminance Weight" (default 0.65) that down-weights brightness in Lab clustering, and a "Reduce PBR Shadows" option so baked shadows do not split one filament into light and dark. Its docs say textures "with strong baked lighting" give poorer results — [AMS Splitter docs](https://superhivemarket.com/products/ams-splitter/docs)

### Inferences
- **Cheapest first.** We have the geometry, so the baked shading is largely *predictable*:
  1. Ray-cast per-vertex AO and a cavity/curvature term on the full mesh.
  2. Regress texture luminance against (AO, n·l for a few candidate light directions) on faces whose label is confident.
  3. Divide the fit out before Lab classification, i.e. a per-model, two-parameter delight.
  This targets "baked shadows becoming paint" in creases and under chins and arms, and complements the existing `--black-chroma`.
- **Learned option.** Render 8–12 lit views, delight each with Hunyuan3D-Delight, and re-project the albedo onto faces through the same triangle-ID buffer as question 2. That path reuses the lifting infrastructure. Check the Hunyuan community licence terms (territory, disclosure) before commercial use. compphoto/Intrinsic is academic-only. RGB↔X and Intrinsic Image Diffusion are indoor-trained, so expect poor transfer to stylised characters.
- Delighting matters less once labels come from the approved art (question 3), because colour then only arbitrates where the art cannot see.

### Gaps
- None of these delighters was evaluated on Tripo-baked character textures. The text of the Hunyuan3D-2 community licence (territory, MAU) was not fetched; only the Hunyuan3D-Part licence text was.
- Licence and domain details of Marigold's intrinsic (IID) checkpoints were not verified.

---

## 5. Palette quantisation to a fixed filament set; MRF/CRF smoothing on mesh graphs; crease-aware region growing; boundary smoothing; remeshing along label boundaries

### Takeaway
Our current design (Lab unary + alpha-expansion + contour split + mode filter) matches the state of practice. The improvements are incremental:
- **OKLab or chroma-weighted metrics with "cluster headroom"** so small features (eyes, logos) survive palette reduction.
- **Pairwise weights from dihedral angle, thickness or part clusters.**
- **Smoothing a per-label indicator field, then cutting along its 0.5 isoline** with libigl's `remesh_along_isoline`. This is the library form of our contour split.

### Cited Findings

**Quantisation in shipping tools**
- Dark-STL: **weighted k-means in Oklab** over covered texels, area-weighted, 2–12 colours. Despeckle uses a majority filter plus small-island removal — [Dark-STL PR #33](https://github.com/DrFlGd/Dark-STL/pull/33)
- AMS Splitter: Lab clustering with "Cluster Headroom" (default 4 extra temporary clusters) "so small regions like eyes or logos aren't lost before merging". Neighbourhood smoothing uses Minimum Majority 0.55 and 2 iterations — [AMS Splitter docs](https://superhivemarket.com/products/ams-splitter/docs)
- Texture2Paint: "coverage-aware perceptual palette" from a 5-bit 3D colour LUT, 2–32 colours, no dithering, plus a connected-component despeckle and a majority-mode boundary smoother — [GitHub EllsworOpan/Texture2Paint](https://github.com/EllsworOpan/Texture2Paint)
- DitherForge: up to 8 colour pins remap colours by Gaussian RBF in **CIELAB**. "Confine dither" stops error diffusion crossing sharp boundaries — [GitHub rtwfroody/ditherforge](https://github.com/rtwfroody/ditherforge)

**MRF / graph cut libraries**
- PyMaxflow (our current library): 263★, last push 2024-11-25, GitHub detects no licence — [GitHub pmneila/PyMaxflow](https://github.com/pmneila/PyMaxflow)
- pyGCO wraps gco-v3.0 for multi-label graph-cut MRF optimisation: 73★, last push 2026-01-29, GitHub detects no licence — [GitHub Borda/pyGCO](https://github.com/Borda/pyGCO). (Unverified recollection: gco-v3.0's own terms are research-only. Check before commercial use.)

**Cutting along isolines and smoothing boundaries**
- libigl `remesh_along_isoline`: "Given a triangle mesh and a scalar field, remesh so that a given isovalue of the scalar field follows (new) edges of the output mesh". The output is "as manifold as the input", and returns `J`, the birth-triangle index per new face (for carrying labels over) — [libigl header (mirror)](https://git.inf-cv.uni-jena.de/3DFaces/libigl_Martin/src/master/include/igl/remesh_along_isoline.h). The same file ships inside OrcaSlicer's deps — [OrcaSlicer mirror](https://git.trueserve.org/PublicCodeMirror/OrcaSlicer-bambulab/src/branch/main/deps_src/libigl/igl/remesh_along_isoline.h)
- libigl python bindings: **GPL-3.0**, 373★, last push 2026-11-24 — [GitHub](https://github.com/libigl/libigl-python-bindings)
- "Mesh Slicing Along Isolines of Surface-Based Functions" (Pacific Graphics 2024): Steiner points on edges, then each bisector vertex snaps to the true isoline so cuts curve within a triangle — [EG diglib](https://diglib.eg.org/handle/10.2312/pg20241283)
- Boundary-smoothing literature (search snippet only; the PDF returned 403): segmentation boundaries are "the chain of edges having polygons with opposite labels at its sides". One method diffuses heat from the boundary, integrates a smoothed vector field and takes a **level set** as the smoothed boundary. Concavity-aware **harmonic fields** "natively generate smooth cuts" — [EG diglib STAG 2017 PDF](https://diglib.eg.org:443/bitstream/handle/10.2312/stag20171222/017-022.pdf); [EG diglib 2023 PDF](https://diglib7.eg.org/bitstream/handle/10.1111/cgf14803/v42i6_28_14803.pdf). Paper titles could not be confirmed.

**Geometry processing SDKs**
- MeshLib (fast boolean, repair, remesh, offset): 848★, last push 2026-11-30, licence NOASSERTION — [GitHub MeshInspector/MeshLib](https://github.com/MeshInspector/MeshLib). (Unverified recollection: non-commercial free, commercial paid. Check.)
- PyMeshLab: **GPL-3.0**, 998★, last push 2026-02-03, 79 open — [GitHub](https://github.com/cnr-isti-vclab/PyMeshLab)

**Sub-triangle paint instead of geometry cuts**
- Dark-STL splits each triangle whose colours differ into 4 at edge midpoints, recursively and only where colours meet, to at most 7 levels or a 0.5 mm feature size. It writes the result in the **`paint_color` subdivision tree**, so "nothing is added to the mesh geometry". The author says the encoding was checked against Bambu Studio's `TriangleSelector` source. 40k tris painted with 6 colours took 18 s, and 746k tris took 55 s — [Dark-STL PR #33](https://github.com/DrFlGd/Dark-STL/pull/33)
- Texture2Paint "Trace Color Boundaries" subdivides along quantised colour contours. Boundary Accuracy 0 gives an exact texel outline. Tracing **auto-disables above ~1M projected triangles** — [GitHub Texture2Paint](https://github.com/EllsworOpan/Texture2Paint)

### Inferences
- **Pairwise term.** Weight each edge by exp(−β·ΔE_OK) × crease factor (dihedral angle) × part-boundary factor (question 1). The cut then prefers creases and part seams, which are where a sculptor would put a colour change. This addresses sawtooth edges and hand-on-cloth leaks without per-model boxes.
- **Boundary smoothing pipeline.**
  1. For each label, compute a per-vertex indicator (fraction of incident faces).
  2. Run a few implicit Laplacian or heat-diffusion steps.
  3. Take argmax.
  4. Where the argmax changes, cut with `remesh_along_isoline` on (indicator_A − indicator_B).
  This is a formalised, library-backed version of our contour split and crease snap. The heat-diffusion and level-set literature backs the idea.
- **Paint subdivision instead of geometry cuts.** Encoding boundaries as `paint_color` sub-triangles, as Dark-STL does, avoids changing geometry at all. That keeps watertightness trivially, and it is how Bambu and Orca store hand-painted borders anyway. It is worth comparing against our geometry-cutting contour split. Dark-STL's notes on its encoding are a second reference for our `PAINT_CODES` question in CLAUDE.md. The GPL licensing of libigl-python and PyMeshLab is fine for internal use, but matters if the code is ever distributed (not legal advice).

### Gaps
- CIEDE2000 vs OKLab vs chroma-weighted Lab was not compared on figurine textures in any source found.
- No source benchmarked geodesic active contours or mesh level sets for *colour* (as opposed to part) boundaries. gco-v3 and MeshLib licence texts were not fetched.

---

## 6. Existing open-source and commercial projects that convert a textured model into a few flat colour regions for multi-material printing

### Takeaway
As of late 2026 this is a crowded space: Bambu Studio has it built in, Meshy, Hi3D and Neural4D offer it as paid features, and several small open-source tools exist. All of them are **colour-clustering + despeckle** pipelines. None does semantic (part- or art-aware) labelling, and none addresses touching parts, baked shadows (beyond a luminance weight) or designed eyes. They are useful as **baselines to beat**, and as **reference implementations of `paint_color` encoding** and sub-triangle subdivision.

### Cited Findings

**Bambu Studio built-in**
- 2.7.0 Public Beta (v02.07.00.55) added "Convert textured models directly into multicolor painting on the model surface". Supports OBJ/glTF/GLB. Single-texture models recommended. Draco-compressed GLB not supported. Limited auto-repair that "cannot guarantee a watertight result" — [release notes mirror](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.07.00.55)
- Shipped in 2.7.1, where Edge Detection became the default Paint Fill mode (per search summary) — [release notes mirror](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.07.01.57)
- 2.8.1 Public Beta (July 2026) adds "Automatic Decompose Color for textured models" that matches your filament library — [release notes mirror](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.08.01.55); [Prism News](https://www.prismnews.com/hobbies/3d-printing/bambustudio-beta-adds-automatic-painting-for-multicolor-3d)
- Earlier OBJ colour import maps colours to filaments with a 32-colour limit, which prompted the community tool "FullSpectrum Studio" for palette reduction — [Bambu wiki: import OBJ](https://wiki.bambulab.com/en/software/bambu-studio/import_obj); [Bambu forum](https://forum.bambulab.com/t/fullspectrum-studio-automatic-palette-reduction-for-hundreds-of-colors/253789)
- Creality Print has a built-in colour clustering option for OBJ import, per the same search results — [Creality wiki](https://wiki.creality.com/en/software/6-0/obj)

**Meshy Multi-Color Print** (tutorial dated 2026-08-04)
- 1–16 colours (default 4), a Noise Reduction slider, and Cartoon/Realistic style modes. Exports a 3MF with AMS assignments and can send to Bambu, Orca, Creality, Snapmaker and Elegoo slicers.
- Vendor claims: of 75 internal character/figurine models, 97% sliced without repair dialogs, and prep time fell from 15–30 min to under 2 min.
- The method is not disclosed. There is no region-level editing; the page recommends repainting in the slicer — [Meshy tutorial](https://www.meshy.ai/tutorials/multicolor-3d-printing-with-meshy)

**Other commercial services**
- **Hitem3D multicolor on fal.ai** (`hitem3d/hi3d/multicolor`): textured GLB ≤200 MB in, `number_of_colors` 1–8 (0 = max, default 4), output GLB/OBJ/FBX (no 3MF). Method and price not shown — [fal.ai API page](https://fal.ai/models/hitem3d/hi3d/multicolor/api). A sponsored article describes Hi3D "Noise-Aware Color Merging" that removes "insignificant color fragments generated by AI textures", with 3MF export to Bambu/Orca. Performance figures are vendor claims — [Tom's Hardware (sponsored)](https://tomshardware.com/3d-printing/if-you-own-a-3d-printer-you-absolutely-need-to-try-hi3d)
- **Neural4D** multicolour works only on models generated on its own platform — [Neural4D feature page](https://www.neural4d.com/features/multicolor-3d-print-file-generator)
- **PrintPal AMS converter** is a browser tool. It claims to average texture colours per triangle, with 2–8 colours, and output a 3MF (vendor claim) — [PrintPal](https://printpal.io/tools/ams-converter)

**AMS Splitter (Blender add-on, $52)**
- Lab clustering, 6 colours by default (up to 24), cluster headroom, luminance weight and shadow reduction. Outputs one object with material slots, or separate objects; the docs do not mention painted 3MF. Optional voxel remesh to a watertight solid at resolution 48–512.
- Limitations: features thinner than ~2 voxels may fuse or vanish, and strong baked lighting hurts results — [AMS Splitter docs](https://superhivemarket.com/products/ams-splitter/docs)

**Open-source tools**
- **Dark-STL** (PR #33/#35, merged 2026-11-06): Oklab k-means palette, adaptive 1→4 triangle splitting to a 0.5 mm feature size, `paint_color` plus PrusaSlicer `mmu_segmentation` output, and a palette PNG. The author states the output had **not been opened in a slicer**. PR #35 changes it to "split only long sides, learn the palette from flat texels". Licence not stated on the PR page — [Dark-STL PR #33](https://github.com/DrFlGd/Dark-STL/pull/33)
- **Texture2Paint** (fork of meshy2glb): 2–32 colours, contour tracing, despeckle, writes `<m:colorgroup>`, `slic3rpe:mmu_segmentation` and `paint_color`. Orca rejects paint above slot 16. "Intentionally not a general mesh-repair tool". MIT, 2★, 47 commits — [GitHub](https://github.com/EllsworOpan/Texture2Paint). Upstream: [Amal-David/meshy2glb README](https://github.com/Amal-David/meshy2glb/blob/main/README.md), with an experimental "Texture to paint" (2–16 colours, painted 3MF for PrusaSlicer, Bambu and Orca), per the search summary.
- **DitherForge**:
  - Input GLB/3MF/STL/OBJ/COLLADA. QEM-decimates to voxel resolution but samples colour from the full-res mesh. Voxelises on a printer/nozzle/layer grid.
  - Error-diffusion **dithering** ("Dizzy damped", Floyd–Steinberg, blue noise), colour-aware cell edges, and cuts the decimated mesh along voxel colour boundaries.
  - Up to 16 slots, filament transmission distance (TD) modelling, CLI.
  - "Only the **Snapmaker U1** has been tested end-to-end on real hardware".
  - MIT, 58★, 902 commits — [GitHub rtwfroody/ditherforge](https://github.com/rtwfroody/ditherforge)
- **paint-to-print-3d**:
  - "textured mesh -> cleaner printable paint regions -> grouped OBJ/MTL + 3MF colorgroup".
  - Tries four quantisation candidates and accepts one only if drift against a rendered source preview is < 0.02.
  - Its repaired-geometry transfer lane is "not yet claimed as production-ready".
  - MIT, 0★ — [GitHub tntpsu/paint-to-print-3d](https://github.com/tntpsu/paint-to-print-3d)
- **Irodori** edits existing 3MF paint (decodes the `paint_color` per-triangle tree, cleanup, split by colour) — [GitHub KuroTsubasa1/Irodori](https://github.com/KuroTsubasa1/Irodori)
- **3mf-to-glb** recolours multi-colour 3MFs from the Snapmaker U1 / Orca / Bambu ecosystem client-side and parses the `paint_color` subdivision. MIT — [GitHub SamiSalah221/3mf-to-glb](https://github.com/SamiSalah221/3mf-to-glb)
- Also surfaced, but not opened: [cenly08-sudo/ColorYourModel](https://github.com/cenly08-sudo/ColorYourModel)

**Community signal**
- A Bambu forum user found that MakerLab image-to-3D textured OBJs "wanted to use 15 colours" on import — [Bambu forum](https://forum.bambulab.com/t/testing-out-the-new-image-to-3d-makerlab-tool/133268)
- A Snapmaker forum user was "struggling to find a process flow solution" for photo → multicolour — [Snapmaker forum](https://forum.snapmaker.com/t/color-picture-to-multi-color-print-with-ai/41707)

### Inferences
- **Benchmark harness.** Run 3–5 past jobs through Bambu Studio 2.7+ Texture-to-Color, Meshy Multi-Color (if we have the GLB there), Hitem3D via fal.ai (we already hold a FAL key; output is GLB, so recolour per face ourselves) and DitherForge, which is the only one tested on our U1. Score each with `render_3mf.py` + `verify_3mf.py` against our pipeline. If a free tool matches us on plain garments, our effort should go into semantics (questions 2–3), not quantisation.
- **Dithering.** DitherForge's error diffusion is the opposite of what we want for flat Pixar colours: it invents speckle. Its value is as a U1-tested 3MF exporter and as a voxel-grid cutting reference.
- **Encoding cross-check.** Dark-STL's `paint_color` writer (checked against `TriangleSelector`) and Irodori/3mf-to-glb's decoders give us three independent implementations to cross-check `mesh3mf.PAINT_CODES`.

### Gaps
- **No independent quality comparison** of any of these tools on stylised figurines was found. All quality claims are vendor or author statements.
- Bambu Studio's texture-to-colour algorithm (clustering, edge detection) is undocumented in the release notes. Whether OrcaSlicer has merged an equivalent was not found.
- No reddit threads were found by search (`site:reddit.com` queries returned none). Practitioner opinion here comes from the Bambu and Snapmaker forums only.
- GitHub stars and activity for Dark-STL, meshy2glb, Irodori, ColorYourModel and 3mf-to-glb were not retrieved (rate limit).

---

## 7. Ranking by expected payoff for OUR pipeline (synthesis across questions 1–6)

### Takeaway
Expected-payoff order:
1. **Approved-art label transfer** (question 3)
2. **Multi-view SAM 3 / face-parser votes through a triangle-ID buffer** (question 2)
3. **Geometry-aware pairwise terms plus isoline boundary smoothing** (question 5)
4. **Geometric part clusters as constraints** (question 1, GeoSAM2 / SAMPart3D for licence reasons)
5. **Shading-model delighting** (question 4)
6. **Off-the-shelf texture→3MF tools as baselines** (question 6)

Items 1, 2 and 4 all reuse one piece of infrastructure: render views with a triangle-ID pass and accumulate per-face votes into the existing alpha-expansion.

### Cited Findings
- The lift-to-faces pattern is shared by SAMesh, GeoSAM2, PartSLIP++, SATR and OmniFaceRig — [SAMesh](https://arxiv.org/abs/2408.13679); [GeoSAM2 card](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md); [PartSLIP++](https://arxiv.org/abs/2312.03015); [SATR](https://arxiv.org/abs/2304.04909); [OmniFaceRig](https://arxiv.org/html/2606.08043v3)
- Commercial-use licences: SAM 3 (SAM License, commercial OK) — [Roboflow](https://roboflow.com/model-licenses/segment-anything-3); GeoSAM2 Apache-2.0 — [HF](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md); RoMa MIT — [GitHub](https://github.com/Parskatt/RoMa); SAMPart3D MIT — [GitHub](https://github.com/Pointcept/SAMPart3D)
- Restricted licences: PartField non-commercial — [LICENSE](https://raw.githubusercontent.com/nv-tlabs/PartField/main/LICENSE); Sapiens CC BY-NC — [LICENSE](https://raw.githubusercontent.com/facebookresearch/sapiens/main/LICENSE); Hunyuan3D-Part territory-limited — [LICENSE](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-Part/main/LICENSE); compphoto/Intrinsic academic-only — [GitHub](https://github.com/compphoto/Intrinsic)
- Existing tools are colour-clustering only: Meshy, AMS Splitter, Dark-STL, Texture2Paint, DitherForge, Bambu Studio 2.7 — [Meshy](https://www.meshy.ai/tutorials/multicolor-3d-printing-with-meshy); [AMS Splitter](https://superhivemarket.com/products/ams-splitter/docs); [Dark-STL](https://github.com/DrFlGd/Dark-STL/pull/33); [Texture2Paint](https://github.com/EllsworOpan/Texture2Paint); [DitherForge](https://github.com/rtwfroody/ditherforge); [Bambu 2.7.0](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.07.00.55)

### Inferences (ranked; problem codes: L = leaks at touching parts, S = baked shadows, J = jagged edges, T = thin parts lost, B = per-model mm boxes, F = manual eyes/brows/lips)

1. **Approved-art → mesh label transfer.** Silhouette-IoU similarity solve, RoMa refine, front and back projection through a triangle-ID buffer, and graph-cut fill for hidden faces.
   - Addresses: L, S, B, F (partly T)
   - Cost: ~1–2 days on top of existing render code
   - Licence: RoMa MIT
   - Why first: it encodes the customer-approved truth directly and removes most hand-written per-garment fixes.
   - Risk: Tripo drift from the art in hands and pose; gate on match certainty.
2. **Multi-view SAM 3 concept masks + face parser → per-face vote unary.**
   - Addresses: L, T (via close-up views), F (coarse), B
   - Licence: SAM 3 commercial OK. Avoid Sapiens (NC).
   - Shares the render and ID-buffer code with item 1.
   - Expect coarse facial boundaries (OmniFaceRig), so keep decals and contour split for the exact edges.
3. **Edge weights from dihedral angle, SDF thickness and part boundary, plus heat-smoothed indicator fields cut with libigl `remesh_along_isoline`** (or Dark-STL-style `paint_color` sub-triangle subdivision as an alternative to geometry cuts).
   - Addresses: J, partly L and T
   - Licence: libigl-python GPL-3.0; fine for internal use.
4. **Geometric part clusters as a prior or constraint.** GeoSAM2 (Apache-2.0, click-prompted, per-face labels) or SAMPart3D (MIT, slow per-object training). PartField and P3-SAM only if their licences are acceptable.
   - Addresses: L, B
   - Run on a decimated copy and map back to full resolution.
5. **Shading-model delight.** Regress texture luminance on ray-cast AO and n·l, divide it out, then classify. Optionally use Hunyuan3D-Delight on multi-view renders (community licence) or Tripo's Remove Lighting re-texture (already proven in project memory).
   - Addresses: S
6. **Benchmark against Bambu Studio 2.7+ Texture-to-Color, Meshy Multi-Color, Hitem3D (fal.ai), DitherForge (U1-tested), Dark-STL.**
   - Addresses: none directly
   - Calibrates where our effort is still needed, and gives independent `paint_color` encoders for cross-checking `PAINT_CODES`.
7. **Deprioritise:** part-aware generators (PartCrafter, OmniPart, HoloPart, PartPacker) because they replace Tripo, not colour it. Also MeshSegmenter (no code), PartSLIP v1 (repo 404), PartDistill and SATR (stale, superseded by SAM-based lifting), and the indoor-trained intrinsic models (RGB↔X, IID).

### Gaps
- Nothing above has been run on our meshes. Payoff ordering is reasoned from the sources plus our known failure modes, not measured.
- Running all of these locally needs GPU VRAM figures, which are mostly unpublished (PartField, SAMesh, GeoSAM2, SAMPart3D, P3-SAM).
- Licence texts not fetched in this session: SAM 3 (seen only via the Roboflow and HF summaries), Hunyuan3D-2 delight, gco-v3, MeshLib, nvdiffrast, MASt3R. Confirm each before commercial use.
