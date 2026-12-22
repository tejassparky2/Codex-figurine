# LESSONS_ALL: every non-face lesson, one checklist (2026-12-20)

> Owner 2026-12-20: "Please don't keep forgetting what we already know and fixed with hours. Please read all .md ... Not only
> eye every .md". FACE lessons (eyes, iris, lashes, brows, teeth, hairline) are in **`docs/FACE_LESSONS.md`**. This file is
> everything else. Built from every .md in docs/ (incl. claude_memory/), CLAUDE.md, RULES, PROVEN_METHODS, SCRIPT_REGISTRY,
> FRAGILE_PARTS, CIRCLE_LOG, OWNER_REQUESTS (all 839 lines), SESSION_LOG (grepped), the skills and the project notes.
>
> Row format: rule | taught by (job, date) | owner's words | proven script (path checked 2026-12-20) | check that proves it.
> **RETIRED** = replaced by a newer rule (reason given). **[MULTI]** = said in several docs with different words: the
> wording here is the one to use. Newest owner rule wins. Job keys: KG kick girl (martial_girl_kick), CGS couple_green_saree,
> CB couple_bust_glasses_saree, F70 family_70th_birthday, F4 family_four_heart, 3M birthday_dad_three_men, KFS
> krishna_flute_seated, SST saint_serpent_throne, ELF anime_elf_staff, KUR kurta_boy_pixar, MB seated_sweatshirt_mala,
> FDS football_dad_son, SL scarf_lady_labrador, GS couple_gown_sherwani, WT white_tee_jeans, TB teal_shirt_bust.

## 0. PRE-FLIGHT: BEFORE ANY ROUND / BEFORE ANY PRINT FILE (copy this block into every worker brief)
1. Read the job README + its OWNER_REQUESTS lines + its CIRCLE_LOG rows first. Some gaps are his wishes (Krishna: moustache must NOT join the beard).
2. Never state stock, colours or past decisions from memory: `docs/filament_seed.json`, job README, `docs/OWNER_REQUESTS.md`. Name the job back. Change ONLY what was asked.
3. Precedent table: each feature -> its row in PROVEN_METHODS / SCRIPT_REGISTRY / FACE_LESSONS. New code only for a GAP. ~45 min box, picture at ~20 min, max 2 tries per method.
4. The session does the work itself (owner 2026-12-21/22), Opus 5.6. Fable only if the owner asks (2026-12-20). If he asks for a worker: Opus. Copy READ_FIRST_TOOLS sections 2-4.
5. Grey clay first: the CLAY decides every edge, the ART decides which colour. Paint moved off the clay to match the art -> `scripts/auto/clay_smooth.py`.
6. Pause plan BEFORE colouring: count every designed colour per height at the print tilt (`scripts/pause_plan.py` min-pause + `count_stops`). Tilt only with 0-2 stops. NEVER split without his OK.
7. Every round, before any picture: `scripts/qa/bare_edge.py` on EVERY head, `scripts/qa/leak_sheet.py` (above + below), `scripts/clay_check.py` (exit 2 = HOLD), whole-body sweep. No OPEN report rows. Never apply `bare_edge` labels blindly on faces.
8. Pictures: `scripts/quick_render.py` LIT, spool colours, white background, 4 sides + every head at 0/±35/±60, above, below. `--fast` only for own looks.
9. Print file only after his OK on the pictures. "Make print file" = the whole chain below, unasked.
10. Chain: leak_sheet on the final mesh -> fragile check ONCE -> strengthen hidden from the front (pixel diff yaw 0/±35 = 0) -> `scripts/qa/up_or_tilt.py` report -> `tilt_project.py` (0.16 mm, gyroid 10 %, 3 walls, enforcer on the base, blockers on faces/lenses) -> pauses in his awake hours (`scripts/pause_time.py`) -> prime tower LEFT (`scripts/set_tower_back.py --x 15 --y 150`), brim 8, cone 20.
11. Strength boxes / bands must NOT change walls (`scripts/qa/line_check.py --3mf` PASS). Infill-only.
12. `scripts/ready_checks.py` (verify_3mf + ONE check_ready slice + paint readback; `--glue-with` for split parts) -> look at the slice: tower place, pauses, lost branches.
13. Pause notes = clock time + layer + colour OUT -> IN. Never a toolhead number.
14. Never rebuild a file he painted or started; colour fixes patch the READY in place (`scripts/patch3mf.py`). Bases: A1, smallest, text from the website, never ask.
15. Report = row table (done / not done + number or picture + reason) and which checks really ran ("not opened in Orca GUI"). Then `scripts/publish_file.py set` + `check`, SESSION_LOG, CIRCLE_LOG row per circle, push code/docs only.

---

## 1. Art / ChatGPT / Gemini
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| A1 | Fix the art BEFORE any Tripo spend: 5 fingers per hand, solid hair/beard (no wisps, studs, speckle), nothing cropped, plain clothes with borders only. | ART_CHECKLIST; F70 4-finger palms; KG 6th digit 12-17 | "Just reduce the side of beard" (12-03) | - | art checklist ticked; fingers counted again on the mesh (8 views) after intake |
| A2 | Bindi, tilak, kaala tika, mole, raised dots, sindoor: remove from the art before Tripo, paint flat after. Make a customer version with it. | CGS, MB, KFS, F70 | "Keep same as photo and only remove red dot" (12-08) | `projects/family_portrait_compare/remake/remove_bumps.py` (if Tripo still sculpts one) | no bump on the clay sheet |
| A3 | Art edits go through ChatGPT in Chrome, every edit from the pristine approved image (chained edits degrade). Short numbered deletion list. Not fal, not local recolour. | TB 12-03, CGS 12-07, MB 12-14 | "Why fal use chatgpt in chrome"; "Use chatgpt your edits not good" (12-14) | `scripts/edit_render.py` (refuses its own output unless `--chain`) | diff vs the original: only the asked part changed |
| A4 | Change only what was asked in an art fix (earrings changed with the nath). | CGS 12-14 | "Why earrings changed? I said only for nose ring" | - | side-by-side before/after |
| A5 | Use the real customer photo as the main reference; measure jewellery and hair against it. Hair follows the photo (no fixed style). | CGS 12-14 | "use real photo as main reference"; "there is no fixed rule for hair" | - | RULES 3.7 |
| A5r | **RETIRED**: "bride hair always jasmine veni, no bun" (replaced 12-14 by A5). | | | | |
| A6 | Couples facing each other / groups: front + back views only, each from the approved front in a fresh chat; check every arm and hand. [MULTI: RULES 3.8, ART_CHECKLIST, memory chatgpt-side-views] | F70, AD, couple_garland 11-20..12-01 | - | - | back view traced hand by hand vs the front |
| A7 | Multiview for a single figure: Gemini keeps the pose, ChatGPT gives flat colours; name the camera for each side; drop any view that changed; owner approves the set before Tripo. | KFS test 12-18, SL 12-19 | "Yes, Gemini pose then ChatGPT flat colours let's try on next model" | - | overlay each view on the front |
| A8 | Semi-real flatten must keep the real face ("start from my ORIGINAL ... keep the semi-realistic style"). Check the head is not compressed. | SL 12-19 | "Her head seems compressed?" | - | head width ratio vs the original |
| A9 | Side/bust prompts: "keep the same pose, head angle and expression; do NOT turn to the front". | MB 12-08 | - | - | - |
| A10 | Standing semi-real couples of ANY size: 6.5 heads tall, slightly wider body, shown beside a natural version; owner picks before Tripo. | 12-16 | "Not 200mm any size couple try bigger head but realstic one" | - | RULES 3.12 |
| A11 | Size by face: 130 / 150 / 180 mm (+200 mm semi-real full body). Never 120. Say the head size before Tripo. [MULTI: RULES 9.12, CLAUDE.md, JOB_SPEC_TEMPLATE still says 120 = stale] | 12-04, 12-07, 12-15 | "We don't do 120mm our options are 130 150 180" | `scripts/fig.py validate` | JOB.yaml height_mm in {130,150,180,200} |
| A12 | Count colours per height on the ART before Tripo (4 heads); simplify, or offer the customer 2 options. | CGS 12-07 (6 colours, 5 at one height), SST, MB | - | `scripts/pause_plan.py` | colours per height <= 4 |
| A13 | Spool = measured ΔE2000 from the customer photo, shown as a table before approval. Never by name. | CGS 12-14 (Grass Green ΔE 46, 2 h wasted), KG 12-17 | "why did you suggested grass green at first waste of 2 hour print"; "again grass green" (12-15) | `scripts/grams_by_spool.py` (grams); ΔE table in JOB.yaml notes | RULES 4.2b table in the job |
| A14 | Remove the art's base when our base is made separately; no extra base when the art has a plinth. | F4 12-17, SST 12-14 | "remove base as we will be doing it seperate" | - | - |
| A15 | One AI upscale at a time, tiled. CLAHE off (carves eye bags). ESRGAN rejected (broke teeth); AuraSR ok. | CGS 12-14 (PC froze), FDS 12-08 | "Only run 1 upscale at a time" | `scripts/upscale_art.py`, `scripts/detail_enhance.py` | lock file; one GPU job |
| A16 | Designed objects (keychains, signs) start from a ChatGPT flat-vector design; never a plain box + text. Letters >= 0.45 mm stroke; nearest-confident fill. | 12-09 | "Make beautiful things not simple like this use chatgpt for image" | `.claude/skills/text-image-to-3mf/scripts/design_prompt.py` | - |
| A17 | Do not change the Studio art prompts (website render.ts) without asking. | RULES 1.5 | - | - | - |

## 2. Tripo spend and generation
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| T1 | No spend without his yes for THAT spend; approved art in `approved/` is the only input. Use the free retry when a face is off. | CLAUDE.md gate; 12-03..12-19 | "Go on"; "let's go for free retry" | - | his words in OWNER_REQUESTS |
| T2 | Save every task id at once; keep the ORIGINAL GLB (sha1), never re-export; look in DATA_MANIFEST before paying again. | CLAUDE.md; TB, KFS | - | `scripts/data_manifest.py` | GLB sha1 in the job README |
| T3 | H3.5 HD (Ultra, ~2 M polycount, 4K, Remove Lighting) costs **70 cr** (a plain Generate showed 55 cr on 12-18) [MULTI: RULES 1.4 says 60 = stale]. ~4-6 min usually; can hang 75-80 min and refund. | CGS, MB, KG, SL, SST 12-15 | "Tripo gives model in 5-6 minutes" (12-14) | - | credit log |
| T4 | Generate at ~2 M polycount, never < 1.5 M; reduce locally later. | F1 12-05 | "also reduce the polycount in tripo while generating" | `scripts/f1/bambu_simplify.py` | face count at intake |
| T5 | Compare candidate models with the art (face ratios, smile); regenerate if both fail. A shape change needs a new model (procedural coils rejected). | CGS 12-07, SST 12-14/15 | "if both failed regenerate"; "make 4 side image and regenerate in tripo" | `projects/couple_green_saree/tools/face_compare.py` | measured ratios table |
| T6 | Studio PARTS segmentation is useless for colour (20.6 % wrong): never pay for it. COLOUR mode (40 cr, ask) = 7.1 % wrong, usable first pass. Our partmap is free and as good. Segmentation is a part map only; the print stays one piece. | CB 12-16 | "i don't want a1 setup of seperate parts" | `scripts/auto/partmap.py` | `scripts/qa/partmap_score.py` |
| T7 | Never Tripo for flat relief keychains (image relief instead); Tripo cannot rebuild cropped figures. | EXP-069 | - | text-image-to-3mf skill | - |
| T8 | Never join two separately generated people (~730 cr, nothing accepted); never graft a head on a body. | RULES never-retry; EXP-078 | - | - | - |
| T9 | Weld the GLB and count open edges before paying convert_model (often watertight). | EXP-070 | - | `scripts/glb_check.py` | open edges = 0 |
| T10 | A customer's own model is recoloured only, never remade. | AirPods 12-17 | "don't make from scratch just change color" | - | - |

## 3. Intake / mesh repair
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| I1 | Intake: weld, delete floating shells, check the auto-turn and that the base is flat (a 1.03 deg tilted mesh made a support carpet and lost 2 prints). | KR, ELF, MB | - | `scripts/intake.py`, `scripts/glb_check.py` | open edges 0, shells 1, base tilt 0 |
| I2 | Look at every hand from 8 sides after intake. Extra digit: harmonic membrane + distance-weighted smoothing. Missing finger: add it to the Tripo hand. Never SDF hands or procedural re-poses. | KG 12-17; F70 11-30 | - | job README (KG) | 8-view hand sheet |
| I2b | **Count arms, hands and ears of EVERY person from BEHIND and between the bodies**, on the GLB before accepting it and on every split part before its print file. A stub or a broken elbow = tell the owner with a picture and use the free Tripo retry; never write "no fault found" from 4 whole views. | family of 4, 12-22 | "where boy's other arm why so much faults in this model" | F70 arms were whole and reviewed with him | back view + a cut-open view between the people |
| I2c | Missing arm on a printed part: a push-on forearm with a socket the shape of the stub (+0.2 mm, open where another body sits), pushed on from behind. Hand = the person's OWN other hand mirrored; an adult's open hand shrunk onto a child was refused. A filler between two broken ends was refused: rebuild the whole arm. | family of 4, 12-22 | "Please revert boy palm you made worst" | - | `projects/family_four_heart/arms_fix/arm_pieces.py`, `mom2.py`, `grip.py` |
| I2d | Joining a sculpted hand to a new arm: change the section gradually (`loft`, 2.5-3.5 mm), never cut flat + tube (a ring he circled at once). Start the new arm ABOVE a lumpy elbow, inside the clean upper arm, and overlap the join 0.15 mm proud. Look at CLAY close-ups of elbow + wrist from behind and both sides before sending. | family of 4, 12-22 | "Fix it smooth it" | flat cut at the wrist; new arm only from the elbow | `arms_fix/arm_pieces.py` (loft, exact), `mom2.py`, `look4.sh` |
| I2e | A hand moved onto another body: COUNT the fingers seen from behind before sending (4 + thumb). Find the yaw from which the donor hand shows its back (`hand_view.py`, 8 views), turn that side to the viewer (`own_hand.py seat`), never let fingers sink into the body. Tripo leaves a WEB between fingertips and whatever the hand rested on: trim it (columns lower than 0.6 x the finger beside them; 0.82 only at one named tip, a global 0.82 ate the thumb). |
| I2f | Disk: check `df -h /c` before a long round. `npz_store.py pack` on old work folders gave 20 GB back with nothing lost (2026-12-22, 0.3 GB free stopped a build). Slicer output (`plate_1.gcode`, `sliced.3mf`) is the only class safe to delete by pattern: "old 3mf outside print_ready" also catches `Family70-Grandpa-U1.3mf`, the template of every READY file. |
| I2g | New arm = ONE smooth taper: interpolate the radius with Pchip (straight steps leave a line at every knot), join the hand over >= 7 mm, smooth the whole skin elbow to wrist in one pass. Rounding by opening eats thumbs: limit it to the finger ends. quick_render looks slightly DOWN: a spot 20 mm nearer the viewer shows ~2 mm lower than it is, so read positions from the mesh, never from the picture. |
| I2h | Cleanup guard: `docs/print_files.json` files are keyed `JOB/PIECE` in ONE flat dict (`files["kylo/base"]["file"]`). A guard that read it as two levels protected 0 files and said nothing. Every guard prints how many files it knows and stops at 0. Printed or not = the website queue (`publish_file.web()`, piece `state`). |
| I2i | Hand on a back / shoulder / waist = take one that Tripo SCULPTED LYING ON A BODY, never a fist, a hanging hand or a built one laid flat (5 rounds lost on the family of 4). First look in our own GLBs: beach couple (his right hand on her waist, whole wrist + forearm), three men (arm across the back), family 70th (mom on the boy's shoulder). Tool: `projects/family_four_heart/arms_fix/wrap_hand.py`: it unrolls the hand from the round body (height over the cloth + arc length) and lays it on the new one, `Wrap((x, z), turn, size, mirror)`; left hand = mirror. |
| I2j | A thumb or finger that vanishes = look for ANOTHER step that reaches it (the upper-arm blend was not limited in x and ate every thumb; each round then "repaired" the thumb instead). Compare the field before and after each step before changing the hand. |
| I2k | A small push-on part (hollow end): stand it on the hollow end, visible side free, two copies (one spare + slower layers cool better), blocker painted INSIDE the hollow end, 0.15 mm more play where supports touch, same head as the neighbour's skin (`export_paint.py --to-slot`). `ready/r7_arm.sh`, `arms_fix/arm_block.py`, `arm_relief.py`. |
| I2l | REPRINT of a printed piece: own website key (`family-4/mom-reprint`) and own 3MF object name (f4-mom2); `publish_file set` on the printed key never makes it "ready" again. Tower clear of the model: judge with `scripts/qa/plate_map.py`, not `set_tower_back.py --check` (false overlap, wipe moves). |
| I2m | GLUE + SHIPPING check for every split model: `scripts/qa/glue_strength.py` (glue area by gap, safety) + thinnest cut of each limb (`arms_fix/arm_sections.py`). A limb hovering over the partner: fill the air behind it, inside its silhouette (`arms_fix/strong_arms.py`) = thicker + more glue, invisible. Glue faces on the DOWN side of an already printed tilted part carry support scars: give about 0.30 mm there, 0.16-0.25 everywhere else. |
| I2o | GLUE = SUPER GLUE OR GEL, NEVER EPOXY (owner 2026-12-22: "I always use super glue or super gel never epoxy don't assume"). Target = family_70th, printed and glued well: middle gap per joint 0.14 / 0.21 / 0.23 / 0.27 mm (`scripts/qa/glue_room.py`, same tool for every model). Thin parts (hands) get hidden glue pockets 0.3 mm deep, >= 1.3 mm from any visible edge, never on the thinnest cut (`arms_fix/glue_pockets.py`). ONE clean way in per joint is enough ("What is use of making slide in more direction?"); prove it with `scripts/qa/assembly_sim.py` (whole assembly in the real order, +-0.1 mm print error) and `scripts/qa/printed_fit.py` (the slice's own outer walls against the neighbours). |
| I2n | Two silent tool traps: a step that refuses an existing output behind `| tail` (use `set -o pipefail` + rm first; compare the face count in the file with the mesh), and a gate that passes with "0 thin features" (0 found = not read, never a pass). |
| I3 | Tripo fuses people where they touch (up to 1.18 mm inside): carve before any split. | CGS 12-14 | - | `projects/couple_green_saree/color_v8/ready/push_out.py` | `scripts/qa/glue_fit.py` |
| I4 | Mesh density for colour ~0.95 M faces at 150 mm (same edge length at other sizes), each part < 1 M; decimate only AFTER the geometry is final. [MULTI: PROVEN P3 0.95 M vs RULES 8.7 / F1.md "never below 1.4 M": use P3, the newer and printed one; 1.4 M is the Tripo-side floor] | F1 12-05, MB, ELF | - | `scripts/f1/bambu_simplify.py` | Hausdorff p99 <= 0.005 mm |
| I5 | One exact cut, never chained cuts; export with MICRO 0.0003 + split_pinch + drop_micro_bodies; check weld degenerates. | AD, CGS, F70 | - | `scripts/weld_safe.py`, `projects/family_70th_birthday/color/tools_ac/split_pinch.py` | `scripts/verify_3mf.py` 0 degenerate |
| I6 | manifold3d needs an explicit face_id (as_original scrambles colours); after a union weld by merge_from/merge_to. | F70 12-02, EXP-084 | - | `scripts/fuse_glasses.py` | colours unchanged after the union |
| I7 | Never Orca Repair a painted file; repair_3mf is not idempotent; never PyMeshFix small parts. | EXP-067, KR | - | - | - |
| I8 | 3MF readers parse attributes by name (paint_supports broke a `v1=` reader); after modifier boxes, gate the file from before the boxes. | F4 / KG 12-17 | - | `scripts/fast3mf.py` | - |
| I9 | Separate props (wand, staff) are modelled in Blender in one pass from the reference, with the fit kept; never numpy rounds on the Tripo prop; keep Tripo's prop sculpt and replace only the stick when asked. | ELF 12-10/11 | "make in blender od forma" | Blender bpy | - |
| I10 | Fill a hollow back solid (Narasimha way). | SST 12-14 | "we fill it with snake back" | `scripts/f1/assembly_split.py --fill-back` | - |
| I11 | Pack meshes after every round; never delete old rounds (training data). | 12-14, 12-15 (disk 99 %) | "Why you won't color and fix in same model and always copy" | `scripts/npz_store.py pack` | disk free |

## 4. Body colouring and part map
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| C1 | First body pass = our part map (SAM 3, free, 4-8 min GPU, 2-8 % wrong). Prompt names = palette names. No more tuning (piece vote / vote weights gave nothing). | bust 12-17, 4 orders 12-18 | - | `scripts/auto/partmap.py` | `scripts/qa/partmap_score.py` (read "left out") |
| C2 | Pixar jobs: quick recipe (first pictures 22-37 min). Semi-real: SIMPLE_DEFAULT (body 1 pass, face 1 pass, one render round). | 4 jobs 12-17; 12-14 | "today's colors were quick and good please save this" | `scripts/quick_start.py NEW --from couple|solo|group` | first pictures time |
| C3 | Reuse scripts that passed on >= 3 models; every circle becomes a detector class, not a per-model script. One chain script per job. | 12-09, 12-14 | "use script which passed atlest 3 models"; "no new script unless strong need" | `docs/SCRIPT_REGISTRY.md` | report lists the script per step |
| C4 | Colour from shape, not texture: the texture is evidence only (it lies about sculpted parts). Jewellery, buttons, bangles, mala by shape (relief, ring fits). | F70 r14, CGS, MB, KFS | "you don't need art you can just see art colors and trace geometry" (12-14) | `scripts/f1/relief_lock.py` | object compare by eye vs the art |
| C5 | One sculpted bump (bead, stud, nail) = one colour, underside too; one strand = one colour. | CGS bride 12-15, KFS 12-15 | "so many color leaks uncolored parts which i did manually" | `scripts/qa/bump_gate.py`, `scripts/qa/strand_gate.py` (`--fix`) | gates PASS |
| C6 | Regions + clean edges matter more than spool identity, but the LOAD LIST names the real spool. | 12-15 | "even if art has gold and model as silver it won't matter" | - | - |
| C7 | Render colours from the spool palette (pal.json), never the npz rgb. Studio light ~25 % brighter: scale to the measured spool. | SST/KFS 12-16, AirPods 12-17 | "white in the eyes is not at all visible with your render" | `scripts/quick_render.py --pal` | - |
| C8 | Every colour choice must keep the pause plan (a 5th colour at one height = no plan). Colour swaps to fit the plan only with his OK. | FDS 12-08 (watch -> orange), KFS, 3M | "Orange watch"; "Silver works" | `scripts/pause_plan.py` | stops <= 2 |
| C9 | Filters on a group stay inside each person; protect masks for every designed feature; speck cleanup per person. | PLAYBOOK 12-01, F70 | - | `scripts/colour_cleanup.py` | protect array passed |
| C10 | Hidden faces recoloured to save colour changes gained nothing (0 of 2,588 slots). Don't re-try. | KFS 12-15 | "reduce useless color changes and time" | `scripts/change_reduce.py --report-only` | report hidden_only = 0 |
| C11 | Before writing a rule, pick the faulty pixel and print its label (5 rules once built on a wrong diagnosis). | F70 | - | `projects/couple_gown_sherwani/color_r7/pick.py` | - |
| C12 | Customer-red buttons may print white and he paints them; gold: Silk Gold now, Molten Gold next (sealed). | ELF 12-10, 12-13 | "make it white will paint red"; "I decided molten gold" | - | filament_seed.json |

## 5. Edges / leaks / bare edges / clay follows paint
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| E1 | Every edge on the sculpt crease (conforming cut); where there is no crease, a DESIGNED smooth line (plane cut / csmooth). [MULTI: RULES 4.6, PROVEN C1, memory clay-is-the-target, clean-edges] | F70 r14, GS r6 12-05 | "So much jagged please follow the clay geometry" (12-10) | `pipeline/conforming_cut.py`, `scripts/auto/clay_snap.py --reach .9 --skeleton .7` + `scripts/auto/edge_cut.py` | `scripts/hair_edge_score.py`, `scripts/view_sawtooth.py` |
| E2 | Clay follows paint: paint drawn to the art but off the clay line -> smooth the leftover clay; check past both ends and the side facing the partner. Short lines on curved surfaces (a long line dented 0.39 mm). | CB r3q 12-18 | "if any painted to match art our of clay then clay must be smoothed" | `scripts/auto/clay_smooth.py` | `quick_render.py --clay` past both ends |
| E3 | Leak + bare-edge check on EVERY head EVERY round and on the mesh INSIDE every print file (also after any geometry fix). Approved colours do not replace it. | 3M 12-17, F4 12-17, SL 12-20 | "Please always check for uncolored edges and color leak before giving print file"; "Not checking uncolored edges correctly you and tool also?" | `scripts/qa/leak_sheet.py`, `scripts/qa/bare_edge.py --bare --sheet` | every sheet looked at (SL rounds left them "NOT looked at") |
| E4 | `bare_edge` is a finder, not a fixer: never apply its labels blindly on faces or designed features (KG face got worse; SL hairline ragged). Fix real strips by tracing on the clay. [CONFLICT: READ_FIRST_TOOLS row 1 still says "`--fix`"] | KG 12-19, SL 12-20; PARTMAP | - | `projects/birthday_dad_three_men/ready/c1_trace.py` | look at yaw 0/±90/above after the fix |
| E5 | `autocheck --fix` / global fixers make the views fight (hiker 19 -> 518 islands): measure only; fix one leak at a time, crop-local. | hiker 12-02, F70, GS | - | `scripts/autocheck.py` (report only), `scripts/auto/retouch.py look/apply` | island count vs last export |
| E6 | `clay_check` before pictures (exit 2 = HOLD); it is blind to shapes > 1.4 mm and walls > 60 deg, hence bare_edge too. | CGS 12-14 | "our auto detector not catching?" | `scripts/clay_check.py` | exit code |
| E7 | 0 leaks is necessary, not sufficient: whole-body sweep at >= 40 px/mm, all yaws, 35 deg above/below, every band edge (collars, sleeves). Close-ups at 110 px/mm for faces (60 hid faults). | FDS 12-08, CGS 12-14 | "see pixel by pixel every edges all 3 dimensions" | `scripts/view_sawtooth.py`, `projects/couple_green_saree/color_r1d/coord_sweep.py` | sweep sheet |
| E8 | No OPEN rows in the round report before READY or before "fixed" pictures; every round (even eye-only) ends with the whole-body sweep. | CGS r1j 12-14 | "So many uncolored edges so many colors leaks even on dress" | - | report open rows = 0 |
| E9 | Every owner circle -> CIRCLE_LOG row (words, cause, fix, why our check missed) + a fixture the checks must flag. | 12-04, 12-18 | "Always log all circles and fix i say so we can automate it" | `scripts/circles.py`, `scripts/qa/circle_recall/` | fixture flags before, passes after |
| E10 | A drawn + protected line is never re-checked by snap/apply/islands: re-check it against the clay, also from above (she looks down). A front 2-D polygon paints hidden faces of a turned head: restrict to visible faces. | SL 12-20 | - | - | above view |
| E11 | Fix only what a 0.4 mm nozzle / 0.16 mm layer prints; list sub-resolution leftovers. | 12-14 | "Do what 0.4mm nozzle and 0.16 layer can print" | - | - |
| E12 | Grazing faces smear front-camera designs: fix the sides in a head-cylinder map or revert grazing faces. Check yaw ±35/±60/±90, not only the front. | GS 12-04 | "Why you did good on family and bust model why struggling for this?" | `projects/couple_gown_sherwani/color/r5/cylmap.py` | side close-ups |
| E13 | Hems/stripes/pause boundaries: plane cuts BEFORE the contour split, gaps >= 1.0 mm at pause boundaries; contour split `--iter 0 --t-iter 4` (10 on garments), never `--iter >= 2`. | Gemini method, PLAYBOOK | - | `scripts/mode_filter.py` (tail only) | pause gap >= 0.5 mm |
| E14 | Never undo an accepted region: keep the accepted mesh as a fixture (changed accepted colour = 0 mm2). | ELF A11 | - | - | diff vs accepted mesh |
| E15 | Review renders: no coloured light bounce (white beside orange read as a leak). | F4 12-17 | - | `HERO_BOUNCE=0` | - |

## 6. Glasses, jewellery, fragile parts and strength
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| S1 | Never answer "strong enough?" by comparing with an earlier print: measure, reinforce, measure again. | v11 glasses broke 12-01/02 | "So the glasses are still strong as grandpa right?" (12-03) | `scripts/fragile_gate.py` | numbers per feature |
| S2 | Fragile check ONCE per job, after he approves the colouring, on the READY file's own slice with his settings (supports anywhere, 0.16). [MULTI: CLAUDE.md fragile section reads "every file", 12-02 = older; 12-11 wins] | bust 12-11; grandma 12-06 (88+105 support moves in lenses) | "Only after model coloring is approved by me" | `scripts/fragile_gate.py --gcode-dir` (the `--slice` preset is lost since Orca moved to .opc packs) | gate rows PASS |
| S3 | Strengthen EVERY fragile FAIL by default, hidden from the front; prove "hidden" with a pixel diff of lit renders at yaw 0/±35 (= 0 px), back view shows it. Ask only if it would show. | KFS feather 12-15, ELF neck 12-12 | "everything should be strong in all models and look same from front" | `projects/krishna_flute_seated/ready2/s1_strong.py` | pixel diff 0 |
| S4 | Glasses: deepen rims from behind (level stretches only), hidden joins (not at outer ends, nothing through a lens), lintel + lens blockers, fragile gate on the READY slice. Thin-section floor `neck_mm2` 1.5 joined or not. NOT `fragile_fix.py` without his OK. | F70 12-02/03, 3M + F4 boy 12-17 | "I want glass stronger so it never break" (12-08) | `projects/family_70th_birthday/color/tools_ac/deepen_frame.py --depth-level`, `projects/family_70th_birthday/color/glasses_fuse/fuse70.py`, `projects/family_70th_birthday/color/tools_ac/block_lens_supports.py`, `projects/birthday_dad_three_men/ready/s2_rims.py` | weakest section >= 2.7 mm2 (PROVEN S1), 0 support touches in lenses |
| S5 | Join thin frames to SKIN only (joins to lashes made blobs); no skin fins under frames. An arm join > 1.7 mm inward shows through the lens. | F70 12-02, 3M 12-17 | - | `fuse70.py` | look through the openings |
| S6 | Separate small parts: lay flat, walls not pins; an empty slicer warning proves nothing. | glasses v4/v5 12-02/03 | - | `projects/family_portrait_compare/new_frames/gcode_columns.py`, `projects/family_portrait_compare/new_frames/gcode_overhang.py` | 0 thin columns, overhang PASS |
| S7 | Big-head (chibi/anime) figures: measure the bare neck, widen it only where hidden, easy supports, cut supports under the head with flush cutters holding the head. | ELF neck snapped 12-12; KG 12-17 (first reading was the chin) | "make neck or any strong should not snap while removing support on shipping" | `projects/anime_elf_staff/work/tools/a22_neck.py`, `projects/anime_elf_staff/work/tools/a22_neck_column.py`; `projects/martial_girl_kick/ready/necks.py` | neck mm2 before/after |
| S8 | **Strength boxes / bands must NOT change wall_loops or any wall/perimeter/seam setting**: the outer wall splits where the box face cuts the skin = a printed line (KG neck + forearm). Infill-only, or none. **This RETIRES the "6 walls" part of the chibi-neck band** (`projects/anime_elf_staff/work/tools/a22_solid_band.py` 100 % infill + 6 walls, used on ELF and KUR) until a print shows a 6-wall band leaves no line. Krishna v4 still has 4 wall-changing boxes (fix it in the remake). | KG print 12-20; MB jaw line (cause unproven) | "Please don't do lines like this check everything before giving to me" | `scripts/qa/line_check.py --3mf` (FAILs wall-changing modifier parts; does NOT yet read `layer_config_ranges` bands: check those by hand); `projects/martial_girl_kick/ready/solid_boxes.py` = the old box tool | line_check PASS + outer wall unbroken in the G-code at face/neck heights |
| S9 | Hanging earrings: fuse to neck/cheek/hair behind, or print separately and glue; "thickened invisibly" snapped. Strength only BEHIND, hangs straight, never a visible block, never leaned back. | 200 mm bride print 12-18; CB jhumka 12-18 | "Earrings came off"; "it should be hidden from front and front should look like art" | `projects/couple_bust_glasses_saree/ready/a6_keel.py` | front outline diff ~3 %, link mm2 |
| S10 | Painted dots >= 2.2 mm round (1.4 x 1.1 smeared). Nose stud < ~1.5 mm will not print. | bride 12-18, KG | "the bindi you draw didn't printed well" | - | dot size in the report |
| S11 | Nath / nose ring / fingers / strips: fused, section >= 1.9 mm2, no free span. | CGS 12-07 | "make it stronger and deeper" | - | section measured |
| S12 | Copy a jewel to the other side by fitting the MIRRORED other ear, not ear+cheek ICP (4 mm in front). | CB 12-19 | "please compare from opposite ear" | `projects/couple_bust_glasses_saree/ready/a8_copy_jhumka.py` | - |
| S13 | Bangle/rim follows the cuff ring outline all round (5 versions). | CGS groom 12-19 | "Looks half cut just follow his cloths gold round" | `projects/couple_green_saree/color_v8/kada/build_rim2.py` | - |
| S14 | Convex tips: one uniform 0.22 mm offset; thickness-driven growth folded the walls. Free hair locks fused only behind their front silhouette. Props: wand prints flat, no supports. | ELF 12-11, MB 12-11 | "It should print flat without support" | `projects/anime_elf_staff/work/tools/a20_strengthen.py`, `projects/seated_sweatshirt_mala/color_r1g/fuse/fuse_lock.py` | - |

## 7. Soles / bases / glue fit / splits
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| G1 | Several people = ONE PIECE as Tripo made it. Pause + swap before any split; turn x tilt scan; split only for big models or when no plan exists, and only after he says yes. [MULTI: CLAUDE.md, RULES 5.6, memory; WORKFLOW_V2 / README Stage 6 / HANDOFF_CODEX still show splitting as a normal step = stale] | GS 12-05 | "who said you to split never split before asking me" | `projects/couple_gown_sherwani/tools/orient_scan.py` | his yes quoted |
| G1r | **RETIRED**: "split per person and glue on the base" (12-01), replaced 12-05. | | | | |
| G2 | Split = the family-of-6 way: every seam BEHIND (shown on front/3-4/back with lines before printing); glue_ready + `--glue-with` PASS; tell him which side each part slides in. Never tiny curved covers, never another printer's spool, never sanding. Split into the fewest pieces. A resting contact (dog's mouth on the biscuit) is not a glue joint: both glue to the base. | CGS 12-18/19; F4 12-17; SL 12-20 | "make sure next time this don't happen so much headache family 6 was better"; "I don't want to do sanding" | `scripts/qa/glue_ready.py` (joint_path -> joint_relief -> joint_exact), `scripts/qa/glue_fit.py`, `scripts/qa/joint_path.py` (`--max-gb 0.5` when Orca is open), `scripts/ready_checks.py --glue-with` | free ways in per joint (target 31-102 like family 6), glue gap 0.27-0.81 mm, exact PASS |
| G3 | Glue fit at rest is not enough: test the way in + 0.12 mm gap (the saree bride could not seat). | CGS 12-14 then 12-18 | "Couples don't seems to fit glue well" | `scripts/qa/joint_relief.py` | joint_path PASS |
| G4 | Glue faces: one identical flat cut on both parts, coloured like what surrounds them; caps with `cap_fill --mode all`. | F70 boy 12-06 | - | `scripts/f1/cap_fill.py` | seam sheet |
| G5 | Pins: print a fit coupon first; pins 1.75 x 9 mm in 2.0 mm holes. Shaped glue joint for the saint, pin only for the pot. Super glue or gel, never epoxy (owner 2026-12-22). | SST 12-14/16, CGS | "Ok add but should fit perfectly" | `scripts/f1/pin_holes.py` | coupon fits |
| G6 | Soles: ONE flat sole per shoe, arch filled to the floor, no heel step; plane cut <= 1.5 mm (more needs his OK) until >= 80 % contact. Kneeling poses cannot reach 80 %: say so. NOTE: arch fill is not yet in the shared sole cut. | shoes print 12-19; CGS 12-07; KG (2.0 mm = 67 %) | "Fron now on don't make shoes like this let shoe be flat" | `scripts/fig.py soles` | contact % per sole, view from below |
| G7 | Bases ALWAYS on the A1; smallest (15 mm tall, ~2.8 mm rim, letters 7.5 mm); text only (no heart unless asked); text from the website orders tab, never ask. | 12-06, 12-11, 12-17/18, 12-20 | "bases always goes to bmabu lab A1 and figurine U1"; "Always go smaller shorter"; "All base text from website are always correct don't ask" | `scripts/fig.py base`, `pipeline/basekit.py`, `scripts/round_base.py` (`--rim 18.5` for "little space"), `scripts/base_show.py` | base drawing to him with sizes |
| G8 | A1 base file: Arachne + thin-wall detection, 3 walls, 10 % Cross Hatch, 0.20 mm, every changed key in different_settings_to_system, flush matrix from the REAL colours (>= 600 mm3 into white), letters >= 0.9 mm stroke, long text = 2 lines on an 18 mm base, letters reach 1 mm into the disc. | elf plaque 12-11, kurta plaque 12-18 | "Still letters not printing much better" | `scripts/a1_base_project.py`, `scripts/gcode_letter_gaps.py` | Bambu warning empty (or say the Bambu CLI did not run), letter gaps mm2 |
| G9 | Foot pockets within 1.5 mm of the floor, cut from the figure as it stands (0.8-1.0 mm deep); no pads or posts for a raised toe. A regenerated model voids the old base: check soles vs pocket. | FDS 12-08; CGS base_v8 | "I don't want pad just do the same as another leg" | `scripts/fig.py base` | soles inside the pocket |
| G10 | Bust plaque faces the ART view; render yaw sign is opposite to model-turn sign. | MB 12-11 | - | `projects/seated_sweatshirt_mala/base/fit_view.py` | - |
| G11 | Owner asking is not owner confirming (base pockets 12-06, plaque on the wrong base 12-19). | | - | - | his explicit yes |

## 8. Orientation: tilt vs upright, supports, enforcers, blockers
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| O1 | Tilt ~-45 deg face up only when the tilted print needs 0-2 STOPS (minimising planner); 3+ = straight. Pauses always computed at the print tilt. [MULTI: CLAUDE.md, RULES 5.1/5.2a, PROVEN F1, memory; -34.5 deg in WORKFLOW_V2 / PLAYBOOK / COLOUR_CHAIN / pipeline README and "0-1 stop" in ACCEPTANCE.md = stale] | F70 12-03 | "more then 2 pause let it print straight"; "2 stops: tilt" | `scripts/pause_plan.py` (`assign_heads_min_pauses`, `count_stops`) | stops at the tilt |
| O1r | **RETIRED**: -34.5 deg (until 12-03); "2 stops = ask" (12-03 evening); "tilt every figure" (bust printed clean upright 12-11). | | | | |
| O2 | Before EVERY READY: slice both upright and tilted, report hours + supports on faces + his pick. Default: full figures TILTED, busts UPRIGHT. When time matters, the faster angle. No turn unless a pause needs it. | 3M 12-18; bust 12-10/11; SST 12-16 | "Always check upstairs or tilted and report me"; "tilted better bust bust upright of previous model printed well"; "why its rotated when no pause" | `scripts/qa/up_or_tilt.py`, `scripts/qa/support_touch.py` | table in the report |
| O3 | Every tilted file gets a support ENFORCER painted on the base/soles. | bust 12-04 | "for tilted models always paint support like this" | `projects/family_70th_birthday/color/tools_ac/tilt_project.py --support-base 2.0` | paint read back |
| O4 | Upright: easy-removal supports (top/bottom Z 0.2, XY 0.5, 2 interface layers x 0.3, organic tree, 0 walls) + blockers on face, front hair, hands, lenses, pin holes. Supports on the face are allowed upright only if they come off clean. | bust 12-11; KFS, KUR, ELF | "let supoort be in face but easy to remove and no mark" | `projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py`, `projects/krishna_flute_seated/ready2/block_paint.py` | `scripts/qa/support_touch.py` |
| O5 | Stuck supports: top Z 0.2 rounds to one layer on ~13 % of contact; 0.28 + spacing 0.5 is NOT proven; he declined the test piece: do not offer it again; keep the current settings. | KUR chin 12-18 | "The stubborn supports like this sticks hard" | `scripts/qa/support_gap.py` | - |
| O6 | Match HIS tilt (from his screenshot or G-code: match each head's Z range within ~0.3 mm); pause windows hold only at the exact rotation; a turn baked into the 3MF means `--turn 0` at READY. | bust 12-11; F70 grandpa -43.6/11.0 | "not tilited as i showed you in scrennshot" | `scripts/verify_gcode.py --detect` | - |
| O7 | Props don't inherit the figure tilt: scan flat poses. A strength fill that would show through a slit becomes a support blocker instead. | ELF wand 12-11; KFS hem 12-15 | - | `projects/anime_elf_staff/work/tools/a21_flat_scan.py` | - |
| O8 | Check "potentially lost branch" warnings; cut supports with flush cutters, never twist. | FDS, F70 | - | `scripts/check_ready.py` (warns), then `scripts/qa/float_check.py` on the slice | - |

## 9. Pauses and alarms
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| P1 | Plan pauses FIRST: count every designed colour (eye whites, bindi, nath, earrings) per height at the tilt before colouring. More than 4 colours at one height = no plan: offer merge / tilt change / upright. | CGS 12-07/08 (nath + bindi + whites = 3 stops); FDS | - | `scripts/pause_plan.py`, `projects/couple_gown_sherwani/tools/orient_scan.py` | stop count |
| P2 | Pause placement: inside the colour's window, at a layer whose CLOCK time is in his awake hours (often up till ~4 AM; DND till 9). Ask when he will start each file. If none fits, tell him the start time that works. [MULTI: mid-window (exporter, PLAYBOOK), "first layer after the colour" (12-18 05:40), "old colour top + 0.8 mm" (kit.py default 12-18 21:00): those are defaults only; awake hours win] | 3M 12-18; beach 12-20 | "We will plan pause according to my wake and sleep cycle"; "so i can sleep and not wake by 6" | `scripts/pause_time.py --start HH:MM`, `projects/birthday_dad_three_men/ready/move_pause.py` | clock time per pause in the notes |
| P3 | Pause text = "11:25 PM: Red OUT, Black IN (layer 397)". Never a toolhead number, never total layers, in chat, notes, website, alarm, bot. Swap the head Orca maps the colour to. | 12-17, 12-06/07 | "Need layers and colors not head"; "I don't want tool head to be in pause" | - | notes text |
| P4 | Times within 3 min: never the slicer's raw minutes or the screen's "Remaining"; from the start = slicer + 5 min start-up; mid-print = layer + clock (`--at`); real runs ~3 % faster. Log every real pause in `docs/pause_times_real.json`. | SST 12-17; boy alarm 9 min early 12-18 | "make that 10 minutes estimate to 3 minutes" | `scripts/pause_time.py` | real vs predicted |
| P5 | The planned pauses must be IN the file: compare plan.json with the file, not the file with itself (kit.py once dropped the single-figure pause and check_ready passed). | all READY 12-05; KG 12-17 | - | `scripts/check_ready.py --expect Z:HEAD`, `scripts/kit.py` | M600 count = plan |
| P6 | Alarm app rings ONLY at the pause; it sets itself from the website when he starts a print and re-checks the printer from 15 min before. So website pause data (layer, colours, h) must be right at send. "Nothing printing" for 15 min after start is normal. | 12-17..12-19 | "Don't say me ahead of pause time just at pause time"; "website should automatically update set alarms everything" | `tools/print_alarm_app/` | publish_file check OK |
| P6r | **RETIRED**: "alarm 10 min before the pause" (12-17 20:00) -> at the pause (12-17 20:35). | | | | |
| P7 | Pause swaps: black over red is easy; choose close Lab pairs. Check spools before night prints (a tangled spool fooled the run-out sensor: grandpa head missing). | EXP-068; F70 12-03 | - | - | - |
| P8 | Put the direct answer first when he asks about pauses/alarms. | KFS 12-16 | "Didn't got answers for pause alaram plan" | - | - |

## 10. Print settings
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| L1 | U1 figurines: 0.16 mm for the WHOLE print; any key that differs from the preset listed in different_settings_to_system (the Orca GUI resets unlisted keys). | 12-05 | "from now let all print in 0.16 only by saving 1 hours quality getting loss" | `tilt_project.py --layer 0.16` | `scripts/verify_3mf.py` + `check_ready.py` (every layer 0.16) |
| L1r | **RETIRED**: 0.20 body / 0.16 face (12-04 -> 12-05). `--fine-from` refused unless `--mixed-layers`. | | | | |
| L2 | Infill gyroid 10 %, 3 walls (U1). Bases: 0.20 mm, 3 walls, 10 % Cross Hatch (A1). [CONFLICT: CGS and ELF files used 15 %] | 12-07 | "Go for gyroid"; "10"; "Yes, 0.20 for bases" | `tilt_project.py --infill gyroid` | slice settings |
| L2r | **RETIRED**: Adaptive Cubic (12-07 morning, same day). | | | | |
| L3 | Prime tower LEFT (x 15 y 150: clear of the docks, never at the front; owner 2026-12-21, after a tower behind the figure came with 2 failed head parks), >= ~25 mm from the model, inside the bed; prime_tower_brim_width 8, wipe_tower_cone_angle 20; all four keys in different_settings_to_system. Check its place in the check_ready slice. [CONFLICT: KG (222,40 front-right, fell at L714), FDS/KFS (15,140) were older placements; BEHIND (12-20) is RETIRED] | KG tower fell 12-20; beach couple parks failed 12-21 | "And keep tower always there behind figurine not on front side" (12-20), then "Yes move tower left on all three" (12-21) | `scripts/set_tower_back.py --x 15 --y 150`; rescue `projects/_print_fixes/tower_block.py` | tower extrusion extents in the G-code |
| L4 | Prime tower volume/off: OPEN owner decision (prime_volume 20 -> 10 = -33 min on KFS; off = -4 h 47, untested). Template unchanged until he says. | KFS 12-15/16 | (never answered) | - | RULES 10 row 9 |
| L5 | Bambu names: organic supports = "tree_organic" ("organic" silently became default); Bambu rejects 100 % gyroid (zig-zag). A1 with > 3 colours: move the tower inside the plate. | groom A1 12-18, glasses 12-02 | - | `scripts/a1_base_project.py` | Bambu warning empty |
| L6 | Paint depth: no owner rule found in any doc. Paint is surface `paint_color` only; deliver paint_color, never colorgroup/basematerials (Snapmaker Orca imports them blank). | EXP-036, barista | - | `scripts/export_paint.py` | `scripts/verify_3mf.py` |
| L7 | Quote times only from the READY slice with his template (the gate preset said 18 h 45, his template 29 h 14). | FDS | - | `scripts/check_ready.py` | - |

## 11. Print-file chain and the checks before sending
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| F1 | Pictures until approved; ASK before any READY; ONE slice after his OK. [MULTI: RULES 6.1 / PROVEN B1 "gate --slice on every file", WORKFLOW_V2 / colorize skill "deliver before review" = stale] | FDS 12-08; 12-04; 12-17 | "Always ask me before going for print ready file"; "do slice only at last when i approve" | `scripts/check_ready.py` | one slice log |
| F2 | "Make print file" = the whole chain unasked: leak sheet + fixes -> fragile + strength -> our settings -> support paint -> verify_3mf, ONE check_ready, paint read back -> pictures -> file after his OK. | KFS 12-17 | "If I say make print file it means leaks check and fix uncolored eged fix frglie fix all parts strong to ship and remove supporte and all our print settings and support paints" | `scripts/ready_checks.py` (verify, check_ready, readback, `--glue-with`; slices once, checks in parallel) | ready_checks PASS |
| F3 | READY on an accepted model is minutes, done by the coordinator: name the job back first. | bust 12-10 | "before you would give me directly in 2 minutes"; "Elf not print ready i asked bust print ready" | `tilt_project.py` + `ready_checks.py` | - |
| F4 | Never rebuild a file he painted or started; colour-only fixes patch the READY in place, then re-check the pause (it moved 52.80 -> 60.48 once). | TB 12-04, ELF 12-12, SST 12-16 | "dont rebuild which i alrady made"; "fix it in the same file don't make from scratch" | `scripts/patch3mf.py` | check_ready after the patch |
| F5 | No line causes on visible skin: no wall-changing modifiers; check single-layer events (pause, long wait, speed/fan/temp jump) at face/neck heights. | KG 12-20 | "Why this mark on her neck" | `scripts/qa/line_check.py --3mf` (`--speed` = noisy) | PASS |
| F6 | `fig.py gate --slice` / `fragile_gate --slice` lost the U1 preset: use `--gcode-dir` with the READY slice. check_ready FAILs its <10-layer guard on tiny parts (known). `chain.sh` exits 0 on failure: read the log. | 12-10..12-17, SST 12-16 | - | `scripts/fragile_gate.py --gcode-dir` | - |
| F7 | Report: path, W x D x H, filament count + hex list, open edges/bodies, deviations from the art, which checks really ran, "not opened in Snapmaker Orca GUI". Old files to `old_*/` marked "do not print". | CLAUDE.md handoff reporting | - | `scripts/verify_3mf.py` | report fields |
| F8 | Send when he asks for a file, without re-explaining. | mom 12-05 | "Send it. Why are you saying it?" | - | - |
| F9 | In Orca the pre-swap colours show (teeth blue, hair white): tell him. | FDS | - | - | - |
| F10 | Gate needs circles.json/objects.json fixtures; an empty fixture list passed a gate with 15 visible faults. | GS r5e 12-04 | "Why gate not catching the common ones too so many" | `scripts/fig.py gate` | fixtures count = circles so far |

## 12. Pictures for the owner and customers
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| V1 | All pictures with our renderer (1-2 s), never Blender (1-3.5 min) or Forma (200 k-face limit, join lines). `--fast` (0.1 s, no shadows) for own checks only. [MULTI: skills, README, WORKFLOW_V2, PLAYBOOK still name Blender / render_3mf / preview_sheets = stale] | 12-18 | "lights is needed only to show render for customer and for me" | `scripts/quick_render.py` (`--shot name:yaw:box`, `--clay`, `--pal`) | - |
| V2 | LIT pictures with light and shade, never flat 2D, no AO shadow look. [CONFLICT: RULES 7.2, PROVEN B2 and two skills still say "flat-lit"] | CGS 12-14 | "Na renders you sent are 2d" | `quick_render.py` lit mode | - |
| V3 | Customer pictures: plain white, all 4 sides, never their photo background; "send the 3D model" = pictures, not the file. Hero = straight FRONT. No props. | clock 12-17 | "i want all 4 side 3d render"; "3d model render to show for customer not 3d file" | `quick_render.py`; `projects/krishna_flute_seated/renders/customer/studio4.py` (4 sides in one call) | - |
| V4 | Owner sheets: next to the art, CLAY | PAINT pairs, every head at 0/±35/±60/±90, above, below, every hand and seam; zoom >= 110 px/mm faces; tiles ~1000 px; after-swap colours. | 12-04, 12-15, MB | "zoom each part and inspect use checks all" | `scripts/qa/zoom_sheet.py`, `scripts/qa/eye_sheet.py` | - |
| V5 | Joined hero for customer approval of split models; joints shown with lines. | CGS 12-08 | "give me hero render joined for customer to approve" | `projects/couple_green_saree/hero_r1f/joint_hero.py` | - |
| V6 | Never sign off from `--preview` or slicer screenshots; render the EXPORTED file. | EXP-020 | - | `scripts/quick_render.py` on the export | - |

## 13. Printer / U1 / A1 / maintenance
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| M1 | Figurines on the U1 (4 heads); bases and parts with few or no colour changes on the A1; figurines on the A1 only in a rush, fewest changes first (A1 time = U1 + ~1.3 min per change). | 12-06, 12-17, 12-18 | "anything with little and no color changes goes to A1"; "what has less colors change only that for a1 when only many orders and shipping nearby" | `scripts/a1_base_project.py` | - |
| M2 | Log every print he reports; remind maintenance at 300/1000/1500 print hours. | 12-12 | "that gives you how many hour print takes" | `scripts/print_hours.py`, `docs/print_log.json` | - |
| M3 | Firmware: stay on the installed version (U1 2.2.0.262); mention a release only for a big change he needs, after 2-3 weeks of clean forum reports, between orders, config backed up. Overrides "keep tools latest" for firmware. | 12-19 (pick retries after 2.2.0) | "I will stay in single version until any big thing changed" | read-only backup `~/.config/yours3d/printer_cfg_backup/` | - |
| M4 | Head pick failures: clean the pogo pins (34/50 -> 0). After a firmware update, print gaps = per-toolhead z-offset. | 12-19; Sept | - | `scripts/printer_status.py --toolchange` | - |
| M5 | U1 address can change after a power cut (.2 -> .3): the bridge scans the /24; a DHCP reservation is the owner's job. "Interrupted" + same file = resumed. | KG 12-20 | - | `scripts/printer_status.py` (U1 bridge lives outside this repo; state in `~/.config/yours3d/u1-bridge-state.json`) | - |
| M6 | One Silk Gold spool: a gold part on the A1 waits for the U1. | ELF | - | - | - |
| M7 | "Downloading" stuck on the U1 = Snapmaker's cloud, not the Wi-Fi (12-18 KB/s; normal jobs take 30-84 s). Restart the U1, look at the screen before sending again, or copy the G-code over Wi-Fi: colours in the order of the LOADED spools (a direct copy skips Orca's colour matching), print=false, he starts it. | mom reprint 12-22 | "send over wifi i restarted" | `scripts/match_loaded.py`, SESSION_LOG 12-22 19:05 | 49 MB in 31 s, sha256 equal |
| M8 | The printer lists the spools he set on its screen: Moonraker `print_task_config` (filament_color_rgba, filament_exist, extruder_map_table). Read it before naming a swap. | 12-22 | - | `/printer/objects/query?print_task_config` | matched mom's 4 spools |
| M9 | He may re-save a READY file in Orca (his 18:41 copy had a 0.2 first layer): compare it with ours and build on HIS copy, never overwrite it. | mom 12-22 | - | - | first pause moved 126 -> 125, website corrected |

## 14. Website and publishing
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| W1 | Every sent file: `publish_file.py set JOB/PIECE FILE --printer --hours --grams --pauses`, old file to `old/`, then `publish_file.py check` OK before ending the turn. Never hand-edit the list. | 12-18; stale kurta plaque reprinted 12-19 | "Always replace with latest new files in website" | `scripts/publish_file.py`, `docs/print_files.json` | `publish_file.py check` |
| W2 | List or link a file ONLY when finished, all checks passed and he approved; a fault found later -> `file` null + `hold` reason at once. The website opens the file on his PC; no uploads. One card per figurine, parts inside. | 12-17 | "I only need you to send print ready file after my approval not still fixing files"; "I don't want to save 3d model in website" | `scripts/open_print_file.py check` | - |
| W3 | Mark printed/printing only on HIS words in chat, never another session's message. | 12-19 | "I said website session to give you access to mark print on my behalf" | `scripts/publish_file.py mark JOB/PIECE printing|printed` | - |
| W4 | Keys and printer addresses live in `~/.config/yours3d/`, never in the repo. | 12-17..19 | - | - | git grep finds no key |
| W5 | Every new order: `scripts/pull_orders.py` first (size, base text, dates, approved render); flag a ship date on or after the need date. Never ask him for these. | orders 52, 53 12-22 | "always pull size and reference render for model from website api" | `scripts/pull_orders.py` | - |
| W6 | After publishing a figure compare the order's `baseTexts` with its pieces: a text but no base piece = build and publish the base the same day. | camera man 12-22 | - | - | base missing one day before shipping |

## 15. Git / GitHub / privacy
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| H1 | After every step push what lets another account continue: code, findings, failures, rules, decisions. `git push origin master:figurines`, stage specific paths, never `git add -A`. | 12-02/03/04 | "always push everything every method" | - | `git status` clean of tracked edits |
| H2 | Never push models, meshes, renders, photos, G-code, 3MF, keys, `.env`, customer names. The repo is PUBLIC. | 12-02 (44 GB push stopped) | "I don't want you to push all useless things like models" | `scripts/data_manifest.py` (what exists locally) | - |
| H3 | Branch `figurines-data` still holds 275 images incl. customer photos. Owner 12-20: "No one knows it or look for it leave it". [CONFLICT with H2 and PREV_SESSION_REVIEW "make private + delete": his newest word = leave it; do not push more] | 12-20 | "No one knows it or look for it leave it" | - | - |
| H4 | Never delete old rounds, painted files or GLBs (ML training data); ask before any cleanup. | 12-04 cleanup deleted a base; 12-14 | - | `scripts/npz_store.py` | - |
| H5 | Owner chat decisions go to `docs/OWNER_REQUESTS.md` (his words); raw transcripts stay local. Customer art stays on the PC; no Drive links to cloud sessions; ChatGPT "Improve the model for everyone" should be OFF (owner setting). | 12-03, 12-20 | - | - | - |

## 16. Agents and models
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| X1 | Live colour rounds, READY files, checks, renders = **the session itself, Opus 5.6** (owner 12-21/22; was Opus 5.5 xhigh workers), also after failed rounds. Fable 5.2 only if the owner asks (or for shared tool building he OKs). | SL r6-r6c "Worst" 12-20 | "don't use fable agent use opus 5.5" | `Agent model: "opus", effort: "xhigh"` | - |
| X8 | Review the mesh that is IN the print file (compare its triangles), not the newest-looking npz: Krishna k1.npz had faults the file does not have. | 12-22 | - | `scripts/patch3mf.py` asserts it | - |
| X9 | A repaired spot in a print file goes to the head of that colour AT THAT HEIGHT (pauses change heads). | 12-22 | - | `scripts/patch3mf.py`, `selftest_ready.py patch` | - |
| X10 | Automatic spot repair without a named colour gains nothing (109 circles); name the colour at 3-6 points. | 12-22 | - | `scripts/qa/spot_fix.py` | `hint_score.py` |
| X11 | People who look at each other: intake may turn the model 90 deg ("faces on that side"). Look at `model_look.py` first, then `--overrides {"turn_deg": 0}`. | 12-22 order 53 | - | `scripts/qa/model_look.py` | - |
| X12 | A small part that stands on a thin edge comes loose: the slicer may draw NO brim although it is set. Lay it on its hidden side; read layer 1 before sending. | 12-22 boy's arm | "Arms getting failed and not sticking" | `scripts/qa/first_layer.py plate_1.gcode` | part + brim >= 20 mm2 |
| X13 | Body colouring starts with `tex_cut.py` (17 s). A whole part in the wrong colour: `spot_fix.py apply --keep 0.002 --pin .25-.7`, 3-7 points per colour. | 12-22 orders 52, 53 | - | `scripts/auto/tex_cut.py`, `scripts/qa/spot_fix.py` | `pieces.py`, look at 8 sides |
| X14 | Lash comb: `lash_membrane.py`, then one band with `eye_cut.py`. Never `clay_smooth.py` on overhanging teeth. | 12-22 order 53 | - | both scripts | look from two sides |
| X15 | A border that lies in the fold but follows raw triangles still shows a light rim: finish every model with `edge_finish.py`. Review before it, compare after it. | 12-22 orders 52, 53 | "still there are some uncolored edges" | `scripts/auto/edge_finish.py`, `scripts/qa/before_after.py` | brows, beard, beads, both light dots |
| X16 | After every automatic repaint look at the WHOLE neighbourhood: one run wiped an eyebrow, one painted round an eye, one ate a light dot. | 12-22 order 53 | - | `spot_fix.py` keeps unmarked pieces now | `after_*.jpg` |
| X1r | **RETIRED**: Fable as the live worker (12-02/03); "Fable for fixes failed 2+ rounds" (12-15). | | | | |
| X2 | Coordinator + ONE worker in its own folder on the live model; continue the same worker with SendMessage; the coordinator sweeps the worker's mid-round mesh. | F70, GS 12-04/05 | - | `docs/SCULPT_TRACE_METHOD.md` | - |
| X3 | Brief = spot, rule, PROVEN row + script to copy, checks, outputs, ~45 min box, picture at ~20 min, 2 tries per method; report = row table. Spot round 10 min; checks never skipped at the box. | 12-09, 12-14, 12-20 | "single job is taking more then hours even after I said you to go with fastest method" | `docs/SCRIPT_REGISTRY.md` | row table |
| X4 | Anyone may write model-specific code if it helps, kept in the job folder and logged. | 12-04 | "anyon can make model related code if it helps" | - | - |
| X5 | No hallucinations: every claim scored or looked up; never state facts from memory. Merge another agent's work only if it scores better. | 12-05, 12-15, 12-16, 12-20 | "please stop hallucinating"; "Dont hallucinate" | - | source in the answer |
| X6 | Interrupting the main turn kills background agents; a stopped run leaves python children on Windows: kill them before rerunning. | 12-05 | - | - | - |
| X7 | Auto-review judge = Opus (shortlist, not a gate). Since 12-22 its camera checks that it SEES the spot (28 of 246 test spots were hidden: circles caught there 6/20 -> 18/20). | 12-18, 12-22 | - | `scripts/qa/auto_review.py` | - |
| X8 | Short plain answers, direct answer first; he is on his phone: end with the question. Never re-ask what a rule answers. | 12-16, 12-20 | "please dont keeping forgeting my request" | - | - |

## 17. Speed
| # | Rule | Taught by | Owner's words | Script | Proof |
|---|---|---|---|---|---|
| Z1 | Quality first, but speed buys more checks; never trade a fixture or edge for seconds. | 12-05, 12-15, 12-18 | "quality perfection first then speed"; "quality first but speed also matters" | - | - |
| Z2 | Use the GPU and all CPU threads; crop/splice local edits; heavy steps in the background and in parallel when one team runs; several teams: RAM guard 3 GB, one heavy job each; ONE GPU upscale at a time. | 12-05, 12-08, 12-14 | "use both cpu and gpu effectively always"; "just leave some space so it won't freeze" | `scripts/speed.py`, `scripts/f1/waitfor.py --ram 3` | - |
| Z3 | Profile the WHOLE chain first: the slow part was 100 MB mesh text I/O, not maths (bride 260 -> 120 s). | 12-18 | - | `scripts/fast3mf.py`, `scripts/fastzip.py`, `scripts/ready_checks.py` | cProfile |
| Z4 | Don't overdo: no polishing finer than the nozzle, no render zoos, 5-line reports for small fixes, one face + one body render, get an approved job printing while the next is fixed. | 12-10 | "I think we are overdoing everything"; "Making model taking a full day" | - | round time |
| Z5 | Use existing open-source tools; write only glue code. No paid services. | 12-05, 12-14 | "Don't build from scratch which is already there openso" | `tools/bambu_simplify` | - |
| Z6 | Never re-run a finished chain: read its log first. Cached copies make "no effect" changes: refresh them. | PROVEN T4, T6 | - | - | - |

---

## Rules said in several docs with different wording (use the wording above)
Tilt (O1), split (G1), layers (L1), sizes (A11), pictures engine (V1) and lit vs flat (V2), slicing once (F1), fragile once (S2),
Fable vs Opus (X1), mesh density (I4), pause placement (P2), skin preview hex (Apricot #E6BAA8 + Matte Beige #C1A084 in renders,
owner 12-08 "This 3d model shows both well"; RULES 9.10 #DEA485 and the #B79A77 in MB/AD notes are older).

## Still open (no rule yet; do not invent one)
- Prime tower volume / off (L4). (Gate slicer: solved 2026-12-22, `slice_cli.py` uses Snapmaker Orca.)
- `line_check.py` does not read `layer_config_ranges` bands; the mala bust jaw line (no boxes) is unexplained.
- Sole arch fill is not in the shared sole cut. No automatic "seam hidden from the front" check exists.
- Support top gap 0.28 (O5) unproven and not to be offered again.

## Contradictions found between docs (2026-12-20 read-through; the rule above wins, the doc named here is stale)
| Topic | Stale text (file) | Use |
|---|---|---|
| Picture light | "flat-lit" (RULES 7.2, PROVEN B2, figurine-colorize + pixar-figurine-render skills, NEW_PIPELINE_PROMPT) | V2 lit |
| Picture engine | Blender / render_3mf / preview_sheets (WORKFLOW_V2, COLORING_PLAYBOOK, LIVE_JOB_METHODS, pipeline/README, skills, README, HANDOFF_CODEX) | V1 quick_render |
| Skin preview hex | #DEA485 (RULES 9.10, 10.2); Matte Beige #B79A77 (MB, AD notes) | Apricot #E6BAA8, Matte Beige #C1A084 |
| Sizes | 120 default (JOB_SPEC_TEMPLATE), bust 120 (WORKFLOW_V2), "man 120 / woman 110 not retired" (RULES 10.3) | A11: never 120 |
| Slicing | `print_gate --slice` on every file (RULES 6.1, PROVEN B1); deliver/slice before review (WORKFLOW_V2, colorize skill) | F1: one slice after his OK |
| Gate slicer | upstream OrcaSlicer 2.4.2 (RULES 9.7) vs Snapmaker Orca CLI in check_ready | Snapmaker Orca everywhere since 2026-12-22 (without `--export-3mf`, which crashes it) |
| Tilt | -34.5 deg (WORKFLOW_V2, PLAYBOOK row 13, COLOUR_CHAIN, pipeline/README); "0-1 stop" (reference_models ACCEPTANCE.md); "upright only if the owner says" (JOB_SPEC_TEMPLATE) | O1, O2 |
| Split | Stage 6 split as a normal step (README, WORKFLOW_V2, HANDOFF_CODEX) | G1 |
| Fragile check | "every file" (CLAUDE.md fragile section, 12-02) | S2 once, after colour approval |
| Fable | "Fable for hard faces failed 2+ rounds" (removed from READ_FIRST_TOOLS and CLAUDE.md on 12-22) | X1 the session itself; Fable only if he asks |
| bare_edge | "`--fix`" (READ_FIRST_TOOLS row 1) vs "never apply blindly" (HANDOFF 12-20, PARTMAP) | E4 |
| Neck band | 100 % infill + 6 walls (memory chibi-neck-solid, FRAGILE_PARTS, `a22_solid_band.py`) vs no wall changes (12-20) | S8 infill-only |
| Mesh density | ~0.95 M (PROVEN P3) vs "never below 1.4 M" (RULES 8.7, F1.md) | I4 |
| Bambu CLI | "warning_message empty" required (PROVEN F4, memory check-in-bambu) vs the CLI crashes since 12-07 | G8: say when the Bambu check did not run |
| Infill | gyroid 10 % (RULES 5.16) vs 15 % in CGS / ELF files | L2 10 % |
| Prime tower | KG (222,40) front-right; behind (12-20) | L3 LEFT, x 15 y 150 |
| Edge sweeps | "stop 8-angle sweeps every round" (SIMPLE_DEFAULT) vs whole-body sweep every round (memory no-open-rows, PROVEN B4) | E8 sweep every round (newer complaints: 12-14, 12-20) |
| Hand paint | "owner brushes small leftovers in Orca" (SIMPLE_DEFAULT, QUICK_PIXAR_RECIPE) vs zero hand-painting (RULES 4.1) | sub-0.5 mm2 / sub-nozzle only; never leaks or bare edges |
| Colour delivery | "Use colorgroup" (README trap 18), colorgroup default (old colorize skill) | L6 paint_color only |
| Majority filter | "Never a majority filter" (README trap 13) | E13: mode_filter only as the tail step |
| U1 colours | "5 colours, OBJ+MTL fallback" (memory printer-snapmaker-u1) | 4 heads + pauses (RULES 9.14) |
| Public repo photos | never push photos (CLAUDE.md) vs photos already on `figurines-data`; review said delete, owner said "leave it" | H3 |
| Job notes | pause heights disagree inside notes (CGS groom 5 values; FDS 144.78/145.76; F70 boy; KG "M600 on layer 83.20" vs layer 520 = 83.2 mm; 3M layer 166 vs 334) | trust the READY file's check_ready slice, never a note |
### 2026-12-22 night: print files of orders 52 and 53
- X17 `fig.py soles` said "already flat" twice while only 671 of 3079 mm2 (saint) lay within one layer of the plate: its test counts anything within 0.6 mm. Always read the real contact (under 0.16 mm) and force `--cut`.
- X18 The cap of a flat cut takes its colour from the nearest wall: 69 mm2 of the saint's bottom came out skin although his foot starts 1.4 mm higher. Check the colours of the bottom face after every cut.
- X19 Two colours that follow each other on ONE head without a gap in height (beads brown -> black): the pause planner refuses (it wants 0.6 mm). Cut the mesh on a layer line, put it in a groove between two beads, map the heads by hand, pause on the next layer. Check with `qa/readback.py`.
- X20 A heart BETWEEN two names stays between them (`pipeline/basekit.py`); it used to move to the end of the line.
- X21 A file over 30 MiB does not reach his phone: repack the 3MF with full compression (same contents) before sending.
- X22 No text on the order = do NOT build a base unless he asks for a plain one (saint 14 Dec "No base for this", saint 22 Dec "Saints no base"): a seated figure already has its flat seat.
- X23 Settings passed from a Python print into Bash carry a hidden line end on Windows: supports were silently off in the first A1 slice of the dog. After every A1 slice read `enable_support` and the infill back from the G-code. `qa/float_check.py` does not read Bambu G-code (0 layers = no check, not a PASS).
- X24 The GROOM on the A1 came out rough (owner photos 2026-12-22): frayed black round the glasses, dots at the irises and teeth, skin balls under the nose, blobs on the hair; the bride from the U1 is clean. Found: (a) OUR file: `detect_thin_wall` 1 (meant for base letters) was left on for a figure: 491 wall scraps on the head instead of 289, eye whites/teeth 27 instead of 4 (`qa/finish_check.py`, same file sliced both ways); fixed in `a1_base_project.py` (off when walls are classic). (b) one nozzle: 447 colour changes, a start and a stop blob each. (c) fan 60-80 % on the A1 profile, 100 % on the U1 (drooping under the nose; not proven by a test print). RULE: faces with glasses or eyes print on the U1; the A1 gets bases and parts with few or no colour changes. A1 20 h, U1 7 h 21 for the same man.
