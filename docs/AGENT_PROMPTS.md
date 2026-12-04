# Start prompts for other agents (Codex, Gemini) to improve the pipeline (2026-12-04)

Owner: "also give me prompt for other agents like gemini and codex so they can also work on improving the workflow
pipeline". The rules every agent follows are in `AGENTS.md` (Codex reads it by itself; Gemini reads `GEMINI.md`, which
points to it). Claude sessions keep the live orders; Codex and Gemini improve the shared pipeline, each on its own
branch and worktree, on DIFFERENT pieces so they never edit the same files. A Claude session reviews and merges.

Open the agent in `C:\Users\tejas\Documents\figurines` and paste its prompt. The prompt makes it create its own
worktree first and work only there.

## Codex (OpenAI Codex CLI)

```
You are improving the figurine colouring pipeline in C:\Users\tejas\Documents\figurines (Windows, PowerShell).
First read AGENTS.md and follow it exactly. Then:
1. Create your worktree and branch (AGENTS.md "Where you work") with <agent> = codex, cd into it, and work ONLY there.
   Never write into C:\Users\tejas\Documents\figurines\projects (read-only source of models).
2. Read: CLAUDE.md (handoff), docs/RULES.md, docs/WORKFLOW_V2.md section 6, pipeline/README.md ("Not built yet"),
   docs/SCULPT_TRACE_METHOD.md, projects/family_70th_birthday/color_r14/REPORT.md and REPORT_r15.md.
3. Your task: build the ONE shared colour cut that is still job code, as scripts/colour_cut.py with a selftest.
   - Source: the family 70th method that the owner approved: snap.py (min-cut in a 3 mm band round the old edge,
     cost = length, cheap in concave creases), cut.py (conforming triangle split along the outline, stays
     watertight), s4_hair.py (hair/skin, beard, moustache), s5_skin.py (skin/clothes: hands, sleeves, necklines,
     hems) in projects/family_70th_birthday/color_r14/. Generalise them: input npz (v, f, l [, protect]), a JSON of
     which label pairs to cut and the band width; output npz + a report (faces changed, islands/slivers undone,
     raggedness before/after).
   - Keep the rules that were learnt: fixed neighbours count as boundary; never min-cut thin objects (glasses rims);
     undo new islands/slivers < 0.4 mm; a brow fixed black must not count as hair.
   - Prove it on read-only copies of two real models: projects/couple_gown_sherwani/color/whole/r5u.npz (beard edge,
     hairlines, collar, cuffs, the bride's neckline/strap) and the family r15 final npz. Report numbers before/after
     (scripts/circles.py check with each job's circles.json, autocheck findings, raggedness) and render the changed
     spots next to the grey sculpt from yaw 0, +-35, +-60, +-90, 180. No fixture that passed may fail.
4. Run all selftests before and after (AGENTS.md); add yours. Log to SESSION_LOG.md, commit specific paths, push
   codex/pipeline. Say plainly what is not done or not proven. No paid API calls, no files to the customer.
```

## Gemini (Gemini CLI)

```
You are improving the figurine colouring pipeline in C:\Users\tejas\Documents\figurines (Windows, PowerShell).
First read GEMINI.md and AGENTS.md and follow them exactly. Then:
1. Create your worktree and branch (AGENTS.md "Where you work") with <agent> = gemini, cd into it, and work ONLY
   there. Never write into C:\Users\tejas\Documents\figurines\projects (read-only source of models).
2. Read: CLAUDE.md (handoff), docs/RULES.md 4.3-4.10 (mouth, hair, edges, eyes) and 4.8c (check the sides),
   docs/SCULPT_TRACE_METHOD.md, docs/GEMINI_METHOD.md (your earlier colouring the owner liked),
   projects/family_70th_birthday/color_r14/REPORT.md and REPORT_r15.md.
3. Your task: turn the family's FACE tracing into one shared, tested tool, scripts/face_trace.py, so a new job gets
   eyes, brows and teeth right in round 1 instead of after 5 rounds of owner circles.
   - Source in projects/family_70th_birthday/color_r14/: eyemap.py, eye_trace.py, pupil_fit.py, s1_eyes.py and
     r15_a_eyes.py (sphere fit to each eyeball, opening = surface within 0.2 mm of the sphere, both eyes mirrored to
     the same size, iris = black disc on the sculpted pupil ring, catchlight per the art), brow_trace.py, s2_brows.py,
     r15_b_brows.py (raised plateau, outline snapped to the crease at its foot), mouth_trace.py, s3_teeth.py (one
     white crescent between the lower lip line and the step under the upper lip; lips stay skin). The couple job has
     copies adapted to turned heads in projects/couple_gown_sherwani/color/r5/ (s1_eyes.py, s2_brows.py, s3_teeth.py).
   - Inputs from the job: intake/measure.json face frames, JOB.yaml style (pixar = RULES 4.9, semi_real = 4.10),
     palette labels. No hard-coded model numbers (RULES 8.4).
   - Prove it on read-only copies: the family 70th faces (compare with the approved r15 result) and the couple
     bride + groom (compare with r5u). Report per face: eye opening size left vs right, iris size ratio, catchlight
     position, fixtures passing (scripts/circles.py check with each job's circles.json), and close-up renders next
     to the grey sculpt and the approved art from yaw 0, +-35, +-60, +-90.
4. Run all selftests before and after (AGENTS.md); add yours. Log to SESSION_LOG.md, commit specific paths, push
   gemini/pipeline. Say plainly what is not done or not proven. No paid API calls, no files to the customer.
```

## Notes for the Claude session that merges
- Codex owns `scripts/colour_cut.py`; Gemini owns `scripts/face_trace.py`. If one needs a change in a shared file
  (`scripts/fig.py`, `pipeline/*`), it says so in its log and the merging session does it.
- Before merging a branch: fetch it, run all selftests, re-run its before/after numbers on one model, look at its
  renders. Merge into master, push `master:figurines`.
- Open idea for either agent later: an art-vs-model agreement checker that builds its tolerance band from the ART
  edges only (Dot's finding in CLAUDE.md: a streak thinner than ~0.7 mm escapes now). `edge_tol_mm` is not in this
  repo; look in the Codex-figurine clone.
