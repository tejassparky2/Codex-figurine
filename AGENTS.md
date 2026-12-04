# Rules for any coding agent in this folder (Codex, Gemini, Claude, others)

Codex reads this file automatically; Gemini CLI reads `GEMINI.md`, which points here. Owner's start prompts:
`docs/AGENT_PROMPTS.md`.

Project: photo -> Pixar/semi-real render -> Tripo 3D model -> multi-colour paint_color 3MF for a Snapmaker U1
(4 toolheads). Full context: `CLAUDE.md` (handoff and order status), `docs/RULES.md` (owner rules, they win),
`docs/WORKFLOW_V2.md`, `pipeline/README.md`, `docs/SCULPT_TRACE_METHOD.md`, the last entries of `SESSION_LOG.md`.

## Where you work
- Several agents share this PC. **Do not edit in `C:\Users\tejas\Documents\figurines` itself** (a Claude session
  works there on live orders). Make your own git worktree and branch:
  `git -C C:\Users\tejas\Documents\figurines worktree add C:\Users\tejas\Documents\figurines-<agent> -b <agent>/pipeline origin/figurines`
  (`<agent>` = `codex` or `gemini`). Start each session with `git fetch origin; git merge origin/figurines`.
- Models, meshes and renders are NOT in git; they are only in the main folder's `projects/` (list:
  `docs/DATA_MANIFEST.md`). **Read them from there by absolute path; never write, move or delete anything there.**
  Write your outputs inside your worktree (`projects/` is gitignored there too).
- Python: `C:\Users\tejas\.venvs\e3d\Scripts\python.exe` (the venv every tool runs in). GPU: RTX 3050 4 GB.
  Headless slicer check: `"C:\Program Files\Snapmaker_Orca\snapmaker-orca.exe" --slice 0 --outputdir OUT file.3mf`.

## What you may change
- `scripts/`, `pipeline/`, the selftests, `docs/`. Shared tools take model numbers from the job's JSON files, never
  hard-coded (RULES 8.4). Keep the no-`trimesh` rule (only `verify_3mf.py` uses it).
- Run the selftests before and after every change and report the counts:
  `selftest.py selftest_p2.py selftest_gate.py selftest_pipeline.py selftest_build.py selftest_consolidate.py selftest_fragile.py`.
  A change that lowers a count or breaks a gate does not go in.
- Prove an improvement on a REAL job model (read-only copy) with numbers before/after (leak_score, autocheck
  findings, fixtures passing, gate result), and render it next to the grey sculpt.

## Never
- Paid calls (Tripo, Meshy, fal, any API that spends credits) or anything needing `.env` keys.
- Touch live orders, send files to the owner, or change print files the owner already has.
- `git add -A` / `git add .`; stage specific paths. Never commit models, meshes, renders, photos, G-code, keys,
  customer names (the repo is PUBLIC: https://github.com/tejassparky2/Codex-figurine).
- Delete or rewrite other agents' work, or force-push.

## When you finish a step
- Append to `SESSION_LOG.md` (in your worktree): what you did, numbers, what FAILED, what is next; name yourself.
- Commit specific paths, push your branch: `git push origin <agent>/pipeline`. A Claude session reviews and merges
  it into `figurines`. Write in the commit what was tested and how.
