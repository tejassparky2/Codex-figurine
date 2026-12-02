# chanel baby — 4 filaments

Client photo: toddler girl in a black party dress, seated on a small armchair on
a branded party set. Full pipeline run, Stages 1–6.

## Palette

| filament | region | area |
|---|---|---|
| `#1A1A1A` black | dress, chest bow, head bow, socks, hair, eyes | 70.15% |
| `#E79D6B` skin | face, arms, legs | 22.69% |
| `#F2E7DE` cream | handbag, eye whites | 4.29% |
| `#E6B325` gold | headband, dress hem and waist trim, earrings | 2.86% |

**Four colours — fits the U1's four toolheads with no mid-print swap.** That is
rare on this project and worth noting: every rayaru job needed an M600.

Print colours were sampled from the approved art, not taken from the cluster
means, which come back shading-averaged and muddy (k-means offered `#FFDCA0`
for what is actually gold trim).

Gold was chosen against the skin rather than from the art: at the art's own
`#ECA33F` the gold/skin dE is **23.5**, inside the range that bled on the pushpa
statue (EXP-049/051). `#E6B325` measures **dE 38.4** and still reads as gold.

## The assign/print split

`palette_from_input --from-model` at 4 slots left a **61.7 L gap** between black
and skin — twice the ~30 threshold where ambient occlusion bleeds shadow into
the black slot. At 5 slots a hair-brown lands between them and the worst gap
falls to **19**.

So the model was clustered with **five** tones and printed with **four**: the
hair-brown is merged into black after assignment. That keeps the bleed
protection without spending a filament on it.

```
ASSIGN  #201C1A,#502D22,#AC663A,#CBA16B,#D1BBA5     (5 — clustering only)
PRINT   #1A1A1A,         #E79D6B,#E6B325,#F2E7DE    (4 — brown merged into black)
```

## Commands

```
python scripts/remove_bg.py "input" -o "nobg"
python scripts/generate_render.py "nobg" -o "renders" -s pixar -q medium -v 2 \
    -e "toddler girl seated on a small armchair, sleeveless black satin party dress, ..."
python scripts/generate_render.py "renders" -o "renders_fixed" -s proportion_fix -q medium
python scripts/make_review_pdf.py "nobg" "renders_fixed" -o review.pdf --source-dir input
#   -> client approved Option 2 -> approved/chanel baby.png

python scripts/gen_textured_for_color.py "approved/chanel baby.png" "models"

python scripts/paint_exact.py "models/chanel baby_textured.glb" \
    --geometry "models/chanel baby_geometry.3mf" -o work/c5.3mf \
    --palette "#201C1A,#502D22,#AC663A,#CBA16B,#D1BBA5" \
    --height 120 -k 64 --obj --smooth 8 --exact
#   merge #502D22 -> #201C1A, drop the empty slot          (inline script)
python scripts/clean_regions.py work/c4_merged.3mf -o work/c4_clean.3mf --min-area 3.0
python scripts/recolor_slots.py work/c4_clean.3mf -o work/c4_art.3mf \
    --map "#201C1A=#1A1A1A,#AC663A=#E79D6B,#CBA16B=#E6B325,#D1BBA5=#F2E7DE"
#   return gold face blotches to skin                      (inline script)
```

## Specular highlights on the face

The pixar render is glossy, so baked specular on the nose tip, upper lip and
chin quantised into the two lightest slots. Two passes were needed because they
are different sizes:

1. **`clean_regions --min-area 3.0`** absorbed 1,857 islands holding 109 mm².
   The threshold is set by the **eye whites at 5.0 and 5.4 mm²** — anything
   above 3 and below 5 would have started eating them.
2. Five gold patches of 3.5–12.2 mm² **survived that** and had to go
   individually, 37.3 mm² returned to skin.

`--open "#HEX=6"`, the documented fix for light rims, is **wrong on this model**:
gold legitimately holds the headband and the dress trim, which are genuinely
thin, and eroding by 6 would have destroyed them. Island area, not thinness, is
the discriminator here.

> **The axes are not the obvious ones.** On this mesh the left/right axis is
> **Y** and front/back is **X**, with the face toward +X and the front view at
> **90°**, not 180°. A first pass filtered on `|X| < 12` to find face blotches
> and flagged both **earrings** instead. Render the candidates in a marker
> colour and look before reassigning anything.

## NOT decimated

1,432,610 faces — **above Bambu's 1,000,000 warning**, so Bambu Studio will
offer to simplify the model on import. **Decline it.** Median edge is 0.194 mm
against a 0.4 mm nozzle, so the mesh is about twice as fine as anything the
printer can resolve, and decimating to the nozzle would allow ~337,000 faces.
That was left alone deliberately: per EXP-066 decimation costs colour-boundary
sharpness and buys nothing on the print. Say the word if the warning is a
nuisance and it can be decimated in one command.

## Verified

54.81 x 57.01 x 120.00 mm, 1,432,610 faces, bodies=1, 4 filaments.
`render_3mf.py` and `verify_3mf.py` both run on the shipped files, **2/2 passed**.
Independently measured: **0 open edges, 0 inconsistent winding edges, signed
volume +109,875 mm³**. 94 non-manifold edges are Tripo sub-nozzle slivers and
are auto-repaired on slicer import.

**NOT yet sliced.** Before slicing: `filament_max_volumetric_speed` = 12, not 25
(EXP-067), and check layer 1 is model-dominated rather than support-dominated —
the blessing rayaru mesh came out of Tripo tilted and wasted two prints.

## Deviations from the approved art

- **The pose was stood up.** The photo is seated on an armchair; the pixar prompt
  ends "standing upright, facing the camera", so the couch is gone. This is
  better for printing — a seated figure on a couch means support under every
  overhang — but it is a real difference from the photo.
- **The branded party set was dropped entirely** at background removal. Nothing
  trademarked reaches the model, which matters for a piece being sold.
- Lips print skin-coloured. There is no slot left for them at four colours, and
  spending one on lips would cost the gold trim.
