---
name: u1-gold-swap-handpaint
description: 5-colour couples on the 4-head U1 — gold toolhead swaps to black mid-print; upper gold printed white and hand-painted
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-18T08:07:25.432Z
---

Decided 2026-11-18 for the Pixar wedding couples (white, red, skin, gold, black): print one piece, one plate, no glue on the Snapmaker U1.
Toolhead 4 carries gold up to the swap height (~53-63 mm, measured per file), then one M600 swap to black (insert_m600.py). Every gold face above the swap height is printed WHITE and the user hand-paints it gold afterwards.

Maroon-groom garland couple (6 colours, 2026-11-18): T1 white, T2 red, T3 Imperial Red, T4 gold; pause ~45 mm T4 gold->skin, pause ~78 mm T2 red->black. Gold above pause 1 prints white (paint gold). Lips, bindi and tilak above pause 2 print WHITE and are painted red — user: "maroon will be bad for face", so never leave face reds as maroon.

**Why:** all 5 colours share the head/chest layers, so no single swap works unless upper gold is dropped; the user would rather hand-paint than glue parts or split bride/groom.
**How to apply:** after final colouring, measure the lowest black face and set the swap just below it; recolour gold above that height to white (best base for gold paint); report the swap height and the list of areas to paint. Groom maroon + bride red would be 6 colours and break this plan. See [[printer-snapmaker-u1]], [[filament-stock]].
