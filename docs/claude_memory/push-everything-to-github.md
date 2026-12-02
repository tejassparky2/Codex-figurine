---
name: push-everything-to-github
description: "Owner 2026-12-02/03: after every step push EVERYTHING useful (code, what worked, findings, fixes, rules, gates, pipelines, chat decisions) so another account can continue to tejassparky2/Codex-figurine, branch `figurines`; never models, Tripo files, textures, meshes, renders or photos"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-02T18:10:40.459Z
---

Owner, 2026-12-02: "always push everything every method every worked every success every failure every findings to
github for you and new session both so all will be updated and other people or session can work". Asked which repo:
"Always use Codex-figurine repo for everything".

**Why:** other sessions, cloud sessions and other people work from GitHub. A local-only commit (this repo had no
remote) or a gitignored job folder is invisible to them.

**How to apply:**
- `C:\Users\tejas\Documents\figurines`: remote `origin` = https://github.com/tejassparky2/Codex-figurine.git; local
  `master` pushes to the branch **`figurines`** (`git push origin master:figurines`). Its history is unrelated to
  Codex-figurine `main`; never merge or force-push it there.
- After every commit: push. The log entry must hold what worked AND what failed, with numbers.
- Job code and notes under `projects/` are tracked since 2026-12-02 (`*.py`, `*.md`, `*.sh`, `*.txt`); meshes,
  renders, photos, 3MF and json stay local. A tool that is only in the scratchpad is not pushed: copy it into the job
  folder first.
- Memory files are mirrored to `docs/claude_memory/` so sessions on other machines can read them; copy after editing.
- `C:\Users\tejas\Documents\Codex-figurine`: push committed branches too (e.g. `neon/experiment-01-gate` had 7
  unpushed commits). Never commit another session's uncommitted changes there.
- **Codex-figurine is PUBLIC** (checked 2026-12-02; the owner said public is fine). Before every push: no keys/.env, no
  customer photos or client inputs, no files over 100 MB.
- **Push only USEFUL things** (owner, same night, after a data upload had started: "I don't want you to push all
  useless things like models tripo textures etc, i want you to push useful things: scripts, findings, improvements,
  rules, fixes, gates, pipelines, not models"). So: scripts, job notes and READMEs, SESSION_LOG, docs, gate and
  check reports (`.txt`), memory, skills. NEVER: GLB/OBJ/STL/3MF, npz/npy, textures, renders, photos, G-code,
  Blender files, json data dumps. The 44 GB upload (`push_data.py`) was stopped and removed.
- `scripts/data_manifest.py` writes `docs/DATA_MANIFEST.md`: a short per-job summary of what exists on the owner's PC
  and every Tripo GLB by name, so nobody pays for a model twice. That list is useful; the files themselves stay local.
- **Owner, 2026-12-03:** "Always push everything to github if this account hit limit i will continue with other
  account. Save as rules everything means code works finds fix chats not models". So the GitHub branch must be
  enough for a NEW account to continue mid-task: push after every step, not only at the end of a job.
  - "chats" = the owner's requests and decisions, in their words, in `docs/OWNER_REQUESTS.md` (date, request,
    decision, where the work is). Raw chat transcripts stay local: they hold the owner's email and customer names,
    and the repo is public.
  - Open work and scheduled wake-ups go in SESSION_LOG so the next account sees them.
- Still stage specific paths only, never `git add -A` ([[figurines-stage-specific-paths]], [[shared-session-log]]).
