# 2D segmentation models to label figurine renders by colour region (checked 2026-12-16)

Marks on every line: **CONFIRMED** = read at the linked source. **SECOND-HAND** = someone else's claim, or a search-result summary. **NOT FOUND** = looked for, no source. Licence lines are a plain reading of the text, not legal advice. Nothing was installed, downloaded as weights, or run, so no quality number below comes from our own renders.

**Corrections to our own files**
- *"Figurine colouring pipeline improvements.md", stylised-face table (Sapiens 55 %, SAM 3 72 %, fine-tuned Sapiens 88 %).* These "overall" numbers average humans, **cats and dogs**, and they are face *detection recall*, not mask quality. On human characters the order flips: landmarks 92, Sapiens 88, SAM 3 78, fine-tuned Sapiens 90. CONFIRMED — [OmniFaceRig, Table 5](https://arxiv.org/html/2606.08043v3)
- *Same report, "Sapiens: avoid (CC BY-NC)".* True for v1 only. **Sapiens2** (April 2026) has a new licence with no non-commercial clause. CONFIRMED — [Sapiens2 licence](https://raw.githubusercontent.com/facebookresearch/sapiens2/main/LICENSE.md)
- *Same report, "no source says whether SAM 3 fits on 4 GB".* There are now measurements: about 2 GB in fp16 for one image (below).
- *Same report, "SAM 2 backbone weights are CC BY-NC" (Roboflow).* Meta's README says the SAM 2 checkpoints are Apache-2.0. CONFIRMED — [SAM 2 README](https://raw.githubusercontent.com/facebookresearch/sam2/main/README.md)
- *TOOL_WATCH.md, "SAM 3 checkpoint needs a Hugging Face access request".* Our access was granted on 2026-12-16 (told by the coordinator, not checked here). Ungated copies also exist under the same SAM License.

## 1. SAM 3 / SAM 3.1: licence, access, size, VRAM, speed, failures, distilled versions

### Takeaway
SAM 3 is usable inside a paid print business on a plain reading of its licence. Loaded the default way (fp32) it does **not** fit our card: an owner of the same RTX 3050 laptop 4 GB waited minutes per image. In fp16 the measured need is about 2 GB, so it should fit, but nobody has published a 4 GB run. Its weak point is part names on untextured renders, and tuning only the text prompts fixed most of that in the one study that measured it.

### Cited Findings

**Licence**
- CONFIRMED: The grant is a "non-exclusive, worldwide, non-transferable and royalty-free limited license" to use, reproduce, distribute, copy, modify and make derivative works. The text has **no non-commercial clause, no user cap and no revenue cap**. — [SAM License, 19 Nov 2025](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: It covers code and weights together ("SAM Materials"). — [SAM License](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: Limits: no military, weapons, nuclear or espionage use; no reverse engineering; privacy law applies; redistributed weights must carry the same licence; suing over it ends the licence; you indemnify Meta; Meta may change the terms. — [SAM License](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED (internal use): the duty to pass on the licence applies only "if you distribute or make the SAM Materials, or any derivative works thereof, available to a third party". Nothing in the text adds a duty for running it in-house. — [SAM License 1.b.i](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED (outputs): the licence makes no claim on masks or results. It only says they come "as is" and that you carry the risk. You own modifications you make to the model. — [SAM License 3 and 5.a](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: Credit to SAM is required only when *publishing research results*. — [SAM License 1.b.ii](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: The word "commercial" does not appear anywhere in the licence, so commercial use is allowed by the broad grant, not by an explicit sentence. — [SAM License](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: A developer asked Meta to confirm commercial bundling on 25 Dec 2025. The thread shows no answer from Meta. — [sam3 issue 378](https://github.com/facebookresearch/sam3/issues/378)

**Access and size**
- CONFIRMED: Meta's repos are manually gated. Size is 3.44 GB (SAM 3, fp32) and 3.50 GB (SAM 3.1). — [SAM 3 API record](https://huggingface.co/api/models/facebook/sam3?blobs=true), [SAM 3.1 API record](https://huggingface.co/api/models/facebook/sam3.1?blobs=true)
- CONFIRMED: Many requests are refused: the discussion lists are mostly "reconsider my rejected access". — [SAM 3 discussions](https://huggingface.co/facebook/sam3/discussions), [SAM 3.1 discussions](https://huggingface.co/facebook/sam3.1/discussions)
- CONFIRMED: Ungated copies under the same SAM License: [Comfy-Org/sam3.1](https://huggingface.co/Comfy-Org/sam3.1) (fp16, 1.75 GB) and [unsloth/sam3.1](https://huggingface.co/unsloth/sam3.1) (bf16 1.68 GB, int8 1.0 GB, loads with the `transformers` `Sam3Model` class).
- CONFIRMED: The official code asks for Python 3.12+, PyTorch 2.7+ and CUDA 12.6+. — [SAM 3 README](https://raw.githubusercontent.com/facebookresearch/sam3/main/README.md)
- CONFIRMED: SAM 3.1 (27 March 2026) is mainly a faster multi-object *video tracker*. — [release notes](https://raw.githubusercontent.com/facebookresearch/sam3/main/RELEASE_SAM3p1.md). SECOND-HAND: do not expect better still-image masks than SAM 3. — [Sparknight card](https://huggingface.co/Sparknight/sam3.1-int8-int4-convrot)

**Which file to use**

| File | Size | Loads with | Use for |
|---|---|---|---|
| [facebook/sam3](https://huggingface.co/api/models/facebook/sam3?blobs=true) `model.safetensors` | 3.44 GB (fp32) | `transformers` | Official file for image text prompts; load with a half-precision dtype |
| facebook/sam3 `sam3.pt` | 3.45 GB (fp32) | official repo, Ultralytics | Official-repo path |
| [facebook/sam3.1](https://huggingface.co/api/models/facebook/sam3.1?blobs=true) `sam3.1_multiplex.pt` | 3.50 GB (fp32) | official repo, [Ultralytics](https://docs.ultralytics.com/models/sam-3) (images only) | **The only weight file in that repo; no safetensors** |
| [unsloth/sam3.1](https://huggingface.co/unsloth/sam3.1) `model.safetensors` | 1.68 GB (bf16) | `transformers` `Sam3Model` | **Simplest route on 4 GB**; detector only |
| unsloth/sam3.1 INT8 / INT8-ConvRot / FP8 | 0.99-1.05 GB | Unsloth Studio; other loaders not checked | If bf16 is too tight |

All rows CONFIRMED at the links.

**Official repo or `transformers`, on native Windows**
- CONFIRMED (**video tracker only**): one attention function in the official decoder file still forces the FlashAttention backend (line 1065 on main today). Reading the code, it is used by SAM 3.1's multiplex tracker, not by the image text-prompt model. — [decoder.py](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/model/decoder.py). On Windows 11 with PyTorch 2.7 cu128 this stopped with "No available kernel"; the reported fix is to allow all three backends. Open since April 2026. — [issue 523](https://github.com/facebookresearch/sam3/issues/523)
- CONFIRMED: This is PyTorch's built-in flash backend, not the `flash-attn-3` package. That package is listed as optional, "for faster inference". — [SAM 3 README](https://raw.githubusercontent.com/facebookresearch/sam3/main/README.md)
- CONFIRMED: The official tracker utilities import a **triton** kernel at load, and triton is not in the base requirements. — [edt.py](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/model/edt.py), [pyproject](https://raw.githubusercontent.com/facebookresearch/sam3/main/pyproject.toml). A pull request replaces it with OpenCV for Windows users and is still open. — [PR 174](https://github.com/facebookresearch/sam3/pull/174)
- CONFIRMED: The official package pins `numpy<2`. Our e3d venv has numpy 2.5.5, so it needs its own venv. — [pyproject](https://raw.githubusercontent.com/facebookresearch/sam3/main/pyproject.toml)
- CONFIRMED: Since the 3.1 update, official image inference crashes with "mat1 and mat2 must have the same dtype" unless wrapped in `torch.autocast("cuda", dtype=torch.bfloat16)`. Users in the thread had no such problem with `transformers`. — [issue 507](https://github.com/facebookresearch/sam3/issues/507)
- CONFIRMED: A user says the `transformers` port has no triton dependency (said about Macs). — [issue 164](https://github.com/facebookresearch/sam3/issues/164)
- CONFIRMED (one unanswered user post): `transformers` took 1,096 ms against 234 ms for the official code on a 512x512 image; precision and hardware not given. — [discussion 40](https://huggingface.co/facebook/sam3/discussions/40). The fp16 benchmark below, which used `transformers`, shows 254 ms.

**VRAM**
- CONFIRMED (**our exact card**, 21 Nov 2025): an RTX 3050 laptop 4 GB owner writes that SAM 2 takes 1-2 seconds "but this SAM3 takes like minutes". The reply blames the 3.45 GB weights plus framework spilling into system RAM, and says to wait for quantised versions. No half-precision test is reported. — [discussion 12](https://huggingface.co/facebook/sam3/discussions/12)
- CONFIRMED (community benchmark, RTX 5060 Ti, fp16, one image, torch allocator): 2,052 MiB allocated / 2,124 MiB reserved for the `transformers` model at 1024x1024 (254 ms; 695 ms in fp32). That test image had zero detections. — [fastforks/sam3](https://huggingface.co/fastforks/sam3)
- CONFIRMED (same card, worst case): a threshold of 0 returned 200 masks and used 3,765 MiB; their port cut it to 2,215 MiB. Many detections at once is what would break 4 GB. — [fastforks/sam3](https://huggingface.co/fastforks/sam3)
- CONFIRMED (user report): the image model runs on an RTX 3050 **6 GB**. — [sam3 issue 169](https://github.com/facebookresearch/sam3/issues/169)
- CONFIRMED (user report): the same prompt took about 6 GB in the image-predictor notebook and about 14.5 GB in the batched notebook. Wrapping the batched call in `torch.no_grad()` fixed it for others. — [sam3 issue 235](https://github.com/facebookresearch/sam3/issues/235)
- CONFIRMED: Video mode is far heavier. On a 16 GB T4 the model took 10 GB and then ran out on every clip. — [sam3 issue 672](https://github.com/facebookresearch/sam3/issues/672)
- CONFIRMED (same card): fp16 costs no accuracy in their COCO check: 52.54 box and 44.54 mask mAP, against 52.54 and 44.56 in fp32. — [fastforks/sam3](https://huggingface.co/fastforks/sam3)
- CONFIRMED (same card): streaming the image encoder from system RAM cut a two-object video test from 2,304 to 1,482 MiB with identical masks. Offload is possible with headroom. — [fastforks/sam3](https://huggingface.co/fastforks/sam3)
- SECOND-HAND, conflicting: one cloud guide recommends 12 GB minimum, one blog says about 4 GB in fp16. Neither shows a measurement; both seen only in a search summary. — [Spheron](https://www.spheron.network/blog/deploy-sam-3-gpu-cloud/), [Medium](https://medium.com/@priyadarshinichavan/sam-3-1-is-here-and-it-changes-everything-about-real-time-object-tracking-7336ad0bd748)
- NOT FOUND: a half-precision run measured on a 4 GB card, and any image-mode VRAM number measured on SAM 3.1 itself (the 2 GB figures are SAM 3).

**Quantised, ONNX and CPU**
- CONFIRMED (publisher's test, 53 prompts, 6 images): int8 masks match bf16 at mean IoU 0.998, worst 0.983. — [unsloth/sam3.1](https://huggingface.co/unsloth/sam3.1)
- CONFIRMED (publisher's test): OpenVINO on an Intel CPU takes about 8.8 s per image at fp16 and 5.2 s at int8. One int4 variant dropped F1 from 0.99 to 0.79 on one set. — [kengboon/SAM3ov](https://huggingface.co/kengboon/SAM3ov)
- CONFIRMED: The official code has trouble on CPU even with `device="cpu"`. — [issue 406](https://github.com/facebookresearch/sam3/issues/406). Use the OpenVINO files or `transformers` for CPU.
- CONFIRMED: A C++/GGUF port exists (CPU and Metal; q4 about 0.7 GB). — [sam3.cpp](https://raw.githubusercontent.com/PABannier/sam3.cpp/main/README.md). A second GGUF set lists RTX 3060 timings. — [Asher-1/sam3-gguf](https://huggingface.co/Asher-1/sam3-gguf)

**Speed**
- CONFIRMED (RTX 3090, 1008 px, bf16): 110 ms to encode the image, then 22 ms per text detection. — [sam3 issue 424 comment](https://github.com/facebookresearch/sam3/issues/424#issuecomment-3791359152)
- CONFIRMED: `transformers` can encode the image once (`get_vision_features`) and reuse it for many prompts. It also returns a whole-class semantic mask and accepts positive and negative boxes with the text. — [SAM 3 docs source](https://raw.githubusercontent.com/huggingface/transformers/main/docs/source/en/model_doc/sam3.md)

**Prompt wording for small parts** (from Meta's own instructions to the agent that drives SAM 3)
- CONFIRMED: Use a short, direct, **singular** noun phrase. No articles, possessives, numbers, actions or comparisons. — [Meta agent prompt](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/agent/system_prompts/system_prompt.txt)
- CONFIRMED: A colour word is allowed and useful. If the part name fails, describe what it looks like: for a dog's nose, try "dog nose", then "black marking". — [same file](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/agent/system_prompts/system_prompt.txt)
- CONFIRMED: If a rare word fails, go more general ("statue" for "sundial"), then pick the right masks afterwards. — [same file](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/agent/system_prompts/system_prompt.txt)
- CONFIRMED: Whole-and-part naming is accepted: Meta's examples include "bird beak" and "person torso", and the `transformers` docs segment "ear". — [agent prompt](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/agent/system_prompts/system_prompt.txt), [docs](https://huggingface.co/docs/transformers/main/model_doc/sam3)
- CONFIRMED: Add a box on one example ("exemplar") when text misses. On COCO, text alone scored 56.4 AP, and text plus one example box 78.1 (AP+, positive images only, so not the same test; on that measure text alone is 58.8). — [SAM 3 paper, Table 3](https://arxiv.org/pdf/2511.16719)
- CONFIRMED: A box must show the same kind of thing as the text. "Fish" cannot be narrowed to its tail with a box; change the text to name the part. Boxes help most when some instances are missed or the concept is rare. — [SAM 3 paper, Sec. 2](https://arxiv.org/pdf/2511.16719)
- CONFIRMED: The default score threshold is 0.5. — [processor source](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/model/sam3_image_processor.py)
- CONFIRMED: ComfyUI accepts several parts in one prompt with a cap on each, such as `eye:2, window panels:4`, up to 32 tokens. That syntax belongs to ComfyUI. — [ComfyUI docs](https://docs.comfy.org/tutorials/utility/video-segment-sam3)
- NOT FOUND: any published result for "eyebrow", "iris", "eyelash", "bangle", "jhumka" or "bindi".

**Rented GPU that surely fits**
- CONFIRMED: RTX A4000 16 GB on RunPod Secure Cloud: $0.25 per hour. — [RunPod](https://www.runpod.io/gpu-models/rtx-a4000)
- CONFIRMED: RTX 3060 12 GB: median $0.09 per hour on demand, cheapest in stock $0.05, dated 16 Dec 2026. — [GetDeploying](https://getdeploying.com/gpus/nvidia-rtx-3060)
- NOT FOUND: a live vast.ai price. Its RTX 3060 page showed "No current offers". — [vast.ai](https://vast.ai/pricing/gpu/RTX-3060)

**Failures that matter to us**
- CONFIRMED: Zero-shot part names on **untextured grey** renders do badly: mIoU 18 % (chairs), 23 % (lamps), 60 % (tables), mean 33.5 %. The paper says lamps stay hardest, probably because parts are "often thin or small". — [PartPO, App. C, Table 7](https://arxiv.org/pdf/2611.29213)
- CONFIRMED: **The fix in the same paper:** freeze SAM 3 and learn one small offset per part name on the text embedding. Mean mIoU rose from 33.5 % to 78.7 %. Data: 420 synthetic shapes x 6 views, 800 steps, AdamW. — [PartPO, Sec. 3.3 and App. C](https://arxiv.org/pdf/2611.29213)
- CONFIRMED: Voting across views (drop grazing angles, need at least 2 agreeing views and a set share of the views that see the point) cut 3D part error by 53 % against direct back-projection. — [PartPO, App. D, Table 8](https://arxiv.org/pdf/2611.29213)
- CONFIRMED: Meta states that SAM 3 "struggles to generalize to fine-grained out-of-domain concepts", takes only simple noun phrases, and adapts quickly with small labelled sets. — [SAM 3 paper, App. B](https://arxiv.org/pdf/2511.16719)
- CONFIRMED: On stylised characters it generalises well but gives "coarser boundaries" than landmark methods. — [OmniFaceRig](https://arxiv.org/html/2606.08043v3)
- CONFIRMED (user reports): local results are weaker than Meta's web demo. One user closed most of the gap by lowering the confidence threshold to 0.4; another saw no change. — [sam3 issue 275](https://github.com/facebookresearch/sam3/issues/275)
- CONFIRMED: The encoder input is a fixed square, usually 1008 x 1008, whatever the render size. — [SAM 3 paper](https://arxiv.org/pdf/2511.16719)

**Distilled versions**
- CONFIRMED: EfficientSAM3 full models (11 June 2026) have 89-95 M parameters against 861 M. Tagged Apache-2.0. — [README](https://raw.githubusercontent.com/SimonZeng7108/efficientsam3/main/README.md), [weights](https://huggingface.co/Simon7108528/EfficientSAM3)
- CONFIRMED: Its GitHub repo has no `LICENSE` file at the standard path (404). The model is distilled from SAM 3, whose licence binds derivative works, so the Apache tag is doubtful. — [SAM License 1.b.i](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE)
- CONFIRMED: SAM3-LiteText shrinks only the text encoder and keeps SAM 3's image encoder. 2.1 GB at fp32, tagged Apache-2.0, same doubt. — [vil-uob/sam3-litetext-s0](https://huggingface.co/vil-uob/sam3-litetext-s0)
- NOT FOUND: an accuracy table for the EfficientSAM3 full models in the README, card or paper v1.

### Inferences
- **Recipe for our card:** separate venv, `transformers`, bf16, one image per call, inside `torch.inference_mode()`. Never load fp32 to the GPU first. This route avoids the official repo's Windows traps for images (triton import, numpy<2, the dtype crash). The flash-backend crash concerns video only.
- `from_pretrained("facebook/sam3.1")` will probably not work in `transformers`, because that repo ships only a `.pt`. Use facebook/sam3 (official, fp32 file cast to bf16 on load) or unsloth/sam3.1. For still images 3.1 promises no gain over 3.
- **Prompts to try, in order** (our wording, following Meta's rules): brow: "eyebrow", "black eyebrow"; iris: "iris", "pupil", "black circle"; lash: "eyelash", "black line"; bangle: "bracelet", "gold ring", "red bracelet"; jhumka: "earring", "gold earring"; bindi: "forehead dot", "red dot"; saree: "sari", "pink cloth", "gold trim". Common English words should beat Indian ones.
- **CPU fallback:** about 5-9 s per call on the publisher's Intel CPU. 40 views x 15 prompts is 600 calls, so about 1-1.5 hours if nothing is cached. Usable overnight, not for tuning. Our laptop CPU may be slower.
- **Rental choice:** 16 GB (A4000 class) is the cheapest class that surely fits image mode, since fp32 was reported at about 6 GB and the worst careless setup at about 14.5 GB. Our own rule wants Secure Cloud for customer data, which points to about $0.25 per hour. For prompt *tuning*, take 24 GB to be safe; no source gives its memory need.
- Run fp16 or bf16 at batch 1, one view at a time, threshold 0.3-0.5, and cache the image features. Peak should stay near 2-2.5 GB.
- Because the input is always about 1008 px square, use close-ups. A 150 mm figure filling the frame gives about 0.15 mm per pixel, so a 1 mm bangle is about 7 px. A 40 mm head filling the frame gives about 0.04 mm per pixel.
- **Clicks are a separate model.** The unsloth SAM 3.1 file is the text-and-box detector. In `transformers`, point prompts use the SAM 3 *tracker* class with facebook/sam3 weights ([docs](https://huggingface.co/docs/transformers/main/model_doc/sam3_tracker)). SAM 2.1 does the same job with a cleaner licence. A user also reports SAM 3.1 finding no object from points and boxes ([issue 555](https://github.com/facebookresearch/sam3/issues/555)), so the first face test should use text.
- Render **with the texture**. The 33.5 % figure is for grey renders. Nobody has measured textured figurines.
- Prompt tuning suits us: our approved models already carry a colour per triangle, so renders of them give free exact masks for "saree border", "jhumka" or "lash".
- The distilled versions are not needed: the int8 file (about 1 GB) should already fit.

### Gaps
- No half-precision measurement on 4 GB, and no published score for lash, iris, brow or bangles on 3D renders.
- Reddit VRAM threads could not be searched (the site blocks this tool).
- [A ComfyUI SAM 3 tutorial](https://stable-diffusion-art.com/sam3-comfyui-image/) returned 403.

## 2. SAM 2.1: dense part masks, turntable consistency, known problems

### Takeaway
SAM 2.1 has the cleanest licence and small weights, but it gives masks without names. It is best as a click or box segmenter and a fallback, not as the main labeller.

### Cited Findings
- CONFIRMED: Code and checkpoints are Apache-2.0 and ungated. — [README](https://raw.githubusercontent.com/facebookresearch/sam2/main/README.md), [API record](https://huggingface.co/api/models/facebook/sam2.1-hiera-large?blobs=true)
- CONFIRMED: Sizes: small 184 MB, base-plus 323 MB, large 898 MB. — [small](https://huggingface.co/facebook/sam2.1-hiera-small), [base-plus](https://huggingface.co/facebook/sam2.1-hiera-base-plus), [large](https://huggingface.co/facebook/sam2.1-hiera-large)
- CONFIRMED: The automatic mask generator has the knobs for small parts: `points_per_side` (default 32), `crop_n_layers` (default 0, re-runs on crops), `pred_iou_thresh` 0.8, `stability_score_thresh` 0.95, `min_mask_region_area`, `use_m2m` (extra refinement). `points_per_batch` (default 64) is the memory knob. — [source](https://raw.githubusercontent.com/facebookresearch/sam2/main/sam2/automatic_mask_generator.py)
- CONFIRMED: A user reports the generator hanging after several images in a loop. — [sam2 issue 566](https://github.com/facebookresearch/sam2/issues/566)
- CONFIRMED: For turntables, the GeoSAM2 authors found SAM 2 "produces poor segmentation quality on the first frame", because memory starts empty. Repeating the first frame helps. They also keep all 12 views in memory (azimuth steps at +25, 0 and -25 degrees) instead of only recent ones. — [GeoSAM2 paper](https://arxiv.org/pdf/2508.14036)
- CONFIRMED: The same paper says textureless renders are a serious problem for plain SAM 2, and fixes it with LoRA tuning on normal and point maps. — [GeoSAM2 paper](https://arxiv.org/pdf/2508.14036)
- CONFIRMED: GeoSAM2 weights are Apache-2.0, built on SAM 2.1 base-plus (CVPR 2026). — [model card](https://huggingface.co/VAST-AI/GeoSAM2)

### Inferences
- Suggested dense setup: start at `points_per_side` 64, `crop_n_layers` 1, `points_per_batch` 16 on 4 GB. This is a starting guess, not a sourced recipe.
- We own a triangle-ID buffer, so voting per triangle gives cross-view consistency more safely than video propagation. Use propagation only to carry one operator click around a turntable.
- Prompt points can also be projected from the mesh into every view, which avoids video memory altogether.

### Gaps
- NOT FOUND: measured VRAM for SAM 2.1 on 4 GB, or a benchmark of its automatic masks on stylised figurines.

## 3. Open-vocabulary alternatives

### Takeaway
Falcon Perception is the strongest clean-licence rival to SAM 3 (Apache-2.0, 0.6 B). The box detectors are older and weaker. YOLOE is a licence trap.

### Cited Findings

| Model | Licence (weights) | Size | Gives | Verdict |
|---|---|---|---|---|
| [Falcon Perception](https://huggingface.co/tiiuae/Falcon-Perception) | Apache-2.0, ungated | 2.53 GB fp32 | named masks | **Test as SAM 3 rival** |
| [Grounding DINO base](https://huggingface.co/IDEA-Research/grounding-dino-base) | Apache-2.0 | 0.93 GB | boxes | Box source for SAM 2.1 |
| [MM Grounding DINO large](https://huggingface.co/openmmlab-community/mm_grounding_dino_large_all) | Apache-2.0 | 1.38 GB | boxes | Same role |
| [LLMDet large](https://huggingface.co/iSEE-Laboratory/llmdet_large) | Apache-2.0 | 1.38 GB | boxes | Same role |
| [OWLv2 large](https://huggingface.co/google/owlv2-large-patch14-ensemble) | Apache-2.0 | 1.75 GB | boxes | Weaker than SAM 3 |
| [Florence-2 large](https://huggingface.co/microsoft/Florence-2-large) | MIT | 1.55 GB | captions, boxes, polygons | Naming aid at most |
| [CLIPSeg](https://huggingface.co/CIDAS/clipseg-rd64-refined) | Apache-2.0 | 0.60 GB | heat map | Old; skip |
| [X-Decoder](https://raw.githubusercontent.com/microsoft/X-Decoder/main/LICENSE) / [SEEM](https://raw.githubusercontent.com/UX-Decoder/Segment-Everything-Everywhere-All-At-Once/HEAD/LICENSE) | code MIT / Apache-2.0; weights licence not checked | - | named masks | Skip |
| [YOLOE](https://raw.githubusercontent.com/THU-MIG/yoloe/main/LICENSE) | **AGPL-3.0** | - | named masks | **Avoid in a product** |
| [DINOv3 ViT-L](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m) | DINOv3 License, manually gated | 1.21 GB | features only | Backbone for our own model |
| [TIPSv2 L/14](https://huggingface.co/google/tipsv2-l14) | Apache-2.0, ungated | 1.95 GB | text-aligned patch features | Clean backbone option |

All licence and size cells are CONFIRMED from the linked pages or their API records, unless the cell says otherwise.

- CONFIRMED: Falcon Perception reports 68.0 macro F1 on SA-Co against 62.3 for SAM 3, but is worse at saying "not present" (MCC 0.64 against 0.82), so it makes more false positives. These are the authors' own numbers. — [model card](https://huggingface.co/tiiuae/Falcon-Perception)
- CONFIRMED: Its longest input side defaults to 1024 px, and it uses PyTorch FlexAttention plus `torch.compile`. — [model card](https://huggingface.co/tiiuae/Falcon-Perception)
- CONFIRMED: On SA-Co/Gold boxes, OWLv2 scores 24.5 cgF1 against 55.7 for SAM 3. — [SAM 3 README](https://raw.githubusercontent.com/facebookresearch/sam3/main/README.md)
- CONFIRMED: The DINOv3 License is the same style as the SAM License, with no non-commercial clause in the grant. — [DINOv3 licence](https://raw.githubusercontent.com/facebookresearch/dinov3/main/LICENSE.md)
- CONFIRMED: [EUPE](https://huggingface.co/facebook/EUPE-ViT-B), another 2026 Meta encoder, is **non-commercial research only**. Avoid.
- CONFIRMED: SuperSAM (Dec 2026) joins Molmo3-4B to SAM 3.1 for long descriptions, with about 6.3 GB peak VRAM. Rented GPU only. — [SuperSAM](https://huggingface.co/Alissonerdx/SuperSAM)

### Inferences
- "Grounding DINO + SAM 2.1" is the fully Apache chain if SAM 3's licence or access becomes a problem. It is two models and older detection quality.
- Falcon's false positives matter less to us if we only ask for parts the plan says exist in that view.

### Gaps
- YOLO-World: its GitHub page returned 404 and the Hugging Face record was not readable, so its licence is NOT FOUND here.
- NOT FOUND: Falcon Perception's VRAM or Windows behaviour. Fp16 weights would be about 1.3 GB (arithmetic).

## 4. Face and human parsing models

### Takeaway
Almost every ready-made face parser is blocked by non-commercial data or code. Sapiens2 is the one strong parser we can use, but it has no eye, iris, lash or brow class. Those need MediaPipe for location plus SAM 3 for the mask, or our own small model.

### Cited Findings

**Blocked or doubtful**

| Model / dataset | What it gives | Terms | Verdict |
|---|---|---|---|
| [CelebAMask-HQ](https://raw.githubusercontent.com/switchablenorms/CelebAMask-HQ/master/README.md) | 19 face classes | "non-commercial research purposes only"; also bars commercial use of "derived data" | Do not train on it |
| [jonathandinu/face-parsing](https://huggingface.co/jonathandinu/face-parsing) | eyes, brows, lips, mouth, hair, glasses, earring, necklace | Card says non-commercial only | Avoid |
| [BiSeNet face-parsing](https://raw.githubusercontent.com/zllrunning/face-parsing.PyTorch/master/LICENSE) and its [LiteRT copy](https://huggingface.co/litert-community/BiSeNet-Face-Parsing-LiteRT) | 19 classes | MIT tag, but trained on CelebAMask-HQ | Grey; avoid for paid work |
| [LaPa](https://raw.githubusercontent.com/JDAI-CV/lapa-dataset/master/README.md) | 11 classes | "for non-commercial purposes" | Do not train on it |
| [iBug face_parsing](https://raw.githubusercontent.com/hhj1897/face_parsing/master/README.md) | 11 or 14 classes (brows, eyes, lips, inner mouth, hair, glasses) | Code MIT; README gives no terms for the iBugMask data | Grey |
| [segformer_b2_clothes](https://huggingface.co/mattmdjaga/segformer_b2_clothes) (ATR data) | clothes, hair, face, limbs | NVIDIA SegFormer licence | Avoid |
| [segformer_b3_clothes](https://huggingface.co/sayeed99/segformer_b3_clothes) | same classes | **Tagged MIT, but its own text points to the NVIDIA licence** | Trap; avoid |
| [FASHN human parser](https://huggingface.co/fashn-ai/fashn-human-parser) | 18 classes incl. jewelry, scarf, glasses | NVIDIA SegFormer licence; 384x576 input | Avoid |
| Sapiens v1 | 28 body parts | CC BY-NC 4.0 ([card table](https://huggingface.co/fastforks/sapiens)) | Avoid |

All rows CONFIRMED at the links.
- CONFIRMED: The NVIDIA SegFormer licence allows only non-commercial use, defined as "research or evaluation purposes only", and covers derivative works. — [licence](https://raw.githubusercontent.com/NVlabs/SegFormer/master/LICENSE)

**Usable: Sapiens2 segmentation**
- CONFIRMED: Same style of grant as SAM 3, no non-commercial clause. Extra limits: no surveillance, **no "biometric processing"**, no deepfakes, and Meta may audit your use. — [Sapiens2 licence](https://raw.githubusercontent.com/facebookresearch/sapiens2/main/LICENSE.md)
- CONFIRMED: 29 classes including Hair, Face_Neck, Eyeglass, Upper_Clothing, Lower_Clothing, Apparel, hands, arms, feet, Upper/Lower_Lip, Upper/Lower_Teeth, Tongue. **No eye, iris, lash, brow, beard, jewellery or saree class.** — [SEG.md](https://raw.githubusercontent.com/facebookresearch/sapiens2/main/docs/SEG.md)
- CONFIRMED: Ungated. 0.4B model is 1.63 GB at fp32, 1B is 5.88 GB. — [0.4B](https://huggingface.co/api/models/facebook/sapiens2-seg-0.4b?blobs=true), [1B](https://huggingface.co/api/models/facebook/sapiens2-seg-1b?blobs=true). An fp16 ONNX of the 0.4B is 0.81 GB. — [WeReCooking/sapiens2-onnx](https://huggingface.co/WeReCooking/sapiens2-onnx)
- CONFIRMED: Authors' test: 79.5 % mIoU for 0.4B and 81.7 % for 1B, against 58.2 % for the old 2B. The small model loses little. — [Sapiens2 paper, Table 4](https://arxiv.org/pdf/2604.21681)
- CONFIRMED: Output is full 1024x768, and the paper shows earrings, chains, lips and teeth separated. All training and test photos are real people. — [Sapiens2 paper](https://arxiv.org/pdf/2604.21681)

**Usable: MediaPipe (Apache-2.0)**
- CONFIRMED: Selfie multiclass: 6 classes (background, hair, body-skin, face-skin, clothes, others), 256x256 input, 16 MB, Apache-2.0. — [model card](https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Multiclass)
- CONFIRMED: Face landmarker: 478 landmarks and 52 blendshapes. — [docs](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker)

**On stylised faces**
- CONFIRMED: On human characters, face landmarks found 92 % of faces, Sapiens 88 %, SAM 3 78 %; all combined reached 100 %. For human faces the authors use landmarks for eyes and mouth, and Sapiens for nose and skin. — [OmniFaceRig](https://arxiv.org/html/2606.08043v3)
- CONFIRMED: Fine-tuning Sapiens on about 10,000 labelled images raised mean mIoU from 62.1 % to 87.3 %. It took 8x A100 for about 24 h, and the images cannot be released. — [OmniFaceRig](https://arxiv.org/html/2606.08043v3)
- CONFIRMED: On childlike drawings, Sapiens v1 "frequently confuses semantic labels", and a model built on SAM's encoder did better (54.8 % against 43.6 % mIoU). — [ChildlikeSHAPES](https://arxiv.org/pdf/2504.08022)
- SECOND-HAND (maker's claim, no numbers): a ComfyUI pack for 3D game characters uses MediaPipe to *locate* each feature, then prompts SAM 3 with a box, points on the feature and negative points on its neighbours. It says this fixes painted brows that sit away from the landmarks, and keeps one refinement pass because more shrinks masks on stylised renders. — [node page](https://comfy.icu/node/BD_MediaPipeSAM3FaceSegment)
- CONFIRMED: The same pack sets aside photo-trained human parsers for stylised art. — [README](https://raw.githubusercontent.com/BizaNator/ComfyUI-BrainDead/HEAD/README.md). No `LICENSE` file was found at its root, so copy the idea, not the code.

### Inferences
- Our finding that MediaPipe outlines are "too small/offset" on chibi heads fits the pack's approach: use landmarks as a pointer, never as the edge.
- Fine-tuning data is our real advantage. Approved models give exact labels at zero licence risk. A clean backbone (TIPSv2, DINOv3 or Sapiens2) plus a small head avoids every dataset above.
- Parsing a *render* of a figurine is probably not "biometric processing", but running Sapiens2 on **customer photos** is closer to it. Keep Sapiens2 on renders and have the clause checked.

### Gaps
- NOT FOUND: any commercially usable parser with iris, lash and brow classes.
- NOT FOUND: Sapiens2 on 3D renders or cartoons, and its VRAM. The closest number is Sapiens **v1** 0.3B at 2.5 GB (original code) or 1.3 GB (optimised), fp16, 1024x2048. — [fastforks/sapiens](https://huggingface.co/fastforks/sapiens)
- The ATR and LIP dataset terms were not read at their own pages.

## 5. Matting and boundary refinement

### Takeaway
Matting models find the edge between subject and background, or need a trimap. Our edges are between two colours on one surface, so final edges should come from the clay creases and the existing graph cut, not from a matting network.

### Cited Findings
- CONFIRMED: BiRefNet is MIT, and its author states the weights may be used commercially even though some training sets are research-only (his own legal view, not advice). — [BiRefNet README](https://raw.githubusercontent.com/ZhengPeng7/BiRefNet/main/README.md)
- CONFIRMED: Memory at 1024x1024: BiRefNet 3.5 GB at fp16, V2 3.2 GB, V2 lite 2.0 GB. — [BiRefNet README](https://raw.githubusercontent.com/ZhengPeng7/BiRefNet/main/README.md)
- CONFIRMED: BEN3 (Dec 2026) is MIT, but the part that refines boundaries is held back for paying customers. — [BEN3](https://huggingface.co/PramaLLC/BEN3)
- CONFIRMED: ViTMatte small is 103 MB and tagged Apache-2.0, trained on Composition-1k. — [model](https://huggingface.co/hustvl/vitmatte-small-composition-1k). The terms of that dataset were not checked.
- CONFIRMED: CascadePSP code is MIT. — [licence](https://raw.githubusercontent.com/hkchengrex/CascadePSP/master/LICENSE). SAM-HQ weights are tagged Apache-2.0. — [SAM-HQ](https://huggingface.co/syscv-community/sam-hq-vit-base)
- CONFIRMED: Bria RMBG-2.0 and 3.0 carry Bria's own licence, and the RMBG-3.0 ComfyUI copy is CC BY-NC. — [RMBG-3.0](https://huggingface.co/briaai/RMBG-3.0), [Comfy copy](https://huggingface.co/briaai/RMBG-3.0-Comfy)

### Inferences
- Background removal is not needed: we render the mesh, so the silhouette is exact.
- Sub-pixel edges are cheaper from geometry: zoom in, vote per triangle, then snap the border to the nearest crease and smooth it with the current contour split.

### Gaps
- NOT FOUND: a permissive model shown to refine colour-to-colour borders on one surface.

## 6. Vision-language models that can name regions, on 4 GB

### Takeaway
Qwen3-VL-2B or Qwen3.5-2B (both Apache-2.0) should fit 4 GB when quantised and can list "which part is which colour". Treat the answer as a draft for a person to check, not as a mask.

### Cited Findings
- CONFIRMED: Qwen3-VL-2B: Apache-2.0; Q4 1.11 GB or Q8 1.83 GB, plus a 0.45 GB vision file. — [official GGUF](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF)
- CONFIRMED: Qwen3-VL-4B: Apache-2.0; Q4 2.50 GB plus 0.45 GB. — [official GGUF](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct-GGUF). SECOND-HAND: one guide says it needs at least 6 GB and calls the 2B viable on 4 GB; it does not say how it measured. — [Codersera](https://codersera.com/blog/qwen3-vl-4b-vs-qwen3-vl-8b-benchmarks-vram-guide/)
- CONFIRMED: Newer Qwen3.5-2B and 4B (Feb 2026) are Apache-2.0; Q4 files are 1.28 GB and 2.74 GB. — [2B](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF), [4B](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF)
- CONFIRMED: Also Apache-2.0: [Gemma 4 E2B](https://huggingface.co/google/gemma-4-E2B-it) (10.2 GB unquantised), [Moondream2](https://huggingface.co/vikhyatk/moondream2) (3.9 GB), [InternVL3.5-2B](https://huggingface.co/OpenGVLab/InternVL3_5-2B) (4.7 GB), [Molmo3-4B](https://huggingface.co/allenai/Molmo3-4B) (Nov 2026, about 19.5 GB at full precision).
- CONFIRMED: Moondream**3** is tagged "other", not Apache. — [moondream3](https://huggingface.co/moondream/moondream3-preview)

### Inferences
- A short part list per job (`part, colour, which person`) is small. A stronger hosted model already in use in our workflow would do this step better than a 2 B model. Local only matters for privacy or automation.
- Useful split of work: the language model writes the part list, SAM 3 finds each part, the texture decides the colour inside the mask.

### Gaps
- NOT FOUND: measured VRAM on 4 GB, or any test on saree, jhumka or bindi naming.

## 7. Ranked shortlist and the cheapest test for each

### Takeaway
Start with SAM 3.1 for both jobs, prompted differently. One evening on one approved model decides it, with no rental and no training.

### Cited Findings
The evidence is in sections 1-6. The ranking and tests below are our judgement.

### Inferences

| Job | Pick | Why | Fallback |
|---|---|---|---|
| **Body regions** | **SAM 3.1 bf16, text prompts, textured renders, vote per triangle** | Only strong model that takes words like "saree border" or "bangle"; about 2 GB measured for SAM 3 at fp16; commercial use allowed as read | **Sapiens2-seg 0.4B** for hair, skin, clothes, glasses, hands; then split clothes by texture colour |
| **Face features** | **MediaPipe location + SAM 3.1 text and box prompts, on head close-ups** (clicks need the SAM 3 tracker, see below) | Landmarks find 92 % of human faces; SAM 3 finds the painted shape; no usable parser has iris, lash or brow | **SAM 2.1 base-plus with one operator click per feature** (Apache-2.0). Sapiens2 for lips and teeth |

**Next step if the pick is close but not good enough:** tune SAM 3's prompts on renders of our approved models, on a rented GPU. Precedent: 33.5 % to 78.7 % mIoU with the model frozen ([PartPO](https://arxiv.org/pdf/2611.29213)).

**Test set (shared):** one approved semi-realistic couple bust and one approved Pixar figure. Both have final labels per triangle, so every render has an exact answer key.

1. **Test 0, memory (kill in minutes).** New venv, `transformers`, bf16 (unsloth/sam3.1, or facebook/sam3 cast to bf16). Close other GPU programs, run one 1008 px render with 15 prompts, log peak memory and seconds. *Kill locally if* peak passes 3.6 GB or one image takes over 30 s (it is spilling); then rent a 16 GB card at about $0.25 per hour.
2. **Test 1, body.** 15 textured views, about 12 prompts, vote per triangle (drop grazing angles, at least 2 views). Score against the approved labels. *Keep if* hair, skin and each main garment reach 0.90 IoU and bangles or borders are found in most views. *Kill if* garments stay under 0.75 after trying three wordings each.
3. **Test 2, face.** 5 head close-ups (yaw 0, ±35, ±60). Compare (a) text only, (b) text plus a MediaPipe box, (c) clicks at the MediaPipe points with the SAM 3 tracker or SAM 2.1, for eye white, iris, lash, brow, lip, teeth. Measure edge error in mm at print size. *Keep if* iris and brow edges stay within 0.2 mm (half a 0.4 mm nozzle). *Kill if* lash and iris merge in most views.
4. **Test 3, fallbacks.** Same renders through Sapiens2-seg 0.4B, and SAM 2.1 with clicks. *Keep Sapiens2 if* hair and skin beat SAM 3.
5. **Test 4, rival.** Falcon Perception on the Test 1 renders, only if SAM 3 misses thin parts.

The IoU and mm limits are proposed by us, not taken from a source.

**Before Test 0:** access to Meta's SAM repos is granted. The owner still has to approve the downloads: 1.7 GB (unsloth/sam3.1 bf16) or 3.4 GB (facebook/sam3), then 0.8-1.6 GB for Sapiens2 and 0.3 GB for SAM 2.1. Using Sapiens2 accepts a second Meta licence.

### Gaps
- No source tests any of these models on textured figurine renders, Indian clothing or jewellery. Only our own test can settle it.
- Speed on the RTX 3050 laptop is unknown. Published times are from an RTX 3090 and an RTX 5060 Ti.
