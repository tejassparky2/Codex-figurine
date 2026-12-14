---
name: glue-fit-before-ready
description: Split/glued models - run scripts/qa/glue_fit.py on both parts before any READY file; Tripo fuses contacts so surfaces overlap ~1 mm (owner 2026-12-14)
metadata:
  type: feedback
---

Before giving any READY file of a split (glued) model, run `scripts/qa/glue_fit.py A.npz B.npz` on both parts in the working frame. It must PASS: caps meet, one floor height, and no surface inside the other part by more than 0.1 mm.

**Why:** on 2026-12-14 I sent the couple green saree READY files without re-checking the joint on the new model. The owner asked "didnt you check glue and all when giving print file?". The check found up to 1.18 mm of overlap next to the glue face (Tripo fuses bodies where they touch). By then he had already hand-painted the groom in Orca and started printing, so the fix could only be "scrape at dry fit".

**How to apply:**
- Run it in the READY step, before tilt_project.
- If it fails, run `projects/couple_green_saree/color_v8/ready/push_out.py` alternated A->B, B->A (x4), until both directions are <= 0.05 mm.
- He paints READY files in Orca right away: anything found after sending costs him a repaint.

Related: [[glue-joints-behind]], [[slice-only-after-approval]], [[ready-files-fast]].
