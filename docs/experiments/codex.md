# Codex colour-edge experiments

## Proposal for review

Round 6 makes the combined runner's print route an intact group. The face swap is an opt-in experiment. The first split-NPZ comparison reaches 30/43 on b0 and 28/43 on d800, with fixture losses, so it is below the adoption gate. The one-piece planner and legacy rejoin have separate topology and orientation evidence below.

Round 5 starts from the combined b0 runner. Keep its button trace on for b0. With the small-parts mask it adds only `r6.G6`, raising 25/43 to 26/43. Both sliced print subgates and both readbacks pass on the combined button checkpoint. Use the shared `--decided` input for all three downstream edit passes. Keep measuring the decision-mask faces in autocheck. The narrowly scoped bangle end-wall entry belongs only to the combined b0 review profile. Keep compaction because the watch crossover reproduced the same result at each circle on all three meshes.

Use the shared pre-triangulation weld guard in the next family contour-cut run. A proposed crossing that would share a slicer weld cell is snapped to an existing corner on its own edge, and both incident faces use that decision. Source tests verify the old failure, preservation of face attributes and area, clean welds, and exact 3MF readback. Use the offline expanded incident-ring repair when the pre-cut archive is unavailable. It recovered late-family r15 with a clean weld certificate, exact finish-guide paint readback, and no fixture or object regressions.

Review the optional `ROUND_GARMENT=1` fast-pass flag. It traces the round sculpted foot of supported garment accents and leaves other shapes to the existing paint path. It removed the entire 0.368 mm² gold leak in `r6.G6`, raising b0 from 15/43 to 16/43 with none lost. The early couple also gained G6, and all four holdouts kept every passing fixture, object score, and per-part leak and island count. The complete b0 run took 355.2 s wall, both sliced print subgates passed, and the full fixture gate returned FAIL at 16/43.

For Round 3 review, merge the exact CUDA cleanup with its compiled CPU fallback, uniform-star compaction, and fail-closed weld audit. On b0 the same cleanup labels took 18.6 CPU seconds instead of 321.7, and the groom dropped from 1,037,746 to 951,624 exported faces. The forehead-protected cut gained one b0 fixture with none lost. Both b0 print subgates pass. The reviewed profile preserves the earring and top button and returns 0/0 undeclared findings. Keep the original shared scores alongside the reviewed projection declarations. The full fixture gate remains FAIL.

Offer the protected crease cut as an opt-in first boundary pass at 0.40 mm, with a job-provided protection mask for eyes, lashes, teeth and designed details. It raised the couple from 15/43 to 17/43 and made no previously passing circle fail across 173 scored fixtures. Boundary wiggle fell on all five mesh parts. Keep the usual speck review because the groom gained two small islands. Leave the 0.65 mm trial out of the shared workflow because it failed the clasped-hands cuff check.

Use target-only tolerance for registered artwork and painted design comparisons. The corrected band caught a 0.779 mm² blue streak inside the boy's glasses with the clean version still passing. Retain the camera and palette confidence checks before labelling raw-art discrepancies as leaks.

Offer weld_safe.py as an explicit, fail-closed post-pass for isolated slicer-weld slivers. It repaired the early family archive with zero surviving weld defects, no circle or object regression, and exact paint readback. Keep the late-family stress case as a blocker for applying it automatically to large weld clusters.

Run the enclosed-island pass with matching-rim protection after the designed features and their protection masks are in place. Use the same settings on each job. Keep the owner-circle replay and the zoomed all-sides review in the approval path.

The guarded pass improved island counts on the early couple (12 → 8) and family (136 → 115) with every scored circle unchanged over all four early jobs. On the archived 130 mm bust it removed four neck marks totalling 0.640 mm² and preserved all 310 faces of the gold watch hand. Its sliced gate passed with four loaded heads, one stop at 73.37 mm, zero hand-painting and zero undeclared findings at the 0.5 mm² gate threshold. It remains a cleanup step. Region ownership, major boundary placement, and facial design still require their own paint passes.

Run it through the replay with `--method scripts/edge_cleanup_trial.py --method-arg=--protect-rims`. For a single already-coloured mesh, use `scripts/edge_cleanup_trial.py early.npz candidate.npz --protect-rims`.


## Replay benchmark

Run from the isolated worktree with the project's e3d interpreter. This example scores and renders the unchanged early models.

```powershell
$py = 'C:/Users/tejas/.venvs/e3d/Scripts/python.exe'
$jobs = 'C:/Users/tejas/Documents/figurines/projects'
& $py scripts/replay_colouring.py --projects $jobs --out projects/replay_early --autocheck --render
& $py scripts/replay_colouring.py --projects $jobs --out projects/replay_late --stage reference --metadata-from projects/replay_early/metadata
```

A candidate script takes an input NPZ and an output NPZ. Pass it with `--method` and compare against `--against projects/replay_early/summary.json`. The same script and arguments run on each selected model. `--gate` exports and slices copies in the result directory for jobs with a JOB.yaml and a saved print plan. `--jobs` accepts job directory names for a smaller run.

The replay uses the same fixture checker as `circles.py check`. It freezes job JSON and YAML files before measuring, then verifies the fixture metadata and early-model hashes when comparing runs. The report keeps historical fixture snapshots. The combined score counts each circle ID once, using the primary document and filling unsigned expectations with the archived judgments when available. The 13 unresolved family circles remain visible. A job with zero circles has zero circle coverage. The surface measurements count connected patches and measure boundary wiggle and RMS in millimetres, and the family also runs its original leak_score. The eye measurements compare visible black and white areas inside the saved sculpt openings where registered frames exist.

### 2026-12-04 · Experiment 1 · Keep the replay benchmark

**Hypothesis.** A blind replay can distinguish repairs that fix owner-visible defects from a quieter general leak counter.

| Job | Early | Later checkpoint | Early autocheck findings | Object checks, early → later |
| --- | ---: | ---: | ---: | ---: |
| Couple gown and sherwani | 15/43 | 32/43 | 822 | 1/1 → 1/1 |
| Family 70th | 34/127 | 56/127 | 1,899 | 1/7 → 3/7 |
| White tee and jeans | 0/3 | 3/3 | 169 | 0 checks |
| Teal bust | 0 circles | 0 circles | 264 | 0 checks |

The couple's first 29 circles pass 11/29 on the round-one 130 mm parts and 29/29 on r5u. Fourteen more appeared during the run. On those newer circles, early passes 4/14 and r5u passes 3/14. The retained family early input is the original printable mesh with the saved early broad labels. The file named final_cut now holds r15. Family leak_score on the early and r15 files reports 148 → 2 body islands, 14.92 → 2.60 mm² body-island area, 4.50 → 0 mm² of disallowed colours and face raggedness 43.3 → 23.8. The white-tee checkpoint fixes all three circles with the same four counted surface islands. This is why the fixture and surface measurements both appear in the report.

The archived early white tee is scaled from 120 mm to the 130 mm fixture frame, as is the early bust. The approved art is a front reference. The seven side and back angles pair paint with the grey sculpt at identical yaw. The old white tee shows both the sculpted and painted denim rips, which survive in the source art although the job spec called for plain jeans. The early white-tee eye windows show absolute left/right differences of 1.16 mm² black and 1.08 mm² white.

**Next.** Test fully enclosed paint islands on smooth surface patches, then a narrow geodesic cut that requires measurable crease support. Use model-specific code for geometry or art decisions that shared methods leave unresolved and record the affected checks.

### 2026-12-05 · Experiment 2 · Enclosed surface islands

**Hypothesis.** A small patch surrounded by one large connected piece on smooth sculpt is a stronger speck signal than a local colour vote. Require a closed mesh neighbourhood, one surrounding component at least four times its area, and little sharp boundary. Keep protected paint and cut caps intact. This is a single conservative pass on complete components.

| Metric | Early | Islands only |
| --- | ---: | ---: |
| Couple circles | 15/43 | 15/43 |
| Couple surface islands, bride and groom | 12 | 4 |
| Couple autocheck findings | 822 | 757 |
| Family circles | 34/127 | 34/127 |
| Family leak_score body islands | 148 | 128 |
| Family leak_score wrong-colour area | 4.50 mm² | 2.98 mm² |
| Family autocheck findings | 1,899 | 1,815 |
| Teal bust surface islands | 3 | 2 |
| Teal bust autocheck findings | 264 | 254 |
| White tee circles / autocheck findings | 0/3, 169 | 0/3, 169 |

Family leak_score body island area fell 14.92 → 10.97 mm² and face raggedness stayed at 43.3. The early teal bust kept its one-stop plan and sliced, with paint readback matching. Its release gate still failed on 18 undeclared autocheck findings. Keep the trial as an optional cleanup candidate. It reduced measured specks without flipping a scored owner circle, while the early meshes still require larger feature repairs.

### 2026-12-05 · Experiment 3 · Narrow crease cut

**Hypothesis.** Move an established material edge only if a cut inside a narrow geodesic band follows more of the concave sculpt. Use 0.65 mm on every print-scale mesh, charge for flipped area, lock junctions and protected paint, and charge the edge against fixed neighbours. Accept a pair's cut only when its length-weighted crease affinity increases by more than 0.05. This tests a global cut with bounded movement and measured crease evidence, following the family sculpt-trace direction. The disallowed E2 experiment expanded independent dihedral patches.

| Metric | Early | Islands and crease |
| --- | ---: | ---: |
| Couple circles | 15/43 | 17/43 |
| Couple autocheck findings | 822 | 539 |
| Couple wiggle, bride / groom | 0.288 / 0.255 | 0.247 / 0.212 |
| Family circles | 34/127 | 36/127 |
| Family wiggle | 0.289 | 0.248 |
| Family autocheck findings | 1,899 | 1,578 |
| Family leak_score body islands | 148 | 166 |
| Family leak_score wrong-colour area | 4.50 mm² | 5.97 mm² |
| White tee circles / autocheck findings | 0/3, 169 | 0/3, 150 |
| Teal bust autocheck findings | 264 | 192 |

The couple fixed the ear/hair border and the line at the groom's right ear with no scored loss. The family fixed three and lost r12-dad-5 when the black paint moved out of its test circle. The overall family edge became smoother while its leak_score found more body islands and wrong-colour area. Drop as a universal pipeline step. Keep the runnable trial and its evidence. A targeted version would need verified person/material ownership and an edge-width or component-preservation check near facial details. Fine sawtooth on coarse triangles still needs an actual contour split.

Run the two shared trials with `--method scripts/edge_cleanup_trial.py`. Add `--method-arg=--crease` for Experiment 3. Both use the archived early inputs, the frozen baseline and identical settings on all jobs.

### 2026-12-05 · Experiment 4 · Restore the shoe colour from the archived sculpt

**Hypothesis.** The archived black component touching the floor identifies the shape of each shoe. Repaint gold only when the current triangle's three positions match an archived black shoe triangle. The shoe decision comes from the approved art and matching geometry. The evaluator still uses the existing circles.

Using r5s as the geometric reference and r5u as the starting paint, the trial restored exactly 2,590 faces / 38.952 mm². The shared replay score went from 32/43 to 31/43. The old hem fixture r5.S7 moved from 0 to 0.258 mm² of black in its circle and failed. The newer r6.G8 still failed. The front crop shows a consistent black shoe separated visually from the gold hem. The physical shoe can be coloured as the art shows, while the old fixture's no-black expectation preserves a different front silhouette. Drop the variant for release and retain both expectations and their measured results for review. This experiment did not enter the full gate after its fixture regression.

The command is `scripts/grounded_restore_trial.py current.npz archive.npz result.npz --palette palette.json --job JOB.yaml --object-colour black --overpaint gold`. Compare the combined parts in the frozen current circles. The scratch renders compare grey, original paint, restored paint and approved artwork.

### 2026-12-05 · Experiment 5 · Preserve a small detail inside a matching rim

**Hypothesis.** A tiny colour feature inside an established, same-colour rim may be intentional. The unguided island rule erased 310 faces (0.864 mm²) of the archived teal bust's gold watch hand, which the grey sculpt and approved art both show. Detect the matching rim around the candidate via the shared surrounding colour component and require at least 270 degrees of local angular coverage. The first 1 mm normal-depth check saw a 132.9-degree gap and removed the hand. A 2 mm depth covered the raised rim with a 4.8-degree gap. The open collar borders next to the stray green paint still left gaps over 180 degrees.

The same guarded settings preserved the 310 watch faces exactly and removed four green marks totalling 0.640 mm² from the archived bust's neck. Surface islands fell from 7 to 3, or 3.84 to 3.20 mm². No vertex or triangle changed. Close-ups compare the sculpt, archived paint, unguarded cleanup and guarded cleanup. Its export uses the same one-stop toolhead plan as the checkpoint and passed the sliced gate.

| Early job | Circles before → guarded | Surface islands before → guarded |
| --- | ---: | ---: |
| Couple | 15/43 → 15/43 | 12 → 8 |
| Family | 34/127 → 34/127 | 136 → 115 |
| White tee | 0/3 → 0/3 | 4 → 4 |
| Teal bust | 0 circles | 3 → 3 |

The family leak_score body islands fell 148 → 131 and wrong-colour area fell 4.50 → 2.98 mm². The guard kept three candidates on the bride and the early teal watch detail, so they earned no speck-count improvement. The family object check still had six failures, and autocheck fell from 1,899 to 1,848. Couple autocheck fell from 822 to 769. The guarded variant supersedes the unguarded version as the cleanup candidate. It leaves larger colour regions to the object-specific paint stages.

Use the replay command with `--method scripts/edge_cleanup_trial.py --method-arg=--protect-rims`. The arguments and geometry tolerances were identical on all four early jobs.

## Sliced gate results

| Scratch input | Owner circles | Paint readback | Undeclared autocheck leaks | Stops | Full gate |
| --- | ---: | --- | ---: | ---: | --- |
| Early white tee | 0/3 | Pass | 0 | 0 | Fail |
| Early teal, islands only | 0 circles | Pass | 18 | 1 | Fail |
| Early couple | 15/43 | Pass both | 28 total | 0 bride, 1 groom | Fail |
| Early couple, narrow crease cut | 17/43 | Pass both | 16 total | 0 bride, 1 groom | Fail |
| Archived late teal, before cleanup | 0 circles | Pass | 0 | 1 | Pass |
| Archived late teal, islands only | 0 circles | Pass | 0 | 1 | Pass |
| Archived late teal, islands with matching-rim protection | 0 circles | Pass | 0 | 1 | Pass |

The white-tee and teal print subgates sliced successfully in upstream OrcaSlicer. Both couple groom variants passed the print subgate. Both bride variants failed the print subgate on enclosed paint regions. The family replay operates on the archived whole mesh and has no JOB.yaml for a combined sliced gate.

The archived late teal autocheck recorded 230 findings. The unguarded pass had 218 and visually erased an intentional detail. The guarded pass had 228, including the same ten declared findings at the gate threshold. The guarded export measured 101.38 × 67.20 × 130.00 mm, with a watertight single body and four paint codes. The independent trimesh reader could not follow the 3MF component paths. Paint readback and the upstream Orca CLI slice both succeeded.

## Selftests

All seven passed before the research changes and after crash recovery on the final code. The gate and fragile suites ran their slicer cases.

| Selftest | Before | Final |
| --- | ---: | ---: |
| selftest | 25 | 25 |
| selftest_p2 | 105 | 105 |
| selftest_gate | 19 | 19 |
| selftest_pipeline | 99 | 99 |
| selftest_build | 49 | 49 |
| selftest_consolidate | 25 | 25 |
| selftest_fragile | 32 | 32 |

Eye paint balance was measured in archived registered opening windows for the white tee and teal bust. The couple and family reports still need complete head-frame coverage for a comparable painted-eye score. The benchmark keeps the thirteen unresolved family expectations visible.

## Round 2 · Experiment 1 · Repair slivers before slicer welding

**Hypothesis.** A local edge collapse followed by a conforming split can repair a short edge while retaining every face row and its attributes. Check both model-space welding and the six-decimal plate placement used for export. Require the edge link condition and a local per-colour area bound. The output is withheld if any indexed, model-welded or plate-welded edge audit fails.

| Archive or fixture | Post-weld degenerates before → trial | Open / nonmanifold after | Circles before → after | Object failures before → after |
| --- | ---: | ---: | ---: | ---: |
| Early couple, both parts | 0 → 0 | 0 / 0 | 15/43 → 15/43 | 0/1 → 0/1 |
| Early family | 2 → 0 | 0 / 0 | 34/127 → 34/127 | 6/7 → 6/7 |
| Late family r15, plate space | 3,678 → 692 | 0 / 41 | Output withheld | Output withheld |
| Synthetic two-colour short edge | 2 → 0 | 0 / 0 | 4/4 regression checks | — |

The early-family repair retained 2,633,602 face rows and changed four triangles, all white. Maximum movement was 0.000305 mm. The net white area change was −9.2×10⁻¹⁰ mm², with 0.000506 mm² redistributed across the four triangle rows. All other material areas stayed identical. Its leak_score held at 148 body islands, 14.92 mm² of island area, 4.50 mm² wrong-colour area and 43.3 face raggedness. Autocheck held at 1,899 findings. Paint readback passed triangle-for-triangle on both couple parts and the family finish guide. The early family has eight close-ups around the repaired patch next to its grey sculpt. The early couple required no local mesh edits.

The first, flip-only trial changed 2 degenerates to 0 and introduced 2 post-weld nonmanifold edges. Its endpoints still welded across the new diagonal. It was dropped. Late r15 remained ambiguous even after 1,895 successful local collapses in the stress trial. Its model-space weld went from 3,634 degenerates and 57 nonmanifold edges to 646 and 49, respectively. It requires a wider repair around interacting weld groups. This trial used archived models outside the live r6 folders.

Run with `scripts/weld_safe.py source.npz repaired.npz --report weld.json`. The shared gate and the post-pass use the same weld kernel. The post-pass records signed and absolute per-row area changes by label.

Selftests before and after respectively, using the repository suites in the order selftest, p2, gate, pipeline, build, consolidate, fragile and face trace: 25/105/19/99/49/25/32/29 passed both times. The new weld suite adds 4/4 checks.

## Round 2 · Experiment 2 · Measure tolerance from the approved target

**Hypothesis.** The candidate's own paint edges could hide a thin streak. The Codex-figurine matcher in wedding-u1-skill/coloring/approved_match.py dilated the union of target and candidate edges. The corrected matcher dilates the target edge map. For the A/B comparison it uses the same camera, palette, foreground and close-call pixels for both masks.

The clean family boy lens passed. Injecting a 2.75 × 0.283 mm blue band across the printed iris behind the actual archived glasses gave **0.0000 mm²** hard error with the legacy band and **0.7792 mm²** with target-only tolerance. The existing 0.6 mm² patch criterion therefore rejects it. The archive-based regression can be generated with `scripts/selftest_art_agreement.py --family <family-job>`. It generates the streak in the real registered eye frame. The archived geometry remains the source in both cases.

| Early job | Raw art hard pixels, legacy → target only | Newly failing raw art patches | Raw art confidence | New front patches against aligned painted design | Eight-yaw occurrences |
| --- | ---: | ---: | --- | ---: | ---: |
| Couple | 88,775 → 98,712 | 27 | Cannot judge, IoU 0.916 | 13 | 46 |
| Family | 110,150 → 128,124 | 60 | Cannot judge, 10.7% ambiguous | 29 | 143 |
| White tee | 9,216 → 14,476 | 10 | Cannot judge, IoU 0.840 | 2 | 2 |
| Teal bust | 462,311 → 470,446 | 14 | Fail | 0 | 0 |

The designed comparison uses world-aligned early and later checkpoints and compares surfaces within 0.15 mm in depth. It writes close-ups against the grey sculpt at 0, ±35, ±60, ±90 and 180 degrees. Counts across views are occurrences, so one physical spot can recur. Front close-ups confirmed these previously weak or hidden patches:

- **Couple** — groom's gold-painted fingers (2.26 mm²), exposed skin wedge under the beard at the collar (2.00 mm²), and skin over a gold bangle (1.85 mm²).
- **Family** — black paint on the boy's cheek beside his glasses (2.20 mm²), red paint in the girl's hair (2.16 mm²), and black paint on the blue collar (1.96 mm²).
- **White tee** — two eyebrow tips where early paint left skin (0.80 and 0.68 mm²).
- **Teal bust** — the raw-art flags need visual confirmation. The aligned painted checkpoint introduced zero newly failing patches.

Archive checkpoint differences include design revisions and cannot all be called leaks. Registration and material confidence still control raw-art gate verdicts. The bridge uses the separate clone's matcher as a read-only dependency and changes its band in memory. Run `scripts/approved_match.py --checker <legacy-script> ...` or run `scripts/art_replay.py --projects <main-projects> --baseline <early-replay> --out <worktree-folder>` against the painted checkpoints.

The existing nine suites passed after the weld experiment, 387 checks. They held their counts after this experiment, with four additional standard art assertions and two optional archived-lens assertions.


## Round 2 · Experiment 3 · Shared protected crease cut

**Hypothesis.** A geodesic band whose two materials are already established on the mesh can follow a sculpted crease when the new cut gains concave edge support. Run the same cut, thresholds and one-nozzle band on all four early jobs. Reserve eyes, brows, lashes, teeth and mouths with the saved head frames and carry through the job's explicit designed-feature and cap masks. For the family group, use saved person IDs to lock inter-person contact and require both colours to have support on that person. Small connected details stay protected.

| Job or part | Circles, early → 0.40 mm | Autocheck findings, early → 0.40 mm | Wiggle, early → 0.40 mm | Surface islands, early → 0.40 mm |
| --- | ---: | ---: | ---: | ---: |
| Couple, bride | 15/43 → 17/43 combined | 357 → 327 | 0.288 → 0.254 | 7 → 7 |
| Couple, groom | Included in combined score | 465 → 421 | 0.255 → 0.238 | 5 → 7 |
| Family | 34/127 → 34/127 | 1,899 → 1,837 | 0.289 → 0.275 | 136 → 134 |
| White tee | 0/3 → 0/3 | 169 → 155 | 0.211 → 0.184 | 4 → 4 |
| Teal bust | 0 scored circles | 264 → 219 | 0.166 → 0.156 | 3 → 3 |

The groom's ear/hair border and thin ear/sideburn line moved from FAIL to PASS. The couple's object check stayed at 0/1 failures and the family's stayed at 6/7. Thirteen family circles still lack a scored expectation. The family leak_score body-island count fell from 148 to 146, area fell from 14.92 to 14.89 mm², and the face raggedness sum fell from 43.3 to 42.9. Disallowed colour area stayed at 4.50 mm² and face-island count stayed at 109. Across four jobs, autocheck findings fell from 3,154 to 2,959. The groom gained two surface islands, with their total area increasing from 3.81 to 3.98 mm². All five candidates retained geometry, protected labels and every non-label NPZ array. The archived couple's full sliced gate stayed FAIL on unresolved circles and leaks. The groom's print subgate stayed PASS, and the bride's still reported three enclosed paint islands of at least 15 mm². Both parts retained zero post-weld degenerates and nonmanifold edges, with exact paint readback. Both printed slices verified with zero pause commands. Tool changes were 586 → 583 on the bride and 596 → 596 on the groom. At the gate's 0.5 mm² threshold the undeclared leak counts fell from 7 to 6 on the bride and 21 to 19 on the groom.

**Dropped 0.65 mm.** The original width also fixed both ear checks but removed the 0.082 mm² purple cuff patch that the clasped-hands check expects. The couple scored 16/43, with one PASS-to-FAIL. Family, white tee and teal fixture results stayed at their early scores. The 0.40 mm version was chosen as one U1 nozzle width and applied across all four jobs. No circle coordinates enter the cutter or the protect masks.

**Review.** Local galleries under codex-results/round2/crease-nozzle and crease contain grey sculpt, early paint and candidate paint at 0, ±35, ±60, ±90 and 180 degrees. There are separate crops for each visible group of changed pixels and tighter eight-angle views for both improved groom ears. At this render resolution the views resolved 7,120 of 88,719 changed rows. Other changed rows were occluded or subpixel at those cameras. The close-ups still show some roughness in the early ear and beard borders and paint defects outside the winning circles.

For a single job use `scripts/crease_cut.py early.npz cut.npz --protect designed_features.npy`. The mask is one boolean per face. The command also reads embedded protection and caps, and accepts a matching `--person` file for a group model. The default band is 0.40 mm. To reproduce all jobs, first freeze and score the early archive with the normal replay command above, then run

```powershell
& $py scripts/crease_replay.py --projects $jobs --baseline projects/replay_early --out codex-results/crease-review --autocheck --render
```

Selftests before and after held at 391 checks across ten suites. Counts for selftest, p2, gate, pipeline, build, consolidate, fragile, face trace, weld safe and art agreement were 25, 105, 19, 99, 49, 25, 32, 29, 4 and 4. The final default CLI matched the measured groom NPZ array for array and refused to overwrite the target.


## Round 3 · Shared fast-pass integration

Synced to origin/figurines, including restore 9420054. The fast runner reads b0 and d800 arms from the main archive. It keeps the face stages unchanged, freezes the F1 43-circle snapshot, and runs the protected 0.40 mm crease cut and weld verification on the final scaled parts. Each stage uses the CPU, wall, and shared-load columns of bench.py. The gate runs one check at a time on this shared PC.

| Run | Full gate | Fixtures /43 | Undeclared leaks bride / groom | Stage wall / CPU seconds |
| --- | --- | ---: | ---: | ---: |
| F1 fast_b0 reference | FAIL, bride weld 4 | 14 | 2 / 1 | 723.4 / 954.4 |
| Initial copy b0 | Stopped at eyes, missing scratch render directory | — | — | 15.7 / 16.0 before stopping |
| b0 control, original cleanup | Stopped in cleanup on a 378 MiB allocation | — | — | 119.8 / 135.9 before stopping |
| b0 compiled vote, basic crease and weld | FAIL, both sliced print subgates PASS | 14 | 1 / 1 | 400.0 / 627.7 |

The initial runner copied the original face scripts but omitted their scratch renders directory. Restoring that directory resolved the file error. The original cleanup then ran out of memory at a dense ball vote. The bounded compiled tree traversal finished at 93.3 CPU s and 25.8 wall s, with 57% other load. All 1,766,874 cleanup labels matched the archived b0 exactly. The archived original cleanup recorded 321.7 CPU s and 242.9 wall s at 37% other load. This cold compiled path still exceeds 60 CPU s.

The bride's indexed/model/plate audit went from 4 welded degenerates to 0, with no open or nonmanifold edges. Both paint readbacks and both independent 3MF checks passed. The crease improved the groom ear/hair check r5.G4 and regressed the bride forehead r6.B3, leaving the score at 14. The output therefore remains a research candidate. The original triangle split added 39,716 faces and the decal stage added 778,506, from 948,652 to 988,368 to 1,766,874. After part split and scale, the bride has 728,092 faces and the groom has 1,037,746.

Initial b0 timings are in the local runner's times.tsv. Crease bride/groom wall, CPU, and other load were 5.4/3.2/22% and 4.7/4.6/20%. Weld was 5.8/5.6/22% and 4.8/4.6/20%. Gate was 208.8/389.0/28%. These are shared-host observations. The runner's first benchmark completed its gate and independent verification, then reported a shell EOF because the next experiment's script was edited during the run. The before/after gates and timing rows were already complete. The current script passed bash syntax validation.


### Tuned b0 and d800

The bounded ball vote keeps only one histogram per query. On CUDA it uses the same double-precision tree traversal and tie order as the compiled CPU path. The b0 CPU warm path was 20.7 wall / 88.8 CPU seconds (49% other load). The CUDA path was **20.0 wall / 18.6 CPU seconds** (11% other load, 18% sampled GPU utilisation). The archived b0, CPU warm b0, and CUDA b0 cleanup all have exactly the same label at every face. The two follow-up projected-leak scans added 57.1 CPU seconds, so cleanup plus those optional scans used 75.7 CPU seconds. These timings are shared-host measurements.

| Selected arm | Full gate | Fixtures /43 | Frozen undeclared leaks bride / groom | Faces bride / groom | Timed wall / CPU s |
| --- | --- | ---: | ---: | ---: | ---: |
| b0 CUDA, compact, forehead guard, projected leak trial | FAIL, both sliced print subgates PASS | 15 | 1 / 1 | 705,540 / 951,624 | 375.9 / 568.6 |
| d800 compiled CPU, same paint safeguards | FAIL, bride 30.02 mm² enclosed island | 15 | 1 / 2 | 614,090 / 739,306 | 355.2 / 603.3 |

b0 gains r5.G4 at the groom ear and keeps every F1 fast_b0 passing circle, including the bride forehead. d800 gains the ear and two bride hair landmarks relative to F1 b0, while the clasped-hands and right-bangle checks flip. Against its own pre-cut parts, the d800 stage gains two circles and loses the clasped-hands circle, 14/43 → 15/43. Its two groom detections refer to one projected feature. The d800 bride's gold-on-black enclosed region has 28% crease support. Both arms retain exact exported paint readback and both finish with 0 welded degenerates on each part. b0 starts at 1,766,874 faces after decals and compacts to 1,658,200. d800 starts at 1,447,496 and compacts to 1,363,314. Every removed star has one source triangle and identical paint and face attributes on the ring. The retriangulation changes no boundary curve, and validation checks surface area by material and closed connectivity.

| Stage | b0 wall / CPU / other load | d800 wall / CPU / other load |
| --- | ---: | ---: |
| Existing cleanup | 20.0 / 18.6 / 11% | 16.1 / 69.9 / 50% |
| Coplanar compaction | 3.4 / 2.4 / 18% | 2.6 / 2.5 / 21% |
| Crease bride | 4.0 / 3.8 / 47% | 3.4 / 2.8 / 23% |
| Crease groom | 4.5 / 4.0 / 15% | 3.6 / 2.6 / 18% |
| Projected leak scan bride | 26.4 / 31.9 / 14% | 28.1 / 33.5 / 25% |
| Projected leak scan groom | 21.0 / 25.2 / 18% | 21.1 / 25.9 / 23% |
| Weld bride | 5.6 / 4.9 / 12% | 3.4 / 2.7 / 26% |
| Weld groom | 4.2 / 4.0 / 17% | 3.4 / 3.2 / 18% |
| Sliced gate | 182.5 / 373.8 / 21% | 183.1 / 371.0 / 30% |

Both −40° close-ups show why blind projected repainting stalls here. The bride's gold strip is the visible rim of a raised drop earring behind the cheek. The groom's gold segment is the top sculpted button, above the pocket square in the approved art. A separate opt-in declaration file scopes these to the measured region, current/neighbor paint pair, finding type and 0.90 mm² maximum size. The print subgate still uses the original declarations. Applying the same review to the saved raw findings gives 1/0 genuine undeclared findings on historic F1 b0, and 0/0 on tuned b0 and tuned d800. This is a reclassification of the saved scans. Original counts remain in the table. The eight-yaw local galleries include 215 changed visible regions for the first b0, 169 for tuned b0, and 181 for tuned d800. The projected repaint tried eight bride face changes on b0 and nine on d800, made no groom changes, and left the same flagged feature above the threshold. Omit that repaint when the two observed features are explicitly protected.

### Interacting weld groups

The late-family experiment first applied the established link-safe collapses, then tried simultaneous micro-separation on connected clusters of colliding vertices. It keeps face labels and winding and bounds local material area drift. On late r15 it completed 1,846 collapses and separated 223 of 367 candidate groups. Plate-space degenerates fell from **3,678 to 338** and nonmanifold edges from **48 to 32**, with 0 open edges. Model-space counts fell from 3,634/57 to 322/42. Largest net change for any paint label was 0.000038 mm². It took 63.7 wall / 63.4 CPU seconds (12% other load). The report withheld output, so no late-family print or paint score was assigned.

The remaining indexed surface is closed, and the same vertices still collide at 0.0001 mm export precision. A valid source cut needs to reuse the same split-vertex index on a shared seam and coalesce cut-polygon corners inside a single weld cell before triangulation. Avoid subdividing already-micro edges when both generated endpoints fall into one cell after scaling and placement. The cluster trial gives evidence about the bounded repair. It leaves open whether a wider patch retessellation could repair the remaining archive.

### Restored replay inputs

The first old-summary replay compared the saved normalized input with the restored one. White tee changed by only 0.0022 mm² of matched paint, but first-hit rays missed 19.16 mm² in both directions over 15,564.91 mm². The run halted at white tee after 47.4 wall / 48.5 CPU seconds (14% other load). A short two-sided ray probe before longer tests handles thin surfaces by checking their nearest intersection in both directions. A synthetic double surface passes this test without weakening either the 0.04 mm coordinate tolerance or the 0.5 mm² paint threshold. The fallback stores both source hashes, both prepared hashes, and whether the old prepared checksum was available before the restoration.


### Accepted restore comparisons and four-job holdout

The short paired probes accepted both restored early inputs. At the same 0.04 mm position and 0.5 mm² paint tolerances, the worst direction found 0.002196 mm² different paint and 0.006333 mm² unmatched surface on white tee, and 0.002726 mm² different paint and 0.626994 mm² unmatched surface on teal. Old and new source and prepared hashes are in the respective replay summaries. The legacy prepared copies predate saved checksums, so the report records that provenance. The retry timings were 14.9 wall / 16.7 CPU seconds at 12% other load for white tee, and 13.5 / 14.9 seconds at 13% for teal.

| Early holdout | Circles before → after | Autocheck findings before → after | Undeclared ≥ 0.5 mm² after | Full sliced gate |
| --- | ---: | ---: | ---: | --- |
| Couple | 15/43 → 17/43 | 822 → 748 | 6 bride / 19 groom | FAIL. Bride print subgate FAIL and groom PASS |
| Family | 34/127 → 34/127 | 1,899 → 1,837 | Whole-mesh scan only | No whole-model JOB.yaml |
| White tee | 0/3 → 0/3 | 169 → 155 | 0 | FAIL on circles. Print subgate PASS |
| Teal bust | 0 scored circles | 265 → 219 | 16 | FAIL on leaks. Print subgate PASS |

The four holdouts gained two circles with zero regressions across 173 scored fixtures. All five outputs ended with zero post-weld degenerates, and early family went from two to zero. Its leak_score body islands fell from 148 to 146 and disallowed paint remained at 4.50 mm². These are already painted archives, so this replay applies the shared protected crease and weld stages. The F1 face chain and the couple's projection declarations belong to the separate fast benchmark. The fresh baseline took 275.3 wall / 328.7 CPU seconds at 13% other load. The four-job replay including serial slices, leak scans and reviews took 1,058.8 wall / 1,571.2 CPU seconds at 15% other load. Eight-yaw galleries beside the grey sculpt and approved front cover 337, 103, 293 and 258 visible changed regions, respectively.

### Reviewed b0 rerun

Reran the tail from the exact CUDA-painted b0 checkpoint with optional projection declarations and the projected repaint switched off. The 15/43 score kept every original F1 pass. Both autochecks reported **0 / 0 undeclared leaks** and both sliced print subgates passed. The full release gate still failed on the remaining 28 circles. The part counts stayed at 705,540 / 951,624, and coplanar compaction's maximum material-area drift was 1.2×10⁻¹⁰ mm². The plans call for zero bride pauses and one groom pause. The measured suffix including the successful art audit was 275.2 wall / 465.3 CPU seconds, with the gate at 181.5 / 374.6 seconds and 20% other load. The reused prefix through CUDA cleanup had measured 55.8 wall / 52.8 CPU seconds. These were separate timed runs. The local eight-yaw gallery contains 169 visible changed regions in 31 panels.

The first art audit stopped on a missing labels argument after print verification. The runner now supplies the separate face-label file the legacy matcher requires and checks for both diagnostic outputs. The rerun took 6.1 wall / 6.2 CPU seconds at 30% other load. Target-only tolerance produced the audit. The photo comparison returned CANNOT_JUDGE because silhouette IoU was 0.922 against the unchanged 0.95 confidence threshold. The 6,206 newly hard pixels formed 23 patches that need a registered review before assigning a verdict.

## 2026-12-05 · Round 4

### Source weld protection and late-family recovery

**Hypothesis.** Coalesce crossings into shared, indexed edge corners before triangulation. Protect the weld at the model and placed offsets by checking distance against a full weld-cell diagonal. When recreating an archive, preserve the link condition, orientation, and material area on every local collapse.

The tracked family contour entry point now calls the shared cut. The two stress fixtures create a post-weld degenerate when the crossing guard is disabled. Enabling it gives 0 degenerates, 0 open edges and 0 nonmanifold edges for both collisions. An ordinary cut preserves all source-row material and metadata assignments and area per parent. Source tests passed 3/3. The read-only project retains `final_r15.npz` and the mom glasses/face maps. The 2026-12-03 disk cleanup in `SESSION_LOG.md` records deletion of the pre-cut r14/r14b meshes and intermediate maps needed by `run_r15.sh`.

| Archived r15 trial | Plate degenerates / nonmanifold / open | Model degenerates / nonmanifold | Gate / paint readback | Wall / CPU / other load |
| --- | ---: | ---: | --- | ---: |
| Input | 3,678 / 48 / 0 | 3,634 / 57 | FAIL / unavailable | — |
| Round 3 row-preserving repair | 338 / 32 / 0 | 322 / 42 | WITHHELD / unavailable | 63.7 s / 63.4 s / 12% |
| Link-safe corner contraction, greedy separation | 110 / 33 / 0 | 106 / 45 | WITHHELD / unavailable | 72.7 s / 72.2 s / 20% |
| Contraction with winding-preserving local optimisation | 22 / 20 / 0 | 18 / 21 | WITHHELD / unavailable | 77.1 s / 76.5 s / 25% |
| Mixed-axis separation with a second contraction pass | 6 / 4 / 0 | 8 / 5 | WITHHELD / unavailable | 91.0 s / 90.6 s / 15% |
| Mixed axes with expanded incident ring | 0 / 0 / 0 | 0 / 0 | Topology PASS, output written | 91.6 s / 91.4 s / 14% |

The contraction passed the link and material-area constraints for 2,012 edges, removing 4,024 sliver rows. Optimisation resolved 58 additional groups while maintaining zero indexed nonmanifold and open edges. None of the withheld candidates was scored on circles, object checks, or autocheck because no candidate qualified for export.

Pair-specific separation axes resolved another 11 clusters and left two. The largest net material area change was 0.000115 mm². Two of the last edge contractions failed the link condition and the other two would reverse an incident face. The next recovery test lets the residual groups redistribute submicron motion to their incident ring.

The expanded ring solved both residual groups while preserving indexed winding. The before/after rows were 6,834,330 → 6,830,306, with 0.000114396 mm² maximum net material-area change. The written NPZ passed all model and plate defect counts and both indexed topology checks. Run the offline recovery with `scripts/rebuild_weld_corners.py INPUT.npz OUTPUT.npz --extend-ring --report AUDIT.json`.

| Late r15 verification | Result | Wall / CPU seconds / other load |
| --- | --- | --- |
| Archived circles and objects | 56/127 circles, 3/7 objects | 55.2 / 54.4 / 33% |
| Repaired circles and objects | 57/127, no fixture lost, same 3/7 object passes | 56.1 / 55.1 / 35% |
| Finish-guide export | 6,830,306 painted triangles | 32.0 / 31.2 / 37% |
| Exact 3MF readback | Identical triangle order, zero label mismatches or partially painted triangles, 0.000010 mm max export displacement | 33.5 / 33.1 / 24% |
| Eight-yaw grey-sculpt gallery | No visible label changes at 10 pixels/mm | 9.6 / 9.4 / 22% |
| Frozen archive autocheck before | 109 raw / 109 reviewed at ≥0.5 mm², 905 total findings | 107.4 / 137.1 / 28% |
| Frozen archive autocheck after | 109 raw / 109 reviewed at ≥0.5 mm², 905 total findings | 108.6 / 138.0 / 30% |

The only score change was `r10-girl-1` passing on the recovered triangle layout. The frozen scans used the same six angles and detector settings without an external mask. No family projection declarations were applied. The 109 threshold hits matched by kind, position, area, and colour pair. These checks used the recovered late archive because the original r14b cut checkpoint was deleted. The finish guide contains the archive's finish palette. It is for paint readback and silhouette review. The four-head slice measurements below use the separately planned b0 parts.

Before Round 4 the guarded non-slicing suite passed 349/349 across nine scripts. The two slicing suites were deferred while the shared slicer was occupied. After the changes the full guarded suite passed **406/406** including gate 19/19, fragile 32/32, and Round 4 6/6.

### Clothes min-cut on b0

**Hypothesis.** Relax a local copy of the sculpt to measure broad concavity that individual triangle normals miss. Use that signal in the family-style cut, with a 1.2 mm band, material roles, a per-face change charge in mm², and crease-weighted edge lengths in mm. Existing masks protect caps and face designs. Small components in an accent colour shared by a garment and jewellery remain fixed.

| Stage / job | Fixtures before → after | Raw leaks | Reviewed leaks | Unprotected islands | Crumbs |
| --- | ---: | ---: | ---: | ---: | ---: |
| b0 crease | 15/43 → 14/43 | 2 → 2 | 0 → 0 | 25 → 25 | 1 → 1 |
| Early couple crease | 17/43 → 18/43 | 25 → 24 | 25 → 24 | 35 → 33 | 4 → 2 |
| Early family crease | 34/127 → 36/127 | 89 → 91 | 89 → 91 | 168 → 174 | 0 → 0 |
| White tee crease | 0/3 → 0/3 | 0 → 0 | 0 → 0 | 14 → 15 | 1 → 1 |
| Teal crease | 0/0 → 0/0 | 16 → 19 | 16 → 19 | 13 → 13 | 1 → 1 |

**Drop.** None of the six clothes fixtures improved and `r6.G5` lost its 0.030 mm² purple edge at the right fingers. The procedure relabelled 6.071 mm² on the bride and 46.874 mm² on the groom. Its two cuts took 2.7 / 2.5 s wall/CPU (21% other load) and 3.3 / 3.3 s (22%). The two autochecks took 32.1 / 37.3 s (25%) and 25.4 / 31.4 s (25%). The frozen leak check saw one finding on each part. The existing job-file review covers only the raised earring's rim and the top button. The regression disqualified the trial before the print gate.

The eight-yaw b0 gallery has 60 visible changed regions. At yaw −60 the material edge moved across the cuff and fingers. The pocket square filled more of its sculpted lip at +35, but its lower edge remained uneven.

The early couple gained the collar and bride's left strap checks, lost the groom fingers check, and added an unprotected island on the groom (20 → 21) despite reducing the combined count. The family gained three circles and lost `r14-mom-3`. The family also had two extra gate-threshold autocheck findings, so the cut fails independently of the fixtures.

| Crease trial | Cut wall / CPU seconds / other load | Autocheck wall / CPU seconds / other load | Changed regions in the eight-yaw gallery | Gate |
| --- | --- | --- | ---: | --- |
| b0 | 2.7 / 2.5 / 21% and 3.3 / 3.3 / 22% | 32.1 / 37.3 / 25% and 25.4 / 31.4 / 25% | 60 | Disqualified |
| Early couple | 5.0 / 4.9 / 16% and 7.3 / 6.9 / 29% | 32.3 / 38.3 / 17% and 28.6 / 33.1 / 27% | 165 | Disqualified |
| Early family | 8.3 / 8.1 / 24% | 106.8 / 135.7 / 21% | 387 | Disqualified |
| White tee | 6.4 / 6.2 / 31% | 29.4 / 36.7 / 26% | 120 | Disqualified |
| Teal | 5.6 / 5.4 / 21% | 45.7 / 56.1 / 25% | 65 | Disqualified |

### Narrow garment detail candidates

The relief test looks only at small contrasting paint components surrounded by one garment material. It fits the unpainted jacket next to a raised accent and trims the existing paint at a subtriangle height contour. The separate collar-gap test requires an intervening thin component bounded by two large, art-specified materials. It closes the gap only when the interior sculpt crease costs substantially less than leaving the original border. The valley/protection fixture passes with the artificial gap on a crease and with one locked face. The settings for each algorithm apply to every job. The role file supplies palette labels and the intended material contacts.

| Floor-height relief trial | Fixtures before → after | Raw leaks | Reviewed leaks | Unprotected islands | Crumbs | Cut wall / CPU seconds / other load |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| b0 | 15/43 → 15/43 | 2 → 2 | 0 → 0 | 25 → 27 | 1 → 1 | 2.3 / 2.1 / 28% and 5.6 / 5.4 / 20% |
| Early couple | 17/43 → 17/43 | 25 → 25 | 25 → 25 | 35 → 36 | 4 → 4 | 3.7 / 3.5 / 20% and 11.3 / 11.0 / 11% |
| Early family | 34/127 → 34/127 | 89 → 89 | 89 → 89 | 168 → 168 | 0 → 0 | 1.3 / 1.1 / 9% |
| White tee | 0/3 → 0/3 | 0 → 0 | 0 → 0 | 14 → 14 | 1 → 1 | 1.2 / 1.1 / 9% |
| Teal | 0/0 → 0/0 | 16 → 16 | 16 → 16 | 13 → 13 | 1 → 1 | 1.2 / 1.1 / 16% |

**Drop the unguarded relief trial.** The b0 groom and early groom made 194 and 242 crossings on the real meshes. The shared source cut certified both at zero indexed/model/plate weld defects. The b0 groom had 952,012 faces. The b0 and early-couple refits added unprotected islands and were disqualified before print gating. The b0 G6 circle stayed at 0.368 mm² of gold. The side close-ups show cleaner middle buttons, with the lowest visible button still spilling onto the jacket. Both changed groom meshes have eight yaw views, with 12 and 13 visible changed regions respectively. Their autochecks took 24.9 / 31.5 s (25% other load) and 25.8 / 31.3 s (14%).

The next trial samples the actual relief from the dome in forty radial directions. It clips only sufficiently round outlines and discards or restores small paint fragments introduced by the cut. This test addresses the jacket band still attached to the button and the islands the first trial created.

```powershell
$py = 'C:/Users/tejas/.venvs/e3d/Scripts/python.exe'
$projects = 'C:/Users/tejas/Documents/figurines/projects'
& $py scripts/round4_bench.py --projects $projects --out codex-results/round4/relief-retry --stage relief --render
& $py scripts/round4_bench.py --projects $projects --out codex-results/round4/gap --stage gap --render
```

From the isolated Windows worktree, run the reviewed b0 profile on a fresh tag:

```powershell
$env:REVIEW_DECLARATIONS = '1'
& 'C:/Program Files/Git/bin/bash.exe' projects/couple_gown_sherwani/f1/run_fast_codex.sh b0 reviewed
```

For the archive holdout, use a fresh baseline from replay_colouring.py on the main projects directory, then run crease_replay.py with that baseline and `--weld --render --autocheck --gate`. Cold, warm, archived input and fixture timings remain separate in the local times.tsv files. The before and after suites held every original count, 25, 105, 19, 99, 49, 25, 32, 29, 4 and 4. Nine additional tests cover the compiled vote, compaction, restored paint and thin-surface matching, scoped declarations and an interacting weld group.

The runner-only labels fix was verified with Bash syntax validation and an actual audit on the same exported parts. The duplicate suite repeated the 25 basic and 105 P2 checks successfully, then waited on an active Snapmaker Orca window. The complete 400-check run had already finished against the final Python code.

### Narrow border gap and guarded radial relief results

The gap cut changed no labels across b0 and the four holdouts. The dominant middle colour was connected to a broader region or lacked two supported neighbours and a cheaper interior cut. No circle, leak, island, object or crumb score changed, and no mesh needed a fresh gate or close-ups. Cuts on b0 took 1.9 / 1.6 s and 2.2 / 2.1 s wall/CPU (13% and 10% other load). On the early couple they took 3.6 / 2.7 s and 4.3 / 4.0 s (14% each). The no-op holdout commands took 1.2–1.4 s wall. The sampler missed CPU readings for the short family and white tee commands.

| Guarded radial relief | Fixtures before → after | Raw leaks | Reviewed leaks | Unprotected islands | Crumbs | Cut wall / CPU seconds / other load |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| b0 | 15/43 → 16/43 | 2 → 2 | 0 → 0 | 25 → 25 | 1 → 1 | 2.2 / 1.9 / 26% and 5.6 / 4.9 / 18% |
| Early couple | 17/43 → 18/43 | 25 → 25 | 25 → 25 | 35 → 35 | 4 → 4 | 3.4 / 3.3 / 15% and 12.1 / 11.7 / 11% |
| Early family | 34/127 → 34/127 | 89 → 89 | 89 → 89 | 168 → 168 | 0 → 0 | 1.3 / 1.1 / 14% |
| White tee | 0/3 → 0/3 | 0 → 0 | 0 → 0 | 14 → 14 | 1 → 1 | 1.3 / 1.0 / 11% |
| Teal | 0/0 → 0/0 | 16 → 16 | 16 → 16 | 13 → 13 | 1 → 1 | 1.2 / 1.0 / 8% |

The guarded cut held every individual part's leak, unprotected-island, and crumb count. The new stage alone gained the jacket/button fixture on both versions of the couple. On b0 its gold area fell 0.368 → 0.000 mm², with zero losses. The four other scored wardrobe locations and the neck flap still fail. Both groom meshes passed model and plate weld audits. The galleries record 16 and 18 changed regions over the eight yaws, with the round foot visible from the front and at −35 and −60. The two groom rescans took 22.2 / 28.1 s (12% other load) and 26.0 / 31.3 s (14%). The early couple still fails the full fixture and leak requirements. Fresh slicing was done on b0.

| Remaining b0 wardrobe fixture | Measured result |
| --- | --- |
| r5.S3 neck flap | 0% black |
| r5.S4 left strap | 48.3% gold |
| r5.S7 hem toe | 0.296 mm² black |
| r6.G4 collar under the left beard | 8.31 mm² of other colours |
| r6.G8 gown hem by the shoe | 0.985 mm² gold |

### Fresh b0 mesh-to-gate run

Run `projects/couple_gown_sherwani/f1/run_fast_codex.sh b0 round4_garment` from the Codex worktree with `ROUND_GARMENT=1 REVIEW_DECLARATIONS=1 CHECK_APPROVED=0`. This times the mesh through the required sliced gate and independent 3MF verification. The optional front-art audit is outside the timed run. The arm, spec, frozen circle file, and raw declaration file match the Round 3 inputs.

| Gate | Fixtures | Raw leaks, bride / groom | Reviewed leaks, bride / groom | Total wall / CPU seconds / other load |
| --- | ---: | ---: | ---: | --- |
| Full gate FAIL, both sliced print subgates PASS | 16/43 | 1 / 1 | 0 / 0 | 355.2 / 539.7 / 24% |

The bride has 705,540 faces and zero stops. The groom has 951,984 faces and one stop at 75.73 mm. Both have exact exported paint readback, zero post-weld degenerates, and zero hand-painting. The object check passed 1/1. The existing job-file review covered the earring rim and the top button. The fresh groom's jacket fixture passed with 0.000 mm² gold in the circle. All 15 b0 control passes were retained.

| b0 stage | Wall seconds | CPU seconds | Other load |
| --- | ---: | ---: | ---: |
| segment | 2.1 | 1.9 | 18% |
| label | 6.8 | 6.6 | 29% |
| beard collar | 3.4 | 3.8 | 21% |
| eyes | 2.1 | 1.9 | 13% |
| beard2d | 1.0 | 0.8 | 9% |
| whole model | 17.8 | 18.8 | 13% |
| finalize | 3.4 | 3.3 | 18% |
| cleanup | 20.6 | 19.1 | 16% |
| compact | 3.3 | 2.6 | 10% |
| person whole | 0.3 | 0.0 | 0% |
| soles | 7.9 | 7.6 | 22% |
| person npy | 0.6 | 0.0 | 33% |
| parts | 22.3 | 27.0 | 18% |
| scale | 0.4 | 0.0 | 42% |
| capfill | 2.5 | 2.5 | 14% |
| protect | 0.6 | 0.0 | 25% |
| protect forehead bride | 0.7 | 0.0 | 42% |
| crease bride | 3.5 | 2.7 | 19% |
| weld bride | 6.2 | 5.3 | 20% |
| garment bride | 2.1 | 2.0 | 25% |
| protect forehead groom | 0.6 | 0.0 | 0% |
| crease groom | 4.3 | 4.0 | 22% |
| weld groom | 4.2 | 4.0 | 14% |
| garment groom | 5.4 | 5.2 | 13% |
| fixtures npz | 3.5 | 2.6 | 12% |
| export | 9.2 | 8.7 | 20% |
| gate | 193.5 | 381.5 | 28% |
| verify | 19.3 | 19.0 | 21% |

## 2026-12-05 · Round 5

### Combined b0 button trace

Synced `origin/combine/f1` at `b425444`. The before suite passed 369/369. The first replay reused the byte-identical Round 4 b0 prefix through cleanup and ran the combined tail with `ROUND_GARMENT=1 REVIEW_DECLARATIONS=1 CHECK_APPROVED=0`.

| Run | Gate | Fixtures | Raw leaks, bride / groom | Reviewed leaks, bride / groom | Wall / CPU seconds / other load |
| --- | --- | ---: | ---: | ---: | --- |
| Coordinator combo2 control | Both slices pass, full gate fails | 25/43 | 1 / 2 | 0 / 1 | 385.5 s wall for the tail |
| Guarded button trace on the combined tail | Both slices and readbacks pass, full gate fails | 26/43 | 1 / 2 | 0 / 1 | 366.5 / 572.5 / 37% |

The only fixture difference was `r6.G6` passing. The groom had 953,834 triangles. The garment step took 2.5 / 2.2 s wall/CPU on the bride (32% other load) and 6.7 / 6.4 s on the groom (33%). The groom's unprotected island count was 13 → 13, and crumbs stayed at one. The full gate took 220.5 wall / 419.7 CPU seconds at 38% other load. The 0.855 mm² gold strand at the bangle end wall remained visible in both raw reports. The separate b0 combine profile scopes its review to the observed colour pair, strand kind, location and maximum area.

### Decided-face contract

The combined runner passes the same face-ordered boolean mask to crease, guarded leak repair, and garment. Welding in the combined runner retains the face row assignments. Garment contour children inherit each input row's label and edit lock. The external mask remains outside the embedded design protection used by autocheck. Four focused tests passed, including a synthetic guarded leak that remains visible when its face is locked.

The real garment-stage audit found identical triangles and paint on all 143,022 decided bride faces and 96,049 decided groom faces. The eight-yaw review showed 16 visible changed regions at the jacket buttons.

### Collar and hem trials

These independent trials start from the same 25/43 combined checkpoint immediately before the garment trace. They infer the collar strip from the top of the main garment and infer shoe contact and the floor strip from assembled mesh geometry. The settings contain no fixture locations.

| Trial | Fixtures | Raw / reviewed leaks | Gate disposition | Wall / CPU seconds / other load |
| --- | ---: | --- | --- | --- |
| Collar, both protection sources | 25/43 | Unchanged input | No-op | 2.7 / 2.4 / 22% |
| Collar, anatomical strip with edit-only protection | 26/43 | No rescan | Disqualified on islands | 2.7 / 2.6 / 23% |
| Hem and toe | 25/43 | No rescan | Disqualified on islands | 10.5 / 10.4 / 20% |
| Hem only, wider contact allowance | 25/43 | No rescan | Disqualified on fixture result | 9.7 / 9.6 / 19% |

The protected collar trial found 6,548 skin faces in reach of both the beard and cloth, all held by an existing design or decision mask. The anatomical trial gained G4, but raised the unprotected island count from 29 to 30 under its edit eligibility. S3 stayed at 0% black. The original hem trial reduced G8 gold from 0.985 to 0.400 mm², retained clean welds, and raised the groom's unprotected islands from 13 to 16. The wider bride-only trial left G8 at 0.400 mm² and increased the area of the bride's existing unprotected paint. S7 stayed at 0.296 mm² black. The trial close-ups show a cleaner shoe overlap and, in the toe trial, a gold strip that spreads beyond the desired line. Keep the combined checkpoint for all four locations.

### Watch crossover

The two pre-compaction NPZ hashes were identical. Re-running the full small-parts stage took 20.0 wall / 15.7 CPU seconds on the compacted input and 16.9 / 15.9 seconds on the uncompacted input. The bezel fits agreed, including the 0.358 / 0.470 mm minimum and median measured width. The three-way crossover holds the model and fixture file independently.

| Small-parts output | Live S6 circle | Frozen S6 circle |
| --- | ---: | ---: |
| Compacted A/B | 100.0% gold | 88.3% gold |
| Uncompacted A/B | 100.0% gold | 88.3% gold |
| Historical Claude t7 | 100.0% gold | 88.3% gold |

The historical small-parts check uses the live circle. Its centre is about 0.53 mm from the frozen F1 centre, with a circle radius of 0.15 mm. The frozen S6 failure reproduces on the historical mesh. Keep the frozen benchmark and the current compaction. No review criteria or circle positions changed.

The collar trial also tested coalescing newly created paint fragments up to 0.50 mm² when an existing colour fully surrounds them. The result stayed at 26/43 and 30 unprotected islands. Cut time was 2.7 wall / 2.4 CPU seconds at 14% other load. It was screened out before autocheck or slicing.

### Fresh combined export and speed check

The updated runner rebuilt from the b0 arm with `REVIEW_DECLARATIONS=1 CHECK_APPROVED=0`. The mesh-through-export step took 175.8 wall / 166.0 CPU seconds at 24% other load, with 26/43 fixtures. The bride and groom packages match every uncompressed ZIP entry from the sliced checkpoint. The packages have different ZIP container hashes.

The guarded non-slicing after suite passed 322/322, including all four decided-face checks. The standalone gate and fragile suites that launch slices require Orca to be free. Their before counts were 19/19 and 32/32.

| Fresh export check | Full gate | Fixtures | Raw leaks, bride / groom | Reviewed leaks, bride / groom | Wall / CPU seconds / other load |
| --- | --- | ---: | ---: | ---: | --- |
| Serial, non-slicing | FAIL, draft geometry checks pass | 26/43 | 1 / 2 | 0 / 0 | 114.3 / 125.6 / 13% |
| Two workers, non-slicing | FAIL, draft geometry checks pass | 26/43 | 1 / 2 | 0 / 0 | 70.0 / 145.2 / 33% |

Both checked all export readbacks and returned identical gate JSON, including the reviewed bangle finding. The draft timing saves 44.3 wall seconds and costs 19.6 CPU seconds.

| Sliced gate on identical b0 exports | Full gate | Fixtures | Raw leaks, bride / groom | Reviewed leaks, bride / groom | Wall / CPU seconds / other load |
| --- | --- | ---: | ---: | ---: | --- |
| Serial | FAIL, both print subgates PASS | 26/43 | 1 / 2 | 0 / 0 | 321.9 / 449.1 / 50% |
| Two workers | FAIL, both print subgates PASS | 26/43 | 1 / 2 | 0 / 0 | 126.2 / 432.7 / 48% |

Gate results were identical, and both part autocheck JSON files were byte-identical. The model and paint inputs were the same for both runs. Two workers saved 195.7 wall seconds in this paired run. `GATE_JOBS=2` in the combined runner uses that schedule after waiting for 6 GB free and an idle slicer. The serial mode remains the default and waits for 3 GB.

The fresh full command was `GATE_JOBS=2 REVIEW_DECLARATIONS=1 CHECK_APPROVED=0 bash projects/couple_gown_sherwani/f1/run_fast_combo.sh b0 round5_parallel`. It took **316.5 wall / 625.4 CPU seconds (33% other CPU load)**. The sliced gate took 120.9 wall / 426.2 CPU seconds. Both print subgates and exact paint readbacks passed. Raw leaks were 1 / 2, and reviewed leaks were 0 / 0. The release gate remains FAIL at 26/43. Every internal 3MF package entry and raw autocheck report matched the validated runs, and both gate result lists were identical. The complete after suite passed **373/373**, including both sliced suites and all four decided-face checks. The optional approved-front audit was outside the speed measurement.

| Fresh b0 stage | Wall seconds | CPU seconds | Other load |
| --- | ---: | ---: | ---: |
| segment | 2.2 | 2.0 | 19% |
| label | 6.8 | 6.6 | 17% |
| beard collar | 3.4 | 3.6 | 28% |
| eyes | 2.1 | 1.8 | 10% |
| beard2d | 1.0 | 0.0 | 10% |
| whole model | 19.7 | 19.9 | 27% |
| finalize | 3.8 | 3.7 | 30% |
| cleanup | 21.9 | 20.5 | 26% |
| compact | 3.7 | 3.2 | 32% |
| person whole | 0.7 | 0.0 | 80% |
| soles | 11.6 | 7.9 | 13% |
| person npy | 0.8 | 0.0 | 44% |
| parts | 23.8 | 27.9 | 22% |
| scale | 0.5 | 0.0 | 0% |
| capfill | 3.5 | 2.5 | 17% |
| protect | 0.8 | 0.0 | 0% |
| small parts | 16.4 | 15.5 | 24% |
| protect forehead bride | 0.7 | 0.0 | 42% |
| sp protect bride | 1.2 | 1.7 | 18% |
| crease bride | 3.8 | 3.5 | 26% |
| weld bride | 6.3 | 6.2 | 38% |
| garment bride | 2.3 | 2.1 | 25% |
| protect forehead groom | 0.6 | 0.0 | 0% |
| sp protect groom | 1.2 | 2.6 | 30% |
| crease groom | 4.5 | 4.2 | 21% |
| weld groom | 4.5 | 4.4 | 24% |
| garment groom | 6.1 | 5.4 | 25% |
| fixtures npz | 3.8 | 3.6 | 25% |
| export | 9.3 | 8.9 | 16% |

| Full two-worker b0 stage | Wall seconds | CPU seconds | Other load |
| --- | ---: | ---: | ---: |
| segment | 2.7 | 2.1 | 22% |
| label | 7.4 | 7.2 | 28% |
| beard collar | 3.1 | 3.5 | 24% |
| eyes | 2.3 | 2.1 | 15% |
| beard2d | 1.1 | 0.9 | 42% |
| whole model | 19.1 | 19.8 | 20% |
| finalize | 3.7 | 3.6 | 19% |
| cleanup | 21.0 | 20.1 | 18% |
| compact | 3.4 | 2.6 | 23% |
| person whole | 0.7 | 0.0 | 0% |
| soles | 9.4 | 9.2 | 31% |
| person npy | 0.6 | 0.0 | 40% |
| parts | 26.0 | 29.8 | 33% |
| scale | 0.6 | 0.0 | 0% |
| capfill | 3.4 | 2.8 | 29% |
| protect | 0.7 | 0.0 | 0% |
| small parts | 16.6 | 15.3 | 25% |
| protect forehead bride | 0.3 | 0.0 | 80% |
| sp protect bride | 1.2 | 2.2 | 54% |
| crease bride | 3.6 | 3.5 | 26% |
| weld bride | 5.9 | 5.7 | 22% |
| garment bride | 2.2 | 2.2 | 24% |
| protect forehead groom | 0.3 | 0.3 | 13% |
| sp protect groom | 1.2 | 2.5 | 29% |
| crease groom | 4.6 | 4.3 | 22% |
| weld groom | 4.4 | 4.3 | 28% |
| garment groom | 6.2 | 6.1 | 27% |
| fixtures npz | 3.9 | 3.8 | 26% |
| export | 9.8 | 9.7 | 24% |
| gate | 120.9 | 426.2 | 45% |
| verify | 21.2 | 20.8 | 32% |

## 2026-12-05 · Round 6

Merged origin/figurines through ee9984e, retaining both session-log histories. The synced challenge file ends at Round 5. The owner supplied Round 6 and authorised split NPZs in this worktree for comparison. The combined runner produces no split comparison 3MF. Its print route sends the untouched group topology through colour work, sole flattening and one-piece export. Before suite passed 358/358 across eight scripts.

### Three-way comparison

Imported the tested c4b8bfc tracer and removed the old face cleanup entries from the run-local copy. Split comparison masks use the explicit source row from the sole mesh. Later edit passes receive the tracer's design locks plus the small-parts decision mask.

| Arm | Before small parts | After small parts | After crease | After garment | Split-export gate | Wall / CPU / other load |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| b0 | 21/43 | 30/43 | 29/43 | 30/43 | NPZ comparison, closed weld audits on both parts | 128.4 / 120.0 s / 22% |
| d800 | 21/43 | 29/43 | 27/43 | 28/43 | NPZ comparison, closed weld audits on both parts | 107.7 / 102.6 s / 26% |

Against the Round 5 b0 pass set, b0 gained G5 jaw, r6.B1, B2, G2, G3 and lost r6.B6. d800 also gained r6.G1 and lost r5.B5, r6.B5, G5 and G7. The before-small-parts face output has G1 and B4 passing on both arms. The crease step loses both on b0 and loses B4 plus the clasped fingers on d800. On b0 B6 was already failing at the small-parts output, with 0.15 rad/mm wiggle over 4.3 mm. This is independent of the downstream edit-lock regression.

### Archived one-piece planner

The shared rejoin of the read-only legacy in-place pair recovered 5,160,760 faces in one closed body. The owner orientation turn +20 and tilt −45 reproduced one stop, window **82.731–88.574 mm**, at the 0.16 mm layer band. With a common forward normal and the specified stops-first, face-upness-second ranking, the automatic grid selected turn +10 and tilt −60, one stop, window 75.823–78.312 mm. Its forward upness was 0.853 versus 0.664 at the owner orientation. The caller can supply separate face centres and normals from the job to rank the actual lower face. This archive carries no face frames in its NPZ, so the shared-forward comparison is a proxy. The archive rejoin and 63-angle evaluation took 68.9 wall / 68.5 CPU s at 26% other load. Three synthetic tests cover glue-loop rejoin, ranking and exact rotated paint readback.
