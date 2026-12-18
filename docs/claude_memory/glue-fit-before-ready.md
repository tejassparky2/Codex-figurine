---
name: glue-fit-before-ready
description: Split/glued models - run scripts/qa/glue_fit.py on both parts before any READY file; Tripo fuses contacts so surfaces overlap ~1 mm (owner 2026-12-14)
metadata:
  type: feedback
---

Before giving any READY file of a split (glued) model, run `scripts/qa/glue_fit.py A.npz B.npz` on both parts in the working frame. It must PASS: caps meet, one floor height, and no surface inside the other part by more than 0.1 mm.

**Why:** on 2026-12-14 I sent the couple green saree READY files without re-checking the joint on the new model. The owner asked "didnt you check glue and all when giving print file?". The check found up to 1.18 mm of overlap next to the glue face (Tripo fuses bodies where they touch). By then he had already hand-painted the groom in Orca and started printing, so the fix could only be "scrape at dry fit".

**Second failure (2026-12-18):** the printed couple still would not close. The overlap at rest was zero, but hooks of 2.1-2.4 mm left NO direction to slide her in, and there was no gap at all.

**How to apply:**
- ALSO run `scripts/qa/joint_path.py A B` (can the part be slid in?) and fix with `scripts/qa/joint_relief.py A B OUT --dir el,az` (exact cut + 0.12 mm gap). Tell the owner the direction to push.
- Run it in the READY step, before tilt_project.
- If it fails, run `projects/couple_green_saree/color_v8/ready/push_out.py` alternated A->B, B->A (x4), until both directions are <= 0.05 mm.
- He paints READY files in Orca right away: anything found after sending costs him a repaint.

Related: [[glue-joints-behind]], [[slice-only-after-approval]], [[ready-files-fast]].

Owner 2026-12-18: "please include both glue test on print ready module for figuring which we split and glue". Both now run inside `scripts/ready_checks.py --glue-with PARTNER.npz ...` (partners in the same pre-tilt frame as --npz); a part with glue caps above the floor FAILS without it. **How to apply:** every split-model READY check passes --glue-with for each part it touches.

Owner 2026-12-18 ("make sure it glues perfectly without sanding or anything only for split models"; "I don't want to do sanding"): before READY files of a split model run `scripts/qa/glue_ready.py` (cuts hooks off the unprinted part, exact test), never suggest sanding. Family of 6 (glued smoothly) = the target: 31-102 free ways in per joint, 0.27-0.81 mm gap.
