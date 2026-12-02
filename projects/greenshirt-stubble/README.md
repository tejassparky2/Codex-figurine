# greenshirt-stubble — same client as `greenshirt`, stubble instead of full beard

Same photo as `projects/greenshirt` (`nobg/client.png` copied from there). That
job's approved `pixar4.png` printed the facial hair as a solid black goatee +
jaw. This job draws the client's real pattern: dense chin beard, light jaw
stubble, thin moustache — as flat, hard-edged shapes (EXP-064/065).

## Commands, in order

```
# pass 1 — pixar, medium, 2 variants, -e = facial-hair paragraph:
#   chin beard = one solid hair-coloured shape, photo outline, NOT a full beard;
#   jaw stubble + moustache = ONE flat muted grey-brown, crisp edge, no fade;
#   cheeks clean; explains that a printer cannot reproduce a fade.
python scripts/generate_render.py projects/greenshirt-stubble/nobg -o .../renders -s pixar -q medium -v 2 -e "<above>"

# pass 2 — proportion_fix, medium, -e = "ONE DELIBERATE CHANGE": stubble and
#   moustache become one flat uniform grey-brown with a hard edge, same outline.
python scripts/generate_render.py .../renders -o .../renders_fixed -s proportion_fix -q medium -e "<above>"

python scripts/make_review_pdf.py .../nobg .../renders_fixed -o .../review.pdf --source-dir .../input \
    --title "Pixar-Style Figurine Render - Stubble Version - Review"
```

## What pass 1 vs pass 2 did

Pass 1 with the explanation alone gave a solid chin beard on the first try, but
jaw stubble and moustache were still a soft textured fade — the exact thing that
quantises into blotches. The flat shape only appeared after pass 2's explicit
"one deliberate change" instruction. Worth folding into the prompt for stubble
jobs.

## Measured on renders_fixed (12x12 px patches)

| | v1 (shirt, cream trousers) | v2 (kurta) |
|---|---|---|
| stubble | `#84664A` / `#8E6F52`, std 2.5–7 | `#5B4635` / `#785A42`, std 2–6 |
| moustache | `#8C5F39` | `#64472F` |
| chin beard | `#211E18` | `#312922` |
| skin | `#F1B275` | `#DD9963` |

Low std = genuinely flat. v2's stubble is close to EXP-064's measured `#6B5344`.

## Deviations from the photo

- v1: cream trousers and brown loafers invented (photo is cropped at the waist);
  small grey wedge between moustache and chin beard.
- v2: shirt became a kurta with gold placket; moustache heavier than the photo.

## Round 2 — user: "it doesn't look like stubble"

The flat grey-brown patch read as paint, not hair (old PDF kept as
`review_flatpatch_rejected.pdf`). A grey stipple edit (`renders_stubble/
client_stubble_dense|light.png`) read as stubble but is dots over skin.

The user supplied a reference (clay/vinyl figurine, glasses, fur collar): stubble
there is a SOLID, matte, DARK BROWN tone with a fine short-hair texture, clean
cheek line, moustache joined to the beard, small soul patch. Edits off pristine
`renders_fixed/client_v1.png`, `edit_render.py -q medium`:

- `client_stubble_A_chin.png` — that style, chin slightly denser (barely visible)
- `client_stubble_B_even.png` — that style, even everywhere

Stubble measured `#574436`–`#7B5132` (mean ≈ `#664831`), within reach of
EXP-064's `#6B5344` mid-tone slot. Brown that reads as stubble is the answer;
grey reads as a smudge. New `review.pdf` = these two (A = Option 1, B = Option 2).

Slot plan for a 4-head U1: black (hair, brows) · skin · stubble brown (also the
loafers) · sage. Cream trousers and gold trim would be a 5th/6th — edit trousers
to black or split head/body.

## Approved: B (`approved/stubble.png` = `renders_stubble/client_stubble_B_even.png`)

### Stage 3 (Tripo, once)
```
python scripts/gen_textured_for_color.py projects/greenshirt-stubble/approved/stubble.png projects/greenshirt-stubble/models
```
Stubble baked into the texture as brown on both face charts (jaw dotted ~#A77347,
moustache solid #7A5537).

### Stage 4 — full mesh (EXP-066: a colour boundary crosses the face)
```
paint_exact.py ... --palette "#282623,#4E3829,#8C6143,#DC9B5C,#CAC4A4,#EAD3AE" \
    --height 120 -k 24 --exact --smooth 24 --black-chroma 8 --obj      -> s6.3mf
confine_slot_z.py --confine "#282623=40:120"   (black soles -> shoe brown)
confine_slot_z.py --confine "#4E3829=0:12"     (dark-brown hair/neck shadow out)
confine_slot_z.py --confine "#8C6143=64:120"   (stubble brown off hand/shirt shadow)
confine_slot_z.py --confine "#EAD3AE=0:36"     (cream trim specks off the shirt)
scratchpad merge_slots.py --merge "#4E3829=#8C6143"  (shoes + stubble = ONE filament)
   print palette "#262421,#6B4A32,#E0A065,#C9CCB0,#EFE0BE"
clean_regions.py --min-area 1.5 --protect "#262421"
scratchpad band_to_slot.py --move "#E0A065>#C9CCB0@37:57"   (gold piping -> shirt)
                           --move "#6B4A32>#E0A065@20:68"   (neck under jaw -> skin)
clean_regions.py --min-area 1.5 --protect "#262421"   -> p2/models/snapmaker_u1/stubble_5c.3mf
```
Two browns were painted separately on purpose: one brown slot either swallowed
the jaw stubble into skin or the shoes into black. Merging after painting keeps
both. No repair_3mf run (EXP-067): colour-only edits on Tripo geometry; measured
0 inconsistent edges, 0 open edges, signed volume +112,927 mm3.

### Delivered
`p2/models/snapmaker_u1/stubble_5c.3mf` (+ .obj/.mtl, `_views.png`).
56.51 x 56.92 x 120.00 mm, 1,495,704 faces, 1 body, verify_3mf passed
(non_manifold=99 warning, the dense-mesh discrepancy of EXP-052/066).

| slot | filament | region | area | Z |
|---|---|---|---|---|
| 1 | `#262421` black | hair, brows, pupils | 41.6% | 43.4–120 |
| 2 | `#6B4A32` dark brown | STUBBLE + shoes | 13.4% | 0–107 |
| 3 | `#E0A065` skin | face, neck, hands | 9.4% | |
| 4 | `#C9CCB0` sage | shirt, eye whites | 25.8% | |
| 5 | `#EFE0BE` cream | trousers | 9.7% | 6.6–36.3 |

5 colours on 4 toolheads: cream and black share ONE toolhead, swapped at
Z ≈ 40 mm (free band 36.3–43.4) with `insert_m600.py --z 40 --tool N`.

Deviations from art B: gold chain and gold piping dropped (a few skin-coloured
piping bits remain on collar/cuffs); eye whites print sage; sage shadow patches
at the top of the trousers. Not yet opened in Snapmaker Orca.
