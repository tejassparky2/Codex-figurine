---
name: bases-smallest
description: Bases always as small and short as possible (easy to pack and ship); basekit defaults = 15 mm tall, ~2.8 mm rim
metadata:
  type: feedback
---
Make every base the smallest that holds the figure: shorter and narrower, never roomy.

**Why:** owner 2026-12-11, "Always go smaller shorter and as minimus bases can go it will be easy to pack and ship". The bust base went from 125 x 122 x 22 mm (2 h 29) to 120 x 107.5 x 15 mm (1 h 44).

**How to apply:** `pipeline/basekit.py` defaults now do this: height 15, top margin 4, setback 10, corner 6, ink 7.5, width = outline + 1.6 + 5.6. Do not raise them unless the owner asks. Bases print on the A1 ([[bases-on-a1]]), text only ([[base-no-heart-unless-asked]]).
