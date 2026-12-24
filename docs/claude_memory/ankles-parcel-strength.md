---
name: ankles-parcel-strength
description: "owner 2026-12-24, kurta boy delivered with a leg off at the ankle: every standing figure must pass scripts/qa/ship_strength.py (120 g) before a print file; fix with scripts/auto/strong_ankles.py"
metadata:
  type: feedback
---
Every standing figure is checked for a parcel drop, not only its thin parts. The check is in `scripts/check_ready.py`; under the limit the file FAILS.

Owner 2026-12-24, with a photo of the kurta boy (order 43), one shoe left on the base: "It delivered broken make sure it won't happens again please".

**Why:** the strength gate tested only parts thinner than 3.5 mm. His ankles were 8-9 mm thick but mostly hollow, printed upright, under a big head.

**How to apply:**
- `ship_strength.py` gives the shock in g that snaps the legs; limit 120 = twice the kurta boy (61). It is a ruler from assumed PLA strength, not a promise.
- Below the limit: `strong_ankles.py` (100 % infill in the legs + deeper at the back, front unchanged). Printing tilted helps thin legs too.
- `--ship "none: why"` only for arms, props, or a figure glued between others (family-4 dad).
- Packing: foam must hold the body and head; if only the base is held, the ankles carry every knock. How the kurta boy was packed is not known.
- Related: [[strong-hidden-from-front]], [[chibi-neck-solid]], [[flat-soles-for-gluing]].
