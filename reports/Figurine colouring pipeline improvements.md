# Fix faces upstream, then verify every slice

Most of our review rounds come from face features and colour leaks. Much of the rest is caused before colouring begins. In our records, eyes recur in at least 10 jobs, mouths in at least 7 and brows in at least 8; leaks recur in at least 7. Three heavy jobs took between 13 and more than 30 revision rounds each. On the army-officer couple, 3 of 5 paid Tripo runs went on errors in ChatGPT back views ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). Commercial and open-source tools now cover only the easy half of our colouring step. Bambu Studio 2.7, Meshy Multi-Color, Hitem3D and several GitHub projects reduce a texture to 4–16 filament regions by clustering colours. People who use them still repaint by hand for about 20 minutes per model and report "imprecise borders". None of the sources found reports small eyes or lips printing reliably from auto-colouring alone ([3DPrintscape](https://3dprintscape.com/tripo-ai-3d-print-stress-test); [VoxelMatters](https://www.voxelmatters.com/the-exhilarating-fun-of-creating-full-color-3d-printed-figures-with-ai-and-mimaki-technology/)). So our own Python colouring should stay at the core. Ordered by review rounds saved per day of effort, the improvements are:

- two process gates that take hours each: a signed per-job style-and-palette spec, and a 2D art checklist that must pass before Tripo;
- consolidating and committing the November tools;
- slicing every deliverable from the command line, now that Snapmaker Orca 2.4.2 and OrcaSlicer 2.5 have fixed their CLIs;
- then building, in order: a delivery gate with defect fixtures, label transfer from the approved art to the mesh, face placement driven by the art, and a tilt-aware pause planner with a G-code checker.

Our `paint_color` code table is correct: OrcaSlicer's source gives slot 3 = `0C` and slot 5 = `2C`, which is exactly what `mesh3mf.PAINT_CODES` writes ([OrcaSlicer TriangleSelector.cpp](https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/src/libslic3r/TriangleSelector.cpp)). Our 4 GB RTX 3050 cannot run any open 3D generator. Hosted runs cost $0.25–$1.20, against about $0.55–$0.60 for one of our Tripo runs, so the limit on generation is the defect rate, not the price ([fal TRELLIS.2](https://fal.ai/models/fal-ai/trellis-2/llms.txt); [Tripo pricing](https://developers.tripo3d.ai/en/pricing)). The ranking is reasoned from our records and the sources; it has not been measured. Reddit could not be searched. Every recommendation ends with a test to run on the next job.

## Faces and leaks drive the rounds; upstream errors drive the regenerations

Our own job records are the strongest evidence in this report, because they show where the money actually went.

| Job | Revision rounds | Tripo cost | Outcome |
|---|---|---|---|
| Family #00025 | At least 13 colour and geometry rounds | Four paid runs, **225 credits** | "already been printed twice at a loss" |
| Army-officer and doctor couple | About **26 owner requests** | At least **235 credits** across five runs | — |
| Man-with-drink | More than **30 rounds** across four lines | — | **15 of 19 owner iterations** on one line were the mouth |

Only one job was approved on its first colour pass: the cap bust. On that job, eyes, brows and teeth were designed in 2D at 80 px/mm and cut into the mesh with `decal_refine`, instead of being read from the texture. Between 17 and 30 November the Tripo balance fell from 1,530 to 1,110 credits ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). The table below maps each recurring defect class to where it starts and to the numbered plan items in the last section.

| Defect class | Recurrence in our records | Where it starts | Plan items |
|---|---|---|---|
| Eyes, pupils, irises, lashes | **At least 10 jobs**. Seven pupil complaints in one version of the army couple | Several causes: the texture has no sclera; per-triangle paint straightens iris arcs; eyes were designed in the world front view on a turned head | 1, 6, 7 |
| Mouth, teeth, lips | **At least 7 jobs**. 15 of 19 iterations on man-with-drink r4 | Tripo makes clay teeth, and preferences flip (lipstick added, then removed) | 1, 7 |
| Brows, hairlines, beards | **At least 8 jobs** | Sawtooth per-triangle edges, and smoothing that "destroyed eyebrows" | 6, 7, 12 |
| Leaks at contacts and thin parts | **At least 7 jobs**. Five rounds on the hiker. A 1,672.9 mm² navy rectangle on a tee back that our checks missed | Colour choices driven by the texture, plus baked shading | 5, 6, 10 |
| Likeness, pose, hands | Four-finger palms; a missing arm, then "2 pocket hands"; "totally different people" | ChatGPT views and the generator | 2, 5, 9 |
| Sculpted bumps and clay | Bindis "like a pimple"; strands of hair; clay lower teeth | Small details in the art that Tripo sculpts | 2 |
| Tilt and pause plans | Hiker, garland, army couple, six-colour couples | Planned upright, printed tilted | 8 |
| Slicer import and file format | Blank plate; reversed faces shipped twice; colorgroup file imported with no colour; 12 non-manifold edges | Our parser reads the file differently from the slicer | 3, 4, 5 |
| Physical fit | Curved soles with only 306 mm² within 0.6 mm of the floor; stick tips floating off the bed | Not checked before printing | 5 |

Two patterns in these records matter more than any single defect.

**Many rounds start before colouring.** The wrong arms in ChatGPT back views cost three extra Tripo runs on one couple. Four-finger palms ended with the family model regenerated on H3.5. A texture with no sclera produced skin-coloured eye whites. No colouring improvement can repair any of these ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

**Several "fixes" were undone the same day.** Reviews mix defect reports with taste. The Codex mouth, lipstick, smile creases, two-tone hair and enlarged eyes were each made and then reverted ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). A written spec agreed before colouring removes that kind of round trip at almost no cost.

The manual workload explains why every job starts again at round-one quality. Each model gets its own hand-measured millimetre constants: collar boxes, finger bases, iris centres traced on 0.1–0.2 mm grids, and a teeth line fitted as z = 116.82 + 0.364 (x − 3.0). One army-couple folder holds 79 Python files. The shared colouring library on the Codex repository's main branch has only 10 scripts, and it lacks the `decal_refine.py` used on most recent jobs ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

Most of this work has not been committed. Only 5 of the 51 commits in this repository are dated after 15 November, and all five are session-log entries. `docs/auto_coloring.md` carries 476 uncommitted lines.

Some guidance is out of date. The colorize skill still tells agents that "`--encoding colorgroup` is the default and is what Bambu actually reads" ([figurine-colorize SKILL.md](../.claude/skills/figurine-colorize/SKILL.md), line 110). But Snapmaker Orca imports colorgroup files with no colour, which is how the barista round-3 file reached the owner.

The backlogs are well reasoned but unbuilt. None of the six playbook experiments is done. One of five Codex improvement proposals is confirmed. None of the five opportunities in the Gemini-side audit has an implementation ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

Our verification is strong on file validity and weak where defects actually show up. Every delivery runs `verify_3mf` and `render_3mf`. Since 28 November every exported file is also decoded and rendered from eight sides plus top and bottom. Yet "Not sliced" appears on essentially every delivery, because the Snapmaker Orca 2.4.1 CLI crashes (segfaults) on our 3MFs. The escapes cluster in four places ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)):

- **The file-format layer, where the slicer reads the file differently from our parser.** Examples: a blank plate; reversed faces shipped twice; an Orca re-save that silently changed the slot of 50,276 faces.
- **Hidden surfaces.** Dad's arm was navy. A rectangle on the back of his tee was caught by Gemini's 360-degree audit, not by ours.
- **Geometry the art implies but the mesh lacks.** Fingers, sclera and flat soles.
- **How the face looks at print scale.**

Every "run it locally" idea below is judged against the actual machine:

- an RTX 3050 Laptop GPU with **4 GB of VRAM**;
- **15.7 GB of RAM**;
- about **12.6 GB of free disk**;
- CUDA PyTorch installed only in the global Python, not in the `e3d` environment where the colouring tools run ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

`e3d` already has PyMaxflow, manifold3d, PyMeshLab, MediaPipe, OpenCV, onnxruntime, moderngl and the fal.ai client. CPU geometry tools and small ONNX models fit on this machine. Large generation and segmentation models do not.

## Most paid regenerations are bought in the 2D art

Every vendor and practitioner source agrees with our own failed experiments: generators copy their input, and the cheapest place to fix a hand, a bindi or a pose is the 2D art.

- Meshy's help centre says stylised inputs "produce more artifacts on hands, faces, and thin features". It tells users to keep hands and face "unobstructed and reasonably large in frame", and warns that "text prompts alone are not a reliable way to control pose" ([Meshy help](https://help.meshy.ai/en/articles/16102152-fix-character-pose-face-and-hand-issues-in-meshy)).
- Tripo's own guidance is to regenerate rather than repair a weak likeness, and to rebuild only the bad hand part ([Tripo blog](https://www.tripo3d.ai/blog/explore/ai-3d-model-generator-and-hands-feet-anatomy-common-errors), search summary).
- Sculptors on the Nomad forum trace fused fingers to "not enough geometry" ([Nomad forum](https://forum.nomadsculpt.com/t/avoid-merging-parts-like-fingers-to-merge-together-when-remeshing/6124)).

Our rules already say this: remove bindis and moles, keep hair solid, use plain clothes with borders, count fingers before Tripo, and add a finger to the original hand ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). What is missing is enforcement. The army couple's three extra runs and the family's four-finger regeneration both went through the art stage unchecked. The art checklist should block the Tripo step, the same way the approval gate already blocks Stage 3.

**Multi-view input is the second lever before Tripo, and for couples it is a trap.**

- Tripo's multi-view endpoint takes front, left, back and right views. It requires that "all images should show the same object" with "consistent lighting" ([Tripo multiview docs](https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard)).
- Our ChatGPT side views re-pose couples and swap who hugs whom. Side views projected onto a mesh matched only 48–61% ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).
- Hunyuan 3D 3.1 takes up to eight views, and Meshy, Rodin and Hitem3D accept several. But every claim that extra views improve faces or backs comes from a vendor; no independent measurement was found ([fal Hunyuan 3.1](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt); [CGWorld](https://cgworld.jp/flashnews/01-202602-TencentHY3D.html)).

The safe rule is **the approved front plus a back view in an identical pose, both shown to the customer**. A real back view is also the only input that tells the texturer what the back looks like. That makes it the direct fix for one garment's colour bleeding onto the back of another.

**No independent benchmark covers the late-2026 generators on stylised humans, so we have to choose on our own renders.**

- **Tripo H3.5 Preview:** announced 25 November, up to 5 million faces. It is in Studio only and not yet in the API, whose latest listed model is H3.1. Its "print-ready" claims come from the vendor ([Tripo models](https://developers.tripo3d.ai/en/docs/models-and-versions); [freshweights](https://freshweights.com/launch/tripo-h3-5-preview-high-fidelity-3d-generation-aimed-at-print-ready/); [VoxelMatters](https://www.voxelmatters.com/tripo-ai-previews-its-h3-5-model-and-polipop-agent-for-3d-printing-at-formnext/)).
- **Hunyuan 3D 3.1:** released January 2026, hosted only, takes up to eight views ([CGWorld](https://cgworld.jp/flashnews/01-202602-TencentHY3D.html)).
- **Rodin Gen-2.5:** adds Part Refine, Partial Redo and BANG part splitting. These target exactly a bad face or hand ([Hyper3D changelog](https://hyper3d.ai/changelog); [3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)).
- **TRELLIS.2 (Microsoft, MIT licence):** won **66.5%** of preferences against **13.3%** for Hunyuan3D 2.1, but in its authors' own user study ([TRELLIS.2 paper](https://arxiv.org/html/2512.14692)).
- **The one portrait comparison found online:** it rated Tripo's resemblance strongest and Meshy's features "softened". Its author calls it a first experience, not a test ([Vitalify](https://www.vitalify.asia/en/blog/ai-image-to-3d-generators-comparison)).
- **Known open problems:** distorted human faces are an open issue on Hunyuan3D-2's tracker ([GitHub #240](https://github.com/Tencent-Hunyuan/Hunyuan3D-2/issues/240)). TRELLIS.2 users report "duplicate inner mesh walls" in most generations ([GitHub #140](https://github.com/microsoft/TRELLIS.2/issues/140)).

**Price no longer limits generation, but our GPU does.**

| Generator | Cost per run |
|---|---|
| One of our Tripo runs (55–60 credits at $0.01 per credit) | about **$0.55–$0.60** |
| Hunyuan 3D 3.1 Pro on fal.ai | $0.375, plus $0.15 per add-on (maximum $0.825) |
| TRELLIS.2 on fal.ai | $0.25–$0.35 |
| Rodin Gen-2.5 on fal.ai | $0.40 |

Sources: [Tripo pricing](https://developers.tripo3d.ai/en/pricing); [fal Hunyuan 3.1](https://fal.ai/models/fal-ai/hunyuan-3d/v3.1/pro/image-to-3d/llms.txt); [fal TRELLIS.2](https://fal.ai/models/fal-ai/trellis-2/llms.txt); [fal Rodin](https://fal.ai/models/fal-ai/hyper3d/rodin/v2.5/llms.txt).

A sweep of three or four candidates per approved render therefore costs about $2–$3. Running any of these models on our machine is out:

- TripoSG needs at least 8 GB of VRAM.
- Hunyuan3D-2mini needs 5 GB, and Hunyuan3D-2.1's shape stage about 10 GB.
- TRELLIS.2 officially needs 24 GB, and the best community patch still peaks at 7.28 GiB on a 12 GB card.

Sources: [TripoSG](https://github.com/VAST-AI-Research/TripoSG); [ComfyUI Hunyuan3D-2](https://docs.comfy.org/tutorials/3d/hunyuan3d-2); [Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1); [TRELLIS.2 #188](https://github.com/microsoft/TRELLIS.2/issues/188). Hosted runs through fal.ai are the realistic route.

Licences also matter here:

- **Hunyuan's open weights** exclude the EU, the UK and South Korea, cap use at 1 million monthly active users, and forbid using outputs to improve other models ([Hunyuan 2.1 licence](https://huggingface.co/tencent/Hunyuan3D-2.1/blob/main/LICENSE)).
- **TRELLIS.2** is MIT, but it depends on NVIDIA's nvdiffrast, whose licence allows only non-commercial use. The question is under discussion on the project tracker ([TRELLIS.2 #22](https://github.com/microsoft/TRELLIS.2/issues/22); [nvdiffrast licence](https://raw.githubusercontent.com/NVlabs/nvdiffrast/main/LICENSE.txt)).
- **Hosted endpoints:** using fal's hosted endpoints moves these questions to fal's own terms, which this research did not review.

**Tripo has useful settings we cannot script today, because our API key returns 403 and all generation goes through the web Studio** ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). The API's texture task takes:

- a `delight` flag with texture model `v3.5-20260815`;
- a fixed `model_seed`, so the same geometry can be re-textured;
- `texture_prompt.images` for front, left, back and right views.

A texture task costs 10–30 credits ([Tripo texture docs](https://developers.tripo3d.ai/en/docs/models-texture); [Tripo pricing](https://developers.tripo3d.ai/en/pricing)). An independent reviewer showed why de-lighting matters for filament colours. With Remove Lighting off, Bambu Studio found three muddy colour clusters. With it on, it found five, including a spurious green. At four colours, the lighthouse's stripes disappeared ([3DPrinting.com review](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/)). This matches our own result that a 20-credit Remove Lighting re-texture removes shadow patches. It also warns that a de-lit texture still needs a palette sanity check.

Four other facts about generation:

- **Wrong orientation can pass silently.** A Tripo export can report success with the wrong orientation ([Tripo image-to-model docs](https://developers.tripo3d.ai/en/docs/generation-image-to-model/standard)).
- **H3.5 runs can vanish.** One H3.5 run silently vanished after about 75 minutes and was refunded.
- **A Tripo endpoint is closing.** Tripo segmentation v1, which the `figurine-blockcolor` and `figurine-split` skills call, shuts off on 1 December 2026 ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).
- **Set the face count when generating, not afterwards.** fal's TRELLIS.2 guide warns that simplifying below 0.8 "may collapse fine details like fingers, facial features" ([fal TRELLIS.2 guide](https://fal.ai/learn/devs/trellis-2-image-to-3d-prompt-guide)).

**An untested idea: generate the head separately.** It follows from how these models work. A 20 mm head gets only a small share of a fixed-resolution model. Generating the head-and-shoulders crop on its own and merging it onto the body would give the face the full budget. No practitioner write-up of this was found. Rodin's BANG plus Part Refine is the closest product version of the idea ([3Dnatives](https://www.3dnatives.com/en/hyper3d-rodin-gen-2-5-ai-3d-print-preparation-10092026/)). Testing it costs one extra generation. It addresses our memory rule that a 20 mm head cannot carry a face in six filaments.

**Photo-figurine sellers handle the same problem through customer process.** The ones with reputations to protect put a human between the AI and the print:

- RepliToy describes digital sculpting and hand finishing ([RepliToy Trustpilot](https://www.trustpilot.com/review/replitoy.com)).
- DrMaker3D sends "a 3D preview first" and takes payment "only after you approve" ([DrMaker3D](https://drmaker3d.com/pages/custom-3d-printed-figures)).

Customer reviews punish silence and likeness misses most. Cutebuddi's 86 Trustpilot reviews split 46% five-star and 43% one-star, with complaints of 6–8-week waits, unanswered emails and "Looks nothing like my dog" ([Cutebuddi](https://ca.trustpilot.com/review/cutebuddi.com)). RepliToy's 4.6 rating rests on communication. Bambu forum users complain that AI hero images "look nothing like the real print" ([Bambu forum](https://forum.bambulab.com/t/can-we-stop-allowing-people-to-post-ai-gen-images-as-primary-image/102885)), which supports our rule of sending previews rendered in actual filament colours. Seller pages reportedly offer anywhere from "unlimited revisions" to one included round with paid extras ([getfiguro](https://getfiguro.com/), search summary across several sellers). A stated revision allowance belongs in the same signed spec as the eye and palette rules.

## Off-the-shelf colour tools cluster pixels; none understands a face

### Every shipping tool is colour clustering plus speck removal

The texture-to-filament step, which was our main reason for writing code, is now a product feature.

| Tool | What it does | Limits and caveats |
|---|---|---|
| **Bambu Studio 2.7** | Converts textured OBJ, glTF and GLB files "directly into multicolor painting". The 2.8.1 beta adds automatic colour decomposition matched to the filament library | No Draco-compressed GLB, no multi-texture models ([Bambu 2.7.0](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.07.00.55); [Bambu 2.8.1](https://newreleases.io/project/github/bambulab/BambuStudio/release/v02.08.01.55)) |
| **Meshy Multi-Color** | 1–16 colours, a noise-reduction slider, a Cartoon/Realistic switch, editable slot hex codes, "Send To" Snapmaker Orca | Pro plans only. Claims 97% of 75 internal figurine models sliced without repair dialogs, a vendor figure ([Meshy tutorial](https://www.meshy.ai/tutorials/multicolor-3d-printing-with-meshy)) |
| **Hitem3D multicolor (fal.ai)** | Reduces a GLB to at most eight colours for $0.40 | Cannot output 3MF ([fal Hitem3D](https://fal.ai/models/hitem3d/hi3d/multicolor/llms.txt)) |
| **Tripo "Export Multi-Color Printable File"** | A vertex-colour OBJ | No reduction to your filaments ([3DPrinting.com review](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/)) |
| **OrcaSlicer 2.5** | Imports textured models and reduces them to a chosen colour count | On multi-tool printers, only up to the toolhead count, so it cannot plan a five- or six-colour U1 job ([OrcaSlicer 2.5.0 notes](https://www.orcaslicer.com/wiki/releases/release_2_5_0_alpha)) |
| **Open source:** Dark-STL, Texture2Paint, DitherForge, paint-to-print-3d, bambu-studio-ai | The same job, openly. DitherForge (MIT) is the only one tested end to end on a Snapmaker U1 | DitherForge dithers, which adds speckle to flat Pixar colours ([DitherForge](https://github.com/rtwfroody/ditherforge); [Texture2Paint](https://github.com/EllsworOpan/Texture2Paint); [Dark-STL PR #33](https://github.com/DrFlGd/Dark-STL/pull/33); [bambu-studio-ai](https://github.com/heyixuan2/bambu-studio-ai)) |

**None of these tools labels by part or by the art, handles touching parts, or designs eyes.**

Practitioner reports confirm the gap:

- **Tokyo maker space:** cut Bambu's suggested 32 colours to four, then hand-painted out the speckle that shadow gradients left ([Tokyo Makers](https://note.com/tokyomakers/n/nf2ddd773e081?hl=en)).
- **3DPrintscape:** a Tripo owl's automatic regions "did not transfer cleanly" and took about 20 minutes to repaint. A clean cartoon bulldog needed no repainting ([3DPrintscape owl](https://3dprintscape.com/tripo-ai-3d-print-stress-test); [3DPrintscape bulldog](https://3dprintscape.com/meshy-ai-photo-to-3d-print-workflow)).
- **VoxelMatters:** FDM results were "weaker up close", with "imprecise borders" after MakerLab colour reduction ([VoxelMatters](https://www.voxelmatters.com/the-exhilarating-fun-of-creating-full-color-3d-printed-figures-with-ai-and-mimaki-technology/)).
- **Bambu forum:** members advise using MakerLab meshes "as a base for proportions" ([Bambu forum](https://forum.bambulab.com/t/testing-out-the-new-image-to-3d-makerlab-tool/133268)).
- **Character designers who want clean eyes** build them as separate glued parts, or paint them after printing. One guide notes that eyes "share their layers with the skin around them" ([Meshcast](https://meshcast.app/guides/multicolor-3d-printing-without-ams), search summary; [MakerWorld multipart example](https://makerworld.com/en/models/2608685-monkey-d-luffy-no-ams-multicolor-multipart)).

Our own experiments say the same in more detail ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)):

- The third-party e3d colouriser, untuned, left **17.4% of faces black against our 13.0%**. Its automatic face mode found no eyes on semi-realistic Tripo faces.
- k-means routing of Tripo's texture sent shaded cream to gold and brown irises to skin.
- Every method that works for us now replaces a texture-driven decision with one of three things: geometry (crease, thickness, relief), the art (a traced design), or an explicit rule.

So the market tools are baselines to beat once, not replacements. Our effort belongs in the part- and art-aware labelling they lack.

### The approved art is an unused label map

The customer has already signed a nearly flat-coloured picture of the figure, and Tripo was generated from that exact image. A front render of the mesh therefore differs from the art only by a scale and offset (with a little rotation) and small warps. That makes the art the best source of colour labels we own. No published system uses approved art this way; the recipe below is our own design and is untested.

1. Reduce the art to the job palette in 2D, where speck removal is easy.
2. Render the mesh from Tripo's standard front view with a per-pixel triangle-ID pass.
3. Solve scale and offset by matching silhouettes (maximise their overlap, IoU).
4. Refine the match with RoMa, an MIT-licensed dense matcher that reports a certainty for each pixel ([RoMa](https://github.com/Parskatt/RoMa)).
5. Give every triangle visible from the front the art label at its warped position, weighted by how squarely it faces the camera. Feed this into the existing graph cut as a strong per-triangle preference.
6. Do the same for the back, using the back art in the identical pose.
7. Let the graph cut fill the sides and the areas under the arms.

Two existing tools make this sturdier. GeoSAM2 (Apache-2.0) turns one click per region on a render into per-face part labels, so a rule like "this sleeve may only be maroon" replaces a hand-measured box ([GeoSAM2](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md)). And the triangle-ID render needs no new GPU stack: Open3D's CPU ray caster returns the triangle hit at each pixel, and moderngl is already in `e3d` ([Open3D ray casting](https://www.open3d.org/docs/latest/tutorial/geometry/ray_casting.html); [moderngl](https://moderngl.readthedocs.io/en/stable/topics/context.html)).

The risk is Tripo drifting from the art in hands and pose. RoMa's certainty and a facing-angle threshold guard against that. The nearest thing we have measured is the Codex contact-seed trial: it cut label disagreement from 0.932% to 0.695% on one job, and it still needs a second job to confirm ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

### Faces need placement from the art, not detection on the mesh

Face features are where detection tools fail us. MediaPipe outlines came out "too small/offset" on our chibi heads ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). A June 2026 study of stylised 3D characters measured how often each method found the face ([OmniFaceRig](https://arxiv.org/html/2606.08043v3)):

| Method | Faces found (recall) |
|---|---|
| Landmark methods | **41%** |
| Sapiens | **55%** |
| SAM 3 | **72%** |
| Sapiens fine-tuned on stylised data | **88%** |

The study notes that SAM 3 "generalizes well to stylized and non-human faces but produces coarser boundaries". Licences rule out several face tools for a paid product: Sapiens is CC BY-NC 4.0, InsightFace's models are non-commercial, and the cartoon landmark set MDFLD is research-only ([Sapiens licence](https://raw.githubusercontent.com/facebookresearch/sapiens/main/LICENSE); [InsightFace model zoo](https://github.com/deepinsight/insightface/blob/e68b8b076fb11e9f75c87244d234385f0f318181/model_zoo/README.md); [MDFLD](https://huggingface.co/zenonlee/MDFLD)).

The workable design flips the problem around:

1. Find the eyes, brows and mouth on the flat 2D art crop, using SAM 3 text prompts, with one operator click as the fallback.
2. Carry them into the mesh's face frame through the art registration above.
3. Build each eye and the mouth from the owner's written construction rules: socket white, big iris, dot and lash for Pixar faces, and no black in mouths. Enforce one iris radius for both eyes.
4. Cut them with `decal_refine`.

This is the same chain that got the cap bust approved on the first pass, minus the hand tracing ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). SAM 3's commercial-use licence is known only from second-hand summaries, so read the licence text before shipping ([Roboflow SAM 3 licence](https://roboflow.com/model-licenses/segment-anything-3)).

### Boundaries, shading and repair: library versions of what we already do

Our graph cut, contour split and mode filter already match current practice, so the remaining gains are incremental.

**Boundaries.** Weighting graph-cut edges by crease angle, thickness and part seams makes the cuts prefer creases, which is where a sculptor would change colour. There are two ways to cut along a smoothed boundary:

- **libigl's `remesh_along_isoline`** cuts the mesh exactly along a smoothed field and returns each new face's parent triangle. It is a library version of our contour split ([libigl header](https://git.inf-cv.uni-jena.de/3DFaces/libigl_Martin/src/master/include/igl/remesh_along_isoline.h)).
- **Dark-STL** instead stores boundaries as `paint_color` sub-triangles, so the geometry never changes. Its encoding was checked against Bambu's source, but its author has not opened the output in a slicer ([Dark-STL PR #33](https://github.com/DrFlGd/Dark-STL/pull/33)).

The second route is worth an A/B test. Our chained exact cuts left about 400,000 edges shorter than 5 µm. The slicer welded these into 48,000 non-manifold edges ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

**Repair.** manifold3d (Apache-2.0) is the only library found that tracks which original triangle each output triangle came from. Its simplifier "will maintain all edges between triangles with different faceIDs" ([manifold3d docs](https://manifoldcad.org/docs/html/structmanifold_1_1_mesh_g_l_p.html)). Treat every other repair tool as destroying colour labels. After using one, copy each triangle's label back from the nearest point on the original mesh ([Open3D ray casting](https://www.open3d.org/docs/latest/tutorial/geometry/ray_casting.html)).

**Shading.** Tripo's Remove Lighting already works. A cheap geometric complement is to measure how dark each part of the texture is in creases (ambient occlusion, cast by rays), estimate how much of the darkness that explains, and remove it before classifying colours. The paid AMS Splitter add-on does something similar with a luminance weight and a shadow-reduction option ([AMS Splitter docs](https://superhivemarket.com/products/ams-splitter/docs)). Learned delighting models fit poorly: compphoto's intrinsic model is academic-use only, and RGB↔X is trained on indoor scenes ([compphoto/Intrinsic](https://github.com/compphoto/Intrinsic); [RGB↔X](https://github.com/zheng95z/rgbx)).

**Hardware.** No source says whether SAM 3 or RoMa fits on a 4 GB card, and `e3d` has no PyTorch. Plan to run both as a separate process from the global Python, on CPU if needed, or on a rented GPU.

### Licences decide several of these choices for a paid business

This is a reading of the licences as found, not legal advice.

| Tool | Our use | Licence as found | Verdict |
|---|---|---|---|
| SAM 3 | Text-prompted masks on art and renders | Meta SAM License: royalty-free, commercial use allowed with conditions ([Roboflow](https://roboflow.com/model-licenses/segment-anything-3)) | Use; read the text first |
| SAM 2 | Fallback segmenter | Apache-2.0; one source says the backbone weights are CC BY-NC ([Roboflow](https://roboflow.com/model-licenses/segment-anything-2)) | Check the weights |
| GeoSAM2 | Click-to-part labels | Apache-2.0 ([HF](https://huggingface.co/VAST-AI/GeoSAM2/blob/main/README.md)) | Use |
| SAMPart3D | Part clusters | MIT ([GitHub](https://github.com/Pointcept/SAMPart3D)) | Use; slow, trains per object |
| RoMa v1 | Matching art to renders | MIT; its DINOv2 backbone is Apache-2.0 ([GitHub](https://github.com/Parskatt/RoMa)) | Use |
| manifold3d | Label-safe booleans and simplification | Apache-2.0 ([PyPI](https://pypi.org/project/manifold3d/)) | Use |
| Open3D | Triangle-ID renders by ray casting; nearest-point lookups | MIT, not re-verified ([GitHub](https://github.com/isl-org/Open3D)) | Use |
| libigl Python | Cuts along a smoothed boundary | GPL-3.0 per GitHub; its README says MPL-2.0 core with a GPL `copyleft` module ([GitHub](https://github.com/libigl/libigl-python-bindings)) | Fine for internal use |
| PyMeshLab, PyMeshFix | Repair, thickness, ambient occlusion | GPL-3.0 ([PyMeshLab](https://github.com/cnr-isti-vclab/PyMeshLab); [PyMeshFix](https://github.com/pyvista/pymeshfix)) | Fine for internal use |
| PyMaxflow (already in use) | Graph cut | GitHub detects no licence file ([GitHub](https://github.com/pmneila/PyMaxflow)) | Confirm the terms |
| TRELLIS.2 | Generator | MIT, but depends on NVIDIA nvdiffrast/nvdiffrec ([GitHub #22](https://github.com/microsoft/TRELLIS.2/issues/22)) | Use hosted only |
| Hunyuan3D open weights, delight model, Part | Generator, delighting, parts | Tencent community licences: no EU, UK or South Korea; cap of 1 million monthly users; outputs may not train other models; Part adds a disclosure duty ([2.1 licence](https://huggingface.co/tencent/Hunyuan3D-2.1/blob/main/LICENSE); [Part licence](https://raw.githubusercontent.com/Tencent-Hunyuan/Hunyuan3D-Part/main/LICENSE)) | Only inside the licensed territory |
| PartField | Part segmentation | NVIDIA, non-commercial ([licence](https://raw.githubusercontent.com/nv-tlabs/PartField/main/LICENSE)) | Avoid |
| Sapiens | Face and body parsing | CC BY-NC 4.0 ([licence](https://raw.githubusercontent.com/facebookresearch/sapiens/main/LICENSE)) | Avoid |
| nvdiffrast | Rasteriser | NVIDIA, non-commercial ([licence](https://raw.githubusercontent.com/NVlabs/nvdiffrast/main/LICENSE.txt)) | Avoid; use Open3D or moderngl |
| InsightFace models | Face identity | Non-commercial research only ([model zoo](https://github.com/deepinsight/insightface/blob/e68b8b076fb11e9f75c87244d234385f0f318181/model_zoo/README.md)) | Avoid |
| MeshLib | Thickness and repair | Free for non-commercial use; commercial use is paid ([licence](https://meshlib.io/documentation/License.html)) | Pay or avoid |
| compphoto/Intrinsic | Delighting | Academic use only ([GitHub](https://github.com/compphoto/Intrinsic)) | Avoid |
| MDFLD | Cartoon face landmarks | Research use only ([HF](https://huggingface.co/zenonlee/MDFLD)) | Avoid |
| SAMesh | Mesh segmentation | No licence file ([GitHub](https://github.com/gtangg12/samesh)) | Avoid |
| DreamSim | Likeness score | Paper is CC BY-NC-SA; code licence unconfirmed ([GitHub](https://github.com/ssnl/dreamsim)) | Check first; LPIPS is BSD ([PyPI](https://pypi.org/project/lpips/)) |

## Nothing ships sliced, and the newly fixed Orca command lines can change that

### The paint_color table is right; close the open question

`paint_color` is not a colour. It is a hex-encoded tree that subdivides each triangle, with each leaf carrying a filament number. OrcaSlicer defines it in `TriangleSelector::serialize()` and `FacetsAnnotation::get_triangle_as_string()` ([TriangleSelector.cpp](https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/src/libslic3r/TriangleSelector.cpp); [Model.cpp](https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/src/libslic3r/Model.cpp)). Working through that code gives:

| Filament slot | Code |
|---|---|
| 1 | `4` |
| 2 | `8` |
| 3 | `0C` |
| 4 | `1C` |
| 5 | `2C` |
| 6 onwards | `3C`, `4C` and so on |

A third-party write-up confirms `4`, `8` and `0C`, and warns that reading `4` as filament 4 is a common mistake ([DEV Community](https://dev.to/joyfunc/whats-actually-inside-a-bambuorca-3mf-24p0)). Our `mesh3mf.PAINT_CODES` lists exactly `4, 8, 0C, 1C, 2C … DC` for 16 slots ([mesh3mf.py](../scripts/mesh3mf.py)).

A search summary claimed that a Blender add-on writes `2C` for slot 3. Nobody read that add-on's source, and the Orca source contradicts the claim. So it is at most a question about that add-on, not a bug in our pipeline ([blender-3mf-repair](https://github.com/Rabbit1015/blender-3mf-repair)). CLAUDE.md still lists the code table as something to "watch"; that item can be closed.

Use 16 or fewer filament slots. Texture2Paint reports Orca rejecting paint above slot 16, upstream Orca now defines 32 slots, and Snapmaker Orca's limit is undocumented ([Texture2Paint](https://github.com/EllsworOpan/Texture2Paint); [TriangleSelector.hpp](https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/src/libslic3r/TriangleSelector.hpp)).

The same encoding carries `paint_supports`, where 1 means "enforce" and 2 means "block". So support blockers can be written onto face triangles from code as `8`. This is inferred from the source and needs one test in Snapmaker Orca.

### Slice every deliverable before it ships

The command-line slicers moved fast this autumn.

- **Snapmaker Orca 2.4.2 (27 November):** "fixes CLI slicing rejecting a 3MF project path because of a version mismatch", and fixes crashes on 3MF import. Either fix could cure our crash on 2.4.1 ([Snapmaker Orca releases](https://github.com/Snapmaker/OrcaSlicer/releases)).
- **Upstream OrcaSlicer 2.5:** added `--strict`, a G-code statistics JSON, and clean failure on malformed project files. It fixed U1 projects that have fewer filaments than tools. It added `--inspect-paint`, which lists how many triangles and how many mm² are painted with each filament, plus bounding boxes ([OrcaSlicer 2.5.0 notes](https://www.orcaslicer.com/wiki/releases/release_2_5_0_alpha); [OrcaSlicer 2.5.0 release](https://www.orcaslicer.com/wiki/releases/release_2_5_0.html); [PR #14608](https://github.com/OrcaSlicer/OrcaSlicer/pull/14608)).
- **Practical traps (Printago's CLI reference):** load the machine profile before the process profile, the `printer_model` in the 3MF must match the machine JSON, and thumbnails come out blank without a display ([Printago CLI reference](https://printago.io/blog/orca-slicer-cli-reference)).

`--inspect-paint` is exactly the independent second opinion CLAUDE.md asks for. If its per-filament areas disagree with our own decode, the file does not ship. Orca 2.5.1 also fixed colour streaks after prime-tower tool changes on the U1 ([OrcaSlicer 2.5.1](https://newreleases.io/project/github/OrcaSlicer/OrcaSlicer/release/v2.5.1)). The owner keeps Snapmaker Orca for the final visual check. The command line's job is to fail loudly before he ever sees a bad file.

### Plan pauses at the tilt, then prove them in the G-code

No published tool or paper solves "four heads, pauses and a face-up tilt". The nearest work picks a build orientation by counting material changes, or groups tool changes across layers; Petsiuk and colleagues report about 2.4 times fewer tool changes ([Mi et al.](https://link.springer.com/10.1007/s00170-017-0938-1); [Petsiuk et al.](https://www.emerald.com/insight/content/doi/10.1108/RPJ-01-2024-0050/full/html)). The planner therefore has to be ours:

1. Rotate the coloured mesh by the tilt.
2. Count the distinct colours in every 0.3 mm height band.
3. If any band has more than four colours, declare that no plan exists at this tilt.
4. Otherwise, assign colours to heads so that colours sharing a head never overlap in height.
5. Sweep tilt angles and score each by the number of pauses, the hand-paint area, and the area of face pointing downward.

Our records show why this belongs at the start of colouring ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)):

- On the garland couple, a 2.7 mm gap between red and black when upright became a 7.7 mm overlap at −34.5°.
- The hiker had five colours between 58 and 74 mm.
- The owner's −53° hiker G-code had no pauses at all.

**Checking after slicing is simple, because the U1 profile leaves markers in every file.** Each tool change writes `; Change Tool[a] -> Tool[b] (layer [n])`, each layer writes `SET_PRINT_STATS_INFO … CURRENT_LAYER=`, and Orca's "Add pause" maps to `M600` ([U1 profile](https://raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/main/resources/profiles/Snapmaker/machine/Snapmaker%20U1%20(0.4%20nozzle).json)). No open-source tool reports the colours in each height band or maps each tool's extrusion back to painted triangles. A short script can walk the G-code (gcodeparser or GcodeTools can help) and look up the nearest painted triangle with Open3D ([gcodeparser](https://pypi.org/project/gcodeparser/); [GcodeTools](https://pypi.org/project/GcodeTools/); [Printago G-code walk](https://printago.io/blog/gcode-filament-usage)). It would report:

- each tool's height range;
- whether every planned pause is present;
- the tilt and scale;
- a map of where a tool printed over the wrong paint.

It would have flagged automatically the Orca re-save that changed the slot of 50,276 faces.

### Gate the delivery on what the customer will see

The checks that would have caught our escapes can be built from parts we already have. No open-source printability analyser covers them ([OSE wiki](https://wiki.opensourceecology.org/wiki/Analyzing_STL_Files)).

- **Label renders with no anti-aliasing.** A ray-cast Open3D label render from eight sides plus top and bottom gives the same result every time. It also removes the false "jagged" edges our renderer drew, which caused at least two false reports ([Open3D ray casting](https://www.open3d.org/docs/latest/tutorial/geometry/ray_casting.html); [internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).
- **Colour features thinner than one line.** Features narrower than a 0.4 mm extrusion line will not print as their own line ([Kingroon](https://kingroon.com/blogs/3d-printing-guides/how-to-fdm-3d-print-small-parts-with-high-detail-a-step-by-step-tutorial)). No tool measures painted-region width against line width, so this is new work. It catches brows, lash lines and pupil dots before the slicer drops them.
- **Finger count, measured from geometry.** MediaPipe found the hand in only 31.4% of AI-generated hand images (0.314). Vision-language models answer "five" for six-fingered hands because of a learned bias ([MediaPipe study](https://arxiv.org/pdf/2606.01896); [VLM six-finger analysis](https://arxiv.org/pdf/2602.20330)).
- **Flat soles and slicer-style checks.** A flat-sole check (contact area and flatness in the printed position) and a non-manifold count that mirrors how the slicer reads the file (32-bit coordinates, exact vertex welding) complete the set ([Meshy blog](https://www.meshy.ai/blog/fix-non-manifold-edges-stl-repair)).

**Vision-language models are useful for triage only:**

- In 3D-DefectBench, the best of 12 models still trailed trained human labellers ([3D-DefectBench](https://www.alphaxiv.org/abs/2607.10826)).
- A companion study found that judging with no reference image "rewards clean-but-wrong outputs", and that a panel of seven images made one model answer by position ([arXiv 2606.20364](https://arxiv.org/abs/2606.20364)).
- A CLIP similarity score on renders performed no better than chance ([arXiv 2606.18451](https://arxiv.org/abs/2606.18451)).

So ask one yes/no question per call, on an enlarged crop with the matching art crop beside it. Ask again with the images swapped, and keep only answers that agree both ways.

Every check needs a fixture that must trigger it and a clean control that must pass. Store results as numbers with tolerances through pytest-regressions, not as pixel images ([pytest-regressions](https://pypi.org/project/pytest-regressions)). Golden copies of approved and rejected versions of past jobs then set the thresholds.

### What other U1 owners do

Other U1 owners print more than four colours the same way we do. One printed a six-colour, 160 mm Pikachu in about 5 h 45 min with a single pause "just below the nose" and two spool swaps. That print wasted 24 g against a 141 g model. For comparison, a single-nozzle Bambu reviewer's four-colour lighthouse used 8.4 g of model out of 129 g of filament ([Snapmaker forum](https://forum.snapmaker.com/t/can-the-u1-do-more-than-4-colors-yes/39881); [3DPrinting.com review](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/)). Snapmaker staff passed requests for automatic pause placement to the product team with no commitment, so the planner stays our job.

Four practices are worth adopting outright:

- **Recalibrate after firmware updates.** Re-run multi-toolhead offset calibration and bed levelling after every firmware update. Snapmaker's V1.6.0 notes say so, and r/snapmaker users repeat it for V2.1.2. This matches the z-offset gaps we saw after an update ([Snapmaker V1.6.0 notes](https://wiki.snapmaker.com/en/snapmaker_u1/firmware/release_notes/v160); [r/snapmaker](https://www.reddit.com/r/snapmaker/comments/1xzdpfg/snapmaker_u1_firmware_v212_snapmaker_app_v250/)).
- **Keep the prime tower.** Disabling it caused stringing and debris. Shrink it with the per-filament minimum purge setting instead ([Snapmaker forum](https://forum.snapmaker.com/t/u1-how-to-minimize-prime-tower-in-orca/40721)).
- **Test "Top/Bottom Paint Penetration Layers".** Snapmaker Orca 2.4.1 added it to reduce bleed between light and dark filaments, which is our white-skin-against-black-hair case ([Snapmaker Orca releases](https://github.com/Snapmaker/OrcaSlicer/releases)).
- **Open delivered files as a project, not as geometry.** Otherwise the filament slot mapping is lost ([Snapmaker forum workflow](https://forum.snapmaker.com/t/a-useful-workflow-for-creating-multicolor-3mf-files-for-snapmaker-u1/44385)).

Three other options, each limited or untested:

- **Full Spectrum colour mixing** alternates layers and is meant for large areas. It suits a dress gradient, not eyes ([Printago](https://printago.io/blog/snapmaker-orca)).
- **A fine nozzle for faces.** Bambu users report that a 0.2 mm nozzle is "much better" for "the eyes, lips and nose" ([Bambu forum](https://forum.bambulab.com/t/problems-with-colored-miniatures/160232/9)). The FOrcaSlicer fork supports different nozzle sizes per U1 head, which is an untested route to one fine face head ([FOrcaSlicer](https://forum.snapmaker.com/t/forcaslicer-flexible-orcaslicer-finer-controls-for-snapmaker-u1-with-mixed-nozzle-sizes-and-color-patch-mode/42560)).
- **Keeping supports off the face.** Tree supports and Snapmaker Orca's Gap Fill tool keep supports off faces, alongside the tilt rule ([Snapmaker multi-colour guide](https://wiki.snapmaker.com/en/snapmaker_u1/printing_guides/multi-color_printing_guide), search summary).

## Twelve moves ranked by rounds saved per day of effort

The ranking orders each move by how many review rounds and reprints it should remove per day of effort, discounted by how certain the evidence is.

- **Process changes come first.** They take hours and target defects created before colouring.
- **Command-line slicing comes next.** It is free, and the G-code checks depend on it.
- **The delivery gate and its fixtures come before the colouring tools.** The audit shows that backlog items have never been measured across jobs. Without fixtures, nobody can tell whether label transfer or face placement worked.
- **Label transfer comes before face placement,** because face placement reuses its registration of art to mesh.

Effort figures are estimates from our own roadmaps and the research notes, not measurements ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)).

### Tool map by pipeline step

| Step | Use now | Worth a trial | Avoid |
|---|---|---|---|
| 1–2 Photo to approved render | ChatGPT with our likeness, plain-dress, no-bindi and solid-hair rules; one chat per view; front and back only for couples | Tripo `image_to_multiview` for a back view in the same pose, shown at approval | ChatGPT side views of couples; controlling pose by text alone |
| 3 Render to mesh | Tripo H3.5 in Studio; Remove Lighting re-texture; weld the GLB and skip convert when watertight | Hunyuan 3D 3.1 Pro, TRELLIS.2 and Rodin Gen-2.5 on fal.ai; Tripo API once the 403 is fixed | Local generators on a 4 GB GPU; reducing the face count below what the generator produced |
| 4 Mesh to per-triangle labels | Our graph cut, contour split and `decal_refine`; manifold3d; Open3D ray casting | RoMa, SAM 3, GeoSAM2, libigl cuts along smoothed boundaries; Bambu, Meshy and DitherForge as baselines | PartField, Sapiens, nvdiffrast, InsightFace, compphoto/Intrinsic, SAMesh; MediaPipe on chibi meshes |
| 5 Labels to 3MF | `paint_color` with `mesh3mf.PAINT_CODES`, 16 slots or fewer | `paint_supports` blockers on face triangles; `--inspect-paint` cross-check | colorgroup and basematerials for the U1 |
| 6 3MF to Orca to U1 | Snapmaker Orca 2.4.2; prime tower; open as a project; recalibrate after firmware updates | OrcaSlicer 2.5.1 command line; Paint Penetration Layers; Full Spectrum for large areas; FOrcaSlicer fine-nozzle head | Disabling the prime tower; Full Spectrum for eyes or lips |

### The ranked plan

Kinds: (a) a process change, (b) adopting an existing tool or service, (c) building our own tool.

| # | Kind | Move | Defects it targets | Effort | Test on the next job |
|---|---|---|---|---|---|
| 1 | (a) Process | The customer signs a one-page spec with the render. It covers: eye construction, mouth rule (no black), lip and brow colours, one-tone hair, what is hand-painted, the palette as hex codes of spools on the shelf, tilt angle and head plan, and the revision allowance | Same-day reverts (mouth, lipstick, smile creases, two-tone hair, enlarged eyes); palette and spool mismatches on six jobs | Hours | Tag each owner request "contradicts spec" or "new defect"; aim for none of the first kind |
| 2 | (a) Process | A 2D art checklist that blocks Tripo: fingers counted on every visible hand; hands large and unobstructed; no bindi, mole, wisps or speckled beard; full figure, not cropped; front plus a back in the same pose only | Wrong arms and "pocket hands" (three extra runs on one couple); four-finger palms (a full H3.5 regeneration); raised bindis; cropped art (about 35 credits wasted) | Hours | Record paid Tripo runs per approved render; aim for one |
| 3 | (a) Process | Move the November chain into `scripts/` as one command and commit it. Fix the stale guidance: the colorgroup default in the colorize skill, "never run against the live APIs" and the paint-code watch item in CLAUDE.md, and EXP-026. Update the skills that call Tripo segmentation v1 | Every job starting again at round-one quality; a no-colour import caused by stale advice | 1–2 days | From a clean checkout, rebuild family v10 from the H3.5 mesh with one command and compare the labels |
| 4 | (b) Adopt | Upgrade to Snapmaker Orca 2.4.2 and retry its command line. Install OrcaSlicer 2.5.1 and slice with its bundled U1 profile. Run `--inspect-paint` on every deliverable. Recalibrate head offsets after every firmware update | Blank plate, no-colour import, non-manifold reports, faces changed silently; "Not sliced" on every delivery; z-offset gaps | About 1 day | Slice the last delivered 3MF from the command line. Any filament whose `--inspect-paint` area disagrees with our decode blocks delivery |
| 5 | (c) Build | Delivery gate v2: label renders from 10 directions; a per-colour check for stray islands and leaks; a check for colour features thinner than one line; a geometric finger count; a flat-sole check; a slicer-style non-manifold count. Add defect fixtures plus approved and rejected golden jobs, and optional VLM crop triage | The tee-back rectangle, four-finger palms, curved soles, 12 Orca non-manifold edges, fixes that never reached the file | 2–3 days plus fixtures (neon estimate) | Replay the archived escapes: each must fail. The approved finals must pass |
| 6 | (c) Build | Label transfer from the approved art: 2D art reduced to the palette, front and back renders with triangle IDs, silhouette alignment, RoMa refinement used only where it is certain, graph cut to fill the rest. GeoSAM2 part clusters as constraints | Leaks at contacts and thin parts (at least 7 jobs); hand-measured millimetre boxes on every job | 1–2 days on top of the existing render code (estimate, untested) | Re-run on the army couple. Compare with the owner-approved final labels at the known leak spots |
| 7 | (c) Build | Face placement from the art: SAM 3, or one click per feature, on the art crop. Map into the mesh through item 6's registration. Build the eyes and mouth from the owner's rules, with one iris radius for both eyes, and cut them with `decal_refine` | Eyes (at least 10 jobs), mouths (at least 7), brows (at least 8); "pupil sizes differ" | 4–6 days (neon estimate for a similar item) | Time from mesh to an approved face, and the number of face rounds. Check left and right iris radius and eye construction automatically |
| 8 | (c) Build | A tilt-aware head and pause planner, plus `verify_gcode.py`: each tool's height range, pauses, tilt and scale, and where a tool printed over the wrong paint | No four-head plan at the hiker's tilt; the garland overlap; missing pauses; six-colour couples | About 3 days (neon estimate) | Feed it the hiker 3MF and the owner's G-code. It must report −53°, 0.86 scale and no pauses |
| 9 | (b) Adopt | Second-opinion generation on fal.ai: Hunyuan 3D 3.1 Pro (front and back), TRELLIS.2 at its highest resolution (1536), and Rodin Gen-2.5 Part Refine for a failed face or hand | Likeness drift, fingers, crumpled cheek bands | Hours; under $3 per render | Run all three beside Tripo H3.5 on one approved render. Score finger count, open edges and a face close-up judged without knowing which is which |
| 10 | (b) Adopt | Get the Tripo API key working, then script re-texturing with `delight`, texture model v3.5, a fixed `model_seed`, and front and back `texture_prompt.images` | Baked shading; colour bleeding onto the back of garments | Hours; 10–30 credits per re-texture | Re-texture a stored model and compare the bleed area on the back with the Studio Remove Lighting result |
| 11 | (b) Adopt | One-off baseline: Bambu Studio 2.7+ Texture-to-Color, Meshy Multi-Color, DitherForge and Orca 2.5 import, on two or three past jobs | Shows where our own effort still pays off | 1 day | Compare face close-ups and the known leak spots with our output |
| 12 | (c) Build | One A/B test per job, logged as an EXP. Candidates: smoothed-boundary cuts or `paint_color` sub-triangle boundaries against our contour split; removing ambient-occlusion shading; `paint_supports` blockers on the face; generating the head separately; Paint Penetration Layers at 1–3; a Full Spectrum skin swatch; a 0.2 mm nozzle head for faces | Jagged edges, non-manifold micro-edges, shading, face scale, bleed between light and dark | Under a day each | Keep or drop each one on a measured result |

### How to know whether any of this worked

From the next job on, log three numbers per job:

- revision requests from the owner and the customer, by defect class;
- paid Tripo runs per approved render;
- defects found after delivery.

The audit could not report operator hours per round or how long the owner takes to review, because nothing records either ([internal audit](../research_notes/Figurine%20colouring%20pipeline%20improvements/internal_failure_audit.md)). Without these numbers, the ranking above stays an argument instead of a result.

### What this evidence cannot settle

- **Reddit is nearly absent.** The research tools refuse reddit.com, and `site:reddit.com` searches returned no threads. The only Reddit material is the r/snapmaker hot list and a few posts read through a Reddit connector, and an extra Reddit pass was not run. First-hand experience from sellers and from r/3Dprinting is therefore missing, not negative ([community practice notes](../research_notes/Figurine%20colouring%20pipeline%20improvements/community_practice.md)).
- **Quality claims are mostly vendor claims.** Every quality claim about Tripo H3.5, Hunyuan 3.1, Rodin Gen-2.5, Meshy 7.1 and Meshy Multi-Color comes from a vendor or a single-author test. No independent benchmark on stylised humans exists, and none of the colouring tools has been compared on figurine faces.
- **Some sources are search summaries.** Several primary pages returned 402 or 403 errors or rendered empty: the Bambu and Snapmaker wikis, All3DP, and Tripo's blog. Items that rest on search summaries are labelled as such.
- **Several designs are untested.** The art label transfer and face placement designs, the separate-head generation idea, and the `paint_supports` blocker are our own designs. Nobody has published or tested them.
- **Several facts are unmeasured.** SAM 3's and RoMa's memory needs on a 4 GB card, whether Snapmaker Orca 2.4.2's command line works on our files, and the face quality of OrcaSlicer 2.5's texture import.
- **Licence readings are partly second-hand.** Some come from summaries (SAM 3), and none of this is legal advice.

## Conclusion

This research moves the problem. Turning a Tripo texture into filament regions used to be the hard part. Bambu, Meshy and a handful of GitHub projects now do that for free or cheaply, and they all stop where our rounds begin: at faces, contacts and hidden sides. Our worthwhile work is the layer that knows what each region is meant to be. Its best input has been sitting unused in every job folder: the approved art, which the customer has already signed and which the generator has already copied. Treating that image as the colour specification, instead of re-measuring each mesh by hand, is the change most likely to get a figurine approved in the first round.

The second change is from checking that files are valid to collecting evidence that they will print right. Our checks prove that files are well-formed, but the escapes that cost reprints were about what the slicer, the back of the figure or the printed face would show. The Orca command lines are now fixed and hosted generation costs under a dollar a run. The cheap moves are to slice every file, to try a second generator rather than repair a bad mesh, and to keep a fixture for every defect the owner has ever found. Then each later improvement can be proved on the next job instead of argued about.
