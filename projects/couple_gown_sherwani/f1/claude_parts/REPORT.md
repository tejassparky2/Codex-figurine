# Claude lane: small-parts stage (jewellery, hands, watch) on the b0 fast pass

Worker: Opus xhigh, 2026-12-05 (about 72 min, 365 tool calls). The coordinator wrote this file from the worker's
hand-back, because subagents cannot write report files here, and re-checked the numbers.

## Result
- Fixtures go from 14/43 (`f1/fast_b0`) to **25/43** (`out/t7`), with none lost.
  - Won: r5.G9 fingers, r5.B5 left bangles, r5.B1 earring top, r5.B3 pendant, r5.N5 bride R forearm, r5.N6 groom L
    thumb, r5.S6 watch rim, r6.B5 and r6.B6 necklace, r6.G7 watch + L hand, plus r5.S4 bride L strap.
  - The coordinator re-ran `circles.py check` on out/t7 and got 25/43, 11 won, 0 lost.
- Stage time: bench wall 15.5 s, cpu 15.5 s, with 23 % load from other work.
  - hand 0.28, watch 7.8, necklace 2.79, strap edge 0.31, arm 1.63, arm-top edge 0.27, R bangles 0.25, L bangles
    0.29, earring 0.41 s.
- Triangles: bride 728,092 -> 736,956; groom 1,037,746 -> 1,039,596.
  - The groom was already over 1 M before this stage; Codex's compact_paint fixes that.
  - Both parts: 0 open and 0 non-manifold edges.
- Export at tilt -45: verify 2/2 PASS, readback PASS, groom print_gate --slice PASS.
  - Bride print_gate FAIL on the same 4 post-weld degenerate triangles as fast_b0. It is not from this stage; Codex's
    weld_safe fixes it.
  - Pause plan unchanged: groom 75.73 mm T3 Yellow -> Pure White; bride 0 pauses.

## Gate: fast_b0 vs t7
| Check | fast_b0 | t7 |
|---|---|---|
| Circles | 14/43 | 25/43 |
| Bride autocheck findings | 162 | 185 |
| Bride leaks >= 0.5 mm2 | 2 undeclared + 1 declared | 1 undeclared |
| Groom autocheck findings | 125 | 126 |
| Groom leaks >= 0.5 mm2 | 1 undeclared + 4 declared | 2 undeclared + 10 declared |
| Islands >= 0.5 mm2 | 0 | 0 |
| print_gate | bride FAIL, groom PASS | bride FAIL, groom PASS |

**Bride's undeclared leak:** the earring rim strand at (-22.6, -9.77, 87.62), 0.644 mm2. fast_b0 had 0.721 mm2 at the
same spot.

**Groom's leaks:**
- The new undeclared leak is the gold end wall of the bride's left bangle stack, which ends up on the groom part, at
  (8.72, -3.76, 62.45), 0.855 mm2. It is gold in the art and in r6. Seen edge-on it reads as a strand.
- The second undeclared leak was already in fast_b0.
- The extra declared hits are groom.watch_rim, the gold bezel the S6 fixture asks for.

**Suggested declarations** (both are real geometry; not applied, the coordinator decides): `work/declare_suggest.json`
- groom.bangle_end_wall;
- bride.earring_rim.

**Findings below 0.5 mm2 rose:**
- Bride: +23, at the necklace ends, the earring ring and the arm top.
- Groom watch region: +36, the declared bezel strands.
- Groom hand region: 39 -> 2.

## Method per feature
The per-job config `small_parts.json` lists which features exist, each with one rough anchor in the 130 mm part frame.
Every module runs on a crop that is spliced back.

**Hand** (`sp_hand`): purple pieces fully inside the hand ball and bordered mostly by skin are texture shadow, so they
become skin. Won G9 and N6.

**Watch** (`sp_watch`):
- circle search on the concavity image;
- ellipse fits for the dial and the case foot;
- frame refit on the bezel ring;
- case painted gold by outline plus height above the strap; dial and strap black.

Won S6 and, with the hand, G7.

**Necklace** (`sp_necklace`, a port of r6 s_b56 without its seed):
- relief above a grey opening;
- pieces touching the anchor;
- outline snapped to the foot crease by watershed;
- grazing-region smoothing: coarse normals over 1 mm, faces seen at more than 55 deg from every view grown by 6 rings,
  then smooth3d for 60 iterations.

Won B3, r6.B5 and r6.B6.

**Strap edge and arm-top edge** (`sp_edge`): smooth3d indicator diffusion plus a conforming cut, a designed edge where
the sculpt has no crease. The smoothing balls are hand-placed. Won S4.

**Bride's right arm** (`sp_limb`):
- line-complex axis fit per segment;
- cylindrical first-hit maps with a robust per-row Fourier fit (order 2, Cauchy weights);
- keep only the map components connected to the anchor, then a 0.3 mm opening;
- the hand is the faces beyond the bangle wall with a shape diameter under 7 mm.

The art has bare arms under the cape; fast_b0 had painted the arm gold. Won N5.

**Bangles** (`sp_bangle`):
- line-complex wrist axis;
- row profile of radius, coverage and end-wall area;
- end-wall planes;
- gold inside both walls within r_stack + 0.7, changing only skin or gold faces.

Won B5. Front relief had painted the fist gold here (F1 section 4).

**Earring** (`sp_earring`):
- outline: relief cores above a 0.7 mm opening, the anchor core plus a chain of mostly-gold cores, watershed on
  concavity, and the convex hull of the anchor core;
- smeared gold outside the outline takes the nearest other label; grazing faces (cos < 0.35) are skipped;
- "sandwich" step: a piece with more than 85 % gold border goes back to gold;
- specks under 0.3 mm2 within 3.5 mm are cleaned.

Won B1.

## Failed attempts
**Earring**
- Keeping gold on relief of 0.05 / 0.1 mm: B1 FAIL (0.355 / 0.413 mm2).
- Closing the outline by 0.25 / 0.4 mm: the sliver only went 0.152 -> 0.135 / 0.114 mm2.
- A second front view: it painted the rope ring black.
- Grazing guard: 0.2 left a notch and 0.5 left wings; 0.35 is used.
- The necklace tracer reused for the earring was messy.
- A raised lobe counted as a core turned gold, which led to the chain rule.
- Depth-jump markers cut a notch at the top, which led to the convex hull.

**Necklace grazing smoothing (r6.B5 failed in every one of these)**
- 5 views.
- Ball smoothing at 60 / 200 / 400 iterations: wiggle 0.18-0.22.
- Per-face-normal grazing at any threshold.
- Coarse normals at 45 deg / 60, 55 deg / 150 and 50 deg / 60.
- What passed: coarse normals at 55 deg / 60 iterations.

**Arm**
- Stopping the upper arm by row gave a ragged straight end.
- With no stop, it took patches of the cape.
- Crop radius 18 / 21 touched the crop border; 24 works.
- An infinite field outside the arm span gave jagged boundaries.

**Round t5 regression:** bride findings 162 -> 324 and leaks 2 -> 10. It was fixed by the necklace smoothing, the
skin/gold-only rule on bangles, the 0.3 mm opening on the arm and the earring speck clean-up.

**Arm-top edge (t6 -> t7):** a smooth_edge of 200 iterations at r 3 took local findings 73 -> 43 and removed a
0.56 mm2 strand.

## Hand-placed (stated)
- Anchors in `small_parts.json`, in mm in the 130 mm frame:
  - hand (33,-18,45) r 9;
  - watch (37,-20.1,50.3);
  - necklace (-8,-5,75);
  - arm segments (-14.5,-16.5,56) and (-16.5,-14.5,64);
  - bangles (-12,-17.5,49.5) and (6.5,-7,63);
  - earring (-22.3,-8.4,87.9).
- The detectors refine each anchor. On a new model the anchors must come from somewhere: intake (measure.json) or a
  click. This is the main gap before the stage is fully automatic.
- Two smoothing balls are pure last-resort regions: strap (-4,1,76) r 3.6 and arm top (-16,-10.8,72.6) r 3.

## Commands
Run from this folder with the e3d python and `PYTHONPATH=.`.

| What | Command |
|---|---|
| Stage | `python small_parts.py ../fast_b0/parts130 out/t7` |
| Fixtures | `python score.py out/t7` |
| Autocheck like the gate | `python work/ac.py out/t7 work/ac_t7` |
| Compare autocheck runs | `python work/ac_diff.py work/ac_b0 work/ac_t7` |
| Export, gate, verify | `bash work/export_gate.sh out/t7` |
| Renders | `bash work/final_renders.sh` |
| In the runner | `bash projects/couple_gown_sherwani/f1/claude_parts/run_fast_claude.sh b0 [TAG] [--no-gate]` |

`run_fast_claude.sh` is a copy of run_fast.sh with the small_parts step after protect. Only its syntax is checked; it
has not been run end to end.

Images: `renders/final_{hand_L,watch,necklace,strap,arm_R,armtop,hand_R,bangles_R,bangles_L,earring,shoulder}.jpg`.
Rows are the grey sculpt, t7 and fast_b0, at yaws 0, +-35, +-60, +-90 and 180.

## Coordinator review (2026-12-05)
- Watch: clean gold bezel, black dial and strap from every side.
- Bride's right arm: skin, matching the art.
- Necklace: the band and pendant follow the beads. Still left: one small gold spike up the neck on the front-left
  (yaw 0 and -35), and a rougher edge than r6.
- Open:
  - anchors are hand-placed per job;
  - the runner has not been run end to end;
  - bride print_gate degenerates and the groom over 1 M (both fixed by Codex round 3: combine);
  - the two declarations;
  - two small gold "ears" on the earring medallion;
  - the bride's left earring is not traced (no fixture for it).
