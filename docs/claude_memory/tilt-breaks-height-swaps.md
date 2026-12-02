---
name: tilt-breaks-height-swaps
description: Tilting a figurine on the bed moves colour regions in Z; a red/black swap that was clean upright can overlap. Check the gap per tilt before slicing.
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-18T14:21:19.153Z
---

Garland couple (2026-11-18): user tilted the model −34.5° about X in Snapmaker Orca (G-code max Z 133.65, footprint 93×108). Upright, Head 2 red→black had a +2.7 mm gap; tilted, the sari top/front garland rose to Z 77.2 while the bride's hair dropped to 69.5 → 7.7 mm overlap. Gap stays positive only at ≤10° tilt.

Resolution the user chose: move the red→black pause UP (after Z 76.45) so the red flowers and sleeve stay red. The ~7 cm² of hair at the back of the heads then prints red and gets hand-painted black. The user prefers this because black paint covers red easily, while red over black needs primer.

**Why:** the front rises and the back drops when leaning back, so the height-swap plan ([[u1-gold-swap-handpaint]]) no longer holds.
**How to apply:**
- Detect the tilt by rotating the 3MF until each tool's Z range matches the G-code.
- Report the overlap and the tilt that clears it.
- U1 (confirmed by user, 2026-11-18): during a pause, ANY head can be unloaded/loaded from the settings screen, and the printer auto-purges that head when its turn comes. So the pause layer only has to fall between "last layer needing the old colour" and "first layer needing the new colour". Which head is mounted does NOT matter. Don't flag it. Check which head is mounted at the start of the pause layer (`awk` the last `T<n>` before `;Z:`).
