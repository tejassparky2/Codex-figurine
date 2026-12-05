# Speed + quality challenge: Claude, Codex, Gemini (started 2026-12-05)

Owner, 2026-12-05: "Yeah let's experiment with you codex gemini all and figure out best and efftive way speed and
quality together". This supersedes `docs/AGENT_PROMPTS_2026-12-05.md`: its items are folded into the lanes below.

## The goal

From a coloured-texture mesh to a gated print file in **10 minutes or less** with:
- **no hand step**;
- **at least the quality of the owner-approved rounds**;
- **0 undeclared leaks**;
- **gate PASS**.

Quality is then confirmed by the owner in 1 round, not 5.

**Quality first, then speed** (owner, 2026-12-05: "Well quality perfection first then speed don't kill quality for
speed both important but quality first"):
- A speed change is kept only if every quality number stays equal or better on every job: fixtures (none lost),
  undeclared leaks, unprotected islands, print subgates, and the close-ups from all sides.
- Never trade a fixture, a leak or a visible edge for seconds. When a time target and a quality target conflict, miss
  the time target and say so.
- Work order in every round: quality items first, speed items after.

## Where we start (couple, measured 2026-12-05, F1 trial)

| Run | Fixtures (of 43) | Undeclared leaks >= 0.5 mm2 | Gate | Time, colour to gate |
|---|---|---|---|---|
| r5u (last round the owner saw, hours of hand work) | 28 | - | PASS | hours |
| d800 mesh, r5u colours carried over (`f1/xfer_d800`) | 32 | - | - | 1-2 min after the transfer |
| **Fully automatic fast pass on the b1 mesh** (`f1/fastlk_b1`) | **16** | **13** (bride 2 strands; groom 7 islands + 4 strands) | FAIL | **3.6 min** |

Fast-pass times in seconds:

| Step | Seconds |
|---|---|
| segment | 1.4 |
| label | 3.1 |
| beard | 2.5 |
| eyes | 2.4 |
| locks | 1.7 |
| whole_model | 10.3 |
| finalize | 2.3 |
| **cleanup** | **50.1** |
| soles + parts + scale | 17 |
| export | 5.1 |
| **gate** | **106** |
| verify | 9.9 |

The speed is already there. **The race is quality inside the fast pass**: from 16 to at least 32 of 43, and from 13
leaks to 0, while staying near 4 minutes.

What the fast pass still gets wrong, by fixture:

| Area | Fixtures |
|---|---|
| Face: brow ends | r5.G1 |
| Face: ear and hair border | r5.G4 |
| Face: skin dots in the beard, neck skin below the beard | r5.G5, r5.G6 neck |
| Face: temple skin tongue | r5.B2 |
| Face: earring smear | r5.B1 |
| Body: fingers purple | r5.G9 |
| Body: bangles skin | r5.B5 |
| Leaks | 13 strands and islands (the cleanup stage) |

## Shared rules (every team)

- **The benchmark**
  - Runner: `projects/couple_gown_sherwani/f1/run_fast.sh ARM TAG`. The arms (mesh inputs) live only on this PC in
    `C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\f1\arms\` (b1 = Bambu simplify, d800 etc.).
    Read them from there; never commit them.
  - Each team copies the runner into its worktree as `run_fast_<team>.sh` and swaps ONLY its own stage. Everything
    else stays identical, so the results are comparable and the stages can be combined.
- **Scoring, in this order**
  1. gate PASS (`fig.py gate --slice`);
  2. fixtures passed of 43 (`circles.py check`);
  3. undeclared autocheck leaks (lower is better);
  4. total seconds in `times.tsv` (lower is better; only compared between runs with equal or better 1-3).
- **Holdout.** The 43 fixtures are a TEST, never an input.
  - No coordinate from `circles.json` may appear in colouring code.
  - Model-specific code is allowed (owner 2026-12-04), but it goes in a job config file and is reported as such.
  - Every winner is re-run on the other replay jobs (family 70th now; white tee and teal bust only after their models
    are restored: their npz/GLB files were deleted in the 2026-12-05 disk clean-up, see SESSION_LOG) with Codex's
    `scripts/replay_colouring.py`, so a method that only fits the couple is caught.
- **Compute and fair timing.** One PC runs every team, plus the couple r6 worker, so wall-clock seconds are inflated
  by whoever else is busy. Owner, 2026-12-05: "how we gonna know the real compare between before and after speed when
  all sharing". Three layers:
  1. **Quality numbers do not depend on load.** Fixtures, leaks and the gate verdict are the same on a busy or an idle
     PC, so the teams can compare quality while sharing.
  2. **While sharing, compare `cpu_s`, not wall time.** Wrap every timed stage in `scripts/bench.py`:
     `python scripts/bench.py --name STAGE --tsv times.tsv -- <command>`. It records, per stage:
     - `wall_s`;
     - `cpu_s`: CPU seconds of the command and all its children, which sharing barely changes;
     - `others_pct`: the rest of the machine's CPU load during the run;
     - `gpu_pct`: whole-GPU load.

     A row with `others_pct` above ~20 is not a clean wall time. Caveats on `cpu_s`:
     - GPU work is not in `cpu_s`. Report GPU stages by wall time from the idle run (layer 3).
     - A method that uses more cores shows more `cpu_s` but less wall time. Report both.
  3. **The final before/after is timed alone.** Claude stops the other agents, then runs each finalist with
     `bench.py --lock` (a machine-wide lock: one timed run at a time). That is the old chain, the r5u-style
     method, and the winners, each 3 times; the median counts. Only these numbers go to the owner as "speed".
  - Start heavy steps with `scripts/f1/waitfor.py --ram 3` (and `--orca` before slicing), so runs do not crash
    each other for memory.
- **Checking.** 8-yaw close-ups of every changed area (yaw 0, +-35, +-60, +-90, 180) next to the grey sculpt and the
  approved art. Selftests before and after, with counts.
- **Repo and cost**
  - The repo is public: never commit meshes, npz/npy, renders, photos, G-code or keys.
  - Commit specific paths only (never `git add -A`).
  - No Tripo or other paid calls.
- **Logs.** Every run is logged in your `docs/experiments/<team>.md` with the 4 score numbers, including what failed.

## Lanes (no two teams edit the same stage)

| Team | Stage it owns | Fixtures it should win | Also |
|---|---|---|---|
| **Claude (F1)** | mesh density (Bambu simplify arms), the runner, speed (GPU/Numba), body parts | G9 fingers, B5 bangles, B1 earring | combines the winners, re-times them, runs the holdout |
| **Codex** | `cleanup` (50 s, leaves 13 leaks) and the colour-boundary cuts; weld-safe output | the 13 leaks -> 0; no degenerates after the weld | fix the scoring blind spot first (below), so every team is scored honestly |
| **Gemini** | the face: `eyes`, `beard`, `beard2d`, brows and hairline, using `face_trace.py` | G1 brow, G4 ear/hair, G5 + G6 beard/neck, B2 temple | `face_trace.py` must not need `--rgb` by hand |

Combining: once two lanes each beat the baseline on their own, Claude runs them together. The combined pipeline must
score at least as well as each one alone.

## Prompt for Codex (worktree `C:\Users\tejas\Documents\figurines-codex`, branch `codex/pipeline`)

```
New round: a speed + quality challenge between you, Claude and Gemini. The owner wants the best way to get a
figurine colour that is both fast and good. Read docs/SPEED_QUALITY_CHALLENGE.md first: it has the goal, the
baseline, the shared rules, the scoring, and your lane.

Start:
- git fetch origin; git merge origin/figurines.
- Read CLAUDE.md, docs/RULES.md, docs/F1.md, docs/SPEED_QUALITY_CHALLENGE.md, your docs/experiments/codex.md.
- Benchmark: projects/couple_gown_sherwani/f1/run_fast.sh. Arms (meshes) only on this PC:
  C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\f1\arms\ (start with b1). Read, never commit.
- Work only in your worktree, on codex/pipeline.

Your lane: the cleanup stage and the colour boundaries. The automatic fast pass takes 3.6 min and leaves 13 leaks
(bride 2 strands; groom 7 islands + 4 strands) after scripts/colour_cleanup.py (50 s).

0. First, fix the scoring blind spot, so every team is scored honestly (Dot's finding).
   - A checker that compares the art with the model ignores mismatches within 0.35 mm of ANY colour edge, including
     edges made by the bad paint itself. So a wrong streak thinner than ~0.7 mm always passes.
   - Find it: grep -rn edge_tol_mm here and in the Codex-figurine clone.
   - Fix: build the tolerance band from the TARGET edges only.
   - Add the family boy's blue streak behind the glasses as a fixture: the clean version passes, the streaked one
     fails.

1. Leaks to 0, in seconds.
   - Replace or extend the cleanup stage so the fast pass ends with 0 undeclared autocheck leaks >= 0.5 mm2.
   - It must not flip any passing fixture and must not erase designed small features. Your matching-rim guard kept
     the watch hand: keep that idea.
   - Target: cleanup <= 15 s (it is 50 s now). Use scripts/speed.py (CuPy, Numba, crop/splice) where it helps.

2. Weld-safe output.
   - The r6 gate failed on 2 + 90 triangles that become degenerate after the slicer-style vertex weld; our colour
     cuts make slivers.
   - Build scripts/weld_safe.py (npz in, npz out): weld the way print_gate does, then fix the collapsing faces by an
     edge collapse or flip that keeps every face label and keeps the mesh watertight.
   - Report the moved area per label (it must be ~0).
   - Add it to the runner after cleanup.

3. Ragged boundaries (only after 1 and 2).
   - Your narrow crease cut gave 15 -> 17/43.
   - Try it as a shared boundary smoother after cleanup. Measure the wiggle on G4 and the other clean_boundary
     fixtures, but do not take the face stage (Gemini's lane).

Report each run in docs/experiments/codex.md with the 4 scores (gate, fixtures/43, leaks, seconds) and what failed.
Time every stage with scripts/bench.py and report cpu_s, wall_s and others_pct (the PC is shared, so wall time alone
is not comparable). Then:
- re-run your best version on the replay jobs (scripts/replay_colouring.py);
- update "Proposal for review" with what to merge;
- commit specific paths only; push codex/pipeline.
```

## Prompt for Gemini / Antigravity (worktree `C:\Users\tejas\Documents\figurines-gemini`, branch `gemini/pipeline`)

```
New round: a speed + quality challenge between you, Claude and Codex. The owner wants the best way to get a
figurine colour that is both fast and good. Read docs/SPEED_QUALITY_CHALLENGE.md first: it has the goal, the
baseline, the shared rules, the scoring, and your lane.

Your face_trace.py and face_bench.py are merged into master. We re-ran face_trace on the white tee: 3/3, the same as
yours, but only with --rgb face_rgb.npy (without it the eye sockets came out skin).

Start:
- git fetch origin; git merge origin/figurines.
- Read CLAUDE.md, docs/RULES.md (4.x face rules, 4.9 Pixar eyes), docs/SCULPT_TRACE_METHOD.md, docs/F1.md,
  docs/SPEED_QUALITY_CHALLENGE.md, your docs/experiments/gemini.md.
- Benchmark: projects/couple_gown_sherwani/f1/run_fast.sh. Arms (meshes) only on this PC:
  C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\f1\arms\ (start with b1). Read, never commit.
- Work only in your worktree, on gemini/pipeline.

Your lane: the face stage of the automatic fast pass. Today the runner uses eyes_pixar.py, beard.py and beard2d.py
(about 6 s together). The fast pass fails these face fixtures:
- r5.G1: the brow inner end is 42 % black; the art wants a full black brow.
- r5.G4: the ear/hair border is ragged (wiggle 2.36 rad/mm).
- r5.G5: a skin dot inside the beard below the ear.
- r5.G6 neck: skin neck between the beard and the collar; the art has the beard down to the collar.
- r5.B2: a jagged skin tongue at the bride's left temple.

0. Make --rgb impossible to forget.
   face_trace.py must find or build the colour samples itself (from the npz or the GLB texture), or stop with a clear
   error. It must never silently produce skin sockets. Add a selftest for it.

1. Swap the face stage for face_trace.py in your copy of the runner (run_fast_gemini.sh). Keep every other stage the
   same. Score it.

2. Beard and moustache (the owner refused 3 rounds of the groom's beard). The art shows a short, trimmed, SOLID
   beard:
   - a jaw band from the sideburns, joined to the moustache at the mouth corners;
   - it covers the WHOLE chin below the lower lip and goes down to the collar;
   - smooth outer edge on the cheek, lower lip skin, no stubble dots.
   Earlier rounds failed: skin patches left on the chin sides, a thin goatee sliver, the beard climbing the cheeks
   when lips were found by pinkness. Take the region from the sculpt (the raised clay; your sphere and head frame
   give the skin baseline) and make the edge a smooth designed curve, not texture pixels. A clean-shaven face must
   get no beard.

3. Hairline at the temples, cheeks and ears (G4, B2).
   A smooth curve along the sculpt step between hair and skin. It must not paint the glasses arms. Check at yaw +-60
   and +-90, where camera-projected designs smear onto grazing faces (that smear caused most of the strands in our
   couple gate).

4. Brows (G1): full black to the sculpted end, both sides mirrored in the head frame.

The face stage must stay under ~15 s on the couple. Report each run in docs/experiments/gemini.md with the 4 scores
(gate, fixtures/43, leaks, seconds) and what failed.
Time every stage with scripts/bench.py and report cpu_s, wall_s and others_pct (the PC is shared, so wall time alone
is not comparable). Then:
- re-run your best version with face_bench.py on all 4 early jobs (the family dad and grandpa have beards and
  glasses);
- update "PROPOSAL FOR MERGE";
- commit specific paths only; push gemini/pipeline.
```

## Codex round 3 (2026-12-05, after Codex round 2)

Round 2 result (docs/experiments/codex.md in `codex/pipeline`, commits 4ead906, ef527ef, ae896f7):
- `weld_safe.py`: early family 2 -> 0 post-weld degenerates, paint kept exactly; late family r15 withheld (3,678 -> 692).
- Target-only tolerance: the boy's glasses streak 0.0000 -> 0.7792 mm2 (now fails as it should).
- Protected crease cut 0.40 mm: couple 15 -> 17/43, autocheck 3,154 -> 2,959 over four jobs, 0 regressions; bride
  print subgate still FAIL (3 enclosed islands >= 15 mm2), groom +2 small islands.
- Not done: the branch never merged the challenge (2d39023, F1 3ed1faf, restore 9420054), so nothing ran in the F1
  fast runner, no bench.py times, and lane task 1 (leaks to 0 in seconds) was not started.

```
Codex round 3. Your round 2 was good: weld_safe.py, target-only tolerance (the boy's streak now fails) and the
0.40 mm protected crease cut (couple 15 -> 17/43, 0 regressions). Now put them into the fast pass and make it clean
and fast.

Start:
- git fetch origin; git merge origin/figurines. You are behind: the challenge (docs/SPEED_QUALITY_CHALLENGE.md),
  F1 results (docs/F1.md) and the white tee + teal restore (9420054) are not in your branch yet.
- Read docs/SPEED_QUALITY_CHALLENGE.md (shared rules, scoring, your lane), docs/F1.md (Results + Recommendation),
  your docs/experiments/codex.md.
- Work only in C:\Users\tejas\Documents\figurines-codex on codex/pipeline.
- Memory: this PC crashed twice today with all teams running (commit memory nearly full). Start every heavy step with
  scripts/f1/waitfor.py --ram 3 (and --orca before slicing). One heavy run of yours at a time.

1. Run in the shared benchmark, timed.
   - Copy projects/couple_gown_sherwani/f1/run_fast.sh to run_fast_codex.sh in your worktree. Arms (meshes) only on
     this PC: C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\f1\arms\. Use b0 (Bambu level 0,
     0.95 M) and d800 (0.81 M): F1 recommends these densities. Read them, never commit them.
   - Swap in ONLY your stages: crease_cut.py (0.40 mm, protect mask) and weld_safe.py after cleanup. Leave the face
     stage as it is (Gemini's lane).
   - Wrap every stage in scripts/bench.py (--tsv times.tsv); report cpu_s, wall_s and others_pct.
   - Baseline to beat (F1, fast_b0): 14/43, leaks 2 / 1, bride print_gate FAIL on 4 micro-edge triangles after the
     weld, groom part 1,037,746 triangles (over 1 M = slicer simplify prompt), cleanup cpu 322 s.

2. Leaks to 0, in seconds (lane task 1, not started yet).
   - The fast pass must end with 0 undeclared autocheck leaks >= 0.5 mm2 on both parts and no enclosed paint island
     >= 15 mm2 off a crease (the bride print subgate failure).
   - Must not flip any passing fixture and must not erase designed small features (keep the matching-rim guard).
   - Target: cleanup <= 60 s cpu at 0.95 M (it is 322 s; 908 s at 2.4 M). scripts/speed.py has CuPy, Numba,
     crop/splice.

3. Stay under 1 M triangles per part.
   - The chain's contour split + decal_refine doubles the faces (b0: 948,652 -> 1,766,874 whole). Find where the
     extra faces come from and keep each exported part under 1,000,000 triangles without losing labels or fixtures
     (merge coplanar same-label slivers, or refine only where a boundary crosses a face).

4. weld_safe on clusters.
   - Late family r15 was withheld (3,678 -> 692 degenerates, 41 non-manifold). Make the repair handle interacting
     weld groups, or prove it cannot and say what the cut stage must stop producing instead (fix at the source).

5. Replay comparisons after the restore.
   - The white tee and teal inputs were rebuilt (100.000 % paint agreement with the READY files, new sha256), so
     replay_colouring.py --against an old summary refuses (hash mismatch). Add a content check: accept a changed
     input when face labels agree within a tolerance, record old + new hashes in the summary.
   - Then re-run your best version on all replay jobs (couple, family, white tee, teal).

Report each run in docs/experiments/codex.md with the 4 scores (gate, fixtures/43, leaks, seconds incl. cpu_s) and
what failed, plus 8-yaw close-ups (0, +-35, +-60, +-90, 180) next to the grey sculpt for every changed area.
Selftests before and after with counts. Update "Proposal for review". Commit specific paths only (never meshes,
npz/npy, renders); push codex/pipeline.
```

## Gemini round 3 (2026-12-05, after Gemini round 2)

Round 2 result (docs/experiments/gemini.md in `gemini/pipeline`, commit ec382bd; checked by Claude on 2026-12-05:
pushed, `selftest_face_trace` 50/50 re-run here, scores match `projects/exp_r2_final/summary.json`):
- Gemini worked from `docs/AGENT_PROMPTS_2026-12-05.md`, not from this challenge (its branch never merged 2d39023), so
  it did not run in the F1 fast runner and has no bench.py times.
- Real gains, first pass from the RAW early model, no overrides:
  - couple 15 -> 20/43;
  - family 33 -> 44/114;
  - eyes symmetric (area diff 7.3 % couple, 1.4 % family), catchlight on the art's side 8/8 (the F1 run had the groom's
    on the wrong side);
  - brows mirrored, 0.0-0.1 % L/R;
  - the groom beard is found automatically (wiggle 0.087, 0 chin skin islands) and clean-shaven heads stay untouched;
  - `--rgb` cannot be forgotten.
- Regressions, all from the hairline stage (stage 5):
  - autocheck >= 0.5 mm2: couple 14 (beard stage) -> 26, family 99 -> 112;
  - family unprotected islands 100 -> 123 (48.1 mm2).
- Seen on its own head sheets (`projects/exp_r2_final/renders/`):
  - bride: square black blocks and skin notches at both temples (yaw -35, +35, +60); black hair on the right side of
    her neck (yaw 0);
  - mom: a black brow-tail piece floating on the brown hair by her left eye (yaw 0, -35); skin patches in the hair
    lower left and at the shoulders;
  - groom: the beard's top edge is stepped at yaw -35 and -60; black spills onto the neck under the collar at yaw -35;
    `r5.G1` brow inner end fell to 86.5 % black (cr_split).
- Speed: face_trace takes 69.8 s on the couple and 146 s on the family; the budget is about 15 s.
- Production reference: the couple r6 (approved, 43/43, hand-worked over 2 days). Face crops:
  `C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\renders\r6c_face_groom.jpg` and
  `r6c_face_bride.jpg` (grey | before | after). The goal is to get there automatically.

```
Gemini round 3. Your round 2 was a real step: from the raw early model with no overrides, couple 15 -> 20/43 and
family 33 -> 44/114, symmetric eyes with the catchlight on the art's side, mirrored brows, and an automatic beard that
leaves clean-shaven heads alone. We re-ran selftest_face_trace (50/50) and your numbers match. Now make the hairline
stage stop adding leaks, then run it inside the fast pass, timed.

Start:
- git fetch origin; git merge origin/figurines. You are behind: the speed + quality challenge
  (docs/SPEED_QUALITY_CHALLENGE.md, commit 2d39023), F1 results (docs/F1.md) and the white tee + teal restore (9420054)
  are not in your branch. The white tee and teal replay inputs are rebuilt (100 % paint agreement), so
  face_bench.py can use all 4 jobs again.
- Read docs/SPEED_QUALITY_CHALLENGE.md (shared rules, scoring, your lane, and the "Gemini round 3" notes above this
  prompt), docs/F1.md (Results, Recommendation), docs/SCULPT_TRACE_METHOD.md (new rule: where the sculpt has no crease,
  cut a designed line), your docs/experiments/gemini.md.
- Work only in C:\Users\tejas\Documents\figurines-gemini on gemini/pipeline.
- Memory: this PC crashed twice today with all teams running. Start every heavy step with
  scripts/f1/waitfor.py --ram 3. One heavy run of yours at a time.

1. New rule for every stage: no stage may raise autocheck >= 0.5 mm2 or unprotected islands on ANY of the 4 jobs.
   Report a per-stage delta table (eyes, brows, teeth, beard, hairline) for each job. A stage that breaks the rule is
   off by default until it passes.

2. Hairline (stage 5): today it adds +3 leaks on the couple and +13 on the family, and 23 islands on the family.
   Fix what we saw on your own sheets (projects/exp_r2_final/renders):
   - bride: square black blocks and skin notches at both temples (yaw -35, +35, +60); black hair on the right side of
     her neck (yaw 0);
   - mom: a black brow-tail piece left floating on the brown hair by her left eye (yaw 0, -35); skin patches in the
     hair lower left and at the shoulders.
   Square blocks mean a box or a grid cell is being painted: the edge must follow the sculpt step, or be a designed
   smooth curve where there is no step. After every cut, count crumbs and islands against the previous run.

3. Beard: the top edge is stepped at yaw -35 and -60, and black spills onto the neck under the collar at yaw -35.
   The beard stops at the collar line. Compare with the approved round (the 3 face crops above). Bring r5.G1 (brow
   inner end, 86.5 %) back to 100 % without losing r6.B2.

4. Speed, inside the shared fast pass:
   - copy projects/couple_gown_sherwani/f1/run_fast.sh to run_fast_gemini.sh in your worktree (f1/run_gemini.sh is a
     model: it already runs face_trace on eyes and teeth);
   - arms (meshes) only on this PC: C:\Users\tejas\Documents\figurines\projects\couple_gown_sherwani\f1\arms\
     (b0 0.95 M, d800 0.81 M). Read them, never commit them;
   - swap ONLY the face stage for face_trace.py (all 5 stages, or the ones that pass rule 1); leave the other stages
     as they are (Codex has cleanup, weld and the crease cut);
   - target about 15 s for the face stage on the couple (today 69.8 s on 2.4 M faces). Profile first; run per head on a
     crop and splice back (scripts/speed.py has the crop/splice and GPU helpers).
   - time every stage with scripts/bench.py: report cpu_s, wall_s and others_pct.

5. Report each run in docs/experiments/gemini.md with the 4 scores (gate, fixtures/43, leaks, seconds) and what failed,
   with numbers. Then re-run your best version with face_bench.py on all 4 early jobs, update "PROPOSAL FOR MERGE",
   commit specific paths only, push gemini/pipeline. Never commit meshes, renders or npz/npy.
```

## Codex round 4 (2026-12-05, after Codex round 3)

Round 3 result (`codex/pipeline` 6239286; checked by Claude: pushed, `selftest_round3` 9/9 re-run here, times.tsv in
`f1/round3_tuned_b0` shows cleanup 20.0 s wall / 18.6 s cpu, GPU 18 %):
- Lane targets met on b0: cleanup 321.7 -> 18.6 cpu s (identical paint), parts under 1 M (bride 705,540, groom
  951,624), 0 bride post-weld degenerates, both print subgates PASS, 0/0 undeclared leaks with the reviewed profile
  (earring rim + top button declared; raw frozen check 1/1), fixtures 14 -> 15/43, none lost.
- Not done: late family r15 weld withheld (32 nonmanifold edges); d800 lost the cuff check.
- The 28 failing b0 fixtures by lane: face (Gemini) 12; jewellery, hands, watch (Claude) 10; clothes edges (Codex) 6.

```
Codex round 4. Round 3 hit your lane targets: the CUDA cleanup took 18.6 s CPU instead of 321.7 with identical paint
on all 1,766,874 faces, both b0 parts are under 1 M triangles (bride 705,540, groom 951,624), the bride has 0 post-weld
degenerates, both sliced print subgates pass, 0 undeclared leaks with the reviewed profile, and 15/43 with none lost.
We re-ran selftest_round3 (9/9) and your times.tsv matches. Now: finish the weld at the source, then take the
clothes-edge fixtures, still fast.

Start:
- git fetch origin; git merge origin/figurines.
- Read docs/SPEED_QUALITY_CHALLENGE.md (shared rules, lanes, the "Codex round 4" and "Gemini round 3" notes),
  docs/SCULPT_TRACE_METHOD.md (trace to the sculpt; where the sculpt has no crease, cut a designed line; count crumbs
  after every cut), your docs/experiments/codex.md.
- Work only in C:\Users\tejas\Documents\figurines-codex on codex/pipeline. Arm b0 only (d800 lost the cuff and kept a
  30.02 mm2 island).
- Memory: start every heavy step with scripts/f1/waitfor.py --ram 3 (--orca before slicing). One heavy run at a time.

1. Weld at the source. Late family r15: 3,678 -> 338 degenerates, but 32 nonmanifold edges, so weld_safe withheld it.
   Do what you proposed: in the conforming cut, merge corners that land in the same weld cell before triangulating.
   Done = late family r15 with 0 nonmanifold edges, 0 post-weld degenerates, output NOT withheld, exact paint
   readback, no fixture lost on the 4 jobs.

2. Clothes and border edges (your lane: the colour-boundary cuts). These b0 fixtures still fail:
   - r5.S3 groom neck flap (black 0 %);
   - r5.S4 bride L strap (gold 48.3 %);
   - r5.S7 hem toe (black 0.296 mm2);
   - r6.G4 collar under the beard, his L (8.31 mm2 of other colours);
   - r6.G6 jacket below the hands, by the buttons (gold 0.368 mm2);
   - r6.G8 gown hem by the groom's shoe (gold 0.985 mm2).
   Method: the family skin/clothes min-cut on the sculpt creases
   (projects/family_70th_birthday/color_r14/s5_skin.py, snap.py, cut.py; costs = length in mm, cheap in a concave
   crease). The approved couple round (projects/couple_gown_sherwani/color_r6/, REPORT.md) shows how each spot was
   fixed by hand: make it general, with no job coordinates, and the same settings on every job.
   Leave alone: the face fixtures (Gemini: G1, G5, G6, B2, N1, N4, r6.B1/B2/B4/G1/G2/G3) and the jewellery, hands and
   watch fixtures (Claude: G9, B1, B3, B5, N5, N6, S6, r6.B5/B6/G7).

3. Rule for every stage: no stage may raise autocheck >= 0.5 mm2 or unprotected islands on ANY of the 4 jobs, and no
   fixture may be lost. Report a per-stage delta table per job.

4. Declarations: put the reviewed profile (earring rim, top button) in a job file with one reason per entry. Always
   report leaks both raw (frozen check) and reviewed. Never declare a real paint fault.

5. Speed: the whole b0 pass, mesh to gated 3MF, must stay under 10 minutes. Today the gate alone is 182 s wall. Report
   the total and every stage with scripts/bench.py (cpu_s, wall_s, others_pct).

6. Report each run in docs/experiments/codex.md with the 4 scores (gate, fixtures/43, leaks raw/reviewed, seconds) and
   what failed, with numbers. Update "Proposal for review", commit specific paths only, push codex/pipeline. Never
   commit meshes, renders or npz/npy.
```

## Codex round 5 (2026-12-05, after Codex round 4 and the first combine)

Round 4 (`codex/pipeline` 5f51f6a), checked by Claude: f1/round4_garment_b0 16/43 (r6.G6 won by tracing the button
foot), both print subgates PASS, 0/0 reviewed leaks, whole run 347.6 s wall (gate 193.5); late family r15 weld 0/0.

Combine (branch `combine/f1` b425444, runner `f1/run_fast_combo.sh`): origin/figurines + codex 5f51f6a + the Claude
small-parts stage (f1/claude_parts, 14 -> 25/43 alone on fast_b0).
- combo (no mask): 24/43, both print subgates PASS, bride 0 leaks, groom 1; whole run 521.7 s wall under load (gate
  312.7). The crease cut re-cut the watch rim (88 -> 65 %) and the left necklace.
- combo2 (+ `sp_protect.py`, crease cut kept off the small-part faces): **25/43**, won r6.B5 back, none lost, both
  print subgates PASS, bride 0 leaks (145 findings), groom 1 undeclared leak = the bride's gold bangle end wall at
  (8.72, -3.76, 62.45), real geometry; tail 385.5 s wall.
- Not in combo: ROUND_GARMENT (r6.G6), Gemini's face_trace (round 3 pending).

```
Codex round 5. Round 4 checked here: b0 16/43 with none lost, both sliced print subgates PASS, 0/0 reviewed leaks,
347.6 s wall for the whole run, and the late family r15 weld at 0 degenerates / 0 nonmanifold. Good work.

We combined your round 4 with Claude's small-parts stage (hands, watch, necklace, strap edge, bare right arm, bangles,
earring). Branch combine/f1 (b425444) = origin/figurines + codex/pipeline 5f51f6a + the Claude stage. Runner:
projects/couple_gown_sherwani/f1/run_fast_combo.sh (your run_fast_codex.sh + `small_parts` after protect +
`sp_protect` before each crease cut). Result on b0 (run combo2): 25/43, both print subgates PASS, bride 0 leaks,
groom 1 (the bride's gold bangle end wall that sits on the groom part, real geometry: to be declared). Your crease
cut at first re-cut the watch rim (88 -> 65 % gold) and the left necklace (clean -> 2 fragments); sp_protect.py
(faces the small-parts stage changed, grown 0.6 mm, OR-ed with your forehead mask) fixed the necklace. Only the
crease cut reads that mask; the npz `protect` is unchanged, so autocheck still sees those faces.

Owner rule (2026-12-05): quality first, then speed. "Well quality perfection first then speed don't kill quality
for speed both important but quality first". Do items 1-4 (quality) before item 5 (speed). Keep a speed change only
if every quality number stays equal or better on every job: fixtures (none lost), undeclared leaks, unprotected
islands, both print subgates, and the close-ups from all sides. If the time target would cost any quality, miss the
time target and report it with numbers. See docs/SPEED_QUALITY_CHALLENGE.md "Quality first, then speed".

Start:
- git fetch origin; git merge origin/combine/f1 (it already contains origin/figurines and your 5f51f6a).
- From now on work on run_fast_combo.sh, so the scores stack. Read projects/couple_gown_sherwani/f1/claude_parts/
  REPORT.md (what the small-parts stage owns) and docs/SPEED_QUALITY_CHALLENGE.md ("Codex round 5").
- Work only in C:\Users\tejas\Documents\figurines-codex on codex/pipeline. Arm b0.
- Memory: scripts/f1/waitfor.py --ram 3 (--orca before slicing); one heavy run at a time.
- Never edit a runner script while a run of it is going: bash reads the file as it runs, and the edit garbles the
  steps that are still to come (it happened to us today).

1. Turn your round-4 garment pass (ROUND_GARMENT, button foot, r6.G6) on in the combined runner and check that it
   leaves the small-parts faces alone (give it the same sp_protect mask). Done = combo 26/43 with none lost.

2. The clothes fixtures still failing (yours): r5.S3 groom neck flap, r5.S7 hem toe, r6.G4 collar under the beard
   (his L), r6.G8 gown hem by the groom's shoe. r5.S4 (bride L strap) is already won by the small-parts strap edge:
   do not redo it. Same method as before: sculpt creases, designed line where there is no crease, no job coordinates.

3. One "decided faces" contract for every boundary pass after small parts (crease cut, guarded leaks, garment): one
   mask input, documented in docs/WORKFLOW_V2.md or pipeline/README.md, with a selftest that a decided face is never
   relabelled. Keep autocheck honest: the mask never hides a finding.

4. Watch rim r5.S6: 88.3 % gold (needs 95 %) right after the small-parts stage on your compacted mesh, while it
   passed on the uncompacted fast_b0. Find out whether compact_paint coarsens the wrist; if so, fix it in
   compact_paint (for example keep subdivisions near thin raised parts), not by moving the circle.

5. Speed, only after 1-4 and only without losing quality: the gate is the biggest stage (193 s wall in your run,
   313 s in combo under load, of 6-9 min). Make it faster without dropping a check (parallel slices when RAM allows,
   reuse work between autocheck and print_gate). Target: the whole combined run under 6 min, but never at the cost
   of a fixture, a leak, an island or a visible edge. Time every stage with scripts/bench.py.

6. Report in docs/experiments/codex.md with the 4 scores (gate, fixtures/43, leaks raw/reviewed, seconds) per run,
   with numbers and what failed. Update "Proposal for review", commit specific paths only, push codex/pipeline. Never
   commit meshes, renders or npz/npy.
```

## Addendum to Gemini round 3 and Codex round 5 (owner rule, 2026-12-05)

```
Owner rule, added to your current round: quality first, then speed. Do the quality items of your prompt first and
the speed items last. Keep a speed change only if every quality number stays equal or better on every job: fixtures
(none lost), undeclared leaks, unprotected islands, both print subgates, and the close-ups from all sides. If a time
target (Gemini ~15 s face stage, Codex < 6 min run) would cost any quality, miss the time target and report it with
numbers. See docs/SPEED_QUALITY_CHALLENGE.md "Quality first, then speed".
```

## Gemini round 4 and Codex round 6 (2026-12-05 evening)
Why: the owner circled the couple r6 again, "Hairs looks jagged" (projects/couple_gown_sherwani/circles_r7/): all 43
fixtures passed, so the gate never saw it. And new owner rules: every print 0.16 mm; NEVER split a model without
asking (couples and families print as ONE piece, as Tripo made it).
- Gemini round 4: (1) scripts/hair_edge_score.py, a whole-head skin|black edge check (wiggle, notches, slivers) that
  must flag the 8 r7 circles + the groom hairline on color_r6/out, with false flags measured on approved prints; in
  fig.py gate as WARN. (2) face fixtures no lane passes: r5.G1, r5.B2, r5.N1, r5.N4, r6.B1 on b0. (3) face_trace
  polish-only mode for finished 130 mm parts (src, no parent), tested on a COPY of couple r6.
- Codex round 6: (1) three-way combine: Gemini face_trace in run_fast_combo.sh, its protect mask in the decided-face
  mask; target >= 32/43 on b0 and d800, 0 lost, both print subgates PASS. (2) one-piece export for groups: turn x
  tilt scan in fig.py export (from tools/orient_scan.py + rejoin_cut.py), tilt_project --turn; couple check turn 20 +
  tilt -45 = 1 stop, window 82.7-88.6. (3) r5.S3, r5.S7, r6.G4, r6.G8 without new unprotected islands.
- Both: do not touch couple color_r7 / models/parts_r7 (worker running); waitfor.py --ram 3, one heavy job at a time.
- Owner answer to Codex 2026-12-05 ~17:40 (question: temporary split copies to compare with the historical per-part
  gates): see OWNER_REQUESTS.md. Benchmark splits stay in the agent's worktree only; every printable output is ONE piece.
