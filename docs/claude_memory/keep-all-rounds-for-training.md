---
name: keep-all-rounds-for-training
description: owner 2026-12-14 - never delete old rounds/models (rejected ones too); they are ML training data; archive instead of delete
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-14T16:52:44.388Z
---

On 2026-12-14 the owner said: "We should have kept old model so we could train our ml strong with all models".

Disk cleanups had deleted the rejected rounds of the family 70th (only r15 survives), so the 140 family circles have no "before" meshes. The earlier Narasimha job's models are gone too.

**Why:** every rejected round, together with the owner's circles and the fixed round after it, is labelled training data for the ML colour model and the fault ranker (`scripts/ml/`). Once deleted, it is gone.

**How to apply:**
- Never delete npz/3MF rounds, owner-painted files or Tripo GLBs.
- When disk is short, move them to an archive drive or folder. Record the move in `docs/DATA_MANIFEST.md` (`scripts/data_manifest.py`).
- Before any cleanup, ask the owner. Keep at least: each round the owner reviewed, his circles, his painted files, and the printed READY files.
- External training data (MakerWorld painted 3MFs, Objaverse) only with the owner's OK. MakerWorld needs a login and has terms of use, so the owner downloads from it, not a script.

Related: [[reusable-scripts-first]], [[measure-colour-rounds]], [[glb-often-printable-skip-convert]].
