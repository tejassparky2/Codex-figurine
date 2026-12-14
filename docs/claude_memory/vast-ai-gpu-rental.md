---
name: vast-ai-gpu-rental
description: owner has a vast.ai account (cloud.vast.ai, $8.33 credit on 2026-12-14) for renting GPUs for ML stages 2/4; estimate and get OK before any spend
metadata:
  type: reference
---

The owner has a vast.ai account at cloud.vast.ai, with $8.33 credit on 2026-12-14. He offered it for ML training ("can add more just say me estimate").

- Use it only for ML stages 2 and 4 (docs/ML_PLAN.md), and only after the local learning curve and Codex's VRAM report show that it is needed.
- Before each rental, give the owner the GPU type, $/h, hours and total, and get his OK. The owner signs in himself; never enter his credentials.
- Customer meshes: prefer public data (Objaverse, MakerWorld) on the rented machine and fine-tune locally. If customer data must go up, turn on "Secure Cloud" (datacenter hosts, not individuals' PCs), get the owner's OK, and delete it after the run.
- Destroy the instance and its volume after each run: stopped instances still bill for storage.

Related: [[keep-all-rounds-for-training]].
