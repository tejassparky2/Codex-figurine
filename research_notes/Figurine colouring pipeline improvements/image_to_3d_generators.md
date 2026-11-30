# Image-to-3D generators for printable stylised human figurines (state as of 2026-11-30)

Scope: Tripo against commercial and open-source alternatives for our pipeline (approved GPT-Image "Pixar/chibi" render, then image-to-3D, then per-triangle filament colouring, then a paint_color 3MF for the Snapmaker U1, 120–150 mm figurines). Research date 2026-11-30. Items older than 2026 carry their date. "Vendor claim" means the number comes from the company selling the model and has not been independently verified. Reddit could not be searched: the search tool refuses reddit.com, so no Reddit thread URLs are recorded (see Gaps).

## Q1. What are the current top image-to-3D options and their latest versions?

### Takeaway
Late 2026 has four strong hosted generators: Tripo (H3.1 on the API, H3.5 Preview in Studio only, 2026-11-25), Hunyuan 3D 3.1 (Tencent, hosted, up to 8 input views), Rodin Gen-2.5 (Hyper3D, up to 10M faces, part splitting, local re-do) and Meshy 7/7.1 (alignment-focused). Microsoft's TRELLIS.2 (MIT, Dec 2025) is the strongest open model with a published comparison. Hunyuan3D's open line stopped at 2.1 (June 2025), and its licence excludes the EU, UK and South Korea. No independent benchmark covers the late-2026 commercial models on stylised human figures.

### Cited Findings

**Tripo (VAST)**
- H3.5 Preview was announced 2026-11-25 as an H-series model with triangle topology "up to 5 million faces". It ships in Tripo Studio with Check Printability and Auto Fix and sends directly to Bambu Studio and OrcaSlicer. Generation is free during the preview and export needs a paid plan. The same page says it is "too early to judge print quality independently" — [freshweights](https://freshweights.com/launch/tripo-h3-5-preview-high-fidelity-3d-generation-aimed-at-print-ready/)
- Tripo first showed H3.5 at Formnext Frankfurt on 2026-11-17, with the Polipop print agent. The claims there ("print-ready", major upgrade over H3.1 in fine detail and visual accuracy) are vendor claims with no metrics — [VoxelMatters](https://www.voxelmatters.com/tripo-ai-previews-its-h3-5-model-and-polipop-agent-for-3d-printing-at-formnext/); launch post: [Tripo on X](https://x.com/tripoai/status/2125605442772517083) ("True fidelity to reference images… Print-ready")
- Benchmark claim: H3.5 Preview placed first in 42.8% of 192 blind base-mesh cases. This was reported by a Chinese outlet (量子位) and surfaced in search results pointing at [todayforai](https://todayforai.com/en/story/story-369887fb-058). I did not open the page, so the claim is unverified and Tripo-associated.
- The China region still defaults to H3.1 until CN rolls out H3.5 / Rigging v3.0 — [tripo-studio-opencli release 0.2.0](https://github.com/tsist/tripo-studio-opencli/releases/tag/v0.2.0)
- **H3.5 is not in the public API docs as of today.** "Models & Versions" lists H3.1 `v3.1-20260211` (latest), H3.0 `v3.0-20250812`, H2.5 `v2.5-20250123`, plus low-poly P2 `P2-20260801` (50k tris / 25k quads) and P1 `P1-20260311` (20k faces) — [Tripo docs: models-and-versions](https://developers.tripo3d.ai/en/docs/models-and-versions)
- API image_to_model (H series) parameters — [Tripo docs: image-to-model](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard):
  - `face_limit`: v3.1 1,500,000 standard / 2,000,000 ultra; v3.0 1M / 2M; v2.5 500k; quad 150k; `smart_low_poly` 500–20k tris.
  - `geometry_quality`: `standard` or `detailed` (Ultra, v3.0+).
  - `texture_quality`: `fast`, `standard`, `detailed`, `extreme` (8K).
  - `texture_version` `v3.5-20260815` is the default texture model, with a `delight` flag (below).
  - `texture_alignment`: `original_image` (default) or `geometry`.
  - `orientation=align_image`.
  - `enable_image_autofix`: enhances low-quality inputs.
  - `model_seed` / `texture_seed`: "keep `model_seed` fixed and vary `texture_seed`" to re-texture the same geometry.
  - `generate_parts` requires `texture=false` and `pbr=false`; otherwise error 1004.
  - `export_orientation`: a wrongly oriented result can still report success.
- Other Tripo endpoints:
  - Mesh segmentation (`/en/docs/mesh-segment`), Smart Segmentation, Mesh Complete (`/en/docs/mesh-complete`), Retopology (`POST /v3/mesh/decimate`) and Smart UV — [Tripo docs intro](https://developers.tripo3d.ai/en/docs/introduction)
  - Image-to-Multiview (10 credits) and Edit Multiview (5 per image) — [Tripo developers home](https://developers.tripo3d.ai/)
- Open-source Tripo: TripoSG is a 1.5B rectified-flow shape model (VAE + model released 2025-03; TripoSG-scribble 2025-04). It outputs mesh only (GLB, no texture), needs ≥8 GB VRAM, and its repo is MIT — [TripoSG GitHub](https://github.com/VAST-AI-Research/TripoSG). An AMD PR (2026-10-17) fits it in 12 GB — [PR #70](https://github.com/VAST-AI-Research/TripoSG/pull/70)

**Hunyuan 3D (Tencent)**
- Open releases:
  - 2.0 (2025-01-21): shape plus a separate delight model — [HF tencent/Hunyuan3D-2](https://huggingface.co/tencent/Hunyuan3D-2)
  - 2.1 (2025-06-13): Shape 3.3B plus Paint 2B with PBR. Its own tables show it best against its baselines (shape ULIP-I 0.1395, Uni3D-I 0.3213; paint CLIP-FID 24.78) — [Hunyuan3D-2.1 GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1)
- Licence: "TENCENT HUNYUAN 3D 2.1 COMMUNITY LICENSE":
  - Territory is "worldwide… excluding the European Union, United Kingdom and South Korea".
  - Products above 1M monthly active users need a separate licence from Tencent.
  - Outputs may not be used to improve other AI models.
  - Tencent claims no rights in outputs.
  - [LICENSE](https://huggingface.co/tencent/Hunyuan3D-2.1/blob/main/LICENSE)
- Hosted only: 2.5 has no checkpoint, and the open branch has not moved since June 2025 — [supavoxel](https://supavoxel.com/models/hunyuan-3d-2-5) (third party; consistent with the official GitHub showing nothing after 2.1).
- 3.0, launched 2025-09-16: 1536³ geometric resolution, "3x precision", "lifelike facial contours" (vendor) — [Gizmochina](https://www.gizmochina.com/2025/09/17/tencent-hunyuan-3d-3-0-launched/), [Pandaily](https://pandaily.com/tencent-unveils-hunyuan-3d-3-0-ai-model-tripling-modeling-accuracy-with-free-access); system card: [PDF](https://zeqiang-lai.github.io/assets/pdf/Hunyuan3D_3_0_System_Card.pdf)
- **3.1, released 2026-01-16:**
  - Reference views raised from 4 to 8.
  - Available in HY 3D Studio 1.2 (CN, 1536³) and HY 3D Global, and through the Tencent Cloud API.
  - PartGen 1.5 is not available in Global or the API.
  - Global pricing: free tier 200 credits/month; Plus $19.90/month for 2,000 credits, which includes Smart Topology and multi-image.
  - [CGWorld 2026-02-02](https://cgworld.jp/flashnews/01-202602-TencentHY3D.html)
- Hunyuan3D-Omni (Sept 2025, open, tencent-hunyuan-community licence): built on 2.1, it adds control inputs (point cloud, voxel, bounding box, skeleton pose) — [arXiv 2509.21245](https://arxiv.org/abs/2509.21245v1), [HF](https://huggingface.co/tencent/Hunyuan3D-Omni/tree/main)
- Hunyuan3D-Part (2025-09-25): P3-SAM part segmentation plus X-Part part generation. A light model is on Hugging Face and the full version is in Studio — [HF](https://huggingface.co/tencent/Hunyuan3D-Part), [CGWorld](https://cgworld.jp/flashnews/01-202510-Hunyuan3D-Part.html)

**Microsoft TRELLIS.2**
- arXiv 2512.14692, submitted 2025-12-16.
- 4B parameters, 512³–1536³, single image in.
- PBR outputs: base colour, roughness, metallic, opacity.
- MIT licence; nvdiffrast/nvdiffrec carry their own NVIDIA licences.
- Linux only officially, ≥24 GB VRAM. H100 timings: about 3 s at 512³, 17 s at 1024³, 60 s at 1536³.
- [GitHub](https://github.com/microsoft/TRELLIS.2), [arXiv](https://arxiv.org/abs/2512.14692)
- Paper Table 2, the authors' own study (~40 participants, 100 AI-generated image prompts, uncurated):

  | Model | User preference |
  |---|---|
  | TRELLIS.2 | **66.5%** |
  | Hunyuan3D 2.1 | 13.3% |
  | Step1X-3D | 11.8% |
  | TRELLIS (v1) | 6.4% |

  Normal-map-only preference: TRELLIS.2 69.0% vs Direct3D-S2 12.2%, Hunyuan3D 2.1 7.51%, Hi3DGen 6.57%. CLIP 0.894 vs 0.869 for Hunyuan3D 2.1. Hunyuan3D 3.x and commercial models were not compared — [arXiv HTML](https://arxiv.org/html/2512.14692)
- The model card says it is "not aligned with human preferences (e.g., via RLHF)" — [HF model card](https://huggingface.co/microsoft/TRELLIS.2-4B/blob/main/README.md) (as summarised in [search results](https://huggingface.co/microsoft/trellis.2-4b))

**Rodin (Hyper3D / Deemos)**
- Changelog — [Hyper3D changelog](https://hyper3d.ai/changelog):
  - Gen-2.5 launched 2026-05-24 with Manual BANG to Parts, Part Refine (local detail enhancement) and batch of up to 10.
  - 2026-07-02 update adds 8K textures.
  - 2026-08-29: Voxel ControlNet plus AI segmentation.
  - 2026-09-13: "second-generation 3D-native texture architecture" and Partial Redo.
  - 2026-06-26: "Pack 3MF Download" for colour-quantised results.
  - 2026-11-23: artist-style low-poly.
- Five geometry levels; Extreme-High reaches "up to 10 million faces"; Medium is positioned for figurines.
- BANG splits a model into separate closed components, recursively.
- Local Editing re-does a selected region from a prompt; intelligent colour separation into N regions.
- Inputs are text, a single image or multi-view references; exports 3MF/STL/OBJ/FBX/GLB.
- Also in Bambu MakerWorld MakerLab.
- [3Dnatives 2026-09-10](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
- API: $0.40/generation on fal.ai and Krea (third-party resellers); official price not verified — [fal Rodin v2.5](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5/llms.txt), [Krea docs](https://www.krea.ai/docs/api-reference/3d/rodin-v25.md)
- Gen-2 (2025, legacy): triangle 2K–500K and quad 4K–50K — [Scenario help](https://help.scenario.com/en/articles/rodin-hyper3d-models-the-essentials/)

**Meshy**
- Meshy 7 went live 2026-08-10, pitched on image-3D "alignment". Vendor benchmark: 81.0% overall proportion, 79.7% spatial distribution, 59.8% surface detail.
- Early hands-on testing found hair strands merging and thin structures weak. Ultra Mode was single-view only at launch.
- [All3DP](https://all3dp.com/4/meshy-7-wants-to-put-an-end-to-five-legged-unicorns/), [PR Newswire](https://tools.prnewswire.com/en-us/live/20813/release/20260812EN24698)
- The API lists `meshy-7.1` as latest. Image-to-3D and multi-image-to-3D both cost 20 credits mesh-only, 30 with 2K/4K texture, 35 with 8K; "Ultra geometry" is +5 (7.1 only). `meshy-7` generation retires 2026-12-31 — [Meshy API pricing](https://docs.meshy.ai/api/pricing)

**Hitem3D / Hi3D (Math Magic; Sparc3D lineage)**
- Hitem3D v2.0 (Fabbaloo coverage dated 2026-01-05; PR push March 2026), per the vendor:
  - Integrated geometry-plus-texture generation, multi-view input (up to 4), 1536³ Pro tier.
  - A portrait reconstruction mode and a "de-light" step.
  - "Four-Color Print-Ready" output.
  - [Technode/PRNewswire](https://technode.global/prnasia/math-magic-unveils-hitem3d-v2-0-amid-growing-performance-comparisons-in-image-to-3d-ai/), [Fabbaloo](https://www.fabbaloo.com/?p=233609) (returned 403; details via search summary)
- Sparc3D (NeurIPS 2025, 1024³ sparse marching cubes) was open-sourced as **Hi3D V1.0 on 2026-10-23**. Training code is not included, and it requires third-party Hunyuan3D-2 code and weights — [Sparc3D page](https://lizhihao6.github.io/Sparc3D), [Technode](https://technode.global/prnasia/hi3d-v1-0-goes-open-source-the-first-production-validated-open-source-ai-3d-model/), [HF Hi3Dv1.0 mirror](https://huggingface.co/twist-turn/Hi3Dv1.0)

**Other open models (all 2025)**
- Step1X-3D (StepFun, 2025-05-13, Apache-2.0):
  - Geometry 1.3B plus texture 3.5B (SD-XL multi-view).
  - Geometry and texture together need 27–29 GB at about 152 s.
  - Geometry is "watertight TSDF".
  - Single image only; multi-view conditioning is unchecked on the roadmap.
  - [GitHub](https://github.com/stepfun-ai/Step1X-3D)
- Direct3D-S2 (DreamTech, 2025-05-30, MIT): mesh only (.obj), about 10 GB at 512 and about 24 GB at 1024; 512 is "not recommended"; has a `remove_interior` flag — [GitHub](https://github.com/DreamTechAI/Direct3D-S2)
- Hi3DGen (ICCV 2025, MIT, code 2025-04-10): normal-bridging geometry only, built on TRELLIS — [project](https://stable-x.github.io/Hi3DGen), [CVF](https://openaccess.thecvf.com/content/ICCV2025/html/Ye_Hi3DGen_High-fidelity_3D_Geometry_Generation_from_Images_via_Normal_Bridging_ICCV_2025_paper.html)
- Meta SAM 3D (2025-11-19, SAM License):
  - SAM 3D Objects takes image plus mask; its example exports a Gaussian splat PLY. — [GitHub](https://github.com/facebookresearch/sam-3d-objects)
  - SAM 3D Body recovers a parametric human body mesh (Momentum Human Rig) for pose and shape; it says nothing about clothing or hair, and its checkpoints are gated — [GitHub](https://github.com/facebookresearch/sam-3d-body)

**Leaderboards**
- 3D Arena (Hugging Face) snapshot of 2025-05-30, 123,243 votes (dated):
  - CSM Cube 1405 (splat) #1, TRELLIS-3DGS 1384.
  - Mesh models: TRELLIS 1306, Hunyuan3D-2 1298, Meshy 1243, Hi3DGen 1207.
  - Textured models carry a +144 Elo advantage over untextured ones.
  - Tripo is not in the top-15 table.
  - [3D Arena paper arXiv 2506.18787](https://arxiv.org/html/2506.18787)
- There is no reliable current (late-2026) image-to-3D Elo board.
  - Pixazo admits "100% editorial scoring" — [Pixazo](https://www.pixazo.ai/models/leaderboard/ai-3d-model-generation)
  - Arena.ai's 3D board ranks code models, not image-to-3D — [arena.ai](https://arena.ai/blog/introducing-the-arena-3d-leaderboard)

### Inferences
- For our hosted workflow, Tripo H3.5 (Studio) and Hunyuan 3D 3.1 Pro (8 views) are the two to A/B on the same approved render. Rodin Gen-2.5 is the third candidate, because Part Refine and Local Editing target exactly our face and hand defects.
- Tripo's API lagging Studio (H3.5 web-only) explains why our H3.5 runs go through the web account.
- For open weights, TRELLIS.2 (MIT) is the only one with a published head-to-head win. It is a commercially clean licence apart from the NVIDIA dependency question (see Q5).

### Gaps
- No independent (non-vendor) benchmark of H3.5, Hunyuan 3.1, Rodin Gen-2.5 or Meshy 7.1 on stylised humans exists that I could find.
- CLAY (Deemos, SIGGRAPH 2024, Rodin's ancestor) has no verified open-weights status. Unverified.
- Hunyuan 3.1's own face-count maximum and texture resolution come from third parties: Scenario says 1.5M faces and 3DAIStudio says 4K PBR — [Scenario](https://www.scenario.com/models/hunyuan-3d-31-pro-multiview), [3DAIStudio](https://www.3daistudio.com/Models/Hunyuan3D-3-1). Tencent's own figures are unverified.
- Rodin Gen-2.5 official API parameters (max images, material modes) could not be read. docs.hyper3d.ai only linked to `/en/api-specification/rodin-gen2-5`.

## Q2. Which accept multiple input views, and does it measurably help back-side accuracy and likeness?

### Takeaway
Most hosted tools now take multi-view input:

| Tool | Views accepted |
|---|---|
| Tripo | front/left/back/right, front required, ≥2 images |
| Hunyuan 3.1 | up to 8 |
| Hunyuan3D-2mv (open) | front/left/back/right |
| Meshy | multi-image on 6 and 7.1 |
| Rodin | optional extra views |
| Hitem3D | up to 4 |

TRELLIS.2, Step1X-3D, TripoSG and Direct3D-S2 are single-image. Every source that claims multi-view improves accuracy or faces is a vendor, and I found no quantitative evidence. The vendors themselves require that all views show the same object with consistent lighting, which is exactly what our re-posed ChatGPT side views break.

### Cited Findings
- **Tripo `multiview_to_model`:**
  - Views keyed `front`/`left`/`back`/`right`; the server reorders them to [front, left, back, right].
  - Front required; at least 2 images; others may be omitted.
  - "All images should show the same object. Use consistent lighting across views."
  - Can reuse a task_id from `image_to_multiview` / `edit_multiview`.
  - Same parameters as single image, including `delight`.
  - [Tripo docs: multiview-to-model](https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard)
- Tripo pricing: Image-to-3D and Multiview-to-3D cost the same (20 credits base, 30 textured); Image-to-Multiview costs 10 credits — [Tripo pricing](https://developers.tripo3d.ai/en/pricing), [Tripo developers](https://developers.tripo3d.ai/)
- Hunyuan 3D 3.1 Pro (fal): `input_image_url` (front) plus optional back/left/right, and in 3.1 only also top/bottom/left_front/right_front. Multi-view costs +$0.15 — [fal Hunyuan 3.1 Pro](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt)
- Tencent's stated rationale for going from 4 to 8 views is "reducing blind spots" (vendor) — [CGWorld](https://cgworld.jp/flashnews/01-202602-TencentHY3D.html)
- Hunyuan3D-2mv (open) takes front/left/back/right; front alone suffices — [HF Hunyuan3D-2mv](https://huggingface.co/tencent/Hunyuan3D-2mv), [ComfyUI docs](https://docs.comfy.org/tutorials/3d/hunyuan3d-2)
- Meshy help says multi-view (front/side/back) "gives the model more information, which can improve face proportions and hand geometry"; use it when a single-image result looks flat or off-angle (vendor) — [Meshy help](https://help.meshy.ai/en/articles/16102152-fix-character-pose-face-and-hand-issues-in-meshy)
- Meshy 7 Ultra Mode was single-view only at launch — [All3DP](https://all3dp.com/4/meshy-7-wants-to-put-an-end-to-five-legged-unicorns/)
- Single-image only:
  - TRELLIS.2 (multi-image not mentioned) — [GitHub](https://github.com/microsoft/TRELLIS.2)
  - Step1X-3D (multi-view conditioning planned) — [GitHub](https://github.com/stepfun-ai/Step1X-3D)
- Rodin feature blurb: "Optional additional views can provide more visual detail" — [Hyper3D changelog](https://hyper3d.ai/changelog)

### Inferences
- Our couple and group side views come back re-posed (internal finding). Feeding inconsistent views into any of these models violates their stated input contract and would likely fuse two poses. Use **front plus back only**, and only when the back is derived from the approved front with an identical pose.
- An alternative is Tripo's own `image_to_multiview` (10 credits) followed by `multiview_to_model` with task reuse. That keeps views internally consistent, but adds another generated image that the customer has not approved. Show those views at the approval gate.
- For **colour bleed onto the back** (e.g. a garment colour on the back of another garment): a real back view is the only input that tells the texturer what the back looks like. Single-image texturing must hallucinate it. A front-plus-back pair is the cheapest test.

### Gaps
- No independent quantitative study (user-study or metric) of multi-view vs single-view on likeness or back-side accuracy for any of these products was found.
- No public user reports (Reddit could not be searched) on Tripo multiview for characters.

## Q3. Which produce delit / albedo / PBR textures, and which open delighting models can fix existing Tripo textures?

### Takeaway
Tripo's API already has an explicit `delight` flag (texture model `v3.5-20260815`) on generation, multiview and the standalone texture task. This is the same "Remove Lighting" we use in Studio, and it can re-texture an existing model with a fixed seed. Hunyuan 2.1/3.1, TRELLIS.2, Rodin and Meshy all output PBR maps; Hunyuan3D-2 also ships an open image delight model. Open intrinsic models (Marigold-IID, RGB↔X, IntrinsicAnything) work on images, not UV atlases, and are mostly trained on indoor scenes or objects.

### Cited Findings
- **Tripo `delight`:**
  - "removes baked-in lighting from the reference image before texturing".
  - Only `v3.5-20260815` reads it.
  - Default `false` unless v3.5 is set explicitly, in which case it defaults to `true`.
  - The texture task also takes `texture_prompt.images` (front/left/back/right multi-angle), `part_names` for part-wise texturing after segmentation, `bake`, and `texture_alignment`.
  - [Tripo docs: texture](https://developers.tripo3d.ai/en/docs/models-texture)
- The same `delight` and `texture_version` are available directly on image_to_model and multiview_to_model — [Tripo docs: image-to-model](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard)
- Tripo texture task cost: Fast/Standard 10 credits, HD 20, 8K Ultra 30 — [Tripo pricing](https://developers.tripo3d.ai/en/pricing)
- Hunyuan3D-2 `hunyuan3d-delight-v2-0` (2025-01-21, about 4.31 GB) removes lighting from an input image before shape and texture. It runs locally or via ComfyUI wrappers, not HF hosted inference; it is under the Hunyuan community licence family — [HF folder](https://huggingface.co/tencent/Hunyuan3D-2/tree/main/hunyuan3d-delight-v2-0), [ComfyUI node](https://comfy.icu/node/DownloadAndLoadHy3DDelightModel)
- A third-party wrapper (EmbodiedGen) runs it as: crop to alpha bounds, white background, 50 steps, image guidance 1.5 — [EmbodiedGen delight_model.py](https://huggingface.co/spaces/HorizonRobotics/EmbodiedGen-Image-to-3D/blob/ddc47cd518d9190a0af5d6a4865387ad9f07db9a/embodied_gen/models/delight_model.py)
- Hunyuan3D-Paint-2.1 is a PBR texture model (metallic, subsurface claims) — [Hunyuan3D-2.1 GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1). Hunyuan 3.1 Pro `enable_pbr` adds metallic, roughness and normal textures (+$0.15) — [fal](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt)
- TRELLIS.2 outputs base colour, roughness, metallic and opacity — [GitHub](https://github.com/microsoft/TRELLIS.2). fal also offers `trellis-2/retexture` at $0.20 (512p) and $0.24 (≥1024p) — [search result: fal trellis-2 retexture](https://fal.ai/models/fal-ai/trellis-2/retexture/llms.txt)
- Hitem3D v2.0 claims a de-light step and integrated PBR (vendor) — [Technode](https://technode.global/prnasia/math-magic-unveils-hitem3d-v2-0-amid-growing-performance-comparisons-in-image-to-3d-ai/)
- **Marigold-IID:**
  - Appearance v1-1 outputs albedo, roughness and metallicity under the CreativeML OpenRAIL++-M licence.
  - Fine-tuned from SD2 on InteriorVerse; best at about 768 px long side.
  - The lighting variant outputs albedo, diffuse shading and a non-diffuse residual.
  - Paper arXiv 2505.09358 (May 2025).
  - [HF model card](https://huggingface.co/prs-eth/marigold-iid-appearance-v1-1)
- RGB↔X (SIGGRAPH 2024) outputs albedo, roughness, metallicity and lighting. It focuses on interior scenes, recommends ≥12 GB GPU, and has weights on HF. Licence not shown on the README — [GitHub](https://github.com/zheng95z/rgbx)
- IntrinsicAnything (2024) outputs albedo plus specular shading for masked foreground objects. Single-view code released 2024-05-31, multiview "coming soon". Licence not shown in README text — [GitHub](https://github.com/zju3dv/IntrinsicAnything)
- Careaga & Aksoy intrinsic (TOG 2023) is academic-use-only — [GitHub compphoto/Intrinsic](https://github.com/compphoto/Intrinsic)

### Inferences
- The cheapest fix for baked shadows is to re-texture the cached Tripo geometry with `delight=true`, `texture_version=v3.5-20260815`, a fixed `model_seed` and `texture_prompt.images` (front plus back of the approved art). That costs 10–20 credits and needs no regeneration. If colour bleeds onto the back, add a back view to `texture_prompt.images`.
- Pre-delighting the *approved render* (Hunyuan delight or Marigold-IID) before Tripo is possible. But our GPT-Image Pixar renders are already stylised with soft studio lighting, and an extra diffusion pass risks shifting colours and likeness the customer approved. Treat it as an experiment, not a default.
- Running image intrinsic models directly on a UV atlas is out of their training distribution (they expect photos and renders). The workable route is render views, delight, then re-project. That is more engineering than calling Tripo's own delight.
- For filament colouring, PBR roughness and metallic maps are irrelevant. Only an albedo or base-colour map free of shading matters, so "PBR" is useful to us only insofar as it implies a delit base colour.

### Gaps
- Whether Meshy and Rodin expose an explicit "remove lighting" switch in their APIs: unverified.
- No measured comparison of how well any delight option removes AO-style darkening in creases (our black-band problem).
- Licence texts of RGB↔X and IntrinsicAnything were not read; unverified.

## Q4. Hands, fingers, faces and likeness: what evidence exists, and what techniques do practitioners use?

### Takeaway
There is no benchmark that isolates hands or faces on stylised characters. The evidence is vendor guidance plus a few GitHub issues, and they agree:
- Hands and faces degrade when small, occluded, stylised or blurry in the input.
- Aggressive decimation or simplification erases fingers and facial features.
- Regenerating (seed variation) is often faster than repairing.

The tools that address this directly are local re-generation features: Rodin Part Refine, Local Editing / Partial Redo and 3D ControlNet; Hunyuan3D-Omni control inputs; and Tripo Mesh Complete / segmentation plus part-wise texture. The common practitioner route is to sculpt or swap the part.

### Cited Findings
- Meshy's own help article:
  - Stylised/anime/cartoon inputs "produce more artifacts on hands, faces, and thin features".
  - Keep hands and face "unobstructed and reasonably large in frame"; do not crop limbs.
  - Clean or reframe the reference via image-to-image first; use A-pose/T-pose Pose Control.
  - Results are non-deterministic, so regenerate.
  - [Meshy help](https://help.meshy.ai/en/articles/16102152-fix-character-pose-face-and-hand-issues-in-meshy)
- Tripo blog on hands and feet: if likeness is wrong, regenerate rather than repair a weak mesh. Use sculpt brushes (smooth, pinch, inflate) for small finger fixes, and swap in pre-built or remodelled hand parts for bad ones (vendor) — [Tripo blog](https://www.tripo3d.ai/blog/explore/ai-3d-model-generator-and-hands-feet-anatomy-common-errors)
- Hunyuan3D-2 issue #240 (2025-05-12) "How to avoid distortion of human faces when generating human model": still open, no workaround, a second user hit it 2025-10-14 — [GitHub #240](https://github.com/Tencent-Hunyuan/Hunyuan3D-2/issues/240)
- TRELLIS.2:
  - One user test (Mac port) found facial features "too smoothed", while silhouette and proportions held — [lilting.ch](https://lilting.ch/en/articles/trellis2-m1-max-hands-on)
  - fal's guide warns simplification below 0.8 "may collapse fine details like fingers, facial features" and that distorted meshes suggest perspective distortion in the input — [fal TRELLIS.2 prompt guide](https://fal.ai/learn/devs/trellis-2-image-to-3d-prompt-guide)
- Meshy 7 hands-on: thin structures weak, hair strands merging — [All3DP](https://all3dp.com/4/meshy-7-wants-to-put-an-end-to-five-legged-unicorns/)
- Rodin Gen-2.5 (vendor):
  - "Part Refine for local detail enhancement" and Partial Redo — [changelog](https://hyper3d.ai/changelog)
  - Local Editing modifies a selected region by prompt while the rest stays unchanged.
  - BANG recursively splits body, head and accessories, and each part can be refined further.
  - 3D ControlNet constrains proportions via bbox, voxel or point cloud.
  - [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
- Hunyuan3D-Omni conditions generation on a skeleton pose, point cloud, voxel or bbox in addition to the image — [arXiv 2509.21245](https://arxiv.org/html/2509.21245v1)
- Hunyuan 3.0 claims "lifelike facial contours and natural poses" (vendor) — [Notebookcheck](https://www.notebookcheck.net/Tencent-s-new-Hunyuan-3D-3-0-brings-realistic-AI-model-generation-to-developers-and-creators.1116964.0.html)
- Hitem3D v2.0 has a dedicated "portrait reconstruction mode" (vendor) — [Technode](https://technode.global/prnasia/math-magic-unveils-hitem3d-v2-0-amid-growing-performance-comparisons-in-image-to-3d-ai/)
- Tripo `enable_image_autofix` enhances low-quality inputs, and `model_seed` lets us pin or vary geometry — [Tripo docs](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard)
- Tripo Mesh Complete (50 credits default / 30 Quick Cap) and Segmentation (40) exist as endpoints — [Tripo pricing](https://developers.tripo3d.ai/en/pricing)
- Research on hand repair: "3D Hand Mesh-Guided AI-Generated Malformed Hand Refinement" (arXiv 2506.12680) fixes hands in 2D images, i.e. before 3D — [arXiv](https://arxiv.org/html/2506.12680v2)
- Splitting a figurine and refining or printing the head separately is described in vendor and print guides; I found no controlled test — [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/), [All3DP Hi3DS Split](https://all3dp.com/4/we-used-hi3ds-split-to-print-beta-to-turn-an-ai-model-into-printable-parts-heres-how-it-went/)

### Inferences
- **Fix hands in 2D before 3D.** The approved render is the only input, and every generator copies what it is given. Correct finger count and separation, show open unoccluded palms, make hands larger in frame, and remove bindis, moles and wisps. This is consistent with our internal rules.
- **"Generate head separately at higher resolution, then merge":** crop the approved render to head and shoulders and run image-to-3D on the crop. A 20 mm head then gets the generator's full voxel budget (1536³ or 1.5–5M faces) instead of perhaps 15% of it. Then align and boolean-union it onto the full-body mesh. I found no published practitioner write-up of this exact workflow (gap). But it follows directly from fixed-resolution latents, and Rodin's BANG plus Part Refine is a productised version of the same idea.
- **Crumpled cheek bands and face drift** are most likely to respond to a seed sweep (`model_seed`) plus `geometry_quality=detailed`, or to a model with a local-redo feature (Rodin Partial Redo). That matches our internal finding that smoothing cannot fix them.
- **Truncated or cropped art:** Tripo Mesh Complete exists but is unproven for characters. Outpainting the art to a full figure (and re-approving it) before 3D is the safer route. This matches our internal note that Tripo cannot rebuild what the art cuts off.

### Gaps
- No benchmark, user study or GitHub issue compares finger-count accuracy or facial likeness across Tripo, Hunyuan, Rodin, Meshy and TRELLIS.2.
- No public practitioner write-up of head-crop generation merged back onto the body.
- Reddit threads (r/StableDiffusion, r/3Dprinting, r/PrintedMinis) could not be searched: reddit.com is blocked for the search tool, and the Reddit MCP has no search function.

## Q5. What runs locally on a single consumer NVIDIA GPU, and what does a model cost via API versus Tripo credits?

### Takeaway
Officially, only the shape stages fit in 8–12 GB (TripoSG ≥8 GB; Hunyuan3D-2 shape about 6 GB, or 5 GB for 2mini; Hunyuan3D-2.1 shape about 10 GB; Direct3D-S2 at 512 about 10 GB). Textured pipelines need 21–29 GB (Hunyuan3D-2.1 paint, Step1X-3D), and TRELLIS.2 officially needs ≥24 GB on Linux. Community patches from Sept–Nov 2026 run TRELLIS.2 at 1024 on 16 GB cards and cut peak memory to about 7 GB on a 12 GB 4070 Ti. Per-model API costs all sit between $0.25 and $1.20; Tripo is $0.30 base textured at $0.01/credit, plus add-ons.

### Cited Findings

**Local VRAM**

| Model | Stated VRAM / runtime | Source |
|---|---|---|
| Hunyuan3D-2.1 | shape ~10 GB, texture ~21 GB, both ~29 GB | [GitHub](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) |
| Hunyuan3D-2 | 2mini 5 GB; standard shape 6 GB; shape + texture 12 GB | [ComfyUI docs](https://docs.comfy.org/tutorials/3d/hunyuan3d-2) |
| TRELLIS.2 | ≥24 GB, Linux only (verified on A100/H100) | [GitHub](https://github.com/microsoft/TRELLIS.2) |
| TripoSG | ≥8 GB | [GitHub](https://github.com/VAST-AI-Research/TripoSG) |
| Step1X-3D | 27–29 GB geometry + texture, ~152 s | [GitHub](https://github.com/stepfun-ai/Step1X-3D) |
| Direct3D-S2 | ~10 GB at 512, ~24 GB at 1024 | [GitHub](https://github.com/DreamTechAI/Direct3D-S2) |
| RGB↔X | ≥12 GB recommended | [GitHub](https://github.com/zheng95z/rgbx) |

- TRELLIS.2 issue #188 "OOM on smaller GPUs" (2026-09-07):
  - Peak about 21 GB after shape decode. Freeing sampling tensors before `fill_holes()` drops it to about 11 GB.
  - Tiled decoder stages ran 1536_cascade on an RTX 5070 Ti 16 GB (2026-10-14).
  - Repeatable 1024 generation on an RTX 5060 Ti 16 GB (2026-11-30).
  - RTX 4070 Ti 12 GB: peak finishing and baking memory cut from 23.98 GiB to 7.28 GiB with patches (PR #211, 2026-11-28; not yet merged upstream as of the thread).
  - [GitHub #188](https://github.com/microsoft/TRELLIS.2/issues/188)
- Windows/Blackwell support PR for TRELLIS.2 (2026-08-21) — [PR #185](https://github.com/microsoft/TRELLIS.2/pull/185)
- TRELLIS.2 commercial use and NVIDIA dependencies (nvdiffrast/nvdiffrec) are discussed in issue #22 (2025-12-18, 11 comments) — [GitHub #22](https://github.com/microsoft/TRELLIS.2/issues/22)

**API cost per model**

| Service | Cost | Source |
|---|---|---|
| Tripo image or multiview to 3D | 20 credits untextured, 30 textured | [Tripo pricing](https://developers.tripo3d.ai/en/pricing) |
| Tripo add-ons | HD texture +10, 8K texture +20, HD geometry +20, quad +5, smart low-poly +10, generate parts +20 | [Tripo pricing](https://developers.tripo3d.ai/en/pricing) |
| Tripo other tasks | segmentation 40, mesh completion 50/30, texture task 10–30, retopology 10–40 | [Tripo pricing](https://developers.tripo3d.ai/en/pricing) |
| Tripo credit price | 1 credit = $0.01, pay-as-you-go | [Tripo pricing](https://developers.tripo3d.ai/en/pricing) |
| Tripo H3.5 | no API price listed; free to generate in Studio during preview, export on paid plan | [Tripo pricing](https://developers.tripo3d.ai/en/pricing), [freshweights](https://freshweights.com/launch/tripo-h3-5-preview-high-fidelity-3d-generation-aimed-at-print-ready/) |
| Hunyuan 3D 3.1 Pro (fal) | $0.375 + $0.15 each for PBR, multi-view, custom face count (max $0.825); face_count 40k–1.5M, default 500k | [fal](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt) |
| TRELLIS.2 (fal) | $0.25 / $0.30 / $0.35 at 512 / 1024 / 1536; texture up to 4096; decimation 5k–2M | [fal](https://fal.ai/models/fal-ai/trellis-2/llms.txt) |
| Rodin Gen-2.5 (fal / Krea) | $0.40 | [fal](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5/llms.txt) |
| Meshy 7.1 / 6 (official) | 30 credits textured (4K), 35 (8K); USD per credit not on the page | [Meshy pricing](https://docs.meshy.ai/api/pricing) |
| Meshy 6 multi-image (fal) | $0.80 untextured / $1.20 textured | [fal Meshy 6](https://fal.ai/models/fal-ai/meshy/v6/multi-image-to-3d/llms.txt) |
| HY 3D Global subscription | free 200 credits/month; Plus $19.90 for 2,000 credits | [CGWorld](https://cgworld.jp/flashnews/01-202602-TencentHY3D.html) |

### Inferences
- Our H3.5 runs at about 60 credits (internal observation) work out to about $0.60 at API rates. Even with every add-on, no API above exceeds about $1.20 per model, so **the generation step is not cost-limited; time and defect rate are**. A sweep of 3–4 generators or seeds per approved render costs about $2–3.
- Hunyuan3D-2.1 is open but not "free" for every business. Check that our place of business is inside the licence Territory and that we stay under the 1M-MAU threshold before using its weights or delight model commercially. TRELLIS.2 (MIT) avoids the territory question.
- On a 12–16 GB consumer card the realistic local set is: TripoSG and Direct3D-S2 shape, Hunyuan3D-2/2mini/2mv shape (+ texture at 12 GB), Hunyuan3D-2.1 shape only, and TRELLIS.2 with the community low-VRAM patches. Full 2.1 PBR paint and Step1X texture need a 24–32 GB card or cloud.

### Gaps
- Our own GPU model and VRAM are not recorded in these notes, so a fit for our machine is not stated.
- Official Rodin and Hyper3D credit prices and Meshy USD-per-credit could not be read (only reseller prices).
- Exact Tripo credit costs for H3.5 via API are not published.

## Q6. Known 3D-printing issues with these outputs: watertightness, thin parts, self-intersections, floaters

### Takeaway
Output quality for printing differs by architecture:
- **SDF/TSDF-based shape models** (Hunyuan3D-2, Step1X-3D) tend to produce closed meshes.
- **TRELLIS.2's O-Voxel** deliberately supports open, non-manifold surfaces, and users report duplicate inner walls and holes when its remesh step is disabled.

Vendors now bolt on print tooling: Tripo Studio Check Printability / Auto Fix, Rodin BANG closed parts and 3MF colour packs, Meshy print checks. All of these are vendor features with no independent defect-rate data except one self-published census.

### Cited Findings
- A self-published `3dqa` census (GitHub user topoheal, 2026-08-04) ran 2,307 exports from 23 generators in the 3D Arena dataset, checking watertightness, manifold edges, inverted normals and floating debris. Self-reported results:
  - Hunyuan3D-2: 0% defects across 101 assets.
  - Hunyuan3D-2.1: 2.0% non-watertight.
  - Per-generator rates for Tripo, Meshy, Rodin and TRELLIS were not on the page.
  - [GitHub issue #370](https://github.com/Tencent-Hunyuan/Hunyuan3D-2/issues/370)
  - Related repo is `alza123123/3dqa-benchmark` per a [tech-artists.org post](https://www.tech-artists.org/t/an-ai-generated-boat-that-fails-qa-and-the-fix-that-refused-to-run/18499); there a hole-fill on an AI mesh was reverted because it would add 336 non-manifold edges.
- TRELLIS.2's O-Voxel is designed to represent "open, non-manifold, and fully enclosed surfaces" — [arXiv 2512.14692](https://arxiv.org/abs/2512.14692)
- TRELLIS.2 known issues:
  - "duplicate inner mesh walls" in most generations (open, 2026-03-22), with Blender cleanup scripts. The connectivity method fails when the inner shell is fused through holes; ray-visibility deletion works but is slow — [GitHub #140](https://github.com/microsoft/TRELLIS.2/issues/140)
  - "Broken Geometry with Holes or Artifacts if disabling remeshing" (2026-02-04) — [GitHub #105](https://github.com/microsoft/TRELLIS.2/issues/105)
  - Scattered surface holes on non-CUDA platforms (2026-06-11) — [GitHub #169](https://github.com/microsoft/TRELLIS.2/issues/169)
- fal's TRELLIS.2 `remesh` (default true) "suits… 3D printing"; `remesh_band` higher means smoother with loss of detail — [fal](https://fal.ai/models/fal-ai/trellis-2/llms.txt)
- Step1X-3D geometry is "watertight TSDF" — [GitHub](https://github.com/stepfun-ai/Step1X-3D). Direct3D-S2 has a `remove_interior` option and makes no watertight guarantee — [GitHub](https://github.com/DreamTechAI/Direct3D-S2)
- Vendor print tooling:
  - Tripo H3.5: Check Printability plus Auto Fix — [freshweights](https://freshweights.com/launch/tripo-h3-5-preview-high-fidelity-3d-generation-aimed-at-print-ready/)
  - Rodin BANG makes "separate, closed components", plus intelligent colour separation and 3MF export — [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
  - Hitem3D claims fewer non-manifold edges and flipped normals from integrated generation — [Technode](https://technode.global/prnasia/math-magic-unveils-hitem3d-v2-0-amid-growing-performance-comparisons-in-image-to-3d-ai/)
  - Meshy claims watertight colour-split figurines via its agent (vendor) — [Meshy blog](https://www.meshy.ai/blog/best-ai-tools-for-3d-printing)
- Thin parts (fingers, hair tips, accessories) vanish below printer minimum thickness when figurines are scaled down; thicken them or print larger — [Tripo blog](https://www.tripo3d.ai/blog/ai-3d-printed-figurines), [Tripo hands blog](https://www.tripo3d.ai/blog/explore/ai-3d-model-generator-and-hands-feet-anatomy-common-errors)
- Tripo `export_orientation`: a wrongly oriented result can still return `status: success` — [Tripo docs](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard)
- A third-party comparison calls Rodin "the most repair-heavy for print" and Tripo watertight but "soft on very fine surface detail" (unclear independence) — [Makerful](https://www.makerful.ai/articles/ai-3d-model-generators-compared)

### Inferences
- Whatever generator we choose, keep our existing weld, open-edge count, body count and `verify_3mf.py` gate. Add an inner-shell check (ray-visibility from outside) if TRELLIS.2 is adopted, because it routinely emits buried duplicate walls that a body count alone may miss when they are fused through holes.
- For paint_color, the multi-million-face outputs (H3.5 up to 5M, Rodin up to 10M) help colour boundaries but slow our per-triangle colouring. Pick the face budget at generation (Tripo `face_limit`, Hunyuan `face_count`) rather than decimating afterwards, since decimation is what collapses fingers and facial features.

### Gaps
- No independent per-generator defect rates for Tripo H3.x, Rodin Gen-2.5, Meshy 7 or TRELLIS.2 were readable. The 3dqa raw reports were not fetched.
- No data on self-intersection rates for any generator.

## Q7. Recommendation for our problems: which generator(s), how to feed them, which settings

### Takeaway
Keep Tripo as the primary engine (H3.5 in Studio for geometry; API H3.1 + texture v3.5 for scripted re-texturing), but change how it is fed:
- Fix hands, dots and wisps in 2D.
- Feed front plus back only when the back is pose-locked.
- Re-texture cached geometry with `delight=true` and multi-view `texture_prompt.images`.
- Pin `model_seed` once a good shape is found.

Add a cheap second opinion per job: Hunyuan 3.1 Pro on fal ($0.375–$0.825), with 8-view support. Use Rodin Gen-2.5 (Part Refine / Partial Redo) when only the face or hands fail. Evaluate TRELLIS.2 locally or via fal ($0.30) as an open fallback.

### Cited Findings
- Tripo levers available today:
  - `model_seed`, `texture_seed`, `geometry_quality=detailed`, `texture_quality=detailed|extreme`, `delight`, `texture_alignment=original_image`, `face_limit` ≤1.5M (v3.1) — [Tripo image-to-model](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard)
  - multiview front/left/back/right with consistent lighting — [Tripo multiview](https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard)
  - texture task with `texture_prompt.images` and `part_names` — [Tripo texture](https://developers.tripo3d.ai/en/docs/models-texture)
- Hunyuan 3.1 Pro: up to 8 views, PBR add-on, face_count up to 1.5M — [fal](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt)
- Rodin Gen-2.5: Part Refine, Partial Redo / Local Editing, BANG, up to 10M faces, 3MF colour pack — [changelog](https://hyper3d.ai/changelog), [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
- TRELLIS.2: MIT, top user-preference result in its own paper (66.5% vs Hunyuan3D 2.1 13.3%) — [arXiv HTML](https://arxiv.org/html/2512.14692)
- Input prep guidance (vendor): full figure uncropped, hands and face large and unobstructed, front-facing, clean background — [Meshy help](https://help.meshy.ai/en/articles/16102152-fix-character-pose-face-and-hand-issues-in-meshy)

### Inferences (mapped to our defects)

| Defect | Suggested remedy |
|---|---|
| Likeness or face drift | Seed sweep (`model_seed`) with `geometry_quality=detailed`. Head-crop generation merged onto the body. Rodin Part Refine on the head as a fallback. |
| Wrong or twisted fingers | Fix in the 2D art first (count, separation, size). Never decimate below the generator's native face budget. Rodin Partial Redo, or our own add-a-finger repair. |
| Wisps, bindis, moles sculpted as bumps | Remove in 2D before 3D (no generator setting found to suppress them). |
| Crumpled cheek bands | Regenerate with a different seed or at higher geometry quality. No published fix exists. |
| Baked lighting and shadows | Tripo texture task with `delight=true`, texture v3.5, fixed geometry. Alternatively Hunyuan 3.1 PBR base colour. |
| Garment colour bleeding onto the back | Supply a pose-locked back view (`texture_prompt.images.back` or multiview input), with `texture_alignment=original_image`. |
| Couples and groups re-posed in side views | Do not feed generated side views. Front-only, or front + back derived with a pose lock. Tripo `image_to_multiview` views must be re-approved if used. |
| Truncated or cropped art | Outpaint and re-approve the full figure in 2D. Tripo Mesh Complete is unproven here. |

### Gaps
- None of these remedies has an independent measured success rate. All need an in-house A/B on 2–3 recent approved renders: Tripo H3.5 vs Hunyuan 3.1 Pro (front-only vs front+back) vs TRELLIS.2 1536, scored on our own face close-up, finger count and open-edge checks.
