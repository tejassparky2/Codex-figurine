---
name: pc-memory-crashes
description: "Claude Code crashed twice on 2026-12-05 with 3 teams + couple gate running (commit memory nearly full); page file raised to 16-32 GB; one heavy job at a time, gates in background, read every log before re-running"
metadata:
  node_type: memory
  type: project
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-04T23:46:41.781Z
---

2026-12-05: Claude Code crashed twice while Gemini face_trace (4.7 GB), Codex runs, the couple gate (Orca slicing
4-9 M-face parts) and several Claude windows ran together. Commit memory was 3.3 GB free of ~28 GB (15.7 GB RAM +
12.5 GB system-managed page file, peak 7.4 GB). No crash event in the Windows logs, so memory is the likely cause,
not proven. Owner said "Yes do the 1": page file set to 16384-32768 MB on C: via an elevated script (UAC prompt the
owner clicked); active after a restart.

**Why:** a crash kills the session's foreground work; a worker's gate looked lost but had in fact finished (it logged
to gate_r6c.log, not gate_r6b.log).

**How to apply:**
- Start heavy steps with `scripts/f1/waitfor.py --ram 3` (and `--orca` before slicing); one heavy job per team.
- Run gates and slices with `run_in_background` so a session crash does not stop them.
- After a crash, `ls -t` the output folder and read every log before re-running anything.
- Details: docs/SCULPT_TRACE_METHOD.md section 4. Related: [[taskstop-leaves-children-windows]], [[gpu-render-nvidia]].
