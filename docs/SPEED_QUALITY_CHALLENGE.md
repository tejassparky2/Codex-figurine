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
  4. total seconds in `times.tsv` (lower is better).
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
