# Family 70th, round 14 (Fable): colours traced to the sculpt

Input: `color/whole/final_cut.npz` (round 13). Output: **`color_r14/final_r14.npz`** (`v, f, l, parent`),
6,686,774 faces (round 13: 6,343,184), every edge still shared by exactly two faces, each person only in the
colours they own. `protect_r14.npy` marks the designed faces (eyes, brows, teeth, frames) of that file.
Nothing in `color/`, `models/` or `renders/` was changed.

Rebuild: `bash color_r14/run_chain.sh` (about 6 minutes). Measurements: `bash color_r14/checks.sh`.

## What changed, in one paragraph

Round 13 took the face features from the texture and then smoothed them. Round 14 takes them from the sculpt. The
Tripo geometry has every feature sculpted crisply: eyeballs between lids, an iris and pupil ring, lash teeth, brows
and sideburns as raised plateaus, teeth recessed behind the lip edge, hair standing proud of the skin. Each feature
is measured on a height map in its own local frame, its outline is put on the sculpted edge, and the triangles are
cut along that outline (`cut.py`), so an edge is a clean curve and not a row of triangle teeth.

## Method per feature

| Feature | How it is traced | Script |
|---|---|---|
| Eye opening | A sphere is fitted to each eyeball. The opening is the part of the surface within 0.2 mm of the sphere. The left and right outlines are mirrored and averaged, so both eyes are the same shape and size. | `eyemap.py`, `eye_trace.py`, `s1_eyes.py` |
| Iris | A black disc centred on the sculpted pupil ring. Its radius is half the opening height, the same on both eyes. | `pupil_fit.py`, `s1_eyes.py` |
| Catchlight | A white dot, upper right, 0.30 x the iris radius (0.60 to 0.87 mm radius). | `s1_eyes.py` |
| Lashes | One even band along the upper lid (1.0 mm adults, 0.85 mm children, tapered to the corners) plus the sculpted lash teeth that grow out of it. Everything else within 2.8 mm of the opening is skin. | `s1_eyes.py` |
| Brows | The raised plateau above a membrane stretched over the skin round it; outline snapped to the crease at its foot (watershed). Left and right are checked against each other. | `brow_trace.py`, `s2_brows.py` |
| Teeth | The band between the lower lip line and the height step under the upper lip (watershed on the step strength). Lips are skin. | `mouth_trace.py`, `s3_teeth.py` |
| Hair, sideburns, moustache, headband | Min-cut in a 3 mm band round the old edge: the cut costs its length in mm and is cheap in a concave crease, so it settles on the foot of the hair. Then cut smooth. New islands and slivers under 0.4 mm are undone. | `snap.py`, `s4_hair.py` |
| Skin against clothes | The same cut for hands, fingers, sleeve openings, necklines, hems. | `s5_skin.py` |
| Glasses frames | The frame is taken as one connected object and its outline re-cut. | `frames.py`, `s6_finish.py` |
| Grandpa's sideburns | Traced like the brows, then filled up to the hair behind the glasses arm. | `s7_local.py` |

## Round-14 circles

Before/after of every circle: `report/circles_r14_before_after.jpg` (one file each: `report/circle_<id>.jpg`).

| Circle | What was wrong | What round 14 does |
|---|---|---|
| r14-gp-1 | Lash streaks at the lens corner, a skin notch in the frame corner | Eye redrawn from the sculpt; the frame corner is closed; lashes are one band plus black lash teeth |
| r14-gp-2 | Hand in the pocket: ragged black/skin/blue | Skin, sleeve and trouser edges sit on the contact creases |
| r14-dad-1 | Sliver on the temple; sideburn cut off by a height rule | The whole sculpted sideburn is black again, with its outline on the sculpted edge; no sliver toward the eye |
| r14-dad-2 | Teeth white on the upper lip | White ends at the lip edge (teeth 11.0 x 1.45 mm) |
| r14-girl-1 | Ragged lock; the right brow was painted flat on the forehead ABOVE the sculpted brow | The brow is on the sculpted brow; the lock edge is on the strand edges; both eyes are the same size |
| r14-girl-2 | Skin-coloured teeth on the hair by the elbow | Black. These faces sit on the girl's hair but carry grandma's person id (see "Not done, and things to know") |
| r14-girl-3 | Thumb partly pink, spiky skin patch | Skin/pink edge on the thumb's contact crease |
| r14-boy-1 | Ragged fringe | Fringe edge on the strand edge |
| r14-boy-2 | Eye inside the lens | Eye redrawn; frame untouched |
| r14-boy-3 | White spikes on mom's fingers | Fingers skin, shirt white, edge on the contact crease |
| r14-mom-1 | Brow ends | Right brow traced whole (9.35 mm); the left brow runs under the hair lock, as sculpted |
| r14-mom-2 | Teeth on the lips | White ends at the lip edge (teeth 8.9 x 1.48 mm) |
| r14-mom-3 | Hair tip on shoulder and strap | Hair, skin and strap edges on their creases |

## Left / right symmetry (mm)

Eyes are the same on both sides by construction. "Shift" is the largest distance the shared outline moves from the
sculpted lid edge.

| Person | Opening R (w x h) | Opening L (w x h) | Area R / L (mm2) | Iris r | Dot r | Lash band | Shift |
|---|---|---|---|---|---|---|---|
| grandpa | 7.75 x 5.28 | 7.75 x 5.28 | 31.17 / 31.19 | 2.64 | 0.79 | 1.00 | 0.14 |
| grandma | 7.08 x 4.78 | 7.10 x 4.78 | 24.76 / 24.76 | 2.39 | 0.72 | 1.00 | 0.17 |
| dad | 7.83 x 5.78 | 7.83 x 5.78 | 33.29 / 33.29 | 2.89 | 0.87 | 1.00 | 0.14 |
| mom | 7.15 x 5.22 | 7.17 x 5.25 | 27.41 / 27.41 | 2.62 | 0.79 | 1.00 | 0.11 |
| girl | 5.75 x 4.20 | 5.75 x 4.20 | 18.22 / 18.24 | 2.10 | 0.63 | 0.85 | 0.08 |
| boy | 5.70 x 4.00 | 5.67 x 3.98 | 16.62 / 16.62 | 1.99 | 0.60 | 0.85 | 0.08 |

Brows follow each sculpted brow, so they are as alike as the sculpt is. They are NOT forced identical: a brow painted
off its plateau shows as a skin rim or a black spill, which is what round 13 had.

| Person | Brow R length x thickness (area mm2) | Brow L | Largest outline difference, mirrored |
|---|---|---|---|
| grandpa | 11.03 x 2.85 (26.9) | 11.05 x 2.70 (25.4) | 0.28 |
| grandma | 9.18 x 2.38 (16.6) | 9.03 x 2.56 (17.2) | 0.33 |
| dad | 11.00 x 2.86 (26.8) | 11.40 x 3.12 (27.8) | 0.26 |
| mom | 9.35 x 2.16 (16.5) | 6.45 x 2.30 (11.1) | 3.38 (the left brow goes under the hair lock) |
| girl | 7.45 x 1.76 (10.6) | 6.90 x 1.55 (9.0) | 0.43 |
| boy | 6.97 x 1.94 (11.4) | 7.22 x 2.05 (12.4) | 0.28 |

Round 13 brow paint, for comparison (area mm2, R / L): grandma 16.5 / 13.8, girl 5.8 / 6.7, mom 13.5 / none separate.

## Pictures

- Heads, front and +-40 degrees, 1200 px per view: `report/head_<name>.jpg` (round 13 front: `report/head_<name>_r13.jpg`).
- All twelve eyes: `report/eyes_r14.jpg`.
- Turnaround of each person alone, 8 yaw angles plus a high (+40) and a low (-35) view, body and head:
  `report/turnaround/<name>_body.jpg`, `report/turnaround/<name>_head.jpg` (Opus's `color/tools_ac/turnaround.py`).
- Older fixtures that now fail the automatic check, before/after: `report/fixtures_newly_failing.jpg`.

## Numbers, round 13 -> round 14

| Measure | Round 13 | Round 14 |
|---|---|---|
| leak_score: small islands on faces | 7 (3.28 mm2) | 1 (1.36 mm2; a shirt button inside grandpa's window) |
| leak_score: small islands, whole body | 479 (12.75 mm2) | 2 (2.60 mm2: that button and a 1.24 mm2 white piece on mom's back) |
| leak_score: raggedness | 38.5 | 23.0 |
| leak_score: colours a person does not own | 0 | 0 |
| autocheck findings, six views | 1128 | 686 |
| circles.py fixtures passing (127, with my round-14 expectations) | 59 | 51 |

**The fixture count went down, and that needs explaining.** 18 fixtures newly pass and 26 newly fail
(`checks/fixture_diff.txt`). I looked at all 26 before/after (`report/fixtures_newly_failing.jpg`):

- 15 fail with "expected colour not present". The fixture expects a skin/white or skin/black edge inside the circle.
  The colour is no longer there because the leak is gone: white is off the lips (11 fixtures), and dad's brows now fill
  their plateau to the edge (4 fixtures).
- 9 fail on "ragged" with an rms of 0.00 to 0.03 mm. The edge now follows the sculpted crease, which is not a straight
  line; the check counts wiggle and fragments.
- 2 fail on 0.25 and 0.34 mm2 of "other colours": the black lash teeth at grandpa's lens corner.

I did not change the old expectations to make the number look better. Of the 13 round-14 fixtures, 2 pass; 11 fail on
the same "ragged" measure (rms 0.010 to 0.043 mm) or because a colour left the circle.

## Other angles (coordinator's list)

- Dad's sideburns: the sculpted sideburn in front of each ear is black again, outline on the sculpt.
- Dad's "black patch under the chin": his chin and neck are skin. The patch in the low view is the girl's hair where her
  head touches his chest (a contact face under his person id). It is now skin/white on his side.
- Lash spikes at the outer eye corners: no white left; the teeth are black and joined to the lash band.
- Girl: the white flecks in the hair at the back are gone; headband edges are clean.
- Grandma and grandpa: no silver on the neck in the low views; grandpa's two sideburns are whole.
- Nape hairlines, ears, sleeve openings and hems went through the hair and skin passes. I looked at every turnaround
  sheet at 640 px per view, not at every edge close up.

## Not done, and things to know

- **Contact patches between people were not redesigned.** They still show a neighbour's colour on parts (grandma's left
  cuff area, mom's chest where the boy's head touches, dad's front where the girl touches).
- **Person map:** the girl's forearm below her sleeve and some of her hair strands beside it carry grandma's
  person id. 475 such faces are now black (they are the girl's hair). Their parent ids are in
  `person_fix_grandma_to_girl_parents.npy`. Unless they move to the girl, grandma's part gets a small black patch there.
  Grandma already owns black (frames), so no new colour, but her pause plan may change.
- Lash teeth are about 0.3 mm wide, below a 0.4 mm nozzle line. The 1.0 / 0.85 mm band is the printable part.
- The iris is a flat circle in each eye's own plane; the sculpted iris ring is a little smaller (about 2.2 to 2.6 mm
  radius on the adults).
- Grandpa's left sideburn has one small step in its outline under the glasses arm.
- Mouth corners seen from below show a small white point where the tooth row ends under the lip.
- 26 faces have an area under 1e-10 mm2 (cut slivers); round 13's count was not measured.
- Not run: `build_parts`, export, `verify_3mf`, `print_gate`, the Cycles render, any slicer. Not printed.
