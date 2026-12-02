# krishna rayaru — 5 filaments

Client supplied the flat art (with an explicit 5-colour legend) AND ran Tripo
themselves, so this job started at the paint stage. Textured GLB and geometry
3MF come from the same Tripo task, so there is no transfer and no alignment
error (EXP-058/061).

## Palette

The art carries its own legend, sampled straight off the swatches:

| filament | legend | region | area |
|---|---|---|---|
| `#DA0F15` | 2. RED | robe, veil | 41.96% |
| `#573217` | 4. BROWN | base, mala, brows | 31.91% |
| `#FEC57E` | 1. SKIN | face, chest, arms, feet | 12.95% |
| `#FCBB16` | 3. GOLD | Krishna idol, robe trim | 10.26% |
| `#F8F7F3` | 5. WHITE | hair, beard, tilak, **blank eyes** | 2.93% |

Closest pair is SKIN vs GOLD at **dE 36.4**, differing by 36 in b* alone — well
clear of the pushpa statue failure (EXP-049/051), where the two could not be
separated. The gold idol prints distinct from the hand holding it.

## Commands

```
# the legend swatches live in the art; blank them so they cannot pollute
#   -> input/art_nolegend.png   (legend masked at y 140-560, x >= 860)

python scripts/palette_from_input.py "input/art_nolegend.png" \
    --glb "models/krishna rayaru_textured.glb" -n 6 --from-model
#   n=5 merged SKIN into GOLD; n=7 produced a dead 0.25% slot. n=6 is the
#   ceiling, and its 6th slot is a 0.57% near-black (the mala).

python scripts/paint_exact.py "models/krishna rayaru_textured.glb" \
    --geometry "models/krishna rayaru_geometry.3mf" -o work/k5.3mf \
    --palette "#5D3619,#CF1710,#EDA613,#F3B770,#F8F3EA" \
    --height 120 -k 64 --obj --smooth 8 --exact

python scripts/recolor_slots.py work/k5.3mf -o work/k5_art.3mf \
    --map "#5D3619=#573217,#CF1710=#DA0F15,#EDA613=#FCBB16,#F3B770=#FEC57E,#F8F3EA=#F8F7F3"
python scripts/optimize_toolchanges.py work/k5_art.3mf -o work/k5_opt.3mf \
    --min-area 1.5 --keep-area 0 --despeckle 1.0
python scripts/clean_regions.py work/k5_opt.3mf -o work/k5_clean.3mf --min-area 2.0
python scripts/render_3mf.py ... ; python scripts/verify_3mf.py ...
```

## The near-black merge

`--from-model` at n=6 finds a 0.57% near-black slot: the mala, brows and eyes.
The legend has no black, and the art paints the mala BROWN, so it is merged in.
The merge is done **at paint time** by omitting the near-black from the assign
palette, so those faces gather to their nearest tone (brown). `recolor_slots.py`
cannot do this — it relabels slots, it does not merge them, and giving two slots
the same hex would ship six filament entries for five colours.

Same call as `blessing rayaru`: merge the near-black into the brown, not by
"smallest slot".

## NOT repaired, NOT decimated

769,734 faces, under Bambu's 1M warning — ships as generated (EXP-066).
Measured **0 inconsistent winding edges** and signed volume **+339,099 mm3**, so
`repair_3mf.py` was deliberately not run: a colour-only edit cannot change
winding, and repair is not idempotent (EXP-067). The 5 open edges / 1
non-manifold edge come from Tripo sub-nozzle slivers and are auto-repaired on
slicer import.

## Verified

98.42 x 98.05 x 120.00 mm, 769,734 faces, bodies=1, 5 filaments.
`render_3mf.py` and `verify_3mf.py` both run on the shipped files, 2/2 passed.
**NOT yet sliced.**

Before slicing, from this project's hard-won settings:
- `filament_max_volumetric_speed` = 12, not 25 (EXP-067)
- check the base sits FLAT: the blessing rayaru mesh came out of Tripo tilted
  1.03 deg and wasted two prints on a support carpet. Sink the model ~1 mm if
  layer 1 is support-dominated rather than model-dominated.

## Blank white eyes

Client asked for the eyes blank so they can colour the pupils themselves. The
two eyeballs were found as connected BROWN components above Z 75 with area
40-70 mm2 (they come out as an exact matched pair, 55.6 mm2 each) and moved to
the WHITE slot -- 111.2 mm2 total. **Eyebrows deliberately left brown.**

Identified by rendering the candidates in cyan first (`work/eye_check.3mf`)
rather than trusting the component numbers, which have misled twice on this
project.

## 5 filaments on 4 toolheads -- no clean solution

All five colours coexist from Z 70 to Z 110:

```
  Z  70- 80: 5  BROWN RED GOLD SKIN WHITE
  Z  80- 90: 5  BROWN RED GOLD SKIN WHITE
  Z  90-100: 5  BROWN RED GOLD SKIN WHITE
  Z 100-110: 5  BROWN RED GOLD SKIN WHITE
```

So unlike `blessing rayaru`, **no single M600 swap gives a clean print** -- the
colours genuinely overlap. Every option sacrifices something. The cheapest is a
toolhead carrying BROWN then swapping to WHITE at **Z 71.0** (white's first
appearance), costing **218 mm2**:

- the eyebrows print white  (~46 mm2) -- the visible cost
- the top of the mala prints white -- hidden under the beard and veil
- the idol's eye dots print white -- sub-millimetre

White brows on a white-haired, white-bearded figure read acceptably; see
`work/as_printed.3mf`, which is the model as it actually comes off the printer.

### Consequence for the pupils

After that swap there is **no dark filament above Z 71**: the toolheads carry
RED, SKIN, GOLD and WHITE. So the pupils **cannot be assigned a dark filament in
Bambu Studio** the way they were on `blessing rayaru` (where the swap was brown
-> BLACK, leaving black available up top). They have to be painted physically.

If slicer-assigned pupils are required instead, brown must keep its own toolhead
all the way up, and something else must give -- but every alternative swap is
far worse (SKIN -> WHITE costs 1,710 mm2 of the face; RED -> WHITE costs 5,686).

## NOT repaired, NOT decimated

769,734 faces, under Bambu's 1M warning — ships as generated (EXP-066).
Measured **0 inconsistent winding edges** and signed volume **+339,099 mm3**, so
`repair_3mf.py` was deliberately not run: a colour-only edit cannot change
winding, and repair is not idempotent (EXP-067). The 5 open edges / 1
non-manifold edge come from Tripo sub-nozzle slivers and are auto-repaired on
slicer import.

## Verified

98.42 x 98.05 x 120.00 mm, 769,734 faces, bodies=1, 5 filaments.
`render_3mf.py` and `verify_3mf.py` both run on the shipped files, 2/2 passed.
**NOT yet sliced.**

Before slicing, from this project's hard-won settings:
- `filament_max_volumetric_speed` = 12, not 25 (EXP-067)
- check the base sits FLAT: the blessing rayaru mesh came out of Tripo tilted
  1.03 deg and wasted two prints on a support carpet. Sink the model ~1 mm if
  layer 1 is support-dominated rather than model-dominated.

## 5 filaments on 4 toolheads

The U1 has four toolheads, so one colour must be obtained by a mid-print
filament change (`insert_m600.py --tool N`, see EXP-068).

Height bands overlap heavily, so only one pairing works: a toolhead carries
**BROWN, then swaps to WHITE**. White does not appear until Z 71.3, and the
swap is cheapest right there:

| swap height | brown printing white | white printing brown | total |
|---|---|---|---|
| **Z 71.0** | **329 mm2** | **0 mm2** | **329** |
| Z 81.0 | 167 mm2 | 423 mm2 | 590 |
| Z 101.0 | 0 mm2 | 822 mm2 | 822 |

Area was the wrong metric on `blessing rayaru`, so this was rendered before
being believed (`work/swap_preview.3mf`, cyan = would print white). The result:

- **the mala stays brown** — it tops out below the swap
- what turns white is the **eyes and eyebrows**, plus the idol's tiny eyes
- white eyebrows on a white-haired, white-bearded sage read as correct
- the eyes come out **blank white** — which is exactly the finish the client
  asked for on `blessing rayaru`, ready to paint pupils by hand in Bambu Studio

So the swap costs essentially nothing here and solves the eye problem for free.
Do NOT put the change at a layer boundary: M600 acts on the mounted tool, and
every layer runs four tools (EXP-068). Use `insert_m600.py --z 71.0 --tool N`
against the sliced G-code, where N is whichever toolhead carries brown.
