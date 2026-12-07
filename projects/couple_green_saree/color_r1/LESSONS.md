# LESSONS for couple_green_saree r1: what worked and what failed on earlier jobs

Research pass, 2026-12-07, read-only. Every claim has its source. Paths are relative to the repo root unless they say
otherwise. Abbreviations: SL = `SESSION_LOG.md`, OR = `docs/OWNER_REQUESTS.md`, FP = `docs/FRAGILE_PARTS.md`,
SCULPT = `docs/SCULPT_TRACE_METHOD.md`, r6/r7/r8 = `projects/couple_gown_sherwani/color_r6|r7|r8/`,
fam14 = `projects/family_70th_birthday/color_r14/`, tools_ac = `projects/family_70th_birthday/color/tools_ac/`.

Before anything else:
- `scripts/hair_edge_score.py`, `face_trace_gemini.py` and `weld_safe.py` became usable here on 2026-12-07: they are
  staged in this working tree but not committed. Gemini round 4 (8e67133) is NOT an ancestor of HEAD.
  `git status` 2026-12-07.
- `waitfor.py` lives at `scripts/f1/waitfor.py`, not at `scripts/waitfor.py` (SL 2026-12-07 note).
- No earlier job built a nose ring or a sindoor. Both are new work (grep over all `*.md`).

## 1. Semi-realistic eyes (RULES 4.10)
Worked:
- Cap bust, approved first pass. White is the traced opening. Iris is black, r 1.49 / 1.39 mm, clipped by the lids.
  Lash 0.22 mm, no catchlight. The design is drawn on an 80 px/mm front camera with `decal_refine` x2
  (`projects/cap_bust/README.md`).
- Teal bust, printed and approved. r1 used iris 0.8 x opening, which on a 1.5 mm opening printed as a flat-topped black
  block. r2 used **0.58 x opening (r 0.97) with a solid 0.4 mm lash and a 0.55 mm outer flick**. r3 put the irises
  mirror-symmetric about the face's mirror plane measured on the mesh: the gaze follows the head
  (`projects/teal_shirt_bust/README.md`; OR 2026-12-04).
- The intake's eye corners on the teal bust were 2 mm too high (they hit the brows). Trace on the clay. Vote the design
  only onto faces that point at the camera (teal README).
- Turned heads: design in the FACE frame and draw ONE mirrored almond. The owner rejected world-front designs three
  times on the army couple (`projects/couple_army_doctor/fix_neon/faceframe.py`, `eyes_ff.py`;
  memory printed-eye-construction).
- Both eyes need the SAME opening height at the iris, or the same circle clips into two different pupils
  (army v7: 0.85 vs 0.77 mm openings).
- Gemini `face_trace.py` has a `--style semi_real` mode with a narrow-opening branch (`oh < 1.85`). It drew clean eyes on
  light meshes where the old eye chain broke: F1 b0 / b1 at 0.95 M / 0.39 M faces at 150 mm (`docs/F1.md` section 3;
  `docs/experiments/gemini.md` EXP-G4b: teal eye area L/R 1.2 %, iris 0.0 %).
- Family sphere trace (`fam14/eyemap.py`, `eye_trace.py`, `pupil_fit.py`): fit a sphere to each eyeball, take the
  opening within 0.2 mm of it, mirror and average the two openings.

Failed:
- 0.55 / 0.62 x iris read as dots (barista). Enlarging the eyes was rejected: "same as customer approved"
  (RULES 9.1; memory).
- Tracing on the texture: Tripo painted one eye smaller than its socket (army v7).
- The old `eyes_pixar` + `decal_refine` stage put skin slivers through irises below 2.4 M faces at 150 mm (F1 section 3).
- Glasses: a thickness-based frame lock painted the thin lower eyelids black inside the lenses
  (COLORING_PLAYBOOK 2026-12-01).

**For this job:**
- Openings: trace them on the grey sculpt in each head's face frame. Him: yaw 16.4, roll -10.7. Her: yaw -12.7.
- Hide his glasses in the face camera, so the eyes behind them get painted (Codex PLAYBOOK 4.3).
- Iris: 0.8 x the visible height, or 0.58 x with a 0.4 mm lash where the opening is under ~1.8 mm.
- Make both openings the same height at the iris. Put the gaze on the mirror plane. No catchlight.
- Check from yaw 0 / +-35 / +-60 / +-90 (RULES 4.8c).

## 2. Mouths and lips
- RULES 4.3: lips stay skin, never black in a mouth, no smile lines. Teeth, if visible, are one crescent pinned at the
  mouth corners, upper row only by default (Codex PLAYBOOK section 1).
- Army couple v7: lipstick was tried, first #B84A5C, then soft coral #D9807C. The owner then said "just remove lipstick"
  (`couple_army_doctor/README.md`). Mouth sculpting and smile-line painting are on the never-retry list (RULES 8).
- Family r14/r15:
  - teeth end at the step under the upper lip (white on the upper lip was circled);
  - the lower edge follows the tooth tips (a white rim on the lower lip was circled, r15 mom-4);
  - a tooth trim opened skin wedges (`fam14/REPORT*.md`).
- Couple r8 B5: teeth continued to the mouth corner, pinned 0.1 mm short (SL 2026-12-05 23:00).
- Teal 130 mm: the lip-corner skin seen between the moustache and the goatee was 0.58 mm2, a gate island once scaled.
  It was declared as real lip skin (teal README).

**For this job:** the BRIEF says both mouths are closed, so the lips stay skin. Colour cannot fix his 11 %-wide mouth.
Do not paint a lip line to change the expression. If either sculpt shows teeth, use `fam14/mouth_trace.py` and
`s3_teeth.py`.

## 3. Brows and hairlines
Worked:
- **Brows follow the CLAY**. Fit a plateau above a membrane and snap it to the foot crease (`fam14/brow_trace.py`,
  `s2_brows.py`). Owner: "baby have different eyebrows clay and you painted other" (COLORING_PLAYBOOK 2026-11-21).
- Raised brow pads need their WALLS and tips painted:
  - white tee r2 `grow_features.py`: brow pad = height above a grey opening > 0.30 mm;
  - Gemini stage 2: a quadratic skull baseline, because the harmonic membrane sagged 1.5 mm and bloated the brows.
- Hairlines (fam14 `snap.py` / `s4_hair.py`): a min-cut in a 3 mm band that is cheap in concave creases, then cut smooth.
  - Family round 13 -> 14: raggedness 38.5 -> 23.0, body islands 479 -> 2 (SCULPT section 1).
- **csmooth** (`r7/csmooth.py`, chain `r7/s7.py`): Gaussian smoothing of each boundary chain along its arc length, then a
  cut along the curve.
  - Sigma used: 0.5 on his hairline, 0.4 on the beard, 0.35 on her head edges, 0.8 on a jaw underside with no crease.
  - This fixed the owner's "Hairs looks jagged" (8 circles, 55/55 fixtures, SL 2026-12-05 19:20).
- **Where the sculpt has no crease, design the line.** `r6/s_b1k.py` cuts along one plane through the edge's two end
  points: wiggle 0.22 -> 0.002 in 2.3 s, after a day of failed snapping and smoothing (SCULPT section 1).
- Turned-head sides: `couple_gown_sherwani/color/r5/cylmap.py` (head-cylinder map, `cyl_mirror`) and
  `r5/side_decal.py` (RULES 4.8c).
- `hair_edge_score.py`: whole-head check of wiggle, notches, slivers and specks.
  - 0 false positives on the approved teal, white tee and family files.
  - Hit 6/6 of the r7 head circles. Runs in the gate as WARN (SL Gemini round 4).
- `face_trace.py --polish-only`: bride notches 31 -> 1, groom 81 -> 0, 42/43 fixtures. Gemini branch, not adopted yet.

Failed:
- Edge smoothing ate brows, frames and lips: "why you destroyed eyebrows". Keep them out of smoothing bands
  (COLORING_PLAYBOOK).
- A "strand texture" prior flooded foreheads. A ridge trace near the ear painted the ear rim. Snapping to the art gave
  grey streaks (fam14 `REPORT_r15.md`; SL r13).
- Gemini's raw post-cut brow grow: wiggle 0.40-1.33 rad/mm (gemini EXP-G2b).
- r8 G5: a hard paint edge made a fixture ragged (0.047 -> 0.186). It was kept only after blending near the join
  (SL r8).

**For this job:**
- Hair, bun, brows: trace on the sculpt, then csmooth.
- Use a designed line wherever the grey sculpt shows no crease.
- Run `hair_edge_score --style semi_real` before sending.

## 4. Glasses (his black frames)
- Owner look: slim from the front, rims ~1.2-1.3 mm face-on, frame colour only, nothing frame-coloured on lenses or
  cheeks (RULES 4.5; FP rule 10).
- Strength, measured (FP):
  - r3 survived when printed tilted face-up: 1.2 x 1.65 mm rims, 1.9-2.0 mm2 section.
  - v11 broke at support removal (26 h print).
  - Pass thresholds: joined >= 70 %, free span <= 13 mm, section >= 1.9 mm2, 0 support touches inside a ring,
    >= 95 % of touches on joined material, bridges <= 12 mm.
- Fixes that kept the level front view unchanged:
  - `tools_ac/deepen_frame.py`: rims 1.6 -> 2.6 mm deep, straight behind their own outline. Sections 1.7 -> 2.6 mm2 and
    2.0 -> 3.6 mm2. The owner chose "Yes, use strong" (OR 2026-12-03).
  - `color/glasses_fuse/fuse70.py` (GMAX_ARM / UP / LOW joins).
  - `scripts/fragile_fix.py` is EXPERIMENTAL: it puts black between brow and rim, seen from the front.
- Painting the frame:
  - Lock it as a depth-proud object: top-hat hysteresis 0.45 / 0.8 mm, keeping the pieces that enclose a lens hole
    >= 8 mm2 (`color/face_geo.py`).
  - Never min-cut a thin object: it eats the rims (SCULPT rules).
  - Paint the thin frame network last (`thin_network_lock`, Codex PLAYBOOK 4.1).
- **Supports trapped in lenses.** Grandma's READY file, sliced with the owner's settings (supports anywhere):
  88 + 105 touches inside the lens openings. Our build-plate-only gate had passed it.
  Fix: `tools_ac/block_lens_supports.py` -> 0 touches (SL 2026-12-06 16:45).
  - Run the fragile gate on the READY file in the owner's slicer, or with
    `--slice-set process.support_on_build_plate_only=0`.

**For this job:** measure his rims first: section, depth, joined %.
- If they are thin, use `deepen_frame`, not `fragile_fix`.
- The turn -45..-90 + tilt -45 is not plain face-up. Re-check the support touches on the READY file.

## 5. Beads, chains, pendants, earrings
Worked:
- Necklace (`r6/s_b56.py`):
  - relief above a grey opening (a 1 mm disc), beads = relief > 0.07 mm, closing 0.12 mm;
  - seed only from the necklace's own component, watershed onto the foot crease, blur 0.12 mm;
  - cut from 2 views, each face owned by the view that sees it most squarely (r6 REPORT B5/B6).
- Grazing necklace ends that showed as strands: mode filter (gold | skin, 3 rounds) + `smooth3d` -> solid ends,
  0 leaks (`r6/s_acfix.py`).
- F1 `sp_necklace`: coarse normals 55 deg, 60 iterations (`f1/claude_parts/REPORT.md`).
- Earring (`f1/claude_parts`, `sp_earring`):
  - relief cores above a 0.7 mm opening, a chain of mostly-gold cores, convex hull;
  - skip grazing faces (cos < 0.35);
  - "sandwich" pieces (> 85 % gold border) go to gold.
- Beads touching by smooth necks:
  - split by angle around the ring (necks = area minima) (COLORING_PLAYBOOK 2026-11-21);
  - Codex patch majority (fold faces as a barrier, patches < 80 mm2 take their majority colour).
  - Beads that touch still merge.
- Codex rule: beads and bracelets get 1-2 colours at most.

Failed:
- Flood for the necklace (676 mm2 into the neck) and the earring (184 mm2 into the lobe).
- Diffusion smoothing in the necklace grew a flat gold band (6 strands).
- Smoothing bead bracelets turned the gaps between beads into wrist (army v6).
- F1 relief locks: gold flakes on jacket folds (+5 leaks). Front relief paints the fist on edge-on objects (F1 section 4).

Gate behaviour: the earring top seen edge-on was an autocheck "strand" (0.65 mm2). The owner accepted r8 with it
(OR 2026-12-06).

**For this job:**
- His mala and her 2 necklaces + pendant: relief trace per strand, a view per side, solid gold, mode filter at the
  grazing ends.
- His few green mala beads stay gold (BRIEF).
- Earrings: `sp_earring`.

## 6. Bangles, gold cuff (kada)
Worked:
- Bangles were the "skin bangles" whole-object fault (r5 circles).
- `sp_bangle`: line-complex wrist axis, a radius / coverage row profile, end-wall planes. Gold inside both walls within
  r_stack + 0.7, changing only skin or gold faces (F1 claude_parts).
- r5: a crease-bounded flood from 3 seeds (25 deg, 7 mm sphere, caps excluded), or a wrist-cylinder rule
  (wrist r 2.7, bangles r 3.5) (SL r5m).
- Watch / cuff:
  - `couple_gown_sherwani/color/r5/watch_ring.py`;
  - `sp_watch` (ellipse fits, bezel refit);
  - a ring under 0.4 mm was widened to 0.5 mm (nozzle) (SL r5u).

Failed:
- Relief (caught the forearm); texture (gold and skin are the same tone; EXP-051).
- A free cylinder or normal-eigen axis on a fist-dominated wrist.
- A bangle range on the wrong end of the axis.
- A later forearm flood reverted two bangle rings; only an all-sides check found it.

On parts: a bangle end wall that lands on the other person's part reads as a strand (needs a declaration). `cap_fill`
mode `all` cut cap spokes from 8 leaks to 1 (`scripts/f1/cap_fill.py`).

**For this job:**
- Green + gold stacks: fit the wrist axis, then label bands between the sculpted grooves along the axis, perpendicular to
  it. Never smooth across them.
- His kada: watch-ring style fit.

## 7. Clothing borders and hems (stole, dhoti, saree border, pleats, pallu)
Worked:
- Straight borders: `color/planecut.py` (family): conforming plane cut that snaps within 0.012 mm, 0 non-manifold.
  Measure the stripes from the FRONT (averaging all round merged them) (COLORING_PLAYBOOK 2026-12-01).
- Gemini puts straight hem cuts BEFORE contour split, which gives pause gaps >= 1.0 mm. Plan at 0.3, design for 1.0,
  refuse under 0.5 (RULES 9.3; `docs/GEMINI_METHOD.md`).
- Hem rims: gold faces pointing down are the hem underside and stay gold; a ray-up test took the whole rim. Check the art
  before "fixing" a hem: mom's top ends in RED (COLORING_PLAYBOOK).
- Edges without a crease: `smooth3d` diffusion (r6 B6, wiggle 0.27 -> 0.08), a designed polygon continuing the V edge
  (r5u strap), or csmooth along a seam (r7 b4).
- Codex `crease_cut.py --protect` at 0.40 mm: couple 15 -> 17 / 43, no circle lost (0.65 mm broke a cuff).
- Hidden walls and undersides take the colour of their object (RULES 4.7).

Failed:
- `clothes_edge_cut.py`: dropped, 0 clothes fixtures gained, G5 lost (codex.md Round 4).
- `clothes_border_gap.py`: no-op.
- `clothes_relief_cut.py`: only the guarded radial version (round buttons).
- Polygon-only strap paint: blotchy. Snapping to one of two parallel creases: wiggle 0.94 (r6 / SL r5u).

**For this job:**
- Trace sculpted (raised or creased) borders on the sculpt. Design a smooth line, >= 0.5 mm wide, where there is none.
- His stole's back border is a texture smear: continue the front border's design round the back.
- Saree pleat and pallu borders are not horizontal. Use relief or crease first, csmooth second.
- Any border that ends a colour at a pause height gets a straight cut with a >= 1 mm gap.

## 8. Skin | clothes boundaries, hands and fingers
- Same min-cut on contact creases for hands, fingers, sleeves, necklines and hems (`fam14/s5_skin.py`).
- `sp_hand`: garment-coloured pieces inside the hand ball, bordered mostly by skin, become skin.
- r6 G5: skin spikes ran down into the cuff; cut along the fingers' lower edge.
- r8 B4: neckline gold put back into the V-neck groove.
- Texture bleed was decided by geometry or by its border:
  - gown flank skin patch, 219 mm2 -> gold (r7 b5);
  - forearm gold -> skin, 65.6 mm2;
  - bodice side = skin faces with nx < -0.4 (SL r5n / r5m).
- Two mistakes caught only on the render: a "strand" spot fix painted a 2.8 mm2 skin patch on a sleeve; a placket fix
  turned two buttons half purple. Never apply a spot without rendering it (SL 2026-12-03, `cleanup.json _removed`).
- The cape lining was not separable by thickness (4.4 mm, same as an arm).

**For this job:**
- His kurta neck, cuffs and hands; her blouse sleeves, neckline and arms: crease min-cut, then csmooth.
- Fingers on the other person's clothes stay skin; their contact underside takes the colour around it.

## 9. Splitting him | her and glue joints
- Rules:
  - split only with the owner's OK, which he gave (OR 2026-12-07);
  - every joint goes BEHIND, shown on a front / 3/4 / back sheet (RULES 5.14);
  - contact faces take the colour around them: the boy's head kept a rough skin patch in his black hair;
  - each joint must be ONE flat cut, identical on both parts: mom's wrist caps were two separate rough caps that do not
    close (OR 2026-12-06).
  - The owner later asked for a clip-on watch to hide mom's printed wrist line.
- Tools:
  - `kit.py split` / `pipeline/parts.py`: shared harmonic glue membranes, micro edges collapsed (`pipeline/README.md`).
  - Family: glue faces 138-667 mm2, gaps 0.16-0.19 mm (`tools_ac/glue_check.py`).
- Pitfalls:
  - a person map whose length does not match `parent` mixed the people: 25 min, 4.0 of 4.1 M faces in one part; `kit.py`
    now refuses it (SL couple);
  - mode filter and contour split vote across contacts (red in the girl's hair): reset each face to its own person's
    colours after every step (COLORING_PLAYBOOK 2026-12-01);
  - the clasped hands and the bride's bangles landed in the groom part with hidden duplicates (SL r5m).

**For this job:**
- Give his right hand to him, as the BRIEF says.
- Cut his back hand at the wrist, behind her shoulder.
- Run `cap_fill.py` (mode `all`) on the caps.
- Render the seams.

## 10. Soles
- Rule 5.7: >= 80 % of the footprint in contact, plane cut <= 1.5 mm (`kit.py soles` / `pipeline/solecut.py`).
- The army couple had curved soles (306 of 546 mm2): it would not glue (memory flat-soles-for-gluing).
- Mom at 79.9 % was printed uncut (SL 2026-12-05 20:45).
- `fig.py soles` and `print_gate` measure contact differently (82 vs 72.8 %).
- Tilted files: a support enforcer on the soles; light sanding may be needed (RULES 5.12; SL 2026-12-06).
- Shoe-pocket bases, 0.8 mm deep (family): untested in a real print.

**For this job:**
- Intake: 34 % contact and no cut <= 1.5 mm reaches 80 %. Measure per person after the split.
- Propose a cut depth or a flat pad plus a base pocket to the owner. Do not cut deeper than 1.5 mm without him.

## 11. Bindi, sindoor, nath
- Bindi: flat paint, never a bump (RULES 3.6; memory bindi-always-flat-paint).
  - Protect it from speck cleanup and from `contour_split` (protect masks; COLORING_PLAYBOOK army v6: "speck clean-up
    must protect EVERY face").
  - Size and place from the customer render, as a designed disc in her face frame.
- Sindoor: no prior job. It would be a red line inside black hair, which needs >= 0.4-0.5 mm width. Ask if unsure.
- Nath: NO prior attempt anywhere. Apply the FP numbers:
  - beads fused along their whole length, section >= 1.9 mm2, no free span;
  - build the boolean with an explicit `face_id` (FP rule 9: `as_original()` scrambles colours);
  - keep 1 body and the mesh watertight; label the new faces gold and protect them;
  - fragile gate with supports at the print tilt, on the READY file, in the owner's slicer.
  - At -45 face-up the nostril underside faces down: check its support touches.

## 12. Pause plans, tilt and export
- Tilt only with 0-2 stops. Count stops with `assign_heads_min_pauses` + `count_stops`; the greedy planner over-counts
  (RULES 5.2a).
- `scripts/group_orientation.scan` ranks stops, then face-upness. On the couple it picked +10 / -60 where the owner used
  +20 / -45 (codex.md Round 6).
- **HER COLOUR COUNT RISK:** she has skin, black, red, green and gold, plus white for the eye whites = 6 colours.
  - Around the eyes and forehead, at the tilt: skin, black (hair, brows, lash, iris), white (eyes), red (BINDI),
    gold (earrings, nath).
  - That is 5 at one height, i.e. no plan (RULES 5.4).
  - The BRIEF's "her 1 stop" did not count eye whites or the nath. Re-plan on the real labels early.
  - If nothing fits: tell the owner which colours collide and offer options.
  - Girl precedent, which had no plan: (A) a dark iris variant, (B) eyes all black, (C) recolour one item
    (SL 2026-12-01).
- Export pitfalls:
  - chained exact cuts left micro edges: 400 k edges < 5 um -> 48 k non-manifold after the slicer weld (army v7).
    Rebuild ONCE on the clean base (`couple_army_doctor/fix_neon/final_cut.py`);
  - `r6/cut.py` is fixed at the source: snap within 1 um, no new edge < 2.5e-4 mm; groom degenerate faces 90 -> 0
    (r6 REPORT section i);
  - `fix_parts_topology` MICRO 0.005 collapsed slivers; use MICRO 0.0003 + `tools_ac/split_pinch.py` +
    `tools_ac/drop_micro_bodies.py` (SL r14);
  - `weld_safe.py` as a fail-closed post-pass (codex.md).
- Face count: contour split + decal about doubles the faces. Parts over 1 M make the slicer offer to simplify.
  `compact_paint.py` took the groom from 1,037,746 to 951,624 faces (F1; codex.md Round 3).
- READY files:
  - `tilt_project.py` (-45, `--support-base 2`, 0.16 mm, gyroid 10 %);
  - the pause file is now read back (it used to be dropped silently);
  - `check_ready.py --expect Z:HEAD` (SL 2026-12-05).

## 13. Gates: what caught real faults and what gave false positives
- **The gate checks printability, not match to the art.** r5e passed with an empty `circles.json` while the owner saw 15
  faults (RULES 4.8b). Blind spots:
  - wrong-colour whole objects;
  - jagged edges connected to the hair;
  - anything < 0.5 mm2;
  - anything inside protect windows (an eye window hid a 0.3 x 3 mm streak).
- Real catches:
  - `print_gate` weld degenerates;
  - autocheck necklace-end strands;
  - the fragile gate on the READY file (lens supports);
  - `check_ready` (empty-slice PASS bug fixed).
- False positives:
  - autocheck strands on buttons and designed round features: never "fix" them (SL 2026-12-03);
  - edge-on views of a 2.4 mm jaw band (declared, teal);
  - the earring top, the sideburn band seen edge-on (r7 / r8).
- Declarations:
  - only for real geometry, with the reason;
  - a worker's self-declaration was refused by the permission system: the owner decides (SL r7).
- Fixtures:
  - pick points from the data (faces that changed), not by eye: 3 of 6 did not discriminate (SL r5n);
  - write them as "not B";
  - boundary fixtures reward coarse meshes (F1 section 2).
- Scale: at 130 mm, areas grew x1.17 and pushed 0.48 -> 0.56 mm2 islands over the limit (teal / white tee).
  At 200 mm everything is larger, so expect more autocheck findings >= 0.5 mm2.

## 14. Speed and memory on this PC
- Two Claude Code crashes at near-full commit memory (memory pc-memory-crashes). Rules:
  - `scripts/f1/waitfor.py --ram 3` (`--orca` before slicing);
  - one heavy job at a time;
  - gates in the background; read every log before re-running;
  - kill leftover python children.
- Measured costs:
  - cleanup cpu 100 s at 0.39 M faces, 322 s at 0.95 M, 908 s at 2.4 M (F1);
  - the gate (2 Orca slices + autocheck) is the largest stage, 476 cpu s;
  - a ball majority filter at R 0.6 used 9 GB and was killed (SL r5m);
  - a 2.3 GB numpy allocation failed with Blender open.
- What helped:
  - crop + splice per spot (r6 groups 1-2 s);
  - `speed.py` (CuPy, Numba, pmap);
  - `quick_view.py` (moderngl) renders 6 M faces in ~7 s;
  - Codex CUDA cleanup 18.6 vs 321.7 cpu s;
  - float32 / int32 arrays; cached adjacency (LIVE_JOB_METHODS Problem 3).

## 15. Owner preferences that apply
- Faces first: eyes, smiles, lips (BRIEF).
- Previews (RULES 7):
  - filament colours, flat-lit, straight-front hero, 4-side turnaround, plain sweep;
  - anti-aliased (render at 3x, LANCZOS down): an aliased render made him think edges were jagged (army v7).
- `preview_sheets` shows only the loaded slot colours. Use `tools_ac/swap_render_npz.py` for after-swap colours
  (SL 2026-12-06).
- `preview_sheets eyes.png` misframes turned heads: use crops (SCULPT section 4).
- Circled again and again:
  - jagged hairlines, sideburns, beard edges;
  - eye corners, lash ends, white slivers on lid walls;
  - brow tips and tails;
  - teeth to the corners;
  - skin patches on clothes, gold on arms;
  - whole jewellery objects in the wrong colour;
  - cuff spikes; visible glue seams.
- Owner quote: "Why gate not catching the common ones too so many" (OR 2026-12-04).
- "Quality first, then speed" (OR 2026-12-05).
- Never hand-paint; state any leftover in mm2 (RULES 4.1).

## Top 15 things the worker must do on this job (ranked)
1. Trace every feature on the SCULPT and cut it in (conforming, watertight). Where the grey sculpt shows no crease,
   draw a designed line (plane cut or csmooth), never wiggle-snap. Render each change next to the grey sculpt.
2. Semi-real eyes:
   - in each head's face frame, one mirrored almond per person, the same opening height at the iris;
   - iris 0.8 x the visible height (0.58 x + 0.4 mm lash if the opening is < 1.8 mm);
   - gaze on the mirror plane, no catchlight;
   - hide his glasses in the face camera.
3. Re-plan HER pauses with eye whites, red bindi and gold nath/earrings in the count, before colouring further.
   5 colours at forehead/eye height = no plan: tell the coordinator early, with options.
4. Jewellery by shape, never texture: relief trace for necklaces/mala/pendant, `sp_earring` for earrings, wrist-axis
   fit + groove bands for bangles/kada. Solid gold, mode filter at grazing ends, no smoothing across beads.
5. Hair, bun, brows, beard edges: min-cut on creases, then csmooth (sigma 0.35-0.5). Brows on the clay plateau incl.
   pad walls; keep brows/frames/lips out of smoothing bands.
6. Glasses: lock the frame as one depth-proud object enclosing both lenses; never min-cut it.
   Measure the sections; strengthen with `deepen_frame` (front unchanged), not `fragile_fix`.
   At READY: fragile gate in the owner's slicer, blockers in the lenses.
7. Nath: designed fused gold beads (section >= 1.9 mm2, no free span), boolean with `face_id`, 1 body, protected.
   Fragile gate with supports at the tilt.
8. Borders/hems: trace sculpted borders, design the rest (>= 0.5 mm wide). Straight cuts with >= 1.0 mm gaps at every
   pause boundary, before contour split. Hidden undersides take their object's colour.
9. Split: his right hand to him, back-arm cut behind her shoulder. Identical flat joint faces; contact faces take the
   surrounding colour; `cap_fill --mode all`; reset per-person colours after every filter; seam sheet front / 3/4 / back.
10. Protect masks for every designed feature (eyes, lash, brows, teeth, bindi, nath, frames). Speck cleanup only with
    them; per-person, not by height.
11. Use the fixed `r6/cut.py` (or `weld_safe`) for every cut; rebuild once on the clean base. Export with MICRO 0.0003 +
    `split_pinch` + `drop_micro_bodies`. Check weld degenerates before the gate.
12. Watch the face count per part (< 1 M or report it); `compact_paint.py` after the cuts.
13. Before sending:
    - `fig.py gate --slice` on both parts, `verify_3mf`, `hair_edge_score --style semi_real`, autocheck;
    - fixtures for every object picked from the data;
    - compare every jewellery and clothing object with the art by eye (the gate cannot).
14. Check all sides: yaw 0 / +-35 / +-60 / +-90 / 180, above and below, for both heads, all hands, the nath, the bangles
    and the seams. Render the after-swap colours (`swap_render_npz.py`), anti-aliased.
15. Soles: measure per person, propose (no cut > 1.5 mm without the owner). Report every failure with numbers, declare
    nothing on your own, and keep the PC alive (waitfor, one heavy job, background gates).
