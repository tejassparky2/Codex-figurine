# 3D mesh part / colour segmentation models, and how Tripo does it

Read on 2026-12-16. Read-only research: nothing was installed or run, so no model here has been tested on our meshes.
Tags: **CONFIRMED** = read at the linked source. **SECOND-HAND** = seen only in a search excerpt or quoted by someone else. **NOT FOUND** = looked for, not found. Everything under "Inferences" is my own reasoning.
Licence remarks are a reading of the texts, not legal advice.

## Which models exist for 3D part segmentation of meshes?

### Takeaway
Only one published segmenter both uses the texture and takes a colour-coded 2D map like Tripo's `ref_image`: SegviGen (MIT code and weights). GeoSAM2, P3-SAM, PartLLM and FlexPart work from geometry, so they cannot see a border that is only painted. Several strong models are blocked by licence (PartField, PartSAM, S2AM3D, P3-SAM, SAMesh).

### Cited Findings

**Comparison table** (repo data from the GitHub API; links in the first column; per-model evidence below)

| Model | Prompt | Sees texture? | Labels on the original triangles? | VRAM / time | Code licence | Weights licence | Last push, open issues |
|---|---|---|---|---|---|---|---|
| [SegviGen](https://github.com/Nelipot-Lee/SegviGen) | click / none / 2D colour map | Yes | No: exports a new remeshed GLB | 24 GB stated; 2.63 s for 12 steps | MIT | MIT | 2026-03-19, 5 |
| [GeoSAM2](https://github.com/VAST-AI-Research/GeoSAM2) | click or 2D mask on one view | No (normals + positions) | Yes | about 30 s; 8-10 GB in a third-party run | Apache-2.0 | Apache-2.0 | 2026-05-07, 4 |
| [PartLLM](https://github.com/czvvd/PartLLM) | text names, click, part count | No evidence of it | Yes | 4.8-16.3 s on H20; VRAM NOT FOUND | Apache-2.0 | no tag on HF | 2026-11-14, 1 |
| [S2AM3D](https://github.com/sumuru789/S2AM3D) | click + scale, or coarse/medium/fine | Not seen | Not checked | NOT FOUND | MIT, but contains NVIDIA-proprietary files | MIT | 2026-11-13, 3 |
| [PartSAM](https://github.com/czvvd/PartSAM) | 3D click / auto | Optional RGB | Yes | about 12 s | MIT + NVIDIA non-commercial parts | no tag | 2026-08-06, 1 |
| [P3-SAM / X-Part](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part) | one 3D point / auto | No | Yes (P3-SAM) | about 10 s; OOM reported on 24 GB | Tencent licence | Tencent licence | 2025-12-05, 11 |
| [PartField](https://github.com/nv-tlabs/PartField) | none (cluster count) | No | Yes | about 10 s | NVIDIA non-commercial | no tag | 2026-06-02, 12 |
| [SAMPart3D](https://github.com/Pointcept/SAMPart3D) | none (scale value) | Yes (multi-view RGB) | Yes | about 15 min per object | MIT | MIT | 2025-05-04, 21 |
| [SAMesh](https://github.com/gtangg12/samesh) | none | Mainly normals / SDF renders | Yes | about 7 min | none (all rights reserved) | uses SAM2 | 2026-07-17, 9 |
| [Find3D](https://github.com/ziqi-ma/Find3D) | text | Not verified | Point cloud | about 10 s | MIT | MIT | 2025-07-27, 2 |
| [PartSLIP++](https://github.com/zyc00/PartSLIP2) | category part names | Multi-view images | Point cloud | NOT FOUND | MIT | not checked | 2024-05-18, 9 |
| [HoloPart](https://github.com/VAST-AI-Research/HoloPart) | needs parts already cut | - | Not a segmenter | - | MIT | MIT | 2025-04-11, 11 |
| [PartCrafter](https://github.com/wgsxm/PartCrafter) | image | - | Not a segmenter; generates parts | - | MIT | MIT | 2026-04-16, 8 |

**SegviGen** (arXiv 2603.16869, v2 April 2026)
- CONFIRMED: fine-tunes the texture stage of TRELLIS.2 so that the "new texture" is a part-colour map. Input is the textured asset as coloured voxels. Modes: click, full, and full guided by a colour-coded 2D segmentation map, whose palette the output follows. Authors are at Beihang, Renmin, Tsinghua and Bambu Lab, not Tripo. — [paper](https://arxiv.org/html/2603.16869v2)
- CONFIRMED: README asks for Linux and at least 24 GB VRAM. — [README](https://github.com/Nelipot-Lee/SegviGen)
- CONFIRMED: the script is fixed at a 512 grid, caps textures at 2048, reads the guide image at 512 px, and exports through a remesh to 100,000 faces. — [inference_full.py](https://github.com/Nelipot-Lee/SegviGen/blob/main/inference_full.py)
- CONFIRMED: authors say it "still faces challenges when 2D guidance is unavailable". — [paper, section 6](https://arxiv.org/html/2603.16869v2)
- CONFIRMED, real use: [issue #3](https://github.com/Nelipot-Lee/SegviGen/issues/3) asks for 1024/1536 resolution; [issue #5](https://github.com/Nelipot-Lee/SegviGen/issues/5) reports about 107 s including model load on an MI300X, output 97,657 faces.
- CONFIRMED, Windows: a ComfyUI port exists. One user ran it on Windows with an RTX 3060 12 GB after patching UV handling ([#2](https://github.com/Aero-Ex/ComfyUI-SegviGen/issues/2)); another had a broken ComfyUI install first ([#3](https://github.com/Aero-Ex/ComfyUI-SegviGen/issues/3)). The port has no licence file. Its converted weights are 2.6 GB per model ([HF](https://huggingface.co/Aero-Ex/SegviGen)), against 7.86 GB for the [originals](https://huggingface.co/fenghora/SegviGen).
- CONFIRMED: base model TRELLIS.2 at 512 was measured on an RTX 3080 10 GB under Windows 11: texture stage peak 2,703 MiB allocated, texture decoder 3,594 MiB reserved, 4,800 MiB used on the device overall. This is TRELLIS.2, not SegviGen. — [benchmarks](https://github.com/joonhyungbae/trellis2-lowvram/blob/main/docs/BENCHMARKS.md)

**GeoSAM2** (CVPR 2026, by Tripo's research group)
- CONFIRMED: prompt is a 2D click or 2D mask on one of 12 rendered views, and the mask may be a PNG colour map. Output is per-face labels, with no part names. — [repo](https://github.com/VAST-AI-Research/GeoSAM2), [paper](https://arxiv.org/html/2508.14036)
- CONFIRMED in code: `forward_image(img, pos_map, norm_map)` encodes only the normal map and the position map; the colour image argument is never used. The paper agrees ("textureless"). — [sam2_base_geosam2.py, line 468](https://github.com/VAST-AI-Research/GeoSAM2/blob/main/sam2/modeling/sam2_base_geosam2.py)
- CONFIRMED: training code not released ([#5](https://github.com/VAST-AI-Research/GeoSAM2/issues/5)).
- CONFIRMED, real failures: [#4](https://github.com/VAST-AI-Research/GeoSAM2/issues/4) a user got 79.68 on Human-Shape against the paper's 88.99, and found translation applied before scale. The authors called the 84.06 average a typo (84.41).
- CONFIRMED from a third-party fork: the translate/scale bug left only 9 % of faces directly labelled on an off-centre mesh (92 % after the fix); the OpenMP extension fails on Windows without MSVC; opencv 5.0 lacks OpenEXR; `complete_labels` asked for over 100 GB RAM on 2-5 M faces, so they decimate first. — [fork](https://github.com/GzaIcebreak/GeoSAM2-SegviGen), files `MODIFICATIONS.md` and `HANDOVER_cloud.md`

**PartLLM** (SIGGRAPH Asia 2026)
- CONFIRMED: a Qwen3-VL-4B model that names parts, or segments parts named in text, and gives per-face masks. Its point input uses the colour channels to carry the previous mask. Stated failure: categories that are ambiguous from geometry alone. — [paper](https://arxiv.org/html/2609.25832)
- CONFIRMED: 4.8 s for 5 parts, 16.3 s for 30 parts, on an H20. — [paper, Table 13](https://arxiv.org/html/2609.25832)

**P3-SAM / X-Part**
- CONFIRMED: [#21](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues/21) and [PR #6](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/pull/6) out of memory on an RTX 4090 at default settings; [#13](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues/13) reproduced mIoU 60 against 81.14; [#9](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues/9) X-Part out of memory on 96 GB.

**SAMPart3D, SAMesh, PartSAM, PartField**
- CONFIRMED: SAMPart3D [#32](https://github.com/Pointcept/SAMPart3D/issues/32) says results do not match the paper.
- CONFIRMED: SAMesh [#9](https://github.com/gtangg12/samesh/issues/9) a high-poly humanoid split into over 10,000 parts; [#7](https://github.com/gtangg12/samesh/issues/7) fails on a textured PBR mesh (Windows path).
- CONFIRMED: PartSAM [#7](https://github.com/czvvd/PartSAM/issues/7) cannot reproduce 81.3 mIoU; [#6](https://github.com/czvvd/PartSAM/issues/6) the author confirms PartField-derived code keeps NVIDIA terms.

**Newer papers, no usable release found**
- CONFIRMED: [FlexPart, text-controlled](https://arxiv.org/html/2610.23659) (October 2026): text list in, part IDs at the original faces, geometry unchanged. Its [project page](https://zhao-yiqun.github.io/flexpart/) has the paper and video but no code or weights link.
- CONFIRMED: [PartAgent](https://arxiv.org/abs/2611.32554) ([repo](https://github.com/yangcaoai/PartAgent_Agent_for_3D_Part_Seg)): "code has not yet been released".
- CONFIRMED: [Point2Part](https://arxiv.org/abs/2609.38180) ([repo](https://github.com/henrytsui000/Point2Part)): code "Coming Soon".
- CONFIRMED: [SAM3D-Part](https://arxiv.org/abs/2609.15639) generates parts, code promised. [PartMat](https://arxiv.org/abs/2608.01825) makes material-aware parts from image + mesh, but outputs new meshes and says tiny details remain hard.
- CONFIRMED: [Name That Part](https://github.com/mvp18/name-that-part) has no released checkpoints and needs non-commercial features.

**Licence chain for selling prints**

| Model | Can we use it commercially? | Evidence |
|---|---|---|
| SAM 2.1 | Yes on the text | CONFIRMED: checkpoints and training code Apache 2.0 — [README](https://github.com/facebookresearch/sam2#license) |
| SAM 3 / 3.1 | Yes on the text; owner must accept a gated licence | CONFIRMED: royalty-free, no non-commercial clause, bans military use — [LICENSE](https://github.com/facebookresearch/sam3/blob/main/LICENSE) |
| GeoSAM2 | Yes on the text | CONFIRMED: Apache code; weights tagged Apache, ungated — [HF](https://huggingface.co/VAST-AI/GeoSAM2) |
| SegviGen | Yes only if the non-commercial helpers are left out | See the next bullets |
| PartLLM | Unclear for the weights | CONFIRMED: README says Apache 2.0, HF weights carry no tag; trained partly on HY3D-Bench (Tencent "other") — [repo](https://github.com/czvvd/PartLLM) |
| S2AM3D, PartSAM | No as shipped | CONFIRMED: NVIDIA proprietary headers in `partfield/model/PVCNN/` — [S2AM3D](https://github.com/sumuru789/S2AM3D), [PartSAM #6](https://github.com/czvvd/PartSAM/issues/6) |
| PartField | No | CONFIRMED: clause 3.3, non-commercial research and education only — [LICENSE](https://github.com/nv-tlabs/PartField/blob/main/LICENSE) |
| P3-SAM | Avoid | CONFIRMED: excludes EU, UK and South Korea; outputs may not improve other AI models — [LICENSE](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/blob/main/LICENSE). Its Sonata backbone's public weights are CC-BY-NC — [Sonata](https://github.com/facebookresearch/sonata) |
| SAMesh | No | CONFIRMED: no licence file — [repo](https://github.com/gtangg12/samesh) |

- CONFIRMED: a TRELLIS.2 maintainer says nvdiffrast and nvdiffrec are "used only for visualization", DINOv3 is mandatory, and any background remover may be used. Users answer that textured GLB export does call nvdiffrast, and the thread is still open. A commenter adds that cubvh inside CuMesh is NVIDIA-derived. — [TRELLIS.2 #22](https://github.com/microsoft/TRELLIS.2/issues/22)
- CONFIRMED: RMBG-2.0, used on the guide image, is CC-BY-NC ([HF](https://huggingface.co/briaai/RMBG-2.0)); BiRefNet is MIT ([HF](https://huggingface.co/ZhengPeng7/BiRefNet)).
- CONFIRMED: training data. SegviGen trains on [PartVerse](https://huggingface.co/datasets/dscdyc/partverse) (tagged MIT), which derives from Objaverse; [Objaverse](https://huggingface.co/datasets/allenai/objaverse) mixes object licences, including about 25K CC-BY-NC and 52K CC-BY-NC-SA.
- CONFIRMED: the benchmark set [PartObjaverse-Tiny](https://huggingface.co/datasets/yhyang-myron/PartObjaverse-Tiny) is CC-BY-NC-4.0, so do not train on it.

**Corrections to our local notes**
- nvdiffrast's licence is now titled "1-Way Commercial", but clause 3.3 still limits users to non-commercial research or evaluation (CONFIRMED — [LICENSE](https://github.com/NVlabs/nvdiffrast/blob/main/LICENSE.txt)). "Avoid" stays right.
- The improvements report's second-hand "SAM2 backbone CC-BY-NC" is contradicted by the SAM2 README above.

### Inferences
- A geometry-only model cannot find a gold border, a printed pattern or a painted brow that has no relief. That rules out GeoSAM2, PartLLM, PartField and P3-SAM as a complete answer; they can only supply the big sculpted parts.
- SegviGen's remeshed export can be skipped: read its predicted voxel colours at our own triangle centres. That keeps our 2 M triangles and avoids the nvdiffrast export path. Not tested.
- Training on mixed-licence Objaverse data is a residual risk shared by most of these models. No source I read settles what it means for sold prints.

### Gaps
- VRAM: NOT FOUND for SegviGen below 12 GB, and NOT FOUND for PartLLM and S2AM3D.
- Mesh size limits: no official figure for any model; only the fork's RAM failure above.
- Scene-level tools (OpenMask3D type) were not researched. UniPart was seen only in a search list.
- The HY3D-Bench licence text was not found. PartField issue #13 (NCCL error) was seen by title only.

## What has Tripo / VAST-AI published about its own segmentation?

### Takeaway
Tripo documents the interface, not the model. Its API now has a separate step in which a chat model paints a colour-coded mask of the image, and that mask then drives the mesh segmenter. No source says which model runs inside.

### Cited Findings
- CONFIRMED: `POST /v3/mesh/segment` is described as "semantic labeling + geometry segmentation". Default `v2.0-20260430`. `segmentation_granularity` is simple, balanced or detailed. — [mesh-segment docs](https://developers.tripo3d.ai/en/docs/mesh-segment)
- CONFIRMED: `ref_image` is optional; when it is given, granularity and `split_by_connectivity` are ignored. The docs picture shows a segmentation mask used as `ref_image`. Limit 150 MB, 40 credits. — [same page](https://developers.tripo3d.ai/en/docs/mesh-segment)
- CONFIRMED: `v1.0-20250506` was retired on 2026-12-01 and now returns HTTP 400. Our CLAUDE.md says the docs show no date; that is out of date. — [same page](https://developers.tripo3d.ai/en/docs/mesh-segment), [deprecation notice](https://developers.tripo3d.ai/en/blog/legacy-model-deprecation)
- CONFIRMED, new in December 2026: a mask session turns an image plus plain words into a 2048 x 2048 colour-coded part mask, one colour per part, refined by chat. Docs warn that edges hold near colours and that non-square images misalign. 30-90 s and 15 credits per mask, plus 4 per turn. The mask is then passed as `ref_image`. — [mask-session docs](https://developers.tripo3d.ai/en/docs/mesh-segment-mask-session)
- CONFIRMED: `smartsegment` takes a text `hint`, and returns a part-name prompt, a `mask_url` and a segmented model. From a model it needs a 4 x 4 view transform. — [smartsegment docs](https://developers.tripo3d.ai/en/docs/mesh-smartsegment)
- CONFIRMED: public research from the group includes GeoSAM2 and HoloPart; no repository is named for segmentation v2. — [VAST-AI-Research](https://github.com/VAST-AI-Research)
- SECOND-HAND (search excerpts only): Studio's Custom mode offers "By Part" and "By Color" at 40 credits each.
- Did NOT load (HTTP 403 / Cloudflare, not bypassed): tripo3d.ai Studio segmentation help, the HoloPart blog, the "what to print separately" blog and the segmentation feature page.

### Inferences
- Likely pipeline: a language model names the parts, an image model paints a colour map on one view, and a 3D model carries that map onto the mesh. The documented inputs and outputs fit this, but Tripo does not state it.
- GeoSAM2 (mask on one view) and SegviGen (2D colour map) have the same interface. Neither is shown to be Tripo's production model. GeoSAM2 ignores colour, so it would not by itself explain a "By Color" mode.
- The copyable part is the first step: a clean, flat, named colour map of the approved art. We already own that image.

### Gaps
- NOT FOUND: a paper, blog or doc naming the v2 model, its training data, or how back and hidden surfaces get labels.
- NOT FOUND: any published accuracy number for Tripo segmentation.

## Which have evidence on characters or figurines with small parts?

### Takeaway
None. I found no benchmark that scores eyes, brows, teeth or jewellery on figurines. The one independent test that measured small parts found recall of only 2-8 % for every method it tried.

### Cited Findings
- CONFIRMED, independent test on 20 held-out "hard" PartVerse objects ([fork](https://github.com/GzaIcebreak/GeoSAM2-SegviGen)):

| Method | mIoU | Boundary F1 | Small-part recall |
|---|---|---|---|
| SAM 3, one view | 0.209 | 0.392 | 0.024 |
| SAM 3, 12 views, direct lift | 0.230 | 0.560 | 0.041 |
| GeoSAM2, best value per column over settings p1, p2, p4 | 0.254 | 0.549 | 0.050 |
| SAM 3 tracker, setting p2 | 0.276 | 0.555 | 0.074 |
| SegviGen, their own fine-tune "v6" | not noted | 0.704 | 0.037 |

- CONFIRMED: that author concludes the limit is the quality of the 2D masks, not the propagation, and proposes a graph cut over face neighbours next. One line in the same docs gives 0.070-0.080 for the GeoSAM2 family, which does not match the table. — [fork](https://github.com/GzaIcebreak/GeoSAM2-SegviGen)
- CONFIRMED, full segmentation, PartObjaverse-Tiny / PartNeXt mIoU: SegviGen with 2D map 62.98 / 71.53; without 50.64 / 55.40; SAMPart3D 59.05 / 29.62; PartField 51.72 / 41.50; P3-SAM 45.36 / 31.94; Find3D 15.62 / 19.04. — [SegviGen, Table 3](https://arxiv.org/html/2603.16869v2)
- CONFIRMED, on 15 AI-generated meshes, 47 practitioners preferred SegviGen with a 2D map for plausibility (55.3 %) and boundaries (42.1 %) over P3-SAM (15.7 %, 26.5 %). — [same paper](https://arxiv.org/html/2603.16869v2)
- CONFIRMED, the 2D map matters: in FlexPart's test SegviGen scored 0.594 with a ground-truth colour map and 0.413 with a predicted one. — [FlexPart, Table 2](https://arxiv.org/html/2610.23659)
- CONFIRMED, GeoSAM2 on PartObjaverse-Tiny: 84.06 average, 88.99 on "Human", with the ground-truth mask as the prompt and the best of four views. PartField under the same protocol: 79.18 and 80.85. — [paper](https://arxiv.org/html/2508.14036), [issue #2](https://github.com/VAST-AI-Research/GeoSAM2/issues/2)
- CONFIRMED, PartLLM: 78.8 on PartObjaverse-Tiny, where it lists SegviGen 50.6, PartSAM 69.5 and P3-SAM 59.9. On FAUST human scans 72.2, and 87.6 with text. — [paper](https://arxiv.org/html/2609.25832)
- CONFIRMED: PartField and SAMPart3D struggle with fine, leaf-level parts. — [PartNeXt paper](https://arxiv.org/html/2510.20155)
- Contradiction: the same model gets very different scores across papers (PartField 51.5 to 79.18; P3-SAM 45.36 to 81.14). Protocols differ, so do not compare numbers between papers.

### Inferences
- mIoU on these benchmarks says little about our target. They score body-level parts on clean assets; our hard cases are sub-millimetre paint edges.
- SegviGen's 512 grid gives 0.25 mm voxels on a 130 mm figure and 0.29 mm on a 150 mm one, and its latent cells are 16 voxels wide. Lashes and teeth will probably need a separate run on a head crop.
- GeoSAM2's optional clean-up removes parts under 1-3.5 % of faces, which would delete eyes and brows unless it is turned down.

### Gaps
- NOT FOUND: any score on eyes, brows, teeth, bangles or borders, or any test on multi-filament figurines.
- The fork's companion reports are in a private or deleted repository (404), so its numbers could not be traced further.

## Which could be adapted to colour regions, and what should we test?

### Takeaway
Test SegviGen with our own colour map first, because it is the closest open equivalent to what Tripo exposes. Run SAM masks lifted to our mesh beside it, because that route has the cleanest licence and can start on this laptop. The target to beat is 7.1 % wrong surface.

### Cited Findings
- CONFIRMED: SegviGen accepts a colour-coded 2D map and keeps its palette, so colour regions can be asked for directly. — [paper](https://arxiv.org/html/2603.16869v2)
- CONFIRMED: SAM 2.1 comes in sizes from 38.9 M to 224.4 M parameters. — [README](https://github.com/facebookresearch/sam2)
- CONFIRMED: SAM 3 takes text prompts. Users report about 6 GB for one image ([#235](https://github.com/facebookresearch/sam3/issues/235)) and 10 GB for SAM 3.1 on a T4 ([#672](https://github.com/facebookresearch/sam3/issues/672)). There is no small version ([#389](https://github.com/facebookresearch/sam3/issues/389)).
- Helpers for making the 2D map from the art:
  - CONFIRMED: See-through splits one anime illustration into up to 23 layers, including hair, face, eyes and accessories; about 8 GB VRAM at its smallest listed 1280 px setting. Code is Apache-2.0; its body-parsing weights are [Apache-2.0](https://huggingface.co/24yearsold/l2d_sam_iter2) and its layer model is [OpenRAIL++](https://huggingface.co/layerdifforg/seethroughv0.0.2_layerdiff3d). — [repo](https://github.com/shitagaki-lab/see-through)
  - CONFIRMED: Sapiens2 labels 29 classes including hair, lips, teeth and eyeglasses, but not eyes, brows or jewellery. Its licence is royalty-free with no non-commercial clause in the part I read, but bans biometric processing and deepfakes and allows audits. — [classes](https://github.com/facebookresearch/sapiens2/blob/main/docs/SEG.md), [licence](https://github.com/facebookresearch/sapiens2/blob/main/LICENSE.md)

#### Ranked shortlist

Use the same test for all: one or two finished models with known final labels, including the one where Tripo scored 7.1 %. Report wrong area in %, plus eyes, brows, teeth and borders separately.

| Rank | Option | Why | Cheapest test | Kill it if |
|---|---|---|---|---|
| 1 | SegviGen, `full_seg_w_2d_map` | Uses texture and geometry, takes a colour map like Tripo, MIT weights | Rent a 24 GB GPU for 1-2 h. Guide map A = front render of our finished labels (best case). Guide map B = made from the approved art. Body once, head crop once. Read voxel colours at our triangles | Map A is worse than 7.1 %, or eyes and brows vanish even on the head crop |
| 2 | SAM 2.1 (or SAM 3) masks on many textured renders, lifted by face ID, then a graph cut along texture and crease edges | Apache for SAM 2.1; sees texture; keeps our mesh; no non-commercial parts; matched or beat GeoSAM2 in the one independent test | Local: SAM 2.1 small, one model, 12-24 views plus head close-ups, prompts taken from the finished labels | Worse than 7.1 % even with these ideal prompts, or small parts stay lost in close-ups |
| 3 | GeoSAM2 with a colour map on one view | Apache code and weights, Tripo's own research, per-face output | Same rented GPU. Decimate to 100-200k faces, fix the translate/scale order, turn small-part removal down, copy labels back | No better than option 2 on sculpted parts. It is already expected to fail on paint-only borders |
| 4 | PartLLM with a list of part names | Only released option that gives named parts from text; a possible automatic first pass | Same rented GPU, one model, our part list. Settle the weights licence with the authors before any paid job | Hair, skin and garment borders are no better than the PartField result we already have |

### Inferences
- Options 1 and 2 combine: SegviGen or option 2 for the body, then our existing face scripts for eyes, brows and teeth. Nothing found suggests a model will replace the face step.
- For SegviGen in production: leave out nvdiffrast, nvdiffrec and RMBG-2.0 (send an image already cut out), and check the CuMesh/cubvh code. The owner must accept the DINOv3 licence himself.
- SegviGen on the 4 GB laptop is possible but unproven. TRELLIS.2's texture stage alone nearly fills 4 GB, and SegviGen feeds in the input texture as extra tokens. Try it only after the cloud test passes.
- SAM 3 as it stands will not fit 4 GB; SAM 2.1 small should.
- Watch list, re-check for code: FlexPart (text-controlled), PartAgent, Point2Part.

### Gaps
- No accuracy figure exists for any of these on our kind of model; the tests above are the only way to know.
- Not measured: how much a front-only guide map hurts the back of the figure in SegviGen or GeoSAM2.
- DINOv3 licence: only parts were read. No non-commercial clause was seen in them; read it in full before accepting.
