---
name: learn-from-gemini-neon
description: "Gemini (agent \"neon\", Antigravity) colours figurines cleaner; jobs it finishes sit in Codex-figurine/neon works/g_*; study its scripts/output and fold the lessons into our pipeline"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7166c202-1431-4dab-a0f5-0d545907a58d
  modified: 2026-11-27T09:23:17.020Z
---

The owner rates Gemini's colouring above Claude's. On the army/doctor couple, they said Claude's was "still bad" and Gemini's was good. On 2026-11-27 the owner sent the hiker to Gemini as well ("send this to neon folder, I say it to finish, and make a note for you to learn").

**Why:** Claude's colouring leaks. Thin strap edges, scarf folds and buckles follow Tripo's texture shading, and the owner had to ask for leak fixes five times on the hiker. Gemini locks small parts by geometry instead.

**How to apply:**
- **Finished Gemini jobs:** `Codex-figurine/neon works/g_couples/` and `neon works/g_hiker/` (once Gemini finishes it). Each has `neon_build/*.py`, `out/*.3mf` and renders. Its notes are in `C:\Users\tejas\.gemini\antigravity\brain\…`. g_hiker's README asks Gemini to write `METHOD.md`.
- **Before the next colouring job:** read `figurines/docs/GEMINI_METHOD.md` and any new neon `METHOD.md`. Then compare Gemini's g_hiker 3MF with Claude's (`projects/hiker/out/`): same camera, the leak spots (straps, scarf, shoes).
- **Adopt from Gemini:**
  - lock thin raised parts by height above a fitted surface;
  - straight hem cuts before contour_split;
  - pause gaps of at least 1 mm;
  - a protected mask in the speck clean-up;
  - a 9× leak-audit sheet and a reference | finished | as-printed face panel.
- Add each lesson to `docs/COLORING_PLAYBOOK.md`. Related: [[keep-improving-coloring]], [[clean-edges-contour-split]].
- **2026-12-05:** the heavy files in `neon works` (its 3MFs, meshes, renders) were deleted in a disk clean-up the owner
  approved; the g_* scripts and notes remain. Study the scripts and docs/GEMINI_METHOD.md, not the 3MFs.
