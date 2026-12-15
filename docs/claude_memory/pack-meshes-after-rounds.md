---
name: pack-meshes-after-rounds
description: after every colour round run scripts/npz_store.py pack on the job (lossless dedup); owner 2026-12-15 disk full from mesh copies
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-15T13:39:55.149Z
---

After every round (when a worker reports), run `python scripts/npz_store.py pack projects/<job> --recent-min 0`.

**Why:** owner 2026-12-15: "Why you won't color and fix in same model and always copy ... which fills storage", then "Yes make that fix for all jobs". The disk hit 99 % (projects/ 129 GB, ~85 GB of npz). Every colour step had saved a full 50-130 MB mesh copy when only the labels changed.

**How to apply:**
- Packing is lossless: each array is stored once by hash in `projects/.npzstore`, and `x.npz` becomes `x.npz.packed.json`.
- The e3d sitecustomize hook makes `np.load` restore a packed file automatically.
- Never delete rounds; they are training data ([[keep-all-rounds-for-training]]).
- Skip jobs a worker is writing to right now (pack honours `--recent-min`).
- Briefs: write step meshes freely; packing makes colour-only copies cheap.
