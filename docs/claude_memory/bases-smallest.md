---
name: bases-smallest
description: "Bases as small as possible, never wider or deeper than the body (owner 2026-12-25, courier cost goes by box size); then the smallest box from projects/packaging/box_size.py"
metadata:
  type: feedback
---
Make every base the smallest that holds the figure: shorter and narrower, never roomy.

**Why:** owner 2026-12-11, "Always go smaller shorter and as minimus bases can go it will be easy to pack and ship". The bust base went from 125 x 122 x 22 mm (2 h 29) to 120 x 107.5 x 15 mm (1 h 44).

**How to apply:** `pipeline/basekit.py` defaults now do this: height 15, top margin 4, setback 10, corner 6, ink 7.5, width = outline + 1.6 + 5.6. Do not raise them unless the owner asks. Bases print on the A1 ([[bases-on-a1]]), text only ([[base-no-heart-unless-asked]]).

**Tighter since 2026-12-25** (owner: "we reduce base as much as possible and we need to save on courier"): the base is NEVER wider or deeper than the figure's own body seen from above; the least is shoes + 3 mm on every side, as long as the piece still stands on a 10 degree slope. It grows only when the base text cannot be read otherwise, or when the approved design needs it (round base with props: say what it adds in courier weight). Measured at 150 mm: hugging couple's shoes 48 x 37, body 93 x 63, its base was 105 x 81; coder's round base 142 = 2.5 kg, body-sized 110 x 75 = 1.5 kg.
**Box:** `projects/packaging/box_size.py W D H` for every order (solo / couple / family, 13+15 and 18+20 cm). Couriers charge L x B x H / 5000 in 0.5 kg steps.
