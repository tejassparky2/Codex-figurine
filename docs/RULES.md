# RULES — one source of truth for owner rules

Status: Phase 1 draft, 2026-12-01. Not yet approved by the owner. When approved, this file wins over
`CLAUDE.md`, the memory folder, `docs/COLORING_PLAYBOOK.md`, `docs/auto_coloring.md`, the skills and every
job README. Those files should then link here instead of restating rules.

How to read it:
- Every rule has a source. `MEM/x` = `~/.claude/projects/C--Users-tejas-Documents-figurines/memory/x.md`.
  `CF` = `C:\Users\tejas\Documents\Codex-figurine`. `P` = `projects\`.
- The newest owner rule wins. Where sources disagree, section 9 settles it, with the evidence. Approved and
  printed jobs outrank unprinted ones.
- "OWNER CONFIRM" marks a settlement the owner still has to say yes to (listed again in section 10).

---

## 1. Money and approval

| # | Rule | Source |
|---|---|---|
| 1.1 | No Tripo, Meshy or fal spend without the owner's approval of that specific spend. | CLAUDE.md "Two hard gates"; MEM/downloads-under-100mb-ok |
| 1.2 | `projects/<job>/approved/` is the only input to 3D. An empty folder stops the job. | CLAUDE.md |
| 1.3 | Save every Tripo task id to `tasks.json` at once. Never delete one (Tripo has no task list). | CLAUDE.md "Cost model" |
| 1.4 | Costs: H3.1 multi-view 55, H3.5 60 (20-75 min; can fail silently and refund), re-texture with Remove Lighting 20, segmentation 40. | SESSION_LOG.md 2026-11-30; MEM/tripo-h35-preview; MEM/retexture-delight-paintcolor |
| 1.5 | Do not change the Studio art prompts (`website/yourideas3d/lib/ai/render.ts`) without asking. | task brief; render.ts is the live prompt |
| 1.6 | Downloads under 100 MB need no approval; Tripo exports at any size are fine. | MEM/downloads-under-100mb-ok |
| 1.7 | Never put customer models, photos or names on GitHub or any outside service. `Codex-figurine` is public. | SESSION_LOG.md rules |
| 1.8 | Weld the GLB and count open edges before paying for `convert_model`; it is often already watertight. | MEM/glb-often-printable-skip-convert; EXP-070 |

## 2. Style words

| Word | Meaning | Source |
|---|---|---|
| Pixar | Chibi caricature: big head, big round eyes, small smooth toy body. Still the person (hair, beard, smile, face shape). | MEM/pixar-style-means-chibi |
| Semi-realistic / realistic | Natural proportions. The face must match the approved render exactly. | MEM/printed-eye-construction |
| Ask | When a job does not say which style, ask before any art. | task brief |
| Statue / funky / funko | Older style names still in `scripts/styles.py`. Map to a `style:` value in JOB.yaml; do not invent a third eye rule. | scripts/styles.py |

## 3. Art before Tripo

| # | Rule | Source |
|---|---|---|
| 3.1 | Pixar: attach a `projects/style_reference/` example to every prompt. | MEM/pixar-style-means-chibi |
| 3.2 | Plain solid clothes, borders only. Simplify the front first, then derive sides. | MEM/plain-dress-with-borders |
| 3.3 | Solid hair and beard: no wisps, no speckle. | MEM/solid-hair-no-stray-strands |
| 3.4 | 5 fingers per hand, checked in the art and again on the mesh. | SESSION_LOG.md "Rules learned" 2026-11-30 |
| 3.5 | Nothing cropped (Tripo cannot rebuild a cut-off figure). | MEM/tripo-fails-truncated-crops |
| 3.6 | Remove bindi, tilak, kaala tika and moles from the art; paint them flat after. Never a bump. | MEM/bindi-always-flat-paint; EXP-093 |
| 3.7 | Bride hair = as in the customer photo (bun, veni or open); no fixed style. Long hair hangs behind, never a plait over the front unless the photo shows it. (Was "always jasmine veni, no bun" until 2026-12-14.) | Owner 2026-12-14: "keep the bun why long jasmine veni... please do as real photo there is no fixed rule for hair" |
| 3.8 | Couples facing each other: front + back views only. Groups: front only, but front + back as soon as the front-only model has a missing hand, arm or a bad back (3.8b). ChatGPT side views re-pose people. | MEM/chatgpt-side-views-lose-pose; P/family_70th_birthday/README.md |
| 3.8b | **Check the model in Tripo itself BEFORE accepting or colouring it:** turn it to the back, both sides, above and below; trace every arm from shoulder to hand, count 5 fingers on every hand, look at ears, feet, back of hair, clothes and straps, and where people touch. Anything missing, cut off or melted: no repair, no added arm, no colouring; make it again with **FRONT + BACK pictures** (owner approves the back picture and the credits). `scripts/qa/model_look.py --check`; `scripts/quick_start.py` refuses to start without the filled list. | Owner 2026-12-23, back of the glued family of 4: "Back is worst from next please check model hands everything in tripo itself if it's not there we will give front and back input to tripo" |
| 3.9 | Bad hands: add the missing finger to the original Tripo hand, or regenerate. No SDF hands, no procedural re-poses. | MEM/fix-hands-add-finger; P/family_70th_birthday/README.md "DECISION, keep Tripo's original arms" |
| 3.10 | Crumpled cheek bands on a Tripo face cannot be smoothed out; regenerate. | MEM/tripo-crumpled-cheek-bands |
| 3.11 | A face that has to read needs size: a 150 mm couple gives ~20 mm heads; say so before colouring, or print the bust. | MEM/figurine-faces-need-scale |
| 3.12 | Standing semi-realistic couples, ANY size (130 / 150 / 180 / 200 mm): a bigger head that still looks realistic. Draw each person **6.5 heads tall** (chin to top of hair = height / 6.5: about 20 / 23 / 28 / 31 mm) with slightly wider shoulders and body; never chibi. Set it in the ART, never by stretching a mesh. Show it next to a natural (~7.5 heads) version; the owner picks, and the customer OKs the proportions, before any Tripo spend. | Owner 2026-12-16: "Yes use 6.5 heads for next couple", then "Not 200mm any size couple try bigger head but realstic one" |

## 4. Colour

| # | Rule | Source |
|---|---|---|
| 4.1 | Zero hand-painting. Fix order (owner 2026-12-05: "If pause possible please always go for pause and swap before split"): (1) pause swaps at the print tilt (0-2 stops tilted, else straight); (2) re-plan the turn/tilt of the whole piece (orient_scan.py); (3) only then ASK the owner (never split on our own; split only with his OK); (3) re-plan tilt or a part's orientation; (4) merge a colour, only with the owner's OK. State leftover paint in mm2. | CLAUDE.md "Hand-painting"; MEM/minimize-hand-painting |
| 4.2 | Palette only from spools on the shelf (list in MEM/filament-stock). | MEM/filament-stock |
| 4.2b | **Match each spool to the customer PHOTO, measured.** For every main garment colour, measure the photo (median Lab of the garment pixels) and the ΔE2000 to EVERY shelf spool of that hue. Write the table into JOB.yaml notes and show it to the owner with the art in shelf colours BEFORE approval. Never pick a spool by its name ("green saree" -> Grass Green). Couple green saree 2026-12-14: Grass Green ΔE 46 from the photo's bottle green #03311C; the owner's dark green spool ΔE ~12. The groom had already printed 2 h in the wrong green. | owner 2026-12-14 "why did you suggested grass green at first waste of 2 hour print" |
| 4.3 | Never black inside a mouth. No smile lines or creases (2026-12-01). Teeth = one smooth white crescent pinned at the mouth corners. Lips stay skin (lipstick rejected). No pink or grey in the mouth. | task brief sec. 2; JOB_SPEC_TEMPLATE.md "Why this exists"; P/couple_garland_bust3 leaks |
| 4.4 | Hair, brows, moustache: solid smooth shapes. Two-tone hair prints one grey and is dry-brushed. | MEM/two-tone-hair-dry-brush |
| 4.5 | Glasses: complete solid rims and hinges. Nothing frame-coloured on lenses, cheeks or nose. | SESSION_LOG.md family 70th rounds 6-9 |
| 4.6 | Colour edges are smooth like the art: cut triangles along the boundary, never ship triangle sawtooth. | MEM/clean-edges-contour-split |
| 4.7 | Colour from geometry and the approved art; the Tripo texture is evidence only. Hidden walls and undersides take the colour of the object they belong to. | reports/Leak free figurine colouring methods.md; CF neon works/g_hiker/METHOD.md L10-18 |
| 4.8 | Measure every round before sending (leak score, circled spots re-rendered). Circles become `corrections.json` lines and regression fixtures. | MEM/measure-colour-rounds |
| 4.8b | The gate checks printability, not match to the art. Before sending, every job's circles.json must hold a fixture for every owner circle so far (an EMPTY fixture list passed the couple r5e gate while 15 owner-visible faults were in it, 2026-12-04: "Why gate not catching the common ones too so many"). What the gate cannot see: wrong-colour whole objects (skin bangles / necklace, purple fingers, black on a collar: clean solid regions, not leaks), jagged hairlines and dotted lines CONNECTED to the hair (not islands), anything under 0.5 mm2, and anything inside protect or declared windows (an eye protect window hid a 0.3 x 3 mm skin streak in the bride's hair). So also compare each jewellery / clothing object against the art by eye on close-ups before sending. | owner 2026-12-04; SESSION_LOG couple r5f-r5h |
| 4.8c | Check the SIDES before sending, not only the front: close-ups at yaw 0, +/-35, +/-60, +/-90 of every head and every hand (couple r5m, 2026-12-04: a front-only comparison passed while the groom's right cheek had a skin gap under the sideburn, his left jaw a sawtooth beard edge, the bride's hair skin gaps and a gold forearm; owner: "Why you did good on family and bust model why struggling for this?"). Front-camera designs smear on faces turned > 40 deg from the camera; fix the sides in a head-cylinder map (`couple_gown_sherwani/color/r5/cylmap.py`, fix_ops `cyl_mirror` / `cyl_smooth`) and cut sawtooth edges at sub-triangle level from the view that shows them (`r5/side_decal.py`: decal_refine from any yaw, only faces within 1.2 sigma of the edge refined). Owner circles seen from the side become side-view fixtures (`make_fixtures.py` yaw specs). | owner 2026-12-04; SESSION_LOG couple r5n |

### 4.9 Eyes, Pixar (every Pixar job)
- White almond = the sculpted opening. Never a fitted ellipse, never a texture blob.
- Big round BLACK iris, radius 0.52 x opening height, clipped by both lids, so it touches both lids.
- One white catchlight dot on the ART's side (couple r4: upper LEFT, `catch_side: -1`), same side on both eyes,
  radius 0.3 x iris radius. Read the side from the approved art; upper right only when the art has it there.
- Thick black upper lash, 0.45-0.5 mm at 150 mm. No lower line.
- Never brown irises. Never Tripo texture eyes.
- Source: MEM/printed-eye-construction "PIXAR printed eyes, owner's reference prints (2026-12-01)";
  reference photos `projects/style_reference/pixar_printed_owner_*`.

### 4.10 Eyes, semi-realistic
- Never enlarged. Keep the sculpted opening and the approved render's eye size.
- Big black iris, radius 0.8 x VISIBLE opening height, clipped by the lids.
- Same radius, same opening height at the iris, same gaze in both eyes.
- Thin upper lash (0.22 mm as approved; see 9.2). NO catchlight.
- Trace openings on the grey sculpt, never only on the texture.
- Opening = the SCULPTED ALMOND, lid margin to lid margin and corner to corner, from `scripts/eye_opening.py`
  (cyan outline on the clay in its debug image). NEVER the cornea dome: on a sculpt with a cornea bump the dome is
  ~half the eye (couple bust groom: 2.7 of 5.4 mm; 3 failed rounds, owner 2026-12-15 "why you didn't catch that
  error earlier"). The white fills the whole almond. Check before sending: `scripts/qa/eye_rules.py` row
  "skin inside sculpted eye" (FAIL > 0.15 mm2 per eye = one 0.4 mm nozzle dot). Also for Pixar eyes (4.9), where the
  tool only reports (sculpted iris discs break the trace): look at the outline.
- Turned heads: design in the FACE frame, one mirrored almond.
- Gaze = the head's direction (owner 2026-12-03, teal bust: "i want them to be same"). Measure the face's mirror
  plane on the mesh; put the irises mirror-symmetric about it, not at a fraction copied from the art's sideways look.
- Narrow sculpted openings (< ~1.8 mm, a smiling face): the 0.8 x rule gives a flat black block; the teal bust used
  0.58 x with a solid 0.4 mm lash (owner asked "fix the eyes" on the 0.8 x version).
- **SCULPTED IRIS DISC wins** (owner 2026-12-16, couple bust bride, both eyes circled: "Here iris still not good").
  When the eyeball carries a sculpted iris disc (a raised or grooved circle; the bride: a shallow dish, r 1.02 mm,
  toward the groom in both eyes as in the approved art), the iris is painted EXACTLY on that disc, clipped by the
  lids: its centre, its size and its gaze come from the clay. This overrides "gaze = the head's direction,
  mirror-symmetric" and the 0.8 x / 0.58 x size above. The bride's r3i irises followed those lines and sat
  0.52 / 0.99 mm off the discs. Find the disc with `eye_opening.iris_discs` (same polarity and radius in both eyes);
  `scripts/eye_opening.py --check` FAILs when the painted iris edges are on average more than 0.25 mm (x eye scale)
  from the edges of a dish disc, and then white on the lid rim is a FAIL too (white = eyeball only,
  ending at the inside of the lower lid rim; pointed corners). A DOME disc (may be the cornea bulge) only WARNs.
  Paint with `scripts/beard_outline.py` regions (lash, opening, iris; `cut`, `own_pixel`): example specs
  `projects/couple_bust_glasses_saree/color_r3k/tools/k4_eye_{l,r}.json` (generator `k4_spec.py`).
- Brows = the full sculpted shape.
- Source: MEM/printed-eye-construction (2026-11-21, 11-22, 11-28 entries); P/cap_bust/README.md (approved).

## 5. Print

| # | Rule | Source |
|---|---|---|
| 5.1 | Tilt about -45 deg about X (owner now ~45; was -34.5 until 2026-12-03), face to the sky, so supports never touch a face. Only with 0-2 stops (5.2a). | MEM/print-tilt-face-up |
| 5.2 | If no 4-head pause plan exists at the tilt, print upright and say so in the print notes. | CLAUDE.md (2026-12-01) |
| 5.2a | Tilt (owner now ~45 deg) only when the tilted print needs 0, 1 or 2 stops; 3 or more = print straight (owner: "2 stops: tilt"). Count printer STOPS (overlapping swap windows = one stop, `pause_plan.count_stops`) on the swap-minimising plan (`assign_heads_min_pauses`). JOB.yaml `printer.max_tilt_pauses` (default 2). | Owner 2026-12-03; MEM/print-tilt-face-up |
| 5.3 | Every pause and head plan is computed at the print tilt. | CLAUDE.md "Print orientation" |
| 5.4 | Count colours at every height with a 0.3 mm margin. More than 4 at one height = no plan at that tilt; name the colliding colours and offer merge / smaller tilt / upright. | CLAUDE.md |
| 5.5 | Quote hand-paint area upright vs tilted side by side when both leave paint. | MEM/print-tilt-face-up (2026-11-28) |
| 5.6 | Several people: **ONE PIECE exactly as Tripo made it** (couples, family of 3). NEVER split (parts, or separate objects / people moved apart on one plate) without asking the owner; only the 6-person family 70th was split, with his OK. Find the pause plan on the whole piece: min-pause planner at the print tilt, and if none, scan turn about Z x tilt (`projects/couple_gown_sherwani/tools/orient_scan.py`). Couple r6: turn 20 + tilt -45 = 1 stop. Split ONLY for big models (like the 6-person family) or when no turn/tilt gives a pause plan, and ONLY after the owner says yes (owner 2026-12-05: "Splitting only for big models or impossible to print with pause models only after asking me"). Benchmark split copies in an agent worktree (never printed) are allowed. | Owner 2026-12-05: "But who said you to split never split before asking me"; "no not like this the same way it come from tripo the same way we printed family of 3 why you spliting them even in same place please stop hallucinating" |
| 5.7 | Plane-cut soles flat: at least 80 % of the footprint in contact. | MEM/flat-soles-for-gluing; JOB_SPEC_TEMPLATE.md sec. 5 |
| 5.7b | **Shoes: ONE flat sole, no heel step.** The whole shoe bottom (heel AND front, the arch between filled) is one flat plane on the floor, so it glues to the base over its full area. The plane cut alone (5.7, <= 1.5 mm, 80 % contact) leaves Tripo's heel block and arch gap (up-down soles that do not glue well). Fill the arch down to the floor inside the shoe outline before the cut; check from below. **Built in since 2026-12-23:** `fig.py soles` fills it by default (`solecut.flat_soles`), `check_ready.py` FAILS a print file with an uneven shoe, seat or any other bottom that is glued (owner 2026-12-24) (`scripts/qa/sole_flat.py`; a kneeling knee or paws: `--soles "reason"`). | Owner 2026-12-19, photo of printed black shoes with heel blocks: "Fron now on don't make shoes like this let shoe be flat which helps to glue well not up down like this"; again 2026-12-23: "always make shoes like flat to glue not heals or 2 size" |
| 5.7c | **Every shoe, seat and knee on ONE level that touches and glues to the base**: solo, couple, family (owner 2026-12-25: "always i want both shoes and everything should be same level which touches and glues base unless the design don't support it"). Look at it in the picture and in Tripo first (a lifted heel, a walking foot, one person higher = ask or fill down); `sole_flat.py` counts the bottoms on the floor and `check_ready.py` FAILS a shoe that hangs 0.3-14 mm over it. Only a pose that needs it (crossed legs, jump, kick) passes with `--soles 'why'`, and the owner is told. | sole_flat.py `lifted`; OWNER_REQUESTS 2026-12-25 |
| 5.8 | Base: text only. No heart or ornament unless asked. | MEM/base-no-heart-unless-asked |
| 5.8b | Base: the **smallest** base that holds the figure: 15 mm tall, 4 mm top margin, 10 mm setback, 6 mm corners, width = figure outline + 2 x 0.8 mm clearance + 5.6 mm (about 2.8 mm rim), plaque letters 7.5 mm. These are the `pipeline/basekit.py` defaults; go bigger only when the owner asks. Bust example: 120 x 107.5 x 15 mm, 1 h 44, 63 g (was 125 x 122 x 22, 2 h 29, 91 g). | Owner 2026-12-11: "Always go smaller shorter and as minimus bases can go it will be easy to pack and ship" |
| 5.8c | **Base never wider or deeper than the body** seen from above (least: shoes + 3 mm a side, stands on a 10 degree slope); wider only for text that cannot be read otherwise or an approved design. Then the smallest box: `projects/packaging/box_size.py W D H`. Couriers charge by box size. | owner 2026-12-25: "we reduce base as much as possible and we need to save on courier" |
| 5.9 | Deliver `paint_color` only. Never colorgroup, never basematerials (Snapmaker Orca imports them blank). | CLAUDE.md; P/barista/README.md |
| 5.10 | During a pause any head can be unloaded and loaded; which head is mounted does not matter. | MEM/tilt-breaks-height-swaps (owner 2026-11-18) |
| 5.11 | After a U1 firmware update, gaps in prints are a per-toolhead z-offset problem, not the model. | MEM/u1-per-toolhead-zoffset |
| 5.12 | Every TILTED print file gets a support ENFORCER painted on the model's base (the flat bottom of a bust, the soles of a figure): tilted, that face is a 45 deg overhang over the plate. `tilt_project.py` does it by default (`--support-base 2.0`: faces pointing down within 2 mm of the lowest point, Orca `paint_supports="4"`; 0 = off). | Owner 2026-12-04 (screenshot of the bust base painted green): "for tilted models always paint support like this so it prints right being tilted" |
| 5.13 | Layers: **0.16 mm for the whole print**, every READY file. `tilt_project.py` default `--layer 0.16`; `--fine-from` (the retired split) is refused unless `--mixed-layers`. Cost measured on the jeans figure 130 mm at -45 deg: all 0.16 = 7 h 25 min vs 0.20 body / 0.16 face = 6 h 18 min (about 1 h more per figure). If layer_height ever differs from the preset, it must be listed in `different_settings_to_system[0]` or the Orca GUI resets it (`tilt_project.py` writes it, `verify_3mf.py` fails a file without it). History: 2026-12-04 to 12-05 the rule was 0.20 body + 0.16 from the face up (height-range modifier, object id = 1-based object index). | Owner 2026-12-05: "from now let all print in 0.16 only by saving 1 hours quality getting loss" (replaces 2026-12-04: "now to keep 0.20mm for all and 0.16mm only for face?") |
| 5.14 | When a model is split and glued (only with the owner's OK, rule 5.6): **every glue joint goes BEHIND**, on the back or in a hidden place, never on the front or anywhere seen from the front or the 3/4 views. Plan the cut so the seam sits on the back of the arm/shoulder or behind a person; show the joints on the turnaround (front + 3/4 + back) and say where each seam is before the owner approves the split. Family 70th (already printed): its arm/hand joints are on the front and visible; not changed. Also (owner 2026-12-06, boy photo): (a) every cut or contact face that can show gets the colour AROUND it (the boy's head, cut where it touched mom, kept a rough skin patch in his black hair); (b) the two faces of a glue joint must be ONE clean flat cut, identical on both parts (mom's wrist faces were separate rough caps that do not close). | Owner 2026-12-06: "the gluing part all and front and visible ... for family model which needs glue i want glue parts to be behind so it wont be visible from front" |
| 5.14b | **Glue fit is checked before every READY file of a split model**: `scripts/qa/glue_fit.py A.npz B.npz` (both parts in the working frame) must PASS: caps meet (p95 <= 0.05 mm), one floor height, and no outer surface inside the other part by > 0.1 mm. Tripo fuses bodies where they touch, so after a split the surfaces next to the glue face can cross by ~1 mm (couple green saree: up to 1.18 mm) and the printed parts will not close. Fix: `projects/couple_green_saree/color_v8/ready/push_out.py` alternated A->B, B->A (x4) until both <= 0.05 mm; manifold3d boolean failed on these meshes (coincident caps). Owner paints READY files in Orca right away, so a fit fix after sending costs him a repaint. | Owner 2026-12-14: "didnt you check glue and all when giving print file?" |
| 5.14c | **Way-in test before every READY file of a split model**: `scripts/qa/joint_path.py A.npz B.npz` must PASS (a free direction exists), with a 0.12 mm gap on the glue faces (`scripts/qa/joint_relief.py`). Zero overlap at rest is NOT enough: the printed saree couple could not be closed (hooks of 2.1-2.4 mm). Tell the owner from which side to push. Both glue tests run inside `scripts/ready_checks.py --glue-with PARTNER.npz ...` (owner 2026-12-18: "include both glue test on print ready module"); a split part without it FAILS. | owner photos 2026-12-18 |
| 5.14d | **Split models glue with NO sanding** (owner 2026-12-18): before building any READY file of a split model, run `scripts/qa/glue_ready.py PART.npz ... --names a,b,... --out DIR --printed <parts already printed>`. For every glue joint it runs joint_path; if there is no way in, joint_relief cuts the hooks off the part NOT yet printed (exact boolean along its way in + ~0.2 mm glue room, hidden glue faces only), then joint_exact (0.1 mm print error) and joint_path again. Build the READY files from DIR/*.npz; ready_checks --glue-with must then PASS. Measured: family of 6 (glued smoothly) has 31-102 free ways in per joint and 0.27-0.81 mm glue gap; family of 4 v3 had 0 free ways, 0.2-0.3 mm hooks, 0.12 mm gap -> after the fix 1-11 free ways, exact PASS, gap 0.26-0.33 mm, nothing visible from the front (1-2 px at 35 deg). Never tell the owner to sand. | Owner 2026-12-18: "make sure it glues perfectly without sanding or anything only for split models" |
| 5.14e | **Split models are done the family-of-6 way, or not at all** (saree couple 2026-12-18/19: wrist joint on the FRONT, bride could not seat, glue gap grew, two rounds of cover pieces failed). Before ANY split READY file: (1) every seam behind the figure (5.14), shown to the owner on front + 3/4 + back with the seam lines drawn, BEFORE printing; (2) glue_ready + ready_checks --glue-with PASS (5.14b-d: free way in, 0.27-0.81 mm glue gap like family of 6); (3) the owner is told from which side each part slides in. Never fix a gap afterwards with small curved printed covers: a 0.9 mm curved strip prints rough at 0.4 mm nozzle, and a cover printed on another printer/spool never matches (A1 white vs U1 Pure White). If a gap still shows: flat strips on the SAME spool, printed with no supports, bent by hand (`color_v8/cover/flat_strips.py`), or a paint pen. | Owner 2026-12-19: "make sure next time this don't happen so much headache family 6 was better" |
| 5.15 | Printers: every **base** (plinth, plaque), and **any part with few or no colour changes** (owner 2026-12-17: "Saint pot goes on A1 anything with little and no color changes goes to A1"), prints on the **Bambu Lab A1**; every **figurine** on the **Snapmaker U1**. Deliver bases as a Bambu A1 project 3MF sliced by Bambu Studio CLI (0.20 mm "0.20mm Standard @BBL A1" for bases, owner 2026-12-07 "Yes, 0.20 for bases"; figurines stay 0.16 per 5.13; Textured PEI, colours per slot), warning_message empty (MEM/check-in-bambu-before-sending). Base settings (owner 2026-12-07): 3 walls, sparse infill 10 %, Cross Hatch; a plain base (no text) is 10 mm tall. | Owner 2026-12-06: "bases always goes to bmabu lab A1 and figurine U1"; 2026-12-07: "settings for base from next walls 3 and this 2 in screenshot" (10 % Cross Hatch) |
| 5.15b | Coloured figurines go to the A1 only in a rush (many orders, shipping close), and then only the pieces with the FEWEST colour changes (owner 2026-12-18: "what has less colors change only that for a1 when only many orders and shipping nearby"). A1 time = U1 time + ~1.3 min per colour change (boy 7.3 -> 25.8 h, three men 17.2 -> 54.7 h, bust groom 8.0 -> 19.9 h). File: `a1_base_project.py` with the U1 file's settings, support_style=tree_organic; fragile_gate + support_touch on the A1 slice. |
| 5.16b | **Useless colour changes**: at the READY step run `scripts/change_reduce.py READY.3mf --report-only` (after tilt_project, before check_ready). It repaints only faces never seen from 124 directions (upper hemisphere of the display frame + horizon, 4096 px id buffers, 1-ring safety margin) and never adds a head to a layer. Write the repainted file (`-o`) only when the report shows `hidden_only` (head, layer) slots. Measured 2026-12-15: Krishna 0 of 2,588 slots hidden-only (1,749 changes stay 1,749; 18h19m19 vs 18h19m20 for the same container), kurta boy 0 of 1,371, couple bride 0 of 2,962, couple groom 1 of 2,819: on our figurines every head on every layer prints some VISIBLE face, and the slicer's per-layer head sets match the surface paint (Krishna: 2,556 printed vs 2,588 painted slots; Orca's shell projection added 0), so hidden paint is not what drives the changes. Repainting visible slivers < 0.067 mm2 per layer (one line x one layer, `--sliver`) saved 1 change (1,748). What costs time is the prime tower (~31 % of Krishna's printed filament). Krishna test slices, one setting each, vs the same re-zipped file (18h19m20, 211.65 g): prime_volume 20 -> 10 = same changes, 17h47 (-33 min), 198.6 g (-13 g); prime tower off = 13h33 (-4 h 47), 145.9 g (-66 g; print-quality risk untested); flush_into_infill = 18h30, 211.65 g (no gain); mmu_segmented_region_max_width 1.2 = 1,808 changes, 18h49, interior goes to head 1 (silk gold 91.5 g) (worse). Note: Orca CLI slices of the same paint vary with the zip container (original 18h08 / 209.5 g twice, a byte-identical re-zip 18h19 / 211.65 g): compare like with like. Settings stay the owner's until he decides (section 10 row 9). | Owner 2026-12-15: "reduce useless color changes and time" |
| 5.16 | Figurine infill: **Gyroid** (owner 2026-12-07 "Go for gyroid"; replaced Adaptive Cubic the same day), **density 10 %** (owner 2026-12-07 answer "10" to "10 % or 15 %?"), 3 walls, every U1 READY file; `tilt_project.py --infill gyroid` is the default (`--infill-density 15%` to change, `--infill keep` for the template). Measured 2026-12-07, Snapmaker Orca, owner settings, only infill changed (mom / grandma v3): Cross Hatch 10 % 9h47 / 7h39; Adaptive Cubic 10 % 9h41 / 7h29; Gyroid 10 % 9h52 / 7h44; Gyroid 15 % 10h05 / 7h59 (+3-4 g). Strength not measured (slicer only): Gyroid is the usual strongest all-direction pattern; walls carry most of a figurine. Bases keep Cross Hatch (5.15). | Owner 2026-12-07: "Ok from next for figurine use adoptive cupe", then "Go for gyroid", then "10" |

## 6. Delivery

| # | Rule | Source |
|---|---|---|
| 6.1 | Every file gets `verify_3mf.py` and `print_gate.py --slice`. | CLAUDE.md "Handoff reporting" |
| 6.2 | The report states: path, W x D x H, filament count with hex list, watertight / open edges / bodies, face % per colour, deviations from the approved art, and which checks were actually run. Say plainly if it was never opened in a slicer. | CLAUDE.md |
| 6.3 | Print notes state the tilt and the pause heights at that tilt. | CLAUDE.md |
| 6.4 | Before calling anything done: render the EXPORTED file from every side and show large face close-ups. | MEM/verify-before-declaring-done |
| 6.5 | Never sign off from `colorize_3mf.py --preview` or from slicer screenshots. | EXP-020; CLAUDE.md |
| 6.6 | **Fragile-parts check: ALWAYS, ONCE per job**, only after the owner approves the model COLOURING (owner 2026-12-11: "Only after model coloring is approved by me"), before any READY file: `fig.py gate --fragile --slice` (or `fragile_gate.py`, with supports, at the print tilt). Fix what fails (glasses, locks, strands: docs/FRAGILE_PARTS.md), then report every thin feature in plain words with numbers: joined %, free span, thinnest section, reach (bust mala example: 100 % joined, 0 mm free, >= 12 mm2, reach 3.7 mm). Not repeated on every colour round; repeat only if the geometry changes. | Owner 2026-12-11 (after "The bust's Mala is strong and won't break?"): "Always run this all check fragile parts check only once after art approved" |
| 6.6b | **Leak check on EVERY print file, before it is handed over**: `scripts/qa/leak_sheet.py` on the final mesh (clay beside paint: every head at 0 / +-35 / +-60, from above and below, plus the body), every sheet looked at; uncoloured edges and leaks fixed first. Also after a geometry fix. Approved colours do not replace it. | Owner 2026-12-17, circling the three men: "Please always check for uncolored edges and color leak before giving print file" |

## 7. Previews for the customer

| # | Rule | Source |
|---|---|---|
| 7.1 | Filament colours + designed eyes. Never the Tripo texture. | MEM/previews-in-slicer-colours |
| 7.2 | Flat-lit, no ambient-occlusion shadow look. | MEM/previews-normal-not-shadow |
| 7.3 | Hero render = straight FRONT full figure, never 3/4. | MEM/hero-render-recipe |
| 7.4 | Always a turnaround: front / right / back / left, one locked lens. | MEM/always-four-side-turnaround |
| 7.5 | Plain light studio sweep. No props, no wood. | MEM/renders-no-props |

## 8. Working rules for agents

| # | Rule | Source |
|---|---|---|
| 8.1 | Read `SESSION_LOG.md` first; update and commit it after each step; stage specific paths only, never `git add -A`. | SESSION_LOG.md; MEM/figurines-stage-specific-paths |
| 8.2 | Never write `.env`. | CLAUDE.md |
| 8.3 | On Windows a stopped run can leave python children alive; kill them before rerunning. | MEM/taskstop-leaves-children-windows |
| 8.4 | Re-fit geometry numbers on every new mesh; never reuse another model's millimetres. | MEM/fit-geometry-per-model |
| 8.5 | One agent owns a job's colouring at a time (new in V2; see WORKFLOW_V2.md section 8). | CF neon works/AUDIT.md; reports internal audit |
| 8.6 | Always use the GPU AND all CPU threads (`scripts/speed.py`): big array math over faces on the GPU (CuPy, RTX 3050: x49 on 3.4 M faces), per-element loops in Numba `parallel=True` (x9 on 12 threads), independent views / parts / circles in `speed.pmap`, KD-tree queries with `workers=-1`, geometry edits on a local `speed.crop` + `speed.splice`, not the whole 3 M-face part. Renders go to the RTX 3050 through the e3d venv's sitecustomize.py (check `python scripts/speed.py`: OpenGL must say NVIDIA). | Owner 2026-12-05: "use both cpu and gpu effectively always to speedup"; MEM/gpu-render-nvidia |
| 8.7 | **F1 trial (2026-12-05):** Tripo at ~2 M polycount (owner decision 2026-12-05: "also reduce the polycount in tripo while generating"; never below ~1.5 M in Tripo), or decimate to 1.4-2 M with UVs before painting (never below ~1.4 M, EXP-066); a fast automatic first pass to a gated candidate in minutes; small raised parts locked by height above a fitted surface (Gemini); fix rounds only on owner circles. Judged on the couple's fixtures against the slow method; revert to tag `pre-F1` if quality drops. | docs/F1.md; owner 2026-12-05 "name it F1 if quality drops we will revert" |
| 8.8 | **Storage: pack working meshes after every round** (`scripts/npz_store.py pack projects/<job> --recent-min 0`, run by the coordinator when a round reports). Lossless: every array is kept once, compressed, by content hash; `x.npz` becomes `x.npz.packed.json`, and `np.load` in the e3d venv restores it on first use (sitecustomize hook), so no script changes. Colour-only steps then cost a few MB instead of a full 50-130 MB mesh. Never delete rounds (training data); `npz_store.py unpack DIR` restores a whole folder; `gc` drops unused store objects. Selftest `scripts/selftest_npz_store.py`. | Owner 2026-12-15: "Why you won't color and fix in same model and always copy ... which fills storage", then "Yes make that fix for all jobs" |
| 8.9 | **Strong by default, hidden from the front.** Every fragile-gate FAIL is fixed in the READY step without asking: hidden ribs/webs from behind, deepen from behind, fill hidden gaps under folds, support blockers; coloured as what they touch. Before/after at yaw 0 / +-35 must be identical (back view shows the change). Re-run fragile until all rows PASS or each remaining row is explained with numbers. Ask only if a fix would show from the front. | Owner 2026-12-15: "everything should be strong in all models and look same from front" |

### Never retry (measured failures)

| Method | Evidence |
|---|---|
| Majority filter as the leak cure by itself; ICM as the main method | EXP-038, EXP-092 (kept only as the tail step `mode_filter.py` before contour split) |
| `--black-chroma` without a mid-dark slot | EXP-022, EXP-030 |
| k-means texture routing as the colour decision | EXP-033, EXP-088 |
| Dihedral crease patches (E2), relief-object absorption (E3), height-limited curl fill (E6) | P/family_70th_birthday/color/experiments/LOG.md |
| Enlarged eyes, ellipse eyes, texture-blob eyes, brown irises | MEM/printed-eye-construction |
| Re-rendering a realistic face to get printable eyes | EXP-063 |
| Mouth sculpting, smile-line painting, lipstick | CF man-with-drink-r4 (21 mouth variants); JOB_SPEC_TEMPLATE.md |
| Two-tone hair in print | MEM/two-tone-hair-dry-brush |
| PyMeshFix on small parts; repeated repair passes | EXP-067 |
| ChatGPT side views of couples or groups | MEM/chatgpt-side-views-lose-pose |
| `ai_completion` to close segmented parts | EXP-018 |
| colorgroup / basematerials delivery | EXP-036; P/barista/README.md |
| Single-ray frame lock; raised-ring frame test; "chunky parts within 0.5 mm of the frame" | SESSION_LOG.md family 70th |
| Joining two separately generated people | P/tripo_body_join, P/separate_couple_generation (about 730 credits, nothing accepted); EXP-078, EXP-084 |
| Procedural arm re-poses (cut + swing, bend + twist) | P/family_70th_birthday/README.md |
| contour_split `--iter 2` or more | P/couple_garland_bust3 README ("ITER 2 ate thin eye-white crescents"); CF PLAYBOOK L152, L224 |
| Z clamp on faces after contour split | CF neon works/g_hiker/METHOD.md step 7 |

---

## 9. Contradictions settled

### 9.1 Iris radius (0.52 / 0.55 / 0.56 / 0.62 / 0.7 / 0.8 / ~1.05 x opening)
The numbers measure different things in different styles.
- **Pixar: 0.52 x opening height.** This is the owner's newest rule, written from his own printed
  reference figures (MEM/printed-eye-construction, 2026-12-01). The garland rule "radius = opening
  half-height" (0.50) and Gemini's hiker (r 3.22 in a 5.73 mm opening = 0.56; CF `neon works/g_hiker`) agree
  within drawing error.
- **Semi-realistic: 0.8 x VISIBLE opening height, clipped by the lids.**
  - 0.55 and 0.62 were tried on the barista and "read as a dot" (P/barista/tools/fix_r3.py L85-89; MEM).
  - 0.7 is only a floor in the cap bust code (`R = max(texture r, 0.7*h)`, CF `claude works/cap-bust/tools/design.py`);
    the approved cap bust used r 1.49 / 1.39 mm (P/cap_bust/README.md).
  - 1.05 is man-with-drink measured against the traced lid points; against the visible height the same eye is
    2.3 / 2.8 = 0.82 (MEM/printed-eye-construction).
  - 0.38 (family #00025 `roundify.py`) is a pupil, not an iris, and its automatic printed-eye attempt "made
    black blobs" (CF `claude works/family-00025` README).
  - Exception: when the visible opening is under about 0.7 mm the iris is capped so white shows on both sides
    (army couple v7: almond 2.72 x 0.61 mm, r 0.50; P/couple_army_doctor/README.md). That is a face-scale warning
    (rule 3.11), raised at the feasibility stage, not a new ratio.

### 9.2 Lash width (0.20-0.40 mm vs a 0.4-0.8 mm printable minimum)
- **Pixar: 0.45-0.5 mm** (owner rule 2026-12-01). At or above one 0.4 mm nozzle line.
- **Semi-realistic: 0.22 mm, as drawn on the approved cap bust** (P/cap_bust/README.md) and on the printed army
  couple (P/couple_army_doctor/README.md).
- The printability evidence is missing: no job README records whether a 0.22 mm (or 0.12 mm) lash came out in
  plastic, and no G-code was checked for it. Slicer documentation says features under about 0.1 mm are dropped and
  thin ones are widened toward 0.34 mm (Bambu wall-generator wiki); community reports say lines under 0.5 mm "get
  lost or blob". So 0.22 mm is an approved LOOK in the preview, not a proven print.
- Settlement: keep 0.22 mm for semi-realistic because the approved job wins. Phase 2 adds a G-code check that
  reports, per designed feature, whether its filament is actually extruded there. **OWNER CONFIRM:** if the check
  shows semi-realistic lashes drop out, raise them to 0.40 mm (the Codex PLAYBOOK L16 / L67 "lines >= 0.4 mm").

### 9.3 Pause margin (0.25 / 0.3 / 0.5 / 1.0 mm)
These are three different checks, and each keeps its own number:
- **0.3 mm = colour-counting margin** when testing whether a plan exists at a tilt (CLAUDE.md;
  `scripts/pause_plan.py --margin`, default 0.3).
- **0.5 mm = minimum gap between the last old-colour face and the first new-colour face around a pause.** The only
  sliced and printed plan used ">= 0.5 mm, asserted" (army couple v6/v7, P/couple_army_doctor/README.md). The
  0.25 mm in `scripts/export_paint.py` L69 and in the v1-v5 exporters was never printed; Phase 2 raises it to 0.5.
- **1.0 mm = design target** when the gap can be made by a plane cut before contour split (Gemini's method, gaps
  0.90-2.01 mm; CF `neon works/g_hiker/out/print-notes.txt`). `pause_plan.py assign_heads_segments(min_gap=1.0)`
  already uses it.
- Rule: plan at 0.3, design for 1.0, refuse to export under 0.5.

### 9.4 contour_split iterations
- **`--iter 0 --t-iter 4`** is the default (tool defaults; CF PLAYBOOK L152-153).
- `--iter >= 2` is banned (ate eye-white crescents).
- `--t-iter 10` is allowed on garments: it is what produced the delivered family v10 (docs/COLOUR_CHAIN.md).
- `--iter 1 --t-iter 6 --protect-folds 20` only on strap and garment edges with a keep mask over faces
  (CF g_hiker METHOD step 7).
- Always after plane cuts and locks, exactly once per build.

### 9.5 `--black-chroma` default
Off. It only helps when the palette has a mid-dark slot (EXP-022, EXP-030). In Workflow V2 the texture no longer
decides colours, so the flag matters only in the legacy `colorize_3mf.py`.

### 9.6 Pixar head size (1/3 vs 40-50 %)
**About 40 % of the figure's height.** The live Studio prompt asks for 45-50 % and then always runs a
proportion fix to "about 40 %" (`website/yourideas3d/lib/ai/render.ts` L61, L65, L87). "About a third"
(MEM/pixar-style-means-chibi, 2026-11-17) is older wording. Rule 1.5 forbids changing the prompt, so the prompt wins.

### 9.7 Slicer version and the CLI crash
- **Since 2026-12-22 check slices use Snapmaker Orca** (`slice_cli.py` default, the program the owner prints with; upstream Orca 2.5.3 packs its presets away). The lines below are the older rule.
- Check slices use **upstream OrcaSlicer 2.4.2** at `C:\Program Files\OrcaSlicer\orca-slicer.exe` (file version
  read on 2026-12-01: 2.4.2; `scripts/slice_cli.py` L43; EXP-094).
- The Snapmaker Orca CLI crashes on these files (SESSION_LOG.md 2026-11-30: "Snapmaker Orca 2.4.1 still
  crashes"; P/cap_bust/README.md). The owner slices in the Snapmaker Orca GUI.
- So a CLI slice is a CHECK, not the print file. The report must say "sliced with upstream OrcaSlicer 2.4.2 CLI;
  not opened in Snapmaker Orca" unless the owner's own G-code was verified.

### 9.8 Orca "Add pause" vs `insert_m600.py`
- The owner adds pauses in the GUI: Preview, layer slider, right-click, "Add pause". It writes
  `machine_pause_gcode`, which is M600 on the U1 (CLAUDE.md "When the owner sends a G-code").
- `scripts/insert_m600.py` edits G-code we do not deliver. Keep it only to add pauses to our own check slice.
- Print notes give the pause as a height at the print tilt AND a layer number for his layer height.
- When he sends a G-code: `verify_gcode.py --model ... --detect --expect-pause ...` and report any missing pause.

### 9.9 Tilt vs upright
Try the tilt first. If no 4-head plan exists there, or the plan needs more than TWO stops (rule 5.2a, owner
2026-12-03: "2 stops: tilt"), plan upright and say so. The "largest tilt with ~1 mm windows" offer (grandma 12 deg, 5 pauses)
was rejected by that rule. The hiker
"I want it tilted" (2026-11-27) is superseded by the 2026-12-01 rule. Upright prints need support blockers on
faces or "on build plate only" supports (CLAUDE.md option c).

### 9.10 Skin hex (#DEA485 vs #E2C4A6)
Two hexes, two jobs:
- **3MF `filament_colour` (slicer swatch): `#E6BAA8`**, the Numakers Apricot swatch (#E5BAA9 on the product
  page). It is in the approved cap bust and the printed family file (P/cap_bust/README.md;
  P/family_portrait_compare/output_r2/README.md; `scripts/export_paint.py` example).
- **Previews and renders: `#DEA485`**, measured from the owner's own prints after he rejected #E2C4A6 as "too
  bright" (MEM/filament-stock "CORRECTION, later on 2026-11-17"; `projects/pixar_filament_color.py` L15).
- `#E2C4A6` and `#E8A87C` are retired. `#E2C4A6` appears in no job file; only the memory index line still
  carries it. **OWNER CONFIRM**, because the Phase 1 brief quoted #E2C4A6.

### 9.11 trimesh in job tools vs "no trimesh in the pipeline"
Five scripts import trimesh today: `meshops.py`, `crease_snap.py`, `colorgroup_to_painted.py`, `figurine2.py`,
`verify_3mf.py`. The reason for the rule (CLAUDE.md "Architecture note") is that general loaders re-weld vertices
and drop paint. Restated rule: **no general mesh loader on the read/write path of a deliverable; 3MF and GLB go
through `mesh3mf.py` / `glbread.py` only.** trimesh and embreex may be used for ray casting and for the
independent second opinion in `verify_3mf.py`, always with `process=False`.

### 9.12 Couple heights
CLAUDE.md says "man 120, woman 110, run separately". No job in `projects\` or in Codex-figurine did that; every
couple is one 150 mm mesh (the one size-keyed pair measured 149.9 / 129.1 mm, P/separate_couple_generation/regen_v2),
and separate generation plus joining cost about 730 credits with nothing accepted. Settlement: **a couple or
group is generated as ONE mesh at the ordered height (150 mm unless the job says otherwise) and printed as ONE
piece (rule 5.6, never split without asking). Sizes: 130 / 150 / 180 only, never 120 (next paragraph).**

**Sizes on sale: 130, 150 or 180 mm only (owner 2026-12-04: "We don't do 120mm our options are 130 150 180").**
**Plus 200 mm for semi-realistic full-body figures** (owner 2026-12-07: "I suggested them 20cm because it was semi realstic full body so the face get enough space for details"). Pixar/chibi keeps 130/150/180.
Never deliver 120 mm. Ask which size when the job does not say; the teal bust is 130. `JOB.yaml height_mm` must be one
of the three. `fig.py export` does NOT scale: scale the final npz (and declared.json regions) to the height first.

### 9.13 Tripo segmentation v1
Treat v1 as retired and pin `--seg-model v2.0-20260430`. SESSION_LOG.md (round 7 research facts) says v1 was
retired on 2026-12-01; CLAUDE.md says the date was unconfirmed on 2026-11-30. It could not be tested here (API
key 403, and the call costs 40 credits). The first approved use confirms it.

### 9.14 Smaller disagreements
| Topic | Settlement | Evidence |
|---|---|---|
| U1 colour budget "5" (MEM/printer-snapmaker-u1, September) | 4 heads; more colours only by pauses or parts | CLAUDE.md; every 2026-11 job |
| "Ship OBJ+MTL fallback", "always pass --obj" | Not needed for paint_color delivery; keep only in the legacy tool | No owner request for an OBJ in any November job README |
| "Colour from Tripo's texture, not the projected art" (MEM/clean-edges, 2026-11-18) | Superseded: art + geometry decide, texture is evidence | EXP-090, EXP-095; SESSION_LOG.md round 7 |
| Mode filter radius | 0.5 mm, 60 %, 3 passes, with protect masks | docs/COLOUR_CHAIN.md (identical to delivered v10) |
| `figurine-colorize/SKILL.md` L110 "colorgroup is the default" | Wrong; skills are rewritten in Phase 2 | SESSION_LOG.md "Known stale guidance" |
| `scripts/styles.py` L96 allows "dark brown or black" irises | Black only | rule 4.9 |
| Speck size limit | 0.3 mm2 in `print_gate.py`, 1.5 mm2 in `leak_score.py`, 0.20 mm2 in neon | Keep 0.3 as the gate (FAIL) and 1.5 as the score (report) |

---

## 10. Owner decisions still open (the conservative default is in force until he answers)
Phase 2 started on 2026-12-02 before these were answered. Nothing built so far depends on any of them.

| # | Decision | Default in force (owner to confirm) |
|---|---|---|
| 1 | Semi-realistic lash width if the G-code check shows 0.22 mm does not print (9.2) | 0.22 mm, as on the approved cap bust; no change until the print check exists |
| 2 | Skin hexes (9.10) | `#E6BAA8` in the 3MF, `#DEA485` in previews, as every delivered file already uses |
| 3 | "Man 120 / woman 110, run separately" (9.12) | Not retired: a couple is still one mesh at the ordered height only when the job says so; ask per job |
| 4 | Pixar head size wording (9.6) | The live Studio prompt is left untouched (about 40 %) |
| 5 | One agent per job (8.5) | No change to who colours what; the shared tools work for any agent |
| 6 | Review 0 plan sheet before colouring | Not introduced yet |
| 7 | Move legacy tools and old skills to `legacy/` | Nothing moved or deleted |
| 8 | Paid checks: de-lit re-texture 20 cr, Tripo v2 segmentation 40 cr, Meshy multicolour 10 cr | Not run |
| 9 | Prime tower on the U1 (5.16b, 2026-12-15): prime_volume 20 -> 10 (Krishna -33 min, -13 g, same changes) or a test print with the prime tower off (-4 h 47 min, -66 g; the tool-change macro already pre-extrudes, but ooze / first-line under-extrusion is untested) | Owner template unchanged (prime_volume 20, tower on) |
