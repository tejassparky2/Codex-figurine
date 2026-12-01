# Upstream generation: getting AI figurine models that colour cleanly (flat albedo, part-separated meshes)

Research date: 2026-12-01. Scope: fix colouring at generation time (settings, models, art prep) instead of cleaning texture colours afterwards. Owner context: Windows 11, RTX 3050 Laptop 4 GB VRAM, 16 GB RAM; Tripo API key returns 403 (Studio web only); any credit spend needs owner approval. Several vendor pages (tripo3d.ai/pricing, tripo3d.ai/help, tripo3d.ai blog) returned HTTP 403 to the fetcher, so some Tripo Studio web prices come from the repo's own measured notes or from search snippets; those are marked.

## 1. Tripo (Studio web and API, 2025-2026): de-lighting, texture quality, PBR, H3.1 vs H3.5, Smart Low Poly, segmentation, re-texture, parts — and what each costs

### Takeaway
Tripo now has a documented, first-class de-lighting switch: `delight` on the v3.5 texture model (API) and "Remove Lighting" in the Studio Texture tool (owner-measured 20 credits, 4K, gives flat colours). Part-separated output exists in two forms — `generate_parts` at generation time (forces an untextured, non-PBR model) and post-hoc mesh segmentation (named parts, ~40 credits on web) that can be chained to per-part re-texturing via `part_names` and to part completion. The single best upstream lever is: generate once, then re-texture the same geometry with Remove Lighting / `delight=true`, `pbr=false`, `texture_alignment=original_image` from a flat-colour reference.

### Cited Findings
**De-lighting / re-texture**
- Tripo's re-texture endpoint is `POST https://openapi.tripo3d.com/v3/models/texture`; input is a `task_id`, `file_token`, or URL to GLB/GLTF/FBX/OBJ/STL (max 150 MB). — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- `delight` is documented verbatim as: "Removes baked-in lighting from the reference image before texturing. Set `false` to keep the original shading." Default is `false` when `model` is omitted or v3.0; when `v3.5-20260815` is set explicitly and `delight` is omitted it defaults to `true`. Only `v3.5-20260815` and `v3.0-20250812` are accepted (v3.0 runs as v3.5); `v2.5-20250123` returns HTTP 400. — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- Note: the doc says de-lighting acts on the *reference image* before texturing (i.e. it is an image de-light step, not a UV-space albedo solve). — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- Other re-texture parameters: `texture_quality` = `fast` | `standard` (default) | `detailed` | `extreme` (8K); `fast` costs the same as `standard` and requires v3.5; `pbr` default `true`; `texture_alignment` = `original_image` (match input-image colours, default) or `geometry`; `bake` default `true` ("Bakes advanced material effects into base textures"); `texture_seed`; `texture_prompt` takes one of `text` (+ optional `style_image`), `image`, or `images` (multi-view front/left/back/right, `front` required, ≥2 views). Docs "strongly recommend" re-supplying the reference image when texturing from an existing `task_id`. — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- `part_names`: "List of part names from a previous mesh segmentation task. If omitted, all parts are textured." — i.e. per-part re-texturing after segmentation is supported. — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- No per-quality credit price is given on the texture page; it only says `extreme` costs more than `detailed`; an example response shows `credits_consumed: 100.00` without stating settings. No "flat"/"cartoon" colour style option exists; style is only via `texture_prompt` text + `style_image`. — [Tripo developer docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- Studio web (repo-verified, 2026-11-18 garland job): model workspace -> left "Texture" tool has multi-view reference slots and a "Remove Lighting" switch, 4K, **20 credits**; re-texturing the same geometry from edited art gave flat colours (maroon L 16–20 vs red L 46–48) and far fewer patches; highlights vanish too (shine dots must be added back). — local memory `C:\Users\tejas\.claude\projects\C--Users-tejas-Documents-figurines\memory\retexture-delight-paintcolor.md` (owner/agent measurement, not a vendor page)
- A third-party H3.1 review lists "Remove Lighting" among H3.1 generation controls. — [3DPrinting.com Tripo H3.1 review](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/) (seen only as a search snippet)

**Generation parameters (H3.1 API)**
- H3.1 model id `v3.1-20260211`; `v3.0-20250812` still available; `v2.5-20250123` retired. Parameters: `geometry_quality` standard|detailed ("Ultra"), `face_limit` up to 1.5 M (2 M with detailed), `quad` (FBX), `smart_low_poly` (500–20,000 faces), `generate_parts` ("Requires texture=false and pbr=false"), `model_seed`, `texture` (default true), `pbr` (default true; forces texture true), `texture_quality` standard|detailed|extreme(8K)|fast, `texture_version` (v3.5-20260815 default for v3.x), `texture_seed`, `delight` (v3.5 texture only), `auto_size`, `export_uv`, `export_orientation`. — [Tripo developers: H3.1 model page](https://developers.tripo3d.com/en/models/v3-1)
- H3.1 API pricing (in ¥ per task): Image-to-3D ¥1.40 no texture / ¥2.10 standard texture / ¥2.80 detailed texture / ¥3.50 8K texture; Multiview-to-3D same; add-ons: detailed geometry +¥1.40, quad +¥0.35, smart low-poly +¥0.70, generate in parts +¥1.40. Speed ~40 s untextured, ~120 s textured. — [Tripo developers: H3.1 model page](https://developers.tripo3d.com/en/models/v3-1)
- Credit equivalents conflict across sources: one aggregator says smart low-poly +20 and generate_parts +40 credits; a summary of Tripo's own H3.1 page says +10 and +20; Tripo's credit help page (search snippet only, page 403) says Smart Lowpoly +20, Generate in Parts +30, and a separate segmentation step 40 credits. — [3D AI Studio Tripo API docs](https://www.3daistudio.com/Platform/API/Documentation/3d-generation/tripo); [Tripo H3.1 dev page](https://developers.tripo3d.com/en/models/v3-1); [Tripo help: How do credits work](https://www.tripo3d.ai/help/credit/how-do-credits-work) (snippet; fetch returned 403)
- Tripo P1 model does NOT support `smart_low_poly` or `generate_parts`. — [Tripo developers: P1](https://developers.tripo3d.com/en/models/p1) (via search summary)

**H3.1 vs H3.5**
- Tripo previewed H3.5 at Formnext (Nov 17, 2026), claiming better fine geometric detail and "print-ready" output; coverage calls it a preview with no public specs/pricing. — [3DPrinting.com: Tripo previews H3.5 at Formnext](https://3dprinting.com/news/tripo-ai-previews-h3-5-print-ready-model-and-polipop-print-agent-at-formnext/)
- On the owner's Studio web account (2026-11-25): "H3.5 Preview" costs **60 credits vs 55 for H3.1**, default 5 M polycount, ~140 MB GLB with 4K texture, 20–75+ min runtime; one run silently failed and was refunded. Cap bust: much better sculpt (shaped eyes/irises, separate teeth, 0 open edges); army/doctor couple: added fine wrinkly fabric noise and softer eyes. — local memory `C:\Users\tejas\.claude\projects\C--Users-tejas-Documents-figurines\memory\tripo-h35-preview.md`
- The H3.1 API page does not list an H3.5 geometry model; "v3.5-20260815" appears only as a texture model version. — [Tripo developers: H3.1 model page](https://developers.tripo3d.com/en/models/v3-1)

**Segmentation, part completion**
- Tripo Smart Segment (ComfyUI node over the Tripo API) "Splits a 3D model into semantically meaningful parts and gives each part a name"; inputs `granularity` coarse|medium|fine, optional text `hint` naming parts; outputs segmented GLB, `part_names`, a mask image, and a segment task id that chains to Complete Mesh Parts, Retopology, Texture model and Convert. GLB input only (quad FBX must be converted first). Price badges ~0.85 USD (image mode) / ~0.55 USD (model mode). — [ComfyUI docs: TripoSmartSegmentNode](https://docs.comfy.org/built-in-nodes/TripoSmartSegmentNode)
- Mesh completion takes a segmentation task id, fills the segmented parts and repairs missing areas; modes `ai_completion` (default) and `quick_cap`. — [Alibaba Cloud Model Studio: Tripo Mesh Completion](https://help.aliyun.com/en/model-studio/tripo-mesh-completion-api-reference)
- **Task-record retention:** ComfyUI's Tripo node docs state Tripo keeps task records for 7 days, effective December 1, 2026; afterwards a task id cannot be resolved for chaining (re-import the downloaded model instead). — [ComfyUI docs: TripoSmartSegmentNode](https://docs.comfy.org/built-in-nodes/TripoSmartSegmentNode); [ComfyUI docs: TripoMeshCompleteNode](https://docs.comfy.org/built-in-nodes/TripoMeshCompleteNode)
- Repo CLAUDE.md (2026-11-30) records that `/v3/mesh/segment` takes `model` = `v1.0-20250506` (geometric, default) or `v2.0-20260430` (beta, semantic, `segmentation_granularity`, optional `ref_image`). — `C:\Users\tejas\Documents\figurines\CLAUDE.md` (local)

### Inferences
- `generate_parts` gives part-separated geometry but no texture (it requires `texture=false, pbr=false`), so for a figurine it is only useful if colour is assigned per part (block colour) or by a follow-up `texture` call with `part_names`. Segment-then-retexture is the more practical route because it keeps the original sculpt.
- Because the API `delight` de-lights the *reference image*, the cleanest upstream input is a reference that is already flat-lit (see §4); de-lighting then has little to remove and cannot invent colours.
- `pbr=false` + `bake=true` should give a single base-colour map, which is what a palette quantiser wants; PBR splits colour into albedo/roughness/metal and the pipeline only reads base colour anyway. (Inferred from parameter descriptions; not tested.)
- `texture_alignment=original_image` should keep colours matched to the approved art, which matters for palette fidelity; `geometry` may drift colours to fit the mesh. (Inferred.)
- If the 7-day retention applies to Studio-web tasks too, re-texturing or segmenting a cached model older than a week will need re-upload of the GLB (a new task, possibly new cost); the pipeline's `<n>_tasks.json` ids become stale for chaining. Unverified for Studio web.
- Approximate API credit mapping, assuming ¥0.07 per credit (the ratio that makes the "+10 smart low-poly / +20 parts" summary match ¥0.70 / ¥1.40): image-to-3D 20 untextured / 30 standard / 40 detailed / 50 8K; parts +20; detailed geometry +20. This is an inference, not a vendor statement; the web Studio prices differ (55/60 credits).

### Gaps
- Exact Studio-web credit costs for Generate in Parts, segmentation and part completion could not be fetched (tripo3d.ai/pricing and /help returned 403). The repo's `figurine-blockcolor` skill and the help-page snippet both say segmentation ≈ 40 credits.
- No vendor source found for a "style" option (cartoon/flat) in Tripo generation; Studio-web "stylize" features were not documented in fetched pages.
- Whether H3.5 Preview's texture differs from H3.1 + v3.5 texture (i.e. de-lit by default) is not documented.
- Whether the 7-day retention also applies to Studio-web workspaces is unknown.

## 2. Other generators with part-aware output: open-source vs paid, runnable on a 4 GB laptop, and quality on stylised characters

### Takeaway
Part-aware output exists in three paid cloud products (Rodin Gen-2/2.5 BANG with colour-region separation and 3MF export; Meshy-6+ Multi-Color Print and Auto Split; Hunyuan3D Studio full X-Part) and several open models (Hunyuan3D-Part P3-SAM/X-Part light, PartCrafter, OmniPart). None of the open generators is documented to run on 4 GB VRAM; the smallest documented requirement is PartCrafter at 8 GB. For this owner, the realistic part-aware options are cloud (Tripo segmentation, Meshy, Rodin) or a rented GPU.

### Cited Findings
**Hunyuan3D (Tencent)**
- Hunyuan3D-Part = P3-SAM (native 3D part segmentation: semantic features, part masks, bounding boxes; promptable; trained on 3.7 M meshes; PointTransformerV3 backbone) + X-Part (generates complete parts). P3-SAM accepts any mesh; X-Part is recommended for scanned or AI-generated meshes (e.g. from Hunyuan3D 2.5/3.0). "The current release is a light version of X-Part"; the full version is only on Hunyuan3D Studio. Papers Sep 8 and Sep 10, 2025. — [Hugging Face: tencent/Hunyuan3D-Part](https://huggingface.co/tencent/Hunyuan3D-Part); [P3-SAM arXiv 2509.06784](https://arxiv.org/html/2509.06784v4)
- Released under a custom (community) licence; check before commercial use. — [CGWorld news, Oct 2025](https://cgworld.jp/flashnews/01-202510-Hunyuan3D-Part.html)
- Hunyuan3D 2.1 (released June 13, 2025, fully open with training code): "10 GB VRAM for shape generation" and "21GB for texture generation" (~29 GB together); PBR paint pipeline replaces the RGB texture model. — [GitHub: Tencent-Hunyuan/Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1)
- Hunyuan3D 2.0 (Jan 21, 2025) ships three components: Hunyuan3D-DiT-v2-0, Hunyuan3D-Paint-v2-0, Hunyuan3D-Delight-v2-0; licence "tencent-hunyuan-community". — [Hugging Face: tencent/Hunyuan3D-2](https://huggingface.co/tencent/Hunyuan3D-2)
- Official README: 6 GB VRAM for shape, 16 GB for shape+texture; the community fork Hunyuan3D-2GP (MMGP offloading) claims shape generation on 4–6 GB, texture still 8–16 GB. — [GitHub: Tencent/Hunyuan3D-2](https://github.com/Tencent/Hunyuan3D-2); [Codersera Windows guide](https://codersera.com/blog/set-up-hunyuan3d-2-on-windows-a-step-by-step-guide/amp/) (third-party)
- No confirmation found that Hunyuan3D 3.0/3.1 weights are open; 3.1 is available as a hosted model (e.g. Replicate). — [Scenario: Hunyuan 3D essentials](https://help.scenario.com/articles/5967392966-hunyuan-3d-models-the-essentials); [Replicate: tencent/hunyuan-3d-3.1](https://replicate.com/tencent/hunyuan-3d-3.1)

**Rodin (Hyper3D / Deemos)**
- BANG (built into Rodin Gen-2) does recursive part decomposition: splits a model into separate, closed components (e.g. body, head, accessories) that can be split again and oriented independently. Gen-2.5 (released May 2026 per article) adds "intelligent color separation": users "set how many color regions they want and preview the result before exporting"; exports 3MF/STL/OBJ/FBX/GLB; five geometry levels up to 10 M faces; Smart Low-Poly; Local Editing/Partial Redo. Available via Bambu MakerWorld MakerLab. No pricing given. — [3Dnatives: Hyper3D Rodin Gen-2.5 print preparation](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
- Scenario's standalone "Bang!" splits a finished mesh into 2–12 parts (split strength) and can re-derive materials per part; without a reference image the parts come back untextured. — [Scenario help: Rodin Hyper3D Bang!](https://help.scenario.com/articles/7603337491-rodin-hyper3d-bang-the-essentials) (via search summary)

**Meshy**
- Multi-Color Print API: input a Meshy task id or any `.glb`/`.fbx` `model_url` (≤400 MB URL, ≤8 M faces); `max_colors` 1–16 (default 4); `style` = `realistic` (samples texture, needs one base-colour texture with UVs) or `cartoon` ("clean, uniform regions", smaller file, also accepts vertex colours); `max_depth` 3–6 (realistic only); `printer_brand` includes `snapmaker` (0.4 mm nozzle preset); output `model_urls.3mf`. — [Meshy API: Multi-Color Print](https://docs.meshy.ai/api/multi-color-print)
- Pricing: Multi-Color Print **10 credits**; Auto Split **10 credits**; image-to-3D meshy-6/7/7.1: 20 mesh-only, 30 with 2K/4K texture, 35 with 8K; retexture 10 (2K/4K) / 15 (8K); remesh 5. — [Meshy API pricing](https://docs.meshy.ai/en/api/pricing)
- `meshy-7` for 3D generation retires Dec 31, 2026 (stays as a texture model); `lowpoly` retired Oct 30, 2026. — [Meshy API: Multi-Color Print](https://docs.meshy.ai/api/multi-color-print)
- Meshy Auto Split parts "are exported without color information" (cannot go straight to multi-colour). — [Meshy docs: Auto Split](https://docs.meshy.ai/en/webapp/guides/3d-model/auto-split) (via search summary)
- Meshy's web guide recommends 4 colours "for the best balance between quality and efficiency", exports straight to Bambu Studio with multi-colour data preserved. — [Meshy help: multi-color prints](https://help.meshy.ai/en/articles/15029992-how-to-get-multi-color-prints-with-meshy)
- Meshy-6 added multi-colour 3MF export and MakerWorld integration (Jan 2026 per review). — [VoxelMatters Meshy 7 review](https://www.voxelmatters.com/meshy-7-review-how-can-humans-keep-up/) (via search summary)

**Open research models**
- PartCrafter (NeurIPS 2025, MIT): jointly generates multiple part meshes from one RGB image in one shot; needs "a CUDA-enabled GPU with at least 8GB VRAM"; trained on Objaverse renders (domain gap for real photos); needs background removal. — [GitHub: wgsxm/PartCrafter](https://github.com/wgsxm/PartCrafter)
- OmniPart (HKU/VAST et al.): plan-then-synthesize; an autoregressive model plans per-part 3D boxes, then a TRELLIS-based generator produces per-part latents. — [arXiv 2507.06165](https://arxiv.org/html/2507.06165v1)
- TRELLIS.2 (Microsoft, 4B params, MIT): PBR output (base colour, roughness, metallic, opacity), 512³–1536³; third-party VRAM estimate 16 GB min at 512³. — [Hugging Face: microsoft/TRELLIS.2-4B](https://huggingface.co/microsoft/trellis.2-4b); [TRELLIS.2 project page](https://microsoft.github.io/TRELLIS.2); [Codesota](https://www.codesota.com/news/trellis-2-3d-generation) (unverified VRAM)
- Direct3D-S2 (MIT): ≥10 GB VRAM at 512, ~24 GB at 1024. — [Direct3D-S2 README mirror](https://gitee.com/mirrors_trending/Direct3D-S2)

### Inferences
- On a 4 GB RTX 3050 laptop, none of the open part-aware or textured generators is a documented fit; at most Hunyuan3D-2GP shape-only (third-party claim) or P3-SAM segmentation of an existing Tripo mesh (VRAM undocumented) might be tried. Cloud (Colab/rented GPU or Hugging Face Spaces) is the realistic way to test P3-SAM / PartCrafter.
- Meshy's Multi-Color Print with `style=cartoon`, `printer_brand=snapmaker`, `max_colors=4..6` is a cheap (10 credits) external benchmark: it accepts any GLB URL, so a Tripo GLB could be run through it and compared with the in-house quantiser. Output encoding (paint data vs separate objects) is undocumented and must be checked against the Snapmaker Orca colorgroup problem.
- Rodin Gen-2.5's colour-region separation plus BANG closed-part splitting is the closest commercial match to "part-separated + flat-coloured for printing", but there is no evidence on stylised chibi characters or on Snapmaker Orca import.
- Research part generators (PartCrafter, OmniPart, X-Part) output geometry parts; none is documented to output per-part flat colours, so colour still needs assigning per part.

### Gaps
- No quality evidence found for any of these tools specifically on Pixar/chibi human figurines (faces, eyes, brows, glasses as separate parts).
- Sparc3D: no source found on open-source status or VRAM.
- OmniPart VRAM/licence and X-Part/P3-SAM VRAM not found.
- Rodin Gen-2.5 pricing and 3MF colour encoding (paint vs colorgroup vs objects) not found.
- Whether Meshy's 3MF uses Bambu `paint_color` or separate objects is not documented.
- No Reddit/r/BambuLab first-hand threads were retrieved (search returned vendor pages instead).

## 3. Texture de-lighting and flat-colour re-texturing; palette quantisation in UV space with region cleanup

### Takeaway
Vendor de-lighting is now standard (Tripo `delight`/Remove Lighting, Hunyuan3D-Delight, Meshy `cartoon` flattening), and all of them work on the image or texture, not on true intrinsic albedo; the research tools (StableDelight, IntrinsicAnything) remove highlights/shading from single images but have known failure modes. Commercial quantise-to-N-filaments tools exist (Meshy Multi-Color Print 1–16 colours, Rodin colour separation, AMS Splitter, FullSpectrum), but no source describes UV-space quantisation with region cleanup in technical detail.

### Cited Findings
- Tripo `delight`: removes baked-in lighting from the reference image before texturing (v3.5 texture model only). — [Tripo docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- Tripo Studio Remove Lighting re-texture: 20 credits, 4K, flat colours, fewer patches, highlights removed (owner test). — local memory `retexture-delight-paintcolor.md` (path above)
- Hunyuan3D 2.0 ships a dedicated Hunyuan3D-Delight-v2-0 model alongside its paint model (function not described on the card). — [Hugging Face: tencent/Hunyuan3D-2](https://huggingface.co/tencent/Hunyuan3D-2)
- StableDelight (Stable-X, built on StableNormal) is a diffusion model that removes specular reflections from an image; Torch Hub loader `StableDelight_turbo`; trained on Hypersim, Lumos and TSHRNet highlight datasets; an independent evaluation found it fails on mirror-like surfaces. — [Hugging Face: Stable-X/yoso-delight-v0-4-base](https://huggingface.co/Stable-X/yoso-delight-v0-4-base); [arXiv 2510.02069](https://arxiv.org/pdf/2510.02069)
- IntrinsicAnything (ZJU/HKU, 2024) recovers object albedo with a diffusion prior but notes diffuse-shading/albedo ambiguity (a white object under yellow light decomposes to yellow albedo); IntrinsicReal (2025) reports it fails in some real-world cases. — [arXiv 2404.11593](https://arxiv.org/html/2404.11593v1); [arXiv 2509.00777](https://arxiv.org/html/2509.00777v1)
- Meshy Multi-Color Print `cartoon` style "flattens colors into clean, uniform regions" (vs `realistic` which samples the texture with depth 3–6). — [Meshy API: Multi-Color Print](https://docs.meshy.ai/api/multi-color-print)
- Rodin Gen-2.5 colour separation identifies regions "from a model's visual and structural information" with user-set region count and preview before 3MF export. — [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)
- AMS Splitter (Blender add-on) detects main colours and recommends voxel remeshing for AI models before colour transfer; Bambu forum users built FullSpectrum-based palette reduction up to the 32-colour limit. — [Superhive: AMS Splitter docs](https://superhivemarket.com/products/ams-splitter/docs); [Bambu forum: FullSpectrum palette reduction](https://forum.bambulab.com/t/fullspectrum-studio-automatic-palette-reduction-for-hundreds-of-colors/253789)
- Printpal's Color Model reduces a full-colour textured result to "2–8 filament colors for AMS printing". — [Printpal wiki: image-to-3D best practices](https://printpal.io/wiki/image-to-3d-best-practices)

### Inferences
- Every vendor de-light step operates on the 2D reference (Tripo says so explicitly); for synthetic Pixar renders the cheaper and more reliable fix is to generate the reference already flat-lit (unlit albedo look), so de-lighting has nothing to guess.
- StableDelight targets specular highlights, not ambient-occlusion darkening, so it would not fix the AO-black defect the pipeline already handles with `--black-chroma`; IntrinsicAnything-style albedo models could, but their colour-cast ambiguity is risky for skin tones. Neither is documented on 4 GB VRAM.
- The Meshy `cartoon` mode accepting vertex colours suggests its quantiser is mesh-space (per-vertex/face), not UV-space; that matches the repo's per-vertex approach and gives a free comparison point.

### Gaps
- No technical source found on UV-space N-colour quantisation with region cleanup (morphological open/close, island removal across UV seams); vendors describe results only.
- No measured comparison of Tripo Remove Lighting vs Hunyuan3D-Delight vs StableDelight on the same stylised character.
- VRAM needs of StableDelight and IntrinsicAnything not found.

## 4. Art preparation for printability (flat colours, no fine strands, solid brows, thick glasses, simple eyes)

### Takeaway
Vendor and print-service guidance agrees on: diffuse even lighting with no hard shadows (shadows become dents), plain contrasting background, sharp high-resolution input, and removing or thickening thin features (strands, wires, glass), which otherwise vanish or turn into noisy spikes. Sources disagree on front vs three-quarter view; for figurines the repo's own owner rules (solid hair, no dots, plain clothes with borders, designed Pixar eyes) are more specific than anything published.

### Cited Findings
- Lighting: best is "bright overcast daylight, or two lamps at about 45° … through a diffuser"; hard shadows can be read as real dents; glossy highlights "flatten curves". — [Printpal wiki](https://printpal.io/wiki/image-to-3d-best-practices)
- Tripo's own guide says lighting should be diffuse (softboxes, overcast, ring) so baked-in shadows are not read as geometry. — [Tripo: removing baked lighting and shadows guide](https://www.tripo3d.ai/game-development/remove-baked-lighting-shadows-image-to-3d-ai-game-assets) (search snippet; fetch returned 403)
- Thin features: thin wires/antennae are "Too thin to reconstruct; may vanish or break" — thicken or add separately; fur/hair/feathers come out "smoothed or as noisy spikes"; glass/clear plastic makes the AI "see through it and reconstruct the background". — [Printpal wiki](https://printpal.io/wiki/image-to-3d-best-practices)
- Background: plain and contrasting; touching objects fuse as extra geometry; very dark objects lose detail. — [Printpal wiki](https://printpal.io/wiki/image-to-3d-best-practices)
- View angle conflict: Meshy recommends a front-facing image in a neutral pose; Printpal and Tripo guides recommend a three-quarter view (30–45°) because a flat front gives least depth information. — [Meshy help: image to 3D](https://intercom.help/meshy/en/articles/9996860-how-to-use-meshy-image-to-3d); [Printpal wiki](https://printpal.io/wiki/image-to-3d-best-practices); [Tripo: best images for image to 3D](https://www.tripo3d.ai/blog/best-images-for-image-to-3d) (snippet)
- Meshy suggests inputs above 1040×1040 px, plain white/grey/transparent background; its "Image Enhancement" (on by default) can redraw the image — turn it off for high-quality inputs. — [Meshy docs: Image to 3D](https://docs.meshy.ai/en/webapp/image-to-3d) (via search summary)
- Multi-view input is supported by Tripo v3.1 and P1; TRELLIS.2 is single-image only. Tripo's re-texture accepts front/left/back/right views. — [Tripo blog: multi-view reference](https://www.tripo3d.ai/blog/multi-view-reference-image-to-3d) (snippet); [Tripo docs: models-texture](https://developers.tripo3d.com/en/docs/models-texture)
- Repo owner rules (verified in past jobs): Tripo sculpts every stray strand, stubble speck, bindi or mole as raised clay the printer cannot reproduce, giving ragged colour edges — remove wisps, make hair/beards a solid mass with a defined edge, remove skin dots and paint them flat afterwards; plain solid clothes with borders only; Pixar eyes = white socket + big black iris + white dot + thick upper lash. — local memories `solid-hair-no-stray-strands.md`, `plain-dress-with-borders.md`, `printed-eye-construction.md`, `bindi-always-flat-paint.md` in `C:\Users\tejas\.claude\projects\C--Users-tejas-Documents-figurines\memory\`

### Inferences
- For colourability, the art should be generated as flat cel-shaded colour regions with a strict palette that matches the filament shelf (e.g. skin #E2C4A6), no gradients, no rim light, no AO, so both the Tripo texture and any de-light step see the target palette directly.
- Features that must be a separate colour should be modelled thick enough to survive reconstruction (thick glasses frames, solid brows as raised or clearly bounded shapes, big simplified irises); thin ones either vanish (geometry) or bleed (texture).
- A near-front view with a slight turn reconciles the vendor conflict for figurines, and supplying front + back views (the repo already found side views get re-posed) gives Tripo multi-view without pose drift.
- Asking the image generator for a "toy / vinyl figure, unlit flat albedo, solid colour regions" look is an untested prompt idea; no published evidence was found that it improves Tripo segmentation.

### Gaps
- No published guidance specific to glasses frames, brows or eye simplification for AI-to-print; recommendations above are inferred from general thin-feature advice and the repo's own experience.
- No evidence found on whether flat-shaded (cel) input images help or hurt Tripo's geometry (shading cues also drive depth estimation); this needs an A/B test on one approved render.
