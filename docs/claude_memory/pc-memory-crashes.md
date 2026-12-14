---
name: pc-memory-crashes
description: "2026-12-05 crashes at full commit memory -> page file 16-32 GB; owner 2026-12-08: big swap now, use ALL CPU/GPU/RAM in parallel when no other agents run; gates in background, read logs before re-running"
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

**UPDATE 2026-12-08 (owner):** "Now laptop has swap to support heavy task and no other agents running so there is no
need for 1 heavy task at once we can speed up using all avaible gpu cpu ram swap". When only one team works, run
independent heavy steps in PARALLEL (gate slices, fragile, renders, pmap over views/parts) on all CPU/GPU/RAM.
Fall back to one heavy job at a time only when several teams/agents run together.

**How to apply:**
- Single team: parallel heavy steps, no `waitfor --ram 3` gate. Several teams at once: `scripts/f1/waitfor.py --ram 3`
  (and `--orca` before slicing), one heavy job per team.
- Run gates and slices with `run_in_background` so a session crash does not stop them.
- After a crash, `ls -t` the output folder and read every log before re-running anything.
- Details: docs/SCULPT_TRACE_METHOD.md section 4. Related: [[taskstop-leaves-children-windows]], [[gpu-render-nvidia]].

2026-12-14: the PC froze again with three heavy jobs (saint voxel fill + ML features + Codex). Hardware: ASUS TUF F15 FX506HC, i7-11600H, 16 GB (2x8 DDR4-3200, 2 slots), RTX 3050 4 GB. The owner said "no ram upgrades for now". So plan for 16 GB:
- at most 2 heavy local jobs;
- wait while free RAM is under 3 GB;
- one big mesh in memory at a time;
- code-only work goes to a Claude Code cloud session; big GPU work goes to vast.ai, with the owner OK each time.
