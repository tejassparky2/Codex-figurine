# Field experience: splitting / painting AI-made textured figurines into colour regions for multi-colour printing

Collected 2026-12-16. Read only: nothing posted, installed, signed up to or downloaded, except public README, source and issue text.

**How to read the marks**
- **CONFIRMED** = I opened the page. "(raw)" = I read the original text (GitHub files and issues, Reddit tool). "(reader)" = I opened it through a page-reader that returns a summary, so the numbers are from the page but the wording is paraphrased.
- **SECOND-HAND** = only a search-engine excerpt, or one person reporting another's fact.
- **VENDOR** = the seller is speaking.
- **NOT FOUND** = searched, nothing usable.
- "Agree" = likes, score or reactions. Most of these sources are small: **almost nothing here has more than 5 people agreeing.** Treat each as one person's experience unless several independent sources say the same.

**Sites that did not load**
- Reddit search: blocked for the search tool. The Reddit tool only lists current hot threads and opens posts by id, so old Reddit threads could not be searched. r/TripoAI and r/Tripo3D both returned "banned"; r/FullSpectrum3D returned an error. Read: hot lists of r/meshyai, r/snapmaker, r/OrcaSlicer, r/BambuLab, plus five posts. Not read: r/StableDiffusion, r/comfyui, r/blender, r/3Dprinting, r/FixMyPrint, r/PrintedMinis, r/3DModelling.
- tripo3d.ai blog (403), fabbaloo.com (403), all3dp.com (403), two Hitem3D/Hi3D blog pages (404).
- YouTube: page opened, but no description or comments came through.
- Bilibili and Zhihu threads: none found by search. X posts: not searched. MakerWorld comments: not searched directly.
- Bambu forum, Snapmaker forum, GitHub, V2EX, Superhive, 3DWithUs, 3dprinting.com, china-gadgets.de: loaded.

## 1. Commercial tools (Tripo, Meshy, Hunyuan3D-Part, Rodin, Bambu, others)

### Takeaway
The automatic split is good for the body and large clothes, and unreliable where two colours share one smooth surface or a feature is small. Nobody I could read reports clean automatic eyes, hairlines or skin edges from any service. The best independent result is simple: switch on Tripo's "Remove Lighting" before generating.

### Cited Findings

**Tripo**
- Remove Lighting OFF gave only 3 colour clusters in Bambu Studio and grey rocks came out cream; ON gave 5, including a stray green that had to be mapped by hand. Color Count 4 merged orange and white, so the stripes vanished. The switch costs no extra credits and does not change the mesh. Each setting was tested once. CONFIRMED (reader), 2026-11-04, agree: none shown — [3dprinting.com review](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/)
- Same review: the author found the colours cleaner with the switch on, and notes that Tripo does not reduce colours to the filaments you own. H3.1 + 4K texture = 50 credits; Pro = $20/month for 3,000 credits. CONFIRMED (reader) — [same](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/)
- **Segmentation on an anime character (most relevant report found).** A "detailed" split gave 58 parts. It put pieces of face skin, and fringe triangles carrying a baked eye texture, into the hair parts. Fix: hair triangles inside the face ellipse within 7 mm of the skin went back to the face (455 triangles); 157 hanging in front of the eyes were removed. CONFIRMED (raw), commits 2026-12-14, agree: not checked — [crimson-doll-cloth README](https://github.com/ftpud/crimson-doll-cloth)
- Same author: the split keeps the source vertices exactly (max distance 0.0000; 79,408 of 79,408 triangles matched), so part labels can be copied back to the original mesh without loss. CONFIRMED (raw) — [same](https://github.com/ftpud/crimson-doll-cloth)
- Same author: generating hair, body and outfit as separate models fails to align (own scale and pose each). Segmenting one model works. CONFIRMED (raw) — [same](https://github.com/ftpud/crimson-doll-cloth)
- Same author: Remove Lighting (`delight=true`) left flat white hair and skin, so he re-textured with it off for *looks*. For us this is confirmation that it flattens colour. CONFIRMED (raw) — [same](https://github.com/ftpud/crimson-doll-cloth)
- After segmentation, large open surfaces remained between sections and had to be closed in Blender; the reviewer calls this one of the harder parts. The figure was split into 7 parts and merged to 3. Colours were still painted by hand in OrcaSlicer: easy with sharp edges, much more work on rounded shapes. CONFIRMED (reader), 2026-08-12, updated 2026-09-11 — [3DWithUs review](https://3dwithus.com/tripo-ai-review-3d-printing)
- Same author was pleased with the split of a figurine printed in 12 colours plus 2 mixes on a Snapmaker U1. Subject: a guardian figure, not a person. CONFIRMED (reader), Aug 18, agree: none shown — [3DWithUs forum](https://3dwithus.com/forum/topic/1321-tripo-ai-discussion/)
- Odd smudges on faces in Tripo textures, corrected by hand; AI people in general get blurry eyes and teeth. CONFIRMED (reader), dated 2025-04-12 with 2026 updates — [design4real](https://design4real.de/en/3d-models-with-ki/)
- Tripo segmentation v1 ends 2026-12-01; v2 has three precision levels. SECOND-HAND / VENDOR (search excerpt; the page returned 403) — [Tripo blog](https://www.tripo3d.ai/blog/tripo-segmentation-v2)

**Bambu: Aimia, MakerLab, Bambu Studio Texture-to-Color**
- Aimia (Bambu's hub over Tripo, Meshy and Hitem3D models) reduced 17 colours to 4, but the branch's brown bled into the chameleon's back. The tester had to repaint, and the brush also changed the branch. The free browser tool Mint did better on the same model, though two channels still had to be swapped. Both prints needed about 1,200 colour changes. CONFIRMED (reader), about 2026-12-10 — [china-gadgets.de](https://www.china-gadgets.de/bambu-lab-aimia-vs-mint-ki-3d-modelle-4-farben-test/)
- A beta user found Aimia's colour separation impressive but not worth the money. CONFIRMED (reader), 2026-11-11, 2 agree. Prices shared there: $3 = 350 points, about 9 generations. 2026-11-14, 0 agree — [Bambu forum](https://forum.bambulab.com/t/aimia-anyone-joined-the-waitlist/262478)
- Texture/vertex-colour import leaves thin bands of a **third** colour wherever two colours fade into each other. One model: 3,804 islands under 1 mm², median 4 triangles. Raising Smooth Level does not help. CONFIRMED (raw), 2026-11-18, 0 reactions — [BambuStudio #13224](https://github.com/bambulab/BambuStudio/issues/13224)
- Workaround from Bambu staff: Simplify Colors > Advanced > **Gap Area (%)**, which is off (0.00) by default; start near 0.05. CONFIRMED (raw), 2026-11-19, 0 reactions — [comment](https://github.com/bambulab/BambuStudio/issues/13224#issuecomment-6997273404)
- Merging every island under 1 mm² into the neighbour with the longest shared border changed 1.5 % of triangles and cut stray-island patches in the slice from 200 to 6. Offered to OrcaSlicer, still open and unreviewed. CONFIRMED (raw + reader), 2026-11-18 — [OrcaSlicer PR #17684](https://github.com/OrcaSlicer/OrcaSlicer/pull/17684)
- Users complain that smoothing must be reset to zero on every import and that loaded colours get swapped for mixes; one downgraded to 2.7.1. CONFIRMED (reader), 2026-08-18 to 09-04, 0-1 agree — [Bambu forum](https://forum.bambulab.com/t/importing-is-a-mess/258389)
- Family busts from MakerLab arrived with about 15 colours and a huge file. CONFIRMED (reader), 2025-02-21, 0 agree; the one-colour workaround got 1 — [Bambu forum](https://forum.bambulab.com/t/photos-to-3d-prints/147393)
- Vendor's own limits: multi-texture quality is limited, no Draco files, one model at a time, repair first. VENDOR, CONFIRMED (reader), May 2026 — [release 2.7.0](https://github.com/bambulab/BambuStudio/releases/tag/v02.07.00.55)
- Painted files can slice into the wrong colour for whole layers when the mesh has 0.05-0.1 mm slivers: 34 bad layers, fixed by trimming them off. CONFIRMED (raw), 2026-10-22 — [BambuStudio #12720](https://github.com/bambulab/BambuStudio/issues/12720)

**Meshy**
- The multi-colour API has two modes: `realistic` samples the texture, `cartoon` flattens colours into uniform regions. Up to 16 colours. VENDOR, CONFIRMED (reader) — [Meshy docs](https://docs.meshy.ai/en/api/multi-color-print)
- One regular poster of printed Meshy figures still says in the title that a multicolour one was painted by hand in the slicer. CONFIRMED (raw), score 5, no comments — [r/meshyai](https://www.reddit.com/r/meshyai/comments/1ygtz5y/braided_hair_fantasy_adventurer_created_with/)
- A first-hand review of `cartoon` mode on faces: NOT FOUND.

**Hunyuan3D-Part (P3-SAM + X-Part)**
- X-Part memory: out of memory on a 96 GB card; one user says even batch 32 can exceed 60 GB; setting `point_num` to 10,000 made it run on 48 GB. This is the part *generator*, not the P3-SAM segmenter. CONFIRMED (reader), Oct-Dec 2025 — [issue #9](https://github.com/Tencent-Hunyuan/Hunyuan3D-Part/issues/9)
- ComfyUI wrapper: failed to find the parts of a complex staircase; the maintainer says the model's quality is outside his control and pointed to another tool. CONFIRMED (reader), Jan-Feb 2026 — [issue #9](https://github.com/PozzettiAndrea/ComfyUI-Hunyuan3D-Part/issues/9)
- The same wrapper's tracker is mostly install and load errors, including a Windows "cannot find the file" error. CONFIRMED (reader) — [issue list](https://github.com/PozzettiAndrea/ComfyUI-Hunyuan3D-Part/issues?q=is%3Aissue)

**Others**
- Hitem3D / Hi3D: only vendor or sponsored pages found. Its own tutorial says automatic segmentation can split same-colour parts, such as the left and right ear, and these are merged by hand. VENDOR, SECOND-HAND (search excerpt) — [Hitem3D blog](https://blog.hitem3d.ai/blog/en-From-a-Single-Image-to-a-Multi-Color-3D-Print-in-Minutes-with-Hitem3D/)
- Tom's Hardware's Hi3D article is labelled Sponsored; do not use its "50 % less purge" as evidence. CONFIRMED (reader) — [Tom's Hardware](https://tomshardware.com/3d-printing/if-you-own-a-3d-printer-you-absolutely-need-to-try-hi3d)
- Chinese makers (V2EX): AI figures look acceptable only from the front; one P1SC figurine print had layer lines and colour bleeding and trouble at every step. CONFIRMED (reader), May 2025 — [V2EX](https://v2ex.com/t/1132256)

### Inferences
- Face skin inside hair parts, and hair inside face parts, is a structural weakness of part segmentation: the fringe touches the forehead and the texture is projected through. Our own finding (not enough for hair, skin and eyes) fits this.
- Part segmentation and colour segmentation answer different questions. Reports of happy users are about objects with hard geometric joints (chest, robot, guardian), not smooth faces.

### Gaps
- Tripo Studio's "Custom" parts mode, its colour mode, Fill Parts, and the credit price of a segmentation: no independent first-hand report. NOT FOUND.
- Rodin: only a one-line mention of automatic disassembly in [design4real](https://design4real.de/en/3d-models-with-ki/); no printing test. NOT FOUND.
- Nobody published a measured face, eye or hairline error rate for any service. NOT FOUND.

## 2. Free and self-made workflows

### Takeaway
By late 2026 many people had built the same basic tool: sample the texture per triangle, reduce to N colours, smooth, merge islands, write `paint_color`. It works for toys with big flat colours. Most authors state the same two limits: shadows become colours, and small features disappear. Almost all of these projects have 0-2 stars, so "user ratings" barely exist.

### Cited Findings

| Project | Approach | Licence | Stars | What the author admits |
|---|---|---|---|---|
| [glb2bambu](https://github.com/4mYHime/glb2bambu) (2026-11-27) | Tripo GLB; lightness weighted 0.5 in the colour distance; majority vote; merge islands < 1.5 mm² | none found | not checked | Judges by texture colour only; brown irises merged into black at 80 mm; 3MF not checked one by one in Bambu Studio |
| [paint-to-print-3d](https://github.com/tntpsu/paint-to-print-3d) (2026-09) | Texture regions plus a "parts route" (one flat colour per part) | MIT | 0 | One noisy model: 2,518 tiny islands, 237 after cleanup, still rejected by its own limit of 96 |
| [ReColor](https://github.com/o0mdg0o/ReColor) (2026-12-08) | Graph cut: colour error against border length; borders on sharp edges cost less | Freeware, **source not public** | 1 | "Strong" smoothing loses thin parts |
| [ditherforge](https://github.com/rtwfroody/ditherforge) | Dithers textured GLB to 3MF | MIT | 59 | Cannot remove baked shadows |
| [modeltri](https://github.com/Eloy3FS/modeltri) (2026-12-03) | Splits triangles where colours differ, shared edges stay matched | MIT | 0 | Baked shadows can turn into their own filament colour |
| [spectrum3mf](https://github.com/layerweaver/spectrum3mf) (2026-03) | Palette mapping for the Snapmaker U1 | AGPL-3.0 | 15 | Early stage |
| [stlcolorfix](https://github.com/Whan23/stlcolorfix) (2026-12-09) | Projects pictures on an STL, or Hunyuan 2.1 paint; merges < 4 mm² | none found | 0 | Hidden areas take the nearest colour |
| [Model-Painter](https://github.com/DrFlGd/Model-Painter) | Splits triangles at texture colour changes; "Vivid colours" control | no licence file at root | 0 | Not tested by others |
| [image-3d](https://github.com/animede/image-3d) | Local TRELLIS.2 / Hunyuan plus reference-image refinement, 4-colour 3MF | Polyform Small Business | 169 | Detailed limits, see below |
| [Texture to Filament](https://superhivemarket.com/products/texture-to-filament/docs) (Blender, Dec 2026) | 2-16 colours; Min Island 0.05 %; Refine Borders x4/x16 | GPL-3.0+, $21.75 | no ratings shown | If eyes vanish: lower Min Island, raise Refine Borders |

All rows: CONFIRMED (raw README; Superhive via reader).

- Why texture colours fail, from the author of ditherforge to a user whose shading kept turning into another colour: the shadows are already baked into the input; he sees no fix without manual painting. CONFIRMED (raw), 2026-08-09, 0 reactions — [ditherforge #7](https://github.com/rtwfroody/ditherforge/issues/7)
- K-means reduces the *total* error, so a small detail, such as a pumpkin's carved face, is absorbed into the big colour around it. The author calls it a quantisation limit, not a bug. CONFIRMED (raw), 2026-09 — [concept-to-3d-pipeline](https://github.com/leonardobove/concept-to-3d-pipeline)
- Measured effect of cleaning on print time (AI model, 100 mm, tool changer): 18 h 53 raw, 11 h 58 light graph cut, 11 h 30 strong. "Ignoring baked shading" and "cleaning small spots" were tried for speed and dropped as unreliable. CONFIRMED (raw), Dec 2026 — [ReColor README](https://github.com/o0mdg0o/ReColor) and [changelog](https://github.com/o0mdg0o/ReColor/blob/HEAD/CHANGELOG.md)
- Moving colours from a textured mesh to a *repaired* mesh made regions blotchy; labelling the original mesh first was cleaner. CONFIRMED (raw) — [region transfer plan](https://github.com/tntpsu/paint-to-print-3d/blob/HEAD/docs/REGION_TRANSFER_SUCCESS_PLAN.md)
- Local texture generation: small high-contrast features such as eyes get shifted, doubled or seamed, because each view is generated separately. CONFIRMED (raw) — [image-3d README](https://github.com/animede/image-3d)
- Colour bleeding when baking a texture to vertex colours is cured by splitting the mesh edges where the colours meet. SECOND-HAND (search excerpt, old thread) — [Blender Artists](https://blenderartists.org/t/baking-texture-to-vertex-colours-hard-edges/676269)
- Snapmaker owner with Meshy, Tripo and Hitem3D models: colours arrive in Orca as one single colour. No fix was posted. CONFIRMED (reader), 2026-04-10, 0-1 agree — [Snapmaker forum](https://forum.snapmaker.com/t/color-picture-to-multi-color-print-with-ai/41707)
- Not everyone wants multicolour: for one-off busts one commenter says good prep and hand paint win, citing layer lines. CONFIRMED (raw), score 2; post score 8 — [r/BambuLab](https://www.reddit.com/r/BambuLab/comments/1ymaflb/72_hours_in_gray_or_186_in_five_colors_my/)

### Inferences
- Our existing tools (crease cut, island merge, protected regions) already go further than most of these. The unfinished part everywhere is *meaning* (is this hair or skin?), not quantisation.
- A missing licence file means "all rights reserved" by default: read for ideas, do not copy code from glb2bambu, stlcolorfix, flatcolor3mf, Model-Painter or crimson-doll-cloth.

### Gaps
- Star counts are from 2026-12-16 searches. Independent user reviews of these tools: NOT FOUND.
- Hacker News: no thread on this subject. NOT FOUND.

## 3. SAM-based mesh painting for printing: who built it, what went wrong

### Takeaway
Yes, at least three hobby projects did exactly this in 2026 (flatcolor3mf, purgeless, AMSPaint), all on the same recipe: render views, run SAM 2, vote per triangle, fill the gaps. The reusable knowledge is in their bug notes. None shows a human face result, and none has users.

### Cited Findings

**The three printing tools**
- **[AMSPaint](https://github.com/Booyaka101/amspaint)**, MIT, 2026-12-13, 0 stars. SAM 2.1 large on 16 views (clay shading and normals), cross-view clustering, min-cut snap to creases, SigLIP to match regions to spool prompts, native `paint_color` 3MF. Windows 11, about 10-20 s on an RTX 4090. Limit: it looks at clay renders *without texture*, so recessed eyes may need a click to fix. CONFIRMED (raw)
- **[flatcolor3mf](https://github.com/ericinawise/flatcolor3mf)**, no licence, commits 2026-06-17, 0 stars. 14 unlit colour views, SAM 2 large, CLIP labels (hair / skin / eyes_face / main cloth / accent / prop), a vote weighted by viewing angle² x confidence, then click-to-relabel. Runs on Windows. Its CLIP stage alone needs about 6 GB. CONFIRMED (raw)
- **[purgeless](https://github.com/gabriel-dantas98/purgeless)**, Apache-2.0, 2026-06-10, 0 stars, macOS. SAM 2 on 12 views plus brush and flood. Known bug: the second AI run crashes. CONFIRMED (raw)

**What went wrong, and their fixes** (all CONFIRMED, raw)
- *Wrong triangles at edges:* antialiasing blends the face-ID colours. Switch MSAA off, use nearest filtering — [AMSPaint](https://github.com/Booyaka101/amspaint), [flatcolor3mf render.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/render.py)
- *Random far-away triangles hit on dense meshes:* OpenGL dithering is on by default and changes the ID by 1. Disable `GL_DITHER`. It only shows on high-face-count models — [render.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/render.py)
- *Wrong surface showing through:* AI meshes have flipped faces. Turn back-face culling off — [render.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/render.py)
- *Labels on the wrong faces later:* reducing the mesh twice gives two different meshes. Reduce once, save, reuse — [render.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/render.py)
- *Too many small patches:* SAM 2 over-splits smooth surfaces on slight shading, and CLIP is weakest on small plain crops. Weight votes by confidence — [project.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/project.py)
- *Hidden faces:* fill along the mesh surface, not by straight-line distance, which jumps across gaps. Enclosed debris never seen in any view gets the most common label — [project.py](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/app/project.py)
- *Windows:* rendering fails when the screen is locked, because Windows falls back to a software driver — [SETUP.md](https://github.com/ericinawise/flatcolor3mf/blob/HEAD/SETUP.md). AMSPaint dropped `pyrender` for ModernGL for this kind of reason.

**Research code people tried**
- **SAMesh** (SAM 2 lifted to meshes): a human character came out as more than 10,000 parts; the user wanted clothes separated from body. Cause: every loose fragment became a new part (11,052 splits). A minimum size was merged later. CONFIRMED (raw), Jan 2025 to May 2026, 0-1 reactions — [issue #9](https://github.com/gtangg12/samesh/issues/9)
- The SAMesh author's advice against over-splitting: lower `connections_bin_threshold_percentage`, raise the graph-cut `lambda`, use a coarser SAM grid. CONFIRMED (raw), 2024-09-15 — [issue #2](https://github.com/gtangg12/samesh/issues/2)
- SAMesh fails on textured PBR models with `texture=True`. Two issues asked for a missing licence file; both were closed or withdrawn. CONFIRMED (raw) — [#7](https://github.com/gtangg12/samesh/issues/7), [#22](https://github.com/gtangg12/samesh/issues/22)
- **SegviGen** (built on TRELLIS.2; a press excerpt attributes it to Bambu Lab researchers): predicts a colour per part and has a mode **guided by a 2D segmentation map you supply**. MIT, but Linux and at least 24 GB GPU memory. It claims 15 % better overall IoU than P3-SAM (authors' figure). CONFIRMED (raw), March 2026 — [SegviGen](https://github.com/Nelipot-Lee/SegviGen); Bambu link SECOND-HAND — [All3DP](https://all3dp.com/4/bambu-lab-researchers-are-teaching-ai-to-split-models-into-3d-printable-parts/)
- A SegviGen user: it works at resolution 512 only, and clustering its smooth colours into clean labels worked poorly. Unanswered. CONFIRMED (raw), 2026-03-25 — [issue #3](https://github.com/Nelipot-Lee/SegviGen/issues/3)
- Its ComfyUI version broke a user's whole ComfyUI install (23 comments, open), and two Windows load errors are open. CONFIRMED (raw), Mar-Apr 2026 — [issue #3](https://github.com/Aero-Ex/ComfyUI-SegviGen/issues/3), [#5](https://github.com/Aero-Ex/ComfyUI-SegviGen/issues/5)

### Inferences
- SAM on *clay* finds creases but not a painted iris; SAM on *unlit texture* finds the iris but splits on shading. No project combines both with a head-only close-up camera. That is the gap our tool could fill.
- Jagged edges are expected in all three: each labels whole triangles. AMSPaint's crease min-cut only helps where a crease exists. Our contour split is still needed after any of them.

### Gaps
- Boundary quality in mm for any SAM tool on a person: NOT FOUND.
- ComfyUI node that goes from segmentation to a painted 3MF: NOT FOUND.

## 4. Tricks to get cleaner regions earlier

### Takeaway
Independent people agree on two things: feed the generator flat, few, large colours, and remove the lighting. Generating body, hair and clothes separately fails. Projecting the art straight onto the face is disputed and often makes it worse.

### Cited Findings
- **Flat art prompt + Remove Lighting + lightness down-weighted.** The glb2bambu author asks ChatGPT for four views with 2-4 colours, large solid blocks, clear borders, no gradients or fine patterns; drops details under 2-3 mm; switches Tripo's Remove Lighting on (which he ranks as the most important setting); uses PBR off and 300,000 faces; about 40 credits per model. Five dogs at 80 mm, no people. CONFIRMED (raw, translated), 2026-11-27 — [glb2bambu](https://github.com/4mYHime/glb2bambu)
- Same author: if the texture itself mixes two colours, go back and redraw the art with clearer blocks, not the script. CONFIRMED (raw) — [same](https://github.com/4mYHime/glb2bambu)
- A prompt limiting the art to four main colours on a white background pushes the art to large flat areas. VENDOR, CONFIRMED (reader), 2026-11-19 — [PrintPal](https://printpal.io/resources/turn-any-image-into-a-colored-3d-print)
- Removing reflections and shadows from the input image helped a user who spent $75 on game characters. CONFIRMED (reader), 2026-12-10, 0 agree — [Bambu forum](https://forum.bambulab.com/t/image-to-3d-model-is-really-hit-or-miss/220515)
- Avoid black cartoon outlines in the reference: they bake in as dark smears. SECOND-HAND (search excerpt) — [Hugging Face blog](https://huggingface.co/blog/OzzyGT/creating-a-low-poly-game-character-with-ai)
- **White specks in hair come from the input picture:** background left between hair strands is baked in as hair colour. Fix the cut-out, not the mesh. CONFIRMED (raw) — [image-3d](https://github.com/animede/image-3d)
- **Try 2-3 seeds first:** skin blotches on the chest or patches on shoes depend on the seed and cannot be repaired afterwards; he calls this the best value step. About 5 minutes each, locally. CONFIRMED (raw) — [image-3d](https://github.com/animede/image-3d)
- **Projecting the art onto the face, two warnings.** (a) A few pixels of offset gives speckle on cheeks and chin, worse than the untouched face; he transfers only a soft colour tone to the head. CONFIRMED (raw) — [image-3d](https://github.com/animede/image-3d). (b) It matched head-on but gave doubled eyes and jagged fringe at 3/4 view, so he removed it. CONFIRMED (raw), 2026-12-14 — [crimson-doll-cloth](https://github.com/ftpud/crimson-doll-cloth)
  - Contradicted in part by image-3d's older Hunyuan route, where front projection avoided eye misalignment, at the cost of flat sides — [same README](https://github.com/animede/image-3d)
- **Hidden surfaces:** generators paint invented colours under clothes, and on up- or down-facing ledges no camera sees. He gives a hidden texel the colour of the surface covering it. CONFIRMED (raw) — [image-3d](https://github.com/animede/image-3d)
- **One colour per part, named by a vision model:** number the parts on a contact sheet, let a vision model name each part and its colour, then check. CONFIRMED (raw) as built; quality on people not reported — [paint-to-print-3d](https://github.com/tntpsu/paint-to-print-3d)
- **Keep small vivid colours in the palette:** a control for how much small colourful areas count, so a brown model with green eyes keeps a green. CONFIRMED (raw) — [Model-Painter](https://github.com/DrFlGd/Model-Painter)

### Inferences
- The lightness trick is risky for us: black hair against dark skin, or white cloth against pale skin, differ mainly in lightness. Use it inside a region, not between regions.
- The two projection failures describe the same cause as our jagged-face rounds: art and sculpt are a few pixels apart. They support "art decides which colour, clay decides the edge".

### Gaps
- Generating with a colour-ID map (one code colour per material) and then printing: no first-hand report. NOT FOUND.
- Cel-shaded re-texture of an existing mesh, then segmentation, for printing: no first-hand report. NOT FOUND.

## 5. The 5 most useful tricks we are probably not using

Keyword search of our `scripts/`, `pipeline/`, `docs/` and skills on 2026-12-16 (`projects/` was NOT searched): SegviGen does not appear, and SAM appears only in docs. Trick 4 we partly do (flat art, Remove Lighting). For tricks 3 and 5 I did not check whether a job already does something similar.

1. **Give the segmenter our own 2D colour map (SegviGen, 2D-guided mode).** The only tool found where the approved art can steer a 3D split. MIT, Linux, 24 GB, so it needs a rented GPU. Source: [SegviGen](https://github.com/Nelipot-Lee/SegviGen).
   - *Cheap test:* one finished, non-customer model whose final labels we have. Paint its front view flat in our label colours, run once, and compare area wrong % with our Tripo colour-mode result (7 %). Stop if hair against skin is not better. Watch the 512 resolution limit.
2. **SAM on two kinds of render, with their bug fixes.** Unlit texture for irises and lips, clay normals for creases, plus close-up head cameras (our addition). Vote by angle² x confidence, fill along the surface. Sources: [AMSPaint](https://github.com/Booyaka101/amspaint) (MIT), [flatcolor3mf](https://github.com/ericinawise/flatcolor3mf) (ideas only, no licence).
   - *Cheap test:* one finished head, 8 close-up views, SAM 2 only, no CLIP. Score hairline and eye regions against our final labels. First check the face-ID render: MSAA off, `GL_DITHER` off, culling off, every ID decodes back exactly.
3. **Use Tripo parts as a vote, then repair face and hair by depth.** Copy part labels back by exact vertex match, name parts on a numbered sheet, then move hair triangles inside the face ellipse and close to the skin back to the face. Sources: [crimson-doll-cloth](https://github.com/ftpud/crimson-doll-cloth), [paint-to-print-3d](https://github.com/tntpsu/paint-to-print-3d).
   - *Cheap test:* free, on the Tripo segmentation files we already paid for. His 7 mm appears to be at life size (viewer scale about 1.65 m), so about 0.6 mm at 150 mm; that scaling is my estimate, so sweep 0.3-1.5 mm. Count wrong hair/skin area before and after.
4. **A flat-colour twin of the approved art, used only for colour.** Same pose and outline, 4-6 solid colours, no gradients, no outlines, clean cut-out between hair strands, Remove Lighting on. Sources: [glb2bambu](https://github.com/4mYHime/glb2bambu), [3dprinting.com](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/), [image-3d](https://github.com/animede/image-3d).
   - *Cheap test:* re-texture one existing mesh with the flat twin (one texture charge, needs the owner's OK) and count raw colour islands under 1 mm² before any cleanup, against the normal texture.
5. **Treat hidden faces as their own class.** Mark every triangle no camera sees well; give it the colour of the surface covering it, never the texture's colour. Source: [image-3d](https://github.com/animede/image-3d).
   - *Cheap test:* free. On one finished model, list triangles with no view better than about 80 degrees, and check what share of our past colour leaks (collar, under hair, sleeve openings) lie on them.

Close runners-up: trying 2-3 seeds before colouring; a palette rule that protects small vivid areas; Bambu's Gap Area at 0.05.

## 6. The 3 most common failure reasons

1. **Light is mistaken for colour.** Baked shadows, gradients and noise become extra regions or a third-colour band at every soft edge. Seven independent sources: [3dprinting.com](https://3dprinting.com/reviews/tripo-h3-1-review-from-image-to-3d-print/), [ditherforge #7](https://github.com/rtwfroody/ditherforge/issues/7), [BambuStudio #13224](https://github.com/bambulab/BambuStudio/issues/13224), [glb2bambu](https://github.com/4mYHime/glb2bambu), [modeltri](https://github.com/Eloy3FS/modeltri), [ReColor](https://github.com/o0mdg0o/ReColor), [flatcolor3mf](https://github.com/ericinawise/flatcolor3mf).
2. **Small, important features lose to big areas.** Eyes, irises, stripes and carved faces are averaged away, merged as "islands", or shifted between views: [concept-to-3d-pipeline](https://github.com/leonardobove/concept-to-3d-pipeline), [glb2bambu](https://github.com/4mYHime/glb2bambu), [AMSPaint](https://github.com/Booyaka101/amspaint), [image-3d](https://github.com/animede/image-3d), [Texture to Filament](https://superhivemarket.com/products/texture-to-filament/faq).
3. **The mesh does not match the meaning.** Loose fragments, hidden faces and touching surfaces give thousands of parts, skin inside hair, or open holes after splitting: [SAMesh #9](https://github.com/gtangg12/samesh/issues/9), [crimson-doll-cloth](https://github.com/ftpud/crimson-doll-cloth), [paint-to-print-3d](https://github.com/tntpsu/paint-to-print-3d/blob/HEAD/docs/GENERALIZATION_SAMPLE_RESULTS.md), [3DWithUs](https://3dwithus.com/tripo-ai-review-3d-printing).
