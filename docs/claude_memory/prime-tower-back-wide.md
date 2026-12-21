---
name: prime-tower-back-wide
description: U1 prime tower on the LEFT side (x 15 y 150, top Y < ~200), clear of the docks and never at the front; brim 8, cone 20 (owner 2026-12-21; the back-tower plan of 2026-12-20 sat right before the docks and the beach couple's first park failed twice)
metadata:
  type: feedback
---
Owner 2026-12-20, after the kick girl tower (front-right, x 222 y 40, brim 5, cone 15, 114 mm tall) broke off at layer 714 and had to be glued, wrapped and held: "And keep tower always there behind figurine not on front side" (photo with the empty back corners circled).

**Why:** a fallen/loose tower at the front sits between the door and the figure; at the back it is out of the way, and a tall thin tower tips over.

**How to apply:** every U1 READY file (tilt_project / patched READY): set wipe_tower_x/y so the tower is BEHIND the figure (high Y, near the docks; e.g. beach couple x 213 y 205 -> tower Y 197-246, model Y <= 197), >= ~25 mm from the model, inside the bed; prime_tower_brim_width 8, wipe_tower_cone_angle 20 (add all four keys to different_settings_to_system). Check the tower position in the check_ready slice (tower extrusion extents) before sending. Rescue tools if one falls: projects/_print_fixes/tower_block.py (replacement block for the A1). Related: [[print-tilt-face-up]], [[ready-files-fast]].

**UPDATE 2026-12-21:** the back position (Y up to 248.8, docks at Y 250) came with two failed first parks on the beach couple ("extruder2 failed to return to park position" at layer 136). The owner reprinted with the tower moved LEFT (x 43.8 y 156) + heads 2/3 swapped: all first swaps passed (0 errors). Owner then: "Yes move tower left on all three". Default now: `set_tower_back.py IN OUT --x 15 --y 150` (tower L1 X 7-59 Y 142-192), check the tower box vs the model in the slice and 0 extrusions in the front-right keep-out ([[plate-keepout-corner]]). Not proven whether the tower or the head swap fixed it.
