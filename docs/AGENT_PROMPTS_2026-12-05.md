# Next experiment prompts for Codex and Gemini (2026-12-05)

> **Superseded 2026-12-05 ~07:45 by `docs/SPEED_QUALITY_CHALLENGE.md`** (same items, now as lanes of a 3-team challenge).

The owner pastes these into Codex and into Antigravity (Gemini). They were picked so that they do not touch what is
running on master today: the couple r6 fix (`projects/couple_gown_sherwani/color_r6/`, `models/parts_r6/`) and the
F1 speed trial (`projects/couple_gown_sherwani/f1/`, `scripts/f1/`, `docs/F1.md`).

---

## Prompt for Codex (worktree `C:\Users\tejas\Documents\figurines-codex`, branch `codex/pipeline`)

```
Round 2 of your experiments. Your replay benchmark and the guarded speck cleanup were merged into master
(merge 28c1262). Thank you: keep the same method (hypothesis, replay on early models, numbers, failures logged).

Start:
- git fetch origin; git merge origin/figurines (master has moved: Gemini's face_trace.py, Printproof, F1 notes).
- Read CLAUDE.md, docs/RULES.md, docs/SCULPT_TRACE_METHOD.md, your docs/experiments/codex.md.
- Work only in your worktree, on codex/pipeline.

Do NOT touch: projects/couple_gown_sherwani/color_r6/, models/parts_r6/, f1/, scripts/f1/, docs/F1.md (another
session is working there). No Tripo or other paid calls. Never commit models, meshes, npz/npy, renders, photos or
G-code: the repo is public.

Experiments, in this order:

1. Degenerate triangles after welding (the top gate failure right now).
   The couple r6 gate failed on print_gate: 2 (bride) and 90 (groom) degenerate triangles, but only after the
   slicer-style vertex weld. Our colour cuts make slivers that collapse when Orca welds near-duplicate vertices.
   Build a shared post-pass `scripts/weld_safe.py`:
   - input: a label npz (v f l + extra per-face arrays); output: the same npz format;
   - weld vertices the way print_gate does, then find the faces that become degenerate;
   - fix them by an edge collapse or flip that keeps every face label and keeps the mesh watertight;
   - report the moved area per label (it must be ~0).
   Test it on your early couple replay and on the family archive, plus a selftest fixture built to fail.
   Pass: 0 degenerates after the weld, 0 open edges, readback equal, fixtures not worse, objects.json not worse.

2. The art-agreement checker blind spot (found by Dot, never fixed).
   A checker that compares the art with the model ignores mismatches within 0.35 mm of ANY colour edge, including
   edges made by the bad paint itself. So a wrong streak thinner than ~0.7 mm always passes.
   - Find it: grep -rn edge_tol_mm in this repo and in the Codex-figurine clone.
   - Fix: build the tolerance band from the TARGET (art or designed) edges only.
   - Add a fixture: the family boy's blue streak behind the glasses. The clean version must pass, the streaked one
     must fail.
   - Re-score every job in your replay and list the new failures it finds: they are real leaks we missed.

3. Shared crease cut (your Experiment 3 gave 15 -> 17/43 on the couple).
   CLAUDE.md says "the one shared colour cut is not built"; every job still has its own crease-cut code. Make
   your narrow crease cut a shared tool with a protect mask (eyes, teeth, lashes, designed features). Measure it on
   all 4 replay jobs: fixtures, autocheck count, wiggle, leak_score. Keep it only if no scored circle flips to fail.

For every experiment:
- run all selftests before and after, with counts;
- 4-side close-ups (yaw 0, +-35, +-60, +-90, 180) of every changed area, next to the grey sculpt;
- a log entry in docs/experiments/codex.md with numbers, including what failed;
- update "Proposal for review" at the top with what should be merged and why.
Commit specific paths only (never git add -A); push codex/pipeline.
```

---

## Prompt for Gemini / Antigravity (worktree `C:\Users\tejas\Documents\figurines-gemini`, branch `gemini/pipeline`)

```
Round 2 of your experiments. Your face_trace.py (automatic heads, eyes, teeth) and face_bench.py were merged into
master (merge 2540bad). We re-ran it: white tee 3/3, the same as your result. It only works with --rgb
face_rgb.npy (without it the eye sockets came out skin). The brow stage was judged not good enough yet.

Start:
- git fetch origin; git merge origin/figurines.
- Read CLAUDE.md, docs/RULES.md (4.x face rules, 4.9 Pixar eyes), docs/SCULPT_TRACE_METHOD.md,
  your docs/experiments/gemini.md.
- Work only in your worktree, on gemini/pipeline.

Do NOT touch: projects/couple_gown_sherwani/color_r6/, models/parts_r6/, f1/, scripts/f1/, docs/F1.md (another
session is working there). No Tripo or other paid calls. Never commit models, meshes, npz/npy, renders, photos or
G-code: the repo is public.

Experiments, in this order:

1. Make --rgb impossible to forget.
   face_trace.py must find or build face_rgb.npy itself (from the job's GLB texture or the npz), or stop with a
   clear error. Selftest: running without --rgb gives either the same result as with it, or a hard error. It must
   never silently produce skin sockets.

2. Beard and moustache (the owner's biggest complaint on the couple groom).
   The art shows a short, trimmed, SOLID beard:
   - a jaw band from the sideburns, joined to the moustache at the mouth corners;
   - it covers the WHOLE chin below the lower lip;
   - smooth outer edge on the cheek, lower lip skin, no stubble dots.
   Earlier rounds failed: skin patches left on the chin sides, a thin goatee sliver, the beard climbing the cheeks
   when lips were found by pinkness. Add a beard stage to face_trace.py:
   - the region comes from the sculpt (the beard is raised clay; your sphere and head frame give the skin baseline);
   - the edge is a smooth designed curve, not texture pixels.
   Test on the EARLY couple groom (your replay), the family dad and grandpa, plus one clean-shaven face, which must
   get no beard. Pass: no undeclared autocheck >= 0.5 mm2 on the face, wiggle <= 0.12 rad/mm, no chin skin island.

3. Hairline at the cheeks and temples (the couple bride and the family hair locks).
   5 of the 7 family face_core fixtures you could not score sit on temple hairlines and glasses arms. Extend the
   trace to the hair-skin boundary on the sides of the face:
   - a smooth curve following the sculpt step between hair and skin;
   - it must not paint the glasses arms;
   - check at yaw +-60 and +-90, where camera-projected designs smear onto grazing faces (that smear caused most
     of the strands in our couple gate).
   Pass: those family fixtures scored and improved, no new strands at the grazing angles.

4. Brows, only if time is left: smooth pads, both sides mirrored in the head frame, measured on all 10 heads.

For every experiment:
- run all 8 selftest suites before and after, with counts;
- face_bench replay on all 4 early jobs (fixtures, objects, islands, wiggle, eye symmetry, autocheck);
- 8-yaw renders of every head next to the grey sculpt and the approved art;
- a log entry in docs/experiments/gemini.md with numbers, including what failed;
- update "PROPOSAL FOR MERGE" at the top.
Commit specific paths only (never git add -A); push gemini/pipeline.
```

---

## Why these

| Prompt | Item | Why now |
|---|---|---|
| Codex | 1 weld-safe | r6 gate FAIL: 2 + 90 degenerates; a shared fix stops it recurring on every job |
| Codex | 2 checker blind spot | thin streaks pass our art check |
| Codex | 3 shared crease cut | still job code; Codex's narrow cut already improved 15 -> 17/43 |
| Gemini | 1 `--rgb` | the merged tool fails silently without it |
| Gemini | 2 beard | the owner refused 3 rounds of the groom's beard |
| Gemini | 3 hairline | grazing-angle strands are most of the couple gate leaks; the family hairline fixtures are unscored |
| Gemini | 4 brows | the weakest stage of face_trace |
