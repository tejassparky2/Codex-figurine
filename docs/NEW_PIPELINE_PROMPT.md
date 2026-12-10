# Prompt: build a figurine colouring pipeline from scratch (Gemini / Codex / Claude)

> 2026-12-10: the owner started the three teams with HIS OWN shorter prompt (in docs/OWNER_REQUESTS.md), not the
> long one below. The ADDENDUM right after this note fills its gaps; paste it into each team's session as a message.

## ADDENDUM (paste as a follow-up message)

```text
Extra facts for the pipeline (add to your plan; these are fixed rules, not suggestions):

1. OUTPUT FILE: a 3MF that Snapmaker Orca / OrcaSlicer opens WITH the colours. Use per-triangle multi-material painting, stored the way the slicer stores its own painted models; read the slicer's source code for the exact attribute. Material/colour-group 3MFs open UNCOLOURED in these slicers, so do not deliver those. Prove every file by slicing it from the slicer's command line.
2. PRINT SETUP:
   - Snapmaker U1: 4 heads, 0.4 mm nozzle, 0.16 mm layers for the whole print.
   - Figures print TILTED BACK 45 degrees, face up, so supports never touch the face. Compute every pause/swap height at that tilt.
   - Tilt only if the plan needs 0-2 stops; with more, print upright.
   - Smallest colour detail: about 0.5 mm wide and 0.5 mm2.
3. SIZES:
   - Anime elf: 150 mm.
   - Family of 6: 150 mm.
   - Semi-realistic couple: 200 mm.
   - Only 130 / 150 / 180 mm exist, plus 200 mm for semi-realistic full body.
4. SPOOLS (slicer hex):
   - Shelf spools:
     - Apricot #E6BAA8
     - Matte Beige #B79A77
     - Black #0E0E10
     - Pure White #FFFFFF
     - Silk Gold #EFC13A (render it as metallic gold #D4AF37, never flat yellow)
     - Yellow #FFCC33
     - Red #BB1D11
     - Grass Green #00B51B
     - Light Blue #7FB2E5
     - Simply Silver #8C979D
     - Dark Brown #4C2C21
     - Pink #F1B3C0
     - Purple #854C83
     - Royal Blue #01387B
     - Orange #F9A800
   - Elf: Matte Beige skin, Black, Pure White (hair too), Silk Gold. Her staff is printed separately in Red + Silk Gold.
   - Couple: Apricot skin, Black, Pure White, Yellow (borders, jewellery, shoes), Grass Green, Red.
   - Family: Apricot skin, Black, Pure White, Light Blue, Simply Silver, Dark Brown, Red, Yellow, Matte Beige, Pink.
5. EYES (the one place where we do NOT copy the art 1:1):
   - Pixar/anime: the eyeball is white; a BIG BLACK iris, even when the art's iris is brown; ONE white catchlight dot on the side the art has it, the same side on both eyes; a thick black upper lash. Sculpted lashes are ALL black, including both corners and the pockets between spikes; no skin inside the eye.
   - Semi-realistic: the iris is clipped by the lids, with no catchlight dot.
   - Teeth: one clean shape.
6. CLEAN COLOUR RULES:
   - Hair, beard and brows are solid, with no strands, dots or speckle.
   - Baked shadows in the texture must never become black paint.
   - A bindi or mole is a flat round dot.
   - Raised things (buttons, trims, jewellery, frames) are ONE colour, walls included.
   - The sides of spikes and undercuts take their object's colour.
7. SPLITTING: never split a couple or a small group without asking me first; plan pauses on the whole piece. The family of 6 may be split. Glue seams always at the BACK, never visible from the front.
8. PRIVACY AND MONEY: the family and couple are REAL CUSTOMERS. Never upload their models, art or renders to any online service, API, website, forum or GitHub; process them only on this PC. No paid service without my OK. Keys only in a .env file.
9. PROOF:
   - For every model:
     - renders in the filament colours, flat light;
     - the front;
     - 4 sides;
     - every face close up at yaw 0 / +-35 / +-60 / +-90;
     - the art next to the model at the art's angle.
   - End every report with a table: requirement | done / not done | evidence. Say plainly what you did not check.
```


Owner, 2026-12-10: "Now I want to create a new pipeline from scratch give prompt for gemini codex and claude in
different session ... everything from scratch it can use any programing language any softwares any opensouce ...
final goal is to color model perfectly ... auto leak detect everything and it should be speed effective with deep
intelligent with deep research".

Paste the block below into each session, in a new empty folder. Change only the first line (the team name).

```text
TEAM: <Gemini | Codex | Claude>. You are one of three independent teams building the same system. Do not look for or reuse any other team's code.

# Mission
Build, from scratch, a system that takes a 3D figurine model and paints it, triangle by triangle, in a small set of real filament colours, so that it prints PERFECTLY on a multi-toolhead FDM printer with no hand-painting and no colour leaks. It must be fast, automatic, and it must find and fix its own mistakes before a human sees the result.

You may use any language (Python, C++, C#, Rust, Java, CUDA, ...), any open-source library, model or software (Blender, CGAL, libigl, OpenCV, PyTorch, ONNX, segmentation or vision foundation models, slicers on the command line, ...). Start from an empty folder. Choose everything yourself, after research.

# Inputs (per job)
1. A textured mesh (GLB) from an image-to-3D service.
   - It has 0.5-2 M triangles and is usually watertight or nearly.
   - The texture is noisy: baked lighting and shadows, blurred edges, colours that drift across the sculpted borders, sometimes features painted beside the sculpted shape (for example lashes drawn next to the sculpted lashes).
   - The sculpted geometry (creases, raised trims, buttons, lash spikes, brow pads, beard strands) is usually MORE reliable than the texture.
2. The approved reference art: one front image, sometimes a few more. It is the target look: which colour goes where, how eyes, brows, mouth and trims look. The art can be at a slightly different head angle from the model.
3. A palette: the filament spools on the shelf, each with a name and hex. Typically 4-6 colours per job, for example skin, black, white, gold, red, plus 1-2 more.
4. Target height: 130, 150, 180 or 200 mm.
5. Later rounds only: the owner's feedback. A screenshot of a render with hand-drawn red circles and a few words ("lashes should be black", "follow the clay here"). The system must map each circle back to the 3D region and fix exactly that, without breaking anything accepted earlier.

# Output (per job)
1. A 3MF that OrcaSlicer-based slicers (Snapmaker Orca, OrcaSlicer, Bambu Studio) open WITH the colours.
   - Use per-triangle multi-material PAINTING, the way the slicer stores its own painted models.
   - Research the exact 3MF attribute and encoding in the slicer source code and verify by opening the file with the slicer's command line. Material/colour-group 3MFs open UNCOLOURED in these slicers, so do not deliver those.
   - Watertight, one body per printed part, correct size in mm, extruders mapped to the palette.
2. Renders for the human, in the real filament colours with flat studio light:
   - front hero;
   - a 4-side turnaround;
   - close-ups of every face at yaw 0 / ±35 / ±60 / ±90;
   - the art next to the model at the art's own angle.
3. A machine-readable report: every check, with its numbers, and a plain list of what was NOT verified.

# Printer facts (hard constraints)
- Snapmaker U1: 4 toolheads, 0.4 mm nozzle, 0.16 mm layers.
- More than 4 colours means pauses where a head's filament is swapped at a given height. Plan the colour-to-head assignment and the pause heights. Minimise stops: two swaps whose height windows overlap share one stop.
- Figures usually print tilted back about 45° about X, face up (supports never touch the face). Every height plan is computed at the TILTED orientation. Tilt only if the plan needs 0-2 stops, otherwise print upright.
- Smallest printable colour feature is about 0.4-0.5 mm wide. A colour island under about 0.5 mm² is a defect unless it is a designed feature (a pupil highlight, a button).
- Prefer 0 mm² of hand-painting. If something cannot be printed in colour, report it with its area.

# What "perfect" means (acceptance criteria)
1. Every colour edge follows the SCULPT where the sculpt has an edge: crease, step, raised border, relief foot, or the edge of a bump. Where the sculpt is smooth, the edge follows the ART as a smooth designed curve.
   - Never jagged: no triangle staircase. Cut the triangles along the edge so the boundary is a smooth line in the mesh.
   - The mesh stays watertight after cutting.
2. Raised or sculpted objects take ONE colour, walls included: buttons, buckles, trims, lash spikes, brow pads, glasses frames, jewellery.
3. Eyes (stylised / Pixar / anime):
   - the eyeball surface is white, except the iris/pupil (black) and one catchlight dot on the art's side (same side on both eyes);
   - sculpted lashes are entirely black, including the pockets between spikes and both corners;
   - no skin inside the eye or the lash shape;
   - both eyes are matching shapes, unless the art differs.
4. Mouth: lips skin; teeth one clean shape if shown; no black inside the mouth unless the art has it.
5. Hair, beard, brows: solid colour, smooth outer edges; no strands, dots or speckle from the texture.
6. Baked shadows in the texture must NOT turn into black or dark paint.
7. Symmetry where the art is symmetric.
8. Grazing and hidden faces (sides of spikes, undercuts, ear rims) take the colour of the object they belong to, not a projection smear.
9. No regressions: a fix round must not change regions the owner accepted earlier. Keep the accepted state as a fixture and diff against it.

# Automatic leak detection (core feature, build it early)
Build a detector that finds every defect without a human, from geometry, colour labels and renders at many angles:
- small islands and thin strands per colour;
- jagged or noisy boundaries (a boundary-roughness score);
- boundaries that leave the nearest sculpted edge where one exists;
- raised objects with mixed colours;
- art-vs-model mismatch per region at the art's angle. Build the tolerance band from the ART's edges only, never from edges the bad paint itself created, or thin streaks will pass;
- asymmetry;
- colours unreachable by the head plan;
- regressions against accepted fixtures.
Each finding carries: type, 3D location, area, a close-up image and a suggested fix. Then an automatic fix loop repeats until the detector is clean or a time box is hit. Report what stayed open.

# Speed targets (one Windows 11 PC, consumer NVIDIA GPU with 4 GB VRAM, multi-core CPU)
- A full first colouring of a 1-2 M triangle figure, with checks and renders: under 15 minutes.
- A fix round for circled spots: under 5 minutes.
- Use the GPU for rendering, rasterised face-ID buffers, segmentation models and distance fields. Run independent work in parallel. Cache every expensive step; a change re-runs only what it affects.
- Every step is a command-line tool with a config file; every number is a named parameter. A change is one number plus a re-run, never new code per job.

# Deep research first (deliver before building)
Write RESEARCH.md: the state of the art and what you will use, with reasons and measured trade-offs. At least cover:
- mesh segmentation (geometric and learned);
- 2D foundation segmentation models lifted to 3D through multi-view rendering and voting;
- matching a reference image to a mesh (camera fitting, feature matching);
- curvature, crease and relief extraction; height fields and signed distance fields;
- removing baked lighting from textures;
- conforming mesh cutting along smooth curves; graph-cut / MRF labelling with smoothness;
- symmetry detection;
- the slicer 3MF paint format;
- multi-material pause planning.
Cite sources. Benchmark the top 2-3 options per stage on synthetic tests before choosing.

# Build plan (milestones; each ends with tests passing and a short log)
- M0 RESEARCH.md + architecture + test plan.
- M1 Mesh and texture I/O; GPU renderer (flat colours, face-ID buffer, any camera); 3MF paint writer, verified by opening in a real slicer from the command line.
- M2 Geometry analysis: creases, relief, raised objects, symmetry planes, eye spheres, part/object segmentation.
- M3 Labelling: texture + art + geometry -> per-triangle colours, with smooth conforming cuts.
- M4 Leak detector + auto-fix loop + regression fixtures.
- M5 Feedback: circled screenshot -> 3D regions -> targeted fix.
- M6 Print plan: tilt, head assignment, pause heights, stop count.
- M7 End-to-end on a sample model, timed, with the full report and renders.

# Rules
- This PC is SHARED with two other teams running at the same time. Before any heavy job (GPU models, renders of 1 M+ triangles, big booleans, slicing), check free RAM >= 6 GB and free GPU memory >= 1.5 GB. If either is short, wait and re-check every 30 s. Run at most one heavy job at a time, and free GPU memory when done. Never stop or kill processes you did not start.
- Paid services or credits: never without the owner's explicit approval. Keys go in a .env file, never in code or git.
- Never upload customer photos or models to public places.
- Log what FAILED as well as what worked, with numbers.
- Every report ends with a table: requirement | done / not done | evidence | reason.
- Never claim "done" for something you did not verify. Say plainly what was not checked.
- Build synthetic test models for every hard case: sculpted lashes, eye whites, buttons, trims, glasses frames, beard strands, teeth, baked shadows, grazing spike walls. Add a fixture for each bug you fix.

Start with M0. Ask the owner for the first sample model, reference art and palette when M1 is ready.
```
