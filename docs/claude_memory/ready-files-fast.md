---
name: ready-files-fast
description: "Print-ready on an accepted model must take minutes - run export + tilt_project + one check_ready slice myself, no heavy worker"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-10T17:58:17.428Z
---

When the owner says "print ready" on a model whose look is already accepted, build it myself in a few minutes:
export -> tilt_project (-45, support base, 0.16) -> ONE check_ready slice -> send. Name the job back first if several
jobs are open (2026-12-10 he said "Print ready 130mm" meaning the bust; I started the elf).

**Why:** owner 2026-12-10: "Why print ready running for 20 minutes before you would give me directly in 2 minutes".
An Opus xhigh worker read every doc, fixed a weld, rendered sheets and sliced twice (gate + check_ready); the READY
file itself existed after 8 min.

**How to apply:** no worker for READY on an accepted model; skip the separate gate slice when check_ready slices the
same file; renders only if something changed. Related: [[slice-only-after-approval]], [[time-box-workers]].
