---
name: tripo-h35-preview
description: "Tripo H3.5 Preview (Nov 2026) - sharper busts, ~140 MB GLBs, 20-75 min, can silently fail and refund; compare to H3.1 per job"
metadata:
  node_type: memory
  type: project
  originSessionId: 7166c202-1431-4dab-a0f5-0d545907a58d
  modified: 2026-12-04T20:40:34.674Z
---

Tripo Studio added **H3.5 Preview** in the model dropdown (Nov 2026): 60 credits on the web account vs 55 for H3.1, default polycount 5 M.

- **Cap bust (2026-11-25, customer approved):** much better sculpt than H3.1 usually gives. Shaped eyes and irises, separate teeth, crisp logos, 0 open edges, 1 body.
- **Army/doctor couple:** H3.5 improved his likeness (fuller face, hair) but added fine wrinkly noise on fabric and softer eyes. Not clearly better than H3.1 there.
- **Time:** NOW 5-6 min (owner 2026-12-14: "Tripo gives model in 5-6 minutes"). The 20-75 min was Nov 2026, while the preview was new; do not quote it.
- **Failure mode:** the first cap-bust run vanished after about 75 min (task URL empty, no asset) and the 60 credits were refunded. The retry worked.
- **GLB size:** about 140 MB (4.8 M faces, 4K texture). The owner allows Tripo downloads of any size ([[downloads-under-100mb-ok]]).

- **Polycount (owner decision 2026-12-05, "also reduce the polycount in tripo while generating"):** generate at about **2 M**, not the 5 M default. Keep Ultra Mesh Quality, 4K texture and Remove Lighting on. Never go below about 1.5 M in Tripo (EXP-066: 1.4 M at a 0.18 mm edge was the cleanest; coarser meshes gave ragged eyes and hairlines). Any further reduction happens locally, before colouring (F1, docs/F1.md: adaptive simplify that keeps the texture). If F1 shows lower is safe, update this number.

**How to apply:** offer H3.5 for busts and faces. On busy multi-figure scenes, compare H3.1 vs H3.5 (texture and plain-grey sculpt, same camera) before colouring. Record every task id on disk at once, and check the credit balance afterwards: a refund means the task failed. Related: [[figurines-live-api-status]], [[glb-often-printable-skip-convert]].
