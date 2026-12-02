---
name: push-everything-to-github
description: "Owner 2026-12-02: push EVERYTHING (methods, successes, failures, findings) to GitHub after every step, always to tejassparky2/Codex-figurine; this repo pushes master to its branch `figurines`"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-02T17:55:23.694Z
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
- **Codex-figurine is PUBLIC** (checked 2026-12-02; the owner chose it anyway). Before every push: no keys/.env, no
  customer photos or client inputs, no files over 100 MB.
- Owner, same night: "I will make private but i want all stored so other team users other session can know and not
  do what you already did". The job DATA is about 44 GB (npz 15, 3mf 9.8, obj 5.8, glb 5.6, png 2.4 GB): far too big
  for a git repo. So `scripts/data_manifest.py` writes `docs/DATA_MANIFEST.md/.tsv` (every local file, per-job
  summary, every Tripo GLB by name). Re-run it and push whenever new data lands. Push photos, renders or json only
  after the repo is private: `curl -s -o /dev/null -w '%{http_code}' https://github.com/tejassparky2/Codex-figurine`
  returns 404 when it is private, 200 while public.
- Still stage specific paths only, never `git add -A` ([[figurines-stage-specific-paths]], [[shared-session-log]]).
