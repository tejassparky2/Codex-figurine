# Proven methods: apply these BY DEFAULT on every job

> **Every lesson in one checklist: `docs/LESSONS_ALL.md`** (non-face, by stage, with the BEFORE ANY ROUND / PRINT FILE pre-flight) and **`docs/FACE_LESSONS.md`** (faces). Read both before using this table.

Owner, 2026-12-08: "Please don't keep forgetting things what we got from so many hard works and tries".

**DEFAULT WORKFLOW (owner 2026-12-14 "Yes"): `docs/SIMPLE_DEFAULT.md`**: body in one pass, face in one pass with the fixed scripts below, one render round, then READY. Target ~3-4 h + one owner round.

## How to use this list
- **Which script to run for each row: `docs/SCRIPT_REGISTRY.md`** (owner 2026-12-09: reuse scripts that passed on
  >= 3 models; write new code only for a GAP row). Briefs link both files.
- Every coordinator brief links this file. Every worker applies every row that fits the job **without being asked**.
- Every round report ends with a table: row id, done / not done, evidence (a number or a render), and the reason for
  anything not done.
  - "No time" is not a reason. Quality comes first.
  - "Report only" is not a reason when a proven fix exists. Apply the fix, measure it, and show it on renders.
- Experimental tools stay opt-in, each marked "owner OK first" below. Everything else is the default.
- After every round, add or update the row with numbers when something new is proven or fails.
- **Owner 2026-12-10: "Always use learning from previous models which we spent day fixing".** Every brief starts with a
  PRECEDENT TABLE: each feature of the new model (eyes, lashes, brows, moustache, beard, buttons, trims, buckle, base)
  -> the earlier job that solved it -> its script and numbers (from this file + SCRIPT_REGISTRY). A feature with no
  precedent is a GAP: say so to the owner before round 1. When a job ends (or a round costs > 2 owner circles), its
  lesson becomes a row here the same day.

Detail and sources:
- `projects/couple_green_saree/color_r1/LESSONS.md` (every job, per feature, ranked);
- `docs/FRAGILE_PARTS.md`, `docs/SCULPT_TRACE_METHOD.md`, `docs/RULES.md`, `docs/F1.md`, `docs/GEMINI_METHOD.md`;
- `SESSION_LOG.md`.

## Before colouring
| id | what | default method | proven by |
|---|---|---|---|
| P1 | Pause plan | Count EVERY designed feature before colouring: eye whites, bindi, sindoor, nath, earrings, irises. Run a turn x tilt scan with `assign_heads_min_pauses` + `count_stops`. Tilt only with 0-2 stops. If no plan exists, offer the options to the owner. | couple_green_saree r1: the nath + bindi + eye whites made 3 stops at -45 (caught in 35 min, not after hours of colouring) |
| P2 | One piece / split | One piece as Tripo made it. Split only with the owner's OK. Glue joints at the back or under a hand; identical flat joint faces; `cap_fill --mode all`. | RULES 5.14; couple_green_saree seam sheet |
| P2b | Split model glue fit, no sanding | `scripts/qa/glue_ready.py` on all parts (cuts hooks off the unprinted part, + glue room ~0.2-0.3 mm), then ready_checks `--glue-with`. Target like the family of 6 that glued smoothly: free ways in on every joint, exact PASS, gap 0.25-0.8 mm. | family of 6 measured + family of 4 v4 (2026-12-18) |
| P3 | Mesh density | About 0.95 M faces at 150 mm (b0) or the same edge length. Never coarser. `compact_paint` after the cuts; each part < 1 M faces. | F1 |

## Colouring
| id | what | default method | proven by |
|---|---|---|---|
| C1 | Every edge | Trace to the SCULPT crease (conforming, watertight cut). Where there is no crease, draw a designed line (plane cut or csmooth). Render each change next to the grey sculpt. | family 70th r14/r15; docs/SCULPT_TRACE_METHOD.md |
| C2 | Eyes, Pixar | RULES 4.9: white socket, BIG black iris, one catchlight on the art's side (both eyes the same), thick upper lash. | owner prints in style_reference/ |
| C2b | Eyes, anime / sculpted lashes | FIRST check the grey clay: if Tripo SCULPTED the lashes (spikes, lower bumps, lid ridge), black = ONLY the clay relief: face-frame height map (80 px/mm), relief = h - grey_opening 0.7 mm, smooth SDF + conforming cut, hidden spike sides from nearest face. NO designed liner width, NO art strokes, NO texture lashes (texture lashes sit beside the clay). Same for any sculpted moustache/beard tip: 2D front-view SDF of the clay shape. Start from `projects/anime_elf_staff/work/tools/a6_probe.py` + `a6_eyes.py` (A7). | anime_elf_staff A1-A5 failed 5 owner rounds (designed/texture lashes: "jagged", "follow the clay"); A6/A7 clay-traced; bust r1i moustache (i9_mirror2d.py) |
| C2c | Eyes, anime with sculpted lashes: FULL method | **`docs/ANIME_METHOD.md`** (A-Z). Eye = 3 objects by geometry in round 1: eyeball sphere (fit, within 0.2 mm, 0.6 where the fit is poor) = WHITE except iris + catchlight; lash object (raised clay off the sphere, ALL spikes/wings/pockets/lower lashes/both corners) = ALL BLACK; outside = skin. White out to the lash ring where the art shows it. 6 checks at 0 mm2 before sending. Chain: `a9_clay.py` -> `a11_eyes.py` -> `a12_merge.py LOWB=99` -> `a13_restore3d.py --fix` -> `a10_islands.py` -> `a15_corner.py` -> `a12_check.py`. | anime_elf_staff A9-A15, owner "workable" 2026-12-10 |
| C11 | Sculpted moustache / beard tips | Colour by the CLAY shape in a 2D front view (z-buffer-visible faces), Gaussian-smooth, SDF, conforming cut, fill small skin islands. Symmetry wanted: mirror the clean side in 2D about the mouth centre (`projects/seated_sweatshirt_mala/color_r1g/i9_mirror2d.py`). Per-face 3D labels, 3D majority filters and 3D mirroring all left jagged fringes. | bust r1i (owner: "Still color jagged just follow opposite side" -> fixed) |
| C12 | "Reduce so it matches the art" | Keep ~60-75 % of the shape, never the art's raw proportions. | bust r1g "Very bad", r1h OK |
| C13 | SAM 2.1 multi-view lift (objects: frames, teeth, hair helmet, garments) | Render the target from ~15 angles (clay + face-ID buffer), prompt SAM 2.1 (sam2.1-hiera-tiny, Apache-2.0, ~127 MB VRAM) with points from the current colouring + negatives, vote per face (~5 s/target), then a thickness/distance gate. Ours: `projects/family_70th_birthday/color/sam_lift.py` + `apply_sam.py`; Gemini: `Codex-figurine/neon works/pipeline/sam2_lift.py` (+ person split, garment locks). Venv since 2026-12-10: C:\Users\tejas\.venvs\partfield (torch 2.4 cu124, transformers 5.5.4, moderngl): sam2.1-hiera-tiny runs on the GPU, 0.75 s/prompt, 434 MB VRAM. | family 70th r9: face islands 258 -> 19 |
| C3 | Eyes, semi-real | **Read `docs/FACE_LESSONS.md` first (section 1: the iris size rule below "0.58 x opening" is RETIRED; sculpted disc, else 0.40-0.50 x eye W from the art).** RULES 4.10, designed in each face frame with glasses hidden: iris 0.8 x opening (0.58 x + 0.4 mm lash under 1.8 mm), clipped by the lids, no catchlight. BUT narrowed or smiling eyes (scarf lady 2026-12-21: 0.58 x a 0.9 mm opening = iris 0.25 of the eye width, owner "why that small"): size the iris from the ART ratio iris d / eye width (~0.4), clipped by both lids. Mirror the SHAPE, never the iris offset: same gaze = both irises shifted the same way (centred when the art looks at the camera), white on BOTH sides. Lash = designed constant-width band (0.40-0.45 mm, square ends), never the serrated lid sculpt. Start from `projects/couple_green_saree/color_r1e/e2_eyes.py`. OPENING = the sculpted almond from `scripts/eye_opening.py` (corner to corner; white fills all of it), never the cornea dome or a crease interior: the couple bust groom failed 3 rounds on a cornea-sized opening (2.7 of 5.4 mm) that the checker shared; `eye_rules.py` row "skin inside sculpted eye" must PASS before renders go out. Brows: match the ART shape (thin arched brows stay thin, >= 0.42 mm), not texture blobs. | LESSONS #2; couple_green_saree r1d was wall-eyed (mirrored offset), fixed in r1e; owner approved the groom r1e eyes |
| C4 | Mouth | Lips skin, no black inside, one teeth crescent if teeth show. | RULES 4.3 |
| C5 | Hair, brows, beard edges | Min-cut on the creases, then csmooth (sigma 0.35-0.5). Brows on the clay plateau including the pad walls. Then `hair_edge_score`, and `face_trace.py --polish-only` if it flags. | couple r6-r8: notches 81 -> 0 |
| C6 | Jewellery, buttons, watch, buckles | By SHAPE, never texture colour: height above a fitted surface (Gemini locks), relief trace (necklaces, mala), `sp_earring`, wrist-axis fit + groove bands (bangles, cuffs). | F1 small_parts; docs/GEMINI_METHOD.md |
| C7 | Borders and hems | Trace the sculpted borders, design the rest at constant width >= 0.5 mm (no strands from texture thinning). Straight cuts with >= 1.0 mm gaps at every pause boundary, before the contour split. | Gemini method; couple rounds |
| C8 | Bindi, tilak, mole | Flat paint, never a bump. Size and place from the customer photo. | memory bindi-always-flat-paint |
| C9 | Protect masks | One for every designed feature. Speck cleanup only with them, per person. | LESSONS #10 |
| C10 | Cuts and export | `weld_safe` / fixed `r6/cut.py`. Export with MICRO 0.0003 + `split_pinch` + `drop_micro_bodies`. Check weld degenerates before the gate. | LESSONS #11 |
| CLAY | Clay follows paint (owner rule 2026-12-18) | Where the paint is designed to match the art and leaves the sculpted line, smooth the leftover clay: `scripts/auto/clay_smooth.py` (brow ridges, brow tails ~3 mm past the paint, sideburn strands). Look at `quick_render.py --clay` past both ends. Couple bust r3q: max 0.26 mm moved, eyes 0 |  |

## Strength (thin parts)
| id | what | default method | proven by |
|---|---|---|---|
| S1 | Glasses on a figurine | **`docs/GLASSES_RECIPE.md` (owner 2027-01-02), test `scripts/qa/glasses_check.py`.** Without being asked:<br>1. `deepen_frame.py` (rims deeper behind their own front outline, front unchanged); target weakest free section >= 2.7 mm².<br>2. Hidden frame-colour joins (`GMAX_ARM=5 GMAX_LOW=4 GMAX_UP=4 fuse70.py`): never at the outer ends, nothing through a lens.<br>3. Lens blockers (`block_lens_supports.py`).<br>4. Fragile gate on the READY file with the owner's slicer settings (supports anywhere, 0.16 mm).<br>NOT `fragile_fix.py` (owner OK first: black between brow and rim). | 70th grandma 1.7 -> 2.6 mm², boy 2.0 -> 3.6; grandma lens traps 88+105 -> 0; family-of-3 v7 (3.76/3.97 mm²) survived support removal |
| S2 | Separate small parts | Lay them flat. Walls, not pins. `gcode_columns.py` + `gcode_overhang.py` on the real G-code. | glasses v4/v5 failed; v6/v7 |
| S3 | Nose ring, fingers, strips | Fused, section >= 1.9 mm², no free span. Fragile gate with supports at the tilt. | LESSONS #7 |

## Print files
| id | what | default method | proven by |
|---|---|---|---|
| F1 | Tilt | About -45 face up with 0-2 stops, else straight. A support enforcer on the base of every tilted file. | owner rules 2026-12-03/04 |
| F1b | Upright option (no tilt) | Upright (tilt 0, no base enforcer) + `projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py` (top/bottom Z 0.2, XY 0.5, 2 interface layers at 0.3, tree(auto) organic, support walls 0). Ask tilt or upright when the job does not say. | 130 mm bust printed upright 2026-12-11, owner: "gone well no problem on face with support settings" (11 h 47 vs 15 h 14 tilted); Kylo pet upright on request |
| F1c | Upright or tilted | Before EVERY READY file run `scripts/qa/up_or_tilt.py` and report both times + supports on the faces (owner 2026-12-18). Default: full figures tilted, busts upright (owner 2026-12-18). | three men: upright 1 h faster, but supports on noses, brows, chins -> tilted |
| F1d | Support sticks hard | TO TEST, not proven: top Z 0.28 + interface spacing 0.5 (`set_support.py` uses 0.2 / 0.3, which leaves one-layer gaps on ~13 % of the contact, `scripts/qa/support_gap.py`). | kurta boy chin 2026-12-18: bits stuck |
| F1e | Hanging earring breaks | Strength only BEHIND it: same outline 1 mm thicker backwards, inset skin plate tying the drops, narrow spine to the neck, bar behind the stud link (`projects/couple_bust_glasses_saree/ready/a6_keel.py`). Never a visible block, never lean it back. | couple bust 2026-12-18: link 1.27 -> 9.8 mm2, front outline 3 % different; not printed yet |
| F1e | Smallest painted dot / hanging earring | Bindi or dot at least 2.2 mm round (1.4 x 1.1 mm smeared). Hanging earring: fuse it to neck or hair, or print it separately and glue; an invisible thickening of the stem is not enough. | 200 mm saree bride print 2026-12-18 |
| F2 | Layers and infill | 0.16 mm for the whole figurine; Gyroid 10 %, 3 walls. Bases on the A1 at 0.20 mm, crosshatch 10 %. | RULES 5.13, 5.16 |
| F3 | READY check | `check_ready.py --expect Z:HEAD` (pauses + layers). Fragile gate on the READY file. | 2026-12-05/06 |
| F4 | A1 files | Bambu Studio CLI, `warning_message` empty. If its CLI crashes (2026-12-08), use Orca's BBL A1 profiles and SAY the Bambu check did not run. Decimate over-dense small parts first, with the colour borders locked. | bases; watch A1 |
| F4b | A1 base letters | `scripts/a1_base_project.py in-U1.3mf out-A1.3mf WORK HEX...`: Arachne walls + thin-wall detection (classic walls left gaps inside the raised letters), changed keys in different_settings_to_system, re-slice warning empty. Measure with `scripts/gcode_letter_gaps.py plate_1.gcode 1`. Long text: two lines on an 18 mm base (height_mm 18, ink 8.5) instead of a wide base; keep the thinnest stroke >= 0.9 mm. Purge: the script writes the flush matrix from the REAL colours (>= 600 mm3 into white) and fails if the G-code purge stays < 100 mm (2026-12-18: 152 mm3 everywhere printed pink/grey letters). 3 walls, and every key that differs from the Bambu system preset is listed in different_settings_to_system (Studio resets unlisted keys on opening). | owner 2026-12-11 "preview prints letter had small gap"; elf plaque gaps 29 -> 8.5 mm2; owner OK'd the 18 mm two-line base |
| F5 | Soles | Flat for gluing; measure per person; a cut over 1.5 mm needs the owner. | RULES 5.7 |
| F6 | Base pockets = the family 70th method | `fig.py base` / basekit: one pocket per shoe from the feet within 1.5 mm of the floor, cut from the figure standing as in the model (0.8-1.0 mm deep). A part higher than that (a kneeling back toe) gets NO pad or post: owner refused both (2026-12-08 "I don't want pad just do the same as another leg", "Check how we made previously base"). If a foot floats, say so before building. | family 70th base; football base r1 |

## Speed (owner 2026-12-08: "keep improving and speeding up")
| id | what | default method |
|---|---|---|
| T0 | Look at the grey clay FIRST | Before any colour: a grey-clay sheet of every face feature (and buttons/buckles) at yaw 0/+-35, next to the art. Mark each feature SCULPTED (colour by relief: C2b, C6, C11) or SMOOTH (designed: C2, C3). The anime lost ~5 owner rounds by designing over sculpted lashes. |
| T6 | Cached copies | A parameter change that "does nothing" = check stale intermediate copies first (bust i5_specks kept a premerge copy that undid every g1 rerun). Scripts that keep a copy must refresh it. |
| T7 | ONE chain script per job (Gemini: one 02_color script mesh -> 3MF; family run_chain.sh) | Every feature is a step in `<job>/run_chain.sh` with its numbers at the top. A fix = change a number and re-run the chain (minutes), not a new a*_ script per round (anime wrote ~80). |
| T8 | Decide each part ONCE by geometry (Gemini locks, Codex cone thickness) | Raised/thin parts (lashes, brows, buttons, buckles, trims, straps) are locked by height above a fitted surface / relief / thin_network_lock in round 1 and re-applied LAST, so later steps cannot undo them. |
| T9 | Machine-check against the art before the owner sees it (Codex approved_match loop) | `scripts/approved_match.py` + `autocheck.py` + turnaround close-ups of every face and edge; loop on fixes until PASS, then send ONE full sheet. The owner's circles should find nothing new. |
| T10 | Never undo an accepted region | Keep the last ACCEPTED mesh as a fixture; before sending, "accepted colour now different = 0 mm2" on all faces (hidden too) in every circled area. | anime A11 undid A10 black wings, cost 2 rounds |
| T11 | Hard time box, checks never skipped | Spot round = 10 min; at the box deliver what exists, but the checks run anyway (A14 skipped them; the owner found the hairline). | anime A14/A15 |
| T12 | Separately printed props (wand, staff, sword, sign) | MODEL them in Blender from the reference in ONE pass: list every shape from the ref with proportions as fractions of the length, build, union, colour by part, keep the fit (rod/socket/key) from the figure. Never iterate numpy edits on the Tripo prop mesh. | anime wand A17 -> A17c ~1.5 h of numpy rounds; owner "make in blender or forma" |
| T1 | First pass covers every designed feature | Before round 1, list every designed feature (eyes, brows, lash, glasses, jewellery, borders, bindi, nath) with its PROVEN row and do them all in the first colouring pass. Each round that only discovers the next feature costs 1-2.5 h (couple_green_saree: r1b -> r1f). |
| T2 | Small change = small round | A change to one feature: crop-local fix, crop renders at >= 50 px/mm, then ONE export + gate + sweep at the end. Target 30-45 min. No variant zoo: at most 2 tries per method, then the next method. |
| T3 | Coordinator sweep before the worker's final | The coordinator runs `color_r1d/coord_sweep.py`-style close-ups (50 px/mm faces, wrists, body sheets) on the worker's mid-round npz, so faults come back inside the round, not as a new round. |
| T4 | Heavy steps in the background, in parallel when one team runs | export, gate --slice, fragile, sweep: background. One team (owner 2026-12-08, big swap): run independent heavy steps at the same time on all CPU/GPU/RAM. Several teams: `waitfor --ram 3`, one at a time. Never re-run a finished chain (read its log first). |
| T5 | Renders until approved, ONE slice after | ASK the owner before building any READY file (owner 2026-12-08: "Always ask me before going for print ready file"). Owner 2026-12-08: "do slice only at last when i approve", "don't do full only after I approve slice". Fix rounds end with close-up renders of the npz (grey clay vs colour, next to the art): no export, no gate, no slice. After the owner's OK: export -> gate without `--slice` + verify -> READY -> ONE slice (`check_ready.py`). Each Orca slice of a 1.2 M-face model costs ~2-6 min. |
| PIC | Pictures in 1-2 s | `scripts/quick_render.py` (own GPU studio renderer) instead of Blender (1-3.5 min a picture). 5.5 M faces 1.6 s; 5 models PASS `selftest_quick_render.py` (0 wrong pixels away from colour edges against Embree). Forma tried: 21 s for 1.2 M faces, 200 000-face limit, lines at the joins |

## Before sending
| id | what | default method |
|---|---|---|
| B1 | Gate | `fig.py gate --slice`, `verify_3mf`, `hair_edge_score`, autocheck with 0 undeclared leaks, fixtures (objects/circles) for every designed object. |
| B1b | Paint follows the clay, whole body (owner 2026-12-14: "our auto detector not catching?") | `scripts/clay_check.py model.npz OUT --relief-labels <jewellery-only labels>` on every round's npz BEFORE renders go out: raised features uncoloured / spill, jewellery colour on flat clay, off-crease edges, all sides; exit 2 = HOLD. Owner circles -> `--circles` fixtures (start FLAGS, fix PASSES). Ported idea from the Codex team's relief audit. Trial 2026-12-14 on couple groom li (head+collar, 3 views, 14 s): flags the collar gold patches the owner circled; did NOT flag his forehead hairline (crease term needs tuning). |
| B1c | Bare edges at wide shapes and steep walls (owner 2026-12-17: "Not checking uncolored edges correctly you and tool also?") | `scripts/qa/bare_edge.py model.npz OUT.json --zone=... --declared eyes.json --sheet OUT.jpg --bare` on EVERY head after EVERY round, before pictures and before print files (clay_check is blind to shapes wider than 1.4 mm and walls over 60 deg). Look at every magenta strip; `--fix` repairs, then look at yaw 0, +-90 and from above. Also look for small colour islands: it does not list them. |
| B2 | Renders | 4-side turnaround in filament colours (flat-lit, plain sweep), face close-ups at yaw 0 / +-35 / +-60 / +-90 / 180 plus above and below, every hand, jewellery and seams. After-swap colours. Next to the art. |
| B4 | Edge sweep (owner 2026-12-08: "Not only leak detector ... every edges all 3 dimensions") | 0 autocheck leaks is necessary, not sufficient. Render the whole part >= 40 px/mm at yaw 0/+-30/+-60/+-90/+-120/+-150/180, at 35 deg above and below, and straight up and down. Inspect EVERY boundary; measure wiggle and notches on all boundaries per object. Fix at the crease or with a designed smooth line, then sweep again until clean. The coordinator does an independent sweep. Then run `scripts/view_sawtooth.py` (what the owner sees in Orca close-ups: disc-mode r 0.2 mm, blobs >= 0.006 mm2) on EVERY head AND every band edge (collars, sleeve bands, kit stripes), not only the circled zones; csmooth every designed band edge by default. Football 2026-12-08: edges fixed only where circled, owner still hand-painted the collars + sleeve band (view_sawtooth flags 16 / 18 spots on the two collars of the sent file). |
| B3 | Compare by eye | Every jewellery and clothing object against the art; the coordinator reviews before the owner sees anything. |

- **Review renders: no coloured light bounce** (2026-12-17, family of 4): white clothes beside orange/red ones look like a colour leak. Use `HERO_BOUNCE=0` with `studio4.py`. Before sending any round: `clay_check.py` + a head sweep (8 views) + a body sweep (8 views); r1 went out without them and the owner found the leaks.
