# qa_az calibration on the owner's past circles (2026-12-14)

Owner, 2026-12-14: "auto checker a-z so we get perfect colored in 1-2 try".

## Fixtures

The fixture list is `scripts/qa_az/fixtures.json`. Every fixture is a round the owner rejected (the npz he circled),
plus its circles and the next round (fixed, or accepted).

- The circle `at` points were checked against the npz surface: median 0.000 mm, max 0.77 mm.
- `couple_green_saree/circles_r1m.json` is NOT in the npz frame: use `color_r1n/check/cc_circles_*_part.json`.
- The rejected rounds of the family 70th were deleted; only r15 (accepted, printed) is left.

Totals: 106 circles on 19 rejected meshes, 14 fixed meshes and 7 accepted meshes (31 different npz files).

| figurine | rejected -> next rounds | circles | accepted rounds (false alarms) |
|---|---|---|---|
| couple gown + sherwani (cgs) | r5e->r5m, r5m->r5r, r5s->r5u, r5u->r6, r6->r7, r7->r8 (both parts) | 75 (`color_r8/circles_all.json`) | r8 groom, r8 bride |
| football dad + son (one piece, 2 people) | r1->hl7, t12->t13, t13->t14 | 16 (`circles.json`) | t14 |
| couple green saree | li (O1-O5), r1j->k3 | 10 | - |
| seated sweatshirt mala | r1c->r1d | 5 (derived from `d4_r1d.json`) | r1i |
| family 70th | - | 0 | r15 grandpa, dad, girl (printed) |

## How to run it

The job folders are only read, never written. The cache is `%TEMP%/qa_az_cal`, one JSON per mesh and check. The key
is the mesh plus `CAL_TAG` in `calibrate.py`: bump the tag, or delete the files, when a check changes.

```
cd scripts
python -m qa_az.calibrate --checks islands,thin,roughness,eyes,sawtooth,hidden,clay --sweep --report OUT.md
python -m qa_az.calibrate ... --cached-only      # re-score the cached findings, no new runs
```

## How it is scored

- **Caught:** a failing finding of any check lies within max(1.5 mm, the circle's radius) of the circle's 3D point.
- **Spot:** the failing findings of all checks that lie within 1 mm of each other.
  - Score = for each check, the severity of its worst finding in the spot; add these up; then multiply by
    (1 + 0.5 per extra check that agrees).
  - Severity already includes the check weight and the visibility (the share of the 24 x 3 orbit views that see it).
- **Spot rank:** where the circle's best spot ranks within its mesh. Top 5 = on the first page of `qa_report.html`.
- **False alarms:** failing findings or spots on an ACCEPTED round.

## Results (default thresholds, 7 render-free + render checks: islands, thin, roughness, eyes, sawtooth, hidden, clay)

| figurine | circles | caught (any rank) | spot in top 5 | top 20 | top 50 |
|---|---|---|---|---|---|
| couple gown + sherwani | 75 | 60 (80 %) | 8 | 29 | 43 |
| football dad + son | 16 | 12 (75 %) | 1 | 1 | 3 |
| couple green saree | 10 | 5 (50 %) | 1 | 4 | 5 |
| seated sweatshirt mala | 5 | 1 (20 %) | 0 | 0 | 1 |
| **all** | **106** | **78 (74 %)** | **10** | **34** | **52** |

False alarms (failing findings / spots on each part the owner ACCEPTED; top spot score):

| accepted round | failing findings | spots | top spot scores |
|---|---|---|---|
| cgs r8 groom | 355 | 194 | 32.1, 12.9, 8.1 |
| cgs r8 bride | 218 | 133 | 26.1, 11.5, 10.3 |
| football t14 | 505 | 380 | 18.5, 15.2, 9.3 |
| mala r1i | 186 | 151 | 5.8, 3.4, 3.3 |
| family 70th r15 grandpa | 245 | 173 | 4.5, 3.9, 3.3 |
| family 70th r15 dad | 167 | 132 | 2.6, 2.6, 2.6 |
| family 70th r15 girl | 198 | 127 | 13.9, 6.2, 6.0 |

Circles caught per check (a circle can count for several): roughness 61, islands 32, thin 31, clay 30, sawtooth 9,
hidden 8; eyes 0. Caught by ONE check only: roughness 10, clay 8, thin 3, islands 2, hidden 1.

Runtime per mesh for the 7 checks: median 60 s, max 138 s (football: two heads, so clay runs twice).

### What the sweep showed (`--sweep`; recall / circle spots in the top 20 / spots on the accepted parts)

| variant | recall | top 5 | top 20 | top 50 | spots on accepted parts (cgs g,b / fds / ssm / f70 x3) |
|---|---|---|---|---|---|
| default | 78/106 | 10 | 34 | 52 | 194,133 / 380 / 151 / 173,132,127 |
| speck >= 0.01 mm2 | 78 | 13 | 33 | 52 | 189,127 / 378 / 151 / 171,132,126 |
| roughness >= 0.05 mm | 74 | 11 | 28 | 50 | 171,89 / 271 / 129 / 160,123,117 |
| speck 0.01 + rough 0.05 + strand 0.05 + saw 0.02 | 65 | 10 | 28 | 48 | 94,56 / 180 / 61 / 66,45,53 |
| spots with >= 2 checks only | 53 | 10 | 31 | 45 | 53,30 / 47 / 20 / 28,13,23 |
| protect mask silences designed faces | 60 | 11 | 29 | 44 | 185,108 / 299 / 136 / 173,132,127 |
| no roughness | 68 | 9 | 29 | 48 | 158,78 / 252 / 119 / 152,114,113 |
| no clay | 70 | 8 | 26 | 41 | 189,123 / 343 / 139 / 172,131,118 |
| islands + clay only | 54 | 13 | 25 | 37 | 60,41 / 73 / 14 / 13,6,28 |

Decisions taken from it:
- Thresholds stay at the defaults. Every tightening loses circles; the owner circles small things.
- Ranking is by SPOTS. On the same findings, single-finding rank vs spot rank puts this many circles in the
  top 5 / 20 / 50: 6 / 19 / 41 vs 10 / 34 / 52.
- `protect_mode` defaults to "off". Silencing the designed-feature mask cost 18 circles: he circles lashes,
  brows and teeth, which ARE the designed features.
- Multi-person pieces get one head per person (npz `person`). This took the football from 6 to 12 caught. The boy
  wears sunglasses, so he has no eye pair; before this change clay and the close-ups only ran on the dad's head.
- The banner is NOT a gate yet. With the spot gate (`verdict.mode: "spots"`), no threshold separates the rounds:
  - T = 6: 16/19 rejected and 12/14 fixed rounds FAIL, but so do 4/7 accepted rounds.
  - T = 20: 12/19 rejected and 2/7 accepted FAIL.
  - Use it as a ranked review list: fix the top spots, re-run, and send when the top spots are only designed detail.

### What it does not catch (28 circles), by cause

- **Wrong colour in a whole region (semantic; 8).** The bangles and the bodice side were painted skin (r5.B4, B5, B6).
  Also: the forearm (r5.N5), the hem toe (r5.S7), skin on the gown flank (r7 bride-5), and the gold patch on the
  green-saree collar (O4, O5).
  - The wrong paint is part of a big, smooth region, so no edge or speck test can see it.
  - Whole-body clay_check also missed them (tested on r5e bride: nearest finding 3.8-7.9 mm away).
  - Needs: the art check (`--art`, built and selftested) with a registered art label image.
- **Feature shape against the design (13).**
  - Brows stop short of the sculpted tail or inner end: mala 1, 2, 3; green saree k3-5.
  - The moustache is thin or uneven: r8.G6, G6b, G6c, G6d; mala 5 (corner curl).
  - The sideburn should join the beard solidly: r8.G5, G5b, r5.N1.
  - The head and the bindi: k3-1.
  - The edges at all of these are clean, so they are not "defects".
  - Needs: the art check, or a sculpt-feature (clay ridge) length test.
- **Football r1 beard and teeth (4).** The dad's soul patch and goatee edges (L, R), and the boy's upper teeth. These
  are "follow the clay" complaints that clay_check did not flag. The per-head clay check (both heads) took the football
  from 6 to 12 of 16.
- **Other (3).** The cheek crease line (r5.G2), the cuff edge (r5.G7) and the forehead hairline on the green saree
  (O1). Nothing failed within 1.5 mm in that round.

## Per-mesh table (default)

| set | part | mesh role | circles | caught | findings kept | spots | runtime s |
|---|---|---|---|---|---|---|---|
| cgs r5.G/B on r5e | groom | rejected | 10 | 7 | 502 | 227 | 90 |
| cgs r5.G/B on r5e | bride | rejected | 6 | 4 | 401 | 181 | 81 |
| cgs r5.G/B on r5e | groom | fixed | 0 | - | 583 | 243 | 62 |
| cgs r5.G/B on r5e | bride | fixed | 0 | - | 396 | 188 | 57 |
| cgs r5.N on r5m | groom | rejected | 4 | 3 | 583 | 243 | 62 |
| cgs r5.N on r5m | bride | rejected | 2 | 1 | 396 | 188 | 57 |
| cgs r5.N on r5m | groom | fixed | 0 | - | 646 | 257 | 58 |
| cgs r5.N on r5m | bride | fixed | 0 | - | 388 | 185 | 55 |
| cgs r5.S on r5s | groom | rejected | 6 | 5 | 627 | 254 | 62 |
| cgs r5.S on r5s | bride | rejected | 1 | 1 | 388 | 185 | 57 |
| cgs r5.S on r5s | groom | fixed | 0 | - | 640 | 258 | 64 |
| cgs r5.S on r5s | bride | fixed | 0 | - | 392 | 184 | 56 |
| cgs r6 on r5u | groom | rejected | 7 | 7 | 640 | 258 | 64 |
| cgs r6 on r5u | bride | rejected | 7 | 7 | 392 | 184 | 56 |
| cgs r6 on r5u | groom | fixed | 0 | - | 545 | 252 | 66 |
| cgs r6 on r5u | bride | fixed | 0 | - | 335 | 179 | 54 |
| cgs r7 on r6 | groom | rejected | 4 | 4 | 545 | 252 | 66 |
| cgs r7 on r6 | bride | rejected | 8 | 7 | 335 | 179 | 54 |
| cgs r7 on r6 | groom | fixed | 0 | - | 356 | 193 | 60 |
| cgs r7 on r6 | bride | fixed | 0 | - | 226 | 138 | 56 |
| cgs r8 on r7 | groom | rejected | 11 | 5 | 356 | 193 | 60 |
| cgs r8 on r7 | bride | rejected | 9 | 9 | 226 | 138 | 56 |
| cgs r8 on r7 | groom | accepted | 0 | - | 355 | 194 | 60 |
| cgs r8 on r7 | bride | accepted | 0 | - | 218 | 133 | 54 |
| football r1 | all | rejected | 8 | 4 | 508 | 385 | 138 |
| football r1 | all | fixed | 0 | - | 526 | 384 | 134 |
| football t12 mouth | all | rejected | 1 | 1 | 507 | 386 | 131 |
| football t12 mouth | all | fixed | 0 | - | 504 | 383 | 125 |
| football t13 crown/gum | all | rejected | 7 | 7 | 504 | 383 | 125 |
| football t13 crown/gum | all | accepted | 0 | - | 505 | 380 | 125 |
| green saree li O1-O5 | groom | rejected | 4 | 1 | 178 | 140 | 34 |
| green saree li O1-O5 | bride | rejected | 1 | 1 | 231 | 151 | 30 |
| green saree r1k3 bride (derived centroids) | bride | rejected | 5 | 3 | 224 | 150 | 29 |
| green saree r1k3 bride (derived centroids) | bride | fixed | 0 | - | 223 | 151 | 29 |
| mala r1c (derived centroids) | all | rejected | 5 | 1 | 198 | 154 | 105 |
| mala r1c (derived centroids) | all | fixed | 0 | - | 191 | 150 | 108 |
| mala r1i accepted | all | accepted | 0 | - | 186 | 151 | 111 |
| family 70th r15 accepted (printed) | grandpa | accepted | 0 | - | 245 | 173 | 69 |
| family 70th r15 accepted (printed) | dad | accepted | 0 | - | 167 | 132 | 38 |

## Per-circle table (default)

| circle | set | caught | by checks | finding rank | spot rank |
|---|---|---|---|---|---|
| r5.G1 brow inner end | cgs r5.G/B on r5e groom | yes | clay,roughness | 36 | 12 |
| r5.G2 cheek crease line | cgs r5.G/B on r5e groom | NO |  | None | None |
| r5.G3 temple hairline | cgs r5.G/B on r5e groom | yes | hidden | 110 | 13 |
| r5.G4 ear/hair border | cgs r5.G/B on r5e groom | yes | hidden,islands,roughness,thin | 42 | 8 |
| r5.G5 jaw skin dot | cgs r5.G/B on r5e groom | yes | hidden,roughness,sawtooth,thin | 21 | 5 |
| r5.G6 collar | cgs r5.G/B on r5e groom | yes | roughness | 114 | 109 |
| r5.G6 neck | cgs r5.G/B on r5e groom | yes | clay,roughness,thin | 10 | 11 |
| r5.G7 cuff edge | cgs r5.G/B on r5e groom | NO |  | None | None |
| r5.G9 fingers | cgs r5.G/B on r5e groom | yes | roughness,thin | 193 | 70 |
| r5.B5 left bangles | cgs r5.G/B on r5e groom | NO |  | None | None |
| r5.B1 earring top | cgs r5.G/B on r5e bride | yes | islands,roughness | 170 | 52 |
| r5.B2 temple skin tongue | cgs r5.G/B on r5e bride | yes | islands,roughness,thin | 17 | 18 |
| r5.B1 eye-corner streak | cgs r5.G/B on r5e bride | yes | islands,roughness,sawtooth,thin | 15 | 20 |
| r5.B3 necklace pendant | cgs r5.G/B on r5e bride | yes | roughness | 294 | 72 |
| r5.B4 bodice side | cgs r5.G/B on r5e bride | NO |  | None | None |
| r5.B6 right bangles | cgs r5.G/B on r5e bride | NO |  | None | None |
| r5.N1 groom R cheek beard | cgs r5.N on r5m groom | NO |  | None | None |
| r5.N2 groom L jaw beard edge | cgs r5.N on r5m groom | yes | clay,islands,roughness | 5 | 6 |
| r5.N6 groom L thumb | cgs r5.N on r5m groom | yes | thin | 515 | 223 |
| r5.N7 trouser by L hand | cgs r5.N on r5m groom | yes | islands,roughness,thin | 37 | 38 |
| r5.N4 bride L hair gap | cgs r5.N on r5m bride | yes | clay,hidden,islands,roughness | 10 | 4 |
| r5.N5 bride R forearm | cgs r5.N on r5m bride | NO |  | None | None |
| r5.S1 groom R temple sliver | cgs r5.S on r5s groom | yes | clay,islands,roughness,thin | 23 | 5 |
| r5.S2 groom collar tip | cgs r5.S on r5s groom | yes | islands,roughness,thin | 85 | 38 |
| r5.S3 groom neck flap | cgs r5.S on r5s groom | yes | islands,thin | 428 | 38 |
| r5.S5 jacket flecks | cgs r5.S on r5s groom | yes | islands | 458 | 212 |
| r5.S6 watch rim | cgs r5.S on r5s groom | yes | islands,roughness,thin | 271 | 66 |
| r5.S7 hem toe | cgs r5.S on r5s groom | NO |  | None | None |
| r5.S4 bride L strap | cgs r5.S on r5s bride | yes | roughness,thin | 287 | 93 |
| r6.G1 groom R side of face by the ear | cgs r6 on r5u groom | yes | clay,islands,roughness,thin | 28 | 4 |
| r6.G2 groom L temple hairline | cgs r6 on r5u groom | yes | hidden,roughness,sawtooth | 13 | 12 |
| r6.G3 groom L cheek beard edge by the ear | cgs r6 on r5u groom | yes | islands,roughness | 76 | 70 |
| r6.G4 groom collar under the beard (his L) | cgs r6 on r5u groom | yes | islands,roughness,thin | 398 | 104 |
| r6.G5 clasped hands / groom R fingers | cgs r6 on r5u groom | yes | roughness,thin | 36 | 71 |
| r6.G6 jacket below the hands, by the buttons | cgs r6 on r5u groom | yes | roughness,thin | 139 | 85 |
| r6.G7 watch and L hand | cgs r6 on r5u groom | yes | islands,roughness,thin | 23 | 20 |
| r6.B1 bride R temple/cheek hair edge | cgs r6 on r5u bride | yes | islands,roughness | 11 | 27 |
| r6.B2 bride forehead hairline L | cgs r6 on r5u bride | yes | clay,islands,roughness | 6 | 8 |
| r6.B3 bride forehead hairline R / parting | cgs r6 on r5u bride | yes | roughness,sawtooth | 12 | 25 |
| r6.B4 bride L cheek / hair edge | cgs r6 on r5u bride | yes | clay,islands,roughness,sawtooth,thin | 19 | 1 |
| r6.B5 necklace left | cgs r6 on r5u bride | yes | clay,roughness,thin | 104 | 17 |
| r6.B6 necklace right / strap | cgs r6 on r5u bride | yes | roughness,thin | 118 | 29 |
| r6.G8 gown hem by the groom's shoe | cgs r6 on r5u bride | yes | islands | 245 | 128 |
| r7-r7groom-1 groom forehead hairline | cgs r7 on r6 groom | yes | islands,roughness | 35 | 43 |
| r7-r7groom-2 groom L cheek beard edge | cgs r7 on r6 groom | yes | islands,roughness,thin | 74 | 5 |
| r7-r7groom-2b groom L ear blot | cgs r7 on r6 groom | yes | islands,roughness,thin | 89 | 22 |
| r7-r7groom-3 groom R cheek beard edge | cgs r7 on r6 groom | yes | islands,roughness | 2 | 41 |
| r7-r7bride-1 bride L temple hairline | cgs r7 on r6 bride | yes | clay,roughness,sawtooth,thin | 31 | 2 |
| r7-r7bride-2 bride R lash inner end | cgs r7 on r6 bride | yes | islands,roughness | 173 | 16 |
| r7-r7bride-2b bride R eye inner corner dots | cgs r7 on r6 bride | yes | islands,roughness | 173 | 49 |
| r7-r7bride-3 bride R ear lock | cgs r7 on r6 bride | yes | clay,roughness | 39 | 17 |
| r7-r7bride-3b bride R ear lock tip | cgs r7 on r6 bride | yes | clay,islands,roughness | 39 | 17 |
| r7-r7bride-3c bride R earring wing | cgs r7 on r6 bride | yes | hidden,islands | 136 | 10 |
| r7-r7bride-4 bride L armhole seam | cgs r7 on r6 bride | yes | roughness | 260 | 141 |
| r7-r7bride-5 bride R gown flank | cgs r7 on r6 bride | NO |  | None | None |
| r8.G1 groom R brow tail | cgs r8 on r7 groom | yes | roughness | 21 | 47 |
| r8.G1b groom R brow tail edge | cgs r8 on r7 groom | yes | roughness | 21 | 47 |
| r8.G2 groom R upper lash inner | cgs r8 on r7 groom | yes | clay,hidden,islands,roughness,sawtooth,thin | 35 | 1 |
| r8.G3 groom L eye inner corner | cgs r8 on r7 groom | yes | clay,roughness | 32 | 19 |
| r8.G4 groom L ear front notch | cgs r8 on r7 groom | yes | thin | 103 | 90 |
| r8.G5 groom R sideburn rim | cgs r8 on r7 groom | NO |  | None | None |
| r8.G5b groom R sideburn edge | cgs r8 on r7 groom | NO |  | None | None |
| r8.G6 groom moustache thin spot | cgs r8 on r7 groom | NO |  | None | None |
| r8.G6b groom moustache lower edge | cgs r8 on r7 groom | NO |  | None | None |
| r8.G6c groom moustache upper edge | cgs r8 on r7 groom | NO |  | None | None |
| r8.G6d groom upper lip skin | cgs r8 on r7 groom | NO |  | None | None |
| r8.B1 bride R eye lower inner lid wall | cgs r8 on r7 bride | yes | roughness | 8 | 22 |
| r8.B2 bride L eye lower outer lid wall | cgs r8 on r7 bride | yes | islands,roughness | 4 | 16 |
| r8.B5 bride R mouth corner teeth end | cgs r8 on r7 bride | yes | clay,roughness | 33 | 19 |
| r8.B5b bride R mouth corner edge | cgs r8 on r7 bride | yes | clay,roughness | 33 | 19 |
| r8.B5c bride R mouth corner no black | cgs r8 on r7 bride | yes | clay,roughness | 33 | 19 |
| r8.B4 bride neckline V right arm | cgs r8 on r7 bride | yes | roughness,thin | 113 | 36 |
| r8.B4b bride neckline V gold off the band | cgs r8 on r7 bride | yes | roughness | 95 | 68 |
| r8.B3 bride cape wedge under the curl | cgs r8 on r7 bride | yes | roughness,thin | 10 | 7 |
| r8.B3b bride cape band edge | cgs r8 on r7 bride | yes | roughness | 121 | 83 |
| r1-dad-soulpatch | football r1 all | NO |  | None | None |
| r1-dad-lowerlip | football r1 all | yes | clay,hidden | 48 | 60 |
| r1b-dad-goatee-edge-L | football r1 all | NO |  | None | None |
| r1b-dad-goatee-edge-R | football r1 all | NO |  | None | None |
| r1b-boy-teeth-upper | football r1 all | NO |  | None | None |
| r1b-boy-teeth-lower | football r1 all | yes | clay | 46 | 58 |
| r1b-boy-mouth-inside | football r1 all | yes | clay | 95 | 88 |
| r1b-boy-fringe-edge | football r1 all | yes | islands,roughness,sawtooth | 19 | 5 |
| r1b-boy-mouth-inner-skin | football t12 mouth all | yes | thin | 468 | 368 |
| r1b-boy-crown-top-1 | football t13 crown/gum all | yes | clay | 58 | 65 |
| r1b-boy-crown-top-2 | football t13 crown/gum all | yes | clay | 66 | 71 |
| r1b-boy-crown-top-3 | football t13 crown/gum all | yes | clay | 66 | 71 |
| r1b-boy-crown-top-4 | football t13 crown/gum all | yes | clay,roughness | 242 | 202 |
| r1b-boy-gum-spill-5 | football t13 crown/gum all | yes | clay | 58 | 65 |
| r1b-boy-gum-spill-6 | football t13 crown/gum all | yes | clay,roughness | 155 | 22 |
| r1b-boy-gum-spill-7 | football t13 crown/gum all | yes | roughness | 155 | 22 |
| O1_forehead_hairline | green saree li O1-O5 groom | NO |  | None | None |
| O2_glasses_arm_by_hair | green saree li O1-O5 groom | yes | clay,roughness | 2 | 7 |
| O4_collar_gold_patch | green saree li O1-O5 groom | NO |  | None | None |
| O5_collar_gold_patch | green saree li O1-O5 groom | NO |  | None | None |
| O3_eyes_brows | green saree li O1-O5 bride | yes | clay,roughness,sawtooth,thin | 1 | 1 |
| k3-1 head+bindi | green saree r1k3 bride (derived centroids) bride | NO |  | None | None |
| k3-2 R eye inner corner | green saree r1k3 bride (derived centroids) bride | yes | roughness | 5 | 18 |
| k3-3 L brow tail | green saree r1k3 bride (derived centroids) bride | yes | clay | 21 | 36 |
| k3-4 nath | green saree r1k3 bride (derived centroids) bride | yes | islands,roughness,thin | 55 | 7 |
| k3-5 R brow tail | green saree r1k3 bride (derived centroids) bride | NO |  | None | None |
| 1 img-left brow OUTER tail | mala r1c (derived centroids) all | NO |  | None | None |
| 2 img-left brow INNER end | mala r1c (derived centroids) all | NO |  | None | None |
| 3 img-right brow INNER end | mala r1c (derived centroids) all | NO |  | None | None |
| 4 moustache img-left corner curl | mala r1c (derived centroids) all | yes | clay | 20 | 30 |
| 5 moustache img-right corner curl | mala r1c (derived centroids) all | NO |  | None | None |
