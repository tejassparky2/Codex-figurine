# Start prompt for a new session / account

## CURRENT (2026-12-22): paste this block

```
You are continuing the figurines work from my other account, in this same folder. Before anything else:
1. git fetch origin; git merge origin/figurines
2. Read docs/HANDOFF_2026-12-22.md fully, then "Read all" = docs/READ_ALL.md and every file in its must-read list.
3. If your memory folder is empty or older, copy docs/claude_memory/* into it (this project's memory, in sync on 2026-12-22).
4. Tell me in a few lines: what the U1 and the A1 are printing, the next pause (clock time, colour out -> in), and what prints next.
5. Then ask me about orders 52 and 53 (picture fixes in ChatGPT, then Tripo credits). Spend nothing before my yes.
Rules: do the work yourself, not with agents; short answers; one-colour parts and bases go to the A1; glue = super glue gel;
look things up in the files before saying them; pictures before print files; save and push after every step.
```

## Older prompt (2026-12-20)

```
You are continuing the figurines work from my other account (its weekly limit ran out). Before anything else:
1. git fetch origin; git merge origin/figurines
2. Read docs/HANDOFF_2026-12-20.md, then CLAUDE.md, the last 40 lines of SESSION_LOG.md, docs/OWNER_REQUESTS.md,
   docs/READ_FIRST_TOOLS.md (fault -> tool -> speed, one page), docs/PROVEN_METHODS.md and docs/SCRIPT_REGISTRY.md.
   Every worker brief copies READ_FIRST_TOOLS sections 2-4 (tools, gates, speed rules, 45 min time box).
3. Copy docs/claude_memory/* into your memory folder (it is this project's memory, in sync on 2026-12-20).
4. Tell me in a few lines: what the U1 is printing and the next pause (layer + colour out -> in), and where the scarf lady
   job stands. Then wait for my answer on the scarf lady face before making print files.
Rules: check stock and my past decisions in the files before saying them; never re-ask what a rule answers (bases on the
A1, text from the website); pictures before print files; push after every step.
```

## Older prompt (2026-12-04 late)

Paste this as the first message in a new Claude Code session opened in `C:\Users\tejas\Documents\figurines`.

```
You are continuing the figurines work from another account. Before doing anything:
0. `git fetch origin` and `git merge origin/figurines` (the other account may have pushed newer work; this folder's
   master tracks origin/figurines). Models are only on this PC, not on GitHub.
1. Read CLAUDE.md (the "NEW ACCOUNT, START HERE" note and the order status table), then the last entries of
   SESSION_LOG.md, docs/OWNER_REQUESTS.md (my words), docs/RULES.md and docs/SCULPT_TRACE_METHOD.md.
2. Move the skills into .claude/skills if they are not there, and copy docs/claude_memory/* into your memory folder.
3. Tell me in a few lines what state each order is in and what you will do next. Do not start paid steps (Tripo etc.).

Current state:
- Couple gown + sherwani 130 mm: round r5u was sent for my OK (gate PASS, 29/29 fixtures,
  projects/couple_gown_sherwani/models/parts_r5u/, sheets renders/r5u_*). If I say OK: make the READY files with
  tilt_project.py (-45, support base, all 0.16 mm layers, groom --pause 76.17 T2 Yellow -> Pure White), slice-check
  them headless, send. If I circle more: use the family sculpt-trace method (docs/SCULPT_TRACE_METHOD.md section 3).
- Family 70th: girl, mom and boy READY files still to make (CLAUDE.md table).

How to work (my rules):
- Use the family 70th method: trace every feature to the sculpt and cut along it; a coordinator (you) + ONE worker
  agent on the live model in its own folder. Run the worker as Opus at extra-high effort
  (Agent model "opus", effort "xhigh"), not Fable (Fable uses all the usage at once).
- Anyone (you, an Opus agent, Fable) may write model-specific code when it helps the output.
- Turn every circle I send into a fixture, check ALL sides (yaw 0, +-35, +-60, +-90, 180) of heads and hands, run the
  full gate (fig.py gate --slice) and verify_3mf before sending; gate FAIL = do not send. Send before/after sheets
  next to the art. Zero hand-painting. Sizes 130/150/180 only.
- After every step: update SESSION_LOG.md and docs/OWNER_REQUESTS.md, commit only specific paths (never git add -A),
  push with `git push origin master:figurines`. The repo is public: never push models, meshes, renders, photos,
  G-code, keys or customer names.
```
