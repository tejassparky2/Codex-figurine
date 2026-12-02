---
name: codex-figurine-cloud-session
description: "What the claude.ai cloud session \"Repository setup and study\" built in Codex-figurine (gate, agent folders, scoreboard, improvements/, Deepak base, man-with-drink v2 r6-10); 12 commits only on branch ccr-628df561-13xthk"
metadata:
  node_type: memory
  type: project
  originSessionId: 7166c202-1431-4dab-a0f5-0d545907a58d
  modified: 2026-11-25T12:49:53.893Z
---

The cloud session **"Repository setup and study"** (claude.ai/code session_01X1dEVLa8XAVC3W1Euxmbh2, 2026-11-18 to 11-19) worked only in `tejassparky2/Codex-figurine`. Its commits carry that session id in the trailer. It cannot message this PC; read its work from git.

- **Merged into origin/main** (3 commits): `FIGURINE-AGENT-PROMPT.md` + `AGENTS.md` (approval-gate mission prompt), per-agent folders `claude works/` and `codex works/` (`gpt works` was renamed) with neutral `jobs/<job>/` briefs and judges, referee `scoreboard/score.py` + `RULES.md` + `ledger.json`, and the `improvements/` exchange (`index.py` builds INDEX.md; +2 points when another agent confirms).
- **Only on `origin/ccr-628df561-13xthk`** (12 commits, not merged as of 2026-11-25; `git merge-tree` against main is clean):
  - Deepak "Coffee Master" base, built headless in Blender: `claude works/deepak-base/` (dark-chocolate base, espresso machine and coffee sack, pause at 30.4 mm).
  - Man-with-drink v1 round 5 (straight-front hero; orange fills the glass from the bottom).
  - **Man-with-drink v2** (new Tripo, head turn 6.0° vs 12.4°), rounds 6–10: `claude works/man-with-drink-v2/`. It added `coloring/decal_refine.py`, `hairline.py`, `glass_axis.py`, `head_pose.py`, `render_4sides.py` and regression checks round6/round7.
- **Two parallel man-with-drink lines exist.** The cloud v2 (rounds 6–10, on the ccr branch) and the local r4 (`claude works/man-with-drink-r4/`, branch `claude/man-with-drink-r2`, see [[man-with-drink-job-status]]) are separate. Neither branch contains the other. Ask the user which one is current before working on it.
- **Approval gate status:** man-with-drink is CANNOT_JUDGE until its judge photo is recoloured to the owner's choices. Wedding practice: Codex 0.695 % clear disagreement (FAIL). No judge is official yet, so all scores are 0.

**How to apply:** read files with `git show origin/ccr-628df561-13xthk:<path>` and don't check out over the user's local branch. Don't merge or push without the user's yes. Related: [[codex-figurine-repo]], [[two-tone-hair-dry-brush]], [[fit-geometry-per-model]].
