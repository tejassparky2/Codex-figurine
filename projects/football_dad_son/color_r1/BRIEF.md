# football_dad_son round r1: URGENT, fastest pipeline to a gated, coloured one-piece 3MF (Opus, high effort)

Owner, 2026-12-08: "Now this is an urgent order please use fatest pipeline i want this quick as possible".
Quality still comes first (owner 2026-12-05), but every minute counts: one pass that covers EVERY feature (PROVEN T1),
no variant zoo (T2), heavy steps once, in the background (T4). Target: a gated candidate in about 90 minutes.

## Inputs
- Art (customer-derived, LOCAL ONLY, never commit): `approved/football_v1_aurasr4x.jpg` (2620x3000, the faithful 4x
  upscale of `approved/football_v1.jpg`).
- Model: `models/football_h35.glb` (Tripo H3.5, 1,989,382 faces, 1 body, 0 open / 0 non-manifold edges, 4K texture,
  147.1 x 123.1 x 180.0 mm after intake). `JOB.yaml` (palette, people, objects, owner decisions), `JOB.lock.yaml`,
  `intake/measure.json` + `intake/measure_person*.png`.
  - person1 = dad (kneeling, viewer's left), eyes found: openings ~2.36 x 2.1 mm, 13.36 mm apart.
  - person2 = boy (standing, viewer's right): eyes NOT found, because round solid-black sunglasses cover them.
  - Soles: 124.6 of 292.8 mm² touch (43 %); no plane cut reaches 80 % (kneeling pose). Do not cut over 1.5 mm; report.
- Read first and apply EVERY row that fits: `docs/PROVEN_METHODS.md` (end the report with its row table).
  Also `projects/couple_green_saree/color_r1/LESSONS.md` (Top 15) and the last semi-real chain, which you should
  copy and adapt rather than rewrite: `projects/couple_green_saree/color_r1/` (`s1_label.py`, `s2_whole.py`,
  `s3_design.py`, `s5_body.py`, `s6_cleanup_cfg.py`, `s7_microedge.py`, `run_r1.sh`, `run_tail.sh`, `plan_check.py`,
  `tilt_scan.py`, `rv.py`) and the approved eye design `projects/couple_green_saree/color_r1e/e2_eyes.py` (r1e = the
  owner-approved groom eyes). `scripts/face_trace.py --style semi_real`, `scripts/f1/` (decimate, relief_lock, cap_fill).

## Owner decisions (do not re-ask)
- 180 mm, semi-realistic, ONE PIECE exactly as Tripo made it (never split).
- Palette, 5 filaments: skin **Apricot** #E6BAA8 (preview #DEA485), **Black** #0E0E10, **Pure White**, **Royal Blue**
  #01387B, **Orange** #F9A800.
- Merges approved: the boy's red watch prints **orange**; the boy's neon-yellow boots print **white**.
- Football: white with blue patches (Royal Blue).

## Order of work
1. **Pause plan FIRST (PROVEN P1), before any colouring detail.** Rough texture labels in the 5 colours + coarse
   designed features (dad eye whites, boy teeth, sock stripes, collar trims). Turn x tilt scan with
   `pause_plan.assign_heads_min_pauses` + `count_stops` (margin 0.3, min gap 1.0, 4 heads).
   - Tilt about -45 face up only with 0-2 stops; otherwise the smallest tilt that gives <= 2 stops, else straight
     (RULES 5.2a). Choose automatically by these rules and write `final_plan.json` (turn, tilt, heads, stop windows).
   - Plan stop heights at the tilted Z; design straight cuts with >= 1.0 mm gaps at every pause boundary (C7).
   - Write the plan into `color_r1/PLAN.md` at once (I read it mid-round).
2. **Mesh density (P3).** Keep the face clean. At 180 mm the same edge length as ~0.95 M at 150 mm is about 1.35 M.
   Decide from the numbers in docs/F1.md (pyfqmr/Bambu level 0 + exact-UV resample); keep the final model under the
   slicer's simplify prompt if you can without hurting the faces; report the face count.
3. **Colour, every feature in the first pass (T1)** with its PROVEN row:
   - Dad: semi-real eyes RULES 4.10 / C3 (designed in his face frame; mirror the SHAPE, same gaze, white both sides,
     designed lash band 0.40-0.45 mm square ends, no catchlight). Brows: designed pads matching the art (C3/C5).
     Goatee + moustache: the sculpted relief (it is sculpted), csmooth edge (C5); lips skin (C4). Hair: crease min-cut +
     csmooth (C5). Black watch on his left wrist by SHAPE (C6), strap + dial black.
   - Boy: sunglasses solid black by geometry (lenses + rims + arms; C6/S1), and run the fragile gate (S1/S3); joined,
     no free span, nothing white or skin inside the frame. Open smile: ONE teeth crescent, lips skin, no black inside
     the mouth (C4, RULES 4.3); decide the mouth interior colour by RULES and say which. Hair black (curly; crease
     min-cut, no strands). Watch orange by shape. Football: white + Royal Blue patches traced on the sculpted seams.
   - Both: jersey blue; V-collar and sleeve cuffs orange as constant-width bands on the sculpted borders (C7);
     shorts hem / side stripes orange; socks blue with orange stripes as bands on a fitted leg axis (like bangles, C6/C7);
     dad's boots white with orange sole edge (and the swoosh if the sculpt carries it; otherwise a designed smooth
     shape); boy's boots white. Hidden undersides take their object's colour.
   - Protect masks for every designed feature (C9); cleanup per person with them.
4. **Mid-round checkpoint (T3).** As soon as the coloured npz exists (before export), write its path into
   `color_r1/MID_READY.txt` and keep going. I sweep it and may send fixes by message.
5. **Finish.** Cuts/export per C10 (weld_safe, MICRO 0.0003, split_pinch, drop_micro_bodies), export the one-piece 3MF
   to `models/parts_r1/football_dad_son-r1-U1.3mf` with the turn baked in. Then: `fig.py gate --slice` (0.16 mm,
   tilt per the plan), `verify_3mf`, autocheck with 0 undeclared leaks (declare only real geometry, with numbers, in
   `color_r1/declared_proposed.json`), `hair_edge_score --style semi_real` (give the head frames explicitly if its
   finder returns 0 heads), fragile gate with supports at the print tilt (sunglasses, fingers, ball hand).
6. **Renders (B2/B4), filament colours, flat-lit, plain sweep:** 4-side turnaround next to the art; face close-ups of
   both heads at yaw 0 / +-35 / +-60 / +-90 / 180 + above and below at >= 50 px/mm; hands and watches; boots/socks;
   ball; sunglasses. Do the edge sweep and fix at the crease before you report.

## Rules
- Write only in `projects/football_dad_son/color_r1/` and `projects/football_dad_son/models/parts_r1/`.
- No commits, no pushes, no paid calls. `python scripts/f1/waitfor.py --ram 3` before heavy steps; one heavy job at a
  time; kill your own leftover children (Windows TaskStop leaves python children alive).
- venv: `C:\Users\tejas\.venvs\e3d\Scripts\python.exe` (GPU renders via its sitecustomize; read before editing it).
- You cannot write REPORT.md: return the full report as your final message: stage times, the pause plan, face
  counts, every check with its result, render paths, deviations from the art, open questions, the PROVEN_METHODS
  row table.
