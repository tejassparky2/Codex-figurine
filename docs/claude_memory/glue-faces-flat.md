---
name: glue-faces-flat
description: owner 2026-12-30 "glue faces should always flat touch" - every glue joint flat on flat and measured (glue_area.py), automatic rule for every file; one file per job, not one per printer
metadata:
  type: feedback
---

Every glue joint has a FLAT face on both parts that really touch (one flat face of 40 mm2 or more, 60 mm2 in all, half of the pushed face). `scripts/qa/glue_area.py` measures it and writes `FILE.glue.json`; `owner_rules.py` (rule glue-area) refuses any file without it.

**Why:** order 61: a flat spring holder in a cone-shaped hole passed "goes in, no overlap", touched only along its edge, and the head would not glue ("tried many"). The owner had asked for a full simulation and was told all fits.

**How to apply:** never say "all fits" from a collision test; give the touching area. After ANY change of a part measure again. A curved joint only when it cannot be flat, and tell them. Send ONE file per job, for the printer that is free, not one per printer ("why both printer for cone holder"). Related: [[glue-fit-before-ready]], [[flat-soles-for-gluing]], [[owner-rules-checker]].
**No exceptions (owner 2026-12-31):** "There is no expectations all should be perfect fit glue and look same from front this is important rule no mistakes allowed". A joint that fails is redesigned, never excused; the front is laid beside the approved picture before any split file. Never record "told him / he approved" unless it is his own words in chat.
