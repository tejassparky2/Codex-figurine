# porsche_clock.scad — the 911-tachometer wall clock

A 220 mm gauge dial in the style of a classic air-cooled rev counter, turned
into a 12-hour clock. Same idea as `figurine_base.scad`: exact geometry, not a
scan, so it goes straight from OpenSCAD to the slicer. Nothing here spends
credits and it never touches Stages 3–5.

Needs OpenSCAD. Verified against the build in `C:\Program Files\OpenSCAD`.

## Why this design

A tachometer is *already a circular gauge*, so it becomes a clock honestly
rather than as a novelty cutout — and it prints flat, no supports, no
overhangs. The Porsche cue is the styling: black dial, white gauge scale, the
red redline arc, and the index wedge at twelve the way a rev counter marks TDC.

**No crest and no wordmark.** Those are trademarks and you sell these. The
gauge styling is not. Add a badge yourself for a personal one-off if you like.

## The four parts

One STL per colour, all cut from the same booleans, so the plugs drop into the
dial's pockets exactly:

| `part`    | what it is | colour |
|-----------|------------|--------|
| `dial`    | the body, with a pocket under every coloured element, bezel, shaft bore, keyhole | black |
| `markers` | hour numerals, 60 minute ticks, centre ring | white |
| `redline` | the redline arc and the twelve index | red |
| `hands`   | hour, minute, second — laid flat, print separately | white/red |
| `all`     | the fused body for a single-colour print | — |
| `preview` | coloured mock-up on screen (default) |  |

Measured: dial 165,833.6 + markers 2,957.4 + redline 665.8 = **169,456.7 mm³**,
against the fused body's **169,456.7 mm³** — agreeing to **0.001 mm³**. No gap,
no overlap, no alignment step.

That equality is a real test, not decoration. The first build failed it by
112 mm³ because the redline band (r 93–99) crossed the minute ticks (r 91–96)
and the index crossed the twelve tick — two parts claiming the same volume, which
the slicer would have resolved arbitrarily. The redline is now cut back around
the markers, so the white graduations run *through* the red band, which is also
how a real tachometer scale reads.

**In Bambu Studio:** open `dial.stl` → right-click → *Add part ▸ Load* →
`markers.stl`, then `redline.stl` → assign a filament to each. As parts of one
object they stay registered.

## The movement

Sized for a **standard quartz movement**: shaft 7.9 mm (5/16"), so the bore is
**9.6 mm** (3/8" clearance). The dial is **4.0 mm** thick — deliberately under
the 4.8 mm (3/16") maximum dial thickness those movements accept. Do not raise
`thick` past 4.8 without buying a long-shaft movement.

`hands` are **parametric and unverified against your hardware** — `hub_hour`,
`hub_min` and `hub_sec` are guesses at 5.6 / 3.2 / 1.3 mm. Measure your
movement before printing them, or just buy metal hands. At 92 mm the minute
hand is 3.6", within standard torque, but a **high-torque** movement is the
safer call for printed hands, which are heavier than metal.

Keyhole hanger is a blind pocket 2.6 mm deep, leaving 1.4 mm of material — the
whole clock is about **78 g**.

## The badge — deliberately OFF

`badge = false`. There is a built-in side-profile outline in the file and **it
is not good enough to print**: five rewrites (point polygon, hulled circles,
single arc with a scooped bonnet) never made it read as a 911 rather than a
generic sports-car pictogram. Shipping it as a 911 would be a lie.

The hook is there for a real one:

```
badge_svg = "911.svg";
badge     = true;
```

An SVG outline gets scaled to `badge_len` and inlaid like every other coloured
element, into a pocket at six o'clock. That is the right way to do it — vector
art, not a shape hand-carved by guessing at coordinates.

## Export

```bash
OS="/c/Program Files/OpenSCAD/openscad.exe"
for p in dial markers redline hands all; do
  "$OS" -o out/$p.stl -D "part=\"$p\"" scad/porsche_clock.scad
done
```

Then check the volumes still add up before you print — it is the one test that
catches parts fighting over the same space.

## Parameters worth touching

`dia` 220 — fits the A1's 256 mm plate with 18 mm each side for a brim.
`redline_from` / `redline_to` 1 → 3 o'clock — where the band sits.
`flush_ring` — adds a 17 mm rear ring so the clock hangs flush instead of
standing off the wall on the movement box. Off by default; it is a lot of
plastic for a face nobody sees.
