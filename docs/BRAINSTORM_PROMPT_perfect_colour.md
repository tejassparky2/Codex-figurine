# Brainstorm prompt: perfect automatic colouring (for a second account / another model)

Paste everything below the line. If the session can read files, point it at the repo C:\Users\tejas\Documents\figurines, or at GitHub tejassparky2/Codex-figurine, branch `figurines`: docs/PERFECT_COLOUR_ROADMAP.md, docs/ML_PLAN.md, docs/RULES.md, docs/PROVEN_METHODS.md, scripts/ml/CHECKPOINT.txt.

---

I run a small business that makes multi-colour 3D-printed figurines (mostly SEMI-REALISTIC wedding couples and families; also Pixar/chibi, anime, deity statues) from customer photos. I want to reach PERFECT automatic colouring: the customer approves the result in one review round, with nothing to correct. Brainstorm with me like a senior research engineer. Be creative: any tool, model, service or method is allowed (open-source, paid APIs, cloud GPUs, Blender, game engines, image AI, manual-assist UIs). Then be rigorous: rank the ideas by expected gain against effort, and give each one a cheap experiment that proves or kills it within a day.

## How a job works today
1. Customer photo -> stylised ART (ChatGPT image edit), approved by me. Usually a front view, sometimes a back view.
2. ART -> Tripo AI (H3.5, ~2 M faces) -> a textured GLB: a very good sculpt ("clay") plus a baked colour texture (with lighting removed).
3. Colouring = choose ONE filament colour per triangle from 4-7 shelf spools: skin, black, white, gold, red, green, ...
   - Printer: Snapmaker U1, 4 toolheads, extra colours by pause/swap; 0.4 mm nozzle, 0.16 mm layers, prints tilted 45°.
   - Output: a 3MF with per-triangle paint.
4. Checks, then my review on lit renders. I circle faults (leaks, jagged edges, wrong-coloured parts, eye details). Then fix rounds, then print.

## Where we struggle most: SEMI-REALISTIC (focus your answer here)
Pixar/chibi jobs mostly work: big simple shapes, designed eyes. **Semi-realistic is where most of the rounds and time go.** Examples: wedding couples in saree / sherwani, 150-200 mm full body, faces that must match the approved render exactly.

Why it is harder:
- Faces are small and natural: about 15-20 mm tall on a 200 mm figure.
  - The eyes are a real iris clipped by the lids, with NO catchlight dot.
  - The eyelid line, eye corners, lips, teeth, eyebrows and the nostril shadow all sit at or near print resolution.
  - A one-triangle mistake reads as a "wrong face".
- Indian bridal detail:
  - jewellery: necklaces, nath (nose ring), earrings, maang tikka, bangles;
  - saree borders and pleats; dupatta and stole edges; jasmine hair flowers.
  - These are thin, layered features, mostly gold on skin or on cloth.
  - The texture bleeds there, and the sculpt edges are faint.
- Realistic skin and hair:
  - shading baked into the texture reads as a different colour;
  - the hairline, the parting and the beard edge must be smooth and solid, with no stray strands or dots.
- Several real colours sit close in hue (two greens, maroon vs red, gold vs skin). Picking the spool by eye cost a whole print once; we now match spools by measured ΔE to the photo.
- My circles on semi-real jobs: leaks at the collar and stole edges, jewellery merging into skin, jagged lip and eye edges, wrong colour on small parts (nath, earrings), the hairline.

Measured numbers above come mostly from these jobs: the couple bride at 62 % and the saree couple's many rounds.

Give semi-realistic its own section in your answer:
- what changes for faces and jewellery at 0.4 mm;
- whether the art should be generated differently (palette-locked, simplified jewellery, borders exaggerated to printable widths);
- which tools handle realistic faces: face landmarks / face parsing models that run on renders and are lifted to the mesh.

## My rules
- The ART decides WHICH colour each sculpted part gets; the CLAY decides WHERE every edge goes. The texture is only a helper.
- Only faults a 0.4 mm nozzle / 0.16 mm layer will actually print count. No sub-resolution polishing.
- Eyes are designed, not traced: a white socket, a big black iris, a white catchlight on the art's side, a thick upper lash.
- Plain clothes with borders. Bindi and moles are painted flat. Solid hair.
- Shared reusable tools only (no per-model scripts). Customer data stays on my PC. Commercial licences only for anything in production.

## Sources available per job
- the approved art (front, often back), the customer photo, the JOB palette (spool hex colours);
- the Tripo GLB: mesh + texture + UVs, from the multi-view generation;
- the clay geometry: creases, curvature, normals, ambient occlusion;
- 13 finished figurines with accepted colours. Each has many review rounds: rejected round -> my circles -> fixed round. Two have my own hand repaints done in the slicer;
- a library of written rules and proven designed-feature tools (eyes, teeth, borders, glasses);
- hardware: a laptop, i7 6-core, 16 GB RAM, RTX 3050 with 4 GB; a vast.ai account for rented GPUs; ChatGPT, Tripo Studio (credits, plus an MCP for agents), Codex as a second coding team.

## Measured so far (held out = tested on figurines the model never saw)
- Today's rule-based tool (texture prior + crease-aware graph cut + cleanup): area accuracy ~0.91 mean.
  - Fails where the final colours come from the ART and not the texture: a couple bride 62 % (gold borders where the texture shows skin); a family of 6: 50 %.
- LightGBM per-face model on texture + geometry features: ~0.90, so it did not beat today.
  - Learning curve flat after ~5 figurines: WHICH data matters more than how much.
  - One job where I printed a different colour than the art (teal art -> army-green spool) poisoned the training.
- Pretrained 3D geometry features (PointNet++): texture alone 40 % vs texture + PointNet++ 31 % per-face held out, so they hurt. PartField is excluded (non-commercial licence).
- Texture lifts big regions well (hoods 98 %), but small parts fail: eyelid recall 4 %, a circled hood notch 0 %.
- Fault finding: today's checker catches 64 % of the fault area on one held-out bride and 0/16 of my circles on another figurine. A learned ranker did worse.
- Procedural geometry (code-built snake coils to fill a back) worked mechanically but looked fake. Regenerating in Tripo from better art looks better.

## The current plan (critique it, improve it, or replace it)
1. Project the approved art onto the mesh: fit the camera from the silhouette + face landmarks; the back art onto the back.
2. Split the clay into crease-bounded parts; one colour per part by a vote (art > texture).
3. Small parts via SAM 2 on 12-24 rendered views, lifted to the mesh.
4. A fault checker that compares art and model part by part, learned from my circles.
5. A data loop: every round, circle and repaint saved automatically; plus painted MakerWorld 3MFs with their pictures.
6. Our own neural net (art + texture + geometry) on a rented GPU, only if 1-4 plateau.

## Questions I want answered
1. What is the BEST overall architecture to reach one-round approval? Think beyond my plan: for example, ask Tripo / an image model for a FLAT-COLOUR multi-view of the art and use it as the texture; generate the art already in the exact spool palette; per-part colour from multi-view image segmentation + VLM labelling ("this is the sash -> gold"); a human-in-the-loop click UI; anything else.
2. How do I make Tripo's own texture closer to the final colours at generation time, so colouring becomes mostly snapping? (Prompting, the art style, palette-locked art, multi-view inputs, texture re-generation.)
3. Which existing open-source or commercial tools already solve "mesh part segmentation + per-part colour from reference images"? Check their licences.
4. How do I get near-perfect SMALL features (eyelids, eye corners, thin stripes, notches) at 0.4 mm print resolution?
5. How do I build a checker precise enough to be a pass/fail gate, compared with how I judge (lit renders vs the art)? Could a vision-language model compare the renders with the art?
6. What data would help most, and how do I get it cheaply? Synthetic data (render-and-paint my own meshes with random palettes)? MakerWorld? Objaverse?
7. The ranked list: top 10 ideas, each with the expected gain, effort, cost, risk, and a one-day experiment with a pass/fail number.

Answer in plain English with tables where useful. Say clearly where you are unsure. Don't propose anything that sends customer photos or models to a service that trains on them.
