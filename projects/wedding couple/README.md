# wedding couple â€” STAGED, blocked on Tripo credit

Groom in maroon turban and shawl over a cream sherwani; bride in a royal-blue
saree with gold border and a jasmine garland. They are **physically joined** â€”
joined hands at waist height, and his lips to her forehead.

## Status — DELIVERED

Model supplied by the client as a Tripo GLB (no credit spent here; there is no
`_tasks.json` for it). 65.29 x 45.00 x 140.00 mm, one body.

Aspect check per EXP-069: model 2.14 against the art's 2.22 — Tripo read the
pose correctly, both figures intact, joined hands and the forehead kiss present.
The three unused reference views were checked against the render; the back is
plausible and carries the garland and shawl.

### Geometry came from the GLB (EXP-070)

Welded by position: **10 open edges, 7 non-manifold, 1 body, 100% of vertices**.
Four tiny boundary loops (3, 3, 5, 3 vertices) were closed by fanning each from
its own centroid — no existing vertex moves, so nothing is distorted. One
2-vertex sliver remains and is auto-repaired on import. `convert_model` was
never needed.

## Palette — ten tones to gather, six to print

At six slots, area-weighted clustering put **54.77% of the surface in one warm
slot**: cream sherwani, gold trim, skin and garland together. Skin and gold are
only ~dE 22 apart, so six tones cannot separate them.

Gathering therefore uses **ten** tones measured on the model, each routed to the
nearest of six filaments. Faces gather on the model's own baked tone; what
prints is the clean colour.

| filament | region | area |
|---|---|---|
| `#E7D5B8` cream | sherwani, churidar, blouse, garland | 27.93% |
| `#C2924A` gold | saree border, dupatta, trim, jewellery | 23.57% |
| `#6E1F18` maroon | turban, shawl, shoes | 22.99% |
| `#10326F` blue | saree | 17.42% |
| `#C08A5A` skin | faces, arms, hands | 5.85% |
| `#2B170E` hair | hair, beard | 2.24% |

## Two files, because six does not fit four toolheads

| file | filaments | cost |
|---|---|---|
| `wedding_couple_6col.3mf` | 6 | full fidelity; needs **two** swaps on the U1 |
| `wedding_couple_5col.3mf` | 5 | hair merged into maroon; **one** swap |

The 5-colour merge was chosen as the least damaging of the possible pairs. Hair
is only 2.24% and is the smallest slot; every other merge costs something
structural — cream+gold (51.5% combined) erases the gold trim that makes the
piece read as a wedding figurine, and skin cannot merge with anything without
turning a face into cloth.

**A bride/groom split would cost nothing at all.** They are two figures touching
at only two points, and each half needs exactly five: groom = maroon, cream,
gold, skin, hair; bride = blue, gold, cream, skin, hair. That is the
`figurine-split` job (Stage 6) and it carries the paint over face-by-face. It
produces two pieces to join at the hands and forehead. Say the word.

## Colour correction pass

The first paint had real defects, found by auditing every slot for connected
islands rather than by eye:

```
skin   3,081 islands -- 3,073 of them speckle, 319.6 mm2
hair   1,678 islands -- 1,673 speckle, 197.1 mm2
maroon 1,803 islands -- 1,797 speckle, 152.7 mm2
gold     255 islands --   246 speckle, 154.9 mm2
                          total speckle 879.5 mm2 (2.89% of surface)
```

Skin's largest coherent piece was only 566 mm2 -- far too small for two faces
and four hands. That is the warm-family confusion showing up as scatter.

**1. Despeckle.** `clean_regions.py --min-area 4.0` absorbed 6,902 islands
(25,761 faces). The threshold matters: skin and hair are the two smallest slots
and hold the faces, so anything higher starts eating features.

**2. Bleed on the bride's hair.** A reddish-brown band ran across her head.
Sampling the texture under it gave **#6B2F17 -- genuinely that colour in
Tripo's atlas**, bleed from the groom's maroon turban beside her, not a
quantisation slip. No palette change can fix a wrong texture.

`work/fix_bleed.py` fixes it on the right invariant: **an island's boundary**.
If one foreign colour owns more than 75% of an island's border and the island
is under 120 mm2, it is bleed and is given to that neighbour. The real turban
is never enclosed by hair, so it is untouched — whereas a cut plane or a
bounding box would have caught it, since the turban drapes over her head.
Reassigned 351.7 mm2 (1.16%), including gold specks sitting inside both faces.

Why not Blender: the colour source is a single 4096x4096 JPEG atlas, so this is
texture-space work either way. Driving a paint GUI through automation was tried
earlier in this project (Bambu Studio) and did not work; the boundary rule above
is deterministic and repeatable. Blender remains the right tool only for
hand-finishing by a person.

## Verified

`verify_3mf.py` **passed on both files** — 774,179 faces, bodies=1, 1 open edge,
7 non-manifold. `render_3mf.py` run, 5 views, compared against the approved art.
Boundary edges 34,706 -> 33,586 after smoothing, with skin and hair protected so
the two smallest slots could not be eroded.

**Not opened in a slicer.** Before slicing: `filament_max_volumetric_speed` = 12,
not 25 (EXP-067), and check layer 1 is model-dominated rather than
support-dominated.

## Heights

House convention is man 120 / woman 110 run separately — **it cannot apply
here**, since they are joined at the hands and forehead. One model at one scale:
140 mm overall for the groom including the turban, bride about 130.
