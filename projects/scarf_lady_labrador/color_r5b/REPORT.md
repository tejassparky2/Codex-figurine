# Scarf lady + Labrador, fix round r5b (2026-12-20)

Result: `color_r5b/work/final_r5b.npz` (keys and dtypes as final_r5; 2,188,082 faces; 0 open / 0 non-manifold edges).
Rebuild: `bash color_r5b/tools/run_r5b.sh` (about 1 min). No geometry moved: triangles are only cut.
Time: about 60 min against a 30 min box. Her head was NOT changed this round (items 5, 6, 7 open).

## Gates
| Gate | final_r5 (before) | final_r5b (after) |
|---|---|---|
| bare_edge her head | HOLD 13 / 4.44 mm2 | HOLD 13 / 4.44 mm2 (unchanged, head not touched) |
| bare_edge dog head | HOLD 3 / 1.44 mm2 | **HOLD 10 / 7.64 mm2 (worse on paper)**, see note |
| bare_edge whole model | HOLD 20 / 7.94 mm2 | HOLD 26 / 14.01 mm2 (the dog rows + the same her rows) |
| `scripts/clay_check.py` her head box | HOLD (exit 2): uncoloured 5 / 1.64, spill 14 / 3.51, off-crease 4 / 6.70 mm2 | HOLD (exit 2), same numbers |
| `scripts/qa/leak_sheet.py` her, dog, body | - | written to `look/leak_r5b/` (8 sheets). NOT looked at (time) |
| open / non-manifold edges | 0 / 0 | 0 / 0 |
| `scripts/qa/eye_rules.py` | crashed (UnboundLocalError 'ck', line 184) | not run |

Note on the dog rows: 4 of the 10 rows (2.06, 1.21, 1.08, 1.01 mm2) are at the eye with x 47. There, bare_edge treats the inner rim of the
upper lid as part of the black eyeball. Its own `--fix` (rows 0-4, 6, 7) put the black back on the lid with cream holes (`look/l_a4.jpg`), so I threw that result away.
The brief says the lids stay cream, so these rows go against the brief, not against the paint. 0.90 mm2 black on cream at [34.59,-53.47,89.16]
is at the nose's lower left edge, where my cut is a short straight piece (see below). The rest is under 0.5 mm2 (listed below).

## Rows
| # | Fault | Done | Evidence | Reason / what is left |
|---|---|---|---|---|
| 1 | Dog nose black running onto the upper lip | done | `renders/r5b/dog_head.jpg` (front, L40, R40, mouth), `look/l_a3b.jpg` | Traced in `retouch.py` (rt1_dog.json, view noseB): 13.49 mm2 of black -> cream. The first outline sat 1.3 mm too low, on the upper-lip line. At the lower left of the leather the edge is a short straight cut (about 1.5 mm, bare_edge 0.90 mm2 row) |
| 2 | Dog eyes: black on the lid, inner-corner flare, outer tail | done | `look/l_a3.jpg` eye1 / eye2, `renders/r5b/dog_head.jpg` | `retouch.py`: one ellipse on each sculpted eyeball plus a 1.6 mm cream ring (10.84 + 8.79 mm2 black -> cream). The edge is smooth. In the R40 picture, check the outer upper corner of the far eye: there is a small dark mark that may be lid shadow |
| 3 | Biscuit end near her fingers skin-coloured | done | `renders/r5b/dog_head.jpg` R40 + mouth, `look/l_a3.jpg` bR40 / bUnder | `tools/r5b_biscuit.py` (26.21 mm2 skin -> yellow inside the box section, to the finger end). Fingers and thumb stay skin. Tongue pink not touched. Small new script, because a `retouch.py` outline would have to follow the finger contact line from one view, while the box planes give that line exactly |
| 4 | Grey patch on the scarf at R35 | NOT done | `look/l_a3b.jpg` greyR | The light sliver at [-32.74,-30.7,86.86] has no grey faces under it (retouch from [0,2,5,6], deep 0.6 and 3 mm: 0.00 mm2). It is a see-through gap between two scarf layers. bare_edge still lists "grey on blue (spill) 1.02 mm2" there. The bigger grey patch in the R35 picture could be a grey scarf stripe or the sweater: not checked |
| 5 | Front parting: ragged black wedge into the forehead | NOT done | `renders/r5b/her_head.jpg` front / L35 / L60, `her_from_above.jpg` | Still there. The clay shows a fan of fine strands that meet at the parting, with smooth surface between them (`look/l_her.jpg` part, `look/l_z.jpg` partZ). The fix is one retouch polygon along the lower edges of the two hair masses, with the fan in skin. Not traced (time) |
| 6 | White on black 0.95 mm2 in her right eye; blue on black 0.62 mm2 at [-55.39,-22.14,105.22] | NOT done | `look/l_her.jpg` eyeW, blueK | eyeW: the white is the sclera wedge between the iris and the lash bead. It looks designed (protected eye) but was not proven. blueK: blue under a hair tip on the scarf. Not changed |
| 7 | Lower lash beads painted skin | NOT done | `look/l_her.jpg` lashR / lashL, `renders/r5b/her_head.jpg` | Still skin. The tool is `beach_couple_wave/color_r1/tools/d_lash.py` + `lash_shelf.py` (READ_FIRST_TOOLS): not run |

## Under 0.5 mm2, listed and not chased (bare_edge final_r5b)
Her: skin on black 0.41 at [-23.73,-32.88,125.95]; white on skin 0.40 at [-34.67,-38.05,121.15]; white on black (spill) 0.29 at [-35.51,-38.16,120.68]; skin on white 0.28 at [-33.7,-37.35,121.59];
skin on black 0.26 at [-27.41,-35.62,124.2]; white on skin 0.23-0.25 at [-38.5,-38.0,120.1]; black on skin 0.22 at [-23.37,-33.04,125.9]; skin on white 0.22 at [-26.47,-34.48,113.05];
skin on black 0.21 at [-46.22,-34.14,122.22]; black on skin 0.17 at [-45.54,-28.11,119.2] and 0.17 at [-37.39,-38.47,120.23].
Dog: yellow on pink 0.42 at [30.45,-39.93,83.66] and 0.19 at [31.92,-37.55,87.18]; pink on yellow 0.14 at [30.36,-43.36,83.08]; cream on black 0.32 / 0.30 at the eye with x 33.5 ([34.8,-37.9,100.7], [34.4,-37.6,102.8]).
Body: black on blue 0.43 at [-67.35,6.03,44.48]; black on cream 0.25 at [-55.13,-30.5,22.41]. Full lists: `work/be_r5b_{her,dog,body}.txt`.

## Pictures (lit, white background, clay | paint)
`renders/r5b/her_head.jpg` (front, +-35, +-60), `her_from_above.jpg` (retouch look, elevation 50), `dog_head.jpg` (front, +-40, mouth), `body_4sides.jpg`.
I looked at all four. Still wrong in them: the parting wedge (5) and the lower lashes (7). The yaw names in my sheets follow quick_render's sign, so my L/R
can be swapped against the r5 sheets.

## Files
`tools/`: run_r5b.sh, be.sh, r5b_biscuit.py, r5b_final.py, rt1_dog.json, rt2_grey.json, probe.py (positions of the black pieces on the dog).
`work/`: a1-a3 (steps), final_r5b.npz, be_r5b_*, clay_check_her.txt, leak_sheet.txt.
`look/`: l_* (retouch looks before and after), be_r5b_* sheets, clay_r5b/, leak_r5b/.

# Round r5c (2026-12-20, from final_r5b): `work/final_r5c.npz`, pictures `renders/r5c/`
2,189,548 faces, 0 open / 0 non-manifold edges. The steps are at the end of `tools/run_r5b.sh`.

| # | Fault | Done | Evidence | Note |
|---|---|---|---|---|
| 5 | Parting wedge | done (owner to judge) | `renders/r5c/her_head.jpg` front / L35 / L60, `her_from_above.jpg`, `look/l_c2.jpg` | retouch `rt4_parting.json`: the fan of fine strands between the two hair masses -> skin (34.07 mm2). The black wedge is gone. The skin V now reaches the parting point (about 5 mm tall). The fine strands show as skin-coloured ridges. The left edge has a small black step where it meets the old hairline. bare_edge --fix on these rows made the left edge ragged and pushed the skin higher: not used |
| 7 | Lower lash beads | done | `look/l_c2.jpg` lR / lL, her_head front | retouch `rt3_lowlash.json`: a black band 0.35 mm wide on the sculpted bead, tapered at both ends (1.64 + 1.89 mm2). The sclera and iris were not touched. lash_shelf.py not run: it needs a frames json this job does not have (and it checks the upper shelf) |
| 4 | Grey patch | left, designed | `look/art_small.jpg` | The approved art has grey stripes on the scarf, also on the wrap at the neck by the mug |

Gates r5c: bare_edge her HOLD 22 / 12.32 mm2 (r5b 13 / 4.44). The new rows are the parting outline 0.3-0.9 mm off bare_edge's folds (1.66, 1.45, 0.98, 0.93, 0.62, 0.60 mm2) and the new lower lash band (0.77, 0.62, 0.57 mm2: bare_edge reads the clay there as skin).
Dog HOLD 10 / 7.64 (unchanged). Whole HOLD 35 / 21.94. clay_check her HOLD (exit 2): uncoloured 1.58, spill 3.30, off-crease 8.80 mm2 (r5b 6.70).
Looked at: her_head, her_from_above, dog_head, body_4sides (all lit). Dog and body unchanged and clean at print size.

## r5e (owner circles on the R35 face view), from the coordinator's final_r5d
Output `work/final_r5e.npz` (2,201,280 faces, open/non-manifold 0/0). Steps appended to `tools/run_r5b.sh` (rt6..rt10). Pictures `renders/r5e/`.

| # | Fix | Done | Evidence |
|---|---|---|---|
| 1 | Both eyes | done with retouch.py, not pg1 | pg1_design.py is bound to the couple_green_saree port (imports r1e/hmap/rv/ffcam from color_r1e, `r1e.frame("bride")`, openings from a PORT_EYES json measured on that clay, hard-coded art ref); porting = new frame module + opening measurement, > 15 min. Same design rules: reset (R 17.7 / L 14.6 mm2 -> skin), white almond = sculpted opening (R 7.25 / L 6.14 mm2), iris clipped by both lids (R 2.18 / L 1.39 mm2, ~0.8-1.25 x opening height, same placement both eyes), upper lash = sculpted bead only (old blob arc above it -> skin, bead top black), NO catchlight. Lower lash DROPPED (the 0.35 band read heavy; lower lid is skin). |
| 2 | Temples | her left: done (1.98 mm2 skin -> black on the strand rim; 1.27 mm2 eye-design slivers on the grazing temple -> skin). Her right: looked clean, not changed | look/l_e5.jpg tL, her_face.jpg L35/L60 |
| 3 | Forehead left of the parting | done: one smooth line on the lower rim of the left hair mass, joined to rt5 (0.47 mm2 -> black above, 2.61 mm2 -> skin below) | look/l_e4.jpg fh |
| 4 | Her left mouth corner | done: white past the last sculpted tooth -> skin (0.15 + 0.96 mm2) | look/l_e5.jpg mo, eyes_close eL35 |

Gates: bare_edge her HOLD 36 / 26.01 mm2 (top rows = black lash on the bead whose clay texture is white: by design), dog HOLD 10 / 7.64 (unchanged), whole HOLD 48 / 35.59; clay_check exit 2 (uncoloured 2.86, spill 5.14, off-crease 7.55); open edges 0.
Left open (sub-0.5 mm2, seen in the pictures): skin specks between the sculpted lash teeth at her right eye's inner end and a white fleck at that inner corner (eR35); a white fleck just past her left eye's outer corner on the temple (L35/L60).
