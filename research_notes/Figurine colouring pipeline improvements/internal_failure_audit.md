# Internal failure audit: our figurine colouring pipeline (photo → Pixar art → Tripo → multi-colour 3MF → Snapmaker U1)

Written 2026-11-30 from local files only. No file was modified, moved or committed, and no paid API was called. Customer names are left out; jobs are named by folder or job ID.

**How this was gathered.**
- Read in full by me: SESSION_LOG.md, HANDOFF.md, HANDOFF_CODEX.md, CLAUDE.md, docs/COLORING_PLAYBOOK.md, docs/GEMINI_METHOD.md, all 45 memory files, and the per-job READMEs for family_portrait_compare (+ output_r2), couple_army_doctor, barista, hiker, cap_bust, man_black_polo, wedding couple, couple_garland_bust3 (+ SWAP_PLAN), couple_standing_v2 and separate_couple_generation (+ regen_v2).
- docs/auto_coloring.md: all headings, EXP-022/025/028/029/031/032/036/037/046/051/053–056/061–093 in full, the rest skimmed.
- Grepped for owner, client and round lines in the other 17 project READMEs and the four .claude/skills SKILL.md files.
- The Codex-figurine docs (AGENTS/CLAUDE/FIGURINE-AGENT-PROMPT, the wedding-u1-skill PLAYBOOK, LEARNING-LOG and NEW-MODEL-PROMPT, improvements/, scoreboard/, and the claude works / codex works / neon works READMEs, including the unmerged `origin/ccr-628df561-13xthk` branch) were read by a delegated read-only pass. Claims from them are cited to the original file it named. I spot-checked script counts and git history myself.

**Path abbreviations.**

| Abbreviation | Path |
|---|---|
| AC | `docs/auto_coloring.md` |
| PB | `docs/COLORING_PLAYBOOK.md` |
| GM | `docs/GEMINI_METHOD.md` |
| SL | `SESSION_LOG.md` |
| HC | `HANDOFF_CODEX.md` |
| P/<job> | `projects/<job>/README.md` |
| M/<name> | `~/.claude/projects/C--Users-tejas-Documents-figurines/memory/<name>.md` |
| CF/ | `C:/Users/tejas/Documents/Codex-figurine/` |
| CF/LOG | `wedding-u1-skill/LEARNING-LOG.md` |
| CF/LOG@ccr | the same file on the unmerged branch `origin/ccr-628df561-13xthk` |
| CF/PB | `wedding-u1-skill/PLAYBOOK.md` |
| CF/R1, R2, R4 | `claude works/man-with-drink{,-r2,-r4}/README.md` |
| CF/FAM | `claude works/family-00025/README.md` |
| CF/NM | `neon works/g_hiker/METHOD.md` |
| CF/FPRE | `neon works/family-00025-preprint/README.md` |
| CF/AUDIT | `neon works/AUDIT.md` |
| CF/ROADMAP | `neon works/ROADMAP.md` |
| CF/EXP1 | `neon works/experiment-01/RESULTS.md` |
| CF/SB | `scoreboard/SCOREBOARD.md` |
| CF/IMP | `improvements/` |

---

## 1. Which defect categories recur across jobs, and how many review rounds each job took

### Takeaway
The single largest source of review rounds is the **face**: eyes, pupil and iris size, brows, mouths, teeth and lips. Next come **colour leaks** at contacts and on thin parts (straps, scarves, beads, sleeves, fingers), and **art or pose errors** that force paid Tripo regenerations (wrong arms in ChatGPT back views, 4-finger hands, raised bindis). The three heaviest jobs each took 13 to 30+ recorded revision requests:
- **family #00025:** printed twice at a loss;
- **army-officer/doctor couple:** about 26 requests, 5 Tripo runs;
- **man-with-drink:** more than 30 rounds across 4 lines.

Only one job, the cap bust, was approved on its first colour pass.

### Cited Findings

#### Review rounds per job (recorded owner or customer revision requests)

| Job | Recorded revision requests | Paid Tripo runs | Physical print | Dominant triggers | Source |
|---|---|---|---|---|---|
| Family #00025 (`family_portrait_compare`) | **≥13** colour/geometry rounds, 11-21 → 11-30 (v1–v10), plus the earlier remake. The remake was needed because the "faces drifted in the printed model". Codex git shows 19 commits on 11-21 between 16:16 and 19:11, 15 of them tagged "(owner)". | A, B, D at 55 cr each, plus H3.5 0525f468 at 60 cr: **225 credits** (C and E were free retries) | "already been printed twice at a loss" | Hair/brows, bracelet, beads, collar/neck, leaks, lips, 4-finger hands, "twisted" SDF hands, edges | [P/family_portrait_compare](projects/family_portrait_compare/README.md); [SL](SESSION_LOG.md); [CF/FAM](../Codex-figurine/claude%20works/family-00025/README.md) |
| Army officer + doctor couple | **About 26** owner requests from 11-20 to 11-30. At least 7 of them are about her eyes or pupils, for example "why left and right pupil sizes differ" and "pupil size and shape still different". | 3d964c6f (55), 71d140fb (60), 57076db8 (cost not stated, rejected), 4219fa6f (60, "2 pocket hands"), 9760d61b (60): **≥235 credits** | Printed upright 11-28. It would not glue: curved soles. | Eyes/irises, teeth, lipstick, brows and jagged edges, leaks, wrong arms in ChatGPT back views, tilt/pause | [P/couple_army_doctor](projects/couple_army_doctor/README.md); [SL](SESSION_LOG.md); [M/flat-soles-for-gluing](memory) |
| Man-with-drink (`man_black_polo` + CF) | **v1:** rounds 1–5. **r2:** reviews 2–6. **r3:** a likeness regeneration ("resemblance is very less"). **r4:** 19 owner iterations, 15 of them on the mouth. **v2:** rounds 6–10 on the cloud branch. Total **>30**. | d3a4cb08, 44d6aa1e, f40b6cef at 55 each: **165 credits**. The v1 and v2 models were extra (cost not in these files). | Not sliced, no print recorded | Mouth/teeth, likeness/head tilt, brows, whisky leak onto fingers, two-tone hair | [P/man_black_polo](projects/man_black_polo/README.md); [CF/R4](../Codex-figurine/claude%20works/man-with-drink-r4/README.md); [CF/LOG@ccr] |
| Hiker | 1 colour pass + **5 owner leak/colour rounds**, then sent to Gemini; then a dispute over the tilt plan | 411de91b (60) | Print cancelled: no navy spool | Strap/scarf/shoe leaks, floating stick tips, tilt with 5 colours at one height | [P/hiker](projects/hiker/README.md); [M/learn-from-gemini-neon](memory) ("ask for leak fixes five times on the hiker") |
| Barista | **≥5**: first pass; eye fix 11-17; round 3 on 11-21 (Orca import, eyes, leaks, edges, text); 11-22 non-manifold edges + eyes; enlarged eyes rejected 11-22 | none (customer-supplied GLB) | Sliced by the owner in Orca | Orca imported uncoloured, eyes, coffee leaks, hair/brow edges | [P/barista](projects/barista/README.md); [PB](docs/COLORING_PLAYBOOK.md) barista section |
| Garland couple (`couple_garland_bust3`) | **≥8**: views rejected (bun, wrong right view, an added hug); "Pixar" re-done as chibi; maroon groom; old model preferred; face pass ("eyes worst", beard edges, no black in mouths); re-texture; tilt overlap | 6e467a7b (55), re-texture 111f22af (20), plus earlier H3.1 runs | Printed (sliced tilted, per AC EXP-091) | Eyes, beard edges, baked shading, tilt overlap | [P/couple_garland_bust3]; [AC EXP-090/091]; [M/printed-eye-construction]; [M/clean-edges-contour-split] |
| Wedding couple family of jobs (wedding couple, traditional_couple_150mm, tripo_body_join, couple_meshy, separate_couple_generation, couple_likeness) | Lashes erased; shoulder shelf and cheek lines found by the owner; crumpled cheek bands; two joined models rejected on face quality; bust rejected outright as "totally different people" | Many (the groom needed H3.0 because H3.1 "sculpted open eyes on 8 of 8 tries") | Not recorded | Likeness, faces at 20 mm head scale, joins | [AC EXP-071/087]; [M/verify-before-declaring-done]; [M/figurine-faces-need-scale]; [P/separate_couple_generation/regen_v2] |
| Cap bust | **0 rejections.** The customer approved the first colour pass. | 36315f76 (60). An earlier run silently failed after about 75 minutes and was refunded. | Not recorded | none | [P/cap_bust](projects/cap_bust/README.md) |
| Earlier jobs (Sep–Oct) | **livetest:** 3 rounds (eye whites printed skin; gold border should have been silver; brown brows and irises). **Saffron figure:** reused palette, reversed faces, beard mottling, brown iris. **Statue:** distorted eyes, broken brows. **greenshirt:** blank face, ragged beard. **Keychain:** Tripo failed outright (~35 cr). | | livetest round 1 was sliced in Orca | Eyes, palette, mesh winding | [P/livetest]; [AC EXP-029/031/032/046/062–065/069] |

#### Defect categories: recurrence across jobs

1. **Eyes, pupils, irises and lashes. At least 10 jobs.**
   - Recorded cases:
     - livetest: eye whites printed skin ([AC EXP-029]);
     - statue: "distorted eyes" ([AC EXP-046]);
     - realistic bust printed blank ([AC EXP-063]);
     - wedding: lashes erased by despeckle ([AC EXP-071]);
     - garland: "eyes worst" ([M/printed-eye-construction]);
     - barista: left eye (11-17), brown eyes (round 3), and enlarged eyes rejected: "why eye size so weird" ([P/barista]; [M/printed-eye-construction]);
     - family: pupils "round and equal on both eyes" ([P/family_portrait_compare]);
     - standing bust: "eyes and eyebrows not colored properly" ([AC EXP-089]);
     - man-with-drink v2 round 7: round pupils ([CF/LOG@ccr]);
     - army-doctor: 7 eye complaints in v7 alone ([P/couple_army_doctor]).
   - Root causes the records name:
     - the texture has no sclera ([AC EXP-029/046/055/062/063]);
     - per-triangle paint turns iris arcs into straight lines ([M/fit-geometry-per-model]);
     - traced on the texture instead of the sculpt;
     - designed in the world front view on a turned head ([M/printed-eye-construction], 2026-11-28);
     - identical iris radius clipped by unequal openings (same source).
2. **Mouth, teeth and lips. At least 7 jobs.**
   - man-with-drink r4: 15 of 19 owner iterations were the mouth. At least 5 were reverts: creases, pink lip band, all pink, black interior, Codex mouth ([CF/R4]; [P/man_black_polo]).
   - man-with-drink r2: reviews 2–4 on lower teeth, including "Tripo lower teeth clay" ([CF/R2]).
   - Garland: "mouth should not have black" ([M/clean-edges-contour-split]).
   - Barista: black line under the teeth; skin between moustache and teeth ([P/barista]).
   - Army-doctor v7: "teeth top looks worst"; lipstick added, then removed ([P/couple_army_doctor]).
   - Family round 4: "Lip looks horrible". The file had skin lips; the pink was hand-painted ([P/family_portrait_compare]).
   - Standing rule from these: never black in a mouth ([M/previews-normal-not-shadow]).
3. **Brows, hairlines, beards and hair edges. At least 8 jobs.**
   - livetest round 3: brown brows ([P/livetest]).
   - Statue: broken brows ([AC EXP-046]).
   - Realistic bust: ragged beard and moustache ([AC EXP-064]).
   - Barista:
     - brows printed white ([AC EXP-080]);
     - brow and moustache edges "not smooth" (round 3).
   - Family:
     - hairlines, curl and baby brows (11-21);
     - "why you destroyed eyebrows", after edge smoothing ([PB], 2026-11-21).
   - Garland: beard edges ([M/clean-edges-contour-split]).
   - man-with-drink: hair edges in r2 review 5; v2 round 6 hairline ([CF/R2]; [CF/LOG@ccr]).
   - Army-doctor:
     - "spiky brows" and "sawtooth hairlines" in round 2;
     - "eyebrows for both and jagged edges" in v7 ([P/couple_army_doctor]).
4. **Colour leaks at contacts and on thin parts. At least 7 jobs.**
   - Saffron figure: dark flecks in a white beard ([AC EXP-032]).
   - Wedding: the turban bled onto the bride's hair ([AC EXP-071]).
   - Family:
     - beads half red, half blue ([AC EXP-092]);
     - skin "tongue" under the baby's chin, and a black shelf on the shoulder (round 3);
     - dad's arm navy and a white leak on her sleeve (round 4);
     - v10: "fix colour leaks, smooth edges" ([P/family_portrait_compare]; [SL]).
   - A 1,672.9 mm² navy rectangle on the back of dad's tee was caught by Gemini's pre-print audit, not by us ([CF/FPRE]).
   - Hiker: straps, scarf and shoes, 5 rounds ([P/hiker]).
   - Army-doctor:
     - "skin wedges on his shirt beside the tie" (round 2);
     - "many color leaks" and "still colour leaks" (v7);
     - a skin strip on the collar ([P/couple_army_doctor]).
   - man-with-drink v2 round 6: whisky orange on the fingers, 41 mm² ([M/fit-geometry-per-model]).
   - Barista: coffee leaks, black in the cuffs ([P/barista]).
5. **Baked shading or texture faults becoming paint. A cross-cutting root cause.**
   - 14.6% of faces went black, 62% of it shaded teal and skin ([AC EXP-022]).
   - Shaded cream went to gold, forehead shine to white, shaded red hems to black ([AC EXP-090]).
   - A white cheek patch baked into the texture ([AC EXP-092]).
   - Tripo bled navy onto the back of dad's tee ([SL] 17:20).
   - Black shading in the gaps between straps and jacket ([P/hiker]).
   - Gold teardrops bled onto the churidar ([P/couple_standing_v2]).
   - Owner diagnosis: "root causes were baked shading + format" ([M/retexture-delight-paintcolor]).
6. **Jagged or sawtooth edges.**
   - Ragged eyes and hairline at 0.43 mm faces ([AC EXP-066]).
   - Garland beard ([M/clean-edges-contour-split]).
   - Army-doctor rounds 2 and 7 ([P/couple_army_doctor]).
   - Family "jagged" baby brows (Codex commit ffa885f, via [CF/FAM] history) and v10 ([SL]).
   - Some reports were **renderer artefacts, not mesh defects:**
     - aliasing in hero renders: "the earlier 'jagged' hero was renderer aliasing" ([P/couple_army_doctor] v7; [PB] 2026-11-28);
     - smooth normals across cut rims drew fake sawtooth ([M/man-with-drink-job-status]).
7. **Likeness and pose drift at the art step.**
   - Family: "faces drifted in the printed model" ([P/family_portrait_compare]).
   - Wedding bust: "totally different people" ([AC EXP-087]).
   - man-with-drink: "resemblance is very less ... tilt of head is wrong". Round 2 had been made from a different image than the customer's target ([P/man_black_polo]; [CF/R4]).
   - Realistic flatten pass drifted the beard and face ([AC EXP-062]).
   - ChatGPT side and back views re-pose couples and swap who hugs whom ([M/chatgpt-side-views-lose-pose]). On the army-doctor couple this caused the missing arm, then "2 pocket hands", then the palm mismatch: 3 extra Tripo runs ([P/couple_army_doctor]).
   - Velvet blazer: "face to match more" ([M/studio-pixar-prompts]).
8. **Hands and finger counts.**
   - Family: "both palms had 4 fingers not 5"; then SDF hands were "twisted"; then a 5-finger wave. In the end the whole model was regenerated on H3.5 ([P/family_portrait_compare] v6–v9; [M/fix-hands-add-finger]).
   - Army-doctor: her arm missing, then two left forearms ([P/couple_army_doctor]).
   - regen_v2: both Tripo models fused the clasped hands to the belly ([P/separate_couple_generation/regen_v2]).
   - Rule since 2026-11-30: count fingers in the art before Tripo and on the mesh right after ([SL] rules).
9. **Sculpted bumps and clay** (bindis, moles, strands, lower-teeth clay, crumpled bands).
   - Customer rejected raised bindis: "like a pimple" ([M/bindi-always-flat-paint]; [AC EXP-092/093]).
   - Salt-and-pepper beard and wispy hair become unprintable clay ([M/solid-hair-no-stray-strands]).
   - "Tripo lower teeth clay" ([CF/R2]).
   - Crumpled cheek bands that smoothing cannot repair ([M/tripo-crumpled-cheek-bands]).
10. **Pause plans, tilt and head count.**
    - Garland: upright had a +2.7 mm red/black gap; at −34.5° it became a −7.7 mm overlap, clean only at ≤10° ([AC EXP-091]).
    - Hiker: 5 colours between 58 and 74 mm at −34.5°, so no 4-head plan exists. The owner's −53° G-code had no pauses ([CLAUDE.md]; [M/print-tilt-face-up]).
    - Army-doctor at −39°: 5 colours at 7.2–12.8 and 67.8–106.7 mm. Hand-paint rises from 297 to about 480 mm² ([P/couple_army_doctor]; [M/print-tilt-face-up]).
    - Six-colour couples: no swap schedule exists, with 6 colours together on 110 layers ([AC EXP-085]). All 5 colours share 63–122 mm ([AC EXP-090]).
    - Gemini's g_couples pauses work upright only ([P/hiker]).
11. **Slicer import and format failures.**
    - Bambu discards a foreign project's palette ([AC EXP-037]).
    - Snapmaker Orca loads a colorgroup 3MF uncoloured ([AC EXP-074]; [P/barista] round 3, 2026-11-21; [M/retexture-delight-paintcolor]).
    - Repair-induced "reversed faces detected" was shipped to the client twice ([AC EXP-031/032c/067]).
    - Files opened on a blank plate ([AC EXP-025]).
    - Orca flagged 12 non-manifold edges on the barista ([P/barista], 11-22).
    - Chained exact cuts left about 400k edges under 5 µm; the slicer welds them into 48k non-manifold edges ([PB], 2026-11-28).
    - An Orca re-save silently changed 50,276 faces' dominant slot ([AC EXP-091]).
12. **Physical and print-geometry problems.**
    - Stick tips floating 3.4 and 4.7 mm off the bed; thin sticks ([P/hiker]).
    - Curved soles: only 306 mm² within 0.6 mm of the floor, so the figure would not glue ([SL]; [M/flat-soles-for-gluing]).
    - A 24-hour print estimate was caused by one filament setting, not the model ([AC EXP-053]).
13. **Palette versus spool mismatch.**
    - A previous client's palette was reused ([AC EXP-031]).
    - Skin preview hex rejected twice ([M/filament-stock]).
    - The operator's prompt said "golden" where the photo showed silver ([AC EXP-029]).
    - Green spool never resolved on the army-doctor couple ([P/couple_army_doctor]).
    - Hiker print cancelled: no navy spool ([P/hiker]).
    - Burgundy not on the shelf ([P/velvet_blazer_gta]).

### Inferences
- **Inference, by count across the categories above:** face features (categories 1–3) appear in more jobs and generate more rounds than any other class. On the two longest recent jobs (army-doctor v7, man-with-drink r4), most iterations were face and mouth changes rather than body leaks.
- **Inference:** a large share of rounds trace back to defects created **before colouring**: art, pose or likeness errors, 4-finger hands, raised bindis, missing sclera in the texture. Each of these needs a paid regeneration or heavy geometry surgery, not a colour fix. On the army-doctor couple, 3 of 5 Tripo runs were spent on ChatGPT back-view errors.
- **Inference:** the owner's reviews repeatedly mix aesthetic preference with defect reports, and several "fixes" were reverted the same day: Codex mouth, lipstick, smile creases, two-tone hair, enlarged eyes. A written per-job style spec (eye rule, mouth rule, lip colour) agreed before colouring would remove a class of round-trips. This matches the scattered owner rules already saved in memory.
- **Inference:** several "jagged" complaints were caused by our preview renders (aliasing, smooth normals), so preview quality is itself a source of rounds.

### Gaps
- Which two physical prints of family #00025 were the loss-making ones, and what each cost, is not recorded. [SL] says only "printed twice at a loss".
- No record gives operator hours per round. Commit timestamps exist only for jobs committed to Codex-figurine. Army-doctor v3–v7, hiker and family r5 are uncommitted.
- Credits for v1/v2 man-with-drink, the early garland runs and 57076db8 are not stated in the files read.
- Owner verdicts on family v9/v10 and on Gemini's hiker were still pending as of [SL] 18:25.

---

## 2. Which steps are still manual or hand-tuned per model, and how much of a job they consume

### Takeaway
Almost every job runs a **bespoke chain of per-job scripts with hand-measured mm coordinates**: boxes, face windows, eye corners traced on 0.1–0.2 mm grids, teeth lines, iris positions, garment split planes. Neither our method nor Gemini's escapes this. Gemini's cleaner results come from even more hand-placed geometry. Most generic tools still live in per-job folders, and the November methods were never promoted into `figurines/scripts` or committed. So each new model re-measures and often re-writes the chain.

### Cited Findings
- **Hand-measured constants, family #00025** ([P/family_portrait_compare] round 4 and v6–v10):
  - collar fairing boxes `BOX -6,32,68,100 YMAX 10 NYMAX 0.3`, then `8,30,72,86 NYMAX 0.97`, plus two right-side boxes;
  - round-neck parameters `ZC 81.5 XC 27 HW 13 ZS 87.5 ZB 90`;
  - finger `BASE 2.7,4.9,68.0 DIR 0.84,0.25,0.42 LENS … RADS … CURL -24`;
  - hand `F 0.12,0.15,0.98 N -0.15,-0.98,0.15 CURL 15 SPREAD 0.4`;
  - garment split plane `x < -17+0.63*max(y+2,0)`, "no navy on dad, beard bottom forced black" (label_r5).
  - An earlier collar fix "missed most of the front lapel because its y < -5 filter excluded the upper chest".
- **Hand-measured constants, army-doctor** ([P/couple_army_doctor]):
  - v3: "tools copied from round 2; every box and point re-fitted to the new mesh";
  - face camera window `x −18..14, z 108..149`;
  - her eyes "TRACED by hand on 0.2 mm grids";
  - teeth bottom edge `z = 116.82 + 0.364 (x − 3.0), x 3.0..6.1`;
  - iris x 0.62 / 5.30, r 0.56, then r 0.50 in the face frame.
- **man-with-drink:**
  - r2 has a full re-measure table: glass axis (−8.05, −31.6) r 5.85, plane splits 102.3/95.7, head threshold z > 135, eyes and mouth traced at 60 px/mm ([CF/R2]);
  - r4 head-warp constants: eye z 175.2, mouth z 156.0, ears lifted 2.2 mm ([CF/R4]);
  - copying v1's glass radius into v2 (6.69 vs 7.56 mm) caused owner round 6 ([M/fit-geometry-per-model]).
- **Hiker:** face window `x −18..18, z 96..130`, a strap redraw at 40 px/mm, and scarf seeds for a flood fill ([P/hiker]).
- **Gemini/neon is hand-tuned too.**
  - GM: "02_color_g_couples.py is full of mm coordinates for this exact mesh … every new model needs its boxes re-measured" ([GM] "Cost").
  - Neon's own method notes say guessing coordinates "wastes 3–4 rebuild rounds" ([CF/NM] step 2).
  - Its stethoscope lock is a "hand-placed spline band" with a 0.68 mm protrusion test ([GM]).
- **Codex wedding:** 8 contact polygons traced by hand, plus per-view polygons and GrabCut seeds in `reviewed/manual.py`. NEW-MODEL-PROMPT step 6 says to rebuild seeds, rules and masks for each model ([CF/AUDIT] Opp 2; `CF/wedding-u1-skill/NEW-MODEL-PROMPT.md`).
- **Neon's audit names the main manual load.** It calls hand-typed `PROTO` hex tables and XYZ `allowed` boxes the "largest source of manual work" ([CF/AUDIT] Opp 2).
- **Per-job script proliferation** (my count of `.py` files, 2026-11-30):

  | Folder | .py files |
  |---|---:|
  | `claude works/couple-army-doctor` | 79 |
  | `claude works/man-with-drink-r4` | 45 |
  | `claude works/family-00025` | 38 |
  | `claude works/man-with-drink-r2` | 24 |
  | `claude works/family-00025-r5` | 21 |
  | `claude works/hiker` | 21 |
  | `claude works/man-with-drink` | 20 |
  | `claude works/cap-bust` | 11 |
  | `figurines/projects/couple_army_doctor` | 50 (`fix_neon/` alone ~30, e.g. `her_face.py`, `her_design.py`, `her_design2.py`, `eyes_ff.py`, `polish.py`, `polish2.py`, `polish3.py`, `final_cut.py`) |
  | `figurines/projects/barista` | 26 |

  - Main's shared `CF/wedding-u1-skill/coloring/` holds only 10 scripts (approved_match, contour_split, crease_snap, front_preview, make_printable, part_lock, sample_texture, split_planes, thin_network_lock, plus a selftest).
  - `decal_refine.py`, used on most recent jobs, is not on main. It exists on the ccr branch ([M/codex-figurine-cloud-session]) and as per-job copies, e.g. `projects/couple_army_doctor/fix_neon/decal_refine.py`.
- **The playbook's promotion rule is not followed.** The playbook says "Move ad-hoc scripts that proved useful into `scripts/`" ([PB] retrospective; [M/keep-improving-coloring]). In the figurines repo:
  - `scripts/crease_snap.py`, `smooth_labels.py` and `orca_paint_decode.py` are untracked;
  - `docs/auto_coloring.md` has +476 uncommitted lines;
  - `docs/COLORING_PLAYBOOK.md` is untracked;
  - only 5 of 51 commits are after 2026-11-15, all of them SESSION_LOG (`git status` and `git log`, 2026-11-30).
  - The 11-30 family colour chain (prep → label_r5 → finish_r5 → hairline → frames → modefilter → contour_split → eye_maps + decal_refine → export) lives only in `CF/claude works/family-00025-r5/tools/` ([P/family_portrait_compare] v9/v10).
- **Other manual steps:**
  - **Art fixes** are done by hand in ChatGPT in Chrome. Upload means un-hiding an `input[type=file]`; download means fetching a blob into a link ([SL] rules, 2026-11-30).
  - **Tripo** runs only through the web Studio, because the API key returns 403 ([M/figurines-live-api-status]).
  - **Tilt** is detected by fitting the 3MF rotation to the owner's G-code Z ranges ([AC EXP-091]; `projects/couple_army_doctor/gcode_ranges.py`).
  - **Pause heights** are computed per job and asserted in bespoke export scripts ([CF/AUDIT] Opp 4).
- **Post-print hand-painting is a recurring manual cost.**
  - Garland: 53 cm² of gold plus 2.9 cm² of red ([P/couple_garland_bust3]).
  - Army-doctor: 297–328.7 mm² of yellow upright, about 479 mm² tilted ([P/couple_army_doctor]).
  - Family: the baby's forehead dot ([SL]).
  - The owner "avoids hand-painting" and chose upright to save paint ([SL] rules 2026-11-28; [M/print-tilt-face-up]).
- **Measured time costs:**
  - Tripo H3.5: 20 to more than 75 min. One run vanished after about 75 min and was refunded ([M/tripo-h35-preview]).
  - Family 11-30: H3.5 model checked 17:20 → v9 painted and delivered 18:00 → v10 18:25 ([SL]). About 40 min for a full colour chain on a clean mesh, plus 25 min for edge and leak cleanup.
  - Codex-figurine commits (my git count):
    - family 11-21: 19 commits, 16:16–19:11;
    - man-with-drink 11-20: 14 commits, 11:55–17:48.
  - Barista renders took about 3 min per view, 8 views in half an hour. That was before the driver fix, because Cycles was silently on CPU ([P/barista]; [M/blender-gpu-driver]).
  - Tool runtimes: crease snap about 1 min per variant at 1.9M faces ([AC EXP-092]); contour split 6.5 s per 1M faces and decal_refine 3.6 s ([CF/LOG], [CF/LOG@ccr]).
- **Diagnosis time sinks:**
  - a clip-plane seam was misdiagnosed 3 times ([AC EXP-086]);
  - two rounds of mesh work were spent on a 24-hour print that was a filament preset ([AC EXP-053]);
  - orphaned Python processes overwrote a later run's mesh after TaskStop ([M/taskstop-leaves-children-windows]).

### Inferences
- **Inference:** the per-model hand-measurement is the main reason each new job restarts at "round 1" quality. Most rounds on army-doctor v7 were re-traces of eye and teeth coordinates, and each re-trace forced a "whole chain re-run" ([P/couple_army_doctor]).
- **Inference:** automating **face-feature placement** (eyes, irises, teeth, brows in a face frame) and **garment and part locks** would remove the largest manual block. The playbook backlog already lists MediaPipe placement and a generic contact solver, but neither has been built (see Q4).
- **Inference:** tool fragmentation across `figurines/scripts` (September per-vertex pipeline), `projects/*.py` (garland era) and `CF/claude works/<job>/tools` (current) means the "current best" chain is not one runnable command. The skills still describe the September pipeline (see Q5 gaps).

### Gaps
- Operator wall-clock per step (art edit, Tripo wait, colouring, review turnaround) is not recorded anywhere. The only proxies are commit timestamps and [SL] times.
- Owner review latency (time between delivery and feedback) is not recorded.

---

## 3. What has been tried and failed (and why); what worked and is now standard

### Takeaway
The negative results consistently say one thing: **texture colour is an unreliable signal for small or thin features and near baked shading. Geometry, the art, or explicit design must decide them.** What became standard:
- clean the art before Tripo;
- weld the GLB and skip convert_model;
- Remove-Lighting re-texture;
- graph cut with crease weighting plus a separate head tone list;
- directional speckle rules;
- contour or exact level-set cuts;
- designed eyes and teeth at 80 px/mm with decal_refine;
- thickness and relief locks;
- paint_color delivery;
- audit renders of the exported file.

### Cited Findings

**Failed, with the recorded reason.**
- **Palette and colour-routing knobs:**
  - `--luma-weight` against black shadows made it worse (14.5 → 14.7%) ([AC EXP-022]);
  - `--black-chroma` on a 4-slot bust pushed brown hair to the mauve garment ([AC EXP-046]);
  - k-means routing of Tripo's texture leaked shaded cream to gold, forehead shine to white and brown irises to skin ([AC EXP-090]);
  - a global tone alignment mis-mapped small saturated regions ([AC EXP-049]);
  - two slots in one tone range gave a mottled beard ([AC EXP-032]);
  - three automatic gold-vs-skin checks all failed and were removed ([AC EXP-051]).
- **Speckle and smoothing:**
  - Majority filter made components worse, 842 → 1777 ([.claude/skills/figurine-colorize/SKILL.md], EXP-023).
  - Raising `--min-area` erases lashes and brows ([AC EXP-071/081]).
  - Raising `--smooth` 8 → 48 changed nothing on a beard gradient ([AC EXP-064]).
  - Smoothing labels with ITER ≥ 2 ate thin eye-white crescents ([P/couple_garland_bust3]; [PB] row 9).
  - Shortest-boundary edge smoothing "destroyed eyebrows", thinned frames and shrank lips ([PB] 2026-11-21).
- **Generation inputs:**
  - Flattening the art for a realistic face drifted the likeness or made the face blotchy ([AC EXP-062]).
  - Re-rendering to force eyes on a realistic bust made them worse and invented gold trim ([AC EXP-063]).
  - Projecting ChatGPT side views onto the mesh matched only 48–61% ([AC EXP-090]).
  - ChatGPT 4-view or turntable side views re-pose couples ([M/chatgpt-side-views-lose-pose]).
  - Tripo on a truncated crop: about 35 credits wasted ([AC EXP-069]).
  - Tripo H3.1 sculpted open eyes on 8 of 8 tries when closed eyes were needed ([P/separate_couple_generation/regen_v2]).
- **Geometry fixes:**
  - Taubin or Laplacian on crumpled cheek bands: band still visible ([M/tripo-crumpled-cheek-bands]).
  - Laplacian or bi-Laplacian bump removal left dents and pinch creases ([AC EXP-093]).
  - SDF replacement hands looked "twisted"; Taubin over a boolean wrist crumpled it ([M/fix-hands-add-finger]).
  - Unioning overlapping sculpts gave 766 bodies ([AC EXP-078]).
  - Running `repair_3mf.py` twice collapsed the volume 14× ([AC EXP-067]).
  - Hole fans wound the wrong way ([AC EXP-032c/082]).
  - A position weld after a manifold union made non-manifold edges ([AC EXP-084]).
  - Chained exact cuts left micro edges ([PB] 2026-11-28).
- **Mouth sculpting (man-with-drink r4):**
  - per-vertex warp: 932 self-intersections;
  - carve_mouth: 2,684 / 1,545 / 467;
  - Codex's mouth: about 1,900 self-intersections and "crinkly", and rejected by the owner;
  - recess_teeth crumpled the teeth;
  - grey in the gap "looks bad" ([CF/R4]; [M/man-with-drink-job-status]).
- **Faces:**
  - Ellipse-fit irises gave "goggle eyes" ([PB] row 8; [M/printed-eye-construction]).
  - Eyes painted from texture dark pixels made blotches ([PB] barista).
  - Enlarging eyes beyond the sculpt was rejected ([PB] REVERTED 2026-11-22).
  - Automatic printed-eye construction gave "black blobs" ([CF/FAM]).
  - Two-tone hair, white over silver, was "very weird" ([M/two-tone-hair-dry-brush]).
- **Contacts:**
  - Crease snap does not fix bead colour noise on smooth spheres ([AC EXP-092]).
  - Patch-majority bead contact caps stay mixed (same source).
  - Codex's surface leak audit, trialled as an improvement, regressed the gate: 0.859 → 0.932% disagreement ([CF/IMP] codex-surface-leak-audit trial).
- **Third-party and other tools:**
  - The e3d `clean_colorize.py`, untuned, was worse than ours: black 17.4% vs 13.0%, and `--auto-face` found 0 eyes on semi-realistic Tripo faces ([AC EXP-088]).
  - MediaPipe outlines are "too small/offset" on chibi heads ([M/retexture-delight-paintcolor]).
  - Driving a slicer paint GUI by automation did not work ([HC]).
  - Paying 40 cr for block segmentation is no better than the free knob ([AC EXP-022]).
- **Gate experiments** (Codex and neon branches):
  - L* weight 0.25 and chroma-only weights increased disagreement;
  - a silhouette-SDF flow missed a leak;
  - "ambiguity < 2%" was disproved (6.41% remains) ([CF/EXP1] §5, §8).

**Worked and now standard** (row numbers are the [PB] table rows).
- **Art step** ([PB] row 1; [M/bindi-always-flat-paint]; [M/solid-hair-no-stray-strands]; [M/plain-dress-with-borders]; [AC EXP-087]):
  - remove bindis and moles, paint them flat later;
  - solid hair and beards;
  - plain clothes with borders;
  - a likeness-first prompt with face crops.
- **Art step, continued:**
  - ChatGPT views one chat per view, front + back only for couples ([M/chatgpt-side-views-lose-pose]);
  - stylised art over realistic art for printability ([AC EXP-065]).
- **Geometry:**
  - weld the GLB at 5 decimal places and skip convert_model when watertight ([AC EXP-070/077]; [M/glb-often-printable-skip-convert]);
  - plane-cut flat soles ([M/flat-soles-for-gluing]).
- **Texture:** Remove-Lighting re-texture, 20 cr ([M/retexture-delight-paintcolor]).
- **Regions** ([PB] rows 5–6; [AC EXP-092]):
  - graph cut with crease-weighted pairwise;
  - head tone list at full L weight ([AC EXP-080]);
  - materials decided first.
- **Clean-up:**
  - directional face speckle rules ([AC EXP-081]);
  - lightness for thin features, boundary for bleed ([AC EXP-071]).
- **Edges:**
  - contour split / exact level-set cuts ([M/clean-edges-contour-split]; [PB] row 9);
  - mode filter before contour split ([PB] 2026-11-30);
  - final single rebuild with corner snapping ([PB] 2026-11-28).
- **Faces:** 2-D design at 80 px/mm + decal_refine, traced on the sculpt and in the face frame ([PB] 2026-11-25; [M/printed-eye-construction]). On the cap bust this "gave clean eyes, brows and teeth on the first pass" ([P/cap_bust]).
- **Small parts:**
  - Relief locks for emblems ([PB] 2026-11-27).
  - Cone-thickness locks for glasses and thumbs. This is the only CF improvement with status "confirmed" ([CF/IMP] INDEX).
  - Thin-frame-by-ray with distance limits ([PB] 2026-11-30).
  - Straight hem cuts before contour split ([GM]).
- **Delivery:**
  - paint_color 3MF placed at the U1 plate centre ([PB] barista round 3);
  - audit sheets decoded from the exported 3MF ([M/verify-before-declaring-done]).

### Inferences
- **Inference:** the successful methods share one pattern. They replace a texture-driven decision with geometry (crease, thickness, relief, protrusion), with the art (traced design), or with an explicit rule. Every major remaining leak class (straps, scarves, beads, sleeves) is still texture-driven on our side.
- **Inference:** the e3d and MediaPipe failures were on chibi or semi-realistic Tripo faces. Off-the-shelf face tools need adapting, or must run on the 2-D art rather than on renders of the mesh.

### Gaps
- Playbook backlog A/B #1 has not been run, so there is no measured comparison of contour split against tangential relaxation ([PB] row 9). Neither has the planned thickness-lock vs patch-majority A/B ([AC EXP-092]).
- EXP-001..017 and EXP-019 are lost stubs ([AC] provenance note).

---

## 4. What is on the existing backlogs, and what is its status

### Takeaway
The backlogs are long and well reasoned, but **almost nothing on them has been implemented and measured across more than one job**:
- Of 6 playbook backlog items, none is recorded as done.
- Of 5 CF improvement proposals, only 1 (cone-thickness locks) is "confirmed".
- Neon's 5 audit opportunities, estimated at 2–6 days each, show no recorded implementation beyond partial gate work on an unpushed branch.

### Cited Findings
**[PB] "Backlog: experiments that would move a row"** (6 items). Status is my reading of the records.

| # | Item | Status |
|---|---|---|
| 1 | A/B contour split vs tangential relaxation | Not run ([PB] row 9: "A/B not yet run"). |
| 2 | Generic contact solver from Codex RF + GrabCut | Not done. The masks remain wedding-specific ([M/codex-figurine-repo]). |
| 3 | MediaPipe automatic face placement | Not built. A related test found MediaPipe outlines too small or offset on chibi heads ([M/retexture-delight-paintcolor]); CF found 3/3 faces on textured renders but 1/3 on clay (CF history, via delegated read). |
| 4 | Likeness gate (landmark distance, model vs art) | Not built. The family job, which it "would have caught", later needed a full H3.5 regeneration ([SL]). |
| 5 | `scripts/gcode_colour_check.py` | Not present. The only G-code tools are `scripts/gcode_time.py` and `projects/couple_army_doctor/gcode_ranges.py` (file search, 2026-11-30). |
| 6 | Run Codex `leak_audit.py` on our output | The CF improvement trial of the surface leak audit regressed (0.859 → 0.932%) ([CF/IMP]). |

**CF improvements/** ([CF/IMP] INDEX):

| Proposal | Status | Result |
|---|---|---|
| Approval gate | Proposed | 0 trials on main |
| Contact seeds + contour split | Proposed | 1 trial: 0.932 → 0.695% disagreement, p95 boundary 0.687 → 0.604 mm; "confirmation needs a second job" |
| Surface leak audit | Proposed | 1 trial, a regression |
| Gate anchor confidence (neon) | Proposed | 0 trials |
| Cone-thickness locks | **Confirmed** by the owner | no points awarded |

**Unmerged branches:**
- ccr branch:
  - decal-refine round irises: round-7 check FAIL → PASS;
  - hairline roughness lock: 41.4 / 14.7 / 64.3 → 0 / 0 / 3.1 mm²;
  - glass-axis fit;
  - head pose;
  - render_4sides ([M/codex-figurine-cloud-session]; [CF/LOG@ccr]).
- Codex branches: a cropped white matte (IoU 0.5244 → 0.9910) and a small-patch gate (max blob 0.60 → 0.10 mm²) (delegated read).

**Neon AUDIT, five opportunities** ([CF/AUDIT]; estimates from [CF/ROADMAP]):

| # | Opportunity | Estimate | Status |
|---|---|---|---|
| 1 | Gate calibration + project approved art into labels | — | Part A partly implemented on `neon/experiment-01-gate`; Part B not implemented |
| 2 | AO de-shading + curvature/ΔLab edges + auto-locks | 3–5 days | No implementation recorded |
| 3 | MediaPipe face + SDF cuts | 4–6 days | No implementation recorded |
| 4 | Tilt-aware U1 planner + canonical exporter | about 3 days | No implementation recorded |
| 5 | Unified 3MF reader, delivery gate, regression suite | 2–3 days | No implementation recorded |

- ROADMAP phases P0–P4 are estimated at 2–3, 4–5, 2–3, 4–6 and 4–5 days.
- [CF/EXP1], measured:
  - false-suspect anchors 7 → 1 and 7 → 0;
  - teeth IoU 0.035 → 0.440;
  - 4/4 planted bad anchors caught.
  - It missed its own targets: ambiguity 6.41% vs < 2%, and ranking not preserved.

**CF/PB §7 open experiments:**
- headless slicing: "Not yet done for any model";
- `--protect-folds` A/B;
- tilt-aware swap check;
- de-shading;
- MediaPipe;
- automatic contact pairs;
- thickness locks on beads (delegated read of [CF/PB]).

**CF/LOG "next" items:**
- background matting for white-on-white art;
- SAM masks for anchors;
- regression cases for man-with-drink: "NOT added for reviews 2-5". Only round 6/7 checks exist, on the ccr branch;
- a generic flatten-patch tool;
- generalising hairedge ([CF/LOG]; [CF/R2]).

**Figurines HANDOFFs:**
- **Wedding couple open items** ([HC]):
  - maang tikka and kalgi thinning possible;
  - bride/groom split "Not started";
  - keychain Tripo-version colour fault "abandoned mid-diagnosis".
- **HANDOFF.md unproven items:**
  - the Tripo upload endpoint (moot: the API key is 403, [M/figurines-live-api-status]);
  - Bambu `PAINT_CODES` (now used for every Orca delivery: [PB] row 11; [M/retexture-delight-paintcolor]).
- **Neon gate scoreboard:** every agent has 0 points and 0 gate PASSes. Practice rounds were Codex wedding FAIL 0.6953% and Claude man-with-drink CANNOT_JUDGE ([CF/SB]).
- **External deadline:** Tripo segmentation v1 shuts off on 1 December 2026 (CF history doc, via delegated read). This matters only to the `figurine-blockcolor` / `figurine-split` skills, which use segmentation.

### Inferences
- **Inference:** the backlog items with the highest likely impact, judged against Q1's round counts, are:
  - automatic face placement plus a likeness gate (faces are the top round driver);
  - geometry locks or a generic contact solver (leaks are second);
  - a tilt-aware pause planner plus a G-code verifier (every multi-colour couple hits it).
  None has been built as a reusable tool.
- **Inference:** the improvements/scoreboard system has not produced measured cross-job evidence, because no judge is official and the gate has never passed on a real job ([CF/SB]; [M/codex-figurine-cloud-session]).

### Gaps
- I did not read neon's local Antigravity notes (`C:\Users\tejas\.gemini\…`) or the unmerged branches' full diffs myself. Branch-only numbers above come from the delegated read.
- No recorded owner decision exists on whether to fund the neon ROADMAP.

---

## 5. What verification is done today, and which defects slipped past it to the owner or customer

### Takeaway
Today's verification is strong on **file validity** (verify_3mf, decode of the exported 3MF, watertight, 1 body, pause clearances) and has recently added **8-side audit sheets and close-ups of the exported file**. It is weak where defects actually surface:
- face appearance against the art;
- hidden surfaces;
- slicer import and G-code;
- physical fit.

**No job in the figurines records was sliced by us** ("Not sliced" appears on essentially every delivery), and the approval gate has never returned PASS on a real job.

### Cited Findings
**Checks run per delivery now:**
- `verify_3mf.py` + `render_3mf.py` on every file ([CLAUDE.md]).
- Since 2026-11-28 ([M/verify-before-declaring-done]):
  - decode the EXPORTED 3MF;
  - render 8 sides + top + bottom with W×D×H on the sheet;
  - close-ups of every part, including hidden ones;
  - check each complaint item one by one. Tool: `CF/claude works/family-00025/tools/audit_views.py`.
- Leak-audit sheets: 12 fixed close-ups on the army-doctor couple ([PB] 2026-11-27) and a 15-panel sheet on the hiker ([P/hiker]).
- Island listing, with each suspect rendered from its own normal ([PB] 2026-11-28).
- `layer_colors.py`, plus pause gaps asserted at ≥0.25 mm (later ≥0.5 mm) ([P/couple_army_doctor]; [CF/PB]).
- Face close-up next to the art ([M/printed-eye-construction]).
- Four-side turnaround with a locked lens ([M/always-four-side-turnaround]).

**Checks not run:**
- **Slicing:** every recent README says "Not sliced". The Snapmaker Orca CLI segfaults on our 3MFs ([PB] 2026-11-25; [P/cap_bust]), and its Windows GUI build suppresses CLI output ([CF/FPRE]).
- **G-code:** checked only when the owner sends G-code ([AC EXP-091]; [P/couple_army_doctor] TILT 39).
- **Gate:** `approved_match.py` has 0 real-job PASSes. Man-with-drink is CANNOT_JUDGE (ambiguous 6.738%) ([CF/SB]).
- **Regression tests** exist only on the ccr branch (round 6/7). The 25/25 offline selftest covers the September `figurines/scripts` pipeline ([CLAUDE.md]), not the CF per-job chains.

**Escapes: defects that passed our checks and were found later.**

| Defect | Found by | Source |
|---|---|---|
| Blank plate: no `<build>` items, passed every triangle check | Client | [AC EXP-025] |
| `verify_3mf` printed "ok" on a 0-face load | Us, later | [AC EXP-028] |
| Reversed faces after repair, shipped twice (4,346 faces; then 4 patch faces); verify_3mf passed | Client, via the Bambu error | [AC EXP-031/032c/067] |
| Eye whites printed skin (absent from the texture) | Client, on the round-1 print | [AC EXP-029]; [P/livetest] |
| Lashes erased by despeckle | Client, "spotted immediately" | [AC EXP-071] |
| Shoulder shelf and cheek lines on the wedding couple | Owner, twice, after "verify passed" | [M/verify-before-declaring-done] |
| colorgroup 3MF imported uncoloured in Snapmaker Orca | Owner, barista round 3 (2026-11-21); earlier seen as "one turquoise object" | [AC EXP-074]; [P/barista] |
| Orca flagged 12 non-manifold edges | Owner, barista 2026-11-22 | [P/barista] |
| 48k non-manifold edges after slicer welding, from chained-cut micro edges | Us | [PB] 2026-11-28 |
| Family bracelet and collar fixes "never reached the printed file"; dad's arm navy only visible from behind | Customer, on a paid reprint | [M/verify-before-declaring-done]; [P/family_portrait_compare] round 4 |
| Family 1,672.9 mm² navy rectangle on the back of dad's tee, missed by our 4-side renders | Gemini's 360° audit | [CF/FPRE] |
| Family "both palms had 4 fingers" | Owner | [P/family_portrait_compare] v6 |
| Army-doctor missing arm / two pocket hands | Owner, after colouring | [P/couple_army_doctor] |
| Her eye-white guard used `z > 130`, so her eyes merged ("why eyes are destroyed") | Owner | [PB] 2026-11-27 |
| Hiker pauses impossible at the owner's tilt; stick tips floating 3.4/4.7 mm | Owner's G-code / Gemini comparison | [CLAUDE.md]; [P/hiker] |
| Curved soles would not glue | Owner, after the physical print | [SL]; [M/flat-soles-for-gluing] |
| Owner's Orca re-save silently changed 50,276 faces | Our G-code diff | [AC EXP-091] |
| Keychain relief defects (skin classed red, keyring hole capped, bag punched through), all passing verify_3mf | Human face-on render | [AC EXP-069] |

**Contradictions in our own docs (stale guidance that can mislead an agent):**
- **colorgroup vs paint_color.** [AC EXP-036] says the colorgroup 3MF is accepted by every slicer including the U1. This is contradicted by [AC EXP-074], [P/barista] round 3 and [M/retexture-delight-paintcolor] ("NEVER ship colorgroup to the owner"). Yet `.claude/skills/figurine-colorize/SKILL.md` still says "`--encoding colorgroup` is the default and is what Bambu actually reads", and [CLAUDE.md] only bans basematerials.
- **Live APIs.** [CLAUDE.md] says the pipeline was "Never run against the live APIs". Since then many Tripo runs have happened, via the web Studio ([M/figurines-live-api-status]).
- **Latest EXP.** [HC] says the latest EXP is EXP-071; it is now EXP-093.
- **Where defects live.** [AC EXP-026] says "every real defect in this pipeline has been in the colour pass". Contradicted by [AC EXP-029], hands, bumps and soles.
- **Tilt.** [CLAUDE.md] and [M/print-tilt-face-up] say always tilted and never tell him upright. But the army-doctor couple was printed upright at the owner's choice to save paint ([SL]; [M/print-tilt-face-up] 2026-11-28 note), and neon couple notes say "Do NOT tilt" (delegated read).

### Inferences
- **Inference:** the escapes cluster in four places:
  1. **The file-format layer:** the slicer reads differently from our own parser.
  2. **Hidden or back surfaces:** dad's arm, the tee back, under the chin.
  3. **Geometry the art implies but the mesh lacks:** fingers, arms, sclera, flat soles.
  4. **Face appearance at print scale.**
  The current checks cover 2 since 11-28, partly. Nothing automatic covers 1 (no slicer run), 3 (no finger, arm or sole check), or 4 (no art-vs-model face comparison metric).
- **Inference:** because the Snapmaker Orca CLI crashes, there is no automated proof that a delivered file imports with the right colours and pauses. Getting any working headless slice, even another Orca build or a G-code round trip, would close the most expensive escape class: reprints.

### Gaps
- Whether the Snapmaker Orca 2.4.1 CLI crash is specific to our 3MF layout or to the build was not diagnosed in the records.
- No physical-print outcome is recorded for most deliveries. Print success and failure rates are unknown.

---

## 6. What hardware and software this machine has

### Takeaway
The machine is a Windows 11 laptop:
- i7-11600H CPU, 15.7 GB RAM;
- **RTX 3050 Laptop GPU with 4 GB VRAM** (driver 621.24, CUDA works from the global Python's torch 2.6.0+cu124);
- **Blender 5.3.0**;
- Snapmaker Orca 2.4.1, OrcaSlicer, Bambu Studio and OpenSCAD.

The colouring code runs in the `e3d` venv (Python 3.13.14), which has PyMaxflow, manifold3d, pymeshlab, MediaPipe, OpenCV-contrib and moderngl but **no PyTorch**. The project `.venv` is a minimal Python 3.12.6 environment. Disk is tight at about 12.6 GB free on C:.

### Cited Findings (measured by me on 2026-11-30 unless a file is cited)
- **GPU:**
  - `nvidia-smi`: NVIDIA GeForce RTX 3050 Laptop GPU, 4096 MiB, driver 621.24, CUDA UMD 13.5, WDDM.
  - Driver history: Cycles silently fell back to CPU on driver 577; fixed with 621.24 on 2026-11-17 ([M/blender-gpu-driver]).
- **CPU, RAM, disk:** 11th Gen Intel Core i7-11600H @ 2.90 GHz; 15.7 GB RAM; C: free 12.6 GB. Earlier, the full Codex requirements were installed only "after the user freed disk space (21 GB free)" ([M/codex-figurine-repo]).
- **Global Python 3.13.14** (`python` on PATH, WindowsApps):
  - torch 2.6.0+cu124, torchvision 0.21.0+cu124, torchaudio 2.6.0+cu124; `torch.cuda.is_available()` → True on the RTX 3050;
  - mediapipe 1.2.3, opencv-contrib-python 5.1.0.95, pymeshlab 2025.7.post1, PyMaxflow 1.3.2, pyvista 0.48.4, trimesh 5.1.0, numpy 2.2.6, scipy 1.17.1.
- **`figurines/.venv`, Python 3.12.6:**
  - numpy 2.5.4, scipy 1.18.1, trimesh 5.2.1, PyMaxflow 1.3.2, pymeshfix 0.18.1;
  - matplotlib 3.11.2, networkx 3.7, lxml 6.1.3, pillow 13.0.0, requests.
  - No OpenCV, MediaPipe, manifold3d or torch.
- **`~/.venvs/e3d`, Python 3.13.14**, used for the Codex-figurine colouring tools ([M/codex-figurine-repo]):
  - **Geometry:** numpy 2.3.3, scipy 1.17.1, trimesh 4.12.2, PyMaxflow 1.3.2, manifold3d 3.5.5, pymeshlab 2025.7.post1, pymeshfix 0.18.1, fast_simplification 0.2.0, embreex 4.4.0, rtree 1.4.1, lib3mf 2.5.0, numpy-stl 4.1.4.
  - **Images, vision and rendering:** opencv-contrib-python 5.1.0.95 **and** opencv-python 5.1.0.95, scikit-image 0.26.0, mediapipe 1.2.3, onnxruntime 1.32.0, moderngl 5.13.0, colour-science 0.4.7.
  - **Other:** svgpathtools, reportlab, pymupdf, fal_client 1.0.3.
  - **No torch.**
  - I checked that `cv2.ml.RTrees_create()` works despite both OpenCV packages being present. This was the known gotcha in [M/codex-figurine-repo]. The pymeshlab, manifold3d, maxflow and mediapipe imports all succeed.
- **Known environment quirks:**
  - moderngl EGL needs a `sitecustomize.py` shim on Windows ([M/codex-figurine-repo]).
  - PyMeshLab has 8 plugins that fail to load: booleans, alpha wrap, 3MF I/O (same source).
  - numpy 2.x removed `ndarray.ptp()` ([HC]).
  - The `bpy` wheel needs Python 3.11 ([HC]).
- **Blender:** `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe --version` reports **Blender 5.3.0**, build date 2026-11-10. It is used headless for renders ([P/family_portrait_compare] commands; [P/couple_army_doctor]).
- **Slicers and CAD:**
  - `C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe` reports ProductVersion 2.4.1.
  - OrcaSlicer, Bambu Studio and OpenSCAD folders are present; versions are not readable from file metadata. [HC] says OpenSCAD 2021.01, with no `textmetrics()`.
  - The Snapmaker Orca CLI crashes (segfault) on our 3MFs ([PB] 2026-11-25).
- **Printer:** Snapmaker U1, 4 toolheads. Any head can be swapped at a pause and auto-purges ([M/tilt-breaks-height-swaps]). Per-toolhead `z_offset` issue after firmware 1.6.0 ([M/u1-per-toolhead-zoffset]). Nozzle 0.4 mm ([AC EXP-066]).
- **Services:**
  - The Tripo API key returns 403; generation is done in the web Studio via Chrome ([M/figurines-live-api-status]).
  - H3.5 costs 60 credits, produces about 140 MB GLBs and takes 20–75 min ([M/tripo-h35-preview]).
  - Balance trail: 1530 (11-17) → 1110 (11-30) ([P/couple_standing_v2]; [SL]).
  - ChatGPT is used through the owner's browser ([SL] rules).

### Inferences
- **Inference:** 4 GB of VRAM rules out running large local image or 3D models (for example SAM-class segmentation at full size, or local image-to-3D) at useful resolution. Small or ONNX models (MediaPipe, small segmenters) and CPU geometry tools fit.
- **Inference:** CUDA torch is installed only in the global Python, not in the `e3d` venv where the colouring tools run. Any GPU ML step would need either torch added to `e3d` or a separate process.
- **Inference:** 12.6 GB free disk is a practical constraint. Each H3.5 GLB is about 140–148 MB, and per-job folders keep many intermediate meshes; family r4 alone kept about 40 `cs_*.npz` versions (delegated read of [CF/FAM]).

### Gaps
- OrcaSlicer and Bambu Studio versions were not determined.
- GPU throughput for Blender Cycles after the driver fix was not re-measured in the records.
- Whether the Snapmaker Orca CLI crash reproduces with a minimal 3MF was not tested. I did not run the slicer, per the read-only brief.
