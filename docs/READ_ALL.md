# READ_ALL: the whole business, A-Z, in one file

> **When the owner says "Read all": read THIS file fully, top to bottom, then every file in section 5 (must-read list), in
> that order, before doing anything else.** Owner 2026-12-20: "make a summary so every session first reads it fully A-Z, so it
> knows all the months of work", and "Not only eyes, other tools A-Z, one, all works".
>
> Written 2026-12-20 from every .md in the repo, `git log` (1,207 commits, 2026-09-14 .. 2026-12-20), SESSION_LOG.md and the
> job notes. Lessons are NOT repeated here: they live in `docs/LESSONS_ALL.md` (non-face) and `docs/FACE_LESSONS.md` (faces).
> Keep this file current (section 6).

Contents: 1 the business | 2 timeline A-Z | 3 every job | 4 the pipeline end to end | 4b all tools A-Z | 4c systems that are
not scripts | 5 must-read list | 6 how to keep this file current.

---

## 1. The business

### What we make
- Custom 3D-printed figurines from a customer's photo: singles, couples, families (up to 6 people), busts, pets, props.
- Bases and name plaques with the customer's text. Designed objects: keychains, name boards, signs, clock faces.
- Recolours of a customer's own model (AirPods head case): change colours only, never remake.
- Customer pictures of the model (4 sides on white) for approval before printing.

### Sizes (figure height)
- **130, 150 or 180 mm** for every style. **200 mm** only for semi-realistic full-body figures (face detail).
- **Never 120 mm** (owner 2026-12-04). Ask the size when the order does not say.
- `fig.py export` does not scale: scale the final mesh first.

### Styles
- **Pixar = chibi**: big head (~40 % of the height), big round eyes, small smooth toy body, still recognisably the person.
  **DEFAULT colour method since 2026-12-22, both styles: `scripts/quick_start.py JOB` + `docs/FAST_COLOUR_METHOD.md`** (first pictures in 17-22 min; `edge_finish.py` never skipped). Older: `docs/QUICK_PIXAR_RECIPE.md`.
- **Semi-realistic**: natural proportions, the face must match the approved art. The hardest style (owner: "the most we always
  struggle is with semi realstic style"). Standing couples are drawn 6.5 heads tall. Recipe: `docs/SIMPLE_DEFAULT.md`.
- **Anime**: sculpted lashes coloured by the clay. Recipe: `docs/ANIME_METHOD.md`.
- Face rules for all styles: `docs/FACE_LESSONS.md`.

### Printers
- **Snapmaker U1** (4 toolheads): every figurine. More than 4 colours = pause swaps (M600) at planned layers.
  - The owner opens and paints our READY 3MF in Snapmaker Orca (GUI) and starts it himself.
  - Firmware stays at 2.2.0.262 (owner 2026-12-19).
- **Bambu Lab A1** (one nozzle): every base and plaque, plus parts with few or no colour changes (pot, stands).
  - Figurines go on the A1 only in a rush, fewest colour changes first. Time ≈ U1 time + ~1.3 min per change.
- 0.16 mm layers on the U1 for the whole print, gyroid 10 %, 3 walls. Bases on the A1: 0.20 mm, 3 walls, 10 % Cross Hatch.
- Print log and maintenance by print hours: `scripts/print_hours.py`, `docs/print_log.json`.

### Filament
- Shelf list: `docs/filament_seed.json` (22 open, 12 sealed on 2026-12-17). Check it; never answer from memory.
- Skin: Apricot `#E6BAA8`, Matte Beige `#C1A084` in renders (owner 2026-12-08).
- Gold: Numakers Silk Molten Gold from Krishna on (owner 23 Dec 2026); the old Silk Gold rest (~200 g) is planned for the saint (34 g).
- Pick spools by measured ΔE to the customer photo, never by name.

### The website (a separate repo and session, not in this folder)
- Orders tab, including the base text of every order (print-queue `baseTexts`). Base text is always right: never ask.
- Print queue: one card per figurine, its parts (figure, base, seat) inside. Piece states: ready / printing / printed.
  - We mark printing/printed only on the owner's own words: `scripts/publish_file.py mark`.
- "Open 3D model" links (`y3dprint://open/<key>`) open the file on his PC; no files are uploaded.
  - The list behind them is `docs/print_files.json`, kept by `scripts/publish_file.py set` + `check`.
- The alarm app (`tools/print_alarm_app/`) sets itself from the website when he starts a print and rings at each pause.
- The Studio art prompts live in the website code (`lib/ai/render.ts`). Do not change them without asking.

### Tripo (3D generation)
- Studio web account through Chrome, plus the Tripo Studio MCP. Both use the same credits.
- Starter plan: 750 credits a month until about 2028-12 (bought 2026-12-18).
- An HD H3.5 model (Ultra, ~2 M polycount, 4K, Remove Lighting) costs about 70 credits.
- The API key returns 403: `scripts/tripo.py` and `scripts/image_to_3d.py` cannot run.
- **Every spend needs the owner's yes for that spend.**

### GitHub
- `origin` = https://github.com/tejassparky2/Codex-figurine, which is **PUBLIC**. Push with `git push origin master:figurines`.
- Stage specific paths only, never `git add -A`.
- Push code, docs, findings, failures and his decisions. Never push models, meshes, renders, photos, G-code, 3MF, keys or
  customer names.
- The old branch `figurines-data` still holds photos. Owner 2026-12-20: "leave it". Never push more data to it.

### Where things live in this folder
- `docs/`: every rule, method, lesson, handoff and log (this file, LESSONS_ALL, FACE_LESSONS, RULES, PROVEN_METHODS, SCRIPT_REGISTRY,
  OWNER_REQUESTS, CIRCLE_LOG, HANDOFF_*, `claude_memory/` = copy of the memory folder, `print_files.json` = website list,
  `print_log.json`, `pause_times_real.json`, `filament_seed.json` = the shelf, `auto_coloring.md` = the EXP experiment log).
- `scripts/`: shared tools (section 4b); `scripts/qa/` checks, `scripts/auto/` colour automation, `scripts/f1/` speed track,
  `scripts/ml/` learning layer (off), `scripts/legacy/` retired tools, `selftest_*.py` offline tests.
- `pipeline/`: the Workflow V2 library (`intake.py`, `conforming_cut.py`, `basekit.py`, `solecut.py`, `rules.py` with TILT_DEG,
  `parts.py`, `render.py`, `fixtures.py` ...), used by `scripts/fig.py`.
- `projects/<job>/`: one folder per job: `JOB.yaml`, `approved/` (the only input to Tripo), `models/` (GLB, `print_ready/`
  READY 3MFs), colour rounds (`color_rN/`), `ready/`, `base/`, `renders/`, `README.md` + `PRINT_NOTES*`. Code and notes are pushed;
  meshes, 3MFs, renders and photos never.
- `.claude/skills/`: figurine-colorize, figurine-split, figurine-blockcolor, pixar-figurine-render, text-image-to-3mf (the four
  figurine skills still describe the Workflow V2 order; LESSONS_ALL lists where they are stale).
- `tools/`: `print_alarm_app/` (Android alarm), `bambu_simplify/`, `workspace_app/`, `models/`.
- `reference_models/` (accepted references, e.g. family 70th ACCEPTANCE.md), `scad/` (OpenSCAD bases/clock), `external/` (outside
  code trials, e.g. ChatGPT round 3 Clay QA), `codex works/` + `codex-results/` (Codex outputs), `reports/` + `research_notes/`
  (research), `archive/` (old material, local chat digests with customer names: never pushed), `site/`.
- Outside this folder: `C:\Users\tejas\Documents\Codex-figurine` (Codex/Gemini repo clone), `~/.config/yours3d/` (keys, printer
  addresses, bridge state), `C:\Users\tejas\.venvs\e3d` (Python), `C:\Users\tejas\tools\printproof`.

### The machine
- Windows 11 laptop: RTX 3050 (4 GB), 16 GB RAM + 16-32 GB page file. No RAM upgrade planned.
- Python: `C:\Users\tejas\.venvs\e3d\Scripts\python.exe`. A torch venv runs SAM 2.1 / SAM 3.
- `sitecustomize.py` in the e3d venv forces the NVIDIA GPU and holds the EGL shim. Read it before editing.
- Several Claude sessions share this folder: read and update `SESSION_LOG.md` after every step.

### How the owner works (the rules broken most often)
- He is often on his phone (Remote Control). Short plain answers, the direct answer first, end with the question.
- He is up till about 4 AM. Pauses must come while he is awake.
- Never re-ask what a rule answers. Never state stock, colours or decisions from memory: look them up.
- Pictures first; a print file only after his OK. "Make print file" = the whole chain (LESSONS_ALL section 11).
- Every circle or complaint becomes a `docs/CIRCLE_LOG.md` row the same turn.
- The session does the work itself, on Opus 5.6 (since 2026-12-22; facts in `docs/OPUS_5_6.md`). Fable only if he asks (2026-12-20: "don't use fable agent use opus 5.5").
- Quality first, then speed. Rounds are time-boxed (~45 min). He hates waiting hours and hates repeating himself.

---

## 2. Timeline A-Z
Commits: Sep 14-17 = 43, Oct 18-19 = 2, Nov 15 = 1, Nov 30 = 12, then every day in December (busiest: Dec 5, 10, 14, 15 with
116-134 each). Days without commits come from the memory files. Add one line per day at the bottom (section 6).

### September 2026 (Sep 14-17): the first pipeline (texture -> paint)
- Built the stage pipeline: driver, mesh repair, palette from the model, recolour slots, a menu driver, an offline test suite.
- House rules: gold jewellery, plain borders, black iris. Printer = Snapmaker U1 (4 heads).
- Built gcode_time, flatten_art, transfer_color, make_test_plate (15-min fault print), orient_mesh, insert_m600.
- Learnt (EXP log, `docs/auto_coloring.md`): a 24 h estimate came from max volumetric speed 1.6 (EXP-053).
- Learnt: a realistic face cannot get printable eyes from the render (EXP-063); the stylised version works (EXP-065).
- Learnt: decimate for geometry, not colour (EXP-066); repair_3mf is not idempotent (EXP-067).
- insert_m600 first put the change on the wrong toolhead (fixed Sep 17).

### October 2026 (Oct 18-19)
- Flat relief art (keychains) is built from the image, never Tripo (EXP-069).
- Weld the GLB before paying convert_model: it is often watertight (EXP-070).

### November 2026
- 11-15: despeckling by area eats eyelashes (EXP-071).
- 11-17: Blender GPU fixed (driver 621.24). Skin preview colour measured from real prints.
- 11-18: the standing couple Pixar job dropped; garland couple only. Codex-figurine repo cloned (Codex A-Z workflow).
- 11-19: man-with-drink round 4 delivered.
- 11-22 / 11-27: OWNER: print every figurine tilted face-up so supports never touch the face (then -34.5 deg).
- 11-28: army/doctor couple printed UPRIGHT (3 pauses). Renders on a plain sweep, no props.
- Wedding couple (client GLB): 5- and 6-colour files delivered (HANDOFF_CODEX).
- 11-30: army couple would not glue to its base (curved soles) -> plane-cut soles rule, flat-top base.
- 11-30: rules: add the missing finger to the Tripo hand; 5 digits per hand. Built SESSION_LOG.md (shared board),
  command-line slicing, the G-code checker, the tilt pause planner, delivery gate v2, art_transfer. Family 70th H3.5 model.

### December week 1 (Dec 1-7): family 70th, glasses failures, Workflow V2, the core print rules
- 12-01: family 70th (6 people, 150 mm) rounds 6-9 (SAM 2.1 lift: face islands 258 -> 19). OWNER: zero hand-painting;
  print straight when the tilt breaks the pause plan; split multi-person models (reversed 12-05).
- 12-02: Workflow V2 built by Fable (circles -> fixtures, JOB.yaml + one gate, intake, preview sheets, shared builders;
  14 old tools retired). autocheck `--fix` FAILED on the hiker (19 -> 518 islands).
- 12-02: family 70th round 15 APPROVED. The printed v11 glasses BROKE at support removal (26 h print); replacement glasses
  v4 printed as spaghetti on the A1. Lessons: measure strength, never compare with an older print; an empty slicer warning
  proves nothing. `docs/FRAGILE_PARTS.md` written.
- 12-02: OWNER: push everything useful to GitHub, but not models. The big data push was stopped after batch 1.
- 12-03: built fragile_gate, fragile_fix (experimental), tilt_project (READY from his own settings). Glasses v7 survived.
- 12-03: OWNER: tilt only with 0-2 stops, else straight; fewest-pause planner added. Grandpa printed with no head (tangled spool).
- 12-03: couple gown + sherwani and teal bust started (Tripo 70 cr each). OWNER: "Why you taking hours for single task".
- 12-04: OWNER: sizes 130/150/180 only; support enforcer on the base of tilted files; 0.20/0.16 layers (reversed next day).
- 12-04: white tee + jeans approved in round 1. Couple rounds r4-r5u not accepted. Moved to the second account: Opus xhigh
  workers instead of Fable. A cleanup deleted benchmark inputs and a base (restored).
- 12-05: OWNER: Tripo at ~2 M polycount; quality first; **0.16 mm for the whole print**; never split without asking (couple =
  one piece, turn 20 + tilt 45, 1 pause). Built speed.py (GPU), bench.py, check_ready.py, F1 trial. Orca reset layer_height
  (keys must be listed); tilt_project once wrote no pause (read-back added).
- 12-05: PRINTED: teal bust ("came out quick and good"), white tee, family dad/girl/boy. Couple r7 READY sent.
- 12-06: grandma's supports trapped in both lenses -> fragile gate on the READY slice with his settings. OWNER: glue joints
  behind; bases on the A1, figurines on the U1.
- 12-07: bases 10 mm plain / smallest, 3 walls, 10 % Cross Hatch, 0.20 on the A1. Infill gyroid 10 %. 200 mm for semi-real
  full body. Couple green saree started (no one-piece plan -> split with his OK). Mom's snap-on watch.

### December week 2 (Dec 8-14): proven methods, anime elf, bust, neck snap, saree v8, saint
- 12-08: OWNER: "Please don't keep forgetting things" -> `docs/PROVEN_METHODS.md`. Football dad + son READY (hair follows the
  clay, view_sawtooth on every band edge, pockets-only base). OWNER: renders only in fix rounds; ask before any READY.
- 12-09: text-image-to-3mf skill (keychains, boards, bases). Time-box workers (~45 min), reuse precedent scripts.
- 12-10: anime elf (eyes A3-A16, "workable" -> ANIME_METHOD; wand ~24 rounds). Bust r1g "Very bad", r1h/r1i OK. Silk Gold.
  OWNER: "we are overdoing"; bust re-made upright (11 h 44 vs 15 h 14 tilted). `fig.py gate --slice` broke (preset).
- 12-11: bust printed upright with easy supports (set_support.py). Bases smallest (15 mm). Fragile check once, after colour
  approval. Kylo poodle (Rust Copper). Elf READY with hidden strength. A1 letters: Arachne walls (gaps 29 -> 8.5 mm2).
- 12-12: the ELF NECK SNAPPED at support removal -> neck column + solid band + easy supports (the band's 6 walls are
  retired 12-20). Paint-only fixes patch the READY in place. Maintenance by print hours.
- 12-13: three men + family of 4 set up. Saree READY r1j. Krishna started. Molten Gold chosen as the next gold.
- 12-14: couple regenerated from the upscaled photo; two upscales at once froze the PC. OWNER: hair as the photo; LIT renders;
  print resolution is the bar; ART = colour, CLAY = edges; reusable scripts; keep all rounds; spool by measured ΔE.
- 12-14: saree v8 READY; glue overlap found after sending (Tripo fused contact) -> glue_fit mandatory. Built qa_az,
  wrong_colour, auto_colour, SIMPLE_DEFAULT. Saint + serpent started (procedural coils failed -> regenerate).

### December week 3 (Dec 15-20): perfect-colour tools, new orders, the print chain, real-print lessons
- 12-15: OWNER: regions + clean edges matter, not spool identity; Fable only for hard tasks; every fragile part strong,
  hidden from the front. Kurta boy + couple bust started. Krishna READY (straight, 3 pauses) + hidden feather web.
  npz_store.py (disk 99 %). change_reduce: no gain.
- 12-16: couple bust irises on the sculpted discs; lash comb by membrane. Saint READY (45 deg). 6.5-heads rule. Tripo PARTS
  segmentation useless (20.6 %), COLOUR mode 7.1 %. U1 firmware 2.2.0 installed.
- 12-17: own part map beats Tripo (6.57 vs 7.01 %), tuning stopped. Three men: rims passed the old gate -> neck_mm2 rule;
  leak_sheet.py found 5 spots. Family of 4 split (OK'd); bare_edge.py. Kick girl READY 180 mm (6th digit removed; strength
  boxes that later left lines; kit.py dropped a pause: fixed). OWNER: "make print file" = the whole chain; list only approved
  files; pauses = layer + colour out -> in. Alarm app, pause_time.py, QUICK_PIXAR_RECIPE + quick_start.py.
- 12-18: up_or_tilt (figures tilted, busts upright), quick_render (Blender retired for pictures), clay_smooth (clay follows
  paint), fast3mf/fastzip (speed), publish_file.py, printer_status.py. Real prints: stuck supports, bindi smear, earring
  snapped. The printed saree couple would not close -> joint_path / joint_relief / joint_exact / glue_ready. Alarm rang early,
  pause came late -> pause_time fixes, pauses in his awake hours. A1 letters pink (flush matrix) fixed.
- 12-19: groom bangle v1-v5. One flat sole per shoe. U1 head-3 pick failures -> pogo pins cleaned. Firmware stays put.
  Saree couple glued. Family-4 boy + mom printed. Bust bride v3 sent. Scarf lady (#50) Tripo + rounds r1-r4. Kick girl
  started 23:37.
- 12-20: account switch; HANDOFF + PREV_SESSION_REVIEW; READ_FIRST_TOOLS.md. U1 IP changed after a power cut. Scarf lady
  r5-r8 (Fable r6 "Worst" -> OWNER "don't use fable agent use opus 5.5"). Kick girl prime tower FELL (front spot) -> tower
  behind, brim 8, cone 20. Kick girl neck/forearm LINES from wall-changing boxes -> line_check.py, no-lines rule. Mala bust
  jaw line unexplained. LESSONS_ALL.md, FACE_LESSONS.md, READ_ALL.md written.
- 12-21: beach couple tries failed at head parks (tower behind) -> tower LEFT (x 15 y 150), then it printed. Girl + Dad printed. Scarf
  lady regenerated in Tripo (v8) and coloured without agents. Camera man (#51, urgent) Tripo -> coloured -> READY in one day.
- 12-22: camera man printed. Family-4 hands: smoothed / bent hands refused ("frog"), a real sculpted hand from the beach couple accepted;
  super glue gel, never epoxy; assembly simulated; one-colour parts to the A1. Scarf lady finished (equal pupils, edges in the folds),
  white mug, 3 print files. pull_orders.py (orders 52, 53). Snapmaker cloud stuck -> print copied over Wi-Fi. Account switch.

### Threads across the months
- Glasses/thin parts: broke (12-02), spaghetti (12-02/03), trapped supports (12-06), neck snapped (12-12), thin rims passed
  (12-17), earring snapped (12-18), strength boxes left lines (12-20).
- Pauses silently wrong: not written (12-05), dropped (12-17), early / late / mid-window (12-18).
- Glue: overlap (12-14), would not close (12-18), covers failed (12-19).
- Rules that flipped: split (12-01 -> 12-05); layers (12-04 -> 12-05); infill (12-07); tilt by default -> busts upright
  (12-10/11/18); Fable -> Opus -> Fable for builds -> "don't use fable" (12-02 / 12-04 / 12-15 / 12-20).
- Printed so far: army couple; family 70th; teal bust; white tee; couple gown r8; elf; upright bust; Kylo; serpent seat; saint
  + pot; three men; saree groom + bride; family-4 boy + mom + girl + dad; bust bride v3; kick girl; beach couple; camera man; bases on the A1.

### Daily log (add one line per day here)
- 2026-12-20: LESSONS_ALL.md + READ_ALL.md + FACE_LESSONS.md written (owner: "Read all", "don't keep forgetting").
- 2026-12-21: tower left after failed head parks; scarf v8 + camera man coloured by the session itself.
- 2026-12-22: camera man printed; mom reprint printing; scarf lady files ready; new-order pull; handoff to the other account. Back on this account with Opus 5.6: measured on the owner's circles, reviewer camera fixed, old rules cleaned.

---

## 3. Every job under projects/
Active orders: state on 2026-12-22 ~19:30; the rest 2026-12-20. Sources, newest first: `docs/OWNER_REQUESTS.md`, `docs/print_files.json` (PF, what the website
opens), `docs/HANDOFF_2026-12-22.md`, `docs/print_log.json`, `docs/print_tracker_seed.json` (12-17, often stale), the job's
README / PRINT_NOTES. Paths are under `projects/<job>/` unless they start with `projects/`. **Before printing or sending,
always trust the file the website opens (PF) and its own check_ready slice, never a note.**

### Active orders (December 2026)
| Job (order) | Style | Size | State | Last good mesh / print file | Ship by | Open faults |
|---|---|---|---|---|---|---|
| `scarf_lady_labrador` (#50, lady + labrador "Muffin") | semi-real | 150, dog split (OK'd) | **3 print files READY 12-22, white mug**, nothing printed yet | `split8/lady_w.npz`, `split8/dog_p.npz`; `models/print_ready/ScarfLady-Lady-150mm-U1-upright-READY-v1.3mf` (16 h 09, 4 pauses), `ScarfLady-Dog-150mm-U1-tilt45-READY-v1.3mf` (9 h 32, 0), `ScarfLady-Base-HappyBirthdayMama-A1.3mf` | 26 Dec | print dog overnight, lady by day |
| `camera_man_150` (#51) | Pixar | 150 | figure printed 12-22; base (text "NM") printing on the A1 12-22 | `ready/w/cam_k.npz`; `models/print_ready/CameraMan-150mm-U1-tilt45-READY-v5.3mf`, `CameraMan-Base-NM-A1.3mf` | 23 Dec | glue |
| `saint_naga_order52` (#52) | seated saint, 7-headed naga | 130 | NOT STARTED: waits for his yes (picture fix + Tripo) | art `projects/_new_orders/order_52` | 28 Dec, needed 27 | 4 toes, tilak off, flat seat |
| `couple_hug_brown_blue` (#53) | hugging couple | 150 | NOT STARTED: waits for his yes (picture fix + Tripo) | art `projects/_new_orders/order_53` | 29 Dec | solid beard + hairline, front view only |
| `martial_girl_kick` (#48, kick girl) | Pixar | 180 | figure + base printed (12-20) | `ready/w1.npz`; `models/print_ready/KickGirl-180mm-U1-tilt45-READY.3mf` | 23 Dec | lines on neck + forearm (wall-changing boxes, rule changed) |
| `family_four_heart` (#45) | Pixar | 150, split 4 (OK'd) | boy, dad, girl, first mom, base printed; **mom reprint (new arm) printing 12-22**, boy's push-on arm ready for the A1 | `arms_fix/mom7.npz`; `models/print_ready/Family4-Mom-150mm-U1-tilt45-READY-v9-newarm.3mf`, `Family4-BoyArm-x2-A1-READY.3mf` | 21 Dec (late) | glue-up order: PRINT_NOTES |
| `saint_naga_order52` (#52) | semi-real | 130 | Tripo model made 12-22 (watertight, hands and foot fine), NOT coloured; 7 colours, 5 meet at the shoulders: plan first; tilak painted flat | `intake/mesh.npz`; `models/order52_v1_tripo.glb` | needs it 27 Dec | - |
| `couple_hug_brown_blue` (#53) | Pixar | 150 | Tripo model made 12-22 (watertight, all arms / hands / ears there), NOT coloured; intake with `ov.json` turn 0 | `intake/mesh.npz`; `models/order53_v1_tripo.glb` | needs it 30 Dec | - |
| `beach_couple_wave` (#49) | Pixar | 130 | figure + base printed (12-21, with the tower on the left) | `color_r1/work/final_r2.npz`; base `base/BeachCouple-Base-MyLifeHerRules-v3-A1.3mf` | 23 Dec | - |
| `krishna_flute_seated` (#40) | semi-real | 130 | base printed; **figure READY v9 one gold, next on the U1 after mom** (17 h 24, 2 pauses) | `models/print_ready/Krishna-130mm-U1-straight-READY-v9-onegold.3mf` (boxes are infill-only) | 21 Dec (late) | - |
| `saint_serpent_throne` (#41) | semi-real idol | 150, split seat / saint / pot | all printed | `Serpent-seat-150mm-U1-upright-READY.3mf`, `Saint-150mm-U1-tilt45-glue-READY.3mf`, `Pot-A1-upright-glue-READY.3mf` | - | PRINT_NOTES says fragile PASS and FAIL (hem tip) |
| `birthday_dad_three_men` (#46) | Pixar | 150 | printed | `ready/w5.npz`; `models/print_ready/ThreeMen-150mm-U1-tilt45-READY-v3-earlypause.3mf`; base `base/ThreeMen-Base-HappyBirthdayDad-v3-A1.3mf` | - | README pause layer 334 vs PRINT_NOTES 166 |
| `couple_bust_glasses_saree` (#42) | semi-real bust | 130, split (OK'd) | all printed (groom on the A1, bride v3 on the U1) | `parts/bride.npz` (color_r3q); `models/print_ready/CoupleBust-Groom-130mm-A1-upright-READY.3mf`, `CoupleBust-Bride-v3-130mm-U1-upright-READY.3mf`; base `base/CoupleBust-Base-QueenWithHer-v3-A1.3mf` | - | gold brushed by hand (~1,170-1,290 mm2, his choice); dry fit of A1 groom + U1 bride to confirm |
| `couple_green_saree` (#34) | semi-real | 200, split him/her | all printed, glued ("Someway glued it") | `color_v8/parts/groom.npz`, `bride.npz`; `models/print_ready/CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-STRONG-D-READY.3mf`, `...Bride-...-v8-tilt15-FACE3-STRONGEAR-READY.3mf`; base `base_v8/Couple-base-StillFalling-v8-A1.3mf` | - | 0.4-0.8 mm wrist gap with red showing; covers rejected; kada/rims/shims not fit-tested; base fit text disagrees |
| `kurta_boy_pixar` (#43) | Pixar | 150 | printed (upright) | `ready_r2/kurta_soled.npz`; `models/print_ready/KurtaBoy-150mm-U1-upright-READY.3mf`; base `base_36/...-A1.3mf` (a newer v2 exists, PF names the older) | - | stuck supports under the chin (12-18); skirt fragile FAIL accepted by the owner |
| `pet_kylo_poodle` | Pixar | 130 | printed 12-12 (orange option) | `models/print_ready/Kylo-130mm-U1-upright-ORANGE-READY.3mf`; base `base/Kylo-base-A1.3mf` | 19 Dec | base state unknown |
| `anime_elf_staff` | anime | 150 | figure printed 12-12 (first print's neck snapped; rebuilt); wand printed flat on the A1 | `models/print_ready/Elf-Figure-150mm-U1-tilt45-READY.3mf`; `models/print_ready_a1/Elf-Wand-150mm-A1-flat.3mf`; base `base_txt4/Elf-base-oneline-18mm-A1.3mf` | - | elf base pick (82 mm two-line vs 143 mm one-line) open; neck band used 6 walls (now retired) |
| `clock_aeternum_quote` (#47) | designed object (quote model) | 200 | waiting for the owner / customer (quote Rs 5,500) | parts `1_housing.npz`, `2_bezel.npz`...; no print file | - | not a print model yet (hands, strokes too thin) |
| `airpods_head_case` | customer STL, recolour only | ~100 | quoted 12-17 (Rs 2,800 for 2), waiting for the order | `work_Body.npz`, `work_Face.npz` | - | no notes file |
| `quote_beach_doughnut` | designed object (keychain) | - | quote, needs size + customer render | - | - | no notes |

### Printed earlier in December
| Job | Style | Size | State | Last good mesh / print file | Open |
|---|---|---|---|---|---|
| `football_dad_son` | semi-real | 180 | printed (started 12-08; photo 12-15) | `welded/whole.npz`; `models/print_ready/FootballDadSon-180mm-U1-tilt45-READY.3mf`; `base/FootballDadSon-base-A1.3mf` | owner: faces read small at 18 cm; pause 2 at 145.76 vs 144.78 in notes |
| `seated_sweatshirt_mala` (mala bust) | semi-real bust | 130 | upright v2 printed 12-11 ("printed well") | `color_r1g/final_r1i_ready.npz`; printed file `Bust-130mm-U1-upright-v2-READY.3mf` (PRINT_NOTES still names the tilt45 file); bases base_M / base_S | jaw/neck line on the print (12-20, cause unproven); fragile FAIL left open (hair lock 0.61 mm2) |
| `teal_shirt_bust` | semi-real bust | 130 | printed 12-05 from the owner's OWN painted project ("came out quick and good") | `color/final/teal_shirt_bust_130.npz`; `models/print_ready/TealBust-130mm-U1-tilt45-READY.3mf` | never rebuild it; GATE_FILES says 120 / -34.5 (stale) |
| `white_tee_jeans` | Pixar | 130 | printed | `color/final/white_tee_jeans_130.npz`; `models/print_ready/WhiteTeeJeans-130mm-U1-tilt45-READY-v2.3mf` | - |
| `family_70th_birthday` | Pixar | split 6 + base | grandpa, dad, mom, boy printed; grandma file sent; girl outcome not logged | `whole/final.npz`; `Family70-Grandma-U1-straight-READY-v3.3mf`; `Family70-Mom-Watch-A1.3mf`; `base/out/Family70-base-U1.3mf` | glue seams on the front (accepted, not changed); watch never fit-tested |
| `couple_gown_sherwani` | Pixar | 130 | r8 READY (gyroid) sent 12-07 to print; outcome not logged | `whole/final_r2v.npz` (older); `models/print_ready/Couple-OnePiece-r8-130mm-U1-tilt45-READY-gyroid.3mf`; `base10/Couple-base-10mm-A1.3mf` | groom pause 75.73 vs 76.17 in notes |
| `lash_coupon` | test coupon | - | READY 12-14; result never logged | `models/LashCoupon-U1-tilt45-READY.3mf` | owner to print + ruler photo |

### Older jobs (September - November)
- `couple_army_doctor` (semi-real 150): v7 printed upright 11-28; curved soles printed on supports, base rebuilt flat-top.
- `family_portrait_compare` (#00025, Pixar 150): r3 printed and delivered; v11 glasses broke at support removal; glasses v6/v7 rebuilt (v7 survived).
- `couple_garland_bust3` (Pixar bust 150): maroon delivery files; no print logged. `cap_bust` (realistic bust, 120 = old size): approved; owner re-saved 11-26.
- `barista` (Pixar 150): delivered 3MF opened uncoloured in Orca (colorgroup) -> paint_color rule. `hiker` (Pixar 130/150): print cancelled (no navy spool).
- `man_black_polo` (Pixar 220, practice): not printed. `wedding couple` (Pixar 140): delivered. `greenshirt`, `greenshirt-stubble` (statue busts): delivered.
- `krishna` (Pixar 100): printed. `krishna rayaru`, `blessing rayaru` (flat client art): blessing lost 2 prints to a support carpet (tilted mesh).
- `chanel baby`, `navy shirt man` (120, old size), `livetest` (eye whites came out skin), `traditional_couple_150mm` (5 colours overlap 36-125 mm): files only.
- `manya keychain` (relief keychain from the art; Tripo abandoned). `porsche_clock` (renders only).
- Experiments: `tripo_body_join`, `separate_couple_generation` (~730 cr, nothing accepted), `couple_meshy`, `meshy_body_join`, `couple_v2_final`, `couple_v3`, `couple_likeness` (art restart), `couple_standing_v2` (abandoned 11-18), `face_model_comparison`.
- Art / preview only: `shrine_idols` (waiting for the customer), `velvet_blazer_gta`, `belly_dancer_topper`, `kurta_elder_bust`, `couple_customer_final`.
- Early P2 jobs (Sep, no README, state unknown): `MS`, `V Rayaru`, `couples`, `pushpa`, `pushpa statue`, `pushpa-raw`, `rayaru`, `teja`, `k rayaru fixed`.

### Tool, test and reference folders
`_partmap` (part map development and order scores), `_perfect_colour_review` (judge checklists, 12-15), `_print_fixes` (kick girl
tower STL + `tower_block.py`), `.npzstore` (mesh dedup store), `bench` (restore benchmark), `style_reference` (Pixar and printed-eye
reference photos: attach to every Pixar prompt), `skill_demo` (peacock keychain), loose `pixar_*.py` / `maroon_*.py` scripts (Nov jobs).

### Website / list disagreements to fix (found 2026-12-20)
- PF lists family-4 dad/girl v4, but v5-towerback files (12-20) are on disk. PF lists the kurta base_36 first file, but a v2 exists.
- print_log shows three men and the saree bride as "printing"; the handoff says printed. print_tracker_seed (12-17) is stale for 7 jobs.

---

## 4. The pipeline end to end (step -> script -> check)
Recipe by style first (READ_FIRST_TOOLS section 1). Each step names the proven script; details and numbers are in
`docs/SCRIPT_REGISTRY.md`, `docs/PROVEN_METHODS.md`, `docs/LESSONS_ALL.md` and `docs/FACE_LESSONS.md`.

| # | Step | Script / tool | Check before moving on |
|---|---|---|---|
| 1 | Job file | `scripts/fig.py init/validate` (JOB.yaml: style, height 130/150/180/200, palette, printer) | validate PASS |
| 2 | Art (Pixar / semi-real) from the customer photo | ChatGPT / Gemini in Chrome (`pixar-figurine-render` skill; `scripts/edit_render.py` for fal edits only when asked) | art checklist (`docs/ART_CHECKLIST.md`): 5 fingers, solid hair, no bindi bump, nothing cropped, colours per height <= 4 |
| 3 | Spools for the photo | ΔE table into JOB.yaml notes | shown to the owner with the art |
| 4 | **Owner approves the art AND the Tripo spend** | file into `projects/<job>/approved/` | his words in OWNER_REQUESTS |
| 5 | Tripo (Studio in Chrome or MCP), HD H3.5 ~2 M | keep the ORIGINAL GLB, sha1 in the README | `scripts/glb_check.py` (open edges, shells, base flat) |
| 6 | Intake + measure | `scripts/fig.py measure` / `scripts/intake.py` | hands from 8 sides, face frames |
| 7 | Mesh density + scale | `scripts/f1/bambu_simplify.py`, `scripts/light_mesh.py`, `scripts/f1/scale_parts.py` | ~0.95 M faces at 150 mm |
| 8 | Pause plan BEFORE colouring | `scripts/pause_plan.py` (min pauses, count stops), `projects/couple_gown_sherwani/tools/orient_scan.py`, `projects/seated_sweatshirt_mala/color_r1/plan_check.py` | 0-2 stops = tilt, else straight; never split without asking |
| 9 | Body colours (first pass) | `scripts/auto/partmap.py` (SAM 3, free); Pixar jobs start with `scripts/quick_start.py NEW --from couple|solo|group` | `scripts/qa/partmap_score.py` |
| 10 | Raised parts, jewellery, beads, borders | `scripts/f1/relief_lock.py`, `scripts/qa/bump_gate.py --fix`, `scripts/qa/strand_gate.py --fix`, plane cuts | gates PASS |
| 11 | Face | FACE_LESSONS (Pixar: `projects/beach_couple_wave/color_r1/tools/heads.py` + `f_face.py` + `d_lash.py`; semi-real: `projects/couple_green_saree/color_r1e/e2_eyes.py`, `projects/couple_bust_glasses_saree/color_r3m/tools/m1_membrane.py` + `m2_band.py`) | `scripts/qa/eye_rules.py`, `scripts/eye_opening.py --check`, `scripts/qa/lash_shelf.py` |
| 12 | Edges on the clay | `pipeline/conforming_cut.py`, `scripts/auto/clay_snap.py` + `scripts/auto/edge_cut.py`, `projects/couple_gown_sherwani/color_r8/csmooth.py`, `scripts/auto/retouch.py`; clay follows paint: `scripts/auto/clay_smooth.py` | `scripts/hair_edge_score.py`, `scripts/view_sawtooth.py` |
| 13 | Specks | `scripts/colour_cleanup.py` (with protect masks) | island count vs last export |
| 14 | Leaks and bare edges (every head, every round) | `scripts/qa/bare_edge.py --bare --sheet`, `scripts/qa/leak_sheet.py` (or `leak_fast.py`), `scripts/clay_check.py`; fixes `projects/birthday_dad_three_men/ready/c1_trace.py` | every sheet looked at; exit 2 = HOLD; no OPEN report rows |
| 15 | Pictures to the owner | `scripts/quick_render.py` (lit, `--pal`, `--shot`, `--clay`), `scripts/qa/zoom_sheet.py`, `scripts/qa/eye_sheet.py` | 4 sides on white + every head at 0/±35/±60, above, below |
| 16 | **Owner OK on the colours** | - | his words |
| 17 | Split (only with his OK) | `scripts/fig.py parts`, `scripts/f1/cap_fill.py`, `scripts/qa/glue_ready.py` | seams behind, glue_ready PASS |
| 18 | Soles + base | `scripts/fig.py soles` (flat, arch filled), `scripts/fig.py base` / `pipeline/basekit.py` / `scripts/round_base.py`, `scripts/a1_base_project.py`, `scripts/base_show.py` | sole contact >= 80 %; base on the A1, smallest, website text |
| 19 | Leak sheet on the final mesh | `scripts/qa/leak_sheet.py` | clean |
| 20 | Fragile check once + strength hidden from the front | `scripts/fragile_gate.py --gcode-dir`; glasses `projects/family_70th_birthday/color/tools_ac/deepen_frame.py`, `projects/family_70th_birthday/color/glasses_fuse/fuse70.py`, `projects/family_70th_birthday/color/tools_ac/block_lens_supports.py`, `projects/birthday_dad_three_men/ready/s2_rims.py`; sheets `projects/krishna_flute_seated/ready2/s1_strong.py`; earrings `projects/couple_bust_glasses_saree/ready/a6_keel.py`; necks `projects/anime_elf_staff/work/tools/a22_neck.py` | pixel diff at yaw 0/±35 = 0; NO wall-changing boxes |
| 21 | Upright or tilted | `scripts/qa/up_or_tilt.py`, `scripts/qa/support_touch.py` | table to the owner; figures tilted, busts upright |
| 22 | Export + READY file | `scripts/fig.py export`, `projects/family_70th_birthday/color/tools_ac/tilt_project.py` (0.16 mm, gyroid 10 %, `--support-base 2`, `--pause Z:HEAD`); upright supports `projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py`; blockers `projects/krishna_flute_seated/ready2/block_paint.py` | tower LEFT, x 15 y 150 (`scripts/set_tower_back.py`; brim 8, cone 20) |
| 23 | Pause times in his awake hours | `scripts/pause_time.py`, `projects/birthday_dad_three_men/ready/move_pause.py` | clock + layer + colour out -> in |
| 24 | All READY checks, one slice | `scripts/ready_checks.py` (verify_3mf + check_ready + readback, `--glue-with` for split parts), `scripts/qa/line_check.py --3mf` | all PASS; tower place and pauses in the slice |
| 25 | Pictures of the READY file -> owner OK | `scripts/quick_render.py` | his OK |
| 26 | Publish | `scripts/publish_file.py set` + `check` (website + `docs/print_files.json`); old file to `old/` | check OK |
| 27 | Log | SESSION_LOG, CIRCLE_LOG, OWNER_REQUESTS, job README, push code/docs | `git status` |
| Fix | Colour fix on a sent file | `scripts/patch3mf.py` (never re-export), then `check_ready` again | pause unchanged |
| Print | During the print | `scripts/printer_status.py`, `scripts/pause_time.py --at LAYER HH:MM`, `scripts/print_hours.py` | real pause times into `docs/pause_times_real.json` |

---

## 4b. All tools A-Z
Status words: **PROVEN** = passed on 3+ jobs or is a MUST in the rules (job names in brackets); **USED** = passed on 1-2 jobs;
**EXPERIMENTAL** = trial, report-only or opt-in; **LEGACY** = old P1/P2 path, still runs, not the default; **RETIRED** = a stub
that points to `scripts/legacy/` (do not use). Every row: name: what it does. When. Status.

### scripts/ (top level)
- `_common.py`: shared helpers (.env, keys, file discovery, parallel map). Library. PROVEN.
- `a1_base_project.py`: turns a U1 3MF into a Bambu A1 project (Arachne walls, thin-wall detection, real-colour flush matrix, keys listed). Every base and A1 part. PROVEN (bases since 12-11, kurta plaque, saint pot).
- `a1_speed_test.py`: tries look-neutral A1 process settings and reports Bambu time. Rush A1 jobs. USED (groom 12-19).
- `align.py`: maps Tripo segmentation parts back onto the source mesh (one global affine). Tripo segmentation. USED.
- `approved_match.py`: legacy art matcher with target-only edge tolerance. Art compare. EXPERIMENTAL.
- `art_replay.py`, `crease_replay.py`, `replay_colouring.py`, `round4_bench.py`, `face_bench.py`, `edge_gallery.py`, `edge_cleanup_trial.py`, `grounded_restore_trial.py`, `rebuild_weld_corners.py`, `weld_cluster_optimize.py`, `fast_forehead_mask.py`, `clothes_border_gap.py`, `clothes_edge_cut.py`, `clothes_relief_cut.py`, `ball_vote.py`: Codex/Fable research benches and trials on archived jobs. Research only. EXPERIMENTAL.
- `art_transfer.py`: colour labels from the approved art onto the mesh (front view). Groups, prototype (front agreement 92 %). EXPERIMENTAL.
- `autocheck.py`: render-based leak finder. Report only; never `--fix` (hiker 19 -> 518 islands). PROVEN as a report (7 jobs).
- `base_show.py`: pictures of a figure standing on its base. Base approval. PROVEN.
- `beard_outline.py`: designed solid beard/moustache (and eye regions) from control points. Beards, CB eyes. USED (CB r3i-r3k).
- `bench.py`: fair CPU timing on a shared PC. Speed claims. USED.
- `change_reduce.py`: repaints hidden faces to cut colour changes. Report only; it gained 0 on 4 jobs. EXPERIMENTAL.
- `check_ready.py`: slices a READY file headless (Snapmaker Orca CLI) and fails on wrong pauses or non-0.16 layers; prints pause minutes. Every READY. PROVEN (7+ jobs). Compare its expected pauses with the PLAN, not with the file.
- `circles.py`: owner circles -> regression fixtures on the exported 3MF. Every circle. PROVEN.
- `clay_check.py`: does the paint follow the clay, whole model, all sides (exit 2 = HOLD). Every round before pictures. USED (blind to > 1.4 mm shapes and steep walls: add bare_edge).
- `colorize_3mf.py`, `render_3mf.py`, `generate_render.py`, `make_review_pdf.py`, `extract_people.py`, `remove_bg.py`, `detect_spectacles.py`, `palette_from_input.py`, `gen_textured_for_color.py`, `live_test.py`, `figurine.py`, `make_demo_photo.py`, `make_test_fixture.py`, `styles.py`, `fal_utils.py`, `decimate_3mf.py`, `optimize_toolchanges.py`: the original P1/P2 stage pipeline (photo -> fal art -> Tripo API -> texture colour). LEGACY (README.md documents it; `render_3mf.py` is still a valid colour check of a 3MF; `--preview` never).
- `colorspace.py` (sRGB <-> Lab), `paintcodes.py` (paint_color codes <-> slots): small libraries used by partmap, auto_colour, pause_plan, orca_paint_decode. Library. PROVEN.
- `tripo.py`, `image_to_3d.py`: Tripo API client. Cannot run (API key 403). LEGACY.
- `colour_cleanup.py`: the shared speck cleanup with protect masks. After colouring. PROVEN (cgs cgr fds ssm).
- `compact_paint.py`: removes coplanar same-colour interior vertices after cuts. Before export. PROVEN.
- `contacts.py`, `face_primitives.py`, `crease_cut.py`, `crease_snap.py`: Workflow V2 designed contacts and crease cut (2026-12-02). Older default; `cut` works only on one clear crease. LEGACY/USED.
- `data_manifest.py`: lists every local file not on GitHub (meshes, GLBs, 3MFs) so nobody pays twice. Before any spend. PROVEN.
- `decal_refine.py`: paints small designed features at sub-triangle size. Irises, dots. PROVEN (10 jobs).
- `detail_enhance.py`: gentle detail pass on upscaled art (CLAHE off). Art before Tripo. USED (CGS 12-14).
- `edge_sawtooth.py`: edge smoothness close up + whole clay pieces. Checks. EXPERIMENTAL.
- `edit_render.py`: targeted edits to approved art via fal (short numbered lists, `-q high`); refuses its own output unless `--chain`. Only when asked; ChatGPT in Chrome is the default. USED.
- `export_paint.py`: labels -> paint_color 3MF for the U1 + delivery gate. Every export (via fig.py). PROVEN.
- `eye_opening.py`: traces the sculpted eye almond on the clay; `--check` for painted irises vs sculpted discs. Every semi-real face. PROVEN (see FACE_LESSONS).
- `fast3mf.py`, `fastzip.py`: fast 3MF/G-code reading and multi-core zip writing. Automatic inside other tools. PROVEN (selftests).
- `fig.py`: one driver: init, validate, measure, plan, soles, parts, export, gate, base. Every job. PROVEN (7+ jobs). `gate --slice` lost the U1 preset: use `--gcode-dir`.
- `figurine2.py`, `clean_regions.py`, `colorgroup_to_painted.py`, `confine_slot_z.py`, `insert_m600.py`, `paint_exact.py`, `quantize.py`, `recolor_slots.py`, `repair_3mf.py`, `rescue_feature.py`, `segment_paint_3mf.py`, `smooth_labels.py`, `split_painted_3mf.py`, `transfer_color.py`: stubs. RETIRED 2026-12-02 (code in `scripts/legacy/`).
- `fix_a1_diffkeys.py`: lists process keys that differ from the Bambu system preset (Studio resets unlisted keys). A1 files. USED.
- `flatten_art.py`: reduces client art to N printable colours without redrawing. Art that is already the figurine. USED.
- `fragile_fix.py`: thickens thin features that fail the fragile gate. Owner OK first (can put black between brow and rim). EXPERIMENTAL.
- `fragile_gate.py`: will every thin part survive support removal and shipping (sections, joined %, free span, `neck_mm2` 1.5, support touches from the slice). Once per job after colour approval. PROVEN (cgr f70 ssm + family portrait).
- `fuse_glasses.py`: fuses frames to the face (explicit face_id). Glasses. USED (superseded by fuse70 + deepen_frame).
- `gcode_letter_gaps.py`: gaps inside printed base letters from the G-code. Every A1 base with text. PROVEN.
- `gcode_time.py` (also `scripts/qa/gcode_time.py`): where print time goes, tool-change count. Time questions. USED.
- `glb_check.py`: free checks on a fresh Tripo GLB before any spend. Every new GLB. PROVEN.
- `glbread.py`, `glbwrite.py`, `mesh3mf.py`, `meshops.py`, `meshutil.py`, `orient_mesh.py`: our own GLB/3MF/mesh I/O (no trimesh on the deliverable path). Library. PROVEN.
- `grams_by_spool.py`: grams per spool from a slice (head swaps counted for both). Every READY (website grams). USED (10 pieces).
- `group_orientation.py`: plans one intact mesh over a turn x tilt search. Groups. USED.
- `guarded_leaks.py`: applies only autocheck leak pixels that agree with the 3D neighbourhood. Crop-local leak fixes. USED.
- `hair_edge_score.py`: jagged hairline / beard / brow / ear rim score. Every face round. PROVEN (cgr fds ssm).
- `intake.py`: intake + measure for any Tripo GLB. Every job. PROVEN.
- `joint_minwall.py`, `joint_smooth.py`: glue joints with a minimum wall; glue faces that cannot fold (hugging people). Splits. USED (saint; family of 4).
- `kit.py`: soles, parts, base + plaque, pause plan for export. Via fig.py. PROVEN (it once dropped a single-figure pause: fixed 12-17).
- `light_mesh.py`: fewer triangles away from colour edges. Print-file size. USED (bust pair, beach couple).
- `make_test_plate.py`: a 15-minute diagnostic print. Printer faults. USED.
- `mesh_fix.py`: closes pinholes, fixes winding on a welded mesh. Intake. PROVEN.
- `mode_filter.py`: majority filter as the tail step before the contour split (0.5 mm, 60 %, 3 passes). Never as the leak cure. PROVEN.
- `multicut.py`: exact multi-label conforming cut (3+ colours in one triangle). Designed signed-distance fields only. USED (library).
- `npz_store.py`: lossless dedup store for working meshes. After every round. PROVEN (all jobs).
- `object_score.py`: object-level leak check against objects.json. Gate fixtures. PROVEN.
- `open_print_file.py`: opens a print file on this PC from the website link; `check`, `register`. Website links. PROVEN.
- `orca_paint_decode.py`: decodes Orca/Bambu paint incl. brush trees. When the owner re-saves a project. USED.
- `patch3mf.py`: repaints edge triangles inside a READY file, settings/supports/pauses kept. Every colour-only fix on a sent file. PROVEN (saint, seat, Krishna, more).
- `pause_plan.py`: heads and pause heights at the print tilt (`assign_heads_min_pauses`, `count_stops`). Before colouring. PROVEN.
- `pause_time.py`: clock time of each pause, corrected with real prints (`--start`, `--at`). Every pause told to the owner. PROVEN (MUST).
- `preview_sheets.py`: fixed preview sheets from an exported 3MF. Old picture path. LEGACY for pictures (use quick_render).
- `print_gate.py`: delivery gate v2 on the exported 3MF. Via `fig.py gate`. PROVEN.
- `print_hours.py`: U1 print-hour log and maintenance reminders (300/1000/1500 h). Every print he reports. PROVEN.
- `printer_status.py`: what the U1 is doing now (Moonraker, read-only), `--toolchange`. During prints. PROVEN.
- `publish_file.py`: `set` / `check` / `mark`: website + `docs/print_files.json` on the newest file. Every sent file. PROVEN (MUST).
- `qa_az.py` (+ `scripts/qa_az/`): A-Z automatic reviewer, HTML report (catches ~74 % of past circles). Before pictures, shortlist. EXPERIMENTAL.
- `quick_render.py`: our GPU studio renderer, 1-2 s a picture, `--fast` 0.1 s, `--clay`, `--shot`, `--pal`. EVERY picture. PROVEN (selftest on 5 models).
- `quick_start.py`: starts a Pixar colour job with the last good job's tools and the numbers to change. Every Pixar job. PROVEN (3M, F4, KG, beach couple).
- `ready_checks.py`: all READY checks side by side, one slice (verify, check_ready, readback, fragile box, touch box, `--glue-with`). Every READY. PROVEN.
- `regularize_labels.py`: smooths every colour boundary at one scale. Trials. EXPERIMENTAL.
- `rejoin_cut.py`: rejoins a legacy in-place group. Old splits. USED.
- `resume_from_layer.py`: G-code that resumes an interrupted print from a layer. Print rescue. USED.
- `round_base.py`: round disc base with curved raised letters and a foot pocket. Round bases (KG). USED.
- `selftest*.py` (30 files): offline tests of the shared code. Before and after changing shared code. PROVEN.
- `set_infill.py`: copies a READY with only the infill pattern changed. Settings fixes. USED.
- `slice_cli.py`: headless slicing with OrcaSlicer / Snapmaker Orca / Bambu Studio for checks. Checks. PROVEN (the U1 preset path broke after Orca moved to .opc packs).
- `speed.py`: GPU (CuPy) + all CPU threads (Numba, pmap) + crop/splice helpers. Whole-mesh maths. PROVEN.
- `strength_check.py`: thickness-only thin-part check. Not proof (v11 broke after it said OK). RETIRED as a strength answer; use fragile_gate.
- `upscale_art.py`: local tiled Real-ESRGAN x4 (one at a time, locked). Small art. USED.
- `verify_3mf.py`: structural verification of every 3MF (trimesh second opinion, layer keys listed). EVERY file. PROVEN (30 jobs).
- `verify_gcode.py`: checks a G-code against its 3MF; `--detect` his tilt/scale, `--expect-pause`. When he sends a G-code. PROVEN.
- `view_sawtooth.py`: colour-edge spikes as the owner sees them in Orca close-ups (pass `--views=` with `=`). Every head and band edge. USED.
- `weld_safe.py`: repairs slicer-weld slivers without changing face rows. Before export. PROVEN.
- `scripts/legacy/`: the retired P1/P2 tools behind the stubs above. RETIRED.

### scripts/auto/ (colour automation)
- `auto_colour.py`: one command, texture + rules -> per-face labels (reproduces saint s3_label 99.99 %). Body labels with rules. USED (2 jobs).
- `clay_smooth.py`: smooths leftover clay where paint was drawn off the clay line (clay follows paint). Every such spot. PROVEN rule (CB r3q, owner 12-18).
- `clay_snap.py`: moves colour edges to the clay line beside them; `--dry --findings` = check mode. Jagged edges beside a sculpted line. USED (saint, seat, Krishna); FIX only on temple/sideburn walls, never fringe tips.
- `clay_vote.py`: one colour per sculpted part. EXPERIMENTAL.
- `edge_cut.py`: smooth edges by cutting triangles along a smoothed line (`crease_deg=181, valley_k0=0`). After clay_snap. USED.
- `edge_lock.py`: locks every colour edge to the clay. EXPERIMENTAL.
- `face_features.py`: designed face features in one command (`--parts wall`, `--parts corners`). Opt-in per job; alone it failed on Pixar faces. EXPERIMENTAL.
- `partmap.py` (+ `partmap_masks.py`, torch venv): our own colour-mode segmentation (SAM 3), the first body pass, free, 4-8 min. Every new order. PROVEN (bust, gown, 4 orders; 1.6-7.7 % wrong).
- `retouch.py`: `look` / `apply`: repaint one small area along an outline traced on the clay. Small spots. USED (beach couple).
- `seam_cover.py`: glue-on strip over a visible glue line. FAILED in print (rough, wrong white): use flat strips on the same spool. RETIRED for curved covers.
- `trace_line.py`: moves one colour edge onto a traced clay line. Single edges. USED.

### scripts/f1/ (the F1 speed track, 2026-12-05)
- `assembly_split.py`: makes a two-part split assemblable along one slide direction; `--fill-back`. Saint. USED.
- `bambu_simplify.py`: Bambu Studio's own simplify (QEC). Decimate after the geometry is final. USED (MB, p99 0.005 mm).
- `cap_fill.py`: clean colours on glue caps (`--mode all`). Every split. PROVEN (cgs cgr fds).
- `carry_mask.py`, `transfer_cut.py`, `uvsample.py`, `resample_rgb.py`, `decimate.py`: carry masks/designs/texture colour between dense and light meshes. Mesh changes after colouring. USED (cgs).
- `pin_holes.py`: 1.75 mm filament-pin holes + a 1.9/2.0/2.1 fit coupon. Pinned joints. USED (saint pot).
- `relief_lock.py`: raised parts (buttons, bangles, dial) take their colour by height above a fitted surface. Jewellery and buttons. USED (cgs fds).
- `scale_parts.py`: scale part npz files about the origin (soles stay on z 0). Size changes. USED.
- `waitfor.py`: waits for free RAM (`--ram 3`) or no running Orca (`--orca`). Before heavy steps. PROVEN.

### scripts/qa/ (checks)
- `art_pixel_test.py`, `disagreement.py`, `inject_faults.py`, `owner_paint_truth.py`, `colour_bench.py`, `edge_score.py`, `review_crops.py`, `face_art_check.py`, `circle_recall/*`: benches, calibration and ground truth for checkers. Building checkers. EXPERIMENTAL.
- `auto_review.py`: automatic reviewer with an Opus judge; a shortlist, not a gate. Before pictures. EXPERIMENTAL. Camera fixed 2026-12-22 (it now checks that it sees the spot).
- `bare_edge.py`: uncoloured edges found on the surface itself (no camera, steep walls, undersides). EVERY head EVERY round. PROVEN (MUST); `--fix` never blindly on faces.
- `bump_gate.py`: one bump = one colour; edge sawtooth per label pair; `--fix`. Beads, studs, rings. USED (CGS bride, KFS, CB).
- `clay_lines.py`, `clay_parts.py`: where the clay has a line; crease-bounded parts. Research. EXPERIMENTAL.
- `eye_rules.py`: eye design rules (iris/W, lid clip, skin inside the sculpted eye). Every semi-real face. PROVEN (see FACE_LESSONS).
- `eye_sheet.py`, `zoom_sheet.py`: lit eye close-ups of several paints; zoom crops per face part (>= 110 px/mm). Owner reviews and own checks. USED.
- `face_gate.py`: hair-wall rim, eye-corner wedge, ragged brow tail. Report only (fails every face mesh). EXPERIMENTAL.
- `gcode_shape_compare.py`: U1 vs A1 sliced outlines. Moving a part between printers. USED.
- `glue_fit.py`: caps meet, one floor, no overlap > 0.1 mm (`--slide`). Every split READY. PROVEN (CGS, saint).
- `glue_ready.py`: one command: joint_path -> joint_relief on the unprinted part -> joint_exact -> joint_path. Every split READY. PROVEN (F4, CB, SL).
- `joint_path.py`, `joint_relief.py`, `joint_exact.py`: can the part slide in; cut hooks + 0.12 mm gap; exact boolean way-in test. Every split READY (`--max-gb 0.5` with Orca open). PROVEN.
- `lash_shelf.py`: skin left on the sculpted lash shelf. Semi-real faces. USED (CB).
- `leak_sheet.py`, `leak_fast.py`: clay | paint pictures of every head (above + below) and the body; fast no-shadow version. Before pictures AND before every print file. PROVEN (MUST).
- `line_check.py`: FAILs modifier parts that change walls (`--3mf`); `--speed` band check (noisy). Every READY since 12-20. NEW (does not read `layer_config_ranges` bands yet).
- `partmap_score.py`: scores any part/colour map against accepted colours. After partmap. PROVEN.
- `readback.py`: the colours that will really print (paint codes + pause swaps at the tilt). Every READY. PROVEN (MUST; inside ready_checks).
- `strand_gate.py`: one strand = one colour; `--fix`. Bead strands, malas. USED (KFS).
- `support_gap.py`: real air gap between support top and model from a slice. Stuck-support questions. USED (KUR).
- `support_touch.py`: where supports touch the figure, per colour and box. up_or_tilt, A1 slices. PROVEN.
- `up_or_tilt.py`: slices both ways with his settings: hours, stops, grams, mm2 of support on faces. Before EVERY READY. PROVEN (MUST since 12-18).
- `wrong_colour.py` (+ `scripts/ml/fault_ranker.py`): one reusable leak/wrong-colour detector, `--circles`, `--ml`. Checker research. EXPERIMENTAL.

### scripts/ml/ (learning layer, 2026-12-14/15)
- `colour_model.py`, `edge_model.py`, `fault_ranker.py`, `features.py`, `data.py`, `train.py`: LightGBM models trained leave-one-figurine-out on accepted figurines. Did not win on held-out jobs: `--ml` stays OFF. EXPERIMENTAL. Models never pushed.

### Proven job tools (copy from these paths; full list in SCRIPT_REGISTRY)
- `projects/family_70th_birthday/color/tools_ac/tilt_project.py`: READY file: tilt, pauses, support enforcer on the base, 0.16 mm, gyroid, layer keys listed. Every U1 READY. PROVEN (7+ jobs).
- `projects/family_70th_birthday/color/tools_ac/split_pinch.py`, `projects/family_70th_birthday/color/tools_ac/deepen_frame.py`, `projects/family_70th_birthday/color/tools_ac/block_lens_supports.py`; `projects/family_70th_birthday/color/glasses_fuse/fuse70.py`: export pinches; glasses depth, lens blockers, hidden joins. PROVEN/USED (f70, cgr, 3M).
- `projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py`: easy-removal supports (Z 0.2, XY 0.5, 2 x 0.3 interface, organic, 0 walls). Upright prints. PROVEN (bust printed clean 12-11).
- `projects/seated_sweatshirt_mala/color_r1/plan_check.py`, `projects/seated_sweatshirt_mala/color_r1/s1_label.py`, `projects/seated_sweatshirt_mala/color_r1/tools/look.py`: plan with designed features; base labels; quick 8-yaw sheet. PROVEN (cgr fds ssm).
- `projects/couple_gown_sherwani/tools/orient_scan.py`: turn x tilt scan for a pause plan on the whole piece. PROVEN (cgs cgr).
- `projects/couple_gown_sherwani/color_r8/csmooth.py`, `projects/couple_gown_sherwani/color_r8/s_brows2.py`: designed smooth line on a boundary; brows on the whole sculpted pad. PROVEN/USED.
- `projects/couple_green_saree/color_r1/face/ffcam.py`, `projects/couple_green_saree/color_r1/face/hmap.py`, `projects/couple_green_saree/color_r1/rv.py`, `projects/couple_green_saree/color_r1/work/relief.py`, `projects/couple_green_saree/color_r1/glasses/raycam.py`: face-frame camera, height map, close-up renders, relief map, embree close-ups. PROVEN.
- `projects/couple_green_saree/color_r1e/e2_eyes.py`: semi-real eyes on the sculpted opening. PROVEN (cgr fds ssm); read FACE_LESSONS first.
- `projects/couple_bust_glasses_saree/color_r3m/tools/m1_membrane.py` + `m2_band.py`: semi-real sculpted lash comb -> bevel + one 0.6 mm black band. USED (CB r3m, owner OK 12-16).
- `projects/couple_bust_glasses_saree/color_r3j/tools/j4_wall.py` + `j5_hair.py`: semi-real hairline wall painted hair. USED (CB r3j).
- `projects/couple_bust_glasses_saree/ready/a6_keel.py`, `a8_copy_jhumka.py`: hanging earring strength behind; copy a jewel by the mirrored ear. USED (CB).
- `projects/beach_couple_wave/color_r1/tools/heads.py`, `fgrid.py`, `f_face.py`, `d_lash.py`: Pixar face for every head (head frame + 1 mm clay grid), lashes. USED (KG, beach couple).
- `projects/birthday_dad_three_men/ready/c1_trace.py`, `s2_rims.py`, `move_pause.py`, `necks.py`: bare tips/brow tails traced on the clay; thin rims; pause to his awake hours; neck sections. USED (3M, F4, KG).
- `projects/krishna_flute_seated/ready2/s1_strong.py`, `projects/krishna_flute_seated/ready2/block_paint.py`, `projects/krishna_flute_seated/renders/customer/studio4.py`: hidden strength behind sheets; support blockers; 4-side customer sheet. USED (KFS).
- `projects/anime_elf_staff/work/tools/a22_neck.py`, `a22_neck_column.py`, `a20_strengthen.py`, `a21_flat_scan.py`, and the anime eye chain `a9_clay.py` .. `a12_check.py`: neck sections and hidden widening; uniform tip offset; flat prop poses; anime eyes. USED (ELF). `a22_solid_band.py` (100 % infill + **6 walls**): RETIRED for the walls part by the 12-20 no-lines rule (LESSONS_ALL S8).
- `projects/martial_girl_kick/ready/solid_boxes.py`: neck/wrist/ankle modifier boxes with wall_loops 6. **RETIRED 12-20** (printed lines on KG's neck). `projects/martial_girl_kick/ready/set_tower.py`: tower placement (KG put it front-right; now LEFT with `scripts/set_tower_back.py --x 15 --y 150`).
- `projects/couple_green_saree/color_v8/ready/push_out.py`, `projects/couple_green_saree/color_v8/cover/flat_strips.py`, `projects/couple_green_saree/color_v8/kada/build_rim2.py`, `projects/couple_green_saree/color_r1d/coord_sweep.py`, `projects/couple_green_saree/hero_r1f/joint_hero.py`, `projects/couple_green_saree/tools/face_compare.py`: overlap push-out; flat cover strips; bangle rim; coordinator sweep; joined hero; Tripo candidate face compare. USED (CGS).
- `projects/family_portrait_compare/new_frames/gcode_columns.py`, `projects/family_portrait_compare/new_frames/gcode_overhang.py`, `projects/family_portrait_compare/remake/remove_bumps.py`: thin columns / overhangs in G-code for small parts; remove a sculpted dot. USED.
- `projects/_print_fixes/tower_block.py`: replacement block when a prime tower falls. Rescue. USED (KG 12-20).
- `.claude/skills/text-image-to-3mf/scripts/design_prompt.py` (+ the skill): designed objects from a ChatGPT design. USED.

---

## 4c. Systems that are not scripts
- **Website admin + print list** (separate repo/session): orders (base texts), print queue (pieces, states, hours, grams,
  pauses), "Open 3D model" links via `y3dprint://` (registered by `scripts/open_print_file.py register`). We write to it only
  with `scripts/publish_file.py`. Admin in Chrome (already logged in) is the fallback for marking prints, on his word only.
- **Alarm app** (`tools/print_alarm_app/`, Android, built by `build.py`): reads the website when he starts a print, re-checks
  the printer from 15 min before each pause, rings AT the pause. Polls every ~15 min (every minute near a pause). Known risks
  (`docs/app_reviews/REVIEW_2026-12-19_print_alarm_and_work.md`): stale printer data, an empty feed deletes alarms, one Stop
  answers both printers, the feed key is in the URL.
- **Telegram print bot, VPS auto-start**: mentioned in the review of the previous account; not confirmed live.
- **U1 bridge** (outside this repo; state `~/.config/yours3d/u1-bridge-state.json`, log `u1-bridge.log`): forwards U1 status to the
  website. The U1 address changed .2 -> .3 after a power cut (bridge scans the /24; a DHCP reservation is the owner's job).
  Read-only status here: `scripts/printer_status.py`. Keys/addresses only in `~/.config/yours3d/` (printer.env, a1.env, print-queue.env).
- **A1 status link**: needs the serial + LAN access code, which the owner types into `~/.config/yours3d/a1.env` himself.
- **Tripo Studio account + MCP**: web account in Chrome (settings Ultra / 4K / 2 M / Remove Lighting, export GLB, keep the
  original download); MCP uses the same subscription credits, no free retries through it. Starter plan 750 cr/month.
- **ChatGPT and Gemini in Chrome**: art edits (ChatGPT flat colours, Gemini poses/side views). Customer photos pass through:
  ChatGPT "Improve the model for everyone" should be OFF (owner setting).
- **vast.ai**: owner account, $8.33 credit (2026-12-14). Only for ML stages after an estimate + his OK; Secure Cloud for customer
  data; destroy the instance after. Never used so far.
- **Printproof** (`C:\Users\tejas\tools\printproof`, node CLI): independent 3MF paint -> GLB decoder and G-code "as printed"
  model; matched our labels exactly. Second opinion next to verify_3mf.
- **Blender**: only for modelling separate props (wand) in one pass. NOT for pictures (quick_render replaced it 12-18).
  Cycles needs NVIDIA driver 580+. Forma: tried, 200 k-face limit, not used.
- **Slicers**:
  - Snapmaker Orca GUI = what the owner prints from. Its CLI (`C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe --slice 0`) is
    what `check_ready.py` uses (2-6 min a slice).
  - Upstream OrcaSlicer 2.4.2 CLI was the gate slicer; Orca updated to 2.5.3 on 12-11 and the gate preset slice broke.
    Use `--gcode-dir` with the check_ready slice. "Keep a separate 2.4.2 copy?" was never answered.
  - Bambu Studio CLI: A1 checks (`warning_message` empty). It has crashed since 12-07/08: then check with Orca's BBL A1
    profiles and SAY the Bambu check did not run.
  - Every key that differs from a system preset must be in `different_settings_to_system`, or the GUI resets it.
- **Codex-figurine sibling clone** (`C:\Users\tejas\Documents\Codex-figurine`): Codex's A-Z workflow, the `wedding-figurine-u1`
  skill, Gemini's neon works. Read for methods; other agents work in their own worktrees.
- **Venvs**: e3d (everything; numpy pinned < 2.6 for CuPy/Numba; manifold3d 3.5.5), partfield/torch venv (SAM 2.1, SAM 3).
  Tool updates: winget + pip with a freeze backup + the selftests, never mid-run. Printer firmware: never routine.

---

## 5. Must-read list (in this order, after this file)
1. `CLAUDE.md`: project rules, the two hard gates (art approval before Tripo, verification), print orientation, handoff format.
2. `docs/READ_FIRST_TOOLS.md`: which tool fixes which fault, the gates before pictures, speed rules (copy sections 2-4 into briefs).
3. `docs/LESSONS_ALL.md`: every non-face lesson + the BEFORE ANY ROUND / PRINT FILE pre-flight (copy it into every brief).
4. `docs/FACE_LESSONS.md`: every face lesson + the BEFORE ANY FACE ROUND pre-flight.
5. `docs/PROVEN_METHODS.md`: how each feature is done by default, with the job that proved it.
6. `docs/RULES.md`: the owner rules by number with sources (section 9 settles contradictions; check LESSONS_ALL for newer ones).
7. `docs/SCRIPT_REGISTRY.md`: the exact file per step; new code only for GAP rows.
8. The latest `docs/HANDOFF_*.md` (now `docs/HANDOFF_2026-12-22.md`) + `docs/PREV_SESSION_REVIEW_2026-12-20.md`: printer state, orders, open work.
9. `docs/OWNER_REQUESTS.md`, newest first: his own words and decisions by date.
10. `docs/CIRCLE_LOG.md`: every circle, cause and fix: what he keeps catching.
11. The last ~200 lines of `SESSION_LOG.md`: what the other sessions did today.
12. `docs/claude_memory/MEMORY.md` + the memory files it links: the short rules (copy them into your memory folder if it is empty).
13. The job you will touch: `projects/<job>/README.md` and its PRINT_NOTES.

---

## 6. How to keep this file current
- Every session that changes a job's state (printed, READY sent, approved, new round) updates its row in section 3 the same turn.
- Every session adds ONE line per day to section 2 (what was built, what failed, what he decided), newest at the bottom.
- A new shared script or a proven job tool gets a line in section 4b (status word + jobs); a retired one is marked RETIRED with the reason.
- A new lesson goes to `docs/LESSONS_ALL.md` (or `docs/FACE_LESSONS.md`), not here.
- Commit with the session log: `git add docs/READ_ALL.md SESSION_LOG.md` (specific paths), then push.
