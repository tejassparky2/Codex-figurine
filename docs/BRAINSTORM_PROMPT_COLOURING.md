# Brainstorm prompt: leak-free, art-exact colouring of 3D-printed figurines

Paste everything below the line into another AI agent (ChatGPT, Gemini, Codex, Claude) and bring the answer back.

---

I make multi-colour 3D-printed figurines and need the best possible method, in software, to colour a sculpted mesh
so that every colour region matches the approved 2D art 1:1, with perfectly clean edges and zero colour leaks.
Please brainstorm deeply and give me a ranked list of concrete methods.

## The setup
- **Input mesh:** an AI-generated sculpt (Tripo 3D, "H3.5") of 1-2 people, about 2 million triangles, watertight,
  with a 4K baked PBR texture. The texture is a rough guess: soft, blurry edges and baked shading, often wrong near
  small features. The geometry is good: brows, eyelids, lips, hair masses, jewellery and borders are sculpted as
  relief, but colour edges often sit on smooth skin with no sharp geometric edge.
- **Reference:** one approved front image (2732x4096) and sometimes one side image, in a semi-realistic or
  Pixar/chibi style. The model was generated from these images, so proportions match closely but not exactly.
- **Output:** a 3MF with one filament colour per triangle (Bambu/Orca `paint_color` per-triangle painting; triangles
  may be split along curves). Palette of 5-6 solid colours (skin, black, white, gold, a cloth colour, red).
- **Printer:** Snapmaker U1, 4 toolheads, 0.4 mm nozzle, 0.16 mm layers, figurine 130-200 mm tall (a face is
  about 20-30 mm wide). Lash bands are about 0.4 mm wide; the smallest colour islands must be at least about 0.5 mm².
- **Compute:** Windows PC, RTX 3050 (6 GB VRAM), 8-core CPU, Python (numpy/scipy/CuPy/Numba), Blender 4.x
  scriptable headless, any free open-source library. No paid services.

## What we already do
- A graph cut on the texture to get initial labels, then many specialised passes. Examples:
  - eyes designed from rules: white socket, iris clipped by the lids, lash band 0.40-0.45 mm;
  - brows coloured as the whole sculpted brow pad;
  - a min-cut along creases for each boundary, then curve smoothing;
  - contour splitting of triangles along smooth curves (no sawtooth);
  - jewellery coloured by relief / sphere fitting;
  - borders traced at constant width;
  - speck cleanup with protect masks.
- **Checks:**
  - leak and speck counter on renders from many angles;
  - sawtooth / edge-roughness score;
  - "paint follows clay" check (colour edge vs sculpted edge);
  - face-landmark (MediaPipe) comparison of art vs render;
  - an independent decoder of the 3MF;
  - an Orca slice.

## What still goes wrong (why we need many rounds)
- Colour edges are traced from the front, so they smear or zig-zag on surfaces seen at a grazing angle: the sides of
  the brows, temples, behind the ears, sideburns, the folds of cloth borders.
- Hairlines and brow outlines come out slightly jagged or with stray single triangles; tiny skin islands appear
  inside hair and hair specks on skin.
- The lash band and borders vary in width and have gaps.
- Feature shapes drift from the art: brows thicker or thinner, eye opening a little off, lip line moved.
- Each round fixes the circled spots locally and sometimes creates a new fault nearby.

## What I want from you
1. **Methods, ranked by expected quality gain.** Include:
   - algorithms (MRF/graph cut formulations, geodesic curve smoothing, curvature ridge/valley snapping);
   - differentiable rendering to fit labels to the art (nvdiffrast / PyTorch3D);
   - multi-view fusion;
   - 3D face model fitting for dense correspondence (FLAME / DECA / EMOCA);
   - segmentation models (SAM / SAM2) on the art and on renders;
   - height-above-fitted-surface for hair masses;
   - heat-method geodesics for constant-width bands;
   - anything else you know.
   For each method say: what it solves, which open-source library, rough compute on my GPU, and its known pitfalls.
2. **How to trace the art exactly on a curved surface** without smearing on surfaces turned away from the camera.
3. **How to make edges clean by construction** rather than cleaning up afterwards, and how to guarantee no islands
   below 0.5 mm² and constant-width bands.
4. **Objective acceptance metrics** that predict what a human reviewer will circle on renders at any angle,
   including "as printed" checks from the sliced G-code.
5. **A proposed pipeline**, step by step with pseudo-code for the hardest step, that would make round 1 right.

Be specific and practical. Prefer methods that run locally and are proven in published work or real tools. Say
plainly if something will not work at this scale (2 M triangles, 0.4 mm nozzle).
