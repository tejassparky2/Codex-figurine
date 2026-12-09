---
name: time-box-workers
description: Colour workers must use the fastest existing scripts and a stated time box; no new per-step scripts by default
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-09T10:59:51.279Z
---

Owner 2026-12-09, after the bust colour worker ran 63+ min: "single job is taking more then hours even after I said
you to go with fastest method script one". The worker had written ten new per-step scripts (s0-s9) instead of
re-running proven ones.
**Why:** the owner pays in waiting time and usage; a round that takes hours blocks the customer reply. Quality rules
still hold ([[quality-first-then-speed]]): no skipped checks, but no method development either.
**How to apply:** every brief states (1) a time box (about 45 min per round), (2) "reuse the precedent job's scripts as-is,
change only the numbers for this mesh", (3) a checkpoint render to the coordinator at about 20 min. Coordinator
checks progress at the time box and tells the worker to wrap up with what it has. Say the expected time to the owner
when starting. The per-step script list is `docs/SCRIPT_REGISTRY.md` (owner 2026-12-09: "use script which passed atlest 3 models"; new code only for GAP rows). Related: [[fable-improves-opus-runs]], [[apply-proven-methods-by-default]].
