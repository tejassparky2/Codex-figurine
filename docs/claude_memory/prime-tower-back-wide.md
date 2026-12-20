---
name: prime-tower-back-wide
description: U1 prime tower ALWAYS at the back of the plate (behind the figurine, toward the tool docks = high Y), never at the front; wider base (brim 8, cone 20) on tall prints (owner 2026-12-20 after the kick girl tower fell)
metadata:
  type: feedback
---
Owner 2026-12-20, after the kick girl tower (front-right, x 222 y 40, brim 5, cone 15, 114 mm tall) broke off at layer 714 and had to be glued, wrapped and held: "And keep tower always there behind figurine not on front side" (photo with the empty back corners circled).

**Why:** a fallen/loose tower at the front sits between the door and the figure; at the back it is out of the way, and a tall thin tower tips over.

**How to apply:** every U1 READY file (tilt_project / patched READY): set wipe_tower_x/y so the tower is BEHIND the figure (high Y, near the docks; e.g. beach couple x 213 y 205 -> tower Y 197-246, model Y <= 197), >= ~25 mm from the model, inside the bed; prime_tower_brim_width 8, wipe_tower_cone_angle 20 (add all four keys to different_settings_to_system). Check the tower position in the check_ready slice (tower extrusion extents) before sending. Rescue tools if one falls: projects/_print_fixes/tower_block.py (replacement block for the A1). Related: [[print-tilt-face-up]], [[ready-files-fast]].
