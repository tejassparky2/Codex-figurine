---
name: text-image-to-3mf
description: Make printable multi-colour objects from TEXT or a flat IMAGE - name boards, keychains, display bases and plinths, plaques, logo signs, coasters, pen stands, clock dials and other mechanical parts - in OpenSCAD, Blender (bpy) or Python, and deliver ONE 3MF that opens already coloured in Bambu Studio / OrcaSlicer / Snapmaker Orca (plus an optional coloured GLB to preview or share). Use when asked for a name keychain, name plate, base with text, logo sign, "make this image 3D printable in colours", a round base with standing letters, or any designed (not scanned, not AI-sculpted) object. Not for figurines or sculpted people/animals (that needs image-to-3D and colour painting).
---

# Text / image -> coloured 3MF

Designed objects are exact geometry. There is no AI 3D model and nothing to pay for: letters, logos and dials come
straight from the text or the artwork, so the print matches it exactly. Everything here was built, sliced and checked.
The numbers are measurements, not guesses.

**Make it beautiful, not a plain box with text.** The default is: DESIGN the object as a picture first (ChatGPT or any
image model, section 0), then build it from that picture. The plain templates are only for fits and simple parts.

**Scripts are in `scripts/` and templates are in `templates/` next to this file.** They need Python 3.10+ with numpy, plus
scipy and Pillow for images. Optional tools are OpenSCAD (2021.01 works) and Blender (4.5+ for the Manifold boolean).

## 0. Design first: the person gets the picture from ChatGPT, Claude builds it (default for keychains, name boards, logos, signs, coasters)

Nobody needs browser automation. The person talks to Claude, Claude hands them a prompt, they bring back the picture.

1. **Ask what they want** (one short message, skip what they already said): the object (keychain, name board, door
   sign, coaster, logo plaque, magnet, bookmark, pen-stand panel, base front), the exact text and spelling, the theme or
   look ("peacock", "cricket", "mandala", "cute unicorn", their logo), the filament colours they want - ANY number their
   printer can do (the first is the base and border) - their printer (section 2a), and the finished width in mm.
2. **Write the prompt for them**:
   `python scripts/design_prompt.py --object keychain --text "ALEX" --theme "peacock feathers curling round the name" --colors "black,royal blue,grass green,golden yellow" --style elegant --size 70`
   and give it back in a code block, with: "Paste this into ChatGPT (or Gemini, Copilot, any image AI). Download the
   picture and send it here. If it looks wrong, ask the AI to fix that one thing, or press regenerate."
   The prompt carries the print rules that make the picture printable: exactly those solid colours (any number), no gradients or
   shading, lines at least ~1.2 mm at the finished size, one die-cut outline with a border, holes drawn as empty
   background. It picks the background (white, or magenta / cyan when a filament is close to white) so a white PART is
   never mistaken for a hole.
3. **When the picture arrives** (an attached image: use the saved file path the message gives; or a path they type),
   look at it first: text spelled right, only the asked colours, every colour area wide enough, the hole really empty,
   nothing cut off at the image edge. If something is wrong, tell them the ONE fix to ask the AI for. Do not build a
   bad picture.
4. **Build**: `image_to_3mf.py design.png -o x.3mf --width 70 --palette <the same hexes, base first>
   --heights "#<text colour>:1.6:1.0,..."` (the text highest). Then `top_view.py`, `blender_render_3mf.py` for the
   preview they see, and a slice (section 7). Send the render and say the size, colours, time and grams.
5. Optional shortcut: if Claude in Chrome is connected and they ask for it, Claude can paste the prompt into their
   ChatGPT and download the result itself. Same prompt, same checks.

Measured on the peacock keychain (prompt above, ChatGPT got it right first time): 69.5 x 22.8 x 4.6 mm, 4 colours,
0 open edges; test slice (OrcaSlicer, a 0.4 mm nozzle, 0.20 mm layers) 37 min, 4.2 + 0.4 + 0.8 + 1.4 g. Not printed yet.

## 1. Pick the route

| The job | Route | Start from |
|---|---|---|
| Name keychain, name tag, door sign, desk sign from TEXT (fastest, pure Python, any font) | Python text | `scripts/text_to_3mf.py` |
| Name keychain with exact numeric fits (OpenSCAD users) | OpenSCAD | `templates/name_keychain.scad` |
| Plaque, sign, coaster, dial, anything flat with coloured inlays | OpenSCAD pocket + plug | `templates/inlay_plaque.scad` |
| Round display base: cobblestone top, standing 3D name, quote round the side | Blender (bpy) | `scripts/blender_round_base.py` |
| Keychain, name board, logo, sign, coaster, magnet: anything that should look GOOD | ChatGPT design -> relief | section 0 |
| Logo / cartoon / name ART given as an image (PNG, JPG) | Python relief | `scripts/image_to_3mf.py` |
| Pen / brush cup with a name | OpenSCAD | `templates/pen_stand.scad` |
| Mechanical part (clock, box, holder, clicker) | OpenSCAD, parametric | section 5 |
| Sculpted figure or person | not this skill | image-to-3D + painting |

Rule of thumb: **OpenSCAD** for anything you can describe with numbers (fits, holes, text on flat faces).
**Blender** when the shape is decorative (stones, bevels, text bent round a curve) or needs a photo-style render.
**Python relief** when the design already exists as a picture.

## 2a. Colours and printers: the user's choice, not a fixed number

The number of colours is whatever the person wants and their printer can do. Ask which printer they have and pick
the delivery to match:

| Printer | How the colours print | Deliver |
|---|---|---|
| Multi-material with automatic switching (AMS / AMS lite, Prusa MMU, tool changers, IDEX, multi-head printers) | the slicer swaps per layer from the painted 3MF | the painted 3MF as built. More colours = more swaps, purge and time: say the estimate |
| More colours than the printer has slots | the slicer pauses for a manual swap where a colour is needed and no slot holds it | the painted 3MF + the swap list from the slicer, or design fewer colours |
| Single nozzle, no switching (most printers) | change filament at set heights (pause / M600) | `image_to_3mf.py --swap-step 0.6`: each colour, in palette order with the base first, is a flat layer 0.6 mm higher. The script prints the exact heights to change filament at. Any number of colours works, one change per colour. |
| One colour only | - | any route, one filament; the raised design still reads by shadow |

- Hard limit: the painted 3MF format holds 16 colours (the scripts refuse more).
- Slicers: the painted 3MF opens coloured in Bambu Studio, OrcaSlicer and its forks (Snapmaker Orca, ...).
  **PrusaSlicer, Cura, Simplify3D, any slicer:** add `--stl-dir parts/` to `image_to_3mf.py` / `text_to_3mf.py`. It
  writes ONE CLOSED STL PER COLOUR (pocket + plug, each colour sunk `--inlay-depth` 0.6 mm into the plate; volumes add
  up exactly to the painted body, tested). PrusaSlicer: select all the STLs, drag them in together, answer "Yes" to
  "load as a single object with multiple parts", then set each part's extruder. Cura: load all, select all,
  Ctrl+Alt+G (merge), then set each part's extruder.
- Image AIs blend or drop colours past about 8: check every colour is really in the picture.
- In single-nozzle mode the preview and the 3MF are coloured by height band, exactly as the printer lays them down. The
  sides of the taller layers show stripes of the lower colours, the usual look of a filament-swap print.
- Tested: the peacock design with `--swap-step 0.6` gave 4 flat layers with changes at Z 3.00, 3.60 and 4.20 mm,
  0 open edges, and a top view identical to the multi-material version.

## 1b. Text route: a name in one command (pure Python)

```sh
python scripts/text_to_3mf.py "ALEX" -o alex.3mf                                    # black plate, white letters
python scripts/text_to_3mf.py "Maya" -o maya.3mf --colors "navy,white,pink" --font "Comic Sans MS" --hole top
python scripts/text_to_3mf.py "Dr. Rao
Room 12" -o door.3mf --shape rounded --hole none --width 110
```
- Colours: plate, letters[, outline]. Names (`black, white, red, royal blue, golden yellow, ...`) or hexes.
- `--shape outline` (plate hugs the letters, die-cut sticker look) or `rounded` (rounded rectangle sign).
- `--hole left|top|none`: the keyring hole sits just OUTSIDE the letters with a 2 mm ring.
- `--font`: a .ttf path or a family name; the Bold style is picked when it exists. Default: a chunky system font.
- The plate comes out exactly `--width` mm wide. Every `image_to_3mf.py` option passes through (`--glb`, `--stl-dir`,
  `--swap-step`, `--plate`, ...). It saves `<name>_design.png`: edit that picture and run `image_to_3mf.py` on it for
  anything the options do not cover.
- Tested: "ALEX" in black / white / red, 60 x 16 mm, 0 open edges; sliced in OrcaSlicer (0.4 mm nozzle, 0.20 mm
  layers): 23 min, 3.32 + 0.31 + 0.55 g. Two-line door sign 110 x 44 mm, 0 open edges.
- Complex scripts (Devanagari, Arabic, Thai): Pillow shapes them only when it has libraqm. Check the design PNG, or use
  OpenSCAD / Blender with a font that has the script.

## 2. Rules that apply to every route

1. **One STL per colour, cut from the same booleans (pocket + plug).** Every coloured element is subtracted from the
   body as a pocket and emitted again as the plug that fills it. The parts then share faces and never overlap.
   - **Test:** the part volumes add up to the fused body. Measured: plaque 15449.3 + 525.7 + 128.0 = 16103.0 mm3, and
     the fused body is 16103.0. On a clock dial the sum agreed to 0.001 mm3.
   - The first clock build failed this test by 112 mm3: the red arc crossed the white ticks. Overlapping parts let
     the slicer pick a colour at random.
2. **Deliver `paint_color` per triangle in a 3MF** (`scripts/parts_to_3mf.py`). Never `<m:colorgroup>` or
   `<basematerials>`: Bambu Studio and Snapmaker Orca import those **with no colour**.
   - STL carries no colour at all.
   - OpenSCAD's F6 render is always one colour, and F5 is only a mock-up.
3. **The merged mesh is non-manifold by design** (the pocket walls are coincident faces). `open edges` must be 0.
   - A `non_manifold` count is expected and harmless. For example, the round base below shows 6596 non-manifold
     edges, 0 open edges and 1 body.
   - Do NOT "fix" it by letting the parts overlap. That was tried: the shells interpenetrate and renders come out
     striped.
4. **Minimum sizes for a 0.4 mm nozzle:**
   - stroke width >= 0.45 mm (one extrusion line);
   - raised letters >= 0.6 mm (3 layers at 0.2);
   - a keychain plate >= 3 mm thick, or it bends;
   - a keyring hole >= 4 mm (3 mm is the absolute minimum for a split ring);
   - standing letters >= 2.5 mm thick front to back.
5. **Print flat, face up, no supports.** Every design here is a height field or has only vertical walls:
   - keychains, plaques and dials lie on their back;
   - standing letters are vertical walls;
   - a side quote is a 0.8 mm emboss.
6. **Text:**
   - **Non-Latin names:** never pass them on OpenSCAD's `-D` command line. Windows reads the arguments in the narrow
     codepage, so the plate gets carved `?????` silently, with exit code 0. Write the text into a UTF-8 `.scad`
     params file instead. Indic scripts: `Nirmala UI:style=Bold` (Windows), with `grow` about 0.15 because the
     strokes are thin.
   - **Text length:** a 110 mm wide plaque fits 1-2 lines of up to about 20 characters each. 30 characters is the
     limit (letters 4.7 mm high, stroke 0.5 mm).
   - **Ornaments:** text only by default. Add a heart or other ornament only when asked.
7. **Always look before you send:**
   - `scripts/top_view.py file.3mf out.png` (add `--front` for standing text). Orbit renders see flat parts edge-on.
   - Then slice it (section 6). A file that passes every mesh check can still slice wrong.

## 3. OpenSCAD route

```sh
# one STL per part, SAME parameters each time (a params file keeps them in step)
openscad -o plate.stl   -D 'part="plate"'   templates/name_keychain.scad
openscad -o letters.stl -D 'part="letters"' templates/name_keychain.scad
python scripts/parts_to_3mf.py plate.stl:#1A1A1A letters.stl:#F5F5F5 -o keychain.3mf --name keychain
python scripts/top_view.py keychain.3mf keychain_top.png
```

- **`name_keychain.scad`:** plate + loop + raised name. The name shrinks to fit:
  - OpenSCAD 2023+ measures it exactly with `textmetrics()`;
  - 2021.01 estimates the width from the character count (`resize`), so check long names in the preview;
  - tested with "ALEXANDRA" on a 60 x 18 plate.
- **`inlay_plaque.scad`:** body with pockets + ink plug + accent plug.
  - `raise` = how proud the plug stands; 0 = flush.
  - A raised inlay reads crisp from the side.
  - Swap the accent bar for `import("logo.svg")` to use a logo.
- **Guard the design with asserts in the .scad** (text taller than the face, name shrunk below 30 %, ring hole under
  3 mm). They fire at F5, before anything is exported.
- **Export every part in one go from one params file.** Exporting the letters, nudging a size, then exporting the body
  gives pockets that no longer line up.
- **Logos:** trace to SVG (Inkscape: Path > Object to Path, Plain SVG), then `import()`. To copy a logo already printed
  on a model, project its coloured faces onto a plane, close and smooth the mask, and trace the contours
  (`cv2.findContours` at about 40 px/mm works).

## 4. Blender route (bpy, headless)

```sh
blender --background --factory-startup --python scripts/blender_round_base.py -- \
    --name "HAPPY 60TH" --side "WITH LOVE FROM ALL OF US" --diameter 90 --out OUT --render
python scripts/parts_to_3mf.py OUT/body.stl:#8C979D OUT/name.stl:#BB1E10 OUT/side.stl:#F1ECE1 -o base.3mf --layer 0.2
```

**Tested design:** a round plinth with a brick rim, square cobbles in running bond (edge stones clipped to the circle),
the name in standing letters on the cobbles, and a quote bent round the wall.

**Test result:**
- 90 x 90.8 x 24.5 mm, 3 colours, 0 open edges, 1 body;
- test slice (OrcaSlicer, 0.4 mm nozzle, 0.20 mm layers): 2 h 28, 44.8 g + 1.5 g + 2.1 g;
- colour changes only where the colours share a layer (quote Z 6.2-8.4, name base Z 17-18.6). The letter tops above
  the rim print red with no swaps.

Techniques worth reusing in any bpy build:
- **1 Blender unit = 1 mm.** Export STL with `global_scale=1`.
- **Text to mesh without operators:**
  - `curve.body`, `size` and `extrude` (extrude goes both ways, so use thickness / 2);
  - then `bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))`;
  - centre the ink, not the font box.
- **Standing letters:**
  - rotate +90 degrees about X, so +Y up becomes +Z and the front faces -Y;
  - stand them ON the relief, 0.4 mm into it;
  - scale to the chord available at that line, so they never overhang the rim.
- **Text round a cylinder:**
  - subdivide edges longer than 1 mm first, or flat chords sag into the wall;
  - map x to angle (x / R), depth to radius and y to height;
  - sink 0.5 mm, stand 0.8 mm proud.
- **Booleans:**
  - use a modifier with `solver="MANIFOLD"` (Blender 4.5+; otherwise `EXACT`), and read the result back with
    `new_from_object`;
  - union the stones first, then subtract every plug from the body. That gives pocket = plug exactly.
- **Stones:**
  - each stone is its own closed prism with bevelled top edges, leaving a 0.8 mm gap to its neighbours;
  - never overlapping, because overlapping operands break the Manifold boolean;
  - **Failed:** concentric rings of sector stones made radial "cracks" where gaps lined up. A full-circle centre stone
    built as a pie with a slit left a visible crack. Square running-bond stones inside one ring of radial pavers
    fixed both.
- **Preview render:**
  - Cycles, GPU (OPTIX > CUDA > HIP > METAL, else CPU), a plain light studio sweep, no props;
  - in mm scenes, raise `clip_end` and scale the light energy with size squared;
  - **Failed:** the first two renders were washed out to white (light 2.5e6 W, world 0.6). Light 2.5e5 W and world
    0.12 show the true filament colours.
  - Set `material_index = 0` and flat shading on boolean results.

### Fast alternative to Blender: Forma (`npm i -g forma-3d`, MCP server `forma-3d-mcp`)
A pure-Rust modelling engine with boxes, cylinders, `text3d`, bevels, manifold booleans, `radial`/`array` patterns and a
built-in render, driven by a short pipe language (`forma spec` prints all of it).
- Measured here: a 90 mm base with standing text was built, rendered and exported in 0.05 s. Blender takes about 20 s
  for the same kind of job.
- Its 3MF has one object per part and NO paint_color. Export each part on its own and join them with
  `parts_to_3mf.py`.
- Watch out: `cyl` is centred on z (from -h/2 to +h/2), so `align_z0` or `move` it onto the bed.
- Use Forma for quick geometry. Use Blender for clipped stone patterns, text bent round a curve, and the final product
  render.
- Install it globally. `npx -y` fetches the package on every start, and the MCP server timed out at 30 s.

## 5. Mechanical parts (OpenSCAD, parametric)

- **Every dimension is a named parameter with its reason in a comment:**
  - Clock: shaft 7.9 mm, so the bore is 9.6 mm. Dial <= 4.8 mm, because a standard quartz movement takes no thicker
    dial. A high-torque movement for printed hands.
  - Display base for a figure: a locating recess = the figure's footprint + 0.6-0.8 mm clearance, 1.0-1.5 mm deep.
    The clearance leaves room for elephant's foot and glue.
  - A plaque that glues into a pocket: 0.35 mm clearance per side.
- **Measure the real hardware before printing a fit.** Hubs, shafts and magnets vary. Mark guessed numbers as
  unverified in the file.
- **No trademarks** (crests, wordmarks) on anything sold. Styling cues are fine.
- **Bases under figures:** pocket every foot that is within about 1.5 mm of the floor, cut from the figure standing as
  it is modelled. Do not add pads or posts under a part that floats higher (a kneeling toe). Say that it floats
  instead.

## 6. Image -> relief route

```sh
python scripts/image_to_3mf.py art.png -o keychain.3mf --width 60 --palette "#1A1A1A,#F5F5F5,#D62828" [--hole x,y,d]
```

- **Height field:** plate in the art's outline, each colour rising from its own edge with a circular-cap profile.
  That gives a moulded look, and narrow strokes stay lower than broad shapes. Flat back, closed walls, 0 open edges by
  construction.
- **Lessons built into the script (each one was a failure first):**
  - **Background = near the border colour AND connected to the image border.** A plain "is it white?" test punched a
    7 mm hole through a near-white handbag.
  - **Enclosed holes >= `--min-hole` mm2 stay open.** A blanket fill-holes closed the keyring hole.
  - **Anti-aliased edges:** a grey pixel between black and white snapped to RED (the nearest palette colour). That
    left red lines round every letter and the outline: 3.0 g of red and 48 min. Pixels far from every palette colour
    now take the nearest confident pixel's colour, giving 0.6 g and 26 min.
  - **Strokes under `--min-width` (0.45 mm) and islands under `--min-area` go to their neighbour colour.** They cannot
    print in their own filament.
  - **Close colours get confused.** Letter red and skin both pass "r - g > 55"; they separate on green (26 vs 153).
    Give `--palette` explicitly when two colours are close.
  - **Corner-only pixel contacts become non-manifold edges.** `depinch` opens them out.
  - **A keyring hole drawn inside the outline was FILLED** (the first peacock build): a white area enclosed by the
    art is part of the object unless it is big (`--min-hole`) AND really the background colour. Now it stays open.
  - **Ring wall:** art draws the loop round the hole ~1-2 mm; `--ring-wall 2` (default) grows the plate to 2 mm.
  - **Pixel-stair edges** made the walls look furry in renders: outline and colour-edge nodes are smoothed in XY (4
    gentle passes, top and back together, still 0 open edges).
  - **Transparent PNGs:** Pillow's resize turns fully transparent pixels BLACK, so a black plate vanished as
    "background". A PNG whose border is transparent now uses its alpha alone to find the background.
  - **A white part on a white background** (a white disc inside the art) was cut out as a hole. An enclosed light area
    is now a hole only when its colour is closer to the background than to every `--palette` colour.
- **Image-to-3D AI cannot rebuild art that is cut off** (a figure hidden behind lettering): it invents a lump.
  A relief built from the image is the right tool for flat merchandise art.

## 7. Check and slice (every file, every time)

1. `parts_to_3mf.py` / `image_to_3mf.py` print the size, open edges (must be 0), volumes and the colour share.
2. `top_view.py` (and `--front`): every letter is present, the right colour, and nothing bleeds.
3. Slice headless before calling it done, and read the G-code:
   - every filament is used, and each one only where expected;
   - check the time and grams;
   - check the colour-change layers (`M620 S<n>` on Bambu, `T<n>` elsewhere);
   - Bambu Studio users: its `warning_message` must be empty (it flags floating regions that Orca misses).
   - **Failed:** OrcaSlicer's CLI crashes on a bare 3MF with no printer settings. Give it a machine, process and
     filament (`--load-settings machine.json;process.json --load-filaments f.json;f.json;f.json`).
   - Use the person's own printer profile. Settings that worked for flat bases and plaques: 0.20 mm layers, 3 walls,
     10 % infill.
4. Report: path, W x D x H, filament count with hexes, open edges / bodies, time and grams, which checks ran, and
   plainly anything NOT checked (for example "not printed yet").

### Share it as a coloured GLB (for looking; print from the 3MF)

A 3MF opens only in a slicer. A **GLB** (glTF 2.0 binary) opens almost everywhere, in colour: web browsers
(drag into gltf-viewer.donmccurdy.com, or `<model-viewer>` on a shop page), Windows 3D Viewer, Android Scene Viewer
(AR on a phone), Blender, game engines, and the 3D preview on most marketplaces. Use it to show a customer or a friend
the object before printing, or to put a spinning preview on a listing.

```sh
python scripts/export_glb.py keychain.3mf keychain.glb              # any paint_color 3MF, from any route
python scripts/image_to_3mf.py art.png -o keychain.3mf --width 70 --glb keychain.glb    # or straight from a builder
python scripts/parts_to_3mf.py body.stl:#8C979D name.stl:#BB1E10 -o base.3mf --glb base.glb
```
- One material per filament (named `filament N #HEX`, matte plastic), so the colours are exactly the 3MF's.
- Real size: millimetres become glTF's metres, Z-up becomes Y-up, the model is centred and stands on the floor.
  Checked: Blender's own glTF importer brings both test files back at 69.5 x 22.8 x 4.2 mm and 90 x 90.8 x 24.5 mm,
  base at Z 0, materials intact.
- No normals are written: viewers shade it flat, which keeps edges crisp and the file small (the 282 k-triangle
  peacock keychain is 5.1 MB, the 42.6 k-triangle round base 0.8 MB).
- Needs only numpy. iPhone AR (Quick Look) wants USDZ: convert the GLB with Apple's Reality Converter or Blender.
- A GLB is not a print file: slicers ignore its colours. Always print from the 3MF.

## Files

| File | What it does |
|---|---|
| `scripts/parts_to_3mf.py` | STL per colour -> one paint_color 3MF (numpy only); per-part open edges + volumes |
| `scripts/text_to_3mf.py` | text -> keychain / name tag / sign, any font, 2-3 colours (pure Python) |
| `scripts/image_to_3mf.py` | image -> moulded multi-colour relief 3MF + top preview; `--glb`, `--stl-dir` (one STL per colour) |
| `scripts/blender_round_base.py` | round cobblestone base, standing name, side quote; STL per colour + render |
| `scripts/design_prompt.py` | writes the ChatGPT / image-AI prompt (object, text, theme, colours, size) with the print rules built in |
| `scripts/top_view.py` | straight-down (or front) view of a paint_color 3MF in its filament colours |
| `scripts/blender_render_3mf.py` | product-photo render of any paint_color 3MF (Cycles, studio sweep, filament colours) |
| `scripts/export_glb.py` | paint_color 3MF -> coloured GLB for browsers, phones/AR, Blender, shop previews (`--glb` on both builders does the same) |
| `tests/selftest.py` | 24 checks through every Python route; no network, no slicer; run after any change |
| `templates/pen_stand.scad` | hex pen cup + inlaid name, dividers; parts add up to the fused body (91270.8 mm3) |
| `templates/name_keychain.scad` | name keychain, auto-fit name, OpenSCAD 2021+ |
| `templates/inlay_plaque.scad` | pocket + plug plaque / sign / dial pattern, three colours |
