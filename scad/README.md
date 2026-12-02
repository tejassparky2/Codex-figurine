# scad/ — the name plinth

`figurine_base.scad` is the plinth the figurines stand on: a tapered, chamfered
block — wider at the bottom, front face leaning back, like the ones in the shop
photos — with one line of editable text across that face, laid out as

```
  ♥      অমিতা   ♪   যোগী      ♥
```

It is independent of the Tripo pipeline. Nothing here spends credits, and the
plate never goes through Stages 3–5 — it is exact geometry, not a scan, so it
goes straight from OpenSCAD to the slicer.

Needs OpenSCAD (`winget install OpenSCAD.OpenSCAD`). Verified against 2021.01.

## Edit the names

Open `figurine_base.scad` in OpenSCAD and press Window ▸ Customizer. Every
parameter is grouped and commented; change `name_left` / `name_right`, hit F5.
Editing the file directly is the safest route for a non-Latin name, because the
file is read as UTF-8.

From the command line:

```bash
python scad/export_base.py --left AMITA --right YOGI --out projects/yogi/base --png
```

`--help` lists every flag. Anything not passed keeps the `.scad` default. Each
run writes `plate_params.scad` next to the STLs — the exact parameters that
plate was cut with, re-renderable on its own.

## The three colours

The plate is black, the letters white, the ornaments red. A slicer cannot pull
three filaments out of one mesh, so the file emits one STL per colour:

| `part`      | what it is |
|-------------|------------|
| `base`      | the plate, with a pocket under every glyph |
| `text`      | the names and subtitle |
| `ornaments` | the hearts and the centre note |
| `all`       | all three fused — for a single-colour print |
| `preview`   | the coloured assembly on screen (default) |

They come from the same booleans, so the glyphs plug into the base's pockets
exactly — measured: base 48823.6 + text 221.2 + ornaments 78.6 mm³ equals the
fused body's 49123.5 mm³ to within rounding. No overlap, no gap, no alignment
step.

**In Bambu Studio:** open `base.stl` → right-click the object → *Add part ▸
Load* → add `text.stl`, then `ornaments.stl` → assign a filament to each part in
the object list. As parts of one object they stay registered.

**Or skip all that:** `--3mf` writes a Bambu project with the filaments already
on, so the file opens coloured and there is nothing to assign.

```bash
python scad/export_base.py --left Tejas --right Sparky --3mf --out projects/tejas/base
```

Colours come from `--colors plate,letters,ornaments` (default
`1A1A1A,F5F5F5,D62828`). The encoding is per-triangle `paint_color`, the same
one the rest of this repo ships — never `basematerials`, which shows no colour
in Bambu Studio. `verify_3mf.py` and `render_3mf.py` both run automatically
afterwards, and the export fails if either rejects the file.

Expect one warning from `verify_3mf.py`: `non_manifold=9387`, with
`open_edges=0` and `bodies=1`. That is the pocket walls meeting the plugs —
coincident faces, by construction. The alternative, letting the letters simply
overlap into a solid plate, was built and rendered: the shells interpenetrate,
`render_3mf.py` sorts the intersecting faces wrongly, and the plate comes out
striped white. A warning you can explain beats a render nobody can read.

**Nothing in OpenSCAD's own render is coloured** — F6 draws the whole model in
one yellow, always. F5 (Preview) shows the black/white/red mock-up, and even
that is only a mock-up: STL carries no colour at all. The colour lives in the
3MF above, or in the filament you assign per part in the slicer.

## Non-Latin names — Bengali, Devanagari, Tamil…

**Never pass a non-Latin name to OpenSCAD's `-D` on the command line.** OpenSCAD
reads its arguments through the machine's narrow codepage, so `অমিতা` arrives as
`?????` and is carved into the plate as five question marks — silently, exit code
0. This was reproduced, and it is why `export_base.py` writes the names into a
UTF-8 `plate_params.scad` and renders that instead of using `-D`.

Two routes for the names themselves, in order of preference:

1. **A font that has the script.** This machine has `Nirmala UI`, which covers
   the Indic scripts, and OpenSCAD shapes Bengali correctly with it — including
   the reordered ো matra (verified against the photo's `অমিতা ♪ যোগী`):

   ```bash
   python scad/export_base.py --names-file names.txt --font "Nirmala UI:style=Bold" --size 8 --grow 0.15 --height 18 --length 120 --png
   ```

   `names.txt` is UTF-8: line 1 left name, line 2 right name, line 3 subtitle.
   Always look at `front.png` before printing — shaping is the font's job, and a
   wrong conjunct is not something the geometry can catch.
2. **An SVG.** Set the line in Inkscape, select the text, `Path ▸ Object to
   Path`, save as Plain SVG, then `--svg names.svg`. The SVG replaces both
   names; the ornaments still come from the `.scad`. Use this for any script you
   cannot proofread yourself, or if the font route shapes it wrongly.

Indic strokes are far thinner than a Latin bold at the same size — use
`--grow 0.15` (`stroke_grow`), which fattens every letter edge without changing
font, and give them a taller plate: `अ`-style matras sit above and below the em
box that the Latin sizes are tuned for.

## The two gates

1. **In the .scad**, an `assert` refuses to render if the nominal text block is
   taller than the usable face. It fires at F5, before anything is exported:
   *"The artwork needs 13.6 mm of face but the front face only offers 11.6 mm."*
   Add a subtitle to a 14 mm plate and you will see it.
2. **In `export_base.py`**, a fit check measures the exported meshes. It refuses
   to sign off if any glyph crossed onto the chamfer or the corner radius, where
   the slicer would cut it off, or if a name has walked into an end ornament.
   The nominal check cannot see either — a Bengali matra reaches above the em
   box the font size describes, and nothing in the .scad knows how wide a name
   is. Output looks like:

   ```
   fit check (front face, x +-52.0, z 0.6..12.8):
     text.stl        x  -40.61.. 37.00  z    0.86.. 13.42   OVER: 0.62 mm past zmax
     ornaments.stl   x  -49.57.. 49.57  z    3.50.. 10.25   ok
     clearance       left   3.76 mm   right  -5.20 mm   COLLIDES with the name
   ```

   The clearance line is the gap between each name and the ornament at that end.
   Under 1.5 mm it says `tight`; below zero they overlap.

   `--allow-overhang` overrides it once you have looked at `front.png`.

## Centring the line

OpenSCAD 2021.01 has no `textmetrics()`, so nothing in the .scad can measure a
string. With two names the line is laid out by anchoring the left name right
and the right name left against the centre ornament — balanced around the
ornament without metrics, but sitting wherever the names' combined width puts
it. `ANANYA ♪ OM` lands at x −48.3…21.9: visibly left of centre.

**`export_base.py` centres every plate it exports, with no flag.** It renders the
letters once, measures the mesh and sets `text_h_offset` to the midpoint it
found. The clearance check afterwards is the proof — the two numbers come back
equal:

```
centred:  text_h_offset = 6.666 mm
  clearance       left   5.02 mm   right   5.02 mm   ok
```

`ANANYA ♪ OM`, the worst pair to lay out, goes from −44.1…30.8 to −37.4…37.4.
`--no-center` turns it off if you want `text_h_offset` respected exactly.

In the GUI there is no measuring, so `line_mode` decides how close you get:

| mode | centred live? | centre ornament |
|---|---|---|
| `balanced` (default) | each name centred in its own half — symmetric by construction, whatever the names | its own colour |
| `one_string` | exactly: names and `separator` are one `halign="center"` string (measured: +0.079 mm, the last glyph's side bearing) | prints in the letters' colour |
| `split` | no — names butt against the ornament, so the line lands where their widths put it | its own colour |

`split` has the tightest typography and is worth using when you are exporting
through `export_base.py` anyway, since the measuring pass fixes its one
weakness. `one_string`'s separator is set in `name_font`, so pick a character
that font has — DejaVu Sans Bold carries `& + - ♥ ♪ ★`.

By hand, `--shift` / `text_h_offset` slides the names and centre ornament
together; the end ornaments stay anchored to the plate. A single name with
`name_right = ""` is centred exactly in every mode.

## The taper

`taper` is how far the top is pulled in on each side: 2.5 mm by default, which
on a 14 mm plinth leans the front face back about 10°. The lettering is rotated
into that slope and offset to meet it at the height the line sits at, so it lies
flat on the face rather than floating off the bottom of it. `taper = 0` gives
the old straight slab.

A leaning face reads better on a shelf and prints better too — it is a shallow
overhang the printer supports itself, and the letters are no longer a vertical
wall of colour changes.

### About upgrading OpenSCAD

2021.01 *is* the current stable release — there is nothing newer to update to.
The development snapshots (2026.09.16 at the time of writing) add
`textmetrics()`, which would let the .scad centre a split line by itself, plus
the Manifold engine for much faster renders. Worth it if you are exporting all
day; not needed for centring, which the three routes above already cover on
2021.01.

## Ornaments and emoji

`end_ornament` (the two at the ends) and `centre_ornament` (between the names)
each take `heart`, `note`, `star`, `dot`, `glyph` or `none`. The first four are
drawn as geometry in this file, so they are smooth at any size and have no thin
strokes.

Past those four, the dropdown carries 51 named glyphs — pick by name, no pasting:

| | |
|---|---|
| **emoji** | `fire` `sparkles` `star_emoji` `glow_star` `heart_red` `two_hearts` `sparkle_heart` `ring` `music` `notes` `guitar` `cake` `balloon` `gift` `party` `crown` `paw` `dog` `cat` `blossom` `rose` `sun` `moon` `rainbow` `camera` `plane` `football` `cricket` `trophy` `grad_cap` `baby` `clover` `diya` `lotus` `elephant` `coffee` `book` `anchor` |
| **symbols** | `snowflake` `flower_sym` `infinity` `star_sym` `diamond` `spade` `club` `sun_sym` `cross` `peace` `yin_yang` `scissors` `om` |

Every one was rendered and confirmed to produce an outline. They live in the
`ORNAMENTS` table in the .scad — add a row there and the exporter picks it up
automatically, because `--end-ornament`'s valid values are parsed out of the
Customizer dropdown rather than duplicated in Python.

For anything not listed, `glyph` still carves whatever is in `ornament_glyph`
using `ornament_font`.

**Colour emoji carve as their monochrome layer** — a one-colour silhouette with
the interior detail lines, not the coloured picture. That silhouette is what
prints, and for most emoji it still reads. The file must stay UTF-8.

Two things to know:

- Emoji outlines are intricate: a flame is a 1.6 MB STL where a drawn heart is
  12 kB. Harmless, just slower.
- `end_size` is a **finished height in mm** for every kind, glyph included. It
  has to be resized explicitly, because an emoji's outline fills far more of its
  em box than a symbol font's does — at `size = 8` the raw fire glyph came out
  12.5 mm tall and ran onto the chamfer.

Emoji are wider than the drawn hearts, so they are the most likely thing to
crowd a long name. The clearance check below is what catches it.

## Printing notes

- `relief_height = 0.8` is four layers at 0.2 mm. Below ~0.4 mm the colour
  change is not reliably opaque.
- Keep letter strokes ≥ 0.8 mm (two line widths) or the slicer fills them with a
  single thin extrusion that looks broken. That means a **bold** font,
  `name_size` ≥ 6 mm, and `stroke_grow` for thin scripts.
- The note ornament's stem is deliberately fat for the same reason; if you shrink
  `centre_size` below ~5 mm, check it still prints as a solid line.
- `emboss = false` sinks the letters instead, and `text.stl` becomes an inlay
  flush with the face.
- `text_face = "top"` puts the line on the top face. Combined with
  `emboss = false` that is the cleanest print of the lot: the inlay is printed
  face-down against the build sheet.
- `mount_hole_d` drills peg holes in the top for locating the figurine. Leave it
  at 0 and glue unless the figurine has printed pegs.

## Verifying

`verify_3mf.py` is for the pipeline's own 3MFs and does not apply to an STL. For
the plate the checks are: the fit check above, `front.png` for the spelling and
the shaping, and then the slicer preview — step to a layer through the middle of
the letters and confirm each glyph is a filled region in the right filament, not
an outline.
